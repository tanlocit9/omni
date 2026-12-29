package com.omni.platform.modules.scheduler.work;

import java.sql.Timestamp;
import java.time.DayOfWeek;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.format.DateTimeParseException;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.modulith.events.ApplicationModuleListener;
import org.springframework.stereotype.Service;

import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.DatedEvidence;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.ProofRef;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.Role;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.Scope;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.Selection;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.SessionState;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.Window;
import com.omni.platform.modules.scheduler.metadata.MarketStructureEodProofReader;
import com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness;
import com.omni.platform.modules.scheduler.metadata.VersionedEodReady;

import tools.jackson.core.JacksonException;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.json.JsonMapper;

/** Collects committed EOD evidence and prepares only the bounded HOSE ACB pilot. */
@Service
@ConditionalOnProperty(name = "app.scheduler.market-structure.admission-enabled", havingValue = "true")
public class MarketStructureEodIntake {
    private static final ZoneId EXCHANGE_ZONE = ZoneId.of("Asia/Ho_Chi_Minh");
    private static final String CALENDAR_REVISION = "omni-vietnam-market-calendar-2026-2027";
    private static final int LOOKBACK_TRADING_DAYS = 60;
    private final JdbcTemplate jdbc;
    private final MarketStructureEodProofReader proofs;
    private final GraphWorkRequestService graph;
    private final UUID definition;
    private final InputEvidence evidence;

    public MarketStructureEodIntake(
            JdbcTemplate jdbc, OutputWorkReadiness readiness, GraphWorkRequestService graph,
            @Value("${app.scheduler.market-structure.definition-id:}") String definition,
            @Value("${app.scheduler.market-structure.input-evidence:}") String inputEvidence,
            JsonMapper json) {
        if (definition.isBlank())
            throw new IllegalArgumentException("Market Structure admission requires definition-id");
        this.jdbc = jdbc;
        this.proofs = new MarketStructureEodProofReader(readiness);
        this.graph = graph;
        this.definition = UUID.fromString(definition);
        this.evidence = InputEvidence.parse(inputEvidence, json);
    }

    @ApplicationModuleListener(condition = "#a0.exchange() == 'hose' && #a0.code() == 'acb'")
    public void observe(VersionedEodReady event) {
        if (!"hose".equals(event.exchange()) || !"acb".equals(event.code())) return;
        jdbc.update("""
                INSERT INTO eod_ready_observations(atomic_attempt_id,observed_at)
                VALUES (?,clock_timestamp()) ON CONFLICT DO NOTHING
                """, event.atomicAttemptId());
    }

    /** A separate MS tick can retry existing receipts without triggering provider refresh. */
    public void admitOne(Instant now) {
        // Observe work already committed on the current Vietnam business day, including prior startup.
        jdbc.update("""
                INSERT INTO eod_ready_observations(atomic_attempt_id,observed_at)
                SELECT p.atomic_attempt_id,clock_timestamp() FROM output_work_ready_catalog p
                WHERE p.dataset='eod' AND p.partition_values='{"exchange":"hose","code":"acb"}'::jsonb
                  AND p.business_date=(statement_timestamp() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date
                  AND p.payload->>'storageVersionId' IS NOT NULL
                ON CONFLICT DO NOTHING
                """);
        var rows = jdbc.query("""
                SELECT p.atomic_work_id,p.atomic_attempt_id,p.business_date,o.observed_at
                FROM eod_ready_observations o
                JOIN output_work_ready_catalog p ON p.atomic_attempt_id=o.atomic_attempt_id
                WHERE p.dataset='eod' AND p.partition_values='{"exchange":"hose","code":"acb"}'::jsonb
                  AND NOT EXISTS (SELECT 1 FROM market_structure_eod_admissions a WHERE a.atomic_attempt_id=o.atomic_attempt_id)
                  AND o.observed_at <= ?
                  AND o.observed_at >= ?
                ORDER BY p.business_date,o.observed_at LIMIT 64
                """, (row, index) -> new Receipt(row.getString(1), row.getObject(2, UUID.class),
                        row.getObject(3, LocalDate.class), row.getTimestamp(4).toInstant()),
                Timestamp.from(now), Timestamp.from(now.minus(7, ChronoUnit.DAYS)));
        for (var current : rows) {
            enqueueAffectedReplays(current, now);
            if (admit(current, now, false)) {
                markAdmission(current, now);
                return;
            }
        }
        admitReplay(now);
    }

    private void markAdmission(Receipt target, Instant now) {
        // Recover the opposite race: a correction became READY before this target was admitted.
        LocalDate earliest = datesThrough(target.day().minusDays(1)).getFirst();
        jdbc.update("""
                WITH admitted AS (
                    INSERT INTO market_structure_eod_admissions(atomic_attempt_id,admitted_at)
                    VALUES (?,?) ON CONFLICT DO NOTHING RETURNING atomic_attempt_id
                )
                INSERT INTO market_structure_eod_replays(correction_attempt_id,target_attempt_id,target_date)
                SELECT c.atomic_attempt_id,admitted.atomic_attempt_id,?
                FROM admitted CROSS JOIN output_work_ready_catalog c
                JOIN eod_ready_observations observation ON observation.atomic_attempt_id=c.atomic_attempt_id
                WHERE c.dataset='eod' AND c.partition_values='{"exchange":"hose","code":"acb"}'::jsonb
                    AND c.business_date>=? AND c.business_date<?
                    AND observation.observed_at<=? AND c.payload->>'storageVersionId' IS NOT NULL
                    AND EXISTS (
                        SELECT 1 FROM output_work_ready_attempt_catalog old
                        WHERE old.dataset=c.dataset AND old.partition_values=c.partition_values
                            AND old.business_date=c.business_date AND old.generation<c.generation
                            AND old.data_version<>c.data_version
                    )
                ON CONFLICT DO NOTHING
                """, target.attempt(), Timestamp.from(now), target.day(), earliest,
                target.day(), Timestamp.from(now));
    }

    private void enqueueAffectedReplays(Receipt correction, Instant now) {
        LocalDate through = correction.day();
        for (int session = 0; session < LOOKBACK_TRADING_DAYS; ) {
            through = through.plusDays(1);
            if (tradingDay(through)) session++;
        }
        jdbc.update("""
                INSERT INTO market_structure_eod_replays(correction_attempt_id,target_attempt_id,target_date)
                SELECT corrected.atomic_attempt_id,target.atomic_attempt_id,target.business_date
                FROM output_work_ready_catalog corrected
                JOIN output_work_ready_catalog target ON target.partition_values=corrected.partition_values
                    AND target.dataset='eod' AND target.business_date>corrected.business_date
                    AND target.business_date<=?
                JOIN market_structure_eod_admissions admitted ON admitted.atomic_attempt_id=target.atomic_attempt_id
                WHERE corrected.atomic_attempt_id=? AND corrected.dataset='eod'
                    AND corrected.payload->>'storageVersionId' IS NOT NULL AND corrected.promoted_at<=?
                    AND EXISTS (
                        SELECT 1 FROM output_work_ready_attempt_catalog previous
                        WHERE previous.dataset=corrected.dataset
                            AND previous.partition_values=corrected.partition_values
                            AND previous.business_date=corrected.business_date
                            AND previous.generation<corrected.generation
                            AND previous.data_version<>corrected.data_version
                    )
                ON CONFLICT DO NOTHING
                """, through, correction.attempt(), Timestamp.from(now));
    }

    private void admitReplay(Instant now) {
        var rows = jdbc.query("""
                SELECT q.correction_attempt_id,p.atomic_work_id,p.atomic_attempt_id,p.business_date,o.observed_at
                FROM market_structure_eod_replays q
                JOIN output_work_ready_catalog p ON p.atomic_attempt_id=q.target_attempt_id AND p.dataset='eod'
                JOIN eod_ready_observations o ON o.atomic_attempt_id=p.atomic_attempt_id
                WHERE q.admitted_at IS NULL AND o.observed_at<=?
                ORDER BY q.target_date,q.correction_attempt_id LIMIT 64
                """, (row, index) -> new Replay(row.getObject(1, UUID.class), new Receipt(
                        row.getString(2), row.getObject(3, UUID.class), row.getObject(4, LocalDate.class),
                        row.getTimestamp(5).toInstant())), Timestamp.from(now));
        for (var replay : rows) {
            if (admit(replay.target(), now, true)) {
                jdbc.update("""
                        UPDATE market_structure_eod_replays SET admitted_at=?
                        WHERE correction_attempt_id=? AND target_attempt_id=? AND admitted_at IS NULL
                        """, Timestamp.from(now), replay.correctionAttempt(), replay.target().attempt());
                return;
            }
        }
    }

    private boolean admit(Receipt current, Instant now, boolean replay) {
        LocalDate priorCivil = current.day().minusDays(1);
        Instant receivedCutoff = current.observedAt().plusMillis(1).truncatedTo(ChronoUnit.MILLIS);
        Instant priorCutoff = current.day().atStartOfDay(EXCHANGE_ZONE).toInstant().minusMillis(1);
        if (receivedCutoff.isAfter(now) || !tradingDay(current.day())
                || current.day().isAfter(now.atZone(EXCHANGE_ZONE).toLocalDate())) return false;
        var currentDates = datesThrough(current.day());
        var priorDates = datesThrough(priorCivil);
        if (priorDates.getFirst().getYear() < 2026 || current.day().getYear() > 2027) return false;
        LocalDate priorSession = priorDates.stream().filter(MarketStructureEodIntake::tradingDay)
                .reduce((first, last) -> last).orElseThrow();
        boolean sameDay = current.day().equals(receivedCutoff.atZone(EXCHANGE_ZONE).toLocalDate());
        var prior = sameDay && !replay ? priorReceipt(priorSession, priorCutoff) : Optional.<Receipt>empty();
        var reviewedListing = prior.isPresent() && !evidence.calendarKnownAt().isAfter(priorCutoff)
                ? listing(priorDates.getFirst(), current.day(), priorCutoff, receivedCutoff) : Optional.<Listing>empty();
        boolean reconstruction = reviewedListing.isEmpty();
        if (reconstruction) {
            prior = latestPriorReady(priorSession, now);
            reviewedListing = listing(priorDates.getFirst(), current.day(), now, now);
        }
        if (prior.isEmpty() || reviewedListing.isEmpty()) return false;
        var listing = reviewedListing.get();
        var previous = prior.get();
        Instant currentCutoff = sameDay ? receivedCutoff
                : current.day().plusDays(1).atStartOfDay(EXCHANGE_ZONE).toInstant().minusMillis(1);
        var scope = new Scope(listing.instrumentId().toString(), listing.id().toString(), "hose", "acb");
        var windows = new MarketStructureCutoffAdmission.Request(
                new Window(Role.CURRENT, scope, currentCutoff, currentDates.getFirst(), reconstruction ? now : currentCutoff),
                new Window(Role.PRIOR_AS_OF, scope, priorCutoff, priorDates.getFirst(), reconstruction ? now : priorCutoff));
        var admitted = MarketStructureCutoffAdmission.resolve(windows, window -> window.role() == Role.CURRENT
                ? selection(window, current, currentDates, listing.revisionLabel())
                : selection(window, previous, priorDates, listing.revisionLabel()), proofs);
        if (admitted.isEmpty()) return false;
        var inputs = admitted.get();
        var corrections = reconstruction
                ? correctedHistory(priorDates.getFirst(), priorSession, now)
                : Optional.of(List.<Correction>of());
        if (corrections.isEmpty()) return false;
        Map<String, Object> metadata = new LinkedHashMap<>();
        metadata.put("listing", listing.wire(reconstruction ? priorCutoff : listing.knownAt()));
        metadata.put("current", cutoffWire(inputs.current(), reconstruction));
        metadata.put("prior", cutoffWire(inputs.prior(), reconstruction));
        var pinnedCorrections = corrections.get();
        if (!pinnedCorrections.isEmpty()) {
            metadata.put("corrections", pinnedCorrections.stream().map(Correction::wire).toList());
        }
        graph.prepareMarketStructure(
                definition, inputs, pinnedCorrections.stream().map(Correction::proof).toList(), metadata, now);
        return true;
    }

    private Optional<List<Correction>> correctedHistory(LocalDate start, LocalDate priorSession, Instant now) {
        var rows = jdbc.query("""
                SELECT p.atomic_work_id,p.atomic_attempt_id,p.business_date,p.promoted_at
                FROM output_work_ready_catalog p
                WHERE p.dataset='eod' AND p.partition_values='{"exchange":"hose","code":"acb"}'::jsonb
                    AND p.business_date>=? AND p.business_date<? AND p.promoted_at<=?
                    AND p.payload->>'storageVersionId' IS NOT NULL
                    AND EXISTS (
                        SELECT 1 FROM output_work_ready_attempt_catalog old
                        WHERE old.dataset=p.dataset AND old.partition_values=p.partition_values
                            AND old.business_date=p.business_date AND old.generation<p.generation
                            AND old.data_version<>p.data_version
                    )
                ORDER BY p.business_date LIMIT 60
                """, (row, index) -> new Receipt(row.getString(1), row.getObject(2, UUID.class),
                        row.getObject(3, LocalDate.class), row.getTimestamp(4).toInstant()),
                start, priorSession, Timestamp.from(now));
        var corrections = new ArrayList<Correction>();
        var days = new HashSet<LocalDate>();
        for (var row : rows) {
            var proof = proofs.read(row.work(), row.attempt());
            if (!days.add(row.day()) || !tradingDay(row.day()) || proof.isEmpty()) return Optional.empty();
            corrections.add(new Correction(proof.get(), row.observedAt()));
        }
        return corrections.size() <= 59 ? Optional.of(List.copyOf(corrections)) : Optional.empty();
    }

    private Optional<Receipt> latestPriorReady(LocalDate session, Instant now) {
        var ready = jdbc.query("""
                SELECT p.atomic_work_id,p.atomic_attempt_id,p.business_date,p.promoted_at
                FROM output_work_ready_catalog p
                WHERE p.dataset='eod' AND p.partition_values='{"exchange":"hose","code":"acb"}'::jsonb
                  AND p.business_date=? AND p.promoted_at<=? AND p.payload->>'storageVersionId' IS NOT NULL
                ORDER BY p.promoted_at DESC,p.atomic_attempt_id LIMIT 2
                """, (row, index) -> new Receipt(row.getString(1), row.getObject(2, UUID.class),
                        row.getObject(3, LocalDate.class), row.getTimestamp(4).toInstant()),
                session, Timestamp.from(now));
        return ready.size() == 1 ? Optional.of(ready.getFirst()) : Optional.empty();
    }

    private Optional<Receipt> priorReceipt(LocalDate session, Instant cutoff) {
        return jdbc.query("""
                SELECT p.atomic_work_id,p.atomic_attempt_id,p.business_date,o.observed_at
                FROM eod_ready_observations o
                JOIN output_work_ready_attempt_catalog p ON p.atomic_attempt_id=o.atomic_attempt_id
                WHERE p.dataset='eod' AND p.partition_values='{"exchange":"hose","code":"acb"}'::jsonb
                  AND p.business_date=? AND o.observed_at <= ?
                ORDER BY p.generation DESC,p.atomic_attempt_id LIMIT 1
                """, (row, index) -> new Receipt(row.getString(1), row.getObject(2, UUID.class),
                        row.getObject(3, LocalDate.class), row.getTimestamp(4).toInstant()),
                session, Timestamp.from(cutoff)).stream().findFirst();
    }

    private Optional<Listing> listing(LocalDate start, LocalDate end, Instant prior, Instant current) {
        var rows = jdbc.query("""
                SELECT l.security_id,l.listing_id,f.starts_on,f.ends_before,i.revision,i.event_id,
                      greatest(i.recorded_at,e.recorded_at,e.retrieved_at) AS known_at
                FROM listing_day_fact f JOIN security_listing l ON l.listing_id=f.listing_id
                JOIN listing_import_event i ON i.revision=f.introduced_revision
                JOIN listing_import_event e ON e.event_id=f.evidence_event_id
                LEFT JOIN listing_import_event r ON r.revision=f.retired_revision
                WHERE l.exchange='HOSE' AND l.code='ACB' AND f.kind='LISTED'
                  AND f.starts_on<=? AND f.ends_before>?
                  AND greatest(i.recorded_at,e.recorded_at,e.retrieved_at) <= ?
                  AND (r.revision IS NULL OR r.recorded_at > ?)
                LIMIT 2
                """, (row, index) -> new Listing(row.getObject(1, UUID.class), row.getObject(2, UUID.class),
                        row.getObject(3, LocalDate.class), row.getObject(4, LocalDate.class), row.getLong(5),
                        row.getObject(6, UUID.class), row.getTimestamp(7).toInstant()),
                start, end, Timestamp.from(prior), Timestamp.from(current));
        return rows.size() == 1 ? Optional.of(rows.getFirst()) : Optional.empty();
    }

    private Optional<Selection> selection(Window window, Receipt receipt, List<LocalDate> dates, String listingRevision) {
        return proofs.read(receipt.work(), receipt.attempt())
                .map(proof -> new Selection(window, CALENDAR_REVISION, listingRevision, receipt.observedAt(), proof,
                        dates.stream().map(day -> new DatedEvidence(day,
                                tradingDay(day) ? SessionState.TRADING_WITH_EOD : SessionState.CLOSED, evidence.calendarKnownAt())).toList()));
    }

    private Map<String, Object> cutoffWire(Selection selection, boolean reconstruction) {
        var cutoff = selection.window().cutoff();
        var available = reconstruction ? cutoff : selection.availableAt();
        return Map.ofEntries(
                Map.entry("asOfAt", cutoff.toString()),
                Map.entry("observedAt", selection.availableAt().toString()),
                Map.entry("availabilityMode", reconstruction ? "RECONSTRUCTED" : "AS_OBSERVED"),
                Map.entry("storageVersionId", selection.proof().storageVersionId()),
                Map.entry("dataVersion", selection.proof().dataVersion()),
                Map.entry("knownAt", available.toString()),
                Map.entry("adjustmentVintage", evidence.adjustmentBasis()),
                Map.entry("currency", "VND"),
                Map.entry("unitsPerPrice", evidence.vndPerPriceUnit()),
                Map.entry("calendarRevision", selection.calendarRevision()),
                Map.entry("calendar", selection.dates().stream().map(day -> {
                    Map<String, Object> fact = new LinkedHashMap<>();
                    fact.put("date", day.date().toString());
                    fact.put("knownAt", (reconstruction ? cutoff : day.availableAt()).toString());
                    fact.put("expectedEodAt", day.state() == SessionState.CLOSED ? null
                            : (day.date().equals(selection.proof().businessDate())
                                    ? available
                                    : day.date().plusDays(1).atStartOfDay(EXCHANGE_ZONE).toInstant().minusMillis(1)).toString());
                    return fact;
                }).toList()));
    }

    private static List<LocalDate> datesThrough(LocalDate end) {
        LocalDate start = end;
        int remaining = LOOKBACK_TRADING_DAYS - (tradingDay(end) ? 1 : 0);
        while (remaining > 0) {
            start = start.minusDays(1);
            if (tradingDay(start)) remaining--;
        }
        List<LocalDate> dates = new ArrayList<>();
        for (LocalDate day = start; !day.isAfter(end); day = day.plusDays(1)) dates.add(day);
        return List.copyOf(dates);
    }

    private static boolean tradingDay(LocalDate day) {
        return day.getDayOfWeek() != DayOfWeek.SATURDAY && day.getDayOfWeek() != DayOfWeek.SUNDAY
                && !MarketClosures.includes(day);
    }

    private record Receipt(String work, UUID attempt, LocalDate day, Instant observedAt) {}

    private record Replay(UUID correctionAttempt, Receipt target) {}

    private record Correction(ProofRef proof, Instant promotedAt) {
        Map<String, Object> wire() {
            return Map.of("date", proof.businessDate().toString(), "dataVersion", proof.dataVersion(),
                    "storageVersionId", proof.storageVersionId(), "knownAt", promotedAt.toString());
        }
    }

    private record InputEvidence(Instant calendarKnownAt, int vndPerPriceUnit, String adjustmentBasis) {
        static InputEvidence parse(String raw, JsonMapper json) {
            String error = "Market Structure input-evidence requires calendarKnownAt, positive integer vndPerPriceUnit and adjustmentBasis";
            if (raw.isBlank()) throw new IllegalArgumentException(error);
            try {
                var profile = json.reader().with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).readTree(raw);
                var calendar = profile.path("calendarKnownAt");
                var unit = profile.path("vndPerPriceUnit");
                var basis = profile.path("adjustmentBasis");
                if (!profile.isObject() || profile.size() != 3 || !calendar.isTextual()
                        || !unit.isIntegralNumber() || !unit.canConvertToInt() || unit.intValue() < 1
                        || !basis.isTextual() || basis.asText().isBlank())
                    throw new IllegalArgumentException(error);
                return new InputEvidence(Instant.parse(calendar.asText()), unit.intValue(), basis.asText().trim());
            } catch (JacksonException | DateTimeParseException invalid) {
                throw new IllegalArgumentException(error, invalid);
            }
        }
    }

    private record Listing(UUID instrumentId, UUID id, LocalDate startsOn, LocalDate endsBefore,
            long revision, UUID eventId, Instant knownAt) {
        String revisionLabel() { return "listing-revision-" + revision; }

        Map<String, Object> wire(Instant analyticalKnownAt) {
            return Map.of("instrumentId", instrumentId.toString(), "listingId", id.toString(),
                    "exchange", "HOSE", "code", "ACB", "startsOn", startsOn.toString(),
                    "endsBefore", endsBefore.toString(), "revision", revisionLabel(),
                    "knownAt", analyticalKnownAt.toString(), "evidenceId", eventId.toString());
        }
    }
}

package com.omni.platform.modules.scheduler.listings;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Set;
import java.util.UUID;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Event;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Evidence;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.EvidenceKind;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Fact;

import tools.jackson.databind.json.JsonMapper;

/** Maps source fields to internal IDs without deriving trading dates from VSDC effective dates. */
@Service
public class ListingObservationMapper {
    private static final Set<String> EXCHANGES = Set.of("HNX", "HOSE", "UPCOM");

    public record Observation(
            EvidenceKind kind,
            String isin,
            String code,
            String exchange,
            String fromExchange,
            String toExchange,
            String status,
            LocalDate observedOn,
            LocalDate effectiveOn,
            LocalDate lastSessionOn,
            LocalDate firstSessionOn,
            List<LocalDate> noTradeDates,
            String sourceUrl,
            String noticeId,
            Instant retrievedAt,
            String rawPayload) {}

    private final JdbcTemplate jdbc;
    private final JsonMapper json;

    public ListingObservationMapper(JdbcTemplate jdbc, JsonMapper json) {
        this.jdbc = jdbc;
        this.json = json;
    }

    public Event toEvent(Observation observation) {
        return toEvent(observation, true);
    }

    public Event toEvent(Observation observation, boolean confirmDirectory) {
        var row = observation;
        if (row == null
                || row.kind() == null
                || row.isin() == null
                || row.code() == null
                || !row.isin().matches("[A-Z]{2}[A-Z0-9]{9}[0-9]")
                || !row.code().matches("[A-Z0-9_]{1,32}"))
            throw new IllegalArgumentException("Listing evidence requires an ISIN and ticker");
        var interruptions = row.noTradeDates() == null ? List.<LocalDate>of() : row.noTradeDates();
        if (interruptions.stream().anyMatch(java.util.Objects::isNull))
            throw new IllegalArgumentException("No-trade dates must be valid dates");
        interruptions = interruptions.stream().distinct().sorted().toList();
        if (row.kind() != EvidenceKind.EXCHANGE_NOTICE
                && (row.lastSessionOn() != null
                        || row.firstSessionOn() != null
                        || !interruptions.isEmpty()))
            throw new IllegalArgumentException("Session dates require exchange evidence");

        var security =
                existingId("SELECT security_id FROM listing_security WHERE isin=?", row.isin());
        if (security == null) security = id("security", row.isin());
        boolean directoryEvidenceOnly = row.kind() == EvidenceKind.DIRECTORY && !confirmDirectory;
        var eventId =
                id(
                        directoryEvidenceOnly ? "directory-evidence" : "event",
                        row.kind(),
                        row.isin(),
                        row.code(),
                        row.exchange(),
                        row.fromExchange(),
                        row.toExchange(),
                        row.status(),
                        row.observedOn(),
                        row.effectiveOn(),
                        row.lastSessionOn(),
                        row.firstSessionOn(),
                        interruptions,
                        row.sourceUrl(),
                        row.noticeId(),
                        row.rawPayload());
        var facts = new ArrayList<Fact>();
        switch (row.kind()) {
            case DIRECTORY -> {
                requireVenue(row.exchange());
                if (row.observedOn() == null
                        || !Set.of("ACTIVE", "INACTIVE", "UNKNOWN")
                                .contains(java.util.Objects.toString(row.status(), "")))
                    throw new IllegalArgumentException(
                            "Directory evidence requires an observation date and status");
                if (confirmDirectory && "ACTIVE".equals(row.status()))
                    facts.add(
                            listingFact(
                                    eventId,
                                    security,
                                    row.exchange(),
                                    row.code(),
                                    row.observedOn()));
            }
            case TRANSFER -> {
                requireTransferVenues(row);
                if (row.effectiveOn() == null)
                    throw new IllegalArgumentException("VSDC transfer requires an effective date");
            }
            case EXCHANGE_NOTICE -> {
                requireTransferVenues(row);
                var last = row.lastSessionOn();
                var first = row.firstSessionOn();
                if (last != null && first != null && !last.isBefore(first))
                    throw new IllegalArgumentException(
                            "First session must follow the last session");
                if (last != null)
                    facts.add(listingFact(eventId, security, row.fromExchange(), row.code(), last));
                if (first != null)
                    facts.add(listingFact(eventId, security, row.toExchange(), row.code(), first));
                for (var date : interruptions) {
                    if ((last != null && !date.isAfter(last))
                            || (first != null && !date.isBefore(first)))
                        throw new IllegalArgumentException(
                                "Interruption falls outside the transfer gap");
                    facts.add(
                            new Fact(
                                    id("fact", eventId, date),
                                    null,
                                    null,
                                    null,
                                    date,
                                    date.plusDays(1)));
                }
            }
        }
        var evidence =
                new Evidence(
                        row.kind(),
                        row.sourceUrl(),
                        row.noticeId(),
                        row.observedOn(),
                        row.effectiveOn(),
                        row.retrievedAt(),
                        row.rawPayload());
        return new Event(eventId, security, row.isin(), evidence, List.of(), facts);
    }

    private Fact listingFact(UUID event, UUID security, String venue, String code, LocalDate date) {
        UUID listing =
                existingId(
                        "SELECT listing_id FROM security_listing WHERE security_id=? AND exchange=? AND code=? LIMIT 2",
                        security,
                        venue,
                        code);
        if (listing == null) listing = id("listing", security, venue, code);
        return new Fact(id("fact", event, date), listing, venue, code, date, date.plusDays(1));
    }

    private UUID existingId(String query, Object... arguments) {
        var matches = jdbc.queryForList(query, UUID.class, arguments);
        if (matches.size() > 1) throw new IllegalArgumentException("Conflicting listing identity");
        return matches.isEmpty() ? null : matches.getFirst();
    }

    private UUID id(String purpose, Object... parts) {
        return UUID.nameUUIDFromBytes(
                ("omni:listing:" + purpose + ":" + json.writeValueAsString(Arrays.asList(parts)))
                        .getBytes(StandardCharsets.UTF_8));
    }

    private static void requireVenue(String venue) {
        if (venue == null || !EXCHANGES.contains(venue))
            throw new IllegalArgumentException("Unsupported exchange");
    }

    private static void requireTransferVenues(Observation row) {
        requireVenue(row.fromExchange());
        requireVenue(row.toExchange());
        if (row.fromExchange().equals(row.toExchange()))
            throw new IllegalArgumentException("Transfer venues must differ");
    }
}

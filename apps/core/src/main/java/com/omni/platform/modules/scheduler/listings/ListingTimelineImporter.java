package com.omni.platform.modules.scheduler.listings;

import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Instant;
import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HexFormat;
import java.util.List;
import java.util.Objects;
import java.util.UUID;
import java.util.regex.Pattern;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionTemplate;

import tools.jackson.databind.json.JsonMapper;

/** Internal entry point for applying reviewed events. It never retrieves or approves evidence. */
@Service
public class ListingTimelineImporter {
    private static final Pattern ISIN = Pattern.compile("[A-Z]{2}[A-Z0-9]{9}[0-9]");
    private static final Pattern CODE = Pattern.compile("[A-Z0-9_]{1,32}");
    private static final List<String> EXCHANGES = List.of("HNX", "HOSE", "UPCOM");
    private static final JsonMapper JSON = new JsonMapper();

    public enum EvidenceKind {
        DIRECTORY,
        TRANSFER,
        EXCHANGE_NOTICE
    }

    public enum Status {
        APPLICABLE,
        DUPLICATE,
        CONFLICT,
        INCOMPLETE,
        OUT_OF_SCOPE
    }

    public record Evidence(
            EvidenceKind kind,
            String sourceUrl,
            String noticeId,
            LocalDate observedOn,
            LocalDate effectiveOn,
            Instant retrievedAt,
            String rawPayload) {}

    /** A fact without a listing is an explicitly confirmed full-day interruption. */
    public record Fact(
            UUID factId,
            UUID listingId,
            String exchange,
            String code,
            LocalDate startsOn,
            LocalDate endsBefore) {}

    public record Event(
            UUID eventId,
            UUID securityId,
            String isin,
            Evidence evidence,
            List<UUID> retireFactIds,
            List<Fact> facts) {
        public Event {
            retireFactIds = List.copyOf(retireFactIds);
            facts = List.copyOf(facts);
        }
    }

    public record Item(Event event, Status status, String reason, long expectedRevision) {}

    /** Constructed only by dryRun and bound to its exact event list and revision sequence. */
    public static final class Plan {
        private final List<Item> items;

        private Plan(List<Item> items) {
            this.items = List.copyOf(items);
        }

        public List<Item> items() {
            return items;
        }
    }

    private record Receipt(String digest, long revision) {}

    private record Listing(UUID securityId, UUID listingId, String exchange, String code) {}

    private record ActiveFact(UUID securityId, Fact fact) {}

    private final JdbcTemplate jdbc;
    private final TransactionTemplate review;
    private final TransactionTemplate write;

    public ListingTimelineImporter(JdbcTemplate jdbc, PlatformTransactionManager manager) {
        this.jdbc = jdbc;
        review = new TransactionTemplate(manager);
        review.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
        review.setIsolationLevel(TransactionDefinition.ISOLATION_REPEATABLE_READ);
        review.setReadOnly(true);
        write = new TransactionTemplate(manager);
        write.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
        write.setIsolationLevel(TransactionDefinition.ISOLATION_READ_COMMITTED);
    }

    public Plan dryRun(List<Event> events) {
        var input = List.copyOf(events);
        return review.execute(
                transaction -> {
                    long head = head();
                    var preceding = new ArrayList<Event>();
                    var items = new ArrayList<Item>();
                    for (Event event : input) {
                        Item item = assess(event, head, preceding);
                        items.add(item);
                        if (item.status() == Status.APPLICABLE) {
                            preceding.add(event);
                            head++;
                        }
                    }
                    return new Plan(items);
                });
    }

    /** Each event and its receipt commit together. Reapplying a plan resumes its committed prefix. */
    public List<Long> apply(Plan plan) {
        if (plan.items().stream()
                .anyMatch(
                        item ->
                                item.status() != Status.APPLICABLE
                                        && item.status() != Status.DUPLICATE)) {
            throw new IllegalArgumentException("Listing import plan contains unresolved events");
        }
        return applyItems(plan.items());
    }

    /** Provider sync can apply supported evidence even when other observations require review. */
    public List<Long> applyApplicable(Plan plan) {
        return applyItems(
                plan.items().stream()
                        .filter(
                                item ->
                                        item.status() == Status.APPLICABLE
                                                || item.status() == Status.DUPLICATE)
                        .toList());
    }

    private List<Long> applyItems(List<Item> items) {
        var revisions = new ArrayList<Long>();
        for (Item item : items) {
            revisions.add(write.execute(transaction -> applyItem(item)));
        }
        return List.copyOf(revisions);
    }

    private long applyItem(Item expected) {
        // Serialize revision assignment and overlap validation across importer instances.
        jdbc.queryForList("SELECT pg_advisory_xact_lock(21410, 28)");
        Event event = expected.event();
        Receipt receipt = receipt(event.eventId());
        if (receipt != null && receipt.digest().equals(eventDigest(event)))
            return receipt.revision();

        long head = head();
        Item actual = assess(event, head, List.of());
        if (expected.expectedRevision() != head
                || actual.status() != Status.APPLICABLE
                || expected.status() != Status.APPLICABLE) {
            throw new IllegalStateException(
                    "Listing import plan is stale or conflicting: " + event.eventId());
        }
        long revision = head + 1;
        jdbc.update(
                "INSERT INTO listing_security(security_id,isin) VALUES (?,?) ON CONFLICT DO NOTHING",
                event.securityId(),
                event.isin());
        Evidence evidence = event.evidence();
        jdbc.update(
                """
                INSERT INTO listing_import_event(event_id,security_id,event_digest,revision,evidence_kind,
                    source_url,notice_id,observed_on,effective_on,retrieved_at,source_digest,raw_payload)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                event.eventId(),
                event.securityId(),
                eventDigest(event),
                revision,
                evidence.kind().name(),
                evidence.sourceUrl(),
                evidence.noticeId(),
                evidence.observedOn(),
                evidence.effectiveOn(),
                OffsetDateTime.ofInstant(evidence.retrievedAt(), ZoneOffset.UTC),
                digest(evidence.rawPayload()),
                evidence.rawPayload());
        for (UUID retired : event.retireFactIds()) {
            jdbc.update(
                    "UPDATE listing_day_fact SET retired_revision=? WHERE fact_id=?",
                    revision,
                    retired);
        }
        for (Fact fact : event.facts()) {
            if (fact.listingId() != null) {
                jdbc.update(
                        """
                        INSERT INTO security_listing(listing_id,security_id,exchange,code)
                        VALUES (?,?,?,?) ON CONFLICT DO NOTHING
                        """,
                        fact.listingId(),
                        event.securityId(),
                        fact.exchange(),
                        fact.code());
            }
            jdbc.update(
                    """
                    INSERT INTO listing_day_fact(fact_id,security_id,listing_id,kind,starts_on,ends_before,
                        evidence_event_id,introduced_revision) VALUES (?,?,?,?,?,?,?,?)
                    """,
                    fact.factId(),
                    event.securityId(),
                    fact.listingId(),
                    fact.listingId() == null ? "NO_TRADE" : "LISTED",
                    fact.startsOn(),
                    fact.endsBefore(),
                    event.eventId(),
                    revision);
        }
        return revision;
    }

    private Item assess(Event event, long head, List<Event> preceding) {
        String issue = incompleteReason(event);
        if (issue != null) return new Item(event, Status.INCOMPLETE, issue, head);
        if (event.facts().stream()
                .anyMatch(
                        fact -> fact.listingId() != null && !EXCHANGES.contains(fact.exchange()))) {
            return new Item(event, Status.OUT_OF_SCOPE, "Unsupported exchange", head);
        }
        Receipt stored = receipt(event.eventId());
        String previousDigest =
                stored == null
                        ? preceding.stream()
                                .filter(previous -> previous.eventId().equals(event.eventId()))
                                .findFirst()
                                .map(ListingTimelineImporter::eventDigest)
                                .orElse(null)
                        : stored.digest();
        if (previousDigest != null) {
            return eventDigest(event).equals(previousDigest)
                    ? new Item(event, Status.DUPLICATE, "Event already reviewed", head)
                    : new Item(
                            event,
                            Status.CONFLICT,
                            "Event ID is bound to different evidence",
                            head);
        }
        issue = conflictReason(event, preceding);
        return issue == null
                ? new Item(event, Status.APPLICABLE, "Reviewed evidence", head)
                : new Item(event, Status.CONFLICT, issue, head);
    }

    private static String incompleteReason(Event event) {
        Evidence evidence = event.evidence();
        if (event.eventId() == null
                || event.securityId() == null
                || event.isin() == null
                || !ISIN.matcher(event.isin()).matches())
            return "Verified security identity is required";
        if (evidence == null
                || evidence.kind() == null
                || !validSource(evidence.sourceUrl())
                || evidence.retrievedAt() == null
                || evidence.rawPayload() == null
                || evidence.rawPayload().isBlank())
            return "Source and captured evidence are required";
        if (evidence.kind() == EvidenceKind.TRANSFER) {
            return evidence.effectiveOn() != null
                            && event.facts().isEmpty()
                            && event.retireFactIds().isEmpty()
                    ? null
                    : "Transfer evidence requires an effective date and cannot change session facts";
        }
        if (evidence.kind() == EvidenceKind.DIRECTORY
                && (evidence.observedOn() == null
                        || event.facts().size() > 1
                        || !event.retireFactIds().isEmpty())) {
            return "Directory evidence may only confirm its observed day";
        }
        if (event.facts().isEmpty() && evidence.kind() != EvidenceKind.DIRECTORY)
            return "Confirmed coverage is required";
        for (Fact fact : event.facts()) {
            if (fact.factId() == null
                    || fact.startsOn() == null
                    || fact.endsBefore() == null
                    || !fact.startsOn().isBefore(fact.endsBefore())
                    || (fact.listingId() == null
                            ? fact.exchange() != null || fact.code() != null
                            : fact.exchange() == null
                                    || fact.code() == null
                                    || !CODE.matcher(fact.code()).matches())) {
                return "A fact requires a finite nonempty range and a valid listing or interruption";
            }
            if (evidence.kind() == EvidenceKind.DIRECTORY
                    && (fact.listingId() == null
                            || !fact.startsOn().equals(evidence.observedOn())
                            || fact.endsBefore().toEpochDay() - fact.startsOn().toEpochDay()
                                    != 1)) {
                return "Directory evidence only supports listing coverage on the observed day";
            }
        }
        return null;
    }

    private String conflictReason(Event event, List<Event> preceding) {
        if (Boolean.TRUE.equals(
                        jdbc.queryForObject(
                                """
                SELECT EXISTS(SELECT 1 FROM listing_security WHERE (security_id=? OR isin=?)
                    AND NOT (security_id=? AND isin=?))
                """,
                                Boolean.class,
                                event.securityId(),
                                event.isin(),
                                event.securityId(),
                                event.isin()))
                || preceding.stream()
                        .anyMatch(
                                previous ->
                                        previous.securityId().equals(event.securityId())
                                                != previous.isin().equals(event.isin())))
            return "Conflicting security or ISIN mapping";

        var active = new ArrayList<>(activeFacts("f.security_id=?", event.securityId()));
        for (Fact fact : event.facts()) {
            if (fact.listingId() != null)
                active.addAll(
                        activeFacts("l.exchange=? AND l.code=?", fact.exchange(), fact.code()));
        }
        for (Event previous : preceding) {
            active.removeIf(row -> previous.retireFactIds().contains(row.fact().factId()));
            previous.facts()
                    .forEach(fact -> active.add(new ActiveFact(previous.securityId(), fact)));
        }
        for (UUID retired : event.retireFactIds()) {
            if (active.stream()
                    .noneMatch(
                            row ->
                                    row.securityId().equals(event.securityId())
                                            && row.fact().factId().equals(retired)))
                return "Retirement must name an active fact for this security";
            active.removeIf(row -> row.fact().factId().equals(retired));
        }
        var newFacts = new ArrayList<Fact>();
        for (Fact fact : event.facts()) {
            if (factExists(fact.factId())
                    || preceding.stream()
                            .flatMap(e -> e.facts().stream())
                            .anyMatch(previous -> previous.factId().equals(fact.factId()))
                    || newFacts.stream()
                            .anyMatch(previous -> previous.factId().equals(fact.factId()))) {
                return "Fact ID already exists";
            }
            if (fact.listingId() != null) {
                var candidate =
                        new Listing(
                                event.securityId(), fact.listingId(), fact.exchange(), fact.code());
                Listing stored = existingListing(fact.listingId());
                if ((stored != null && !stored.equals(candidate))
                        || preceding.stream()
                                .anyMatch(
                                        previous ->
                                                previous.facts().stream()
                                                        .anyMatch(
                                                                row ->
                                                                        conflictsWithListing(
                                                                                candidate,
                                                                                previous
                                                                                        .securityId(),
                                                                                row)))
                        || newFacts.stream()
                                .anyMatch(
                                        row ->
                                                conflictsWithListing(
                                                        candidate, event.securityId(), row))) {
                    return "Listing ID is bound to another identity or market key";
                }
            }
            if (active.stream()
                    .anyMatch(
                            row ->
                                    overlaps(fact, row.fact())
                                            && (row.securityId().equals(event.securityId())
                                                    || sameMarketKey(fact, row.fact())))) {
                return "Confirmed dates overlap for this security or exchange and code";
            }
            newFacts.add(fact);
            active.add(new ActiveFact(event.securityId(), fact));
        }
        return null;
    }

    private List<ActiveFact> activeFacts(String fixedPredicate, Object... parameters) {
        return jdbc.query(
                """
                SELECT f.security_id, f.fact_id, f.listing_id, l.exchange, l.code, f.starts_on, f.ends_before
                FROM listing_day_fact f LEFT JOIN security_listing l ON l.listing_id=f.listing_id
                WHERE f.retired_revision IS NULL AND (%s)
                """
                        .formatted(fixedPredicate),
                (rs, row) ->
                        new ActiveFact(
                                rs.getObject("security_id", UUID.class),
                                new Fact(
                                        rs.getObject("fact_id", UUID.class),
                                        rs.getObject("listing_id", UUID.class),
                                        rs.getString("exchange"),
                                        rs.getString("code"),
                                        rs.getObject("starts_on", LocalDate.class),
                                        rs.getObject("ends_before", LocalDate.class))),
                parameters);
    }

    private long head() {
        return jdbc.queryForObject(
                "SELECT COALESCE(max(revision), 0) FROM listing_import_event", Long.class);
    }

    private Receipt receipt(UUID eventId) {
        return jdbc
                .query(
                        "SELECT event_digest,revision FROM listing_import_event WHERE event_id=?",
                        (rs, row) -> new Receipt(rs.getString(1), rs.getLong(2)),
                        eventId)
                .stream()
                .findFirst()
                .orElse(null);
    }

    private boolean factExists(UUID id) {
        return Boolean.TRUE.equals(
                jdbc.queryForObject(
                        "SELECT EXISTS(SELECT 1 FROM listing_day_fact WHERE fact_id=?)",
                        Boolean.class,
                        id));
    }

    private Listing existingListing(UUID id) {
        return jdbc
                .query(
                        "SELECT security_id,exchange,code FROM security_listing WHERE listing_id=?",
                        (rs, row) ->
                                new Listing(
                                        rs.getObject(1, UUID.class),
                                        id,
                                        rs.getString(2),
                                        rs.getString(3)),
                        id)
                .stream()
                .findFirst()
                .orElse(null);
    }

    private static boolean conflictsWithListing(Listing listing, UUID securityId, Fact fact) {
        return listing.listingId().equals(fact.listingId())
                && !listing.equals(
                        new Listing(securityId, fact.listingId(), fact.exchange(), fact.code()));
    }

    private static boolean overlaps(Fact left, Fact right) {
        return left.startsOn().isBefore(right.endsBefore())
                && right.startsOn().isBefore(left.endsBefore());
    }

    private static boolean sameMarketKey(Fact left, Fact right) {
        return left.listingId() != null
                && right.listingId() != null
                && left.exchange().equals(right.exchange())
                && left.code().equals(right.code());
    }

    private static boolean validSource(String source) {
        if (source == null) return false;
        try {
            URI uri = URI.create(source);
            return uri.getHost() != null
                    && uri.getUserInfo() == null
                    && ("https".equalsIgnoreCase(uri.getScheme())
                            || "http".equalsIgnoreCase(uri.getScheme()));
        } catch (IllegalArgumentException invalid) {
            return false;
        }
    }

    private static String eventDigest(Event event) {
        Evidence evidence = event.evidence();
        var facts =
                event.facts().stream()
                        .sorted(Comparator.comparing(Fact::factId))
                        .map(
                                fact ->
                                        Arrays.asList(
                                                fact.factId(),
                                                fact.listingId(),
                                                fact.exchange(),
                                                fact.code(),
                                                fact.startsOn().toString(),
                                                fact.endsBefore().toString()))
                        .toList();
        return digest(
                JSON.writeValueAsString(
                        Arrays.asList(
                                "listing-event-v1",
                                event.securityId(),
                                event.isin(),
                                evidence.kind().name(),
                                evidence.sourceUrl(),
                                evidence.noticeId(),
                                Objects.toString(evidence.observedOn(), null),
                                Objects.toString(evidence.effectiveOn(), null),
                                digest(evidence.rawPayload()),
                                event.retireFactIds().stream().sorted().toList(),
                                facts)));
    }

    private static String digest(String value) {
        try {
            return HexFormat.of()
                    .formatHex(
                            MessageDigest.getInstance("SHA-256")
                                    .digest(value.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException(impossible);
        }
    }
}

package com.omni.platform;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;

import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter;
import com.omni.platform.modules.scheduler.listings.ListingObservationMapper;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Event;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Evidence;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.EvidenceKind;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Fact;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Status;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.ConfirmedListing;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.ConfirmedNoTrade;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.Unknown;
import com.omni.platform.modules.scheduler.listings.ListingConsumer;
import com.omni.platform.shared.infrastructure.mapper.JsonMapperConfig;

@Testcontainers
class ListingTimelinePostgresTest {
    @Container
    static final PostgreSQLContainer<?> POSTGRES = new PostgreSQLContainer<>("postgres:16-alpine");

    private static final Instant RETRIEVED_AT = Instant.parse("2026-12-07T03:00:00Z");

    private static JdbcTemplate jdbc;
    private static ListingTimelineImporter importer;
    private static ListingTimelineResolver resolver;

    @BeforeAll
    static void migrate() {
        var dataSource =
                new DriverManagerDataSource(
                        POSTGRES.getJdbcUrl(), POSTGRES.getUsername(), POSTGRES.getPassword());
        var migrations =
                Flyway.configure()
                        .dataSource(dataSource)
                        .locations(
                                "filesystem:"
                                        + Path.of("../../database/migrations").toAbsolutePath());
        migrations.target("27").load().migrate();
        migrations.target("28").load().migrate();
        jdbc = new JdbcTemplate(dataSource);
        importer = new ListingTimelineImporter(jdbc, new DataSourceTransactionManager(dataSource));
        resolver = new ListingTimelineResolver(jdbc);
    }

    @Test
    void managementShowsLatestEvidenceAndTransfersWithoutCreatingSessions() {
        var id = UUID.randomUUID();
        String isin = "VN000000ZQX1";
        for (int day : List.of(21, 22, 23)) {
            boolean transfer = day == 23;
            String raw =
                    transfer
                            ? "[\"ZQX\",\"VN000000ZQX1\",\"Bank\",\"HNX\",\"HOSE\",\"date\",\"notice\"]"
                            : "[\"ZQX\",\"VN000000ZQX1\",\"Bank\",\"\",\""
                                    + (day == 21 ? "HNX" : "HOSE")
                                    + "\",\"\",\"Unknown\"]";
            var evidence =
                    new Evidence(
                            transfer ? EvidenceKind.TRANSFER : EvidenceKind.DIRECTORY,
                            "https://example.invalid/listing",
                            "zqx" + day,
                            transfer ? null : date(day),
                            transfer ? date(day) : null,
                            RETRIEVED_AT,
                            raw);
            apply(event(id, isin, evidence, List.of()));
        }
        var api =
                new com.omni.platform.modules.scheduler.listings.ListingManagementController(
                        jdbc.getDataSource());
        var directory = api.read("zqx", "HOSE", false, 0);
        assertThat((List<?>) directory.get("items")).hasSize(1);
        assertThat((List<?>) api.read("zqx", "HNX", false, 0).get("items")).isEmpty();
        assertThat((List<?>) api.read("zqx", "HOSE", true, 0).get("items")).hasSize(1);
        assertThat((List<?>) api.read("zqx", "", false, 1).get("items")).isEmpty();
        assertThatThrownBy(() -> api.read("", "bad", false, 0))
                .isInstanceOf(RuntimeException.class);
    }

    @Test
    void v28CreatesSecurityListingWithItsIndexAndDependentForeignKey() {
        assertThat(
                        jdbc.queryForObject(
                                "SELECT to_regclass('security_listing')::text", String.class))
                .isEqualTo("security_listing");
        assertThat(
                        jdbc.queryForObject(
                                "SELECT to_regclass('reviewed_listing')::text", String.class))
                .isNull();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT to_regclass('security_listing_exchange_code_idx')::text",
                                String.class))
                .isEqualTo("security_listing_exchange_code_idx");
        assertThat(
                        jdbc.queryForObject(
                                """
                                SELECT EXISTS(SELECT 1 FROM pg_constraint WHERE contype='f'
                                    AND conrelid='listing_day_fact'::regclass
                                    AND confrelid='security_listing'::regclass)
                                """,
                                Boolean.class))
                .isTrue();
    }

    @Test
    void reviewedKafkaBatchPersistsTimelineAndReplayKeepsItsRevision() throws Exception {
        var payload =
                Files.readString(
                        Path.of("../../libs/contracts/fixtures/reviewed-listing-batch-v1.json"));
        var notices = mock(ApplicationEventPublisher.class);
        var json = new JsonMapperConfig().jsonMapper();
        var consumer =
                new ListingConsumer(
                        notices, importer, new ListingObservationMapper(jdbc, json), json, jdbc);
        var topic = "topic-import-listings";
        var key = "reviewed-listing-timeline";
        UUID security = UUID.fromString("ba720000-0000-4000-8000-000000000003");
        consumer.accept(
                new ConsumerRecord<>(
                        topic,
                        0,
                        1,
                        key,
                        payload.replace("\"schemaVersion\": 1", "\"schemaVersion\": 2")));
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM listing_import_event WHERE security_id=?",
                                Long.class,
                                security))
                .isZero();
        consumer.accept(new ConsumerRecord<>(topic, 0, 2, key, payload));
        long revision =
                jdbc.queryForObject(
                        "SELECT revision FROM listing_import_event WHERE security_id=?",
                        Long.class,
                        security);
        consumer.accept(new ConsumerRecord<>(topic, 0, 3, key, payload));
        consumer.accept(
                new ConsumerRecord<>(
                        topic,
                        0,
                        4,
                        key,
                        payload.replace(
                                "Synthetic reviewed listing evidence", "Conflicting evidence")));
        assertThat(
                        jdbc.queryForList(
                                "SELECT revision FROM listing_import_event WHERE security_id=?",
                                Long.class,
                                security))
                .containsExactly(revision);
        assertListing(security, date(24), revision, "HNX");
        assertThat(resolver.resolve(security, date(25), revision))
                .isInstanceOf(ConfirmedNoTrade.class);
        assertListing(security, date(26), revision, "HOSE");
        verify(notices, times(2)).publishEvent(any(Object.class));
    }

    @Test
    void resolvedTransferKeepsOneIdentityAndOldRevisionsSurviveCorrectionAndReplay() {
        UUID security = UUID.randomUUID();
        String isin = "VN000000ZXT1";
        Fact hnx = listing(UUID.randomUUID(), "HNX", "ZXT", date(23), date(25));
        Fact gap = new Fact(UUID.randomUUID(), null, null, null, date(25), date(26));
        Fact hose = listing(UUID.randomUUID(), "HOSE", "ZXT", date(26), date(28));
        Event transfer = event(security, isin, notice("zxt-switch"), List.of(), hnx, gap, hose);

        var originalPlan = importer.dryRun(List.of(transfer));
        assertThat(originalPlan.items().getFirst().status().name()).isEqualTo("APPLICABLE");
        assertThat(eventCount(security)).isZero();
        long originalRevision = importer.apply(originalPlan).getFirst();

        assertListing(security, date(23), originalRevision, "HNX");
        assertListing(security, date(24), originalRevision, "HNX");
        assertThat(resolver.resolve(security, date(25), originalRevision))
                .isInstanceOf(ConfirmedNoTrade.class);
        assertListing(security, date(26), originalRevision, "HOSE");
        assertListing(security, date(27), originalRevision, "HOSE");
        assertThat(resolver.resolve(security, date(28), originalRevision))
                .isInstanceOf(Unknown.class);

        Fact shortened = listing(hnx.listingId(), "HNX", "ZXT", date(23), date(24));
        Event correction =
                event(security, isin, notice("zxt-correction"), List.of(hnx.factId()), shortened);
        long correctedRevision = apply(correction);

        assertThat(correctedRevision).isGreaterThan(originalRevision);
        assertListing(security, date(23), correctedRevision, "HNX");
        assertThat(resolver.resolve(security, date(24), correctedRevision))
                .isInstanceOf(Unknown.class);
        assertListing(security, date(24), originalRevision, "HNX");
        assertThat(importer.apply(originalPlan)).containsExactly(originalRevision);
        assertThat(eventCount(security)).isEqualTo(2);
        assertThat(resolver.resolve(security, date(24), correctedRevision))
                .isInstanceOf(Unknown.class);
    }

    @Test
    void automaticBatchStoresStaleVenueAsEvidenceAndSkipsMalformedPeer() {
        UUID security = UUID.randomUUID();
        String isin = "VN000000STS1";
        apply(
                event(
                        security,
                        isin,
                        notice("confirmed-switch"),
                        List.of(),
                        listing(UUID.randomUUID(), "HNX", "STS", date(24), date(25)),
                        listing(UUID.randomUUID(), "HOSE", "STS", date(26), date(27))));

        var json = new JsonMapperConfig().jsonMapper();
        var consumer =
                new ListingConsumer(
                        mock(ApplicationEventPublisher.class),
                        importer,
                        new ListingObservationMapper(jdbc, json),
                        json,
                        jdbc);
        String payload =
                """
                {"schemaVersion":2,"batchId":"ba720000-0000-4000-8000-000000000001",
                 "syncRequestId":"ba720000-0000-4000-8000-000000000002","observations":[
                    {"kind":"TRANSFER","effectiveOn":"broken-date"},
                    {"kind":"DIRECTORY","isin":"VN000000STS1","code":"STS","exchange":"HNX",
                     "status":"ACTIVE","observedOn":"2026-11-27","retrievedAt":"2026-11-27T10:00:00Z",
                     "sourceUrl":"https://example.invalid/stale","rawPayload":"stale HNX directory"}
                 ]}
                """;
        consumer.accept(new ConsumerRecord<>("topic-import-listings", 0, 1, "listings", payload));
        long revision =
                jdbc.queryForObject("SELECT max(revision) FROM listing_import_event", Long.class);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT raw_payload FROM listing_import_event WHERE revision=?",
                                String.class,
                                revision))
                .isEqualTo("stale HNX directory");
        assertListing(security, date(24), revision, "HNX");
        assertListing(security, date(26), revision, "HOSE");
        assertThat(resolver.resolve(security, date(27), revision))
                .isInstanceOf(ListingTimelineResolver.Unknown.class);
    }

    @Test
    void directoryObservationCoversOnlyTheObservedDayAndTransferDateDoesNotProveTrading() {
        UUID directorySecurity = UUID.randomUUID();
        Evidence directory =
                new Evidence(
                        EvidenceKind.DIRECTORY,
                        "https://example.invalid/synthetic-directory",
                        null,
                        date(26),
                        null,
                        RETRIEVED_AT,
                        "{\"synthetic\":true,\"code\":\"OBS\"}");
        long observedRevision =
                apply(
                        event(
                                directorySecurity,
                                "VN000000OBS1",
                                directory,
                                List.of(),
                                listing(UUID.randomUUID(), "UPCOM", "OBS", date(26), date(27))));

        assertThat(resolver.resolve(directorySecurity, date(25), observedRevision))
                .isInstanceOf(Unknown.class);
        assertListing(directorySecurity, date(26), observedRevision, "UPCOM");
        assertThat(resolver.resolve(directorySecurity, date(27), observedRevision))
                .isInstanceOf(Unknown.class);

        UUID transferSecurity = UUID.randomUUID();
        Evidence transfer =
                new Evidence(
                        EvidenceKind.TRANSFER,
                        "https://example.invalid/synthetic-transfer",
                        "transfer-only",
                        null,
                        date(25),
                        RETRIEVED_AT,
                        "{\"synthetic\":true,\"from\":\"HNX\",\"to\":\"HOSE\"}");
        long transferRevision = apply(event(transferSecurity, "VN000000TRF1", transfer, List.of()));
        assertThat(resolver.resolve(transferSecurity, date(25), transferRevision))
                .isInstanceOf(Unknown.class);
    }

    @Test
    void conflictingCodeCoverageAndStalePlansDoNotPublishFacts() {
        UUID acceptedSecurity = UUID.randomUUID();
        var accepted =
                event(
                        acceptedSecurity,
                        "VN000000DUP1",
                        notice("dup-first"),
                        List.of(),
                        listing(UUID.randomUUID(), "HOSE", "DUP", date(23), date(26)));
        UUID conflictingSecurity = UUID.randomUUID();
        var conflicting =
                event(
                        conflictingSecurity,
                        "VN000000DUP2",
                        notice("dup-second"),
                        List.of(),
                        listing(UUID.randomUUID(), "HOSE", "DUP", date(24), date(27)));
        var stale = importer.dryRun(List.of(conflicting));
        assertThat(stale.items().getFirst().status().name()).isEqualTo("APPLICABLE");

        long acceptedRevision = apply(accepted);
        var conflict = importer.dryRun(List.of(conflicting));
        assertThat(conflict.items().getFirst().status().name()).isEqualTo("CONFLICT");
        assertThatThrownBy(() -> importer.apply(stale)).isInstanceOf(RuntimeException.class);
        assertThatThrownBy(() -> importer.apply(conflict)).isInstanceOf(RuntimeException.class);

        assertThat(eventCount(conflictingSecurity)).isZero();
        assertThat(resolver.resolve(conflictingSecurity, date(24), acceptedRevision))
                .isInstanceOf(Unknown.class);
        assertListing(acceptedSecurity, date(24), acceptedRevision, "HOSE");
    }

    @Test
    void batchPreviewSimulatesPreviousEventsAndReplayPreservesTheCommittedPrefix() {
        UUID security = UUID.randomUUID();
        String isin = "VN000000RPL1";
        Fact old = listing(UUID.randomUUID(), "HNX", "RPL", date(22), date(25));
        Event first = event(security, isin, notice("rpl-first"), List.of(), old);
        Event second =
                event(
                        security,
                        isin,
                        notice("rpl-corrected"),
                        List.of(old.factId()),
                        listing(old.listingId(), "HNX", "RPL", date(22), date(24)));
        var plan = importer.dryRun(List.of(first, first, second));
        assertThat(plan.items())
                .extracting(item -> item.status())
                .containsExactly(Status.APPLICABLE, Status.DUPLICATE, Status.APPLICABLE);
        assertThat(eventCount(security)).isZero();
        var revisions = importer.apply(plan);
        assertThat(revisions)
                .containsExactly(
                        revisions.getFirst(), revisions.getFirst(), revisions.getFirst() + 1);
        assertThat(importer.apply(plan)).isEqualTo(revisions);
        assertThat(importer.dryRun(List.of(first, second)).items())
                .extracting(item -> item.status())
                .containsExactly(Status.DUPLICATE, Status.DUPLICATE);
        assertListing(security, date(24), revisions.getFirst(), "HNX");
        assertThat(resolver.resolve(security, date(24), revisions.getLast()))
                .isInstanceOf(Unknown.class);
    }

    @Test
    void dryRunReportsIncompleteAndOutOfScopeWithoutWriting() {
        UUID security = UUID.randomUUID();
        String isin = "VN000000REV1";
        Evidence directory =
                new Evidence(
                        EvidenceKind.DIRECTORY,
                        "https://example.invalid/observation",
                        null,
                        date(26),
                        null,
                        RETRIEVED_AT,
                        "{}");
        var inferred =
                event(
                        security,
                        isin,
                        directory,
                        List.of(),
                        listing(UUID.randomUUID(), "UPCOM", "REV", date(25), date(27)));
        var unsupported =
                event(
                        security,
                        isin,
                        notice("unsupported"),
                        List.of(),
                        listing(UUID.randomUUID(), "OTC", "REV", date(26), date(27)));
        var plan = importer.dryRun(List.of(inferred, unsupported));
        assertThat(plan.items())
                .extracting(item -> item.status())
                .containsExactly(Status.INCOMPLETE, Status.OUT_OF_SCOPE);
        assertThatThrownBy(() -> importer.apply(plan)).isInstanceOf(IllegalArgumentException.class);
        assertThat(eventCount(security)).isZero();
    }

    @Test
    void concurrentConflictingPlansAllowOnlyOneWriter() throws Exception {
        var first =
                importer.dryRun(
                        List.of(
                                event(
                                        UUID.randomUUID(),
                                        "VN000000RCE1",
                                        notice("race-one"),
                                        List.of(),
                                        listing(
                                                UUID.randomUUID(),
                                                "HOSE",
                                                "RCE",
                                                date(23),
                                                date(26)))));
        var second =
                importer.dryRun(
                        List.of(
                                event(
                                        UUID.randomUUID(),
                                        "VN000000RCE2",
                                        notice("race-two"),
                                        List.of(),
                                        listing(
                                                UUID.randomUUID(),
                                                "HOSE",
                                                "RCE",
                                                date(23),
                                                date(26)))));
        var ready = new CountDownLatch(1);
        try (var pool = Executors.newFixedThreadPool(2)) {
            var attempts =
                    List.of(first, second).stream()
                            .map(
                                    plan ->
                                            pool.submit(
                                                    () -> {
                                                        if (!ready.await(10, TimeUnit.SECONDS))
                                                            throw new AssertionError(
                                                                    "Start timeout");
                                                        try {
                                                            importer.apply(plan);
                                                            return true;
                                                        } catch (IllegalStateException stale) {
                                                            return false;
                                                        }
                                                    }))
                            .toList();
            ready.countDown();
            assertThat(
                            List.of(
                                    attempts.getFirst().get(20, TimeUnit.SECONDS),
                                    attempts.getLast().get(20, TimeUnit.SECONDS)))
                    .containsExactlyInAnyOrder(true, false);
        }
    }

    @Test
    void failedReplacementRollsBackRetirementAndKeepsPreviousRevision() {
        UUID security = UUID.randomUUID();
        String isin = "VN000000RBK1";
        Fact old = listing(UUID.randomUUID(), "HNX", "RBK", date(22), date(25));
        long original = apply(event(security, isin, notice("rbk-first"), List.of(), old));
        var correction =
                event(
                        security,
                        isin,
                        notice("rbk-correction"),
                        List.of(old.factId()),
                        listing(UUID.randomUUID(), "HOSE", "FAIL_RBK", date(22), date(25)));
        var plan = importer.dryRun(List.of(correction));
        jdbc.execute("ALTER TABLE security_listing ADD CHECK (code <> 'FAIL_RBK')");

        assertThatThrownBy(() -> importer.apply(plan))
                .isInstanceOf(org.springframework.dao.DataAccessException.class);
        assertThat(eventCount(security)).isEqualTo(1);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT retired_revision IS NULL FROM listing_day_fact WHERE fact_id = ?",
                                Boolean.class,
                                old.factId()))
                .isTrue();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT max(revision) FROM listing_import_event", Long.class))
                .isEqualTo(original);
    }

    private static long apply(Event event) {
        return importer.apply(importer.dryRun(List.of(event))).getFirst();
    }

    @Test
    void validatesIdentityEvidenceAndProposedRangesBeforeReview() {
        UUID security = UUID.randomUUID();
        String isin = "VN000000VAL1";
        Evidence notice = notice("validation");
        Fact good = listing(UUID.randomUUID(), "HNX", "VAL", date(23), date(24));
        for (Event invalid :
                List.of(
                        new Event(null, security, isin, notice, List.of(), List.of(good)),
                        new Event(UUID.randomUUID(), null, isin, notice, List.of(), List.of(good)),
                        event(security, null, notice, List.of(), good),
                        event(security, "invalid", notice, List.of(), good),
                        event(security, isin, null, List.of(), good),
                        event(
                                security,
                                isin,
                                new Evidence(
                                        null,
                                        notice.sourceUrl(),
                                        null,
                                        null,
                                        null,
                                        RETRIEVED_AT,
                                        "{}"),
                                List.of(),
                                good),
                        event(
                                security,
                                isin,
                                new Evidence(
                                        EvidenceKind.EXCHANGE_NOTICE,
                                        null,
                                        null,
                                        null,
                                        null,
                                        RETRIEVED_AT,
                                        "{}"),
                                List.of(),
                                good),
                        event(
                                security,
                                isin,
                                new Evidence(
                                        EvidenceKind.EXCHANGE_NOTICE,
                                        "https://[",
                                        null,
                                        null,
                                        null,
                                        RETRIEVED_AT,
                                        "{}"),
                                List.of(),
                                good),
                        event(
                                security,
                                isin,
                                new Evidence(
                                        EvidenceKind.EXCHANGE_NOTICE,
                                        "https://user@example.invalid",
                                        null,
                                        null,
                                        null,
                                        RETRIEVED_AT,
                                        "{}"),
                                List.of(),
                                good),
                        event(
                                security,
                                isin,
                                new Evidence(
                                        EvidenceKind.EXCHANGE_NOTICE,
                                        "file:///fixture",
                                        null,
                                        null,
                                        null,
                                        RETRIEVED_AT,
                                        "{}"),
                                List.of(),
                                good),
                        event(
                                security,
                                isin,
                                new Evidence(
                                        EvidenceKind.EXCHANGE_NOTICE,
                                        notice.sourceUrl(),
                                        null,
                                        null,
                                        null,
                                        null,
                                        "{}"),
                                List.of(),
                                good),
                        event(
                                security,
                                isin,
                                new Evidence(
                                        EvidenceKind.EXCHANGE_NOTICE,
                                        notice.sourceUrl(),
                                        null,
                                        null,
                                        null,
                                        RETRIEVED_AT,
                                        ""),
                                List.of(),
                                good),
                        event(
                                security,
                                isin,
                                new Evidence(
                                        EvidenceKind.TRANSFER,
                                        notice.sourceUrl(),
                                        null,
                                        null,
                                        null,
                                        RETRIEVED_AT,
                                        "{}"),
                                List.of()),
                        event(
                                security,
                                isin,
                                new Evidence(
                                        EvidenceKind.TRANSFER,
                                        notice.sourceUrl(),
                                        null,
                                        null,
                                        date(23),
                                        RETRIEVED_AT,
                                        "{}"),
                                List.of(),
                                good),
                        event(security, isin, notice, List.of()),
                        event(
                                security,
                                isin,
                                notice,
                                List.of(),
                                listing(UUID.randomUUID(), "HNX", "VAL", date(23), date(23))),
                        event(
                                security,
                                isin,
                                notice,
                                List.of(),
                                new Fact(UUID.randomUUID(), null, "HNX", null, date(23), date(24))),
                        event(
                                security,
                                isin,
                                notice,
                                List.of(),
                                listing(UUID.randomUUID(), "HNX", "val!", date(23), date(24))))) {
            assertThat(importer.dryRun(List.of(invalid)).items().getFirst().status())
                    .isEqualTo(Status.INCOMPLETE);
        }
        assertThat(eventCount(security)).isZero();
    }

    @Test
    void rejectsConflictingReceiptIdentityAndFactReuseButAllowsDisjointTickerReuse() {
        UUID security = UUID.randomUUID();
        UUID other = UUID.randomUUID();
        String isin = "VN000000KEY1";
        Fact first = listing(UUID.randomUUID(), "HNX", "KEY", date(23), date(25));
        var original = event(security, isin, notice("key-first"), List.of(), first);
        long revision = apply(original);

        var conflictingEvents =
                List.of(
                        new Event(
                                original.eventId(),
                                security,
                                isin,
                                notice("changed-evidence"),
                                List.of(),
                                List.of(first)),
                        event(
                                other,
                                isin,
                                notice("wrong-identity"),
                                List.of(),
                                listing(UUID.randomUUID(), "HOSE", "KEY", date(26), date(27))),
                        event(
                                security,
                                isin,
                                notice("unknown-retirement"),
                                List.of(UUID.randomUUID()),
                                listing(UUID.randomUUID(), "HOSE", "KEY", date(26), date(27))),
                        event(security, isin, notice("fact-reuse"), List.of(first.factId()), first),
                        event(
                                security,
                                isin,
                                notice("listing-conflict"),
                                List.of(),
                                listing(first.listingId(), "HOSE", "KEY", date(26), date(27))),
                        event(
                                security,
                                isin,
                                notice("same-security-overlap"),
                                List.of(),
                                listing(UUID.randomUUID(), "HOSE", "KEY", date(24), date(25))));
        assertThat(importer.dryRun(conflictingEvents).items())
                .allSatisfy(item -> assertThat(item.status()).isEqualTo(Status.CONFLICT));

        long reused =
                apply(
                        event(
                                other,
                                "VN000000KEY2",
                                notice("disjoint-ticker-reuse"),
                                List.of(),
                                listing(UUID.randomUUID(), "HNX", "KEY", date(25), date(27))));
        assertListing(security, date(24), revision, "HNX");
        assertThat(resolver.resolve(security, date(25), reused)).isInstanceOf(Unknown.class);
        assertListing(other, date(25), reused, "HNX");
    }

    @Test
    void missingRevisionAndOverlappingStoredFactsFailClosed() {
        UUID security = UUID.randomUUID();
        String isin = "VN000000RES1";
        Fact first = listing(UUID.randomUUID(), "HNX", "RES", date(23), date(25));
        Event evidence = event(security, isin, notice("resolver-corruption"), List.of(), first);
        long revision = apply(evidence);
        assertThat(resolver.resolve(security, date(23), 0))
                .isEqualTo(new Unknown(ListingTimelineResolver.Reason.NO_CONFIRMED_COVERAGE, 0));
        assertThat(resolver.resolve(security, date(23), Long.MAX_VALUE))
                .isEqualTo(
                        new Unknown(
                                ListingTimelineResolver.Reason.MISSING_REVISION, Long.MAX_VALUE));

        jdbc.update(
                """
                INSERT INTO listing_day_fact(fact_id,security_id,kind,starts_on,ends_before,
                    evidence_event_id,introduced_revision) VALUES (?,?,'NO_TRADE',?,?,?,?)
                """,
                UUID.randomUUID(),
                security,
                date(23),
                date(24),
                evidence.eventId(),
                revision);
        assertThat(resolver.resolve(security, date(23), revision))
                .isEqualTo(new Unknown(ListingTimelineResolver.Reason.CONFLICT, revision));
        assertListing(security, date(24), revision, "HNX");
    }

    private static void assertListing(
            UUID security, LocalDate date, long revision, String exchange) {
        assertThat(resolver.resolve(security, date, revision))
                .isInstanceOfSatisfying(
                        ConfirmedListing.class,
                        result -> assertThat(result.exchange()).isEqualTo(exchange));
    }

    private static Integer eventCount(UUID security) {
        return jdbc.queryForObject(
                "SELECT count(*) FROM listing_import_event WHERE security_id = ?",
                Integer.class,
                security);
    }

    private static Event event(
            UUID security, String isin, Evidence evidence, List<UUID> retireFacts, Fact... facts) {
        return new Event(UUID.randomUUID(), security, isin, evidence, retireFacts, List.of(facts));
    }

    private static Evidence notice(String name) {
        return new Evidence(
                EvidenceKind.EXCHANGE_NOTICE,
                "https://example.invalid/synthetic-exchange-notices/" + name,
                name,
                null,
                null,
                RETRIEVED_AT,
                "{\"syntheticNotice\":\"" + name + "\"}");
    }

    private static Fact listing(
            UUID listing, String exchange, String code, LocalDate start, LocalDate end) {
        return new Fact(UUID.randomUUID(), listing, exchange, code, start, end);
    }

    private static LocalDate date(int day) {
        return LocalDate.of(2026, 11, day);
    }
}

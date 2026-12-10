package com.omni.platform;

import static org.assertj.core.api.Assertions.assertThat;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.TimeUnit;

import org.apache.kafka.clients.admin.Admin;
import org.apache.kafka.clients.admin.AdminClientConfig;
import org.apache.kafka.clients.admin.NewTopic;
import org.apache.kafka.common.TopicPartition;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.core.env.MapPropertySource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.kafka.config.KafkaListenerEndpointRegistry;
import org.testcontainers.containers.PostgreSQLContainer;

import com.omni.platform.modules.scheduler.SchedulerOutboxDispatcher;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.ConfirmedListing;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.ConfirmedNoTrade;
import com.omni.platform.modules.scheduler.listings.ListingSyncController;

@EnabledIfEnvironmentVariable(named = "OMNI_REVIEWED_LISTING_E2E", matches = "1")
class ListingImportKafkaIntegrationTest {
    private static final Path ROOT = Path.of("../..").toAbsolutePath().normalize();
    private static final String TOPIC = "topic-import-listings";
    private static final String GROUP = "platform-reviewed-listing-import-v1";

    @Test
    void ingestorPublishesThroughKafkaAndPlatformAppliesAndReplays(@TempDir Path logs)
            throws Exception {
        try (var broker = JobRunCrossServiceIntegrationTest.startKafka();
                var database = new PostgreSQLContainer<>("postgres:16-alpine")) {
            database.start();
            String bootstrap = "127.0.0.1:" + broker.getMappedPort(9092);
            try (var admin =
                            Admin.create(
                                    Map.of(AdminClientConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrap));
                    var platform =
                            PlatformStartupPostgresTest.startApplication(
                                    database,
                                    false,
                                    context ->
                                            context.getEnvironment()
                                                    .getPropertySources()
                                                    .addFirst(
                                                            new MapPropertySource(
                                                                    "listing-e2e",
                                                                    Map.of(
                                                                            "kafka.bootstrap-servers",
                                                                                    bootstrap,
                                                                            "spring.kafka.bootstrap-servers",
                                                                                    bootstrap))))) {
                admin.createTopics(
                                List.of(
                                        new NewTopic(TOPIC, 1, (short) 1),
                                        new NewTopic("topic-sync-listings", 1, (short) 1)))
                        .all()
                        .get(30, TimeUnit.SECONDS);
                var jdbc = platform.getBean(JdbcTemplate.class);
                platform
                        .getBean(KafkaListenerEndpointRegistry.class)
                        .getListenerContainers()
                        .stream()
                        .filter(listener -> GROUP.equals(listener.getGroupId()))
                        .forEach(listener -> listener.start());

                publish(bootstrap, logs.resolve("first-publish.log"));
                awaitCommitted(admin, 1);
                UUID security =
                        jdbc.queryForObject(
                                "SELECT security_id FROM listing_security WHERE isin='VN000000KFX1'",
                                UUID.class);
                var revisions = revisions(jdbc, security);
                assertThat(revisions).hasSize(3);
                long revision = revisions.getLast();
                var resolver = platform.getBean(ListingTimelineResolver.class);
                assertThat(
                                resolver.resolve(
                                        security, LocalDate.of(2026, 11, 25), revisions.getFirst()))
                        .isInstanceOf(ListingTimelineResolver.Unknown.class);
                assertVenue(resolver, security, 24, revision, "HNX");
                assertThat(resolver.resolve(security, LocalDate.of(2026, 11, 25), revision))
                        .isInstanceOf(ConfirmedNoTrade.class);
                assertVenue(resolver, security, 26, revision, "HOSE");
                assertVenue(resolver, security, 27, revision, "HOSE");
                assertThat(
                                jdbc.queryForObject(
                                        "SELECT count(*) FROM security_listing WHERE security_id=?",
                                        Long.class,
                                        security))
                        .isEqualTo(2L);

                publish(bootstrap, logs.resolve("replay-publish.log"));
                awaitCommitted(admin, 2);
                assertThat(revisions(jdbc, security)).isEqualTo(revisions);
                assertThat(
                                jdbc.queryForObject(
                                        "SELECT count(*) FROM listing_day_fact WHERE security_id=?",
                                        Long.class,
                                        security))
                        .isEqualTo(4L);

                UUID key = UUID.randomUUID();
                int port =
                        platform.getEnvironment()
                                .getRequiredProperty("local.server.port", Integer.class);
                URI uri = URI.create("http://127.0.0.1:" + port + "/api/v1/jobs/listing-sync");
                UUID request;
                try (var http = HttpClient.newHttpClient()) {
                    var unsigned =
                            HttpRequest.newBuilder(uri)
                                    .POST(HttpRequest.BodyPublishers.noBody())
                                    .build();
                    assertThat(
                                    http.send(unsigned, HttpResponse.BodyHandlers.discarding())
                                            .statusCode())
                            .isEqualTo(401);
                    var invalidOperator =
                            HttpRequest.newBuilder(uri)
                                    .header("X-Omni-User", "invalid-uuid")
                                    .header("Idempotency-Key", key.toString())
                                    .POST(HttpRequest.BodyPublishers.noBody())
                                    .build();
                    assertThat(
                                    http.send(
                                                    invalidOperator,
                                                    HttpResponse.BodyHandlers.discarding())
                                            .statusCode())
                            .isEqualTo(400);
                    var operator =
                            HttpRequest.newBuilder(uri)
                                    .header("X-Omni-User", UUID.randomUUID().toString())
                                    .header("Idempotency-Key", key.toString())
                                    .POST(HttpRequest.BodyPublishers.noBody())
                                    .build();
                    var firstRequest =
                            http.sendAsync(operator, HttpResponse.BodyHandlers.ofString());
                    var retryRequest =
                            http.sendAsync(operator, HttpResponse.BodyHandlers.ofString());
                    var response = firstRequest.get(10, TimeUnit.SECONDS);
                    var retried = retryRequest.get(10, TimeUnit.SECONDS);
                    assertThat(response.statusCode()).as(response.body()).isEqualTo(202);
                    assertThat(retried.statusCode()).isEqualTo(202);
                    assertThat(retried.body()).isEqualTo(response.body());
                    request =
                            JobRunCrossServiceIntegrationTest.JSON
                                    .readValue(
                                            response.body(), ListingSyncController.Accepted.class)
                                    .requestId();
                }
                assertThat(
                                jdbc.queryForList(
                                        "SELECT status FROM scheduler_outbox_messages WHERE execution_id=?",
                                        String.class,
                                        request))
                        .containsExactly("PENDING");
                platform.getBean(SchedulerOutboxDispatcher.class).dispatch();
                assertThat(
                                jdbc.queryForList(
                                        "SELECT status FROM scheduler_outbox_messages WHERE execution_id=?",
                                        String.class,
                                        request))
                        .containsExactly("PUBLISHED");
                runSyncWorker(bootstrap, logs.resolve("automatic-sync.log"));
                awaitCommitted(admin, 4);
                assertThat(
                                jdbc.queryForObject(
                                        "SELECT status FROM job_execution_histories WHERE id=?",
                                        String.class,
                                        request))
                        .isEqualTo("SUCCESS");
                assertThat(
                                jdbc.queryForList(
                                        """
                        SELECT evidence_kind FROM listing_import_event e
                        JOIN listing_security s USING (security_id) WHERE s.isin='VN00000SYNC1'
                        ORDER BY e.revision
                        """,
                                        String.class))
                        .containsExactly("DIRECTORY", "TRANSFER");
                assertThat(
                                jdbc.queryForObject(
                                        """
                        SELECT count(*) FROM listing_day_fact f JOIN listing_security s USING (security_id)
                        WHERE s.isin='VN00000SYNC1'
                        """,
                                        Integer.class))
                        .isZero();
            }
        }
    }

    private static void runSyncWorker(String bootstrap, Path log) throws Exception {
        var python =
                ROOT.resolve(
                        System.getProperty("os.name").startsWith("Windows")
                                ? ".venv/Scripts/python.exe"
                                : ".venv/bin/python");
        var command =
                new ProcessBuilder(
                                python.toString(),
                                ROOT.resolve(
                                                "apps/ingestor/tests/integration/listing_sync_worker.py")
                                        .toString(),
                                bootstrap)
                        .directory(ROOT.resolve("apps/ingestor").toFile())
                        .redirectErrorStream(true)
                        .redirectOutput(log.toFile());
        command.environment().put("PYTHONIOENCODING", "utf-8");
        var worker = command.start();
        try {
            assertThat(worker.waitFor(40, TimeUnit.SECONDS))
                    .as("Listing sync worker log %s", log)
                    .isTrue();
            assertThat(worker.exitValue())
                    .as("Listing sync worker log: %s", Files.readString(log))
                    .isZero();
        } finally {
            if (worker.isAlive()) worker.destroyForcibly();
        }
    }

    private static void publish(String bootstrap, Path log) throws Exception {
        var python =
                ROOT.resolve(
                        System.getProperty("os.name").startsWith("Windows")
                                ? ".venv/Scripts/python.exe"
                                : ".venv/bin/python");
        assertThat(python)
                .as("workspace Python environment (nx run ingestor:sync)")
                .isRegularFile();
        var command =
                new ProcessBuilder(
                                python.toString(),
                                "-m",
                                "app.messaging.reviewed_listings",
                                ROOT.resolve("libs/contracts/fixtures/reviewed-listing-source.json")
                                        .toString(),
                                "--publish")
                        .directory(ROOT.resolve("apps/ingestor").toFile())
                        .redirectErrorStream(true)
                        .redirectOutput(log.toFile());
        command.environment().put("KAFKA_BOOTSTRAP_SERVERS", bootstrap);
        command.environment().put("PYTHONIOENCODING", "utf-8");
        var process = command.start();
        try {
            assertThat(process.waitFor(30, TimeUnit.SECONDS))
                    .as("Ingestor output in %s", log)
                    .isTrue();
            assertThat(process.exitValue())
                    .as("Ingestor output: %s", Files.readString(log))
                    .isZero();
        } finally {
            if (process.isAlive()) process.destroyForcibly();
        }
    }

    private static void awaitCommitted(Admin admin, long expected) throws Exception {
        var partition = new TopicPartition(TOPIC, 0);
        long deadline = System.nanoTime() + Duration.ofSeconds(30).toNanos();
        while (System.nanoTime() < deadline) {
            var offsets =
                    admin.listConsumerGroupOffsets(GROUP)
                            .partitionsToOffsetAndMetadata()
                            .get(10, TimeUnit.SECONDS);
            var committed = offsets.get(partition);
            if (committed != null && committed.offset() >= expected) return;
            Thread.sleep(200);
        }
        throw new AssertionError("Platform did not commit reviewed listing offset " + expected);
    }

    private static void assertVenue(
            ListingTimelineResolver resolver, UUID security, int day, long revision, String venue) {
        assertThat(resolver.resolve(security, LocalDate.of(2026, 11, day), revision))
                .isInstanceOfSatisfying(
                        ConfirmedListing.class,
                        listing -> {
                            assertThat(listing.exchange()).isEqualTo(venue);
                            assertThat(listing.code()).isEqualTo("KFX");
                        });
    }

    private static List<Long> revisions(JdbcTemplate jdbc, UUID security) {
        return jdbc.queryForList(
                "SELECT revision FROM listing_import_event WHERE security_id=? ORDER BY revision",
                Long.class,
                security);
    }
}

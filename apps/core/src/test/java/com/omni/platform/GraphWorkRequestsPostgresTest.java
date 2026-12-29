package com.omni.platform;

import static org.assertj.core.api.Assertions.*;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.*;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.context.ApplicationEvent;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.context.PayloadApplicationEvent;
import org.springframework.context.event.ApplicationEventMulticaster;
import org.springframework.context.event.GenericApplicationListener;
import org.springframework.core.ResolvableType;
import org.springframework.core.env.MapPropertySource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.event.TransactionalApplicationListenerAdapter;
import org.springframework.transaction.support.TransactionTemplate;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;
import com.omni.platform.modules.scheduler.constants.JobDefinitionConfig;
import com.omni.platform.modules.scheduler.config.SchedulerProperties;
import com.omni.platform.modules.scheduler.entities.JobDefinition;
import com.omni.platform.modules.scheduler.entities.JobDefinition.JobType;
import com.omni.platform.modules.scheduler.metadata.VersionedEodReady;
import com.omni.platform.modules.scheduler.metadata.WorkerCompletionStore;
import com.omni.platform.modules.scheduler.repositories.JobDefinitionRepository;
import com.omni.platform.modules.scheduler.repositories.JobExecutionHistoryRepository;
import com.omni.platform.modules.scheduler.repositories.SchedulerClaim;
import com.omni.platform.modules.scheduler.runs.JobRunPreparationService;
import com.omni.platform.modules.scheduler.services.SchedulerClaimService;
import com.omni.platform.modules.scheduler.services.SchedulerOutboxService;
import com.omni.platform.modules.scheduler.services.JobService;
import com.omni.platform.modules.scheduler.work.AtomicWorkDiagnosticsService;
import com.omni.platform.modules.scheduler.work.GraphWorkRequestService;
import com.omni.platform.modules.scheduler.work.DefinitionConsolidationService;
import tools.jackson.databind.json.JsonMapper;

/** Real graph preparation, atomic acquire, barriers and retained history. Source-only in this handoff. */
@Testcontainers
@Timeout(180)
class GraphWorkRequestsPostgresTest {
    @Container
    static final PostgreSQLContainer<?> POSTGRES = new PostgreSQLContainer<>("postgres:16-alpine");

    static final Instant NOW = Instant.parse("2035-01-02T12:00:00Z");
    static ConfigurableApplicationContext context;
    static JdbcTemplate jdbc;
    static JobRunPreparationService preparation;
    static GraphWorkRequestService graph;
    static SchedulerClaimService claims;
    static JobDefinitionRepository definitions;

    @BeforeAll
    static void start() {
        start(true);
    }

    static void start(boolean graphEnabled) {
        context =
                PlatformStartupPostgresTest.startApplication(
                        POSTGRES,
                        true,
                        ctx ->
                                ctx.getEnvironment()
                                        .getPropertySources()
                                        .addFirst(
                                                new MapPropertySource(
                                                        "graph-work-test",
                                                        Map.of(
                                                                "app.scheduler.job-run.graph-expansion-enabled",
                                                                graphEnabled,
                                                                // Compatibility cases opt into
                                                                // VERSIONED explicitly.
                                                                // Do not inherit the operator's
                                                                // retained-runtime .env.
                                                                "app.output-registration.versioned-storage-enabled",
                                                                false))));
        jdbc = context.getBean(JdbcTemplate.class);
        preparation = context.getBean(JobRunPreparationService.class);
        graph = context.getBean(GraphWorkRequestService.class);
        claims = context.getBean(SchedulerClaimService.class);
        definitions = context.getBean(JobDefinitionRepository.class);
    }

    @AfterAll
    static void stop() {
        if (context != null) context.close();
    }

    @BeforeEach
    void reset() {
        jdbc.execute(
                "TRUNCATE job_runs,job_execution_histories,symbols,atomic_work_slots,job_definition_consolidations,output_registration_events,output_ready_baselines CASCADE");
        jdbc.update(
                "UPDATE job_definitions SET is_active=true,schedule_enabled=true,canonical_definition_id=NULL,"
                        + "claim_token=NULL,claimed_by=NULL,claimed_at=NULL,claim_until=NULL,next_run='2035-02-01'");
        var json = context.getBean("jsonMapper", JsonMapper.class);
        for (var seed : JobDefinitionConfig.JOB_DEFINITION_SEEDS)
            jdbc.update(
                    "UPDATE job_definitions SET config_json=?::jsonb,fallback_sources=?::jsonb WHERE source=? AND job_type=? AND cron_expr=?",
                    json.writeValueAsString(seed.config()),
                    json.writeValueAsString(seed.fallbackSources()),
                    seed.source().name(),
                    seed.jobType().name(),
                    seed.cronExpr());
        String sector = JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst();
        jdbc.update(
                "INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES ('AAA','HOSE',true,jsonb_build_object('sectorLv2Code',?::text))",
                sector);
    }

    @Test
    void calendarReadsTheMaterializedSnapshotThroughTheCanonicalPreset() throws Exception {
        var definition = target(JobType.SYNC_INDICATORS);
        var sector = JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst();
        jdbc.update(
                "INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES ('FUTURE','HOSE',true,jsonb_build_object('sectorLv2Code',?::text,'listedDate','2099-01-01'))",
                sector);
        var reader =
                context.getBean(
                        com.omni.platform.modules.scheduler.work.BackfillCalendarReader.class);
        var month = java.time.YearMonth.of(2026, 10);
        assertThatThrownBy(
                        () ->
                                reader.coverage(
                                        month.toString(),
                                        "SYNC_INDICATORS",
                                        2,
                                        List.of(sector),
                                        definition.getId()))
                .isInstanceOf(org.springframework.web.server.ResponseStatusException.class)
                .hasMessageContaining("Calendar snapshot has not been initialized");
        var refreshes = new java.util.ArrayDeque<Runnable>();
        var startup =
                new com.omni.platform.modules.scheduler.work.BackfillCalendarRefresh(
                        jdbc,
                        context.getBean(
                                org.springframework.transaction.PlatformTransactionManager.class),
                        refreshes::add);
        startup.queueRefresh();
        assertThat(refreshes).hasSize(1);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM backfill_calendar.snapshot", Long.class))
                .isZero();
        refreshes.remove().run();
        var coverage =
                reader.coverage(
                        month.toString(),
                        "SYNC_INDICATORS",
                        2,
                        List.of(sector),
                        definition.getId());
        assertThat(coverage.snapshotAt()).isNotNull();
        assertThat(coverage.snapshotStale()).isFalse();
        startup.queueRefresh();
        refreshes.remove().run();
        assertThat(
                        reader.coverage(
                                        month.toString(),
                                        "SYNC_INDICATORS",
                                        2,
                                        List.of(sector),
                                        definition.getId())
                                .snapshotAt())
                .isEqualTo(coverage.snapshotAt());
        var grouped =
                reader.coverage(
                        month.toString(),
                        "SYNC_INDICATORS",
                        2,
                        List.of(sector),
                        definition.getId(),
                        true);
        assertThat(grouped.days()).isEqualTo(coverage.days());
        assertThat(grouped.sectors())
                .singleElement()
                .satisfies(
                        row -> {
                            assertThat(row.code()).isEqualTo(sector);
                            assertThat(row.days()).isEqualTo(coverage.days());
                        });
        assertThat(
                        reader.day(
                                        month.toString(),
                                        "SYNC_INDICATORS",
                                        2,
                                        List.of(sector),
                                        definition.getId(),
                                        month.atDay(1),
                                        true)
                                .missingSymbols())
                .containsExactly("HOSE-AAA");
        assertThat(coverage.days())
                .hasSize(22)
                .allSatisfy(
                        day -> {
                            assertThat(day.expected()).isEqualTo(1);
                            assertThat(day.ready()).isZero();
                            assertThat(day.running()).isZero();
                        });
        var november =
                reader.coverage(
                        "2026-11", "SYNC_INDICATORS", 2, List.of(sector), definition.getId());
        assertThat(november.marketClosures()).containsExactly(LocalDate.of(2026, 11, 24));
        assertThat(november.days())
                .extracting(com.omni.platform.modules.scheduler.work.BackfillCalendarReader.Day::day)
                .contains(LocalDate.of(2026, 11, 23), LocalDate.of(2026, 11, 25))
                .doesNotContain(LocalDate.of(2026, 11, 24));
        assertThat(
                        reader.day(
                                        month.toString(),
                                        "SYNC_INDICATORS",
                                        2,
                                        List.of(sector),
                                        definition.getId(),
                                        month.atDay(1))
                                .attempts())
                .isEmpty();
        jdbc.update("UPDATE output_ready_revision SET revision = revision + 1 WHERE id = 1");
        assertThat(
                        reader.coverage(
                                        month.toString(),
                                        "SYNC_INDICATORS",
                                        2,
                                        List.of(sector),
                                        definition.getId())
                                .snapshotStale())
                .isTrue();
        verifyManualCalendarRefresh();
        assertThat(
                        reader.coverage(
                                        month.toString(),
                                        "SYNC_INDICATORS",
                                        2,
                                        List.of(sector),
                                        definition.getId())
                                .snapshotStale())
                .isFalse();
        verifyCalendarLiveAttempt(reader, definition, sector, month.atDay(1));
        verifySystemGroupScope(reader, definition, sector, month.atDay(1));
    }

    private void verifyManualCalendarRefresh() throws Exception {
        int port = context.getEnvironment().getRequiredProperty("local.server.port", Integer.class);
        var request =
                HttpRequest.newBuilder(
                                URI.create(
                                        "http://127.0.0.1:" + port
                                                + "/api/v1/jobs/backfills/coverage/refresh"))
                        .timeout(Duration.ofSeconds(10))
                        .POST(HttpRequest.BodyPublishers.ofString("{}"));
        try (var client = HttpClient.newHttpClient()) {
            var handler = HttpResponse.BodyHandlers.ofString();
            var anonymous = request.copy().header("Content-Type", "application/json").build();
            assertThat(client.send(anonymous, handler).statusCode()).isEqualTo(401);
            request.header("X-Omni-User", "operator");
            var form = request.copy().header("Content-Type", "text/plain").build();
            assertThat(client.send(form, handler).statusCode()).isEqualTo(415);
            var authorized = request.header("Content-Type", "application/json").build();
            var refreshed = client.send(authorized, handler);
            assertThat(refreshed.statusCode()).isEqualTo(200);
            assertThat(JsonMapper.builder().build().readTree(refreshed.body()).get("status").asText())
                    .isEqualTo("REFRESHED");
            var repeated = client.send(authorized, handler);
            assertThat(repeated.statusCode()).isEqualTo(200);
            assertThat(JsonMapper.builder().build().readTree(repeated.body()).get("status").asText())
                    .isEqualTo("CURRENT");
        }
    }

    private void verifySystemGroupScope(
            com.omni.platform.modules.scheduler.work.BackfillCalendarReader reader,
            JobDefinition definition,
            String sector,
            java.time.LocalDate day) {
        String group = "system-cw-tcbs";
        var roster =
                List.of(
                        "ACB", "FPT", "HDB", "HPG", "LPB", "MBB", "MSN", "MWG", "SHB", "SSB", "STB",
                        "TCB", "TPB", "VHM", "VIB", "VIC", "VJC", "VNM", "VPB", "VRE");
        String month = java.time.YearMonth.from(day).toString();
        assertThatThrownBy(
                        () ->
                                reader.coverage(
                                        month,
                                        "SYNC_INDICATORS",
                                        2,
                                        List.of(),
                                        definition.getId(),
                                        false,
                                        group))
                .hasMessageContaining("exactly one active listing");
        for (String code : roster) {
            jdbc.update(
                    "INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES (?,'HOSE',true,jsonb_build_object('sectorLv2Code',?::text))",
                    code,
                    sector);
        }
        assertThat(
                        reader.coverage(
                                        month,
                                        "SYNC_INDICATORS",
                                        2,
                                        List.of(),
                                        definition.getId(),
                                        false,
                                        group)
                                .days())
                .allSatisfy(row -> assertThat(row.expected()).isEqualTo(20));
        assertThat(
                        reader.day(
                                        month,
                                        "SYNC_INDICATORS",
                                        2,
                                        List.of(),
                                        definition.getId(),
                                        day,
                                        true,
                                        group)
                                .missingSymbols())
                .containsExactlyInAnyOrderElementsOf(
                        roster.stream().map(code -> "HOSE-" + code).toList());
        jdbc.update(
                "UPDATE symbols SET meta_json=meta_json || jsonb_build_object('listedDate',?::text) WHERE code='FPT' AND exchange='HOSE'",
                day.plusDays(1).toString());
        var firstDayKeys =
                roster.stream()
                        .filter(code -> !code.equals("FPT"))
                        .map(code -> "HOSE-" + code)
                        .toList();
        assertThat(
                        reader.day(
                                        month,
                                        "SYNC_INDICATORS",
                                        2,
                                        List.of(),
                                        definition.getId(),
                                        day,
                                        true,
                                        group)
                                .missingSymbols())
                .containsExactlyInAnyOrderElementsOf(firstDayKeys);
        var actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(graph);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "backfillEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "registrationConsumerEnabled", true);
        try {
            var controller =
                    context.getBean(
                            com.omni.platform.modules.scheduler.controllers
                                    .IndicatorBackfillController.class);
            assertThat(controller.systemGroups())
                    .singleElement()
                    .satisfies(
                            option -> {
                                assertThat(option.id()).isEqualTo(group);
                                assertThat(option.memberCount()).isEqualTo(20);
                            });
            var accepted =
                    controller.create(
                            "operator",
                            "tcbs-calendar-receipt",
                            new com.omni.platform.modules.scheduler.controllers
                                    .IndicatorBackfillController.Backfill(
                                    "SYNC_INDICATORS",
                                    null,
                                    null,
                                    day,
                                    day,
                                    "PREFER_EXISTING",
                                    definition.getId(),
                                    null,
                                    null,
                                    group));
            List<String> targets =
                    jdbc.queryForList(
                            """
                    SELECT e.meta_json->>'workKey' FROM atomic_work_request_members m
                    JOIN atomic_work_attempts a ON a.id=m.attempt_id
                    JOIN job_execution_histories e ON e.id=a.execution_id
                    WHERE m.request_id=? AND m.is_target
                    """,
                            String.class,
                            (UUID) accepted.get("requestId"));
            assertThat(targets).containsExactlyInAnyOrderElementsOf(firstDayKeys);
            var spanningHoliday =
                    controller.create(
                            "operator",
                            "tcbs-calendar-holiday-range",
                            new com.omni.platform.modules.scheduler.controllers
                                    .IndicatorBackfillController.Backfill(
                                    "SYNC_INDICATORS",
                                    null,
                                    null,
                                    LocalDate.of(2026, 11, 23),
                                    LocalDate.of(2026, 11, 25),
                                    "PREFER_EXISTING",
                                    definition.getId(),
                                    null,
                                    null,
                                    group));
            assertThat(
                            jdbc.queryForList(
                                    """
                                    SELECT DISTINCT e.meta_json->>'workBusinessDate'
                                    FROM atomic_work_request_members m
                                    JOIN atomic_work_attempts a ON a.id=m.attempt_id
                                    JOIN job_execution_histories e ON e.id=a.execution_id
                                    WHERE m.request_id=? AND m.is_target
                                    """,
                                    String.class,
                                    spanningHoliday.get("requestId")))
                    .containsExactlyInAnyOrder("2026-11-23", "2026-11-25");
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "backfillEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "registrationConsumerEnabled", false);
        }
    }

    private void verifyCalendarLiveAttempt(
            com.omni.platform.modules.scheduler.work.BackfillCalendarReader reader,
            JobDefinition definition,
            String sector,
            java.time.LocalDate day) {
        var actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(graph);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "backfillEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "registrationConsumerEnabled", true);
        try {
            jdbc.update("UPDATE job_definitions SET schedule_enabled=false");
            jdbc.update("DELETE FROM symbols WHERE code='FUTURE'");
            var policy = Map.<String, Object>of("dataPolicy", "PREFER_EXISTING");
            var expansion =
                    Map.of(
                            "dateFrom",
                            day.toString(),
                            "dateTo",
                            day.toString(),
                            "sectorLevel",
                            2,
                            "sectorCodes",
                            List.of(sector),
                            "dataPolicy",
                            "PREFER_EXISTING");
            var request =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.BACKFILL,
                            "operator",
                            "calendar-receipt",
                            "Calendar verification",
                            null,
                            context.getBean("jsonMapper", JsonMapper.class)
                                    .writeValueAsString(expansion));
            UUID requestId =
                    graph.requestId(
                            graph.prepareBackfill(request, definition.getId(), NOW, policy));
            String month = java.time.YearMonth.from(day).toString();
            assertThat(
                            reader.day(
                                            month,
                                            "SYNC_INDICATORS",
                                            2,
                                            List.of(sector),
                                            definition.getId(),
                                            day)
                                    .attempts())
                    .anySatisfy(
                            attempt -> {
                                assertThat(attempt.requestId()).isEqualTo(requestId);
                                assertThat(attempt.jobType()).isEqualTo("SYNC_INDICATORS");
                                assertThat(attempt.stage()).isEqualTo("Waiting upstream");
                                assertThat(attempt.upstreamJobType()).isEqualTo("SYNC_STOCK_PRICE");
                            });
            assertThat(
                            jdbc.update(
                                    """
                    UPDATE job_execution_histories e
                    SET status='RUNNING', started_at=CURRENT_TIMESTAMP,
                        meta_json=e.meta_json || '{"workerStarted":true}'::jsonb
                    FROM atomic_work_attempts a, atomic_work_request_members m, job_definitions j
                    WHERE e.id=a.execution_id AND a.id=m.attempt_id AND m.request_id=?
                      AND j.id=e.job_id AND j.job_type='SYNC_STOCK_PRICE'
                    """,
                                    requestId))
                    .isEqualTo(1);
            assertThat(
                            reader.coverage(
                                            month,
                                            "SYNC_INDICATORS",
                                            2,
                                            List.of(sector),
                                            definition.getId())
                                    .days())
                    .filteredOn(result -> result.day().equals(day))
                    .singleElement()
                    .satisfies(
                            result -> {
                                assertThat(result.ready()).isZero();
                                assertThat(result.running()).isEqualTo(1);
                            });
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "backfillEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "registrationConsumerEnabled", false);
        }
    }

    @Test
    void sectorDiscoveryUsesActualActiveMembershipAndOptionalCatalogNames() {
        try {
            jdbc.update(
                    "UPDATE symbols SET meta_json='{\"sectorLv1Code\":\"ROOT\",\"sectorLv2Code\":\"MISSING\"}'::jsonb");
            jdbc.update(
                    "INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES ('BBB','HOSE',true,'{\"sectorLv2Code\":\"MISSING\"}'),('OFF','HOSE',false,'{\"sectorLv2Code\":\"INACTIVE\"}'),('CCC','HOSE',true,'{\"sectorLv2Code\":\"NAMED\"}'),('DDD','HNX',true,'{\"sectorLv2Code\":\"VI_ONLY\"}')");
            jdbc.update(
                    "INSERT INTO sectors(id,code,name_en,name_vi,taxonomy,taxonomy_level,source_code,is_active) VALUES (?,'NAMED','  English name  ','Vietnamese name','ICB',2,'TEST_NAMED',true),(?,'VI_ONLY',' ','Vietnamese name','ICB',2,'TEST_VI',true),(?,'UNUSED','Unused',null,'ICB',2,'TEST_UNUSED',true)",
                    UUID.randomUUID(),
                    UUID.randomUUID(),
                    UUID.randomUUID());
            var api =
                    context.getBean(
                            com.omni.platform.modules.scheduler.controllers
                                    .IndicatorBackfillController.class);
            assertThat(api.sectors(2))
                    .containsExactly(
                            new com.omni.platform.modules.scheduler.controllers
                                    .IndicatorBackfillController.SectorOption("MISSING", "MISSING"),
                            new com.omni.platform.modules.scheduler.controllers
                                    .IndicatorBackfillController.SectorOption(
                                    "NAMED", "English name"),
                            new com.omni.platform.modules.scheduler.controllers
                                    .IndicatorBackfillController.SectorOption(
                                    "VI_ONLY", "Vietnamese name"));
            assertThat(api.sectors(1))
                    .containsExactly(
                            new com.omni.platform.modules.scheduler.controllers
                                    .IndicatorBackfillController.SectorOption("ROOT", "ROOT"));
            assertThat(api.sectors(4)).isEmpty();
            assertThat(count("atomic_work_requests")).isZero();
            assertThat(count("atomic_work_attempts")).isZero();
        } finally {
            jdbc.update(
                    "DELETE FROM sectors WHERE taxonomy='ICB' AND taxonomy_level=2 AND source_code IN ('TEST_NAMED','TEST_VI','TEST_UNUSED')");
        }
    }

    @ParameterizedTest
    @ValueSource(strings = {"valid", "empty-universe", "history", "wrong-scope", "unconfigured"})
    void symbolsGoalFreezesOneExchangeAndPreservesScopeBoundIdempotency(String scenario) {
        var actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(graph);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "backfillEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "registrationConsumerEnabled", true);
        try {
            var target = target(JobType.SYNC_SYMBOLS);
            if (scenario.equals("empty-universe")) jdbc.update("DELETE FROM symbols");
            if (scenario.equals("unconfigured"))
                jdbc.update(
                        "UPDATE job_definitions SET config_json=jsonb_set(config_json,'{exchanges}','[\"HNX\"]'::jsonb) WHERE id=?",
                        target.getId());
            var day =
                    NOW.atZone(com.omni.platform.modules.scheduler.expansion.WorkExpansion.ZONE)
                            .toLocalDate();
            var date = scenario.equals("history") ? day.minusDays(1) : day;
            var expansion =
                    new java.util.LinkedHashMap<String, Object>(
                            Map.of(
                                    "dateFrom",
                                    date.toString(),
                                    "dateTo",
                                    date.toString(),
                                    "rerun",
                                    true,
                                    "scope",
                                    Map.of(
                                            "type",
                                            scenario.equals("wrong-scope") ? "SYMBOL" : "EXCHANGE",
                                            "key",
                                            "HOSE")));
            var json = JsonMapper.builder().build();
            var request =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.BACKFILL,
                            "operator",
                            "symbols-goal",
                            "Current exchange snapshot",
                            null,
                            json.writeValueAsString(expansion));
            if (!List.of("valid", "empty-universe").contains(scenario)) {
                assertThatThrownBy(
                                () ->
                                        graph.prepareBackfill(
                                                request,
                                                target.getId(),
                                                NOW,
                                                Map.of("rerun", true)))
                        .isInstanceOf(IllegalArgumentException.class);
                assertThat(count("atomic_work_requests")).isZero();
                assertThat(count("atomic_work_attempts")).isZero();
                return;
            }
            UUID execution =
                    graph.prepareBackfill(request, target.getId(), NOW, Map.of("rerun", true));
            assertThat(
                            jdbc.queryForList(
                                    "SELECT e.meta_json->>'workKey' FROM atomic_work_request_members m JOIN atomic_work_attempts a ON a.id=m.attempt_id JOIN job_execution_histories e ON e.id=a.execution_id WHERE m.request_id=? AND m.is_target",
                                    String.class,
                                    graph.requestId(execution)))
                    .containsExactly("HOSE");
            assertThat(count("atomic_work_attempts")).isEqualTo(1);
            assertThat(count("output_completion_contracts")).isZero();
            assertThat(graph.prepareBackfill(request, target.getId(), NOW, Map.of("rerun", true)))
                    .isEqualTo(execution);
            expansion.put("scope", Map.of("type", "EXCHANGE", "key", "HNX"));
            var changed =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            request.mode(),
                            request.actor(),
                            request.idempotencyKey(),
                            request.reason(),
                            null,
                            json.writeValueAsString(expansion));
            assertThatThrownBy(
                            () ->
                                    graph.prepareBackfill(
                                            changed, target.getId(), NOW, Map.of("rerun", true)))
                    .isInstanceOf(IllegalArgumentException.class)
                    .hasMessageContaining("IDEMPOTENCY");
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "backfillEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "registrationConsumerEnabled", false);
        }
    }

    JobDefinition target(JobType type) {
        return definitions.findAll().stream()
                .filter(d -> d.getJobType() == type)
                .filter(
                        d ->
                                type != JobType.SYNC_STOCK_PRICE
                                        || com.omni.platform.modules.scheduler.constants
                                                .JobConfigMapper.toStockPriceConfig(
                                                        d.getConfigJson())
                                                .filters()
                                                .sectorCodes()
                                                .contains(
                                                        JobDefinitionConfig.ENABLED_SECTOR_CODES
                                                                .getFirst()))
                .findFirst()
                .orElseThrow();
    }

    SchedulerClaim claim(JobDefinition definition) {
        return claims.claimJobDefinition(definition.getId(), NOW, "operator").orElseThrow();
    }

    UUID prepare(JobDefinition target, String key) {
        return preparation.prepareManual(
                target,
                claim(target),
                NOW,
                "operator",
                key,
                "I9 regression",
                Map.of("scope", Map.of("type", "SYMBOL", "key", "HOSE-AAA")),
                Map.of());
    }

    UUID request(UUID execution) {
        return jdbc.queryForObject(
                "SELECT id FROM atomic_work_requests WHERE execution_id=?", UUID.class, execution);
    }

    private UUID pollingRequest(String key, Instant accepted) {
        var definition = target(JobType.SYNC_INDICATORS);
        var input =
                new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                        com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.MANUAL,
                        "operator",
                        key,
                        "Polling regression",
                        null,
                        "{\"dateFrom\":\"2026-11-06\",\"dateTo\":\"2026-11-06\",\"scope\":{\"type\":\"SYMBOL\",\"key\":\"HOSE-AAA\"}}");
        return graph.prepare(input, definition.getId(), claim(definition), accepted, Map.of());
    }

    @Test
    void pollingCountsOverlappingWorkerIntervalsOnlyOnce() {
        var query =
                context.getBean(
                        com.omni.platform.modules.scheduler.work.GraphWorkRequestQueryService
                                .class);
        Instant accepted = Instant.parse("2026-11-06T12:00:00Z");
        pollingRequest("intervals", accepted);
        jdbc.update(
                """
            UPDATE job_execution_histories SET status='SUCCESS',
                started_at='2026-11-06 12:00:01+00', finished_at='2026-11-06 12:00:03+00',
                meta_json=coalesce(meta_json,'{}'::jsonb) || '{"durationMs":2000}'::jsonb
            WHERE id IN (SELECT execution_id FROM atomic_work_attempts)
            """);
        var row = query.list("active", 1, null, null, null).items().getFirst();
        assertThat(row.measuredMembers()).isEqualTo(3);
        assertThat(row.activeDurationMs()).isEqualTo(2000);
    }

    @Test
    void pollingPagesHaveStableTieBreakersAndExcludeGraphsAndLaterRequests() {
        var query =
                context.getBean(
                        com.omni.platform.modules.scheduler.work.GraphWorkRequestQueryService
                                .class);
        Instant accepted = Instant.parse("2026-11-06T12:00:00Z");
        Instant observed = accepted.plusSeconds(1);
        var ids = new ArrayList<UUID>();
        for (int i = 0; i < 3; i++) ids.add(request(pollingRequest("page-" + i, accepted)));
        pollingRequest("later", accepted.plusSeconds(2));
        var first = query.list("active", 2, observed, null, null);
        assertThat(first.items()).hasSize(2);
        assertThat(first.hasMore()).isTrue();
        assertThat(first.observedAt()).isEqualTo(observed);
        var second =
                query.list(
                        "active",
                        2,
                        observed,
                        first.nextCursor().beforeCreatedAt(),
                        first.nextCursor().beforeId());
        assertThat(second.items()).hasSize(1);
        assertThat(second.hasMore()).isFalse();
        assertThat(second.nextCursor()).isNull();
        var listed = new ArrayList<UUID>();
        first.items().forEach(item -> listed.add(item.requestId()));
        second.items().forEach(item -> listed.add(item.requestId()));
        assertThat(listed)
                .containsExactlyElementsOf(
                        ids.stream()
                                .sorted(java.util.Comparator.comparing(UUID::toString).reversed())
                                .toList());
        var diag =
                context.getBean(AtomicWorkDiagnosticsService.class)
                        .snapshot(accepted.minusSeconds(1), observed, observed, null, 2, 24);
        var performance =
                context.getBean("jsonMapper", JsonMapper.class)
                        .valueToTree(diag.get("performance"));
        assertThat(performance.path("executions").asInt()).isEqualTo(3);
        assertThat(performance.path("waiting").asInt()).isZero();
        var item = first.items().getFirst();
        assertThat(item.totalMembers()).isEqualTo(3);
        assertThat(item.memberCounts()).containsExactlyInAnyOrderEntriesOf(Map.of("PENDING", 3L));
        assertThat(item.unfinishedMembers()).isEqualTo(3);
        assertThat(item.isSettled()).isFalse();
        assertThat(item.hasFailure()).isFalse();
        assertThat(item.elapsedMs()).isEqualTo(1000);
        assertThat(item.activeDurationMs()).isNull();
        assertThat(item.measuredMembers()).isZero();
        assertThat(first.totals().active()).isEqualTo(3);
        assertThat(first.totals().unfinished()).isEqualTo(9);
        assertThat(query.list("all", 1, observed, null, null, 24).totals())
                .isEqualTo(first.totals());
        assertThat(item.goal()).isEqualTo("SYNC_INDICATORS");
        assertThat(item.jobs()).hasSize(3);
        var document = context.getBean("jsonMapper", JsonMapper.class).valueToTree(first);
        assertThat(document.get("items").get(0).has("graph_json")).isFalse();
        assertThat(document.get("items").get(0).has("members")).isFalse();
        assertThat(document.get("items").get(0).get("isSettled").asBoolean()).isFalse();
        assertThat(query.list("history", 20, observed, null, null).items()).isEmpty();
    }

    @Test
    void pollingReflectsMemberFailureSettlementAndHistoricalRootTimes() {
        var query =
                context.getBean(
                        com.omni.platform.modules.scheduler.work.GraphWorkRequestQueryService
                                .class);
        Instant accepted = Instant.parse("2026-11-06T12:00:00Z");
        UUID root = pollingRequest("poll-lifecycle", accepted);
        UUID requestId = request(root);
        jdbc.update(
                "UPDATE job_execution_histories SET status='RUNNING' WHERE id IN ("
                        + "SELECT a.execution_id FROM atomic_work_request_members m JOIN atomic_work_attempts a ON a.id=m.attempt_id "
                        + "WHERE m.request_id=?)",
                requestId);
        jdbc.update(
                "UPDATE job_execution_histories SET status='FAILED' WHERE id IN ("
                        + "SELECT a.execution_id FROM atomic_work_request_members m JOIN atomic_work_attempts a ON a.id=m.attempt_id "
                        + "WHERE m.request_id=? AND m.is_target)",
                requestId);
        var active = query.list("active", 20, null, null, null).items().getFirst();
        assertThat(active.memberCounts()).containsEntry("RUNNING", 2L).containsEntry("FAILED", 1L);
        assertThat(active.hasFailure()).isTrue();
        assertThat(active.isSettled()).isFalse();
        assertThat(active.state()).isEqualTo("PREPARED");
        jdbc.update(
                "UPDATE job_execution_histories SET status='SUCCESS' WHERE status='RUNNING' AND id<>?",
                root);
        for (int pass = 0; pass < 3; pass++) graph.reconcile();
        assertThat(query.list("active", 20, null, null, null).items()).isEmpty();
        var historical = query.list("history", 20, null, null, null).items().getFirst();
        assertThat(historical.state()).isEqualTo("FAILED");
        assertThat(historical.isSettled()).isTrue();
        assertThat(historical.hasFailure()).isTrue();
        assertThat(historical.unfinishedMembers()).isZero();
        assertThat(historical.elapsedMs())
                .isEqualTo(
                        Duration.between(historical.startedAt(), historical.finishedAt())
                                .toMillis());
        assertThat(query.list("all", 100, null, null, null).items()).hasSize(1);
    }

    @Test
    void pollingSeparatesCancelledOwnersFromProgressOfSharedAttempts() {
        var query =
                context.getBean(
                        com.omni.platform.modules.scheduler.work.GraphWorkRequestQueryService
                                .class);
        Instant accepted = Instant.parse("2026-11-06T12:00:00Z");
        UUID cancelled = pollingRequest("cancelled-poll", accepted);
        UUID surviving = pollingRequest("surviving-poll", accepted);
        assertThat(count("atomic_work_attempts")).isEqualTo(3);
        assertThat(graph.cancel(request(cancelled), "operator", accepted.plusSeconds(2))).isTrue();
        var history = query.list("history", 20, null, null, null).items().getFirst();
        assertThat(history.state()).isEqualTo("CANCELLED");
        assertThat(history.elapsedMs()).isEqualTo(2000);
        assertThat(history.isSettled()).isFalse();
        assertThat(history.memberCounts()).containsEntry("PENDING", 3L);
        assertThat(query.list("active", 20, null, null, null).items())
                .singleElement()
                .satisfies(item -> assertThat(item.executionId()).isEqualTo(surviving));
        jdbc.update(
                "UPDATE job_execution_histories SET status='SUCCESS',records_synced=5,records_skipped=0 "
                        + "WHERE id IN (SELECT execution_id FROM atomic_work_attempts)");
        for (int pass = 0; pass < 3; pass++) graph.reconcile();
        var results = query.list("history", 20, null, null, null).items();
        assertThat(results)
                .hasSize(2)
                .allSatisfy(
                        item -> {
                            assertThat(item.isSettled()).isTrue();
                            assertThat(item.hasFailure()).isFalse();
                            assertThat(item.memberCounts()).containsEntry("SUCCESS", 3L);
                        });
        assertThat(
                        results.stream()
                                .filter(item -> item.executionId().equals(surviving))
                                .findFirst()
                                .orElseThrow())
                .satisfies(
                        item -> {
                            assertThat(item.state()).isEqualTo("SUCCESS");
                            assertThat(item.recordsSynced()).isEqualTo(5);
                            assertThat(item.recordsSkipped()).isZero();
                        });
        assertThat(
                        results.stream()
                                .filter(item -> item.executionId().equals(cancelled))
                                .findFirst()
                                .orElseThrow()
                                .state())
                .isEqualTo("CANCELLED");
    }

    int count(String table) {
        return jdbc.queryForObject("SELECT count(*) FROM " + table, Integer.class);
    }

    @Test
    void backfillEnrollsItsDatedPriceIndicatorChainWithoutEnablingRealtimeOrChangingCron() {
        var actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(graph);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "backfillEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "registrationConsumerEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "enabled", false);
        try {
            jdbc.update("UPDATE job_definitions SET schedule_enabled=false");
            var target = target(JobType.SYNC_INDICATORS);
            var nextRun =
                    jdbc.queryForObject(
                            "SELECT next_run FROM job_definitions WHERE id=?",
                            java.sql.Timestamp.class,
                            target.getId());
            var day =
                    NOW.atZone(com.omni.platform.modules.scheduler.expansion.WorkExpansion.ZONE)
                            .toLocalDate();
            String expansion =
                    JsonMapper.builder()
                            .build()
                            .writeValueAsString(
                                    Map.of(
                                            "dateFrom",
                                            day.toString(),
                                            "dateTo",
                                            day.toString(),
                                            "sectorCodes",
                                            List.of(
                                                    JobDefinitionConfig.ENABLED_SECTOR_CODES
                                                            .getFirst()),
                                            "sectorLevel",
                                            2,
                                            "force",
                                            true));
            var request =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.BACKFILL,
                            "operator",
                            "backfill-chain",
                            "Backfill verification",
                            null,
                            expansion);
            var execution =
                    graph.prepareBackfill(request, target.getId(), NOW, Map.of("force", true));
            assertThat(graph.isEnabled()).isFalse();
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT mode FROM atomic_work_requests WHERE execution_id=?",
                                    String.class,
                                    execution))
                    .isEqualTo("BACKFILL");
            assertThat(count("atomic_work_attempts")).isEqualTo(3);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT next_run FROM job_definitions WHERE id=?",
                                    java.sql.Timestamp.class,
                                    target.getId()))
                    .isEqualTo(nextRun);
            assertThat(count("output_completion_contracts")).isEqualTo(2);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT count(*) FROM job_execution_histories WHERE meta_json ? 'backfillPolicy'",
                                    Integer.class))
                    .isEqualTo(3);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT count(*) FROM scheduler_outbox_messages WHERE status='PUBLISHED'",
                                    Integer.class))
                    .isZero();
            assertThat(graph.prepareBackfill(request, target.getId(), NOW, Map.of("force", true)))
                    .isEqualTo(execution);
            assertThat(count("atomic_work_attempts")).isEqualTo(3);
            var changed =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            request.mode(),
                            request.actor(),
                            request.idempotencyKey(),
                            request.reason(),
                            null,
                            expansion.replace("\"force\":true", "\"force\":false"));
            assertThatThrownBy(
                            () ->
                                    graph.prepareBackfill(
                                            changed, target.getId(), NOW, Map.of("force", false)))
                    .isInstanceOf(IllegalArgumentException.class)
                    .hasMessageContaining("IDEMPOTENCY_CONFLICT");
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "backfillEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "registrationConsumerEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(actual, "enabled", true);
        }
    }

    @ParameterizedTest
    @ValueSource(strings = {"single", "sector", "inactive", "outside", "missing"})
    void backfillSymbolScopePreservesCompleteMembershipAndScopeBoundIdempotency(String scenario) {
        var actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(graph);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "backfillEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "registrationConsumerEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "enabled", false);
        try {
            jdbc.update("UPDATE job_definitions SET schedule_enabled=false");
            String sector = JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst();
            jdbc.update(
                    "INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES "
                            + "('BBB','HOSE',true,jsonb_build_object('sectorLv2Code',?::text)),"
                            + "('CCC','HOSE',false,jsonb_build_object('sectorLv2Code',?::text)),"
                            + "('DDD','HOSE',true,'{\"sectorLv2Code\":\"OTHER\"}'::jsonb)",
                    sector,
                    sector);
            var day =
                    NOW.atZone(com.omni.platform.modules.scheduler.expansion.WorkExpansion.ZONE)
                            .toLocalDate();
            String selected =
                    switch (scenario) {
                        case "inactive" -> "HOSE-CCC";
                        case "outside" -> "HOSE-DDD";
                        case "missing" -> "HOSE-EEE";
                        default -> "HOSE-AAA";
                    };
            var expansion =
                    new java.util.LinkedHashMap<String, Object>(
                            Map.of(
                                    "dateFrom",
                                    day.toString(),
                                    "dateTo",
                                    day.toString(),
                                    "sectorCodes",
                                    List.of(sector),
                                    "sectorLevel",
                                    2,
                                    "force",
                                    true));
            if (!scenario.equals("sector"))
                expansion.put("scope", Map.of("type", "SYMBOL", "key", selected));
            var json = JsonMapper.builder().build();
            var request =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.BACKFILL,
                            "operator",
                            "symbol-scope",
                            "Bounded symbol verification",
                            null,
                            json.writeValueAsString(expansion));
            var target = target(JobType.SYNC_INDICATORS);
            if (!scenario.equals("single") && !scenario.equals("sector")) {
                assertThatThrownBy(
                                () ->
                                        graph.prepareBackfill(
                                                request,
                                                target.getId(),
                                                NOW,
                                                Map.of("force", true)))
                        .isInstanceOf(IllegalArgumentException.class)
                        .hasMessageContaining("BACKFILL_SYMBOL_NOT_ACTIVE_IN_SECTOR");
                assertThat(count("atomic_work_requests")).isZero();
                assertThat(count("atomic_work_attempts")).isZero();
                assertThat(count("output_completion_contracts")).isZero();
                return;
            }
            var execution =
                    graph.prepareBackfill(request, target.getId(), NOW, Map.of("force", true));
            var members =
                    jdbc.queryForList(
                            "SELECT e.meta_json->>'workKey' FROM atomic_work_request_members m "
                                    + "JOIN atomic_work_attempts a ON a.id=m.attempt_id "
                                    + "JOIN job_execution_histories e ON e.id=a.execution_id "
                                    + "WHERE m.request_id=? AND m.is_target ORDER BY 1",
                            String.class,
                            graph.requestId(execution));
            assertThat(members)
                    .containsExactlyElementsOf(
                            scenario.equals("sector")
                                    ? List.of("HOSE-AAA", "HOSE-BBB")
                                    : List.of("HOSE-AAA"));
            assertThat(count("atomic_work_attempts")).isEqualTo(scenario.equals("sector") ? 5 : 3);
            assertThat(graph.prepareBackfill(request, target.getId(), NOW, Map.of("force", true)))
                    .isEqualTo(execution);
            expansion.put("scope", Map.of("type", "SYMBOL", "key", "HOSE-BBB"));
            var changed =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            request.mode(),
                            request.actor(),
                            request.idempotencyKey(),
                            request.reason(),
                            null,
                            json.writeValueAsString(expansion));
            assertThatThrownBy(
                            () ->
                                    graph.prepareBackfill(
                                            changed, target.getId(), NOW, Map.of("force", true)))
                    .isInstanceOf(IllegalArgumentException.class)
                    .hasMessageContaining("IDEMPOTENCY_CONFLICT");
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "backfillEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "registrationConsumerEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(actual, "enabled", true);
        }
    }

    @ParameterizedTest
    @ValueSource(strings = {"SYNC_SIGNALS", "EVALUATE_SIGNALS"})
    void signalBackfillRequiresHistoryWritersPausedWithoutBlockingIndicatorOnlyGoal(String writer) {
        Object actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(graph);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "backfillEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "registrationConsumerEnabled", true);
        try {
            jdbc.update("UPDATE job_definitions SET schedule_enabled=false");
            jdbc.update(
                    "UPDATE job_definitions SET schedule_enabled=true WHERE job_type=?", writer);
            String expansion =
                    context.getBean("jsonMapper", JsonMapper.class)
                            .writeValueAsString(
                                    Map.of(
                                            "dateFrom",
                                            "2035-01-02",
                                            "dateTo",
                                            "2035-01-02",
                                            "sectorLevel",
                                            2,
                                            "sectorCodes",
                                            List.of(
                                                    JobDefinitionConfig.ENABLED_SECTOR_CODES
                                                            .getFirst())));
            var signalRequest =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.BACKFILL,
                            "operator",
                            "signal-drain",
                            "Signal drain guard",
                            null,
                            expansion);
            assertThatThrownBy(
                            () ->
                                    graph.prepareBackfill(
                                            signalRequest,
                                            target(JobType.SYNC_SIGNALS).getId(),
                                            NOW,
                                            Map.of()))
                    .isInstanceOf(IllegalStateException.class)
                    .hasMessageContaining("PAUSED_AND_DRAINED");
            assertThat(count("atomic_work_requests")).isZero();
            var indicatorRequest =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            signalRequest.mode(),
                            "operator",
                            "indicator-not-blocked",
                            "Indicator guard compatibility",
                            null,
                            expansion);
            assertThatCode(
                            () ->
                                    graph.prepareBackfill(
                                            indicatorRequest,
                                            target(JobType.SYNC_INDICATORS).getId(),
                                            NOW,
                                            Map.of()))
                    .doesNotThrowAnyException();
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "backfillEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "registrationConsumerEnabled", false);
        }
    }

    @ParameterizedTest
    @ValueSource(booleans = {false, true})
    void failedTargetKeepsHealthyMembersAdmissibleUntilEveryMemberSettles(
            boolean unfinishedAncestor) {
        jdbc.update(
                "INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES ('BBB','HOSE',true,jsonb_build_object('sectorLv2Code',?::text))",
                JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst());
        var target = target(JobType.SYNC_INDICATORS);
        var request =
                new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                        com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.MANUAL,
                        "operator",
                        "settlement",
                        "Request settlement verification",
                        null,
                        "{}");
        UUID root = graph.prepare(request, target.getId(), claim(target), NOW, Map.of());
        UUID requestId = request(root);
        var members =
                jdbc.queryForList(
                        "SELECT a.execution_id,m.is_target FROM atomic_work_request_members m JOIN atomic_work_attempts a ON a.id=m.attempt_id WHERE m.request_id=? ORDER BY a.execution_id",
                        requestId);
        var targets =
                members.stream().filter(m -> Boolean.TRUE.equals(m.get("is_target"))).toList();
        assertThat(targets).hasSize(2);
        UUID failed = (UUID) targets.getFirst().get("execution_id");
        UUID unfinished =
                (UUID)
                        (unfinishedAncestor
                                        ? members.stream()
                                                .filter(
                                                        m ->
                                                                !Boolean.TRUE.equals(
                                                                        m.get("is_target")))
                                                .findFirst()
                                                .orElseThrow()
                                        : targets.getLast())
                                .get("execution_id");
        jdbc.update(
                "UPDATE job_execution_histories SET status='SUCCESS' WHERE id IN (SELECT a.execution_id FROM atomic_work_request_members m JOIN atomic_work_attempts a ON a.id=m.attempt_id WHERE m.request_id=?)",
                requestId);
        jdbc.update("UPDATE job_execution_histories SET status='FAILED' WHERE id=?", failed);
        jdbc.update("UPDATE job_execution_histories SET status='PENDING' WHERE id=?", unfinished);
        graph.reconcile();
        var progress = graph.inspect(requestId);
        assertThat(progress)
                .containsEntry("hasFailure", true)
                .containsEntry("isSettled", false)
                .containsEntry("unfinishedMembers", 1L);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE id=?",
                                String.class,
                                requestId))
                .isEqualTo("PREPARED");
        if (!unfinishedAncestor)
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT atomic_work_admissible(?)", Boolean.class, unfinished))
                    .isTrue();
        jdbc.update("UPDATE job_execution_histories SET status='SUCCESS' WHERE id=?", unfinished);
        for (int i = 0; i < 3; i++) graph.reconcile();
        assertThat(graph.inspect(requestId))
                .containsEntry("hasFailure", true)
                .containsEntry("isSettled", true)
                .containsEntry("unfinishedMembers", 0L);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE id=?",
                                String.class,
                                requestId))
                .isEqualTo("FAILED");
        assertThat(
                        jdbc.queryForObject(
                                "SELECT status FROM job_execution_histories WHERE id=?",
                                String.class,
                                root))
                .isEqualTo("FAILED");
    }

    @ParameterizedTest
    @ValueSource(booleans = {false, true})
    void rootCountsOnlyTargetsAndPreservesUnknownCounters(boolean missingCounter) {
        jdbc.update(
                "INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES ('BBB','HOSE',true,jsonb_build_object('sectorLv2Code',?::text))",
                JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst());
        var definition = target(JobType.SYNC_INDICATORS);
        var counterRequest =
                new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                        com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.MANUAL,
                        "operator",
                        "target-counters",
                        "Target counter regression",
                        null,
                        "{}");
        UUID root =
                graph.prepare(counterRequest, definition.getId(), claim(definition), NOW, Map.of());
        UUID requestId = request(root);
        jdbc.update(
                "UPDATE job_execution_histories SET status='SUCCESS',records_synced=1000,records_skipped=100 "
                        + "WHERE id IN (SELECT a.execution_id FROM atomic_work_request_members m "
                        + "JOIN atomic_work_attempts a ON a.id=m.attempt_id WHERE m.request_id=?)",
                requestId);
        var targets =
                jdbc.queryForList(
                        "SELECT a.execution_id FROM atomic_work_request_members m "
                                + "JOIN atomic_work_attempts a ON a.id=m.attempt_id WHERE m.request_id=? AND m.is_target "
                                + "ORDER BY a.execution_id",
                        UUID.class,
                        requestId);
        assertThat(targets).hasSize(2);
        jdbc.update(
                "UPDATE job_execution_histories SET records_synced=7,records_skipped=0 WHERE id=?",
                targets.getFirst());
        jdbc.update(
                "UPDATE job_execution_histories SET records_synced=?,records_skipped=3 WHERE id=?",
                missingCounter ? null : 11,
                targets.getLast());
        for (int pass = 0; pass < 3; pass++) graph.reconcile();
        var result =
                jdbc.queryForMap(
                        "SELECT status,records_synced,records_skipped FROM job_execution_histories WHERE id=?",
                        root);
        assertThat(result)
                .containsEntry("status", "SUCCESS")
                .containsEntry("records_synced", missingCounter ? null : 18)
                .containsEntry("records_skipped", 3);
        // A later reconciliation must not rewrite the closed root's counters.
        jdbc.update(
                "UPDATE job_execution_histories SET records_synced=999 WHERE id=?",
                targets.getFirst());
        graph.reconcile();
        assertThat(
                        jdbc.queryForMap(
                                "SELECT status,records_synced,records_skipped FROM job_execution_histories WHERE id=?",
                                root))
                .isEqualTo(result);
    }

    @Test
    void workerReceiptMovesPreparedMemberToRunningButCannotReopenTerminalAttempt() {
        UUID root = prepare(target(JobType.SYNC_INDICATORS), "worker-receipt");
        var row =
                jdbc.queryForMap(
                        "SELECT e.id,e.job_id,e.parent_log_id,e.status,e.started_at,e.meta_json->>'workKey' AS work_key "
                                + "FROM atomic_work_request_members m JOIN atomic_work_attempts a ON a.id=m.attempt_id "
                                + "JOIN job_execution_histories e ON e.id=a.execution_id WHERE m.request_id=? AND m.is_target",
                        request(root));
        assertThat(row.get("status")).isEqualTo("PENDING");
        assertThat(row.get("started_at")).isNull();
        var jobs = context.getBean(JobService.class);
        var running =
                new com.omni.platform.modules.scheduler.messaging.JobStatusMessage(
                        row.get("job_id").toString(),
                        row.get("id").toString(),
                        row.get("parent_log_id").toString(),
                        com.omni.platform.shared.executions.WorkType.SYMBOL,
                        row.get("work_key").toString(),
                        "RUNNING",
                        Map.of("workerStarted", true),
                        null,
                        NOW.plusSeconds(1),
                        null,
                        0,
                        null,
                        0);
        jobs.applyStatus(running);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT status FROM job_execution_histories WHERE id=?",
                                String.class,
                                row.get("id")))
                .isEqualTo("RUNNING");
        assertThat(
                        jdbc.queryForObject(
                                "SELECT finished_at FROM job_execution_histories WHERE id=?",
                                java.sql.Timestamp.class,
                                row.get("id")))
                .isNull();
        jobs.applyStatus(
                new com.omni.platform.modules.scheduler.messaging.JobStatusMessage(
                        running.jobDefinitionId(),
                        running.executionId(),
                        running.parentExecutionId(),
                        running.workType(),
                        running.workKey(),
                        "ERROR",
                        Map.of(),
                        null,
                        running.startedAt(),
                        NOW.plusSeconds(2),
                        1000,
                        "provider error",
                        0));
        jobs.applyStatus(running);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT status FROM job_execution_histories WHERE id=?",
                                String.class,
                                row.get("id")))
                .isEqualTo("FAILED");
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.ValueSource(
            strings = {
                "disabled",
                "consumer",
                "planning",
                "scheduled",
                "legacy",
                "sector",
                "empty",
                "partial",
                "force",
                "unsupported"
            })
    void backfillRefusesUnsafeOrEmptyInputsWithoutDurableWork(String reason) {
        var actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(graph);
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "backfillEnabled", !reason.equals("disabled"));
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "registrationConsumerEnabled", !reason.equals("consumer"));
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "planningEnabled", !reason.equals("planning"));
        try {
            jdbc.update("UPDATE job_definitions SET schedule_enabled=false");
            var target =
                    target(
                            reason.equals("unsupported")
                                    ? JobType.SYNC_METADATA
                                    : JobType.SYNC_INDICATORS);
            if (reason.equals("scheduled"))
                jdbc.update(
                        "UPDATE job_definitions SET schedule_enabled=true WHERE id=?",
                        target.getId());
            if (reason.equals("partial")) {
                jdbc.update(
                        "UPDATE job_definitions SET config_json=config_json || '{\"exchanges\":[\"HOSE\"]}'::jsonb WHERE id=?",
                        target.getId());
                jdbc.update(
                        "INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES ('BBB','HNX',true,jsonb_build_object('sectorLv2Code',?::text))",
                        JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst());
            }
            if (reason.equals("legacy"))
                jdbc.update(
                        "INSERT INTO job_execution_histories(id,job_id,parent_log_id,used_source,status,started_at,meta_json) VALUES (?,?,?,'VCI','RUNNING',?,'{}'::jsonb)",
                        UUID.randomUUID(),
                        target.getId(),
                        UUID.randomUUID(),
                        java.sql.Timestamp.from(NOW));
            var businessDay =
                    NOW.atZone(com.omni.platform.modules.scheduler.expansion.WorkExpansion.ZONE)
                            .toLocalDate();
            var day = (reason.equals("empty") ? businessDay.minusDays(2) : businessDay).toString();
            String expansion =
                    JsonMapper.builder()
                            .build()
                            .writeValueAsString(
                                    Map.of(
                                            "dateFrom",
                                            day,
                                            "dateTo",
                                            day,
                                            "sectorCodes",
                                            List.of(
                                                    reason.equals("sector")
                                                            ? "UNKNOWN"
                                                            : JobDefinitionConfig
                                                                    .ENABLED_SECTOR_CODES
                                                                    .getFirst()),
                                            "sectorLevel",
                                            2,
                                            "force",
                                            true));
            var request =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.BACKFILL,
                            "operator",
                            "unsafe-" + reason,
                            "Backfill rejection verification",
                            null,
                            expansion);
            assertThatThrownBy(
                            () ->
                                    graph.prepareBackfill(
                                            request,
                                            target.getId(),
                                            NOW,
                                            Map.of("force", !reason.equals("force"))))
                    .isInstanceOfAny(IllegalStateException.class, IllegalArgumentException.class)
                    .hasMessageContaining(
                            switch (reason) {
                                case "disabled", "consumer", "planning" ->
                                        "BACKFILL_DISABLED_OR_REGISTRATION_UNAVAILABLE";
                                case "scheduled", "legacy" ->
                                        "BACKFILL_REQUIRES_PAUSED_AND_DRAINED_LEGACY_WRITERS";
                                case "sector" -> "No active symbols";
                                case "empty" -> "no target work";
                                case "partial" -> "INCOMPLETE_TARGET_MEMBERSHIP";
                                case "unsupported" -> "BACKFILL_UNSUPPORTED_OUTPUT_PROTOCOL";
                                default -> "dataPolicy";
                            });
            assertThat(count("atomic_work_requests")).isZero();
            assertThat(count("atomic_work_attempts")).isZero();
            assertThat(count("output_completion_contracts")).isZero();
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "backfillEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "registrationConsumerEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "planningEnabled", true);
        }
    }

    @Test
    void diagnosticsMeasureDistinctWritersAndRetainedWaitReasons() throws Exception {
        var a = completionFixture("latency-a", false);
        jdbc.update("UPDATE job_execution_histories SET status='FAILED' WHERE id=?", a.execution());
        var b = completionFixture("latency-b", false);

        jdbc.update(
                """
            UPDATE scheduler_outbox_messages o SET status='PUBLISHED',published_at=a.created_at+interval '2 seconds',
              dependency_reason='{"code":"OUTPUT_WRITE_WAITING","detail":"private"}'
            FROM atomic_work_attempts a WHERE a.execution_id=o.execution_id AND o.execution_id=?
            """,
                a.execution());
        jdbc.update(
                """
            UPDATE scheduler_outbox_messages SET available_at=now()+interval '1 hour',
              dependency_reason='{"code":"OUTPUT_WRITE_WAITING","detail":"private"}' WHERE execution_id=?
            """,
                b.execution());
        var sql =
                new org.springframework.core.io.ClassPathResource("diagnostics/p14/performance.sql")
                        .getContentAsString(java.nio.charset.StandardCharsets.UTF_8);
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        var ids = jdbc.queryForList("SELECT id FROM atomic_work_attempts", UUID.class);
        var metrics =
                mapper.readTree(
                        new org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate(
                                        jdbc)
                                .queryForObject(
                                        sql,
                                        Map.of("sample", mapper.writeValueAsString(ids)),
                                        String.class));
        assertThat(metrics.path("waiting").asInt()).isEqualTo(2);
        assertThat(metrics.path("pending").asInt()).isEqualTo(1);
        assertThat(metrics.path("outputs").get(0).path("writers").asInt()).isEqualTo(2);
        assertThat(metrics.path("latency").get(0).path("median").asInt()).isEqualTo(2000);
        assertThat(metrics.toString()).doesNotContain("private");
    }

    @Test
    void diagnosticsPreserveSharedIdentityAndReadOnlyPagination() throws Exception {
        var indicator = target(JobType.SYNC_INDICATORS);
        prepare(indicator, "diagnostics-first");
        prepare(indicator, "diagnostics-second");
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        String sql =
                new org.springframework.core.io.ClassPathResource("diagnostics/p14/snapshot.sql")
                        .getContentAsString(java.nio.charset.StandardCharsets.UTF_8)
                        .replaceAll(":'([a-z_]+)'", ":$1");
        var tx =
                new org.springframework.transaction.support.TransactionTemplate(
                        context.getBean(
                                org.springframework.transaction.PlatformTransactionManager.class));
        tx.setReadOnly(true);
        tx.setIsolationLevel(
                org.springframework.transaction.TransactionDefinition.ISOLATION_REPEATABLE_READ);
        java.util.function.Function<String, tools.jackson.databind.JsonNode> page =
                cursor ->
                        tx.execute(
                                status -> {
                                    jdbc.execute("SET LOCAL statement_timeout='5s'");
                                    return mapper.readTree(
                                            new org.springframework.jdbc.core.namedparam
                                                            .NamedParameterJdbcTemplate(jdbc)
                                                    .queryForObject(
                                                            sql,
                                                            Map.of(
                                                                    "since",
                                                                    NOW.minusSeconds(3600)
                                                                            .toString(),
                                                                    "until",
                                                                    NOW.plusSeconds(1).toString(),
                                                                    "observed_at",
                                                                    NOW.plusSeconds(1).toString(),
                                                                    "after_id",
                                                                    cursor,
                                                                    "row_limit",
                                                                    1),
                                                            String.class));
                                });
        var first = page.apply("");
        assertThat(first.get("requests").size()).isEqualTo(1);
        assertThat(first.get("hasMoreRequests").asBoolean()).isTrue();
        assertThat(first.get("attempts").size()).isEqualTo(3);
        for (var attempt : first.get("attempts")) {
            assertThat(attempt.get("ownerCount").asInt()).isEqualTo(2);
            assertThat(attempt.get("identityMatches").asBoolean()).isTrue();
            assertThat(attempt.get("workerProcessing").isNull()).isTrue();
            assertThat(attempt.get("datasetReady").isNull()).isTrue();
        }
        var second = page.apply(first.get("nextCursor").asText());
        assertThat(second.get("hasMoreRequests").asBoolean()).isFalse();
        assertThat(second.get("requests").get(0).get("graphRequestId"))
                .isNotEqualTo(first.get("requests").get(0).get("graphRequestId"));
        var diagnostics =
                context.getBean(
                        com.omni.platform.modules.scheduler.work.AtomicWorkDiagnosticsService
                                .class);
        var detail = diagnostics.work(first.get("attempts").get(0).get("atomicWorkId").asText());
        assertThat((List<?>) detail.get("attempts")).hasSize(1);
        assertThat((List<?>) detail.get("owners")).hasSize(2);
        assertThat(count("atomic_work_attempts")).isEqualTo(3);
        assertThat(count("atomic_work_requests")).isEqualTo(2);
    }

    @Test
    void backlogCountsOldAndChildExecutionsWithoutCountingTerminalWorkOrMessages() {
        var diagnostics = context.getBean(AtomicWorkDiagnosticsService.class);
        assertThat(diagnostics.backlog())
                .containsEntry("pendingExecutions", 0)
                .containsEntry("runningExecutions", 0)
                .containsEntry("pendingOutboxMessages", 0);

        UUID job = jdbc.queryForObject("SELECT id FROM job_definitions LIMIT 1", UUID.class);
        UUID parent = UUID.randomUUID();
        UUID child = UUID.randomUUID();
        jdbc.update(
                """
                INSERT INTO job_execution_histories
                    (id, job_id, parent_log_id, used_source, status, triggered_at)
                VALUES (?, ?, NULL, 'VCI', 'PENDING', now() - interval '10 days'),
                       (?, ?, ?, 'VCI', 'RUNNING', now()),
                       (gen_random_uuid(), ?, NULL, 'VCI', 'SUCCESS', now())
                """,
                parent,
                job,
                child,
                job,
                parent,
                job);
        jdbc.update(
                """
                INSERT INTO scheduler_outbox_messages
                    (execution_id, message_index, topic, payload, status)
                SELECT id, message_index, 'fixture',
                       jsonb_build_object('executionId', id)::text, status
                FROM (VALUES (?::uuid, 0, 'PENDING'),
                             (?::uuid, 1, 'PENDING'),
                             (?::uuid, 0, 'BLOCKED')) AS messages(id, message_index, status)
                """,
                parent,
                parent,
                child);

        assertThat(diagnostics.backlog())
                .containsEntry("pendingExecutions", 1)
                .containsEntry("runningExecutions", 1)
                .containsEntry("pendingOutboxMessages", 2)
                .containsKey("observedAt");
    }

    @Test
    void diagnosticHttpReadsRequireAuthenticationAndKeepEmptyDistinctFromErrors() throws Exception {
        int port = context.getEnvironment().getRequiredProperty("local.server.port", Integer.class);
        String base = "http://127.0.0.1:" + port + "/api/v1/jobs/atomic-work";
        try (var client = java.net.http.HttpClient.newHttpClient()) {
            for (String path :
                    List.of(
                            "/snapshot",
                            "/published-unfinished",
                            "/backlog",
                            "/work?atomicWorkId=work:" + "a".repeat(64))) {
                var denied =
                        java.net.http.HttpRequest.newBuilder(java.net.URI.create(base + path))
                                .timeout(Duration.ofSeconds(10))
                                .GET()
                                .build();
                assertThat(
                                client.send(
                                                denied,
                                                java.net.http.HttpResponse.BodyHandlers.ofString())
                                        .statusCode())
                        .isEqualTo(401);
            }
            for (String path : List.of("/snapshot", "/published-unfinished", "/backlog")) {
                var allowed =
                        java.net.http.HttpRequest.newBuilder(java.net.URI.create(base + path))
                                .header("X-Omni-User", "test-operator")
                                .timeout(Duration.ofSeconds(10))
                                .GET()
                                .build();
                var response =
                        client.send(allowed, java.net.http.HttpResponse.BodyHandlers.ofString());
                assertThat(response.statusCode()).isEqualTo(200);
                var body =
                        context.getBean("jsonMapper", JsonMapper.class).readTree(response.body());
                if (path.equals("/backlog")) {
                    assertThat(body.get("pendingExecutions").asInt()).isZero();
                    assertThat(body.get("runningExecutions").asInt()).isZero();
                    assertThat(body.get("pendingOutboxMessages").asInt()).isZero();
                } else {
                    assertThat(body.get("version").asInt()).isEqualTo(2);
                }
            }
            var invalid =
                    java.net.http.HttpRequest.newBuilder(
                                    java.net.URI.create(base + "/snapshot?limit=101"))
                            .header("X-Omni-User", "test-operator")
                            .timeout(Duration.ofSeconds(10))
                            .GET()
                            .build();
            assertThat(
                            client.send(invalid, java.net.http.HttpResponse.BodyHandlers.ofString())
                                    .statusCode())
                    .isEqualTo(400);
        }
    }

    @Test
    void diagnosticHttpDetailAndConsolidationReadsExposeDurableRowsAndMissingRequestIs404()
            throws Exception {
        UUID root = prepare(target(JobType.SYNC_INDICATORS), "http-detail");
        UUID requestId = request(root);
        String workId =
                jdbc.queryForObject(
                        "SELECT work_id FROM atomic_work_request_members WHERE request_id=? ORDER BY work_id LIMIT 1",
                        String.class,
                        requestId);
        var changes = context.getBean(DefinitionConsolidationService.class).consolidate(NOW);
        assertThat(changes).isNotEmpty();
        int port = context.getEnvironment().getRequiredProperty("local.server.port", Integer.class);
        String base = "http://127.0.0.1:" + port + "/api/v1/jobs/atomic-work";
        var json = context.getBean("jsonMapper", JsonMapper.class);
        try (var client = java.net.http.HttpClient.newHttpClient()) {
            for (String path :
                    List.of(
                            "/requests/" + requestId,
                            "/requests/" + UUID.randomUUID(),
                            "/work?atomicWorkId=" + workId,
                            "/consolidations")) {
                var response =
                        client.send(
                                java.net.http.HttpRequest.newBuilder(
                                                java.net.URI.create(base + path))
                                        .header("X-Omni-User", "test-operator")
                                        .timeout(Duration.ofSeconds(10))
                                        .GET()
                                        .build(),
                                java.net.http.HttpResponse.BodyHandlers.ofString());
                if (path.startsWith("/requests/") && !path.endsWith(requestId.toString())) {
                    assertThat(response.statusCode()).isEqualTo(404);
                    continue;
                }
                assertThat(response.statusCode()).isEqualTo(200);
                var body = json.readTree(response.body());
                if (path.startsWith("/requests/")) {
                    assertThat(body.path("request").path("id").asText())
                            .isEqualTo(requestId.toString());
                    assertThat(body.path("members").size()).isEqualTo(3);
                } else if (path.startsWith("/work")) {
                    assertThat(body.path("attempts").size()).isEqualTo(1);
                    assertThat(body.path("owners").size()).isEqualTo(1);
                } else {
                    assertThat(body.size()).isEqualTo(changes.size());
                    assertThat(body.get(0).path("inventory").isArray()).isTrue();
                    assertThat(body.get(0).path("inventory").size()).isGreaterThan(1);
                }
            }
        }
        assertThat(count("atomic_work_attempts")).isEqualTo(3);
        assertThat(count("atomic_work_requests")).isEqualTo(1);
    }

    @ParameterizedTest
    @ValueSource(booleans = {false, true})
    void sharedSectorJoinWaitsForEveryExactBranchAndPropagatesFailure(boolean failedBranch) {
        String sector = JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst();
        jdbc.update(
                "INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES ('BBB','HOSE',true,jsonb_build_object('sectorLv2Code',?::text))",
                sector);
        var target = target(JobType.PRECOMPUTE_SECTOR_FEATURES);
        var scope = Map.<String, Object>of("scope", Map.of("type", "SECTOR", "key", sector));
        UUID first =
                preparation.prepareManual(
                        target,
                        claim(target),
                        NOW,
                        "operator",
                        "sector-owner-a",
                        "join",
                        scope,
                        Map.of());
        int attempts = count("atomic_work_attempts");
        UUID second =
                preparation.prepareManual(
                        target,
                        claim(target),
                        NOW,
                        "operator",
                        "sector-owner-b",
                        "join",
                        scope,
                        Map.of());
        assertThat(count("atomic_work_attempts")).isEqualTo(attempts);
        UUID sectorAttempt =
                jdbc.queryForObject(
                        "SELECT attempt_id FROM atomic_work_request_members WHERE request_id=? AND is_target",
                        UUID.class,
                        request(first));
        UUID execution =
                jdbc.queryForObject(
                        "SELECT execution_id FROM atomic_work_attempts WHERE id=?",
                        UUID.class,
                        sectorAttempt);
        var upstream =
                jdbc.queryForList(
                        "SELECT u.execution_id FROM atomic_work_dependencies d JOIN atomic_work_attempts u "
                                + "ON u.id=d.upstream_attempt_id WHERE d.attempt_id=? ORDER BY u.id",
                        UUID.class,
                        sectorAttempt);
        assertThat(upstream).hasSize(2);
        var bindings =
                jdbc.queryForList(
                        "SELECT upstream_attempt_id FROM atomic_work_dependencies WHERE attempt_id=? ORDER BY upstream_attempt_id",
                        UUID.class,
                        sectorAttempt);
        // Finish all other ancestors, leaving exactly one actual join branch incomplete.
        jdbc.update(
                "UPDATE job_execution_histories SET status='SUCCESS' WHERE id IN "
                        + "(SELECT execution_id FROM atomic_work_attempts WHERE id<>?) AND id<>?",
                sectorAttempt,
                upstream.getLast());
        assertThat(
                        jdbc.queryForObject(
                                "SELECT atomic_work_admissible(?)", Boolean.class, execution))
                .isFalse();
        graph.reconcile();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE id=?",
                                String.class,
                                request(second)))
                .isEqualTo("PREPARED");
        assertThat(graph.cancel(request(first), "operator", NOW)).isTrue();
        jdbc.update(
                "UPDATE job_execution_histories SET status=? WHERE id=?",
                failedBranch ? "ERROR" : "SUCCESS",
                upstream.getLast());
        assertThat(
                        jdbc.queryForObject(
                                "SELECT atomic_work_admissible(?)", Boolean.class, execution))
                .isEqualTo(!failedBranch);
        if (!failedBranch) {
            jdbc.update(
                    "UPDATE job_execution_histories SET status='SUCCESS' WHERE id=?", execution);
        }
        for (int pass = 0; pass < 3; pass++) graph.reconcile();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT status FROM job_execution_histories WHERE id=?",
                                String.class,
                                execution))
                .isEqualTo(failedBranch ? "BLOCKED" : "SUCCESS");
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE id=?",
                                String.class,
                                request(second)))
                .isEqualTo(failedBranch ? "FAILED" : "SUCCESS");
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE id=?",
                                String.class,
                                request(first)))
                .isEqualTo("CANCELLED");
        assertThat(
                        jdbc.queryForList(
                                "SELECT upstream_attempt_id FROM atomic_work_dependencies WHERE attempt_id=? ORDER BY upstream_attempt_id",
                                UUID.class,
                                sectorAttempt))
                .isEqualTo(bindings);
        assertThat(count("atomic_work_attempts")).isEqualTo(attempts);
    }

    @Test
    void overlappingRequestsShareIndependentAncestorRunsAndCancellationKeepsOtherOwner() {
        var indicator = target(JobType.SYNC_INDICATORS);
        UUID first = prepare(indicator, "first"), second = prepare(indicator, "second");
        assertThat(second).isNotEqualTo(first);
        assertThat(count("atomic_work_attempts")).isEqualTo(3); // catalog, stock, indicator
        assertThat(count("job_runs")).isEqualTo(3);
        assertThat(count("atomic_work_request_members")).isEqualTo(6);
        assertThat(graph.cancel(request(first), "wrong-owner", NOW)).isFalse();
        assertThat(graph.cancel(request(first), "operator", NOW)).isTrue();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM atomic_work_attempts a WHERE atomic_work_admissible(a.execution_id)",
                                Integer.class))
                .isEqualTo(1);
        graph.reconcile();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM atomic_work_attempts a JOIN job_execution_histories e ON e.id=a.execution_id "
                                        + "WHERE e.status IN ('FAILED','BLOCKED')",
                                Integer.class))
                .isZero();
        assertThat(graph.inspect(request(second)).get("members")).asList().hasSize(3);
        assertThat(prepare(indicator, "second")).isEqualTo(second);
        assertThat(count("atomic_work_attempts")).isEqualTo(3);
        assertThat(graph.cancel(request(second), "operator", NOW)).isTrue();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM atomic_work_attempts a WHERE atomic_work_admissible(a.execution_id)",
                                Integer.class))
                .isZero();
        prepare(indicator, "reattach");
        assertThat(count("atomic_work_attempts"))
                .isEqualTo(6); // Closed owners cannot donate attempts.
        assertThatThrownBy(
                        () ->
                                jdbc.update(
                                        "UPDATE atomic_work_request_members SET is_target=false WHERE request_id=?",
                                        request(second)))
                .hasMessageContaining("immutable");
        assertThatThrownBy(
                        () ->
                                jdbc.update(
                                        "UPDATE atomic_work_attempts SET upstream_attempt_ids='[]'"))
                .hasMessageContaining("immutable");
    }

    @Test
    void concurrentDifferentTargetsAcquireCommonAncestorsOnlyOnce() throws Exception {
        var indicator = target(JobType.SYNC_INDICATORS);
        var features = target(JobType.PRECOMPUTE_SYMBOL_FEATURES);
        var firstLease = claim(indicator);
        var secondLease = claim(features);
        var expansion =
                Map.<String, Object>of("scope", Map.of("type", "SYMBOL", "key", "HOSE-AAA"));
        var first =
                CompletableFuture.supplyAsync(
                        () ->
                                preparation.prepareManual(
                                        indicator,
                                        firstLease,
                                        NOW,
                                        "operator",
                                        "concurrent-a",
                                        "I9",
                                        expansion,
                                        Map.of()));
        var second =
                CompletableFuture.supplyAsync(
                        () ->
                                preparation.prepareManual(
                                        features,
                                        secondLease,
                                        NOW,
                                        "operator",
                                        "concurrent-b",
                                        "I9",
                                        expansion,
                                        Map.of()));
        CompletableFuture.allOf(first, second).get(90, TimeUnit.SECONDS);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM atomic_work_attempts a JOIN job_execution_histories e ON e.id=a.execution_id "
                                        + "JOIN job_definitions d ON d.id=e.job_id WHERE d.job_type='SYNC_STOCK_PRICE'",
                                Integer.class))
                .isEqualTo(1);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT max(n) FROM (SELECT count(*) n FROM atomic_work_attempts GROUP BY work_id) x",
                                Integer.class))
                .isEqualTo(1);
    }

    @Test
    void barrierIsRecheckedAtClaimAndUpstreamFailurePropagatesWithoutChangingOldAttempts() {
        UUID execution = prepare(target(JobType.SYNC_INDICATORS), "failure");
        UUID downstream =
                jdbc.queryForObject(
                        "SELECT a.execution_id FROM atomic_work_request_members m JOIN atomic_work_attempts a ON a.id=m.attempt_id WHERE m.request_id=? AND m.is_target",
                        UUID.class,
                        request(execution));
        UUID message =
                jdbc.queryForObject(
                        "SELECT id FROM scheduler_outbox_messages WHERE execution_id=?",
                        UUID.class,
                        downstream);
        assertThat(
                        context.getBean(SchedulerOutboxService.class)
                                .claimEligible(
                                        message, NOW, "test", Duration.ofMinutes(2), Map.of()))
                .isNull();
        jdbc.update(
                "UPDATE job_execution_histories SET status='FAILED',finished_at=? WHERE id IN "
                        + "(SELECT a.execution_id FROM atomic_work_attempts a WHERE a.upstream_attempt_ids='[]'::jsonb)",
                java.sql.Timestamp.from(NOW));
        for (int i = 0; i < 8; i++) graph.reconcile();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE execution_id=?",
                                String.class,
                                execution))
                .isEqualTo("FAILED");
        int old = count("atomic_work_attempts");
        var target = target(JobType.SYNC_INDICATORS);
        graph.retry(request(execution), "operator", "retry-new-key", claim(target), NOW);
        assertThat(count("atomic_work_attempts")).isGreaterThan(old);
        assertThat(prepare(target, "failure")).isEqualTo(execution);
    }

    @Test
    void completionAndFreshRequestDoNotMistakeSuccessForAnInfiniteFreshnessCache() {
        UUID first = prepare(target(JobType.SYNC_INDICATORS), "done");
        jdbc.update(
                "UPDATE job_execution_histories SET status='SUCCESS',finished_at=? WHERE id IN (SELECT execution_id FROM atomic_work_attempts)",
                java.sql.Timestamp.from(NOW));
        for (int i = 0; i < 3; i++) graph.reconcile();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE execution_id=?",
                                String.class,
                                first))
                .isEqualTo("SUCCESS");
        prepare(target(JobType.SYNC_INDICATORS), "refresh");
        assertThat(count("atomic_work_attempts")).isEqualTo(6);
        assertThat(count("scheduler_outbox_messages")).isEqualTo(6);
    }

    @Test
    void failedExpansionRollsBackAllDurableIntentAndPreservesClaimForRecovery() {
        var target = target(JobType.SYNC_INDICATORS);
        var lease = claim(target);
        assertThatThrownBy(
                        () ->
                                preparation.prepareManual(
                                        target,
                                        lease,
                                        NOW,
                                        "operator",
                                        "invalid",
                                        "I9",
                                        Map.of("dateFrom", "2035-02-01", "dateTo", "2035-02-01"),
                                        Map.of()))
                .hasMessageContaining("Invalid");
        assertThat(count("atomic_work_requests")).isZero();
        assertThat(count("atomic_work_attempts")).isZero();
        assertThat(count("job_runs")).isZero();
        assertThat(count("scheduler_outbox_messages")).isZero();
    }

    @Test
    void consolidationPreservesHistoricalOffsetsAndRollsBackWithoutRewindingCadence() {
        var service = context.getBean(DefinitionConsolidationService.class);
        var stock = target(JobType.SYNC_STOCK_PRICE);
        UUID history =
                jdbc.queryForObject(
                        "INSERT INTO job_execution_histories(job_id,used_source,status,meta_json,new_offset,finished_at) "
                                + "VALUES (?,'VND','SUCCESS','{\"workType\":\"SYMBOL\",\"workKey\":\"HOSE-AAA\"}','2035-01-01',now()) RETURNING id",
                        UUID.class,
                        stock.getId());
        var applied = service.consolidate(NOW);
        assertThat(applied).isNotEmpty();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM job_definitions WHERE NOT schedule_enabled",
                                Integer.class))
                .isPositive();
        UUID retained =
                jdbc.queryForObject(
                        "SELECT retained_definition_id FROM job_definition_history_aliases WHERE definition_id=?",
                        UUID.class,
                        stock.getId());
        assertThat(
                        context.getBean(JobExecutionHistoryRepository.class)
                                .findLastOffset(retained, "HOSE-AAA"))
                .contains("2035-01-01");
        String before =
                jdbc.queryForObject(
                        "SELECT job_id::text FROM job_execution_histories WHERE id=?",
                        String.class,
                        history);
        for (UUID id : applied) assertThat(service.rollback(id, NOW)).isTrue();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT job_id::text FROM job_execution_histories WHERE id=?",
                                String.class,
                                history))
                .isEqualTo(before);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM job_definitions WHERE canonical_definition_id IS NOT NULL",
                                Integer.class))
                .isZero();
    }

    @Test
    void expiredTokenCanPersistWaitingAndUncoverReadyRows() {
        prepare(target(JobType.SYNC_INDICATORS), "lease");
        UUID message =
                jdbc.queryForObject(
                        "SELECT o.id FROM scheduler_outbox_messages o JOIN atomic_work_attempts a ON a.execution_id=o.execution_id WHERE a.upstream_attempt_ids='[]'::jsonb",
                        UUID.class);
        jdbc.update(
                "UPDATE scheduler_outbox_messages SET claim_token=?,claimed_by='dead',claim_until=now()-interval '1 minute' WHERE id=?",
                UUID.randomUUID(),
                message);
        assertThat(
                        context.getBean(SchedulerOutboxService.class)
                                .markWaiting(message, NOW.plusSeconds(30), "WAITING_DATA"))
                .isTrue();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT claim_token IS NULL AND dependency_reason='WAITING_DATA' FROM scheduler_outbox_messages WHERE id=?",
                                Boolean.class,
                                message))
                .isTrue();
        var metadata = target(JobType.SYNC_METADATA);
        UUID root =
                preparation.prepareManual(
                        metadata,
                        claim(metadata),
                        NOW,
                        "operator",
                        "ready-behind-waiting",
                        "I9",
                        Map.of(),
                        Map.of());
        UUID ready =
                jdbc.queryForObject(
                        "SELECT a.execution_id FROM atomic_work_request_members m JOIN atomic_work_attempts a ON a.id=m.attempt_id WHERE m.request_id=? AND m.is_target",
                        UUID.class,
                        request(root));
        assertThat(context.getBean(SchedulerOutboxService.class).findCandidates(NOW, 1))
                .singleElement()
                .satisfies(candidate -> assertThat(candidate.executionId()).isEqualTo(ready));
    }

    @Test
    void expiredTokenCanPersistBlockedAndPropagateItsFailure() {
        UUID root = prepare(target(JobType.SYNC_INDICATORS), "blocked-lease");
        UUID message =
                jdbc.queryForObject(
                        "SELECT o.id FROM scheduler_outbox_messages o JOIN atomic_work_attempts a ON a.execution_id=o.execution_id WHERE a.upstream_attempt_ids='[]'::jsonb",
                        UUID.class);
        jdbc.update(
                "UPDATE scheduler_outbox_messages SET claim_token=?,claimed_by='dead',claim_until=now()-interval '1 minute' WHERE id=?",
                UUID.randomUUID(),
                message);
        assertThat(
                        context.getBean(SchedulerOutboxService.class)
                                .markBlocked(message, NOW, "NO_PROVIDER"))
                .isTrue();
        for (int i = 0; i < 8; i++) graph.reconcile();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE execution_id=?",
                                String.class,
                                root))
                .isEqualTo("FAILED");
    }

    @Test
    void rolledBackConsolidationRejectsNewerOperatorConfig() {
        var service = context.getBean(DefinitionConsolidationService.class);
        UUID change = service.consolidate(NOW).getFirst();
        UUID retained =
                jdbc.queryForObject(
                        "SELECT retained_definition_id FROM job_definition_consolidations WHERE id=?",
                        UUID.class,
                        change);
        jdbc.update(
                "UPDATE job_definitions SET config_json=config_json || '{\"sectorLevel\":1}'::jsonb WHERE id=?",
                retained);
        assertThatThrownBy(() -> service.rollback(change, NOW)).hasMessageContaining("conflict");
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM job_definition_consolidations WHERE id=?",
                                String.class,
                                change))
                .isEqualTo("APPLIED");
    }

    @Test
    void requestKeyCannotSilentlyChangeAcceptedParameters() {
        var target = target(JobType.SYNC_INDICATORS);
        prepare(target, "fixed-key");
        var lease = claim(target);
        assertThatThrownBy(
                        () ->
                                preparation.prepareManual(
                                        target,
                                        lease,
                                        NOW,
                                        "operator",
                                        "fixed-key",
                                        "I9",
                                        Map.of(
                                                "scope",
                                                Map.of("type", "SYMBOL", "key", "HOSE-AAA"),
                                                "parameters",
                                                Map.of("indicatorSource", "close")),
                                        Map.of()))
                .hasMessageContaining("IDEMPOTENCY_CONFLICT");
        assertThat(count("atomic_work_attempts")).isEqualTo(3);
    }

    @Test
    void restartReplaysStoredMembershipWithoutAnotherExpansion() {
        var target = target(JobType.SYNC_INDICATORS);
        UUID original = prepare(target, "restart-key");
        UUID request = request(original);
        stop();
        start();
        assertThat(graph.inspect(request).get("members")).asList().hasSize(3);
        assertThat(prepare(target(JobType.SYNC_INDICATORS), "restart-key")).isEqualTo(original);
        assertThat(count("atomic_work_attempts")).isEqualTo(3);
    }

    @Test
    void workDiagnosticsRetainTheExistingAuthenticationBoundary() throws Exception {
        int port = context.getEnvironment().getRequiredProperty("local.server.port", Integer.class);
        try (var client = java.net.http.HttpClient.newHttpClient()) {
            var response =
                    client.send(
                            java.net.http.HttpRequest.newBuilder(
                                            java.net.URI.create(
                                                    "http://127.0.0.1:"
                                                            + port
                                                            + "/api/v1/jobs/atomic-work/consolidations"))
                                    .GET()
                                    .build(),
                            java.net.http.HttpResponse.BodyHandlers.discarding());
            assertThat(response.statusCode()).isIn(401, 403);
        }
    }

    @Test
    void graphSchedulerClaimsAllUncoveredSeedStrategies() {
        jdbc.update("UPDATE job_definitions SET next_run=?", java.sql.Timestamp.from(NOW));
        var catalog = definitions.findAll();
        var expected =
                catalog.stream()
                        .filter(
                                definition ->
                                        definition.getJobType() != JobType.SYNC_SIGNALS
                                                || !"TREND_MOMENTUM_V1"
                                                        .equals(
                                                                definition
                                                                        .getConfigJson()
                                                                        .get("strategy")))
                        .map(JobDefinition::getId)
                        .toList();
        var selected = new ArrayList<SchedulerClaim>();
        int limit = context.getBean(SchedulerProperties.class).claim().batchSize();
        for (int page = 0; page < catalog.size(); page++) {
            var batch = claims.claimDueJobs(NOW);
            assertThat(batch).hasSizeLessThanOrEqualTo(limit);
            selected.addAll(batch);
            if (batch.isEmpty()) break;
        }
        assertThat(selected)
                .extracting(SchedulerClaim::jobDefinitionId)
                .containsExactlyInAnyOrderElementsOf(expected);
        var signals =
                selected.stream()
                        .map(lease -> definitions.findById(lease.jobDefinitionId()).orElseThrow())
                        .filter(definition -> definition.getJobType() == JobType.SYNC_SIGNALS)
                        .map(definition -> definition.getConfigJson().get("strategy"))
                        .toList();
        assertThat(signals).containsExactlyInAnyOrder("ICHIMOKU_V1", "CONFIRMED_TREND_EQUALS");
    }

    @Test
    void narrowIndicatorGraphDoesNotRemoveTheBroadStockSchedule() {
        var stock = target(JobType.SYNC_STOCK_PRICE);
        var indicator = target(JobType.SYNC_INDICATORS);
        jdbc.update("UPDATE job_definitions SET schedule_enabled=false");
        jdbc.update(
                "UPDATE job_definitions SET schedule_enabled=true,next_run=?,config_json=?::jsonb WHERE id=?",
                java.sql.Timestamp.from(NOW),
                "{\"exchanges\":[\"HOSE\"]}",
                stock.getId());
        jdbc.update(
                "UPDATE job_definitions SET schedule_enabled=true,next_run=?,config_json=?::jsonb WHERE id=?",
                java.sql.Timestamp.from(NOW),
                "{\"scope\":{\"type\":\"SYMBOL\",\"key\":\"HOSE-VCB\"}}",
                indicator.getId());
        jdbc.update("INSERT INTO symbols(code,exchange,is_active) VALUES ('VCB','HOSE',true)");
        var plan = preparation.planGraphExpansion(indicator.getId(), Map.of(), NOW);
        assertThat(plan.works())
                .filteredOn(work -> work.jobType() == JobType.SYNC_STOCK_PRICE)
                .isNotEmpty()
                .allSatisfy(work -> assertThat(work.workKey()).isEqualTo("HOSE-VCB"));
        assertThat(claims.claimDueJobs(NOW))
                .extracting(SchedulerClaim::jobDefinitionId)
                .containsExactlyInAnyOrder(stock.getId(), indicator.getId());
    }

    @Test
    void retryRequiresOwnedTerminalRequestAndANewKey() {
        var target = target(JobType.SYNC_INDICATORS);
        UUID root = prepare(target, "owned-retry");
        var lease = claim(target);
        assertThatThrownBy(() -> graph.retry(request(root), "intruder", "new-key", lease, NOW))
                .hasMessageContaining("owned terminal");
        assertThatThrownBy(() -> graph.retry(request(root), "operator", "new-key", lease, NOW))
                .hasMessageContaining("owned terminal");
        assertThat(graph.cancel(request(root), "operator", NOW)).isTrue();
        assertThatThrownBy(() -> graph.retry(request(root), "operator", "owned-retry", lease, NOW))
                .hasMessageContaining("new request key");
        UUID retried = graph.retry(request(root), "operator", "fresh-retry", lease, NOW);
        assertThat(retried).isNotEqualTo(root);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT meta_json->'requestMetadata'->>'retryOf' FROM job_execution_histories WHERE id=?",
                                String.class,
                                retried))
                .isEqualTo(request(root).toString());
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE execution_id=?",
                                String.class,
                                root))
                .isEqualTo("CANCELLED");
    }

    @Test
    void changedTargetAndStaleClaimCannotReplayOrCreateAnyIntent() {
        var target = target(JobType.SYNC_INDICATORS);
        prepare(target, "target-bound");
        int before = count("atomic_work_requests");
        var other = target(JobType.PRECOMPUTE_SYMBOL_FEATURES);
        var otherLease = claim(other);
        assertThatThrownBy(
                        () ->
                                preparation.prepareManual(
                                        other,
                                        otherLease,
                                        NOW,
                                        "operator",
                                        "target-bound",
                                        "test",
                                        Map.of(
                                                "scope",
                                                Map.of("type", "SYMBOL", "key", "HOSE-AAA")),
                                        Map.of()))
                .hasMessageContaining("IDEMPOTENCY_CONFLICT");
        var valid = claim(target);
        var stale =
                new SchedulerClaim(
                        target.getId(),
                        UUID.randomUUID(),
                        valid.claimedBy(),
                        valid.claimedAt(),
                        valid.claimUntil(),
                        valid.scheduledFor());
        assertThatThrownBy(
                        () ->
                                preparation.prepareManual(
                                        target,
                                        stale,
                                        NOW,
                                        "operator",
                                        "stale-claim",
                                        "test",
                                        Map.of(),
                                        Map.of()))
                .hasMessageContaining("CLAIM_STALE");
        assertThat(count("atomic_work_requests")).isEqualTo(before);
        assertThat(count("atomic_work_attempts")).isEqualTo(3);
    }

    @Test
    void consolidationRejectsActiveLeaseAndRollbackDoesNotOverrideOperatorState() {
        var service = context.getBean(DefinitionConsolidationService.class);
        var stock = target(JobType.SYNC_STOCK_PRICE);
        var activeLease = claim(stock);
        assertThatThrownBy(() -> service.consolidate(NOW)).hasMessageContaining("active lease");
        assertThat(count("job_definition_consolidations")).isZero();
        releaseLease(activeLease);
        UUID change = service.consolidate(NOW).getFirst();
        UUID retained =
                jdbc.queryForObject(
                        "SELECT retained_definition_id FROM job_definition_consolidations WHERE id=?",
                        UUID.class,
                        change);
        var rollbackLease = claim(definitions.findById(retained).orElseThrow());
        assertThatThrownBy(() -> service.rollback(change, NOW))
                .hasMessageContaining("identity/lease conflict");
        releaseLease(rollbackLease);
        jdbc.update("UPDATE job_definitions SET schedule_enabled=false WHERE id=?", retained);
        assertThatThrownBy(() -> service.rollback(change, NOW))
                .hasMessageContaining("identity/lease conflict");
        jdbc.update("UPDATE job_definitions SET schedule_enabled=true WHERE id=?", retained);
        assertThat(service.rollback(change, NOW)).isTrue();
        assertThat(service.rollback(change, NOW)).isFalse();
        assertThat(service.rollback(UUID.randomUUID(), NOW)).isFalse();
    }

    @Test
    void overlappingDateRangesShareOnlyTheirIntersectionAndReplayKeepsCancelledMembership() {
        var target = target(JobType.SYNC_INDICATORS);
        var firstRange =
                Map.<String, Object>of(
                        "scope",
                        Map.of("type", "SYMBOL", "key", "HOSE-AAA"),
                        "dateFrom",
                        "2034-12-29",
                        "dateTo",
                        "2035-01-01");
        var secondRange =
                Map.<String, Object>of(
                        "scope",
                        Map.of("type", "SYMBOL", "key", "HOSE-AAA"),
                        "dateFrom",
                        "2035-01-01",
                        "dateTo",
                        "2035-01-02");
        UUID first =
                preparation.prepareManual(
                        target,
                        claim(target),
                        NOW,
                        "operator",
                        "range-a",
                        "overlap",
                        firstRange,
                        Map.of());
        UUID second =
                preparation.prepareManual(
                        target,
                        claim(target),
                        NOW,
                        "operator",
                        "range-b",
                        "overlap",
                        secondRange,
                        Map.of());
        assertThat(count("atomic_work_attempts")).isEqualTo(7);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM (SELECT attempt_id FROM atomic_work_request_members "
                                        + "GROUP BY attempt_id HAVING count(DISTINCT request_id)=2) shared",
                                Integer.class))
                .isEqualTo(3);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM atomic_work_request_members WHERE request_id=?",
                                Integer.class,
                                request(first)))
                .isEqualTo(5);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM atomic_work_request_members WHERE request_id=?",
                                Integer.class,
                                request(second)))
                .isEqualTo(5);
        String accepted =
                jdbc.queryForObject(
                        "SELECT graph_json::text FROM atomic_work_requests WHERE id=?",
                        String.class,
                        request(first));
        assertThat(graph.cancel(request(first), "operator", NOW)).isTrue();
        jdbc.update("INSERT INTO symbols(code,exchange,is_active) VALUES ('NEW','HOSE',true)");
        jdbc.update(
                "UPDATE job_definitions SET config_json=config_json || '{\"timeframe\":\"1h\"}'::jsonb WHERE id=?",
                target.getId());
        assertThat(
                        preparation.prepareManual(
                                target,
                                claim(target),
                                NOW,
                                "operator",
                                "range-a",
                                "overlap",
                                firstRange,
                                Map.of()))
                .isEqualTo(first);
        assertThat(count("atomic_work_attempts")).isEqualTo(7);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT graph_json::text FROM atomic_work_requests WHERE id=?",
                                String.class,
                                request(first)))
                .isEqualTo(accepted);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE id=?",
                                String.class,
                                request(first)))
                .isEqualTo("CANCELLED");
    }

    @Test
    void noOwnerWorkStaysInadmissibleAndANewRequestCreatesIndependentAttempts() {
        var target = target(JobType.SYNC_INDICATORS);
        UUID first = prepare(target, "parking-first"), second = prepare(target, "parking-second");
        assertThat(graph.cancel(request(first), "operator", NOW)).isTrue();
        assertThat(graph.cancel(request(second), "operator", NOW)).isTrue();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM atomic_work_attempts WHERE atomic_work_admissible(execution_id)",
                                Integer.class))
                .isZero();
        UUID catalogExecution =
                jdbc.queryForObject(
                        "SELECT a.execution_id FROM atomic_work_attempts a JOIN job_execution_histories h ON h.id=a.execution_id JOIN job_definitions d ON d.id=h.job_id WHERE d.job_type='SYNC_SYMBOLS'",
                        UUID.class);
        UUID message =
                jdbc.queryForObject(
                        "SELECT id FROM scheduler_outbox_messages WHERE execution_id=?",
                        UUID.class,
                        catalogExecution);
        assertThat(
                        context.getBean(SchedulerOutboxService.class)
                                .claimEligible(
                                        message, NOW, "parked", Duration.ofMinutes(1), Map.of()))
                .isNull();
        UUID replacement = prepare(target, "parking-new-owner");
        assertThat(replacement).isNotIn(first, second);
        assertThat(count("atomic_work_attempts")).isEqualTo(6);
        assertThat(count("scheduler_outbox_messages")).isEqualTo(6);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT atomic_work_admissible(?)",
                                Boolean.class,
                                catalogExecution))
                .isFalse();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM atomic_work_attempts WHERE atomic_work_admissible(execution_id)",
                                Integer.class))
                .isEqualTo(1);
    }

    @Test
    void retainedDataRolloutRehearsalDrainsGraphAndRestoresLegacyWithoutRewritingHistory()
            throws Exception {
        // This seeds terminal fixture state to test control-plane cutover. Actual worker
        // completion/offsets are independently exercised by the four real-worker workflows.
        stop();
        start(false);
        try {
            UUID legacy = prepare(target(JobType.SYNC_INDICATORS), "rollout-retained-v1");
            UUID legacyRun =
                    jdbc.queryForObject(
                            "SELECT job_run_id FROM job_execution_histories WHERE id=?",
                            UUID.class,
                            legacy);
            jdbc.update("UPDATE job_execution_histories SET status='SUCCESS'");
            jdbc.update(
                    "UPDATE scheduler_outbox_messages SET status='PUBLISHED',published_at=CURRENT_TIMESTAMP");
            jdbc.update("UPDATE job_runs SET state='SUCCESS'");
            String frozen =
                    jdbc.queryForObject(
                            "SELECT to_jsonb(r)::text FROM job_runs r WHERE id=?",
                            String.class,
                            legacyRun);
            stop();
            start(true);
            var consolidation = context.getBean(DefinitionConsolidationService.class);
            var changes = consolidation.consolidate(NOW);
            assertThat(changes).isNotEmpty();
            String sector = JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst();
            for (int index = 0; index < 99; index++) {
                jdbc.update(
                        "INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES (?,'HOSE',true,jsonb_build_object('sectorLv2Code',?::text))",
                        "R" + index,
                        sector);
            }
            var target = target(JobType.SYNC_INDICATORS);
            Instant began = Instant.now();
            UUID graphRoot =
                    preparation.prepareManual(
                            target,
                            claim(target),
                            NOW,
                            "operator",
                            "rollout-wide",
                            "bounded catalog rehearsal",
                            Map.of(),
                            Map.of());
            long elapsed = Duration.between(began, Instant.now()).toMillis();
            assertThat(elapsed)
                    .isLessThan(
                            110_000); // Below the real 120-second preparation transaction budget.
            int attempts = count("atomic_work_attempts");
            assertThat(attempts).isGreaterThanOrEqualTo(201);
            assertThat(
                            preparation.prepareManual(
                                    target,
                                    claim(target),
                                    NOW,
                                    "operator",
                                    "rollout-wide",
                                    "replay",
                                    Map.of(),
                                    Map.of()))
                    .isEqualTo(graphRoot);
            assertThat(count("atomic_work_attempts")).isEqualTo(attempts);
            jdbc.update(
                    "UPDATE job_execution_histories SET status='SUCCESS' WHERE id IN (SELECT execution_id FROM atomic_work_attempts)");
            jdbc.update(
                    "UPDATE scheduler_outbox_messages SET status='PUBLISHED',published_at=CURRENT_TIMESTAMP");
            for (int pass = 0; pass < 6; pass++) graph.reconcile();
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT state FROM atomic_work_requests WHERE execution_id=?",
                                    String.class,
                                    graphRoot))
                    .isEqualTo("SUCCESS");
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT count(*) FROM job_runs WHERE state NOT IN ('SUCCESS','FAILED')",
                                    Integer.class))
                    .isZero();
            for (UUID id : changes) assertThat(consolidation.rollback(id, NOW)).isTrue();
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT to_jsonb(r)::text FROM job_runs r WHERE id=?",
                                    String.class,
                                    legacyRun))
                    .isEqualTo(frozen);
            stop();
            start(false);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT to_jsonb(r)::text FROM job_runs r WHERE id=?",
                                    String.class,
                                    legacyRun))
                    .isEqualTo(frozen);
            int before = count("atomic_work_attempts");
            UUID fallback = prepare(target(JobType.SYNC_INDICATORS), "rollout-legacy-after-drain");
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT job_run_id FROM job_execution_histories WHERE id=?",
                                    UUID.class,
                                    fallback))
                    .isNotNull();
            assertThat(count("atomic_work_attempts")).isEqualTo(before);
            var evidence =
                    Map.of(
                            "catalogSymbols",
                            100,
                            "atomicAttempts",
                            attempts,
                            "preparationMs",
                            elapsed,
                            "consolidationsRolledBack",
                            changes.size(),
                            "legacyFrozenSnapshotPreserved",
                            true,
                            "legacyAfterDrainCreated",
                            true);
            var path =
                    java.nio.file.Path.of(
                            "../../.agent/check-results/P14-I8-I9-close-20261101/local-rollout.json");
            java.nio.file.Files.createDirectories(path.getParent());
            java.nio.file.Files.writeString(
                    path,
                    context.getBean("jsonMapper", JsonMapper.class).writeValueAsString(evidence));
        } finally {
            stop();
            start(true);
        }
    }

    @Test
    @SuppressWarnings("unchecked")
    void outputRegistrationShadowIsAtomicIdempotentAndCannotChangeExecutionReadiness() {
        prepare(target(JobType.SYNC_STOCK_PRICE), "registration-shadow");
        var row =
                jdbc.queryForMap(
                        "SELECT a.id,a.execution_id,a.work_id,e.meta_json::text AS metadata "
                                + "FROM atomic_work_attempts a JOIN job_execution_histories e ON e.id=a.execution_id "
                                + "WHERE e.meta_json->'workExpansion'->>'jobType'='SYNC_STOCK_PRICE' LIMIT 1");
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        Map<String, Object> metadata = mapper.readValue(row.get("metadata").toString(), Map.class);
        Map<String, Object> expansion = (Map<String, Object>) metadata.get("workExpansion");
        var item = new java.util.LinkedHashMap<String, Object>();
        item.put("registrationId", UUID.randomUUID().toString());
        item.put("executionId", row.get("execution_id").toString());
        item.put("atomicAttemptId", row.get("id").toString());
        item.put("atomicWorkId", row.get("work_id"));
        for (String field : List.of("jobType", "workType", "workKey", "businessDate", "parameters"))
            item.put(field, expansion.get(field));
        item.put("requiredOutputs", List.of());
        item.put("outputs", List.of());
        item.put("validEmptyReason", "NO_PROVIDER_OUTPUT");
        var event = new java.util.LinkedHashMap<String, Object>();
        event.put("schemaVersion", 1);
        event.put("eventId", UUID.randomUUID().toString());
        event.put("registrations", List.of(item));
        var store =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class);
        String before =
                jdbc.queryForObject(
                        "SELECT status FROM job_execution_histories WHERE id=?",
                        String.class,
                        row.get("execution_id"));
        int originalEvents = count("output_registration_events");
        int originalMembers = count("output_registrations");
        String payload = mapper.writeValueAsString(event);
        store.accept(payload);
        store.accept(payload);
        assertThat(count("output_registration_events")).isEqualTo(originalEvents + 1);
        assertThat(count("output_registrations")).isEqualTo(originalMembers + 1);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT status FROM job_execution_histories WHERE id=?",
                                String.class,
                                row.get("execution_id")))
                .isEqualTo(before);

        item.put("validEmptyReason", "CHANGED_IMMUTABLE_ITEM");
        assertThatThrownBy(() -> store.accept(mapper.writeValueAsString(event)))
                .isInstanceOf(IllegalArgumentException.class);
        event.put("eventId", UUID.randomUUID().toString());
        assertThatThrownBy(() -> store.accept(mapper.writeValueAsString(event)))
                .isInstanceOf(IllegalArgumentException.class);
        assertThat(count("output_registration_events")).isEqualTo(originalEvents + 1);

        item.put("validEmptyReason", "NO_PROVIDER_OUTPUT");
        var unknown = new java.util.LinkedHashMap<>(item);
        unknown.put("registrationId", UUID.randomUUID().toString());
        unknown.put("executionId", UUID.randomUUID().toString());
        unknown.put("atomicAttemptId", UUID.randomUUID().toString());
        event.put("registrations", List.of(item, unknown));
        assertThatThrownBy(() -> store.accept(mapper.writeValueAsString(event)))
                .isInstanceOf(IllegalArgumentException.class);
        assertThat(count("output_registration_events")).isEqualTo(originalEvents + 1);
        assertThat(count("output_registrations")).isEqualTo(originalMembers + 1);
        assertThatThrownBy(
                        () ->
                                jdbc.update(
                                        "DELETE FROM output_registrations WHERE execution_id=?",
                                        row.get("execution_id")))
                .isInstanceOf(org.springframework.dao.DataAccessException.class);
    }

    private record CompletionFixture(
            UUID execution,
            UUID attempt,
            UUID parent,
            UUID job,
            String event,
            com.omni.platform.modules.scheduler.messaging.JobStatusMessage status) {}

    @SuppressWarnings("unchecked")
    private CompletionFixture completionFixture(String key, boolean empty) {
        return completionFixture(key, empty, target(JobType.SYNC_STOCK_PRICE));
    }

    @SuppressWarnings("unchecked")
    private CompletionFixture completionFixture(
            String key, boolean empty, JobDefinition requested) {
        return completionFixture(key, empty, requested, "AAA", LocalDate.of(2035, 1, 2));
    }

    @SuppressWarnings("unchecked")
    private CompletionFixture completionFixture(String key, boolean empty, JobDefinition requested,
            String symbol, LocalDate day) {
        if (symbol.equals("AAA")) prepare(requested, key);
        else preparation.prepareManual(requested, claim(requested), NOW, "operator", key, "MS fixture",
                Map.of("dateFrom", day.toString(), "dateTo", day.toString(),
                        "scope", Map.of("type", "SYMBOL", "key", "HOSE-" + symbol)), Map.of());
        return readCompletionFixture(key, empty, symbol, day, true);
    }

    @SuppressWarnings("unchecked")
    private CompletionFixture readCompletionFixture(String key, boolean empty, String symbol,
            LocalDate day, boolean enroll) {
        var row =
                jdbc.queryForMap(
                        "SELECT a.id,a.execution_id,a.work_id,e.parent_log_id,e.job_id,e.meta_json::text AS metadata "
                                + "FROM atomic_work_attempts a JOIN job_execution_histories e ON e.id=a.execution_id "
                                + "WHERE e.meta_json->'workExpansion'->>'jobType'='SYNC_STOCK_PRICE' "
                                + "AND EXISTS(SELECT 1 FROM atomic_work_request_members m JOIN atomic_work_requests r ON r.id=m.request_id "
                                + "WHERE m.attempt_id=a.id AND r.idempotency_key=?) LIMIT 1",
                        key);
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        Map<String, Object> metadata = mapper.readValue(row.get("metadata").toString(), Map.class);
        Map<String, Object> expansion = (Map<String, Object>) metadata.get("workExpansion");
        var logical =
                new com.omni.platform.modules.scheduler.metadata.OutputRegistrationEvent
                        .LogicalOutput("eod", Map.of("exchange", "hose", "code", symbol.toLowerCase(java.util.Locale.ROOT)));
        UUID execution = (UUID) row.get("execution_id");
        UUID attempt = (UUID) row.get("id");
        if (enroll) {
            context.getBean(com.omni.platform.modules.scheduler.metadata.OutputCompletionGate.class)
                    .enroll(execution, attempt, List.of(logical), List.of("TEST_VALID_EMPTY"));
        }
        var item = new java.util.LinkedHashMap<String, Object>();
        item.put("registrationId", UUID.randomUUID().toString());
        item.put("executionId", execution.toString());
        item.put("atomicAttemptId", attempt.toString());
        item.put("atomicWorkId", row.get("work_id"));
        for (String field : List.of("jobType", "workType", "workKey", "businessDate", "parameters"))
            item.put(field, expansion.get(field));
        item.put("requiredOutputs", empty ? List.of() : List.of(logical));
        item.put("validEmptyReason", empty ? "TEST_VALID_EMPTY" : null);
        item.put(
                "outputs",
                empty
                        ? List.of()
                        : List.of(
                                new java.util.LinkedHashMap<>(
                                        Map.of(
                                                "dataset",
                                                "eod",
                                                "partition",
                                                logical.partition(),
                                                "dataVersion",
                                                "sha256:" + "a".repeat(64),
                                                "coverageDates",
                                                List.of(day.toString()),
                                                "rowCount",
                                                1,
                                                "totalBytes",
                                                128,
                                                "schemaVersion",
                                                1,
                                                "schemaHash",
                                                "sha256:" + "b".repeat(64),
                                                "columns",
                                                List.of(
                                                        Map.of(
                                                                "name",
                                                                "date",
                                                                "type",
                                                                "DATE",
                                                                "nullable",
                                                                false)),
                                                "inputs",
                                                List.of()))));
        if (!empty)
            ((Map<String, Object>) ((List<?>) item.get("outputs")).getFirst())
                    .put(
                            "workScope",
                            Map.of(
                                    "atomicWorkId",
                                    row.get("work_id"),
                                    "rowKeys",
                                    List.of(Map.of("date", day.toString()))));
        String event =
                mapper.writeValueAsString(
                        Map.of(
                                "schemaVersion",
                                1,
                                "eventId",
                                UUID.randomUUID().toString(),
                                "registrations",
                                List.of(item)));
        var status =
                new com.omni.platform.modules.scheduler.messaging.JobStatusMessage(
                        row.get("job_id").toString(),
                        execution.toString(),
                        row.get("parent_log_id").toString(),
                        com.omni.platform.shared.executions.WorkType.SYMBOL,
                        expansion.get("workKey").toString(),
                        "SUCCESS",
                        Map.of(),
                        null,
                        NOW,
                        NOW.plusSeconds(1),
                        1000,
                        null,
                        1);
        return new CompletionFixture(
                execution,
                attempt,
                (UUID) row.get("parent_log_id"),
                (UUID) row.get("job_id"),
                event,
                status);
    }

    private String unifiedCompletion(CompletionFixture fixture, boolean success) {
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        var registration =
                mapper.readValue(
                        fixture.event(),
                        com.omni.platform.modules.scheduler.metadata.OutputRegistrationEvent.class);
        var first = registration.registrations().getFirst();
        var declaration =
                Map.of(
                        "protocol",
                        "WORKER_COMPLETION_V1",
                        "eventId",
                        registration.eventId().toString(),
                        "atomicAttemptId",
                        fixture.attempt().toString(),
                        "registrationId",
                        first.registrationId().toString());
        jdbc.update(
                "UPDATE job_execution_histories SET meta_json=jsonb_set(meta_json,'{outputCompletion}',?::jsonb) WHERE id=?",
                mapper.writeValueAsString(declaration),
                fixture.execution());
        var original = fixture.status();
        var status =
                success
                        ? original
                        : new com.omni.platform.modules.scheduler.messaging.JobStatusMessage(
                                original.jobDefinitionId(),
                                original.executionId(),
                                original.parentExecutionId(),
                                original.workType(),
                                original.workKey(),
                                "ERROR",
                                original.metaJson(),
                                original.newOffset(),
                                original.startedAt(),
                                original.finishedAt(),
                                original.durationMs(),
                                "provider unavailable",
                                0);
        return mapper.writeValueAsString(
                new com.omni.platform.modules.scheduler.metadata.WorkerCompletionEvent(
                        "WORKER_COMPLETION_V1",
                        1,
                        registration.eventId(),
                        fixture.attempt(),
                        status,
                        success ? registration : null));
    }

    @ParameterizedTest
    @ValueSource(booleans = {true, false})
    void oneCompletionCommitsTerminalResultAndOutputEvidenceTogether(boolean success) {
        var fixture = completionFixture("one-terminal-completion", false);
        var payload = unifiedCompletion(fixture, success);
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        var wire = mapper.readTree(payload);
        ((tools.jackson.databind.node.ObjectNode) wire.get("status").get("metaJson"))
                .set("outputCompletion", mapper.readTree("{\"protocol\":\"SPOOFED\"}"));
        payload = wire.toString();
        var store =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.WorkerCompletionStore.class);
        store.accept(payload);
        store.accept(payload);
        assertThat(completionState(fixture.execution())).isEqualTo(success ? "SUCCESS" : "FAILED");
        assertThat(count("output_registrations")).isEqualTo(success ? 1 : 0);
        assertThat(count("output_registration_events")).isEqualTo(success ? 1 : 0);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT meta_json->'outputCompletion'->>'protocol' FROM job_execution_histories WHERE id=?",
                                String.class,
                                fixture.execution()))
                .isEqualTo("WORKER_COMPLETION_V1");
    }

    @Test
    void completionFailureAfterRegistrationRollsBackEvidenceAndStatusThenReplaySucceeds() {
        var fixture = completionFixture("atomic-terminal-completion", false);
        var payload = unifiedCompletion(fixture, true);
        var store =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.WorkerCompletionStore.class);
        jdbc.execute(
                "CREATE FUNCTION reject_test_completion() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN "
                        + "IF NEW.status='SUCCESS' THEN RAISE EXCEPTION 'completion-test-rollback'; END IF; RETURN NEW; END $$");
        jdbc.execute(
                "CREATE TRIGGER reject_test_completion BEFORE UPDATE ON job_execution_histories "
                        + "FOR EACH ROW EXECUTE FUNCTION reject_test_completion()");
        try {
            assertThatThrownBy(() -> store.accept(payload))
                    .hasMessageContaining("completion-test-rollback");
            assertThat(count("output_registrations")).isZero();
            assertThat(count("output_registration_events")).isZero();
            assertThat(count("output_completion_statuses")).isZero();
            assertThat(completionState(fixture.execution())).isIn("PENDING", "RUNNING");
        } finally {
            jdbc.execute("DROP TRIGGER reject_test_completion ON job_execution_histories");
            jdbc.execute("DROP FUNCTION reject_test_completion()");
        }
        store.accept(payload);
        assertThat(completionState(fixture.execution())).isEqualTo("SUCCESS");
    }

    @Test
    void lateVersionedCompletionIsAuditedWithoutReopeningFailureOrBlockingReplay() {
        versionedStorage(true);
        try {
            var fixture = completionFixture("late-unified-conflict", false);
            var mapper = context.getBean("jsonMapper", JsonMapper.class);
            var failed = unifiedCompletion(fixture, false);
            var store =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.WorkerCompletionStore
                                    .class);
            store.accept(failed);
            jdbc.update(
                    "INSERT INTO output_attempt_timeouts(execution_id,published_at,timed_out_at) VALUES (?,?,?)",
                    fixture.execution(),
                    java.sql.Timestamp.from(NOW.minusSeconds(1800)),
                    java.sql.Timestamp.from(NOW));
            var first = mapper.readTree(unifiedCompletion(fixture, true));
            var output =
                    (tools.jackson.databind.node.ObjectNode)
                            first.get("registration")
                                    .get("registrations")
                                    .get(0)
                                    .get("outputs")
                                    .get(0);
            output.put("storageVersionId", "replacement-777");
            store.accept(first.toString());
            output.put("storageVersionId", "late-444");
            output.put("dataVersion", "sha256:" + "c".repeat(64));
            store.accept(first.toString());
            store.accept(first.toString());
            assertThat(completionState(fixture.execution())).isEqualTo("FAILED");
            assertThat(count("output_registrations")).isZero();
            assertThat(count("output_completion_rejections")).isEqualTo(2);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT count(*) FROM output_completion_rejections WHERE terminal_status='FAILED' AND reason='TERMINAL_FAILED_LATE'",
                                    Integer.class))
                    .isEqualTo(2);
            assertThat(count("output_storage_heads")).isZero();
            assertThat(count("output_work_ready")).isZero();
            assertThatThrownBy(
                            () ->
                                    jdbc.update(
                                            "DELETE FROM output_completion_rejections WHERE execution_id=?",
                                            fixture.execution()))
                    .isInstanceOf(org.springframework.dao.DataAccessException.class);
            assertThatThrownBy(
                            () ->
                                    jdbc.update(
                                            "UPDATE output_completion_rejections SET reason='TERMINAL_SUCCESS_CONFLICT' WHERE execution_id=?",
                                            fixture.execution()))
                    .isInstanceOf(org.springframework.dao.DataAccessException.class);
        } finally {
            versionedStorage(false);
        }
    }

    @ParameterizedTest
    @ValueSource(booleans = {false, true})
    void acbReadyReceiptsAdmitExactlyOneVersionedMarketStructureOutbox(boolean backfill) {
        UUID instrument = UUID.randomUUID(), listing = UUID.randomUUID(), evidence = UUID.randomUUID();
        versionedStorage(true);
        org.springframework.test.util.ReflectionTestUtils.setField(graph, "registrationConsumerEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(graph, "readyPromotionEnabled", true);
        try {
            jdbc.update("INSERT INTO symbols(code,exchange,is_active,meta_json) VALUES ('ACB','HOSE',true,jsonb_build_object('sectorLv2Code',?::text))",
                    JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst());
            var store = context.getBean(WorkerCompletionStore.class);
            var eodDefinition = target(JobType.SYNC_STOCK_PRICE);
            var ready = new ArrayList<CompletionFixture>();
            if (backfill) {
                var historical = completionFixture("ms-acb-original-23", false, eodDefinition,
                        "ACB", LocalDate.of(2026, 12, 23));
                var mapper = context.getBean("jsonMapper", JsonMapper.class);
                var original = mapper.readTree(unifiedCompletion(historical, true));
                ((tools.jackson.databind.node.ObjectNode) original.at("/registration/registrations/0/outputs/0"))
                        .put("storageVersionId", "isolated-eod-23-original");
                store.accept(original.toString());
                promoteStorage(historical);
            }
            for (int date : List.of(24, 25)) {
                var json = context.getBean("jsonMapper", JsonMapper.class);
                String key = "ms-acb-eod-" + date;
                LocalDate day = LocalDate.of(2026, 12, date);
                CompletionFixture fixture;
                if (backfill && date == 25) {
                    jdbc.update("UPDATE job_definitions SET schedule_enabled=false");
                    org.springframework.test.util.ReflectionTestUtils.setField(graph, "backfillEnabled", true);
                    try {
                        var parameters = Map.of("dateFrom", day.toString(), "dateTo", day.toString(),
                                "sectorCodes", List.of(JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst()),
                                "sectorLevel", 2, "scope", Map.of("type", "SYMBOL", "key", "HOSE-ACB"),
                                "dataPolicy", "REFRESH");
                        var request = new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                                com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.BACKFILL,
                                "operator", key, "ACB backfill verification", null, json.writeValueAsString(parameters));
                        graph.prepareBackfill(request, target(JobType.SYNC_INDICATORS).getId(),
                                NOW, Map.of("dataPolicy", "REFRESH"));
                        fixture = readCompletionFixture(key, false, "ACB", day, false);
                    } finally {
                        org.springframework.test.util.ReflectionTestUtils.setField(graph, "backfillEnabled", false);
                        jdbc.update("UPDATE job_definitions SET schedule_enabled=true");
                    }
                } else {
                    fixture = completionFixture(key, false, eodDefinition, "ACB", day);
                }
                var wire = json.readTree(unifiedCompletion(fixture, true));
                ((tools.jackson.databind.node.ObjectNode) wire.at("/registration/registrations/0/outputs/0"))
                        .put("storageVersionId", "isolated-eod-" + date);
                store.accept(wire.toString());
                if (!backfill || date == 25) promoteStorage(fixture);
                ready.add(fixture);
            }
            var pilot = new JobDefinition();
            pilot.setSource(JobDefinition.DataSource.ANALYZER);
            pilot.setJobType(JobType.PRECOMPUTE_MARKET_STRUCTURE);
            pilot.setTitle("ACB pilot isolated");
            pilot.setCronExpr(backfill ? "0 0 0 2 1 *" : "0 0 0 1 1 *");
            pilot.setScheduleEnabled(false);
            var id = definitions.saveAndFlush(pilot).getId();
            jdbc.update("INSERT INTO listing_security(security_id,isin) VALUES (?,'VN000000ACB0')", instrument);
            jdbc.update("INSERT INTO security_listing(listing_id,security_id,exchange,code) VALUES (?,?,'HOSE','ACB')", listing, instrument);
            jdbc.update("""
                    INSERT INTO listing_import_event(event_id,security_id,event_digest,revision,recorded_at,evidence_kind,source_url,retrieved_at,source_digest,raw_payload)
                    VALUES (?,?,?,1,'2026-08-01T00:00:00Z','EXCHANGE_NOTICE','https://fixture.invalid','2026-08-01T00:00:00Z',?,'{}')
                    """, evidence, instrument, "a".repeat(64), "b".repeat(64));
            jdbc.update("""
                    INSERT INTO listing_day_fact(fact_id,security_id,listing_id,kind,starts_on,ends_before,evidence_event_id,introduced_revision)
                    VALUES (?,?,?,'LISTED','2026-08-01','2027-01-01',?,1)
                    """, UUID.randomUUID(), instrument, listing, evidence);
            var intake = new com.omni.platform.modules.scheduler.work.MarketStructureEodIntake(jdbc,
                    context.getBean(com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness.class),
                    graph, id.toString(), """
                            {"calendarKnownAt":"2026-08-01T00:00:00Z","vndPerPriceUnit":1000,"adjustmentBasis":"fixture-adjusted-v1"}
                            """, context.getBean("jsonMapper", JsonMapper.class));
            Instant wallClock = Instant.now().plusSeconds(30).truncatedTo(java.time.temporal.ChronoUnit.MILLIS);
            Instant lateFixtureDate = Instant.parse("2026-12-27T10:00:00Z");
            Instant tick = backfill
                    ? (wallClock.isAfter(lateFixtureDate) ? wallClock : lateFixtureDate)
                    : Instant.parse("2026-12-25T10:00:00Z");
            Instant received = backfill ? tick.minusSeconds(5) : Instant.parse("2026-12-25T09:01:00Z");
            jdbc.update("INSERT INTO eod_ready_observations(atomic_attempt_id,observed_at) VALUES (?,?)",
                    ready.getLast().attempt(), java.sql.Timestamp.from(received));
            intake.admitOne(tick);
            assertThat(jdbc.queryForObject("SELECT count(*) FROM atomic_work_requests WHERE target_definition_id=?", Integer.class, id)).isZero();
            assertThat(jdbc.queryForObject("SELECT count(*) FROM market_structure_eod_admissions", Integer.class)).isZero();
            if (backfill) {
                promoteStorage(ready.getFirst());
            } else {
                jdbc.update("INSERT INTO eod_ready_observations(atomic_attempt_id,observed_at) VALUES (?,'2026-12-24T09:01:00Z')", ready.getFirst().attempt());
            }
            intake.admitOne(tick);
            intake.admitOne(tick);
            assertThat(jdbc.queryForList("SELECT atomic_attempt_id FROM market_structure_eod_admissions", UUID.class))
                    .containsExactly(ready.getLast().attempt());
            assertThat(jdbc.queryForObject("SELECT observed_at FROM eod_ready_observations WHERE atomic_attempt_id=?",
                    java.time.OffsetDateTime.class, ready.getLast().attempt()).toInstant())
                    .isEqualTo(received.truncatedTo(java.time.temporal.ChronoUnit.MICROS));
            assertThat(jdbc.queryForObject("SELECT count(*) FROM atomic_work_requests WHERE target_definition_id=?", Integer.class, id)).isEqualTo(1);
            assertThat(jdbc.queryForObject("""
                    SELECT o.payload FROM scheduler_outbox_messages o JOIN job_execution_histories e ON e.id=o.execution_id
                    WHERE e.job_id=? AND o.topic='topic-precompute-market-structure'
                    """, String.class, id)).contains("marketStructureCutoffs", listing.toString(), "isolated-eod-24", "isolated-eod-25");
            var dispatcher = context.getBean(com.omni.platform.modules.scheduler.planning.JobRunDispatchStore.class);
            var candidates = dispatcher.findMarketStructureCandidates(tick, 3);
            assertThat(candidates).hasSize(1);
            var chosen = candidates.getFirst();
            var candidate = chosen.candidate();
            var dependencies = context.getBean(com.omni.platform.modules.scheduler.dependencies.DependencyRegistry.class);
            var decision = dependencies.evaluate(new com.omni.platform.modules.scheduler.dependencies.DependencyRequest(
                    candidate.messageId(), candidate.executionId(), candidate.parentExecutionId(), candidate.jobDefinition(),
                    candidate.workType(), candidate.workKey(), candidate.runKey(), candidate.executionMetadata(), tick));
            assertThat(decision.approvedInputVersions()).hasSize(2);
            var published = dispatcher.claimMarketStructure(chosen.selection(), candidate.messageId(), tick,
                    "test-ms", Duration.ofMinutes(2), decision.approvedInputVersions());
            assertThat(published).isNotNull();
            assertThat(published.payload()).contains("approvedInputs", "marketStructureCutoffs");
            var json = context.getBean("jsonMapper", JsonMapper.class);
            var command = json.readTree(published.payload());
            assertThat(command.at("/metadata/marketStructureCutoffs/current/availabilityMode").asText())
                    .isEqualTo(backfill ? "RECONSTRUCTED" : "AS_OBSERVED");
            assertThat(command.at("/metadata/marketStructureCutoffs/current/observedAt").asText())
                    .isEqualTo(received.truncatedTo(java.time.temporal.ChronoUnit.MICROS).toString());
            var contract = command.at("/metadata/outputCompletion");
            String work = command.required("atomicWorkId").asText();
            String msDay = command.required("businessDate").asText();
            assertThat(msDay).isEqualTo("2026-12-25");
            var partition = Map.of("exchange", "hose", "code", "acb");
            var ms = new java.util.LinkedHashMap<String, Object>();
            ms.putAll(Map.of("dataset", "market-structure", "partition", partition,
                    "dataVersion", "sha256:" + "d".repeat(64), "schemaVersion", 1,
                    "schemaHash", "sha256:" + "b".repeat(64), "coverageDates", List.of(msDay),
                    "rowCount", 1, "totalBytes", 128, "storageVersionId", "fixture-ms-object"));
            ms.put("columns", List.of(Map.of("name", "date", "type", "DATE", "nullable", false),
                    Map.of("name", "listing_id", "type", "STRING", "nullable", false)));
            ms.put("inputs", List.of(Map.of("dataset", "eod", "partition", partition, "dataVersion", "sha256:" + "a".repeat(64))));
            ms.put("workScope", Map.of("atomicWorkId", work, "rowKeys", List.of(Map.of("date", msDay, "listing_id", listing.toString()))));
            var registration = new java.util.LinkedHashMap<String, Object>();
            for (String field : List.of("executionId", "jobType", "workType", "workKey", "businessDate", "parameters", "atomicWorkId"))
                registration.put(field, command.required(field));
            for (String field : List.of("registrationId", "atomicAttemptId", "requiredOutputs"))
                registration.put(field, contract.required(field));
            registration.put("outputs", List.of(ms));
            var status = new com.omni.platform.modules.scheduler.messaging.JobStatusMessage(
                    id.toString(), candidate.executionId().toString(), candidate.parentExecutionId().toString(),
                    com.omni.platform.shared.executions.WorkType.SYMBOL, "HOSE-ACB", "SUCCESS", Map.of(),
                    null, tick, tick.plusSeconds(1), 1000, null, 1);
            var completion = json.writeValueAsString(Map.of("kind", "WORKER_COMPLETION_V1", "schemaVersion", 1,
                    "eventId", contract.required("eventId"), "atomicAttemptId", contract.required("atomicAttemptId"),
                    "status", status, "registration", Map.of("schemaVersion", 1, "eventId", contract.required("eventId"),
                            "registrations", List.of(registration))));
            store.accept(completion);
            promoteStorage(candidate.executionId());
            assertThat(jdbc.queryForObject("SELECT count(*) FROM output_work_ready_catalog WHERE dataset='market-structure' AND atomic_work_id=?", Integer.class, work))
                    .isEqualTo(1);
            if (backfill) {
                var origin = jdbc.queryForObject("""
                        SELECT id FROM atomic_work_requests WHERE idempotency_key='ms-acb-eod-25'
                        """, UUID.class);
                assertThat(json.valueToTree(graph.inspect(origin)).at("/marketStructure/0/state").asText())
                        .isEqualTo("READY");
                var correction = completionFixture("ms-acb-corrected-23", false, eodDefinition,
                        "ACB", LocalDate.of(2026, 12, 23));
                var corrected = json.readTree(unifiedCompletion(correction, true));
                ((tools.jackson.databind.node.ObjectNode) corrected.at("/registration/registrations/0/outputs/0"))
                        .put("storageVersionId", "isolated-eod-23-corrected")
                        .put("dataVersion", "sha256:" + "e".repeat(64));
                store.accept(corrected.toString());
                promoteStorage(correction);
                Instant replayTick = tick.plusSeconds(20);
                jdbc.update("INSERT INTO eod_ready_observations(atomic_attempt_id,observed_at) VALUES (?,?)",
                        correction.attempt(), java.sql.Timestamp.from(tick.plusSeconds(2)));
                intake.admitOne(replayTick);
                intake.admitOne(replayTick);
                assertThat(jdbc.queryForObject("""
                        SELECT count(*) FROM market_structure_eod_replays
                        WHERE correction_attempt_id=? AND admitted_at IS NOT NULL
                        """, Integer.class, correction.attempt())).isEqualTo(1);
                assertThat(jdbc.queryForObject("""
                        SELECT count(*) FROM atomic_work_requests WHERE target_definition_id=?
                        """, Integer.class, id)).isEqualTo(2);
                var replayed = dispatcher.findMarketStructureCandidates(replayTick, 3).getFirst().candidate();
                var replayDecision = dependencies.evaluate(new com.omni.platform.modules.scheduler.dependencies.DependencyRequest(
                        replayed.messageId(), replayed.executionId(), replayed.parentExecutionId(), replayed.jobDefinition(),
                        replayed.workType(), replayed.workKey(), replayed.runKey(), replayed.executionMetadata(), replayTick));
                assertThat(replayDecision.approvedInputVersions()).hasSize(3);
                assertThat(replayed.executionMetadata()).containsKey("marketStructureCutoffs");
                var progress = json.valueToTree(graph.inspect(origin));
                assertThat(progress.at("/marketStructure/0/businessDate").asText()).isEqualTo("2026-12-25");
                assertThat(progress.at("/marketStructure/0/state").asText()).isEqualTo("WAITING");
                assertThat(jdbc.queryForObject("""
                        SELECT count(*) FROM output_work_ready_catalog
                        WHERE dataset='market-structure' AND atomic_work_id=?
                        """, Integer.class, work)).isEqualTo(1);
            }
        } finally {
            jdbc.update("DELETE FROM listing_day_fact WHERE listing_id=?", listing);
            jdbc.update("DELETE FROM listing_import_event WHERE event_id=?", evidence);
            jdbc.update("DELETE FROM security_listing WHERE listing_id=?", listing);
            jdbc.update("DELETE FROM listing_security WHERE security_id=?", instrument);
            versionedStorage(false);
            org.springframework.test.util.ReflectionTestUtils.setField(graph, "registrationConsumerEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(graph, "readyPromotionEnabled", false);
        }
    }

    @Test
    void versionedEodReadyReachesListenerOnlyAfterCommitAndOnlyOnceOnReplay() {
        var readyEvents = new ArrayList<VersionedEodReady>();
        class ReadyListener extends TransactionalApplicationListenerAdapter<ApplicationEvent>
                implements GenericApplicationListener {
            ReadyListener() {
                super(event -> readyEvents.add((VersionedEodReady) ((PayloadApplicationEvent<?>) event).getPayload()));
            }

            @Override
            public boolean supportsEventType(ResolvableType eventType) {
                return eventType.as(PayloadApplicationEvent.class).getGeneric().resolve()
                        == VersionedEodReady.class;
            }
        }
        var listener = new ReadyListener();
        listener.setListenerId("test.versioned-eod-ready-after-commit");
        context.addApplicationListener(listener);
        versionedStorage(true);
        try {
            var fixture = completionFixture("eod-ready-after-commit", false);
            var mapper = context.getBean("jsonMapper", JsonMapper.class);
            var wire = mapper.readTree(unifiedCompletion(fixture, true));
            var registration = wire.required("registration").required("registrations").get(0);
            ((tools.jackson.databind.node.ObjectNode) registration.required("outputs").get(0))
                    .put("storageVersionId", "eod-ready-version");
            String payload = wire.toString();
            var store = context.getBean(WorkerCompletionStore.class);
            var tx = new TransactionTemplate(context.getBean(PlatformTransactionManager.class));

            tx.executeWithoutResult(
                    status -> {
                        store.accept(payload);
                        promoteStorage(fixture);
                        assertThat(count("output_work_ready")).isEqualTo(1);
                        assertThat(readyEvents).isEmpty();
                        status.setRollbackOnly();
                    });
            assertThat(count("output_work_ready")).isZero();
            assertThat(readyEvents).isEmpty();

            store.accept(payload);
            promoteStorage(fixture);
            store.accept(payload);
            promoteStorage(fixture);
            assertThat(count("output_work_ready")).isEqualTo(1);
            assertThat(readyEvents)
                    .containsExactly(
                            new VersionedEodReady(
                                    registration.required("atomicWorkId").asText(),
                                    fixture.attempt(),
                                    LocalDate.of(2035, 1, 2),
                                    "hose",
                                    "aaa",
                                    "sha256:" + "a".repeat(64)));
        } finally {
            versionedStorage(false);
            context.getBean("applicationEventMulticaster", ApplicationEventMulticaster.class)
                    .removeApplicationListener(listener);
        }
    }

    @Test
    void successfulVersionedReplayKeepsFirstEvidenceAndAuditsOnlyLogicalConflict() {
        versionedStorage(true);
        try {
            var fixture = completionFixture("terminal-success-replay", false);
            var mapper = context.getBean("jsonMapper", JsonMapper.class);
            var wire = mapper.readTree(unifiedCompletion(fixture, true));
            var output =
                    (tools.jackson.databind.node.ObjectNode)
                            wire.get("registration")
                                    .get("registrations")
                                    .get(0)
                                    .get("outputs")
                                    .get(0);
            output.put("storageVersionId", "first-version");
            var store =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.WorkerCompletionStore
                                    .class);
            store.accept(wire.toString());
            store.accept(wire.toString());
            output.put("storageVersionId", "identical-reuploaded-version");
            store.accept(wire.toString());
            assertThat(count("output_completion_rejections")).isZero();
            output.put("dataVersion", "sha256:" + "c".repeat(64));
            String conflict = wire.toString();
            store.accept(conflict);
            store.accept(conflict);
            assertThat(count("output_completion_rejections")).isEqualTo(1);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT reason FROM output_completion_rejections",
                                    String.class))
                    .isEqualTo("TERMINAL_SUCCESS_CONFLICT");
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT payload FROM output_completion_rejections",
                                    String.class))
                    .isEqualTo(conflict);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT payload->>'storageVersionId' FROM output_registration_outputs",
                                    String.class))
                    .isEqualTo("first-version");
            assertThat(completionState(fixture.execution())).isEqualTo("SUCCESS");
            assertThat(count("output_registrations")).isEqualTo(1);
        } finally {
            versionedStorage(false);
        }
    }

    @Test
    void auditFailureRollsBackAndMustBeRetriedBeforeCompletionCanBeAcknowledged() {
        versionedStorage(true);
        try {
            var fixture = completionFixture("terminal-audit-rollback", false);
            var store =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.WorkerCompletionStore
                                    .class);
            String lateError = unifiedCompletion(fixture, false);
            store.accept(lateError);
            jdbc.execute(
                    "CREATE FUNCTION reject_completion_audit_test() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'audit-write-failure'; END $$");
            jdbc.execute(
                    "CREATE TRIGGER reject_completion_audit_test BEFORE INSERT ON output_completion_rejections FOR EACH ROW EXECUTE FUNCTION reject_completion_audit_test()");
            try {
                assertThatThrownBy(() -> store.accept(lateError))
                        .hasMessageContaining("audit-write-failure");
                assertThat(count("output_completion_rejections")).isZero();
                assertThat(completionState(fixture.execution())).isEqualTo("FAILED");
            } finally {
                jdbc.execute(
                        "DROP TRIGGER reject_completion_audit_test ON output_completion_rejections");
                jdbc.execute("DROP FUNCTION reject_completion_audit_test()");
            }
            store.accept(lateError);
            assertThat(count("output_completion_rejections")).isEqualTo(1);
        } finally {
            versionedStorage(false);
        }
    }

    @ParameterizedTest
    @ValueSource(
            strings = {"registrationId", "requiredOutputs", "missingVersion", "inputs", "scope"})
    void terminalCompletionMustValidateDeclarationsBeforeItCanBeAudited(String invalid) {
        versionedStorage(true);
        try {
            var fixture = completionFixture("invalid-late-" + invalid, false);
            var mapper = context.getBean("jsonMapper", JsonMapper.class);
            var store =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.WorkerCompletionStore
                                    .class);
            store.accept(unifiedCompletion(fixture, false));
            var wire = mapper.readTree(unifiedCompletion(fixture, true));
            var registration =
                    (tools.jackson.databind.node.ObjectNode)
                            wire.get("registration").get("registrations").get(0);
            var output =
                    (tools.jackson.databind.node.ObjectNode) registration.get("outputs").get(0);
            output.put("storageVersionId", "late-version");
            switch (invalid) {
                case "registrationId" ->
                        registration.put("registrationId", UUID.randomUUID().toString());
                case "requiredOutputs" -> {
                    ((tools.jackson.databind.node.ObjectNode)
                                    registration.get("requiredOutputs").get(0))
                            .put("dataset", "indicators");
                    output.put("dataset", "indicators");
                }
                case "missingVersion" -> output.remove("storageVersionId");
                case "scope" -> output.remove("workScope");
                default ->
                        output.set(
                                "inputs",
                                mapper.readTree(
                                        "[{\"dataset\":\"eod\",\"partition\":{\"exchange\":\"hose\",\"code\":\"foreign\"},\"dataVersion\":\"sha256:"
                                                + "b".repeat(64)
                                                + "\"}]"));
            }
            assertThatThrownBy(() -> store.accept(wire.toString()))
                    .isInstanceOf(RuntimeException.class);
            assertThat(count("output_completion_rejections")).isZero();
            assertThat(count("output_registrations")).isZero();
            assertThat(completionState(fixture.execution())).isEqualTo("FAILED");
        } finally {
            versionedStorage(false);
        }
    }

    @Test
    void canonicalTerminalConflictRetainsStrictHandling() {
        var fixture = completionFixture("canonical-terminal-conflict", false);
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        var wire = mapper.readTree(unifiedCompletion(fixture, true));
        var store =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.WorkerCompletionStore.class);
        store.accept(wire.toString());
        ((tools.jackson.databind.node.ObjectNode)
                        wire.get("registration").get("registrations").get(0).get("outputs").get(0))
                .put("dataVersion", "sha256:" + "c".repeat(64));
        assertThatThrownBy(() -> store.accept(wire.toString())).hasMessageContaining("immutable");
        assertThat(count("output_completion_rejections")).isZero();
        assertThat(completionState(fixture.execution())).isEqualTo("SUCCESS");
    }

    @Test
    void concurrentVersionedCompletionsAcceptOnlyOneAndAuditTheOther() throws Exception {
        versionedStorage(true);
        var pool = java.util.concurrent.Executors.newFixedThreadPool(2);
        try {
            var fixture = completionFixture("racing-terminal-completions", false);
            var mapper = context.getBean("jsonMapper", JsonMapper.class);
            var wire = mapper.readTree(unifiedCompletion(fixture, true));
            var output =
                    (tools.jackson.databind.node.ObjectNode)
                            wire.get("registration")
                                    .get("registrations")
                                    .get(0)
                                    .get("outputs")
                                    .get(0);
            output.put("storageVersionId", "candidate-one");
            String one = wire.toString();
            output.put("storageVersionId", "candidate-two");
            output.put("dataVersion", "sha256:" + "c".repeat(64));
            String two = wire.toString();
            var store =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.WorkerCompletionStore
                                    .class);
            var ready = new java.util.concurrent.CountDownLatch(2);
            var go = new java.util.concurrent.CountDownLatch(1);
            var futures = new java.util.ArrayList<java.util.concurrent.Future<?>>();
            for (String payload : List.of(one, two))
                futures.add(
                        pool.submit(
                                () -> {
                                    ready.countDown();
                                    try {
                                        go.await();
                                    } catch (InterruptedException interrupted) {
                                        Thread.currentThread().interrupt();
                                        throw new IllegalStateException(interrupted);
                                    }
                                    store.accept(payload);
                                }));
            assertThat(ready.await(10, java.util.concurrent.TimeUnit.SECONDS)).isTrue();
            go.countDown();
            for (var future : futures) future.get(20, java.util.concurrent.TimeUnit.SECONDS);
            assertThat(completionState(fixture.execution())).isEqualTo("SUCCESS");
            assertThat(count("output_registrations")).isEqualTo(1);
            assertThat(count("output_completion_rejections")).isEqualTo(1);
        } finally {
            pool.shutdownNow();
            versionedStorage(false);
        }
    }

    @ParameterizedTest
    @ValueSource(
            strings = {
                "eventId",
                "atomicAttemptId",
                "jobDefinitionId",
                "parentExecutionId",
                "executionId",
                "workKey",
                "workType",
                "protocol"
            })
    void invalidCompletionCannotPartiallyRegisterOrFinishAnExecution(String field) {
        var fixture = completionFixture("invalid-terminal-completion", false);
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        var payload = mapper.readTree(unifiedCompletion(fixture, false));
        var status = (tools.jackson.databind.node.ObjectNode) payload.get("status");
        if (field.equals("protocol"))
            jdbc.update(
                    "UPDATE job_execution_histories SET meta_json=jsonb_set(meta_json,'{outputCompletion,protocol}','\"UNKNOWN\"') WHERE id=?",
                    fixture.execution());
        else if (field.equals("eventId") || field.equals("atomicAttemptId"))
            ((tools.jackson.databind.node.ObjectNode) payload)
                    .put(field, UUID.randomUUID().toString());
        else
            status.put(
                    field,
                    field.equals("workKey")
                            ? "OTHER"
                            : field.equals("workType") ? "EXCHANGE" : UUID.randomUUID().toString());
        assertThatThrownBy(
                        () ->
                                context.getBean(
                                                com.omni.platform.modules.scheduler.metadata
                                                        .WorkerCompletionStore.class)
                                        .accept(payload.toString()))
                .isInstanceOf(RuntimeException.class);
        assertThat(count("output_registrations")).isZero();
        assertThat(completionState(fixture.execution())).isIn("PENDING", "RUNNING");
    }

    private String completionState(UUID execution) {
        return jdbc.queryForObject(
                "SELECT status FROM job_execution_histories WHERE id=?", String.class, execution);
    }

    @ParameterizedTest
    @ValueSource(booleans = {true, false})
    void completionRequiresBothStreamsInEitherOrderAndRetainsReplay(boolean statusFirst) {
        var f = completionFixture("completion-order", false);
        var jobs = context.getBean(JobService.class);
        var store =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class);
        if (statusFirst) jobs.applyStatus(f.status());
        else store.accept(f.event());
        assertThat(completionState(f.execution())).isIn("PENDING", "RUNNING");
        if (statusFirst) {
            assertThat(count("output_completion_statuses")).isEqualTo(1);
            store.accept(f.event());
        } else jobs.applyStatus(f.status());
        assertThat(completionState(f.execution())).isEqualTo("SUCCESS");
        assertThat(completionState(f.parent())).isEqualTo("SUCCESS");
        jobs.applyStatus(f.status());
        store.accept(f.event());
        assertThat(count("output_completion_statuses")).isEqualTo(1);
        assertThat(count("output_registrations")).isEqualTo(1);
        assertThat(count("output_registration_outputs")).isEqualTo(1);
        assertThat(count("output_registration_coverage")).isEqualTo(1);
    }

    @Test
    void concurrentRegistrationAndStatusConvergeOnOneCompletion() throws Exception {
        var f = completionFixture("completion-concurrent", false);
        var jobs = context.getBean(JobService.class);
        var store =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class);
        var ready = new java.util.concurrent.CountDownLatch(2);
        var release = new java.util.concurrent.CountDownLatch(1);
        var status =
                CompletableFuture.runAsync(
                        () -> {
                            ready.countDown();
                            try {
                                assertThat(release.await(10, TimeUnit.SECONDS)).isTrue();
                            } catch (InterruptedException e) {
                                throw new RuntimeException(e);
                            }
                            jobs.applyStatus(f.status());
                        });
        var registration =
                CompletableFuture.runAsync(
                        () -> {
                            ready.countDown();
                            try {
                                assertThat(release.await(10, TimeUnit.SECONDS)).isTrue();
                            } catch (InterruptedException e) {
                                throw new RuntimeException(e);
                            }
                            store.accept(f.event());
                        });
        assertThat(ready.await(10, TimeUnit.SECONDS)).isTrue();
        release.countDown();
        CompletableFuture.allOf(status, registration).get(30, TimeUnit.SECONDS);
        assertThat(completionState(f.execution())).isEqualTo("SUCCESS");
        assertThat(count("output_completion_statuses")).isEqualTo(1);
        assertThat(count("output_registrations")).isEqualTo(1);
    }

    @Test
    void validEmptyCompletesOnlyForAnApprovedServerReason() {
        var f = completionFixture("completion-empty", true);
        var store =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class);
        assertThatThrownBy(() -> store.accept(f.event().replace("TEST_VALID_EMPTY", "UNAPPROVED")))
                .isInstanceOf(IllegalArgumentException.class);
        assertThat(count("output_registration_events")).isZero();
        context.getBean(JobService.class).applyStatus(f.status());
        store.accept(f.event());
        assertThat(completionState(f.execution())).isEqualTo("SUCCESS");
        // Registration acceptance alone is not READY; valid-empty supplies no output coverage.
        assertThat(
                        jdbc.queryForObject(
                                "SELECT jsonb_array_length(payload->'outputs') FROM output_registrations "
                                        + "WHERE execution_id=?",
                                Integer.class,
                                f.execution()))
                .isZero();
    }

    @Test
    void workerCannotReplaceServerRequiredOutputs() {
        var f = completionFixture("completion-declaration", false);
        var store =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class);
        assertThatThrownBy(() -> store.accept(f.event().replace("\"eod\"", "\"signals\"")))
                .isInstanceOf(RuntimeException.class);
        assertThat(count("output_registration_events")).isZero();
        assertThat(count("output_registrations")).isZero();
    }

    @Test
    void invalidParentCannotCreatePendingCompletionEvidence() {
        var f = completionFixture("completion-parent", false);
        var s = f.status();
        var wrong =
                new com.omni.platform.modules.scheduler.messaging.JobStatusMessage(
                        s.jobDefinitionId(),
                        s.executionId(),
                        UUID.randomUUID().toString(),
                        s.workType(),
                        s.workKey(),
                        s.status(),
                        s.metaJson(),
                        s.newOffset(),
                        s.startedAt(),
                        s.finishedAt(),
                        s.durationMs(),
                        null,
                        1);
        assertThatThrownBy(() -> context.getBean(JobService.class).applyStatus(wrong))
                .isInstanceOf(IllegalArgumentException.class);
        assertThat(count("output_completion_statuses")).isZero();
    }

    @Test
    void watchdogUsesPublishedDeadlineAndLateStreamsCannotReopenTimeout() {
        var f = completionFixture("completion-timeout", false);
        var jobs = context.getBean(JobService.class);
        jobs.applyStatus(f.status());
        var watchdog =
                new com.omni.platform.modules.scheduler.metadata.ExecutionTimeoutWatchdog(
                        jdbc,
                        context.getBean("jsonMapper", JsonMapper.class),
                        jobs,
                        context.getBean(PlatformTransactionManager.class),
                        Duration.ofMinutes(30),
                        120000,
                        10);
        assertThat(watchdog.scan(NOW.plus(Duration.ofDays(1))))
                .isZero(); // Unpublished WAITING is excluded.
        jdbc.update(
                "UPDATE scheduler_outbox_messages SET status='PUBLISHED',published_at=? WHERE execution_id=?",
                java.sql.Timestamp.from(NOW),
                f.execution());
        assertThat(watchdog.scan(NOW.plusSeconds(1799))).isZero();
        assertThat(watchdog.scan(NOW.plusSeconds(1800))).isEqualTo(1);
        assertThat(completionState(f.execution())).isEqualTo("FAILED");
        assertThat(completionState(f.parent())).isEqualTo("FAILED");
        assertThat(watchdog.scan(NOW.plusSeconds(1801))).isZero();
        context.getBean(com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class)
                .accept(f.event());
        jobs.applyStatus(f.status());
        assertThat(completionState(f.execution())).isEqualTo("FAILED");
        assertThat(
                        jdbc.queryForObject(
                                "SELECT ownership_state FROM output_attempt_timeouts WHERE execution_id=?",
                                String.class,
                                f.execution()))
                .isEqualTo("UNCERTAIN");
    }

    @ParameterizedTest
    @ValueSource(booleans = {false, true})
    void productionEnrollmentFreezesIdsBeforeOutboxCanDispatch(boolean globalEnrollment) {
        var original =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputDeclarations.class);
        org.springframework.test.util.ReflectionTestUtils.setField(
                graph,
                "outputDeclarations",
                new com.omni.platform.modules.scheduler.metadata.OutputDeclarations(true, true));
        try {
            prepare(target(JobType.SYNC_STOCK_PRICE), "enrolled-production");
            assertThat(count("output_completion_contracts")).isEqualTo(1);
            var row =
                    jdbc.queryForMap(
                            "SELECT o.payload::jsonb->'metadata'->'outputCompletion' AS declaration,o.status,c.atomic_attempt_id "
                                    + "FROM scheduler_outbox_messages o JOIN output_completion_contracts c ON c.execution_id=o.execution_id");
            assertThat(row.get("declaration").toString())
                    .contains("eventId", "registrationId", row.get("atomic_attempt_id").toString());
            assertThat(row.get("status")).isEqualTo("PENDING");
            var first =
                    jdbc.queryForObject(
                            "SELECT execution_id FROM output_completion_contracts", UUID.class);
            var admission =
                    new com.omni.platform.modules.scheduler.metadata.OutputWriteAdmission(
                            jdbc, globalEnrollment);
            assertThat(admission.waiting(first)).isFalse();
            var other =
                    jdbc.queryForMap(
                            "SELECT a.id,a.execution_id FROM atomic_work_attempts a "
                                    + "WHERE a.execution_id<>? LIMIT 1",
                            first);
            var logical =
                    new com.omni.platform.modules.scheduler.metadata.OutputRegistrationEvent
                            .LogicalOutput("eod", Map.of("exchange", "hose", "code", "aaa"));
            context.getBean(com.omni.platform.modules.scheduler.metadata.OutputCompletionGate.class)
                    .enroll(
                            (UUID) other.get("execution_id"),
                            (UUID) other.get("id"),
                            List.of(logical),
                            List.of());
            assertThat(admission.waiting((UUID) other.get("execution_id"))).isTrue();
            jdbc.update("UPDATE job_execution_histories SET status='FAILED' WHERE id=?", first);
            assertThat(admission.waiting((UUID) other.get("execution_id"))).isFalse();
            jdbc.update(
                    "INSERT INTO output_attempt_timeouts(execution_id,published_at,timed_out_at) VALUES (?,?,?)",
                    first,
                    java.sql.Timestamp.from(NOW),
                    java.sql.Timestamp.from(NOW.plusSeconds(1800)));
            assertThat(admission.waiting((UUID) other.get("execution_id"))).isTrue();
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    graph, "outputDeclarations", original);
        }
    }

    @ParameterizedTest
    @ValueSource(
            strings = {
                "oversize",
                "array",
                "missingFence",
                "fraction",
                "overflow",
                "missingOutput"
            })
    void baselineHttpBoundaryRejectsInvalidEnvelopesWithoutMutation(String scenario) {
        String payload =
                switch (scenario) {
                    case "oversize" ->
                            "x"
                                    .repeat(
                                            com.omni.platform.modules.scheduler.metadata
                                                            .OutputRegistrationEvent.MAX_BYTES
                                                    + 1);
                    case "array" -> "[]";
                    case "missingFence" -> "{}";
                    case "fraction" -> "{\"fence\":0.5}";
                    case "overflow" -> "{\"fence\":9223372036854775808}";
                    default -> "{\"fence\":0,\"output\":null}";
                };
        var api =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputBackfillController
                                .class);
        assertThatThrownBy(() -> api.commit(payload)).isInstanceOf(IllegalArgumentException.class);
        assertThat(count("output_ready_baselines")).isZero();
        assertThat(count("output_ready_pointers")).isZero();
    }

    @Test
    void completionDiagnosticsDistinguishDurableGapsFromReadyAndMissingExecutions() {
        var api =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputCompletionDiagnostics
                                .class);
        Object actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(api);
        Object original =
                org.springframework.test.util.ReflectionTestUtils.getField(actual, "postgres");
        try {
            org.springframework.test.util.ReflectionTestUtils.setField(actual, "postgres", false);
            assertThatThrownBy(() -> api.inspect(UUID.randomUUID()))
                    .isInstanceOfSatisfying(
                            org.springframework.web.server.ResponseStatusException.class,
                            failure -> assertThat(failure.getStatusCode().value()).isEqualTo(404));
            var first = completionFixture("diagnostic-status-first", false);
            UUID parent =
                    jdbc.queryForObject(
                            "SELECT parent_execution_id FROM atomic_work_attempts WHERE id=?",
                            UUID.class,
                            first.attempt());
            assertThat(api.inspect(parent)).containsEntry("completionState", "UNENROLLED");
            assertThat(api.inspect(first.execution()))
                    .containsEntry("completionState", "PENDING_STATUS")
                    .containsEntry("readinessAuthority", "MANIFEST")
                    .containsEntry("datasetReadyEstablished", false);
            var json = context.getBean("jsonMapper", JsonMapper.class);
            jdbc.update(
                    "INSERT INTO output_completion_statuses(execution_id,payload) VALUES (?,?::jsonb)",
                    first.execution(),
                    json.writeValueAsString(first.status()));
            assertThat(api.inspect(first.execution()))
                    .containsEntry("completionState", "PENDING_REGISTRATION");
            jdbc.update(
                    "UPDATE job_execution_histories SET status='FAILED' WHERE id=?",
                    first.execution());
            jdbc.update(
                    "INSERT INTO output_attempt_timeouts(execution_id,published_at,timed_out_at) VALUES (?,?,?)",
                    first.execution(),
                    java.sql.Timestamp.from(NOW),
                    java.sql.Timestamp.from(NOW.plusSeconds(1800)));
            assertThat(api.inspect(first.execution()))
                    .containsEntry("completionState", "TERMINAL")
                    .containsEntry("ownership_state", "UNCERTAIN");
            var second = completionFixture("diagnostic-registration-first", false);
            context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore
                                    .class)
                    .accept(second.event());
            assertThat(api.inspect(second.execution()))
                    .containsEntry("completionState", "PENDING_STATUS");
            // Simulate committed registration/status with a failed completion listener.
            jdbc.update(
                    "INSERT INTO output_completion_statuses(execution_id,payload) VALUES (?,?::jsonb)",
                    second.execution(),
                    json.writeValueAsString(second.status()));
            org.springframework.test.util.ReflectionTestUtils.setField(actual, "postgres", true);
            var gap = api.inspect(second.execution());
            assertThat(gap)
                    .containsEntry("completionState", "COMPLETION_RECONCILIATION_REQUIRED")
                    .containsEntry("readinessAuthority", "POSTGRES")
                    .containsEntry("datasetReadyEstablished", false);
            assertThat((List<?>) gap.get("outbox")).hasSize(1);
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "postgres", original);
        }
    }

    @Test
    void baselineHasNullProvenanceAndCannotReplaceRegisteredReady() {
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        var backfill =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputBackfillService.class);
        var provider =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputReadinessProvider.class);
        var partition = Map.of("exchange", "hose", "code", "aaa");
        var output =
                new com.omni.platform.modules.scheduler.metadata.OutputRegistrationEvent.Output(
                        "eod",
                        partition,
                        "sha256:" + "c".repeat(64),
                        List.of(java.time.LocalDate.of(2035, 1, 2)),
                        1,
                        128,
                        1,
                        "sha256:" + "b".repeat(64),
                        List.of(
                                new com.omni.platform.modules.scheduler.metadata
                                        .OutputRegistrationEvent.Column("date", "DATE", false)),
                        List.of());
        var api =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputBackfillController
                                .class);
        long fence = api.fence().get("fence");
        assertThat(
                        api.commit(
                                mapper.writeValueAsString(
                                        new com.omni.platform.modules.scheduler.metadata
                                                .OutputBackfillService.Baseline(
                                                fence, UUID.randomUUID(), output))))
                .containsEntry("accepted", true);
        var ref = com.omni.platform.modules.scheduler.dependencies.DatasetRef.of("eod", partition);
        assertThat(provider.readManifest(ref).orElseThrow().sourceExecutionId()).isNull();
        assertThat(
                        provider.coversDate(
                                ref, output.dataVersion(), java.time.LocalDate.of(2035, 1, 2)))
                .isTrue();
        assertThat(
                        provider.coversDate(
                                ref, output.dataVersion(), java.time.LocalDate.of(2035, 1, 3)))
                .isFalse();
        var f = completionFixture("baseline-precedence", false);
        assertThatThrownBy(
                        () ->
                                backfill.commit(
                                        new com.omni.platform.modules.scheduler.metadata
                                                .OutputBackfillService.Baseline(
                                                fence, UUID.randomUUID(), output)))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("generation changed");
        context.getBean(com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class)
                .accept(f.event());
        context.getBean(JobService.class).applyStatus(f.status());
        var promotion =
                new com.omni.platform.modules.scheduler.metadata.OutputReadinessStore(
                        jdbc, true, true, context);
        new TransactionTemplate(context.getBean(PlatformTransactionManager.class))
                .executeWithoutResult(tx -> promotion.promote(f.execution()));
        assertThat(provider.readManifest(ref).orElseThrow().sourceExecutionId())
                .isEqualTo(f.execution().toString());
        var workId =
                jdbc.queryForObject(
                        "SELECT work_id FROM atomic_work_attempts WHERE id=?",
                        String.class,
                        f.attempt());
        var identities =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness.class);
        assertThat(identities.read(workId))
                .singleElement()
                .satisfies(
                        item -> {
                            assertThat(item)
                                    .containsEntry("atomicWorkId", workId)
                                    .containsEntry("businessDate", "2035-01-02")
                                    .containsEntry("atomicAttemptId", f.attempt().toString())
                                    .containsEntry("dataVersion", "sha256:" + "a".repeat(64));
                        });
        assertThat(identities.read("work:" + "f".repeat(64))).isEmpty();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM output_work_ready WHERE atomic_work_id=?",
                                Integer.class,
                                workId))
                .isEqualTo(1);
        // A frozen approval whose upstream work/version is unavailable cannot inherit partition
        // READY.
        String before =
                jdbc.queryForObject(
                        "SELECT meta_json::text FROM job_execution_histories WHERE id=?",
                        String.class,
                        f.execution());
        var stale =
                Map.of(
                        "dataset",
                        "eod",
                        "partition",
                        partition,
                        "dataVersion",
                        "sha256:" + "f".repeat(64),
                        "atomicWorkId",
                        "work:" + "f".repeat(64),
                        "businessDate",
                        "2035-01-02",
                        "atomicAttemptId",
                        UUID.randomUUID().toString());
        jdbc.update(
                "UPDATE job_execution_histories SET meta_json=jsonb_set(meta_json,'{approvedInputs}',?::jsonb) WHERE id=?",
                mapper.writeValueAsString(List.of(stale)),
                f.execution());
        // Provenance is separate from availability: changing an approval does not erase output
        // rows.
        assertThat(identities.read(workId)).hasSize(1);
        jdbc.update(
                "UPDATE job_execution_histories SET meta_json=?::jsonb WHERE id=?",
                before,
                f.execution());
        assertThat(identities.read(workId)).hasSize(1);
        jdbc.update(
                "DELETE FROM output_ready_pointers WHERE dataset='eod' AND partition_values=?::jsonb",
                mapper.writeValueAsString(partition));
        assertThat(identities.read(workId))
                .hasSize(1); // Physical catalog pointer is not work READY authority.
        jdbc.update(
                "DELETE FROM output_ready_rows WHERE dataset='eod' AND partition_values=?::jsonb",
                mapper.writeValueAsString(partition));
        assertThat(identities.read(workId)).isEmpty();
        new TransactionTemplate(context.getBean(PlatformTransactionManager.class))
                .executeWithoutResult(tx -> promotion.promote(f.execution()));
        assertThat(identities.read(workId)).hasSize(1);
        var readyRow =
                jdbc.queryForMap("SELECT * FROM output_work_ready WHERE atomic_work_id=?", workId);
        jdbc.update(
                "INSERT INTO output_registration_outputs(registration_id,output_index,dataset,partition_values,data_version,payload) "
                        + "SELECT registration_id,1,dataset,partition_values,data_version,payload FROM output_registration_outputs WHERE registration_id=? AND output_index=0",
                readyRow.get("registration_id"));
        jdbc.update(
                "INSERT INTO output_ready_rows(dataset,partition_values,row_key,registration_id,output_index,generation) "
                        + "VALUES ('eod',?::jsonb,'{\"date\":\"2035-01-03\"}'::jsonb,?,1,999)",
                mapper.writeValueAsString(partition),
                readyRow.get("registration_id"));
        assertThat(identities.read(workId)).hasSize(1); // Another date cannot invalidate this work.
        jdbc.update(
                "UPDATE output_ready_rows SET output_index=1 WHERE dataset='eod' AND partition_values=?::jsonb "
                        + "AND row_key='{\"date\":\"2035-01-02\"}'::jsonb",
                mapper.writeValueAsString(partition));
        assertThat(identities.read(workId)).isEmpty(); // Its own coordinate was superseded.
        jdbc.update(
                "UPDATE output_ready_rows SET output_index=0 WHERE dataset='eod' AND partition_values=?::jsonb "
                        + "AND row_key='{\"date\":\"2035-01-02\"}'::jsonb",
                mapper.writeValueAsString(partition));
        backfill.commit(
                new com.omni.platform.modules.scheduler.metadata.OutputBackfillService.Baseline(
                        backfill.begin(), UUID.randomUUID(), output));
        assertThat(provider.readManifest(ref).orElseThrow().dataVersion())
                .isEqualTo("sha256:" + "a".repeat(64));
    }

    @Test
    void scopedCompletionRejectsMissingScopeAndUnapprovedInputsBeforeMutation() {
        var fixture = completionFixture("scope-contract", false);
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        var store =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class);
        for (String change : List.of("missing-scope", "other-date", "unapproved-input")) {
            var root = (tools.jackson.databind.node.ObjectNode) mapper.readTree(fixture.event());
            var output =
                    (tools.jackson.databind.node.ObjectNode)
                            root.get("registrations").get(0).get("outputs").get(0);
            if (change.equals("missing-scope")) output.remove("workScope");
            if (change.equals("other-date")) {
                output.set("coverageDates", mapper.valueToTree(List.of("2035-01-03")));
                ((tools.jackson.databind.node.ObjectNode)
                                output.get("workScope").get("rowKeys").get(0))
                        .put("date", "2035-01-03");
            }
            if (change.equals("unapproved-input"))
                output.set(
                        "inputs",
                        mapper.valueToTree(
                                List.of(
                                        Map.of(
                                                "dataset",
                                                "eod",
                                                "partition",
                                                Map.of("exchange", "hose", "code", "aaa"),
                                                "dataVersion",
                                                "sha256:" + "d".repeat(64)))));
            assertThatThrownBy(() -> store.accept(mapper.writeValueAsString(root)))
                    .isInstanceOf(RuntimeException.class);
            assertThat(count("output_registration_events")).isZero();
            assertThat(count("output_registrations")).isZero();
        }
    }

    @Test
    void frozenInputBindingAndPrivateCatalogUseWorkRowsAfterThePhysicalPointerChanges() {
        var f = completionFixture("frozen-row-proof", false, target(JobType.SYNC_INDICATORS));
        var child =
                jdbc.queryForMap(
                        "SELECT a.id,a.execution_id FROM atomic_work_attempts a JOIN job_execution_histories e ON e.id=a.execution_id "
                                + "WHERE e.meta_json->'workExpansion'->>'jobType'='SYNC_INDICATORS' LIMIT 1");
        var partition = Map.of("exchange", "hose", "code", "aaa");
        context.getBean(com.omni.platform.modules.scheduler.metadata.OutputCompletionGate.class)
                .enroll(
                        (UUID) child.get("execution_id"),
                        (UUID) child.get("id"),
                        List.of(
                                new com.omni.platform.modules.scheduler.metadata
                                        .OutputRegistrationEvent.LogicalOutput(
                                        "indicators",
                                        Map.of(
                                                "exchange",
                                                "hose",
                                                "code",
                                                "aaa",
                                                "source",
                                                "ad_close",
                                                "timeframe",
                                                "1d"))),
                        List.of());
        context.getBean(com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class)
                .accept(f.event());
        context.getBean(JobService.class).applyStatus(f.status());
        var promotion =
                new com.omni.platform.modules.scheduler.metadata.OutputReadinessStore(
                        jdbc, true, true, context);
        new TransactionTemplate(context.getBean(PlatformTransactionManager.class))
                .executeWithoutResult(tx -> promotion.promote(f.execution()));
        var provider =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputReadinessProvider.class);
        var page = provider.page(0, 200, null);
        assertThat((List<?>) page.get("items")).hasSize(1);
        assertThat(page.toString())
                .contains("workScope", "eod/hose/aaa.parquet")
                .doesNotContain("_output-snapshots/");
        var mapper = context.getBean("jsonMapper", JsonMapper.class);
        jdbc.update(
                "DELETE FROM output_ready_pointers WHERE dataset='eod' AND partition_values=?::jsonb",
                mapper.writeValueAsString(partition));
        var readiness =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness.class);
        var ref = com.omni.platform.modules.scheduler.dependencies.DatasetRef.of("eod", partition);
        var bindings =
                readiness.bind(
                        (UUID) child.get("execution_id"),
                        Map.of(ref, "obsolete-whole-file-version"));
        assertThat(bindings).hasSize(1).containsValue("sha256:" + "a".repeat(64));
        var bound = bindings.keySet().iterator().next();
        assertThat(bound.approvedInput(bindings.get(bound)))
                .containsEntry("atomicAttemptId", f.attempt().toString())
                .containsEntry("businessDate", "2035-01-02");
        jdbc.update(
                "DELETE FROM output_ready_rows WHERE dataset='eod' AND partition_values=?::jsonb",
                mapper.writeValueAsString(partition));
        assertThat(readiness.bind((UUID) child.get("execution_id"), Map.of(ref, "anything")))
                .isNull();
    }

    @Test
    void enrolledDownstreamCannotLoseAFrozenUpstreamThatHasNoOutputDeclaration() {
        prepare(target(JobType.SYNC_INDICATORS), "missing-upstream-declaration");
        var child =
                jdbc.queryForMap(
                        "SELECT a.id,a.execution_id FROM atomic_work_attempts a JOIN job_execution_histories e ON e.id=a.execution_id "
                                + "WHERE e.meta_json->'workExpansion'->>'jobType'='SYNC_INDICATORS' LIMIT 1");
        context.getBean(com.omni.platform.modules.scheduler.metadata.OutputCompletionGate.class)
                .enroll(
                        (UUID) child.get("execution_id"),
                        (UUID) child.get("id"),
                        List.of(
                                new com.omni.platform.modules.scheduler.metadata
                                        .OutputRegistrationEvent.LogicalOutput(
                                        "indicators",
                                        Map.of(
                                                "exchange",
                                                "hose",
                                                "code",
                                                "aaa",
                                                "source",
                                                "ad_close",
                                                "timeframe",
                                                "1d"))),
                        List.of());
        var readiness =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness.class);
        assertThat(readiness.bind((UUID) child.get("execution_id"), Map.of())).isNull();
    }

    @ParameterizedTest
    @ValueSource(strings = {"FAILED", "CANCELLED", "SUCCESS"})
    void closedOwnerAttemptsAreReplacedThenSafelySettledWithoutReopeningHistory(String state) {
        UUID old = request(prepare(target(JobType.SYNC_INDICATORS), "orphan-owner"));
        jdbc.update("UPDATE atomic_work_requests SET state=? WHERE id=?", state, old);
        jdbc.update(
                "UPDATE job_execution_histories SET status='FAILED',finished_at=? WHERE id="
                        + "(SELECT execution_id FROM atomic_work_requests WHERE id=?)",
                java.sql.Timestamp.from(NOW),
                old);
        UUID fresh = request(prepare(target(JobType.SYNC_INDICATORS), "replacement-owner"));
        assertThat(count("atomic_work_attempts")).isEqualTo(6);
        for (int tick = 0; tick < 3; tick++) graph.reconcile();
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE id=?",
                                String.class,
                                old))
                .isEqualTo(state);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM atomic_work_request_members m "
                                        + "JOIN atomic_work_attempts a ON a.id=m.attempt_id JOIN job_execution_histories e ON e.id=a.execution_id "
                                        + "JOIN scheduler_outbox_messages o ON o.execution_id=e.id WHERE m.request_id=? "
                                        + "AND e.status='FAILED' AND e.error='REQUEST_CLOSED' AND e.finished_at IS NOT NULL "
                                        + "AND o.status='BLOCKED' AND o.dependency_reason='REQUEST_CLOSED' AND o.attempts=0",
                                Integer.class,
                                old))
                .isEqualTo(3);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM atomic_work_request_members m "
                                        + "JOIN atomic_work_attempts a ON a.id=m.attempt_id JOIN job_execution_histories e ON e.id=a.execution_id "
                                        + "WHERE m.request_id=? AND e.status='PENDING'",
                                Integer.class,
                                fresh))
                .isEqualTo(3);
        assertThat(graph.inspect(old))
                .containsEntry("isSettled", true)
                .containsEntry("unfinishedMembers", 0L);
        assertThat((List<?>) graph.inspect(old).get("members"))
                .allSatisfy(
                        member -> {
                            var detail = (Map<?, ?>) member;
                            assertThat(detail.get("reasonCode")).isEqualTo("REQUEST_CLOSED");
                            assertThat(detail.get("executionStatus")).isEqualTo("FAILED");
                            assertThat(detail.get("requiresExecutionReview")).isEqualTo(false);
                        });
    }

    @Test
    void requestDetailExposesOnlySafeFailureEvidence() {
        UUID id = request(prepare(target(JobType.SYNC_INDICATORS), "safe-issue-details"));
        UUID execution =
                jdbc.queryForObject(
                        """
                        SELECT a.execution_id FROM atomic_work_request_members m
                        JOIN atomic_work_attempts a ON a.id=m.attempt_id
                        WHERE m.request_id=? AND m.is_target
                        """,
                        UUID.class,
                        id);
        jdbc.update(
                "UPDATE scheduler_outbox_messages SET dependency_reason=? WHERE execution_id=?",
                "{\"code\":\"UPSTREAM_IDENTITY_NOT_READY\",\"detail\":\"sensitive diagnostic\"}",
                execution);
        assertThat(requestTargetEvidence(id))
                .containsEntry("reasonCode", "UPSTREAM_IDENTITY_NOT_READY")
                .doesNotContainKeys("outbox_reason", "execution_error");
        jdbc.update(
                "UPDATE scheduler_outbox_messages SET status='PUBLISHED',published_at=CURRENT_TIMESTAMP WHERE execution_id=?",
                execution);
        jdbc.update(
                "UPDATE job_execution_histories SET status='FAILED',error=? WHERE id=?",
                "Input does not cover business date 2026-10-29; latestAvailableDate=2026-10-28; "
                        + "reason=INPUT_DATE_NOT_COVERED; missing data is not evidence of no trading",
                execution);
        assertThat(requestTargetEvidence(id))
                .containsEntry("reasonCode", "INPUT_DATE_NOT_COVERED")
                .containsEntry(
                        "inputDateEvidence",
                        Map.of("requiredDate", "2026-10-29", "latestAvailableDate", "2026-10-28"));
        jdbc.update(
                "UPDATE job_execution_histories SET error=? WHERE id=?",
                "Unstructured worker error with sensitive payload",
                execution);
        assertThat(requestTargetEvidence(id))
                .containsEntry("reasonCode", null)
                .doesNotContainKeys("inputDateEvidence", "outbox_reason", "execution_error");
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> requestTargetEvidence(UUID id) {
        var members = (List<Map<String, Object>>) graph.inspect(id).get("members");
        return members.stream()
                .filter(member -> Boolean.TRUE.equals(member.get("is_target")))
                .findFirst()
                .orElseThrow();
    }

    @ParameterizedTest
    @ValueSource(strings = {"dataPolicy", "force", "rerun"})
    void rejectsExecutionPolicyInsideAnalyticalParameters(String field) {
        var actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(graph);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "backfillEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "registrationConsumerEnabled", true);
        try {
            jdbc.update("UPDATE job_definitions SET schedule_enabled=false");
            var expansion =
                    Map.of(
                            "dateFrom",
                            "2035-01-02",
                            "dateTo",
                            "2035-01-02",
                            "sectorCodes",
                            List.of(JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst()),
                            "sectorLevel",
                            2,
                            "dataPolicy",
                            "PREFER_EXISTING",
                            "parameters",
                            Map.of(field, "REFRESH"));
            var request =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.BACKFILL,
                            "operator",
                            "policy-parameter",
                            "Parameter guard",
                            null,
                            context.getBean("jsonMapper", JsonMapper.class)
                                    .writeValueAsString(expansion));
            assertThatThrownBy(
                            () ->
                                    graph.prepareBackfill(
                                            request,
                                            target(JobType.SYNC_INDICATORS).getId(),
                                            NOW,
                                            Map.of("dataPolicy", "PREFER_EXISTING")))
                    .hasMessageContaining("Put selectors at request level");
            assertThat(count("atomic_work_requests")).isZero();
            assertThat(count("atomic_work_attempts")).isZero();
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "backfillEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "registrationConsumerEnabled", false);
        }
    }

    @ParameterizedTest
    @ValueSource(
            strings = {
                "pending",
                "refresh-first",
                "claimed-eod",
                "ambiguous-publication",
                "published-eod",
                "running-eod",
                "terminal-eod",
                "claimed-symbols",
                "approved-inputs",
                "frozen-storage-base",
                "rollback",
                "locked-run",
                "locked-child",
                "bound-replay",
                "invalid-overlay",
                "invalid-approved",
                "invalid-output-binding",
                "concurrent"
            })
    void sharesInflightWorkAndPromotesOnlyNeverDispatchedEod(String scenario) throws Exception {
        var actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(graph);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "backfillEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "registrationConsumerEnabled", true);
        try {
            jdbc.update("UPDATE job_definitions SET schedule_enabled=false");
            var target = target(JobType.SYNC_INDICATORS);
            var mapper = context.getBean("jsonMapper", JsonMapper.class);
            java.util.function.BiFunction<String, String, UUID> submit =
                    (key, policy) -> {
                        var expansion =
                                Map.of(
                                        "dateFrom",
                                        "2035-01-02",
                                        "dateTo",
                                        "2035-01-02",
                                        "sectorCodes",
                                        List.of(
                                                JobDefinitionConfig.ENABLED_SECTOR_CODES
                                                        .getFirst()),
                                        "sectorLevel",
                                        2,
                                        "dataPolicy",
                                        policy);
                        var request =
                                new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                                        com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode
                                                .BACKFILL,
                                        "operator",
                                        key,
                                        "Policy sharing",
                                        null,
                                        mapper.writeValueAsString(expansion));
                        return graph.prepareBackfill(
                                request, target.getId(), NOW, Map.of("dataPolicy", policy));
                    };
            if (scenario.equals("concurrent")) {
                try (var pool = java.util.concurrent.Executors.newVirtualThreadPerTaskExecutor()) {
                    var lower =
                            pool.submit(() -> submit.apply("concurrent-lower", "PREFER_EXISTING"));
                    var stronger =
                            pool.submit(() -> submit.apply("concurrent-stronger", "REFRESH"));
                    assertThat(lower.get(30, java.util.concurrent.TimeUnit.SECONDS))
                            .isNotEqualTo(stronger.get(30, java.util.concurrent.TimeUnit.SECONDS));
                }
                assertThat(count("atomic_work_attempts")).isEqualTo(3);
                return;
            }
            String initial = scenario.equals("refresh-first") ? "REFRESH" : "PREFER_EXISTING";
            UUID first = submit.apply("policy-first", initial);
            UUID eod =
                    jdbc.queryForObject(
                            "SELECT a.execution_id FROM atomic_work_attempts a JOIN job_execution_histories e ON e.id=a.execution_id JOIN job_definitions d ON d.id=e.job_id WHERE d.job_type='SYNC_STOCK_PRICE'",
                            UUID.class);
            UUID symbols =
                    jdbc.queryForObject(
                            "SELECT a.execution_id FROM atomic_work_attempts a JOIN job_execution_histories e ON e.id=a.execution_id JOIN job_definitions d ON d.id=e.job_id WHERE d.job_type='SYNC_SYMBOLS'",
                            UUID.class);
            UUID message =
                    jdbc.queryForObject(
                            "SELECT id FROM scheduler_outbox_messages WHERE execution_id=?",
                            UUID.class,
                            eod);
            if (scenario.equals("claimed-eod") || scenario.equals("claimed-symbols"))
                jdbc.update(
                        "UPDATE scheduler_outbox_messages SET attempts=1,claim_token=?,claimed_by='fixture',claim_until=? WHERE execution_id=?",
                        UUID.randomUUID(),
                        java.sql.Timestamp.from(NOW.plusSeconds(60)),
                        scenario.equals("claimed-eod") ? eod : symbols);
            if (scenario.equals("published-eod"))
                jdbc.update(
                        "UPDATE scheduler_outbox_messages SET attempts=1,status='PUBLISHED',published_at=? WHERE execution_id=?",
                        java.sql.Timestamp.from(NOW),
                        eod);
            if (scenario.equals("ambiguous-publication"))
                jdbc.update(
                        "UPDATE scheduler_outbox_messages SET attempts=1 WHERE execution_id=?",
                        eod);
            if (scenario.equals("running-eod") || scenario.equals("terminal-eod"))
                jdbc.update(
                        "UPDATE job_execution_histories SET status=? WHERE id=?",
                        scenario.equals("running-eod") ? "RUNNING" : "FAILED",
                        eod);
            if (scenario.equals("approved-inputs"))
                jdbc.update(
                        "UPDATE job_execution_histories SET meta_json=meta_json || '{"
                                + "\"approvedInputs\":[]}'::jsonb WHERE id=?",
                        eod);
            if (scenario.equals("frozen-storage-base"))
                jdbc.update(
                        "INSERT INTO output_storage_write_bases(execution_id,bases) VALUES (?,?::jsonb)",
                        eod,
                        "[{\"dataset\":\"eod\",\"partition\":{\"exchange\":\"hose\",\"code\":\"aaa\"},\"storageVersionId\":null,\"generation\":null}]");
            var originalIntent =
                    jdbc.queryForList(
                            "SELECT id,payload FROM scheduler_outbox_messages ORDER BY id");
            if (scenario.equals("rollback")) {
                var transaction =
                        new org.springframework.transaction.support.TransactionTemplate(
                                context.getBean(
                                        org.springframework.transaction.PlatformTransactionManager
                                                .class));
                assertThatThrownBy(
                                () ->
                                        transaction.execute(
                                                status -> {
                                                    submit.apply("rolled-back-refresh", "REFRESH");
                                                    throw new IllegalStateException(
                                                            "ROLLBACK_POLICY_PROMOTION");
                                                }))
                        .isInstanceOf(IllegalStateException.class)
                        .hasMessageContaining("ROLLBACK_POLICY_PROMOTION");
                assertThat(count("atomic_work_requests")).isEqualTo(1);
                assertThat(count("atomic_work_attempts")).isEqualTo(3);
                assertThat(
                                jdbc.queryForList(
                                        "SELECT id,payload FROM scheduler_outbox_messages ORDER BY id"))
                        .isEqualTo(originalIntent);
                var bound =
                        mapper.readTree(
                                context.getBean(SchedulerOutboxService.class)
                                        .boundPayload(message));
                assertThat(
                                bound.path("metadata")
                                        .path("backfillPolicy")
                                        .path("dataPolicy")
                                        .asText())
                        .isEqualTo("PREFER_EXISTING");
                return;
            }
            UUID second;
            if (scenario.startsWith("locked-")) {
                var locked = new java.util.concurrent.CountDownLatch(1);
                var release = new java.util.concurrent.CountDownLatch(1);
                var transaction =
                        new org.springframework.transaction.support.TransactionTemplate(
                                context.getBean(
                                        org.springframework.transaction.PlatformTransactionManager
                                                .class));
                try (var pool = java.util.concurrent.Executors.newVirtualThreadPerTaskExecutor()) {
                    var holder =
                            pool.submit(
                                    () ->
                                            transaction.execute(
                                                    status -> {
                                                        jdbc.queryForList(
                                                                scenario.equals("locked-run")
                                                                        ? "SELECT id FROM job_runs WHERE id=(SELECT job_run_id FROM atomic_work_attempts WHERE execution_id=?) FOR UPDATE"
                                                                        : "SELECT id FROM job_execution_histories WHERE id=? FOR UPDATE",
                                                                eod);
                                                        locked.countDown();
                                                        try {
                                                            if (!release.await(
                                                                    20, TimeUnit.SECONDS))
                                                                throw new IllegalStateException(
                                                                        "LOCK_HOLDER_TIMEOUT");
                                                        } catch (InterruptedException interrupted) {
                                                            Thread.currentThread().interrupt();
                                                            throw new IllegalStateException(
                                                                    interrupted);
                                                        }
                                                        return null;
                                                    }));
                    try {
                        assertThat(locked.await(10, TimeUnit.SECONDS)).isTrue();
                        second =
                                pool.submit(() -> submit.apply("policy-second", "REFRESH"))
                                        .get(10, TimeUnit.SECONDS);
                    } finally {
                        release.countDown();
                    }
                    holder.get(10, TimeUnit.SECONDS);
                }
            } else {
                second =
                        submit.apply(
                                "policy-second",
                                scenario.equals("refresh-first") ? "PREFER_EXISTING" : "REFRESH");
            }
            assertThat(second).isNotEqualTo(first);
            boolean shared =
                    List.of(
                                    "pending",
                                    "refresh-first",
                                    "claimed-symbols",
                                    "bound-replay",
                                    "invalid-overlay",
                                    "invalid-approved",
                                    "invalid-output-binding")
                            .contains(scenario);
            assertThat(count("atomic_work_attempts")).isEqualTo(shared ? 3 : 5);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT count(DISTINCT work_id) FROM atomic_work_attempts",
                                    Integer.class))
                    .isEqualTo(3);
            for (var intent : originalIntent)
                assertThat(
                                jdbc.queryForObject(
                                        "SELECT payload FROM scheduler_outbox_messages WHERE id=?",
                                        String.class,
                                        intent.get("id")))
                        .isEqualTo(intent.get("payload"));
            var outbox = context.getBean(SchedulerOutboxService.class);
            if (scenario.equals("invalid-overlay")) {
                jdbc.update(
                        "UPDATE job_execution_histories SET meta_json=jsonb_set(meta_json,'{dispatchDataPolicy}','\"UNKNOWN\"'::jsonb) WHERE id=(SELECT parent_execution_id FROM atomic_work_attempts WHERE execution_id=?)",
                        eod);
                assertThatThrownBy(() -> outbox.boundPayload(message))
                        .hasMessageContaining("Invalid dispatch data policy");
                return;
            }
            if (scenario.equals("invalid-approved")) {
                jdbc.update(
                        "UPDATE job_execution_histories SET meta_json=jsonb_set(meta_json,'{approvedInputs}','\"invalid\"'::jsonb) WHERE id=?",
                        eod);
                assertThatThrownBy(() -> outbox.boundPayload(message))
                        .hasMessageContaining("Invalid approved input binding");
                return;
            }
            if (scenario.equals("invalid-output-binding")) {
                jdbc.update(
                        "INSERT INTO output_storage_write_bases(execution_id,bases) VALUES (?,?::jsonb)",
                        eod,
                        "[{\"dataset\":\"eod\",\"partition\":{\"exchange\":\"hose\",\"code\":\"aaa\"},\"storageVersionId\":null,\"generation\":null}]");
                var execution =
                        context.getBean(
                                        com.omni.platform.modules.scheduler.repositories
                                                .JobExecutionHistoryRepository.class)
                                .findById(eod)
                                .orElseThrow();
                // Test malformed envelope refusal without changing any sealed outbox intent.
                var binder =
                        org.springframework.test.util.AopTestUtils.getUltimateTargetObject(outbox);
                assertThatThrownBy(
                                () ->
                                        org.springframework.test.util.ReflectionTestUtils
                                                .invokeMethod(
                                                        binder,
                                                        "bindApprovedInputs",
                                                        "{}",
                                                        execution))
                        .hasMessageContaining("Versioned execution has no output declaration");
                return;
            }
            if (scenario.equals("bound-replay")) {
                // Exercise envelope reconstruction only; no worker, storage or READY is fabricated.
                jdbc.update(
                        "UPDATE job_execution_histories SET status='SUCCESS' WHERE id=?", symbols);
                jdbc.update(
                        "UPDATE job_execution_histories SET meta_json=jsonb_set(meta_json,'{approvedInputs}','[]'::jsonb) WHERE id=?",
                        eod);
                jdbc.update(
                        "INSERT INTO output_storage_write_bases(execution_id,bases) VALUES (?,?::jsonb)",
                        eod,
                        "[{\"dataset\":\"eod\",\"partition\":{\"exchange\":\"hose\",\"code\":\"aaa\"},\"storageVersionId\":null,\"generation\":null}]");
                var claimed =
                        outbox.claimEligible(
                                message, NOW, "policy-binding", Duration.ofSeconds(60), Map.of());
                assertThat(claimed).isNotNull();
                assertThat(claimed.payload()).isEqualTo(outbox.boundPayload(message));
                var envelope = mapper.readTree(claimed.payload()).path("metadata");
                assertThat(envelope.path("backfillPolicy").path("dataPolicy").asText())
                        .isEqualTo("REFRESH");
                assertThat(envelope.path("approvedInputs").isArray()).isTrue();
                assertThat(envelope.path("outputCompletion").path("storageBases").size())
                        .isEqualTo(1);
                assertThat(outbox.scheduleRetry(claimed, NOW.plusSeconds(1), "fixture-retry"))
                        .isTrue();
                var retried =
                        outbox.claimEligible(
                                message,
                                NOW.plusSeconds(2),
                                "policy-retry",
                                Duration.ofSeconds(60),
                                Map.of());
                assertThat(retried).isNotNull();
                assertThat(retried.payload()).isEqualTo(claimed.payload());
            }
            var bound =
                    mapper.readTree(
                            context.getBean(SchedulerOutboxService.class).boundPayload(message));
            assertThat(bound.path("metadata").path("backfillPolicy").path("dataPolicy").asText())
                    .isEqualTo(shared ? "REFRESH" : "PREFER_EXISTING");
            // Same-key replay keeps accepted membership, even if another request strengthened its
            // shared EOD.
            assertThat(submit.apply("policy-first", initial)).isEqualTo(first);
            assertThat(graph.inspect(graph.requestId(second)).get("members")).isNotNull();
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "backfillEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "registrationConsumerEnabled", false);
        }
    }

    @ParameterizedTest
    @ValueSource(strings = {"default", "rerun", "force"})
    void backfillSeparatesAttemptReuseFromProviderRefreshWithoutChangingWorkIdentity(
            String policy) {
        var actual = org.springframework.test.util.AopTestUtils.getUltimateTargetObject(graph);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "backfillEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(
                actual, "registrationConsumerEnabled", true);
        org.springframework.test.util.ReflectionTestUtils.setField(actual, "enabled", false);
        try {
            jdbc.update("UPDATE job_definitions SET schedule_enabled=false");
            var target = target(JobType.SYNC_INDICATORS);
            boolean force = policy.equals("force"), rerun = !policy.equals("default");
            var metadata = Map.<String, Object>of("force", force, "rerun", rerun);
            var expansion =
                    new java.util.LinkedHashMap<String, Object>(
                            Map.of(
                                    "dateFrom",
                                    "2035-01-02",
                                    "dateTo",
                                    "2035-01-02",
                                    "sectorCodes",
                                    List.of(JobDefinitionConfig.ENABLED_SECTOR_CODES.getFirst()),
                                    "sectorLevel",
                                    2,
                                    "force",
                                    force,
                                    "rerun",
                                    rerun));
            var request =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Mode.BACKFILL,
                            "operator",
                            "data-policy-first",
                            "Policy verification",
                            null,
                            context.getBean("jsonMapper", JsonMapper.class)
                                    .writeValueAsString(expansion));
            UUID first = graph.prepareBackfill(request, target.getId(), NOW, metadata);
            assertThat(graph.prepareBackfill(request, target.getId(), NOW, metadata))
                    .isEqualTo(first);
            var second =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            request.mode(),
                            request.actor(),
                            "data-policy-second",
                            request.reason(),
                            null,
                            request.parametersJson());
            graph.prepareBackfill(second, target.getId(), NOW, metadata);
            int expected = 3;
            assertThat(count("atomic_work_attempts")).isEqualTo(expected);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT count(DISTINCT work_id) FROM atomic_work_attempts",
                                    Integer.class))
                    .isEqualTo(3);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT count(*) FROM job_execution_histories WHERE meta_json->'backfillPolicy'->>'dataPolicy'=?",
                                    Integer.class,
                                    force ? "REFRESH" : "PREFER_EXISTING"))
                    .isEqualTo(expected);
            expansion.put("force", !force);
            expansion.put("rerun", true);
            var changed =
                    new com.omni.platform.modules.scheduler.runs.JobRunSnapshot.Request(
                            request.mode(),
                            request.actor(),
                            request.idempotencyKey(),
                            request.reason(),
                            null,
                            context.getBean("jsonMapper", JsonMapper.class)
                                    .writeValueAsString(expansion));
            assertThatThrownBy(
                            () ->
                                    graph.prepareBackfill(
                                            changed,
                                            target.getId(),
                                            NOW,
                                            Map.of("force", !force, "rerun", true)))
                    .isInstanceOf(IllegalArgumentException.class)
                    .hasMessageContaining("IDEMPOTENCY_CONFLICT");
            assertThat(count("atomic_work_attempts")).isEqualTo(expected);
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "backfillEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    actual, "registrationConsumerEnabled", false);
            org.springframework.test.util.ReflectionTestUtils.setField(actual, "enabled", true);
        }
    }

    @ParameterizedTest
    @ValueSource(
            strings = {
                "claim",
                "expired-claim",
                "ack-lost",
                "published",
                "receipt",
                "timeout",
                "registration",
                "completion"
            })
    void orphanWithAnyDispatchEvidenceIsPreservedForReviewEvenWhenItsUpstreamFails(
            String evidence) {
        var f = completionFixture("uncertain-orphan", false);
        UUID owner =
                jdbc.queryForObject(
                        "SELECT request_id FROM atomic_work_request_members WHERE attempt_id=?",
                        UUID.class,
                        f.attempt());
        jdbc.update("UPDATE atomic_work_requests SET state='FAILED' WHERE id=?", owner);
        switch (evidence) {
            case "claim", "expired-claim" ->
                    jdbc.update(
                            "UPDATE scheduler_outbox_messages SET attempts=1,claim_token=?,claimed_by='fixture',claim_until=? WHERE execution_id=?",
                            UUID.randomUUID(),
                            java.sql.Timestamp.from(
                                    evidence.equals("claim")
                                            ? Instant.now().plusSeconds(60)
                                            : Instant.now().minusSeconds(60)),
                            f.execution());
            case "ack-lost" ->
                    jdbc.update(
                            "UPDATE scheduler_outbox_messages SET attempts=1 WHERE execution_id=?",
                            f.execution());
            case "published" ->
                    jdbc.update(
                            "UPDATE scheduler_outbox_messages SET attempts=1,status='PUBLISHED',published_at=? WHERE execution_id=?",
                            java.sql.Timestamp.from(NOW),
                            f.execution());
            case "receipt" ->
                    jdbc.update(
                            "UPDATE job_execution_histories SET status='RUNNING',meta_json=meta_json || '{\"workerStarted\":true}'::jsonb WHERE id=?",
                            f.execution());
            case "timeout" ->
                    jdbc.update(
                            "INSERT INTO output_attempt_timeouts(execution_id,published_at,timed_out_at) VALUES (?,?,?)",
                            f.execution(),
                            java.sql.Timestamp.from(NOW),
                            java.sql.Timestamp.from(NOW.plusSeconds(1800)));
            case "registration" ->
                    context.getBean(
                                    com.omni.platform.modules.scheduler.metadata
                                            .OutputRegistrationStore.class)
                            .accept(f.event());
            case "completion" ->
                    jdbc.update(
                            "INSERT INTO output_completion_statuses(execution_id,payload) VALUES (?,jsonb_build_object('status','SUCCESS','executionId',?::text))",
                            f.execution(),
                            f.execution().toString());
        }
        for (int tick = 0; tick < 3; tick++) graph.reconcile();
        assertThat(completionState(f.execution())).isIn("PENDING", "RUNNING");
        assertThat(
                        jdbc.queryForObject(
                                "SELECT status FROM scheduler_outbox_messages WHERE execution_id=?",
                                String.class,
                                f.execution()))
                .isEqualTo(evidence.equals("published") ? "PUBLISHED" : "PENDING");
        var member = inspectedMember(owner, f.attempt());
        assertThat(member)
                .containsEntry("orphaned", true)
                .containsEntry("requiresExecutionReview", true);
        assertThat(graph.inspect(owner)).containsEntry("isSettled", false);
        if (evidence.equals("timeout")) {
            jdbc.update(
                    "UPDATE job_execution_histories SET status='FAILED' WHERE id=?", f.execution());
            assertThat(inspectedMember(owner, f.attempt()))
                    .containsEntry("requiresExecutionReview", true);
        }
    }

    @Test
    void reconciliationSkipsSlotsLockedByAcceptanceAndClosesThemOnALaterTick() {
        UUID owner = request(prepare(target(JobType.SYNC_STOCK_PRICE), "locked-orphan"));
        jdbc.update("UPDATE atomic_work_requests SET state='FAILED' WHERE id=?", owner);
        new TransactionTemplate(context.getBean(PlatformTransactionManager.class))
                .executeWithoutResult(
                        status -> {
                            jdbc.queryForList(
                                    "SELECT work_id FROM atomic_work_slots ORDER BY work_id FOR UPDATE");
                            assertThatCode(
                                            () ->
                                                    CompletableFuture.runAsync(graph::reconcile)
                                                            .get(10, TimeUnit.SECONDS))
                                    .doesNotThrowAnyException();
                            assertThat(
                                            jdbc.queryForObject(
                                                    "SELECT count(*) FROM job_execution_histories WHERE error='REQUEST_CLOSED'",
                                                    Integer.class))
                                    .isZero();
                        });
        graph.reconcile();
        assertThat(graph.inspect(owner)).containsEntry("isSettled", true);
    }

    @Test
    void orphanOutboxAndExecutionUpdatesRollBackTogether() {
        UUID owner = request(prepare(target(JobType.SYNC_STOCK_PRICE), "rollback-orphan"));
        jdbc.update("UPDATE atomic_work_requests SET state='FAILED' WHERE id=?", owner);
        new TransactionTemplate(context.getBean(PlatformTransactionManager.class))
                .executeWithoutResult(
                        status -> {
                            graph.reconcile();
                            assertThat(graph.inspect(owner)).containsEntry("isSettled", true);
                            status.setRollbackOnly();
                        });
        assertThat(graph.inspect(owner)).containsEntry("isSettled", false);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM scheduler_outbox_messages WHERE status='PENDING'",
                                Integer.class))
                .isEqualTo(2);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT count(*) FROM job_execution_histories WHERE error='REQUEST_CLOSED'",
                                Integer.class))
                .isZero();
    }

    @Test
    void failedAttemptStaysFailedWhileSameWorkHasReadyOutputFromALaterAttempt() {
        var old = completionFixture("old-output-attempt", false);
        UUID owner =
                jdbc.queryForObject(
                        "SELECT request_id FROM atomic_work_request_members WHERE attempt_id=?",
                        UUID.class,
                        old.attempt());
        jdbc.update("UPDATE atomic_work_requests SET state='FAILED' WHERE id=?", owner);
        jdbc.update(
                "UPDATE job_execution_histories SET status='FAILED',error='provider failure' WHERE id=?",
                old.execution());
        assertThat(inspectedMember(owner, old.attempt()))
                .containsEntry("executionStatus", "FAILED")
                .containsEntry("outputReady", false);
        var fresh = completionFixture("new-output-attempt", false);
        assertThat(fresh.attempt()).isNotEqualTo(old.attempt());
        context.getBean(com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class)
                .accept(fresh.event());
        context.getBean(JobService.class).applyStatus(fresh.status());
        var promotion =
                new com.omni.platform.modules.scheduler.metadata.OutputReadinessStore(
                        jdbc, true, true, context);
        new TransactionTemplate(context.getBean(PlatformTransactionManager.class))
                .executeWithoutResult(tx -> promotion.promote(fresh.execution()));
        var member = inspectedMember(owner, old.attempt());
        assertThat(member)
                .containsEntry("executionStatus", "FAILED")
                .containsEntry("status", "FAILED")
                .containsEntry("outputReady", true);
        assertThat((List<?>) member.get("readyOutputs"))
                .singleElement()
                .satisfies(
                        item -> {
                            var output = (Map<?, ?>) item;
                            assertThat(output.get("executionId"))
                                    .isEqualTo(fresh.execution().toString());
                            assertThat(output.get("attemptId"))
                                    .isEqualTo(fresh.attempt().toString());
                        });
        jdbc.update("DELETE FROM output_ready_rows WHERE dataset='eod'");
        assertThat(inspectedMember(owner, old.attempt())).containsEntry("outputReady", false);
        assertThat(
                        jdbc.queryForObject(
                                "SELECT state FROM atomic_work_requests WHERE id=?",
                                String.class,
                                owner))
                .isEqualTo("FAILED");
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> inspectedMember(UUID requestId, UUID attemptId) {
        return ((List<Map<String, Object>>) graph.inspect(requestId).get("members"))
                .stream()
                        .filter(member -> attemptId.equals(member.get("attempt_id")))
                        .findFirst()
                        .orElseThrow();
    }

    private void releaseLease(SchedulerClaim lease) {
        new TransactionTemplate(context.getBean(PlatformTransactionManager.class))
                .executeWithoutResult(tx -> context.getBean(JobService.class).releaseClaim(lease));
    }

    private void versionedStorage(boolean enabled) {
        org.springframework.test.util.ReflectionTestUtils.setField(
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputDeclarations.class),
                "versionedStorage",
                enabled);
        org.springframework.test.util.ReflectionTestUtils.setField(
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputCompletionGate.class),
                "versionedStorage",
                enabled);
    }

    private void promoteStorage(CompletionFixture fixture) {
        promoteStorage(fixture.execution());
    }

    private void promoteStorage(UUID execution) {
        var promotion =
                new com.omni.platform.modules.scheduler.metadata.OutputReadinessStore(
                        jdbc, true, true, context);
        org.springframework.test.util.ReflectionTestUtils.setField(
                promotion,
                "storageHeads",
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputStorageHeads.class));
        new TransactionTemplate(context.getBean(PlatformTransactionManager.class))
                .executeWithoutResult(tx -> promotion.promote(execution));
    }

    private String withStorageVersion(CompletionFixture fixture, String version) {
        var json = context.getBean("jsonMapper", JsonMapper.class);
        var event = json.readTree(fixture.event());
        ((tools.jackson.databind.node.ObjectNode)
                        event.get("registrations").get(0).get("outputs").get(0))
                .put("storageVersionId", version);
        return event.toString();
    }

    @Test
    void versionedRegistrationKeepsFirstCoordinateAcrossReplayAndRejectsLogicalChanges() {
        versionedStorage(true);
        try {
            var fixture = completionFixture("versioned-replay", false);
            var store =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore
                                    .class);
            assertThatThrownBy(() -> store.accept(fixture.event()))
                    .hasMessageContaining("immutable storage version");
            assertThatThrownBy(() -> store.accept(withStorageVersion(fixture, "null")))
                    .hasMessageContaining("storage");
            store.accept(withStorageVersion(fixture, "accepted-put"));
            context.getBean(JobService.class).applyStatus(fixture.status());
            promoteStorage(fixture);
            store.accept(withStorageVersion(fixture, "replay-put"));
            assertThat(count("output_registration_events")).isEqualTo(1);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT payload->>'storageVersionId' FROM output_registration_outputs",
                                    String.class))
                    .isEqualTo("accepted-put");
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT storage_version_id FROM output_storage_heads",
                                    String.class))
                    .isEqualTo("accepted-put");
            assertThatThrownBy(
                            () ->
                                    store.accept(
                                            withStorageVersion(fixture, "different-data")
                                                    .replace(
                                                            "sha256:" + "a".repeat(64),
                                                            "sha256:" + "c".repeat(64))))
                    .hasMessageContaining("immutable");
            var json = context.getBean("jsonMapper", JsonMapper.class);
            var work =
                    json.readTree(fixture.event())
                            .get("registrations")
                            .get(0)
                            .get("atomicWorkId")
                            .asText();
            var privateProof =
                    context.getBean(
                                    com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness
                                            .class)
                            .read(work);
            assertThat(((Map<?, ?>) privateProof.getFirst().get("output")).get("storageVersionId"))
                    .isEqualTo("accepted-put");
        } finally {
            versionedStorage(false);
        }
    }

    @ParameterizedTest
    @ValueSource(strings = {"both-versioned", "old-canonical", "new-canonical"})
    void timeoutOwnershipIsReleasedOnlyForTwoVersionedAttempts(String scenario) {
        versionedStorage(!scenario.equals("old-canonical"));
        try {
            var first = completionFixture("timeout-version-old", false);
            jdbc.update(
                    "UPDATE job_execution_histories SET status='FAILED' WHERE id=?",
                    first.execution());
            jdbc.update(
                    "INSERT INTO output_attempt_timeouts(execution_id,published_at,timed_out_at) VALUES (?,?,?)",
                    first.execution(),
                    java.sql.Timestamp.from(NOW),
                    java.sql.Timestamp.from(NOW.plusSeconds(1800)));
            versionedStorage(!scenario.equals("new-canonical"));
            var next = completionFixture("timeout-version-new", false);
            var admission =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputWriteAdmission
                                    .class);
            assertThat(admission.waiting(next.execution()))
                    .isEqualTo(!scenario.equals("both-versioned"));
            // A late stream from the failed attempt cannot promote a head or reopen SUCCESS.
            context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore
                                    .class)
                    .accept(
                            scenario.equals("old-canonical")
                                    ? first.event()
                                    : withStorageVersion(first, "late-put"));
            context.getBean(JobService.class).applyStatus(first.status());
            promoteStorage(first);
            assertThat(completionState(first.execution())).isEqualTo("FAILED");
            assertThat(count("output_storage_heads")).isZero();
        } finally {
            versionedStorage(false);
        }
    }

    @Test
    void storageBasesFreezeOnceAtAcceptedHeadAndHeadPromotionIsMonotonic() {
        versionedStorage(true);
        try {
            var heads =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputStorageHeads.class);
            var store =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore
                                    .class);
            var tx = new TransactionTemplate(context.getBean(PlatformTransactionManager.class));
            var first = completionFixture("bases-first", false);
            tx.executeWithoutResult(status -> heads.freeze(first.execution()));
            assertThat(heads.read(first.execution()).getFirst())
                    .containsEntry("storageVersionId", null)
                    .containsEntry("generation", null);
            store.accept(withStorageVersion(first, "first-put"));
            context.getBean(JobService.class).applyStatus(first.status());
            var next = completionFixture("bases-next", false);
            var admission =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputWriteAdmission
                                    .class);
            assertThat(admission.waiting(next.execution()))
                    .isTrue(); // SUCCESS without physical promotion is not a merge base.
            assertThat(
                            jdbc.update(
                                    """
                UPDATE scheduler_outbox_messages SET available_at=now()+interval '30 seconds',
                  dependency_reason='{"code":"OUTPUT_WRITE_WAITING","detail":"test"}'
                WHERE execution_id=?
                """,
                                    next.execution()))
                    .isEqualTo(1);
            promoteStorage(first);
            assertThat(admission.waiting(next.execution())).isFalse();
            admission.wakeNext(first.execution());
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT available_at<=statement_timestamp() FROM scheduler_outbox_messages WHERE execution_id=?",
                                    Boolean.class,
                                    next.execution()))
                    .isTrue();
            tx.executeWithoutResult(status -> heads.freeze(next.execution()));
            assertThat(heads.read(next.execution()).getFirst())
                    .containsEntry("storageVersionId", "first-put");
            tx.executeWithoutResult(status -> heads.freeze(first.execution()));
            assertThat(heads.read(first.execution()).getFirst())
                    .containsEntry("storageVersionId", null);
            store.accept(withStorageVersion(next, "second-put"));
            context.getBean(JobService.class).applyStatus(next.status());
            promoteStorage(next);
            promoteStorage(first);
            assertThat(
                            jdbc.queryForObject(
                                    "SELECT storage_version_id FROM output_storage_heads",
                                    String.class))
                    .isEqualTo("second-put");
            assertThatThrownBy(
                            () -> jdbc.update("UPDATE output_storage_write_bases SET bases='[]'"))
                    .hasMessageContaining("immutable");
            assertThatThrownBy(
                            () ->
                                    jdbc.update(
                                            "UPDATE output_storage_heads SET generation=generation-1"))
                    .hasMessageContaining("must advance");
            assertThatThrownBy(() -> jdbc.update("DELETE FROM output_storage_heads"))
                    .hasMessageContaining("cannot be deleted");
        } finally {
            versionedStorage(false);
        }
    }

    @Test
    void versionedReadyHistoryKeepsFrozenAttemptAfterARefreshWithoutChangingDiscovery() {
        versionedStorage(true);
        try {
            var first =
                    completionFixture("frozen-ready-first", false, target(JobType.SYNC_INDICATORS));
            var store =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore
                                    .class);
            var reader =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness.class);
            var mapper = context.getBean("jsonMapper", JsonMapper.class);
            String work =
                    mapper.readTree(first.event())
                            .get("registrations")
                            .get(0)
                            .get("atomicWorkId")
                            .asText();
            var child =
                    jdbc.queryForMap(
                            "SELECT a.id,a.execution_id FROM atomic_work_attempts a "
                                    + "JOIN atomic_work_dependencies d ON d.attempt_id=a.id "
                                    + "JOIN job_execution_histories e ON e.id=a.execution_id "
                                    + "WHERE d.upstream_attempt_id=? AND e.meta_json->'workExpansion'->>'jobType'='SYNC_INDICATORS'",
                            first.attempt());
            context.getBean(com.omni.platform.modules.scheduler.metadata.OutputCompletionGate.class)
                    .enroll(
                            (UUID) child.get("execution_id"),
                            (UUID) child.get("id"),
                            List.of(
                                    new com.omni.platform.modules.scheduler.metadata
                                            .OutputRegistrationEvent.LogicalOutput(
                                            "indicators",
                                            Map.of(
                                                    "exchange",
                                                    "hose",
                                                    "code",
                                                    "aaa",
                                                    "source",
                                                    "ad_close",
                                                    "timeframe",
                                                    "1d"))),
                            List.of());
            store.accept(withStorageVersion(first, "frozen-first-version"));
            context.getBean(JobService.class).applyStatus(first.status());
            assertThat(reader.read(work, first.attempt())).isEmpty();
            assertThat(count("output_work_ready_history"))
                    .isZero(); // SUCCESS/registration alone is not READY.
            promoteStorage(first);
            var next = completionFixture("frozen-ready-refreshed", false);
            store.accept(
                    withStorageVersion(next, "refreshed-version")
                            .replace("sha256:" + "a".repeat(64), "sha256:" + "c".repeat(64)));
            context.getBean(JobService.class).applyStatus(next.status());
            promoteStorage(next);
            assertThat(reader.read(work).getFirst())
                    .containsEntry("atomicAttemptId", next.attempt().toString());
            var frozen = reader.read(work, first.attempt());
            assertThat(frozen).hasSize(1);
            assertThat(frozen.getFirst()).containsEntry("dataVersion", "sha256:" + "a".repeat(64));
            assertThat(((Map<?, ?>) frozen.getFirst().get("output")).get("storageVersionId"))
                    .isEqualTo("frozen-first-version");
            var ref =
                    com.omni.platform.modules.scheduler.dependencies.DatasetRef.of(
                            "eod", Map.of("exchange", "hose", "code", "aaa"));
            var bound =
                    reader.bind((UUID) child.get("execution_id"), Map.of(ref, "unrelated-latest"));
            assertThat(bound).hasSize(1).containsValue("sha256:" + "a".repeat(64));
            var binding = bound.keySet().iterator().next();
            assertThat(binding.approvedInput(bound.get(binding)))
                    .containsEntry("atomicAttemptId", first.attempt().toString());
            assertThat(reader.read(work, UUID.randomUUID())).isEmpty();
            assertThat(reader.read("work:" + "f".repeat(64), first.attempt())).isEmpty();
            promoteStorage(first);
            assertThat(count("output_work_ready_history")).isEqualTo(2);
            assertThatThrownBy(() -> jdbc.update("DELETE FROM output_work_ready_history"))
                    .hasMessageContaining("immutable");
            assertThatThrownBy(
                            () ->
                                    jdbc.update(
                                            "UPDATE output_work_ready_history SET promoted_at=CURRENT_TIMESTAMP"))
                    .hasMessageContaining("immutable");
        } finally {
            versionedStorage(false);
        }
    }

    @Test
    void canonicalRefreshDoesNotInventImmutableHistoricalReadiness() {
        var first = completionFixture("canonical-history-first", false);
        var store =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class);
        var reader =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness.class);
        store.accept(first.event());
        context.getBean(JobService.class).applyStatus(first.status());
        promoteStorage(first);
        String work =
                jdbc.queryForObject(
                        "SELECT work_id FROM atomic_work_attempts WHERE id=?",
                        String.class,
                        first.attempt());
        assertThat(reader.read(work, first.attempt())).hasSize(1);
        var next = completionFixture("canonical-history-next", false);
        store.accept(next.event());
        context.getBean(JobService.class).applyStatus(next.status());
        promoteStorage(next);
        assertThat(reader.read(work, first.attempt())).isEmpty();
        assertThat(reader.read(work, next.attempt())).hasSize(1);
        assertThat(count("output_work_ready_history")).isZero();
    }

    @Test
    void readyHistoryFailureRollsBackCompletionAndRetryCommitsEverythingTogether() {
        versionedStorage(true);
        var ready =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputReadinessStore.class);
        org.springframework.test.util.ReflectionTestUtils.setField(ready, "enabled", true);
        try {
            var fixture = completionFixture("history-rollback", false);
            var mapper = context.getBean("jsonMapper", JsonMapper.class);
            var wire = mapper.readTree(unifiedCompletion(fixture, true));
            ((tools.jackson.databind.node.ObjectNode)
                            wire.get("registration")
                                    .get("registrations")
                                    .get(0)
                                    .get("outputs")
                                    .get(0))
                    .put("storageVersionId", "first-version");
            var store =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.WorkerCompletionStore
                                    .class);
            jdbc.execute(
                    "CREATE FUNCTION reject_ready_history_test() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'ready-history-write-failure'; END $$");
            jdbc.execute(
                    "CREATE TRIGGER reject_ready_history_test BEFORE INSERT ON output_work_ready_history FOR EACH ROW EXECUTE FUNCTION reject_ready_history_test()");
            try {
                assertThatThrownBy(() -> store.accept(wire.toString()))
                        .hasMessageContaining("ready-history-write-failure");
                assertThat(count("output_registrations")).isZero();
                assertThat(count("output_work_ready_history")).isZero();
                assertThat(count("output_storage_heads")).isZero();
                assertThat(count("output_work_ready")).isZero();
                assertThat(completionState(fixture.execution())).isIn("PENDING", "RUNNING");
            } finally {
                jdbc.execute("DROP TRIGGER reject_ready_history_test ON output_work_ready_history");
                jdbc.execute("DROP FUNCTION reject_ready_history_test()");
            }
            store.accept(wire.toString());
            assertThat(count("output_work_ready_history")).isEqualTo(1);
            assertThat(count("output_storage_heads")).isEqualTo(1);
            assertThat(completionState(fixture.execution())).isEqualTo("SUCCESS");
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(ready, "enabled", false);
            versionedStorage(false);
        }
    }

    @Test
    void physicalBaselineIsFencedImmutableAndDoesNotInventWorkReadiness() {
        var fixture = completionFixture("physical-baseline", false);
        context.getBean(com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class)
                .accept(fixture.event());
        context.getBean(JobService.class).applyStatus(fixture.status());
        promoteStorage(fixture);
        var service =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputBackfillService.class);
        var api =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputBackfillController
                                .class);
        long fence = service.begin();
        long revision =
                jdbc.queryForObject(
                        "SELECT revision FROM output_ready_revision WHERE id=1", Long.class);
        var request =
                new java.util.LinkedHashMap<String, Object>(
                        Map.of(
                                "fence",
                                fence,
                                "revision",
                                revision,
                                "dataset",
                                "eod",
                                "partition",
                                Map.of("exchange", "hose", "code", "aaa"),
                                "storageVersionId",
                                "historical-clone",
                                "checksum",
                                "sha256:" + "d".repeat(64),
                                "totalBytes",
                                128));
        var json = context.getBean("jsonMapper", JsonMapper.class);
        int ready = count("output_work_ready");
        request.put("revision", revision + 1);
        assertThatThrownBy(() -> api.pinStorage(json.writeValueAsString(request)))
                .hasMessageContaining("READY changed");
        request.put("revision", revision);
        assertThat(api.pinStorage(json.writeValueAsString(request)))
                .containsEntry("revision", revision + 1);
        assertThat(count("output_work_ready")).isEqualTo(ready);
        request.put("revision", revision + 1);
        assertThat(api.pinStorage(json.writeValueAsString(request)))
                .containsEntry("revision", revision + 1);
        request.put("storageVersionId", "other-clone");
        assertThatThrownBy(() -> api.pinStorage(json.writeValueAsString(request)))
                .hasMessageContaining("immutable");
        var heads =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputStorageHeads.class);
        long generation =
                jdbc.queryForObject(
                        "SELECT generation FROM output_completion_contracts WHERE execution_id=?",
                        Long.class,
                        fixture.execution());
        assertThat(
                        heads.coordinate(
                                "eod", Map.of("exchange", "hose", "code", "aaa"), generation, null))
                .isEqualTo("historical-clone");
        assertThat(
                        heads.coordinate(
                                "eod",
                                Map.of("exchange", "hose", "code", "aaa"),
                                generation + 1,
                                null))
                .isNull();
    }

    @ParameterizedTest
    @ValueSource(
            strings = {
                "fence",
                "dataset",
                "partition",
                "upper",
                "null-value",
                "version-empty",
                "version-null",
                "version-space",
                "version-long",
                "checksum",
                "bytes",
                "fraction",
                "unknown",
                "oversize"
            })
    void invalidPhysicalBaselineCannotCreateAStorageHead(String scenario) {
        var api =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputBackfillController
                                .class);
        long fence = api.fence().get("fence");
        long revision =
                jdbc.queryForObject(
                        "SELECT revision FROM output_ready_revision WHERE id=1", Long.class);
        var request =
                new java.util.LinkedHashMap<String, Object>(
                        Map.of(
                                "fence",
                                fence,
                                "revision",
                                revision,
                                "dataset",
                                "eod",
                                "partition",
                                Map.of("exchange", "hose", "code", "aaa"),
                                "storageVersionId",
                                "clone",
                                "checksum",
                                "sha256:" + "d".repeat(64),
                                "totalBytes",
                                128));
        switch (scenario) {
            case "fence" -> request.put("fence", fence + 1);
            case "dataset" -> request.put("dataset", "unsupported");
            case "partition" -> request.put("partition", Map.of("exchange", "hose"));
            case "upper" -> request.put("partition", Map.of("exchange", "HOSE", "code", "aaa"));
            case "null-value" -> {
                var partition = new java.util.HashMap<String, String>();
                partition.put("exchange", null);
                request.put("partition", partition);
            }
            case "version-empty" -> request.put("storageVersionId", "");
            case "version-null" -> request.put("storageVersionId", "null");
            case "version-space" -> request.put("storageVersionId", "two versions");
            case "version-long" -> request.put("storageVersionId", "x".repeat(1025));
            case "checksum" -> request.put("checksum", "not-a-checksum");
            case "bytes" -> request.put("totalBytes", 0);
            case "fraction" -> request.put("revision", 0.5);
            case "unknown" -> request.put("unknown", true);
        }
        String payload =
                scenario.equals("oversize")
                        ? "x".repeat(16385)
                        : context.getBean("jsonMapper", JsonMapper.class)
                                .writeValueAsString(request);
        assertThatThrownBy(() -> api.pinStorage(payload)).isInstanceOf(RuntimeException.class);
        assertThat(count("output_storage_heads")).isZero();
    }

    @Test
    void strictReadersRejectUnpinnedProofsAndUseOnlyTheImmutableBaselineForLegacyWork() {
        var fixture = completionFixture("strict-legacy-proof", false);
        context.getBean(com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class)
                .accept(fixture.event());
        context.getBean(JobService.class).applyStatus(fixture.status());
        promoteStorage(fixture);
        var json = context.getBean("jsonMapper", JsonMapper.class);
        String work =
                json.readTree(fixture.event())
                        .get("registrations")
                        .get(0)
                        .get("atomicWorkId")
                        .asText();
        var reader =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness.class);
        var provider =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputReadinessProvider.class);
        org.springframework.test.util.ReflectionTestUtils.setField(
                reader, "versionedStorage", true);
        context.getEnvironment()
                .getPropertySources()
                .addFirst(
                        new MapPropertySource(
                                "strict-storage-test",
                                Map.of("app.output-registration.versioned-storage-enabled", true)));
        try {
            assertThatThrownBy(() -> reader.read(work))
                    .hasMessageContaining("STORAGE_BASELINE_REQUIRED");
            assertThatThrownBy(() -> provider.page(0, 200, null))
                    .hasMessageContaining("STORAGE_BASELINE_REQUIRED");
            var service =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputBackfillService
                                    .class);
            long fence = service.begin();
            long revision =
                    jdbc.queryForObject(
                            "SELECT revision FROM output_ready_revision WHERE id=1", Long.class);
            service.pinStorage(
                    new com.omni.platform.modules.scheduler.metadata.OutputBackfillService
                            .StorageBaseline(
                            fence,
                            revision,
                            "eod",
                            Map.of("exchange", "hose", "code", "aaa"),
                            "baseline-version",
                            "sha256:" + "d".repeat(64),
                            128));
            assertThat(
                            ((Map<?, ?>) reader.read(work).getFirst().get("output"))
                                    .get("storageVersionId"))
                    .isEqualTo("baseline-version");
            List<Map<String, Object>> items =
                    (List<Map<String, Object>>) provider.page(0, 200, null).get("items");
            assertThat(((Map<?, ?>) items.getFirst().get("manifest")).get("storageVersionId"))
                    .isEqualTo("baseline-version");
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    reader, "versionedStorage", false);
            context.getEnvironment().getPropertySources().remove("strict-storage-test");
        }
    }

    @Test
    void versionedDownstreamWaitsForAnImmutableCoordinateEvenWhenLogicalUpstreamIsReady() {
        var fixture =
                completionFixture("pinned-upstream-guard", false, target(JobType.SYNC_INDICATORS));
        context.getBean(com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore.class)
                .accept(fixture.event());
        context.getBean(JobService.class).applyStatus(fixture.status());
        promoteStorage(fixture);
        var downstream =
                jdbc.queryForMap(
                        "SELECT a.id,a.execution_id FROM atomic_work_attempts a JOIN job_execution_histories e ON e.id=a.execution_id "
                                + "WHERE e.meta_json->'workExpansion'->>'jobType'='SYNC_INDICATORS'");
        versionedStorage(true);
        try {
            context.getBean(com.omni.platform.modules.scheduler.metadata.OutputCompletionGate.class)
                    .enroll(
                            (UUID) downstream.get("execution_id"),
                            (UUID) downstream.get("id"),
                            List.of(
                                    new com.omni.platform.modules.scheduler.metadata
                                            .OutputRegistrationEvent.LogicalOutput(
                                            "indicators",
                                            Map.of(
                                                    "source",
                                                    "ad_close",
                                                    "timeframe",
                                                    "1d",
                                                    "exchange",
                                                    "hose",
                                                    "code",
                                                    "aaa"))),
                            List.of());
            var reader =
                    context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness.class);
            assertThat(reader.bind((UUID) downstream.get("execution_id"), Map.of())).isNull();
            // Seed a previously approved physical baseline in this disposable fixture.
            // The real endpoint deliberately refuses to pin while downstream is pending.
            long generation =
                    jdbc.queryForObject(
                            "SELECT max(generation) FROM output_completion_contracts", Long.class);
            jdbc.update(
                    "INSERT INTO output_storage_heads(dataset,partition_values,storage_version_id,generation,baseline_version_id,baseline_generation,baseline_checksum,baseline_total_bytes) "
                            + "VALUES ('eod','{\"exchange\":\"hose\",\"code\":\"aaa\"}','pinned-history',?,'pinned-history',?,? ,128)",
                    generation,
                    generation,
                    "sha256:" + "d".repeat(64));
            assertThat(reader.bind((UUID) downstream.get("execution_id"), Map.of())).hasSize(1);
        } finally {
            versionedStorage(false);
        }
    }

    @Test
    void physicalPinRoutesLegacyWholeFileBaselineToItsCanonicalVersionWithoutInventingWork() {
        var fixture = completionFixture("legacy-physical-route", false);
        jdbc.update(
                "UPDATE job_execution_histories SET status='FAILED' WHERE id=?",
                fixture.execution());
        var json = context.getBean("jsonMapper", JsonMapper.class);
        var output =
                (tools.jackson.databind.node.ObjectNode)
                        json.readTree(fixture.event())
                                .get("registrations")
                                .get(0)
                                .get("outputs")
                                .get(0)
                                .deepCopy();
        output.remove("workScope");
        var service =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputBackfillService.class);
        long fence = service.begin();
        service.commit(
                new com.omni.platform.modules.scheduler.metadata.OutputBackfillService.Baseline(
                        fence,
                        UUID.randomUUID(),
                        json.treeToValue(
                                output,
                                com.omni.platform.modules.scheduler.metadata.OutputRegistrationEvent
                                        .Output.class)));
        long revision =
                jdbc.queryForObject(
                        "SELECT revision FROM output_ready_revision WHERE id=1", Long.class);
        service.pinStorage(
                new com.omni.platform.modules.scheduler.metadata.OutputBackfillService
                        .StorageBaseline(
                        fence,
                        revision,
                        "eod",
                        Map.of("exchange", "hose", "code", "aaa"),
                        "legacy-canonical-version",
                        "sha256:" + "d".repeat(64),
                        128));
        List<Map<String, Object>> items =
                (List<Map<String, Object>>)
                        context.getBean(
                                        com.omni.platform.modules.scheduler.metadata
                                                .OutputReadinessProvider.class)
                                .page(0, 200, null)
                                .get("items");
        var manifest = (Map<?, ?>) items.getFirst().get("manifest");
        assertThat(manifest.get("path")).isEqualTo("eod/hose/aaa.parquet");
        assertThat(manifest.get("canonicalPath")).isEqualTo(manifest.get("path"));
        assertThat(manifest.get("storageVersionId")).isEqualTo("legacy-canonical-version");
        assertThat(manifest.get("sourceExecutionId")).isNull();
        assertThat(count("output_work_ready")).isZero();
    }

    @Test
    void disablingVersionedFlagCannotEnrollMutableWritesOverAnAcceptedPhysicalHead() {
        var declarations =
                context.getBean(
                        com.omni.platform.modules.scheduler.metadata.OutputDeclarations.class);
        boolean original = declarations.enabled();
        versionedStorage(true);
        try {
            var fixture = completionFixture("storage-floor-first", false);
            context.getBean(
                            com.omni.platform.modules.scheduler.metadata.OutputRegistrationStore
                                    .class)
                    .accept(withStorageVersion(fixture, "accepted-version"));
            context.getBean(JobService.class).applyStatus(fixture.status());
            promoteStorage(fixture);
            int contracts = count("output_completion_contracts"),
                    attempts = count("atomic_work_attempts"),
                    outbox = count("scheduler_outbox_messages");
            versionedStorage(false);
            org.springframework.test.util.ReflectionTestUtils.setField(
                    declarations, "enabled", true);
            assertThatThrownBy(
                            () ->
                                    prepare(
                                            target(JobType.SYNC_STOCK_PRICE),
                                            "unsafe-storage-downgrade"))
                    .hasMessageContaining("CANONICAL_WORK_ON_VERSIONED_PARTITION");
            assertThat(count("output_completion_contracts")).isEqualTo(contracts);
            assertThat(count("atomic_work_attempts")).isEqualTo(attempts);
            assertThat(count("scheduler_outbox_messages")).isEqualTo(outbox);
        } finally {
            org.springframework.test.util.ReflectionTestUtils.setField(
                    declarations, "enabled", original);
            versionedStorage(false);
        }
    }
}

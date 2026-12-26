package com.omni.platform.modules.scheduler.work;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.time.DayOfWeek;
import java.time.Instant;
import java.time.LocalDate;
import java.time.YearMonth;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.springframework.core.io.ClassPathResource;
import org.springframework.dao.DataAccessException;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import com.omni.platform.modules.scheduler.entities.JobDefinition;
import com.omni.platform.modules.scheduler.entities.JobDefinition.JobType;
import com.omni.platform.modules.scheduler.expansion.WorkExpansion;
import com.omni.platform.modules.scheduler.messaging.ExpandedJobMessage;
import com.omni.platform.modules.scheduler.producers.JobProducerRegistry;
import com.omni.platform.modules.scheduler.repositories.JobDefinitionRepository;

import tools.jackson.databind.json.JsonMapper;

/** Resolves calendar work through the same producer preview used by graph admission. */
@Service
public class BackfillCalendarReader {
    private static final int DETAIL_LIMIT = 40;
    private static final int MAX_EXPECTED = 100_000;
    private static final String COVERAGE_SQL = sql("calendar-coverage.sql");
    private static final String ATTEMPTS_SQL = sql("calendar-attempts.sql");

    public record Day(
            LocalDate day,
            int expected,
            int ready,
            int preferExisting,
            int refreshed,
            int mixed,
            int unknown,
            int running) {}

    public record Coverage(
            Instant snapshotAt,
            boolean snapshotStale,
            Instant observedAt,
            LocalDate today,
            List<Day> days,
            List<SectorCoverage> sectors,
            List<LocalDate> marketClosures) {}

    public record SectorCoverage(String code, List<Day> days) {}

    private record CoverageRow(String sector, Day day) {}

    public record Attempt(
            UUID attemptId,
            String workKey,
            String jobType,
            String service,
            String stage,
            String upstreamJobType,
            Instant since,
            UUID requestId) {}

    public record DayDetail(
            List<Attempt> attempts,
            boolean truncated,
            List<String> missingSymbols,
            boolean missingTruncated) {}

    private record Symbol(String key, LocalDate listedOn, String sector) {}

    private record Expected(String day, String work_id, String work_key, String sector) {}

    private record Snapshot(Instant capturedAt, boolean stale) {}

    private record Filter(
            YearMonth month,
            JobType goal,
            int level,
            List<String> codes,
            UUID targetDefinitionId,
            String systemGroupId) {}

    private final JdbcTemplate jdbc;
    private final JobDefinitionRepository definitions;
    private final JobProducerRegistry producers;
    private final JsonMapper json;

    public BackfillCalendarReader(
            JdbcTemplate jdbc,
            JobDefinitionRepository definitions,
            JobProducerRegistry producers,
            JsonMapper json) {
        this.jdbc = jdbc;
        this.definitions = definitions;
        this.producers = producers;
        this.json = json;
    }

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ, timeout = 10)
    public Coverage coverage(
            String month, String goal, int level, List<String> codes, UUID targetDefinitionId) {
        return coverage(month, goal, level, codes, targetDefinitionId, false);
    }

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ, timeout = 10)
    public Coverage coverage(
            String month,
            String goal,
            int level,
            List<String> codes,
            UUID targetDefinitionId,
            boolean bySector) {
        return coverage(month, goal, level, codes, targetDefinitionId, bySector, null);
    }

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ, timeout = 10)
    public Coverage coverage(
            String month,
            String goal,
            int level,
            List<String> codes,
            UUID targetDefinitionId,
            boolean bySector,
            String systemGroupId) {
        Filter filter = filter(month, goal, level, codes, targetDefinitionId, systemGroupId);
        Instant observed = Instant.now();
        LocalDate today = observed.atZone(WorkExpansion.ZONE).toLocalDate();
        try {
            jdbc.execute("SET LOCAL lock_timeout = '500ms'");
            Snapshot snapshot =
                    jdbc
                            .query(
                                    """
                            SELECT snapshot.captured_at,
                                   snapshot.ready_revision IS DISTINCT FROM source.revision AS stale
                            FROM backfill_calendar.snapshot snapshot
                            CROSS JOIN output_ready_revision source
                            WHERE snapshot.singleton AND source.id = 1
                            """,
                                    (rs, unused) ->
                                            new Snapshot(
                                                    rs.getTimestamp("captured_at").toInstant(),
                                                    rs.getBoolean("stale")))
                            .stream()
                            .findFirst()
                            .orElseThrow(
                                    () ->
                                            new ResponseStatusException(
                                                    HttpStatus.SERVICE_UNAVAILABLE,
                                                    "Calendar snapshot has not been initialized"));
            var rows =
                    jdbc.query(
                            COVERAGE_SQL,
                            (rs, unused) ->
                                    new CoverageRow(
                                            rs.getString("sector"),
                                            new Day(
                                                    rs.getObject("day", LocalDate.class),
                                                    rs.getInt("expected"),
                                                    rs.getInt("ready"),
                                                    rs.getInt("prefer_existing"),
                                                    rs.getInt("refreshed"),
                                                    rs.getInt("mixed"),
                                                    rs.getInt("unknown"),
                                                    rs.getInt("running"))),
                            expected(filter, observed, null),
                            bySector && systemGroupId == null);
            var days = new ArrayList<Day>();
            var byCode = new LinkedHashMap<String, List<Day>>();
            for (CoverageRow row : rows) {
                if (row.sector() == null) days.add(row.day());
                else
                    byCode.computeIfAbsent(row.sector(), unused -> new ArrayList<>())
                            .add(row.day());
            }
            var sectors =
                    byCode.entrySet().stream()
                            .map(entry -> new SectorCoverage(entry.getKey(), entry.getValue()))
                            .toList();
            return new Coverage(
                    snapshot.capturedAt(),
                    snapshot.stale(),
                    observed,
                    today,
                    days,
                    sectors,
                    MarketClosures.inMonth(filter.month()));
        } catch (DataAccessException e) {
            throw new ResponseStatusException(
                    HttpStatus.SERVICE_UNAVAILABLE, "Calendar snapshot unavailable", e);
        }
    }

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ, timeout = 10)
    public DayDetail day(
            String month,
            String goal,
            int level,
            List<String> codes,
            UUID targetDefinitionId,
            LocalDate day) {
        return day(month, goal, level, codes, targetDefinitionId, day, false);
    }

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ, timeout = 10)
    public DayDetail day(
            String month,
            String goal,
            int level,
            List<String> codes,
            UUID targetDefinitionId,
            LocalDate day,
            boolean includeMissing) {
        return day(month, goal, level, codes, targetDefinitionId, day, includeMissing, null);
    }

    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ, timeout = 10)
    public DayDetail day(
            String month,
            String goal,
            int level,
            List<String> codes,
            UUID targetDefinitionId,
            LocalDate day,
            boolean includeMissing,
            String systemGroupId) {
        Filter filter = filter(month, goal, level, codes, targetDefinitionId, systemGroupId);
        if (!filter.month().equals(YearMonth.from(day))) {
            throw new ResponseStatusException(
                    HttpStatus.BAD_REQUEST, "Day is outside the requested month");
        }
        try {
            jdbc.execute("SET LOCAL lock_timeout = '500ms'");
            String expected = expected(filter, Instant.now(), day);
            var attempts =
                    jdbc.query(
                            ATTEMPTS_SQL,
                            (rs, unused) ->
                                    new Attempt(
                                            rs.getObject("attempt_id", UUID.class),
                                            rs.getString("work_key"),
                                            rs.getString("job_type"),
                                            rs.getString("worker"),
                                            rs.getString("stage"),
                                            rs.getString("upstream_job_type"),
                                            rs.getTimestamp("since").toInstant(),
                                            rs.getObject("request_id", UUID.class)),
                            expected);
            var missing =
                    includeMissing
                            ? jdbc.queryForList(
                                    """
                    SELECT target.work_key
                    FROM jsonb_to_recordset(?::jsonb) AS target(work_id text, work_key text)
                    WHERE NOT EXISTS (SELECT 1 FROM backfill_calendar.ready ready
                                      WHERE ready.atomic_work_id = target.work_id)
                    ORDER BY target.work_key
                    LIMIT 41
                    """,
                                    String.class,
                                    expected)
                            : List.<String>of();
            return new DayDetail(
                    attempts.stream().limit(DETAIL_LIMIT).toList(), attempts.size() > DETAIL_LIMIT,
                    missing.stream().limit(DETAIL_LIMIT).toList(), missing.size() > DETAIL_LIMIT);
        } catch (DataAccessException e) {
            throw new ResponseStatusException(
                    HttpStatus.SERVICE_UNAVAILABLE, "Calendar attempts unavailable", e);
        }
    }

    private String expected(Filter filter, Instant observed, LocalDate day) {
        LocalDate today = observed.atZone(WorkExpansion.ZONE).toLocalDate();
        LocalDate from = day == null ? filter.month().atDay(1) : day;
        LocalDate to = day == null ? filter.month().atEndOfMonth() : day;
        List<LocalDate> days =
                from.datesUntil(to.plusDays(1))
                        .filter(
                                d ->
                                        !d.isAfter(today)
                                                && d.getDayOfWeek() != DayOfWeek.SATURDAY
                                                && d.getDayOfWeek() != DayOfWeek.SUNDAY
                                                && !MarketClosures.includes(d))
                        .toList();
        if (days.isEmpty()) return "[]";
        var candidates =
                definitions.findAll().stream()
                        .filter(
                                d ->
                                        d.getJobType() == filter.goal()
                                                && Boolean.TRUE.equals(d.getIsActive())
                                                && d.getCanonicalDefinitionId() == null
                                                && (filter.targetDefinitionId() == null
                                                        || filter.targetDefinitionId()
                                                                .equals(d.getId())))
                        .toList();
        if (candidates.size() != 1) {
            throw new ResponseStatusException(
                    HttpStatus.CONFLICT, "Select an active calendar preset for this goal");
        }
        List<Symbol> symbols = symbols(filter);
        if ((long) symbols.size() * days.size() > MAX_EXPECTED) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Select fewer sectors");
        }
        var messages = preview(candidates.getFirst(), filter, observed, days.getFirst(), symbols);
        Map<String, ExpandedJobMessage> bySymbol = new HashMap<>();
        for (var message : messages) {
            if (bySymbol.putIfAbsent(message.workKey(), message) != null) {
                throw new ResponseStatusException(
                        HttpStatus.CONFLICT,
                        "Calendar goal expands multiple variants for one symbol");
            }
        }
        var rows = new ArrayList<Expected>();
        for (Symbol symbol : symbols) {
            var message = bySymbol.get(symbol.key());
            for (LocalDate date : days) {
                if (!SystemBackfillGroup.isListedOn(symbol.listedOn(), date)) continue;
                if (message == null) {
                    throw new ResponseStatusException(
                            HttpStatus.CONFLICT,
                            "Calendar scope exceeds the active goal definition");
                }
                rows.add(
                        new Expected(
                                date.toString(),
                                WorkExpansion.identity(
                                        filter.goal(),
                                        message.workType(),
                                        symbol.key(),
                                        date,
                                        message.parameters()),
                                symbol.key(),
                                symbol.sector()));
            }
        }
        return json.writeValueAsString(rows);
    }

    private List<Symbol> symbols(Filter filter) {
        if (filter.systemGroupId() != null) {
            try {
                return SystemBackfillGroup.resolve(jdbc, filter.systemGroupId()).stream()
                        .map(
                                member ->
                                        new Symbol(
                                                member.key(),
                                                member.listedOn(),
                                                filter.systemGroupId()))
                        .toList();
            } catch (IllegalArgumentException unresolved) {
                throw new ResponseStatusException(
                        HttpStatus.CONFLICT, unresolved.getMessage(), unresolved);
            }
        }
        return jdbc.query(
                """
                SELECT DISTINCT exchange || '-' || code AS symbol_key,
                    meta_json->>? AS sector,
                    CASE WHEN pg_input_is_valid(meta_json->>'listedDate', 'date')
                         AND meta_json->>'listedDate' ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
                         THEN (meta_json->>'listedDate')::date END AS listed_on
                FROM symbols
                WHERE is_active AND meta_json->>? ~ '^[A-Z0-9_-]{1,64}$'
                  AND (? OR meta_json->>? IN (SELECT jsonb_array_elements_text(?::jsonb)))
                """,
                (rs, unused) ->
                        new Symbol(
                                rs.getString("symbol_key"),
                                rs.getObject("listed_on", LocalDate.class),
                                rs.getString("sector")),
                "sectorLv" + filter.level() + "Code",
                "sectorLv" + filter.level() + "Code",
                filter.codes().isEmpty(),
                "sectorLv" + filter.level() + "Code",
                json.writeValueAsString(filter.codes()));
    }

    private List<ExpandedJobMessage> preview(
            JobDefinition definition,
            Filter filter,
            Instant observed,
            LocalDate day,
            List<Symbol> symbols) {
        Map<String, Object> scope = new LinkedHashMap<>();
        scope.put("dateFrom", day.toString());
        scope.put("dateTo", day.toString());
        if (filter.systemGroupId() == null) {
            scope.put("sectorLevel", filter.level());
            scope.put("sectorCodes", filter.codes());
        } else {
            scope.put("symbolKeys", symbols.stream().map(Symbol::key).toList());
        }
        return producers
                .getProducer(filter.goal())
                .previewAtomicWork(definition, scope, observed, jdbc, json);
    }

    private static Filter filter(
            String month,
            String goal,
            int level,
            List<String> codes,
            UUID targetDefinitionId,
            String systemGroupId) {
        List<String> sectors = codes == null ? List.of() : codes;
        if (!month.matches("[0-9]{4}-(0[1-9]|1[0-2])")
                || !List.of("SYNC_INDICATORS", "SYNC_SIGNALS").contains(goal)
                || level < 1
                || level > 4
                || (systemGroupId != null
                        && (!SystemBackfillGroup.TCBS_ID.equals(systemGroupId)
                                || !sectors.isEmpty()))
                || sectors.size() > 100
                || sectors.stream().anyMatch(code -> !code.matches("[A-Z0-9_-]{1,64}"))) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid calendar filters");
        }
        return new Filter(
                YearMonth.parse(month),
                JobType.valueOf(goal),
                level,
                sectors,
                targetDefinitionId,
                systemGroupId);
    }

    private static String sql(String name) {
        try (var input = new ClassPathResource("diagnostics/backfill/" + name).getInputStream()) {
            return new String(input.readAllBytes(), StandardCharsets.UTF_8);
        } catch (IOException e) {
            throw new IllegalStateException("Cannot load " + name, e);
        }
    }
}

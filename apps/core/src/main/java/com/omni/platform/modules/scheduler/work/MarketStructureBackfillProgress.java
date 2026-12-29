package com.omni.platform.modules.scheduler.work;

import java.time.LocalDate;
import java.util.List;
import java.util.Set;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/** Read-only projection for the bounded HOSE ACB pilot. */
@Component
class MarketStructureBackfillProgress {
    private static final Set<String> FAILED = Set.of("FAILED", "ERROR", "BLOCKED");
    private final JdbcTemplate jdbc;
    private final boolean enabled;

    MarketStructureBackfillProgress(
            JdbcTemplate jdbc,
            @Value("${app.scheduler.market-structure.admission-enabled:false}") boolean admission,
            @Value("${app.scheduler.market-structure.dispatch-enabled:false}") boolean dispatch) {
        this.jdbc = jdbc;
        this.enabled = admission && dispatch;
    }

    record Item(LocalDate businessDate, String symbol, UUID eodAttemptId, UUID msAttemptId,
            State state, String reason) {}

    enum State { DISABLED, WAITING, FAILED, READY }

    List<Item> read(UUID requestId) {
        return jdbc.query(
                """
                SELECT (e.meta_json->'workExpansion'->>'businessDate')::date AS business_date,
                       eod.id AS eod_attempt_id, e.status AS eod_status, ms.id AS ms_attempt_id,
                       ms.status AS ms_status, ms.ready AS ms_ready
                FROM atomic_work_requests r
                JOIN atomic_work_request_members m ON m.request_id=r.id
                JOIN atomic_work_attempts eod ON eod.id=m.attempt_id
                JOIN job_execution_histories e ON e.id=eod.execution_id
                LEFT JOIN LATERAL (
                    SELECT a.id, h.status, EXISTS (
                        SELECT 1 FROM output_work_ready_attempt_catalog p
                        WHERE p.atomic_attempt_id=a.id AND p.dataset='market-structure'
                          AND p.partition_values='{"exchange":"hose","code":"acb"}'::jsonb
                          AND p.business_date=(e.meta_json->'workExpansion'->>'businessDate')::date
                          AND p.payload->>'storageVersionId' IS NOT NULL
                    ) AS ready
                    FROM atomic_work_dependencies d
                    JOIN atomic_work_attempts a ON a.id=d.attempt_id AND a.sealed
                    JOIN job_execution_histories h ON h.id=a.execution_id
                    JOIN job_definitions j ON j.id=h.job_id
                    WHERE d.upstream_attempt_id=eod.id AND j.job_type='PRECOMPUTE_MARKET_STRUCTURE'
                      AND h.meta_json->'workExpansion'->>'workKey'='HOSE-ACB'
                      AND h.meta_json->'workExpansion'->>'businessDate'=e.meta_json->'workExpansion'->>'businessDate'
                    ORDER BY a.created_at DESC,a.id DESC LIMIT 1
                ) ms ON true
                WHERE r.id=? AND r.mode='BACKFILL' AND eod.sealed
                  AND e.meta_json->'workExpansion'->>'jobType'='SYNC_STOCK_PRICE'
                  AND e.meta_json->'workExpansion'->>'workKey'='HOSE-ACB'
                ORDER BY business_date,eod.id
                """,
                (row, index) -> item(
                        row.getObject("business_date", LocalDate.class),
                        row.getObject("eod_attempt_id", UUID.class), row.getString("eod_status"),
                        row.getObject("ms_attempt_id", UUID.class), row.getString("ms_status"),
                        row.getBoolean("ms_ready")),
                requestId);
    }

    private Item item(LocalDate day, UUID eod, String eodStatus, UUID ms, String msStatus, boolean ready) {
        if (ready) return new Item(day, "ACB", eod, ms, State.READY, "OUTPUT_READY");
        if (ms != null) return FAILED.contains(msStatus)
                ? new Item(day, "ACB", eod, ms, State.FAILED, "MS_ATTEMPT_FAILED")
                : new Item(day, "ACB", eod, ms, State.WAITING, "MS_OUTPUT_PENDING");
        if (!enabled) return new Item(day, "ACB", eod, null, State.DISABLED, "PILOT_DISABLED");
        if (FAILED.contains(eodStatus)) return new Item(day, "ACB", eod, null, State.FAILED, "EOD_ATTEMPT_FAILED");
        String reason = "SUCCESS".equals(eodStatus) ? "MS_ADMISSION_PENDING" : "EOD_ATTEMPT_PENDING";
        return new Item(day, "ACB", eod, null, State.WAITING, reason);
    }
}

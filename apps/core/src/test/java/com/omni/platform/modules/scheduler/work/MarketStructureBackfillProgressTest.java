package com.omni.platform.modules.scheduler.work;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import java.sql.ResultSet;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.mockito.ArgumentMatchers;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;

class MarketStructureBackfillProgressTest {
    @ParameterizedTest
    @CsvSource({
        "true,true,SUCCESS,SUCCESS,true,READY,OUTPUT_READY",
        "true,true,SUCCESS,SUCCESS,false,WAITING,MS_OUTPUT_PENDING",
        "true,true,SUCCESS,FAILED,false,FAILED,MS_ATTEMPT_FAILED",
        "true,true,SUCCESS,,false,WAITING,MS_ADMISSION_PENDING",
        "true,true,FAILED,,false,FAILED,EOD_ATTEMPT_FAILED",
        "true,true,RUNNING,,false,WAITING,EOD_ATTEMPT_PENDING",
        "true,false,SUCCESS,,false,DISABLED,PILOT_DISABLED",
        "false,false,SUCCESS,SUCCESS,true,READY,OUTPUT_READY"
    })
    void derivesStatusOnlyFromTheExactDatedBackfillAttempt(
            boolean admission, boolean dispatch, String eodStatus, String msStatus,
            boolean ready, MarketStructureBackfillProgress.State state, String reason) throws Exception {
        var jdbc = mock(JdbcTemplate.class);
        var row = mock(ResultSet.class);
        var request = UUID.randomUUID();
        var eod = UUID.randomUUID();
        var ms = msStatus == null ? null : UUID.randomUUID();
        var day = LocalDate.of(2026, 12, 28);
        when(row.getObject("business_date", LocalDate.class)).thenReturn(day);
        when(row.getObject("eod_attempt_id", UUID.class)).thenReturn(eod);
        when(row.getObject("ms_attempt_id", UUID.class)).thenReturn(ms);
        when(row.getString("eod_status")).thenReturn(eodStatus);
        when(row.getString("ms_status")).thenReturn(msStatus);
        when(row.getBoolean("ms_ready")).thenReturn(ready);
        when(jdbc.query(anyString(), ArgumentMatchers.<RowMapper<MarketStructureBackfillProgress.Item>>any(), eq(request)))
                .thenAnswer(call -> {
                    assertThat(call.<String>getArgument(0)).contains(
                            "d.upstream_attempt_id=eod.id",
                            "h.meta_json->'workExpansion'->>'businessDate'=e.meta_json->'workExpansion'->>'businessDate'",
                            "p.atomic_attempt_id=a.id", "r.mode='BACKFILL'");
                    return List.of(call.<RowMapper<MarketStructureBackfillProgress.Item>>getArgument(1).mapRow(row, 0));
                });
        assertThat(new MarketStructureBackfillProgress(jdbc, admission, dispatch).read(request))
                .containsExactly(new MarketStructureBackfillProgress.Item(day, "ACB", eod, ms, state, reason));
    }
}

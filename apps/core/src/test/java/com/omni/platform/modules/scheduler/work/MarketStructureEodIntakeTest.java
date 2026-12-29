package com.omni.platform.modules.scheduler.work;

import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;

import java.time.LocalDate;
import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.jdbc.core.JdbcTemplate;

import com.omni.platform.modules.scheduler.metadata.OutputWorkReadiness;
import com.omni.platform.modules.scheduler.metadata.VersionedEodReady;

import tools.jackson.databind.json.JsonMapper;

class MarketStructureEodIntakeTest {
    private static final String EVIDENCE = """
            {"calendarKnownAt":"2026-08-01T00:00:00Z","vndPerPriceUnit":1000,"adjustmentBasis":"fixture-adjusted-v1"}
            """;
    private final JdbcTemplate jdbc = mock(JdbcTemplate.class);
    private final JsonMapper json = JsonMapper.builder().build();

    @Test
    void refusesPilotActivationWithoutDefinition() {
        assertThatThrownBy(() -> new MarketStructureEodIntake(jdbc,
                mock(OutputWorkReadiness.class), mock(GraphWorkRequestService.class), "", EVIDENCE, json))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("definition-id");
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "",
            "{",
            "null",
            "{\"vndPerPriceUnit\":1000}",
            "{\"calendarKnownAt\":\"bad\",\"vndPerPriceUnit\":1000,\"adjustmentBasis\":\"fixture\"}",
            "{\"calendarKnownAt\":\"2026-08-01T00:00:00Z\",\"vndPerPriceUnit\":0,\"adjustmentBasis\":\"fixture\"}",
            "{\"calendarKnownAt\":\"2026-08-01T00:00:00Z\",\"vndPerPriceUnit\":1.5,\"adjustmentBasis\":\"fixture\"}",
            "{\"calendarKnownAt\":\"2026-08-01T00:00:00Z\",\"vndPerPriceUnit\":2147483648,\"adjustmentBasis\":\"fixture\"}",
            "{\"calendarKnownAt\":\"2026-08-01T00:00:00Z\",\"vndPerPriceUnit\":1000,\"adjustmentBasis\":\" \"}",
            "{\"calendarKnownAt\":\"2026-08-01T00:00:00Z\",\"vndPerPriceUnit\":1000,\"adjustmentBasis\":\"fixture\",\"extra\":1}"
    })
    void refusesPilotActivationWithInvalidEvidence(String evidence) {
        assertThatThrownBy(() -> new MarketStructureEodIntake(jdbc,
                mock(OutputWorkReadiness.class), mock(GraphWorkRequestService.class),
                UUID.randomUUID().toString(), evidence, json))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("input-evidence");
    }

    @Test
    void recordsOnlyPostcommitEvidenceForTheAcbPilot() {
        var intake = new MarketStructureEodIntake(jdbc, mock(OutputWorkReadiness.class),
                mock(GraphWorkRequestService.class), UUID.randomUUID().toString(),
                EVIDENCE, json);
        UUID attempt = UUID.randomUUID();
        var day = LocalDate.of(2026, 12, 25);
        String work = "work:" + "a".repeat(64);
        String version = "sha256:" + "b".repeat(64);
        intake.observe(new VersionedEodReady(work, attempt, day, "hnx", "acb", version));
        intake.observe(new VersionedEodReady(work, attempt, day, "hose", "hpg", version));
        verifyNoInteractions(jdbc);
        intake.observe(new VersionedEodReady(work, attempt, day, "hose", "acb", version));
        verify(jdbc).update(contains("ON CONFLICT DO NOTHING"), eq(attempt));
    }
}

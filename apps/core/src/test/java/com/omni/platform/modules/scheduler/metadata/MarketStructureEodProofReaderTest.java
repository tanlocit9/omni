package com.omni.platform.modules.scheduler.metadata;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.verifyNoMoreInteractions;
import static org.mockito.Mockito.when;

import java.time.LocalDate;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.ProofRef;

class MarketStructureEodProofReaderTest {
    private static final String WORK = "work:" + "a".repeat(64);
    private static final UUID ATTEMPT = UUID.fromString("00000000-0000-0000-0000-000000000001");
    private static final String DATE = "2030-01-04";
    private static final String VERSION = "sha256:" + "b".repeat(64);
    private static final String STORAGE = "exact-immutable-version";

    private final OutputWorkReadiness readiness = mock(OutputWorkReadiness.class);
    private final MarketStructureEodProofReader reader =
            new MarketStructureEodProofReader(readiness);

    @Test
    void readsOnlyTheKnownAttempt() {
        when(readiness.read(WORK, ATTEMPT)).thenReturn(List.of(row(output())));

        assertThat(reader.read(WORK, ATTEMPT))
                .hasValue(
                        new ProofRef(
                                WORK,
                                ATTEMPT,
                                LocalDate.parse(DATE),
                                "hose",
                                "acb",
                                VERSION,
                                STORAGE));
        org.mockito.Mockito.verify(readiness).read(WORK, ATTEMPT);
        verifyNoMoreInteractions(readiness);
    }

    @Test
    void requiresAnExplicitAttemptAndWellFormedWork() {
        assertThat(reader.read(WORK, null)).isEmpty();
        assertThat(reader.read(null, ATTEMPT)).isEmpty();
        assertThat(reader.read("work:latest", ATTEMPT)).isEmpty();
        verifyNoInteractions(readiness);
    }

    @Test
    void failsClosedForMissingImmutableBaseline() {
        when(readiness.read(WORK, ATTEMPT))
                .thenThrow(new ResponseStatusException(HttpStatus.CONFLICT));
        assertThat(reader.read(WORK, ATTEMPT)).isEmpty();
    }

    @Test
    void refusesMissingOrAmbiguousOutputs() {
        var row = row(output());
        when(readiness.read(WORK, ATTEMPT)).thenReturn(List.of(), List.of(row, row));
        assertThat(reader.read(WORK, ATTEMPT)).isEmpty();
        assertThat(reader.read(WORK, ATTEMPT)).isEmpty();
    }

    @ParameterizedTest
    @ValueSource(
            strings = {
                "work",
                "attempt",
                "date",
                "invalid-date",
                "missing-version",
                "dataset",
                "partition",
                "type",
                "version",
                "storage",
                "storage-whitespace",
                "mutable",
                "scope",
                "scope-date",
                "scope-work"
            })
    void refusesMismatchedOrUnusableProof(String fault) {
        var output = new HashMap<>(output());
        var row = new HashMap<>(row(output));
        switch (fault) {
            case "work" -> row.put("atomicWorkId", "work:" + "c".repeat(64));
            case "attempt" -> row.put("atomicAttemptId", UUID.randomUUID().toString());
            case "date" -> output.put("coverageDates", List.of("2030-01-05"));
            case "invalid-date" -> {
                row.put("businessDate", "2030-01-99");
                output.put("coverageDates", List.of("2030-01-99"));
                output.put(
                        "workScope",
                        Map.of(
                                "atomicWorkId",
                                WORK,
                                "rowKeys",
                                List.of(Map.of("date", "2030-01-99"))));
            }
            case "dataset" -> output.put("dataset", "indicators");
            case "missing-version" -> row.remove("dataVersion");
            case "partition" -> output.put("partition", Map.of("exchange", "hose"));
            case "type" -> output.put("partition", Map.of("exchange", "hose", "code", 1));
            case "version" -> output.put("dataVersion", "sha256:" + "c".repeat(64));
            case "storage" -> output.remove("storageVersionId");
            case "storage-whitespace" -> output.put("storageVersionId", " mutable");
            case "mutable" -> output.put("storageVersionId", "null");
            case "scope" -> output.remove("workScope");
            case "scope-date" ->
                    output.put(
                            "workScope",
                            Map.of(
                                    "atomicWorkId",
                                    WORK,
                                    "rowKeys",
                                    List.of(Map.of("date", "2030-01-03"))));
            case "scope-work" ->
                    output.put(
                            "workScope",
                            Map.of(
                                    "atomicWorkId",
                                    "work:" + "c".repeat(64),
                                    "rowKeys",
                                    List.of(Map.of("date", DATE))));
            default -> throw new IllegalArgumentException(fault);
        }
        when(readiness.read(WORK, ATTEMPT)).thenReturn(List.of(row));
        assertThat(reader.read(WORK, ATTEMPT)).isEmpty();
    }

    private static Map<String, Object> row(Map<String, Object> output) {
        return Map.of(
                "atomicWorkId",
                WORK,
                "atomicAttemptId",
                ATTEMPT.toString(),
                "businessDate",
                DATE,
                "dataVersion",
                VERSION,
                "output",
                output);
    }

    private static Map<String, Object> output() {
        return Map.of(
                "dataset",
                "eod",
                "partition",
                Map.of("exchange", "hose", "code", "acb"),
                "dataVersion",
                VERSION,
                "storageVersionId",
                STORAGE,
                "coverageDates",
                List.of(DATE),
                "workScope",
                Map.of("atomicWorkId", WORK, "rowKeys", List.of(Map.of("date", DATE))));
    }
}

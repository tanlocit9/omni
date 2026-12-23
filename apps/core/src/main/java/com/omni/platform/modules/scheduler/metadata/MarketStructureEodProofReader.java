package com.omni.platform.modules.scheduler.metadata;

import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.ExactProofReader;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.ProofRef;

/** Adapts an already selected EOD attempt. Selection and cutoff availability are separate. */
public final class MarketStructureEodProofReader implements ExactProofReader {
    private final OutputWorkReadiness readiness;

    public MarketStructureEodProofReader(OutputWorkReadiness readiness) {
        this.readiness = readiness;
    }

    @Override
    public Optional<ProofRef> read(String work, UUID attempt) {
        if (work == null || !work.matches("work:[0-9a-f]{64}") || attempt == null) {
            return Optional.empty();
        }
        List<Map<String, Object>> rows;
        try {
            rows = readiness.read(work, attempt);
        } catch (ResponseStatusException error) {
            if (error.getStatusCode().equals(HttpStatus.CONFLICT)) {
                return Optional.empty();
            }
            throw error;
        }
        // Enrolled EOD work declares one output. Reject ambiguous or mixed output records.
        return rows.size() == 1 ? toProof(rows.getFirst(), work, attempt) : Optional.empty();
    }

    private static Optional<ProofRef> toProof(Map<String, Object> row, String work, UUID attempt) {
        if (!work.equals(row.get("atomicWorkId"))
                || !attempt.toString().equals(row.get("atomicAttemptId"))
                || !(row.get("businessDate") instanceof String date)
                || !(row.get("dataVersion") instanceof String version)
                || !(row.get("output") instanceof Map<?, ?> output)
                || !"eod".equals(output.get("dataset"))
                || !version.equals(output.get("dataVersion"))
                || !List.of(date).equals(output.get("coverageDates"))
                || !(output.get("workScope") instanceof Map<?, ?> scope)
                || !work.equals(scope.get("atomicWorkId"))
                || !List.of(Map.of("date", date)).equals(scope.get("rowKeys"))) {
            return Optional.empty();
        }
        if (!(output.get("partition") instanceof Map<?, ?> partition)
                || !partition.keySet().equals(Set.of("exchange", "code"))
                || !(partition.get("exchange") instanceof String exchange)
                || !(partition.get("code") instanceof String code)
                || !(output.get("storageVersionId") instanceof String storageVersion)
                || storageVersion.length() > 1024
                || !storageVersion.chars().allMatch(value -> value > 32 && value < 127)) {
            return Optional.empty();
        }
        try {
            LocalDate day = LocalDate.parse(date);
            if (day.getYear() < 1 || !day.toString().equals(date)) {
                return Optional.empty();
            }
            return Optional.of(
                    new ProofRef(work, attempt, day, exchange, code, version, storageVersion));
        } catch (DateTimeParseException | IllegalArgumentException error) {
            return Optional.empty();
        }
    }
}

package com.omni.platform.modules.scheduler.metadata;

import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.temporal.ChronoUnit;
import java.util.HashSet;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.UUID;

/** Resolves two independently selected EOD references before enrolling Market Structure work. */
public final class MarketStructureCutoffAdmission {
    private static final ZoneId EXCHANGE_ZONE = ZoneId.of("Asia/Ho_Chi_Minh");

    private MarketStructureCutoffAdmission() {}

    public enum Role {
        CURRENT,
        PRIOR_AS_OF
    }

    public enum SessionState {
        TRADING_WITH_EOD,
        CLOSED
    }

    public record Scope(String instrumentId, String listingId, String exchange, String code) {
        public Scope {
            requireText(instrumentId);
            requireText(listingId);
            if (!segment(exchange) || !segment(code)) {
                throw new IllegalArgumentException("Expected canonical exchange and code");
            }
        }
    }

    public record Window(Role role, Scope scope, Instant cutoff, LocalDate lookbackStart, Instant evidenceCutoff) {
        public Window(Role role, Scope scope, Instant cutoff, LocalDate lookbackStart) {
            this(role, scope, cutoff, lookbackStart, cutoff);
        }

        public Window {
            Objects.requireNonNull(role);
            Objects.requireNonNull(scope);
            Objects.requireNonNull(cutoff);
            Objects.requireNonNull(lookbackStart);
            Objects.requireNonNull(evidenceCutoff);
            if (evidenceCutoff.isBefore(cutoff)) {
                throw new IllegalArgumentException("Evidence cutoff cannot precede the analytical cutoff");
            }
        }

        public LocalDate civilDate() {
            return cutoff.atZone(EXCHANGE_ZONE).toLocalDate();
        }
    }

    public record Request(Window current, Window prior) {
        public Request {
            if (current.role() != Role.CURRENT
                    || prior.role() != Role.PRIOR_AS_OF
                    || !current.scope().equals(prior.scope())
                    || !prior.civilDate().equals(current.civilDate().minusDays(1))
                    || current.lookbackStart().isAfter(current.civilDate())
                    || prior.lookbackStart().isAfter(prior.civilDate())) {
                throw new IllegalArgumentException("Invalid Market Structure cutoff pair");
            }
        }
    }

    public record ProofRef(
            String atomicWorkId,
            UUID atomicAttemptId,
            LocalDate businessDate,
            String exchange,
            String code,
            String dataVersion,
            String storageVersionId) {
        public ProofRef {
            if (atomicWorkId == null
                    || !atomicWorkId.matches("work:[0-9a-f]{64}")
                    || dataVersion == null
                    || !dataVersion.matches("sha256:[0-9a-f]{64}")
                    || !segment(exchange)
                    || !segment(code)) {
                throw new IllegalArgumentException("Invalid exact EOD proof reference");
            }
            requireText(storageVersionId);
            if (storageVersionId.equals("null")) {
                throw new IllegalArgumentException("Missing immutable storage coordinate");
            }
            Objects.requireNonNull(atomicAttemptId);
            Objects.requireNonNull(businessDate);
        }
    }

    public record DatedEvidence(LocalDate date, SessionState state, Instant availableAt) {
        public DatedEvidence {
            Objects.requireNonNull(date);
            Objects.requireNonNull(state);
            Objects.requireNonNull(availableAt);
        }
    }

    /** An authority supplies availability for the selected version and its dated lookback. */
    public record Selection(
            Window window,
            String calendarRevision,
            String listingRevision,
            Instant availableAt,
            ProofRef proof,
            List<DatedEvidence> dates) {
        public Selection {
            Objects.requireNonNull(window);
            requireText(calendarRevision);
            requireText(listingRevision);
            Objects.requireNonNull(availableAt);
            Objects.requireNonNull(proof);
            dates = List.copyOf(dates);
        }
    }

    public record AdmittedInputs(Selection current, Selection prior) {}

    @FunctionalInterface
    public interface SelectionSource {
        Optional<Selection> select(Window window);
    }

    @FunctionalInterface
    public interface ExactProofReader {
        Optional<ProofRef> read(String atomicWorkId, UUID atomicAttemptId);
    }

    public static Optional<AdmittedInputs> resolve(
            Request request, SelectionSource selections, ExactProofReader proofs) {
        return resolveRole(request.current(), selections, proofs)
                .flatMap(
                        current ->
                                resolveRole(request.prior(), selections, proofs)
                                        .map(prior -> new AdmittedInputs(current, prior)));
    }

    private static Optional<Selection> resolveRole(
            Window window, SelectionSource selections, ExactProofReader proofs) {
        return selections
                .select(window)
                .filter(selection -> covers(window, selection))
                .filter(
                        selection -> {
                            ProofRef proof = selection.proof();
                            return proofs.read(proof.atomicWorkId(), proof.atomicAttemptId())
                                    .filter(proof::equals)
                                    .isPresent();
                        });
    }

    private static boolean covers(Window window, Selection selection) {
        LocalDate lastDate = window.civilDate();
        ProofRef proof = selection.proof();
        if (!selection.window().equals(window)
                || selection.availableAt().isAfter(window.evidenceCutoff())
                || !window.scope().exchange().equals(proof.exchange())
                || !window.scope().code().equals(proof.code())
                || selection.dates().size()
                        != ChronoUnit.DAYS.between(window.lookbackStart(), lastDate) + 1) {
            return false;
        }
        var seen = new HashSet<LocalDate>();
        LocalDate lastTrading = null;
        for (DatedEvidence evidence : selection.dates()) {
            LocalDate date = evidence.date();
            if (date.isBefore(window.lookbackStart())
                    || date.isAfter(lastDate)
                    || evidence.availableAt().isAfter(window.evidenceCutoff())
                    || !seen.add(date)) {
                return false;
            }
            if (evidence.state() == SessionState.TRADING_WITH_EOD
                    && (lastTrading == null || date.isAfter(lastTrading))) {
                lastTrading = date;
            }
        }
        return proof.businessDate().equals(lastTrading)
                && (window.role() == Role.PRIOR_AS_OF || lastDate.equals(lastTrading));
    }

    private static boolean segment(String value) {
        return value != null && value.matches("[a-z0-9][a-z0-9._-]{0,127}");
    }

    private static void requireText(String value) {
        if (value == null || value.isBlank()) {
            throw new IllegalArgumentException("Missing Market Structure evidence identity");
        }
    }
}

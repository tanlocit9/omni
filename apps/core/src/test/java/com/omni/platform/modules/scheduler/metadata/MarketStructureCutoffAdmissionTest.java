package com.omni.platform.modules.scheduler.metadata;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;

import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.DatedEvidence;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.ProofRef;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.Request;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.Role;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.Scope;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.Selection;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.SessionState;
import com.omni.platform.modules.scheduler.metadata.MarketStructureCutoffAdmission.Window;

class MarketStructureCutoffAdmissionTest {
    private static final Scope LISTING = new Scope("instrument-1", "listing-1", "hose", "acb");
    private static final LocalDate FRIDAY = LocalDate.of(2030, 1, 4);
    private static final LocalDate MONDAY = FRIDAY.plusDays(3);
    private static final Instant PRIOR_CUTOFF = Instant.parse("2030-01-06T16:59:59Z");
    private static final Instant CURRENT_CUTOFF = Instant.parse("2030-01-07T15:00:00Z");
    private static final Window CURRENT = new Window(Role.CURRENT, LISTING, CURRENT_CUTOFF, FRIDAY);
    private static final Window PRIOR = new Window(Role.PRIOR_AS_OF, LISTING, PRIOR_CUTOFF, FRIDAY);
    private static final Request REQUEST = new Request(CURRENT, PRIOR);
    private static final ProofRef MONDAY_CORRECTED = proof('b', MONDAY);
    private static final ProofRef FRIDAY_PINNED = proof('a', FRIDAY);

    @Test
    void independentlyPinsCurrentCorrectionAndPriorAfterCivilClosures() {
        Selection prior = prior();
        Selection current = current();
        var result =
                MarketStructureCutoffAdmission.resolve(
                        REQUEST,
                        window -> Optional.of(window.role() == Role.CURRENT ? current : prior),
                        (work, attempt) ->
                                Optional.of(
                                        work.equals(MONDAY_CORRECTED.atomicWorkId())
                                                        && attempt.equals(
                                                                MONDAY_CORRECTED.atomicAttemptId())
                                                ? MONDAY_CORRECTED
                                                : FRIDAY_PINNED));

        assertThat(result)
                .hasValueSatisfying(
                        pins -> {
                            assertThat(pins.current().proof()).isEqualTo(MONDAY_CORRECTED);
                            assertThat(pins.prior().proof()).isEqualTo(FRIDAY_PINNED);
                            assertThat(pins.prior().window().civilDate())
                                    .isEqualTo(MONDAY.minusDays(1));
                            assertThat(pins.prior().dates()).hasSize(3);
                        });
    }

    @ParameterizedTest
    @ValueSource(
            strings = {
                "missing",
                "wrong-role",
                "late",
                "late-row",
                "interior-gap",
                "duplicate",
                "before-window",
                "after-cutoff",
                "wrong-date",
                "wrong-exchange",
                "wrong-code"
            })
    void rejectsIncompleteOrIncorrectPriorEvidenceDespiteReadableBytes(String scenario) {
        Selection original = prior();
        List<DatedEvidence> rows = original.dates();
        var faulty =
                switch (scenario) {
                    case "missing" -> Optional.<Selection>empty();
                    case "wrong-role" -> Optional.of(current());
                    case "late" ->
                            Optional.of(selection(PRIOR, FRIDAY_PINNED, CURRENT_CUTOFF, rows));
                    case "late-row" ->
                            Optional.of(
                                    selection(
                                            PRIOR,
                                            FRIDAY_PINNED,
                                            PRIOR_CUTOFF,
                                            List.of(
                                                    rows.get(0),
                                                    rows.get(1),
                                                    evidence(
                                                            FRIDAY.plusDays(2),
                                                            SessionState.CLOSED,
                                                            CURRENT_CUTOFF))));
                    case "interior-gap" ->
                            Optional.of(
                                    selection(
                                            PRIOR,
                                            FRIDAY_PINNED,
                                            PRIOR_CUTOFF,
                                            List.of(rows.get(0), rows.get(2))));
                    case "duplicate" ->
                            Optional.of(
                                    selection(
                                            PRIOR,
                                            FRIDAY_PINNED,
                                            PRIOR_CUTOFF,
                                            List.of(rows.get(0), rows.get(2), rows.get(2))));
                    case "before-window", "after-cutoff" ->
                            Optional.of(
                                    selection(
                                            PRIOR,
                                            FRIDAY_PINNED,
                                            PRIOR_CUTOFF,
                                            List.of(
                                                    rows.get(0),
                                                    rows.get(1),
                                                    evidence(
                                                            scenario.equals("before-window")
                                                                    ? FRIDAY.minusDays(1)
                                                                    : MONDAY,
                                                            SessionState.CLOSED,
                                                            PRIOR_CUTOFF))));
                    case "wrong-date", "wrong-exchange", "wrong-code" ->
                            Optional.of(
                                    selection(
                                            PRIOR,
                                            new ProofRef(
                                                    FRIDAY_PINNED.atomicWorkId(),
                                                    FRIDAY_PINNED.atomicAttemptId(),
                                                    scenario.equals("wrong-date") ? MONDAY : FRIDAY,
                                                    scenario.equals("wrong-exchange")
                                                            ? "hnx"
                                                            : "hose",
                                                    scenario.equals("wrong-code") ? "hpg" : "acb",
                                                    FRIDAY_PINNED.dataVersion(),
                                                    FRIDAY_PINNED.storageVersionId()),
                                            PRIOR_CUTOFF,
                                            rows));
                    default -> throw new IllegalArgumentException(scenario);
                };
        assertThat(
                        MarketStructureCutoffAdmission.resolve(
                                REQUEST,
                                window ->
                                        window.role() == Role.CURRENT
                                                ? Optional.of(current())
                                                : faulty,
                                (work, attempt) ->
                                        Optional.of(
                                                work.equals(MONDAY_CORRECTED.atomicWorkId())
                                                        ? MONDAY_CORRECTED
                                                        : FRIDAY_PINNED)))
                .isEmpty();
    }

    @Test
    void refusesLatestReplacementWhenPriorProofIsUnavailable() {
        assertThat(
                        MarketStructureCutoffAdmission.resolve(
                                REQUEST,
                                window ->
                                        Optional.of(
                                                window.role() == Role.CURRENT
                                                        ? current()
                                                        : prior()),
                                (work, attempt) -> Optional.of(MONDAY_CORRECTED)))
                .isEmpty();
    }

    @Test
    void rejectsPreviousTradingDayWhenPriorCutoffFallsOnSunday() {
        assertThatIllegalArgumentException()
                .isThrownBy(
                        () ->
                                new Request(
                                        CURRENT,
                                        new Window(
                                                Role.PRIOR_AS_OF,
                                                LISTING,
                                                Instant.parse("2030-01-04T15:00:00Z"),
                                                FRIDAY)));
    }

    @ParameterizedTest
    @ValueSource(strings = {"work", "version", "exchange", "code", "storage"})
    void rejectsUnusableProofIdentity(String invalidField) {
        assertThatIllegalArgumentException()
                .isThrownBy(
                        () ->
                                new ProofRef(
                                        invalidField.equals("work")
                                                ? "unknown"
                                                : FRIDAY_PINNED.atomicWorkId(),
                                        FRIDAY_PINNED.atomicAttemptId(),
                                        FRIDAY,
                                        invalidField.equals("exchange") ? "HOSE" : "hose",
                                        invalidField.equals("code") ? "A/C" : "acb",
                                        invalidField.equals("version")
                                                ? "mutable"
                                                : FRIDAY_PINNED.dataVersion(),
                                        invalidField.equals("storage")
                                                ? "null"
                                                : FRIDAY_PINNED.storageVersionId()));
    }

    @Test
    void rejectsCurrentClosureInsteadOfReturningPreviousTradingProof() {
        var datedEvidence = new java.util.ArrayList<>(prior().dates());
        datedEvidence.add(evidence(MONDAY, SessionState.CLOSED, CURRENT_CUTOFF));
        var closed = selection(CURRENT, FRIDAY_PINNED, CURRENT_CUTOFF, datedEvidence);
        assertThat(
                        MarketStructureCutoffAdmission.resolve(
                                REQUEST,
                                window ->
                                        Optional.of(
                                                window.role() == Role.CURRENT ? closed : prior()),
                                (work, attempt) -> Optional.of(FRIDAY_PINNED)))
                .isEmpty();
    }

    private static Selection current() {
        return selection(
                CURRENT,
                MONDAY_CORRECTED,
                CURRENT_CUTOFF,
                List.of(
                        prior().dates().get(0),
                        prior().dates().get(1),
                        prior().dates().get(2),
                        evidence(MONDAY, SessionState.TRADING_WITH_EOD, CURRENT_CUTOFF)));
    }

    private static Selection prior() {
        return selection(
                PRIOR,
                FRIDAY_PINNED,
                PRIOR_CUTOFF,
                List.of(
                        evidence(FRIDAY, SessionState.TRADING_WITH_EOD, PRIOR_CUTOFF),
                        evidence(FRIDAY.plusDays(1), SessionState.CLOSED, PRIOR_CUTOFF),
                        evidence(FRIDAY.plusDays(2), SessionState.CLOSED, PRIOR_CUTOFF)));
    }

    private static Selection selection(
            Window window, ProofRef proof, Instant availableAt, List<DatedEvidence> dates) {
        return new Selection(window, "calendar-v1", "listing-v1", availableAt, proof, dates);
    }

    private static DatedEvidence evidence(LocalDate day, SessionState state, Instant availableAt) {
        return new DatedEvidence(day, state, availableAt);
    }

    private static ProofRef proof(char token, LocalDate day) {
        return new ProofRef(
                "work:" + String.valueOf(token).repeat(64),
                UUID.nameUUIDFromBytes(new byte[] {(byte) token}),
                day,
                "hose",
                "acb",
                "sha256:" + String.valueOf(token).repeat(64),
                "immutable-" + token);
    }
}

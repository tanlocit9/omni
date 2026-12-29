package com.omni.platform.modules.scheduler;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.lang.management.ManagementFactory;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicReference;

import org.junit.jupiter.api.Test;

import com.omni.platform.modules.scheduler.config.SchedulerProperties;
import com.omni.platform.modules.scheduler.dependencies.DependencyDecision;
import com.omni.platform.modules.scheduler.dependencies.DependencyRegistry;
import com.omni.platform.modules.scheduler.dependencies.DependencyRequest;
import com.omni.platform.modules.scheduler.entities.JobDefinition;
import com.omni.platform.modules.scheduler.planning.JobRunDispatchCoordinator;
import com.omni.platform.modules.scheduler.planning.JobRunDispatchPlanner;
import com.omni.platform.modules.scheduler.planning.JobRunDispatchStore;
import com.omni.platform.modules.scheduler.repositories.SchedulerOutboxCandidate;
import com.omni.platform.modules.scheduler.repositories.SchedulerOutboxClaim;
import com.omni.platform.modules.scheduler.services.SchedulerOutboxService;
import com.omni.platform.modules.scheduler.topology.RequiredPathResolver;
import com.omni.platform.shared.infrastructure.kafka.KafkaPublisher;

class SchedulerOutboxDispatcherTest {

    private static final Instant NOW = Instant.parse("2026-08-13T00:00:00Z");

    @Test
    void marketStructureWaitAndPublishTimeoutDoNotHoldTheExistingLane()
            throws Exception {
        var outbox = mock(SchedulerOutboxService.class);
        var store = mock(JobRunDispatchStore.class);
        var dependencies = mock(DependencyRegistry.class);
        var kafka = mock(KafkaPublisher.class);
        var old = candidate("indicators");
        var waiting = candidate("market-waiting");
        var market = candidate("market-publish");
        waiting.jobDefinition().setJobType(JobDefinition.JobType.PRECOMPUTE_MARKET_STRUCTURE);
        market.jobDefinition().setJobType(JobDefinition.JobType.PRECOMPUTE_MARKET_STRUCTURE);
        var oldClaim = claim(old);
        var marketClaim = claim(market);
        when(outbox.findCandidates(NOW, 3)).thenReturn(List.of(old));
        var scope = new RequiredPathResolver.Scope(
                RequiredPathResolver.ScopeType.SYMBOL, "HOSE-ACB", LocalDate.of(2026, 8, 13));
        var selection = new JobRunDispatchPlanner.Selection(UUID.randomUUID(), 0,
                market.jobDefinition().getId(), scope, 1, JobRunDispatchPlanner.Reason.ROOT_STEP);
        when(store.findMarketStructureCandidates(any(), eq(3))).thenReturn(List.of(
                new JobRunDispatchStore.PlannedCandidate(waiting, selection),
                new JobRunDispatchStore.PlannedCandidate(market, selection)));
        when(dependencies.evaluate(any())).thenAnswer(call -> {
            DependencyRequest request = call.getArgument(0);
            return request.outboxMessageId().equals(waiting.messageId())
                    ? DependencyDecision.waiting("EOD_NOT_READY", "waiting", NOW.plusSeconds(30))
                    : DependencyDecision.ready(Map.of());
        });
        when(outbox.claimEligible(eq(old.messageId()), any(), any(), any(), any())).thenReturn(oldClaim);
        when(store.claimMarketStructure(eq(selection), eq(market.messageId()), any(), any(), any(), any()))
                .thenReturn(marketClaim);
        when(outbox.renewForPublish(any(), any(), any())).thenReturn(true);

        var publishingMarket = new CountDownLatch(1);
        var timeoutMarket = new CountDownLatch(1);
        var marketRetried = new CountDownLatch(1);
        var marketThread = new AtomicReference<Thread>();
        doAnswer(call -> {
            marketThread.set(Thread.currentThread());
            publishingMarket.countDown();
            assertThat(timeoutMarket.await(5, TimeUnit.SECONDS)).isTrue();
            throw new IllegalStateException("Kafka timeout fixture");
        }).when(kafka).publishSerializedAndWait(eq("jobs"), eq("market-publish"), any(), any());
        doAnswer(call -> {
            marketRetried.countDown();
            return true;
        }).when(outbox).scheduleRetry(eq(marketClaim), any(), any());

        var dispatcher = new SchedulerOutboxDispatcher(outbox, dependencies, kafka, properties(1),
                new JobRunDispatchCoordinator(store, null, outbox, false, false));
        var marketDispatcher = new MarketStructureDispatcher(dispatcher);
        var oldExecutor = Executors.newSingleThreadExecutor(task -> new Thread(task, "existing-outbox-test"));
        long idleThreads = marketThreads();
        var jvm = ManagementFactory.getThreadMXBean();
        int baseline = jvm.getThreadCount();
        try {
            marketDispatcher.start();
            assertThat(publishingMarket.await(5, TimeUnit.SECONDS)).isTrue();
            long peakThreads = marketThreads();
            assertThat(peakThreads).isEqualTo(idleThreads + 1);

            oldExecutor.submit(() -> dispatcher.dispatchBatch(NOW)).get(2, TimeUnit.SECONDS);
            int concurrentThreads = jvm.getThreadCount();
            long oldThreads = namedThreads("existing-outbox-test");
            assertThat(oldThreads).isEqualTo(1);
            verify(outbox).markDelivered(eq(oldClaim), any());
            verify(outbox).markWaiting(eq(waiting.messageId()), any(), any());
            verify(store, never()).claimMarketStructure(any(), eq(waiting.messageId()), any(), any(), any(), any());
            verify(outbox, never()).claimEligible(eq(market.messageId()), any(), any(), any(), any());

            timeoutMarket.countDown();
            assertThat(marketRetried.await(5, TimeUnit.SECONDS)).isTrue();
            long afterRetry = marketThreads();
            assertThat(afterRetry).isEqualTo(peakThreads);
            marketDispatcher.stop();
            marketThread.get().join(2000);
            assertThat(marketThreads()).isEqualTo(idleThreads);
            System.out.printf(
                    "Dispatcher threads: MS baseline=%d overlap=%d afterRetry=%d stopped=%d, existing=%d, JVM baseline=%d overlap=%d%n",
                    idleThreads, peakThreads, afterRetry, marketThreads(), oldThreads, baseline, concurrentThreads);
        } finally {
            timeoutMarket.countDown();
            oldExecutor.shutdownNow();
            marketDispatcher.stop();
        }
    }

    private long marketThreads() {
        return namedThreads(MarketStructureDispatcher.THREAD_NAME);
    }

    private long namedThreads(String name) {
        return Thread.getAllStackTraces().keySet().stream()
                .filter(thread -> name.equals(thread.getName()))
                .count();
    }

    @Test
    void waitingCandidateDoesNotConsumeAttemptAndReadyCandidateIsPublished() {
        SchedulerOutboxService outbox = mock(SchedulerOutboxService.class);
        DependencyRegistry dependencies = mock(DependencyRegistry.class);
        KafkaPublisher kafka = mock(KafkaPublisher.class);
        var waiting = candidate("waiting");
        var ready = candidate("ready");
        var claim = claim(ready);
        when(outbox.findCandidates(NOW, 6)).thenReturn(List.of(waiting, ready));
        when(dependencies.evaluate(any()))
                .thenReturn(
                        DependencyDecision.waiting(
                                "DEPENDENCY_WAITING", "manifest missing", NOW.plusSeconds(30)),
                        DependencyDecision.ready(Map.of()));
        when(outbox.claimEligible(
                        ready.messageId(), NOW, "core-a", Duration.ofMinutes(2), Map.of()))
                .thenReturn(claim);
        SchedulerOutboxDispatcher dispatcher =
                new SchedulerOutboxDispatcher(
                        outbox, dependencies, kafka, properties(2), legacy(outbox));

        dispatcher.dispatchBatch(NOW);

        verify(outbox).markWaiting(eq(waiting.messageId()), eq(NOW.plusSeconds(30)), any());
        verify(outbox, never()).claimEligible(eq(waiting.messageId()), any(), any(), any(), any());
        verify(kafka).publishSerializedAndWait(eq("jobs"), eq("ready"), any(), any());
        verify(outbox).markDelivered(eq(claim), any());
    }

    @Test
    void terminalDecisionMakesOutboxNonPublishable() {
        SchedulerOutboxService outbox = mock(SchedulerOutboxService.class);
        DependencyRegistry dependencies = mock(DependencyRegistry.class);
        KafkaPublisher kafka = mock(KafkaPublisher.class);
        var blocked = candidate("blocked");
        when(outbox.findCandidates(NOW, 3)).thenReturn(List.of(blocked));
        when(dependencies.evaluate(any()))
                .thenReturn(
                        DependencyDecision.blocked(
                                "DEPENDENCY_INCOMPATIBLE", "schema unsupported"));
        SchedulerOutboxDispatcher dispatcher =
                new SchedulerOutboxDispatcher(
                        outbox, dependencies, kafka, properties(1), legacy(outbox));

        dispatcher.dispatchBatch(NOW);

        verify(outbox).markBlocked(eq(blocked.messageId()), eq(NOW), any());
        verify(outbox, never()).claimEligible(any(), any(), any(), any(), any());
        verify(kafka, never()).publishSerializedAndWait(any(), any(), any(), any());
    }

    @Test
    void batchLimitStopsCandidateEvaluationAndNullClaimIsSkipped() {
        SchedulerOutboxService outbox = mock(SchedulerOutboxService.class);
        DependencyRegistry dependencies = mock(DependencyRegistry.class);
        KafkaPublisher kafka = mock(KafkaPublisher.class);
        var first = candidate("first");
        var second = candidate("second");
        when(outbox.findCandidates(NOW, 3)).thenReturn(List.of(first, second));
        when(dependencies.evaluate(any())).thenReturn(DependencyDecision.ready(Map.of()));
        when(outbox.claimEligible(
                        first.messageId(), NOW, "core-a", Duration.ofMinutes(2), Map.of()))
                .thenReturn(claim(first));
        SchedulerOutboxDispatcher dispatcher =
                new SchedulerOutboxDispatcher(
                        outbox, dependencies, kafka, properties(1), legacy(outbox));

        dispatcher.dispatchBatch(NOW);

        verify(dependencies, org.mockito.Mockito.times(1)).evaluate(any());
        verify(outbox, never()).claimEligible(eq(second.messageId()), any(), any(), any(), any());
    }

    @Test
    void supersededAcknowledgementAndPublishFailureExerciseFencingAndRetrySanitization() {
        SchedulerOutboxService outbox = mock(SchedulerOutboxService.class);
        DependencyRegistry dependencies = mock(DependencyRegistry.class);
        KafkaPublisher kafka = mock(KafkaPublisher.class);
        var stale = candidate("stale");
        var failing = candidate("failing");
        var staleClaim = claim(stale);
        var failingClaim = claim(failing);
        when(outbox.findCandidates(NOW, 6)).thenReturn(List.of(stale, failing));
        when(dependencies.evaluate(any())).thenReturn(DependencyDecision.ready(Map.of()));
        when(outbox.claimEligible(
                        stale.messageId(), NOW, "core-a", Duration.ofMinutes(2), Map.of()))
                .thenReturn(staleClaim);
        when(outbox.claimEligible(
                        failing.messageId(), NOW, "core-a", Duration.ofMinutes(2), Map.of()))
                .thenReturn(failingClaim);
        when(outbox.markDelivered(eq(staleClaim), any())).thenReturn(false);
        doThrow(new RuntimeException("provider\r\nfailed"))
                .when(kafka)
                .publishSerializedAndWait(eq("jobs"), eq("failing"), any(), any());
        SchedulerOutboxDispatcher dispatcher =
                new SchedulerOutboxDispatcher(
                        outbox, dependencies, kafka, properties(2), legacy(outbox));

        dispatcher.dispatchBatch(NOW);

        verify(outbox).markDelivered(eq(staleClaim), any());
        verify(outbox).scheduleRetry(eq(failingClaim), any(), eq("provider failed"));
    }

    @Test
    void nullDependencyReasonAndNullPublishErrorUseCompatibilityFallbacks() {
        SchedulerOutboxService outbox = mock(SchedulerOutboxService.class);
        DependencyRegistry dependencies = mock(DependencyRegistry.class);
        KafkaPublisher kafka = mock(KafkaPublisher.class);
        var waiting = candidate("waiting-null");
        var failing = candidate("failure-null");
        var failingClaim = claim(failing);
        when(outbox.findCandidates(NOW, 6)).thenReturn(List.of(waiting, failing));
        when(dependencies.evaluate(any()))
                .thenReturn(
                        DependencyDecision.waiting(null, null, NOW.plusSeconds(30)),
                        DependencyDecision.ready(Map.of()));
        when(outbox.claimEligible(
                        failing.messageId(), NOW, "core-a", Duration.ofMinutes(2), Map.of()))
                .thenReturn(failingClaim);
        doThrow(new RuntimeException())
                .when(kafka)
                .publishSerializedAndWait(eq("jobs"), eq("failure-null"), any(), any());
        SchedulerOutboxDispatcher dispatcher =
                new SchedulerOutboxDispatcher(
                        outbox, dependencies, kafka, properties(2), legacy(outbox));

        dispatcher.dispatchBatch(NOW);

        verify(outbox)
                .markWaiting(
                        waiting.messageId(),
                        NOW.plusSeconds(30),
                        "{\"code\":\"unknown\",\"detail\":\"unknown\"}");
        verify(outbox).scheduleRetry(eq(failingClaim), any(), eq("unknown"));
    }

    private SchedulerProperties properties(int batchSize) {
        return new SchedulerProperties(
                "core-a", new SchedulerProperties.Claim(Duration.ofMinutes(2), batchSize));
    }

    @Test
    void malformedDependencyDecisionsFailClosedWithoutStarvingReadyCandidate() {
        for (var invalid :
                java.util.Arrays.asList(
                        (DependencyDecision) null,
                        new DependencyDecision(null, "bad", "bad", null, Map.of()),
                        DependencyDecision.waiting("bad", "bad", null))) {
            var outbox = mock(SchedulerOutboxService.class);
            var dependencies = mock(DependencyRegistry.class);
            var kafka = mock(KafkaPublisher.class);
            var poison = candidate("bad");
            var ready = candidate("good");
            var claimed = claim(ready);
            when(outbox.findCandidates(NOW, 6)).thenReturn(List.of(poison, ready));
            when(dependencies.evaluate(any()))
                    .thenReturn(invalid)
                    .thenReturn(DependencyDecision.ready(Map.of()));
            when(outbox.claimEligible(
                            ready.messageId(), NOW, "core-a", Duration.ofMinutes(2), Map.of()))
                    .thenReturn(claimed);
            new SchedulerOutboxDispatcher(
                            outbox, dependencies, kafka, properties(2), legacy(outbox))
                    .dispatchBatch(NOW);
            verify(outbox, never())
                    .claimEligible(eq(poison.messageId()), any(), any(), any(), any());
            verify(outbox).markDelivered(eq(claimed), any());
        }
    }

    @Test
    void dependencyExceptionDefersPoisonAndContinuesToReadyCandidate() {
        var outbox = mock(SchedulerOutboxService.class);
        var dependencies = mock(DependencyRegistry.class);
        var kafka = mock(KafkaPublisher.class);
        var poison = candidate("poison");
        var ready = candidate("ready");
        var claimed = claim(ready);
        when(outbox.findCandidates(NOW, 6)).thenReturn(List.of(poison, ready));
        when(dependencies.evaluate(any()))
                .thenThrow(new IllegalStateException("fixture"))
                .thenReturn(DependencyDecision.ready(Map.of()));
        when(outbox.claimEligible(
                        ready.messageId(), NOW, "core-a", Duration.ofMinutes(2), Map.of()))
                .thenReturn(claimed);
        new SchedulerOutboxDispatcher(outbox, dependencies, kafka, properties(2), legacy(outbox))
                .dispatchBatch(NOW);
        verify(outbox).markWaiting(eq(poison.messageId()), eq(NOW.plusSeconds(30)), any());
        verify(outbox).markDelivered(eq(claimed), any());
    }

    private com.omni.platform.modules.scheduler.planning.JobRunDispatchCoordinator legacy(
            SchedulerOutboxService outbox) {
        when(outbox.renewForPublish(any(), any(), any())).thenReturn(true);
        return new com.omni.platform.modules.scheduler.planning.JobRunDispatchCoordinator(
                null, null, outbox, false, false);
    }

    @Test
    void supersededPublishFenceNeverSendsAndShortLeaseFailsConfiguration() {
        var outbox = mock(SchedulerOutboxService.class);
        var dependencies = mock(DependencyRegistry.class);
        var kafka = mock(KafkaPublisher.class);
        var candidate = candidate("stale");
        var claimed = claim(candidate);
        when(outbox.findCandidates(NOW, 3)).thenReturn(List.of(candidate));
        when(dependencies.evaluate(any())).thenReturn(DependencyDecision.ready(Map.of()));
        when(outbox.claimEligible(
                        candidate.messageId(), NOW, "core-a", Duration.ofMinutes(2), Map.of()))
                .thenReturn(claimed);
        var coordinator = legacy(outbox);
        when(outbox.renewForPublish(any(), any(), any())).thenReturn(false);
        new SchedulerOutboxDispatcher(outbox, dependencies, kafka, properties(1), coordinator)
                .dispatchBatch(NOW);
        verify(kafka, never()).publishSerializedAndWait(any(), any(), any(), any());
        org.assertj.core.api.Assertions.assertThatThrownBy(
                        () ->
                                new SchedulerOutboxDispatcher(
                                        outbox,
                                        dependencies,
                                        kafka,
                                        new SchedulerProperties(
                                                "owner",
                                                new SchedulerProperties.Claim(
                                                        Duration.ofSeconds(15), 1)),
                                        coordinator))
                .hasMessageContaining("must exceed");
    }

    private SchedulerOutboxCandidate candidate(String key) {
        JobDefinition job = new JobDefinition();
        job.setId(UUID.randomUUID());
        job.setJobType(JobDefinition.JobType.SYNC_INDICATORS);
        job.setSource(JobDefinition.DataSource.ANALYZER);
        return new SchedulerOutboxCandidate(
                UUID.randomUUID(),
                UUID.randomUUID(),
                null,
                job,
                "SYMBOL",
                key,
                "2026-08-13",
                Map.of(),
                NOW);
    }

    private SchedulerOutboxClaim claim(SchedulerOutboxCandidate candidate) {
        return new SchedulerOutboxClaim(
                candidate.messageId(),
                UUID.randomUUID(),
                "core-a",
                candidate.executionId(),
                "jobs",
                candidate.workKey(),
                "{}",
                1);
    }
}

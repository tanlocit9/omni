package com.omni.platform.modules.scheduler;

import java.time.Instant;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Component;

import com.omni.platform.modules.scheduler.work.MarketStructureEodIntake;

import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import lombok.extern.slf4j.Slf4j;

/** Drains admitted Market Structure commands on a bounded, independent Platform thread. */
@Component
@ConditionalOnProperty(name = "app.scheduler.market-structure.dispatch-enabled", havingValue = "true")
@Slf4j
class MarketStructureDispatcher {
    static final String THREAD_NAME = "market-structure-outbox";
    private final SchedulerOutboxDispatcher dispatcher;
    @Autowired(required = false) private MarketStructureEodIntake intake;
    private final ScheduledExecutorService executor = Executors.newSingleThreadScheduledExecutor(
            task -> new Thread(task, THREAD_NAME));

    MarketStructureDispatcher(SchedulerOutboxDispatcher dispatcher) {
        this.dispatcher = dispatcher;
    }

    @PostConstruct
    void start() {
        executor.scheduleWithFixedDelay(this::dispatch, 0, 5, TimeUnit.SECONDS);
    }

    private void dispatch() {
        Instant now = Instant.now();
        if (intake != null) {
            try {
                intake.admitOne(now);
            } catch (RuntimeException error) {
                log.error("Market Structure admission tick failed", error);
            }
        }
        try {
            dispatcher.dispatchMarketStructureBatch(now);
        } catch (RuntimeException error) {
            log.error("Market Structure dispatch tick failed", error);
        }
    }

    @PreDestroy
    void stop() {
        executor.shutdownNow();
    }
}

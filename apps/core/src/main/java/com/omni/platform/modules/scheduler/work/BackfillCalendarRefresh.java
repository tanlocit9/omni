package com.omni.platform.modules.scheduler.work;

import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.atomic.AtomicBoolean;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.core.env.Profiles;
import org.springframework.core.task.TaskExecutor;
import org.springframework.dao.DataAccessException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.TransactionException;
import org.springframework.transaction.support.TransactionTemplate;

/** Refreshes the Calendar read model outside Platform's scheduler threads. */
@Component
public class BackfillCalendarRefresh {
    public enum Outcome {
        INITIALIZED,
        REFRESHED,
        CURRENT,
        BUSY
    }

    private static final Logger log = LoggerFactory.getLogger(BackfillCalendarRefresh.class);

    private final JdbcTemplate jdbc;
    private final TransactionTemplate transaction;
    private final TaskExecutor executor;
    private final AtomicBoolean refreshQueued = new AtomicBoolean();

    public BackfillCalendarRefresh(
            JdbcTemplate jdbc,
            PlatformTransactionManager transactionManager,
            @Qualifier("applicationTaskExecutor") TaskExecutor executor) {
        this.jdbc = jdbc;
        this.executor = executor;
        this.transaction = new TransactionTemplate(transactionManager);
        this.transaction.setIsolationLevel(TransactionDefinition.ISOLATION_REPEATABLE_READ);
        this.transaction.setTimeout(65);
    }

    @EventListener(ApplicationReadyEvent.class)
    public void refreshOnDevStartup(ApplicationReadyEvent event) {
        if (event.getApplicationContext()
                .getEnvironment()
                .acceptsProfiles(Profiles.of("dev & !test"))) {
            queueRefresh();
        }
    }

    @Scheduled(
            cron = "#{@environment.matchesProfiles('test') ? '-' : "
                    + "@environment.getProperty('BACKFILL_CALENDAR_REFRESH_CRON', '-')}")
    public void queueRefresh() {
        if (!refreshQueued.compareAndSet(false, true)) {
            return;
        }
        try {
            executor.execute(
                    () -> {
                        try {
                            refresh();
                        } finally {
                            refreshQueued.set(false);
                        }
                    });
        } catch (RejectedExecutionException failure) {
            refreshQueued.set(false);
            log.warn("Backfill Calendar refresh task rejected", failure);
        }
    }

    private void refresh() {
        try {
            Outcome outcome = refreshNow();
            if (outcome == Outcome.REFRESHED || outcome == Outcome.INITIALIZED) {
                log.info("Backfill Calendar snapshot: {}", outcome);
            }
        } catch (DataAccessException | TransactionException failure) {
            log.warn("Backfill Calendar snapshot refresh failed", failure);
        }
    }

    public Outcome refreshNow() {
        return transaction.execute(
                status -> {
                    jdbc.execute("SET LOCAL statement_timeout = '55s'");
                    jdbc.execute("SET LOCAL lock_timeout = '2s'");
                    return Outcome.valueOf(
                            jdbc.queryForObject(
                                    "SELECT backfill_calendar.refresh_snapshot(false)", String.class));
                });
    }
}

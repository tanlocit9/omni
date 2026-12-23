package com.omni.platform.modules.scheduler.work;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.annotation.Profile;
import org.springframework.context.event.EventListener;
import org.springframework.core.task.TaskExecutor;
import org.springframework.dao.DataAccessException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.TransactionException;
import org.springframework.transaction.support.TransactionTemplate;

/** Refreshes the development read model once after Flyway and Platform startup. */
@Component
@Profile("dev & !test")
public class BackfillCalendarDevStartup {
    private static final Logger log = LoggerFactory.getLogger(BackfillCalendarDevStartup.class);

    private final JdbcTemplate jdbc;
    private final TransactionTemplate transaction;
    private final TaskExecutor executor;

    public BackfillCalendarDevStartup(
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
    public void queueRefresh() {
        executor.execute(this::refresh);
    }

    private void refresh() {
        try {
            String outcome =
                    transaction.execute(
                            status -> {
                                jdbc.execute("SET LOCAL statement_timeout = '60s'");
                                jdbc.execute("SET LOCAL lock_timeout = '2s'");
                                return jdbc.queryForObject(
                                        "SELECT backfill_calendar.refresh_snapshot(false)",
                                        String.class);
                            });
            log.info("Backfill Calendar development startup refresh: {}", outcome);
        } catch (DataAccessException | TransactionException failure) {
            log.warn("Backfill Calendar development startup refresh failed", failure);
        }
    }
}

package com.omni.platform.modules.scheduler.work;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import java.util.ArrayDeque;
import java.util.Map;
import java.util.concurrent.RejectedExecutionException;

import org.junit.jupiter.api.Test;
import org.springframework.context.annotation.AnnotationConfigApplicationContext;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.env.MapPropertySource;
import org.springframework.core.task.TaskExecutor;
import org.springframework.dao.QueryTimeoutException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.scheduling.annotation.ScheduledAnnotationBeanPostProcessor;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.SimpleTransactionStatus;

class BackfillCalendarRefreshTest {
    private static final String REFRESH_SQL = "SELECT backfill_calendar.refresh_snapshot(false)";

    @Test
    void coalescesPendingTicksAndRetriesAfterDatabaseFailure() {
        var tasks = new ArrayDeque<Runnable>();
        var jdbc = mock(JdbcTemplate.class);
        var transactions = mock(PlatformTransactionManager.class);
        var failed = new SimpleTransactionStatus();
        var recovered = new SimpleTransactionStatus();
        when(transactions.getTransaction(any())).thenReturn(failed, recovered);
        when(jdbc.queryForObject(REFRESH_SQL, String.class))
                .thenThrow(new QueryTimeoutException("refresh timeout"))
                .thenReturn("REFRESHED");
        var refresh = new BackfillCalendarRefresh(jdbc, transactions, tasks::addLast);

        refresh.queueRefresh();
        refresh.queueRefresh();
        assertThat(tasks).hasSize(1);
        tasks.removeFirst().run();

        refresh.queueRefresh();
        tasks.removeFirst().run();
        verify(transactions).rollback(failed);
        verify(transactions).commit(recovered);
    }

    @Test
    void retriesAfterExecutorRejectsTask() {
        var tasks = new ArrayDeque<Runnable>();
        var executor = mock(TaskExecutor.class);
        doThrow(new RejectedExecutionException("busy"))
                .doAnswer(
                        invocation -> {
                            tasks.addLast(invocation.getArgument(0));
                            return null;
                        })
                .when(executor)
                .execute(any(Runnable.class));
        var refresh =
                new BackfillCalendarRefresh(
                        mock(JdbcTemplate.class),
                        mock(PlatformTransactionManager.class),
                        executor);

        refresh.queueRefresh();
        refresh.queueRefresh();

        assertThat(tasks).hasSize(1);
    }

    @Test
    void registersScheduleInContainerOnlyWhenConfigured() {
        assertThat(scheduledTasks("-")).isZero();
        assertThat(scheduledTasks("0 * * * * *")).isEqualTo(1);
    }

    private int scheduledTasks(String cron) {
        try (var context = new AnnotationConfigApplicationContext()) {
            context.getEnvironment().setActiveProfiles("container");
            context.getEnvironment()
                    .getPropertySources()
                    .addFirst(
                            new MapPropertySource(
                                    "calendar-test", Map.of("BACKFILL_CALENDAR_REFRESH_CRON", cron)));
            context.register(Scheduling.class, BackfillCalendarRefresh.class);
            context.registerBean(JdbcTemplate.class, () -> mock(JdbcTemplate.class));
            context.registerBean(
                    PlatformTransactionManager.class, () -> mock(PlatformTransactionManager.class));
            context.registerBean("applicationTaskExecutor", TaskExecutor.class, () -> Runnable::run);
            context.refresh();
            return context.getBean(ScheduledAnnotationBeanPostProcessor.class)
                    .getScheduledTasks()
                    .size();
        }
    }

    @Configuration(proxyBeanMethods = false)
    @EnableScheduling
    static class Scheduling {}
}

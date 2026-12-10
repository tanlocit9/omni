package com.omni.platform.modules.scheduler.producers;

import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.time.format.DateTimeParseException;
import java.time.temporal.ChronoUnit;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import com.omni.platform.modules.scheduler.constants.JobConfigMapper;
import com.omni.platform.modules.scheduler.constants.SyncStockPriceConfig;
import com.omni.platform.modules.scheduler.entities.JobDefinition.JobType;
import com.omni.platform.modules.scheduler.entities.JobDefinition;
import com.omni.platform.modules.scheduler.entities.JobExecutionHistory;
import com.omni.platform.modules.scheduler.expansion.WorkExpansion;
import com.omni.platform.modules.scheduler.messaging.ExpandedJobMessage;
import com.omni.platform.modules.scheduler.messaging.KafkaMessage;
import com.omni.platform.modules.scheduler.messaging.SymbolJobMessage;
import com.omni.platform.modules.scheduler.repositories.JobExecutionHistoryRepository;
import com.omni.platform.modules.scheduler.repositories.SymbolRepository;
import com.omni.platform.modules.scheduler.repositories.projections.SymbolKeyProjection;
import com.omni.platform.modules.scheduler.runs.JobRunWorkContext;
import com.omni.platform.modules.scheduler.services.JobService;
import com.omni.platform.shared.executions.WorkIdentity;
import com.omni.platform.shared.executions.WorkType;
import com.omni.platform.shared.infrastructure.kafka.KafkaPublisher;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

@Slf4j
@Component
public class SyncStockPriceJobProducer extends JobProducer {

    private final SymbolRepository symbolRepository;
    private final JobExecutionHistoryRepository jobExecutionHistoryRepository;

    @Value("${kafka.topics.topic-sync-stock-prices}")
    private String topic;

    public SyncStockPriceJobProducer(
            JobService jobService,
            KafkaPublisher kafkaPublisher,
            SymbolRepository symbolRepository,
            JobExecutionHistoryRepository jobExecutionHistoryRepository) {

        super(jobService, kafkaPublisher);

        this.symbolRepository = symbolRepository;
        this.jobExecutionHistoryRepository = jobExecutionHistoryRepository;
    }

    @Override
    public JobType getJobType() {
        return JobType.SYNC_STOCK_PRICE;
    }

    @Override
    protected String getTopic() {
        return topic;
    }

    @Override
    protected List<KafkaMessage> buildMessages(
            JobDefinition job, JobExecutionHistory jobExecutionHistory, Instant timestamps) {
        return buildRunMessages(job, jobExecutionHistory, timestamps, null);
    }

    @Override
    protected List<KafkaMessage> buildRunMessages(
            JobDefinition job,
            JobExecutionHistory jobExecutionHistory,
            Instant timestamps,
            JobRunWorkContext context) {
        SyncStockPriceConfig config = JobConfigMapper.toStockPriceConfig(job.getConfigJson());
        List<String> sectorCodes = config.filters().sectorCodes();
        int sectorLevel = config.filters().sectorLevel();

        List<SymbolKeyProjection> symbols =
                WorkExpansion.selectSymbols(
                        job,
                        context != null
                                ? context.symbols(
                                        sectorCodes.isEmpty()
                                                ? null
                                                : sectorCodes.toArray(new String[0]),
                                        sectorLevel)
                                : symbolRepository.findBySectorCodesAndLevel(
                                        sectorCodes.isEmpty()
                                                ? null
                                                : sectorCodes.toArray(new String[0]),
                                        sectorLevel));

        log.info(
                "Syncing {} symbols with sectorCodes: {} at level {}",
                symbols.size(),
                sectorCodes,
                sectorLevel);
        return symbols.stream()
                .map(
                        symbol -> {
                            LocalDate businessDate =
                                    WorkExpansion.workDay(jobExecutionHistory, timestamps);
                            Map<String, Object> metadata = new HashMap<>();
                            if (job.getConfigJson() != null) {
                                metadata.putAll(job.getConfigJson());
                            }

                            JobExecutionHistory childJobExcutionHistory =
                                    createChild(
                                            context,
                                            jobExecutionHistory,
                                            WorkIdentity.of(WorkType.SYMBOL, symbol.symbolKey()),
                                            metadata,
                                            timestamps);

                            return new KafkaMessage(
                                    symbol.symbolKey(),
                                    command(
                                            job,
                                            childJobExcutionHistory.getId(),
                                            jobExecutionHistory.getId(),
                                            symbol.symbolKey(),
                                            businessDate,
                                            metadata));
                        })
                .toList();
    }

    /** Builds a preview for a symbol key already resolved by the reviewed timeline. */
    public ExpandedJobMessage previewHistoricalWork(
            JobDefinition job, String symbolKey, LocalDate day, WorkExpansion.Plan expansion) {
        var effective = WorkExpansion.definition(job, expansion, day);
        var metadata = new HashMap<>(effective.getConfigJson());
        metadata.put("workBusinessDate", day.toString());
        var command =
                command(
                        effective,
                        UUID.randomUUID(),
                        UUID.randomUUID(),
                        symbolKey,
                        day,
                        WorkExpansion.freeze(metadata));
        var parameters = WorkExpansion.parameters(command, expansion.config());
        return new ExpandedJobMessage(
                command,
                getJobType().name(),
                day,
                parameters,
                WorkExpansion.identity(getJobType(), WorkType.SYMBOL, symbolKey, day, parameters));
    }

    private static SymbolJobMessage command(
            JobDefinition job,
            UUID executionId,
            UUID parentId,
            String symbolKey,
            LocalDate day,
            Map<String, Object> metadata) {
        return new SymbolJobMessage(
                job.getId(),
                executionId,
                parentId,
                job.getSource().toString(),
                WorkType.SYMBOL,
                symbolKey,
                symbolKey,
                day.atStartOfDay(WorkExpansion.ZONE).toInstant(),
                day.plusDays(1).atStartOfDay(WorkExpansion.ZONE).toInstant().minusSeconds(1),
                metadata);
    }

    @Override
    protected void postPublish(JobDefinition job, Instant now) {

        log.info("Published sync job [{}] for source [{}]", job.getId(), job.getSource());
    }

    private Instant parseOffset(String offset, String symbolKey) {
        try {
            return Instant.parse(offset);
        } catch (DateTimeParseException instantParseException) {
            try {
                return LocalDate.parse(offset).atStartOfDay().toInstant(ZoneOffset.UTC);
            } catch (DateTimeParseException localDateParseException) {
                log.warn(
                        "Ignoring invalid new_offset [{}] for symbol [{}]",
                        offset,
                        symbolKey,
                        localDateParseException);
                return null;
            }
        }
    }
}

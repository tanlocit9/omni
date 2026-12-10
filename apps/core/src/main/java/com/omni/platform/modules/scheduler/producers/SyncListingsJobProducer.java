package com.omni.platform.modules.scheduler.producers;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import com.omni.platform.modules.scheduler.entities.JobDefinition;
import com.omni.platform.modules.scheduler.entities.JobDefinition.JobType;
import com.omni.platform.modules.scheduler.entities.JobExecutionHistory;
import com.omni.platform.modules.scheduler.messaging.KafkaMessage;
import com.omni.platform.modules.scheduler.repositories.SchedulerClaim;
import com.omni.platform.modules.scheduler.services.JobService;
import com.omni.platform.shared.infrastructure.kafka.KafkaPublisher;

@Component
public class SyncListingsJobProducer extends JobProducer {
    private record Command(int schemaVersion, UUID requestId, UUID executionId) {}

    private final String topic;

    public SyncListingsJobProducer(
            JobService service,
            KafkaPublisher publisher,
            @Value("${kafka.topics.topic-sync-listings}") String topic) {
        super(service, publisher);
        this.topic = topic;
    }

    @Override
    public JobType getJobType() {
        return JobType.SYNC_LISTINGS;
    }

    @Override
    protected String getTopic() {
        return topic;
    }

    @Override
    protected List<KafkaMessage> buildMessages(
            JobDefinition job, JobExecutionHistory execution, Instant now) {
        UUID id = execution.getId();
        return List.of(new KafkaMessage("VSDC", new Command(1, id, id)));
    }

    @Transactional(propagation = Propagation.MANDATORY)
    public UUID enqueue(
            JobDefinition job, SchedulerClaim claim, Instant now, String operator, UUID key) {
        var execution =
                jobService.prepareManualClaimedExecution(
                        job,
                        claim,
                        now,
                        Map.of(),
                        Map.of(
                                "workType",
                                "GLOBAL",
                                "workKey",
                                "VSDC",
                                "requestedBy",
                                operator,
                                "listingRequestKey",
                                key.toString()));
        jobService.enqueueDispatch(execution, getTopic(), buildMessages(job, execution, now), now);
        jobService.releaseClaim(claim);
        return execution.getId();
    }
}

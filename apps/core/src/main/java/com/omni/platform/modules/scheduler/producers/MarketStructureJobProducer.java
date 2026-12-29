package com.omni.platform.modules.scheduler.producers;

import java.time.Instant;
import java.util.List;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import com.omni.platform.modules.scheduler.entities.JobDefinition;
import com.omni.platform.modules.scheduler.entities.JobDefinition.JobType;
import com.omni.platform.modules.scheduler.entities.JobExecutionHistory;
import com.omni.platform.modules.scheduler.messaging.KafkaMessage;
import com.omni.platform.modules.scheduler.services.JobService;
import com.omni.platform.shared.infrastructure.kafka.KafkaPublisher;

@Component
class MarketStructureJobProducer extends JobProducer {
    private final String topic;

    MarketStructureJobProducer(JobService jobs, KafkaPublisher kafka,
            @Value("${TOPIC_PRECOMPUTE_MARKET_STRUCTURE:${kafka.topics.topic-precompute-market-structure:topic-precompute-market-structure}}") String topic) {
        super(jobs, kafka);
        this.topic = topic;
    }

    @Override public JobType getJobType() { return JobType.PRECOMPUTE_MARKET_STRUCTURE; }

    @Override protected String getTopic() { return topic; }

    @Override
    protected List<KafkaMessage> buildMessages(JobDefinition job, JobExecutionHistory execution, Instant now) {
        throw new IllegalStateException("Market Structure requires admitted cutoff evidence");
    }
}

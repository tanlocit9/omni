package com.omni.platform.modules.scheduler.listings;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Event;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Status;
import com.omni.platform.modules.scheduler.listings.ListingObservationMapper.Observation;
import com.omni.platform.shared.infrastructure.kafka.AbstractConsumer;

import lombok.extern.slf4j.Slf4j;
import tools.jackson.core.JacksonException;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;

/** Receives listing observations from Ingestor and reads legacy reviewed batches for replay. */
@Slf4j
@Component
public class ListingConsumer extends AbstractConsumer {
    private static final int MAX_BYTES = 256 * 1024;
    private static final int MAX_EVENTS = 10;

    private record Batch(int schemaVersion, UUID batchId, List<Event> events, UUID syncRequestId) {}

    private record NormalizedBatch(
            int schemaVersion, UUID batchId, List<JsonNode> observations, UUID syncRequestId) {}

    private record Completion(
            int schemaVersion, UUID syncRequestId, int rejectedCount, int publishedCount) {}

    private final ListingTimelineImporter importer;
    private final ListingObservationMapper observations;
    private final JsonMapper json;
    private final JdbcTemplate jdbc;

    @Value("${kafka.topics.topic-import-listings}")
    private String topic;

    public ListingConsumer(
            ApplicationEventPublisher eventPublisher,
            ListingTimelineImporter importer,
            ListingObservationMapper observations,
            JsonMapper json,
            JdbcTemplate jdbc) {
        super(eventPublisher);
        this.importer = importer;
        this.observations = observations;
        this.json = json;
        this.jdbc = jdbc;
    }

    @Override
    protected String topicName() {
        return topic;
    }

    @KafkaListener(
            topics = "${kafka.topics.topic-import-listings}",
            groupId = "platform-reviewed-listing-import-v1",
            containerFactory = "listingImportKafkaListenerContainerFactory")
    public void accept(ConsumerRecord<String, String> record) {
        Batch batch;
        try {
            var envelope = readEnvelope(record.value());
            if (envelope == null || !envelope.isObject())
                throw new IllegalArgumentException("Invalid listing envelope");
            if (envelope.path("schemaVersion").isIntegralNumber()
                    && envelope.path("schemaVersion").asInt() == 3) {
                complete(envelope);
                return;
            }
            batch = decode(envelope);
        } catch (JacksonException | IllegalArgumentException invalid) {
            reject(
                    record,
                    invalid instanceof JacksonException
                            ? "Invalid reviewed listing batch payload"
                            : invalid.getMessage());
            return;
        } catch (RuntimeException failure) {
            publishMessageProcessingFailed(record, failure);
            throw failure;
        }

        try {
            var plan = importer.dryRun(batch.events());
            var unresolved =
                    plan.items().stream()
                            .filter(
                                    item ->
                                            item.status() != Status.APPLICABLE
                                                    && item.status() != Status.DUPLICATE)
                            .map(item -> item.event().eventId() + "=" + item.status())
                            .toList();
            if (!unresolved.isEmpty() && batch.syncRequestId() == null) {
                reject(
                        record,
                        "Reviewed listing batch "
                                + batch.batchId()
                                + " requires review: "
                                + unresolved);
                return;
            }
            if (batch.syncRequestId() != null) {
                var revisions = importer.applyApplicable(plan);
                log.info(
                        "Listing sync {} batch {} stored revisions {} and skipped {}",
                        batch.syncRequestId(),
                        batch.batchId(),
                        revisions,
                        unresolved);
                return;
            }
            log.info(
                    "Applied reviewed listing batch {} at revisions {}",
                    batch.batchId(),
                    importer.apply(plan));
        } catch (RuntimeException failure) {
            publishMessageProcessingFailed(record, failure);
            throw failure;
        }
    }

    private JsonNode readEnvelope(String payload) {
        if (payload == null || payload.getBytes(StandardCharsets.UTF_8).length > MAX_BYTES)
            throw new IllegalArgumentException("Reviewed listing batch exceeds 256 KiB");
        return json.reader().with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).readTree(payload);
    }

    private void complete(JsonNode envelope) {
        var completion =
                json.readerFor(Completion.class)
                        .with(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
                        .<Completion>readValue(envelope);
        if (completion.syncRequestId() == null
                || !envelope.path("publishedCount").canConvertToInt()
                || !envelope.path("rejectedCount").canConvertToInt()
                || completion.publishedCount() < 0
                || completion.rejectedCount() < 0)
            throw new IllegalArgumentException("Invalid listing sync completion");
        boolean empty = completion.publishedCount() == 0;
        jdbc.update(
                """
                UPDATE job_execution_histories e
                SET status=?, started_at=coalesce(e.started_at, e.triggered_at),
                    finished_at=now(), updated_at=now(), error=?
                FROM job_definitions j
                WHERE e.id=? AND e.job_id=j.id AND j.job_type='SYNC_LISTINGS'
                  AND j.source='VSDC' AND e.status IN ('PENDING','RUNNING')
                """,
                empty ? "ERROR" : "SUCCESS",
                empty ? "VSDC returned no valid rows" : null,
                completion.syncRequestId());
        log.info(
                "Listing sync {} finished processing {} published observations ({} rejected by Ingestor)",
                completion.syncRequestId(),
                completion.publishedCount(),
                completion.rejectedCount());
    }

    private Batch decode(JsonNode envelope) {
        if (envelope.path("schemaVersion").isIntegralNumber()
                && envelope.path("schemaVersion").asInt() == 2) {
            var normalized =
                    json.readerFor(NormalizedBatch.class)
                            .with(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
                            .<NormalizedBatch>readValue(envelope);
            validate(normalized.batchId(), normalized.observations());
            var events = new ArrayList<Event>();
            boolean automatic = normalized.syncRequestId() != null;
            for (int index = 0; index < normalized.observations().size(); index++) {
                var row = normalized.observations().get(index);
                try {
                    var observation =
                            json.readerFor(Observation.class)
                                    .with(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
                                    .<Observation>readValue(row);
                    if (automatic
                            && observation != null
                            && observation.kind()
                                    == ListingTimelineImporter.EvidenceKind.EXCHANGE_NOTICE)
                        throw new IllegalArgumentException(
                                "VSDC sync cannot supply exchange session evidence");
                    events.add(
                            automatic
                                    ? observations.toEvent(observation, false)
                                    : observations.toEvent(observation));
                } catch (JacksonException | IllegalArgumentException invalid) {
                    if (!automatic) throw invalid;
                    log.warn(
                            "Listing sync {} batch {} skipped observation at index {} ({})",
                            normalized.syncRequestId(),
                            normalized.batchId(),
                            index,
                            invalid.getClass().getSimpleName());
                }
            }
            return new Batch(2, normalized.batchId(), events, normalized.syncRequestId());
        }
        var batch =
                json.readerFor(Batch.class)
                        .with(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
                        .<Batch>readValue(envelope);
        if (batch == null || batch.schemaVersion() != 1 || batch.syncRequestId() != null)
            throw new IllegalArgumentException("Invalid reviewed listing batch envelope");
        validate(batch.batchId(), batch.events());
        return batch;
    }

    private static void validate(UUID batchId, List<?> records) {
        if (batchId == null
                || records == null
                || records.isEmpty()
                || records.size() > MAX_EVENTS
                || records.stream().anyMatch(java.util.Objects::isNull))
            throw new IllegalArgumentException("Invalid reviewed listing batch envelope");
    }

    private void reject(ConsumerRecord<String, String> record, String reason) {
        log.warn(
                "Reviewed listing batch rejected at {}:{}: {}",
                record.partition(),
                record.offset(),
                reason);
        publishInvalidMessage(record, new IllegalArgumentException(reason));
    }
}

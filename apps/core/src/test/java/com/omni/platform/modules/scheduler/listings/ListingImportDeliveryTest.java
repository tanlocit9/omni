package com.omni.platform.modules.scheduler.listings;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;
import java.util.stream.Stream;

import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.junit.jupiter.api.Test;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.dao.TransientDataAccessResourceException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.kafka.core.DefaultKafkaConsumerFactory;
import org.springframework.kafka.listener.ContainerProperties.AckMode;

import com.omni.platform.shared.infrastructure.kafka.KafkaConsumerConfig;
import com.omni.platform.shared.infrastructure.mapper.JsonMapperConfig;

class ListingImportDeliveryTest {
    private static final String TOPIC = "topic-import-listings";
    private final ApplicationEventPublisher notices = mock(ApplicationEventPublisher.class);
    private final ListingTimelineImporter importer = mock(ListingTimelineImporter.class);
    private final JdbcTemplate jdbc = mock(JdbcTemplate.class);
    private final ListingConsumer consumer =
            new ListingConsumer(
                    notices,
                    importer,
                    mock(ListingObservationMapper.class),
                    new JsonMapperConfig().jsonMapper(),
                    jdbc);

    @Test
    void rejectsInvalidKafkaPayloadsBeforeCheckingTimeline() {
        var batch =
                "{\"schemaVersion\":1,\"batchId\":\"ba720000-0000-4000-8000-000000000001\",\"events\":%s}";
        Stream.of(
                        null,
                        "x".repeat(256 * 1024 + 1),
                        "null",
                        "{",
                        "{\"schemaVersion\":1}",
                        batch.formatted("null"),
                        batch.formatted("[]"),
                        batch.formatted("[null]"),
                        batch.formatted("[" + "null,".repeat(10) + "null]"))
                .forEach(payload -> consumer.accept(record(payload)));
        verifyNoInteractions(importer);
        verify(notices, times(9)).publishEvent(any(Object.class));
    }

    @Test
    void rejectsIncompleteCompletionsAndSettlesAnEmptyFetchAsAnError() {
        String completion =
                """
                {"schemaVersion":3,"syncRequestId":"ba720000-0000-4000-8000-000000000001",%s}
                """;
        Stream.of(
                        "\"rejectedCount\":1",
                        "\"publishedCount\":0",
                        "\"publishedCount\":-1,\"rejectedCount\":0",
                        "\"publishedCount\":0,\"rejectedCount\":-1")
                .forEach(fields -> consumer.accept(record(completion.formatted(fields))));
        verifyNoInteractions(jdbc);
        verify(notices, times(4)).publishEvent(any(Object.class));

        consumer.accept(record(completion.formatted("\"publishedCount\":0,\"rejectedCount\":1")));
        verify(jdbc)
                .update(
                        anyString(),
                        eq("ERROR"),
                        eq("VSDC returned no valid rows"),
                        eq(UUID.fromString("ba720000-0000-4000-8000-000000000001")));
    }

    @Test
    void propagatesTransientDatabaseFailureToKafkaRetry() throws Exception {
        var payload =
                Files.readString(
                        Path.of("../../libs/contracts/fixtures/reviewed-listing-batch-v1.json"));
        var failure = new TransientDataAccessResourceException("Database unavailable");
        when(importer.dryRun(anyList())).thenThrow(failure);
        assertThatThrownBy(() -> consumer.accept(record(payload))).isSameAs(failure);
        verify(notices).publishEvent(any(Object.class));
    }

    @Test
    void acknowledgesEachRecordAndStartsFromEarliestWithoutAutoCommit() {
        var factory =
                new KafkaConsumerConfig()
                        .listingImportKafkaListenerContainerFactory(
                                new DefaultKafkaConsumerFactory<>(java.util.Map.of()));
        var config = factory.getContainerProperties();
        assertThat(config.getAckMode()).isEqualTo(AckMode.RECORD);
        assertThat(config.getKafkaConsumerProperties())
                .containsEntry(ConsumerConfig.ENABLE_AUTO_COMMIT_CONFIG, "false")
                .containsEntry(ConsumerConfig.AUTO_OFFSET_RESET_CONFIG, "earliest")
                .containsEntry(ConsumerConfig.MAX_POLL_RECORDS_CONFIG, "1");
    }

    private static ConsumerRecord<String, String> record(String payload) {
        return new ConsumerRecord<>(TOPIC, 0, 1, "reviewed-listing-timeline", payload);
    }
}

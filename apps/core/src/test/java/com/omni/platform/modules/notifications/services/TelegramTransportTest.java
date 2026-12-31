package com.omni.platform.modules.notifications.services;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withException;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import java.io.IOException;
import java.time.Duration;
import java.time.Instant;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import com.omni.platform.modules.notifications.configs.TelegramNotificationProperties;
import com.omni.platform.modules.notifications.dtos.NotificationChannel;
import com.omni.platform.modules.notifications.dtos.NotificationRequest;
import com.omni.platform.modules.notifications.dtos.NotificationRequest.NotificationKind;
import com.omni.platform.modules.notifications.dtos.NotificationRequest.NotificationSeverity;
import com.omni.platform.modules.notifications.dtos.NotificationRequest.NotificationType;
import com.omni.platform.modules.notifications.services.TelegramTransport.Outcome;
import com.omni.platform.modules.notifications.telegram.TelegramRendering.Registry;

class TelegramTransportTest {

    private static final Instant NOW = Instant.parse("2026-09-19T12:00:00Z");

    @Test
    void classifiesDeliveryWithoutSendingToTheProvider() {
        var builder = RestClient.builder().baseUrl("https://telegram.invalid");
        var server = MockRestServiceServer.bindTo(builder).build();
        String uri = "https://telegram.invalid/botfixture/sendMessage";
        server.expect(requestTo(uri))
                .andRespond(
                        withStatus(HttpStatus.TOO_MANY_REQUESTS)
                                .header(HttpHeaders.RETRY_AFTER, "45"));
        server.expect(requestTo(uri)).andRespond(withStatus(HttpStatus.INTERNAL_SERVER_ERROR));
        server.expect(requestTo(uri)).andRespond(withStatus(HttpStatus.BAD_REQUEST));
        server.expect(requestTo(uri)).andRespond(withException(new IOException("offline")));
        server.expect(requestTo(uri)).andRespond(withSuccess());
        var properties =
                new TelegramNotificationProperties(
                        true,
                        "fixture",
                        "operations",
                        null,
                        "HTML",
                        null,
                        null,
                        0,
                        null,
                        null,
                        null,
                        null);
        var client = new TelegramTransport(properties, builder.build(), new Registry(properties));
        var request =
                new NotificationRequest(
                        NotificationChannel.OPERATIONS,
                        NotificationType.OPERATIONAL,
                        NotificationKind.OPERATIONAL_GENERIC,
                        NotificationSeverity.INFO,
                        "Example",
                        "Body",
                        Map.of(),
                        null);
        var throttled = client.deliver(request);
        assertThat(throttled.outcome()).isEqualTo(Outcome.RETRYABLE);
        assertThat(throttled.retryAfter()).contains(Duration.ofSeconds(45));
        assertThat(client.deliver(request).outcome()).isEqualTo(Outcome.RETRYABLE);
        assertThat(client.deliver(request).outcome()).isEqualTo(Outcome.PERMANENT_FAILURE);
        assertThat(client.deliver(request).errorCategory()).isEqualTo("telegram_transport_failure");
        assertThat(client.deliver(request).outcome()).isEqualTo(Outcome.DELIVERED);
        var missing =
                new NotificationRequest(
                        NotificationChannel.SIGNALS,
                        NotificationType.SIGNAL,
                        NotificationKind.MANUAL_GENERIC,
                        NotificationSeverity.INFO,
                        "Example",
                        "Body",
                        Map.of(),
                        null);
        assertThat(client.deliver(missing).errorCategory()).isEqualTo("telegram_not_configured");
        server.verify();
    }

    @Test
    void parsesRetryAfterDeltaSeconds() {
        HttpHeaders headers = new HttpHeaders();
        headers.set(HttpHeaders.RETRY_AFTER, "45");

        assertThat(transport().parseRetryAfter(headers, NOW)).contains(Duration.ofSeconds(45));
    }

    @Test
    void parsesRetryAfterHttpDateAndClampsPastDates() {
        HttpHeaders future = new HttpHeaders();
        future.set(HttpHeaders.RETRY_AFTER, "Sat, 19 Sep 2026 12:01:30 GMT");
        HttpHeaders past = new HttpHeaders();
        past.set(HttpHeaders.RETRY_AFTER, "Sat, 19 Sep 2026 11:59:00 GMT");

        assertThat(transport().parseRetryAfter(future, NOW)).contains(Duration.ofSeconds(90));
        assertThat(transport().parseRetryAfter(past, NOW)).contains(Duration.ZERO);
    }

    @Test
    void rejectsInvalidRetryAfterWithoutGuessing() {
        HttpHeaders headers = new HttpHeaders();
        headers.set(HttpHeaders.RETRY_AFTER, "later");

        assertThat(transport().parseRetryAfter(headers, NOW)).isEmpty();
        assertThat(transport().parseRetryAfter(null, NOW)).isEmpty();
    }

    private TelegramTransport transport() {
        return new TelegramTransport(null, null, null);
    }
}

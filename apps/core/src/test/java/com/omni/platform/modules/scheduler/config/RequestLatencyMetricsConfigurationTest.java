package com.omni.platform.modules.scheduler.config;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.http.server.observation.ServerRequestObservationContext;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;

import io.micrometer.core.instrument.Timer;
import io.micrometer.core.instrument.distribution.CountAtBucket;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import io.micrometer.observation.Observation;
import io.micrometer.observation.ObservationRegistry;

class RequestLatencyMetricsConfigurationTest {
    @Test
    void recordsOnlyGetRequestListInItsOwnHistogramAlongsideHttpTimers() {
        var meters = new SimpleMeterRegistry();
        try {
            var observations = ObservationRegistry.create();
            observations
                    .observationConfig()
                    .observationHandler(
                            new RequestLatencyMetricsConfiguration().requestListLatency(meters));
            String path = "/api/v1/jobs/atomic-work/requests";
            observe(observations, "POST", path, 200);
            observe(observations, "GET", path + "/some-id", 200);

            Timer latency = meters.get("omni.requests.api.latency").timer();
            assertThat(latency.count()).isZero();
            observe(observations, "GET", path, 200);
            observe(observations, "GET", path, 500);

            assertThat(latency.count()).isEqualTo(2);
            assertThat(latency.takeSnapshot().histogramCounts())
                    .extracting(CountAtBucket::bucket)
                    .contains(5_000_000d, 5_000_000_000d);
            assertThat(meters.timer("http.server.requests").takeSnapshot().histogramCounts())
                    .isEmpty();
        } finally {
            meters.close();
        }
    }

    private static void observe(
            ObservationRegistry registry, String method, String uri, int status) {
        var response = new MockHttpServletResponse();
        var context =
                new ServerRequestObservationContext(
                        new MockHttpServletRequest(method, uri), response);
        Observation observation =
                Observation.start("http.server.requests", () -> context, registry);
        response.setStatus(status);
        observation.stop();
    }
}

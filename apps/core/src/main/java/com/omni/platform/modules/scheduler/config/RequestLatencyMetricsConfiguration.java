package com.omni.platform.modules.scheduler.config;

import java.time.Duration;
import java.util.Arrays;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.server.observation.ServerRequestObservationContext;

import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;
import io.micrometer.observation.Observation;
import io.micrometer.observation.ObservationHandler;

@Configuration(proxyBeanMethods = false)
public class RequestLatencyMetricsConfiguration {
    private static final String REQUEST_LIST = "/api/v1/jobs/atomic-work/requests";
    private static final Duration[] LATENCY_BUCKETS =
            Arrays.stream(new long[] {5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 30000})
                    .mapToObj(Duration::ofMillis)
                    .toArray(Duration[]::new);

    @Bean
    ObservationHandler<ServerRequestObservationContext> requestListLatency(MeterRegistry registry) {
        Timer latency =
                Timer.builder("omni.requests.api.latency")
                        .description("Server latency of the GET Requests list")
                        .serviceLevelObjectives(LATENCY_BUCKETS)
                        .register(registry);
        return new ObservationHandler<>() {
            @Override
            public boolean supportsContext(Observation.Context context) {
                return context instanceof ServerRequestObservationContext;
            }

            @Override
            public void onStart(ServerRequestObservationContext context) {
                var request = context.getCarrier();
                if (request != null
                        && "GET".equals(request.getMethod())
                        && (request.getContextPath() + REQUEST_LIST)
                                .equals(request.getRequestURI())) {
                    context.put(latency, Timer.start(registry));
                }
            }

            @Override
            public void onStop(ServerRequestObservationContext context) {
                Timer.Sample sample = context.get(latency);
                if (sample != null) {
                    sample.stop(latency);
                }
            }
        };
    }
}

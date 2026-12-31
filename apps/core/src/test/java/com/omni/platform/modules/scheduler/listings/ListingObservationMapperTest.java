package com.omni.platform.modules.scheduler.listings;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.springframework.jdbc.core.JdbcTemplate;

import com.omni.platform.modules.scheduler.listings.ListingObservationMapper.Observation;
import com.omni.platform.shared.infrastructure.mapper.JsonMapperConfig;

class ListingObservationMapperTest {
    private final JdbcTemplate jdbc = mock(JdbcTemplate.class);
    private final tools.jackson.databind.json.JsonMapper json = new JsonMapperConfig().jsonMapper();
    private final ListingObservationMapper mapper = new ListingObservationMapper(jdbc, json);

    @ParameterizedTest
    @MethodSource("invalidObservations")
    void sendsUnsupportedOrUnprovenObservationsToReview(String input, String reason) {
        assertThatThrownBy(() -> mapper.toEvent(json.readValue(input, Observation.class)))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining(reason);
    }

    static Stream<Arguments> invalidObservations() {
        return Stream.of(
                Arguments.of("null", "ISIN and ticker"),
                Arguments.of("{}", "ISIN and ticker"),
                Arguments.of(record("DIRECTORY", "\"exchange\":\"OTC\""), "Unsupported exchange"),
                Arguments.of(
                        record("DIRECTORY", "\"exchange\":\"HOSE\""),
                        "observation date and status"),
                Arguments.of(
                        record("DIRECTORY", "\"exchange\":\"HOSE\",\"observedOn\":\"2026-11-27\""),
                        "observation date and status"),
                Arguments.of(
                        record("TRANSFER", "\"fromExchange\":\"HNX\",\"toExchange\":\"HNX\""),
                        "venues must differ"),
                Arguments.of(
                        record("TRANSFER", "\"fromExchange\":\"HNX\",\"toExchange\":\"HOSE\""),
                        "effective date"),
                Arguments.of(
                        record("TRANSFER", "\"lastSessionOn\":\"2026-11-24\""),
                        "require exchange evidence"),
                Arguments.of(
                        record("TRANSFER", "\"firstSessionOn\":\"2026-11-26\""),
                        "require exchange evidence"),
                Arguments.of(
                        record("TRANSFER", "\"noTradeDates\":[\"2026-11-25\"]"),
                        "require exchange evidence"),
                Arguments.of(record("EXCHANGE_NOTICE", "\"noTradeDates\":[null]"), "valid dates"),
                Arguments.of(
                        record(
                                "EXCHANGE_NOTICE",
                                "\"fromExchange\":\"HNX\",\"toExchange\":\"HOSE\",\"lastSessionOn\":\"2026-11-24\",\"firstSessionOn\":\"2026-11-24\""),
                        "First session must follow"),
                Arguments.of(
                        record(
                                "EXCHANGE_NOTICE",
                                "\"fromExchange\":\"HNX\",\"toExchange\":\"HOSE\",\"lastSessionOn\":\"2026-11-24\",\"noTradeDates\":[\"2026-11-24\"]"),
                        "outside the transfer gap"),
                Arguments.of(
                        record(
                                "EXCHANGE_NOTICE",
                                "\"fromExchange\":\"HNX\",\"toExchange\":\"HOSE\",\"firstSessionOn\":\"2026-11-26\",\"noTradeDates\":[\"2026-11-27\"]"),
                        "outside the transfer gap"));
    }

    @Test
    void reusesExistingIdentityAndKeepsInactiveObservationAsEvidence() {
        UUID security = UUID.randomUUID();
        UUID listing = UUID.randomUUID();
        when(jdbc.queryForList(anyString(), eq(UUID.class), eq("VN000000KFX1")))
                .thenReturn(List.of(security));
        when(jdbc.queryForList(anyString(), eq(UUID.class), eq(security), eq("HOSE"), eq("KFX")))
                .thenReturn(List.of(listing));
        String fields = "\"exchange\":\"HOSE\",\"observedOn\":\"2026-11-27\",\"status\":\"ACTIVE\"";
        var active = mapper.toEvent(json.readValue(record("DIRECTORY", fields), Observation.class));
        assertThat(active.securityId()).isEqualTo(security);
        assertThat(active.facts())
                .singleElement()
                .satisfies(
                        fact -> {
                            assertThat(fact.listingId()).isEqualTo(listing);
                            assertThat(fact.endsBefore()).isEqualTo(LocalDate.of(2026, 11, 28));
                        });
        var inactive =
                mapper.toEvent(
                        json.readValue(
                                record("DIRECTORY", fields.replace("ACTIVE", "INACTIVE")),
                                Observation.class));
        assertThat(inactive.securityId()).isEqualTo(security);
        assertThat(inactive.facts()).isEmpty();
    }

    @Test
    void exchangeNoticeReplaysOnlyExplicitDatesAndDeduplicatesInterruptions() {
        String fields =
                """
                "fromExchange":"HNX","toExchange":"HOSE",
                "lastSessionOn":"2026-11-23","firstSessionOn":"2026-11-27",
                "noTradeDates":[%s]
                """;
        String dates = "\"2026-11-26\",\"2026-11-24\",\"2026-11-24\"";
        String normalized = "\"2026-11-24\",\"2026-11-26\"";
        var event =
                mapper.toEvent(
                        json.readValue(
                                record("EXCHANGE_NOTICE", fields.formatted(dates)),
                                Observation.class));
        var replay =
                mapper.toEvent(
                        json.readValue(
                                record("EXCHANGE_NOTICE", fields.formatted(normalized)),
                                Observation.class));

        assertThat(replay).isEqualTo(event);
        var facts = event.facts();
        assertThat(facts).hasSize(4);
        assertThat(facts.get(0).exchange()).isEqualTo("HNX");
        assertThat(facts.get(1).exchange()).isEqualTo("HOSE");
        assertThat(facts.get(0).listingId()).isNotNull().isNotEqualTo(facts.get(1).listingId());
        assertThat(facts.get(1).listingId()).isNotNull();
        assertThat(facts.get(2).listingId()).isNull();
        assertThat(facts.get(3).listingId()).isNull();
        assertThat(facts)
                .extracting(fact -> fact.startsOn().getDayOfMonth())
                .containsExactly(23, 27, 24, 26);
        assertThat(facts)
                .allSatisfy(
                        fact ->
                                assertThat(fact.endsBefore())
                                        .isEqualTo(fact.startsOn().plusDays(1)));
    }

    @Test
    void ambiguousVenueIdentityRejectsAnActiveDirectoryObservation() {
        UUID security = UUID.randomUUID();
        when(jdbc.queryForList(anyString(), eq(UUID.class), eq("VN000000KFX1")))
                .thenReturn(List.of(security));
        when(jdbc.queryForList(anyString(), eq(UUID.class), eq(security), eq("HOSE"), eq("KFX")))
                .thenReturn(List.of(UUID.randomUUID(), UUID.randomUUID()));
        String fields = "\"exchange\":\"HOSE\",\"observedOn\":\"2026-11-27\",\"status\":\"ACTIVE\"";
        var observation = json.readValue(record("DIRECTORY", fields), Observation.class);
        assertThatThrownBy(() -> mapper.toEvent(observation))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("Conflicting listing identity");
    }

    private static String record(String kind, String fields) {
        return "{\"kind\":\""
                + kind
                + "\",\"isin\":\"VN000000KFX1\",\"code\":\"KFX\","
                + fields
                + "}";
    }
}

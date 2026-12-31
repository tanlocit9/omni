package com.omni.platform.modules.scheduler.expansion;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

import org.junit.jupiter.api.Test;

import com.omni.platform.modules.scheduler.entities.JobDefinition;
import com.omni.platform.modules.scheduler.entities.JobDefinition.DataSource;
import com.omni.platform.modules.scheduler.entities.JobDefinition.JobType;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.ConfirmedListing;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.ConfirmedNoTrade;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.Reason;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.Unknown;
import com.omni.platform.modules.scheduler.messaging.ExpandedJobMessage;
import com.omni.platform.modules.scheduler.messaging.SymbolJobMessage;
import com.omni.platform.modules.scheduler.producers.SyncStockPriceJobProducer;
import com.omni.platform.modules.scheduler.repositories.SymbolRepository;

class HistoricalEodPreviewTest {
    private static final LocalDate LAST_HNX = LocalDate.of(2026, 11, 24);
    private static final LocalDate SUSPENDED = LAST_HNX.plusDays(1);
    private static final LocalDate FIRST_HOSE = LAST_HNX.plusDays(2);
    private static final Instant ACCEPTED_AT = Instant.parse("2026-12-08T03:00:00Z");
    private static final long REVISION = 7;

    private final UUID security = UUID.randomUUID();
    private final UUID evidence = UUID.randomUUID();
    private final ListingTimelineResolver listings = mock(ListingTimelineResolver.class);
    private final SymbolRepository symbols = mock(SymbolRepository.class);
    private final HistoricalEodPreview preview =
            new HistoricalEodPreview(
                    listings, new SyncStockPriceJobProducer(null, null, symbols, null));
    private final JobDefinition definition = eod();

    @Test
    void selectsTheVenueForEachDayWithoutCatalogMembership() {
        var from = LAST_HNX.minusDays(1);
        var to = FIRST_HOSE.plusDays(1);
        when(listings.resolve(security, from, REVISION)).thenReturn(listed("HNX", from));
        when(listings.resolve(security, LAST_HNX, REVISION)).thenReturn(listed("HNX", LAST_HNX));
        when(listings.resolve(security, SUSPENDED, REVISION))
                .thenReturn(new ConfirmedNoTrade(evidence, REVISION));
        when(listings.resolve(security, FIRST_HOSE, REVISION))
                .thenReturn(listed("HOSE", FIRST_HOSE));
        when(listings.resolve(security, to, REVISION)).thenReturn(listed("HOSE", to));

        var result = preview.preview(definition, security, REVISION, from, to, ACCEPTED_AT);
        assertThat(result.status()).isEqualTo(HistoricalEodPreview.Status.CANDIDATES);
        assertThat(result.days()).hasSize(5);
        assertThat(result.candidates())
                .extracting(ExpandedJobMessage::businessDate)
                .containsExactly(from, LAST_HNX, FIRST_HOSE, to);
        assertThat(result.candidates())
                .extracting(ExpandedJobMessage::atomicWorkId)
                .doesNotContainNull()
                .doesNotHaveDuplicates();
        assertThat(result.candidates())
                .extracting(ExpandedJobMessage::workKey)
                .containsExactly("HNX-ZXT", "HNX-ZXT", "HOSE-ZXT", "HOSE-ZXT");
        var hose = result.candidates().get(2);
        assertThat(hose.businessDate()).isEqualTo(FIRST_HOSE);
        assertThat(((SymbolJobMessage) hose.command()).fromOffset())
                .isEqualTo(Instant.parse("2026-11-25T17:00:00Z"));
        assertThat(((SymbolJobMessage) hose.command()).toOffset())
                .isEqualTo(Instant.parse("2026-11-26T16:59:59Z"));
        assertThat(
                        preview.preview(definition, security, REVISION, from, to, ACCEPTED_AT)
                                .candidates())
                .extracting(ExpandedJobMessage::atomicWorkId)
                .containsExactlyElementsOf(
                        result.candidates().stream()
                                .map(ExpandedJobMessage::atomicWorkId)
                                .toList());
        verifyNoInteractions(symbols);
    }

    @Test
    void holdsWholeRangeIfOneDayHasOnlyUnconfirmedEvidence() {
        when(listings.resolve(security, LAST_HNX, REVISION)).thenReturn(listed("HNX", LAST_HNX));
        when(listings.resolve(security, SUSPENDED, REVISION))
                .thenReturn(new Unknown(Reason.NO_CONFIRMED_COVERAGE, REVISION));
        var result =
                preview.preview(definition, security, REVISION, LAST_HNX, SUSPENDED, ACCEPTED_AT);
        assertThat(result.status())
                .isEqualTo(HistoricalEodPreview.Status.WAITING_FOR_LISTING_EVIDENCE);
        assertThat(result.days()).hasSize(2);
        assertThat(result.candidates()).isEmpty();
    }

    @Test
    void reportsAnAllExcludedRequest() {
        when(listings.resolve(security, SUSPENDED, REVISION))
                .thenReturn(new ConfirmedNoTrade(evidence, REVISION));
        var result =
                preview.preview(definition, security, REVISION, SUSPENDED, SUSPENDED, ACCEPTED_AT);
        assertThat(result.status()).isEqualTo(HistoricalEodPreview.Status.ALL_DATES_EXCLUDED);
        assertThat(result.candidates()).isEmpty();
    }

    @Test
    void rejectsAnUnboundedRangeBeforeReadingListings() {
        assertThatThrownBy(
                        () ->
                                preview.preview(
                                        definition,
                                        security,
                                        REVISION,
                                        LAST_HNX.minusYears(2),
                                        LAST_HNX,
                                        ACCEPTED_AT))
                .isInstanceOf(IllegalArgumentException.class);
        verifyNoInteractions(listings);
    }

    private ConfirmedListing listed(String exchange, LocalDate day) {
        return new ConfirmedListing(
                UUID.randomUUID(), exchange, "ZXT", day, day.plusDays(1), evidence, REVISION);
    }

    private static JobDefinition eod() {
        var definition = new JobDefinition();
        definition.setId(UUID.randomUUID());
        definition.setJobType(JobType.SYNC_STOCK_PRICE);
        definition.setIsActive(true);
        definition.setSource(DataSource.VND);
        return definition;
    }
}

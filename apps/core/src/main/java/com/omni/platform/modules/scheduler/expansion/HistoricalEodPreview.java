package com.omni.platform.modules.scheduler.expansion;

import java.time.Instant;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;

import org.springframework.stereotype.Service;

import com.omni.platform.modules.scheduler.entities.JobDefinition;
import com.omni.platform.modules.scheduler.entities.JobDefinition.JobType;
import com.omni.platform.modules.scheduler.entities.JobExecutionHistory;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.ConfirmedListing;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.Resolution;
import com.omni.platform.modules.scheduler.listings.ListingTimelineResolver.Unknown;
import com.omni.platform.modules.scheduler.messaging.ExpandedJobMessage;
import com.omni.platform.modules.scheduler.producers.SyncStockPriceJobProducer;

/** Internal preview of historical EOD membership before storage admission. */
@Service
public class HistoricalEodPreview {
    public enum Status {
        WAITING_FOR_LISTING_EVIDENCE,
        ALL_DATES_EXCLUDED,
        CANDIDATES
    }

    public record Day(LocalDate businessDate, Resolution listing) {}

    public record Result(
            UUID securityId,
            long listingRevision,
            Status status,
            List<Day> days,
            List<ExpandedJobMessage> candidates) {
        public Result {
            days = List.copyOf(days);
            candidates = List.copyOf(candidates);
        }
    }

    private final ListingTimelineResolver listings;
    private final SyncStockPriceJobProducer producer;

    public HistoricalEodPreview(
            ListingTimelineResolver listings, SyncStockPriceJobProducer producer) {
        this.listings = listings;
        this.producer = producer;
    }

    public Result preview(
            JobDefinition definition,
            UUID securityId,
            long listingRevision,
            LocalDate from,
            LocalDate to,
            Instant acceptedAt) {
        Objects.requireNonNull(securityId, "securityId");
        if (definition.getJobType() != JobType.SYNC_STOCK_PRICE
                || !Boolean.TRUE.equals(definition.getIsActive())
                || definition.getId() == null)
            throw new IllegalArgumentException("An active EOD definition is required");

        var parent = new JobExecutionHistory();
        parent.setMetaJson(
                Map.of(
                        "expansionRequest",
                        Map.of("dateFrom", from.toString(), "dateTo", to.toString())));
        var expansion = WorkExpansion.resolve(definition, parent, acceptedAt);
        var days = new ArrayList<Day>();
        for (var date : expansion.days()) {
            days.add(new Day(date, listings.resolve(securityId, date, listingRevision)));
        }
        if (days.stream().anyMatch(day -> day.listing() instanceof Unknown))
            return new Result(
                    securityId,
                    listingRevision,
                    Status.WAITING_FOR_LISTING_EVIDENCE,
                    days,
                    List.of());

        var candidates = new ArrayList<ExpandedJobMessage>();
        for (var day : days) {
            if (day.listing() instanceof ConfirmedListing listing) {
                candidates.add(
                        producer.previewHistoricalWork(
                                definition,
                                listing.exchange() + "-" + listing.code(),
                                day.businessDate(),
                                expansion));
            }
        }
        var status = candidates.isEmpty() ? Status.ALL_DATES_EXCLUDED : Status.CANDIDATES;
        return new Result(securityId, listingRevision, status, days, candidates);
    }
}

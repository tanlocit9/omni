package com.omni.platform.modules.scheduler.listings;

import java.time.LocalDate;
import java.util.List;
import java.util.Objects;
import java.util.UUID;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

/** Resolves confirmed listing evidence at a pinned, reviewed revision. */
@Service
public class ListingTimelineResolver {
    public sealed interface Resolution permits ConfirmedListing, ConfirmedNoTrade, Unknown {
        long revision();
    }

    public record ConfirmedListing(
            UUID listingId,
            String exchange,
            String code,
            LocalDate startsOn,
            LocalDate endsBefore,
            UUID evidenceEventId,
            long revision)
            implements Resolution {}

    public record ConfirmedNoTrade(UUID evidenceEventId, long revision) implements Resolution {}

    public record Unknown(Reason reason, long revision) implements Resolution {}

    public enum Reason {
        NO_CONFIRMED_COVERAGE,
        MISSING_REVISION,
        CONFLICT
    }

    private final JdbcTemplate jdbc;

    public ListingTimelineResolver(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public Resolution resolve(UUID securityId, LocalDate businessDate, long revision) {
        Objects.requireNonNull(securityId, "securityId");
        Objects.requireNonNull(businessDate, "businessDate");

        // A left join distinguishes a known revision with no matching fact from a missing revision.
        List<Resolution> candidates =
                jdbc.query(
                        """
                        SELECT f.kind, l.listing_id, l.exchange, l.code, f.starts_on, f.ends_before,
                               f.evidence_event_id
                        FROM (SELECT CAST(? AS bigint) AS id) r
                        LEFT JOIN listing_day_fact f ON f.security_id = ?
                            AND f.starts_on <= ? AND ? < f.ends_before
                            AND f.introduced_revision <= r.id
                            AND (f.retired_revision IS NULL OR r.id < f.retired_revision)
                        LEFT JOIN security_listing l ON l.listing_id = f.listing_id
                            AND l.security_id = f.security_id
                        WHERE r.id = 0 OR EXISTS (
                            SELECT 1 FROM listing_import_event e WHERE e.revision = r.id
                        )
                        LIMIT 2
                        """,
                        (row, index) -> {
                            UUID evidenceEventId = row.getObject("evidence_event_id", UUID.class);
                            String kind = row.getString("kind");
                            if (kind == null)
                                return new Unknown(Reason.NO_CONFIRMED_COVERAGE, revision);
                            if ("NO_TRADE".equals(kind))
                                return new ConfirmedNoTrade(evidenceEventId, revision);
                            // V28 constrains the remaining kind to LISTED and requires a listing
                            // FK.
                            return new ConfirmedListing(
                                    row.getObject("listing_id", UUID.class),
                                    row.getString("exchange"),
                                    row.getString("code"),
                                    row.getObject("starts_on", LocalDate.class),
                                    row.getObject("ends_before", LocalDate.class),
                                    evidenceEventId,
                                    revision);
                        },
                        revision,
                        securityId,
                        businessDate,
                        businessDate);
        return switch (candidates.size()) {
            case 0 -> new Unknown(Reason.MISSING_REVISION, revision);
            case 1 -> candidates.getFirst();
            default -> new Unknown(Reason.CONFLICT, revision);
        };
    }
}

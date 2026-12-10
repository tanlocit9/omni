package com.omni.platform.modules.scheduler.listings;

import static org.springframework.http.MediaType.APPLICATION_JSON_VALUE;

import java.io.IOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.Principal;
import java.time.LocalDate;
import java.time.format.DateTimeFormatter;
import java.time.format.ResolverStyle;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;
import java.util.Locale;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.omni.platform.modules.scheduler.listings.ListingObservationMapper.Observation;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Event;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Plan;
import com.omni.platform.modules.scheduler.listings.ListingTimelineImporter.Status;
import com.omni.platform.modules.scheduler.services.JobOperationException;

import jakarta.servlet.http.HttpServletRequest;
import lombok.extern.slf4j.Slf4j;
import tools.jackson.core.JacksonException;
import tools.jackson.databind.DeserializationFeature;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;
import tools.jackson.databind.node.ObjectNode;

/** Private operator path for previewing and applying reviewed listing evidence. */
@Slf4j
@RestController
@RequestMapping("/api/v1/jobs/listing-import")
public class ListingImportController {
    private static final int MAX_BYTES = 256 * 1024;
    private static final int MAX_OBSERVATIONS = 10;
    private static final DateTimeFormatter SOURCE_DATE =
            DateTimeFormatter.ofPattern("dd/MM/uuuu").withResolverStyle(ResolverStyle.STRICT);

    public record Item(UUID eventId, String code, String isin, Status status, String reason) {}

    public record Preview(UUID batchId, String previewToken, List<Item> items) {}

    public record Applied(UUID batchId, List<Long> revisions) {}

    private record Prepared(Preview preview, Plan plan) {}

    private final JsonMapper json;
    private final ListingObservationMapper mapper;
    private final ListingTimelineImporter importer;

    public ListingImportController(
            JsonMapper json, ListingObservationMapper mapper, ListingTimelineImporter importer) {
        this.json = json;
        this.mapper = mapper;
        this.importer = importer;
    }

    @PostMapping(value = "/preview", consumes = APPLICATION_JSON_VALUE)
    public Preview preview(HttpServletRequest request, Principal operator) throws IOException {
        return prepare(request, operator.getName()).preview();
    }

    @PostMapping(value = "/apply", consumes = APPLICATION_JSON_VALUE)
    public Applied apply(
            HttpServletRequest request,
            Principal operator,
            @RequestHeader("X-Listing-Preview") String previewToken)
            throws IOException {
        var prepared = prepare(request, operator.getName());
        var preview = prepared.preview();
        if (!previewToken.equals(preview.previewToken()))
            throw rejected(
                    HttpStatus.CONFLICT,
                    "LISTING_PREVIEW_STALE",
                    "The file or timeline changed. Preview the batch again.");
        if (preview.items().stream()
                .anyMatch(
                        item ->
                                item.status() != Status.APPLICABLE
                                        && item.status() != Status.DUPLICATE))
            throw rejected(
                    HttpStatus.CONFLICT,
                    "LISTING_REVIEW_REQUIRED",
                    "Resolve the items that need review before importing.");

        log.info(
                "Listing import requested by operator {} for batch {}",
                operator.getName(),
                preview.batchId());
        try {
            var revisions = importer.apply(prepared.plan());
            log.info(
                    "Operator {} applied listing batch {} at revisions {}",
                    operator.getName(),
                    preview.batchId(),
                    revisions);
            return new Applied(preview.batchId(), revisions);
        } catch (IllegalStateException stale) {
            throw rejected(
                    HttpStatus.CONFLICT,
                    "LISTING_PREVIEW_STALE",
                    "The timeline changed during import. Preview again to safely replay the batch.");
        }
    }

    private Prepared prepare(HttpServletRequest request, String actor) throws IOException {
        byte[] file = request.getInputStream().readNBytes(MAX_BYTES + 1);
        if (file.length > MAX_BYTES)
            throw rejected(
                    HttpStatus.PAYLOAD_TOO_LARGE,
                    "LISTING_BATCH_TOO_LARGE",
                    "Choose a file of 256 KiB or less.");

        List<Event> events = new ArrayList<>();
        List<Observation> observations = new ArrayList<>();
        try {
            var root =
                    json.reader()
                            .with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
                            .readTree(file);
            var rows = root.path("observations");
            if (!root.isObject()
                    || root.size() != 1
                    || !rows.isArray()
                    || rows.isEmpty()
                    || rows.size() > MAX_OBSERVATIONS)
                throw new IllegalArgumentException(
                        "Provide a JSON file with 1–10 source observations.");
            for (var row : rows) {
                var observation = parse(row);
                observations.add(observation);
                events.add(mapper.toEvent(observation));
            }
        } catch (JacksonException invalid) {
            throw rejected(
                    HttpStatus.BAD_REQUEST,
                    "LISTING_BATCH_INVALID",
                    "The file contains invalid listing fields or dates.");
        } catch (IllegalArgumentException | java.time.DateTimeException invalid) {
            throw rejected(HttpStatus.BAD_REQUEST, "LISTING_BATCH_INVALID", invalid.getMessage());
        }
        var plan = importer.dryRun(events);
        var items = new ArrayList<Item>();
        var identity = new ArrayList<Object>();
        identity.add(actor);
        identity.add(sha256(file));
        for (int index = 0; index < plan.items().size(); index++) {
            var item = plan.items().get(index);
            var observation = observations.get(index);
            items.add(
                    new Item(
                            item.event().eventId(),
                            observation.code(),
                            observation.isin(),
                            item.status(),
                            item.reason()));
            identity.add(List.of(item.event().eventId(), item.status(), item.expectedRevision()));
        }
        return new Prepared(
                new Preview(
                        UUID.nameUUIDFromBytes(file),
                        sha256(json.writeValueAsBytes(identity)),
                        items),
                plan);
    }

    private Observation parse(JsonNode row) {
        if (!(row instanceof ObjectNode values))
            throw new IllegalArgumentException("Each observation must be an object.");
        for (var field :
                List.of(
                        "kind",
                        "isin",
                        "code",
                        "exchange",
                        "fromExchange",
                        "toExchange",
                        "status")) {
            if (!values.path(field).isTextual()) continue;
            String value = values.path(field).asText().strip().toUpperCase(Locale.ROOT);
            if ("status".equals(field)) {
                value =
                        switch (value) {
                            case "ĐANG GIAO DỊCH", "ĐANG NIÊM YẾT" -> "ACTIVE";
                            case "HỦY NIÊM YẾT" -> "INACTIVE";
                            default -> value;
                        };
            } else if (List.of("exchange", "fromExchange", "toExchange").contains(field)
                    && "HSX".equals(value)) {
                value = "HOSE";
            }
            values.put(field, value);
        }
        for (var field : List.of("observedOn", "effectiveOn", "lastSessionOn", "firstSessionOn")) {
            if (values.path(field).isTextual())
                values.put(field, sourceDate(values.path(field).asText()));
        }
        if (values.path("noTradeDates").isArray()) {
            var dates = json.createArrayNode();
            for (var date : values.path("noTradeDates")) {
                if (!date.isTextual())
                    throw new IllegalArgumentException("No-trade dates must be strings.");
                dates.add(sourceDate(date.asText()));
            }
            values.set("noTradeDates", dates);
        }
        return json.readerFor(Observation.class)
                .with(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)
                .readValue(values);
    }

    private static String sourceDate(String value) {
        String date = value.strip();
        return (date.contains("/") ? LocalDate.parse(date, SOURCE_DATE) : LocalDate.parse(date))
                .toString();
    }

    private static JobOperationException rejected(HttpStatus status, String code, String detail) {
        return new JobOperationException(status, code, detail);
    }

    private static String sha256(byte[] bytes) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException(impossible);
        }
    }
}

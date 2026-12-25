package com.omni.platform.modules.scheduler.listings;

import java.util.Map;
import java.util.Set;
import javax.sql.DataSource;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import com.omni.platform.modules.scheduler.services.JobOperationException;

/** VSDC directory evidence is not a statement about tradability or READY. */
@RestController
public class ListingManagementController {
    private final JdbcTemplate jdbc;

    public ListingManagementController(DataSource source) {
        jdbc = new JdbcTemplate(source);
        jdbc.setQueryTimeout(5);
    }

    // VSDC stores seven directory/transfer fields. Other imports can contain arbitrary text.
    private static final String COMMON =
            """
        WITH evidence AS (
          SELECT e.security_id,s.isin,e.observed_on,e.effective_on,e.retrieved_at,e.revision,
                 CASE WHEN e.raw_payload IS JSON ARRAY THEN e.raw_payload::json END AS fields
          FROM listing_import_event e JOIN listing_security s USING(security_id)
          WHERE e.evidence_kind=?
        ), parsed AS (
          SELECT upper(fields->>0) AS code,isin,fields->>2 AS name,upper(fields->>4) AS exchange,
                 upper(fields->>3) AS origin,fields->>6 AS label,observed_on,effective_on,retrieved_at,revision
          FROM evidence WHERE json_array_length(fields)=7 AND upper(fields->>1)=isin
            AND upper(fields->>0) ~ '^[A-Z0-9_]{1,32}$' AND upper(fields->>4) IN ('HOSE','HNX','UPCOM')
        )
        """;
    private static final String DIRECTORY =
            """
        SELECT DISTINCT ON (isin) code,isin,name,exchange,label,observed_on AS day,revision
        FROM parsed WHERE observed_on IS NOT NULL
        ORDER BY isin,observed_on DESC,retrieved_at DESC,revision DESC
        """;
    private static final String TRANSFERS =
            """
        SELECT code,isin,name,exchange,origin,effective_on AS day,revision
        FROM parsed WHERE effective_on IS NOT NULL AND origin IN ('HOSE','HNX','UPCOM') AND origin<>exchange
        """;
    private static final String RUNS =
            """
        FROM job_execution_histories e JOIN job_definitions j ON j.id=e.job_id
        WHERE j.job_type='SYNC_LISTINGS' AND j.source='VSDC'
        """;

    @GetMapping("/api/v1/jobs/listings")
    @Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ, timeout = 12)
    public Map<String, Object> read(
            @RequestParam(defaultValue = "") String q,
            @RequestParam(defaultValue = "") String exchange,
            @RequestParam(defaultValue = "false") boolean transfers,
            @RequestParam(defaultValue = "0") int page) {
        if (q.length() > 120
                || page < 0
                || page > 100000
                || !Set.of("", "HOSE", "HNX", "UPCOM").contains(exchange))
            throw new JobOperationException(
                    HttpStatus.BAD_REQUEST, "INVALID_LISTING_FILTER", "Invalid listing filter.");
        var totals =
                jdbc.queryForMap(
                        COMMON
                                + ", directory AS ("
                                + DIRECTORY
                                + ") "
                                + """
            SELECT count(*) AS total,count(*) FILTER (WHERE exchange='HOSE') AS hose,
                   count(*) FILTER (WHERE exchange='HNX') AS hnx,count(*) FILTER (WHERE exchange='UPCOM') AS upcom
            FROM directory
            """,
                        "DIRECTORY");
        String order = transfers ? "day DESC,revision DESC" : "code,isin";
        var rows =
                jdbc.queryForList(
                        COMMON
                                + ", entries AS ("
                                + (transfers ? TRANSFERS : DIRECTORY)
                                + ") "
                                + """
            SELECT *,count(*) OVER () AS matches FROM entries
            WHERE (?='' OR exchange=?)
              AND strpos(lower(concat_ws(' ',code,isin,name)),lower(?))>0
            ORDER BY %s LIMIT 25 OFFSET ?
            """
                                        .formatted(order),
                        transfers ? "TRANSFER" : "DIRECTORY",
                        exchange,
                        exchange,
                        q.strip(),
                        page * 25);
        var runs =
                jdbc.queryForList(
                        "SELECT e.id,e.status,e.triggered_at,e.finished_at "
                                + RUNS
                                + " ORDER BY e.triggered_at DESC,e.id DESC LIMIT 20");
        var sync =
                jdbc.queryForMap(
                        "SELECT max(e.finished_at) FILTER (WHERE e.status='SUCCESS') AS latest, count(*) FILTER (WHERE e.status IN ('PENDING','RUNNING')) AS active "
                                + RUNS);
        return Map.of("totals", totals, "items", rows, "runs", runs, "sync", sync);
    }
}

package com.omni.platform.modules.scheduler.work;

import java.time.LocalDate;
import java.util.List;
import java.util.stream.Collectors;
import org.springframework.jdbc.core.JdbcTemplate;

/** The system-owned TCBS roster, separate from industry sector classifications. */
public final class SystemBackfillGroup {
    public static final String TCBS_ID = "system-cw-tcbs";
    private static final List<String> TCBS_SYMBOLS =
            List.of(
                    "ACB", "FPT", "HDB", "HPG", "LPB", "MBB", "MSN", "MWG", "SHB", "SSB", "STB",
                    "TCB", "TPB", "VHM", "VIB", "VIC", "VJC", "VNM", "VPB", "VRE");
    public static final Option TCBS =
            new Option(TCBS_ID, "Cổ phiếu cơ sở CW · TCBS", TCBS_SYMBOLS.size());

    public record Option(String id, String name, int memberCount) {}

    public record Member(String key, LocalDate listedOn) {}

    static boolean isListedOn(LocalDate listedOn, LocalDate day) {
        return listedOn == null || !day.isBefore(listedOn);
    }

    private SystemBackfillGroup() {}

    public static void requireKnown(String id) {
        if (!TCBS_ID.equals(id))
            throw new IllegalArgumentException("Unknown system backfill group");
    }

    public static List<Member> resolve(JdbcTemplate jdbc, String id) {
        requireKnown(id);
        var rows =
                jdbc.query(
                        """
                SELECT upper(code) AS symbol_code, upper(exchange) || '-' || upper(code) AS symbol_key,
                    CASE WHEN pg_input_is_valid(meta_json->>'listedDate', 'date')
                         AND meta_json->>'listedDate' ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
                         THEN (meta_json->>'listedDate')::date END AS listed_on
                FROM symbols
                WHERE is_active AND upper(code) = ANY(?::text[])
                  AND upper(exchange) IN ('HOSE','HNX','UPCOM')
                ORDER BY symbol_key
                """,
                        (rs, row) ->
                                new CatalogMember(
                                        rs.getString("symbol_code"),
                                        new Member(
                                                rs.getString("symbol_key"),
                                                rs.getObject("listed_on", LocalDate.class))),
                        "{" + String.join(",", TCBS_SYMBOLS) + "}");
        var byCode = rows.stream().collect(Collectors.groupingBy(CatalogMember::code));
        List<String> unresolved =
                TCBS_SYMBOLS.stream()
                        .filter(code -> byCode.getOrDefault(code, List.of()).size() != 1)
                        .toList();
        if (!unresolved.isEmpty())
            throw new IllegalArgumentException(
                    "System group requires exactly one active listing per symbol: "
                            + String.join(", ", unresolved));
        return rows.stream().map(CatalogMember::member).toList();
    }

    private record CatalogMember(String code, Member member) {}
}

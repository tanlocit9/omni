package com.omni.platform;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.file.Files;
import java.nio.file.Path;

import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.testcontainers.containers.PostgreSQLContainer;
import org.testcontainers.junit.jupiter.Container;
import org.testcontainers.junit.jupiter.Testcontainers;

@Testcontainers
class SymbolProjectionCleanupPostgresTest {
    @Container
    static final PostgreSQLContainer<?> POSTGRES = new PostgreSQLContainer<>("postgres:16-alpine");

    @Test
    void cleanupRemovesOnlyTheFiveKeysAndCanBeReplayed() throws Exception {
        var source =
                new DriverManagerDataSource(
                        POSTGRES.getJdbcUrl(), POSTGRES.getUsername(), POSTGRES.getPassword());
        Flyway.configure()
                .dataSource(source)
                .locations("filesystem:" + Path.of("../../database/migrations").toAbsolutePath())
                .load()
                .migrate();
        var jdbc = new JdbcTemplate(source);
        jdbc.update(
                """
                INSERT INTO symbols (code, exchange, is_active, meta_json)
                VALUES
                    ('OLD', 'HOSE', false, '{"companyName":"Old", "sectorTaxonomy":"ICB",
                      "sectorLevel":2, "sourceSectorCode":"OLD", "classificationUpdatedAt":null,
                      "listedDate":"2020-01-02", "sectorLv2Code":"BANK",
                      "audit":{"companyName":"nested"}}'),
                    ('CLEAN', 'HOSE', true, '{"sectorLv2Code":"BANK"}'),
                    ('NULL', 'HNX', true, NULL),
                    ('ARRAY', 'HNX', true, '["companyName"]'),
                    ('SCALAR', 'HNX', true, '"companyName"')
                """);
        String cleanup =
                Files.readString(
                        Path.of(
                                "../../database/maintenance/remove-retired-symbol-projection-keys.sql"));

        assertThat(jdbc.update(cleanup)).isEqualTo(1);
        assertThat(jdbc.update(cleanup)).isZero();
        assertThat(
                        jdbc.queryForObject(
                                """
                SELECT count(*) FROM symbols
                WHERE (code = 'OLD' AND NOT is_active AND meta_json = '{"listedDate":"2020-01-02",
                       "sectorLv2Code":"BANK", "audit":{"companyName":"nested"}}'::jsonb)
                   OR (code = 'CLEAN' AND meta_json = '{"sectorLv2Code":"BANK"}'::jsonb)
                   OR (code = 'NULL' AND meta_json IS NULL)
                   OR (code = 'ARRAY' AND meta_json = '["companyName"]'::jsonb)
                   OR (code = 'SCALAR' AND meta_json = '"companyName"'::jsonb)
                """,
                                Integer.class))
                .isEqualTo(5);
    }
}

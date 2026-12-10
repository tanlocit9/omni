package com.omni.platform.modules.scheduler.listings;

import java.time.Instant;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.omni.platform.modules.scheduler.producers.SyncListingsJobProducer;
import com.omni.platform.modules.scheduler.repositories.JobDefinitionRepository;
import com.omni.platform.modules.scheduler.services.JobOperationException;
import com.omni.platform.modules.scheduler.services.SchedulerClaimService;

@Service
public class ListingSyncRequests {
    private static final UUID DEFINITION_ID =
            UUID.fromString("55d572e2-a6e3-4b12-a6bd-45d89ac1db72");

    private final JdbcTemplate jdbc;
    private final SchedulerClaimService claims;
    private final JobDefinitionRepository definitions;
    private final SyncListingsJobProducer producer;

    public ListingSyncRequests(
            JdbcTemplate jdbc,
            SchedulerClaimService claims,
            JobDefinitionRepository definitions,
            SyncListingsJobProducer producer) {
        this.jdbc = jdbc;
        this.claims = claims;
        this.definitions = definitions;
        this.producer = producer;
    }

    @Transactional
    public UUID accept(String operator, UUID key) {
        jdbc.update(
                """
                INSERT INTO job_definitions (id,title,source,job_type,is_active,schedule_enabled,config_json)
                VALUES (?, 'Sync VSDC listings', 'VSDC', 'SYNC_LISTINGS', true, false, '{}'::jsonb)
                ON CONFLICT (id) DO NOTHING
                """,
                DEFINITION_ID);
        // Serialize retries for this operator and key until both execution and outbox commit.
        jdbc.queryForList(
                "SELECT pg_advisory_xact_lock(hashtextextended(?, 2811))", operator + "/" + key);
        var existing =
                jdbc.queryForList(
                        """
                SELECT id FROM job_execution_histories WHERE job_id=?
                AND meta_json->>'listingRequestKey'=? AND meta_json->>'requestedBy'=?
                """,
                        UUID.class,
                        DEFINITION_ID,
                        key.toString(),
                        operator);
        if (!existing.isEmpty()) return existing.getFirst();

        Instant now = Instant.now();
        var claim =
                claims.claimJobDefinition(DEFINITION_ID, now, operator)
                        .orElseThrow(
                                () ->
                                        new JobOperationException(
                                                HttpStatus.CONFLICT,
                                                "LISTING_SYNC_BUSY",
                                                "Please retry the listing sync request."));
        var job = definitions.findById(DEFINITION_ID).orElseThrow();
        return producer.enqueue(job, claim, now, operator, key);
    }
}

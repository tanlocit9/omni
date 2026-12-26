package com.omni.platform.modules.scheduler.controllers;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

import org.springframework.dao.DataAccessException;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.transaction.TransactionException;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

import com.omni.platform.modules.scheduler.work.BackfillCalendarReader;
import com.omni.platform.modules.scheduler.work.BackfillCalendarRefresh;

/** Calendar coverage, live attempts and snapshot refresh for Work Operations. */
@RestController
@RequestMapping("/api/v1/jobs/backfills/coverage")
public class BackfillCalendarController {
    private final BackfillCalendarReader reader;
    private final BackfillCalendarRefresh refresh;

    public BackfillCalendarController(BackfillCalendarReader reader, BackfillCalendarRefresh refresh) {
        this.reader = reader;
        this.refresh = refresh;
    }

    public record SnapshotRefresh(BackfillCalendarRefresh.Outcome status) {}

    @PostMapping(path = "/refresh", consumes = MediaType.APPLICATION_JSON_VALUE)
    public SnapshotRefresh refresh() {
        try {
            return new SnapshotRefresh(refresh.refreshNow());
        } catch (DataAccessException | TransactionException failure) {
            throw new ResponseStatusException(
                    HttpStatus.SERVICE_UNAVAILABLE, "Calendar snapshot refresh failed", failure);
        }
    }

    @GetMapping
    public BackfillCalendarReader.Coverage coverage(
            @RequestParam String month,
            @RequestParam String goal,
            @RequestParam(defaultValue = "2") int sectorLevel,
            @RequestParam(required = false) List<String> sectorCodes,
            @RequestParam(required = false) UUID targetDefinitionId,
            @RequestParam(defaultValue = "false") boolean bySector,
            @RequestParam(required = false) String systemGroupId) {
        return reader.coverage(
                month, goal, sectorLevel, sectorCodes, targetDefinitionId, bySector, systemGroupId);
    }

    @GetMapping("/day")
    public BackfillCalendarReader.DayDetail day(
            @RequestParam String month,
            @RequestParam String goal,
            @RequestParam(defaultValue = "2") int sectorLevel,
            @RequestParam(required = false) List<String> sectorCodes,
            @RequestParam(required = false) UUID targetDefinitionId,
            @RequestParam(defaultValue = "false") boolean includeMissing,
            @RequestParam LocalDate day,
            @RequestParam(required = false) String systemGroupId) {
        return reader.day(
                month,
                goal,
                sectorLevel,
                sectorCodes,
                targetDefinitionId,
                day,
                includeMissing,
                systemGroupId);
    }
}

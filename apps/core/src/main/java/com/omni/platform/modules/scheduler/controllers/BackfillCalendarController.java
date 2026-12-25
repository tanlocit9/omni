package com.omni.platform.modules.scheduler.controllers;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import com.omni.platform.modules.scheduler.work.BackfillCalendarReader;

/** Read-only coverage and live attempt diagnostics for Work Operations. */
@RestController
@RequestMapping("/api/v1/jobs/backfills/coverage")
public class BackfillCalendarController {
    private final BackfillCalendarReader reader;

    public BackfillCalendarController(BackfillCalendarReader reader) {
        this.reader = reader;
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

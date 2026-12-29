package com.omni.platform.modules.scheduler.metadata;

import java.time.LocalDate;
import java.util.UUID;

/** Internal READY notification. Consumers must listen after commit and resolve the exact proof. */
public record VersionedEodReady(
        String atomicWorkId,
        UUID atomicAttemptId,
        LocalDate businessDate,
        String exchange,
        String code,
        String dataVersion) {}

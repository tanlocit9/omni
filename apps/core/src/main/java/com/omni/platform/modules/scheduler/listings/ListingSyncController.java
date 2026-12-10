package com.omni.platform.modules.scheduler.listings;

import java.security.Principal;
import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.omni.platform.modules.scheduler.services.JobOperationException;

@RestController
public class ListingSyncController {
    public record Accepted(UUID requestId) {}

    private final ListingSyncRequests requests;

    public ListingSyncController(ListingSyncRequests requests) {
        this.requests = requests;
    }

    @PostMapping("/api/v1/jobs/listing-sync")
    @ResponseStatus(HttpStatus.ACCEPTED)
    public Accepted sync(Principal operator, @RequestHeader("Idempotency-Key") UUID key) {
        try {
            UUID.fromString(operator.getName());
        } catch (IllegalArgumentException invalid) {
            throw new JobOperationException(
                    HttpStatus.BAD_REQUEST,
                    "INVALID_OPERATOR_ID",
                    "A UUID operator identity is required.");
        }
        return new Accepted(requests.accept(operator.getName(), key));
    }
}

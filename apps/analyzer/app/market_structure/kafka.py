"""Consume the Platform-admitted, dual-cutoff Market Structure publication job."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Annotated, Any, Literal
from uuid import UUID

from py_common.config import ConsumerGroup
from py_common.kafka import JobStatusKafkaService, decode_json_object_payload
from py_common.messaging import (
    JobStatus,
    JobStatusMessage,
    calculate_duration_ms,
    utc_now,
)
from py_common.messaging.atomic_work import atomic_work_id, carry_work_status
from py_common.messaging.output_publication import (
    capture_output_publication,
    publish_terminal_status,
)
from py_common.messaging.worker_completion import COMPLETION_PROTOCOL
from py_common.storage.output_readiness import PostgresMetadataReader
from py_common.storage.parquet import ParquetStorage
from pydantic import (
    AliasPath,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

from app.market_structure.calendar import CalendarDay, ListingFact, SessionRequest
from app.market_structure.contract import EXCHANGE_ZONE, ResearchCutoff
from app.market_structure.models import EodVersion, Listing
from app.market_structure.publication_eod import AdmittedEodWindow, EodCorrection
from app.market_structure.publication_writer import (
    PublicationCutoffEvidence,
    stage_admitted_publication,
)
from app.settings import AppSettings

_logger = logging.getLogger(__name__)
_ID = Annotated[
    str, StringConstraints(min_length=1, max_length=128, strip_whitespace=True)
]
_SYMBOL = Annotated[str, StringConstraints(pattern=r"^[a-zA-Z0-9_.-]{1,32}$")]
_VERSION = Annotated[str, StringConstraints(pattern=r"^sha256:[a-f0-9]{64}$")]


class _EvidenceModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _CalendarEvidence(_EvidenceModel):
    date: date
    known_at: AwareDatetime = Field(alias="knownAt")
    expected_eod_at: AwareDatetime | None = Field(alias="expectedEodAt")


class _ListingEvidence(_EvidenceModel):
    instrument_id: _ID = Field(alias="instrumentId")
    listing_id: _ID = Field(alias="listingId")
    exchange: _SYMBOL
    code: _SYMBOL
    starts_on: date = Field(alias="startsOn")
    ends_before: date = Field(alias="endsBefore")
    revision: _ID
    known_at: AwareDatetime = Field(alias="knownAt")
    evidence_id: _ID = Field(alias="evidenceId")

    def listing_fact(self) -> ListingFact:
        return ListingFact(
            instrument_id=self.instrument_id,
            starts_on=self.starts_on,
            ends_before=self.ends_before,
            revision=self.revision,
            known_at=self.known_at,
            evidence_id=self.evidence_id,
            listing=Listing(
                self.instrument_id, self.listing_id, self.exchange, self.code
            ),
        )


class _CutoffEvidence(_EvidenceModel):
    as_of_at: AwareDatetime = Field(alias="asOfAt")
    observed_at: AwareDatetime | None = Field(alias="observedAt", default=None)
    availability_mode: Literal["AS_OBSERVED", "RECONSTRUCTED"] = Field(
        alias="availabilityMode", default="AS_OBSERVED"
    )
    storage_version_id: str = Field(
        alias="storageVersionId", min_length=1, max_length=1024
    )
    data_version: _VERSION = Field(alias="dataVersion")
    known_at: AwareDatetime = Field(alias="knownAt")
    adjustment_vintage: _ID = Field(alias="adjustmentVintage")
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    units_per_price: int = Field(alias="unitsPerPrice", strict=True, gt=0)
    calendar_revision: _ID = Field(alias="calendarRevision")
    calendar: list[_CalendarEvidence] = Field(min_length=1, max_length=366)

    @model_validator(mode="after")
    def validate_observation(self):
        if self.availability_mode == "RECONSTRUCTED":
            if self.observed_at is None or self.known_at != self.as_of_at:
                raise ValueError(
                    "Reconstructed cutoffs require separate observation evidence"
                )
        elif self.observed_at is not None and self.observed_at != self.known_at:
            raise ValueError("Observed cutoff evidence differs from its receipt")
        return self

    def admitted(self, listing: _ListingEvidence) -> PublicationCutoffEvidence:
        cutoff = ResearchCutoff(
            self.as_of_at.astimezone(EXCHANGE_ZONE).date(), self.as_of_at
        )
        # Bound the civil-day range before constructing the worker input.
        first = self.calendar[0].date
        if not 0 <= (cutoff.as_of_date - first).days < 366:
            raise ValueError("Market Structure calendar range exceeds one year")
        return PublicationCutoffEvidence(
            cutoff=cutoff,
            window=AdmittedEodWindow(
                tuple(
                    day.date for day in self.calendar if day.expected_eod_at is not None
                ),
                self.storage_version_id,
            ),
            version=EodVersion(
                listing.exchange,
                listing.code,
                self.data_version,
                frozenset(
                    day.date for day in self.calendar if day.expected_eod_at is not None
                ),
                self.known_at,
                self.adjustment_vintage,
                self.currency,
                self.units_per_price,
            ),
            calendar=tuple(
                CalendarDay(
                    SessionRequest(day.date, listing.exchange),
                    self.calendar_revision,
                    day.known_at,
                    day.expected_eod_at,
                )
                for day in self.calendar
            ),
            listing_fact=listing.listing_fact(),
            reconstructed=self.availability_mode == "RECONSTRUCTED",
        )


class _CorrectionEvidence(_EvidenceModel):
    date: date
    data_version: _VERSION = Field(alias="dataVersion")
    storage_version_id: str = Field(
        alias="storageVersionId", min_length=1, max_length=1024
    )
    known_at: AwareDatetime = Field(alias="knownAt")


class _PublicationEvidence(_EvidenceModel):
    listing: _ListingEvidence
    current: _CutoffEvidence
    prior: _CutoffEvidence
    corrections: list[_CorrectionEvidence] = Field(default_factory=list, max_length=59)


class _CompletionIdentity(BaseModel):
    job_definition_id: UUID = Field(alias="jobDefinitionId")
    execution_id: UUID = Field(alias="executionId")
    parent_execution_id: UUID | None = Field(alias="parentExecutionId", default=None)
    work_type: Literal["SYMBOL"] = Field(alias="workType")
    work_key: str = Field(
        alias="workKey", pattern=r"^[a-zA-Z0-9_.-]{1,32}-[a-zA-Z0-9_.-]{1,32}$"
    )
    protocol: Literal["WORKER_COMPLETION_V1"] = Field(
        validation_alias=AliasPath("metadata", "outputCompletion", "protocol")
    )
    event_id: UUID = Field(
        validation_alias=AliasPath("metadata", "outputCompletion", "eventId")
    )
    attempt_id: UUID = Field(
        validation_alias=AliasPath("metadata", "outputCompletion", "atomicAttemptId")
    )


class _MarketStructureCommand(_CompletionIdentity):
    job_type: Literal["PRECOMPUTE_MARKET_STRUCTURE"] = Field(alias="jobType")
    business_date: date = Field(alias="businessDate")
    parameters: dict[str, Any]
    atomic_work_id: str = Field(alias="atomicWorkId", pattern=r"^work:[a-f0-9]{64}$")
    storage_policy: Literal["VERSIONED"] = Field(
        validation_alias=AliasPath("metadata", "outputCompletion", "storagePolicy")
    )
    evidence: _PublicationEvidence = Field(
        validation_alias=AliasPath("metadata", "marketStructureCutoffs")
    )

    @model_validator(mode="after")
    def validate_target(self):
        listing = self.evidence.listing
        current_day = self.evidence.current.as_of_at.astimezone(EXCHANGE_ZONE).date()
        prior_day = self.evidence.prior.as_of_at.astimezone(EXCHANGE_ZONE).date()
        if (
            self.business_date != current_day
            or prior_day != current_day - timedelta(days=1)
            or self.evidence.current.availability_mode
            != self.evidence.prior.availability_mode
            or self.parameters.get("listingId") != listing.listing_id
            or self.work_key.casefold()
            != f"{listing.exchange}-{listing.code}".casefold()
            or self.atomic_work_id
            != atomic_work_id(
                self.job_type,
                self.work_type,
                self.work_key,
                self.business_date,
                self.parameters,
            )
        ):
            raise ValueError(
                "Market Structure work identity differs from its admitted cutoffs"
            )
        return self


class MarketStructureKafkaService(JobStatusKafkaService):
    def __init__(
        self,
        settings: AppSettings,
        reader: PostgresMetadataReader,
        storage: ParquetStorage,
    ) -> None:
        self._reader = reader
        self._storage = storage
        topic = (
            settings.topic_precompute_market_structure
            or settings.topics.topic_precompute_market_structure
        )
        super().__init__(
            kafka_settings=settings.kafka,
            input_topic=topic,
            status_topic=settings.sync_job_status_topic,
            group_id=ConsumerGroup.ANALYZER.for_topic(topic),
            service_name="market-structure",
        )

    async def process_payload(
        self, payload: str | bytes | dict[str, Any]
    ) -> JobStatusMessage | None:
        started_at = utc_now()
        try:
            raw = decode_json_object_payload(payload, "Market Structure job")
            identity = _CompletionIdentity.model_validate(raw)
        except ValueError:
            _logger.warning("Market Structure record lacks a valid completion identity")
            return None

        publication = None
        error = None
        try:
            command = _MarketStructureCommand.model_validate(raw)
            if command.protocol != COMPLETION_PROTOCOL:
                raise ValueError(
                    "Market Structure requires the worker completion protocol"
                )
            evidence = command.evidence
            with capture_output_publication(raw, snapshots_enabled=True) as publication:
                cutoff_options = (
                    {
                        "corrections": tuple(
                            EodCorrection(
                                item.date,
                                item.data_version,
                                item.storage_version_id,
                                item.known_at,
                            )
                            for item in sorted(
                                evidence.corrections, key=lambda item: item.date
                            )
                        )
                    }
                    if evidence.corrections
                    else {}
                )
                staged = await stage_admitted_publication(
                    self._reader,
                    self._storage,
                    evidence.current.admitted(evidence.listing),
                    evidence.prior.admitted(evidence.listing),
                    **cutoff_options,
                )
                if not staged:
                    raise ValueError(
                        "Admitted Market Structure work produced no publishable row"
                    )
                await publication.publish(self._producer)
        except Exception as exc:
            _logger.warning(
                "Market Structure job failed executionId=%s: %s",
                identity.execution_id,
                type(exc).__name__,
            )
            error = (
                str(exc).splitlines()[0][:500]
                if str(exc).strip()
                else type(exc).__name__
            )

        finished_at = utc_now()
        status = JobStatusMessage(
            job_definition_id=str(identity.job_definition_id),
            execution_id=str(identity.execution_id),
            parent_execution_id=str(identity.parent_execution_id)
            if identity.parent_execution_id
            else None,
            work_type=identity.work_type,
            work_key=identity.work_key,
            status=JobStatus.ERROR if error else JobStatus.SUCCESS,
            started_at=started_at,
            finished_at=finished_at,
            error_message=error,
            records_processed=0 if error else 1,
            duration_ms=calculate_duration_ms(started_at, finished_at),
        )
        status = carry_work_status(status, raw)
        await publish_terminal_status(
            self._producer, self.publish_status, status, raw, publication
        )
        return status

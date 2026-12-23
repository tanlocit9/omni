"""Point-in-time indicator context for offline early alerts."""

from dataclasses import dataclass, replace
from datetime import date, datetime
from math import isfinite

from app.market_structure.contract import AvailableBar, ResearchInput
from app.market_structure.models import EodVersion
from app.market_structure.snapshot import StructureSnapshot


@dataclass(frozen=True)
class IndicatorSample:
    """Adjusted indicators pinned to an exact EOD bar and indicator version."""

    instrument_id: str
    business_date: date
    known_at: datetime
    data_version: str
    eod_version: EodVersion
    ma20: float | None = None
    ma50: float | None = None
    cloud_span_a: float | None = None
    cloud_span_b: float | None = None
    tenkan: float | None = None
    kijun: float | None = None
    source_versions: tuple[EodVersion, ...] = ()


@dataclass(frozen=True)
class AlertContext:
    ma20_relation: str | None = None
    ma50_relation: str | None = None
    ma20_direction: str | None = None
    cloud_relation: str | None = None
    tenkan_kijun_relation: str | None = None
    volume_ratio: float | None = None
    indicator_version: str | None = None
    source_versions: tuple[EodVersion, ...] = ()


def context_at(
    research: ResearchInput,
    structure: StructureSnapshot,
    samples: tuple[IndicatorSample, ...] = (),
) -> AlertContext:
    """Return optional context from evidence visible at the exact alert cutoff."""
    cutoff = research.cutoff
    segments = research.bar_segments()
    if (
        structure.instrument_id != research.instrument_id
        or structure.cutoff != cutoff
        or not segments
    ):
        return AlertContext()
    segment = segments[-1]
    anchor = segment[-1]
    bar = anchor.bar
    if (
        structure.cutoff_bar != bar
        or bar.business_date != cutoff.as_of_date
        or bar.version not in research.eod_versions
        or not cutoff.includes(bar.business_date, anchor.available_at)
    ):
        return AlertContext()

    volume = structure.cutoff_volatility
    result = AlertContext()
    if (
        volume is not None
        and volume.business_date == bar.business_date
        and cutoff.includes(volume.business_date, volume.available_at)
        and bar.version in volume.source_versions
        and set(volume.source_versions) <= set(research.eod_versions)
        and volume.volume_ratio is not None
        and isfinite(volume.volume_ratio)
        and volume.volume_ratio >= 0
    ):
        result = AlertContext(
            volume_ratio=volume.volume_ratio, source_versions=volume.source_versions
        )

    sample = _sample_at(research, anchor, samples)
    if sample is None:
        return result

    versions = dict.fromkeys(
        (*result.source_versions, sample.eod_version, *sample.source_versions)
    )
    direction = None
    bridged_at = anchor.preceding_evidence_known_at
    if len(segment) > 1 and (bridged_at is None or bridged_at <= cutoff.as_of_at):
        prior = _sample_at(research, segment[-2], samples)
        if prior is not None and prior.data_version == sample.data_version:
            relation = _relation(sample.ma20, prior.ma20)
            if relation is not None:
                direction = {"ABOVE": "RISING", "EQUAL": "FLAT", "BELOW": "FALLING"}[
                    relation
                ]
                versions.update(
                    dict.fromkeys((prior.eod_version, *prior.source_versions))
                )

    close = bar.adjusted.close
    return replace(
        result,
        ma20_relation=_relation(close, sample.ma20),
        ma50_relation=_relation(close, sample.ma50),
        ma20_direction=direction,
        cloud_relation=_cloud_relation(close, sample.cloud_span_a, sample.cloud_span_b),
        tenkan_kijun_relation=_relation(sample.tenkan, sample.kijun),
        indicator_version=sample.data_version,
        source_versions=tuple(versions),
    )


def _sample_at(
    research: ResearchInput, anchor: AvailableBar, samples: tuple[IndicatorSample, ...]
) -> IndicatorSample | None:
    bar = anchor.bar
    pinned = set(research.eod_versions)
    eligible = {
        sample
        for sample in samples
        if sample.instrument_id == research.instrument_id
        and sample.business_date == bar.business_date
        and sample.eod_version == bar.version
        and sample.data_version.strip()
        and sample.known_at.utcoffset() is not None
        and anchor.available_at <= sample.known_at <= research.cutoff.as_of_at
        and set(sample.source_versions) <= pinned
        and all(source.known_at <= sample.known_at for source in sample.source_versions)
    }
    return next(iter(eligible)) if len(eligible) == 1 else None


def _positive(value: float | None) -> bool:
    return value is not None and isfinite(value) and value > 0


def _relation(left: float | None, right: float | None) -> str | None:
    if left is None or right is None or not (_positive(left) and _positive(right)):
        return None
    if left > right:
        return "ABOVE"
    return "BELOW" if left < right else "EQUAL"


def _cloud_relation(
    close: float, span_a: float | None, span_b: float | None
) -> str | None:
    if (
        span_a is None
        or span_b is None
        or not (_positive(span_a) and _positive(span_b))
    ):
        return None
    if close > max(span_a, span_b):
        return "ABOVE"
    return "BELOW" if close < min(span_a, span_b) else "INSIDE"

"""Evaluate one publication candidate from independently bound EOD inputs."""

from dataclasses import dataclass
from datetime import date, timedelta

from app.entry_setups.early_alerts import evaluate_zone_alert_input
from app.market_structure.models import EodVersion, SessionState
from app.market_structure.offline_runner import ResearchRun
from app.market_structure.publication import (
    MarketStructurePublicationRow,
    build_publication_row,
)
from app.market_structure.snapshot import _basis, build_structure_snapshot


@dataclass(frozen=True)
class ApprovedMarketStructureInput:
    """Pair a resolved cutoff with the exact EOD versions approved for that cutoff."""

    run: ResearchRun
    approved_eod_versions: tuple[EodVersion, ...]


def evaluate_publication_candidate(
    current: ApprovedMarketStructureInput,
    prior: ApprovedMarketStructureInput,
) -> MarketStructurePublicationRow | None:
    """Yield a row only when both cutoffs contain eligible, approved evidence."""
    research = current.run.research_input
    earlier = prior.run.research_input
    candidate_day = research.cutoff.as_of_date
    if (
        earlier.cutoff.as_of_date != candidate_day - timedelta(days=1)
        or earlier.instrument_id != research.instrument_id
        or not _has_exact_approvals(current)
        or not _has_exact_approvals(prior)
    ):
        return None

    latest = research.bar_segments()
    previous = earlier.bar_segments()
    if (
        not latest
        or len(latest[-1]) < 2
        or not previous
        or latest[-1][-1].bar.business_date != candidate_day
    ):
        return None

    expected_previous = latest[-1][-2].bar
    previous_bar = previous[-1][-1].bar
    if (
        previous_bar.business_date != expected_previous.business_date
        or previous_bar.listing != expected_previous.listing
        or _basis(previous_bar.version) != _basis(expected_previous.version)
        or not earlier.cutoff.includes(
            previous_bar.business_date, previous[-1][-1].available_at
        )
        or not _has_covered_tail(prior, previous_bar.business_date)
    ):
        return None

    snapshot = build_structure_snapshot(current.run)
    frame = evaluate_zone_alert_input(
        current.run, snapshot, lambda _day: prior.run, rolling_versions=True
    )
    return build_publication_row(
        frame,
        snapshot,
        approved_eod_versions=tuple(
            dict.fromkeys(
                (*current.approved_eod_versions, *prior.approved_eod_versions)
            )
        ),
        prior_eod_versions=prior.approved_eod_versions,
    )


def _has_covered_tail(bound: ApprovedMarketStructureInput, last_bar_day: date) -> bool:
    research = bound.run.research_input
    expected_tail_dates = {
        last_bar_day + timedelta(days=days)
        for days in range(1, (research.cutoff.as_of_date - last_bar_day).days + 1)
    }
    evidenced_tail_dates = {
        row.session.business_date
        for row in research.observations
        if row.session.state in (SessionState.CLOSED, SessionState.CONFIRMED_NO_TRADE)
        and row.session.evidence_known_at is not None
        and research.cutoff.includes(
            row.session.business_date, row.session.evidence_known_at
        )
    }
    return expected_tail_dates <= evidenced_tail_dates


def _has_exact_approvals(bound: ApprovedMarketStructureInput) -> bool:
    research = bound.run.research_input
    visible_versions = set(research.eod_versions)
    return (
        bool(visible_versions)
        and visible_versions == set(bound.approved_eod_versions)
        and all(
            research.cutoff.includes(research.cutoff.as_of_date, version.known_at)
            for version in visible_versions
        )
        and all(
            bar.version in visible_versions
            and (bar.listing.exchange, bar.listing.code)
            == (bar.version.exchange, bar.version.code)
            and bar.business_date in bar.version.covered_dates
            and research.cutoff.includes(bar.business_date, bar.known_at)
            for bar in research.visible_bars
        )
    )

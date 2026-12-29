"""Run alert-to-touch Backtest from a synthetic bundle or pinned latest EOD."""

import argparse
import json
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path

from app.entry_setups.backtest import BacktestRequest, pin_backtest, score_backtest
from app.entry_setups.latest_eod_backtest import replay_latest_eod
from app.market_structure.calendar import CalendarDay, ListingFact, SessionRequest
from app.market_structure.contract import FixtureManifest, ResearchCutoff
from app.market_structure.models import EodBar, EodVersion, Listing, Ohlc
from app.market_structure.offline_runner import OfflineFixture, run_offline

BUNDLE_SCHEMA = "omni-eod-pilot-v1"


def _session(row):
    return SessionRequest(date.fromisoformat(row["business_date"]), row["exchange"])


def _calendar(row):
    expected = row["expected_eod_at"]
    return CalendarDay(
        _session(row["request"]),
        row["revision"],
        datetime.fromisoformat(row["known_at"]),
        datetime.fromisoformat(expected) if expected is not None else None,
    )


def _listing_fact(row):
    return ListingFact(
        row["instrument_id"],
        date.fromisoformat(row["starts_on"]),
        date.fromisoformat(row["ends_before"]),
        row["revision"],
        datetime.fromisoformat(row["known_at"]),
        row["evidence_id"],
        Listing(**row["listing"]) if row["listing"] is not None else None,
    )


def _version(row):
    return EodVersion(
        **{
            **row,
            "covered_dates": frozenset(map(date.fromisoformat, row["covered_dates"])),
            "known_at": datetime.fromisoformat(row["known_at"]),
        }
    )


def _bar(row):
    return EodBar(
        Listing(**row["listing"]),
        date.fromisoformat(row["business_date"]),
        _version(row["version"]),
        datetime.fromisoformat(row["known_at"]),
        Ohlc(**row["adjusted"]),
        Ohlc(**row["raw"]) if row["raw"] is not None else None,
        row["volume_shares"],
    )


def _decode_cutoff(row, day):
    source = row["evidence_ref"]
    if not isinstance(source, str) or not source.strip():
        raise ValueError("Each requested cutoff requires an evidence reference")
    cutoff = ResearchCutoff(day, datetime.fromisoformat(row["cutoff"]["as_of_at"]))
    raw = row["fixture"]
    fixture = OfflineFixture(
        raw["instrument_id"],
        tuple(map(_session, raw["requests"])),
        tuple(map(_calendar, raw["calendar"])),
        tuple(map(_listing_fact, raw["listing_facts"])),
        tuple(map(_version, raw["versions"])),
        tuple(map(_bar, raw["bars"])),
    )
    return (
        cutoff,
        run_offline(fixture, FixtureManifest(**row["manifest"]), cutoff),
        source,
    )


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON field in Backtest bundle")
    return result


def replay_bundle(payload: bytes) -> dict:
    """Pin and replay only the declared synthetic range, excluding later batches."""
    data = json.loads(payload, object_pairs_hook=_unique_fields)
    if data["schema"] != BUNDLE_SCHEMA or data["synthetic"] is not True:
        raise ValueError(
            "Backtest requires an explicit synthetic omni-eod-pilot-v1 bundle"
        )
    horizon = data["horizon"]
    if type(horizon) is not int:
        raise ValueError("horizon must be an integer")
    first = date.fromisoformat(data["first_entry"])
    end = date.fromisoformat(data["last_entry"])
    entries = []
    for row in data["cutoffs"]:
        day = date.fromisoformat(row["cutoff"]["as_of_date"])
        if day <= end:
            entries.append(_decode_cutoff(row, day))
    if not entries or entries[-1][0].as_of_date != end:
        raise ValueError("Missing requested Backtest end cutoff")

    listing = next(
        (
            bar.listing
            for _, run, _ in entries
            for bar in run.research_input.visible_bars
        ),
        None,
    )
    if listing is None:
        raise ValueError("No listing has usable EOD in the requested range")
    request = BacktestRequest(
        listing, tuple(item[0] for item in entries), first, horizon
    )
    pinned = pin_backtest(request, {cutoff: run for cutoff, run, _ in entries}.get)
    report = score_backtest(pinned)
    return {
        "synthetic": True,
        "source_evidence_status": "SYNTHETIC",
        "first_alert_date": first,
        "end_date": end,
        "listing": asdict(listing),
        "horizon_sessions": horizon,
        "warmup_sessions": request.warmup_sessions,
        "rule_version": pinned.rule_version,
        "scoring_version": pinned.scoring_version,
        "cutoffs": [
            {
                **asdict(cutoff),
                "run_id": run.run_id,
                "evidence_ref": source,
                "eod_data_versions": sorted(
                    version.data_version for version in run.research_input.eod_versions
                ),
                "fixture_manifest": asdict(run.research_input.manifest),
            }
            for cutoff, run, source in entries
        ],
        "episodes": list(map(asdict, report.episodes)),
        "unevaluated_sessions": report.unevaluated_sessions,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "bundle", type=Path, help="Read-only JSON bundle or EOD manifest"
    )
    parser.add_argument(
        "--latest-eod",
        action="store_true",
        help="Replay pinned local Parquet inputs by session",
    )
    args = parser.parse_args()
    try:
        report = (
            replay_latest_eod(args.bundle)
            if args.latest_eod
            else replay_bundle(args.bundle.read_bytes())
        )
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"Backtest bundle rejected: {error}\n")
    print(
        json.dumps(
            report,
            default=lambda value: value.isoformat(),
            sort_keys=True,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()

"""Replay a fixed adjusted EOD vintage with a separate cutoff at each session."""

import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta
from functools import cache
from hashlib import sha256
from pathlib import Path
from statistics import fmean

import pandas as pd
from py_common.storage.parquet import ParquetCodec

from app.entry_setups.backtest import BACKTEST_VERSION, TouchStatus, score_zone_touch
from app.entry_setups.early_alerts import (
    PROXIMITY_ATR,
    RULE_VERSION,
    AlertFrame,
    AlertStatus,
    evaluate_zone_alert_input,
    group_alert_frames,
)
from app.market_structure.calendar import CalendarDay, ListingFact, SessionRequest
from app.market_structure.contract import EXCHANGE_ZONE, FixtureManifest, ResearchCutoff
from app.market_structure.eod_adapter import _valid_bar
from app.market_structure.models import EodBar, EodVersion, Listing, Ohlc
from app.market_structure.offline_runner import OfflineFixture, bind_offline_fixture
from app.market_structure.snapshot import build_structure_snapshot
from app.market_structure.zones import ZoneKind

SCHEMA = "omni-latest-eod-backtest-v1"
WARMUP = 60
PRICE_COLUMNS = ("ad_open", "ad_high", "ad_low", "ad_close")


@dataclass(frozen=True)
class ReplayWindow:
    start: date
    first_entry: date
    last_entry: date
    end: date
    horizon: int
    holidays: frozenset[date]

    @classmethod
    def decode(cls, data: dict) -> ReplayWindow:
        window = cls(
            date.fromisoformat(data["warmup_start"]),
            date.fromisoformat(data["first_entry"]),
            date.fromisoformat(data["last_entry"]),
            date.fromisoformat(data["through"]),
            data["horizon_sessions"],
            frozenset(map(date.fromisoformat, data["closed_dates"])),
        )
        if (
            type(window.horizon) is not int
            or window.horizon < 1
            or not window.start < window.first_entry <= window.last_entry < window.end
            or (window.end - window.start).days > 366
        ):
            raise ValueError(
                "Use an ordered window of at most one year with a positive horizon"
            )
        return window

    def includes_session(self, day: date) -> bool:
        return day.weekday() < 5 and day not in self.holidays


def _at(day: date, hour: int) -> datetime:
    return datetime.combine(day, time(hour), EXCHANGE_ZONE)


def replay_zone_frames(
    fixture: OfflineFixture, manifest: FixtureManifest, days: tuple[date, ...]
) -> tuple[AlertFrame, ...]:
    bound = bind_offline_fixture(fixture, manifest)

    @cache
    def load(day: date):
        return bound(ResearchCutoff(day, _at(day, 18)))

    def evaluate(day: date) -> AlertFrame:
        run = load(day)
        return evaluate_zone_alert_input(run, build_structure_snapshot(run), load)

    return group_alert_frames(evaluate(day) for day in days)


def _summary(episodes: list[dict]) -> dict:
    statuses = Counter(row["status"] for row in episodes)
    hits = [
        row["observed_sessions"] for row in episodes if row["status"] == TouchStatus.HIT
    ]
    later = [sessions for sessions in hits if sessions > 0]
    return {
        "episodes": len(episodes),
        "same_session_touch": hits.count(0),
        "later_touch": len(later),
        "mean_lead_sessions_on_later_touch": fmean(later) if later else None,
        "mature_no_touch": statuses[TouchStatus.MATURE_NO_TOUCH],
        "right_censored": statuses[TouchStatus.RIGHT_CENSORED],
        "missing_evidence": statuses[TouchStatus.MISSING_EVIDENCE],
    }


def _snapshot_inputs(
    path: Path, pin: dict, window: ReplayWindow
) -> tuple[Listing, EodVersion, tuple[EodBar, ...]]:
    code, exchange = pin["code"], pin["exchange"]
    if not re.fullmatch(r"[A-Z0-9]{1,16}", code) or exchange not in {
        "HOSE",
        "HNX",
        "UPCOM",
    }:
        raise ValueError("Invalid snapshot identity")
    if not all(
        isinstance(pin[field], str) and pin[field].strip() not in ("", "null")
        for field in ("data_version", "storage_version")
    ):
        raise ValueError(f"{code}: missing version pin")
    payload = (path.parent / f"{code}.parquet").read_bytes()
    if sha256(payload).hexdigest() != pin["sha256"]:
        raise ValueError(f"{code}: snapshot checksum mismatch")
    frame = ParquetCodec.decode(payload)
    if not {"date", *PRICE_COLUMNS} <= set(frame.columns):
        raise ValueError(f"{code}: adjusted OHLC columns are required")
    days = pd.to_datetime(frame["date"], errors="raise").dt.date
    if days.isna().any():
        raise ValueError(f"{code}: dated EOD rows are required")
    frame = frame.assign(date=days).loc[days.between(window.start, window.end)]
    if frame["date"].duplicated().any():
        raise ValueError(f"{code}: duplicate EOD date")
    if any(not window.includes_session(day) for day in frame["date"]):
        raise ValueError(f"{code}: EOD row on a calendar closure")
    listing = Listing(f"{exchange}-{code}", f"{exchange}-{code}", exchange, code)
    version = EodVersion(
        exchange,
        code,
        pin["data_version"],
        frozenset(frame["date"]),
        _at(window.start, 0),
        "pinned-latest-vintage",
        "SOURCE_NATIVE",
        1,
    )
    bars = []
    for day, *prices in frame.sort_values("date")[["date", *PRICE_COLUMNS]].itertuples(
        index=False, name=None
    ):
        bar = EodBar(
            listing,
            day,
            version,
            _at(day, 17),
            Ohlc(
                *(
                    float(value) if not pd.isna(value) else float("nan")
                    for value in prices
                )
            ),
        )
        if _valid_bar(bar):
            bars.append(bar)
    return listing, version, tuple(bars)


def _replay_snapshot(path: Path, pin: dict, window: ReplayWindow) -> dict:
    listing, version, bars = _snapshot_inputs(path, pin, window)
    days = tuple(
        window.start + timedelta(days=i)
        for i in range((window.end - window.start).days + 1)
    )
    valid = {bar.business_date for bar in bars}
    warmup = sum(day < window.first_entry for day in valid)
    result = {
        "snapshot": pin,
        "warmup_observations": warmup,
        "valid_observations": len(valid),
        "unavailable_sessions": [
            day for day in days if window.includes_session(day) and day not in valid
        ],
        "status": "EVALUATED" if warmup >= WARMUP else "INSUFFICIENT_WARMUP",
    }
    episodes = []
    if warmup >= WARMUP:
        requests = tuple(SessionRequest(day, listing.exchange) for day in days)
        fixture = OfflineFixture(
            listing.instrument_id,
            requests,
            tuple(
                CalendarDay(
                    request,
                    "supplied-study-calendar",
                    _at(window.start, 0),
                    _at(request.business_date, 17)
                    if window.includes_session(request.business_date)
                    else None,
                )
                for request in requests
            ),
            (
                ListingFact(
                    listing.instrument_id,
                    window.start,
                    window.end + timedelta(days=1),
                    "pinned-listing",
                    _at(window.start, 0),
                    "manifest-partition",
                    listing,
                ),
            ),
            (version,),
            bars,
        )
        manifest = FixtureManifest(
            f"{listing.instrument_id}-latest-vintage",
            "v1",
            "supplied-study-calendar",
            "pinned-listing",
            sha256(fixture.canonical_bytes()).hexdigest(),
        )
        frames = replay_zone_frames(fixture, manifest, days[1:])
        result["evaluated_entry_sessions"] = sum(
            window.first_entry <= frame.cutoff.as_of_date <= window.last_entry
            and frame.status == AlertStatus.EVALUATED
            for frame in frames
        )
        episodes = [
            {
                **asdict(score_zone_touch(alert, frames[index:], window.horizon)),
                "side": alert.zone.kind,
                "issue_observation": alert.observation,
            }
            for index, frame in enumerate(frames)
            if window.first_entry <= frame.cutoff.as_of_date <= window.last_entry
            for alert in frame.alerts
            if alert.episode_start == frame.cutoff.as_of_date
        ]
    return {
        **result,
        "episodes": episodes,
        "by_side": {
            side.value: _summary([row for row in episodes if row["side"] == side])
            for side in ZoneKind
        },
    }


def replay_latest_eod(path: Path) -> dict:
    payload = path.read_bytes()
    manifest = json.loads(payload)
    if manifest["schema"] != SCHEMA:
        raise ValueError(f"Expected {SCHEMA}")
    window = ReplayWindow.decode(manifest)
    pins = manifest["snapshots"]
    if not 1 <= len(pins) <= 20 or len({pin["code"] for pin in pins}) != len(pins):
        raise ValueError("Supply 1–20 unique symbol snapshots")
    symbols = [
        _replay_snapshot(path, pin, window)
        for pin in sorted(pins, key=lambda row: row["code"])
    ]
    episodes = [row for symbol in symbols for row in symbol["episodes"]]
    return {
        "source_evidence_status": "PINNED_LATEST_EOD",
        "group": manifest["group"],
        "manifest_sha256": sha256(payload).hexdigest(),
        "rule_version": RULE_VERSION,
        "scoring_version": BACKTEST_VERSION,
        "proximity_atr": PROXIMITY_ATR,
        "warmup_start": window.start,
        "first_entry": window.first_entry,
        "last_entry": window.last_entry,
        "through": window.end,
        "horizon_sessions": window.horizon,
        "closed_dates": sorted(window.holidays),
        "by_side": {
            side.value: _summary([row for row in episodes if row["side"] == side])
            for side in ZoneKind
        },
        "symbols": symbols,
    }

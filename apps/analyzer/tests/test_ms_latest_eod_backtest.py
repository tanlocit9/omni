import json
from datetime import date, timedelta
from hashlib import sha256

import pandas as pd
import pytest
from py_common.storage.parquet import ParquetCodec

from app.entry_setups import latest_eod_backtest
from app.entry_setups.latest_eod_backtest import replay_latest_eod


@pytest.fixture
def study(tmp_path):
    days = tuple(pd.bdate_range("2026-01-05", periods=85).date)
    prices = [100 + (index % 12) for index in range(len(days))]
    frame = pd.DataFrame(
        {
            "date": [*days, days[-1] + timedelta(days=1)],
            "ad_open": [*prices, 10_000],
            "ad_high": [*(price + 1 for price in prices), 11_000],
            "ad_low": [*(price - 1 for price in prices), 9_000],
            "ad_close": [*prices, 10_000],
        }
    )
    manifest = {
        "schema": "omni-latest-eod-backtest-v1",
        "group": "sample",
        "warmup_start": days[0].isoformat(),
        "first_entry": days[60].isoformat(),
        "last_entry": days[79].isoformat(),
        "through": days[84].isoformat(),
        "horizon_sessions": 5,
        "closed_dates": [],
    }

    def write(updated=frame, **changes):
        payload = ParquetCodec.encode(updated)
        (tmp_path / "ACB.parquet").write_bytes(payload)
        pin = {
            "code": "ACB",
            "exchange": "HOSE",
            "data_version": "eod-v1",
            "storage_version": "immutable-v1",
            "sha256": sha256(payload).hexdigest(),
        }
        path = tmp_path / "manifest.json"
        path.write_text(
            json.dumps({**manifest, "snapshots": [pin], **changes}), encoding="utf-8"
        )
        return path

    return days, frame, write


def test_replay_uses_date_prefix_and_keeps_followup_out_of_entry(study, monkeypatch):
    days, _, write = study
    real_replay = latest_eod_backtest.replay_zone_frames

    def inspect(fixture, manifest, cutoffs):
        frames = real_replay(fixture, manifest, cutoffs)
        assert all(
            bar.business_date <= frame.cutoff.as_of_date
            for frame in frames
            for bar in frame.bars
        )
        assert frames[-1].cutoff.as_of_date == days[84]
        return frames

    monkeypatch.setattr(latest_eod_backtest, "replay_zone_frames", inspect)
    path = write()
    report = replay_latest_eod(path)
    assert report == replay_latest_eod(path)
    assert report["source_evidence_status"] == "PINNED_LATEST_EOD"
    assert report["symbols"][0]["valid_observations"] == 85
    assert report["symbols"][0]["warmup_observations"] == 60
    assert report["symbols"][0]["evaluated_entry_sessions"] == 20
    assert all(
        days[60] <= row["alert_date"] <= days[79]
        for row in report["symbols"][0]["episodes"]
    )


def test_invalid_and_missing_dates_are_visible(study):
    days, frame, write = study
    frame.loc[0, "ad_high"] = -1
    report = replay_latest_eod(write(frame.drop(index=64)))["symbols"][0]
    assert report["status"] == "INSUFFICIENT_WARMUP"
    assert report["unavailable_sessions"] == [days[0], days[64]]


def test_snapshot_checksum_and_duplicate_dates_fail_closed(study):
    _, frame, write = study
    path = write()
    path.with_name("ACB.parquet").write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum"):
        replay_latest_eod(path)
    with pytest.raises(ValueError, match="duplicate EOD date"):
        replay_latest_eod(write(pd.concat([frame, frame.iloc[:1]])))


def test_calendar_closure_cannot_hide_a_real_bar(study):
    days, _, write = study
    path = write(closed_dates=[date.isoformat(days[62])])
    with pytest.raises(ValueError, match="calendar closure"):
        replay_latest_eod(path)


@pytest.mark.parametrize(
    ("field", "value", "error"),
    [
        ("schema", "synthetic", "Expected"),
        ("horizon_sessions", 0, "positive horizon"),
    ],
)
def test_manifest_mode_and_window_are_validated(study, field, value, error):
    _, _, write = study
    path = write(**{field: value})
    with pytest.raises(ValueError, match=error):
        replay_latest_eod(path)


def test_duplicate_symbols_are_rejected(study):
    _, _, write = study
    path = write()
    manifest = json.loads(path.read_bytes())
    manifest["snapshots"] *= 2
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="unique symbol"):
        replay_latest_eod(path)


@pytest.mark.parametrize(
    ("override", "error"),
    [
        ({"code": ".."}, "Invalid snapshot identity"),
        ({"storage_version": "null"}, "missing version pin"),
    ],
)
def test_unscoped_snapshot_is_rejected(study, override, error):
    _, _, write = study
    path = write()
    manifest = json.loads(path.read_bytes())
    manifest["snapshots"][0].update(override)
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        replay_latest_eod(path)


def test_input_requires_adjusted_ohlc_and_dates(study):
    _, frame, write = study
    with pytest.raises(ValueError, match="adjusted OHLC"):
        replay_latest_eod(write(frame.drop(columns="ad_close")))
    frame.loc[0, "date"] = None
    with pytest.raises(ValueError, match="dated EOD rows"):
        replay_latest_eod(write(frame))

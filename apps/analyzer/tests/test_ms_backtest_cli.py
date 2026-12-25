import json
import sys
from dataclasses import asdict
from datetime import date, timedelta

import pytest

from app.entry_setups.backtest_cli import BUNDLE_SCHEMA, main, replay_bundle
from tests.test_ms_swing_selection import benchmark_fixture


def _json_default(value):
    if isinstance(value, frozenset):
        return sorted(value)
    return value.isoformat()


@pytest.fixture
def bundle():
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    cutoffs = cutoffs[:25]
    return json.loads(
        json.dumps(
            {
                "schema": BUNDLE_SCHEMA,
                "synthetic": True,
                "first_entry": cutoffs[22].as_of_date,
                "last_entry": cutoffs[-1].as_of_date,
                "horizon": 2,
                "cutoffs": [
                    {
                        "cutoff": asdict(cutoff),
                        "fixture": asdict(fixture),
                        "manifest": asdict(manifest),
                        "evidence_ref": f"fixture:{cutoff.as_of_date}",
                    }
                    for cutoff in cutoffs
                ],
            },
            default=_json_default,
        )
    )


def _encode(bundle):
    return json.dumps(bundle).encode()


def test_cli_writes_deterministic_report_from_read_only_bundle(
    bundle, tmp_path, monkeypatch, capsys
):
    path = tmp_path / "backtest.json"
    payload = _encode(bundle)
    path.write_bytes(payload)
    monkeypatch.setattr(sys, "argv", ["backtest_cli", str(path)])
    main()
    output = capsys.readouterr().out
    main()
    assert capsys.readouterr().out == output
    report = json.loads(output)
    assert report["source_evidence_status"] == "SYNTHETIC"
    assert report["horizon_sessions"] == 2
    assert report["episodes"]
    assert report["cutoffs"][-1]["evidence_ref"] == f"fixture:{bundle['last_entry']}"
    assert report["cutoffs"][-1]["eod_data_versions"]
    assert path.read_bytes() == payload


def test_unfinished_later_cutoff_is_outside_run_scope(bundle):
    baseline = replay_bundle(_encode(bundle))
    later = date.fromisoformat(bundle["last_entry"]) + timedelta(days=1)
    bundle["cutoffs"].append({"cutoff": {"as_of_date": later.isoformat()}})
    assert replay_bundle(_encode(bundle)) == baseline
    bundle["last_entry"] = later.isoformat()
    with pytest.raises(KeyError, match="evidence_ref"):
        replay_bundle(_encode(bundle))


@pytest.mark.parametrize(
    "invalid",
    ["historical", "tamper", "missing-end", "blank-evidence", "boolean-horizon"],
)
def test_cli_fails_closed_on_invalid_in_scope_input(bundle, invalid):
    if invalid == "historical":
        bundle["synthetic"] = False
        expected = "explicit synthetic"
    elif invalid == "tamper":
        bundle["cutoffs"][0]["fixture"]["bars"][0]["adjusted"]["open"] += 1
        expected = "pinned digest"
    elif invalid == "blank-evidence":
        bundle["cutoffs"][0]["evidence_ref"] = " "
        expected = "requires an evidence reference"
    elif invalid == "boolean-horizon":
        bundle["horizon"] = True
        expected = "horizon must be an integer"
    else:
        bundle["cutoffs"].pop()
        expected = "Missing requested Backtest end cutoff"
    with pytest.raises(ValueError, match=expected):
        replay_bundle(_encode(bundle))


def test_cli_rejects_duplicate_json_and_prints_no_result(tmp_path, monkeypatch, capsys):
    path = tmp_path / "invalid.json"
    path.write_bytes(b'{"schema":"a","schema":"b"}')
    monkeypatch.setattr(sys, "argv", ["backtest_cli", str(path)])
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 2
    output = capsys.readouterr()
    assert not output.out
    assert "Duplicate JSON field" in output.err

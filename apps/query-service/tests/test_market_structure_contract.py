from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.market_structure_contract import (
    AnalysisPin,
    ScannerState,
    SectorChartResponse,
    SectorScannerResponse,
    validate_chart_pin,
)

_FIXTURE = (
    Path(__file__).resolve().parents[3]
    / "libs"
    / "contracts"
    / "fixtures"
    / "market-structure-scanner-v1.json"
)


@pytest.fixture
def payload() -> dict:
    return json.loads(_FIXTURE.read_text(encoding="utf-8"))


def test_shared_fixture_has_exact_ready_stale_and_empty_evidence(payload):
    scanner = SectorScannerResponse.model_validate(payload["scanner"])
    assert {row.state for row in scanner.rows} == set(ScannerState)
    for row in scanner.rows:
        if row.state == ScannerState.STALE:
            assert row.pin is not None and row.pin.business_date < scanner.business_date
        elif row.state in (ScannerState.READY, ScannerState.VALID_EMPTY):
            assert (
                row.pin is not None and row.pin.business_date == scanner.business_date
            )
            assert (row.observation is not None) == (row.state == ScannerState.READY)
        else:
            assert row.pin is None and row.observation is None
    assert (
        next(
            row for row in scanner.rows if row.symbol == "MSN"
        ).observation.distance_atr
        is None
    )
    pins = {row.pin for row in scanner.rows if row.pin is not None}
    assert payload["charts"]
    for raw in payload["charts"]:
        chart = SectorChartResponse.model_validate(raw)
        assert chart.pin in pins
        validate_chart_pin(chart.pin, chart)
        assert chart.bars[-1].date == chart.pin.business_date


@pytest.mark.parametrize(
    ("symbol", "change"),
    [
        ("ACB", {"pin": None}),
        ("ACB", {"observation": None}),
        ("FPT", {"state": "READY"}),
        ("ACB", {"state": "VALID_EMPTY"}),
        ("HDB", {"pin": None}),
        ("HDB", {"state": "VALID_EMPTY"}),
        ("ACB", {"state": "STALE"}),
        ("ACB", {"state": "MISSING_EOD"}),
        ("ACB", {"state": "PENDING"}),
        ("FPT", {"state": "NON_TRADING"}),
        ("HPG", {"symbol": "acb"}),
        ("HPG", {"symbol": "ACB"}),
    ],
)
def test_scanner_rejects_state_or_duplicate_symbol_mismatch(payload, symbol, change):
    scanner = payload["scanner"]
    row = next(item for item in scanner["rows"] if item["symbol"] == symbol)
    row.update(change)
    with pytest.raises(ValidationError):
        SectorScannerResponse.model_validate(scanner)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("analysisDataVersion", "sha256:" + "A" * 64),
        ("eodDataVersion", "sha256:" + "7" * 63),
        ("eodDataVersion", "sha256:" + "7" * 64 + "\n"),
        ("asOfAt", "2031-01-07T18:00:00"),
        ("asOfAt", "2031-01-07T18:00:00Z"),
        ("asOfAt", "2031-01-07T18:00+07:00"),
        ("asOfAt", "2031-01-07T18:00:00+0700"),
        ("asOfAt", "2031-01-07T18:00:00.0001+07:00"),
        ("businessDate", 1925500800),
        ("instrumentId", "   "),
    ],
)
def test_pin_validates_exact_digest_and_vietnam_cutoff(payload, field, value):
    pin = payload["charts"][0]["pin"]
    pin[field] = value
    with pytest.raises(ValidationError):
        AnalysisPin.model_validate(pin)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("low", 999),
        ("low", 99),
        ("low", -0.1),
        ("distanceAtr", None),
        ("distanceAtr", -0.25),
        ("high", float("inf")),
    ],
)
def test_scanner_rejects_invalid_zone_evidence(payload, field, value):
    scanner = payload["scanner"]
    scanner["rows"][0]["observation"][field] = value
    with pytest.raises(ValidationError):
        SectorScannerResponse.model_validate(scanner)


def test_scanner_serializes_zero_zone_floor_and_requires_explicit_no_evidence(payload):
    scanner = payload["scanner"]
    scanner["rows"][0]["observation"]["low"] = 0
    parsed = SectorScannerResponse.model_validate(scanner)
    assert parsed.rows[0].observation.low == 0
    del scanner["rows"][3]["pin"]
    with pytest.raises(ValidationError):
        SectorScannerResponse.model_validate(scanner)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("instrumentId", "different"),
        ("listingId", "different"),
        ("asOfAt", "2031-01-07T18:30:00+07:00"),
        ("analysisDataVersion", "sha256:" + "a" * 64),
        ("eodDataVersion", "sha256:" + "b" * 64),
    ],
)
def test_chart_rejects_mismatch_with_selected_pin(payload, field, value):
    chart = SectorChartResponse.model_validate(payload["charts"][0])
    pin = AnalysisPin.model_validate({**payload["charts"][0]["pin"], field: value})
    with pytest.raises(ValueError, match="selected scanner pin"):
        validate_chart_pin(pin, chart)


def test_chart_matches_same_instant_and_preserves_wire_milliseconds(payload):
    data = payload["charts"][0]
    data["pin"]["asOfAt"] = "2031-01-07T18:00:00.123+07:00"
    chart = SectorChartResponse.model_validate(data)
    equivalent = AnalysisPin.model_validate(
        {**data["pin"], "asOfAt": "2031-01-07T11:00:00.123Z"}
    )
    validate_chart_pin(equivalent, chart)
    encoded = chart.model_dump_json(by_alias=True)
    assert SectorChartResponse.model_validate_json(encoded) == chart


@pytest.mark.parametrize(
    "failure", ["future", "missing", "duplicate", "unordered", "ohlc"]
)
def test_chart_rejects_invalid_bars(payload, failure):
    chart = payload["charts"][0]
    if failure == "future":
        chart["bars"][-1]["date"] = "2031-01-08"
    elif failure == "missing":
        chart["bars"] = chart["bars"][:-1]
    elif failure == "duplicate":
        chart["bars"].append(chart["bars"][-1].copy())
    elif failure == "unordered":
        chart["bars"].reverse()
    else:
        chart["bars"][0]["low"] = chart["bars"][0]["high"] + 1
    with pytest.raises(ValidationError):
        SectorChartResponse.model_validate(chart)

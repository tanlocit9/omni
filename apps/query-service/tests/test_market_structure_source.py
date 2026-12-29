from datetime import UTC, date, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pandas as pd
import pytest
from httpx import ASGITransport, AsyncClient

from app.market_structure_contract import AnalysisPin, ScannerState
from app.market_structure_source import PilotReadUnavailable, PostgresAcbPilotSource
from main import create_app


@pytest.mark.asyncio
async def test_live_pilot_requires_the_existing_operator_identity():
    app = create_app()
    read_scanner = AsyncMock(side_effect=PilotReadUnavailable)
    app.state.market_structure_source = SimpleNamespace(read_scanner=read_scanner)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://local"
    ) as client:
        path = "/v1/market-structure/scanner"
        assert (await client.get(path)).status_code == 401
        read_scanner.assert_not_awaited()
        assert (
            await client.get(path, headers={"X-Omni-User": "test-operator"})
        ).status_code == 503
        read_scanner.assert_awaited_once()


@pytest.mark.asyncio
async def test_pilot_scanner_and_chart_require_matching_immutable_versions():
    day = date(2026, 12, 25)
    partition = {"exchange": "hose", "code": "acb"}
    analysis_version, eod_version = ("sha256:" + letter * 64 for letter in "ab")
    analysis = SimpleNamespace(
        status="READY",
        workScope={"rowKeys": [{"listing_id": "acb-hose", "date": str(day)}]},
        storageVersionId="ms-object",
        dataVersion=analysis_version,
        coverageDates=[str(day)],
    )
    eod = SimpleNamespace(
        status="READY",
        workScope={"rowKeys": [{"date": str(day)}]},
        storageVersionId="eod-object",
        dataVersion=eod_version,
        coverageDates=[str(day)],
    )
    manifests = {"market-structure": analysis, "eod": eod}

    def resolve(dataset, values):
        assert values == partition
        return manifests.get(dataset)

    catalog = SimpleNamespace(
        dashboard_document=AsyncMock(return_value=SimpleNamespace(resolve=resolve))
    )
    ms_frame = pd.DataFrame(
        [
            {
                "date": day,
                "listing_id": "acb-hose",
                "instrument_id": "acb",
                "as_of_at": datetime(2026, 12, 25, 10, tzinfo=UTC),
                **partition,
                "eod_data_version": eod_version,
                "schema_version": "market-structure-publication-v1",
                "price_basis": "ADJUSTED",
                "observations_json": "[]",
                "currency": "VND",
                "units_per_price": 1000,
                "open": 20.0,
                "high": 22.0,
                "low": 19.0,
                "close": 21.0,
            }
        ]
    )
    eod_frame = pd.DataFrame(
        [
            {
                "date": day,
                "ad_open": 20.0,
                "ad_high": 22.0,
                "ad_low": 19.0,
                "ad_close": 21.0,
            }
        ]
    )

    async def read(dataset, proof):
        assert proof is manifests[dataset]
        return ms_frame if dataset == "market-structure" else eod_frame

    source = PostgresAcbPilotSource(
        catalog, SimpleNamespace(read_verified_frame=read), 1
    )
    [row] = (await source.read_scanner()).rows
    assert row.state == ScannerState.VALID_EMPTY and row.pin is not None
    chart = await source.read_chart(row.pin)
    assert chart is not None and chart.bars[-1].close == 21.0
    assert chart.pin == row.pin and chart.price_unit == "1000 VND"
    eod_frame.loc[0, "ad_close"] = 20.0
    assert await source.read_chart(row.pin) is None
    manifests.pop("eod")
    assert await source.read_chart(row.pin) is None
    manifests.pop("market-structure")
    with pytest.raises(PilotReadUnavailable):
        await source.read_scanner()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "scenario",
    [
        "accepted",
        "missing-prev",
        "missing-correction",
        "ambiguous-correction",
        "future-correction",
        "duplicate-date",
    ],
)
async def test_chart_reconstructs_history_from_exact_previous_and_correction_proofs(
    scenario, monkeypatch
):
    import json

    from app import market_structure_source

    current_day, previous_day, corrected_day = "2026-12-28", "2026-12-25", "2026-12-24"
    analysis_version, current_version, previous_version, corrected_version = (
        "sha256:" + char * 64 for char in "abcd"
    )
    pin = AnalysisPin(
        instrumentId="acb",
        listingId="acb-hose",
        businessDate=current_day,
        asOfAt=f"{current_day}T10:00:00Z",
        eodDataVersion=current_version,
        analysisDataVersion=analysis_version,
    )

    def proof(day, version):
        return SimpleNamespace(
            coverageDates=[day],
            dataVersion=version,
            workScope={"rowKeys": [{"date": day}]},
        )

    analysis = proof(current_day, analysis_version)
    previous = proof(previous_day, previous_version)
    correction = proof(
        current_day if scenario == "future-correction" else corrected_day,
        corrected_version,
    )
    proofs = [proof(current_day, current_version), previous, correction]
    if scenario == "missing-prev":
        proofs.remove(previous)
    if scenario == "missing-correction":
        proofs.remove(correction)
    if scenario == "ambiguous-correction":
        proofs.append(correction)
    monkeypatch.setattr(market_structure_source, "_exact_proofs", lambda value: value)
    catalog = SimpleNamespace(
        dashboard_document=AsyncMock(
            return_value=SimpleNamespace(
                resolve=lambda dataset, _: (
                    [analysis] if dataset == "market-structure" else proofs
                )
            )
        )
    )

    def candles(*daily):
        return pd.DataFrame(
            [
                {
                    "date": day,
                    "ad_open": price,
                    "ad_high": price + 1.0,
                    "ad_low": price - 1.0,
                    "ad_close": price,
                }
                for day, price in daily
            ]
        )

    frames = {
        current_version: candles((previous_day, 99.0), (current_day, 23.0)),
        previous_version: candles(
            (corrected_day, 10.0), (previous_day, 22.0), (current_day, 91.0)
        ),
        corrected_version: candles((corrected_day, 21.0), (previous_day, 92.0)),
    }
    if scenario == "duplicate-date":
        frames[corrected_version] = candles(
            (corrected_day, 21.0), (corrected_day, 22.0)
        )

    async def read(dataset, proof):
        assert dataset == "eod"
        return frames[proof.dataVersion]

    source = PostgresAcbPilotSource(
        catalog, SimpleNamespace(read_verified_frame=read), 1
    )
    row = {
        "eod_history_mode": "PREVIOUS_SNAPSHOT",
        "previous_session_date": previous_day,
        "prior_eod_data_version": previous_version,
        "correction_eod_data_versions": json.dumps([corrected_version]),
        "currency": "VND",
        "units_per_price": 1000,
        "open": 23.0,
        "high": 24.0,
        "low": 22.0,
        "close": 23.0,
    }
    monkeypatch.setattr(source, "_row", AsyncMock(return_value=(row, pin)))
    result = await source.read_chart(pin)
    if scenario == "accepted":
        assert result is not None and result.pin == pin
        assert [(bar.date.isoformat(), bar.close) for bar in result.bars] == [
            (corrected_day, 21.0),
            (previous_day, 22.0),
            (current_day, 23.0),
        ]
    else:
        assert result is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "scenario,started,sessions",
    [
        ("weekend", "2026-12-25", 2),
        ("previous-missing", None, 1),
        ("old-publication", None, 1),
        ("invalid-prior-date", None, 1),
        ("corrected-prior", None, 1),
        ("unclear-direction", None, 2),
        ("different-zone", "2026-12-28", 1),
    ],
)
async def test_episode_requires_the_adjacent_accepted_trading_session(
    scenario, started, sessions, monkeypatch
):
    import json

    from app import market_structure_source

    rows = {}
    proofs = []
    base = dict(
        zone_id="same-support",
        state="APPROACHING",
        side="SUPPORT",
        low=20.0,
        high=21.0,
        distance_atr=0.5,
        reason="CLOSE_APPROACHES_ZONE",
        toward_zone=True,
    )
    versions = ["sha256:" + char * 64 for char in "abcdef"]
    for index, day in enumerate(("2026-12-24", "2026-12-25", "2026-12-28")):
        prior = (None, "2026-12-24", "2026-12-25")[index]
        event = {**base, "previous_session_date": prior}
        if scenario == "different-zone" and index == 1:
            event["zone_id"] = "other-support"
        if scenario == "unclear-direction" and index == 1:
            event.pop("toward_zone")
        if scenario == "old-publication" and index == 2:
            event.pop("previous_session_date")
        if scenario == "invalid-prior-date" and index == 2:
            event["previous_session_date"] = "not-a-date"
        if scenario == "previous-missing" and index == 1:
            continue
        proof = SimpleNamespace(
            coverageDates=[day],
            workScope={"rowKeys": [{"listing_id": "acb-hose", "date": day}]},
        )
        proofs.append(proof)
        rows[day] = (
            {
                "observations_json": json.dumps([] if index == 0 else [event]),
                "prior_eod_data_version": versions[index - 1]
                if scenario != "corrected-prior" or index != 2
                else versions[-1],
            },
            AnalysisPin(
                instrumentId="acb",
                listingId="acb-hose",
                businessDate=day,
                asOfAt=f"{day}T10:00:00Z",
                eodDataVersion=versions[index],
                analysisDataVersion=versions[index + 3],
            ),
        )

    catalog = SimpleNamespace(
        dashboard_document=AsyncMock(
            return_value=SimpleNamespace(resolve=lambda *_: None)
        )
    )
    source = PostgresAcbPilotSource(catalog, None, 1)
    monkeypatch.setattr(
        market_structure_source, "_exact_proofs", lambda _: tuple(proofs)
    )
    monkeypatch.setattr(
        source, "_row", AsyncMock(side_effect=lambda p: rows[p.coverageDates[0]])
    )
    [row] = (await source.read_scanner()).rows
    assert row.observation is not None
    assert row.observation.episode is not None
    assert row.observation.episode.model_dump(mode="json", by_alias=True) == {
        "startedOn": started,
        "observedSessions": sessions,
    }

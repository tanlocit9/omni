"""Test-only provider adapter for the isolated Ingestor ASGI process."""

from __future__ import annotations

import os
import runpy
from datetime import date
from pathlib import Path

from app.handlers import stock_prices, symbols
from app.messaging import consumer

FixtureProvider = runpy.run_path(
    "/omni-fixture-provider/tests/integration/p14_worker.py"
)["FixtureProvider"]


class MarketFixture(FixtureProvider):
    async def fetch_sectors_bilingual(self):
        return {
            "HPG": {
                "symbol": "HPG",
                "organ_name": "Fixture",
                "icb_lv1_code": "1000",
                "icb_lv1_name_en": "Fixture industry",
                "icb_lv2_code": "1100",
                "icb_lv2_name_en": "BANK",
                "icb_lv3_code": "1110",
                "icb_lv3_name_en": "Fixture classification",
            }
        }


def install_provider() -> None:
    if os.environ.get("OMNI_COMPOSE_E2E") != "true":
        raise RuntimeError("The market fixture requires an explicit Compose E2E opt-in")
    control = Path("/omni-fixture-control")
    if not control.is_dir():
        raise RuntimeError("The market fixture control directory is not mounted")
    fixture = MarketFixture(
        control, date.fromisoformat(os.environ["OMNI_FIXTURE_DATE"])
    )

    def factory(*_args, **_kwargs):
        return fixture

    for module in (consumer, stock_prices, symbols):
        module.get_or_create_client = factory


def create_app():
    install_provider()
    from main import app

    return app

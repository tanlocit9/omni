from dataclasses import replace
from html import unescape

from app.entry_setups.contract import freeze_first_touch_window, issue_setup
from app.entry_setups.models import (
    FirstTouchOutcome,
    OutcomeStatus,
    SetupDecision,
    SetupLevels,
    SetupStatus,
)
from app.entry_setups.report import PriceFreshness, build_report
from app.entry_setups.report_renderer import PREVIEW_LIMIT, render_report
from app.market_structure.offline_runner import run_offline
from app.market_structure.snapshot import build_structure_snapshot
from tests.test_ms_swing_selection import benchmark_fixture


def _report():
    fixture, manifest, cutoffs = benchmark_fixture("turns")
    setup = issue_setup(
        run_offline(fixture, manifest, cutoffs[17]),
        cutoffs[15].as_of_date,
        "support-rebound-v1",
        SetupLevels(95, 97, 108, 92),
        ("RECOVERED",),
    )
    snapshot = build_structure_snapshot(run_offline(fixture, manifest, cutoffs[19]))
    window = freeze_first_touch_window(
        setup,
        manifest.calendar_revision,
        tuple(cutoff.as_of_date for cutoff in cutoffs[18:23]),
    )
    outcome = FirstTouchOutcome(
        window,
        snapshot.cutoff,
        OutcomeStatus.AMBIGUOUS,
        fixture.versions,
        cutoffs[18].as_of_date,
        1,
        mfe_ratio=0.0,
    )
    return build_report(
        SetupDecision(SetupStatus.CONFIRMED, setup.reason_codes, setup),
        snapshot,
        snapshot.cutoff.as_of_at,
        strategy_version=setup.rule_version,
        outcome=outcome,
    )


def _visible_html(html: str) -> str:
    return unescape(html.replace("<b>", "", 1).replace("</b>", "", 1))


def test_render_report_golden_text_and_html():
    report = _report()
    preview = render_report(report)
    assert preview.plain_text == (
        "synthetic-zxt · support-rebound-v1\n"
        "Cutoff dữ liệu · 2031-01-25 17:00:00+07:00\n"
        "Setup · CONFIRMED | Cấu trúc · UNKNOWN\n"
        "Giá · 100 | ADJUSTED | Đơn vị · 1 VND | Đúng phiên\n"
        "Vùng vào · 95–97 | Mục tiêu · 108 | Mức cắt lỗ · 92\n"
        "Kết quả theo dõi · AMBIGUOUS · Chạm cả hai mức trong một phiên | 5 phiên\n"
        "Cutoff theo dõi · 2031-01-25 17:00:00+07:00\n"
        "Ngày kết luận · 2031-01-24 | Số phiên · 1\n"
        "MFE · 0.0 | MAE · Chưa có dữ liệu (tỷ lệ)\n"
        "Lý do · RECOVERED\n"
        f"Mã báo cáo · {report.event_id}\n"
        "Nghiên cứu offline"
    )
    assert preview.telegram_html.startswith(
        "<b>synthetic-zxt · support-rebound-v1</b>\n"
    )
    assert _visible_html(preview.telegram_html) == preview.plain_text
    assert render_report(report) == preview
    stopped = render_report(
        replace(
            report, evidence=replace(report.evidence, status=OutcomeStatus.INVALIDATED)
        )
    )
    assert "INVALIDATED · Chạm mức cắt lỗ" in stopped.plain_text
    assert _visible_html(stopped.telegram_html) == stopped.plain_text


def test_pending_and_absent_evidence_stay_distinct_from_zero():
    report = _report()
    without_evidence = render_report(
        replace(
            report,
            evidence=None,
            levels=None,
            current_price=None,
            currency=None,
            units_per_price=None,
            freshness=PriceFreshness.AWAITING_EOD,
            setup_status=SetupStatus.WATCHING,
            reason_codes=(),
        )
    )
    assert "Chờ EOD" in without_evidence.plain_text
    assert "Giá · Chưa có dữ liệu" in without_evidence.plain_text
    assert "Kết quả theo dõi · Chưa có dữ liệu" in without_evidence.plain_text
    assert "Các mức giá · Chưa có dữ liệu" in without_evidence.plain_text

    pending = replace(
        report.evidence,
        status=OutcomeStatus.PENDING,
        resolution_date=None,
        elapsed_sessions=None,
        mfe_ratio=None,
    )
    preview = render_report(replace(report, evidence=pending, current_price=0))
    assert "Giá · 0 |" in preview.plain_text
    assert "PENDING ·" in preview.plain_text
    assert (
        "Ngày kết luận · Chưa có dữ liệu | Số phiên · Chưa có dữ liệu"
        in preview.plain_text
    )


def test_escapes_dynamic_markup_preserves_line_breaks_and_caps_astral_payload():
    report = replace(
        _report(),
        instrument_id="<X>& &lt; b 📈",
        strategy_version="A\r\nB",
        currency='<VND>"',
        reason_codes=('" &lt; <b> 📈 & ' * 500,),
    )
    preview = render_report(report)
    assert preview.telegram_html.startswith(
        "<b>&lt;X&gt;&amp; &amp;lt; b 📈 · A B</b>\n"
    )
    assert '&lt;VND&gt;"' in preview.telegram_html
    assert preview.telegram_html.count("<b>") == 1
    assert "\r" not in preview.plain_text
    assert "…\nMã báo cáo" in preview.plain_text
    assert _visible_html(preview.telegram_html) == preview.plain_text
    for payload in (preview.plain_text, preview.telegram_html):
        assert len(payload.encode("utf-16-le")) // 2 <= PREVIEW_LIMIT


def test_truncates_long_dynamic_header_without_removing_required_fields():
    report = _report()
    preview = render_report(
        replace(
            report,
            instrument_id="<📈>" * 200,
            strategy_version=">" * 300,
            currency="&" * 200,
            event_id="📈" * 200,
            units_per_price=10**5000,
        )
    )
    assert preview.plain_text.splitlines()[0].count("…") == 2
    assert "Mục tiêu · 108 | Mức cắt lỗ · 92" in preview.plain_text
    assert "Đơn vị · Vượt giới hạn hiển thị" in preview.plain_text
    assert preview.plain_text.endswith("Nghiên cứu offline")
    assert _visible_html(preview.telegram_html) == preview.plain_text

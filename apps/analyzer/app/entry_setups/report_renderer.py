"""Generate copyable offline text and Telegram HTML from an entry report."""

from dataclasses import dataclass
from datetime import datetime
from html import escape

from app.entry_setups.models import FirstTouchOutcome, OutcomeStatus
from app.entry_setups.report import EntryReport, PriceFreshness
from app.market_structure.contract import EXCHANGE_ZONE

# Limit serialized UTF-16 size, including HTML and escaped entities.
PREVIEW_LIMIT = 2048
_UNKNOWN = "Chưa có dữ liệu"


@dataclass(frozen=True)
class ReportPreview:
    plain_text: str
    telegram_html: str


def render_report(report: EntryReport) -> ReportPreview:
    """Return ready-to-copy strings with the same visible content."""
    instrument = _bounded(report.instrument_id, 120)
    strategy = _bounded(report.strategy_version, 120)
    heading = f"{instrument} · {strategy}"
    currency = (
        _bounded(report.currency, 48) if report.currency is not None else _UNKNOWN
    )
    unit = (
        f"{_number(report.units_per_price)} {currency}"
        if report.units_per_price is not None
        else _UNKNOWN
    )
    freshness = {
        PriceFreshness.CURRENT: "Đúng phiên",
        PriceFreshness.AWAITING_EOD: "Chờ EOD",
        PriceFreshness.UNAVAILABLE: "Chưa có EOD",
        PriceFreshness.INCOMPATIBLE_BASIS: "Khác cơ sở điều chỉnh",
    }[report.freshness]
    lines = [
        f"Cutoff dữ liệu · {_time(report.as_of.as_of_at)}",
        f"Setup · {report.setup_status} | Cấu trúc · {report.structure_state}",
        f"Giá · {_number(report.current_price)} | {report.price_basis}"
        f" | Đơn vị · {unit} | {freshness}",
    ]
    levels = report.levels
    if levels is None:
        lines.append(f"Các mức giá · {_UNKNOWN}")
    else:
        lines.append(
            f"Vùng vào · {_number(levels.entry_low)}–{_number(levels.entry_high)}"
            f" | Mục tiêu · {_number(levels.target)}"
            f" | Mức cắt lỗ · {_number(levels.invalidation)}"
        )
    lines.extend(_outcome_lines(report.evidence))

    tail = f"Mã báo cáo · {_bounded(report.event_id, 96)}\nNghiên cứu offline"
    body = escape("\n".join(lines), quote=False)
    base_html = f"<b>{escape(heading, quote=False)}</b>\n{body}"
    tail_html = escape(tail, quote=False)
    reason_label = "Lý do · "
    remaining = PREVIEW_LIMIT - _utf16_size(f"{base_html}\n{reason_label}\n{tail_html}")
    if remaining < 0:
        raise ValueError("Report fields exceed the preview limit")
    reasons = _bounded(" · ".join(report.reason_codes) or _UNKNOWN, remaining)
    reason_line = reason_label + reasons
    return ReportPreview(
        plain_text="\n".join((heading, *lines, reason_line, tail)),
        telegram_html=f"{base_html}\n{escape(reason_line, quote=False)}\n{tail_html}",
    )


def _outcome_lines(evidence: FirstTouchOutcome | None) -> tuple[str, ...]:
    if evidence is None:
        return (f"Kết quả theo dõi · {_UNKNOWN}",)
    status = {
        OutcomeStatus.PENDING: "PENDING · Chưa đến phiên quan sát",
        OutcomeStatus.WAITING_FOR_EOD: (
            "WAITING_FOR_EOD · Thiếu EOD cần để xác định kết quả"
        ),
        OutcomeStatus.TARGET_HIT: "TARGET_HIT · Chạm mục tiêu",
        OutcomeStatus.INVALIDATED: "INVALIDATED · Chạm mức cắt lỗ",
        OutcomeStatus.AMBIGUOUS: "AMBIGUOUS · Chạm cả hai mức trong một phiên",
        OutcomeStatus.EXPIRED: "EXPIRED · Hết cửa sổ theo dõi",
    }[evidence.status]
    resolved = (
        evidence.resolution_date.isoformat() if evidence.resolution_date else _UNKNOWN
    )
    return (
        f"Kết quả theo dõi · {status} | {len(evidence.window.sessions)} phiên",
        f"Cutoff theo dõi · {_time(evidence.observed_at.as_of_at)}",
        f"Ngày kết luận · {resolved} | Số phiên · {_number(evidence.elapsed_sessions)}",
        f"MFE · {_number(evidence.mfe_ratio)}"
        f" | MAE · {_number(evidence.mae_ratio)} (tỷ lệ)",
    )


def _time(value: datetime) -> str:
    return value.astimezone(EXCHANGE_ZONE).isoformat(sep=" ", timespec="seconds")


def _number(value: float | int | None) -> str:
    if isinstance(value, int) and value.bit_length() > 128:
        return "Vượt giới hạn hiển thị"
    return _UNKNOWN if value is None else str(value)


def _utf16_size(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _bounded(text: str, budget: int) -> str:
    """Limit escaped text by UTF-16 units before adding any markup."""
    if budget <= 0:
        return ""
    cleaned = " ".join(
        "".join(
            character if character.isprintable() else " " for character in text
        ).split()
    )
    if _utf16_size(escape(cleaned, quote=False)) <= budget:
        return cleaned
    end = 0
    used = 1  # One UTF-16 unit for the ellipsis.
    for character in cleaned:
        used += _utf16_size(escape(character, quote=False))
        if used > budget:
            break
        end += 1
    return cleaned[:end].rstrip() + "…"

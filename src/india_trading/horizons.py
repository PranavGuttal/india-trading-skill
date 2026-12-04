"""Holding styles. One setting (`horizon`) decides the order product, how long
a position may be held, and the default strategy, so the same toolkit works
for same-day trades and for holdings kept for months.

max_hold_days counts trading days INCLUDING the entry day (1 = exit the same
session). A strategy's own max hold is capped by its horizon; its stop,
trailing stop and trend exits still apply as tested.

Intraday is UNTESTED: every strategy here was tested on daily bars held for
days or weeks. In intraday mode an entry decided on yesterday's close is
taken during the session and closed the same day (stop, target, or the
square-off time), and no new entry is allowed after the last-entry time.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import time


@dataclass(frozen=True)
class Horizon:
    name: str
    label: str
    product: str              # "intraday" or "delivery"
    max_hold_days: int        # trading days incl. the entry day
    default_strategy: str
    note: str


HORIZONS: dict[str, Horizon] = {h.name: h for h in (
    Horizon("intraday", "Intraday (same day)", "intraday", 1, "ma_trend_pullback",
            "UNTESTED: strategies were tested on daily bars only; closed the same session."),
    Horizon("swing", "Swing (days to ~4 weeks)", "delivery", 20, "ma_trend_pullback",
            "Pullback entries, exits within about a month."),
    Horizon("positional", "Positional (weeks to ~6 months)", "delivery", 120, "trend_template",
            "Trend following with a trailing stop; the lab's least-losing swing strategy."),
    Horizon("long_term", "Long-term (months to years)", "delivery", 500, "donchian_trend",
            "Long trend holds; for a whole portfolio also see `allocate` (monthly ETF / allocation rules)."),
)}
HORIZON_NAMES = tuple(HORIZONS)

INTRADAY_LAST_ENTRY = time(14, 45)    # no new intraday entries after this (IST)
INTRADAY_SQUARE_OFF = time(15, 10)    # close intraday positions from this time (brokers auto square off ~15:20)


def get(name: str) -> Horizon:
    if name not in HORIZONS:
        raise ValueError(f"unknown horizon {name!r}; choose one of {', '.join(HORIZON_NAMES)}")
    return HORIZONS[name]


def horizon_for_product(product: str) -> str:
    return "intraday" if product == "intraday" else "positional"

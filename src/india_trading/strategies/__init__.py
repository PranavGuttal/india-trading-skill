"""Strategy registry. Signal strategies decide per stock; the rotation
strategy decides for a whole universe (portfolio lab / rotation autopilot)."""
from __future__ import annotations

from dataclasses import replace

from . import ma_trend, rotation
from .base import ExitPolicy, Strategy
from .trend import DONCHIAN, RSI2, TEMPLATE

SIGNAL_STRATEGIES: dict[str, Strategy] = {s.name: s for s in (ma_trend.STRATEGY, DONCHIAN, TEMPLATE, RSI2)}
ALL_NAMES = list(SIGNAL_STRATEGIES) + [rotation.NAME]
DEFAULT = ma_trend.NAME


def get(name: str | None) -> Strategy:
    key = (name or DEFAULT).strip()
    if key not in SIGNAL_STRATEGIES:
        raise KeyError(f"unknown signal strategy {key!r}; choose one of {', '.join(SIGNAL_STRATEGIES)}")
    return SIGNAL_STRATEGIES[key]


def for_settings(settings) -> Strategy:
    """settings.strategy with its max hold capped by settings.horizon (stops and
    trend exits unchanged). The lab compares strategies uncapped, as tested."""
    from ..horizons import get as get_horizon
    strat = get(settings.strategy)
    cap = get_horizon(settings.horizon).max_hold_days
    if strat.exit.max_hold_days <= cap:
        return strat
    return replace(strat, exit=replace(strat.exit, max_hold_days=cap))

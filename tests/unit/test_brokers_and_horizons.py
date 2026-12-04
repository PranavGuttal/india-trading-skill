"""Any broker (charge presets), any holding style (intraday .. long-term)."""
from datetime import datetime, time

import pytest

from india_trading.backtesting.engine import run_backtest
from india_trading.brokers.paper_broker import PaperBroker
from india_trading.brokers.presets import BROKERS, preset
from india_trading.config import ChargeSchedule, ConfigError, Settings, load_settings
from india_trading.execution.manual_ticket import render_ticket
from india_trading.journal.store import Journal
from india_trading.market_data.calendar import IST, NSECalendar
from india_trading.models import Quote
from india_trading.risk.costs import estimate_charges, roundtrip_costs
from india_trading.risk.manager import AccountState, RiskManager
from india_trading.strategies import for_settings
from india_trading.workflows.autopilot import AutoPilot
from tests.conftest import make_proposal, make_quote, trend_df
from tests.integration.test_backtest_and_workflow import _find_trade_cut, synthetic


# ---------------------------------------------------------------- brokers
@pytest.mark.parametrize("broker", BROKERS)
def test_every_broker_preset_loads_with_a_source_and_date(broker):
    s = Settings(broker=broker)
    assert s.charges.source and s.charges.as_of == "2026-12-04"
    assert roundtrip_costs(10_000, 10_000, "delivery", s.charges) > 0


def test_class_defaults_equal_the_groww_preset():
    assert ChargeSchedule() == ChargeSchedule(**preset("groww"))


def test_brokerage_rules_per_broker_and_product():
    z, u, g = (Settings(broker=b).charges for b in ("zerodha", "upstox", "groww"))
    assert estimate_charges(50_000, "BUY", "delivery", z).brokerage == 0          # zero brokerage delivery
    assert estimate_charges(50_000, "BUY", "intraday", z).brokerage == 15         # 0.03%
    assert estimate_charges(500_000, "BUY", "intraday", z).brokerage == 20        # capped at ₹20
    assert estimate_charges(100, "BUY", "delivery", u).brokerage == 20            # flat ₹20 delivery
    assert estimate_charges(200, "BUY", "delivery", g).brokerage == 5             # minimum ₹5
    sell = estimate_charges(10_000, "SELL", "delivery", z)
    assert sell.dp == 13 and round(sell.dp * 1.18, 2) == 15.34                   # ₹15.34 incl. GST


def test_cheaper_broker_means_cheaper_round_trips():
    rt = {b: roundtrip_costs(10_000, 10_000, "delivery", Settings(broker=b).charges) for b in BROKERS}
    assert rt["zerodha"] < rt["groww"] < rt["upstox"] and rt["other"] >= max(rt["groww"], rt["zerodha"])


def test_charge_overrides_merge_onto_the_preset_and_switching_broker_resets_them():
    s = Settings(broker="zerodha", charges={"dp_charge_broker_inr": 1})
    assert s.charges.dp_charge_broker_inr == 1 and s.charges.brokerage_pct == 0
    assert s.with_changes(broker="groww").charges == ChargeSchedule(**preset("groww"))
    with pytest.raises(ValueError):
        Settings(broker="robinhood")
    assert load_settings(None, env={"BROKER": "dhan"}).broker_label == "Dhan"


# ---------------------------------------------------------------- horizons
def test_horizon_sets_product_and_default_strategy():
    assert (Settings().horizon, Settings().product, Settings().strategy) == ("positional", "delivery", "trend_template")
    s = Settings(horizon="intraday")
    assert s.product == "intraday" and s.strategy == "ma_trend_pullback"
    assert Settings(product="intraday").horizon == "intraday"                    # older settings files
    assert Settings(horizon="long_term").strategy == "donchian_trend"
    with pytest.raises(ValueError, match="does not fit horizon"):
        Settings(horizon="swing", product="intraday")


def test_changing_horizon_rederives_product_but_keeps_an_explicit_strategy():
    s = Settings(product="delivery", strategy="rsi2_reversion").with_changes(horizon="intraday")
    assert s.product == "intraday" and s.strategy == "rsi2_reversion"


def test_horizon_caps_the_max_hold_but_not_the_other_exits():
    swing = for_settings(Settings(horizon="swing", strategy="trend_template"))
    assert swing.exit.max_hold_days == 20 and swing.exit.trail_atr == 3.0
    assert for_settings(Settings(horizon="positional", strategy="trend_template")).exit.max_hold_days == 120
    assert for_settings(Settings(horizon="intraday")).exit.max_hold_days == 1


def test_intraday_entries_blocked_after_the_last_entry_time(settings):
    s = settings.with_changes(horizon="intraday", max_experimental_allocation_inr=20_000, min_reward_to_cost=0.1)
    rm = RiskManager(s)
    acct = AccountState(cash_available=20_000, open_positions=0, pending_orders=0, realised_pnl_today=0, trades_today=0)
    late = datetime(2025, 9, 22, 15, 0, tzinfo=IST)
    d = rm.evaluate(make_proposal(), make_quote(ts=late), acct, late, "2025-09-22", session_open=True)
    assert not d.approved and any("too late for a new intraday entry" in r for r in d.reasons)
    early = datetime(2025, 9, 22, 11, 0, tzinfo=IST)
    d = rm.evaluate(make_proposal(), make_quote(ts=early), acct, early, "2025-09-22", session_open=True)
    assert not any("intraday" in r for r in d.reasons)


def test_intraday_backtest_trades_close_the_same_day(big_settings):
    s = big_settings.with_changes(horizon="intraday")
    res = run_backtest(synthetic(seed=4), "SYN", s.with_changes(min_reward_to_cost=0.1), for_settings(s), "test")
    assert res.trades, "expected some trades on the synthetic series"
    assert all(t.entry_date == t.exit_date for t in res.trades)


def test_intraday_ticket_says_sell_today(big_settings):
    s = big_settings.with_changes(horizon="intraday")
    now = datetime(2025, 9, 22, 11, 0, tzinfo=IST)
    acct = AccountState(cash_available=20_000, open_positions=0, pending_orders=0, realised_pnl_today=0, trades_today=0)
    p = make_proposal(entry=100, stop=97, target=106)
    d = RiskManager(s.with_changes(min_reward_to_cost=0.1)).evaluate(p, make_quote(), acct, now, "2025-09-22", session_open=True)
    assert d.approved, d.reasons
    assert "INTRADAY: sell by 15:10 IST today" in render_ticket(p, d, mode="live")


def test_paper_autopilot_squares_off_intraday_positions(tmp_path, big_settings):
    df = synthetic(seed=4)
    t = _find_trade_cut(df)
    if t is None:
        pytest.skip("no signal on this path")
    df = df.iloc[: t + 1]
    (tmp_path / "data").mkdir()
    df.to_csv(tmp_path / "data" / "ABC.csv", index=False)
    s = big_settings.with_changes(horizon="intraday", watchlist=["ABC"], min_reward_to_cost=0.1)
    d = df["date"].iloc[-1].date()
    clock = {"now": datetime.combine(d, time(11, 0), tzinfo=IST)}
    broker = PaperBroker(tmp_path / "p.db", 20_000, s.charges, clock=lambda: clock["now"])
    pilot = AutoPilot(s, broker, Journal(tmp_path / "j.db"), NSECalendar(), tmp_path / "data")
    px = float(df["close"].iloc[-1])

    def tick(hh, mm, as_of=None):
        clock["now"] = datetime.combine(d, time(hh, mm), tzinfo=IST)
        q = Quote(symbol="ABC", price=px, timestamp=clock["now"], source="test")
        return pilot.tick(clock["now"], {"ABC": q}, as_of=as_of)

    rep = tick(11, 0, as_of=d)
    if not rep.entries:
        pytest.skip(f"no intraday entry on this path: {rep.blocked}")
    assert not tick(12, 0).exits and broker.get_positions()                       # before square-off: kept
    rep = tick(15, 12)
    assert rep.exits and "intraday square-off" in rep.exits[0] and not broker.get_positions()

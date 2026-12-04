"""NSE cash-equity charge schedules for common Indian brokers.

Copied from each broker's OFFICIAL pricing page on 2026-12-04. They are
data, not facts baked into code: re-verify before relying on them and
override any value in config/settings.yaml (`charges:`). Contract notes are
the source of truth.

Statutory parts (STT, stamp duty, SEBI fee, GST) are the same everywhere;
brokers differ in brokerage, DP charge, the exchange/IPFT figures they
quote, and the auto square-off fee. Brokerage per executed order is
max(min, min(cap, value * pct)): ₹0 brokerage is pct=min=cap=0, a flat ₹20
is min=cap=20.

`other` is for any broker not listed: a deliberately expensive schedule
(₹20 flat brokerage, ₹20 DP) so cost checks err on the cautious side until
you enter your broker's real numbers.
"""
from __future__ import annotations

AS_OF = "2026-12-04"

_STATUTORY = dict(
    stt_delivery_pct=0.001,            # 0.1% buy and sell
    stt_intraday_sell_pct=0.00025,     # 0.025% sell side
    stamp_delivery_buy_pct=0.00015,    # 0.015% buy side
    stamp_intraday_buy_pct=0.00003,    # 0.003% buy side
    exchange_txn_pct_nse=0.0000307,    # NSE 0.00307%
    sebi_turnover_pct=0.000001,        # ₹10 per crore
    gst_pct=0.18,
)

PRESETS: dict[str, dict] = {
    "groww": dict(
        label="Groww", source="https://groww.in/pricing",
        brokerage_pct=0.001, brokerage_cap_inr=20.0, brokerage_min_inr=5.0,   # 0.1% or ₹20, min ₹5 (both)
        ipft_pct_nse=0.000001,                                               # page: NSE 0.0001%
        dp_charge_depository_inr=3.5, dp_charge_broker_inr=16.5, dp_broker_waiver_below_inr=100.0,
        auto_square_off_inr=50.0,
    ),
    "zerodha": dict(
        label="Zerodha", source="https://zerodha.com/charges",
        brokerage_pct=0.0, brokerage_cap_inr=0.0, brokerage_min_inr=0.0,     # delivery: zero brokerage
        intraday_brokerage_pct=0.0003, intraday_brokerage_cap_inr=20.0, intraday_brokerage_min_inr=0.0,
        ipft_pct_nse=1e-9,                                                   # ₹0.01 per crore
        dp_charge_depository_inr=3.5, dp_charge_broker_inr=9.5, dp_broker_waiver_below_inr=0.0,  # ₹15.34 incl. GST
        auto_square_off_inr=50.0,                                            # dealer / auto square-off order
    ),
    "upstox": dict(
        label="Upstox", source="https://upstox.com/brokerage-charges/",
        brokerage_pct=0.001, brokerage_cap_inr=20.0, brokerage_min_inr=20.0,  # delivery: ₹20 flat per order
        intraday_brokerage_pct=0.001, intraday_brokerage_cap_inr=20.0, intraday_brokerage_min_inr=0.0,
        ipft_pct_nse=1e-9,
        dp_charge_depository_inr=3.5, dp_charge_broker_inr=16.5, dp_broker_waiver_below_inr=0.0,
        auto_square_off_inr=75.0,
    ),
    "angelone": dict(
        label="Angel One", source="https://www.angelone.in/exchange-transaction-charges",
        brokerage_pct=0.001, brokerage_cap_inr=20.0, brokerage_min_inr=5.0,   # after the first-30-days offer
        ipft_pct_nse=1e-9,
        dp_charge_depository_inr=3.5, dp_charge_broker_inr=16.5, dp_broker_waiver_below_inr=0.0,
        auto_square_off_inr=0.0,                                             # "same as brokerage"
    ),
    "dhan": dict(
        label="Dhan", source="https://dhan.co/pricing/",
        brokerage_pct=0.0, brokerage_cap_inr=0.0, brokerage_min_inr=0.0,     # delivery: zero brokerage
        intraday_brokerage_pct=0.0003, intraday_brokerage_cap_inr=20.0, intraday_brokerage_min_inr=0.0,
        ipft_pct_nse=1e-9,
        dp_charge_depository_inr=0.0, dp_charge_broker_inr=12.5, dp_broker_waiver_below_inr=0.0,  # per instruction per ISIN
        auto_square_off_inr=20.0,
    ),
    "other": dict(
        label="your broker", source="cautious default: replace with your broker's published charges",
        brokerage_pct=0.001, brokerage_cap_inr=20.0, brokerage_min_inr=20.0,
        ipft_pct_nse=0.000001,
        dp_charge_depository_inr=3.5, dp_charge_broker_inr=16.5, dp_broker_waiver_below_inr=0.0,
        auto_square_off_inr=75.0,
    ),
}

BROKERS = tuple(PRESETS)

# Words that identify a broker's MCP connector. An unclassified tool from such
# a connector is denied by the live guard (see live/guard.py).
CONNECTOR_KEYWORDS = ("groww", "zerodha", "kite", "upstox", "angel", "smartapi", "dhan", "fyers", "5paisa",
                      "icici", "kotak", "motilal", "sharekhan", "paytm", "aliceblue", "shoonya", "finvasia")


def preset(broker: str) -> dict:
    """Charge schedule fields for `broker` (without the label)."""
    if broker not in PRESETS:
        raise ValueError(f"unknown broker {broker!r}; choose one of {', '.join(BROKERS)}")
    p = {k: v for k, v in PRESETS[broker].items() if k != "label"}
    return {**_STATUTORY, **p, "as_of": AS_OF}


def label(broker: str) -> str:
    return PRESETS.get(broker, PRESETS["other"])["label"]

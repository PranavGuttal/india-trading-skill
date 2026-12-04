---
name: india-cost-calculator
description: >-
  Show the charge breakdown for the user's broker (Groww, Zerodha, Upstox,
  Angel One, Dhan or other) (brokerage, STT, stamp, exchange, SEBI,
  IPFT, DP, GST), round-trip cost, break-even move and loss-at-stop including
  charges for any NSE trade size. Use when the user asks "how much will
  charges be", "is ₹200 enough", "break-even", "brokerage on this trade", or
  "how many shares can I buy".
---

# india-cost-calculator

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/india.py" costs 200                       # 1 share at ₹200, delivery
python "${CLAUDE_PLUGIN_ROOT}/scripts/india.py" costs 50 --qty 4 --stop 48 --target 54
python "${CLAUDE_PLUGIN_ROOT}/scripts/india.py" costs 1500 --qty 2 --product intraday
python "${CLAUDE_PLUGIN_ROOT}/scripts/india.py" risk-status                     # limits used by the risk manager
```

- Charges come from the user's broker preset (`broker:` in settings;
  `profile` shows the broker, its official pricing page and the date it was
  copied). Compare brokers with `costs 5000 --broker zerodha` etc. They are
  estimates; the contract note is the source of truth. If the date is old,
  tell the user to re-verify (docs/BROKERS.md).
- Explain the arithmetic plainly: STT and the DP charge on delivery sells
  (plus a ₹5–₹20 brokerage per side at some brokers) are why tiny trades
  are mostly charges. Zero-brokerage brokers (Zerodha, Dhan) still pay STT
  and the DP charge.
- Never suggest loosening risk limits so a trade fits. Sizes are decided by
  the risk manager; this tool only explains them.
- NSE trades whole shares only, and the toolkit skips stocks under ₹20, so
  very small amounts (e.g. ₹1) cannot buy anything at all.

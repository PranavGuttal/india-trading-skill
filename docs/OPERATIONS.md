# Operations

Commands: `python <plugin>/scripts/india.py <command>` in your project folder
(inside this repo: `python scripts/india.py <command>`).

## One-command routine
`daily --fetch --paper` refreshes data, then runs regime → sectors → watchlist
screen → ETF allocation check → alerts → exit plan → one paper autopilot tick →
risk status, and saves `reports/daily/YYYY-MM-DD.md`. Run it after 18:00 IST.

## Monthly (last trading day)
`allocate` shows whether the trend filter says ETF or cash this month;
`allocate --paper` rebalances the separate allocation paper account.

## Manual paper routine (≈10 minutes)
1. `status` — confirm PAPER, limits, session.
2. `scan` / `screen` — what is setting up (read-only).
3. For a TRADE candidate: read its current price (your broker's app or connector),
   then `paper start SYMBOL --price <p> --price-source groww-app`.
4. Read the ticket. Type `yes` only if you agree with this exact order.
5. Later: `paper close SYMBOL --price <p>` when stop/target/time hits.
6. `journal --limit 30` and `paper status`; weekly `journal --export`.

## Paper autopilot
- One tick with prices you (or Claude, via a broker connector, read-only)
  read: `autopilot --prices INFY=1520.5,TCS=3901 --price-source groww-mcp`.
- Without `--prices` it is a replay tick at the last CSV close (not live).
- In Claude: ask it to run the autopilot every 15–30 min during NSE hours
  (`/loop`); the skill tells it to list the broker's tools first and use read-only
  ones. It runs only while your computer and Claude are running.
- Weekly: `review`, and hand the numbers to the `india-strategy-critic` agent.
- Before trusting any of it: `replay` and `backtest` on REAL data.

## Monitor
`monitor start --interval 300` polls the watchlist CSVs, writes
`state/monitor_heartbeat.json`, and stops on Ctrl+C, `monitor stop`, or the
kill switch. Minimum interval 30 s. It places no orders and does nothing
while the process or computer is off.

## Recovery
- State is in `state/paper.db` and `state/journal.db`. Back them up by copying.
- After a crash just rerun: orders are keyed by intent id, so a repeated
  request returns the existing order instead of placing another.
- A broker timeout is logged as RECOVERY; the order's status is looked up,
  never resubmitted. If status is UNKNOWN, check the broker by hand.
- Reset paper trading: stop everything, delete `state/paper.db`.

## Security checklist
- [x] No credentials read or stored; settings live in `config/settings.yaml` (git-ignored, as is `state/`).
- [x] Journal payloads redact keys like token/secret/password/pin/otp/api_key/account id.
- [x] JSON log formatter redacts `token=…`, bearer tokens and JWT-looking strings.
- [x] Live adapter refuses all calls; executor refuses live without 3 switches + per-order yes.
- [x] Short selling, derivatives, leverage rejected at config load.
- [x] Autopilot refuses live adapters; auto-approval exists only for paper.
- [x] `india-risk-auditor` agent can audit settings, journal and guards (read-only).
- [ ] Before any live work: secret store (Windows Credential Manager), static IP, audited adapter.
- Never paste PIN, OTP, TOTP secret or API tokens into chat or config.

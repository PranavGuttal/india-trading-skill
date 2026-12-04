# Brokers: Groww, Zerodha, Upstox, Angel One, Dhan, or any other app

The toolkit works with any Indian broker. Three things depend on the broker:

| What | Where | Notes |
|---|---|---|
| **Charges** | `broker:` in settings → `src/india_trading/brokers/presets.py` | Used by every cost, sizing, risk and break-even check |
| **Reading your account** (prices, holdings, cash) | the broker's MCP connector in Claude, if it has one, read-only | Or type prices yourself / export a CSV |
| **Placing a real order** | you, in the broker's app, from the printed ticket (any broker, anywhere) | Claude sends it only in Claude Code, through a classified order tool and the guard hook |

```
python scripts/india.py profile                                  # broker, charges, holding style
python scripts/india.py profile set --to-broker zerodha          # save your broker
python scripts/india.py costs 25000 --broker dhan                # compare without saving
```

## Charges (copied from each broker's official page on 2026-12-04)

NSE cash equity. The statutory parts are the same at every broker: STT 0.1%
delivery buy+sell / 0.025% intraday sell, stamp duty 0.015% / 0.003% on buys,
SEBI ₹10 per crore, NSE transaction 0.00307%, and 18% GST.

| Broker | Delivery brokerage | Intraday brokerage | DP charge per scrip sold | Auto square-off | Source |
|---|---|---|---|---|---|
| Groww | 0.1% or ₹20, min ₹5 | same | ₹3.5 + ₹16.5 (₹0 broker part under ₹100), + GST | ₹50 + GST | groww.in/pricing |
| Zerodha | ₹0 | 0.03% or ₹20 | ₹3.5 + ₹9.5 + GST = ₹15.34 | ₹50 + GST (dealer order) | zerodha.com/charges |
| Upstox | ₹20 flat | 0.1% or ₹20 | ₹3.5 + ₹16.5 + GST | ₹75 + GST | upstox.com/brokerage-charges |
| Angel One | 0.1% or ₹20, min ₹5 (₹0 for the first 30 days, up to ₹500) | same | ₹3.5 + ₹16.5 + GST | none extra | angelone.in/exchange-transaction-charges |
| Dhan | ₹0 | 0.03% or ₹20 | ₹12.50 + GST per instruction | ₹20 + GST | dhan.co/pricing |
| other | ₹20 flat (cautious default) | ₹20 flat | ₹20 + GST | ₹75 + GST | replace with your broker's numbers |

Notes:
- Dhan's page lists the DP charge "per instruction / ISIN" without saying
  "per sell"; it is modelled as a sell-side charge.
- Groww quotes the IPFT charge as 0.0001%, the others as ₹0.01 per crore;
  either way it is tiny (at most about ₹0.10 per ₹1 lakh).
- Re-check the pages before relying on the numbers. To correct one value
  without waiting for an update, override it in `config/settings.yaml`:
  ```yaml
  broker: zerodha
  charges:
    dp_charge_broker_inr: 9.5
  ```
- Using a broker not listed? Set `broker: other` and copy its published
  charges into `charges:` (fields in `ChargeSchedule`, `src/india_trading/config.py`).

What this means for a small budget: a ₹5,000 delivery round trip costs about
₹47 at Groww but about ₹26 at Zerodha or Dhan, mostly STT and the DP charge.
The cheaper the broker, the smaller the trade that can pass the risk
manager's "reward must be at least 2× charges" check.

## Broker connectors in Claude

| Broker | Connector | What it can do (as published) |
|---|---|---|
| Groww | `https://mcp.groww.in/mcp` (custom connector; Groww's OAuth login) | Groww's examples include reading holdings, positions and charts and placing orders. "Very early-stage tech" (Groww). |
| Zerodha | `https://mcp.kite.trade/mcp` (Zerodha's Kite MCP; login link from its `login` tool) | Read-only on the hosted server: Zerodha's README says it "excludes potentially destructive trading operations". Quotes, holdings, positions, margins, orders, historical data. |
| Others | check your broker's site | If there is no connector: type prices (`--price ... --price-source broker-app`) or import CSVs. |

Rules for every connector:
1. Claude lists the connector's actual tools and reads their schemas first.
   Tool names are never guessed.
2. Read-only tools are used freely (quotes, holdings, funds, charts).
3. In **Claude Code**, the guard hook (`hooks/hooks.json`, matcher `mcp__.*`)
   checks every MCP call:
   - any tool from a known broker connector (groww, kite/zerodha, upstox,
     angel, dhan, fyers, 5paisa, ...) is denied until it is classified in
     `config/broker_tools.yaml`;
   - any order-like tool (place, buy, sell, modify, cancel, GTT, square off)
     from an unknown connector is denied too;
   - a classified order tool is allowed only if symbol, side, quantity and
     limit price match one approved, unexpired live ticket, and Claude Code
     still asks you to confirm.
4. In **Claude chat** (claude.ai, desktop app) there is no hook. The chat
   edition tells Claude never to call an order tool; every real order is a
   ticket you place in your app.

`config/broker_tools.yaml` (older projects: `config/groww_tools.yaml`, still
read) is empty on purpose until the real tool list is inspected.

## The locked live path (any broker)

1. `live prepare` refuses unless all live switches are on, the kill switch is
   off, **graduation** passed, and the risk manager approves with cash read
   from your broker. Graduation: at least 30 closed forward-paper trades on 20+
   days, positive after charges, every typed price inside that day's real NSE
   range.
2. `live approve --send-via app|claude` needs your explicit yes for that one
   ticket.
   - `app` (any broker, Claude Code or chat): you place exactly the ticket
     (LIMIT) in your broker's app.
   - `claude`: only in Claude Code with the guard hook (`live/runtime.py`
     checks), only for a classified order tool, within 5 minutes. With
     Zerodha's hosted read-only connector there is no order tool, so it is
     always `app`.
3. `live record` stores what the broker reports. UNKNOWN means check the app;
   never resend.

Exits (`live exit`) need the live switches but not graduation.

## Setup with a connector in Claude Code

1. Install the plugin (README) and restart Claude Code.
2. Add your broker's connector, for example:
   `claude mcp add --transport http groww https://mcp.groww.in/mcp`, then
   run `/mcp` and sign in through the broker's page. Zerodha documents its
   hosted server URL above; add it the same way if your Claude Code version
   connects to it directly, or through `mcp-remote` as Zerodha's README shows.
3. Ask Claude to list the broker's tools, then fill `config/broker_tools.yaml`
   together.
4. `live status` shows the broker, the classified tools and whether Claude
   may send (`CLAUDE SEND PATH`).

Known limits:
- Your broker does not know about this app's budget: you can still place any
  order directly in its app. The ₹ budget is enforced only here.
- Connectors change; re-check the tool list after updates.
- The guard is unit-tested and pipe-tested; it has not yet been observed
  against a real broker connector placing a real order.

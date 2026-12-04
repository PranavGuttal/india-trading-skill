# Using the toolkit in Claude chat (claude.ai, desktop app, API)

Claude Code plugins, hooks and slash commands exist only in Claude Code. For
everywhere else there is a **chat edition**: one skill, built from the same
skills and code, that you upload once.

## Build and upload

```
python scripts/build_chat_skill.py          # -> dist/india-trading-skill.zip (about 190 KB)
```

1. In Claude (web or desktop): **Settings → Capabilities**, turn on code
   execution, then **Skills → Upload skill** and pick
   `dist/india-trading-skill.zip`.
2. Start a chat and ask: "set up the India trading toolkit for Zerodha,
   swing trades, ₹25,000 budget". Claude runs `doctor`, `profile set` and
   `budget set` in its sandbox.
3. The same zip works as a custom skill for the Claude API and Agent SDK.

Rebuild and re-upload after updating the repo; the zip carries its version
in SKILL.md.

## What works in chat

| Works in chat | Needs Claude Code |
|---|---|
| market regime, sectors, screener, technical and stock analysis | paper trading that persists for weeks (journal, autopilot, reviews) |
| trade plans, position sizing, charges for your broker, break-even | the graduation test that unlocks live entries |
| backtests, strategy lab, time machine | Claude sending a real order (needs the guard hook) |
| portfolio review from a holdings file or a read-only connector | |
| order tickets you place yourself in your broker's app | |

Why the split:
- **No saved state.** The chat sandbox is wiped between conversations, so a
  paper account cannot build up the 30 trades over 20+ days that graduation
  needs. Claude can zip `state/` and your settings for you to download and
  restore next time, but Claude Code keeps them automatically.
- **No guard hook.** In chat nothing in code stops a broker order tool, so
  the chat edition's rule is absolute: Claude never calls an order, modify
  or cancel tool there. This is an instruction, not a code-level block, which
  is why Claude-sent orders are Claude Code only.
- **Internet.** `data-fetch` needs internet access from the sandbox. If it is
  blocked, upload daily CSVs (NSE or broker export) and use `data-import`.

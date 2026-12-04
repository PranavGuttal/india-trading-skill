#!/usr/bin/env python3
"""Build the Claude chat edition: ONE uploadable skill for claude.ai, the Claude
desktop app (chat) and the Claude API / Agent SDK, where Claude Code plugins,
hooks and slash commands do not exist.

    python scripts/build_chat_skill.py            # -> dist/india-trading-skill.zip

The zip holds a single folder `india-trading/`:
    SKILL.md            router: how to run, what works in chat, safety rules, guide index
    reference/*.md      the plugin's 27 skills and 6 review checklists, adapted for chat
    scripts/india.py    the same launcher
    src/india_trading/  the same Python package
    config/             bundled reference config (never your own settings.yaml)

Upload it in Claude: Settings -> Capabilities -> Skills -> Upload skill
(code execution must be on). Everything is generated from skills/ and agents/,
so the chat edition never drifts from the plugin.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "india-trading"
PLUGIN_RUN = 'python "${CLAUDE_PLUGIN_ROOT}/scripts/india.py"'
CHAT_RUN = 'python "$SKILL_DIR/scripts/india.py"'
CONFIG_FILES = ("broker_tools.yaml", "nse_holidays.yaml", "sectors.yaml", "universes.yaml",
                "settings.example.yaml", "alerts.example.yaml")      # never settings.yaml (personal)

DESCRIPTION = (
    "NSE (India) stock research, risk-checked trade plans and order tickets for ANY broker (Groww, "
    "Zerodha, Upstox, Angel One, Dhan or any other app) and ANY holding style (intraday, swing, "
    "positional, long-term). Market regime, screening, technical and stock analysis, position sizing "
    "with the broker's real charges, backtests and a strategy lab, portfolio review, alerts, paper "
    "trading. Use when the user asks about Indian stocks, NSE, Nifty, Sensex, Groww, Zerodha, Kite, "
    "brokerage or charges, what to buy or sell, a stop-loss or target, position size, or whether a "
    "trade or strategy makes sense. Real orders are only ever placed by the user in their broker app. "
    "Not investment advice."
)

CHAT_NOTE = (
    "> **Claude chat edition.** Run commands as `python \"$SKILL_DIR/scripts/india.py\" ...` from the "
    "work folder (see SKILL.md). Here Claude never sends an order: every real order is a ticket the user "
    "places in their broker app (`--send-via app`). Paper trading state lasts only for this "
    "conversation unless the user downloads `state/`.\n\n"
)


def front(text: str) -> tuple[dict, str]:
    import yaml
    _, fm, body = text.split("---\n", 2)
    return yaml.safe_load(fm), body


def adapt(body: str) -> str:
    body = body.replace(PLUGIN_RUN, CHAT_RUN).replace("${CLAUDE_PLUGIN_ROOT}", "$SKILL_DIR")
    return body.replace("--send-via claude|app", "--send-via app")


def first_sentence(text: str) -> str:
    text = " ".join(text.split())
    m = re.match(r"(.+?\.)(\s|$)", text)
    return (m.group(1) if m else text)[:220]


def skill_md(guides: list[tuple[str, str]], reviews: list[tuple[str, str]], version: str) -> str:
    rows = "\n".join(f"| `reference/{n}.md` | {d} |" for n, d in guides)
    review_rows = "\n".join(f"| `reference/{n}.md` | {d} |" for n, d in reviews)
    return f"""---
name: {NAME}
description: >-
  {DESCRIPTION}
---

# India trading toolkit — Claude chat edition (v{version})

Deterministic Python does every number (indicators, charges, sizing, risk
checks); you explain them. NO_TRADE is often the right answer. Not investment
advice; you are not a licensed advisor.

## Run it

`SKILL_DIR` is the folder that contains this SKILL.md. Settings, data and
state are read from the CURRENT folder, so work in one writable folder:

```bash
export SKILL_DIR="<folder containing this SKILL.md>"
mkdir -p ~/india && cd ~/india
python "$SKILL_DIR/scripts/india.py" doctor
python "$SKILL_DIR/scripts/india.py" profile
python "$SKILL_DIR/scripts/india.py" profile set --to-broker zerodha --to-horizon swing
python "$SKILL_DIR/scripts/india.py" budget set 25000
```

- `doctor` says what is missing. If Python packages are missing, ask the user
  before running `python "$SKILL_DIR/scripts/india.py" --setup` (it installs
  pandas, numpy, pydantic, PyYAML, tzdata).
- **Broker** (`profile`): groww, zerodha, upstox, angelone, dhan, or other.
  Charges come from each broker's official page; `other` is deliberately
  expensive until the user enters their broker's numbers under `charges:`.
- **Holding style**: intraday (same day, UNTESTED), swing (days to ~4
  weeks), positional (weeks to ~6 months), long_term (months+; see
  `allocate`). Any command also takes `--broker` / `--horizon`.
- **Data**: `data-fetch --universe large_caps_20 --indices --etf --out data/real`
  needs internet. If this sandbox has none, ask the user to upload daily
  CSVs (NSE or broker export) and use `data-import`.

## What works here, and what needs Claude Code

| Works in chat | Needs the Claude Code plugin |
|---|---|
| regime, sectors, screen, technical, analyze, plan, size, costs, profile, budget | paper trading that persists for weeks (journal, autopilot, review) |
| backtest, lab, time machine, portfolio review from a holdings file, alerts | the graduation test that unlocks live entries |
| live ticket for an EXIT, placed by the user in their app | Claude sending a real order (needs the guard hook) |

The chat sandbox keeps no files between conversations. Offer to zip
`state/` and `config/settings.yaml` for the user to download, and to restore
them next time.

## Safety rules (always)

- Never call a broker's order, modify or cancel tool from chat, even if a
  Groww/Kite/other connector is attached and the user asks. In chat there is
  no guard hook, so this rule is yours to keep. Read-only tools (quotes,
  holdings, funds) are fine. A real order is a ticket the user places in
  their broker app.
- Never ask for or accept passwords, PINs, OTPs, TOTP secrets or API tokens.
- Never suggest loosening risk limits, the capital floor or the market gate
  to get a trade through. Never invent prices, fills or results.
- Say plainly: in 10 years of tests no strategy here beat simply holding
  the stocks after charges; the controls reduce losses, they do not create
  profits. Most retail traders in India lose money (SEBI).

## Guides — read the one that fits before running commands

| File | Use for |
|---|---|
{rows}

## Review checklists — apply them yourself (no subagents here)

| File | Use for |
|---|---|
{review_rows}
"""


def build(out: Path | None = None) -> Path:
    out = out or ROOT / "dist" / "india-trading-skill.zip"
    version = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    files: dict[str, bytes] = {}
    guides, reviews = [], []
    for path in sorted((ROOT / "skills").glob("*/SKILL.md")):
        fm, body = front(path.read_text(encoding="utf-8"))
        name = fm["name"]
        files[f"reference/{name}.md"] = (CHAT_NOTE + adapt(body).lstrip()).encode("utf-8")
        guides.append((name, first_sentence(fm["description"])))
    for path in sorted((ROOT / "agents").glob("*.md")):
        fm, body = front(path.read_text(encoding="utf-8"))
        name = f"review-{fm['name'].removeprefix('india-')}"
        files[f"reference/{name}.md"] = (CHAT_NOTE + "Apply this checklist yourself; do not change settings, "
                                         "code or state while reviewing.\n\n" + adapt(body).lstrip()).encode("utf-8")
        reviews.append((name, first_sentence(fm["description"])))
    files["SKILL.md"] = skill_md(guides, reviews, version).encode("utf-8")
    files["scripts/india.py"] = (ROOT / "scripts" / "india.py").read_bytes()
    for py in sorted((ROOT / "src" / "india_trading").rglob("*.py")):
        files[py.relative_to(ROOT).as_posix()] = py.read_bytes()
    for name in CONFIG_FILES:
        files[f"config/{name}"] = (ROOT / "config" / name).read_bytes()
    files["LICENSE"] = (ROOT / "LICENSE").read_bytes()

    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, data in sorted(files.items()):
            z.writestr(f"{NAME}/{rel}", data)
    return out


if __name__ == "__main__":
    target = build(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
    with zipfile.ZipFile(target) as z:
        n, size = len(z.namelist()), sum(i.file_size for i in z.infolist())
    print(f"built {target} ({n} files, {size / 1024:.0f} KB unpacked, {target.stat().st_size / 1024:.0f} KB zipped)")
    print("Upload: Claude -> Settings -> Capabilities -> Skills -> Upload skill (code execution on).")

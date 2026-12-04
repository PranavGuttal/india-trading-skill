"""Live broker adapter, any broker — deliberately NOT wired to a live endpoint.

Why every method raises UnsupportedOperation:

* Broker MCP servers (Groww https://mcp.groww.in/mcp, Zerodha's Kite MCP, ...)
  are tool servers that Claude calls inside a chat, after the user signs in
  through the broker's own login page. This Python process cannot call them,
  and their tool names and schemas must be read from the real connector, never
  guessed.
* Broker trading APIs (Groww Trade API, Kite Connect, ...) are separate,
  token-based, often paid APIs. None is configured here, and this toolkit never
  stores broker tokens.

How a broker is used instead (see docs/BROKERS.md):
  1. In Claude, with the broker's connector enabled, the skills list the actual
     MCP tools first and use read-only ones (holdings, positions, quotes).
  2. A live order is an approved ticket that Claude sends through the classified
     order tool under the guard hook (Claude Code only), or that the user places
     themselves in the broker's app (works anywhere, any broker).
"""
from __future__ import annotations

from typing import Optional

import pandas as pd

from ..models import Order, OrderIntent, Position, Quote
from ..risk.manager import AccountState
from .base import BrokerAdapter, UnsupportedOperation

_WHY = (
    "not available: this Python process never talks to a broker. Use your broker's connector inside "
    "Claude (guard-checked), or place orders yourself in the broker's app from the ticket. See docs/BROKERS.md."
)


class ConnectorAdapter(BrokerAdapter):
    name = "broker-connector"
    is_live = True

    def _no(self, op: str):
        raise UnsupportedOperation(f"ConnectorAdapter.{op}: {_WHY}")

    def get_quote(self, symbol: str) -> Quote:
        self._no("get_quote")

    def get_historical_bars(self, symbol: str, days: int) -> pd.DataFrame:
        self._no("get_historical_bars")

    def get_instrument_details(self, symbol: str) -> dict:
        self._no("get_instrument_details")

    def get_account_state(self, trade_date: str) -> AccountState:
        self._no("get_account_state")

    def get_positions(self) -> list[Position]:
        self._no("get_positions")

    def get_order_status(self, intent_id: str) -> Optional[Order]:
        self._no("get_order_status")

    def place_order(self, intent: OrderIntent) -> Order:
        self._no("place_order")

    def cancel_order(self, intent_id: str) -> Order:
        self._no("cancel_order")

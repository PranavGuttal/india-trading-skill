"""The live guard treats every broker's connector the same way as Groww's."""
import pytest

from india_trading.live.guard import decide, load_tools, tools_file
from india_trading.live.ledger import LiveLedger
from tests.safety.test_live_lock import NOW, TOOLS, _decision, live_settings


@pytest.mark.parametrize("tool", [
    "mcp__kite__get_holdings", "mcp__claude_ai_Zerodha_Kite__get_quotes", "mcp__upstox__positions",
    "mcp__angelone__ltp", "mcp__dhan__funds", "mcp__fyers__profile",
])
def test_unclassified_tools_of_any_known_broker_are_denied(tmp_path, settings, tool):
    out = decide({"tool_name": tool, "tool_input": {}}, live_settings(settings), TOOLS,
                 LiveLedger(tmp_path / "live.db"), NOW)
    assert _decision(out) == "deny" and "broker_tools.yaml" in out["hookSpecificOutput"]["permissionDecisionReason"]


def test_a_classified_read_only_kite_tool_passes(tmp_path, settings):
    tools = {**TOOLS, "read_only": {"mcp__kite__get_holdings"}}
    assert decide({"tool_name": "mcp__kite__get_holdings", "tool_input": {}}, settings, tools,
                  LiveLedger(tmp_path / "live.db"), NOW) == {}


def test_broker_word_in_the_tool_name_only_is_not_a_broker(tmp_path, settings):
    # "dhan" inside a tool name of an unrelated server must not trip the broker rule
    assert decide({"tool_name": "mcp__notes__dhanteras_list", "tool_input": {}}, settings, TOOLS,
                  LiveLedger(tmp_path / "live.db"), NOW) == {}


def test_tools_file_prefers_broker_tools_then_legacy_groww_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "config").mkdir()
    legacy = tmp_path / "config" / "groww_tools.yaml"
    legacy.write_text("read_only: [mcp__groww__holdings]\n", encoding="utf-8")
    assert tools_file().name == "groww_tools.yaml"
    assert load_tools()["read_only"] == {"mcp__groww__holdings"}
    (tmp_path / "config" / "broker_tools.yaml").write_text("read_only: [mcp__kite__holdings]\n", encoding="utf-8")
    assert load_tools()["read_only"] == {"mcp__kite__holdings"}

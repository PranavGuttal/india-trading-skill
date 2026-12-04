"""The Claude chat edition (one uploadable skill) is well-formed, carries no
personal files, documents only real commands, and runs outside Claude Code."""
import os
import re
import shlex
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import yaml

from india_trading.cli import build_parser

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import build_chat_skill  # noqa: E402

RUN = build_chat_skill.CHAT_RUN


@pytest.fixture(scope="module")
def skill(tmp_path_factory):
    out = tmp_path_factory.mktemp("dist") / "india-trading-skill.zip"
    build_chat_skill.build(out)
    with zipfile.ZipFile(out) as z:
        texts = {n: z.read(n).decode("utf-8") for n in z.namelist() if n.endswith((".md", ".py", ".yaml"))}
        z.extractall(out.parent / "x")
    return out.parent / "x" / "india-trading", texts


def test_one_folder_with_valid_frontmatter(skill):
    folder, texts = skill
    assert all(n.startswith("india-trading/") for n in texts)
    fm = yaml.safe_load(texts["india-trading/SKILL.md"].split("---\n")[1])
    assert fm["name"] == "india-trading" and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fm["name"])
    assert 200 <= len(fm["description"]) <= 1024
    assert len(texts["india-trading/SKILL.md"].splitlines()) < 500


def test_no_personal_or_plugin_only_files(skill):
    _, texts = skill
    names = set(texts)
    assert "india-trading/config/settings.yaml" not in names
    assert not any("__pycache__" in n or "/state/" in n or "/data/" in n or "/tests/" in n for n in names)
    guides = [t for n, t in texts.items() if n.endswith(".md")]
    assert not any("${CLAUDE_PLUGIN_ROOT}" in t for t in guides)
    assert not any("--send-via claude|app" in t for t in guides)      # chat guides offer the app path only


def test_every_reference_guide_is_listed_and_every_command_parses(skill):
    _, texts = skill
    main = texts["india-trading/SKILL.md"]
    refs = [n for n in texts if "/reference/" in n]
    assert len(refs) >= 33
    for n in refs:
        assert f"`reference/{Path(n).name}`" in main, n
    for name, text in texts.items():
        if not name.endswith(".md"):
            continue
        for line in re.findall(re.escape(RUN) + r"([^`\n]*)", text):
            cmd = line.split("#")[0].replace("...", "").strip()
            if not cmd or cmd in ("--setup", "--guard"):
                continue
            try:
                build_parser().parse_args(shlex.split(cmd))
            except SystemExit as e:
                pytest.fail(f"{name}: `{cmd}` does not parse ({e})")


def test_it_runs_outside_claude_code_and_never_offers_a_claude_send(skill, tmp_path):
    folder, _ = skill
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDECODE", "CLAUDE_PLUGIN_ROOT", "CLAUDE_PROJECT_DIR", "INDIA_TRADING_CONFIG")}
    env["PYTHONIOENCODING"] = "utf-8"

    def run(*argv):
        return subprocess.run([sys.executable, str(folder / "scripts" / "india.py"), *argv], cwd=tmp_path, env=env,
                              capture_output=True, text=True, encoding="utf-8", timeout=180)

    r = run("profile", "--broker", "zerodha", "--horizon", "swing")
    assert r.returncode == 0, r.stderr
    assert "Zerodha" in r.stdout and "Swing" in r.stdout
    r = run("live", "status")
    assert "CLAUDE SEND PATH: UNAVAILABLE" in r.stdout, r.stdout + r.stderr
    r = run("costs", "5000", "--broker", "dhan")
    assert r.returncode == 0 and "Traceback" not in r.stderr

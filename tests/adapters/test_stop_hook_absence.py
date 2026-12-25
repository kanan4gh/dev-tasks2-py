"""全ハーネスでStopフックを使わない契約。"""

import json
from pathlib import Path

ROOT = Path(__file__).parents[2]


def test_claude_has_no_stop_hook() -> None:
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert "Stop" not in settings.get("hooks", {})


def test_no_adapter_registers_or_contains_stop_hook() -> None:
    assert not (ROOT / ".codex" / "hooks.json").exists()
    config = json.loads((ROOT / ".kiro" / "agents" / "sdd.json").read_text(encoding="utf-8"))
    assert "hooks" not in config
    for adapter in (".claude", ".codex", ".kiro"):
        assert not (ROOT / adapter / "hooks" / "check_tasklist_complete.py").exists()

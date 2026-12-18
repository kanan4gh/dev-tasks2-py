"""Structural contracts for the derived-project rollout procedure.

派生固有差分(dev-tasks2-py): 正典の同名ファイルにある「展開候補台帳」の検査6件は、
platform-harness 自身の `docs/derived-projects.md` を対象とするため取り込んでいない
(GitHub issue #26 の同期manifestで Exclude に分類)。手順書の契約検査だけを保持する。
platform-harness の release を同期する際は、この差分を温存すること。
"""

from pathlib import Path

ROOT = Path(__file__).parents[2]
PROCEDURE = ROOT / "docs" / "procedures" / "derived-project-rollout.md"


def procedure_text() -> str:
    return PROCEDURE.read_text(encoding="utf-8")


def test_procedure_defines_unit_preflight_and_manifest() -> None:
    text = procedure_text()
    assert "1 platform-harness release × 1 GitHub remote × 1 feature branch × 1 PR" in text
    for value in (
        "対象remote",
        "default branch / OID",
        "dirty / ahead / behind",
        "同期元: platform-harness",
        "作業隔離",
    ):
        assert value in text
    for category in (
        "Preserve",
        "Replace from canonical",
        "Add from canonical",
        "Merge manually",
        "Exclude",
    ):
        assert category in text


def test_preflight_fixes_remote_freshness_and_concurrency_contracts() -> None:
    text = procedure_text()
    for contract in (
        "archive / template状態",
        "remote-tracking refをfetchした日時・方法とcommit OID",
        "active Issue / PR / branch",
        "同期元platform-harness release tagとcommit",
        "clean worktreeまたはclean clone",
    ):
        assert contract in text
    assert "G0で既存PRをマージする、破棄する、新移行へ引き継ぐ" in text
    assert "引継ぎを選んだ後のファイル単位の統合方法だけをG2" in text


def test_procedure_defines_bootstrap_authority_and_handoff() -> None:
    text = procedure_text()
    assert "旧Claude専用ハーネスの通常実行者はClaude Code" in text
    assert "ユーザーがG0とG1で承認した本展開手順" in text
    assert "bootstrap executor" in text
    assert "旧ハーネスを実行したことにしない" in text
    assert "Authority handoff" in text
    assert "新しい`AGENTS.md`と対象エージェント用アダプタ" in text


def test_procedure_protects_dirty_worktrees_and_target_history() -> None:
    text = procedure_text()
    assert "dirtyな既存checkoutを清掃・stash・上書きして移行を始めない" in text
    assert "clean worktreeまたはclean clone" in text
    assert "対象リポジトリ内に独立Issue・steering・feature branch" in text
    assert "永続的ドキュメント" in text
    assert "各具体pathまたは明示した文書sectionをちょうど1分類" in text


def test_procedure_requires_local_and_interactive_validation_without_paid_automation() -> None:
    text = procedure_text()
    assert "local_quality_gate.py" in text
    assert "人がIDEまたは対話型CLI受け入れ" in text
    assert "GitHub Actions自動runと有料LLM headless mode起動が0件" in text
    assert "有料LLM headless modeを必須経路にしない" in text


def test_platform_issue_does_not_modify_derived_project() -> None:
    text = procedure_text()
    assert "台帳登録だけで展開を開始しない" in text
    assert "対象リポジトリで同期用GitHub Issueを作成する" in text

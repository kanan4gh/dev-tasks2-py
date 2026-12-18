"""steering_lint.pyの状態・通常/完了プロファイルを検証する。"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

LINT_PATH = Path(__file__).parents[2] / "scripts" / "steering_lint.py"
ISSUE_URL = "https://github.com/example/repo/issues/1"
TIMESTAMP = "2026-07-28T10:00:00+09:00"


def load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("steering_lint", LINT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


lint_mod = load_module()

REQUIREMENTS = f"# 要求内容\n\n関連Issue: {ISSUE_URL}\n"
# 軽量パスの廃止(#95)より前の形。宣言行・パス判定・使用ハーネス・G3の2項目を持つ
OLD_FORM_REQUIREMENTS = f"""# 要求内容

## 概要

- **関連Issue**: {ISSUE_URL}
- **使用ハーネス**: Claude Code
- **軽量パス**: 適用

## パス判定

- [x] 1. 既存パターンの踏襲のみ

## G3受け入れの要否判定

- **判定**: 不要
- **理由**: 手順書だけを変える
"""
# 廃止の後の形
NEW_FORM_REQUIREMENTS = f"""# 要求内容

## 概要

- **関連Issue**: {ISSUE_URL}

## G3受け入れの要否判定

- **G3受け入れ**: 不要: 手順書だけを変える
"""
REQUIREMENTS_FORMS = pytest.mark.parametrize(
    "requirements", [OLD_FORM_REQUIREMENTS, NEW_FORM_REQUIREMENTS], ids=["old", "new"]
)
RETROSPECTIVE = """## 実装後の振り返り

### 実装完了日

2026-07-28

### 学んだこと

- 具体的な学び
"""


def tasklist(
    state: str | None,
    tasks: str,
    *,
    timestamp: str = TIMESTAMP,
    harness: str = "Codex",
    history: str = "",
    retrospective: str = RETROSPECTIVE,
) -> str:
    state_block = ""
    if state is not None:
        state_block = (
            "## 作業状態\n\n"
            f"- **状態**: {state}\n"
            f"- **状態更新日時**: {timestamp}\n"
            f"- **使用ハーネス**: {harness}\n\n"
        )
    history_block = f"## 作業履歴\n\n{history.strip()}\n\n" if history else ""
    return (
        f"# タスクリスト\n\n{state_block}{history_block}"
        f"## タスク\n\n{tasks.strip()}\n\n{retrospective}"
    )


def pause_record(timestamp: str = TIMESTAMP) -> str:
    return f"""### 中断記録: {timestamp}

- **使用ハーネス**: Codex
- **完了済みの範囲**: フック作成まで
- **未コミット変更**: なし
- **再開位置**: plan_agent.py
- **中断理由**: 今回の学習範囲を終了
"""


def make_steering(
    tmp_path: Path,
    dirname: str,
    *,
    requirements: str | None = REQUIREMENTS,
    design: str | None = "# 設計書\n",
    tasklist_text: str | None = None,
    write_tasklist: bool = True,
) -> Path:
    steering_dir = tmp_path / ".steering" / dirname
    steering_dir.mkdir(parents=True)
    if requirements is not None:
        (steering_dir / "requirements.md").write_text(requirements, encoding="utf-8")
    if design is not None:
        (steering_dir / "design.md").write_text(design, encoding="utf-8")
    if tasklist_text is None:
        tasklist_text = tasklist("complete", "- [x] done")
    if write_tasklist:
        (steering_dir / "tasklist.md").write_text(tasklist_text, encoding="utf-8")
    return steering_dir


def ids(violations: list) -> list[str]:
    return [violation.check_id for violation in violations]


def test_clean_complete_steering_has_no_violations(tmp_path: Path) -> None:
    make_steering(tmp_path, "20260728-complete")
    assert lint_mod.lint(tmp_path) == []


def test_non_dated_dirs_are_ignored(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "example",
        requirements="no issue",
        tasklist_text=tasklist("active", "- [ ] ignored"),
    )
    assert lint_mod.lint(tmp_path) == []


def test_c1_requires_three_files_for_normal_path(tmp_path: Path) -> None:
    make_steering(tmp_path, "20260728-missing", design=None, write_tasklist=False)
    violations = lint_mod.lint(tmp_path)
    assert ids(violations) == ["C1", "C1"]
    assert "design.md" in violations[0].message
    assert "tasklist.md" in violations[1].message


@REQUIREMENTS_FORMS
def test_c1_allows_missing_design_for_finished_history(
    tmp_path: Path, requirements: str
) -> None:
    make_steering(tmp_path, "20260728-history", requirements=requirements, design=None)
    make_steering(
        tmp_path,
        "20260729-legacy-history",
        requirements=requirements,
        design=None,
        tasklist_text=tasklist(None, "- [x] done"),
    )
    assert lint_mod.lint(tmp_path) == []


@REQUIREMENTS_FORMS
def test_c1_requires_design_while_work_is_unfinished(
    tmp_path: Path, requirements: str
) -> None:
    # 宣言行(旧い形)は読まない。作業中のステアリングには design.md が要る
    make_steering(
        tmp_path,
        "20260728-active",
        requirements=requirements,
        design=None,
        tasklist_text=tasklist("active", "- [ ] next"),
    )
    make_steering(
        tmp_path,
        "20260729-paused",
        requirements=requirements,
        design=None,
        tasklist_text=tasklist("paused", "- [ ] next", history=pause_record()),
    )
    violations = lint_mod.lint(tmp_path)
    assert ids(violations) == ["C1", "C1"]
    assert all("design.md" in violation.message for violation in violations)


@REQUIREMENTS_FORMS
def test_c1_requires_design_for_completion_target(
    tmp_path: Path, requirements: str
) -> None:
    target = make_steering(
        tmp_path, "20260728-target", requirements=requirements, design=None
    )
    violations = lint_mod.lint(tmp_path, completion_target=target)
    assert ids(violations) == ["C1"]
    assert "design.md" in violations[0].message


def test_c2_requires_issue_url(tmp_path: Path) -> None:
    make_steering(tmp_path, "20260728-no-issue", requirements="# 要求内容\n")
    assert ids(lint_mod.lint(tmp_path)) == ["C2"]


def test_c3_active_with_incomplete_tasks_passes(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-active",
        tasklist_text=tasklist("active", "- [x] done\n- [ ] next"),
    )
    assert lint_mod.lint(tmp_path) == []


def test_c3_paused_with_incomplete_tasks_and_record_passes(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-paused",
        tasklist_text=tasklist(
            "paused",
            "- [x] done\n- [ ] next",
            history=pause_record(),
        ),
    )
    assert lint_mod.lint(tmp_path) == []


def test_c3_complete_with_incomplete_reports_once(tmp_path: Path) -> None:
    steering = make_steering(
        tmp_path,
        "20260728-invalid-complete",
        tasklist_text=tasklist("complete", "- [x] done\n- [ ] next"),
    )
    violations = lint_mod.lint(tmp_path, completion_target=steering)
    assert ids(violations) == ["C3"]
    assert "1件" in violations[0].message


def test_c3_paused_without_incomplete_requires_complete_transition(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-empty-paused",
        tasklist_text=tasklist("paused", "- [x] done", history=pause_record()),
    )
    assert ids(lint_mod.lint(tmp_path)) == ["C3"]


def test_c3_legacy_complete_is_backward_compatible(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-legacy-complete",
        tasklist_text=tasklist(None, "- [x] done"),
    )
    assert lint_mod.lint(tmp_path) == []


def test_c3_legacy_incomplete_requires_state_classification(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-legacy-active",
        tasklist_text=tasklist(None, "- [x] done\n- [ ] next"),
    )
    violations = lint_mod.lint(tmp_path)
    assert ids(violations) == ["C3"]
    assert "作業状態" in violations[0].message


@pytest.mark.parametrize(
    ("state_block", "message"),
    [
        (
            "## 作業状態\n\n"
            "- **状態**: unknown\n"
            f"- **状態更新日時**: {TIMESTAMP}\n"
            "- **使用ハーネス**: Codex\n",
            "未知の状態",
        ),
        (
            "## 作業状態\n\n"
            "- **状態**: active\n"
            "- **状態更新日時**: 2026-07-28\n"
            "- **使用ハーネス**: Codex\n",
            "タイムゾーン付きISO 8601",
        ),
    ],
)
def test_c3_rejects_invalid_state_metadata(
    tmp_path: Path, state_block: str, message: str
) -> None:
    text = f"# タスクリスト\n\n{state_block}\n- [ ] next\n\n{RETROSPECTIVE}"
    make_steering(tmp_path, "20260728-invalid-state", tasklist_text=text)
    violations = lint_mod.lint(tmp_path)
    assert ids(violations) == ["C3"]
    assert message in violations[0].message


def test_c3_rejects_duplicate_state_sections(tmp_path: Path) -> None:
    duplicated = tasklist("active", "- [ ] next")
    duplicate_block = (
        "\n## 作業状態\n\n"
        "- **状態**: active\n"
        f"- **状態更新日時**: {TIMESTAMP}\n"
        "- **使用ハーネス**: Codex\n"
    )
    make_steering(
        tmp_path,
        "20260728-duplicate-state",
        tasklist_text=duplicated + duplicate_block,
    )
    violations = lint_mod.lint(tmp_path)
    assert ids(violations) == ["C3"]
    assert "複数" in violations[0].message


def test_c4_complete_requires_retrospective(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-no-retro",
        tasklist_text=tasklist("complete", "- [x] done", retrospective=""),
    )
    assert ids(lint_mod.lint(tmp_path)) == ["C4"]


def test_c4_complete_rejects_empty_retrospective(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-empty-retro",
        tasklist_text=tasklist(
            "complete",
            "- [x] done",
            retrospective="## 実装後の振り返り\n\n### 実装完了日\n",
        ),
    )
    violations = lint_mod.lint(tmp_path)
    assert ids(violations) == ["C4"]
    assert "未記入" in violations[0].message


def test_c4_complete_rejects_retrospective_placeholder(tmp_path: Path) -> None:
    retrospective = "## 実装後の振り返り\n\n### 実装完了日\n\n{YYYY-MM-DD}\n"
    make_steering(
        tmp_path,
        "20260728-placeholder",
        tasklist_text=tasklist(
            "complete",
            "- [x] done",
            retrospective=retrospective,
        ),
    )
    assert ids(lint_mod.lint(tmp_path)) == ["C4"]


def test_c4_allows_placeholder_inside_inline_code(tmp_path: Path) -> None:
    """Issue #55の再現記述。コード片の引用を未置換プレースホルダと誤検出しない。"""
    retrospective = (
        "## 実装後の振り返り\n\n### 学んだこと\n\n"
        "- storage_factory のキーをフルパス、ファイルを `{parent}_{name}` "
        "のユニーク名に変更して解決\n"
    )
    make_steering(
        tmp_path,
        "20260829-inline-code",
        tasklist_text=tasklist("complete", "- [x] done", retrospective=retrospective),
    )
    assert lint_mod.lint(tmp_path) == []


def test_c4_rejects_bare_placeholder_beside_inline_code(tmp_path: Path) -> None:
    """インラインコードの外に残った裸のプレースホルダは従来どおり違反にする。"""
    retrospective = (
        "## 実装後の振り返り\n\n### 学んだこと\n\n"
        "- `{parent}` は引用だが {YYYY-MM-DD} は未置換\n"
    )
    make_steering(
        tmp_path,
        "20260829-bare-placeholder",
        tasklist_text=tasklist("complete", "- [x] done", retrospective=retrospective),
    )
    violations = lint_mod.lint(tmp_path)
    assert ids(violations) == ["C4"]
    assert "{YYYY-MM-DD}" in violations[0].message
    assert "{parent}" not in violations[0].message


def test_c4_allows_placeholder_inside_code_fence(tmp_path: Path) -> None:
    """振り返りのフェンス付きコードブロックも検査対象外にする。"""
    retrospective = (
        "## 実装後の振り返り\n\n### 学んだこと\n\n"
        "```python\n"
        'd = {"key": 1}\n'
        "```\n"
    )
    make_steering(
        tmp_path,
        "20260829-fenced-code",
        tasklist_text=tasklist("complete", "- [x] done", retrospective=retrospective),
    )
    assert lint_mod.lint(tmp_path) == []


def test_c4_rejects_placeholder_after_unclosed_code_fence(tmp_path: Path) -> None:
    """閉じていないフェンスで以降を空行化すると検出漏れになるため除外しない。"""
    retrospective = (
        "## 実装後の振り返り\n\n"
        "```python\n"
        "d = 1\n\n"
        "### 学んだこと\n\n{YYYY-MM-DD}\n"
    )
    make_steering(
        tmp_path,
        "20260829-unclosed-fence",
        tasklist_text=tasklist("complete", "- [x] done", retrospective=retrospective),
    )
    assert ids(lint_mod.lint(tmp_path)) == ["C4"]


def test_c4_rejects_placeholder_after_unclosed_backtick(tmp_path: Path) -> None:
    """閉じていないバッククォートでは除外せず、安全側で違反にする。"""
    retrospective = (
        "## 実装後の振り返り\n\n### 学んだこと\n\n- `{YYYY-MM-DD} 閉じていない\n"
    )
    make_steering(
        tmp_path,
        "20260829-unclosed-backtick",
        tasklist_text=tasklist("complete", "- [x] done", retrospective=retrospective),
    )
    assert ids(lint_mod.lint(tmp_path)) == ["C4"]


def test_c4_is_deferred_for_active_state(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-active-placeholder",
        tasklist_text=tasklist(
            "active",
            "- [x] done\n- [ ] next",
            retrospective="## 実装後の振り返り\n\n{YYYY-MM-DD}\n",
        ),
    )
    assert lint_mod.lint(tmp_path) == []


def test_c5_paused_requires_matching_record(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-paused-no-record",
        tasklist_text=tasklist("paused", "- [ ] next"),
    )
    assert ids(lint_mod.lint(tmp_path)) == ["C5"]


def test_c5_rejects_record_for_stale_timestamp(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-paused-stale",
        tasklist_text=tasklist(
            "paused",
            "- [ ] next",
            history=pause_record("2026-07-27T10:00:00+09:00"),
        ),
    )
    assert ids(lint_mod.lint(tmp_path)) == ["C5"]


def test_c5_reports_missing_record_fields(tmp_path: Path) -> None:
    history = f"""### 中断記録: {TIMESTAMP}

- **使用ハーネス**: Codex
"""
    make_steering(
        tmp_path,
        "20260728-paused-partial",
        tasklist_text=tasklist("paused", "- [ ] next", history=history),
    )
    violations = lint_mod.lint(tmp_path)
    assert ids(violations) == ["C5"]
    assert "再開位置" in violations[0].message


def test_g1_active_target_reports_only_completion_policy(tmp_path: Path) -> None:
    target = make_steering(
        tmp_path,
        "20260728-active-target",
        tasklist_text=tasklist("active", "- [x] done\n- [ ] next"),
    )
    violations = lint_mod.lint(tmp_path, completion_target=target)
    assert ids(violations) == ["G1"]


def test_g1_paused_target_reports_only_completion_policy_when_record_valid(
    tmp_path: Path,
) -> None:
    target = make_steering(
        tmp_path,
        "20260728-paused-target",
        tasklist_text=tasklist(
            "paused",
            "- [x] done\n- [ ] next",
            history=pause_record(),
        ),
    )
    violations = lint_mod.lint(tmp_path, completion_target=target)
    assert ids(violations) == ["G1"]


def test_c5_uses_latest_pause_record_when_timestamps_match(tmp_path: Path) -> None:
    incomplete_latest = f"""### 中断記録: {TIMESTAMP}

- **使用ハーネス**: Codex
- **再開位置**: next
"""
    steering = make_steering(
        tmp_path,
        "20260728-latest-pause",
        tasklist_text=tasklist(
            "paused",
            "- [x] done\n- [ ] next",
            history=f"{pause_record()}\n{incomplete_latest}",
        ),
    )
    violations = lint_mod.lint(tmp_path)
    assert ids(violations) == ["C5"]
    assert violations[0].directory == steering.name


def test_completion_target_passes_with_historical_paused_steering(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260727-paused-history",
        tasklist_text=tasklist(
            "paused",
            "- [x] done\n- [ ] later",
            history=pause_record(),
        ),
    )
    target = make_steering(tmp_path, "20260728-complete-target")
    assert lint_mod.lint(tmp_path, completion_target=target) == []


def test_c3_is_called_once_per_directory_in_completion_profile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = make_steering(tmp_path, "20260728-target")
    calls: list[str] = []
    original = lint_mod.check_task_state

    def counted(steering_dir: Path, context: object | None = None) -> list:
        calls.append(steering_dir.name)
        return original(steering_dir, context)

    monkeypatch.setattr(lint_mod, "check_task_state", counted)
    assert lint_mod.lint(tmp_path, completion_target=target) == []
    assert calls == ["20260728-target"]


def test_lint_reads_each_tasklist_once_in_completion_profile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = make_steering(tmp_path, "20260728-single-read")
    tasklist_path = target / "tasklist.md"
    reads = 0
    original = Path.read_text

    def counted(
        path: Path, encoding: str | None = None, errors: str | None = None
    ) -> str:
        nonlocal reads
        if path == tasklist_path:
            reads += 1
        return original(path, encoding=encoding, errors=errors)

    monkeypatch.setattr(Path, "read_text", counted)
    assert lint_mod.lint(tmp_path, completion_target=target) == []
    assert reads == 1


def test_resolve_completion_target_uses_latest_dated_directory(tmp_path: Path) -> None:
    make_steering(tmp_path, "20260727-old")
    expected = make_steering(tmp_path, "20260728-new")
    make_steering(tmp_path, "example")
    assert lint_mod.resolve_completion_target(tmp_path, "latest") == expected


def test_resolve_completion_target_returns_none_without_dated_directories(
    tmp_path: Path,
) -> None:
    make_steering(tmp_path, "example")
    assert lint_mod.resolve_completion_target(tmp_path, "latest") is None


def test_resolve_completion_target_rejects_explicit_target_without_dated_directories(
    tmp_path: Path,
) -> None:
    make_steering(tmp_path, "example")
    with pytest.raises(ValueError, match="見つかりません"):
        lint_mod.resolve_completion_target(tmp_path, "20260728-missing")


def run_cli(project_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(LINT_PATH), str(project_root), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def run_git(root: Path, *args: str) -> None:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
         "-c", "commit.gpgsign=false", *args],
        cwd=root,
        env=env,
        capture_output=True,
        check=True,
    )


def test_completion_profile_checks_branch_changes_and_keeps_history(tmp_path: Path) -> None:
    run_git(tmp_path, "init", "-b", "main")
    make_steering(tmp_path, "20260701-history", design=None)
    edited = make_steering(tmp_path, "20260702-edited")
    explicit = make_steering(
        tmp_path, "20260703-explicit", tasklist_text=tasklist("active", "- [ ] next")
    )
    run_git(tmp_path, "add", ".")
    run_git(tmp_path, "commit", "-m", "base")
    run_git(tmp_path, "switch", "-c", "feature/check-steering")
    older = make_steering(tmp_path, "20260704-older", design=None)
    latest = make_steering(tmp_path, "20260705-latest", design=None)
    run_git(tmp_path, "add", str(older), str(latest))
    run_git(tmp_path, "commit", "-m", "finish two steering entries")
    (edited / "design.md").unlink()
    untracked = make_steering(tmp_path, "20260706-untracked", design=None)

    result = run_cli(tmp_path, "--require-complete", latest.name, "--include-changed")
    assert result.returncode == 1, result.stderr
    assert result.stdout.count("[C1]") == 4
    assert all(path.name in result.stdout for path in (edited, older, latest, untracked))
    assert "20260701-history" not in result.stdout

    result = run_cli(tmp_path, "--require-complete", explicit.name, "--include-changed")
    assert result.returncode == 1
    assert f"[G1] .steering/{explicit.name}/" in result.stdout


@pytest.mark.parametrize("initial_commit", [False, True])
def test_completion_profile_with_no_base_in_initial_repository(
    tmp_path: Path, initial_commit: bool
) -> None:
    run_git(tmp_path, "init", "-b", "distribution-check")
    first = make_steering(tmp_path, "20260701-initial", design=None)
    selected = make_steering(tmp_path, "20260702-selected")
    run_git(tmp_path, "add", str(first))
    if initial_commit:
        run_git(tmp_path, "commit", "-m", "initial snapshot")
    staged = make_steering(tmp_path, "20260703-staged", design=None)
    run_git(tmp_path, "add", str(staged))
    untracked = make_steering(tmp_path, "20260704-untracked", design=None)

    result = run_cli(tmp_path, "--require-complete", selected.name, "--include-changed")
    assert result.returncode == 1, result.stderr
    assert result.stdout.count("[C1]") == 3
    assert all(path.name in result.stdout for path in (first, staged, untracked))

    for entry in (first, staged, untracked):
        (entry / "design.md").write_text("# 設計書\n", encoding="utf-8")
    result = run_cli(tmp_path, "--require-complete", selected.name, "--include-changed")
    assert result.returncode == 0, result.stderr


def test_completion_profile_requires_valid_base_outside_initial_repository(tmp_path: Path) -> None:
    run_git(tmp_path, "init", "-b", "topic")
    entry = make_steering(tmp_path, "20260701-entry")
    run_git(tmp_path, "add", ".")
    run_git(tmp_path, "commit", "-m", "initial snapshot")
    args = ("--require-complete", entry.name, "--include-changed")
    assert run_cli(tmp_path, *args, "--base=does-not-exist").returncode == 2
    run_git(tmp_path, "commit", "--allow-empty", "-m", "follow-up")
    assert run_cli(tmp_path, *args).returncode == 2
    assert run_cli(tmp_path, *args, "--base=HEAD^").returncode == 0


def test_completion_profile_uses_project_root_with_inherited_git_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = tmp_path / "other"
    other.mkdir()
    run_git(other, "init", "-b", "main")
    run_git(other, "commit", "--allow-empty", "-m", "other repository")
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    root = tmp_path / "project"
    root.mkdir()
    run_git(root, "init", "-b", "main")
    run_git(root, "commit", "--allow-empty", "-m", "project baseline")
    run_git(root, "branch", "project-base")
    bad = make_steering(root, "20260701-bad", design=None)
    selected = make_steering(root, "20260702-selected")
    result = run_cli(
        root, "--require-complete", selected.name, "--include-changed", "--base=project-base"
    )
    assert result.returncode == 1, result.stderr
    assert f"[C1] .steering/{bad.name}/" in result.stdout
    assert {entry.name for entry in other.iterdir()} == {".git"}
    assert (root / ".git" / "HEAD").is_file()


def test_cli_normal_and_completion_profiles(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "20260728-active",
        tasklist_text=tasklist("active", "- [ ] next"),
    )
    assert run_cli(tmp_path).returncode == 0
    completion = run_cli(tmp_path, "--require-complete")
    assert completion.returncode == 1
    assert "[G1]" in completion.stdout
    assert "[C3]" not in completion.stdout


def test_cli_rejects_unknown_completion_target(tmp_path: Path) -> None:
    make_steering(tmp_path, "20260728-existing")
    result = run_cli(tmp_path, "--require-complete", "20260728-missing")
    assert result.returncode == 2
    assert "見つかりません" in result.stderr


ZERO_DATED_SKIP_MESSAGE = "steering lint: 完了検査をスキップしました（日付付きのステアリングが0件）"


def test_cli_skips_completion_check_without_dated_directories(tmp_path: Path) -> None:
    make_steering(
        tmp_path,
        "example",
        requirements="no issue",
        tasklist_text=tasklist("active", "- [ ] ignored"),
    )
    result = run_cli(tmp_path, "--require-complete")
    assert result.returncode == 0
    assert result.stdout.splitlines() == [ZERO_DATED_SKIP_MESSAGE]
    assert result.stderr == ""


def test_cli_rejects_explicit_target_without_dated_directories(tmp_path: Path) -> None:
    make_steering(tmp_path, "example")
    result = run_cli(tmp_path, "--require-complete", "20260728-missing")
    assert result.returncode == 2
    assert "見つかりません" in result.stderr
    assert "スキップ" not in result.stdout


def test_cli_rejects_latest_target_without_steering_root(tmp_path: Path) -> None:
    result = run_cli(tmp_path, "--require-complete")
    assert result.returncode == 2
    assert ".steering" in result.stderr
    assert "スキップ" not in result.stdout


def test_cli_normal_profile_does_not_print_skip_without_dated_directories(
    tmp_path: Path,
) -> None:
    make_steering(tmp_path, "example")
    result = run_cli(tmp_path)
    assert result.returncode == 0
    assert result.stdout == ""


def test_find_incomplete_tasks_includes_fenced_examples() -> None:
    assert lint_mod.find_incomplete_tasks("```\n- [ ] example\n```\n") == ["example"]


# --- 「最新のステアリング」の選択(select_latest_steering) ---
# 派生プロジェクトの R2'(2026-12-06): 同じ日付の complete と active で、名前順だと complete を選んだ


def make_r2_steerings(tmp_path: Path) -> tuple[Path, Path]:
    """名前順では後になる complete と、作業中の active を同じ日付に置く。"""
    done = make_steering(tmp_path, "20261206-tech-stack-switch")
    active = make_steering(
        tmp_path,
        "20261206-task-mvp",
        tasklist_text=tasklist("active", "- [x] done\n- [ ] next"),
    )
    return done, active


def test_select_latest_prefers_active_over_later_named_finished(tmp_path: Path) -> None:
    _, active = make_r2_steerings(tmp_path)
    assert lint_mod.select_latest_steering(tmp_path) == active


def test_select_latest_prefers_paused_over_later_finished(tmp_path: Path) -> None:
    paused = make_steering(
        tmp_path,
        "20261205-paused",
        tasklist_text=tasklist("paused", "- [ ] next", history=pause_record()),
    )
    make_steering(tmp_path, "20261206-finished")
    assert lint_mod.select_latest_steering(tmp_path) == paused


def test_select_latest_uses_max_name_among_unfinished(tmp_path: Path) -> None:
    make_steering(tmp_path, "20261206-a", tasklist_text=tasklist("active", "- [ ] a"))
    expected = make_steering(
        tmp_path, "20261206-b", tasklist_text=tasklist("active", "- [ ] b")
    )
    make_steering(tmp_path, "20261206-c")
    assert lint_mod.select_latest_steering(tmp_path) == expected


def test_select_latest_falls_back_to_max_name_without_unfinished(tmp_path: Path) -> None:
    make_steering(tmp_path, "20261205-old")
    expected = make_steering(tmp_path, "20261206-new")
    make_steering(tmp_path, "example", tasklist_text=tasklist("active", "- [ ] sample"))
    assert lint_mod.select_latest_steering(tmp_path) == expected


def test_select_latest_does_not_prefer_legacy_tasklist_with_unchecked_rows(
    tmp_path: Path,
) -> None:
    # 状態の欄がない旧形式は、未完了の行があっても優先しない
    make_steering(tmp_path, "20261205-legacy", tasklist_text=tasklist(None, "- [ ] old"))
    expected = make_steering(tmp_path, "20261206-finished")
    assert lint_mod.select_latest_steering(tmp_path) == expected


def test_select_latest_prefers_active_over_later_legacy_with_unchecked_rows(
    tmp_path: Path,
) -> None:
    expected = make_steering(
        tmp_path, "20261205-active", tasklist_text=tasklist("active", "- [ ] next")
    )
    make_steering(tmp_path, "20261206-legacy", tasklist_text=tasklist(None, "- [ ] old"))
    assert lint_mod.select_latest_steering(tmp_path) == expected


def test_select_latest_keeps_legacy_as_fallback_when_it_is_max_name(
    tmp_path: Path,
) -> None:
    make_steering(tmp_path, "20261205-finished")
    expected = make_steering(
        tmp_path, "20261206-legacy", tasklist_text=tasklist(None, "- [ ] old")
    )
    assert lint_mod.select_latest_steering(tmp_path) == expected


def test_select_latest_prefers_declared_active_with_format_error(tmp_path: Path) -> None:
    # 状態更新日時の書式が誤っていても、active の宣言は優先する(誤りは通常規則C3が報告する)
    expected = make_steering(
        tmp_path,
        "20261206-active",
        tasklist_text=tasklist("active", "- [ ] next", timestamp="2026-12-06"),
    )
    make_steering(tmp_path, "20261206-finished")
    assert lint_mod.select_latest_steering(tmp_path) == expected


def test_select_latest_ignores_unknown_state(tmp_path: Path) -> None:
    make_steering(tmp_path, "20261205-unknown", tasklist_text=tasklist("doing", "- [ ] x"))
    expected = make_steering(tmp_path, "20261206-finished")
    assert lint_mod.select_latest_steering(tmp_path) == expected


def test_select_latest_skips_directory_without_tasklist_for_priority(
    tmp_path: Path,
) -> None:
    expected = make_steering(
        tmp_path, "20261205-active", tasklist_text=tasklist("active", "- [ ] next")
    )
    make_steering(tmp_path, "20261206-no-tasklist", write_tasklist=False)
    assert lint_mod.select_latest_steering(tmp_path) == expected


def test_select_latest_treats_undecodable_tasklist_as_undeclared(tmp_path: Path) -> None:
    broken = make_steering(tmp_path, "20261205-broken")
    (broken / "tasklist.md").write_bytes("- [ ] 古い".encode("shift_jis"))
    expected = make_steering(
        tmp_path, "20261204-active", tasklist_text=tasklist("active", "- [ ] next")
    )
    assert lint_mod.select_latest_steering(tmp_path) == expected


def test_select_latest_returns_none_without_dated_directories(tmp_path: Path) -> None:
    assert lint_mod.select_latest_steering(tmp_path) is None
    make_steering(tmp_path, "example")
    assert lint_mod.select_latest_steering(tmp_path) is None


def test_find_latest_tasklist_uses_selection_rule(tmp_path: Path) -> None:
    _, active = make_r2_steerings(tmp_path)
    assert lint_mod.find_latest_tasklist(tmp_path) == active / "tasklist.md"


def test_find_latest_tasklist_returns_none_when_selected_has_no_tasklist(
    tmp_path: Path,
) -> None:
    make_steering(tmp_path, "20261206-no-tasklist", write_tasklist=False)
    assert lint_mod.find_latest_tasklist(tmp_path) is None


def test_resolve_completion_target_latest_uses_selection_rule(tmp_path: Path) -> None:
    _, active = make_r2_steerings(tmp_path)
    assert lint_mod.resolve_completion_target(tmp_path, "latest") == active


def test_cli_latest_completion_check_catches_same_day_active(tmp_path: Path) -> None:
    # 修正前は名前順で complete を検査し、終了コード0で通っていた
    make_r2_steerings(tmp_path)
    result = run_cli(tmp_path, "--require-complete")
    assert result.returncode == 1
    assert "[G1] .steering/20261206-task-mvp/" in result.stdout

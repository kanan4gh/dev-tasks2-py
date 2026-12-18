"""remind_tasklist_update.py(PostToolUseフック)のユニットテスト。"""

import ast
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).parents[2] / ".claude" / "hooks"
HOOK_PATH = HOOKS_DIR / "remind_tasklist_update.py"
SYSTEM_PYTHON = Path("/usr/bin/python3")
XCODE_SELECT = Path("/usr/bin/xcode-select")

spec = importlib.util.spec_from_file_location("remind_tasklist_update", HOOK_PATH)
assert spec is not None and spec.loader is not None
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)


def make_active_steering(tmp_path: Path) -> None:
    d = tmp_path / ".steering" / "20260709-foo"
    d.mkdir(parents=True)
    (d / "tasklist.md").write_text("- [ ] 未完了タスク\n", encoding="utf-8")


def edit_event(file_path: str) -> dict[str, object]:
    return {"tool_input": {"file_path": file_path}}


def state_path(tmp_path: Path) -> Path:
    return tmp_path / hook.STATE_FILE


def read_count(tmp_path: Path) -> int:
    return json.loads(state_path(tmp_path).read_text(encoding="utf-8"))["count"]


def test_check_counts_up_below_threshold(tmp_path: Path) -> None:
    make_active_steering(tmp_path)
    result = hook.check(edit_event("/repo/src/foo.py"), tmp_path)
    assert result is None
    assert read_count(tmp_path) == 1


def test_check_steering_edit_resets_counter(tmp_path: Path) -> None:
    make_active_steering(tmp_path)
    hook.save_count(state_path(tmp_path), 3)
    result = hook.check(edit_event("/repo/.steering/20260709-foo/tasklist.md"), tmp_path)
    assert result is None
    assert read_count(tmp_path) == 0


def test_check_threshold_reached_reminds_and_resets(tmp_path: Path) -> None:
    make_active_steering(tmp_path)
    hook.save_count(state_path(tmp_path), hook.REMIND_THRESHOLD - 1)
    result = hook.check(edit_event("/repo/src/foo.py"), tmp_path)
    assert result is not None
    assert "tasklist.md" in result["hookSpecificOutput"]["additionalContext"]
    assert read_count(tmp_path) == 0


def test_check_no_active_steering_does_not_count(tmp_path: Path) -> None:
    result = hook.check(edit_event("/repo/src/foo.py"), tmp_path)
    assert result is None
    assert not state_path(tmp_path).exists()


def test_check_completed_steering_does_not_count(tmp_path: Path) -> None:
    d = tmp_path / ".steering" / "20260709-foo"
    d.mkdir(parents=True)
    (d / "tasklist.md").write_text("- [x] 完了済み\n", encoding="utf-8")
    result = hook.check(edit_event("/repo/src/foo.py"), tmp_path)
    assert result is None
    assert not state_path(tmp_path).exists()


def test_check_non_dated_steering_dir_is_not_active(tmp_path: Path) -> None:
    # example/ 等のサンプルディレクトリはアクティブ作業とみなさない
    d = tmp_path / ".steering" / "example"
    d.mkdir(parents=True)
    (d / "tasklist.md").write_text("- [ ] サンプルタスク\n", encoding="utf-8")
    result = hook.check(edit_event("/repo/src/foo.py"), tmp_path)
    assert result is None
    assert not state_path(tmp_path).exists()


def test_check_missing_file_path_returns_none(tmp_path: Path) -> None:
    make_active_steering(tmp_path)
    assert hook.check({"tool_input": {}}, tmp_path) is None
    assert hook.check({}, tmp_path) is None


def test_load_count_broken_state_returns_zero(tmp_path: Path) -> None:
    p = state_path(tmp_path)
    p.parent.mkdir(parents=True)
    p.write_text("not json", encoding="utf-8")
    assert hook.load_count(p) == 0


def test_load_count_negative_value_returns_zero(tmp_path: Path) -> None:
    p = state_path(tmp_path)
    p.parent.mkdir(parents=True)
    p.write_text('{"count": -2}', encoding="utf-8")
    assert hook.load_count(p) == 0


def test_check_recovers_after_broken_state(tmp_path: Path) -> None:
    make_active_steering(tmp_path)
    p = state_path(tmp_path)
    p.parent.mkdir(parents=True)
    p.write_text("{broken", encoding="utf-8")
    result = hook.check(edit_event("/repo/src/foo.py"), tmp_path)
    assert result is None
    assert read_count(tmp_path) == 1


# --- Python 3.9 互換 ---
# フックは uv を経由せず、PATH 上の python3 で起動される(macOS 標準は 3.9)。
# 読み込み時のエラーは main() の fail-open では防げないため、テストで検出する。


def has_future_annotations(tree: ast.Module) -> bool:
    return any(
        isinstance(node, ast.ImportFrom)
        and node.module == "__future__"
        and any(alias.name == "annotations" for alias in node.names)
        for node in tree.body
    )


def skip_unless_system_python_runs() -> None:
    if not SYSTEM_PYTHON.is_file():
        pytest.skip(f"{SYSTEM_PYTHON} がない")
    # Command Line Tools がない macOS では、起動するだけでインストールのダイアログが出る
    if sys.platform == "darwin":
        found = subprocess.run([str(XCODE_SELECT), "-p"], capture_output=True, check=False)
        if found.returncode != 0:
            pytest.skip("Command Line Tools がなく、python3 を起動できない")
    version = subprocess.run(
        [str(SYSTEM_PYTHON), "-c", "import sys; print(sys.version_info >= (3, 9))"],
        capture_output=True,
        text=True,
        check=False,
    )
    # Xcodeのライセンスに未同意などの場合
    if version.returncode != 0:
        pytest.skip(f"{SYSTEM_PYTHON} を起動できない: {version.stderr.strip()}")
    if version.stdout.strip() != "True":
        pytest.skip(f"{SYSTEM_PYTHON} が 3.9 より古い")


@pytest.fixture(params=["current", "system"])
def python(request: pytest.FixtureRequest) -> str:
    if request.param == "current":
        return sys.executable
    skip_unless_system_python_runs()
    return str(SYSTEM_PYTHON)


def run_hook(
    stdin: str,
    launch_root: Path | None,
    *,
    cwd: Path | None = None,
    python: str = sys.executable,
    stdout_encoding: str | None = None,
) -> str:
    """フックを別プロセスで起動し、終了コード0でstderrが空であることを確かめてstdoutを返す。"""
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    if stdout_encoding is not None:
        env["PYTHONIOENCODING"] = stdout_encoding
    if launch_root is not None:
        env["CLAUDE_PROJECT_DIR"] = str(launch_root)
    result = subprocess.run(
        [python, str(HOOK_PATH)],
        input=stdin,
        capture_output=True,
        encoding="utf-8",
        env=env,
        cwd=cwd,
        check=False,
    )
    assert (result.returncode, result.stderr) == (0, "")
    return result.stdout


def run_edit(
    file_path: Path | str,
    launch_root: Path | None,
    python: str = sys.executable,
    stdout_encoding: str | None = None,
) -> str:
    return run_hook(
        json.dumps(edit_event(str(file_path))),
        launch_root,
        python=python,
        stdout_encoding=stdout_encoding,
    )


def assert_reminded(stdout: str) -> None:
    output = json.loads(stdout)["hookSpecificOutput"]
    assert output["hookEventName"] == "PostToolUse"
    assert output["additionalContext"] == hook.REMINDER


def test_hook_scripts_are_loadable_on_python39() -> None:
    scripts = sorted(HOOKS_DIR.glob("*.py"))
    assert scripts
    for path in scripts:
        # feature_version は注釈の `X | None` を検出しないため、future import も要求する
        tree = ast.parse(path.read_text(encoding="utf-8"), feature_version=(3, 9))
        assert has_future_annotations(tree), f"{path.name}: future import がない"


def test_hook_process_reminds_on_fifth_edit(tmp_path: Path, python: str) -> None:
    make_active_steering(tmp_path)
    target = tmp_path / "src" / "foo.py"
    for expected in range(1, hook.REMIND_THRESHOLD):
        assert run_edit(target, tmp_path, python) == ""
        assert read_count(tmp_path) == expected
    assert_reminded(run_edit(target, tmp_path, python))
    assert read_count(tmp_path) == 0


@pytest.mark.parametrize("encoding", ["ascii", "latin-1"])
def test_hook_process_reminds_when_stdout_cannot_encode_japanese(
    tmp_path: Path, python: str, encoding: str
) -> None:
    """日本語を出力できない文字コードでも、リマインドが消えない(Issue #92 の項目8)。"""
    make_active_steering(tmp_path)
    target = tmp_path / "src" / "foo.py"
    for _ in range(1, hook.REMIND_THRESHOLD):
        assert run_edit(target, tmp_path, python, encoding) == ""
    assert_reminded(run_edit(target, tmp_path, python, encoding))


def test_hook_process_steering_edit_resets_counter(tmp_path: Path, python: str) -> None:
    make_active_steering(tmp_path)
    hook.save_count(state_path(tmp_path), 3)
    tasklist = tmp_path / ".steering" / "20260709-foo" / "tasklist.md"
    assert run_edit(tasklist, tmp_path, python) == ""
    assert read_count(tmp_path) == 0


def test_hook_process_without_active_steering_is_silent(tmp_path: Path, python: str) -> None:
    assert run_edit(tmp_path / "src" / "foo.py", tmp_path, python) == ""
    assert not state_path(tmp_path).exists()


@pytest.mark.parametrize(
    "stdin",
    [
        "",
        "{broken",
        "[]",
        "null",
        "{}",
        '{"tool_input": null}',
        '{"tool_input": {}}',
        '{"tool_input": {"file_path": 1}}',
    ],
)
def test_hook_process_unexpected_input_is_silent(
    tmp_path: Path, python: str, stdin: str
) -> None:
    make_active_steering(tmp_path)
    assert run_hook(stdin, tmp_path, python=python) == ""
    assert not state_path(tmp_path).exists()


# --- 作業ツリーの解決 ---


def git(repository: Path, *args: str) -> None:
    # GIT_DIR等を引き継ぐと-Cより優先され、開発者の実際のリポジトリを変更してしまう
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    subprocess.run(
        ("git", "-C", str(repository), *args),
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )


def make_repository(path: Path) -> Path:
    path.mkdir(parents=True)
    git(path, "init", "-b", "main")
    git(path, "config", "user.name", "Hook Test")
    git(path, "config", "user.email", "hook@example.com")
    git(path, "config", "commit.gpgsign", "false")
    git(path, "commit", "--allow-empty", "-m", "init")
    return path


def add_worktree(repository: Path, location: str) -> Path:
    worktree = (
        repository / ".claude" / "worktrees" / "task"
        if location == "inside"
        else repository.parent / "repo-task"
    )
    git(repository, "worktree", "add", str(worktree), "-b", "feature/task")
    return worktree


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    return make_repository(tmp_path / "repo")


@pytest.mark.parametrize("location", ["inside", "outside"])
def test_worktree_edit_uses_worktree_steering(
    repository: Path, location: str, python: str
) -> None:
    worktree = add_worktree(repository, location)
    make_active_steering(worktree)
    hook.save_count(state_path(repository), 2)
    target = worktree / "src" / "foo.py"
    for _ in range(hook.REMIND_THRESHOLD - 1):
        assert run_edit(target, repository, python) == ""
    assert_reminded(run_edit(target, repository, python))
    assert read_count(worktree) == 0
    assert read_count(repository) == 2


@pytest.mark.parametrize("location", ["inside", "outside"])
def test_worktree_steering_edit_resets_only_worktree(repository: Path, location: str) -> None:
    worktree = add_worktree(repository, location)
    make_active_steering(worktree)
    hook.save_count(state_path(worktree), 3)
    hook.save_count(state_path(repository), 2)
    assert run_edit(worktree / ".steering" / "20260709-foo" / "tasklist.md", repository) == ""
    assert read_count(worktree) == 0
    assert read_count(repository) == 2


def test_worktree_without_steering_does_not_use_outer_steering(repository: Path) -> None:
    worktree = add_worktree(repository, "inside")
    make_active_steering(repository)
    assert run_edit(worktree / "src" / "foo.py", repository) == ""
    assert not state_path(worktree).exists()
    assert not state_path(repository).exists()


@pytest.mark.parametrize("location", ["inside", "outside"])
def test_main_checkout_edit_resolves_main(repository: Path, location: str) -> None:
    worktree = add_worktree(repository, location)
    target = repository / "src" / "foo.py"
    assert hook.resolve_project_root(target, repository) == repository
    assert hook.resolve_project_root(target, worktree) == repository


def test_unrelated_repository_is_ignored(tmp_path: Path, repository: Path) -> None:
    make_active_steering(repository)
    other = make_repository(tmp_path / "other")
    make_active_steering(other)
    assert run_edit(other / "src" / "foo.py", repository) == ""
    assert not state_path(other).exists()
    assert not state_path(repository).exists()


def test_unrelated_steering_edit_does_not_reset_counter(
    tmp_path: Path, repository: Path
) -> None:
    hook.save_count(state_path(repository), 3)
    other = make_repository(tmp_path / "other")
    assert run_edit(other / ".steering" / "20260709-foo" / "tasklist.md", repository) == ""
    assert read_count(repository) == 3
    assert not state_path(other).exists()


def test_file_outside_any_repository_is_ignored(tmp_path: Path, repository: Path) -> None:
    make_active_steering(repository)
    assert run_edit(tmp_path / "notes" / "foo.md", repository) == ""
    assert not state_path(repository).exists()


def test_submodule_file_resolves_containing_checkout(repository: Path) -> None:
    modules = repository / ".git" / "modules" / "lib"
    modules.mkdir(parents=True)
    submodule = repository / "lib"
    submodule.mkdir()
    (submodule / ".git").write_text("gitdir: ../.git/modules/lib\n", encoding="utf-8")
    assert hook.git_common_dir(submodule) == modules.resolve()
    assert hook.resolve_project_root(submodule / "foo.py", repository) == repository


def test_git_common_dir_resolves_relative_gitdir(tmp_path: Path) -> None:
    gitdir = tmp_path / "repo" / ".git" / "worktrees" / "task"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n", encoding="utf-8")
    worktree = tmp_path / "task"
    worktree.mkdir()
    (worktree / ".git").write_text("gitdir: ../repo/.git/worktrees/task\n", encoding="utf-8")
    assert hook.git_common_dir(worktree) == (tmp_path / "repo" / ".git").resolve()


@pytest.mark.parametrize("content", [b"", b"broken\n", b"gitdir:\n", b"\xff\xfe"])
def test_git_common_dir_invalid_git_file_returns_none(tmp_path: Path, content: bytes) -> None:
    (tmp_path / ".git").write_bytes(content)
    assert hook.git_common_dir(tmp_path) is None


def test_symlinked_launch_root_matches_real_path(tmp_path: Path, repository: Path) -> None:
    link = tmp_path / "link"
    link.symlink_to(repository, target_is_directory=True)
    assert hook.resolve_project_root(repository / "foo.py", link) == repository


def test_git_helper_ignores_inherited_git_dir(
    tmp_path: Path, repository: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GIT_DIR", str(repository / ".git"))
    before = (repository / ".git" / "config").read_text(encoding="utf-8")
    other = make_repository(tmp_path / "other")
    git(other, "config", "hook.test", "value")
    assert (repository / ".git" / "config").read_text(encoding="utf-8") == before
    assert "[hook]" in (other / ".git" / "config").read_text(encoding="utf-8")


def test_nested_unrelated_repository_is_ignored(repository: Path) -> None:
    make_active_steering(repository)
    hook.save_count(state_path(repository), 3)
    other = make_repository(repository / "vendor" / "other")
    assert run_edit(other / "src" / "foo.py", repository) == ""
    assert run_edit(other / ".steering" / "20260709-foo" / "tasklist.md", repository) == ""
    assert read_count(repository) == 3
    assert not state_path(other).exists()


@pytest.mark.parametrize("content", ["broken\n", "gitdir: /nonexistent/.git/worktrees/task\n"])
def test_unreadable_worktree_metadata_does_not_use_outer_checkout(
    repository: Path, content: str
) -> None:
    worktree = add_worktree(repository, "inside")
    make_active_steering(repository)
    hook.save_count(state_path(repository), 4)
    (worktree / ".git").write_text(content, encoding="utf-8")
    assert run_edit(worktree / "src" / "foo.py", repository) == ""
    assert read_count(repository) == 4
    assert not state_path(worktree).exists()


def test_launch_root_with_invalid_git_file_is_ignored(tmp_path: Path) -> None:
    (tmp_path / ".git").write_text("broken\n", encoding="utf-8")
    assert hook.resolve_project_root(tmp_path / "foo.py", tmp_path) is None


def test_worktree_submodule_resolves_worktree(repository: Path) -> None:
    worktree = add_worktree(repository, "inside")
    modules = repository / ".git" / "worktrees" / "task" / "modules" / "lib"
    modules.mkdir(parents=True)
    submodule = worktree / "lib"
    submodule.mkdir()
    (submodule / ".git").write_text(f"gitdir: {modules}\n", encoding="utf-8")
    assert hook.resolve_project_root(submodule / "foo.py", repository) == worktree


def test_symlinked_edit_uses_real_location(tmp_path: Path, repository: Path) -> None:
    (repository / "src").mkdir()
    into = tmp_path / "into"
    into.symlink_to(repository / "src", target_is_directory=True)
    assert hook.resolve_project_root(into / "foo.py", repository) == repository

    other = make_repository(tmp_path / "other")
    out = repository / "shared"
    out.symlink_to(other, target_is_directory=True)
    assert hook.resolve_project_root(out / "foo.py", repository) is None


def test_differently_cased_launch_root_matches(tmp_path: Path, repository: Path) -> None:
    cased = repository.parent / "REPO"
    if not cased.exists():
        pytest.skip("大文字と小文字を区別するファイルシステム")
    root = hook.resolve_project_root(repository / "foo.py", cased)
    assert root is not None and root.samefile(repository)

    plain = tmp_path / "plain"
    plain.mkdir()
    root = hook.resolve_project_root(plain / "foo.py", tmp_path / "PLAIN")
    assert root is not None and root.samefile(plain)


def test_nested_repository_is_ignored_when_launch_root_is_outside_git(tmp_path: Path) -> None:
    nested = make_repository(tmp_path / "nested")
    assert hook.resolve_project_root(nested / "foo.py", tmp_path) is None


def test_launch_root_outside_git_uses_containment(tmp_path: Path) -> None:
    launch_root = tmp_path / "project"
    launch_root.mkdir()
    assert hook.resolve_project_root(launch_root / "src" / "foo.py", launch_root) == launch_root
    assert hook.resolve_project_root(tmp_path / "foo.py", launch_root) is None
    assert hook.resolve_project_root(launch_root / ".." / "foo.py", launch_root) is None


def test_relative_file_path_is_based_on_launch_root(repository: Path) -> None:
    make_active_steering(repository)
    assert run_edit("src/foo.py", repository) == ""
    assert read_count(repository) == 1


def test_without_project_dir_uses_process_cwd(repository: Path) -> None:
    make_active_steering(repository)
    event = json.dumps(edit_event(str(repository / "src" / "foo.py")))
    assert run_hook(event, None, cwd=repository) == ""
    assert read_count(repository) == 1


# --- 「最新のステアリング」の選択(steering_lint.select_latest_steering への委譲) ---
# 派生プロジェクトの R2'(2026-12-06): 同じ日付の complete と active で、名前順では
# complete を見てしまい、リマインドが一度も注入されなかった

LINT_PATH = Path(__file__).parents[2] / "scripts" / "steering_lint.py"


def write_tasklist(root: Path, dirname: str, state: str | None, tasks: str) -> Path:
    d = root / ".steering" / dirname
    d.mkdir(parents=True)
    state_block = ""
    if state is not None:
        state_block = (
            "## 作業状態\n\n"
            f"- **状態**: {state}\n"
            "- **状態更新日時**: 2026-12-06T10:00:00+09:00\n"
            "- **使用ハーネス**: Claude Code\n\n"
        )
    (d / "tasklist.md").write_text(
        f"# タスクリスト\n\n{state_block}## タスク\n\n{tasks}\n", encoding="utf-8"
    )
    return d


def make_r2_steerings(root: Path) -> None:
    write_tasklist(root, "20261206-tech-stack-switch", "complete", "- [x] 済")
    write_tasklist(root, "20261206-task-mvp", "active", "- [x] 済\n- [ ] 未完了")


def test_hook_process_reminds_with_same_day_finished_and_active(
    tmp_path: Path, python: str
) -> None:
    make_r2_steerings(tmp_path)
    target = tmp_path / "src" / "foo.py"
    for _ in range(1, hook.REMIND_THRESHOLD):
        assert run_edit(target, tmp_path, python) == ""
    assert_reminded(run_edit(target, tmp_path, python))


def test_check_reminds_for_older_active_under_newer_finished(tmp_path: Path) -> None:
    write_tasklist(tmp_path, "20261205-task-mvp", "active", "- [ ] 未完了")
    write_tasklist(tmp_path, "20261206-tech-stack-switch", "complete", "- [x] 済")
    hook.save_count(state_path(tmp_path), hook.REMIND_THRESHOLD - 1)
    assert hook.check(edit_event("/repo/src/foo.py"), tmp_path) is not None


def test_check_legacy_unchecked_rows_under_newer_finished_do_not_count(
    tmp_path: Path,
) -> None:
    # 状態の欄がない古いtasklistの未チェック行で、誤ってリマインドを出さない
    write_tasklist(tmp_path, "20261205-legacy", None, "- [ ] 古い未チェック")
    write_tasklist(tmp_path, "20261206-finished", "complete", "- [x] 済")
    assert hook.check(edit_event("/repo/src/foo.py"), tmp_path) is None
    assert not state_path(tmp_path).exists()


def test_hook_selection_is_delegated_to_steering_lint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert hook.STEERING_LINT_PATH == LINT_PATH.resolve()
    lint = hook.load_steering_lint()
    chosen = write_tasklist(tmp_path, "20261205-chosen", "active", "- [ ] 未完了")
    write_tasklist(tmp_path, "20261206-other", "complete", "- [x] 済")
    assert hook.has_active_steering_work(tmp_path)
    # 選択関数を差し替えると、フックの判定もそれに従う(フックは独自の選択を持たない)
    other = chosen.parent / "20261206-other"
    monkeypatch.setattr(lint, "select_latest_steering", lambda root: other)
    assert not hook.has_active_steering_work(tmp_path)


def test_steering_lint_is_loadable_on_python39() -> None:
    # フックが読み込むため、steering_lintもPython 3.9で解析できなければならない
    tree = ast.parse(LINT_PATH.read_text(encoding="utf-8"), feature_version=(3, 9))
    assert has_future_annotations(tree)


def test_hook_process_without_steering_lint_is_silent(tmp_path: Path, python: str) -> None:
    # scripts/steering_lint.py がないチェックアウトでも、終了コード0で何も出さない(fail-open)
    copied = tmp_path / "checkout" / ".claude" / "hooks" / HOOK_PATH.name
    copied.parent.mkdir(parents=True)
    copied.write_bytes(HOOK_PATH.read_bytes())
    project = tmp_path / "checkout"
    write_tasklist(project, "20261206-task-mvp", "active", "- [ ] 未完了")
    hook.save_count(state_path(project), hook.REMIND_THRESHOLD - 1)
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    env["CLAUDE_PROJECT_DIR"] = str(project)
    result = subprocess.run(
        [python, str(copied)],
        input=json.dumps(edit_event(str(project / "src" / "foo.py"))),
        capture_output=True,
        encoding="utf-8",
        env=env,
        check=False,
    )
    assert (result.returncode, result.stdout, result.stderr) == (0, "", "")

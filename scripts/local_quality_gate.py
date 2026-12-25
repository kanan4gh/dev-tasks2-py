"""Run the complete local, deterministic quality gate without network or LLM calls."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence


@dataclass(frozen=True)
class Command:
    name: str
    argv: tuple[str, ...]


COMMANDS: tuple[Command, ...] = (
    Command("pytest", ("uv", "run", "pytest")),
    Command("ruff", ("uv", "run", "ruff", "check", ".")),
    Command("basedpyright", ("uv", "run", "basedpyright")),
    Command(
        "steering lint",
        ("uv", "run", "python3", "scripts/steering_lint.py", "--require-complete"),
    ),
    # 派生では、ハーネスゾーンが取り込んだリリースと同一であることを確かめる(正典ではスキップ)
    Command(
        "harness checksum lint",
        ("uv", "run", "python3", "scripts/harness_checksum_lint.py"),
    ),
)

Runner = Callable[..., subprocess.CompletedProcess[bytes]]


def commands_for(steering: str | None = None, base: str | None = None) -> tuple[Command, ...]:
    """既定は最新、指定時は明示steeringとPR差分を完了対象にする。"""
    if steering is None:
        return COMMANDS
    options = (steering, "--include-changed")
    if base is not None:
        options += (f"--base={base}",)
    return tuple(
        Command(command.name, (*command.argv, *options))
        if command.name == "steering lint"
        else command
        for command in COMMANDS
    )


def validate_environment(root: Path) -> str | None:
    if not root.is_dir():
        return f"project root is not a directory: {root}"
    required = (root / "pyproject.toml", root / "scripts" / "steering_lint.py")
    missing = [str(path.relative_to(root)) for path in required if not path.is_file()]
    if missing:
        return f"project root is missing required files: {', '.join(missing)}"
    if shutil.which("uv") is None:
        return "uv was not found on PATH"
    return None


def _git(root: Path, env: dict[str, str], *args: str, input_data: bytes | None = None) -> bytes:
    return subprocess.run(
        ("git", *args), cwd=root, env=env, input=input_data, capture_output=True, check=True
    ).stdout


def _git_environment(root: Path) -> dict[str, str]:
    # Ask Git which variables carry a different repository's context.
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_TRACE")}
    clean = {key: value for key, value in env.items() if not key.startswith("GIT_")}
    # Trace targets can be file paths, including paths supplied by system Git config.
    trace_off = dict(GIT_TRACE2="0", GIT_TRACE2_EVENT="0", GIT_TRACE2_PERF="0")
    names = _git(root, dict(clean, **trace_off), "rev-parse", "--local-env-vars")
    for name in (*names.decode("ascii").splitlines(), "GIT_NAMESPACE"):
        env.pop(name, None)
    env.update(trace_off, GIT_NO_LAZY_FETCH="1")
    return env


def _diagnostic(error: OSError | ValueError | subprocess.CalledProcessError) -> str:
    if isinstance(error, subprocess.CalledProcessError):
        output = os.fsdecode(error.stderr).strip().splitlines()
        return output[0] if output else f"git {error.cmd[1]} exited with code {error.returncode}"
    return str(error).partition("\n")[0] or type(error).__name__


def _head_commit(root: Path, env: dict[str, str]) -> str:
    try:
        return _git(root, env, "rev-parse", "--verify", "--quiet", "HEAD^{commit}").decode().strip()
    except (OSError, subprocess.CalledProcessError) as error:
        reason = _diagnostic(error)
    try:
        reference = _git(root, env, "symbolic-ref", "--quiet", "HEAD").decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return f"unavailable ({reason})"
    try:
        _git(root, env, "show-ref", "--verify", "--quiet", reference)
    except subprocess.CalledProcessError as error:
        if error.returncode == 1 and not error.stderr:
            return "none (before first commit)"
        reason = _diagnostic(error)
    except OSError as error:
        reason = _diagnostic(error)
    return f"unavailable ({reason})"


# These commands handle only a temporary index. Repository hooks and the
# filesystem monitor can have effects outside that index.
_SNAPSHOT_OPTIONS = (
    "-c", "core.splitIndex=false",
    "-c", "core.fsmonitor=false",
    "-c", f"core.hooksPath={os.devnull}",
)


def _copy_index(
    root: Path,
    env: dict[str, str],
    index: Path,
    git_dir: Path,
    common_dir: Path,
    temporary: Path,
) -> None:
    try:
        # Git compares the index mtime with file mtimes to find same-size edits.
        shutil.copy2(index, env["GIT_INDEX_FILE"])
    except FileNotFoundError:
        if index.exists():
            raise
        return

    # Reading a split index freshens the shared index in GIT_DIR, even with
    # optional locks disabled. Convert the copy with private metadata first.
    private_git_dir = temporary / "git"
    private_git_dir.mkdir()
    shutil.copyfile(git_dir / "HEAD", private_git_dir / "HEAD")
    for shared_index in git_dir.glob("sharedindex.*"):
        shutil.copyfile(shared_index, private_git_dir / shared_index.name)
    private_env = dict(
        env,
        GIT_DIR=str(private_git_dir),
        GIT_COMMON_DIR=str(common_dir),
        GIT_WORK_TREE=str(root),
    )
    _git(root, private_env, *_SNAPSHOT_OPTIONS, "update-index", "--no-split-index")


def _check_external_filters(root: Path, env: dict[str, str]) -> None:
    try:
        configured = _git(
            root, env, "config", "--null", "--get-regexp", r"^filter\..*\.(clean|process)$"
        )
    except subprocess.CalledProcessError as error:
        if error.returncode == 1 and not error.stderr:
            return
        raise
    # Git uses the last value for each key. An empty value disables the command.
    commands = dict(entry.split(b"\n", 1) for entry in configured.split(b"\0") if entry)
    drivers = {key[7:].rsplit(b".", 1)[0] for key, value in commands.items() if value}
    if not drivers:
        return
    paths = _git(
        root, env, *_SNAPSHOT_OPTIONS, "ls-files", "--cached", "--others", "--exclude-standard",
        "-z",
    )
    attributes = _git(
        root, env, *_SNAPSHOT_OPTIONS, "check-attr", "-z", "--stdin", "filter", input_data=paths
    )
    for driver in attributes.split(b"\0")[2::3]:
        if driver in drivers:
            name = os.fsdecode(driver)
            raise ValueError(f"external Git clean/process filter configured: {name!r}")


def _worktree_tree(root: Path, env: dict[str, str]) -> str:
    """Return the tree SHA that `git add -A` would record, or the reason it is unavailable.

    The value only identifies the checked content. It does not affect the gate result.
    """
    try:
        paths = _git(
            root, env, "rev-parse", "--path-format=absolute", "--show-toplevel",
            "--git-path", "index", "--absolute-git-dir", "--git-common-dir",
            "--git-path", "objects",
        )
        worktree, index, git_dir, common_dir, objects = map(Path, os.fsdecode(paths).splitlines())
        temp_parent = Path(tempfile.gettempdir()).resolve()
        repository_paths = (worktree, git_dir, common_dir)
        if any(temp_parent.is_relative_to(path.resolve()) for path in repository_paths):
            raise ValueError("temporary directory is inside the Git worktree or its metadata")
        with tempfile.TemporaryDirectory(prefix="local-quality-gate-", dir=temp_parent) as scratch:
            temporary = Path(scratch)
            temp_objects = temporary / "objects"
            temp_objects.mkdir()
            # Git accepts C-style quotes in the alternate list, including around colons.
            alternate = str(objects).replace("\\", "\\\\").replace('"', '\\"')
            snapshot_env = dict(
                env,
                GIT_INDEX_FILE=str(temporary / "index"),
                GIT_OBJECT_DIRECTORY=str(temp_objects),
                GIT_ALTERNATE_OBJECT_DIRECTORIES=f'"{alternate}"',
            )
            _copy_index(worktree, snapshot_env, index, git_dir, common_dir, temporary)
            _check_external_filters(worktree, snapshot_env)
            _git(worktree, snapshot_env, *_SNAPSHOT_OPTIONS, "add", "-A")
            return _git(worktree, snapshot_env, *_SNAPSHOT_OPTIONS, "write-tree").decode().strip()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        return f"unavailable ({_diagnostic(error)})"


def run_gate(
    root: Path,
    *,
    commands: Sequence[Command] = COMMANDS,
    runner: Runner = subprocess.run,
) -> int:
    error = validate_environment(root)
    if error is not None:
        print(f"local quality gate: {error}", file=sys.stderr)
        return 1

    try:
        git_env = _git_environment(root)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        git_env = None
        head = start_tree = f"unavailable ({_diagnostic(error)})"
    else:
        head = _head_commit(root, git_env)
        start_tree = _worktree_tree(root, git_env)

    print(f"local quality gate: HEAD commit: {head}")
    print(f"local quality gate: starting worktree tree: {start_tree}")
    print(f"local quality gate: running {len(commands)} checks")
    for index, command in enumerate(commands, start=1):
        print(f"[{index}/{len(commands)}] {command.name}: {' '.join(command.argv)}", flush=True)
        try:
            result = runner(command.argv, cwd=root, check=False, shell=False)
        except Exception as exc:
            print(f"local quality gate: {command.name} could not start: {exc}", file=sys.stderr)
            return 1
        if result.returncode != 0:
            print(
                f"local quality gate: {command.name} failed (exit {result.returncode})",
                file=sys.stderr,
            )
            return result.returncode if result.returncode > 0 else 1
        print(f"[{index}/{len(commands)}] {command.name}: passed")
    end_tree = _worktree_tree(root, git_env) if git_env is not None else start_tree
    print("local quality gate: all checks passed")
    if start_tree.startswith("unavailable") or end_tree.startswith("unavailable"):
        print(f"local quality gate: checked worktree tree: unavailable "
              f"(start: {start_tree}; end: {end_tree})")
    elif start_tree != end_tree:
        print(f"local quality gate: worktree tree changed during checks "
              f"(start: {start_tree}; end: {end_tree})")
    else:
        print(f"local quality gate: checked worktree tree: {end_tree}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("--steering", help="完了対象の日付付きステアリング名")
    parser.add_argument("--base", help="PRのbase参照（--steering 用）")
    try:
        parsed = parser.parse_args(args)
        if parsed.base is not None and parsed.steering is None:
            parser.error("--base には --steering が必要です")
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    return run_gate(
        parsed.project_root.resolve(),
        commands=commands_for(parsed.steering, parsed.base),
    )


if __name__ == "__main__":
    raise SystemExit(main())

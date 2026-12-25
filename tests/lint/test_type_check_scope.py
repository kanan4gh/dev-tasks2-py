"""The type checker must check hooks placed under `.claude/hooks/`, a dot directory.

basedpyright excludes `**/.*` automatically unless `exclude` is set, and that automatic
exclusion also hides paths listed in `include` (GitHub issue #92, item 7). Hooks under
`.claude/hooks/` were silently left out of the quality gate's type check.

Once the automatic exclusion is off, an `include` path that does not exist makes
basedpyright exit with a configuration error, so every `include` path must exist.
"""

from __future__ import annotations

import fnmatch
import tomllib
from pathlib import Path

ROOT = Path(__file__).parents[2]
# フックを足したときの置き場所の例(実在しなくてよい)
HOOK_EXAMPLE = ".claude/hooks/example.py"


def basedpyright_config() -> dict[str, list[str]]:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return data["tool"]["basedpyright"]


def test_exclude_is_explicit_so_dot_directories_are_not_auto_excluded() -> None:
    assert "exclude" in basedpyright_config()


def test_hooks_are_included_and_not_excluded() -> None:
    config = basedpyright_config()
    assert ".claude/hooks" in config["include"]
    parts = Path(HOOK_EXAMPLE).parts
    # 除外のパターンが、ファイルか親ディレクトリのどれかに当たれば除外される。
    # `**/` は任意の深さを表すので、外した形でも各段の名前と照らす
    candidates = ["/".join(parts[: index + 1]) for index in range(len(parts))] + list(parts)
    for pattern in config["exclude"]:
        for form in {pattern, pattern.removeprefix("**/")}:
            matched = [item for item in candidates if fnmatch.fnmatch(item, form)]
            assert not matched, f"{HOOK_EXAMPLE} が exclude の {pattern} に当たる"


def test_every_include_path_exists() -> None:
    for entry in basedpyright_config()["include"]:
        assert (ROOT / entry).exists(), f"include の {entry} が存在しない"

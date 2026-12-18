"""Behavior tests for the harness-zone checksum lint."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT_PATH = Path(__file__).parents[2] / "scripts" / "harness_checksum_lint.py"


def load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("harness_checksum_lint", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


lint = load_module()

HARNESS_FILES = {
    "AGENTS.md": "# Agents\n",
    ".kiro/README.md": "# Kiro\n",
    ".kiro/agents/sdd.json": "{}\n",
    "scripts/tool.py": "print('ok')\n",
}


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def derived_project(tmp_path: Path, *, checksums: object = None) -> Path:
    """配布物と同じ内容と記録を持つ派生プロジェクトを作る。"""
    for relative, text in HARNESS_FILES.items():
        write(tmp_path, relative, text)
    files = {
        relative: hashlib.sha256(text.encode("utf-8")).hexdigest()
        for relative, text in HARNESS_FILES.items()
    }
    metadata: dict[str, object] = {
        "source_tag": "v9.9.9",
        "harness_checksums": {"algorithm": "sha256", "files": files}
        if checksums is None
        else checksums,
    }
    write(tmp_path, lint.METADATA_PATH, json.dumps(metadata))
    return tmp_path


def record_deviations(root: Path, *rows: str) -> None:
    table = "\n".join(rows)
    write(
        root,
        lint.DEVIATIONS_PATH,
        "# 正典からの意図的な差分\n\n## 差分の一覧\n\n"
        "| 対象 | 種類 | 内容 | 理由 | 同期時の分類 | 記録 |\n"
        "|---|---|---|---|---|---|\n"
        f"{table}\n",
    )


@pytest.mark.parametrize("has_deviations_file", (False, True))
def test_identical_harness_zone_passes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], has_deviations_file: bool
) -> None:
    root = derived_project(tmp_path)
    if has_deviations_file:
        record_deviations(root)

    assert lint.run(root) == 0
    assert "v9.9.9" in capsys.readouterr().out


def test_changed_file_fails_and_names_the_file_and_the_fixes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = derived_project(tmp_path)
    write(root, "scripts/tool.py", "print('edited')\n")

    assert lint.run(root) == 1
    err = capsys.readouterr().err
    assert "変更: scripts/tool.py" in err
    assert "AGENTS.md" not in err
    assert lint.HOW_TO_FIX in err


def test_missing_file_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = derived_project(tmp_path)
    (root / "AGENTS.md").unlink()

    assert lint.run(root) == 1
    assert "欠落: AGENTS.md" in capsys.readouterr().err


def test_recorded_file_change_is_excluded_and_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = derived_project(tmp_path)
    write(root, "scripts/tool.py", "print('edited')\n")
    record_deviations(
        root, "| `scripts/tool.py` | 変更 | 出力を変えた | 理由 | Merge manually | #1 |"
    )

    assert lint.run(root) == 0
    assert "除外(docs/derived-deviations.md に記録あり): scripts/tool.py" in (
        capsys.readouterr().out
    )


def test_recorded_directory_removal_excludes_every_file_under_it(tmp_path: Path) -> None:
    root = derived_project(tmp_path)
    for relative in (".kiro/README.md", ".kiro/agents/sdd.json"):
        (root / relative).unlink()
    record_deviations(root, "| `.kiro/` | 削除 | 外した | 理由 | Preserve | #2 |")

    assert lint.run(root) == 0


def test_section_record_excludes_the_whole_file(tmp_path: Path) -> None:
    root = derived_project(tmp_path)
    write(root, "AGENTS.md", "# Agents\n\nlocal note\n")
    record_deviations(
        root, "| `AGENTS.md`の「補足」 | 変更 | 書き足した | 理由 | Merge manually | #3 |"
    )

    assert lint.run(root) == 0


def test_record_must_match_the_path_exactly_or_as_a_directory(tmp_path: Path) -> None:
    # `.kiro` は `/` で終わらないため、ディレクトリとして扱わない
    root = derived_project(tmp_path)
    (root / ".kiro/README.md").unlink()
    record_deviations(root, "| `.kiro` | 削除 | 外した | 理由 | Preserve | #2 |")

    assert lint.run(root) == 1


def test_rows_outside_the_table_section_or_without_a_path_do_not_exclude(
    tmp_path: Path,
) -> None:
    root = derived_project(tmp_path)
    write(root, "scripts/tool.py", "print('edited')\n")
    write(
        root,
        lint.DEVIATIONS_PATH,
        "# 正典からの意図的な差分\n\n## 記入例\n\n"
        "| 対象 | 種類 |\n|---|---|\n| `scripts/tool.py` | 変更 |\n\n"
        "## 差分の一覧\n\n| 対象 | 種類 |\n|---|---|\n"
        "| 設定のキー | 変更 |\n| `../scripts/tool.py` | 変更 |\n",
    )

    assert lint.run(root) == 1


def test_canonical_repository_is_skipped(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, lint.CANONICAL_MARKER, "{}\n")

    assert lint.run(tmp_path) == 0
    assert "スキップ" in capsys.readouterr().out


def test_distribution_management_files_do_not_mark_the_canonical(tmp_path: Path) -> None:
    # 配布の管理は外へ出す予定なので、manifest の有無で正典と見なさない
    write(tmp_path, "distribution/template-manifest.json", "{}\n")

    assert lint.run(tmp_path) == 1


def test_record_takes_precedence_over_a_stray_canonical_marker(tmp_path: Path) -> None:
    root = derived_project(tmp_path)
    write(root, lint.CANONICAL_MARKER, "copied by mistake\n")
    write(root, "scripts/tool.py", "print('edited')\n")

    assert lint.run(root) == 1


def test_derived_without_any_record_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, "AGENTS.md", "# Agents\n")

    assert lint.run(tmp_path) == 1
    assert lint.METADATA_PATH in capsys.readouterr().err


def test_record_from_a_version_before_checksums_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(tmp_path, lint.METADATA_PATH, json.dumps({"source_tag": "v1.9.0"}))

    assert lint.run(tmp_path) == 1
    err = capsys.readouterr().err
    assert lint.CHECKSUM_KEY in err
    assert "v1.9.0" in err


@pytest.mark.parametrize(
    "checksums",
    [
        {"algorithm": "md5", "files": {"AGENTS.md": "0" * 64}},
        {"algorithm": "sha256", "files": {}},
        {"algorithm": "sha256", "files": {"../outside.md": "0" * 64}},
        {"algorithm": "sha256", "files": {"/etc/hosts": "0" * 64}},
        {"algorithm": "sha256", "files": {"AGENTS.md": "not-a-digest"}},
        ["not", "an", "object"],
    ],
)
def test_malformed_record_is_rejected(tmp_path: Path, checksums: object) -> None:
    root = derived_project(tmp_path, checksums=checksums)

    assert lint.run(root) == 1


def test_main_uses_the_given_project_root(tmp_path: Path) -> None:
    root = derived_project(tmp_path)

    assert lint.main([str(root)]) == 0

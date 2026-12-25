"""Verify that harness-zone files are identical to the release they were synced from.

派生プロジェクトでは、ハーネスゾーンのファイルが、取り込んだリリースの配布物と同一である
ことを、`.platform-harness-source.json` のチェックサムの記録と比べて確かめる。
`docs/derived-deviations.md` に記録した差分(外した・変えたファイル)は比較から除く。
正典(出所の記録がなく、目印の .platform-harness-canonical がある)では、
比べる相手がないためスキップする。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Sequence

METADATA_PATH = ".platform-harness-source.json"
DEVIATIONS_PATH = "docs/derived-deviations.md"
# 正典だけに置く目印。配布の管理(manifest 等)とは独立させ、配布の管理を
# platform-harness の外へ出しても、正典の見分け方が変わらないようにする
CANONICAL_MARKER = ".platform-harness-canonical"
CHECKSUM_KEY = "harness_checksums"
SUPPORTED_ALGORITHMS = ("sha256",)
DEVIATIONS_HEADING = "## 差分の一覧"
HEX_PATTERN = re.compile(r"[0-9a-f]{64}")
FIRST_CODE_SPAN = re.compile(r"`([^`]+)`")
TABLE_SEPARATOR = re.compile(r"(?<!\\)(?:\\\\)*\|")

HOW_TO_FIX = """\
直し方(ファイルごとに選ぶ):
  - 意図しない変更なら、正典の版に戻す: 同期元リリースの配布物
    (配布テンプレートの対応する commit)から、そのファイルを取り直す
  - 意図した差分なら、docs/derived-deviations.md の表に1行で記録する
    (docs/procedures/derived-customization.md の「差分の記録」と
    「ハーネスゾーンの同一性の検査」)
  - 内容が同じに見えるなら、改行の変換(Git の core.autocrlf 等)を確かめる"""


class ChecksumRecordError(ValueError):
    """Raised when the checksum record or deviation record cannot be used."""


@dataclass(frozen=True)
class Record:
    source_tag: str
    files: dict[str, str]


@dataclass(frozen=True)
class Result:
    changed: tuple[str, ...]
    missing: tuple[str, ...]
    excluded: tuple[str, ...]
    checked: int

    @property
    def ok(self) -> bool:
        return not self.changed and not self.missing


def _validate_relative_path(value: str, *, label: str) -> str:
    core = value[:-1] if value.endswith("/") else value
    path = PurePosixPath(core)
    if (
        not core
        or "\\" in value
        or path.is_absolute()
        or path.as_posix() != core
        or any(part in {".", ".."} for part in path.parts)
    ):
        raise ChecksumRecordError(f"{label} is not a normalized relative path: {value!r}")
    return value


def load_record(root: Path) -> Record | None:
    """出所の記録からチェックサムを読む。記録のファイル自体がなければ None を返す。"""
    path = root / METADATA_PATH
    if not path.is_file():
        return None
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ChecksumRecordError(f"{METADATA_PATH} を読めない: {exc}") from exc
    if not isinstance(data, dict):
        raise ChecksumRecordError(f"{METADATA_PATH} が JSON のオブジェクトではない")
    source_tag = data.get("source_tag")
    checksums = data.get(CHECKSUM_KEY)
    if checksums is None:
        raise ChecksumRecordError(
            f"{METADATA_PATH} に {CHECKSUM_KEY} がない(source_tag: {source_tag})。"
            "チェックサムを記録する前の版から作った、または同期で記録を取り込んでいない。"
            "同期元リリースの配布物の .platform-harness-source.json で置き換える"
            "(docs/procedures/derived-project-rollout.md)"
        )
    if not isinstance(checksums, dict):
        raise ChecksumRecordError(f"{CHECKSUM_KEY} が JSON のオブジェクトではない")
    algorithm = checksums.get("algorithm")
    if algorithm not in SUPPORTED_ALGORITHMS:
        raise ChecksumRecordError(f"{CHECKSUM_KEY}.algorithm に対応していない: {algorithm!r}")
    files = checksums.get("files")
    if not isinstance(files, dict) or not files:
        raise ChecksumRecordError(f"{CHECKSUM_KEY}.files が空、またはオブジェクトではない")
    verified: dict[str, str] = {}
    for key, value in files.items():
        _validate_relative_path(key, label=f"{CHECKSUM_KEY}.files")
        if key.endswith("/"):
            raise ChecksumRecordError(f"{CHECKSUM_KEY}.files の path がディレクトリ: {key!r}")
        if not isinstance(value, str) or HEX_PATTERN.fullmatch(value) is None:
            raise ChecksumRecordError(f"{CHECKSUM_KEY}.files[{key!r}] が SHA-256 ではない")
        verified[key] = value
    return Record(source_tag=str(source_tag), files=verified)


def load_deviation_targets(root: Path) -> tuple[str, ...]:
    """差分の記録の表から、同一性の検査から外すパスを読む。"""
    path = root / DEVIATIONS_PATH
    if not path.is_file():
        return ()
    return tuple(target for target, _ in parse_deviation_rows(path.read_text(encoding="utf-8")))


def parse_deviation_rows(text: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """対象が正規化された相対パスの行を、残りの列とともに返す。"""
    rows: list[tuple[str, tuple[str, ...]]] = []
    in_section = False
    for line in text.splitlines():
        if line.startswith("## "):
            in_section = line.strip() == DEVIATIONS_HEADING
            continue
        if not in_section or not line.lstrip().startswith("|"):
            continue
        first, *cells = TABLE_SEPARATOR.split(line.strip().removeprefix("|").removesuffix("|"))
        match = FIRST_CODE_SPAN.search(first)
        if match is None:
            continue
        try:
            target = _validate_relative_path(match.group(1).strip(), label=DEVIATIONS_PATH)
        except ChecksumRecordError:
            # path でないコードスパン(設定のキー等)で始まる行は、ファイルを除かない
            continue
        rows.append((target, tuple(cell.strip() for cell in cells)))
    return tuple(rows)


def deviation_matches(path: str, target: str) -> bool:
    """節単位の行はファイル全体、ディレクトリの行はその配下に当たる。"""
    return path == target or (target.endswith("/") and path.startswith(target))


def verify(root: Path, record: Record, targets: Sequence[str]) -> Result:
    changed: list[str] = []
    missing: list[str] = []
    excluded: list[str] = []
    checked = 0
    for relative, expected in sorted(record.files.items()):
        if any(deviation_matches(relative, target) for target in targets):
            excluded.append(relative)
            continue
        checked += 1
        path = root / PurePosixPath(relative)
        if not path.is_file():
            missing.append(relative)
            continue
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            changed.append(relative)
    return Result(tuple(changed), tuple(missing), tuple(excluded), checked)


def is_canonical(root: Path) -> bool:
    """正典かどうか。見分け方を変えるときは、この関数だけを直す。

    出所の記録がなく、正典の目印があれば正典とする。記録があれば、目印があっても
    派生として比べる(目印を誤って持ち込んだ派生で、比較を飛ばさないため)。
    """
    return not (root / METADATA_PATH).exists() and (root / CANONICAL_MARKER).is_file()


def run(root: Path) -> int:
    if is_canonical(root):
        print(
            "harness checksum lint: 正典のため比較の対象がない。スキップする"
            f"({METADATA_PATH} がなく、{CANONICAL_MARKER} がある)"
        )
        return 0
    try:
        record = load_record(root)
        if record is None:
            raise ChecksumRecordError(
                f"{METADATA_PATH} がない。派生プロジェクトでは、同期元リリースの配布物から"
                "このファイルを取り込む(docs/procedures/derived-project-rollout.md)"
            )
        targets = load_deviation_targets(root)
    except (ChecksumRecordError, OSError, UnicodeError) as exc:
        print(f"harness checksum lint: {exc}", file=sys.stderr)
        return 1

    result = verify(root, record, targets)
    print(
        f"harness checksum lint: {record.source_tag} の記録と比べた"
        f"(比較 {result.checked} ファイル、記録による除外 {len(result.excluded)} ファイル)"
    )
    for path in result.excluded:
        print(f"  除外(docs/derived-deviations.md に記録あり): {path}")
    # 続く標準エラーの一覧より先に、要約を出す
    sys.stdout.flush()
    if result.ok:
        print("harness checksum lint: ハーネスゾーンはリリースと同一")
        return 0
    lines = ["harness checksum lint: ハーネスゾーンにリリースと違うファイルがある"]
    lines.extend(f"  変更: {path}" for path in result.changed)
    lines.extend(f"  欠落: {path}" for path in result.missing)
    lines.append(HOW_TO_FIX)
    print("\n".join(lines), file=sys.stderr)
    return 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", nargs="?", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    return run(args.project_root.resolve())


if __name__ == "__main__":
    raise SystemExit(main())

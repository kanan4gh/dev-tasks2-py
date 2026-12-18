"""TaskCLI keeps product version changes in the feature PR."""

from pathlib import Path

GUIDELINES = Path(__file__).parents[2] / "docs" / "development-guidelines.md"


def test_release_updates_the_version_in_the_feature_pr_before_completion() -> None:
    guidelines = GUIDELINES.read_text(encoding="utf-8")
    versioning = guidelines.split("## バージョニングとリリース", maxsplit=1)[1].split(
        "\n---", maxsplit=1
    )[0]
    version_update = next(line for line in versioning.splitlines() if "`pyproject.toml`" in line)
    assert "`complete` への遷移前" in version_update
    assert "`uv lock`" in version_update
    assert "同じフィーチャー PR" in version_update

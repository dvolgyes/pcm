from pathlib import Path

from click.testing import CliRunner

from pre_commit_manager.cli import cli


SAMPLE_HOOK = """\
- repo: https://github.com/astral-sh/ruff-pre-commit
  rev: v1.0.0
  hooks:
    - id: ruff
"""

SAMPLE_HOOK_WITH_ARGS = """\
- repo: https://github.com/astral-sh/ruff-pre-commit
  rev: v1.0.0
  hooks:
    - id: ruff
      args: [--fix]
"""


def _make_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / ".git" / "hooks").mkdir(parents=True)
    (path / ".pre-commit-config.d").mkdir()
    return path


def _write_hook(directory: Path, filename: str, content: str) -> None:
    _ = (directory / filename).write_text(content)


class TestProposeCliVariants:
    def test_accept_all_omits_most_frequent_missing_property(
        self, tmp_path: Path
    ) -> None:
        central = tmp_path / "central"
        central.mkdir()

        for i in range(2):
            repo = _make_repo(tmp_path / f"repo{i}")
            _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)
        repo = _make_repo(tmp_path / "repo2")
        _write_hook(
            repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK_WITH_ARGS
        )

        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "propose",
                "--config",
                str(central),
                "--root",
                str(tmp_path),
                "--accept-all",
                "--min-count",
                "3",
            ],
        )

        assert result.exit_code == 0
        assert "(not set)" in result.output
        assert "<missing>" not in result.output
        assert "<object object at" not in result.output

        target = central / "999_detected_astral-sh_ruff-pre-commit.yaml"
        content = target.read_text()
        assert "args" not in content

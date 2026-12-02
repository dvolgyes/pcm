import stat
from pathlib import Path
from unittest.mock import patch

from click.testing import CliRunner

from pre_commit_manager.cli import cli


def _make_repo(path: Path, *, with_config_d: bool = False) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / ".git" / "hooks").mkdir(parents=True)
    if with_config_d:
        config_d = path / ".pre-commit-config.d"
        config_d.mkdir()
    return path


def _write_hook(directory: Path, filename: str, content: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    _ = (directory / filename).write_text(content)


SAMPLE_HOOK = """\
- repo: https://github.com/astral-sh/ruff-pre-commit
  rev: v1.0.0
  hooks:
    - id: ruff
"""


class TestRenderCommand:
    def test_render_dry_run(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        result = runner.invoke(
            cli, ["render", "--root", str(tmp_path), "--existing-only", "--dry-run"]
        )
        assert result.exit_code == 0
        assert "ruff" in result.output

    def test_render_writes_file(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        result = runner.invoke(
            cli, ["render", "--root", str(tmp_path), "--existing-only"]
        )
        assert result.exit_code == 0
        assert (repo / ".pre-commit-config.yaml").is_file()
        content = (repo / ".pre-commit-config.yaml").read_text()
        assert "ruff" in content

    def test_render_with_central_config(self, tmp_path: Path) -> None:
        _ = _make_repo(tmp_path / "repo", with_config_d=True)
        central = tmp_path / "central"
        central.mkdir()
        _write_hook(central, "100_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "render",
                "--config",
                str(central),
                "--root",
                str(tmp_path),
                "--existing-only",
            ],
        )
        assert result.exit_code == 0

    def test_render_no_repos(self, tmp_path: Path) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["render", "--root", str(tmp_path), "--all"])
        assert result.exit_code == 0

    def test_render_auto_gitignore(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        _ = runner.invoke(cli, ["render", "--root", str(tmp_path), "--existing-only"])
        gitignore = repo / ".gitignore"
        assert gitignore.is_file()
        assert ".pre-commit-local-config.d/" in gitignore.read_text()

    def test_render_scan_all(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo")
        _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        result = runner.invoke(cli, ["render", "--root", str(tmp_path), "--all"])
        assert result.exit_code == 0


class TestUpdateCommand:
    def test_update_with_mock(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        with patch(
            "pre_commit_manager.commands.update.fetch_latest_tag", return_value="v2.0.0"
        ):
            result = runner.invoke(
                cli, ["update", "--root", str(tmp_path), "--project"]
            )
        assert result.exit_code == 0
        content = (repo / ".pre-commit-config.d" / "050_ruff.yaml").read_text()
        assert "v2.0.0" in content

    def test_update_refuses_version_downgrade(self, tmp_path: Path) -> None:
        """Keep the current revision when the candidate version is older."""
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(
            repo / ".pre-commit-config.d",
            "690_sqlfluff.yaml",
            SAMPLE_HOOK.replace("v1.0.0", "4.2.2"),
        )

        runner = CliRunner()
        with patch(
            "pre_commit_manager.commands.update.fetch_latest_tag", return_value="4.1.0"
        ):
            result = runner.invoke(
                cli, ["update", "--root", str(tmp_path), "--project"]
            )

        assert result.exit_code == 0
        content = (repo / ".pre-commit-config.d" / "690_sqlfluff.yaml").read_text()
        assert "4.2.2" in content
        assert "4.1.0" not in content

    def test_update_repairs_unparsable_revision(self, tmp_path: Path) -> None:
        """Replace an invalid current revision with the selected release."""
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(
            repo / ".pre-commit-config.d",
            "690_sqlfluff.yaml",
            SAMPLE_HOOK.replace("v1.0.0", "untagged-eb9d263623ead02fd9ca"),
        )

        runner = CliRunner()
        with patch(
            "pre_commit_manager.commands.update.fetch_latest_tag", return_value="4.2.2"
        ):
            result = runner.invoke(
                cli, ["update", "--root", str(tmp_path), "--project"]
            )

        assert result.exit_code == 0
        content = (repo / ".pre-commit-config.d" / "690_sqlfluff.yaml").read_text()
        assert "4.2.2" in content
        assert "untagged-" not in content

    def test_update_dry_run(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        with patch(
            "pre_commit_manager.commands.update.fetch_latest_tag", return_value="v2.0.0"
        ):
            result = runner.invoke(
                cli, ["update", "--root", str(tmp_path), "--project", "--dry-run"]
            )
        assert result.exit_code == 0
        # File should NOT be changed
        content = (repo / ".pre-commit-config.d" / "050_ruff.yaml").read_text()
        assert "v1.0.0" in content

    def test_update_skips_repo_local_entries(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        local_hook = (
            "- repo: local\n"
            "  hooks:\n"
            "    - id: my-script\n"
            "      name: my-script\n"
            "      entry: ./my-script.sh\n"
            "      language: script\n"
        )
        _write_hook(repo / ".pre-commit-config.d", "050_local.yaml", local_hook)

        runner = CliRunner()
        # fetch_latest_tag should never be called for repo: local
        with patch("pre_commit_manager.commands.update.fetch_latest_tag") as mock_fetch:
            result = runner.invoke(cli, ["update", "--root", str(tmp_path)])
        assert result.exit_code == 0
        mock_fetch.assert_not_called()

    def test_update_central_processed_once(self, tmp_path: Path) -> None:
        """Central hooks should be fetched/updated once, not per repo."""
        central = tmp_path / "central"
        central.mkdir()
        _write_hook(central, "100_ruff.yaml", SAMPLE_HOOK)

        for i in range(3):
            _ = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(
                tmp_path / f"repo{i}" / ".pre-commit-config.d",
                "050_black.yaml",
                "- repo: https://github.com/psf/black\n"
                + "  rev: 23.1.0\n"
                + "  hooks:\n"
                + "    - id: black\n",
            )

        runner = CliRunner()
        with patch(
            "pre_commit_manager.commands.update.fetch_latest_tag", return_value="v2.0.0"
        ) as mock_fetch:
            result = runner.invoke(
                cli,
                [
                    "update",
                    "--config",
                    str(central),
                    "--root",
                    str(tmp_path),
                    "--all",
                ],
            )
        assert result.exit_code == 0
        # Central ruff URL should be fetched exactly once, not 3 times
        ruff_calls = [c for c in mock_fetch.call_args_list if "ruff" in str(c)]
        assert len(ruff_calls) == 1

    def test_update_central_repos_mapping(self, tmp_path: Path) -> None:
        central = tmp_path / "central"
        central.mkdir()
        _write_hook(central, "500_actionlint.yaml", f"repos:\n{SAMPLE_HOOK}")
        _ = _make_repo(tmp_path / "repo", with_config_d=True)

        runner = CliRunner()
        with patch(
            "pre_commit_manager.commands.update.fetch_latest_tag", return_value="v2.0.0"
        ) as mock_fetch:
            result = runner.invoke(
                cli,
                [
                    "update",
                    "--config",
                    str(central),
                    "--root",
                    str(tmp_path),
                    "--all",
                ],
            )
        assert result.exit_code == 0
        mock_fetch.assert_called_once_with(
            "https://github.com/astral-sh/ruff-pre-commit"
        )
        assert "v2.0.0" in (central / "500_actionlint.yaml").read_text()

    def test_update_no_repos(self, tmp_path: Path) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["update", "--root", str(tmp_path)])
        assert result.exit_code == 0

    def test_update_skips_malformed_file(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(repo / ".pre-commit-config.d", "050_bad.yaml", ": invalid: [\n")

        runner = CliRunner()
        with patch(
            "pre_commit_manager.commands.update.fetch_latest_tag", return_value="v2.0.0"
        ):
            result = runner.invoke(
                cli, ["update", "--root", str(tmp_path), "--project"]
            )
        assert result.exit_code == 0


class TestCheckInstallCommand:
    def test_check_install_missing(self, tmp_path: Path) -> None:
        _ = _make_repo(tmp_path / "repo")
        runner = CliRunner()
        result = runner.invoke(cli, ["check-install", "--root", str(tmp_path)])
        assert result.exit_code == 0

    def test_check_install_present(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo")
        hook = repo / ".git" / "hooks" / "pre-commit"
        _ = hook.write_text("#!/bin/bash\npre-commit run\n")
        hook.chmod(hook.stat().st_mode | stat.S_IEXEC)
        runner = CliRunner()
        result = runner.invoke(cli, ["check-install", "--root", str(tmp_path)])
        assert result.exit_code == 0

    def test_check_install_no_repos(self, tmp_path: Path) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["check-install", "--root", str(tmp_path)])
        assert result.exit_code == 0


class TestSimplifyCommand:
    def test_simplify_dry_run(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)
        local_d = repo / ".pre-commit-local-config.d"
        _write_hook(local_d, "050_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        result = runner.invoke(cli, ["simplify", "--root", str(tmp_path), "--dry-run"])
        assert result.exit_code == 0
        # File should still exist (dry run)
        assert (local_d / "050_ruff.yaml").is_file()

    def test_simplify_removes_duplicate(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)
        local_d = repo / ".pre-commit-local-config.d"
        _write_hook(local_d, "050_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        result = runner.invoke(cli, ["simplify", "--root", str(tmp_path)])
        assert result.exit_code == 0
        # Local duplicate should be removed
        assert not (local_d / "050_ruff.yaml").is_file()
        # Project file should still exist
        assert (repo / ".pre-commit-config.d" / "050_ruff.yaml").is_file()

    def test_simplify_keeps_different_content(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)
        local_d = repo / ".pre-commit-local-config.d"
        _write_hook(local_d, "050_ruff.yaml", SAMPLE_HOOK.replace("v1.0.0", "v2.0.0"))

        runner = CliRunner()
        result = runner.invoke(cli, ["simplify", "--root", str(tmp_path)])
        assert result.exit_code == 0
        # Both files should still exist (different content)
        assert (local_d / "050_ruff.yaml").is_file()

    def test_simplify_no_repos(self, tmp_path: Path) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["simplify", "--root", str(tmp_path)])
        assert result.exit_code == 0

    def test_simplify_with_central(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        central = tmp_path / "central"
        central.mkdir()
        _write_hook(central, "100_ruff.yaml", SAMPLE_HOOK)
        _write_hook(repo / ".pre-commit-config.d", "100_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        result = runner.invoke(
            cli, ["simplify", "--config", str(central), "--root", str(tmp_path)]
        )
        assert result.exit_code == 0
        # Project duplicate should be removed
        assert not (repo / ".pre-commit-config.d" / "100_ruff.yaml").is_file()


class TestRecursiveFlag:
    def test_check_install_skips_nested_by_default(self, tmp_path: Path) -> None:
        outer = _make_repo(tmp_path / "outer")
        _ = _make_repo(outer / "inner")
        runner = CliRunner()
        result = runner.invoke(cli, ["check-install", "--root", str(tmp_path)])
        assert result.exit_code == 0

    def test_check_install_recursive(self, tmp_path: Path) -> None:
        outer = _make_repo(tmp_path / "outer")
        _ = _make_repo(outer / "inner")
        runner = CliRunner()
        result = runner.invoke(cli, ["check-install", "-r", "--root", str(tmp_path)])
        assert result.exit_code == 0

    def test_render_recursive(self, tmp_path: Path) -> None:
        outer = _make_repo(tmp_path / "outer", with_config_d=True)
        _write_hook(outer / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)
        inner = _make_repo(outer / "inner", with_config_d=True)
        _write_hook(inner / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)
        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["render", "--root", str(tmp_path), "--existing-only", "--dry-run", "-r"],
        )
        assert result.exit_code == 0
        # Both repos should appear in dry-run output
        assert result.output.count("---") >= 2


class TestProposeCommand:
    def test_propose_writes_proposal(self, tmp_path: Path) -> None:
        central = tmp_path / "central"
        central.mkdir()

        for i in range(3):
            repo = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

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
            ],
        )
        assert result.exit_code == 0
        # File is now named by repo slug
        assert (central / "999_detected_astral-sh_ruff-pre-commit.yaml").is_file()

    def test_propose_no_repos(self, tmp_path: Path) -> None:
        central = tmp_path / "central"
        central.mkdir()
        runner = CliRunner()
        result = runner.invoke(
            cli, ["propose", "--config", str(central), "--root", str(tmp_path)]
        )
        assert result.exit_code == 0

    def test_propose_below_threshold(self, tmp_path: Path) -> None:
        central = tmp_path / "central"
        central.mkdir()

        for i in range(2):
            repo = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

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
            ],
        )
        assert result.exit_code == 0
        assert not (central / "999_detected_astral-sh_ruff-pre-commit.yaml").exists()

    def test_propose_skips_existing_hook_ids(self, tmp_path: Path) -> None:
        central = tmp_path / "central"
        central.mkdir()
        # Existing proposal file already has the ruff hook
        _ = (central / "999_detected_astral-sh_ruff-pre-commit.yaml").write_text(
            "- repo: https://github.com/astral-sh/ruff-pre-commit\n"
            + "  rev: v1.0.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
        )

        for i in range(3):
            repo = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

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
            ],
        )
        assert result.exit_code == 0
        # File should not have been modified (hook already present)
        content = (central / "999_detected_astral-sh_ruff-pre-commit.yaml").read_text()
        assert content.count("ruff") == 2  # repo URL + hook id

    def test_propose_interactive_reject(self, tmp_path: Path) -> None:
        central = tmp_path / "central"
        central.mkdir()

        for i in range(3):
            repo = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["propose", "--config", str(central), "--root", str(tmp_path)],
            input="n\n",
        )
        assert result.exit_code == 0
        assert not (central / "999_detected_astral-sh_ruff-pre-commit.yaml").exists()

    def test_propose_interactive_delete(self, tmp_path: Path) -> None:
        central = tmp_path / "central"
        central.mkdir()

        repos: list[Path] = []
        for i in range(3):
            repo = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)
            repos.append(repo)

        runner = CliRunner()
        result = runner.invoke(
            cli,
            ["propose", "--config", str(central), "--root", str(tmp_path)],
            input="d\n",
        )
        assert result.exit_code == 0
        # Hook files should be deleted (they had only one hook)
        for repo in repos:
            assert not (repo / ".pre-commit-config.d" / "050_ruff.yaml").exists()

    def test_propose_reads_existing_config_yaml(self, tmp_path: Path) -> None:
        central = tmp_path / "central"
        central.mkdir()

        # Repos with existing .pre-commit-config.yaml (not .d/ files)
        for i in range(3):
            repo = _make_repo(tmp_path / f"repo{i}")
            config = repo / ".pre-commit-config.yaml"
            _ = config.write_text(f"repos:\n{SAMPLE_HOOK}")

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
            ],
        )
        assert result.exit_code == 0
        assert (central / "999_detected_astral-sh_ruff-pre-commit.yaml").is_file()

    def test_propose_custom_min_count(self, tmp_path: Path) -> None:
        central = tmp_path / "central"
        central.mkdir()

        for i in range(2):
            repo = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK)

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
                "2",
            ],
        )
        assert result.exit_code == 0
        assert (central / "999_detected_astral-sh_ruff-pre-commit.yaml").is_file()


SAMPLE_HOOK_WITH_ARGS = """\
- repo: https://github.com/astral-sh/ruff-pre-commit
  rev: v1.0.0
  hooks:
    - id: ruff
      args: [--fix]
"""

SAMPLE_HOOK_WITH_CHECK = """\
- repo: https://github.com/astral-sh/ruff-pre-commit
  rev: v1.0.0
  hooks:
    - id: ruff
      args: [--check]
"""


class TestProposeVariantMerging:
    def test_merge_variants_accept_all_uses_most_frequent(self, tmp_path: Path) -> None:
        """--accept-all with variants should use most_frequent strategy."""
        central = tmp_path / "central"
        central.mkdir()

        # 2 repos with --fix, 1 with --check
        for i in range(2):
            repo = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(
                repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK_WITH_ARGS
            )
        repo = _make_repo(tmp_path / "repo2", with_config_d=True)
        _write_hook(
            repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK_WITH_CHECK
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
        target = central / "999_detected_astral-sh_ruff-pre-commit.yaml"
        assert target.is_file()
        content = target.read_text()
        # Most frequent is --fix
        assert "--fix" in content

    def test_no_merge_variants_flag(self, tmp_path: Path) -> None:
        """--no-merge-variants should skip variant analysis."""
        central = tmp_path / "central"
        central.mkdir()

        for i in range(2):
            repo = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(
                repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK_WITH_ARGS
            )
        repo = _make_repo(tmp_path / "repo2", with_config_d=True)
        _write_hook(
            repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK_WITH_CHECK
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
                "--no-merge-variants",
                "--min-count",
                "3",
            ],
        )
        assert result.exit_code == 0
        target = central / "999_detected_astral-sh_ruff-pre-commit.yaml"
        assert target.is_file()

    def test_ya_action_deletes_perfect_matches(self, tmp_path: Path) -> None:
        """'ya' action should delete only perfect matches from source files."""
        central = tmp_path / "central"
        central.mkdir()

        repos: list[Path] = []
        for i in range(2):
            repo = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(
                repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK_WITH_ARGS
            )
            repos.append(repo)
        # Third repo with different args — should NOT be deleted
        repo = _make_repo(tmp_path / "repo2", with_config_d=True)
        _write_hook(
            repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK_WITH_CHECK
        )
        repos.append(repo)

        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "propose",
                "--config",
                str(central),
                "--root",
                str(tmp_path),
                "--min-count",
                "3",
            ],
            # f for frequent variant resolution, then ya to accept+delete matches
            input="f\nya\n",
        )
        assert result.exit_code == 0
        # Repos with --fix should have their hook deleted
        for i in range(2):
            assert not (repos[i] / ".pre-commit-config.d" / "050_ruff.yaml").exists()
        # Repo with --check should still have its hook (not a perfect match)
        assert (repos[2] / ".pre-commit-config.d" / "050_ruff.yaml").exists()

    def test_yp_action_deletes_all(self, tmp_path: Path) -> None:
        """'yp' action should delete all source hooks regardless of match."""
        central = tmp_path / "central"
        central.mkdir()

        repos: list[Path] = []
        for i in range(2):
            repo = _make_repo(tmp_path / f"repo{i}", with_config_d=True)
            _write_hook(
                repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK_WITH_ARGS
            )
            repos.append(repo)
        repo = _make_repo(tmp_path / "repo2", with_config_d=True)
        _write_hook(
            repo / ".pre-commit-config.d", "050_ruff.yaml", SAMPLE_HOOK_WITH_CHECK
        )
        repos.append(repo)

        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "propose",
                "--config",
                str(central),
                "--root",
                str(tmp_path),
                "--min-count",
                "3",
            ],
            # f for frequent variant resolution, then yp to accept+delete all
            input="f\nyp\n",
        )
        assert result.exit_code == 0
        # All repos should have their hook deleted
        for r in repos:
            assert not (r / ".pre-commit-config.d" / "050_ruff.yaml").exists()


class TestSimplifyVariants:
    def test_simplify_detects_variants_dry_run(self, tmp_path: Path) -> None:
        """Variant detection should log differences in dry-run mode."""
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        central = tmp_path / "central"
        central.mkdir()
        _write_hook(central, "100_ruff.yaml", SAMPLE_HOOK_WITH_ARGS)
        _write_hook(
            repo / ".pre-commit-config.d", "100_ruff.yaml", SAMPLE_HOOK_WITH_CHECK
        )

        runner = CliRunner()
        result = runner.invoke(
            cli,
            [
                "simplify",
                "--config",
                str(central),
                "--root",
                str(tmp_path),
                "--dry-run",
            ],
        )
        assert result.exit_code == 0
        # Both files should still exist (dry run)
        assert (central / "100_ruff.yaml").is_file()
        assert (repo / ".pre-commit-config.d" / "100_ruff.yaml").is_file()

    def test_keep_writes_resolved_values_to_override(self, tmp_path: Path) -> None:
        """The keep action stores the resolved values in the override file."""
        repo = _make_repo(tmp_path / "repo", with_config_d=True)
        central = tmp_path / "central"
        override = repo / ".pre-commit-config.d" / "100_ruff.yaml"
        _write_hook(central, "100_ruff.yaml", SAMPLE_HOOK_WITH_CHECK)
        _write_hook(override.parent, override.name, SAMPLE_HOOK_WITH_ARGS)

        result = CliRunner().invoke(
            cli,
            ["simplify", "--config", str(central), "--root", str(tmp_path)],
            input="l\nk\n",
        )

        assert result.exit_code == 0, result.output
        text = override.read_text()
        assert "--check" in text
        assert "--fix" not in text
        assert (central / "100_ruff.yaml").read_text() == SAMPLE_HOOK_WITH_CHECK


class TestLogging:
    def test_loglevel_option(self, tmp_path: Path) -> None:
        runner = CliRunner()
        result = runner.invoke(
            cli, ["--loglevel", "DEBUG", "check-install", "--root", str(tmp_path)]
        )
        assert result.exit_code == 0

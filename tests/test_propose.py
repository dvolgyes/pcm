from pathlib import Path

import pytest
from ruamel.yaml import YAML

from pcm.propose import Proposal, find_proposals, normalize_repo_entry


class TestNormalizeRepoEntry:
    def test_strips_rev(self) -> None:
        entry = {
            "repo": "https://github.com/org/repo",
            "rev": "v1.0.0",
            "hooks": [{"id": "ruff"}],
        }
        normalized = normalize_repo_entry(entry)
        assert "rev" not in normalized
        assert normalized["repo"] == "https://github.com/org/repo"

    def test_ignores_whitespace(self) -> None:
        e1 = {
            "repo": "https://github.com/org/repo",
            "rev": "v1.0",
            "hooks": [{"id": "ruff"}],
        }
        e2 = {
            "repo": "https://github.com/org/repo",
            "rev": "v2.0",
            "hooks": [{"id": "ruff"}],
        }
        assert normalize_repo_entry(e1) == normalize_repo_entry(e2)

    def test_different_hooks_differ(self) -> None:
        e1 = {
            "repo": "https://github.com/org/repo",
            "rev": "v1.0",
            "hooks": [{"id": "ruff"}],
        }
        e2 = {
            "repo": "https://github.com/org/repo",
            "rev": "v1.0",
            "hooks": [{"id": "mypy"}],
        }
        assert normalize_repo_entry(e1) != normalize_repo_entry(e2)


class TestFindProposals:
    def _make_hook_content(self, repo_url: str, rev: str, hook_id: str) -> str:
        return f"- repo: {repo_url}\n  rev: {rev}\n  hooks:\n    - id: {hook_id}\n"

    def test_proposes_when_3_occurrences(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        repo_contents: dict[str, list[str]] = {}
        for i in range(3):
            repo_contents[f"repo{i}"] = [
                self._make_hook_content(
                    "https://github.com/org/ruff", f"v{i}.0", "ruff"
                ),
            ]

        proposals = find_proposals(repo_contents, config_dir, min_count=3)
        assert len(proposals) == 1
        assert proposals[0].hook_id == "ruff"
        assert proposals[0].repo_url == "https://github.com/org/ruff"

    def test_no_proposal_below_threshold(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        repo_contents: dict[str, list[str]] = {}
        for i in range(2):
            repo_contents[f"repo{i}"] = [
                self._make_hook_content(
                    "https://github.com/org/ruff", f"v{i}.0", "ruff"
                ),
            ]

        proposals = find_proposals(repo_contents, config_dir, min_count=3)
        assert proposals == []

    def test_picks_highest_version(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        repo_contents: dict[str, list[str]] = {
            "repo0": [
                self._make_hook_content("https://github.com/org/ruff", "v1.0.0", "ruff")
            ],
            "repo1": [
                self._make_hook_content("https://github.com/org/ruff", "v2.5.0", "ruff")
            ],
            "repo2": [
                self._make_hook_content("https://github.com/org/ruff", "v1.3.0", "ruff")
            ],
        }

        proposals = find_proposals(repo_contents, config_dir, min_count=3)
        assert proposals[0].best_rev == "v2.5.0"

    def test_skips_existing_central_file(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()
        (config_dir / "999_detected_ruff.yaml").write_text("existing")

        repo_contents: dict[str, list[str]] = {}
        for i in range(3):
            repo_contents[f"repo{i}"] = [
                self._make_hook_content(
                    "https://github.com/org/ruff", f"v{i}.0", "ruff"
                ),
            ]

        proposals = find_proposals(repo_contents, config_dir, min_count=3)
        assert len(proposals) == 1
        assert proposals[0].already_exists

    def test_multiple_hooks_same_repo_entry(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        content = (
            "- repo: https://github.com/org/multi\n"
            "  rev: v1.0\n"
            "  hooks:\n"
            "    - id: check-a\n"
            "    - id: check-b\n"
        )
        repo_contents: dict[str, list[str]] = {}
        for i in range(3):
            repo_contents[f"repo{i}"] = [content]

        proposals = find_proposals(repo_contents, config_dir, min_count=3)
        assert len(proposals) == 1

    def test_version_sorting_with_v_prefix(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        repo_contents: dict[str, list[str]] = {
            "r0": [self._make_hook_content("https://github.com/org/x", "v10.0", "x")],
            "r1": [self._make_hook_content("https://github.com/org/x", "v2.0", "x")],
            "r2": [self._make_hook_content("https://github.com/org/x", "v9.0", "x")],
        }

        proposals = find_proposals(repo_contents, config_dir, min_count=3)
        assert proposals[0].best_rev == "v10.0"


class TestProposalContent:
    def test_generates_valid_yaml(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        repo_contents: dict[str, list[str]] = {}
        for i in range(3):
            repo_contents[f"repo{i}"] = [
                f"- repo: https://github.com/org/ruff\n  rev: v{i + 1}.0\n  hooks:\n    - id: ruff\n",
            ]

        proposals = find_proposals(repo_contents, config_dir, min_count=3)
        yaml = YAML()
        parsed = yaml.load(proposals[0].content)
        assert isinstance(parsed, list)
        assert parsed[0]["repo"] == "https://github.com/org/ruff"
        assert parsed[0]["rev"] == "v3.0"

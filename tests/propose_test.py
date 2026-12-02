from pathlib import Path

from pre_commit_manager.yamlio.hook_entries import hook_entries
from pre_commit_manager.yamlio.is_map import is_map
from pre_commit_manager.yamlio.load import load_text
from pre_commit_manager.yamlio.repos import repo_entries
from pre_commit_manager.propose import (
    delete_hook_from_file,
    delete_hook_if_matches,
    extract_repo_slug,
    find_hook_proposals,
    load_existing_hook_ids,
    merge_hooks_into_file,
)


class TestExtractRepoSlug:
    def test_github_url(self) -> None:
        url = "https://github.com/pre-commit/pre-commit-hooks"
        assert extract_repo_slug(url) == "pre-commit_pre-commit-hooks"

    def test_trailing_slash(self) -> None:
        url = "https://github.com/astral-sh/ruff-pre-commit/"
        assert extract_repo_slug(url) == "astral-sh_ruff-pre-commit"

    def test_dot_git_suffix(self) -> None:
        url = "https://github.com/org/repo.git"
        assert extract_repo_slug(url) == "org_repo"

    def test_short_url(self) -> None:
        url = "https://example.com/repo"
        assert extract_repo_slug(url) == "example.com_repo"


class TestFindHookProposals:
    def _make_content(self, repo_url: str, rev: str, hook_id: str) -> str:
        return f"- repo: {repo_url}\n  rev: {rev}\n  hooks:\n    - id: {hook_id}\n"

    def test_per_hook_counting(self, tmp_path: Path) -> None:
        """Different hook subsets from same repo count independently."""
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        # Repo A and B have check-yaml only; Repo C has check-yaml + check-toml
        content_yaml_only = (
            "- repo: https://github.com/pre-commit/pre-commit-hooks\n"
            "  rev: v4.0\n"
            "  hooks:\n"
            "    - id: check-yaml\n"
        )
        content_both = (
            "- repo: https://github.com/pre-commit/pre-commit-hooks\n"
            "  rev: v4.1\n"
            "  hooks:\n"
            "    - id: check-yaml\n"
            "    - id: check-toml\n"
        )

        repo_contents: dict[str, list[tuple[str, Path]]] = {
            "repoA": [(content_yaml_only, tmp_path / "a.yaml")],
            "repoB": [(content_yaml_only, tmp_path / "b.yaml")],
            "repoC": [(content_both, tmp_path / "c.yaml")],
        }

        proposals = find_hook_proposals(repo_contents, config_dir, min_count=3)
        assert len(proposals) == 1  # one RepoProposal
        hook_ids = {h.hook_id for h in proposals[0].hooks}
        assert "check-yaml" in hook_ids
        # check-toml only in 1 repo, shouldn't qualify
        assert "check-toml" not in hook_ids

    def test_proposes_when_3_occurrences(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        repo_contents: dict[str, list[tuple[str, Path]]] = {}
        for i in range(3):
            repo_contents[f"repo{i}"] = [
                (
                    self._make_content(
                        "https://github.com/org/ruff", f"v{i}.0", "ruff"
                    ),
                    tmp_path / f"src{i}.yaml",
                ),
            ]

        proposals = find_hook_proposals(repo_contents, config_dir, min_count=3)
        assert len(proposals) == 1
        assert proposals[0].hooks[0].hook_id == "ruff"
        assert proposals[0].repo_url == "https://github.com/org/ruff"

    def test_no_proposal_below_threshold(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        repo_contents: dict[str, list[tuple[str, Path]]] = {}
        for i in range(2):
            repo_contents[f"repo{i}"] = [
                (
                    self._make_content(
                        "https://github.com/org/ruff", f"v{i}.0", "ruff"
                    ),
                    tmp_path / f"src{i}.yaml",
                ),
            ]

        proposals = find_hook_proposals(repo_contents, config_dir, min_count=3)
        assert not proposals

    def test_picks_highest_version(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        repo_contents: dict[str, list[tuple[str, Path]]] = {
            "repo0": [
                (
                    self._make_content("https://github.com/org/ruff", "v1.0.0", "ruff"),
                    tmp_path / "s0.yaml",
                )
            ],
            "repo1": [
                (
                    self._make_content("https://github.com/org/ruff", "v2.5.0", "ruff"),
                    tmp_path / "s1.yaml",
                )
            ],
            "repo2": [
                (
                    self._make_content("https://github.com/org/ruff", "v1.3.0", "ruff"),
                    tmp_path / "s2.yaml",
                )
            ],
        }

        proposals = find_hook_proposals(repo_contents, config_dir, min_count=3)
        assert proposals[0].best_rev == "v2.5.0"

    def test_target_path_uses_slug(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        repo_contents: dict[str, list[tuple[str, Path]]] = {}
        for i in range(3):
            repo_contents[f"repo{i}"] = [
                (
                    self._make_content(
                        "https://github.com/pre-commit/pre-commit-hooks",
                        "v4.0",
                        "check-yaml",
                    ),
                    tmp_path / f"s{i}.yaml",
                ),
            ]

        proposals = find_hook_proposals(repo_contents, config_dir, min_count=3)
        assert (
            proposals[0].target_path.name
            == "999_detected_pre-commit_pre-commit-hooks.yaml"
        )

    def test_multiple_hooks_same_repo_grouped(self, tmp_path: Path) -> None:
        """Multiple qualifying hooks from the same repo -> one RepoProposal."""
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        content = (
            "- repo: https://github.com/org/multi\n"
            "  rev: v1.0\n"
            "  hooks:\n"
            "    - id: check-a\n"
            "    - id: check-b\n"
        )
        repo_contents: dict[str, list[tuple[str, Path]]] = {}
        for i in range(3):
            repo_contents[f"repo{i}"] = [(content, tmp_path / f"s{i}.yaml")]

        proposals = find_hook_proposals(repo_contents, config_dir, min_count=3)
        assert len(proposals) == 1
        hook_ids = {h.hook_id for h in proposals[0].hooks}
        assert hook_ids == {"check-a", "check-b"}

    def test_deduplicates_within_repo(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        content = self._make_content("https://github.com/org/ruff", "v1.0", "ruff")
        repo_contents: dict[str, list[tuple[str, Path]]] = {
            # Same hook twice in one repo shouldn't double-count
            "repo0": [
                (content, tmp_path / "a.yaml"),
                (content, tmp_path / "b.yaml"),
            ],
            "repo1": [(content, tmp_path / "c.yaml")],
            "repo2": [(content, tmp_path / "d.yaml")],
        }

        proposals = find_hook_proposals(repo_contents, config_dir, min_count=3)
        assert len(proposals) == 1
        assert proposals[0].hooks[0].count == 3

    def test_handles_repos_key_format(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        content = "repos:\n- repo: https://github.com/org/ruff\n  rev: v1.0\n  hooks:\n    - id: ruff\n"
        repo_contents: dict[str, list[tuple[str, Path]]] = {}
        for i in range(3):
            repo_contents[f"repo{i}"] = [(content, tmp_path / f"s{i}.yaml")]

        proposals = find_hook_proposals(repo_contents, config_dir, min_count=3)
        assert len(proposals) == 1

    def test_tracks_source_files(self, tmp_path: Path) -> None:
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        repo_contents: dict[str, list[tuple[str, Path]]] = {}
        for i in range(3):
            src = tmp_path / f"src{i}.yaml"
            repo_contents[f"repo{i}"] = [
                (
                    self._make_content("https://github.com/org/ruff", "v1.0", "ruff"),
                    src,
                ),
            ]

        proposals = find_hook_proposals(repo_contents, config_dir, min_count=3)
        assert len(proposals[0].hooks[0].source_files) == 3


class TestLoadExistingHookIds:
    def test_returns_empty_for_missing_file(self, tmp_path: Path) -> None:
        assert not load_existing_hook_ids(tmp_path / "missing.yaml")

    def test_reads_hook_ids(self, tmp_path: Path) -> None:
        f = tmp_path / "proposal.yaml"
        _ = f.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
            + "    - id: ruff-format\n"
        )
        assert load_existing_hook_ids(f) == {"ruff", "ruff-format"}

    def test_reads_repos_key_format(self, tmp_path: Path) -> None:
        f = tmp_path / "proposal.yaml"
        _ = f.write_text(
            "repos:\n"
            + "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
        )
        assert load_existing_hook_ids(f) == {"ruff"}


class TestMergeHooksIntoFile:
    def test_creates_new_file(self, tmp_path: Path) -> None:
        target = tmp_path / "999_detected_org_ruff.yaml"
        merge_hooks_into_file(
            target,
            "https://github.com/org/ruff",
            "v1.0",
            [{"id": "ruff"}],
        )
        assert target.is_file()
        data = repo_entries(load_text(target.read_text()))
        assert data[0]["repo"] == "https://github.com/org/ruff"
        assert data[0]["hooks"] == [{"id": "ruff"}]

    def test_appends_new_hooks(self, tmp_path: Path) -> None:
        target = tmp_path / "proposal.yaml"
        _ = target.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
        )
        merge_hooks_into_file(
            target,
            "https://github.com/org/ruff",
            "v2.0",
            [{"id": "ruff-format"}],
        )
        data = repo_entries(load_text(target.read_text()))
        hook_ids = [h["id"] for h in hook_entries(data[0])]
        assert "ruff" in hook_ids
        assert "ruff-format" in hook_ids

    def test_skips_duplicate_hook_ids(self, tmp_path: Path) -> None:
        target = tmp_path / "proposal.yaml"
        _ = target.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
        )
        merge_hooks_into_file(
            target,
            "https://github.com/org/ruff",
            "v2.0",
            [{"id": "ruff"}],
        )
        data = repo_entries(load_text(target.read_text()))
        assert len(hook_entries(data[0])) == 1

    def test_adds_new_repo_entry(self, tmp_path: Path) -> None:
        target = tmp_path / "proposal.yaml"
        _ = target.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
        )
        merge_hooks_into_file(
            target,
            "https://github.com/other/mypy",
            "v0.9",
            [{"id": "mypy"}],
        )
        data = repo_entries(load_text(target.read_text()))
        assert len(data) == 2
        assert data[1]["repo"] == "https://github.com/other/mypy"


class TestDeleteHookFromFile:
    def test_removes_single_hook(self, tmp_path: Path) -> None:
        f = tmp_path / "hook.yaml"
        _ = f.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
            + "    - id: ruff-format\n"
        )
        result = delete_hook_from_file(f, "https://github.com/org/ruff", "ruff")
        assert result
        data = repo_entries(load_text(f.read_text()))
        hook_ids = [h["id"] for h in hook_entries(data[0])]
        assert "ruff" not in hook_ids
        assert "ruff-format" in hook_ids

    def test_removes_entry_when_last_hook(self, tmp_path: Path) -> None:
        f = tmp_path / "hook.yaml"
        _ = f.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
        )
        result = delete_hook_from_file(f, "https://github.com/org/ruff", "ruff")
        assert result
        assert not f.exists()  # file deleted when empty

    def test_returns_false_for_missing_file(self, tmp_path: Path) -> None:
        assert not delete_hook_from_file(tmp_path / "nope.yaml", "url", "id")

    def test_returns_false_when_hook_not_found(self, tmp_path: Path) -> None:
        f = tmp_path / "hook.yaml"
        _ = f.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
        )
        result = delete_hook_from_file(f, "https://github.com/org/ruff", "nonexistent")
        assert not result

    def test_preserves_other_repo_entries(self, tmp_path: Path) -> None:
        f = tmp_path / "hook.yaml"
        _ = f.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
            + "- repo: https://github.com/other/mypy\n"
            + "  rev: v0.9\n"
            + "  hooks:\n"
            + "    - id: mypy\n"
        )
        result = delete_hook_from_file(f, "https://github.com/org/ruff", "ruff")
        assert result
        data = repo_entries(load_text(f.read_text()))
        assert len(data) == 1
        assert data[0]["repo"] == "https://github.com/other/mypy"

    def test_handles_repos_key_format(self, tmp_path: Path) -> None:
        f = tmp_path / "config.yaml"
        _ = f.write_text(
            "repos:\n"
            + "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
            + "    - id: ruff-format\n"
        )
        result = delete_hook_from_file(f, "https://github.com/org/ruff", "ruff")
        assert result
        loaded = load_text(f.read_text())
        assert is_map(loaded)
        assert "repos" in loaded
        hook_ids = [h["id"] for h in hook_entries(repo_entries(loaded)[0])]
        assert hook_ids == ["ruff-format"]


class TestAllEntriesPopulated:
    def test_all_entries_collected(self, tmp_path: Path) -> None:
        """all_entries should contain every hook entry seen across repos."""
        config_dir = tmp_path / "central"
        config_dir.mkdir()

        content_fix = (
            "- repo: https://github.com/org/ruff\n"
            "  rev: v1.0\n"
            "  hooks:\n"
            "    - id: ruff\n"
            "      args: [--fix]\n"
        )
        content_check = (
            "- repo: https://github.com/org/ruff\n"
            "  rev: v1.0\n"
            "  hooks:\n"
            "    - id: ruff\n"
            "      args: [--check]\n"
        )

        repo_contents: dict[str, list[tuple[str, Path]]] = {
            "repo0": [(content_fix, tmp_path / "a.yaml")],
            "repo1": [(content_fix, tmp_path / "b.yaml")],
            "repo2": [(content_check, tmp_path / "c.yaml")],
        }

        proposals = find_hook_proposals(repo_contents, config_dir, min_count=3)
        assert len(proposals) == 1
        hp = proposals[0].hooks[0]
        assert len(hp.all_entries) == 3
        # Should have both --fix and --check entries
        args_seen = {str(e.get("args")) for e in hp.all_entries}
        assert str(["--fix"]) in args_seen
        assert str(["--check"]) in args_seen


class TestMergeLocalMetaRepos:
    def test_merge_local_repo_omits_rev(self, tmp_path: Path) -> None:
        target = tmp_path / "999_detected_local.yaml"
        merge_hooks_into_file(target, "local", "", [{"id": "my-hook"}])
        data = repo_entries(load_text(target.read_text()))
        assert "rev" not in data[0]

    def test_merge_meta_repo_omits_rev(self, tmp_path: Path) -> None:
        target = tmp_path / "999_detected_meta.yaml"
        merge_hooks_into_file(target, "meta", "", [{"id": "check-hooks-apply"}])
        data = repo_entries(load_text(target.read_text()))
        assert "rev" not in data[0]


class TestDeleteHookIfMatches:
    def test_deletes_on_perfect_match(self, tmp_path: Path) -> None:
        f = tmp_path / "hook.yaml"
        _ = f.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
            + "      args:\n"
            + "        - --fix\n"
        )
        reference = {"id": "ruff", "args": ["--fix"]}
        result = delete_hook_if_matches(
            f, "https://github.com/org/ruff", "ruff", reference
        )
        assert result
        assert not f.exists()

    def test_does_not_delete_on_mismatch(self, tmp_path: Path) -> None:
        f = tmp_path / "hook.yaml"
        _ = f.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
            + "      args:\n"
            + "        - --fix\n"
        )
        reference = {"id": "ruff", "args": ["--check"]}
        result = delete_hook_if_matches(
            f, "https://github.com/org/ruff", "ruff", reference
        )
        assert not result
        assert f.exists()

    def test_returns_false_for_missing_file(self, tmp_path: Path) -> None:
        result = delete_hook_if_matches(
            tmp_path / "nope.yaml", "url", "id", {"id": "x"}
        )
        assert not result

    def test_returns_false_when_hook_not_found(self, tmp_path: Path) -> None:
        f = tmp_path / "hook.yaml"
        _ = f.write_text(
            "- repo: https://github.com/org/ruff\n"
            + "  rev: v1.0\n"
            + "  hooks:\n"
            + "    - id: ruff\n"
        )
        result = delete_hook_if_matches(
            f, "https://github.com/org/ruff", "nonexistent", {"id": "nonexistent"}
        )
        assert not result

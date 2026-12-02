from pathlib import Path

from pre_commit_manager.discovery import find_git_repos


class TestFindGitRepos:
    def _make_repo(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)
        (path / ".git").mkdir()

    def test_finds_repos(self, tmp_path: Path) -> None:
        self._make_repo(tmp_path / "repo1")
        self._make_repo(tmp_path / "repo2")
        repos = find_git_repos(tmp_path)
        assert len(repos) == 2

    def test_ignores_non_repos(self, tmp_path: Path) -> None:
        (tmp_path / "not_a_repo").mkdir()
        repos = find_git_repos(tmp_path)
        assert not repos

    def test_root_is_repo(self, tmp_path: Path) -> None:
        (tmp_path / ".git").mkdir()
        repos = find_git_repos(tmp_path)
        assert len(repos) == 1
        assert repos[0] == tmp_path

    def test_empty_dir(self, tmp_path: Path) -> None:
        assert not find_git_repos(tmp_path)

    def test_existing_only_filter(self, tmp_path: Path) -> None:
        self._make_repo(tmp_path / "with_config")
        (tmp_path / "with_config" / ".pre-commit-config.d").mkdir()
        self._make_repo(tmp_path / "without_config")
        repos = find_git_repos(tmp_path, existing_only=True)
        assert len(repos) == 1
        assert repos[0].name == "with_config"

    def test_shallow_skips_nested(self, tmp_path: Path) -> None:
        self._make_repo(tmp_path / "outer")
        self._make_repo(tmp_path / "outer" / "inner")
        repos = find_git_repos(tmp_path)
        assert len(repos) == 1
        assert repos[0].name == "outer"

    def test_recursive_finds_nested(self, tmp_path: Path) -> None:
        self._make_repo(tmp_path / "outer")
        self._make_repo(tmp_path / "outer" / "inner")
        repos = find_git_repos(tmp_path, recursive=True)
        names = {r.name for r in repos}
        assert names == {"outer", "inner"}

    def test_shallow_finds_deeply_nested_non_repo_dirs(self, tmp_path: Path) -> None:
        """A repo two levels deep with no repo in between is still found."""
        (tmp_path / "a" / "b").mkdir(parents=True)
        self._make_repo(tmp_path / "a" / "b" / "repo")
        repos = find_git_repos(tmp_path)
        assert len(repos) == 1
        assert repos[0].name == "repo"

    def test_shallow_skips_sub_repos_but_keeps_siblings(self, tmp_path: Path) -> None:
        self._make_repo(tmp_path / "parent_repo")
        self._make_repo(tmp_path / "parent_repo" / "child_repo")
        self._make_repo(tmp_path / "sibling_repo")
        repos = find_git_repos(tmp_path)
        names = {r.name for r in repos}
        assert names == {"parent_repo", "sibling_repo"}

    def test_recursive_with_existing_only(self, tmp_path: Path) -> None:
        self._make_repo(tmp_path / "outer")
        inner = tmp_path / "outer" / "inner"
        self._make_repo(inner)
        (inner / ".pre-commit-config.d").mkdir()
        repos = find_git_repos(tmp_path, recursive=True, existing_only=True)
        assert len(repos) == 1
        assert repos[0].name == "inner"

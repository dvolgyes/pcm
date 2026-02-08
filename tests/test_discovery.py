from pathlib import Path

from pcm.discovery import find_git_repos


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
        assert repos == []

    def test_nested_repos(self, tmp_path: Path) -> None:
        self._make_repo(tmp_path / "outer")
        self._make_repo(tmp_path / "outer" / "inner")
        repos = find_git_repos(tmp_path)
        names = {r.name for r in repos}
        assert "outer" in names
        assert "inner" in names

    def test_root_is_repo(self, tmp_path: Path) -> None:
        (tmp_path / ".git").mkdir()
        repos = find_git_repos(tmp_path)
        assert len(repos) == 1
        assert repos[0] == tmp_path

    def test_empty_dir(self, tmp_path: Path) -> None:
        assert find_git_repos(tmp_path) == []

    def test_existing_only_filter(self, tmp_path: Path) -> None:
        self._make_repo(tmp_path / "with_config")
        (tmp_path / "with_config" / ".pre-commit-config.d").mkdir()
        self._make_repo(tmp_path / "without_config")
        repos = find_git_repos(tmp_path, existing_only=True)
        assert len(repos) == 1
        assert repos[0].name == "with_config"

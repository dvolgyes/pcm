import stat
from pathlib import Path

from pre_commit_manager.checker import check_pre_commit_installed


class TestCheckPreCommitInstalled:
    def _make_repo(self, path: Path) -> Path:
        path.mkdir(parents=True, exist_ok=True)
        (path / ".git" / "hooks").mkdir(parents=True)
        return path

    def test_not_installed(self, tmp_path: Path) -> None:
        repo = self._make_repo(tmp_path / "repo")
        assert not check_pre_commit_installed(repo)

    def test_installed_with_pre_commit_content(self, tmp_path: Path) -> None:
        repo = self._make_repo(tmp_path / "repo")
        hook = repo / ".git" / "hooks" / "pre-commit"
        _ = hook.write_text("#!/usr/bin/env bash\npre-commit hook\n")
        hook.chmod(hook.stat().st_mode | stat.S_IEXEC)
        assert check_pre_commit_installed(repo)

    def test_hook_exists_but_not_pre_commit(self, tmp_path: Path) -> None:
        repo = self._make_repo(tmp_path / "repo")
        hook = repo / ".git" / "hooks" / "pre-commit"
        _ = hook.write_text("#!/bin/bash\necho hello\n")
        hook.chmod(hook.stat().st_mode | stat.S_IEXEC)
        # Still counts as having a pre-commit hook file
        assert check_pre_commit_installed(repo)

    def test_no_git_dir(self, tmp_path: Path) -> None:
        assert not check_pre_commit_installed(tmp_path)

    def test_sample_hook_not_counted(self, tmp_path: Path) -> None:
        repo = self._make_repo(tmp_path / "repo")
        sample = repo / ".git" / "hooks" / "pre-commit.sample"
        _ = sample.write_text("#!/bin/bash\n")
        assert not check_pre_commit_installed(repo)

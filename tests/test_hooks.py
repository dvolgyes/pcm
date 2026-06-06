from pathlib import Path

import pytest

from pcm.hooks import (
    check_hook_schema,
    collect_hooks,
    parse_hook_filename,
    sanitize_yaml_text,
    validate_hooks,
)
from pcm.models import SourceLevel


class TestParseHookFilename:
    def test_yaml_file(self) -> None:
        priority, name, is_disable = parse_hook_filename("050_ruff.yaml")
        assert priority == 50
        assert name == "050_ruff"
        assert not is_disable

    def test_disable_file(self) -> None:
        priority, name, is_disable = parse_hook_filename("050_ruff.DISABLE")
        assert priority == 50
        assert name == "050_ruff"
        assert is_disable

    def test_three_digit_priority(self) -> None:
        priority, name, is_disable = parse_hook_filename("100_mypy.yaml")
        assert priority == 100
        assert name == "100_mypy"

    def test_invalid_no_underscore(self) -> None:
        with pytest.raises(ValueError, match="Invalid hook filename"):
            parse_hook_filename("ruff.yaml")

    def test_invalid_bad_extension(self) -> None:
        with pytest.raises(ValueError, match="Invalid hook filename"):
            parse_hook_filename("050_ruff.txt")

    def test_invalid_non_numeric_priority(self) -> None:
        with pytest.raises(ValueError, match="Invalid hook filename"):
            parse_hook_filename("abc_ruff.yaml")


class TestCollectHooks:
    def test_collects_yaml_and_disable(self, tmp_path: Path) -> None:
        d = tmp_path / "hooks"
        d.mkdir()
        (d / "050_ruff.yaml").write_text("repos:\n- repo: x\n")
        (d / "060_mypy.DISABLE").write_text("")
        (d / "readme.txt").write_text("ignore me")

        hooks = collect_hooks(d, SourceLevel.PROJECT)
        assert len(hooks) == 2
        names = {h.name for h in hooks}
        assert names == {"050_ruff", "060_mypy"}

    def test_empty_dir(self, tmp_path: Path) -> None:
        d = tmp_path / "empty"
        d.mkdir()
        hooks = collect_hooks(d, SourceLevel.PROJECT)
        assert hooks == []

    def test_nonexistent_dir(self, tmp_path: Path) -> None:
        hooks = collect_hooks(tmp_path / "nope", SourceLevel.PROJECT)
        assert hooks == []

    def test_reads_content(self, tmp_path: Path) -> None:
        d = tmp_path / "hooks"
        d.mkdir()
        content = "repos:\n- repo: https://example.com\n"
        (d / "050_ruff.yaml").write_text(content)
        hooks = collect_hooks(d, SourceLevel.PROJECT)
        assert hooks[0].content == content

    def test_disable_has_empty_content(self, tmp_path: Path) -> None:
        d = tmp_path / "hooks"
        d.mkdir()
        (d / "050_ruff.DISABLE").write_text("")
        hooks = collect_hooks(d, SourceLevel.LOCAL)
        assert hooks[0].content == ""
        assert hooks[0].is_disable


class TestValidateHooks:
    def test_same_level_yaml_and_disable_conflict(self, tmp_path: Path) -> None:
        d = tmp_path / "hooks"
        d.mkdir()
        (d / "050_ruff.yaml").write_text("repos:\n")
        (d / "050_ruff.DISABLE").write_text("")

        hooks = collect_hooks(d, SourceLevel.PROJECT)
        with pytest.raises(ValueError, match="Conflict.*050_ruff"):
            validate_hooks(hooks)

    def test_no_conflict_different_levels(self, tmp_path: Path) -> None:
        d1 = tmp_path / "project"
        d1.mkdir()
        (d1 / "050_ruff.yaml").write_text("repos:\n")
        d2 = tmp_path / "local"
        d2.mkdir()
        (d2 / "050_ruff.DISABLE").write_text("")

        hooks_p = collect_hooks(d1, SourceLevel.PROJECT)
        hooks_l = collect_hooks(d2, SourceLevel.LOCAL)
        # Should not raise
        validate_hooks(hooks_p + hooks_l)

    def test_central_priority_range(self, tmp_path: Path) -> None:
        d = tmp_path / "central"
        d.mkdir()
        (d / "050_low.yaml").write_text("repos:\n")
        hooks = collect_hooks(d, SourceLevel.CENTRAL)
        # Should not raise — all levels allow 0-999
        validate_hooks(hooks)

    def test_project_priority_range(self, tmp_path: Path) -> None:
        d = tmp_path / "project"
        d.mkdir()
        (d / "005_low.yaml").write_text("repos:\n")
        hooks = collect_hooks(d, SourceLevel.PROJECT)
        # Should not raise — all levels allow 0-999
        validate_hooks(hooks)

    def test_local_full_range(self, tmp_path: Path) -> None:
        d = tmp_path / "local"
        d.mkdir()
        (d / "001_early.yaml").write_text("repos:\n")
        hooks = collect_hooks(d, SourceLevel.LOCAL)
        # Should not raise — all levels allow 0-999
        validate_hooks(hooks)


class TestSanitizeYamlText:
    def test_smart_quotes_replaced(self) -> None:
        assert sanitize_yaml_text("\u2018hello\u2019") == "'hello'"
        assert sanitize_yaml_text("\u201chello\u201d") == '"hello"'

    def test_unicode_dashes_replaced(self) -> None:
        assert sanitize_yaml_text("foo\u2013bar") == "foo-bar"
        assert sanitize_yaml_text("foo\u2014bar") == "foo-bar"
        assert sanitize_yaml_text("foo\u2011bar") == "foo-bar"
        assert sanitize_yaml_text("foo\u2012bar") == "foo-bar"

    def test_ascii_text_unchanged(self) -> None:
        text = "- repo: https://github.com/foo\n  rev: v1.0.0\n"
        assert sanitize_yaml_text(text) == text

    def test_collect_hooks_sanitizes_content(self, tmp_path: Path) -> None:
        d = tmp_path / "hooks"
        d.mkdir()
        # Write a file with a smart quote in a string value
        (d / "100_test.yaml").write_text(
            "- repo: https://github.com/foo\n  rev: \u2018v1.0.0\u2019\n  hooks:\n  - id: foo\n"
        )
        hooks = collect_hooks(d, SourceLevel.CENTRAL)
        assert len(hooks) == 1
        assert "\u2018" not in hooks[0].content
        assert "'v1.0.0'" in hooks[0].content


class TestCheckHookSchema:
    def test_valid_hook(self) -> None:
        data = [
            {
                "repo": "https://github.com/foo/bar",
                "rev": "v1.0.0",
                "hooks": [{"id": "foo"}],
            }
        ]
        assert check_hook_schema(data, "test.yaml") == []

    def test_valid_repos_key_format(self) -> None:
        data = {
            "ci": {"skip": ["foo"]},
            "repos": [
                {
                    "repo": "https://github.com/foo/bar",
                    "rev": "v1.0.0",
                    "hooks": [{"id": "foo"}],
                }
            ],
        }
        assert check_hook_schema(data, "test.yaml") == []

    def test_local_repo_skips_hooks_check(self) -> None:
        data = [{"repo": "local", "hooks": [{"id": "my-hook"}]}]
        assert check_hook_schema(data, "test.yaml") == []

    def test_meta_repo_skips_hooks_check(self) -> None:
        data = [{"repo": "meta", "hooks": [{"id": "check-hooks-apply"}]}]
        assert check_hook_schema(data, "test.yaml") == []

    def test_not_a_list(self) -> None:
        violations = check_hook_schema({"repo": "foo"}, "bad.yaml")
        assert len(violations) == 1
        assert "top-level" in violations[0]

    def test_missing_repo_key(self) -> None:
        violations = check_hook_schema([{"rev": "v1.0.0"}], "bad.yaml")
        assert any("'repo'" in v for v in violations)

    def test_missing_hooks_key(self) -> None:
        data = [{"repo": "https://github.com/foo/bar", "rev": "v1.0.0"}]
        violations = check_hook_schema(data, "bad.yaml")
        assert any("'hooks'" in v for v in violations)

    def test_hook_missing_id(self) -> None:
        data = [
            {
                "repo": "https://github.com/foo/bar",
                "rev": "v1.0.0",
                "hooks": [{"args": ["--fix"]}],
            }
        ]
        violations = check_hook_schema(data, "bad.yaml")
        assert any("'id'" in v for v in violations)

    def test_collect_hooks_warns_on_schema_violation(self, tmp_path: Path) -> None:
        from unittest.mock import patch

        d = tmp_path / "hooks"
        d.mkdir()
        # Missing 'hooks:' key — like the uv_secure bug
        (d / "050_bad.yaml").write_text(
            "- repo: https://github.com/foo/bar\n  rev: v1.0.0\n"
        )
        with patch("pcm.hooks.logger") as mock_logger:
            hooks = collect_hooks(d, SourceLevel.CENTRAL)
        assert len(hooks) == 1  # still collected
        warning_msgs = [str(c.args[0]) for c in mock_logger.warning.call_args_list]
        assert any("'hooks'" in m for m in warning_msgs)

    def test_collect_hooks_skips_malformed_yaml(self, tmp_path: Path) -> None:
        d = tmp_path / "hooks"
        d.mkdir()
        (d / "050_bad.yaml").write_text(": invalid: [\n")
        hooks = collect_hooks(d, SourceLevel.CENTRAL)
        assert len(hooks) == 0

from pathlib import Path

from pre_commit_manager.models import ResolvedHook, SourceLevel
from pre_commit_manager.render_writer import write_config
from pre_commit_manager.renderer import render_hooks
from pre_commit_manager.yamlio.load import load_text
from pre_commit_manager.yamlio.repos import repo_entries


def _resolved(
    name: str = "050_ruff",
    priority: int = 50,
    source: SourceLevel = SourceLevel.PROJECT,
    yaml_content: str = "- repo: https://github.com/ruff/ruff\n  rev: v1.0\n  hooks:\n    - id: ruff\n",
    disabled: bool = False,
    also_in: list[str] | None = None,
) -> ResolvedHook:
    return ResolvedHook(
        name=name,
        priority=priority,
        source=source,
        filename=f"{name}.yaml",
        yaml_content=yaml_content,
        disabled=disabled,
        also_in=also_in or [],
    )


class TestRenderHooks:
    def test_single_hook(self) -> None:
        hooks = [_resolved()]
        output = render_hooks(hooks)
        assert output.startswith("---\n")
        assert "ci:" in output
        assert "skip: []" in output
        assert "repos:" in output
        assert "https://github.com/ruff/ruff" in output

    def test_provenance_comment(self) -> None:
        hooks = [_resolved()]
        output = render_hooks(hooks)
        assert "050_ruff.yaml" in output
        assert "project" in output

    def test_disabled_hooks_excluded(self) -> None:
        hooks = [_resolved(disabled=True)]
        output = render_hooks(hooks)
        assert "https://github.com/ruff/ruff" not in output
        # But the disabled hook should be mentioned in comments
        assert "disabled" in output.lower()

    def test_multiple_hooks_merged(self) -> None:
        hooks = [
            _resolved(
                name="050_ruff",
                priority=50,
                yaml_content="- repo: https://github.com/ruff/ruff\n  rev: v1.0\n  hooks:\n    - id: ruff\n",
            ),
            _resolved(
                name="100_mypy",
                priority=100,
                yaml_content="- repo: https://github.com/pre-commit/mirrors-mypy\n  rev: v1.0\n  hooks:\n    - id: mypy\n",
            ),
        ]
        output = render_hooks(hooks)
        assert "ruff" in output
        assert "mypy" in output

    def test_empty_hooks(self) -> None:
        output = render_hooks([])
        assert "ci:" in output
        assert "skip: []" in output
        assert "repos:" in output

    def test_long_entry_stays_on_one_line(self) -> None:
        command = (
            "uvx deptry . -pri DEP004=tests/ -ee scripts/ -ee .venv "
            "-pmnm ruamel-yaml=ruamel,gitpython=git,loguru=loguru,"
            "pytest-xdist=pytest_xdist,python-magic=magic"
        )
        hooks = [
            _resolved(
                name="010_deptry",
                yaml_content=(
                    "- repo: local\n"
                    "  hooks:\n"
                    "  - id: deptry\n"
                    f"    entry: {command}\n"
                    "    language: system\n"
                ),
            )
        ]
        output = render_hooks(hooks)

        assert f"entry: {command}" in output
        assert "\n      pytest-xdist" not in output

    def test_no_generated_header(self) -> None:
        output = render_hooks([])
        assert output.split("ci:", 1)[0].strip() == "---"

    def test_dict_form_repos_are_rendered(self) -> None:
        hooks = [
            _resolved(
                yaml_content=(
                    "repos:\n"
                    "- repo: https://github.com/ruff/ruff\n"
                    "  rev: v1.0\n"
                    "  hooks:\n"
                    "  - id: ruff\n"
                ),
            )
        ]
        output = render_hooks(hooks)
        assert "https://github.com/ruff/ruff" in output
        assert "skip: []" in output

    def test_ci_skip_entries_follow_hook_order(self) -> None:
        hooks = [
            _resolved(
                name="100_mypy",
                priority=100,
                yaml_content=(
                    "ci:\n"
                    "  skip: [mypy]\n"
                    "repos:\n"
                    "- repo: https://github.com/pre-commit/mirrors-mypy\n"
                    "  rev: v1.0\n"
                    "  hooks:\n"
                    "  - id: mypy\n"
                ),
            ),
            _resolved(
                name="410_uv-secure",
                priority=410,
                yaml_content=(
                    "ci:\n"
                    "  skip: [uv-secure]\n"
                    "repos:\n"
                    "- repo: https://github.com/owenlamont/uv-secure\n"
                    "  rev: v0.17.2\n"
                    "  hooks:\n"
                    "  - id: uv-secure\n"
                ),
            ),
        ]
        output = render_hooks(hooks)
        assert "skip: [mypy, uv-secure]" in output
        assert output.index("mypy") < output.index("uv-secure")


class TestCommentPlacement:
    def test_comment_before_repo_entry(self) -> None:
        hooks = [_resolved()]
        output = render_hooks(hooks)
        lines = output.splitlines()
        # Find the indented source comment and check the next non-empty line is "  - repo:"
        for i, line in enumerate(lines):
            if line.startswith("  # Source: 050_ruff"):
                next_lines = [item for item in lines[i + 1 :] if item.strip()]
                assert next_lines[0].startswith("  - repo:")
                break
        else:
            raise AssertionError("Source comment not found")

    def test_repo_body_is_indented_under_repos(self) -> None:
        output = render_hooks([_resolved()])
        lines = output.splitlines()
        repos_idx = next(i for i, item in enumerate(lines) if item == "repos:")
        body = [item for item in lines[repos_idx + 1 :] if item.strip()]

        assert body
        assert all(item.startswith("  ") for item in body)
        assert (
            "  - repo: https://github.com/ruff/ruff\n"
            "    rev: v1.0\n"
            "    hooks:\n"
            "      - id: ruff\n"
        ) in output

    def test_comment_after_repos_key(self) -> None:
        hooks = [_resolved()]
        output = render_hooks(hooks)
        lines = output.splitlines()
        repos_idx = next(i for i, item in enumerate(lines) if item.strip() == "repos:")
        # The source comment should come after "repos:", not before it
        for i in range(repos_idx + 1, len(lines)):
            line = lines[i].strip()
            if line:
                assert line.startswith("#"), (
                    f"Expected comment after repos:, got: {line}"
                )
                break

    def test_blank_line_between_entries(self) -> None:
        hooks = [
            _resolved(
                name="050_ruff",
                priority=50,
                yaml_content="- repo: https://github.com/ruff/ruff\n  rev: v1.0\n  hooks:\n    - id: ruff\n",
            ),
            _resolved(
                name="100_mypy",
                priority=100,
                yaml_content="- repo: https://github.com/pre-commit/mirrors-mypy\n  rev: v1.0\n  hooks:\n    - id: mypy\n",
            ),
        ]
        output = render_hooks(hooks)
        # Between end of first entry and comment of second, there should be a blank line
        lines = output.splitlines()
        for i, line in enumerate(lines):
            if "100_mypy" in line:
                # Line before comment should be blank
                assert lines[i - 1].strip() == "", (
                    f"Expected blank line before second entry comment, got: {lines[i - 1]!r}"
                )
                break

    def test_disabled_comment_in_body(self) -> None:
        hooks = [
            _resolved(disabled=True),
            _resolved(
                name="100_mypy",
                priority=100,
                yaml_content="- repo: https://github.com/pre-commit/mirrors-mypy\n  rev: v1.0\n  hooks:\n    - id: mypy\n",
            ),
        ]
        output = render_hooks(hooks)
        lines = output.splitlines()
        # DISABLED comment should appear after "repos:"
        repos_idx = next(i for i, item in enumerate(lines) if item.strip() == "repos:")
        disabled_idx = next(i for i, item in enumerate(lines) if "DISABLED" in item)
        assert disabled_idx > repos_idx


class TestWriteConfig:
    def test_writes_file(self, tmp_path: Path) -> None:
        target = tmp_path / ".pre-commit-config.yaml"
        content = "repos: []\n"
        write_config(target, content)
        assert target.read_text() == content

    def test_overwrites_existing(self, tmp_path: Path) -> None:
        target = tmp_path / ".pre-commit-config.yaml"
        _ = target.write_text("old content")
        write_config(target, "new content")
        assert target.read_text() == "new content"


class TestLocalMetaRevStripping:
    def test_local_repo_rev_stripped(self) -> None:
        hooks = [
            _resolved(
                name="999_local",
                priority=999,
                yaml_content=(
                    "- repo: local\n  rev: ''\n  hooks:\n    - id: my-local-hook\n"
                ),
            )
        ]
        output = render_hooks(hooks)
        for entry in repo_entries(load_text(output)):
            if entry["repo"] == "local":
                assert "rev" not in entry

    def test_meta_repo_rev_stripped(self) -> None:
        hooks = [
            _resolved(
                name="999_meta",
                priority=999,
                yaml_content=(
                    "- repo: meta\n  rev: ''\n  hooks:\n    - id: check-hooks-apply\n"
                ),
            )
        ]
        output = render_hooks(hooks)
        for entry in repo_entries(load_text(output)):
            if entry["repo"] == "meta":
                assert "rev" not in entry

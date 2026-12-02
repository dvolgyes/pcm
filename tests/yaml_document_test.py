"""Test YAML document-start normalization."""

from pathlib import Path

from pre_commit_manager.yaml_document import ensure_yaml_document_start


class TestEnsureYamlDocumentStart:
    """Verify document starts without reformatting YAML content.

    Attributes:
        No instance attributes.
    """

    def test_adds_missing_document_start(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "hook.yaml"
        original = b"- repo: local\r\n  hooks:\r\n  - id: example\r\n"
        _ = hook_file.write_bytes(original)

        changed = ensure_yaml_document_start(hook_file)

        assert changed
        assert hook_file.read_bytes() == b"---\n" + original

    def test_preserves_existing_document_start(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "hook.yaml"
        original = b"---\n- repo: local\n  hooks:\n  - id: example\n"
        _ = hook_file.write_bytes(original)

        changed = ensure_yaml_document_start(hook_file)

        assert not changed
        assert hook_file.read_bytes() == original

    def test_dry_run_does_not_write(self, tmp_path: Path) -> None:
        hook_file = tmp_path / "hook.yaml"
        original = b"- repo: local\n  hooks:\n  - id: example\n"
        _ = hook_file.write_bytes(original)

        changed = ensure_yaml_document_start(hook_file, dry_run=True)

        assert changed
        assert hook_file.read_bytes() == original

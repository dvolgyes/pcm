"""Hook file parsing, collection, and validation."""

from pre_commit_manager.hooks.collect import collect_hooks
from pre_commit_manager.hooks.filename import parse_hook_filename
from pre_commit_manager.hooks.sanitize import sanitize_yaml_text
from pre_commit_manager.hooks.schema import check_hook_schema
from pre_commit_manager.hooks.validate import validate_hooks

__all__ = [
    "check_hook_schema",
    "collect_hooks",
    "parse_hook_filename",
    "sanitize_yaml_text",
    "validate_hooks",
]

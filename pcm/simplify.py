"""Find and remove redundant hook files across source levels."""

from typing import Any, cast

from ruamel.yaml import YAML

from pcm.models import HookFile
from pcm.variants import HookVariants, collect_variants


def _normalize_content(content: str) -> str:
    """Normalize whitespace for content comparison."""
    return " ".join(content.split())


def find_redundant_hooks(hooks: list[HookFile]) -> list[HookFile]:
    """Find hooks that duplicate a more generic (lower-rank) source.

    A local hook identical to a project hook is redundant.
    A project hook identical to a central hook is redundant.
    Comparison ignores whitespace differences.
    DISABLE files are not considered for deduplication.
    """
    # Group by name, only yaml files
    by_name: dict[str, list[HookFile]] = {}
    for h in hooks:
        if not h.is_disable:
            by_name.setdefault(h.name, []).append(h)

    redundant: list[HookFile] = []
    for group in by_name.values():
        if len(group) < 2:
            continue
        # Sort by priority_rank: central=0, project=1, local=2
        group.sort(key=lambda h: h.source.priority_rank)

        # The most generic (lowest rank) is the authority
        authority = group[0]
        authority_normalized = _normalize_content(authority.content)

        redundant.extend(
            h
            for h in group[1:]
            if _normalize_content(h.content) == authority_normalized
        )

    return redundant


def _extract_hooks_by_key(content: str) -> dict[tuple[str, str], dict[str, Any]]:
    """Parse YAML content and return {(repo_url, hook_id): hook_entry_dict}."""
    yaml = YAML()
    data = yaml.load(content)
    if data is None:
        return {}

    entries: list[dict[str, Any]] = []
    if isinstance(data, list):
        entries = cast("list[dict[str, Any]]", data)
    elif isinstance(data, dict) and "repos" in data:
        entries = cast("list[dict[str, Any]]", data["repos"])

    result: dict[tuple[str, str], dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict) or "repo" not in entry:
            continue
        repo_url = str(entry["repo"])
        for hook in entry.get("hooks", []):
            if isinstance(hook, dict) and "id" in hook:
                hook_id = str(hook["id"])
                result[(repo_url, hook_id)] = dict(hook)
    return result


def find_variant_hooks(
    hooks: list[HookFile],
) -> list[tuple[HookFile, HookFile, HookVariants]]:
    """Find hooks with same name but different content across source levels.

    Returns (authority, override, variants) tuples where authority is the more
    generic source level and override is the more specific one.
    Only includes pairs where content differs (exact duplicates are handled
    by find_redundant_hooks).
    """
    # Group by name, only yaml files
    by_name: dict[str, list[HookFile]] = {}
    for h in hooks:
        if not h.is_disable:
            by_name.setdefault(h.name, []).append(h)

    results: list[tuple[HookFile, HookFile, HookVariants]] = []
    for group in by_name.values():
        if len(group) < 2:
            continue
        # Sort by priority_rank: central=0, project=1, local=2
        group.sort(key=lambda h: h.source.priority_rank)

        authority = group[0]
        authority_normalized = _normalize_content(authority.content)
        authority_hooks = _extract_hooks_by_key(authority.content)

        for override in group[1:]:
            # Skip exact duplicates — those are handled by find_redundant_hooks
            if _normalize_content(override.content) == authority_normalized:
                continue

            override_hooks = _extract_hooks_by_key(override.content)

            # Find common (repo_url, hook_id) pairs with different entries
            common_keys = set(authority_hooks) & set(override_hooks)
            for key in common_keys:
                auth_entry = authority_hooks[key]
                ovr_entry = override_hooks[key]
                variants = collect_variants(key[0], key[1], [auth_entry, ovr_entry])
                if variants.differing_properties:
                    results.append((authority, override, variants))

    return results

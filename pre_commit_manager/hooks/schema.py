"""Check the schema of parsed hook files."""

from pre_commit_manager.hooks.hook_ids import check_hook_ids
from pre_commit_manager.yamlio.is_map import is_map
from pre_commit_manager.yamlio.is_seq import is_seq


def _check_repo_entry(filename: str, index: int, entry: object) -> list[str]:
    """Return schema violations for one repo entry."""
    if not is_map(entry):
        return [f"{filename}: entry {index} must be a mapping"]

    if "repo" not in entry:
        return [f"{filename}: entry {index} missing required key 'repo'"]

    repo = str(entry["repo"])
    if repo in {"local", "meta"}:
        return []
    if "hooks" not in entry:
        return [f"{filename}: repo {repo!r} missing required key 'hooks'"]
    return check_hook_ids(filename, repo, entry["hooks"])


def _schema_entries(data: object, filename: str) -> tuple[list[object], list[str]]:
    """Return repo entries and top-level schema violations."""
    if is_seq(data):
        return data, []

    if not (is_map(data) and "repos" in data):
        return [], [f"{filename}: top-level must be a list of repo entries"]

    entries = data["repos"]
    if not is_seq(entries):
        return [], [f"{filename}: 'repos' must be a list of repo entries"]
    return entries, []


def check_hook_schema(data: object, filename: str) -> list[str]:
    """Return schema violation messages for a parsed hook YAML file."""
    entries, top_level_violations = _schema_entries(data, filename)
    if top_level_violations:
        return top_level_violations

    violations: list[str] = []
    for index, entry in enumerate(entries):
        violations.extend(_check_repo_entry(filename, index, entry))
    return violations

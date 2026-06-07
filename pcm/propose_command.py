"""Implementation for the propose CLI command."""

from pathlib import Path
from typing import Any, cast

import click
from loguru import logger

from pcm.discovery import find_git_repos
from pcm.hooks import collect_hooks
from pcm.models import SourceLevel
from pcm.propose import (
    HookProposal,
    RepoProposal,
    delete_hook_from_file,
    delete_hook_if_matches,
    find_hook_proposals,
    load_existing_hook_ids,
    merge_hooks_into_file,
)
from pcm.variants import (
    HookVariants,
    PropertyVariant,
    collect_variants,
    format_editor_content,
    format_variant_summary,
    merge_hook_entry,
    parse_editor_result,
)


def run_propose(
    config_dir: str,
    root: str,
    recursive: bool,
    accept_all: bool,
    min_count: int,
    merge_variants: bool,
) -> None:
    """Propose promoting common hooks to central config."""
    config_path = Path(config_dir)
    repos = find_git_repos(Path(root), recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    repo_contents = _collect_repo_contents(repos)
    if not repo_contents:
        logger.info("No hook content found in any repo.")
        return

    repo_proposals = find_hook_proposals(
        repo_contents, config_path, min_count=min_count
    )
    if not repo_proposals:
        logger.info("No proposals found.")
        return

    for proposal_num, repo_proposal in enumerate(repo_proposals, 1):
        _process_repo_proposal(proposal_num, repo_proposal, accept_all, merge_variants)


def _collect_repo_contents(repos: list[Path]) -> dict[str, list[tuple[str, Path]]]:
    """Collect hook YAML content by repository."""
    repo_contents: dict[str, list[tuple[str, Path]]] = {}
    for repo in repos:
        contents = _repo_contents(repo)
        if contents:
            repo_contents[str(repo)] = contents
    return repo_contents


def _repo_contents(repo: Path) -> list[tuple[str, Path]]:
    """Collect hook YAML content for one repository."""
    contents = _hook_file_contents(repo / ".pre-commit-config.d", SourceLevel.PROJECT)
    contents.extend(
        _hook_file_contents(repo / ".pre-commit-local-config.d", SourceLevel.LOCAL)
    )
    config_file = repo / ".pre-commit-config.yaml"
    if config_file.is_file():
        contents.append((config_file.read_text(), config_file))
    return contents


def _hook_file_contents(directory: Path, source: SourceLevel) -> list[tuple[str, Path]]:
    """Collect non-disable hook file content from one hook directory."""
    hooks = collect_hooks(directory, source)
    return [(hook.content, hook.path) for hook in hooks if not hook.is_disable]


def _process_repo_proposal(
    proposal_num: int,
    repo_proposal: RepoProposal,
    accept_all: bool,
    merge_variants: bool,
) -> None:
    """Prompt for all hook proposals in one repo group."""
    existing_ids = load_existing_hook_ids(repo_proposal.target_path)
    accepted_hooks: list[dict[str, Any]] = []
    hook_index = 0
    total_hooks = len(repo_proposal.hooks)

    for hook_proposal in repo_proposal.hooks:
        if hook_proposal.hook_id in existing_ids:
            logger.info(
                f"  Already exists: {hook_proposal.hook_id} "
                f"in {repo_proposal.target_path.name}"
            )
            continue

        hook_index += 1
        _log_hook_proposal(proposal_num, hook_index, total_hooks, hook_proposal)
        accepted = _process_hook_proposal(hook_proposal, accept_all, merge_variants)
        if accepted is not None:
            accepted_hooks.append(accepted)

    if accepted_hooks:
        merge_hooks_into_file(
            repo_proposal.target_path,
            repo_proposal.repo_url,
            repo_proposal.best_rev,
            accepted_hooks,
        )
        logger.info(f"  Wrote: {repo_proposal.target_path}")


def _log_hook_proposal(
    proposal_num: int, hook_index: int, total_hooks: int, hook_proposal: HookProposal
) -> None:
    """Log one hook proposal summary."""
    logger.info(
        f"  Proposal #{proposal_num}: {hook_proposal.hook_id}, "
        f"{hook_index} of {total_hooks}, ({hook_proposal.repo_url}) "
        f"- found in {hook_proposal.count} repos, best rev: {hook_proposal.best_rev}"
    )


def _process_hook_proposal(
    hook_proposal: HookProposal, accept_all: bool, merge_variants: bool
) -> dict[str, Any] | None:
    """Prompt for one hook proposal and apply requested deletion side effects."""
    merged_entry = _merged_hook_entry(hook_proposal, accept_all, merge_variants)
    action = _proposal_action(hook_proposal.hook_id, accept_all)
    _apply_proposal_action(hook_proposal, merged_entry, action)
    if action in ("y", "ya", "yp"):
        return merged_entry
    return None


def _merged_hook_entry(
    hook_proposal: HookProposal, accept_all: bool, merge_variants: bool
) -> dict[str, Any]:
    """Return the hook entry to write for a proposal."""
    if not merge_variants or len(hook_proposal.all_entries) <= 1:
        return hook_proposal.hook_entry

    variants = collect_variants(
        hook_proposal.repo_url, hook_proposal.hook_id, hook_proposal.all_entries
    )
    if not variants.differing_properties:
        return hook_proposal.hook_entry

    logger.info(format_variant_summary(variants))
    resolutions = _variant_resolutions(variants, accept_all)
    return merge_hook_entry(
        hook_proposal.hook_id, variants.common_properties, resolutions
    )


def _variant_resolutions(variants: HookVariants, accept_all: bool) -> dict[str, object]:
    """Resolve all differing variant properties."""
    if accept_all:
        return {
            prop.property_name: prop.most_frequent
            for prop in variants.differing_properties
        }

    resolutions: dict[str, object] = {}
    for prop in variants.differing_properties:
        strategy = click.prompt(
            f"    {prop.property_name}: [f]requent / [l]ongest / [e]dit",
            type=click.Choice(["f", "l", "e"], case_sensitive=False),
            default="f",
        )
        resolutions[prop.property_name] = _resolve_variant_property(strategy, prop)
    return resolutions


def _resolve_variant_property(strategy: str, prop: PropertyVariant) -> object:
    """Resolve one variant property by strategy."""
    if strategy == "f":
        return prop.most_frequent
    if strategy == "l":
        return prop.longest

    edited = click.edit(format_editor_content(prop))
    if not edited:
        return prop.most_frequent

    parsed = parse_editor_result(edited)
    return prop.most_frequent if parsed is None else parsed


def _proposal_action(hook_id: str, accept_all: bool) -> str:
    """Return the selected action for a hook proposal."""
    if accept_all:
        return "y"
    return cast(
        "str",
        click.prompt(
            f"  Accept {hook_id}? "
            "[y]es/[n]o/[ya] yes+delete matches/[yp] yes+delete all/[d]elete everywhere",
            type=click.Choice(["y", "n", "ya", "yp", "d"], case_sensitive=False),
            default="y",
        ),
    )


def _apply_proposal_action(
    hook_proposal: HookProposal, merged_entry: dict[str, Any], action: str
) -> None:
    """Apply deletion side effects for a proposal action."""
    if action == "ya":
        _delete_matching_sources(hook_proposal, merged_entry)
    elif action in ("yp", "d"):
        _delete_all_sources(hook_proposal)
    elif action == "n":
        logger.info(f"  Skipped: {hook_proposal.hook_id}")


def _delete_matching_sources(
    hook_proposal: HookProposal, merged_entry: dict[str, Any]
) -> None:
    """Delete source hooks that perfectly match the accepted entry."""
    for src_file in hook_proposal.source_files:
        if delete_hook_if_matches(
            src_file, hook_proposal.repo_url, hook_proposal.hook_id, merged_entry
        ):
            logger.info(f"  Deleted matching {hook_proposal.hook_id} from {src_file}")


def _delete_all_sources(hook_proposal: HookProposal) -> None:
    """Delete all source hooks for a proposal."""
    for src_file in hook_proposal.source_files:
        if delete_hook_from_file(
            src_file, hook_proposal.repo_url, hook_proposal.hook_id
        ):
            logger.info(f"  Deleted {hook_proposal.hook_id} from {src_file}")

"""CLI commands for PCM — Pre-Commit Manager."""

import io
import sys
from pathlib import Path
from typing import Any, cast

import click
from loguru import logger
from ruamel.yaml import YAML

from pcm.checker import check_pre_commit_installed
from pcm.discovery import find_git_repos
from pcm.hooks import collect_hooks, validate_hooks
from pcm.models import HookFile, SourceLevel
from pcm.renderer import render_hooks, write_config
from pcm.resolver import resolve_hooks
from pcm.propose import (
    delete_hook_from_file,
    delete_hook_if_matches,
    find_hook_proposals,
    load_existing_hook_ids,
    merge_hooks_into_file,
)
from pcm.simplify import find_redundant_hooks, find_variant_hooks
from pcm.variants import (
    collect_variants,
    format_editor_content,
    format_variant_summary,
    merge_hook_entry,
    parse_editor_result,
)
from pcm.updater import fetch_latest_tag, update_rev_in_file


def _setup_logging(logfile: str | None, loglevel: str) -> None:
    """Configure loguru: remove defaults, add stderr + optional file."""
    logger.remove()
    logger.add(sys.stderr, level=loglevel.upper())
    if logfile:
        logger.add(logfile, level=loglevel.upper())


def _ensure_local_in_gitignore(repo: Path) -> None:
    """Auto-add .pre-commit-local-config.d/ to .gitignore if missing."""
    gitignore = repo / ".gitignore"
    entry = ".pre-commit-local-config.d/"
    if gitignore.is_file():
        content = gitignore.read_text()
        if entry in content:
            return
        if not content.endswith("\n"):
            content += "\n"
        content += entry + "\n"
        gitignore.write_text(content)
    else:
        gitignore.write_text(entry + "\n")
    logger.info(f"Added {entry} to {gitignore}")


def _rewrite_hook_in_file(
    file_path: Path, repo_url: str, hook_id: str, new_entry: dict[str, Any]
) -> None:
    """Rewrite a specific hook entry in a YAML file with a new entry dict."""
    yaml = YAML()
    data = yaml.load(file_path.read_text())
    if data is None:
        return

    entries: list[dict[str, Any]] = []
    is_repos_dict = isinstance(data, dict) and "repos" in data
    if isinstance(data, list):
        entries = cast("list[dict[str, Any]]", data)
    elif is_repos_dict:
        entries = cast("list[dict[str, Any]]", data["repos"])

    for entry in entries:
        if not isinstance(entry, dict) or str(entry.get("repo", "")) != repo_url:
            continue
        hooks = entry.get("hooks", [])
        for i, hook in enumerate(hooks):
            if isinstance(hook, dict) and str(hook.get("id", "")) == hook_id:
                hooks[i] = new_entry
                break

    buf = io.StringIO()
    yaml.dump(data, buf)
    file_path.write_text(buf.getvalue())


def _collect_all_hooks(repo: Path, config_dir: Path | None) -> list[HookFile]:
    """Collect hooks from all three levels for a repo."""
    all_hooks: list[HookFile] = []

    if config_dir:
        all_hooks.extend(collect_hooks(config_dir, SourceLevel.CENTRAL))
    all_hooks.extend(collect_hooks(repo / ".pre-commit-config.d", SourceLevel.PROJECT))
    all_hooks.extend(
        collect_hooks(repo / ".pre-commit-local-config.d", SourceLevel.LOCAL)
    )
    return all_hooks


@click.group()
@click.option("--logfile", default=None, help="Optional log file output.")
@click.option(
    "--loglevel", default="INFO", help="Log level (DEBUG, INFO, WARNING, ERROR)."
)
def cli(logfile: str | None, loglevel: str) -> None:
    """PCM — Pre-Commit Manager."""
    _setup_logging(logfile, loglevel)


@cli.command()
@click.option(
    "--config",
    "config_dir",
    type=click.Path(exists=True),
    default=None,
    help="Central hooks directory.",
)
@click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan for repos.",
)
@click.option(
    "--all", "scan_all", is_flag=True, default=False, help="Apply to all git repos."
)
@click.option(
    "--existing-only",
    is_flag=True,
    default=False,
    help="Only repos with .pre-commit-config.d/.",
)
@click.option("--dry-run", is_flag=True, default=False, help="Print without writing.")
@click.option(
    "-r", "--recursive", is_flag=True, default=False, help="Include nested repos."
)
def render(
    config_dir: str | None,
    root: str,
    scan_all: bool,
    existing_only: bool,
    dry_run: bool,
    recursive: bool,
) -> None:
    """Render .pre-commit-config.yaml for discovered repos."""
    root_path = Path(root)
    config_path = Path(config_dir) if config_dir else None

    if not scan_all and not existing_only:
        existing_only = click.confirm(
            "No --all or --existing-only given. Use --existing-only?", default=True
        )
        if not existing_only:
            scan_all = True

    repos = find_git_repos(root_path, existing_only=existing_only, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        logger.info(f"Processing: {repo}")
        all_hooks = _collect_all_hooks(repo, config_path)

        if not all_hooks:
            logger.info(f"  Skipped (no hook files): {repo}")
            continue

        try:
            validate_hooks(all_hooks)
        except ValueError as e:
            logger.error(f"  Validation error in {repo}: {e}")
            continue

        resolved = resolve_hooks(all_hooks)
        for rh in resolved:
            status = "disabled" if rh.disabled else f"active ({rh.source.value})"
            also = f" [also in: {', '.join(rh.also_in)}]" if rh.also_in else ""
            logger.info(f"  {rh.name}: {status}{also}")

        output = render_hooks(resolved)

        if dry_run:
            click.echo(f"--- {repo / '.pre-commit-config.yaml'} ---")
            click.echo(output)
        else:
            write_config(repo / ".pre-commit-config.yaml", output)
            _ensure_local_in_gitignore(repo)
            logger.info(f"  Wrote: {repo / '.pre-commit-config.yaml'}")


@cli.command()
@click.option(
    "--config",
    "config_dir",
    type=click.Path(exists=True),
    default=None,
    help="Central hooks directory.",
)
@click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan.",
)
@click.option(
    "--all", "update_all", is_flag=True, default=False, help="Update all source levels."
)
@click.option(
    "--global",
    "update_global",
    is_flag=True,
    default=False,
    help="Update central hooks.",
)
@click.option(
    "--project",
    "update_project",
    is_flag=True,
    default=False,
    help="Update project hooks.",
)
@click.option(
    "--local", "update_local", is_flag=True, default=False, help="Update local hooks."
)
@click.option(
    "--dry-run", is_flag=True, default=False, help="Show updates without writing."
)
@click.option(
    "-r", "--recursive", is_flag=True, default=False, help="Include nested repos."
)
def update(
    config_dir: str | None,
    root: str,
    update_all: bool,
    update_global: bool,
    update_project: bool,
    update_local: bool,
    dry_run: bool,
    recursive: bool,
) -> None:
    """Update rev: fields to latest tags in hook files."""
    root_path = Path(root)
    config_path = Path(config_dir) if config_dir else None

    # Default to --all if nothing specified
    if not any([update_all, update_global, update_project, update_local]):
        update_all = True

    levels_to_update: set[SourceLevel] = set()
    if update_all or update_global:
        levels_to_update.add(SourceLevel.CENTRAL)
    if update_all or update_project:
        levels_to_update.add(SourceLevel.PROJECT)
    if update_all or update_local:
        levels_to_update.add(SourceLevel.LOCAL)

    repos = find_git_repos(root_path, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    tag_cache: dict[str, str | None] = {}

    def _get_latest_tag(repo_url: str) -> str | None:
        if repo_url not in tag_cache:
            tag_cache[repo_url] = fetch_latest_tag(repo_url)
        return tag_cache[repo_url]

    def _process_hooks(hooks: list[HookFile], label: str) -> None:
        for hook in hooks:
            yaml = YAML()
            try:
                data = yaml.load(hook.content)
            except Exception as e:
                logger.warning(f"Skipping malformed file {hook.path}: {e}")
                continue
            if not isinstance(data, list):
                continue

            for entry in data:
                if not isinstance(entry, dict) or "repo" not in entry:
                    continue
                repo_url = str(entry["repo"])
                if repo_url == "local":
                    logger.debug(f"  Skipping local hook in {hook.path.name}")
                    continue
                current_rev = str(entry.get("rev", ""))
                logger.info(f"  Checking {hook.path.name}: {repo_url} ({current_rev})")
                latest = _get_latest_tag(repo_url)
                if latest is None:
                    logger.warning(f"  No tag found for {repo_url}")
                    continue
                if current_rev == latest:
                    logger.info(f"  Already at latest: {latest}")
                    continue
                if dry_run:
                    logger.info(
                        f"  Would update {hook.path.name}: {current_rev} -> {latest}"
                    )
                elif update_rev_in_file(hook.path, latest):
                    logger.info(
                        f"  Updated {hook.path.name}: {current_rev} -> {latest}"
                    )

    # Phase 1: Process central hooks once (not per-repo)
    if SourceLevel.CENTRAL in levels_to_update and config_path:
        logger.info(f"Updating central hooks: {config_path}")
        central_hooks = [
            h
            for h in collect_hooks(config_path, SourceLevel.CENTRAL)
            if not h.is_disable
        ]
        _process_hooks(central_hooks, "central")

    # Phase 2: Process project + local hooks per repo
    per_repo_levels = levels_to_update - {SourceLevel.CENTRAL}
    for repo in repos:
        logger.info(f"Processing: {repo}")
        repo_hooks: list[HookFile] = []
        if SourceLevel.PROJECT in per_repo_levels:
            repo_hooks.extend(
                collect_hooks(repo / ".pre-commit-config.d", SourceLevel.PROJECT)
            )
        if SourceLevel.LOCAL in per_repo_levels:
            repo_hooks.extend(
                collect_hooks(repo / ".pre-commit-local-config.d", SourceLevel.LOCAL)
            )
        yaml_hooks = [h for h in repo_hooks if not h.is_disable]

        if not yaml_hooks:
            logger.info(f"  No hook files to update in {repo}")
            continue

        _process_hooks(yaml_hooks, str(repo))


@cli.command("check-install")
@click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan.",
)
@click.option(
    "-r", "--recursive", is_flag=True, default=False, help="Include nested repos."
)
def check_install(
    root: str,
    recursive: bool,
) -> None:
    """Check which repos have pre-commit installed."""
    root_path = Path(root)
    repos = find_git_repos(root_path, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        installed = check_pre_commit_installed(repo)
        status = "installed" if installed else "MISSING"
        logger.info(f"{repo}: pre-commit hook {status}")


@cli.command()
@click.option(
    "--config",
    "config_dir",
    type=click.Path(exists=True),
    default=None,
    help="Central hooks directory.",
)
@click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan for repos.",
)
@click.option(
    "--dry-run", is_flag=True, default=False, help="Show what would be removed."
)
@click.option(
    "-r", "--recursive", is_flag=True, default=False, help="Include nested repos."
)
def simplify(
    config_dir: str | None,
    root: str,
    dry_run: bool,
    recursive: bool,
) -> None:
    """Remove hook files that duplicate a more generic source level."""
    root_path = Path(root)
    config_path = Path(config_dir) if config_dir else None

    repos = find_git_repos(root_path, existing_only=True, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    for repo in repos:
        logger.info(f"Processing: {repo}")
        all_hooks = _collect_all_hooks(repo, config_path)

        if not all_hooks:
            logger.info(f"  Skipped (no hook files): {repo}")
            continue

        redundant = find_redundant_hooks(all_hooks)
        if redundant:
            for h in redundant:
                if dry_run:
                    logger.info(
                        f"  Would remove: {h.path} (duplicate of {h.name} at a more generic level)"
                    )
                else:
                    h.path.unlink()
                    logger.info(f"  Removed: {h.path}")

        # Variant pass: hooks with same name but different content
        variant_groups = find_variant_hooks(all_hooks)
        if not redundant and not variant_groups:
            logger.info(f"  No redundant or variant hooks in {repo}")
            continue

        for authority, override, variants in variant_groups:
            logger.info(format_variant_summary(variants))

            if dry_run:
                logger.info(f"  Would need resolution: {override.path}")
                continue

            # Resolve per-property
            resolutions: dict[str, object] = {}
            for prop in variants.differing_properties:
                action = click.prompt(
                    f"    {prop.property_name}: [f]requent / [l]ongest / [e]dit",
                    type=click.Choice(["f", "l", "e"], case_sensitive=False),
                    default="f",
                )
                if action == "f":
                    resolutions[prop.property_name] = prop.most_frequent
                elif action == "l":
                    resolutions[prop.property_name] = prop.longest
                else:
                    editor_text = format_editor_content(prop)
                    edited = click.edit(editor_text)
                    if edited:
                        parsed = parse_editor_result(edited)
                        if parsed is not None:
                            resolutions[prop.property_name] = parsed
                        else:
                            resolutions[prop.property_name] = prop.most_frequent
                    else:
                        resolutions[prop.property_name] = prop.most_frequent

            overall = click.prompt(
                f"    Action for {override.path.name}: [k]eep override / [m]erge to authority / [d]elete override",
                type=click.Choice(["k", "m", "d"], case_sensitive=False),
                default="k",
            )
            if overall == "d":
                override.path.unlink()
                logger.info(f"  Deleted: {override.path}")
            elif overall == "m":
                merged = merge_hook_entry(
                    variants.hook_id, variants.common_properties, resolutions
                )
                _rewrite_hook_in_file(
                    authority.path, variants.repo_url, variants.hook_id, merged
                )
                override.path.unlink()
                logger.info(f"  Merged into {authority.path}, removed {override.path}")


@cli.command()
@click.option(
    "--config",
    "config_dir",
    type=click.Path(exists=True),
    required=True,
    help="Central hooks directory (where proposals are written).",
)
@click.option(
    "--root",
    type=click.Path(exists=True),
    default=".",
    help="Root directory to scan for repos.",
)
@click.option(
    "-r",
    "--recursive",
    is_flag=True,
    default=False,
    help="Include nested repos.",
)
@click.option(
    "--accept-all",
    is_flag=True,
    default=False,
    help="Accept all proposals without prompting.",
)
@click.option(
    "--min-count",
    type=int,
    default=3,
    help="Minimum occurrences to trigger a proposal.",
)
@click.option(
    "--merge-variants/--no-merge-variants",
    default=True,
    help="Merge differing hook variants (default: merge).",
)
def propose(
    config_dir: str,
    root: str,
    recursive: bool,
    accept_all: bool,
    min_count: int,
    merge_variants: bool,
) -> None:
    """Propose promoting common hooks to central config."""
    root_path = Path(root)
    config_path = Path(config_dir)

    repos = find_git_repos(root_path, recursive=recursive)
    if not repos:
        logger.warning("No git repos found.")
        return

    # Collect hook content from each repo, tracking source file paths
    repo_contents: dict[str, list[tuple[str, Path]]] = {}
    for repo in repos:
        contents: list[tuple[str, Path]] = []

        # Collect from project-level hook files
        project_hooks = collect_hooks(
            repo / ".pre-commit-config.d", SourceLevel.PROJECT
        )
        for h in project_hooks:
            if not h.is_disable:
                contents.append((h.content, h.path))

        # Collect from local-level hook files
        local_hooks = collect_hooks(
            repo / ".pre-commit-local-config.d", SourceLevel.LOCAL
        )
        for h in local_hooks:
            if not h.is_disable:
                contents.append((h.content, h.path))

        # Collect from existing .pre-commit-config.yaml
        config_file = repo / ".pre-commit-config.yaml"
        if config_file.is_file():
            contents.append((config_file.read_text(), config_file))

        if contents:
            repo_contents[str(repo)] = contents

    if not repo_contents:
        logger.info("No hook content found in any repo.")
        return

    repo_proposals = find_hook_proposals(
        repo_contents, config_path, min_count=min_count
    )
    if not repo_proposals:
        logger.info("No proposals found.")
        return

    for proposal_num, rp in enumerate(repo_proposals, 1):
        existing_ids = load_existing_hook_ids(rp.target_path)
        total_hooks = len(rp.hooks)

        # Per-hook prompts (hooks already sorted alphabetically)
        accepted_hooks: list[dict[str, Any]] = []
        hook_index = 0
        for hp in rp.hooks:
            if hp.hook_id in existing_ids:
                logger.info(f"  Already exists: {hp.hook_id} in {rp.target_path.name}")
                continue

            hook_index += 1
            logger.info(
                f"  Proposal #{proposal_num}: {hp.hook_id}, "
                f"{hook_index} of {total_hooks}, ({hp.repo_url}) "
                f"— found in {hp.count} repos, best rev: {hp.best_rev}"
            )

            # Variant merging
            merged_entry = hp.hook_entry
            if merge_variants and len(hp.all_entries) > 1:
                variants = collect_variants(hp.repo_url, hp.hook_id, hp.all_entries)
                if variants.differing_properties:
                    logger.info(format_variant_summary(variants))
                    resolutions: dict[str, object] = {}
                    if accept_all:
                        # Auto-pick most_frequent for all properties
                        for prop in variants.differing_properties:
                            resolutions[prop.property_name] = prop.most_frequent
                    else:
                        for prop in variants.differing_properties:
                            strategy = click.prompt(
                                f"    {prop.property_name}: [f]requent / [l]ongest / [e]dit",
                                type=click.Choice(
                                    ["f", "l", "e"], case_sensitive=False
                                ),
                                default="f",
                            )
                            if strategy == "f":
                                resolutions[prop.property_name] = prop.most_frequent
                            elif strategy == "l":
                                resolutions[prop.property_name] = prop.longest
                            else:
                                editor_text = format_editor_content(prop)
                                edited = click.edit(editor_text)
                                if edited:
                                    parsed = parse_editor_result(edited)
                                    if parsed is not None:
                                        resolutions[prop.property_name] = parsed
                                    else:
                                        resolutions[prop.property_name] = (
                                            prop.most_frequent
                                        )
                                else:
                                    resolutions[prop.property_name] = prop.most_frequent
                    merged_entry = merge_hook_entry(
                        hp.hook_id, variants.common_properties, resolutions
                    )

            if accept_all:
                action = "y"
            else:
                action = click.prompt(
                    f"  Accept {hp.hook_id}? "
                    "[y]es/[n]o/[ya] yes+delete matches/[yp] yes+delete all/[d]elete everywhere",
                    type=click.Choice(
                        ["y", "n", "ya", "yp", "d"], case_sensitive=False
                    ),
                    default="y",
                )

            if action in ("y", "ya", "yp"):
                accepted_hooks.append(merged_entry)
                if action == "ya":
                    for src_file in hp.source_files:
                        if delete_hook_if_matches(
                            src_file, hp.repo_url, hp.hook_id, merged_entry
                        ):
                            logger.info(
                                f"  Deleted matching {hp.hook_id} from {src_file}"
                            )
                elif action == "yp":
                    for src_file in hp.source_files:
                        if delete_hook_from_file(src_file, hp.repo_url, hp.hook_id):
                            logger.info(f"  Deleted {hp.hook_id} from {src_file}")
            elif action == "d":
                for src_file in hp.source_files:
                    if delete_hook_from_file(src_file, hp.repo_url, hp.hook_id):
                        logger.info(f"  Deleted {hp.hook_id} from {src_file}")
            else:
                logger.info(f"  Skipped: {hp.hook_id}")

        if accepted_hooks:
            merge_hooks_into_file(
                rp.target_path, rp.repo_url, rp.best_rev, accepted_hooks
            )
            logger.info(f"  Wrote: {rp.target_path}")

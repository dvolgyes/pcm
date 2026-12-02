"""Apply latest tags to hook files."""

from dataclasses import dataclass, field

from loguru import logger
from ruamel.yaml.error import YAMLError

from pre_commit_manager.models import HookFile
from pre_commit_manager.release_comparison import is_newer_release
from pre_commit_manager.update_command.fetch import FetchLatestTag
from pre_commit_manager.updater import update_rev_in_file
from pre_commit_manager.yaml_document import ensure_yaml_document_start
from pre_commit_manager.yamlio.load import load_text
from pre_commit_manager.yamlio.repos import repo_entries


def _entries(hook: HookFile) -> list[dict[str, object]]:
    """Load repo entries from one hook file, logging malformed YAML."""
    try:
        return repo_entries(load_text(hook.content))
    except YAMLError as e:
        logger.warning(f"Skipping malformed file {hook.path}: {e}")
        return []


@dataclass(frozen=True)
class UpdateSession:
    """Update hook revisions, fetching each repository's latest tag once.

    :ivar fetch: Latest-tag lookup for a repository URL.
    :ivar dry_run: Report updates without writing files.
    :ivar cache: Latest tag by repository URL.
    """

    fetch: FetchLatestTag
    dry_run: bool
    cache: dict[str, str | None] = field(default_factory=dict)

    def latest(self, repo_url: str) -> str | None:
        """Return the cached latest tag of a repository."""
        if repo_url not in self.cache:
            self.cache[repo_url] = self.fetch(repo_url)
        return self.cache[repo_url]

    def process(self, hooks: list[HookFile]) -> None:
        """Normalize the document start and update the revs of hook files."""
        for hook in hooks:
            if ensure_yaml_document_start(hook.path, dry_run=self.dry_run):
                action = "Would add" if self.dry_run else "Added"
                logger.info(f"  {action} YAML document start: {hook.path.name}")
            for entry in _entries(hook):
                self._process_entry(hook, entry)

    def _process_entry(self, hook: HookFile, entry: dict[str, object]) -> None:
        """Update one parsed repo entry when a newer tag exists."""
        repo_url = str(entry.get("repo", ""))
        if repo_url == "local":
            logger.debug(f"  Skipping local hook in {hook.path.name}")
            return

        current = str(entry.get("rev", ""))
        logger.info(f"  Checking {hook.path.name}: {repo_url} ({current})")
        latest = self.latest(repo_url)
        if latest is None:
            logger.warning(f"  No tag found for {repo_url}")
        elif current == latest:
            logger.info(f"  Already at latest: {latest}")
        elif not is_newer_release(current, latest):
            logger.warning(
                f"  Refusing non-upgrade for {hook.path.name}: {current} -> {latest}"
            )
        elif self.dry_run:
            logger.info(f"  Would update {hook.path.name}: {current} -> {latest}")
        elif update_rev_in_file(hook.path, latest):
            logger.info(f"  Updated {hook.path.name}: {current} -> {latest}")

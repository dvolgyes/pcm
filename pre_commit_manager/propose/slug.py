"""Derive filename slugs from repository URLs."""


def extract_repo_slug(repo_url: str) -> str:
    """Extract a slug from a repo URL for use in filenames.

    https://github.com/pre-commit/pre-commit-hooks -> pre-commit_pre-commit-hooks
    """
    url = repo_url.rstrip("/").removesuffix(".git")
    parts = url.rsplit("/", 2)
    if len(parts) >= 3:
        return f"{parts[-2]}_{parts[-1]}"
    if len(parts) == 2:
        return parts[-1]
    return url

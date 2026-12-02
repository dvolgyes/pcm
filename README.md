# pre-commit-manager (PCM)

Assemble `.pre-commit-config.yaml` from layered hook directories.

pre-commit-manager (PCM) lets you manage pre-commit hooks across multiple repositories using a three-level hierarchy:
**Central**, **Project**, and **Local**. Hook configurations live as individual YAML files in designated directories.
PCM resolves them into a single `.pre-commit-config.yaml` with full provenance tracking.

## Usage

```sh
uvx pre-commit-manager --help
```

Run PCM with `uvx` so each command uses the published package without a persistent tool installation.

To install it as a persistent tool instead:

```sh
uv tool install pre-commit-manager
pcm --help
```

The package installs two equivalent commands: `pre-commit-manager` and the short alias `pcm`. The PyPI package named
`pcm` is an unrelated project, so `uvx pcm` does not run this tool. Use `uvx pre-commit-manager` or
`uvx --from pre-commit-manager pcm`.

Requires Python 3.12 or newer.

## What PCM Does

Instead of editing `.pre-commit-config.yaml` directly, you place individual hook files in layered directories. PCM
resolves conflicts between levels and renders the final config. This lets you:

- Share a **central** set of hooks across all your repositories
- Override or extend hooks at the **project** level
- Make **local** tweaks that stay out of version control
- Promote common project hooks to central with `uvx pre-commit-manager propose`
- Keep hook revisions up to date with `uvx pre-commit-manager update`
- Start from the repository's `default-configs/` directory for a reasonable Python-oriented central hook set

## Hook File Format

### Filename Convention

Hook files follow the pattern `NNN_name.yaml` or `NNN_name.DISABLE`:

- `NNN` — a three-digit priority number (e.g., `050`, `200`, `999`)
- `name` — an identifier for the hook
- `.yaml` — enables the hook
- `.DISABLE` — disables a hook defined at a more generic level

Examples: `050_ruff.yaml`, `200_mypy.yaml`, `050_ruff.DISABLE`

### Priority Ranges

Every source level accepts priorities from `000` to `999`:

| Level | Range | Directory |
| -- | -- | -- |
| Central | 000 – 999 | Specified via `--config DIR` |
| Project | 000 – 999 | `.pre-commit-config.d/` |
| Local | 000 – 999 | `.pre-commit-local-config.d/` |

Hooks render in ascending priority order, so any level can place a hook before or after hooks from other levels.

### Hook File Content

A hook file contains a YAML list of repo entries, exactly like the `repos:` section of `.pre-commit-config.yaml`:

```yaml
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.15.0
    hooks:
      - id: ruff-check
        args: [--fix]
      - id: ruff-format
```

## Resolution Rules

PCM processes hooks in order: **Central → Project → Local**. For hooks with the same name (the `NNN_name` part):

1. The **highest-level** definition wins — Local overrides Project overrides Central
2. A `.DISABLE` file suppresses the hook entirely
3. A `.yaml` file at a higher level **re-enables** a hook disabled at a lower level
4. The rendered output includes provenance comments showing where each hook came from and what levels also defined it

## Global Options

These apply to all commands:

```
--logfile FILE    Write logs to a file
--loglevel LEVEL  Set log level: DEBUG, INFO, WARNING, ERROR (default: INFO)
```

## Commands

### pre-commit-manager render

Render `.pre-commit-config.yaml` for discovered repositories.

```
uvx pre-commit-manager render [OPTIONS]
```

| Option | Description |
| -- | -- |
| `--config DIR` | Central hooks directory |
| `--root DIR` | Root directory to scan for repos (default: `.`) |
| `--all` | Apply to all git repos under root |
| `--existing-only` | Only process repos that already have `.pre-commit-config.d/` |
| `--dry-run` | Print the rendered config to stdout without writing |
| `-r, --recursive` | Include nested git repos |

If neither `--all` nor `--existing-only` is given, PCM prompts you to choose.

Each hook block is preceded by a comment like `# Source: 050_ruff.yaml [central] (also in: project)`.

**Example:**

```sh
uvx pre-commit-manager render --config ~/hooks --root ~/projects --all --dry-run
```

### pre-commit-manager update

Update `rev:` fields to the latest stable published GitHub release. Repositories without GitHub release metadata fall
back to their highest stable version tag. PCM rejects detectable version downgrades and ignores non-version and
prerelease tags during fallback selection.

```
uvx pre-commit-manager update [OPTIONS]
```

| Option | Description |
| -- | -- |
| `--config DIR` | Central hooks directory |
| `--root DIR` | Root directory to scan (default: `.`) |
| `--all` | Update all source levels (default when nothing specified) |
| `--global` | Update central hooks only |
| `--project` | Update project-level hooks only |
| `--local` | Update local-level hooks only |
| `--dry-run` | Show what would be updated without writing |
| `-r, --recursive` | Include nested repos |

PCM caches tag lookups so the same repo URL is fetched only once per run. Hooks with `repo: local` are automatically
skipped. Central hooks are processed once (not per-repo).

**Example:**

```sh
uvx pre-commit-manager update --config ~/hooks --global --dry-run
```

### pre-commit-manager check-install

Check which repositories have the pre-commit git hook installed.

```
uvx pre-commit-manager check-install [OPTIONS]
```

| Option | Description |
| -- | -- |
| `--root DIR` | Root directory to scan (default: `.`) |
| `-r, --recursive` | Include nested repos |

**Example:**

```sh
uvx pre-commit-manager check-install --root ~/projects -r
```

### pre-commit-manager simplify

Find and remove hook files that duplicate a more generic source level. Also detects **variant** hooks — same name but
different content — and offers interactive resolution.

```
uvx pre-commit-manager simplify [OPTIONS]
```

| Option | Description |
| -- | -- |
| `--config DIR` | Central hooks directory |
| `--root DIR` | Root directory to scan (default: `.`) |
| `--dry-run` | Show what would be removed/resolved without acting |
| `-r, --recursive` | Include nested repos |

**Exact duplicates** are removed automatically (or shown with `--dry-run`).

**Variants** trigger interactive prompts for each differing property:

- `[f]requent` — use the most common value across instances
- `[l]ongest` — use the longest value (useful for `args` lists)
- `[e]dit` — open in `$EDITOR` to manually pick a value

After resolving properties, you choose what to do with the override file:

- `[k]eep` — write the resolved values into the override file and keep it
- `[m]erge` — merge resolved values into the authority file and delete the override
- `[d]` — delete the override file

**Example:**

```sh
uvx pre-commit-manager simplify --config ~/hooks --root ~/projects -r
```

### pre-commit-manager propose

Scan project and local hooks across repositories and propose promoting common hooks to the central config.

```
uvx pre-commit-manager propose [OPTIONS]
```

| Option | Description |
| -- | -- |
| `--config DIR` (required) | Central hooks directory (where proposals are written) |
| `--root DIR` | Root directory to scan (default: `.`) |
| `-r, --recursive` | Include nested repos |
| `--accept-all` | Accept all proposals without prompting |
| `--min-count N` | Minimum repo occurrences to trigger a proposal (default: 3) |
| `--merge-variants / --no-merge-variants` | Merge differing hook variants (default: merge) |

When variants exist and `--merge-variants` is active, PCM prompts for each differing property using the same
`[f]requent / [l]ongest / [e]dit` choices as `simplify`. With `--accept-all`, it auto-picks the most frequent value.

For each proposed hook, you choose an action:

- `[y]es` — accept the hook into central config
- `[n]o` — skip this hook
- `[ya]` — accept and delete matching copies from source repos
- `[yp]` — accept and delete all copies (even if they differ) from source repos
- `[d]` — delete this hook from all source repos without promoting

Hooks already present in the target central file are skipped automatically.

**Example:**

```sh
uvx pre-commit-manager propose --config ~/hooks --root ~/projects -r --min-count 2
```

## Walkthrough

Set up a central hooks directory and a project:

```sh
mkdir -p ~/central-hooks
mkdir -p ~/myproject/.pre-commit-config.d
```

From a source checkout, you can copy the default configs as a starting point:

```sh
cp default-configs/*.yaml ~/central-hooks/
```

Add a ruff hook to central:

```sh
cat > ~/central-hooks/200_ruff.yaml << 'EOF'
- repo: https://github.com/astral-sh/ruff-pre-commit
  rev: v0.15.0
  hooks:
  - id: ruff-check
    args: [--fix]
  - id: ruff-format
EOF
```

Add a project-specific mypy hook:

```sh
cat > ~/myproject/.pre-commit-config.d/300_mypy.yaml << 'EOF'
- repo: https://github.com/pre-commit/mirrors-mypy
  rev: v1.16.0
  hooks:
  - id: mypy
EOF
```

Render the config:

```sh
cd ~/myproject
uvx pre-commit-manager render --config ~/central-hooks
```

This produces `.pre-commit-config.yaml` with both ruff and mypy, each annotated with its source.

Update all hook revisions to latest:

```sh
uvx pre-commit-manager update --config ~/central-hooks
```

Once you have several projects using the same mypy hook, promote it:

```sh
uvx pre-commit-manager propose --config ~/central-hooks --root ~/projects -r --min-count 2
```

## License

pre-commit-manager is released under the BSD 3-Clause License. See [LICENSE](LICENSE) for the full text.

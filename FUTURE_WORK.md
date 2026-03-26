# Future Work — Generalization Ideas for PCM

## 1. Current Architecture — What's Generic vs Coupled

PCM's core pipeline (collect → validate → resolve → render) is surprisingly
format-agnostic. The coupling lives mostly in parsing/rendering semantics and
field names.

| Module | Reusability | Coupling |
| ----------------------------------------------------- | ----------- | --------------------------------------------------- |
| `models.py` (SourceLevel, HookFile, ResolvedHook) | ~100% | Field name `yaml_content` only |
| `resolver.py` (layered resolution) | 100% | None — pure composition logic |
| `hooks.py` (filename parsing, collection, validation) | ~90% | `.yaml`/`.DISABLE` extensions hardcoded in regex |
| `discovery.py`, `checker.py` | 100% | Git-only, format-agnostic |
| `variants.py` (property variance detection) | ~95% | Assumes `"id"` field |
| `renderer.py` | ~40% | YAML parsing, `"repos"` key, pre-commit structure |
| `simplify.py`, `propose.py` | ~50% | `repo`/`hooks`/`id` fields hardcoded |
| `updater.py` | ~30% | `"rev"` field, git tag fetching |
| `cli.py` | ~20% | Directory names, output filename, pre-commit fields |

**Key insight**: `resolver.py` is already a generic layered-override engine.
It operates on dataclasses with no knowledge of YAML, pre-commit, or any
file format. Most of the pre-commit coupling is concentrated in `renderer.py`,
`cli.py`, and the high-level commands (`simplify`, `propose`, `updater`).

## 2. Generalization Path — Layered Composition Engine

Three abstraction layers would decouple the pipeline from pre-commit:

- **ContentParser** protocol — how to read/decompose a fragment (YAML
  list-of-dicts vs Markdown sections vs plain concatenation)
- **MergeStrategy** — how fragments combine (YAML: merge repo lists;
  Markdown: concatenate with headers; TOML: deep-merge tables)
- **OutputFormatter** — how resolved content becomes a final file

A `CompositionProfile` config would drive the pipeline:

```yaml
profile:
  name: pre-commit
  extensions: [.yaml]
  disable_suffix: .DISABLE
  project_dir: .pre-commit-config.d
  local_dir: .pre-commit-local-config.d
  output: .pre-commit-config.yaml
  merge: yaml-repo-list
```

vs

```yaml
profile:
  name: claude-md
  extensions: [.md]
  disable_suffix: .DISABLE
  project_dir: .claude.d
  local_dir: .claude-local.d
  output: CLAUDE.md
  merge: markdown-concat
```

The existing `hooks.py` regex `^(\d{3})_(.+)\.(yaml|DISABLE)$` would
become `^(\d{3})_(.+)\.(EXT|DISABLE)$` where `EXT` comes from the profile.
Everything else — priority parsing, validation ranges, collection from
directories — stays the same.

## 3. Alternatives Evaluated

**Jsonnet** — Excellent composition (`+` operator, mixins). JSON output,
needs post-processing for YAML. External binary dependency. Best for:
structured config merging across large orgs.

**Pkl** (Apple) — Multi-format output (YAML/JSON/TOML/XML). "Amending"
maps well to PCM's layering. Released 2024, still maturing ecosystem.
Best for: multi-format rendering from a single source.

**CUE** — Order-independent unification (lattice-based). Powerful for
constraint validation but different semantics from PCM's "last wins"
model. Best for: detecting conflicts, enforcing schemas.

**Dhall** — Type-safe, non-Turing-complete. Strong import system.
Haskell ecosystem, steep learning curve. Best for: safety-critical
configs where you need guarantees about termination.

**Jinja2** — Python-native, trivial to integrate. Template inheritance
and includes. Best for: Markdown/text composition (CLAUDE.md use case).
Weakest for structured merging.

**Recommendation**: Don't adopt any of these as a core dependency. PCM's
own resolver is simpler and already works for the layered-override
pattern. Instead, generalize PCM's existing architecture with pluggable
profiles. Jinja2 could be an optional renderer for Markdown output with
variable interpolation.

## 4. Markdown/Prompt Composition Use Case

Concrete scenario: composing `CLAUDE.md` from fragments.

```text
~/.claude-components.d/          # Central (org-wide)
  100_core-philosophy.md
  200_code-style.md
  300_testing.md

project/.claude.d/               # Project-level
  200_code-style.md              # Override with project-specific style
  400_api-patterns.md            # Project-only section

project/.claude-local.d/         # Local (personal)
  300_testing.DISABLE            # I don't want testing rules
  500_personal-preferences.md
```

Resolution produces `CLAUDE.md` with sections ordered by priority.
Provenance tracked as HTML comments:

```html
<!-- Source: 200_code-style.md [project] (also in: central) -->
```

The merge strategy for Markdown is simple concatenation (with optional
separator lines), compared to YAML's structural repo-list merging. This
makes Markdown the easiest second format to support.

## 5. TPE Optimization of Document Components

Treat each component as a hyperparameter in an
[Optuna](https://optuna.readthedocs.io/) search space.

### Search space mapping

- Each `NNN_name` slot → `trial.suggest_categorical(name, [variant_a, variant_b, ..., "DISABLE"])`
- Priority ordering → fixed (not optimized), or also a parameter
- Conditional parameters: if `enable_cot` → suggest `cot_style`
  (brief / detailed / structured)

### Objective function

- Render the composed document (e.g. CLAUDE.md)
- Use it as system prompt for an LLM on a benchmark task set
- Measure: accuracy, latency, cost, style score, etc.
- Multi-objective Pareto optimization via
  `optuna.create_study(directions=[...])`

### Reward attribution — the key challenge

- **Ablation**: Remove each component, measure performance drop.
  Simple but assumes independence between components.
- **Shapley values**: Fair attribution across all coalitions.
  Exponential cost (2^N evaluations), but approximate methods exist
  (SHAP library, kernel SHAP).
- **Functional ANOVA**: Optuna supports `get_param_importances()` which
  decomposes variance across parameters. A practical middle ground.
- **Optuna's `trial.set_user_attr()`**: Store per-trial attribution
  data, aggregate across Pareto front.

### Practical sketch

```python
def objective(trial: optuna.Trial) -> float:
    components = {}
    for slot in available_slots:
        components[slot.name] = trial.suggest_categorical(
            slot.name, slot.variants + ["DISABLE"]
        )

    rendered = pcm_render(components)  # compose document
    score = evaluate_on_benchmark(rendered)  # use as prompt

    # Ablation attribution
    for name in components:
        if components[name] != "DISABLE":
            ablated = {**components, name: "DISABLE"}
            ablated_score = evaluate_on_benchmark(pcm_render(ablated))
            trial.set_user_attr(f"attr_{name}", score - ablated_score)

    return score
```

### Connection to DSPy

DSPy's MIPROv2 already does Bayesian optimization over prompt
instructions. PCM's layered composition could feed into DSPy as a
structured prompt assembly layer — DSPy optimizes *what to say*, PCM
optimizes *which pieces to include and in what order*.

## 6. Challenges & Open Questions

- **Evaluation cost**: Each TPE trial requires LLM inference on a
  benchmark. Budget management (cost caps, early stopping) matters.
- **Component interactions**: Ablation assumes independence. Shapley is
  exact but exponentially expensive. Functional ANOVA (Optuna's
  `get_param_importances()`) is a practical middle ground.
- **Determinism**: LLM outputs are stochastic. Need multiple evaluations
  per trial or `temperature=0`.
- **Versioning**: Components evolve. Need to track which version of each
  component was used in each trial.
- **Granularity**: Is a whole `.md` file the right unit? Or should it be
  sections within files? Or individual instructions?
- **Cold start**: The first few trials are random. With many components,
  the search space is large. Seeding with known-good compositions helps.

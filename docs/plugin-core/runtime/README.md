# SYNTRA PLUGIN CORE Runtime

**Version:** 1.1.0  
**Status:** Initial read-only planner  
**Dependencies:** Python 3.10+; Python standard library only

The runtime turns the v1.0.0 Plugin Core registries into a deterministic, inspectable plan. It classifies a task, optionally resolves a project, applies the matching routing rule, lists tools present in the registry, and reports approval gates and hard-stop warnings.

## Safety boundary

This release is a **planner, not an autonomous executor**. It does not connect to plugins, call external APIs, read credentials, edit repositories, create pull requests, merge code, deploy services, or spend money. A listed integration is not proof that it is connected or available. Human review and provider authorization remain required.

## Run

From the repository root:

```bash
python3 docs/plugin-core/runtime/cli.py --task "Debug a crash in SYNTRA OS" --project syntra-os
```

Print machine-readable output:

```bash
python3 docs/plugin-core/runtime/cli.py --task "Plan a UI redesign" --project syntra-social --json
```

Specify a task category when automatic classification is ambiguous:

```bash
python3 docs/plugin-core/runtime/cli.py --task "Implement a feature" --task-type code_change --project syntra-os --json
```

List supported categories:

- `code_change`
- `bug_investigation`
- `project_planning`
- `backend_feature`
- `deployment`
- `ui_design`
- `research`

## Test

Run the standard-library test suite:

```bash
python3 -m unittest discover -s docs/plugin-core/tests -v
```

Run repository structure and documentation checks:

```bash
python3 scripts/check_repo.py
```

## Design constraints

- Reads the three JSON registries under `../core/`.
- Uses no third-party Python packages.
- Rejects empty or oversized task descriptions and unknown projects/task types.
- Flags projects with an unverified repository.
- Preserves the registry's approval language and hard stops.
- Produces JSON suitable for a future supervised interface.
- Does not execute any plan step.

## Known limitations

Task classification is keyword-based and may choose a generic category. Use `--task-type` to make the category explicit. Tool selection is a mapping of routing-step names to registry IDs, not a live capability or connection check. No external integration adapter is implemented in this version.

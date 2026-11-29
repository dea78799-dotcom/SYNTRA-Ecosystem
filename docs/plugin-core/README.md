# SYNTRA PLUGIN CORE

**Specification:** 1.0.0  
**Runtime:** 1.1.0  
**Status:** Configuration foundation plus read-only planning runtime  
**Location:** SYNTRA-Ecosystem shared documentation

SYNTRA PLUGIN CORE defines shared rules for selecting, coordinating, and reviewing development tools across SYNTRA projects. The v1.0.0 registry and governance layer is now paired with a v1.1.0 Python runtime that converts a task description into a structured, reviewable plan.

The runtime is a **planner, not an autonomous executor**. It does not connect to plugins, edit repositories, merge code, deploy services, or spend money.

## Goals

- Keep a documented registry of tools and their intended responsibilities.
- Map active projects to suitable tools without forcing every project to use every tool.
- Standardize development, debugging, testing, and deployment workflows.
- Protect source code, credentials, personal data, and user-controlled systems.
- Prefer free tiers and local checks; require review before actions that may cost money.
- Keep tool availability and project status evidence-based.

## Structure

```text
docs/plugin-core/
├── README.md
├── core/
│   ├── plugin_registry.json
│   ├── project_registry.json
│   └── routing_rules.json
├── policies/
│   ├── security.md
│   ├── testing.md
│   └── cost_control.md
├── runtime/
│   ├── __init__.py
│   ├── core.py
│   ├── cli.py
│   └── README.md
├── tests/
│   └── test_runtime.py
└── workflows/
    ├── development.md
    ├── debugging.md
    └── deployment.md
```

## Run the runtime

From the repository root:

```bash
python3 docs/plugin-core/runtime/cli.py --task "Debug a crash in SYNTRA OS" --project syntra-os
```

Get machine-readable JSON:

```bash
python3 docs/plugin-core/runtime/cli.py --task "Plan a UI redesign" --project syntra-social --json
```

Use `--task-type` when automatic keyword classification is ambiguous. Supported categories: `code_change`, `bug_investigation`, `project_planning`, `backend_feature`, `deployment`, `ui_design`, and `research`.

See the [Runtime guide](runtime/README.md) for details.

## Test

```bash
python3 -m unittest discover -s docs/plugin-core/tests -v
python3 scripts/check_repo.py
```

The unit tests use Python's standard library; no third-party package installation is required.

## Important operating limits

1. Registry entries describe intended use; they do not prove a plugin is connected or currently available.
2. A workflow may recommend a tool, but it cannot grant permissions or bypass provider consent.
3. Runtime v1.1.0 generates plans only. No repository write, merge, release, deployment, purchase, payment, or money movement is performed.
4. Generated code and external content must be reviewed and tested before adoption.
5. Each product repository remains the source of truth for its code and release status.
6. Projects with an unverified repository are flagged and must not be used for repository operations.

## Versioning

Use semantic versioning for the Plugin Core specification, registries, and runtime. A change to routing or policy that affects project behavior must be documented in the changelog or relevant pull request. Do not label a workflow as automated until an implementation and its tests exist.

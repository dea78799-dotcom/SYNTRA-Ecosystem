# SYNTRA PLUGIN CORE

**Version:** 1.0.0  
**Status:** Initial configuration and governance foundation  
**Location:** SYNTRA-Ecosystem shared documentation

SYNTRA PLUGIN CORE defines shared rules for selecting, coordinating, and reviewing development tools across SYNTRA projects. It is a configuration and governance layer, not an autonomous plugin host or a service that automatically connects every installed integration.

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
└── workflows/
    ├── development.md
    ├── debugging.md
    └── deployment.md
```

## Important operating limits

1. Registry entries describe intended use; they do not prove a plugin is connected or currently available.
2. A workflow may recommend a tool, but it cannot grant permissions or bypass provider consent.
3. No automatic repository write, merge, release, deployment, purchase, payment, or money movement is authorized by this specification.
4. Generated code and external content must be reviewed and tested before adoption.
5. Each product repository remains the source of truth for its code and release status.

## Start here

- [Plugin registry](core/plugin_registry.json)
- [Project registry](core/project_registry.json)
- [Routing rules](core/routing_rules.json)
- [Security policy](policies/security.md)
- [Testing policy](policies/testing.md)
- [Cost control](policies/cost_control.md)
- [Development workflow](workflows/development.md)
- [Debugging workflow](workflows/debugging.md)
- [Deployment workflow](workflows/deployment.md)

## Versioning

Use semantic versioning for the Plugin Core specification and configuration. A change to routing or policy that affects project behavior must be documented in the changelog or the relevant pull request. Do not label a workflow as automated until an implementation and its tests exist.

## Runtime implementation

The current runtime package (SQLite task storage from v1.3.0, injected plugin adapters from v1.4.0, and the execution controller from v1.5.0) is documented at [Runtime v1.5.0](runtime/v1.3.0/README.md). It records task and execution state, routes only approved tasks to allowlisted actions, and keeps provider calls opt-in. Run tests from `docs/plugin-core/runtime/v1.3.0/` with `PYTHONPATH=.` and `python -m unittest discover -s tests -v`.

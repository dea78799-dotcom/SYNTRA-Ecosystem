# SYNTRA PLUGIN CORE Runtime v1.4.0

Python 3.10+; standard library only. This release adds a safe adapter interface on top of the SQLite task store from v1.3.0.

## Adapter usage

```python
from syntra_plugin_core import AdapterRegistry, GitHubAdapter

class MyReadOnlyGitHubClient:
    def get_repository(self, owner, name):
        # Implement provider access outside this package.
        return {"owner": owner, "name": name}

registry = AdapterRegistry()
registry.register(GitHubAdapter(MyReadOnlyGitHubClient()))
result = registry.get("github").execute(
    "get_repository", {"owner": "example", "name": "repo"},
    allow_external_data=True,
)
```

Coder exposes only `draft_code`; Context7 exposes only `search_docs`. GitHub exposes only `get_repository` and `get_file`. These actions call only a client explicitly injected by the application. This package has no HTTP client, token handling, environment-secret lookup, shell execution, repository write, merge, release, or deployment implementation.

`allow_external_data=True` is an explicit caller consent gate before sending payloads to a provider. It is not identity verification. Never include passwords, API keys, tokens, private data, or confidential source in payloads. The caller is responsible for validating client implementations and provider permissions.

## Task storage

The v1.3 SQLite `TaskStore` remains available. It persists tasks and audit events; its approval flag is not an authentication system.

## Tests

From this directory run:

```bash
python -m unittest discover -s tests -v
```

Tests use fake in-memory clients and do not contact external services.

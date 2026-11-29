"""Safe, injected-client adapters. No built-in network access or credentials."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

class AdapterError(RuntimeError):
    pass

class ApprovalRequired(AdapterError):
    pass

class UnsupportedAction(AdapterError):
    pass

@dataclass(frozen=True)
class AdapterResult:
    plugin_id: str
    action: str
    data: Any
    mode: str = "read_only"

class PluginAdapter:
    """Base adapter. Subclasses must explicitly expose allowed actions."""
    plugin_id = "base"
    actions: frozenset[str] = frozenset()

    def __init__(self, client: Any):
        if client is None:
            raise ValueError("an explicitly supplied client is required")
        self._client = client

    def execute(self, action: str, payload: dict[str, Any], *,
                allow_external_data: bool = False) -> AdapterResult:
        if action not in self.actions:
            raise UnsupportedAction(f"{self.plugin_id}: action is not allowlisted")
        if not allow_external_data:
            raise ApprovalRequired("explicit consent is required before sending data to an external provider")
        method = getattr(self._client, action, None)
        if not callable(method):
            raise AdapterError(f"injected client does not implement {action}")
        # Only JSON-like payloads are accepted; callers must avoid secrets and private data.
        if not isinstance(payload, dict):
            raise TypeError("payload must be a dictionary")
        mode = "read_only" if self.plugin_id == "github" else "provider_request"\n        return AdapterResult(self.plugin_id, action, method(**payload), mode=mode)

class GitHubAdapter(PluginAdapter):
    plugin_id = "github"
    actions = frozenset({"get_repository", "get_file"})

class CoderAdapter(PluginAdapter):
    plugin_id = "coder"
    actions = frozenset({"draft_code"})

class Context7Adapter(PluginAdapter):
    plugin_id = "context7"
    actions = frozenset({"search_docs"})

class AdapterRegistry:
    def __init__(self):
        self._adapters: dict[str, PluginAdapter] = {}

    def register(self, adapter: PluginAdapter) -> None:
        if not isinstance(adapter, PluginAdapter):
            raise TypeError("adapter must inherit PluginAdapter")
        if adapter.plugin_id in self._adapters:
            raise ValueError(f"adapter already registered: {adapter.plugin_id}")
        self._adapters[adapter.plugin_id] = adapter

    def get(self, plugin_id: str) -> PluginAdapter:
        try:
            return self._adapters[plugin_id]
        except KeyError:
            raise KeyError(f"unknown plugin adapter: {plugin_id}") from None

    def list_plugins(self) -> tuple[str, ...]:
        return tuple(sorted(self._adapters))

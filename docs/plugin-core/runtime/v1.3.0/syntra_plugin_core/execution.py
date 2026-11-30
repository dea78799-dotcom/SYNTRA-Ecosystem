"""Approval-gated, single-step task execution controller."""
from __future__ import annotations
from typing import Any
from .adapters import AdapterRegistry
from .storage import TaskStore

class ExecutionError(RuntimeError):
    pass

class ExecutionNotApproved(ExecutionError):
    pass

class InvalidExecutionPlan(ExecutionError):
    pass

class ExecutionController:
    """Routes one approved task to an allowlisted adapter and records the attempt.

    Plans use: {"plugin_id": "...", "action": "...", "payload": {...}}.
    Payloads are never copied into the execution ledger. Provider results are
    persisted only when persist_result=True is explicitly supplied.
    """
    def __init__(self, store: TaskStore, adapters: AdapterRegistry):
        self.store = store
        self.adapters = adapters

    def execute(self, task_id: str, *, allow_external_data: bool = False,
                persist_result: bool = False) -> dict[str, Any]:
        task = self.store.get_task(task_id)
        if task is None:
            raise KeyError(task_id)
        if task.status != "APPROVED":
            raise ExecutionNotApproved("task must be explicitly approved before execution")
        plan = task.plan
        plugin_id, action, payload = plan.get("plugin_id"), plan.get("action"), plan.get("payload", {})
        if not isinstance(plugin_id, str) or not plugin_id or not isinstance(action, str) or not action:
            raise InvalidExecutionPlan("plan requires non-empty plugin_id and action")
        if not isinstance(payload, dict):
            raise InvalidExecutionPlan("plan payload must be a dictionary")
        try:
            adapter = self.adapters.get(plugin_id)
        except KeyError as exc:
            raise InvalidExecutionPlan("plan references an unregistered adapter") from exc

        record = self.store.create_execution(task_id, plugin_id, action)
        try:
            result = adapter.execute(action, payload, allow_external_data=allow_external_data)
            saved_result = result.data if persist_result else None
            self.store.finish_execution(record.id, "SUCCEEDED", result=saved_result)
            self.store.transition(task_id, "COMPLETED", actor="plugin-core",
                                  note=f"executed {plugin_id}.{action}")
            return {"execution_id": record.id, "status": "SUCCEEDED",
                    "plugin_id": plugin_id, "action": action, "result": result.data}
        except Exception as exc:
            try:
                self.store.finish_execution(record.id, "FAILED",
                                            error_code=type(exc).__name__)
            except ValueError:
                pass
            raise

    def cancel(self, task_id: str) -> str:
        task = self.store.get_task(task_id)
        if task is None:
            raise KeyError(task_id)
        if task.status != "APPROVED":
            raise ExecutionNotApproved("only an approved, not-yet-started task can be cancelled")
        plugin_id = task.plan.get("plugin_id", "unknown")
        action = task.plan.get("action", "unknown")
        record = self.store.create_execution(task_id, str(plugin_id), str(action), status="RUNNING")
        self.store.finish_execution(record.id, "CANCELLED", error_code="CANCELLED_BEFORE_START")
        return record.id

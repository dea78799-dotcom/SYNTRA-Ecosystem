# SYNTRA PLUGIN CORE Runtime v1.3.0

SQLite-backed task persistence for Python 3.10+. Standard library only. This module stores task plans and state; it does not invoke plugins, run shell commands, write repositories, or deploy services.

## Quick start

```python
from syntra_plugin_core import TaskStore
store = TaskStore("data/tasks.sqlite3")
task = store.create_task("Review SYNTRA Expense", project_id="syntra-expense", plan={"mode":"dry-run"})
store.transition(task.id, "PLANNED", actor="runtime")
store.transition(task.id, "APPROVED", actor="owner", approval_confirmed=True)
```

State flow: `PENDING -> PLANNED -> APPROVED -> COMPLETED`; any non-terminal state may become `FAILED`. Skipped transitions are rejected. The approval flag is an explicit caller confirmation, not identity verification.

Run tests: `python -m unittest discover -s tests -v`

SQLite uses WAL, foreign keys, a busy timeout, and `BEGIN IMMEDIATE`. Audit records are append-only through the public API. This is not a multi-user authentication system or security certification.
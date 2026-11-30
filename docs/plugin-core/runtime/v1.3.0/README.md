# SYNTRA PLUGIN CORE Runtime v1.5.0

Python 3.10+; standard library only. This version adds an approval-gated execution controller and a persistent execution-attempt ledger.

## Task plan

A task plan has this shape:

```python
{
    "plugin_id": "coder",
    "action": "draft_code",
    "payload": {"prompt": "Draft a small unit test"}
}
```

Create a task, move it through PENDING → PLANNED → APPROVED using explicit approval confirmation, register an injected adapter, then call `ExecutionController.execute(task_id, allow_external_data=True)`.

## Safety boundaries

- The controller executes only tasks already in APPROVED state.
- Adapter action allowlists remain enforced by each adapter.
- External-provider consent is false by default and must be explicitly supplied at execution time.
- SQLite uses a partial unique index and transactional start operation to prevent two concurrent RUNNING attempts for the same task.
- Input payloads are not copied into the execution ledger.
- Provider results are returned to the caller but are persisted only with `persist_result=True`.
- Failures store an error class code, not exception text or payload content.
- `cancel()` records cancellation before the provider is called. It does not interrupt an already-running provider call.
- No built-in network, credentials, shell, repository writes, merge, release, or deployment support exists.
- The controller runs one synchronous step. Hard timeouts and automatic retries are intentionally not implemented because a timed-out synchronous provider call cannot be safely assumed to have stopped.

## Execution history

SQLite stores plugin ID, action, status, timestamps, optional result, and a safe error code. A process crash can leave an attempt marked RUNNING; inspect that record before deciding whether a manual retry is safe. The controller never retries automatically.

## Tests

From this directory run:

```bash
python -m unittest discover -s tests -v
```

Tests use fake in-memory clients and do not contact external services.

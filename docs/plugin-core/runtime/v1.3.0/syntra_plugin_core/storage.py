"""SQLite-backed task and execution history; no network or shell execution."""
from __future__ import annotations
import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STATUSES = {"PENDING", "PLANNED", "APPROVED", "COMPLETED", "FAILED"}
TRANSITIONS = {
    "PENDING": {"PLANNED", "FAILED"},
    "PLANNED": {"APPROVED", "FAILED"},
    "APPROVED": {"COMPLETED", "FAILED"},
}
EXECUTION_STATUSES = {"RUNNING", "SUCCEEDED", "FAILED", "CANCELLED"}

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)

@dataclass(frozen=True)
class Task:
    id: str
    title: str
    project_id: str | None
    status: str
    plan: dict[str, Any]
    metadata: dict[str, Any]
    created_at: str
    updated_at: str

@dataclass(frozen=True)
class AuditEvent:
    id: int
    task_id: str
    from_status: str | None
    to_status: str
    actor: str
    note: str
    created_at: str

@dataclass(frozen=True)
class ExecutionRecord:
    id: str
    task_id: str
    plugin_id: str
    action: str
    status: str
    result: Any
    error_code: str | None
    created_at: str
    updated_at: str

class TaskStore:
    """Persistent task store with an auditable execution-attempt ledger."""
    def __init__(self, database: str | Path = "syntra_plugin_core.sqlite3"):
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.database, timeout=10, isolation_level=None)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        con.execute("PRAGMA busy_timeout = 10000")
        return con

    def _initialize(self) -> None:
        with self._connect() as con:
            con.execute("PRAGMA journal_mode = WAL")
            con.executescript("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL CHECK(length(trim(title)) > 0),
                    project_id TEXT,
                    status TEXT NOT NULL CHECK(status IN
                      ('PENDING','PLANNED','APPROVED','COMPLETED','FAILED')),
                    plan_json TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE RESTRICT,
                    from_status TEXT,
                    to_status TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    note TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS execution_records (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE RESTRICT,
                    plugin_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN
                      ('RUNNING','SUCCEEDED','FAILED','CANCELLED')),
                    result_json TEXT,
                    error_code TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
                CREATE INDEX IF NOT EXISTS idx_audit_task ON audit_events(task_id,id);
                CREATE INDEX IF NOT EXISTS idx_execution_task ON execution_records(task_id,created_at);
                CREATE UNIQUE INDEX IF NOT EXISTS idx_one_running_execution_per_task
                    ON execution_records(task_id) WHERE status='RUNNING';
            """)

    @staticmethod
    def _task(row: sqlite3.Row) -> Task:
        return Task(row["id"], row["title"], row["project_id"], row["status"],
                    json.loads(row["plan_json"]), json.loads(row["metadata_json"]),
                    row["created_at"], row["updated_at"])

    @staticmethod
    def _execution(row: sqlite3.Row) -> ExecutionRecord:
        result = json.loads(row["result_json"]) if row["result_json"] is not None else None
        return ExecutionRecord(row["id"], row["task_id"], row["plugin_id"], row["action"],
                               row["status"], result, row["error_code"],
                               row["created_at"], row["updated_at"])

    def create_task(self, title: str, project_id: str | None = None,
                    plan: dict[str, Any] | None = None,
                    metadata: dict[str, Any] | None = None) -> Task:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title must be a non-empty string")
        if plan is not None and not isinstance(plan, dict):
            raise TypeError("plan must be a dictionary")
        if metadata is not None and not isinstance(metadata, dict):
            raise TypeError("metadata must be a dictionary")
        task_id, now = str(uuid.uuid4()), _now()
        with self._connect() as con:
            con.execute("BEGIN IMMEDIATE")
            con.execute("""INSERT INTO tasks
                (id,title,project_id,status,plan_json,metadata_json,created_at,updated_at)
                VALUES (?,?,?,?,?,?,?,?)""",
                (task_id,title.strip(),project_id,"PENDING",_json(plan or {}),
                 _json(metadata or {}),now,now))
            con.execute("""INSERT INTO audit_events
                (task_id,from_status,to_status,actor,note,created_at)
                VALUES (?,NULL,'PENDING','system','task created',?)""",(task_id,now))
            row=con.execute("SELECT * FROM tasks WHERE id=?",(task_id,)).fetchone()
            con.commit()
            return self._task(row)

    def get_task(self, task_id: str) -> Task | None:
        with self._connect() as con:
            row=con.execute("SELECT * FROM tasks WHERE id=?",(task_id,)).fetchone()
            return self._task(row) if row else None

    def list_tasks(self, status: str | None = None) -> list[Task]:
        if status is not None and status not in STATUSES:
            raise ValueError(f"unsupported status: {status}")
        with self._connect() as con:
            sql="SELECT * FROM tasks"
            args=()
            if status:
                sql += " WHERE status=?"
                args=(status,)
            rows=con.execute(sql+" ORDER BY created_at,id",args).fetchall()
            return [self._task(row) for row in rows]

    def transition(self, task_id: str, new_status: str, *, actor: str,
                   note: str = "", approval_confirmed: bool = False) -> Task:
        if new_status not in STATUSES:
            raise ValueError(f"unsupported status: {new_status}")
        if not isinstance(actor,str) or not actor.strip():
            raise ValueError("actor must be a non-empty string")
        with self._connect() as con:
            con.execute("BEGIN IMMEDIATE")
            row=con.execute("SELECT * FROM tasks WHERE id=?",(task_id,)).fetchone()
            if row is None:
                con.rollback()
                raise KeyError(task_id)
            old=row["status"]
            if new_status not in TRANSITIONS.get(old,set()):
                con.rollback()
                raise ValueError(f"invalid transition: {old} -> {new_status}")
            if new_status=="APPROVED" and not approval_confirmed:
                con.rollback()
                raise PermissionError("explicit approval confirmation is required")
            now=_now()
            con.execute("UPDATE tasks SET status=?,updated_at=? WHERE id=?",
                        (new_status,now,task_id))
            con.execute("""INSERT INTO audit_events
                (task_id,from_status,to_status,actor,note,created_at)
                VALUES (?,?,?,?,?,?)""",
                (task_id,old,new_status,actor.strip(),str(note),now))
            updated=con.execute("SELECT * FROM tasks WHERE id=?",(task_id,)).fetchone()
            con.commit()
            return self._task(updated)

    def audit_log(self, task_id: str) -> list[AuditEvent]:
        with self._connect() as con:
            rows=con.execute("SELECT * FROM audit_events WHERE task_id=? ORDER BY id",
                             (task_id,)).fetchall()
            return [AuditEvent(r["id"],r["task_id"],r["from_status"],r["to_status"],
                               r["actor"],r["note"],r["created_at"]) for r in rows]

    def start_execution(self, task_id: str, plugin_id: str, action: str) -> ExecutionRecord:
        if not plugin_id or not action:
            raise ValueError("plugin_id and action are required")
        record_id, now = str(uuid.uuid4()), _now()
        with self._connect() as con:
            con.execute("BEGIN IMMEDIATE")
            task=con.execute("SELECT status FROM tasks WHERE id=?",(task_id,)).fetchone()
            if task is None:
                con.rollback()
                raise KeyError(task_id)
            if task["status"] != "APPROVED":
                con.rollback()
                raise ValueError("task must be APPROVED before execution")
            try:
                con.execute("""INSERT INTO execution_records
                    (id,task_id,plugin_id,action,status,result_json,error_code,created_at,updated_at)
                    VALUES (?,?,?,?, 'RUNNING',NULL,NULL,?,?)""",
                    (record_id,task_id,plugin_id,action,now,now))
            except sqlite3.IntegrityError as exc:
                con.rollback()
                raise ValueError("an execution is already running for this task") from exc
            row=con.execute("SELECT * FROM execution_records WHERE id=?",(record_id,)).fetchone()
            con.commit()
            return self._execution(row)

    def cancel_execution(self, task_id: str, plugin_id: str, action: str) -> ExecutionRecord:
        if not plugin_id or not action:
            raise ValueError("plugin_id and action are required")
        record_id, now = str(uuid.uuid4()), _now()
        with self._connect() as con:
            con.execute("BEGIN IMMEDIATE")
            task=con.execute("SELECT status FROM tasks WHERE id=?",(task_id,)).fetchone()
            if task is None:
                con.rollback()
                raise KeyError(task_id)
            if task["status"] != "APPROVED":
                con.rollback()
                raise ValueError("only an approved, not-yet-started task can be cancelled")
            running=con.execute("""SELECT 1 FROM execution_records
                WHERE task_id=? AND status='RUNNING' LIMIT 1""",(task_id,)).fetchone()
            if running:
                con.rollback()
                raise ValueError("a running provider call cannot be interrupted")
            con.execute("""INSERT INTO execution_records
                (id,task_id,plugin_id,action,status,result_json,error_code,created_at,updated_at)
                VALUES (?,?,?,?,'CANCELLED',NULL,'CANCELLED_BEFORE_START',?,?)""",
                (record_id,task_id,plugin_id,action,now,now))
            row=con.execute("SELECT * FROM execution_records WHERE id=?",(record_id,)).fetchone()
            con.commit()
            return self._execution(row)

    def finish_execution(self, record_id: str, status: str, *,
                         result: Any = None, error_code: str | None = None) -> ExecutionRecord:
        if status not in {"SUCCEEDED", "FAILED"}:
            raise ValueError("final execution status must be SUCCEEDED or FAILED")
        result_json = _json(result) if result is not None else None
        with self._connect() as con:
            con.execute("BEGIN IMMEDIATE")
            row=con.execute("SELECT * FROM execution_records WHERE id=?",(record_id,)).fetchone()
            if row is None:
                con.rollback()
                raise KeyError(record_id)
            if row["status"] != "RUNNING":
                con.rollback()
                raise ValueError("only RUNNING executions can be finalized")
            now=_now()
            con.execute("""UPDATE execution_records SET status=?,result_json=?,error_code=?,updated_at=?
                WHERE id=?""",(status,result_json,error_code,now,record_id))
            if status == "SUCCEEDED":
                task=con.execute("SELECT status FROM tasks WHERE id=?",(row["task_id"],)).fetchone()
                if task is None or task["status"] != "APPROVED":
                    con.rollback()
                    raise ValueError("task state changed before execution could be completed")
                con.execute("UPDATE tasks SET status='COMPLETED',updated_at=? WHERE id=?",
                            (now,row["task_id"]))
                con.execute("""INSERT INTO audit_events
                    (task_id,from_status,to_status,actor,note,created_at)
                    VALUES (?,'APPROVED','COMPLETED','plugin-core',?,?)""",
                    (row["task_id"],f"executed {row['plugin_id']}.{row['action']}",now))
            updated=con.execute("SELECT * FROM execution_records WHERE id=?",(record_id,)).fetchone()
            con.commit()
            return self._execution(updated)

    def list_executions(self, task_id: str) -> list[ExecutionRecord]:
        with self._connect() as con:
            rows=con.execute("""SELECT * FROM execution_records
                WHERE task_id=? ORDER BY created_at,id""",(task_id,)).fetchall()
            return [self._execution(row) for row in rows]

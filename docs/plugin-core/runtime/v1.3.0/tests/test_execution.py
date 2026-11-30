import tempfile
import unittest
from pathlib import Path
from syntra_plugin_core import (
    AdapterRegistry, ApprovalRequired, CoderAdapter, ExecutionController,
    ExecutionNotApproved, GitHubAdapter, InvalidExecutionPlan, TaskStore,
)

class FakeClient:
    def draft_code(self, **kwargs):
        return {"draft": kwargs["prompt"]}
    def get_repository(self, **kwargs):
        return {"name": kwargs["name"]}

class ExecutionControllerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = TaskStore(Path(self.tmp.name) / "core.sqlite3")
        self.client = FakeClient()
        self.registry = AdapterRegistry()
        self.registry.register(CoderAdapter(self.client))
        self.registry.register(GitHubAdapter(self.client))
        self.controller = ExecutionController(self.store, self.registry)

    def tearDown(self):
        self.tmp.cleanup()

    def make_approved(self, plan):
        task = self.store.create_task("controller test", plan=plan)
        self.store.transition(task.id, "PLANNED", actor="test")
        self.store.transition(task.id, "APPROVED", actor="owner", approval_confirmed=True)
        return task

    def test_unapproved_task_never_calls_adapter(self):
        task = self.store.create_task("not approved", plan={
            "plugin_id": "coder", "action": "draft_code", "payload": {"prompt": "x"}})
        with self.assertRaises(ExecutionNotApproved):
            self.controller.execute(task.id, allow_external_data=True)
        self.assertEqual(self.store.list_executions(task.id), [])

    def test_approved_task_executes_and_completes(self):
        task = self.make_approved({"plugin_id": "coder", "action": "draft_code",
                                  "payload": {"prompt": "hello"}})
        result = self.controller.execute(task.id, allow_external_data=True)
        self.assertEqual(result["status"], "SUCCEEDED")
        self.assertEqual(self.store.get_task(task.id).status, "COMPLETED")
        self.assertEqual(self.store.list_executions(task.id)[0].status, "SUCCEEDED")

    def test_completed_task_cannot_execute_twice(self):
        task = self.make_approved({"plugin_id": "coder", "action": "draft_code",
                                  "payload": {"prompt": "once"}})
        self.controller.execute(task.id, allow_external_data=True)
        with self.assertRaises(ExecutionNotApproved):
            self.controller.execute(task.id, allow_external_data=True)
        self.assertEqual(len(self.store.list_executions(task.id)), 1)

    def test_only_one_running_execution_per_task(self):
        task = self.make_approved({"plugin_id": "coder", "action": "draft_code",
                                  "payload": {"prompt": "once"}})
        first = self.store.start_execution(task.id, "coder", "draft_code")
        with self.assertRaises(ExecutionNotApproved):
            self.controller.execute(task.id, allow_external_data=True)
        self.assertEqual(len(self.store.list_executions(task.id)), 1)
        self.store.finish_execution(first.id, "FAILED", error_code="TEST")

    def test_result_not_persisted_by_default(self):
        task = self.make_approved({"plugin_id": "coder", "action": "draft_code",
                                  "payload": {"prompt": "private input"}})
        self.controller.execute(task.id, allow_external_data=True)
        self.assertIsNone(self.store.list_executions(task.id)[0].result)

    def test_result_persisted_only_with_opt_in(self):
        task = self.make_approved({"plugin_id": "coder", "action": "draft_code",
                                  "payload": {"prompt": "hello"}})
        self.controller.execute(task.id, allow_external_data=True, persist_result=True)
        self.assertEqual(self.store.list_executions(task.id)[0].result, {"draft": "hello"})

    def test_external_consent_failure_is_recorded(self):
        task = self.make_approved({"plugin_id": "github", "action": "get_repository",
                                  "payload": {"name": "repo"}})
        with self.assertRaises(ApprovalRequired):
            self.controller.execute(task.id)
        record = self.store.list_executions(task.id)[0]
        self.assertEqual(record.status, "FAILED")
        self.assertEqual(record.error_code, "ApprovalRequired")
        self.assertEqual(self.store.get_task(task.id).status, "APPROVED")

    def test_unknown_adapter_rejected_before_execution(self):
        task = self.make_approved({"plugin_id": "missing", "action": "go", "payload": {}})
        with self.assertRaises(InvalidExecutionPlan):
            self.controller.execute(task.id, allow_external_data=True)
        self.assertEqual(self.store.list_executions(task.id), [])

    def test_invalid_payload_rejected_before_execution(self):
        task = self.make_approved({"plugin_id": "coder", "action": "draft_code", "payload": []})
        with self.assertRaises(InvalidExecutionPlan):
            self.controller.execute(task.id, allow_external_data=True)
        self.assertEqual(self.store.list_executions(task.id), [])

    def test_cancel_does_not_call_provider(self):
        task = self.make_approved({"plugin_id": "coder", "action": "draft_code",
                                  "payload": {"prompt": "must not run"}})
        record_id = self.controller.cancel(task.id)
        record = self.store.list_executions(task.id)[0]
        self.assertEqual(record.id, record_id)
        self.assertEqual(record.status, "CANCELLED")
        self.assertEqual(self.store.get_task(task.id).status, "APPROVED")

if __name__ == "__main__":
    unittest.main()

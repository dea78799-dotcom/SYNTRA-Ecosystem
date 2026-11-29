import tempfile
import unittest
from pathlib import Path
from syntra_plugin_core import TaskStore

class TaskStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Path(self.tmp.name)/"tasks.sqlite3"
        self.store=TaskStore(self.db)
    def tearDown(self):
        self.tmp.cleanup()
    def test_create_and_initial_audit(self):
        t=self.store.create_task("Build router","syntra-core",{"mode":"dry-run"})
        self.assertEqual(t.status,"PENDING")
        self.assertEqual(self.store.audit_log(t.id)[0].to_status,"PENDING")
    def test_restore_after_reopen(self):
        t=self.store.create_task("Persist me")
        restored=TaskStore(self.db).get_task(t.id)
        self.assertEqual(restored.title,"Persist me")
    def test_approval_gate(self):
        t=self.store.create_task("Approval")
        self.store.transition(t.id,"PLANNED",actor="runtime")
        with self.assertRaises(PermissionError):
            self.store.transition(t.id,"APPROVED",actor="owner")
    def test_full_approved_flow(self):
        t=self.store.create_task("Complete")
        self.store.transition(t.id,"PLANNED",actor="runtime")
        self.store.transition(t.id,"APPROVED",actor="owner",approval_confirmed=True)
        done=self.store.transition(t.id,"COMPLETED",actor="runtime")
        self.assertEqual(done.status,"COMPLETED")
        self.assertEqual(len(self.store.audit_log(t.id)),4)
    def test_skip_transition_rejected(self):
        t=self.store.create_task("No skipping")
        with self.assertRaises(ValueError):
            self.store.transition(t.id,"COMPLETED",actor="runtime")
    def test_missing_task_rejected(self):
        with self.assertRaises(KeyError):
            self.store.transition("missing","FAILED",actor="runtime")
    def test_empty_title_rejected(self):
        with self.assertRaises(ValueError):
            self.store.create_task("  ")
    def test_status_filter(self):
        self.store.create_task("One")
        self.assertEqual(len(self.store.list_tasks("PENDING")),1)
        with self.assertRaises(ValueError):
            self.store.list_tasks("UNKNOWN")

if __name__=="__main__":
    unittest.main()

"""Unit tests for SYNTRA PLUGIN CORE Runtime (standard library only)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

RUNTIME_DIR = Path(__file__).resolve().parents[1] / "runtime"
sys.path.insert(0, str(RUNTIME_DIR))

from core import PluginCore, RegistryError, TASK_TYPES  # noqa: E402


class PluginCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.core = PluginCore()

    def test_all_task_types_have_a_routing_rule(self) -> None:
        rules = {item["task"] for item in self.core.routing["rules"]}
        self.assertEqual(rules, set(TASK_TYPES))

    def test_empty_task_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.core.build_plan("   ")

    def test_oversized_task_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.core.build_plan("x" * 2001)

    def test_unknown_task_type_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.core.build_plan("hello", task_type="unknown")

    def test_unknown_project_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.core.build_plan("write code", project_ref="not-a-project")

    def test_task_classifier_detects_deployment(self) -> None:
        self.assertEqual(self.core.classify_task("deploy the app"), "deployment")

    def test_task_classifier_detects_bug(self) -> None:
        self.assertEqual(self.core.classify_task("debug this crash"), "bug_investigation")

    def test_task_classifier_detects_backend(self) -> None:
        self.assertEqual(self.core.classify_task("add Supabase authentication"), "backend_feature")

    def test_task_classifier_defaults_to_code_change(self) -> None:
        self.assertEqual(self.core.classify_task("make a small feature"), "code_change")

    def test_short_ui_keyword_does_not_match_inside_building(self) -> None:
        self.assertEqual(self.core.classify_task("building a small tool"), "code_change")

    def test_project_lookup_accepts_id(self) -> None:
        project = self.core.find_project("syntra-os")
        self.assertEqual(project["name"], "SYNTRA OS")

    def test_project_lookup_accepts_exact_name(self) -> None:
        project = self.core.find_project("SYNTRA OS")
        self.assertEqual(project["id"], "syntra-os")

    def test_unverified_repository_is_flagged(self) -> None:
        plan = self.core.build_plan("plan a feature", "syntra-nexus", "project_planning")
        self.assertTrue(any("PROJECT_REPOSITORY_UNVERIFIED" in item for item in plan["warnings"]))
        self.assertIsNone(plan["project"]["repository"])
        self.assertNotIn("github", [item["id"] for item in plan["plan"]["tools"]])

    def test_code_change_requires_approval_and_is_plan_only(self) -> None:
        plan = self.core.build_plan("implement a feature", "syntra-os", "code_change")
        self.assertTrue(plan["plan"]["approval_required"])
        self.assertFalse(plan["execution_performed"])
        self.assertEqual(plan["mode"], "plan_only")

    def test_project_planning_requires_scope_confirmation(self) -> None:
        plan = self.core.build_plan("prepare a roadmap", task_type="project_planning")
        self.assertTrue(plan["plan"]["approval_required"])

    def test_deployment_is_never_executed(self) -> None:
        plan = self.core.build_plan("deploy release", task_type="deployment")
        self.assertTrue(plan["plan"]["approval_required"])
        self.assertTrue(any("COST_AND_RELEASE_REVIEW_REQUIRED" in item for item in plan["warnings"]))
        self.assertFalse(plan["execution_performed"])

    def test_excluded_files_project_is_not_active(self) -> None:
        with self.assertRaises(ValueError):
            self.core.build_plan("write code", project_ref="syntra-files")

    def test_plan_has_hard_stops(self) -> None:
        plan = self.core.build_plan("research Python")
        self.assertGreater(len(plan["hard_stops"]), 0)

    def test_tools_are_unique(self) -> None:
        plan = self.core.build_plan("implement a feature", task_type="code_change")
        ids = [item["id"] for item in plan["plan"]["tools"]]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main(verbosity=2)

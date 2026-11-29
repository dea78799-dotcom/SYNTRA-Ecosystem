"""Read-only planner for SYNTRA PLUGIN CORE.

The runtime reads the checked-in registries and produces an execution plan.
It never invokes plugins, changes repositories, deploys services, or spends money.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


TASK_TYPES = (
    "code_change",
    "bug_investigation",
    "project_planning",
    "backend_feature",
    "deployment",
    "ui_design",
    "research",
)

TASK_KEYWORDS = {
    "bug_investigation": ("bug", "error", "lỗi", "crash", "debug", "fix lỗi", "sửa lỗi"),
    "project_planning": ("plan", "planning", "roadmap", "kế hoạch", "ưu tiên", "task"),
    "backend_feature": ("backend", "database", "supabase", "đăng nhập", "authentication", "api"),
    "deployment": ("deploy", "deployment", "release", "publish", "triển khai", "phát hành", "đưa lên"),
    "ui_design": ("ui", "ux", "giao diện", "figma", "thiết kế", "prototype design"),
    "research": ("research", "tìm hiểu", "nghiên cứu", "tài liệu", "documentation"),
    "code_change": ("code", "coding", "implement", "implementation", "build", "lập trình", "viết code", "tạo chức năng"),
}

SEQUENCE_TO_TOOLS = {
    "context7": ("context7",),
    "coder": ("coder",),
    "manual": (),
    "github": ("github",),
    "linear": ("linear",),
    "notion": ("notion",),
    "supabase": ("supabase",),
    "figma": ("figma",),
    "canva": ("canva",),
    "firecrawl": ("firecrawl",),
    "tinyfish": ("tinyfish",),
}


class RegistryError(ValueError):
    """Raised when registry files are missing or invalid."""


def _load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            value = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise RegistryError(f"Cannot load registry {path.name}: {exc}") from exc
    if not isinstance(value, dict):
        raise RegistryError(f"Registry {path.name} must contain a JSON object.")
    return value


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")


def _matches_keyword(text: str, keyword: str) -> bool:
    # Short English tokens such as "ui" must not match inside unrelated words
    # (for example, "building").
    if keyword.isascii() and keyword.isalnum():
        return re.search(rf"\\b{re.escape(keyword)}\\b", text) is not None
    return keyword in text


class PluginCore:
    """Builds deterministic plans from the Plugin Core registries."""

    def __init__(self, registry_dir: str | Path | None = None) -> None:
        if registry_dir is None:
            registry_dir = Path(__file__).resolve().parents[1] / "core"
        self.registry_dir = Path(registry_dir)
        self.plugins = _load_json(self.registry_dir / "plugin_registry.json")
        self.projects = _load_json(self.registry_dir / "project_registry.json")
        self.routing = _load_json(self.registry_dir / "routing_rules.json")
        self._validate_registries()

    def _validate_registries(self) -> None:
        if not isinstance(self.plugins.get("tools"), list):
            raise RegistryError("plugin_registry.json must define a tools array.")
        if not isinstance(self.projects.get("projects"), list):
            raise RegistryError("project_registry.json must define a projects array.")
        if not isinstance(self.routing.get("rules"), list):
            raise RegistryError("routing_rules.json must define a rules array.")
        plugin_ids = {
            item.get("id") for item in self.plugins["tools"] if isinstance(item, dict)
        }
        if not plugin_ids:
            raise RegistryError("No valid tools were found in plugin_registry.json.")
        for rule in self.routing["rules"]:
            if not isinstance(rule, dict) or not isinstance(rule.get("sequence"), list):
                raise RegistryError("Every routing rule must have a sequence array.")
            if rule.get("task") not in TASK_TYPES:
                raise RegistryError(f"Unsupported routing task: {rule.get('task')}")

    def classify_task(self, description: str) -> str:
        text = description.casefold()
        # More specific task categories take precedence over generic code work.
        priority = (
            "deployment",
            "bug_investigation",
            "backend_feature",
            "ui_design",
            "project_planning",
            "research",
            "code_change",
        )
        for task_type in priority:
            if any(_matches_keyword(text, keyword) for keyword in TASK_KEYWORDS[task_type]):
                return task_type
        return "code_change"

    def find_project(self, project_ref: str | None) -> dict[str, Any] | None:
        if not project_ref:
            return None
        wanted = _normalize(project_ref)
        for project in self.projects["projects"]:
            if not isinstance(project, dict):
                continue
            candidates = (project.get("id", ""), project.get("name", ""))
            if any(_normalize(str(candidate)) == wanted for candidate in candidates):
                return project
        raise ValueError(f"Unknown project: {project_ref}")

    def build_plan(
        self,
        description: str,
        project_ref: str | None = None,
        task_type: str | None = None,
    ) -> dict[str, Any]:
        if not isinstance(description, str) or not description.strip():
            raise ValueError("Task description must not be empty.")
        if len(description) > 2000:
            raise ValueError("Task description must be 2,000 characters or fewer.")
        if task_type is not None and task_type not in TASK_TYPES:
            raise ValueError(f"Unsupported task type: {task_type}")

        selected_type = task_type or self.classify_task(description)
        project = self.find_project(project_ref)
        rule = next(
            item for item in self.routing["rules"] if item.get("task") == selected_type
        )

        available_tools = {
            item.get("id"): item
            for item in self.plugins["tools"]
            if isinstance(item, dict) and item.get("id")
        }
        sequence = rule["sequence"]
        tool_ids: list[str] = []
        for step in sequence:
            normalized_step = str(step).casefold()
            for key, mapped_ids in SEQUENCE_TO_TOOLS.items():
                if key in normalized_step:
                    for tool_id in mapped_ids:
                        if tool_id in available_tools and tool_id not in tool_ids:
                            tool_ids.append(tool_id)

        if project and not project.get("repository"):
            # Never suggest repository operations for a project whose repository
            # has not been verified.
            tool_ids = [tool_id for tool_id in tool_ids if tool_id != "github"]

        approval_text = str(rule.get("approval", "Approval requirements must be reviewed."))
        approval_required = selected_type in {
            "code_change", "project_planning", "backend_feature", "deployment", "ui_design"
        }
        warnings: list[str] = [
            "PLAN_ONLY: this runtime does not execute tools or make external changes.",
            "AVAILABILITY_UNVERIFIED: registry entries do not prove that integrations are connected.",
        ]
        if project and not project.get("repository"):
            warnings.append("PROJECT_REPOSITORY_UNVERIFIED: do not route repository operations.")
        if selected_type == "deployment":
            warnings.append("COST_AND_RELEASE_REVIEW_REQUIRED: deployment is not authorized by this plan.")
        if selected_type == "backend_feature":
            warnings.append("DATA_AND_COST_REVIEW_REQUIRED: do not enable paid services or process real user data without approval.")

        return {
            "runtime_version": "1.1.0",
            "mode": "plan_only",
            "task": {
                "description": description.strip(),
                "type": selected_type,
            },
            "project": (
                {
                    "id": project.get("id"),
                    "name": project.get("name"),
                    "repository": project.get("repository"),
                    "status": project.get("status"),
                }
                if project
                else None
            ),
            "plan": {
                "sequence": sequence,
                "tools": [
                    {
                        "id": tool_id,
                        "name": available_tools[tool_id].get("name", tool_id),
                    }
                    for tool_id in tool_ids
                ],
                "approval_required": approval_required,
                "approval_policy": approval_text,
            },
            "hard_stops": self.routing.get("hard_stops", []),
            "warnings": warnings,
            "execution_performed": False,
        }

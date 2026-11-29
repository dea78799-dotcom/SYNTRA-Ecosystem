"""Command-line interface for SYNTRA PLUGIN CORE Runtime."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import PluginCore, RegistryError, TASK_TYPES


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="syntra-plugin-core",
        description="Create a safe, read-only execution plan from SYNTRA registries.",
    )
    parser.add_argument("--task", required=True, help="Describe the work to plan (max 2,000 characters).")
    parser.add_argument("--project", help="Project ID or exact project name from project_registry.json.")
    parser.add_argument("--task-type", choices=TASK_TYPES, help="Optional explicit task category.")
    parser.add_argument("--json", action="store_true", dest="json_output", help="Print the full plan as JSON.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        plan = PluginCore().build_plan(args.task, args.project, args.task_type)
    except (RegistryError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json_output:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    print(f"SYNTRA PLUGIN CORE Runtime v{__version__}")
    print(f"Task type: {plan['task']['type']}")
    if plan["project"]:
        print(f"Project: {plan['project']['name']}")
    print("Suggested tools: " + (", ".join(item["name"] for item in plan["plan"]["tools"]) or "None"))
    print(f"Approval required: {'YES' if plan['plan']['approval_required'] else 'NO'}")
    print("Mode: PLAN ONLY — no tool was called and no change was made.")
    for warning in plan["warnings"]:
        print(f"WARNING: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

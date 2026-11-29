# SYNTRA PLUGIN CORE — Development Workflow

**Version:** 1.0.0

1. Identify the target project and confirm its repository and current branch.
2. Read the project's README, architecture, development standards, and existing tests.
3. Define the smallest change that meets the requirement.
4. Select only the tools needed from the plugin registry.
5. Check current tool availability and permissions; registry entries are not connection evidence.
6. Implement on an isolated branch or prepare a reviewable patch.
7. Inspect the complete diff for unrelated edits, secrets, and unsafe behavior.
8. Run formatting, static checks, functional tests, and relevant regression tests.
9. Record PASS, FAIL, NOT RUN, or N/A with evidence.
10. Request review before merging, releasing, or deploying.

Do not change unrelated projects or files as part of a focused task.

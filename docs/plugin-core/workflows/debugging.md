# SYNTRA PLUGIN CORE — Debugging Workflow

**Version:** 1.0.0

1. Capture the exact error message and the command or action that produced it.
2. Identify the affected project, version, device, OS, and environment.
3. Reproduce the issue before changing code when feasible.
4. Inspect relevant source and configuration; do not dump secrets or personal data.
5. Check upstream documentation when dependency behavior or APIs may have changed.
6. Form a minimal root-cause hypothesis and identify possible regressions.
7. Apply one focused fix at a time.
8. Run the failing test, then neighboring regression tests.
9. Review all changed files and compare behavior before and after.
10. Report what was verified and what remains untested.

If the root cause is uncertain, do not make broad speculative edits. Ask for the single missing diagnostic item that would materially narrow the investigation.

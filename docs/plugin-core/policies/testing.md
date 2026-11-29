# SYNTRA PLUGIN CORE — Testing Policy

**Version:** 1.0.0  
**Status:** Initial policy

## Quality gates

1. **Scope:** record expected behavior and acceptance criteria.
2. **Static review:** inspect changed files, formatting, configuration, and dependencies.
3. **Functional tests:** run tests for the changed behavior.
4. **Regression tests:** check neighboring workflows that could be affected.
5. **Security checks:** review permissions, secrets, data handling, and external inputs.
6. **Compatibility:** test the declared target platform when applicable.
7. **Release review:** record version, test evidence, known limitations, and rollback path.

## Status vocabulary

- **GREEN / PASS:** all required checks were actually run and passed.
- **RED / FAIL:** a required check failed or a release-blocking defect remains.
- **YELLOW / NEEDS REVIEW:** evidence is incomplete or a decision is pending.
- **N/A:** not applicable, with a reason.

Never infer PASS from code inspection alone when runtime testing is required. If a test cannot be run in the available environment, record it as NOT RUN and keep the overall status at YELLOW or RED as appropriate.

## Change discipline

- Prefer small, isolated changes.
- Preserve unrelated user work.
- Review the full diff before committing.
- Run targeted tests first, then relevant regression tests.
- Record exact commands and concise results.
- Do not claim device compatibility without testing on that device.

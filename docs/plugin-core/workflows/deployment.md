# SYNTRA PLUGIN CORE — Deployment Workflow

**Version:** 1.0.0

Deployment is a controlled release activity, not an automatic consequence of a successful build.

1. Confirm the target service, environment, version, and authorized owner.
2. Review the release diff and changelog.
3. Run required tests and record exact results.
4. Check secrets, permissions, data migrations, backups, and rollback options.
5. Verify hosting quotas and cost exposure; unknown cost means STOP.
6. Prepare a deployment plan and identify user-visible impact.
7. Obtain explicit approval before deployment, release publication, or infrastructure changes.
8. Deploy only through authorized provider workflows.
9. Verify health checks and key user workflows.
10. Record deployment revision, result, known issues, and rollback decision.

Never publish credentials, private configuration, or sensitive internal project details in public release notes.

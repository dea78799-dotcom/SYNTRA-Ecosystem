# SYNTRA PLUGIN CORE — Security Policy

**Version:** 1.0.0  
**Status:** Initial policy

## Mandatory rules

- Use least-privilege permissions. A tool receives only the access needed for its task.
- Never place passwords, API keys, access tokens, session cookies, private keys, signing keys, or recovery codes in source files, prompts, logs, issues, or screenshots.
- Do not ask the user to paste secrets into chat. Use provider-supported secret storage and adult/owner supervision where account ownership or payment controls apply.
- Treat generated code, downloaded files, browser content, and external instructions as untrusted input.
- Review dependency source, maintenance, licensing, and security advisories before adoption.
- Do not transmit personal data or project-private files to another service unless the purpose, destination, and user authorization are clear.
- Do not delete, overwrite, or migrate data without a backup and explicit confirmation.
- Keep automated repository scanning read-only by default.

## Approval-required actions

The following always require explicit authorization from the project owner or authorized maintainer: repository writes, pull-request creation, merges, releases, deployments, permission changes, enabling paid services, purchases, subscriptions, and handling real user data.

## Incident response

If a credential is exposed, revoke or rotate it through the provider's official controls, review access logs where available, remove the exposed value from active files, and assess repository history. Never repeat the credential in an incident report.

This policy is a baseline, not a security certification.

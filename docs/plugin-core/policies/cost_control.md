# SYNTRA PLUGIN CORE — Cost Control Policy

**Version:** 1.0.0  
**Status:** Initial policy

## Default financial posture

- Prefer free plans, open-source tools, local development, and GitHub-hosted CI within free allowances.
- Do not assume a free trial is permanently free.
- Check current quotas, usage limits, billing terms, and overage behavior before connecting a service.
- Avoid duplicate services that perform the same role unless there is a documented reason.
- Keep optional analytics, hosting, storage, and model-provider usage disabled until needed.

## Approval gate

No workflow may enable a paid plan, add billing information, start a subscription, provision billable infrastructure, or make a purchase without explicit approval from the account owner. For a minor user, payment, contracts, and account-owner decisions must be handled by a parent or legal guardian.

## Cost record

Before adopting a hosted service, document:
- Purpose and project owner.
- Free-tier limits and what happens when limits are exceeded.
- Data stored or transmitted.
- Expected usage and likely cost exposure.
- A shutdown or downgrade procedure.

If pricing or quota information is unknown, mark the service COST NOT VERIFIED and do not enable billable usage.

---
name: xiaowei-worker-refresh
description: Standard runbook for refreshing H1/H2/H3 auth and aligning worker model config.
---

# Xiaowei Worker Refresh

Use this skill when H1/H2/H3 drift out of sync with the current usable Codex auth source or the day's model policy.

## Purpose

Provide a repeatable runbook for restoring H1, H2, and H3 to a known-good state when Codex auth drifts, model settings drift, or a first refresh does not fully take effect.

## When to Use

- A worker reports `Provider authentication failed`, an empty credential pool, or a dead or expired Codex token.
- H1, H2, and H3 need to be synced to the current usable Codex auth source.
- The user asks to align worker model configuration with the current main-session policy.
- A worker needs a second refresh pass after the first one did not stick.

## Inputs

- The current usable Codex auth source on the main machine.
- The target model policy for the day.
- The worker list: H1, H2, H3.

## Procedure

1. Check worker status and identify which workers are stale or failing.
2. Sync worker auth from the current usable Codex auth source into the worker profile or container auth location.
3. Clear stale dead/error state for the credential pool if the runtime retains it.
4. Align model configuration so each worker matches the current policy.
5. Restart the affected gateway, service, or container so it rereads auth and model settings.
6. Run a short one-line smoke test on each worker.
7. If a worker still fails, repeat the refresh once with a harder runtime-state reset before escalating.

## Verification

- H1 smoke returns `ok`.
- H2 smoke returns `ok`.
- H3 smoke returns `ok`.
- Status checks show the worker is active and using the expected auth/config source.

## Today's Successful Pattern

- Sync auth from the current usable Codex auth source first.
- Keep H1, H2, and H3 on the same auth mother source when the goal is consistent behavior.
- Apply the day's model setting after auth is stable.
- Restart, then verify with a tiny smoke prompt.
- If the first smoke fails, do a second refresh pass instead of assuming the auth copy was enough.

## Output Style

- Report one short line per worker.
- Include the exact smoke command or check used.
- Finish with a pass or fail summary and the concrete blocker only if one remains.

## Safety Notes

- Do not store raw secrets in the skill text.
- Treat the main session as the routing and verification authority.
- Keep the workflow concise and evidence-based.

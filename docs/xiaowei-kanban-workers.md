# Xiaowei Workers Kanban

Shared Hermes Kanban board for Xiaowei orchestrating H1/H2/H3.

Primary router baseline: `/root/.openclaw/workspace/docs/openclaw-router-architecture.md`.

## Board

- Board slug: `xiaowei-workers`
- DB path: `/root/.hermes/kanban/boards/xiaowei-workers/kanban.db`
- Default workdir: `/root/.openclaw/workspace`

## Roles

- Xiaowei: first responder, controller, task splitter, dispatcher, verifier, user-facing reporter. New tasks should be routed to H1/H2/H3 first unless they are simple immediate replies or must be handled by Xiaowei directly.
- H1 / 1号: Google/GitHub-connected worker. Prefer for Google, GitHub, repo, docs, and external integration tasks.
- H2 / 2号: family/home host worker. Prefer for private, personal, home, Obsidian, and local-family data tasks.
- H3 / 3号: small Aliyun low-bandwidth server worker. Prefer for lightweight, small, low-resource tasks via `/root/.openclaw/workspace/scripts/h3_dispatch.py`.

## Commands

```bash
hermes kanban --board xiaowei-workers list
hermes kanban --board xiaowei-workers show <task_id>
hermes kanban --board xiaowei-workers create "Title" --body "..." --assignee h1
hermes kanban --board xiaowei-workers comment <task_id> --author xiaowei "..."
hermes kanban --board xiaowei-workers unblock <task_id>
hermes kanban --board xiaowei-workers dispatch --dry-run
hermes kanban --board xiaowei-workers dispatch --max 1
python3 /root/.openclaw/workspace/scripts/xiaowei_dispatch.py --dry-run "任务内容"
python3 /root/.openclaw/workspace/scripts/xiaowei_dispatch.py --worker auto "任务内容"
python3 /root/.openclaw/workspace/scripts/h3_dispatch.py "请只回复：H3_READY"
```

## Token Policy

- Keep setup and coordination cards blocked by default.
- Use `dispatch --dry-run` before spawning workers.
- Unblock only the next task Xiaowei intentionally wants to run.
- Worker cards should contain compact context, clear evidence requirements, and a short expected output format.
- For direct tasks, use `scripts/xiaowei_dispatch.py --worker auto` first. It routes GitHub/repo/external integration to H1, private/home/Obsidian/local data to H2, and lightweight low-resource tasks to H3. Keep the main chat focused on acknowledgement, dispatch, verification, and final reporting.
- Force delegation for any task expected to consume more than a small token budget, require broad file reads, or produce artifacts. OpenClaw should remain the WeChat adapter, light router, verifier, and final reporter.

## Current Seed Cards

- `t_653a1dfd`: H1/H2/H3 shared board protocol.
- `t_71b8b77c`: H1/H2 smoke test plan.
- `t_c0b1eec7`: H3 formal onboarding, completed after `H3_DISPATCH_OK`.
- `t_3aa13acd`: Follow-up for native remote-H3 Kanban auto-dispatch.

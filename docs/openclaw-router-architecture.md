# OpenClaw Router Architecture

Baseline for slimming OpenClaw from "brain entrypoint" to "WeChat adapter + light router + agent fallback".

## Router Envelope

Every inbound WeChat task should be normalized before any heavy model call.

```json
{
  "version": "openclaw.router.v1",
  "source": {
    "provider": "openclaw-weixin",
    "chat_type": "direct",
    "chat_id": "<runtime-chat-id>",
    "message_id": "<runtime-message-id>",
    "timestamp_utc": "YYYY-MM-DDTHH:MM:SSZ"
  },
  "actor": {
    "user": "韩强飞",
    "assistant": "小微"
  },
  "request": {
    "text": "<original-user-text>",
    "intent": "reply|file|research|coding|ops|personal_data|workflow",
    "sensitivity": "normal|private|secret",
    "urgency": "normal|urgent"
  },
  "route": {
    "mode": "direct_reply|delegate|fallback_self_agent",
    "target": "openclaw|h1|h2|h3",
    "reason": "<short-routing-reason>",
    "token_budget": 1500,
    "timeout_seconds": 900
  },
  "constraints": {
    "visible_output": "wechat_final_only",
    "no_debug_logs_to_user": true,
    "media_via_file_path": true
  }
}
```

Envelope rules:

- Keep the envelope compact and machine-readable; do not paste long chat history into it.
- Attach only the minimum context needed by the target worker.
- Secrets stay local. The envelope may describe that a credential exists, but must not include secret values.
- For files and media, pass stable local paths or node references, not base64 payloads.

## H1/H2/H3 Routing Rules

Default order: acknowledge the user, normalize the envelope, route the work, verify the result, then send one concise WeChat reply.

- H1: use for coding, GitHub/Gitee, repo work, OpenClaw/Hermes changes, docs, web/API/MCP integration, and general research/design.
- H2: use for private/family/home data, Obsidian, Syncthing-indexed file search, local documents, certificates, and storage on `100.100.1.1`.
- H3: use for lightweight low-resource tasks, simple remote checks, small scheduled jobs, and independent smoke tests on `100.100.1.3`.
- OpenClaw direct reply: use only for very small answers, acknowledgements, routing decisions, and final summaries.
- OpenClaw self agent: use only when no worker can access the needed tool/state, when the task is a router/platform bootstrap issue, or when a worker fails and local recovery is cheaper than another delegation.

Tie breakers:

- Private data beats generic coding: route to H2 unless the codebase itself must be changed locally.
- OpenClaw/Hermes platform changes usually start on H1, with OpenClaw only orchestrating and applying final local edits when necessary.
- If a task is small but security-sensitive, prefer H2 or OpenClaw self agent over H3.

## Token Budget And Forced Delegation

OpenClaw main session is the scarce token budget. It should spend tokens on coordination, not execution.

- `tiny` budget, up to about 800 tokens: direct reply is allowed.
- `small` budget, up to about 1500 tokens: direct reply or one narrow local command is allowed.
- `medium` budget, about 1500-4000 tokens: delegate to H1/H2/H3 unless the user explicitly asked for immediate local execution.
- `large` budget, over about 4000 tokens or involving broad file reads: force delegation or create a worker task card.
- Any task likely to require multi-step research, long code inspection, document generation, media generation, or repeated tool calls should be delegated.

Forced transfer triggers:

- The prompt would require loading more than two substantial files or more than one prior conversation chunk.
- The task can run independently for more than 30 seconds.
- The task has a natural owner among H1/H2/H3.
- The answer needs a produced artifact, file scan, report, screenshot, spreadsheet, or deployment.
- The user asks for a batch of tasks.

## OpenClaw Self Agent Fallback

Fallback to OpenClaw's own Agent only when one of these is true:

- Adapter or router internals must be inspected or changed.
- Runtime metadata, delivery, cron, media, sessions, or gateway state is only available inside OpenClaw.
- A worker lacks access, credentials, network route, or host permissions and the missing capability is local.
- The task is urgent and delegation has failed or timed out.
- The user explicitly asks 小微 to handle it directly.

Fallback response policy:

- Send only concise user-visible progress and final replies.
- Keep logs, raw tool output, and debugging details out of WeChat unless requested.
- After fallback work changes durable behavior, update the relevant doc or memory note.

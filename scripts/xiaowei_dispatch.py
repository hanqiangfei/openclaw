#!/usr/bin/env python3
"""Route Xiaowei tasks to H1/H2/H3 with a small auditable wrapper."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import shlex
import subprocess
import sys


WORKSPACE = pathlib.Path("/root/.openclaw/workspace")
ROUTER_BASELINE = WORKSPACE / "docs" / "openclaw-router-architecture.md"
LOG_DIR = WORKSPACE / "hermes-dispatch" / "logs"
H2_SCRIPT = WORKSPACE / "scripts" / "h2_dispatch.py"
H3_SCRIPT = WORKSPACE / "scripts" / "h3_dispatch.py"


ROUTE_KEYWORDS = {
    "h1": (
        "google",
        "github",
        "git ",
        "repo",
        "仓库",
        "代码",
        "pr",
        "issue",
        "外部集成",
        "skill",
        "mcp",
        "cli",
        "腾讯文档",
        "docs",
        "openclaw",
        "hermes",
        "架构",
        "路由",
        "router",
    ),
    "h2": (
        "obsidian",
        "syncthing",
        "家庭",
        "私人",
        "私有",
        "本地数据",
        "文件索引",
        "房产证",
        "证件",
        "h2",
        "2号",
        "hanyun",
        "/data2",
    ),
    "h3": (
        "轻量",
        "小任务",
        "低资源",
        "h3",
        "3号",
        "阿里",
        "小水管",
        "100.100.1.3",
    ),
}


def token_budget_class(task: str) -> str:
    text = task.lower()
    if len(task) > 2000 or any(k in text for k in ("批量", "报告", "生成文件", "excel", "部署", "全量", "扫描")):
        return "large"
    if len(task) > 600 or any(k in text for k in ("整理", "研究", "改造", "实现", "排查", "分析")):
        return "medium"
    if len(task) > 120:
        return "small"
    return "tiny"


def choose_worker(task: str) -> str:
    text = task.lower()
    scores = {
        worker: sum(1 for keyword in keywords if keyword.lower() in text)
        for worker, keywords in ROUTE_KEYWORDS.items()
    }
    best = max(scores, key=scores.get)
    if scores[best] > 0:
        return best
    # Default to H1 for general research/design, matching the current routing rule.
    return "h1"


def build_envelope(task: str, worker: str, timeout: int) -> dict:
    budget_class = token_budget_class(task)
    budgets = {"tiny": 800, "small": 1500, "medium": 4000, "large": 8000}
    route_mode = "delegate"
    if worker == "openclaw":
        route_mode = "direct_reply" if budget_class in {"tiny", "small"} else "fallback_self_agent"
    return {
        "version": "openclaw.router.v1",
        "request": {
            "text": task,
            "intent": "workflow",
            "sensitivity": "normal",
            "urgency": "normal",
        },
        "route": {
            "mode": route_mode,
            "target": worker,
            "reason": "auto keyword route with token-budget guard",
            "token_budget": budgets[budget_class],
            "token_budget_class": budget_class,
            "timeout_seconds": timeout,
        },
        "constraints": {
            "visible_output": "wechat_final_only",
            "no_debug_logs_to_user": True,
            "media_via_file_path": True,
            "router_baseline": str(ROUTER_BASELINE),
        },
    }


def build_cmd(worker: str, prompt: str, timeout: int) -> list[str]:
    if worker == "h1":
        return ["h1", "-z", prompt]
    if worker == "h2":
        return [str(H2_SCRIPT), "--timeout", str(timeout), prompt]
    if worker == "h3":
        return [str(H3_SCRIPT), "--timeout", str(timeout), prompt]
    raise ValueError(f"unsupported worker: {worker}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Dispatch a Xiaowei task to H1/H2/H3.")
    parser.add_argument("task", nargs="*", help="Task prompt. If omitted, read stdin.")
    parser.add_argument("--worker", choices=("auto", "h1", "h2", "h3"), default="auto")
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--print-envelope", action="store_true")
    args = parser.parse_args()

    task = " ".join(args.task).strip() if args.task else sys.stdin.read().strip()
    if not task:
        print("missing task", file=sys.stderr)
        return 2

    worker = choose_worker(task) if args.worker == "auto" else args.worker
    envelope = build_envelope(task, worker, args.timeout)
    if args.print_envelope:
        print(json.dumps(envelope, ensure_ascii=False, indent=2))
        return 0

    cmd = build_cmd(worker, task, args.timeout)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    ts = dt.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    log = LOG_DIR / f"{ts}-{worker.upper()}-xiaowei-dispatch.log"
    result = {
        "worker": worker.upper(),
        "dry_run": args.dry_run,
        "log": str(log),
        "cmd": cmd,
        "envelope": envelope,
    }
    if args.dry_run:
        print(json.dumps(result, ensure_ascii=False))
        return 0

    with log.open("w", encoding="utf-8") as fh:
        fh.write("$ " + " ".join(shlex.quote(part) for part in cmd) + "\n\n")
        fh.flush()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(WORKSPACE),
                text=True,
                stdout=fh,
                stderr=subprocess.STDOUT,
                timeout=args.timeout,
                check=False,
            )
            result["returncode"] = proc.returncode
        except subprocess.TimeoutExpired:
            fh.write(f"\nTIMEOUT after {args.timeout}s\n")
            result["returncode"] = 124
    print(json.dumps(result, ensure_ascii=False))
    return int(result["returncode"])


if __name__ == "__main__":
    raise SystemExit(main())

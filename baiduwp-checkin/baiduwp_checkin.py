#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Baidu Netdisk daily check-in helper.

Reads cookie from /root/.openclaw/secrets/baiduwp-cookie.txt by default.
Keeps cookie out of logs and adds a small random delay for cron use.
"""
import argparse
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from urllib.parse import urlencode

import requests

DEFAULT_COOKIE_FILE = "/root/.openclaw/secrets/baiduwp-cookie.txt"
DEFAULT_LOG_FILE = "/root/.openclaw/logs/baiduwp-checkin.log"
DEFAULT_STATE_FILE = "/root/.openclaw/logs/baiduwp-checkin-state.json"

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/125.0 Safari/537.36"
)


def mask(s: str, keep: int = 4) -> str:
    if not s:
        return ""
    return s[:keep] + "***" + s[-keep:] if len(s) > keep * 2 else "***"


def read_cookie(path: str) -> str:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Cookie file not found: {path}")
    cookie = open(path, "r", encoding="utf-8").read().strip()
    if not cookie:
        raise ValueError("Cookie file is empty")
    if "BDUSS=" not in cookie:
        raise ValueError("Cookie missing BDUSS= ; please copy full pan.baidu.com cookie")
    return cookie


def log(msg: str, log_file: str = DEFAULT_LOG_FILE):
    line = f"{datetime.now(timezone.utc).isoformat()} {msg}"
    print(line)
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def session_with_cookie(cookie: str) -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "User-Agent": UA,
        "Referer": "https://pan.baidu.com/wap/svip/growth/task",
        "Origin": "https://pan.baidu.com",
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "identity",
        "X-Requested-With": "XMLHttpRequest",
        "Cookie": cookie,
    })
    return s


def get_bdstoken(s: requests.Session):
    # netdisk homepage usually contains bdstoken in inline JS.
    r = s.get("https://pan.baidu.com/disk/main", timeout=15)
    text = r.text or ""
    m = re.search(r'"bdstoken"\s*:\s*"([^"]+)"', text) or re.search(r'bdstoken["\']?\s*[:=]\s*["\']([^"\']+)', text)
    if m:
        return m.group(1)
    return ""


def try_json(resp: requests.Response):
    try:
        return resp.json()
    except Exception:
        return {"status_code": resp.status_code, "text": resp.text[:300]}


def check_login(s: requests.Session):
    # Lightweight profile endpoint; if it fails, sign-in may still report auth error.
    r = s.get("https://pan.baidu.com/rest/2.0/xpan/nas?method=uinfo", timeout=15)
    data = try_json(r)
    return data


def get_points_status(s: requests.Session):
    total_resp = s.get(
        "https://pan.baidu.com/rest/2.0/membership/level",
        params={"method": "total", "business_channel": "netdisk"},
        timeout=15,
    )
    total_data = try_json(total_resp)

    sign_resp = s.get(
        "https://pan.baidu.com/rest/2.0/membership/level",
        params={"method": "signinlist"},
        timeout=15,
    )
    sign_data = try_json(sign_resp)

    total = None
    if total_data.get("error_code") == 0:
        total = (total_data.get("data") or {}).get("total")

    sign_info = sign_data.get("data") or {}
    today_points = None
    for item in sign_info.get("list") or []:
        if item.get("is_signin"):
            today_points = item.get("points")

    return {
        "total_points": total,
        "signed_cnt": sign_info.get("signed_cnt"),
        "today_signed": sign_info.get("today_signed"),
        "today_points": today_points,
        "total_error_code": total_data.get("error_code"),
        "signinlist_error_code": sign_data.get("error_code"),
    }


def write_state(path: str, state: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def sign_in(s: requests.Session, bdstoken: str = ""):
    """Try known welfare/member sign-in endpoints.

    Baidu changes these endpoints over time. We intentionally try a small set once,
    not brute-force, and report the raw high-level result for maintenance.
    """
    candidates = []
    # Current member-growth endpoint observed in Baidu Netdisk web/wap membership task page.
    candidates.append((
        "GET",
        "https://pan.baidu.com/rest/2.0/membership/level",
        {"app_id": "250528", "web": "5", "method": "signin"},
        None,
    ))
    # Older welfare endpoint observed in community scripts.
    candidates.append((
        "GET",
        "https://pan.baidu.com/act/v2/welfare/signin",
        {"_": int(time.time() * 1000)},
        None,
    ))
    # Older/member task endpoint patterns used by community scripts.
    candidates.append((
        "GET",
        "https://pan.baidu.com/act/api/taskscore/taskquery",
        {"task_id": "daily_signin", "_": int(time.time() * 1000)},
        None,
    ))
    if bdstoken:
        candidates.append((
            "POST",
            "https://pan.baidu.com/api/taskscore/signin",
            {"bdstoken": bdstoken, "channel": "chunlei", "clienttype": 0, "web": 1},
            {},
        ))

    results = []
    for method, url, params, body in candidates:
        try:
            if method == "GET":
                resp = s.get(url, params=params, timeout=15)
            else:
                resp = s.post(url, params=params, json=body, timeout=15)
            data = try_json(resp)
            results.append({"url": url, "status": resp.status_code, "data": data})
            # Common successful/duplicate-success shapes.
            joined = json.dumps(data, ensure_ascii=False)
            if (
                data.get("error_code") == 0
                or data.get("errno") == 0
                or data.get("err_no") == 0
                or any(k in joined for k in ["已签到", "签到成功", "success", "Success", "not allow", "重复签到", "repeat signin"])
            ):
                return True, results
        except Exception as e:
            results.append({"url": url, "error": repr(e)})
    return False, results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cookie-file", default=DEFAULT_COOKIE_FILE)
    ap.add_argument("--log-file", default=DEFAULT_LOG_FILE)
    ap.add_argument("--state-file", default=DEFAULT_STATE_FILE)
    ap.add_argument("--random-delay", type=int, default=0, help="random sleep seconds before run")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.random_delay > 0:
        delay = random.randint(0, args.random_delay)
        log(f"random_delay={delay}s", args.log_file)
        time.sleep(delay)

    try:
        cookie = read_cookie(args.cookie_file)
        log(f"cookie_loaded BDUSS={mask(re.search(r'BDUSS=([^;]+)', cookie).group(1) if 'BDUSS=' in cookie else '')}", args.log_file)
        s = session_with_cookie(cookie)
        uinfo = check_login(s)
        log("uinfo=" + json.dumps(uinfo, ensure_ascii=False)[:500], args.log_file)
        points_status = get_points_status(s)
        log("points_status=" + json.dumps(points_status, ensure_ascii=False), args.log_file)
        if args.dry_run:
            log("dry_run_ok", args.log_file)
            return 0
        token = get_bdstoken(s)
        log(f"bdstoken={'present' if token else 'missing'}", args.log_file)
        ok, results = sign_in(s, token)
        points_status = get_points_status(s)
        # Never log cookie; endpoint responses are okay but truncated.
        log("signin_results=" + json.dumps(results, ensure_ascii=False)[:1500], args.log_file)
        log("points_status_after=" + json.dumps(points_status, ensure_ascii=False), args.log_file)
        state = {
            "checked_at_utc": datetime.now(timezone.utc).isoformat(),
            "ok": bool(ok),
            "uinfo": {
                "baidu_name": uinfo.get("baidu_name"),
                "netdisk_name": uinfo.get("netdisk_name"),
                "vip_type": uinfo.get("vip_type"),
            },
            "points": points_status,
        }
        write_state(args.state_file, state)
        if ok:
            log("signin_done_or_already_done", args.log_file)
            return 0
        log("signin_uncertain_or_failed: endpoint may have changed; inspect log", args.log_file)
        return 2
    except Exception as e:
        log("fatal=" + repr(e), args.log_file)
        return 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Local-only diagnostic: replay real login/read traffic without printing tokens."""
import argparse
import collections
import concurrent.futures
import datetime
import json
from pathlib import Path
import re
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import loadtest

BASE = "http://127.0.0.1:17070"


def request(method, path, body=None, token=None, timeout=30):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            status, data = response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        status = error.code
        try:
            data = json.loads(error.read())
        except ValueError:
            data = {}
    except (OSError, ValueError):
        status, data = 0, {}
    return status, data, (time.perf_counter() - started) * 1000


def run(args):
    state = loadtest.load_state(args.state)
    if state["environment"] != "local":
        raise ValueError("This diagnostic is restricted to the managed LOCAL stack")
    containers = loadtest.owned(state)
    backend = containers["backend"]["Id"]
    directory = Path(state["directory"])
    fixtures = json.loads((directory / "fixtures.json").read_text())
    label = args.label or datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", label):
        raise ValueError("Label must be a single filename component")
    output = directory / "diagnostics" / label
    output.mkdir(parents=True, exist_ok=False)
    if args.restart:
        loadtest.compose(state, "restart", "backend", timeout=60, log=directory / "diagnostic-restart.log")
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(BASE + "/", timeout=2) as response:
                if response.status == 200:
                    break
        except OSError:
            time.sleep(0.5)
    else:
        raise RuntimeError("Managed backend did not become ready")
    account = fixtures[0]
    status, data, baseline_ms = request("POST", "/api/auth/login", {
        "email": account["customer"]["email"], "password": account["password"]})
    if status != 200 or not data.get("token"):
        raise RuntimeError("Single-user baseline failed before the diagnostic burst")
    token = data["token"]
    before_status = request("GET", "/api/auth/me", token=token)[0]
    barrier = threading.Barrier(args.concurrency)

    def worker(index):
        if index < args.concurrency:
            barrier.wait(timeout=10)
        if args.mode == "login":
            fixture = fixtures[0 if args.same_user else index % len(fixtures)]
            status, body, elapsed = request("POST", "/api/auth/login", {
                "email": fixture["customer"]["email"], "password": fixture["password"]},
                timeout=args.timeout)
            valid = status == 200 and body.get("user", {}).get("id") == fixture["customer"]["id"] and bool(body.get("token"))
        else:
            status, body, elapsed = request("GET", "/api/auth/me", token=token, timeout=args.timeout)
            valid = status == 200 and body.get("id") == account["customer"]["id"]
        code = body.get("code") if isinstance(body, dict) else None
        return {"index": index, "status": status, "valid": valid, "ms": elapsed,
                "application_code": code if isinstance(code, str) and re.fullmatch(r"[A-Z_]{1,64}", code) else None}

    cpu_changed = False
    started_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    started = time.perf_counter()
    try:
        if args.cpu != 0.5:
            loadtest.command(["docker", "update", "--cpus", str(args.cpu), backend])
            cpu_changed = True
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as executor:
            pending = [executor.submit(worker, index) for index in range(args.requests)]
            time.sleep(args.snapshot_after)
            if args.thread_dump:
                since = datetime.datetime.now(datetime.timezone.utc).isoformat()
                loadtest.command(["docker", "kill", "--signal", "SIGQUIT", backend])
                time.sleep(0.5)
                loadtest.command(["docker", "logs", "--since", since, backend], log=output / "thread-dump.log")
            if args.pool_snapshot:
                raw = loadtest.sql(state, """SELECT coalesce(json_agg(s),'[]'::json) FROM (
                    SELECT state,wait_event_type,wait_event,count(*) AS connections
                    FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid()
                    GROUP BY state,wait_event_type,wait_event) s;""")
                (output / "database-activity.json").write_text(raw + "\n")
            during_status, _, during_ms = request("GET", "/api/auth/me", token=token, timeout=args.timeout) \
                if args.probe_during else (None, None, None)
            rows = [future.result() for future in concurrent.futures.as_completed(pending)]
        after_status, _, after_ms = request("GET", "/api/auth/me", token=token, timeout=args.timeout)
    finally:
        if cpu_changed:
            loadtest.command(["docker", "update", "--cpus", "0.5", backend])
    elapsed = time.perf_counter() - started
    result = {
        "label": label, "mode": args.mode, "cpu_limit": args.cpu, "request_timeout_seconds": args.timeout,
        "started_at": started_at, "ended_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "snapshot_after_seconds": args.snapshot_after,
        "concurrency": args.concurrency, "requests": len(rows),
        "same_user": args.same_user,
        "valid_token_during": during_status,
        "during_probe_ms": during_ms,
        "failures": sum(not row["valid"] for row in rows),
        "statuses": dict(collections.Counter(str(row["status"]) for row in rows)),
        "application_codes": dict(collections.Counter(row["application_code"] for row in rows if row["application_code"])),
        "baseline_login_ms": baseline_ms, "valid_token_before": before_status,
        "valid_token_after": after_status, "after_probe_ms": after_ms, "duration_seconds": elapsed,
        "median_ms": statistics.median(row["ms"] for row in rows),
        "max_ms": max(row["ms"] for row in rows),
    }
    loadtest.save(output / "summary.json", result)
    loadtest.save(output / "requests.json", sorted(rows, key=lambda row: row["index"]))
    logs = loadtest.compose(state, "logs", "--no-color", "--tail", "300", "backend")
    (output / "backend.log").write_text(logs)
    print(json.dumps(result), flush=True)
    return int(bool(result["failures"] or before_status != 200 or after_status != 200
                    or during_status not in (None, 200)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--requests", type=int, default=200)
    parser.add_argument("--concurrency", type=int, default=200)
    parser.add_argument("--mode", choices=("login", "read"), default="login")
    parser.add_argument("--cpu", type=float, choices=(0.5, 1, 2), default=0.5)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--restart", action="store_true")
    parser.add_argument("--same-user", action="store_true")
    parser.add_argument("--thread-dump", action="store_true")
    parser.add_argument("--pool-snapshot", action="store_true")
    parser.add_argument("--probe-during", action="store_true")
    parser.add_argument("--snapshot-after", type=float, default=0.2,
                        help="Delay before optional thread/database/session probes (seconds)")
    parser.add_argument("--label")
    args = parser.parse_args()
    if not 1 <= args.concurrency <= args.requests <= 1000:
        parser.error("Use 1 <= concurrency <= requests <= 1000")
    if args.timeout <= 0 or args.snapshot_after < 0:
        parser.error("Timeout must be positive and snapshot delay nonnegative")
    raise SystemExit(run(args))

"""Read k6 samples without averaging percentiles or hiding failed requests."""
import csv
import datetime as dt
import gzip
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from loadtest_support import PROFILE, utc


def quantile(values, probability):
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower, upper = math.floor(position), math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def percentiles(values):
    return {f"p{int(p * 100)}_ms": quantile(values, p) for p in (0.50, 0.95, 0.99)}


def timestamp(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def read_samples(path):
    requests, http_times, concurrency = [], [], []
    counters = defaultdict(Counter)
    anchors = []
    truncated = False
    opener = gzip.open if str(path).endswith(".gz") else open
    try:
        with opener(path, "rt", encoding="utf-8") as stream:
            for line in stream:
                try:
                    point = json.loads(line)
                except json.JSONDecodeError:
                    truncated = True
                    continue
                if point.get("type") != "Point":
                    continue
                metric, data = point["metric"], point["data"]
                tags = data.get("tags") or {}
                if metric in {"api_wall_ms", "api_latency_ms"}:
                    row = {"at": timestamp(data["time"]), "ms": data["value"], **tags}
                    (requests if metric == "api_wall_ms" else http_times).append(row)
                elif metric == "loadtest_start_ms":
                    anchors.append(data["value"] / 1000)
                elif metric == "vus":
                    concurrency.append({"at": timestamp(data["time"]), "vus": data["value"]})
                elif metric.startswith("journeys_") or metric == "sessions_authenticated":
                    counters[metric][tags.get("phase", "unknown")] += data["value"]
    except (EOFError, gzip.BadGzipFile):
        truncated = True
    return {"requests": requests, "http_times": http_times, "concurrency": concurrency,
            "counters": {k: dict(v) for k, v in counters.items()},
            "anchor": min(anchors) if anchors else None, "truncated": truncated}


def aggregate(rows, seconds):
    successful = [r["ms"] for r in rows if r.get("ok") == "true"]
    errors = Counter(r.get("error_kind", "unknown") for r in rows if r.get("ok") != "true")
    total = len(rows)
    return {"samples": total, **percentiles([r["ms"] for r in rows]),
            "success_latency": percentiles(successful), "successful_samples": len(successful),
            "rps": total / seconds if seconds > 0 else None,
            "errors": total - len(successful), "error_rate": (total - len(successful)) / total if total else None,
            "http_errors": sum(r.get("http_ok") != "true" for r in rows),
            "error_kinds": dict(errors), "status_counts": dict(Counter(r.get("status", "unknown") for r in rows)),
            "tail_sample_warning": total < 100}


def windows(anchor, end, profile):
    if profile == "smoke":
        return [{"phase": "smoke", "from": anchor, "to": end, "target_vus": 1, "complete": True}]
    result, start = [], anchor
    for phase, duration, target in PROFILE:
        stop = start + duration
        result.append({"phase": phase, "from": start, "to": min(stop, max(start, end)),
                       "target_vus": target, "complete": end >= stop, "reached": end > start})
        start = stop
    if end > start:
        result.append({"phase": "drain", "from": start, "to": end, "target_vus": 0, "complete": True})
    return result


def summarize(samples, end, profile):
    anchor = samples["anchor"]
    if anchor is None:
        raise ValueError("No workload start marker; refusing to present an unstarted run as measured")
    rows = samples["requests"]
    stages = windows(anchor, end, profile)
    endpoints, comparisons = [], []
    for stage in stages:
        start, stop = stage["from"], stage["to"]
        selected = [r for r in rows if start <= r["at"] < stop]
        stage["observed_max_vus"] = max((x["vus"] for x in samples["concurrency"]
                                         if start <= x["at"] < stop), default=0)
        groups = defaultdict(list)
        for row in selected:
            groups[(row["method"], row["endpoint"])].append(row)
        for (method, endpoint), values in sorted(groups.items()):
            endpoints.append({"phase": stage["phase"], "method": method, "endpoint": endpoint,
                              "from_utc": utc(start), "to_utc": utc(stop), **aggregate(values, stop - start)})
        if stage["phase"].startswith("hold_") and stop > start:
            window_start = stop - 300
            rolling_groups = defaultdict(list)
            for row in rows:
                if window_start <= row["at"] < stop:
                    rolling_groups[(row["method"], row["endpoint"])].append(row)
            comparisons.append({"phase": stage["phase"], "from": window_start, "to": stop,
                "entirely_in_hold": stop - start >= 300,
                "includes_before_measurement": window_start < anchor,
                "client": [{"method": m, "endpoint": e, **aggregate(v, 300)}
                           for (m, e), v in sorted(rolling_groups.items())]})
    totals = {metric: sum(values.values()) for metric, values in samples["counters"].items()}
    return {"started_utc": utc(anchor), "ended_utc": utc(end), "duration_seconds": end - anchor,
            "profile": profile, "stages": stages, "endpoints": endpoints, "rolling_5m": comparisons,
            "journeys": totals, "unfinished_journeys": max(0, totals.get("journeys_started", 0)
                - totals.get("journeys_completed", 0) - totals.get("journeys_incomplete", 0)),
            "max_vus": max((x["vus"] for x in samples["concurrency"]), default=0),
            "total_requests": len(rows), "total_failed_requests": sum(r.get("ok") != "true" for r in rows),
            "raw_samples_truncated": samples["truncated"],
            "latency_definition": "Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.",
            "http_duration": "api_latency_ms in the raw samples excludes connection setup; api_wall_ms is the report latency.",
            "model": "Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.",
            "warnings": ["Histogram percentiles are server-side estimates; do not average percentiles.",
                         "Classic histograms cannot resolve quantiles beyond their largest finite bucket; inspect the saved bucket rates.",
                         "Grafana 5m rates overlap load levels except the last five minutes of the final hold.",
                         "The first rolling window can include setup/healthcheck traffic absent from client measurements.",
                         "New counter series lack a pre-increment sample; initial requests can be absent from rate estimates.",
                         "An endpoint with fewer than 100 samples has a weak p99 estimate.",
                         "Timeouts censor the slow tail at thirty seconds; server work may continue after a client timeout.",
                         "One-second think time, thirty-second timeout and shared-host contention bound interpretation."]}


def write_report(directory, state, result):
    directory = Path(directory)
    (directory / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    fields = ["phase", "method", "endpoint", "from_utc", "to_utc", "samples", "p50_ms", "p95_ms", "p99_ms",
              "rps", "errors", "error_rate", "http_errors", "successful_samples",
              "success_p50_ms", "success_p95_ms", "success_p99_ms", "tail_sample_warning"]
    with (directory / "endpoints.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows({**row, **{"success_" + k: v for k, v in row["success_latency"].items()}}
                         for row in result["endpoints"])
    def number(x):
        return "—" if x is None else f"{x:.2f}"
    lines = ["# MTOGO #118 load-test evidence", "",
             f"Environment: **{state['environment']}** · run: `{state['run_id']}` · status: **{result.get('status', 'measured')}**.",
             f"Application commit: `{state['source']['commit']}`. Image: `{state['image_id']}`.",
             f"UTC: **{result['started_utc']} – {result['ended_utc']}**.",
             f"Maximum observed VUs: **{result['max_vus']:g}**. Requests: **{result['total_requests']}**; failed: **{result['total_failed_requests']}**.",
             "", result["latency_definition"], "", result["model"], "",
             "## Endpoint measurements", "",
             "| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in result["endpoints"]:
        lines.append(f"| {row['phase']} | {row['method']} {row['endpoint']} | {row['samples']} | "
                     f"{number(row['p50_ms'])} | {number(row['p95_ms'])} | {number(row['p99_ms'])} | "
                     f"{number(row['success_latency']['p95_ms'])} | {number(row['rps'])} | {row['errors']} | "
                     f"{number(row['error_rate'] * 100 if row['error_rate'] is not None else None)} |")
    lines += ["", "## Completed and missing stages", ""]
    for stage in result["stages"]:
        lines.append(f"- {stage['phase']}: target {stage['target_vus']} VUs; observed {stage['observed_max_vus']:g}; "
                     f"{'complete' if stage['complete'] else 'partial or not reached'}.")
    lines += ["", "## Journey counters and database audit", "", "```json",
              json.dumps({"journeys": result["journeys"], "unfinished": result["unfinished_journeys"],
                          "dataset": result.get("dataset")}, indent=2), "```", "",
              "## Grafana comparison", "",
              "The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. "
              "The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. "
              "Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.",
              ""]
    for window in result["rolling_5m"]:
        url = ("http://localhost:13001/d/mtogo-backend/mtogo-backend"
               f"?from={int(window['from']*1000)}&to={int(window['to']*1000)}&timezone=utc")
        lines.append(f"- {window['phase']}: [absolute Grafana window]({url}); "
                     f"clean hold window: {window['entirely_in_hold']}.")
    lines += ["", "## Limits", ""] + ["- " + warning for warning in result["warnings"]]
    if result.get("stop_reason"):
        lines += ["", "**Stopped by guard:** " + result["stop_reason"]]
    lines += ["", "Resource samples, environment.json, dataset.json, k6.log, samples.json.gz and replay.json "
              "are retained privately in this run directory. Credentials and identity fixtures must not be committed.", ""]
    (directory / "report.md").write_text("\n".join(lines))

#!/usr/bin/env python3
"""Evaluate the provisioned dashboard's actual PromQL against known samples."""

import json
from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PROMETHEUS_IMAGE = "prom/prometheus:v3.16.0"


def all_panels(panels):
    for panel in panels:
        yield panel
        yield from all_panels(panel.get("panels", []))


def main():
    dashboard = json.loads((ROOT / "monitoring/grafana/dashboards/mtogo-backend.json").read_text())
    queries = {
        (panel["id"], target["refId"]): target["expr"]
        for panel in all_panels(dashboard["panels"])
        for target in panel.get("targets", [])
    }
    suite = json.loads((ROOT / "monitoring/tests/dashboard.json").read_text())
    for case in suite["tests"]:
        for check in case["promql_expr_test"]:
            query = queries[(check.pop("panel"), check.pop("ref", "A"))]
            variables = {"$__rate_interval": "1m", "$__range": "2m",
                         "${endpoint}": ".*", "${method}": ".*"}
            variables.update(check.pop("variables", {}))
            for name, value in variables.items():
                query = query.replace(name, value)
            if "$" in query:
                raise ValueError(f"Unresolved dashboard variable: {query}")
            check["expr"] = query
    with tempfile.TemporaryDirectory(prefix="mtogo-monitoring-") as temporary:
        # promtool runs as nobody; Linux bind mounts retain host permissions.
        Path(temporary).chmod(0o755)
        path = Path(temporary) / "dashboard-tests.json"
        path.write_text(json.dumps(suite))
        path.chmod(0o644)
        subprocess.run([
            "docker", "run", "--rm", "--entrypoint", "/bin/promtool",
            "--volume", f"{ROOT / 'monitoring'}:/monitoring:ro",
            PROMETHEUS_IMAGE, "check", "config", "/monitoring/prometheus.yml",
        ], check=True)
        subprocess.run([
            "docker", "run", "--rm", "--entrypoint", "/bin/promtool",
            "--volume", f"{temporary}:/tests:ro", PROMETHEUS_IMAGE,
            "test", "rules", "/tests/dashboard-tests.json",
        ], check=True)


if __name__ == "__main__":
    main()

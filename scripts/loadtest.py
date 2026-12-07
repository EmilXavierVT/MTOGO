#!/usr/bin/env python3
"""Disposable local/droplet load tests. No arbitrary URL, database or project input."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import secrets
import selectors
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

from loadtest_report import read_samples, summarize, timestamp, write_report
from loadtest_support import (AUDIT_SQL, ResourceGuard, fixtures, parse_host_sample, preflight_reason,
                              seed_sql, utc, validate_container, validate_state, validate_volume)

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / ".loadtest"
K6_IMAGE = "grafana/k6:2.4.0"
HOST = "root@128.199.42.25"
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=10"]
HOST_SAMPLE = "head -1 /proc/stat; awk '/^MemAvailable:/ {print $2}' /proc/meminfo"
PROM = "http://127.0.0.1:19090"
_ssh_pool = None
TUNNEL_BOOTSTRAP = """import json,os,resource,select,sys
from pathlib import Path
parent=os.getppid()
name=Path('/proc/'+str(parent)+'/comm').read_text().strip()
if name not in ('sshd','sshd-session'):
    raise RuntimeError('Forwarding setup is not a direct child of sshd')
soft,hard=resource.prlimit(parent,resource.RLIMIT_NOFILE)
if soft != resource.RLIM_INFINITY and soft < 16384:
    if hard != resource.RLIM_INFINITY and hard < 16384:
        raise RuntimeError('Test SSH session hard descriptor limit is below 16384')
    resource.prlimit(parent,resource.RLIMIT_NOFILE,(16384,hard))
actual=resource.prlimit(parent,resource.RLIMIT_NOFILE)
print(json.dumps({'ready':True,'sshd_pid':parent,'parent_comm':name,
                 'old_nofile':soft,'nofile':actual[0],'hard_nofile':actual[1]}),flush=True)
select.select([sys.stdin],[],[],3600)
"""


def command(args, *, data=None, timeout=120, log=None):
    kwargs = {"input": data, "text": True, "timeout": timeout}
    if log is not None:
        with Path(log).open("a") as stream:
            result = subprocess.run(args, stdout=stream, stderr=subprocess.STDOUT, **kwargs)
        if result.returncode:
            raise RuntimeError(f"Command failed ({result.returncode}); see {log}")
        return ""
    result = subprocess.run(args, capture_output=True, **kwargs)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed ({result.returncode}): {result.stderr[-2000:]}")
    return result.stdout.strip()


@contextlib.contextmanager
def ssh_connections():
    """Share command connections within one invocation, then close only our masters."""
    global _ssh_pool
    previous = _ssh_pool
    # macOS Unix sockets have a short path limit; the checkout path can exceed it.
    with tempfile.TemporaryDirectory(prefix="mtogo-ssh-", dir="/tmp") as directory:
        pool = {"directory": directory, "masters": {}}
        _ssh_pool = pool
        try:
            yield
        finally:
            _ssh_pool = previous
            for destination, args in pool["masters"].values():
                try:
                    command(args + ["-O", "exit", destination], timeout=15)
                except (OSError, RuntimeError, subprocess.SubprocessError):
                    pass  # An expired/disconnected master is already closed.


def ssh_args(state, *, multiplex=True):
    destination = state.get("ssh_target", HOST)
    port = str(state.get("ssh_port", 22))
    args = [state.get("ssh_client", SSH[0]), *SSH[1:], "-p", port,
            "-o", "HostKeyAlias=" + destination.split("@")[-1]]
    if not multiplex:
        args += ["-o", "ControlMaster=no", "-o", "ControlPath=none"]
    elif state["environment"] == "droplet" and _ssh_pool is not None:
        key = hashlib.sha256((args[0] + ":" + destination + ":" + port).encode()).hexdigest()[:16]
        path = str(Path(_ssh_pool["directory"]) / key)
        args += ["-o", "ControlMaster=auto", "-o", "ControlPersist=60", "-o", "ControlPath=" + path]
        _ssh_pool["masters"][key] = (destination, args)
    return args


def target(state, args, **kwargs):
    return command(ssh_args(state) + [state.get("ssh_target", HOST), shlex.join(args)]
                   if state["environment"] == "droplet" else args, **kwargs)


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + "\n")
    Path(path).chmod(0o600)


def state_directory(state):
    validate_state(state)
    return Path(state["directory"])


def load_state(path):
    path = Path(path).resolve()
    if not path.is_relative_to(PRIVATE.resolve()):
        raise ValueError("State must live under this checkout's ignored .loadtest directory")
    state = json.loads(path.read_text())
    validate_state(state)
    if Path(state["directory"]) != path.parent:
        raise ValueError("State directory does not match the state file")
    return state


def save_state(state):
    save(state_directory(state) / "state.json", state)


def source_info():
    files = command(["git", "-C", str(ROOT), "ls-files", "-co", "--exclude-standard", "-z"]).split("\0")
    digest, application, workload = hashlib.sha256(), hashlib.sha256(), hashlib.sha256()
    for name in sorted(set(filter(None, files))):
        path = ROOT / name
        if path.is_file():
            content = name.encode() + b"\0" + path.read_bytes()
            digest.update(content)
            if name in {"Dockerfile", "pom.xml", "checkstyle.xml"} or name.startswith("src/"):
                application.update(content)
            if name.startswith("loadtest/") or name in {"compose.loadtest.yaml", "scripts/loadtest.py",
                    "scripts/loadtest_support.py", "scripts/loadtest_report.py"}:
                workload.update(content)
    return {"commit": command(["git", "-C", str(ROOT), "rev-parse", "HEAD"]),
            "tree_sha256": digest.hexdigest(),
            "application_sha256": application.hexdigest(), "workload_sha256": workload.hexdigest(),
            "dirty": bool(command(["git", "-C", str(ROOT), "status", "--porcelain"]))}


def same_test_source(expected, current):
    return not expected.get("dirty", True) and not current["dirty"] and all(expected.get(key) and expected.get(key) == current.get(key)
               for key in ("application_sha256", "workload_sha256"))


def new_state(environment, ssh_target=HOST, ssh_port=22, ssh_client="ssh"):
    client = shutil.which(ssh_client)
    if not client:
        raise ValueError("SSH client executable was not found")
    run_id = secrets.token_hex(6)
    project = f"mtogo-loadtest-118-{environment}-{run_id}"
    directory = PRIVATE / (environment + "-" + run_id)
    directory.mkdir(parents=True, mode=0o700)
    PRIVATE.chmod(0o700)
    state = {"run_id": run_id, "project": project, "environment": environment,
             "directory": str(directory), "remote_dir": "/var/tmp/" + project,
             "source": source_info(), "created_utc": utc(), "status": "new",
             "db_password": secrets.token_hex(24), "secret": secrets.token_hex(32),
             "grafana_password": secrets.token_hex(24), "image": "mtogo-loadtest:118-" + run_id,
             "platform": "linux/amd64", "ssh_target": ssh_target, "ssh_port": ssh_port,
             "ssh_client": str(Path(client).resolve())}
    save_state(state)
    return state


def environment_file(state, *, remote=False):
    directory = state_directory(state)
    source = state["remote_dir"] + "/source" if remote else str(ROOT)
    values = {"LOADTEST_PROJECT": state["project"], "LOADTEST_RUN_ID": state["run_id"],
              "LOADTEST_SOURCE": source, "LOADTEST_IMAGE": state["image"],
              "LOADTEST_PLATFORM": state["platform"], "LOADTEST_DB_PASSWORD": state["db_password"],
              "LOADTEST_SECRET": state["secret"], "LOADTEST_GRAFANA_PASSWORD": state["grafana_password"]}
    path = directory / ("remote.env" if remote else "local.env")
    path.write_text("".join(f"{key}={value}\n" for key, value in values.items()))
    path.chmod(0o600)
    return path


def compose_args(state, *args, monitoring=False):
    if state["environment"] == "droplet" and not monitoring:
        source, env = state["remote_dir"] + "/source", state["remote_dir"] + "/private.env"
    else:
        source, env = str(ROOT), str(environment_file(state))
    file = source + ("/loadtest/compose.monitoring.yaml" if monitoring else "/compose.loadtest.yaml")
    project = state["project"] + ("-metrics" if monitoring else "")
    return ["docker", "compose", "--env-file", env, "--project-name", project,
            "--project-directory", source, "-f", file, *args]


def compose(state, *args, monitoring=False, **kwargs):
    argv = compose_args(state, *args, monitoring=monitoring)
    return command(argv, **kwargs) if monitoring else target(state, argv, **kwargs)


def host_sample(state):
    if state["environment"] == "droplet":
        text = target(state, ["sh", "-c", HOST_SAMPLE], timeout=20)
    else:
        text = command(["docker", "run", "--rm", "--network", "none", "--read-only",
                        "--memory", "16m", "--cpus", "0.1", "--label", "io.mtogo.loadtest=118",
                        "--entrypoint", "sh", "postgres:17", "-c", HOST_SAMPLE], timeout=30)
    return parse_host_sample(text)


def preflight(state, filename="preflight.json"):
    print(f"Observing {state['environment']} host headroom for sixty seconds...", flush=True)
    samples, start = [], time.monotonic()
    while True:
        try:
            sample = host_sample(state)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            reason = "Host observation unavailable: " + str(error)
            save(state_directory(state) / filename, {
                "environment": state["environment"], "observed_utc": utc(),
                "samples": samples, "allowed": False, "reason": reason,
            })
            state["status"], state["stop_reason"] = "blocked", reason
            save_state(state)
            raise RuntimeError("Preflight blocked: " + reason) from error
        sample.update(elapsed=time.monotonic() - start, at=utc())
        samples.append(sample)
        if sample["elapsed"] - samples[0]["elapsed"] >= 60:
            break
        time.sleep(5)
    reason = preflight_reason(samples)
    result = {"environment": state["environment"], "observed_utc": utc(), "samples": samples,
              "allowed": reason is None, "reason": reason}
    save(state_directory(state) / filename, result)
    if reason:
        state["status"], state["stop_reason"] = "blocked", reason
        save_state(state)
        raise RuntimeError("Preflight blocked: " + reason)
    return result


def sql(state, query):
    return compose(state, "exec", "-T", "db", "psql", "-X", "-v", "ON_ERROR_STOP=1",
                   "-U", "loadtest", "-d", "mtogo_loadtest", "-At", data=query, timeout=120)


def inspect(state, kind, value):
    return json.loads(target(state, ["docker", kind, "inspect", value], timeout=30))[0]


def owned(state, *, dataset=True):
    project = validate_state(state)
    containers = {}
    for service in ("db", "backend", "address"):
        ids = compose(state, "ps", "-aq", service).splitlines()
        if len(ids) != 1:
            raise ValueError("Missing or ambiguous managed " + service + " container")
        container = inspect(state, "container", ids[0])
        validate_container(container, state, service)
        containers[service] = container
    inventory = target(state, ["docker", "container", "ls", "-aq", "--no-trunc", "--filter",
                               "label=com.docker.compose.project=" + project]).splitlines()
    if set(inventory) != {c["Id"] for c in containers.values()}:
        raise ValueError("Unexpected containers use this managed project")
    volume = inspect(state, "volume", project + "_data")
    validate_volume(volume, state)
    network = inspect(state, "network", project + "_default")
    if network["Driver"] != "bridge" or network["Internal"] \
            or network.get("Labels", {}).get("io.mtogo.loadtest.run") != state["run_id"]:
        raise ValueError("Missing isolated managed network")
    if dataset:
        run_id = sql(state, "SELECT run_id FROM loadtest_dataset;")
        if run_id != state["run_id"]:
            raise ValueError("Refusing traffic or cleanup: synthetic dataset marker mismatch")
    return containers


def audit(state):
    result = json.loads(sql(state, AUDIT_SQL))
    if result["run_id"] != state["run_id"] or result["non_synthetic_users"] or result["non_synthetic_orders"]:
        raise ValueError("Dataset is not exclusively the expected synthetic data")
    save(state_directory(state) / "dataset.json", result)
    return result


def native_platform(architecture):
    if architecture in {"aarch64", "arm64"}:
        return "linux/arm64"
    if architecture in {"x86_64", "amd64"}:
        return "linux/amd64"
    raise ValueError("Unsupported native Docker architecture: " + architecture)


def prepare(args):
    state = new_state(args.environment, args.ssh_target, args.ssh_port, args.ssh_client)
    directory = state_directory(state)
    print("Private run state: " + str(directory / "state.json"), flush=True)
    previous = load_state(args.image_state) if args.image_state else None
    if previous:
        if previous["environment"] != "local" or not same_test_source(previous["source"], state["source"]):
            raise ValueError("Reuse requires the same application source and a local preparation")
        state["preparation_checkout"] = state["source"]
        state["source"] = previous["source"]
    elif state["environment"] == "droplet":
        raise ValueError("Prepare local first; droplet requires --image-state to use the same application commit")
    # Do this before creating any remote directory, image, container or test data.
    if state["environment"] == "droplet":
        preflight(state)
    host_info = json.loads(target(state, ["docker", "info", "--format", "{{json .}}"]))
    state["platform"] = native_platform(host_info["Architecture"])
    reuse = previous is not None and previous["platform"] == state["platform"]
    if reuse:
        state["image"], state["image_id"] = previous["image"], previous["image_id"]
    else:
        print("Building the native application image (" + state["platform"] + ")...", flush=True)
        command(["docker", "build", "--platform", state["platform"], "--label",
                 "org.opencontainers.image.revision=" + state["source"]["commit"], "--label",
                 "io.mtogo.loadtest.source-tree=" + state["source"]["tree_sha256"],
                 "-t", state["image"], str(ROOT)], timeout=900, log=directory / "build.log")
        state["image_id"] = json.loads(command(["docker", "image", "inspect", state["image"]]))[0]["Id"]
    save_state(state)
    if state["environment"] == "local" or not reuse:
        preflight(state)
    if state["environment"] == "droplet":
        print("Uploading the native image for the same application commit and test configuration...", flush=True)
        target(state, ["mkdir", "-m", "700", state["remote_dir"]])
        target(state, ["mkdir", "-m", "700", state["remote_dir"] + "/source"])
        archive = directory / "source.tar"
        files = command(["git", "-C", str(ROOT), "ls-files", "-co", "--exclude-standard", "-z"]).split("\0")
        with tarfile.open(archive, "w") as stream:
            for name in sorted(set(filter(None, files))):
                if (ROOT / name).is_file():
                    stream.add(ROOT / name, arcname=name, recursive=False)
        with archive.open("rb") as stream:
            subprocess.run(ssh_args(state) + [state["ssh_target"], shlex.join(["tar", "-xf", "-", "-C", state["remote_dir"] + "/source"])],
                           stdin=stream, check=True, timeout=120)
        env = environment_file(state, remote=True)
        target(state, ["sh", "-c", "umask 077; cat > " + shlex.quote(state["remote_dir"] + "/private.env")],
               data=env.read_text())
        with (directory / "upload.log").open("w") as log:
            export = subprocess.Popen(["docker", "image", "save", state["image"]], stdout=subprocess.PIPE, stderr=log)
            try:
                subprocess.run(ssh_args(state) + [state["ssh_target"], "docker image load"], stdin=export.stdout, stdout=log,
                               stderr=log, check=True, timeout=300)
            finally:
                export.stdout.close()
                if export.wait() != 0:
                    raise RuntimeError("Application image export failed")
    environment_file(state)
    compose(state, "config", "--quiet")
    print("Starting only the disposable backend, address fixture and PostgreSQL...", flush=True)
    compose(state, "up", "-d", "--wait", "--wait-timeout", "240", timeout=300, log=directory / "prepare.log")
    owned(state, dataset=False)
    if sql(state, "SELECT count(*) FROM users;") != "0":
        raise ValueError("Refusing to seed a nonempty database")
    sql(state, "CREATE TABLE loadtest_dataset (run_id text PRIMARY KEY, created_at timestamptz NOT NULL DEFAULT now());"
              f"INSERT INTO loadtest_dataset(run_id) VALUES ('{state['run_id']}');")
    sql(state, seed_sql(state))
    identities, _, _ = fixtures(state["run_id"])
    save(directory / "fixtures.json", identities)
    owned(state)
    audit(state)
    state["status"] = "prepared"
    save_state(state)
    save(directory / "replay.json", {"commands": [
        "python3 scripts/loadtest.py prepare --environment local",
        f"python3 scripts/loadtest.py run --state {directory}/state.json --profile smoke",
        f"python3 scripts/loadtest.py run --state {directory}/state.json --profile full",
        f"python3 scripts/loadtest.py report --state {directory}/state.json",
        f"python3 scripts/loadtest.py clean --state {directory}/state.json",
    ]})
    print("Prepared: " + str(directory / "state.json"), flush=True)


@contextlib.contextmanager
def forwarding_process(argv, directory):
    """Verify capacity on this connection's sshd child before allowing traffic."""
    with (directory / "tunnel.log").open("a") as log:
        process = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=log, text=True)
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ)
                if not selector.select(timeout=30):
                    raise RuntimeError("Timed out preparing the exclusive test SSH session")
                line = process.stdout.readline()
            try:
                ready = json.loads(line)
            except ValueError as error:
                raise RuntimeError("Test SSH session did not confirm forwarding capacity; see tunnel.log") from error
            limit = ready.get("nofile")
            if ready.get("ready") is not True or not isinstance(limit, int) or (limit != -1 and limit < 16384):
                raise RuntimeError("Test SSH session has insufficient forwarding capacity")
            save(directory / "tunnel-session.json", ready)
            yield process
        finally:
            with contextlib.suppress(BrokenPipeError):
                process.stdin.close()
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=15)
            process.stdout.close()


@contextlib.contextmanager
def tunnel(state):
    if state["environment"] != "droplet":
        yield None
        return
    argv = ssh_args(state, multiplex=False) + ["-o", "ExitOnForwardFailure=yes", "-o", "ServerAliveInterval=15",
            "-o", "ServerAliveCountMax=2", "-T", "-L", "17070:127.0.0.1:17070",
            "-L", "19464:127.0.0.1:19464", state.get("ssh_target", HOST),
            "exec " + shlex.join(["python3", "-u", "-c", TUNNEL_BOOTSTRAP])]
    with forwarding_process(argv, state_directory(state)) as process:
        yield process


def http_json(url):
    with urllib.request.urlopen(url, timeout=15) as response:
        return json.load(response)


def wait_monitoring():
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        try:
            targets = http_json(PROM + "/api/v1/targets")["data"]["activeTargets"]
            grafana = http_json("http://127.0.0.1:13001/api/health")
            if len(targets) == 1 and targets[0]["health"] == "up" and grafana["database"] == "ok":
                time.sleep(16)  # Obtain another scrape before measuring.
                return
        except (OSError, ValueError, KeyError):
            pass
        time.sleep(2)
    raise RuntimeError("The isolated Prometheus target or Grafana is not healthy")


def runtime_environment(state):
    info = json.loads(target(state, ["docker", "info", "--format", "{{json .}}"]))
    client = json.loads(command(["docker", "info", "--format", "{{json .}}"]))
    image = inspect(state, "image", state["image"])
    generator = json.loads(command(["docker", "image", "inspect", K6_IMAGE]))[0]
    services = owned(state)
    client_executable = shutil.which(state.get("ssh_client", SSH[0]))
    if not client_executable:
        raise ValueError("Prepared SSH client executable is no longer available")
    client_path = Path(client_executable)
    client_version = subprocess.run([str(client_path), "-V"], capture_output=True, text=True, check=True)
    return {"environment": state["environment"], "run_id": state["run_id"], "source": state["source"],
            "ssh_client": {"path": str(client_path), "sha256": hashlib.sha256(client_path.read_bytes()).hexdigest(),
                           "version": (client_version.stdout + client_version.stderr).strip()},
            "preparation_checkout": state.get("preparation_checkout", state["source"]),
            "application_image": {"id": image["Id"], "repo_digests": image.get("RepoDigests"),
                                  "architecture": image["Architecture"], "os": image["Os"]},
            "docker_host": {k: info.get(k) for k in ("Architecture", "NCPU", "MemTotal", "ServerVersion", "OperatingSystem")},
            "generator_host": {k: client.get(k) for k in ("Architecture", "NCPU", "MemTotal", "ServerVersion", "OperatingSystem")},
            "emulated_backend": native_platform(info["Architecture"]).split("/")[-1] != image["Architecture"],
            "k6_image": K6_IMAGE,
            "k6_image_id": generator["Id"], "k6_repo_digests": generator.get("RepoDigests"),
            "k6_limits": {"memory_bytes": 3 * 1024**3, "cpus": 4},
            "java": target(state, ["docker", "exec", services["backend"]["Id"],
                                   "sh", "-c", "java -version 2>&1"]),
            "limits": {name: {"memory_bytes": c["HostConfig"]["Memory"], "nano_cpus": c["HostConfig"]["NanoCpus"],
                              "image": c["Image"]} for name, c in services.items()},
            "configuration": {"think_seconds": 1, "request_timeout_seconds": 30, "max_vus": 1000,
                              "address_dependency": "deterministic isolated nginx fixture", "platform": state["platform"]}}


def production_probe(state):
    if state["environment"] != "droplet":
        return True
    try:
        status = target(state, ["curl", "-sS", "--max-time", "3", "-o", "/dev/null", "-w", "%{http_code}",
                                "http://127.0.0.1:7070/"], timeout=10)
        return status == "200"
    except RuntimeError:
        return False


def prom_evidence(directory, result):
    metric = 'mtogo_http_request_duration_seconds'
    selector = '{job="mtogo-backend"}'
    queries = {
        "up": 'up{job="mtogo-backend"}',
        "rps": f"sum by (route,method) (rate({metric}_count{selector}[5m]))",
        "status_rps": f"sum by (route,method,status) (rate({metric}_count{selector}[5m]))",
        "bucket_rps": f"sum by (route,method,le) (rate({metric}_bucket{selector}[5m]))",
    }
    for p in (0.50, 0.95, 0.99):
        queries[f"p{int(p*100)}_seconds"] = (
            f"histogram_quantile({p},sum by (le,route,method) (rate({metric}_bucket{selector}[5m])))")
    evidence = []
    for window in result["rolling_5m"]:
        responses = {}
        for name, query in queries.items():
            url = PROM + "/api/v1/query?" + urllib.parse.urlencode({"query": query, "time": window["to"]})
            try:
                responses[name] = {"query": query, "response": http_json(url)}
            except (OSError, ValueError) as error:
                responses[name] = {"query": query, "error": str(error)}
        evidence.append({"phase": window["phase"], "from_utc": utc(window["from"]), "to_utc": utc(window["to"]),
                         "responses": responses})
    save(Path(directory) / "prometheus.json", evidence)


def make_report(state, profile=None):
    directory = state_directory(state)
    run = json.loads((directory / "run.json").read_text())
    samples = read_samples(directory / "samples.json.gz")
    result = summarize(samples, timestamp(run["ended_utc"]), profile or run["profile"])
    result.update(status=run["status"], stop_reason=run.get("stop_reason"))
    if (directory / "dataset.json").exists():
        result["dataset"] = json.loads((directory / "dataset.json").read_text())
    write_report(directory, state, result)
    return result


def run(args):
    state = load_state(args.state)
    directory = state_directory(state)
    if (directory / "run.json").exists():
        raise ValueError("This dataset already has a measured run; prepare a fresh dataset for each profile")
    if args.profile == "full" and not same_test_source(state["source"], source_info()):
        raise ValueError("Full measurements require a clean committed source matching the built image")
    owned(state)
    preflight(state, "preflight-run.json")
    environment_file(state)
    command(["docker", "pull", K6_IMAGE], timeout=180, log=directory / "k6-image.log")
    save(directory / "environment.json", runtime_environment(state))
    guard, previous, stop_reason = ResourceGuard(), None, None
    k6_name = state["project"] + "-k6"
    with tunnel(state) as forwarding:
        compose(state, "up", "-d", "--wait", monitoring=True, timeout=180, log=directory / "monitoring.log")
        wait_monitoring()
        owned(state)
        run_data = {"profile": args.profile, "started_utc": utc(), "status": "running"}
        save(directory / "run.json", run_data)
        argv = ["docker", "run", "--rm", "--init", "--name", k6_name, "--memory", "3g", "--cpus", "4",
                "--label", "io.mtogo.loadtest=118", "--label", "io.mtogo.loadtest.run=" + state["run_id"],
                "--user", f"{os.getuid()}:{os.getgid()}", "--add-host", "host.docker.internal:host-gateway",
                "-v", str(ROOT / "loadtest/journey.js") + ":/scripts/journey.js:ro",
                "-v", str(directory / "fixtures.json") + ":/data/fixtures.json:ro",
                "-v", str(directory) + ":/output",
                "-e", "LOADTEST_URL=http://host.docker.internal:17070", "-e", "LOADTEST_FIXTURES=/data/fixtures.json",
                "-e", "LOADTEST_PROFILE=" + args.profile, K6_IMAGE, "run", "--quiet",
                "--out", "json=/output/samples.json.gz", "/scripts/journey.js"]
        print(f"Starting {args.profile} workload; private evidence: {directory}", flush=True)
        start = time.monotonic()
        with (directory / "k6.log").open("w") as log, (directory / "resources.jsonl").open("w") as resources:
            process = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT)
            try:
                while process.poll() is None:
                    sample = host_sample(state)
                    sample.update(elapsed=time.monotonic() - start, at=utc())
                    containers = owned(state, dataset=False)
                    bad_container = any(c["State"].get("OOMKilled") or not c["State"]["Running"] for c in containers.values())
                    healthy = production_probe(state)
                    stats = target(state, ["docker", "stats", "--no-stream", "--format", "{{json .}}",
                                          *[c["Id"] for c in containers.values()]], timeout=20)
                    sample["containers"] = [json.loads(line) for line in stats.splitlines() if line]
                    try:
                        generator_stats = command(["docker", "stats", "--no-stream", "--format",
                                                   "{{json .}}", k6_name], timeout=15)
                        sample["generator"] = json.loads(generator_stats) if generator_stats else None
                    except (RuntimeError, ValueError):
                        sample["generator"] = {"unavailable": True, "k6_running": process.poll() is None}
                    sample["production_ok"] = healthy
                    resources.write(json.dumps(sample) + "\n")
                    resources.flush()
                    stop_reason = guard.observe(sample, previous, healthy, bad_container)
                    previous = sample
                    if forwarding and forwarding.poll() is not None:
                        stop_reason = "SSH tunnel was lost"
                    if stop_reason:
                        print("Stopping workload: " + stop_reason, flush=True)
                        command(["docker", "stop", "--signal", "SIGINT", "--timeout", "35", k6_name], timeout=45)
                        compose(state, "stop", "backend", "address", timeout=60)
                        break
                    time.sleep(5)
                process.wait(timeout=45)
            except BaseException as error:
                stop_reason = f"Collector interrupted or failed: {type(error).__name__}: {error}"
                with contextlib.suppress(Exception):
                    command(["docker", "stop", "--signal", "SIGINT", "--timeout", "35", k6_name], timeout=45)
                with contextlib.suppress(Exception):
                    compose(state, "stop", "backend", "address", timeout=60)
                if process.poll() is None:
                    process.wait(timeout=45)
        run_data.update(ended_utc=utc(), k6_exit_code=process.returncode, stop_reason=stop_reason,
                        status="aborted" if stop_reason else "completed" if process.returncode == 0 else "failed")
        save(directory / "run.json", run_data)
        state["status"] = run_data["status"]
        save_state(state)
        dataset = audit(state)
        time.sleep(16)  # Capture the last completed requests before historic queries.
        result = make_report(state)
        prom_evidence(directory, result)
        save(directory / "prometheus-targets.json", http_json(PROM + "/api/v1/targets"))
        with (directory / "backend.log").open("w") as stream:
            stream.write(compose(state, "logs", "--no-color", "--tail", "200", "backend"))
        if args.profile == "smoke" and (result["journeys"].get("journeys_completed") != 1
                or result["total_failed_requests"] or dataset["delivered"] != 1
                or dataset["wrong_bonus"] or dataset["inconsistent_deliveries"]):
            raise RuntimeError("Full-lifecycle smoke failed; see report.md and k6.log")
        if run_data["status"] != "completed":
            raise RuntimeError("Measurement did not complete: " + str(stop_reason or process.returncode))
        if args.profile == "full" and (result["max_vus"] < 1000 or result["raw_samples_truncated"]):
            raise RuntimeError("Measurement lacks complete 1000-VU/raw evidence")
    print("Report: " + str(directory / "report.md"), flush=True)


def clean(args):
    state = load_state(args.state)
    directory = state_directory(state)
    # All checks run before any deletion, including the database marker.
    owned(state)
    audit(state)
    ids = command(compose_args(state, "ps", "-aq", monitoring=True)).splitlines()
    for identity in ids:
        config = json.loads(command(["docker", "container", "inspect", identity]))[0]["Config"]
        labels = config.get("Labels") or {}
        if labels.get("io.mtogo.loadtest.run") != state["run_id"] \
                or labels.get("com.docker.compose.project") != state["project"] + "-metrics":
            raise ValueError("Refusing an unmanaged monitoring container")
    compose(state, "down", "--volumes", timeout=120, log=directory / "cleanup.log")
    compose(state, "down", "--volumes", monitoring=True,
            timeout=120, log=directory / "cleanup.log")
    if state["environment"] == "droplet":
        # Delete only the generated env/archive source beneath the validated run directory.
        target(state, ["rm", "-rf", "--", state["remote_dir"]])
    state["status"] = "cleaned"
    state["cleaned_utc"] = utc()
    save_state(state)
    print("Removed only the managed test containers/network/database; private evidence retained.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    preparation = commands.add_parser("prepare")
    preparation.add_argument("--environment", choices=("local", "droplet"), required=True)
    preparation.add_argument("--image-state", type=Path)
    execution = commands.add_parser("run")
    execution.add_argument("--state", type=Path, required=True)
    execution.add_argument("--profile", choices=("smoke", "full"), required=True)
    for name in ("report", "clean"):
        sub = commands.add_parser(name)
        sub.add_argument("--state", type=Path, required=True)
    observation = commands.add_parser("preflight")
    observation.add_argument("--environment", choices=("local", "droplet"), required=True)
    for sub in (preparation, observation):
        sub.add_argument("--ssh-target", default=HOST, help="Existing SSH user@host for the isolated droplet stack")
        sub.add_argument("--ssh-port", type=int, default=22)
        sub.add_argument("--ssh-client", default="ssh", help="SSH executable; stored in private state and recorded in evidence")
    args = parser.parse_args()
    try:
        with ssh_connections():
            if args.action == "prepare":
                prepare(args)
            elif args.action == "run":
                run(args)
            elif args.action == "report":
                state = load_state(args.state)
                make_report(state)
                print(state_directory(state) / "report.md")
            elif args.action == "clean":
                clean(args)
            else:
                state = new_state(args.environment, args.ssh_target, args.ssh_port, args.ssh_client)
                print(state_directory(state) / "state.json", flush=True)
                preflight(state)
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

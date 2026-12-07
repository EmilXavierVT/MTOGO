#!/usr/bin/env python3
"""Manual Mac SSH regression: 2,048 acknowledged, simultaneous loopback forwards.

Creates its own disposable local SSH fixture. Never connects to the droplet.
The system Mac client reproduces `poll: Invalid argument`; a capable client passes.
"""
import argparse
import asyncio
import contextlib
import hashlib
import json
from pathlib import Path
import secrets
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import loadtest

IMAGE = "python:3.12-alpine@sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89"
SERVER = """import asyncio
async def echo(r,w):
 try:
  w.write(await r.readexactly(1));await w.drain();await r.read()
 finally:w.close()
async def main():
 s=await asyncio.start_server(echo,'127.0.0.1',8080,backlog=4096)
 async with s:await s.serve_forever()
asyncio.run(main())
"""
START = """set -eu
apk add --no-cache openssh-server >/dev/null
ssh-keygen -A >/dev/null 2>&1
mkdir -m 700 -p /root/.ssh
cp /fixture.pub /root/.ssh/authorized_keys
chmod 600 /root/.ssh/authorized_keys
printf 'PermitRootLogin prohibit-password\\nPasswordAuthentication no\\nAllowTcpForwarding yes\\n' > /etc/ssh/sshd_config
(ulimit -S -n 1024; /usr/sbin/sshd)
exec python3 -c "$1"
"""


def command(args):
    return subprocess.check_output(args, text=True, stderr=subprocess.PIPE).strip()


@contextlib.contextmanager
def unprepared_process(argv, directory):
    with (directory / "tunnel.log").open("w") as log:
        process = subprocess.Popen(argv, stdout=log, stderr=log)
        try:
            yield process
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=15)


async def probe(client, directory, port, prepare_session):
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        forward = reservation.getsockname()[1]
    argv = [client, "-F", "/dev/null", "-p", str(port), "-i", str(directory / "key"),
            "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "-o", "UserKnownHostsFile=" + str(directory / "known_hosts"),
            "-o", "ControlMaster=no", "-o", "ControlPath=none", "-o", "ExitOnForwardFailure=yes",
            "-N", "-L", f"127.0.0.1:{forward}:127.0.0.1:8080", "root@127.0.0.1"]
    sockets = []
    async def connect():
        reader, writer = await asyncio.open_connection("127.0.0.1", forward)
        sockets.append(writer)
        writer.write(b"x")
        if await reader.readexactly(1) != b"x":
            raise RuntimeError("Forward returned incorrect content")
    start = time.monotonic()
    if prepare_session:
        argv.remove("-N")
        argv = argv[:-1] + ["-T", argv[-1], "exec " + shlex.join(["python3", "-u", "-c", loadtest.TUNNEL_BOOTSTRAP])]
    manager = loadtest.forwarding_process if prepare_session else unprepared_process
    with manager(argv, directory) as process:
        acknowledged, error = 0, None
        try:
            await asyncio.sleep(.5)
            for _ in range(32):
                results = await asyncio.wait_for(asyncio.gather(
                    *[connect() for _ in range(64)], return_exceptions=True), timeout=10)
                acknowledged += sum(not isinstance(item, BaseException) for item in results)
                if any(isinstance(item, BaseException) for item in results):
                    error = "A forwarded connection failed"
                    break
            await asyncio.sleep(.2)
            passed = acknowledged == 2048 and process.poll() is None
            result = {"passed": passed, "acknowledged_connections": acknowledged,
                      "required_connections": 2048, "ssh_exit": process.poll(), "error": error,
                      "seconds": round(time.monotonic() - start, 3)}
        finally:
            for writer in sockets:
                writer.close()
    result["tunnel_error"] = (directory / "tunnel.log").read_text().strip()
    if prepare_session:
        result["session"] = json.loads((directory / "tunnel-session.json").read_text())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", default="ssh")
    parser.add_argument("--prepare-session", action="store_true", help="Use the runner's verified per-session descriptor setup")
    args = parser.parse_args()
    client = shutil.which(args.client)
    if not client:
        parser.error("SSH executable not found")
    private = Path(__file__).resolve().parents[1] / ".loadtest"
    private.mkdir(mode=0o700, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="ssh-probe-", dir=private))
    nonce = secrets.token_hex(6)
    name = "mtogo118-ssh-probe-" + nonce
    identity = None
    try:
        command(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(directory / "key")])
        identity = command(["docker", "run", "--rm", "-d", "--name", name,
                            "--label", "io.mtogo.ssh-probe=" + nonce, "--memory", "512m", "--cpus", "1",
                            "-p", "127.0.0.1::22", "-v", str(directory / "key.pub") + ":/fixture.pub:ro",
                            IMAGE, "sh", "-c", START, "fixture", SERVER])
        info = json.loads(command(["docker", "inspect", identity]))[0]
        port = info["NetworkSettings"]["Ports"]["22/tcp"][0]["HostPort"]
        deadline = time.monotonic() + 90
        while True:
            try:
                key = command(["docker", "exec", identity, "cat", "/etc/ssh/ssh_host_ed25519_key.pub"])
                command(["docker", "exec", identity, "pgrep", "sshd"])
                break
            except subprocess.CalledProcessError:
                if time.monotonic() > deadline:
                    raise RuntimeError("Disposable SSH fixture failed to start")
                time.sleep(1)
        (directory / "known_hosts").write_text(f"[127.0.0.1]:{port} " + key + "\n")
        result = asyncio.run(probe(client, directory, int(port), args.prepare_session))
        version = subprocess.run([client, "-V"], capture_output=True, text=True, check=True)
        result.update(client_version=(version.stdout + version.stderr).strip(),
                      client_sha256=hashlib.sha256(Path(client).read_bytes()).hexdigest(), fixture_image=IMAGE)
        (directory / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
        print("Evidence:", directory / "result.json")
        return 0 if result["passed"] else 1
    finally:
        if identity:
            label = command(["docker", "inspect", "--format", '{{index .Config.Labels "io.mtogo.ssh-probe"}}', identity])
            if label != nonce:
                raise RuntimeError("Refusing cleanup of an unmanaged SSH fixture")
            command(["docker", "rm", "-f", identity])
        (directory / "key").unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())

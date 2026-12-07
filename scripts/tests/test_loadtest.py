import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import loadtest
from loadtest_report import aggregate, quantile, read_samples, summarize
from loadtest_support import (MIB, ResourceGuard, fixtures, preflight_reason,
                              validate_container, validate_state, validate_volume)


class ReportTests(unittest.TestCase):
    def row(self, at, ms, ok=True, **extra):
        return {"at": at, "ms": ms, "ok": str(ok).lower(), "http_ok": str(ok).lower(),
                "status": "200" if ok else "0", "error_kind": "none" if ok else "timeout",
                "method": "POST", "endpoint": "/api/customer/orders", **extra}

    def test_percentiles_are_computed_from_samples_and_errors_remain_visible(self):
        rows = [self.row(1, 10), self.row(2, 20), self.row(3, 30000, False)]
        result = aggregate(rows, 60)
        self.assertEqual(result["p50_ms"], 20)
        self.assertEqual(result["success_latency"]["p50_ms"], 15)
        self.assertEqual(result["rps"], 3 / 60)
        self.assertEqual(result["error_rate"], 1 / 3)
        self.assertEqual(result["error_kinds"], {"timeout": 1})
        self.assertTrue(result["tail_sample_warning"])
        self.assertIsNone(quantile([], 0.99))

    def test_http_200_with_wrong_body_is_a_failure(self):
        result = aggregate([self.row(1, 1, False, http_ok="true", status="200", error_kind="validation")], 1)
        self.assertEqual(result["errors"], 1)
        self.assertEqual(result["http_errors"], 0)
        self.assertEqual(result["successful_samples"], 0)
        self.assertIsNone(result["success_latency"]["p99_ms"])

    def test_rolling_window_is_rebuilt_from_raw_requests_across_levels(self):
        samples = {"anchor": 1000, "requests": [self.row(1100, 10), self.row(1190, 20),
                   self.row(1359, 100), self.row(1360, 999)], "concurrency": [{"at": 1250, "vus": 10}],
                   "counters": {"journeys_started": {"hold_1": 4}, "journeys_completed": {"hold_10": 2},
                                "journeys_incomplete": {"hold_1": 1}}, "truncated": False}
        result = summarize(samples, 1360, "full")
        window = next(w for w in result["rolling_5m"] if w["phase"] == "hold_10")
        self.assertEqual((window["from"], window["to"]), (1060, 1360))
        self.assertEqual(window["client"][0]["samples"], 3)
        self.assertEqual(window["client"][0]["p50_ms"], 20)
        self.assertFalse(window["entirely_in_hold"])
        self.assertEqual(result["unfinished_journeys"], 1)
        self.assertFalse(next(s for s in result["stages"] if s["phase"] == "hold_1000")["reached"])

    def test_json_reader_keeps_wall_time_and_request_failures(self):
        points = [
            {"type": "Point", "metric": "loadtest_start_ms", "data": {"value": 1000000}},
            {"type": "Point", "metric": "api_wall_ms", "data": {
                "time": "1970-01-01T00:16:41.123456789Z", "value": 30000,
                "tags": {"ok": "false", "status": "0", "endpoint": "/", "method": "GET"}}},
            {"type": "Point", "metric": "api_latency_ms", "data": {
                "time": "1970-01-01T00:16:41Z", "value": 0, "tags": {}}},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "samples.json.gz"
            with gzip.open(path, "wt") as stream:
                stream.write("\n".join(json.dumps(p) for p in points) + "\nINVALID\n")
            result = read_samples(path)
        self.assertEqual(result["requests"][0]["ms"], 30000)
        self.assertEqual(result["http_times"][0]["ms"], 0)
        self.assertEqual(result["anchor"], 1000)
        self.assertTrue(result["truncated"])

    def test_unstarted_workload_cannot_be_reported_as_success(self):
        with self.assertRaises(ValueError):
            summarize({"anchor": None}, 100, "full")


class GuardTests(unittest.TestCase):
    def sample(self, seconds, *, memory=1024, busy=20):
        return {"elapsed": seconds, "total": seconds * 100, "idle": seconds * (100 - busy),
                "available_bytes": memory * MIB}

    def test_preflight_observes_full_minute_and_both_limits(self):
        self.assertIsNone(preflight_reason([self.sample(0), self.sample(60)]))
        self.assertIsNotNone(preflight_reason([self.sample(0), self.sample(59)]))
        self.assertIsNotNone(preflight_reason([self.sample(0), self.sample(60, memory=895)]))
        self.assertIsNotNone(preflight_reason([self.sample(0), self.sample(60, busy=40)]))

    def test_unreachable_host_is_saved_as_blocked_without_starting_resources(self):
        state = {"environment": "droplet", "status": "new"}
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(loadtest, "state_directory", return_value=Path(directory)), \
                patch.object(loadtest, "host_sample", side_effect=RuntimeError("SSH refused")), \
                patch.object(loadtest, "save_state"), patch.object(loadtest, "compose") as compose:
            with self.assertRaises(RuntimeError):
                loadtest.preflight(state)
            result = json.loads((Path(directory) / "preflight.json").read_text())
            self.assertFalse(result["allowed"])
            self.assertIn("SSH refused", result["reason"])
            self.assertEqual(state["status"], "blocked")
            compose.assert_not_called()

    def test_memory_spike_recovers_but_sustained_low_memory_stops(self):
        guard = ResourceGuard()
        self.assertIsNone(guard.observe(self.sample(0, memory=255)))
        self.assertIsNone(guard.observe(self.sample(14, memory=255)))
        self.assertIsNone(guard.observe(self.sample(15, memory=300)))
        self.assertIsNone(guard.observe(self.sample(20, memory=255)))
        self.assertIn("RAM", guard.observe(self.sample(35, memory=255)))

    def test_sustained_cpu_and_failed_health_probes_stop(self):
        guard = ResourceGuard()
        prior = self.sample(0, busy=95)
        for seconds in (5, 15, 25):
            current = self.sample(seconds, busy=95)
            self.assertIsNone(guard.observe(current, prior))
            prior = current
        self.assertIn("CPU", guard.observe(self.sample(35, busy=95), prior))
        guard = ResourceGuard()
        self.assertIsNone(guard.observe(self.sample(0), production_ok=False))
        self.assertIsNone(guard.observe(self.sample(5), production_ok=False))
        self.assertIn("health", guard.observe(self.sample(10), production_ok=False))
        self.assertIn("OOM", ResourceGuard().observe(self.sample(0), oom=True))


class SshTests(unittest.TestCase):
    def test_forwarding_requires_capacity_handshake_and_closes_failed_children(self):
        for reply in ('not json', '{"ready":true,"nofile":1024}', '{"ready":true}'):
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory)
                script = "import os,sys;from pathlib import Path;Path(sys.argv[1]).write_text(str(os.getpid()));print(sys.argv[2],flush=True);sys.stdin.read()"
                with self.assertRaises(RuntimeError):
                    with loadtest.forwarding_process([sys.executable, "-u", "-c", script, str(path / "pid"), reply], path):
                        self.fail("Traffic must not start without verified capacity")
                pid = int((path / "pid").read_text())
                with self.assertRaises(ProcessLookupError):
                    loadtest.os.kill(pid, 0)

    def test_forwarding_records_session_capacity_and_has_a_bounded_lifetime(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            script = 'import sys;print(\'{"ready":true,"nofile":16384,"hard_nofile":1048576}\',flush=True);sys.stdin.read()'
            with loadtest.forwarding_process([sys.executable, "-u", "-c", script], path) as process:
                self.assertIsNone(process.poll())
                self.assertEqual(json.loads((path / "tunnel-session.json").read_text())["nofile"], 16384)
            self.assertIsNotNone(process.poll())

    def test_environment_records_ssh_identity_and_preserves_generator_host(self):
        state = {"environment": "local", "run_id": "abcdef123456", "source": {},
                 "image": "test", "platform": "linux/arm64"}
        image = {"Id": "sha256:test", "Architecture": "arm64", "Os": "linux"}
        service = {"Id": "test", "Image": "sha256:test", "HostConfig": {"Memory": 1, "NanoCpus": 1}}
        version = loadtest.subprocess.CompletedProcess([], 0, stdout="", stderr="OpenSSH_test")
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "ssh"
            binary.write_bytes(b"fixture executable")
            with patch.object(loadtest, "target", side_effect=['{"Architecture":"aarch64"}', "Java test"]), \
                    patch.object(loadtest, "command", side_effect=['{"Architecture":"aarch64","NCPU":8}', '[{"Id":"k6"}]']), \
                    patch.object(loadtest, "inspect", return_value=image), \
                    patch.object(loadtest, "owned", return_value={"backend": service}), \
                    patch.object(loadtest.shutil, "which", return_value=str(binary)), \
                    patch.object(loadtest.subprocess, "run", return_value=version):
                result = loadtest.runtime_environment(state)
            self.assertEqual(result["generator_host"]["NCPU"], 8)
            self.assertEqual(result["ssh_client"]["version"], "OpenSSH_test")
            self.assertEqual(len(result["ssh_client"]["sha256"]), 64)
            self.assertFalse(result["emulated_backend"])

    def test_selected_client_is_used_for_commands_and_forwarding(self):
        state = {"environment": "droplet", "ssh_client": "/private/test client/ssh"}
        with patch.object(loadtest, "command", return_value="ok") as command:
            loadtest.target(state, ["true"])
            self.assertEqual(command.call_args.args[0][0], state["ssh_client"])
            self.assertEqual(loadtest.ssh_args(state, multiplex=False)[0], state["ssh_client"])
            self.assertIn("StrictHostKeyChecking=yes", command.call_args.args[0])

    def test_remote_commands_share_a_private_connection_and_close_it_on_failure(self):
        state = {"environment": "droplet", "ssh_target": "root@128.199.42.25", "ssh_port": 22}
        with patch.object(loadtest, "command", return_value="dat2sem") as command:
            with self.assertRaisesRegex(RuntimeError, "probe failed"):
                with loadtest.ssh_connections():
                    loadtest.target(state, ["hostname"])
                    loadtest.target(state, ["true"])
                    calls = [call.args[0] for call in command.call_args_list]
                    paths = [next(arg.split("=", 1)[1] for arg in call if arg.startswith("ControlPath="))
                             for call in calls]
                    self.assertEqual(paths[0], paths[1])
                    directory = Path(paths[0]).parent
                    self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
                    self.assertLess(len(paths[0].encode()), 104)
                    raise RuntimeError("probe failed")
            self.assertFalse(directory.exists())
            self.assertIn("-O", command.call_args.args[0])
            self.assertIn("exit", command.call_args.args[0])

    def test_targets_and_ports_cannot_share_a_master_and_tunnel_has_own_lifetime(self):
        state = {"environment": "droplet", "ssh_target": "root@128.199.42.25", "ssh_port": 22}
        with patch.object(loadtest, "command", return_value=""):
            with loadtest.ssh_connections():
                variants = (state, {**state, "ssh_port": 2222}, {**state, "ssh_target": "jetty@128.199.42.25"},
                            {**state, "ssh_client": "/private/test client/ssh"})
                args = [loadtest.ssh_args(item) for item in variants]
                paths = [next(arg for arg in argv if arg.startswith("ControlPath=")) for argv in args]
                self.assertEqual(len(set(paths)), 4)
                tunnel = loadtest.ssh_args(state, multiplex=False)
                self.assertIn("ControlPath=none", tunnel)
                self.assertIn("ControlMaster=no", tunnel)
                self.assertIn("StrictHostKeyChecking=yes", tunnel)


class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.state = {"run_id": "abcdef123456", "environment": "local", "image_id": "sha256:test",
                      "project": "mtogo-loadtest-118-local-abcdef123456",
                      "remote_dir": "/var/tmp/mtogo-loadtest-118-local-abcdef123456"}
        self.project = self.state["project"]

    def container(self, service):
        labels = {"io.mtogo.loadtest": "118", "io.mtogo.loadtest.run": self.state["run_id"],
                  "com.docker.compose.project": self.project, "com.docker.compose.service": service}
        memory, cpu = {"backend": (384, 500000000), "db": (128, 250000000)}[service]
        return {"Image": self.state["image_id"], "Config": {"Labels": labels, "Env": [
            "DB_NAME=mtogo_loadtest", "DB_USERNAME=loadtest", "CONNECTION_STR=jdbc:postgresql://db:5432/",
            "MTOGO_ADDRESS_BASE_URL=http://address/", "POSTGRES_DB=mtogo_loadtest", "POSTGRES_USER=loadtest"]},
            "NetworkSettings": {"Networks": {self.project + "_default": {}}},
            "Mounts": [{"Type": "volume", "Name": self.project + "_data", "Destination": "/var/lib/postgresql/data"}],
            "HostConfig": {"Memory": memory * MIB, "MemorySwap": memory * MIB, "NanoCpus": cpu,
                           "PortBindings": {"7070/tcp": [{"HostIp": "127.0.0.1", "HostPort": "17070"}],
                                           "9464/tcp": [{"HostIp": "127.0.0.1", "HostPort": "19464"}]}}}

    def test_managed_backend_and_database_are_accepted(self):
        for service in ("backend", "db"):
            validate_container(self.container(service), self.state, service)

    def test_platform_follows_the_target_host_without_forcing_emulation(self):
        self.assertEqual(loadtest.native_platform("aarch64"), "linux/arm64")
        self.assertEqual(loadtest.native_platform("arm64"), "linux/arm64")
        self.assertEqual(loadtest.native_platform("x86_64"), "linux/amd64")
        self.assertEqual(loadtest.native_platform("amd64"), "linux/amd64")
        with self.assertRaises(ValueError):
            loadtest.native_platform("unknown")

    def test_evidence_only_commits_allow_reuse_but_code_drift_does_not(self):
        source = {"commit": "old", "tree_sha256": "old-tree", "application_sha256": "app",
                  "workload_sha256": "workload", "dirty": False}
        docs_only = {**source, "commit": "report-commit", "tree_sha256": "new-tree"}
        self.assertTrue(loadtest.same_test_source(source, docs_only))
        for change in ({"application_sha256": "changed"}, {"workload_sha256": "changed"}, {"dirty": True}):
            self.assertFalse(loadtest.same_test_source(source, {**docs_only, **change}))
        self.assertFalse(loadtest.same_test_source({"commit": "legacy"}, docs_only))
        self.assertFalse(loadtest.same_test_source({**source, "dirty": True}, docs_only))

    def test_ssh_settings_keep_strict_host_keys_and_reject_option_injection(self):
        state = {**self.state, "ssh_target": "root@128.199.42.25", "ssh_port": 2222}
        validate_state(state)
        argv = loadtest.ssh_args(state)
        self.assertIn("StrictHostKeyChecking=yes", argv)
        self.assertIn("HostKeyAlias=128.199.42.25", argv)
        self.assertEqual(argv[argv.index("-p") + 1], "2222")
        for bad in ({**state, "ssh_target": "-oProxyCommand=bad"}, {**state, "ssh_port": 0},
                    {**state, "ssh_client": "-oProxyCommand=bad"}):
            with self.assertRaises(ValueError):
                validate_state(bad)

    def test_production_projects_credentials_ports_and_networks_are_rejected(self):
        bad_state = {**self.state, "project": "mtogo"}
        with self.assertRaises(ValueError):
            validate_state(bad_state)
        for mutation in ("network", "database", "port", "owner", "image", "limits"):
            container = self.container("backend")
            if mutation == "network":
                container["NetworkSettings"]["Networks"]["deployment"] = {}
            elif mutation == "database":
                container["Config"]["Env"][0] = "DB_NAME=mtogo"
            elif mutation == "port":
                container["HostConfig"]["PortBindings"]["7070/tcp"][0]["HostIp"] = "0.0.0.0"
            elif mutation == "owner":
                container["Config"]["Labels"]["io.mtogo.loadtest.run"] = "other"
            elif mutation == "image":
                container["Image"] = "sha256:production"
            else:
                container["HostConfig"]["Memory"] = 0
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                validate_container(container, self.state, "backend")

    def test_foreign_volume_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_volume({"Name": "mtogo_postgres-data", "Labels": {}}, self.state)

    def test_dataset_has_unique_role_pairs_and_spreads_products(self):
        rows, owners, _ = fixtures(self.state["run_id"])
        self.assertEqual(len(rows), 1000)
        self.assertEqual(len({r["customer"]["id"] for r in rows}), 1000)
        self.assertEqual(len({r["courier"]["id"] for r in rows}), 1000)
        self.assertEqual(len(owners), 10)
        self.assertEqual(len({r["product"] for r in rows}), 150)
        self.assertTrue(all(r["customer"]["email"].endswith("@loadtest.invalid") for r in rows))

    def test_dataset_marker_failure_prevents_all_cleanup_commands(self):
        with patch.object(loadtest, "load_state", return_value=self.state), \
                patch.object(loadtest, "state_directory", return_value=Path("/tmp/unused")), \
                patch.object(loadtest, "owned", side_effect=ValueError("marker mismatch")), \
                patch.object(loadtest, "compose") as compose:
            with self.assertRaises(ValueError):
                loadtest.clean(type("Args", (), {"state": "unused"})())
            compose.assert_not_called()


if __name__ == "__main__":
    unittest.main()

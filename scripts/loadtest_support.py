"""Pure data, isolation and resource rules for the issue-118 runner."""
import datetime as dt
from pathlib import Path
import re
import uuid

MIB = 1024 * 1024
ADDRESS_ID = "11800000-0000-4000-8000-000000000001"
PASSWORD = "LoadtestOnly118!"
# Public disposable fixture password, bcrypt cost 12, compatible with jBCrypt.
PASSWORD_HASH = "$2a$12$DFCJLGD/RL9OPx2EIIORW.bG0QC/HMog0Ol1KfqM8pxl4JkFq5eKS"
PROFILE = [
    ("hold_1", 180, 1), ("ramp_10", 60, 10), ("hold_10", 120, 10),
    ("ramp_100", 60, 100), ("hold_100", 120, 100),
    ("ramp_500", 60, 500), ("hold_500", 120, 500),
    ("ramp_1000", 60, 1000), ("hold_1000", 360, 1000), ("ramp_down", 60, 0),
]
AUDIT_SQL = """
SELECT json_build_object(
 'run_id', (SELECT run_id FROM loadtest_dataset),
 'users', (SELECT count(*) FROM users),
 'customers', (SELECT count(*) FROM users WHERE role='CUSTOMER'),
 'couriers', (SELECT count(*) FROM users WHERE role='COURIER' AND dtype='Courier'),
 'owners', (SELECT count(*) FROM users WHERE role='RESTAURANT_OWNER'),
 'non_synthetic_users', (SELECT count(*) FROM users WHERE email IS NULL OR email NOT LIKE '%@loadtest.invalid'),
 'restaurants', (SELECT count(*) FROM restaurants),
 'products', (SELECT count(*) FROM products),
 'orders', (SELECT count(*) FROM orders),
 'order_states', (SELECT json_object_agg(status,n) FROM (SELECT status,count(*) n FROM orders GROUP BY status) s),
 'deliveries', (SELECT count(*) FROM deliveries),
 'delivered', (SELECT count(*) FROM deliveries WHERE status='DELIVERED'),
 'wrong_bonus', (SELECT count(*) FROM deliveries d JOIN orders o ON o.id=d.order_id
                 WHERE d.status='DELIVERED' AND d.earned_bonus IS DISTINCT FROM round(o.commission*0.20,2)),
 'inconsistent_deliveries', (SELECT count(*) FROM deliveries d JOIN orders o ON o.id=d.order_id
                  WHERE (d.status='DELIVERED' AND (o.status<>'DELIVERED' OR d.deliverytime IS NULL
                    OR d.pickuptime IS NULL OR d.claimedtime IS NULL))
                  OR d.pickuptime<d.claimedtime OR d.deliverytime<d.pickuptime),
 'non_synthetic_orders', (SELECT count(*) FROM orders WHERE delivery_address<>'Testvej 1, 9999 Testby')
);
"""


def utc(timestamp=None):
    value = dt.datetime.now(dt.timezone.utc) if timestamp is None else dt.datetime.fromtimestamp(timestamp, dt.timezone.utc)
    return value.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def validate_state(state):
    run_id = state.get("run_id", "")
    environment = state.get("environment")
    if not re.fullmatch(r"[a-f0-9]{12}", run_id) or environment not in {"local", "droplet"}:
        raise ValueError("Invalid managed load-test state")
    expected = f"mtogo-loadtest-118-{environment}-{run_id}"
    if state.get("project") != expected:
        raise ValueError("Refusing an unmanaged Docker project")
    if state.get("remote_dir") != f"/var/tmp/{expected}":
        raise ValueError("Refusing an unmanaged remote directory")
    if "ssh_target" in state and not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*", state["ssh_target"]):
        raise ValueError("SSH target must be an existing user@host")
    if not isinstance(state.get("ssh_port", 22), int) or not 1 <= state.get("ssh_port", 22) <= 65535:
        raise ValueError("Invalid SSH port")
    if "ssh_client" in state and (not isinstance(state["ssh_client"], str)
                                  or not Path(state["ssh_client"]).is_absolute()):
        raise ValueError("SSH client must be an absolute executable path")
    return expected


def validate_container(container, state, service):
    project = validate_state(state)
    config = container["Config"]
    labels = config.get("Labels") or {}
    expected = {"io.mtogo.loadtest": "118", "io.mtogo.loadtest.run": state["run_id"],
                "com.docker.compose.project": project, "com.docker.compose.service": service}
    if any(labels.get(k) != v for k, v in expected.items()):
        raise ValueError("Refusing a container without matching issue/run/project/service ownership")
    if set(container["NetworkSettings"]["Networks"]) != {project + "_default"}:
        raise ValueError("Test container is attached to an unexpected network")
    memory_mib, nano_cpus = {"backend": (384, 500000000), "db": (128, 250000000),
                             "address": (32, 100000000)}[service]
    limits = container["HostConfig"]
    if limits.get("Memory") != memory_mib * MIB or limits.get("MemorySwap") != memory_mib * MIB \
            or limits.get("NanoCpus") != nano_cpus:
        raise ValueError("Managed test resource limits differ from the agreed caps")
    env = dict(item.split("=", 1) for item in config.get("Env", []) if "=" in item)
    if service == "db":
        if env.get("POSTGRES_DB") != "mtogo_loadtest" or env.get("POSTGRES_USER") != "loadtest":
            raise ValueError("Refusing a non-test database")
        if not any(m.get("Type") == "volume" and m.get("Name") == project + "_data"
                   and m.get("Destination") == "/var/lib/postgresql/data" for m in container["Mounts"]):
            raise ValueError("Refusing an unexpected database volume")
    if service == "backend":
        if any(env.get(k) != v for k, v in {
            "DB_NAME": "mtogo_loadtest", "DB_USERNAME": "loadtest",
            "CONNECTION_STR": "jdbc:postgresql://db:5432/",
            "MTOGO_ADDRESS_BASE_URL": "http://address/",
        }.items()):
            raise ValueError("Backend is not configured for the isolated fixtures")
        if container["Image"] != state["image_id"]:
            raise ValueError("Backend image differs from the prepared image")
        ports = container["HostConfig"].get("PortBindings") or {}
        expected_ports = {"7070/tcp": "17070", "9464/tcp": "19464"}
        if set(ports) != set(expected_ports):
            raise ValueError("Unexpected published test ports")
        for port, host_port in expected_ports.items():
            if ports[port] != [{"HostIp": "127.0.0.1", "HostPort": host_port}]:
                raise ValueError("Test ports must use their reserved loopback bindings")


def validate_volume(volume, state):
    project = validate_state(state)
    labels = volume.get("Labels") or {}
    if volume.get("Name") != project + "_data" or labels.get("io.mtogo.loadtest") != "118" \
            or labels.get("io.mtogo.loadtest.run") != state["run_id"] \
            or labels.get("com.docker.compose.project") != project:
        raise ValueError("Refusing an unmanaged database volume")


def fixtures(run_id, users=1000):
    if not re.fullmatch(r"[a-f0-9]{12}", run_id) or not 1 <= users <= 1000:
        raise ValueError("Invalid synthetic dataset")
    def identity(kind, index):
        return {"id": str(uuid.uuid5(uuid.NAMESPACE_URL, f"mtogo-loadtest:{run_id}:{kind}:{index}")),
                "email": f"{kind}-{index}@loadtest.invalid"}
    owners = [identity("owner", i) for i in range(10)]
    rows = []
    for i in range(users):
        restaurant = i % 10
        rows.append({"customer": identity("customer", i), "courier": identity("courier", i),
                     "owner": owners[restaurant], "password": PASSWORD,
                     "restaurant": identity("restaurant", restaurant)["id"],
                     "product": identity("product", restaurant * 15 + (i // 10) % 15)["id"],
                     "addressId": ADDRESS_ID})
    return rows, owners, identity


def seed_sql(state):
    rows, owners, identity = fixtures(state["run_id"])
    def quote(value):
        return "'" + str(value).replace("'", "''") + "'"
    def insert(table, columns, values):
        return f"INSERT INTO {table} ({columns}) VALUES\n" + ",\n".join(
            "(" + ",".join(quote(v) for v in row) + ")" for row in values) + ";\n"
    accounts = [(a, "User", "RESTAURANT_OWNER") for a in owners]
    accounts += [(r["customer"], "Customer", "CUSTOMER") for r in rows]
    accounts += [(r["courier"], "Courier", "COURIER") for r in rows]
    sql = "BEGIN;\n"
    sql += insert("users", "id,dtype,name,email,passwordhash,role,createdat",
                  [(a["id"], dtype, role + " synthetic", a["email"], PASSWORD_HASH, role, utc())
                   for a, dtype, role in accounts])
    sql += insert("restaurants", "id,name,address,owner_id",
                  [(identity("restaurant", i)["id"], f"Synthetic restaurant {i}", "Testvej 1, 9999 Testby", owners[i]["id"])
                   for i in range(10)])
    sql += insert("menues", "id,name,restaurant_id",
                  [(identity("menu", i)["id"], f"Synthetic menu {i}", identity("restaurant", i // 3)["id"])
                   for i in range(30)])
    sql += insert("products", "id,name,price,available,menu_id",
                  [(identity("product", i)["id"], f"Synthetic product {i}", "100.00", "true", identity("menu", i // 5)["id"])
                   for i in range(150)])
    return sql + "COMMIT;\n"


def parse_host_sample(output):
    lines = output.strip().splitlines()
    ticks = [int(x) for x in lines[0].split()[1:9]]
    return {"total": sum(ticks), "idle": ticks[3] + ticks[4], "available_bytes": int(lines[1]) * 1024}


def cpu_busy(previous, current):
    total = current["total"] - previous["total"]
    return 100 * (1 - (current["idle"] - previous["idle"]) / total) if total > 0 else None


def preflight_reason(samples):
    if len(samples) < 2 or samples[-1]["elapsed"] - samples[0]["elapsed"] < 60:
        return "Insufficient sixty-second host observation"
    if min(s["available_bytes"] for s in samples) < 896 * MIB:
        return "Available host RAM is below 896 MiB"
    busy = cpu_busy(samples[0], samples[-1])
    if busy is None or busy >= 40:
        return "Average host CPU is not below 40 percent"
    return None


class ResourceGuard:
    def __init__(self):
        self.low_memory_since = None
        self.high_cpu_since = None
        self.failed_probes = 0

    def observe(self, sample, previous=None, production_ok=True, oom=False):
        if oom:
            return "A managed test container was OOM-killed or stopped"
        now = sample["elapsed"]
        low_memory = sample["available_bytes"] < 256 * MIB
        self.low_memory_since = (self.low_memory_since if self.low_memory_since is not None else now) if low_memory else None
        busy = cpu_busy(previous, sample) if previous else None
        high_cpu = busy is not None and busy > 90
        self.high_cpu_since = (self.high_cpu_since if self.high_cpu_since is not None else now) if high_cpu else None
        self.failed_probes = 0 if production_ok else self.failed_probes + 1
        if self.low_memory_since is not None and now - self.low_memory_since >= 15:
            return "Available host RAM remained below 256 MiB for fifteen seconds"
        if self.high_cpu_since is not None and now - self.high_cpu_since >= 30:
            return "Host CPU remained above 90 percent for thirty seconds"
        if self.failed_probes >= 3:
            return "Three consecutive production health probes failed"
        return None

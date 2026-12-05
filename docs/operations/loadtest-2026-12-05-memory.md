# Shared droplet memory audit — 5 December 2026

For [MTOGO #118](https://github.com/EmilXavierVT/MTOGO/issues/118), the user asked whether enough RAM could be freed for the isolated load test without affecting production. **No sufficiently large unused allocation was found. No production service was stopped, restarted, reconfigured or forced to collect memory.** The load run remains pending.

The host was verified as `dat2sem`. A snapshot at **2026-12-05T20:50:36.801362Z** showed **1,963.57 MiB physical RAM**, **688.69 MiB available**, and **397.37 MiB swap used**. The agreed 896 MiB start condition was short by **207.31 MiB**. A final full-minute preflight, saved at **20:53:56.961Z**, collected 13 samples spanning 61.73 seconds: **676.29–689.93 MiB available**, average CPU **4.06%**, and a RAM-only rejection. SSH connection reuse worked throughout.

## Where memory is resident

These are approximate resident **PSS** values from `/proc/*/smaps_rollup`; container rows aggregate their processes. PSS divides shared resident pages among processes. It includes file-backed pages, so the numbers cannot be added to the filesystem cache or interpreted as guaranteed additional available RAM after stopping a process. Collection was sequential, rather than one atomic snapshot.

| Consumer | Resident PSS MiB | Status |
|---|---:|---|
| Grafana and its backend plugins | 223.63 | Live production monitoring |
| Morgendagens backend | 212.07 | Running, healthy |
| MTOGO backend | 164.20 | Running, healthy |
| Remote Codex app server | 155.04 | Active remote connections |
| GEÅ backend | 117.25 | Running; health endpoint 200 |
| MTOGO frontend | 75.41 | Running, healthy |
| Docker daemon | 62.81 | Supports the running containers |
| systemd journal | 33.40 | Host logging; mostly file-backed |
| Prometheus | 29.64 | Live production monitoring |
| PostgreSQL processes | 29.12 | Shared production database, healthy |
| Caddy | 19.50 | Production routing |

The remaining host processes include container shims, SSH, system services and the collector. No abandoned load-test stack, build JVM or other large inactive test process was found. None of the eleven containers had the load-test management label. SupaAPI was already in `created` state with PID 0 and zero cgroup memory, so deleting its stopped container would not free RAM. The running game service used only about 3.45 MiB PSS.

The Codex app server's follow-up measurement split its roughly 154 MiB PSS into **47.27 MiB anonymous** and **107.14 MiB file-backed** memory. It had two established TCP connections and three connected Unix sockets. It is not a stale, unused process. Closing it would interrupt remote Codex work, and its headline footprint is already smaller than the observed shortfall.

## Reclaim assessment

The snapshot included about 692 MiB file cache and 65 MiB reclaimable slab. Linux's `MemAvailable` estimate already considers reclaimable cache and slab, while reserving memory needed for the kernel and useful caching. Those amounts are not an extra pool that can simply be added to the available number. [Linux memory accounting](https://docs.kernel.org/filesystems/proc.html#meminfo) documents that distinction.

Forcing `drop_caches` would discard useful production cache and can introduce CPU and I/O work as it is rebuilt. It was not used. Removing Docker images, package caches or stopped containers primarily frees disk space, rather than the missing live RAM. No disk cleanup, swap changes, forced JVM collection, heap-limit reduction or monitoring shutdown was performed. [Kernel guidance on cache dropping](https://docs.kernel.org/admin-guide/sysctl/vm.html#drop-caches) explains the performance consequences.

The substantial remaining allocations belong to running services or active tooling. Stopping Grafana or changing Java heaps would change production behavior or observability, and the resident totals do not guarantee an equivalent increase in `MemAvailable`. Such changes were not treated as harmless cleanup.

For the strict requirement to leave this production host running as it is, a separate test host is the clean capacity alternative; it would be a change to the agreed shared-host plan. More RAM on the current host is another option during planned maintenance: DigitalOcean resizing requires powering down the droplet. Neither provisioning nor resizing was performed. [DigitalOcean resize documentation](https://docs.digitalocean.com/products/droplets/how-to/resize/) describes that downtime requirement.

## Verification and remaining work

Published ports were read from the live containers before the final health checks. MTOGO API, MTOGO frontend, Morgendagens, GEÅ and Grafana returned HTTP 200. Every container retained its status, start time and restart count across the audit. No test resources or measured load traffic were created. The memory gate and service resource limits remain unchanged; the [SSH correction](loadtest-2026-12-05-droplet-preflight.md#ssh-diagnosis-and-runner-correction) remains in place.

The snapshot contains no full process command lines, environment dumps, database credentials or JWTs. Only numeric JVM memory flags were retained. No app or runner source changed during this audit. #118 remains open and In progress; paired measurements and final Takt delivery still await sufficient headroom.

`./scripts/check.sh quick` passed: 72 Python tests and 148 JUnit tests, with 21 existing skips and no failures. Evidence hashes, the calculated shortfall, the full-minute rejection, unchanged container state and the verified health results were checked. The temporary collector was removed; sanitized evidence is retained below.

Evidence: [host/cgroup/process snapshot](loadtest-2026-12-05-memory/snapshot.json), [summary and shortfall](loadtest-2026-12-05-memory/summary.json), [Codex memory split and activity](loadtest-2026-12-05-memory/codex.json), [health and unchanged-container verification](loadtest-2026-12-05-memory/verification.json), [final full-minute preflight](loadtest-2026-12-05-memory/preflight.json), [hash manifest](loadtest-2026-12-05-memory/manifest.json).

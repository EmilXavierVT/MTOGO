# Droplet retry — 5 December 2026

For [MTOGO #118](https://github.com/EmilXavierVT/MTOGO/issues/118), the user authorized another attempt after the [local investigation](loadtest-2026-12-04-diagnosis.md). **No measured traffic started.** The initial attempts below failed between SSH samples. Follow-up identified the runner's frequent new connections hitting the existing firewall limit. Connection reuse fixes that failure; the full-minute observation now completes, while available RAM remains below the required start condition.

The issue branch was clean, `gh workon -i 118` resumed the existing In progress interval, and `gh flow time --issue 118` confirmed its recorded start. `TAKT_ENABLED` remains `true`. The application and workload fingerprints matched the original local preparation, so this attempt targeted the same application commit, `d02680c287cd50cb5583db0cda23376c73d9bf49`. The diagnosed login behavior has not been changed.

## Observations

| Check | Result |
|---|---|
| SSH destination | Existing `root@128.199.42.25:22`, strict known-host verification |
| Available memory in runner samples | **682.09–685.47 MiB**; required minimum **896 MiB** |
| Independent successful host read | x86_64, 2 CPUs, 1,963 MiB physical RAM; rounded available RAM 686 MiB |
| Swap in that host read | 1,023 MiB total, 512 MiB used |
| Production health probe | HTTP 200 |
| First attempt | Three host samples, then SSH connection refused |
| Second attempt | SSH connection refused before the first sample |
| Full 60-second CPU/headroom observation | Not completed; no CPU acceptance result |
| Image build/upload, test resources and traffic | Not reached |

The first attempt recorded samples at **2026-12-05T20:05:31.680Z**, **20:05:37.463Z** and **20:05:43.258Z**, then saved the failed preflight at **20:05:48.390Z**. The second attempt's exact UTC timestamps are retained in the evidence below. A successful individual SSH read does not establish a stable tunnel for the measurement. The memory observations also fall below the required start condition independently of the connection failure. Swap does not count toward the available-memory requirement.

The attempts used:

```sh
python3 scripts/loadtest.py prepare --environment droplet \
  --image-state .loadtest/local-df2644ab2d98/state.json
python3 scripts/loadtest.py preflight --environment droplet
```

Preparation checks the droplet before building/uploading an image or creating its remote directory, network, containers and database. Both attempts stopped there. Only ignored local state and preflight evidence were created; no remote cleanup is required. No production service configuration or resource allocation was changed.

## Pending work

The droplet still needs at least 896 MiB available RAM throughout the full preflight. Once it passes, preparation, a complete-journey smoke test on a fresh isolated dataset, the manual full profile, monitoring evidence and guarded cleanup remain pending. A smoke dataset must be cleaned before preparing the full-run dataset. There are no new latency, request-failure, journey or Grafana measurements to report from these attempts.

Issue #118 remains open and In progress. `gh deliver`/Ready is pending because the agreed delivery condition requires measured evidence from both environments. These rejected preflights are evidence of the guard operating, not a completed droplet load test.

`./scripts/check.sh quick` passed after recording the attempts: 70 Python tests and 145 JUnit tests, with 21 existing skips and no failures. Evidence hashes, secret-field exclusion and the distinction between rejected preparation and measured traffic were checked. No application or workload code changed during this retry; the existing full verification and monitoring evidence is documented with the earlier local run.

Evidence: [both attempts and exact UTC observations](loadtest-2026-12-05-droplet-preflight/attempts.json), [summary](loadtest-2026-12-05-droplet-preflight/summary.json), [hash manifest](loadtest-2026-12-05-droplet-preflight/manifest.json). Credentials, JWTs, fixtures and private state are excluded. The observations above were collected during this retry.

## SSH diagnosis and runner correction

The user reported that SSH worked in both Terminal and Codex. The same runner arguments also connected successfully and confirmed hostname `dat2sem`. Effective client settings selected the same IP, root user and port 22 as a plain root SSH command, with no proxy. The important difference is connection lifetime: an interactive session stays connected, whereas the old runner opened a new TCP connection for every host sample, Docker query and health probe.

Read-only inspection found UFW active with `22/tcp LIMIT`. Its installed rule uses `--seconds 30 --hitcount 6` for new connections and rejects matches through `ufw-user-limit` with `icmp-port-unreachable`. This explains connection-refused errors alongside healthy existing sessions. SSH authentication was working; the runner's connection pattern triggered the firewall. The firewall was not changed.

The runner now shares an OpenSSH control connection per destination and port within each invocation. The socket lives in an automatically created mode-0700 directory under `/tmp`, avoiding macOS socket-path limits. Strict known-host checking and noninteractive key authentication are preserved. Cleanup closes only the runner's masters and removes its socket directory, including when a command fails. There are no added write retries. The API/metrics tunnel explicitly uses its own nonmultiplexed process so its existing liveness checks, forwarding lifetime and termination remain meaningful.

Live verification ran **2026-12-05T20:36:22.339Z–2026-12-05T20:37:28.624Z**:

- 13 successful identity checks and 13 successful host samples over a 63.65-second sample span. All identity checks reported `dat2sem` and the same hashed `SSH_CONNECTION` value, proving reuse of one TCP connection for command traffic.
- The separate API/metrics tunnel remained alive inside its context and exited on cleanup. A simultaneous remote command still used the original shared command connection.
- All runner control sockets/directories were removed. No remote test stack or measured API traffic was created.
- Available RAM **687.53–712.17 MiB** and average CPU **4.69%** over the complete sample interval. The preflight rejected **RAM below 896 MiB**, with no SSH error.

Two automated tests cover private connection lifetime/cleanup on failure, destination and port isolation, strict host keys and the tunnel's separate lifetime. The full-minute live test exercises actual SSH and the firewall boundary, which the unit tests cannot reproduce. The branch was rebased onto current `origin/main` before this runner correction; no login behavior or resource cap was changed. A fresh local preparation and paired full measurements are required for the next measurement version, because source/workload fingerprint checks remain strict. Earlier local performance evidence remains pinned to its recorded application commit.

Post-fix `./scripts/check.sh quick` passed: **72 Python tests and 148 JUnit tests**, with 21 existing skips and no failures. The additional Java tests came from the upstream admin-order change included by the rebase.

A second check through the unmodified CLI command `python3 scripts/loadtest.py preflight --environment droplet` also completed its full observation: 13 samples spanning 61.91 seconds, **671.91–696.67 MiB** available RAM and **4.07%** average CPU. It returned the expected RAM-only rejection. This checks the command entry point's connection scope as well as the instrumented helper test. [CLI observations](loadtest-2026-12-05-droplet-preflight/ssh-cli-preflight.json) retain the exact UTC window.

The follow-up [memory audit](loadtest-2026-12-05-memory.md) identifies the live RAM consumers and finds no sufficiently large unused allocation that could be reclaimed while leaving production unchanged. Health checks passed; no production services or resource settings were changed.

Evidence: [firewall rules](loadtest-2026-12-05-droplet-preflight/ssh-firewall.txt), [connection/tunnel/cleanup checks](loadtest-2026-12-05-droplet-preflight/ssh-connectivity.json), [full-minute samples](loadtest-2026-12-05-droplet-preflight/ssh-preflight.json), [post-fix status](loadtest-2026-12-05-droplet-preflight/ssh-fix-status.json). Raw connection source addresses and source ports are replaced with a hash.

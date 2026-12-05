# Droplet retry — 5 December 2026

For [MTOGO #118](https://github.com/EmilXavierVT/MTOGO/issues/118), the user authorized another attempt after the [local investigation](loadtest-2026-12-04-diagnosis.md). **No measured traffic started.** The agreed preflight still rejected the shared droplet.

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

The droplet still needs at least 896 MiB available RAM throughout the full preflight and reliable SSH connectivity. Once it passes, preparation, a complete-journey smoke test on a fresh isolated dataset, the manual full profile, monitoring evidence and guarded cleanup remain pending. A smoke dataset must be cleaned before preparing the full-run dataset. There are no new latency, request-failure, journey or Grafana measurements to report from these attempts.

Issue #118 remains open and In progress. `gh deliver`/Ready is pending because the agreed delivery condition requires measured evidence from both environments. These rejected preflights are evidence of the guard operating, not a completed droplet load test.

`./scripts/check.sh quick` passed after recording the attempts: 70 Python tests and 145 JUnit tests, with 21 existing skips and no failures. Evidence hashes, secret-field exclusion and the distinction between rejected preparation and measured traffic were checked. No application or workload code changed during this retry; the existing full verification and monitoring evidence is documented with the earlier local run.

Evidence: [both attempts and exact UTC observations](loadtest-2026-12-05-droplet-preflight/attempts.json), [summary](loadtest-2026-12-05-droplet-preflight/summary.json), [hash manifest](loadtest-2026-12-05-droplet-preflight/manifest.json). Credentials, JWTs, fixtures and private state are excluded. The observations above were collected during this retry.

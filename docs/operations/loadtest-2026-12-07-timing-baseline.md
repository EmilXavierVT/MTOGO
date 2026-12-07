# Isolated lifecycle load tests — 7 December 2026

Issue: [MTOGO #118](https://github.com/EmilXavierVT/MTOGO/issues/118).

The droplet completed the configured profile, including the six-minute hold at **1,000 VUs**: **19,471 requests, 17,448 failures (89.61%)**, 97 client-confirmed journeys and 98 delivered orders in PostgreSQL. All 111 collected MTOGO production probes were healthy. Morgendagens, GEÅ and server Grafana were restored and returned HTTP 200 after cleanup, at **19:23:13 UTC**. Server Prometheus remained running.

**Timing correction pending:** this historical workload added an extra second when a failed journey or observation restarted. The strict one-second cadence has been corrected and tested; fresh local and remote profiles will replace this result as the final paired comparison.

<!-- LOCAL_RESULT -->
**The matching local measurement was stopped at 500 VUs after the extra failed-journey pause was identified: 4,046 requests, 1,951 failures. Strict cadence was fixed and regression-tested; both fresh measurements and final Takt delivery remain pending.** Earlier local results from 3 December use a different measured commit and are retained as historical evidence.
<!-- /LOCAL_RESULT -->

## Workload, versions and resources

Both preparations use application/workload commit `16dea75a9272ff0576c940b20ac50054cbd3a5dd`. Application fingerprint: `f668cc14f2381228b30a92391a7913cfe8b7999e65a1ccdbc321131b6c2e5c91`. The complete fingerprints, native image IDs, pulled-image manifest digests, hardware and versions are in [image provenance](loadtest-2026-12-07/image-provenance-before-cadence.json) and each environment.json. Built application images have local SHA256 image IDs; they were not published to a registry for these measurements.

- Mac: Apple M4 Max, 14 CPUs, 36 GiB physical RAM; Docker Desktop 28.4.0 exposes 14 CPUs and 8,217,473,024 bytes to its Linux VM. Local backend execution is native ARM64.
- Droplet: Ubuntu 22.04.5 LTS, x86-64, two vCPUs, 2,058,948,608 bytes RAM, Docker 28.5.1. Backend execution is native AMD64. AMD64 build layers were built or reused from a cross-platform build on the ARM64 Mac; emulation was confined to build preparation, outside measured traffic.
- Both use Temurin **17.0.21.1+2**, PostgreSQL **17.12** from the same multiarch manifest, nginx **1.28.0-alpine**, k6 **2.4.0**, Prometheus **3.16.0** and Grafana **13.3.2**. The address-fixture manifest is also identical across native architectures. Earlier smoke runs are identified separately below.
- Backend/database/address fixture: **0.5/0.25/0.1 CPU**, **384/128/32 MiB RAM+swap**. The JVM uses MaxRAMPercentage=50. k6 runs on the Mac with a four-CPU/3-GiB cap; dedicated monitoring also runs on the Mac.
- Each fresh dataset has 1,000 customers, 1,000 couriers, ten owners, ten restaurants, **30 verified menus** and 150 products. Each VU controls its own customer/courier pair and one of the ten shared owner accounts. **1,000 VUs coordinate 2,010 unique accounts**. Completed journeys may place repeated orders.
- Journeys perform real login, restaurant/menu browsing, address search against the deterministic fixture, checkout, history/confirmation, owner acceptance/preparation and courier claim/pickup/delivery. Sessions are reused, responses are validated, and final delivery state/bonuses are audited. Failed mutations are not automatically retried; ambiguous lanes switch to observation.
- This historical workload paused one second after every request and an additional second after a failed journey or failed observation; it therefore did not meet the strict one-second cadence at failure boundaries. The replacement workload removes that extra delay. Request deadline: 30 seconds. The closed workload waits for responses, so slower responses reduce throughput. Re-authentication and failed-journey observation change the traffic mix under overload. Requests/s is distinct from completed orders/s. No latency acceptance threshold is imposed.

The manual profile is 1 VU for 3m; 1m ramp + 2m hold at 10, 100 and 500; 1m ramp + 6m hold at 1,000; 1m ramp to zero; then up to 30s to drain. Preparation and monitoring startup are outside measured time. The remote workload window was **19:01:04.860–19:21:38.769 UTC**, 1,233.909s including drain and collector completion.

## Remote measurements

Individual wall times include connection/SSH overhead. Failures are included in the overall distribution; successful-request latency remains separate. These are sample quantiles, not averages of endpoint percentiles. Full endpoint/method/ramp/hold statistics are in [endpoints.csv](loadtest-2026-12-07/remote-extra-pause/endpoints.csv).

| VU target | Samples | p50 ms | p95 ms | p99 ms | RPS | Failed % | Successful p95 ms |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 160 | 61.00 | 289.30 | 1135.23 | 0.89 | 0.00 | 289.30 |
| 10 | 1126 | 53.00 | 101.00 | 152.50 | 9.38 | 0.00 | 101.00 |
| 100 | 837 | 20080.00 | 27818.00 | 29827.84 | 6.97 | 77.66 | 28494.50 |
| 500 | 1934 | 30002.00 | 30007.00 | 30010.00 | 16.12 | 98.81 | 29945.20 |
| 1000 | 11258 | 30002.00 | 30008.00 | 30010.00 | 31.27 | 100.00 | — |

The 1- and 10-VU holds had no failed requests. The 1,000-VU hold had **11,258 failures out of 11,258 requests**; successful latency is undefined there. Values near 30s reflect the configured client deadline and censor the slow tail; they are not maximum server response times.

Overall HTTP statuses: `200:1722, 201:204, 204:97, 401:660, 500:851, no response:15937`. Failure classes: **1,511 HTTP failures, 15,934 timeouts, three other transport failures and zero content-validation failures**. Raw k6 samples are complete. All 19,471 normalized request rows are preserved in [requests.csv.gz](loadtest-2026-12-07/remote-extra-pause/requests.csv.gz), with UTC completion time, method, endpoint, level, wall time, status and validation outcome.

Journey accounting: 16,851 started, 16,713 incomplete, 97 fully client-confirmed and **41 unfinished** when execution ended. Seven lanes were quarantined after failed mutations. The final frozen database has 104 orders: 98 DELIVERED, two READY_FOR_DELIVERY, two ACCEPTED and two PENDING. All 98 delivered orders have correct courier bonuses and consistent timestamps. One delivery persisted without full client journey confirmation; the counts alone do not identify which final acknowledgment was missed. No users or orders were outside the synthetic dataset.

## Observed constraints and Grafana comparison

Backend CPU stayed near the 0.5-CPU quota. The [controlled 4 December investigation](loadtest-2026-12-04-diagnosis.md) reproduced BCrypt work while database connections were retained, pool waits and a false 401 for a valid token. SecurityDao and HibernateConfig are unchanged since that investigation. This supports a login/connection-pool bottleneck; it does not isolate every contributor to this run's latency. The workload and fixed budget remain unchanged by the transport fixes.

| Remote service | Peak Docker CPU % | Peak working memory MiB |
|---|---:|---:|
| backend | 52.63 | 340.00 |
| database | 7.89 | 80.30 |
| address fixture | 0.03 | 4.90 |
| Mac k6 generator | 23.18 | 491.90 |

100% Docker CPU represents one CPU. k6 had substantial room below its four-CPU cap. Remote host CPU averaged 33.46% over recorded host samples; available memory never fell below **702.13 MiB**. No managed container was OOM-killed. All **111 remote production probes** returned healthy. Local collector `production_ok=true` is a placeholder for its disabled production probe, not a remote observation.

The clean final five-minute window was **19:15:04.860–19:20:04.860 UTC**. For POST /api/auth/login, the client measured **9,244 timeouts**, 30.8133 requests/s, and p50/p95/p99 of **30,002/30,008/30,010 ms**. Matching Prometheus queries measured **11.8384 completed login handlers/s** and histogram p50/p95/p99 of 10s. The last finite bucket is 10s; quantiles in +Inf return that boundary. The 10s display therefore does not describe the true slow tail.

Client samples include timeouts, transport and content-validation failures. Server metrics count completed handlers, including handlers finishing after the client disconnects; healthchecks also add GET / traffic. Scrape interpolation and new series affect counts. Shorter holds' rolling five-minute windows overlap other levels; only the last hold supplies a clean five-minute comparison. The Grafana 5xx panel excludes 401 and client-side failures. Metrics availability can remain Up/100% while the API error rate is high. [Exact queries and raw responses](loadtest-2026-12-07/remote-extra-pause/prometheus.json) and [UTC screenshot metadata](loadtest-2026-12-07/remote-extra-pause/grafana-evidence.json) are retained.

![Remote final five-minute window](loadtest-2026-12-07/remote-extra-pause/hold_1000-overview.png)

![Remote endpoint table](loadtest-2026-12-07/remote-extra-pause/hold_1000-endpoints.png)

## Guarded and interrupted attempts

These attempts have separate datasets, commits, windows and manifests. Their request populations are not merged with the completed measurement.

| Attempt | Outcome | Requests / failures | Highest VUs |
|---|---|---:|---:|
| Two-service pause, prepared stack | 896-MiB start gate rejected 829–855 MiB available; no measured traffic | 0 / 0 | — |
| Local preliminary run | Deliberately interrupted to prioritize the approved remote outage window | 70 / 0 | 1 |
| First remote full attempt | Mac system SSH exited with `poll: Invalid argument` | 7,879 / 5,848 | 665 |
| Second remote full attempt | Stopped after diagnosing server SSH channel rejections at its 1,024-descriptor limit | 23,578 / 21,530 | 1,000 |
| Completed remote profile | Both transport limits addressed; full hold/drain completed, tunnel stderr empty | 19,471 / 17,448 | 1,000 |

The first SSH limit was reproduced locally: the Mac system client failed at 998 acknowledged forwards; a private upstream 10.3p1 client compiled with FD_SETSIZE=16384 and _DARWIN_UNLIMITED_SELECT passed 2,048. A second fixture, deliberately starting sshd with a soft limit of 1,024, rejected channels after 1,015 acknowledgments even with the capable client. The runner's own-session setup raised only its direct sshd parent's soft limit within its existing hard limit and passed all 2,048 acknowledgments. The real droplet readiness/scope check confirmed that the temporary session disappeared on close while the listener's default limit remained 1,024. The full measurement recorded up to 2,061 server descriptors with no forwarding warnings.

[Regression evidence](loadtest-2026-12-07/ssh-regression.json), [build settings](loadtest-2026-12-07/ssh-client-build.json), [client/server setup and reproduction commands](../../loadtest/ssh-forwarding.md), [Mac SSH abort evidence](loadtest-2026-12-07/remote-mac-ssh-abort/report.md), [server SSH abort evidence](loadtest-2026-12-07/remote-server-ssh-abort/report.md), [pre-traffic rejection](loadtest-2026-12-07/remote-headroom-blocked/status.json).

## Safety, restoration and repetition

The runner verified managed containers, isolated networks/volumes, limits and the dataset marker before traffic and before deleting data. Each full run used a fresh dataset. Start required at least 896 MiB available RAM and less than 40% average CPU over a full minute. Runtime stop conditions remained RAM below 256 MiB for 15s, CPU above 90% for 30s, OOM/stopped managed containers, lost tunnel or three consecutive failed MTOGO production probes. Resource observations are periodic, not a continuous availability guarantee.

The operator paused Morgendagens and GEÅ as authorized, and subsequently server Grafana with separate explicit approval. Dedicated Mac Grafana provided a live, loopback-bound Viewer dashboard without login. Independent server recovery was armed before every pause, and registered only the matching test projects. All pause windows ended with restored services and HTTP 200. Exact timestamps and health outcomes are in [operations.json](loadtest-2026-12-07/operations.json). Server Prometheus stayed running. Production container identities/images/statuses/restart policies match the final baseline. Recovery timers were canceled and their private control directories removed.

After measured requests drained, the test backend/fixture were stopped and PostgreSQL audited again to freeze persisted state. Cleanup checked ownership/marker and removed only the test containers, bridge networks and database volumes. Raw samples, private credentials and reusable images remain under restricted `.loadtest/`; credentials, fixture identities and raw request bodies are excluded from published evidence. Grafana links refer to historical windows; screenshots and query responses remain usable after the temporary monitoring stack is removed.

Smoke checks against PostgreSQL and the address fixture completed 19 requests with zero failures, one delivered order and correct bonus/timestamps on both Mac and droplet. The latest standalone Mac smoke used commit 21b2501 and PostgreSQL 17.11; the remote smoke used commit 65d6ef2 and PostgreSQL 17.12. Application code is identical to the final measured version; the final paired profiles both use PostgreSQL 17.12. [Local smoke](loadtest-2026-12-07/local-smoke/report.md) and [remote smoke](loadtest-2026-12-07/remote-smoke/report.md) retain their actual provenance.

Commands and endpoint coverage: [load-testing workflow](../load-testing.md). Select the verified client when preparing the remote stack:

```sh
python3 scripts/loadtest.py prepare --environment local
python3 scripts/loadtest.py run --state <fresh-local-state> --profile full
node loadtest/capture-grafana.mjs <fresh-local-state>
python3 scripts/loadtest.py clean --state <fresh-local-state>
python3 scripts/loadtest.py prepare --environment droplet --image-state <fresh-local-state> \
  --ssh-client "$PWD/.loadtest/ssh-client/openssh-10.3p1/ssh"
python3 scripts/loadtest.py run --state <fresh-remote-state> --profile full
node loadtest/capture-grafana.mjs <fresh-remote-state>
python3 scripts/loadtest.py clean --state <fresh-remote-state>
```

Full loads remain manual. To reproduce the derived comparison from published normalized samples, run the sibling compare.py from the repository root with the evidence directories as arguments. It asserts sample/failure counts and reads the versioned report-calculation functions; each manifest records SHA256 hashes.

[Interrupted local evidence](loadtest-2026-12-07/local-timing-abort/report.md). A transport-free regression against the actual journey module reproduced a two-second gap, then passed HTTP/timeout/content-validation and quarantined-observation failure cases after centralizing the pause.

Verification so far: quick passed **76 Python tests**, **148 JUnit tests with 21 existing skips**. The SSH integration regressions above passed after both fixes. Full verification, final matching local evidence and Takt Ready/promotion are pending.

This is the historical workload before the cadence correction. Reproduce it from commit `16dea75`; see the [final paired report](loadtest-2026-12-07.md) for the corrected workload and current completion state.

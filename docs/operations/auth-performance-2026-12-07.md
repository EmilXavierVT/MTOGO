# Authentication saturation around 100 virtual users

Investigation: [#122](https://github.com/EmilXavierVT/MTOGO/issues/122), following the [completed #118 measurements](loadtest-2026-12-07.md). Application base: `048187b00a32e7a36c3847c0e941574bca589302` / v0.10.1.

The initial failure is **CPU-bound password verification holding database connections**. All ten connections become occupied by application work, and other requests hit the 20-second pool timeout. A second bug converts database failures during token authentication into 401, even for a valid JWT. Session recovery then adds traffic; quarantined test lanes can also poll without tokens indefinitely.

There is a useful distinction between protecting service availability and increasing login capacity. Releasing connections alone preserved valid-token access, but allowed enough concurrent BCrypt work to make login timeouts worse. Combining connection release with bounded login admission preserved responsiveness by rejecting excess work explicitly. More CPU improved successful login throughput. **No production performance change was applied during this investigation.** Both proposed application patches are retained as experimental artifacts.

## Where failures actually begin

The first errors appeared during the ramp, before the 100-VU hold. Concurrency comes from the nearest preceding k6 gauge sample, so these are approximate observations, not precise capacity limits.

| Environment | First failed response, UTC | Endpoint / status | Request duration | VUs near request start | VUs near failed response |
|---|---|---|---:|---:|---:|
| Local | 2026-12-07 19:54:40.400 | POST /api/auth/login / 500 | 20,440 ms | 33 | 63 |
| Droplet | 2026-12-07 20:42:49.119 | POST /api/auth/login / 500 | 20,341 ms | 33 | 65 |

The request was already waiting before its error became visible. “Failures at 100 users” describes a load band, rather than a sharp user limit. [Onset calculations and source hashes](auth-performance-2026-12-07/onset-analysis.json).

Each new journey initially logs in as customer, courier and owner. Moving from ten to 100 VUs introduces up to **270 additional role logins** from 90 new VUs. Finishing those within the one-minute ramp would require 4.5 logins/s before other application work. The baseline 0.5-CPU burst completed 31 successful logins in 25.59s, about 1.21/s. This arithmetic illustrates the mismatch; a closed workload delays requests as responses slow, so 4.5/s is not its observed fixed arrival rate. A VU coordinates multiple role accounts and is not one individual user session.

The test backend had a deliberate **0.5-CPU/384-MiB** limit. The actual production backend and shared PostgreSQL currently have no container CPU or memory quota and share a two-CPU server with other services. These tests therefore do not establish a 100-user production capacity. ARM64 Mac timing also cannot directly size the AMD64 droplet. [Read-only production limit observation](auth-performance-2026-12-07/production-limits.json).

## Reproduction and controlled measurements

Nine local diagnostic cases exercised **580 burst requests**, plus session preparation, token probes and separate functional checks. Each stack used native ARM64, Java 17.0.21.1+2, PostgreSQL 17.12 and the deterministic address fixture. Backend/database/fixture limits were 0.5/0.25/0.1 CPU and 384/128/32 MiB, except for the explicitly labelled two-CPU control. Each dataset contained 2,010 synthetic users and zero orders. No managed container was OOM-killed.

The probe makes a simultaneous login or cached-session read burst, with a 30-second request deadline and **no think pause**. It is a focused causal experiment, not a replacement for the one-second, twenty-minute lifecycle profile. Cases use the same synthetic customer within a login burst. Backends start fresh, except the explicitly warm sequential-recovery case. Durations include optional diagnostic work and token probes; individual request latencies are retained separately. The plain 40-login cases are the matching CPU comparison.

| Case | Requests / concurrency | CPU | HTTP 200 | HTTP 500 | HTTP 503 | No response | Valid JWT during | Burst/probes s | Final read ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline + snapshot | 40 / 40 | 0.5 | 32 | 8 | 0 | 0 | 200 | 25.52 | 2.92 |
| Baseline, plain | 40 / 40 | 0.5 | 31 | 9 | 0 | 0 | — | 25.59 | 6.62 |
| Baseline, CPU control | 40 / 40 | 2 | 40 | 0 | 0 | 0 | — | 7.18 | 3.03 |
| Cached-session reads | 100 / 100 | 0.5 | 100 | 0 | 0 | 0 | — | 1.09 | 2.45 |
| Baseline + JWT probe | 100 / 100 | 0.5 | 33 | 67 | 0 | 0 | 401 | 27.59 | 2.97 |
| Release connections | 40 / 40 | 0.5 | 23 | 0 | 0 | 17 | — | 31.00 | 985.89 |
| Release connections + probe | 100 / 100 | 0.5 | 6 | 0 | 0 | 94 | 200 | 39.78 | 9748.28 |
| Release + bounded login | 100 / 100 | 0.5 | 2 | 0 | 98 | 0 | 200 | 1.62 | 4.36 |
| Bounded, warm sequential recovery | 20 / 1 | 0.5 | 20 | 0 | 0 | 0 | — | 9.92 | 2.61 |

“No response” means no HTTP response was available before the client's deadline; these rows took approximately 30 seconds. They remain failures. Successful latency is separate in [cases.json](auth-performance-2026-12-07/cases.json); small successful populations do not support stable tail estimates. The bounded 100-request case's fast median includes 98 rejected requests and is not evidence that 100 logins were served quickly.

### Database connections are occupied by password work

The five-second baseline snapshot captured **ten BCrypt threads and 30 connection-waiting threads**. PostgreSQL showed ten connections idle in `ClientRead`. CPU-bound application work was retaining the connections; the snapshot did not show ten slow SQL queries. The same 40-login failure reproduced twice, and 100 cached-token reads succeeded at the original 0.5 CPU. These observations make slow SQL/locks an unlikely primary trigger in these focused cases.

[SecurityDao.getVerifiedUser](../../src/main/java/app/security/SecurityDao.java) calls `user.verifyPassword` before closing its EntityManager and does not explicitly close the result stream. [HibernateBaseProperties](../../src/main/java/app/config/HibernateBaseProperties.java) configures ten connections and a 20,000-ms acquisition timeout. Hikari documents that exhausted-pool acquisition waits until that timeout. [HikariCP configuration](https://github.com/brettwooldridge/HikariCP#configuration-knobs-baby).

[Thread/SQL observations](auth-performance-2026-12-07/thread-observations.json). Full logs remain private; the published observation contains thread counts, selected method evidence, a log hash and aggregate database activity.

### An infrastructure failure is misreported as invalid authentication

During the baseline 100-login burst, the **same JWT returned 200 before, 401 during and 200 after**. [SecurityController.authenticateToken](../../src/main/java/app/security/SecurityController.java) catches every exception around both cryptographic validation and the database user lookup, then throws 401. Thus a connection acquisition failure can invalidate a valid session from the client's perspective.

The connection-release prototype kept that probe at 200, but did not change this broad catch. It avoided this particular pool starvation. Database outage/error classification still requires its own correction and regression tests.

### Releasing connections alone exposes the CPU queue

The first prototype closes the query stream and EntityManager before BCrypt. Its 40-login burst had **23 successes and 17 deadline failures**, compared with baseline 31 successes/nine HTTP 500s. At 100 logins it had six successes and 94 deadline failures. The valid-token probe remained 200, but the post-burst read still took **9.75s**: password work could continue after clients timed out.

The database pool had been acting as an accidental limit on simultaneous password work. Removing that coupling protects database availability but does not remove CPU work or ensure deadline success. Shipping only this change and promising higher login throughput would not be supported by these results. [Exact connection-release prototype](auth-performance-2026-12-07/connection-release.patch).

### Bounded login work protects availability

The second prototype combines connection release with a single admitted login at a time. Excess logins receive `503 AUTHENTICATION_BUSY` and `Retry-After: 1`. It admitted two requests across the observed burst and rejected 98; **none timed out**. The cached valid-token read returned **200 in 79.58ms**, and the final read took 4.36ms. All 20 subsequent sequential logins succeeded in 9.92s. Wrong-password and malformed-token requests still returned 401, and a valid login after an incorrect password confirmed permit release.

These are explicit overload rejections, not increased successful capacity. One permit was chosen for this controlled 0.5-CPU experiment; production configuration, fairness and any bounded queue need separate design and measurement. HTTP 503 with Retry-After represents temporary service overload. [RFC 9110 §15.6.4](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.6.4).

[Cumulative bounded-login prototype](auth-performance-2026-12-07/bounded-login.patch), [functional checks](auth-performance-2026-12-07/bounded/functional-checks.json).

## Recovery traffic changes the apparent failure rate

The actual [journey module](../../loadtest/journey.js) clears all cached role tokens on 401. Ordinary lanes later authenticate again, adding password work. A lane quarantined after a failed mutation takes a different path: it keeps observing orders and never restores the missing tokens.

A transport-free replay of that actual module made checkout return 401, then ran three more iterations. It produced **three protected reads without Authorization**, three initial logins, and exactly one checkout attempt. The failed mutation was never retried. [Probe output](auth-performance-2026-12-07/quarantine-probe.json), [runnable probe](../../scripts/diagnostics/quarantine_probe.mjs). Its expected exit status on the current workload is 1, indicating that the polling defect is present.

In the 100-VU hold:

| Environment | All requests / failures | Login requests / HTTP 500 / deadline failures | History GET 401s | History 401s below 1s |
|---|---:|---:|---:|---:|
| Local | 1,538 / 1,374 | 432 / 278 / 1 | 1,059 | 1,054 |
| Droplet | 1,150 / 971 | 399 / 225 / 0 | 687 | 683 |

The code replay establishes the unauthenticated polling mechanism. The normalized load samples omit headers/bodies, so they cannot prove the reason for every individual 401. Fast history failures are consistent with that mechanism. Its exact contribution to server CPU and successful journey throughput has not been isolated. The original measurements remain evidence of the workload that actually ran; correcting recovery will create a new workload version and must be separated from an application-performance comparison.

## Recommended implementation order

1. **Treat connection lifetime and password admission together.** Close database resources before BCrypt, with a configurable bound on concurrent password work and a deliberate overload response. The two measured prototypes show why connection release alone is insufficient. Keep BCrypt cost 12 while addressing resource ownership; reducing password security is not required for these changes. [OWASP password-storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html#bcrypt).
2. **Separate invalid authentication from unavailable infrastructure.** Invalid credentials/signatures/expired tokens remain 401; database unavailability is a service failure. Preserve valid sessions on 503. Add deterministic tests for both classifications and permit release on errors before adopting the application prototype.
3. **Repair recovery traffic independently.** Quarantined lanes should acquire the sessions required for read-only observation, or end observation explicitly. They must retain the prohibition on retrying uncertain order mutations. Real clients should avoid synchronized retries during overload. Version and measure any workload change separately.
4. **Size CPU against login demand and measure warm journeys separately.** The matching two-CPU 40-login control passed all requests in 7.18s, versus nine failures at 0.5 CPU. That establishes CPU sensitivity locally; it does not allocate two exclusive CPUs on the shared two-CPU production host. More connections, longer timeouts or more RAM alone do not eliminate BCrypt work. Pool sizing still needs measurement after removing CPU work from connection ownership.
5. **Observe the remaining queue and repeat the lifecycle profile.** Record login admissions/rejections, active password jobs, connection acquisition waits and authenticated read latency. Re-run a complete PostgreSQL journey and the agreed native profiles after implementing the selected changes. No full 1,000-VU prototype run was performed here, and no new latency acceptance threshold is proposed.

The existing database-backed account/role validation remains in the prototypes. No token-verification policy or password-work factor was weakened. No claim is made that any single change will support 1,000 complete journeys with 0.5 CPU.

## Provenance, verification and repetition

The baseline application fingerprint is `f668cc14f2381228b30a92391a7913cfe8b7999e65a1ccdbc321131b6c2e5c91`. Prototype images were built from explicitly dirty working copies based on commit `048187b`; their changed application fingerprints and exact patch hashes are saved. They are not represented as immutable released application commits. Both patches apply independently to the base; the bounded patch includes connection release.

[Baseline environment](auth-performance-2026-12-07/baseline/environment.json), [connection-release environment](auth-performance-2026-12-07/release/environment.json), [bounded environment](auth-performance-2026-12-07/bounded/environment.json), [first patch provenance](auth-performance-2026-12-07/connection-release-provenance.json), [second patch provenance](auth-performance-2026-12-07/bounded-login-provenance.json).

The connection-release prototype passed quick checks: **76 Python tests, 148 JUnit tests, 21 existing skips, no failures/errors**. The bounded prototype's canonical Docker build also passed its embedded Java checks. The final investigation delivery repeats repository verification on the restored application source. [Checks](auth-performance-2026-12-07/checks.json).

All three stacks were cleaned after container/limit/marker validation; no managed containers, networks or database volumes remain. The application source was restored to its original fingerprint. Reusable images and private state/logs remain under restricted `.loadtest/`. Production received only read-only configuration inspection; no production load or service pause was used. [Cleanup verification](auth-performance-2026-12-07/cleanup.json).

Use a clean worktree for repetition, and use each state path printed by preparation. Each case label must be new:

```sh
python3 scripts/loadtest.py prepare --environment local
python3 scripts/diagnostics/auth_burst.py --state <baseline-state> \
  --requests 40 --concurrency 40 --same-user --restart --label baseline40
python3 scripts/diagnostics/auth_burst.py --state <baseline-state> \
  --requests 40 --concurrency 40 --same-user --restart --cpu 2 --label cpu2
python3 scripts/diagnostics/auth_burst.py --state <baseline-state> \
  --requests 100 --concurrency 100 --mode read --restart --label cached100
python3 scripts/diagnostics/auth_burst.py --state <baseline-state> \
  --requests 100 --concurrency 100 --same-user --restart \
  --probe-during --pool-snapshot --label login100
python3 scripts/loadtest.py clean --state <baseline-state>

# Experimental local code only; the cumulative patch includes connection release.
git apply docs/operations/auth-performance-2026-12-07/bounded-login.patch
python3 scripts/loadtest.py prepare --environment local
python3 scripts/diagnostics/auth_burst.py --state <prototype-state> \
  --requests 100 --concurrency 100 --same-user --restart \
  --probe-during --pool-snapshot --label bounded100
python3 scripts/diagnostics/auth_burst.py --state <prototype-state> \
  --requests 20 --concurrency 1 --same-user --label recovery20
python3 scripts/loadtest.py clean --state <prototype-state>
git apply -R docs/operations/auth-performance-2026-12-07/bounded-login.patch

node --experimental-vm-modules scripts/diagnostics/quarantine_probe.mjs
```

Diagnostic exits of 1 are expected when measured requests fail or the token probe fails. The CPU control restores 0.5 CPU in `finally`. The source and dataset guards remain in place; these probes accept only runner-managed local targets. Reproduce the first prototype independently by applying `connection-release.patch` to the clean base and running the matching burst commands.

[All case summaries and latency distributions](auth-performance-2026-12-07/cases.json), [evidence SHA256 manifest](auth-performance-2026-12-07/manifest.json). Published files exclude credentials, JWTs, fixture identities and raw request/response bodies. Read-only inspection of production and temporary laboratory changes are recorded separately.

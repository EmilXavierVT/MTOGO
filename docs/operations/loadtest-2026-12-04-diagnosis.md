# Why the local load test failed at high concurrency

Investigation for [MTOGO #118](https://github.com/EmilXavierVT/MTOGO/issues/118), 4 December 2026. The [original run](loadtest-2026-12-03.md) had 2,149 successful requests out of 19,804; the 1- and 10-VU holds had no failures. All 11,242 requests in the 1,000-VU hold failed. These statements describe different parts of the same run.

The focused reproduction identifies **CPU-bound password verification holding database connections**, followed by **pool exhaustion and misleading authentication errors**. It reproduces without checkout, order mutations, courier work or the address service. This investigation changes no application code and makes no claim that the configured 0.5 CPU can support 1,000 journeys after a fix.

## Evidence and causal chain

1. Login queries a user through `SecurityDao.getVerifiedUser`, using `getResultStream().findFirst()`, then calls `user.verifyPassword` before closing its EntityManager. BCrypt uses cost 12. During the focused burst, ten threads were RUNNABLE inside `BCrypt.checkpw` through that method, while 29 other threads waited in `HikariPool.getConnection`. PostgreSQL showed ten **idle / ClientRead** connections. The connections were occupied by application work rather than active SQL.
2. The application has a ten-connection Hikari pool and a 20-second acquisition timeout. Captured errors report `total=10, active=10, idle=0` and connection acquisition failing after approximately 20 seconds. Login exposes those failures as HTTP 500. The original run reached the backend's 0.5-CPU quota; its client remained well below its CPU limit.
3. Changing only the backend quota from 0.5 to 2 CPUs made the same 40-login burst pass. At the original 0.5 CPU, 40 authenticated reads using a cached valid token also passed quickly. This distinguishes password verification from ordinary authenticated database reads.
4. Under login pressure, the **same JWT** returned 200 before the burst, **401 during it**, and 200 afterward. `SecurityController.authenticateToken` catches every exception, including database-access failures, and converts it to `401 Invalid or expired token`. This is a confirmed authentication error classification bug, rather than actual token expiry or incorrect credentials.
5. `loadtest/journey.js` clears its role tokens on 401 and authenticates again in later iterations. This code path adds password work during a resource shortage. Its contribution to the original run has not been isolated quantitatively; the small reproduction proves the false-401 trigger, not how much of the overall failure rate it caused.

The original run's 30-second client timeouts are consistent with overloaded handlers and connection waits. The focused 200-login burst also produced requests with no HTTP response within its configured timeout. The reproduction does not establish a separate cause for every individual timeout or transport error.

## Controlled cases

All cases used a fresh, isolated native ARM64 stack with the **same application image** as the original run, the PostgreSQL synthetic dataset and deterministic address fixture. Backend/database/fixture limits remained 0.5/0.25/0.1 CPU and 384/128/32 MiB except for the explicitly labelled CPU control. No service was OOM-killed. Passwords and tokens stayed private.

| Case | Requests / concurrency | Backend CPU | HTTP 200 | HTTP 500 | No HTTP response | Burst duration |
|---|---:|---:|---:|---:|---:|---:|
| Login reproduction | 200 / 200 | 0.5 | 30 | 142 | 28 | 32.28s |
| Smaller login burst | 20 / 20 | 0.5 | 20 | 0 | 0 | 16.19s |
| Login burst | 40 / 40 | 0.5 | 32 | 8 | 0 | 25.59s |
| Repeat, one account | 40 / 40 | 0.5 | 31 | 9 | 0 | 24.62s |
| CPU control, one account | 40 / 40 | **2** | 40 | 0 | 0 | 6.84s |
| Cached-token reads | 40 / 40 | 0.5 | 40 | 0 | 0 | 0.29s |
| Login + valid-token probe | 40 / 40 | 0.5 | 30 | 10 | 0 | 24.09s |
| Sequential recovery, no restart | 20 / 1 | 0.5 | 20 | 0 | 0 | 9.90s |
| Login + five-second thread/DB snapshot | 40 / 40 | 0.5 | 32 | 8 | 0 | 23.48s |

Cases after the first restarted the backend for a comparable cold state, except for the explicitly labelled sequential recovery test. Each case first acquired a real session outside the burst. Timings include the optional probes and diagnostic overhead; these are causal controls, not replacements for the measured k6 profile. The CPU control restored 0.5 CPU in a `finally` block; the final Docker inspection confirmed all original quotas.

The five-second snapshot case ran **2026-12-04T10:28:57.753396Z–2026-12-04T10:29:21.236502Z**. Earlier cases predate the harness's UTC-window fields; their durations and request samples are retained, but exact request UTC windows were not recorded. Do not invent windows from file timestamps or compare these cases with five-minute Grafana rates.

Recovery without a restart argues against a permanent connection leak being necessary to cause the failure. Idle PostgreSQL connections and the read control argue against slow SQL being the primary trigger in these cases. The native reproduction also rules out AMD64 emulation as a necessary cause; the earlier emulated OOM trial is a separate result.

## Reproduce locally

The manual [diagnostic harness](../../scripts/diagnostics/auth_burst.py) accepts only a runner-managed **local** stack. It verifies container ownership, limits, network, volume and dataset marker before traffic. It uses synthetic fixture credentials in memory, saves only status/validation/timing samples, and never saves JWTs. Its exit status is 1 when a request fails validation or the cached-token probe fails, so a red reproduction is expected on the unchanged image.

```sh
python3 scripts/loadtest.py prepare --environment local
# Use the state path printed by preparation. Each label must be new.
python3 scripts/diagnostics/auth_burst.py --state <state-file> \
  --requests 40 --concurrency 40 --same-user --restart --label login40
python3 scripts/diagnostics/auth_burst.py --state <state-file> \
  --requests 40 --concurrency 40 --same-user --restart --cpu 2 --label cpu-control
python3 scripts/diagnostics/auth_burst.py --state <state-file> \
  --requests 40 --concurrency 40 --mode read --restart --label cached-reads
python3 scripts/diagnostics/auth_burst.py --state <state-file> \
  --requests 40 --concurrency 40 --same-user --restart \
  --thread-dump --pool-snapshot --probe-during --label token-under-pressure
python3 scripts/diagnostics/auth_burst.py --state <state-file> \
  --requests 40 --concurrency 40 --same-user --restart \
  --thread-dump --pool-snapshot --snapshot-after 5 --label occupied-pool
python3 scripts/diagnostics/auth_burst.py --state <state-file> \
  --requests 20 --concurrency 1 --same-user --label recovery
python3 scripts/loadtest.py clean --state <state-file>
```

Use `--image-state <original-state-file>` during preparation to reuse the original application image when its source fingerprints still match. The captured image is `sha256:70ed854def7ec79c16cf134ceb894a2fe5c2f502c13fe25964441f010f92927e`, from application commit `d02680c287cd50cb5583db0cda23376c73d9bf49`. `SIGQUIT` produces the JVM thread snapshot without terminating the process. Do not commit the private state, fixtures or full application logs.

## Follow-up and boundaries

The next application change should close the query stream and EntityManager before verifying the password, and distinguish invalid credentials/tokens from unavailable database resources. Keep the password cost intact. Re-run the failing burst, valid-token probe and complete journey after that change. Releasing connections should reduce the impact on other endpoints, but does not remove the CPU cost or prove sufficient capacity at 1,000 VUs. Admission control and session reuse merit separate measurement.

No fix was applied or delivered as part of this investigation. The original high-load failure remains reproducible. Remote traffic is on hold at the user's request; #118 stays In progress and final Takt delivery still requires evidence from both environments.

`./scripts/check.sh quick` passed: 70 Python tests and 145 JUnit tests, with 21 existing skips and no failures. Case totals, per-status counts and artifact hashes were checked against the saved request samples. The guarded cleanup verified the dataset marker, recorded 2,010 synthetic users and zero orders, and removed the diagnostic containers, network and database volume. No diagnostic containers or volumes remained; the regular local API returned 200. No temporary application instrumentation was added.

Sanitized evidence: [nine case summaries](loadtest-2026-12-04-diagnosis/cases.json), [480 burst request samples](loadtest-2026-12-04-diagnosis/requests.json), [thread frames, pool errors and PostgreSQL snapshots](loadtest-2026-12-04-diagnosis/observations.json), [image/source/limit metadata](loadtest-2026-12-04-diagnosis/environment.json), [cleanup and dataset audit](loadtest-2026-12-04-diagnosis/cleanup.json), [artifact hashes](loadtest-2026-12-04-diagnosis/manifest.json).

Sources: [application login](../../src/main/java/app/security/SecurityDao.java), [token error handling](../../src/main/java/app/security/SecurityController.java), [password cost](../../src/main/java/app/services/security/PasswordService.java), [pool configuration](../../src/main/java/app/config/HibernateBaseProperties.java), [client session handling](../../loadtest/journey.js), [Hikari connection-timeout behavior](https://github.com/brettwooldridge/HikariCP#configuration-knobs-baby), [JDK 17 thread-dump signal](https://docs.oracle.com/en/java/javase/17/troubleshoot/diagnostic-tools.html).

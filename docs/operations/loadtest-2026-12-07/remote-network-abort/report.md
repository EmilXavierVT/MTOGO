# MTOGO #118 load-test evidence

Environment: **droplet** · run: `0619941ab56e` · status: **aborted**.
Application commit: `523abdaf21a2fce62cc87b522aff9132eb5a9d04`. Image: `sha256:55c5769af96ac604c24352dc1ce3af6d1bc4025da9b9b2304788a83d4322beee`.
UTC: **2026-12-07T20:14:58.965Z – 2026-12-07T20:18:24.745Z**.
Maximum observed VUs: **1**. Requests: **125**; failed: **0**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hold_1 | GET /api/courier/delivery/active | 14 | 51.50 | 84.30 | 104.06 | 84.30 | 0.08 | 0 | 0.00 |
| hold_1 | GET /api/courier/orders/available | 8 | 52.50 | 791.65 | 1105.53 | 791.65 | 0.04 | 0 | 0.00 |
| hold_1 | GET /api/customer/addresses | 8 | 55.50 | 199.80 | 259.16 | 199.80 | 0.04 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders | 8 | 60.50 | 187.35 | 209.47 | 187.35 | 0.04 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders/{orderId} | 15 | 55.00 | 91.70 | 96.74 | 91.70 | 0.08 | 0 | 0.00 |
| hold_1 | GET /api/owner/orders | 8 | 56.50 | 71.80 | 75.16 | 71.80 | 0.04 | 0 | 0.00 |
| hold_1 | GET /api/restaurants | 8 | 78.00 | 280.55 | 338.51 | 280.55 | 0.04 | 0 | 0.00 |
| hold_1 | GET /api/restaurants/{restaurantId}/menus | 8 | 53.50 | 287.95 | 367.19 | 287.95 | 0.04 | 0 | 0.00 |
| hold_1 | POST /api/auth/login | 3 | 834.00 | 4977.60 | 5345.92 | 4977.60 | 0.02 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/accept | 7 | 54.00 | 481.60 | 622.72 | 481.60 | 0.04 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/delivered | 7 | 58.00 | 78.20 | 79.64 | 78.20 | 0.04 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/pickup | 7 | 61.00 | 70.90 | 72.58 | 70.90 | 0.04 | 0 | 0.00 |
| hold_1 | POST /api/customer/orders | 8 | 66.00 | 228.10 | 293.62 | 228.10 | 0.04 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/accept | 8 | 55.50 | 69.70 | 74.74 | 69.70 | 0.04 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/ready | 8 | 53.00 | 64.45 | 68.09 | 64.45 | 0.04 | 0 | 0.00 |

## Completed and missing stages

- hold_1: target 1 VUs; observed 1; complete.
- ramp_10: target 10 VUs; observed 0; partial or not reached.
- hold_10: target 10 VUs; observed 0; partial or not reached.
- ramp_100: target 100 VUs; observed 0; partial or not reached.
- hold_100: target 100 VUs; observed 0; partial or not reached.
- ramp_500: target 500 VUs; observed 0; partial or not reached.
- hold_500: target 500 VUs; observed 0; partial or not reached.
- ramp_1000: target 1000 VUs; observed 0; partial or not reached.
- hold_1000: target 1000 VUs; observed 0; partial or not reached.
- ramp_down: target 0 VUs; observed 0; partial or not reached.

## Journey counters and database audit

```json
{
  "journeys": {
    "journeys_started": 8,
    "sessions_authenticated": 1,
    "journeys_completed": 7
  },
  "unfinished": 1,
  "dataset": {
    "run_id": "0619941ab56e",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 8,
    "order_states": {
      "READY_FOR_DELIVERY": 1,
      "DELIVERED": 7
    },
    "deliveries": 7,
    "delivered": 7,
    "wrong_bonus": 0,
    "inconsistent_deliveries": 0,
    "non_synthetic_orders": 0
  }
}
```

## Grafana comparison

The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.

- hold_1: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796674378965&to=1796674678965&timezone=utc); clean hold window: False.

## Limits

- Histogram percentiles are server-side estimates; do not average percentiles.
- Classic histograms cannot resolve quantiles beyond their largest finite bucket; inspect the saved bucket rates.
- Grafana 5m rates overlap load levels except the last five minutes of the final hold.
- The first rolling window can include setup/healthcheck traffic absent from client measurements.
- New counter series lack a pre-increment sample; initial requests can be absent from rate estimates.
- An endpoint with fewer than 100 samples has a weak p99 estimate.
- Timeouts censor the slow tail at thirty seconds; server work may continue after a client timeout.
- One-second think time, thirty-second timeout and shared-host contention bound interpretation.

**Stopped by guard:** Collector interrupted or failed: TimeoutExpired: Command '['<checkout>/.loadtest/ssh-client/openssh-10.3p1/ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=10', '-p', '22', '-o', 'HostKeyAlias=128.199.42.25', '-o', 'ControlMaster=auto', '-o', 'ControlPersist=60', '-o', 'ControlPath=/tmp/mtogo-ssh-9130idjc/751360fc00624953', 'root@128.199.42.25', 'docker container inspect ed69dba63382c110a8661756bec97b170bfcc9b28bb0407377c5e418b48c740e']' timed out after 30 seconds

Resource samples, environment.json, dataset.json, k6.log, samples.json.gz and replay.json are retained privately in this run directory. Credentials and identity fixtures must not be committed.

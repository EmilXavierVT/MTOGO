# MTOGO #118 load-test evidence

Environment: **droplet** · run: `a125ca28f2e2` · status: **completed**.
Application commit: `65d6ef2184f93fcdc6e35ff1648da4fca49e5634`. Image: `sha256:57141bec71713787377e4f43588b9055083bfc4887d3e92014c8559c2d4c7737`.
UTC: **2026-12-07T17:37:45.903Z – 2026-12-07T17:38:18.621Z**.
Maximum observed VUs: **1**. Requests: **19**; failed: **0**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| smoke | GET /api/courier/delivery/active | 2 | 58.00 | 67.00 | 67.80 | 67.00 | 0.06 | 0 | 0.00 |
| smoke | GET /api/courier/orders/available | 1 | 1212.00 | 1212.00 | 1212.00 | 1212.00 | 0.03 | 0 | 0.00 |
| smoke | GET /api/customer/addresses | 1 | 305.00 | 305.00 | 305.00 | 305.00 | 0.03 | 0 | 0.00 |
| smoke | GET /api/customer/orders | 1 | 203.00 | 203.00 | 203.00 | 203.00 | 0.03 | 0 | 0.00 |
| smoke | GET /api/customer/orders/{orderId} | 2 | 132.00 | 204.00 | 210.40 | 204.00 | 0.06 | 0 | 0.00 |
| smoke | GET /api/owner/orders | 1 | 66.00 | 66.00 | 66.00 | 66.00 | 0.03 | 0 | 0.00 |
| smoke | GET /api/restaurants | 1 | 261.00 | 261.00 | 261.00 | 261.00 | 0.03 | 0 | 0.00 |
| smoke | GET /api/restaurants/{restaurantId}/menus | 1 | 450.00 | 450.00 | 450.00 | 450.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/auth/login | 3 | 772.00 | 3623.20 | 3876.64 | 3623.20 | 0.09 | 0 | 0.00 |
| smoke | POST /api/courier/orders/{orderId}/delivery/accept | 1 | 645.00 | 645.00 | 645.00 | 645.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/courier/orders/{orderId}/delivery/delivered | 1 | 89.00 | 89.00 | 89.00 | 89.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/courier/orders/{orderId}/delivery/pickup | 1 | 59.00 | 59.00 | 59.00 | 59.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/customer/orders | 1 | 373.00 | 373.00 | 373.00 | 373.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/owner/orders/{orderId}/accept | 1 | 106.00 | 106.00 | 106.00 | 106.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/owner/orders/{orderId}/ready | 1 | 60.00 | 60.00 | 60.00 | 60.00 | 0.03 | 0 | 0.00 |

## Completed and missing stages

- smoke: target 1 VUs; observed 1; complete.

## Journey counters and database audit

```json
{
  "journeys": {
    "journeys_started": 1,
    "sessions_authenticated": 1,
    "journeys_completed": 1
  },
  "unfinished": 0,
  "dataset": {
    "run_id": "a125ca28f2e2",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 1,
    "order_states": {
      "DELIVERED": 1
    },
    "deliveries": 1,
    "delivered": 1,
    "wrong_bonus": 0,
    "inconsistent_deliveries": 0,
    "non_synthetic_orders": 0
  }
}
```

## Grafana comparison

The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.


## Limits

- Histogram percentiles are server-side estimates; do not average percentiles.
- Classic histograms cannot resolve quantiles beyond their largest finite bucket; inspect the saved bucket rates.
- Grafana 5m rates overlap load levels except the last five minutes of the final hold.
- The first rolling window can include setup/healthcheck traffic absent from client measurements.
- New counter series lack a pre-increment sample; initial requests can be absent from rate estimates.
- An endpoint with fewer than 100 samples has a weak p99 estimate.
- Timeouts censor the slow tail at thirty seconds; server work may continue after a client timeout.
- One-second think time, thirty-second timeout and shared-host contention bound interpretation.

Resource samples, environment.json, dataset.json, k6.log, samples.json.gz and replay.json are retained privately in this run directory. Credentials and identity fixtures must not be committed.

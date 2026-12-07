# MTOGO #118 load-test evidence

Environment: **local** · run: `0cc05bb3861b` · status: **aborted**.
Application commit: `65d6ef2184f93fcdc6e35ff1648da4fca49e5634`. Image: `sha256:fd0edd076a7b19ebe1c1bcc3199cc2d6b170174e4d70508dd97e48a5568b0103`.
UTC: **2026-12-07T17:30:14.766Z – 2026-12-07T17:31:33.778Z**.
Maximum observed VUs: **1**. Requests: **70**; failed: **0**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hold_1 | GET /api/courier/delivery/active | 8 | 9.00 | 12.25 | 13.65 | 12.25 | 0.10 | 0 | 0.00 |
| hold_1 | GET /api/courier/orders/available | 4 | 8.00 | 275.75 | 313.55 | 275.75 | 0.05 | 0 | 0.00 |
| hold_1 | GET /api/customer/addresses | 5 | 7.00 | 76.80 | 90.56 | 76.80 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders | 4 | 10.50 | 14.40 | 14.88 | 14.40 | 0.05 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders/{orderId} | 8 | 8.00 | 18.80 | 22.16 | 18.80 | 0.10 | 0 | 0.00 |
| hold_1 | GET /api/owner/orders | 4 | 10.50 | 12.85 | 12.97 | 12.85 | 0.05 | 0 | 0.00 |
| hold_1 | GET /api/restaurants | 5 | 12.00 | 49.00 | 56.20 | 49.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants/{restaurantId}/menus | 5 | 8.00 | 79.60 | 93.52 | 79.60 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/auth/login | 3 | 473.00 | 1454.00 | 1541.20 | 1454.00 | 0.04 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/accept | 4 | 12.00 | 179.60 | 203.12 | 179.60 | 0.05 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/delivered | 4 | 11.00 | 11.85 | 11.97 | 11.85 | 0.05 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/pickup | 4 | 11.00 | 12.70 | 12.94 | 12.70 | 0.05 | 0 | 0.00 |
| hold_1 | POST /api/customer/orders | 4 | 12.00 | 92.75 | 104.15 | 92.75 | 0.05 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/accept | 4 | 8.00 | 13.10 | 13.82 | 13.10 | 0.05 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/ready | 4 | 9.50 | 10.00 | 10.00 | 10.00 | 0.05 | 0 | 0.00 |

## Completed and missing stages

- hold_1: target 1 VUs; observed 1; partial or not reached.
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
    "journeys_started": 5,
    "sessions_authenticated": 1,
    "journeys_completed": 4
  },
  "unfinished": 1,
  "dataset": {
    "run_id": "0cc05bb3861b",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 4,
    "order_states": {
      "DELIVERED": 4
    },
    "deliveries": 4,
    "delivered": 4,
    "wrong_bonus": 0,
    "inconsistent_deliveries": 0,
    "non_synthetic_orders": 0
  }
}
```

## Grafana comparison

The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.

- hold_1: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796664393778&to=1796664693778&timezone=utc); clean hold window: False.

## Limits

- Histogram percentiles are server-side estimates; do not average percentiles.
- Classic histograms cannot resolve quantiles beyond their largest finite bucket; inspect the saved bucket rates.
- Grafana 5m rates overlap load levels except the last five minutes of the final hold.
- The first rolling window can include setup/healthcheck traffic absent from client measurements.
- New counter series lack a pre-increment sample; initial requests can be absent from rate estimates.
- An endpoint with fewer than 100 samples has a weak p99 estimate.
- Timeouts censor the slow tail at thirty seconds; server work may continue after a client timeout.
- One-second think time, thirty-second timeout and shared-host contention bound interpretation.

**Stopped by guard:** Operator stopped the initial local comparison to prioritize the newly approved remote run

Resource samples, environment.json, dataset.json, k6.log, samples.json.gz and replay.json are retained privately in this run directory. Credentials and identity fixtures must not be committed.

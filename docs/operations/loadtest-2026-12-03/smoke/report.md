# MTOGO #118 load-test evidence

Environment: **local** · run: `2b84eaf41c4c` · status: **completed**.
Application commit: `4778bd0bcd7589799f7a3cff7a71e88c4bdc9b52`. Image: `sha256:a307b3437906291070a9c28421c90285464d277baf4324b35f554226f54abe6f`.
UTC: **2026-12-03T11:56:51.399Z – 2026-12-03T11:57:21.262Z**.
Maximum observed VUs: **1**. Requests: **19**; failed: **0**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| smoke | GET /api/courier/delivery/active | 2 | 17.50 | 24.25 | 24.85 | 24.25 | 0.07 | 0 | 0.00 |
| smoke | GET /api/courier/orders/available | 1 | 971.00 | 971.00 | 971.00 | 971.00 | 0.03 | 0 | 0.00 |
| smoke | GET /api/customer/addresses | 1 | 206.00 | 206.00 | 206.00 | 206.00 | 0.03 | 0 | 0.00 |
| smoke | GET /api/customer/orders | 1 | 196.00 | 196.00 | 196.00 | 196.00 | 0.03 | 0 | 0.00 |
| smoke | GET /api/customer/orders/{orderId} | 2 | 57.50 | 101.15 | 105.03 | 101.15 | 0.07 | 0 | 0.00 |
| smoke | GET /api/owner/orders | 1 | 14.00 | 14.00 | 14.00 | 14.00 | 0.03 | 0 | 0.00 |
| smoke | GET /api/restaurants | 1 | 300.00 | 300.00 | 300.00 | 300.00 | 0.03 | 0 | 0.00 |
| smoke | GET /api/restaurants/{restaurantId}/menus | 1 | 381.00 | 381.00 | 381.00 | 381.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/auth/login | 3 | 505.00 | 2500.30 | 2677.66 | 2500.30 | 0.10 | 0 | 0.00 |
| smoke | POST /api/courier/orders/{orderId}/delivery/accept | 1 | 333.00 | 333.00 | 333.00 | 333.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/courier/orders/{orderId}/delivery/delivered | 1 | 122.00 | 122.00 | 122.00 | 122.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/courier/orders/{orderId}/delivery/pickup | 1 | 28.00 | 28.00 | 28.00 | 28.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/customer/orders | 1 | 208.00 | 208.00 | 208.00 | 208.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/owner/orders/{orderId}/accept | 1 | 71.00 | 71.00 | 71.00 | 71.00 | 0.03 | 0 | 0.00 |
| smoke | POST /api/owner/orders/{orderId}/ready | 1 | 18.00 | 18.00 | 18.00 | 18.00 | 0.03 | 0 | 0.00 |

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
    "run_id": "2b84eaf41c4c",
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
- Grafana 5m rates overlap load levels except the last five minutes of the final hold.
- The first rolling window can include setup/healthcheck traffic absent from client measurements.
- An endpoint with fewer than 100 samples has a weak p99 estimate.
- Timeouts censor the slow tail at thirty seconds; server work may continue after a client timeout.
- One-second think time, thirty-second timeout and shared-host contention bound interpretation.

Resource samples, environment.json, dataset.json, k6.log, samples.json.gz and replay.json are retained privately in the original ignored .loadtest run directory; this folder contains sanitized evidence. Credentials and identity fixtures must not be committed.

# MTOGO #118 load-test evidence

Environment: **local** · run: `b17324dca4db` · status: **completed**.
Application commit: `21b2501af0e040adcce86e1926620b4ec0e16ab7`. Image: `sha256:210e9769ad6be62bdd00d4b7e0a7442930371c73f4f6cc92896bb241cb9cdf75`.
UTC: **2026-12-07T18:23:25.466Z – 2026-12-07T18:23:53.446Z**.
Maximum observed VUs: **1**. Requests: **19**; failed: **0**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| smoke | GET /api/courier/delivery/active | 2 | 10.50 | 14.55 | 14.91 | 14.55 | 0.07 | 0 | 0.00 |
| smoke | GET /api/courier/orders/available | 1 | 295.00 | 295.00 | 295.00 | 295.00 | 0.04 | 0 | 0.00 |
| smoke | GET /api/customer/addresses | 1 | 85.00 | 85.00 | 85.00 | 85.00 | 0.04 | 0 | 0.00 |
| smoke | GET /api/customer/orders | 1 | 23.00 | 23.00 | 23.00 | 23.00 | 0.04 | 0 | 0.00 |
| smoke | GET /api/customer/orders/{orderId} | 2 | 11.50 | 17.35 | 17.87 | 17.35 | 0.07 | 0 | 0.00 |
| smoke | GET /api/owner/orders | 1 | 12.00 | 12.00 | 12.00 | 12.00 | 0.04 | 0 | 0.00 |
| smoke | GET /api/restaurants | 1 | 63.00 | 63.00 | 63.00 | 63.00 | 0.04 | 0 | 0.00 |
| smoke | GET /api/restaurants/{restaurantId}/menus | 1 | 103.00 | 103.00 | 103.00 | 103.00 | 0.04 | 0 | 0.00 |
| smoke | POST /api/auth/login | 3 | 439.00 | 1563.10 | 1663.02 | 1563.10 | 0.11 | 0 | 0.00 |
| smoke | POST /api/courier/orders/{orderId}/delivery/accept | 1 | 182.00 | 182.00 | 182.00 | 182.00 | 0.04 | 0 | 0.00 |
| smoke | POST /api/courier/orders/{orderId}/delivery/delivered | 1 | 12.00 | 12.00 | 12.00 | 12.00 | 0.04 | 0 | 0.00 |
| smoke | POST /api/courier/orders/{orderId}/delivery/pickup | 1 | 14.00 | 14.00 | 14.00 | 14.00 | 0.04 | 0 | 0.00 |
| smoke | POST /api/customer/orders | 1 | 36.00 | 36.00 | 36.00 | 36.00 | 0.04 | 0 | 0.00 |
| smoke | POST /api/owner/orders/{orderId}/accept | 1 | 17.00 | 17.00 | 17.00 | 17.00 | 0.04 | 0 | 0.00 |
| smoke | POST /api/owner/orders/{orderId}/ready | 1 | 10.00 | 10.00 | 10.00 | 10.00 | 0.04 | 0 | 0.00 |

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
    "run_id": "b17324dca4db",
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

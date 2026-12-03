# MTOGO #118 load-test evidence

Environment: **local** · run: `af7b0e797474` · status: **aborted**.
Application commit: `56e6c88df72d99e1c494001f346dc973d3c18a22`. Image: `sha256:e0d7155ab79692f46a4659619bebe63e6cbf09be6af577f13903c883916b99c0`.
UTC: **2026-12-03T12:03:25.080Z – 2026-12-03T12:07:00.560Z**.
Maximum observed VUs: **6**. Requests: **247**; failed: **34**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hold_1 | GET /api/courier/delivery/active | 20 | 13.00 | 19.50 | 27.10 | 19.50 | 0.11 | 0 | 0.00 |
| hold_1 | GET /api/courier/orders/available | 10 | 11.00 | 614.15 | 1007.63 | 614.15 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/addresses | 11 | 14.00 | 114.50 | 191.70 | 114.50 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders | 11 | 12.00 | 114.00 | 184.40 | 114.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders/{orderId} | 21 | 12.00 | 19.00 | 76.60 | 19.00 | 0.12 | 0 | 0.00 |
| hold_1 | GET /api/owner/orders | 11 | 12.00 | 19.50 | 21.50 | 19.50 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants | 11 | 18.00 | 160.00 | 268.00 | 160.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants/{restaurantId}/menus | 11 | 14.00 | 152.00 | 258.40 | 152.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/auth/login | 3 | 525.00 | 2668.80 | 2859.36 | 2668.80 | 0.02 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/accept | 10 | 15.00 | 175.70 | 274.34 | 175.70 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/delivered | 10 | 15.50 | 23.95 | 27.19 | 23.95 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/pickup | 10 | 16.00 | 21.40 | 24.28 | 21.40 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/customer/orders | 11 | 18.00 | 104.50 | 169.70 | 104.50 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/accept | 11 | 13.00 | 44.50 | 64.90 | 44.50 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/ready | 10 | 13.00 | 16.00 | 16.00 | 16.00 | 0.06 | 0 | 0.00 |
| ramp_10 | GET /api/courier/delivery/active | 3 | 17.00 | 17.90 | 17.98 | 17.90 | 0.08 | 0 | 0.00 |
| ramp_10 | GET /api/courier/orders/available | 3 | 7.00 | 13.30 | 13.86 | 13.30 | 0.08 | 0 | 0.00 |
| ramp_10 | GET /api/customer/addresses | 3 | 9.00 | 55.80 | 59.96 | 55.80 | 0.08 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders | 21 | 2.00 | 14.00 | 94.00 | 13.75 | 0.59 | 19 | 90.48 |
| ramp_10 | GET /api/customer/orders/{orderId} | 3 | 10.00 | 60.40 | 64.88 | 60.40 | 0.08 | 0 | 0.00 |
| ramp_10 | GET /api/owner/orders | 2 | 14.50 | 15.85 | 15.97 | 15.85 | 0.06 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants | 3 | 20.00 | 58.70 | 62.14 | 58.70 | 0.08 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants/{restaurantId}/menus | 3 | 10.00 | 12.70 | 12.94 | 12.70 | 0.08 | 0 | 0.00 |
| ramp_10 | POST /api/auth/login | 20 | 1.50 | 608.60 | 617.72 | 616.40 | 0.56 | 13 | 65.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/accept | 3 | 19.00 | 426.70 | 462.94 | 18.70 | 0.08 | 1 | 33.33 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 2 | 312.50 | 579.35 | 603.07 | 16.00 | 0.06 | 1 | 50.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 2 | 25.50 | 36.75 | 37.75 | 36.75 | 0.06 | 0 | 0.00 |
| ramp_10 | POST /api/customer/orders | 3 | 17.00 | 18.80 | 18.96 | 18.80 | 0.08 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/accept | 2 | 9.50 | 11.75 | 11.95 | 11.75 | 0.06 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/ready | 3 | 11.00 | 13.70 | 13.94 | 13.70 | 0.08 | 0 | 0.00 |

## Completed and missing stages

- hold_1: target 1 VUs; observed 1; complete.
- ramp_10: target 10 VUs; observed 6; partial or not reached.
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
    "journeys_started": 27,
    "sessions_authenticated": 3,
    "journeys_completed": 11,
    "journeys_incomplete": 14,
    "journeys_quarantined": 3
  },
  "unfinished": 2,
  "dataset": {
    "run_id": "af7b0e797474",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 14,
    "order_states": {
      "UNDER_DELIVERY": 1,
      "READY_FOR_DELIVERY": 1,
      "DELIVERED": 11,
      "PENDING": 1
    },
    "deliveries": 12,
    "delivered": 11,
    "wrong_bonus": 0,
    "inconsistent_deliveries": 0,
    "non_synthetic_orders": 0
  }
}
```

## Grafana comparison

The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.

- hold_1: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796299285080&to=1796299585080&timezone=utc); clean hold window: False.

## Limits

- Histogram percentiles are server-side estimates; do not average percentiles.
- Grafana 5m rates overlap load levels except the last five minutes of the final hold.
- The first rolling window can include setup/healthcheck traffic absent from client measurements.
- New counter series lack a pre-increment sample; initial requests can be absent from rate estimates.
- An endpoint with fewer than 100 samples has a weak p99 estimate.
- Timeouts censor the slow tail at thirty seconds; server work may continue after a client timeout.
- One-second think time, thirty-second timeout and shared-host contention bound interpretation.

**Stopped by guard:** A managed test container was OOM-killed or stopped

Resource samples, environment.json, dataset.json, k6.log, samples.json.gz and replay.json are retained privately in the original ignored .loadtest run directory; this folder contains sanitized evidence. Credentials and identity fixtures must not be committed.

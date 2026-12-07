# MTOGO #118 load-test evidence

Environment: **local** · run: `39b04cfda9af` · status: **aborted**.
Application commit: `16dea75a9272ff0576c940b20ac50054cbd3a5dd`. Image: `sha256:597404588b7fc92d3dc4c59021337f61fae958112f8449ffa9681870abc84f74`.
UTC: **2026-12-07T19:26:54.172Z – 2026-12-07T19:37:27.578Z**.
Maximum observed VUs: **500**. Requests: **4046**; failed: **1951**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hold_1 | GET /api/courier/delivery/active | 21 | 7.00 | 11.00 | 13.40 | 11.00 | 0.12 | 0 | 0.00 |
| hold_1 | GET /api/courier/orders/available | 11 | 7.00 | 164.50 | 288.10 | 164.50 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/addresses | 11 | 8.00 | 21.50 | 27.50 | 21.50 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders | 11 | 9.00 | 14.00 | 16.40 | 14.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders/{orderId} | 21 | 7.00 | 10.00 | 21.20 | 10.00 | 0.12 | 0 | 0.00 |
| hold_1 | GET /api/owner/orders | 11 | 8.00 | 11.00 | 11.00 | 11.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants | 11 | 10.00 | 31.00 | 45.40 | 31.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants/{restaurantId}/menus | 11 | 8.00 | 60.00 | 100.00 | 60.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/auth/login | 3 | 496.00 | 1495.90 | 1584.78 | 1495.90 | 0.02 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/accept | 11 | 10.00 | 122.00 | 206.80 | 122.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/delivered | 10 | 9.50 | 12.10 | 12.82 | 12.10 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/pickup | 10 | 10.00 | 11.00 | 11.00 | 11.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/customer/orders | 11 | 12.00 | 37.00 | 56.20 | 37.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/accept | 11 | 8.00 | 12.00 | 14.40 | 12.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/ready | 11 | 9.00 | 11.00 | 11.80 | 11.00 | 0.06 | 0 | 0.00 |
| ramp_10 | GET /api/courier/delivery/active | 28 | 5.00 | 7.00 | 7.00 | 7.00 | 0.47 | 0 | 0.00 |
| ramp_10 | GET /api/courier/orders/available | 15 | 5.00 | 30.70 | 41.34 | 30.70 | 0.25 | 0 | 0.00 |
| ramp_10 | GET /api/customer/addresses | 20 | 5.00 | 7.15 | 9.43 | 7.15 | 0.33 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders | 18 | 7.00 | 50.15 | 50.83 | 50.15 | 0.30 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders/{orderId} | 32 | 5.00 | 9.90 | 38.60 | 9.90 | 0.53 | 0 | 0.00 |
| ramp_10 | GET /api/owner/orders | 17 | 5.00 | 30.40 | 34.88 | 30.40 | 0.28 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants | 21 | 7.00 | 9.00 | 9.80 | 9.00 | 0.35 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants/{restaurantId}/menus | 20 | 5.00 | 8.55 | 47.31 | 8.55 | 0.33 | 0 | 0.00 |
| ramp_10 | POST /api/auth/login | 24 | 498.50 | 534.90 | 607.84 | 534.90 | 0.40 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/accept | 14 | 8.00 | 9.35 | 9.87 | 9.35 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 14 | 7.50 | 52.40 | 54.48 | 52.40 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 15 | 11.00 | 52.30 | 52.86 | 52.30 | 0.25 | 0 | 0.00 |
| ramp_10 | POST /api/customer/orders | 19 | 10.00 | 19.00 | 55.00 | 19.00 | 0.32 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/accept | 17 | 6.00 | 7.00 | 7.00 | 7.00 | 0.28 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/ready | 16 | 5.50 | 8.00 | 8.00 | 8.00 | 0.27 | 0 | 0.00 |
| hold_10 | GET /api/courier/delivery/active | 147 | 4.00 | 7.00 | 7.54 | 7.00 | 1.23 | 0 | 0.00 |
| hold_10 | GET /api/courier/orders/available | 75 | 5.00 | 7.00 | 25.78 | 7.00 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/customer/addresses | 74 | 5.00 | 6.00 | 27.17 | 6.00 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders | 74 | 4.00 | 7.00 | 12.05 | 7.00 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders/{orderId} | 148 | 4.00 | 6.00 | 8.53 | 6.00 | 1.23 | 0 | 0.00 |
| hold_10 | GET /api/owner/orders | 75 | 4.00 | 7.30 | 12.90 | 7.30 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/restaurants | 74 | 6.00 | 9.00 | 22.07 | 9.00 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/restaurants/{restaurantId}/menus | 74 | 4.00 | 6.00 | 8.89 | 6.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/auth/login | 3 | 508.00 | 515.20 | 515.84 | 515.20 | 0.03 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/accept | 75 | 6.00 | 9.00 | 25.56 | 9.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 74 | 6.00 | 8.00 | 10.27 | 8.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 74 | 6.00 | 9.35 | 11.27 | 9.35 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/customer/orders | 74 | 8.00 | 10.00 | 11.27 | 10.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/accept | 74 | 5.00 | 7.00 | 8.27 | 7.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/ready | 74 | 5.00 | 7.00 | 12.54 | 7.00 | 0.62 | 0 | 0.00 |
| ramp_100 | GET /api/courier/delivery/active | 13 | 397.00 | 20278.40 | 20374.88 | 9139.00 | 0.22 | 2 | 15.38 |
| ramp_100 | GET /api/courier/orders/available | 7 | 505.00 | 16571.70 | 18825.54 | 16571.70 | 0.12 | 0 | 0.00 |
| ramp_100 | GET /api/customer/addresses | 6 | 208.00 | 5422.75 | 6763.75 | 5422.75 | 0.10 | 0 | 0.00 |
| ramp_100 | GET /api/customer/orders | 26 | 95.50 | 621.25 | 2567.25 | 2567.25 | 0.43 | 20 | 76.92 |
| ramp_100 | GET /api/customer/orders/{orderId} | 12 | 247.00 | 16888.30 | 17862.46 | 16888.30 | 0.20 | 0 | 0.00 |
| ramp_100 | GET /api/owner/orders | 6 | 450.50 | 17168.75 | 19906.55 | 5683.40 | 0.10 | 1 | 16.67 |
| ramp_100 | GET /api/restaurants | 10 | 1854.50 | 20207.55 | 20272.71 | 14225.20 | 0.17 | 2 | 20.00 |
| ramp_100 | GET /api/restaurants/{restaurantId}/menus | 7 | 77.00 | 23794.40 | 28762.88 | 7175.75 | 0.12 | 1 | 14.29 |
| ramp_100 | POST /api/auth/login | 97 | 18675.00 | 26700.20 | 27419.88 | 26785.00 | 1.62 | 28 | 28.87 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/accept | 7 | 391.00 | 25592.40 | 29120.88 | 12976.75 | 0.12 | 1 | 14.29 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/delivered | 6 | 249.00 | 12283.50 | 12464.70 | 12283.50 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/pickup | 6 | 196.50 | 23051.00 | 28611.80 | 1798.00 | 0.10 | 1 | 16.67 |
| ramp_100 | POST /api/customer/orders | 7 | 402.00 | 27149.90 | 29431.58 | 1114.80 | 0.12 | 2 | 28.57 |
| ramp_100 | POST /api/owner/orders/{orderId}/accept | 6 | 399.00 | 7825.00 | 9089.80 | 7825.00 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/owner/orders/{orderId}/ready | 7 | 200.00 | 3144.70 | 3197.74 | 3144.70 | 0.12 | 0 | 0.00 |
| hold_100 | GET /api/courier/delivery/active | 3 | 20197.00 | 20210.50 | 20211.70 | 20212.00 | 0.03 | 2 | 66.67 |
| hold_100 | GET /api/customer/addresses | 3 | 20301.00 | 20759.10 | 20799.82 | 20810.00 | 0.03 | 2 | 66.67 |
| hold_100 | GET /api/customer/orders | 438 | 88.50 | 287.15 | 12646.55 | 20259.85 | 3.65 | 436 | 99.54 |
| hold_100 | GET /api/restaurants | 37 | 20196.00 | 30001.20 | 30004.56 | 19900.00 | 0.31 | 31 | 83.78 |
| hold_100 | GET /api/restaurants/{restaurantId}/menus | 8 | 20194.50 | 26674.95 | 29335.79 | 20257.00 | 0.07 | 5 | 62.50 |
| hold_100 | POST /api/auth/login | 422 | 20228.50 | 28495.95 | 29293.95 | 29022.80 | 3.52 | 265 | 62.80 |
| hold_100 | POST /api/courier/orders/{orderId}/delivery/accept | 1 | 30005.00 | 30005.00 | 30005.00 | — | 0.01 | 1 | 100.00 |
| ramp_500 | GET /api/customer/orders | 172 | 198.00 | 7505.10 | 10005.03 | — | 2.87 | 172 | 100.00 |
| ramp_500 | GET /api/restaurants | 24 | 20188.00 | 20694.40 | 21000.69 | 19994.00 | 0.40 | 23 | 95.83 |
| ramp_500 | GET /api/restaurants/{restaurantId}/menus | 1 | 20302.00 | 20302.00 | 20302.00 | — | 0.02 | 1 | 100.00 |
| ramp_500 | POST /api/auth/login | 532 | 20399.50 | 27991.70 | 29260.17 | 29302.80 | 8.87 | 455 | 85.53 |
| ramp_500 | POST /api/customer/orders | 1 | 20199.00 | 20199.00 | 20199.00 | — | 0.02 | 1 | 100.00 |
| hold_500 | GET /api/customer/orders | 18 | 13996.00 | 17062.55 | 17794.91 | — | 0.54 | 18 | 100.00 |
| hold_500 | GET /api/restaurants | 2 | 24501.00 | 28376.40 | 28720.88 | — | 0.06 | 2 | 100.00 |
| hold_500 | POST /api/auth/login | 507 | 30000.00 | 30007.70 | 30011.00 | 28978.05 | 15.18 | 479 | 94.48 |

## Completed and missing stages

- hold_1: target 1 VUs; observed 1; complete.
- ramp_10: target 10 VUs; observed 9; complete.
- hold_10: target 10 VUs; observed 10; complete.
- ramp_100: target 100 VUs; observed 99; complete.
- hold_100: target 100 VUs; observed 100; complete.
- ramp_500: target 500 VUs; observed 499; complete.
- hold_500: target 500 VUs; observed 500; partial or not reached.
- ramp_1000: target 1000 VUs; observed 0; partial or not reached.
- hold_1000: target 1000 VUs; observed 0; partial or not reached.
- ramp_down: target 0 VUs; observed 0; partial or not reached.

## Journey counters and database audit

```json
{
  "journeys": {
    "journeys_started": 1864,
    "sessions_authenticated": 71,
    "journeys_completed": 102,
    "journeys_incomplete": 1295,
    "journeys_quarantined": 10
  },
  "unfinished": 467,
  "dataset": {
    "run_id": "39b04cfda9af",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 109,
    "order_states": {
      "READY_FOR_DELIVERY": 3,
      "UNDER_DELIVERY": 1,
      "DELIVERED": 104,
      "PENDING": 1
    },
    "deliveries": 107,
    "delivered": 104,
    "wrong_bonus": 0,
    "inconsistent_deliveries": 0,
    "non_synthetic_orders": 0
  }
}
```

## Grafana comparison

The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.

- hold_1: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796671494172&to=1796671794172&timezone=utc); clean hold window: False.
- hold_10: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796671674172&to=1796671974172&timezone=utc); clean hold window: False.
- hold_100: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796671854172&to=1796672154172&timezone=utc); clean hold window: False.
- hold_500: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796671947578&to=1796672247578&timezone=utc); clean hold window: False.

## Limits

- Histogram percentiles are server-side estimates; do not average percentiles.
- Classic histograms cannot resolve quantiles beyond their largest finite bucket; inspect the saved bucket rates.
- Grafana 5m rates overlap load levels except the last five minutes of the final hold.
- The first rolling window can include setup/healthcheck traffic absent from client measurements.
- New counter series lack a pre-increment sample; initial requests can be absent from rate estimates.
- An endpoint with fewer than 100 samples has a weak p99 estimate.
- Timeouts censor the slow tail at thirty seconds; server work may continue after a client timeout.
- One-second think time, thirty-second timeout and shared-host contention bound interpretation.

**Stopped by guard:** Collector interrupted or failed: KeyboardInterrupt: 

Resource samples, environment.json, dataset.json, k6.log, samples.json.gz and replay.json are retained privately in this run directory. Credentials and identity fixtures must not be committed.

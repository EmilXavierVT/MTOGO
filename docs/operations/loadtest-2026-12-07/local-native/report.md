# MTOGO #118 load-test evidence

Environment: **local** · run: `ad4a5875f8bb` · status: **completed**.
Application commit: `523abdaf21a2fce62cc87b522aff9132eb5a9d04`. Image: `sha256:2c2430ce5d4a7bca088f4b392729f07ceb5c1653ad3b1a44ebb92e00f1679e68`.
UTC: **2026-12-07T19:48:03.958Z – 2026-12-07T20:08:35.121Z**.
Maximum observed VUs: **1000**. Requests: **21068**; failed: **18968**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hold_1 | GET /api/courier/delivery/active | 21 | 6.00 | 10.00 | 10.00 | 10.00 | 0.12 | 0 | 0.00 |
| hold_1 | GET /api/courier/orders/available | 11 | 8.00 | 195.50 | 341.50 | 195.50 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/addresses | 11 | 8.00 | 45.00 | 73.80 | 45.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders | 11 | 9.00 | 17.50 | 22.70 | 17.50 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders/{orderId} | 21 | 7.00 | 9.00 | 17.80 | 9.00 | 0.12 | 0 | 0.00 |
| hold_1 | GET /api/owner/orders | 11 | 8.00 | 10.00 | 10.00 | 10.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants | 11 | 11.00 | 19.00 | 23.80 | 19.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants/{restaurantId}/menus | 11 | 7.00 | 23.00 | 33.40 | 23.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/auth/login | 3 | 438.00 | 1417.20 | 1504.24 | 1417.20 | 0.02 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/accept | 11 | 10.00 | 109.50 | 187.50 | 109.50 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/delivered | 10 | 9.50 | 13.00 | 13.00 | 13.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/pickup | 11 | 11.00 | 12.50 | 13.70 | 12.50 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/customer/orders | 11 | 11.00 | 69.00 | 113.00 | 69.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/accept | 11 | 8.00 | 9.50 | 9.90 | 9.50 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/ready | 11 | 8.00 | 19.50 | 27.10 | 19.50 | 0.06 | 0 | 0.00 |
| ramp_10 | GET /api/courier/delivery/active | 28 | 5.00 | 8.00 | 25.52 | 8.00 | 0.47 | 0 | 0.00 |
| ramp_10 | GET /api/courier/orders/available | 15 | 7.00 | 67.40 | 71.88 | 67.40 | 0.25 | 0 | 0.00 |
| ramp_10 | GET /api/customer/addresses | 20 | 5.00 | 6.00 | 6.00 | 6.00 | 0.33 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders | 18 | 7.00 | 56.60 | 59.32 | 56.60 | 0.30 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders/{orderId} | 32 | 6.00 | 16.20 | 32.59 | 16.20 | 0.53 | 0 | 0.00 |
| ramp_10 | GET /api/owner/orders | 17 | 6.00 | 18.20 | 50.84 | 18.20 | 0.28 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants | 21 | 7.00 | 9.00 | 47.40 | 9.00 | 0.35 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants/{restaurantId}/menus | 20 | 6.00 | 50.25 | 54.05 | 50.25 | 0.33 | 0 | 0.00 |
| ramp_10 | POST /api/auth/login | 24 | 496.50 | 536.10 | 563.10 | 536.10 | 0.40 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/accept | 14 | 8.50 | 10.70 | 11.74 | 10.70 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 14 | 8.00 | 44.10 | 47.22 | 44.10 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 14 | 7.00 | 37.70 | 38.74 | 37.70 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/customer/orders | 19 | 9.00 | 10.10 | 10.82 | 10.10 | 0.32 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/accept | 17 | 6.00 | 9.00 | 9.00 | 9.00 | 0.28 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/ready | 16 | 6.00 | 15.75 | 36.75 | 15.75 | 0.27 | 0 | 0.00 |
| hold_10 | GET /api/courier/delivery/active | 147 | 4.00 | 7.00 | 9.00 | 7.00 | 1.23 | 0 | 0.00 |
| hold_10 | GET /api/courier/orders/available | 75 | 5.00 | 8.30 | 47.72 | 8.30 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/customer/addresses | 74 | 5.00 | 7.00 | 8.00 | 7.00 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders | 74 | 4.00 | 7.35 | 24.12 | 7.35 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders/{orderId} | 148 | 4.00 | 6.00 | 7.53 | 6.00 | 1.23 | 0 | 0.00 |
| hold_10 | GET /api/owner/orders | 75 | 4.00 | 6.00 | 6.26 | 6.00 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/restaurants | 74 | 6.00 | 8.00 | 8.27 | 8.00 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/restaurants/{restaurantId}/menus | 74 | 4.00 | 6.00 | 16.18 | 6.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/auth/login | 3 | 507.00 | 568.20 | 573.64 | 568.20 | 0.03 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/accept | 75 | 6.00 | 9.00 | 24.04 | 9.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 74 | 6.00 | 8.00 | 9.00 | 8.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 74 | 6.00 | 9.00 | 11.81 | 9.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/customer/orders | 74 | 8.00 | 11.00 | 11.27 | 11.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/accept | 74 | 5.00 | 7.00 | 7.81 | 7.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/ready | 74 | 5.00 | 7.00 | 11.70 | 7.00 | 0.62 | 0 | 0.00 |
| ramp_100 | GET /api/courier/delivery/active | 12 | 247.00 | 16733.15 | 24691.43 | 7344.50 | 0.20 | 1 | 8.33 |
| ramp_100 | GET /api/courier/orders/available | 6 | 494.50 | 16668.50 | 19408.90 | 5271.60 | 0.10 | 1 | 16.67 |
| ramp_100 | GET /api/customer/addresses | 7 | 200.00 | 11885.80 | 14692.36 | 11885.80 | 0.12 | 0 | 0.00 |
| ramp_100 | GET /api/customer/orders | 24 | 95.50 | 2343.95 | 10940.63 | 10190.30 | 0.40 | 17 | 70.83 |
| ramp_100 | GET /api/customer/orders/{orderId} | 12 | 201.50 | 20404.15 | 20407.23 | 13056.00 | 0.20 | 1 | 8.33 |
| ramp_100 | GET /api/owner/orders | 6 | 496.00 | 16003.00 | 19283.80 | 3078.40 | 0.10 | 1 | 16.67 |
| ramp_100 | GET /api/restaurants | 10 | 1745.50 | 25628.70 | 29125.74 | 11680.30 | 0.17 | 3 | 30.00 |
| ramp_100 | GET /api/restaurants/{restaurantId}/menus | 7 | 100.00 | 6130.00 | 7308.40 | 6130.00 | 0.12 | 0 | 0.00 |
| ramp_100 | POST /api/auth/login | 94 | 18804.50 | 27422.10 | 28320.99 | 27729.55 | 1.57 | 22 | 23.40 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/accept | 6 | 550.00 | 13901.50 | 16141.90 | 13901.50 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/delivered | 5 | 102.00 | 509.40 | 572.28 | 509.40 | 0.08 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/pickup | 6 | 211.00 | 30001.75 | 30001.95 | 280.30 | 0.10 | 2 | 33.33 |
| ramp_100 | POST /api/customer/orders | 7 | 695.00 | 21749.00 | 26913.80 | 5237.25 | 0.12 | 1 | 14.29 |
| ramp_100 | POST /api/owner/orders/{orderId}/accept | 6 | 299.00 | 5294.00 | 5372.40 | 5294.00 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/owner/orders/{orderId}/ready | 7 | 308.00 | 21368.00 | 25539.20 | 8226.25 | 0.12 | 1 | 14.29 |
| hold_100 | GET /api/courier/delivery/active | 1 | 20404.00 | 20404.00 | 20404.00 | 20404.00 | 0.01 | 0 | 0.00 |
| hold_100 | GET /api/customer/addresses | 1 | 20795.00 | 20795.00 | 20795.00 | 20795.00 | 0.01 | 0 | 0.00 |
| hold_100 | GET /api/customer/orders | 1059 | 95.00 | 284.80 | 402.00 | — | 8.82 | 1059 | 100.00 |
| hold_100 | GET /api/restaurants | 35 | 20188.00 | 30000.00 | 30002.64 | 20266.85 | 0.29 | 27 | 77.14 |
| hold_100 | GET /api/restaurants/{restaurantId}/menus | 7 | 20293.00 | 20460.10 | 20482.42 | 20099.00 | 0.06 | 6 | 85.71 |
| hold_100 | POST /api/auth/login | 432 | 20204.50 | 28793.00 | 29304.69 | 29189.40 | 3.60 | 279 | 64.58 |
| hold_100 | POST /api/courier/orders/{orderId}/delivery/pickup | 1 | 20195.00 | 20195.00 | 20195.00 | — | 0.01 | 1 | 100.00 |
| hold_100 | POST /api/customer/orders | 2 | 20243.00 | 20281.70 | 20285.14 | — | 0.02 | 2 | 100.00 |
| ramp_500 | GET /api/customer/orders | 303 | 191.00 | 6692.00 | 8189.00 | — | 5.05 | 303 | 100.00 |
| ramp_500 | GET /api/restaurants | 29 | 20296.00 | 30001.20 | 30002.00 | — | 0.48 | 29 | 100.00 |
| ramp_500 | GET /api/restaurants/{restaurantId}/menus | 2 | 20299.50 | 20389.95 | 20397.99 | — | 0.03 | 2 | 100.00 |
| ramp_500 | POST /api/auth/login | 527 | 20309.00 | 28290.40 | 29764.04 | 29585.75 | 8.78 | 455 | 86.34 |
| hold_500 | GET /api/customer/orders | 99 | 14407.00 | 24081.40 | 26801.68 | — | 0.82 | 99 | 100.00 |
| hold_500 | GET /api/restaurants | 11 | 30002.00 | 30003.50 | 30003.90 | 26694.00 | 0.09 | 10 | 90.91 |
| hold_500 | GET /api/restaurants/{restaurantId}/menus | 1 | 30003.00 | 30003.00 | 30003.00 | — | 0.01 | 1 | 100.00 |
| hold_500 | POST /api/auth/login | 1932 | 30001.00 | 30006.00 | 30010.00 | 29174.15 | 16.10 | 1888 | 97.72 |
| ramp_1000 | GET /api/customer/orders | 27 | 28495.00 | 30005.50 | 30007.00 | — | 0.45 | 27 | 100.00 |
| ramp_1000 | GET /api/restaurants | 6 | 30001.50 | 30006.50 | 30007.70 | — | 0.10 | 6 | 100.00 |
| ramp_1000 | POST /api/auth/login | 1190 | 30002.00 | 30007.00 | 30011.00 | — | 19.83 | 1190 | 100.00 |
| hold_1000 | GET /api/customer/orders | 127 | 30002.00 | 30006.00 | 30011.00 | — | 0.35 | 127 | 100.00 |
| hold_1000 | GET /api/restaurants | 34 | 30002.00 | 30007.35 | 30009.34 | — | 0.09 | 34 | 100.00 |
| hold_1000 | POST /api/auth/login | 11431 | 30002.00 | 30009.00 | 30011.00 | — | 31.75 | 11431 | 100.00 |
| ramp_down | GET /api/customer/orders | 22 | 30002.00 | 30006.00 | 30006.00 | — | 0.37 | 22 | 100.00 |
| ramp_down | GET /api/restaurants | 6 | 30001.00 | 30001.75 | 30001.95 | — | 0.10 | 6 | 100.00 |
| ramp_down | POST /api/auth/login | 1667 | 30002.00 | 30008.00 | 30011.00 | — | 27.78 | 1667 | 100.00 |
| drain | GET /api/customer/orders | 11 | 30002.00 | 30006.50 | 30009.30 | — | 0.35 | 11 | 100.00 |
| drain | GET /api/restaurants | 3 | 30002.00 | 30008.30 | 30008.86 | — | 0.10 | 3 | 100.00 |
| drain | POST /api/auth/login | 233 | 30002.00 | 30009.00 | 30012.68 | — | 7.48 | 233 | 100.00 |

## Completed and missing stages

- hold_1: target 1 VUs; observed 1; complete.
- ramp_10: target 10 VUs; observed 9; complete.
- hold_10: target 10 VUs; observed 10; complete.
- ramp_100: target 100 VUs; observed 99; complete.
- hold_100: target 100 VUs; observed 100; complete.
- ramp_500: target 500 VUs; observed 499; complete.
- hold_500: target 500 VUs; observed 500; complete.
- ramp_1000: target 1000 VUs; observed 999; complete.
- hold_1000: target 1000 VUs; observed 1000; complete.
- ramp_down: target 0 VUs; observed 1000; complete.
- drain: target 0 VUs; observed 248; complete.

## Journey counters and database audit

```json
{
  "journeys": {
    "journeys_started": 17406,
    "sessions_authenticated": 75,
    "journeys_completed": 102,
    "journeys_incomplete": 17272,
    "journeys_quarantined": 11
  },
  "unfinished": 32,
  "dataset": {
    "run_id": "ad4a5875f8bb",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 110,
    "order_states": {
      "READY_FOR_DELIVERY": 4,
      "DELIVERED": 103,
      "ACCEPTED": 1,
      "PENDING": 2
    },
    "deliveries": 106,
    "delivered": 103,
    "wrong_bonus": 0,
    "inconsistent_deliveries": 0,
    "non_synthetic_orders": 0
  }
}
```

## Grafana comparison

The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.

- hold_1: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796672763958&to=1796673063958&timezone=utc); clean hold window: False.
- hold_10: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796672943958&to=1796673243958&timezone=utc); clean hold window: False.
- hold_100: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796673123958&to=1796673423958&timezone=utc); clean hold window: False.
- hold_500: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796673303958&to=1796673603958&timezone=utc); clean hold window: False.
- hold_1000: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796673723958&to=1796674023958&timezone=utc); clean hold window: True.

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

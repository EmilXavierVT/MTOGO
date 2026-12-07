# MTOGO #118 load-test evidence

Environment: **droplet** · run: `ccab9c1aa52c` · status: **completed**.
Application commit: `16dea75a9272ff0576c940b20ac50054cbd3a5dd`. Image: `sha256:7fc51033e2587cdf622b9fbe70220dcd464dd8ac60df0f36dc3425c12d9cd414`.
UTC: **2026-12-07T19:01:04.860Z – 2026-12-07T19:21:38.769Z**.
Maximum observed VUs: **1000**. Requests: **19471**; failed: **17448**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hold_1 | GET /api/courier/delivery/active | 19 | 57.00 | 77.40 | 109.08 | 77.40 | 0.11 | 0 | 0.00 |
| hold_1 | GET /api/courier/orders/available | 10 | 52.00 | 879.50 | 1415.90 | 879.50 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/addresses | 10 | 60.50 | 200.95 | 276.19 | 200.95 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders | 10 | 61.50 | 94.85 | 97.37 | 94.85 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders/{orderId} | 19 | 52.00 | 116.90 | 123.38 | 116.90 | 0.11 | 0 | 0.00 |
| hold_1 | GET /api/owner/orders | 10 | 63.00 | 118.20 | 148.44 | 118.20 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants | 10 | 68.50 | 195.40 | 270.28 | 195.40 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants/{restaurantId}/menus | 10 | 62.00 | 253.85 | 364.37 | 253.85 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/auth/login | 3 | 665.00 | 4786.10 | 5152.42 | 4786.10 | 0.02 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/accept | 10 | 64.00 | 527.95 | 783.19 | 527.95 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/delivered | 9 | 60.00 | 73.80 | 76.36 | 73.80 | 0.05 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/pickup | 10 | 65.50 | 87.70 | 92.74 | 87.70 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/customer/orders | 10 | 61.50 | 249.10 | 365.02 | 249.10 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/accept | 10 | 62.00 | 86.20 | 87.64 | 86.20 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/ready | 10 | 62.00 | 136.75 | 145.75 | 136.75 | 0.06 | 0 | 0.00 |
| ramp_10 | GET /api/courier/delivery/active | 25 | 59.00 | 123.80 | 161.92 | 123.80 | 0.42 | 0 | 0.00 |
| ramp_10 | GET /api/courier/orders/available | 14 | 49.50 | 123.55 | 151.11 | 123.55 | 0.23 | 0 | 0.00 |
| ramp_10 | GET /api/customer/addresses | 18 | 55.00 | 103.10 | 112.62 | 103.10 | 0.30 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders | 17 | 59.00 | 153.80 | 172.36 | 153.80 | 0.28 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders/{orderId} | 28 | 57.00 | 110.05 | 133.52 | 110.05 | 0.47 | 0 | 0.00 |
| ramp_10 | GET /api/owner/orders | 16 | 48.50 | 115.50 | 116.70 | 115.50 | 0.27 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants | 20 | 62.00 | 88.95 | 103.39 | 88.95 | 0.33 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants/{restaurantId}/menus | 18 | 61.50 | 144.70 | 170.54 | 144.70 | 0.30 | 0 | 0.00 |
| ramp_10 | POST /api/auth/login | 24 | 708.50 | 1271.90 | 1369.85 | 1271.90 | 0.40 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/accept | 13 | 60.00 | 142.00 | 149.20 | 142.00 | 0.22 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 14 | 59.00 | 109.75 | 133.15 | 109.75 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 13 | 64.00 | 129.80 | 140.36 | 129.80 | 0.22 | 0 | 0.00 |
| ramp_10 | POST /api/customer/orders | 18 | 63.00 | 188.90 | 247.38 | 188.90 | 0.30 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/accept | 14 | 49.50 | 81.25 | 89.05 | 81.25 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/ready | 14 | 53.50 | 107.55 | 114.31 | 107.55 | 0.23 | 0 | 0.00 |
| hold_10 | GET /api/courier/delivery/active | 139 | 50.00 | 98.30 | 111.58 | 98.30 | 1.16 | 0 | 0.00 |
| hold_10 | GET /api/courier/orders/available | 70 | 51.00 | 84.60 | 130.09 | 84.60 | 0.58 | 0 | 0.00 |
| hold_10 | GET /api/customer/addresses | 70 | 50.00 | 102.05 | 151.19 | 102.05 | 0.58 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders | 71 | 52.00 | 89.50 | 98.70 | 89.50 | 0.59 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders/{orderId} | 140 | 50.00 | 93.40 | 111.44 | 93.40 | 1.17 | 0 | 0.00 |
| hold_10 | GET /api/owner/orders | 70 | 52.00 | 95.05 | 128.02 | 95.05 | 0.58 | 0 | 0.00 |
| hold_10 | GET /api/restaurants | 70 | 53.50 | 122.20 | 139.00 | 122.20 | 0.58 | 0 | 0.00 |
| hold_10 | GET /api/restaurants/{restaurantId}/menus | 72 | 55.00 | 94.45 | 126.88 | 94.45 | 0.60 | 0 | 0.00 |
| hold_10 | POST /api/auth/login | 3 | 846.00 | 952.20 | 961.64 | 952.20 | 0.03 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/accept | 71 | 58.00 | 118.00 | 148.00 | 118.00 | 0.59 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 69 | 54.00 | 98.60 | 117.36 | 98.60 | 0.57 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 69 | 55.00 | 93.00 | 162.12 | 93.00 | 0.57 | 0 | 0.00 |
| hold_10 | POST /api/customer/orders | 70 | 60.50 | 103.10 | 143.60 | 103.10 | 0.58 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/accept | 72 | 51.50 | 80.30 | 123.03 | 80.30 | 0.60 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/ready | 70 | 51.50 | 100.55 | 118.34 | 100.55 | 0.58 | 0 | 0.00 |
| ramp_100 | GET /api/courier/delivery/active | 14 | 94.00 | 23559.50 | 28712.70 | 7587.95 | 0.23 | 2 | 14.29 |
| ramp_100 | GET /api/courier/orders/available | 6 | 205.50 | 3662.25 | 4327.65 | 3662.25 | 0.10 | 0 | 0.00 |
| ramp_100 | GET /api/customer/addresses | 6 | 163.00 | 526.75 | 585.35 | 526.75 | 0.10 | 0 | 0.00 |
| ramp_100 | GET /api/customer/orders | 25 | 92.00 | 14164.60 | 27024.80 | 14164.60 | 0.42 | 20 | 80.00 |
| ramp_100 | GET /api/customer/orders/{orderId} | 14 | 237.50 | 20235.25 | 20440.65 | 6459.70 | 0.23 | 2 | 14.29 |
| ramp_100 | GET /api/owner/orders | 6 | 160.00 | 4572.25 | 5484.05 | 4572.25 | 0.10 | 0 | 0.00 |
| ramp_100 | GET /api/restaurants | 12 | 14174.50 | 28786.95 | 29759.79 | 24514.40 | 0.20 | 3 | 25.00 |
| ramp_100 | GET /api/restaurants/{restaurantId}/menus | 6 | 140.50 | 27528.25 | 29507.25 | 151.35 | 0.10 | 2 | 33.33 |
| ramp_100 | POST /api/auth/login | 94 | 17396.00 | 26156.40 | 26835.18 | 26235.45 | 1.57 | 16 | 17.02 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/accept | 6 | 139.50 | 12811.25 | 15605.45 | 12811.25 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/delivered | 6 | 153.00 | 4654.50 | 5497.30 | 4654.50 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/pickup | 6 | 161.50 | 3820.75 | 4678.55 | 3820.75 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/customer/orders | 6 | 198.00 | 4404.50 | 4486.50 | 4404.50 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/owner/orders/{orderId}/accept | 6 | 93.00 | 13817.25 | 14464.25 | 13817.25 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/owner/orders/{orderId}/ready | 8 | 235.00 | 26535.55 | 29309.51 | 378.25 | 0.13 | 2 | 25.00 |
| hold_100 | GET /api/customer/addresses | 1 | 20130.00 | 20130.00 | 20130.00 | — | 0.01 | 1 | 100.00 |
| hold_100 | GET /api/customer/orders | 387 | 93.00 | 104.70 | 118.52 | — | 3.23 | 387 | 100.00 |
| hold_100 | GET /api/restaurants | 49 | 20092.00 | 30002.60 | 30004.04 | 20059.75 | 0.41 | 39 | 79.59 |
| hold_100 | GET /api/restaurants/{restaurantId}/menus | 10 | 20084.00 | 25549.70 | 29111.54 | 20054.00 | 0.08 | 9 | 90.00 |
| hold_100 | POST /api/auth/login | 390 | 20156.00 | 28105.40 | 28830.56 | 28504.50 | 3.25 | 214 | 54.87 |
| ramp_500 | GET /api/customer/addresses | 1 | 20105.00 | 20105.00 | 20105.00 | — | 0.02 | 1 | 100.00 |
| ramp_500 | GET /api/customer/orders | 124 | 99.50 | 8585.85 | 12144.39 | — | 2.07 | 124 | 100.00 |
| ramp_500 | GET /api/restaurants | 41 | 20110.00 | 30003.00 | 30007.40 | 20070.00 | 0.68 | 36 | 87.80 |
| ramp_500 | GET /api/restaurants/{restaurantId}/menus | 7 | 20174.00 | 30004.40 | 30004.88 | 18093.00 | 0.12 | 6 | 85.71 |
| ramp_500 | POST /api/auth/login | 478 | 20149.50 | 28381.40 | 29915.30 | 29694.00 | 7.97 | 397 | 83.05 |
| hold_500 | GET /api/customer/orders | 51 | 16987.00 | 30004.00 | 30006.00 | — | 0.42 | 51 | 100.00 |
| hold_500 | GET /api/restaurants | 26 | 30003.00 | 30008.75 | 30010.50 | 19884.00 | 0.22 | 25 | 96.15 |
| hold_500 | GET /api/restaurants/{restaurantId}/menus | 2 | 28658.00 | 29872.10 | 29980.02 | — | 0.02 | 2 | 100.00 |
| hold_500 | POST /api/auth/login | 1855 | 30002.00 | 30007.00 | 30010.00 | 29962.10 | 15.46 | 1833 | 98.81 |
| ramp_1000 | GET /api/customer/orders | 16 | 28859.50 | 30002.00 | 30002.00 | — | 0.27 | 16 | 100.00 |
| ramp_1000 | GET /api/restaurants | 16 | 30003.00 | 30006.25 | 30006.85 | — | 0.27 | 16 | 100.00 |
| ramp_1000 | POST /api/auth/login | 1145 | 30002.00 | 30008.00 | 30010.00 | — | 19.08 | 1145 | 100.00 |
| hold_1000 | GET /api/customer/orders | 78 | 30002.00 | 30007.15 | 30010.23 | — | 0.22 | 78 | 100.00 |
| hold_1000 | GET /api/restaurants | 90 | 30002.00 | 30007.55 | 30009.11 | — | 0.25 | 90 | 100.00 |
| hold_1000 | POST /api/auth/login | 11090 | 30002.00 | 30008.00 | 30010.00 | — | 30.81 | 11090 | 100.00 |
| ramp_down | GET /api/customer/orders | 13 | 30001.00 | 30007.00 | 30007.00 | — | 0.22 | 13 | 100.00 |
| ramp_down | GET /api/restaurants | 14 | 30002.00 | 30004.35 | 30004.87 | — | 0.23 | 14 | 100.00 |
| ramp_down | POST /api/auth/login | 1603 | 30002.00 | 30007.00 | 30009.00 | — | 26.72 | 1603 | 100.00 |
| drain | GET /api/customer/orders | 7 | 30002.00 | 30002.00 | 30002.00 | — | 0.21 | 7 | 100.00 |
| drain | GET /api/restaurants | 8 | 30003.00 | 30007.60 | 30008.72 | — | 0.24 | 8 | 100.00 |
| drain | POST /api/auth/login | 196 | 30002.00 | 30008.00 | 30010.00 | — | 5.78 | 196 | 100.00 |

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
- drain: target 0 VUs; observed 232; complete.

## Journey counters and database audit

```json
{
  "journeys": {
    "journeys_started": 16851,
    "sessions_authenticated": 87,
    "journeys_completed": 97,
    "journeys_incomplete": 16713,
    "journeys_quarantined": 7
  },
  "unfinished": 41,
  "dataset": {
    "run_id": "ccab9c1aa52c",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 104,
    "order_states": {
      "READY_FOR_DELIVERY": 2,
      "DELIVERED": 98,
      "ACCEPTED": 2,
      "PENDING": 2
    },
    "deliveries": 100,
    "delivered": 98,
    "wrong_bonus": 0,
    "inconsistent_deliveries": 0,
    "non_synthetic_orders": 0
  }
}
```

## Grafana comparison

The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.

- hold_1: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796669944860&to=1796670244860&timezone=utc); clean hold window: False.
- hold_10: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796670124860&to=1796670424860&timezone=utc); clean hold window: False.
- hold_100: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796670304860&to=1796670604860&timezone=utc); clean hold window: False.
- hold_500: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796670484860&to=1796670784860&timezone=utc); clean hold window: False.
- hold_1000: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796670904860&to=1796671204860&timezone=utc); clean hold window: True.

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

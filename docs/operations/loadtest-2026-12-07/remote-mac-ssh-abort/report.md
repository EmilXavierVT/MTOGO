# MTOGO #118 load-test evidence

Environment: **droplet** · run: `b48553abd202` · status: **aborted**.
Application commit: `65d6ef2184f93fcdc6e35ff1648da4fca49e5634`. Image: `sha256:ffcea6881174b0b4cfea70a5455080186a06459538bbf6f311512a90c6c7ac1a`.
UTC: **2026-12-07T17:47:49.610Z – 2026-12-07T18:00:12.947Z**.
Maximum observed VUs: **665**. Requests: **7879**; failed: **5848**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hold_1 | GET /api/courier/delivery/active | 19 | 52.00 | 62.90 | 69.38 | 62.90 | 0.11 | 0 | 0.00 |
| hold_1 | GET /api/courier/orders/available | 10 | 50.50 | 755.70 | 1207.14 | 755.70 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/addresses | 10 | 53.50 | 189.55 | 261.91 | 189.55 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders | 10 | 59.00 | 68.60 | 72.92 | 68.60 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders/{orderId} | 20 | 59.50 | 109.85 | 137.97 | 109.85 | 0.11 | 0 | 0.00 |
| hold_1 | GET /api/owner/orders | 10 | 52.50 | 79.65 | 95.13 | 79.65 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants | 10 | 60.50 | 233.15 | 309.83 | 233.15 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants/{restaurantId}/menus | 10 | 55.00 | 225.75 | 328.35 | 225.75 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/auth/login | 3 | 695.00 | 3566.00 | 3821.20 | 3566.00 | 0.02 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/accept | 10 | 57.00 | 515.60 | 807.92 | 515.60 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/delivered | 10 | 62.50 | 183.75 | 207.15 | 183.75 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/pickup | 10 | 62.50 | 77.40 | 80.28 | 77.40 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/customer/orders | 10 | 63.00 | 264.55 | 387.31 | 264.55 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/accept | 10 | 60.00 | 74.20 | 75.64 | 74.20 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/ready | 10 | 55.50 | 64.10 | 64.82 | 64.10 | 0.06 | 0 | 0.00 |
| ramp_10 | GET /api/courier/delivery/active | 25 | 50.00 | 103.20 | 130.08 | 103.20 | 0.42 | 0 | 0.00 |
| ramp_10 | GET /api/courier/orders/available | 14 | 53.50 | 78.95 | 98.19 | 78.95 | 0.23 | 0 | 0.00 |
| ramp_10 | GET /api/customer/addresses | 18 | 60.00 | 157.95 | 166.79 | 157.95 | 0.30 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders | 18 | 50.50 | 61.20 | 66.64 | 61.20 | 0.30 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders/{orderId} | 28 | 62.50 | 95.00 | 96.46 | 95.00 | 0.47 | 0 | 0.00 |
| ramp_10 | GET /api/owner/orders | 17 | 52.00 | 105.60 | 110.72 | 105.60 | 0.28 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants | 20 | 52.50 | 92.85 | 105.77 | 92.85 | 0.33 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants/{restaurantId}/menus | 19 | 49.00 | 94.70 | 99.74 | 94.70 | 0.32 | 0 | 0.00 |
| ramp_10 | POST /api/auth/login | 24 | 700.00 | 859.35 | 917.90 | 859.35 | 0.40 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/accept | 14 | 53.50 | 104.95 | 134.59 | 104.95 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 13 | 52.00 | 66.20 | 72.44 | 66.20 | 0.22 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 13 | 54.00 | 98.20 | 106.84 | 98.20 | 0.22 | 0 | 0.00 |
| ramp_10 | POST /api/customer/orders | 18 | 58.50 | 119.75 | 150.35 | 119.75 | 0.30 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/accept | 16 | 49.00 | 76.50 | 125.70 | 76.50 | 0.27 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/ready | 14 | 81.50 | 98.45 | 102.09 | 98.45 | 0.23 | 0 | 0.00 |
| hold_10 | GET /api/courier/delivery/active | 139 | 49.00 | 92.20 | 154.06 | 92.20 | 1.16 | 0 | 0.00 |
| hold_10 | GET /api/courier/orders/available | 70 | 52.00 | 119.25 | 259.51 | 119.25 | 0.58 | 0 | 0.00 |
| hold_10 | GET /api/customer/addresses | 70 | 51.00 | 144.85 | 696.66 | 144.85 | 0.58 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders | 69 | 51.00 | 82.20 | 116.56 | 82.20 | 0.57 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders/{orderId} | 139 | 51.00 | 94.50 | 161.46 | 94.50 | 1.16 | 0 | 0.00 |
| hold_10 | GET /api/owner/orders | 70 | 53.00 | 137.75 | 307.41 | 137.75 | 0.58 | 0 | 0.00 |
| hold_10 | GET /api/restaurants | 70 | 53.00 | 84.55 | 101.23 | 84.55 | 0.58 | 0 | 0.00 |
| hold_10 | GET /api/restaurants/{restaurantId}/menus | 71 | 52.00 | 79.00 | 130.30 | 79.00 | 0.59 | 0 | 0.00 |
| hold_10 | POST /api/auth/login | 3 | 751.00 | 805.90 | 810.78 | 805.90 | 0.03 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/accept | 70 | 53.50 | 104.05 | 126.61 | 104.05 | 0.58 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 69 | 57.00 | 127.00 | 152.80 | 127.00 | 0.57 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 69 | 53.00 | 94.00 | 517.80 | 94.00 | 0.57 | 0 | 0.00 |
| hold_10 | POST /api/customer/orders | 70 | 58.00 | 101.65 | 143.24 | 101.65 | 0.58 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/accept | 70 | 55.00 | 119.05 | 163.93 | 119.05 | 0.58 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/ready | 70 | 52.00 | 104.30 | 338.26 | 104.30 | 0.58 | 0 | 0.00 |
| ramp_100 | GET /api/courier/delivery/active | 14 | 188.50 | 15770.40 | 27160.48 | 7021.00 | 0.23 | 1 | 7.14 |
| ramp_100 | GET /api/courier/orders/available | 6 | 191.50 | 2489.50 | 2892.30 | 2489.50 | 0.10 | 0 | 0.00 |
| ramp_100 | GET /api/customer/addresses | 7 | 84.00 | 14828.30 | 18881.66 | 14828.30 | 0.12 | 0 | 0.00 |
| ramp_100 | GET /api/customer/orders | 19 | 97.00 | 3136.30 | 16703.26 | 982.00 | 0.32 | 13 | 68.42 |
| ramp_100 | GET /api/customer/orders/{orderId} | 14 | 178.50 | 13241.65 | 14894.73 | 13241.65 | 0.23 | 0 | 0.00 |
| ramp_100 | GET /api/owner/orders | 6 | 2183.50 | 27948.00 | 29591.20 | 18266.80 | 0.10 | 1 | 16.67 |
| ramp_100 | GET /api/restaurants | 11 | 8694.00 | 25130.50 | 29033.30 | 12968.25 | 0.18 | 3 | 27.27 |
| ramp_100 | GET /api/restaurants/{restaurantId}/menus | 8 | 6081.50 | 30002.00 | 30002.00 | 9564.20 | 0.13 | 3 | 37.50 |
| ramp_100 | POST /api/auth/login | 96 | 16631.50 | 25691.50 | 29539.40 | 26082.60 | 1.60 | 16 | 16.67 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/accept | 6 | 175.00 | 4234.50 | 4240.50 | 4234.50 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/delivered | 7 | 176.00 | 16610.60 | 19533.32 | 6109.75 | 0.12 | 1 | 14.29 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/pickup | 7 | 125.00 | 9610.60 | 11455.72 | 9610.60 | 0.12 | 0 | 0.00 |
| ramp_100 | POST /api/customer/orders | 6 | 188.00 | 16653.25 | 20841.85 | 16653.25 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/owner/orders/{orderId}/accept | 6 | 180.00 | 17075.75 | 19471.95 | 6517.20 | 0.10 | 1 | 16.67 |
| ramp_100 | POST /api/owner/orders/{orderId}/ready | 7 | 85.00 | 14106.60 | 18894.12 | 138.25 | 0.12 | 1 | 14.29 |
| hold_100 | GET /api/courier/delivery/active | 1 | 20187.00 | 20187.00 | 20187.00 | — | 0.01 | 1 | 100.00 |
| hold_100 | GET /api/customer/addresses | 1 | 19485.00 | 19485.00 | 19485.00 | 19485.00 | 0.01 | 0 | 0.00 |
| hold_100 | GET /api/customer/orders | 393 | 93.00 | 131.00 | 20130.84 | — | 3.27 | 393 | 100.00 |
| hold_100 | GET /api/restaurants | 55 | 20109.00 | 30003.30 | 30007.00 | 19916.50 | 0.46 | 48 | 87.27 |
| hold_100 | GET /api/restaurants/{restaurantId}/menus | 5 | 20124.00 | 28030.40 | 29610.88 | 19911.00 | 0.04 | 4 | 80.00 |
| hold_100 | POST /api/auth/login | 393 | 20159.00 | 27990.60 | 28903.20 | 28755.90 | 3.27 | 218 | 55.47 |
| hold_100 | POST /api/customer/orders | 2 | 25037.50 | 29507.35 | 29904.67 | — | 0.02 | 2 | 100.00 |
| ramp_500 | GET /api/customer/orders | 158 | 96.00 | 7535.95 | 11583.14 | — | 2.63 | 158 | 100.00 |
| ramp_500 | GET /api/restaurants | 49 | 20163.00 | 30003.00 | 30005.08 | 19969.20 | 0.82 | 46 | 93.88 |
| ramp_500 | GET /api/restaurants/{restaurantId}/menus | 5 | 20156.00 | 28045.00 | 29616.20 | — | 0.08 | 5 | 100.00 |
| ramp_500 | POST /api/auth/login | 466 | 20188.00 | 28154.00 | 29469.70 | 29387.10 | 7.77 | 384 | 82.40 |
| hold_500 | GET /api/customer/orders | 60 | 16397.00 | 30002.00 | 30002.41 | — | 0.50 | 60 | 100.00 |
| hold_500 | GET /api/restaurants | 11 | 30002.00 | 30008.50 | 30009.70 | — | 0.09 | 11 | 100.00 |
| hold_500 | POST /api/auth/login | 1868 | 30002.00 | 30007.00 | 30009.00 | 29519.60 | 15.57 | 1838 | 98.39 |
| ramp_1000 | GET /api/customer/orders | 35 | 42.00 | 25057.60 | 26698.44 | — | 1.50 | 35 | 100.00 |
| ramp_1000 | GET /api/restaurants | 17 | 52.00 | 29661.20 | 29933.84 | — | 0.73 | 17 | 100.00 |
| ramp_1000 | POST /api/auth/login | 2588 | 43.00 | 30001.00 | 30005.00 | — | 110.90 | 2588 | 100.00 |

## Completed and missing stages

- hold_1: target 1 VUs; observed 1; complete.
- ramp_10: target 10 VUs; observed 9; complete.
- hold_10: target 10 VUs; observed 10; complete.
- ramp_100: target 100 VUs; observed 99; complete.
- hold_100: target 100 VUs; observed 100; complete.
- ramp_500: target 500 VUs; observed 499; complete.
- hold_500: target 500 VUs; observed 500; complete.
- ramp_1000: target 1000 VUs; observed 665; partial or not reached.
- hold_1000: target 1000 VUs; observed 0; partial or not reached.
- ramp_down: target 0 VUs; observed 0; partial or not reached.

## Journey counters and database audit

```json
{
  "journeys": {
    "journeys_started": 5344,
    "sessions_authenticated": 91,
    "journeys_completed": 97,
    "journeys_incomplete": 5146,
    "journeys_quarantined": 9
  },
  "unfinished": 101,
  "dataset": {
    "run_id": "b48553abd202",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 104,
    "order_states": {
      "UNDER_DELIVERY": 1,
      "READY_FOR_DELIVERY": 1,
      "DELIVERED": 98,
      "ACCEPTED": 1,
      "PENDING": 3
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

- hold_1: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796665549610&to=1796665849610&timezone=utc); clean hold window: False.
- hold_10: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796665729610&to=1796666029610&timezone=utc); clean hold window: False.
- hold_100: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796665909610&to=1796666209610&timezone=utc); clean hold window: False.
- hold_500: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796666089610&to=1796666389610&timezone=utc); clean hold window: False.

## Limits

- Histogram percentiles are server-side estimates; do not average percentiles.
- Classic histograms cannot resolve quantiles beyond their largest finite bucket; inspect the saved bucket rates.
- Grafana 5m rates overlap load levels except the last five minutes of the final hold.
- The first rolling window can include setup/healthcheck traffic absent from client measurements.
- New counter series lack a pre-increment sample; initial requests can be absent from rate estimates.
- An endpoint with fewer than 100 samples has a weak p99 estimate.
- Timeouts censor the slow tail at thirty seconds; server work may continue after a client timeout.
- One-second think time, thirty-second timeout and shared-host contention bound interpretation.

**Stopped by guard:** SSH tunnel was lost

Resource samples, environment.json, dataset.json, k6.log, samples.json.gz and replay.json are retained privately in this run directory. Credentials and identity fixtures must not be committed.

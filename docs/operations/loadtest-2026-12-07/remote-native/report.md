# MTOGO #118 load-test evidence

Environment: **droplet** · run: `58811f2151a4` · status: **completed**.
Application commit: `523abdaf21a2fce62cc87b522aff9132eb5a9d04`. Image: `sha256:70e5f4eb686b7c5ab9421397015955c30e7b49585f7235f831b82a824d7ba510`.
UTC: **2026-12-07T20:36:12.109Z – 2026-12-07T20:56:49.484Z**.
Maximum observed VUs: **1000**. Requests: **20418**; failed: **18439**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hold_1 | GET /api/courier/delivery/active | 18 | 83.00 | 150.45 | 193.29 | 150.45 | 0.10 | 0 | 0.00 |
| hold_1 | GET /api/courier/orders/available | 10 | 83.50 | 895.65 | 1400.73 | 895.65 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/addresses | 10 | 80.00 | 256.05 | 360.81 | 256.05 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders | 10 | 81.50 | 140.95 | 144.19 | 140.95 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders/{orderId} | 19 | 87.00 | 149.90 | 177.98 | 149.90 | 0.11 | 0 | 0.00 |
| hold_1 | GET /api/owner/orders | 10 | 83.00 | 124.95 | 142.59 | 124.95 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants | 10 | 82.50 | 266.25 | 307.65 | 266.25 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants/{restaurantId}/menus | 10 | 81.00 | 236.20 | 309.64 | 236.20 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/auth/login | 3 | 921.00 | 3866.70 | 4128.54 | 3866.70 | 0.02 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/accept | 9 | 90.00 | 525.80 | 739.56 | 525.80 | 0.05 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/delivered | 9 | 83.00 | 133.20 | 141.84 | 133.20 | 0.05 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/pickup | 9 | 85.00 | 103.00 | 107.80 | 103.00 | 0.05 | 0 | 0.00 |
| hold_1 | POST /api/customer/orders | 10 | 97.50 | 273.05 | 327.41 | 273.05 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/accept | 10 | 88.00 | 198.10 | 206.02 | 198.10 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/ready | 10 | 92.00 | 110.55 | 110.91 | 110.55 | 0.06 | 0 | 0.00 |
| ramp_10 | GET /api/courier/delivery/active | 26 | 74.00 | 133.00 | 138.50 | 133.00 | 0.43 | 0 | 0.00 |
| ramp_10 | GET /api/courier/orders/available | 14 | 71.00 | 92.80 | 96.96 | 92.80 | 0.23 | 0 | 0.00 |
| ramp_10 | GET /api/customer/addresses | 17 | 84.00 | 116.60 | 118.52 | 116.60 | 0.28 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders | 16 | 74.00 | 133.00 | 205.00 | 133.00 | 0.27 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders/{orderId} | 28 | 82.50 | 120.30 | 121.00 | 120.30 | 0.47 | 0 | 0.00 |
| ramp_10 | GET /api/owner/orders | 16 | 86.00 | 171.75 | 214.35 | 171.75 | 0.27 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants | 19 | 83.00 | 111.70 | 138.34 | 111.70 | 0.32 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants/{restaurantId}/menus | 18 | 85.50 | 121.05 | 125.81 | 121.05 | 0.30 | 0 | 0.00 |
| ramp_10 | POST /api/auth/login | 24 | 746.50 | 1024.90 | 1072.11 | 1024.90 | 0.40 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/accept | 14 | 94.50 | 113.75 | 126.75 | 113.75 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 13 | 75.00 | 143.00 | 167.00 | 143.00 | 0.22 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 13 | 116.00 | 122.60 | 124.52 | 122.60 | 0.22 | 0 | 0.00 |
| ramp_10 | POST /api/customer/orders | 17 | 94.00 | 205.60 | 220.32 | 205.60 | 0.28 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/accept | 14 | 79.50 | 125.00 | 135.40 | 125.00 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/ready | 14 | 85.50 | 157.90 | 165.18 | 157.90 | 0.23 | 0 | 0.00 |
| hold_10 | GET /api/courier/delivery/active | 134 | 77.00 | 147.70 | 237.48 | 147.70 | 1.12 | 0 | 0.00 |
| hold_10 | GET /api/courier/orders/available | 68 | 75.00 | 184.55 | 295.82 | 184.55 | 0.57 | 0 | 0.00 |
| hold_10 | GET /api/customer/addresses | 69 | 73.00 | 120.40 | 166.16 | 120.40 | 0.57 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders | 69 | 77.00 | 162.60 | 212.88 | 162.60 | 0.57 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders/{orderId} | 136 | 75.50 | 120.00 | 151.35 | 120.00 | 1.13 | 0 | 0.00 |
| hold_10 | GET /api/owner/orders | 68 | 79.00 | 115.95 | 142.95 | 115.95 | 0.57 | 0 | 0.00 |
| hold_10 | GET /api/restaurants | 68 | 79.50 | 152.95 | 196.64 | 152.95 | 0.57 | 0 | 0.00 |
| hold_10 | GET /api/restaurants/{restaurantId}/menus | 69 | 79.00 | 146.60 | 174.68 | 146.60 | 0.57 | 0 | 0.00 |
| hold_10 | POST /api/auth/login | 3 | 722.00 | 785.90 | 791.58 | 785.90 | 0.03 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/accept | 68 | 81.50 | 154.80 | 204.61 | 154.80 | 0.57 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 68 | 80.50 | 146.65 | 171.21 | 146.65 | 0.57 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 68 | 78.00 | 127.00 | 153.25 | 127.00 | 0.57 | 0 | 0.00 |
| hold_10 | POST /api/customer/orders | 69 | 81.00 | 145.40 | 291.88 | 145.40 | 0.57 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/accept | 70 | 75.00 | 143.00 | 189.96 | 143.00 | 0.58 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/ready | 69 | 78.00 | 158.00 | 217.20 | 158.00 | 0.57 | 0 | 0.00 |
| ramp_100 | GET /api/courier/delivery/active | 14 | 113.50 | 22840.00 | 28570.40 | 9030.20 | 0.23 | 1 | 7.14 |
| ramp_100 | GET /api/courier/orders/available | 6 | 181.00 | 16737.75 | 19420.35 | 5388.20 | 0.10 | 1 | 16.67 |
| ramp_100 | GET /api/customer/addresses | 7 | 156.00 | 9326.70 | 10027.74 | 9326.70 | 0.12 | 0 | 0.00 |
| ramp_100 | GET /api/customer/orders | 34 | 97.00 | 152.65 | 10316.98 | 11503.00 | 0.57 | 28 | 82.35 |
| ramp_100 | GET /api/customer/orders/{orderId} | 13 | 104.00 | 12721.00 | 15747.40 | 12721.00 | 0.22 | 0 | 0.00 |
| ramp_100 | GET /api/owner/orders | 6 | 297.50 | 16576.00 | 17398.40 | 16576.00 | 0.10 | 0 | 0.00 |
| ramp_100 | GET /api/restaurants | 12 | 6747.00 | 30002.90 | 30003.78 | 15233.00 | 0.20 | 4 | 33.33 |
| ramp_100 | GET /api/restaurants/{restaurantId}/menus | 8 | 1241.00 | 20114.45 | 20129.29 | 6358.50 | 0.13 | 2 | 25.00 |
| ramp_100 | POST /api/auth/login | 96 | 17351.50 | 24891.75 | 27432.40 | 25467.40 | 1.60 | 16 | 16.67 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/accept | 6 | 105.00 | 7371.00 | 9300.60 | 7371.00 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/delivered | 6 | 159.50 | 8038.00 | 8557.20 | 8038.00 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/pickup | 6 | 157.50 | 5156.50 | 5572.90 | 5156.50 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/customer/orders | 6 | 257.00 | 23419.75 | 28687.15 | 2993.20 | 0.10 | 1 | 16.67 |
| ramp_100 | POST /api/owner/orders/{orderId}/accept | 6 | 1026.00 | 19771.25 | 20191.05 | 14936.60 | 0.10 | 1 | 16.67 |
| ramp_100 | POST /api/owner/orders/{orderId}/ready | 5 | 157.00 | 6281.60 | 7333.12 | 6281.60 | 0.08 | 0 | 0.00 |
| hold_100 | GET /api/courier/delivery/active | 2 | 25043.50 | 29506.15 | 29902.83 | — | 0.02 | 2 | 100.00 |
| hold_100 | GET /api/customer/addresses | 1 | 20094.00 | 20094.00 | 20094.00 | — | 0.01 | 1 | 100.00 |
| hold_100 | GET /api/customer/orders | 690 | 98.00 | 130.00 | 2401.56 | 20109.00 | 5.75 | 689 | 99.86 |
| hold_100 | GET /api/customer/orders/{orderId} | 1 | 30002.00 | 30002.00 | 30002.00 | — | 0.01 | 1 | 100.00 |
| hold_100 | GET /api/restaurants | 53 | 20103.00 | 30004.00 | 30005.48 | 19672.80 | 0.44 | 50 | 94.34 |
| hold_100 | GET /api/restaurants/{restaurantId}/menus | 2 | 19894.50 | 20084.85 | 20101.77 | 19683.00 | 0.02 | 1 | 50.00 |
| hold_100 | POST /api/auth/login | 399 | 20179.00 | 28405.80 | 29192.32 | 29013.40 | 3.33 | 225 | 56.39 |
| hold_100 | POST /api/customer/orders | 1 | 30002.00 | 30002.00 | 30002.00 | — | 0.01 | 1 | 100.00 |
| hold_100 | POST /api/owner/orders/{orderId}/ready | 1 | 20099.00 | 20099.00 | 20099.00 | — | 0.01 | 1 | 100.00 |
| ramp_500 | GET /api/customer/orders | 224 | 101.00 | 7930.55 | 10380.00 | — | 3.73 | 224 | 100.00 |
| ramp_500 | GET /api/restaurants | 38 | 20137.00 | 30002.00 | 30002.00 | — | 0.63 | 38 | 100.00 |
| ramp_500 | GET /api/restaurants/{restaurantId}/menus | 1 | 20098.00 | 20098.00 | 20098.00 | — | 0.02 | 1 | 100.00 |
| ramp_500 | POST /api/auth/login | 491 | 20189.00 | 28602.50 | 30001.00 | 29506.80 | 8.18 | 411 | 83.71 |
| hold_500 | GET /api/customer/orders | 65 | 16120.00 | 28004.40 | 30001.36 | — | 0.54 | 65 | 100.00 |
| hold_500 | GET /api/restaurants | 18 | 30001.00 | 30003.00 | 30003.00 | — | 0.15 | 18 | 100.00 |
| hold_500 | POST /api/auth/login | 1928 | 30001.00 | 30004.00 | 30006.00 | 29448.50 | 16.07 | 1901 | 98.60 |
| ramp_1000 | GET /api/customer/orders | 24 | 23897.00 | 30007.70 | 30008.77 | — | 0.40 | 24 | 100.00 |
| ramp_1000 | GET /api/restaurants | 8 | 30002.00 | 30008.20 | 30010.44 | — | 0.13 | 8 | 100.00 |
| ramp_1000 | POST /api/auth/login | 1191 | 30002.00 | 30006.00 | 30009.00 | — | 19.85 | 1191 | 100.00 |
| hold_1000 | GET /api/customer/orders | 90 | 30002.00 | 30007.10 | 30010.00 | — | 0.25 | 90 | 100.00 |
| hold_1000 | GET /api/restaurants | 46 | 30002.00 | 30005.00 | 30007.20 | — | 0.13 | 46 | 100.00 |
| hold_1000 | POST /api/auth/login | 11444 | 30002.00 | 30008.00 | 30010.00 | — | 31.79 | 11444 | 100.00 |
| ramp_down | GET /api/customer/orders | 16 | 30002.00 | 30007.25 | 30007.85 | — | 0.27 | 16 | 100.00 |
| ramp_down | GET /api/restaurants | 7 | 30002.00 | 30005.10 | 30005.82 | — | 0.12 | 7 | 100.00 |
| ramp_down | POST /api/auth/login | 1679 | 30003.00 | 30008.00 | 30011.00 | — | 27.98 | 1679 | 100.00 |
| drain | GET /api/customer/orders | 8 | 30004.00 | 30008.65 | 30008.93 | — | 0.21 | 8 | 100.00 |
| drain | GET /api/restaurants | 4 | 30002.00 | 30003.70 | 30003.94 | — | 0.11 | 4 | 100.00 |
| drain | POST /api/auth/login | 239 | 30002.00 | 30008.00 | 30009.62 | — | 6.39 | 239 | 100.00 |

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
- drain: target 0 VUs; observed 252; complete.

## Journey counters and database audit

```json
{
  "journeys": {
    "journeys_started": 17389,
    "sessions_authenticated": 86,
    "journeys_completed": 95,
    "journeys_incomplete": 17263,
    "journeys_quarantined": 8
  },
  "unfinished": 31,
  "dataset": {
    "run_id": "58811f2151a4",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 102,
    "order_states": {
      "READY_FOR_DELIVERY": 2,
      "DELIVERED": 96,
      "ACCEPTED": 1,
      "PENDING": 3
    },
    "deliveries": 97,
    "delivered": 96,
    "wrong_bonus": 0,
    "inconsistent_deliveries": 0,
    "non_synthetic_orders": 0
  }
}
```

## Grafana comparison

The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.

- hold_1: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796675652109&to=1796675952109&timezone=utc); clean hold window: False.
- hold_10: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796675832109&to=1796676132109&timezone=utc); clean hold window: False.
- hold_100: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796676012109&to=1796676312109&timezone=utc); clean hold window: False.
- hold_500: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796676192109&to=1796676492109&timezone=utc); clean hold window: False.
- hold_1000: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796676612109&to=1796676912109&timezone=utc); clean hold window: True.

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

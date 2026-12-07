# MTOGO #118 load-test evidence

Environment: **local** · run: `df2644ab2d98` · status: **completed**.
Application commit: `d02680c287cd50cb5583db0cda23376c73d9bf49`. Image: `sha256:70ed854def7ec79c16cf134ceb894a2fe5c2f502c13fe25964441f010f92927e`.
UTC: **2026-12-03T12:23:13.492Z – 2026-12-03T12:43:45.921Z**.
Maximum observed VUs: **1000**. Requests: **19804**; failed: **17655**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hold_1 | GET /api/courier/delivery/active | 21 | 8.00 | 11.00 | 11.80 | 11.00 | 0.12 | 0 | 0.00 |
| hold_1 | GET /api/courier/orders/available | 11 | 8.00 | 208.00 | 365.60 | 208.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/addresses | 11 | 8.00 | 50.50 | 82.90 | 50.50 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders | 11 | 9.00 | 16.00 | 19.20 | 16.00 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders/{orderId} | 21 | 8.00 | 12.00 | 18.40 | 12.00 | 0.12 | 0 | 0.00 |
| hold_1 | GET /api/owner/orders | 11 | 10.00 | 13.50 | 13.90 | 13.50 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants | 11 | 12.00 | 55.50 | 88.70 | 55.50 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants/{restaurantId}/menus | 11 | 7.00 | 58.50 | 97.30 | 58.50 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/auth/login | 3 | 589.00 | 1598.80 | 1688.56 | 1598.80 | 0.02 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/accept | 11 | 11.00 | 114.00 | 195.60 | 114.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/delivered | 10 | 10.00 | 12.55 | 12.91 | 12.55 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/pickup | 10 | 10.50 | 14.10 | 14.82 | 14.10 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/customer/orders | 11 | 12.00 | 59.00 | 95.00 | 59.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/accept | 11 | 9.00 | 11.00 | 11.80 | 11.00 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/ready | 11 | 8.00 | 11.00 | 11.00 | 11.00 | 0.06 | 0 | 0.00 |
| ramp_10 | GET /api/courier/delivery/active | 28 | 6.00 | 9.00 | 10.46 | 9.00 | 0.47 | 0 | 0.00 |
| ramp_10 | GET /api/courier/orders/available | 15 | 6.00 | 55.60 | 56.72 | 55.60 | 0.25 | 0 | 0.00 |
| ramp_10 | GET /api/customer/addresses | 20 | 6.00 | 8.45 | 15.29 | 8.45 | 0.33 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders | 18 | 7.50 | 50.30 | 51.66 | 50.30 | 0.30 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders/{orderId} | 32 | 6.50 | 17.85 | 38.11 | 17.85 | 0.53 | 0 | 0.00 |
| ramp_10 | GET /api/owner/orders | 18 | 7.00 | 47.45 | 49.49 | 47.45 | 0.30 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants | 21 | 8.00 | 11.00 | 16.60 | 11.00 | 0.35 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants/{restaurantId}/menus | 20 | 6.00 | 38.75 | 50.15 | 38.75 | 0.33 | 0 | 0.00 |
| ramp_10 | POST /api/auth/login | 24 | 473.00 | 516.65 | 521.08 | 516.65 | 0.40 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/accept | 14 | 10.00 | 11.35 | 11.87 | 11.35 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 14 | 9.00 | 55.10 | 58.22 | 55.10 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 15 | 10.00 | 47.50 | 50.30 | 47.50 | 0.25 | 0 | 0.00 |
| ramp_10 | POST /api/customer/orders | 19 | 9.00 | 12.10 | 12.82 | 12.10 | 0.32 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/accept | 16 | 7.00 | 10.00 | 10.00 | 10.00 | 0.27 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/ready | 16 | 7.00 | 10.75 | 12.55 | 10.75 | 0.27 | 0 | 0.00 |
| hold_10 | GET /api/courier/delivery/active | 147 | 4.00 | 9.70 | 26.96 | 9.70 | 1.23 | 0 | 0.00 |
| hold_10 | GET /api/courier/orders/available | 75 | 4.00 | 10.00 | 15.64 | 10.00 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/customer/addresses | 74 | 5.00 | 10.35 | 25.50 | 10.35 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders | 74 | 4.00 | 8.70 | 21.45 | 8.70 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders/{orderId} | 147 | 4.00 | 9.00 | 18.00 | 9.00 | 1.23 | 0 | 0.00 |
| hold_10 | GET /api/owner/orders | 74 | 5.00 | 10.35 | 29.75 | 10.35 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/restaurants | 74 | 6.00 | 11.00 | 31.13 | 11.00 | 0.62 | 0 | 0.00 |
| hold_10 | GET /api/restaurants/{restaurantId}/menus | 74 | 4.00 | 9.35 | 19.05 | 9.35 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/auth/login | 3 | 501.00 | 501.00 | 501.00 | 501.00 | 0.03 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/accept | 75 | 6.00 | 12.00 | 34.90 | 12.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 74 | 7.00 | 21.80 | 44.51 | 21.80 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 74 | 7.50 | 11.00 | 30.05 | 11.00 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/customer/orders | 74 | 9.00 | 14.35 | 18.35 | 14.35 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/accept | 75 | 6.00 | 10.30 | 24.44 | 10.30 | 0.62 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/ready | 74 | 5.00 | 11.35 | 33.16 | 11.35 | 0.62 | 0 | 0.00 |
| ramp_100 | GET /api/courier/delivery/active | 12 | 91.50 | 15478.80 | 27096.56 | 3198.00 | 0.20 | 1 | 8.33 |
| ramp_100 | GET /api/courier/orders/available | 6 | 395.00 | 18255.00 | 20135.80 | 9101.20 | 0.10 | 1 | 16.67 |
| ramp_100 | GET /api/customer/addresses | 7 | 299.00 | 13223.50 | 16798.30 | 13223.50 | 0.12 | 0 | 0.00 |
| ramp_100 | GET /api/customer/orders | 29 | 91.00 | 26124.80 | 30008.72 | 836.60 | 0.48 | 22 | 75.86 |
| ramp_100 | GET /api/customer/orders/{orderId} | 13 | 93.00 | 22081.60 | 24332.32 | 3298.00 | 0.22 | 2 | 15.38 |
| ramp_100 | GET /api/owner/orders | 5 | 187.00 | 2439.00 | 2885.40 | 2439.00 | 0.08 | 0 | 0.00 |
| ramp_100 | GET /api/restaurants | 10 | 1850.00 | 25272.30 | 28658.46 | 22263.00 | 0.17 | 1 | 10.00 |
| ramp_100 | GET /api/restaurants/{restaurantId}/menus | 9 | 502.00 | 17211.00 | 17431.80 | 17211.00 | 0.15 | 0 | 0.00 |
| ramp_100 | POST /api/auth/login | 99 | 17540.00 | 25298.10 | 26884.58 | 25385.20 | 1.65 | 26 | 26.26 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/accept | 6 | 266.00 | 13550.50 | 16551.70 | 13550.50 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/delivered | 7 | 294.00 | 20107.70 | 20182.34 | 15216.75 | 0.12 | 1 | 14.29 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/pickup | 6 | 154.50 | 7248.00 | 8327.20 | 7248.00 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/customer/orders | 7 | 192.00 | 10541.20 | 10900.24 | 10541.20 | 0.12 | 0 | 0.00 |
| ramp_100 | POST /api/owner/orders/{orderId}/accept | 6 | 355.50 | 6446.75 | 7926.95 | 6446.75 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/owner/orders/{orderId}/ready | 7 | 197.00 | 22321.20 | 28469.04 | 3915.50 | 0.12 | 1 | 14.29 |
| hold_100 | GET /api/courier/delivery/active | 4 | 20044.00 | 20388.40 | 20400.88 | 18818.15 | 0.03 | 2 | 50.00 |
| hold_100 | GET /api/customer/addresses | 2 | 20200.00 | 20203.60 | 20203.92 | — | 0.02 | 2 | 100.00 |
| hold_100 | GET /api/customer/orders | 470 | 96.00 | 293.10 | 20188.41 | 20230.55 | 3.92 | 468 | 99.57 |
| hold_100 | GET /api/restaurants | 41 | 20195.00 | 30001.00 | 30003.00 | 20533.35 | 0.34 | 23 | 56.10 |
| hold_100 | GET /api/restaurants/{restaurantId}/menus | 15 | 20190.00 | 30003.50 | 30006.30 | 19884.05 | 0.12 | 13 | 86.67 |
| hold_100 | POST /api/auth/login | 400 | 20300.00 | 28494.10 | 29001.91 | 28902.35 | 3.33 | 242 | 60.50 |
| hold_100 | POST /api/customer/orders | 1 | 30001.00 | 30001.00 | 30001.00 | — | 0.01 | 1 | 100.00 |
| ramp_500 | GET /api/customer/addresses | 4 | 20194.50 | 20286.80 | 20299.76 | — | 0.07 | 4 | 100.00 |
| ramp_500 | GET /api/customer/orders | 182 | 146.00 | 6488.95 | 10573.86 | — | 3.03 | 182 | 100.00 |
| ramp_500 | GET /api/restaurants | 31 | 20294.00 | 23495.50 | 28380.50 | 20268.50 | 0.52 | 25 | 80.65 |
| ramp_500 | GET /api/restaurants/{restaurantId}/menus | 10 | 20153.00 | 20504.70 | 20574.54 | 20073.70 | 0.17 | 8 | 80.00 |
| ramp_500 | POST /api/auth/login | 496 | 20350.50 | 27690.25 | 29109.55 | 29206.40 | 8.27 | 417 | 84.07 |
| hold_500 | GET /api/customer/orders | 83 | 12994.00 | 22090.00 | 26128.72 | — | 0.69 | 83 | 100.00 |
| hold_500 | GET /api/restaurants | 14 | 30001.00 | 30007.35 | 30007.87 | — | 0.12 | 14 | 100.00 |
| hold_500 | POST /api/auth/login | 1884 | 30001.00 | 30005.00 | 30009.00 | 28719.20 | 15.70 | 1831 | 97.19 |
| ramp_1000 | GET /api/customer/orders | 24 | 30001.00 | 30004.85 | 30005.00 | — | 0.40 | 24 | 100.00 |
| ramp_1000 | GET /api/restaurants | 8 | 30002.00 | 30002.65 | 30002.93 | — | 0.13 | 8 | 100.00 |
| ramp_1000 | POST /api/auth/login | 1152 | 30001.00 | 30005.00 | 30008.00 | — | 19.20 | 1152 | 100.00 |
| hold_1000 | GET /api/customer/orders | 112 | 30002.00 | 30006.00 | 30010.00 | — | 0.31 | 112 | 100.00 |
| hold_1000 | GET /api/restaurants | 44 | 30001.50 | 30003.00 | 30006.14 | — | 0.12 | 44 | 100.00 |
| hold_1000 | POST /api/auth/login | 11086 | 30002.00 | 30006.00 | 30010.00 | — | 30.79 | 11086 | 100.00 |
| ramp_down | GET /api/customer/orders | 20 | 30001.50 | 30005.00 | 30005.00 | — | 0.33 | 20 | 100.00 |
| ramp_down | GET /api/restaurants | 8 | 30001.50 | 30004.00 | 30004.00 | — | 0.13 | 8 | 100.00 |
| ramp_down | POST /api/auth/login | 1619 | 30002.00 | 30007.00 | 30010.00 | — | 26.98 | 1619 | 100.00 |
| drain | GET /api/customer/orders | 8 | 30001.00 | 30003.95 | 30004.79 | — | 0.25 | 8 | 100.00 |
| drain | GET /api/restaurants | 3 | 30001.00 | 30001.90 | 30001.98 | — | 0.09 | 3 | 100.00 |
| drain | POST /api/auth/login | 201 | 30001.00 | 30006.00 | 30007.00 | — | 6.20 | 201 | 100.00 |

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
- drain: target 0 VUs; observed 234; complete.

## Journey counters and database audit

```json
{
  "journeys": {
    "journeys_started": 16839,
    "sessions_authenticated": 83,
    "journeys_completed": 102,
    "journeys_incomplete": 16703,
    "journeys_quarantined": 10
  },
  "unfinished": 34,
  "dataset": {
    "run_id": "df2644ab2d98",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 112,
    "order_states": {
      "READY_FOR_DELIVERY": 2,
      "UNDER_DELIVERY": 1,
      "DELIVERED": 104,
      "ACCEPTED": 1,
      "PENDING": 4
    },
    "deliveries": 106,
    "delivered": 104,
    "wrong_bonus": 0,
    "inconsistent_deliveries": 0,
    "non_synthetic_orders": 0
  }
}
```

## Grafana comparison

The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.

- hold_1: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796300473492&to=1796300773492&timezone=utc); clean hold window: False.
- hold_10: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796300653492&to=1796300953492&timezone=utc); clean hold window: False.
- hold_100: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796300833492&to=1796301133492&timezone=utc); clean hold window: False.
- hold_500: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796301013492&to=1796301313492&timezone=utc); clean hold window: False.
- hold_1000: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796301433492&to=1796301733492&timezone=utc); clean hold window: True.

## Limits

- Histogram percentiles are server-side estimates; do not average percentiles.
- Classic histograms cannot resolve quantiles beyond their largest finite bucket; inspect the saved bucket rates.
- Grafana 5m rates overlap load levels except the last five minutes of the final hold.
- The first rolling window can include setup/healthcheck traffic absent from client measurements.
- New counter series lack a pre-increment sample; initial requests can be absent from rate estimates.
- An endpoint with fewer than 100 samples has a weak p99 estimate.
- Timeouts censor the slow tail at thirty seconds; server work may continue after a client timeout.
- One-second think time, thirty-second timeout and shared-host contention bound interpretation.

Resource samples, environment.json, dataset.json, k6.log, samples.json.gz and replay.json are retained privately in the original ignored .loadtest run directory; this folder contains sanitized evidence. Credentials and identity fixtures must not be committed.

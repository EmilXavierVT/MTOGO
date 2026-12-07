# MTOGO #118 load-test evidence

Environment: **droplet** · run: `93b9fc5fc60b` · status: **aborted**.
Application commit: `21b2501af0e040adcce86e1926620b4ec0e16ab7`. Image: `sha256:9c9fb7f2325a52bb78b1f037decfa8cea87a7fea52f604efaaaf013aa52a5e8c`.
UTC: **2026-12-07T18:30:15.528Z – 2026-12-07T18:46:30.031Z**.
Maximum observed VUs: **1000**. Requests: **23578**; failed: **21530**.

Client wall time through receipt of response, including connection setup; failed and timed-out requests included. Successful-request latency is separate.

Closed workload: 1000 virtual journeys use 1000 customers, 1000 couriers and 10 owners. Slow responses reduce throughput. Failed mutations quarantine a lane to observation reads without retrying writes.

## Endpoint measurements

| Phase | Endpoint | n | p50 ms | p95 ms | p99 ms | Success p95 ms | RPS | Errors | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| hold_1 | GET /api/courier/delivery/active | 19 | 52.00 | 98.00 | 105.20 | 98.00 | 0.11 | 0 | 0.00 |
| hold_1 | GET /api/courier/orders/available | 10 | 48.50 | 699.35 | 1108.67 | 699.35 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/addresses | 10 | 49.00 | 195.70 | 265.54 | 195.70 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders | 10 | 52.00 | 101.90 | 129.98 | 101.90 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/customer/orders/{orderId} | 19 | 54.00 | 75.80 | 88.76 | 75.80 | 0.11 | 0 | 0.00 |
| hold_1 | GET /api/owner/orders | 10 | 49.50 | 80.95 | 91.39 | 80.95 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants | 10 | 59.50 | 153.95 | 193.19 | 153.95 | 0.06 | 0 | 0.00 |
| hold_1 | GET /api/restaurants/{restaurantId}/menus | 10 | 49.00 | 358.60 | 463.72 | 358.60 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/auth/login | 3 | 1089.00 | 4669.20 | 4987.44 | 4669.20 | 0.02 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/accept | 10 | 55.00 | 464.50 | 727.30 | 464.50 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/delivered | 10 | 56.00 | 86.15 | 90.83 | 86.15 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/courier/orders/{orderId}/delivery/pickup | 10 | 61.00 | 104.90 | 111.38 | 104.90 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/customer/orders | 10 | 64.50 | 247.10 | 341.42 | 247.10 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/accept | 10 | 51.50 | 70.25 | 75.65 | 70.25 | 0.06 | 0 | 0.00 |
| hold_1 | POST /api/owner/orders/{orderId}/ready | 10 | 58.00 | 69.50 | 73.10 | 69.50 | 0.06 | 0 | 0.00 |
| ramp_10 | GET /api/courier/delivery/active | 25 | 50.00 | 102.20 | 123.52 | 102.20 | 0.42 | 0 | 0.00 |
| ramp_10 | GET /api/courier/orders/available | 14 | 52.50 | 103.15 | 107.83 | 103.15 | 0.23 | 0 | 0.00 |
| ramp_10 | GET /api/customer/addresses | 18 | 53.00 | 94.75 | 98.15 | 94.75 | 0.30 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders | 18 | 53.50 | 127.50 | 134.30 | 127.50 | 0.30 | 0 | 0.00 |
| ramp_10 | GET /api/customer/orders/{orderId} | 29 | 48.00 | 171.00 | 192.68 | 171.00 | 0.48 | 0 | 0.00 |
| ramp_10 | GET /api/owner/orders | 16 | 50.00 | 105.00 | 129.00 | 105.00 | 0.27 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants | 20 | 57.50 | 95.00 | 95.00 | 95.00 | 0.33 | 0 | 0.00 |
| ramp_10 | GET /api/restaurants/{restaurantId}/menus | 19 | 52.00 | 89.40 | 92.28 | 89.40 | 0.32 | 0 | 0.00 |
| ramp_10 | POST /api/auth/login | 24 | 724.50 | 832.15 | 939.64 | 832.15 | 0.40 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/accept | 14 | 50.00 | 70.70 | 82.14 | 70.70 | 0.23 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 13 | 53.00 | 117.20 | 130.64 | 117.20 | 0.22 | 0 | 0.00 |
| ramp_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 13 | 51.00 | 112.20 | 132.84 | 112.20 | 0.22 | 0 | 0.00 |
| ramp_10 | POST /api/customer/orders | 18 | 58.50 | 166.25 | 230.85 | 166.25 | 0.30 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/accept | 15 | 57.00 | 119.50 | 139.10 | 119.50 | 0.25 | 0 | 0.00 |
| ramp_10 | POST /api/owner/orders/{orderId}/ready | 14 | 61.00 | 110.30 | 119.66 | 110.30 | 0.23 | 0 | 0.00 |
| hold_10 | GET /api/courier/delivery/active | 142 | 45.00 | 68.95 | 147.29 | 68.95 | 1.18 | 0 | 0.00 |
| hold_10 | GET /api/courier/orders/available | 71 | 47.00 | 93.50 | 122.60 | 93.50 | 0.59 | 0 | 0.00 |
| hold_10 | GET /api/customer/addresses | 71 | 46.00 | 87.50 | 101.40 | 87.50 | 0.59 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders | 70 | 46.50 | 96.85 | 105.62 | 96.85 | 0.58 | 0 | 0.00 |
| hold_10 | GET /api/customer/orders/{orderId} | 142 | 46.00 | 95.75 | 159.95 | 95.75 | 1.18 | 0 | 0.00 |
| hold_10 | GET /api/owner/orders | 71 | 49.00 | 97.50 | 127.60 | 97.50 | 0.59 | 0 | 0.00 |
| hold_10 | GET /api/restaurants | 70 | 46.00 | 83.40 | 135.34 | 83.40 | 0.58 | 0 | 0.00 |
| hold_10 | GET /api/restaurants/{restaurantId}/menus | 71 | 47.00 | 84.00 | 103.70 | 84.00 | 0.59 | 0 | 0.00 |
| hold_10 | POST /api/auth/login | 3 | 695.00 | 839.90 | 852.78 | 839.90 | 0.03 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/accept | 70 | 49.00 | 86.55 | 114.30 | 86.55 | 0.58 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/delivered | 69 | 48.00 | 89.00 | 195.88 | 89.00 | 0.57 | 0 | 0.00 |
| hold_10 | POST /api/courier/orders/{orderId}/delivery/pickup | 71 | 48.00 | 132.00 | 168.20 | 132.00 | 0.59 | 0 | 0.00 |
| hold_10 | POST /api/customer/orders | 70 | 53.00 | 97.20 | 183.58 | 97.20 | 0.58 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/accept | 72 | 46.00 | 58.80 | 74.31 | 58.80 | 0.60 | 0 | 0.00 |
| hold_10 | POST /api/owner/orders/{orderId}/ready | 72 | 46.50 | 99.45 | 137.61 | 99.45 | 0.60 | 0 | 0.00 |
| ramp_100 | GET /api/courier/delivery/active | 12 | 160.00 | 24800.45 | 28963.29 | 8525.20 | 0.20 | 2 | 16.67 |
| ramp_100 | GET /api/courier/orders/available | 7 | 260.00 | 25738.80 | 28182.96 | 25738.80 | 0.12 | 0 | 0.00 |
| ramp_100 | GET /api/customer/addresses | 7 | 99.00 | 13319.60 | 16016.72 | 13319.60 | 0.12 | 0 | 0.00 |
| ramp_100 | GET /api/customer/orders | 19 | 96.00 | 3120.20 | 3193.64 | 3186.50 | 0.32 | 13 | 68.42 |
| ramp_100 | GET /api/customer/orders/{orderId} | 12 | 128.00 | 14711.25 | 14722.25 | 14711.25 | 0.20 | 0 | 0.00 |
| ramp_100 | GET /api/owner/orders | 7 | 108.00 | 18792.30 | 19807.26 | 11939.25 | 0.12 | 1 | 14.29 |
| ramp_100 | GET /api/restaurants | 10 | 3544.50 | 29551.05 | 29915.01 | 25998.20 | 0.17 | 1 | 10.00 |
| ramp_100 | GET /api/restaurants/{restaurantId}/menus | 8 | 1602.00 | 19981.25 | 20139.45 | 15857.40 | 0.13 | 1 | 12.50 |
| ramp_100 | POST /api/auth/login | 95 | 17180.00 | 27392.80 | 28632.84 | 27615.45 | 1.58 | 15 | 15.79 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/accept | 6 | 198.00 | 8733.50 | 10666.70 | 8733.50 | 0.10 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/delivered | 7 | 193.00 | 14526.80 | 18977.36 | 14526.80 | 0.12 | 0 | 0.00 |
| ramp_100 | POST /api/courier/orders/{orderId}/delivery/pickup | 5 | 200.00 | 10480.00 | 12532.80 | 10480.00 | 0.08 | 0 | 0.00 |
| ramp_100 | POST /api/customer/orders | 7 | 96.00 | 17589.20 | 23533.04 | 17589.20 | 0.12 | 0 | 0.00 |
| ramp_100 | POST /api/owner/orders/{orderId}/accept | 5 | 217.00 | 3720.80 | 3860.16 | 3720.80 | 0.08 | 0 | 0.00 |
| ramp_100 | POST /api/owner/orders/{orderId}/ready | 6 | 164.00 | 12844.25 | 14644.05 | 12844.25 | 0.10 | 0 | 0.00 |
| hold_100 | GET /api/courier/delivery/active | 2 | 19504.50 | 20029.65 | 20076.33 | 18921.00 | 0.02 | 1 | 50.00 |
| hold_100 | GET /api/customer/addresses | 1 | 20069.00 | 20069.00 | 20069.00 | — | 0.01 | 1 | 100.00 |
| hold_100 | GET /api/customer/orders | 420 | 95.00 | 130.05 | 14951.90 | 19885.25 | 3.50 | 418 | 99.52 |
| hold_100 | GET /api/customer/orders/{orderId} | 1 | 20141.00 | 20141.00 | 20141.00 | — | 0.01 | 1 | 100.00 |
| hold_100 | GET /api/restaurants | 56 | 20139.00 | 30005.50 | 30007.90 | 20005.20 | 0.47 | 49 | 87.50 |
| hold_100 | GET /api/restaurants/{restaurantId}/menus | 5 | 20135.00 | 30001.80 | 30001.96 | — | 0.04 | 5 | 100.00 |
| hold_100 | POST /api/auth/login | 373 | 20191.00 | 28051.40 | 28562.52 | 28362.50 | 3.11 | 197 | 52.82 |
| hold_100 | POST /api/courier/orders/{orderId}/delivery/accept | 2 | 20168.50 | 20198.65 | 20201.33 | — | 0.02 | 2 | 100.00 |
| hold_100 | POST /api/customer/orders | 1 | 30003.00 | 30003.00 | 30003.00 | — | 0.01 | 1 | 100.00 |
| hold_100 | POST /api/owner/orders/{orderId}/accept | 1 | 20077.00 | 20077.00 | 20077.00 | — | 0.01 | 1 | 100.00 |
| ramp_500 | GET /api/customer/addresses | 1 | 20138.00 | 20138.00 | 20138.00 | — | 0.02 | 1 | 100.00 |
| ramp_500 | GET /api/customer/orders | 137 | 98.00 | 8882.40 | 18786.28 | — | 2.28 | 137 | 100.00 |
| ramp_500 | GET /api/restaurants | 58 | 20209.50 | 30005.00 | 30005.86 | 20068.20 | 0.97 | 53 | 91.38 |
| ramp_500 | GET /api/restaurants/{restaurantId}/menus | 8 | 20101.00 | 26546.10 | 29310.82 | 19661.00 | 0.13 | 7 | 87.50 |
| ramp_500 | POST /api/auth/login | 452 | 20178.50 | 28810.95 | 30002.00 | 29505.25 | 7.53 | 376 | 83.19 |
| hold_500 | GET /api/customer/orders | 67 | 15418.00 | 25778.30 | 30002.34 | — | 0.56 | 67 | 100.00 |
| hold_500 | GET /api/restaurants | 28 | 30002.00 | 30006.65 | 30009.19 | — | 0.23 | 28 | 100.00 |
| hold_500 | POST /api/auth/login | 1850 | 30002.00 | 30007.00 | 30010.00 | 29426.95 | 15.42 | 1816 | 98.16 |
| ramp_1000 | GET /api/customer/orders | 43 | 84.00 | 30008.00 | 30008.58 | — | 0.72 | 43 | 100.00 |
| ramp_1000 | GET /api/restaurants | 26 | 83.00 | 30003.00 | 30005.25 | — | 0.43 | 26 | 100.00 |
| ramp_1000 | POST /api/auth/login | 3776 | 74.00 | 30003.00 | 30006.25 | — | 62.93 | 3776 | 100.00 |
| hold_1000 | GET /api/customer/orders | 115 | 142.00 | 30004.30 | 30007.86 | — | 0.59 | 115 | 100.00 |
| hold_1000 | GET /api/restaurants | 105 | 83.00 | 30003.00 | 30007.80 | — | 0.54 | 105 | 100.00 |
| hold_1000 | POST /api/auth/login | 14271 | 88.00 | 30004.00 | 30008.00 | — | 73.37 | 14271 | 100.00 |

## Completed and missing stages

- hold_1: target 1 VUs; observed 1; complete.
- ramp_10: target 10 VUs; observed 9; complete.
- hold_10: target 10 VUs; observed 10; complete.
- ramp_100: target 100 VUs; observed 99; complete.
- hold_100: target 100 VUs; observed 100; complete.
- ramp_500: target 500 VUs; observed 499; complete.
- hold_500: target 500 VUs; observed 500; complete.
- ramp_1000: target 1000 VUs; observed 999; complete.
- hold_1000: target 1000 VUs; observed 1000; partial or not reached.
- ramp_down: target 0 VUs; observed 0; partial or not reached.

## Journey counters and database audit

```json
{
  "journeys": {
    "journeys_started": 21704,
    "sessions_authenticated": 92,
    "journeys_completed": 97,
    "journeys_incomplete": 20655,
    "journeys_quarantined": 9
  },
  "unfinished": 952,
  "dataset": {
    "run_id": "93b9fc5fc60b",
    "users": 2010,
    "customers": 1000,
    "couriers": 1000,
    "owners": 10,
    "non_synthetic_users": 0,
    "restaurants": 10,
    "products": 150,
    "orders": 105,
    "order_states": {
      "READY_FOR_DELIVERY": 3,
      "DELIVERED": 99,
      "PENDING": 3
    },
    "deliveries": 100,
    "delivered": 99,
    "wrong_bonus": 0,
    "inconsistent_deliveries": 0,
    "non_synthetic_orders": 0
  }
}
```

## Grafana comparison

The sibling prometheus.json contains queries evaluated at each reached hold's exact endpoint. The rolling_5m section of summary.json contains client samples for the same preceding 300 seconds. Server 5xx rates exclude client 4xx/transport/validation failures; healthchecks add GET / traffic.

- hold_1: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796668095528&to=1796668395528&timezone=utc); clean hold window: False.
- hold_10: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796668275528&to=1796668575528&timezone=utc); clean hold window: False.
- hold_100: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796668455528&to=1796668755528&timezone=utc); clean hold window: False.
- hold_500: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796668635528&to=1796668935528&timezone=utc); clean hold window: False.
- hold_1000: [absolute Grafana window](http://localhost:13001/d/mtogo-backend/mtogo-backend?from=1796668890031&to=1796669190031&timezone=utc); clean hold window: False.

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

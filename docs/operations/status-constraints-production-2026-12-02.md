# Production order-status constraint repair — 2 December 2026

Tracked in [MTOGO #115](https://github.com/EmilXavierVT/MTOGO/issues/115).
Emil authorized the production repair and Kanban tracking after reproducing the error.

## Cause and regression evidence

The deployed application uses `READY_FOR_DELIVERY` when the restaurant marks an accepted
order ready for pickup, and `CLAIMED` when a courier accepts it. The existing PostgreSQL
`orders_status_check` and `deliveries_status_check` still allowed only the original six
status values. Production schema-update had retained these older checks. PostgreSQL
rejected the ready transition with SQLSTATE `23514`, producing HTTP 500 and rolling the
order back to `ACCEPTED`.

`StatusConstraintMigrationTest` recreates these legacy constraints on a disposable
PostgreSQL database and drives the real authenticated HTTP routes. The regression first
failed with `expected: <200> but was: <500>` using a no-op migration. With the
[implemented migration](../migrations/issue-115-status-constraints.sql), ready returns 200
with `READY_FOR_DELIVERY`, and courier acceptance returns 201 with persisted `CLAIMED`.

All four migration tests passed on PostgreSQL **16.2**, matching production. They cover
repeat application, preservation of every saved order/delivery field, all current Java
`Status` values, rejection of unknown values, and atomic refusal of unexpected legacy
data in either table. The focused command is:

```sh
# MTOGO_COURIER_TEST_JDBC_URL must select a disposable mtogo_courier_test database.
./mvnw -B -ntp -Dtest=StatusConstraintMigrationTest test
```

`./scripts/check.sh quick` also passed with the disposable PostgreSQL database selected:
**126 application tests**, zero failures/errors/skips, plus the delivery-tool checks.

## Production application

A custom-format backup of the `mtogo` database was saved privately before applying the
SQL. `pg_restore --list` verified its **44 archive entries**; the file was **21,310 bytes**.
A second private copy on the operator's Mac was verified against its SHA-256 digest.
Configuration and original constraint definitions were retained with the restricted
backup material. Credentials and customer records are excluded from this document.

The exact tested SQL was applied with `psql -v ON_ERROR_STOP=1`, completing at
**11:01:31 Copenhagen time** on 2 December 2026. Its SHA-256 is:

```text
b0febce051aeba7256576f2a5083c9db39859d646eb5d9296b83cf662caaf5de
```

The migration takes both table locks in one transaction, limits lock waits to five
seconds and statements to thirty seconds, checks existing values, then replaces and
validates both constraints. The execution command took approximately **0.47 seconds**;
this is not a measurement of user-visible downtime.

Verification immediately after application confirmed:

- Both named checks are validated and accept all eight application status values.
- Both reject the probe value `UNKNOWN_STATUS`.
- Counts and whole-row fingerprints match before/after for all **nine public tables**,
  including the four saved orders and seven order lines. No order was advanced during
  verification.
- All other constraints and column definitions are unchanged.
- Every running container retained its ID. Backend remained healthy on **v0.8.0**,
  revision `7c1b3cc49f784422ed4eefb1d35c245cbec88ee6`; the repair required no recreation.
- `MTOGO_FEATURE_CUSTOMER_FEEDBACK=true` was retained.
- All five public deployment smoke checks passed through the API and frontend domains.

The repair takes effect in the running application immediately. The SQL file remains a
manual deployment migration; publishing an image does not execute it. Takt delivery
records the migration, regression tests and this evidence, then follows the normal
image-publication workflow. Its verification/promotion and final board state are
recorded on #115.

## Rollback considerations

Keep the verified database backup and original constraint definitions private. Once
orders or deliveries use `READY_FOR_DELIVERY` or `CLAIMED`, restoring the six-value checks
would fail validation. Investigate current data and deploy a corrective migration rather
than rewriting statuses or restoring a whole database merely to reverse this schema
repair. Application rollback must also retain support for all persisted status values.

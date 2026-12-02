# Courier schema repair and Flyway adoption — 2 December 2026

Tracked in [MTOGO #119](https://github.com/EmilXavierVT/MTOGO/issues/119). Emil requested
the live database repair first, followed by automatic, tracked migrations.

## Database repairs made before the application rollout

The legacy production database had two additional delivery constraints that differed
from the current entity mapping and business flow:

- `deliverytime NOT NULL` rejected a new `CLAIMED` delivery because completion time is
  unknown until the courier marks it delivered. PostgreSQL returned SQLSTATE `23502`
  and the API returned 500.
- A single-column unique constraint on `deliveries.courier_id` would reject a courier's
  second historical delivery. The association is now many-to-one; one active delivery
  remains a service-level rule, and one assignment per order remains a database rule.

Both failures were reproduced against legacy PostgreSQL DDL through the real HTTP
claim path, before applying their fixes. The regression then completed the first
delivery and accepted a second delivery for the same courier.

| Operation | Completed, Copenhagen time | Observed result |
| --- | --- | --- |
| Permit a null completion time | 11:36:57 | Only `deliverytime` nullability changed; all nine tables' row fingerprints and other constraints matched |
| Remove obsolete courier uniqueness | 11:52:17 | Only the single-column courier uniqueness constraint was removed; existing delivery, feedback and all other rows were preserved |
| Explicit Flyway baseline | 12:01:30 | Successful BASELINE row at version 1; V2 reported pending; existing backend stayed healthy with the same container ID |

The two historical repair scripts are retained under `docs/migrations/issue-119-*.sql`.
Their corrections, together with #115's status-check repair, are now represented by
Flyway's packaged V1/V2 chain.

## Backup, enrollment and configuration

Verified custom-format backups were retained before the repairs and baseline. The
pre-baseline backup was **21,288 bytes**, and `pg_restore --list` read its catalog.
Private copies, original Compose/environment/image metadata and original schema details
are retained in the restricted issue rollout directory and on the operator's Mac.
Customer records and credentials are excluded from this repository.

Flyway Open Source **13.13.0** was run using the verified migration-capable maintenance
JAR/dependencies inside the existing Java 17 backend container. The maintenance app JAR
SHA-256 was `28d9faa4e3670d3f9dba787ab435ec43b749995c22320736e9bfa40625d2eace`.
The explicit `baseline-existing` command first required the nine known MTOGO tables
and Hibernate mapping validation, then recorded version 1 without executing V1 or
changing application records. Whole-row fingerprints matched across all nine tables.

Resolved original/candidate Compose configurations were compared privately. Only the
MTOGO backend's schema-generation action changed from `update` to `validate`; all other
services, credentials, metrics, feature settings and connections matched. The file was
replaced preserving its ownership and permissions. Its new environment setting takes
effect on backend recreation; the new application also sets Hibernate validation
explicitly in its own properties.

At enrollment, production still ran healthy backend **v0.8.1**. The baseline intentionally
left **V2 pending** so normal startup of the delivered migration-capable image performs
and records that migration automatically. The source rollout does not manually call
`migrate` against production before this startup.

## Verification and release evidence

The local quick check passed **135 Java tests** and **53 delivery-tool tests** without
failures or PostgreSQL skips. Focused migration cases passed on PostgreSQL **16.2**,
matching production. Packaging, PMD and JaCoCo gates also passed before enrollment.

Coverage includes a fresh database, explicit legacy enrollment, record preservation,
repeat startup, a changed migration checksum, transactional DDL rollback, rejection of
incomplete/unrelated schemas, and two full restaurant-ready → courier-claim → pickup →
delivered journeys. A new JVM also exercises the production factory with legacy
creation settings present at JVM startup, checking that saved rows and migration
history survive both startup and factory closure.

All five public deployment smoke checks passed after the early timestamp repair.
Takt promotion, publication, the resulting runtime revision, automatic V2 history and
the repeated-startup check are recorded on #119 as the delivery completes. See the
[migration guide](../database-migrations.md) for normal operation and future DDL changes.

Do not delete or repair migration history to undo the cutover. Retain the compatible
image, inspect migrations and live data, and use a corrective versioned migration.
Restoring an old database backup can discard customer activity since that backup.

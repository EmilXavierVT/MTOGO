# Automatic database migrations

[MTOGO #119](https://github.com/EmilXavierVT/MTOGO/issues/119) replaces Hibernate schema
creation/update in normal application startup with **Flyway Open Source 13.13.0** and
Hibernate validation. Java 17 and the existing PostgreSQL connection settings are used.

## Startup and tracking

`HibernateConfig` runs `DatabaseMigrations.migrate` before creating the entity manager
factory. The API starts only after migrations and Hibernate validation succeed.
SQL migrations are packaged in the application JAR from `src/main/resources/db/migration`.
Flyway records versions, checksums, timestamps and successful execution in
`public.flyway_schema_history`. Repeated startup validates the recorded migrations and
applies only pending versions.

The initial chain is:

| Version | Fresh database | Existing database enrolled at version 1 |
| --- | --- | --- |
| V1 — initial schema | Creates the nine application tables, columns, keys and checks | Represented by an explicit BASELINE history row |
| V2 — legacy delivery constraints | Records the same reconciliation as a normal migration | Updates legacy status checks, permits an unknown completion time at claim, and removes obsolete courier uniqueness |
| V3 — guest checkout | Makes orders.customer_id nullable and adds nullable customer_email | Keeps existing foreign keys and historical rows |

One delivery per order remains enforced. A courier may have multiple completed deliveries;
the service still enforces only one active delivery per courier under its existing locks.

Hibernate is explicitly configured with both schema settings set to `validate`, including
when a legacy JVM system property requests creation/update. Repository Compose also uses
validation. No normal startup path resets existing tables. The H2 and legacy PostgreSQL
test fixtures retain their explicitly disposable create/drop behavior.

Flyway validates migration files and checksums; Hibernate validates mapped table/column
compatibility. These checks do not discover every possible change to a database CHECK,
nullability or uniqueness rule. Versioned DDL and regression tests against an actual
legacy schema remain necessary.

## Existing database enrollment

An empty PostgreSQL database initializes automatically. A nonempty database without
migration history fails startup until an operator explicitly enrolls it. Automatic
`baselineOnMigrate` is disabled, and the application exposes no clean or history-repair
command.

For an existing installation, first retain a verified private database backup, the old
image digest and configuration. Confirm that the target is the intended MTOGO database.
Use the migration-capable image or a verified maintenance copy of its JAR/dependencies:

```sh
docker exec mtogo-backend java -cp 'app.jar:lib/*' \
  app.config.DatabaseMigrations baseline-existing
```

This command requires exactly the nine pre-Flyway MTOGO tables, no existing history table,
and a schema that passes Hibernate mapping validation. It records version 1 without
executing V1 or modifying existing application rows. It refuses empty, unrelated, partial
and already tracked schemas. Earlier installations missing other mapped columns require
investigation before enrollment.

The next normal application startup applies V2 and V3 automatically. For a first cutover where
the old running image has no migration class, the operator can copy the verified
migration-capable JAR/dependencies into a temporary maintenance directory and run the
same command with that classpath. Keep the existing API running during this baseline
operation; remove the temporary copy after the normal image deployment.

Use the production [deployment runbook](deployment.md) when changing Compose. Its
`JAVA_TOOL_OPTIONS` schema action must be `validate`; preserve the database connection,
secret, metrics, feature flags, container names and other services. An image update alone
does not apply changed Compose environment values, so recreate only the backend when
synchronizing those settings.

## Writing a migration

1. Follow Takt in the owning issue workspace and use the next unused version, for example
   `V3__describe_the_schema_change.sql`.
2. Put the SQL under `src/main/resources/db/migration`. Flyway owns its PostgreSQL
   transaction; omit explicit `BEGIN`/`COMMIT`. Use bounded lock waits when taking DDL locks.
3. Preserve existing rows and supported older images. Add columns/constraints deliberately;
   changing an entity annotation alone does not change the production schema.
4. Test initialization, an upgrade from the relevant legacy DDL, repeat startup and the
   affected business path against the disposable PostgreSQL database.
5. Run quick/full verification and deliver through Takt. Watchtower's next backend startup
   applies the packaged migration before opening the API.

Applied versioned SQL is immutable. Change it with a new migration; do not edit an applied
file or suppress checksum validation. `docs/migrations/issue-*.sql` contains historical
manual rollout artifacts, including the early #119 courier repairs. Those files are not
an automatic migration location; V1/V2 incorporate the adopted schema and corrections.

## Inspection, tests and failures

Inspect state without changing the database:

```sh
docker exec mtogo-backend java -cp 'app.jar:lib/*' app.config.DatabaseMigrations info
```

For database-level evidence:

```sql
SELECT installed_rank, version, description, type, checksum, installed_on, success
FROM public.flyway_schema_history ORDER BY installed_rank;
```

Set `MTOGO_COURIER_TEST_JDBC_URL` to a disposable database named `mtogo_courier_test`, using
the existing `courier_test` test role, then run:

```sh
./mvnw -B -ntp -Dtest=DatabaseMigrationsTest,StatusConstraintMigrationTest test
./scripts/check.sh quick
```

The integration suite covers fresh initialization, explicit legacy enrollment, existing
record preservation, two full courier journeys, repeated startup, changed checksums,
transaction rollback, incomplete-schema rejection and validation overriding legacy JVM
creation settings. CI selects PostgreSQL; an ordinary local run without that explicit
connection skips the PostgreSQL-only cases.

A failed migration or checksum check stops startup. PostgreSQL rolls back the failed
migration's transaction; previously successful versions stay recorded. Investigate the
failure and current data before restarting, modifying history or restoring a backup.
Keep an older compatible image available, and assess any DDL/data already applied before
an image rollback. Restoring a whole database can discard newer user activity.

## Primary references

- [Flyway Java API and startup ordering](https://documentation.red-gate.com/flyway/reference/usage/api-java).
- [Explicit baseline behavior](https://documentation.red-gate.com/flyway/reference/commands/baseline).
- [Baseline-on-migrate configuration](https://documentation.red-gate.com/flyway/reference/configuration/flyway-namespace/flyway-baseline-on-migrate-setting).
- [Checksum validation](https://documentation.red-gate.com/flyway/reference/commands/validate).

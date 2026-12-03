package app.config;

import app.App;
import app.entities.enums.Role;
import app.entities.enums.Status;
import app.entities.orderFlow.Delivery;
import app.entities.orderFlow.Order;
import app.entities.restaurant.Restaurant;
import app.entities.users.Courier;
import app.entities.users.User;
import app.support.SecurityTestData;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.javalin.Javalin;
import jakarta.persistence.EntityManagerFactory;
import java.math.BigDecimal;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.Statement;
import java.time.Duration;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Properties;
import java.util.UUID;
import java.util.concurrent.TimeUnit;
import org.flywaydb.core.api.FlywayException;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.junit.jupiter.api.io.TempDir;
import static org.junit.jupiter.api.Assertions.*;

@EnabledIfEnvironmentVariable(named = "MTOGO_COURIER_TEST_JDBC_URL", matches = "jdbc:postgresql:.*")
class DatabaseMigrationsTest {
    private static final String LEGACY = "'PENDING','ACCEPTED','REJECTED','UNDER_DELIVERY','DELIVERED','CANCELLED'";
    private static final Path MIGRATIONS = Path.of("src/main/resources/db/migration");
    private final ObjectMapper mapper = new ObjectMapper();
    private final HttpClient client = HttpClient.newHttpClient();
    @TempDir
    Path temporary;
    private Properties database;
    private Connection connection;
    private Statement sql;
    private EntityManagerFactory emf;
    private Javalin server;
    private SecurityTestData.Fixtures fixtures;
    private UUID courierId;

    @BeforeEach
    void start() throws Exception {
        String url = System.getenv("MTOGO_COURIER_TEST_JDBC_URL");
        if (!url.startsWith("jdbc:postgresql://") || !url.endsWith("/mtogo_courier_test")) {
            throw new IllegalArgumentException("Migration tests require the disposable mtogo_courier_test database");
        }
        database = HibernateBaseProperties.createBase();
        database.setProperty("hibernate.connection.url", url);
        database.setProperty("hibernate.connection.username", "courier_test");
        database.setProperty("hibernate.connection.password", "courier_test");
        database.setProperty("hibernate.show_sql", "false");
        connection = DriverManager.getConnection(url, "courier_test", "courier_test");
        sql = connection.createStatement();
        reset();
    }

    @AfterEach
    void stop() throws Exception {
        try {
            if (server != null) server.stop();
            if (emf != null) emf.close();
            if (sql != null) reset();
        } finally {
            if (sql != null) sql.close();
            if (connection != null) connection.close();
        }
    }

    @Test
    void freshStartupAppliesTrackedMigrationsAndRepeatedStartupPreservesData() throws Exception {
        emf = HibernateConfig.createMigratedFactory(database);
        populate();
        acceptedOrder();
        assertEquals("1,2,3", scalar("select string_agg(version, ',' order by installed_rank) from flyway_schema_history"));
        assertEquals("3", scalar("select count(*) from flyway_schema_history where success and checksum is not null"));
        String records = records();
        String history = history();
        emf.close();
        emf = HibernateConfig.createMigratedFactory(database);
        assertEquals(records, records());
        assertEquals(history, history());
        assertEquals(0, DatabaseMigrations.migrate(database).migrationsExecuted);
    }

    @Test
    void explicitlyBaselinedLegacySchemaUpgradesWithoutRewritingHistoryAndSupportsRepeatDeliveries() throws Exception {
        installLegacySchema();
        emf = HibernateEmfBuilder.build(DatabaseMigrations.validationProperties(database), true);
        populate();
        UUID historicalOrder = acceptedOrder();
        emf.runInTransaction(em -> {
            Order order = em.find(Order.class, historicalOrder);
            order.setStatus(Status.DELIVERED);
            Delivery saved = new Delivery();
            saved.setOrder(order);
            saved.setCourier(em.find(Courier.class, courierId));
            saved.setStatus(Status.DELIVERED);
            saved.setDeliveryTime(LocalDateTime.of(2026, 11, 1, 12, 0));
            em.persist(saved);
        });
        String records = records();
        assertThrows(FlywayException.class, () -> DatabaseMigrations.migrate(database));
        assertNull(scalar("select to_regclass('public.flyway_schema_history')::text"));

        DatabaseMigrations.baselineExisting(database);
        assertEquals(2, DatabaseMigrations.migrate(database).migrationsExecuted);

        assertEquals(records, records());
        assertNull(scalar("select customer_email from orders"));
        assertEquals("BASELINE,SQL,SQL", scalar("select string_agg(type, ',' order by installed_rank) from flyway_schema_history"));
        assertEquals("YES", scalar("select is_nullable from information_schema.columns where table_schema='public' "
                + "and table_name='deliveries' and column_name='deliverytime'"));
        assertEquals("0", scalar("select count(*) from pg_constraint where conrelid='public.deliveries'::regclass "
                + "and contype='u' and conkey=ARRAY[(select attnum from pg_attribute where "
                + "attrelid='public.deliveries'::regclass and attname='courier_id')]::smallint[]"));
        emf.close();
        emf = HibernateConfig.createMigratedFactory(database);
        server = App.createApp(emf, "migration-flow-test-secret-at-least-32-bytes").start("127.0.0.1", 0);
        String owner = login("restaurant_owner@example.test");
        String courier = login("tracked-courier@example.test");
        for (int attempt = 0; attempt < 2; attempt++) {
            UUID order = acceptedOrder();
            json(200, post("/api/owner/orders/" + order + "/ready", owner));
            String delivery = "/api/courier/orders/" + order + "/delivery/";
            JsonNode claimed = json(201, post(delivery + "accept", courier));
            assertEquals("CLAIMED", claimed.get("status").asText());
            assertTrue(claimed.get("deliveryTime").isNull());
            assertTrue(claimed.get("pickupTime").isNull());
            assertEquals("UNDER_DELIVERY", json(200, post(delivery + "pickup", courier)).get("status").asText());
            JsonNode delivered = json(200, post(delivery + "delivered", courier));
            assertEquals("DELIVERED", delivered.get("status").asText());
            assertFalse(delivered.get("deliveryTime").isNull());
            assertEquals(new BigDecimal("1.20"), delivered.get("earnedBonus").decimalValue().setScale(2));
        }
        assertEquals("3", scalar("select count(*) from deliveries"));
    }

    @Test
    void baselineRejectsEmptyUnrelatedAndAlreadyTrackedDatabases() throws Exception {
        assertThrows(IllegalStateException.class, () -> DatabaseMigrations.baselineExisting(database));
        sql.execute("create table unrelated (id integer)");
        assertThrows(IllegalStateException.class, () -> DatabaseMigrations.baselineExisting(database));
        assertNull(scalar("select to_regclass('public.flyway_schema_history')::text"));
        reset();
        DatabaseMigrations.migrate(database);
        assertThrows(IllegalStateException.class, () -> DatabaseMigrations.baselineExisting(database));
    }

    @Test
    void baselineRejectsAnIncompleteMappedSchemaBeforeCreatingHistory() throws Exception {
        sql.execute(Files.readString(MIGRATIONS.resolve("V1__initial_schema.sql")));
        sql.execute("alter table products drop column price");
        assertThrows(ExceptionInInitializerError.class, () -> DatabaseMigrations.baselineExisting(database));
        assertNull(scalar("select to_regclass('public.flyway_schema_history')::text"));
    }

    @Test
    void changedChecksumStopsPendingMigrationsWithoutRepairingHistory() throws Exception {
        copyMigrations();
        var flyway = DatabaseMigrations.configuration(database).locations("filesystem:" + temporary).load();
        flyway.migrate();
        String history = history();
        Path changed = temporary.resolve("V2__align_legacy_delivery_constraints.sql");
        Files.writeString(changed, Files.readString(changed) + "\nSELECT 42;\n");
        Files.writeString(temporary.resolve("V4__must_not_run.sql"), "create table must_not_run (id integer);");
        assertThrows(FlywayException.class, flyway::migrate);
        assertNull(scalar("select to_regclass('public.must_not_run')::text"));
        assertEquals(history, history());
    }

    @Test
    void failedMigrationRollsBackItsDdlAndDoesNotAdvanceTheVersion() throws Exception {
        copyMigrations();
        var flyway = DatabaseMigrations.configuration(database).locations("filesystem:" + temporary).load();
        flyway.migrate();
        String history = history();
        Files.writeString(temporary.resolve("V4__fails_atomically.sql"), """
                create table must_rollback (id integer);
                alter table deliveries alter column nonexistent_column drop not null;
                """);
        assertThrows(FlywayException.class, flyway::migrate);
        assertNull(scalar("select to_regclass('public.must_rollback')::text"));
        assertEquals(history, history());
    }

    @Test
    void hibernateValidatesInsteadOfRepairingAMissingMappedColumn() throws Exception {
        DatabaseMigrations.migrate(database);
        sql.execute("alter table products drop column price");
        assertThrows(ExceptionInInitializerError.class, () -> HibernateConfig.createMigratedFactory(database));
        assertEquals("0", scalar("select count(*) from information_schema.columns where table_schema='public' "
                + "and table_name='products' and column_name='price'"));
    }

    @Test
    void explicitValidationWinsOverLegacySchemaGenerationSystemProperties() throws Exception {
        emf = HibernateConfig.createMigratedFactory(database);
        populate();
        acceptedOrder();
        String records = records();
        String history = history();
        emf.close();
        String classpath = System.getProperty("surefire.test.class.path", System.getProperty("java.class.path"));
        Path output = temporary.resolve("startup.log");
        ProcessBuilder builder = new ProcessBuilder(Path.of(System.getProperty("java.home"), "bin", "java").toString(),
                "-cp", classpath, "app.config.MigrationStartupProcess");
        builder.environment().put("DEPLOYED", "true");
        builder.environment().put("DB_NAME", "mtogo_courier_test");
        builder.environment().put("DB_USERNAME", "courier_test");
        builder.environment().put("DB_PASSWORD", "courier_test");
        String url = database.getProperty("hibernate.connection.url");
        builder.environment().put("CONNECTION_STR", url.substring(0, url.lastIndexOf('/') + 1));
        builder.environment().put("JAVA_TOOL_OPTIONS", "-Djakarta.persistence.schema-generation.database.action=create "
                + "-Dhibernate.hbm2ddl.auto=create-drop");
        Process process = builder.redirectErrorStream(true).redirectOutput(output.toFile()).start();
        try {
            assertTrue(process.waitFor(30, TimeUnit.SECONDS), "Forked migration startup timed out");
            assertEquals(0, process.exitValue(), Files.readString(output));
        } finally {
            if (process.isAlive()) process.destroyForcibly();
        }
        assertEquals(records, records());
        assertEquals(history, history());
    }

    private void installLegacySchema() throws Exception {
        sql.execute(Files.readString(MIGRATIONS.resolve("V1__initial_schema.sql")));
        for (String table : List.of("orders", "deliveries")) {
            sql.execute("alter table " + table + " drop constraint " + table + "_status_check");
            sql.execute("alter table " + table + " add constraint " + table + "_status_check check (status in (" + LEGACY + "))");
        }
        sql.execute("alter table deliveries alter column deliverytime set not null");
        sql.execute("alter table deliveries add constraint legacy_one_delivery_per_courier unique (courier_id)");
    }

    private void populate() {
        fixtures = SecurityTestData.populate(emf);
        courierId = emf.callInTransaction(em -> {
            Courier courier = new Courier();
            courier.setName("Tracked courier");
            courier.setEmail("tracked-courier@example.test");
            courier.setPasswordHash(em.find(User.class, fixtures.accounts().get(Role.CUSTOMER)).getPasswordHash());
            courier.setRole(Role.COURIER);
            em.persist(courier);
            return courier.getId();
        });
    }

    private UUID acceptedOrder() {
        return emf.callInTransaction(em -> {
            Order order = new Order();
            order.setCustomer(em.find(User.class, fixtures.accounts().get(Role.CUSTOMER)));
            order.setRestaurant(em.find(Restaurant.class, fixtures.restaurant()));
            order.setCustomerName("Migration customer");
            order.setCustomerPhone("12345678");
            order.setDeliveryAddress("Migration address");
            order.setOrderTime(LocalDateTime.now());
            order.setStatus(Status.ACCEPTED);
            order.setTotalPrice(new BigDecimal("125.00"));
            order.setNetAmount(new BigDecimal("100.000"));
            order.setCommission(new BigDecimal("6.00"));
            em.persist(order);
            return order.getId();
        });
    }

    private String records() throws Exception {
        StringBuilder saved = new StringBuilder();
        for (String table : List.of("users", "restaurants", "orders", "deliveries")) {
            saved.append(scalar("select coalesce(jsonb_agg((to_jsonb(t) - 'customer_email') order by t.id)::text,'[]') from " + table + " t"));
        }
        return saved.toString();
    }

    private String history() throws Exception {
        return scalar("select jsonb_agg(to_jsonb(h) order by installed_rank)::text from flyway_schema_history h");
    }

    private String scalar(String query) throws Exception {
        try (var rows = sql.executeQuery(query)) {
            assertTrue(rows.next());
            return rows.getString(1);
        }
    }

    private void copyMigrations() throws Exception {
        try (var files = Files.list(MIGRATIONS)) {
            for (Path file : files.toList()) Files.copy(file, temporary.resolve(file.getFileName()));
        }
    }

    private void reset() throws Exception {
        sql.execute("drop schema public cascade");
        sql.execute("create schema public");
    }

    private String login(String email) throws Exception {
        HttpRequest request = HttpRequest.newBuilder(base("/api/auth/login"))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(mapper.writeValueAsString(
                        Map.of("email", email, "password", SecurityTestData.PASSWORD)))).build();
        return json(200, client.send(request, HttpResponse.BodyHandlers.ofString())).get("token").asText();
    }

    private HttpResponse<String> post(String path, String token) throws Exception {
        HttpRequest request = HttpRequest.newBuilder(base(path)).timeout(Duration.ofSeconds(5))
                .header("Authorization", "Bearer " + token).POST(HttpRequest.BodyPublishers.noBody()).build();
        return client.send(request, HttpResponse.BodyHandlers.ofString());
    }

    private JsonNode json(int status, HttpResponse<String> response) throws Exception {
        assertEquals(status, response.statusCode(), response.body());
        return mapper.readTree(response.body());
    }

    private URI base(String path) {
        return URI.create("http://127.0.0.1:" + server.port() + path);
    }
}

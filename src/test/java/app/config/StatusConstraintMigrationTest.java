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
import java.sql.SQLException;
import java.sql.Statement;
import java.time.Duration;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import static org.junit.jupiter.api.Assertions.*;

/** Exercises an existing PostgreSQL schema, unlike tests that create fresh enum constraints. */
@EnabledIfEnvironmentVariable(named = "MTOGO_COURIER_TEST_JDBC_URL", matches = "jdbc:postgresql:.*")
class StatusConstraintMigrationTest {
    private static final String LEGACY = "'PENDING','ACCEPTED','REJECTED','UNDER_DELIVERY','DELIVERED','CANCELLED'";
    private final ObjectMapper mapper = new ObjectMapper();
    private final HttpClient client = HttpClient.newHttpClient();
    private EntityManagerFactory emf;
    private Javalin server;
    private SecurityTestData.Fixtures fixtures;
    private Connection connection;
    private Statement sql;
    private UUID orderId;
    private UUID courierId;

    @BeforeEach
    void start() throws Exception {
        emf = CourierTestDatabase.create();
        fixtures = SecurityTestData.populate(emf);
        courierId = emf.callInTransaction(em -> {
            Courier courier = new Courier();
            courier.setName("Migration courier");
            courier.setEmail("migration-courier@example.test");
            courier.setPasswordHash(em.find(User.class, fixtures.accounts().get(Role.CUSTOMER)).getPasswordHash());
            courier.setRole(Role.COURIER);
            em.persist(courier);
            return courier.getId();
        });
        orderId = acceptedOrder();
        connection = DriverManager.getConnection(System.getenv("MTOGO_COURIER_TEST_JDBC_URL"), "courier_test", "courier_test");
        sql = connection.createStatement();
        for (String table : List.of("orders", "deliveries")) {
            sql.execute("alter table " + table + " drop constraint if exists " + table + "_status_check");
            sql.execute("alter table " + table + " add constraint " + table + "_status_check check (status in (" + LEGACY + "))");
        }
        server = App.createApp(emf, "migration-test-only-secret-at-least-32-bytes").start("127.0.0.1", 0);
    }

    @AfterEach
    void stop() throws Exception {
        try {
            if (server != null) server.stop();
            if (sql != null) {
                sql.execute("rollback");
                sql.close();
            }
            if (connection != null) connection.close();
        } finally {
            if (emf != null) emf.close();
        }
    }

    @Test
    void legacyReadyFailureAndCourierClaimAreRepaired() throws Exception {
        String owner = login("restaurant_owner@example.test");
        String readyPath = "/api/owner/orders/" + orderId + "/ready";
        // The production failure must be reproduced at the real HTTP/transaction boundary.
        assertEquals(500, request(readyPath, owner).statusCode());
        assertEquals("ACCEPTED", scalar("select status from orders where id='" + orderId + "'"));

        migrate();

        JsonNode ready = json(200, request(readyPath, owner));
        assertEquals("READY_FOR_DELIVERY", ready.get("status").asText());
        String courier = login("migration-courier@example.test");
        JsonNode claimed = json(201, request("/api/courier/orders/" + orderId + "/delivery/accept", courier));
        assertEquals("CLAIMED", claimed.get("status").asText());
        assertEquals("CLAIMED", scalar("select status from deliveries where order_id='" + orderId + "'"));
        String saved = rows();
        migrate();
        assertEquals(saved, rows(), "Repeating the migration must preserve newly used statuses and all saved fields");
    }

    @Test
    void legacyCompletionTimeDoesNotBlockClaimPickupAndCompletion() throws Exception {
        migrate();
        sql.execute("alter table deliveries alter column deliverytime set not null");
        sql.execute("alter table deliveries add constraint legacy_one_delivery_per_courier unique (courier_id)");
        String owner = login("restaurant_owner@example.test");
        json(200, request("/api/owner/orders/" + orderId + "/ready", owner));
        String courier = login("migration-courier@example.test");
        String path = "/api/courier/orders/" + orderId + "/delivery/";
        assertEquals(500, request(path + "accept", courier).statusCode());
        assertEquals("0", scalar("select count(*) from deliveries"));

        sql.execute(Files.readString(Path.of("docs/migrations/issue-119-delivery-completion-time.sql")));

        JsonNode claimed = json(201, request(path + "accept", courier));
        assertEquals("CLAIMED", claimed.get("status").asText());
        assertTrue(claimed.get("deliveryTime").isNull());
        assertTrue(claimed.get("pickupTime").isNull());
        String saved = rows();
        sql.execute(Files.readString(Path.of("docs/migrations/issue-119-delivery-completion-time.sql")));
        assertEquals(saved, rows());
        assertEquals("UNDER_DELIVERY", json(200, request(path + "pickup", courier)).get("status").asText());
        JsonNode completed = json(200, request(path + "delivered", courier));
        assertEquals("DELIVERED", completed.get("status").asText());
        assertFalse(completed.get("deliveryTime").isNull());
        sql.execute(Files.readString(Path.of("docs/migrations/issue-119-courier-delivery-history.sql")));
        UUID secondOrder = acceptedOrder();
        json(200, request("/api/owner/orders/" + secondOrder + "/ready", owner));
        String secondPath = "/api/courier/orders/" + secondOrder + "/delivery/";
        assertEquals("CLAIMED", json(201, request(secondPath + "accept", courier)).get("status").asText());
        assertEquals("2", scalar("select count(*) from deliveries"));
    }

    @Test
    void migrationPreservesLegacyRowsAndAllowsExactlyTheApplicationStatuses() throws Exception {
        UUID deliveryId = legacyDelivery();
        String saved = rows();
        migrate();
        migrate();
        assertEquals(saved, rows());
        assertEquals("2", scalar("select count(*) from pg_constraint where conname in "
                + "('orders_status_check','deliveries_status_check') and convalidated"));

        for (String table : List.of("orders", "deliveries")) {
            UUID id = table.equals("orders") ? orderId : deliveryId;
            for (Status status : Status.values()) {
                connection.setAutoCommit(false);
                try {
                    assertEquals(1, sql.executeUpdate(update(table, id, status.name())));
                } finally {
                    connection.rollback();
                    connection.setAutoCommit(true);
                }
            }
            SQLException error = assertThrows(SQLException.class, () -> sql.executeUpdate(update(table, id, "UNKNOWN_STATUS")));
            assertEquals("23514", error.getSQLState());
        }
        assertEquals(saved, rows());
    }

    @Test
    void unexpectedOrderStatusLeavesBothConstraintsAndAllRowsUnchanged() throws Exception {
        legacyDelivery();
        refusesUnexpectedData("orders", orderId);
    }

    @Test
    void unexpectedDeliveryStatusLeavesBothConstraintsAndAllRowsUnchanged() throws Exception {
        refusesUnexpectedData("deliveries", legacyDelivery());
    }

    private void refusesUnexpectedData(String table, UUID id) throws Exception {
        sql.execute("alter table " + table + " drop constraint " + table + "_status_check");
        sql.execute("alter table " + table + " add constraint " + table
                + "_status_check check (status in (" + LEGACY + ",'UNKNOWN_STATUS'))");
        sql.executeUpdate(update(table, id, "UNKNOWN_STATUS"));
        String saved = rows();
        String constraints = constraintDefinitions();
        SQLException error = assertThrows(SQLException.class, this::migrate);
        assertEquals("P0001", error.getSQLState());
        sql.execute("rollback");
        assertEquals(saved, rows());
        assertEquals(constraints, constraintDefinitions());
    }

    private void migrate() throws Exception {
        sql.execute(Files.readString(Path.of("docs/migrations/issue-115-status-constraints.sql")));
    }

    private String rows() throws SQLException {
        return scalar("select coalesce(jsonb_agg(to_jsonb(o) order by o.id)::text,'[]') from orders o")
                + scalar("select coalesce(jsonb_agg(to_jsonb(d) order by d.id)::text,'[]') from deliveries d");
    }

    private String constraintDefinitions() throws SQLException {
        return scalar("select string_agg(conname || ':' || pg_get_constraintdef(oid), ';' order by conname) "
                + "from pg_constraint where conname in ('orders_status_check','deliveries_status_check')");
    }

    private String scalar(String query) throws SQLException {
        try (var rows = sql.executeQuery(query)) {
            assertTrue(rows.next());
            return rows.getString(1);
        }
    }

    private String update(String table, UUID id, String status) {
        return "update " + table + " set status='" + status + "' where id='" + id + "'";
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

    private UUID legacyDelivery() {
        UUID secondOrder = acceptedOrder();
        return emf.callInTransaction(em -> {
            Delivery delivery = new Delivery();
            delivery.setOrder(em.find(Order.class, secondOrder));
            delivery.setCourier(em.find(Courier.class, courierId));
            delivery.setStatus(Status.PENDING);
            em.persist(delivery);
            return delivery.getId();
        });
    }

    private String login(String email) throws Exception {
        String credentials = mapper.writeValueAsString(Map.of("email", email, "password", SecurityTestData.PASSWORD));
        HttpRequest request = HttpRequest.newBuilder(base("/api/auth/login"))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(credentials)).build();
        return json(200, client.send(request, HttpResponse.BodyHandlers.ofString())).get("token").asText();
    }

    private JsonNode json(int status, HttpResponse<String> response) throws Exception {
        assertEquals(status, response.statusCode(), response.body());
        return mapper.readTree(response.body());
    }

    private HttpResponse<String> request(String path, String token) throws Exception {
        HttpRequest request = HttpRequest.newBuilder(base(path)).timeout(Duration.ofSeconds(5))
                .header("Authorization", "Bearer " + token).POST(HttpRequest.BodyPublishers.noBody()).build();
        return client.send(request, HttpResponse.BodyHandlers.ofString());
    }

    private URI base(String path) {
        return URI.create("http://127.0.0.1:" + server.port() + path);
    }
}

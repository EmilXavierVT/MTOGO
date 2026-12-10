package app.controller;

import app.App;
import app.config.H2TestDatabase;
import app.entities.enums.Role;
import app.entities.enums.Status;
import app.entities.orderFlow.Order;
import app.entities.restaurant.Menu;
import app.entities.restaurant.Product;
import app.entities.restaurant.Restaurant;
import app.entities.users.User;
import app.support.SecurityTestData;
import app.support.AddressRegistryStub;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.javalin.Javalin;
import jakarta.persistence.EntityManager;
import jakarta.persistence.EntityManagerFactory;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

class CheckoutIntegrationTest {
    private static final String ORDERS = "/api/customer/orders";
    private static final String ADMIN_ORDERS = "/api/admin/orders";
    private static final LocalDateTime ADMIN_ORDER_TIME = LocalDateTime.of(2026, 1, 1, 12, 0);
    private final ObjectMapper mapper = new ObjectMapper();
    private final HttpClient client = HttpClient.newHttpClient();
    private EntityManagerFactory emf;
    private Javalin server;
    private SecurityTestData.Fixtures fixtures;
    private UUID productId;
    private AddressRegistryStub registry;

    @BeforeEach
    void start() {
        emf = H2TestDatabase.create();
        fixtures = SecurityTestData.populate(emf);
        emf.runInTransaction(em -> {
            Restaurant restaurant = em.find(Restaurant.class, fixtures.restaurant());
            restaurant.setName("Checkout restaurant");
            Menu menu = new Menu();
            menu.setName("Lunch");
            menu.setRestaurant(restaurant);
            em.persist(menu);
            Product product = new Product();
            product.setMenu(menu);
            product.setName("Burger");
            product.setPrice(new BigDecimal("50.00"));
            product.setAvailable(true);
            em.persist(product);
            productId = product.getId();
        });
        registry = new AddressRegistryStub();
        server = App.createApp(emf, "checkout-test-only-secret-at-least-32-bytes", registry.client()).start("127.0.0.1", 0);
    }

    @AfterEach
    void stop() {
        try {
            if (server != null) server.stop();
        } finally {
            if (emf != null) emf.close();
            if (registry != null) registry.close();
        }
    }

    @Test
    void invalidDirectApiAddressesLeaveTheCustomersOrderListEmpty() throws Exception {
        String customer = login("customer@example.test");
        for (String address : List.of("", "   ", "Sortemosevej", "Invented Street 999, 9999 Nowhere")) {
            var body = (com.fasterxml.jackson.databind.node.ObjectNode) mapper.readTree(checkout("100.00", "APPROVED"));
            body.put("address", address);
            JsonNode failure = json(400, request("POST", ORDERS, customer, body.toString()));
            assertEquals("ADDRESS_INVALID", failure.get("code").asText());
        }
        for (String id : List.of("", "not-an-id", "1-1-1-1-1", UUID.randomUUID().toString())) {
            var body = (com.fasterxml.jackson.databind.node.ObjectNode) mapper.readTree(checkout("100.00", "APPROVED"));
            body.put("addressId", id);
            assertEquals("ADDRESS_INVALID", json(400, request("POST", ORDERS, customer, body.toString())).get("code").asText());
        }
        var missing = (com.fasterxml.jackson.databind.node.ObjectNode) mapper.readTree(checkout("100.00", "APPROVED"));
        missing.remove("address");
        assertEquals("ADDRESS_INVALID", json(400, request("POST", ORDERS, customer, missing.toString())).get("code").asText());
        assertEquals(0, json(200, request("GET", ORDERS, customer, null)).size());
        missing.put("addressId", AddressRegistryStub.ID);
        assertEquals(AddressRegistryStub.LABEL,
                json(201, request("POST", ORDERS, customer, missing.toString())).get("deliveryAddress").asText());
    }

    @Test
    void unavailableRegistryAndInvalidJsonFailClosedAndAllowRetry() throws Exception {
        String customer = login("customer@example.test");
        var body = (com.fasterxml.jackson.databind.node.ObjectNode) mapper.readTree(checkout("100.00", "APPROVED"));
        body.put("addressId", AddressRegistryStub.ID);
        for (int status : List.of(503, 429, 200)) {
            registry.respondWith(status, "not valid JSON");
            JsonNode failure = json(503, request("POST", ORDERS, customer, body.toString()));
            assertEquals("ADDRESS_LOOKUP_UNAVAILABLE", failure.get("code").asText());
            assertEquals("ADDRESS_LOOKUP_UNAVAILABLE", json(503,
                    request("GET", "/api/customer/addresses?q=Bjertvej", customer, null)).get("code").asText());
            assertEquals(0, json(200, request("GET", ORDERS, customer, null)).size());
        }
        registry.restore();
        json(201, request("POST", ORDERS, customer, body.toString()));
        assertEquals(1, json(200, request("GET", ORDERS, customer, null)).size());
    }

    @Test
    void provisionalRetiredOrIncompleteAddressesAreRejectedAtCheckout() throws Exception {
        String customer = login("customer@example.test");
        var body = (com.fasterxml.jackson.databind.node.ObjectNode) mapper.readTree(checkout("100.00", "APPROVED"));
        body.put("addressId", AddressRegistryStub.ID);
        for (String status : List.of("2", "4", "5")) {
            var response = mapper.readTree(AddressRegistryStub.addressJson());
            ((com.fasterxml.jackson.databind.node.ObjectNode) response.path("adresse")).put("status", status);
            registry.respondWith(200, response.toString());
            assertEquals("ADDRESS_INVALID", json(400, request("POST", ORDERS, customer, body.toString())).get("code").asText());
        }
        var response = mapper.readTree(AddressRegistryStub.addressJson());
        var house = (com.fasterxml.jackson.databind.node.ObjectNode) response.at("/adresse/husnummer");
        house.put("status", "4");
        registry.respondWith(200, response.toString());
        json(400, request("POST", ORDERS, customer, body.toString()));
        house.put("status", "3").put("husnummertekst", "");
        registry.respondWith(200, response.toString());
        json(400, request("POST", ORDERS, customer, body.toString()));
        assertEquals(0, json(200, request("GET", ORDERS, customer, null)).size());
    }

    @Test
    void emptySearchAndDisconnectedRegistryAreDifferentOutcomes() throws Exception {
        String customer = login("customer@example.test");
        registry.respondWith(200, "{\"status\":\"ok\",\"fund\":[]}");
        assertEquals(0, json(200, request("GET", "/api/customer/addresses?q=Invented", customer, null)).size());
        registry.close();
        assertEquals("ADDRESS_LOOKUP_UNAVAILABLE", json(503,
                request("GET", "/api/customer/addresses?q=Bjertvej", customer, null)).get("code").asText());
        assertEquals("ADDRESS_LOOKUP_UNAVAILABLE", json(503,
                request("POST", ORDERS, customer, checkout("100.00", "APPROVED"))).get("code").asText());
        assertEquals(0, json(200, request("GET", ORDERS, customer, null)).size());
    }

    @Test
    void addressSearchSeparatesCompleteAddressesFromStreetRefinements() throws Exception {
        String customer = login("customer@example.test");
        HttpResponse<String> found = request("GET", "/api/customer/addresses?q=Bjertvej", customer, null);
        JsonNode addresses = json(200, found);
        assertEquals("no-store", found.headers().firstValue("Cache-Control").orElseThrow());
        assertEquals(AddressRegistryStub.ID, addresses.at("/0/id").asText());
        assertEquals(AddressRegistryStub.LABEL, addresses.at("/0/label").asText());
        assertTrue(addresses.at("/0/selectable").asBoolean());
        JsonNode streets = json(200, request("GET", "/api/customer/addresses?q=Sortemosevej", customer, null));
        assertFalse(streets.at("/0/selectable").asBoolean());
        assertEquals(0, json(200, request("GET", "/api/customer/addresses?q=", customer, null)).size());
        json(400, request("GET", "/api/customer/addresses?q=" + "a".repeat(74), customer, null));
        json(200, request("GET", "/api/customer/addresses?q=Bjertvej", null, null));
        json(403, request("GET", "/api/customer/addresses?q=Bjertvej", login("courier@example.test"), null));
    }

    @Test
    void selectedAddressIdUsesRegistrySnapshotEvenWhenClientTextIsForged() throws Exception {
        String customer = login("customer@example.test");
        var body = (com.fasterxml.jackson.databind.node.ObjectNode) mapper.readTree(checkout("100.00", "APPROVED"));
        body.put("addressId", AddressRegistryStub.ID.toUpperCase(java.util.Locale.ROOT)).put("address", "Invented Street 999");
        JsonNode created = json(201, request("POST", ORDERS, customer, mapper.writeValueAsString(body)));
        assertEquals(AddressRegistryStub.LABEL, created.get("deliveryAddress").asText());
        registry.close();
        JsonNode saved = customerOrder(customer, created.get("id").asText());
        assertEquals(AddressRegistryStub.LABEL, saved.get("deliveryAddress").asText());
        assertEquals(saved, json(200, request("GET", ORDERS, customer, null)).get(0));
    }

    @Test
    void streetNameAloneCannotCreateAnOrderThroughTheApi() throws Exception {
        String customer = login("customer@example.test");
        var body = mapper.readTree(checkout("100.00", "APPROVED"));
        ((com.fasterxml.jackson.databind.node.ObjectNode) body).put("address", "Sortemosevej");
        JsonNode failure = json(400, request("POST", ORDERS, customer, mapper.writeValueAsString(body)));
        assertEquals("ADDRESS_INVALID", failure.get("code").asText());
        assertEquals(0, json(200, request("GET", ORDERS, customer, null)).size());
    }

    @Test
    void confirmationReloadUsesSavedOrderAndNeverCreatesAnotherOrder() throws Exception {
        String token = login("customer@example.test");
        JsonNode created = json(201, request("POST", ORDERS, token, checkout("100.00", "APPROVED")));
        try (var em = emf.createEntityManager()) {
            Order order = em.find(Order.class, UUID.fromString(created.get("id").asText()));
            assertEquals(fixtures.accounts().get(Role.CUSTOMER), order.getCustomer().getId());
            assertEquals("customer@example.test", order.getCustomerEmail());
        }
        assertEquals("PENDING", created.get("status").asText());
        assertEquals("Checkout restaurant", created.at("/restaurant/name").asText());
        assertEquals("Customer at checkout", created.get("customerName").asText());
        assertEquals("12345678", created.get("customerPhone").asText());
        assertEquals(AddressRegistryStub.LABEL, created.get("deliveryAddress").asText());
        assertEquals(2, created.at("/lines/0/quantity").asInt());
        assertFalse(created.has("customer"));
        assertFalse(created.has("commission"));

        emf.runInTransaction(em -> {
            Product product = em.find(Product.class, productId);
            product.setName("Changed menu name");
            product.setPrice(new BigDecimal("200.00"));
            product.setAvailable(false);
            em.find(User.class, fixtures.accounts().get(Role.CUSTOMER)).setName("Changed profile name");
        });

        for (int reload = 0; reload < 2; reload++) {
            HttpResponse<String> response = request("GET", ORDERS + "/" + created.get("id").asText(), token, null);
            JsonNode saved = json(200, response);
            assertEquals("no-store", response.headers().firstValue("Cache-Control").orElseThrow());
            assertEquals(created.get("id"), saved.get("id"));
            assertEquals(created.get("customerName"), saved.get("customerName"));
            assertEquals("Burger", saved.at("/lines/0/productName").asText());
            assertEquals(0, new BigDecimal("50.00").compareTo(saved.at("/lines/0/unitPrice").decimalValue()));
            assertEquals(0, new BigDecimal("100.00").compareTo(saved.get("total").decimalValue()));
        }
        assertOrderCount(1);
    }

    @Test
    void changedPricesReturnAQuoteAndRequireANewAcceptedTotal() throws Exception {
        String token = login("customer@example.test");
        emf.runInTransaction(em -> em.find(Product.class, productId).setPrice(new BigDecimal("60.00")));
        JsonNode conflict = json(409, request("POST", ORDERS, token, checkout("100.00", "APPROVED")));
        assertEquals("PRICE_CHANGED", conflict.get("code").asText());
        assertEquals(0, new BigDecimal("120.00").compareTo(conflict.get("updatedTotal").decimalValue()));
        assertEquals(productId.toString(), conflict.at("/products/0/productId").asText());
        assertEquals("Burger", conflict.at("/products/0/productName").asText());
        assertEquals(0, new BigDecimal("60.00").compareTo(conflict.at("/products/0/unitPrice").decimalValue()));
        assertOrderCount(0);
        json(201, request("POST", ORDERS, token, checkout("120.00", "APPROVED")));
        assertOrderCount(1);
    }

    @Test
    void unavailableAndRemovedDishesAreIdentifiedWithoutCreatingOrders() throws Exception {
        String token = login("customer@example.test");
        emf.runInTransaction(em -> em.find(Product.class, productId).setAvailable(false));
        JsonNode unavailable = json(409, request("POST", ORDERS, token, checkout("100.00", "APPROVED")));
        assertEquals("PRODUCT_UNAVAILABLE", unavailable.get("code").asText());
        assertEquals(productId.toString(), unavailable.get("productId").asText());
        emf.runInTransaction(em -> em.remove(em.find(Product.class, productId)));
        JsonNode removed = json(404, request("POST", ORDERS, token, checkout("100.00", "APPROVED")));
        assertEquals("PRODUCT_UNAVAILABLE", removed.get("code").asText());
        assertEquals(productId.toString(), removed.get("productId").asText());
        assertOrderCount(0);
    }

    @Test
    void declinedSimulationDoesNotCreateAnOrder() throws Exception {
        json(402, request("POST", ORDERS, login("customer@example.test"), checkout("100.00", "DECLINED")));
        assertOrderCount(0);
    }

    @Test
    void otherCustomersCannotReadAConfirmation() throws Exception {
        JsonNode created = json(201, request("POST", ORDERS, login("customer@example.test"), checkout("100.00", "APPROVED")));
        json(404, request("GET", ORDERS + "/" + created.get("id").asText(), login("other-customer@example.test"), null));
        json(404, request("GET", ORDERS + "/" + UUID.randomUUID(), login("customer@example.test"), null));
    }

    @Test
    void nonCustomersCannotCheckoutOrReadConfirmations() throws Exception {
        for (String role : List.of("courier", "admin", "restaurant_owner")) {
            String token = login(role + "@example.test");
            json(403, request("POST", ORDERS, token, checkout("100.00", "APPROVED")));
            json(403, request("GET", ORDERS + "/" + UUID.randomUUID(), token, null));
        }
        assertOrderCount(0);
    }

    @Test
    void missingOrInvalidAuthenticationIsRejected() throws Exception {
        json(400, request("POST", ORDERS, null, checkout("100.00", "APPROVED")));
        json(401, request("POST", ORDERS, "invalid-token", checkout("100.00", "APPROVED")));
        json(401, request("GET", ORDERS + "/" + UUID.randomUUID(), "invalid-token", null));
    }

    @Test
    void malformedConfirmationIdsAreRejected() throws Exception {
        String token = login("customer@example.test");
        json(400, request("GET", ORDERS + "/not-a-uuid", token, null));
        json(400, request("GET", ORDERS + "/1-1-1-1-1", token, null));
    }

    @Test
    void restaurantOwnerCanAcceptAndReadyOwnOrderOnly() throws Exception {
        JsonNode created = json(201, request("POST", ORDERS, login("customer@example.test"), checkout("100.00", "APPROVED")));
        String path = "/api/owner/orders/" + created.get("id").asText();
        String owner = login("restaurant_owner@example.test");
        json(401, request("POST", path + "/accept", null, null));
        json(403, request("POST", path + "/accept", login("customer@example.test"), null));
        json(403, request("POST", path + "/accept", login("other-owner@example.test"), null));
        json(400, request("POST", "/api/owner/orders/not-a-uuid/accept", owner, null));
        assertEquals("ACCEPTED", json(200, request("POST", path + "/accept", owner, null)).get("status").asText());
        json(409, request("POST", path + "/reject", owner, null));
        assertEquals("READY_FOR_DELIVERY", json(200, request("POST", path + "/ready", owner, null)).get("status").asText());
        json(409, request("POST", path + "/ready", owner, null));
    }

    @Test
    void restaurantRejectionIsPersistedAndCannotBeRepeated() throws Exception {
        JsonNode created = json(201, request("POST", ORDERS, login("customer@example.test"), checkout("100.00", "APPROVED")));
        String path = "/api/owner/orders/" + created.get("id").asText();
        String owner = login("restaurant_owner@example.test");
        JsonNode rejected = json(200, request("POST", path + "/reject", owner, null));
        assertEquals("REJECTED", rejected.get("status").asText());
        assertEquals(0, new BigDecimal("100.00").compareTo(rejected.get("refundedAmount").decimalValue()));
        assertFalse(rejected.get("refundedAt").isNull());
        json(409, request("POST", path + "/reject", owner, null));
        try (var em = emf.createEntityManager()) {
            var order = em.find(app.entities.orderFlow.Order.class, UUID.fromString(created.get("id").asText()));
            assertEquals(new BigDecimal("100.00"), order.getRefundedAmount());
            assertEquals(new BigDecimal("4.80"), order.getCommission());
        }
    }

    @Test
    void fullJourneyFromCheckoutToDeliveryKeepsSavedAmountsAndBonus() throws Exception {
        emf.runInTransaction(em -> {
            app.entities.users.Courier courier = new app.entities.users.Courier();
            courier.setName("journey");
            courier.setEmail("journey-courier@example.test");
            courier.setPasswordHash(em.find(app.entities.users.User.class,
                    fixtures.accounts().get(app.entities.enums.Role.CUSTOMER)).getPasswordHash());
            courier.setRole(app.entities.enums.Role.COURIER);
            em.persist(courier);
        });
        String customer = login("customer@example.test");
        String owner = login("restaurant_owner@example.test");
        String courier = login("journey-courier@example.test");

        JsonNode created = json(201, request("POST", ORDERS, customer, checkout("100.00", "APPROVED")));
        String orderId = created.get("id").asText();
        String ownerPath = "/api/owner/orders/" + orderId;
        String courierPath = "/api/courier/orders/" + orderId + "/delivery/";

        assertEquals("PENDING", created.get("status").asText());
        assertEquals("ACCEPTED", json(200, request("POST", ownerPath + "/accept", owner, null)).get("status").asText());
        assertEquals("READY_FOR_DELIVERY", json(200, request("POST", ownerPath + "/ready", owner, null)).get("status").asText());
        JsonNode claimed = json(201, request("POST", courierPath + "accept", courier, null));
        json(200, request("POST", courierPath + "pickup", courier, null));
        JsonNode delivered = json(200, request("POST", courierPath + "delivered", courier, null));

        assertEquals("DELIVERED", delivered.get("status").asText());
        assertEquals(claimed.get("courierId"), delivered.get("courierId"));
        assertEquals(new BigDecimal("0.96"), delivered.get("earnedBonus").decimalValue().setScale(2));
        assertEquals(204, request("GET", "/api/courier/delivery/active", courier, null).statusCode());
        assertEquals("DELIVERED", json(200, request("GET", ORDERS + "/" + orderId, customer, null)).get("status").asText());
        JsonNode ownerOrders = json(200, request("GET", "/api/owner/orders", owner, null));
        assertEquals(orderId, ownerOrders.get(0).get("id").asText());
        assertEquals("DELIVERED", ownerOrders.get(0).get("status").asText());
        try (var em = emf.createEntityManager()) {
            var order = em.find(app.entities.orderFlow.Order.class, UUID.fromString(orderId));
            assertEquals("DELIVERED", order.getStatus().name());
            assertEquals(0, new BigDecimal("100.00").compareTo(order.getTotalPrice()));
            assertEquals(0, new BigDecimal("80.00").compareTo(order.getNetAmount()));
            assertEquals(new BigDecimal("4.80"), order.getCommission());
        }
    }

    @Test
    void restaurantOwnerListsOnlyOwnRestaurantOrdersNewestFirst() throws Exception {
        String customer = login("customer@example.test");
        JsonNode older = json(201, request("POST", ORDERS, customer, checkout("100.00", "APPROVED")));
        JsonNode newer = json(201, request("POST", ORDERS, customer, checkout("100.00", "APPROVED")));
        UUID olderId = UUID.fromString(older.get("id").asText());
        UUID newerId = UUID.fromString(newer.get("id").asText());
        emf.runInTransaction(em -> {
            em.find(Order.class, olderId).setOrderTime(LocalDateTime.of(2026, 1, 1, 12, 0));
            em.find(Order.class, newerId).setOrderTime(LocalDateTime.of(2026, 1, 2, 12, 0));
        });

        HttpResponse<String> response = request("GET", "/api/owner/orders", login("restaurant_owner@example.test"), null);
        JsonNode list = json(200, response);
        assertEquals("no-store", response.headers().firstValue("Cache-Control").orElseThrow());
        assertEquals(2, list.size());
        assertEquals(newer.get("id"), list.get(0).get("id"));
        assertEquals(older.get("id"), list.get(1).get("id"));
        assertEquals("PENDING", list.get(0).get("status").asText());
        assertEquals("Customer at checkout", list.get(0).get("customerName").asText());
        assertEquals("Burger", list.at("/0/lines/0/productName").asText());
        assertEquals(0, new BigDecimal("100.00").compareTo(list.get(0).get("total").decimalValue()));

        JsonNode otherOwnersList = json(200, request("GET", "/api/owner/orders", login("other-owner@example.test"), null));
        assertEquals(0, otherOwnersList.size());
    }

    @Test
    void onlyAuthenticatedRestaurantOwnersCanListOwnerOrders() throws Exception {
        json(401, request("GET", "/api/owner/orders", null, null));
        json(401, request("GET", "/api/owner/orders", "invalid-token", null));
        for (String role : List.of("customer", "courier", "admin")) {
            json(403, request("GET", "/api/owner/orders", login(role + "@example.test"), null));
        }
    }

    @Test
    void historyIsEmptyAndRequiresCustomerAuthentication() throws Exception {
        String customer = login("customer@example.test");
        JsonNode empty = json(200, request("GET", ORDERS, customer, null));
        assertEquals(0, empty.size());
        json(401, request("GET", ORDERS, null, null));
        for (String role : List.of("courier", "admin", "restaurant_owner")) {
            json(403, request("GET", ORDERS, login(role + "@example.test"), null));
        }
    }

    @Test
    void historyContainsOnlyOwnOrdersNewestFirstAndSavedSnapshots() throws Exception {
        String customer = login("customer@example.test");
        JsonNode older = json(201, request("POST", ORDERS, customer, checkout("100.00", "APPROVED")));
        JsonNode newer = json(201, request("POST", ORDERS, customer, checkout("100.00", "APPROVED")));
        json(201, request("POST", ORDERS, login("other-customer@example.test"), checkout("100.00", "APPROVED")));
        UUID olderId = UUID.fromString(older.get("id").asText());
        UUID newerId = UUID.fromString(newer.get("id").asText());
        emf.runInTransaction(em -> {
            em.find(Order.class, olderId).setOrderTime(LocalDateTime.of(2026, 1, 1, 12, 0));
            em.find(Order.class, newerId).setOrderTime(LocalDateTime.of(2026, 1, 2, 12, 0));
            Product product = em.find(Product.class, productId);
            product.setName("Changed dish");
            product.setPrice(new BigDecimal("200.00"));
            product.setAvailable(false);
        });
        HttpResponse<String> response = request("GET", ORDERS, customer, null);
        JsonNode history = json(200, response);
        assertEquals("no-store", response.headers().firstValue("Cache-Control").orElseThrow());
        assertEquals(2, history.size());
        assertEquals(newer.get("id"), history.get(0).get("id"));
        assertEquals(older.get("id"), history.get(1).get("id"));
        for (JsonNode order : history) {
            assertEquals("Burger", order.at("/lines/0/productName").asText());
            assertEquals(2, order.at("/lines/0/quantity").asInt());
            assertEquals(0, new BigDecimal("50.00").compareTo(order.at("/lines/0/unitPrice").decimalValue()));
            assertEquals(0, new BigDecimal("100.00").compareTo(order.get("total").decimalValue()));
            assertEquals(order, json(200, request("GET", ORDERS + "/" + order.get("id").asText(), customer, null)));
        }
        json(404, request("GET", ORDERS + "/" + olderId, login("other-customer@example.test"), null));
    }

    @Test
    void refundAppearsInHistoryAndDetailWhileStatusesStayCurrent() throws Exception {
        String customer = login("customer@example.test");
        JsonNode rejected = json(201, request("POST", ORDERS, customer, checkout("100.00", "APPROVED")));
        JsonNode progressing = json(201, request("POST", ORDERS, customer, checkout("100.00", "APPROVED")));
        String owner = login("restaurant_owner@example.test");
        String rejectedId = rejected.get("id").asText();
        String progressingId = progressing.get("id").asText();
        assertEquals("PENDING", customerOrder(customer, progressingId).get("status").asText());
        json(200, request("POST", "/api/owner/orders/" + rejectedId + "/reject", owner, null));
        JsonNode detail = customerOrder(customer, rejectedId);
        assertEquals("REJECTED", detail.get("status").asText());
        assertEquals(0, new BigDecimal("100.00").compareTo(detail.get("refundedAmount").decimalValue()));
        assertFalse(detail.get("refundedAt").isNull());
        JsonNode history = json(200, request("GET", ORDERS, customer, null));
        JsonNode listedRejection = history.get(0).get("id").asText().equals(rejectedId) ? history.get(0) : history.get(1);
        assertEquals(detail, listedRejection);
        json(200, request("POST", "/api/owner/orders/" + progressingId + "/accept", owner, null));
        assertEquals("ACCEPTED", customerOrder(customer, progressingId).get("status").asText());
        json(200, request("POST", "/api/owner/orders/" + progressingId + "/ready", owner, null));
        assertEquals("READY_FOR_DELIVERY", customerOrder(customer, progressingId).get("status").asText());
        for (Status status : List.of(Status.UNDER_DELIVERY, Status.DELIVERED)) {
            emf.runInTransaction(em -> em.find(Order.class, UUID.fromString(progressingId)).setStatus(status));
            assertEquals(status.name(), customerOrder(customer, progressingId).get("status").asText());
            JsonNode current = json(200, request("GET", ORDERS, customer, null));
            JsonNode listed = current.get(0).get("id").asText().equals(progressingId) ? current.get(0) : current.get(1);
            assertEquals(status.name(), listed.get("status").asText());
        }
    }

    @Test
    void savedBilingualAndBaseOnlyOrderNamesAndPricesSurviveLaterDishEdits() throws Exception {
        String customer = login("customer@example.test");
        JsonNode baseOnly = json(201, request("POST", ORDERS, customer, checkout("100.00", "APPROVED")));
        assertEquals("Burger", baseOnly.at("/lines/0/productName").asText());
        assertEquals(mapper.nullNode(), baseOnly.at("/lines/0/productNameEn"));

        emf.runInTransaction(em -> em.find(Product.class, productId).setNameEn("English burger"));
        JsonNode bilingual = json(201, request("POST", ORDERS, customer, checkout("100.00", "APPROVED")));
        assertEquals("Burger", bilingual.at("/lines/0/productName").asText());
        assertEquals("English burger", bilingual.at("/lines/0/productNameEn").asText());

        emf.runInTransaction(em -> {
            Product product = em.find(Product.class, productId);
            product.setName("Changed base name");
            product.setNameEn("Changed English name");
            product.setPrice(new BigDecimal("200.00"));
            product.setAvailable(false);
        });

        JsonNode history = json(200, request("GET", ORDERS, customer, null));
        assertEquals(2, history.size());
        for (JsonNode expected : List.of(baseOnly, bilingual)) {
            JsonNode detail = customerOrder(customer, expected.get("id").asText());
            assertEquals(expected.get("lines"), detail.get("lines"));
            assertEquals(0, new BigDecimal("100.00").compareTo(detail.get("total").decimalValue()));
            assertEquals(0, new BigDecimal("50.00").compareTo(detail.at("/lines/0/unitPrice").decimalValue()));
            assertEquals(0, new BigDecimal("100.00").compareTo(detail.at("/lines/0/lineTotal").decimalValue()));
            boolean found = false;
            for (JsonNode listed : history) {
                if (listed.get("id").equals(expected.get("id"))) {
                    found = true;
                    assertEquals(detail, listed);
                }
            }
            assertTrue(found, "History must include both saved orders");
        }
        assertOrderCount(2);
    }

    private JsonNode customerOrder(String token, String orderId) throws Exception {
        return json(200, request("GET", ORDERS + "/" + orderId, token, null));
    }

    @Test
    void guestOrderStoresSnapshotAndStaysOutsideMatchingAccount() throws Exception {
        var body = (com.fasterxml.jackson.databind.node.ObjectNode) mapper.readTree(checkout("100.00", "APPROVED"));
        String email = "customer@example.test";
        body.put("email", email);
        for (String field : List.of("name", "phone", "address", "email")) {
            var incomplete = body.deepCopy();
            incomplete.remove(field);
            json(400, request("POST", ORDERS, null, incomplete.toString()));
        }
        for (String field : List.of("phone", "email")) {
            var invalid = body.deepCopy().put(field, "invalid");
            json(400, request("POST", ORDERS, null, invalid.toString()));
        }
        var confirmation = json(201, request("POST", ORDERS, null, body.toString()));
        UUID id = UUID.fromString(confirmation.get("id").asText());
        try (var em = emf.createEntityManager()) {
            var order = em.find(Order.class, id);
            org.junit.jupiter.api.Assertions.assertNull(order.getCustomer());
            assertEquals(email, order.getCustomerEmail());
            assertEquals(body.get("name").asText(), order.getCustomerName());
            assertEquals(body.get("phone").asText(), order.getCustomerPhone());
            assertEquals(AddressRegistryStub.LABEL, order.getDeliveryAddress());
        }
        String token = login(email);
        assertEquals(0, json(200, request("GET", ORDERS, token, null)).size());
        json(404, request("GET", ORDERS + "/" + id, token, null));
        json(403, request("GET", ORDERS + "/" + id + "/feedback", token, null));
        json(200, request("POST", "/api/owner/orders/" + id + "/accept",
                login("restaurant_owner@example.test"), null));
    }

    @Test
    void onlyAuthenticatedAdminsCanListAdminOrders() throws Exception {
        json(401, request("GET", ADMIN_ORDERS, null, null));
        json(401, request("GET", ADMIN_ORDERS, "invalid-token", null));
        for (String role : List.of("customer", "courier", "restaurant_owner")) {
            json(403, request("GET", ADMIN_ORDERS, login(role + "@example.test"), null));
        }
        adminOrders(login("admin@example.test"), "");
    }

    @Test
    void adminPaginationSupportsBothDirectionsAndStopsAtTheFirstAndLastPages() throws Exception {
        String admin = login("admin@example.test");
        json(400, request("GET", ADMIN_ORDERS + "?after=invalid", admin, null));
        json(400, request("GET", ADMIN_ORDERS + "?after=a&before=b", admin, null));

        JsonNode empty = adminOrders(admin, "");
        assertEquals(0, empty.get("orders").size());
        assertTrue(empty.get("previousCursor").isNull());
        assertTrue(empty.get("nextCursor").isNull());

        // Every order shares a timestamp, so page boundaries must use the ID as a tiebreaker.
        emf.runInTransaction(em -> {
            Restaurant restaurant = em.find(Restaurant.class, fixtures.restaurant());
            User customer = em.find(User.class, fixtures.accounts().get(Role.CUSTOMER));
            for (int i = 0; i < 31; i++) {
                persistOrder(em, restaurant, customer, Status.PENDING);
            }
        });

        JsonNode first = adminOrders(admin, "");
        assertEquals(15, first.get("orders").size());
        assertTrue(first.get("previousCursor").isNull());
        assertTrue(first.get("nextCursor").isTextual());

        JsonNode second = adminOrders(admin, "?after=" + first.get("nextCursor").asText());
        assertEquals(15, second.get("orders").size());
        assertTrue(second.get("previousCursor").isTextual());
        assertTrue(second.get("nextCursor").isTextual());

        JsonNode last = adminOrders(admin, "?after=" + second.get("nextCursor").asText());
        assertEquals(1, last.get("orders").size());
        assertTrue(last.get("previousCursor").isTextual());
        assertTrue(last.get("nextCursor").isNull());

        assertEquals(second, adminOrders(admin, "?before=" + last.get("previousCursor").asText()));
        assertEquals(first, adminOrders(admin, "?before=" + second.get("previousCursor").asText()));
    }

    @Test
    void adminListIncludesEveryOrderAcrossPages() throws Exception {
        Map<String, String> expected = emf.callInTransaction(em -> {
            Restaurant firstRestaurant = em.find(Restaurant.class, fixtures.restaurant());
            Restaurant secondRestaurant = em.find(Restaurant.class, fixtures.otherRestaurant());
            User firstCustomer = em.find(User.class, fixtures.accounts().get(Role.CUSTOMER));
            User secondCustomer = em.find(User.class, fixtures.otherCustomer());
            Map<String, String> orders = new HashMap<>();
            for (int i = 0; i < 15; i++) {
                orders.put(persistOrder(em, firstRestaurant, firstCustomer, Status.PENDING), "PENDING");
            }
            orders.put(persistOrder(em, secondRestaurant, secondCustomer, Status.ACCEPTED), "ACCEPTED");
            orders.put(persistOrder(em, secondRestaurant, null, Status.DELIVERED), "DELIVERED");
            return orders;
        });

        String admin = login("admin@example.test");
        JsonNode first = adminOrders(admin, "");
        JsonNode last = adminOrders(admin, "?after=" + first.get("nextCursor").asText());
        Map<String, String> actual = new HashMap<>();
        for (JsonNode page : List.of(first, last)) {
            for (JsonNode order : page.get("orders")) {
                String id = order.get("id").asText();
                assertNull(actual.put(id, order.get("status").asText()), "Duplicate order " + id);
            }
        }
        assertEquals(expected, actual);
        assertTrue(last.get("nextCursor").isNull());
    }

    private JsonNode adminOrders(String token, String query) throws Exception {
        return json(200, request("GET", ADMIN_ORDERS + query, token, null));
    }

    private String persistOrder(EntityManager em, Restaurant restaurant, User customer, Status status) {
        Order order = new Order();
        order.setRestaurant(restaurant);
        order.setCustomer(customer);
        order.setCustomerName(customer == null ? "Guest customer" : customer.getName());
        order.setCustomerPhone("12345678");
        order.setDeliveryAddress(AddressRegistryStub.LABEL);
        order.setOrderTime(ADMIN_ORDER_TIME);
        order.setStatus(status);
        order.setTotalPrice(new BigDecimal("100.00"));
        order.setNetAmount(new BigDecimal("80.000"));
        order.setCommission(new BigDecimal("8.80"));
        em.persist(order);
        return order.getId().toString();
    }

    private String checkout(String total, String paymentResult) throws Exception {
        return mapper.writeValueAsString(Map.of("restaurantId", fixtures.restaurant(),
                "products", List.of(Map.of("productId", productId, "quantity", 2)),
                "name", "Customer at checkout", "phone", "12345678", "address", AddressRegistryStub.LABEL,
                "acceptedTotal", new BigDecimal(total), "simulatedPaymentResult", paymentResult));
    }

    private void assertOrderCount(long expected) {
        try (var em = emf.createEntityManager()) {
            assertEquals(expected, em.createQuery("select count(o) from Order o", Long.class).getSingleResult());
            assertEquals(expected, em.createQuery("select count(l) from OrderLine l", Long.class).getSingleResult());
        }
    }

    private String login(String email) throws Exception {
        String credentials = mapper.writeValueAsString(Map.of("email", email, "password", SecurityTestData.PASSWORD));
        return json(200, request("POST", "/api/auth/login", null, credentials)).get("token").asText();
    }

    private JsonNode json(int status, HttpResponse<String> response) throws Exception {
        assertEquals(status, response.statusCode(), response.body());
        return mapper.readTree(response.body());
    }

    private HttpResponse<String> request(String method, String path, String token, String body) throws Exception {
        HttpRequest.Builder builder = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + server.port() + path))
                .timeout(Duration.ofSeconds(5))
                .header("Origin", "http://localhost:3000");
        if (token != null) builder.header("Authorization", "Bearer " + token);
        HttpRequest.BodyPublisher publisher = HttpRequest.BodyPublishers.noBody();
        if (body != null) {
            builder.header("Content-Type", "application/json");
            publisher = HttpRequest.BodyPublishers.ofString(body);
        }
        return client.send(builder.method(method, publisher).build(), HttpResponse.BodyHandlers.ofString());
    }
}

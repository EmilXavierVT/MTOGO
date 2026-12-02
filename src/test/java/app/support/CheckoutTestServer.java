package app.support;

import app.App;
import app.config.H2TestDatabase;
import app.entities.restaurant.Menu;
import app.entities.restaurant.Product;
import app.entities.restaurant.Restaurant;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.concurrent.CountDownLatch;

/** Disposable backend for the frontend's cross-repository checkout integration test. */
public final class CheckoutTestServer {
    private CheckoutTestServer() {}

    public static void main(String[] args) throws Exception {
        if (args.length != 1) throw new IllegalArgumentException("Pass the output fixture JSON path");
        var registry = new AddressRegistryStub();
        var emf = H2TestDatabase.create();
        var fixtures = SecurityTestData.populate(emf);
        Product product = emf.callInTransaction(em -> {
            Menu menu = new Menu();
            menu.setName("Lunch");
            menu.setRestaurant(em.find(Restaurant.class, fixtures.restaurant()));
            em.persist(menu);
            Product dish = new Product();
            dish.setName("Burger");
            dish.setPrice(new BigDecimal("50.00"));
            dish.setMenu(menu);
            dish.setAvailable(true);
            em.persist(dish);
            return dish;
        });
        var server = App.createApp(emf, "cross-repo-checkout-test-secret-at-least-32-bytes", registry.client())
                .start("127.0.0.1", 0);
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            server.stop();
            registry.close();
            emf.close();
        }));
        Files.writeString(Path.of(args[0]), new ObjectMapper().writeValueAsString(Map.of(
                "apiBase", "http://127.0.0.1:" + server.port(),
                "restaurantId", fixtures.restaurant(), "productId", product.getId(),
                "addressId", AddressRegistryStub.ID, "addressLabel", AddressRegistryStub.LABEL)));
        new CountDownLatch(1).await();
    }
}

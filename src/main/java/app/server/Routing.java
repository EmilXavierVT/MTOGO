package app.server;

import app.controller.DeliveryController;
import app.controller.AddressController;
import app.controller.FeatureController;
import app.controller.FeedbackController;
import app.controller.OrderController;
import app.controller.OwnerMenuController;
import app.controller.RestaurantController;
import app.controller.SystemController;
import app.entities.enums.Role;
import app.security.SecurityController;
import io.javalin.Javalin;

public final class Routing {
    private Routing() {}

    public static void registerRoutes(Javalin app, SecurityController security, OwnerMenuController ownerMenus,
                                      RestaurantController restaurant, OrderController orders, DeliveryController deliveries,
                                      FeatureController features, FeedbackController feedback, AddressController addresses) {
        SystemController.addRoutes(app);
        app.post("/api/auth/login", security::login);
        app.post("/api/auth/register", security::register);
        app.get("/api/auth/me", security::me, Role.values());
        app.get("/api/features", features::show, Role.values());
        app.get("/api/owner/restaurants", ownerMenus::listRestaurants, Role.RESTAURANT_OWNER);
        app.put("/api/owner/restaurants/{restaurantId}", ownerMenus::updateRestaurant, Role.RESTAURANT_OWNER);
        app.put("/api/owner/menus/{menuId}", ownerMenus::updateMenu, Role.RESTAURANT_OWNER);
        app.get("/api/owner/menus", ownerMenus::listMenus, Role.RESTAURANT_OWNER);
        app.post("/api/owner/menus/{menuId}/products", ownerMenus::createProduct, Role.RESTAURANT_OWNER);
        app.put("/api/owner/menus/{menuId}/products/{productId}", ownerMenus::updateProduct, Role.RESTAURANT_OWNER);
        app.get("/api/restaurants", restaurant :: displayRestaurants, Role.CUSTOMER);
        app.get("/api/restaurants/{restaurantId}/menus", restaurant :: displayRestaurantMenus, Role.CUSTOMER);
        app.post("/api/customer/orders", orders :: handleCheckout, Role.CUSTOMER);
        app.get("/api/customer/addresses", addresses::search, Role.CUSTOMER);
        app.get("/api/customer/orders", orders::listCustomerOrders, Role.CUSTOMER);
        app.get("/api/customer/orders/{orderId}", orders::showConfirmation, Role.CUSTOMER);
        app.get("/api/customer/orders/{orderId}/feedback", feedback::show, Role.CUSTOMER);
        app.post("/api/customer/orders/{orderId}/feedback", feedback::submit, Role.CUSTOMER);
        app.get("/api/owner/orders", orders::listRestaurantOrders, Role.RESTAURANT_OWNER);
        app.post("/api/owner/orders/{orderId}/accept", orders::acceptRestaurantOrder, Role.RESTAURANT_OWNER);
        app.post("/api/owner/orders/{orderId}/reject", orders::rejectRestaurantOrder, Role.RESTAURANT_OWNER);
        app.post("/api/owner/orders/{orderId}/ready", orders::readyRestaurantOrder, Role.RESTAURANT_OWNER);
        app.get("/api/courier/orders/available", deliveries::listAvailableOrders, Role.COURIER);
        app.get("/api/courier/delivery/active", deliveries::showActiveDelivery, Role.COURIER);
        app.post("/api/courier/orders/{orderId}/delivery/accept", deliveries::handleDeliveryAccept, Role.COURIER);
        app.post("/api/courier/orders/{orderId}/delivery/pickup", deliveries::handlePickupDelivery, Role.COURIER);
        app.post("/api/courier/orders/{orderId}/delivery/delivered", deliveries::handleDelivered, Role.COURIER);
        app.get("/api/admin/orders", orders::listAllOrdersForAdmin, Role.ADMIN);
    }
}

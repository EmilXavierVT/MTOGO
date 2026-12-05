package app.controller;
import app.entities.orderFlow.Order;
import app.entities.enums.Status;
import app.entities.orderFlow.OrderLine;
import app.exceptions.ApiException;
import app.security.SecurityController;
import io.javalin.http.Context;
import app.service.OrderService;
import app.service.OrderService.AdminOrderCursor;
import app.service.PaymentSimulator.PaymentResult;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.time.format.DateTimeParseException;
import java.util.List;
import java.util.UUID;

public class OrderController {
    private final OrderService orderService;

    public record OrderItemRequest(UUID productId, int quantity) {}

    public record CheckoutRequest(
            UUID restaurantId,
            List<OrderItemRequest> products,
            String name,
            String phone,
            String address,
            String addressId,
            String email,
            BigDecimal acceptedTotal,
            PaymentResult simulatedPaymentResult
    ) {
        public CheckoutRequest(UUID restaurantId, List<OrderItemRequest> products, String name, String phone,
                               String address, BigDecimal acceptedTotal, PaymentResult simulatedPaymentResult) {
            this(restaurantId, products, name, phone, address, null, null, acceptedTotal, simulatedPaymentResult);
        }
    }
    public record RestaurantResponse(UUID id, String name, String address, String nameEn) {}
    public record LineResponse(UUID productId, String productName, String productNameEn, int quantity,
                               BigDecimal unitPrice, BigDecimal lineTotal) {
        private static LineResponse from(OrderLine line) {
            return new LineResponse(line.getProductId(), line.getProductName(), line.getProductNameEn(), line.getQuantity(),
                    line.getUnitPrice(), line.getLineTotal());
        }
    }
    public record OrderResponse(UUID id, Status status, BigDecimal total, String orderTime,
                                RestaurantResponse restaurant, String customerName,
                                String customerPhone, String deliveryAddress, List<LineResponse> lines,
                                BigDecimal refundedAmount, String refundedAt) {
        private static OrderResponse from(Order order) {
            var restaurant = order.getRestaurant();
            return new OrderResponse(order.getId(), order.getStatus(), order.getTotalPrice(),
                    order.getOrderTime().toString(),
                    new RestaurantResponse(restaurant.getId(), restaurant.getName(), restaurant.getAddress(), restaurant.getNameEn()),
                    order.getCustomerName(), order.getCustomerPhone(), order.getDeliveryAddress(),
                    order.getLines().stream().map(LineResponse::from).toList(),
                    order.getRefundedAmount(),
                    order.getRefundedAt() == null ? null : order.getRefundedAt().toString());
        }
    }
    public record RestaurantTransitionResponse(UUID id, Status status, BigDecimal refundedAmount,
                                               String refundedAt) {
        private static RestaurantTransitionResponse from(Order order) {
            return new RestaurantTransitionResponse(order.getId(), order.getStatus(), order.getRefundedAmount(),
                    order.getRefundedAt() == null ? null : order.getRefundedAt().toString());
        }
    }

    public record AdminOrderResponse(UUID id, Status status, BigDecimal total, String orderTime,
                                    RestaurantResponse restaurant, String customerName) {
        private static AdminOrderResponse from(Order order) {
            var restaurant = order.getRestaurant();
            return new AdminOrderResponse(order.getId(), order.getStatus(), order.getTotalPrice(),
                    order.getOrderTime().toString(),
                    new RestaurantResponse(restaurant.getId(), restaurant.getName(), restaurant.getAddress(),
                            restaurant.getNameEn()), order.getCustomerName());
        }
    }

    public record AdminOrdersResponse(List<AdminOrderResponse> orders, String nextCursor, String previousCursor) {}

    public OrderController(OrderService orderService){
        this.orderService = orderService;
    }

    public void handleCheckout(Context ctx){
        SecurityController.CurrentUser customer = ctx.attribute("user");
        CheckoutRequest request = ctx.bodyAsClass(CheckoutRequest.class);
        Order order = orderService.checkout(customer, request);
        ctx.header("Cache-Control", "no-store");
        ctx.status(201).json(OrderResponse.from(order));
    }

    public void showConfirmation(Context ctx) {
        SecurityController.CurrentUser customer = ctx.attribute("user");
        String value = ctx.pathParam("orderId");
        UUID orderId;
        try {
            orderId = UUID.fromString(value);
            if (!orderId.toString().equalsIgnoreCase(value)) throw new IllegalArgumentException();
        } catch (IllegalArgumentException e) {
            throw new ApiException(400, "orderId must be a UUID");
        }
        ctx.header("Cache-Control", "no-store");
        ctx.json(OrderResponse.from(orderService.findCustomerOrder(customer, orderId)));
    }

    public void listCustomerOrders(Context ctx) {
        SecurityController.CurrentUser customer = ctx.attribute("user");
        ctx.header("Cache-Control", "no-store");
        ctx.json(orderService.findCustomerOrders(customer).stream().map(OrderResponse::from).toList());
    }

    public void listRestaurantOrders(Context ctx) {
        SecurityController.CurrentUser owner = ctx.attribute("user");
        ctx.header("Cache-Control", "no-store");
        ctx.json(orderService.findRestaurantOrders(owner).stream().map(OrderResponse::from).toList());
    }

    public void listAllOrdersForAdmin(Context ctx) {
        SecurityController.CurrentUser admin = ctx.attribute("user");
        String after = ctx.queryParam("after");
        String before = ctx.queryParam("before");
        if (after != null && before != null) {
            throw new ApiException(400, "Use either after or before");
        }
        boolean newer = before != null;
        var page = orderService.findAdminOrders(admin, parseAdminCursor(newer ? before : after), newer);
        var orders = page.orders();
        String nextCursor = page.hasOlder() && !orders.isEmpty() ? adminCursor(orders.get(orders.size() - 1)) : null;
        String previousCursor = page.hasNewer() && !orders.isEmpty() ? adminCursor(orders.get(0)) : null;
        ctx.header("Cache-Control", "no-store");
        ctx.json(new AdminOrdersResponse(orders.stream().map(AdminOrderResponse::from).toList(),
                nextCursor, previousCursor));
    }

    private static String adminCursor(Order order) {
        return order.getOrderTime() + "," + order.getId();
    }

    private static AdminOrderCursor parseAdminCursor(String cursor) {
        if (cursor == null) {
            return null;
        }
        String[] parts = cursor.split(",", -1);
        try {
            if (parts.length != 2 || parts[1].length() != 36) {
                throw new IllegalArgumentException();
            }
            return new AdminOrderCursor(LocalDateTime.parse(parts[0]), UUID.fromString(parts[1]));
        } catch (IllegalArgumentException | DateTimeParseException e) {
            throw new ApiException(400, "Invalid order cursor");
        }
    }

    public void acceptRestaurantOrder(Context ctx) {
        transition(ctx, Status.ACCEPTED);
    }

    public void rejectRestaurantOrder(Context ctx) {
        transition(ctx, Status.REJECTED);
    }

    public void readyRestaurantOrder(Context ctx) {
        transition(ctx, Status.READY_FOR_DELIVERY);
    }

    private void transition(Context ctx, Status target) {
        UUID orderId;
        try {
            String value = ctx.pathParam("orderId");
            orderId = UUID.fromString(value);
            if (!orderId.toString().equalsIgnoreCase(value)) throw new IllegalArgumentException();
        } catch (IllegalArgumentException e) {
            throw new ApiException(400, "orderId must be a UUID");
        }
        SecurityController.CurrentUser owner = ctx.attribute("user");
        ctx.header("Cache-Control", "no-store");
        ctx.json(RestaurantTransitionResponse.from(orderService.transitionRestaurantOrder(owner, orderId, target)));
    }
}

package app.service;

import app.controller.OrderController;
import app.exceptions.ApiException;

import java.math.BigDecimal;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

final class CheckoutValidator {
    private CheckoutValidator() {}

    static void validate(OrderController.CheckoutRequest request, boolean guest) {
        if (request == null || request.restaurantId() == null) {
            throw new ApiException(400, "Restaurant ID is required");
        }
        if (request.products() == null || request.products().isEmpty()) {
            throw new ApiException(400, "Cart must contain at least one product");
        }
        if (request.simulatedPaymentResult() == null) {
            throw new ApiException(400, "simulatedPaymentResult must be APPROVED or DECLINED");
        }
        validateItems(request.products());
        validateContactDetails(request, guest);
        validateAcceptedTotal(request.acceptedTotal());
    }

    private static void validateItems(List<OrderController.OrderItemRequest> items) {
        Set<UUID> productIds = new HashSet<>();
        for (OrderController.OrderItemRequest item : items) {
            if (item == null || item.productId() == null) {
                throw new ApiException(400, "Each item must have a product ID");
            }
            if (item.quantity() <= 0) {
                throw new ApiException(400, "Quantity must be positive");
            }
            if (!productIds.add(item.productId())) {
                throw new ApiException(400, "Duplicate product IDs are not allowed");
            }
        }
    }

    private static void validateEmail(String email) {
        if (email == null || email.length() > 255 || !email.matches("[^\\s@]+@[^\\s@]+\\.[^\\s@]+")) {
            throw new ApiException(400, "Valid email required");
        }
    }

    private static void validateGuestContact(OrderController.CheckoutRequest request) {
        if (request.name().length() > 255 || request.phone().length() > 255
                || !request.phone().replaceAll("[ ()-]", "").matches("\\+?[0-9]{7,15}")) {
            throw new ApiException(400, "Invalid name or phone");
        }
    }

    private static void validateContactDetails(OrderController.CheckoutRequest request, boolean guest) {
        if (request.name() == null || request.name().isBlank()
                || request.phone() == null || request.phone().isBlank()) {
            throw new ApiException(400, "Name and phone are required");
        }
        if (guest || request.email() != null) validateEmail(request.email());
        if (guest) validateGuestContact(request);
    }

    private static void validateAcceptedTotal(BigDecimal acceptedTotal) {
        if (acceptedTotal == null || acceptedTotal.signum() < 0
                || acceptedTotal.stripTrailingZeros().scale() > 2) {
            throw new ApiException(400, "Accepted total must be a non-negative amount in whole øre");
        }
    }
}

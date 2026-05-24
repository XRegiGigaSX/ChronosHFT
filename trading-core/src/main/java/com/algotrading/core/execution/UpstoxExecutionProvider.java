package com.algotrading.core.execution;

import com.algotrading.core.event.OrderEvent;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.extern.slf4j.Slf4j;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.HashMap;
import java.util.Map;

@Slf4j
public class UpstoxExecutionProvider implements ExecutionProvider {
    private static final String BASE_URL = "https://api.upstox.com/v2";
    private final HttpClient httpClient;
    private final String accessToken;
    private final ObjectMapper objectMapper;
    private final RiskManager riskManager;

    // Upstox API Constants
    private static final String ENDPOINT_PLACE_ORDER = "/order/place";
    private static final String ENDPOINT_CANCEL_ORDER = "/order/cancel";

    public UpstoxExecutionProvider() {
        // Load credentials from Env
        this.accessToken = System.getenv("UPSTOX_ACCESS_TOKEN");
        if (this.accessToken == null) {
            log.warn("UPSTOX_ACCESS_TOKEN not found in env. Upstox Provider will fail on calls.");
        }

        this.httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_2)
                .connectTimeout(Duration.ofSeconds(10))
                .build();
        this.objectMapper = new ObjectMapper();
        this.riskManager = RiskManager.getInstance();
    }

    // For testing/manual injection
    public UpstoxExecutionProvider(String accessToken) {
        this.accessToken = accessToken;
        this.httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_2)
                .connectTimeout(Duration.ofSeconds(10))
                .build();
        this.objectMapper = new ObjectMapper();
        this.riskManager = RiskManager.getInstance();
    }

    @Override
    public void placeOrder(OrderEvent order) {
        try {
            // 1. Pre-Trade Risk Check
            if (!riskManager.checkExecutionRisk(order)) {
                log.error("UPSTOX: Risk Check Failed for Order {}", order.getOrderId());
                order.setStatus("RISK_REJECTED");
                return;
            }

            // Map Internal OrderEvent to Upstox Payload
            Map<String, Object> payload = new HashMap<>();
            payload.put("quantity", order.getQuantity());
            payload.put("product", "D"); // Delivery (D) or Intraday (I) - Defaulting to D for now
            payload.put("validity", "DAY");
            payload.put("price", order.getPrice() != null ? order.getPrice() : 0.0);
            payload.put("tag", order.getOrderId()); // Use our ID as Tag
            payload.put("instrument_token", order.getInstrument()); // Assumes lookup already done
            payload.put("order_type", mapOrderType(order.getOrderType()));
            payload.put("transaction_type", order.getSide());
            payload.put("disclosed_quantity", 0);
            payload.put("trigger_price", order.getTriggerPrice() != null ? order.getTriggerPrice() : 0.0);
            payload.put("is_amo", false);

            String jsonBody = objectMapper.writeValueAsString(payload);

            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(BASE_URL + ENDPOINT_PLACE_ORDER))
                    .header("Content-Type", "application/json")
                    .header("Accept", "application/json")
                    .header("Authorization", "Bearer " + accessToken)
                    .POST(HttpRequest.BodyPublishers.ofString(jsonBody))
                    .build();

            log.info("UPSTOX: Sending Order {}", order.getOrderId());

            // Async implementation desirable for HFT, but blocking for simplicity first
            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());

            if (response.statusCode() == 200) {
                log.info("UPSTOX: Order Placed Successfully. Response: {}", response.body());
                order.setStatus("SENT");
                // Note: We don't get immediate Fill here. We rely on WebSocket or Postback.
            } else {
                log.error("UPSTOX: Order Failed. Code: {}, Body: {}", response.statusCode(), response.body());
                order.setStatus("REJECTED");
            }

        } catch (Exception e) {
            log.error("UPSTOX: Exception placing order", e);
            order.setStatus("REJECTED");
        }
    }

    @Override
    public void cancelOrder(String orderId) {
        try {
            // NOTE: Upstox API requires Upstox Order ID, but we only have our internal ID
            // here usually.
            // Assumption: The internal order ID map in OrderManager maintains the mapping:
            // InternalID -> UpstoxID
            // Here we assume orderId passed is the UPSTOX Order ID.

            String url = BASE_URL + ENDPOINT_CANCEL_ORDER + "?order_id=" + orderId;

            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(url))
                    .header("Accept", "application/json")
                    .header("Authorization", "Bearer " + accessToken)
                    .DELETE()
                    .build();

            log.info("UPSTOX: Canceling Order {}", orderId);
            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());

            log.info("UPSTOX Cancel Response: {}", response.statusCode());

        } catch (Exception e) {
            log.error("UPSTOX: Exception canceling order", e);
        }
    }

    @Override
    public void modifyOrder(String orderId, Double newPrice, Integer newQty) {
        // Implementation similar to placeOrder but using /order/modify
    }

    private String mapOrderType(String internalType) {
        if (internalType == null)
            return "MARKET";
        switch (internalType) {
            case "LIMIT":
                return "LIMIT";
            case "STOP_LOSS":
                return "SL";
            case "STOP_LOSS_MARKET":
                return "SL-M";
            default:
                return "MARKET";
        }
    }
}

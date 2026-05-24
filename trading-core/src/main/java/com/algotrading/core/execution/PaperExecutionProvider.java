package com.algotrading.core.execution;

import com.algotrading.core.event.OrderEvent;
import com.algotrading.core.event.TradeEvent;
import com.algotrading.core.messaging.EventPublisher;
import lombok.extern.slf4j.Slf4j;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

@Slf4j
public class PaperExecutionProvider implements ExecutionProvider {
    private final EventPublisher publisher;
    private final ScheduledExecutorService simulatorExecutor;
    private final Map<String, OrderEvent> activeOrders = new ConcurrentHashMap<>();

    public PaperExecutionProvider(EventPublisher publisher) {
        this.publisher = publisher;
        this.simulatorExecutor = Executors.newSingleThreadScheduledExecutor();
    }

    @Override
    public void placeOrder(OrderEvent order) {
        log.info("PAPER: Received Order {}", order.getOrderId());
        System.out.println("PAPER: Placing Order " + order.getOrderId());
        order.setStatus("SENT");
        publishOrderUpdate(order);

        activeOrders.put(order.getOrderId(), order);

        // Simulate network latency then fill
        simulatorExecutor.schedule(() -> simulateFill(order), 500, TimeUnit.MILLISECONDS);
    }

    @Override
    public void cancelOrder(String orderId) {
        OrderEvent order = activeOrders.get(orderId);
        if (order != null) {
            order.setStatus("CANCELED");
            activeOrders.remove(orderId);
            publishOrderUpdate(order);
            log.info("PAPER: Canceled Order {}", orderId);
        }
    }

    @Override
    public void modifyOrder(String orderId, Double newPrice, Integer newQty) {
        OrderEvent order = activeOrders.get(orderId);
        if (order != null) {
            if (newPrice != null)
                order.setPrice(newPrice);
            if (newQty != null)
                order.setQuantity(newQty);
            log.info("PAPER: Modified Order {}", orderId);
            publishOrderUpdate(order);
        }
    }

    private void simulateFill(OrderEvent order) {
        // Simple Simulation: Always fill Market orders immediately.
        // For LIMIT, we just assume it fills for this basic paper version.
        // In full version, we would check vs live Market Data.

        double fillPrice = (order.getPrice() != null) ? order.getPrice() : 100.0; // Mock current price if market

        // 1. Send TRADE event (Fill)
        TradeEvent trade = TradeEvent.builder()
                .eventType("TRADE")
                .timestamp(System.currentTimeMillis())
                .tradeId(UUID.randomUUID().toString())
                .orderId(order.getOrderId())
                .instrument(order.getInstrument())
                .execQty(order.getQuantity())
                .execPrice(fillPrice)
                .build();

        publisher.publish("trade_events", trade.getTradeId(), trade);
        log.info("PAPER: Filled Order {}", order.getOrderId());
        System.out.println("PAPER: Filled Order " + order.getOrderId() + " at " + fillPrice);

        // 2. Update Order Status to FILLED
        order.setStatus("FILLED");
        activeOrders.remove(order.getOrderId());
        publishOrderUpdate(order);
    }

    private void publishOrderUpdate(OrderEvent order) {
        order.setTimestamp(System.currentTimeMillis());
        publisher.publish("order_events", order.getOrderId(), order);
    }
}

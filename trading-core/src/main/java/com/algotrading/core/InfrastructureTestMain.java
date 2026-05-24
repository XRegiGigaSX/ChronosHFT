package com.algotrading.core;

import com.algotrading.core.event.OrderEvent;
import com.algotrading.core.messaging.EventPublisher;
import com.algotrading.core.service.StateStoreService;
import lombok.extern.slf4j.Slf4j;

import java.util.UUID;

@Slf4j
public class InfrastructureTestMain {
    public static void main(String[] args) throws InterruptedException {
        String kafkaUrl = "localhost:9092";
        String dbUrl = "jdbc:postgresql://127.0.0.1:5432/trading_db";
        String dbUser = "trader";
        String dbPass = "password";

        // 1. Start State Store
        // StateStoreService stateStore = new StateStoreService(kafkaUrl, dbUrl, dbUser,
        // dbPass);
        // stateStore.start();

        // 2. Start Publisher
        EventPublisher publisher = new EventPublisher(kafkaUrl);

        // 3. Publish Dummy Order
        String orderId = UUID.randomUUID().toString();
        OrderEvent order = OrderEvent.builder()
                .eventType("ORDER")
                .timestamp(System.currentTimeMillis())
                .orderId(orderId)
                .instrument("NIFTY24JANFUT")
                .side("BUY")
                .quantity(50)
                .orderType("LIMIT")
                .price(21500.0)
                .status("NEW")
                .build();

        log.info("Publishing Order: {}", orderId);
        publisher.publish("order_events", orderId, order);

        // 4. Update Order Status
        Thread.sleep(1000);
        order.setStatus("FILLED");
        order.setTimestamp(System.currentTimeMillis());
        log.info("Updating Order to FILLED: {}", orderId);
        publisher.publish("order_events", orderId, order);

        // 5. Cleanup
        Thread.sleep(3000); // Give time for consumer to process
        publisher.close();
        // stateStore.stop();
        log.info("Test Finished");
        System.exit(0);
    }
}

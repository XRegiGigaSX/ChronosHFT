package com.algotrading.core.service;

import com.algotrading.core.event.BaseEvent;
import com.algotrading.core.event.OrderEvent;
import com.algotrading.core.event.TradeEvent;
import com.algotrading.core.messaging.EventConsumer;
import com.algotrading.core.persistence.PostgresClient;
import lombok.extern.slf4j.Slf4j;

import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

@Slf4j
public class StateStoreService {
    private final PostgresClient postgresClient;
    private final EventConsumer orderConsumer;
    private final EventConsumer tradeConsumer;
    private final ExecutorService executor;

    public StateStoreService(String kafkaBootstrap, String jdbcUrl, String dbUser, String dbPass) {
        this.postgresClient = new PostgresClient(jdbcUrl, dbUser, dbPass);
        this.executor = Executors.newFixedThreadPool(2);

        this.orderConsumer = new EventConsumer(kafkaBootstrap, "state-store-orders", "order_events", this::handleEvent);
        this.tradeConsumer = new EventConsumer(kafkaBootstrap, "state-store-trades", "trade_events", this::handleEvent);
    }

    public void start() {
        executor.submit(orderConsumer);
        executor.submit(tradeConsumer);
        log.info("StateStoreService started listening to events.");
    }

    private void handleEvent(BaseEvent event) {
        try {
            if (event instanceof OrderEvent) {
                postgresClient.upsertOrder((OrderEvent) event);
                log.info("Persisted Order: {}", ((OrderEvent) event).getOrderId());
            } else if (event instanceof TradeEvent) {
                postgresClient.upsertTrade((TradeEvent) event);
                log.info("Persisted Trade. OrderId: {}", ((TradeEvent) event).getOrderId());
                // TODO: Update positions here or in a separate PositionService
            }
        } catch (Exception e) {
            log.error("Failed to persist event", e);
        }
    }

    public void stop() {
        orderConsumer.stop();
        tradeConsumer.stop();
        executor.shutdown();
    }
}

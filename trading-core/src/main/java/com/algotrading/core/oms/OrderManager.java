package com.algotrading.core.oms;

import com.algotrading.core.event.BaseEvent;
import com.algotrading.core.event.OrderEvent;
import com.algotrading.core.event.SignalEvent;
import com.algotrading.core.event.TradeEvent;
import com.algotrading.core.execution.ExecutionProvider;
import com.algotrading.core.messaging.EventConsumer;
import lombok.extern.slf4j.Slf4j;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

@Slf4j
public class OrderManager {
    private final ExecutionProvider executionProvider;
    private final EventConsumer signalConsumer;
    private final EventConsumer tradeConsumer;

    // In-memory state of active orders (In prod, back verify with DB)
    private final Map<String, OrderEvent> orderRealm = new ConcurrentHashMap<>();

    private final ExecutorService executor = Executors.newFixedThreadPool(2);

    public OrderManager(ExecutionProvider executionProvider, String kafkaBootstrap) {
        this.executionProvider = executionProvider;

        // Listen to SIGNALS to create orders
        this.signalConsumer = new EventConsumer(kafkaBootstrap, "oms-group", "oms-signals", this::handleSignal);

        // Listen to TRADES to manage lifecycle (SL/Target activation)
        this.tradeConsumer = new EventConsumer(kafkaBootstrap, "oms-trades", "trade_events", this::handleTrade);
    }

    public void start() {
        executor.submit(signalConsumer);
        executor.submit(tradeConsumer);
        log.info("OMS Started. Listening for Signals...");
    }

    public void stop() {
        signalConsumer.stop();
        tradeConsumer.stop();
        executor.shutdown();
    }

    private void handleSignal(BaseEvent event) {
        if (!(event instanceof SignalEvent))
            return;
        SignalEvent signal = (SignalEvent) event;
        log.info("OMS received Signal: {} {}", signal.getAction(), signal.getInstrument());
        System.out.println("OMS: Received Signal " + signal.getAction() + " for " + signal.getInstrument());

        // 1. Validation (Risk checks would go here)

        // 2. Create Parent Order
        OrderEvent order = OrderEvent.builder()
                .eventType("ORDER")
                .timestamp(System.currentTimeMillis())
                .orderId(UUID.randomUUID().toString())
                .instrument(signal.getInstrument())
                .side(signal.getAction()) // BUY/SELL
                .quantity(50) // TODO: Position Sizer logic
                .orderType("MARKET")
                .status("NEW")
                // Attached logic (Simple fixed points for demo)
                .targetPrice(null) // Strategy should provide this
                .stopLossPrice(null)
                .build();

        orderRealm.put(order.getOrderId(), order);

        // 3. Send to Execution
        executionProvider.placeOrder(order);
    }

    private void handleTrade(BaseEvent event) {
        if (!(event instanceof TradeEvent))
            return;
        TradeEvent trade = (TradeEvent) event;
        log.info("OMS detected Trade Fill: {}", trade.getOrderId());

        OrderEvent parentOrder = orderRealm.get(trade.getOrderId());
        if (parentOrder == null)
            return;

        // Logic: If Entry is filled, do we need to place SL/Target?
        // This is where "Bracket Order" logic lives if the broker doesn't support it
        // natively.
        // For Upstox GTT, we would have sent the GTT packet in 'placeOrder'.
        // For purely internal management:
        if (parentOrder.getStopLossPrice() != null) {
            log.info("Placing Internal Stop Loss for Order {}", parentOrder.getOrderId());
            // Create SL Order
        }
    }
}

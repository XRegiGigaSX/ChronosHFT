package com.algotrading.core.execution;

import com.algotrading.core.event.OrderEvent;
import lombok.extern.slf4j.Slf4j;

import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.atomic.AtomicReference;

@Slf4j
public class RiskManager {
    private static final RiskManager INSTANCE = new RiskManager();

    // Risk Limits (Hardcoded for now, should be config)
    private static final double MAX_ORDER_VALUE = 50000.0; // INR
    private static final double MAX_DAILY_LOSS = 2000.0; // INR

    private final AtomicReference<Double> currentDailyPnL = new AtomicReference<>(0.0);
    private final Set<String> restrictedInstruments = new HashSet<>();

    private RiskManager() {
        // Initialize restricted list if needed
        // restrictedInstruments.add("DANGEROUS_SCRIPT");
    }

    public static RiskManager getInstance() {
        return INSTANCE;
    }

    public boolean checkExecutionRisk(OrderEvent order) {
        log.info("RISK: Checking Order {}", order.getOrderId());

        // 1. Check Instrument Restriction
        if (restrictedInstruments.contains(order.getInstrument())) {
            log.error("RISK REJECT: Instrument {} is restricted", order.getInstrument());
            return false;
        }

        // 2. Check Order Value Limit
        // Rough estimation: Price * Quantity. If Price is missing (Market Order), use
        // Trigger or Last Known (simplified here)
        double price = order.getPrice() != null ? order.getPrice()
                : (order.getTriggerPrice() != null ? order.getTriggerPrice() : 0.0);
        double orderValue = price * order.getQuantity();

        if (orderValue > MAX_ORDER_VALUE) {
            log.error("RISK REJECT: Order Value {} exceeds limit {}", orderValue, MAX_ORDER_VALUE);
            return false;
        }

        // 3. Check Daily Loss Limit
        if (currentDailyPnL.get() <= -MAX_DAILY_LOSS) {
            log.error("RISK REJECT: Max Daily Loss Reached: {}", currentDailyPnL.get());
            // Only allow closing trades? Too complex for now, reject all new open
            if ("NEW".equals(order.getStatus())) {
                return false;
            }
        }

        return true;
    }

    public void updatePnL(double realizedPnL) {
        double newVal = currentDailyPnL.accumulateAndGet(realizedPnL, Double::sum);
        log.info("RISK: Daily PnL Updated: {}", newVal);
    }
}

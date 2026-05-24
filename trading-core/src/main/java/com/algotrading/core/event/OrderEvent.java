package com.algotrading.core.event;

import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.NoArgsConstructor;
import lombok.experimental.SuperBuilder;

@Data
@EqualsAndHashCode(callSuper = true)
@SuperBuilder
@NoArgsConstructor
public class OrderEvent extends BaseEvent {
    private String orderId;
    private String parentOrderId; // For SL/Target legs
    private String instrument;
    private String side; // BUY, SELL
    private int quantity;

    // Price Fields
    private Double price; // Limit Price
    private Double triggerPrice; // SL Trigger Price

    // Advanced Order Attributes [NEW]
    private String orderType; // LIMIT, MARKET, STOP_LOSS, STOP_LOSS_MARKET
    private Double targetPrice; // Attached Target (Logic managed by OMS)
    private Double stopLossPrice; // Attached SL (Logic managed by OMS)
    private Double trailingStopGap; // Gap for automated trailing (managed by OMS)

    private String status; // NEW, SENT, FILLED, CANCELED
}

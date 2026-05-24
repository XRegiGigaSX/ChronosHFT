package com.algotrading.core.event;

import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.NoArgsConstructor;
import lombok.experimental.SuperBuilder;

@Data
@EqualsAndHashCode(callSuper = true)
@SuperBuilder
@NoArgsConstructor
public class TradeEvent extends BaseEvent {
    private String tradeId;
    private String orderId;
    private String instrument;
    private int execQty;
    private double execPrice;
}

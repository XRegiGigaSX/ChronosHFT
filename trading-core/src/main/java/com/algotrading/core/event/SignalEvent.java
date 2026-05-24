package com.algotrading.core.event;

import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.NoArgsConstructor;
import lombok.experimental.SuperBuilder;

@Data
@EqualsAndHashCode(callSuper = true)
@SuperBuilder
@NoArgsConstructor
public class SignalEvent extends BaseEvent {
    private String strategyId;
    private String instrument;
    private String action; // BUY, SELL, HOLD
    private double confidence;
}

package com.algotrading.core.event;

import lombok.Data;
import lombok.EqualsAndHashCode;
import lombok.NoArgsConstructor;
import lombok.experimental.SuperBuilder;

@Data
@EqualsAndHashCode(callSuper = true)
@SuperBuilder
@NoArgsConstructor
public class MarketEvent extends BaseEvent {
    private String instrument; // e.g., NIFTY24JANFUT
    private double open;
    private double high;
    private double low;
    private double close;
    private long volume;
}

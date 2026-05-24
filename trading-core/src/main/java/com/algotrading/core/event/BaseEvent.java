package com.algotrading.core.event;

import com.fasterxml.jackson.annotation.JsonSubTypes;
import com.fasterxml.jackson.annotation.JsonTypeInfo;
import lombok.Data;
import lombok.NoArgsConstructor;
import lombok.experimental.SuperBuilder;

@Data
@SuperBuilder
@NoArgsConstructor
@JsonTypeInfo(
    use = JsonTypeInfo.Id.NAME,
    include = JsonTypeInfo.As.PROPERTY,
    property = "eventType"
)
@JsonSubTypes({
    @JsonSubTypes.Type(value = MarketEvent.class, name = "MARKET"),
    @JsonSubTypes.Type(value = SignalEvent.class, name = "SIGNAL"),
    @JsonSubTypes.Type(value = OrderEvent.class, name = "ORDER"),
    @JsonSubTypes.Type(value = TradeEvent.class, name = "TRADE")
})
public abstract class BaseEvent {
    private String eventType;
    private long timestamp;
}

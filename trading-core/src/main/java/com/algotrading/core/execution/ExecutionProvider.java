package com.algotrading.core.execution;

import com.algotrading.core.event.OrderEvent;

public interface ExecutionProvider {
    /**
     * Sends a new order to the broker/exchange.
     * 
     * @param order The order event containing all details.
     */
    void placeOrder(OrderEvent order);

    /**
     * Cancels an existing order.
     * 
     * @param orderId The unique order ID.
     */
    void cancelOrder(String orderId);

    /**
     * Modifies an existing open order (e.g., price or quantity).
     * 
     * @param orderId  The unique order ID.
     * @param newPrice New limit price (null if unchanged).
     * @param newQty   New quantity (0 if unchanged).
     */
    void modifyOrder(String orderId, Double newPrice, Integer newQty);
}

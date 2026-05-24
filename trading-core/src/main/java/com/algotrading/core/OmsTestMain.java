package com.algotrading.core;

import com.algotrading.core.execution.PaperExecutionProvider;
import com.algotrading.core.messaging.EventPublisher;
import com.algotrading.core.oms.OrderManager;
import lombok.extern.slf4j.Slf4j;

@Slf4j
public class OmsTestMain {
    public static void main(String[] args) throws InterruptedException {
        String kafkaUrl = "localhost:9092";

        // 1. Setup Infra
        EventPublisher publisher = new EventPublisher(kafkaUrl);
        PaperExecutionProvider paperBroker = new PaperExecutionProvider(publisher);
        OrderManager oms = new OrderManager(paperBroker, kafkaUrl);

        oms.start();

        System.out.println("OMS MAIN: Started and Listening for Signals...");
        System.out.println("OMS MAIN: (Run Python Strategy and Feed to drive this)");

        // Keep running until stopped manually
        while (true) {
            Thread.sleep(1000);
        }
    }
}

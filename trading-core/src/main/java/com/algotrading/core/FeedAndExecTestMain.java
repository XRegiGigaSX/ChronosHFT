package com.algotrading.core;

import com.algotrading.core.execution.UpstoxExecutionProvider;
import com.algotrading.core.feed.UpstoxMarketDataPublisher;
import com.algotrading.core.messaging.EventPublisher;

import java.net.URI;

public class FeedAndExecTestMain {
    public static void main(String[] args) throws Exception {
        // Check Environment Variables first
        String envToken = System.getenv("UPSTOX_ACCESS_TOKEN");
        String accessToken = (envToken != null && !envToken.isBlank()) ? envToken : "test_access_token";

        System.out
                .println("TEST: Using Access Token: " + (accessToken.equals("test_access_token") ? "MOCK" : "ENV_VAR"));

        String wsUrl = "wss://api.upstox.com/v2/feed/market-data-feed";

        System.out.println("TEST: Starting Upstox Connectors...");

        // 1. Init Execution Provider
        UpstoxExecutionProvider exec = new UpstoxExecutionProvider(accessToken);
        System.out.println("TEST: Execution Provider Initialized");

        // 2. Init Market Feed
        EventPublisher publisher = new EventPublisher("localhost:9092");
        UpstoxMarketDataPublisher feed = new UpstoxMarketDataPublisher(URI.create(wsUrl), accessToken, publisher);

        System.out.println("TEST: Connecting to Feed...");
        feed.connect(); // This will fail without valid URL/Token, but verifies class load

        Thread.sleep(3000);

        feed.close();
        publisher.close();
        System.out.println("TEST: Finished");
    }
}

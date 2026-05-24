package com.algotrading.core.messaging;

import com.algotrading.core.event.BaseEvent;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.extern.slf4j.Slf4j;
import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.ConsumerRecords;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.common.serialization.StringDeserializer;

import java.time.Duration;
import java.util.Collections;
import java.util.Properties;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.Consumer;

@Slf4j
public class EventConsumer implements Runnable {
    private final KafkaConsumer<String, String> consumer;
    private final ObjectMapper objectMapper;
    private final String topic;
    private final Consumer<BaseEvent> eventHandler;
    private final AtomicBoolean running = new AtomicBoolean(true);

    public EventConsumer(String bootstrapServers, String groupId, String topic, Consumer<BaseEvent> eventHandler) {
        this.topic = topic;
        this.eventHandler = eventHandler;
        this.objectMapper = new ObjectMapper(); // Ensure Jackson handles polymorphic types via annotations in BaseEvent
        this.objectMapper.findAndRegisterModules();

        Properties props = new Properties();
        props.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapServers);
        props.put(ConsumerConfig.GROUP_ID_CONFIG, groupId);
        props.put(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class.getName());
        props.put(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class.getName());
        props.put(ConsumerConfig.AUTO_OFFSET_RESET_CONFIG, "earliest");
        props.put(ConsumerConfig.ENABLE_AUTO_COMMIT_CONFIG, "false"); // Manual commit for reliability

        this.consumer = new KafkaConsumer<>(props);
    }

    @Override
    public void run() {
        consumer.subscribe(Collections.singletonList(topic));
        try {
            while (running.get()) {
                ConsumerRecords<String, String> records = consumer.poll(Duration.ofMillis(100));
                for (ConsumerRecord<String, String> record : records) {
                    try {
                        // System.err.println("DEBUG MSG: " + record.value());
                        BaseEvent event = objectMapper.readValue(record.value(), BaseEvent.class);
                        eventHandler.accept(event);
                    } catch (Exception e) {
                        System.err.println("ERROR Processing: " + record.value());
                        e.printStackTrace();
                    }
                }
                consumer.commitSync();
            }
        } catch (Exception e) {
            System.err.println("Consumer Critical Error: " + e.getMessage());
            e.printStackTrace();
        } finally {
            consumer.close();
        }
    }

    public void stop() {
        running.set(false);
    }
}

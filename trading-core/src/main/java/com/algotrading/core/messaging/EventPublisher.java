package com.algotrading.core.messaging;

import com.algotrading.core.event.BaseEvent;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.extern.slf4j.Slf4j;
import org.apache.kafka.clients.producer.KafkaProducer;
import org.apache.kafka.clients.producer.ProducerConfig;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.apache.kafka.common.serialization.StringSerializer;

import java.util.Properties;

@Slf4j
public class EventPublisher implements AutoCloseable {
    private final KafkaProducer<String, String> producer;
    private final ObjectMapper objectMapper;

    public EventPublisher(String bootstrapServers) {
        this.objectMapper = new ObjectMapper();

        Properties props = new Properties();
        props.put(ProducerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapServers);
        props.put(ProducerConfig.KEY_SERIALIZER_CLASS_CONFIG, StringSerializer.class.getName());
        props.put(ProducerConfig.VALUE_SERIALIZER_CLASS_CONFIG, StringSerializer.class.getName());
        props.put(ProducerConfig.ACKS_CONFIG, "all");
        props.put(ProducerConfig.ENABLE_IDEMPOTENCE_CONFIG, "true");

        this.producer = new KafkaProducer<>(props);
    }

    public void publish(String topic, String key, BaseEvent event) {
        try {
            String value = objectMapper.writeValueAsString(event);
            producer.send(new ProducerRecord<>(topic, key, value), (metadata, exception) -> {
                if (exception != null) {
                    log.error("Failed to send message to topic {}: {}", topic, exception.getMessage());
                }
            });
        } catch (Exception e) {
            log.error("Error serializing or sending event", e);
        }
    }

    @Override
    public void close() {
        producer.close();
    }
}

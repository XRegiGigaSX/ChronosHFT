import json
import time
import logging
from kafka import KafkaConsumer, KafkaProducer
from strategies import SMACrossoverStrategy

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("StrategyEngine")

class StrategyEngine:
    def __init__(self, kafka_url):
        self.consumer = KafkaConsumer(
            'market_events',
            bootstrap_servers=kafka_url,
            auto_offset_reset='earliest',
            group_id='strategy_group_01',
            value_deserializer=lambda m: json.loads(m.decode('utf-8'))
        )
        self.producer = KafkaProducer(
            bootstrap_servers=kafka_url,
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )
        self.strategy = SMACrossoverStrategy()

    def run(self):
        logger.info(f"Strategy {self.strategy.strategy_id} Live Runner Started")
        for message in self.consumer:
            try:
                data = message.value
                instrument = data.get('instrument')
                
                # Use the decoupled strategy logic
                signal = self.strategy.on_market_event(data)
                
                if signal:
                    self.send_signal(instrument, signal)
                    
            except Exception as e:
                logger.error(f"Error processing message: {e}")

    def send_signal(self, instrument, action):
        signal = {
            "eventType": "SIGNAL",
            "timestamp": int(time.time() * 1000),
            "strategyId": self.strategy.strategy_id,
            "instrument": instrument,
            "action": action,
            "confidence": 1.0
        }
        logger.info(f"Generating Signal: {action} on {instrument}")
        self.producer.send('oms-signals', value=signal)
        self.producer.flush()

if __name__ == "__main__":
    engine = StrategyEngine("localhost:9092")
    engine.run()

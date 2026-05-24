import time
import json
import random
from kafka import KafkaProducer

def run_mock_feed():
    producer = KafkaProducer(
        bootstrap_servers='localhost:9092',
        value_serializer=lambda v: json.dumps(v).encode('utf-8')
    )
    
    instrument = "BANKNIFTY-FUT"
    price = 21500.0
    
    print("MOCK FEED: Starting...")
    
    try:
        while True:
            # Force Bullish Trend
            price += 50 + random.uniform(-10, 10)
            
            event = {
                "eventType": "MARKET",
                "timestamp": int(time.time() * 1000),
                "instrument": instrument,
                "open": price, 
                "high": price + 10, 
                "low": price - 10, 
                "close": price,
                "volume": 100
            }
            
            producer.send('market_events', value=event)
            print(f"MOCK FEED: Published {price:.2f}")
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("Stopping Feed...")
    finally:
        producer.close()

if __name__ == "__main__":
    run_mock_feed()

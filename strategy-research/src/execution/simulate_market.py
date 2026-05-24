import pandas as pd
import json
import time
import sys
import os
import logging
from kafka import KafkaProducer

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("MarketSimulator")

# Configuration
KAFKA_BROKER = "127.0.0.1:9092"
TOPIC = "market_events"
DATA_FILE = "strategy-research/data/historical/1minute/NSE_INDEX_Nifty_50.parquet"
INSTRUMENT_TOKEN = "NSE_INDEX|Nifty 50"
SPEED_FACTOR = 0.01 # Seconds between candles (0.01s = 10ms latency sim) - FASTER

def main():
    if not os.path.exists(DATA_FILE):
        logger.error(f"Data file not found: {DATA_FILE}")
        return

    logger.info(f"Loading data from {DATA_FILE}...")
    df = pd.read_parquet(DATA_FILE)
    
    # Filter for recent data (e.g., 2024 onwards) for simulation
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Simulating last 1 year or custom range
    start_date = "2024-01-01"
    df = df[df['timestamp'] >= start_date].copy()
    df.sort_values('timestamp', inplace=True)
    
    logger.info(f"Starting Simulation. Records: {len(df)}")
    logger.info(f"Publishing to {TOPIC} on {KAFKA_BROKER}")
    
    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BROKER,
        value_serializer=lambda v: json.dumps(v).encode('utf-8')
    )
    
    try:
        for index, row in df.iterrows():
            # Construct Event message matching upstox_feed.py
            event = {
                "eventType": "MARKET",
                "timestamp": int(row['timestamp'].timestamp() * 1000), # ms
                "instrument": INSTRUMENT_TOKEN,
                "open": float(row['open']),
                "high": float(row['high']),
                "low": float(row['low']),
                "close": float(row['close']),
                "volume": int(row['volume']) if 'volume' in row else 0
            }
            
            producer.send(TOPIC, value=event)
            
            # Log every 100 candles to avoid spam
            if index % 100 == 0:
                logger.info(f"Published: {row['timestamp']} @ {row['close']}")
                
            time.sleep(SPEED_FACTOR)
            
    except KeyboardInterrupt:
        logger.info("Simulation Stopped.")
    finally:
        producer.flush()
        producer.close()
        logger.info("Buffered messages flushed.")

if __name__ == "__main__":
    main()

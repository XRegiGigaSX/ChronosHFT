import json
import logging
import os
import time
from datetime import datetime
from collections import defaultdict
import pandas as pd
from kafka import KafkaConsumer

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("MarketDataArchiver")

class MarketDataArchiver:
    def __init__(self, kafka_broker="localhost:9092", topic="market_events", base_path="data/live_archive"):
        self.kafka_broker = kafka_broker
        self.topic = topic
        self.base_path = base_path
        
        # Buffer: {symbol: [list of events]}
        self.buffer = defaultdict(list)
        self.buffer_size = 0
        self.max_buffer_size = 1000 # Flush after 1000 records total
        self.last_flush_time = time.time()
        self.flush_interval = 60 # Flush every 60 seconds
        
        self.consumer = KafkaConsumer(
            self.topic,
            bootstrap_servers=self.kafka_broker,
            value_deserializer=lambda x: json.loads(x.decode('utf-8')),
            auto_offset_reset='latest'
        )
        
        if not os.path.exists(self.base_path):
            os.makedirs(self.base_path)
            
    def run(self):
        logger.info(f"Starting Archiver for topic: {self.topic}")
        for message in self.consumer:
            event = message.value
            self.process_event(event)
            
            # Check Flush Conditions
            if self.should_flush():
                self.flush()
                
    def process_event(self, event):
        symbol = event.get('symbol')
        if not symbol:
            return
            
        # Ensure timestamp is parsed or present
        if 'timestamp' not in event:
            event['timestamp'] = datetime.now().isoformat()
            
        self.buffer[symbol].append(event)
        self.buffer_size += 1
        
    def should_flush(self):
        if self.buffer_size >= self.max_buffer_size:
            return True
        if time.time() - self.last_flush_time >= self.flush_interval:
            return True
        return False
        
    def flush(self):
        if self.buffer_size == 0:
            return

        logger.info(f"Flushing {self.buffer_size} records...")
        
        # Current Date for Partitioning
        today_str = datetime.now().strftime("%Y-%m-%d")
        
        for symbol, events in self.buffer.items():
            if not events:
                continue
                
            try:
                df = pd.DataFrame(events)
                
                # Ensure Data Types
                if 'timestamp' in df.columns:
                    df['timestamp'] = pd.to_datetime(df['timestamp'])
                
                # Clean Symbol for path (remove ^ or special chars)
                safe_symbol = symbol.replace('^', '').replace(':', '_')
                
                # Path: data/live_archive/2024-01-01/RELIANCE/
                dir_path = os.path.join(self.base_path, today_str, safe_symbol)
                if not os.path.exists(dir_path):
                    os.makedirs(dir_path)
                
                # Filename: timestamp_batch.parquet
                filename = f"{int(time.time() * 1000)}.parquet"
                file_path = os.path.join(dir_path, filename)
                
                df.to_parquet(file_path, engine='pyarrow', compression='snappy')
                # logger.debug(f"Saved {len(df)} records for {symbol} to {file_path}")
                
            except Exception as e:
                logger.error(f"Error saving buffer for {symbol}: {e}")
        
        # Reset Buffer
        self.buffer.clear()
        self.buffer_size = 0
        self.last_flush_time = time.time()
        logger.info("Flush complete.")

if __name__ == "__main__":
    archiver = MarketDataArchiver()
    archiver.run()

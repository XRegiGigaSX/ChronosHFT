import os
import json
import logging
import asyncio
from kafka import KafkaProducer
from dotenv import load_dotenv
import upstox_client
from upstox_client.rest import ApiException
from upstox_client.feeder import MarketDataStreamerV3

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("UpstoxFeed")

# Configuration
KAFKA_BROKER = "localhost:9092"
KAFKA_TOPIC = "market_events"
load_dotenv()
ACCESS_TOKEN = os.getenv("UPSTOX_ACCESS_TOKEN")

# Instrument Keys to Subscribe (Example: Reliance, BankNifty)
# You can update this list or load from a config file.
# Format: "NSE_EQ|INE002A01018" (Reliance)
INSTRUMENT_KEYS = [
    "NSE_EQ|INE002A01018", # RELIANCE
    "NSE_INDEX|Nifty Bank", # Bank Nifty
    "NSE_INDEX|Nifty 50"
]

if not ACCESS_TOKEN:
    logger.warning("UPSTOX_ACCESS_TOKEN is missing. Please set it to run the real feed.")
    # We exit here because we can't connect without it
    exit(1)

def on_open():
    logger.info("Connected to Upstox WebSocket.")

def on_close(code, reason):
    logger.info(f"Disconnected: {code} - {reason}")

def on_message(message):
    try:
        # Message is likely a dict from the SDK
        # Format depends on SDK version, but usually contains 'feeds'
        if 'feeds' in message:
            for key, feed in message['feeds'].items():
                if 'ltpc' in feed: # LTP Close (Lightweight)
                    info = feed['ltpc']
                    
                    event = {
                        "eventType": "MARKET",
                        "timestamp": int(info['timestamp']), # ms
                        "instrument": key, # e.g. NSE_EQ|INE...
                        "open": info.get('open', info['ltp']), # Fallback
                        "high": info.get('high', info['ltp']),
                        "low": info.get('low', info['ltp']),
                        "close": info['ltp'],
                        "volume": 0 # SDK 'ltpc' mode might not have volume
                    }
                    
                    # If using full mode, 'ff' contains more data
                    if 'ff' in feed:
                         full = feed['ff']['marketFF']
                         event['open'] = float(full.get('open', event['open']))
                         event['high'] = float(full.get('high', event['high']))
                         event['low'] = float(full.get('low', event['low']))
                         event['volume'] = int(full.get('volume', 0))
                    
                    producer.send(KAFKA_TOPIC, value=event)
                    # logger.info(f"Published: {event['instrument']} @ {event['close']}")
                    
    except Exception as e:
        logger.error(f"Error processing message: {e}")

def on_error(error):
    logger.error(f"WebSocket Error: {error}")

def main():
    global producer
    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BROKER,
        value_serializer=lambda v: json.dumps(v).encode('utf-8')
    )

    configuration = upstox_client.Configuration()
    configuration.access_token = ACCESS_TOKEN

    # Determine API Version/Config for Streamer
    # For Upstox V2 SDK (2.19.0+), use MarketDataStreamerV3
    streamer = MarketDataStreamerV3(
        upstox_client.ApiClient(configuration)
    )

    def on_open_handler():
        on_open()
        # Subscribe to instruments after connection
        # Mode: "full" -> MarketDataStreamerV3.Mode.FULL
        # Mode: "ltpc" -> MarketDataStreamerV3.Mode.LTPC
        streamer.subscribe(INSTRUMENT_KEYS, "full")

    streamer.on("open", on_open_handler)
    streamer.on("message", on_message)
    streamer.on("close", on_close)
    streamer.on("error", on_error)

    logger.info(f"Connecting to Upstox V3 with {len(INSTRUMENT_KEYS)} instruments...")
    streamer.connect()

if __name__ == "__main__":
    main()

import json
import os
import sys
import logging
from kafka import KafkaConsumer
from datetime import datetime

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../src'))

from execution.strategy_engine import StrategyEngine
from execution.order_manager import OrderManager

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("TradingBot")

# Configuration
KAFKA_BROKER = "127.0.0.1:9092"
TOPIC = "market_events" # Correct topic from upstox_feed.py
INSTRUMENT_TOKEN = "NSE_INDEX|Nifty 50" # Monitoring Nifty 50
QUANTITY = 50 # 1 Lot of Nifty (Example)

class TradingBot:
    def __init__(self):
        logger.info("Initializing Trading Bot...")
        
        # 1. Initialize Order Manager (Safety: DRY RUN DEFAULT)
        self.order_manager = OrderManager(dry_run=True)
        
        # 2. Initialize Strategy Engine
        self.strategy = StrategyEngine(interval="1minute")
        self.strategy.start()
        
        # 3. Initialize Kafka Consumer
        try:
            self.consumer = KafkaConsumer(
                TOPIC,
                bootstrap_servers=[KAFKA_BROKER],
                auto_offset_reset='latest',
                enable_auto_commit=True,
                group_id='trading_bot_group',
                value_deserializer=lambda x: json.loads(x.decode('utf-8'))
            )
            logger.info(f"Connected to Kafka: {KAFKA_BROKER}, Topic: {TOPIC}")
        except Exception as e:
            logger.error(f"Failed to connect to Kafka: {e}")
            sys.exit(1)
            
        self.running = True

    def run(self):
        logger.info(f"Bot Started. Monitoring {INSTRUMENT_TOKEN}...")
        
        try:
            for message in self.consumer:
                if not self.running: break
                
                candle = message.value
                
                # Check Instrument (Filter)
                # Key from upstox_feed.py is 'instrument'
                if candle.get('instrument') != INSTRUMENT_TOKEN:
                    continue
                
                logger.debug(f"Received Candle: {candle['timestamp']} | Close: {candle['close']}")
                
                # 1. Update Strategy
                signal = self.strategy.update_data(candle)
                
                # 2. Process Signal
                if signal['action'] == "BUY":
                    logger.info(f"🟢 *** BUY SIGNAL *** Confidence: {signal['confidence']:.2f} | Regime: {signal['regime']}")
                    self.order_manager.place_order(
                        symbol=INSTRUMENT_TOKEN, 
                        quantity=QUANTITY, 
                        side="TRANSACTION_TYPE_BUY",
                        order_type="MARKET"
                    )
                    
                elif signal['action'] == "SELL": # Short
                    logger.info(f"🔴 *** SELL SIGNAL *** Confidence: {signal['confidence']:.2f} | Regime: {signal['regime']}")
                    self.order_manager.place_order(
                        symbol=INSTRUMENT_TOKEN, 
                        quantity=QUANTITY, 
                        side="TRANSACTION_TYPE_SELL",
                        order_type="MARKET"
                    )
                else:
                    # Log HOLDs periodically or if confidence is interesting
                    # Using Prob from signal if available to show "Thinking"
                    prob = signal.get('prob_up', 0.0)
                    regime = signal.get('regime', 'WAITING')
                    
                    if prob > 0.55 or prob < 0.45: # Show near-misses
                        logger.info(f"⚪ HOLD | {regime} | Conf: {prob:.2f}")
                    elif signal.get('reason'):
                        # Log specific reasons like "Insufficient Data" occasionally
                        pass # Too noisy if logged every candle
                    
                # Note: StrategyEngine logic currently returns 'BUY' or 'HOLD'. 
                # Need to implement Sell logic in strategy if Shorting is desired. 
                # For now, we assume Long-Only or Strategy handles direction.

        except KeyboardInterrupt:
            logger.info("Stopping Bot...")
        except Exception as e:
            logger.error(f"Bot Error: {e}")
        finally:
            self.consumer.close()

if __name__ == "__main__":
    bot = TradingBot()
    bot.run()

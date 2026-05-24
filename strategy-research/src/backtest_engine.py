import pandas as pd
import logging
import os
from strategies import SMACrossoverStrategy

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("BacktestEngine")

class BacktestEngine:
    def __init__(self, data_path, strategy):
        self.data_path = data_path
        self.strategy = strategy
        self.results = []
        self.pnl = 0
        self.trades = []
        self.position = 0 # 0 for flat, 1 for long, -1 for short (TBD)

    def run(self):
        if not os.path.exists(self.data_path):
            logger.error(f"Data file not found: {self.data_path}")
            return
        
        df = pd.read_parquet(self.data_path)
        logger.info(f"Loaded {len(df)} bars. Starting Backtest for {self.strategy.strategy_id}...")

        # Simulation Loop
        for index, row in df.iterrows():
            event = {
                "instrument": "BACKTEST",
                "close": row['close'],
                "timestamp": index.timestamp() * 1000 if hasattr(index, 'timestamp') else 0
            }
            
            signal = self.strategy.on_market_event(event)
            
            if signal:
                self.record_trade(index, row['close'], signal)

        self.summary()

    def record_trade(self, timestamp, price, action):
        logger.info(f"BACKTEST TRADE: [{timestamp}] {action} at {price}")
        self.trades.append({
            "timestamp": timestamp,
            "price": price,
            "action": action
        })
        # Simple Logic: BUY -> +1 position, SELL -> -1 position (not accurate PnL yet)
        # This is just for demonstration of the flow

    def summary(self):
        logger.info("--- BACKTEST COMPLETE ---")
        logger.info(f"Total Trades: {len(self.trades)}")
        if self.trades:
            logger.info(f"First Trade: {self.trades[0]['timestamp']}")
            logger.info(f"Last Trade: {self.trades[-1]['timestamp']}")

if __name__ == "__main__":
    # Find the first available parquet file in data/historical
    hist_dir = "data/historical"
    files = [f for f in os.listdir(hist_dir) if f.endswith(".parquet")]
    
    if not files:
        print("No historical data found. Run data_loader.py first.")
    else:
        target_file = os.path.join(hist_dir, files[0])
        strategy = SMACrossoverStrategy(buy_threshold=21000, sell_threshold=20000)
        engine = BacktestEngine(target_file, strategy)
        engine.run()

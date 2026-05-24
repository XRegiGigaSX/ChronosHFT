import logging

logger = logging.getLogger("BaseStrategy")

class BaseStrategy:
    def __init__(self, strategy_id):
        self.strategy_id = strategy_id

    def on_market_event(self, event):
        """
        Main entry point for price updates.
        Returns a signal action ("BUY", "SELL", or None).
        """
        raise NotImplementedError

class SMACrossoverStrategy(BaseStrategy):
    def __init__(self, buy_threshold=21550, sell_threshold=21450):
        super().__init__("SMACrossover_01")
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold

    def on_market_event(self, event):
        price = event.get('close', 0)
        
        if price > self.buy_threshold:
            return "BUY"
        elif price < self.sell_threshold:
            return "SELL"
        
        return None

class MLPredictionStrategy(BaseStrategy):
    def __init__(self, model_path="models/rf_model.pkl"):
        super().__init__("ML_RandomForest_01")
        try:
            import joblib
            import pandas as pd
            import ta
            self.model = joblib.load(model_path)
            self.logger = logging.getLogger("MLStrategy")
            self.logger.info(f"Loaded ML Model from {model_path}")
        except Exception as e:
            self.model = None
            logging.error(f"Failed to load ML Model: {e}")
            
        # Buffer to store recent history for feature calculation
        # Need High/Low/Close for ATR. For simplicity, we just store dicts: {close, high, low}
        self.history = [] 

    def on_market_event(self, event):
        if not self.model: return None
        
        # 1. Update History
        close = event.get('close')
        high = event.get('high', close) # Fallback if missing
        low = event.get('low', close)
        
        if not close: return None
        
        self.history.append({'close': close, 'high': high, 'low': low})
        
        if len(self.history) > 205: # Need 200 for SMA_200
            self.history.pop(0)
            
        if len(self.history) < 200:
            return None # Not enough data yet

        # 2. Compute Features (Real-time)
        import pandas as pd
        import ta
        
        df = pd.DataFrame(self.history)
        
        # Replicate logic from ml_training.py
        rsi = ta.momentum.rsi(df['close'], window=14).iloc[-1]
        sma50 = ta.trend.sma_indicator(df['close'], window=50).iloc[-1]
        sma200 = ta.trend.sma_indicator(df['close'], window=200).iloc[-1]
        
        if pd.isna(sma200): return None
        
        sma_ratio = sma50 / sma200
        atr = ta.volatility.average_true_range(df['high'], df['low'], df['close'], window=14).iloc[-1]
        
        # Feature Vector
        features = [[rsi, sma_ratio, atr]]
        
        # 3. Predict
        try:
            prediction = self.model.predict(features)[0] # 1 or 0
            if prediction == 1:
                return "BUY"
            else:
                return "SELL"
        except Exception:
            return None

class RSIStrategy(BaseStrategy):
    def __init__(self, period=14, buy_threshold=30, sell_threshold=70):
        super().__init__("RSI_MeanReversion_01")
        self.period = period
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold
        self.history = []
        import ta # Ensure available

    def on_market_event(self, event):
        close = event.get('close')
        if not close: return None
        
        self.history.append(close)
        if len(self.history) > self.period + 50: 
            self.history.pop(0) # Keep buffer small but enough for calc
            
        if len(self.history) < self.period:
            return None
            
        # Calculate RSI
        import pandas as pd
        import ta
        s = pd.Series(self.history)
        rsi_val = ta.momentum.rsi(s, window=self.period).iloc[-1]
        
        if rsi_val < self.buy_threshold:
            return "BUY"
        elif rsi_val > self.sell_threshold:
            return "SELL"
            
        return None

class MACDStrategy(BaseStrategy):
    def __init__(self, fast=12, slow=26, signal=9):
        super().__init__("MACD_Trend_01")
        self.fast = fast
        self.slow = slow
        self.signal = signal
        self.history = []

    def on_market_event(self, event):
        close = event.get('close')
        if not close: return None
        
        self.history.append(close)
        if len(self.history) > self.slow + 50:
            self.history.pop(0)
            
        if len(self.history) < self.slow:
            return None
            
        import pandas as pd
        import ta
        s = pd.Series(self.history)
        macd = ta.trend.MACD(s, window_slow=self.slow, window_fast=self.fast, window_sign=self.signal)
        
        macd_line = macd.macd().iloc[-1]
        signal_line = macd.macd_signal().iloc[-1]
        
        # Crossover Logic (Simplified: Valid signal if just crossed)
        #Ideally need previous state to detect transition. For now, continuous signal.
        if macd_line > signal_line:
            return "BUY"
        elif macd_line < signal_line:
            return "SELL"
            
        return None

class BollingerBandStrategy(BaseStrategy):
    def __init__(self, window=20, dev=2):
        super().__init__("BB_Volatility_01")
        self.window = window
        self.dev = dev
        self.history = []

    def on_market_event(self, event):
        close = event.get('close')
        if not close: return None
        
        self.history.append(close)
        if len(self.history) > self.window + 50:
            self.history.pop(0)
            
        if len(self.history) < self.window:
            return None
            
        import pandas as pd
        import ta
        s = pd.Series(self.history)
        indicator = ta.volatility.BollingerBands(close=s, window=self.window, window_dev=self.dev)
        
        bb_high = indicator.bollinger_hband().iloc[-1]
        bb_low = indicator.bollinger_lband().iloc[-1]
        
        if close < bb_low:
            return "BUY" # Oversold
        elif close > bb_high:
            return "SELL" # Overbought
            
        return None

import pandas as pd
import ta
import numpy as np
import os
import logging

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("FeatureEngineer")

class TechnicalFeatureEngineer:
    def __init__(self, data_dir="strategy-research/data/historical", output_dir="strategy-research/data/features"):
        # Resolving paths relative to execution root if needed
        base_path = os.getcwd()
        if not os.path.exists(os.path.join(base_path, data_dir)):
             # Try absolute path if relative fails or assume running from project root
             pass

        self.data_dir = os.path.join(base_path, data_dir)
        self.output_dir = os.path.join(base_path, output_dir)
        os.makedirs(self.output_dir, exist_ok=True)

    def load_data(self, instrument, interval):
        file_path = os.path.join(self.data_dir, interval, f"{instrument}.parquet")
        if not os.path.exists(file_path):
            logger.error(f"File not found: {file_path}")
            return None
        logger.info(f"Loading {file_path}...")
        return pd.read_parquet(file_path)

    def compute_features(self, df):
        """
        Compute comprehensive technical indicators using `ta` library.
        """
        # Ensure timestamp is datetime and sort
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.sort_values('timestamp', inplace=True)
        # df.set_index('timestamp', inplace=True) # TA lib often works with Series, index not strictly required but good for aligning

        # 1. Trend Indicators
        # EMA
        df['EMA_20'] = ta.trend.ema_indicator(df['close'], window=20)
        df['EMA_50'] = ta.trend.ema_indicator(df['close'], window=50)
        df['EMA_200'] = ta.trend.ema_indicator(df['close'], window=200)
        
        # MACD (12, 26, 9)
        macd = ta.trend.MACD(df['close'], window_slow=26, window_fast=12, window_sign=9)
        df['MACD'] = macd.macd()
        df['MACD_signal'] = macd.macd_signal()
        df['MACD_diff'] = macd.macd_diff()
        
        # ADX (14)
        df['ADX'] = ta.trend.adx(df['high'], df['low'], df['close'], window=14)
        
        # Parabolic SAR
        df['PSAR'] = ta.trend.psar_down(df['high'], df['low'], df['close'], step=0.02, max_step=0.2)
        # PSAR in `ta` separates up/down. We can combine or use one. Let's use basic indicator check.
        # Actually ta.trend.PSARIndicator gives psar_down and psar_up. 
        psar = ta.trend.PSARIndicator(df['high'], df['low'], df['close'], step=0.02, max_step=0.2)
        df['PSAR_down'] = psar.psar_down()
        df['PSAR_up'] = psar.psar_up()

        # 2. Momentum Indicators
        # RSI (14)
        df['RSI_14'] = ta.momentum.rsi(df['close'], window=14)
        
        # Stochastic
        stoch = ta.momentum.StochasticOscillator(df['high'], df['low'], df['close'], window=14, smooth_window=3)
        df['STOCH_k'] = stoch.stoch()
        df['STOCH_d'] = stoch.stoch_signal()
        
        # CCI (20)
        df['CCI_20'] = ta.trend.cci(df['high'], df['low'], df['close'], window=20)
        
        # Williams %R
        df['WILLR'] = ta.momentum.williams_r(df['high'], df['low'], df['close'], lbp=14)

        # 3. Volatility Indicators
        # Bollinger Bands (20, 2)
        bb = ta.volatility.BollingerBands(df['close'], window=20, window_dev=2)
        df['BB_upper'] = bb.bollinger_hband()
        df['BB_lower'] = bb.bollinger_lband()
        df['BB_mid'] = bb.bollinger_mavg()
        df['BB_width'] = bb.bollinger_wband() # Bandwidth
        
        # ATR (14)
        df['ATR_14'] = ta.volatility.average_true_range(df['high'], df['low'], df['close'], window=14)
        
        # Donchian Channels (20)
        dc = ta.volatility.DonchianChannel(df['high'], df['low'], df['close'], window=20)
        df['DC_upper'] = dc.donchian_channel_hband()
        df['DC_lower'] = dc.donchian_channel_lband()
        
        # 4. Mean Reversion Indicators
        # Z-Score (Custom calculation as ta might not have direct function)
        # (Close - SMA) / StdDev
        sma_20 = df['close'].rolling(window=20).mean()
        std_20 = df['close'].rolling(window=20).std()
        df['ZSCORE_20'] = (df['close'] - sma_20) / std_20
        
        # Keltner Channels
        kc = ta.volatility.KeltnerChannel(df['high'], df['low'], df['close'], window=20)
        df['KC_upper'] = kc.keltner_channel_hband()
        df['KC_lower'] = kc.keltner_channel_lband()

        # 5. Volume/Flow Indicators
        # VWAP
        df['VWAP'] = ta.volume.volume_weighted_average_price(df['high'], df['low'], df['close'], df['volume'], window=14)
        
        # OBV
        df['OBV'] = ta.volume.on_balance_volume(df['close'], df['volume'])
        
        # MFI (14)
        df['MFI_14'] = ta.volume.money_flow_index(df['high'], df['low'], df['close'], df['volume'], window=14)

        # 6. Statistical Features
        # Log Returns
        df['log_ret'] = np.log(df['close'] / df['close'].shift(1))
        
        # Rolling Volatility (Standard Deviation of Log Returns)
        df['volatility_20'] = df['log_ret'].rolling(window=20).std()

        # 7. Custom Features
        # Price Change %
        df['pct_change'] = df['close'].pct_change()
        
        return df

    def save_features(self, df, instrument, interval):
        # Drop initial rows with NaNs (approx 200 for EMA_200)
        df_clean = df.iloc[200:].copy()
        
        safe_key = instrument.replace("|", "_").replace(" ", "_")
        safe_interval = interval.replace(" ", "")
        
        output_dir = os.path.join(self.output_dir, safe_interval)
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, f"{safe_key}_features.parquet")
        df_clean.to_parquet(output_file, compression='snappy')
        logger.info(f"Saved features to {output_file}. Shape: {df_clean.shape}")

    def run(self, instrument, interval):
        logger.info(f"Processing {instrument} ({interval})...")
        
        safe_inst = instrument.replace("|", "_").replace(" ", "_")
        safe_interval = interval.replace(" ", "")
        
        df = self.load_data(safe_inst, safe_interval)
        
        if df is None:
            return
        
        df_features = self.compute_features(df)
        self.save_features(df_features, instrument, interval)

def safe_filename(name):
    return name.replace("|", "_").replace(" ", "_")

if __name__ == "__main__":
    engineer = TechnicalFeatureEngineer()
    
    # Process Nifty 50 1-Minute
    engineer.run("NSE_INDEX|Nifty 50", "1minute")
    
    # Process Nifty 50 Daily
    engineer.run("NSE_INDEX|Nifty 50", "day")

import pandas as pd
import numpy as np
import joblib
import os
import logging
import sys

# Add src to path to import feature_engineer
sys.path.append(os.path.join(os.path.dirname(__file__), '../../src'))
from data.feature_engineer import TechnicalFeatureEngineer
from xgboost import XGBClassifier

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("StrategyEngine")

class ModelManager:
    def __init__(self, model_dir="strategy-research/models", data_dir="strategy-research/data/processed"):
        self.model_dir = model_dir
        self.data_dir = data_dir
        self.regime_model = None
        self.trend_model = None
        self.mean_rev_model = None
        self.scaler = None
        
    def load_models(self):
        logger.info("Loading models...")
        try:
            # 1. Regime Model (Random Forest)
            self.regime_model = joblib.load(f"{self.model_dir}/regime_model.joblib")
            
            # 2. Trend Model (XGBoost)
            self.trend_model = XGBClassifier()
            self.trend_model.load_model(f"{self.model_dir}/trend_model.json")
            
            # 3. Mean Reversion Model (Random Forest)
            self.mean_rev_model = joblib.load(f"{self.model_dir}/mean_reversion_model.joblib")
            
            # 4. Scaler (Joblib)
            # Note: scaler filename depends on interval, assuming 1minute for now
            self.scaler = joblib.load(f"{self.data_dir}/1minute_NSE_INDEX_Nifty_50_scaler.joblib")
            
            logger.info("All models and scalers loaded successfully.")
            return True
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            return False

class StrategyEngine:
    def __init__(self, interval="1minute"):
        self.interval = interval
        self.model_manager = ModelManager()
        self.feature_engineer = TechnicalFeatureEngineer()
        self.is_ready = False
        self.data_buffer = pd.DataFrame()
        
    def start(self):
        if self.model_manager.load_models():
            self.is_ready = True
        else:
            logger.error("Strategy Engine failed to start due to model loading error.")

    def update_data(self, candle):
        """
        Ingest a new candle (dict or series) and append to buffer.
        """
        # candle expected keys: timestamp, open, high, low, close, volume, oi
        new_row = pd.DataFrame([candle])
        new_row['timestamp'] = pd.to_datetime(new_row['timestamp'])
        
        if self.data_buffer.empty:
            self.data_buffer = new_row
        else:
            # Concatenate
            self.data_buffer = pd.concat([self.data_buffer, new_row]).drop_duplicates(subset='timestamp').sort_values('timestamp')
            
        # Keep buffer manageable (last 500 candles is plenty for indicators)
        if len(self.data_buffer) > 500:
            self.data_buffer = self.data_buffer.iloc[-500:]
            
        return self.analyze_market(self.data_buffer)

    def analyze_market(self, recent_data_df):
        """
        Takes a DataFrame of recent candles (e.g., last 200).
        Returns a dict with Signal, Confidence, and Logic.
        """
        if not self.is_ready:
            return {"action": "ERROR", "reason": "Models not loaded"}
            
        # 1. Feature Engineering
        # We need enough history for indicators (IMA 200 needs 200 rows)
        if len(recent_data_df) < 200:
            return {"action": "HOLD", "reason": "Insufficient Data (Need > 200 candles)"}
            
        # Compute Features
        # Note: feature_engineer computes for whole df. We take the last row.
        processed_df = self.feature_engineer.compute_features(recent_data_df.copy())
        
        # 2. Prepare Feature Vector for Inference
        # Must match Training Columns exactly!
        # We need to drop metadata and targets (which don't exist here)
        # And drop the columns we excluded in prepare_ml_data (Volume, etc.)
        
        latest_row = processed_df.iloc[[-1]].copy()
        
        # Drop excluded columns (Volume for Index, etc.)
        drop_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume', 'oi', 
                     'VWAP', 'OBV', 'MFI_14', 'PSAR_up', 'PSAR_down', 'PSAR'] # PSAR handled?
        
        # Handle PSAR sparse columns if they exist (Feature Engineer output)
        if 'PSAR_up' in latest_row.columns and 'PSAR_down' in latest_row.columns:
             latest_row['PSAR_combined'] = latest_row['PSAR_up'].fillna(latest_row['PSAR_down'])
             latest_row['PSAR_combined'] = latest_row['PSAR_combined'].fillna(latest_row['close']) # Fallback
        
        # Filter columns to match Scaler's expectation
        # We can try to rely on scaler.feature_names_in_ if available
        feature_cols = self.model_manager.scaler.feature_names_in_
        
        # Ensure latest_row has all these columns
        try:
            X_raw = latest_row[feature_cols]
        except KeyError as e:
            return {"action": "ERROR", "reason": f"Missing feature columns: {e}"}
            
        # 3. Scale Features
        X_scaled = self.model_manager.scaler.transform(X_raw)
        
        # 4. Regime Classification
        # 1 = Trend, 0 = Chop
        regime_pred = self.model_manager.regime_model.predict(X_scaled)[0]
        regime_label = "TRENDING" if regime_pred == 1 else "CHOPPY"
        
        signal = {"action": "HOLD", "regime": regime_label, "confidence": 0.0}
        
        # 5. Directional Prediction
        if regime_label == "TRENDING":
            # Use Trend Model (XGBoost)
            # Predict Prob of UP
            prob_up = self.model_manager.trend_model.predict_proba(X_scaled)[0][1]
            signal['model'] = "Trend_XGB"
            signal['prob_up'] = float(prob_up)
            
            # Logic: Buy if High Confidence
            if prob_up > 0.60: # Threshold
                signal['action'] = "BUY"
                signal['confidence'] = float(prob_up)
            elif prob_up < 0.40: # Maybe Sell? Trend Model trained on "UP" target. 
                # If prob_up is low, it means "Not Up". Could be Down or Sideways.
                pass 
                
        else: # CHOPPY
            # Use Mean Reversion Model (Random Forest)
            prob_revert_up = self.model_manager.mean_rev_model.predict_proba(X_scaled)[0][1]
            signal['model'] = "MeanRev_RF"
            signal['prob_up'] = float(prob_revert_up)
            
            if prob_revert_up > 0.60:
                signal['action'] = "BUY" # Reversion Long
                signal['confidence'] = float(prob_revert_up)
        
        return signal

if __name__ == "__main__":
    # Integration Test
    engine = StrategyEngine()
    engine.start()
    
    # Load some dummy data (Real test data file)
    test_file = "strategy-research/data/historical/1minute/NSE_INDEX_Nifty_50.parquet"
    if os.path.exists(test_file):
        df = pd.read_parquet(test_file)
        # Take a slice in the middle
        sample_data = df.iloc[5000:5250].copy() 
        
        logger.info("Running inference on sample data...")
        result = engine.analyze_market(sample_data)
        logger.info(f"Result: {result}")
    else:
        logger.warning("Test data not found.")

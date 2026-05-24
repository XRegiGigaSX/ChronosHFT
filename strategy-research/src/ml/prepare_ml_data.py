import pandas as pd
import numpy as np
import os
import joblib
from sklearn.preprocessing import StandardScaler

# Configuration
DATA_DIR = "strategy-research/data/features"
OUTPUT_DIR = "strategy-research/data/processed"
INSTRUMENT = "NSE_INDEX_Nifty_50"

def load_features(interval="1minute"):
    path = f"{DATA_DIR}/{interval}/{INSTRUMENT}_features.parquet"
    if not os.path.exists(path):
        print(f"Error: {path} not found.")
        return None
    return pd.read_parquet(path)

def create_targets(df, interval="1minute"):
    """
    Create Target Labels for Training.
    """
    # 0. Handle sparse indicators (PSAR)
    # PSAR_up is NaN when trend is down, PSAR_down is NaN when trend is up.
    # We combine them into one continuous PSAR feature.
    if 'PSAR_up' in df.columns and 'PSAR_down' in df.columns:
        df['PSAR_combined'] = df['PSAR_up'].fillna(df['PSAR_down'])
        # If both are NaN (start of data), fill with Close
        df['PSAR_combined'] = df['PSAR_combined'].fillna(df['close'])
        
        # Drop the sparse columns
        df.drop(columns=['PSAR_up', 'PSAR_down', 'PSAR'], inplace=True, errors='ignore')

    # 1. Drop Volume Indicators for Index (Volume is 0)
    df.drop(columns=['VWAP', 'OBV', 'MFI_14', 'volume', 'oi'], inplace=True, errors='ignore')    

    # 1. Regime Label (Trending vs Chop)
    # Rule: Trending if ADX > 25
    df['Target_Regime'] = (df['ADX'] > 25).astype(int)
    
    # 2. Direction Label (Up vs Down/Neutral for Trend Model)
    # Rule: Price > 0.1% higher in 5 candles (approx 5 mins or 5 days)
    # We use log returns for calculation
    lookahead = 5
    df['future_ret'] = df['close'].shift(-lookahead) / df['close'] - 1
    
    threshold = 0.001 if interval == "1minute" else 0.01 # 0.1% for intraday, 1% for daily
    df['Target_Direction'] = (df['future_ret'] > threshold).astype(int)
    
    # 3. Mean Reversion Label (Will Revert?)
    # Rule: If Z-Score > 2 (Overbought), does it drop? 
    # This is complex. Let's stick to the Direction label for now as the "Trade Result".
    # The Mean Rev model will just predict "Direction" but only trained on "Choppy" data.
    
    return df.dropna()

def prepare_data():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    for interval in ["1minute", "day"]:
        print(f"Processing {interval} data...")
        df = load_features(interval)
        if df is None: continue
        
        # DEBUG
        print(f"  Loaded {len(df)} rows. Columns: {df.columns.tolist()}")
        print(f"  Timestamp Type: {df['timestamp'].dtype}")
        print(f"  Range: {df['timestamp'].min()} to {df['timestamp'].max()}")
        
        # Create Targets
        df = create_targets(df, interval)
        
        # Remove Timezone for easier filtering
        if df['timestamp'].dt.tz is not None:
             df['timestamp'] = df['timestamp'].dt.tz_localize(None)
        
        # Split Data (Time Series Split)
        # Train: 2020 - 2023
        # Test: 2024 - 2025
        train_mask = (df['timestamp'] >= pd.Timestamp('2020-01-01')) & (df['timestamp'] < pd.Timestamp('2024-01-01'))
        test_mask = (df['timestamp'] >= pd.Timestamp('2024-01-01'))
        
        train_df = df[train_mask].copy()
        test_df = df[test_mask].copy()
        
        print(f"  Train: {train_df.shape[0]} rows | Test: {test_df.shape[0]} rows")
        
        # Select Features (Excluding Metadata & Targets)
        exclude_cols = ['timestamp', 'open', 'high', 'low', 'close', 'volume', 'oi', 
                        'Target_Regime', 'Target_Direction', 'future_ret']
        feature_cols = [c for c in df.columns if c not in exclude_cols]
        
        # Scaling
        scaler = StandardScaler()
        if not train_df.empty:
            X_train = scaler.fit_transform(train_df[feature_cols])
            X_test = scaler.transform(test_df[feature_cols])
            
            # Save Scaler for later inference
            scaler_path = f"{OUTPUT_DIR}/{interval}_{INSTRUMENT}_scaler.joblib"
            joblib.dump(scaler, scaler_path)
            
            # Save Processed Datasets
            # We save as DataFrame to keep columns, but numpy is also fine.
            # Let's save as Parquet with targets for easy loading in PyTorch/Sklearn
            
            # Re-assemble for saving
            train_final = pd.DataFrame(X_train, columns=feature_cols)
            train_final['Target_Regime'] = train_df['Target_Regime'].values
            train_final['Target_Direction'] = train_df['Target_Direction'].values
            train_final.index = train_df.index # Keep index if useful, though reset often better
            
            test_final = pd.DataFrame(X_test, columns=feature_cols)
            test_final['Target_Regime'] = test_df['Target_Regime'].values
            test_final['Target_Direction'] = test_df['Target_Direction'].values
            
            train_final.to_parquet(f"{OUTPUT_DIR}/{interval}_train.parquet")
            test_final.to_parquet(f"{OUTPUT_DIR}/{interval}_test.parquet")
            
            print(f"  Saved processed files to {OUTPUT_DIR}")

if __name__ == "__main__":
    prepare_data()

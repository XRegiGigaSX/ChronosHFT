import yfinance as yf
import pandas as pd
import os
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DataLoader")

class DataLoader:
    def __init__(self, storage_path="data/historical"):
        self.storage_path = storage_path
        if not os.path.exists(self.storage_path):
            os.makedirs(self.storage_path)

    def download_data(self, symbol, interval="1d", period="1y"):
        """
        Downloads data from Yahoo Finance.
        Common Symbols: ^NSEI (Nifty 50), ^NSEBANK (Bank Nifty)
        Intervals: 1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo
        """
        logger.info(f"Downloading {symbol} ({interval}) for {period}...")
        try:
            df = yf.download(symbol, period=period, interval=interval)
            
            if df.empty:
                logger.error(f"No data found for {symbol}")
                return None
            
            # Clean columns
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            df.columns = [str(col).lower() for col in df.columns]
            df.index.name = "timestamp"
            
            return df
            return df
        except Exception as e:
            logger.error(f"Error downloading {symbol}: {e}")
            return None

    def download_upstox_data(self, instrument_key, interval="1minute", from_date=None, to_date=None):
        """
        Downloads historical data from Upstox.
        API: https://api.upstox.com/v2/historical-candle/{instrumentKey}/{interval}/{to_date}/{from_date}
        
        Args:
            instrument_key (str): e.g., "NSE_EQ|INE002A01018"
            interval (str): 1minute, 30minute, day, week, month
            from_date (str): YYYY-MM-DD (Optional, defaults to 30 days ago)
            to_date (str): YYYY-MM-DD (Optional, defaults to today)
        """
        import requests
        
        if not to_date:
            to_date = datetime.now().strftime("%Y-%m-%d")
        if not from_date:
            # Default to 30 days ago
            from datetime import timedelta
            from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
            
        url = f"https://api.upstox.com/v2/historical-candle/{instrument_key}/{interval}/{to_date}/{from_date}"
        headers = {
            'Accept': 'application/json'
        }
        
        logger.info(f"Fetching Upstox data for {instrument_key} [{from_date} -> {to_date}]...")
        
        try:
            response = requests.get(url, headers=headers)
            if response.status_code != 200:
                logger.error(f"Upstox API Error {response.status_code}: {response.text}")
                return None
                
            data = response.json()
            if data.get('status') != 'success' or not data.get('data'):
                logger.error(f"No data or error response: {data}")
                return None
                
            candles = data['data']['candles']
            if not candles:
                logger.warning("Empty candles list.")
                return None
                
            # Upstox Format: [Timestamp, Open, High, Low, Close, Volume, Open Interest]
            # Note: Timestamp is typically ISO format in current API versions
            
            df = pd.DataFrame(candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume', 'oi'])
            
            # Convert types
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            for col in ['open', 'high', 'low', 'close', 'volume', 'oi']:
                df[col] = pd.to_numeric(df[col])
                
            df.set_index('timestamp', inplace=True)
            df.sort_index(inplace=True)
            
            return df
            
        except Exception as e:
            logger.error(f"Exception fetching Upstox data: {e}")
            return None

    def save_to_parquet(self, df, symbol, filename=None):
        if df is None: return
        
        if not filename:
            filename = f"{symbol.replace('^', '')}_{datetime.now().strftime('%Y%m%d')}.parquet"
        
        path = os.path.join(self.storage_path, filename)
        logger.info(f"Saving to {path}...")
        df.to_parquet(path)
        return path

    def load_from_parquet(self, path):
        if os.path.exists(path):
            return pd.read_parquet(path)
        return None

if __name__ == "__main__":
    loader = DataLoader()
    
    # Example: Reliance Industries
    symbol = "RELIANCE.NS" 
    data = loader.download_data(symbol, interval="1d", period="2y")
    if data is not None:
        loader.save_to_parquet(data, symbol)
        print("Success! Data preview:")
        print(data.head())

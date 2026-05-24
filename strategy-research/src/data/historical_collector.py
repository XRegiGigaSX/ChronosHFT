import os
import requests
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
import logging
import time

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("HistoricalCollector")

class UpstoxHistoricalCollector:
    BASE_URL = "https://api.upstox.com/v3/historical-candle"

    def __init__(self):
        load_dotenv()
        self.access_token = os.getenv("UPSTOX_ACCESS_TOKEN")
        if not self.access_token:
            raise ValueError("UPSTOX_ACCESS_TOKEN not found in .env")
        
        # Ensure data directory exists
        self.base_dir = os.path.join(os.path.dirname(__file__), "..", "..", "data", "historical")
        os.makedirs(self.base_dir, exist_ok=True)

    def get_headers(self):
        return {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {self.access_token}'
        }

    def fetch_data(self, instrument_key: str, interval: str, from_date: str, to_date: str):
        """
        Fetch historical data for a given instrument and interval.
        Automatically handles pagination based on V3 limits.
        
        Args:
            instrument_key (str): e.g. "NSE_INDEX|Nifty 50"
            interval (str): "1minute", "30minute", "day", etc.
            from_date (str): YYYY-MM-DD
            to_date (str): YYYY-MM-DD
        """
        logger.info(f"Fetching {interval} data for {instrument_key} from {from_date} to {to_date}")
        
        # 1. Determine Chunk Size based on Interval
        chunk_days = self._get_chunk_size(interval)
        
        # 2. Generate Date Ranges
        start_dt = datetime.strptime(from_date, "%Y-%m-%d")
        end_dt = datetime.strptime(to_date, "%Y-%m-%d")
        
        all_candles = []
        
        # Upstox V3 API requires iterating backwards or handling ranges carefully.
        # The API signature is: /v3/historical-candle/{instrumentKey}/{interval}/{to_date}/{from_date}
        # We will iterate safely by ensuring we don't exceed the max limits.
        
        current_from = start_dt
        while current_from < end_dt:
            current_to = min(current_from + timedelta(days=chunk_days), end_dt)
            
            # Format dates for API
            from_str = current_from.strftime("%Y-%m-%d")
            to_str = current_to.strftime("%Y-%m-%d")
            
            # Fetch Chunk
            chunk_data = self._fetch_chunk(instrument_key, interval, from_str, to_str)
            if chunk_data:
                all_candles.extend(chunk_data)
            
            # Move to next chunk
            current_from = current_to # Overlap safety? API is inclusive usually. 
            # Actually, to prevent overlap dupes, we should start next chunk from current_to + 1 day?
            # Let's clean duplicates in Pandas later to be safe.
            # But wait, Upstox API takes FROM and TO. 
            # If I ask 2024-01-01 to 2024-01-30, and then 2024-01-30 to ... I get duplicates on 30th.
            # So next start should be current_to.
            # However, for minute data, start next request from same day is risky?
            # Let's verify dupes later. safely incrementing by 1 day might skip data if times overlap?
            # Best approach: current_from + chunk_days.
            
            # Correction: 
            # current_to is calculated. Next loop starts at current_to.
            # We will handle de-duplication at dataframe level.
            
            time.sleep(0.5) # Rate limit courtesy
        
        if not all_candles:
            logger.warning("No data fetched.")
            return

        # 3. Convert to DataFrame
        df = pd.DataFrame(all_candles, columns=[
            "timestamp", "open", "high", "low", "close", "volume", "oi"
        ])
        
        # 4. Clean Data
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df.drop_duplicates(subset=['timestamp'], inplace=True)
        df.sort_values('timestamp', inplace=True)
        df.reset_index(drop=True, inplace=True)
        
        logger.info(f"Total records fetched: {len(df)}")
        
        # 5. Save to Parquet
        safe_key = instrument_key.replace("|", "_").replace(" ", "_")
        safe_interval = interval.replace(" ", "")
        
        output_dir = os.path.join(self.base_dir, safe_interval)
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, f"{safe_key}.parquet")
        df.to_parquet(output_file, compression='snappy')
        logger.info(f"Saved to {output_file}")
        return df

    def _get_chunk_size(self, interval: str) -> int:
        # V3 Limits:
        # 1-15 min: 1 month (approx 30 days)
        # > 15 min: 1 quarter (approx 90 days) - (User doc says this, safe is 60)
        # days: 1 decade - (Use 365 days for safety)
        
        if "minute" in interval:
            minutes = int(''.join(filter(str.isdigit, interval)))
            if minutes <= 15:
                return 25 # Safe margin under 30 days
            else:
                return 60 # Safe margin under 90 days
        elif "day" in interval:
            return 365 # 1 year chunks
        elif "week" in interval or "month" in interval:
            return 365 * 2
        else:
            return 30 # Default safe

    def _fetch_chunk(self, instrument_key, interval, from_date, to_date):
        # API: /minutes/{interval} or /day/{interval} ??
        # User doc path: /{instrument_key}/{unit}/{interval}/{to_date}/{from_date}
        
        # We need to parse interval string (e.g. "1minute") into unit & interval_value
        unit = "minutes"
        interval_val = "1"
        
        if "minute" in interval:
            unit = "minutes"
            interval_val = ''.join(filter(str.isdigit, interval))
        elif "day" in interval:
            unit = "days"
            interval_val = "1"
        elif "week" in interval:
            unit = "weeks"
            interval_val = "1"
        elif "month" in interval:
            unit = "months"
            interval_val = "1"
        
        url = f"{self.BASE_URL}/{instrument_key}/{unit}/{interval_val}/{to_date}/{from_date}"
        
        try:
            response = requests.get(url, headers=self.get_headers())
            response.raise_for_status()
            data = response.json()
            
            if data.get("status") == "success" and "data" in data and "candles" in data["data"]:
                candles = data["data"]["candles"]
                if candles:
                    logger.info(f"  Fetched {len(candles)} candles from {from_date} to {to_date}")
                    return candles
            
            logger.debug(f"  No data for {from_date} to {to_date}")
            return []
            
        except requests.exceptions.HTTPError as e:
            logger.error(f"  API Error: {e.response.text}")
            return []
        except Exception as e:
            logger.error(f"  Request Failed: {e}")
            return []

if __name__ == "__main__":
    collector = UpstoxHistoricalCollector()
    
    # Example Usage: Fetch Nifty 50 1-minute data for last 30 days
    end_date = datetime.today().strftime("%Y-%m-%d")
    start_date = (datetime.today() - timedelta(days=30)).strftime("%Y-%m-%d")
    
    # N nifty 50
    # 1. Fetch 1-Minute Data (2020-2025)
    collector.fetch_data("NSE_INDEX|Nifty 50", "1minute", "2020-01-01", "2025-01-01")
    
    # 2. Fetch Daily Data (2015-2025)
    collector.fetch_data("NSE_INDEX|Nifty 50", "day", "2015-01-01", "2025-01-01")

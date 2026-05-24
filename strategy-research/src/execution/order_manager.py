import os
import logging
import upstox_client
from upstox_client.rest import ApiException
from dotenv import load_dotenv

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("OrderManager")

# Load Env (dashboard-service/.env is the source of truth for Token)
load_dotenv(dotenv_path="../../../dashboard-service/.env")

class OrderManager:
    def __init__(self, dry_run=True):
        self.dry_run = dry_run
        self.access_token = os.getenv("UPSTOX_ACCESS_TOKEN")
        self.api_version = "2.0"
        
        if not self.access_token:
            logger.warning("UPSTOX_ACCESS_TOKEN not found in environment. Real orders will fail.")
            
        # Initialize Upstox Config
        self.configuration = upstox_client.Configuration()
        self.configuration.access_token = self.access_token
        self.api_instance = upstox_client.OrderApi(upstox_client.ApiClient(self.configuration))
        
        logger.info(f"OrderManager initialized. DRY_RUN={self.dry_run}")

    def place_order(self, symbol, quantity, side, order_type="MARKET", product="I", price=0.0, trigger_price=0.0):
        """
        Place an order (Real or Simulated).
        side: "TRANSACTION_TYPE_BUY" or "TRANSACTION_TYPE_SELL"
        """
        logger.info(f"Signal Received: {side} {quantity} {symbol} @ {order_type}")
        
        if self.dry_run:
            logger.info("DRY RUN: Order placed successfully (Simulated).")
            return {"status": "success", "order_id": "SIMULATED_12345", "message": "Dry Run Order"}
            
        # Real Order Execution
        try:
            body = upstox_client.PlaceOrderRequest(
                quantity=quantity,
                product=product,
                validity="DAY",
                price=price,
                tag="algo_bot",
                instrument_token=symbol,
                order_type=order_type,
                transaction_type=side,
                disclosed_quantity=0,
                trigger_price=trigger_price,
                is_amo=False
            )
            
            api_response = self.api_instance.place_order(body, self.api_version)
            logger.info(f"Order Placed. ID: {api_response.data.order_id}")
            return {"status": "success", "order_id": api_response.data.order_id, "data": api_response}
            
        except ApiException as e:
            logger.error(f"Upstox API Error: {e}")
            return {"status": "error", "error": str(e)}
        except Exception as e:
            logger.error(f"Order Placement Failed: {e}")
            return {"status": "error", "error": str(e)}

if __name__ == "__main__":
    # Test Order Manager
    om = OrderManager(dry_run=True)
    om.place_order("NSE_EQ|INE848E01016", 1, "TRANSACTION_TYPE_BUY")

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from sqlalchemy import text
import logging
import traceback

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/history", tags=["history"])

@router.get("/orders")
def get_orders(limit: int = 100, db: Session = Depends(get_db)):
    try:
        logger.info(f"Fetching orders with limit {limit}")
        result = db.execute(text("SELECT * FROM orders ORDER BY updated_at DESC LIMIT :limit"), {"limit": limit})
        
        # Robust conversion
        orders = []
        for row in result:
            try:
                # Try ._mapping (SQLAlchemy 1.4+)
                orders.append(dict(row._mapping))
            except AttributeError:
                # Fallback for older versions or raw tuples (unlikely with text() but possible)
                logger.warning(f"Row has no _mapping: {row}")
                # Without mapping we can't easily dict() it unless we know keys. 
                # But let's print dir(row) to debug
                logger.error(f"Row dir: {dir(row)}")
                raise
                
        logger.info(f"Found {len(orders)} orders")
        return orders
    except Exception as e:
        logger.error(f"Error getting orders: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/trades")
def get_trades(limit: int = 100, db: Session = Depends(get_db)):
    try:
        logger.info(f"Fetching trades with limit {limit}")
        result = db.execute(text("SELECT * FROM trades ORDER BY execution_time DESC LIMIT :limit"), {"limit": limit})
        trades = []
        for row in result:
             trades.append(dict(row._mapping))
        
        logger.info(f"Found {len(trades)} trades")
        return trades
    except Exception as e:
        logger.error(f"Error getting trades: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

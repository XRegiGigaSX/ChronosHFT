from pydantic import BaseModel
from typing import Optional, Literal

class BaseEvent(BaseModel):
    event_type: str
    timestamp: int

class MarketEvent(BaseEvent):
    event_type: Literal["MARKET"] = "MARKET"
    instrument: str
    open: float
    high: float
    low: float
    close: float
    volume: int

class SignalEvent(BaseEvent):
    event_type: Literal["SIGNAL"] = "SIGNAL"
    strategy_id: str
    instrument: str
    action: Literal["BUY", "SELL", "HOLD"]
    confidence: float

class OrderEvent(BaseEvent):
    event_type: Literal["ORDER"] = "ORDER"
    order_id: str
    parent_order_id: Optional[str] = None
    instrument: str
    side: Literal["BUY", "SELL"]
    quantity: int
    price: Optional[float] = None
    trigger_price: Optional[float] = None
    order_type: Literal["LIMIT", "MARKET", "STOP_LOSS", "STOP_LOSS_MARKET"] = "MARKET"
    target_price: Optional[float] = None
    stop_loss_price: Optional[float] = None
    trailing_stop_gap: Optional[float] = None
    status: Literal["NEW", "SENT", "FILLED", "CANCELED", "REJECTED"]

class TradeEvent(BaseEvent):
    event_type: Literal["TRADE"] = "TRADE"
    trade_id: str
    order_id: str
    instrument: str
    exec_qty: int
    exec_price: float

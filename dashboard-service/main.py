from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import logging
import asyncio
from contextlib import asynccontextmanager
from services.kafka_consumer import KafkaConsumerService
from services.websocket_manager import ConnectionManager
from services.upstox_auth import UpstoxAuthService
from routers import history
from dotenv import load_dotenv, set_key
import os

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env")) # Load from project root

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DashboardAPI")

# Global Services
ws_manager = ConnectionManager()
upstox_auth = UpstoxAuthService()
kafka_service = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logic
    logger.info("Dashboard API Starting...")
    
    # Initialize Kafka Consumer
    global kafka_service
    kafka_service = KafkaConsumerService(
        topics=["market_events", "oms-signals", "trade_events", "order_events"],
        bootstrap_servers="localhost:9092",
        callback=ws_manager.broadcast
    )
    await kafka_service.start()
    
    yield
    
    # Shutdown logic
    logger.info("Dashboard API Shutting down...")
    await kafka_service.stop()

app = FastAPI(title="AlgoTrading Dashboard API", lifespan=lifespan)

# Allow CORS for Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(history.router)

@app.get("/")
async def root():
    return {"status": "ok", "service": "AlgoTrading Dashboard API"}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive (or handle client messages if needed)
            await websocket.receive_text() 
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket Error: {e}")
        ws_manager.disconnect(websocket)

# Upstox Auth Endpoints
@app.get("/login")
async def login():
    # Force reload config from .env in case it changed
    upstox_auth.reload_config()
    url = upstox_auth.get_login_url()
    if not url:
        return {"error": "Upstox API Key not configured"}
    
    logger.info(f"Generated Login URL with redirect_uri: {upstox_auth.redirect_uri}")
    return {"login_url": url}

@app.get("/auth/callback")
async def auth_callback(code: str):
    token_data = upstox_auth.exchange_code(code)
    if not token_data or 'access_token' not in token_data:
        return {"error": "Failed to exchange code for token"}
    
    access_token = token_data['access_token']
    
    # Optional: Save to .env for persistence
    try:
        env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
        if not os.path.exists(env_path):
            with open(env_path, 'w') as f: f.write("")
        set_key(env_path, "UPSTOX_ACCESS_TOKEN", access_token)
        logger.info("Access Token saved to .env")
    except Exception as e:
        logger.error(f"Failed to save token to .env: {e}")

    return {
        "status": "Success",
        "message": "Access Token generated and saved.",
        "access_token": access_token
    }

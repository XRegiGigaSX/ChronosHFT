# Developer Runbook

## Quick Start (Run from Project Root)

Open 5 Terminals in `d:\Software\Project Files\AlgoTrading`:

### 1. Infrastructure (Docker)

Start docker desktop application first

```powershell
docker-compose up -d
```
*Wait for containers to be healthy.*

### 2. Backend (Dashboard Service)

Python FastAPI

```powershell
cd dashboard-service
uvicorn main:app --reload
```
*Port: 8000*

### 3. Frontend (React)

Vite Frontend
```powershell
cd frontend
npm run dev
```
*Port: 5173* (http://localhost:5173)

### 4. Java OMS (Trading Core)
```powershell
cd trading-core
mvn compile exec:java "-Dexec.mainClass=com.algotrading.core.OmsTestMain"
```
*Verify it connects to Kafka.*

### 5. Python Feed & Strategy
**Option A: Mock Feed (No Upstox Account)**
```powershell
python strategy-research/src/mock_feed.py
```
**Option B: Real Upstox Feed** (Requires `UPSTOX_ACCESS_TOKEN` env var)
```powershell
python strategy-research/src/upstox_feed.py
```

**Strategy Engine:**
To run the strategies:
```powershell
python strategy-research/src/strategy_engine.py
```

## System Architecture

This guide details how to set up, build, and run the Event-Driven Algo Trading Pipeline from scratch.

## 1. Prerequisites
Ensure you have the following installed on your Windows machine:
*   **Java JDK 17+**: `java -version`
*   **Maven**: `mvn -version`
*   **Python 3.10+**: `python --version`
*   **Docker & Docker Compose**: `docker -version`

## 2. Infrastructure Setup (Docker)
The platform relies on Kafka (Messaging), Zookeeper (Coordination), and PostgreSQL (State).

1.  Navigate to the project root:
    ```powershell
    cd "d:\Software\Project Files\AlgoTrading"
    ```
2.  Start the services:
    ```powershell
    docker-compose up -d
    ```
3.  **Verify**: Ensure all containers are running (`Up`):
    ```powershell
    docker ps
    ```
    *   `algotrading-kafka-1` (Port 9092)
    *   `algotrading-zookeeper-1` (Port 2181)
    *   `algotrading-postgres-1` (Port 5432)

## 3. Build the Core Engine (Java)
The `trading-core` module handles the Order Management System (OMS) and Connectivity.

1.  Navigate to the core module:
    ```powershell
    cd "d:\Software\Project Files\AlgoTrading\trading-core"
    ```
2.  Clean and Build the project (This also downloads dependencies):
    ```powershell
    mvn clean package dependency:copy-dependencies
    ```

## 4. Setup Strategy Engine (Python)
The `strategy-research` module handles Market Data Analysis and Signal Generation.

1.  Navigate to the strategy module:
    ```powershell
    cd "d:\Software\Project Files\AlgoTrading\strategy-research"
    ```
2.  Install Python dependencies:
    ```powershell
    pip install -r requirements.txt
    ```

## 5. Running the Pipeline (End-to-End)
To verify the full loop (Data -> Strategy -> OMS -> Execution), you need to run **three separate terminals**.

### Terminal 1: The OMS (Brain)
This needs to start first or second (order doesn't strictly matter thanks to Kafka, but it's good practice).
```powershell
cd "d:\Software\Project Files\AlgoTrading\trading-core"
java -cp "target/classes;target/dependency/*" com.algotrading.core.OmsTestMain
```
*Expected Output*: `OMS MAIN: Started and Listening for Signals...`

### Terminal 2: The Strategy Engine (Logic)
Listens to Market Data, applies logic (SMA Crossover), and sends Signals to OMS.
```powershell
cd "d:\Software\Project Files\AlgoTrading\strategy-research\src"
python strategy_engine.py
```
*Expected Output*: `Strategy SMACrossover_01 Started`

### Terminal 3: The Market Data Feed (Source)
Drives the entire system by publishing mock price ticks.
```powershell
cd "d:\Software\Project Files\AlgoTrading\strategy-research\src"
python mock_feed.py
```
*Action*: Wait for about 20-30 seconds. The script forces a price hike.
*Expected Result*:
*   **Terminal 3**: `Published 21600.00`
*   **Terminal 2**: `Received Ticker... Generating Signal: BUY`
*   **Terminal 1**: `OMS received Signal: BUY... PAPER: Placing Order... PAPER: Filled Order`

## 6. Historical Data & Backtesting (Phase 3)
To run backtests on historical data:

1.  **Download Data**:
    ```powershell
    cd "d:\Software\Project Files\AlgoTrading\strategy-research\src"
    python data/data_loader.py
    ```
    *   Fetches 2 years of daily data for `RELIANCE.NS` (configured in script) and saves to `data/historical/`.

2.  **Run Backtest**:
    ```powershell
    python backtest_engine.py
    ```
    *   Loads the latest parquet file.
    *   Replays data through `SMACrossoverStrategy`.
    *   Outputs trade logs and total trade count.

## 7. Real Money Trading (Phase 5)
> [!WARNING]
> Real money trading carries significant risk. Verify `RiskManager` limits before starting.

1.  **Environment Setup**:
    Set the following environment variable in `docker-compose.yml` or your system:
    ```bash
    UPSTOX_ACCESS_TOKEN=your_real_token_here
    ```

2.  **Risk Limits**:
    Limits are currently hardcoded in `trading-core/.../RiskManager.java`.
    *   Max Order Value: ₹50,000
    *   Max Daily Loss: ₹2,000

3.  **Run Live**:
    The `UpstoxExecutionProvider` will automatically check these limits before placing orders.

## 8. Machine Learning Strategy (Phase 6)
To use the Random Forest ML Strategy:

1.  **Train Model**:
    ```powershell
    cd "d:\Software\Project Files\AlgoTrading\strategy-research\src"
    python ml_training.py
    ```
    *   Generates `models/rf_model.pkl` using historical Parquet data.
    *   Features: RSI, SMA Ratio, ATR.

2.  **Run Strategy**:
    Modify `strategy_engine.py` to use `MLPredictionStrategy`:
    ```python
    # from strategies import MLPredictionStrategy
    # self.strategy = MLPredictionStrategy()
    ```

## 9. Troubleshooting
*   **Kafka Connection Refused**: Ensure Docker is running. If `localhost:9092` fails, try `127.0.0.1:9092`.
*   **Database Auth**: If `InfrastructureTestMain` fails on DB, run: 
    `docker exec algotrading-postgres-1 psql -U trader -d trading_db -c "ALTER USER trader WITH PASSWORD 'password';"`
*   **Ports**: Check if port 9092 or 5432 is occupied by another service.
*   **yfinance Error**: If `data_loader.py` fails, ensure `yfinance` is updated: `pip install --upgrade yfinance`.
*   **Frontend Error**: If `npm run dev` fails on PostCSS, ensure `@tailwindcss/postcss` is installed.

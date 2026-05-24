-- 2. ORDERS TABLE (Updated for Advanced Orders)
CREATE TABLE IF NOT EXISTS orders (
    order_id     TEXT PRIMARY KEY,
    parent_order_id TEXT, -- For tracking legs
    instrument   TEXT NOT NULL,
    side         VARCHAR(4) NOT NULL CHECK (side IN ('BUY', 'SELL')),
    quantity     INTEGER NOT NULL,
    price        NUMERIC(12,2),
    trigger_price NUMERIC(12,2),
    order_type   VARCHAR(20) DEFAULT 'MARKET',
    target_price NUMERIC(12,2),
    stop_loss_price NUMERIC(12,2),
    trailing_stop_gap NUMERIC(12,2),
    status       VARCHAR(20) NOT NULL CHECK (status IN ('NEW','SENT','PARTIAL','FILLED','CANCELED','REJECTED')),
    created_at   TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMP NOT NULL DEFAULT NOW()
);

-- 3. TRADES TABLE
CREATE TABLE IF NOT EXISTS trades (
    trade_id     TEXT PRIMARY KEY,
    order_id     TEXT NOT NULL,
    instrument   TEXT NOT NULL,
    side         VARCHAR(4) NOT NULL,
    quantity     INTEGER NOT NULL,
    price        NUMERIC(12,2) NOT NULL,
    execution_time TIMESTAMP NOT NULL DEFAULT NOW()
);

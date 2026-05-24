package com.algotrading.core.persistence;

import com.algotrading.core.event.OrderEvent;
import com.zaxxer.hikari.HikariConfig;
import com.zaxxer.hikari.HikariDataSource;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.SQLException;
import java.sql.Timestamp;
import java.time.Instant;

public class PostgresClient {
    private final HikariDataSource dataSource;

    public PostgresClient(String jdbcUrl, String username, String password) {
        HikariConfig config = new HikariConfig();
        config.setJdbcUrl(jdbcUrl);
        config.setUsername(username);
        config.setPassword(password);
        config.setMaximumPoolSize(10);
        this.dataSource = new HikariDataSource(config);
    }

    public void upsertOrder(OrderEvent order) throws SQLException {
        String sql = """
                    INSERT INTO orders (order_id, instrument, side, quantity, price, status, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT (order_id) DO UPDATE
                    SET status = EXCLUDED.status,
                        quantity = EXCLUDED.quantity,
                        price = EXCLUDED.price,
                        updated_at = EXCLUDED.updated_at
                """;

        try (Connection conn = dataSource.getConnection();
                PreparedStatement ps = conn.prepareStatement(sql)) {

            ps.setString(1, order.getOrderId());
            ps.setString(2, order.getInstrument());
            ps.setString(3, order.getSide());
            ps.setInt(4, order.getQuantity());
            if (order.getPrice() != null) {
                ps.setDouble(5, order.getPrice());
            } else {
                ps.setObject(5, null);
            }
            ps.setString(6, order.getStatus());
            ps.setTimestamp(7, Timestamp.from(Instant.ofEpochMilli(order.getTimestamp())));

            ps.executeUpdate();
        }
    }

    public void upsertTrade(com.algotrading.core.event.TradeEvent trade) throws SQLException {
        String sql = "INSERT INTO trades (order_id, instrument, exec_qty, exec_price, trade_time) VALUES (?, ?, ?, ?, ?)";
        try (Connection conn = dataSource.getConnection();
                PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setString(1, trade.getOrderId());
            ps.setString(2, trade.getInstrument());
            ps.setInt(3, trade.getExecQty());
            ps.setDouble(4, trade.getExecPrice());
            ps.setTimestamp(5, Timestamp.from(Instant.ofEpochMilli(trade.getTimestamp())));
            ps.executeUpdate();
        }
    }

    // Basic Position Upsert - In reality, this would be computed from trades, but
    // for state recovery we might save snapshots
    public void upsertPosition(String instrument, int netQty, double avgPrice, double realizedPnl) throws SQLException {
        String sql = """
                    INSERT INTO positions (instrument, net_qty, avg_price, realized_pnl, last_update)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT (instrument) DO UPDATE
                    SET net_qty = EXCLUDED.net_qty,
                        avg_price = EXCLUDED.avg_price,
                        realized_pnl = EXCLUDED.realized_pnl,
                        last_update = EXCLUDED.last_update
                """;
        try (Connection conn = dataSource.getConnection();
                PreparedStatement ps = conn.prepareStatement(sql)) {
            ps.setString(1, instrument);
            ps.setInt(2, netQty);
            ps.setDouble(3, avgPrice);
            ps.setDouble(4, realizedPnl);
            ps.setTimestamp(5, Timestamp.from(Instant.now()));
            ps.executeUpdate();
        }
    }
}

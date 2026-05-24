
export const TradeList = ({ trades }) => {
    return (
        <div className="bg-dark-card border border-dark-border rounded-lg p-4 shadow-sm overflow-hidden h-full">
            <h2 className="text-lg font-semibold mb-4 text-dark-text">Recent Trades</h2>
            <div className="overflow-y-auto max-h-[400px]">
                <div className="space-y-2">
                    {trades.map((trade) => (
                        <div key={trade.tradeId || Math.random()} className="flex items-center justify-between p-3 rounded bg-dark-bg border border-dark-border">
                            <div className="flex items-center gap-3">
                                <div className={`w-1 h-8 rounded ${trade.side === 'BUY' ? 'bg-trade-buy' : 'bg-trade-sell'}`}></div>
                                <div>
                                    <div className="font-bold text-sm">{trade.instrument || "N/A"}</div>
                                    <div className="text-xs text-dark-muted">{new Date(trade.executionTime || Date.now()).toLocaleTimeString()}</div>
                                </div>
                            </div>
                            <div className="text-right">
                                <div className="font-mono text-sm">{trade.price?.toFixed(2)}</div>
                                <div className={`text-xs font-bold ${trade.side === 'BUY' ? 'text-trade-buy' : 'text-trade-sell'}`}>
                                    {trade.side} {trade.quantity}
                                </div>
                            </div>
                        </div>
                    ))}
                    {trades.length === 0 && (
                        <div className="text-center py-8 text-dark-muted">No trades yet</div>
                    )}
                </div>
            </div>
        </div>
    );
};

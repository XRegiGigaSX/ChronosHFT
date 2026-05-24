
export const OrderTable = ({ orders }) => {
    return (
        <div className="bg-dark-card border border-dark-border rounded-lg p-4 shadow-sm overflow-hidden">
            <h2 className="text-lg font-semibold mb-4 text-dark-text">Active Orders</h2>
            <div className="overflow-x-auto">
                <table className="w-full text-left text-sm text-dark-text">
                    <thead className="bg-dark-bg text-dark-muted font-medium uppercase border-b border-dark-border">
                        <tr>
                            <th className="px-4 py-2">ID</th>
                            <th className="px-4 py-2">Sym</th>
                            <th className="px-4 py-2">Side</th>
                            <th className="px-4 py-2">Qty</th>
                            <th className="px-4 py-2">Type</th>
                            <th className="px-4 py-2">Status</th>
                            <th className="px-4 py-2">Time</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-dark-border">
                        {orders.map((order) => (
                            <tr key={order.orderId} className="hover:bg-dark-border/50 transition-colors">
                                <td className="px-4 py-2 font-mono text-xs">{order.orderId.substring(0, 8)}</td>
                                <td className="px-4 py-2">{order.instrument}</td>
                                <td className={`px-4 py-2 font-bold ${order.side === 'BUY' ? 'text-trade-buy' : 'text-trade-sell'}`}>
                                    {order.side}
                                </td>
                                <td className="px-4 py-2">{order.quantity}</td>
                                <td className="px-4 py-2">{order.orderType}</td>
                                <td className="px-4 py-2">
                                    <span className={`px-2 py-0.5 rounded text-xs border ${order.status === 'FILLED' ? 'border-trade-buy text-trade-buy' :
                                            order.status === 'NEW' ? 'border-blue-500 text-blue-500' :
                                                'border-dark-muted text-dark-muted'
                                        }`}>
                                        {order.status}
                                    </span>
                                </td>
                                <td className="px-4 py-2 text-dark-muted text-xs">
                                    {new Date(order.timestamp).toLocaleTimeString()}
                                </td>
                            </tr>
                        ))}
                        {orders.length === 0 && (
                            <tr>
                                <td colSpan="7" className="px-4 py-8 text-center text-dark-muted">No active orders</td>
                            </tr>
                        )}
                    </tbody>
                </table>
            </div>
        </div>
    );
};

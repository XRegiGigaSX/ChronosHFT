import { useState, useEffect, useRef } from 'react'
import useWebSocket, { ReadyState } from 'react-use-websocket';
import { getWebSocketUrl, fetchHistory } from './services/api';
import { Chart } from './components/Chart';
import { ErrorBoundary } from './components/ErrorBoundary';
import { OrderTable } from './components/OrderTable';
import { TradeList } from './components/TradeList';
import { Activity, Radio, Wifi, WifiOff } from 'lucide-react';

function App() {
  const [socketUrl, setSocketUrl] = useState(getWebSocketUrl());
  const { sendMessage, lastMessage, readyState } = useWebSocket(socketUrl, {
    shouldReconnect: (closeEvent) => true,
    reconnectInterval: 3000,
  });

  const [orders, setOrders] = useState([]);
  const [trades, setTrades] = useState([]);
  const [currentPrice, setCurrentPrice] = useState(null); // { time: 123, value: 123 }
  const [chartData, setChartData] = useState([]); // Historical

  // Initial Load
  useEffect(() => {
    fetchHistory('orders').then(setOrders);
    fetchHistory('trades').then(setTrades);
  }, []);

  // WebSocket Message Handling
  useEffect(() => {
    if (lastMessage !== null) {
      try {
        const data = JSON.parse(lastMessage.data);
        console.log("WS Data:", data);

        // Handle Different Event Types
        if (data.eventType === 'MARKET') {
          // Assuming data: { eventType, instrument, close, timestamp ... }
          const point = {
            time: data.timestamp / 1000, // Lightweight charts wants seconds
            value: data.close
          };
          setCurrentPrice(point);
          // Append to chartData for initial rendering if needed, 
          // but normally we push to series directly.
        }
        else if (data.eventType === 'ORDER') {
          setOrders(prev => {
            // Upsert logic
            const idx = prev.findIndex(o => o.orderId === data.orderId);
            if (idx >= 0) {
              const newArr = [...prev];
              newArr[idx] = data;
              return newArr;
            }
            return [data, ...prev];
          });
        }
        else if (data.eventType === 'TRADE') {
          setTrades(prev => [data, ...prev]);
          // Theoretically trade also updates order, but we listen to ORDER events for that.
        }

      } catch (e) {
        console.error("Parse Error", e);
      }
    }
  }, [lastMessage]);

  const connectionStatus = {
    [ReadyState.CONNECTING]: 'Connecting',
    [ReadyState.OPEN]: 'Open',
    [ReadyState.CLOSING]: 'Closing',
    [ReadyState.CLOSED]: 'Closed',
    [ReadyState.UNINSTANTIATED]: 'Uninstantiated',
  }[readyState];

  return (
    <div className="min-h-screen bg-dark-bg text-dark-text p-6">
      {/* Header */}
      <header className="flex justify-between items-center mb-8 pb-4 border-b border-dark-border">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Activity className="text-trade-buy" />
            AlgoTrading Platform
          </h1>
          <p className="text-dark-muted text-sm mt-1">Live Monitoring Dashboard</p>
        </div>
        <div className="flex items-center gap-4">
          <div className={`flex items-center gap-2 px-3 py-1 rounded-full text-sm font-medium ${readyState === ReadyState.OPEN ? 'bg-green-900/30 text-green-400' : 'bg-red-900/30 text-red-400'}`}>
            {readyState === ReadyState.OPEN ? <Wifi size={16} /> : <WifiOff size={16} />}
            {connectionStatus}
          </div>
        </div>
      </header>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

        {/* Left Col: Chart & Orders */}
        <div className="lg:col-span-2 space-y-6">
          <ErrorBoundary>
            <Chart data={chartData} currentPrice={currentPrice} />
          </ErrorBoundary>
          <OrderTable orders={orders} />
        </div>

        {/* Right Col: Trades & Stats */}
        <div className="space-y-6">
          {/* PnL Card Placeholder */}
          <div className="bg-dark-card border border-dark-border rounded-lg p-6 shadow-sm">
            <h3 className="text-dark-muted uppercase text-xs font-semibold tracking-wider">Daily PnL</h3>
            <div className="text-3xl font-mono font-bold mt-2 text-trade-buy">+$1,240.50</div>
            <div className="text-xs text-green-500 mt-1">+2.4% Today</div>
          </div>

          <TradeList trades={trades} />
        </div>
      </div>
    </div>
  )
}

export default App

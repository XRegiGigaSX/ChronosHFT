import { useEffect, useRef } from 'react';
import { createChart } from 'lightweight-charts';

export const Chart = ({ data, currentPrice }) => {
    const chartContainerRef = useRef();
    const chartRef = useRef();
    const seriesRef = useRef();

    useEffect(() => {
        if (!chartContainerRef.current) return;

        const chart = createChart(chartContainerRef.current, {
            layout: {
                background: { color: '#161B22' },
                textColor: '#C9D1D9',
            },
            grid: {
                vertLines: { color: '#30363D' },
                horzLines: { color: '#30363D' },
            },
            width: chartContainerRef.current.clientWidth,
            height: 400,
            timeScale: {
                timeVisible: true,
                secondsVisible: false,
            },
        });

        // Candlestick Series? Or Line? Let's stick to Area for simplicity with single price feed
        // Or Line if we only have 'close'.
        // Mock feed produces 'close'.
        const newSeries = chart.addAreaSeries({
            topColor: 'rgba(35, 134, 54, 0.56)',
            bottomColor: 'rgba(35, 134, 54, 0.04)',
            lineColor: 'rgba(35, 134, 54, 1)',
            lineWidth: 2,
        });

        chartRef.current = chart;
        seriesRef.current = newSeries;

        const handleResize = () => {
            chart.applyOptions({ width: chartContainerRef.current.clientWidth });
        };
        window.addEventListener('resize', handleResize);

        return () => {
            window.removeEventListener('resize', handleResize);
            chart.remove();
        }
    }, []);

    useEffect(() => {
        if (seriesRef.current && data) {
            // data should be sorted { time, value }
            // lightweight-charts needs unique timestamps
            seriesRef.current.setData(data);
        }
    }, [data]);

    useEffect(() => {
        if (seriesRef.current && currentPrice) {
            seriesRef.current.update(currentPrice);
        }
    }, [currentPrice]);

    return (
        <div className="bg-dark-card border border-dark-border rounded-lg p-4 shadow-sm">
            <h2 className="text-lg font-semibold mb-4 text-dark-text">Live Market Data</h2>
            <div ref={chartContainerRef} className="w-full" />
        </div>
    );
};

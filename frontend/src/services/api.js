const API_URL = "http://localhost:8000";
const WS_URL = "ws://localhost:8000/ws";

export const fetchHistory = async (endpoint) => {
    try {
        const response = await fetch(`${API_URL}/api/history/${endpoint}`);
        if (!response.ok) throw new Error("Network response was not ok");
        return await response.json();
    } catch (error) {
        console.error(`Failed to fetch ${endpoint}:`, error);
        return [];
    }
};

export const getWebSocketUrl = () => WS_URL;

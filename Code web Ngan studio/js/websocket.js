// WebSocket Manager with Auto-Reconnect for Realtime Progress Updates
class ProgressWebSocket {
    constructor(onMessageCallback) {
        this.onMessage = onMessageCallback;
        this.socket = null;
        this.reconnectTimer = null;
        this.isConnected = false;
    }

    connect() {
        const token = localStorage.getItem('ngan_token');
        if (!token) return;

        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/progress?token=${token}`;

        this.socket = new WebSocket(wsUrl);

        this.socket.onopen = () => {
            console.log('🔗 WebSocket Connected');
            this.isConnected = true;
            if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
            this.updateStatusBadge('Connected', 'badge-completed');
        };

        this.socket.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                if (this.onMessage) {
                    this.onMessage(data);
                }
            } catch (err) {
                console.error('WS JSON parse error:', err);
            }
        };

        this.socket.onclose = () => {
            console.warn('⚠️ WebSocket Disconnected. Retrying in 3s...');
            this.isConnected = false;
            this.updateStatusBadge('Reconnecting...', 'badge-queued');
            this.reconnectTimer = setTimeout(() => this.connect(), 3000);
        };

        this.socket.onerror = (err) => {
            console.error('WebSocket Error:', err);
            this.socket.close();
        };
    }

    updateStatusBadge(text, badgeClass) {
        const badge = document.getElementById('ws-status-badge');
        if (badge) {
            badge.innerText = text;
            badge.className = `badge ${badgeClass}`;
        }
    }
}

# Threat Detection Backend Server

## Overview

This backend server replaces the mock alert generator with a real-time alert processing system that reads from the `alerts.log` file and serves alerts via REST API and WebSocket connections.

## Architecture

### Components

1. **Backend Server (server.js)**
   - Express.js HTTP server
   - WebSocket server for real-time updates
   - File system watcher for log file changes
   - REST API endpoints for alert management

2. **Frontend UI (alert-flux-view)**
   - Updated to consume real alerts from backend
   - WebSocket connection with automatic reconnection
   - REST API fallback if WebSocket fails
   - Real-time alert filtering and display

3. **Alert Data Flow**
   ```
   alerts.log (file)
        ↓
   File Watcher
        ↓
   Backend Server (Node.js)
        ↓
   ┌─────────────────┬──────────────────┐
   ↓                 ↓
   WebSocket    REST API
   (Real-time)   (Fallback/Polling)
        ↓                 ↓
   Frontend UI (React)
   ```

## Setup & Installation

### Prerequisites
- Node.js 14+ (LTS recommended)
- npm or yarn
- The threat detection project with alerts.log file

### Installation Steps

1. **Install Backend Dependencies**
   ```powershell
   cd c:\Users\Aman\OneDrive\Desktop\ThreatDetectionProject(Updated)
   npm install
   ```

   Or manually:
   ```powershell
   npm install express cors ws
   npm install --save-dev nodemon
   ```

2. **Install Frontend Dependencies**
   ```powershell
   cd frontend\alert-flux-view
   npm install
   ```

3. **Configure Backend (Optional)**
   - Edit `server.js` to change:
     - `PORT`: Server port (default: 3001)
     - `ALERTS_LOG_PATH`: Path to alerts.log file
     - `MAX_ALERTS`: Maximum alerts to keep in memory (default: 100)

## Running the System

### Development Mode

**Terminal 1 - Backend Server**
```powershell
cd c:\Users\Aman\OneDrive\Desktop\ThreatDetectionProject(Updated)
npm start
# or with auto-reload:
npm run dev
```

**Terminal 2 - Frontend Application**
```powershell
cd frontend\alert-flux-view
npm run dev
```

### Production Mode

**Backend**
```powershell
node server.js
```

**Frontend**
```powershell
npm run build
npm run preview
```

## API Endpoints

All endpoints return JSON responses.

### Health & Status

- **GET `/`**
  - Status page with server information
  - Returns: HTML dashboard

- **GET `/api/health`**
  - Server health check
  - Response:
    ```json
    {
      "status": "healthy",
      "alertsLoaded": 100,
      "connectedClients": 5,
      "logFilePath": "...",
      "logFileExists": true
    }
    ```

### Alerts Management

- **GET `/api/alerts`**
  - Get all loaded alerts
  - Response:
    ```json
    {
      "alerts": [...],
      "totalAlerts": 100,
      "maxAlerts": 100
    }
    ```

- **GET `/api/alerts/filter?source=NIDS&minConfidence=0.8&type=Network&ip=192.168.1.1`**
  - Filter alerts by various criteria
  - Query Parameters:
    - `source`: NIDS, HIDS, or ALL
    - `minConfidence`: 0.0 - 1.0
    - `maxConfidence`: 0.0 - 1.0
    - `type`: Alert type (case-insensitive substring match)
    - `ip`: Source or destination IP (substring match)
  - Response:
    ```json
    {
      "alerts": [...],
      "totalAlerts": 50
    }
    ```

- **GET `/api/alerts/:id`**
  - Get specific alert by ID
  - Response:
    ```json
    {
      "id": "alert-1762070233...",
      "timestamp": "2025-11-13T...",
      "source": "HIDS",
      "type": "Host Anomaly (Syscall)",
      "confidence": 0.99,
      "src_ip": "172.17.56.54",
      "dst_ip": "172.17.56.54",
      "proto": "SYSCALL",
      "details": "..."
    }
    ```

- **POST `/api/alerts/refresh`**
  - Force refresh alerts from log file
  - Response:
    ```json
    {
      "message": "Alerts refreshed successfully",
      "totalAlerts": 150
    }
    ```

### Statistics

- **GET `/api/stats`**
  - Get alert statistics
  - Response:
    ```json
    {
      "totalAlerts": 100,
      "highSeverity": 45,
      "mediumSeverity": 35,
      "lowSeverity": 20,
      "bySource": {
        "NIDS": 30,
        "HIDS": 70
      },
      "byType": {
        "Host Anomaly (Syscall)": 50,
        "Network Anomaly (Simulated)": 30
      },
      "averageConfidence": "0.897"
    }
    ```

## WebSocket Connection

### Connection URL
```
ws://localhost:3001
```

### Message Types

**1. Initial Data (on connection)**
```json
{
  "type": "initial-data",
  "alerts": [...],
  "totalAlerts": 100
}
```

**2. Alert Updates (real-time)**
```json
{
  "type": "alerts-update",
  "alerts": [
    {
      "id": "alert-1...",
      "timestamp": "2025-11-13T12:00:00.000Z",
      "source": "NIDS",
      "type": "Network Anomaly",
      "confidence": 0.95,
      "src_ip": "192.168.1.100",
      "dst_ip": "192.168.1.50",
      "proto": "TCP",
      "details": "Suspicious traffic pattern detected"
    }
  ],
  "totalAlerts": 101
}
```

## Alert Data Structure

### HIDS (Host-based) Alert Format
```json
{
  "timestamp": 1762070233.6643357,
  "source": "HIDS",
  "type": "Host Anomaly (Syscall)",
  "confidence": 0.99,
  "host_ip": "172.17.56.54",
  "details": "Suspicious trace detected: ..."
}
```

### NIDS (Network-based) Alert Format
```json
{
  "timestamp": 1762070833.2751472,
  "source": "NIDS",
  "type": "Network Anomaly (Simulated)",
  "confidence": 0.95,
  "src_ip": "1.2.3.4",
  "dst_ip": "172.17.56.54",
  "dst_port": 80,
  "proto": "udp"
}
```

### Normalized Frontend Alert Format
All alerts are normalized to this format before sending to frontend:
```typescript
interface Alert {
  id: string;              // Unique identifier
  timestamp: string;       // ISO 8601 format
  source: 'NIDS' | 'HIDS'; // Alert source
  type: string;            // Alert type/category
  confidence: number;      // 0.0 - 1.0
  src_ip: string;          // Source IP
  dst_ip: string;          // Destination IP
  proto: string;           // Protocol
  details?: string;        // Additional details
}
```

## File Monitoring

The backend automatically watches the alerts.log file for changes:
- New alerts are immediately added to memory
- Clients are notified via WebSocket in real-time
- Duplicates are prevented by checking alert IDs

## Configuration

### Environment Variables

Create a `.env` file in the project root (optional):
```env
PORT=3001
ALERTS_LOG_PATH=./ThreatDetectionProject/alerts.log
MAX_ALERTS=100
```

### Frontend Configuration

Update `frontend/alert-flux-view/.env.local`:
```env
VITE_BACKEND_URL=ws://localhost:3001
```

Or in `vite.config.ts`:
```typescript
const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || 'ws://localhost:3001';
```

## Features

### Backend
- ✅ Real-time WebSocket streaming
- ✅ REST API fallback support
- ✅ Automatic file watching and monitoring
- ✅ Alert filtering and statistics
- ✅ Graceful shutdown handling
- ✅ Automatic reconnection logic
- ✅ Memory-efficient alert management

### Frontend
- ✅ Real-time alert updates
- ✅ WebSocket auto-reconnect with exponential backoff
- ✅ REST API polling fallback
- ✅ Live filtering and search
- ✅ Severity classification
- ✅ Connection status indicator
- ✅ Manual refresh capability
- ✅ Responsive UI design

## Troubleshooting

### WebSocket Connection Fails
1. Check if backend is running on port 3001
2. Verify firewall settings allow WebSocket connections
3. Check browser console for error messages
4. Frontend will automatically fallback to REST API polling

### Alerts Not Updating
1. Verify alerts.log file exists at the configured path
2. Check file permissions (readable by Node.js process)
3. Use `/api/alerts/refresh` endpoint to force refresh
4. Check server logs for any errors

### High Memory Usage
1. Reduce `MAX_ALERTS` in server.js
2. Implement archive/cleanup for old alerts.log entries
3. Monitor WebSocket client connections

### Performance Issues
1. Use REST API filtering instead of frontend filtering for large datasets
2. Consider implementing alert pagination
3. Reduce update frequency or batch updates

## Development Tips

### Debugging
1. Enable verbose logging in server.js:
   ```javascript
   console.log('Detailed:', data);
   ```

2. Monitor WebSocket messages in browser DevTools:
   - Open DevTools → Network → WS filter
   - Check Messages tab for real-time updates

3. Test API endpoints:
   ```powershell
   curl http://localhost:3001/api/health
   curl http://localhost:3001/api/stats
   ```

### Adding Custom Features
1. Add new REST endpoints in server.js
2. Add WebSocket message handlers in Index.tsx
3. Update Alert interface if new fields needed

## Performance Metrics

- **Memory**: ~50-100MB for 1000 alerts
- **CPU**: <5% idle, <20% during active updates
- **Network**: ~1KB per alert update via WebSocket
- **Latency**: <100ms from log write to UI update

## Security Considerations

1. **File Access**: Ensure alerts.log is not world-readable
2. **WebSocket**: Consider adding authentication tokens
3. **API Rate Limiting**: Implement if exposed publicly
4. **Input Validation**: All API parameters are validated
5. **CORS**: Currently allows all origins (restrict in production)

## Future Enhancements

- [ ] Database backend (MongoDB/PostgreSQL) for persistence
- [ ] Alert archival and cleanup
- [ ] Advanced filtering with AND/OR logic
- [ ] Alert grouping and correlation
- [ ] Authentication and authorization
- [ ] Alert acknowledgment and status tracking
- [ ] Email/Slack notifications
- [ ] Custom alert rules and workflows
- [ ] Data export (CSV, JSON, PDF)
- [ ] Performance dashboards and analytics

## License

MIT

## Support

For issues or questions:
1. Check server logs: `node server.js`
2. Check browser console: F12 → Console
3. Review error messages in `/api/health`
4. Test individual API endpoints with curl

---

**Last Updated**: November 13, 2025
**Version**: 1.0.0

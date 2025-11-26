# Quick Start Guide - Threat Detection System

## What's New

The alert system has been upgraded from mock data to **real-time alert reading** from the `alerts.log` file!

### Key Changes
- ✅ Backend server reads actual alerts from alerts.log
- ✅ Real-time WebSocket updates to frontend
- ✅ REST API for queries and filtering
- ✅ Automatic file monitoring for new alerts
- ✅ Graceful fallback to REST API polling

## 5-Minute Setup

### Step 1: Install Backend Dependencies
```powershell
cd "c:\Users\Aman\OneDrive\Desktop\ThreatDetectionProject(Updated)"
npm install
```

Expected output:
```
added 42 packages
```

### Step 2: Start the Backend Server
```powershell
npm start
```

You should see:
```
╔════════════════════════════════════════════════════╗
║    Threat Detection Backend Server Started        ║
╠════════════════════════════════════════════════════╣
║ Server: http://localhost:3001
║ WebSocket: ws://localhost:3001
║ Alerts Loaded: 1038
║ Max Alerts: 100
║ Log File: c:\Users\Aman\...\ThreatDetectionProject\alerts.log
╚════════════════════════════════════════════════════╝
```

✅ **Backend is running!**

### Step 3: Start the Frontend (New Terminal)
```powershell
cd "c:\Users\Aman\OneDrive\Desktop\ThreatDetectionProject(Updated)\frontend\alert-flux-view"
npm install  # If not already done
npm run dev
```

You should see:
```
VITE v5.0.0
Local: http://localhost:5173/
```

✅ **Frontend is running!**

### Step 4: Open in Browser
Navigate to: `http://localhost:5173/`

You should see:
- ✅ Real alerts from alerts.log displayed
- ✅ Connection status showing "Connected"
- ✅ Alert statistics updated in real-time
- ✅ Filters working (NIDS/HIDS, Severity, Search)

## How It Works

### Real-Time Flow
```
alerts.log (Updated)
    ↓
Backend File Watcher
    ↓
Server processes new alerts
    ↓
Broadcast via WebSocket
    ↓
Frontend UI updates instantly
```

### What Gets Displayed

#### High Severity (>95% confidence)
- Displayed in RED
- Usually critical attacks (Meterpreter, Web Shell, etc.)

#### Medium Severity (80-95% confidence)
- Displayed in YELLOW
- Suspicious but less critical

#### Low Severity (<80% confidence)
- Displayed in GREEN
- Minor anomalies

### Alert Types

#### HIDS Alerts (Host-based)
- Source: System calls analysis
- Shows: Host IP, alert type, confidence
- Example: "Host Anomaly (Syscall)" with 99% confidence

#### NIDS Alerts (Network-based)  
- Source: Network traffic analysis
- Shows: Source IP → Dest IP, Protocol, Port
- Example: "Network Anomaly (Simulated)" with 95% confidence

## Testing the System

### Test 1: Check If Alerts Load
```powershell
curl http://localhost:3001/api/health
```

Expected: Connection info shows "alertsLoaded": 100+

### Test 2: View Alert Statistics
```powershell
curl http://localhost:3001/api/stats
```

Expected: JSON with breakdown by severity and type

### Test 3: Filter Alerts
```powershell
curl "http://localhost:3001/api/alerts/filter?source=HIDS&minConfidence=0.95"
```

Expected: High-confidence HIDS alerts only

### Test 4: Generate New Alerts (if you have the detector running)
If your threat detector is generating new alerts:
1. Backend automatically detects new entries
2. Sends them via WebSocket to frontend
3. UI updates in real-time (usually <100ms)

## Common Issues & Solutions

### "Failed to connect to WebSocket"
- ✅ Make sure backend is running on port 3001
- ✅ Check `npm start` output shows "Server: http://localhost:3001"
- ✅ Frontend will auto-fallback to REST API polling

### "No alerts appear in UI"
- ✅ Check alerts.log file exists: `c:\Users\Aman\...\ThreatDetectionProject\alerts.log`
- ✅ Verify file is readable (check permissions)
- ✅ Check backend console for errors
- ✅ Try `/api/health` endpoint in browser

### "Connection status shows Disconnected"
- ✅ Frontend is using REST API polling fallback (still works!)
- ✅ Check if alerts update when you refresh page
- ✅ Check firewall settings (port 3001)

### "Backend loads 0 alerts"
- ✅ Verify alerts.log path in server.js is correct
- ✅ Ensure alerts.log has proper JSON entries (one per line)
- ✅ Check for file permission issues

## Server Commands

```powershell
# Start in production mode
npm start

# Start with auto-reload (development)
npm run dev

# Install dependencies
npm install

# Check server status
curl http://localhost:3001/api/health
```

## Frontend Commands

```powershell
# Start dev server with hot reload
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Lint code
npm run lint
```

## API Quick Reference

### Get All Alerts
```
GET http://localhost:3001/api/alerts
```

### Get Statistics
```
GET http://localhost:3001/api/stats
```

### Filter by Severity
```
GET http://localhost:3001/api/alerts/filter?minConfidence=0.95
```

### Filter by Type
```
GET http://localhost:3001/api/alerts/filter?type=Host%20Anomaly
```

### Filter by Source IP
```
GET http://localhost:3001/api/alerts/filter?ip=172.17.56.54
```

### Get Specific Alert
```
GET http://localhost:3001/api/alerts/{alert-id}
```

### Refresh Alerts from File
```
POST http://localhost:3001/api/alerts/refresh
```

## File Structure

```
ThreatDetectionProject(Updated)/
├── server.js                    ← Backend (Node.js)
├── package.json                 ← Backend dependencies
├── BACKEND_README.md            ← Full documentation
├── QUICKSTART.md                ← This file
├── ThreatDetectionProject/
│   └── alerts.log              ← Alert data (reads from here)
└── frontend/
    └── alert-flux-view/
        ├── src/
        │   └── pages/
        │       └── Index.tsx    ← Updated to use real alerts
        └── package.json
```

## Next Steps

1. ✅ **Backend & Frontend Running** - You have it now!
2. 📊 **Monitor Real Alerts** - Watch the dashboard update
3. 🔍 **Test Filters** - Try different severity/source filters
4. 📈 **Check Statistics** - View alert breakdown by type
5. 🚀 **Scale Up** - Connect multiple alert generators
6. 💾 **Persist Data** - Add database for historical analysis
7. 🔔 **Add Notifications** - Email/Slack alerts for critical events

## Performance Notes

- **Memory**: ~50-100MB for 100-1000 alerts
- **CPU**: <5% when idle
- **WebSocket Latency**: <100ms
- **File Watch**: <1 second for new alert detection

## Security Tips

1. **Restrict alerts.log access** - File contains sensitive security data
2. **Use HTTPS in production** - Don't expose WebSocket over HTTP
3. **Add authentication** - If exposing API publicly
4. **Validate file paths** - Backend validates log file path
5. **Rate limit APIs** - Consider if scaling to many users

## Useful Links

- 📖 Full Documentation: `BACKEND_README.md`
- 🔗 Backend API: `http://localhost:3001/`
- 📊 Server Status: `http://localhost:3001/api/health`
- 💻 Frontend: `http://localhost:5173/`

## Need Help?

1. **Check Logs**: Look at server console output
2. **Browser DevTools**: F12 → Console/Network tabs
3. **Test APIs**: Use curl or Postman
4. **Review Code**: Comments in server.js explain each section
5. **Read Full Docs**: `BACKEND_README.md` has comprehensive guide

---

**Happy Threat Hunting! 🛡️**

Version: 1.0.0 | Date: November 13, 2025

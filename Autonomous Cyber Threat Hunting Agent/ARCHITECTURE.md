# System Architecture & Component Interaction

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        ALERT DATA SOURCE                         │
│                     (alerts.log file)                            │
│                                                                   │
│  JSON Lines Format:                                              │
│  {"timestamp": ..., "source": "HIDS"/"NIDS", ...}               │
│  {"timestamp": ..., "source": "HIDS"/"NIDS", ...}               │
│  ... (1000+ alert entries)                                       │
└────────────────┬────────────────────────────────────────────────┘
                 │
                 │ File System Watcher
                 │ (detects changes)
                 ↓
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND SERVER (Node.js)                      │
│                       (server.js)                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  Alert Processing Pipeline                              │   │
│  ├─────────────────────────────────────────────────────────┤   │
│  │ 1. Read alerts.log                                       │   │
│  │ 2. Parse JSON entries                                    │   │
│  │ 3. Normalize alert format (HIDS/NIDS → common schema)   │   │
│  │ 4. Store in memory (max 100 alerts)                     │   │
│  │ 5. Detect new entries                                    │   │
│  │ 6. Broadcast to connected clients                       │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                   │
│  ┌──────────────┬──────────────┬──────────────────────────┐   │
│  │              │              │                          │   │
│  ↓              ↓              ↓                          ↓    │
│ HTTP          WebSocket      File System              Memory   │
│ Server        Server         Watcher                 Storage   │
│ (Express)     (ws)           (fs)                             │
│                                                                   │
└────────────────┬──────────────┬──────────────────────────────────┘
                 │              │
        ┌────────┘              └────────┐
        │                               │
        │ REST API                      │ WebSocket
        │ (Fallback/Polling)            │ (Real-time)
        │                               │
        ↓                               ↓
┌──────────────────────────────────────────────────────────────┐
│                    FRONTEND (React/Vite)                     │
│                  (alert-flux-view)                           │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  Index.tsx (Main Page Component)                    │   │
│  ├─────────────────────────────────────────────────────┤   │
│  │                                                       │   │
│  │  useEffect: Connect to WebSocket                     │   │
│  │    ├─ Try WebSocket connection                       │   │
│  │    ├─ 5s timeout → Fallback to REST API polling      │   │
│  │    └─ Auto-reconnect with exponential backoff        │   │
│  │                                                       │   │
│  │  State Management:                                   │   │
│  │    ├─ [alerts] - Received from backend              │   │
│  │    ├─ [isConnected] - WebSocket status              │   │
│  │    ├─ [sourceFilter] - NIDS/HIDS/ALL                │   │
│  │    ├─ [confidenceFilter] - HIGH/MEDIUM/LOW          │   │
│  │    └─ [searchQuery] - Text search                   │   │
│  │                                                       │   │
│  │  Event Handlers:                                     │   │
│  │    ├─ connectWebSocket() - Establish WS connection  │   │
│  │    ├─ fetchAlertsViaAPI() - HTTP fallback            │   │
│  │    └─ refreshAlerts() - Manual refresh button        │   │
│  │                                                       │   │
│  │  Data Flow:                                          │   │
│  │    Backend → setAlerts() → filteredAlerts →          │   │
│  │    AlertCard components → Rendered UI                │   │
│  │                                                       │   │
│  └─────────────────────────────────────────────────────┘   │
│                           │                                  │
│        ┌──────────────────┼──────────────────┐              │
│        │                  │                  │              │
│        ↓                  ↓                  ↓              │
│   ┌─────────┐    ┌──────────────┐   ┌─────────────┐       │
│   │ Header  │    │ Stats Bar    │   │ Filter Bar  │       │
│   │ (CYBER  │    │ (TOTAL,HIGH, │   │ (Source,    │       │
│   │ WATCH)  │    │ MEDIUM,LOW)  │   │ Severity,   │       │
│   │         │    │              │   │ Search)     │       │
│   └─────────┘    └──────────────┘   └─────────────┘       │
│        │                                  │                │
│        └──────────────────┬───────────────┘                │
│                           │                                │
│                           ↓                                │
│                  ┌─────────────────┐                       │
│                  │  Alerts List    │                       │
│                  │  (AlertCard     │                       │
│                  │   components)   │                       │
│                  │                 │                       │
│                  │ Each card shows:│                       │
│                  │ - Alert type    │                       │
│                  │ - Timestamp     │                       │
│                  │ - Source IP     │                       │
│                  │ - Dest IP       │                       │
│                  │ - Protocol      │                       │
│                  │ - Confidence    │                       │
│                  │ - Details       │                       │
│                  │                 │                       │
│                  │ Color coding:   │                       │
│                  │ - Red: High     │                       │
│                  │ - Yellow: Med   │                       │
│                  │ - Green: Low    │                       │
│                  └─────────────────┘                       │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Data Transformation Flow

### Alert Normalization Process

```
Raw Log Entry (alerts.log)
│
├─ HIDS Entry:
│  │
│  ├─ Input:
│  │  {"timestamp": 1762070233.6643357, "source": "HIDS",
│  │   "type": "Host Anomaly (Syscall)", "confidence": 0.99,
│  │   "host_ip": "172.17.56.54", "details": "..."}
│  │
│  ├─ Parsing:
│  │  ├─ timestamp: Unix → ISO 8601
│  │  ├─ source: "HIDS" (pass-through)
│  │  └─ confidence: 0.99 (pass-through)
│  │
│  ├─ Normalization (HIDS-specific):
│  │  ├─ src_ip: host_ip
│  │  ├─ dst_ip: host_ip
│  │  ├─ proto: "SYSCALL"
│  │  └─ details: from "details" field
│  │
│  └─ Output:
│     {
│       "id": "alert-1762070233...",
│       "timestamp": "2025-11-13T07:17:13.664Z",
│       "source": "HIDS",
│       "type": "Host Anomaly (Syscall)",
│       "confidence": 0.99,
│       "src_ip": "172.17.56.54",
│       "dst_ip": "172.17.56.54",
│       "proto": "SYSCALL",
│       "details": "..."
│     }
│
└─ NIDS Entry:
   │
   ├─ Input:
   │  {"timestamp": 1762070833.2751472, "source": "NIDS",
   │   "type": "Network Anomaly (Simulated)",
   │   "confidence": 0.95, "src_ip": "1.2.3.4",
   │   "dst_ip": "172.17.56.54", "dst_port": 80,
   │   "proto": "udp"}
   │
   ├─ Parsing:
   │  ├─ timestamp: Unix → ISO 8601
   │  ├─ source: "NIDS" (pass-through)
   │  └─ confidence: 0.95 (pass-through)
   │
   ├─ Normalization (NIDS-specific):
   │  ├─ src_ip: from "src_ip"
   │  ├─ dst_ip: from "dst_ip"
   │  ├─ proto: uppercase("udp") → "UDP"
   │  └─ details: "Port 80 traffic detected"
   │
   └─ Output:
      {
        "id": "alert-1762070833...",
        "timestamp": "2025-11-13T07:27:13.275Z",
        "source": "NIDS",
        "type": "Network Anomaly (Simulated)",
        "confidence": 0.95,
        "src_ip": "1.2.3.4",
        "dst_ip": "172.17.56.54",
        "proto": "UDP",
        "details": "Port 80 traffic detected"
      }
```

## Component Interaction Sequence

### 1. System Startup Sequence

```
User Starts Backend
    │
    ├─ npm start
    │
    ├─ Load Express & WebSocket libraries
    │
    ├─ Read alerts.log file
    │  └─ Parse all JSON entries
    │  └─ Normalize to Alert schema
    │  └─ Sort by timestamp (newest first)
    │  └─ Keep top 100 alerts
    │
    ├─ Start HTTP server on port 3001
    │
    ├─ Start WebSocket server on port 3001
    │
    ├─ Watch alerts.log for changes
    │
    └─ Ready for connections
         │
         └─ User navigates to http://localhost:5173/
            │
            └─ Frontend loads
               │
               ├─ Create WebSocket connection to ws://localhost:3001
               │
               ├─ On connection open:
               │  └─ Receive "initial-data" message
               │  └─ setAlerts() with 100 most recent alerts
               │  └─ Render AlertCard components
               │
               └─ UI shows alerts!
```

### 2. Real-Time Alert Update Sequence

```
New alert written to alerts.log
    │
    ├─ File watcher detects change
    │
    ├─ Backend reads new entry
    │
    ├─ Parse & normalize alert
    │
    ├─ Add to alerts array
    │
    ├─ Check all WebSocket connections
    │
    ├─ Send "alerts-update" message to each client
    │  └─ {type: "alerts-update", alerts: [newAlert], totalAlerts: 101}
    │
    └─ Each connected frontend receives message
       │
       ├─ onmessage handler triggered
       │
       ├─ Parse JSON data
       │
       ├─ setAlerts() prepends new alerts
       │  └─ [newAlert, ...previousAlerts].slice(0, 100)
       │
       ├─ React re-renders component
       │  └─ Maps alerts to AlertCard components
       │  └─ Applies CSS animations
       │
       └─ UI updates instantly (<100ms)
```

### 3. Filtering & Searching Flow

```
User sets filter or search query
    │
    └─ State update: setSourceFilter() / setSearchQuery()
       │
       └─ React component re-renders
          │
          └─ filteredAlerts = alerts.filter(...)
             │
             ├─ if (sourceFilter !== 'ALL') → check source
             ├─ if (confidenceFilter) → check confidence level
             ├─ if (searchQuery) → substring match on IPs/type/proto
             │
             └─ Return filtered subset
                │
                └─ Map filtered alerts to AlertCard components
                   │
                   └─ Render only matching alerts
```

### 4. REST API Fallback Flow (if WebSocket fails)

```
Frontend WebSocket connection timeout (5 seconds)
    │
    └─ connectWebSocket() fails to connect
       │
       └─ console.log "WebSocket timeout, using REST API"
          │
          └─ fetchAlertsViaAPI() executed
             │
             └─ fetch('http://localhost:3001/api/alerts')
                │
                ├─ Backend /api/alerts endpoint
                │  └─ Returns {alerts: [...], totalAlerts: 100}
                │
                └─ setAlerts() with response data
                   │
                   ├─ Render alerts
                   │
                   └─ Poll every 2 seconds for updates
                      │
                      └─ setInterval(() => fetchAlertsViaAPI(), 2000)
                         │
                         └─ Get latest alerts periodically
                            │
                            └─ UI stays current (refreshes every 2 sec)
```

## Memory Management

### Alert Storage Strategy

```
Maximum 100 alerts in memory at any time

┌─────────────────────────────────────────┐
│  alerts[] = [                           │
│    {id: "alert-99", ...},  ← Newest    │
│    {id: "alert-98", ...},              │
│    ...                                  │
│    {id: "alert-1", ...},   ← Oldest    │
│  ]                                      │
│  Length: 100                            │
└─────────────────────────────────────────┘
         │
         ├─ Total memory: ~50-100 MB
         │
         ├─ CPU usage: <5% idle, <20% updating
         │
         └─ On new alert:
            │
            ├─ [newAlert, ...alerts] creates new array
            │
            ├─ .slice(0, 100) removes oldest alerts
            │
            └─ Prevents memory bloat
```

## WebSocket Message Protocol

### Message Sequence Diagram

```
Client                                    Server
│                                         │
├─────── WebSocket Connect ───────────────>│
│                                         │
│                     <─── "initial-data" ───┤
│                     {type: "initial-data",  │
│                      alerts: [100 alerts],  │
│                      totalAlerts: 100}      │
│                                         │
│ (Time passes, user views alerts)        │
│                                         │
│ (New alert added to alerts.log)         │
│                                         │
│                                         ├─ File watcher triggers
│                                         │
│                                         ├─ Parse new alert
│                                         │
│                     <─ "alerts-update" ────┤
│                     {type: "alerts-update", │
│                      alerts: [newAlert],    │
│                      totalAlerts: 101}      │
│                                         │
│ Update UI with new alert                │
│ (re-render component)                   │
│                                         │
│ (Repeat for each new alert)             │
```

## Error Handling Paths

```
┌──────────────────────┐
│  Error Scenario 1:   │
│  WebSocket fails     │
├──────────────────────┤
│
└─ connectWebSocket() throws error
   │
   ├─ ws.onerror handler triggered
   │
   ├─ setIsConnected(false)
   │
   ├─ ws.onclose handler triggered
   │
   └─ Attempt reconnect with backoff
      │
      ├─ Attempt 1: wait 1s
      ├─ Attempt 2: wait 2s
      ├─ Attempt 3: wait 4s
      ├─ Attempt 4: wait 8s
      ├─ Attempt 5: wait 10s (max)
      │
      └─ After 5 attempts, give up
         │
         └─ Fall back to REST API polling


┌──────────────────────┐
│  Error Scenario 2:   │
│  Invalid JSON line   │
├──────────────────────┤
│
└─ Backend reads invalid JSON from alerts.log
   │
   ├─ try/catch in parseAndNormalizeAlert()
   │
   ├─ JSON.parse() throws error
   │
   ├─ catch handler logs error
   │
   └─ return null
      │
      └─ Alert is skipped (not stored)
         │
         └─ Processing continues for next line


┌──────────────────────┐
│  Error Scenario 3:   │
│  WebSocket send      │
│  fails               │
├──────────────────────┤
│
└─ Backend tries to send message to client
   │
   ├─ try/catch in broadcastAlerts()
   │
   ├─ if (ws.readyState === OPEN) → safe to send
   │
   ├─ ws.send() fails (e.g., connection lost)
   │
   ├─ catch handler logs error
   │
   ├─ clients.delete(ws)
   │
   └─ Continue sending to other clients
```

---

This architecture provides a robust, real-time threat detection system with graceful degradation and comprehensive error handling.

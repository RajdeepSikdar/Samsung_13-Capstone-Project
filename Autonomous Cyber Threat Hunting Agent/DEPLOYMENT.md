# Deployment & Configuration Guide

## Environment Setup

### Windows (Local Development)

#### Prerequisites Check
```powershell
# Check Node.js installation
node --version
# Should be v14 or higher

npm --version
# Should be v6 or higher
```

#### Installation Steps

**Step 1: Install Backend Dependencies**
```powershell
cd "c:\Users\Aman\OneDrive\Desktop\ThreatDetectionProject(Updated)"
npm install
```

**Step 2: Verify Installation**
```powershell
npm list
# Should show: express, cors, ws, nodemon
```

**Step 3: Start Server**
```powershell
npm start
```

**Expected Output:**
```
╔════════════════════════════════════════════════════╗
║    Threat Detection Backend Server Started        ║
╠════════════════════════════════════════════════════╣
║ Server: http://localhost:3001
║ WebSocket: ws://localhost:3001
║ Alerts Loaded: 1038
║ Max Alerts: 100
║ Log File: c:\Users\Aman\...\alerts.log
╚════════════════════════════════════════════════════╝
```

**Step 4: Install Frontend Dependencies (New Terminal)**
```powershell
cd "c:\Users\Aman\OneDrive\Desktop\ThreatDetectionProject(Updated)\frontend\alert-flux-view"
npm install
```

**Step 5: Start Frontend Dev Server**
```powershell
npm run dev
```

**Expected Output:**
```
VITE v5.0.0

  ➜  Local:   http://localhost:5173/
  ➜  press h to show help
```

---

## Configuration Files

### Backend Configuration (server.js)

**Key Configuration Lines:**
```javascript
// Line 16: Port
const PORT = process.env.PORT || 3001;

// Line 17: Path to alerts.log
const ALERTS_LOG_PATH = path.join(__dirname, 'ThreatDetectionProject', 'alerts.log');

// Line 18: Maximum alerts
const MAX_ALERTS = 100;
```

**To Change Configuration:**

1. **Change Port:**
   ```javascript
   const PORT = 3002;  // Change from 3001 to 3002
   ```
   - Also update frontend `BACKEND_URL` to match

2. **Change Alerts Log Path:**
   ```javascript
   const ALERTS_LOG_PATH = 'D:\\MyAlerts\\alerts.log';  // Custom path
   ```
   - Ensure path exists and is readable
   - Use forward slashes or double backslashes

3. **Change Max Alerts:**
   ```javascript
   const MAX_ALERTS = 500;  // Store more alerts
   ```
   - Increases memory usage
   - Slows down filtering
   - 100 is usually sufficient

---

## Frontend Configuration

### Vite Environment Variables

**Create `.env.local` in `frontend/alert-flux-view/`:**
```env
VITE_BACKEND_URL=ws://localhost:3001
```

**For Different Environments:**

- **Development (localhost):**
  ```env
  VITE_BACKEND_URL=ws://localhost:3001
  ```

- **Production (remote server):**
  ```env
  VITE_BACKEND_URL=wss://alert-server.example.com
  ```

- **Different Port:**
  ```env
  VITE_BACKEND_URL=ws://localhost:3002
  ```

### Update in Code (if no .env)

**File: `frontend/alert-flux-view/src/pages/Index.tsx`**
```javascript
// Line 9:
const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || 'ws://localhost:3001';

// Change default:
const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || 'ws://your-server:3001';
```

---

## Production Deployment

### Option 1: Docker Containerization

**Create `Dockerfile` in project root:**
```dockerfile
# Backend
FROM node:18-alpine

WORKDIR /app

COPY package.json .
RUN npm install --production

COPY server.js .
COPY ThreatDetectionProject/alerts.log ./ThreatDetectionProject/

EXPOSE 3001

CMD ["node", "server.js"]
```

**Build and Run:**
```bash
docker build -t threat-detection-backend .
docker run -d -p 3001:3001 -v /path/to/alerts.log:/app/ThreatDetectionProject/alerts.log threat-detection-backend
```

### Option 2: Systemd Service (Linux)

**Create `/etc/systemd/system/threat-detection.service`:**
```ini
[Unit]
Description=Threat Detection Backend
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/threat-detection
ExecStart=/usr/bin/node server.js
Restart=always
RestartSec=10

Environment="PORT=3001"
Environment="ALERTS_LOG_PATH=/var/log/threat-detection/alerts.log"

[Install]
WantedBy=multi-user.target
```

**Enable and Start:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable threat-detection
sudo systemctl start threat-detection
sudo systemctl status threat-detection
```

### Option 3: PM2 Process Manager

**Install PM2 Globally:**
```bash
npm install -g pm2
```

**Create `ecosystem.config.js`:**
```javascript
module.exports = {
  apps: [
    {
      name: 'threat-detection-backend',
      script: './server.js',
      instances: 1,
      exec_mode: 'cluster',
      env: {
        NODE_ENV: 'production',
        PORT: 3001,
      },
      error_file: './logs/err.log',
      out_file: './logs/out.log',
      log_file: './logs/combined.log',
      time_format: 'YYYY-MM-DD HH:mm:ss Z',
    },
  ],
};
```

**Start Service:**
```bash
pm2 start ecosystem.config.js
pm2 save
pm2 startup
```

---

## Nginx Reverse Proxy (for Production)

### Configuration

**File: `/etc/nginx/sites-available/threat-detection`:**
```nginx
upstream threat_backend {
    server localhost:3001;
}

server {
    listen 80;
    server_name alert-server.example.com;

    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name alert-server.example.com;

    # SSL Certificates
    ssl_certificate /etc/ssl/certs/alert-server.crt;
    ssl_certificate_key /etc/ssl/private/alert-server.key;

    # SSL Configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;

    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "SAMEORIGIN" always;

    # REST API Proxy
    location /api {
        proxy_pass http://threat_backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Rate limiting
        limit_req zone=api_limit burst=100 nodelay;
    }

    # WebSocket Proxy
    location / {
        proxy_pass http://threat_backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # WebSocket timeouts
        proxy_connect_timeout 7d;
        proxy_send_timeout 7d;
        proxy_read_timeout 7d;
    }
}

# Rate limiting
limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
```

**Enable Configuration:**
```bash
sudo ln -s /etc/nginx/sites-available/threat-detection /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

---

## Monitoring & Logging

### Backend Logging

**Current Setup:**
- Logs go to terminal stdout
- Automatic on startup
- Error messages for troubleshooting

**Add File Logging (Optional):**

**Create `logger.js`:**
```javascript
const fs = require('fs');
const path = require('path');

const logDir = path.join(__dirname, 'logs');
if (!fs.existsSync(logDir)) {
  fs.mkdirSync(logDir);
}

const logFile = path.join(logDir, `app-${Date.now()}.log`);
const stream = fs.createWriteStream(logFile, { flags: 'a' });

const log = (message) => {
  const timestamp = new Date().toISOString();
  const formatted = `[${timestamp}] ${message}\n`;
  console.log(formatted);
  stream.write(formatted);
};

module.exports = { log };
```

**Use in server.js:**
```javascript
const { log } = require('./logger');
log('Server started on port 3001');
```

### System Monitoring

**Check Memory Usage:**
```powershell
# Windows
Get-Process node | Select-Object Name, @{Name="Memory(MB)"; Expression={[math]::Round($_.WorkingSet/1MB)}}

# Linux
ps aux | grep node
```

**Check Port Usage:**
```powershell
# Windows
netstat -ano | findstr :3001

# Linux
lsof -i :3001
```

**Monitor WebSocket Connections:**
```javascript
// Add to server.js
wss.on('connection', (ws) => {
  console.log(`Client connected. Total: ${clients.size}`);
});

wss.on('close', (ws) => {
  console.log(`Client disconnected. Total: ${clients.size}`);
});
```

---

## Performance Tuning

### Memory Optimization

**Reduce Max Alerts:**
```javascript
const MAX_ALERTS = 50;  // Reduce from 100
```

**Archive Old Alerts:**
```javascript
async function archiveOldAlerts() {
  const sixHoursAgo = Date.now() - 6 * 60 * 60 * 1000;
  alerts = alerts.filter(a => new Date(a.timestamp) > sixHoursAgo);
}

// Run every hour
setInterval(archiveOldAlerts, 60 * 60 * 1000);
```

### CPU Optimization

**Batch WebSocket Updates:**
```javascript
const BATCH_SIZE = 10;
let updateBatch = [];

function queueUpdate(alert) {
  updateBatch.push(alert);
  if (updateBatch.length >= BATCH_SIZE) {
    broadcastAlerts(updateBatch);
    updateBatch = [];
  }
}

// Flush batch every 1 second
setInterval(() => {
  if (updateBatch.length > 0) {
    broadcastAlerts(updateBatch);
    updateBatch = [];
  }
}, 1000);
```

### Network Optimization

**Enable Compression:**
```javascript
const compression = require('compression');
app.use(compression());
```

**Add to package.json:**
```json
"dependencies": {
  "compression": "^1.7.4"
}
```

---

## Health Checks & Monitoring

### Liveness Check

```bash
# Check if server is running
curl -f http://localhost:3001/api/health || exit 1
```

### Readiness Check

```bash
# Check if alerts are loaded
curl -f http://localhost:3001/api/health | grep -q "alertsLoaded" || exit 1
```

### Metrics Endpoint (Optional)

**Add to server.js:**
```javascript
app.get('/metrics', (req, res) => {
  res.json({
    timestamp: new Date().toISOString(),
    alerts: alerts.length,
    connections: clients.size,
    uptime: process.uptime(),
    memory: process.memoryUsage(),
  });
});
```

---

## Troubleshooting Deployment

### Issue: Port Already in Use
```powershell
# Find process using port 3001
netstat -ano | findstr :3001

# Kill process (Windows)
taskkill /PID <PID> /F

# Change port in server.js
const PORT = 3002;
```

### Issue: Alert Log File Not Found
```powershell
# Verify path exists
Test-Path "c:\Users\Aman\...\ThreatDetectionProject\alerts.log"

# Check permissions
icacls "c:\Users\Aman\...\ThreatDetectionProject\alerts.log"
```

### Issue: WebSocket Connection Refused
```powershell
# Ensure backend is running
curl http://localhost:3001/api/health

# Check firewall rules
netsh advfirewall show allprofiles
```

### Issue: High Memory Usage
```powershell
# Reduce MAX_ALERTS in server.js
# Implement alert archival
# Check for memory leaks with node --inspect
```

---

## Backup & Recovery

### Backup Alerts Log

**Automated Daily Backup:**
```powershell
# Create backup script
$source = "c:\Users\Aman\...\ThreatDetectionProject\alerts.log"
$backup = "c:\backups\alerts_$(Get-Date -Format 'yyyy-MM-dd_HHmmss').log"
Copy-Item $source $backup

# Schedule with Task Scheduler
$trigger = New-ScheduledTaskTrigger -Daily -At 2:00AM
Register-ScheduledTask -TaskName "BackupAlerts" -Trigger $trigger -Action (New-ScheduledTaskAction -Execute "powershell.exe" -Argument $scriptPath)
```

---

## Security Checklist

- [ ] Change default port if exposed
- [ ] Use HTTPS/WSS in production
- [ ] Add authentication to API endpoints
- [ ] Implement rate limiting
- [ ] Validate all user inputs
- [ ] Restrict file permissions
- [ ] Use firewall rules
- [ ] Monitor for suspicious activity
- [ ] Keep Node.js updated
- [ ] Audit dependencies for CVEs

---

**Version**: 1.0.0 | **Date**: November 13, 2025

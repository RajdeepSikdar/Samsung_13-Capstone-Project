require('dotenv').config();
const express = require('express');
const cors = require('cors');
const http = require('http');
const WebSocket = require('ws');
const fs = require('fs');
const path = require('path');
const readline = require('readline');
const { GoogleGenerativeAI } = require('@google/generative-ai');

const app = express();
const server = http.createServer(app);
const wss = new WebSocket.Server({ server });

// Middleware
app.use(cors());
app.use(express.json());

// Configuration
const ALERTS_LOG_PATH = path.join(__dirname, 'ThreatDetectionProject', 'alerts.log');
const PORT = process.env.PORT || 3001;
const MAX_ALERTS = 100;

// Gemini Configuration
const GEMINI_API_KEY = process.env.GOOGLE_GENERATIVE_AI_API_KEY;
const GEMINI_MODEL = process.env.GEMINI_MODEL || 'gemini-pro';
const ANALYSIS_CACHE_TTL = parseInt(process.env.ANALYSIS_CACHE_TTL) || 3600; // 1 hour

// Initialize Gemini AI
let genAI = null;
if (GEMINI_API_KEY) {
  genAI = new GoogleGenerativeAI(GEMINI_API_KEY);
  console.log('✓ Gemini AI initialized');
} else {
  console.warn('⚠ GOOGLE_GENERATIVE_AI_API_KEY not set. AI analysis will be unavailable.');
}

// In-memory alerts storage
let alerts = [];
let readPosition = 0;

// WebSocket connections tracker
const clients = new Set();

// Analysis cache: Map<alertId, { response, timestamp }>
const analysisCache = new Map();

// Parse alert from JSON log entry and normalize fields
function parseAndNormalizeAlert(jsonLine, index) {
  try {
    const data = JSON.parse(jsonLine);
    
    // Convert timestamp to ISO string
    const timestamp = new Date(data.timestamp * 1000).toISOString();
    
    // Determine source type and create normalized alert
    let alert = {
      id: `alert-${Date.now()}-${index}`,
      timestamp,
      source: data.source || 'UNKNOWN',
      type: data.type || 'Unknown Alert',
      confidence: data.confidence || 0.5,
    };

    // Handle HIDS alerts (host-based)
    if (data.source === 'HIDS') {
      alert.src_ip = data.host_ip || '0.0.0.0';
      alert.dst_ip = data.host_ip || '0.0.0.0';
      alert.proto = 'SYSCALL';
      alert.details = data.details || 'Host anomaly detected';
    }
    // Handle NIDS alerts (network-based)
    else if (data.source === 'NIDS') {
      alert.src_ip = data.src_ip || '0.0.0.0';
      alert.dst_ip = data.dst_ip || '0.0.0.0';
      alert.proto = (data.proto || 'TCP').toUpperCase();
      alert.details = data.details || `Port ${data.dst_port || 'unknown'} traffic detected`;
    }
    // Fallback for unknown sources
    else {
      alert.src_ip = data.src_ip || data.host_ip || '0.0.0.0';
      alert.dst_ip = data.dst_ip || '0.0.0.0';
      alert.proto = data.proto || 'UNKNOWN';
      alert.details = data.details || 'Unknown alert';
    }

    return alert;
  } catch (error) {
    console.error('Error parsing alert:', error.message);
    return null;
  }
}

// Read alerts from log file
async function readAlertsFromLog() {
  try {
    if (!fs.existsSync(ALERTS_LOG_PATH)) {
      console.warn(`Alerts log file not found at ${ALERTS_LOG_PATH}`);
      return [];
    }

    const fileStream = fs.createReadStream(ALERTS_LOG_PATH);
    const rl = readline.createInterface({
      input: fileStream,
      crlfDelay: Infinity,
    });

    const newAlerts = [];
    let lineIndex = 0;

    for await (const line of rl) {
      if (line.trim()) {
        const alert = parseAndNormalizeAlert(line, lineIndex);
        if (alert) {
          newAlerts.push(alert);
        }
      }
      lineIndex++;
    }

    // Return alerts in reverse chronological order (newest first)
    return newAlerts.reverse().slice(0, MAX_ALERTS);
  } catch (error) {
    console.error('Error reading alerts log:', error);
    return [];
  }
}

// Initialize alerts on startup
async function initializeAlerts() {
  try {
    console.log('Loading alerts from log file...');
    alerts = await readAlertsFromLog();
    console.log(`Loaded ${alerts.length} alerts from log file`);
  } catch (error) {
    console.error('Error initializing alerts:', error);
  }
}

// Watch for new entries in the log file
function watchLogFile() {
  fs.watchFile(ALERTS_LOG_PATH, async (curr, prev) => {
    if (curr.mtime > prev.mtime) {
      console.log('Log file updated, checking for new alerts...');
      const newAlerts = await readAlertsFromLog();
      
      // Find new alerts
      const existingIds = new Set(alerts.map(a => a.id));
      const addedAlerts = newAlerts.filter(alert => !existingIds.has(alert.id));
      
      if (addedAlerts.length > 0) {
        // Add new alerts to the front
        alerts = [...addedAlerts, ...alerts].slice(0, MAX_ALERTS);
        
        // Broadcast to all connected clients
        broadcastAlerts(addedAlerts);
      }
    }
  });
}

// Broadcast alerts to all connected WebSocket clients
function broadcastAlerts(newAlerts) {
  const message = JSON.stringify({
    type: 'alerts-update',
    alerts: newAlerts,
    totalAlerts: alerts.length,
  });

  clients.forEach(client => {
    if (client.readyState === WebSocket.OPEN) {
      try {
        client.send(message);
      } catch (error) {
        console.error('Error broadcasting to client:', error);
      }
    }
  });
}

// WebSocket connection handler
wss.on('connection', (ws) => {
  console.log('New WebSocket client connected');
  clients.add(ws);

  // Send current alerts to newly connected client
  const initialMessage = JSON.stringify({
    type: 'initial-data',
    alerts: alerts,
    totalAlerts: alerts.length,
  });
  ws.send(initialMessage);

  ws.on('close', () => {
    console.log('WebSocket client disconnected');
    clients.delete(ws);
  });

  ws.on('error', (error) => {
    console.error('WebSocket error:', error);
    clients.delete(ws);
  });
});

// REST API Routes

// Get all alerts
app.get('/api/alerts', (req, res) => {
  res.json({
    alerts,
    totalAlerts: alerts.length,
    maxAlerts: MAX_ALERTS,
  });
});

// Get alerts with filters
app.get('/api/alerts/filter', (req, res) => {
  const { source, minConfidence, maxConfidence, type, ip } = req.query;

  let filtered = alerts;

  if (source && source !== 'ALL') {
    filtered = filtered.filter(a => a.source === source);
  }

  if (minConfidence) {
    filtered = filtered.filter(a => a.confidence >= parseFloat(minConfidence));
  }

  if (maxConfidence) {
    filtered = filtered.filter(a => a.confidence <= parseFloat(maxConfidence));
  }

  if (type) {
    filtered = filtered.filter(a => a.type.toLowerCase().includes(type.toLowerCase()));
  }

  if (ip) {
    filtered = filtered.filter(a => a.src_ip.includes(ip) || a.dst_ip.includes(ip));
  }

  res.json({
    alerts: filtered,
    totalAlerts: filtered.length,
  });
});

// Get alert statistics
app.get('/api/stats', (req, res) => {
  const highSeverity = alerts.filter(a => a.confidence > 0.95).length;
  const mediumSeverity = alerts.filter(a => a.confidence >= 0.8 && a.confidence <= 0.95).length;
  const lowSeverity = alerts.filter(a => a.confidence < 0.8).length;

  const nidsCount = alerts.filter(a => a.source === 'NIDS').length;
  const hidsCount = alerts.filter(a => a.source === 'HIDS').length;

  const alertTypes = {};
  alerts.forEach(a => {
    alertTypes[a.type] = (alertTypes[a.type] || 0) + 1;
  });

  res.json({
    totalAlerts: alerts.length,
    highSeverity,
    mediumSeverity,
    lowSeverity,
    bySource: {
      NIDS: nidsCount,
      HIDS: hidsCount,
    },
    byType: alertTypes,
    averageConfidence: alerts.length > 0 
      ? (alerts.reduce((sum, a) => sum + a.confidence, 0) / alerts.length).toFixed(3)
      : 0,
  });
});

// Get a specific alert
app.get('/api/alerts/:id', (req, res) => {
  const alert = alerts.find(a => a.id === req.params.id);
  
  if (!alert) {
    return res.status(404).json({ error: 'Alert not found' });
  }

  res.json(alert);
});

// Refresh alerts from log file
app.post('/api/alerts/refresh', async (req, res) => {
  try {
    const newAlerts = await readAlertsFromLog();
    alerts = newAlerts;
    res.json({
      message: 'Alerts refreshed successfully',
      totalAlerts: alerts.length,
    });
  } catch (error) {
    res.status(500).json({ error: 'Failed to refresh alerts', details: error.message });
  }
});

// Health check
app.get('/api/health', (req, res) => {
  res.json({
    status: 'healthy',
    alertsLoaded: alerts.length,
    connectedClients: clients.size,
    logFilePath: ALERTS_LOG_PATH,
    logFileExists: fs.existsSync(ALERTS_LOG_PATH),
  });
});

// Serve a simple status page
app.get('/', (req, res) => {
  res.send(`
    <!DOCTYPE html>
    <html>
    <head>
      <title>Threat Detection Backend</title>
      <style>
        body {
          font-family: monospace;
          background: #0a0e27;
          color: #00ff88;
          padding: 20px;
          margin: 0;
        }
        .container {
          max-width: 800px;
          margin: 0 auto;
          border: 2px solid #00ff88;
          padding: 20px;
          border-radius: 8px;
        }
        h1 { color: #00ffff; }
        h2 { color: #ff00ff; margin-top: 20px; }
        a {
          color: #00ff88;
          text-decoration: none;
        }
        a:hover { text-decoration: underline; }
        code {
          background: #1a1e3f;
          padding: 2px 6px;
          border-radius: 3px;
        }
      </style>
    </head>
    <body>
      <div class="container">
        <h1>🛡️ Threat Detection Backend Server</h1>
        <p>Status: <span style="color: #00ff00;">✓ Running</span></p>
        <p>Port: ${PORT}</p>
        <p>Alerts Loaded: ${alerts.length}</p>
        <p>Connected Clients: ${clients.size}</p>
        
        <h2>📡 API Endpoints</h2>
        <ul>
          <li><code>GET /api/health</code> - Server health check</li>
          <li><code>GET /api/alerts</code> - Get all alerts</li>
          <li><code>GET /api/alerts/filter</code> - Filter alerts (query params: source, minConfidence, maxConfidence, type, ip)</li>
          <li><code>GET /api/alerts/:id</code> - Get specific alert</li>
          <li><code>GET /api/stats</code> - Get alert statistics</li>
          <li><code>POST /api/alerts/refresh</code> - Refresh alerts from log file</li>
        </ul>
        
        <h2>🔌 WebSocket</h2>
        <p>Connect to: <code>ws://localhost:${PORT}</code></p>
        <p>Receive real-time alert updates as they are added to the log file</p>
        
        <h2>📊 Quick Links</h2>
        <ul>
          <li><a href="/api/health">Health Check</a></li>
          <li><a href="/api/alerts">View All Alerts</a></li>
          <li><a href="/api/stats">View Statistics</a></li>
        </ul>
      </div>
    </body>
    </html>
  `);
});

// Error handling middleware
app.use((err, req, res, next) => {
  console.error('Unhandled error:', err);
  res.status(500).json({
    error: 'Internal server error',
    message: err.message,
  });
});

// ==================== GEMINI AI ENDPOINTS ====================

// Build analysis prompt for Gemini
function buildAnalysisPrompt(alert) {
  return `
You are a cybersecurity threat analyst. You will analyze a security alert and provide a concise, high-level assessment **without repeating or revealing any exact input values** (such as IP addresses, protocols, ports, alert names, or any other raw fields from the alert).

**Alert Summary (for your understanding only):**
- Type: ${alert.type}
- Source: ${alert.source} (${alert.source === 'NIDS' ? 'Network-based IDS' : 'Host-based IDS'})
- Confidence Score: ${(alert.confidence * 100).toFixed(1)}%
- From IP: ${alert.src_ip}
- To IP: ${alert.dst_ip}
- Protocol: ${alert.proto}
- Details: ${alert.details || 'No additional details'}

**Your Task (Do NOT repeat or quote any of the above values):**
1. **Threat Assessment** – Provide a short severity rating (Critical/High/Medium/Low) based on the alert characteristics.
2. **Attack Type** – Describe the most likely category of attack or anomaly **in general terms only**.
3. **Risk Factors** – Summarize why the alert is risky, based on its behavioral patterns—not the specific values provided.
4. **Recommended Actions** – Give 3–5 clear, actionable defensive steps. Keep them generic and not tied to any specific IP/protocol.
5. **Reference** – Mention relevant standards (e.g., MITRE ATT&CK technique names) only if applicable.

**IMPORTANT RESTRICTIONS:**
- Do NOT include any exact IP addresses, ports, protocol names, timestamps, or strings directly taken from the alert.
- Do NOT restate the alert details in any form.
- Provide only generalized, high-level analysis and recommendations.`;
}


// Sanitize alert for safe transmission to Gemini
function sanitizeAlertForAI(alert) {
  return {
    ...alert,
    // Keep details but cap length
    details: alert.details ? alert.details.substring(0, 500) : 'N/A',
  };
}

// Check if cached analysis is still valid
function getCachedAnalysis(alertId) {
  if (!analysisCache.has(alertId)) return null;
  
  const cached = analysisCache.get(alertId);
  const ageSeconds = (Date.now() - cached.timestamp) / 1000;
  
  if (ageSeconds > ANALYSIS_CACHE_TTL) {
    analysisCache.delete(alertId);
    return null;
  }
  
  return cached.response;
}

// Analyze alert with Gemini
async function analyzeAlertWithGemini(alert) {
  if (!genAI) {
    throw new Error('Gemini API not configured. Set GOOGLE_GENERATIVE_AI_API_KEY in .env');
  }

  try {
    const model = genAI.getGenerativeModel({ model: GEMINI_MODEL });
    const prompt = buildAnalysisPrompt(alert);
    
    const result = await model.generateContent(prompt);
    const response = result.response;
    const text = response.text();
    
    return text;
  } catch (error) {
    console.error('Gemini API Error:', error.message);
    throw new Error(`Failed to analyze alert: ${error.message}`);
  }
}

// GET /api/alerts/:id/analyze - Analyze single alert
app.get('/api/alerts/:id/analyze', async (req, res) => {
  try {
    const { id } = req.params;
    
    // Check cache first
    const cached = getCachedAnalysis(id);
    if (cached) {
      return res.json({
        analysis: cached,
        cached: true,
        timestamp: new Date().toISOString(),
      });
    }

    // Find alert
    const alert = alerts.find(a => a.id === id);
    if (!alert) {
      return res.status(404).json({ error: 'Alert not found' });
    }

    // Analyze with Gemini
    const analysis = await analyzeAlertWithGemini(alert);

    // Cache the result
    analysisCache.set(id, {
      response: analysis,
      timestamp: Date.now(),
    });

    res.json({
      analysis,
      cached: false,
      timestamp: new Date().toISOString(),
      cacheExpiresIn: ANALYSIS_CACHE_TTL,
    });
  } catch (error) {
    console.error('Error analyzing alert:', error);
    res.status(500).json({
      error: 'Failed to analyze alert',
      message: error.message,
    });
  }
});

// POST /api/alerts/analyze-batch - Analyze multiple alerts together
app.post('/api/alerts/analyze-batch', async (req, res) => {
  try {
    const { alertIds, maxAlerts = 5 } = req.body;

    if (!Array.isArray(alertIds) || alertIds.length === 0) {
      return res.status(400).json({ error: 'alertIds must be a non-empty array' });
    }

    // Limit batch size
    const limitedIds = alertIds.slice(0, Math.min(maxAlerts, 10));
    const selectedAlerts = alerts.filter(a => limitedIds.includes(a.id));

    if (selectedAlerts.length === 0) {
      return res.status(404).json({ error: 'No matching alerts found' });
    }

    // Build batch prompt
    const alertsText = selectedAlerts
      .map((a, i) => `\nAlert ${i + 1}:\n- Type: ${a.type}\n- From: ${a.src_ip} → ${a.dst_ip}\n- Confidence: ${(a.confidence * 100).toFixed(1)}%\n- Details: ${a.details || 'N/A'}`)
      .join('\n');

    const batchPrompt = `Analyze these ${selectedAlerts.length} security alerts and identify:
1. **Common patterns** - Are these related or part of a coordinated attack?
2. **Overall threat level** - Aggregate assessment of the situation
3. **Correlation** - How do these alerts relate to each other?
4. **Unified response** - Single comprehensive remediation strategy

${alertsText}

Keep response concise and actionable.`;

    if (!genAI) {
      throw new Error('Gemini API not configured');
    }

    const model = genAI.getGenerativeModel({ model: GEMINI_MODEL });
    const result = await model.generateContent(batchPrompt);
    const analysis = result.response.text();

    res.json({
      analysis,
      alertCount: selectedAlerts.length,
      timestamp: new Date().toISOString(),
    });
  } catch (error) {
    console.error('Error in batch analysis:', error);
    res.status(500).json({
      error: 'Failed to analyze alerts',
      message: error.message,
    });
  }
});

// GET /api/cache/stats - Get cache statistics
app.get('/api/cache/stats', (req, res) => {
  const stats = {
    cacheSize: analysisCache.size,
    maxAlerts: MAX_ALERTS,
    cacheTTL: ANALYSIS_CACHE_TTL,
    geminiConfigured: !!genAI,
  };
  res.json(stats);
});

// DELETE /api/cache/clear - Clear analysis cache (admin endpoint)
app.delete('/api/cache/clear', (req, res) => {
  const clearedCount = analysisCache.size;
  analysisCache.clear();
  res.json({
    message: 'Cache cleared',
    clearedAnalyses: clearedCount,
  });
});

// Start server
async function startServer() {
  await initializeAlerts();
  watchLogFile();

  server.listen(PORT, () => {
    console.log(`
╔════════════════════════════════════════════════════╗
║    Threat Detection Backend Server Started        ║
╠════════════════════════════════════════════════════╣
║ Server: http://localhost:${PORT}
║ WebSocket: ws://localhost:${PORT}
║ Alerts Loaded: ${alerts.length}
║ Max Alerts: ${MAX_ALERTS}
║ Log File: ${ALERTS_LOG_PATH}
╚════════════════════════════════════════════════════╝
    `);
  });
}

// Handle graceful shutdown
process.on('SIGINT', () => {
  console.log('\nShutting down gracefully...');
  
  // Close all WebSocket connections
  wss.clients.forEach(client => {
    client.close();
  });
  
  server.close(() => {
    console.log('Server closed');
    process.exit(0);
  });
});

// Start the server
startServer();

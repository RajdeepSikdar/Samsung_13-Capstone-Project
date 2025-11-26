# manual_nids_alert.py

import json
import time
import os

ALERT_LOG_FILE = 'alerts.log'

# We MUST use the same IP as the HIDS simulator to trigger the correlation
# (Check your hids_simulator.py if you changed this)
YOUR_IP = '172.17.56.54' 

alert = {
    "timestamp": time.time(),
    "source": "NIDS",
    "type": "Network Anomaly (Simulated)", # Make it clear this is a test
    "confidence": 0.95,
    "src_ip": "1.2.3.4", # Fake attacker IP
    "dst_ip": YOUR_IP, # The target IP (our IP)
    "dst_port": 80,
    "proto": "udp"
}

try:
    with open(ALERT_LOG_FILE, 'a') as f:
        f.write(json.dumps(alert) + '\n')
    print(f"✅ Manually injected NIDS alert for IP {YOUR_IP} into {ALERT_LOG_FILE}.")
except Exception as e:
    print(f"❌ Error writing to alert log: {e}")
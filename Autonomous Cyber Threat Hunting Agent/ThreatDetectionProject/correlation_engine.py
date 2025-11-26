# correlation_engine.py (Corrected)

import time
import json
import os
from collections import defaultdict

ALERT_LOG_FILE = 'alerts.log'
CORRELATION_WINDOW_SEC = 60 # How many seconds to link alerts
CORRELATED_ALERTS = set() # To avoid re-alerting

def tail_log_file(filepath):
    """Generator function that yields new lines from a file."""
    try:
        filepath.seek(0, 2) # Go to the end of the file
        while True:
            line = filepath.readline()
            if not line:
                time.sleep(0.1)
                continue
            yield line
    except FileNotFoundError:
        print(f"Error: Log file '{filepath}' not found. Waiting for it to be created...")
        while not os.path.exists(filepath):
            time.sleep(2)
        # Re-open the file and try again
        log_file = open(filepath, 'r')
        yield from tail_log_file(log_file) # Use 'yield from' to restart the generator

def main():
    print("🚀 [Correlation Engine] Started. Monitoring for fused threats...")
    
    # This dictionary will store recent alerts, grouped by IP address
    # { '172.17.56.54': [ (timestamp, alert_json), ... ] }
    recent_alerts_by_ip = defaultdict(list)
    
    while not os.path.exists(ALERT_LOG_FILE):
        print(f"Waiting for '{ALERT_LOG_FILE}' to be created...")
        time.sleep(2)
        
    log_file = open(ALERT_LOG_FILE, 'r')
    log_lines = tail_log_file(log_file)
    
    for line in log_lines:
        try:
            alert = json.loads(line)
            now = alert['timestamp']
            
            # Get the IP to correlate on
            ip_to_track = None
            if alert['source'] == 'NIDS':
                ip_to_track = alert['dst_ip'] # Track the destination of the attack
            elif alert['source'] == 'HIDS':
                ip_to_track = alert['host_ip'] # Track the host that is compromised
            
            if not ip_to_track:
                continue
                
            # --- THIS IS THE FIX ---
            # 1. Add the new alert to memory *before* checking for correlations.
            current_alerts = recent_alerts_by_ip[ip_to_track]
            current_alerts.append((now, alert))
            
            # 2. Clean up old alerts from memory
            current_alerts = [(ts, al) for (ts, al) in current_alerts if (now - ts) < CORRELATION_WINDOW_SEC]
            
            # 3. Check for correlation with more robust logic
            found_hids = False
            found_nids = False
            nids_event_type = "N/A"
            hids_event_type = "N/A"
            
            for (ts, existing_alert) in current_alerts:
                if existing_alert['source'] == 'HIDS':
                    found_hids = True
                    hids_event_type = existing_alert.get('type', 'Host Anomaly')
                if existing_alert['source'] == 'NIDS':
                    found_nids = True
                    nids_event_type = existing_alert.get('type', 'Network Anomaly')

            # --- THE "AHA!" MOMENT ---
            if found_hids and found_nids:
                # Use the IP as the unique ID for correlation
                correlation_id = ip_to_track
                
                if correlation_id not in CORRELATED_ALERTS:
                    print("\n" + "="*60)
                    print(f"META-ALERT: FUSED THREAT DETECTED on {ip_to_track}")
                    print(f"  Reason: Host-based alert AND Network-based alert seen within {CORRELATION_WINDOW_SEC} seconds.")
                    print(f"  NIDS Event: {nids_event_type}")
                    print(f"  HIDS Event: {hids_event_type}")
                    print("="*60 + "\n")
                    CORRELATED_ALERTS.add(correlation_id) # Mark as alerted
            
            # 4. Save the cleaned, current list back to the dictionary
            recent_alerts_by_ip[ip_to_track] = current_alerts

        except Exception as e:
            # This will now print the *actual* error instead of just "Error parsing"
            print(f"\nError processing alert line: {e}\n")

if __name__ == "__main__":
    main()
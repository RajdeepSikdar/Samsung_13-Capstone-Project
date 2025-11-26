import time
import threading
import json
import os
from collections import defaultdict
import numpy as np
import pandas as pd
import torch
import joblib
from scapy.all import sniff, IP

MODEL_PATH = 'threat_detection_final_model.pth'
SCALER_PATH = 'data_scaler_final.gz'
TRAINING_COLUMNS_PATH = 'training_columns_final.txt'
ALERT_LOG_FILE = 'alerts.log'
YOUR_IP = '172.17.56.54'  # used as default dst_ip for correlation if injection doesn't include dst_ip
INJECTION_FILE = 'threat_to_inject.json'
DETECTION_THRESHOLD = 0.5

class FinalLSTMCNN(torch.nn.Module):
    def __init__(self, input_features):
        super(FinalLSTMCNN, self).__init__()
        self.conv1 = torch.nn.Conv1d(in_channels=input_features, out_channels=32, kernel_size=1)
        self.relu = torch.nn.ReLU()
        self.bn = torch.nn.BatchNorm1d(32)
        self.lstm = torch.nn.LSTM(input_size=32, hidden_size=64, num_layers=1, batch_first=True)
        self.dropout = torch.nn.Dropout(0.4447)
        self.fc1 = torch.nn.Linear(64, 16)
        self.fc2 = torch.nn.Linear(16, 1)
        self.sigmoid = torch.nn.Sigmoid()

    def forward(self, x):
        x = x.permute(0, 2, 1)
        x = self.relu(self.bn(self.conv1(x)))
        x = x.permute(0, 2, 1)
        x, _ = self.lstm(x)
        x = x[:, -1, :]
        x = self.dropout(x)
        x = self.relu(self.fc1(x))
        x = self.sigmoid(self.fc2(x))
        return x

model, scaler, device, TRAINING_COLUMNS = None, None, None, None
flow_lock = threading.Lock()
active_flows = defaultdict(dict)

def load_essentials():
    global model, scaler, device, TRAINING_COLUMNS
    try:
        with open(TRAINING_COLUMNS_PATH, 'r') as f:
            TRAINING_COLUMNS = [line.strip() for line in f]
        scaler = joblib.load(SCALER_PATH)
        n_features = len(TRAINING_COLUMNS)
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model = FinalLSTMCNN(n_features).to(device)
        model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
        model.eval()
        print("Model, scaler, and columns loaded successfully.")
    except Exception as e:
        print(f"❌ Error loading essential files: {e}")
        exit(1)

def write_nids_alert(confidence, src_ip=None, dst_ip=None, dst_port=None, proto=None):
    alert = {
        "timestamp": time.time(),
        "source": "NIDS",
        "type": "Network Anomaly (Model Detected)",
        "confidence": float(confidence),
        "src_ip": src_ip if src_ip else "0.0.0.0",
        "dst_ip": dst_ip if dst_ip else YOUR_IP,
        "dst_port": int(dst_port) if dst_port is not None else None,
        "proto": proto if proto else "-"
    }
    try:
        with open(ALERT_LOG_FILE, 'a', encoding='utf-8') as f:
            f.write(json.dumps(alert) + '\n')
        print(f"Wrote NIDS alert to {ALERT_LOG_FILE} (dst_ip={alert['dst_ip']}, confidence={alert['confidence']:.3f})")
    except Exception as e:
        print(f"❌ Failed to write NIDS alert: {e}")

def process_packet(packet):
    # heartbeat while sniffing
    print(".", end="", flush=True)
    # keep minimal packet handling here (injection-driven detection is primary)
    if IP not in packet:
        return
    with flow_lock:
        now = time.time()
        if packet[IP].src < packet[IP].dst:
            key = (packet[IP].src, packet[IP].dst, packet.proto)
        else:
            key = (packet[IP].dst, packet[IP].src, packet.proto)
        flow = active_flows[key]
        if not flow:
            flow['start_time'] = now
            flow['packets'] = []
        flow['last_time'] = now
        flow['packets'].append(packet)

def prediction_thread():
    # This thread watches for the injection JSON and runs model predictions.
    while True:
        time.sleep(2)
        try:
            if not os.path.exists(INJECTION_FILE):
                continue
            # read and remove injection file atomically
            with open(INJECTION_FILE, 'r', encoding='utf-8') as f:
                payload = json.load(f)
            try:
                os.remove(INJECTION_FILE)
            except Exception:
                pass

            # support either a single dict or a list of dicts
            if isinstance(payload, dict):
                records = [payload]
            elif isinstance(payload, list):
                records = payload
            else:
                print("❌ Unexpected injection format, expected dict or list")
                continue

            df = pd.DataFrame(records)
            df_encoded = pd.get_dummies(df)
            df_aligned = df_encoded.reindex(columns=TRAINING_COLUMNS).fillna(0)

            scaled_data = scaler.transform(df_aligned)
            data_tensor = torch.from_numpy(scaled_data.astype(np.float32)).unsqueeze(1).to(device)

            with torch.no_grad():
                predictions_probs = model(data_tensor).cpu().numpy().flatten()

            for i, prob in enumerate(predictions_probs):
                print(f"\nAnalysis of Injected Threat Complete. Confidence Score: {prob:.4f}")
                # determine IPs for alerting/correlation
                rec = records[i] if i < len(records) else {}
                src_ip = rec.get("src_ip") or rec.get("src") or None
                dst_ip = rec.get("dst_ip") or rec.get("dst") or None
                dst_port = rec.get("dst_port") or rec.get("dport") or None
                proto = rec.get("proto") or rec.get("protocol") or None

                if prob >= DETECTION_THRESHOLD:
                    print(f"🚨🚨🚨 GROUND TRUTH THREAT DETECTED! Confidence: {prob:.2f}")
                    # write a NIDS-style entry to alerts.log to trigger correlation with HIDS
                    write_nids_alert(prob, src_ip=src_ip, dst_ip=dst_ip, dst_port=dst_port, proto=proto)
        except Exception as e:
            print(f"\nError in prediction thread: {e}")

def main():
    load_essentials()
    threading.Thread(target=prediction_thread, daemon=True).start()
    print("Starting detection (listening for injection file). Press Ctrl+C to stop.")
    try:
        sniff(prn=process_packet, store=False, filter="ip")
    except Exception as e:
        print(f"\n❌ Sniffing error or insufficient privileges: {e}. You can still create {INJECTION_FILE} to trigger detection.")

if __name__ == "__main__":
    main()
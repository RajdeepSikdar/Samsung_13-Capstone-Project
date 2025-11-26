# real_time_detector.py

import time
import threading
from collections import defaultdict
import numpy as np
import pandas as pd
import torch
import joblib
from scapy.all import sniff, IP, TCP, UDP

# --- 1. LOAD THE TRAINED MODEL AND SCALER ---
MODEL_PATH = 'threat_detection_BEST_model.pth'
SCALER_PATH = 'data_scaler.gz'
TRAINING_COLUMNS_PATH = 'training_columns.txt'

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

# --- 2. GLOBAL VARIABLES AND DATA STRUCTURES ---
active_flows = defaultdict(dict)
model = None
scaler = None
device = None
TRAINING_COLUMNS = None
flow_lock = threading.Lock()

# --- 3. FEATURE EXTRACTION AND PREDICTION LOGIC ---

def load_essentials():
    global model, scaler, device, TRAINING_COLUMNS
    try:
        with open(TRAINING_COLUMNS_PATH, 'r') as f:
            TRAINING_COLUMNS = [line.strip() for line in f]
        scaler = joblib.load(SCALER_PATH)
        n_features = scaler.n_features_in_
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        model = FinalLSTMCNN(n_features).to(device)
        model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
        model.eval()
        print("✅ Model, scaler, and columns loaded successfully.")
    except FileNotFoundError as e:
        print(f"❌ Error loading essential files: {e}")
        exit(1)
    except Exception as e:
        print(f"An unexpected error occurred during loading: {e}")
        exit(1)

def get_flow_key(packet):
    if IP in packet:
        p_type = 'none'
        sport, dport = 0, 0
        if TCP in packet:
            p_type = 'tcp'
            sport, dport = packet[TCP].sport, packet[TCP].dport
        elif UDP in packet:
            p_type = 'udp'
            sport, dport = packet[UDP].sport, packet[UDP].dport
        
        if hasattr(packet[IP].payload, 'name'):
             p_type = packet[IP].payload.name.lower()

        if packet[IP].src < packet[IP].dst:
            return (packet[IP].src, sport, packet[IP].dst, dport, p_type)
        else:
            return (packet[IP].dst, dport, packet[IP].src, sport, p_type)
    return None

def process_packet(packet):
    flow_key = get_flow_key(packet)
    if not flow_key:
        return

    with flow_lock:
        now = time.time()
        flow = active_flows[flow_key]

        if not flow:
            flow['start_time'] = now
            flow['last_time'] = now
            flow['src'], flow['sport'], flow['dst'], flow['dport'], flow['proto'] = flow_key
            for col in TRAINING_COLUMNS: flow[col] = 0
            flow['spkts'], flow['dpkts'] = 0, 0
            flow['sbytes'], flow['dbytes'] = 0, 0

        flow['last_time'] = now
        packet_len = len(packet)

        if packet[IP].src == flow['src']:
            flow['spkts'] += 1
            flow['sbytes'] += packet_len
            if 'sttl' not in flow or flow['sttl'] == 0: flow['sttl'] = packet[IP].ttl
        else:
            flow['dpkts'] += 1
            flow['dbytes'] += packet_len
            if 'dttl' not in flow or flow['dttl'] == 0: flow['dttl'] = packet[IP].ttl

        flow['dur'] = flow['last_time'] - flow['start_time']
        total_packets = flow['spkts'] + flow['dpkts']
        if flow['dur'] > 0:
            flow['rate'] = total_packets / flow['dur']
            flow['sload'] = (flow['sbytes'] * 8) / flow['dur']
            flow['dload'] = (flow['dbytes'] * 8) / flow['dur']
        
        #################################################################
        ### THIS IS THE DEFINITIVE FIX FOR THE HYPHEN/UNDERSCORE BUG ###
        #################################################################
        # Clean the protocol name to match the training data format
        clean_proto = flow['proto'].replace('-', '_')
        # Construct the column name and set it only if it exists in our training columns
        proto_col_name = f'proto_{clean_proto}'
        if proto_col_name in TRAINING_COLUMNS:
            flow[proto_col_name] = 1
        #################################################################

def prediction_thread():
    while True:
        time.sleep(5)
        with flow_lock:
            if not active_flows: continue
            
            flow_keys = list(active_flows.keys())
            flow_list = [active_flows[key] for key in flow_keys]
            
            df = pd.DataFrame(flow_list)
            df_aligned = df.reindex(columns=TRAINING_COLUMNS).fillna(0)
            
            try:
                scaled_data = scaler.transform(df_aligned)
                data_tensor = torch.from_numpy(scaled_data.astype(np.float32)).unsqueeze(1).to(device)
            except Exception as e:
                print(f"Error during scaling or tensor conversion: {e}")
                continue

            with torch.no_grad():
                predictions_probs = model(data_tensor).cpu().numpy().flatten()

            for i, prob in enumerate(predictions_probs):
                if prob >= 0.9:
                    key = flow_keys[i]
                    print(f"🚨 CRITICAL Threat Detected! Confidence: {prob:.2f} | Flow: {key[0]}:{key[1]} <-> {key[2]}:{key[3]} ({key[4]})")
                elif prob >= 0.7:
                    key = flow_keys[i]
                    print(f"⚠️ HIGH Priority Threat! Confidence: {prob:.2f} | Flow: {key[0]}:{key[1]} <-> {key[2]}:{key[3]} ({key[4]})")
            
            now = time.time()
            inactive_flows = [key for key, flow in active_flows.items() if now - flow['last_time'] > 30]
            for key in inactive_flows:
                del active_flows[key]

# --- 4. MAIN EXECUTION ---
def main():
    load_essentials()
    pred_thread = threading.Thread(target=prediction_thread, daemon=True)
    pred_thread.start()
    
    print("🚀 Starting real-time network traffic analysis...")
    print("Press Ctrl+C to stop.")
    
    try:
        sniff(prn=process_packet, store=False, filter="ip")
    except PermissionError:
        print("\n❌ Permission Error: Please run this script with administrator/root privileges.")
    except KeyboardInterrupt:
        print("\n🛑 Stopping analysis.")

if __name__ == "__main__":
    main()
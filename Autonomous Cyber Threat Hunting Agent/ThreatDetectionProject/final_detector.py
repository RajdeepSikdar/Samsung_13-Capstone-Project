# # final_detector.py

# import time
# import threading
# from collections import defaultdict
# import numpy as np
# import pandas as pd
# import torch
# import joblib
# from scapy.all import sniff, IP, TCP, UDP

# # --- All the model and setup code is the same ---
# # ... (rest of the script is identical down to the main() function) ...

# MODEL_PATH = 'threat_detection_final_model.pth'
# SCALER_PATH = 'data_scaler_final.gz'
# TRAINING_COLUMNS_PATH = 'training_columns_final.txt'

# class FinalLSTMCNN(torch.nn.Module):
#     def __init__(self, input_features):
#         super(FinalLSTMCNN, self).__init__()
#         self.conv1 = torch.nn.Conv1d(in_channels=input_features, out_channels=32, kernel_size=1)
#         self.relu = torch.nn.ReLU()
#         self.bn = torch.nn.BatchNorm1d(32)
#         self.lstm = torch.nn.LSTM(input_size=32, hidden_size=64, num_layers=1, batch_first=True)
#         self.dropout = torch.nn.Dropout(0.4447)
#         self.fc1 = torch.nn.Linear(64, 16)
#         self.fc2 = torch.nn.Linear(16, 1)
#         self.sigmoid = torch.nn.Sigmoid()

#     def forward(self, x):
#         x = x.permute(0, 2, 1)
#         x = self.relu(self.bn(self.conv1(x)))
#         x = x.permute(0, 2, 1)
#         x, _ = self.lstm(x)
#         x = x[:, -1, :]
#         x = self.dropout(x)
#         x = self.relu(self.fc1(x))
#         x = self.sigmoid(self.fc2(x))
#         return x

# active_flows = defaultdict(dict)
# model, scaler, device, TRAINING_COLUMNS = None, None, None, None
# flow_lock = threading.Lock()

# def load_essentials():
#     global model, scaler, device, TRAINING_COLUMNS
#     try:
#         with open(TRAINING_COLUMNS_PATH, 'r') as f:
#             TRAINING_COLUMNS = [line.strip() for line in f]
#         scaler = joblib.load(SCALER_PATH)
#         n_features = len(TRAINING_COLUMNS)
#         device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
#         model = FinalLSTMCNN(n_features).to(device)
#         model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
#         model.eval()
#         print("✅ Model, scaler, and columns loaded successfully.")
#     except Exception as e:
#         print(f"❌ Error loading essential files: {e}")
#         exit(1)

# def process_packet(packet):
#     # --- CHANGE: Added heartbeat print statement ---
#     print(".", end="", flush=True) 
#     if IP not in packet: return
#     with flow_lock:
#         now = time.time()
#         if packet[IP].src < packet[IP].dst:
#             key = (packet[IP].src, packet[IP].dst, packet.proto)
#         else:
#             key = (packet[IP].dst, packet[IP].src, packet.proto)
#         flow = active_flows[key]
#         if not flow:
#             flow['start_time'] = now
#             flow['packets'] = []
#         flow['last_time'] = now
#         flow['packets'].append(packet)

# def prediction_thread():
#     # This function remains the same
#     while True:
#         time.sleep(5)
#         flows_to_process = []
#         with flow_lock:
#             for key, flow_data in list(active_flows.items()):
#                 if time.time() - flow_data['start_time'] > 2:
#                     flows_to_process.append(flow_data['packets'])
#                     del active_flows[key]

#         if not flows_to_process:
#             continue
        
#         flow_features_list = []
#         for packets in flows_to_process:
#             if not packets: continue
            
#             src_ip = packets[0][IP].src
#             features = {
#                 'dur': packets[-1].time - packets[0].time,
#                 'spkts': len([p for p in packets if p[IP].src == src_ip]),
#                 'dpkts': len([p for p in packets if p[IP].src != src_ip]),
#                 'sbytes': sum([len(p) for p in packets if p[IP].src == src_ip]),
#                 'dbytes': sum([len(p) for p in packets if p[IP].src != src_ip]),
#                 'proto': packets[0][IP].payload.name,
#                 'state': 'FIN',
#                 'service': '-'
#             }
#             if features['dur'] > 0: features['rate'] = len(packets) / features['dur']
#             else: features['rate'] = 0
#             flow_features_list.append(features)

#         if not flow_features_list: continue

#         try:
#             df = pd.DataFrame(flow_features_list)
#             df_encoded = pd.get_dummies(df)
#             df_aligned = df_encoded.reindex(columns=TRAINING_COLUMNS).fillna(0)

#             scaled_data = scaler.transform(df_aligned)
#             data_tensor = torch.from_numpy(scaled_data.astype(np.float32)).unsqueeze(1).to(device)
            
#             with torch.no_grad():
#                 predictions_probs = model(data_tensor).cpu().numpy().flatten()

#             for i, prob in enumerate(predictions_probs):
#                 if prob >= 0.7:
#                     flow_info = flows_to_process[i][0]
#                     print(f"\n🚨 THREAT DETECTED! Confidence: {prob:.2f} | Flow: {flow_info[IP].src} <-> {flow_info[IP].dst} | Protocol: {flow_info[IP].payload.name}")

#         except Exception as e:
#             print(f"\nError during prediction: {e}")

# def main():
#     load_essentials()
#     threading.Thread(target=prediction_thread, daemon=True).start()
#     print("🚀 Starting real-time network traffic analysis...")
#     print("Press Ctrl+C to stop.")
#     try:
#         # --- CHANGE: Explicitly define the interface to sniff on ---
#         # We know from your ipconfig that your active interface is named "Wi-Fi"
#         sniff(prn=process_packet, store=False, filter="ip", iface="Wi-Fi")
#     except Exception as e:
#         print(f"\n❌ An error occurred: {e}. Please ensure Npcap is installed and you are running as administrator.")

# if __name__ == "__main__":
#     main()









# # final_detector.py

# import time
# import threading
# from collections import defaultdict
# import numpy as np
# import pandas as pd
# import torch
# import joblib
# from scapy.all import sniff, IP, TCP, UDP

# # --- 1. LOAD THE TRAINED MODEL AND SCALER ---
# MODEL_PATH = 'threat_detection_final_model.pth'
# SCALER_PATH = 'data_scaler_final.gz'
# TRAINING_COLUMNS_PATH = 'training_columns_final.txt'

# # --- 2. MODEL DEFINITION (No changes) ---
# class FinalLSTMCNN(torch.nn.Module):
#     def __init__(self, input_features):
#         super(FinalLSTMCNN, self).__init__()
#         self.conv1 = torch.nn.Conv1d(in_channels=input_features, out_channels=32, kernel_size=1)
#         self.relu = torch.nn.ReLU()
#         self.bn = torch.nn.BatchNorm1d(32)
#         self.lstm = torch.nn.LSTM(input_size=32, hidden_size=64, num_layers=1, batch_first=True)
#         self.dropout = torch.nn.Dropout(0.4447)
#         self.fc1 = torch.nn.Linear(64, 16)
#         self.fc2 = torch.nn.Linear(16, 1)
#         self.sigmoid = torch.nn.Sigmoid()

#     def forward(self, x):
#         x = x.permute(0, 2, 1)
#         x = self.relu(self.bn(self.conv1(x)))
#         x = x.permute(0, 2, 1)
#         x, _ = self.lstm(x)
#         x = x[:, -1, :]
#         x = self.dropout(x)
#         x = self.relu(self.fc1(x))
#         x = self.sigmoid(self.fc2(x))
#         return x

# # --- 3. GLOBAL VARIABLES AND SETUP (No changes) ---
# active_flows = defaultdict(dict)
# model, scaler, device, TRAINING_COLUMNS = None, None, None, None
# flow_lock = threading.Lock()

# def load_essentials():
#     global model, scaler, device, TRAINING_COLUMNS
#     try:
#         with open(TRAINING_COLUMNS_PATH, 'r') as f:
#             TRAINING_COLUMNS = [line.strip() for line in f]
#         scaler = joblib.load(SCALER_PATH)
#         n_features = len(TRAINING_COLUMNS)
#         device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
#         model = FinalLSTMCNN(n_features).to(device)
#         model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
#         model.eval()
#         print("✅ Model, scaler, and columns loaded successfully.")
#     except Exception as e:
#         print(f"❌ Error loading essential files: {e}")
#         exit(1)

# def process_packet(packet):
#     print(".", end="", flush=True) 
#     if IP not in packet: return
#     with flow_lock:
#         now = time.time()
#         if packet[IP].src < packet[IP].dst:
#             key = (packet[IP].src, packet[IP].dst, packet.proto)
#         else:
#             key = (packet[IP].dst, packet[IP].src, packet.proto)
#         flow = active_flows[key]
#         if not flow:
#             flow['start_time'] = now
#             flow['packets'] = []
#         flow['last_time'] = now
#         flow['packets'].append(packet)

# def prediction_thread():
#     while True:
#         time.sleep(5)
#         flows_to_process = []
#         with flow_lock:
#             for key, flow_data in list(active_flows.items()):
#                 if time.time() - flow_data['start_time'] > 2:
#                     flows_to_process.append(flow_data['packets'])
#                     del active_flows[key]

#         if not flows_to_process:
#             continue
        
#         flow_features_list = []
#         for packets in flows_to_process:
#             if not packets: continue
            
#             src_ip = packets[0][IP].src
#             features = {
#                 'dur': packets[-1].time - packets[0].time,
#                 'spkts': len([p for p in packets if p[IP].src == src_ip]),
#                 'dpkts': len([p for p in packets if p[IP].src != src_ip]),
#                 'sbytes': sum([len(p) for p in packets if p[IP].src == src_ip]),
#                 'dbytes': sum([len(p) for p in packets if p[IP].src != src_ip]),
#                 'proto': packets[0][IP].payload.name,
#                 'state': 'FIN',
#                 'service': '-'
#             }
#             if features['dur'] > 0: features['rate'] = len(packets) / features['dur']
#             else: features['rate'] = 0
#             flow_features_list.append(features)

#         if not flow_features_list: continue

#         try:
#             df = pd.DataFrame(flow_features_list)
#             df_encoded = pd.get_dummies(df)
#             df_aligned = df_encoded.reindex(columns=TRAINING_COLUMNS).fillna(0)

#             scaled_data = scaler.transform(df_aligned)
#             data_tensor = torch.from_numpy(scaled_data.astype(np.float32)).unsqueeze(1).to(device)
            
#             with torch.no_grad():
#                 predictions_probs = model(data_tensor).cpu().numpy().flatten()
            
#             # --- CHANGES ARE HERE ---
#             # 1. Get the highest score from this batch
#             max_prob = np.max(predictions_probs) if len(predictions_probs) > 0 else 0
#             print(f"\n[Analysis Complete] Highest threat score in this window: {max_prob:.4f}")

#             # 2. Lower the alert threshold to be more sensitive
#             for i, prob in enumerate(predictions_probs):
#                 if prob >= 0.5: # Lowered threshold
#                     flow_info = flows_to_process[i][0]
#                     print(f"🚨 THREAT DETECTED! Confidence: {prob:.2f} | Flow: {flow_info[IP].src} <-> {flow_info[IP].dst} | Protocol: {flow_info[IP].payload.name}")

#         except Exception as e:
#             print(f"\nError during prediction: {e}")

# def main():
#     load_essentials()
#     threading.Thread(target=prediction_thread, daemon=True).start()
#     print("🚀 Starting real-time network traffic analysis...")
#     print("Press Ctrl+C to stop.")
#     try:
#         sniff(prn=process_packet, store=False, filter="ip", iface="Wi-Fi")
#     except Exception as e:
#         print(f"\n❌ An error occurred: {e}. Please ensure Npcap is installed and you are running as administrator.")

# if __name__ == "__main__":
#     main()





# final_detector.py

import time
import threading
from collections import defaultdict
import numpy as np
import pandas as pd
import torch
import joblib
import json
import os
from scapy.all import sniff, IP

# --- All Model Definition and Setup is the same ---
MODEL_PATH = 'threat_detection_final_model.pth'
SCALER_PATH = 'data_scaler_final.gz'
TRAINING_COLUMNS_PATH = 'training_columns_final.txt'
INJECTION_FILE_PATH = 'threat_to_inject.json'

class FinalLSTMCNN(torch.nn.Module):
    # ... (model class is identical to the last version)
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

active_flows = defaultdict(dict)
model, scaler, device, TRAINING_COLUMNS = None, None, None, None
flow_lock = threading.Lock()

def load_essentials():
    # ... (this function is identical to the last version)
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
        print("✅ Model, scaler, and columns loaded successfully.")
    except Exception as e:
        print(f"❌ Error loading essential files: {e}")
        exit(1)

def process_packet(packet):
    # The sniffer still runs, but we are focusing on the injection
    print(".", end="", flush=True) 

def prediction_thread():
    while True:
        time.sleep(2) # Check more frequently for the injected file
        
        if os.path.exists(INJECTION_FILE_PATH):
            print("\n-- Injected Threat File Detected! Analyzing... --")
            try:
                with open(INJECTION_FILE_PATH, 'r') as f:
                    threat_data = json.load(f)
                
                # Convert the single dictionary record into a DataFrame
                df = pd.DataFrame([threat_data])
                
                # --- The same robust preprocessing from the dashboard ---
                df_encoded = pd.get_dummies(df)
                df_aligned = df_encoded.reindex(columns=TRAINING_COLUMNS).fillna(0)
                
                scaled_data = scaler.transform(df_aligned)
                data_tensor = torch.from_numpy(scaled_data.astype(np.float32)).unsqueeze(1).to(device)
                
                with torch.no_grad():
                    prediction_prob = model(data_tensor).cpu().numpy().flatten()[0]

                print(f"✅ Analysis of Injected Threat Complete. Confidence Score: {prediction_prob:.4f}")
                if prediction_prob >= 0.5:
                    print(f"🚨🚨🚨 GROUND TRUTH THREAT DETECTED! (Attack Category: {threat_data.get('attack_cat', 'N/A')})")
                
                os.remove(INJECTION_FILE_PATH) # Clean up the file
                print("-- Waiting for next injection... --")

            except Exception as e:
                print(f"Error processing injected file: {e}")
                if os.path.exists(INJECTION_FILE_PATH):
                    os.remove(INJECTION_FILE_PATH)

def main():
    load_essentials()
    threading.Thread(target=prediction_thread, daemon=True).start()
    print("🚀 Starting real-time analysis engine (listening for injected threats)...")
    print("Press Ctrl+C to stop.")
    # We run sniff with a dummy function just to keep the script alive
    try:
        sniff(prn=lambda x: None, store=False, filter="ip", timeout=5)
        while True: time.sleep(1) # Keep main thread alive
    except Exception as e:
        print(f"\n🛑 Stopping analysis.")


if __name__ == "__main__":
    main()
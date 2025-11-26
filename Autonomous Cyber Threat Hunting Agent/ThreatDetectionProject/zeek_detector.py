# # zeek_detector.py (Hybrid Version for Testing)

# import time
# import threading
# import pandas as pd
# import torch
# import joblib
# import os
# import json
# import numpy as np # <-- THIS IS THE FIX

# # --- 1. SETUP AND MODEL DEFINITION ---
# MODEL_PATH = 'threat_detection_final_model.pth'
# SCALER_PATH = 'data_scaler_final.gz'
# TRAINING_COLUMNS_PATH = 'training_columns_final.txt'
# INJECTION_FILE_PATH = 'threat_to_inject.json'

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

# model, scaler, device, TRAINING_COLUMNS = None, None, None, None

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
        
# def analyze_dataframe(df):
#     """Takes a dataframe, preprocesses it, and prints a threat alert if detected."""
#     try:
#         df_encoded = pd.get_dummies(df)
#         df_aligned = df_encoded.reindex(columns=TRAINING_COLUMNS).fillna(0)
#         scaled_data = scaler.transform(df_aligned)
        
#         data_tensor = torch.from_numpy(scaled_data.astype(np.float32)).unsqueeze(1).to(device)
#         with torch.no_grad():
#             prediction_prob = model(data_tensor).cpu().numpy().flatten()[0]

#         print(f"\n✅ Analysis Complete. Confidence Score: {prediction_prob:.4f}")

#         # --- THIS IS THE FIX ---
#         # The script now generates its own labels based ONLY on the model's score.
#         # It no longer reads the 'attack_cat' field.
        
#         if prediction_prob >= 0.9: # Using the dashboard's "Critical" threshold
#             print(f"🚨🚨🚨 CRITICAL THREAT DETECTED! (Type: AI_MODEL_DETECTION)")
#         elif prediction_prob >= 0.7: # "High" threshold
#             print(f"⚠️ HIGH PRIORITY THREAT DETECTED! (Type: AI_MODEL_DETECTION)")
#         elif prediction_prob >= 0.5: # "Standard" threshold
#             print(f"⚪ STANDARD THREAT DETECTED! (Type: AI_MODEL_DETECTION)")
        
#         # If the score is below 0.5, it will now correctly print nothing.
        
#     except Exception as e:
#         print(f"\nError during analysis: {e}")


# def injection_listener():
#     """A thread that specifically listens for the injected threat file."""
#     while True:
#         if os.path.exists(INJECTION_FILE_PATH):
#             print("\n-- Injected Threat File Detected! Analyzing... --")
#             with open(INJECTION_FILE_PATH, 'r') as f:
#                 threat_data = json.load(f)
            
#             df = pd.DataFrame([threat_data])
#             analyze_dataframe(df)
            
#             os.remove(INJECTION_FILE_PATH)
#             print("-- Waiting for next injection... --")
#         time.sleep(1)

# def main():
#     load_essentials()
    
#     threading.Thread(target=injection_listener, daemon=True).start()
    
#     print("🚀 Starting analysis engine...")
#     print("Listening for injected threat files.")
#     print("Press Ctrl+C to stop.")
    
#     try:
#         while True:
#             time.sleep(1)
#     except KeyboardInterrupt:
#         print("\n🛑 Stopping analysis engine.")


# if __name__ == "__main__":
#     main()



# zeek_detector.py (v3 - Correlator-Ready)

import time
import pandas as pd
import torch
import torch.nn as nn
import joblib
import os
import numpy as np
import json # <-- Import JSON

# --- 1. SETUP (Paths are updated) ---
MODEL_PATH = 'threat_detection_final_model.pth' # Our NIDS Model
SCALER_PATH = 'data_scaler_final.gz'
TRAINING_COLUMNS_PATH = 'training_columns_final.txt'
ZEEK_LOG_FILE = r'C:\zeek-logs\conn.log'
ALERT_LOG_FILE = 'alerts.log' # <-- Our new central alert log

# --- 2. MODEL DEFINITION (Same as before) ---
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

# --- All helper functions (load_essentials, map_zeek, tail_log) are the same ---
# ... (paste the load_essentials, map_zeek_to_unsw, and tail_log_file functions here) ...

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
        print("✅ [NIDS Detector] Model, scaler, and columns loaded.")
    except Exception as e:
        print(f"❌ [NIDS Detector] Error loading essential files: {e}")
        exit(1)
        
def map_zeek_to_unsw(df):
    mapping = {
        'duration': 'dur', 'id.resp_p': 'dport', 'id.orig_p': 'sport', 'proto': 'proto',
        'service': 'service', 'conn_state': 'state', 'orig_pkts': 'spkts', 'resp_pkts': 'dpkts',
        'orig_ip_bytes': 'sbytes', 'resp_ip_bytes': 'dbytes',
    }
    df.rename(columns=mapping, inplace=True)
    if 'dur' in df.columns and not df['dur'].empty:
        total_packets = df['spkts'] + df['dpkts']
        df['rate'] = total_packets / df['dur'].replace(0, 1)
    return df

def tail_log_file(filepath):
    filepath.seek(0, 2)
    while True:
        line = filepath.readline()
        if not line:
            time.sleep(0.1)
            continue
        yield line

def main():
    load_essentials()
    print(f"🚀 [NIDS Detector] Starting real-time analysis of Zeek log file: {ZEEK_LOG_FILE}")
    
    while not os.path.exists(ZEEK_LOG_FILE):
        print(f"Waiting for '{ZEEK_LOG_FILE}' to be created by Zeek...")
        time.sleep(2)
        
    log_file = open(ZEEK_LOG_FILE, 'r')
    log_lines = tail_log_file(log_file)
    alert_file = open(ALERT_LOG_FILE, 'a') # Open the central log in 'append' mode
    
    zeek_columns = ['ts', 'uid', 'id.orig_h', 'id.orig_p', 'id.resp_h', 'id.resp_p', 'proto', 'service', 'duration', 'orig_bytes', 'resp_bytes', 'conn_state', 'local_orig', 'local_resp', 'missed_bytes', 'history', 'orig_pkts', 'orig_ip_bytes', 'resp_pkts', 'resp_ip_bytes', 'tunnel_parents']
    
    for line in log_lines:
        if line.startswith('#'):
            continue
        try:
            log_entry_df = pd.DataFrame([line.strip().split('\t')], columns=zeek_columns)
            
            processed_df = map_zeek_to_unsw(log_entry_df)
            df_encoded = pd.get_dummies(processed_df)
            df_aligned = df_encoded.reindex(columns=TRAINING_COLUMNS).fillna(0)
            scaled_data = scaler.transform(df_aligned)
            
            data_tensor = torch.from_numpy(scaled_data.astype(np.float32)).unsqueeze(1).to(device)
            with torch.no_grad():
                prediction_prob = model(data_tensor).cpu().numpy().flatten()[0]

            if prediction_prob >= 0.7:
                # --- THIS IS THE CHANGE ---
                # Instead of printing, create a JSON alert
                flow_info = log_entry_df.iloc[0]
                alert = {
                    "timestamp": time.time(),
                    "source": "NIDS",
                    "type": "Network Anomaly",
                    "confidence": float(prediction_prob),
                    "src_ip": flow_info['id.orig_h'],
                    "dst_ip": flow_info['id.resp_h'],
                    "dst_port": flow_info['id.resp_p'],
                    "proto": flow_info['proto']
                }
                # Write the JSON alert to the central log file
                alert_file.write(json.dumps(alert) + '\n')
                alert_file.flush() # Ensure it's written immediately

        except Exception:
            pass

if __name__ == "__main__":
    main()
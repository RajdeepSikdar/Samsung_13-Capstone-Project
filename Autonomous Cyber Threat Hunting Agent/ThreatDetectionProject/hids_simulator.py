# hids_simulator.py

import joblib
import os
import random
import time
import json
import warnings

warnings.filterwarnings('ignore', category=UserWarning, module='sklearn')

# --- 1. DEFINE FILE PATHS ---
MODEL_PATH = 'hids_rf_model.pkl'
VECTORIZER_PATH = 'hids_vectorizer.pkl'
DATASET_PATH = 'adfa_dataset/ADFA-IDS_DATASETS/ADFA-LD/ADFA-LD/'
ATTACK_DIR = os.path.join(DATASET_PATH, 'Attack_Data_Master')
NORMAL_DIR = os.path.join(DATASET_PATH, 'Training_Data_Master')
ALERT_LOG_FILE = 'alerts.log' # The same central log

# --- 2. LOAD ARTIFACTS ---
print("--- [HIDS Simulator] Loading HIDS Model and Vectorizer ---")
try:
    model = joblib.load(MODEL_PATH)
    vectorizer = joblib.load(VECTORIZER_PATH)
    print("[HIDS Simulator] Model and vectorizer loaded.")
except Exception as e:
    print(f"❌ [HIDS Simulator] Error: {e}. Make sure .pkl files are present.")
    exit()

# --- 3. THE DETECTION FUNCTION (Same as before) ---
def analyze_trace(trace_string):
    trace_as_list = [trace_string]
    trace_features = vectorizer.transform(trace_as_list)
    prediction = model.predict(trace_features)
    probabilities = model.predict_proba(trace_features)
    return prediction[0], probabilities[0]

# --- 4. HELPER FUNCTION TO GET A RANDOM TRACE ---
def get_random_trace(directory, is_attack=False):
    if is_attack:
        attack_type = random.choice(os.listdir(directory))
        attack_folder = os.path.join(directory, attack_type)
        trace_file = random.choice(os.listdir(attack_folder))
        filepath = os.path.join(attack_folder, trace_file)
    else:
        trace_file = random.choice(os.listdir(directory))
        filepath = os.path.join(directory, trace_file)
        
    with open(filepath, 'r') as f:
        trace_content = f.read().strip()
    return trace_content, filepath

# --- 5. MAIN SIMULATION LOOP ---
def main():
    print(f"[HIDS Simulator] Starting live simulation. Writing alerts to {ALERT_LOG_FILE}")
    alert_file = open(ALERT_LOG_FILE, 'a')
    
    while True:
        try:
            # Randomly decide to test a normal or attack trace
            is_attack = random.choice([True, False, False, False]) # 25% chance of attack
            
            if is_attack:
                trace, path = get_random_trace(ATTACK_DIR, is_attack=True)
                host_ip = "172.17.56.54" # Simulate this is our server
            else:
                trace, path = get_random_trace(NORMAL_DIR, is_attack=False)
                host_ip = "172.17.56.54" # Simulate this is our server

            prediction, probabilities = analyze_trace(trace)
            
            # If the model detects an attack, write to the log
            if prediction == 1:
                confidence = probabilities[1]
                if confidence >= 0.7:
                    alert = {
                        "timestamp": time.time(),
                        "source": "HIDS",
                        "type": "Host Anomaly (Syscall)",
                        "confidence": float(confidence),
                        "host_ip": host_ip,
                        "details": f"Suspicious trace detected: {path}"
                    }
                    alert_file.write(json.dumps(alert) + '\n')
                    alert_file.flush()
                    print(f"[HIDS Simulator] Detected Attack! Confidence: {confidence:.2f}. Wrote to log.")
            
            # Wait for a random time to simulate real-world activity
            time.sleep(random.randint(2, 10))

        except KeyboardInterrupt:
            print("\n[HIDS Simulator] Stopping simulation.")
            alert_file.close()
            break
        except Exception as e:
            print(f"Error in simulation loop: {e}")
            time.sleep(5)

if __name__ == "__main__":
    main()
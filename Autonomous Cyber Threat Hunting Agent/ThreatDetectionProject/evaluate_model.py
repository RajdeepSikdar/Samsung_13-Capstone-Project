import pandas as pd
import numpy as np
import torch
import torch.nn as nn
import joblib
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import warnings

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore', category=UserWarning, module='sklearn')

# --- 1. SETUP: Point to all your new downloaded files ---
MODEL_PATH = 'multiclass_model_final.pth'
SCALER_PATH = 'data_scaler_final2.gz'
TRAINING_COLUMNS_PATH = 'training_columns_final2.txt'
LABEL_ENCODER_PATH = 'label_encoder_final.pkl'
TEST_SET_PATH = 'UNSW_NB15_testing-set.csv' # Make sure this file is in the same folder

# --- 2. MODEL DEFINITION (Must be identical to the training script) ---
class FinalLSTMCNN(torch.nn.Module):
    def __init__(self, input_features, num_classes):
        super(FinalLSTMCNN, self).__init__()
        self.conv1 = torch.nn.Conv1d(in_channels=input_features, out_channels=32, kernel_size=1)
        self.relu = torch.nn.ReLU()
        self.bn = torch.nn.BatchNorm1d(32)
        self.lstm = torch.nn.LSTM(input_size=32, hidden_size=64, num_layers=1, batch_first=True)
        self.dropout = torch.nn.Dropout(0.4447)
        self.fc1 = torch.nn.Linear(64, 16)
        self.fc2 = torch.nn.Linear(16, num_classes)

    def forward(self, x):
        x = x.permute(0, 2, 1)
        x = self.relu(self.bn(self.conv1(x)))
        x = x.permute(0, 2, 1)
        x, _ = self.lstm(x)
        x = x[:, -1, :]
        x = self.dropout(x)
        x = self.relu(self.fc1(x))
        x = self.fc2(x) # Output raw logits
        return x

def evaluate_model():
    print("Loading model and artifacts...")
    try:
        # Load all artifacts
        with open(TRAINING_COLUMNS_PATH, 'r') as f:
            training_columns = [line.strip() for line in f]
        
        scaler = joblib.load(SCALER_PATH)
        label_encoder = joblib.load(LABEL_ENCODER_PATH)
        
        # Initialize model
        n_features = len(training_columns)
        num_classes = len(label_encoder.classes_)
        device = torch.device("cpu") # Evaluation can run on CPU
        model = FinalLSTMCNN(n_features, num_classes).to(device)
        model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
        model.eval()
        
        print("✅ Model, scaler, columns, and label encoder loaded successfully.")
    
    except FileNotFoundError as e:
        print(f"❌ Error: Missing file! {e}")
        print("Please make sure all 4 artifact files and the test set CSV are in the same folder.")
        return
    except Exception as e:
        print(f"❌ Error loading essentials: {e}")
        return

    # --- 3. LOAD AND PREPROCESS TEST DATA ---
    print(f"\nLoading and preprocessing test data from '{TEST_SET_PATH}'...")
    df_test = pd.read_csv(TEST_SET_PATH)

    # Encode the *true labels* from the test set
    y_true = label_encoder.transform(df_test['attack_cat'])
    
    # Preprocess the *features* of the test set
    X_test_raw = df_test.drop(['id', 'label', 'attack_cat'], axis=1)
    categorical_cols = ['proto', 'service', 'state']
    X_test_encoded = pd.get_dummies(X_test_raw, columns=categorical_cols)
    
    # Align columns perfectly with the training set
    X_test_aligned = X_test_encoded.reindex(columns=training_columns).fillna(0)

    # Scale the test data
    X_test_scaled = scaler.transform(X_test_aligned)

    # Reshape for the model
    X_test_reshaped = np.reshape(X_test_scaled, (X_test_scaled.shape[0], 1, X_test_scaled.shape[1]))
    X_test_tensor = torch.from_numpy(X_test_reshaped.astype(np.float32)).to(device)

    print("✅ Test data preprocessed successfully.")

    # --- 4. MAKE PREDICTIONS ---
    print("\nRunning model on test set...")
    all_predictions = []
    with torch.no_grad():
        logits = model(X_test_tensor)
        predictions = torch.argmax(logits, dim=1).cpu().numpy()
        all_predictions = predictions

    # --- 5. SHOW RESULTS ---
    print("\n--- 📊 Model Evaluation Report ---")
    
    # Get the human-readable names for the report
    target_names = label_encoder.classes_
    
    # Print the overall accuracy
    accuracy = accuracy_score(y_true, all_predictions)
    print(f"Overall Accuracy: {accuracy * 100:.2f}%\n")

    # Print the detailed classification report
    print("Classification Report:")
    print(classification_report(y_true, all_predictions, target_names=target_names, zero_division=0))

    # Print the confusion matrix
    print("\nConfusion Matrix:")
    print("(Rows = True Labels, Columns = Predicted Labels)")
    # Print header
    print("".ljust(15), end="")
    for name in target_names:
        print(f"{name[:7].ljust(7)}", end=" ")
    print()
    
    cm = confusion_matrix(y_true, all_predictions)
    for i, row in enumerate(cm):
        print(f"{target_names[i][:15].ljust(15)}", end="")
        for val in row:
            print(f"{str(val).ljust(7)}", end=" ")
        print()

if __name__ == "__main__":
    evaluate_model()
# dashboard.py

import streamlit as st
import pandas as pd
import numpy as np
import torch
import torch.nn as nn
import joblib

# --- PYTORCH MODEL DEFINITION (No changes here) ---
class FinalLSTMCNN(nn.Module):
    def __init__(self, input_features):
        super(FinalLSTMCNN, self).__init__()
        self.conv1 = nn.Conv1d(in_channels=input_features, out_channels=32, kernel_size=1)
        self.relu = nn.ReLU()
        self.bn = nn.BatchNorm1d(32)
        self.lstm = nn.LSTM(input_size=32, hidden_size=64, num_layers=1, batch_first=True)
        self.dropout = nn.Dropout(0.4447)
        self.fc1 = nn.Linear(64, 16)
        self.fc2 = nn.Linear(16, 1)
        self.sigmoid = nn.Sigmoid()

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

# --- HELPER FUNCTIONS (No changes here) ---
@st.cache_resource
def load_model_and_scaler(model_path, scaler_path):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    scaler = joblib.load(scaler_path)
    n_features = scaler.n_features_in_
    model = FinalLSTMCNN(n_features).to(device)
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.eval()
    return model, scaler, device

def preprocess_data(df, scaler, train_columns):
    if 'id' in df.columns: df = df.drop('id', axis=1)
    if 'attack_cat' in df.columns: df = df.drop('attack_cat', axis=1)
    if 'label' in df.columns: df = df.drop('label', axis=1)
    categorical_cols = ['proto', 'service', 'state']
    df = pd.get_dummies(df, columns=[col for col in categorical_cols if col in df.columns])
    missing_cols = set(train_columns) - set(df.columns)
    for c in missing_cols: df[c] = 0
    df = df[train_columns]
    scaled_data = scaler.transform(df)
    return scaled_data

# --- STREAMLIT APP LAYOUT ---

st.set_page_config(page_title="AI Threat Detection Dashboard", layout="wide")
st.title("🛡️ Tiered AI Threat Detection Dashboard")
st.write("Analyze network traffic and classify threats into different severity levels.")

# Use the correct training columns from your last step
TRAINING_COLUMNS = ['dur', 'spkts', 'dpkts', 'sbytes', 'dbytes', 'rate', 'sttl', 'dttl', 'sload', 'dload', 'sloss', 'dloss', 'sinpkt', 'dinpkt', 'sjit', 'djit', 'swin', 'stcpb', 'dtcpb', 'dwin', 'tcprtt', 'synack', 'ackdat', 'smean', 'dmean', 'trans_depth', 'response_body_len', 'ct_srv_src', 'ct_state_ttl', 'ct_dst_ltm', 'ct_src_dport_ltm', 'ct_dst_sport_ltm', 'ct_dst_src_ltm', 'is_ftp_login', 'ct_ftp_cmd', 'ct_flw_http_mthd', 'ct_src_ltm', 'ct_srv_dst', 'is_sm_ips_ports', 'proto_3pc', 'proto_a/n', 'proto_aes-sp3-d', 'proto_any', 'proto_argus', 'proto_aris', 'proto_arp', 'proto_ax.25', 'proto_bbn-rcc', 'proto_bna', 'proto_br-sat-mon', 'proto_cbt', 'proto_cftp', 'proto_chaos', 'proto_compaq-peer', 'proto_cphb', 'proto_cpnx', 'proto_crtp', 'proto_crudp', 'proto_dcn', 'proto_ddp', 'proto_ddx', 'proto_dgp', 'proto_egp', 'proto_eigrp', 'proto_emcon', 'proto_encap', 'proto_etherip', 'proto_fc', 'proto_fire', 'proto_ggp', 'proto_gmtp', 'proto_gre', 'proto_hmp', 'proto_i-nlsp', 'proto_iatp', 'proto_ib', 'proto_icmp', 'proto_idpr', 'proto_idpr-cmtp', 'proto_idrp', 'proto_ifmp', 'proto_igmp', 'proto_igp', 'proto_il', 'proto_ip', 'proto_ipcomp', 'proto_ipcv', 'proto_ipip', 'proto_iplt', 'proto_ipnip', 'proto_ippc', 'proto_ipv6', 'proto_ipv6-frag', 'proto_ipv6-no', 'proto_ipv6-opts', 'proto_ipv6-route', 'proto_ipx-n-ip', 'proto_irtp', 'proto_isis', 'proto_iso-ip', 'proto_iso-tp4', 'proto_kryptolan', 'proto_l2tp', 'proto_larp', 'proto_leaf-1', 'proto_leaf-2', 'proto_merit-inp', 'proto_mfe-nsp', 'proto_mhrp', 'proto_micp', 'proto_mobile', 'proto_mtp', 'proto_mux', 'proto_narp', 'proto_netblt', 'proto_nsfnet-igp', 'proto_nvp', 'proto_ospf', 'proto_pgm', 'proto_pim', 'proto_pipe', 'proto_pnni', 'proto_pri-enc', 'proto_prm', 'proto_ptp', 'proto_pup', 'proto_pvp', 'proto_qnx', 'proto_rdp', 'proto_rsvp', 'proto_rtp', 'proto_rvd', 'proto_sat-expak', 'proto_sat-mon', 'proto_sccopmce', 'proto_scps', 'proto_sctp', 'proto_sdrp', 'proto_secure-vmtp', 'proto_sep', 'proto_skip', 'proto_sm', 'proto_smp', 'proto_snp', 'proto_sprite-rpc', 'proto_sps', 'proto_srp', 'proto_st2', 'proto_stp', 'proto_sun-nd', 'proto_swipe', 'proto_tcf', 'proto_tcp', 'proto_tlsp', 'proto_tp++', 'proto_trunk-1', 'proto_trunk-2', 'proto_ttp', 'proto_udp', 'proto_unas', 'proto_uti', 'proto_vines', 'proto_visa', 'proto_vmtp', 'proto_vrrp', 'proto_wb-expak', 'proto_wb-mon', 'proto_wsn', 'proto_xnet', 'proto_xns-idp', 'proto_xtp', 'proto_zero', 'service_-', 'service_dhcp', 'service_dns', 'service_ftp', 'service_ftp-data', 'service_http', 'service_irc', 'service_pop3', 'service_radius', 'service_smtp', 'service_snmp', 'service_ssh', 'service_ssl', 'state_ACC', 'state_CLO', 'state_CON', 'state_ECO', 'state_FIN', 'state_INT', 'state_PAR', 'state_REQ', 'state_RST', 'state_URN', 'state_no']

# --- Sidebar for File Uploads and Thresholds ---
with st.sidebar:
    st.header("1. Upload Your Files")
    model_file = st.file_uploader("Upload Model (.pth)", type=["pth"])
    scaler_file = st.file_uploader("Upload Scaler (.gz)", type=["gz"])
    st.header("2. Set Alert Thresholds") # <-- CHANGE: New section for sliders
    critical_threshold = st.slider("Critical Threat Threshold", 0.0, 1.0, 0.9, 0.01)
    high_threshold = st.slider("High Priority Threshold", 0.0, 1.0, 0.7, 0.01)
    st.header("3. Upload Traffic Data")
    traffic_file = st.file_uploader("Upload Network Traffic (.csv)", type=["csv"])

# --- Main Dashboard Logic ---
if model_file and scaler_file and traffic_file:
    model, scaler, device = load_model_and_scaler(model_file, scaler_file)
    df = pd.read_csv(traffic_file)
    st.subheader("Uploaded Network Traffic Data")
    st.dataframe(df.head())

    if st.button("🚨 Analyze Traffic", use_container_width=True):
        with st.spinner("Analyzing..."):
            preprocessed_data = preprocess_data(df, scaler, TRAINING_COLUMNS)
            data_tensor = torch.from_numpy(preprocessed_data.astype(np.float32)).unsqueeze(1).to(device)

            with torch.no_grad():
                predictions_probs = model(data_tensor).cpu().numpy().flatten()
            
            # <-- CHANGE: New logic for tiered classification
            def classify_threat(prob):
                if prob >= critical_threshold:
                    return "🚨 Critical"
                elif prob >= high_threshold:
                    return "⚠️ High"
                elif prob >= 0.5:
                    return "⚪ Standard"
                else:
                    return "✅ Normal"

            results_df = df.copy()
            results_df['Threat Level'] = [classify_threat(p) for p in predictions_probs]
            results_df['Confidence'] = predictions_probs

            st.subheader("📊 Analysis Results")
            
            # <-- CHANGE: Display metrics for each tier
            counts = results_df['Threat Level'].value_counts()
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("🚨 Critical Threats", counts.get("🚨 Critical", 0))
            with col2:
                st.metric("⚠️ High Priority", counts.get("⚠️ High", 0))
            with col3:
                st.metric("⚪ Standard Threats", counts.get("⚪ Standard", 0))
            with col4:
                st.metric("✅ Normal Traffic", counts.get("✅ Normal", 0))
            
            # Display detailed results, sorted by threat confidence
            st.dataframe(results_df.sort_values(by='Confidence', ascending=False))
else:
    st.warning("Please upload all files and set thresholds to begin analysis.")
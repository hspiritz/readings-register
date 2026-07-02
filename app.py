import streamlit as st
import pandas as pd
import gspread
import os
from datetime import datetime

st.set_page_config(page_title="Diagnostic Mode", layout="wide")

st.title("🛠️ System Diagnostic Tool")

# --- DIAGNOSTIC LOGIC ---
debug_info = []
secrets_found = "gcp_service_account" in st.secrets
file_found = os.path.exists("credentials.json")

if secrets_found:
    debug_info.append("✅ Streamlit Secrets: Found 'gcp_service_account'")
else:
    debug_info.append("❌ Streamlit Secrets: 'gcp_service_account' MISSING")

if file_found:
    debug_info.append("✅ Local File: 'credentials.json' exists")
else:
    debug_info.append("❌ Local File: 'credentials.json' NOT FOUND")

st.write("### Connection Status:")
for item in debug_info:
    st.write(item)

# --- ATTEMPT CONNECTION ---
@st.cache_data(ttl=60)
def try_connect():
    try:
        if secrets_found:
            gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
            method = "Secrets"
        elif file_found:
            gc = gspread.service_account(filename="credentials.json")
            method = "Local File"
        else:
            return None, "No credentials available."
            
        sh = gc.open_by_url("https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing")
        worksheet = sh.worksheet("readings-register")
        data = worksheet.get_all_records()
        return pd.DataFrame(data), f"Success using {method}"
    except Exception as e:
        return None, f"Error: {e}"

df, msg = try_connect()

if df is not None:
    st.success(f"Connection Successful! ({msg})")
    st.dataframe(df.head())
else:
    st.error(f"Connection Failed: {msg}")
    st.write("### Troubleshooting Steps:")
    st.write("1. If 'Secrets MISSING', go to Streamlit Cloud -> App Settings -> Secrets and ensure the [gcp_service_account] header is there.")
    st.write("2. If 'Error: 403', your Service Account email (from your credentials) is not an 'Editor' on your Google Sheet.")

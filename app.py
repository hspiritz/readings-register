import streamlit as st
import pandas as pd
import gspread
import os
from datetime import datetime

# --- CONFIG ---
st.set_page_config(page_title="Debug Mode", layout="wide")

# --- DATA FETCHING ---
@st.cache_data(ttl=1) # Reduced TTL to force refresh
def fetch_sheet_records():
    try:
        if "gcp_service_account" in st.secrets:
            gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        else:
            file_path = '/Users/hoksengho/ReadingApp2.0/credentials.json'
            if not os.path.exists(file_path): return None, "No Credentials"
            gc = gspread.service_account(filename=file_path)
            
        sh = gc.open_by_url("https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing")
        worksheet = sh.worksheet("readings-register")
        
        # RAW DIAGNOSTIC
        all_raw_data = worksheet.get_all_values()
        
        return all_raw_data, f"Sheet: {sh.title} | Tab: {worksheet.title}"
    except Exception as e:
        return None, f"Error: {e}"

data, debug_msg = fetch_sheet_records()

st.markdown("<h1>🛠️ Debug Inspector</h1>", unsafe_allow_html=True)
st.write(f"**Status:** {debug_msg}")

if data:
    st.write("### First 5 rows found in the sheet (Raw View):")
    st.table(data[:5]) # This will show you EXACTLY what the app sees
else:
    st.error("No data returned from the sheet. Check if the tab is empty.")

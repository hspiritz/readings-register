import streamlit as st
import pandas as pd
import gspread
from datetime import datetime

# --- CONFIG ---
SHEET_URL = "https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing"

# --- DATA FETCHING (DEBUG MODE) ---
def fetch_sheet_records():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        worksheet = sh.worksheet("readings-register") 
        data = worksheet.get_all_records()
        df = pd.DataFrame(data)
        return df
    except Exception as e:
        st.error(f"Data Fetch Error: {e}")
        return None

st.title("Diagnostic Mode")

df = fetch_sheet_records()

if df is not None:
    st.write("### Debug: Current Sheet Headers")
    st.write(df.columns.tolist())
    
    st.write("### Debug: First 5 Rows")
    st.dataframe(df.head())
    
    # Simple Logic to check if critical columns exist
    critical_cols = ['Timestamp', 'Name', 'ChaptersRead']
    missing = [c for c in critical_cols if c not in df.columns]
    
    if missing:
        st.error(f"Missing columns: {missing}. Please rename headers in Google Sheet.")
    else:
        st.success("Headers are correct! The data is loading successfully.")
else:
    st.warning("No data found or connection failed.")

st.markdown("---")
st.write("If you see the table above, the connection is working. If you see an error, the error message above explains why.")

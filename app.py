import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import gspread
import time
from datetime import datetime, timedelta

# --- PAGE CONFIG ---
st.set_page_config(page_title="Readings Register", layout="wide")

# --- CONFIG ---
SHEET_URL = "https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing"
USERS = ["Katelyn", "Thoa", "Ruth", "Sarah", "Tham", "Tina", "Hannah", "hs", "Others"]

# --- DATA FETCHING ---
def fetch_sheet_records():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register") 
        return pd.DataFrame(ws.get_all_records())
    except Exception as e:
        st.error(f"Error loading sheet: {e}")
        return pd.DataFrame(columns=["Timestamp", "Name", "BibleReference", "ChaptersRead", "GodSpoke", "GodObey", "Phone"])

# --- SIDEBAR FORM ---
st.sidebar.title("Entry Form")
selected_name = st.sidebar.selectbox("User (Người Dùng)", options=USERS)
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    reading_ref = st.text_input("Bible Reference (Tham Chiếu Kinh Thánh)")
    chapters = st.number_input("Total Chapters (Tổng Số Chương)", min_value=0, step=1)
    god_spoke = st.text_area("What God spoke (Điều Chúa phán)")
    god_obey = st.text_area("What to obey (Điều cần vâng lời)")
    submit_button = st.form_submit_button(label="Submit (Gửi)")

if submit_button:
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        now = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
        
        # Exact 7-column sync with your PDF headers
        row_data = [
            now, 
            (custom_name if selected_name=="Others" else selected_name), 
            reading_ref, 
            str(chapters), 
            god_spoke, 
            god_obey, 
            "" # Empty Phone column
        ]
        ws.append_row(row_data, value_input_option='USER_ENTERED')
        st.success("Entry Saved Successfully!")
    except Exception as e:
        st.error(f"Save Error: {e}")

# --- MAIN PAGE ---
st.title("Readings Register")

if st.button("🔄 Refresh Data"):
    st.rerun()

df = fetch_sheet_records()

if not df.empty and 'Timestamp' in df.columns:
    # Filter columns to omit 'Phone' in display
    display_cols = ['Timestamp', 'Name', 'BibleReference', 'ChaptersRead', 'GodSpoke', 'GodObey']
    
    # Sort and display
    st.dataframe(
        df[display_cols].sort_values(by="Timestamp", ascending=False), 
        use_container_width=True,
        height=500
    )
else:
    st.info("No data available.")

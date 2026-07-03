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

# --- DATA FETCHING (Defensive) ---
def fetch_sheet_records():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        # Check if the worksheet actually exists
        try:
            ws = sh.worksheet("readings-register")
        except:
            st.error("Error: Worksheet 'readings-register' not found.")
            return None
        return pd.DataFrame(ws.get_all_records())
    except Exception as e:
        st.error(f"Error connecting to Google Sheets: {e}")
        return None

# --- SIDEBAR ---
st.sidebar.title("Entry Form")
selected_name = st.sidebar.selectbox("User (Người Dùng)", options=USERS)
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form"):
    reading_ref = st.text_input("Bible Reference (Tham Chiếu)")
    chapters = st.number_input("Total Chapters (Tổng Chương)", min_value=0, step=1, value=0)
    god_spoke = st.text_area("What God spoke (Điều Chúa phán)")
    god_obey = st.text_area("What to obey (Điều cần vâng lời)")
    submit_button = st.form_submit_button(label="Submit (Gửi)")

if submit_button:
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        now = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
        # Ensure 7 columns match your PDF headers
        row_data = [now, (custom_name if selected_name=="Others" else selected_name), reading_ref, str(chapters), god_spoke, god_obey, ""]
        ws.append_row(row_data, value_input_option='USER_ENTERED')
        st.success("Entry Saved Successfully!")
        # We REMOVED the rerun command. Let the user refresh manually.
    except Exception as e:
        st.sidebar.error(f"Save error: {e}")

# --- MAIN PAGE ---
st.title("Readings Register")

if st.button("Refresh Data"):
    st.rerun()

df = fetch_sheet_records()

if df is not None and not df.empty:
    st.write("Data loaded successfully.")
    st.dataframe(df.tail())
else:
    st.info("No data found or connection failed.")

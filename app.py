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

# --- CALLBACK FUNCTION (THE "NEW APPROACH") ---
def save_data():
    try:
        # Get values from session state (which holds form values)
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        now = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
        
        # Prepare data
        selected = st.session_state.u_sel
        custom = st.session_state.custom_name
        name = custom if selected == "Others" else selected
        
        row_data = [now, name, st.session_state.ref_in, str(st.session_state.chap_in), st.session_state.spoke_in, st.session_state.obey_in, ""]
        ws.append_row(row_data, value_input_option='USER_ENTERED')
        st.session_state.status = "success"
    except Exception as e:
        st.session_state.status = f"error: {e}"

# --- SIDEBAR ---
st.sidebar.title("Entry Form")
selected_name = st.sidebar.selectbox("User (Người Dùng)", options=USERS, key="u_sel")
custom_name = st.sidebar.text_input("Name (Họ và Tên)", key="custom_name")

# Form uses the callback function 'save_data'
with st.sidebar.form(key="reading_form", clear_on_submit=True):
    reading_ref = st.text_input("Bible Reference (Tham Chiếu)", key="ref_in")
    chapters = st.number_input("Total Chapters (Tổng Chương)", min_value=0, step=1, key="chap_in")
    god_spoke = st.text_area("What God spoke (Điều Chúa phán)", key="spoke_in")
    god_obey = st.text_area("What to obey (Điều cần vâng lời)", key="obey_in")
    submit_button = st.form_submit_button(label="Submit (Gửi)", on_click=save_data)

# Show status message based on callback
if "status" in st.session_state:
    if st.session_state.status == "success":
        st.sidebar.success("Entry Saved!")
        st.session_state.status = None # Reset
    elif "error" in st.session_state.status:
        st.sidebar.error(st.session_state.status)
        st.session_state.status = None

# --- MAIN PAGE ---
st.title("Readings Register")

if st.button("🔄 Refresh Data"):
    st.rerun()

# --- DATA FETCHING ---
def fetch_sheet_records():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register") 
        data = ws.get_all_records()
        return pd.DataFrame(data) if data else pd.DataFrame(columns=["Timestamp", "Name", "BibleReference", "ChaptersRead", "GodSpoke", "GodObey", "Phone"])
    except:
        return pd.DataFrame()

raw_df = fetch_sheet_records()

if not raw_df.empty and 'Timestamp' in raw_df.columns:
    # Display
    st.dataframe(raw_df.sort_values(by="Timestamp", ascending=False), use_container_width=True, height=500)
else:
    st.info("No data available.")

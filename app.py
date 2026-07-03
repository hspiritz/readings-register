import streamlit as st
import pandas as pd
import plotly.express as px
import gspread
import time
from datetime import datetime, timedelta

# --- PAGE CONFIG ---
st.set_page_config(page_title="Readings Register", layout="wide")

# --- CSS STYLING ---
st.markdown("""
    <style>
        .stApp { background-color: #1e120b; color: #ffffff; }
        .vn-blue { color: #00F0FF !important; }
    </style>
""", unsafe_allow_html=True)

# --- CONFIG ---
SHEET_URL = "https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing"
USERS = ["Katelyn", "Thoa", "Ruth", "Sarah", "Tham", "Tina", "Hannah", "hs", "Others"]

# --- DATA FETCHING ---
def fetch_sheet_records():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        worksheet = sh.worksheet("readings-register") 
        data = worksheet.get_all_records()
        return pd.DataFrame(data) if data else pd.DataFrame(columns=["Timestamp", "Name", "BibleReference", "ChaptersRead", "GodSpoke", "GodObey", "Phone"])
    except Exception:
        return pd.DataFrame()

# --- SIDEBAR FORM ---
st.sidebar.markdown("### 📝 Đơn Nhập Liệu (Entry Form)")
selected_name = st.sidebar.selectbox("User", options=USERS, key="user_select")
custom_name = st.sidebar.text_input("Name") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    malaysia_time = datetime.utcnow() + timedelta(hours=8)
    input_timestamp = malaysia_time.strftime("%Y-%m-%d %H:%M:%S")
    reading_ref = st.text_input("Bible Reference")
    chapters = st.number_input("Chapters", min_value=0, step=1, value=0)
    god_spoke = st.text_area("What God spoke / Điều Chúa phán")
    god_obey = st.text_area("What to obey God / Điều cần vâng lời")
    phone_number = st.text_input("Phone Number")
    submit_button = st.form_submit_button(label="Submit / Gửi")

if submit_button:
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        
        # PREVENT 400 ERRORS: Ensure every value is a string and handle None
        row_data = [
            str(input_timestamp),
            str(custom_name if selected_name=="Others" else selected_name),
            str(reading_ref),
            str(int(chapters)),
            str(god_spoke),
            str(god_obey),
            str(phone_number)
        ]
        
        ws.append_row(row_data)
        time.sleep(2) 
        st.rerun() 
    except Exception as e:
        st.error(f"Error: {e}")

# --- MAIN PAGE ---
st.markdown("<h1>Readings Register</h1>", unsafe_allow_html=True)

if st.button("🔄 Refresh Data"):
    st.rerun()

raw_df = fetch_sheet_records()

if not raw_df.empty:
    # Use 'mixed' format to handle both YYYY-MM and DD-MM formats
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], format='mixed', errors='coerce').dt.date
    
    # --- CHART ---
    st.write("### Reading Progress Tracking")
    summary = raw_df.groupby("Name").agg({"ChaptersRead": "sum", "Timestamp": "count"}).reset_index()
    fig = px.bar(summary, x="Name", y="ChaptersRead", title="Chapters Read by User")
    st.plotly_chart(fig, use_container_width=True)
    
    # --- JOURNAL ---
    st.write("### Shared Reflection Journal")
    st.dataframe(raw_df.sort_values(by="Timestamp", ascending=False), use_container_width=True)
else:
    st.info("No data available.")

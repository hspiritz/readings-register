import streamlit as st
import pandas as pd
import plotly.express as px
import gspread
import os
from datetime import datetime

# --- PAGE CONFIG ---
st.set_page_config(page_title="Readings Register", layout="wide")

# --- CSS STYLING ---
st.markdown("""
    <style>
        .stApp { background-color: #1e120b; color: #ffffff; }
        [data-testid="stSidebar"] { background-color: #2c1d16; }
        .vn-blue { color: #00F0FF !important; }
        .blue-divider { border: 0; height: 1px; background: #00F0FF; margin: 10px 0 !important; }
    </style>
""", unsafe_allow_html=True)

# --- GLOBALS ---
USER_DIRECTORY = {"Katelyn": "+60193763635", "Thoa": "+601155080892", "Ruth": "+60183668919", "Sarah": "+60168412926", "Tham": "+60169159217", "Tina": "+601121103011", "Hannah": "+60182499896", "hs": "+60122193637"}
all_users = list(USER_DIRECTORY.keys())

# --- DATA FETCHING ---
@st.cache_data(ttl=60)
def fetch_sheet_records():
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        file_path = os.path.join(script_dir, 'credentials.json')
        if "gcp_service_account" in st.secrets:
            gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        elif os.path.exists(file_path):
            gc = gspread.service_account(filename=file_path)
        else:
            return pd.DataFrame(), None, "Credentials missing"
            
        sh = gc.open_by_url("https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing")
        worksheet = sh.worksheet("readings-register") 
        data = worksheet.get_all_records()
        df = pd.DataFrame(data) if data else pd.DataFrame(columns=["Timestamp", "Name", "BibleReference", "ChaptersRead", "GodSpoke", "GodObey", "Phone"])
        return df, worksheet, "Data Loaded"
    except Exception as e:
        return pd.DataFrame(), None, f"Error: {e}"

raw_df, target_worksheet, debug_msg = fetch_sheet_records()

# --- SIDEBAR ---
st.sidebar.markdown("### 📝 Entry Form <span class='vn-blue'>(Đơn Nhập Liệu)</span>", unsafe_allow_html=True)
selected_name = st.sidebar.selectbox("User", options=all_users + ["Others"], key="user_select")
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    input_timestamp = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    reading_ref = st.text_input("Bible Reference")
    chapters = st.number_input("Chapters", min_value=0, step=1, value=0)
    god_spoke = st.text_area("What God spoke / Điều Chúa phán")
    god_obey = st.text_area("What to obey God / Điều cần vâng lời")
    submit_button = st.form_submit_button(label="Submit / Gửi")

if submit_button:
    if target_worksheet:
        target_worksheet.append_row([input_timestamp, custom_name if selected_name=="Others" else selected_name, reading_ref, int(chapters), god_spoke, god_obey, ""])
        st.cache_data.clear()
        st.rerun()

# --- MAIN PAGE ---
st.markdown("<h1>📚 Readings Register</h1>", unsafe_allow_html=True)
col1, col2 = st.columns([1, 2])
filter_mode = col1.radio("Mode", ["Current Month", "Custom Range"], horizontal=True)
today = datetime.now().date()
start_date = today.replace(day=1) if "Month" in filter_mode else col2.date_input("Start", today.replace(day=1))
end_date = today if "Month" in filter_mode else col2.date_input("End", today)

if not raw_df.empty:
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], format='mixed', errors='coerce').dt.date
    filtered_df = raw_df[(raw_df["ParsedDate"] >= start_date) & (raw_df["ParsedDate"] <= end_date)]
    
    if not filtered_df.empty:
        st.write("### 📊 User Statistics")
        summary = filtered_df.groupby("Name").agg({
            "ChaptersRead": "sum",
            "Timestamp": "count"
        }).rename(columns={"Timestamp": "Sessions"}).reset_index()
        
        # Adding Derived Metrics (the "5 metrics" requirement)
        days_range = (end_date - start_date).days + 1
        summary["Days Read"] = filtered_df.groupby("Name")["ParsedDate"].nunique().values
        summary["Missed Days"] = days_range - summary["Days Read"]
        summary["Consistency %"] = ((summary["Days Read"] / days_range) * 100).round(1)
        
        melted = summary.melt(id_vars="Name", value_vars=["ChaptersRead", "Sessions", "Days Read", "Missed Days", "Consistency %"], var_name="Metric", value_name="Value")
        
        fig = px.bar(melted, x="Value", y="Name", color="Metric", orientation='h', barmode="stack")
        st.plotly_chart(fig, use_container_width=True)
    
    st.write("### 📋 Shared Reflection Journal")
    st.dataframe(filtered_df.sort_values(by="ParsedDate", ascending=False), use_container_width=True)
else:
    st.info("No data available.")

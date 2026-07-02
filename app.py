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
        if "gcp_service_account" in st.secrets:
            gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        else:
            file_path = '/Users/hoksengho/ReadingApp2.0/credentials.json'
            if not os.path.exists(file_path): return pd.DataFrame(), None, "No Credentials"
            gc = gspread.service_account(filename=file_path)
            
        sh = gc.open_by_url("https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing")
        
        # --- THE FIX IS HERE ---
        worksheet = sh.worksheet("readings-register") 
        
        data = worksheet.get_all_records()
        df = pd.DataFrame(data) if data else pd.DataFrame(columns=["Timestamp", "Name", "BibleReference", "ChaptersRead", "GodSpoke", "GodObey", "Phone"])
        
        return df, worksheet, f"Sheet: {sh.title} | Tab: {worksheet.title}"
    except Exception as e:
        return pd.DataFrame(), None, f"Error: {e}"

raw_df, target_worksheet, debug_msg = fetch_sheet_records()

# --- SIDEBAR ---
st.sidebar.markdown("### 📝 Entry Form <span class='vn-blue'>(Đơn Nhập Liệu)</span>", unsafe_allow_html=True)
selected_name = st.sidebar.selectbox("User", options=all_users + ["Others"], key="user_select")
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""
custom_phone = st.sidebar.text_input("Phone (Số điện thoại)") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    input_timestamp = st.text_input("Date & Time", value=datetime.now().strftime("%d-%m-%Y %H:%M:%S"))
    reading_ref = st.text_input("Bible Reference")
    chapters = st.number_input("Chapters", min_value=0, step=1, value=0)
    god_spoke = st.text_area("What God spoke / Điều Chúa phán")
    god_obey = st.text_area("What to obey God / Điều cần vâng lời")
    submit_button = st.form_submit_button(label="Submit / Gửi")

if submit_button:
    if target_worksheet is None: st.sidebar.error("Database connection failed.")
    else:
        name_val = custom_name if selected_name=="Others" else selected_name
        phone_val = custom_phone if selected_name=="Others" else USER_DIRECTORY.get(selected_name, "")
        target_worksheet.append_row([input_timestamp, name_val, reading_ref, int(chapters), god_spoke, god_obey, phone_val])
        st.cache_data.clear()
        st.rerun()

# --- MAIN PAGE ---
st.markdown("<h1>📚 Readings Register</h1>", unsafe_allow_html=True)
st.write(f"**Debug:** {debug_msg} | **Rows Found:** {len(raw_df)}")

# Process Logic
if not raw_df.empty:
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], dayfirst=True, errors='coerce').dt.date
    
    # Logic for display
    today = datetime.now().date()
    start = today.replace(day=1) 
    filtered_df = raw_df[(raw_df["ParsedDate"] >= start)]
    
    st.dataframe(filtered_df.sort_values(by="Timestamp", ascending=False))
else:
    st.info("Still seeing 0 rows? Check if your tab name is exactly 'readings-register' (no extra spaces).")

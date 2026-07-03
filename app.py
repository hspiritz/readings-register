import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import gspread
import time
from datetime import datetime, timedelta

# --- PAGE CONFIG ---
st.set_page_config(page_title="Readings Register", layout="wide")

# --- CSS STYLING ---
st.markdown("""
    <style>
        .stApp { background-color: #1e120b; color: #ffffff; }
        [data-testid="stSidebar"] { background-color: #2c1d16; }
        .vn-blue { color: #00F0FF !important; }
    </style>
""", unsafe_allow_html=True)

# --- CONFIG ---
SHEET_URL = "https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing"
USERS = ["Katelyn", "Thoa", "Ruth", "Sarah", "Tham", "Tina", "Hannah", "hs", "Others"]

# --- INITIAL DATA FETCH ---
def fetch_sheet_records():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        worksheet = sh.worksheet("readings-register") 
        data = worksheet.get_all_records()
        return pd.DataFrame(data) if data else pd.DataFrame(columns=["Timestamp", "Name", "BibleReference", "ChaptersRead", "GodSpoke", "GodObey", "Phone"])
    except Exception as e:
        st.error(f"Connection Error: {e}")
        return pd.DataFrame()

# Initialize session state so the app remembers data
if "df" not in st.session_state:
    st.session_state.df = fetch_sheet_records()

# --- SIDEBAR FORM ---
st.sidebar.markdown("### 📝 Entry Form <span class='vn-blue'>(Đơn Nhập Liệu)</span>", unsafe_allow_html=True)
selected_name = st.sidebar.selectbox("User", options=USERS, key="user_select")
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    malaysia_time = datetime.utcnow() + timedelta(hours=8)
    input_timestamp = malaysia_time.strftime("%d-%m-%Y %H:%M:%S")
    reading_ref = st.text_input("Bible Reference")
    chapters = st.number_input("Chapters", min_value=0, step=1, value=0)
    god_spoke = st.text_area("What God spoke / Điều Chúa phán")
    god_obey = st.text_area("What to obey God / Điều cần vâng lời")
    phone_number = st.text_input("Phone Number")
    submit_button = st.form_submit_button(label="Submit / Gửi")

if submit_button:
    try:
        # 1. Save to Google Sheets
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        name_entry = custom_name if selected_name=="Others" else selected_name
        ws.append_row([input_timestamp, name_entry, reading_ref, int(chapters), god_spoke, god_obey, phone_number])
        
        # 2. Update Local Session State IMMEDIATELY (Instant UI Update)
        new_row = {
            "Timestamp": input_timestamp, "Name": name_entry, "BibleReference": reading_ref,
            "ChaptersRead": int(chapters), "GodSpoke": god_spoke, "GodObey": god_obey, "Phone": phone_number
        }
        st.session_state.df = pd.concat([pd.DataFrame([new_row]), st.session_state.df], ignore_index=True)
        
        st.rerun() 
    except Exception as e:
        st.sidebar.error(f"Save failed: {e}")

# --- MAIN PAGE ---
st.markdown("<h1>📚 Readings Register</h1>", unsafe_allow_html=True)

# Load data from state
raw_df = st.session_state.df

col1, col2 = st.columns([1, 2])
filter_mode = col1.radio("Mode", ["Current Month", "Custom Range"], horizontal=True)
today = datetime.now().date()
start_date = today.replace(day=1) if "Month" in filter_mode else col2.date_input("Start", today.replace(day=1))
end_date = today if "Month" in filter_mode else col2.date_input("End", today)

if not raw_df.empty:
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], format='mixed', errors='coerce').dt.date
    filtered_df = raw_df[(raw_df["ParsedDate"] >= start_date) & (raw_df["ParsedDate"] <= end_date)]
    
    if not filtered_df.empty:
        days_range = (end_date - start_date).days + 1
        summary = filtered_df.groupby("Name").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        summary["DaysRead"] = filtered_df.groupby("Name")["ParsedDate"].nunique().values
        summary["MissedDays"] = days_range - summary["DaysRead"]
        summary["Consistency %"] = ((summary["DaysRead"] / days_range) * 100).round(0).astype(int)
        
        # --- GRAPH ---
        fig = go.Figure()
        
        metrics = [
            ("ChaptersRead", "Chapters", "#4169E1"),
            ("Sessions", "Sessions", "#32CD32"),
            ("DaysRead", "Days Read", "#FFD700"),
            ("MissedDays", "Missed Days", "#FF00FF")
        ]
        
        for col, label, color in metrics:
            fig.add_trace(go.Bar(x=summary[col], y=summary['Name'], name=label, orientation='h', marker_color=color, text=summary[col], textposition='inside'))
        
        for i, row in summary.iterrows():
            total_val = row['ChaptersRead'] + row['Sessions'] + row['DaysRead'] + row['MissedDays']
            fig.add_annotation(y=row['Name'], x=total_val, 
                               text=f"  {row['Consistency %']}%", showarrow=False, xanchor='left', font=dict(color="white", size=14))
        
        fig.update_layout(barmode='stack', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font_color="white", showlegend=True, xaxis=dict(showgrid=False), yaxis=dict(showgrid=False))
        st.plotly_chart(fig, use_container_width=True)
    
    st.write("### 📋 Shared Reflection Journal")
    st.dataframe(filtered_df.sort_values(by="Timestamp", ascending=False), use_container_width=True)
else:
    st.info("No data available.")

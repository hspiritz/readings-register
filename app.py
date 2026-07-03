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
        .top-right-tip { text-align: right; font-size: 14px; margin-bottom: 10px; }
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
st.sidebar.markdown("### 📝 <span class='vn-blue'>Đơn Nhập Liệu</span>", unsafe_allow_html=True)
selected_name = st.sidebar.selectbox("User", options=USERS, key="user_select")
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    malaysia_time = datetime.utcnow() + timedelta(hours=8)
    input_timestamp = malaysia_time.strftime("%Y-%m-%d %H:%M:%S")
    reading_ref = st.text_input("Bible Reference")
    chapters = st.number_input("Chapters", min_value=0, step=1, value=0)
    god_spoke = st.text_area("What God spoke / <span class='vn-blue'>Điều Chúa phán</span>", unsafe_allow_html=True)
    god_obey = st.text_area("What to obey God / <span class='vn-blue'>Điều cần vâng lời</span>", unsafe_allow_html=True)
    phone_number = st.text_input("Phone Number")
    submit_button = st.form_submit_button(label="Submit / <span class='vn-blue'>Gửi</span>", unsafe_allow_html=True)

if submit_button:
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        
        # Explicitly converting everything to string/int for safety
        row_data = [
            str(input_timestamp),
            str(custom_name if selected_name=="Others" else selected_name),
            str(reading_ref),
            int(chapters),
            str(god_spoke),
            str(god_obey),
            str(phone_number)
        ]
        
        # Using value_input_option avoids the 400 API error
        ws.append_row(row_data, value_input_option='USER_ENTERED')
        
        time.sleep(2) 
        st.rerun() 
    except Exception as e:
        st.sidebar.error(f"Error: {e}")

# --- MAIN PAGE ---
col_title, col_tip = st.columns([2, 1])
col_title.markdown("<h1>Readings Register</h1>", unsafe_allow_html=True)
col_tip.markdown('<div class="top-right-tip"><span class="vn-blue">Nhấn vào >>> để mở menu nhập liệu</span></div>', unsafe_allow_html=True)

if st.button("🔄 Refresh Data"):
    st.rerun()

raw_df = fetch_sheet_records()

col1, col2 = st.columns([1, 2])
filter_mode = col1.radio("Mode", ["Current Month", "Custom Range"], horizontal=True)
today = datetime.now().date()
start_date = today.replace(day=1) if "Month" in filter_mode else col2.date_input("Start", today.replace(day=1))
end_date = today if "Month" in filter_mode else col2.date_input("End", today)

if not raw_df.empty:
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], format='mixed', errors='coerce').dt.date
    filtered_df = raw_df[raw_df["ParsedDate"].notna()]
    filtered_df = filtered_df[(filtered_df["ParsedDate"] >= start_date) & (filtered_df["ParsedDate"] <= end_date)]
    
    if not filtered_df.empty:
        days_range = (end_date - start_date).days + 1
        summary = filtered_df.groupby("Name").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        summary["DaysRead"] = filtered_df.groupby("Name")["ParsedDate"].nunique().values
        summary["MissedDays"] = days_range - summary["DaysRead"]
        summary["Consistency %"] = ((summary["DaysRead"] / days_range) * 100).round(0).astype(int)
        
        # --- GRAPH ---
        st.write("### Reading Progress Tracking <span class='vn-blue'>(Theo Dõi Tiến Độ Đọc Kinh Thánh)</span>", unsafe_allow_html=True)
        
        fig = go.Figure()
        pastel_colors = ['#AEC6CF', '#90EE90', '#FDFD96', '#FFB347']
        
        metrics = [
            ("ChaptersRead", "Chapters", pastel_colors[0]),
            ("Sessions", "Sessions", pastel_colors[1]),
            ("DaysRead", "Days Read", pastel_colors[2]),
            ("MissedDays", "Missed Days", pastel_colors[3])
        ]
        
        for col, label, color in metrics:
            fig.add_trace(go.Bar(
                x=summary[col], y=summary['Name'], name=label, 
                orientation='h', marker_color=color, 
                text=summary[col], textposition='inside',
                textfont=dict(color='black', size=14)
            ))
        
        for i, row in summary.iterrows():
            total_val = row['ChaptersRead'] + row['Sessions'] + row['DaysRead'] + row['MissedDays']
            fig.add_annotation(y=row['Name'], x=total_val + 0.5, 
                               text=f"<b>{row['Consistency %']}%</b>", 
                               showarrow=False, xanchor='left', 
                               font=dict(color="#00F0FF", size=22))
        
        fig.update_layout(
            barmode='stack', plot_bgcolor='rgba(0,0,0,0)', 
            paper_bgcolor='rgba(0,0,0,0)', font_color="white", 
            showlegend=True, xaxis=dict(showgrid=False), yaxis=dict(showgrid=False)
        )
        st.plotly_chart(fig, use_container_width=True)
    
    st.write("### 📋 Shared Reflection Journal")
    st.dataframe(filtered_df.sort_values(by="Timestamp", ascending=False), use_container_width=True)
else:
    st.info("No data available.")

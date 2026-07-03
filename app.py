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
        .white-text { color: #ffffff !important; }
        .top-right-tip { text-align: right; font-size: 18px; font-weight: bold; margin-bottom: 5px; }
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
        return pd.DataFrame(data) if data else pd.DataFrame(columns=["Timestamp", "Name", "BibleReference", "ChaptersRead", "GodSpoke", "GodObey"])
    except Exception:
        return pd.DataFrame()

# --- SIDEBAR ---
st.sidebar.markdown("### 📝 <span class='white-text'>Đơn Nhập Liệu</span> <span class='vn-blue'>(Entry Form)</span>", unsafe_allow_html=True)

st.sidebar.markdown("<span class='white-text'>User</span> <span class='vn-blue'>(Người Dùng)</span>", unsafe_allow_html=True)
selected_name = st.sidebar.selectbox("", options=USERS, key="user_select")
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    malaysia_time = datetime.utcnow() + timedelta(hours=8)
    input_timestamp = malaysia_time.strftime("%Y-%m-%d %H:%M:%S")
    
    st.markdown("<span class='white-text'>Bible Reference</span> <span class='vn-blue'>(Tham Chiếu Kinh Thánh)</span>", unsafe_allow_html=True)
    reading_ref = st.text_input("", key="ref_input")
    
    st.markdown("<span class='white-text'>Total Chapters</span> <span class='vn-blue'>(Tổng Số Chương)</span>", unsafe_allow_html=True)
    chapters = st.number_input("", min_value=0, step=1, value=0, key="chap_input")
    
    st.markdown("<span class='white-text'>What God spoke</span> <span class='vn-blue'>(Điều Chúa phán)</span>", unsafe_allow_html=True)
    god_spoke = st.text_area("", key="spoke_input")
    
    st.markdown("<span class='white-text'>What to obey</span> <span class='vn-blue'>(Điều cần vâng lời)</span>", unsafe_allow_html=True)
    god_obey = st.text_area("", key="obey_input")
    
    submit_button = st.form_submit_button(label="Submit (Gửi)")

if submit_button:
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        # Ensure correct list size (7 items) to match sheet
        row_data = [str(input_timestamp), str(custom_name if selected_name=="Others" else selected_name), str(reading_ref), str(int(chapters)), str(god_spoke), str(god_obey), ""]
        ws.append_row(row_data, value_input_option='USER_ENTERED')
        time.sleep(2) 
        st.rerun() 
    except Exception as e:
        st.sidebar.error(f"Save failed")

# --- MAIN PAGE ---
col_title, col_tip = st.columns([2, 1])
col_title.markdown("<h1>Readings Register</h1>", unsafe_allow_html=True)
col_tip.markdown('<div class="top-right-tip"><span class="white-text">>>></span> <span class="vn-blue">Nhấn vào để mở menu</span></div>', unsafe_allow_html=True)

if st.button("🔄 Refresh Data"):
    st.rerun()

raw_df = fetch_sheet_records()

col1, col2 = st.columns([1, 2])
filter_mode = col1.radio("Mode", ["Current Month", "Custom Range"], horizontal=True)
today = datetime.now().date()
start_date = today.replace(day=1) if filter_mode == "Current Month" else col2.date_input("Start", today.replace(day=1))
end_date = today if filter_mode == "Current Month" else col2.date_input("End", today)

if not raw_df.empty:
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], format='mixed', errors='coerce').dt.date
    raw_df = raw_df[raw_df["ParsedDate"].notna()]
    filtered_df = raw_df[(raw_df["ParsedDate"] >= start_date) & (raw_df["ParsedDate"] <= end_date)]
    
    if not filtered_df.empty:
        # --- CALCULATIONS ---
        summary = filtered_df.groupby("Name").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        summary["DaysRead"] = filtered_df.groupby("Name")["ParsedDate"].nunique().values
        days_range = max(1, (end_date - start_date).days + 1)
        summary["MissedDays"] = max(0, days_range - summary["DaysRead"])
        summary["Consistency %"] = ((summary["DaysRead"] / days_range) * 100).round(0).astype(int)
        
        # --- CHART ---
        st.markdown("### <span class='white-text'>Reading Progress Tracking</span> <span class='vn-blue'>(Theo Dõi Tiến Độ)</span>", unsafe_allow_html=True)
        
        fig = go.Figure()
        pastel_colors = ['#AEC6CF', '#90EE90', '#FDFD96', '#FFB347']
        metrics = [
            ("ChaptersRead", "Total Chapters (Tổng Chương)", pastel_colors[0]),
            ("Sessions", "Sessions (Phiên Đọc)", pastel_colors[1]),
            ("DaysRead", "Days Read (Ngày Đọc)", pastel_colors[2]),
            ("MissedDays", "Missed Days (Ngày Thiếu)", pastel_colors[3])
        ]
        
        for col, label, color in metrics:
            fig.add_trace(go.Bar(
                x=summary[col], y=summary['Name'], name=label, 
                orientation='h', marker_color=color, 
                text=summary[col], textposition='inside',
                textfont=dict(color='black', size=14)
            ))
        
        # Legend Item for Consistency
        fig.add_trace(go.Scatter(x=[None], y=[None], mode='markers', name='Consistency (Sự Kiên Trì)', marker=dict(color='#00F0FF')))
        
        # Annotations
        for i, row in summary.iterrows():
            total_val = row['ChaptersRead'] + row['Sessions'] + row['DaysRead'] + row['MissedDays']
            fig.add_annotation(y=row['Name'], x=total_val + 0.5, 
                               text=f"<b>{row['Consistency %']}%</b>", 
                               showarrow=False, xanchor='left', 
                               font=dict(color="#00F0FF", size=20))
        
        fig.update_layout(
            barmode='stack', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', 
            font_color="white", showlegend=True, 
            legend=dict(orientation="h", yanchor="top", y=-0.25, xanchor="center", x=0.5),
            xaxis=dict(showgrid=False), yaxis=dict(showgrid=False)
        )
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("### 📋 <span class='white-text'>Shared Reflection Journal</span> <span class='vn-blue'>(Nhật Ký Phản Hồi)</span>", unsafe_allow_html=True)
        cols_to_show = ['Timestamp', 'Name', 'BibleReference', 'ChaptersRead', 'GodSpoke', 'GodObey']
        st.dataframe(filtered_df.sort_values(by="Timestamp", ascending=False)[cols_to_show], use_container_width=True)
    else:
        st.info("No data in this range.")
else:
    st.info("No data available.")

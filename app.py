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
        return pd.DataFrame(data) if data else pd.DataFrame(columns=["Timestamp", "Name", "BibleReference", "ChaptersRead", "GodSpoke", "GodObey", "Phone"])
    except Exception:
        return pd.DataFrame()

# --- SIDEBAR FORM ---
st.sidebar.markdown("### 📝 <span class='vn-blue'>(Đơn Nhập Liệu)</span>", unsafe_allow_html=True)
selected_name = st.sidebar.selectbox("<span class='vn-blue'>User (Người Dùng)</span>", options=USERS, key="user_select")
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    malaysia_time = datetime.utcnow() + timedelta(hours=8)
    input_timestamp = malaysia_time.strftime("%Y-%m-%d %H:%M:%S")
    
    reading_ref = st.text_input("<span class='vn-blue'>Bible Reference (Tham Chiếu Kinh Thánh)</span>", unsafe_allow_html=True)
    chapters = st.number_input("<span class='vn-blue'>Total Chapters (Tổng Số Chương)</span>", min_value=0, step=1, value=0, unsafe_allow_html=True)
    god_spoke = st.text_area("<span class='vn-blue'>What God spoke (Điều Chúa phán)</span>", unsafe_allow_html=True)
    god_obey = st.text_area("<span class='vn-blue'>What to obey (Điều cần vâng lời)</span>", unsafe_allow_html=True)
    submit_button = st.form_submit_button(label="<span class='vn-blue'>Submit (Gửi)</span>", unsafe_allow_html=True)

if submit_button:
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        # Keep list order to match your Sheet (Column G = Phone, now empty)
        row_data = [str(input_timestamp), str(custom_name if selected_name=="Others" else selected_name), str(reading_ref), str(int(chapters)), str(god_spoke), str(god_obey), ""]
        ws.append_row(row_data, value_input_option='USER_ENTERED')
        time.sleep(2) 
        st.rerun() 
    except Exception as e:
        st.sidebar.error(f"Error: {e}")

# --- MAIN PAGE ---
col_title, col_tip = st.columns([2, 1])
col_title.markdown("<h1>Readings Register</h1>", unsafe_allow_html=True)
col_tip.markdown('<div class="top-right-tip"><span class="vn-blue">>>> Nhấn vào để mở menu</span></div>', unsafe_allow_html=True)

if st.button("🔄 Refresh Data"):
    st.rerun()

raw_df = fetch_sheet_records()

if not raw_df.empty:
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], format='mixed', errors='coerce').dt.date
    raw_df = raw_df[raw_df["ParsedDate"].notna()]
    
    summary = raw_df.groupby("Name").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
    summary["DaysRead"] = raw_df.groupby("Name")["ParsedDate"].nunique().values
    days_range = 30 
    summary["MissedDays"] = days_range - summary["DaysRead"]
    summary["Consistency %"] = ((summary["DaysRead"] / days_range) * 100).round(0).astype(int)
    
    # --- CHART ---
    st.markdown("### Reading Progress Tracking <span class='vn-blue'>(Theo Dõi Tiến Độ)</span>", unsafe_allow_html=True)
    
    fig = go.Figure()
    pastel_colors = ['#AEC6CF', '#90EE90', '#FDFD96', '#FFB347']
    
    # Define Metrics with Vietnamese Names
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
    
    # Add Consistency Dummy Trace for Legend
    fig.add_trace(go.Scatter(x=[None], y=[None], mode='markers', name='Consistency (Sự Kiên Trì)', marker=dict(color='#00F0FF')))
    
    # Consistency Annotations (Large Font)
    for i, row in summary.iterrows():
        total_val = row['ChaptersRead'] + row['Sessions'] + row['DaysRead'] + row['MissedDays']
        fig.add_annotation(y=row['Name'], x=total_val + 0.5, 
                           text=f"<b>{row['Consistency %']}%</b>", 
                           showarrow=False, xanchor='left', 
                           font=dict(color="#00F0FF", size=24))
    
    fig.update_layout(
        barmode='stack', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', 
        font_color="white", showlegend=True, 
        legend=dict(orientation="h", yanchor="top", y=-0.25, xanchor="center", x=0.5),
        xaxis=dict(showgrid=False), yaxis=dict(showgrid=False)
    )
    st.plotly_chart(fig, use_container_width=True)
    
    st.write("### 📋 Shared Reflection Journal")
    st.dataframe(raw_df.sort_values(by="Timestamp", ascending=False), use_container_width=True)
else:
    st.info("No data available.")

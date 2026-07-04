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

# --- SIDEBAR ---
st.sidebar.markdown("### 📝 Entry Form")
st.sidebar.markdown("User <span class='vn-blue'>(Người Dùng)</span>", unsafe_allow_html=True)
selected_name = st.sidebar.selectbox(" ", options=USERS, key="u_sel")
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""

# The form now uses clear_on_submit=True, and I removed hardcoded 'value=' defaults 
# to ensure it wipes clean after submission.
with st.sidebar.form(key="reading_form", clear_on_submit=True):
    st.markdown("Bible Reference <span class='vn-blue'>(Tham Chiếu)</span>", unsafe_allow_html=True)
    reading_ref = st.text_input("", key="ref_in")
    
    st.markdown("Total Chapters <span class='vn-blue'>(Tổng Chương)</span>", unsafe_allow_html=True)
    chapters = st.number_input("", min_value=0, step=1, key="chap_in")
    
    st.markdown("What God spoke <span class='vn-blue'>(Điều Chúa phán)</span>", unsafe_allow_html=True)
    god_spoke = st.text_area("", key="spoke_in")
    
    st.markdown("What to obey <span class='vn-blue'>(Điều cần vâng lời)</span>", unsafe_allow_html=True)
    god_obey = st.text_area("", key="obey_in")
    
    submit_button = st.form_submit_button(label="Submit (Gửi)")

if submit_button:
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        now = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
        
        # Exact 7-column sync (Timestamp, Name, Ref, Chaps, Spoke, Obey, Phone)
        ws.append_row([now, (custom_name if selected_name=="Others" else selected_name), reading_ref, str(chapters), god_spoke, god_obey, ""], value_input_option='USER_ENTERED')
        st.success("Entry Saved!")
        time.sleep(1)
        st.rerun() 
    except Exception as e:
        st.sidebar.error(f"Save error: {e}")

# --- MAIN PAGE ---
st.markdown("<h1>Readings Register</h1>", unsafe_allow_html=True)

if st.button("🔄 Refresh Data"):
    st.rerun()

col1, col2 = st.columns([1, 2])
filter_mode = col1.radio("Mode", ["Current Month", "Custom Range"], horizontal=True)
today = datetime.now().date()
start_date = today.replace(day=1) if filter_mode == "Current Month" else col2.date_input("Start", today.replace(day=1))
end_date = today if filter_mode == "Current Month" else col2.date_input("End", today)

raw_df = fetch_sheet_records()

if not raw_df.empty and 'Timestamp' in raw_df.columns:
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], format='mixed', errors='coerce').dt.date
    filtered_df = raw_df[(raw_df["ParsedDate"] >= start_date) & (raw_df["ParsedDate"] <= end_date)]
    
    if not filtered_df.empty:
        # Metrics
        summary = filtered_df.groupby("Name").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        summary["DaysRead"] = filtered_df.groupby("Name")["ParsedDate"].nunique().values
        days_range = max(1, (end_date - start_date).days + 1)
        summary["MissedDays"] = max(0, days_range - summary["DaysRead"])
        summary["Consistency %"] = ((summary["DaysRead"] / days_range) * 100).round(0).astype(int)
        
        # Chart
        st.markdown("### Reading Progress Tracking <span class='vn-blue'>(Theo Dõi Tiến Độ)</span>", unsafe_allow_html=True)
        fig = go.Figure()
        pastel = ['#AEC6CF', '#90EE90', '#FDFD96', '#FFB347']
        metrics = [("ChaptersRead", "Chapters", pastel[0]), ("Sessions", "Sessions", pastel[1]), ("DaysRead", "Days", pastel[2]), ("MissedDays", "Missed", pastel[3])]
        
        for col, label, color in metrics:
            fig.add_trace(go.Bar(x=summary[col], y=summary['Name'], name=label, orientation='h', marker_color=color, text=summary[col], textposition='inside'))
        
        fig.update_layout(barmode='stack', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font_color="white", showlegend=True, legend=dict(orientation="h", yanchor="top", y=-0.25, xanchor="center", x=0.5), xaxis=dict(showgrid=False), yaxis=dict(showgrid=False))
        st.plotly_chart(fig, use_container_width=True)
        
        # --- JOURNAL (With Scroll & Omitted Phone) ---
        st.markdown("### 📋 Shared Reflection Journal", unsafe_allow_html=True)
        
        # Display DataFrame with fixed height (400px) for scrolling
        # Only selecting required columns to omit Phone
        display_cols = ['Timestamp', 'Name', 'BibleReference', 'ChaptersRead', 'GodSpoke', 'GodObey']
        st.dataframe(filtered_df.sort_values(by="Timestamp", ascending=False)[display_cols], use_container_width=True, height=400)
    else:
        st.info("No data in this range.")
else:
    st.info("No data available.")

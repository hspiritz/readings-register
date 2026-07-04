import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import gspread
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

# --- CALLBACK FUNCTION ---
def save_data():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        now = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
        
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

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    reading_ref = st.text_input("Bible Reference (Tham Chiếu)", key="ref_in")
    chapters = st.number_input("Total Chapters (Tổng Chương)", min_value=0, step=1, key="chap_in")
    god_spoke = st.text_area("What God spoke (Điều Chúa phán)", key="spoke_in")
    god_obey = st.text_area("What to obey (Điều cần vâng lời)", key="obey_in")
    submit_button = st.form_submit_button(label="Submit (Gửi)", on_click=save_data)

# Status handling
if "status" in st.session_state:
    if st.session_state.status == "success":
        st.sidebar.success("Entry Saved!")
        st.session_state.status = None

# --- MAIN PAGE ---
st.title("Readings Register")

if st.button("🔄 Refresh Data"):
    st.rerun()

# --- DATE FILTER ---
col1, col2 = st.columns([1, 2])
start_date = col1.date_input("Start Date", datetime.now().replace(day=1))
end_date = col2.date_input("End Date", datetime.now())

# --- DATA FETCHING ---
def fetch_sheet_records():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register") 
        return pd.DataFrame(ws.get_all_records())
    except:
        return pd.DataFrame()

raw_df = fetch_sheet_records()

if not raw_df.empty and 'Timestamp' in raw_df.columns:
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], format='mixed', errors='coerce').dt.date
    filtered_df = raw_df[(raw_df["ParsedDate"] >= start_date) & (raw_df["ParsedDate"] <= end_date)]
    
    if not filtered_df.empty:
        # --- CALCULATE METRICS ---
        summary = filtered_df.groupby("Name").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        summary["DaysRead"] = filtered_df.groupby("Name")["ParsedDate"].nunique().values
        days_range = max(1, (end_date - start_date).days + 1)
        summary["MissedDays"] = max(0, days_range - summary["DaysRead"])
        
        # --- STACKED PROGRESS CHART ---
        st.markdown("### Reading Progress Tracking <span class='vn-blue'>(Theo Dõi Tiến Độ)</span>", unsafe_allow_html=True)
        fig = go.Figure()
        colors = ['#AEC6CF', '#90EE90', '#FDFD96', '#FFB347']
        metrics = [("ChaptersRead", "Chapters", colors[0]), ("Sessions", "Sessions", colors[1]), ("DaysRead", "Days", colors[2]), ("MissedDays", "Missed", colors[3])]
        
        for col, label, color in metrics:
            fig.add_trace(go.Bar(x=summary[col], y=summary['Name'], name=label, orientation='h', marker_color=color, text=summary[col], textposition='inside'))
        
        fig.update_layout(barmode='stack', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font_color="white", showlegend=True, legend=dict(orientation="h", yanchor="top", y=-0.25, xanchor="center", x=0.5), xaxis=dict(showgrid=False), yaxis=dict(showgrid=False))
        st.plotly_chart(fig, use_container_width=True)
        
        # --- JOURNAL ---
        st.markdown("### 📋 Shared Reflection Journal", unsafe_allow_html=True)
        st.dataframe(filtered_df.sort_values(by="Timestamp", ascending=False)[['Timestamp', 'Name', 'BibleReference', 'ChaptersRead', 'GodSpoke', 'GodObey']], use_container_width=True, height=400)
    else:
        st.info("No data in this range.")
else:
    st.info("No data available.")

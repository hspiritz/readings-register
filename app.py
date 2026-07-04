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
        h1, h2, h3 { color: #00F0FF !important; }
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
        
        row_data = [now, st.session_state.u_sel, st.session_state.ref_in, str(st.session_state.chap_in), st.session_state.spoke_in, st.session_state.obey_in, ""]
        ws.append_row(row_data, value_input_option='USER_ENTERED')
        st.cache_data.clear()
        st.session_state.status = "success"
    except Exception as e:
        st.session_state.status = f"error: {e}"

# --- SIDEBAR ---
st.sidebar.title("Entry Form")
st.sidebar.selectbox("User (Người Dùng)", options=USERS, key="u_sel")
with st.sidebar.form(key="reading_form", clear_on_submit=True):
    st.text_input("Bible Reference (Tham Chiếu)", key="ref_in")
    st.number_input("Total Chapters (Tổng Chương)", min_value=0, step=1, key="chap_in")
    st.text_area("What God spoke (Điều Chúa phán)", key="spoke_in")
    st.text_area("What to obey (Điều cần vâng lời)", key="obey_in")
    st.form_submit_button(label="Submit (Gửi)", on_click=save_data)

if "status" in st.session_state and st.session_state.status == "success":
    st.sidebar.success("Entry Saved!")
    st.session_state.status = None

# --- MAIN PAGE ---
st.title("Readings Register")

if st.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()

col1, col2 = st.columns([1, 2])
start_date = col1.date_input("Start Date", datetime.now().replace(day=1))
end_date = col2.date_input("End Date", datetime.now())

@st.cache_data(ttl=60)
def fetch_sheet_records():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register") 
        df = pd.DataFrame(ws.get_all_records())
        if 'Name' in df.columns: df = df.rename(columns={'Name': 'User'})
        return df
    except:
        return pd.DataFrame()

df = fetch_sheet_records()

if not df.empty and 'Timestamp' in df.columns:
    df["ParsedDate"] = pd.to_datetime(df["Timestamp"], format='mixed', errors='coerce').dt.date
    filtered_df = df[(df["ParsedDate"] >= start_date) & (df["ParsedDate"] <= end_date)].copy()
    
    st.markdown("### 📋 Shared Reflection Journal", unsafe_allow_html=True)
    if not filtered_df.empty:
        # Display
        display_map = {'Timestamp':'Time', 'User':'User', 'BibleReference':'Ref', 'ChaptersRead':'Chaps', 'GodSpoke':'Spoke', 'GodObey':'Obey'}
        st.dataframe(filtered_df.rename(columns=display_map).sort_values(by="Time", ascending=False), use_container_width=True, height=400)

        # CHART
        st.markdown("### 📊 Reading Progress Tracking", unsafe_allow_html=True)
        # FORCE CLEAN SUMMARY
        summary = filtered_df.groupby("User").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        summary["DaysRead"] = filtered_df.groupby("User")["ParsedDate"].nunique().values
        days_range = max(1, (end_date - start_date).days + 1)
        summary["MissedDays"] = max(0, days_range - summary["DaysRead"])
        summary["Consistency %"] = ((summary["DaysRead"] / days_range) * 100).round(0)
        
        # EXPLICIT TRACES (Safer than looping)
        fig = go.Figure()
        fig.add_trace(go.Bar(x=summary["ChaptersRead"], y=summary["User"], name="Chapters", orientation='h', marker_color='#AEC6CF'))
        fig.add_trace(go.Bar(x=summary["Sessions"], y=summary["User"], name="Sessions", orientation='h', marker_color='#90EE90'))
        fig.add_trace(go.Bar(x=summary["DaysRead"], y=summary["User"], name="Days", orientation='h', marker_color='#FDFD96'))
        fig.add_trace(go.Bar(x=summary["MissedDays"], y=summary["User"], name="Missed", orientation='h', marker_color='#FFB347'))
        fig.add_trace(go.Bar(x=summary["Consistency %"], y=summary["User"], name="Consistency %", orientation='h', marker_color='#00F0FF'))
        
        fig.update_layout(barmode='stack', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font_color="white")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No entries found.")
else:
    st.info("No data available.")

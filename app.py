import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import gspread
import calendar
from datetime import datetime, timedelta

# --- PAGE CONFIG ---
st.set_page_config(page_title="Readings Register", layout="wide")

# --- CSS STYLING ---
st.markdown("""
    <style>
        .stApp { background-color: #1e120b; color: #ffffff; }
        [data-testid="stSidebar"] { background-color: #2c1d16; }
        h1, h2, h3 { color: #00F0FF !important; }
    </style>
""", unsafe_allow_html=True)

# --- CONFIG ---
SHEET_URL = "https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing"
USERS = ["Katelyn", "Thoa", "Ruth", "Sarah", "Tham", "Tina", "Hannah", "hs", "Others"]

# --- CALLBACK ---
def save_data():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        now = (datetime.utcnow() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")
        
        # Name Logic
        name = st.session_state.u_sel
        if name == "Others":
            name = st.session_state.other_name_in if st.session_state.get("other_name_in") else "Others"
            
        row_data = [now, name, st.session_state.ref_in, str(st.session_state.chap_in), st.session_state.spoke_in, st.session_state.obey_in, ""]
        ws.append_row(row_data, value_input_option='USER_ENTERED')
        st.session_state.status = "success"
    except Exception as e:
        st.error(f"Save Error: {e}")

# --- SIDEBAR ---
st.sidebar.title("Entry Form (Nhập Dữ Liệu)")
u_sel = st.sidebar.selectbox("User (Người Dùng)", options=USERS, key="u_sel")
if u_sel == "Others":
    st.sidebar.text_input("New Name (Tên Mới)", key="other_name_in")

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    st.text_input("Bible Ref (Tham Chiếu)", key="ref_in")
    st.number_input("Chapters (Chương)", min_value=0, step=1, key="chap_in")
    st.text_area("What God spoke (Chúa phán)", key="spoke_in")
    st.text_area("To obey (Cần vâng lời)", key="obey_in")
    st.form_submit_button(label="Submit (Gửi)", on_click=save_data)

# --- MAIN PAGE ---
st.title("Readings Register (Sổ Đọc Kinh Thánh)")

if st.button("Refresh Page (Làm Mới)"):
    st.rerun()

# --- DATA FETCHING (No Caching = Always Fresh) ---
def fetch_data():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        df = pd.DataFrame(sh.worksheet("readings-register").get_all_records())
        if 'Name' in df.columns: df = df.rename(columns={'Name': 'User'})
        
        # Data Sanitization
        df['ChaptersRead'] = pd.to_numeric(df['ChaptersRead'], errors='coerce').fillna(0)
        df['Timestamp'] = pd.to_datetime(df['Timestamp'], format='mixed', errors='coerce')
        df['ParsedDate'] = df['Timestamp'].dt.date
        return df
    except:
        return pd.DataFrame()

df = fetch_data()

if not df.empty:
    # --- 1. JOURNAL ---
    st.subheader("Reflection Journal (Nhật Ký)")
    # Columns to show (Phone and ParsedDate omitted)
    cols_to_show = ['Timestamp', 'User', 'BibleReference', 'ChaptersRead', 'GodSpoke', 'GodObey']
    st.dataframe(df.sort_values(by="Timestamp", ascending=False).head(10)[cols_to_show], use_container_width=True)

    # --- 2. PROGRESS TRACKING ---
    st.subheader("Progress Tracking (Tiến Độ)")
    # Calculate days in current month automatically
    now = datetime.now()
    days_in_month = calendar.monthrange(now.year, now.month)[1]
    
    summary = df.groupby("User").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
    summary["DaysRead"] = df.groupby("User")["ParsedDate"].nunique().values
    summary["MissedDays"] = max(0, days_in_month - summary["DaysRead"])
    
    # Static Chart Traces (Prevents ambiguity errors)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=summary["ChaptersRead"], y=summary["User"], name="Chapters", orientation='h', text=summary["ChaptersRead"].astype(int), textposition='inside'))
    fig.add_trace(go.Bar(x=summary["Sessions"], y=summary["User"], name="Sessions", orientation='h', text=summary["Sessions"], textposition='inside'))
    fig.add_trace(go.Bar(x=summary["DaysRead"], y=summary["User"], name="Days Read", orientation='h', text=summary["DaysRead"].astype(int), textposition='inside'))
    fig.add_trace(go.Bar(x=summary["MissedDays"], y=summary["User"], name="Missed", orientation='h', text=summary["MissedDays"].astype(int), textposition='inside'))
    
    fig.update_layout(barmode='stack', margin=dict(t=20, b=20, l=0, r=0), font_color="white", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig, use_container_width=True)
    
    # --- 3. CONSISTENCY ---
    st.subheader("Consistency % (Tỷ Lệ)")
    summary["Consistency"] = ((summary["DaysRead"] / days_in_month) * 100).round(0).astype(int).astype(str) + "%"
    st.dataframe(summary.set_index("User")[["Consistency"]].transpose(), use_container_width=True)
    
else:
    st.write("No data found.")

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
        .consistency-text { font-size: 24px; color: #00F0FF; font-weight: bold; }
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
        row_data = [now, st.session_state.u_sel, st.session_state.ref_in, str(st.session_state.chap_in), st.session_state.spoke_in, st.session_state.obey_in, ""]
        ws.append_row(row_data, value_input_option='USER_ENTERED')
        st.cache_data.clear()
        st.session_state.status = "success"
    except Exception as e:
        st.error(f"Save Error: {e}")

# --- SIDEBAR ---
st.sidebar.title("Entry Form (Nhập Dữ Liệu)")
st.sidebar.selectbox("User (Người Dùng)", options=USERS, key="u_sel")
with st.sidebar.form(key="reading_form", clear_on_submit=True):
    st.text_input("Bible Reference (Tham Chiếu)", key="ref_in")
    st.number_input("Total Chapters (Tổng Chương)", min_value=0, step=1, key="chap_in")
    st.text_area("What God spoke (Điều Chúa phán)", key="spoke_in")
    st.text_area("To obey (Điều cần vâng lời)", key="obey_in")
    st.form_submit_button(label="Submit (Gửi)", on_click=save_data)

# --- MAIN PAGE ---
st.title("Readings Register (Sổ Đọc Kinh Thánh)")

if st.button("Refresh Page (Làm Mới)"):
    st.cache_data.clear()
    st.rerun()

@st.cache_data(ttl=60)
def fetch_data():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        df = pd.DataFrame(sh.worksheet("readings-register").get_all_records())
        if 'Name' in df.columns: df = df.rename(columns={'Name': 'User'})
        return df
    except:
        return pd.DataFrame()

df = fetch_data()

if not df.empty and 'Timestamp' in df.columns:
    df["ParsedDate"] = pd.to_datetime(df["Timestamp"], format='mixed', errors='coerce').dt.date
    
    # 1. JOURNAL
    with st.container():
        st.subheader("Reflection Journal (Nhật Ký)")
        # Omit 'Phone' and 'ParsedDate' by selecting columns explicitly
        display_cols = ['Timestamp', 'User', 'BibleReference', 'ChaptersRead', 'GodSpoke', 'GodObey']
        st.dataframe(df.sort_values(by="Timestamp", ascending=False)[display_cols].tail(10), use_container_width=True)

    # 2. PROGRESS TRACKING
    with st.container():
        st.subheader("Progress Tracking (Tiến Độ)")
        summary = df.groupby("User").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        summary["DaysRead"] = df.groupby("User")["ParsedDate"].nunique().values
        summary["MissedDays"] = max(0, 30 - summary["DaysRead"])
        
        fig = go.Figure()
        fig.add_trace(go.Bar(x=summary["ChaptersRead"], y=summary["User"], name="Chapters", orientation='h', marker_color='#AEC6CF', text=summary["ChaptersRead"], textposition='inside'))
        fig.add_trace(go.Bar(x=summary["Sessions"], y=summary["User"], name="Sessions", orientation='h', marker_color='#90EE90', text=summary["Sessions"], textposition='inside'))
        fig.add_trace(go.Bar(x=summary["DaysRead"], y=summary["User"], name="Days", orientation='h', marker_color='#FDFD96', text=summary["DaysRead"], textposition='inside'))
        fig.add_trace(go.Bar(x=summary["MissedDays"], y=summary["User"], name="Missed", orientation='h', marker_color='#FFB347', text=summary["MissedDays"], textposition='inside'))
        
        fig.update_layout(barmode='stack', plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', font_color="white", margin=dict(t=10, b=0, l=0, r=0))
        st.plotly_chart(fig, use_container_width=True)

    # 3. CONSISTENCY (Using static HTML for styling)
    with st.container():
        st.subheader("Consistency % (Tỷ Lệ)")
        cons_val = ((summary["DaysRead"] / 30) * 100).round(0).astype(int)
        cols = st.columns(len(summary))
        for i, user in enumerate(summary["User"]):
            cols[i].markdown(f"**{user}**<br><p class='consistency-text'>{cons_val[i]}%</p>", unsafe_allow_html=True)
else:
    st.write("No data found.")

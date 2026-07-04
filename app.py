import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import gspread
from datetime import datetime, timedelta

# --- PAGE CONFIG ---
st.set_page_config(page_title="Readings Register", layout="wide")

# --- CONFIG ---
SHEET_URL = "https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing"
USERS = ["Katelyn", "Thoa", "Ruth", "Sarah", "Tham", "Tina", "Hannah", "hs", "Others"]

# --- CALLBACK (Do NOT put UI code here) ---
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
        st.error(f"Error: {e}")

# --- SIDEBAR ---
st.sidebar.title("Entry Form")
st.sidebar.selectbox("User (Người Dùng)", options=USERS, key="u_sel")
with st.sidebar.form(key="reading_form", clear_on_submit=True):
    st.text_input("Bible Ref (Tham Chiếu)", key="ref_in")
    st.number_input("Chapters (Chương)", min_value=0, step=1, key="chap_in")
    st.text_area("What God spoke (Chúa phán)", key="spoke_in")
    st.text_area("To obey (Cần vâng lời)", key="obey_in")
    st.form_submit_button(label="Submit (Gửi)", on_click=save_data)

# --- MAIN PAGE (Static Anchor Pattern) ---
st.title("Readings Register")

if st.button("Refresh Page"):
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
    st.subheader("Reflection Journal")
    st.dataframe(df.sort_values(by="Timestamp", ascending=False).tail(10), use_container_width=True)

    # 2. PROGRESS (Calculated once, then plotted)
    st.subheader("Progress Tracking")
    summary = df.groupby("User").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
    summary["DaysRead"] = df.groupby("User")["ParsedDate"].nunique().values
    summary["MissedDays"] = 30 - summary["DaysRead"]
    
    fig = go.Figure()
    fig.add_trace(go.Bar(x=summary["ChaptersRead"], y=summary["User"], name="Chapters", orientation='h'))
    fig.add_trace(go.Bar(x=summary["Sessions"], y=summary["User"], name="Sessions", orientation='h'))
    fig.add_trace(go.Bar(x=summary["DaysRead"], y=summary["User"], name="Days Read", orientation='h'))
    fig.add_trace(go.Bar(x=summary["MissedDays"], y=summary["User"], name="Missed", orientation='h'))
    fig.update_layout(barmode='stack', margin=dict(t=20, b=20, l=0, r=0))
    st.plotly_chart(fig, use_container_width=True)
    
    # 3. CONSISTENCY (Simple text output, avoids table loop)
    st.subheader("Consistency %")
    summary["Consistency"] = ((summary["DaysRead"] / 30) * 100).round(0).astype(int).astype(str) + "%"
    st.dataframe(summary.set_index("User")[["Consistency"]].transpose(), use_container_width=True)
else:
    st.write("No data found.")

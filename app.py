import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import gspread
import time
from datetime import datetime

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

# --- DATA FETCHING (No Caching - Forces Live Data) ---
def fetch_sheet_records():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        worksheet = sh.worksheet("readings-register") 
        data = worksheet.get_all_records()
        return pd.DataFrame(data) if data else pd.DataFrame(columns=["Timestamp", "Name", "BibleReference", "ChaptersRead", "GodSpoke", "GodObey", "Phone"])
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return pd.DataFrame()

# --- SIDEBAR FORM ---
st.sidebar.markdown("### 📝 Entry Form <span class='vn-blue'>(Đơn Nhập Liệu)</span>", unsafe_allow_html=True)
selected_name = st.sidebar.selectbox("User", options=USERS, key="user_select")
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    input_timestamp = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
    reading_ref = st.text_input("Bible Reference")
    chapters = st.number_input("Chapters", min_value=0, step=1, value=0)
    god_spoke = st.text_area("What God spoke / Điều Chúa phán")
    god_obey = st.text_area("What to obey God / Điều cần vâng lời")
    submit_button = st.form_submit_button(label="Submit / Gửi")

if submit_button:
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        ws = sh.worksheet("readings-register")
        ws.append_row([input_timestamp, custom_name if selected_name=="Others" else selected_name, reading_ref, int(chapters), god_spoke, god_obey, ""])
        
        # --- THE FIX ---
        # Allow Google Sheets 2 seconds to index the row before reloading
        time.sleep(2)
        # Rerun forces the app to restart and re-run fetch_sheet_records() immediately
        st.rerun() 
    except Exception as e:
        st.sidebar.error(f"Save failed: {e}")

# --- MAIN PAGE ---
# Always fetch live data
raw_df = fetch_sheet_records()

st.markdown("<h1>📚 Readings Register</h1>", unsafe_allow_html=True)

col1, col2 = st.columns([1, 2])
filter_mode = col1.radio("Mode", ["Current Month", "Custom Range"], horizontal=True)
today = datetime.now().date()
start_date = today.replace(day=1) if "Month" in filter_mode else col2.date_input("Start", today.replace(day=1))
end_date = today if "Month" in filter_mode else col2.date_input("End", today)

if not raw_df.empty:
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], format='mixed', errors='coerce').dt.date
    filtered_df = raw_df[(raw_df["ParsedDate"] >= start_date) & (raw_df["ParsedDate"] <= end_date)]
    
    if not filtered_df.empty:
        # --- CALCULATIONS ---
        days_range = (end_date - start_date).days + 1
        summary = filtered_df.groupby("Name").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        summary["DaysRead"] = filtered_df.groupby("Name")["ParsedDate"].nunique().values
        summary["MissedDays"] = days_range - summary["DaysRead"]
        summary["Consistency %"] = ((summary["DaysRead"] / days_range) * 100).round(0).astype(int)
        
        # --- CUSTOM GRAPH (COUNTS IN STACK, % AS TEXT OUTSIDE) ---
        fig = go.Figure()

        # Add Stacked Bars (Counts)
        metrics_to_plot = [
            ("ChaptersRead", "Chapters", "#4169E1"),
            ("Sessions", "Sessions", "#32CD32"),
            ("DaysRead", "Days Read", "#FFD700"),
            ("MissedDays", "Missed Days", "#FF00FF")
        ]

        for col_name, display_name, color in metrics_to_plot:
            fig.add_trace(go.Bar(
                x=summary[col_name], y=summary['Name'], 
                name=display_name, orientation='h',
                marker_color=color,
                text=summary[col_name], textposition='inside'
            ))

        # Add Percentage Text (Outside/End)
        for i, row in summary.iterrows():
            fig.add_annotation(
                y=row['Name'],
                x=(row['ChaptersRead'] + row['Sessions'] + row['DaysRead'] + row['MissedDays']),
                text=f"  {row['Consistency %']}%",
                showarrow=False,
                xanchor='left',
                font=dict(size=14, color="white")
            )

        fig.update_layout(
            barmode='stack', 
            plot_bgcolor='rgba(0,0,0,0)', 
            paper_bgcolor='rgba(0,0,0,0)', 
            font_color="white",
            showlegend=True,
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=False)
        )
        
        st.write("### 📊 Activity Summary")
        st.plotly_chart(fig, use_container_width=True)
    
    st.write("### 📋 Shared Reflection Journal")
    st.dataframe(filtered_df.sort_values(by="ParsedDate", ascending=False), use_container_width=True)
else:
    st.info("No data available.")

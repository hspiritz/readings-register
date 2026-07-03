import streamlit as st
import pandas as pd
import plotly.express as px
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

# --- DATA FETCHING ---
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
        time.sleep(2) # Give Google Sheets 2 seconds to process the new data
        st.rerun() 
    except Exception as e:
        st.sidebar.error(f"Save failed: {e}")

# --- MAIN PAGE ---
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
        days_range = (end_date - start_date).days + 1
        summary = filtered_df.groupby("Name").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        summary["DaysRead"] = filtered_df.groupby("Name")["ParsedDate"].nunique().values
        summary["MissedDays"] = days_range - summary["DaysRead"]
        summary["Consistency %"] = ((summary["DaysRead"] / days_range) * 100).round(1)
        
        # Prepare Chart Data
        melted = summary.melt(id_vars="Name", value_vars=["ChaptersRead", "Sessions", "DaysRead", "MissedDays"], var_name="Metric", value_name="Value")
        
        # Create a custom label column that appends the consistency % to the MissedDays bar
        melted["LabelText"] = melted["Value"].astype(str)
        for i, row in melted.iterrows():
            if row["Metric"] == "MissedDays":
                consistency = summary.loc[summary["Name"] == row["Name"], "Consistency %"].values[0]
                melted.at[i, "LabelText"] = f"{int(row['Value'])} ({consistency}%)"

        st.write("### 📊 Activity Summary")
        fig = px.bar(melted, x="Value", y="Name", color="Metric", orientation='h', barmode="stack", text="LabelText")
        fig.update_traces(textposition='inside')
        st.plotly_chart(fig, use_container_width=True)
    
    st.write("### 📋 Shared Reflection Journal")
    st.dataframe(filtered_df.sort_values(by="ParsedDate", ascending=False), use_container_width=True)
else:
    st.info("No data available.")

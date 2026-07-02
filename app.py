import streamlit as st
import pandas as pd
import plotly.express as px
import gspread
import os
from datetime import datetime, timedelta

# --- PAGE CONFIG ---
st.set_page_config(page_title="Readings Register", layout="wide")

# --- DATA FETCHING ---
@st.cache_data(ttl=60)
def fetch_sheet_records():
    try:
        # Check Cloud Secrets
        if "gcp_service_account" in st.secrets:
            gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
            source = "Secrets Manager"
        # Check Local File
        elif os.path.exists('credentials.json'):
            gc = gspread.service_account(filename='credentials.json')
            source = "Local JSON"
        else:
            return pd.DataFrame(), None, "No Credentials Found (Neither Secrets nor JSON)"
            
        sh = gc.open_by_url("https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing")
        worksheet = sh.worksheet("readings-register") 
        data = worksheet.get_all_records()
        df = pd.DataFrame(data) if data else pd.DataFrame(columns=["Timestamp", "Name", "BibleReference", "ChaptersRead", "GodSpoke", "GodObey", "Phone"])
        return df, worksheet, f"Loaded via {source}"
    except Exception as e:
        return pd.DataFrame(), None, f"Error: {e}"

raw_df, target_worksheet, status_msg = fetch_sheet_records()

# --- UI ---
st.title("📚 Readings Register")
st.sidebar.write(f"**Connection Status:** {status_msg}")

# --- FILTERING ---
col1, col2 = st.columns([1, 2])
filter_mode = col1.radio("Mode", ["Last 90 Days", "Current Month", "Custom Range"], horizontal=True)

today = datetime.now().date()
if "90" in filter_mode:
    start_date = today - timedelta(days=90)
    end_date = today
elif "Month" in filter_mode:
    start_date = today.replace(day=1)
    end_date = today
else:
    start_date = col2.date_input("Start Date", today - timedelta(days=30))
    end_date = col2.date_input("End Date", today)

if not raw_df.empty:
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], format='mixed', errors='coerce').dt.date
    filtered_df = raw_df[(raw_df["ParsedDate"] >= start_date) & (raw_df["ParsedDate"] <= end_date)]
    
    if not filtered_df.empty:
        st.write(f"### 📊 User Statistics ({start_date} to {end_date})")
        summary = filtered_df.groupby("Name").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        melted = summary.melt(id_vars="Name", value_vars=["ChaptersRead", "Sessions"], var_name="Metric", value_name="Value")
        fig = px.bar(melted, x="Value", y="Name", color="Metric", orientation='h', barmode="stack")
        st.plotly_chart(fig, use_container_width=True)
        
        st.write("### 📋 Recent Entries")
        st.dataframe(filtered_df.sort_values(by="ParsedDate", ascending=False), use_container_width=True)
    else:
        st.info("No entries found for this date range. Try 'Custom Range' to see your older data.")
else:
    st.error("Sheet is empty or connection failed.")

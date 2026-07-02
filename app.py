import streamlit as st
import pandas as pd
import plotly.express as px
import gspread
import os
from datetime import datetime

# --- PAGE CONFIG ---
st.set_page_config(page_title="Readings Register", layout="wide")

# --- CSS STYLING ---
st.markdown("""
    <style>
        .stApp { background-color: #1e120b; color: #ffffff; }
        [data-testid="stSidebar"] { background-color: #2c1d16; border-right: 1px solid #422d22; }
        h1 { font-size: 22px !important; margin-top: -30px !important; }
        .vn-blue { color: #00F0FF !important; }
        .blue-divider { border: 0; height: 1px; background: #00F0FF; margin: 10px 0 !important; }
    </style>
""", unsafe_allow_html=True)

# --- GLOBALS ---
USER_DIRECTORY = {"Katelyn": "+60193763635", "Thoa": "+601155080892", "Ruth": "+60183668919", "Sarah": "+60168412926", "Tham": "+60169159217", "Tina": "+601121103011", "Hannah": "+60182499896", "hs": "+60122193637"}
all_users = list(USER_DIRECTORY.keys())

# --- DATA FETCHING ---
@st.cache_data(ttl=60)
def fetch_sheet_records():
    try:
        if "gcp_service_account" in st.secrets:
            gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        else:
            file_path = '/Users/hoksengho/ReadingApp2.0/credentials.json'
            if not os.path.exists(file_path): return pd.DataFrame(), None
            gc = gspread.service_account(filename=file_path)
            
        sh = gc.open_by_url("https://docs.google.com/spreadsheets/d/1iPxF9ftWROX-_BbBBGKC3rkgRn5QcCIrvcbB3jVoH1g/edit?usp=sharing")
        worksheet = sh.get_worksheet(0)
        return pd.DataFrame(worksheet.get_all_records()), worksheet
    except Exception as e:
        st.error(f"Connection Error: {e}")
        return pd.DataFrame(), None

raw_df, target_worksheet = fetch_sheet_records()

# --- SIDEBAR ---
st.sidebar.markdown("### 📝 Entry Form <span class='vn-blue'>(Đơn Nhập Liệu)</span>", unsafe_allow_html=True)
selected_name = st.sidebar.selectbox("User", options=all_users + ["Others"], key="user_select")
custom_name = st.sidebar.text_input("Name (Họ và Tên)") if selected_name == "Others" else ""
custom_phone = st.sidebar.text_input("Phone (Số điện thoại)") if selected_name == "Others" else ""

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    input_timestamp = st.text_input("Date & Time", value=datetime.now().strftime("%d-%m-%Y %H:%M:%S"))
    reading_ref = st.text_input("Bible Reference")
    chapters = st.number_input("Chapters", min_value=0, step=1, value=0)
    god_spoke = st.text_area("What God spoke / Điều Chúa phán")
    god_obey = st.text_area("What to obey God / Điều cần vâng lời")
    submit_button = st.form_submit_button(label="Submit / Gửi")

if submit_button:
    if target_worksheet is None: st.sidebar.error("Database connection failed.")
    else:
        name_val = custom_name if selected_name=="Others" else selected_name
        phone_val = custom_phone if selected_name=="Others" else USER_DIRECTORY.get(selected_name, "")
        target_worksheet.append_row([input_timestamp, name_val, reading_ref, int(chapters), god_spoke, god_obey, phone_val])
        st.cache_data.clear()
        st.rerun()

# --- MAIN PAGE ---
st.markdown("<h1>📚 Readings Register</h1>", unsafe_allow_html=True)
today = datetime.now().date()
c1, c2 = st.columns([1, 1.5])
filter_mode = c2.radio("Mode", ["Current Month", "Custom Range"], horizontal=True)
start = today.replace(day=1) if "Month" in filter_mode else st.date_input("Start", today.replace(day=1))
end = today if "Month" in filter_mode else st.date_input("End", today)

st.markdown("<hr class='blue-divider'>", unsafe_allow_html=True)

# PROCESS DATA
calc_df = pd.DataFrame()
if not raw_df.empty:
    # KEY FIX: dayfirst=True ensures 19/06 is read as June 19th
    raw_df["ParsedDate"] = pd.to_datetime(raw_df["Timestamp"], dayfirst=True, errors='coerce').dt.date
    filtered_df = raw_df[(raw_df["ParsedDate"] >= start) & (raw_df["ParsedDate"] <= end)]

    if not filtered_df.empty:
        days_range = (end - start).days + 1
        calcs = []
        for u in filtered_df["Name"].dropna().unique():
            u_df = filtered_df[filtered_df["Name"] == u]
            sessions = len(u_df)
            calcs.append({
                "Name": u, 
                "Chapters": pd.to_numeric(u_df["ChaptersRead"], errors='coerce').sum(), 
                "Sessions": sessions, 
                "Days Read": u_df["Timestamp"].nunique(), 
                "Missed Days": max(0, days_range - u_df["Timestamp"].nunique()),
                "Reading Rate": f"{int(round((sessions / days_range) * 100, 0))}%"
            })
        calc_df = pd.DataFrame(calcs)
    else:
        st.warning("No data found for this date range. Check your Google Sheet data!")

# VISUALS
if not calc_df.empty:
    melted = calc_df.melt(id_vars=["Name", "Reading Rate"], value_vars=["Chapters", "Sessions", "Days Read", "Missed Days"], var_name="Metric", value_name="Count")
    fig = px.bar(melted, x="Count", y="Name", color="Metric", orientation='h', barmode="stack", color_discrete_map={"Chapters": "#A0C4FF", "Sessions": "#B9FBC0", "Days Read": "#FDE2E4", "Missed Days": "#FFCC80"})
    fig.update_traces(texttemplate='%{x}', textposition='inside')
    for _, row in calc_df.iterrows():
        fig.add_annotation(x=row["Chapters"]+row["Sessions"]+row["Days Read"]+row["Missed Days"], y=row["Name"], text=str(row["Reading Rate"]), showarrow=False, xanchor='left', xshift=10, font=dict(color="#00F0FF", size=14))
    fig.update_layout(paper_bgcolor='#1e120b', plot_bgcolor='#1e120b', font_color="white", margin=dict(t=5, b=0, r=50))
    st.plotly_chart(fig, use_container_width=True)
else:
    st.write("Debug: Sheet has", len(raw_df), "total rows.")

st.markdown("### 📋 Recent Entries")
if not raw_df.empty:
    st.dataframe(raw_df.sort_values(by="Timestamp", ascending=False).head(5))

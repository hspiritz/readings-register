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
        .luminous-green { color: #39FF14 !important; font-size: 1.5rem; font-weight: bold; }
        .user-label { font-weight: bold; color: #ffffff; }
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
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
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
    st.sidebar.text_input("Name (Tên)", key="other_name_in")

with st.sidebar.form(key="reading_form", clear_on_submit=True):
    st.text_input("Bible Ref (Tham Chiếu)", key="ref_in")
    st.number_input("Chapters (Chương)", min_value=0, step=1, key="chap_in")
    st.text_area("What God spoke (Chúa phán)", key="spoke_in")
    st.text_area("To obey (Cần vâng lời)", key="obey_in")
    st.form_submit_button(label="Submit (Gửi)", on_click=save_data)

# --- MAIN PAGE ---
st.title("Readings Register (Sổ Đọc Kinh Thánh)")

# --- GLOBAL DASHBOARD FILTERS ---
st.markdown("### 🔍 Dashboard Filters")
f_col1, f_col2, f_col3 = st.columns([1, 1, 2])

with f_col1:
    start_date = st.date_input("Start Date", datetime.now().replace(day=1))
with f_col2:
    end_date = st.date_input("End Date", datetime.now())
with f_col3:
    selected_users = st.multiselect("Filter by User Name", options=USERS, default=[])

# --- DATA PIPELINE ---
def fetch_data():
    try:
        gc = gspread.service_account_from_dict(st.secrets["gcp_service_account"])
        sh = gc.open_by_url(SHEET_URL)
        df = pd.DataFrame(sh.worksheet("readings-register").get_all_records())
        if 'ChaptersRead' in df.columns:
            df['ChaptersRead'] = pd.to_numeric(df['ChaptersRead'], errors='coerce').fillna(0).astype(int)
        if 'Name' in df.columns: 
            df = df.rename(columns={'Name': 'User'})
        
        # Parse timestamp and explicitly correct the 12-hour offset to Malaysia Time
        df['Timestamp'] = pd.to_datetime(df['Timestamp'], errors='coerce') + timedelta(hours=12)
        df["ParsedDate"] = df["Timestamp"].dt.date
        return df
    except:
        return pd.DataFrame()

df_all = fetch_data()

if not df_all.empty:
    filtered_df = df_all[(df_all["ParsedDate"] >= start_date) & (df_all["ParsedDate"] <= end_date)].copy()
    
    if selected_users:
        filtered_df = filtered_df[filtered_df["User"].isin(selected_users)]

    # --- 1. JOURNAL (Bilingual Headers & Adjusted Widths) ---
    st.subheader("Reflection Journal (Nhật Ký)")
    
    if not filtered_df.empty:
        display_df = filtered_df.sort_values(by="Timestamp", ascending=False).copy()
        display_df['Timestamp'] = display_df['Timestamp'].dt.strftime('%d/%m/%y : %H:%M')
        
        cols_to_show = ['Timestamp', 'User', 'BibleReference', 'ChaptersRead', 'GodSpoke', 'GodObey']
        
        st.dataframe(
            display_df[cols_to_show],
            use_container_width=True,
            height=300,
            column_config={
                "Timestamp": st.column_config.TextColumn("Timestamp", width="small"),
                "User": st.column_config.TextColumn("User (Người Dùng)", width="small"),
                "BibleReference": st.column_config.TextColumn("Ref (Tham Chiếu)", width="small"),
                "ChaptersRead": st.column_config.NumberColumn("Chaps (Chương)", width="small"),
                "GodSpoke": st.column_config.TextColumn("What God Spoke (Điều Chúa Phán)", width="large"),
                "GodObey": st.column_config.TextColumn("To Obey (Cần Vâng Lời)", width="large"),
            }
        )
    else:
        st.info("No records found for the selected filter criteria.")

    # --- 2. PROGRESS TRACKING ---
    st.subheader("Progress Tracking (Tiến Độ)")
    
    if not filtered_df.empty:
        summary = filtered_df.groupby("User").agg({"ChaptersRead": "sum", "Timestamp": "count"}).rename(columns={"Timestamp": "Sessions"}).reset_index()
        days_read = filtered_df.groupby("User")["ParsedDate"].nunique().reset_index(name="DaysRead")
        summary = summary.merge(days_read, on="User")
        
        days_in_scope = (end_date - start_date).days + 1
        summary["MissedDays"] = (days_in_scope - summary["DaysRead"]).clip(lower=0)
        
        fig = go.Figure()
        fig.add_trace(go.Bar(x=summary["ChaptersRead"], y=summary["User"], name="Chapters", orientation='h', text=summary["ChaptersRead"], textposition='inside'))
        fig.add_trace(go.Bar(x=summary["Sessions"], y=summary["User"], name="Sessions", orientation='h', text=summary["Sessions"], textposition='inside'))
        fig.add_trace(go.Bar(x=summary["DaysRead"], y=summary["User"], name="Days Read", orientation='h', text=summary["DaysRead"], textposition='inside'))
        fig.add_trace(go.Bar(x=summary["MissedDays"], y=summary["User"], name="Missed", orientation='h', text=summary["MissedDays"], textposition='inside'))
        fig.update_layout(barmode='stack', paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font_color="white", margin=dict(t=10, b=10))
        st.plotly_chart(fig, use_container_width=True)
        
        # --- 3. CONSISTENCY (Luminous Green UI Blocks) ---
        st.subheader("Consistency % (Tỷ Lệ)")
        summary["Consistency"] = ((summary["DaysRead"] / days_in_scope) * 100).round(0).astype(int)
        
        # Dynamically build side-by-side metric boxes
        c_cols = st.columns(len(summary))
        for idx, row in summary.iterrows():
            with c_cols[idx]:
                st.markdown(f"""
                    <div style='text-align: center; background-color: #2c1d16; padding: 10px; border-radius: 5px;'>
                        <span class='user-label'>{row['User']}</span><br>
                        <span class='luminous-green'>{row['Consistency']}%</span>
                    </div>
                """, unsafe_allow_html=True)
    else:
        st.info("No visualization available for empty datasets.")
else:
    st.write("No data found in database.")

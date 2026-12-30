import streamlit as st
import pandas as pd
from datetime import datetime
from gsheet_db import read_sheet, append_row, update_cell_by_id
from cloud_extra import render_extra_pages

st.set_page_config(page_title="CMMS Quản lý Bảo trì", layout="wide")

if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.title("ĐĂNG NHẬP HỆ THỐNG BẢO TRÌ (CMMS)")
    with st.form("login_form"):
        username = st.text_input("Tên đăng nhập (Mã NV: st001 -> st015)")
        password = st.text_input("Mật khẩu (Mặc định: 123456)", type="password")
        if st.form_submit_button("Đăng nhập"):
            df_staff = read_sheet("Staff")
            df_staff["UserLower"] = df_staff["StaffID"].astype(str).str.lower().str.strip()
            match = df_staff[(df_staff["UserLower"] == username.lower().strip()) & (df_staff["Status"].astype(str) == "Active")]
            if not match.empty and password == "123456":
                r = match.iloc[0]
                st.session_state.user = {"id": r["StaffID"], "name": r["FullName"], "dept": r["Department"], "role": r["Role"] or "Operator"}
                st.rerun()
            else:
                st.error("Sai tài khoản hoặc mật khẩu!")
else:
    u = st.session_state.user
    st.sidebar.success(f"{u['name']} ({u['role']})")
    if st.sidebar.button("Đăng xuất"):
        st.session_state.user = None
        st.rerun()

    if u["role"] == "Operator":
        menu_list = ["1. Báo hỏng thiết bị", "6. Quản lý Máy móc"]
    elif u["role"] == "Maintenance":
        menu_list = ["1. Báo hỏng thiết bị", "2. Lệnh sửa chữa", "3. Bảo trì định kỳ", "4. Kho vật tư", "5. Báo cáo Downtime", "6. Quản lý Máy móc"]
    else:
        menu_list = ["1. Báo hỏng thiết bị", "2. Lệnh sửa chữa", "3. Bảo trì định kỳ", "4. Kho vật tư", "5. Báo cáo Downtime", "6. Quản lý Máy móc", "7. Quản lý Nhân sự", "8. Xuất file Excel"]

    menu = st.sidebar.radio("Danh mục quản lý", menu_list)

    if menu == "1. Báo hỏng thiết bị":
        st.header("PHIẾU BÁO HỎNG THIẾT BỊ")
        df_m = read_sheet("Machines")
        m_list = [f"{r['MachineID']} - {r['MachineName']} ({r['Department']})" for _, r in df_m.iterrows()]

        with st.form("req_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            m_choice = c1.selectbox("Chọn máy gặp sự cố", m_list)
            priority = c2.selectbox("Mức độ ưu tiên", ["High", "Medium", "Low"])
            issue = st.text_area("Mô tả sự cố")
            notes = st.text_input("Ghi chú thêm")

            if st.form_submit_button("Gửi phiếu báo hỏng"):
                m_id = m_choice.split(" - ")[0]
                now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                req_id = f"WR{datetime.now().strftime('%d%m%y-%H%M%S')}"
                append_row("WorkRequests", [req_id, m_id, u['id'], now_str, issue, "", priority, "Pending", "", notes])
                update_cell_by_id("Machines", "MachineID", m_id, "Status", "Đang Hỏng")
                st.success(f"Đã gửi phiếu {req_id} lên Google Sheets!")
                st.rerun()

        st.dataframe(read_sheet("WorkRequests"), use_container_width=True)
    else:
        render_extra_pages(menu, u)

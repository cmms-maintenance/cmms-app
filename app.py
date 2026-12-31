import streamlit as st
import pandas as pd
from datetime import datetime
from gsheet_db import read_sheet, append_row, update_cell_by_id
from cloud_assets import render_machines_cloud, render_staff_cloud
from cloud_ops import render_parts_cloud, render_workorders_cloud
from cloud_reports import render_reports_cloud, render_plans_cloud

st.set_page_config(page_title="CMMS Quản lý Bảo trì", layout="wide")

if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.title("🔐 ĐĂNG NHẬP HỆ THỐNG BẢO TRÌ (CMMS)")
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
                st.error("Sai tài khoản, mật khẩu hoặc tài khoản đang bị khóa!")
else:
    u = st.session_state.user
    st.sidebar.success(f"👤 {u['name']} ({u['role']})")
    if st.sidebar.button("Đăng xuất"):
        st.session_state.user = None
        st.rerun()

    if u["role"] == "Operator":
        menu_list = ["🚨 1. Báo hỏng thiết bị", "🏭 6. Quản lý Máy móc"]
    elif u["role"] == "Maintenance":
        menu_list = ["🚨 1. Báo hỏng thiết bị", "🔧 2. Lệnh sửa chữa", "🗓️ 3. Bảo trì định kỳ", "📦 4. Kho vật tư", "📊 5. Báo cáo & Xuất Excel", "🏭 6. Quản lý Máy móc"]
    else:
        menu_list = ["🚨 1. Báo hỏng thiết bị", "🔧 2. Lệnh sửa chữa", "🗓️ 3. Bảo trì định kỳ", "📦 4. Kho vật tư", "📊 5. Báo cáo & Xuất Excel", "🏭 6. Quản lý Máy móc", "👥 7. Quản lý Nhân sự"]

    menu = st.sidebar.radio("Danh mục quản lý", menu_list)

    if menu == "🚨 1. Báo hỏng thiết bị":
        df_m = read_sheet("Machines")
        df_req = read_sheet("WorkRequests")

        # 4 thẻ tổng quan nhanh đầu trang
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Tổng số máy", len(df_m))
        c2.metric("Máy đang hỏng", len(df_m[df_m["Status"].astype(str) == "Đang Hỏng"]) if not df_m.empty else 0)
        c3.metric("Phiếu chờ xử lý", len(df_req[df_req["Status"].astype(str) == "Pending"]) if not df_req.empty else 0)
        c4.metric("Tổng phiếu đã báo", len(df_req))

        st.header("🚨 TẠO PHIẾU BÁO HỎNG THIẾT BỊ")
        m_list = [f"{r['MachineID']} - {r['MachineName']} ({r['Department']})" for _, r in df_m.iterrows()] if not df_m.empty else []

        with st.form("req_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            m_choice = col1.selectbox("Chọn máy gặp sự cố", m_list)
            priority = col2.selectbox("Mức độ ưu tiên", ["High", "Medium", "Low"])
            issue = st.text_area("Mô tả sự cố *")
            notes = st.text_input("Ghi chú thêm")

            if st.form_submit_button("Gửi phiếu báo hỏng"):
                if issue.strip():
                    m_id = m_choice.split(" - ")[0].strip()
                    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    req_id = f"WR{datetime.now().strftime('%d%m%y-%H%M%S')}"
                    append_row("WorkRequests", [req_id, m_id, u['id'], now_str, issue, "", priority, "Pending", "", notes])
                    update_cell_by_id("Machines", "MachineID", m_id, "Status", "Đang Hỏng")
                    st.success(f"✅ Đã gửi phiếu {req_id} lên Google Sheets!")
                    st.rerun()
                else:
                    st.error("Vui lòng nhập mô tả sự cố!")

        st.subheader("📋 Danh sách sự cố đã báo")
        st.dataframe(df_req, use_container_width=True)

    elif menu == "🔧 2. Lệnh sửa chữa":
        render_workorders_cloud(u)
    elif menu == "🗓️ 3. Bảo trì định kỳ":
        render_plans_cloud(u)
    elif menu == "📦 4. Kho vật tư":
        render_parts_cloud(u)
    elif menu == "📊 5. Báo cáo & Xuất Excel":
        render_reports_cloud(u)
    elif menu == "🏭 6. Quản lý Máy móc":
        render_machines_cloud(u)
    elif menu == "👥 7. Quản lý Nhân sự":
        render_staff_cloud(u)

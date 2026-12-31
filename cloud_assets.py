import streamlit as st
import pandas as pd
from gsheet_db import read_sheet, append_row, update_row_by_id, delete_row_by_id

def render_machines_cloud(u):
    st.header("QUẢN LÝ DANH MỤC MÁY MÓC THIẾT BỊ")
    df_m = read_sheet("Machines")
    if not df_m.empty:
        dept_filter = st.selectbox("Lọc theo Tổ sản xuất:", ["Tất cả"] + sorted(df_m["Department"].astype(str).unique().tolist()))
        df_show = df_m if dept_filter == "Tất cả" else df_m[df_m["Department"].astype(str) == dept_filter]
        st.dataframe(df_show, use_container_width=True)

    if u["role"] == "Admin":
        tab1, tab2, tab3 = st.tabs(["➕ Thêm máy mới", "✏️ Sửa thông tin máy", "🗑️ Xóa máy"])
        with tab1:
            with st.form("add_machine_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                mid = c1.text_input("Mã máy * (VD: PR 802)")
                mname = c2.text_input("Tên máy *")
                mloc = c3.selectbox("Vị trí xưởng", ["Xưởng Lưu Hoá", "Xưởng Cán Luyện", "Xưởng Cơ Khí"])
                mmodel = c1.text_input("Model")
                mserial = c2.text_input("Số Serial")
                mmaker = c3.text_input("Hãng / Nước SX", value="Taiwan")
                mdate = c1.text_input("Ngày sản xuất (YYYY-MM-DD)")
                mcdate = c2.text_input("Ngày vận hành (YYYY-MM-DD)")
                mwarranty = c3.text_input("Bảo hành (Warranty)")
                mdept = c1.selectbox("Tổ sản xuất", ["Tổ Lưu Hoá", "Tổ Cán Luyện", "Tổ Đùn", "Tổ phun keo"])
                mstatus = c2.selectbox("Trạng thái", ["Bình Thường", "Đang Hỏng", "Ngưng Sử Dụng"])
                if st.form_submit_button("Lưu máy mới"):
                    if mid.strip() and mname.strip():
                        append_row("Machines", [mid.strip().upper(), mname.strip(), mloc, mmodel, mserial, mmaker, mdate, mcdate, mwarranty, mdept, mstatus])
                        st.success(f"Đã thêm máy {mid.strip().upper()}!")
                        st.rerun()
                    else:
                        st.error("Vui lòng nhập Mã máy và Tên máy!")

        with tab2:
            if not df_m.empty:
                m_opts = [f"{r['MachineID']} - {r['MachineName']}" for _, r in df_m.iterrows()]
                sel_m = st.selectbox("Chọn máy cần sửa:", m_opts)
                sel_id = sel_m.split(" - ")[0].strip()
                row = df_m[df_m["MachineID"].astype(str) == sel_id].iloc[0]
                with st.form("edit_machine_form"):
                    c1, c2, c3 = st.columns(3)
                    ename = c1.text_input("Tên máy", value=str(row.get("MachineName", "")))
                    eloc = c2.text_input("Vị trí xưởng", value=str(row.get("Location", "")))
                    emodel = c3.text_input("Model", value=str(row.get("Model", "")))
                    eserial = c1.text_input("Số Serial", value=str(row.get("SerialNo", "")))
                    emaker = c2.text_input("Hãng / Nước SX", value=str(row.get("Manufacturer", "")))
                    edate = c3.text_input("Ngày SX", value=str(row.get("ManufactureDate", "")))
                    ecdate = c1.text_input("Ngày vận hành", value=str(row.get("CommissioningDate", "")))
                    ewarranty = c2.text_input("Bảo hành", value=str(row.get("Warranty", "")))
                    edept = c3.text_input("Tổ sản xuất", value=str(row.get("Department", "")))
                    estatus = c1.selectbox("Trạng thái", ["Bình Thường", "Đang Hỏng", "Ngưng Sử Dụng"], index=0)
                    if st.form_submit_button("Cập nhật thay đổi"):
                        update_row_by_id("Machines", "MachineID", sel_id, {
                            "MachineName": ename, "Location": eloc, "Model": emodel, "SerialNo": eserial,
                            "Manufacturer": emaker, "ManufactureDate": edate, "CommissioningDate": ecdate,
                            "Warranty": ewarranty, "Department": edept, "Status": estatus
                        })
                        st.success(f"Đã cập nhật máy {sel_id}!")
                        st.rerun()

        with tab3:
            if not df_m.empty:
                del_m = st.selectbox("Chọn máy cần xóa:", [f"{r['MachineID']} - {r['MachineName']}" for _, r in df_m.iterrows()], key="del_m")
                if st.button("Xác nhận XÓA máy này", type="primary"):
                    del_id = del_m.split(" - ")[0].strip()
                    delete_row_by_id("Machines", "MachineID", del_id)
                    st.warning(f"Đã xóa máy {del_id}!")
                    st.rerun()

def render_staff_cloud(u):
    st.header("QUẢN LÝ DANH SÁCH NHÂN SỰ")
    df_s = read_sheet("Staff")
    if not df_s.empty:
        st.dataframe(df_s, use_container_width=True)

    if u["role"] == "Admin":
        tab1, tab2, tab3 = st.tabs(["➕ Thêm nhân sự", "✏️ Sửa / Phân quyền", "🗑️ Xóa nhân sự"])
        with tab1:
            with st.form("add_staff_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                sid = c1.text_input("Mã NV * (VD: ST016)")
                sname = c2.text_input("Họ và tên *")
                spos = c3.text_input("Chức vụ (VD: Operating worker)")
                sdept = c1.text_input("Bộ phận / Tổ")
                sphone = c2.text_input("Số điện thoại")
                semail = c3.text_input("Email")
                sshift = c1.text_input("Ca làm việc (Shift)")
                srole = c2.selectbox("Phân quyền App", ["Operator", "Maintenance", "Admin"])
                sstatus = c3.selectbox("Trạng thái", ["Active", "Inactive"])
                if st.form_submit_button("Lưu nhân sự mới"):
                    if sid.strip() and sname.strip():
                        append_row("Staff", [sid.strip().upper(), sname.strip(), spos, sdept, sphone, semail, sshift, srole, sstatus])
                        st.success(f"Đã thêm nhân sự {sname.strip()}!")
                        st.rerun()
                    else:
                        st.error("Vui lòng nhập Mã NV và Họ tên!")

        with tab2:
            if not df_s.empty:
                s_opts = [f"{r['StaffID']} - {r['FullName']}" for _, r in df_s.iterrows()]
                sel_s = st.selectbox("Chọn nhân sự cần sửa:", s_opts)
                sel_sid = sel_s.split(" - ")[0].strip()
                row = df_s[df_s["StaffID"].astype(str) == sel_sid].iloc[0]
                with st.form("edit_staff_form"):
                    c1, c2, c3 = st.columns(3)
                    ename = c1.text_input("Họ tên", value=str(row.get("FullName", "")))
                    epos = c2.text_input("Chức vụ", value=str(row.get("Position", "")))
                    edept = c3.text_input("Bộ phận", value=str(row.get("Department", "")))
                    ephone = c1.text_input("Số điện thoại", value=str(row.get("Phone", "")))
                    eemail = c2.text_input("Email", value=str(row.get("Email", "")))
                    eshift = c3.text_input("Ca làm việc", value=str(row.get("Shift", "")))
                    erole = c1.selectbox("Phân quyền", ["Operator", "Maintenance", "Admin"], index=["Operator", "Maintenance", "Admin"].index(str(row.get("Role", "Operator"))) if str(row.get("Role", "Operator")) in ["Operator", "Maintenance", "Admin"] else 0)
                    estatus = c2.selectbox("Trạng thái", ["Active", "Inactive"], index=0 if str(row.get("Status", "Active")) == "Active" else 1)
                    if st.form_submit_button("Cập nhật nhân sự"):
                        update_row_by_id("Staff", "StaffID", sel_sid, {
                            "FullName": ename, "Position": epos, "Department": edept,
                            "Phone": ephone, "Email": eemail, "Shift": eshift,
                            "Role": erole, "Status": estatus
                        })
                        st.success(f"Đã cập nhật nhân sự {sel_sid}!")
                        st.rerun()

        with tab3:
            if not df_s.empty:
                del_s = st.selectbox("Chọn nhân sự cần xóa:", [f"{r['StaffID']} - {r['FullName']}" for _, r in df_s.iterrows()], key="del_s")
                if st.button("Xác nhận XÓA nhân sự này", type="primary"):
                    del_sid = del_s.split(" - ")[0].strip()
                    delete_row_by_id("Staff", "StaffID", del_sid)
                    st.warning(f"Đã xóa nhân sự {del_sid}!")
                    st.rerun()

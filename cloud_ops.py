import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, timezone

def get_vn_now():
    return datetime.now(timezone(timedelta(hours=7)))
from gsheet_db import read_sheet, append_row, update_cell_by_id, update_row_by_id, delete_row_by_id, upload_image_to_drive

def render_parts_cloud(u):
    st.header("QUẢN LÝ KHO VẬT TƯ PHỤ TÙNG")
    df_p = read_sheet("Parts")
    
    if not df_p.empty:
        search = st.text_input("🔍 Tìm nhanh theo mã, tên vật tư hoặc dòng máy (VD: P-800, Phốt, Van...)")
        df_show = df_p[df_p.apply(lambda r: search.lower() in str(r).lower(), axis=1)] if search else df_p
        st.dataframe(df_show, use_container_width=True)

        df_p["QtyNum"] = pd.to_numeric(df_p["Quantity"], errors="coerce").fillna(0)
        df_p["MinNum"] = pd.to_numeric(df_p["MinStock"], errors="coerce").fillna(0)
        low_stock = df_p[df_p["QtyNum"] <= df_p["MinNum"]]
        if not low_stock.empty:
            st.warning(f"⚠️ Cảnh báo: Có **{len(low_stock)}** mã vật tư đang chạm hoặc dưới mức tồn tối thiểu (MinStock)!")
            with st.expander("Xem danh sách vật tư cần đặt hàng bổ sung"):
                st.dataframe(low_stock[["PartID", "PartName", "MachineID", "Unit", "Quantity", "MinStock"]], use_container_width=True)

    if u["role"] in ["Admin", "Maintenance"]:
        tab1, tab2, tab3, tab4 = st.tabs(["📥 Nhập thêm kho (+)", "➕ Thêm mã mới", "✏️ Sửa thông tin", "🗑️ Xóa mã"])
        
        with tab1:
            if not df_p.empty:
                with st.form("import_part_form", clear_on_submit=True):
                    p_opts = [f"{r['PartID']} - {r['PartName']} (Tồn hiện tại: {r['Quantity']})" for _, r in df_p.iterrows()]
                    sel_p = st.selectbox("Chọn vật tư nhập kho:", p_opts)
                    add_qty = st.number_input("Số lượng nhập thêm (+)", min_value=1.0, step=1.0)
                    if st.form_submit_button("Xác nhận nhập kho"):
                        pid = sel_p.split(" - ")[0].strip()
                        cur_q = float(df_p[df_p["PartID"].astype(str) == pid]["QtyNum"].values[0])
                        update_cell_by_id("Parts", "PartID", pid, "Quantity", cur_q + add_qty)
                        st.success(f"Đã cộng thêm {add_qty} vào mã {pid}!")
                        st.rerun()

        with tab2:
            with st.form("add_part_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                pid = c1.text_input("Mã vật tư * (VD: SP174)")
                pname = c2.text_input("Tên vật tư *")
                pmachine = c3.text_input("Dòng máy tương thích (MachineID)")
                pspec = c1.text_input("Thông số kỹ thuật (Spec)")
                punit = c2.text_input("Đơn vị tính", value="Cái")
                pqty = c3.number_input("Số lượng ban đầu", min_value=0.0, step=1.0)
                pmin = c1.number_input("Tồn tối thiểu (MinStock)", min_value=0.0, step=1.0)
                pprice = c2.number_input("Đơn giá (VNĐ)", min_value=0.0, step=1000.0)
                if st.form_submit_button("Lưu mã vật tư mới"):
                    if pid.strip() and pname.strip():
                        append_row("Parts", [pid.strip().upper(), pname.strip(), pmachine, pspec, punit, pqty, pmin, pprice])
                        st.success(f"Đã thêm mã vật tư {pid.strip().upper()}!")
                        st.rerun()
                    else:
                        st.error("Vui lòng nhập Mã và Tên vật tư!")

        with tab3:
            if not df_p.empty:
                sel_edit = st.selectbox("Chọn mã vật tư cần sửa:", [f"{r['PartID']} - {r['PartName']}" for _, r in df_p.iterrows()], key="edit_p")
                eid = sel_edit.split(" - ")[0].strip()
                row = df_p[df_p["PartID"].astype(str) == eid].iloc[0]
                with st.form("edit_part_form"):
                    c1, c2, c3 = st.columns(3)
                    ename = c1.text_input("Tên vật tư", value=str(row.get("PartName", "")))
                    emachine = c2.text_input("Dòng máy", value=str(row.get("MachineID", "")))
                    espec = c3.text_input("Thông số", value=str(row.get("Spec", "")))
                    eunit = c1.text_input("Đơn vị tính", value=str(row.get("Unit", "")))
                    eqty = c2.number_input("Tồn kho thực tế", value=float(row["QtyNum"]), step=1.0)
                    emin = c3.number_input("Tồn tối thiểu", value=float(row["MinNum"]), step=1.0)
                    eprice = c1.number_input("Đơn giá", value=float(pd.to_numeric(row.get("Price", 0), errors="coerce") or 0), step=1000.0)
                    if st.form_submit_button("Cập nhật vật tư"):
                        update_row_by_id("Parts", "PartID", eid, {
                            "PartName": ename, "MachineID": emachine, "Spec": espec,
                            "Unit": eunit, "Quantity": eqty, "MinStock": emin, "Price": eprice
                        })
                        st.success(f"Đã cập nhật mã {eid}!")
                        st.rerun()

        with tab4:
            if not df_p.empty and u["role"] == "Admin":
                sel_del = st.selectbox("Chọn mã vật tư cần xóa:", [f"{r['PartID']} - {r['PartName']}" for _, r in df_p.iterrows()], key="del_p")
                if st.button("Xác nhận XÓA vật tư", type="primary"):
                    did = sel_del.split(" - ")[0].strip()
                    delete_row_by_id("Parts", "PartID", did)
                    st.warning(f"Đã xóa vật tư {did}!")
                    st.rerun()

def render_workorders_cloud(u):
    st.header("QUẢN LÝ & XỬ LÝ LỆNH SỬA CHỮA")
    df_req = read_sheet("WorkRequests")
    df_wo = read_sheet("WorkOrders")
    df_p = read_sheet("Parts")
    df_m = read_sheet("Machines")

    tab1, tab2, tab3, tab4 = st.tabs(["🔧 Xử lý phiếu báo hỏng", "➕ Tạo lệnh sửa chữa đột xuất", "✏️ Sửa lệnh đã tạo", "🗑️ Xóa lệnh"])

    with tab1:
        pending = df_req[df_req["Status"].astype(str) == "Pending"] if not df_req.empty else pd.DataFrame()
        if not pending.empty:
            opts = [f"{r['RequestID']} | {r['MachineID']} - {r['IssueDescription']}" for _, r in pending.iterrows()]
            sel = st.selectbox("Chọn phiếu báo hỏng đang chờ:", opts)
            req_id = sel.split("|")[0].strip()
            row = pending[pending["RequestID"].astype(str) == req_id].iloc[0]

            if str(row.get("Attachment", "")).strip():
                st.markdown(f"🖼️ [Xem ảnh sự cố ban đầu của sản xuất]({row['Attachment']})")

            p_opts = ["Không dùng vật tư"] + ([f"{r['PartID']} - {r['PartName']} (Tồn: {r['Quantity']})" for _, r in df_p.iterrows()] if not df_p.empty else [])
            with st.form("wo_from_req"):
                action = st.text_input("Biện pháp khắc phục *")
                c1, c2 = st.columns(2)
                p_choice = c1.selectbox("Vật tư sử dụng", p_opts)
                p_qty = c2.number_input("Số lượng xuất kho", min_value=0.0, step=1.0)
                img2_file = st.file_uploader("📸 Chụp ảnh sau khi sửa xong (Lưu Drive)", type=["jpg", "jpeg", "png"])

                if st.form_submit_button("✅ Sửa xong & Chuyển Sản xuất nghiệm thu"):
                    if action.strip():
                        end_dt = get_vn_now().replace(tzinfo=None)
                        try:
                            start_dt = datetime.strptime(str(row['DateTimeStart'])[:19], "%Y-%m-%d %H:%M:%S")
                            downtime = round(max((end_dt - start_dt).total_seconds() / 3600, 0), 2)
                        except Exception:
                            downtime = 0.0

                        wo_id = f"WO{end_dt.strftime('%d%m%y-%H%M%S')}"
                        end_str = end_dt.strftime("%Y-%m-%d %H:%M:%S")
                        img2_link = upload_image_to_drive(img2_file, f"{wo_id}_after.jpg") if img2_file else ""

                        part_used_str = "Không dùng vật tư"
                        if p_choice != "Không dùng vật tư" and p_qty > 0:
                            p_id = p_choice.split(" - ")[0].strip()
                            cur_qty = float(pd.to_numeric(df_p[df_p["PartID"].astype(str) == p_id]["Quantity"].values[0], errors="coerce") or 0)
                            update_cell_by_id("Parts", "PartID", p_id, "Quantity", max(cur_qty - p_qty, 0))
                            append_row("WorkOrder_Parts", [f"WOP-{end_dt.strftime('%H%M%S')}", wo_id, p_id, p_qty, ""])
                            part_used_str = f"{p_choice.split(' (Tồn:')[0]} (SL: {p_qty})"

                        append_row("WorkOrders", [wo_id, "", req_id, row['MachineID'], u['id'], row['IssueDescription'], row.get('Attachment', ''), img2_link, str(row['DateTimeStart']), end_str, action, downtime, "Closed"])
                        update_cell_by_id("WorkRequests", "RequestID", req_id, "Status", "Pending Verification")

                        zalo_wo_text = (
                            f"✅ ĐÃ SỬA XONG - MỜI SẢN XUẤT NGHIỆM THU\n"
                            f"- Máy: {row['MachineID']}\n"
                            f"- Sự cố: {row['IssueDescription']}\n"
                            f"- Biện pháp xử lý: {action.strip()}\n"
                            f"- Vật tư thay thế: {part_used_str}\n"
                            f"- Kỹ thuật thực hiện: {u['name']} ({u['id']})\n"
                            f"- Thời gian xong: {end_str} (Dừng máy: {downtime} giờ)\n"
                            f"👉 Mời tổ Sản xuất chạy thử & xác nhận nghiệm thu trên App!"
                        )
                        st.session_state["last_wo_zalo_msg"] = zalo_wo_text
                        st.session_state["last_wo_zalo_img"] = img2_link
                        st.rerun()
                    else:
                        st.error("Vui lòng nhập biện pháp khắc phục!")
        else:
            st.info("Hiện không có phiếu báo hỏng nào đang chờ xử lý.")

        if st.session_state.get("last_wo_zalo_msg"):
            st.success("✅ Đã lưu lệnh sửa chữa! Thực hiện 2 bước dưới để báo Sản xuất nghiệm thu trên Zalo:")
            st.code(st.session_state["last_wo_zalo_msg"], language="text")
            if st.session_state.get("last_wo_zalo_img", "").startswith("http"):
                st.image(st.session_state["last_wo_zalo_img"], caption="📸 Ảnh sau khi sửa chữa (Nhấn giữ ảnh để lưu/gửi kèm lên Zalo nếu cần)", width=280)
            col_wz1, col_wz2 = st.columns([3, 1])
            col_wz1.link_button(
                "💬 MỞ NHÓM ZALO 15 THÀNH VIÊN ĐỂ DÁN & GỬI",
                "https://zalo.me/g/imqyvg293",
                type="primary",
                use_container_width=True
            )
            if col_wz2.button("Đóng thông báo", key="close_wo_zalo", use_container_width=True):
                del st.session_state["last_wo_zalo_msg"]
                st.session_state.pop("last_wo_zalo_img", None)
                st.rerun()

    with tab2:
        with st.form("wo_direct", clear_on_submit=True):
            m_list = [f"{r['MachineID']} - {r['MachineName']}" for _, r in df_m.iterrows()] if not df_m.empty else []
            c1, c2 = st.columns(2)
            m_sel = c1.selectbox("Chọn máy sửa chữa", m_list)
            dt_hours = c2.number_input("Số giờ dừng máy (DowntimeHours)", min_value=0.0, step=0.5)
            issue_txt = st.text_input("Nội dung sự cố / Hạng mục sửa chữa *")
            action_txt = st.text_input("Biện pháp khắc phục *")
            if st.form_submit_button("Lưu lệnh sửa chữa"):
                if issue_txt.strip() and action_txt.strip():
                    now_s = get_vn_now().strftime("%Y-%m-%d %H:%M:%S")
                    wo_id = f"WO{get_vn_now().strftime('%d%m%y-%H%M%S')}"
                    m_id = m_sel.split(" - ")[0].strip()
                    append_row("WorkOrders", [wo_id, "", "", m_id, u['id'], issue_txt, "", "", now_s, now_s, action_txt, dt_hours, "Closed"])
                    st.success(f"Đã tạo lệnh {wo_id}!")
                    st.rerun()

    with tab3:
        if not df_wo.empty:
            wo_opts = [f"{r['WorkOrderID']} | {r['MachineID']} - {r['IssueDescription']}" for _, r in df_wo.iterrows()]
            sel_w = st.selectbox("Chọn lệnh cần sửa:", wo_opts, key="edit_wo")
            wid = sel_w.split("|")[0].strip()
            wrow = df_wo[df_wo["WorkOrderID"].astype(str) == wid].iloc[0]
            with st.form("edit_wo_form"):
                e_issue = st.text_input("Mô tả lỗi", value=str(wrow.get("IssueDescription", "")))
                e_action = st.text_input("Biện pháp khắc phục", value=str(wrow.get("ActionTaken", "")))
                c1, c2 = st.columns(2)
                e_dt = c1.number_input("Giờ dừng máy (DowntimeHours)", value=float(pd.to_numeric(wrow.get("DowntimeHours", 0), errors="coerce") or 0), step=0.1)
                e_status = c2.selectbox("Trạng thái", ["Closed", "Open"], index=0 if str(wrow.get("Status", "Closed")) == "Closed" else 1)
                if st.form_submit_button("Cập nhật lệnh"):
                    update_row_by_id("WorkOrders", "WorkOrderID", wid, {
                        "IssueDescription": e_issue, "ActionTaken": e_action, "DowntimeHours": e_dt, "Status": e_status
                    })
                    st.success(f"Đã cập nhật lệnh {wid}!")
                    st.rerun()

    with tab4:
        if not df_wo.empty and u["role"] == "Admin":
            del_w = st.selectbox("Chọn lệnh cần xóa:", [f"{r['WorkOrderID']} | {r['MachineID']} - {r['IssueDescription']}" for _, r in df_wo.iterrows()], key="del_wo")
            if st.button("Xác nhận XÓA lệnh này", type="primary"):
                d_wid = del_w.split("|")[0].strip()
                delete_row_by_id("WorkOrders", "WorkOrderID", d_wid)
                st.warning(f"Đã xóa lệnh {d_wid}!")
                st.rerun()

    st.subheader("📋 Danh sách Lệnh sửa chữa")
    st.dataframe(df_wo, use_container_width=True)

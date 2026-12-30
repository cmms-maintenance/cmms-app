import streamlit as st
import pandas as pd
import io
from datetime import datetime
from gsheet_db import read_sheet, append_row, update_cell_by_id

def render_extra_pages(menu, u):
    if menu == "2. Lệnh sửa chữa":
        st.header("XỬ LÝ LỆNH SỬA CHỮA")
        df_req = read_sheet("WorkRequests")
        pending = df_req[df_req["Status"].astype(str) == "Pending"] if not df_req.empty else pd.DataFrame()

        if not pending.empty:
            opts = [f"{r['RequestID']} | {r['MachineID']} - {r['IssueDescription']}" for _, r in pending.iterrows()]
            sel = st.selectbox("Chọn phiếu báo hỏng đang chờ:", opts)
            req_id = sel.split("|")[0].strip()
            row = pending[pending["RequestID"].astype(str) == req_id].iloc[0]

            df_p = read_sheet("Parts")
            p_opts = ["Không dùng vật tư"] + [f"{r['PartID']} - {r['PartName']} (Tồn: {r['Quantity']})" for _, r in df_p.iterrows()]

            with st.form("wo_form"):
                action = st.text_input("Biện pháp khắc phục")
                c1, c2 = st.columns(2)
                p_choice = c1.selectbox("Vật tư sử dụng", p_opts)
                p_qty = c2.number_input("Số lượng xuất kho", min_value=0.0, step=1.0)

                if st.form_submit_button("Hoàn thành & Đóng lệnh"):
                    end_dt = datetime.now()
                    try:
                        start_dt = datetime.strptime(str(row['DateTimeStart'])[:19], "%Y-%m-%d %H:%M:%S")
                        downtime = round(max((end_dt - start_dt).total_seconds() / 3600, 0), 2)
                    except Exception:
                        downtime = 0.0

                    wo_id = f"WO{end_dt.strftime('%d%m%y-%H%M%S')}"
                    if p_choice != "Không dùng vật tư" and p_qty > 0:
                        p_id = p_choice.split(" - ")[0]
                        cur_qty = float(df_p[df_p["PartID"] == p_id]["Quantity"].values[0])
                        update_cell_by_id("Parts", "PartID", p_id, "Quantity", max(cur_qty - p_qty, 0))
                        append_row("WorkOrder_Parts", [f"WOP-{end_dt.strftime('%H%M%S')}", wo_id, p_id, p_qty, ""])

                    append_row("WorkOrders", [wo_id, "", req_id, row['MachineID'], u['id'], row['IssueDescription'], row.get('Attachment', ''), "", str(row['DateTimeStart']), end_dt.strftime("%Y-%m-%d %H:%M:%S"), action, downtime, "Closed"])
                    update_cell_by_id("WorkRequests", "RequestID", req_id, "Status", "Closed")
                    update_cell_by_id("Machines", "MachineID", row['MachineID'], "Status", "Bình Thường")
                    st.success(f"Đã đóng lệnh {wo_id}! Downtime: {downtime} giờ.")
                    st.rerun()
        else:
            st.info("Không có phiếu báo hỏng nào đang chờ xử lý.")

        st.subheader("Lịch sử Lệnh sửa chữa")
        st.dataframe(read_sheet("WorkOrders"), use_container_width=True)

    elif menu == "3. Bảo trì định kỳ":
        st.header("KẾ HOẠCH & ĐẦU VIỆC BẢO TRÌ")
        st.dataframe(read_sheet("Plans"), use_container_width=True)
        st.dataframe(read_sheet("Tasks"), use_container_width=True)

    elif menu == "4. Kho vật tư":
        st.header("KHO VẬT TƯ PHỤ TÙNG")
        search = st.text_input("Tìm nhanh mã, tên vật tư hoặc dòng máy:")
        df_p = read_sheet("Parts")
        if search and not df_p.empty:
            df_p = df_p[df_p.apply(lambda r: search.lower() in str(r).lower(), axis=1)]
        st.dataframe(df_p, use_container_width=True)

    elif menu == "5. Báo cáo Downtime":
        st.header("THỐNG KÊ DỪNG MÁY & TỶ LỆ SẴN SÀNG")
        df_m = read_sheet("Machines")
        df_w = read_sheet("WorkOrders")
        if not df_m.empty:
            df_w["DowntimeHours"] = pd.to_numeric(df_w["DowntimeHours"], errors="coerce").fillna(0)
            dt_sum = df_w.groupby("MachineID")["DowntimeHours"].sum().reset_index()
            df_avail = pd.merge(df_m[["MachineID", "MachineName", "Department"]], dt_sum, on="MachineID", how="left").fillna(0)
            df_avail["AvailabilityPercent"] = ((576 - df_avail["DowntimeHours"]) * 100 / 576).round(2)
            st.dataframe(df_avail.sort_values("DowntimeHours", ascending=False), use_container_width=True)

    elif menu == "6. Quản lý Máy móc":
        st.header("DANH MỤC MÁY MÓC THIẾT BỊ")
        st.dataframe(read_sheet("Machines"), use_container_width=True)
        if u["role"] == "Admin":
            with st.form("add_m", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                mid = c1.text_input("Mã máy mới *")
                mname = c2.text_input("Tên máy *")
                mdept = c3.selectbox("Tổ", ["Tổ Lưu Hoá", "Tổ Cán Luyện", "Tổ Đùn", "Tổ phun keo"])
                if st.form_submit_button("Thêm máy vào Google Sheets"):
                    if mid.strip() and mname.strip():
                        append_row("Machines", [mid.strip().upper(), mname.strip(), "Xưởng Sản Xuất", "", "", "", "", "", "", mdept, "Bình Thường"])
                        st.success("Đã thêm máy thành công!")
                        st.rerun()

    elif menu == "7. Quản lý Nhân sự":
        st.header("DANH SÁCH NHÂN SỰ")
        st.dataframe(read_sheet("Staff"), use_container_width=True)

    elif menu == "8. Xuất file Excel":
        st.header("XUẤT DỮ LIỆU RA FILE EXCEL")
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            for sh in ["Machines", "Plans", "Tasks", "Parts", "WorkRequests", "WorkOrders", "Staff", "WorkOrder_Parts"]:
                read_sheet(sh).to_excel(writer, sheet_name=sh, index=False)
        st.download_button("Tải xuống file Excel (.xlsx)", data=output.getvalue(), file_name=f"CMMS_Cloud_{datetime.now().strftime('%d%m%Y')}.xlsx")

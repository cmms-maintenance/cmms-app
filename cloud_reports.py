import streamlit as st
import pandas as pd
import io
from datetime import datetime, date
from gsheet_db import read_sheet, update_row_by_id

def render_reports_cloud(u):
    st.header("BÁO CÁO DOWNTIME, TỶ LỆ SẴN SÀNG & LÝ LỊCH MÁY")
    df_m = read_sheet("Machines")
    df_wo = read_sheet("WorkOrders")
    df_wop = read_sheet("WorkOrder_Parts")
    df_p = read_sheet("Parts")

    tab1, tab2, tab3 = st.tabs(["📊 Thống kê theo khoảng thời gian", "📖 Sổ lý lịch sửa chữa từng máy", "📥 Xuất toàn bộ dữ liệu gốc"])

    with tab1:
        c1, c2, c3 = st.columns(3)
        start_d = c1.date_input("Từ ngày:", value=date(2025, 1, 1))
        end_d = c2.date_input("Đến ngày:", value=date.today())
        dept_list = ["Tất cả"] + (sorted(df_m["Department"].astype(str).unique().tolist()) if not df_m.empty else [])
        sel_dept = c3.selectbox("Tổ sản xuất:", dept_list)

        days_count = max((end_d - start_d).days + 1, 1)
        planned_hours = round(days_count * 24 * 0.8, 1)  # Quy chuẩn 80% thời gian lịch (tương đương 576h/30 ngày)

        if not df_m.empty:
            df_wo_f = df_wo.copy() if not df_wo.empty else pd.DataFrame(columns=["MachineID", "DateTimeStart", "DowntimeHours"])
            if not df_wo_f.empty:
                df_wo_f["DateOnly"] = pd.to_datetime(df_wo_f["DateTimeStart"], errors="coerce").dt.date
                df_wo_f = df_wo_f[(df_wo_f["DateOnly"] >= start_d) & (df_wo_f["DateOnly"] <= end_d)]
                df_wo_f["DowntimeHours"] = pd.to_numeric(df_wo_f["DowntimeHours"], errors="coerce").fillna(0)
                dt_sum = df_wo_f.groupby("MachineID")["DowntimeHours"].sum().reset_index()
            else:
                dt_sum = pd.DataFrame(columns=["MachineID", "DowntimeHours"])

            df_rep = pd.merge(df_m[["MachineID", "MachineName", "Department", "Status"]], dt_sum, on="MachineID", how="left").fillna({"DowntimeHours": 0})
            if sel_dept != "Tất cả":
                df_rep = df_rep[df_rep["Department"].astype(str) == sel_dept]

            df_rep["PlannedHours"] = planned_hours
            df_rep["Availability (%)"] = (((planned_hours - df_rep["DowntimeHours"]) * 100) / planned_hours).clip(lower=0).round(2)
            df_rep = df_rep.sort_values("DowntimeHours", ascending=False)

            st.caption(f"Thời gian kế hoạch tính trên **{days_count} ngày** ({planned_hours} giờ/máy).")
            st.dataframe(df_rep, use_container_width=True)

            out_rep = io.BytesIO()
            with pd.ExcelWriter(out_rep, engine="openpyxl") as writer:
                df_rep.to_excel(writer, sheet_name="BaoCao_Downtime", index=False)
                if not df_wo_f.empty:
                    df_wo_f.drop(columns=["DateOnly"], errors="ignore").to_excel(writer, sheet_name="ChiTiet_LenhSuaChua", index=False)
            st.download_button(
                label=f"⬇️ Xuất Excel Báo cáo ({start_d.strftime('%d%m%Y')} - {end_d.strftime('%d%m%Y')})",
                data=out_rep.getvalue(),
                file_name=f"BaoCao_BaoTri_{start_d.strftime('%d%m%Y')}_{end_d.strftime('%d%m%Y')}.xlsx"
            )

    with tab2:
        if not df_m.empty:
            m_sel = st.selectbox("Chọn máy cần xem sổ lý lịch:", [f"{r['MachineID']} - {r['MachineName']}" for _, r in df_m.iterrows()])
            mid = m_sel.split(" - ")[0].strip()
            m_wo = df_wo[df_wo["MachineID"].astype(str) == mid] if not df_wo.empty else pd.DataFrame()
            st.write(f"**Tổng số lần sửa chữa:** {len(m_wo)} lần | **Tổng giờ dừng máy tích lũy:** {round(pd.to_numeric(m_wo['DowntimeHours'], errors='coerce').fillna(0).sum(), 2) if not m_wo.empty else 0} giờ")
            st.dataframe(m_wo, use_container_width=True)

    with tab3:
        st.write("Tải về toàn bộ dữ liệu gốc của tất cả 8 bảng trên Google Trang tính:")
        out_all = io.BytesIO()
        with pd.ExcelWriter(out_all, engine="openpyxl") as writer:
            for sh in ["Machines", "Plans", "Tasks", "Parts", "WorkRequests", "WorkOrders", "Staff", "WorkOrder_Parts"]:
                read_sheet(sh).to_excel(writer, sheet_name=sh, index=False)
        st.download_button("⬇️ Tải xuống Toàn bộ dữ liệu (.xlsx)", data=out_all.getvalue(), file_name=f"CMMS_FullData_{datetime.now().strftime('%d%m%Y')}.xlsx")

def render_plans_cloud(u):
    st.header("KẾ HOẠCH & HẠNG MỤC BẢO TRÌ ĐỊNH KỲ")
    df_pl = read_sheet("Plans")
    df_tk = read_sheet("Tasks")
    st.subheader("Danh sách Kế hoạch bảo trì (Maintenance_Plan)")
    st.dataframe(df_pl, use_container_width=True)

    if not df_pl.empty and u["role"] in ["Admin", "Maintenance"]:
        with st.expander("✅ Cập nhật ngày bảo trì tiếp theo (Hoàn thành kỳ bảo dưỡng)"):
            pl_opts = [f"{r['PlanID']} | {r['MachineID']} - {r['PlanName']}" for _, r in df_pl.iterrows()]
            sel_pl = st.selectbox("Chọn kế hoạch vừa thực hiện xong:", pl_opts)
            pid = sel_pl.split("|")[0].strip()
            next_d = st.date_input("Chọn ngày bảo trì kỳ tiếp theo (NextDueDate):", value=date.today())
            if st.button("Lưu cập nhật kỳ bảo trì"):
                update_row_by_id("Plans", "PlanID", pid, {"NextDueDate": next_d.strftime("%Y-%m-%d"), "Status": "Active"})
                st.success(f"Đã cập nhật lịch bảo trì tiếp theo cho {pid}!")
                st.rerun()

    st.subheader("Chi tiết Hạng mục kiểm tra (Maintenance_Tasks)")
    st.dataframe(df_tk, use_container_width=True)

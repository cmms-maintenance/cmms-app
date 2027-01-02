import streamlit as st
import pandas as pd
import io
from datetime import datetime, date, timedelta, timezone
from gsheet_db import read_sheet, update_row_by_id, save_planned_hours_batch

def get_vn_now():
    return datetime.now(timezone(timedelta(hours=7)))

def render_reports_cloud(u):
    st.header("BÁO CÁO DOWNTIME, TỶ LỆ SẴN SÀNG & LÝ LỊCH MÁY")
    df_m = read_sheet("Machines")
    df_wo = read_sheet("WorkOrders")
    try:
        df_plan_h = read_sheet("Planned")
    except Exception:
        df_plan_h = pd.DataFrame()

    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Thống kê & Biểu đồ Tháng/Năm",
        "⏱️ Nhập PlannedHours (65 máy)",
        "📖 Sổ lý lịch sửa chữa từng máy",
        "📥 Xuất toàn bộ dữ liệu gốc"
    ])

    with tab1:
        c_mode, c_year, c_month = st.columns(3)
        view_mode = c_mode.selectbox("Kỳ báo cáo:", ["Theo Tháng", "Theo Năm"])
        cur_y = get_vn_now().year
        avail_years = sorted(list(set([2025, 2026, 2027, cur_y, cur_y + 1])))
        sel_year = c_year.selectbox("Chọn Năm:", avail_years, index=avail_years.index(cur_y))

        if view_mode == "Theo Tháng":
            sel_month = c_month.selectbox("Chọn Tháng:", list(range(1, 13)), index=get_vn_now().month - 1)
            target_cols = [f"{sel_year}-{sel_month:02d}"]
            period_label = f"Thang_{sel_month:02d}_{sel_year}"
        else:
            sel_month = None
            target_cols = [f"{sel_year}-{m:02d}" for m in range(1, 13)]
            period_label = f"Nam_{sel_year}"

        c_dept, c_mach, c_sort = st.columns(3)
        dept_list = ["All"] + (sorted(df_m["Department"].astype(str).unique().tolist()) if not df_m.empty else [])
        sel_dept = c_dept.selectbox("Lọc theo Tổ:", dept_list)

        df_m_filtered = df_m.copy() if not df_m.empty else pd.DataFrame()
        if not df_m_filtered.empty and sel_dept != "All":
            df_m_filtered = df_m_filtered[df_m_filtered["Department"].astype(str) == sel_dept]

        mach_opts = ["All"] + ([f"{r['MachineID']} - {r['MachineName']}" for _, r in df_m_filtered.iterrows()] if not df_m_filtered.empty else [])
        sel_mach = c_mach.selectbox("Lọc theo Mã máy:", mach_opts)
        sort_by = c_sort.selectbox("Sắp xếp theo:", ["Downtime giảm dần", "Availability tăng dần", "Mã máy (A-Z)"])

        if not df_m_filtered.empty:
            if sel_mach != "All":
                m_code = sel_mach.split(" - ")[0].strip()
                df_m_filtered = df_m_filtered[df_m_filtered["MachineID"].astype(str).str.strip() == m_code]

            plan_map = {}
            if not df_plan_h.empty and "MachineID" in df_plan_h.columns:
                valid_cols = [col for col in target_cols if col in df_plan_h.columns]
                for _, r in df_plan_h.iterrows():
                    mid_key = str(r["MachineID"]).strip()
                    tot_p = sum(float(pd.to_numeric(r[col], errors="coerce") or 0) for col in valid_cols)
                    plan_map[mid_key] = tot_p

            df_m_filtered["PlannedHours"] = df_m_filtered["MachineID"].astype(str).str.strip().map(plan_map).fillna(0)
            df_wo_f = df_wo.copy() if not df_wo.empty else pd.DataFrame(columns=["MachineID", "DateTimeStart", "DowntimeHours", "Status"])
            if not df_wo_f.empty:
                if "Status" in df_wo_f.columns:
                    df_wo_f = df_wo_f[df_wo_f["Status"].astype(str).str.strip() != "Returned"]
                dt_series = pd.to_datetime(df_wo_f["DateTimeStart"], errors="coerce")
                if view_mode == "Theo Tháng":
                    df_wo_f = df_wo_f[(dt_series.dt.year == sel_year) & (dt_series.dt.month == sel_month)]
                else:
                    df_wo_f = df_wo_f[dt_series.dt.year == sel_year]

                if sel_mach != "All":
                    df_wo_f = df_wo_f[df_wo_f["MachineID"].astype(str).str.strip() == m_code]
                elif sel_dept != "All":
                    valid_mids = df_m_filtered["MachineID"].astype(str).str.strip().tolist()
                    df_wo_f = df_wo_f[df_wo_f["MachineID"].astype(str).str.strip().isin(valid_mids)]

                df_wo_f["DowntimeHours"] = pd.to_numeric(df_wo_f["DowntimeHours"].astype(str).str.replace(",", "."), errors="coerce").fillna(0)
                dt_sum = df_wo_f.groupby("MachineID")["DowntimeHours"].sum().reset_index()
                dt_sum["MachineID"] = dt_sum["MachineID"].astype(str).str.strip()
            else:
                dt_sum = pd.DataFrame(columns=["MachineID", "DowntimeHours"])

            df_m_filtered["MachineID"] = df_m_filtered["MachineID"].astype(str).str.strip()
            df_rep = pd.merge(
                df_m_filtered[["MachineID", "MachineName", "Department", "PlannedHours"]],
                dt_sum,
                on="MachineID",
                how="left"
            ).fillna({"DowntimeHours": 0})

            def calc_avail(row):
                p = row["PlannedHours"]
                d = row["DowntimeHours"]
                return round(max(((p - d) * 100) / p, 0.0), 2) if p > 0 else 0.0

            df_rep["Availability (%)"] = df_rep.apply(calc_avail, axis=1)
            if sort_by == "Downtime giảm dần":
                df_rep = df_rep.sort_values("DowntimeHours", ascending=False)
            elif sort_by == "Availability tăng dần":
                df_rep = df_rep.sort_values("Availability (%)", ascending=True)
            else:
                df_rep = df_rep.sort_values("MachineID", ascending=True)

            tot_plan = round(df_rep["PlannedHours"].sum(), 1)
            tot_down = round(df_rep["DowntimeHours"].sum(), 2)
            avg_avail = round(max(((tot_plan - tot_down) * 100) / tot_plan, 0.0), 2) if tot_plan > 0 else 0.0

            m1, m2, m3 = st.columns(3)
            m1.metric("⏱️ Tổng giờ kế hoạch", f"{tot_plan:,.1f} giờ")
            m2.metric("🛑 Tổng giờ dừng máy", f"{tot_down:,.2f} giờ")
            m3.metric("📈 Tỷ lệ sẵn sàng chung", f"{avg_avail}%")

            ch1, ch2 = st.columns(2)
            with ch1:
                st.subheader("🛑 Top máy dừng nhiều nhất (Giờ)")
                df_dt_chart = df_rep[df_rep["DowntimeHours"] > 0].sort_values("DowntimeHours", ascending=False).head(15)
                if not df_dt_chart.empty:
                    st.bar_chart(df_dt_chart.set_index("MachineID")["DowntimeHours"], color="#DE350B")
                else:
                    st.info("Chưa có dữ liệu dừng máy trong kỳ này.")

            with ch2:
                st.subheader("📈 Tỷ lệ sẵn sàng thiết bị (%)")
                df_av_chart = df_rep[df_rep["PlannedHours"] > 0].sort_values("Availability (%)", ascending=True).head(15)
                if not df_av_chart.empty:
                    st.bar_chart(df_av_chart.set_index("MachineID")["Availability (%)"], color="#00875A")
                else:
                    st.info("Chưa nhập giờ kế hoạch (PlannedHours) cho kỳ này.")

            st.subheader("📋 Bảng số liệu chi tiết")
            st.dataframe(df_rep, use_container_width=True)

            out_rep = io.BytesIO()
            with pd.ExcelWriter(out_rep, engine="openpyxl") as writer:
                df_rep.to_excel(writer, sheet_name="TongHop_Availability", index=False)
                if not df_wo_f.empty:
                    df_wo_f.to_excel(writer, sheet_name="ChiTiet_DungMay", index=False)

            mach_tag = m_code if sel_mach != "All" else sel_dept
            st.download_button(
                label=f"⬇️ Xuất Excel Báo cáo ({period_label} - {mach_tag})",
                data=out_rep.getvalue(),
                file_name=f"BaoCao_{period_label}_{mach_tag}.xlsx"
            )
    with tab2:
        st.subheader("⏱️ NHẬP GIỜ KẾ HOẠCH CHẠY MÁY (PLANNED HOURS)")
        st.caption("Chọn Năm và Tháng -> điền số giờ kế hoạch trực tiếp vào bảng bên dưới -> bấm Lưu.")

        if u["role"] in ["Admin", "Maintenance"] and not df_m.empty:
            cp1, cp2, cp3 = st.columns(3)
            cur_y = get_vn_now().year
            y_list = sorted(list(set([2025, 2026, 2027, cur_y, cur_y + 1])))
            in_year = cp1.selectbox("Năm kế hoạch:", y_list, index=y_list.index(cur_y), key="in_y")
            in_month = cp2.selectbox("Tháng kế hoạch:", list(range(1, 13)), index=get_vn_now().month - 1, key="in_m")
            default_h = cp3.number_input("Điền nhanh mặc định (giờ):", min_value=0.0, value=576.0, step=8.0)

            col_tag = f"{in_year}-{in_month:02d}"
            existing_vals = {}
            if not df_plan_h.empty and "MachineID" in df_plan_h.columns and col_tag in df_plan_h.columns:
                for _, r in df_plan_h.iterrows():
                    existing_vals[str(r["MachineID"]).strip()] = float(pd.to_numeric(r[col_tag], errors="coerce") or 0)

            df_input = df_m[["MachineID", "MachineName", "Department"]].copy()
            df_input["MachineID"] = df_input["MachineID"].astype(str).str.strip()
            df_input["PlannedHours"] = df_input["MachineID"].map(existing_vals).fillna(default_h)

            if st.button(f"🔄 Áp dụng mức {default_h} giờ cho toàn bộ máy tháng {col_tag}"):
                df_input["PlannedHours"] = default_h

            edited_df = st.data_editor(
                df_input,
                disabled=["MachineID", "MachineName", "Department"],
                use_container_width=True,
                height=450,
                key=f"editor_{col_tag}"
            )

            if st.button(f"💾 Lưu PlannedHours tháng {col_tag} lên Google Sheets", type="primary"):
                with st.spinner(f"Đang cập nhật cột {col_tag}..."):
                    save_planned_hours_batch(col_tag, edited_df)
                st.success(f"✅ Đã lưu thành công giờ kế hoạch tháng {col_tag}!")
                st.rerun()
        else:
            st.info("Chỉ tài khoản Admin hoặc Maintenance mới có quyền nhập PlannedHours.")

    with tab3:
        if not df_m.empty:
            m_sel = st.selectbox("Chọn máy cần xem sổ lý lịch:", [f"{r['MachineID']} - {r['MachineName']}" for _, r in df_m.iterrows()])
            mid = m_sel.split(" - ")[0].strip()
            m_wo = df_wo[df_wo["MachineID"].astype(str).str.strip() == mid] if not df_wo.empty else pd.DataFrame()
            tot_dt = round(pd.to_numeric(m_wo["DowntimeHours"].astype(str).str.replace(",", "."), errors="coerce").fillna(0).sum(), 2) if not m_wo.empty else 0
            st.write(f"**Tổng số lần sửa chữa:** {len(m_wo)} lần | **Tổng giờ dừng máy tích lũy:** {tot_dt} giờ")
            st.dataframe(m_wo, use_container_width=True)

    with tab4:
        st.write("Tải về toàn bộ dữ liệu gốc của tất cả các bảng trên Google Trang tính:")
        out_all = io.BytesIO()
        with pd.ExcelWriter(out_all, engine="openpyxl") as writer:
            for sh in ["Machines", "Plans", "Tasks", "Parts", "WorkRequests", "WorkOrders", "Staff", "WorkOrder_Parts", "Planned"]:
                try:
                    read_sheet(sh).to_excel(writer, sheet_name=sh, index=False)
                except Exception:
                    pass
        st.download_button("⬇️ Tải xuống Toàn bộ dữ liệu (.xlsx)", data=out_all.getvalue(), file_name=f"CMMS_FullData_{get_vn_now().strftime('%d%m%Y')}.xlsx")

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

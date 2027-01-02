import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, timezone

def get_vn_now():
    return datetime.now(timezone(timedelta(hours=7)))
from gsheet_db import read_sheet, append_row, update_cell_by_id, upload_image_to_drive
from cloud_assets import render_machines_cloud, render_staff_cloud
from cloud_ops import render_parts_cloud, render_workorders_cloud
from cloud_reports import render_reports_cloud, render_plans_cloud

st.set_page_config(page_title="CMMS Quản lý Bảo trì", layout="wide")

st.markdown("""
<style>
[data-testid="stToolbarActions"], #MainMenu { display: none !important; }
header[data-testid="stHeader"] { background: transparent !important; }
footer { visibility: hidden !important; }
</style>
""", unsafe_allow_html=True)

if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is None:
    st.title("🔐 ĐĂNG NHẬP HỆ THỐNG BẢO TRÌ (CMMS)")
    df_staff = read_sheet("Staff")
    active_staff = df_staff[df_staff["Status"].astype(str) == "Active"] if not df_staff.empty else pd.DataFrame()

    with st.form("login_form"):
        if not active_staff.empty:
            staff_opts = [f"{r['FullName']} ({r['StaffID']})" for _, r in active_staff.iterrows()]
            selected_user = st.selectbox("Chọn tên thành viên đăng nhập", staff_opts)
        else:
            selected_user = ""
            st.warning("Chưa có danh sách nhân sự hoạt động.")

        password = st.text_input("Mật khẩu", type="password")
        if st.form_submit_button("Đăng nhập"):
            if selected_user:
                staff_id = selected_user.split("(")[-1].replace(")", "").strip()
                match = active_staff[active_staff["StaffID"].astype(str).str.strip() == staff_id]
                if not match.empty:
                    r = match.iloc[0]
                    saved_pw = str(r.get("Password", "123456")).strip() or "123456"
                    if password == saved_pw:
                        st.session_state.user = {"id": r["StaffID"], "name": r["FullName"], "dept": r["Department"], "role": r["Role"] or "Operator"}
                        st.rerun()
                    else:
                        st.error("Sai mật khẩu!")
else:
    u = st.session_state.user
    st.sidebar.success(f"👤 {u['name']} ({u['role']})")

    with st.sidebar.expander("🔑 Đổi mật khẩu cá nhân"):
        with st.form("self_change_pw", clear_on_submit=True):
            new_pw = st.text_input("Nhập mật khẩu mới", type="password")
            if st.form_submit_button("Lưu mật khẩu mới"):
                if len(new_pw.strip()) >= 4:
                    update_cell_by_id("Staff", "StaffID", u["id"], "Password", new_pw.strip())
                    st.success("Đã cập nhật mật khẩu lên Google Sheets!")
                else:
                    st.error("Mật khẩu phải từ 4 ký tự trở lên!")

    if st.sidebar.button("Đăng xuất"):
        st.session_state.user = None
        st.rerun()

    if u["role"] == "Operator":
        menu_list = ["🚨 1. Báo hỏng & Nghiệm thu", "🏭 6. Quản lý Máy móc"]
    elif u["role"] == "Maintenance":
        menu_list = ["🚨 1. Báo hỏng & Nghiệm thu", "🔧 2. Lệnh sửa chữa", "🗓️ 3. Bảo trì định kỳ", "📦 4. Kho vật tư", "📊 5. Báo cáo & Xuất Excel", "🏭 6. Quản lý Máy móc"]
    else:
        menu_list = ["🚨 1. Báo hỏng & Nghiệm thu", "🔧 2. Lệnh sửa chữa", "🗓️ 3. Bảo trì định kỳ", "📦 4. Kho vật tư", "📊 5. Báo cáo & Xuất Excel", "🏭 6. Quản lý Máy móc", "👥 7. Quản lý Nhân sự"]

    menu = st.sidebar.radio("Danh mục quản lý", menu_list)

    if menu == "🚨 1. Báo hỏng & Nghiệm thu":
        df_m = read_sheet("Machines")
        df_req = read_sheet("WorkRequests")
        df_wo = read_sheet("WorkOrders")

        tot_m = len(df_m)
        err_m = len(df_m[df_m["Status"].astype(str) == "Đang Hỏng"]) if not df_m.empty else 0
        pend_r = len(df_req[df_req["Status"].astype(str) == "Pending"]) if not df_req.empty else 0
        ver_r = len(df_req[df_req["Status"].astype(str) == "Pending Verification"]) if not df_req.empty else 0

        st.markdown(f"""
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-bottom:12px;">
          <div style="background:#F0F4F8; padding:10px 12px; border-radius:8px; border-left:4px solid #0052CC;">
            <div style="font-size:12px; color:#5E6C84;">Tổng số máy</div>
            <div style="font-size:22px; font-weight:700; color:#172B4D;">{tot_m}</div>
          </div>
          <div style="background:#FFF0F0; padding:10px 12px; border-radius:8px; border-left:4px solid #DE350B;">
            <div style="font-size:12px; color:#5E6C84;">Máy đang hỏng</div>
            <div style="font-size:22px; font-weight:700; color:#DE350B;">{err_m}</div>
          </div>
          <div style="background:#FFFAE6; padding:10px 12px; border-radius:8px; border-left:4px solid #FF991F;">
            <div style="font-size:12px; color:#5E6C84;">Chờ Bảo trì sửa</div>
            <div style="font-size:22px; font-weight:700; color:#B65C02;">{pend_r}</div>
          </div>
          <div style="background:#E3FCEF; padding:10px 12px; border-radius:8px; border-left:4px solid #00875A;">
            <div style="font-size:12px; color:#5E6C84;">Chờ SX nghiệm thu</div>
            <div style="font-size:22px; font-weight:700; color:#006644;">{ver_r}</div>
          </div>
        </div>
        """, unsafe_allow_html=True)

            tab_bao, tab_nghiemthu = st.tabs(["🚨 Tạo phiếu báo hỏng mới", "✅ Nghiệm thu sau sửa chữa (Bước 2)"])

                with tab_bao:
            m_list = [f"{r['MachineID']} - {r['MachineName']} ({r['Department']})" for _, r in df_m.iterrows()] if not df_m.empty else []
            with st.form("req_form", clear_on_submit=True):
                col1, col2 = st.columns(2)
                m_choice = col1.selectbox("Chọn máy gặp sự cố", m_list)
                priority = col2.selectbox("Mức độ ưu tiên", ["High", "Medium", "Low"])
                issue = st.text_area("Mô tả sự cố *")
                notes = st.text_input("Ghi chú thêm")
                img_file = st.file_uploader("📸 Chụp ảnh sự cố (Lưu vào CMMS_Images)", type=["jpg", "jpeg", "png"])

                if st.form_submit_button("Gửi phiếu báo hỏng"):
                    if issue.strip():
                        m_id = m_choice.split(" - ")[0].strip()
                        now_str = get_vn_now().strftime("%Y-%m-%d %H:%M:%S")
                        req_id = f"WR{get_vn_now().strftime('%d%m%y-%H%M%S')}"
                        with st.spinner("Đang tải ảnh lên thư mục CMMS_Images..."):
                            img_link = upload_image_to_drive(img_file, f"{req_id}_before.jpg") if img_file else ""
                        append_row("WorkRequests", [req_id, m_id, u['id'], now_str, issue, img_link, priority, "Pending", "", notes])
                        update_cell_by_id("Machines", "MachineID", m_id, "Status", "Đang Hỏng")

                        zalo_text = (
                            f"🚨 BÁO HỎNG THIẾT BỊ\n"
                            f"- Máy: {m_choice}\n"
                            f"- Mức độ: {priority}\n"
                            f"- Người báo: {u['name']} ({u['id']})\n"
                            f"- Thời gian: {now_str}\n"
                            f"- Sự cố: {issue.strip()}\n"
                            f"- Ghi chú: {notes.strip() if notes.strip() else 'Không có'}\n"
                            f"👉 Mời tổ Bảo trì tiếp nhận xử lý!"
                        )
                        st.session_state["last_zalo_msg"] = zalo_text
                        st.session_state["last_zalo_img"] = img_link
                        st.rerun()
                    else:
                        st.error("Vui lòng nhập mô tả sự cố!")

            if st.session_state.get("last_zalo_msg"):
                st.success("✅ Đã tạo phiếu báo hỏng thành công! Thực hiện 2 bước dưới để báo lên nhóm Zalo:")
                st.code(st.session_state["last_zalo_msg"], language="text")
                if st.session_state.get("last_zalo_img", "").startswith("http"):
                    st.image(st.session_state["last_zalo_img"], caption="📸 Ảnh hiện trường đã lưu (Nhấn giữ ảnh để lưu/gửi kèm lên Zalo nếu cần)", width=280)
                col_z1, col_z2 = st.columns([3, 1])
                col_z1.link_button(
                    "💬 MỞ NHÓM ZALO 15 THÀNH VIÊN ĐỂ DÁN & GỬI",
                    "https://zalo.me/g/imqyvg293",
                    type="primary",
                    use_container_width=True
                )
                if col_z2.button("Đóng thông báo", use_container_width=True):
                    del st.session_state["last_zalo_msg"]
                    st.session_state.pop("last_zalo_img", None)
                    st.rerun()

        with tab_nghiemthu:
            verify_df = df_req[df_req["Status"].astype(str) == "Pending Verification"] if not df_req.empty else pd.DataFrame()
            if not verify_df.empty:
                v_opts = [f"{r['RequestID']} | {r['MachineID']} - {r['IssueDescription']}" for _, r in verify_df.iterrows()]
                sel_v = st.selectbox("Chọn máy Bảo trì đã sửa xong, chờ Sản xuất xác nhận:", v_opts)
                v_req_id = sel_v.split("|")[0].strip()
                v_row = verify_df[verify_df["RequestID"].astype(str) == v_req_id].iloc[0]

                wo_match = df_wo[df_wo["RequestID"].astype(str) == v_req_id] if not df_wo.empty else pd.DataFrame()
                img_before = str(v_row.get("Attachment", "")).strip()
                img_after = str(wo_match.iloc[-1].get("Attachment2", "")).strip() if not wo_match.empty else ""

                if img_before or img_after:
                    ci1, ci2 = st.columns(2)
                    if img_before.startswith("http"):
                        ci1.image(img_before, caption="📸 Ảnh hiện trạng hư hỏng", width=320)
                    if img_after.startswith("http"):
                        ci2.image(img_after, caption="📸 Ảnh sau khi sửa chữa", width=320)

                v_note = st.text_input("Nhận xét tình trạng máy sau chạy thử:", value="Máy hoạt động ổn định")
                col_ok, col_no = st.columns(2)
                if col_ok.button("✅ Xác nhận ĐẠT & Đóng phiếu", type="primary"):
                    update_cell_by_id("WorkRequests", "RequestID", v_req_id, "Status", "Closed")
                    update_cell_by_id("WorkRequests", "RequestID", v_req_id, "Notes", f"[{u['id']} nghiệm thu]: {v_note}")
                    update_cell_by_id("Machines", "MachineID", v_row["MachineID"], "Status", "Bình Thường")
                    st.success(f"Đã nghiệm thu xong máy {v_row['MachineID']}!")
                    st.rerun()
                if col_no.button("❌ Chưa đạt - Trả lại Bảo trì sửa tiếp"):
                    update_cell_by_id("WorkRequests", "RequestID", v_req_id, "Status", "Pending")
                    update_cell_by_id("WorkRequests", "RequestID", v_req_id, "Notes", f"[{u['id']} trả lại]: {v_note}")
                    st.warning("Đã chuyển phiếu lại cho đội Bảo trì xử lý tiếp!")
                    st.rerun()
            else:
                st.info("Hiện không có máy nào đang chờ Sản xuất nghiệm thu.")

        st.subheader("📋 Danh sách phiếu báo hỏng")
        st.dataframe(
            df_req,
            column_config={"Attachment": st.column_config.ImageColumn("Ảnh sự cố", width="small")},
            use_container_width=True
        )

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

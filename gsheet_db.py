import streamlit as st
import pandas as pd
import gspread
import requests
import base64
from google.oauth2.service_account import Credentials

SHEET_ID = "10Vk2ghm_XATI08_fuTw-FtnyscqevImH4eomDTGUBV8"
APPS_SCRIPT_URL = "https://script.google.com/macros/s/AKfycbxGkiUkkTcNHa8Hdlte2AdFMWDlvFva9ernbMDjg3nclmG8VtjzJVSHj0mF0N2hM8AlSA/exec"

SHEET_MAP = {
    "Machines": "Assets_Machines",
    "Plans": "Maintenance_Plan",
    "Tasks": "Maintenance_Tasks",
    "Parts": "SpareParts_Inventory",
    "WorkRequests": "Work_Request",
    "WorkOrders": "Work_Order",
    "Staff": "Staff_Assignment",
    "WorkOrder_Parts": "WO_SpareParts",
    "Planned": "Planned_Hours"
}

@st.cache_resource
def get_client():
    creds_dict = dict(st.secrets["gcp_service_account"])
    s1 = "https://www.googleapis.com/auth/spreadsheets"
    s2 = "https://www.googleapis.com/auth/drive"
    creds = Credentials.from_service_account_info(creds_dict, scopes=[s1, s2])
    return gspread.authorize(creds)

def upload_image_to_drive(uploaded_file, filename):
    if uploaded_file is None:
        return ""
    try:
        b64_img = base64.b64encode(uploaded_file.getvalue()).decode("utf-8")
        res = requests.post(
            APPS_SCRIPT_URL,
            json={"image": b64_img, "filename": filename, "mimeType": uploaded_file.type},
            timeout=25
        )
        data = res.json()
        if data.get("status") == "success":
            return data["url"]
        return ""
    except Exception:
        return ""

def get_sheet(sheet_name):
    real_name = SHEET_MAP.get(sheet_name, sheet_name)
    return get_client().open_by_key(SHEET_ID).worksheet(real_name)

@st.cache_data(ttl=120)
def read_sheet(sheet_name):
    ws = get_sheet(sheet_name)
    return pd.DataFrame(ws.get_all_records(value_render_option="UNFORMATTED_VALUE"))

def append_row(sheet_name, row_values):
    ws = get_sheet(sheet_name)
    ws.append_row(row_values, value_input_option="USER_ENTERED")
    st.cache_data.clear()

def update_cell_by_id(sheet_name, id_col_name, id_val, target_col_name, new_val):
    ws = get_sheet(sheet_name)
    headers = ws.row_values(1)
    id_idx = headers.index(id_col_name) + 1
    target_idx = headers.index(target_col_name) + 1
    cell = ws.find(str(id_val).strip(), in_column=id_idx)
    if cell:
        ws.update_cell(cell.row, target_idx, new_val)
    st.cache_data.clear()

def update_row_by_id(sheet_name, id_col_name, id_val, updated_dict):
    ws = get_sheet(sheet_name)
    headers = ws.row_values(1)
    id_idx = headers.index(id_col_name) + 1
    cell = ws.find(str(id_val).strip(), in_column=id_idx)
    if cell:
        row_vals = ws.row_values(cell.row)
        while len(row_vals) < len(headers):
            row_vals.append("")
        for col_name, val in updated_dict.items():
            if col_name in headers:
                row_vals[headers.index(col_name)] = val
        ws.update(f"A{cell.row}", [row_vals], value_input_option="USER_ENTERED")
    st.cache_data.clear()

def delete_row_by_id(sheet_name, id_col_name, id_val):
    ws = get_sheet(sheet_name)
    headers = ws.row_values(1)
    id_idx = headers.index(id_col_name) + 1
    cell = ws.find(str(id_val).strip(), in_column=id_idx)
    if cell:
        ws.delete_rows(cell.row)
    st.cache_data.clear()

def save_planned_hours_batch(month_col, df_edited):
    ws = get_sheet("Planned")
    headers = ws.row_values(1)
    if not headers:
        headers = ["MachineID"]
    if month_col not in headers:
        headers.append(month_col)
    
    records = ws.get_all_records()
    existing_map = {str(r.get("MachineID", "")).strip(): r for r in records if str(r.get("MachineID", "")).strip()}
    
    for _, row in df_edited.iterrows():
        mid = str(row["MachineID"]).strip()
        val = float(pd.to_numeric(row["PlannedHours"], errors="coerce") or 0)
        if mid not in existing_map:
            existing_map[mid] = {"MachineID": mid}
        existing_map[mid][month_col] = val

    new_matrix = [headers]
    for mid, r_dict in existing_map.items():
        new_matrix.append([r_dict.get(h, 0 if h != "MachineID" else mid) for h in headers])

    ws.clear()
    ws.update("A1", new_matrix, value_input_option="USER_ENTERED")
    st.cache_data.clear()

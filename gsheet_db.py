import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import io
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

DRIVE_FOLDER_ID = "1zzpmJilu-DcKR26iG7m6vM08qOPKJnUF"


SHEET_ID = "10Vk2ghm_XATI08_fuTw-FtnyscqevImH4eomDTGUBV8"

SHEET_MAP = {
    "Machines": "Assets_Machines",
    "Plans": "Maintenance_Plan",
    "Tasks": "Maintenance_Tasks",
    "Parts": "SpareParts_Inventory",
    "WorkRequests": "Work_Request",
    "WorkOrders": "Work_Order",
    "Staff": "Staff_Assignment",
    "WorkOrder_Parts": "WO_SpareParts"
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
        creds = get_client().auth
        drive_service = build("drive", "v3", credentials=creds)
        file_metadata = {"name": filename, "parents": [DRIVE_FOLDER_ID]}
        media = MediaIoBaseUpload(io.BytesIO(uploaded_file.getbuffer()), mimetype=uploaded_file.type, resumable=True)
        file = drive_service.files().create(body=file_metadata, media_body=media, fields="id, webViewLink").execute()
        drive_service.permissions().create(fileId=file.get("id"), body={"type": "anyone", "role": "reader"}).execute()
        return file.get("webViewLink", "")
    except Exception as e:
        st.warning(f"Không thể tải ảnh lên Drive: {e}")
        return ""

def get_sheet(sheet_name):
    real_name = SHEET_MAP.get(sheet_name, sheet_name)
    client = get_client()
    return client.open_by_key(SHEET_ID).worksheet(real_name)

@st.cache_data(ttl=15)
def read_sheet(sheet_name):
    ws = get_sheet(sheet_name)
    data = ws.get_all_records()
    return pd.DataFrame(data)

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

"""Google Drive helpers for the dynamic topic modeling app."""

import io
import os
import json
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

CREDENTIALS_FILE = Path(os.environ.get("CREDENTIALS_DIR", "/credentials")) / "credentials.json"
TOKEN_FILE = Path(os.environ.get("CREDENTIALS_DIR", "/credentials")) / "token.json"

# Path inside Google Drive to the data folder
DRIVE_DATA_PATH = os.environ.get("DRIVE_DATA_PATH", "topic_modeling_analysis/topic_modeling_output").strip("/").split("/")


def get_drive_service():
    """Return an authenticated Drive v3 service, or raise if credentials are missing."""
    creds = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        TOKEN_FILE.write_text(creds.to_json())

    if not creds or not creds.valid:
        if not CREDENTIALS_FILE.exists():
            raise FileNotFoundError(
                f"Credentials file not found at '{CREDENTIALS_FILE}'. "
                "Download it from Google Cloud Console (OAuth 2.0 client) "
                "and mount it into the container."
            )
        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
        creds = flow.run_local_server(port=0)
        TOKEN_FILE.write_text(creds.to_json())

    return build("drive", "v3", credentials=creds)


def _find_folder_id(service, name: str, parent_id: str = "root") -> str | None:
    """Return the Drive folder ID of `name` inside `parent_id`, or None.

    Handles both regular folders and Drive Folder Shortcuts (e.g. shortcuts to
    folders shared by another user).
    """
    response = service.files().list(
        q=(
            f"name='{name}' "
            f"and '{parent_id}' in parents "
            "and ("
            "mimeType='application/vnd.google-apps.folder' "
            "or mimeType='application/vnd.google-apps.shortcut'"
            ") "
            "and trashed=false"
        ),
        fields="files(id, name, mimeType, shortcutDetails)",
        pageSize=10,
    ).execute()
    files = response.get("files", [])
    if not files:
        return None
    entry = files[0]
    # If it's a shortcut, resolve to the target folder ID
    if entry.get("mimeType") == "application/vnd.google-apps.shortcut":
        return entry.get("shortcutDetails", {}).get("targetId")
    return entry["id"]


def get_data_folder_id(service) -> str | None:
    """Traverse DRIVE_DATA_PATH and return the final folder's ID."""
    folder_id = "root"
    for name in DRIVE_DATA_PATH:
        folder_id = _find_folder_id(service, name, parent_id=folder_id)
        if folder_id is None:
            return None
    return folder_id


def list_drive_experiments(service) -> list[dict]:
    """Return list of {id, name} dicts for subfolders of the data folder."""
    folder_id = get_data_folder_id(service)
    if folder_id is None:
        raise FileNotFoundError(
            f"Could not find '{'/'.join(DRIVE_DATA_PATH)}' in Google Drive."
        )
    response = service.files().list(
        q=(
            f"'{folder_id}' in parents "
            "and mimeType='application/vnd.google-apps.folder' "
            "and trashed=false"
        ),
        fields="files(id, name)",
        orderBy="name",
    ).execute()
    return response.get("files", [])


def list_drive_subfolders(service, parent_id: str) -> list[dict]:
    """Return list of {id, name} dicts for direct subfolders of parent_id."""
    response = (
        service.files()
        .list(
            q=(
                f"'{parent_id}' in parents "
                "and mimeType='application/vnd.google-apps.folder' "
                "and trashed=false"
            ),
            fields="files(id, name)",
            orderBy="name",
        )
        .execute()
    )
    return response.get("files", [])


def get_drive_file_id(service, parent_id: str, name: str) -> str | None:
    """Return the Drive file ID of `name` inside `parent_id`, or None."""
    response = (
        service.files()
        .list(
            q=(
                f"name='{name}' "
                f"and '{parent_id}' in parents "
                "and mimeType!='application/vnd.google-apps.folder' "
                "and trashed=false"
            ),
            fields="files(id, name)",
            pageSize=5,
        )
        .execute()
    )
    files = response.get("files", [])
    return files[0]["id"] if files else None


def read_drive_json(service, parent_id: str, filename: str) -> dict:
    """Download and parse a JSON file from a Drive folder."""
    file_id = get_drive_file_id(service, parent_id, filename)
    if file_id is None:
        raise FileNotFoundError(f"'{filename}' not found in Drive folder.")
    buf = io.BytesIO()
    downloader = MediaIoBaseDownload(buf, service.files().get_media(fileId=file_id))
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return json.loads(buf.getvalue().decode())


def download_drive_file(service, file_id: str, dest_path: Path) -> None:
    """Download a single Drive file to dest_path."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    downloader = MediaIoBaseDownload(buf, service.files().get_media(fileId=file_id))
    done = False
    while not done:
        _, done = downloader.next_chunk()
    dest_path.write_bytes(buf.getvalue())


def download_drive_folder(service, folder_id: str, dest_dir: Path) -> None:
    """Recursively download all files in a Drive folder to dest_dir."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    response = (
        service.files()
        .list(
            q=f"'{folder_id}' in parents and trashed=false",
            fields="files(id, name, mimeType)",
            pageSize=1000,
        )
        .execute()
    )
    for item in response.get("files", []):
        if item["mimeType"] == "application/vnd.google-apps.folder":
            download_drive_folder(service, item["id"], dest_dir / item["name"])
        elif item["mimeType"] != "application/vnd.google-apps.shortcut":
            download_drive_file(service, item["id"], dest_dir / item["name"])

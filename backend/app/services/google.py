"""Google Drive and Sheets service.

All Google API calls are synchronous (google-api-python-client), so every
public function wraps the sync work in asyncio.to_thread to keep the event
loop free.
"""

import asyncio
import logging
import re
from datetime import date
from uuid import UUID

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaInMemoryUpload
from sqlalchemy import select

from app.config import settings
from app.database import AsyncSessionLocal

logger = logging.getLogger(__name__)

SCOPES = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/spreadsheets",
]

_FOLDER_NAME = "JobCopilot"
_SHEET_NAME = "JobCopilot — Applications"
_HEADERS = [["Date", "Company", "Job Title", "URL", "Fit Score", "Language", "CV Doc", "Cover Letter"]]


def _creds(refresh_token: str) -> Credentials:
    c = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=SCOPES,
    )
    c.refresh(Request())
    return c


def _safe_name(s: str, max_len: int = 80) -> str:
    """Strip characters invalid in Google Drive names."""
    return re.sub(r'[/\\:*?"<>|]', '-', s)[:max_len].strip()


def _is_section_header(content: str) -> bool:
    """Return True if all alpha characters in content are uppercase (e.g. WORK EXPERIENCE)."""
    alpha = re.sub(r'[^a-zA-Z]', '', content)
    return bool(alpha) and alpha.isupper()


def _cv_to_html(text: str) -> str:
    """Convert CV plain text with **bold** markers to styled HTML for Google Drive import."""
    lines = text.split('\n')
    parts = [
        '<html><body style="font-family: Arial, sans-serif; font-size: 11pt; margin: 40px;">'
    ]
    in_list = False
    name_written = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if in_list:
                parts.append('</ul>')
                in_list = False
            continue

        full_bold = re.fullmatch(r'\*\*(.+?)\*\*', stripped)
        if full_bold:
            content = full_bold.group(1)
            if in_list:
                parts.append('</ul>')
                in_list = False
            if not name_written:
                parts.append(
                    f'<h1 style="color: #1155CC; font-family: Arial, sans-serif; '
                    f'font-size: 18pt; margin-bottom: 4px;">{content}</h1>'
                )
                name_written = True
            elif _is_section_header(content):
                parts.append(
                    f'<h2 style="color: #1155CC; font-family: Arial, sans-serif; '
                    f'font-size: 12pt; font-weight: bold; border-bottom: 1px solid #1155CC; '
                    f'padding-bottom: 2px; margin-top: 16px;">{content}</h2>'
                )
            else:
                parts.append(
                    f'<p style="font-family: Arial, sans-serif; font-weight: bold; '
                    f'margin: 4px 0;">{content}</p>'
                )
        elif stripped.startswith('•'):
            if not in_list:
                parts.append('<ul style="margin: 4px 0; padding-left: 20px;">')
                in_list = True
            bullet_text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', stripped[1:].strip())
            parts.append(
                f'<li style="font-family: Arial, sans-serif; font-size: 11pt; '
                f'margin-bottom: 2px;">{bullet_text}</li>'
            )
        else:
            if in_list:
                parts.append('</ul>')
                in_list = False
            html_line = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', stripped)
            parts.append(
                f'<p style="font-family: Arial, sans-serif; font-size: 11pt; '
                f'margin: 2px 0;">{html_line}</p>'
            )

    if in_list:
        parts.append('</ul>')
    parts.append('</body></html>')
    return '\n'.join(parts)


def _cover_letter_to_html(text: str) -> str:
    """Convert cover letter plain text to styled HTML for Google Drive import."""
    paragraphs = [p.strip() for p in text.strip().split('\n\n') if p.strip()]
    parts = [
        '<html><body style="font-family: Arial, sans-serif; font-size: 11pt; margin: 40px;">'
    ]
    for p in paragraphs:
        p = p.replace('\n', ' ')
        parts.append(
            f'<p style="font-family: Arial, sans-serif; font-size: 11pt; '
            f'margin-bottom: 14pt; line-height: 1.4;">{p}</p>'
        )
    parts.append('</body></html>')
    return '\n'.join(parts)


# ---------------------------------------------------------------------------
# Folder
# ---------------------------------------------------------------------------

def _sync_ensure_folder(refresh_token: str) -> str:
    creds = _creds(refresh_token)
    drive = build("drive", "v3", credentials=creds)

    res = drive.files().list(
        q=(
            f"name='{_FOLDER_NAME}' "
            "and mimeType='application/vnd.google-apps.folder' "
            "and trashed=false"
        ),
        spaces="drive",
        fields="files(id)",
    ).execute()
    files = res.get("files", [])
    if files:
        return files[0]["id"]

    folder = drive.files().create(
        body={"name": _FOLDER_NAME, "mimeType": "application/vnd.google-apps.folder"},
        fields="id",
    ).execute()
    return folder["id"]


# ---------------------------------------------------------------------------
# Tracking sheet
# ---------------------------------------------------------------------------

def _sync_ensure_sheet(refresh_token: str, folder_id: str) -> str:
    creds = _creds(refresh_token)
    drive = build("drive", "v3", credentials=creds)
    sheets = build("sheets", "v4", credentials=creds)

    res = drive.files().list(
        q=(
            f"name='{_SHEET_NAME}' "
            "and mimeType='application/vnd.google-apps.spreadsheet' "
            f"and '{folder_id}' in parents "
            "and trashed=false"
        ),
        fields="files(id)",
    ).execute()
    files = res.get("files", [])
    if files:
        return files[0]["id"]

    ss = sheets.spreadsheets().create(
        body={"properties": {"title": _SHEET_NAME}},
        fields="spreadsheetId",
    ).execute()
    sheet_id = ss["spreadsheetId"]

    drive.files().update(
        fileId=sheet_id,
        addParents=folder_id,
        removeParents="root",
        fields="id",
    ).execute()

    sheets.spreadsheets().values().update(
        spreadsheetId=sheet_id,
        range="A1",
        valueInputOption="RAW",
        body={"values": _HEADERS},
    ).execute()

    return sheet_id


# ---------------------------------------------------------------------------
# Push analysis result
# ---------------------------------------------------------------------------

def _sync_push(
    refresh_token: str,
    folder_id: str,
    sheet_id: str,
    tailored_cv: str,
    cover_letter: str,
    company: str,
    job_title: str,
    fit_score: str,
    language: str,
    job_url: str | None,
) -> tuple[str, str, str]:
    """Create Drive subfolder + formatted CV Doc + cover letter Doc, append sheet row.

    Returns (subfolder_id, cv_doc_id, cover_letter_doc_id).
    """
    creds = _creds(refresh_token)
    drive = build("drive", "v3", credentials=creds)
    sheets = build("sheets", "v4", credentials=creds)

    # Per-analysis subfolder inside master folder
    subfolder_name = _safe_name(f"{company} — {job_title}")
    subfolder = drive.files().create(
        body={
            "name": subfolder_name,
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [folder_id],
        },
        fields="id",
    ).execute()
    subfolder_id = subfolder["id"]

    # Tailored CV as formatted Google Doc (HTML → Drive conversion)
    cv_html = _cv_to_html(tailored_cv)
    cv_doc = drive.files().create(
        body={
            "name": _safe_name(f"{company} — {job_title} — CV"),
            "mimeType": "application/vnd.google-apps.document",
            "parents": [subfolder_id],
        },
        media_body=MediaInMemoryUpload(
            cv_html.encode("utf-8"),
            mimetype="text/html",
        ),
        fields="id, webViewLink",
    ).execute()
    cv_doc_id = cv_doc["id"]
    cv_doc_url = cv_doc.get("webViewLink", "")

    # Cover letter as Google Doc
    cover_letter_doc_id = ""
    cl_doc_url = ""
    if cover_letter.strip():
        cl_html = _cover_letter_to_html(cover_letter)
        cl_doc = drive.files().create(
            body={
                "name": _safe_name(f"{company} — {job_title} — Cover Letter"),
                "mimeType": "application/vnd.google-apps.document",
                "parents": [subfolder_id],
            },
            media_body=MediaInMemoryUpload(
                cl_html.encode("utf-8"),
                mimetype="text/html",
            ),
            fields="id, webViewLink",
        ).execute()
        cover_letter_doc_id = cl_doc["id"]
        cl_doc_url = cl_doc.get("webViewLink", "")

    # Append row to tracking sheet
    sheets.spreadsheets().values().append(
        spreadsheetId=sheet_id,
        range="A:H",
        valueInputOption="RAW",
        insertDataOption="INSERT_ROWS",
        body={"values": [[
            str(date.today()),
            company,
            job_title,
            job_url or "",
            fit_score,
            language,
            cv_doc_url,
            cl_doc_url,
        ]]},
    ).execute()

    return subfolder_id, cv_doc_id, cover_letter_doc_id


# ---------------------------------------------------------------------------
# Public async API
# ---------------------------------------------------------------------------

async def ensure_drive_setup(refresh_token: str) -> tuple[str, str]:
    """Create the JobCopilot Drive folder and tracking sheet if they don't exist.

    Returns (folder_id, sheet_id).
    """
    folder_id = await asyncio.to_thread(_sync_ensure_folder, refresh_token)
    sheet_id = await asyncio.to_thread(_sync_ensure_sheet, refresh_token, folder_id)
    return folder_id, sheet_id


async def push_to_drive(
    *,
    refresh_token: str,
    folder_id: str,
    sheet_id: str,
    tailored_cv: str,
    cover_letter: str,
    company: str,
    job_title: str,
    fit_score: str,
    language: str,
    job_url: str | None,
    application_id: UUID,
) -> None:
    """Save tailored CV and cover letter as Google Docs, append a tracker row, and
    persist the Drive IDs to the application record.

    Errors are logged but never re-raised — Drive failure must not block the analysis response.
    """
    from app.models.application import Application  # deferred to avoid import-time circularity

    try:
        subfolder_id, cv_doc_id, cover_letter_doc_id = await asyncio.to_thread(
            _sync_push,
            refresh_token,
            folder_id,
            sheet_id,
            tailored_cv,
            cover_letter,
            company,
            job_title,
            fit_score,
            language,
            job_url,
        )

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Application).where(Application.id == application_id)
            )
            app = result.scalar_one_or_none()
            if app:
                app.drive_subfolder_id = subfolder_id
                app.drive_cv_doc_id = cv_doc_id
                app.drive_cover_letter_doc_id = cover_letter_doc_id
                await db.commit()

        logger.info("Drive push OK: %s — %s (cv=%s)", company, job_title, cv_doc_id)
    except Exception as exc:
        logger.error("Drive push failed for %s — %s: %s", company, job_title, exc)

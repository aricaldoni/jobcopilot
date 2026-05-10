"""Google Drive/Sheets response schemas."""

from pydantic import BaseModel


class ConnectUrl(BaseModel):
    url: str


class GoogleStatus(BaseModel):
    connected: bool
    drive_folder_id: str | None = None
    sheet_id: str | None = None

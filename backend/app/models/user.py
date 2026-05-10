import uuid
from sqlalchemy import Column, String, Text, Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id                  = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    google_id           = Column(String, unique=True, nullable=False)
    email               = Column(String, unique=True, nullable=False)
    name                = Column(String, nullable=False)              # From Google profile, read-only
    professional_name   = Column(String, nullable=True)              # Editable in Settings, used in CVs/prompts
    picture_url         = Column(String, nullable=True)
    preferred_language  = Column(String, nullable=True)              # 'es' | 'pt' | NULL (NULL = auto-detect)
    drive_folder_id     = Column(String, nullable=True)              # "JobCopilot" master folder in Drive
    sheet_id            = Column(String, nullable=True)              # Tracking Google Sheet ID
    google_refresh_token = Column(Text, nullable=True)               # Encrypted at rest by Supabase (MVP)
    created_at          = Column(DateTime(timezone=True), server_default=func.now())
    updated_at          = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    base_cvs            = relationship("BaseCV", back_populates="user", cascade="all, delete-orphan")
    applications        = relationship("Application", back_populates="user", cascade="all, delete-orphan")

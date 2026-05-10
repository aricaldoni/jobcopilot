import uuid
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class Application(Base):
    __tablename__ = "applications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    company = Column(Text, nullable=False)
    job_title = Column(Text, nullable=False)
    job_url = Column(Text, nullable=True)
    job_description = Column(Text, nullable=False)
    fit_score = Column(String, nullable=False)
    fit_summary = Column(Text, nullable=True)
    fit_strengths = Column(JSONB, nullable=False, default=list, server_default="[]")
    fit_gaps = Column(JSONB, nullable=False, default=list, server_default="[]")
    tailored_cv = Column(Text, nullable=True)
    cover_letter = Column(Text, nullable=True)
    language = Column(String, nullable=False, default="es", server_default="es")
    sufficient = Column(Boolean, nullable=False, default=True, server_default="true")
    analysis_result = Column(JSONB, nullable=True)
    claude_input_tokens = Column(Integer, nullable=True)
    claude_output_tokens = Column(Integer, nullable=True)
    drive_subfolder_id = Column(Text, nullable=True)
    drive_cv_doc_id = Column(Text, nullable=True)
    drive_cover_letter_doc_id = Column(Text, nullable=True)
    application_date = Column(Date, nullable=False, server_default=func.current_date())
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "fit_score IN ('STRONG', 'MODERATE', 'WEAK', 'INSUFFICIENT')",
            name="ck_applications_fit_score",
        ),
    )

    user = relationship("User", back_populates="applications")

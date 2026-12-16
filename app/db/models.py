import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Uuid, func, Index, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base

from sqlalchemy import ForeignKey

from sqlalchemy import Text , text

class InvitationCode(Base):
    """
    id : UUID
    code_hash: str
    expires_at: datetime
    created_at: datetime
    used_at: datetime | None
    revoked_at: datetime | None
    recipient_email: EmailStr | None
    """
    __tablename__ = "invitation_codes"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    code_hash: Mapped[str] = mapped_column(
        Text,
        unique=True,
        nullable=False
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    recipient_email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

class UserActionToken(Base):
    __tablename__ = "user_action_tokens"

    __table_args__ = (
        CheckConstraint(
            "purpose in ('email_verification','password_reset')",
            name="ck_user_action_tokens_purpose"
        ),
        Index(
            "ix_user_action_tokens_user_purpose_created",
            "user_id",
            "purpose",
            "created_at"
        )
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("users.user_id",ondelete="CASCADE"),
        nullable=False
    )

    purpose: Mapped[str] = mapped_column(
        String(32),
        nullable=False
    )

    token_hash: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    

class User(Base):
    __tablename__ = "users"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    username: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False
    )

    pass_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    registration_source: Mapped[str] = mapped_column(
        String(20),
        server_default="legacy",
        nullable=False
    )

    invitation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("invitation_codes.id"),
        nullable=True,
        unique=True
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False
    )

    verified_at: Mapped[datetime|None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

class Service(Base):
    __tablename__ = "services"

    service_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    service_name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False
    )

    client_id: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
        default=lambda:uuid.uuid4().hex
    )

    service_secret_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )
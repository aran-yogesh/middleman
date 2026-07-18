"""Call model: one row per inbound or outbound Vocal Bridge call."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import CallDirection, CallStatus


class Call(Base):
    """A voice call tied to a claim, with transcript and parsed outcome."""

    __tablename__ = "calls"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim_id: Mapped[int] = mapped_column(ForeignKey("claims.id", ondelete="CASCADE"))

    direction: Mapped[CallDirection] = mapped_column(Enum(CallDirection, native_enum=False, length=16))
    status: Mapped[CallStatus] = mapped_column(
        Enum(CallStatus, native_enum=False, length=16), default=CallStatus.INITIATED
    )
    vocalbridge_call_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)

    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    outcome: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    claim = relationship("Claim", back_populates="calls")

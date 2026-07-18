"""Claim model. Each claim maps to exactly one LangGraph thread_id."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Date, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import ClaimState


class Claim(Base):
    """A single insurance claim and its current state machine position."""

    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    policy_id: Mapped[int | None] = mapped_column(ForeignKey("policies.id"), nullable=True)

    # One LangGraph thread per claim (not per user).
    thread_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)

    state: Mapped[ClaimState] = mapped_column(
        Enum(ClaimState, native_enum=False, length=32), default=ClaimState.INTAKE
    )
    incident_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Assembled claim packet (structured JSON) once packet_ready.
    packet: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Outcome fields extracted from provider calls.
    reference_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    follow_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user = relationship("User", back_populates="claims")
    policy = relationship("Policy", back_populates="claims")
    calls = relationship("Call", back_populates="claim", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="claim", cascade="all, delete-orphan")

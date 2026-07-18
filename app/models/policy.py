"""Insurance policy model, populated from a parsed policy document."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Policy(Base):
    """One insurance policy belonging to a user."""

    __tablename__ = "policies"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    provider_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    provider_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    policy_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    coverage_details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="policies")
    claims = relationship("Claim", back_populates="policy")

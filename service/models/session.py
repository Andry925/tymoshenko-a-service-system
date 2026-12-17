from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from service.db.base import Base


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    device_type: Mapped[str] = mapped_column(Text)
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )


class Measurement(Base):
    __tablename__ = "measurements"

    session_id: Mapped[UUID] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"),
        primary_key=True,
    )
    number: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=False,
    )
    parameter: Mapped[str] = mapped_column(Text)
    value: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class MeasurementSession(Base):
    __tablename__ = "sessions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True)
    device_id: Mapped[str] = mapped_column(ForeignKey("devices.id"))
    operator_name: Mapped[str] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(Text)
    error_reason: Mapped[str | None] = mapped_column(Text)

    measurements: Mapped[list[Measurement]] = relationship(
        order_by=Measurement.number,
        lazy="raise",
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('passed', 'failed', 'error')",
            name="ck_sessions_status",
        ),
        CheckConstraint(
            "finished_at >= started_at",
            name="ck_sessions_finished_after_started",
        ),
        Index("ix_sessions_device_started_at", "device_id", "started_at"),
    )

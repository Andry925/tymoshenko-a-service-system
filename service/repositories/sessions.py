from datetime import UTC

from sqlalchemy import func, insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from service.models.session import Device, Measurement, MeasurementSession
from service.models.test_result import TestResult
from service.schemas.session import SessionCreate


async def save_session(db: AsyncSession, data: SessionCreate) -> bool:
    await touch_device(db, data)

    new_id = await db.scalar(
        pg_insert(MeasurementSession)
        .values(**data.model_dump(exclude={"device_type", "measurements"}))
        .on_conflict_do_nothing(index_elements=[MeasurementSession.id])
        .returning(MeasurementSession.id)
    )
    if new_id is None:
        return False

    if data.measurements:
        await db.execute(
            insert(Measurement),
            [
                {"session_id": data.id, **point.model_dump()}
                for point in data.measurements
            ],
        )

    if data.status != "error":
        await add_to_statistics(db, data)

    return True


async def touch_device(db: AsyncSession, data: SessionCreate) -> None:
    await db.execute(
        pg_insert(Device)
        .values(id=data.device_id, device_type=data.device_type)
        .on_conflict_do_update(
            index_elements=[Device.id],
            set_={"device_type": data.device_type, "last_seen_at": func.now()},
        )
    )


async def add_to_statistics(db: AsyncSession, data: SessionCreate) -> None:
    await db.execute(
        insert(TestResult).values(
            device_type=data.device_type,
            operator_name=data.operator_name,
            tested_at=data.finished_at.astimezone(UTC).replace(tzinfo=None),
            passed=data.status == "passed",
        )
    )


async def list_sessions(
    db: AsyncSession,
    device_id: str | None,
    limit: int,
) -> list[MeasurementSession]:
    query = (
        select(MeasurementSession)
        .options(selectinload(MeasurementSession.measurements))
        .order_by(MeasurementSession.started_at.desc(), MeasurementSession.id)
        .limit(limit)
    )
    if device_id:
        query = query.where(MeasurementSession.device_id == device_id)

    return list(await db.scalars(query))

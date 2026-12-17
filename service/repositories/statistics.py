from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from service.models.test_result import TestResult


async def get_statistics(
    db: AsyncSession,
    operator: str | None = None,
    device_type: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
):
    query = (
        select(
            TestResult.device_type,
            func.count().label("total_tests"),
            func.count().filter(TestResult.passed.is_(True)).label("successful_tests"),
            func.count().filter(TestResult.passed.is_(False)).label("failed_tests"),
        )
        .group_by(TestResult.device_type)
        .order_by(TestResult.device_type)
    )

    if operator:
        query = query.where(TestResult.operator_name == operator)

    if device_type:
        query = query.where(TestResult.device_type == device_type)

    if date_from:
        query = query.where(func.date(TestResult.tested_at) >= date_from)

    if date_to:
        query = query.where(func.date(TestResult.tested_at) <= date_to)

    result = await db.execute(query)

    return [dict(row) for row in result.mappings().all()]

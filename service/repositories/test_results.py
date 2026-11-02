from sqlalchemy.ext.asyncio import AsyncSession

from service.models.test_result import TestResult
from service.schemas.test_result import TestResultCreate


async def create_test_result(
    db: AsyncSession,
    data: TestResultCreate,
) -> TestResult:
    test_result = TestResult(**data.model_dump())

    db.add(test_result)
    await db.flush()

    return test_result


async def delete_test_result(
    db: AsyncSession,
    record_id: int,
) -> bool:
    test_result = await db.get(TestResult, record_id)

    if test_result is None:
        return False

    await db.delete(test_result)
    return True

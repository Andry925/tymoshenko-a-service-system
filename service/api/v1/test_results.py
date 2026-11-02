from fastapi import APIRouter, HTTPException, status

from service.api.dependencies import DbSession
from service.repositories import test_results as repository
from service.schemas.test_result import (
    TestResultCreate,
    TestResultResponse,
)

router = APIRouter(
    prefix="/test_result",
    tags=["Test Results"],
)


@router.post(
    "",
    response_model=TestResultResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_test_result(
    data: TestResultCreate,
    db: DbSession,
):
    async with db.begin():
        result = await repository.create_test_result(db, data)

    return result


@router.delete(
    "/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_test_result(
    record_id: int,
    db: DbSession,
):
    async with db.begin():
        deleted = await repository.delete_test_result(
            db,
            record_id,
        )

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Test result not found",
            )

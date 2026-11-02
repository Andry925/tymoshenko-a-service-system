from datetime import date

from fastapi import APIRouter

from service.api.dependencies import DbSession
from service.repositories.statistics import get_statistics
from service.schemas.statistics import StatisticsResponse

router = APIRouter(tags=["Statistics"])


@router.get("/stat", response_model=list[StatisticsResponse])
async def statistics(
    db: DbSession,
    operator: str | None = None,
    device_type: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
):
    return await get_statistics(
        db=db,
        operator=operator,
        device_type=device_type,
        date_from=date_from,
        date_to=date_to,
    )

from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from service.api.dependencies import DbSession
from service.repositories import sessions as repository
from service.schemas.session import (
    SessionAccepted,
    SessionCreate,
    SessionResponse,
)

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.post(
    "",
    response_model=SessionAccepted,
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"description": "Already saved earlier"}},
)
async def create_session(
    data: SessionCreate,
    db: DbSession,
    response: Response,
):
    async with db.begin():
        created = await repository.save_session(db, data)

    if not created:
        response.status_code = status.HTTP_200_OK

    return SessionAccepted(id=data.id, created=created)


@router.get("", response_model=list[SessionResponse])
async def get_sessions(
    db: DbSession,
    device_id: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
):
    return await repository.list_sessions(db, device_id=device_id, limit=limit)

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
)

from service.core.config import settings

engine = create_async_engine(
    settings.database_url,
)

SessionFactory = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
)

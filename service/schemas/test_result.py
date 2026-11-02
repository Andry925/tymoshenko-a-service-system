from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TestResultCreate(BaseModel):
    device_type: str
    operator_name: str
    tested_at: datetime
    passed: bool


class TestResultResponse(TestResultCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)

from pydantic import BaseModel, ConfigDict, NaiveDatetime


class TestResultCreate(BaseModel):
    device_type: str
    operator_name: str
    tested_at: NaiveDatetime
    passed: bool


class TestResultResponse(TestResultCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)

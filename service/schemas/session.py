from decimal import Decimal
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class MeasurementData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    number: int = Field(ge=1, le=10_000)
    parameter: NonEmptyStr
    value: Decimal = Field(max_digits=12, decimal_places=4)
    measured_at: AwareDatetime


class SessionCreate(BaseModel):
    id: UUID
    device_id: NonEmptyStr
    device_type: NonEmptyStr
    operator_name: NonEmptyStr
    started_at: AwareDatetime
    finished_at: AwareDatetime
    # "failed": the device is defective. "error": the measurement did not complete.
    status: Literal["passed", "failed", "error"]
    error_reason: NonEmptyStr | None = None
    measurements: list[MeasurementData] = []

    @model_validator(mode="after")
    def check_consistency(self) -> Self:
        if self.finished_at < self.started_at:
            raise ValueError("finished_at must not be earlier than started_at")
        if self.status == "error" and self.error_reason is None:
            raise ValueError("error_reason is required when status is 'error'")
        numbers = [point.number for point in self.measurements]
        if len(numbers) != len(set(numbers)):
            raise ValueError("measurement numbers must be unique")
        return self


class SessionAccepted(BaseModel):
    id: UUID
    created: bool


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    device_id: str
    operator_name: str
    started_at: AwareDatetime
    finished_at: AwareDatetime
    status: str
    error_reason: str | None
    measurements: list[MeasurementData]

from pydantic import BaseModel


class StatisticsResponse(BaseModel):
    device_type: str
    total_tests: int
    successful_tests: int
    failed_tests: int

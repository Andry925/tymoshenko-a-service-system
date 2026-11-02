import asyncio
import csv
from datetime import datetime
from pathlib import Path

from sqlalchemy import insert

from service.db.database import SessionFactory, engine
from service.models.test_result import TestResult

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CSV = PROJECT_ROOT / "data" / "test_results.csv"

IMPORT_SOURCE = "initial_test_results_csv"

EXPECTED_COLUMNS = {
    "Device type",
    "Operator",
    "Time",
    "Success",
}


def parse_csv(file_path: Path) -> list[dict]:
    records = []

    with file_path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        reader = csv.DictReader(file)

        for line_number, row in enumerate(reader, start=2):
            device_type = row["Device type"].strip()
            operator_name = row["Operator"].strip()
            success = row["Success"].strip()

            if not device_type or not operator_name:
                raise ValueError(f"Empty device type or operator at line {line_number}")

            if success not in {"0", "1"}:
                raise ValueError(f"Invalid Success value at line {line_number}")

            try:
                tested_at = datetime.strptime(
                    row["Time"].strip(),
                    "%Y-%m-%d %H:%M:%S",
                )
            except ValueError as exc:
                raise ValueError(f"Invalid date at line {line_number}") from exc

            records.append(
                {
                    "device_type": device_type,
                    "operator_name": operator_name,
                    "tested_at": tested_at,
                    "passed": success == "1",
                }
            )

    if not records:
        raise ValueError("CSV file is empty")

    return records


async def import_csv(file_path: Path) -> int:
    records = parse_csv(file_path)

    async with SessionFactory.begin() as session:
        await session.execute(
            insert(TestResult),
            records,
        )

    return len(records)


async def main():
    try:
        await import_csv(DEFAULT_CSV)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

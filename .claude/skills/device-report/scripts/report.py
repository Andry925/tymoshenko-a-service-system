"""Failure rate per device type for a period, compared with the previous one."""

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

DEFAULT_BASE_URL = "http://127.0.0.1:8000"
TIMEOUT_SECONDS = 5.0
MIN_TESTS = 30
NOTICEABLE_CHANGE = 0.10  # 10 percentage points


class ReportError(Exception):
    pass


@dataclass(frozen=True)
class Counts:
    total: int = 0
    failed: int = 0

    @property
    def failure_rate(self) -> float | None:
        return self.failed / self.total if self.total else None


def previous_period(*, start: date, end: date) -> tuple[date, date]:
    if end < start:
        raise ReportError("--to must not be earlier than --from")
    length = end - start + timedelta(days=1)
    return start - length, start - timedelta(days=1)


def has_enough_tests(*, current: Counts, previous: Counts) -> bool:
    return min(current.total, previous.total) >= MIN_TESTS


def extra_failures(*, current: Counts, previous: Counts) -> int:
    expected = current.total * previous.failure_rate
    return round(current.failed - expected)


def verdict(*, current: Counts, previous: Counts) -> str:
    if not has_enough_tests(current=current, previous=previous):
        return "мало даних"

    # Rounding keeps an exact 10-point change (0.5 - 0.4) from falling below 0.10.
    change = round(current.failure_rate - previous.failure_rate, 6)
    if change >= NOTICEABLE_CHANGE:
        return "варто перевірити"
    if change <= -NOTICEABLE_CHANGE:
        return "стало краще"
    return "без помітних змін"


def fetch_counts(
    *,
    base_url: str,
    start: date,
    end: date,
    device_type: str | None,
    operator: str | None,
) -> dict[str, Counts]:
    params = {"date_from": start.isoformat(), "date_to": end.isoformat()}
    if device_type:
        params["device_type"] = device_type
    if operator:
        params["operator"] = operator

    url = f"{base_url}/api/v1/stat?{urlencode(params)}"
    try:
        with urlopen(url, timeout=TIMEOUT_SECONDS) as response:
            rows = json.load(response)
        return {
            row["device_type"]: Counts(
                total=row["total_tests"],
                failed=row["failed_tests"],
            )
            for row in rows
        }
    except (URLError, OSError) as exc:
        raise ReportError(f"service request failed: {url}: {exc}") from exc
    except (ValueError, KeyError, TypeError) as exc:
        raise ReportError(f"unexpected service response: {url}") from exc


def format_counts(counts: Counts) -> str:
    if counts.failure_rate is None:
        return "-"
    return f"{counts.failure_rate:.1%} ({counts.failed}/{counts.total})"


def format_extra(*, current: Counts, previous: Counts) -> str:
    if not has_enough_tests(current=current, previous=previous):
        return "-"
    extra = extra_failures(current=current, previous=previous)
    return f"{extra:+d}" if extra else "0"


def render(*, current: dict[str, Counts], previous: dict[str, Counts]) -> str:
    lines = [
        "| Тип пристрою | Брак зараз | Брак раніше | Зайвий брак | Висновок |",
        "|---|---|---|---|---|",
    ]
    for name in sorted(current.keys() | previous.keys()):
        now = current.get(name, Counts())
        before = previous.get(name, Counts())
        lines.append(
            f"| {name} | {format_counts(now)} | {format_counts(before)} "
            f"| {format_extra(current=now, previous=before)} "
            f"| {verdict(current=now, previous=before)} |"
        )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="start", type=date.fromisoformat, required=True)
    parser.add_argument("--to", dest="end", type=date.fromisoformat, required=True)
    parser.add_argument("--device-type")
    parser.add_argument("--operator")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    filters = {
        "base_url": args.base_url.rstrip("/"),
        "device_type": args.device_type,
        "operator": args.operator,
    }
    try:
        before_start, before_end = previous_period(start=args.start, end=args.end)
        current = fetch_counts(start=args.start, end=args.end, **filters)
        previous = fetch_counts(start=before_start, end=before_end, **filters)
    except ReportError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1

    if not current and not previous:
        sys.stderr.write("error: no test results for these filters\n")
        return 1

    sys.stdout.write(
        f"Період: {args.start} - {args.end}, "
        f"порівняння: {before_start} - {before_end}\n\n"
        f"{render(current=current, previous=previous)}\n"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

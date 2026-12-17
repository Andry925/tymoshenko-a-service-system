import importlib.util
import sys
from datetime import date
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / ".claude/skills/device-report/scripts/report.py"
)
spec = importlib.util.spec_from_file_location("device_report", SCRIPT)
report = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = report
spec.loader.exec_module(report)


def test_previous_period_has_same_length_and_no_overlap():
    assert report.previous_period(start=date(2020, 3, 1), end=date(2020, 3, 31)) == (
        date(2020, 1, 30),
        date(2020, 2, 29),
    )


def test_previous_period_rejects_reversed_dates():
    with pytest.raises(report.ReportError):
        report.previous_period(start=date(2020, 2, 1), end=date(2020, 1, 1))


@pytest.mark.parametrize(
    ("current", "previous", "expected"),
    [
        ((100, 50), (100, 40), "варто перевірити"),  # exactly 10 points
        ((100, 49), (100, 40), "без помітних змін"),
        ((100, 40), (100, 50), "стало краще"),
        ((100, 41), (100, 50), "без помітних змін"),
        ((30, 30), (30, 0), "варто перевірити"),
        ((29, 29), (30, 0), "мало даних"),
        ((30, 30), (29, 0), "мало даних"),
        ((0, 0), (100, 10), "мало даних"),
        ((10, 4), (11, 9), "мало даних"),
    ],
)
def test_verdict(current, previous, expected):
    assert (
        report.verdict(
            current=report.Counts(total=current[0], failed=current[1]),
            previous=report.Counts(total=previous[0], failed=previous[1]),
        )
        == expected
    )


def test_extra_failures_compares_with_previous_rate():
    # 80 * 34/74 = 36.8 failures expected, 47 actual.
    assert (
        report.extra_failures(
            current=report.Counts(total=80, failed=47),
            previous=report.Counts(total=74, failed=34),
        )
        == 10
    )


def test_render_hides_extra_failures_when_there_is_little_data():
    table = report.render(
        current={
            "ThermoSensor": report.Counts(total=80, failed=47),
            "HumiditySensor": report.Counts(total=5, failed=5),
        },
        previous={"ThermoSensor": report.Counts(total=74, failed=34)},
    )
    assert table.splitlines()[2:] == [
        "| HumiditySensor | 100.0% (5/5) | - | - | мало даних |",
        "| ThermoSensor | 58.8% (47/80) | 45.9% (34/74) | +10 | варто перевірити |",
    ]


def test_unavailable_service_is_reported_as_error():
    with pytest.raises(report.ReportError):
        report.fetch_counts(
            base_url="http://127.0.0.1:1",
            start=date(2020, 1, 1),
            end=date(2020, 1, 31),
            device_type=None,
            operator=None,
        )

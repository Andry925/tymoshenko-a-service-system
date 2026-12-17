from decimal import Decimal

import pytest

from client.device_check import DeviceCheck, Limit, parse_limit
from client.device_hub import Reading
from service.schemas.session import SessionCreate


def make_check(*limits: Limit) -> DeviceCheck:
    return DeviceCheck(
        device_id="TS-001", device_type="ThermoSensor", limits=list(limits), now=0
    )


def add(check: DeviceCheck, *, times: int = 1, now: float = 0, **values) -> None:
    reading = Reading(
        device_id="TS-001",
        device_type="ThermoSensor",
        values={name: Decimal(str(value)) for name, value in values.items()},
    )
    for _ in range(times):
        check.add(reading, now=now)


TEMPERATURE = Limit("temperature", minimum=Decimal(20), maximum=Decimal(28))


@pytest.mark.parametrize("temperature", [20, 24, 28])
def test_values_within_limits_pass(temperature):
    check = make_check(TEMPERATURE)
    add(check, times=4, temperature=temperature)
    assert check.status == ""

    add(check, temperature=temperature)
    assert (check.status, check.reason) == ("passed", None)


@pytest.mark.parametrize(
    ("temperature", "reason"),
    [
        (28.1, "temperature 28.10 is above 28"),
        (19.9, "temperature 19.90 is below 20"),
    ],
)
def test_one_bad_value_fails_the_device(temperature, reason):
    check = make_check(TEMPERATURE)
    add(check, temperature=temperature)
    add(check, times=4, temperature=24)

    assert (check.status, check.reason) == ("failed", reason)


def test_every_chosen_parameter_is_checked():
    check = make_check(TEMPERATURE, Limit("battery", minimum=Decimal(20)))
    add(check, times=5, temperature=24, battery=15, humidity=45)

    assert (check.status, check.reason) == ("failed", "battery 15.00 is below 20")
    session = check.to_session(operator_name="Jack")
    assert len(session["measurements"]) == 10
    SessionCreate.model_validate(session)  # the service accepts this format


def test_silent_device_is_an_error_not_a_defect():
    check = make_check(TEMPERATURE)
    add(check, now=10, temperature=24)
    check.check_silence(now=13)
    assert check.status == ""

    check.check_silence(now=13.1)
    assert (check.status, check.reason) == ("error", "no data for 3 s")
    SessionCreate.model_validate(check.to_session(operator_name="Jack"))


def test_device_without_the_chosen_parameter_is_an_error():
    check = make_check(TEMPERATURE)
    add(check, power=60)
    assert check.status == "error"


def test_finished_check_does_not_change():
    check = make_check(TEMPERATURE)
    add(check, times=5, temperature=24)
    add(check, temperature=99)
    check.fail_to_finish("stopped")
    assert (check.status, check.readings) == ("passed", 5)


def test_parse_limit():
    assert parse_limit("t", " 1,5 ", "") == Limit("t", minimum=Decimal("1.5"))
    assert parse_limit("t", "", " ") is None
    for minimum, maximum in (("5", "1"), ("abc", ""), ("", "NaN")):
        with pytest.raises(ValueError):
            parse_limit("t", minimum, maximum)

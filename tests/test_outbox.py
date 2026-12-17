import httpx
import pytest

from client.outbox import Outbox

REQUEST = httpx.Request("POST", "http://test")


def status_error(code: int) -> httpx.HTTPStatusError:
    return httpx.HTTPStatusError(
        str(code), request=REQUEST, response=httpx.Response(code, request=REQUEST)
    )


class FakeService:
    def __init__(self):
        self.errors: dict[str, Exception] = {}
        self.received: list[str] = []

    def send(self, session: dict) -> None:
        if error := self.errors.get(session["id"]):
            raise error
        self.received.append(session["id"])


@pytest.fixture
def service():
    return FakeService()


@pytest.fixture
def outbox(tmp_path):
    outbox = Outbox(tmp_path)
    for session_id in ("b", "a"):
        outbox.add({"id": session_id})
    return outbox


def test_delivered_sessions_leave_the_queue_oldest_first(outbox, service):
    assert outbox.send_all(service.send) == 2
    assert service.received == ["b", "a"]
    assert outbox.pending() == []


@pytest.mark.parametrize(
    "error",
    [
        httpx.ConnectError("service is down"),
        httpx.ReadTimeout("no answer"),
        status_error(500),
        status_error(404),
    ],
)
def test_unavailable_service_keeps_everything_for_later(outbox, service, error):
    service.errors["b"] = error

    assert outbox.send_all(service.send) == 0
    assert len(outbox.pending()) == 2

    service.errors.clear()
    assert outbox.send_all(service.send) == 2


def test_rejected_session_does_not_block_the_queue(outbox, service, tmp_path):
    service.errors["b"] = status_error(422)

    assert outbox.send_all(service.send) == 1
    assert service.received == ["a"]
    assert outbox.pending() == []
    assert (tmp_path / "rejected" / "b.json").exists()


def test_queue_survives_restart(outbox, service, tmp_path):
    assert Outbox(tmp_path).send_all(service.send) == 2


def test_unfinished_file_is_ignored(outbox, tmp_path):
    (tmp_path / "c.tmp").write_text('{"id": ')
    assert len(outbox.pending()) == 2

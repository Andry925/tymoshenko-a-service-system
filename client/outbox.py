"""Finished sessions waiting on disk until the service accepts them."""

import json
import logging
import os
from collections.abc import Callable
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)


class Outbox:
    def __init__(self, directory: Path):
        self._directory = directory
        self._rejected = directory / "rejected"
        self._rejected.mkdir(parents=True, exist_ok=True)

    def add(self, session: dict) -> None:
        path = self._directory / f"{session['id']}.json"
        temporary = path.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(session, file)
            file.flush()
            os.fsync(file.fileno())
        temporary.replace(path)

    def pending(self) -> list[Path]:
        return sorted(
            self._directory.glob("*.json"),
            key=lambda path: path.stat().st_mtime_ns,
        )

    def send_all(self, send: Callable[[dict], None]) -> int:
        """
        Args:
            send: Delivers one session, raises httpx.HTTPError on failure.

        Returns:
            The number of delivered sessions.
        """
        delivered = 0
        for path in self.pending():
            session = json.loads(path.read_text(encoding="utf-8"))
            try:
                send(session)
            except httpx.HTTPError as exc:
                if is_invalid_data(exc):
                    logger.error("Session %s is rejected: %s", path.stem, exc)
                    path.replace(self._rejected / path.name)
                    continue
                logger.debug("Service is unavailable, will retry: %s", exc)
                break
            path.unlink()
            delivered += 1
        return delivered


def is_invalid_data(exc: httpx.HTTPError) -> bool:
    return (
        isinstance(exc, httpx.HTTPStatusError)
        and exc.response.status_code == httpx.codes.UNPROCESSABLE_ENTITY
    )

"""The reads of the recorder's database that stop with Home Assistant.

When Home Assistant stops, the recorder closes without waiting for the read one of its threads is in. With SQLite, it
closes the connection under the running query, which crashes Python (a segmentation fault): counting the rows of a
large database lasts long enough for that. With MariaDB / MySQL and PostgreSQL, the connection in use is left open, and
the stop waits up to 10 seconds for the query. So no read starts once Home Assistant stops, and the one running is
cancelled at the first step of the stop, well before the recorder closes (its last step).
"""

from __future__ import annotations

import asyncio
import logging
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any, Final

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

_LOGGER = logging.getLogger(__name__)

# Seconds between two cancellations: one only stops the query running at that instant
PACE: Final = 0.05
# Seconds waited for at most
WAIT: Final = 10

_lock = threading.Lock()
# The connections being read, and what cancels the query running on each, from another thread
_reading: dict[Any, Callable[[], Any]] = {}


class StoppingError(HomeAssistantError):
    """Home Assistant stops: the database is not read."""

    def __init__(self) -> None:
        super().__init__("Home Assistant is stopping")


def _canceller(session: Any, connection: Any) -> Callable[[], Any] | None:
    """What cancels the query running on a connection of the database's driver, called from another thread."""
    from sqlalchemy import text  # noqa: PLC0415

    # sqlite3 and psycopg2 do it themselves
    for name in ("interrupt", "cancel"):
        if callable(cancel := getattr(connection, name, None)):
            return cancel
    # mysqlclient and PyMySQL: the server is asked, through another connection
    if not callable(getattr(connection, "thread_id", None)):
        return None
    query = text(f"KILL QUERY {int(connection.thread_id())}")
    engine = session.get_bind()

    def kill() -> None:
        with engine.connect() as other:
            other.execute(query)

    return kill


@contextmanager
def reading(instance: Any) -> Iterator[Any]:
    """Run in the recorder's thread: a read-only session, cancelled when Home Assistant stops."""
    from homeassistant.components.recorder.util import session_scope  # noqa: PLC0415
    from sqlalchemy.exc import DBAPIError  # noqa: PLC0415

    if instance.hass.is_stopping:
        raise StoppingError
    cancelled: DBAPIError | None = None
    with session_scope(session=instance.get_session(), read_only=True) as session:
        connection = session.connection().connection.driver_connection
        cancel = _canceller(session, connection)
        if cancel is not None:
            with _lock:
                _reading[connection] = cancel
        try:
            yield session
        except DBAPIError as err:
            if not instance.hass.is_stopping:
                raise
            cancelled = err  # Raised out of the session, which would log it
        finally:
            with _lock:
                _reading.pop(connection, None)
    if cancelled is not None:
        raise StoppingError from cancelled


def _cancel_all() -> bool:
    """Cancel the queries running; False when no read is. The lock keeps each read until its query is cancelled."""
    with _lock:
        for cancel in _reading.values():
            try:
                cancel()
            except Exception:  # noqa: BLE001 - a server that does not answer: the recorder's own delay applies
                _LOGGER.debug("Query not cancelled", exc_info=True)
        return bool(_reading)


async def async_stop_reads(hass: HomeAssistant) -> None:
    """Home Assistant stops: end the reads running, and wait until they are over."""
    if not _reading:
        return
    try:
        async with asyncio.timeout(WAIT):
            while await hass.async_add_executor_job(_cancel_all):
                await asyncio.sleep(PACE)
    except TimeoutError:
        _LOGGER.warning("The read of the recorder's database did not end in %s seconds", WAIT)

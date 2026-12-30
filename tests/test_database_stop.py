"""The reads of the recorder's database end when Home Assistant stops, before the recorder closes its connections."""

from __future__ import annotations

import asyncio
import sqlite3
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import CoreState, HomeAssistant
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from custom_components.system_hub.database import _tables
from custom_components.system_hub.database.reading import (
    StoppingError,
    _cancel_all,
    _reading,
    async_stop_reads,
    reading,
)

from .test_database import _setup

# Would last for hours
ENDLESS = "WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT COUNT(*) FROM n"


@pytest.fixture
def instance(hass: HomeAssistant, tmp_path):
    """What the reads need of the recorder, on a database file."""
    path = tmp_path / "ha.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE states (state_id INTEGER)")
    db.close()
    engine = create_engine(f"sqlite:///{path}")
    yield SimpleNamespace(
        hass=hass, dialect_name="sqlite", db_url=str(engine.url), get_session=sessionmaker(bind=engine)
    )
    engine.dispose()


class Driver:
    """A connection of mysqlclient or PyMySQL."""

    def __init__(self, thread: int) -> None:
        self._thread = thread

    def thread_id(self) -> int:
        return self._thread


def _endless(instance) -> None:
    with reading(instance) as session:
        session.execute(text(ENDLESS)).all()


async def _running() -> None:
    async with asyncio.timeout(5):
        while not _reading:
            await asyncio.sleep(0.01)
    await asyncio.sleep(0.05)


async def test_a_running_read_is_interrupted(recorder_mock, hass: HomeAssistant, instance, caplog) -> None:
    await _setup(hass)
    read = asyncio.ensure_future(asyncio.to_thread(_endless, instance))
    await _running()
    hass.set_state(CoreState.stopping)
    hass.bus.async_fire_internal(EVENT_HOMEASSISTANT_STOP)
    async with asyncio.timeout(5):
        with pytest.raises(StoppingError):
            await read
    assert not _reading
    assert "Error executing query" not in caplog.text


async def test_the_stop_waits_for_the_read_to_be_over(hass: HomeAssistant, instance) -> None:
    """Interrupted again and again: a read going from a query to the next one ends too."""

    def stubborn() -> None:
        with reading(instance) as session:
            for _ in range(3):
                with pytest.raises(OperationalError):
                    session.execute(text(ENDLESS)).all()

    read = asyncio.ensure_future(asyncio.to_thread(stubborn))
    await _running()
    hass.set_state(CoreState.stopping)
    async with asyncio.timeout(5):
        await async_stop_reads(hass)
        assert not _reading
        await read


async def test_no_read_starts_once_stopping(hass: HomeAssistant, instance) -> None:
    assert (await asyncio.to_thread(_tables, instance))["tables"][0]["name"] == "states"
    hass.set_state(CoreState.stopping)
    with pytest.raises(StoppingError):
        await asyncio.to_thread(_tables, instance)


async def test_a_stop_while_the_connection_opens(hass: HomeAssistant, instance) -> None:
    """The stop finds no read to cancel, then the connection is ready: nothing is read."""
    opened = instance.get_session

    def stop_meanwhile():
        hass.set_state(CoreState.stopping)
        assert _cancel_all() is False
        return opened()

    instance.get_session = stop_meanwhile
    async with asyncio.timeout(5):
        with pytest.raises(StoppingError):
            await asyncio.to_thread(_endless, instance)
    assert not _reading


async def test_an_error_while_running_is_told(hass: HomeAssistant, instance) -> None:
    def wrong() -> None:
        with reading(instance) as session:
            session.execute(text("SELECT * FROM missing"))

    with pytest.raises(OperationalError):
        await asyncio.to_thread(wrong)
    assert not _reading


async def test_mariadb_is_asked_to_kill_the_query(hass: HomeAssistant) -> None:
    """The MariaDB / MySQL drivers cannot cancel a query themselves: the server is asked, on another connection."""
    asked = []
    session = MagicMock()
    session.get_bind().connect().__enter__().execute.side_effect = lambda query: asked.append(str(query))
    session.connection().connection.driver_connection = Driver(42)
    instance = SimpleNamespace(hass=hass, get_session=lambda: session)
    with reading(instance):
        hass.set_state(CoreState.stopping)
        assert _cancel_all() is True
    assert asked == ["KILL QUERY 42"]
    assert _cancel_all() is False

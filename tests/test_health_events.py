"""Health events: one system_hub_health per change, within each kind's limits; a recovery always passes."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from custom_components.system_hub import health_events
from custom_components.system_hub import maintenance as maintenance_module
from custom_components.system_hub.alerts import EVENT_ALERT
from custom_components.system_hub.watchdog.const import EVENT_OUTAGE


def _listen(hass: HomeAssistant) -> list[dict]:
    seen: list[dict] = []
    hass.bus.async_listen(health_events.EVENT_HEALTH, lambda e: seen.append(dict(e.data)))
    return seen


async def test_outages_stale_then_flapping_and_recovered(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    events = health_events.async_setup(hass)
    seen = _listen(hass)
    item = {"entry_id": "e1", "title": "Freebox", "domain": "freebox"}
    for _ in range(3):
        hass.bus.async_fire(EVENT_OUTAGE, {"state": "started", **item})
        await hass.async_block_till_done()
        hass.bus.async_fire(EVENT_OUTAGE, {"state": "ended", **item, "duration": 60})
        await hass.async_block_till_done()
        freezer.tick(timedelta(minutes=16))
    kinds = [e["kind"] for e in seen]
    # Down three times within the hour: flapping the third time; every recovery sent
    assert kinds == ["stale", "recovered", "stale", "recovered", "flapping", "recovered"]
    assert seen[0]["source"] == "e1"
    assert seen[0]["domain"] == "freebox"
    catalogue = {k["kind"]: k for k in events.catalogue()["kinds"]}
    assert catalogue["stale"]["sent"] == 2
    assert catalogue["recovered"]["delay"] is None
    health_events.async_remove(hass)


async def test_limits_hold_back_and_count(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    events = health_events.async_setup(hass)
    seen = _listen(hass)
    # The same source within the delay: held
    hass.bus.async_fire(EVENT_ALERT, {"kind": "watchdog_failed", "domain": "netatmo", "title": "Netatmo"})
    hass.bus.async_fire(EVENT_ALERT, {"kind": "watchdog_gave_up", "domain": "netatmo", "title": "Netatmo"})
    await hass.async_block_till_done()
    assert [e["kind"] for e in seen] == ["integration_failed"]
    # The hourly maximum for the kind, whatever the source
    for n in range(8):
        ir.async_create_issue(
            hass, "demo", f"issue_{n}", is_fixable=False, severity=ir.IssueSeverity.WARNING, translation_key="x"
        )
    await hass.async_block_till_done()
    assert sum(e["kind"] == "repair" for e in seen) == 6
    catalogue = events.catalogue()
    by = {k["kind"]: k for k in catalogue["kinds"]}
    assert by["repair"]["held"] == 2
    assert by["integration_failed"]["held"] == 1
    assert catalogue["held"] == 3
    # A day later, the counts are gone
    freezer.tick(timedelta(days=1, minutes=1))
    assert events.catalogue()["held"] == 0
    health_events.async_remove(hass)


async def test_updates_and_maintenance(hass: HomeAssistant) -> None:
    health_events.async_setup(hass)
    seen = _listen(hass)
    hass.states.async_set("update.zigbee", "off")
    hass.states.async_set("update.zigbee", "on", {"title": "Zigbee", "installed_version": "1", "latest_version": "2"})
    # Already on at the start: not new
    hass.states.async_set("update.core", "on")
    await hass.async_block_till_done()
    assert [(e["kind"], e["entity_id"], e["latest"]) for e in seen] == [("update", "update.zigbee", "2")]
    maintenance = await maintenance_module.async_setup(hass)
    await maintenance.async_start(30)
    hass.bus.async_fire(EVENT_OUTAGE, {"state": "ended", "entry_id": "e2"})
    await hass.async_block_till_done()
    assert len(seen) == 1
    await maintenance.async_stop()
    health_events.async_remove(hass)

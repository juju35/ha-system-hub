"""The maintenance mode's switch: on pauses System Hub's notifications, the Sentinel and the night's purge."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import SystemHubConfigEntry
from . import maintenance as maintenance_module
from .entity import SystemHubEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SystemHubConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    from . import enabled_modules  # noqa: PLC0415 - avoids a circular import

    # Nothing to pause with every module off: no switch (nor device)
    if not enabled_modules(entry):
        return
    maintenance = await maintenance_module.async_setup(hass)
    async_add_entities([MaintenanceSwitch(maintenance, entry.entry_id)])


class MaintenanceSwitch(SystemHubEntity, SwitchEntity):
    """On while the maintenance mode is; turned on from here, it lasts until turned off."""

    def __init__(self, maintenance: maintenance_module.Maintenance, entry_id: str) -> None:
        self.maintenance = maintenance
        # Kept by the maintenance itself: the listener is the dispatcher signal
        super().__init__(None, entry_id, "maintenance", "mode")  # type: ignore[arg-type]

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, maintenance_module.SIGNAL_CHANGED, self.async_write_ha_state)
        )

    @property
    def is_on(self) -> bool:
        return self.maintenance.is_on

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        state = self.maintenance.state()
        return {"until": state["until"], "reason": state["reason"]}

    async def async_turn_on(self, **kwargs: Any) -> None:
        # Anyone (a voice assistant, an automation) can turn it on: never left on for more than a week
        await self.maintenance.async_start(maintenance_module.MAX_MINUTES)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.maintenance.async_stop()

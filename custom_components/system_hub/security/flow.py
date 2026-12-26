"""Settings of the Security module: notifications of refused logins, unused tokens, ignored addresses, add-ons allowed
to run unprotected, administrators left out of the 2FA check, IP bans tracked, outbound connections tracked."""

from __future__ import annotations

from collections import Counter
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from ..notify import notify_choices
from . import (
    CONF_ALLOWED_ADDONS,
    CONF_CERT_DAYS,
    CONF_IGNORED_CLEAR,
    CONF_IGNORED_IPS,
    CONF_IGNORED_MFA,
    CONF_NOTIFY,
    CONF_NOTIFY_SERVICES,
    CONF_OUTBOUND,
    CONF_TOKEN_DAYS,
    CONF_TRACK_BANS,
    settings,
)


def settings_schema(
    hass: HomeAssistant,
    current: dict[str, Any],
    addons: list[tuple[str, str]] | None = None,
    admins: list[tuple[str, str]] | None = None,
) -> vol.Schema:
    """The settings; `addons` the installed add-ons (slug, name), to choose those allowed to run unprotected; `admins`
    the administrators (user ID, name), to choose those left out of the 2FA check."""
    chosen = settings(current)
    known = dict(addons or [])
    addon_choices = [
        {"value": slug, "label": known.get(slug, slug)} for slug in sorted({*known, *chosen[CONF_ALLOWED_ADDONS]})
    ]
    names = dict(admins or [])
    # An account ignored before and since removed (or no longer an administrator) stays, by its ID
    admin_choices = [
        {"value": user_id, "label": names.get(user_id, user_id)}
        for user_id in [*names, *(i for i in chosen[CONF_IGNORED_MFA] if i not in names)]
    ]
    return vol.Schema(
        {
            vol.Required(CONF_NOTIFY, default=chosen[CONF_NOTIFY]): BooleanSelector(),
            vol.Optional(CONF_NOTIFY_SERVICES, default=chosen[CONF_NOTIFY_SERVICES]): SelectSelector(
                SelectSelectorConfig(
                    options=notify_choices(hass, chosen[CONF_NOTIFY_SERVICES]),
                    multiple=True,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(CONF_TOKEN_DAYS, default=chosen[CONF_TOKEN_DAYS]): NumberSelector(
                NumberSelectorConfig(min=7, max=3650, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="d")
            ),
            vol.Optional(CONF_IGNORED_IPS, default=chosen[CONF_IGNORED_IPS]): SelectSelector(
                SelectSelectorConfig(options=[], multiple=True, custom_value=True, mode=SelectSelectorMode.DROPDOWN)
            ),
            vol.Optional(CONF_ALLOWED_ADDONS, default=chosen[CONF_ALLOWED_ADDONS]): SelectSelector(
                SelectSelectorConfig(
                    options=addon_choices, multiple=True, custom_value=True, mode=SelectSelectorMode.DROPDOWN
                )
            ),
            vol.Optional(CONF_IGNORED_CLEAR, default=chosen[CONF_IGNORED_CLEAR]): SelectSelector(
                SelectSelectorConfig(options=[], multiple=True, custom_value=True, mode=SelectSelectorMode.DROPDOWN)
            ),
            vol.Optional(CONF_IGNORED_MFA, default=chosen[CONF_IGNORED_MFA]): SelectSelector(
                SelectSelectorConfig(options=admin_choices, multiple=True, mode=SelectSelectorMode.DROPDOWN)
            ),
            vol.Required(CONF_TRACK_BANS, default=chosen[CONF_TRACK_BANS]): BooleanSelector(),
            vol.Required(CONF_CERT_DAYS, default=chosen[CONF_CERT_DAYS]): NumberSelector(
                NumberSelectorConfig(min=1, max=365, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="d")
            ),
            vol.Required(CONF_OUTBOUND, default=chosen[CONF_OUTBOUND]): BooleanSelector(),
        }
    )


async def installed_addons(hass: HomeAssistant) -> list[tuple[str, str]]:
    """The installed add-ons (slug, name), from the Supervisor; none without it or when it does not answer."""
    if "hassio" not in hass.config.components:
        return []
    from homeassistant.components.hassio import get_supervisor_client  # noqa: PLC0415

    try:
        return [(item.slug, item.name) for item in await get_supervisor_client(hass).addons.list()]
    except Exception:  # noqa: BLE001 - the Supervisor busy: the slugs can still be typed
        return []


async def administrators(hass: HomeAssistant) -> list[tuple[str, str]]:
    """The administrators (user ID, name) by name, the system accounts left out; one without a name, or with the name
    of another, is told apart by the start of its ID."""
    users = [u for u in await hass.auth.async_get_users() if u.is_admin and not u.system_generated]
    names = Counter(u.name for u in users)
    labels = [(u.id, u.name if u.name and names[u.name] == 1 else f"{u.name or '?'} ({u.id[:8]})") for u in users]
    return sorted(labels, key=lambda u: u[1].lower())


def settings_options(user_input: dict[str, Any]) -> dict[str, Any]:
    return settings(user_input)

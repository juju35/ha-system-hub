"""Security → Accounts → Access review: new public addresses, exposed entities, new phones, sign-ins asked again."""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch

from homeassistant.auth.models import TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub.const import CONF_MODULES, DOMAIN
from custom_components.system_hub.security import access


async def _setup(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: ["security"]})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_review(hass: HomeAssistant, hass_ws_client, hass_admin_user) -> None:
    await _setup(hass)
    script = await hass.auth.async_create_refresh_token(
        hass_admin_user,
        client_name="Node-RED",
        token_type=TOKEN_TYPE_LONG_LIVED_ACCESS_TOKEN,
        access_token_expiration=timedelta(days=3650),
    )
    hass.auth.async_create_access_token(script, "8.8.4.4")
    laptop = await hass.auth.async_create_refresh_token(hass_admin_user, "http://homeassistant.local:8123/")
    hass.auth.async_create_access_token(laptop, "192.168.1.20")
    client = await hass_ws_client(hass)
    # The first review takes the addresses in use as known
    await client.send_json({"id": 1, "type": "system_hub/access_review"})
    first = (await client.receive_json())["result"]
    assert first["first"] is True
    assert not [i for i in first["items"] if i["kind"] == "new_ip"]
    assert first["effects"][script.id] == {
        "kind": "token",
        "name": "Node-RED",
        "user": hass_admin_user.name,
        "last_used": first["effects"][script.id]["last_used"],
    }
    # Used from another public address: new; a private address never is
    hass.auth.async_create_access_token(script, "1.1.1.1")
    hass.auth.async_create_access_token(laptop, "10.0.0.3")
    # A phone registered yesterday, a lock exposed to Assist, a sign-in asked again
    phone = MockConfigEntry(domain="mobile_app", title="Julien's phone", data={"user_id": hass_admin_user.id})
    phone.add_to_hass(hass)
    hass.states.async_set("lock.front", "locked")
    with patch.object(
        access, "_exposed", return_value={"by_assistant": {"conversation": 142}, "sensitive": ["lock.front"]}
    ):
        await client.send_json({"id": 2, "type": "system_hub/access_review"})
        result = (await client.receive_json())["result"]
    kinds = [i["kind"] for i in result["items"]]
    assert kinds[0] == "new_ip"
    new = result["items"][0]
    assert (new["ip"], new["client"], new["token_id"]) == ("1.1.1.1", "Node-RED", script.id)
    exposed = next(i for i in result["items"] if i["kind"] == "exposed")
    assert (exposed["count"], exposed["sensitive"], exposed["level"]) == (142, ["lock.front"], "warn")
    if getattr(phone, "created_at", None):
        assert any(i["kind"] == "new_app" and i["name"] == "Julien's phone" for i in result["items"])
    # It's me: known from now on
    await client.send_json({"id": 3, "type": "system_hub/access_known", "user_id": hass_admin_user.id, "ip": "1.1.1.1"})
    after = (await client.receive_json())["result"]
    assert not [i for i in after["items"] if i["kind"] == "new_ip"]


def test_public():
    assert access._public("8.8.4.4")
    assert access._public("::ffff:8.8.4.4")
    # Local, and shared (CGNAT, Tailscale)
    for ip in (
        "192.168.1.2",
        "10.0.0.1",
        "127.0.0.1",
        "fe80::1",
        "100.101.1.2",
        "::ffff:192.168.1.2",
        "nonsense",
        None,
    ):
        assert not access._public(ip)


async def test_old_app_not_new(hass: HomeAssistant) -> None:
    entry = MockConfigEntry(domain="mobile_app", title="Old phone", data={})
    entry.add_to_hass(hass)
    if hasattr(entry, "created_at"):
        object.__setattr__(entry, "created_at", dt_util.utcnow() - timedelta(days=30))
    review = await access.async_review(hass)
    assert not [i for i in review["items"] if i["kind"] == "new_app"]


async def test_first_review_kept_without_any_public_address(hass: HomeAssistant, hass_admin_user) -> None:
    """A house reached from the local network only: the first review is kept, so a later address is new."""
    laptop = await hass.auth.async_create_refresh_token(hass_admin_user, "http://homeassistant.local:8123/")
    hass.auth.async_create_access_token(laptop, "192.168.1.20")
    first = await access.async_review(hass)
    assert first["first"] is True
    hass.auth.async_create_access_token(laptop, "8.8.4.4")
    second = await access.async_review(hass)
    assert second["first"] is False
    assert [i["ip"] for i in second["items"] if i["kind"] == "new_ip"] == ["8.8.4.4"]

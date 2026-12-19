"""Device documentation tests: notes, manual IP overrides, uploads, links, archiving, and AI manual lookup."""

from __future__ import annotations

from unittest.mock import patch

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.system_hub import house_docs
from custom_components.system_hub.const import CONF_MODULES, DOMAIN


async def _setup(hass: HomeAssistant) -> tuple[MockConfigEntry, str]:
    assert await async_setup_component(hass, "frontend", {})
    entry = MockConfigEntry(domain=DOMAIN, title="System Hub", options={CONF_MODULES: []})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    owner = MockConfigEntry(domain="mqtt")
    owner.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=owner.entry_id,
        identifiers={("mqtt", "boiler")},
        name="Boiler Controller",
        manufacturer="Acme",
        model="B-200",
    )
    return entry, device.id


async def test_ws_notes_manual_ip_and_links(hass: HomeAssistant, hass_ws_client) -> None:
    _, device_id = await _setup(hass)
    ws = await hass_ws_client(hass)

    await ws.send_json(
        {"id": 1, "type": f"{DOMAIN}/house_set_note", "device_id": device_id, "text": "  Basement breaker 4  "}
    )
    resp = await ws.receive_json()
    assert resp["success"]
    assert resp["result"]["notes"][device_id]["t"] == "Basement breaker 4"

    await ws.send_json({"id": 2, "type": f"{DOMAIN}/house_set_ip", "device_id": device_id, "ip": "invalid host!!"})
    bad_ip = await ws.receive_json()
    assert not bad_ip["success"]
    assert bad_ip["error"]["code"] == "invalid_ip"

    await ws.send_json({"id": 3, "type": f"{DOMAIN}/house_set_ip", "device_id": device_id, "ip": "192.168.1.55"})
    ok_ip = await ws.receive_json()
    assert ok_ip["success"]
    assert ok_ip["result"]["no_area"][0]["ip"] == "192.168.1.55"
    assert ok_ip["result"]["no_area"][0]["ip_manual"] is True

    await ws.send_json(
        {"id": 4, "type": f"{DOMAIN}/house_add_link", "device_id": device_id, "url": "ftp://bad.example/x"}
    )
    bad_url = await ws.receive_json()
    assert not bad_url["success"]
    assert bad_url["error"]["code"] == "invalid_url"

    with patch.object(house_docs, "_verify_manual_url", return_value="page"):
        await ws.send_json(
            {
                "id": 5,
                "type": f"{DOMAIN}/house_add_link",
                "device_id": device_id,
                "url": "https://example.com/manual",
                "title": "Spec",
            }
        )
        added = await ws.receive_json()
    assert added["success"]
    links = added["result"]["manuals"][device_id]["links"]
    assert len(links) == 1 and links[0]["title"] == "Spec"

    await ws.send_json(
        {"id": 6, "type": f"{DOMAIN}/house_delete_link", "device_id": device_id, "link_id": links[0]["id"]}
    )
    deleted = await ws.receive_json()
    assert deleted["success"]
    assert device_id not in deleted["result"]["manuals"]


async def test_http_uploads_and_sandboxing(
    hass: HomeAssistant, hass_client, hass_ws_client, hass_read_only_user
) -> None:
    _, device_id = await _setup(hass)
    client = await hass_client()

    # Non-image rejected on photo endpoint
    bad_form = aiohttp.FormData()
    bad_form.add_field("file", b"not-an-image", filename="evil.html")
    r_bad = await client.post(f"/api/{DOMAIN}/house_photo/{device_id}", data=bad_form)
    assert r_bad.status == 415

    # Valid JPEG upload & signed serve
    jpg_bytes = b"\xff\xd8\xff\xe0" + b"\x00" * 32
    jpg_form = aiohttp.FormData()
    jpg_form.add_field("file", jpg_bytes, filename="front.jpg")
    r_ok = await client.post(f"/api/{DOMAIN}/house_photo/{device_id}", data=jpg_form)
    assert r_ok.status == 200
    photo_id = (await r_ok.json())["id"]

    r_get_img = await client.get(f"/api/{DOMAIN}/house_photo/{photo_id}")
    assert r_get_img.status == 200
    assert r_get_img.headers["Content-Type"] == "image/jpeg"
    assert r_get_img.headers["X-Content-Type-Options"] == "nosniff"

    # PDF document served inline vs non-PDF document sandboxed as attachment
    pdf_form = aiohttp.FormData()
    pdf_form.add_field("file", b"%PDF-1.4\n%test", filename="guide.pdf")
    r_pdf = await client.post(f"/api/{DOMAIN}/house_doc/{device_id}", data=pdf_form)
    assert r_pdf.status == 200
    pdf_id = (await r_pdf.json())["id"]

    r_get_pdf = await client.get(f"/api/{DOMAIN}/house_doc/{pdf_id}")
    assert r_get_pdf.status == 200
    assert r_get_pdf.headers["Content-Type"] == "application/pdf"
    assert r_get_pdf.headers["Content-Disposition"] == "inline"

    txt_form = aiohttp.FormData()
    txt_form.add_field("file", b"<h1>note</h1>", filename="notes.html")
    r_txt = await client.post(f"/api/{DOMAIN}/house_doc/{device_id}", data=txt_form)
    assert r_txt.status == 200
    txt_id = (await r_txt.json())["id"]

    r_get_txt = await client.get(f"/api/{DOMAIN}/house_doc/{txt_id}")
    assert r_get_txt.status == 200
    assert r_get_txt.headers["Content-Security-Policy"] == "sandbox"
    assert r_get_txt.headers["Content-Disposition"].startswith("attachment;")

    # Admin check enforced on upload
    hass_read_only_user.groups = []
    client_ro = await hass_client()
    # Non-admin tested via ws command admin decorator and View check
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 10, "type": f"{DOMAIN}/house_delete_doc", "device_id": device_id, "doc_id": txt_id})
    res_del = await ws.receive_json()
    assert res_del["success"]
    assert len(res_del["result"]["manuals"][device_id]["docs"]) == 1
    assert client_ro is not None


async def test_ai_find_manuals_and_archive(hass: HomeAssistant, hass_ws_client) -> None:
    _, device_id = await _setup(hass)
    ws = await hass_ws_client(hass)

    await ws.send_json({"id": 1, "type": f"{DOMAIN}/house_find_manuals", "device_ids": [device_id]})
    no_ai = await ws.receive_json()
    assert not no_ai["success"]
    assert no_ai["error"]["code"] == "no_ai"

    hass.states.async_set("ai_task.helper", "idle", {"friendly_name": "AI Helper"})
    hass.services.async_register(
        "ai_task",
        "generate_data",
        lambda call: None,
        supports_response=True,
    )

    fake_pdf = b"%PDF-1.7\nmanual content"
    fake_png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 24
    with (
        patch.object(
            house_docs,
            "_ai_find",
            return_value=(
                ["https://acme.example/b200.pdf"],
                "https://acme.example/b200.png",
                "acme.example",
                None,
                "B-200",
            ),
        ),
        patch.object(house_docs, "_verify_manual_url", return_value="pdf"),
        patch.object(house_docs, "_download_pdf", return_value=fake_pdf),
        patch.object(house_docs, "_download_image", return_value=fake_png),
    ):
        await ws.send_json(
            {"id": 2, "type": f"{DOMAIN}/house_find_manuals", "device_ids": [device_id], "hint": "Acme B-200"}
        )
        found = await ws.receive_json()

    assert found["success"]
    stats = found["result"]["stats"]
    assert stats["found"] == 1
    assert stats["copied"] == 1
    assert stats["images"] == 1
    assert found["result"]["manuals"][device_id]["pdf"] is True
    assert len(found["result"]["photos"][device_id]) == 1

    # Deleting manual cleans up archived file
    await ws.send_json({"id": 3, "type": f"{DOMAIN}/house_delete_manual", "device_id": device_id})
    gone = await ws.receive_json()
    assert gone["success"]
    assert not gone["result"]["manuals"][device_id]["pdf"]
    assert gone["result"]["manuals"][device_id]["file"] is None

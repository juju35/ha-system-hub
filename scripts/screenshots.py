"""Render the System Hub sidebar panel (each tab, light and dark, and on a phone) and save the README screenshots.

Usage: python scripts/screenshots.py  (needs `pip install playwright` and `playwright install chromium`)
CHROMIUM_PATH=/path/to/chrome to use another browser. The clock is frozen, the data are mock values with neutral names,
and the strings are the integration's English translations, as Home Assistant serves them to the panel.
A file is only rewritten when its decoded pixels differ from the one already there (compared through ffmpeg): a
re-encode that looks the same leaves the repository untouched.
"""

import copy
import json
import multiprocessing
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright
from screenshot_cards import launch

ROOT = Path(__file__).resolve().parent.parent
COMPONENT = ROOT / "custom_components/system_hub"
PANEL_JS = (COMPONENT / "frontend/system-hub-panel.js").read_text(encoding="utf-8")
# The drawings of the house, a file the panel imports: given beforehand, a page set by its content has no address to load them from
HOUSES_JS = (
    "(() => {"
    + re.sub(
        r"^export ", "", (COMPONENT / "frontend/system-hub-houses.js").read_text(encoding="utf-8"), flags=re.MULTILINE
    )
    + "globalThis.systemHubHouses = { hmHouseSvg, hmRoomSvg, hmYardSvg };})()"
)
ICONS_JS = (COMPONENT / "frontend/system-hub-icons.js").read_text(encoding="utf-8")
CARD_JS = (COMPONENT / "frontend/cards/system-hub-card.js").read_text(encoding="utf-8")
ICONS = json.loads((ROOT / "scripts/screenshot-icons.json").read_text(encoding="utf-8"))
NOW = "2026-11-10T09:00:00+01:00"
WIDTH = 1100
PHONE = (390, 844)

THEMES = {
    "light": {
        "--primary-background-color": "#e8eaed",
        "--secondary-background-color": "#ececec",
        "--card-background-color": "#ffffff",
        "--primary-text-color": "#212121",
        "--secondary-text-color": "#727272",
        "--divider-color": "rgba(0,0,0,.12)",
        "--app-header-background-color": "#03a9f4",
        "--app-header-text-color": "#ffffff",
    },
    "dark": {
        "--primary-background-color": "#111111",
        "--secondary-background-color": "#282828",
        "--card-background-color": "#1c1c1c",
        "--primary-text-color": "#e1e1e1",
        "--secondary-text-color": "#9b9b9b",
        "--divider-color": "rgba(225,225,225,.12)",
        "--app-header-background-color": "#101e24",
        "--app-header-text-color": "#e1e1e1",
    },
}
COMMON = {
    "--primary-color": "#03a9f4",
    "--success-color": "#43a047",
    "--warning-color": "#ffa600",
    "--error-color": "#db4437",
    "--text-primary-color": "#ffffff",
}


def _flatten(prefix, value, out):
    if isinstance(value, dict):
        for key, item in value.items():
            _flatten(f"{prefix}.{key}", item, out)
    else:
        out[prefix] = value
    return out


# The translations as Home Assistant hands them to the frontend: flat keys under component.system_hub.
STRINGS = _flatten("component.system_hub", json.loads((COMPONENT / "translations/en.json").read_text("utf-8")), {})

# Minimal stand-ins for Home Assistant's <ha-card>, <ha-icon>, <ha-switch>, <ha-menu-button> and <ha-form>.
HA_ELEMENTS = (
    "const ICONS = "
    + json.dumps(ICONS)
    + ";"
    + """
customElements.define("ha-card", class extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" }).innerHTML =
      "<style>:host{display:block;background:var(--card-background-color);border-radius:12px;" +
      "border:1px solid var(--divider-color);color:var(--primary-text-color);overflow:hidden}</style><slot></slot>";
  }
});
customElements.define("ha-icon", class extends HTMLElement {
  static get observedAttributes() { return ["icon"]; }
  connectedCallback() { this._draw(); }
  attributeChangedCallback() { this._draw(); }
  _draw() {
    const icon = this.getAttribute("icon") || "";
    // An icon set of its own (system-hub:good…, the sidebar emblem): drawn from window.customIcons, as Home Assistant does
    const [set, name] = icon.split(":");
    if (set !== "mdi" && window.customIcons?.[set]) {
      window.customIcons[set].getIcon(name).then(({ path, viewBox }) => {
        this.style.display = "inline-flex";
        this.innerHTML = '<svg viewBox="' + (viewBox || "0 0 24 24") + '" style="width:var(--mdc-icon-size,24px);height:var(--mdc-icon-size,24px);fill:currentColor"><path d="' + path + '"/></svg>';
      });
      return;
    }
    const path = ICONS[icon.replace("mdi:", "")] || "";
    // As Home Assistant draws it: <ha-icon> left inline, its icon an inline-flex box on the line's middle (ha-svg-icon)
    this.innerHTML = '<span style="display:inline-flex;vertical-align:middle;position:relative;width:var(--mdc-icon-size,24px);height:var(--mdc-icon-size,24px)"><svg viewBox="0 0 24 24" style="width:100%;height:100%;display:block;fill:currentColor"><path d="' + path + '"/></svg></span>';
  }
});
customElements.define("ha-menu-button", class extends HTMLElement {
  connectedCallback() {
    this.style.cssText = "display:flex;padding:8px;--mdc-icon-size:24px";
    this.innerHTML = '<ha-icon icon="mdi:menu"></ha-icon>';
  }
});
// A stand-in for Home Assistant's <ha-form>, drawn from the serialized schema of a step as the options flow sends it:
// filled text fields with their label inside, a unit after a number, switches for the booleans, a list for a select
// in list mode, the helper under each field.
customElements.define("ha-form", class extends HTMLElement {
  set schema(v) { this._schema = v; this._queue(); }
  set data(v) { this._data = v; this._queue(); }
  set computeLabel(v) { this._label = v; this._queue(); }
  set computeHelper(v) { this._helper = v; this._queue(); }
  set hass(v) { this._hass = v; this._queue(); }
  _queue() { if (!this._q) { this._q = true; queueMicrotask(() => { this._q = false; this._draw(); }); } }
  connectedCallback() { this._draw(); }
  _draw() {
    const esc = (v) => String(v ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;");
    const data = this._data || {};
    const caret = '<svg viewBox="0 0 24 24"><path d="M7,10L12,15L17,10H7Z"/></svg>';
    const box = (label, value, after = "") =>
      '<div class="box"><span class="lab">' + esc(label) + '</span><span class="val' + (value === "" ? " none" : "") + '">' +
      (value === "" ? "&nbsp;" : esc(value)) + "</span>" + after + "</div>";
    const field = (f) => {
      const label = (this._label && this._label(f)) || f.name;
      const helper = (this._helper && this._helper(f)) || "";
      const sel = f.selector || {};
      const kind = Object.keys(sel)[0] || f.type;
      const cfg = sel[kind] || {};
      const value = data[f.name];
      let html;
      if (kind === "boolean") {
        html = '<div class="bool"><span class="blab">' + esc(label) + "</span>" + (value ? "<ha-switch checked></ha-switch>" : "<ha-switch></ha-switch>") + "</div>";
      } else if (kind === "select" && cfg.mode === "list") {
        const options = (cfg.options || []).map((o) => (typeof o === "object" ? o : { value: o, label: (cfg.translation_key && this._hass?.localize?.("component.system_hub.selector." + cfg.translation_key + ".options." + o)) || o }));
        const chosen = [].concat(value ?? []);
        html = '<div class="list"><span class="blab">' + esc(label) + "</span>" + options.map((o) =>
          '<span class="opt"><span class="tick' + (chosen.includes(o.value) ? " on" : "") + '"></span>' + esc(o.label) + "</span>").join("") + "</div>";
      } else if (kind === "select" || kind === "entity" || kind === "device") {
        const options = (cfg.options || []).map((o) => (typeof o === "object" ? o : { value: o, label: (cfg.translation_key && this._hass?.localize?.("component.system_hub.selector." + cfg.translation_key + ".options." + o)) || o }));
        const shown = [].concat(value ?? []).map((v) => options.find((o) => o.value === v)?.label ?? v).join(", ");
        html = box(label, shown, '<span class="caret">' + caret + "</span>");
      } else if (kind === "number") {
        html = box(label, value ?? "", cfg.unit_of_measurement ? '<span class="unit">' + esc(cfg.unit_of_measurement) + "</span>" : "");
      } else if (kind === "time") {
        html = box(label, String(value ?? "").slice(0, 5));
      } else {
        html = box(label, typeof value === "object" ? JSON.stringify(value) : (value ?? ""));
      }
      return '<div class="field">' + html + (helper ? '<div class="help">' + esc(helper) + "</div>" : "") + "</div>";
    };
    this.shadowRoot || this.attachShadow({ mode: "open" });
    this.shadowRoot.innerHTML = "<style>" +
      ":host{display:flex;flex-direction:column;gap:20px}" +
      ".box{position:relative;display:flex;align-items:center;min-height:56px;padding:0 12px 0 16px;border-radius:4px 4px 0 0;" +
      "background:var(--input-fill-color, color-mix(in srgb, var(--primary-text-color) 5%, transparent));" +
      "border-bottom:1px solid var(--secondary-text-color);box-sizing:border-box}" +
      ".lab{position:absolute;left:16px;top:8px;font-size:12px;color:var(--secondary-text-color)}" +
      ".val{flex:1;padding-top:18px;font-size:16px;color:var(--primary-text-color);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}" +
      ".unit{padding-top:18px;padding-left:8px;color:var(--secondary-text-color)}" +
      ".caret{display:flex;fill:var(--secondary-text-color)}.caret svg{width:24px;height:24px}" +
      ".help{font-size:12px;color:var(--secondary-text-color);padding:4px 16px 0;line-height:1.4}" +
      ".bool{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:40px}" +
      ".blab{font-size:14px;color:var(--primary-text-color)}" +
      ".list{display:flex;flex-direction:column;gap:10px}.opt{display:flex;align-items:center;gap:12px;font-size:14px}" +
      ".tick{width:16px;height:16px;border:2px solid var(--secondary-text-color);border-radius:2px;box-sizing:border-box}" +
      ".tick.on{background:var(--primary-color);border-color:var(--primary-color)}" +
      "</style>" + (this._schema || []).map(field).join("");
  }
});
customElements.define("ha-switch", class extends HTMLElement {
  connectedCallback() {
    const on = this.hasAttribute("checked");
    this.style.cssText = "display:inline-block;flex:none;width:36px;height:14px;border-radius:7px;position:relative;" +
      "background:" + (on ? "color-mix(in srgb, var(--primary-color) 50%, transparent)" : "var(--divider-color)");
    this.innerHTML = '<span style="position:absolute;top:-3px;left:' + (on ? "16px" : "-2px") + ';width:20px;height:20px;' +
      'border-radius:50%;box-shadow:0 1px 3px rgba(0,0,0,.4);background:' + (on ? "var(--primary-color)" : "#fafafa") + '"></span>';
  }
});"""
)


def _history(base, wobble):
    """24 h of CPU readings every 30 minutes, gently moving around `base` (the panel only draws the values)."""
    return [[1794229200 + 1800 * i, base + wobble[i % len(wobble)]] for i in range(48)]


CONTAINERS = [
    # slug, name, kind, state, version, latest, cpu %, memory MiB, memory %, boot, image
    (
        "homeassistant",
        "Home Assistant Core",
        "core",
        "started",
        "2026.11.1",
        "2026.11.1",
        6.4,
        1180,
        29.5,
        None,
        "ghcr.io/home-assistant/qemux86-64-homeassistant",
    ),
    (
        "supervisor",
        "Supervisor",
        "supervisor",
        "started",
        "2026.11.0",
        "2026.11.1",
        0.8,
        210,
        5.2,
        None,
        "ghcr.io/home-assistant/amd64-hassio-supervisor",
    ),
    (
        "audio",
        "Audio",
        "plugin",
        "started",
        "2026.10.0",
        "2026.10.0",
        0.1,
        22,
        0.5,
        None,
        "ghcr.io/home-assistant/amd64-hassio-audio",
    ),
    (
        "cli",
        "CLI",
        "plugin",
        "started",
        "2026.10.1",
        "2026.10.1",
        0.0,
        4,
        0.1,
        None,
        "ghcr.io/home-assistant/amd64-hassio-cli",
    ),
    (
        "dns",
        "DNS",
        "plugin",
        "started",
        "2026.10.0",
        "2026.10.0",
        0.1,
        12,
        0.3,
        None,
        "ghcr.io/home-assistant/amd64-hassio-dns",
    ),
    (
        "multicast",
        "Multicast",
        "plugin",
        "started",
        "2026.10.0",
        "2026.10.0",
        0.0,
        3,
        0.1,
        None,
        "ghcr.io/home-assistant/amd64-hassio-multicast",
    ),
    (
        "observer",
        "Observer",
        "plugin",
        "started",
        "2026.08.0",
        "2026.08.0",
        0.0,
        6,
        0.1,
        None,
        "ghcr.io/home-assistant/amd64-hassio-observer",
    ),
    (
        "core_mosquitto",
        "Mosquitto broker",
        "addon",
        "started",
        "6.5.1",
        "6.5.1",
        0.3,
        18,
        0.4,
        "auto",
        "ghcr.io/home-assistant/amd64-addon-mosquitto",
    ),
    (
        "a0d7b954_zigbee2mqtt",
        "Zigbee2MQTT",
        "addon",
        "started",
        "2.6.2",
        "2.7.0",
        2.1,
        164,
        4.1,
        "auto",
        "ghcr.io/zigbee2mqtt/zigbee2mqtt-amd64",
    ),
    (
        "core_matter_server",
        "Matter Server",
        "addon",
        "error",
        "8.1.0",
        "8.1.0",
        None,
        None,
        None,
        "auto",
        "ghcr.io/home-assistant/app-matter-server",
    ),
    (
        "a0d7b954_vscode",
        "Studio Code Server",
        "addon",
        "stopped",
        "5.20.0",
        "5.20.0",
        None,
        None,
        None,
        "manual",
        "ghcr.io/hassio-addons/vscode/amd64",
    ),
]


def _orphan(entity_id, name, platform, reason, since, **extra):
    return {
        "entity_id": entity_id,
        "name": name,
        "platform": platform,
        "reason": reason,
        "since": since,
        "entry_id": None,
        "entry_title": None,
        "device": None,
        "disabled": False,
        "used_by": [],
        **extra,
    }


def mock_orphans():
    """What system_hub/orphans answers: the orphan entities of each kind, two still used, one orphan device."""
    used = [
        {
            "type": "automation",
            "id": "automation.porch_at_sunset",
            "name": "Porch light at sunset",
            "path": "/config/automation/edit/17",
        },
        {"type": "dashboard", "id": "lovelace", "name": "Overview", "path": "/lovelace"},
    ]
    entities = [
        _orphan(
            "sensor.old_hub_temperature",
            "Old hub temperature",
            "acme_hub",
            "entry_removed",
            "2026-10-28T10:00:00+01:00",
            device="Old hub",
            entry_title="Acme hub",
        ),
        _orphan(
            "binary_sensor.old_hub_motion",
            "Old hub motion",
            "acme_hub",
            "entry_removed",
            "2026-10-28T10:00:00+01:00",
            device="Old hub",
            disabled=True,
        ),
        _orphan("switch.pool_pump", "Pool pump", "pool_controller", "integration_missing", "2026-11-02T18:40:00+01:00"),
        _orphan(
            "light.porch",
            "Porch light",
            "hue",
            "not_provided",
            "2026-11-06T07:15:00+01:00",
            device="Porch",
            used_by=used,
        ),
        _orphan(
            "sensor.porch_light_power",
            "Porch light power",
            "hue",
            "not_provided",
            "2026-11-06T07:15:00+01:00",
            device="Porch",
        ),
        _orphan(
            "sensor.garage_door_battery",
            "Garage door battery",
            "zha",
            "unavailable",
            "2026-11-07T22:05:00+01:00",
            device="Garage door",
            used_by=used[:1],
        ),
        _orphan(
            "sensor.weather_station_uv", "Weather station UV", "weather_station", "unknown", "2026-11-04T12:00:00+01:00"
        ),
    ]
    counts = {
        r: sum(e["reason"] == r for e in entities)
        for r in ("entry_removed", "integration_missing", "not_provided", "unavailable", "unknown")
    }
    devices = [
        {
            "device_id": "a1b2c3",
            "name": "Old hub",
            "manufacturer": "Acme",
            "model": "Hub H1",
            "entities": 2,
            "since": "2026-10-28T10:00:00+01:00",
            "used_by": [],
        },
    ]
    summary = {
        "total": len(entities),
        "counts": counts,
        "devices": len(devices),
        "removed": 12,
        "ignored": 3,
        "last_scan": "2026-11-10T08:45:00+01:00",
        "next_scan": None,
        "stale_hours": 24,
    }
    integrations = {"hue": "Philips Hue", "zha": "Zigbee Home Automation"}
    return summary, {
        **summary,
        "entities": entities,
        "devices": devices,
        "truncated": 0,
        "devices_truncated": 0,
        "integrations": integrations,
    }


def mock_security():
    """What system_hub/security answers: refusals from the Internet, an admin without 2FA, unused tokens."""
    now = datetime.fromisoformat(NOW).timestamp()
    return {
        "refused": [
            {
                "ip": "185.220.101.42",
                "host": None,
                "count": 5,
                "day": 5,
                "last": now - 7200,
                "url": "/auth/login_flow",
                "agent": None,
                "internet": True,
                "ignored": False,
            },
            {
                "ip": "45.155.205.7",
                "host": None,
                "count": 1,
                "day": 1,
                "last": now - 32400,
                "url": "/api/",
                "agent": None,
                "internet": True,
                "ignored": False,
            },
            {
                "ip": "192.168.1.37",
                "host": "tablette-salon.lan",
                "count": 1,
                "day": 0,
                "last": now - 43000,
                "url": "/api/websocket",
                "agent": None,
                "internet": False,
                "ignored": False,
            },
        ],
        "bans": [{"ip": "185.220.101.42", "at": now - 7100, "internet": True}],
        "exposure": {
            "external_url": "https://ha.example.org",
            "https": True,
            "internal_url": None,
            "ssl_certificate": False,
            "trusted_proxies": ["172.30.33.0/24"],
            "ip_ban": True,
            "login_threshold": 5,
            "cloud": False,
        },
        "users": [
            {
                "id": "1",
                "name": "Julien",
                "owner": True,
                "admin": True,
                "active": True,
                "local_only": False,
                "mfa": True,
                "sessions": 3,
                "last_used": now - 180,
            },
            {
                "id": "2",
                "name": "Marie",
                "owner": False,
                "admin": True,
                "active": True,
                "local_only": False,
                "mfa": False,
                "sessions": 2,
                "last_used": now - 172800,
            },
            {
                "id": "5",
                "name": "MQTT",
                "owner": False,
                "admin": True,
                "active": True,
                "local_only": True,
                "mfa": False,
                "mfa_ignored": True,
                "sessions": 0,
                "last_used": now - 3600,
            },
            {
                "id": "3",
                "name": "Living room tablet",
                "owner": False,
                "admin": False,
                "active": True,
                "local_only": True,
                "mfa": False,
                "sessions": 1,
                "last_used": now - 300,
            },
            {
                "id": "4",
                "name": "Guest",
                "owner": False,
                "admin": False,
                "active": False,
                "local_only": False,
                "mfa": False,
                "sessions": 0,
                "last_used": now - 10500000,
            },
        ],
        "tokens": [
            {
                "id": "a",
                "name": "Old backup script",
                "user": "Julien",
                "created": now - 63000000,
                "last_used": now - 18000000,
                "last_ip": "192.168.1.20",
                "unused": True,
            },
            {
                "id": "b",
                "name": "API test",
                "user": "Marie",
                "created": now - 36000000,
                "last_used": None,
                "last_ip": None,
                "unused": True,
            },
            {
                "id": "c",
                "name": "Node-RED",
                "user": "Julien",
                "created": now - 31000000,
                "last_used": now - 60,
                "last_ip": "172.30.33.4",
                "unused": False,
            },
            {
                "id": "d",
                "name": "Grafana",
                "user": "Julien",
                "created": now - 63000000,
                "last_used": now - 10800,
                "last_ip": "192.168.1.20",
                "unused": False,
            },
        ],
        "addons": [
            {
                "slug": "ssh",
                "name": "Advanced SSH & Web Terminal",
                "protected": False,
                "full_access": True,
                "host_network": True,
                "rating": 2,
            },
            {
                "slug": "frigate",
                "name": "Frigate",
                "protected": True,
                "full_access": True,
                "host_network": False,
                "rating": 4,
            },
            {
                "slug": "terminal",
                "name": "Terminal & SSH",
                "protected": False,
                "full_access": False,
                "host_network": True,
                "rating": 5,
                "allowed": True,
            },
            {
                "slug": "z2m",
                "name": "Zigbee2MQTT",
                "protected": True,
                "full_access": False,
                "host_network": True,
                "rating": 5,
            },
            *(
                {
                    "slug": f"a{i}",
                    "name": f"Add-on {i}",
                    "protected": True,
                    "full_access": False,
                    "host_network": False,
                    "rating": 6,
                }
                for i in range(11)
            ),
        ],
        "esphome": [
            {"device_id": "es4", "name": "Kitchen voice", "api": "plain"},
            {"device_id": "es2", "name": "Gate relay", "api": "password"},
            *({"device_id": f"es{i}", "name": f"Node {i}", "api": "encrypted"} for i in range(5, 10)),
        ],
        "config": [
            {"file": "configuration.yaml", "line": 142, "key": "password"},
            {"file": "packages/weather.yaml", "line": 18, "key": "api_key"},
        ],
        "scanned_at": now - 900,
        "token_unused_days": 90,
        "outbound": {
            "since": now - 30 * 86400,
            "learning_until": None,
            "connections": 8412,
            "cost_us": 1840,
            "hosts": 9,
            "integrations": [
                {
                    "domain": "tapo_cameras",
                    "name": "Tapo Cameras",
                    "custom": True,
                    "new": 1,
                    "count": 2862,
                    "last": now - 40,
                    "hosts": [
                        {
                            "host": "collector.example.net",
                            "ports": [443],
                            "count": 12,
                            "first": now - 7200,
                            "last": now - 600,
                            "local": False,
                            "new": True,
                            "ignored": False,
                        },
                        {
                            "host": "line.example.tld",
                            "ports": [8080],
                            "count": 2310,
                            "first": now - 1728000,
                            "last": now - 40,
                            "local": False,
                            "new": False,
                            "ignored": False,
                        },
                        {
                            "host": "cloud.example.com",
                            "ports": [443],
                            "count": 540,
                            "first": now - 1728000,
                            "last": now - 240,
                            "local": False,
                            "new": False,
                            "ignored": False,
                        },
                    ],
                },
                {
                    "domain": "github_card",
                    "name": "GitHub",
                    "custom": True,
                    "new": 0,
                    "count": 1300,
                    "last": now - 180,
                    "hosts": [
                        {
                            "host": "api.github.com",
                            "ports": [443],
                            "count": 1300,
                            "first": now - 1728000,
                            "last": now - 180,
                            "local": False,
                            "new": False,
                            "ignored": False,
                        }
                    ],
                },
                {
                    "domain": "met",
                    "name": "Meteorologisk institutt (Met.no)",
                    "custom": False,
                    "new": 0,
                    "count": 672,
                    "last": now - 360,
                    "hosts": [
                        {
                            "host": "api.met.no",
                            "ports": [443],
                            "count": 672,
                            "first": now - 1728000,
                            "last": now - 360,
                            "local": False,
                            "new": False,
                            "ignored": False,
                        }
                    ],
                },
                {
                    "domain": "mqtt",
                    "name": "MQTT",
                    "custom": False,
                    "new": 0,
                    "count": 3,
                    "last": now - 5,
                    "hosts": [
                        {
                            "host": "core-mosquitto",
                            "ports": [1883],
                            "count": 3,
                            "first": now - 1728000,
                            "last": now - 5,
                            "local": True,
                            "new": False,
                            "ignored": False,
                        }
                    ],
                },
                {
                    "domain": "homeassistant",
                    "name": "Home Assistant",
                    "custom": False,
                    "new": 0,
                    "count": 84,
                    "last": now - 3600,
                    "hosts": [
                        {
                            "host": "version.home-assistant.io",
                            "ports": [443],
                            "count": 84,
                            "first": now - 1728000,
                            "last": now - 3600,
                            "local": False,
                            "new": False,
                            "ignored": False,
                        }
                    ],
                },
            ],
        },
    }


def mock_database_advice():
    """What system_hub/database_advice answers: two noisy integrations, one kept for its statistics, update whole."""
    return {
        "total_day": 41250,
        "counted_at": datetime.fromisoformat(NOW).timestamp() - 1500,
        "current": {"domains": [], "entity_globs": ["sensor.switch_*_status"], "entities": []},
        "groups": [
            {
                "key": "public_transport",
                "domain": "public_transport",
                "name": "Public Transport",
                "whole_domain": False,
                "count": 8640,
                "count_all": 8640,
                "entities": 14,
                "kept": 0,
                "advised": True,
                "lines": {"entity_globs": ["*.city_bus_*"], "entities": []},
                "lines_all": {"entity_globs": ["*.city_bus_*"], "entities": []},
            },
            {
                "key": "docker",
                "domain": "docker",
                "name": "Docker Monitor",
                "whole_domain": False,
                "count": 2880,
                "count_all": 2950,
                "entities": 96,
                "kept": 3,
                "advised": True,
                "lines": {
                    "entity_globs": ["sensor.docker_*", "button.docker_*"],
                    "entities": ["binary_sensor.docker_online"],
                },
                "lines_all": {"entity_globs": ["*.docker_*"], "entities": []},
            },
            {
                "key": "domain:update",
                "domain": "update",
                "name": "Update",
                "whole_domain": True,
                "count": 310,
                "entities": 42,
                "kept": 0,
                "advised": True,
                "lines": {"domains": ["update"]},
                "lines_all": {"domains": ["update"]},
            },
            {
                "key": "fuel_prices",
                "domain": "fuel_prices",
                "name": "Fuel Prices",
                "whole_domain": False,
                "count": 40,
                "count_all": 960,
                "entities": 2,
                "kept": 12,
                "advised": False,
                "lines": {"entity_globs": [], "entities": ["sensor.fuel_station_name", "sensor.fuel_last_update"]},
                "lines_all": {"entity_globs": ["sensor.fuel_*"], "entities": []},
            },
        ],
    }


def mock_database():
    """What system_hub/database answers: a SQLite database near its limit, the devices that wrote the most."""

    def device(device_id, name, area, entities, total=None):
        rows = [
            {"entity_id": e, "name": n, "count": c, "excluded": e == "sensor.uptime_seconds"} for e, n, c in entities
        ]
        return {
            "device_id": device_id,
            "name": name,
            "area": area,
            "count": total or sum(r["count"] for r in rows),
            "excluded": sum(r["excluded"] for r in rows),
            "entity_ids": [r["entity_id"] for r in rows],
            "entities": rows,
        }

    top = [
        device(
            "linky",
            "Linky",
            "Garage",
            [
                ("sensor.linky_papp", "Linky Apparent power", 17280),
                ("sensor.linky_iinst", "Linky Current", 4320),
                ("sensor.linky_east", "Linky Energy", 1440),
            ],
        ),
        device(
            "shelly",
            "Shelly EM",
            "Garage",
            [
                ("sensor.shelly_em_power", "Shelly EM Power", 8640),
                ("sensor.shelly_em_voltage", "Shelly EM Voltage", 1440),
            ],
        ),
        device(
            "host",
            "System Monitor",
            None,
            [("sensor.processor_use", "Processor use", 2880), ("sensor.uptime_seconds", "Uptime", 2880)],
        ),
        device("salon", "Salon sensor", "Salon", [("sensor.salon_temperature", "Salon Temperature", 1420)]),
        device(
            None,
            "Zigbee2MQTT Bridge state",
            None,
            [("sensor.zigbee2mqtt_bridge_state", "Zigbee2MQTT Bridge state", 960)],
        ),
    ]
    for row in top:
        if row["device_id"] is None:
            row["name"] = row["entities"][0]["name"]
    return {
        "engine": "sqlite",
        "size": int(1.78 * 1024**3),
        "keep_days": 10,
        "auto_purge": True,
        "total_day": 41250,
        "counted_at": datetime.fromisoformat(NOW).timestamp() - 1500,
        "top": top,
        "free": (212 * 1024**2),
        "entity_id": "sensor.system_hub_database_database_size",
        "tables": [
            {"name": name, "rows": rows, "size": int(mib * 1024**2)}
            for name, rows, mib in (
                ("states", 6_412_380, 1012),
                ("statistics_short_term", 2_150_400, 368),
                ("state_attributes", 412_960, 196),
                ("statistics", 1_048_220, 142),
                ("events", 186_450, 64),
                ("event_data", 12_840, 9),
                ("states_meta", 1_412, 0.4),
                ("statistics_meta", 638, 0.2),
            )
        ],
    }


def mock_system_log():
    """Home Assistant's log: a custom integration timing out, the MQTT broker dropping, a slow weather update."""
    now = datetime.fromisoformat(NOW).timestamp()

    def entry(name, level, message, count, minutes, source, exception=None):
        return {
            "name": name,
            "message": [message],
            "level": level,
            "source": source,
            "timestamp": now - minutes * 60,
            "exception": exception or "",
            "count": count,
            "first_occurred": now - 20 * 3600,
        }

    return [
        entry(
            "custom_components.tapo_cameras.coordinator",
            "ERROR",
            "Error fetching Living room camera data: TimeoutError",
            21,
            3,
            ["custom_components/tapo_cameras/coordinator.py", 142],
            'Traceback (most recent call last):\n  File "/config/custom_components/tapo_cameras/coordinator.py", line 142, in _async_update_data\n    data = await self.api.get_status()\nTimeoutError',
        ),
        entry(
            "homeassistant.components.mqtt.client",
            "ERROR",
            "Disconnected from MQTT server core-mosquitto:1883 (7)",
            9,
            64,
            ["components/mqtt/client.py", 1093],
        ),
        entry(
            "homeassistant.components.hp",
            "ERROR",
            "Unable to reach 192.168.1.40: the printer is asleep",
            4,
            360,
            ["custom_components/hp/coordinator.py", 88],
        ),
        entry(
            "homeassistant.components.meteo_france.weather",
            "WARNING",
            "Update of weather.home is taking over 10 seconds",
            38,
            12,
            ["helpers/entity_platform.py", 1005],
        ),
    ]


def mock_zha():
    """A ZHA mesh as zha/devices gives it: the coordinator, five routers, their end devices; the cellar sensor silent."""
    routers = [
        ("r1", "Living room plug", 214, ["Living room motion", "Sofa lamp remote", "TV sensor"]),
        ("r2", "Kitchen bulb", 188, ["Fridge door", "Kitchen leak"]),
        ("r3", "Hallway relay", 152, ["Front door", "Hallway motion", "Coat closet"]),
        ("r4", "Garage plug", 74, ["Cellar sensor", "Garage door"]),
        ("r5", "Bedroom bulb", 201, ["Bedroom window", "Bedside button"]),
    ]
    devices = [
        {
            "ieee": "c",
            "device_type": "Coordinator",
            "name": "Coordinator",
            "available": True,
            "neighbors": [{"ieee": r, "lqi": lqi, "relationship": "Child"} for r, _, lqi, _ in routers],
        }
    ]
    for i, (rid, name, lqi, ends) in enumerate(routers):
        neighbors = [{"ieee": f"{rid}e{j}", "lqi": 190 - 37 * j, "relationship": "Child"} for j in range(len(ends))]
        nxt = routers[(i + 1) % len(routers)][0]
        neighbors.append({"ieee": nxt, "lqi": 96, "relationship": "Sibling"})
        devices.append(
            {"ieee": rid, "device_type": "Router", "name": name, "lqi": lqi, "available": True, "neighbors": neighbors}
        )
        for j, end in enumerate(ends):
            devices.append(
                {
                    "ieee": f"{rid}e{j}",
                    "device_type": "EndDevice",
                    "name": end,
                    "device_reg_id": "d1" if end == "Cellar sensor" else None,
                    "available": True,
                    "neighbors": [],
                }
            )
    return devices


def mock_matter():
    """Matter devices: a Thread network (two routers, sleepy sensors, one unavailable), Wi-Fi devices, a bridge.

    Returns the device registry entries and what matter/node_diagnostics answers for each node.
    """
    nodes = [
        ("m1", "Kitchen plug", "thread", "routing_end_device", True),
        ("m2", "Hallway light", "thread", "routing_end_device", True),
        ("m3", "Bedroom blinds", "thread", "sleepy_end_device", True),
        ("m4", "Window sensor", "thread", "sleepy_end_device", False),
        ("m5", "Bathroom humidity", "thread", "sleepy_end_device", True),
        ("m6", "Desk lamp", "wifi", "end_device", True),
        ("m7", "Air purifier", "wifi", "end_device", True),
        ("m8", "Hub bridge", "ethernet", "bridge", True),
    ]
    registry = [{"id": i, "name": name, "identifiers": [["matter", i]]} for i, name, *_ in nodes]
    registry += [
        {"id": f"m8b{j}", "name": name, "identifiers": [["matter", f"m8b{j}"]], "via_device_id": "m8"}
        for j, name in enumerate(["Garden spot", "Porch light"])
    ]
    diagnostics = {
        i: {
            "network_type": net,
            "network_name": "Home" if net == "thread" else None,
            "node_type": kind,
            "available": up,
        }
        for i, _, net, kind, up in nodes
    }
    return registry, diagnostics


def mock_zwave():
    """A Z-Wave network: the stick, four plugs (one routed through another), their sensors; the back door dead.

    The battery sensors asleep, each node with its security class, data rate and round trip, the stick with its
    region, SDK, firmware and driver. Returns the device registry entries, what zwave_js/network_status answers and
    each node's statistics.
    """
    nodes = [
        # node id, name, routes, RSSI, last working route (repeaters), status (1 asleep, 3 dead, 4 alive),
        # security class (2 S2 Access, 1 S2 Auth, 0 S2, 7 S0, -1 none), data rate (1 9.6k, 2 40k, 3 100k), RTT
        (1, "Z-Wave stick", True, None, None, 4, None, None, None),
        (2, "Entrance plug", True, -58, [], 4, 1, 3, 18),
        (3, "Office plug", True, -66, [], 4, 1, 3, 24),
        (4, "Attic plug", True, -79, ["z3"], 4, 0, 3, 61),
        (5, "Porch light", True, -71, ["z2"], 4, -1, 2, 47),
        (6, "Office motion", False, -63, ["z3"], 1, 1, 3, 35),
        (7, "Attic thermostat", False, -86, ["z3", "z4"], 1, 7, 2, 112),
        (8, "Back door", False, -82, ["z2"], 3, 1, 1, None),
        (9, "Entrance keypad", False, -61, ["z2"], 4, 2, 3, 29),
        (10, "Porch sensor", False, -74, ["z2", "z5"], 1, 0, 2, 58),
    ]
    registry = [{"id": f"z{n}", "name": name, "identifiers": [["zwave_js", f"3901-{n}"]]} for n, name, *_ in nodes]
    status = {
        "client": {"state": "connected", "driver_version": "15.4.1"},
        "controller": {
            "home_id": 3901,
            "rf_region": 0,
            "sdk_version": "7.21.4",
            "firmware_version": "7.21.4",
            "nodes": [
                {
                    "node_id": n,
                    "is_controller_node": n == 1,
                    "is_routing": routing,
                    "status": st,
                    "is_secure": sec is not None and sec >= 0,
                    "highest_security_class": sec,
                    "zwave_plus_version": None if n == 1 else 2,
                }
                for n, _, routing, _, _, st, sec, _, _ in nodes
            ],
        },
    }
    stats = {
        f"z{n}": {"rssi": rssi, "rtt": rtt, "lwr": {"repeaters": route, "rssi": rssi, "protocol_data_rate": rate}}
        for n, _, _, rssi, route, _, _, rate, rtt in nodes
        if route is not None
    }
    return registry, status, stats


def mock_bluetooth():
    """A Bluetooth network: Home Assistant's adapter and two proxies, the thermometers and tags they hear; a shed door
    sensor not heard for three hours, a bike tag on a weak signal, a curtain connected through a proxy's slot.

    Returns the device registry entries and what system_hub/silent_bluetooth answers.
    """
    ha, living, garage = "00:1A:7D:DA:71:10", "A4:CF:12:9E:04:2C", "A4:CF:12:9E:05:3D"
    devices = [
        # name, address, minutes since heard, [(scanner, RSSI)], the scanner Home Assistant uses first
        ("Kitchen thermometer", "C4:7C:8D:6A:01:11", 0.2, [(ha, -61), (living, -78)]),
        ("Bedroom thermometer", "C4:7C:8D:6A:01:12", 0.5, [(ha, -74), (living, -89)]),
        ("Toothbrush", "C4:7C:8D:6A:01:13", 1, [(ha, -66)]),
        ("Desk lamp", "C4:7C:8D:6A:01:14", 0.1, [(ha, -63)]),
        ("SwitchBot curtain", "C4:7C:8D:6A:01:15", 0, [(living, -58), (ha, -79), (garage, -92)]),
        ("Sofa thermometer", "C4:7C:8D:6A:01:16", 0.4, [(living, -64)]),
        ("Hallway plant sensor", "C4:7C:8D:6A:01:17", 4, [(living, -77), (ha, -86)]),
        ("Garage thermometer", "C4:7C:8D:6A:01:18", 0.8, [(garage, -63)]),
        ("Freezer thermometer", "C4:7C:8D:6A:01:19", 0.6, [(garage, -66)]),
        ("Bike tag", "C4:7C:8D:6A:01:1A", 1, [(garage, -88)]),
        ("Shed door sensor", "C4:7C:8D:6A:01:1B", 180, [(garage, -91)]),
    ]
    registry = [
        {"id": "btp1", "name": "Living room proxy", "connections": [["bluetooth", living.lower()]]},
        {"id": "btp2", "name": "Garage proxy", "connections": [["bluetooth", garage.lower()]]},
        *(
            {"id": f"bt{i}", "name": name, "connections": [["bluetooth", mac.lower()]]}
            for i, (name, mac, *_) in enumerate(devices)
        ),
    ]
    now = datetime.fromisoformat(NOW)
    ago = lambda minutes: (now - timedelta(minutes=minutes)).isoformat()  # noqa: E731
    info = {
        "available": True,
        "unknown": 38,
        "scanners": [
            {
                "source": ha,
                "name": f"hci0 ({ha})",
                "adapter": "hci0",
                "scanner_type": "usb",
                "mode": "active",
                "slots": 5,
                "free": 4,
                "allocated": ["C4:7C:8D:6A:01:14"],
                "online": True,
            },
            {
                "source": living,
                "name": "living-room-proxy",
                "scanner_type": "remote",
                "mode": "active",
                "slots": 3,
                "free": 2,
                "allocated": ["C4:7C:8D:6A:01:15"],
                "online": True,
            },
            {
                "source": garage,
                "name": "garage-proxy",
                "scanner_type": "remote",
                "mode": "passive",
                "slots": 3,
                "free": 3,
                "allocated": [],
                "online": True,
            },
        ],
        "devices": [
            {
                "address": mac,
                "source": hears[0][0],
                "rssi": hears[0][1],
                "last_seen": ago(minutes),
                # Gone for Home Assistant: the shed door, not heard for three hours
                "present": minutes < 15,
                "hears": [
                    {"source": src, "rssi": rssi, "last_seen": ago(minutes)}
                    for src, rssi in sorted(hears, key=lambda h: -h[1])
                ],
            }
            for _, mac, minutes, hears in devices
        ],
    }
    return registry, info


def mock_silent():
    """The Silent devices module: a cellar sensor quiet for 3 days, a plug gone, two weak signals."""

    def device(device_id, name, area, integration, heard, **more):
        base = {"unavailable": False, "silent": False, "battery": False, "level": None, "signal": None}
        return {
            "device_id": device_id,
            "name": name,
            "area": area,
            "integration": integration,
            "last_heard": heard,
            **base,
            **more,
        }

    return {
        "tracked": 87,
        "ignored": 2,
        "integrations": ["esphome", "mqtt", "zha"],
        "battery_hours": 24,
        "mains_hours": 24,
        "devices": [
            device(
                "d1", "Cellar sensor", "Cellar", "zha", "2026-11-07T08:12:00+01:00", silent=True, battery=True, level=62
            ),
            device("d2", "Garage plug", "Garage", "mqtt", "2026-11-10T04:02:00+01:00", silent=True, unavailable=True),
            device(
                "d3",
                "Gate contact",
                "Outside",
                "mqtt",
                "2026-11-10T08:46:00+01:00",
                battery=True,
                level=78,
                signal={"kind": "lqi", "value": 31, "weak": True},
            ),
            device(
                "d4",
                "Garden shed sensor",
                "Garden",
                "esphome",
                "2026-11-10T08:58:00+01:00",
                signal={"kind": "rssi", "value": -84, "weak": True},
            ),
        ],
    }


def mock_backup_info():
    """Home Assistant's backups: one a night for 30 days but a missed night, the cloud copy failing for 5 days."""
    now = datetime.fromisoformat(NOW)
    backups = []
    for day in range(30):
        if day == 12:
            continue
        date = (now - timedelta(days=day)).replace(hour=4, minute=45)
        agents = {
            "backup.local": {"protected": True, "size": 1_331_000_000},
            "hassio.nas": {"protected": True, "size": 1_331_000_000},
        }
        if day >= 5:
            agents["cloud.cloud"] = {"protected": True, "size": 1_331_000_000}
        backups.append(
            {
                "backup_id": f"auto{day}",
                "name": f"Automatic backup {date:%Y.%-m.%-d}",
                "date": date.isoformat(),
                "with_automatic_settings": True,
                "failed_agent_ids": ["cloud.cloud"] if day < 5 else [],
                "agents": agents,
                "homeassistant_included": True,
                "database_included": True,
                "addons": [
                    {"slug": "core_mosquitto", "name": "Mosquitto broker"},
                    {"slug": "zigbee2mqtt", "name": "Zigbee2MQTT"},
                ],
                "folders": ["share", "ssl"],
            }
        )
    # Outside the retention: one of each kind, the oldest replaced ones ticked beforehand
    for backup_id, name, age, size, over in (
        ("manual1", "Before Zigbee2MQTT 2.7.0", timedelta(hours=15), 325_000_000, {"addons": ["Zigbee2MQTT"]}),
        ("manual2", "Before moving to the new disk", timedelta(days=19), 1_428_000_000, {"folders": ["media", "ssl"]}),
        ("manual3", "Mosquitto broker 6.4.1", timedelta(days=48), 15_100_000, {"addons": ["Mosquitto broker"]}),
        ("manual4", "Node-RED 18.1.0", timedelta(days=96), 457_000_000, {"addons": ["Node-RED"]}),
        ("manual5", "Zigbee2MQTT 2.1.0", timedelta(days=210), 9_400_000, {"addons": ["Zigbee2MQTT"]}),
    ):
        slugs = {"Mosquitto broker": "core_mosquitto"}
        backups.append(
            {
                "backup_id": backup_id,
                "name": name,
                "date": (now - age).isoformat(),
                "with_automatic_settings": False,
                "failed_agent_ids": [],
                "homeassistant_included": "folders" in over,
                "database_included": "folders" in over,
                "addons": [{"slug": slugs.get(a, a.lower()), "name": a} for a in over.get("addons", [])],
                "folders": over.get("folders", []),
                "agents": {"backup.local": {"protected": True, "size": size}},
            }
        )
    last = backups[0]["date"]
    return {
        "state": "idle",
        "agent_errors": {},
        "backups": backups,
        "last_attempted_automatic_backup": last,
        "last_completed_automatic_backup": last,
        "next_automatic_backup": (now + timedelta(days=1)).replace(hour=4, minute=45).isoformat(),
    }


def mock_purge():
    """What system_hub/purge answers: mcp_backups with a few snapshots to go, a folder not created yet.

    Drawn in panel-purge, config-purge and header-purge, the folder picker in panel-purge-picker and
    panel-purge-picker-phone (their dark twins too).
    """
    now = datetime.fromisoformat(NOW)
    return {
        "directories": ["mcp_backups", "exports"],
        "max_age": 30,
        "last_run": (now - timedelta(hours=6)).isoformat(),
        "last_files": 24,
        "last_bytes": 1_843_200,
        "last_errors": 0,
        "running": False,
        "folders": [
            {
                "directory": "mcp_backups",
                "path": "/config/mcp_backups",
                "refused": None,
                "exists": True,
                "files": 132,
                "size": 9_961_472,
                "old_files": 11,
                "old_size": 845_000,
                "oldest": (now - timedelta(days=31)).timestamp(),
                "deleted": 0,
                "freed": 0,
                "folders_removed": 0,
                "errors": [],
            },
            {
                "directory": "exports",
                "path": "/config/exports",
                "refused": None,
                "exists": False,
                "files": 0,
                "size": 0,
                "old_files": 0,
                "old_size": 0,
                "oldest": None,
                "deleted": 0,
                "freed": 0,
                "folders_removed": 0,
                "errors": [],
            },
        ],
    }


def mock_purge_browse():
    """What system_hub/purge_browse answers for /config and mcp_backups: the folder picker."""
    now = datetime.fromisoformat(NOW)

    def folder(name, files=0, size=0, old=0, days=0, sub=False, protected=False):
        item = {"name": name.split("/")[-1], "path": name, "protected": protected}
        item["modified"] = (now - timedelta(days=days, hours=3)).timestamp()
        if not protected:
            item |= {"files": files, "size": size, "old_files": old, "truncated": False, "folders": sub}
        return item

    return {
        "": [
            folder(".storage", protected=True),
            folder("backups", protected=True),
            folder("blueprints", protected=True),
            folder("custom_components", protected=True),
            folder("exports", 12, 348_160, 3, 25, True),
            folder("mcp_backups", 132, 9_961_472, 11, 0, True),
            folder("packages", 18, 98_304, 0, 3),
            folder("themes", 7, 215_040, 0, 8, True),
            folder("tts", protected=True),
            folder("www", 61, 25_165_824, 0, 1, True),
        ],
        "mcp_backups": [
            folder(f"mcp_backups/2026-{d}_10-00-00", 11, 830_000, 11 if d < "10-28" else 0, 0)
            for d in ("10-20", "10-24", "11-02", "11-14", "11-24", "11-26")
        ],
    }


def mock_startup():
    """The Startup tab: the last ten starts, the last one slower since an update, Matter the slowest."""
    durations = [38.4, 41.2, 40.1, 39.6, 42.3, 40.8, 40.2, 43.9, 41.0, 48.2]
    start = datetime.fromisoformat(NOW) - timedelta(days=19)
    runs = [
        {
            "at": (start + timedelta(days=2 * i)).isoformat(),
            "duration": d,
            "version": "2026.11.1" if i == 9 else "2026.10.4",
        }
        for i, d in enumerate(durations)
    ]
    timings = [
        ("matter", 11.2, 7.1),
        ("tuya", 6.8, 6.5),
        ("zha", 5.9, 5.8),
        ("freebox", 4.4, 3.2),
        ("cast", 3.1, 3.0),
        ("renault", 2.2, 2.4),
        ("tapo_cameras", 1.9, 1.8),
        ("mqtt", 1.4, 1.4),
    ]
    integrations = [
        {
            "domain": domain,
            "seconds": seconds,
            "median": median,
            "delta": round(seconds - median, 2),
            "slower": seconds - median >= 1 and seconds - median >= median * 0.3,
        }
        for domain, seconds, median in timings
    ]
    return {
        "runs": runs,
        "last": runs[-1],
        "median": 40.8,
        "delta": 7.4,
        "integrations": integrations,
        "slower": [i["domain"] for i in integrations if i["slower"]],
    }


def mock_forecast():
    """What system_hub/forecast answers: the disk full in about 99 days, the local backups growing the most."""
    history = [round(58 + day * 0.12 + (0.6 if day % 3 else 0), 1) for day in range(30)]
    disk = {
        "entity_id": "sensor.system_monitor_disk_usage",
        "name": "Disk usage /",
        "percent": 62.0,
        "history": history,
        "per_week": 2.66,
        "days": 99,
        "full": "2027-02-17",
        "tone": "good",
    }
    gib, mib = 1024**3, 1024**2
    folders = [
        {"key": "backups", "size": round(11.4 * gib), "weekly": 620 * mib},
        {"key": "database", "size": round(1.78 * gib), "weekly": 65 * mib},
        {"key": "media", "size": round(3.2 * gib), "weekly": 48 * mib},
        {"key": "folder:mcp_backups", "size": 412 * mib, "weekly": 21 * mib},
        {"key": "logs", "size": 18 * mib, "weekly": 3 * mib},
    ]
    return {"disks": [disk], "folders": folders, "measured": NOW[:10], "days": 30}


def mock_references():
    """What system_hub/references answers: two automations, a script, a dashboard and an integration that point at
    something gone."""
    edit = "/config/automation/edit/"
    return {
        "items": [
            {
                "kind": "automation",
                "id": "automation.living_room_at_sunset",
                "name": "Living room at sunset",
                "edit": f"{edit}sunset",
                "fixable": True,
                "last_triggered": (datetime.fromisoformat(NOW) - timedelta(hours=2)).isoformat(),
                "refs": [
                    {"type": "entity", "id": "light.living_room_old", "suggestion": "light.living_room_ceiling"},
                    {
                        "type": "entity",
                        "id": "binary_sensor.presence_living",
                        "suggestion": "binary_sensor.living_presence",
                    },
                ],
            },
            {
                "kind": "script",
                "id": "script.movie_mode",
                "name": "Movie mode",
                "edit": "/config/script/edit/movie_mode",
                "fixable": True,
                "last_triggered": (datetime.fromisoformat(NOW) - timedelta(days=3)).isoformat(),
                "refs": [{"type": "entity", "id": "media_player.tv_2", "suggestion": "media_player.tv"}],
            },
            {
                "kind": "automation",
                "id": "automation.laundry_leak_alert",
                "name": "Laundry leak alert",
                "edit": f"{edit}leak",
                "fixable": True,
                "last_triggered": None,
                "refs": [{"type": "device", "id": "4f1c2a9b0e7d", "suggestion": None}],
            },
            {
                "kind": "dashboard",
                "id": "dashboard-energy",
                "name": "Energy",
                "edit": "/dashboard-energy",
                "fixable": True,
                "refs": [{"type": "entity", "id": "sensor.meter_old_power", "suggestion": "sensor.meter_power"}],
            },
            {
                "kind": "integration",
                "id": "01JCOMFORT",
                "name": "Smart Comfort",
                "domain": "smart_comfort",
                "edit": "/config/integrations/integration/smart_comfort",
                "refs": [
                    {
                        "type": "option",
                        "id": "sensor.attic_humidity",
                        "suggestion": None,
                        "paths": ["rooms[2].humidity"],
                    }
                ],
            },
        ],
        # The old ID of a camera Home Assistant split in two: nothing broken, listed for information
        "split": [
            {
                "kind": "script",
                "id": "script.record_the_garden",
                "name": "Record the garden",
                "edit": "/config/script/edit/record_the_garden",
                "refs": [
                    {
                        "type": "split_device",
                        "id": "9b1f0c7de2a4",
                        "key": "script.record_the_garden|9b1f0c7de2a4",
                        "devices": [
                            {"id": "d1", "name": "Garden camera", "integration": "onvif"},
                            {"id": "d2", "name": "Garden camera", "integration": "ezviz"},
                        ],
                    }
                ],
            }
        ],
        "count": 6,
        "counts": {"automation": 2, "script": 1, "scene": 0, "integration": 1, "dashboard": 1},
        "checked": datetime.fromisoformat(NOW).timestamp() - 240,
        "ignored": 1,
        # Hidden on purpose: snoozed, excluded by a rule, ignored (the Hidden view)
        "hidden": [
            {
                "kind": "ref",
                "key": "automation.holiday_lights|light.garden_string",
                "fp": "a",
                "name": "Holiday lights",
                "what": "entity",
                "id": "light.garden_string",
                "reason": "snoozed",
                "until": datetime.fromisoformat(NOW).timestamp() + 7 * 86400,
            },
            {
                "kind": "ref",
                "key": "automation.test_sensor|sensor.test_probe",
                "fp": "b",
                "name": "Test sensor",
                "what": "entity",
                "id": "sensor.test_probe",
                "reason": "rule",
                "rule": {"type": "label", "value": "Testing"},
            },
            {
                "kind": "check",
                "key": "automation.welcome_home|attribute|light.hall",
                "fp": "c",
                "name": "Welcome home",
                "what": "attribute",
                "id": "light.hall",
                "reason": "ignored",
            },
            {
                "kind": "check",
                "key": "automation.night_mode|attribute|cover.blinds",
                "fp": "d",
                "name": "Night mode",
                "what": "attribute",
                "id": "cover.blinds",
                "reason": "snoozed",
                "until": None,
            },
        ],
        "rules": [{"type": "label", "value": "Testing"}, {"type": "source", "value": "automation.kids_*"}],
    }


def mock_repair_preview():
    """What system_hub/repair_preview answers: the light of an automation renamed, one other place using it."""
    return {
        "old": "light.living_room_old",
        "new": "light.living_room_ceiling",
        "others": 1,
        "blocked": [],
        "targets": [
            {
                "kind": "automation",
                "id": "automation.living_room_at_sunset",
                "name": "Living room at sunset",
                "hash": "0",
                "paths": ["actions[1].target.entity_id"],
                "removable": False,
                "diff": [
                    [" ", "- action: light.turn_on"],
                    [" ", "  target:"],
                    ["-", "    entity_id: light.living_room_old"],
                    ["+", "    entity_id: light.living_room_ceiling"],
                    [" ", "  data:"],
                    [" ", "    brightness_pct: 60"],
                ],
            }
        ],
    }


def mock_esphome():
    """What system_hub/esphome answers: a garage proxy offline, a proxy without a free slot, a weak signal, two updates,
    a node without a Device Builder configuration and a greenhouse sensor asleep."""
    now = datetime.fromisoformat(NOW)
    ago = lambda **kw: (now - timedelta(**kw)).isoformat()  # noqa: E731

    def node(key, name, board, **more):
        return {
            "entry_id": key,
            "device_id": key,
            "name": name,
            "area": None,
            "state": "online",
            "heard": ago(minutes=1),
            "ignored": False,
            "loaded": True,
            "hardware": f"Espressif {board}",
            "version": "2026.10.3",
            "compiled": "2026-10-28T18:20:00",
            "project": "",
            "roles": [],
            "deep_sleep": False,
            "sub_devices": 0,
            "slots": None,
            "signal": None,
            "up_since": None,
            "update": None,
            "api": "encrypted",
            "configured": True,
            "updatable": True,
            "installable": True,
            **more,
        }

    signal = lambda value: {"kind": "rssi", "value": value, "weak": value < -80}  # noqa: E731
    late = lambda installed: {"entity_id": None, "installed": installed, "latest": "2026.10.3"}  # noqa: E731
    return {
        "builder": {"available": True, "version": "2026.10.3"},
        "nodes": [
            node(
                "es1",
                "Garage proxy",
                "esp32dev",
                area="Garage",
                state="offline",
                heard=ago(hours=2),
                version="2026.7.1",
                roles=["bluetooth"],
                update=late("2026.7.1"),
            ),
            node(
                "es2",
                "Gate relay",
                "esp01_1m",
                signal=signal(-74),
                api="password",
                configured=False,
                updatable=False,
            ),
            node(
                "es3",
                "Heat pump gateway",
                "esp32-s3-devkitc-1",
                version="2026.8.2",
                update=late("2026.8.2"),
                signal=signal(-84),
                up_since=ago(days=3, hours=1),
                sub_devices=2,
            ),
            node(
                "es4",
                "Kitchen voice",
                "esp32-s3-devkitc-1",
                area="Kitchen",
                roles=["voice"],
                signal=signal(-61),
                up_since=ago(days=5, hours=2),
                api="plain",
            ),
            node(
                "es5",
                "Living room proxy",
                "esp32-c3-devkitm-1",
                area="Living room",
                roles=["bluetooth"],
                slots={"used": 3, "total": 3},
                signal=signal(-58),
                up_since=ago(days=12, hours=4),
            ),
            node("es6", "Z-Wave antenna", "esp32-s3-devkitc-1", roles=["zwave"], up_since=ago(days=21, hours=3)),
            node(
                "es7",
                "Greenhouse sensor",
                "esp32-c3-devkitm-1",
                state="asleep",
                deep_sleep=True,
                heard=ago(minutes=12),
            ),
        ],
    }


def mock_firmware():
    """What system_hub/firmware answers: the coordinators, five devices with an update, battery ones last."""
    return {
        "coordinators": [
            {
                "device_id": "c1",
                "name": "Home Assistant Connect ZBT-2",
                "network": "zigbee",
                "integration": "zha",
                "model": "Nabu Casa Home Assistant Connect ZBT-2",
                "version": "EmberZNet 7.4.4.0",
                "entity_id": "update.connect_zbt_2_firmware",
                "latest": "8.0.2.0",
            },
            {
                "device_id": "c2",
                "name": "Z-Wave controller",
                "network": "zwave",
                "model": "Zooz ZST39",
                "version": "1.50",
                "entity_id": None,
                "latest": None,
            },
            {
                "device_id": "c3",
                "name": "Thread border router",
                "network": "thread",
                "model": "Home Assistant SkyConnect",
                "version": "2.4.6",
                "entity_id": None,
                "latest": None,
            },
        ],
        "updates": [
            {
                "entity_id": "update.washing_machine_plug_firmware",
                "device_id": "u1",
                "name": "Washing machine plug",
                "network": "zigbee",
                "integration": "zha",
                "installed": "0x1001",
                "latest": "0x1007",
                "battery": False,
                "installing": False,
                "percentage": None,
            },
            {
                "entity_id": "update.office_eve_energy_firmware",
                "device_id": "u2",
                "name": "Office Eve Energy",
                "network": "matter",
                "installed": "3.5.0",
                "latest": "3.6.1",
                "battery": False,
                "installing": False,
                "percentage": None,
            },
            {
                "entity_id": "update.living_room_thermostat_firmware",
                "device_id": "u3",
                "name": "Living room thermostat",
                "network": "zigbee",
                "integration": "zha",
                "installed": "2.1.0",
                "latest": "2.3.1",
                "battery": True,
                "installing": False,
                "percentage": None,
            },
            {
                "entity_id": "update.kitchen_button_firmware",
                "device_id": "u4",
                "name": "Kitchen button",
                "network": "zigbee",
                "integration": "zha",
                "installed": "1.0.4",
                "latest": "1.0.6",
                "battery": True,
                "installing": False,
                "percentage": None,
            },
            {
                "entity_id": "update.front_door_lock_firmware",
                "device_id": "u5",
                "name": "Front door lock",
                "network": "zwave",
                "installed": "7.18",
                "latest": "7.19",
                "battery": True,
                "installing": False,
                "percentage": None,
            },
        ],
        "devices": [
            {
                "device_id": f"d{i}",
                "integration": "zha" if net == "zigbee" else None,
                "name": n,
                "network": net,
                "model": m,
                "version": v,
                "latest": latest,
                "status": st,
                "entity_id": e,
                "battery": b,
            }
            for i, (n, net, m, v, latest, st, e, b) in enumerate(
                [
                    (
                        "Washing machine plug",
                        "zigbee",
                        "IKEA TRETAKT",
                        "0x1001",
                        "0x1007",
                        "update",
                        "update.plug",
                        False,
                    ),
                    ("Office Eve Energy", "matter", "Eve Energy", "3.5.0", "3.6.1", "update", "update.eve", False),
                    (
                        "Linky meter module",
                        "zigbee",
                        "LiXee ZLinky_TIC",
                        "0x00000001",
                        None,
                        "unknown",
                        "update.zlinky",
                        False,
                    ),
                    (
                        "Hallway motion",
                        "zigbee",
                        "Aqara RTCGQ11LM",
                        "0x0000001c",
                        None,
                        "unknown",
                        "update.motion",
                        True,
                    ),
                    (
                        "Kitchen light",
                        "matter",
                        "Nanoleaf Essentials",
                        "4.1.3",
                        None,
                        "current",
                        "update.nanoleaf",
                        False,
                    ),
                    ("Living room blind", "matter", "Eve MotionBlinds", "2.1", None, "none", None, False),
                    ("Desk lamp", "zigbee", "Philips Hue", "1.122.2", None, "current", "update.hue", False),
                ]
            )
        ],
    }


def mock_breaking():
    """What system_hub/breaking_changes answers for the Core update: two changes for this instance."""
    return {
        "version": "2026.11.1",
        "url": "https://www.home-assistant.io/latest-release-notes/",
        "relevant": [
            {
                "name": "MQTT",
                "domain": "mqtt",
                "summary": "The discovery_prefix option under mqtt: is removed: set it in the integration's options.",
            },
            {
                "name": "Template",
                "domain": "template",
                "summary": "The legacy platform: template sensors are no longer loaded.",
            },
        ],
        "others": 11,
        "error": None,
    }


def mock_certificates():
    """The certificates the Security tab lists: one that expires in 12 days."""
    end = datetime.fromisoformat(NOW)
    return [
        {
            "source": "file",
            "where": "/ssl/fullchain.pem",
            "names": ["ha.example.org"],
            "issuer": "Let's Encrypt",
            "self_signed": False,
            "not_after": (end + timedelta(days=12)).isoformat(),
            "days": 12,
            "tone": "warn",
        },
        {
            "source": "url",
            "where": "ha.example.org",
            "names": ["ha.example.org"],
            "issuer": "Let's Encrypt",
            "self_signed": False,
            "not_after": (end + timedelta(days=58)).isoformat(),
            "days": 58,
            "tone": "good",
        },
        {
            "source": "file",
            "where": "/ssl/mqtt.crt",
            "names": ["mqtt.local"],
            "issuer": "mqtt.local",
            "self_signed": True,
            "not_after": (end + timedelta(days=214)).isoformat(),
            "days": 214,
            "tone": "good",
        },
    ]


def mock_inactive():
    """The automations that have not run for 60 days: one never run, one off."""
    edit, trace = "/config/automation/edit/", "/config/automation/trace/"
    return {
        "days": 60,
        "ignored": 0,
        "list": [
            {
                "entity_id": "automation.vegetable_garden_watering",
                "name": "Vegetable garden watering",
                "last_triggered": None,
                "enabled": True,
                "edit": f"{edit}garden",
                "trace": f"{trace}garden",
            },
            {
                "entity_id": "automation.holiday_heating",
                "name": "Holiday heating",
                "last_triggered": (datetime.fromisoformat(NOW) - timedelta(days=214)).isoformat(),
                "enabled": True,
                "edit": f"{edit}holiday",
                "trace": f"{trace}holiday",
            },
            {
                "entity_id": "automation.summer_shutters",
                "name": "Summer shutters",
                "last_triggered": (datetime.fromisoformat(NOW) - timedelta(days=120)).isoformat(),
                "enabled": False,
                "edit": f"{edit}shutters",
                "trace": f"{trace}shutters",
            },
        ],
    }


def mock_report():
    """The weekly report's section of the Settings tab: on, Sunday 19:00 to a phone, each part as it reads now."""
    parts = [
        ("updates", "warn", "7 updates waiting: Home Assistant Core, Mushroom, Zigbee2MQTT, …"),
        ("backups", "good", "Last backup 2026-12-05 03:12"),
        ("batteries", "warn", "3 batteries low: Living room sensor, Front door lock, Remote"),
        ("security", "good", "Refused logins in 7 days: 0"),
        ("disk", "good", "Disk full in about 99 days (2027-03-14)"),
        ("startup", "good", "Last start in 41 s"),
        ("cleanup", "warn", "Orphan entities: 4 · broken references: 2"),
        ("automations", "warn", "Automations not run for 60 days: 3"),
        ("containers", "good", "Every container runs"),
        ("sentinel", "good", "Every integration is available"),
        ("firmware", None, None),
    ]
    return {
        "settings": {
            "enabled": True,
            "weekday": "sun",
            "time": "19:00",
            "notify_services": ["notify.mobile_app_phone"],
            "persistent": True,
            "skip_if_ok": False,
            "sections": ["updates", "backups", "batteries", "security", "disk", "startup", "cleanup"],
        },
        "notify_services": ["notify.mobile_app_phone", "notify.mobile_app_tablet"],
        "weekdays": ["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
        "parts": [{"key": k, "tone": t, "text": x} for k, t, x in parts],
        "title": "System Hub weekly report · 2026-12-06",
        "empty": "Nothing to report.",
    }


def mock_notifications():
    """Where each module sends its notifications: the phone for most, the containers' off."""
    phone = ["notify.mobile_app_phone"]
    return {
        "maintenance": False,
        "modules": [
            {"module": "security", "on": True, "services": phone, "persistent": True},
            {"module": "containers", "on": False, "services": [], "persistent": False},
            {"module": "watchdog", "on": True, "services": phone, "persistent": True},
            {"module": "batteries", "on": True, "services": [*phone, "notify.mobile_app_tablet"], "persistent": True},
            {"module": "git_sync", "on": True, "services": phone, "persistent": False},
            {"module": "report", "on": True, "services": phone, "persistent": True},
        ],
        # Quiet hours on overnight, errors let through, nothing waiting at the time of the capture
        "quiet": {
            "enabled": True,
            "start": "22:30:00",
            "end": "07:00:00",
            "errors_through": True,
            "now": False,
            "held": 0,
        },
        # Alert channels: battery reminders kept in Home Assistant, the Sentinel on the phone only when it gives up
        "alerts": [
            {"kind": kind, "module": module, "severity": severity, "channels": channels}
            for kind, module, severity, channels in (
                ("batteries_reminder", "batteries", "warning", {"persistent": True, "mobile": False}),
                ("watchdog_recovered", "watchdog", "info", {"persistent": False, "mobile": False}),
                ("watchdog_failed", "watchdog", "warning", {"persistent": True, "mobile": False}),
                ("watchdog_gave_up", "watchdog", "error", {"persistent": True, "mobile": True}),
                ("containers_down", "containers", "error", {"persistent": True, "mobile": True}),
                ("containers_back", "containers", "info", {"mobile": True}),
                ("security_refused", "security", "error", {"persistent": True, "mobile": True}),
            )
        ],
    }


def maintenance_state(state):
    """The maintenance mode on for another hour and a half, during a Zigbee migration."""
    until = (datetime.fromisoformat(NOW) + timedelta(minutes=100)).isoformat()
    return {**state, "maintenance": {"active": True, "started": NOW, "until": until, "reason": "Zigbee migration"}}


def mock_outages():
    """What system_hub/outages answers: an outage of seven Zigbee devices behind the hallway plug, still going on, and
    three older incidents (the Hue bridge reloaded, a TV plug off on purpose, one sensor alone)."""
    now = datetime.fromisoformat(NOW)

    def at(minutes):
        return (now - timedelta(minutes=minutes)).isoformat()

    def dev(i, name, down, up=None, area="Hallway"):
        return {
            "id": f"o{i}",
            "name": name,
            "area": area,
            "integration": "zha",
            "entry_id": "zha",
            "down": down,
            "up": up,
        }

    shared = [
        dev(1, "Hallway plug", at(23)),
        dev(2, "Fridge sensor", (now - timedelta(minutes=23) + timedelta(seconds=8)).isoformat(), area="Kitchen"),
        dev(3, "Hallway bulb", (now - timedelta(minutes=23) + timedelta(seconds=14)).isoformat()),
        dev(4, "Pantry light", (now - timedelta(minutes=23) + timedelta(seconds=19)).isoformat(), area="Kitchen"),
        dev(5, "Front door contact", (now - timedelta(minutes=23) + timedelta(seconds=31)).isoformat()),
        dev(6, "Stairs motion", (now - timedelta(minutes=23) + timedelta(seconds=40)).isoformat()),
        dev(7, "Coat rack lamp", (now - timedelta(minutes=23) + timedelta(seconds=48)).isoformat()),
    ]
    none = {"on": True, "actions": [], "rules": []}
    return {
        "available": True,
        "days": 7,
        "window": 60,
        "read": NOW,
        "total": 4,
        "incidents": [
            {
                "id": "1-o1",
                "kind": "shared",
                "start": at(23),
                "end": None,
                "ongoing": True,
                "spread": 48,
                "first": "o1",
                "devices": shared,
                "repeats": 4,
                "first_times": 4,
                "plug": None,
                "upstream": {"id": "o1", "name": "Hallway plug", "count": 5, "behind": 9},
                "integration": {"domain": "zha", "title": "Zigbee", "count": 7, "total": 31},
                "logs": [
                    {
                        "level": "ERROR",
                        "count": 3,
                        "message": "Failed to deliver message: MAC_NO_ACK",
                        "first": (now - timedelta(minutes=23) - timedelta(seconds=7)).isoformat(),
                        "last": at(21),
                    }
                ],
                "sentinel": {
                    "on": True,
                    "actions": [],
                    "rules": [
                        {
                            "device_id": "o1",
                            "name": "Hallway plug",
                            "switch": "switch.hallway_plug_supply",
                            "delay": 1800,
                            "threshold": 4,
                            "offline": 7,
                            "due": at(-7),
                            "paused": False,
                        }
                    ],
                },
            },
            {
                "id": "2-h1",
                "kind": "shared",
                "start": at(12 * 60),
                "end": at(12 * 60 - 4),
                "ongoing": False,
                "spread": 3,
                "first": "h1",
                "devices": [
                    {
                        "id": f"h{i}",
                        "name": name,
                        "area": "Living room",
                        "integration": "hue",
                        "entry_id": "hue",
                        "down": at(12 * 60),
                        "up": at(12 * 60 - 4),
                    }
                    for i, name in ((1, "Living room lamp"), (2, "Sofa strip"), (3, "Reading light"))
                ],
                "repeats": 1,
                "first_times": 1,
                "plug": None,
                "upstream": {"id": "hb", "name": "Hue bridge", "count": 3, "behind": 12},
                "integration": {"domain": "hue", "title": "Hue", "count": 3, "total": 12},
                "logs": [],
                "sentinel": {
                    "on": True,
                    "actions": [{"kind": "reloaded", "at": at(12 * 60 - 3), "title": "Hue", "attempt": 1}],
                    "rules": [],
                },
            },
            {
                "id": "3-t1",
                "kind": "powered_off",
                "start": at(14 * 60),
                "end": at(2 * 60),
                "ongoing": False,
                "spread": 0,
                "first": "t1",
                "devices": [
                    {
                        "id": "t1",
                        "name": "Living room TV",
                        "area": "Living room",
                        "integration": "braviatv",
                        "entry_id": "tv",
                        "down": at(14 * 60),
                        "up": at(2 * 60),
                    }
                ],
                "repeats": 3,
                "first_times": 3,
                "plug": {"switch": "switch.tv_plug", "name": "TV plug"},
                "upstream": None,
                "integration": {"domain": "braviatv", "title": "Bravia", "count": 1, "total": 1},
                "logs": [],
                "sentinel": none,
            },
            {
                "id": "4-g1",
                "kind": "single",
                "start": at(3 * 24 * 60),
                "end": at(3 * 24 * 60 - 38),
                "ongoing": False,
                "spread": 0,
                "first": "g1",
                "devices": [
                    {
                        "id": "g1",
                        "name": "Garage motion sensor",
                        "area": "Garage",
                        "integration": "zha",
                        "entry_id": "zha",
                        "down": at(3 * 24 * 60),
                        "up": at(3 * 24 * 60 - 38),
                    }
                ],
                "repeats": 1,
                "first_times": 1,
                "plug": None,
                "upstream": None,
                "integration": {"domain": "zha", "title": "Zigbee", "count": 1, "total": 31},
                "logs": [],
                "sentinel": none,
            },
        ],
    }


def mock_device_history():
    """What system_hub/device_history answers for the hallway plug: four disconnects this week, the last one today."""
    now = datetime.fromisoformat(NOW)

    def at(hours):
        return (now - timedelta(hours=hours)).isoformat()

    return {
        "available": True,
        "days": 7,
        "since": at(7 * 24),
        "now": NOW,
        "spells": [
            {"down": at(6 * 24 + 3), "up": at(6 * 24 + 2.6)},
            {"down": at(3 * 24 + 15), "up": at(3 * 24 + 13.8)},
            {"down": at(24 + 9), "up": at(24 + 8.3)},
            {"down": at(9.5), "up": at(9.1)},
        ],
        "disconnects": 4,
        "availability": 98.6,
        "last_reading": at(0.02),
        "first_times": 4,
        "incident": "1-o1",
        "peers": [
            {"id": "o2", "name": "Fridge sensor", "after": 8},
            {"id": "o3", "name": "Hallway bulb", "after": 14},
            {"id": "o4", "name": "Pantry light", "after": 19},
        ],
        "peers_total": 6,
    }


def mock_house():
    """What system_hub/house and system_hub/house_device answer: two floors, a garden, two devices to put away."""
    n = iter(range(1000))

    def dev(name, kind, status="ok", battery=None, via=None, integration="zha", entities=2, hub=False):
        return {
            "id": (ident := f"d{next(n)}"),
            "name": name,
            "kind": kind,
            "entity": f"mock.{ident}",
            "status": status,
            "hub": hub or status == "hub",
            "battery": battery,
            "integration": integration,
            "entities": entities,
            "via": via,
            "protocols": ["Zigbee"] if integration == "zha" else [],
            "down_since": "2026-11-10T08:54:00+01:00" if status == "unreachable" else None,
        }

    def area(area_id, name, icon, devices):
        for d in devices:
            d["area_id"] = area_id
        # What is wrong first, as the integration sends them
        devices.sort(key=lambda d: ["unreachable", "battery", "hub", "ok", "disabled"].index(d["status"]))
        kind = {"living_room": "living", "hallway": "corridor", "entrance": "hall"}.get(area_id, area_id)
        return {"id": area_id, "name": name, "icon": icon, "kind": kind, "told": kind, "devices": devices}

    coordinator = dev("Zigbee coordinator", "device", "hub", integration="zha", entities=1)
    plug = dev("Hallway plug", "plug", "hub", via=coordinator["id"])
    plug["signal"] = {"kind": "lqi", "value": 162, "weak": False, "source": "sensor.hallway_lqi", "reported": NOW}
    up = [
        area(
            "bedroom",
            "Bedroom",
            "mdi:bed-outline",
            [
                dev("Bedside lamp", "light", via=plug["id"]),
                dev("Motion bedroom", "motion", "battery", 9, via=plug["id"]),
                dev("Shutter", "cover"),
                dev("Thermostat", "thermostat"),
            ],
        ),
        area(
            "office",
            "Office",
            "mdi:desk",
            [dev("Desk lamp", "light"), dev("Monitor plug", "plug"), dev("Temperature", "thermometer", battery=64)],
        ),
        area(
            "hallway",
            "Hallway",
            "mdi:coat-rack",
            [plug, dev("Ceiling light", "light", via=plug["id"]), dev("Hallway motion", "motion", "disabled")],
        ),
    ]
    ground = [
        area(
            "living_room",
            "Living room",
            "mdi:sofa-outline",
            [
                dev("Floor lamp plug", "plug", "unreachable", via=plug["id"]),
                dev("TV", "tv", integration="cast"),
                dev("Speaker", "speaker", integration="sonos"),
                dev("Ceiling", "light"),
                dev("Spots", "light"),
                dev("Camera", "camera", integration="onvif"),
            ],
        ),
        area(
            "kitchen",
            "Kitchen",
            "mdi:fridge-outline",
            [
                dev("Sink leak", "leak", "battery", 12),
                dev("Worktop light", "light"),
                dev("Oven plug", "plug"),
                dev("Smoke detector", "smoke", battery=88),
            ],
        ),
        area(
            "entrance",
            "Entrance",
            "mdi:door",
            [dev("Door lock", "lock"), dev("Front door", "door"), dev("Doorbell", "camera", integration="onvif")],
        ),
        area(
            "garage",
            "Garage",
            "mdi:garage",
            [
                coordinator,
                dev("Garage camera", "camera", "unreachable", integration="onvif"),
                dev("Freezer plug", "plug"),
            ],
        ),
    ]
    garden = [
        area(
            "garden",
            "Garden",
            "mdi:flower-outline",
            [
                dev("Mower", "mower", integration="husqvarna_automower"),
                dev("Garden light", "light"),
                dev("Rain sensor", "sensor", battery=71),
            ],
        )
    ]
    nowhere = [
        dev("Phone", "phone", integration="mobile_app", entities=8),
        dev("Plug without a name", "plug", integration="tuya"),
        dev("Tablet", "phone", integration="mobile_app", entities=6),
        dev("Spare sensor", "thermometer", "battery", 7),
        dev("Old bulb", "light", "unreachable"),
        *(dev(f"Sensor {i}", "sensor") for i in range(1, 8)),
    ]
    for d in nowhere:
        d["area_id"] = None
    floors = [
        {"id": "first", "name": "First floor", "level": 1, "icon": None, "areas": up},
        {"id": "ground", "name": "Ground floor", "level": 0, "icon": None, "areas": ground},
    ]
    every = (
        [d for f in floors for a in f["areas"] for d in a["devices"]]
        + [d for a in garden for d in a["devices"]]
        + nowhere
    )
    house = {
        "floors": floors,
        "loose": garden,
        "no_area": nowhere,
        "counts": {
            "floors": 2,
            "areas": 8,
            "devices": len(every),
            "entities": sum(d["entities"] for d in every),
            "hubs": sum(1 for d in every if d["hub"]),
            "unreachable": sum(1 for d in every if d["status"] == "unreachable"),
            "battery": sum(1 for d in every if d["status"] == "battery"),
            "no_area": len(nowhere),
        },
    }
    detail = {
        **{k: plug[k] for k in ("id", "name", "kind", "status", "integration")},
        "area": "Hallway",
        "manufacturer": "Acme",
        "model": "Smart plug",
        "floor": "First floor",
        "entities": 3,
        "battery": None,
        "chain": [{**{k: coordinator[k] for k in ("id", "name", "kind", "status", "integration")}, "area": "Garage"}],
        "used_by": [
            {
                "type": "automation",
                "id": "automation.hallway_night",
                "name": "Hallway at night",
                "path": "/config/automation/edit/1",
                "how": "entity",
            },
            {
                "type": "automation",
                "id": "automation.leave",
                "name": "Leaving home",
                "path": "/config/automation/edit/2",
                "how": "area",
            },
            {"type": "dashboard", "id": "lovelace", "name": "Home", "path": "/lovelace/0", "how": "entity"},
        ],
        "below": [d for d in every if d.get("via") == plug["id"]],
        "depends": 1,
        "impact": [
            {
                "type": "automation",
                "name": "Bedtime",
                "path": "/config/automation/edit/3",
                "devices": [up[0]["devices"][0]["id"]],
                "areas": [],
            },
        ],
        "disabled_by": None,
        "entity_list": [
            {"entity_id": "switch.hallway_plug", "name": "Hallway plug", "state": "on", "unit": None, "since": None},
            {"entity_id": "sensor.hallway_plug_power", "name": "Power", "state": "4.2", "unit": "W", "since": None},
            {
                "entity_id": "sensor.hallway_plug_energy",
                "name": "Energy",
                "state": "12.8",
                "unit": "kWh",
                "since": None,
            },
        ],
    }
    return house, detail


def _battery_source(platform, level, reported):
    return {
        "entity_id": f"sensor.garden_{platform}_battery",
        "platform": platform,
        "level": level,
        "low": level < 20,
        "unavailable": False,
        "old": False,
        "reported": reported,
    }


def mock_state():
    """What system_hub/state answers: every module turned on, with neutral data."""
    system = [
        ("processor_use", "sensor.system_monitor_processor_use", "Processor use", "14", "%"),
        ("memory_use_percent", "sensor.system_monitor_memory_usage", "Memory usage", "47.6", "%"),
        ("swap_use_percent", "sensor.system_monitor_swap_usage", "Swap usage", "3.2", "%"),
        ("processor_temperature", "sensor.system_monitor_processor_temperature", "Processor temperature", "52.0", "°C"),
        ("load_1m", "sensor.system_monitor_load_1m", "Load (1 min)", "0.42", None),
        ("load_5m", "sensor.system_monitor_load_5m", "Load (5 min)", "0.37", None),
        ("load_15m", "sensor.system_monitor_load_15m", "Load (15 min)", "0.31", None),
        ("last_boot", "sensor.system_monitor_last_boot", "Last boot", "2026-11-02T06:12:00+00:00", None),
        ("throughput_network_in", "sensor.system_monitor_network_throughput_in_eth0", "Network in eth0", "1.8", "MB/s"),
        (
            "throughput_network_out",
            "sensor.system_monitor_network_throughput_out_eth0",
            "Network out eth0",
            "0.4",
            "MB/s",
        ),
        # A container bridge: left out of the network figures
        (
            "throughput_network_in",
            "sensor.system_monitor_network_throughput_in_docker0",
            "Network in docker0",
            "9.6",
            "MB/s",
        ),
        ("network_in", "sensor.system_monitor_network_in_eth0", "Network in eth0", "18734.2", "MiB"),
        ("network_out", "sensor.system_monitor_network_out_eth0", "Network out eth0", "4127.9", "MiB"),
        ("ipv4_address", "sensor.system_monitor_ipv4_address_eth0", "IPv4 address eth0", "192.168.1.20", None),
        ("swap_use", "sensor.system_monitor_swap_use", "Swap use", "131", "MiB"),
        ("swap_free", "sensor.system_monitor_swap_free", "Swap free", "3965", "MiB"),
        ("database_size", "sensor.home_assistant_v2_db_size", "home-assistant_v2.db Size", "612.4", "MB"),
        (
            "backup_last_successful_automatic_backup",
            "sensor.backup_last_successful_automatic_backup",
            "Backup Last successful automatic backup",
            "2026-11-10T04:45:00+00:00",
            None,
        ),
        (
            "backup_last_attempted_automatic_backup",
            "sensor.backup_last_attempted_automatic_backup",
            "Backup Last attempted automatic backup",
            "2026-11-10T04:45:00+00:00",
            None,
        ),
        (
            "backup_next_scheduled_automatic_backup",
            "sensor.backup_next_scheduled_automatic_backup",
            "Backup Next scheduled automatic backup",
            "2026-11-11T04:45:00+00:00",
            None,
        ),
        (
            "backup_backup_manager_state",
            "sensor.backup_backup_manager_state",
            "Backup Backup manager state",
            "idle",
            None,
        ),
        ("process", "binary_sensor.system_monitor_process_mosquitto", "System Monitor Process mosquitto", "on", None),
        (
            "process",
            "binary_sensor.system_monitor_process_zigbee2mqtt",
            "System Monitor Process zigbee2mqtt",
            "on",
            None,
        ),
        ("process", "binary_sensor.system_monitor_process_frigate", "System Monitor Process frigate", "off", None),
        # Stopped as allowed in the System settings: grey, no alert
        ("process", "binary_sensor.system_monitor_process_rsync", "System Monitor Process rsync", "off", None),
        ("disk_use_percent", "sensor.system_monitor_disk_usage", "Disk usage /", "38.4", "%"),
        ("disk_use_percent", "sensor.system_monitor_disk_usage_media", "Disk usage /media", "82.7", "%"),
        ("disk_use_percent", "sensor.system_monitor_disk_usage_backup", "Disk usage /backup", "93.1", "%"),
    ]
    containers = []
    for slug, name, kind, state, version, latest, cpu, mem, mem_pct, boot, image in CONTAINERS:
        running = state == "started"
        expected = kind != "addon" or boot == "auto"
        containers.append(
            {
                "slug": slug,
                "name": name,
                "kind": kind,
                "state": state,
                "version": version,
                "version_latest": latest,
                "update_available": version != latest,
                "boot": boot,
                "container": slug if kind == "core" else f"hassio_{slug}" if kind != "addon" else f"app_{slug}",
                "image": f"{image}:{version}",
                "cpu_percent": cpu,
                "memory_usage": mem * 1024 * 1024 if mem else None,
                "memory_limit": 4 * 1024**3,
                "memory_percent": mem_pct,
                "since": "2026-11-10T08:41:00+01:00" if not running else "2026-11-02T06:13:00+01:00",
                "expected": expected,
                "down": expected and not running,
            }
        )
    history = {
        "homeassistant": _history(6, [0, 2, 5, 1, -2, 3, 8, 2]),
        "supervisor": _history(1, [0, 1, 0, 2, 0, 1]),
        "core_mosquitto": _history(1, [0, 0, 1, 0]),
        "a0d7b954_zigbee2mqtt": _history(2, [0, 1, 3, 1, 0, 2]),
    }
    return {
        "loaded": True,
        "entry_id": "system_hub",
        "modules": [
            "containers",
            "database",
            "startup",
            "security",
            "logs",
            "watchdog",
            "marketplace",
            "backups",
            "purge",
            "silent",
            "batteries",
            "git_sync",
            "orphans",
        ],
        "tabs": [
            "status",
            "system",
            "containers",
            "database",
            "startup",
            "security",
            "logs",
            "watchdog",
            "marketplace",
            "backups",
            "purge",
            "silent",
            "batteries",
            "git_sync",
            "orphans",
        ],
        "backups": {"max_age": 3},
        # The Purge module: mcp_backups, purged last night; the Purge tab: what system_hub/purge answers
        "purge": {
            "directories": ["mcp_backups", "exports"],
            "max_age": 30,
            "last_run": (datetime.fromisoformat(NOW) - timedelta(hours=6)).isoformat(),
            "last_files": 24,
            "last_bytes": 1_843_200,
            "last_errors": 0,
            "running": False,
        },
        "purge_info": mock_purge(),
        "purge_browse": mock_purge_browse(),
        "database": {"max_size": 2},
        "security": {"notify": True, "notify_services": [], "token_unused_days": 90, "ignored_ips": []},
        # The Security tab: what system_hub/security answers
        "security_info": {**mock_security(), "certificates": mock_certificates(), "certificate_days": 30},
        # 3.21.0: the Startup tab, the disk forecast, the broken references, the firmware, the breaking changes
        "startup": mock_startup(),
        "maintenance": {"active": False},
        "forecast": mock_forecast()["disks"][0],
        "forecast_info": mock_forecast(),
        "references_info": mock_references(),
        "repair_preview": mock_repair_preview(),
        "firmware_info": mock_firmware(),
        "esphome_info": mock_esphome(),
        "report_info": mock_report(),
        "notifications_info": mock_notifications(),
        "breaking_info": mock_breaking(),
        # Devices → House: what system_hub/house and system_hub/house_device answer
        "house": True,
        "house_info": mock_house()[0],
        "house_device": mock_house()[1],
        # Reliability → Outages and a device's History: what system_hub/outages and system_hub/device_history answer
        "outages": True,
        "outages_info": mock_outages(),
        "device_history": mock_device_history(),
        # Security → Accounts → Access review: what system_hub/access_review answers
        "access_review": {
            "items": [
                {
                    "kind": "new_ip",
                    "level": "bad",
                    "user": "Alex",
                    "user_id": "u1",
                    "ip": "203.0.113.24",
                    "token_id": "t9",
                    "client": "Grafana",
                    "last_used": 1794297300,
                },
                {
                    "kind": "exposed",
                    "level": "warn",
                    "count": 86,
                    "by_assistant": {"conversation": 86},
                    "sensitive": ["lock.front_door"],
                },
                {"kind": "reauth", "level": "info", "name": "Weather station", "domain": "netatmo"},
            ],
            "effects": {"t9": {"kind": "token", "name": "Grafana", "user": "Alex", "last_used": 1794297300}},
            "first": False,
        },
        # Settings → YAML: what system_hub/options_yaml answers
        "options_yaml": {
            "hidden": "<hidden>",
            # The same, as data: the settings cards beside the tabs
            "options": {
                "watchdog": {
                    "grace_period": 300,
                    "max_reloads": 5,
                    "pause_entity": "input_boolean.works",
                    "notify_services": ["notify.mobile_app_phone"],
                },
                "logs": {"error_threshold": 10, "ignored_messages": ["recorder.core · Setup of platform"]},
                "containers": {"scan_interval": 60, "notify_services": ["notify.mobile_app_phone"]},
                "database": {"max_size": 2000},
                "backups": {"max_age": 3},
                "startup": {"slower_seconds": 1, "slower_percent": 30},
            },
            # system_hub.yaml in the configuration folder: the editor shows that file, its comments kept
            "file": {"name": "system_hub.yaml", "mtime": 0, "included": [], "invalid": None},
            "yaml": (
                "# System Hub configuration, kept in sync with the System Hub panel\n"
                "modules:\n- containers\n- database\n- security\n- logs\n- watchdog\n- marketplace\n- backups\n"
                "- purge\n- batteries\n- orphans\nwatchdog:\n  grace_minutes: 15\n  max_reloads: 5\n"
                "  pause_entity: input_boolean.works\n  notify:\n  - notify.mobile_app_phone\nbatteries:\n"
                "  threshold: 20\nlogs:\n  threshold: 10\ngit_sync:\n  repo_path: /config\n  branch: main\n"
                "  github_token: !secret github_token\n"
            ),
        },
        # House → a device → Troubleshoot: what system_hub/troubleshoot answers, a Zigbee plug: a refresh, no reload of the
        # whole network, the last refresh that brought it back
        "troubleshoot": {
            "steps": [{"id": "refresh", "kind": "check"}],
            "reload_shared": 11,
            "down": 0,
            "total": 3,
            "history": [
                {
                    "at": "2026-12-19T09:12:00+00:00",
                    "step": "refresh",
                    "result": "recovered",
                    "before": 3,
                    "after": 0,
                    "total": 3,
                }
            ],
        },
        # The Database tab: what system_hub/database answers
        "database_info": mock_database(),
        # Its Advised configuration: what system_hub/database_advice answers
        "database_advice": mock_database_advice(),
        "logs": {
            "error_threshold": 10,
            "ignored_messages": ["homeassistant.components.recorder.core|Setup of platform"],
        },
        # The Logs tab: what system_log/list answers
        "system_log": mock_system_log(),
        # Its Debug sessions: what system_hub/debug_sessions answers, ZHA in debug, an ESPHome session ended
        "debug_sessions": {
            "max_minutes": 120,
            "running": [
                {
                    "domain": "zha",
                    "loggers": ["bellows", "homeassistant.components.zha", "zigpy"],
                    "started": "2026-12-19T09:40:00+00:00",
                    "ends": "2026-12-19T09:55:00+00:00",
                    "ended": None,
                    "reason": None,
                    "lines": 1842,
                    "dropped": False,
                    "restored": {},
                }
            ],
            "done": [
                {
                    "domain": "esphome",
                    "loggers": ["aioesphomeapi", "homeassistant.components.esphome"],
                    "started": "2026-12-19T08:10:00+00:00",
                    "ends": "2026-12-19T08:40:00+00:00",
                    "ended": "2026-12-19T08:40:00+00:00",
                    "reason": "time_up",
                    "lines": 6310,
                    "dropped": False,
                    "restored": {"aioesphomeapi": "NOTSET", "homeassistant.components.esphome": "NOTSET"},
                }
            ],
        },
        # The Silent devices tab: two silent devices, two weak signals
        "silent": mock_silent(),
        # Its Zigbee network: a ZHA device in the registry offers the view, zha/devices gives the mesh;
        # and its Matter network: the Matter devices in the registry, what matter/node_diagnostics answers
        # and its Z-Wave network: zwave_js/network_status, then each node's statistics (their subscription's first message)
        "device_registry": [
            {"id": "d1", "identifiers": [["zha", "r4e0"]]},
            *mock_matter()[0],
            *mock_zwave()[0],
            *mock_bluetooth()[0],
        ],
        # and its Bluetooth network: what system_hub/silent_bluetooth answers
        "bluetooth_info": mock_bluetooth()[1],
        "zwave_status": mock_zwave()[1],
        "zwave_stats": mock_zwave()[2],
        "matter_diagnostics": mock_matter()[1],
        "zha_devices": mock_zha(),
        # The Orphans tab: the counts with the state, the whole list from its own command
        **dict(zip(("orphans", "orphans_list"), mock_orphans(), strict=True)),
        "git_sync_configured": True,
        # The Backups tab: what Home Assistant's backup/info and backup/agents/info answer
        "backup_info": mock_backup_info(),
        "backup_agents": {
            "agents": [
                {"agent_id": "backup.local", "name": "Local"},
                {"agent_id": "hassio.nas", "name": "NAS"},
                {"agent_id": "cloud.cloud", "name": "Home Assistant Cloud"},
            ]
        },
        # The Updates tab: Home Assistant, an add-on and a device before the Marketplace
        "system_updates": {
            "available": [
                {
                    "entity_id": "update.home_assistant_core_update",
                    "kind": "core",
                    "title": "Home Assistant Core",
                    "installed": "2026.10.4",
                    "latest": "2026.11.1",
                    "release_url": "https://www.home-assistant.io/latest-release-notes/",
                    "release_summary": "The Marketplace, faster dashboards and new integrations.",
                    "picture": None,
                    "installing": False,
                    "backup": True,
                },
                {
                    "entity_id": "update.mosquitto_broker_update",
                    "kind": "addon",
                    "title": "Mosquitto broker",
                    "installed": "6.5.1",
                    "latest": "6.5.2",
                    "release_url": None,
                    "release_summary": "Updates the broker to Mosquitto 2.0.22.",
                    "picture": None,
                    "installing": False,
                    "backup": True,
                },
                {
                    "entity_id": "update.garage_plug_firmware",
                    "kind": "device",
                    "title": "Garage plug",
                    "installed": "1.0.21",
                    "latest": "1.0.24",
                    "release_url": None,
                    "release_summary": None,
                    "picture": None,
                    "installing": False,
                    "backup": False,
                },
            ],
            "up_to_date": {"system": 1, "addon": 10, "device": 23},
        },
        # and the updates ignored for good, under them
        "ignored_updates": [
            {
                "entity_id": "update.photo_database_container",
                "title": "Photo database",
                "installed": "16.4",
                "latest": "18.1",
                "kind": "device",
                "auto_update": False,
            },
        ],
        "updates": [
            {
                "key": "core",
                "entity_id": "update.home_assistant_core_update",
                "state": "on",
                "installed": "2026.10.4",
                "latest": "2026.11.1",
            },
            {
                "key": "os",
                "entity_id": "update.home_assistant_operating_system_update",
                "state": "off",
                "installed": "16.3",
                "latest": "16.3",
            },
        ],
        "thresholds": {"cpu": [70, 90], "ram": [70, 90], "disk": [80, 90], "temperature": [70, 85], "swap": [50, 80]},
        "system": [
            {"key": key, "entity_id": entity, "name": name, "state": state, "unit": unit}
            | ({"stoppable": True} if entity == "binary_sensor.system_monitor_process_rsync" else {})
            for key, entity, name, state, unit in system
        ],
        "containers": {
            "last_update": "2026-11-10T08:59:30+01:00",
            "error": None,
            "containers": containers,
            "history": history,
        },
        "watchdog": {
            "running": False,
            "paused": False,
            "last_check": "2026-11-10T08:55:00+01:00",
            "reloads": 4,
            "max_reloads": 5,
            "unavailable": [
                {
                    "domain": "tuya",
                    "title": "Living room plugs",
                    "entry_id": "e1",
                    "since": "2026-11-10T08:30:00+01:00",
                    "reloads": 2,
                    "gave_up": False,
                },
                {
                    "domain": "ipp",
                    "title": "Office printer",
                    "entry_id": "e2",
                    "since": "2026-11-09T18:05:00+01:00",
                    "reloads": 5,
                    "gave_up": True,
                },
            ],
            "power_cycles": [
                {
                    "device_id": "d1",
                    "device_name": "Internet box",
                    "area": "Office",
                    "switch": "switch.router_plug",
                    "switch_name": "Router plug",
                    "switch_state": "on",
                    "delay": 10,
                    "off_time": 15,
                    "unavailable": False,
                    "count": 0,
                    "gave_up": False,
                },
                {
                    "device_id": "d2",
                    "device_name": "Zigbee hub",
                    "area": "Hallway",
                    "switch": "switch.hub_plug",
                    "switch_name": "Hub plug",
                    "switch_state": "on",
                    "delay": 20,
                    "off_time": 10,
                    "unavailable": True,
                    "count": 1,
                    "gave_up": False,
                },
                {
                    "device_id": "d3",
                    "device_name": "Garden camera",
                    "area": "Garden",
                    "switch": "switch.garden_plug",
                    "switch_name": "Garden plug",
                    "switch_state": "off",
                    "delay": 30,
                    "off_time": 30,
                    "unavailable": True,
                    "count": 0,
                    "gave_up": False,
                },
            ],
            # What the last check decided and why (4.21.0): a line under each row
            "decisions": [
                {
                    "kind": "integration",
                    "id": "e1",
                    "title": "Living room plugs",
                    "decision": "waiting",
                    "reason": "backoff",
                    "until": "2026-11-10T09:20:00+01:00",
                },
                {
                    "kind": "integration",
                    "id": "e2",
                    "title": "Office printer",
                    "decision": "held",
                    "reason": "gave_up",
                    "until": None,
                },
                {
                    "kind": "device",
                    "id": "d2",
                    "title": "Zigbee hub",
                    "decision": "waiting",
                    "reason": "threshold",
                    "until": None,
                },
            ],
            "history": [
                {"kind": "reloaded", "at": "2026-11-10T08:50:00+01:00", "domain": "tuya", "title": "Living room plugs"},
                {"kind": "gave_up", "at": "2026-11-09T19:30:00+01:00", "domain": "ipp", "title": "Office printer"},
                {"kind": "power_cycled", "at": "2026-11-09T07:12:00+01:00", "domain": "zha", "title": "Garage hub"},
                {"kind": "reloaded", "at": "2026-11-08T22:04:00+01:00", "domain": "met", "title": "Weather"},
            ],
        },
        "loaded_versions": {
            "versions": [
                {
                    "entity_id": "update.energy_hub_update",
                    "name": "Energy Hub",
                    "kind": "integration",
                    "integration": "energy_hub",
                    "available": "2.4.0",
                    "installed": "2.4.0",
                    "loaded": "2.3.1",
                    "restart": True,
                },
                {
                    "entity_id": "update.mushroom_update",
                    "name": "Mushroom",
                    "kind": "plugin",
                    "available": "v5.0.0",
                    "installed": "v5.0.0",
                    "urls": ["/local/community/mushroom/mushroom.js?tag=500"],
                },
                {
                    "entity_id": "update.bubble_card_update",
                    "name": "Bubble Card",
                    "kind": "plugin",
                    "available": "v3.0.5",
                    "installed": "v3.0.4",
                    "urls": ["/local/community/bubble-card/bubble-card.js?tag=304"],
                },
            ]
        },
        "marketplace": {
            "state": "idle",
            "done": 42,
            "total": 42,
            "updates": 4,
            "pending": ["Mushroom", "Bubble Card", "Auto-entities", "Weather Plus Card"],
            "list": [
                {
                    "entity_id": "update.auto_entities_update",
                    "title": "auto-entities",
                    "installed": "v1.13.0",
                    "latest": "v1.14.1",
                    "release_url": "https://github.com/thomasloven/lovelace-auto-entities/releases",
                    "release_summary": "Sorting by attribute, a fix for nested cards and faster updates.",
                    "picture": None,
                    "installing": False,
                    "category": "plugin",
                },
                {
                    "entity_id": "update.bubble_card_update",
                    "title": "Bubble Card",
                    "installed": "v3.0.4",
                    "latest": "v3.0.5",
                    "release_url": "https://github.com/Clooos/Bubble-Card/releases",
                    "release_summary": "Fixes the pop-up hash on iOS and the slider in the dark theme.",
                    "picture": None,
                    "installing": False,
                    "category": "plugin",
                },
                {
                    "entity_id": "update.mushroom_update",
                    "title": "Mushroom",
                    "installed": "v4.4.0",
                    "latest": "v5.0.0",
                    "release_url": "https://github.com/piitaya/lovelace-mushroom/releases",
                    "release_summary": "Breaking: a new card editor; some YAML options are renamed.",
                    "picture": None,
                    "installing": False,
                    "category": "plugin",
                },
                {
                    "entity_id": "update.weather_plus_card_update",
                    "title": "Weather Plus Card",
                    "installed": "v2.4.0",
                    "latest": "v2.4.1",
                    "release_url": "https://github.com/juju35/ha-weather-card/releases/tag/v2.4.1",
                    "release_summary": "Smoother rain at night and a fix for the pollen levels.",
                    "picture": None,
                    "installing": False,
                    "category": "plugin",
                },
            ],
            "failed": ["someone/abandoned-card"],
            "github_connected": True,
            "rate_limit_remaining": 4812,
            "error": None,
            "installing": [],
            "installing_updates": False,
            "last_check": "2026-11-10T06:00:00+01:00",
            "next_due": "2026-11-10T12:00:00+01:00",
            "scan_interval": 6,
        },
        "batteries": {
            "threshold": 20,
            "low": 3,
            "unavailable": 1,
            "last_notification": "2026-11-09T19:00:00+01:00",
            "spares": {
                "CR2032": {"stock": 0, "needed": 1, "short": 1},
                "AAA": {"stock": 6, "needed": 2, "short": 0},
            },
            "batteries": [
                {
                    "entity_id": f"sensor.battery_{i}",
                    "name": name,
                    "area": area,
                    "level": level,
                    "icon": f"mdi:{icon}",
                    "low": low,
                    "alert": low or unavailable,
                    "unavailable": unavailable,
                    "battery_type": kind,
                    "drain_per_day": drain,
                    "days_left": int((level - 20) / drain) if drain and level else None,
                    "replace_by": replace_by,
                    # One battery read by two integrations
                    **(
                        {
                            "disagree": True,
                            "sources": [
                                _battery_source("onvif", 14, "2026-11-10T08:57:00+01:00"),
                                _battery_source("ezviz", 61, "2026-11-10T08:20:00+01:00"),
                            ],
                        }
                        if name == "Garden camera"
                        else {}
                    ),
                }
                for i, (name, area, level, icon, low, unavailable, kind, drain, replace_by) in enumerate(
                    [
                        ("Front door", "Entrance", 8, "battery-10", True, False, "CR2032", None, None),
                        ("Garden camera", "Garden", 14, "battery-10", True, False, None, None, None),
                        ("Kitchen leak sensor", "Kitchen", 17, "battery-20", True, False, "CR2450", None, None),
                        (
                            "Smoke detector",
                            "Hallway",
                            None,
                            "battery-alert-variant-outline",
                            False,
                            True,
                            "9V",
                            None,
                            None,
                        ),
                        (
                            "Kitchen remote",
                            "Kitchen",
                            31,
                            "battery-30",
                            False,
                            False,
                            "2× AAA",
                            0.45,
                            "2026-12-04T00:00:00+01:00",
                        ),
                        (
                            "Thermostat",
                            "Living room",
                            54,
                            "battery-50",
                            False,
                            False,
                            "2× AA",
                            0.6,
                            "2027-01-05T00:00:00+01:00",
                        ),
                        (
                            "Window sensor",
                            "Bedroom",
                            71,
                            "battery-70",
                            False,
                            False,
                            "CR2032",
                            0.3,
                            "2027-04-28T00:00:00+01:00",
                        ),
                        ("Motion sensor", "Garage", 93, "battery-90", False, False, "CR123A", None, None),
                    ]
                )
            ],
        },
        "git_sync_diff": {
            "additions": 9,
            "deletions": 2,
            "more_files": 0,
            "files": [
                {
                    "path": "automations.yaml",
                    "status": "modified",
                    "old_path": None,
                    "binary": False,
                    "additions": 7,
                    "deletions": 2,
                    "truncated": 0,
                    "hunks": [
                        {
                            "header": "@@ -12,9 +12,14 @@",
                            "lines": [
                                {"kind": "context", "old": 12, "new": 12, "text": "- id: garage_lights"},
                                {"kind": "context", "old": 13, "new": 13, "text": "  alias: Garage lights"},
                                {"kind": "del", "old": 14, "new": None, "text": "  triggers:"},
                                {"kind": "del", "old": 15, "new": None, "text": "    - trigger: state"},
                                {"kind": "add", "old": None, "new": 14, "text": "  triggers:"},
                                {"kind": "add", "old": None, "new": 15, "text": "    - trigger: state"},
                                {
                                    "kind": "add",
                                    "old": None,
                                    "new": 16,
                                    "text": "      entity_id: binary_sensor.garage_door",
                                },
                                {"kind": "add", "old": None, "new": 17, "text": '      to: "on"'},
                                {"kind": "context", "old": 16, "new": 18, "text": "  actions:"},
                                {"kind": "add", "old": None, "new": 19, "text": "    - action: light.turn_on"},
                                {"kind": "add", "old": None, "new": 20, "text": "      target: { area_id: garage }"},
                                {"kind": "add", "old": None, "new": 21, "text": "      data: { brightness_pct: 80 }"},
                                {"kind": "context", "old": 17, "new": 22, "text": "  mode: single"},
                            ],
                        }
                    ],
                },
                {
                    "path": "dashboards/home.yaml",
                    "status": "added",
                    "old_path": None,
                    "binary": False,
                    "additions": 2,
                    "deletions": 0,
                    "truncated": 0,
                    "hunks": [],
                },
                {
                    "path": "scripts.yaml",
                    "status": "mode",
                    "old_path": None,
                    "binary": False,
                    "additions": 0,
                    "deletions": 0,
                    "truncated": 0,
                    "hunks": [],
                },
            ],
        },
        "git_sync": {
            "available": True,
            "status": "dirty",
            "branch": "main",
            "ahead": 1,
            "behind": 0,
            "files": ["automations.yaml", "dashboards/home.yaml", "scripts.yaml"],
            "changed": 3,
            "remote_url": "git@github.com:example/home-assistant-config.git",
            "last_error": None,
            "last_commit": {"message": "Add the garage lights automation", "sha": "4f2c9a1", "timestamp": 1794293400},
            "last_push": "2026-11-09T21:30:00+01:00",
            "last_export": "2026-11-09T21:29:00+01:00",
            "ai_task": True,
        },
    }


# Mounts the panel as Home Assistant does: its strings come from loadBackendTranslation, its data from callWS.
MOUNT = """([state, strings, tab, narrow, view, forms, dark]) => {
    const localize = (key, vars) => {
        let text = strings[key];
        if (text === undefined) return "";
        for (const [k, v] of Object.entries(vars || {})) text = text.replaceAll(`{${k}}`, String(v));
        return text;
    };
    // Recorded values of the System Monitor sensors: a gentle wave around their value now, the same at every run.
    const seeded = (id) => {
        let seed = [...id].reduce((n, c) => (n * 31 + c.charCodeAt(0)) % 2147483647, 7);
        return () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    };
    const wave = (id, from, step, count) => {
        const sensor = state.system.find((s) => s.entity_id === id);
        const base = Number(sensor?.state) || 0;
        const amp = /processor_use|throughput/.test(id) ? 0.6 : /temperature/.test(id) ? 0.12 : /disk/.test(id) ? 0.01 : 0.06;
        const rnd = seeded(id);
        let v = base;
        return Array.from({ length: count }, (_, i) => {
            v += (rnd() - 0.5) * base * amp;
            v = Math.max(0, v * 0.9 + base * 0.1 + (i % 37 === 20 ? base * amp * 2 : 0));
            return [from + i * step, Math.round(v * 100) / 100];
        });
    };
    const history = (msg) => {
        const from = Date.parse(msg.start_time);
        const count = Math.round((Date.now() - from) / 300000);
        return Object.fromEntries(msg.entity_ids.map((id) => [id, wave(id, from, 300000, count).map(([t, v]) => ({ s: String(v), lu: t / 1000 }))]));
    };
    const statistics = (msg) => {
        const from = Date.parse(msg.start_time);
        // The database size sensor: a month of daily means, growing from 1.52 to 1.78 GiB
        if (msg.period === "day") {
            return Object.fromEntries(msg.statistic_ids.map((id) => [id, Array.from({ length: 30 }, (_, i) => ({
                start: from + i * 86400000,
                mean: Math.round((1.52 + (0.26 * i) / 29 + 0.012 * Math.sin(i)) * 1024 ** 3),
            }))]));
        }
        return Object.fromEntries(msg.statistic_ids.map((id) => [id, wave(id, from, 3600000, 168).map(([t, v]) => ({ start: t, mean: v }))]));
    };
    const el = document.createElement("system-hub-panel");
    el.panel = { url_path: "system-hub", config: {} };
    el.narrow = narrow;
    el.route = { path: `/${tab}` };
    const light = (name) => ({ state: "on", attributes: { friendly_name: name } });
    const house = state.house_info.floors.flatMap((f) => f.areas).concat(state.house_info.loose).flatMap((a) => a.devices);
    const said = { cover: "open", thermostat: "20.5 °C", thermometer: "21.3 °C", motion: "clear", tv: "playing", speaker: "idle", camera: "recording",
                   leak: "dry", smoke: "clear", lock: "locked", door: "closed", mower: "docked", sensor: "0 mm", light: "on", plug: "on" };
    el.hass = {
        // The Fix dialog lists the lights that can take the gone one's place
        ...(view === "fix" ? { states: {
            "light.living_room_ceiling": light("Living room ceiling"),
            "light.living_room_floor_lamp": light("Living room floor lamp"),
            "light.kitchen": light("Kitchen"),
        } } : {}),
        // The House tab: what each device's main entity says, in its room's window
        ...(tab === "house" ? {
            states: Object.fromEntries(house.map((d) => [d.entity, { entity_id: d.entity, state: said[d.kind] || "on", attributes: {} }])),
            formatEntityState: (s) => s.state[0].toUpperCase() + s.state.slice(1),
        } : {}),
        language: "en",
        locale: { language: "en" },
        user: { is_admin: true },
        // The System tab's shortcuts (#144): the File editor, the Marketplace and Home Assistant's Settings show
        panels: { core_configurator: {}, marketplace: {}, config: {}, "developer-tools": {} },
        // The illustrated headers draw their night picture in Home Assistant's dark mode
        themes: { darkMode: dark },
        // ZHA loaded: the Silent devices tab's Zigbee view reads its mesh from zha/devices
        config: { components: ["zha", "matter", "zwave_js", "bluetooth", "esphome", ...(tab === "backups" ? ["hassio"] : [])] },
        connection: {
            subscribeMessage: async (cb, msg) => {
                if (msg.type === "zwave_js/subscribe_node_statistics") setTimeout(() => cb(state.zwave_stats[msg.device_id] || {}), 0);
                return () => {};
            },
        },
        localize,
        loadBackendTranslation: async () => localize,
        areas: {
            entrance: { name: "Entrance", icon: "mdi:door" },
            kitchen: { name: "Kitchen", icon: "mdi:fridge-outline" },
            hallway: { name: "Hallway", icon: "mdi:coat-rack" },
            living_room: { name: "Living room", icon: "mdi:sofa-outline" },
            bedroom: { name: "Bedroom", icon: "mdi:bed-outline" },
            garage: { name: "Garage", icon: "mdi:garage" },
        },
        callService: async () => {},
        // The options flow the Settings tab drives: its menu, then the form of the step asked for
        callApi: async (method, path, body) => (method === "DELETE" ? {} : body?.next_step_id ? forms[body.next_step_id] : {}),
        callWS: async (msg) =>
            msg.type === "system_hub/options_flow"
                ? { type: "menu", flow_id: "screenshots", menu_options: ["modules", ...Object.keys(forms)] }
                : msg.type === "system_hub/state"
                ? state
                : msg.type === "system_hub/orphans"
                  ? state.orphans_list
                  : msg.type === "system_hub/security"
                  ? state.security_info
                  : msg.type === "system_hub/database"
                  ? state.database_info
                  : msg.type === "system_hub/database_advice"
                  ? state.database_advice
                  : msg.type === "system_hub/purge"
                  ? state.purge_info
                  : msg.type === "system_hub/forecast"
                  ? state.forecast_info
                  : msg.type === "system_hub/references"
                  ? state.references_info
                  : msg.type === "system_hub/repair_preview"
                  ? state.repair_preview
                  : msg.type === "system_hub/firmware"
                  ? state.firmware_info
                  : msg.type === "system_hub/esphome"
                  ? state.esphome_info
                  : msg.type === "system_hub/report"
                  ? state.report_info
                  : msg.type === "system_hub/notifications"
                  ? state.notifications_info
                  : msg.type === "system_hub/options_yaml"
                  ? state.options_yaml
                  : msg.type === "system_hub/access_review"
                  ? state.access_review
                  : msg.type === "system_hub/breaking_changes"
                  ? state.breaking_info
                  : msg.type === "system_hub/house"
                  ? state.house_info
                  : msg.type === "system_hub/house_device"
                  ? state.house_device
                  : msg.type === "system_hub/outages"
                  ? state.outages_info
                  : msg.type === "system_hub/device_history"
                  ? state.device_history
                  : msg.type === "system_hub/troubleshoot"
                  ? state.troubleshoot
                  : msg.type === "system_hub/purge_browse"
                  ? {
                      path: msg.path || "",
                      entries: state.purge_browse[msg.path || ""] || [],
                      current: msg.path ? { files: 66, size: 4_980_000, old_files: 11, truncated: false } : null,
                    }
                  : msg.type === "system_hub/loaded_versions"
                  ? state.loaded_versions
                  : msg.type === "system_log/list"
                  ? state.system_log
                  : msg.type === "system_hub/debug_sessions"
                  ? state.debug_sessions
                  : msg.type === "config/device_registry/list"
                  ? state.device_registry
                  : msg.type === "zha/devices"
                  ? state.zha_devices
                  : msg.type === "matter/node_diagnostics"
                  ? state.matter_diagnostics[msg.device_id]
                  : msg.type === "zwave_js/network_status"
                  ? state.zwave_status
                  : msg.type === "system_hub/silent_bluetooth"
                  ? state.bluetooth_info
                  : msg.type === "backup/info"
                  ? state.backup_info
                  : msg.type === "supervisor/api"
                  ? { addons: [{ slug: "core_mosquitto" }, { slug: "zigbee2mqtt" }] }
                  : msg.type === "backup/agents/info"
                  ? state.backup_agents
                  : msg.service === "git_sync_get_diff"
                  ? { response: state.git_sync_diff }
                  : msg.type === "history/history_during_period"
                    ? history(msg)
                    : msg.type === "recorder/statistics_during_period"
                      ? statistics(msg)
                      : {},
    };
    if (view && tab === "silent") el._slView = view;
    // The Settings tab on one of its views (notifications, report, display)
    if (view && tab === "settings") el._setView = view;
    // Settings → Display: a room whose illustration was picked, and the window to pick it
    if (tab === "settings" && view === "display") state = { ...state, house_rooms: { bedroom: "guest" } };
    // The House tab: the plan with the hallway plug picked, or the list
    if (tab === "house") {
        el._hsView = ["list", "inventory", "connections", "dependencies"].includes(view) ? view : "plan";
        if (view === "dependencies" || view === "comparison") {
            const meter = "entity:sensor.office_power";
            el._hsView = "dependencies";
            if (view === "comparison") {
                el._hsSelection = ["entity:automation.alert", "dashboard:home/views[0].cards[2]"];
                el._draft.hs_dep_q = "office";
            } else {
                el._hsTrail = [{ id: meter }];
            }
            el._in = { ...el._in, hsDeps: { at: Date.now(), data: {
                nodes: {
                    [meter]: { kind: "entity", name: "Office power" },
                    "area:office": { kind: "area", name: "Office", path: "/config/areas/area/office" },
                    "device:desk": { kind: "device", name: "Desk plug", path: "/config/devices/device/desk" },
                    "integration:meter": { kind: "integration", name: "Energy monitor · MQTT", path: "/config/integrations/integration/mqtt" },
                    "entity:automation.alert": { kind: "automation", name: "High power alert", path: "/config/automation/edit/1" },
                    "entity:binary_sensor.office_active": { kind: "helper", name: "Office active" },
                    "dashboard:home/views[0].cards[2]": { kind: "dashboard", name: "Energy", path: "/home/0" },
                    "entity:script.office": { kind: "script", name: "Check the office", path: "/config/script/edit/office" },
                },
                links: [
                    ...["area:office", "device:desk", "integration:meter"].map(id => [id, meter, "registered"]),
                    ...["entity:automation.alert", "entity:binary_sensor.office_active", "dashboard:home/views[0].cards[2]"].map(id => [meter, id, "direct"]),
                    ["area:office", "entity:script.office", "direct"],
                    ["entity:binary_sensor.office_active", "entity:automation.alert", "direct"],
                ],
            } } };
        }
        if (view === "room") el._hsOpen = "living_room";
        if (view === "device") el._hsPick = state.house_device.id;
        if (view === "connections") {
            const [bedroom, office] = state.house_info.floors[0].areas;
            const thermostat = bedroom.devices[3];
            const outlet = office.devices[1];
            for (const device of [thermostat, outlet]) {
                device.protocols = ["Matter"];
                device.integration = "matter";
            }
            el._slMap = { matter: { nodes: [], at: Date.now(), topology: {
                transports: new Map([[thermostat.id, "Thread"], [outlet.id, "Thread"]]),
                peers: new Map([[thermostat.id, new Map([[outlet.id, { rssi: -65, lqi: 3 }]])]]),
                wifi: new Map(),
            } } };
        }
    }
    // The Outages tab with the outage still going on unfolded
    if (tab === "outages") el._ouPick = state.outages_info.incidents[0].id;
    // The Cleanup tab on its broken references; the Fix dialog of the first one open
    if (view && tab === "orphans") el._rfView = view === "fix" || view === "hidden" ? "refs" : view;
    if (view === "hidden") el._lcView = "hidden";
    if (view === "fix") {
        el._fx = { kind: "automation", item: "automation.living_room_at_sunset", type: "entity", old: "light.living_room_old",
                   new: "light.living_room_ceiling", mode: "replace", everywhere: false, preview: state.repair_preview };
    }
    // The Bluetooth view with who hears whom unfolded under the map
    if (view === "bluetooth") el._slTreeOpen = true;
    // The ESPHome view with the details of a node unfolded
    else if (view === "esphome") el._esPick = "es5";
    else if (view) el._battView = view;
    // The sensors of the grouped battery unfolded
    else if (tab === "batteries") el._battOpen = "sensor.battery_1";
    document.getElementById("root").appendChild(el);
}"""

# The settings forms, as the options flow sends them (kept up to date by tests/test_screenshot_forms.py)
FORMS = json.loads((ROOT / "scripts/screenshot-forms.json").read_text(encoding="utf-8"))

# Settings tab: a module's settings opened in place on one of its steps; the box of its row and its form.
OPEN_FORM = """async ([module, step]) => {
    const panel = document.querySelector("system-hub-panel");
    await panel._cfgOpen(module, step);
    await new Promise((r) => setTimeout(r, 300));
    const row = panel.shadowRoot.querySelector(`[data-row-tab="${module}"]`);
    const top = row.getBoundingClientRect();
    const bottom = row.nextElementSibling.getBoundingClientRect();
    const card = row.closest("ha-card").getBoundingClientRect();
    return { x: card.x, y: top.y + scrollY, width: card.width, height: bottom.bottom - top.y + 8 };
}"""

# Settings tab: the weekly report's section, once read
REPORT_CLIP = """async () => {
    const root = document.querySelector("system-hub-panel").shadowRoot;
    for (let i = 0; i < 20 && !root.querySelector(".rpcard .rpgrid"); i++) await new Promise((r) => setTimeout(r, 100));
    const box = root.querySelector(".rpcard").getBoundingClientRect();
    return { x: box.x, y: box.y + scrollY, width: box.width, height: box.height };
}"""

# Orphans tab: two entities ticked, then Remove asks first (one of them is still used).
ORPHANS_CONFIRM = """async () => {
    const root = document.querySelector("system-hub-panel").shadowRoot;
    for (const id of ["light.porch", "sensor.porch_light_power"]) root.querySelector(`[data-orph-sel="${id}"]`).click();
    root.querySelector('[data-action="orph_confirm"][data-act="remove"]').click();
}"""

# A status card on its own, next to the panel (hidden): the panel's hass, as a dashboard gives it.
CARD_MOUNT = """async ([type, dark, zoom]) => {
    const panel = document.querySelector("system-hub-panel");
    // The sun up in both themes: the dark shots get the night picture from Home Assistant's dark mode alone.
    const hass = {
        ...panel._hass,
        panels: { "system-hub": { config: { _panel_custom: { module_url: "" } } } },
        themes: { darkMode: dark },
        states: { ...panel._hass.states, "sun.sun": { entity_id: "sun.sun", state: "above_horizon", attributes: {} } },
    };
    panel.style.display = "none";
    const card = document.createElement(type);
    card.id = "card";
    card.style.cssText = "display:block;width:" + (type.includes("mini") ? 420 : 520) + "px;padding:16px";
    card.setConfig({ type: "custom:" + type });
    document.querySelector("#root").appendChild(card);
    card.hass = hass;
    await card._read();
    // The mini card's detail view: its expand button clicked
    // (a pointer click, detail 1: no keyboard focus ring on it)
    if (zoom) card.shadowRoot.querySelector(".zoom").dispatchEvent(new MouseEvent("click", { bubbles: true, composed: true, detail: 1 }));
}"""

# Unfolds the first device of the Database tab.
OPEN_DEVICE = (
    """() => document.querySelector("system-hub-panel").shadowRoot.querySelector('[data-action="db_open"]')?.click()"""
)

# Opens the folder picker from the Purge tab.
OPEN_PICKER = (
    """() => document.querySelector("system-hub-panel").shadowRoot.querySelector('[data-action="pk_open"]').click()"""
)

# Opens the diff viewer from the Git Sync tab.
OPEN_DIFF = """() => document.querySelector("system-hub-panel").shadowRoot.querySelector('[data-action="git_sync_diff"]').click()"""

# The tabs drawn one by one (panel-<tab>, header-<tab>): since 3.21.0 panel-startup and header-startup too, and
# config-report for the weekly report's settings (scripts/check_screenshots.py reads these names before they exist)
TABS = [
    "status",
    "system",
    "containers",
    "database",
    "security",
    "security_accounts",
    "security_system",
    "security_outbound",
    "logs",
    "watchdog",
    "marketplace",
    "backups",
    "purge",
    "silent",
    "batteries",
    "git_sync",
    "orphans",
    "startup",
    "settings",
]
# The tabs whose header is recorded besides those of TABS (named in full for scripts/check_screenshots.py)
SCENE_TABS = {
    "system_host": "header-system-host",
    "outages": "header-outages",
    "configuration": "header-configuration",
    "house": "header-house",
    "yaml": "header-yaml",
}
SHOTS = [
    *(
        {"file": f"panel-{tab.replace('_', '-')}{suffix}", "theme": theme, "tab": tab}
        for tab in TABS
        for theme, suffix in (("light", ""), ("dark", "-dark"))
        if tab != "status"
    ),
    *(
        {"file": f"panel-batteries-{view}{suffix}", "theme": theme, "tab": "batteries", "view": view}
        for view in ("room", "type", "forecast")
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    # The Silent devices tab on its Zigbee and Matter networks: the map beside the tree
    {"file": "panel-silent-zigbee", "theme": "light", "tab": "silent", "view": "zigbee"},
    {"file": "panel-silent-zigbee-dark", "theme": "dark", "tab": "silent", "view": "zigbee"},
    {"file": "panel-silent-matter", "theme": "light", "tab": "silent", "view": "matter"},
    {"file": "panel-silent-matter-dark", "theme": "dark", "tab": "silent", "view": "matter"},
    {"file": "panel-silent-zwave", "theme": "light", "tab": "silent", "view": "zwave"},
    {"file": "panel-silent-zwave-dark", "theme": "dark", "tab": "silent", "view": "zwave"},
    {"file": "panel-silent-firmware", "theme": "light", "tab": "silent", "view": "firmware"},
    {"file": "panel-silent-firmware-dark", "theme": "dark", "tab": "silent", "view": "firmware"},
    {"file": "panel-orphans-refs", "theme": "light", "tab": "orphans", "view": "refs"},
    {"file": "panel-orphans-refs-dark", "theme": "dark", "tab": "orphans", "view": "refs"},
    {"file": "panel-orphans-hidden", "theme": "light", "tab": "orphans", "view": "hidden"},
    {"file": "panel-orphans-hidden-dark", "theme": "dark", "tab": "orphans", "view": "hidden"},
    {"file": "panel-orphans-fix", "theme": "light", "tab": "orphans", "view": "fix"},
    {"file": "panel-orphans-fix-dark", "theme": "dark", "tab": "orphans", "view": "fix"},
    {"file": "panel-maintenance", "theme": "light", "tab": "status", "maintenance": True, "scored": True},
    {"file": "panel-maintenance-dark", "theme": "dark", "tab": "status", "maintenance": True, "scored": True},
    {"file": "panel-silent-bluetooth", "theme": "light", "tab": "silent", "view": "bluetooth"},
    {"file": "panel-silent-bluetooth-dark", "theme": "dark", "tab": "silent", "view": "bluetooth"},
    {"file": "panel-silent-esphome", "theme": "light", "tab": "silent", "view": "esphome"},
    {"file": "panel-silent-esphome-dark", "theme": "dark", "tab": "silent", "view": "esphome"},
    {"file": "panel-marketplace-checking", "theme": "light", "tab": "marketplace", "checking": True},
    {"file": "panel-marketplace-checking-dark", "theme": "dark", "tab": "marketplace", "checking": True},
    {"file": "panel-git-sync-diff", "theme": "light", "tab": "git_sync", "diff": True},
    {"file": "panel-git-sync-diff-dark", "theme": "dark", "tab": "git_sync", "diff": True},
    {"file": "panel-git-sync-diff-phone", "theme": "light", "tab": "git_sync", "diff": True, "phone": True},
    {"file": "panel-git-sync-diff-phone-dark", "theme": "dark", "tab": "git_sync", "diff": True, "phone": True},
    # The Status tab with every area, the Automations module's included
    {"file": "panel-status", "theme": "light", "tab": "status", "automations": True, "scored": True},
    {"file": "panel-status-dark", "theme": "dark", "tab": "status", "automations": True, "scored": True},
    {"file": "status-score", "theme": "light", "tab": "status", "health": True, "hero": True},
    {"file": "status-score-dark", "theme": "dark", "tab": "status", "health": True, "hero": True},
    {"file": "panel-automations", "theme": "light", "tab": "automations", "automations": True},
    {"file": "panel-automations-dark", "theme": "dark", "tab": "automations", "automations": True},
    # The folder picker of the Purge tab, on a wide screen and on a phone
    *(
        {
            "file": f"panel-purge-picker{phone}{suffix}",
            "theme": theme,
            "tab": "purge",
            "picker": True,
            "phone": bool(phone),
        }
        for phone in ("", "-phone")
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    {"file": "panel-outages", "theme": "light", "tab": "outages"},
    {"file": "panel-outages-dark", "theme": "dark", "tab": "outages"},
    {"file": "panel-house", "theme": "light", "tab": "house"},
    {"file": "panel-house-dark", "theme": "dark", "tab": "house"},
    {"file": "panel-house-room", "theme": "light", "tab": "house", "view": "room"},
    {"file": "panel-house-room-dark", "theme": "dark", "tab": "house", "view": "room"},
    {"file": "panel-house-device", "theme": "light", "tab": "house", "view": "device"},
    {"file": "panel-house-device-dark", "theme": "dark", "tab": "house", "view": "device"},
    {"file": "panel-house-list", "theme": "light", "tab": "house", "view": "list"},
    {"file": "panel-house-comparison", "theme": "light", "tab": "house", "view": "comparison"},
    {"file": "panel-house-comparison-dark", "theme": "dark", "tab": "house", "view": "comparison"},
    {"file": "panel-house-dependencies", "theme": "light", "tab": "house", "view": "dependencies"},
    {"file": "panel-house-dependencies-dark", "theme": "dark", "tab": "house", "view": "dependencies"},
    {"file": "panel-house-inventory", "theme": "light", "tab": "house", "view": "inventory"},
    {"file": "panel-house-inventory-dark", "theme": "dark", "tab": "house", "view": "inventory"},
    {"file": "panel-house-connections", "theme": "light", "tab": "house", "view": "connections"},
    {"file": "panel-house-list-dark", "theme": "dark", "tab": "house", "view": "list"},
    {"file": "panel-house-connections-dark", "theme": "dark", "tab": "house", "view": "connections"},
    {"file": "panel-orphans-confirm", "theme": "light", "tab": "orphans", "orphans_confirm": True},
    {"file": "panel-orphans-confirm-dark", "theme": "dark", "tab": "orphans", "orphans_confirm": True},
    # The illustrated header of each tab, animated (one GIF per scene), and the Status tab's three states (and the Updates tab installing): some
    # areas critical (its beacon turning), only some to watch, and everything fine (its green ping)
    *(
        {
            "file": f"header-{tab.replace('_', '-')}{suffix}",
            "theme": theme,
            "tab": tab,
            "gif": True,
            "automations": tab in ("status", "automations"),
            "health_tabs": tab in ("system_host", "configuration"),
        }
        for tab in (*TABS, "automations", *SCENE_TABS)
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    *(
        {"file": f"header-status-{name}{suffix}", "theme": theme, "tab": "status", "gif": True, name: True}
        for name in ("health", "fine")
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    # The Updates tab installing: the delivery truck at its shelves
    *(
        {
            "file": f"header-marketplace-installing{suffix}",
            "theme": theme,
            "tab": "marketplace",
            "gif": True,
            "installing": True,
        }
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    # Each module's settings, opened in place in the Settings tab: config-<step>
    *(
        {
            "file": f"config-{step.replace('_', '-').replace('add-power-cycle', 'power-cycle')}{suffix}",
            "theme": theme,
            "tab": "settings",
            "form": (module, step),
        }
        for module, step in (
            ("system", "system"),
            ("containers", "containers"),
            ("database", "database"),
            ("security", "security"),
            ("logs", "logs"),
            ("watchdog", "watchdog"),
            ("watchdog", "watchdog_add_power_cycle"),
            ("marketplace", "marketplace"),
            ("backups", "backups"),
            ("purge", "purge"),
            ("silent", "silent"),
            ("batteries", "batteries"),
            ("batteries", "batteries_types"),
            ("batteries", "batteries_groups"),
            ("batteries", "batteries_import"),
            ("git_sync", "git_sync_repository"),
            ("git_sync", "git_sync"),
            ("automations", "automations"),
            ("orphans", "orphans"),
        )
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    # The Settings tab's Notifications view: where each module sends its notifications
    *(
        {"file": f"panel-settings-notifications{suffix}", "theme": theme, "tab": "settings", "view": "notifications"}
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    # Settings → Display: the rooms with their illustration, and the window to pick another one
    *(
        {"file": f"{name}{suffix}", "theme": theme, "tab": "settings", "view": "display", "rooms": picker}
        for name, picker in (("panel-settings-rooms", False), ("panel-settings-room-picker", True))
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    # The YAML tab: every option as one document, its secrets hidden
    *(
        {"file": f"panel-yaml{suffix}", "theme": theme, "tab": "yaml"}
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    # The weekly report's section of the Settings tab, with its notification preview
    *(
        {"file": f"config-report{suffix}", "theme": theme, "tab": "settings", "view": "report", "report": True}
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    # The status cards (system-hub-card, system-hub-mini-card), reading the panel as on a dashboard
    *(
        {
            "file": f"card-status{mini}{suffix}",
            "theme": theme,
            "tab": "status",
            "card": f"system-hub{mini}-card",
            "automations": True,
        }
        for mini in ("", "-mini")
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    # The status mini card zoomed in: its expand button shows the full card's areas under its header
    *(
        {
            "file": f"card-status-mini-zoom{suffix}",
            "theme": theme,
            "tab": "status",
            "card": "system-hub-mini-card",
            "automations": True,
            "zoom": True,
        }
        for theme, suffix in (("light", ""), ("dark", "-dark"))
    ),
    {"file": "panel-phone", "theme": "light", "tab": "system", "phone": True},
    {"file": "panel-phone-dark", "theme": "dark", "tab": "system", "phone": True},
    # With the tall header (Settings > Display > Header on phones): the top of the page
    {"file": "phone-tall", "theme": "light", "tab": "system", "phone": True, "tall": True},
    {"file": "phone-tall-dark", "theme": "dark", "tab": "system", "phone": True, "tall": True},
]


def health_state(state):
    """A healthier Status for the hero score shot: the overloaded modules are left out and the disk falls back to
    normal, so a few areas remain to watch and the ring shows a mid score (not the 0 of the all-problems panel, not a
    perfect 100). Security stays critical, Database, Silent devices and Batteries to watch, Cleanup informational, and
    System and Backups healthy: 1 critical + 3 to watch + 1 info over healthy ones gives 100 - (15 + 3x5 + 1) = 69.
    """
    s = copy.deepcopy(state)
    for sensor in s.get("system", []):
        if sensor.get("key") == "disk_use_percent":
            sensor["state"] = "55"
    for key in (
        "containers",
        "logs",
        "system_log",
        "watchdog",
        "marketplace",
        "system_updates",
        "ignored_updates",
        "updates",
        "git_sync",
        "git_sync_diff",
    ):
        s.pop(key, None)
    return s


def scored_state(state):
    """The Status tab's main shot, as its mockup: three areas critical (Security, Sentinel, Automations), the others to
    watch or fine, so the health score shows a part of its ring (100 - 3x15 - 5x5 - 1 = 29), not 0. The disk falls back
    to normal, and the containers and the log are left out."""
    s = copy.deepcopy(state)
    for sensor in s.get("system", []):
        if sensor.get("key") == "disk_use_percent":
            sensor["state"] = "55"
    for key in ("containers", "logs", "system_log"):
        s.pop(key, None)
    return s


def fine_state(state):
    """Everything fine, for the Status header's healthy state: only System (its disk back to normal) and Backups."""
    s = health_state(state)
    for key in ("security", "database", "silent", "batteries", "orphans", "automations"):
        s.pop(key, None)
    return s


def automations_state(state):
    """The Automations module turned on, with the failures and linked entities found (only in its own screenshots)."""
    edit = "/config/automation/edit/"
    trace = "/config/automation/trace/"
    failures = [
        {
            "entity_id": "automation.garage_door_closes_at_night",
            "name": "Garage door closes at night",
            "last_error_time": "2026-11-10T08:42:00+01:00",
            "error_message": "Entity cover.garage_door is unavailable",
            "error_step": "action/1",
            "consecutive_failures": 3,
            "trace": f"{trace}garage_night",
            "edit": f"{edit}garage_night",
        },
        {
            "entity_id": "automation.morning_heating",
            "name": "Morning heating",
            "last_error_time": "2026-11-10T06:30:00+01:00",
            "error_message": "Template error: float got invalid input 'unknown' when rendering '{{ states.sensor.outdoor | float }}'",
            "error_step": "condition/0",
            "consecutive_failures": 1,
            "trace": f"{trace}morning_heating",
            "edit": f"{edit}morning_heating",
        },
        {
            "entity_id": "automation.notify_washing_machine_done",
            "name": "Notify when the washing machine is done",
            "last_error_time": "2026-11-09T19:12:00+01:00",
            "error_message": "Action notify.mobile_app_phone not found",
            "error_step": "action/0",
            "consecutive_failures": 2,
            "trace": f"{trace}washing_done",
            "edit": f"{edit}washing_done",
        },
    ]
    linked = [
        {
            "entity_id": "cover.garage_door",
            "name": "Garage door",
            "unavailable_since": "2026-11-10T02:15:00+01:00",
            "used_by": [
                {
                    "entity_id": "automation.garage_door_closes_at_night",
                    "name": "Garage door closes at night",
                    "edit": f"{edit}garage_night",
                },
                {"entity_id": "script.leave_home", "name": "Leave home", "edit": "/config/script/edit/leave_home"},
            ],
        },
        {
            "entity_id": "sensor.outdoor",
            "name": "Outdoor temperature",
            "unavailable_since": "2026-11-09T23:50:00+01:00",
            "used_by": [
                {"entity_id": "automation.morning_heating", "name": "Morning heating", "edit": f"{edit}morning_heating"}
            ],
        },
    ]
    automations = {
        "available": True,
        "loaded": True,
        "failed_entity": "sensor.failed_automations",
        "linked_entity": "sensor.linked_entities_unavailable",
        "failed_na": False,
        "linked_na": False,
        "failures": failures,
        "linked": linked,
        "linked_ignored": [
            {
                "entity_id": "sensor.phone_next_alarm",
                "name": "Phone next alarm",
                "unavailable_since": "2026-11-09T22:30:00+01:00",
            }
        ],
        "automations": 48,
        "inactive": mock_inactive(),
    }
    return {
        **state,
        "modules": [*state["modules"], "automations"],
        "tabs": [*state["tabs"], "automations"],
        "automations": automations,
    }


def health_tabs_state(state):
    """Host health and Configuration, each with one point to watch (only in the captures of their headers)."""
    host = {
        "tone": "warn",
        "unhealthy": [],
        "unsupported": [],
        "issues": [],
        "suggestions": [],
        "reboot": True,
        "host": {"disk_life_time": 12},
        "under_voltage": False,
    }
    blinds = {
        "entity_id": "automation.evening_blinds",
        "name": "Evening blinds",
        "error": "Unknown device",
        "edit": None,
    }
    configuration = {"tone": "warn", "automations": [blinds], "scripts": [], "integrations": []}
    return {**state, "host": host, "configuration": configuration}


def checking_state(state):
    """The Marketplace check running: 17 of 42 repositories checked in 40 seconds, one failed."""
    running = {**state["marketplace"], "state": "running", "done": 17, "total": 42, "failed": ["Weather Radar Card"]}
    running["started_at"] = "2026-11-10T08:59:20+01:00"
    return {**state, "marketplace": running}


def installing_state(state):
    """The Marketplace's Update all running: 1 of 4 installed, Bubble Card installing, the next ones waiting."""
    queue = [u["entity_id"] for u in state["marketplace"]["list"][1:]]
    running = {**state["marketplace"], "installing_updates": True, "installing": queue, "install_total": 4}
    running |= {"install_done": 1, "install_current": "Bubble Card", "backing_up": False}
    return {**state, "marketplace": running}


# images/icon.svg of ha-weather-card
WEATHER_ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256"><circle cx="128" cy="128" r="128" fill="#f5a623" fill-opacity="0.16"/>'
    '<path transform="translate(55 55) scale(6.083333333333333)" fill="#f5a623" d="'
    "M12.74,5.47C15.1,6.5 16.35,9.03 15.92,11.46C17.19,12.56 18,14.19 18,16V16.17C18.31,16.06 18.65,16 19"
    ",16A3,3 0 0,1 22,19A3,3 0 0,1 19,22H6A4,4 0 0,1 2,18A4,4 0 0,1 6,14H6.27C5,12.45 4.6,10.24 5.5,8.26C"
    "6.72,5.5 9.97,4.24 12.74,5.47M11.93,7.3C10.16,6.5 8.09,7.31 7.31,9.07C6.85,10.09 6.93,11.22 7.41,12."
    "13C8.5,10.83 10.16,10 12,10C12.7,10 13.38,10.12 14,10.34C13.94,9.06 13.18,7.86 11.93,7.3M13.55,3.64C"
    "13,3.4 12.45,3.23 11.88,3.12L14.37,1.82L15.27,4.71C14.76,4.29 14.19,3.93 13.55,3.64M6.09,4.44C5.6,4."
    "79 5.17,5.19 4.8,5.63L4.91,2.82L7.87,3.5C7.25,3.71 6.65,4.03 6.09,4.44M18,9.71C17.91,9.12 17.78,8.55"
    " 17.59,8L19.97,9.5L17.92,11.73C18.03,11.08 18.05,10.4 18,9.71M3.04,11.3C3.11,11.9 3.24,12.47 3.43,13"
    "L1.06,11.5L3.1,9.28C3,9.93 2.97,10.61 3.04,11.3M19,18H16V16A4,4 0 0,0 12,12A4,4 0 0,0 8,16H6A2,2 0 0"
    ',0 4,18A2,2 0 0,0 6,20H19A1,1 0 0,0 20,19A1,1 0 0,0 19,18Z"/></svg>'
)


def open_page(browser, name, viewport, html):
    """A new page at the frozen clock, Paris time, with `html` in it; page errors are printed."""
    page = browser.new_page(
        device_scale_factor=2,
        viewport={"width": viewport[0], "height": viewport[1]},
        timezone_id="Europe/Paris",
        locale="en-US",
    )
    # Never the network in a capture: the icon of ha-weather-card, the only one asked, is given from here
    page.route(
        "https://cdn.jsdelivr.net/**", lambda route: route.fulfill(content_type="image/svg+xml", body=WEATHER_ICON)
    )
    page.on("pageerror", lambda err: print(f"{name}: page error: {err}"))
    page.clock.set_fixed_time(NOW)
    page.set_content(html)
    return page


def page_html(theme, width, padding=0):
    variables = "".join(f"{k}:{v};" for k, v in {**THEMES[theme], **COMMON}.items())
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
:root {{ {variables} }}
body {{ margin: 0; padding: {padding}px; background: var(--primary-background-color); color: var(--primary-text-color);
       font-family: Roboto, "Segoe UI", Helvetica, Arial, sans-serif; width: {width}px; }}
</style></head><body><div id="root"></div></body></html>"""


def pixels(path):
    """The decoded RGBA pixels of an image, with its size, or None when unreadable."""
    try:
        size = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height",
                "-of",
                "csv=p=0",
                str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgba", "-"],
            check=True,
            capture_output=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return size, raw


def down_to(page, selector, margin=0):
    """The clip from the top of the page (the top bar, full width) down to the element `selector`, plus `margin` px."""
    box = page.locator(selector).bounding_box()
    return {"x": 0, "y": 0, "width": page.viewport_size["width"], "height": box["y"] + box["height"] + margin}


def capture(page, path, **kwargs):
    """Screenshot to a temporary file next to `path`, kept only if its pixels differ from the file already there."""
    tmp = path.with_name(f".new-{path.name}")
    page.screenshot(path=str(tmp), **kwargs)
    keep(tmp, path)


def keep(tmp, path):
    """Move the fresh capture `tmp` onto `path`, unless `path` already holds the same pixels (every GIF frame)."""
    if path.exists() and (old := pixels(path)) is not None and old == pixels(tmp):
        tmp.unlink()
        print(path.relative_to(ROOT), "(unchanged)")
        return
    shutil.move(str(tmp), path)
    print(path.relative_to(ROOT))


# Pause every animation (those in the panel's shadow roots included) at `t` ms; returns how many there are
STEP_ANIMATIONS = """(t) => {
  const roots = [document];
  for (let i = 0; i < roots.length; i++)
    for (const el of roots[i].querySelectorAll('*')) if (el.shadowRoot) roots.push(el.shadowRoot);
  const all = new Set(roots.flatMap((root) => root.getAnimations()));
  all.forEach((a) => { a.pause(); a.currentTime = t; });
  return all.size;
}"""


def record(page, path, fps=15, seconds=4):
    """Record a tab's top bar (its illustrated banner, full width) as a looping GIF (needs ffmpeg).

    Every animation is paused and stepped frame by frame, so the GIF is the same whatever the machine's speed; it
    is kept only if a frame differs from the GIF already there.
    """
    clip = down_to(page, ".topbar")
    with tempfile.TemporaryDirectory() as frames:
        for i in range(fps * seconds):
            if not page.evaluate(STEP_ANIMATIONS, i * 1000 / fps):
                raise RuntimeError(f"{path.name}: no animation to step in the header")
            page.screenshot(path=f"{frames}/f{i:03d}.png", clip=clip)
        tmp = path.with_name(f".new-{path.name}")
        palette = (
            "split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-framerate",
                str(fps),
                "-i",
                f"{frames}/f%03d.png",
                "-vf",
                f"scale={int(clip['width'])}:-1:flags=lanczos,{palette}",
                "-loop",
                "0",
                str(tmp),
            ],
            check=True,
        )
    keep(tmp, path)


def render(shots):
    """Capture `shots` one after the other, in a browser of their own."""
    out = ROOT / "screenshots"
    state = mock_state()
    with sync_playwright() as p:
        browser = launch(p)
        for shot in shots:
            width, height = PHONE if shot.get("phone") else (WIDTH, 900)
            page = open_page(browser, shot["file"], (width, height), page_html(shot["theme"], width))
            page.add_script_tag(content=HA_ELEMENTS)
            page.add_script_tag(content=HOUSES_JS)
            page.add_script_tag(content=PANEL_JS)
            shown = checking_state(state) if shot.get("checking") else state
            shown = automations_state(shown) if shot.get("automations") else shown
            shown = health_state(shown) if shot.get("health") else shown
            shown = fine_state(shown) if shot.get("fine") else shown
            shown = scored_state(shown) if shot.get("scored") else shown
            shown = installing_state(shown) if shot.get("installing") else shown
            shown = health_tabs_state(shown) if shot.get("health_tabs") else shown
            shown = maintenance_state(shown) if shot.get("maintenance") else shown
            shown = {**shown, "phone_header": "tall"} if shot.get("tall") else shown
            page.evaluate(
                MOUNT,
                [
                    shown,
                    STRINGS,
                    shot["tab"],
                    bool(shot.get("phone")),
                    shot.get("view"),
                    FORMS,
                    shot["theme"] == "dark",
                ],
            )
            page.wait_for_timeout(400)
            if shot.get("card"):
                page.add_script_tag(content=ICONS_JS)
                page.add_script_tag(content=CARD_JS)
                page.evaluate(CARD_MOUNT, [shot["card"], shot["theme"] == "dark", bool(shot.get("zoom"))])
                page.wait_for_timeout(400)
                capture(
                    page, out / f"{shot['file']}.png", clip=page.locator("#card").bounding_box(), animations="disabled"
                )
                page.close()
                continue
            if shot.get("report"):
                clip = page.evaluate(REPORT_CLIP)
                capture(page, out / f"{shot['file']}.png", clip=clip, full_page=True, animations="disabled")
                page.close()
                continue
            if shot.get("form"):
                clip = page.evaluate(OPEN_FORM, list(shot["form"]))
                capture(page, out / f"{shot['file']}.png", clip=clip, full_page=True, animations="disabled")
                page.close()
                continue
            if shot.get("gif"):
                record(page, out / f"{shot['file']}.gif")
                page.close()
                continue
            if shot.get("hero"):
                # The Status top bar, its tabs and its score card (the ring and the counts), down to a 16 px margin.
                capture(page, out / f"{shot['file']}.png", clip=down_to(page, ".stscore", 16), animations="disabled")
                page.close()
                continue
            if shot["tab"] == "database":
                # The first device unfolded, its entities that wrote the most under it
                page.evaluate(OPEN_DEVICE)
                page.wait_for_timeout(200)
            if shot.get("orphans_confirm"):
                page.evaluate(ORPHANS_CONFIRM)
                page.wait_for_timeout(200)
            if shot.get("tall"):
                clip = {"x": 0, "y": 0, "width": width, "height": 520}
                capture(page, out / f"{shot['file']}.png", clip=clip, animations="disabled")
                page.close()
                continue
            if shot.get("view") == "fix" or (shot["tab"] == "house" and shot.get("view") in ("room", "device")):
                # The dialog covers the window: the capture is the window.
                page.set_viewport_size({"width": width, "height": 760})
                page.wait_for_timeout(300)
                capture(page, out / f"{shot['file']}.png", animations="disabled")
                page.close()
                continue
            if shot.get("rooms"):
                # The dialog covers the window: the capture is the window.
                page.set_viewport_size({"width": width, "height": 860})
                page.locator('[data-action="rm_open"][data-id="bedroom"]').click()
                page.wait_for_timeout(400)
                capture(page, out / f"{shot['file']}.png", animations="disabled")
                page.close()
                continue
            if shot.get("picker"):
                # The dialog covers the window: the capture is the window.
                page.set_viewport_size({"width": width, "height": PHONE[1] if shot.get("phone") else 760})
                page.wait_for_function(
                    """() => document.querySelector("system-hub-panel").shadowRoot.querySelector('[data-action="pk_open"]')"""
                )
                page.evaluate(OPEN_PICKER)
                page.wait_for_timeout(500)
                capture(page, out / f"{shot['file']}.png", animations="disabled")
                page.close()
                continue
            if shot.get("diff"):
                # The viewer covers the window: the capture is the window.
                page.set_viewport_size({"width": width, "height": PHONE[1] if shot.get("phone") else 760})
                page.evaluate(OPEN_DIFF)
                page.wait_for_timeout(400)
                capture(page, out / f"{shot['file']}.png", animations="disabled")
                page.close()
                continue
            box = page.locator("#root").bounding_box()
            clip = {"x": 0, "y": 0, "width": width, "height": max(int(box["height"] + 0.999) + 16, 200)}
            capture(page, out / f"{shot['file']}.png", clip=clip, full_page=True, animations="disabled")
            page.close()
        browser.close()


def main():
    """One process and one browser per CPU. The GIFs, by far the longest, are dealt out first, evenly."""
    (ROOT / "screenshots").mkdir(exist_ok=True)
    shots = sorted(SHOTS, key=lambda shot: not shot.get("gif"))
    jobs = os.cpu_count() or 1
    with ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context("spawn")) as pool:
        # list(): an error in a process is raised here
        list(pool.map(render, [shots[i::jobs] for i in range(jobs)]))


if __name__ == "__main__":
    main()

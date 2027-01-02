# ha-system-hub

<!-- ha-marketplace:exclude-start -->
[![Marketplace](https://img.shields.io/badge/Marketplace-Custom-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)
[![HACS Validation](https://github.com/juju35/ha-system-hub/actions/workflows/hacs.yml/badge.svg)](https://github.com/juju35/ha-system-hub/actions/workflows/hacs.yml)
[![Validate](https://github.com/juju35/ha-system-hub/actions/workflows/validate.yml/badge.svg)](https://github.com/juju35/ha-system-hub/actions/workflows/validate.yml)
[![Lint](https://github.com/juju35/ha-system-hub/actions/workflows/lint.yml/badge.svg)](https://github.com/juju35/ha-system-hub/actions/workflows/lint.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/juju35/ha-system-hub/blob/main/LICENSE)
[![jsDelivr](https://img.shields.io/badge/icons-jsDelivr-E84D3D?logo=jsdelivr&logoColor=white)](https://www.jsdelivr.com)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/julienstep9)
<!-- ha-marketplace:exclude-end -->

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/custom_components/system_hub/brand/icon.png" alt="System Hub" width="120"></p>

<p align="center">💛 <b>Free and open source.</b> Support my work with a coffee or a <a href="https://github.com/juju35/ha-system-hub">star on GitHub ⭐</a><br>
<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="36"></a></p>

<p align="center">
  <a href="https://www.home-assistant.io/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/homeassistant.png" alt="Home Assistant" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/esphome/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/esphome.png" alt="ESPHome" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/zha/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/zha.png" alt="Zigbee Home Automation (ZHA)" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.zigbee2mqtt.io/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/zigbee2mqtt.png" alt="Zigbee2MQTT" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/deconz/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/deconz.png" alt="deCONZ" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/mqtt/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/mqtt.png" alt="MQTT" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/zwave_js/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/zwave_js.png" alt="Z-Wave" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/matter/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/matter.png" alt="Matter" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/thread/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/thread.png" alt="Thread" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/bluetooth/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/bluetooth.png" alt="Bluetooth" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/unifi/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/unifi.png" alt="UniFi Network" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/tplink_omada/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/tplink_omada.png" alt="TP-Link Omada" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.home-assistant.io/integrations/freebox/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/freebox.png" alt="Freebox" width="48"></a>&nbsp;&nbsp;
  <a href="https://mariadb.org/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/mariadb.png" alt="MariaDB" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.postgresql.org/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/postgresql.png" alt="PostgreSQL" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.proxmox.com/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/proxmox.png" alt="Proxmox VE" width="48"></a>&nbsp;&nbsp;
  <a href="https://www.google.com/drive/"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/google_drive.png" alt="Google Drive" width="48"></a>&nbsp;&nbsp;
  <a href="https://github.com/andrew-codechimp/HA-Battery-Notes"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/battery_notes.png" alt="Battery Notes" width="48"></a>
</p>

Home Assistant integration that looks after your Home Assistant in one admin panel: resources, containers, database, security, logs, updates, backups, unavailable integrations, silent devices, batteries, Git versioning of the configuration and leftover entities. Each feature is a **module** you turn on or off, and each module comes with its own Lovelace card.

<p align="center"><a href="https://juju35.github.io/homeassistant-projects/projects/ha-system-hub/manual/"><img src="https://img.shields.io/badge/User%20guide-Get%20started%20in%2010%20minutes-03a9f4?style=for-the-badge&logo=bookstack&logoColor=white" alt="User guide: get started in 10 minutes" height="36"></a></p>

> [!TIP]
> **New to System Hub?** The [user guide](https://juju35.github.io/homeassistant-projects/projects/ha-system-hub/manual/) walks you through the install, the choice of modules, the panel and the everyday tasks. This README is the full reference.

> System Hub replaces ha-system-monitor-card, ha-marketplace-refresh, ha-integration-watchdog, ha-battery-monitor, ha-git-sync, ha-orphan-entities and ha-automation-monitor-card: see [Migrating](#migrating).

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-status.png" alt="System Hub sidebar panel, Status tab" width="800"></p>

| System Monitor | Sentinel | Updates |
|---|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor.png" alt="System Monitor card" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog.png" alt="Sentinel card" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace.png" alt="Updates card" width="260"> |

| Batteries | Versioning | Cleanup |
|---|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries.png" alt="Batteries card" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync.png" alt="Versioning card" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card.png" alt="Cleanup card" width="260"> |

| Automations | Security | |
|---|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations.png" alt="Automations card" width="260"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security.png" alt="Security card" width="260"> | |

## Features

- **One admin panel** in the sidebar, with a **Status** tab that scores the health of the instance out of 100 and points at what needs a look, and a count badge on its sidebar entry
- **System** group
  - **Resources**: CPU, RAM, disks, temperature, network and processes (from System Monitor), a **disk forecast** (when the disk will be full, what grows the most), with **Reload configuration**, **Restart** and **Reboot the host** buttons and shortcuts
  - **Host health**: with the Supervisor, what it says is wrong (unhealthy, unsupported, its issues and the fixes it suggests), a reboot pending, disk wear, the clock and under-voltage
  - **Containers**: Home Assistant Core, the Supervisor and every add-on — state, version, CPU, memory. Monitoring only, nothing is restarted
  - **Database**: size and growth of the recorder's database (SQLite, MariaDB / MySQL, PostgreSQL), its tables, the devices that write the most, an advised `recorder:` configuration to copy, and the **state storms** caught live
  - **Startup**: how long Home Assistant takes to start, the last starts compared, and the integrations that slow it down
- **Security** group: refused logins, accounts and 2FA, long-lived tokens and sessions, exposure, certificates about to expire, unprotected add-ons, passwords written in clear in the YAML files and, optionally, the hosts Home Assistant contacts
- **Reliability** group
  - **Logs**: the log grouped by integration, only frequent errors counted as a problem
  - **Sentinel**: reloads the integrations whose entities are all unavailable, and power cycles hung devices through their smart plug
  - **Automations**: automations that haven't run for a while, failed automations read from their traces, and the entities they use that stay unavailable
  - **Configuration**: the automations and scripts Home Assistant could not load, with their error, and the integrations to sign in again, retrying, failed or not loaded, and the health of the voice assistants with a sentence tester that runs nothing
- **Maintenance** group
  - **Updates**: every update in one place — Core, Supervisor, OS, add-ons, firmware and Marketplace repositories — with **Update all**, a server-side Marketplace check, the **breaking changes** of a Home Assistant release that concern your integrations, and the **extension health** of repositories and add-ons
  - **Backups**: last and next backup, each location, the last 30 days, **Back up now**, and the cleanup of the backups the retention never deletes
  - **Purge**: deletes old files every night in the folders you pick (`mcp_backups` by default)
  - **Versioning**: commits and pushes the configuration to Git, with AI commit messages, and exports the dashboards
- **Devices** group
  - **Silent devices**: Zigbee, Z-Wave, Matter, ESPHome, deCONZ and Bluetooth devices not heard from, weak signals, an interactive map of each network, the **ESPHome nodes** and their health, the **firmware** of the coordinators and devices, and the **expected updates** of sensors that must report regularly
  - **Batteries**: low batteries notified twice a day, replacement forecast, spare batteries to buy
  - **Cleanup**: entities their integration no longer provides and devices left behind, removed or ignored in bulk with a **recycle bin** to restore them, and the **broken references** of automations, scripts, scenes and dashboards
- **Administration actions**: areas, floors, labels, categories, entities and devices, integrations, users and sessions, dashboards and resources, time zone, log levels, retained MQTT messages, statistics, files and local media, preview features and the preferred Assist assistant, Repairs issues, automation runs, logbook, notifications and system log, Z-Wave routes and interviews, release notes, from an automation, a script or the developer tools (administrators only)
- **Maintenance mode**: notifications, the Sentinel and the night's purge paused for a while (works, a migration)
- **Weekly report**: a health summary sent to your phone once a week
- **Lovelace cards** for the status and every module, served by the integration: nothing else to install
- Light and dark themes, 22 languages

## Supported integrations

| Integration | Used for |
| --- | --- |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/home_assistant.png" alt="" width="16"> [System Monitor](https://www.home-assistant.io/integrations/systemmonitor/) | Resources tab and System Monitor cards |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/home_assistant.png" alt="" width="16"> [Supervisor](https://www.home-assistant.io/integrations/hassio/) | Containers module and the disk wear of the Resources tab (Home Assistant OS and Supervised installations) |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/home_assistant.png" alt="" width="16"> [Marketplace](https://www.home-assistant.io/integrations/marketplace/) | Updates module |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/home_assistant.png" alt="" width="16"> [Backup](https://www.home-assistant.io/integrations/backup/) | Backups module |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/proxmox.png" alt="" width="16"> [Proxmox VE](https://www.home-assistant.io/integrations/proxmoxve/) (optional) | Last backup of the virtual machine and its status, in the Backups module |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/google_drive.png" alt="" width="16"> [Home Assistant Google Drive Backup](https://github.com/sabeechen/hassio-google-drive-backup) (add-on, optional) | Its backups count in the Backups module, and its next one with its *backup state* sensor on |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/home_assistant.png" alt="" width="16">&nbsp;<img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/mariadb.png" alt="" width="16">&nbsp;<img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/postgresql.png" alt="" width="16"> [Recorder](https://www.home-assistant.io/integrations/recorder/) (SQLite, MariaDB / MySQL or PostgreSQL) | Database module |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/home_assistant.png" alt="" width="16"> [Energy](https://www.home-assistant.io/integrations/energy/) (optional) | Energy view of the Database module: gaps and jumps in what the Energy dashboard reads |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/home_assistant.png" alt="" width="16"> [System Log](https://www.home-assistant.io/integrations/system_log/) | Logs module |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/esphome.png" alt="" width="16"> [ESPHome](https://www.home-assistant.io/integrations/esphome/) | Silent devices module: the health of the nodes, their firmware and Bluetooth proxies; their logs in a debug session, the protection of their API in the Security module |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/zha.png" alt="" width="16"> [Zigbee Home Automation (ZHA)](https://www.home-assistant.io/integrations/zha/) | Silent devices module: Zigbee network map and health, firmware |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/mqtt.png" alt="" width="16"> [MQTT](https://www.home-assistant.io/integrations/mqtt/) | Silent devices module, for Zigbee2MQTT and Z-Wave JS UI; a debug session on a topic, retained messages |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/zigbee2mqtt.png" alt="" width="16"> [Zigbee2MQTT](https://www.zigbee2mqtt.io/) (over MQTT) | Silent devices module: Zigbee network map and health, firmware |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/deconz.png" alt="" width="16"> [deCONZ](https://www.home-assistant.io/integrations/deconz/) | Silent devices module: devices not heard from, firmware |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/zwave_js.png" alt="" width="16"> [Z-Wave](https://www.home-assistant.io/integrations/zwave_js/) (or Z-Wave JS UI over MQTT) | Silent devices module: Z-Wave network map and health, firmware |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/matter.png" alt="" width="16"> [Matter](https://www.home-assistant.io/integrations/matter/) | Silent devices module: Matter network map, unreachable nodes, firmware |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/thread.png" alt="" width="16"> [Thread](https://www.home-assistant.io/integrations/thread/) (optional) | Thread networks and border routers of the Silent devices module |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/bluetooth.png" alt="" width="16"> [Bluetooth](https://www.home-assistant.io/integrations/bluetooth/) (adapters and Bluetooth proxies) | Bluetooth network of the Silent devices module |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/unifi.png" alt="" width="16"> [UniFi Network](https://www.home-assistant.io/integrations/unifi/) (optional) | Access points, switches and ports in the Connections view of the House tab |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/tplink_omada.png" alt="" width="16"> [TP-Link Omada](https://www.home-assistant.io/integrations/tplink_omada/) (optional) | Access points in the Connections view of the House tab |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/freebox.png" alt="" width="16"> [Freebox](https://www.home-assistant.io/integrations/freebox/) (optional) | LAN clients in the Connections view of the House tab |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/home_assistant.png" alt="" width="16"> [File Size](https://www.home-assistant.io/integrations/filesize/) (optional) | Database size on the System Monitor cards |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/home_assistant.png" alt="" width="16"> [AI Task](https://www.home-assistant.io/integrations/ai_task/) | Commit messages of the Versioning module (optional) |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/images/battery_notes.png" alt="" width="16"> [Battery Notes](https://github.com/andrew-codechimp/HA-Battery-Notes) (custom integration, optional) | Battery types of the Batteries module |

## Prerequisites

- Home Assistant **2024.12** or newer; the **Updates** module needs **2026.11** or newer (the Marketplace came with it)
- The **Containers** module needs the Supervisor (Home Assistant OS or a Supervised installation)
- The **Resources** tab and the System Monitor cards need the [System Monitor](https://www.home-assistant.io/integrations/systemmonitor/) integration, with the sensors you want enabled (see [System Monitor](#system-monitor))
- The **Versioning** module needs a Git repository (see [Versioning](#versioning))

<!-- ha-marketplace:exclude-start -->
## Installation

### Via the Marketplace (recommended)

Click the button below to add the repository directly:

[![Add to the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=juju35&repository=ha-system-hub&category=integration)

Then click **Install** and restart Home Assistant.

Or manually:

1. Open **Settings → Marketplace → Add from link** (top right; this needs a GitHub account connected)
2. Add `https://github.com/juju35/ha-system-hub` — Type: **Integration**
3. Open **System Hub** and click **Install**
4. Restart Home Assistant

Before Home Assistant 2026.11, add it the same way as a custom repository of HACS (**HACS → ⋮ → Custom repositories**, Type: **Integration**).

### Manual

Copy `custom_components/system_hub/` to `/config/custom_components/system_hub/`, then restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Configuration

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=system_hub)

1. **Settings → Devices & services → Add integration → System Hub**
2. Choose the modules to turn on
3. Open **System Hub** in the sidebar: everything else is set in its **Settings** tab

**Configure** on the integration's page opens the same settings, as a menu.

### Modules

| Module | Panel tab | On by default | Key (`module:`, actions) |
|---|---|---|---|
| [Resources](#resources) | System → Resources | always | `system` |
| [Containers](#containers) | System → Containers | with the Supervisor | `containers` |
| [Database](#database) | System → Database | with the recorder | `database` |
| [Startup](#startup) | System → Startup | yes | `startup` |
| [Security](#security) | Security | yes | `security` |
| [Logs](#logs) | Reliability → Logs | yes | `logs` |
| [Sentinel](#sentinel) | Reliability → Sentinel | yes | `watchdog` |
| [Automations](#automations) | Reliability → Automations | yes | `automations` |
| [Updates](#updates) | Maintenance → Updates | with the Marketplace | `marketplace` |
| [Backups](#backups) | Maintenance → Backups | with the Backup integration | `backups` |
| [Purge](#purge) | Maintenance → Purge | no (deletes files) | `purge` |
| [Versioning](#versioning) | Maintenance → Versioning | no (needs a repository) | `git_sync` |
| [Silent devices](#silent-devices) | Devices → Silent devices | with a Zigbee, Z-Wave, Matter, ESPHome, deCONZ or Bluetooth integration | `silent` |
| [Batteries](#batteries) | Devices → Batteries | yes | `batteries` |
| [Cleanup](#cleanup) | Devices → Cleanup | yes | `orphans` |

A module turned off stops its checks, removes its entities, device and tab, and its actions fail with *The … module is turned off*. Its settings and saved state are kept, so turning it back on picks up where it left off.

Each module has its own device (**System Hub Sentinel**, **System Hub Updates**…) holding its entities. The entity IDs in this README are those of a new installation in English; an installation made before 2.0 keeps its older IDs (`sensor.system_hub_watchdog_…`, `…_marketplace_…`, `…_git_sync_…`, `…_orphans_…`), and the cards find their entities whatever their IDs.

### Settings tab

The last tab of the panel, after YAML. Each sub-tab is made of cards as House Rules' settings: a round icon and a title in bold, rows divided by a line with their control on the right, and the bar of the unsaved changes at the bottom. Six sub-tabs:

- **Modules**: first **Configuration file**, where the settings live — `/config/system_hub.yaml` with the time it last changed and **Reload**, what it includes and why it is not read if so, or *Saved by Home Assistant* when there is no file. Then a card per group, as House Rules: its round icon and title, its modules one per line with a switch per module, a handle ═ (or ↑ ↓) to order the groups and the tabs — the first one opens by default — then **Save** or **Discard**. The **⚙** on a module opens its settings in place (Home Assistant's own forms, with the same checks as the integration's options), with its further steps: power cycles, battery types, the Git repository…
- **Notifications**: where each module turned on sends its notifications (Security, Containers, Sentinel, Batteries, Versioning, the weekly report) — its notify actions and the persistent notification, or off — each with its **⚙** in place; a maintenance pauses them all but for refused logins from the Internet
- **Quiet hours** (under Notifications): a window (22:00 → 07:00 by default, Home Assistant's time, can cross midnight) during which the alerts for the phone (the **Mobile** channel) wait, then go as **one message per set of notify actions** at its end — *System Hub: alerts held during the quiet hours (n)*, each line with its time. The newest alert of a subject replaces the older one (a container down then back leaves *back*) and says how many came (×n); the refused logins are one line, the latest. 50 at most — when full, the oldest that isn't an error goes first — kept across a restart. **Let errors through** sends the errors at once (container down, Sentinel gave up, login refused). Persistent notifications are not held (they make no sound); the `system_hub_alert` event is fired at once with `quiet: true`. What you ask for (**Notify now**, the weekly report) is never held. Off by default; turned off, what waited is sent at once. Saved without a reload
- **Alert channels** (under Notifications): for each kind of alert of the modules turned on, send it as a **Persistent** notification, to the module's notify actions (**Mobile**), both or neither — saved at once, without a reload. Monitoring, counters and history stay on whatever is chosen. Kinds: battery reminders (scheduled; **Notify now** always answers on both), Sentinel **recovered** (reload or power cycle worked), **attempt failed** and **gave up** (its repair is raised either way), container **down** / **back** (mobile only: coming back just clears the notice), login refused from the Internet. Both channels by default, as before 3.25.0. See [the alert event](#alert-event)
- **Plugs**: the smart plugs you switch off on purpose and the devices on each — see [Devices powered by a plug](#devices-powered-by-a-plug)
- **Weekly report**: the [weekly report](#weekly-report)'s settings, each part with what it says now, and the notification as it would read, then **Send a preview** and **Save**; under them, the 8-week trend
- **Events**: the [health events](#health-events), each kind with its limits and what it sent and held back over 24 h, and **New automation** from one
- **Display**: **Hide the top bar** (for everyone or for non-admins only), **Header on phones** (Normal, or Tall: 118 px, with the scene under the title and the buttons), **House style** (the house Devices → House draws: juju35 house by default, Country house, Modern house, Apartment, Chalet, Seaside house or Mobile home), **Car of a garage** (under its line in the rooms: your own car, one of the 456 of the [catalogue](https://juju35.github.io/vehicle-images/), in a factory paint or any other colour; `house_cars` in the YAML, by area: `model` and `paint`. Loaded from [jsDelivr](https://www.jsdelivr.com) only when a car is chosen), **Rooms and illustrations** (the drawing each room has on that plan, floor by floor: recognised by its name or its icon, or picked by you among 28; in the house, in the basement or outside, where such a room can be; its place on its floor; shown or left out; with a way back to automatic), the **Shortcuts** next to the restart buttons (File editor, Marketplace and Settings by default; also Integrations, Logs and Developer tools) and the **Buttons** shown (Reload configuration, Restart, Reboot the host)

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-settings.png" alt="Settings tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-settings-dark.png" alt="Settings tab, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-settings-notifications.png" alt="Settings tab, Notifications" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-settings-notifications-dark.png" alt="Settings tab, Notifications, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-settings-rooms.png" alt="Settings tab, rooms and illustrations" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-settings-rooms-dark.png" alt="Settings tab, rooms and illustrations, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-settings-room-picker.png" alt="Settings tab, picking the illustration of a room" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-settings-room-picker-dark.png" alt="Settings tab, picking the illustration of a room, dark theme" width="400"> |

### Module settings beside a tab

The Sentinel, Logs, Containers, Database, Startup and Backups tabs show their module's settings in the column beside them, read only, under the names their settings form gives them. **Edit** opens that form in Settings, **YAML** the YAML tab.

### YAML tab

The tab just before **Settings**: every option of System Hub as one YAML document, to edit at once. Laid out as House Rules' YAML tab: on top, the band that says whether it is valid and how many lines changed, with **Discard**, **Check** and **Apply**; one line (where the document comes from, **Copy**, **Export**, **Import**); the editor, and beside it its **Plan** (each top-level key, how many items a list holds, a click goes to it) and **Before applying** (what the last check found, path by path). The settings and the document are the same, saved in one place.

Secret values (passwords, tokens, keys) read `<hidden>` and keep the value saved when left as they are. **Check** reads it without saving: a key System Hub doesn't know, a value of another kind than the one saved, a module or a tab that doesn't exist, each with its path — or, when it is valid, what it changes, path by path. **Apply** saves it and System Hub reloads (nothing else restarts). **Export** downloads it as `system_hub.yaml`; **Import** puts a file in the editor and checks it, nothing is applied before you do. Administrators only.

### Configuration file `system_hub.yaml`

System Hub keeps its configuration in **`system_hub.yaml`**, in the configuration folder (next to `configuration.yaml`), in sync both ways with the options:

- Created with the options in use when System Hub is set up; deleted, it is created again at the next start.
- Edited by hand (or in the YAML tab, which then shows this file), it is applied within 5 seconds and System Hub reloads. It may start with `system_hub:`, and takes `!secret` and `!include` like the rest of the configuration.
- What is saved in the panel (Settings, a module's form, the YAML tab) is written back to it: only what changed is rewritten, so the comments and the layout stay. The previous version of each rewritten file is kept as `<file>.bak`.
- Secret values (passwords, tokens, keys) are never written to it: they stay in the options. One written in the file, or a `!secret`, is used.
- An invalid file is not applied: the options in use stay, a repair names the error, and the panel doesn't write to the file until it is fixed.

Kept in the configuration folder, it goes into your Git repository and your backups with the rest of the configuration.

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-yaml.png" alt="YAML tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-yaml-dark.png" alt="YAML tab, dark theme" width="400"> |

<details>
<summary>Each module's settings</summary>

| Settings | Light | Dark |
|---|---|---|
| Weekly report | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-report.png" alt="Settings tab, Weekly report" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-report-dark.png" alt="Settings tab, Weekly report, dark theme" width="300"> |
| System thresholds | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-system.png" alt="Settings tab, System thresholds" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-system-dark.png" alt="Settings tab, System thresholds, dark theme" width="300"> |
| Containers | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-containers.png" alt="Settings tab, Containers" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-containers-dark.png" alt="Settings tab, Containers, dark theme" width="300"> |
| Database | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-database.png" alt="Settings tab, Database" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-database-dark.png" alt="Settings tab, Database, dark theme" width="300"> |
| Security | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-security.png" alt="Settings tab, Security" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-security-dark.png" alt="Settings tab, Security, dark theme" width="300"> |
| Logs | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-logs.png" alt="Settings tab, Logs" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-logs-dark.png" alt="Settings tab, Logs, dark theme" width="300"> |
| Sentinel | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-watchdog.png" alt="Settings tab, Sentinel" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-watchdog-dark.png" alt="Settings tab, Sentinel, dark theme" width="300"> |
| Sentinel: Power cycle a device | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-watchdog-power-cycle.png" alt="Settings tab, Sentinel: Power cycle a device" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-watchdog-power-cycle-dark.png" alt="Settings tab, Sentinel: Power cycle a device, dark theme" width="300"> |
| Automations | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-automations.png" alt="Settings tab, Automations" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-automations-dark.png" alt="Settings tab, Automations, dark theme" width="300"> |
| Updates | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-marketplace.png" alt="Settings tab, Updates" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-marketplace-dark.png" alt="Settings tab, Updates, dark theme" width="300"> |
| Backups | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-backups.png" alt="Settings tab, Backups" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-backups-dark.png" alt="Settings tab, Backups, dark theme" width="300"> |
| Purge | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-purge.png" alt="Settings tab, Purge" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-purge-dark.png" alt="Settings tab, Purge, dark theme" width="300"> |
| Versioning | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-git-sync.png" alt="Settings tab, Versioning" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-git-sync-dark.png" alt="Settings tab, Versioning, dark theme" width="300"> |
| Versioning: Repository settings | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-git-sync-repository.png" alt="Settings tab, Versioning: Repository settings" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-git-sync-repository-dark.png" alt="Settings tab, Versioning: Repository settings, dark theme" width="300"> |
| Silent devices | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-silent.png" alt="Settings tab, Silent devices" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-silent-dark.png" alt="Settings tab, Silent devices, dark theme" width="300"> |
| Batteries | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-batteries.png" alt="Settings tab, Batteries" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-batteries-dark.png" alt="Settings tab, Batteries, dark theme" width="300"> |
| Batteries: Battery types | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-batteries-types.png" alt="Settings tab, Batteries: Battery types" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-batteries-types-dark.png" alt="Settings tab, Batteries: Battery types, dark theme" width="300"> |
| Batteries: Same battery, several sensors | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-batteries-groups.png" alt="Settings tab, Batteries: Same battery, several sensors" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-batteries-groups-dark.png" alt="Settings tab, Batteries: Same battery, several sensors, dark" width="300"> |
| Batteries: Import from Battery Monitor | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-batteries-import.png" alt="Settings tab, Batteries: Import from Battery Monitor" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-batteries-import-dark.png" alt="Settings tab, Batteries: Import from Battery Monitor, dark theme" width="300"> |
| Cleanup | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-orphans.png" alt="Settings tab, Cleanup" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/config-orphans-dark.png" alt="Settings tab, Cleanup, dark theme" width="300"> |

</details>

### Alert event

Every alert raised fires the event `system_hub_alert`, even one sent nowhere, so an automation can take over (a maintenance holds it back, like the notifications). Data: `kind` (`batteries_reminder`, `watchdog_recovered`, `watchdog_failed`, `watchdog_gave_up`, `containers_down`, `containers_back`, `security_refused`), `module`, `severity` (`info`, `warning`, `error`), `title`, `message`, `persistent` and `mobile` (whether it was sent there), `quiet` (the phone gets it at the end of the [quiet hours](#settings-tab)), `subject` (the integration, container or address), plus `count` (batteries), `event`, `domain`, `attempt` (Sentinel), `slug` (containers), `ip`, `url` (security).

```yaml
# Battery reminders kept in System Hub, the Sentinel giving up told on the TV
triggers:
  - trigger: event
    event_type: system_hub_alert
    event_data:
      kind: watchdog_gave_up
actions:
  - action: notify.living_room_tv
    data:
      title: "{{ trigger.event.data.title }}"
      message: "{{ trigger.event.data.message }}"
```

### Health events

One `system_hub_health` event per change of health, for your automations, without a storm of notifications. Nothing leaves Home Assistant: your automations decide what to do.

| `kind` | Fired when | Delay per source | Per hour |
|---|---|---|---|
| `stale` | an integration or a device is confirmed down by the Sentinel (its grace period over) | 15 min | 10 |
| `flapping` | the same one goes down for the third time within an hour (instead of `stale`) | 30 min | 4 |
| `recovered` | it is back after an outage, or the Sentinel reloaded or power cycled it | none | none |
| `integration_failed` | a Sentinel reload or power cycle failed, or the Sentinel gave up | 15 min | 10 |
| `repair` | a new repair is raised in Home Assistant | 1 h | 6 |
| `update` | an update becomes available | 1 h | 6 |

Data: `kind`, `source` (the integration's entry, the device, the repair or the update entity) and what the kind carries — `title`, `domain`, `entry_id` for an outage; `subject`, `domain`, `attempt` for the Sentinel; `domain` and `issue_id` for a repair; `entity_id`, `title`, `installed`, `latest` for an update. The delay is counted per kind and per source, the maximum per kind; what they hold back is counted, not sent. A recovery always passes, so an automation never misses the end of an outage; a maintenance holds everything back. The counts are kept in memory (24 h, reset by a restart).

**Settings → Events** lists each kind with its limits and what it sent and held over 24 h; **New automation** picks the event, the integrations (optional, as a condition on `domain`) and where to send it (a notify action or a persistent notification), shows its YAML, then **Create the automation** (Home Assistant's automation editor, which reloads the automations) or **Copy the YAML**.

```yaml
triggers:
  - trigger: event
    event_type: system_hub_health
    event_data:
      kind: integration_failed
conditions:
  - condition: template
    value_template: "{{ trigger.event.data.domain in ['freebox', 'netatmo'] }}"
actions:
  - action: notify.mobile_app_phone
    data:
      message: "{{ trigger.event.data.title }} failed"
```

### Diagnostics

**Settings → Devices & services → System Hub → ⋮ → Download diagnostics** gives the options, the modules turned on and the state of each one. Integration titles, notify actions and tokens are redacted.

## Panel

**System Hub** in the sidebar (administrators only) gathers everything on one page: an illustrated banner at the top, then the tabs — **Status**, the five groups (**System**, **Security**, **Reliability**, **Maintenance**, **Devices**) with their modules as sub-tabs (pills under the tabs), and **Settings**. A group shows only when one of its modules is on; its tab carries a badge with how many modules need a look. The tab shown is in the address (`/system-hub/watchdog`, `/system-hub/devices`…), so a link or a reload opens it again.

### Status tab

The **Status** tab scores the health out of 100: 100, minus 15 per area needing action, 5 per area to watch and 1 per area with something to know. Its score card shows the score as a ring, the points to check and their counts; then come the areas to handle first, each with **View**. Beside them, **Last 24 hours** lists what System Hub did (the Sentinel's reloads and plug cycles, the automatic backup, the night's purge) and **In progress** what runs now (debug sessions); **Suggestion** proposes to leave the device that writes a quarter of the database's states or more out of the recorder (**Advised configuration** opens the Database tab, **Ignore** hides it in this browser). An integration the Sentinel gave up on has **Try again** on its row. Under them, one card per group, like the tabs: its score as a bar and a line per area.

| Cap | The score is 60 at most while |
|---|---|
| Backups | the last backup failed |
| Disk | a disk is above its red threshold, or the disk forecast says it is full within 7 days |
| Security | passwords are written in clear in the YAML files |
| Host health | the Supervisor calls the system unhealthy |

A capped score shows a red band naming the caps, with the score without them. **To handle first** lists every area that is not fine with its gain — the points the score wins once that area is fine, caps included (*+15 pts*) — the biggest gain first.

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/status-score.png" alt="Status tab score card, the health score and the counts" width="640"></p>
<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/status-score-dark.png" alt="Status tab score card, the health score and the counts, dark theme" width="640"></p>

The sidebar entry carries a badge with the number of points to check, in the Status tone (green when healthy, amber to watch, red for a problem), like the notifications count. It is refreshed by the panel when open, else every 5 minutes on an administrator's page.

<p align="center"><img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/sidebar-badge.png" alt="System Hub sidebar entry with the count badge" width="256"> <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/sidebar-badge-dark.png" alt="System Hub sidebar entry with the count badge, dark theme" width="256"></p>

### Screenshots

<details>
<summary>Every tab, light and dark</summary>

| Tab | Light | Dark |
|---|---|---|
| Status | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-status.png" alt="Status tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-status-dark.png" alt="Status tab, dark theme" width="400"> |
| Resources | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-system.png" alt="Resources tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-system-dark.png" alt="Resources tab, dark theme" width="400"> |
| Containers | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-containers.png" alt="Containers tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-containers-dark.png" alt="Containers tab, dark theme" width="400"> |
| Database | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-database.png" alt="Database tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-database-dark.png" alt="Database tab, dark theme" width="400"> |
| Startup | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-startup.png" alt="Startup tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-startup-dark.png" alt="Startup tab, dark theme" width="400"> |
| Security · Logins | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-security.png" alt="Security · Logins tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-security-dark.png" alt="Security · Logins tab, dark theme" width="400"> |
| Security · Accounts | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-security-accounts.png" alt="Security · Accounts tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-security-accounts-dark.png" alt="Security · Accounts tab, dark theme" width="400"> |
| Security · Add-ons & config | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-security-system.png" alt="Security · Add-ons & config tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-security-system-dark.png" alt="Security · Add-ons & config tab, dark theme" width="400"> |
| Security · Outbound | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-security-outbound.png" alt="Security · Outbound tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-security-outbound-dark.png" alt="Security · Outbound tab, dark theme" width="400"> |
| Logs | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-logs.png" alt="Logs tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-logs-dark.png" alt="Logs tab, dark theme" width="400"> |
| Sentinel | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-watchdog.png" alt="Sentinel tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-watchdog-dark.png" alt="Sentinel tab, dark theme" width="400"> |
| Outages | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-outages.png" alt="Outages tab, an outage of seven devices unfolded" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-outages-dark.png" alt="Outages tab, an outage of seven devices unfolded, dark theme" width="400"> |
| Automations | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-automations.png" alt="Automations tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-automations-dark.png" alt="Automations tab, dark theme" width="400"> |
| Updates | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-marketplace.png" alt="Updates tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-marketplace-dark.png" alt="Updates tab, dark theme" width="400"> |
| Backups | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-backups.png" alt="Backups tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-backups-dark.png" alt="Backups tab, dark theme" width="400"> |
| Purge | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-purge.png" alt="Purge tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-purge-dark.png" alt="Purge tab, dark theme" width="400"> |
| Versioning | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-git-sync.png" alt="Versioning tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-git-sync-dark.png" alt="Versioning tab, dark theme" width="400"> |
| Silent devices | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent.png" alt="Silent devices tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-dark.png" alt="Silent devices tab, dark theme" width="400"> |
| Batteries | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-batteries.png" alt="Batteries tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-batteries-dark.png" alt="Batteries tab, dark theme" width="400"> |
| Cleanup | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-orphans.png" alt="Cleanup tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-orphans-dark.png" alt="Cleanup tab, dark theme" width="400"> |
| Maintenance mode | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-maintenance.png" alt="Maintenance mode band over the Status tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-maintenance-dark.png" alt="Maintenance mode band over the Status tab, dark theme" width="400"> |
| On a phone | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-phone.png" alt="Panel on a phone" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-phone-dark.png" alt="Panel on a phone, dark theme" width="300"> |
| On a phone, tall header | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/phone-tall.png" alt="Panel on a phone" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/phone-tall-dark.png" alt="Panel on a phone, dark theme" width="300"> |

</details>

<details>
<summary>Animated headers</summary>

Each tab and sub-tab opens on a few objects of its own — the house, the score and a tile per group for Status, dials with the real CPU, RAM, temperature and disk values, a stack of containers, the lowest batteries, the boxes waiting for an update… — that follow its status, on a wall in the colour of its group, with a night picture in the dark theme.

| Header | Light | Dark |
|---|---|---|
| Status, critical | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-status.gif" alt="Status, critical header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-status-dark.gif" alt="Status, critical header animation, dark theme" width="400"> |
| Status, to watch | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-status-health.gif" alt="Status, to watch header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-status-health-dark.gif" alt="Status, to watch header animation, dark theme" width="400"> |
| Status, all good | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-status-fine.gif" alt="Status, all good header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-status-fine-dark.gif" alt="Status, all good header animation, dark theme" width="400"> |
| Resources | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-system.gif" alt="Resources header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-system-dark.gif" alt="Resources header animation, dark theme" width="400"> |
| Host health | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-system-host.gif" alt="Host health header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-system-host-dark.gif" alt="Host health header animation, dark theme" width="400"> |
| Containers | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-containers.gif" alt="Containers header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-containers-dark.gif" alt="Containers header animation, dark theme" width="400"> |
| Database | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-database.gif" alt="Database header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-database-dark.gif" alt="Database header animation, dark theme" width="400"> |
| Startup | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-startup.gif" alt="Startup header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-startup-dark.gif" alt="Startup header animation, dark theme" width="400"> |
| Security | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-security.gif" alt="Security header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-security-dark.gif" alt="Security header animation, dark theme" width="400"> |
| Security · Accounts | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-security-accounts.gif" alt="Security · Accounts header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-security-accounts-dark.gif" alt="Security · Accounts header animation, dark theme" width="400"> |
| Security · Add-ons & config | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-security-system.gif" alt="Security · Add-ons & config header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-security-system-dark.gif" alt="Security · Add-ons & config header animation, dark theme" width="400"> |
| Security · Outbound | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-security-outbound.gif" alt="Security · Outbound header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-security-outbound-dark.gif" alt="Security · Outbound header animation, dark theme" width="400"> |
| Logs | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-logs.gif" alt="Logs header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-logs-dark.gif" alt="Logs header animation, dark theme" width="400"> |
| Sentinel | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-watchdog.gif" alt="Sentinel header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-watchdog-dark.gif" alt="Sentinel header animation, dark theme" width="400"> |
| Outages | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-outages.gif" alt="Outages header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-outages-dark.gif" alt="Outages header animation, dark theme" width="400"> |
| Automations | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-automations.gif" alt="Automations header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-automations-dark.gif" alt="Automations header animation, dark theme" width="400"> |
| Configuration | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-configuration.gif" alt="Configuration header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-configuration-dark.gif" alt="Configuration header animation, dark theme" width="400"> |
| Updates | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-marketplace.gif" alt="Updates header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-marketplace-dark.gif" alt="Updates header animation, dark theme" width="400"> |
| Updates, installing | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-marketplace-installing.gif" alt="Updates header animation while installing" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-marketplace-installing-dark.gif" alt="Updates header animation while installing, dark theme" width="400"> |
| Backups | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-backups.gif" alt="Backups header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-backups-dark.gif" alt="Backups header animation, dark theme" width="400"> |
| Purge | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-purge.gif" alt="Purge header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-purge-dark.gif" alt="Purge header animation, dark theme" width="400"> |
| Versioning | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-git-sync.gif" alt="Versioning header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-git-sync-dark.gif" alt="Versioning header animation, dark theme" width="400"> |
| Silent devices | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-silent.gif" alt="Silent devices header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-silent-dark.gif" alt="Silent devices header animation, dark theme" width="400"> |
| Batteries | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-batteries.gif" alt="Batteries header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-batteries-dark.gif" alt="Batteries header animation, dark theme" width="400"> |
| Cleanup | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-orphans.gif" alt="Cleanup header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-orphans-dark.gif" alt="Cleanup header animation, dark theme" width="400"> |
| House | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-house.gif" alt="House header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-house-dark.gif" alt="House header animation, dark theme" width="400"> |
| YAML | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-yaml.gif" alt="YAML header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-yaml-dark.gif" alt="YAML header animation, dark theme" width="400"> |
| Settings | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-settings.gif" alt="Settings header animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/header-settings-dark.gif" alt="Settings header animation, dark theme" width="400"> |

</details>

## Modules

Each module below: what its tab shows, its settings, entities, actions and events. The actions are for administrators unless said otherwise.

### Resources

The **Resources** tab shows CPU, RAM, temperature and disk as rings with their last 24 hours, swap, load, network, uptime, IP address, Core and OS versions (orange with an update), database size, the wear of the host's disk (SSD / eMMC, from the Supervisor's *Disk lifetime* sensor, off by default; orange from 80 %, red from 90 %) and backups, history charts (1 h to 7 days), every disk and the processes System Monitor watches. Values turn orange then red from the thresholds of **Settings → System ⚙** (CPU 70/90 %, RAM 70/90 %, disk 80/90 %, temperature 70/85 °C, swap 50/80 %). Virtual network interfaces (Docker, `hassio`, `veth…`, bridges, tunnels, WireGuard, Tailscale) are left out.

Buttons: **Reload configuration**, **Restart Home Assistant** (refused while the configuration is invalid) and, with Home Assistant OS or Supervised, **Reboot the host** — each confirmed first — next to the shortcuts chosen in **Settings → Display**.

It reads the System Monitor sensors: see [System Monitor](#system-monitor) for the sensors to enable.

**Disk forecast**, in the column beside the charts:

- **Disks**: a straight line through the last 30 days of each disk's use (Home Assistant's long-term statistics of the System Monitor sensor), its pace in points a week and the day it would be full. Full within 30 days is to watch on the Status tab, within 7 days a problem. A forecast needs 7 days of statistics.
- **What grows the most**: the size of the local backups (`/backup`), media (`/media`), share (`/share`), the database, the logs and the Purge module's folders, measured once a night (and 10 minutes after a start when today is not measured yet), with their growth a week. Only what is on the configuration's disk is measured: a network share mounted under `/media` or `/share` is never walked. Kept 35 days; a folder with more than 200,000 files is counted in part.

### Containers

Home Assistant's own containers, read from the Supervisor: **Core**, the **Supervisor**, its **plugins** (audio, cli, dns, multicast, observer) and every **add-on**. For each: state and since when, version and update, CPU, memory, network and disk, with the last 24 hours of CPU and memory. The plugins share one row, a chip each with its version and memory (its image in the title); one down leaves the row for its own line at the top. A plugin the Supervisor has disabled is not listed: **cli** since Home Assistant OS 19, which runs the `ha` command on the host, and **multicast** on new installations. The tab also lists the processes System Monitor watches. **Monitoring only**: nothing is ever started, stopped or restarted.

A container **should run** when it is Core, the Supervisor, a plugin, or an add-on set to start at boot; it is **down** when it should run and doesn't. Going down creates a persistent notification once the container has stayed down for the **delay** (2 minutes by default, checked at each refresh), coming back dismisses it; one back before the delay is told neither way. Nothing is notified while Home Assistant starts.

| Setting | Default | Description |
|---|---|---|
| Refresh interval | 60 s | Between two reads of the Supervisor, 10 to 3600 s |
| Notify | on | Notify when a container that should run stops, and when it is back |
| Delay before telling | 2 min | Minutes a container must stay down before it is notified (0 = at once) |
| Notify actions | none | Also send with these actions (`notify.mobile_app_phone`…); a persistent notification is created too, unless turned off in **Settings → Notifications → Alert channels** |
| Processes that may be stopped | none | System Monitor process sensors allowed to be stopped: shown grey, no problem on the Status tab or the cards |

| Entity | Description |
|---|---|
| `sensor.system_hub_containers_running_containers` | Containers running. Attributes: `total`, `error`, `containers` (each with `slug`, `name`, `kind`, `state`, `since`, `version`, `version_latest`, `update_available`, `boot`, `expected`, `down`, `cpu_percent`, `memory_usage`, `memory_limit`, `memory_percent`, `network_rx`, `network_tx`, `blk_read`, `blk_write`) |
| `sensor.system_hub_containers_stopped_containers` | Containers that should run and don't. Attribute: `containers` (`slug`, `name`, `state`) |
| `sensor.system_hub_containers_last_update` | End of the last successful read |

**Action `system_hub.containers_refresh`**: reads the containers now.

```yaml
# Notify when an add-on stays stopped
triggers:
  - trigger: numeric_state
    entity_id: sensor.system_hub_containers_stopped_containers
    above: 0
    for: "00:10:00"
actions:
  - action: notify.mobile_app_phone
    data:
      message: >-
        Stopped: {{ state_attr('sensor.system_hub_containers_stopped_containers', 'containers')
        | map(attribute='name') | join(', ') }}
```

### Database

The **Database** tab reads the recorder's database (SQLite, MariaDB / MySQL or PostgreSQL) on demand:

- **Size** against a limit (2 GiB by default, **Settings → Database ⚙**), its growth over 7 and 30 days, the space a repack would free, the retention and the states written in 24 hours
- **Tables**, the biggest first, with their rows and size
- **Devices that write the most** in 24 hours, each unfolding to its entities: tick some to **Purge their history** or copy the `recorder: exclude:` lines
- **Advised configuration**: the integrations that write a lot of states nobody reads, as `entity_globs` wildcards ready to copy into `configuration.yaml`, with the states a day it saves
- **Orphaned statistics**: the recorder's long-term statistics whose entity is gone or no longer has a `state_class` (nothing new is recorded, the old rows are kept), the biggest first, with their rows, their months and their size (MariaDB / MySQL, PostgreSQL); Energy history and entities that still exist are read-only. Only Recorder statistics with no entity in either the state machine or the registry can be selected. Confirmation repeats the source, registry and Energy checks.
- **State storms**: the entities that change state far faster than usual, caught live — at least **State storm from** changes a minute (60 by default, `0` turns it off) on average over the last 5 minutes, once those 5 minutes are counted — with their pace, integration and device, the fastest first. One stays listed until its pace falls under half that rate. Counted in the bus's own filter (one increment per state change, nothing written); nothing is excluded from the recorder for you
- **Purge and repack** (asked first)

| Entity | Description |
|---|---|
| `sensor.system_hub_database_database_size` | Size of the database, read every 15 minutes (so the recorder keeps its history). Attribute: `engine` (`sqlite`, `mysql`, `postgresql`) |

With MySQL 8, sizes can lag up to a day (`information_schema_stats_expiry`); MariaDB reads them live.

#### Statistics

The **Statistics** view of the Database tab lists the recorder's statistics by the space they take (their share of the statistics tables, when the database tells their size; else by rows), the heaviest 50 first, with their hourly and 5-minute rows, their unit, and what Home Assistant's own check says: **unit changed**, **Energy** (named by the Energy settings: never changed here), orphaned (entity gone, no longer measured). A statistic whose unit changed opens a **correction assistant** in four steps: **Range** (its whole history: Home Assistant changes it at once), **Preview** (Home Assistant only reports a unit change it cannot convert — it converts the others by itself — so the unit is renamed and the values stay as they are), **Export** (its hourly values as a CSV — required) and **Apply**, through the recorder's own command (the unit renamed, with its unit class), the statistic read again first.

#### Energy

The **Energy** view of the Database tab checks what the Energy dashboard reads, through Home Assistant's own checks and the recorder's hourly statistics of the last 30 days (nothing is stored):

- each source (grid import and export, solar, battery, gas, water, individual devices), the problems first: what Home Assistant's check says (unit, state class, entity gone, not recorded…), a **jump** (an hour over 20 times the usual one and over 1 kWh, whatever the unit), a **gap** (2 hours or more with no statistic, or nothing since) and a **reset** (an hour going down)
- **Standing load**: the lowest grid import between 2 and 5 at night (in Home Assistant's time zone), median of the last 7 nights, in W and kWh a year
- **By room**: the individual devices' share, by area, and how much of the grid import they cover
- a source opened: what correcting a jump would do (the sum adjusted in **Developer tools → Statistics**, linked), its hours as a CSV, and **Replace this source**: pick another statistic to see whether it fits (unit, state class) and where each history starts — the change itself is made in the Energy settings

Read only.

> [!TIP]
> To go further on storage alone, [Storage Manager](https://github.com/johnnyh1975/ha_storage-manager) (custom integration) runs well beside System Hub: it sets how long each entity keeps its history.

### Host health

With the Supervisor only (Home Assistant OS, Supervised), a tab beside Resources, nothing to turn on: what the Supervisor's resolution center says is wrong, and the host's vitals.

- **Unhealthy** (updates blocked) and **unsupported** reasons, each code in words (a code System Hub does not know is shown as it is)
- **Issues** with the fixes the Supervisor suggests: **Apply** one, or **Dismiss** the issue until the Supervisor raises it again. **Always ignore** remembers it (by its type, context and reference): it no longer counts in the state of the host and moves to **Ignored issues**, where **Stop ignoring** takes it back. When the Supervisor flags `no_current_backup`, System Hub cross-checks recent backups against essential components (Home Assistant configuration, history/database, all installed add-ons, `share` and `ssl`): covered backups carry no health-score penalty, incomplete ones list what is missing, no recent backup is flagged as needing action, and **Apply: make a full backup** confirms upfront that the copy will not be encrypted and where Supervisor will save it
- **Host reboot pending** (asked by an update), with **Reboot the host**
- **Disk wear** of the eMMC or SD card (to watch from 75 %, needing action from 90 %), the **clock** synchronised or not, and **under-voltage** when the Raspberry Pi power integration is set up

Read in the background and kept a minute; **Check again** reads it at once. An unhealthy system caps the Status score at 60.

### Startup

The **Startup** tab measures each start of Home Assistant: the time from its process starting to *Home Assistant has started*, and the setup time of each integration (Home Assistant's own timings). The last 10 starts are kept.

- Tiles: the last start, the usual one (median of the starts before), the difference, the version at the last start
- **Last starts**: a bar per start, the last one highlighted
- **Integrations, the slowest first**: each with its time and its usual time; one at least 1 s **and** 30 % slower than usual is flagged (on the tab, the Status tab and in the weekly report), so a slowdown after an update shows at once
- **Acknowledge**: the flagged integrations stay listed without a warning, until the next start

The two thresholds are set in **Settings → Startup ⚙** (**Slower by at least**, 1 s by default; **And by at least**, 30 %). Turned on (or System Hub added) after a start, that start is kept without its duration. No entities.

### Security

Four sub-tabs, each with its own address:

- **Logins**: the **certificates** (below), refused logins over 7 days by address (Internet or local, banned or not), with **Ignore** or **Acknowledge**; the IP ban and `ip_bans.yaml`; exposure (HTTPS, trusted proxies, IP ban, Home Assistant Cloud). Each refused login from the Internet makes a notification (once an hour per address). Bans are tracked by default; turn off **Track IP bans** to neither record nor show them (refused logins are still recorded)
- **Accounts**: role, 2FA, last activity, sessions; **Ignore** an administrator that can't have 2FA (used by a long-lived token only, say): still listed as *2FA ignored*, no longer counted (`ignored_mfa` in the Security settings, a list of user IDs); long-lived tokens, the unused ones (90 days by default) flagged, **Revoke**; the **sessions** of each account (apps and browsers: what signed in, from which address, when), the inactive ones flagged, **Sign out** one, or **Sign out the others** of an account at once — never the session the panel is opened with, nor a system account's, and no token ever shown
- **Access review**, at the top of Accounts, the riskiest first: a session or a long-lived token used from a **public address its account never used** (an Internet address: local and shared ones such as Tailscale's `100.64.0.0/10` are left out) (the addresses are kept per account in `.storage/system_hub.access_seen`; the first review takes those in use as known, and is kept even when there are none; **It's me** keeps one), the entities **exposed** to Assist and the cloud assistants (locks, alarms, garage doors, gates and valves named), a **mobile app** registered in the last 7 days, and a **sign-in asked again** by an integration. **Revoke…** first says what stops — the app or browser signed out, or whatever uses the token losing its access, with its last request — then asks
- **Add-ons & config**: add-ons with their protection mode off, full hardware access or host network (**Allow** one that needs it); passwords, tokens and keys written in clear in the YAML files instead of `!secret` (never the value); a copy an application wrote of its settings (Zigbee2MQTT's `configuration_backup_v3.yaml`, say) is marked *Backup copy*: it keeps the old password even once the live file uses a secret. **Ignore** one that is not a credential: still listed, no longer counted (`ignored_clear` in the Security settings, as `file:path`, `configuration.yaml:mqtt.password`) With ESPHome, the nodes whose API is not encrypted, or still uses a password (shown, not counted in the Status).
- **Outbound** (off by default, **Track outbound connections**): the hosts Home Assistant contacts, grouped by integration, new hosts flagged until marked **Known**

Home Assistant keeps no history of refused logins: the module records them from when it is turned on. Settings in **Settings → Security ⚙**.

**Certificates**: the certificates of `/ssl` (Let's Encrypt, DuckDNS, your own: `*.pem`, `*.crt`, `*.cer`; keys, CA chains and certbot's `archive/` left out, only the latest for the same names), the one the http integration serves (`ssl_certificate`) and the one shown at the external address when it is `https` (a reverse proxy's included), each with its names, issuer and days left. One that expires within **Certificate warning** (30 days by default) is to watch, an expired one is a problem. Read with the rest of the tab, kept an hour.

<details>
<summary>How outbound tracking works</summary>

Three lookup functions are wrapped (aiohttp's resolver, the event loop's and `socket.getaddrinfo`) while the option is on, and put back when it is turned off, so nothing is hooked while off. Only new connections are seen, not the add-ons nor the Supervisor. A connection is attributed to the integration whose code asks, else to Home Assistant, else to **Unattributed**. The hosts seen during the first day count as known. Kept in memory (500 hosts, 7 days), saved at most once an hour; the time spent is shown under the list.

</details>

### Logs

Home Assistant's log grouped by integration, the most errors first: how many times each message came, when, its source and traceback, by level (errors, warnings, all) and period (1 h, 24 h, since start). **Reload** an integration, **Ignore** a message, **Clear the log**. The errors tile says how many of them are frequent; the level filters the list, not the tiles. Only frequent errors count as a problem on the Status tab (*21 frequent errors · 24 h*): from **Errors that make a problem** (10 by default, **Settings → Logs ⚙**).

**Debug sessions**: pick an integration (or **Debug** on its row) and a duration, 5 minutes to 2 hours. Its loggers — its own package and the libraries its manifest names — go to DEBUG, and what they write is kept in memory (at most 20,000 lines, the oldest dropped). When the time is up, on **Stop**, or when System Hub unloads, every level is put back exactly as it was found. **Download** gives the session's lines as a `.log` file, with IP and MAC addresses, e-mails, tokens, passwords, long keys and the integration's own configuration values replaced by `[redacted]`. The last 5 sessions stay downloadable until Home Assistant restarts; a restart also ends a running session (the levels come back from the configuration). Administrators only.

A session can also follow an **ESPHome device** (its own log lines at DEBUG, asked from the device through the connection Home Assistant already has, for the session only: the level is the connection's, so at the end it is put back to what the ESPHome integration asks for — its *subscribe to logs* option — or turned off; after a reboot of the device its logs are asked for again, and the session says so) or an **MQTT topic** (`#` and `+` allowed; each message with its time, topic and payload, 2,000 at most). Same durations, same end, same redacted report.

**Retained messages** (with MQTT): type a topic filter and **Show the retained messages**: what the broker keeps under it, read for 2 seconds (a removed device often leaves some behind). **Clear the n**, asked first, sends an empty retained message to each topic of that preview, and to no other; a preview older than 10 minutes must be shown again first.

### Sentinel

Reloads the integrations whose entities are all unavailable, and power cycles hung devices through their smart plug (formerly Integration Watchdog). The tab lists the unavailable and given-up integrations, with **Check now** and **Try again**, the power cycles and the recent reloads.

| Setting | Default | Description |
|---|---|---|
| Check interval | 5 min | Between two checks, 1 to 1440 min |
| Grace period | 15 min | How long every entity of an integration must be unavailable before a reload; nothing is reloaded during this time after a start |
| Grace period per integration | — | One line per integration, `domain: minutes` (`zha: 30`) |
| Reloads in a row | 3 | Reloads before giving up, 1 to 10 |
| Ignored entries / integrations | none | Never reloaded |
| Pause entity | none | An `input_boolean`, `switch`, `binary_sensor` or `schedule`: nothing is reloaded while it is on |
| Notify actions | none | Also send each notification with these actions; a persistent notification is created too, unless turned off in **Settings → Notifications → Alert channels** |

**When is an integration reloaded?** When it is loaded or its setup failed, it is not a helper (template, group…), **every** enabled entity is `unavailable` for at least the grace period (buttons left out: their state is only when they were last pressed), and Home Assistant has run for at least the grace period. The check is per integration entry, not per device.

**Limits**: a reload that doesn't help is retried after the grace period, then twice that, and so on up to **Reloads in a row** (15, 15 then 30 minutes with the defaults). Then Sentinel gives up, notifies, and raises a repair in **Settings → Repairs** whose **Try again** starts over. It retries by itself once an entity has been available again for the current delay. The count survives restarts.

#### Devices powered by a plug

A TV, a power strip or a gaming PC behind a smart plug you switch off on purpose goes unavailable as expected. Declare it in **Settings → Plugs → Add a plug**: the plug (a `switch`, an `input_boolean` or a `light`) and the devices on it — a plug may power several devices, a device is on one plug only.

| Field | Default | Description |
|---|---|---|
| Smart plug | — | The switch you turn off on purpose (not one of the devices it powers) |
| Devices on it | — | Each with all its integrations: a TV seen by Bravia, Android TV Remote and DLNA is one device |
| Also when the plug is unavailable | on | An unreachable plug counts as off |
| Grace period after switching on | 5 min | Minutes the devices get to come back once the plug is on, 0 to 120 |

While the plug is off (or unavailable), and for its grace period after it is switched on, its devices are **powered off**: the Sentinel neither reloads their integrations (an integration whose entities are all on such devices is listed in grey, *off on purpose: not reloaded*) nor power cycles them, **Silent devices** lists them in grey after the others (a **Powered off** tile counts them) instead of silent, and **Automations** does not list their entities as unavailable — they count their minutes again from the end of the grace period. Saving the list reloads System Hub. Until a list is saved, the devices of the Sentinel's power cycles count as on their plug.

#### Power cycles

For a device that only comes back once its power is cut (a router, a hub, a camera): **Settings → Sentinel ⚙ → Add a power cycle**.

| Field | Default | Description |
|---|---|---|
| Device | — | The device to restart: all its entities (the plug left out) must be unavailable; a connectivity sensor that is off (a ping, the *online* sensor of an integration) counts as unavailable |
| Smart plug | — | The `switch` that powers it |
| Unavailable for | 10 min | Before the plug is switched off, 1 to 1440 min |
| Minimum unavailable devices | 1 | At 1, monitor only the chosen device. At 2 or more, require the chosen device and enough other devices on the same integration entry to remain unavailable for the full delay. |
| Off for | 10 s | Before it is switched on again, 1 to 300 s |

Existing rules stay at 1. Use **Edit a power cycle** to change one rule. For a shared gateway with seven outlets, a threshold of four requires the selected outlet and at least three others. Each device counts once. The history shows how many affected devices reported a value at the next check. This observation cannot establish what caused the recovery.

Before enabling a group threshold, check which devices belong to the same integration entry. For example, a single controller might manage two gateways on separate supplies. An outage behind the second gateway can then contribute to the first gateway’s threshold. Avoid automatic gateway power cycling when the entry spans independent supplies. A threshold of 1 allows the selected device alone to trigger a cycle.

Rules using the same switch entity share a retry delay. If one rule cycles a plug after a 10-minute outage, every rule using that plug waits at least 10 minutes after the attempt finishes. A second consecutive attempt by that rule sets a 20-minute wait. Failed attempts also start the wait. Skipped rules keep their attempt counts. The saved deadline survives a restart. Other switches continue independently.

A plug that is off or unavailable is left alone, and is always switched on again (even after a restart). Power cycles follow the same limits as reloads.

**Why it waits.** Under each unavailable integration and each unavailable device of a power cycle rule, the tab says what the last check decided: **Waits** (Home Assistant just started, its grace period, before the next attempt, the last attempt still settling, fewer devices down than the rule needs), **Held** (pause switch on, maintenance mode, given up until it recovers, plug not on) or what it did (reloaded, power cycled, failed). The time a wait ends is shown.

#### Entities, actions and events

| Entity | Description |
|---|---|
| `sensor.system_hub_sentinel_unavailable_integrations` | Integrations whose entities are all unavailable. Attributes: `integrations` (`domain`, `title`, `entry_id`, `since`, `reloads`, `gave_up`), `ignored`, `max_reloads`, `paused` |
| `sensor.system_hub_sentinel_last_reload` | Last reload. Attributes: `domain`, `title`, `entry_id`, `success`, `reloads`, `history` (the last 20 reloads, power cycles and give-ups) |
| `sensor.system_hub_sentinel_last_check` | End of the last check |
| `sensor.system_hub_sentinel_reloads_in_24_h` | Reloads of the last 24 hours. Attributes: `failed`, `integrations` |
| `button.system_hub_sentinel_check_now` | Runs a check now |

| Action | Description |
|---|---|
| `system_hub.watchdog_check` | Runs a check now and waits for the reloads |
| `system_hub.watchdog_reset` | Starts over for one integration (`entry_id`): forgets its reloads, deletes its repair and reloads it now |

| Event | Data |
|---|---|
| `system_hub_integration_reloaded` | `entry_id`, `domain`, `title`, `success`, `unavailable_since`, `attempt`, `max_reloads` |
| `system_hub_device_power_cycled` | `device_id`, `name`, `switch`, `success`, `unavailable_since`, `attempt`, `max_reloads` |
| `system_hub_outage` | `state` (`started` once an integration, or a device of a power cycle rule, is still unavailable after its grace period; `ended` when it is back), `kind` (`integration` or `device`), `entry_id` and `domain` or `device_id`, `title`, `since`, `duration` (seconds, on `ended`). Not sent during the grace period after a start. |

```yaml
# Log each reload in the logbook
triggers:
  - trigger: event
    event_type: system_hub_integration_reloaded
actions:
  - action: logbook.log
    data:
      name: System Hub Sentinel
      message: >
        reloaded {{ trigger.event.data.title }} ({{ trigger.event.data.domain }}),
        attempt {{ trigger.event.data.attempt }}/{{ trigger.event.data.max_reloads }}
```

```yaml
# Tell the phone when an integration has been down past its grace period, then when it is back
triggers:
  - trigger: event
    event_type: system_hub_outage
actions:
  - action: notify.mobile_app_phone
    data:
      message: >
        {{ trigger.event.data.title }}
        {{ 'is down' if trigger.event.data.state == 'started'
           else 'is back after ' ~ (trigger.event.data.duration // 60) ~ ' min' }}
```

### Outages

**Reliability → Outages** (always there, nothing to turn on) lists the devices that went offline over the last 7 days, read from the recorder when the tab opens (kept 5 minutes, **Refresh** reads again). A device is offline while every one of its recorded, enabled entities is unavailable; it is back as soon as one answers. Devices that went offline within 60 s of one another (each within 60 s of the previous one) make one incident. The 5 minutes after Home Assistant started are left out (its integrations loading), and a device on a plug of **Settings → Plugs** that was off at the time is listed as **Powered off**, not as an outage.

Pick an incident to unfold it:

- **First affected**, **Group** (how many devices, out of the integration's), how long the group took to go down, the **Shared upstream** device most of them route through (the registry's gateways) and **Repeated**: how many incidents of the week began with the same device.
- A **Timeline** of each device offline, with the moments the integration logged warnings or errors and the Sentinel acted.
- **In the logs at the time**: the integration's warnings and errors from 2 minutes before to 5 minutes after (Home Assistant's System Log, kept since it started).
- **Sentinel**: what it did (reloaded, power cycled, gave up) and, for a power cycle rule on one of the devices still waiting, why — the delay not reached yet (and when), too few devices offline for a shared gateway, or the Sentinel paused.

A shared outage is a pattern, not a proven cause: nothing is restarted or switched from this tab. Without the recorder, the tab says so. Up to 50 incidents are shown, the newest first.

In **House**, a device's sheet shows its **Last 7 days**: disconnects, availability, its last reading, a bar per day, the devices that went offline with it last time (with how many seconds later) and **Open the outage**.

### Automations

**Not run for 60 days**: the automations whose last run (`last_triggered`) is older than **Inactive after** (60 days by default), or that never ran (unless created within that time), those turned off last — each with **Trace**, **Edit**, **Turn off** and **Ignore**. Read from the automations themselves: no other integration needed. Shown on the Status tab as something to know.

**Failed automations**: at each run, System Hub reads the automation's trace once the run has ended and keeps the real failures — an error, a `stop` with `error: true`, a step that failed under `continue_on_error` — never a `condition` action not met, a run skipped by the automation's mode or one cancelled. Each with its error, the failed step, its failures in a row, **Trace**, **Edit** and **Clear**. An automation with several triggers is followed per trigger: a run that goes fine on one doesn't clear the failure of another. A run still waiting after a minute is not classified.

**Unavailable linked entities**: the entities the automations, scripts and scenes use — those they reach through a device or an area target too, limited to the domain of the action (`light.turn_off` on an area reaches its lights only) — listed once `unavailable` for **Unavailable for** (15 minutes by default), with what uses them. `unknown` doesn't count; a template is never guessed. **Refresh** reads the entities used again (done by itself when the automations are reloaded, and every 20 minutes for the scripts). **Ignore** is for an entity that is expected to be unavailable, such as a phone's next alarm when none is set: it is no longer counted (tab, Status, sensor, card, Repairs issues, events) and stays in **Linked entities ignored**, where **Stop ignoring** takes it back.

Both lists live in memory: they start empty after a restart. An automation, an entity or a device can be left out for good (ignored devices, entities, labels), for one list only, or while a condition is not met (**Conditional labels**: a label tied to an entity and its states, such as `binary_sensor.home_occupied` in `on` — what carries the label is watched only while someone is home, and the automations with it are left alone for **Grace after a condition** once everyone is back).

These cards follow, read on demand, nothing ever run:

- **Why didn't it run?**: pick an automation and a period (24 h, 3 or 7 days): its traced runs counted by how they ended (ran to the end, stopped by a condition, skipped while one was running, failed), the condition that stopped them with what it read and what it wanted, and **Traces**. No run at all: turned off, or its triggers never fired (only the last runs are traced). Below, the actions whose target reaches no entity or that no integration offers, then a **Timeline**, newest first: the runs (with the trigger and the error of a failed one), when the automation was turned off or on, and the changes of its state triggers' entities (read from the recorder: literal `entity_id` with `to` and/or `from`, no `for` or attribute) that started nothing — with why when it can be told: the automation was off, or a run was going on in mode single.
- **Opposing commands**: opposite on/off, cover or lock commands sent to the same explicit entity by different monitored automations within five seconds: one line per entity and pair of automations (the last 30), with how many times and the latest. A command from anywhere else in between (you, another automation) is no conflict. These are possible conflicts, not proof of failure. Each automation opens in its editor; **Dealt with** takes the line off until it happens again, **This is normal** never reports this entity again for these two automations (kept after a restart, listed below to be taken back). The audit refreshes every five minutes. Restarting clears the list. Indirect calls and area targets are not resolved.
- **Dry run**: pick an automation or a script: its conditions tested now, then each step of its actions — the action, the entities it reaches, how many a turn on / off would change, a notification's message rendered; enter a trigger ID and optional temporary states (`light.hall=on, person.alex=home`) to follow nested choose and if branches. A condition among the actions is tested too: false, the steps after it in its sequence are not listed. A condition turned off is ignored, as Home Assistant does. Overrides cover direct single-entity state conditions and turn-on/off estimates. Unsupported checks with overrides show unknown. Templates in messages still read live states. Delays and loops are not executed. When nothing would change, it says a second run is idempotent.
- **Code audit**: the automations and scripts with a mistake that makes them silently do nothing — a state compared with a number without `| float`, `is_state()` given a number (never true), a state trigger or condition given a number where `above` / `below` is meant — each with **Edit**.

| Setting | Description |
|---|---|
| Ignored devices | Their unavailable entities and failed automations are left out |
| Ignored entities | Entity ids or patterns with `*` and `?` (`automation.test_*`), case-insensitive |
| Ignored labels | An automation, entity or device with one of them is never watched |
| Unavailable for | 15 minutes by default: an entity used by an automation, a script or a scene is listed once unavailable this long |
| Skip automations turned off | Off by default: the entities of an automation turned off are not watched through it |
| Automations not watched for their entities | Their failures are listed, the entities they use are not watched through them |
| Failures in a row | 1 by default: failed runs in a row of the same trigger before an automation is listed |
| Failures in a row, by entity | YAML (`light.garden: 3`): an automation using one of these entities needs that many (the highest wins) |
| Automations not watched for failures | Their runs are not checked; the entities they use still are |
| Ignored errors | A failure whose error contains one of these texts (case sensitive) is ignored, the others still count |
| Linked entities ignored | Allowed to be unavailable: listed apart, never counted. **Ignore** in the tab adds one |
| Conditional labels | YAML (`home: {entity_id: binary_sensor.home_occupied, states: [on]}`): what carries the label is watched only while the entity is in one of the states; an entity missing, unavailable or unknown counts as met |
| Grace after a condition | 5 minutes by default: once a condition is met again, its automations are left alone this long (0: none) |
| Repairs issue per failed automation | Off by default: one issue in **Settings → Repairs** per failed automation, gone once it runs fine again |
| Repairs issue per unavailable entity | Off by default: one issue per entity listed, gone once it is available again |
| Inactive after | 60 days by default: an automation that hasn't run for this long is listed |
| Inactive automations ignored | Never listed as inactive (a seasonal automation); **Ignore** in the tab adds one |

#### Entities, actions and events

| Entity | Description |
|---|---|
| `sensor.system_hub_automations_failed_automations` | Failed automations. Attribute: `automations` (`entity_id`, `name`, `unique_id`, `last_error_time`, `error_message`, `error_step`, `consecutive_failures`) |
| `sensor.system_hub_automations_unavailable_linked_entities` | Unavailable linked entities. Attribute: `entities` (`entity_id`, `name`, `state`, `device_id`, `unavailable_since`, `referenced_by`, `referenced_by_details`) |

| Action | Description |
|---|---|
| `system_hub.automations_clear` | Clears the failures of an automation (`entity_id`), or all of them: listed again at its next failure |
| `system_hub.automations_rebuild` | Reads again the entities used, and lists those unavailable long enough |

| Event | Data |
|---|---|
| `system_hub_automation_failed` | `entity_id`, `name`, `error_message`, `error_step` — once, when an automation is listed |
| `system_hub_automation_recovered` | `entity_id`, `name` — when it is no longer listed |
| `system_hub_linked_unavailable` | `entity_id`, `name` — when an entity is listed |
| `system_hub_linked_available` | `entity_id`, `name` — when it is no longer listed |

These four show in the logbook.

### Configuration

A tab of the Reliability group, nothing to turn on: what Home Assistant could not load or set up, read from what it keeps in memory.

| Listed | When | Button |
|---|---|---|
| Automation, script | its configuration is invalid (Home Assistant keeps it unavailable): the validation error | **Edit** |
| Sign-in expired | a reauthentication waits | **Sign in again** |
| Retrying | not ready yet, Home Assistant keeps retrying (its last error) | **Reload** |
| Failed | failed to set up, to migrate its settings or to unload | **Reload** (setup, unload) |
| Not loaded | set up but not loaded once Home Assistant runs: its code is missing or failed to load | **Open** |

An automation or script not loaded, a sign-in expired, a failed or not loaded integration need action on the Status tab; the others are to watch. Disabled integrations and ignored discoveries are left out. The Sentinel still reloads the integrations whose entities are all unavailable.

When the Watchdog is enabled, **Reliability → Configuration** hides **Retrying** from the list, counts and badges for domains in `watchdog.ignored_integrations` and individual entries in `watchdog.ignored_entries`. Home Assistant keeps trying to reconnect. Sign-in requests and other errors remain visible.

**Voice assistants**, below, when Assist is set up: each pipeline (the preferred one marked) with its speech-to-text, conversation and text-to-speech engines — **missing** when the entity is gone or unavailable — its language, and how many of its last 10 runs ended in an error (from Home Assistant's own pipeline debug). **Test a sentence** says what Assist would understand — the intent, its slots and the entities aimed at — through Home Assistant's sentence debug, in the language of the preferred pipeline, **without carrying it out**. Read only.

### Updates

Every update in one tab (formerly Marketplace Refresh):

- **Home Assistant** (Core, Supervisor, OS), **Add-ons**, **Devices and services** (firmware…) and **Marketplace** repositories, each with its logo, versions and release notes (the notes of a repository whose last install waits for a restart too, which Home Assistant's own dialog leaves out)
- **Install** per update, **Update all** for everything (Core last, as it restarts), optionally after a backup, with the progress of each install
- **Restart needed**: when **Update all** ends and at least one Marketplace integration was updated, the restart of Home Assistant is offered at once (the configuration is checked first); until it restarts, a card at the top of the tab names the integrations waiting, with the button
- **Versions not running yet**: shown only when something installed from the Marketplace is not the version that runs, with the version available, installed and loaded. An integration compares the manifest Home Assistant read at its start with the one on disk (**Restart needed**); a card, the file this page has loaded with the one of its dashboard resource (**Refresh the page**). A card this page has not loaded is **Not checked**, as no card tells its version: open a dashboard that uses it, then come back. Dashboard resources written in YAML are not checked
- **A note of your own** on a Marketplace repository (the note button of its update): what to check after updating it, say. 300 characters at most, read and written by administrators; shown on its update before you install it, and kept from one version to the next and across restarts. Empty it or click **Remove** to clear it. It changes nothing to how the update is installed
- **Ignore for good** (the crossed-out eye of an update): its next versions too, in all of Home Assistant — see [Ignored updates](#ignored-updates)
- A server-side check of the Marketplace at the interval you choose, with the GitHub requests left
- **When it was checked**: one date, or two when the last check was not a successful one: **Last attempt** and **last successful check**. A check is successful once the whole catalog was read and, with a GitHub account connected, GitHub answered for at least one repository; the few that could not be checked are named apart. The next check is still counted from the last attempt. The last success is unknown until the first successful check with 5.25.0 or later
- **Before updating**, above the updates: Core's breaking changes that concern this installation, the Marketplace updates that need a newer Home Assistant than the one running (install them after Core), and **Blueprints → Check**: each blueprint imported from a source is compared with the version at its source (one request per blueprint, nothing saved), the inputs added and removed shown by **Compare**; **Update…** replaces it with that version once confirmed, only if the source still gives what **Compare** showed, keeping a copy of the old one (`.storage/system_hub_blueprints/`); Home Assistant reloads the automations and scripts using it. **Restore**, under the blueprints, puts a copy back (a blueprint removed from Cleanup → Inventory keeps one too)
- **Breaking changes**: Home Assistant Core's card reads the release notes of the new version (once per version) and lists the *Backward-incompatible changes* of the integrations set up here, the others only counted; **Update all** says so before installing. Not for a patch release (2026.12.0 → 2026.12.1); when several releases are skipped, only the latest one's notes are read, and the card says so. A Marketplace or device update whose notes speak of a breaking change, anywhere in them, is flagged; what Home Assistant 2026.12 says about an update beside its notes (not to interrupt it, for example) is on its card too

| Setting | Default | Description |
|---|---|---|
| Check interval | 24 h | Between two automatic checks, 1 to 168 h; `0` turns it off |
| Back up before installing updates | off | Create Home Assistant's automatic backup first; nothing is installed if it fails |
| Stale after | 365 d | Days without a commit after which a repository shows as stale in **Extension health**; `0`: never |
| Ignored updates | none | The updates never offered again, whatever the version (`ignored_updates`, a list of `update` entities) |

#### Ignored updates

The crossed-out eye of an update ignores it for good: a Marketplace repository, an add-on, a container followed by an integration (Dockhand, Portainer…), a device. Home Assistant's own **Skip** only holds until the next version; System Hub skips each new version as soon as it is reported, so the update stays off **everywhere in Home Assistant**: Settings, dashboards, sensors, **Update all**. The list is saved in System Hub's options and lasts across restarts; an entity renamed stays ignored.

They are listed under the updates: **Stop ignoring** offers the current version again. Or in YAML:

```yaml
marketplace:
  ignored_updates:
    - update.my_container_update
```

- When a new version appears, the entity is `on` for an instant before it is skipped: an automation triggered by `update` entities turning `on` can still run. Add a `for:` of a few seconds to its trigger.
- An add-on with **Auto update** on can't be skipped in Home Assistant: it is only left out of System Hub.
- With the **Updates** module turned off, new versions are no longer skipped.

**Extension health**, under the updates, lists the extensions that look abandoned or no longer fit, the most serious first, read only from what the Marketplace and the Supervisor already know (no GitHub request of its own):

| Kind | Finding |
|---|---|
| Marketplace repository | archived, removed from the store (or removed for security), stale, pre-releases only (among the releases the Marketplace already fetched), installed from a branch (no release, or the default branch chosen), needs a newer Home Assistant than the one running |
| Add-on (with the Supervisor) | deprecated, no longer offered for this system, store repository gone, stopped and started by hand (installed, never kept running) |

**Mark as checked** hides one until its findings change (saved in the options as `checked_extensions`, without a reload); **Show again** brings it back. The findings of an extension not marked checked also show on its update's card, with **Don't flag again** (the same mark).

| Entity | Description |
|---|---|
| `sensor.system_hub_updates_status` | `idle`, `running` or `error`. Attributes: `done`, `total`, `updates`, `failed`, `not_checked`, `error`, `checking`, `installing`, `install_total`, `backing_up`, `install_failed`, `github_connected`, `rate_limit_remaining`, `rate_limit_reset` |
| `sensor.system_hub_updates_last_check` | End of the last check. Attributes: `scan_interval`, `next_check` |
| `button.system_hub_updates_check_for_updates` | Starts a check |

| Action | Fields | Description |
|---|---|---|
| `system_hub.marketplace_check_updates` | `wait` | Checks every repository; with `wait: true`, ends once done and fails if a repository couldn't be checked |
| `system_hub.marketplace_check_repository` | `entity_id` | Checks these repositories only |
| `system_hub.marketplace_install_updates` | `entity_id`, `wait`, `backup` | Installs the updates one after the other (all of them by default). The Marketplace warning must have been accepted once |

**Event `system_hub_marketplace_updates_found`**: fired when a full check finds updates the previous one didn't. Data: `entry_id`, `count`, `updates` (`owner/repo`), `total`.

```yaml
# Check every night and get notified
triggers:
  - trigger: time
    at: "04:00:00"
actions:
  - action: system_hub.marketplace_check_updates
    data:
      wait: true
  - condition: template
    value_template: "{{ state_attr('sensor.system_hub_updates_status', 'updates') | int(0) > 0 }}"
  - action: notify.mobile_app_phone
    data:
      message: "{{ state_attr('sensor.system_hub_updates_status', 'updates') }} Marketplace update(s) available"
```

| View | Light | Dark |
|---|---|---|
| Check running | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-marketplace-checking.png" alt="Updates tab while a check runs" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-marketplace-checking-dark.png" alt="Updates tab while a check runs, dark theme" width="400"> |

### Backups

Home Assistant's own backups at a glance: the last one — the newest complete backup (Home Assistant and its database, no location failed), whether Home Assistant's automatic backup, one made by hand, an add-on or an automation made it (then marked **Manual**) — orange beyond 3 days by default, red when the last automatic attempt failed, the next one (Home Assistant's automatic backup, else the one of the Google Drive backup add-on, when its `enable_backup_state_sensor` option is on), each location (local, network storage, cloud) with its last copy and errors, the last 30 days and the list of the backups. **Back up now** and **Backup settings**. The age is set in **Settings → Backups ⚙**.

**Retention**, beside the locations, is read from Home Assistant's own backup settings: per location, how many copies (or days) it keeps and what the next automatic backup will delete. The **last good copy** is the newest backup that is complete (Home Assistant and its database included; with the recorder on the MariaDB add-on, that add-on; on another server, which no backup of Home Assistant can hold, Home Assistant alone) with no location failed: flagged when the next automatic backup would delete it, with **Back up now** to keep one, since the retention only ever deletes automatic backups (a manual one stays until you delete it).

**Outside retention**: Home Assistant's retention only deletes automatic backups, so those made by hand, before an add-on's update or by another tool pile up. The list opens on them (the filters show the automatic ones, or all), each compared with the latest automatic backup:

| Shown as | Meaning |
|---|---|
| **Replaced** | all it holds is in the latest automatic backup, made since, and its add-ons are still installed; ticked beforehand when older than 30 days and made by this Home Assistant |
| **Add-on uninstalled** | it holds an add-on that is no longer installed (with the Supervisor), maybe its only copy |
| **Unique content** | a folder, an add-on or Home Assistant itself is not in the latest automatic backup: its name is shown |
| **Not replaced yet** | no automatic backup since |
| **Another Home Assistant** | made by another instance that shares this location (a NAS, say), or by this one before it was reinstalled; never ticked beforehand, nor taken for the last backup or the last good copy |

**Delete selection…** asks first, with the space freed and what no other backup holds, then deletes them from every location. The last good copy can't be ticked, automatic backups are left to the retention, and nothing is ever deleted on a schedule.

#### Choosing a backup source

In **Settings → Backups**, choose the backups followed:

| Source | What counts |
|---|---|
| **Home Assistant** (default) | the newest complete backup Home Assistant lists, automatic or not |
| **Proxmox VE** | the last backup of the virtual machine that runs Home Assistant, from the timestamp sensor chosen |
| **Both, one is enough** | the best of the two: a problem on one is not a problem while the other is good |
| **Both, each followed** | the worst of the two: a problem on either one shows |
| **Automatic** | the VM's backup while it is recent and good, else Home Assistant's. Choose the sensor: the integrations have none per VM, so without one only a single `sensor.vm_…_last_backup` you named for a Home Assistant guest is found |

**Backups followed**, in the Backups tab, has a line per source: its last backup, its age, and whether it is up to date, too old, failed or unavailable.

**VM backup status** is optional. A sensor of the *Problem* class is on after a failure, as the **Backup status** of the [Proxmox VE](https://www.home-assistant.io/integrations/proxmoxve/) and [Proxmox VE Custom](https://github.com/dougiteixeira/proxmoxve) integrations; any other one is on after a success. Left empty, the **Backup status** of the same node is used when the timestamp comes from one of these integrations.

Both integrations have these sensors per **node**, disabled by default: enable **Last backup** and **Backup status** on the node's device. They tell the node's last backup job, which may not include the VM of Home Assistant: with several jobs, use a template sensor of your own for this VM.

Status, the weekly report and the administrator's System Monitor cards use this selection. On **System → Host health**, the Supervisor's `no_current_backup` warning stays visible in detail while its health-score impact checks whether a recent backup already covers essential components. The Backup now action and pre-update backups still use Home Assistant.

### Purge

Deletes every night (03:47) the files not modified for 30 days (by default) in the folders you pick, and the sub-folders left empty. The default folder is `mcp_backups`, where the Home Assistant MCP server keeps a copy of the configuration before each change. Off until you turn it on.

Only folders inside `/config` can be chosen; the configuration folder itself, hidden folders (`.storage`, `.git`…) and Home Assistant's own (`custom_components`, `deps`, `backups`…) are always refused. **Choose folders** opens a file-explorer picker:

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-purge-picker.png" alt="Purge folder picker" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-purge-picker-dark.png" alt="Purge folder picker, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-purge-picker-phone.png" alt="Purge folder picker on a phone" width="200"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-purge-picker-phone-dark.png" alt="Purge folder picker on a phone, dark theme" width="200"> |

| Entity | Description |
|---|---|
| `sensor.system_hub_purge_last_purge` | Time of the last purge. Attributes: `files`, `bytes`, `errors`, `max_age`, `directories` |
| `button.system_hub_purge_purge_now` | Purges now |

**Action `system_hub.purge_files`**: purges now; with `dry_run: true`, only tells what would be deleted.

```yaml
action: system_hub.purge_files
data:
  dry_run: true
response_variable: result  # {"dry_run": true, "max_age": 30, "files": 11, "bytes": 845000, "errors": 0, "directories": [...]}
```

### Versioning

Commits and pushes the configuration to a Git remote (GitHub, Gitea…), with commit messages written by an AI task, and exports the dashboards (formerly Git Sync). One repository or several.

#### Setup

1. Make the configuration folder a Git repository with a remote:

   ```bash
   cd /config
   git init -b main
   git remote add origin git@github.com:<you>/homeassistant-config.git
   ```

2. Add a `.gitignore` that keeps secrets and runtime files out:

   ```gitignore
   secrets.yaml
   .storage/
   .cloud/
   .gh/
   .ssh/
   *.db*
   *.log*
   deps/
   tts/
   __pycache__/
   ```

3. Turn the module on: it asks for the repository (path, remote, branch, SSH key, author) and checks it with Git before saving
4. Create a deploy key: run `system_hub.git_sync_generate_ssh_key` in **Developer tools → Actions**, then on GitHub add the public key in **Settings → Deploy keys** with **Allow write access**

> [!WARNING]
> Everything that is not ignored is pushed. Keep credentials in `secrets.yaml` (`!secret`) and prefer a **private** repository.

`git` and `ssh` are in the official Home Assistant images. Add more repositories (an ESPHome folder…) with **Settings → Versioning ⚙ → Add a repository**: each gets its own device and entities.

#### Settings

| Setting | Default | Description |
|---|---|---|
| AI task entity | the only `ai_task` entity | Writes the commit message from the diff; else `chore: update configuration (n files)` |
| Commit message language | Home Assistant's | Language of the AI messages |
| Automatic commit interval | 60 min | Commit and push when something changed; `0` to disable |
| Status refresh interval | 60 s | How often `git status` is read |
| Remote check interval | 15 min | How often `git fetch` runs, to see commits pushed from elsewhere; `0` to disable |
| Pull before push | on | Rebase on the remote's new commits before pushing |
| Commit before updates | off | Snapshot the configuration when an update is installed |
| Allow tracked sensitive files | off | Commit changes of sensitive files Git already tracks |
| Notification action / image URL | none | Sent after each commit |
| Daily dashboard export | on, 08:00 | Export the dashboards every day, to `dashboards_export`, as JSON, YAML or both |
| Export before each commit | off | Also export right before each commit |

**Secret guard**: a commit is refused when it includes `secrets.yaml`, `.storage/`, `.ssh/`, `.cloud/`, `.gh/`, keys (`*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_rsa*`, `id_ecdsa*`, `id_ed25519*`), `.env`, `.netrc`, `.git-credentials`, `known_devices.yaml`, the database or logs. In the diff sent to the AI task, secret values (`password`, `token`, `api_key`…) are replaced with `<redacted>`.

**Repairs**: raised when the branch has diverged from the remote, is behind with *Pull before push* off, or when `.gitignore` doesn't exclude `secrets.yaml` and `.storage/`, nor `.cloud/` and `.gh/` when they exist (**Fix** adds the lines).

#### Entities, actions and events

| Entity | Description |
|---|---|
| `sensor.system_hub_versioning_status` | `clean`, `dirty`, `ahead`, `behind`, `diverged` or `error`. Attributes: `repository`, `branch`, `upstream`, `remote_url`, `ahead`, `behind`, `changed_count`, `changed_files`, `last_error`, `ai_task` |
| `sensor.system_hub_versioning_changed_files` | Number of changed files |
| `sensor.system_hub_versioning_last_commit` | Time of the HEAD commit. Attributes: `message`, `sha`, `short_sha` |
| `sensor.system_hub_versioning_last_push` | Time of the last push |
| `sensor.system_hub_versioning_last_export` | Time of the last dashboard export. Attribute: `files` |
| `sensor.system_hub_versioning_branch` | Current branch |
| `button.system_hub_versioning_commit_and_push` | Commit and push now |
| `button.system_hub_versioning_export_dashboards` | Export the dashboards now |

Every action takes an optional `repository` (path or id); without it, commit, pull and export run on every repository.

| Action | Description |
|---|---|
| `system_hub.git_sync_commit_push` | Commits everything and pushes; `message` optional (else written by the AI task). Returns `committed`, `pushed`, `message` |
| `system_hub.git_sync_pull` | Brings in the remote's new commits, without committing. Returns `pulled` |
| `system_hub.git_sync_generate_message` | Writes a commit message for the current changes, without committing |
| `system_hub.git_sync_get_diff` | Returns the changes file by file, without staging anything |
| `system_hub.git_sync_export_dashboards` | Exports the dashboards now |
| `system_hub.git_sync_generate_ssh_key` | Creates an SSH key (an existing one is kept) and returns its public key |

```yaml
action: system_hub.git_sync_commit_push
data:
  message: "fix(corridor): lower the night light threshold"  # optional
response_variable: result  # {"committed": true, "pushed": true, "message": "..."}
```

Events: `system_hub_git_committed` (`entry_id`, `message`, `sha`, `files`) and `system_hub_dashboards_exported` (`entry_id`, `files`).

<details>
<summary>How a commit works</summary>

1. Fetches the remote; stops if the branch has diverged, or is behind with *Pull before push* off
2. Checks the changes for sensitive files, on a copy of the Git index
3. Stages everything, checks again, has the AI task write the message (first 8000 characters of the diff, secrets hidden) and commits
4. Rebases on the remote's new commits if any; on a conflict, the rebase is aborted and nothing is pushed
5. Pushes

Commits and exports never run at the same time. An automatic commit refused (sensitive file, diverged branch, conflict) is not retried until something changes; other failures are retried at every interval.

</details>

| View | Light | Dark |
|---|---|---|
| View changes | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-git-sync-diff.png" alt="Versioning diff viewer" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-git-sync-diff-dark.png" alt="Versioning diff viewer, dark theme" width="400"> |
| View changes, on a phone | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-git-sync-diff-phone.png" alt="Versioning diff viewer on a phone" width="200"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-git-sync-diff-phone-dark.png" alt="Versioning diff viewer on a phone, dark theme" width="200"> |

### Silent devices

The devices of ZHA, Zigbee2MQTT, Z-Wave, Matter, ESPHome, deCONZ and Bluetooth not heard from beyond **Silent after** (24 h by default, on a battery and on mains) or unavailable, then the weak signals (LQI below 50, RSSI below −80 dBm). Each with its room, when it was last heard, its signal and its battery, **Device** and **Ignore**. A device on a plug switched off on purpose (**Settings → Plugs**) is listed in grey, **Powered off**, never silent. An ESPHome device is never silent while it is connected to Home Assistant, even when none of its entities report (a Bluetooth proxy); one that goes to deep sleep is silent only beyond **Silent after**. Settings in **Settings → Silent devices ⚙**.

**Expected updates**: entities that must report at least every few minutes (**Add**: the entity and its minutes, saved at once as `expected_updates`). One is **Late** once its state was last reported longer ago than its minutes — the state's last report, which moves even when the value stays the same — so a sensor frozen on its last value is caught while its device still answers. Not late while its device's plug is off on purpose (**Powered off**), during a maintenance, while it is unavailable (Silent devices and the Sentinel deal with that) or while its state is the one restored at start. A **Late updates** tile counts them.

**Network maps**: the Zigbee (ZHA or Zigbee2MQTT), Z-Wave, Matter and Bluetooth networks drawn as an interactive graph — search, zoom, details on hover, silent devices in red on their last link — with a tree by router (for Bluetooth, **Who hears whom**: the RSSI each scanner hears every device at). A network is read when its view is shown, never stored.

**Network health**, under each map, sums up what the map says is worth a look, the worst first:

| Network | Findings |
|---|---|
| Zigbee | weak links (LQI under 50, both ends named), end devices with a weak signal, busy parents (20 end devices or more), devices no router's table names |
| Z-Wave | dead nodes, weak signal (RSSI under −80 dBm), slow nodes (round trip of 500 ms or more), long routes (3 repeaters or more) |
| Matter | unreachable nodes, and the **Thread networks** Home Assistant knows (name, channel, PAN ID, preferred) |

What an integration can't tell is said under the card: Zigbee2MQTT's map is read without its routes, Matter gives no signal per link, no node statistics from Z-Wave JS, no Thread network without the Thread integration.

| Network | Light | Dark |
|---|---|---|
| Zigbee | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-zigbee.png" alt="Zigbee network map and tree" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-zigbee-dark.png" alt="Zigbee network map and tree, dark theme" width="400"> |
| Z-Wave | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-zwave.png" alt="Z-Wave network map and tree" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-zwave-dark.png" alt="Z-Wave network map and tree, dark theme" width="400"> |
| Matter | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-matter.png" alt="Matter network map and tree" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-matter-dark.png" alt="Matter network map and tree, dark theme" width="400"> |
| Bluetooth | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-bluetooth.png" alt="Bluetooth network map and who hears whom" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-bluetooth-dark.png" alt="Bluetooth network map and who hears whom, dark theme" width="400"> |
| ESPHome | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-esphome.png" alt="ESPHome nodes, their health and the details of one" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-esphome-dark.png" alt="ESPHome nodes, their health and the details of one, dark theme" width="400"> |
| Firmware | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-firmware.png" alt="Firmware of the coordinators and the device updates" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-silent-firmware-dark.png" alt="Firmware of the coordinators and the device updates, dark theme" width="400"> |

**ESPHome** (with the ESPHome integration): every node, from what Home Assistant already knows of it; nothing is asked from the devices.

- **ESPHome health**, the worst first: nodes offline, Device Builder that can't be reached, Bluetooth proxies without a free connection slot, weak signals (RSSI under −80 dBm), firmware updates available (installed from **Firmware** once the device's update entity is on: Home Assistant adds the one of Device Builder turned off), nodes without a configuration in Device Builder that nothing else updates. A node ignored in **Silent devices** is left out.
- **Nodes**: one tile each with its state, room, role (Bluetooth, Z-Wave or serial proxy, voice assistant), ESPHome version, signal and running time, filtered by **All**, **To look at** and **Proxies**. A click unfolds its board, compile date, project, sub-devices, API protection and Device Builder configuration, **Follow its logs** (Logs → Debug sessions, on this node) and **Device**.
- A node in **deep sleep** is *Asleep*, and offline only once not heard within **Silent after**. The signal and the running time need the `wifi_signal` and `uptime` sensors in the node's YAML, whatever their name; a signal the node measures of another device (a beacon) is never taken for its own.

**Firmware**: the coordinators (ZHA's coordinator, the Z-Wave controller, the Thread border router, the Zigbee2MQTT bridge, a Home Assistant radio) with their firmware version, *Up to date* or *Update available* (a stick and the coordinator its network runs on it are one tile), then every device of these networks (ZHA, Zigbee2MQTT, deCONZ, Z-Wave, Matter, Thread, ESPHome nodes) whose update entity offers a newer firmware (OTA); MQTT devices outside Zigbee2MQTT (Tasmota…) are left out. Under them, **Firmware of every device**: every device of these networks with its firmware version and where it stands — *Update available*, *Up to date*, *Not checked* (its integration knows no newer firmware for it: for ZHA, an OTA provider or an image in the folder set by `zha: zigpy_config: ota: otau_directory`) or *No OTA update* — filtered by network. Each Zigbee device names its integration (ZHA, Zigbee2MQTT, deCONZ), and *Not checked* is explained for each: for Zigbee2MQTT, check from its OTA page or set `ota: update_check_interval`; deCONZ updates from Phoscon. Zigbee2MQTT's bridge shows its coordinator's firmware (EmberZNet, Z-Stack…) and Zigbee2MQTT's version as its model. **Update** installs one; **Update all** installs them one at a time (each waited for until its install ends, Zigbee2MQTT's included), mains devices first and battery ones last, so the mesh is never flooded.

<details>
<summary>How the networks are read</summary>

- **ZHA**: `zha/devices`; **Zigbee2MQTT**: its network map (`zigbee2mqtt/bridge/request/networkmap`, a scan of a minute or more, waited for up to 15 minutes while its bridge says it is online: each router that is off makes it longer)
- **Z-Wave JS**: `zwave_js/network_status`, then each node's last working route from its statistics; the radio is never interrupted to read neighbour tables; on hover and in the detail of a node, what Z-Wave JS tells of it: its node id, status (alive, awake, asleep, dead; the sleeping ones in a dashed ring, counted at the top), security class (S2 Access, S2 Auth, S2, S0 or not secure), Long Range, Z-Wave Plus version, its last route's data rate and its round trip time, its battery; for the controller, its home id, RF region, SDK, firmware and the Z-Wave JS driver
- **Z-Wave JS UI over MQTT** (without the Z-Wave integration, Z-Wave JS UI's Home Assistant discovery on): the same view from its MQTT gateway's API, through Home Assistant — the gateway (its prefix and client id) from the MQTT topics and discovery payloads of its discovered devices (`mqtt/device/debug_info`), and also from its retained status under their prefixes and any one-level prefix (`+/_CLIENTS/+/status`), then `getInfo` and `getNodes` published on `<prefix>/_CLIENTS/<gateway>/api/<name>/set` (asked again after 2 s, 4 s and 8 s until it answers): the controller, each node's status, security, Z-Wave Plus version, signal, round trip and last working route; the nodes are matched to their devices by their `zwavejs2mqtt_0x<home id>_node<id>` identifiers, the controller (not discovered) is named after its product. When both are there, the Z-Wave integration is read
- **Matter** has no neighbour table: each node is shown under its network (Thread, Wi-Fi, Ethernet), a bridge's devices under it
- **Bluetooth** has no mesh: Home Assistant and its scanners (adapters and proxies), each device under the scanner in use, dotted lines to the others that hear it

Links are coloured by LQI (green ≥ 100, amber 50–99, red < 50) or, on Z-Wave, RSSI (green ≥ −70 dBm, amber −80 to −71, red < −80). A Bluetooth device counts as heard on any advertisement (or any report of its entities), and silent once Home Assistant no longer counts it present **and** nothing was heard from it within **Silent after** — a button or a door sensor that advertises only when used, or a device also reached over the network, drops out of Home Assistant's presence within minutes without being silent. After a restart, every device counts as heard at the start.

</details>

### Batteries

Every battery of the house (formerly Battery Monitor): a `sensor` or `binary_sensor` with the `battery` device class. The charge an integration works out on a service device (the home storage of Energy Hub, for example) is left out: there is no battery to replace. A `binary_sensor` is low when `on`, a `sensor` that reports a state rather than a level (`normal` / `low`) when `low`, `critical` or `empty`; a device is listed once, with its level sensor, else its low-battery binary sensor. The tab lists them by level, room, battery type or replacement date, with the spare batteries to buy, **Export CSV**, **Print / PDF**, and **Notify now**.

| View | Light | Dark |
|---|---|---|
| By room | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-batteries-room.png" alt="Batteries tab by room" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-batteries-room-dark.png" alt="Batteries tab by room, dark theme" width="400"> |
| By battery type | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-batteries-type.png" alt="Batteries tab by battery type" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-batteries-type-dark.png" alt="Batteries tab by battery type, dark theme" width="400"> |
| By replacement date | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-batteries-forecast.png" alt="Batteries tab by replacement date" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-batteries-forecast-dark.png" alt="Batteries tab by replacement date, dark theme" width="400"> |

| Setting | Default | Description |
|---|---|---|
| Low battery threshold | 20 % | A battery is low below this level |
| Low for at least | 24 h | Before it is notified (`0`: at the next notification) |
| Morning / evening notification | 09:00 / 19:00 | The two daily notifications |
| Notify actions | — | Also send with these actions; a persistent notification is created too, unless turned off in **Settings → Notifications → Alert channels** |
| Only batteries with these labels | None | Match any selected label on the entity itself. Leave empty to include all. Ignored entities and integrations still take precedence. |
| Ignored batteries / integrations | `mobile_app` | Never monitored |
| Battery types | — | Per battery or per device model; else from [Battery Notes](https://github.com/andrew-codechimp/HA-Battery-Notes) |
| Same battery, several sensors | — | The sensors of one battery read by several integrations, grouped by hand (see below) |

At each notification time, the batteries low for long enough are listed, the lowest first, with their type:

```text
3 low batteries
• Front door (Entrance): 8 % · CR2032
• Kitchen leak sensor (Kitchen): 17 % · 2× AAA
• Smoke detector (Hallway): low
```

**Same battery, several sensors**: a camera read through its cloud and through RTSP has two sensors for one battery. Group them in **Settings → Batteries ⚙ → Same battery, several sensors**: it is one line, counted once everywhere — tab, card, notifications, events, spare batteries, CSV.

- The most recent reading counts; one not heard for 24 hours comes after the recent ones, and the battery is unavailable only when all its sensors are.
- **Lowest reading counts**, per group: the lowest of the recent readings instead, for the low battery alert too (with 9 % and 18 %, an alert set at 10 % is raised).
- **Source unavailable** when one of its sensors is, while another one still answers, with the name of that sensor. The **Source to check** filter, above the list, shows only these batteries, with their count (it is there only when there are some). Such a battery still counts once, at its level; one whose sensors are all unavailable is unavailable, and not in this filter.
- A click on the line shows each sensor with its integration, its reading and when it was last heard.
- **Sources disagree** when two recent readings are 15 points apart or more. Meanwhile, no new battery is assumed from a jump between them, and the time it has been low goes on.

**Forecast**: once a day, the drain of each battery is measured on its last 30 days of history (since its last replacement, a rise of 15 points), giving the days left and the replacement date.

| Entity | Description |
|---|---|
| `sensor.system_hub_battery_low_batteries` | Batteries below the threshold. Attributes: `unavailable`, `due`, `threshold`, `duration`, `source_to_check` (how many grouped batteries have a sensor unavailable while another one answers), `source_to_check_batteries` (the first 20 by name, each with `name`, `entity_id` and `sources`, the sensors unavailable; not recorded), `batteries` (each with `entity_id`, `device_id`, `name`, `area`, `level`, `icon`, `low`, `alert`, `due`, `unavailable`, `below_since`, `drain_per_day`, `days_left`, `replace_by`, `battery_type`, and `sources` and `disagree` for sensors grouped as one battery) |
| `sensor.system_hub_batteries_last_notification` | Time of the last notification. Attribute: `notified` |
| `sensor.system_hub_batteries_spare_batteries` | Battery types short of spares. Attributes: `stock`, `needed`, `short` |
| `sensor.system_hub_batteries_next_replacement` | Date the first battery reaches the threshold. Attributes: `reason` (what the date is: `forecast`, or since when the battery is `low` or `unavailable`, which come first), `entity_id`, `name`, `level`, `days_left`, `forecast_at` |
| `button.system_hub_batteries_notify_now` | Sends every low battery now |

| Action | Description |
|---|---|
| `system_hub.batteries_notify` | Sends every low battery now (or *No low battery*). Open to every user |
| `system_hub.batteries_set_stock` | Sets the spare batteries of a type (`battery_type: AA`, `count: 8`); each replacement detected takes its quantity out. Open to every user |
| `system_hub.batteries_export` | Writes every battery to a CSV file (`path`, `system_hub_batteries.csv` by default, inside `/config`) |

| Event | When | Data |
|---|---|---|
| `system_hub_battery_low` | A battery goes below the threshold | `entry_id`, `entity_id`, `device_id`, `name`, `level`, `threshold` |
| `system_hub_battery_replaced` | A battery's level rises by 15 points or more | `entry_id`, `entity_id`, `device_id`, `name`, `level`, `previous_level` |

```yaml
# Notify as soon as a battery goes low
triggers:
  - trigger: event
    event_type: system_hub_battery_low
actions:
  - action: notify.mobile_app_phone
    data:
      title: Low battery
      message: "{{ trigger.event.data.name }}: {{ trigger.event.data.level }} %"
```

### Cleanup

Lists the entities their integration no longer provides, and the devices left behind by a removed integration, so you can remove or ignore them in bulk (formerly Orphan Entities). Each one comes with what still uses it (automations, scripts, scenes, groups, dashboards), with links.

| Reason | Listed when |
|---|---|
| Integration removed | Its config entry no longer exists |
| Integration not loaded | A YAML platform no longer loaded |
| Not provided | Its integration is loaded but no longer creates it |

**Read-only diagnostics**

Select the Unavailable or Unknown tile to inspect entities still provided by their integrations. They stay out of the orphan count, the cleanup card and bulk removal.

| State | Shown when |
|---|---|
| Unavailable | Unavailable for longer than **Stale after** (24 h), counted across restarts (an entity still down 5 minutes after a start keeps the moment it went down before; one that answers by then starts over) |
| Unknown | Unknown for that long (with **Include unknown entities**) |

The registry is scanned every 15 minutes and a few seconds after it changes, but not during the 10 minutes after a start. Every removal checks again first: an entity no longer orphaned is kept. The history stays in the database.

**Recycle bin**: what a removal takes out of the registries is copied first and kept for **Recycle bin** days (30 by default, `0` turns it off; **Settings → Cleanup ⚙**). **Restore** puts an entity back with its entity ID, name, icon, area, labels, aliases and whether it was disabled or hidden; a device comes back on the first of its config entries that still exists, with its entities. One that can't be restored says why (registered again since, its integration no longer set up). **Delete for good** drops one item, **Empty the bin** all of them. States, history and statistics are not copied: the recorder keeps or drops them as it always does.

**Broken references**: the second view of the tab lists what points at something that no longer exists, with filters by kind:

| Gone | In | Listed when |
|---|---|---|
| Entity, device | automations, scripts, scenes, dashboards (UI and YAML; a YAML one shows `· YAML` and is fixed in its file) | not in the states nor in the registries (a disabled entity counts as existing) |
| Action, notification | automations, scripts | no integration offers it, its integration loaded or removed (one retrying may offer it once back) |
| Area, floor, label | automations, scripts | no longer in its registry |
| Zone | automations, scripts | its `zone.*` entity is gone |
| Trigger ID | automations | a `trigger` condition tests an ID no trigger of the automation carries |
| Source | helpers set up in the UI (min/max, utility meter, derivative, statistics, threshold, trend, generic thermostat and hygrostat, mold indicator, Bayesian observations…) | a source entity is gone |
| Member | YAML groups | a member entity is gone |
| Deleted entity | the options of an integration, nested ones included | Home Assistant's registry remembers the entity as deleted, and it does not exist any more |

An integration's options have no common shape: only a deletion Home Assistant remembers is listed, with its place in the options (`rooms[0].sensor`), never what the options hold. An ID that never existed is not reported, and Home Assistant forgets a deletion after 30 days once the integration of the entity is removed, or when it was set up in YAML. Nothing is changed from here: **Edit** opens the integration.

For a gone entity or action, one of the same domain with a close name is suggested (a rename). Templates are never guessed at. Each item links to its editor; **Ignore** leaves one reference out (Settings → Cleanup keeps the list).

**Fix** (gone entities and actions of automations in `automations.yaml`, scripts in `scripts.yaml`, scenes in `scenes.yaml` and dashboards in storage mode) opens a dialog: replace it with an entity of the same domain (the suggestion first) or an action the integration offers, or remove it where it is a list item, optionally also in the other places using it. The dialog shows where it is and the change as a diff. Before writing, a copy of the item is kept in `.storage/system_hub.repair_backup` (the last 20 repairs) and the item is read again: changed since the preview, nothing is written. The item is then reloaded and the references scanned again; **Undo** restores it while nothing changed since. A YAML dashboard, a package, a helper, a group or a template is never rewritten: open its file or editor.

**Hide**, on each broken reference and configuration check, snoozes it for 1, 7 or 30 days or until it changes (what it says: its suggestion, its path…), ignores it for good, or excludes it with a rule: one of its item's labels, its type (every *Entity gone*, every *Unknown attribute*…) or its source (an item's ID or name, wildcards allowed: `automation.test_*`). **Shown · n | Hidden · n** switches to what is hidden, each with why and **Show**, then the exclusion rules, each with how many findings it hides and **Remove the rule**. The snoozes and rules are kept in the Cleanup module's settings (saving the module's settings keeps them).

A finding seen for the first time in the last day is marked **new**, one that came back says how many times (**back ×2**). At each scan (the tab, the weekly report, and every hour) the broken references and confirmed checks are followed in `.storage/system_hub.cleanup_findings`; one that appears, comes back or clears raises an alert: **Settings → Notifications** chooses which make a persistent notification (appears and comes back by default, clears off), and each fires `system_hub_alert` (`kind`: `cleanup_appeared`, `cleanup_returned`, `cleanup_cleared`, with `names`) for an automation to forward. The first scan only records what is there; a finding hidden on purpose never counts as cleared. Read when the view is shown, kept 5 minutes; the count shows on the Status tab as something to watch.

**Split devices**: Home Assistant now keeps one device per integration, and split those that several shared. The automations and scripts that still name such an old ID are listed after the rest, with the devices that took over and a link to each: their actions still work, so nothing counts as broken and nothing is replaced (the right device depends on the use). An event trigger that waits for the old ID never runs again: it is a **Confirmed** configuration check. Where Home Assistant does not tell about the split, the device reads *Device gone* as before.

**Configuration checks** appear below the broken references. A scan reads active automation and script definitions, stored dashboards, helper settings and local YAML. It parses Jinja without rendering templates or calling actions. Each finding names where it is in its automation, script or dashboard (`triggers[0]`, `views[0].cards[1].conditions[1]`) when it comes from a literal value. Open the linked editor to review a finding, then scan again after saving.

- **Confirmed** includes invalid template syntax, restricted functions in trigger variables, simple conditions that always evaluate to false (a literal false, or two tests of the same value that cannot both hold, like `is_state('light.a', 'on') and is_state('light.a', 'off')`), a state compared with a number without `| float` or `| int` (the template stops with an error), a device trigger, condition or action whose entity belongs to another device, and an event trigger waiting for a device that is gone or for the old ID of a split one. Home Assistant Repairs shows a summary of these findings.
- **Review** includes literal references to absent attributes, incompatible targets (in `target`, `data` or directly under the action, for lights, covers, switches, valves, scenes, buttons, timers, input helpers and more), unexpected binary states, card visibility and conditional card conditions a dashboard does not know, template variables, functions, icons, local dashboard views, themes and users. Some attributes only appear while an integration is active. The checks also inspect person trackers, groups, alerts, notification groups, proximity, HomeKit inclusions, Energy and Assist when available.
- The **Review** list says why its findings may be right: an attribute or state that only exists while its integration runs, a variable from a blueprint or a script call, a function from a custom integration. No template is ever run.
- **Incomplete** identifies checks that lacked the required configuration. Dynamic identifiers and custom template contexts cannot always be resolved statically.

**Leftovers**: the third view lists what stays behind once nothing uses it:

| Leftover | Listed when | Action |
|---|---|---|
| Dashboard resource | its file is gone (`/local/…` under `www/`, `/hacsfiles/…` under `www/community/`), or different URLs load the same local file and resource type | **Remove the resource** (storage mode). Repairs also offers to remove a duplicate after confirming the pair. The first Marketplace URL takes precedence |
| File of `www/` | no dashboard, resource, theme, automation, script, YAML file, file of `.storage` (a person's picture, a helper made in the UI) nor other text file of `www/` (a page loading its script) names it; a link is removed, never what it points at; an unreferenced card folder counts as one. Incomplete resource or file inventories suspend file cleanup | ticked, **Delete the selection** |
| Custom integration | installed but nothing sets it up, or refused by Home Assistant (a manifest without a version) | **Ignore** only |

Floors, areas, labels and blueprints nothing uses are reviewed in **Inventory**, with their evidence. Every removal asks first and checks the item again; files are only ever deleted under `www/`. **Ignore** leaves an item out (`ignored_leftovers` in the Cleanup settings). Read when the view is shown (5000 files of `www/` at most), kept 5 minutes; the count shows on the Status tab as something to know.

**Without observed use**: the fourth view lists the helpers, scripts, scenes and groups nothing is seen to use, read from the same sources as Dependencies (automations and scripts loaded, scenes, groups, helper sources, UI and YAML dashboards), plus the YAML files of the configuration and the settings of Energy and of the integrations. An item with a direct consumer is left out; the others get a verdict:

| Verdict | When |
|---|---|
| Unused | every source was read in full and nothing hints at a use |
| To check | a template names it (*Template*), an automation or a script targets its area (*Area target*), a YAML file names it (*YAML*, a package not loaded or a customization), a source could not be read in full (*Incomplete inventory*: a dashboard in error, actions not readable, the YAML scan limit) or it was created less than 7 days ago (*Recent*) |
| Used indirectly | only the Energy settings or the settings of an integration name it |

Filter by reason; open a row for **Where we looked**: each source, complete or not, and what it says of this item, with **Open** (its editor) and, for an item to check, **Mark as checked**: it counts as unused until its reasons change (kept in `.storage/system_hub.usage_checked`). Read only: nothing is removed from this view. Read when the view is shown, kept 5 minutes.

**Inventory**: the fifth view reviews what the house's own inventory keeps for nothing, each item with where its id was looked for — the targets of the loaded automations and scripts (Home Assistant's own reading), every YAML file of the configuration and the dashboards stored by Home Assistant. On top, **Usages**: the labels, blueprints and integrations with how many entities, devices, areas, automations or scripts use each, the empty ones first (a row filters the list).

| Item | Listed when | Verdict and action |
|---|---|---|
| Floor | it holds no area | *Unused* when nothing names it: **Remove…** |
| Area | it holds no device and no entity | *Unused* when nothing names it: **Remove…** |
| Label | it is on no entity, device or area | *Unused* when nothing names it: **Remove…** |
| Blueprint | no automation or script uses it (Home Assistant's own count) | *Unused* when no YAML file names its path either: **Remove…**, through Home Assistant's own command, which refuses one in use, after a copy is kept (**Restore** in Updates → Before updating) |
| Customization | `customize:` names an entity that no longer exists | *Obsolete*, with the file that holds it: fix it there |
| Integration | it has no device and no entity | *To check* (it may offer actions alone): a link to its page |
| Area without sensor | it holds devices but no temperature, humidity or motion sensor | information only |

*Unused* only when the automations, the YAML files and the dashboards were all read in full; a target or a name found in one of them makes the item *To check*, with where. **Remove…** says what goes and asks first; the removal scans again and refuses an item no longer unused. Nothing else is changed from this view. Read when the view is shown, kept 5 minutes.

**Helpers**: the sixth view lists each helper and group of the UI with its chain of sources (a utility meter on a derivative on a sensor…), and what can't work, the most serious first: a source or a member gone (*bad*), a sampling window or a margin that can't work with its source, a group left with no member. **Replace the source…** takes a new entity, checks it (it exists, same kind, same unit) and shows the change before writing it to the helper's options (the helper reloaded); **Drop the members gone** removes them from a group, refused when the group would be empty. Each write checks the helper again first.

**Dashboards**: the seventh view maps each dashboard resource with the cards that use it, per dashboard (*used*), none (*unused*: **Remove…**, checked again first, refused when a card uses it now) or not told (*to check*, a resource that defines no card or whose file cannot be read). The cards are read from the file of the resource, so `alarm-card.js` is used when only its `alarm-mini-card` is on a dashboard. Then the local pictures (`/local/…`) a dashboard names that are missing, the data files `www/` serves to anyone who knows the address (documents, archives, exports, the Marketplace's folder and the resources aside), and the restore points of the dashboard repairs with **Restore**.

| View | Light | Dark |
|---|---|---|
| Broken references | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-orphans-refs.png" alt="Cleanup tab, broken references" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-orphans-refs-dark.png" alt="Cleanup tab, broken references, dark theme" width="400"> |
| Hidden findings and exclusion rules | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-orphans-hidden.png" alt="Cleanup tab, hidden findings with why, and the exclusion rules" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-orphans-hidden-dark.png" alt="Cleanup tab, hidden findings with why, and the exclusion rules, dark theme" width="400"> |
| Fix a broken reference | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-orphans-fix.png" alt="Cleanup tab, fixing a broken reference with its diff" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-orphans-fix-dark.png" alt="Cleanup tab, fixing a broken reference with its diff, dark theme" width="400"> |
| Remove, asked first | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-orphans-confirm.png" alt="Cleanup tab asking to confirm a removal" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-orphans-confirm-dark.png" alt="Cleanup tab asking to confirm a removal, dark theme" width="400"> |

| Entity | Description |
|---|---|
| `sensor.system_hub_cleanup_orphaned_entities` | Orphaned entities. Attributes: `entities` (`entity_id`, `name`, `platform`, `reason`, `since`, `entry_title`, `device`, `disabled`, `used_by`), `devices`, `counts`, `removed`, `truncated`, `devices_truncated`, `next_scan` (at most 250 of each) |
| `sensor.system_hub_cleanup_last_scan` | End of the last scan |
| `button.system_hub_cleanup_scan_now` | Scans now |

| Action | Description |
|---|---|
| `system_hub.orphans_scan` | Scans now |
| `system_hub.orphans_remove` | Removes `entities` listed by the last scan (1000 at most). Returns `removed` and `skipped` |
| `system_hub.orphans_remove_devices` | Removes orphan `devices` with their entities (all of them by default) |
| `system_hub.orphans_ignore` | Ignores `entities` or `devices` |

Events: `system_hub_orphans_removed` (`entities`) and `system_hub_orphans_devices_removed` (`devices`).

### House

A tab of the Devices group, nothing to turn on: the home drawn floor by floor, room by room, each device a round mark by what it is (read from its entities) and how it does — **unreachable** (dashed, a cross: every entity unavailable), **ignored** (dashed grey: unreachable, but its integration is ignored in the Cleanup or Sentinel settings, or the device in Silent devices — not counted), **battery low** (a dot: 20 % or less, the integrations and entities Batteries ignores left out), **hub** (double ring: other devices connect through it), **disabled** (dotted). Read from the floors, areas, devices and states when the tab is shown, kept a minute.

- **Plan**: the house cut open, top floor first, each room furnished for what it is (living room, lounge, open-plan room with its kitchen, its table and its sofa, kitchen, dining room, office, games room, home cinema, gym, bedrooms, bathroom, toilet, laundry room, entrance hall, corridor, garage, workshop, cellar, attic, and the outside from the garden to the balcony: told by its name in the panel's languages, else by its area's icon; a room nothing tells is drawn as a living room), with its name, its number of devices, its first problem in words and a red or orange frame. A room is lit when one of its lights is on; a floor of a negative level is drawn in the ground. The marks that fit are shown, then **+N**. **Pick a room**, or its **+N**: a window with the same room behind lists all its devices with their state, what is wrong first; a device picked there opens its sheet, and closing it brings the room back (Escape works too). Pick a floor's name (or its chip) to see its rooms that way, side by side. A crowded floor spreads over several rows (4 rooms in a row on a wide screen, 2 on a phone). The areas on no floor are drawn outside, but for a cellar, under the ground, an attic, a balcony and a conservatory; the devices with no area are summed up on one dashed line (how many, those unreachable or with a low battery) with **Put away**, which opens the list of them alone. With no floor, the areas are drawn on one level. The house is one of seven, in Settings → Display → **House style** (`house_style` in YAML: `juju35`, `country`, `modern`, `apartment`, `chalet`, `coastal` or `cabin`, the mobile home). A room drawn as the wrong one is corrected under it, in **Rooms and illustrations** (`house_rooms` in YAML: the area's ID and one of `living`, `lounge`, `kitchen`, `dining`, `office`, `games`, `cinema`, `gym`, `bedroom`, `baby`, `kids`, `teen`, `guest`, `bathroom`, `toilet`, `laundry`, `hall`, `corridor`, `garage`, `workshop`, `cellar`, `attic`, `facade`, `garden`, `pool`, `terrace`, `balcony` or `veranda`). A room is put in the basement or taken out of it there too (`house_basement`: the area's ID and `true`, `false`, or `outside`), where such a room can be: a living room stays in the house, a garden outside, a garage goes anywhere; any other value is ignored, moved left or right on its floor, dragged by its handle or with the arrows (`house_order`: the areas' IDs, from the left), or left out of the plan (`house_hidden`: the areas' IDs; its devices stay in the list and the counts). An attic is drawn under the roof in the juju35 house, the country house and the chalet, and as a room over every floor in the others, whatever its floor.
- **List**: what to watch (**To watch only**, on by default) grouped by floor › room, each row with its state in words and what it connects through; a device with no area is put away in one from its row (**Put away**). A device with no area of its own whose entities are all in one area is drawn there, and listed with **Put away** too, that area first, to set it on the device.
- **Inventory**: full hardware inventory table covering devices, expandable multi-channel sub-rows, device-less YAML entities (`modbus` and `knx`), and Server IP, enriched with IP/MAC resolution, device temperature, `created_at` date, connectivity-sensor offline status, internet/BLE quick-toggle switches, and weak/twin deduplication. Includes live filtering and sorting, auto-hidden empty columns, separate customizable **Display** and **Printout** column presets (drag/drop, resize grips, Auto width, JSON import/export), privacy blur for IP/MAC addresses, UTF-8 BOM CSV export, hidden-iframe A4 PDF print, and per-device documentation dialogs (notes, resized client-side photos, uploaded files, links, local PDF archiving, manual IP overrides, and optional `ai_task.generate_data` manual/photo lookup).
- **Connections** opens a map grouped by floor and area. Dashed lines show registered dependencies. Solid lines show reported hops. Hover over an icon or focus it with the keyboard to highlight adjacent links. Devices with no known link remain visible. Zoom in or out and select the center button to fit the map. Network summaries show the devices drawn, signal coverage, oldest signal report and weak readings. Select a summary to filter. The list shares the same filters.
- Read Matter diagnostics to identify Thread, Wi-Fi or Ethernet when reported. A known transport alone does not establish a route to an access point.
- **Router connections** use the latest client data held by Home Assistant. UniFi and TP-Link Omada can identify Wi-Fi access points. UniFi can also report Ethernet switches and port numbers (for example, `#3` in the list). A solid line requires a unique match for both devices in the registry. Conflicting reports leave the route blank. Freebox · LAN indicates an active client in the cached snapshot. It does not identify a cable, access point or direct link. Refresh House to reread the cache. These observations never change registered dependencies or recovery rules.
- **Thread neighbors** appear as purple dotted lines after a Matter read on supported servers. A neighbor can be heard without carrying traffic. The list shows reception from the perspective of each reporting device, including RSSI in dBm and Thread LQI on a 0–3 scale. Filtering a room keeps only immediate neighbors for context. A Wi-Fi reading does not identify a gateway unless the server maps it to a known device. The topology request uses cached data. Earlier servers still use per-device diagnostics.
- The list distinguishes an integration’s declared local or cloud access from its radio transport. A Zigbee last-heard timestamp is shown separately from the latest entity report when available. Neither field proves a working connection.
- **Single points of failure**, under the map or the list once the Zigbee routes are read (ZHA or Zigbee2MQTT): the relays some devices can't do without, the most devices first. A relay counts only when the neighbor tables show it: a link counts from **Usable link from LQI** on (80 by default, 40 to 120, kept per browser) and registry links never count. Tiles give the proven single points, the devices with no other path, the redundant devices and those with not enough evidence. Open a relay for **If it goes down**, a read-only simulation: the devices that would lose every path (with each neighbor and its LQI, the weak ones marked), those that would switch to another relay (through which) and the end devices it alone was seen to serve. Not enough evidence is listed, never guessed: a router with no link above the threshold, an end device seen through one parent only (it rejoins another router by itself, which no table shows beforehand), and the Z-Wave and Thread networks, which give Home Assistant no neighbor table to judge. Nothing is switched off and the Sentinel does nothing.
- **List within Connections** shows the gateway relationships registered by Home Assistant. Filter by floor, area or protocol. A gateway stays visible when it serves a matching device elsewhere. Select a device to inspect its dependencies. The last report is an entity update, which may differ from the last radio contact. Signal values include the reporting entity and time. MQTT does not identify a radio protocol.
- Collapse branches to focus on one gateway. Searching or filtering temporarily reveals matching branches. Gateway totals cover direct children across all rooms and exclude disabled devices, ignored outages and devices without usable reports. Restored states cannot confirm an outage. Only dBm measurements qualify as RSSI.
- Two currently unreachable children going offline within the selected window suggest a possible shared outage. Choose 15, 30, 60 (default), 120 or 300 seconds per browser. This indicator never triggers recovery. The Sentinel button on a device opens its existing rule for review. Changes require Save.
- Use the network buttons to request reported paths. ZHA and Zigbee2MQTT can report an explicit parent of an end device. Reading Zigbee2MQTT requests a network scan on the default bridge topic. Z-Wave shows the last working route when all repeaters are identified. These readings are snapshots. Missing routes remain unknown even if the device has a registered gateway.
- **Dependencies** lets administrators search by name, identifier or type. Choose a result or start from a device's sheet. Follow **Sources** upstream and **Used by** downstream. Select a name to continue exploring, **Back** to retrace your steps, or **Open** to inspect the item in Home Assistant. The snapshot refreshes after a minute when the view is drawn, or on demand.
- **Declared integration dependencies**: custom Python integrations that read entities directly in code can register those links with System Hub — either in `hass.data["system_hub_dependencies"]` (zero imports, order-independent) or via `system_hub.declare_dependencies` — and update or clear them on reconfiguration or unload. Each link can specify its semantics (`blocking`, `degraded`, or `fallback`), shown alongside **Declared by integration** in **Sources**, **Used by**, **Compare**, and both **Entity ID change** and **Disablement or removal** previews.
- **Compare** in House → Dependencies. Use **+** beside at least two results. Search or change type to add more, then select a shared source. The nearest sources appear first by total hop count. The comparison follows registered relationships, declared integration links, direct references and script calls. Room membership and possible text matches are excluded. Explicit area targets still count.
- Each result shows a shortest dependency path and one distinct alternative when known. Select an intermediate under **Avoid** to look for paths that bypass it. Follow a name to inspect its sources, then use **Back** to return. Removing a selection changes only the comparison. Two paths may share other intermediates or represent different requirements. These links cannot establish radio routing, automatic failover or a single point of failure.
- **Entity ID change** previews references to the current ID. Direct script calls use a service name, so they appear in the disablement and removal preview even when changing the entity ID would leave the service name intact. Child devices inherit their parent’s room unless assigned another one. **Back** restores the previous preview and selected row.
- The **Incomplete** warning lists affected source types, including actions with dynamic service names. Valid results remain available. No template is evaluated.
- **Disablement or removal** follows downstream dependencies and shows one intermediate source for each indirect result. Removing a room leaves its assigned devices in place. Possible text and area matches stay separate and stop propagation. These administrator-only previews on Home Assistant 2024.12 and later make no changes. Missing means the literal entity ID has neither a registry entry nor a live state in the snapshot. Disabled, not loaded, unavailable and unknown entities are listed separately.
- Registered links describe ownership, room assignments and gateways. Direct references come from loaded automations and scripts, scenes, groups, supported helper settings (Bayesian observations and generic thermostats, hygrostats and mold indicators included) and explicit dashboard fields, in UI and YAML dashboards. A YAML dashboard shows `· YAML` after its name: fix it in its file. **Possible references** include text matches, entity IDs written in template helpers and Bayesian template observations (never rendered), and area targets that may only apply to some devices. Dashboard links open the view and show the card location with zero-based indices. Dynamically generated targets can be missed. An installation of 400 devices and 4,000 entities builds its snapshot in well under a second (about 1.6 MB, 125 KB compressed on the WebSocket); search redraws in tens of milliseconds. An empty list does not establish that removal is safe.
- **Potential impact** in a gateway's sheet lists registered descendants and the automations, scripts, scenes, groups and stored dashboards that reference them. Select a device to inspect it or open a reference in its editor. Area targets appear under Review because they can apply to only some device types. **Show branch** clears the House search and filters and isolates the gateway and its descendants across rooms. Choose **Show all** to return. Registry relationships describe dependencies and cannot prove that a radio network has no alternate path.
- A device picked opens its sheet, over the plan or in the column beside the other views (a dialog on a narrow screen): what is wrong in words (none of its entities answers and since when, the battery level, disabled, how many devices connect through a hub), its entities with their state (the unavailable ones first; one opens Home Assistant's dialog), **How it connects** (its chain of hubs up to the first one), **Used by** (automations, scripts, scenes and dashboards — naming the device, through its entities, or through its area) and, for a hub, **If it goes down**: the devices that connect through it and how many things use them. **Put away** for a device with no area, **Open the device**; **×** closes it (in the dialog, Escape or a click outside too).
- **Troubleshoot** in the sheet checks that device alone, never its whole network: **Ping** for a Matter device (through Matter's own ping), a Z-Wave one (its Ping button) or a Zigbee one on ZHA (a read of its Basic cluster that reaches the device, not ZHA's cache), otherwise **Reach** when the device has its own address on the local network — its config entry's host when that entry holds it alone, or its configuration URL (a private IP, a bare name or a `.local`/`.lan`… name; never a cloud host): a connection opened to it, accepted or refused, says it answered and in how many milliseconds — and **Refresh** (its entities asked for a fresh value). Then, asked for first: **Interview again** for Matter, **Re-interview** for Z-Wave, **Reconfigure** for Zigbee (its bindings and reporting set up again, waited for up to a minute; a cluster that refuses its binding is named), otherwise **Reload the integration** when its config entry holds this device alone; one that would also restart other devices is not offered and says how many. A check waits a few seconds and reads the device's entities again: answered, back (how many available again) or still unavailable. The last ten outcomes per device are kept in `.storage/system_hub.troubleshoot` and the last five shown. Administrators only.

| View | Light | Dark |
|---|---|---|
| Plan | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house.png" alt="House tab, plan of the home" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-dark.png" alt="House tab, plan of the home, dark theme" width="400"> |
| A room picked | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-room.png" alt="House tab, all the devices of a room" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-room-dark.png" alt="House tab, all the devices of a room, dark theme" width="400"> |
| A device picked | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-device.png" alt="House tab, a device's sheet over the plan" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-device-dark.png" alt="House tab, a device's sheet over the plan, dark theme" width="400"> |
| List | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-list.png" alt="House tab, list of the devices to watch" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-list-dark.png" alt="House tab, list of the devices to watch, dark theme" width="400"> |
| Inventory | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-inventory.png" alt="House tab, inventory of the devices" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-inventory-dark.png" alt="House tab, inventory of the devices, dark theme" width="400"> |
| Connections | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-connections.png" alt="House tab, registered gateway connections" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-connections-dark.png" alt="House tab, registered gateway connections, dark theme" width="400"> |
| Dependencies | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-dependencies.png" alt="House tab, sources and consumers of an entity" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-dependencies-dark.png" alt="House tab, sources and consumers of an entity, dark theme" width="400"> |
| Compare | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-comparison.png" alt="House tab, shared sources and alternative dependency paths" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-house-comparison-dark.png" alt="House tab, shared sources and alternative dependency paths, dark theme" width="400"> |

## Administration actions

Change Home Assistant itself from an automation, a script or **Developer tools → Actions**. They are always there, whatever the modules turned on, and only administrators can call them (an automation can). A field left out changes nothing; a field given empty clears what can be cleared (an area's floor, an icon). An action that **answers** returns its result with `response_variable`.

### Areas and floors

| Action | What it does | Fields |
|---|---|---|
| `system_hub.area_create` | Create an area, with its floor, icon, picture, aliases and labels. Answers its area_id. | `name`*, `floor_id`, `icon`, `picture`, `aliases`, `labels` |
| `system_hub.area_update` | Change an area's name, floor, icon, picture or labels. A field left empty clears it. | `area_id`*, `name`, `floor_id`, `icon`, `picture`, `labels` |
| `system_hub.area_delete` | Delete areas. Their devices and entities stay, with no area. | `area_id`* |
| `system_hub.area_aliases` | Replace, add or remove the aliases of an area. | `area_id`*, `set`, `add`, `remove` |
| `system_hub.area_floor` | Put areas on a floor, or take them off it when no floor is given. | `area_id`*, `floor_id` |
| `system_hub.floor_create` | Create a floor, with its level, icon and aliases. Answers its floor_id. | `name`*, `level`, `icon`, `aliases` |
| `system_hub.floor_update` | Change a floor's name, level or icon. | `floor_id`*, `name`, `level`, `icon` |
| `system_hub.floor_delete` | Delete floors. Their areas stay, with no floor. | `floor_id`* |
| `system_hub.floor_aliases` | Replace, add or remove the aliases of a floor. | `floor_id`*, `set`, `add`, `remove` |

### Labels and categories

| Action | What it does | Fields |
|---|---|---|
| `system_hub.label_create` | Create a label, with its color, icon and description. Answers its label_id. | `name`*, `color`, `icon`, `description` |
| `system_hub.label_update` | Change a label's name, color, icon or description. | `label_id`*, `name`, `color`, `icon`, `description` |
| `system_hub.label_delete` | Delete labels, taken off everything that carries them. | `label_id`* |
| `system_hub.label_add` | Put labels on entities, devices and areas. | `label_id`*, `entity_id`, `device_id`, `area_id` |
| `system_hub.label_remove` | Take labels off entities, devices and areas. | `label_id`*, `entity_id`, `device_id`, `area_id` |
| `system_hub.category_create` | Create a category of automations, scripts, scenes or helpers. Answers its category_id. | `scope`*, `name`*, `icon` |
| `system_hub.category_update` | Change a category's name or icon. | `scope`*, `category_id`*, `name`, `icon` |
| `system_hub.category_delete` | Delete a category. What was in it stays, with no category. | `scope`*, `category_id`* |
| `system_hub.category_set` | Put automations, scripts, scenes or helpers in a category, or take them out when no category is given. | `scope`*, `entity_id`*, `category_id` |

### Entities and devices

| Action | What it does | Fields |
|---|---|---|
| `system_hub.entity_update` | Change an entity's name, icon, class, entity ID, area, labels, or hide, show, enable or disable it. Answers its entity_id. | `entity_id`*, `name`, `icon`, `device_class`, `new_entity_id`, `area_id`, `labels`, `hidden`, `enabled` |
| `system_hub.entity_aliases` | Replace, add or remove the aliases of entities. | `entity_id`*, `set`, `add`, `remove` |
| `system_hub.entity_expose` | Expose entities to Assist, Alexa or Google Assistant, or stop exposing them. | `entity_id`*, `assistants`, `expose` |
| `system_hub.entity_get` | Answers an entity's registry entry: integration, device, area, name, icon, class, labels, categories, aliases. | `entity_id`* |
| `system_hub.device_update` | Change devices' area, labels, enable or disable them, or rename one. | `device_id`*, `name`, `area_id`, `labels`, `enabled` |

### Reading

| Action | What it does | Fields |
|---|---|---|
| `system_hub.registry_list` | Answers the devices and entities, filtered by domain, integration, area or label. | `domain`, `integration`, `area_id`, `label_id`, `include_disabled` |
| `system_hub.entity_search` | Answers the entities whose ID, name or aliases hold every word searched. | `query`*, `domain`, `limit` |

### Integrations

| Action | What it does | Fields |
|---|---|---|
| `system_hub.integration_enable` | Enable or disable integration entries, as their menu does. | `entry_id`*, `enabled`* |
| `system_hub.integration_update` | Rename an integration entry, or turn its polling on or off. | `entry_id`*, `title`, `polling` |
| `system_hub.integration_list` | Answers the integration entries: domain, title, state, source, disabled, polling. | `domain` |
| `system_hub.discovery_ignore` | Ignore every discovered device waiting to be set up, as its Ignore button does. | `domain` |
| `system_hub.declare_dependencies` | Register, update or clear entity dependencies read in Python by an integration for **House → Dependencies** (`mode`: `blocking`, `degraded` or `fallback`; empty `dependencies` clears). Integrations can also write the same payload to `hass.data.setdefault("system_hub_dependencies", {})[entry.entry_id]` with no dependency on System Hub. | `entry_id`, `consumer`, `dependencies` |

### Users and sessions

| Action | What it does | Fields |
|---|---|---|
| `system_hub.user_list` | Answers the users: name, active, administrator, owner, sessions. | — |
| `system_hub.user_update` | Rename a user, activate or deactivate them, make them an administrator or not. | `user_id`*, `name`, `active`, `administrator` |
| `system_hub.user_language` | Set the language users see Home Assistant in. | `user_id`*, `language`* |
| `system_hub.user_sign_out` | End every session of users, their long-lived tokens too when asked. | `user_id`*, `tokens_too` |
| `system_hub.session_list` | Answers the sessions and long-lived tokens: user, client, created, last used. | `user_id` |
| `system_hub.session_end` | End sessions or revoke long-lived tokens. | `session_id`* |

### Dashboards and resources

| Action | What it does | Fields |
|---|---|---|
| `system_hub.dashboard_list` | Answers the dashboards: address, mode, title, icon, sidebar, administrators only. | — |
| `system_hub.dashboard_create` | Create a dashboard, with its configuration if given. Answers its address. | `url_path`*, `title`*, `icon`, `show_in_sidebar`, `require_admin`, `config` |
| `system_hub.dashboard_update` | Change a dashboard's title, icon, place in the sidebar or who sees it. | `url_path`*, `title`, `icon`, `show_in_sidebar`, `require_admin` |
| `system_hub.dashboard_delete` | Delete dashboards made in the UI. | `url_path`* |
| `system_hub.dashboard_get` | Answers a dashboard's configuration. | `url_path` |
| `system_hub.dashboard_save` | Replace a dashboard's configuration. | `url_path`, `config`* |
| `system_hub.resource_add` | Add a dashboard resource. One already there is kept. | `url`*, `type` |
| `system_hub.resource_remove` | Remove dashboard resources, by ID or address. | `resource`* |

### System

| Action | What it does | Fields |
|---|---|---|
| `system_hub.time_zone_set` | Set Home Assistant's time zone. | `time_zone`* |
| `system_hub.log_level` | Set the log level of integrations, until the next restart. | `integration`*, `level`* |
| `system_hub.mqtt_clear_retained` | Clear the retained messages under a topic. Answers the topics cleared. | `topic`*, `wait` |
| `system_hub.statistics_import` | Import hourly statistics, of an entity or external. | `statistic_id`*, `name`, `unit_of_measurement`, `has_mean`, `has_sum`, `statistics`* |
| `system_hub.file_list` | Answers the files of a folder Home Assistant may read. | `path`*, `recursive` |
| `system_hub.file_delete` | Delete files in a folder Home Assistant may read. | `path`* |
| `system_hub.media_list` | Answers the files of a media folder. | `path`*, `recursive` |
| `system_hub.media_delete` | Delete files of a media folder. | `path`* |
| `system_hub.labs_set` | Turn a Labs preview feature on or off. | `preview_feature`*, `enabled`* |
| `system_hub.assist_preferred` | Set the assistant Assist uses by default. | `pipeline_id`* |
Files are listed and deleted only in the folders Home Assistant may use: `www/` and the media folders by default, plus those added to `allowlist_external_dirs`; local media are written `<media folder>/<path>`, such as `local/doorbell/*.jpg`, and never reach outside that folder. A dashboard in YAML mode, and resources in YAML mode, are changed in their file, not here. System Hub doesn't disable its own entry. A log level holds until the next restart, as with the logger's own action. `mqtt_clear_retained` needs the MQTT integration; `labs_set` needs a Home Assistant that has Labs. `media_list` answers each path as `media_delete` takes it.

### Repairs

| Action | What it does | Fields |
|---|---|---|
| `system_hub.repair_create` | Raise an issue of your own in Settings → Repairs. Answers its issue_id. | `title`*, `description`, `issue_id`, `severity`, `persistent`, `learn_more_url` |
| `system_hub.repair_remove` | Remove issues raised with Raise a repair issue. | `issue_id`* |
| `system_hub.repair_ignore` | Ignore issues, or show them again: those given, else all of them (of an integration). Answers the issues changed. | `issue`, `domain`, `ignore` |
| `system_hub.repair_list` | Answers the Repairs issues: integration, ID, severity, ignored, created. | `domain`, `include_ignored` |

### Runs and logs

| Action | What it does | Fields |
|---|---|---|
| `system_hub.trace_list` | Answers the runs kept of an automation or a script: when, how it ended, error. | `entity_id`* |
| `system_hub.trace_get` | Answers a run of an automation or a script, step by step; the latest by default. | `entity_id`*, `run_id` |
| `system_hub.logbook_get` | Answers the logbook of entities or devices, everything when none is given. | `entity_id`, `device_id`, `hours` |
| `system_hub.notification_list` | Answers the persistent notifications shown. | — |
| `system_hub.system_log_get` | Answers the warnings and errors of the system log. | `level`, `integration` |

### Z-Wave and updates

| Action | What it does | Fields |
|---|---|---|
| `system_hub.zwave_rebuild_routes` | Rebuild the routes of Z-Wave devices, or of the whole network when none is given. | `device_id`, `entry_id` |
| `system_hub.zwave_reinterview` | Interview Z-Wave devices again, as their Re-interview button does. | `device_id`* |
| `system_hub.update_release_notes` | Answers the release notes of an update. | `entity_id`* |
> [!WARNING]
> `mqtt_clear_retained` with `#` (or a wide topic such as `homeassistant/#`) also clears the retained discovery messages of your MQTT devices: they disappear until they announce themselves again. Give the narrowest topic.

An issue raised with `repair_create` belongs to System Hub, its ID starting with `user_`: `repair_remove` removes only those, while `repair_ignore` ignores any integration's issues. The logbook needs the recorder; the Z-Wave actions need the Z-Wave JS integration.

`*` required.

```yaml
# Put the Christmas lights in a label, and every light of the garden in it
actions:
  - action: system_hub.label_create
    data:
      name: Christmas
      color: red
    response_variable: created
  - action: system_hub.label_add
    data:
      label_id: "{{ created.label_id }}"
      area_id: garden
```

```yaml
# Every night, clear the snapshots older than the folder holds, and sign out a guest at the end of their stay
actions:
  - action: system_hub.media_list
    data:
      path: local/doorbell/*.jpg
    response_variable: shots
  - action: system_hub.media_delete
    data:
      path: >-
        {{ shots.files | selectattr('modified', 'lt', (now() - timedelta(days=7)).isoformat())
           | map(attribute='path') | list }}
  - action: system_hub.user_sign_out
    data:
      user_id: 0123456789abcdef0123456789abcdef
```

## Maintenance mode

During works or a migration, the maintenance mode pauses for a while System Hub's notifications (persistent and notify actions; refused logins from the Internet are still notified), the Sentinel's reloads and power cycles, the night's purge and the weekly report. It is shown as a band over every tab, with **+1 h** and **End**; a timed one ends by itself, one with no end lasts until **End** (a week at most from the switch). It survives a restart, and a container still down at its end is notified then.

- **Status → Maintenance mode**: a reason and a duration (30 min, 1 h, 2 h, 4 h or no end)
- `switch.system_hub_maintenance_mode` (with at least one module on): on for a week at most, or until turned off; attributes `until` and `reason`
- Actions `system_hub.maintenance_start` (`duration` in minutes, optional; `reason`; `label_id`, `area_id`, `entity_id`: automations to pause) and `system_hub.maintenance_stop`

**Pause automations**: the form offers the labels and areas (an automation's area or its device's), with how many automations on now they name. Only those on are turned off (a run in progress finishes); at the end, only those still off are turned on again, so one turned back on by hand or one already off is left as it is. The list is kept across restarts: a maintenance that ended while Home Assistant was stopped turns them on again once it has started. The band shows the time left and how many automations are paused (their ids in its tooltip).

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-maintenance.png" alt="Maintenance mode band over the Status tab" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/panel-maintenance-dark.png" alt="Maintenance mode band over the Status tab, dark theme" width="400"> |

## Weekly report

A health summary sent once a week, set in **Settings → Weekly report** (off by default): the day and time (Sunday 19:00), the notify actions and/or a persistent notification, **Skip when everything is fine**, and the parts to include, each tile showing what it says now (or the module it needs, when that module is off: Firmware is part of Silent devices) — updates, backups, batteries, refused logins, disk forecast, startup, cleanup, inactive automations, containers, Sentinel, firmware, recurring faults (a device that started 3 outages or more in the week), high-impact dependencies (the upstream devices behind the week's outages, with how many devices are behind each), lingering repairs (open for more than 7 days, with the oldest) and Sentinel's recovery (reloads and power cycles that worked, out of those tried). One line per part, each with its level (🔴 🟠 🟢); a module turned off leaves its line out. Never sent during a maintenance. Beside the settings, the notification as it would read with the parts ticked. **Send a preview** sends it now with the settings on screen, saved or not (the action `system_hub.report_send` sends it with the settings saved); **Save** applies them without reloading System Hub.

The week's figures — outages, Sentinel's recovery rate, open repairs — are kept for 8 weeks (`.storage/system_hub.report_trend`) and shown as a **trend** under the settings, each with its direction; the report sent adds one line, how they moved since the previous week.

```text
System Hub weekly report · 2026-12-06
🟠 7 updates waiting: Home Assistant Core, Mushroom, …
🟢 Last backup 2026-12-06 03:12
🟠 3 batteries low: Front door, Kitchen remote, Cellar sensor
🟢 Disk full in about 99 days (2027-03-14)
🟠 Recurring faults: 1 (Freezer plug (6))
🟢 Sentinel recovery: 12 of 13 (92 %)
Since last week: faults 8 → 6
```

## Requirements, permissions and recovery

Every command of the panel needs an **administrator** (the cards read their module's state only). Home Assistant 2024.12 or later; a tool whose source is missing says so and stays read only, and a list read from an incomplete source never calls anything *unused*. What the tools of 5.0.0 need, and how to undo what they write:

| Tool | Needs | Without it, or with partial data | Writes, and how to undo |
|---|---|---|---|
| Database → Energy | the Energy dashboard set up, the recorder | a source with no statistics is named, nothing is computed for it | nothing |
| Database → Statistics | the recorder | the unit class is sent only from Home Assistant 2025.11 (older ones refuse it) | the unit's **name** only, after the CSV export: the values are untouched, and the CSV is the record of them |
| Logs → Debug sessions, ESPHome and MQTT | a connected ESPHome device, the MQTT integration | a device that drops is subscribed again when it comes back | retained messages cleared, only among those previewed in the last 10 minutes; a topic the broker refuses is named, the others still cleared. Copy a payload from the preview if you may need it: most devices publish their retained state again at their next update |
| Security → Access review | the Security module | the first review only records the addresses seen; the next ones compare | **Revoke…** says what it stops; a revoked session or token can't be brought back (sign in again, or create a new token) |
| Reliability → Voice assistants | Assist | a pipeline whose engine is gone is flagged | nothing: a tested sentence is never carried out |
| Troubleshoot: Zigbee, Reach | ZHA; a device with a local address | no ping or reach offered when the device has no means of its own | **Reconfigure** sets the device's bindings and reporting again (asked first); nothing stored |
| Connections → Single points of failure | ZHA or Zigbee2MQTT neighbor tables | Z-Wave, Thread, a router with no usable link: *not enough evidence* | nothing |
| Cleanup → Without observed use | — | an incomplete source makes every item *to check* | nothing |
| Cleanup → Inventory | — | *unused* only on complete sources | a floor, area or label removed after a fresh scan (create it again to undo: its id changes); a blueprint removed after a copy is kept, **Restore** in Updates → Before updating |
| Cleanup → Helpers | helpers set up in the UI | a helper written in YAML is not listed | the helper's options, the helper read again first; a reload that fails is said (options saved: reload it from its integration's page); change the source back in the helper's options |
| Cleanup → Dashboards | — | a resource that defines no card, or one written in YAML, is never removable | a resource removed after a fresh check; add its URL back in Settings → Dashboards → Resources |
| Backups → Retention | Home Assistant 2025.1 (its backup settings) | not shown on an older Home Assistant | nothing (**Back up now** is Home Assistant's) |
| Backups → Outside retention | the Backup integration; the Supervisor to know the add-ons installed | without the Supervisor's list, a missing add-on is *Unique content*, nothing is ticked beforehand and the confirmation names the add-ons to check; while a backup runs, nothing can be deleted | the backups ticked, deleted for good from every location: **no undo**. The list is read again first, and asked again if it changed |
| Updates → Before updating, Blueprints | the Updates module; a blueprint imported from a URL | a source that can't be read is skipped; a source changed since the check writes nothing | the blueprint, with a copy of the old one kept (`.storage/system_hub_blueprints/`): **Restore** puts it back |
| Extension health | the Marketplace; the Supervisor for add-ons | only what they already hold is read (no GitHub request) | the *checked* mark (**Show again** undoes it) |
| Maintenance mode, paused automations | — | an automation that couldn't be turned off is left out and logged | automations turned off, turned on again at the end (after a restart too), only those still off |
| Settings → Events | — | the counts restart with Home Assistant | a new automation, removed from Home Assistant's automation editor |
| Weekly report, new parts | the recorder (outages), the Sentinel (recovery) | a part with nothing to read is left out | its 8-week trend (`.storage/system_hub.report_trend`) |

## Lovelace cards

Two card types, **`custom:system-hub-card`** and **`custom:system-hub-mini-card`**, with `module:` choosing what they show. Nothing to install: System Hub adds them to the dashboard resources by itself (only the cards of the modules turned on), and removes them with the integration. In the visual editor, pick the module first, then its options.

| `module:` | Card | Mini card | Formerly |
|---|---|---|---|
| `status` (default) | [Status](#status) | ✓ | — |
| `system` | [System Monitor](#system-monitor) | ✓ | `system-monitor-card` |
| `security` | [Security](#security-card) | ✓ | — |
| `watchdog` | [Sentinel](#sentinel-card) | ✓ | `integration-watchdog-card` |
| `marketplace` | [Updates](#updates-card) | — | `marketplace-refresh-card` |
| `batteries` | [Batteries](#batteries-card) | ✓ | `battery-monitor-card` |
| `git_sync` | [Versioning](#versioning-card) | ✓ | `git-sync-card` |
| `automations` | [Automations](#automations-card) | ✓ | `automation-monitor-card` |
| `orphans` | [Cleanup](#cleanup-card) | ✓ | `orphan-entities-card` |

```yaml
type: custom:system-hub-card
module: batteries
```

The round button at the top right of the header opens the panel on the tab of the module (administrators, like the panel).

**Options common to the cards** (every option is in the visual editor, except those marked YAML only):

| Option | Default | Description |
|---|---|---|
| `show_title` | `true` | Show the title in the header |
| `show_subtitle` | `true` | Show the subtitle under the title |
| `illustration` | `true` | Illustrated 90 px header, whose scene follows the status; `false` for the classic header |
| `animations` | `true` | The animations and the transitions: `false` stops everything that moves in this card, as the reduced motion setting of the system does for all of them |
| `illustration_theme` | `auto` | `day` or `night` picture; `auto` follows the Home Assistant theme |
| `zoom` | `true` | Mini cards: the detail button (top right) that shows the full card in place; a click outside brings the compact view back. A mini card takes every option of the full card for that view |
| `title` | the module's name | Card title (not on Status) |
| `language` | Home Assistant's | Force a language (`en`, `fr`, `de`…) (not on Status) |
| `hide_when_ok` | `false` | Hide the card while all is fine (always shown while editing) — Security, Sentinel, Updates, Batteries and Automations |

**Only the cards?** Add System Hub with every module turned off: nothing is monitored, and the Status and System Monitor cards still work (the Automations card needs its module). The sidebar item can be hidden in **Profile → Change the order and hide items from the sidebar**.

### Status

The **Status** tab at a glance: the points to check, the score, then each area by group; a click on an area opens its tab. The mini card shows the header, the first areas to look at and a dot per area. Administrators only, like the panel.

```yaml
type: custom:system-hub-card
groups: [system, security]  # optional: only these groups (system, security, reliability, maintenance, devices)
hide_ok: true               # optional: hide the areas that are fine
```

| `system-hub-card` | `system-hub-mini-card` | Mini card, zoomed in |
|---|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-status.png" alt="Status card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-status-mini.png" alt="Status mini card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-status-mini-zoom.png" alt="Status mini card, zoomed in" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-status-dark.png" alt="Status card, dark theme" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-status-mini-dark.png" alt="Status mini card, dark theme" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-status-mini-zoom-dark.png" alt="Status mini card, zoomed in, dark theme" width="400"> |

### System Monitor

The machine running Home Assistant at a glance — CPU, RAM, disk and temperature gauges with their last 24 hours, network, storage, backups, processes, Core and OS versions — from the core [System Monitor](https://www.home-assistant.io/integrations/systemmonitor/) integration. Its entities are found by themselves, in any language. A click on a value opens its history.

Most System Monitor sensors are disabled by default: enable those you want on the **System Monitor** device.

| Section | Sensors to enable |
|---|---|
| System | Processor use, Memory usage, Disk usage, Processor temperature, Last boot, Load, IPv4 address |
| Network | Network throughput in / out, Network in / out |
| Storage | Disk use + Disk free per mount point, Swap use + Swap free |
| Processes | Process binary sensors (set in the integration's options) |

For the **database size**, add the [File Size](https://www.home-assistant.io/integrations/filesize/) integration on `/config/home-assistant_v2.db` (with `/config` in `homeassistant: allowlist_external_dirs`). An external database is followed by the [Database](#database) module instead.

```yaml
type: custom:system-hub-card
module: system
show_actions: true    # Reload, Restart and Reboot buttons (administrators only)
gauge_style: bar      # lines instead of rings
```

| Option | Default | Description |
|---|---|---|
| `show_system` / `show_network` / `show_storage` / `show_backups` / `show_processes` | `true` | Sections shown |
| `show_disk` / `show_uptime` / `show_load` / `show_ip` | `true` | Lines of the System section |
| `show_history` | `true` | 24 h curve behind the gauges and network rates |
| `show_actions` | `false` | **Reload configuration**, **Restart** and **Reboot the host**, each confirmed first, with round shortcuts before them |
| `buttons` | `[reload, restart, reboot]` | YAML only: the buttons shown with `show_actions` |
| `shortcuts` | `[file_editor, marketplace, settings]` | YAML only: also `system_hub` (opens System Hub), `integrations`, `logs`, `developer_tools` |
| `tap_action` | `more-info` | `none`: a click opens nothing |
| `interface` | all physical interfaces | Network interface to show (`eth0`…) |
| `gauge_style` | `ring` | `bar`: lines with bars, like the mini card |
| `cpu_warning` / `cpu_critical` | `70` / `90` | % from which the gauge turns orange / red |
| `ram_warning` / `ram_critical` | `80` / `95` | % |
| `disk_warning` / `disk_critical` | `80` / `90` | % |
| `temp_warning` / `temp_critical` | `75` / `90` | °C, whatever the sensor's unit |
| `swap_warning` / `swap_critical` | `50` / `80` | % |
| `backup_warning` / `backup_critical` | `2` / `7` | Days since the last automatic backup |
| `ok_color` / `warning_color` / `critical_color` | blue / theme warning / theme error | A colour name (`green`…), `[r, g, b]` or CSS colour |
| `entities` | — | YAML only: sensors of your choice, see below |

`entities` sets other sensors, in place of or next to System Monitor's — a NAS disk, a temperature from another integration:

```yaml
entities:
  processor_temperature: sensor.cpu_temperature  # also processor_use, memory_use_percent, swap_use_percent, load_1m, last_boot…
  disks:
    /mnt/hdd1: sensor.nas_volume_1_usage         # a % sensor, or use / free / use_percent
    /:                                           # the health of a disk, next to its usage
      life_left: sensor.ssd_life_left            # %
      temperature: sensor.ssd_temperature
      problem: binary_sensor.ssd_problem
  interfaces:
    lan:
      in: sensor.router_download                 # in / out rates, ipv4
      out: sensor.router_upload
```

The health of a disk shows under its name: its life left (orange from 20 %, red from 10 %), its temperature, and **Problem** in red when its `problem` sensor is on. Set alone, it is added to the usage System Monitor gives. Without `life_left`, the system disk (`/`) takes the Supervisor's disk wear when that sensor is enabled (Home Assistant 2026.12).

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor.png" alt="System Monitor card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor-dark.png" alt="System Monitor card, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor-mini.png" alt="System Monitor mini card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor-mini-dark.png" alt="System Monitor mini card, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor-mini-zoom.png" alt="System Monitor mini card, zoomed in" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor-mini-zoom-dark.png" alt="System Monitor mini card, zoomed in, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor-lines.png" alt="System Monitor card, gauge_style: bar" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor-lines-dark.png" alt="System Monitor card, gauge_style: bar, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor-actions.png" alt="System Monitor card, show_actions with shortcuts" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-system-monitor-actions-dark.png" alt="System Monitor card, show_actions with shortcuts, dark theme" width="400"> |

### Security card

What needs a look in the Security module, the worst first: **to fix** in red (refused logins from the Internet, bans, unprotected add-ons), **to check** in amber (no 2FA unless ignored, new hosts, unused tokens, credentials in clear, no HTTPS). Each row opens its sub-tab; a refused address or a ban has **✓** beside it to acknowledge it there. Details for administrators only.

| Option | Default | Description |
|---|---|---|
| `max_items` | `6` | Points shown, 1 to 20; the others under **+N more** |
| `show_ok` | `true` | The line telling what is in order |

| | Points to look at | Everything in order | Mini card, zoomed in |
|---|---|---|---|
| Card | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security.png" alt="Security card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security-ok.png" alt="Security card, everything in order" width="300"> | |
| Card, dark | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security-dark.png" alt="Security card, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security-ok-dark.png" alt="Security card, everything in order, dark theme" width="300"> | |
| Mini card | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security-mini.png" alt="Security mini card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security-mini-ok.png" alt="Security mini card, everything in order" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security-mini-zoom.png" alt="Security mini card zoomed in" width="300"> |
| Mini card, dark | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security-mini-dark.png" alt="Security mini card, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security-mini-ok-dark.png" alt="Security mini card, everything in order, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-security-mini-zoom-dark.png" alt="Security mini card zoomed in, dark theme" width="300"> |

### Sentinel card

The status and **Check now**, a summary, the unavailable integrations with their reloads (*1/3 reloads*, *Given up* with **Try again**) and the recent reloads. For an administrator, a row opens the integration's page. The mini card shows a chip per unavailable integration.

| Option | Default | Description |
|---|---|---|
| `entity` | found automatically | The **Unavailable integrations** sensor |
| `show_stats` / `show_unavailable` / `show_history` | `true` | Summary, unavailable integrations, recent reloads |
| `history_count` | `5` | Recent reloads shown, 1 to 20 |
| `check_button` | `true` | **Check now** button (any user who sees the card can run a check) |

| | Unavailable integrations | Everything available | Mini card, zoomed in |
|---|---|---|---|
| Card | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog.png" alt="Sentinel card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog-ok.png" alt="Sentinel card, all available" width="300"> | |
| Card, dark | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog-dark.png" alt="Sentinel card, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog-ok-dark.png" alt="Sentinel card, all available, dark theme" width="300"> | |
| Mini card | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog-mini.png" alt="Sentinel mini card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog-mini-ok.png" alt="Sentinel mini card, all available" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog-mini-zoom.png" alt="Sentinel mini card zoomed in" width="300"> |
| Mini card, dark | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog-mini-dark.png" alt="Sentinel mini card, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog-mini-ok-dark.png" alt="Sentinel mini card, all available, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-watchdog-mini-zoom-dark.png" alt="Sentinel mini card zoomed in, dark theme" width="300"> |

### Updates card

The status, last and next check, **Check for updates**, a progress bar while checking, the updates available (a row opens the update), **Update all** (administrators only), and what couldn't be installed or checked.

| Option | Default | Description |
|---|---|---|
| `entity` | found automatically | The Updates **Status** sensor |
| `show_next_check` | `true` | *next in …* in the subtitle |
| `show_updates` | `true` | Updates available |
| `show_system_updates` | `false` | Also list Home Assistant, add-ons and firmware updates |
| `show_failed` | `true` | Repositories that couldn't be checked |
| `check_button` / `install_button` | `true` | **Check for updates** / **Update all** buttons |

| Updates available | Checking | Installing | Up to date |
|---|---|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace.png" alt="Updates card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace-checking.png" alt="Updates card while checking" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace-installing.png" alt="Updates card while installing" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace-ok.png" alt="Updates card, up to date" width="300"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace-dark.png" alt="Updates card, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace-checking-dark.png" alt="Updates card while checking, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace-installing-dark.png" alt="Updates card while installing, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace-ok-dark.png" alt="Updates card, up to date, dark theme" width="300"> |

| `show_system_updates: true` | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace-system.png" alt="Updates card with the system updates" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-marketplace-system-dark.png" alt="Updates card with the system updates, dark theme" width="400"> |

### Batteries card

Every battery with its level, the **Notify now** bell and a **full screen** view by room, by battery type or by replacement date, with what to buy and **Export CSV**. A battery due for replacement blinks. The mini card shows only the batteries needing attention.

| Option | Default | Description |
|---|---|---|
| `entity` | found automatically | The **Low batteries** sensor |
| `columns` | `1` | Battery columns, 1 to 3 |
| `only_low` | `false` | Only the low or unavailable batteries |
| `notify_button` | `true` | Bell button that sends the notification now |
| `popup` | `true` | Full screen button |
| `expanded` | `false` | Lay the full screen view out in the card itself |
| `csv_button` | `true` | **Export CSV** button |
| `battery_models` / `battery_types` | — | Battery types for this card only, by device model (`Hue dimmer switch: CR2450`) or by entity (`sensor.remote_battery: 2× AAA`) |

| Light | Dark |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-due.gif" alt="Batteries card, due battery animation" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-due-dark.gif" alt="Batteries card, due battery animation, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries.png" alt="Batteries card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-dark.png" alt="Batteries card, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-low.png" alt="Batteries card, low batteries only" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-low-dark.png" alt="Batteries card, low batteries only, dark theme" width="400"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-mini.png" alt="Batteries mini card" width="400"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-mini-dark.png" alt="Batteries mini card, dark theme" width="400"> |

<details>
<summary>Full screen view</summary>

| View | Light | Dark |
|---|---|---|
| By replacement date | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-popup-forecast.png" alt="Full screen by replacement date" width="500"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-popup-forecast-dark.png" alt="Full screen by replacement date, dark theme" width="500"> |
| By room | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-popup.png" alt="Full screen by room" width="500"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-popup-dark.png" alt="Full screen by room, dark theme" width="500"> |
| By battery type | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-popup-type.png" alt="Full screen by type" width="500"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-popup-type-dark.png" alt="Full screen by type, dark theme" width="500"> |
| Phone, by room | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-popup-phone.png" alt="Phone, by room" width="241"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-popup-phone-dark.png" alt="Phone, by room, dark theme" width="241"> |
| Phone, by battery type | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-popup-phone-type.png" alt="Phone, by type" width="241"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-batteries-popup-phone-type-dark.png" alt="Phone, by type, dark theme" width="241"> |

</details>

### Versioning card

The status, branch and remote, the last commit, the changed files, the last push and export. **Commit & push** opens a message box (the ✨ button writes the message with the AI task), **Pull** shows when the remote is ahead, and **View changes** opens a full-screen diff viewer, like an editor's source control view. The actions are for administrators only.

| Option | Default | Description |
|---|---|---|
| `entity` | found automatically | The Versioning **Status** sensor (the repository shown) |
| `show_files` | `true` | List of the changed files |
| `show_export` | `true` | Last export and **Export dashboards** |

| Changes pending | Up to date | Push failed | Commit & push |
|---|---|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync.png" alt="Versioning card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-clean.png" alt="Versioning card, up to date" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-error.png" alt="Versioning card, push failed" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-confirm.png" alt="Versioning card, commit confirmation" width="300"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-dark.png" alt="Versioning card, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-clean-dark.png" alt="Versioning card, up to date, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-error-dark.png" alt="Versioning card, push failed, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-confirm-dark.png" alt="Versioning card, commit confirmation, dark theme" width="300"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-mini.png" alt="Versioning mini card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-mini-clean.png" alt="Versioning mini card, up to date" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-mini-error.png" alt="Versioning mini card, push failed" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-mini-zoomed.png" alt="Versioning mini card zoomed in" width="300"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-mini-dark.png" alt="Versioning mini card, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-mini-clean-dark.png" alt="Versioning mini card, up to date, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-mini-error-dark.png" alt="Versioning mini card, push failed, dark theme" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-mini-zoomed-dark.png" alt="Versioning mini card zoomed in, dark theme" width="300"> |

| Diff viewer | Phone |
|---|---|
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-diff.png" alt="Diff viewer" width="640"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-diff-phone.png" alt="Diff viewer on a phone" width="250"> |
| <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-diff-dark.png" alt="Diff viewer, dark theme" width="640"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-git-sync-diff-phone-dark.png" alt="Diff viewer on a phone, dark theme" width="250"> |

### Automations card

The failed automations (error, failed step, **Trace**, **Edit**, **Clear**) and the unavailable linked entities with what uses them, plus **Refresh**. Needs the Automations module, whose two sensors it reads.

| Option | Default | Description |
|---|---|---|
| `show_failed` / `show_linked` | `true` | Failed automations / unavailable linked entities |
| `expand_failed` / `expand_linked` | `false` | Lists unfolded when the card loads |
| `show_details` | `true` | Error message of each failed automation |
| `show_controls` | `true` | **Clear** and **Clear all** buttons (administrators only) |
| `max_items` | `5` | Items per list before **Show more** |
| `exclude_devices` / `exclude_entities` | — | Devices and entities to ignore (patterns with `*` and `?`) |
| `failed_entity` / `linked_entity` | found automatically | The Automations module's sensors |

| | Light | Dark |
|---|---|---|
| Lists folded | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations.png" alt="Automations card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-dark.png" alt="Automations card, dark theme" width="300"> |
| Lists unfolded | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-open.png" alt="Automations card unfolded" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-open-dark.png" alt="Automations card unfolded, dark theme" width="300"> |
| All good | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-ok.png" alt="Automations card, all good" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-ok-dark.png" alt="Automations card, all good, dark theme" width="300"> |
| Mini card | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-mini.png" alt="Automations mini card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-mini-dark.png" alt="Automations mini card, dark theme" width="300"> |
| Mini card, all good | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-mini-ok.png" alt="Automations mini card, all good" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-mini-ok-dark.png" alt="Automations mini card, all good, dark theme" width="300"> |
| Mini card, zoomed in | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-mini-zoom.png" alt="Automations mini card zoomed in" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/card-automations-mini-zoom-dark.png" alt="Automations mini card zoomed in, dark theme" width="300"> |

### Cleanup card

A counter per reason (a click filters on it), the orphaned entities with a search and what uses each, ticked then **Remove**d or **Ignore**d once confirmed, and the orphan devices.

| | Light | Dark |
|---|---|---|
| Card | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card.png" alt="Cleanup card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-dark.png" alt="Cleanup card, dark theme" width="300"> |
| Two entities selected | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-selected.png" alt="Cleanup card, two entities selected" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-selected-dark.png" alt="Cleanup card, two entities selected, dark theme" width="300"> |
| Used by an automation | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-used.png" alt="Cleanup card, entity used by an automation" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-used-dark.png" alt="Cleanup card, entity used by an automation, dark theme" width="300"> |
| Filtered on a reason | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-filtered.png" alt="Cleanup card filtered on a reason" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-filtered-dark.png" alt="Cleanup card filtered on a reason, dark theme" width="300"> |
| No orphan | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-ok.png" alt="Cleanup card, no orphan" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-ok-dark.png" alt="Cleanup card, no orphan, dark theme" width="300"> |
| Remove, confirmed | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-confirm.png" alt="Cleanup card asking to confirm" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-confirm-dark.png" alt="Cleanup card asking to confirm, dark theme" width="300"> |
| Orphan devices | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-devices.png" alt="Cleanup card, orphan devices" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-card-devices-dark.png" alt="Cleanup card, orphan devices, dark theme" width="300"> |
| Mini card | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-mini.png" alt="Cleanup mini card" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-mini-dark.png" alt="Cleanup mini card, dark theme" width="300"> |
| Mini card, no orphan | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-mini-ok.png" alt="Cleanup mini card, no orphan" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-mini-ok-dark.png" alt="Cleanup mini card, no orphan, dark theme" width="300"> |
| Mini card, zoomed in | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-mini-zoom.png" alt="Cleanup mini card zoomed in" width="300"> | <img src="https://raw.githubusercontent.com/juju35/ha-system-hub/main/screenshots/orphans-mini-zoom-dark.png" alt="Cleanup mini card zoomed in, dark theme" width="300"> |

## Migrating

System Hub replaces Integration Watchdog, Marketplace Refresh, Battery Monitor, Git Sync, Orphan Entities and the System Monitor and Automations cards. These repositories are archived:

1. Set up System Hub and turn on the matching modules: each one takes over the settings of the integration it replaces (for Batteries, the types set in the cards and the spare batteries come with **Settings → Batteries ⚙ → Import from Battery Monitor**)
2. Remove the old integrations and their card resources, so nothing runs twice — a repair reminds you while one is still set up
3. Rename the actions, events and entities in your automations (table below)

The cards are moved by themselves: at every start, System Hub rewrites the old card types (and those of System Hub 1.x) in the dashboards edited from the UI, their options kept, after saving them in `.storage/system_hub.dashboards_backup`. A YAML dashboard isn't rewritten: a repair lists its cards to change.

| Before | System Hub |
|---|---|
| `integration_watchdog.check` / `.reset` | `system_hub.watchdog_check` / `.watchdog_reset` |
| `integration_watchdog_reloaded` / `_power_cycled` events | `system_hub_integration_reloaded` / `system_hub_device_power_cycled` |
| `sensor.integration_watchdog_*`, `button.integration_watchdog_check_now` | `sensor.system_hub_sentinel_*`, `button.system_hub_sentinel_check_now` |
| `marketplace_refresh.check_updates` / `.check_repository` / `.install_updates` | `system_hub.marketplace_check_updates` / `.marketplace_check_repository` / `.marketplace_install_updates` |
| `marketplace_refresh_updates_found` event | `system_hub_marketplace_updates_found` |
| `sensor.marketplace_refresh_*`, `button.marketplace_refresh_check_for_updates` | `sensor.system_hub_updates_*`, `button.system_hub_updates_check_for_updates` |
| `battery_monitor.notify` / `.set_stock` / `.export` | `system_hub.batteries_notify` / `.batteries_set_stock` / `.batteries_export` |
| `battery_monitor_low` / `_replaced` events | `system_hub_battery_low` / `system_hub_battery_replaced` |
| `sensor.battery_monitor_*`, `button.battery_monitor_notify_now` | `sensor.system_hub_batteries_*`, `button.system_hub_batteries_notify_now` |
| `git_sync.commit_push` / `.pull` / `.generate_message` / `.get_diff` / `.export_dashboards` / `.generate_ssh_key` | `system_hub.git_sync_commit_push` / `.git_sync_pull` / … (`repository` instead of `config_entry_id`) |
| `git_sync_committed` / `git_sync_exported` events | `system_hub_git_committed` / `system_hub_dashboards_exported` |
| `sensor.git_sync_<repo>_*`, `button.git_sync_<repo>_*` | `sensor.system_hub_versioning_*`, `button.system_hub_versioning_*` |
| `orphan_entities.scan` / `.remove` / `.remove_devices` / `.ignore` | `system_hub.orphans_scan` / `.orphans_remove` / `.orphans_remove_devices` / `.orphans_ignore` |
| `orphan_entities_removed` / `_devices_removed` events | `system_hub_orphans_removed` / `system_hub_orphans_devices_removed` |
| `sensor.orphan_entities_*`, `button.orphan_entities_scan_now` | `sensor.system_hub_cleanup_*`, `button.system_hub_cleanup_scan_now` |

## Development

```bash
npm install --no-save --no-package-lock acorn@8.19.0
node scripts/build-frontend.mjs                  # assembles src/ into custom_components/system_hub/frontend/
pip install -r requirements_test.txt && pytest   # integration tests
node --test test/*.test.mjs                      # panel and card tests
```

The panel and the cards are plain JavaScript served by the integration. Their source is split into ES modules under `src/system-hub-panel/` and `src/<card>/` (entry `index.js`, translations one file per language in `i18n/`); `scripts/build-frontend.mjs` assembles each into `frontend/system-hub-panel.js` or `frontend/cards/<card>.js`, which is not committed (the release builds it). The screenshots are rendered with mock data by `scripts/screenshots*.py`.

## Translations

English, French, German, Spanish, Italian, Dutch, Portuguese (Portugal and Brazil), Polish, Romanian, Danish, Swedish, Bulgarian, Russian, Ukrainian, Hungarian, Slovak, Czech, Slovenian, Latvian, Greek and Serbian (Cyrillic and Latin). The language follows Home Assistant's; `language:` forces it on a card.

## License

[MIT](https://github.com/juju35/ha-system-hub/blob/main/LICENSE)

## Support

If you find this project useful, you can support its development:

<a href="https://buymeacoffee.com/julienstep9"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="50"></a>

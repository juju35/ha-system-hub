---
title: The modules
order: 3
icon: mdiPuzzleOutline
subtitle: What each module does for you, and which ones are on by default.
---

> [!SUMMARY]
> Each feature is a **module**. The defaults are a good start: a module only shows up when it has something to say, and you can change your mind any time.

The setup ticks every module that can run on your installation. You can keep them all: each one only shows up when it has something to say. Purge and Versioning stay off until you choose them, because they delete files or need a Git repository.

> [!EXAMPLE]
> A Home Assistant OS update asks for a reboot of the host: **System → Host health** shows *Host reboot pending* with a **Reboot the host** button, and the Status tab counts it as something to watch.

## System

| Module | What it does for you | Default |
|---|---|---|
| **Resources** | CPU, RAM, disks and their wear, temperature, network; when the disk will be full; restart and reboot buttons | always |
| **Host health** | What the Supervisor says is wrong (unhealthy, unsupported, its issues and the fixes it suggests, applied with a click, dismissed, or always ignored when it keeps coming back; `no_current_backup` is cross-checked against actual backup contents and confirms encryption and destination before creating a full backup), a reboot pending, disk wear, the clock, under-voltage; **Check again** has the Supervisor run its checks again first | with the Supervisor |
| **Containers** | Core, Supervisor and add-ons: state, version, CPU, memory (monitoring only) | with the Supervisor |
| **Database** | Size and growth of the database, who writes the most, orphaned statistics, a recorder configuration to copy, state storms caught live | on |
| **Startup** | How long Home Assistant takes to start, and which integration slows it down | on |

## Security

| Module | What it does for you | Default |
|---|---|---|
| **Security** | Refused logins and bans (acknowledged in a click, from the card too), 2FA (an account that can't have it can be ignored), signed-in sessions, tokens, exposure, certificates about to expire, unprotected add-ons, passwords in clear (one that isn't can be ignored) | on |

## Reliability

| Module | What it does for you | Default |
|---|---|---|
| **Logs** | The log grouped by integration; only frequent errors count (Status shows them as *frequent errors · 24 h*). Debug sessions: one integration, an ESPHome device or an MQTT topic for a set time, then a redacted report; retained MQTT messages previewed, then cleared | on |
| **Sentinel** | Reloads integrations whose entities are all unavailable; power cycles hung devices (with a per-rule threshold for shared gateways) | on |
| **Outages** | The devices that went offline over the last 7 days, grouped when they did so together: the first one, the shared gateway, the log of the integration at the time and what the Sentinel did or why it waits | always |
| **Automations** | Automations that haven't run for 60 days; why one didn't run, a dry run of what it would do now, a check of what is written so that it silently does nothing; the automations whose runs fail and the entities they use that stay unavailable, with two sensors and, if you want, a repair for each | on |
| **Configuration** | Automations and scripts Home Assistant could not load, with the error; integrations to sign in again, retrying, failed or not loaded; the voice assistants' engines and recent failures, with a sentence tester that runs nothing | always |

When the Watchdog is enabled, **Reliability → Configuration** hides **Retrying** from the list, counts and badges for domains in `watchdog.ignored_integrations` and individual entries in `watchdog.ignored_entries`. Home Assistant keeps trying to reconnect. Sign-in requests and other errors remain visible.

## Maintenance

| Module | What it does for you | Default |
|---|---|---|
| **Updates** | Every update in one place, with **Update all**, the breaking changes of a release that concern you, the blueprints with a newer version, and the health of your extensions | HA 2026.11+ |
| **Backups** | Last backup (from Home Assistant, automatic or not, or Proxmox VE, or both, each on its own line) and next one, each location with what its retention deletes next, the last good copy, the backups outside the retention to delete, **Back up now** | on |
| **Purge** | Deletes old files every night (`mcp_backups` by default) | off |
| **Versioning** | Commits and pushes the configuration to Git, with AI commit messages | off |

## Devices

| Module | What it does for you | Default |
|---|---|---|
| **Silent devices** | Zigbee, Z-Wave, Matter, ESPHome, Bluetooth devices not heard from, with network maps, the health of the ESPHome nodes, their firmware, and the sensors late on their expected updates | with a radio integration |
| **Batteries** | Low batteries notified twice a day (optionally limited to selected labels), replacement forecast, spares to buy | on |
| **Cleanup** | Entities and devices left behind, removed or ignored in bulk, with a recycle bin to restore them; read-only diagnostics for unavailable and unknown entities; automations and dashboards pointing at something gone, with **Configuration checks**; leftovers (files of `www/`, card folders, custom integrations nothing uses); helpers, scripts, scenes and groups without observed use, judged unused only on complete sources; an inventory review (empty floors and areas, unused labels and blueprints, obsolete customizations, integrations without devices, areas without sensor) with its evidence; helpers and groups with a source or member gone, with a checked replacement; dashboard resources mapped to their cards, missing pictures and public files | on |
| **House** | The home room by room, each device by its state (leaving out what System Hub is told to ignore); **Inventory** (sortable device table, custom display/print columns, privacy blur, CSV and PDF print export, per-device notes, photos, files, links and optional AI manual lookup); **Connections** (gateway map and list, Thread neighbors, UniFi/Omada and Freebox links); **Dependencies** (**Sources**, **Used by**, **Compare**, rename and removal previews, declared integration links) | always |

> [!TIP]
> Change your mind any time in the panel's **Settings** tab: a module turned off keeps its settings, so turning it back on picks up where it left off.

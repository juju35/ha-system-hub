---
title: The modules
order: 3
icon: mdiPuzzleOutline
subtitle: What each module does for you, and which ones are on by default.
---

> [!SUMMARY]
> Each feature is a **module**. The defaults are a good start: a module only shows up when it has something to say, and you can change your mind any time.

The setup ticks every module that can run on your installation. You can keep them all: each one only shows up when it has something to say. Purge and Versioning stay off until you choose them, because they delete files or need a Git repository.

## System

| Module | What it does for you | Default |
|---|---|---|
| **Resources** | CPU, RAM, disks and their wear, temperature, network; restart and reboot buttons | always |
| **Containers** | Core, Supervisor and add-ons: state, version, CPU, memory (monitoring only) | with the Supervisor |
| **Database** | Size and growth of the database, who writes the most, a recorder configuration to copy | on |

## Security

| Module | What it does for you | Default |
|---|---|---|
| **Security** | Refused logins, 2FA, tokens, exposure, unprotected add-ons, passwords in clear | on |

## Reliability

| Module | What it does for you | Default |
|---|---|---|
| **Logs** | The log grouped by integration; only frequent errors count | on |
| **Sentinel** | Reloads integrations whose entities are all unavailable; power cycles hung devices | on |
| **Automations** | Failed automations and unavailable entities, from [Automation Monitor](https://github.com/olli-dot-dev/ha-automation-monitor) | with Automation Monitor |

## Maintenance

| Module | What it does for you | Default |
|---|---|---|
| **Updates** | Every update in one place, with **Update all** | HA 2026.11+ |
| **Backups** | Last and next backup, each location, **Back up now** | on |
| **Purge** | Deletes old files every night (`mcp_backups` by default) | off |
| **Versioning** | Commits and pushes the configuration to Git, with AI commit messages | off |

## Devices

| Module | What it does for you | Default |
|---|---|---|
| **Silent devices** | Zigbee, Z-Wave, Matter, ESPHome, Bluetooth devices not heard from, with network maps | with a radio integration |
| **Batteries** | Low batteries notified twice a day, replacement forecast, spares to buy | on |
| **Cleanup** | Entities and devices left behind, removed or ignored in bulk | on |

> [!TIP]
> Change your mind any time in the panel's **Settings** tab: a module turned off keeps its settings, so turning it back on picks up where it left off.

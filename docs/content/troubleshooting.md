---
title: Troubleshooting
order: 9
icon: mdiLifebuoy
subtitle: The usual questions, and what to do when something looks wrong.
---

> [!SUMMARY]
> The usual questions, and what to do when something looks wrong.

## I don't see System Hub in the sidebar

The panel is for administrators only, and appears once the integration is added in **Settings → Devices & services** (installing it from the Marketplace is not enough).

## The Containers module is missing

It needs the Supervisor: Home Assistant OS or a Supervised installation. A Docker or Core installation has no Supervisor to read.

## There is no Disk wear tile

It reads the Supervisor's **Disk lifetime** sensor (Home Assistant 2026.12, Home Assistant OS or Supervised), disabled by default: enable it on the Supervisor's host device in **Settings → Devices & services**. It tells how much of the rated life of an SSD or eMMC is used, in steps of 10 %, so a new disk already shows 10 %.

## The Resources tab is almost empty

Add the [System Monitor](https://www.home-assistant.io/integrations/systemmonitor/) integration, then enable the sensors you want on its device: most are disabled by default.

## The disk forecast says "Not enough history"

It needs 7 days of the long-term statistics of a System Monitor **Disk usage** sensor: enable that sensor, then wait a week. The **What grows the most** list fills a day after it is first measured.

## Breaking changes are not shown on Home Assistant's card

They are read from the release notes on home-assistant.io when the Updates tab opens: without Internet access, or when the page can't be read, the card says so. Only Home Assistant Core's card has them.

## Home Assistant's dialog of an update has no release notes

A version of this repository was installed and Home Assistant has not restarted since: its dialog gives no release notes until then. The card in System Hub still shows their start, and **Release notes** opens them on the web.

If the card says **Restart pending** instead, the notes could not be read (GitHub not answering, for example): System Hub asks for them again by itself, after a minute, then less and less often.

## An update is installed, but the old version still runs

The Updates tab then shows **Versions not running yet**, with the version available, installed and loaded:

- **Restart needed**: Home Assistant loads an integration at its start only. Restart it.
- **Refresh the page**: this browser still runs the previous file of a card. Refresh, on each device that shows it.
- **Not checked**: this page has not loaded the card. Open a dashboard that uses it, then come back to the tab.

## The Z-Wave network says no Z-Wave JS UI gateway answered

Without the Z-Wave integration, the view asks Z-Wave JS UI over MQTT. In Z-Wave JS UI, check **Settings → MQTT** (connected to the broker Home Assistant uses) and **Settings → Home Assistant → MQTT Discovery**, then select **Read again**.

## I only want the cards

Add System Hub with every module turned off: nothing is monitored, and the Status and System Monitor cards still work. The Automations card needs the Automations module on. Hide the sidebar entry in **Profile** if you like.

## Security says a password is in clear, but I use !secret

Look at the file the row names. A *Backup copy* (Zigbee2MQTT writes `configuration_backup_v3.yaml` when it migrates its settings) still holds the old password in clear: delete it once checked. A value that is not a credential at all: **Ignore** it — it stays listed but no longer counts.

## A device shows as unreachable in House, but I ignore its integration

Ignored in System Hub, it is drawn dashed grey and not counted: its integration ignored in the Cleanup or Sentinel settings, its entry in the Sentinel's, or the device in Silent devices. Ignored only elsewhere (in Home Assistant, say), it still counts: add it to one of those settings.

## The House plan shows all the rooms on one level

No floor is set up yet: add floors in **Settings → Areas, labels & zones** and put each area on its floor, and the plan draws the house.

## A room of the House plan has the wrong furniture, or almost none

The furniture follows the name of the area (*Kitchen*, *Bathroom*, *Garage*…), else its icon. A room called *Blue room* gets a sideboard and a plant: give its area an icon in **Settings → Areas, labels & zones**, a bed for example, and it becomes a bedroom.

## An integration misbehaves and its maintainer asks for a debug log

Open **Reliability → Logs**, pick the integration under **Debug sessions** (or **Debug** on its row) and a duration, and reproduce the problem. When the time is up, or on **Stop**, its log levels go back to what they were. **Download** gives the session's lines with addresses, e-mails, tokens and the integration's configuration values replaced: attach that file to the issue.

For an ESPHome device, pick **ESPHome device** above the list: the device's own log lines are kept for the session. For a Zigbee2MQTT device, pick **MQTT topic** and type `zigbee2mqtt/<its name>/#`.

> [!EXAMPLE]
> Your Zigbee plug drops every evening. Start a 60-minute session for Zigbee Home Automation at 19:30, wait for the drop, then **Download**: the report holds ZHA's and its radio library's debug lines, with no IP or network key in it.

> [!NOTE]
> A restart of Home Assistant ends a session: the levels come back from your configuration, and its lines are not kept.

## My change in system_hub.yaml is not applied

The file is checked before it is applied. When something in it is wrong, the settings in use stay and **Settings → Repairs** shows *System Hub: system_hub.yaml is invalid* with the error. Fix the line it names and save: the repair goes away and the file is applied within seconds.

## Something looks wrong

Download the diagnostics (**Settings → Devices & services → System Hub → ⋮ → Download diagnostics**, secrets redacted) and [open an issue](https://github.com/juju35/ha-system-hub/issues) with it.

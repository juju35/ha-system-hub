---
title: Everyday tasks
order: 5
icon: mdiCheckboxMarkedCircleOutline
subtitle: Update everything, bring back an integration, never miss a dead battery…
---

> [!SUMMARY]
> Ready-made answers to the questions you'll have: how to update everything at once, bring back an integration that drops, never miss a dead battery, back up the configuration…

Pick what you want to do; each one takes a few minutes.

## Keep everything up to date

1. Open **Maintenance → Updates**: Home Assistant, add-ons, firmware and Marketplace repositories are listed together.
2. Keep **Back up before installing** ticked in the confirmation for a safety net (tick **Back up before installing updates** in **Settings → Updates ⚙** to have it by default).
3. Click **Update all**: each update installs in turn, Home Assistant Core last, with its progress shown.
4. If an integration was updated, System Hub offers to **restart Home Assistant** at the end. Click **Cancel** to do it later: a **Restart needed** card stays at the top of the tab until then.

> [!NOTE]
> Some integrations only tell that a new version exists and can't install it (Pi-hole, for example): their card shows the versions and the release notes without an **Install** button, and **Update all** leaves them out. Update those from their own app.

The Marketplace is checked on the server every 24 h; **Check for updates** checks now. When the last check failed, the tab shows two dates: the last attempt and the last successful check, so you know how old the list is.

> [!TIP]
> Before updating Home Assistant, look at its card: **Breaking changes for you** lists the changes of the new version that concern the integrations you use. Fix them first, or right after the update. Another update whose release notes tell of one is marked **Breaking change**: read its notes before installing.

**Before updating**, above the updates, gathers what to know first: those breaking changes, and the Marketplace updates that need a newer Home Assistant (install them after Core). Click **Blueprints → Check** to compare each imported blueprint with its source, **Compare** to see the inputs added or removed, then **Update…** to take the new version. A copy of the old one is kept: **Restore**, under the blueprints, puts it back.

## Keep a note on an update

1. Open **Maintenance → Updates** and click the **note button** on a Marketplace update's tile.
2. Write what to remember (300 characters at most), then **Save**. The note shows on the tile of every next version, before you install it.
3. To clear it, open it again and click **Remove**.

> [!EXAMPLE]
> A card needs a look after each update: note *Check the battery groups*. Next month, the new version shows with that reminder above its **Update** button.

> [!NOTE]
> The note is shared by all administrators, and is only a reminder: it neither holds the update back nor leaves it out of **Update all**.

## Ignore an update for good

1. Open **Maintenance → Updates** and click the **crossed-out eye** on the update's tile: this version and all the next ones are skipped, in Home Assistant's Settings and dashboards too, even after a restart.
2. To change your mind, open **Ignored updates** at the bottom of the tab and click **Stop ignoring**.

> [!EXAMPLE]
> A database container must stay on its version: ignore its update, and it no longer counts among the updates waiting, nor in **Update all**.

> [!NOTE]
> An add-on that updates by itself can't be skipped in Home Assistant: it is only left out of System Hub.

## Keep a good backup

1. Open **Maintenance → Backups**: **Retention** shows, for each location, what the next automatic backup will delete.
2. Look at **Last good copy**: the newest complete backup, database included (the MariaDB add-on, if your history is there), with no location failed.
3. Red means the next automatic backup would delete it: click **Back up now**. A manual backup is never deleted by the retention.

> [!EXAMPLE]
> Local storage keeps 3 copies and the last two failed in the cloud: the good one is the oldest, and it goes next. **Back up now** keeps a fresh one before it does.

## Follow the Proxmox VE backup too

For a Home Assistant that runs in a virtual machine on Proxmox VE.

1. On the node's device of the Proxmox VE integration, enable **Last backup** and **Backup status** (disabled by default).
2. Open **Settings → Backups**, choose **Both, each followed**, then **Last backup** as the last backup of the VM, and save.
3. Open **Maintenance → Backups**: **Backups followed** has a line for Home Assistant and one for Proxmox VE.

> [!EXAMPLE]
> Last night's Proxmox VE backup failed: its line is red and Status shows a problem, even with a good Home Assistant backup.

> [!NOTE]
> These sensors tell the node's last backup job, whichever machines it holds.

## Clean up old backups

1. Open **Maintenance → Backups**: the list opens on **Outside retention**, the backups Home Assistant never deletes by itself.
2. Read why each one is there: **Replaced** can go, **Add-on uninstalled** and **Unique content** may be the only copy of something, **Another Home Assistant** belongs to another house that shares the location. The old replaced ones are already ticked.
3. Click **Delete selection…**, read what would be lost, then **Delete for good**.

> [!EXAMPLE]
> A backup made before an add-on's update a year ago is **Replaced**: last night's automatic backup holds that add-on too.

> [!WARNING]
> A deleted backup can't be brought back. The last good copy is locked, so it can't be deleted by mistake.

## Spot abandoned extensions

1. Open **Maintenance → Updates** and scroll to **Extension health**: the Marketplace repositories archived, removed from the store, without a commit for a year, with pre-releases only, installed from a branch or needing a newer Home Assistant, and the add-ons deprecated, no longer offered or stopped with a manual start. An update's own card shows them too, with **Don't flag again**.
2. **Open** one to read why, then replace or remove it from the Marketplace or the add-on store.
3. **Mark as checked** one you keep on purpose: it comes back only if something new is found.

> [!EXAMPLE]
> A card you installed years ago shows **Archived** and **Stale**: its author no longer maintains it. Look for a maintained alternative before a Home Assistant update breaks it.

## Bring back integrations that drop

Sentinel works on its own: when every entity of an integration (its buttons apart) has been unavailable for 15 minutes, it reloads it — up to 3 times, then it notifies you and raises a repair.

> [!EXAMPLE]
> Your weather integration loses its connection at 03:00 and all its entities become unavailable. At 03:15, Sentinel reloads it and the weather is back — you never noticed. If it fails 3 times, you get a notification in the morning.

Under each integration still unavailable, **Reliability → Sentinel** says why it was not reloaded yet: *Waits for its grace period (until 03:15)*, *Waits before the next attempt*, *Held: the pause switch is on*, *Held: given up until it recovers*…

> [!TIP]
> To hear about an outage on your phone, trigger an automation on the `system_hub_outage` event: `state` is `started` when an integration is still down past its grace period, `ended` when it is back (with `duration`). The README has a ready-made example.

1. Open **Settings → Sentinel ⚙** to change the grace period, ignore an integration or add a **Pause entity** (for a planned outage).
2. For a device that only comes back once unplugged (router, hub, camera): **Add a power cycle**, pick the device and the smart plug that powers it (use **Edit a power cycle** later to adjust a shared gateway's **Minimum unavailable devices**). Rules sharing the same plug share a retry delay so another rule won't cut power again too soon.

## Find out why devices went offline

1. Open **Reliability → Outages**: every device that went offline over the last 7 days, those that did so together in one incident, the newest first.
2. Pick an incident: the first device to drop, how many followed and the device most of them route through, a timeline, the integration's errors in the log at that moment, and what the Sentinel did — or why it is still waiting.
3. **Show in House** opens the first device's sheet: its last 7 days and the devices that went offline with it.

> [!EXAMPLE]
> Seven Zigbee devices dropped at 08:37, the hallway plug first. It is the 4th time this week, every time the same plug first, and zha logged *MAC_NO_ACK* just before: the plug is the one to check or replace, not the six devices behind it.

> [!NOTE]
> A shared outage is a pattern, not a proven cause. Nothing is restarted from this tab, and a TV whose plug you switched off shows as **Powered off**, not as an outage.

![Outages tab](shot:panel-outages|760)

## Switch a device off at its plug without alerts

A TV, a power strip or a gaming PC that you turn off at its smart plug goes unavailable — that's expected, so tell System Hub which devices are on which plug.

1. Open **Settings → Plugs** and **Add a plug**.
2. Pick the plug, then every device on it. Keep **Also when the plug is unavailable** on, and the 5-minute **Grace period after switching on** unless a device takes longer to come back.
3. **Save**. While the plug is off, its devices show in grey as **Powered off**: no reload by the Sentinel, not silent, no unavailable entity in Automations. Once it is on again (and its grace period is over), they are followed as before.

> [!EXAMPLE]
> The TV plug is off for the night. The Bravia and Android TV Remote integrations go unavailable, but the Sentinel lists them in grey, *TV plug off on purpose: not reloaded*, and nothing is notified. The next evening the plug is switched on and the TV is back within the 5-minute grace period.

> [!TIP]
> A device that is also power cycled by the Sentinel works with both: no power cycle while its plug is off on purpose.

## Choose which alerts reach you

Everything stays monitored; you only choose where each alert goes. Open **Settings → Notifications**: under **Alert channels**, each kind of alert has two buttons, **Persistent** (the bell in Home Assistant) and **Mobile** (the module's notify actions). Click one to turn it on or off; it is saved at once.

> [!EXAMPLE]
> You check the batteries in System Hub every week anyway: turn off both buttons of **Low battery reminders** — the list stays up to date, no more twice-daily message. For the Sentinel, keep only **Mobile** on **Gave up**: the reloads that worked or failed once stay in its history, and your phone buzzes only when it has run out of attempts.

> [!TIP]
> Every alert also fires the `system_hub_alert` event, even one sent nowhere: an automation can send it elsewhere (a TV, a smart speaker). See the [README](https://github.com/juju35/ha-system-hub#alert-event).

## Keep the nights quiet

1. Open **Settings → Notifications → Quiet hours** and turn it on.
2. Set the window, 22:00 → 07:00 by default.
3. Turn on **Let errors through** if a container down, the Sentinel giving up or a refused login should still wake you.

During the window, alerts for your phone wait. At its end they arrive as **one message**, the newest alert of each subject only. Persistent notifications are not held: they make no sound.

> [!EXAMPLE]
> Mosquitto restarts at 03:10 and the Sentinel reloads Hue at 04:00. Nothing buzzes. At 07:00 one message: *System Hub: alerts held during the quiet hours (2)*, with *Container back* and *Integration reloaded*.

> [!TIP]
> An add-on that restarts in a few seconds notifies nothing: a container must stay down for **2 minutes** before it is told (**Settings → Containers ⚙ → Delay before telling**, 0 to be told at once).

## Never miss a dead battery

1. Nothing to do: every battery is followed, and those below 20 % for a day are notified at 09:00 and 19:00 (or limit monitoring to tagged entities with **Only batteries with these labels** in **Settings → Batteries ⚙**).
2. To get the notification on your phone, add `notify.mobile_app_…` in **Settings → Batteries ⚙ → Notify actions**.
3. Set the battery types (**Battery types**, or [Battery Notes](https://github.com/andrew-codechimp/HA-Battery-Notes)), then your spare stock with `system_hub.batteries_set_stock`: System Hub tells you what to buy.
4. A device read by two integrations (a camera's cloud and its RTSP stream) has two sensors for one battery: group them in **Settings → Batteries ⚙ → Same battery, several sensors**. It is then one line, counted once, with its most recent reading (or the lowest recent one: tick **Lowest reading counts**); click it to see each source. **Sources disagree** means two recent readings are 15 points apart or more. When one of the sensors is unavailable while another one still answers, the line names it, and the **Source to check** filter lists only these batteries.

> [!EXAMPLE]
> The front door sensor drops to 15 % on Monday. On Tuesday at 19:00, still below 20 % for a day, it's in the notification: *Front door (Entrance): 15 % · CR2032*. You have 2 CR2032 in stock: System Hub doesn't ask you to buy any.

## Back up the configuration to Git

1. Make `/config` a repository (in the Terminal add-on):

   ```sh
   cd /config
   git init -b main
   git remote add origin git@github.com:<you>/homeassistant-config.git
   ```

2. Add a `.gitignore` that keeps secrets out:

   ```text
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

3. Turn **Versioning** on in the **Settings** tab: it asks for the repository and checks it.
4. Run `system_hub.git_sync_generate_ssh_key` in **Developer tools → Actions** and add the public key to GitHub as a **deploy key** with write access.

> [!WARNING]
> Everything not ignored is pushed. Keep credentials in `secrets.yaml` and use a **private** repository. System Hub refuses to commit known secret files anyway.

Then it commits every hour when something changed. With an AI Task entity, the commit messages write themselves.

## Find silent Zigbee, Z-Wave or Bluetooth devices

1. Open **Devices → Silent devices**: the devices not heard from for 24 h, then the weak signals.
2. Switch to **Zigbee network**, **Z-Wave network**, **Matter network** or **Bluetooth network**: silent devices show in red on their last link. **Network health**, under the map, lists the weak links, busy routers, dead or slow Z-Wave nodes, unreachable Matter devices and your Thread networks. With Zigbee2MQTT, the map can take several minutes to come: it asks every router in turn, and waits for those that are switched off.
3. **Ignore** a device you know is off, so it no longer counts.
4. Under the list, **Expected updates** → **Add** a sensor that must report regularly (the freezer's temperature every 30 min): it shows **Late** once it stops, even while its device still answers.

> [!TIP]
> On **Z-Wave network**, point at a node for what Z-Wave JS knows of it: status (asleep battery devices have a dashed ring), security class, data rate, round trip and battery. Point at the controller for its home id, region, SDK, firmware and driver.

> [!NOTE]
> Z-Wave JS UI in MQTT mode, without the Z-Wave integration, works too: turn on its **Home Assistant discovery** and keep its MQTT gateway's API on (the default). The **Z-Wave network** view then reads its nodes over MQTT, whatever its MQTT prefix.

> [!EXAMPLE]
> The garage Zigbee sensor hasn't reported since yesterday. In **Zigbee network**, it shows in red, hanging from the hallway plug it used to talk through: move it closer, or check its battery.

![Zigbee network map](shot:panel-silent-zigbee|760)

## Check your ESPHome nodes

1. Open **Devices → Silent devices → ESPHome**: **ESPHome health** lists what to look at first (a node offline, a Bluetooth proxy without a free slot, a weak signal, an update).
2. Click a node for its board, compile date, API protection and Device Builder configuration; **Follow its logs** opens a debug session on it.
3. In **Security → Add-ons & config**, see the nodes whose API is not encrypted.

> [!TIP]
> Add the `wifi_signal` and `uptime` sensors to a node's YAML to see its signal and how long it has been running.

> [!EXAMPLE]
> The Bluetooth thermometers of the living room drop out. The **Living room proxy** shows 3/3 slots: every connection is taken, add a second proxy nearby.

## Check the security of the instance

1. Open the **Security** tab: refused logins, accounts without 2FA, unused tokens, unprotected add-ons, passwords in clear. In **Accounts**, **Ignore** (the crossed-out eye) leaves out of the 2FA check an administrator that can't have it, such as one used only by a long-lived token; **Stop ignoring** brings it back. There too, the sessions of each account show what is signed in and from where: **Sign out** an old phone, or **Sign out the others** of an account. **Access review**, above them, flags a session used from an address never seen, the entities the voice assistants can control, a new phone and a sign-in an integration asks again; **Revoke…** says what it stops before asking, **It's me** keeps the address.
2. Fix what is red first; **Acknowledge** a banned address you have dealt with (also from the Security card, with ✓), **Allow** an add-on that needs its protection off.
3. A password in clear flagged in a *Backup copy* (Zigbee2MQTT writes one when it migrates its settings): delete that file once checked. One that is not a credential at all: **Ignore** it.
4. Bans are tracked by default: turn off **Track IP bans** in **Settings → Security ⚙** if you don't want them listed or counted.
5. Optional: turn on **Track outbound connections** in **Settings → Security ⚙** to see which hosts each integration contacts.
6. In **Logins**, **Certificates** lists those of `/ssl` and of your external address, with their days left: orange within 30 days (**Certificate warning**), red once expired.

> [!EXAMPLE]
> Your DuckDNS certificate failed to renew: 12 days before it ends, it turns orange in **Logins** and on the Status tab, long before your phone app can no longer connect.

## Get a weekly health report on your phone

1. Open **Settings → Weekly report**.
2. Turn it on, pick the day and the time, and your phone in **Notify actions**.
3. Tick the parts to include: each tile shows what it says now, and the notification on the right follows.
4. Click **Send a preview** to get it now, then **Save**.

![Weekly report settings with the notification preview](shot:config-report|760)

> [!EXAMPLE]
> Every Sunday at 19:00: *🟠 7 updates waiting · 🟢 Last backup this morning · 🟠 3 batteries low · 🟢 Disk full in about 99 days*. Turn on **Skip when everything is fine** to hear only when there is something to do.

The parts **Recurring faults**, **High-impact dependencies**, **Lingering repairs** and **Sentinel recovery** say what keeps failing, what many devices depend on, what is left open for more than a week and how often the Sentinel brings an integration back. Under the settings, **Trend** shows them week after week (8 weeks); the report adds how they moved since last week.

## React to health changes in an automation

1. Open **Settings → Events**: each kind of `system_hub_health` event, how many were sent and held back today, and its limits.
2. Under **New automation**, pick the event (`integration_failed`, `stale`, `recovered`…), type the integrations to watch if you want only some, and where to send it.
3. Read the YAML, then **Create the automation** — or **Copy the YAML** to paste it yourself.

> [!EXAMPLE]
> Your internet box drops ten times in a night: you get one `stale`, then one `flapping`, and every `recovered` — not a notification per drop.

> [!NOTE]
> A maintenance holds every event back. A recovery always passes the limits.

## Know before the disk is full

1. Open **System → Resources** and look at **Disk forecast**, beside the charts: the day the disk would be full at the pace of the last 30 days, and what grows the most.
2. The local backups usually lead: keep fewer, or move them to a network storage. A growing database: see the next task.

> [!EXAMPLE]
> The disk went from 70 % to 80 % in ten days: **Full in about 20 days** shows in orange, and **What grows the most** puts the local backups first at +4 GB a week.

## Find why Home Assistant starts slowly

1. Open **System → Startup**: the last starts, and the integrations the slowest first.
2. An integration flagged **slower than usual** after an update is the one to look at (its issues, its options).
3. Seen it and nothing to fix? **Acknowledge**: no warning until the next start. Too many alerts or too few: set the thresholds in **Settings → Startup ⚙** (1 s and 30 % by default).

> [!EXAMPLE]
> Starts used to take 40 s, the last one took 95 s: **Slower than usual: Tuya**. The Tuya integration took 50 s alone, right after its update.

## Make the database smaller

1. Open **System → Database**: its size, its growth and the devices that write the most.
2. In **Advised configuration**, keep the integrations ticked, then copy the YAML block into `configuration.yaml` and restart.
3. In **Orphaned statistics**, tick the statistics of entities you removed (or that are no longer measured) and **Remove their statistics** — the ones the Energy dashboard uses are flagged.
4. Click **Purge and repack** to reclaim the space now.

## Fix a statistic whose unit changed

1. Open **System → Database → Statistics**: the heaviest statistics first; one marked *unit changed* has **Preview**.
2. Follow the four steps: the range, what changes (the unit is renamed, the values stay as they are: Home Assistant only reports a change it cannot convert), **Download the CSV** (required), then **Apply**.

## Check the Energy dashboard

1. Open **System → Database → Energy**: each source of the Energy dashboard, the problems first — a setting Home Assistant flags, a jump, a gap, a meter reset.
2. Open a source: **Adjust in Statistics** fixes a jump, **Hours as CSV** keeps its data, **Replace this source** shows whether another statistic would fit before you change it in the Energy settings.
3. The column beside gives the **standing load** (what the house draws at night) and the share of each room.

> [!TIP]
> **State storms** lists, live, the entities that change state far too often (60 times a minute by default): a power sensor set to report every second, a template that keeps changing. Slow them down at their source, or exclude them with the advised configuration.

## Check the voice assistants

1. Open **Reliability → Configuration** and scroll to **Voice assistants**: each pipeline with its engines, a missing one flagged, and how many of its last runs failed.
2. Type a sentence in **Test a sentence**, then **Test**: the intent Assist would pick and the entities it would aim at. Nothing is carried out.

> [!EXAMPLE]
> *Turn on the kitchen light* shows `HassTurnOn · name kitchen light` and `light.kitchen`: the light stays as it is.

## Clean up leftover entities and old files

1. Open **Devices → Cleanup**: the entities their integration no longer provides, with what still uses them. Select the **Unavailable** or **Unknown** tile to inspect read-only diagnostics without touching the orphan count.
2. Tick them (or **Select** every match), then **Remove** or **Ignore**. Removed by mistake? **Recycle bin**, at the bottom, keeps them 30 days: **Restore** puts one back with its name, area and labels.
3. For old files (the MCP server's `mcp_backups`…), turn **Purge** on and choose the folders: files older than 30 days go every night.
4. Switch to **Broken references**: the automations, scripts, scenes, dashboards, helpers and groups that still point at something removed — an entity or device, an action, a notification, an area, floor, label or zone, a trigger ID no trigger carries, a helper's source — and the integrations whose options still name a deleted entity, with its place in them (never what the options hold). Each comes with what it was probably renamed to. Below them, **Configuration checks** (**Confirmed**, **Review** and **Incomplete**) spot invalid template syntax, conditions that can never be true, a state compared with a number without `| float`, absent attributes, incompatible targets, a device trigger pointing at another device's entity or a card condition a dashboard does not know — each with where it is (`triggers[0]`). The filters above the list show one kind at a time; **Edit** opens it to fix. A dashboard written in YAML shows `· YAML` after its name: fix it in its file.
   **Fix**, on a gone entity or action, replaces or removes it for you: pick what takes its place, read the diff, tick **Also in the other places using it** if you want, then **Replace**. A copy is kept, nothing is written if the item changed meanwhile, and **Undo** takes it back.
   **Split devices**, at the end, lists what still names the old ID of a device Home Assistant split (one per integration now), with the devices that took over. Actions still work; an event trigger that waits for the old ID does not, and shows in **Configuration checks**.
   **Hide** silences a finding for 1, 7 or 30 days or until it changes, ignores it for good, or excludes it with a rule (a label, a type, a source like `automation.test_*`). **Hidden** lists what is hidden and why, with **Show**, and the rules.
5. Switch to **Leftovers**: dashboard resources whose file is gone or loaded twice (with Repairs confirmation for duplicate pairs), files of `www/` nothing names and custom integrations nothing sets up. Tick the files and **Delete the selection**, or **Remove** / **Ignore** each item: System Hub asks before anything goes.
6. Switch to **Without observed use**: helpers, scripts, scenes and groups nothing is seen to use. *Unused* only when every source was read in full; *To check* says why (a template, an area target, a YAML file, a source not read in full, a recent item). Open a row for **Where we looked**, then **Open** it to remove it from its editor, or **Mark as checked**.
7. Switch to **Inventory**: empty floors and areas, labels on nothing, unused blueprints, customizations of an entity gone, integrations without a device or an entity, and areas without sensor. **Usages** on top shows the empty labels, blueprints and integrations at a glance. **Remove…** appears only for an item nothing names, and asks first; a blueprint removed keeps a copy, restored from **Updates → Before updating**.

> [!EXAMPLE]
> A floor *Attic* created for a test holds no area: *Looked for in 12 YAML files and 3 dashboards · no reference*. **Remove…**, then **Remove**: it is gone, and so is its row.

8. Switch to **Helpers**: helpers and groups whose source or member is gone, or whose window or margin can't work. **Replace the source…** checks the new one and shows the change first; **Drop the members gone** cleans a group.
9. Switch to **Dashboards**: each resource with the cards that use it (**Remove…** one no card uses), the pictures a dashboard names that are missing, the files `www/` serves to anyone, and **Restore** for a dashboard repair.
10. In **Reliability → Automations**, **Not run for 60 days** lists the automations that may no longer be useful: **Turn off** or **Ignore** them.

## See the house and what depends on a device

1. Open **Devices → House**: the floors, the rooms and their devices. A dashed mark with a cross is unreachable, a dashed grey one unreachable but ignored (its integration ignored in the Cleanup or Sentinel settings), a dot is a low battery, a double ring is a hub.
2. Pick a room, or its **+3**, to see all its devices with their state. Pick a floor's name to see its rooms in large, or **List** to see only what needs a look.
3. Pick a device: its sheet says what is wrong, lists its entities with their state, how it connects, what uses it and, for a hub, **Potential impact** with **Show branch** to isolate that gateway and its descendants across rooms.
   **Troubleshoot** checks that device alone: **Ping** for Matter, Z-Wave and Zigbee, otherwise **Reach** (a connection to its own address on the local network, when it has one) and **Refresh**. **Interview again**, **Re-interview**, **Reconfigure** (Zigbee) or **Reload the integration** go deeper, asked for first; a reload that would also restart other devices is not offered. The last outcomes stay under the buttons.
4. The devices with no area fit on one line under the plan: **Put away** lists them, each with the room to put it in.
5. Open **Inventory** to browse the sortable full-house table (devices, channels, YAML entities and server IP), customize Display or Printout columns, toggle IP/MAC blur, export CSV or print A4 PDF, and attach notes, photos, files, links, or AI-found manuals to any device.
6. Open **Connections** to switch between a room map and a list of gateways, Matter transports, Thread neighbors, UniFi / Omada access points and switch ports, and Freebox LAN clients, choose an outage window and jump straight to a device's Sentinel rule. Read the Zigbee routes, then look at **Single points of failure**: a relay listed there is the only path of some devices; open it to see which, and which would switch elsewhere.
7. Open **Dependencies** to search any entity, device, area, automation or integration, check **Sources** and **Used by** (including dependencies declared by custom Python integrations as blocking, degraded or fallback), preview an **Entity ID change** or **Disablement or removal** (distinguishing missing IDs from disabled, unloaded, unavailable or unknown ones), or **Compare** shared sources and select an intermediate under **Avoid** to test alternative paths. Dashboards written in YAML count too, and an entity named in a template helper shows under **Possible references**: the template is read, never run.

> [!EXAMPLE]
> Before renaming `sensor.room_temperature`, **Dependencies** lists the thermostat helper that reads it under **Used by**, a card of the YAML *Wall · YAML* dashboard, and a template helper under **Possible references** to check by hand.

> [!EXAMPLE]
> The living room lamp no longer answers. **House** shows it dashed, and picking it shows it connects through the *Hallway plug* — which also carries three other devices. The plug is the one to check.

> [!EXAMPLE]
> A Zigbee plug is unavailable. **Ping** under **Troubleshoot** asks the plug itself; *no answer* means it is really off the network. Once it answers again, **Reconfigure** sets up its reporting again, so its power readings come back. No reload is offered: it would restart the whole Zigbee network.

![House tab](shot:panel-house|760)

![All the devices of a room](shot:panel-house-room|760)

![A device's sheet](shot:panel-house-device|560)

## Find the automations that fail

1. Open **Reliability → Automations**: **Failed automations** lists the automations whose last runs failed, with the error, the failed step and the failures in a row; **Trace** and **Edit** open them.
2. **Unavailable linked entities** lists the entities an automation, a script or a scene uses that have been unavailable for 15 minutes, with what uses them.
3. Fixed? **Clear** forgets a failure; it comes back only if the automation fails again.
4. An entity that is expected to be unavailable, such as a phone's next alarm when none is set? **Ignore** moves it to **Linked entities ignored**, where it no longer counts; **Stop ignoring** takes it back.
5. A device that is often slow, or off on purpose? In the module's settings, ask for more **Failures in a row**, ignore its error text, or tie it to a **Conditional label** (watched only while someone is home, say).

> [!EXAMPLE]
> *Garage door closes at night* fails at `action/1`: *Entity cover.garage_door is unavailable*. **Unavailable linked entities** shows the garage door, unavailable since 22:10 and used by two automations — the door's module lost its Wi-Fi.

> [!TIP]
> Turn on **Repairs issue per failed automation** to get one repair in **Settings → Repairs** for each, gone once it runs fine again. Each change also fires an event (`system_hub_automation_failed`, `…_recovered`) shown in the logbook.

## Find out why an automation did not run

1. Open **Reliability → Automations**, then **Why didn't it run?**: pick the automation and the period, **Explain**. The **Timeline** shows its runs, when it was turned off or on, and each change of its trigger entity that started nothing, with why (*The automation was off*, *A run was going on*).
2. It counts the runs by how they ended and names the condition that stopped them, with what it read.
3. **Dry run** shows what an automation or a script would do right now, without running anything. To see which way it would go, give a trigger ID (**trigger.id**) and states to pretend (**entity_id = state**, such as `light.hall=on, person.alex=home`): the *choose* and *if* branches followed are named, and a condition that cannot be told is *Unknown*. A false condition among the actions ends the list there, as it would end the run.
4. **Code audit** lists what is written in a way that silently does nothing; **Edit** opens it.
5. **Opposing commands** appears when two automations sent opposite commands to the same entity within five seconds (one turns a light on, the other off), with **×3** when it happened three times. Click an automation to edit it, then **Dealt with**: the line comes back only if it happens again. Meant to be? **This is normal** stops reporting these two automations on this entity. It is a clue, not a fault; the list is empty after a restart.

> [!EXAMPLE]
> *Hall at night* never turns the light on: **Explain** shows 4 runs *Stopped by a condition* — `sun.sun` read `below_horizon`, wanted `above_horizon`. The condition was the wrong way round.

> [!EXAMPLE]
> You renamed `light.salon` to `light.salon_ceiling`: *Living room at sunset* still turns on `light.salon` and silently does nothing. Broken references shows it, with *renamed light.salon_ceiling?*. **Fix** → **Replace** writes `light.salon_ceiling` in its place and reloads the automation.

> [!TIP]
> Test automations you keep on purpose? Give them a *Testing* label, then **Hide** → **Label · Testing** on one of their findings: none of them shows again. **Settings → Notifications** tells you when a new finding appears or an old one comes back.

> [!EXAMPLE]
> You uninstalled a card from the Marketplace but its resource stayed: every dashboard logs an error. Leftovers lists `/hacsfiles/old-card/old-card.js` as *Missing* — **Remove the resource** and the error is gone.

> [!EXAMPLE]
> You replaced your old phone: *Leak alert* still sends `notify.mobile_app_pixel_6`. Broken references reads *Unknown notification · did you mean notify.mobile_app_pixel_9?*.

## Change Home Assistant from an automation

System Hub adds actions that change Home Assistant itself: areas, floors, labels, categories, entities and devices; integrations, users and their sessions; dashboards and their resources; the time zone, log levels, retained MQTT messages, statistics, files and local media, preview features and the preferred Assist assistant; Repairs issues of your own, the runs of automations, the logbook, the notifications and the system log; Z-Wave routes and interviews, and release notes. Find them in **Developer tools → Actions** (they start with *System Hub:*), or in an automation's **Add action**.

1. Pick the action, for instance **Add labels**.
2. Fill in what it changes; a field left out is not touched.
3. Some actions answer, like **Create a label** (its ID) or **Search entities**: tick **Response** in the developer tools, or use `response_variable` in an automation.

> [!EXAMPLE]
> Every December, an automation runs **Add labels** with the *Christmas* label on the garden's lights, then **Expose entities to assistants** so Assist can turn them on by voice. In January, **Remove labels** takes it off.

> [!EXAMPLE]
> When a guest leaves, an automation runs **Sign users out** on their account; each night **List local media** finds the doorbell snapshots older than a week, and **Delete local media** removes them.

> [!EXAMPLE]
> When the water softener runs low on salt, an automation runs **Raise a repair issue** with the title *Add salt*: it waits in **Settings → Repairs** until **Remove repair issues** takes it away once refilled.

> [!WARNING]
> Files and media are only reached in the folders Home Assistant may use (`www/` and the media folders, plus your `allowlist_external_dirs`). A deletion can't be undone.

> [!NOTE]
> Only administrators can run these actions; automations and scripts can. The full list is in the [README](https://github.com/juju35/ha-system-hub#administration-actions).

## Update device firmware

1. Open **Devices → Silent devices → Firmware**: first the coordinators and border routers (a radio stick and the coordinator running on it are one tile), then every device with a new firmware.
2. Click **Update all**: one device at a time, each install waited for before the next (Zigbee2MQTT's included), battery ones last, so the network is never flooded.

> [!EXAMPLE]
> Six Zigbee plugs and two remotes have a new firmware: **Update all (8)** updates the plugs one after the other, then the remotes, with *Installing 2 of 8: Hallway plug* shown meanwhile.

Below, **Firmware of every device** lists all the devices of your networks with their firmware version, even those with nothing to install. Filter it by network. Each one says where it stands: *Update available*, *Up to date*, *No OTA update*, or *Not checked* — its integration knows of no newer firmware for it.

> [!EXAMPLE]
> Your ZHA bulbs all show *Not checked*: ZHA has no firmware to compare them with. Add an OTA provider (or images in `otau_directory`) and they show *Up to date* or *Update available*.

> [!TIP]
> *Not checked* depends on the Zigbee integration, named on each device: on ZHA, add an OTA provider; on Zigbee2MQTT, check from its OTA page or set `ota: update_check_interval`; on deCONZ, update from Phoscon. See [Silent devices](https://github.com/juju35/ha-system-hub#silent-devices) in the README.

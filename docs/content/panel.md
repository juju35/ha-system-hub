---
title: The panel
order: 4
icon: mdiViewDashboardOutline
subtitle: A tour of the System Hub page in the sidebar.
---

> [!SUMMARY]
> Open **Status** first: the score and what to fix, the most urgent first. Each **View** button takes you to the right tab.

## The header

Each tab opens on a picture of its own that follows its status: the name and its status on the left, a few objects on the right. The wall takes the colour of the group: blue for System, red for Security, amber for Reliability, mint for Maintenance, green for Devices. On Status, you see your house, the score and one tile per group, and the weather follows it — sunny when all is well, a storm when something needs action. On a phone, the picture shows with **Settings** → **Display** → **Header on phones** → **Tall**.

> [!EXAMPLE]
> On the Batteries tab, two of the five batteries blink with their level: those are the ones to replace. Once they are, all five are green.

## Status: start here

The score starts at 100 and loses **15** per area needing action, **5** per area to watch and **1** per area with something to know. Three things cap it at **60** whatever else passes: a failed backup, a disk nearly full and passwords written in clear — a red band names them, with the score you would have without them. Under **To handle first**, every area that is not fine is listed with the points you win by fixing it (*+15 pts*), the biggest gain first, each with **View** to open its tab. Beside them, **Last 24 hours** lists what System Hub did — the Sentinel's reloads, the automatic backup, the night's purge — and **In progress** what runs now, such as a debug session; a **Suggestion** points at the device that fills the database the most. A single integration the Sentinel gave up on gets **Try again** right on its row. Under them, each group has its card with its score (*90/100*) as a bar in the group's colour, and a line per area. The same count shows as a badge on the sidebar entry — green, amber or red.

> [!EXAMPLE]
> One area needs action and two are to watch: your score is 100 − 15 − 5 − 5 = **75**, and the sidebar badge shows 3. The area that needs action reads *+15 pts*: fix it and the score goes back up to 90.

> [!EXAMPLE]
> Your last backup failed: the score shows **60**, even if it would be 90 otherwise. The backups area reads *+30 pts* — fix the backup and the cap goes with it.

![Status tab score card](shot:status-score|640)

## Maintenance mode

Before works or a migration, click **Maintenance mode** on the Status tab, give a reason and a duration: System Hub's notifications, the Sentinel's reloads and the night's purge pause (a refused login from the Internet is still notified). To pause some automations too, pick their labels or areas in the form: only those on now are turned off, and at the end only those still off come back on. A purple band shows it on every tab, with the time left, how many automations are paused, **+1 h** and **End**; a timed one ends by itself, **No end** lasts until you click **End**. A container still down when it ends is notified then.

> [!EXAMPLE]
> You move your Zigbee stick to a new coordinator: start a 2-hour maintenance. Devices drop and come back without a single notification, and the Sentinel doesn't reload ZHA under your feet.

![Maintenance mode band](shot:panel-maintenance|760)

## Five groups of tabs

**System**, **Security**, **Reliability**, **Maintenance** and **Devices**, with their modules as sub-tabs, the pills under the tabs. A group's tab carries a badge when one of its modules needs a look. The tab is in the address bar, so you can bookmark it.

Four tabs are always there, with nothing to turn on: **System → Host health** when the Supervisor runs, **Reliability → Outages**, **Reliability → Configuration** and **Devices → House**.

## Devices → House: the home at a glance

The plan draws your house cut open, each room with its furniture, its name, its first problem and a mark for each device: a dashed mark with a cross is unreachable, a dot is a low battery, a double ring is a hub, a dashed grey mark is unreachable but ignored in System Hub's settings. A room in trouble has a red or orange frame, and a room is lit when one of its lights is on. **Pick a room** (or its **+3**) to see all its devices with their state, in a window drawn as that room. Pick a floor's name to see its rooms in large, or **List** to see only what needs a look. The devices with no room fit on one line under the plan, with **Put away**.

Pick a device: its sheet says what is wrong in words, lists its entities with their state, how it connects, its **Last 7 days** (disconnects, a bar per day, the devices that went offline with it), what uses it and, for a hub, **Potential impact** with **Show branch** to isolate that gateway and its descendants across rooms (**Show all** returns). **Troubleshoot** in the sheet checks that device alone — **Ping** for Matter, Z-Wave and Zigbee, **Reach** (its own address on the local network) and **Refresh** otherwise — and, asked for first, interviews it again, reconfigures a Zigbee device or reloads its integration when nothing else depends on that integration; the last outcomes stay listed.

Switch to **Inventory** for a sortable, searchable hardware table across the house (IP, MAC, BLE MAC, scanner/IP, signal, temperature, firmware, battery, internet/BLE switches, expandable multi-channel sub-rows, device-less `modbus`/`knx` YAML entities, and Server IP), with an in-place **Edit columns** editor (separate **Display** and **Printout** presets, drag/drop reordering, resize grips, and JSON import/export), privacy blur for IP/MAC addresses, **Export CSV**, and **Print / PDF**. Pick any row's note, photo gallery, manual IP, or documents button (or open them from the device's sheet) to store per-device maintenance notes, resized device photos, uploaded manuals/files, web links, locally archived PDFs, or optional AI-assisted manual and product-photo lookup. Switch to **Connections** to explore gateways, Matter transports, Thread neighbors, UniFi / Omada access points and switch ports, and active Freebox LAN clients on a room map or list, with an outage window and a direct link to Sentinel. Once the Zigbee routes are read, **Single points of failure** below lists the relays some devices can't do without, proven by the neighbor tables; open one to see, read only, what its loss would do. Switch to **Dependencies** to search any entity, device, area, automation or integration, trace **Sources** and **Used by** (including dependencies declared by custom Python integrations), preview an **Entity ID change** or **Disablement or removal**, or **Compare** shared sources and alternative paths.

> [!EXAMPLE]
> The living-room lamp is dashed with a cross. Its dialog reads *None of its 2 entities answers, since 14/12 18:02* and shows it connects through the *Hallway plug*: that is the one to check.

> [!TIP]
> You live in a flat, or by the sea? Choose the house in **Settings** → **Display** → **House style**: juju35 house (the default), Country house, Modern house, Apartment, Chalet, Seaside house or Mobile home. On a computer, the apartment building is drawn without the floors of its neighbours when the whole of it does not fit in the height of the window. An attic is drawn under the roof in the juju35 house, the country house and the chalet, and as a room over every floor in the others, whatever its floor.
>
> A room drawn as the wrong one? Under it, **Rooms and illustrations** lists your rooms floor by floor. Pick the drawing of a room, choose another one, **Apply**, then **Save**. On its line, **House**, **Basement** and **Outdoors** say where the room is, on the grass under the house for the last one. Only the places such a room can have are there: a bedroom goes in the basement, a garage anywhere; a living room or a garden has no choice to make. Drag a room by the handle on its left to put it elsewhere on its floor (Escape puts it back), or use the arrows: up is one place to the left. The eye leaves it out of the house: its devices stay in the list.

> [!EXAMPLE]
> The car in the garage can be yours. In **Rooms and illustrations**, under the line of the garage, pick **Change**, search your model, choose its paint, then **Save**. **Default** gives the green car back. The drawing comes from the internet, only once a car is chosen.

![Rooms and illustrations](shot:panel-settings-rooms|760)

![Pick an illustration](shot:panel-settings-room-picker|760)

![House tab](shot:panel-house|760)

![All the devices of a room](shot:panel-house-room|760)

![A device's sheet](shot:panel-house-device|560)

![House connections](shot:panel-house-connections|760)

![House dependencies](shot:panel-house-dependencies|760)

![Compare dependencies in House](shot:panel-house-comparison|760)

## Each module's settings, beside its tab

The Sentinel, Logs, Containers, Database, Startup and Backups tabs show what their module is set to in the column on the right. **Edit** opens its settings, **YAML** the YAML tab.

## Settings: one place for everything

The last tab, after YAML. Six sub-tabs, each made of cards like House Rules' settings. **Modules** opens with **Configuration file** — `system_hub.yaml`, when it last changed, **Reload** — then turn modules on or off, drag them to order the tabs (the first opens by default), and open any module's settings with its **⚙**. **Notifications**: where each module sends its notifications, each with its **⚙**, then **Quiet hours** (the alerts for your phone held during a window and sent as one message at its end), then the **Alert channels**: each kind of alert on or off as a persistent notification and on your phone. **Plugs**: the smart plugs you switch off on purpose and the devices on each. **Weekly report**: the report's settings with a preview of its notification, and the 8-week trend under them. **Events**: the health events your automations can use, and a new automation made from one. **Display**: hide the top bar, choose the style of the house drawn in Devices → House, pick the shortcuts and the restart buttons.

![Settings tab](shot:panel-settings|760)

## YAML: every setting in one document

The **YAML** tab, just before Settings, with its band (valid or not, lines changed, **Check**, **Apply**), one line with **Copy**, **Export** and **Import**, and beside the editor its **Plan** (a click on a key goes to it) and **Before applying**, holds every option of System Hub as one YAML document. **Check** shows what is wrong, with the path of the line, or what it changes; **Apply** saves it and System Hub reloads. Secrets read `<hidden>` and stay as saved. **Export** downloads `system_hub.yaml`, **Import** loads a file and checks it.

System Hub also keeps that document as **`system_hub.yaml`** in the configuration folder, next to `configuration.yaml`. The YAML tab then shows that file, comments and `!secret` included. Edit it with any editor: it is applied within seconds. What you save in the panel is written back to it, comments kept, the previous version saved as `system_hub.yaml.bak`. Secret values are never written to it.

> [!TIP]
> A mistake in the file changes nothing: the settings in use stay, and a repair in **Settings → Repairs** says what is wrong until you fix it.

> [!EXAMPLE]
> You want the Sentinel to wait longer and the battery threshold higher: open **YAML**, change `grace_minutes` and `threshold`, **Check** lists the two changes, **Apply** saves them and System Hub reloads.

![YAML tab](shot:panel-yaml|760)

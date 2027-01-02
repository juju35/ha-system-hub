# Changelog

## 5.25.0 - 2027-01-02

### Features
- **Batteries**: a *Source to check* filter, with its count, lists the grouped batteries with a sensor unavailable while another one still answers, and their line names that sensor; the low batteries sensor has them in `source_to_check` and `source_to_check_batteries` (#408)
- **Updates**: a short note of your own on a Marketplace repository, written on its update and shown there before installing, kept from one version to the next (#409)
- **Updates**: the date of the last successful check of the Marketplace is kept apart from the last attempt, and both are shown when the last check failed; in the diagnostics too (#409)

### Fixes
- **Logs**: the errors tile is in the singular when only one error is frequent, in every language (#400)

## 5.24.0 - 2027-01-01

### Features
- **Cleanup**: *Split devices* lists the automations and scripts that still name the old ID of a device Home Assistant split, with the devices that took over; an event trigger that waits for such an ID, and so never runs again, is a confirmed configuration check (#417)
- **Batteries**: a group of sensors can count its lowest recent reading instead of the most recent one, for the alert too, and its line tells when one of its sources is unavailable (#408)
- **System Monitor card**: the health of a disk under its name, with `life_left`, `temperature` and `problem` in `entities`; the system disk takes the Supervisor's disk wear by default (#414)

### Fixes
- **Cleanup**: a device trigger, condition or action that names the old ID of a split device is no longer reported as *Entity of another device*: it still works (#417)
- **Sentinel**: a device to power cycle whose connectivity sensor turns *off* instead of *unavailable* (a ping, a network switch over SNMP) is now detected; its rule never ran before, and its messages say that it had not answered
- **Panel**: a tab opens at its top, no longer where the tab left was scrolled to

### Performance
- **Panel**: a panel left no longer stays in the browser's memory with its whole page (one more at each visit until the page was reloaded)
- **Panel**: the progress of an update writes only its own line again, no longer the whole Updates tab at each percent; the same for each key typed in a search or a filter
- **Panel**: drawn once per read instead of twice, and a read costs the server less with thousands of entities

## 5.23.0 - 2027-01-01

### Features
- **`animations: false`**: stops everything that moves in one card, its animations and its transitions, and keeps its states and its buttons. In YAML and in the visual editor, for every card. Nothing changes without it, and the reduced motion setting of the system still stops them everywhere.

## 5.22.0 - 2027-01-01

### Features
- **Automations**: *Opposing commands* lists the opposite commands two automations sent to the same entity within five seconds (on / off, open / close, lock / unlock), with a link to edit each automation. *Dealt with* takes one off the list until it happens again; *This is normal* never reports it again for these two automations
- **Automations**: *Dry run* follows the *choose* and *if* branches, from a trigger ID and states to pretend; a condition that cannot be told is *Unknown*

### Fixes
- **Automations**: *Dry run* tests the conditions written as a template, and ignores the ones turned off, as Home Assistant does
- **Automations**: *Dry run* stops at a false condition among the actions

## 5.21.0 - 2027-01-01

### Features
- **Batteries**: the sensors of one battery read by several integrations can be grouped (**Settings → Batteries → Same battery, several sensors**): one line, counted once everywhere, with its most recent reading, its sources on a click and *Sources disagree* from 15 points apart (#408)
- **Updates**: *Versions not running yet* tells the version available, installed and loaded of an integration waiting for a restart and of a card this page still runs at its previous version (#409)

### Fixes
- **Sentinel**: an integration, or a device to power cycle, whose entities are all unavailable but its buttons is now detected (Home Connect keeps them at *unknown* while the connection is lost); a button no longer counts as a recovery either (#407)

## 5.20.2 - 2026-12-30

### Fixes
- **Database**: Home Assistant no longer crashes (*signal 11*) when it stops while System Hub reads a SQLite database; with MariaDB / MySQL and PostgreSQL, the stop no longer waits up to 10 seconds for that read. It is now cancelled as soon as the stop begins (#403)

## 5.20.1 - 2026-12-30

### Performance
- The JavaScript files of the release are minified: they are about a quarter smaller, so dashboards download and read them faster. Nothing else changes.

## 5.20.0 - 2026-12-30

### Features
- **Batteries**: the *Next replacement* sensor says what its date is, in its `reason` attribute: a `forecast`, or since when a battery is `low` or `unavailable` (#399)

### Fixes
- **Batteries**: a replacement forecast worked out in the first hours of the day is no longer dated the day before (#399)
- **Status, Logs, Security**: a count of one is in the singular (*1 error*, *1 add-on not protected*), in every language (#400)
- **Status**: the errors counted are called what they are, the *frequent errors* of the last 24 h, and the **Logs** tab says how many of its errors are frequent; with a level chosen, it says that the list alone is filtered (#400)

### Performance
- **Sidebar icon**: a user without the System Hub item in the sidebar (not an administrator, item hidden) no longer has a search that never ended, one more each time Home Assistant came back to the front
- **Sidebar badge**: the panel's code is read in the background only when the sidebar shows the item and the status was not read in the last 5 minutes, once the page is idle
- **Git Sync card**: its status pill is measured only when the card is drawn again

## 5.19.0 - 2026-12-30

### Features
- **Cleanup → Broken references**: the integrations whose options, nested ones included, still name a deleted entity, with its place in the options. Only a deletion Home Assistant remembers is listed, so an ID that never existed is not. Read only: what the options hold is never shown.

### Fixes
- **Cleanup → Dashboards**: a resource that brings several cards is no longer said to be unused when only its mini-card is on a dashboard (`alarm-card.js` with `alarm-mini-card`, `ent-one-card.js` with `ent-one-mini-card`). The cards are now read from the file itself, the files integrations serve included; a resource whose file cannot be read is *to check*, never *unused*.
- **Cleanup**: on a phone, what a broken reference says (its likely new name, its place in the options) is shown whole, no longer cut off.
- The focus of the keyboard stays on the row it is on, and no longer goes to the first one when a list is drawn again.

### Performance
- **Panel**: a row added to a list or gone from it no longer has the other rows drawn again when the count changes too.

## 5.18.2 - 2026-12-29

### Performance
- The panel opens faster the first time after an update, away from home above all: Home Assistant now sends its files compressed, 325 KB instead of 1.4 MB
- The drawings of **Devices → House** are in a file of their own, loaded when the house, or the settings of its rooms, is first shown
- The panel only writes again what changed since its last read, every ten seconds: the picture of the banner no longer starts over, and a "5 minutes ago" that moves on no longer redraws the whole tab

### Fixes
- The focus of the keyboard on a tab and the text being selected are no longer lost at each refresh
- A list open in a form (Settings, an exclusion of the silent devices) is no longer closed once a minute, when the data of another tab is read again

## 5.18.1 - 2026-12-29

### Fixes
- **Devices → Zigbee network**, Zigbee2MQTT: a network that takes more than two minutes to scan, with routers switched off for instance, is no longer said not to have answered. Its map is waited for up to 15 minutes while its bridge says it is online, and the error comes at once when it says it is offline (#389).

## 5.18.0 - 2026-12-29

### Features
- **Devices → House**: a new picture for a room that is a kitchen, a dining room and a living room in one, with its fridge, its oven and its hob, a table and a sofa. A room named *Open space*, *Pièce de vie*, *Wohnküche* or *Kitchen and living* gets it by itself; for the others, it is in the choice of illustrations.

## 5.17.1 - 2026-12-29

### Fixes
- **Devices → House**: the apartment building loses the floors of its neighbours as soon as the bottom of the house would be out of the screen, measured on the page and again when the window changes. It went by a fixed height of window, so it stayed whole on screens where it did not fit.

## 5.17.0 - 2026-12-29

### Features
- **Devices → House**: the apartment building fits the screen: on a computer too low for the whole of it, it is drawn without the floors of its neighbours. The rooms keep their size, and the floors are back in a taller window.

## 5.16.0 - 2026-12-28

### Features
- **House plan**: the car in a garage can be yours, one of the 456 cars of the catalogue, in a factory paint or any other colour (**Settings** → **Rooms and illustrations**, under the garage). The drawing is loaded from jsDelivr only when a car is chosen; without a choice nothing changes.

## 5.15.2 - 2026-12-27

### Fixes
- **Cards**: a new state updates what the cards show in place, instead of rewriting them whole: the icons, the animations, the scroll of the lists and the focus stay as they are.
- **Cards**: with the classic header (`illustration: false`), a page scrolled to its end no longer moves up when a card places its status pill again.
- **Updates**, **Watchdog**, **Cleanup** and **Batteries** cards: the header follows the dark theme at once, no longer at the next update of the card.

## 5.15.1 - 2026-12-27

### Fixes
- **House plan**: the car of the garage is a new, more detailed green one.
- **Updates**: every juju35 card shows the icon of its repository, read from jsDelivr by the browser; the recent ones had the generic dashboard icon. Without Internet access, the generic icon stays.

## 5.15.0 - 2026-12-27

### Features
- **Updates**: once **Update all** reaches 100 %, System Hub offers to restart Home Assistant if at least one integration was updated, after checking the configuration. Put off, or after a single update, a **Restart needed** card at the top of the tab names the integrations waiting, until the restart.

### Fixes
- **Restart**, **Reload** and **Reboot** dialogs: the keyboard focus stays on **Cancel** once the configuration is checked and when the panel refreshes.
- **Cleanup**: a YAML dashboard whose file is dated in the future (a clock that was ahead) is no longer read over and over until that date.

## 5.14.0 - 2026-12-27

### Features
- **Rooms and illustrations**: **House**, **Basement** or **Outdoors**, chosen on the line of each room. Only the places such a room can have are offered: a living room stays in the house, a garden outside, a garage goes anywhere; a choice made before that is not one of them is ignored. The rooms left out are at the end of the list. A room drawn as a garden, a pool, a terrace or a house front goes outside by itself; a balcony or a conservatory is part of the house. A room on no floor could not be brought into the house, nor one on a floor sent outside. What is outdoors is drawn on the grass under the house.
- **Rooms and illustrations**: drag a room by its handle to put it elsewhere on its floor; the arrows are still there.

### Fixes
- **House**: the car of the garage is drawn anew, with real proportions, wheel arches and its cable plugged in the nose.

## 5.13.2 - 2026-12-27

### Fixes
- **House**: the bedroom has its double bed, with a table and a lamp on each side; it was drawn as a child's room. The child's room gets the bed with the bear, and its shelf of toys and its wardrobe where there is space.

## 5.13.1 - 2026-12-27

### Performance
- The page is no longer drawn again when an update changes nothing it shows, such as a sensor's last decimals.

## 5.13.0 - 2026-12-26

### Features
- **House**: every room is drawn anew, day and night, and 17 more rooms have a drawing of their own: lounge, dining room, games room, home cinema, gym, baby's, teenager's and guest rooms, laundry room, corridor, workshop, attic, house front, garden, pool, balcony and conservatory.
- **House style**: a new house, the **juju35 house**, with its attic open under the roof. It is now the default; pick **Country house** in **Settings** → **Display** to get the previous one back. **Cabin** is now called **Mobile home**.
- **Attic**: the area of an attic is drawn under the roof of the juju35 house, the country house and the chalet, with its label and its state, and as a room over every floor in the other houses, whatever its floor in Home Assistant.
- **Settings → Display → Rooms and illustrations**: the drawing of each room, floor by floor, with how it was recognised, and a window to pick another one (`house_rooms` in YAML). A room neither its name nor its icon tells is drawn as a living room until you pick.
- **Basement, order, rooms left out**: for each room, whether it is drawn **in the basement**, its place on its floor with the arrows, and whether it is in the house at all (`house_basement`, `house_order` and `house_hidden` in YAML). A cellar on no floor in Home Assistant is drawn under the ground by itself.

## 5.12.3 - 2026-12-26

### Fixes
- **Backups**: the question asked before backups are deleted comes into view again, with the focus on **Cancel**. Since 5.12.2 it could stay above the part of the list on screen.
- **Panel**: the device picked, the way back in the dependencies, and the tabs and groups moved with the keyboard come into view, or get the focus, once they are drawn.
- **Cleanup**: a search in the folder picker shows its results from the first one.

## 5.12.2 - 2026-12-26

### Fixes
- **Panel**: the page no longer goes back to its top when it refreshes, every ten seconds, on a network map (Silent devices) or on the map of the house. The panel measured its cards before their content was back.
- **Panel**: the details of a device, the repair dialog, the folder picker and the inventory stay where they were scrolled to when the panel refreshes, and the focused button or field keeps the focus.

## 5.12.1 - 2026-12-26

### Fixes
- **Updates**: the start of the release notes and the **breaking change** flag of an update are back with Home Assistant 2026.12, which gives the notes in a new format.
- **Updates**: a breaking change is found anywhere in the release notes, no longer in their first lines only. "Breaking changes: none", or a fix of something breaking the layout, is no longer flagged.
- **Updates**: release notes that could not be read (connection lost, GitHub not answering) are asked for again later, without reloading the page.
- **Updates**: what Home Assistant 2026.12 says about an update beside its notes, such as not to interrupt it, is shown on its card.
- **Updates**: an update of a repository whose last install still waits for a restart shows its release notes too. Home Assistant gives none until it restarts: System Hub reads them from the releases of the Marketplace, and says so when it can't.

## 5.12.0 - 2026-12-26

### Features
- **Security → Accounts**: **Ignore** on an administrator without 2FA, for an account that can't have it (used by a long-lived token only, or never signed in to). It is no longer counted (tab, Status, card) and stays in the list as **2FA ignored**, with **Stop ignoring**, which stays once the account has 2FA. **Accounts without 2FA ignored** in the Security settings keeps the list (#368).

## 5.11.1 - 2026-12-25

### Features
- **Cards**: a round button at the top right of the header opens the panel on the tab of the module (Status, Resources, Security, Sentinel, Automations, Updates, Versioning, Batteries, Cleanup). Only the administrators see it, like the panel.

### Fixes
- **House**: the tab opens again with a device whose identifiers have more than two elements (ECHONET Lite) (#361). The troubleshooting of a Zigbee (ZHA) device accepts them too.
- **Cleanup**: a device whose identifiers mix text and numbers can be kept in the recycle bin.
- **Cards**: a `system-hub-card` whose module is turned off is freed from the browser's memory once it has left the page, as is its visual editor.

## 5.11.0 - 2026-12-25

### Features
- **Backups**: with a backup source other than Home Assistant, **Backups followed** has a line per source (Home Assistant, Proxmox VE) with its last backup, its age and whether it is up to date, too old, failed or unavailable. A click opens its sensor (#356).
- **Backups**: new source **Both, each followed**: a problem on either one shows, where **Both, one is enough** (the former **Both**, unchanged) needs a single good backup (#356).

### Fixes
- **Backups**: the **Backup status** sensor of the Proxmox VE integrations is on when the backup failed: chosen as the status of the VM backup, it was read the other way round, a failure shown as a success. A sensor of the Problem class is now read as such.
- **Backups**: without a status chosen, the last run of Proxmox VE counted as a success even when it failed: the status its integration has beside the date is now used.
- **Backups**, **weekly report**, **System Monitor cards**: Proxmox VE sensors that are unavailable are a problem, named as such, instead of a backup too old, failed or missing; they don't cap the score of the Status.
- **Backups**, **Status**: a failed VM backup is no longer told as a failed attempt of Home Assistant in the last 30 days and the timeline, which tells the VM's backups under their own name.
- **Backups**, **Status**: no backup at all is red, as in the weekly report and the cards, instead of orange.

## 5.10.0 - 2026-12-24

### Features
- **Automations**: **Ignore** on each unavailable linked entity, for one that is expected to be unavailable (a phone's next alarm). It is no longer counted (tab, Status, sensor, card, Repairs issues, events) and stays in **Linked entities ignored**, with **Stop ignoring** (#357).
- **Host health**: **Always ignore** on a Supervisor issue, beside **Dismiss**, for one that is raised again each time. It is no longer counted in the state of the host and stays in **Ignored issues**, with **Stop ignoring** (#355).
- **System Monitor card**: the `system_hub` shortcut opens System Hub from the buttons of `show_actions` (#353).

## 5.9.1 - 2026-12-24

### Fixes
- **Panel**: the illustrated header follows a switch between the light and dark modes at once, a form being filled in included.

## 5.9.0 - 2026-12-24

### Features
- **Silent devices → ESPHome**: a view of the ESPHome nodes. **ESPHome health** lists what to look at first: nodes offline, Bluetooth proxies without a free slot, weak signals, firmware updates, nodes without a Device Builder configuration, Device Builder that can't be reached. Under it, every node with its state, role, version, signal and running time; a click unfolds its details, with **Follow its logs** and **Device**.
- **Security → Add-ons & config**: the ESPHome nodes whose API is not encrypted, or still uses a password. Shown only: not counted in the Status.

### Fixes
- **Silent devices**, **House**: a connected ESPHome device is no longer silent or unreachable because one of its own connectivity sensors is off (a router or a server it watches).
- **Silent devices**, **House**: the signal of an ESPHome device is its Wi-Fi's, no longer the one it measures of another device (a beacon).
- **Panel**: with the keyboard, the focus stays on the filter or the node chosen when the tab refreshes.
- **Silent devices**: an ESPHome device in deep sleep is silent only beyond **Silent after**, no longer as soon as its entities are unavailable.

## 5.8.0 - 2026-12-24

### Features
- **Backups**: the list shows which backups Home Assistant's retention never deletes, and why each is still there: **Replaced** (all it holds is in the latest automatic backup), **Add-on uninstalled**, **Unique content**, **Not replaced yet** or **Another Home Assistant**. Tick the ones to delete: the space freed is shown, and the confirmation names what no other backup holds. When the installed add-ons can't be read, it names the ones to check. The last good copy can't be deleted, and nothing is deleted by itself.

### Fixes
- **Backups**: a backup made by another Home Assistant that shares a location (a NAS, say) is no longer taken for the last backup or the last good copy.
- **Lists with tick boxes**: with the keyboard, the focus stays on the box just ticked instead of going back to the first one.
- **Backups**: a backup still running is no longer shown as failed in the **Status**, **Backups** and **System** tabs: Status says **Backing up…** until it ends.
- **Backups**: with the recorder's database in the MariaDB add-on (or another add-on, reached by its name or by its address), a backup that holds this add-on is complete: only Home Assistant's own database file counted, so the **Last good copy** was an old backup, or none. With a database on another server, which no backup of Home Assistant can hold, the configuration is enough. **Host health** checks the same.

## 5.7.2 - 2026-12-24

### Fixes
- **Backups**: the last backup is now the newest complete one, whoever made it: a backup made by hand, by an add-on (Google Drive…) or an automation counts too, marked **Manual**. Only Home Assistant's automatic backups counted, so daily backups made otherwise were said to be old (#347). It applies to the Backups, Status and System tabs, the weekly report and, for administrators, the System Monitor cards. A failed automatic backup is still flagged.
- **Backups**: without automatic backups in Home Assistant, the next backup is the one the Google Drive backup add-on has planned (#347).

## 5.7.1 - 2026-12-23

### Fixes
- **Containers**: a plugin the Supervisor has disabled is no longer shown as down: **CLI** with Home Assistant OS 19, which runs the `ha` command on the host, and **Multicast** on new installations. Its statistics are no longer requested either, which logged a warning in the Supervisor at each refresh.

## 5.7.0 - 2026-12-23

### Features
- **Updates**: an update can be ignored for good, with the crossed-out eye on its tile: an integration, a card, an add-on, a container… Each new version is then skipped in all of Home Assistant (Settings, dashboards, sensors), not only in System Hub, and this lasts across restarts. The updates ignored are listed at the bottom of the tab, with **Stop ignoring**, and in **Settings → Updates → Ignored updates** (`marketplace.ignored_updates` in YAML).
- **Updates**: an ignored update is left out everywhere in System Hub: the counts, **Update all**, **Containers**, the weekly report and the `update` health events. It stays ignored when its entity is renamed.
- **Updates**: **Stop ignoring** offers the current version again, unless you had skipped that version yourself in Home Assistant.
- **Updates**: an add-on with **Auto update** on can't be skipped in Home Assistant: it is only left out of System Hub. With the **Updates** module turned off, new versions are no longer skipped.

### Fixes
- **Versioning**: with an SSH key, GitHub's server is checked against its published keys from the first connection.
- **House → Inventory**: the addresses of the photos are escaped when the inventory is printed.

## 5.6.3 - 2026-12-23

### Fixes
- **Updates**: **Waiting** and the install percentage are shown at the end of the versions' row of an update's tile, instead of next to its buttons, where longer languages (French, German…) pushed the button to a line of its own.
- **Versioning**: the secret guard covers more files: the `.cloud/` and `.gh/` folders, more private key formats, copies of `secrets.yaml`, `.env`, `.netrc` and `.git-credentials`. The `.gitignore` repair also asks for `.cloud/` and `.gh/` when these folders exist. A commit that contains one of these files is refused: add it to `.gitignore`.

## 5.6.2 - 2026-12-22

### Fixes
- **Updates**: installing a Marketplace update reads its repository again first, so a version released since the last check is the one installed, instead of the one seen then and a second update right after. This needs a GitHub account connected to the Marketplace.

## 5.6.1 - 2026-12-22

### Fixes
- **Updates**: the logos of the updates no longer blink each time the tab is refreshed, nor during an install.

## 5.6.0 - 2026-12-22

### Features
- **House**: the plan is a house cut open, each room with its furniture, its name, its first problem in words and its devices; a room is lit when one of its lights is on.
- **House**: pick a room, or its **+N**, to see all its devices with their state in a window drawn as that room; pick a floor's name to see its rooms in large.
- **Settings → Display**: **House style** chooses the house drawn: Country house, Modern house, Apartment, Chalet, Seaside house or Cabin.

## 5.5.0 - 2026-12-22

### Features
- **Headers**: the header of every tab is drawn again, with a few large objects that say what the tab is about on a wall in the colour of its group: blue for System, red for Security, amber for Reliability, mint for Maintenance, green for Devices, purple for YAML and Settings. Status shows the house and its weather, the score and a tile per group; Resources a dial per value; Batteries the lowest levels; Updates the boxes waiting. On a phone with the tall header, the picture takes the whole width.

## 5.4.1 - 2026-12-22

### Fixes
- **Batteries**: the charge of a home storage worked out by an integration (Energy Hub's battery fleet, *Unknown* without a storage) is no longer listed as a battery to replace.

## 5.4.0 - 2026-12-22

### Features
- **Headers**: every tab and sub-tab has a place of its own, drawn over the whole width of the header and following its status: a control room for Status (the score, a line per group, and the house outside with its weather), a machine room for Resources (dials at the real values, against the module's thresholds), a sickroom, a harbour, archives, a launch pad, a castle gate, a reception desk, a vault, a ground station, a detective's office, a guard dog, a street, an assembly line, an architect's studio, a shop, a mountain shelter, a paper shredder, a metro station, a bedroom, a charging station, an attic, a house cut open, a blackboard and a workshop.
- **Security**: the header of each sub-tab shows its own name, icon and status instead of the module's.
- **Outages**: the header says how many outages are still going on, else the incidents of the last days.

### Fixes
- Host health, Startup, Outages, Configuration, House and YAML no longer show the workbench of Settings in their header.
- On a phone, a long tab name no longer pushes its status under the header's buttons.

## 5.3.1 - 2026-12-22

### Fixes
- **Silent devices**: an ESPHome device connected to Home Assistant is no longer silent because none of its entities reported for a day. A Bluetooth proxy with only buttons and a firmware update counts as heard for as long as its API connection is up (#327).

## 5.3.0 - 2026-12-22

### Features
- Add **Header on phones** to Settings: Tall gives phones a 118 px header, with the scene under the title and the buttons.
- Draw the header, the tabs and the folded bar up to the edges of the screen on phones with a status bar, a camera or a status capsule, their content staying clear of it.

## 5.2.0 - 2026-12-22

### Features
- Add detail to the system illustrations in the illustrated header.

## 5.1.3 - 2026-12-21

### Fixes
- **Settings → Plugs**: the plug and device pickers no longer go empty or stop answering after a few seconds: the panel's refresh leaves an open plug form alone, as it does the module settings. The same for the temporary exclusion form of **Silent devices** (#320).

## 5.1.2 - 2026-12-20

### Fixes
- **Updates**: the projects System Hub replaced (System Monitor Card, Marketplace Refresh, Integration Watchdog, Battery Monitor, Git Sync, Orphan Entities, Automation Monitor Card), whose repositories are gone, are no longer known to the tab.

## 5.1.1 - 2026-12-20

### Fixes
- **Quiet hours**: a burst of refused logins from many addresses no longer fills the queue and pushes the other alerts out: the refusals wait as one line, the latest, with how many came (×n), as their persistent notification does. Each held alert says how many times it came, and when 50 wait, the oldest that isn't an error goes first.
- **Quiet hours**: the message at the end says *alerts held during the quiet hours*, not *overnight*, since the window can be anywhere in the day.
- **Containers**: an outage still waiting for its delay is told even if System Hub is reloaded meanwhile (an option saved).
- The `system_hub_alert` event says `quiet: true` only when the alert really waits for the phone: a kind with a mobile channel, turned on, and notify actions to send it with.

## 5.1.0 - 2026-12-20

### Features
- **Settings → Notifications → Quiet hours**: during a window (22:00 → 07:00 by default), the alerts for the phone wait and arrive as one message at its end, the newest alert of each subject only. Errors can be let through. Persistent notifications are not held, and the `system_hub_alert` event carries `quiet: true`. Off by default.
- **Containers**: a container must stay down for a delay (2 minutes by default) before it is notified, so an add-on that restarts in a moment notifies nothing, neither down nor back. Set in **Settings → Containers ⚙ → Delay before telling**, 0 to be told at once.

### Fixes
- **System → Host health → Check again** asks the Supervisor to run its evaluations and checks again before reading them, so a reason already resolved (an *unsupported* DNS server once the DNS answers again, say) goes away at once instead of at the Supervisor's next scheduled run. If that check can't run, the current state is still read. The background read still only reads.

## 5.0.0 - 2026-12-20

### Breaking changes
- **Cleanup → Leftovers** no longer lists the floors, areas, labels and blueprints nothing uses: they are reviewed in **Inventory** alone, with their evidence; **Leftovers** keeps the dashboard resources, the files of `www/` and the custom integrations. A label the Batteries module watches counts as used, and a blueprint whose users cannot be read stays to check.

### Features
- **Database → Energy**: the quality of what the Energy dashboard reads. Each source with what Home Assistant's check says, its jumps, gaps and meter resets of the last 30 days; the standing load (the lowest night use) and the share of each room. A source opened: what correcting a jump would do (adjusted in Developer tools → Statistics), its hours as a CSV, and the preview of replacing it with another statistic. Read only.
- **Database → Statistics**: the space each statistic of the recorder takes, the heaviest first, with what Home Assistant's check says (unit changed) and the ones the Energy settings name (protected). A statistic whose unit changed is corrected step by step: range, preview of the rows rewritten, export as a CSV (required), then apply: the unit renamed, the values kept (Home Assistant converts by itself the units it can convert).
- **Logs → Debug sessions**: an ESPHome device's own logs and an MQTT topic (`#` and `+` allowed) as sources, beside an integration — same durations, same end, same redacted report. **Retained messages**: what the broker keeps under a topic, previewed, then cleared on confirmation, only among those previewed.
- **Security → Accounts → Access review**: the riskiest first — a session or a token used from a public address its account never used (**It's me** keeps it), the entities exposed to Assist and the cloud with the sensitive ones named, a mobile app registered this week, an integration asking to sign in again. **Revoke…** says what it stops (the app signed out, or what uses the token losing its access) before asking.
- **Reliability → Configuration → Voice assistants**: each Assist pipeline with its speech-to-text, conversation and text-to-speech engines (missing ones flagged), its language and the failures of its last 10 runs. **Test a sentence** shows the intent and the entities Assist would aim at, without carrying it out.
- **House → a device → Troubleshoot**, Zigbee (ZHA): **Ping** reads the device's Basic cluster from the device itself rather than ZHA's cache; **Reconfigure** (asked for first) sets its bindings and reporting up again, waits for ZHA to finish and names the clusters that refused their binding.
- **House → a device → Troubleshoot → Reach**: for a device with no ping of its own but an address on the local network (its integration's host when it holds that device alone, or its configuration URL), a connection opened to the device itself says whether it answers and how fast. Never a cloud host, never a hub's.
- **House → Connections → Single points of failure**: once the Zigbee routes are read (ZHA or Zigbee2MQTT), the relays some devices can't do without, proven by the neighbor tables from a chosen LQI on (80 by default), the most devices first. **If it goes down** shows, read only, who would lose every path, who would switch to another relay, and what can't be told; a router with no usable link, an end device seen through one parent and the Z-Wave and Thread networks are listed as not enough evidence.
- **Cleanup → Without observed use**: the helpers, scripts, scenes and groups nothing is seen to use. *Unused* only when every source was read in full; *To check* when a template names it, an automation targets its area, a YAML file names it, a source could not be read in full or it is less than a week old; *Used indirectly* when only Energy or an integration's settings name it. A filter per reason, **Where we looked** per item, **Mark as checked** until its reasons change. Read only.
- **Cleanup → Inventory**: empty floors and areas, labels on nothing, blueprints no automation or script uses, customizations of an entity gone, integrations without a device or an entity and areas without sensor — each with where its id was looked for (the YAML files and the stored dashboards). **Usages** on top: the labels, blueprints and integrations with how much each is used, the empty ones first. **Remove…** only for a floor, an area, a label or a blueprint nothing names, confirmed, checked again before removing.
- **Cleanup → Helpers**: each helper and group with its chain of sources; a source or a member gone, a sampling window or a margin that can't work, an empty group, the most serious first. **Replace the source…** checks the new one (same kind, same unit) and shows the change before writing it; **Drop the members gone** keeps a group from becoming empty.
- **Cleanup → Dashboards**: each dashboard resource with the cards that use it, per dashboard; one no card uses can be removed (checked again first). The local pictures a dashboard names that are missing, the data files `www/` serves to anyone, and the restore points of the dashboard repairs.
- **Maintenance → Backups → Retention**: per location, what Home Assistant's retention keeps and what the next automatic backup will delete; the **last good copy** (complete, database included, no location failed), flagged when the next backup would delete it, with **Back up now** to keep one for good.
- **Maintenance → Updates → Before updating**: Core's breaking changes that concern this installation, the Marketplace updates that need a newer Home Assistant (install them after Core), and **Blueprints → Check**: each blueprint with a source compared with its newer version (inputs added and removed), **Update…** only once confirmed and only if the source still gives what was compared, a copy of the old one kept for **Restore** (a blueprint removed from Inventory keeps one too).
- **Extension health**: repositories with pre-releases only (read from what the Marketplace already holds) and add-ons stopped with a manual start, also shown on the update's card with **Don't flag again**.
- **Maintenance mode**: pause automations by label or area while it lasts (or name them with the `system_hub.maintenance_start` action), only those on; the band shows the time left and how many are paused, and at the end only those still off are turned on again, after a restart too.
- **Health events** (`system_hub_health`): `stale`, `flapping`, `recovered`, `integration_failed`, `repair` and `update` for your automations, each kind with a delay per source and a maximum per hour so a night's outage doesn't become a storm; a recovery always passes, a maintenance holds everything. **Settings → Events**: what each kind sent and held back over 24 h, and **New automation** from one (its YAML shown, created or copied).
- **Weekly report**: four new parts — recurring faults, high-impact dependencies, repairs open for more than 7 days and Sentinel's recovery rate — and the figures kept for 8 weeks, shown as a **trend** under the report's settings; the report adds how they moved since the previous week.
- **Settings** and **YAML**, laid out as House Rules': Settings opens with **Configuration file** (`system_hub.yaml`, when it last changed, **Reload**, what it includes), each sub-tab in cards with a round icon and a title, rows divided by a line; YAML keeps its band (valid or not, lines changed, **Discard**, **Check**, **Apply**) and **Before applying**, with one line (where it comes from, **Copy**, **Export**, **Import**) and a **Plan** beside the editor: each top-level key, how many items a list holds, a click goes to it. The *YAML · in sync* pill leaves the tabs' headers. The Settings tab is now the last one, after YAML.

### Fixes
- **House → documents**: a manual, a picture or a page is only downloaded from an Internet address, checked again when connecting (a name answering a local address the second time is refused), and shared addresses (Tailscale, CGNAT) are refused too.
- **Batteries → export**: a name that a spreadsheet would read as a formula (starting with `=`, `+`, `-` or `@`) is written as text.
- **Versioning**: a remote that is not a remote name is refused before git is called.
- **YAML tab**: the settings read from `system_hub.yaml` no longer make it fail with *Unknown error* (Home Assistant's YAML loader gives types a YAML dumper refuses: they are made plain types); an error is shown once with **Refresh**, no longer asked again without end.

## 4.37.0 - 2026-12-19

### Features
- **Configuration file**: System Hub keeps its configuration in `system_hub.yaml`, in the configuration folder, in sync both ways with the options. Created with the options in use, applied within seconds when edited (`!secret` and `!include` work), written back to when the panel saves, comments and layout kept and the previous version as `.bak`. Secret values are never written to it; an invalid file is left alone, with a repair naming the error. The YAML tab shows and edits that file.

## 4.36.2 - 2026-12-19

### Fixes
- **Settings**: a module's settings that got no answer at all (the connection dropped, a proxy cut it) are tried once more on a new form instead of failing at once; when it fails again the error reads *Request error*, not `{"error":"Request error"}`.

## 4.36.1 - 2026-12-19

### Fixes
- **Security → Accounts**: the long-lived tokens' note said the sessions were below; with the tokens now in the column beside the accounts, it says they are under the accounts.

## 4.36.0 - 2026-12-19

### Features
- **Containers**: the Supervisor's plugins share one row, a chip each with its version and memory (its image in the title), tinted when it has an update; a plugin down leaves the row for its own line at the top.
- **Module settings** in the column beside the Sentinel, Logs, Containers, Database, Startup and Backups tabs: what the module is set to, read only, under the names of its settings form; **Edit** opens that form, **YAML** the YAML tab.

## 4.35.0 - 2026-12-19

### Features
- **Status → Suggestion**, as the mockup: the device that writes a quarter of the database's states or more, to leave out of the recorder — **Advised configuration** opens the Database tab, **Ignore** hides it in this browser.
- **Status → To handle first**: an integration the Sentinel gave up on gets **Try again** on its row, beside **View**.

## 4.34.0 - 2026-12-19

### Features
- **YAML tab**, after Settings: every option of System Hub as one YAML document, to edit at once; a **YAML · in sync** pill in every other tab's header opens it. Secret values (passwords, tokens, keys) read `<hidden>` and keep the value saved when left as they are. **Check** reads it without saving: a key System Hub doesn't know, a value of another kind than the one saved, a module or a tab that doesn't exist, each with its path — or what it changes, path by path. **Apply** saves it and System Hub reloads. **Export** downloads it as `system_hub.yaml`, **Import** puts a file in the editor and checks it. Administrators only.

## 4.33.0 - 2026-12-19

### Features
- **Panel redesign, Devices → House**, as the mockup: the device picked opens its sheet in the column beside the plan instead of a dialog, with everything the dialog showed (a dialog stays on a narrow screen); the roof is tiled, its ridge outlined, with a chimney and a round window. Silent devices, Batteries and Cleanup keep their layout.

## 4.32.0 - 2026-12-19

### Features
- **Panel redesign, Maintenance**, as the mockups. **Updates**: what is available and what is up to date as two tiles (the detail by kind in their tooltip), the update cards keeping their own height. **Backups**: the backups, the locations and the last 30 days in the column beside them. Purge and Versioning keep one column.

## 4.31.0 - 2026-12-19

### Features
- **Panel redesign, Reliability**: two columns, as the mockups. **Logs**: the log by integration, the debug sessions beside it. **Sentinel**: the unavailable integrations (under their own title) and the power cycles, the recent reloads beside them. **Automations**: the failed automations, the unavailable linked entities, the ones not run for a while and the code audit, **Why didn't it run?** and **Dry run** beside them. Outages and Configuration keep one column.

## 4.30.0 - 2026-12-19

### Features
- **Panel redesign, Security**: two columns, as the mockups. **Logins**: the refused logins and the certificates, the exposure beside them. **Accounts**: the accounts and their sessions, the long-lived tokens beside them. **Add-ons & config**: two tiles first (add-ons not protected, credentials in clear), then the add-ons, the configuration beside them. In the column, a row's text wraps instead of being cut.

## 4.29.0 - 2026-12-19

### Features
- **Panel redesign, System**: two columns, as the mockups. **Resources**: the rings and tiles with the buttons under them, then the charts and the disks, the disk forecast and what grows the most beside them. **Host health**: what the Supervisor reports, the host's vitals beside it. **Containers & process**: the containers, the processes beside them. **Database**: the devices, the advised configuration and the tables, the orphaned statistics and the state storms beside them. **Startup**: the last starts and the integrations, what was slower than usual beside them. One column on a narrow screen.
- The tab's buttons sit to the right of its card; a tile's value reads in the large size, with or without a unit.

## 4.28.0 - 2026-12-19

### Features
- **Panel redesign, first part**: the sub-tabs are pills under the tabs, over the tab's card, each in its module's tone; the tiles are filled in their tone, the number first, without an icon.
- **Status** as its new mockup: a score card (the score as a ring, the points to check, the counts as pills, the cap and **Maintenance mode**), **To handle first** with **View** on each area, and beside them **Last 24 hours** — what System Hub did: the Sentinel's reloads and plug cycles, the automatic backup and the night's purge — and **In progress**, the debug sessions running. Under them, one card per group: its score as a bar in its tone and a line per area, each opening its tab.

## 4.27.0 - 2026-12-19

### Features
- **Reliability → Logs → Debug sessions**: debug logging for one integration for a set time (5 minutes to 2 hours), from the card or **Debug** on its row. Its own loggers and the libraries its manifest names go to DEBUG; when the time is up, on **Stop** or when System Hub unloads, every level is put back as it was found. **Download** gives the session's lines (at most 20,000) with IP and MAC addresses, e-mails, tokens, passwords, long keys and the integration's configuration values redacted. The last 5 sessions stay downloadable until a restart.

### Fixes
- **House → Troubleshoot** read a device's config entries through `DeviceEntry.config_entries`, deprecated in newer Home Assistant releases (a warning, failing from 2027.10): it now reads `config_entry_id` where it exists.

## 4.26.0 - 2026-12-19

### Features
- **Devices → House → a device → Troubleshoot**: a check of that device alone, never its whole network — **Ping** for a Matter device (Matter's own ping) or a Z-Wave one (its Ping button), otherwise **Refresh** (its entities asked for a fresh value). A deeper step, asked for first: **Interview again** (Matter), **Re-interview** (Z-Wave), otherwise **Reload the integration** when its config entry holds this device alone; a reload that would also restart other devices is not offered and says how many. After a check, the device's entities are read again: answered, back or still unavailable. The last ten outcomes per device are kept, the last five shown under the buttons.

## 4.25.0 - 2026-12-19

### Features
- **Devices → Cleanup → Recycle bin**: the entities and devices a bulk removal takes out of the registries are kept for 30 days (**Recycle bin** in the Cleanup settings, 0 turns it off). **Restore** puts one back with its name, icon, area, labels, aliases and whether it was disabled or hidden; a device needs one of its config entries to still exist and comes back with its entities. What can't be restored says why. **Delete for good** one item or **Empty the bin**. States, history and statistics are never kept twice.
- **Devices → Silent devices → Expected updates**: entities that must report at least every few minutes. One is late once its state was last reported longer ago than its minutes, even while its device still answers (a sensor frozen on its last value); not while its plug is off on purpose, a maintenance is on, it is unavailable or its state is the one restored at start. A **Late updates** tile counts them.
- **System → Database → State storms**: entities that change state far faster than usual, caught live — 60 changes a minute on average over 5 minutes by default (**State storm from** in the Database settings, 0 turns it off), with their pace, integration and device, once 5 minutes are counted (a burst right after a start is not a storm). Counted in the bus's own filter: one increment per state change, nothing written, nothing excluded automatically.
- **Maintenance → Updates → Extension health**: Marketplace repositories archived, removed from the store (or for security), stale (no commit for 365 days, **Stale after** in the Updates settings), installed from a branch, or needing a newer Home Assistant; add-ons deprecated, no longer offered or whose store repository is gone. Read only, from what the Marketplace and the Supervisor already know. **Mark as checked** hides one until its findings change.
- The **Status** tab counts them: late expected updates in Silent devices, state storms in Database, and, once the Updates tab has read them, the extensions archived, removed or deprecated in Updates.

## 4.24.0 - 2026-12-19

### Features
- Add **House → Inventory**, a sortable full-house hardware table covering physical devices, expandable multi-channel sub-rows, device-less `modbus`/`knx` YAML entities, and Server IP, with auto-hidden empty columns, separate customizable **Display** and **Printout** column presets (drag/drop, column resize grips, Auto width, JSON import/export), privacy blur for IP/MAC addresses, UTF-8 BOM CSV export, A4 PDF print, auto-refresh pause toggle, and row-order freeze.
- Add per-device documentation in **House**: maintenance notes, photo gallery (client-side 1600 px JPEG resizing and signed serving URLs), uploaded files (`Content-Security-Policy: sandbox` for non-PDF attachments), web links, local PDF archiving, manual IP overrides/suggestions with `last_ip` history, and optional `ai_task.generate_data` manual and product-photo lookup.
- Enrich **House** devices and **Silent devices** with connectivity `binary_sensor` (`esphome` / `*_status` / `status` == `off`) offline detection, multi-source IP/MAC/temperature/`created_at` resolution, internet/BLE switch controls, and weak-mirror/BLE twin deduplication.
- Add **Print / PDF** to the **Batteries** tab, plus Shadow DOM keyboard isolation on panel inputs/textareas and cursor selection restoration across auto-refresh renders.

## 4.23.0 - 2026-12-19

### Features
- **Silent devices → network views**: a **Network health** card under each map. Zigbee: weak links (LQI under 50), end devices with a weak signal, busy parents (20 end devices or more), devices no router names. Z-Wave: dead nodes, weak signal (under −80 dBm), slow round trips (500 ms or more), long routes (3 repeaters or more). Matter: unreachable nodes and the Thread networks Home Assistant knows (channel, PAN ID, preferred). What an integration can't tell is said (Zigbee2MQTT routes, Matter link signal, Z-Wave statistics, Thread without its integration).

## 4.22.0 - 2026-12-19

### Features
- **Reliability → Automations → Why didn't it run?** adds a timeline, newest first: the runs (trigger, error of a failed one), when the automation was turned off or on, and the changes of its state triggers' entities, read from the recorder, that started nothing — with why when it can be told (it was off, a run was going on in mode single). The actions whose target reaches no entity or that no integration offers are listed above.

## 4.21.0 - 2026-12-19

### Features
- **Reliability → Sentinel** says, under each unavailable integration and each unavailable device of a power cycle rule, what the last check decided and why: waits (Home Assistant just started, its grace period, before the next attempt, the last attempt settling, fewer devices down than the rule needs, with the time it ends), held (pause switch, maintenance mode, given up, plug not on) or what it did.
- New `system_hub_outage` event, for automations: `started` once an integration (or a device of a power cycle rule) is still unavailable after its grace period, `ended` with its `duration` when it is back. Not sent during the grace period after a start.

## 4.20.0 - 2026-12-19

### Features
- **Cleanup → Broken references → Hide**: a finding snoozed for 1, 7 or 30 days or until it changes, ignored for good, or excluded with a rule — one of its item's labels, its type, or its source (wildcards allowed, `automation.test_*`). **Hidden** lists what is hidden and why, with **Show**, and the exclusion rules with how many findings each hides.
- Findings are followed from scan to scan (and every hour): **new** and **back ×n** in the list, and an alert when one appears, comes back or clears — a persistent notification as **Settings → Notifications** chooses (appears and comes back on, clears off by default), and `system_hub_alert` events (`cleanup_appeared`, `cleanup_returned`, `cleanup_cleared`).

### Fixes
- Saving the Cleanup module's settings no longer forgets the broken references and leftovers ignored from the tab.

## 4.19.0 - 2026-12-19

### Features
- **Cleanup → Broken references → Fix**: a gone entity or action replaced (an entity of the same domain, the suggestion first, or an action offered) or removed, in a dialog that shows where it is and the change as a diff, optionally also in the other places using it. A copy of the item is kept in `.storage/system_hub.repair_backup` and the item is read again before writing: changed since the preview, nothing is written. The item is then reloaded and the references scanned again; **Undo** takes the repair back. Only automations of `automations.yaml`, scripts of `scripts.yaml`, scenes of `scenes.yaml` and dashboards in storage mode are written; YAML dashboards, packages, helpers, groups and templates are left to their editor.

## 4.18.1 - 2026-12-19

### Fixes
- **Host health**: the Supervisor's "No recent full backup" is cleared again when a recent backup is kept only by a Home Assistant backup location the Supervisor does not see (Synology DSM, Home Assistant Cloud, any other backup agent): System Hub looked for Home Assistant's backup manager under the wrong key, so those backups were never checked and coverage stayed **None** (#271).

## 4.18.0 - 2026-12-19

### Features
- **Cleanup → Configuration checks** review templates further, without running them: a state compared with a number without `| float` or `| int` (the template stops with an error), and conditions that can never hold together (`is_state('light.a', 'on') and is_state('light.a', 'off')`, `x == 1 and x == 3`).
- The **Review** list explains why its findings may still be right (attributes present only while an integration runs, variables from blueprints or script calls, functions of custom integrations).

## 4.17.0 - 2026-12-19

### Features
- **Cleanup → Configuration checks** name where each finding is in its automation, script or dashboard (`triggers[0]`, `views[0].cards[1].conditions[1]`).
- New checks: a device trigger, condition or action whose entity belongs to another device; an event trigger waiting for a device that is gone (and its `event_data` entity); card visibility and conditional card conditions a dashboard does not know (Review).
- Incompatible targets are also found in `data` and directly under the action, and for valves, lawn mowers, sirens, humidifiers, alarm panels, remotes, scenes, buttons, counters, timers and input helpers.

## 4.16.0 - 2026-12-19

### Features
- **Reliability → Outages** (always there): the devices that went offline over the last 7 days, read from the recorder, those that did so within 60 s of one another grouped into one incident. Each incident shows the first device, the group's size, the upstream device most of them route through, how often the same device went first, a timeline, the integration's warnings and errors in the log at the time, and what the Sentinel did or, for a power cycle rule still waiting, why (delay not reached, too few devices for a shared gateway, paused). The minutes after a start are left out; a device on a plug switched off on purpose is **Powered off**. Nothing is restarted from the tab.
- **House**: a device's dialog shows its last 7 days — disconnects, availability, last reading, a bar per day — and the devices that went offline with it last time, with **Open the outage**.

## 4.15.1 - 2026-12-19

### Fixes
- **Cleanup**: a YAML dashboard edited on disk is read again at the next scan, so what still uses an orphan follows it without waiting for Home Assistant to reload that dashboard.

## 4.15.0 - 2026-12-19

### Features
- **Settings → Plugs**: declare the smart plugs you switch off on purpose and the devices on each (a plug may power several devices). While a plug is off — or unavailable, by default — and for its grace period after it is switched on (5 min by default), its devices are **powered off**, as expected: the Sentinel neither reloads their integrations nor power cycles them, **Silent devices** lists them in grey after the others with a **Powered off** tile instead of silent, and **Automations** does not list their entities as unavailable; they are followed again once the grace period is over. Until a list is saved, the devices of the Sentinel's power cycles count as on their plug (#262).

## 4.14.1 - 2026-12-19

### Fixes
- Silent devices: a Bluetooth device is no longer marked silent as soon as Home Assistant stops counting it present; it also has to be unheard (no advertisement, no entity report) beyond the **Silent after** hours. Sleepy devices that advertise only when used (Shelly BLU buttons and door sensors) and devices also reached over the network (Mammotion mowers) were listed as silent a few minutes after their last advertisement (#261).
- Bluetooth network map: the same verdict as the list when Bluetooth is followed — those devices are no longer drawn in red as silent.

## 4.14.0 - 2026-12-19

### Features
- Read dashboards written in YAML in **House → Dependencies**, device **Used by** and **Cleanup** (what still uses an orphan, **Broken references**, **Configuration checks**), read-only: their name ends with `· YAML` and their links open the dashboard, since they are fixed in their file. A YAML error marks the dashboards as incomplete.
- Follow the sources of generic thermostats and hygrostats, mold indicators and Bayesian sensor observations in **Dependencies** and **Broken references**. Entity IDs written in template helpers and Bayesian template observations appear under **Possible references**, never rendered.

### Performance
- Measure the dependency snapshot and its search on a synthetic installation of 400 devices and 4,000 entities: built in well under a second, about 1.6 MB (125 KB compressed on the WebSocket), search and detail redrawn in tens of milliseconds. Regression tests guard these bounds.

## 4.13.0 - 2026-12-18

### Features
- Cross-check the Supervisor `no_current_backup` issue against actual Home Assistant and Supervisor backup contents in **System → Host health** and the **Status** health score: no penalty when a recent backup covers essential components (Home Assistant configuration, history/database, installed apps, `share` and `ssl`), warning with the missing items when incomplete, critical when no recent backup exists, and an explicit note when coverage cannot be verified (#259).
- Show whether the Supervisor full backup created by **Apply: make a full backup** will be encrypted (not encrypted) and where it will be saved (Supervisor default network mount or local `/backup`) in a confirmation step before running (#259).

## 4.12.1 - 2026-12-18

### Fixes
- Update the user guide for House **Connections** and **Dependencies**, Sentinel shared-gateway rules, Batteries label filtering, Cleanup **Configuration checks**, and Proxmox VE backup sources, and move `Choosing a backup source` under **Backups** in the README.

## 4.12.0 - 2026-12-17

### Features
- Allow custom Python integrations to declare entity dependencies read in code via `hass.data["system_hub_dependencies"]` or `system_hub.declare_dependencies` (with update on reconfiguration and removal on unload), optionally specifying `blocking`, `degraded` or `fallback` semantics (#256).
- Display declared integration links and their mode in **House → Dependencies** (**Sources**, **Used by**, **Compare**, **Entity ID change** and **Disablement or removal** previews).

## 4.11.0 - 2026-12-17

### Features
- Compare several items in House → Dependencies to find their shared sources and follow alternative paths. Exclude an intermediate to check whether another known dependency path avoids it.

## 4.10.0 - 2026-12-17

### Features
- Preview references before changing an entity ID and trace downstream impact before disabling or removing an item in House → Dependencies.
- Distinguish missing entity IDs from disabled, unloaded, unavailable and unknown entities.

### Fixes
- Include direct script calls, child devices and nested dashboard cards in dependency results. Report incomplete source categories and restore the previous preview when navigating back.
- Avoid repeatedly scanning the same room when tracing a large branch.

## 4.9.0 - 2026-12-17

### Features
- Explore sources and consumers in House → Dependencies. Search by name, type or identifier, follow references in either direction and open the corresponding Home Assistant item or dashboard view.
- Separate registered relationships, direct references and possible matches through area targets or dashboard text.

## 4.8.1 - 2026-12-17

### Fixes
- Prevent a second Sentinel rule from cycling the same plug during the first rule’s retry delay. Restore saved delays on startup and keep independent plugs separate.

## 4.8.0 - 2026-12-17

### Features
- Show Wi-Fi access points reported by UniFi and Omada in House → Connections, plus UniFi Ethernet switches and reported port numbers.
- Identify active Freebox LAN clients without guessing their connection type or route.

## 4.7.0 - 2026-12-17

### Features
- Show Thread neighbors separately from routes and inspect Matter Wi-Fi reception when the server provides cached topology.
- Show each integration’s declared local or cloud access and separate Zigbee last contact from entity reports.

## 4.6.0 - 2026-12-17

### Features
- Inspect gateway impact in House, open downstream references and isolate a registered branch on the map or list. Review area targets separately.

### Fixes
- Include stored dashboard references in downstream counts and flag incomplete dashboard scans.

## 4.5.0 - 2026-12-17

### Features
- Switch between a room map and a list. Highlight reported hops and registered links, compare signal coverage by network and inspect Matter transports.
- Explore registered gateway dependencies in House. Filter by floor, area or protocol, inspect signal reports and spot devices that went offline together.
- Fold gateway branches, choose an outage window, inspect reported Zigbee and Z-Wave paths and open a device’s Sentinel rule directly.

### Fixes
- Ignore restored states when assessing outages, distinguish missing data, clear obsolete House filters and require dBm for RSSI.

## 4.4.2 - 2026-12-16

### Fixes
- Purge skips protected and hidden subfolders when counting, previewing and removing old files.
- Git Sync leaves identical user-owned YAML files unmanaged and honours fast-forward pulls even when Git defaults to rebase.
- Sentinel keeps interrupted power cycles pending while a plug has an unknown state.
- Cleanup preserves blueprints with unreadable references and labels used by Batteries, recognises encoded local resources and identifies loaded YAML platforms in orphan scans.
- Marketplace skips updates already in progress when processing the queue or retrying.
- Native backup reports respect the configured age limit. Status picks up new backups after leaving the Backups tab.
- Late panel responses can no longer replace newer state.

## 4.4.1 - 2026-12-16

### Fixes
- Cleanup no longer lists an active YAML platform as unused when Home Assistant loads only its qualified component name, such as `example_local.sensor` (#244).

## 4.4.0 - 2026-12-16

### Features
- Optionally monitor only battery entities with a selected Home Assistant label. Ignored entities and integrations stay excluded (#241).

## 4.3.0 - 2026-12-16

### Features
- Edit each Sentinel power rule separately. Require a minimum number of unavailable devices for shared gateways and see how many responded at the next check.

### Fixes
- Recheck availability, maintenance and plug state immediately before interrupting power.

## 4.2.0 - 2026-12-15

### Features
- Inspect templates, automations, dashboards and integration settings in Cleanup. Review uncertain findings separately and confirm duplicate dashboard resource removal through Repairs.

### Fixes
- Protect imported and Energy statistics and entities still present. Preserve referenced community folders and distinct resources with matching filenames.
- Recognize implicit and nested trigger IDs. Count only entities deleted with their device.

## 4.1.1 - 2026-12-15

### Fixes
- Keep unavailable and unknown entities out of orphan counts and removal. Their tiles open read-only lists in Cleanup. Clear the first scan notice after a manual scan.

## 4.1.0 - 2026-12-15

### Features
- Select a backup source for status and reports. Explain why the Supervisor can request a recent full backup after an automatic backup.

## 4.0.3 - 2026-12-15

### Fixes
- **Silent devices**: the Z-Wave network read from Z-Wave JS UI over MQTT no longer says that no gateway answered while one is online. A gateway that hasn't answered yet is asked again after 2 s, 4 s and 8 s, never in a loop (Home Assistant subscribes to its answers at the broker a moment after confirming it, so the first answers could be lost); its prefix and client id are read from discovery payloads given as text too (topics quoted, as in YAML), never with a quote in the prefix; and every gateway online under the discovery's prefixes or any one-level prefix is asked, even when the one named by the discovery doesn't answer (#234).

## 4.0.2 - 2026-12-15

### Fixes
- **Automations**: an automation failing on several triggers counts once — in the failed automations sensor and its card, the Automations tab, its Repairs issue and its failed and recovered events — while each trigger is still followed on its own.
- **Automations**: the devices and areas targeted inside a `repeat` are watched too; an area target leaves out the entities of its devices that were put in another area, as Home Assistant does.

## 4.0.1 - 2026-12-15

### Fixes
- **Automations**: each run is classified from its own trace, not from the automation's latest: an automation started again quickly, or in `parallel` / `queued` mode, no longer has a run counted twice and another left out.
- **Administration actions**: `system_hub.assist_preferred` sets the preferred assistant again (it always failed); `system_hub.update_release_notes` answers no notes, rather than an error, for an update that has none; `system_hub.statistics_import` names the row value it can't read; `system_hub.user_update` keeps a read-only user read-only when `administrator` is false.

## 4.0.0 - 2026-12-14

### Breaking changes
- **Automations**: the module and its cards read System Hub's own sensors (`sensor.system_hub_automations_failed_automations`, `…_unavailable_linked_entities`) and call its own actions (`system_hub.automations_clear`, `system_hub.automations_rebuild`); a card whose `failed_entity` / `linked_entity` points elsewhere must be pointed at them.

### Features
- **Administration actions**: 25 actions to create, change and delete areas, floors, labels and categories, set their aliases, put labels and categories on what carries them, change an entity (name, icon, class, entity ID, area, labels, hidden, enabled, aliases, assistants) or devices, and read the registries (`system_hub.registry_list`, `system_hub.entity_search`, `system_hub.entity_get`). Administrators only.
- **Administration actions**: 28 more — enable, disable, rename and list integration entries, turn their polling off, ignore every discovered device; list and change users, set their language, sign them out, list and end sessions; list, create, change, read, save and delete dashboards, add and remove resources; set the time zone and the log level of integrations, clear retained MQTT messages, import statistics, list and delete files and local media in the allowed folders, turn preview features on or off, set the preferred Assist assistant. Administrators only.
- **Administration actions**: 12 more — raise and remove Repairs issues of your own, ignore or show again any issue, list them; read the runs of an automation or a script step by step, the logbook, the persistent notifications and the system log; rebuild Z-Wave routes, interview Z-Wave devices again; read the release notes of an update. Administrators only.
- **Automations**: System Hub finds the failed automations itself, from their traces — an error, a `stop` with `error: true`, a step that failed under `continue_on_error`; never a `condition` action not met, a run skipped by the mode or cancelled — followed per trigger, with **Failures in a row** (by entity too) and **Ignored errors**. No other integration needed any more.
- **Automations**: the entities used by the automations, scripts and scenes (through a device or an area target too, limited to the action's domain) that stay unavailable for **Unavailable for** (15 minutes) are listed with what uses them; **Refresh** reads them again, as do the automations reloaded and a check every 20 minutes.
- **Automations settings**: **Ignored labels**, **Skip automations turned off**, automations left out of one list only, **Conditional labels** (watched only while an entity is in one of its states, with **Grace after a condition**) and a **Repairs issue** per failed automation or unavailable entity (off by default). The settings of the integration the module used to read are taken over at the update.
- **Automations**: two sensors (`sensor.system_hub_automations_failed_automations`, `…_unavailable_linked_entities`), the actions `system_hub.automations_clear` and `system_hub.automations_rebuild`, and four events shown in the logbook (`system_hub_automation_failed`, `_recovered`, `system_hub_linked_unavailable`, `_available`). The Automations cards read these sensors.

## 3.39.2 - 2026-12-14

### Fixes
- **Security**: a credential in clear is named by its path (`mqtt.password`), so that two keys alike in one file are told apart and ignoring one no longer hides the other; an ignore saved by 3.39.0 still applies to a key alone in its file. Only `backup` / `bak`, or `old` / `orig` at the end of a name, mark a *Backup copy* (`old_automations.yaml` is a live file).
- **Security card**: an acknowledgement that fails is said above the rows instead of passing unseen.
- **Devices → House**: an entity down is dated by Cleanup's record, restarts included, rather than by the start; a device whose room is only deduced from its entities gets **Put away** in its dialog too.

## 3.39.1 - 2026-12-14

### Fixes
- **Devices → House**: a device whose integration is ignored in the Cleanup or Sentinel settings (or its entry in the Sentinel's, or the device in Silent devices) is no longer counted as unreachable: it is drawn apart (*Ignored*, dashed grey) and its dialog says why; the integrations and entities Batteries ignores (the phones, by default) no longer make a device's battery low.

## 3.39.0 - 2026-12-14

### Features
- **Security card**: a refused address or a ban has **✓** beside its row to acknowledge it from the dashboard; in the panel, **Acknowledge** is now a labelled button.
- **Security → Add-ons & config**: **Ignore** a credential in clear that is not one — still listed, no longer counted nor capping the score (`ignored_clear` in the Security settings, as `file:key`).

### Fixes
- **Security → Add-ons & config**: a copy an application wrote of its own settings (Zigbee2MQTT's `configuration_backup_v3.yaml` when it migrates them) is marked *Backup copy*: it keeps the old password in clear even once the live file uses a secret, which read as a false alarm on the live file.

## 3.38.0 - 2026-12-14

### Features
- **Devices → House**: a device picked opens a dialog — what is wrong in words (none of its entities answers and since when, its battery level, disabled, how many devices connect through a hub), its entities with their state (the unavailable ones first, each opening Home Assistant's dialog), how it connects, what uses it and what depends on it, with **Put away** and **Open the device**; the plan takes the whole width.
- **Devices → House**: the devices with no area fit on one line under the plan — how many, those unreachable or with a low battery — and **Put away** lists them alone, each with the room to put it in.

## 3.37.3 - 2026-12-14

### Fixes
- **Status**: a group's score fits on one line again — a pill in the group's tone (*90/100*) beside its name, which is shortened rather than wrapped; the count of its tiles, visible below, is no longer repeated.

## 3.37.2 - 2026-12-14

### Fixes
- **Cleanup**: right after a start, an entity still unavailable is no longer given the moment it went down before the restart until 5 minutes have passed: a device fixed while Home Assistant was off, slow to answer, is no longer shown as down for days.

## 3.37.1 - 2026-12-14

### Performance
- One state-change listener shared by the modules, filtered by domain in the bus: the Marketplace no longer runs on every state change of the house to look for an `update.` entity, only on `update.*` ones (Batteries, on sensors, cost the same as before).

## 3.37.0 - 2026-12-14

### Features
- **Devices → House**: a new tab, nothing to turn on — the home drawn floor by floor and room by room, each device a mark by what it is and how it does (unreachable, battery low, hub, disabled); a floor zoomed with the devices named; a **List** of what to watch with **Put away** for the devices with no area; a device picked shows how it connects, what uses it (directly, through its entities or its area) and, for a hub, what depends on it.

## 3.36.0 - 2026-12-14

### Features
- **Automations**: three cards, nothing ever run — **Why didn't it run?** counts an automation's traced runs over a period by how they ended and names the condition that stopped them, with what it read; **Dry run** tests an automation's or a script's conditions now and walks its steps (entities reached, how many a turn on / off would change, a notification rendered), saying when a second run would change nothing; **Code audit** lists what is written in a way that silently does nothing (a state compared with a number, `is_state()` with a number, a state trigger given a number), with **Edit**.

## 3.35.0 - 2026-12-14

### Features
- **Security → Accounts**: the sessions of each account — the companion apps by name, the browsers by the address they came to — with the address and time of their last use, the inactive ones flagged. **Sign out** one after asking, or **Sign out the others** of an account at once; the session the panel is opened with is marked and never signed out, system accounts are left out and no token is ever shown.

## 3.34.0 - 2026-12-14

### Features
- **Reliability → Configuration**: a tab lists what Home Assistant could not load or set up — the automations and scripts with an invalid configuration, with the error and **Edit**, and the integrations whose sign-in expired (**Sign in again**), that keep retrying, that failed to set up, migrate or unload (**Reload**) or that are set up but not loaded. It counts on the Status tab.

## 3.33.0 - 2026-12-14

### Features
- **System → Host health**: with the Supervisor, a tab beside Resources shows what its resolution center says is wrong — unhealthy and unsupported reasons in words, its issues with the fixes it suggests (**Apply**, **Dismiss**) — and the host's vitals: a reboot pending (**Reboot the host**), disk wear, the clock and under-voltage (Raspberry Pi). It counts on the Status tab, and an unhealthy system caps the score at 60.

## 3.32.0 - 2026-12-14

### Features
- **Database → Orphaned statistics**: the recorder's long-term statistics kept for nothing — entity gone, or no longer measured (no `state_class`) — the biggest first, with their rows, their months and their size where the engine tells it. Those the Energy dashboard uses are flagged. Tick them and **Remove their statistics**: asked first, checked again, removed through the recorder.

## 3.31.0 - 2026-12-14

### Features
- **Cleanup → Leftovers**: a third view lists what stays behind once nothing uses it — dashboard resources whose file is gone or loaded twice, files of `www/` nothing names — not a dashboard, the YAML, `.storage` nor another page of `www/` (a card folder no resource loads counts as one), blueprints no automation or script uses, custom integrations nothing sets up or that Home Assistant refuses to load, and labels, areas and floors nothing uses. Files are ticked and deleted together; every removal asks first and checks again, and files are only ever deleted under `www/` and `blueprints/`. The count shows on the Status tab as something to know.

## 3.30.0 - 2026-12-14

### Features
- **Cleanup → Broken references**: more of what can break is found — actions and notifications no integration offers (with the closest one: *did you mean notify.mobile_app_pixel_9?*), areas, floors, labels and zones that are gone, trigger IDs no trigger of the automation carries, the gone source entities of the helpers set up in the UI and the gone members of the YAML groups. Filters above the list show one kind at a time, and helpers and groups get their tile once one of them is broken.

## 3.29.0 - 2026-12-14

### Features
- **Status**: three things cap the score at 60 whatever else passes — a failed backup, a disk above its red threshold (or full within 7 days) and passwords in clear in the YAML files; a red band names them, with the score without the cap. **To handle first** now lists every area that is not fine with the points fixing it would win (*+15 pts*, worked out again with the caps), the biggest gain first, and each group shows its own score.

## 3.28.4 - 2026-12-14

### Fixes
- **Cleanup**: an entity down for longer than **Stale after** is listed again when Home Assistant restarts often. A start gives every entity a new *last changed*, so an entity down for weeks looked down for a few minutes after each restart and never reached the delay with daily restarts; System Hub now notes since when each entity is unavailable (or unknown) and keeps it across restarts, and the list shows that moment. A real change after the start still starts a new one.

## 3.28.3 - 2026-12-13

### Fixes
- **Database**: the two Copy buttons (advised configuration and the entities chosen) copy again when Home Assistant is reached over plain HTTP (by its LAN address), where the browser offers no Clipboard API: the panel falls back to the browser's copy command, and no longer shows *Copied* when nothing was copied (#206).

## 3.28.2 - 2026-12-13

### Fixes
- **Cards**: the version each card logs in the browser console is the release's again, as the panel's (it had been stuck at 3.15.3): the cards take the integration's version when the release is built, and a check stops a card that hardcodes its own (#205).

## 3.28.1 - 2026-12-13

### Fixes
- **Batteries**: a battery without a level (a low-battery binary sensor `off`, such as Tado X's, or a sensor reporting `normal`) no longer reads *Low* in the Batteries tab and on the battery card: it reads *OK*, as the integration already counted it. A low one without a level is named alone in the Status tab, no longer at "0 %". A sensor reporting `low`, `critical` or `empty` now counts as low, and a device's low-battery binary sensor now wins over its sensor that only reports a state (#202).

## 3.28.0 - 2026-12-13

### Features
- New icon, in the shared style of the ha-* integrations: a rounded tile in the colour of its family, a white pictogram that says what it does and a round badge for the detail (mdi:home-assistant + mdi:heart-pulse).

## 3.27.1 - 2026-12-12

### Fixes
- **Updates**: an update entity its integration can't install (no *Install* feature, such as Pi-hole's) no longer gets an *Install* button nor stops *Update all*: its card shows the versions and the release notes only, and *Update all* skips it (#197).

## 3.27.0 - 2026-12-12

### Features
- **Silent devices → Z-Wave network**: Z-Wave JS UI in MQTT mode, without the Z-Wave integration, is now read too. The view appears for Z-Wave JS UI's discovered devices and asks its MQTT gateway's API through Home Assistant (`getInfo`, `getNodes`), found from its discovered devices' MQTT topics: any prefix, with or without *Retain*: the same map and list by router, each node's status, security class, Z-Wave Plus version, signal, round trip and last working route, and the controller's home id, RF region, SDK, firmware and driver. When the Z-Wave integration is there too, it is the one read.

## 3.26.0 - 2026-12-10

### Features
- **Silent devices → Z-Wave network**: each node now shows what Z-Wave JS tells of it, as ha-zwave-card does — on hover and in its detail, its node id, status (alive, awake, asleep, dead), security class (S2 Access, S2 Auth, S2, S0 or *Not secure*), Long Range, Z-Wave Plus version, its last working route's data rate and its round trip time, and its battery; the sleeping nodes get a dashed ring on the map (in the legend) and are counted at the top (*3 asleep*). The controller shows its home id, RF region, SDK, firmware and the Z-Wave JS driver version. Read from the same `zwave_js/network_status` and node statistics as before, nothing more is asked of the radio.

### Fixes
- **Silent devices → network maps** (Zigbee, Z-Wave, Matter, Bluetooth): a node's tooltip no longer covers the node pointed at nor its name. It goes beside them (right, else left, below, above), clear of the node's shape and label together, and stays inside the map near its edges, on the side that covers the fewest other nodes.
- **Cards, languages**: a card built before its language file was in (a masonry view, a cached view, a cold start of the app) is redrawn in its language once the file loads, even when it is not attached to the page yet; a language file that fails to load is fetched again (after 1, 2, 4, 8 then 16 s), and the language picked in Home Assistant is fetched at start-up with the page's.
- **Panel buttons**: the buttons and the map tools now follow the ha-* cards' style — transparent with a thin outline, the accent on hover; only the main action of each block (Update, Update all, Commit and push, Save, the confirmation of a pop-up…) outlined in the accent with its icon in it, *danger* ones the same in red, the others neutral; rounded ends (18 px) as in the cards, the changes viewer's buttons too. Same size as before.
- Folded top bar: the tab pills and the round buttons look as in the other ha-* panels — a thin grey outline at rest, the selected tab and the active button outlined in the accent (1.5 px) with the icon in the accent, without a tinted fill.

## 3.25.4 - 2026-12-10

### Fixes
- Silent devices: a Bluetooth scanner's own device is no longer listed as silent when Bluetooth is followed without the scanner's own integration (ESPHome left out, a proxy of another brand). ESPHome adds a proxy's Bluetooth address to its device, and Home Assistant registers its adapters with theirs; a scanner never advertises, so Home Assistant never counts it present. The devices holding the address of a running scanner, or of an adapter Home Assistant has an entry for, are now left out of the Bluetooth devices followed, as the Bluetooth network view already did.

## 3.25.3 - 2026-12-10

### Fixes
- **Sidebar**: the panel's icon and its badge no longer go missing on a page left open while Home Assistant restarts, is updated or reconnects. The sidebar rebuilt without a page reload is now taken up again (on reconnection, when the page comes back to the foreground, and checked every 5 seconds), and a new version of the icon module takes over on a page that ran an older one.

## 3.25.2 - 2026-12-09

### Fixes
- The page background a theme sets behind every page (`ha-panel-background`, e.g. the ha-christmas scenery) now really shows behind the panel: Home Assistant paints the custom panel's wrapper with the page color, which hid it; the panel makes that wrapper transparent.

## 3.25.1 - 2026-12-09

### Fixes
- The panel page is transparent, so the background a theme sets behind every page (`ha-panel-background`, Home Assistant 2026.12+, e.g. the ha-christmas scenery) shows behind the panel instead of being hidden by a flat color. Unchanged with themes that set no such background.

## 3.25.0 - 2026-12-09

### Features
- **Alert channels** (Settings → Notifications): each kind of alert can be sent as a persistent notification, to the module's notify actions, to both or to neither, while the monitoring, counters and history stay on. Kinds: scheduled battery reminders (**Notify now** still always answers), Sentinel recovered / attempt failed / gave up (integrations and power cycles alike; the repair is raised either way), container down / back, login refused from the Internet. Saved at once, without a reload; every channel stays on until changed, as before (#189).
- **`system_hub_alert` event**: fired for every alert, even one sent nowhere, with its kind, module, severity, title, message, the channels it went to and its details, for automations.

## 3.24.1 - 2026-12-09

### Fixes
- **Sidebar**: the panel's custom icon no longer stays blank until the page is reloaded. Home Assistant drew it in its legacy mode when the sidebar came before the icon set (first load, app resumed, panel added with the page open) and never left that mode; the icon set now fixes those icons whenever the sidebar is drawn or rebuilt, and when the page comes back to the foreground.

## 3.24.0 - 2026-12-06

### Features
- **Firmware**: ZHA, Zigbee2MQTT and deCONZ named on each Zigbee coordinator, update and device; Zigbee2MQTT's bridge shows its coordinator's firmware (its `hw_version`, EmberZNet / Z-Stack) instead of Zigbee2MQTT's own version, shown as its model; *Not checked* explained for each Zigbee integration in the list (ZHA: OTA provider or `otau_directory`; Zigbee2MQTT: its OTA page or `ota: update_check_interval`; deCONZ: Phoscon).

## 3.23.0 - 2026-12-06

### Features
- **Firmware of every device**: under the updates, every device of the networks (Zigbee, Matter, Z-Wave, Thread, ESPHome) with its firmware version and where it stands — *Update available*, *Up to date*, *Not checked* (its integration knows no newer firmware: for ZHA, no OTA provider or no image in `otau_directory`) or *No OTA update* — filtered by network. A device with no update available no longer goes unseen.

### Fixes
- Silent devices → Firmware, as its mockup: the coordinators in their own card (*Coordinators and border routers*), each tile with its network, its firmware version in full, *Up to date* or *Update available* with **Update**; **Refresh** and **Update all** in the devices' updates card.
- A radio stick (Connect ZBT-2, SkyConnect, Yellow) and the coordinator its network runs on it (ZHA's, OTBR's) are one tile, named as the stick, with the coordinator's firmware version and the stick's own update (it was shown twice, the stick without a version).

## 3.22.1 - 2026-12-06

### Fixes
- Silent devices: the **Firmware** view failed (*Unknown error*), and the weekly report's firmware line with it, when an integration gives its devices identifiers of more than two parts.
- Weekly report settings: a part that says nothing tells why — the module it needs, turned off in Modules (Firmware is part of **Silent devices**), unavailable (the reason now logged as a warning), or nothing to say yet — instead of always "Its module is off".

## 3.22.0 - 2026-12-06

### Features
- **Settings**: four sub-tabs, as in the mockups — **Modules**, **Notifications** (where each module sends its notifications, with its settings in place), **Weekly report** and **Display**.
- **Startup**: **Acknowledge** on the slower integrations' warning: they stay listed without a warning (on the tab, the Status tab and in the weekly report) until the next start. The thresholds are set in **Settings → Startup ⚙** (slower by at least 1 s and 30 % by default), and shown under the list.

## 3.21.1 - 2026-12-05

### Fixes
- Settings: the weekly report gets its own section, as designed — the day, the time and where it goes as chips, each part as a tile with what it says now, and the notification as it would read beside them; **Send a preview** uses the settings on screen, **Save** applies them without reloading System Hub. It no longer hides behind the ⚙ of Status.

## 3.21.0 - 2026-12-05

### Features
- **Updates, breaking changes**: Home Assistant Core's card lists the *Backward-incompatible changes* of the new release that concern the integrations set up here (read once per version from the release notes, not for a patch release), the others counted; **Update all** says so before installing. A Marketplace or device update whose notes speak of a breaking change is flagged.
- **Cleanup, broken references**: a second view lists the automations, scripts, scenes and dashboards pointing at an entity or a device that no longer exists, with the entity it was probably renamed to, **Edit** and **Ignore**; counted on the Status tab.
- **Startup**: a new module (System group, on by default, also turned on in existing installations) with the duration of the last starts of Home Assistant and the setup time of each integration against its usual time, the ones that got slower flagged.
- **Resources, disk forecast**: the day each disk would be full at the pace of its last 30 days of statistics, and the folders that grow the most (backups, media, share, database, logs, Purge folders; only on the configuration's disk, a network share is never walked), measured once a night; full within 30 days is to watch on the Status tab, within 7 days a problem.
- **Security, certificates**: the certificates of `/ssl`, of the http integration and of the external address with their days left; within **Certificate warning** (30 days) to watch, expired a problem.
- **Automations, inactive automations**: those that haven't run for **Inactive after** (60 days), with **Turn off** and **Ignore**, read from the automations themselves; the module now works without Automation Monitor and is on by default.
- **Silent devices, firmware**: a **Firmware** view with the coordinators' firmware and every device update (OTA), installed one at a time with **Update all**, battery devices last.
- **Maintenance mode**: pauses System Hub's notifications (not the refused logins from the Internet), the Sentinel's reloads and power cycles, the night's purge and the weekly report for a while or until ended, from the Status tab, `switch.system_hub_maintenance_mode` (with at least one module on) or `system_hub.maintenance_start` / `maintenance_stop`; a band shows it on every tab.
- **Weekly report**: a health summary sent once a week to notify actions and/or as a persistent notification (Settings → Status ⚙, off by default), one line per part with its level; **Send a preview** (`system_hub.report_send`).

## 3.20.0 - 2026-12-04

### Features
- **Security**: a **Track IP bans** setting (on by default). Off, the bans of Home Assistant are neither recorded (those recorded before are dropped), listed in Logins nor counted as a problem; refused logins are still tracked.

## 3.19.0 - 2026-12-03

### Features
- **System, Disk wear**: a tile with the share of the rated life of the host's disk (SSD / eMMC) already used, from the Supervisor sensor Home Assistant 2026.12 adds (*Disk life time*, off by default: enable it on the Supervisor's host device). Orange from 80 %, red from 90 %; a click opens the sensor.

### Fixes
- The devices of the further Versioning repositories no longer read the module device's info like a dictionary, deprecated by Home Assistant 2026.12 and removed in 2027.12.

## 3.18.3 - 2026-12-03

### Maintenance
- A user guide to get started — install, choosing the modules, a tour of the panel, recipes for the everyday tasks, dashboard cards and an FAQ — at https://juju35.github.io/ha-system-hub/, linked from the top of the README.

## 3.18.2 - 2026-12-03

### Maintenance
- README reorganised and simplified: features by panel group, one table of the modules, a reference section per module (settings, entities, actions, events), the options common to every card in one table and one short section per card.

## 3.18.1 - 2026-11-29

### Fixes
- Contrast: the panel's cards stand out from the page with a deeper soft shadow (raised cards with a thin edge in a dark theme) and their rows from the cards, as in the other ha-* panels.

## 3.18.0 - 2026-11-29

### Features
- **Silent devices, Bluetooth network**: a new view beside Zigbee, Z-Wave and Matter, offered when Bluetooth is loaded. Home Assistant and its scanners (its adapters and its Bluetooth proxies, Home Assistant merged with its adapter when that is the one scanner), each with its scan mode and connection slots in use; every Bluetooth device of the device registry under the scanner Home Assistant uses for it, its link coloured by its RSSI, dotted lines to the other scanners that hear it, the devices Home Assistant no longer counts present in red (its own delay, set by each device's advertising interval: a sensor whose reading does not change stays heard) and the addresses heard that are no device only counted. **Who hears whom** (in place of the list by router) gives a row per device and a column per scanner with the RSSI it hears it at, the scanner Home Assistant uses outlined — where a proxy is missing shows at a glance. Read from Home Assistant's Bluetooth integration when the view is shown, with the WebSocket command `system_hub/silent_bluetooth`; nothing stored, nothing subscribed to.
- **Silent devices, Bluetooth devices followed**: with **bluetooth** among the integrations followed (added to the defaults), every device with a Bluetooth connection is followed whatever its integration (Xiaomi BLE, SwitchBot, BTHome…) and filtered as **Bluetooth**: silent once Home Assistant's Bluetooth integration no longer counts it present (its own delay, set by each device's advertising interval), last heard when any scanner last heard it — a sensor whose reading does not change stays heard — and, with no signal entity, its RSSI is its last advertisement's. The list, the header and the map now agree. Where the integrations followed were changed before, add **bluetooth** in **Settings → Silent devices ⚙**.
- **Security, Acknowledge**: a banned address (or refusals from the Internet) can be acknowledged without being ignored — what it did until now stops counting as a problem in the Security tab, its sub-tab dot, the Status tab and the Security card, while it stays listed, notified and watched: a new refusal or ban after the acknowledgement counts again. **Cancel acknowledgement** undoes it; kept 7 days like the refusals. A ban of the day with no refusal kept is now listed too, to be acknowledged. WebSocket command `system_hub/security_ack`.

## 3.17.0 - 2026-11-29

### Features
- **Database, Advised configuration**: the integrations that write many states nobody reads, the ones that write the most first, each to tick and leave out of the recorder — its entities, its states a day and its lines. The lines are wildcards (`entity_globs`) only where they match no other entity of Home Assistant (disabled ones included) than the integration's own, or those already left out; whole domains for `update` and `calendar`; the rest one by one. The entities kept for their history or their statistics (`state_class`, doors, windows, motion, lights, locks, alarms, people…) are added only with **+N kept**. The block to copy carries the `recorder: exclude:` lines `configuration.yaml` already has (its `event_types` too) and the new ones, and how many states a day it saves. The panel reads it from the WebSocket command `system_hub/database_advice`.

## 3.16.1 - 2026-11-27

### Fixes
- **Panel**: a panel loaded before an update of System Hub (the page left open while Home Assistant restarted) no longer runs on unnoticed — it shows that System Hub was updated, with **Reload the page**. An old panel could drop the settings it did not know, such as turning on a new module.

## 3.16.0 - 2026-11-27

### Features
- **Purge** module (off until turned on): deletes every night the files not modified for a number of days (30 by default) in the folders chosen — `mcp_backups` by default, the configuration backups of the Home Assistant MCP server — and the sub-folders left empty. Only folders inside `/config`; the configuration folder itself, hidden folders and Home Assistant's own folders are refused. The folders are picked in a file-explorer dialog (address bar, tree, list with what each folder holds, phone layout), from the tab or the settings. A **Purge** sub-tab in Maintenance (folders, files to delete, space to free, last purge, **Purge now** once confirmed), a tile on the Status tab, the action `system_hub.purge_files` (with `dry_run`), a **Purge now** button and a **Last purge** sensor.

## 3.15.3 - 2026-11-27

### Fixes
- Tiles have the 10 px corner radius shared by the ha-* cards.

## 3.15.2 - 2026-11-25

### Fixes
- **System, disk space**: a disk whose usage sensor in % is off (System Monitor's default) now shows anyway: its usage is worked out from the space used and free of the same mount point, units converted, in the disk ring, the disk list, the disk history chart (bucket by bucket) and the Status tab's check, as the System Monitor card and the swap tile already did. A mount with its percentage sensor keeps it.

## 3.15.1 - 2026-11-25

### Fixes
- **Versioning, dashboard export**: a raw JSON copy of a `.storage` dashboard already in the export folder but not in the export's manifest (left by a script or by the standalone Git Sync) is now refreshed and taken over, instead of being skipped and no longer updated in Git. A file whose content is not that copy (a YAML-mode dashboard of the user) is still left as is.

## 3.15.0 - 2026-11-24

### Features
- **Security, a tab of its own**: Security leaves the System group for a group of its own, between System and Reliability, with its badge and four sub-tabs as the other groups: **Logins** (refused logins, exposure), **Accounts** (accounts, long-lived tokens), **Add-ons & config** (add-ons, credentials in clear) and **Outbound** (outbound connections), each with its tiles, its dot when it needs a look and its own address (`/system-hub/security_accounts`…; `/system-hub/security` opens Logins). The Status tab shows its groups in as many columns as there are (five), and the Status picture draws one bar per group. On the Status card, Security is a section of its own; a card listing `groups: [system]` still shows it.
- **Security card** (`module: security`, card and mini card): what needs a look, the worst first — refused logins from the Internet in 24 hours and the bans of that day, add-ons not protected, then administrators without 2FA, hosts new for an integration, unused tokens, credentials in clear, an external URL without HTTPS — at most `max_items` rows then **+N more**, and a line telling the rest is in order. Every row opens its sub-tab of the Security tab. Illustrated header with a padlocked shield. The mini card shows the three worst points and its detail button. Administrators only (read from `system_hub/security`).

### Maintenance
- The panel's Security tab is a module of its own (`src/system-hub-panel/security.js`), as the Status, Cleanup and Settings tabs.

## 3.14.0 - 2026-11-24

### Features
- **Security → Outbound connections**: the hosts Home Assistant Core contacts, grouped by the integration that asks (custom or core), each with its ports, connections, first and last contact. The hosts seen during the first day count as known; after that, a host new for an integration is flagged (a point to check in the tab and the Status) until marked **Known** (or **Mark all as known**); a host can be **Ignored**. Filters: new, custom only, ignored. A connection asked from no integration goes to Home Assistant when its own code asks, else to **Unattributed** (a library's background task, say). After a pause long enough to have forgotten every host, the first day counts as learning again. A tile gives the hosts contacted and the new ones. Off by default: **Track outbound connections** in **Settings → Security**.

### Performance
- Outbound connections cost nothing while off: nothing is hooked. On, only new connections are seen (kept-alive ones never come back), each costing a walk up the stack (the integration of each source file read once) and a dict update; kept in memory (500 hosts at most, 7 days), saved at most once an hour and only when something changed, no entity and nothing in the recorder. The time spent is shown under the list.

## 3.13.2 - 2026-11-24

### Fixes
- **Security**: the scan for credentials written in clear no longer flags Zigbee2MQTT's `secret.yaml` (its secrets file, without an *s*, next to its `configuration.yaml`): like `secrets.yaml`, it is left out of the scan, and its `!secret.yaml key` references were already recognised.

## 3.13.1 - 2026-11-24

### Maintenance
- The frontend source is split into ES modules: the panel in `src/system-hub-panel/` and each Lovelace card in `src/<card>/` (entry `index.js` in each), cut at their sections, with the cards' translations in one file per language (`i18n/<lang>.js`). `scripts/build-frontend.mjs` assembles them back, in their original order, into the same `frontend/system-hub-panel.js` and `frontend/cards/*.js` the integration serves; they are no longer committed. The release zip is unchanged.

## 3.13.0 - 2026-11-23

### Features
- **Buttons to choose** ([#146](https://github.com/juju35/ha-system-hub/issues/146), thanks @thomasfav28): *Reload configuration*, *Restart* and *Reboot the host* are each turned on or off in **Settings → Display → Buttons**, next to the shortcuts; all three by default, and with none of them nor any shortcut the System tab shows no button bar. On the System Monitor card, `buttons` (YAML) lists the ones `show_actions` shows (`[reload]`, `[]` for none, the shortcuts staying).

## 3.12.0 - 2026-11-22

### Features
- **Shortcuts to choose** ([#144](https://github.com/juju35/ha-system-hub/issues/144), thanks @thomasfav28): the round shortcuts next to *Reload configuration*, *Restart* and *Reboot the host* are chosen in **Settings → Display → Shortcuts** — *File editor*, *Marketplace*, *Settings* (Home Assistant's, `mdi:cog`), *Integrations*, *Logs* and *Developer tools*, each turned on or off. *Settings* joins the File editor and the Marketplace by default. On the System Monitor card, `shortcuts` (YAML) lists them in its own order (`[]` for none).

## 3.11.2 - 2026-11-22

### Performance
- Card picker: the previews are back (`preview: true`), and light. Each card's preview is drawn only once it scrolls into view of Home Assistant's card picker, which otherwise builds the preview of every card at once: until then it holds Home Assistant's state (no render, no history request, no animation). On a dashboard or in the card editor the card is drawn as before.

## 3.11.1 - 2026-11-22

### Performance
- Card picker: the cards no longer ask Home Assistant for a live preview (`preview: false` in `window.customCards`). The picker drew every card at once (history requests, animations), which made the list slow to open; it now shows each card's description instead.

## 3.11.0 - 2026-11-22

### Features
- **Marketplace Refresh card: `show_system_updates`** ([#140](https://github.com/juju35/ha-system-hub/issues/140), thanks @thomasfav28): `true` (also in the visual editor) adds a *System updates* section above the Marketplace ones — Home Assistant (Core, Supervisor, OS) and the apps first, then the device and service firmware — counted in the status pill and in `hide_when_ok`. A row opens the update's own dialog to install it (with a backup when it offers one); *Update all* stays the Marketplace's, and the panel's *Updates* tab still installs everything in one go. Default `false`, so nothing changes for existing dashboards.

## 3.10.0 - 2026-11-21

### Features
- **Marketplace Refresh card: `show_next_check`** ([#137](https://github.com/juju35/ha-system-hub/issues/137), thanks @thomasfav28): `false` (also in the visual editor) leaves *next in …* out of the subtitle, which keeps only the last check — for a phone, where the subtitle was cut.

## 3.9.0 - 2026-11-21

### Features
- **Shortcuts to the File editor and the Marketplace** ([#133](https://github.com/juju35/ha-system-hub/issues/133), thanks @thomasfav28): next to *Reload configuration*, *Restart* and *Reboot the host* — in the panel's System tab and in the System Monitor card's `show_actions` — a round icon opens the File editor (`/core_configurator`, else Studio Code Server) and another the Marketplace (`/marketplace`), with Home Assistant's own navigation. Each shows only when its panel is in the sidebar.

## 3.8.0 - 2026-11-21

### Features
- **System Monitor card** ([#131](https://github.com/juju35/ha-system-hub/issues/131), thanks @thomasfav28):
  - `gauge_style: bar` (also in the visual editor): the System section shows the CPU, RAM, disk and temperature as lines with a bar, close together like the mini card's, the used / total size before the value (it gives way on a narrow card); on the mini card, in its zoomed view. Rings stay the default.
  - `ok_color`, `warning_color` and `critical_color` (also in the visual editor): the colour of each level of the thresholds — a Home Assistant colour, an `[r, g, b]` list or any CSS colour — on the full card and the mini card.

## 3.7.0 - 2026-11-21

### Features
- **System Monitor card** ([#129](https://github.com/juju35/ha-system-hub/issues/129), thanks @thomasfav28):
  - `tap_action: none` (also in the visual editor): a click on a gauge, tile, line or pill no longer opens the entity's details; the folds, the zoom button and the reload / restart / reboot buttons still work.
  - `show_uptime`, `show_load` and `show_ip` (on by default, in the visual editor): each line of the System section can be left out; `show_uptime: false` also removes the uptime from the mini card's footer.
  - The reload, restart and reboot buttons (`show_actions`) stay on one line: when their labels do not fit (a phone), they show their icon only, the label in their tooltip.

## 3.6.0 - 2026-11-21

### Features
- Panel: past 24 px of scroll the top bar folds into one sticky bar, as on the dashboards' illustrated headers (ha-dashboard-header) — the icon, title and line, the tabs as round icon pills with their counts, the status pill and the round buttons; back at the top it unfolds. The content does not move. On a narrow panel the pills get a row of their own under the bar, the status turns to a dot and only the first round button is kept. The sub-tabs of the group shown get a row under the folded bar.

## 3.5.1 - 2026-11-21

### Fixes
- Silent devices → Z-Wave network: each node's statistics subscription is closed once only — a second message, or the timeout after the first one, no longer asks Home Assistant to close it again — and a message delivered while subscribing still closes it.

## 3.5.0 - 2026-11-21

### Features
- **Silent devices → Z-Wave network**: a third network view beside Zigbee and Matter, offered when Z-Wave JS devices are in the device registry. Each network (one per controller) is read with `zwave_js/network_status`, then each node's statistics: a node hangs from the last repeater of its last working route, else from the controller, the hops of its last two working routes drawn as the mesh between repeaters; the controller as a square, the routing nodes as circles, the others as small circles, a dead node red. Each link is coloured by the node's RSSI (green −70 dBm and over, amber −80 to −71, red below −80) and thicker when stronger; the RSSI is in the tooltip, the tree and the detail. The radio is never turned off to read neighbour tables.

## 3.4.1 - 2026-11-20

### Fixes
- Sidebar: the panel's icon no longer stays blank on a page's first load (until a reload). Home Assistant draws an icon whose set is not registered yet in a legacy mode it never leaves; the icon module now clears it and draws the icon again once the sidebar is there.

## 3.4.0 - 2026-11-20

### Features
- **Status mini card, expand button**: a 24 px round button in the top right corner of its header (smoked glass on the illustrated header), as on the Watchdog, Orphans and Git Sync mini cards, shows the full Status card's areas by group under the header and turns into a collapse button; a click anywhere else (a tap on iOS included) or leaving the page brings the compact view back. `zoom: false` removes it; `hide_ok` applies to that view and is in the mini card's editor.

### Fixes
- **Security module**: its watch on refused logins is removed with a setup that fails half-way, instead of staying behind (and counting each refused login twice after the next setup).
- **Status card, classic header** (`illustration: false`): the status pastille is round and 40 px, the same size on the mini card and the full card, as the other ha-* headers.

### Performance
- **Cards**: only the cards of the modules turned on are loaded on the dashboards; the Watchdog, Batteries, Marketplace, Git Sync and Orphans cards are no longer downloaded with their module off (such a card says which module to turn on).
- **Security → credentials in clear**: the folders left out (`www`, `node_modules`, `deps`, `.storage`, `.git`, backups…) are no longer walked at all, only skipped afterwards: a large `www` folder costs nothing.

### Maintenance
- **CI**: the version consistency check also reads the panel's version (as the Release job does), and the translations split the release makes is tried before merging (`split-frontend.mjs --check`).
- **README**: the Status card's example lists `module`, `show_title` and `show_subtitle`.
- **Brand**: `brand/logo.png` in the common style, and the Home Assistant logo row under the repository's logo in the README.

## 3.3.1 - 2026-11-19

### Fixes
- **Top bar, as the other ha-* panels**: a neutral wall (day and night) and the wooden floor on every tab, the status carried by the round badge and the pill; the title at 20 px; Refresh and Settings as frosted round buttons at the right, centred on the wall, the scene left of them (hidden on a phone). The cog opens the Settings tab, or the tab's own settings where it has some.
- **Top bar buttons**: Refresh and a module's settings work again from the top bar (3.3.0 moved the banner out of the area listening to clicks).
- **Tabs**: every tab in medium weight, as in the other panels.

## 3.3.0 - 2026-11-19

### Features
- **Panel, the illustrated banner as the top bar**: the blue bar with the title gives way to the tab's illustrated banner, full width, with the menu button before its icon (on Status, its points to check, pill and versions; on a module, its own banner, status pill and buttons), as in the other ha-* panels. The tabs sit under it on the page's background, the active one underlined, their badges tinted. The content of each tab is unchanged. **Hide the top bar** now hides the banner and keeps the tabs.

## 3.2.1 - 2026-11-19

### Fixes
- **Hide the top bar**: the bar no longer shows for a moment on load before going; the choice last seen in the browser applies from the first paint, until the settings are read.

## 3.2.0 - 2026-11-19

### Features
- **Settings → Display → Hide the top bar**: the bar with the title and the menu button above the tabs can be hidden for everyone, or only for users who are not administrators (the panel is only open to administrators for now: that choice applies if it is opened to others). The tabs then sit at the top; on a phone, the menu button moves beside them.

## 3.1.0 - 2026-11-18

### Features
- **Versioning, the changes viewer as its mockup**: Versioning's illustrated banner as its header (the branch, the files changed as its pill, what is left to push, a round close button in its corner); the changed files, lines added, lines removed and last push as tiles; the files as filled rows with their round A/M/D badge, the selected one tinted and outlined; the diff in a filled panel. At its foot, the commit message, **Write with AI** and **Commit and push**: a commit is written and sent from the viewer, its message shared with the tab's field. On a phone, the files as chips above the diff and the tiles two by two.

## 3.0.0 - 2026-11-18

### Features
- **Panel, as its mockups**: what opens a tab (its tiles, actions, rings) now sits in the header card, under the illustrated banner and the sub-tabs. Tiles and list rows are filled and rounded with a round icon (neutral when all is well), the rows of a problem tinted and outlined, buttons are pills and list titles uppercase; the System tab's rings are tiles and its charts' titles the sections'.
- **Status tab**: the header says how many points need a look, with the critical and to-watch counts as its pill and a dot per area; the score and the counts are tiles; the critical areas come next under *To handle first*, each with **View** to open its tab; then a compact tile per area in four columns by group, each group with its worst tone and its count. The large score ring and emblem are gone.
- **Every tab, as its mockup**: the page as wide (1180 px), rows and tiles denser, status pills with their dot; **Refresh** and the module's settings as round buttons in the banner's corner, the scene beside them as in the mockups; sections side by side where the mockups put them (Security, Sentinel's power cycles and recent reloads, Backups' locations and last 30 days).
- **Settings tab**: a card per group, two by two, each module a filled row with its round icon, switch and settings (a group with a module's settings open takes the whole width).
- **Consistency across the tabs**: one look for the segmented choices (the one picked raised on a filled track), search fields and lists as filled pills, round icon buttons; every tab's module settings in the banner's corner (Versioning and the Marketplace included); the battery groups' titles as the other sections'.
- **Database**: each device and table with its checkbox, its bar beside the name and its counts small at the right; **Settings**: the modules turned on and how to order the tabs in the banner; **Resources**: compact 64 px rings; round icons in their tone itself; *To handle first* keeps the first details of each area.
- **Icons centred**: in Home Assistant, an icon sat a few pixels high in its round badge (an inline `<ha-icon>` on the text's line); every icon is now a box of its own, centred. The screenshot script draws `<ha-icon>` as Home Assistant does, so its shots show it.
- **Cards, icons centred** too (checkmarks of the selection boxes, badges, buttons); the screenshot scripts draw `<ha-icon>` as Home Assistant does.
- **Mini cards**: folded, a card ends on its banner's ground strip (no blank band under it); a chip that does not fit on the banner's line is left out instead of being cut (the full view has them all).
- **Orphan Entities card**: the *Used by N* badge sits in its row, at its right, so every row has the list's width.
- **Sub-tabs**: as the heating card's zones — each icon in its module's tone, the tab shown underlined in that tone, with the header card's margins.
- **Containers & process**: each container by its name (*Matter Server*), the container and its image under it in monospace, its state as the last pill.
- **Silent devices**: the views and the integration filters on one row, the devices in their card with what *silent* and *weak* mean under them, **Device** and **Ignore** as icons.
- **Batteries**: *By level* shows what to replace beside the batteries that are fine.
- **Logs**: one row per integration — its round icon, its name, the first message's count, time and logger, *Frequent* when it reaches the threshold, its count, **Reload** and **Ignore** — then each message in its box (its source file in the tooltip).
- **Updates tab**: kept as tiles, in the new style — filled, rounded, each group (Home Assistant, add-ons and devices; Marketplace) in its own card under an uppercase title; an initial's logo is round.

## 2.13.0 - 2026-11-18

### Features
- **Panel: the cards' illustrated look**. Each tab opens on a header drawn like the ha-* cards (ha-room-card, heating, safety…): the module's icon in a frosted badge, its name and its status as a pill with the details under it, on a wall with a floor and a scene at the right — a rack of servers, containers on a crane, a vault, a wall screen with the health score… — whose look follows the module's status (blinking LEDs, a beacon turning on the Status tab when something is wrong). While updates install, the Updates header says which one of how many and a delivery truck comes to its shelves. The Status tab's wall takes the overall tone, and its screen shows the score and one line per group. The night picture follows Home Assistant's dark theme; the scenes stop moving with *reduce motion*. The sub-tabs sit under the header, buttons are pills, icons round and the section titles uppercase. Nothing else changes: the same tabs, data, actions, install progress and diff viewer.
- **Updates tab**: a Marketplace card or theme without a picture shows a dashboard or a palette icon, round and in the tone of its release (patch, minor, major), instead of its initial; a Marketplace integration without a picture shows its logo from Home Assistant's brands. The panel's Marketplace updates carry their repository's `category`.

### Maintenance
- **Screenshots**: the screenshot script records each tab's animated header as a GIF, light and dark (the Status tab critical, to watch and all good, the Updates tab installing), shown in the README; the panel's shots get the night picture of the dark theme.

## 2.12.1 - 2026-11-18

### Fixes
- **Updates tab**: the install progress card's bar and percentage now show the progress of the whole run (the updates done plus the share done of the current one) instead of starting over at each update; the current update's own percentage stays on its card (#109).

## 2.12.0 - 2026-11-18

### Features
- **Updates tab: install progress** instead of a bare spinner (#109). While installs run, a progress card says *Backing up Home Assistant…* during the backup before installing, then *Installing 2 / 5: name* — for the Marketplace's **Update all**, one card's **Update**, and the tab's **Update all** (Marketplace repositories and the other updates counted together) — with the share done of the current update when its entity reports it (`update_percentage`), else a moving bar. Each card being installed shows its percentage next to its button and a thin bar along its bottom; the next Marketplace updates in the queue say *Waiting*. The progress follows the update entities live, and the state is read every 2 seconds while the installs run. The Marketplace status sensor gains the `install_total` and `backing_up` attributes.

## 2.11.1 - 2026-11-18

### Fixes
- **Updates tab**: a Marketplace update that could not be installed is now reported. *Update* on an update card and *Update all* wait for the installs to end, so the error shows next to the buttons instead of a success toast, and the updates whose install failed (after the retries, including those started by the automatic updates) are listed with their error, as on the Marketplace refresh card (#101).

## 2.11.0 - 2026-11-18

### Features
- **Illustrated header on every module card**, as on the Status cards: the Watchdog, Batteries, Marketplace, System Monitor, Git Sync, Orphans and Automations cards (and their mini cards) open on a 90 px header with a small animated scene of their own, drawn like the Status one — the main piece in the colour of the card's status (the shield, the battery, the store, the gauge, the branch head, the puzzle, the robot) with what it watches around it on dashed links (integrations being reloaded, the other batteries, updates, CPU and charts, commits, loose entities, triggers and actions), over the concrete floor; the top right corner stays clear for the header's buttons (check now, notify, details, zoom…), which become small frosted buttons. Night with a dark Home Assistant theme; `illustration_theme: day | night` forces it, `illustration: false` keeps the classic header. Both options are in each card's visual editor (labels from the integration's translations, in every language). Reduced motion stops the animations.

## 2.10.4 - 2026-11-18

### Fixes
- **Database tab**: the growth chart reads the size statistics with the recorder's `information` unit class, so Home Assistant no longer logs `not a valid option at 'units.data_size'. Got 'B'` each time the panel opens, and the chart shows again.

## 2.10.3 - 2026-11-18

### Fixes
- Hidden cards (`hide_when_ok`, `hide_when_empty`) no longer leave an empty slot in a sections view; they stay visible in the card editor preview.

## 2.10.2 - 2026-11-18

### Fixes
- Illustrated header: `auto` now follows the Home Assistant theme alone — a light theme keeps the day picture after sunset, a dark theme still shows the night one.

## 2.10.1 - 2026-11-17

### Fixes
- **Database module**: no more `Unable to remove unknown job listener` error in the log when the module stops (reload, disable, restart) after Home Assistant has started — the first read now waits for the start with `async_at_started`, whose unsubscribe stays safe once fired.

## 2.10.0 - 2026-11-17

### Features
- **Illustrated header on the Status cards.** `system-hub-card` and `system-hub-mini-card` (`module: status`) open on a 90 px animated banner: a home server's dashboard (host, health score ring, containers, batteries, updates, watchdog), each part in the colour of its Status area, over a 10 px concrete floor, with the title on the left and a server icon in the colour of the status (green, amber or red). Night picture when `sun.sun` is below the horizon or the theme is dark, forced with `illustration_theme: day | night`; `illustration: false` keeps the classic header. Both options are in the visual editor of both cards, translated in every language; animations stop under `prefers-reduced-motion`.
- **Status pill right after the title** on the Status cards (the health score, its dot in the status colour; the score left the subtitle) and on the Automation Monitor, Watchdog, Orphan Entities, Batteries, Git Sync, System Monitor and Marketplace Refresh cards (always with its coloured dot). On every card the pill sits on the title row only when the whole title and its whole label fit there (measured, in every language); otherwise on its own line under the subtitle (then kept to one line), and only its dot when even that does not fit, or on a card 200 px wide or less. The compact System Monitor mini card shows its pill again, red with the number of stopped processes when its icon turns red.
- **Mini cards**: the expand / collapse button sits in the card's top right corner (24 px, round), the header's other buttons (refresh, check, scan, full screen, notify) on the same top line at its left.

## 2.9.0 - 2026-11-17

### Features
- **Database volume, MariaDB / MySQL and PostgreSQL included.** The Database tab now shows the size of an external database too — the schema's for MariaDB / MySQL (`information_schema`), the database's for PostgreSQL (`pg_database_size`) — so the size limit, the Status tab and the sidebar count work whatever the engine.
- **A size sensor to follow the growth.** `sensor.system_hub_database_database_size` (bytes, shown in MiB, its engine in the attributes) is read every 15 minutes, so the recorder keeps its history and statistics; the tab shows the growth over the last 7 days with the line of the last 30, and the System tab shows the size even without the File Size integration.
- **The tables and the space to free.** The tab lists the database's tables, the biggest first, with their rows (estimated by MariaDB / MySQL and PostgreSQL) and their size, and tells how much a **Purge and repack** would free (SQLite's free pages, MariaDB / MySQL's free space).

## 2.8.3 - 2026-11-15

### Maintenance
- Document the sidebar count badge in the README, with a light and dark screenshot of the sidebar entry.
- Document the Status health score in the README, with a light and dark screenshot of the hero ring at a mid score.

## 2.8.2 - 2026-11-15

### Fixed
- **Sidebar badge no longer pushes the panel label out of line.** Home Assistant's recent sidebar places the collapsed badge over the icon with a `ha-svg-icon + .badge` rule, but a custom panel's sidebar icon is an `<ha-icon>`, so the rule did not match and the badge sat in the leading slot and shifted the "System Hub" label to the right when the sidebar was expanded. The badge is now positioned over the icon by the integration itself, so the label stays aligned with the other panels.

## 2.8.1 - 2026-11-15

### Fixed
- **The sidebar count badge now appears on the recent sidebar.** Home Assistant's recent sidebar draws each item as an `<ha-list-item-button>` whose address is a property, not an attribute, so the badge was never placed and nothing showed. The item is now found by its id, and the badge mirrors Home Assistant's own notifications count — a mark over the icon when the sidebar is collapsed, a number at the end of the row when it is expanded — in the Status tone.

## 2.8.0 - 2026-11-15

### Features
- **A count of the points to check on the sidebar.** The System Hub item in the sidebar now carries a badge with the number of points to check — the same count as the Status tab's hero (critical, to watch and info together), like the notifications count. It takes the overall tone, the same colour as the Status emblem it sits beside (green when healthy, amber to watch, red for a problem), and disappears when there is nothing to check. It is read for every administrator every 5 minutes, even with the panel closed.

## 2.7.1 - 2026-11-14

### Fixed
- **Network map: names and nodes keep their size when zooming.** Zooming in spreads the nodes apart without enlarging the shapes, the names or the arrows; zoomed out, the rooms then the end devices' names are left out (the device pointed at, picked, found or silent keeps its name). A small network is no longer blown up to fill the map.
- **Arrows in colour** in every browser (they were black where the browser does not take the line's colour), halfway along each link.
- **End devices round their parent**: a crown, past 8 of them two columns on its left and right with the routers on an arc above, the names on the outer side; the coordinator's and a network's name centred under it, a few devices on an arc above. Several Matter networks stay together, and a large network no longer piles its devices and names on its network.

## 2.7.0 - 2026-11-14

### Features
- **The network map made interactive**, in the spirit of Home Assistant's Matter map. The Zigbee and Matter networks of the Silent devices tab are laid out as a graph of forces over the whole width, each node with its name and room beside it (since when, for a silent one); the coordinator and the networks as squares, the routers as circles, the end devices as small circles. Each link points to the parent, thicker when its LQI is stronger, dashed for an end device. The wheel zooms and a drag moves the map; the pointer over a node leaves it and its neighbours standing out and shows its details (role, status, LQI, parent, model, room). A **Search** field fades the other devices; buttons read again, fit to the screen, show or hide the names and keep only the silent devices. The tree by router is now **List by router**, folded under the map; the details of a device show once it is clicked.

## 2.6.0 - 2026-11-14

### Features
- **Zigbee and Matter networks in the Silent devices tab.** Beside **List**, **Zigbee network** and **Matter network** (offered when such devices are in the device registry) draw the network as a map beside a tree by router. The map puts the coordinator (or each Matter network) in the middle, the routers around it and their devices beyond, each link coloured by its LQI, the mesh between routers dotted; a silent device is red, on a dashed line to its last parent. The tree gives each router and device its LQI or, when silent, since when. A device picked on the map or in the tree is shown on both and detailed below: role, room, last heard, parent and LQI, battery, **Device** and **Ignore**. **Silent only** keeps the silent devices and the routers they hang from; **Read again** reads the network again (by itself after 5 minutes). Zigbee comes from ZHA (`zha/devices`) or Zigbee2MQTT (its network map, asked on the default `zigbee2mqtt` base topic); Matter gives no neighbour table, so each node is shown under its network (Thread, Wi-Fi, Ethernet), a bridge's devices under it.

## 2.5.2 - 2026-11-14

### Fixed
- **Each tab opens in its default state.** What was typed, chosen or sorted in a tab stayed there when coming back to it after another tab. Leaving a tab now clears its search fields and filters (Cleanup, Batteries, Silent devices), its selections (Database devices and entities, Cleanup entities and devices), its folds and "show all" lists (Database, Automations, Cleanup, Versioning files), the Batteries view (back to by level, no longer remembered by the browser), the curves' periods, the commit message, the stock form, **Back up before installing**, the repository shown, the questions and the messages; a module's settings form left open in the Settings tab is closed. What was read and the actions still running are kept.

## 2.5.1 - 2026-11-14

### Fixed
- **A group's tab opens its first sub-tab.** Going back to a group (System, say) showed the sub-tab last shown in it (Database) instead of its first one (Resources). A group's tab now always opens its first sub-tab, also when clicked again while one of its sub-tabs is shown; the sub-tabs and the Status tab's tiles still open the tab they name.

## 2.5.0 - 2026-11-14

### Features
- **Database tab by device.** The list shows the devices that wrote the most states in 24 hours, the states of their entities added up (an entity without a device on its own row), with their room, how many of their entities wrote, their share and how many the recorder already leaves out. A device unfolds to its entities that wrote the most (10 at most, then how many more), each with its count and share. Ticking a device picks all its entities that wrote, the ones not shown included (half ticked when only some are); its entities can also be picked one by one, for **Purge their history** and the `recorder: exclude:` lines.

## 2.4.0 - 2026-11-14

### Features
- **Reload, restart and reboot from the System Monitor card** ([#82](https://github.com/juju35/ha-system-hub/issues/82), thanks @Matssa56): `show_actions: true` (also in the visual editor, off by default) adds **Reload configuration**, **Restart Home Assistant** and **Reboot the host** at the bottom of the full card (`module: system`) and of the mini card's zoomed view, for administrators only. Each is confirmed in the card itself; the restart checks the configuration first and is refused while it is invalid, as in the panel. Until now, these buttons were only in the panel's System tab.
- **Reboot the host** in the panel's System tab too, next to **Restart Home Assistant**: with Home Assistant OS or Supervised only (`hassio.host_reboot`), confirmed first.

## 2.3.5 - 2026-11-14

### Fixed
- Visual editors completed. Automation Monitor cards: the `failed_entity` and `linked_entity` sensors can be picked; the mini card's editor also offers the full card's options its detail view uses (`expand_failed`, `expand_linked`, `show_details`, `show_controls`, `max_items`). Battery Monitor cards: `expanded` and `csv_button` are in the editor. System Monitor Mini Card: `show_system`, `show_disk` and `show_processes`, used by its zoomed view, are in its editor.
- Status mini card editor: `show_title`, `show_subtitle` and `hide_ok`, which change nothing on its single line, are no longer offered.

## 2.3.4 - 2026-11-13

### Features
- **Updates tab: the projects' icons.** An update of one of juju35's projects without a picture of its own (the Lovelace cards, which have no brand icon) shows its project's icon, the round badge of the showcase site in its accent colour, instead of its initial; the renamed repositories are known by their former names too. An integration keeps its brand icon, the project's icon taking over if it does not load. Other repositories keep their initial.
- **Updates tab: the integrations' logos.** An update without a picture of its own (the firmware of a Zigbee device, through ZHA or MQTT, say) shows the logo of its integration from Home Assistant's brands, instead of its initial (kept if the logo does not load).

## 2.3.3 - 2026-11-13

### Fixed
- Folding back on a tap elsewhere now works on iOS (Safari and the companion app): a tap on something that is not clickable sent no click to the page, so the detailed view of the mini cards, the unfolded lists and processes, and the Automation Monitor popup stayed open. The press and the release are caught instead; a slider dragged out of the card and a scroll do not fold anything.
- Leaving the card (another dashboard view, a conditional card hidden) brings it back in its default state.
- Clicks lost under an update: Home Assistant updates the card several times a second, and an update that rewrote the card between the press and the release replaced the element pressed, so that the click landed on the card itself and did nothing. The card is no longer rewritten while a press is in progress; the pending update is drawn at the click, or right after the release.
- Focus ring after a mouse click: the focus was put back on the clicked element after each update, which drew the focus ring. It is now kept across updates only for the keyboard (and in a text field).

## 2.3.2 - 2026-11-13

### Fixed
- **Occasional errors in the log lowered the status**: on the Status tab (and so the score, the sidebar icon and the status cards), any error of the last 24 hours made the Logs area orange. Only frequent errors are now a problem: an integration with at least **Errors that make a problem** of **Settings → Logs ⚙** (10 by default) in 24 hours turns the area red, with its errors and integrations alone; below it, the area stays in good health, **No frequent errors**, with the occasional errors counted in its details. The Logs tab still lists every error.

## 2.3.1 - 2026-11-13

### Fixed
- **Every other tab took two clicks (or taps)**: since 2.0.2, the route Home Assistant gives back after a tab chosen was kept and applied again at the next drawing, which brought that tab back over the one just chosen. It is now applied once, and a tab chosen in the panel always wins. Checked in a real Home Assistant, on a phone and on a computer.

## 2.3.0 - 2026-11-12

### Features
- System Monitor cards (#74): the CPU temperature gets its 24 h curve behind its gauge (and its bar on the mini card), like the CPU and RAM, on a 0–100 °C scale (212 °F in Fahrenheit); `show_disk: false` (also in the visual editor) removes the disk gauge of the System section when the Storage section already shows it.

### Documentation
- Using only the Lovelace cards (#73): the cards are served by the integration, so System Hub must stay added; add it with every module turned off to use only the cards (nothing monitored, no entity). Said in the integration's setup form, in every language, and in the README's Lovelace cards section, with how to hide the sidebar item.

## 2.2.0 - 2026-11-12

### New
- **Security: add-ons allowed unprotected.** An add-on that needs its protection mode off (an SSH terminal, say) can be allowed, with **Allow** in the add-ons of the Security tab (saved at once, no reload) or in **Add-ons allowed unprotected** of **Settings → Security ⚙** (the installed add-ons by name). It stays listed, marked **Allowed**, with **Withdraw**, and is no longer a problem on the Status tab, the sidebar icon and the status cards; its other flags (full hardware access, host network) are still shown.

## 2.1.0 - 2026-11-12

### Features
- `show_title` and `show_subtitle` options (also in the visual editors) hide a card header's title and its subtitle, separately, for a card placed under a section heading of its own (asked in juju35/ha-vehicle-card#72): System Monitor, Integration Watchdog, Marketplace, Orphan Entities, Automation Monitor, Git Sync and System Hub (status) cards; the Batteries card gets `show_title`.

## 2.0.2 - 2026-11-12

### Fixed
- **The panel went back to the Status tab by itself**, after an action that changed the status (a problem fixed, a message ignored, a token revoked…): to change the sidebar icon, System Hub registered its panel again, and Home Assistant built the open panel again, on its first tab. The icon now changes in each browser only (the status it reads, kept by the browser for the next page), and the panel is never registered again for it. It also went back to it with no action at all: Home Assistant gives the panel its route again at each of its updates, and that route was still the address the panel was opened with, as a tab chosen in the panel did not tell it. Home Assistant is now told of each tab chosen, and the panel only follows a route that changed.

## 2.0.1 - 2026-11-12

### Fixed
- **Settings: saving the Sentinel settings failed with "[object Object]"** ([#63](https://github.com/juju35/ha-system-hub/issues/63), thanks @tschoiss): the *Pause entity*, when none was chosen, was sent back empty and refused by Home Assistant. An empty field (null, or an entity or device picker cleared) is now left out, as in Home Assistant's own forms, and the Sentinel no longer suggests an empty pause entity; a form refused anyway shows each error under its field instead of "[object Object]", and no error message anywhere in the panel shows "[object Object]" any more.
- **Sidebar icon slow to show**: drawn before its icon set was loaded, it stayed blank until the sidebar was drawn again (its redraw changed the wrong element). It is now drawn again as soon as the set is loaded, the status is read 5 seconds after the page instead of 20, and the last status is kept across restarts, so the sidebar shows it at once.
- **Cards in sections**: a module's card whose file was still loading took the whole width (and a mini card a single row) until the page was reloaded; it now asks for the size its card asks for.
- **Panel**: the database count and the security scan no longer hold up the panel when it opens; it is drawn at once, then again once they are read.
- **Security**: refused logins from the Internet make one persistent notification, replaced by the latest, instead of one per address (a scan from many addresses piled them up); the notify actions chosen still get each one. `!input` (a blueprint's input) is no longer taken for a credential in clear.
- **Updates**: a release link that is not a web address is not offered as a link.

## 2.0.0 - 2026-11-12

### Breaking changes
- **One card and one mini card**: `custom:system-hub-card` and `custom:system-hub-mini-card`, `module:` picking what they show (`status` by default, `system`, `watchdog`, `marketplace` — card only —, `batteries`, `git_sync`, `automations`, `orphans`). The options of each module's card stay the same. The 13 types before 2.0 (`custom:battery-monitor-card`, `custom:integration-watchdog-mini-card`…) no longer exist.
- **Migration at every start**: the cards of the dashboards edited from the UI are moved to the new type and their module, wherever they are (a view, a section, a stack, a conditional card, a popup), their options kept; each dashboard changed is saved first in `.storage/system_hub.dashboards_backup`. A dashboard written in YAML is not rewritten (its comments would be lost): a repair lists its cards to change, and goes away once none is left.
- **Device names** in the language of Home Assistant and with the new module names: **System Hub Sentinel**, **Updates**, **Versioning**, **Cleanup** (Containers and Batteries unchanged). The entities of an existing installation keep their IDs; a new installation names them after the device (`sensor.system_hub_sentinel_…`). A device renamed by hand keeps its name.

### New
- **Status cards**: `system-hub-card` shows the **Status** tab — the emblem, the points to check, the score, each area by group (a click opens its tab in the panel); `groups:` keeps some groups, `hide_ok:` hides what is fine. `system-hub-mini-card` puts it on one line, with a dot per area to look at. They read the status as the panel and the sidebar icon do, so all three agree. Administrators only.
- **Visual editor**: the module first, then the options of its card.

## 1.10.0 - 2026-11-12

### New
- **Security** module, in the **System** group (Resources · Containers · Database · Security):
  - **Refused logins** over 7 days by address (Internet or local network, how many, the last one, banned or not), recorded as Home Assistant logs them; **Ignore** an address. Each refusal from the Internet makes a notification (once an hour per address, also to the notify actions chosen), which can be turned off.
  - **Accounts** with their role, 2FA, local login only, last activity and sessions.
  - **Long-lived tokens** with their last use and where from, the unused ones flagged (90 days by default); **Revoke** from the panel, asked first.
  - **Exposure**: external URL over HTTPS, trusted proxies, IP ban, Home Assistant Cloud.
  - **Add-ons** not protected, with full hardware access or on the host network (Home Assistant OS and Supervised).
  - **Configuration**: credentials written in clear in the YAML files (the file, the line and the key, never the value).
  - On the **Status** tab, a problem for refusals from the Internet, recent bans and add-ons not protected; to watch for administrators without 2FA, credentials in clear, an external URL without HTTPS and unused tokens. No entities of its own; on by default.

## 1.9.0 - 2026-11-12

### New
- **Logs** module, in the **Reliability** group (Logs · Sentinel · Automations): Home Assistant's log grouped by integration. The errors and warnings, by level (errors, warnings, all) and period (1 h, 24 h, since start), the most errors first; each message with how many times it came, when, its logger and source, its traceback; **Reload** the integration, **Ignore** a message (saved at once, no reload), **Full log**, **Clear the log** (asked first). On the **Status** tab, the errors of the last 24 hours, a problem from **Errors that make a problem** (10 by default) for one integration. No entities of its own; on by default.
- **Database** module, in the **System** group (Resources · Containers · Database): the recorder's database. Its size (SQLite) against **Size that makes a warning** (2 GiB by default), the retention, the states written in 24 hours and the engine; the entities that wrote the most in 24 hours with their share; tick some to **Purge their history** or copy the `recorder: exclude:` lines for `configuration.yaml`; **Purge and repack**. On the **Status** tab, the size, the retention and the top writer. No entities of its own; turn it on in **Settings**.
- **Sidebar icon**: the **Status** tab's emblem, its badge following the status (pulse, **!**, **×**), instead of a generic icon.

## 1.8.0 - 2026-11-12

### New
- **Silent devices** module, in the **Devices** group (Silent devices · Batteries · Cleanup): the devices of ZHA, Zigbee2MQTT (MQTT), Z-Wave, Matter, ESPHome and deCONZ not heard from for a while, then the weak signals. A device was last heard when one of its entities last reported a state, even an unchanged one; it is silent beyond **Silent after** (24 h by default, one value on a battery and one on mains) or with every entity unavailable; its signal is weak with an LQI below 50 or an RSSI below −80 dBm. Each one with its room, its integration, when it was last heard, its signal and its battery, **Device** and **Ignore** (saved at once, no reload); a filter per integration. On the **Status** tab, the silent devices to watch and the weak signals to know. Settings: the integrations followed, the hours on a battery and on mains, the devices ignored. No entities of its own; turn it on in **Settings**.

## 1.7.0 - 2026-11-12

### New
- **Backups** module, in the **Maintenance** group: Home Assistant's own backups at a glance. The last successful automatic backup, the next one, the size of the last one and the locations up to date; each location (local, network storage, cloud…) with its last copy, the backups it keeps and its error; the last 30 days, a square per day with a backup; the 10 latest backups, each opening its page in **Settings → Backups**; **Back up now** runs Home Assistant's automatic backup. On the **Status** tab, a problem when the last attempt failed, and to watch when a location fails or the last success is older than **Alert after** (**Settings → Backups ⚙**, 3 days by default). It needs the Backup integration and has no entities of its own; turn it on in **Settings**.

### Changed
- **Updates** tab: the updates outside the Marketplace in one grid instead of a section each, every card saying what it is (Core, Supervisor, OS, Add-on, Device · its entity); the count at the top covers the Marketplace too and fits on one line (`Available: 6 · Up to date: 34`, the detail by kind in its tooltip); the Marketplace's own button reads **Update the Marketplace (3)**, next to **Update all** at the top.

## 1.6.0 - 2026-11-12

### New
- **Updates** tab: every update, not only the Marketplace's. **Home Assistant** (Core, Supervisor, OS), **Add-ons** and **Devices and services** (every other update entity: the firmware of a Zigbee, ESPHome or Matter device, an integration's software…) come first, a card each with its versions, the size of the change, the start of its release notes and what it restarts. **Install** asks first and runs Home Assistant's `update.install`, with a backup first when **Back up before installing** is ticked and the update can make one; the box starts as the Updates settings' **Back up before installing**. A line counts the ones up to date. The Marketplace repositories follow, as before.
- **Update all** at the top of the **Updates** tab, asked first: every update of the tab one after the other — the Marketplace repositories, the add-ons, the devices and services, the Supervisor, then Home Assistant itself last as it restarts (Core, or OS when Core is up to date; with both, OS is left for afterwards).
- **Status** tab: the **Updates** tile counts the add-ons and devices too, not only Core and OS.

## 1.5.0 - 2026-11-12

### Changed
- **Panel in four groups**: under the toolbar, **Status**, **System** (Resources, Containers), **Reliability** (Sentinel, Automations), **Maintenance** (Updates, Versioning), **Devices** (Batteries, Cleanup) and **Settings**, instead of a tab per module. A group shows only when one of its modules is turned on; with two or more, they are sub-tabs under it, and the group's tab has a badge with how many of them need a look, in the colour of the worst. The address still names the module (`/system-hub/watchdog`), or a group for its first module (`/system-hub/devices`).
- **Status** tab: the tiles are grouped under the name of their group.
- **Settings**: the modules by group; ↑ ↓ move a group, the handle ═ orders the modules inside it. The order saved before is kept, each module brought next to the others of its group.
- **New names**, in every language: **Watchdog** is now **Sentinel**, **Marketplace** is **Updates**, **Git Sync** is **Versioning**, **Orphans** is **Cleanup**, the **System** tab is **Resources**; **Automations** and **Batteries** are translated. Only the names shown change: the modules' ids, options, entities, actions and cards stay the same.

## 1.4.1 - 2026-11-12

### Fixed
- **Uptime** in French (also Italian and Polish): the **System** tab's tile, the **Status** tab and the System Monitor card read "En marche depuis 22 h 10", which looks like the time of the last boot. They now read **Temps de fonctionnement** (`22 h 10 min de fonctionnement` on the **Status** tab).

## 1.4.0 - 2026-11-11

### New
- **System Monitor cards: sensors of your choice** ([#55](https://github.com/juju35/ha-system-hub/issues/55), thanks @Matssa56): `entities` sets the sensors for the CPU, temperature, RAM, swap, load and last boot (also in the visual editor, under **Sensors of your choice**), for disks (a usage % sensor, or used and free ones, by the name to show) and for network interfaces (download and upload rates, address). They replace the sensors found for the same value, disk or interface and are added to the others; without System Monitor, the cards show them alone.

## 1.3.1 - 2026-11-11

### Fixed
- **Home Assistant's version** on the **Status** tab and the **System** tab's version tile on an instance in another language than English: the Supervisor's update entities are found by their unique id, not by their English entity id (`update.home_assistant_core_mise_a_jour` in French). Without the Supervisor (a container or a Python install), the version running is shown, without an update to tell.
- **Uptime** on the **Status** tab and the **System** tab: System Monitor's last boot, an uptime without a translation key since Home Assistant 2026, was no longer recognised.

### Changed
- **Status** tab: the emblem beside the score is now drawn after System Hub's logo, larger (the house and its hub in the colour of the score, with a badge: a pulse, `!` or `×`), instead of a house with a heart.

## 1.3.0 - 2026-11-11

What the integrations System Hub replaces could do and System Hub could not yet.

### New
- **Git Sync, several repositories**, as the former Git Sync integration had one entry per repository: **Settings → Git Sync ⚙ → Add a repository**, **Another repository** (its repository settings, then its own options) and **Remove repositories**. Each further repository has its own device (**System Hub Git Sync (folder)**), entities named after its folder, repairs and saved state; the first one keeps the module's entities. The actions take an optional `repository` (path or id): without it, commit and push, pull and the export run on every repository, the others on the first one; the response keeps the first repository's result at its top and lists each one's in `results`. The panel's **Git Sync** tab has a chip per repository and the **Status** tab shows the one most in need of action; the card's actions run on the repository it shows. Turned on next to the former Git Sync, the module takes over every one of its repositories, not only the configuration folder's.
- **Automations**: settings to leave devices and entities out, as the Automation Monitor cards' `exclude_devices` and `exclude_entities`: **Ignored devices** (their unavailable linked entities and the failed automations attached to them) and **Ignored entities** (entity ids, or patterns with `*` and `?`, case-insensitive). They are left out of the tab, its counts and the Status tab; while some failures are left out, **Clear all** clears only the ones listed. In **Settings → Automations ⚙** or with ⚙ in the tab.
- **Restart Home Assistant** and **Reload configuration** at the top of the panel's **System** tab, each confirmed in a dialog. The restart checks the configuration first, as Home Assistant's own dialog does, shows the errors and is refused while it is invalid; the reload reads again every YAML configuration Home Assistant can reload (`homeassistant.reload_all`).
- **Configure** on the integration's page opens System Hub's settings as a menu, the same as the panel's **Settings** tab (it only pointed to the panel before).

### Improved
- **Home Assistant 2024.12 or newer**, as the integrations System Hub replaces, instead of 2026.11: only the **Marketplace** module needs 2026.11 (it is not offered without the Marketplace). Before 2026.11, System Hub is added as a custom repository of HACS. A CI job runs the tests on Home Assistant 2024.12.

## 1.2.0 - 2026-11-11

### New
- **Automation Monitor cards** (`custom:automation-monitor-card`, `custom:automation-monitor-mini-card`) served by System Hub, as the System Monitor cards: ha-automation-monitor-card is archived. Remove its dashboard resource so the cards are not registered twice.

## 1.1.1 - 2026-11-11

### Changed
- **README**: the Status tab as the main screenshot.
- **Processes that may be stopped**: chosen in **Settings → Containers & process ⚙**, with the processes they concern, instead of the System settings. Those saved there by 1.0.3 still apply, and move once the Containers & process settings are saved.

## 1.1.0 - 2026-11-11

### New
- A module turned on for the first time takes over the settings of the standalone integration it replaces, so that nothing has to be set again ([#49](https://github.com/juju35/ha-system-hub/issues/49), thanks @FredM67): Watchdog (ignored integrations, power cycles…), Marketplace Refresh, Battery Monitor and Orphan Entities (ignored integrations and entities). Git Sync's repository form is filled with the standalone integration's repository, remote, SSH key and author, and its schedule, export and notification settings are kept (the configuration folder's repository when it had several). A module already set keeps its settings.

### Improved
- **README**, *Migrating*: the standalone repositories are archived, raise a repair while they run next to System Hub, and their settings are taken over.

## 1.0.3 - 2026-11-11

### New
- **Status tab**: a Home Assistant home beside the score, with the colour of the ring: `home-heart` from 80, `home-alert` from 50, `home-remove` below.
- **Processes that may be stopped**: chosen in **Settings → System ⚙** among the processes System Monitor watches. Stopped, they are no problem: not counted on the Status tab, grey in the processes list ("Stopped (allowed)"), and no red status nor alert on the System Monitor cards.

## 1.0.2 - 2026-11-11

### Fixed
- **Batteries** and **Orphans**: no more deprecation warning `accesses ChildDeviceEntry.model` / `.manufacturer` in the log (it would fail from Home Assistant 2027.9) for a battery or an orphan on a sub-device: the model and manufacturer are read from its parent device (reported on juju35/ha-smart-comfort#58 by @FredM67).

## 1.0.1 - 2026-11-11

### Fixed
- **Panel**: it opened on the System tab instead of the first tab of the order (Status): the tab was picked before the order was read. Every tab is now in the address, the first one too, so the panel's bare address always opens the first tab.

## 1.0.0 - 2026-11-11

### New
- **Status tab**, the first tab: the health of the instance at a glance. A score out of 100 in a ring (100, less 15 per area needing action, 5 per area to watch, 1 per area with something to know), the points to check by level, the Home Assistant version and uptime; then one tile per area in the order of the tabs (System, Containers & process, Updates, Watchdog, Automations, Batteries, Git Sync, Orphans), each with its level, a few words, its details, and opening its tab. An order of the tabs saved before puts it first.

### Improved
- **Settings tab**: the modules and the tabs in one list, as Home Assistant's sidebar editor. **Enabled** then **Disabled**; each row enabled has a handle ═ to drag it (or ↑ ↓ from it with the keyboard) to set the order of the tabs, the first one opening by default; each module its switch and its settings ⚙ opened in place, the System thresholds in the System row.
- **README**: the settings described in the panel's Settings tab (the paths through **Configure** replaced); the screenshots of the old Configure forms replaced by each module's settings opened in the Settings tab, rendered by the CI from the options flow's own forms (`scripts/screenshot-forms.json`, checked against the flow by the tests).
- **Status tab**: the tiles take the icons of the modules, as in Settings.
- **README**: every card shown at the top, under the panel, and the Orphan Entities card's other states (selected, used, filtered, no orphan, mini card).

### Fixed
- **Configure** no longer shows the options menu (Home Assistant 2026.11 no longer tells the panel's flow apart from it): the integration page has no Configure anymore, the System Hub devices link to the panel's Settings tab, and an options flow started from anywhere but the panel stops with that link.
- **Panel**: "Unable to load: [object Object]" when the connection to Home Assistant was lost (Home Assistant restarting, the app back from the background). The error now says what happened, what is shown stays while the connection is back, and the panel reads its state again by itself (after 3 seconds, when the connection is back, and when the page is shown again).

## 0.5.5 - 2026-11-11

### Improved
- **Git Sync tab**: the list of changed files shows their count, and is folded when there are more than 5 (a click opens it).

## 0.5.4 - 2026-11-11

### Improved
- **Configure opens the panel**: on the integration's page, Configure no longer shows the menu of forms but a link to the panel's Settings tab, where every module's settings are (the same forms). The devices' **Visit** link opens it too. Turning Git Sync on without a repository opens its form in the Settings tab.

### Fixed
- **Marketplace tab**: the count of updates (and **Update all**) is that of the updates waiting now: an update installed since the last check no longer leaves "1 update available" without a card. The module counts its updates again as soon as one is installed or found outside a check (its status sensor too).
- **Marketplace tab on a phone**: the settings button sits in the header's corner instead of overflowing it, the GitHub icon stays next to its line, and "GitHub" is no longer written twice ("GitHub connected · 3555 requests left").

## 0.5.3 - 2026-11-11

### Fixed
- **Logos of the Marketplace updates** (panel and Marketplace Refresh card): Home Assistant's brand images (`/api/brands/…`, since 2026.3) need an access token: it is read once (`brands/access_token`) and added; a logo that still doesn't load gives way to the initial. The header's last and next check wrap instead of being cut.

## 0.5.2 - 2026-11-11

### Improved
- **Module settings in the panel**: the Settings tab lists every module (and the System thresholds) with its switch; opening one shows its settings in place, with its further steps (power cycles, battery types, the import from Battery Monitor, the Git repository). They are System Hub's own Configure forms, driven through Home Assistant's flow API: same fields, same checks and errors. **Module settings** in a module's tab opens its section.

### Fixed
- **Marketplace**: GitHub's account and requests left are read as soon as Home Assistant has started and every 15 minutes, not only during a check: after a restart, the panel showed them only after the next check. Up to date, the tab no longer repeats it in an empty list.
- The module descriptions and the forms' labels are read from Home Assistant's latest translations: the descriptions were missing from the Settings tab.

## 0.5.1 - 2026-11-11

### Improved
- **Marketplace tab**: a card per update, as in the Marketplace Refresh card: its logo, installed → latest version with the size of the change (major, minor, patch), the start of its release notes, **Release notes** and its own **Update** (spinning while it installs); a header with the check, the repositories that could not be checked and GitHub (account, requests left, next try after the limit); the repositories that could not be checked link to GitHub.
- **Containers & process** (the Containers tab, renamed): the processes System Monitor watches are listed below the containers, and no longer in the System tab while this tab is shown.

## 0.5.0 - 2026-11-11

### Improved
- **Containers tab**: the real Docker containers, by their name (`homeassistant`, `hassio_supervisor`, `app_<slug>`…) with their image and tag, the Supervisor's plugins too (audio, cli, dns, multicast, observer, down when they stop), the update available in a badge.
- **Spinners in the panel**: every button spins while its action runs, until the panel has read the result (Try again, Clear, Remove, Ignore, Pull, Export, Write with AI, set the spare batteries…); Check now and Check for updates spin while the check runs on the server, Update all while the updates install; the panel, the charts and the Orphans list show a spinner while they load.
- **Feedback**: a finished action says so in Home Assistant's toast; a failure stays next to the buttons.
- **Times in words** in the tiles and the lists ("5 minutes ago", "in 3 hours"), the date beyond a week.
- **Settings**: a bar with **Save** and **Discard** shows up as soon as something changed; Save spins until the modules have reloaded.
- **Module settings** at the end of every module tab's buttons; destructive actions (Remove, Remove devices, Clear all) in red.
- **Keyboard**: the rows and tiles that open an entity are reached with Tab and opened with Enter; the focused button keeps the focus through the refresh every 10 seconds.

## 0.4.0 - 2026-11-11

### New
- **Lovelace cards**, served by System Hub and added to the dashboard resources by itself (removed with the integration; loaded on every page with the resources in YAML mode), with the card types of the integrations they replace so their dashboards keep working:
  - the **System Monitor Card** and **Mini Card** (replaces ha-system-monitor-card);
  - the **Watchdog Card** and **Mini Card** (a card still pointing at Integration Watchdog's sensor finds System Hub's);
  - the **Marketplace Refresh Card**;
  - the **Battery Monitor Card** and **Mini Card**, with the battery types set in **Configure**;
  - the **Git Sync Card** and **Mini Card**, with the diff viewer.
- **System tab**: received and sent since the boot (System Monitor's network in and out, physical interfaces summed); the Home Assistant Core and OS versions, orange with the version available when an update is, opening Settings → Updates.
- **Thresholds** in **Configure → System: thresholds**: when CPU, RAM, disk, temperature and swap turn orange and red in the System tab (the rings, the tiles and the disks); the red one must be above the orange one.
- **Batteries tab**: **Export CSV** (every battery with its room, type, level, status, drain, days left and replacement date, made by the browser), the spare batteries by type with how many to buy and a form to set a type's stock, and a search by name, room or type.
- **Automations module and tab**: the failed automations and the unavailable linked entities reported by Automation Monitor, as in the Automation Monitor card: last failure, error, failed step and failures in a row, **Trace** and **Edit**, the automations, scripts and scenes using each entity, **Clear** and **Clear all** (asked first), **Refresh**, folded lists and **Show more**. On by default when Automation Monitor is loaded; no entities of its own; without Automation Monitor the tab links to adding it.
- **Orphans module** (replaces ha-orphan-entities): the entities their integration no longer provides — integration removed, integration not loaded, not provided, unavailable or unknown for longer than a delay (24 hours) — and the orphan devices, scanned every 15 minutes and shortly after the registries change, after a grace period at start (10 minutes); what still uses each one (automations, scripts, scenes, groups, dashboards); removal in bulk with each entity checked again; ignored integrations, entities and devices. Sensors **Orphaned entities** and **Last scan**, button **Scan now**, actions `system_hub.orphans_scan`, `orphans_remove`, `orphans_remove_devices` and `orphans_ignore` (administrators only), events `system_hub_orphans_removed` and `system_hub_orphans_devices_removed`. On by default; its settings in **Configure → Orphans**.
- **Orphans tab** in the panel: counters by reason, the list with a search, integration and reason filters, selection one by one or of every match, **Remove** and **Ignore** in bulk once confirmed, what uses each orphan with links, and the orphan devices; read from the new `system_hub/orphans` WebSocket command.
- The **Orphan Entities card** and mini card, served by System Hub with the Orphans module's entities and actions.

### Fixed
- **System tab**: the virtual interfaces (loopback, Docker, `hassio`, `veth…`, bridges, tunnels, VPNs) no longer count in the download and upload tile and the Network chart, as in the old System Monitor card.

## 0.3.0 - 2026-11-11

### New
- **Watchdog tab**: the power cycles set up, as in the Integration Watchdog panel: each device with its room, its plug and the plug's state, the delays, available or unavailable, the power cycles in a row, a link to the device; **Add or remove in Configure**.
- **Battery types** in **Configure → Batteries: Battery types**: the type and number of batteries of a battery, or of every device of its model, as in the Battery Monitor card; they come before Battery Notes. Untick one to remove it.
- **Import from Battery Monitor** in **Configure → Batteries: Import from Battery Monitor** (shown when Battery Monitor left something): its settings, the battery types set in its cards and its spare batteries.
- **Hide the batteries that are fine** in **Configure → Batteries**: the panel shows only the low and unavailable ones.
- **System tab**: the swap worked out from its use and free when its percentage sensor is off, the uptime as a duration, the IP address, the database size (File Size integration), the last and next automatic backups (Backup integration) and the processes watched by System Monitor.
- **Marketplace tab**: while a check runs, a progress bar with the share done, the repositories checked, the time left at the pace so far and the failures, read every 2 seconds; afterwards the repositories that could not be checked, those left out without a GitHub account, and GitHub's requests left.
- **Batteries tab** laid out as the Battery Monitor full screen view: the views as tabs, what to replace and the next replacement, the groups in columns with their batteries to check, compact rows tinted when low or unavailable, how long a battery has been low.

### Fixed
- **Batteries tab**: each room has its own icon (the one set in its area), as in the Battery Monitor card.

### Documentation
- Screenshots of every **Configure** form (the **Module settings** button of the panel), light and dark, taken from a running Home Assistant by `scripts/config-screenshots.mjs`.

## 0.2.0 - 2026-11-11

### New
- **System tab**: CPU, RAM, temperature and disk as rings with their last 24 hours behind them, and history charts of CPU, RAM and temperature, of the network and of the disks over 1 hour, 6 hours, 24 hours or 7 days, read from the recorder (hourly means for 7 days); each kind of data has its own colour. Download and upload share one tile.
- **Batteries tab**: every battery by level (the ones in error first, then the lowest), by room, by battery type or by replacement date (with the days left, the date and the daily drain), as in the Battery Monitor full screen view; the view chosen is remembered by the browser.
- **Git Sync tab**: **View changes** opens the diff viewer of the Git Sync card again: the changed files with their status and counts, each file's diff with old and new line numbers, and **Commit and push** from it.

## 0.1.0 - 2026-11-11

### New
- Repository set up: the System Hub integration (single entry), its CI and its icon.
- **Modules**: each feature is a module turned on or off in the setup and in **Configure → Modules**. A module turned off stops its checks, its entities and its device are removed and its actions refuse to run; its settings and saved state are kept.
- **Containers module** (new): Home Assistant Core, the Supervisor and every add-on read from the Supervisor at the interval chosen: state, version and update, CPU, memory, network and disk, 24 hours of CPU and memory for the panel. Monitoring only. An add-on started at boot that stops is notified (persistent notification and notify actions), and its return too. Sensors of the running and stopped containers, action `system_hub.containers_refresh`.
- **Watchdog module** (from Integration Watchdog 1.10.0): reloads the integrations whose entities are all unavailable, power cycles devices through their smart plug, notifications, Repairs issue with **Try again**, history kept across restarts. Actions `system_hub.watchdog_check` and `system_hub.watchdog_reset`, events `system_hub_integration_reloaded` and `system_hub_device_power_cycled`.
- **Marketplace module** (from Marketplace Refresh 2.6.1): server-side check of the Marketplace updates at the interval chosen, installs on demand with an optional backup first. Actions `system_hub.marketplace_check_updates`, `marketplace_check_repository` and `marketplace_install_updates`, event `system_hub_marketplace_updates_found`.
- **Batteries module** (from Battery Monitor 1.19.0): low batteries notified at two times a day after a duration below the threshold, unavailable batteries to check, replacement forecast from the history, spare batteries per type. Actions `system_hub.batteries_notify`, `batteries_set_stock` and `batteries_export` (CSV), events `system_hub_battery_low` and `system_hub_battery_replaced`.
- **Git Sync module** (from Git Sync 1.7.1, one repository): commits and pushes the configuration with AI commit messages, pulls, diff, dashboard export, secret guard, Repairs. The repository is checked with Git when the module is turned on. Actions `system_hub.git_sync_*`, events `system_hub_git_committed` and `system_hub_dashboards_exported`.
- **Sidebar panel** (administrators): System tab from the System Monitor sensors, a tab per module turned on with its actions, Settings to turn modules on or off and order the tabs; the tab in the address. WebSocket commands `system_hub/state` and `system_hub/update_settings`.
- Screenshots of every panel tab, light and dark and on a phone, rendered by `scripts/screenshots.py` with mock data; the **Screenshots** workflow refreshes them on the pull requests.
- Diagnostics of every module turned on; 23 languages.

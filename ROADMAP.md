# System Hub roadmap

Updated 2026-12-20 against [v4.37.0](https://github.com/juju35/ha-system-hub/releases/tag/v4.37.0), with [5.0.0](https://github.com/juju35/ha-system-hub/pull/312) in review: priorities 1 to 3 gathered into one release, every Priority 3 item done. Keep this file current when a pull request changes the scope or ships a milestone. Record release details in the [changelog](CHANGELOG.md). Keep installation-specific names, identifiers and logs out of this file.

This file holds the detail. The high-level view, alongside the other `ha-*` projects, is on the [site roadmap](https://juju35.github.io/homeassistant-projects/roadmap/#maintenance) (`src/data/roadmap.yaml` of [homeassistant-projects](https://github.com/juju35/homeassistant-projects)): update it there when a theme of the backlog is added, ships or is dropped.

## Product scope

System Hub monitors Home Assistant, explains faults and supports maintenance. Keep direct management of lights, covers, thermostats and media players out of scope. Sentinel may interrupt power only through a supply switch explicitly configured by the owner for recovery.

## Delivered

- [x] [Cleanup classification, #239, v4.1.1](https://github.com/juju35/ha-system-hub/pull/239). A provided entity with an unknown or unavailable state stays out of orphan counts and removal actions. Regression case: 29 unavailable and 28 unknown entities yield zero orphans. Recheck ownership before removal.
- [x] [Diagnostics and repairs, #240, v4.2.0](https://github.com/juju35/ha-system-hub/pull/240). Inspect automations, templates, scripts, dashboards, helpers and integration settings. Separate confirmed findings, uncertain references and incomplete scans. Require confirmation and revalidation for duplicate resource removal.
- [x] Protect existing and imported statistics, Energy references, community folders still in use and distinct dashboard resources. Keep computed references under manual review.

### [Sentinel · v4.3.0](https://github.com/juju35/ha-system-hub/pull/242)

A shared gateway outage can make several devices unavailable together. A single device losing contact is insufficient evidence of a gateway failure. The owner chooses the policy for each monitored device.

- [x] Edit a rule in place, preserving other rules. Keep the existing default of one device. Choose the supply switch, outage delay, interruption duration and threshold per rule.
- [x] For a shared gateway, require the selected device and enough other distinct devices from the same configuration entry to be unavailable for the full delay. A threshold of four includes the selected device and three peers. Exclude the supply device, disabled devices and restored states.
- [x] Check the threshold, pause, maintenance and supply state again immediately before switching off. Cancellation consumes no attempt. Limit a shared switch to one cycle per check.
- [x] Show the affected count and threshold. Record how many affected devices are available at the next check, separately from the result of the switch command.
### Batteries and maintenance · v4.4.0–v4.4.2

- [x] [Batteries · v4.4.0](https://github.com/juju35/ha-system-hub/pull/243). Limit monitoring to battery entities with a selected label while respecting ignored entities and integrations.
- [x] [Cleanup · v4.4.1](https://github.com/juju35/ha-system-hub/pull/245). Recognize active YAML platforms registered under qualified component names.
- [x] [Cleanup and Purge · v4.4.2](https://github.com/juju35/ha-system-hub/pull/246). Preserve blueprints when references are unreadable and labels used by Batteries. Recognize encoded local resources and loaded YAML platforms. Skip protected and hidden subfolders in counts, previews and deletion.
- [x] **Sentinel · v4.4.2.** Keep interrupted power cycles pending while the supply switch state is unknown.
- [x] **Maintenance · v4.4.2.** Protect user-owned YAML files during Git Sync and honor fast-forward pulls. Skip updates already in progress, respect backup age settings and prevent stale panel responses from replacing current data.

### [House connections · v4.5.0](https://github.com/juju35/ha-system-hub/pull/248)

- [x] Browse a floor and room map or list. Inspect registered dependencies, reported paths, Matter transports, signal coverage and potential shared outages.

### [Gateway impact · v4.6.0](https://github.com/juju35/ha-system-hub/pull/249)

- [x] Isolate a registered branch, inspect downstream references and review area-only targets separately.

### [Thread neighbors and integration access · v4.7.0](https://github.com/juju35/ha-system-hub/pull/250)

- [x] Separate Thread neighbors, Matter Wi-Fi reception, integration access and last Zigbee contact from registered routes and entity reports.

### [Router connections · v4.8.0](https://github.com/juju35/ha-system-hub/pull/251)

- [x] Resolve UniFi and Omada access points and UniFi switch ports. Display Freebox LAN presence separately.

### [Sentinel shared supply retry delay · v4.8.1](https://github.com/juju35/ha-system-hub/pull/252)

- [x] Preserve a shared retry deadline for each supply across checks and restarts.

### [Dependency explorer · v4.9.0](https://github.com/juju35/ha-system-hub/pull/253)

- [x] **Dependency explorer.** Search entities, devices, integration entries, areas and helpers. Navigate registered sources and consumers, loaded automations and scripts, scenes, groups and stored dashboard cards. Open the related item or view and identify nested cards by position. Separate direct references from possible text and area matches.

### [Change impact · v4.10.0](https://github.com/juju35/ha-system-hub/pull/254)

The preview is read-only. Counts cover detected references only. Entity ID changes show immediate references. Disablement and removal trace downstream consumers, preserving the difference between unresolved IDs and registered entities without live states.

- [x] **Direct script calls.** Resolve nested service calls and explicit entity targets from loaded scripts and automations. Deduplicate calls and flag dynamic actions without running them.
- [x] **Child devices.** Preserve parent → child → entity links, inherited rooms and direct references to child devices where the registry supports them.
- [x] **Coverage warnings.** Identify incomplete source categories and keep valid links visible.
- [x] **Dashboard locations.** Distinguish nested single cards, headers and footers while preserving view links and excluding card content.
- [x] **Preview performance.** Index area targets per snapshot and visit each relevant area once. Verified unchanged counts on synthetic graphs of 1,000 to 6,000 members with overlapping paths and a cycle.
- [x] **Navigation.** Restore the mode, expanded result count and focused row on Back, including the 60th result.

### [Shared dependencies · v4.11.0](https://github.com/juju35/ha-system-hub/pull/255)

- [x] **Compare.** Find sources common to two or more selections, trace simple paths and test whether a path bypasses a selected intermediate. Possible matches and room membership are excluded.

### [Declared integration dependencies · v4.12.0](https://github.com/juju35/ha-system-hub/pull/257)

- [x] Let custom Python integrations declare entities read in code through `hass.data` or a service, with `blocking`, `degraded` or `fallback` semantics, updated on reconfiguration and cleared on unload.

### [Backup coverage · v4.13.0](https://github.com/juju35/ha-system-hub/pull/260)

- [x] Cross-check the Supervisor missing-backup issue against actual backup contents in Host health and the Status score. Confirm encryption and destination before a full backup.

### [Dependency coverage · v4.14.0](https://github.com/juju35/ha-system-hub/pull/264)

- [x] **YAML dashboards.** Read them read-only wherever stored dashboards are read: Dependencies, device usage, orphan usage, broken references and configuration checks. Mark them `· YAML`, link to the view, and flag a YAML error as incomplete; a missing file is skipped.
- [x] **More helpers.** Generic thermostats and hygrostats, mold indicators and Bayesian observations become direct sources. Entity IDs in template helpers and Bayesian template observations become possible references, never rendered, kept only for existing entities.
- [x] **Scale.** Synthetic installation of 400 devices, 4,000 entities and 2,000 dashboard cards (6,460 nodes, 14,800 links): snapshot built in 30–60 ms, 1.6 MB of JSON, 124 KB deflated. Panel on a comparable graph: search 13 ms, detail 8–12 ms, removal preview 1 ms. Regression tests keep these within generous bounds.

### [Bluetooth silence · v4.14.1](https://github.com/juju35/ha-system-hub/pull/263)

- [x] A Bluetooth device is silent only when Home Assistant no longer counts it present and nothing was heard from it within **Silent after**.

### [Switched plugs · v4.15.0](https://github.com/juju35/ha-system-hub/pull/265)

- [x] **Settings → Plugs** lists the devices each plug powers ([#262](https://github.com/juju35/ha-system-hub/issues/262)). While a plug is off (or unavailable) and for its grace period, its devices are powered off: no Sentinel reload or power cycle, never silent, left out of Automations.

### [YAML dashboards on disk · v4.15.1](https://github.com/juju35/ha-system-hub/pull/266)

- [x] The orphan scan re-reads dashboards at each scan when a YAML one exists, so a file edited on disk counts without waiting for Home Assistant to reload it. Home Assistant reads the file again only when it changed; references are recomputed only when the content differs.

### [Outages · v4.16.0](https://github.com/juju35/ha-system-hub/pull/267)

- [x] **Reliability → Outages** and the House dialog's last 7 days, read from the recorder on demand (no storage of System Hub's own). Chosen layout: the incidents tab plus the device history (option A + C of the mockups).

### [Configuration coverage · v4.17.0](https://github.com/juju35/ha-system-hub/pull/268)

- [x] Configuration paths on every literal finding; split device references, device event triggers, unknown card conditions and wider action-domain checks, with a regression test of each case.

### Template review · v4.18.0

- [x] Numeric comparisons against text states and impossible conditions found without rendering; the uncertain results explained.

### [Priorities 1 to 3 · v5.0.0](https://github.com/juju35/ha-system-hub/pull/312) (in review)

- [x] Zigbee single points of failure, usage coverage, energy quality, recorder maintenance, Zigbee troubleshooting, device reach, more debug sources, access review and Assist health (priorities 1 and 2).
- [x] Every Priority 3 workflow: inventory, helpers and groups, dashboards and resources, backup retention and update checks, the rest of extension health, maintenance windows, health events and the weekly report's new parts with their trend. Layouts chosen from the mockups (*A + B* for most, *B* for extension health, *A* + the trend for the report).

## Follow-up validation

- [ ] Verify existing Sentinel rules retain their settings after upgrade. Review thresholds with the owner before changing a live rule. Validate recovery during a naturally occurring outage without deliberately cutting power.
- [x] Reproduced consecutive cycles from separate rules. Share the retry delay per switch across checks and restarts. Keep independent switches and per-device attempt counts separate.
- [x] Document the limits of entry-wide outage thresholds for controllers managing multiple physical gateways.
- [ ] Revisit ambiguous Cleanup findings using anonymized regression cases. Keep incomplete inventories and dynamic references out of destructive actions.

## Feature backlog

Remaining work has no assigned release version. Extend existing modules and administration actions where possible. Before starting a task, reproduce the missing behavior on a fixture and check whether an existing action already provides it.

### Priority 1 · Explain failures and prevent unsafe cleanup

#### House → Connections

- [x] Add a map alongside the connection list, grouped by floor and area. Keep devices without a room or a known route visible. Support zoom, protocol selection and device inspection.
- [x] Summarize signal coverage, weak readings and oldest measurements per network. Draw registered dependencies separately from confirmed radio hops.

Start with the gateway relationships already available in House and the measurements from Silent devices. The first view should explain which devices share a gateway even when network routes are unavailable.

- [x] Add an interactive Connections view alongside Plan and List. Filter by floor, room and protocol. Keep gateways outside the selected room visible when devices inside depend on them.
- [x] Show declared protocols, last entity report, signal (RSSI or LQI), report time and source where available. Explain the difference between registry links and radio routes.
- [x] Show cached Matter Thread neighbors separately from routes and Wi-Fi reception when available.
- [x] Show verified UniFi and Omada access points, UniFi Ethernet switches and reported ports. Keep Freebox LAN presence separate from verified paths.
- [ ] Check roaming and port changes on physical controllers and confirm that the next House refresh drops expired links. Verify Freebox client coverage on devices with registry network connections.
- [x] Show local or cloud access declared by loaded integrations and the last Zigbee contact when reported. Keep these separate from entity reports.
- [x] Separate registered gateways from explicitly reported Zigbee parents and last working Z-Wave routes. Mark missing paths and absent reports. Exclude restored states from outage detection.
- [x] Collapse branches, configure the outage window per browser and open an existing Sentinel rule for the selected device.
- [x] Isolate a registered gateway branch and inspect its downstream references. Keep area-only matches separate. Link to device details, editors and existing Sentinel rules.
- [x] Test an isolated outage and a simultaneous outage of seven devices behind one gateway. Show the affected count, total and timing. Flag a possible shared failure without asserting a cause or triggering recovery from the map.

#### Dependencies and repairs

- [x] Extend coverage to YAML dashboards and additional template helpers. Measure search latency and snapshot size on a large installation (4.14.0).
- [x] **Change notification for YAML dashboards (4.15.1).** Re-read at each orphan scan when a YAML dashboard exists.
- [x] **Shared dependencies · 4.11.0.** Compare two or more items across searches and filters. Find sources common to all selections, trace simple paths and test whether a path bypasses a selected intermediate. Exclude possible matches and room membership.
- [x] **Physical redundancy, Zigbee (5.0.0).** House → Connections → Single points of failure: from the neighbor tables (ZHA, Zigbee2MQTT) and an LQI threshold, the relays some devices can't do without, with a read-only *if it goes down* simulation; not enough evidence is said (a router with no usable link, an end device seen through one parent, Z-Wave and Thread).
- [ ] **Physical redundancy, the rest.** Z-Wave and Thread once Home Assistant gives their neighbor tables.
- [x] **Cleanup recycle bin (4.25.0).** Bulk removal of orphaned entities and devices keeps what it removed for a set number of days, with Restore and automatic expiry. Restore only what the registries can take back, say what cannot, and never keep statistics or history twice.
- [x] **Usage coverage (5.0.0).** Cleanup → Without observed use: helpers, scripts, scenes and groups with no consumer, *unused* only on complete sources, *to check* with the reason (template, area target, YAML file, incomplete inventory, recent), *used indirectly* (Energy, an integration's settings); where we looked per item, marked as checked until its reasons change. Read only.
- [x] **Outage diagnosis (4.16.0).** Reliability → Outages: incidents of the last 7 days from the recorder, first device, group size, shared upstream, repeats, timeline, the integration's log at the time, Sentinel actions and why a power cycle rule waits. House dialog: a device's last 7 days and the devices that went offline with it.
- [x] **Sentinel decisions (4.21.0).** Each check records what it did or why it waits or holds back, for every unavailable integration and power cycle device, shown under its row with the time a wait ends. `system_hub_outage` (`started` past the grace period, `ended` with its duration) for automations.
- [x] **Automation and script diagnostics (4.22.0).** Why didn't it run: one timeline of the traced runs (trigger, error), the automation turned off or on and the state trigger changes that started nothing (from the recorder), with why (off, a run going on in mode single); failed conditions with what they read; actions that reach no entity or no integration offers. Dry run: conditions tested and actions walked with no service call.
- [x] **Configuration coverage (4.17.0).** Regression cases for split device references, device event triggers, mismatched action domains (`target`, `data`, direct `entity_id`, more domains), unknown card conditions, invalid icons, missing dashboard views and themes. Each literal finding reports its configuration path. Unknown trigger and condition types in automations never load: Reliability → Configuration lists them.
- [x] **Template review (4.18.0).** On demand (Cleanup → Scan): restricted functions, undefined variables and functions, absent attributes (already), numeric comparisons against text states and impossible conditions (new). The Review list explains why an uncertain result may be right. No template is executed.
- [x] **Guided repairs (4.19.0).** Cleanup → Broken references → Fix: replace or remove a gone entity or action with a diff preview, optionally everywhere it is used, in automations.yaml, scripts.yaml, scenes.yaml and storage dashboards. Backup in `.storage`, original rechecked before writing, reload and rescan after, Undo. YAML dashboards, packages, helpers, groups and templates link to their editor.
- [x] **Issue lifecycle (4.20.0).** Cleanup → Hide: snooze for 1, 7 or 30 days or until the finding changes, ignore, or exclude by label, type or source (wildcards). Hidden view with why and Show, and the rules with what each hides. Findings followed hourly (new, back ×n) with alerts when one appears, returns or clears (Settings → Notifications, `system_hub_alert`).

### Priority 2 · Device, network and data health

- [x] **Network detail (4.23.0).** Network health under each map: Zigbee weak links, weak end devices, busy parents and unlinked devices; Z-Wave dead, weak, slow and far nodes; Matter reachability and the Thread network inventory; what a provider can't tell. ESPHome logs moved to Temporary diagnostics (a time-limited log session).
- [x] **Device inventory (4.24.0).** House → Inventory: the whole house's hardware in one sortable, searchable table (channels as sub-rows, YAML-only entities, the server), Display and Printout column presets, CSV and A4 PDF, IP/MAC blur, and each device's notes, photos, files, links and manuals.
- [x] **Expected updates (4.25.0).** Declare entities that must report at least every N minutes and flag one that stops, even while its device still answers (a sensor frozen on its last value). Respect maintenance mode, switched plugs and restored states.
- [x] **State storms (4.25.0).** Flag entities that change state far faster than usual, live rather than in the Database ranking, with the integration and the writes per minute. Link to the advised recorder configuration; never exclude anything automatically.
- [x] **Targeted troubleshooting (4.26.0).** House → a device → Troubleshoot: a ping (Matter, Z-Wave) or a refresh of its entities, then, confirmed, a Matter interview, a Z-Wave re-interview or a reload of a config entry that holds this device alone; a reload that would restart other devices is not offered. Each outcome is kept, the last ten per device.
- [x] **Energy quality (5.0.0).** Database → Energy: each source checked (Home Assistant's own validation), jumps, gaps and resets of the last 30 days, the standing load and the share of each room; a source opened shows the correction of a jump (linked to Statistics), its hours as CSV and the preview of a replacement. Read only.
- [ ] **Energy quality, the rest.** Solar forecast references.
- [x] **Recorder maintenance (5.0.0).** Database → Statistics: the space of each statistic, the heaviest first, with Home Assistant's check; a unit changed fixed by a four-step assistant (range, preview, export required, apply through the recorder), Energy and imported statistics protected.
- [x] **Zigbee troubleshooting (5.0.0).** For a ZHA device: **Ping** reads its Basic cluster from the device itself (not ZHA's cache), **Reconfigure** sets its bindings and reporting up again and waits for ZHA's end of configuration, naming the clusters that refused their binding.
- [x] **Device reach (5.0.0).** For a device with no ping of its own but an address on the local network (its config entry's host when that entry holds it alone, or its configuration URL): **Reach** opens a connection to it, accepted or refused meaning it answered, with the time taken. Cloud hosts and a hub's host are never used.
- [x] **Temporary diagnostics (4.27.0).** Logs → Debug sessions: one integration's loggers (its package and the libraries its manifest names) in DEBUG for 5 minutes to 2 hours, every level put back as found when the time is up, on Stop or on unload; a downloadable report with addresses, e-mails, tokens and the integration's configuration values redacted.
- [x] **Temporary diagnostics, more sources (5.0.0).** Logs → Debug sessions: an ESPHome device's own logs and an MQTT topic as sources (same duration, report and redaction); retained MQTT messages previewed, then cleared, only among those previewed.
- [x] **Access review (5.0.0).** Security → Accounts: new public addresses per account, entities exposed to Assist and the cloud (sensitive ones named), new mobile apps, re-authentications asked; a revocation shows what it stops before asking.
- [x] **Assist health (5.0.0).** Reliability → Configuration: each voice pipeline with its engines present or missing, its language and the failures of its last runs; a sentence tester that shows the intent and the entities aimed at without carrying it out.

### Priority 3 · Maintenance workflows

- [x] **Inventory review (5.0.0).** Cleanup → Inventory: empty floors and areas, labels on nothing, unused blueprints, customizations of entities gone, integrations without a device or an entity, areas without sensor, each with where it was looked for; the usages of labels, blueprints and integrations on top. Removal only for an unused floor, area, label or blueprint, confirmed and checked again.
- [x] **Helpers and groups (5.0.0).** Cleanup → Helpers: each helper and group with its source chain; a source or member gone, a sampling window or a margin that can't work, an empty group; a replacement source checked (same kind, unit) and previewed before it is written, members gone dropped unless the group would be empty.
- [x] **Dashboards and resources (5.0.0).** Cleanup → Dashboards: each resource with the cards that use it per dashboard (removal only for one no card uses, checked again), local pictures a dashboard names that are missing, the data files served publicly from `www/`, and the restore points of the dashboard repairs.
- [x] **Backups and updates (5.0.0).** Backups: each location's retention (what the next automatic backup deletes) and the last good copy, warned when it would go, kept by a manual backup. Updates: *Before updating* (Core's breaking changes that concern this instance, the Marketplace updates to install after Core) and the blueprints with a newer version at their source, compared on their inputs, saved once confirmed.
- [x] **Extension health (4.25.0).** In Updates, flag Marketplace repositories that are archived, deleted, removed from the store or listed for security, stale (no commit or release for long), on prereleases only, installed from a branch, or requiring a newer Home Assistant. For add-ons: store repository gone, deprecated, or installed but never started. Read-only, with a status per repository and a way to mark one as checked.
- [x] **Extension health, the rest (5.0.0).** Repositories with pre-releases only (from the releases the Marketplace already holds, no request of its own) and add-ons stopped with a manual start, also shown on their update's card with *Don't flag again*.
- [x] **Maintenance windows (5.0.0).** The maintenance mode pauses automations by label or area (or one by one with the action), only those on; the band shows the time left and how many are paused; at the end only those still off are turned on again, also after a restart.
- [x] **Health events (5.0.0).** `system_hub_health` (`stale`, `flapping`, `recovered`, `integration_failed`, `repair`, `update`), each kind with a delay per source and a maximum per hour, a recovery always sent, a maintenance holding everything; Settings → Events: the catalogue with what was sent and held over 24 h, and an automation made from one (YAML shown, created or copied).
- [x] **Weekly report (5.0.0).** Recurring faults, high-impact dependencies (upstream devices of the week's outages), repairs open for more than 7 days and the Sentinel's recovery rate; the figures kept for 8 weeks, shown as a trend in Settings → Weekly report, the report itself saying how they moved since the previous week.

### Completion criteria

- [x] For each feature, document the supported Home Assistant versions, permissions and behavior with missing or partial data. Done for the 5.0.0 tools: README → *Requirements, permissions and recovery*; checked against Home Assistant 2024.12 (the unit class of a statistic is sent only from 2025.11, the backup retention needs 2025.1).
- [x] Add regression tests, translated panel text and user documentation. Test diagnostic paths without real device actions. Done for the 5.0.0 tools: Python and panel tests per tool (devices, the broker and the blueprint sources mocked), 23 languages, the user guide.
- [x] For changes to stored data, require an administrator, preview the exact scope, revalidate before writing and report partial failures. Document recovery steps. Done for the 5.0.0 tools: every command is admin-only (but the cards' read-only list of stoppable processes); a blueprint updated or removed keeps a copy with **Restore**, and the source is read again before writing; retained messages, paused automations and helper reloads report a partial failure; recovery per tool in the README.

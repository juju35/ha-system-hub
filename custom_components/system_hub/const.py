"""Constants for System Hub."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "system_hub"
# Same as manifest.json: the frontend URLs carry it, so that browsers load a new release.
VERSION: Final = "5.24.1"

# Options: the modules turned on, then one dict of settings per module ({"watchdog": {...}}).
CONF_MODULES: Final = "modules"
MODULE_CONTAINERS: Final = "containers"
MODULE_WATCHDOG: Final = "watchdog"
# Home Assistant's log grouped by integration; no entities of its own.
MODULE_LOGS: Final = "logs"
# The recorder's database: size (a sensor), tables, retention, the entities that write the most.
MODULE_DATABASE: Final = "database"
MODULE_STARTUP: Final = "startup"
# Refused logins, accounts, tokens, exposure, add-ons, credentials in clear; no entities of its own.
MODULE_SECURITY: Final = "security"
MODULE_MARKETPLACE: Final = "marketplace"
# Reads Home Assistant's own backups (the Backup integration); no entities of its own.
MODULE_BACKUPS: Final = "backups"
# Deletes the files older than a number of days in the folders set (mcp_backups by default); turned on by choice.
MODULE_PURGE: Final = "purge"
# The devices of the radio integrations not heard from for a while; no entities of its own.
MODULE_SILENT: Final = "silent"
MODULE_BATTERIES: Final = "batteries"
MODULE_GIT_SYNC: Final = "git_sync"
# Failed automations, unavailable linked entities (two sensors) and inactive automations.
MODULE_AUTOMATIONS: Final = "automations"
MODULE_ORPHANS: Final = "orphans"
MODULES: Final = (
    MODULE_CONTAINERS,
    MODULE_DATABASE,
    MODULE_STARTUP,
    MODULE_SECURITY,
    MODULE_LOGS,
    MODULE_WATCHDOG,
    MODULE_MARKETPLACE,
    MODULE_BACKUPS,
    MODULE_PURGE,
    MODULE_SILENT,
    MODULE_BATTERIES,
    MODULE_GIT_SYNC,
    MODULE_AUTOMATIONS,
    MODULE_ORPHANS,
)

# Panel: the order of its tabs (the System tab and the modules; Settings always comes last).
CONF_TABS: Final = "tabs"
# Panel: hide its top bar (the title and the menu button) for no one, everyone or the users who are not administrators.
CONF_HIDE_HEADER: Final = "hide_header"
HIDE_HEADER_OFF: Final = "off"
HIDE_HEADER_CHOICES: Final = (HIDE_HEADER_OFF, "all", "non_admin")
# Panel: its header on phones, "normal" (90 px) or "tall" (118 px, the scene under the title).
CONF_PHONE_HEADER: Final = "phone_header"
PHONE_HEADERS: Final = ("normal", "tall")
# The house drawn by Devices → House
CONF_HOUSE_STYLE: Final = "house_style"
HOUSE_STYLES: Final = ("juju35", "country", "modern", "apartment", "chalet", "coastal", "cabin")
# The illustration of a room, picked by area when its name does not tell the right one (Settings → Display)
CONF_HOUSE_ROOMS: Final = "house_rooms"
# Areas: where they are drawn, against what goes by itself (True: in the basement, False: inside, "outside"); their
# order, from the left; those left out
CONF_HOUSE_BASEMENT: Final = "house_basement"
HOUSE_OUTSIDE: Final = "outside"
CONF_HOUSE_ORDER: Final = "house_order"
CONF_HOUSE_HIDDEN: Final = "house_hidden"
# The car drawn in a garage, by area: its id in the catalogue (juju35/vehicle-images) and its paint
CONF_HOUSE_CARS: Final = "house_cars"
HOUSE_ROOM_KINDS: Final = (
    "living",
    "lounge",
    "open_plan",
    "kitchen",
    "dining",
    "office",
    "games",
    "cinema",
    "gym",
    "bedroom",
    "baby",
    "kids",
    "teen",
    "guest",
    "bathroom",
    "toilet",
    "laundry",
    "hall",
    "corridor",
    "garage",
    "workshop",
    "cellar",
    "attic",
    "facade",
    "garden",
    "pool",
    "terrace",
    "balcony",
    "veranda",
)
# Panel: the shortcuts shown next to the restart buttons of the System tab, in this order (#144).
CONF_SHORTCUTS: Final = "shortcuts"
SHORTCUTS: Final = ("file_editor", "marketplace", "settings", "integrations", "logs", "developer_tools")
DEFAULT_SHORTCUTS: Final = ("file_editor", "marketplace", "settings")
# Panel: the buttons of the System tab shown, in this order (#146); all of them until a choice is saved.
CONF_BUTTONS: Final = "buttons"
BUTTONS: Final = ("reload", "restart", "reboot")
TAB_STATUS: Final = "status"
TAB_SYSTEM: Final = "system"
# The System tab's thresholds (orange, red) in %, °C for the temperature, in the options under "system".
CONF_SYSTEM: Final = "system"
# The Supervisor issues always ignored (Host health), as type|context|reference
CONF_IGNORED_ISSUES: Final = "ignored_issues"
# System settings: the System Monitor processes that may be stopped (entity ids), not counted as a problem
CONF_STOPPABLE_PROCESSES: Final = "stoppable_processes"
DEFAULT_THRESHOLDS: Final = {
    "cpu": (70, 90),
    "ram": (70, 90),
    "disk": (80, 90),
    "temperature": (70, 85),
    "swap": (50, 80),
}

# Backups: the age from which the last successful backup is a problem, in days.
CONF_BACKUP_MAX_AGE: Final = "max_age"
DEFAULT_BACKUP_MAX_AGE: Final = 3
BACKUP_DOMAIN: Final = "backup"

# Home Assistant's own Marketplace integration, which the Marketplace module drives.
MARKETPLACE_DOMAIN: Final = "marketplace"

# The sidebar panel's path: /system-hub, its Settings tab /system-hub/settings.
PANEL_PATH: Final = "system-hub"
# The source the Settings tab starts the options flow with (Configure, started by the frontend, links to it).
SOURCE_PANEL: Final = "system_hub_panel"

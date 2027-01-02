"""Constants of the Batteries module."""

from __future__ import annotations

from typing import Final

from ..const import DOMAIN

CONF_THRESHOLD: Final = "threshold"
CONF_DURATION: Final = "duration"
CONF_MORNING: Final = "morning_time"
CONF_EVENING: Final = "evening_time"
CONF_NOTIFY: Final = "notify_services"
CONF_INCLUDED_LABELS: Final = "included_labels"
CONF_IGNORED_ENTITIES: Final = "ignored_entities"
CONF_IGNORED_INTEGRATIONS: Final = "ignored_integrations"
# Battery types set by hand, as in the Battery Monitor card: per battery (entity ID) and per device model, "2× AA".
CONF_BATTERY_TYPES: Final = "battery_types"
CONF_BATTERY_MODELS: Final = "battery_models"
# Several sensors of one battery (a camera read by two integrations), grouped by hand: [{"name": "…", "entities": […]}].
CONF_BATTERY_GROUPS: Final = "battery_groups"
# The reading of a group that counts: the most recent one, or (`reading: lowest`) the lowest of the recent ones.
CONF_READING: Final = "reading"
READING_LOWEST: Final = "lowest"
# The readings of a group: old after this, and in disagreement from this difference (%) between two recent ones.
OLD_READING_HOURS: Final = 24
DISAGREE_POINTS: Final = 15
# The groups with an unavailable source named in the attributes of the low batteries sensor, at most.
MAX_SOURCES_TO_CHECK: Final = 20
# The panel shows only the batteries needing attention.
CONF_HIDE_OK: Final = "hide_ok"
# The types offered in the forms (any other can be typed); "rechargeable" is a built-in rechargeable battery.
BATTERY_TYPE_CHOICES: Final = [
    "CR2032", "CR2450", "CR2477", "CR2016", "CR2025", "CR1632", "CR123A", "CR2",
    "AA", "AAA", "LR44", "9V", "18650", "ER14505", "rechargeable",
]  # fmt: skip
MAX_QUANTITY: Final = 12

# A battery is low below this level (%).
DEFAULT_THRESHOLD: Final = 20
# Hours a battery must have stayed low before it is notified (0: right away).
DEFAULT_DURATION: Final = 24
MAX_DURATION: Final = 720
# The two daily notifications.
DEFAULT_MORNING: Final = "09:00:00"
DEFAULT_EVENING: Final = "19:00:00"
# Phone and tablet batteries come and go all day: left out unless the user removes them.
DEFAULT_IGNORED_INTEGRATIONS: Final = ["mobile_app"]

# Refresh of the list (levels, durations) between two state changes, in minutes.
REFRESH_MINUTES: Final = 10

# Replacement forecast: the drain of each level battery is measured on its recorded history over this many
# days, once a day; a rise of at least FORECAST_RESET_JUMP points is a new battery, the measure starts there.
FORECAST_DAYS: Final = 30
FORECAST_MIN_DAYS: Final = 3
FORECAST_RESET_JUMP: Final = 15
FORECAST_HOURS: Final = 24
# Below this drain (% per day) the level is taken as stable: no replacement date.
FORECAST_MIN_DRAIN: Final = 0.05

# Name of the CSV written by the export action, in the configuration folder unless a path is given.
DEFAULT_EXPORT_FILE: Final = f"{DOMAIN}_batteries.csv"

SERVICE_NOTIFY: Final = "batteries_notify"
SERVICE_EXPORT: Final = "batteries_export"
SERVICE_SET_STOCK: Final = "batteries_set_stock"
# Spare batteries needed: those already low or unavailable, and those forecast to reach the threshold within this.
STOCK_HORIZON_DAYS: Final = 30
ATTR_PATH: Final = "path"
ATTR_BATTERY_TYPE: Final = "battery_type"
ATTR_COUNT: Final = "count"
NOTIFICATION_ID: Final = f"{DOMAIN}_batteries_low"
# Bus events: a battery went below the threshold, a battery was replaced (its level rose by FORECAST_RESET_JUMP).
EVENT_LOW: Final = f"{DOMAIN}_battery_low"
EVENT_REPLACED: Final = f"{DOMAIN}_battery_replaced"
STORAGE_KEY: Final = f"{DOMAIN}.batteries"
STORAGE_VERSION: Final = 1

# Option limits, shared by the options flow and the sidebar panel.
MIN_THRESHOLD: Final = 1
MAX_THRESHOLD: Final = 99
MIN_DURATION: Final = 0

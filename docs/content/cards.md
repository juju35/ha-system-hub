---
title: Dashboard cards
order: 6
icon: mdiCardsOutline
subtitle: A card per module, for your dashboards.
---

> [!SUMMARY]
> Every module has a card for your dashboards, served by the integration — nothing to install. Add one like any card and pick the module.

## Add a card

Edit a dashboard, **Add card**, search for **System Hub**, pick the module, then its options — or in YAML:

```yaml
type: custom:system-hub-card       # or custom:system-hub-mini-card
module: status                     # status, system, security, watchdog, marketplace,
                                   # batteries, git_sync, automations, orphans
```

A mini card has a detail button at the top right that opens the full card in place.

> [!EXAMPLE]
> On your home dashboard, a mini card with `module: status` shows the score and what needs a look; tap its detail button to see the full card.

## Status

![Status card](shot:card-status|400)

## System Monitor

![System Monitor card](shot:card-system-monitor|400)

## Batteries

![Batteries card](shot:card-batteries|400)

Every card and option: see the [reference](https://github.com/juju35/ha-system-hub#lovelace-cards).

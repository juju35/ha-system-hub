---
title: The panel
order: 4
icon: mdiViewDashboardOutline
subtitle: A tour of the System Hub page in the sidebar.
---

> [!SUMMARY]
> Open **Status** first: the score and what to fix, the most urgent first. Each **View** button takes you to the right tab.

## Status: start here

The score starts at 100 and loses **15** per area needing action, **5** per area to watch and **1** per area with something to know. The critical areas come first, each with **View** to open its tab. The same count shows as a badge on the sidebar entry — green, amber or red.

> [!EXAMPLE]
> One area needs action and two are to watch: your score is 100 − 15 − 5 − 5 = **75**, and the sidebar badge shows 3. Fix the area that needs action and the score goes back up to 90.

![Status tab header with the score](shot:status-score|640)

## Maintenance mode

Before works or a migration, click **Maintenance mode** on the Status tab, give a reason and a duration: System Hub's notifications, the Sentinel's reloads and the night's purge pause (a refused login from the Internet is still notified). A purple band shows it on every tab, with **+1 h** and **End**; a timed one ends by itself, **No end** lasts until you click **End**. A container still down when it ends is notified then.

> [!EXAMPLE]
> You move your Zigbee stick to a new coordinator: start a 2-hour maintenance. Devices drop and come back without a single notification, and the Sentinel doesn't reload ZHA under your feet.

![Maintenance mode band](shot:panel-maintenance|760)

## Five groups of tabs

**System**, **Security**, **Reliability**, **Maintenance** and **Devices**, with their modules as sub-tabs. A group's tab carries a badge when one of its modules needs a look. The tab is in the address bar, so you can bookmark it.

## Settings: one place for everything

Four sub-tabs. **Modules**: turn modules on or off, drag them to order the tabs (the first opens by default), and open any module's settings with its **⚙**. **Notifications**: where each module sends its notifications, each with its **⚙**, then the **Alert channels**: each kind of alert on or off as a persistent notification and on your phone. **Weekly report**: the report's settings with a preview of its notification. **Display**: hide the top bar, pick the shortcuts and the restart buttons.

![Settings tab](shot:panel-settings|760)

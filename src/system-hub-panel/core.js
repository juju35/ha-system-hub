/*
 * System Hub sidebar panel (administrators): Status, the modules in four groups (System, Reliability, Maintenance,
 * Devices), and Settings.
 *
 * The tab's illustrated banner as the top bar, the menu button in it, as the ha-* panels (ENT ONE, IPTV); then the tabs on
 * the page's background, as in Smart Comfort: text, the active one underlined, Settings last; a group's modules turned
 * on are sub-tabs under it. The module shown is in the address (/system-hub/<module>, or a group's name for its first). The panel draws its own content from the system_hub/state WebSocket command, read
 * again every 10 seconds while it is shown and after each action; its buttons call the integration's own actions.
 * Settings turns modules on or off and orders the tabs (system_hub/update_settings).
 *
 * Every string comes from the integration's translations (loaded with hass.loadBackendTranslation): the panel's
 * own under selector.panel, the buttons from the entity and action names, the modules from the config flow.
 *
 * https://github.com/juju35/ha-system-hub
 */
export var SYSTEM_HUB_PANEL_VERSION = '5.15.1';
// The backup manager's states while it works
export var SH_BACKUP_RUNNING = ['create_backup', 'receive_backup', 'restore_backup'];
export var SH_DOMAIN = 'system_hub';
export var SH_REFRESH_MS = 10000;
// A state that could not be read (Home Assistant restarting, connection lost): read again after
export var SH_RETRY_MS = 3000;
// Release notes that could not be read, or came back empty, are asked for again: after a minute, then twice as long
// each time, an hour at most
export var SH_NOTES_RETRY_MS = 60000;
export var SH_NOTES_RETRY_MAX_MS = 3600000;
export var SH_MODULE_ICONS = {
  status: 'mdi:heart-pulse',
  system: 'mdi:chip',
  system_host: 'mdi:stethoscope',
  containers: 'mdi:docker',
  watchdog: 'mdi:shield-search',
  marketplace: 'mdi:storefront-outline',
  database: 'mdi:database-outline',
  startup: 'mdi:rocket-launch-outline',
  security: 'mdi:shield-lock-outline',
  backups: 'mdi:backup-restore',
  purge: 'mdi:delete-clock-outline',
  logs: 'mdi:text-box-search-outline',
  silent: 'mdi:access-point-off',
  batteries: 'mdi:battery-heart-variant',
  git_sync: 'mdi:source-branch-sync',
  automations: 'mdi:robot-confused-outline',
  configuration: 'mdi:file-cog-outline',
  house: 'mdi:home-outline',
  outages: 'mdi:flash-alert-outline',
  orphans: 'mdi:ghost-outline',
  settings: 'mdi:cog-outline',
  yaml: 'mdi:code-braces',
};
// The modules (their names when the translations are not loaded yet; the panel shows tab_<module>)
export var SH_MODULE_NAMES = {
  containers: 'Containers',
  database: 'Database',
  startup: 'Startup',
  security: 'Security',
  watchdog: 'Watchdog',
  marketplace: 'Marketplace',
  backups: 'Backups',
  purge: 'Purge',
  logs: 'Logs',
  silent: 'Silent devices',
  batteries: 'Batteries',
  git_sync: 'Git Sync',
  automations: 'Automations',
  orphans: 'Orphans',
};
// The tabs under the toolbar: Status, one per group of modules (its modules as sub-tabs), Settings last
export var SH_GROUPS = {
  // Host health: a tab of its own beside Resources, with the Supervisor only (no module to turn on)
  system: ['system', 'system_host', 'containers', 'database', 'startup'],
  // A group of its own: one module, its sections as sub-tabs (SH_SUBTABS)
  security: ['security', 'security_accounts', 'security_system', 'security_outbound'],
  // Configuration: a tab of its own after the modules (nothing to turn on)
  reliability: ['logs', 'watchdog', 'outages', 'automations', 'configuration'],
  maintenance: ['marketplace', 'backups', 'purge', 'git_sync'],
  // House: a tab of its own after the modules (nothing to turn on)
  devices: ['silent', 'batteries', 'orphans', 'house'],
};
// A module whose sections are sub-tabs: the first keeps the module's name (and its address, /system-hub/security)
export var SH_SUBTABS = { security: ['security', 'security_accounts', 'security_system', 'security_outbound'] };
export var SH_SUBTAB_ICONS = {
  security: 'mdi:login-variant',
  security_accounts: 'mdi:account-key-outline',
  security_system: 'mdi:puzzle-outline',
  security_outbound: 'mdi:lan-connect',
};
// The module a tab shows: a sub-tab's module, else the tab itself
export function shTabBase(tab) {
  return Object.keys(SH_SUBTABS).find((m) => SH_SUBTABS[m].includes(tab)) || tab;
}
// The group of a tab; Status and Settings are groups of their own
export function shGroupOf(tab) {
  return Object.keys(SH_GROUPS).find((g) => SH_GROUPS[g].includes(tab)) || tab;
}
// The tabs with the ones of a group side by side: the groups in the order of their first tab
export function shGroupTabs(tabs) {
  var order = [...new Set(tabs || [])];
  return [...new Set(order.map(shGroupOf))].flatMap((g) => order.filter((t) => shGroupOf(t) === g));
}
// Every tab in its order, the ones not in it yet after (each in its group)
export function shAllTabs(tabs) {
  var order = [...(tabs || [])];
  return shGroupTabs([...order, ...['status', 'system', ...Object.keys(SH_MODULE_NAMES)].filter((t) => !order.includes(t))]);
}
// Automations tab: the items shown per list before "Show more", as in the Automations card
export var SH_AUTO_MAX = 5;
// Git Sync tab: the list of changed files is folded beyond this many
export var SH_GIT_FILES_MAX = 5;

// The size of an update from its versions (v1.2.3 → v1.3.0: minor); null when they are not numbers
export function shChange(from, to) {
  var parse = (v) => String(v || '').replace(/^v/i, '').split(/[.+-]/).slice(0, 3).map(Number);
  var a = parse(from);
  var b = parse(to);
  if (a.length < 2 || b.length < 2 || [...a, ...b].some((x) => Number.isNaN(x))) return null;
  if (b[0] !== a[0]) return 'major';
  if (b[1] !== a[1]) return 'minor';
  return 'patch';
}

// Markdown and HTML left out, on one line
export function shPlain(text) {
  return String(text || '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/!\[[^\]]*\]\([^)]*\)/g, ' ')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/^\s{0,3}(#{1,6}|[-*+]|\d+\.)\s+/gm, '')
    .replace(/[`*_>~]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

// The start of release notes in plain text, about 160 characters
export function shExcerpt(text) {
  var plain = shPlain(text);
  return plain.length > 160 ? `${plain.slice(0, 157).trimEnd()}…` : plain;
}

// A hue of its own for a name, for the initials that stand in for a missing logo
// juju35's projects, as the showcase site draws them (homeassistant-projects, src/data/projects.yaml): the MDI icon and
// the accent of each repository, for the Updates tab's cards of those without a picture of their own (the cards).
// A logo MDI doesn't have (Matter, Immich…) is given as its path, on the same 24 × 24 grid.
// A project missing here gets its kind's icon or its initial; the former names of the renamed repositories point to the current ones.
export var SH_PROJECTS = {
  'ha-weather-card': ['weather-partly-cloudy', '#f5a623'],
  'ha-uv-card': ['sun-wireless', '#f2b100'],
  'ha-climate-air-card': ['air-conditioner', '#039be5'],
  'ha-smart-comfort': ['home-thermometer', '#31b3a1'],
  'ha-heating-card': ['radiator', '#ef6c00'],
  'ha-room-card': ['floor-plan', '#5b6cf0'],
  'ha-scene-card': ['palette', '#8e24aa'],
  'ha-energy-card': ['solar-power-variant', '#f9a825'],
  'ha-energy-hub': ['solar-power-variant', '#f9a935'],
  'ha-zlinky-card': ['meter-electric', '#43a047'],
  'ha-hilo-card': ['home-lightning-bolt-outline', '#f7a01d'],
  'ha-cover-card': ['window-shutter', '#5c6bc0'],
  'ha-utility-meter-card': ['water-pump', '#0288d1'],
  'ha-peak-offpeak-card': ['clock-outline', '#0d9488'],
  'ha-tempo-card': ['calendar-blank-multiple', '#1e88e5'],
  'ha-ecowatt-card': ['lightning-bolt', '#43a047'],
  'ha-plant-card': ['sprout', '#2e9e5b'],
  'ha-pool-card': ['pool', '#00acc1'],
  'ha-vivarium-card': ['fishbowl', '#0288d1'],
  'ha-garden-card': ['sprinkler-variant', '#43a047'],
  'ha-waste-card': ['trash-can', '#7cb342'],
  'ha-presence-card': ['home-account', '#5b6cf0'],
  'ha-tracker-card': ['map-marker-radius', '#3949ab'],
  'ha-findmy': ['map-marker-radius', '#35b5d4'],
  'ha-alarm-card': ['shield-home', '#ed5f68'],
  'ha-smartlock-card': ['lock-smart', '#43a047'],
  'ha-opening-card': ['door-open', '#9a6a3a'],
  'ha-camera': ['cctv', '#ed5f68'],
  'ha-baby-monitor-card': ['baby-carriage', '#534ab7'],
  'ha-tapo': ['webcam', '#ed5f68'],
  'ha-family-link': ['M11.62,1.05 L11.22,1.22 L11.00,1.39 L2.98,8.74 L2.75,9.01 L2.59,9.33 L11.62,8.65 Z M21.41,9.33 L21.25,9.01 L21.05,8.77 L13.00,1.39 L12.71,1.18 L12.38,1.05 L12.38,8.65 Z M17.93,14.99 L21.23,10.68 L21.39,10.39 L21.48,10.10 L12.38,9.41 L12.38,14.64 Z M2.52,10.10 L2.66,10.51 L2.81,10.74 L6.07,14.99 L11.62,14.64 L11.62,9.41 Z M12.38,21.72 L12.86,21.50 L13.12,21.26 L17.38,15.72 L12.38,15.40 Z M6.62,15.72 L10.88,21.26 L11.21,21.55 L11.62,21.72 L11.62,15.40 Z M1.96,18.06 L1.66,18.18 L1.45,18.32 L1.27,18.50 L1.00,18.87 L2.44,19.22 L3.27,20.39 L4.13,19.22 L6.54,22.46 L6.85,22.75 L7.14,22.90 L7.39,22.97 L7.64,23.00 L11.31,22.98 L11.64,22.89 L11.93,22.73 L12.18,22.50 L12.43,22.18 L12.09,22.22 L11.77,22.21 L11.38,22.12 L11.08,21.99 L10.80,21.81 L10.61,21.63 L10.00,20.85 L9.35,21.70 L7.01,18.54 L6.70,18.26 L6.40,18.10 L6.16,18.03 L5.91,18.00 L2.37,18.00 Z', '#9f6ff1'],
  'ha-doorbell-card': ['doorbell-video', '#fb8c00'],
  'ha-smart-appliance-card': ['dishwasher', '#039be5'],
  'ha-vacuum-card': ['robot-vacuum', '#ea0029'],
  'ha-vacuum-map': ['floor-plan', '#31b3a1'],
  'ha-mower-card': ['robot-mower', '#5a9e3c'],
  'ha-printer-scanner-card': ['printer', '#0096d6'],
  'ha-hp': ['printer', '#31b3a1'],
  'ha-workshop-panel': ['hammer-wrench', '#31817a'],
  'ha-3d-printer-card': ['printer-3d-nozzle', '#00ae42'],
  'ha-filament-card': ['printer-3d-nozzle', '#e8590c'],
  'ha-pet-card': ['paw', '#ff7043'],
  'ha-internet-box-card': ['router-wireless', '#cd1e25'],
  'ha-speedtest-card': ['speedometer', '#00897b'],
  'ha-router-card': ['router-network', '#0277bd'],
  'ha-nas-card': ['nas', '#00b46e'],
  'ha-switch-card': ['switch', '#5b6cf0'],
  'ha-docker-card': ['docker', '#2496ed'],
  'ha-dns-filter-card': ['shield-check', '#68bc71'],
  'ha-reverse-proxy': ['web', '#4d596f'],
  'ha-proxmox': ['M4.928 1.825c-1.09.553-1.09.64-.07 1.78 5.655 6.295 7.004 7.782 7.107 7.782.139.017 7.971-8.542 8.058-8.801.034-.07-.208-.312-.519-.536-.415-.312-.864-.433-1.712-.467-1.59-.104-2.144.242-4.115 2.455-.899 1.003-1.66 1.833-1.66 1.833-.017 0-.76-.813-1.642-1.798S8.473 2.1 8.127 1.91c-.796-.45-2.421-.484-3.2-.086zM1.297 4.367C.45 4.695 0 5.007 0 5.248c0 .121 1.331 1.678 2.94 3.459 1.625 1.78 2.939 3.268 2.939 3.302 0 .035-1.331 1.522-2.94 3.303C1.314 17.11.017 18.683.035 18.822c.086.467 1.504 1.055 2.541 1.055 1.678-.018 2.058-.312 5.603-4.202 1.78-1.954 3.233-3.614 3.233-3.666 0-.069-1.435-1.694-3.199-3.63-2.3-2.508-3.423-3.632-3.96-3.874-.812-.398-2.126-.467-2.956-.138zm18.467.12c-.502.26-1.764 1.505-3.943 3.891-1.763 1.937-3.199 3.562-3.199 3.631 0 .07 1.453 1.712 3.234 3.666 3.544 3.89 3.925 4.184 5.602 4.202 1.038 0 2.455-.588 2.542-1.055.017-.156-1.28-1.712-2.905-3.493-1.608-1.78-2.94-3.285-2.94-3.32 0-.034 1.332-1.539 2.94-3.32C22.72 6.91 24.017 5.352 24 5.214c-.087-.45-1.366-.968-2.473-1.038-.795-.034-1.21.035-1.763.312zM7.954 16.973c-2.144 2.369-3.908 4.374-3.943 4.46-.034.07.208.312.52.537.414.311.864.432 1.711.467 1.574.103 2.161-.26 4.15-2.508.864-.968 1.608-1.78 1.625-1.78s.761.812 1.643 1.798c2.023 2.248 2.559 2.576 4.132 2.49.848-.035 1.297-.156 1.712-.467.311-.225.553-.467.519-.536-.087-.26-7.92-8.819-8.058-8.801-.069 0-1.867 1.954-4.011 4.34z', '#4d596f'],
  'ha-ups-card': ['power-plug-battery', '#43a047'],
  'ha-uptime-card': ['server-network', '#26a69a'],
  'ha-certificate-card': ['certificate', '#5e35b1'],
  'ha-seedbox-card': ['download-network', '#2e7d32'],
  'ha-ev-charger-card': ['ev-station', '#2f80ed'],
  'ha-vehicle-card': ['car', '#e1b000'],
  'ha-renault-picture': ['M17.463 11.99l-4.097-7.692-.924 1.707 3.213 5.985-5.483 10.283L4.69 11.99 11.096 0H9.27L2.882 11.99 9.269 24h1.807zm3.655 0L14.711 0h-1.807L6.517 11.99l4.117 7.712.904-1.707-3.193-6.005 5.463-10.263L19.29 11.99 12.904 24h1.807Z', '#4396f1'],
  'ha-orange-internet-on-the-move': ['car-connected', '#4396f1'],
  'ha-vehicle-consumption': ['gauge', '#4396f1'],
  'ha-carburants-france': ['gas-station', '#f9a935'],
  'ha-calendar-card': ['calendar-month', '#5b6cf0'],
  'ha-todo-card': ['format-list-checks', '#1e88e5'],
  'ha-timer-card': ['timer-outline', '#fb8c00'],
  'ha-parcel': ['package-variant-closed', '#35b5d4'],
  'ha-wifi-card': ['qrcode-scan', '#039be5'],
  'ha-wero-card': ['qrcode', '#b8a400'],
  'ha-media-card': ['speaker-multiple', '#8e24aa'],
  'ha-public-transport': ['bus', '#4396f1'],
  'ha-saint-of-the-day': ['calendar-star', '#9f6ff1'],
  'ha-pronote-card': ['school', '#2e7d32'],
  'ha-ent-skolengo': ['school', '#2f6fed'],
  'ha-ent-ecoledirecte': ['school', '#0066a8'],
  'ha-stock-card': ['chart-line', '#00897b'],
  'ha-github': ['github', '#5b73ee'],
  'ha-system-hub': ['home-assistant', '#5b73ee'],
  'ha-backup-card': ['backup-restore', '#546e7a'],
  'ha-school-canteen': ['silverware-fork-knife', '#47bc75'],
  'ha-sorties-france': ['ticket-confirmation', '#7952cf'],
  'ha-cinema-showtimes': ['movie-open-play', '#7247b9'],
  'ha-family-day-card': ['bag-personal', '#d81b60'],
  'ha-remote-card': ['television', '#546e7a'],
  'ha-sky-card': ['weather-sunny', '#ffa000'],
  'ha-device-card': ['devices', '#009688'],
  'ha-maintenance': ['tools', '#31b3a1'],
  'ha-assist-card': ['robot-happy', '#7e57c2'],
  'ha-rain-card': ['weather-pouring', '#1e88e5'],
  'ha-safety-card': ['smoke-detector-variant', '#e53935'],
  'ha-water-heater-card': ['water-boiler', '#e8590c'],
  'ha-ent-one': ['notebook-edit', '#47bc75'],
  'ha-ent-educartable': ['bag-personal', '#47bc75'],
  'ha-flight-board-card': ['airplane', '#2f80ed'],
  'ha-train-board-card': ['train', '#2f7de1'],
  'ha-light-card': ['floor-lamp', '#f59f00'],
  'ha-house-rules': ['home-automation', '#5b73ee'],
  'ha-notify-hub': ['bell-ring', '#5b73ee'],
  'ha-scheduler-card': ['calendar-clock', '#0f8b8d'],
  'ha-power-device-card': ['power-plug-outline', '#f08c00'],
  'ha-water-pump-card': ['water-pump', '#2b8be6'],
  'ha-console-card': ['gamepad-variant', '#5b5bd6'],
  'ha-zigbee-card': ['zigbee', '#b07a00'],
  'ha-matter-card': ['M7.13 6.3c1.01 0.82 2.21 1.37 3.48 1.6V1.07l1.39-0.8 1.39 0.8v6.83c1.28-0.23 2.48-0.78 3.49-1.6l2.53 1.45c-4.11 4.06-10.71 4.06-14.82 0z m3.07 17.43C11.66 18.14 8.35 12.42 2.78 10.9v2.92c1.21 0.46 2.29 1.23 3.13 2.22L0 19.45v1.6l1.39 0.8 5.91-3.41c0.44 1.22 0.56 2.54 0.36 3.82z m11.03-12.83C15.66 12.42 12.36 18.15 13.82 23.73l2.53-1.46c-0.21-1.28-0.08-2.6 0.36-3.82l5.9 3.4 1.39-0.8v-1.6l-5.91-3.41c0.84-0.99 1.92-1.76 3.13-2.23z', '#5b5bd6'],
  'ha-zwave-card': ['z-wave', '#1e6fd9'],
  'ha-bluetooth-card': ['bluetooth', '#1a6fd1'],
  'ha-cloud-card': ['cloud', '#2f80ed'],
  'ha-liquid-glass': ['theme-light-dark', '#0a84ff'],
  'ha-neutral': ['circle-half-full', '#2563eb'],
  'ha-christmas': ['pine-tree', '#c8102e'],
  'ha-seasons': ['leaf', '#2f8f5b'],
  'ha-dashboard-header': ['page-layout-header', '#c2387f'],
  'ha-wall-panel': ['tablet-dashboard', '#2f6fdc'],
  'ha-solar-forecast-card': ['sun-clock', '#f59f00'],
  'ha-solar-roof-card': ['solar-panel-large', '#1c7ed6'],
  'ha-solar-router-card': ['sun-wireless', '#2f9e44'],
  'ha-tank-card': ['storage-tank', '#e8590c'],
  'ha-meal-card': ['silverware-fork-knife', '#f76707'],
  'ha-chores-card': ['broom', '#7048e8'],
  'ha-countdown-card': ['calendar-star', '#d6336c'],
  'ha-sports-card': ['scoreboard', '#1098ad'],
  'ha-pc-card': ['desktop-tower-monitor', '#4263eb'],
  'ha-media-server-card': ['play-box-multiple', '#ae3ec9'],
  'ha-immich-card': ['M12,2.2C13.9,2.2 15.3,3.8 15.3,5.6C15.3,7.3 14.3,9 12,11.2C9.7,9 8.7,7.3 8.7,5.6C8.7,3.8 10.1,2.2 12,2.2M21.8,12C21.8,13.9 20.2,15.3 18.4,15.3C16.7,15.3 15,14.3 12.8,12C15,9.7 16.7,8.7 18.4,8.7C20.2,8.7 21.8,10.1 21.8,12M12,21.8C10.1,21.8 8.7,20.2 8.7,18.4C8.7,16.7 9.7,15 12,12.8C14.3,15 15.3,16.7 15.3,18.4C15.3,20.2 13.9,21.8 12,21.8M2.2,12C2.2,10.1 3.8,8.7 5.6,8.7C7.3,8.7 9,9.7 11.2,12C9,14.3 7.3,15.3 5.6,15.3C3.8,15.3 2.2,13.9 2.2,12Z', '#4250af'],
  'ha-mailbox-card': ['mailbox', '#e03131'],
  'ha-routine-card': ['weather-sunset-up', '#7c4ddb'],
  'ha-timeline-card': ['timeline-clock-outline', '#2f6fde'],
  'ha-guest-card': ['account-heart', '#1e8e5a'],
  'ha-tide-card': ['waves', '#0c8599'],
  'ha-tv-guide-card': ['television-play', '#ae3ec9'],
  'ha-airing-card': ['window-open-variant', '#66a80f'],
  'ha-energy-ranking-card': ['flash', '#c77700'],
  'ha-family-panel': ['human-male-female-child', '#9f6ff1'],
  'ha-vehicle-panel': ['car', '#4396f1'],
  'ha-homelab-panel': ['server', '#4d596f'],
  'ha-network-panel': ['lan', '#4d596f'],
  'ha-social-stats': ['account-multiple-plus', '#ea5f9f'],
  'ha-hypervisor-card': ['server', '#2f80d1'],
  'ha-media-hub': ['movie-open-play', '#ea5f9f'],
  'ha-pellet-stock-card': ['fire', '#c26d1f'],
  'ha-water-softener-card': ['water-sync', '#0284c7'],
  'ha-home-autonomy-card': ['home-clock', '#0d9488'],
  'ha-home-efficiency-card': ['home-thermometer', '#0284c7'],
  'ha-firewood-card': ['campfire', '#b45309'],
  'ha-freezer-card': ['fridge', '#039be5'],
  'ha-home-maintenance-card': ['wrench-clock', '#37977d'],
  'ha-laundry-card': ['tshirt-crew', '#398cbe'],
  'ha-solar-shading-card': ['white-balance-sunny', '#d69327'],
  'ha-condensation-card': ['water-percent', '#3196bf'],
  'ha-garage-card': ['garage-variant', '#4f63c9'],
  'ha-greenhouse-card': ['greenhouse', '#2b8a52'],
  'ha-vegetable-garden-card': ['sprout', '#5f8f1f'],
  'ha-chicken-coop-card': ['bird', '#d0662a'],
  'ha-beehive-card': ['beehive-outline', '#c99000'],
  'ha-compost-card': ['compost', '#8b6a3e'],
  'ha-frost-card': ['snowflake-thermometer', '#11849a'],
  'ha-standby-card': ['power-standby', '#c27400'],
  'ha-energy-budget-card': ['piggy-bank-outline', '#c27400'],
  'ha-heating-cost-card': ['radiator', '#2b8a52'],
  'ha-subscriptions-card': ['calendar-sync', '#2f6fc4'],
  'ha-outdoor-panel': ['tree', '#43a047'],
  'ha-second-home': ['home-group', '#3f78c4'],
  'ha-cooking-card': ['grill', '#c2410c'],
  'ha-toilet-card': ['toilet', '#0f8a8a'],
  'ha-vpn-card': ['vpn', '#1f62c4'],
  'ha-starter': ['rocket-launch-outline', '#0891b2'],
  'ha-generator-card': ['engine-outline', '#b45309'],
  'ha-surf-card': ['surfing', '#0e7490'],
  'ha-van-card': ['van-utility', '#1f7f95'],
  'ha-ai-card': ['brain', '#6d5bd0'],
  'ha-breach-card': ['shield-alert', '#c0392b'],
  'ha-cloud-bill-card': ['cloud-outline', '#1971c2'],
  'ha-care-panel': ['home-heart', '#7a5590'],
  'ha-carbon-card': ['leaf', '#2f9e44'],
  'ha-wine-cellar-card': ['bottle-wine', '#8c2238'],
  'ha-sleep-card': ['sleep', '#6d5cc0'],
  'ha-fitness-card': ['run', '#1f9d57'],
  'ha-medication': ['pill', '#0b8199'],
  'ha-mqtt-card': ['message-processing', '#660066'],
  'ha-tariff-card': ['scale-balance', '#1f7a44'],
  'ha-load-shedding-card': ['M12.4 2.2L3 14H9.2L8 22L14.6 14.4V10.4H10.8L14 3.4ZM16.4 10.5H18.6V18.5H16.4ZM20.2 10.5H22.4V18.5H20.2Z', '#b3541e'],
  'ha-hubeau': ['waves', '#0b6f95'],
  'ha-security-panel': ['shield-home', '#2f5fb0'],
  'ha-lorawan-card': ['radio-tower', '#2f8f5b'],
  'ha-product-recalls': ['alert-decagram', '#c62828'],
  'ha-commute-card': ['clock-outline', '#1565c0'],
  'ha-charging-stations-france': ['ev-station', '#2e7d32'],
  'ha-snow': ['image-filter-hdr', '#1e6fb8'],
  'ha-pet-health': ['paw', '#8a5a2b'],
  'ha-esphome-card': ['chip', '#14794f'],
  'ha-baby-care-card': ['baby-face-outline', '#8e44ad'],
  'ha-budget-card': ['email-outline', '#2e7d46'],
  'ha-documents': ['file-document-outline', '#1e6fb8'],
  'ha-radar-card': ['radar', '#1e6fb8'],
  'ha-kubernetes-card': ['kubernetes', '#326ce5'],
  'ha-intrusion-card': ['shield-lock-outline', '#c2382b'],
  'ha-risques-france': ['home-alert-outline', '#c46a00'],
  'ha-sms': ['message-text-outline', '#2e8b46'],
  'ha-rental-panel': ['home-city-outline', '#308992'],
  'ha-epaper': ['newspaper-variant-outline', '#424b59'],
};
export var SH_PROJECT_RENAMED = {
  'ha-freebox-card': 'ha-internet-box-card',
  'ha-dockhand-card': 'ha-docker-card',
  'ha-roborock-card': 'ha-vacuum-card',
  'ha-renault-card': 'ha-vehicle-card',
  'ha-ugreen-nas-card': 'ha-nas-card',
  'ha-hp-printer-card': 'ha-printer-scanner-card',
  'ha-printer-card': 'ha-printer-scanner-card',
  'ha-home-connect-card': 'ha-smart-appliance-card',
  'ha-home-camera-card': 'ha-camera',
  'ha-zoraxy': 'ha-reverse-proxy',
  'ha-switch': 'ha-switch-card',
  'ha-github-card': 'ha-github',
  'ha-aquarium-card': 'ha-vivarium-card',
  'ha-photo-server-card': 'ha-immich-card',
  'ha-cinema-france': 'ha-cinema-showtimes',
};

// The project of an update, from its release notes' address on GitHub (github.com/juju35/<repository>/…)
export function shProject(url) {
  var m = /^https:\/\/github\.com\/juju35\/([^/?#]+)/i.exec(String(url || ''));
  if (!m) return null;
  var slug = m[1].toLowerCase().replace(/\.git$/, '');
  var found = SH_PROJECTS[SH_PROJECT_RENAMED[slug] || slug];
  if (!found) return null;
  return found[0].startsWith('M') ? { path: found[0], accent: found[1] } : { icon: `mdi:${found[0]}`, accent: found[1] };
}

// The icon a repository of juju35 ships (images/icon.svg), read by the browser from jsDelivr at the tag of the release:
// a project newer than this version of System Hub has its icon too. SH_PROJECTS stands in when it doesn't load
export function shProjectIcon(url) {
  var m = /^https:\/\/github\.com\/juju35\/([\w.-]+)\/releases\/tag\/([\w.-]+)$/i.exec(String(url || ''));
  return m ? `https://cdn.jsdelivr.net/gh/juju35/${m[1]}@${m[2]}/images/icon.svg` : null;
}

export function shHue(name) {
  var h = 0;
  for (var c of String(name || '')) h = (h * 31 + c.charCodeAt(0)) % 360;
  return `hsl(${h} 55% 48%)`;
}

// A selector finding the same button or row again once the panel is drawn anew (null when nothing names it)
export function shFocusSelector(el) {
  var attrs = ['data-subtab', 'data-action', 'data-id', 'data-more', 'data-entity', 'data-act', 'data-tab-move', 'data-dir', 'data-view', 'data-chart', 'data-hours', 'data-kind', 'data-value', 'data-node'];
  var esc = (v) => (typeof CSS !== 'undefined' && CSS.escape ? CSS.escape(v) : String(v).replace(/["\\]/g, '\\$&'));
  var parts = attrs.filter((a) => el.hasAttribute?.(a)).map((a) => `[${a}="${esc(el.getAttribute(a))}"]`);
  // With its tag: a dialog's backdrop (a div, never focused) has the same action as its Cancel button
  return parts.length ? `${el.localName || ''}${parts.join('')}` : null;
}

// Whether a call failed because the connection dropped, as it does when Home Assistant restarts
export function shDropped(err) {
  return /connection|lost|closed/i.test(String(err?.message || err?.code || err));
}

// Copies text to the clipboard. The Clipboard API exists only in a secure context (HTTPS, localhost): over plain HTTP
// (Home Assistant reached by its LAN address) it falls back to a hidden textarea and execCommand('copy'), then gives
// the focus back. Throws when neither works, so that the caller never shows a false success (#206)
export async function shCopyText(text, root) {
  try {
    if (!navigator.clipboard?.writeText) throw new Error('Clipboard API unavailable');
    await navigator.clipboard.writeText(text);
  } catch (error) {
    var previous = root?.activeElement || document.activeElement;
    var field = document.createElement('textarea');
    field.value = text;
    field.readOnly = true;
    field.style.cssText = 'position:fixed;top:0;left:0;opacity:0;pointer-events:none';
    document.body.appendChild(field);
    try {
      field.focus({ preventScroll: true });
      field.select();
      if (!document.execCommand?.('copy')) throw error;
    } finally {
      field.remove();
      previous?.focus?.({ preventScroll: true });
    }
  }
}

// The words of an error: a WebSocket one is {code, message}, or {error: {code, message}} when the connection was lost;
// a REST one carries its body
export function shErr(err) {
  if (err == null) return '';
  if (typeof err !== 'object') return String(err);
  // The frontend's fetch answers { error: 'Request error' } when the request never got an answer (connection cut)
  var text = err.message || err.error?.message || err.body?.message || err.error?.code || err.code || (typeof err.error === 'string' ? err.error : '');
  if (typeof text === 'string' && text) return text;
  // A form's errors by field (a 400 of a flow), never "[object Object]"
  var errors = err.body?.errors;
  if (errors && typeof errors === 'object') return Object.values(errors).flat().map(String).join(' · ');
  try {
    return JSON.stringify(text || err.body || err);
  } catch (_err) {
    return String(err);
  }
}

// An integration's name as its users know it
export var SH_INTEGRATIONS = { zha: 'ZHA', mqtt: 'MQTT', zwave_js: 'Z-Wave', matter: 'Matter', esphome: 'ESPHome', deconz: 'deCONZ', bluetooth: 'Bluetooth' };
export function shIntegration(domain) {
  return SH_INTEGRATIONS[domain] || domain;
}

export function shEsc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}

export function shNum(value) {
  var n = Number.parseFloat(value);
  return Number.isFinite(n) ? n : null;
}

export function shDownloadCsv(filename, csvText, root) {
  var blob = new Blob([`\ufeff${csvText}\r\n`], { type: 'text/csv;charset=utf-8' });
  var url = URL.createObjectURL(blob);
  var a = document.createElement('a');
  a.href = url;
  a.download = filename;
  (root || document.body).appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

// Prints a tabular report through a hidden iframe so large tables (Inventory, Batteries) format cleanly as A4 PDF.
export function shPrintTable({ title, subtitle, columns, rows, color = true, orientation = 'portrait', blurCols = new Set(), blur = false }) {
  if (typeof document?.createElement !== 'function' || !document?.body) return;
  var small = orientation === 'portrait' || columns.length > 11;
  var ths = columns
    .map((c) => {
      var st = c.widthMm ? ` style="width:${c.widthMm}mm;max-width:${c.widthMm}mm;word-break:break-word"` : '';
      return `<th${st}>${shEsc(c.label)}</th>`;
    })
    .join('');
  var trs = rows
    .map((row) => {
      var tds = columns
        .map((c) => {
          var st = c.widthMm ? ` style="width:${c.widthMm}mm;max-width:${c.widthMm}mm;word-break:break-word"` : '';
          var val = row[c.key];
          if (c.html && typeof val === 'string') return `<td${st}>${val}</td>`;
          var text = String(val ?? '–');
          var isBlur = blur && blurCols.has(c.key);
          if (isBlur) text = text.replace(/[0-9a-fA-F]/g, () => '0123456789abcdef'[Math.floor(Math.random() * 16)]);
          var colTint = color && row._tint?.[c.key] ? `<b style="color:${row._tint[c.key]}">${shEsc(text)}</b>` : shEsc(text).replace(/\n/g, '<br>');
          return `<td${st}${isBlur ? ' class="bl"' : ''}>${colTint}</td>`;
        })
        .join('');
      return `<tr>${tds}</tr>`;
    })
    .join('');
  var html = `<!doctype html><html><head><meta charset="utf-8"><title>${shEsc(title)}</title><style>@page{size:A4 ${orientation};margin:8mm 8mm 12mm;@bottom-right{content:counter(page) "/" counter(pages);font:8pt Arial,sans-serif;color:#444}}
    body{font-family:Arial,sans-serif;font-size:${small ? 7.5 : 9}pt;color:#000;margin:0}
    th.ttl{background:#fff;border:none;border-bottom:.5pt solid #999;padding:0 0 2mm;font-size:13pt;text-align:left}
    th.ttl small{font-size:8pt;font-weight:normal;color:#444;margin-left:3mm}
    table{border-collapse:collapse;width:100%}th,td{border:.5pt solid #999;padding:1mm 1.4mm;text-align:left;vertical-align:top}
    td.bl{color:transparent;text-shadow:0 0 5px #000;-webkit-print-color-adjust:exact;print-color-adjust:exact}
    th{background:${color ? '#dce8f6' : '#e8e8e8'}}${color ? 'body{-webkit-print-color-adjust:exact;print-color-adjust:exact}tbody tr:nth-child(even) td{background:#f5f7fa}th.ttl{background:#fff;color:#1b4f8a}' : ''}
    thead{display:table-header-group}tr{page-break-inside:avoid}img{width:${small ? 48 : 64}px;height:${small ? 48 : 64}px;object-fit:cover;margin:1px;border-radius:3px}</style></head><body>
    <table><thead><tr><th class="ttl" colspan="${columns.length}">${shEsc(title)}<small>${shEsc(subtitle)}</small></th></tr><tr>${ths}</tr></thead><tbody>${trs}</tbody></table></body></html>`;
  var frame = document.createElement('iframe');
  frame.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0';
  document.body.appendChild(frame);
  var doc = frame.contentDocument;
  doc.open();
  doc.write(html);
  doc.close();
  var printed = false;
  var go = () => {
    if (printed) return;
    printed = true;
    try {
      frame.contentWindow.focus();
      frame.contentWindow.print();
    } catch {
      /* Print blocked or unsupported. */
    }
    setTimeout(() => frame.remove(), 60000);
  };
  var imgs = [...doc.images];
  var left = imgs.length;
  if (!left) return go();
  imgs.forEach((im) => {
    var fin = () => {
      if (--left <= 0) go();
    };
    if (im.complete) fin();
    else im.onload = im.onerror = fin;
  });
  setTimeout(go, 20000);
}

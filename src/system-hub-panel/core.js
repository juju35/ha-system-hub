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
// A project missing here keeps its initial; the former names of the renamed repositories point to the current ones.
export var SH_PROJECTS = {
  'ha-weather-card': ['weather-partly-cloudy', '#f5a623'],
  'ha-uv-card': ['sun-wireless', '#f2b100'],
  'ha-climate-air-card': ['air-conditioner', '#039be5'],
  'ha-smart-comfort': ['home-thermometer', '#26a69a'],
  'ha-heating-card': ['radiator', '#ef6c00'],
  'ha-room-card': ['floor-plan', '#5b6cf0'],
  'ha-energy-card': ['solar-power-variant', '#f9a825'],
  'ha-zlinky-card': ['meter-electric', '#43a047'],
  'ha-cover-card': ['window-shutter', '#5c6bc0'],
  'ha-utility-meter-card': ['water-pump', '#0288d1'],
  'ha-tempo-card': ['calendar-blank-multiple', '#1e88e5'],
  'ha-pool-card': ['pool', '#00acc1'],
  'ha-garden-card': ['sprinkler-variant', '#43a047'],
  'ha-waste-card': ['trash-can', '#7cb342'],
  'ha-presence-card': ['home-account', '#5b6cf0'],
  'ha-alarm-card': ['shield-home', '#e5484d'],
  'ha-smartlock-card': ['lock-smart', '#43a047'],
  'ha-camera': ['cctv', '#e5484d'],
  'ha-tapo': ['cctv', '#4acbd6'],
  'ha-doorbell-card': ['doorbell-video', '#fb8c00'],
  'ha-smart-appliance-card': ['dishwasher', '#039be5'],
  'ha-vacuum-card': ['robot-vacuum', '#ea0029'],
  'ha-mower-card': ['robot-mower', '#5a9e3c'],
  'ha-printer-card': ['printer', '#0096d6'],
  'ha-hp': ['printer-wireless', '#0096d6'],
  'ha-3d-printer-card': ['printer-3d-nozzle', '#00ae42'],
  'ha-pet-card': ['paw', '#ff7043'],
  'ha-internet-box-card': ['router-wireless', '#cd1e25'],
  'ha-router-card': ['router-network', '#0277bd'],
  'ha-nas-card': ['nas', '#00b46e'],
  'ha-switch-card': ['switch', '#5b6cf0'],
  'ha-docker-card': ['docker', '#2496ed'],
  'ha-dns-filter-card': ['shield-check', '#68bc71'],
  'ha-reverse-proxy': ['server-network', '#5b6cf0'],
  'ha-proxmox': ['server', '#e57000'],
  'ha-ups-card': ['power-plug-battery', '#43a047'],
  'ha-uptime-card': ['server-network', '#26a69a'],
  'ha-certificate-card': ['certificate', '#5e35b1'],
  'ha-seedbox-card': ['download-network', '#2e7d32'],
  'ha-vehicle-card': ['car', '#e1b000'],
  'ha-renault-picture': ['car-info', '#e1b000'],
  'ha-orange-internet-on-the-move': ['car-wireless', '#ff7900'],
  'ha-vehicle-consumption': ['gauge-low', '#26a69a'],
  'ha-carburants-france': ['gas-station', '#43a047'],
  'ha-calendar-card': ['calendar-month', '#5b6cf0'],
  'ha-parcel': ['package-variant-closed', '#ff7a00'],
  'ha-wifi-card': ['qrcode-scan', '#039be5'],
  'ha-wero-card': ['qrcode', '#b8a400'],
  'ha-media-card': ['speaker-multiple', '#8e24aa'],
  'ha-public-transport': ['bus-clock', '#00897b'],
  'ha-saint-of-the-day': ['calendar-star', '#8e44ad'],
  'ha-pronote-card': ['school', '#2e7d32'],
  'ha-stock-card': ['chart-line', '#00897b'],
  'ha-github': ['github', '#8250df'],
  'ha-system-hub': ['home-analytics', '#03a9f4'],
};
export var SH_PROJECT_RENAMED = {
  'ha-freebox-card': 'ha-internet-box-card',
  'ha-dockhand-card': 'ha-docker-card',
  'ha-roborock-card': 'ha-vacuum-card',
  'ha-renault-card': 'ha-vehicle-card',
  'ha-ugreen-nas-card': 'ha-nas-card',
  'ha-hp-printer-card': 'ha-printer-card',
  'ha-home-connect-card': 'ha-smart-appliance-card',
  'ha-home-camera-card': 'ha-camera',
  'ha-zoraxy': 'ha-reverse-proxy',
  'ha-switch': 'ha-switch-card',
  'ha-github-card': 'ha-github',
};

// The project of an update, from its release notes' address on GitHub (github.com/juju35/<repository>/…)
export function shProject(url) {
  var m = /^https:\/\/github\.com\/juju35\/([^/?#]+)/i.exec(String(url || ''));
  if (!m) return null;
  var slug = m[1].toLowerCase().replace(/\.git$/, '');
  var found = SH_PROJECTS[SH_PROJECT_RENAMED[slug] || slug];
  return found ? { icon: `mdi:${found[0]}`, accent: found[1] } : null;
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

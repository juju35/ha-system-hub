// Unit tests for the sidebar panel: the panel file is evaluated with stubs, no browser needed.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import vm from 'node:vm';

const source = readFileSync(new URL('../custom_components/system_hub/frontend/system-hub-panel.js', import.meta.url), 'utf8');
// The drawings of the house, a file the panel imports: given beforehand here
const houses = readFileSync(new URL('../custom_components/system_hub/frontend/system-hub-houses.js', import.meta.url), 'utf8');
const en = JSON.parse(readFileSync(new URL('../custom_components/system_hub/translations/en.json', import.meta.url), 'utf8'));
const context = {
  HTMLElement: class {
    // The events the panel sends (hass-notification: its toasts)
    dispatchEvent(ev) {
      this.events = [...(this.events || []), ev];
    }
    attachShadow() {
      this.shadowRoot = { querySelector: () => null };
      return this.shadowRoot;
    }
  },
  customElements: { get: () => undefined, define() {} },
  CustomEvent: class {
    constructor(type, init = {}) {
      this.type = type;
      this.detail = init.detail;
    }
  },
  document: { hidden: false },
  setInterval: () => 0,
  clearInterval() {},
  setTimeout: () => 0,
  clearTimeout() {},
};
vm.createContext(context);
vm.runInContext(`(() => {${houses.replace(/^export /gm, '')}\nglobalThis.systemHubHouses = { hmHouseSvg, hmRoomSvg, hmYardSvg };})()`, context);
vm.runInContext(`${source}\nthis.panel = { SystemHubPanel, SH_SCENES, shScene, shBytes, shTone, shSpark, shEsc, shErr, shFormData, shFormSubmit, shFormErrors, shZhaGraph, shZ2mGraph, shMatterGraph, shZwaveGraph, shBluetoothGraph, shZuiNetworks, shZuiTopics, shNetLayout, shTipPlace, shNetHealth, shRedundancy, shFocusSelector };`, context);
const { SystemHubPanel, SH_SCENES, shScene, shBytes, shTone, shSpark, shEsc, shErr, shFormData, shFormSubmit, shFormErrors, shZhaGraph, shZ2mGraph, shMatterGraph, shZwaveGraph, shBluetoothGraph, shZuiNetworks, shZuiTopics, shNetLayout, shTipPlace, shNetHealth, shRedundancy, shFocusSelector } = context.panel;

// The strings as Home Assistant's localize returns them from the integration's English translations
function localize(key, vars = {}) {
  const path = key.replace('component.system_hub.', '').split('.');
  let value = en;
  for (const part of path) value = value?.[part];
  if (typeof value !== 'string') return '';
  return value.replace(/\{(\w+)\}/g, (_m, name) => String(vars[name] ?? `{${name}}`));
}

function panel(state, tab) {
  const p = new SystemHubPanel();
  p._hass = { language: 'en', localize };
  p._localize = localize;
  p._state = state;
  // The tab shown: the System tab unless a test picks another (the panel opens on the first tab)
  p._tab = tab || 'system';
  return p;
}

test('helpers: sizes in base 1024, tones, escaping, sparkline', () => {
  assert.equal(shBytes(512), '512 B');
  assert.equal(shBytes(1536), '1.50 KiB');
  assert.equal(shBytes(250 * 1024 * 1024), '250 MiB');
  assert.equal(shBytes(null), '—');
  assert.equal(shTone(10), 'good');
  assert.equal(shTone(75), 'warn');
  assert.equal(shTone(95), 'bad');
  assert.equal(shTone(null), '');
  assert.equal(shEsc('<a href="x">'), '&#60;a href=&#34;x&#34;&#62;');
  assert.equal(shSpark([5]), '');
  assert.match(shSpark([0, 50, 100]), /<polyline points="0.0,30.0 50.0,15.0 100.0,0.0"\/>/);
});

test('every string the panel uses is in the translations', () => {
  const keys = new Set([...source.matchAll(/_t\('(\w+)'/g)].map((m) => m[1]));
  const options = en.selector.panel.options;
  for (const key of keys) assert.ok(options[key], `selector.panel.options.${key}`);
  for (const key of ['core', 'supervisor', 'addon']) assert.ok(options[key], key);
});

test('tabs: System, the modules turned on in the order chosen, Settings last', () => {
  const p = panel({ loaded: true, modules: ['batteries', 'watchdog'], tabs: ['batteries', 'system', 'containers', 'watchdog'] });
  assert.deepEqual([...p._tabs()], ['batteries', 'system', 'watchdog', 'yaml', 'settings']);
  assert.deepEqual([...panel({ loaded: false })._tabs()], ['system', 'settings']);
});

test('system tab: rings, history charts and their periods, or how to add System Monitor', async () => {
  const state = {
    loaded: true,
    modules: [],
    tabs: ['system'],
    system: [
      { key: 'processor_use', entity_id: 'sensor.cpu', name: 'CPU', state: '95', unit: '%' },
      { key: 'memory_use_percent', entity_id: 'sensor.ram', name: 'RAM', state: '40', unit: '%' },
      { key: 'disk_use_percent', entity_id: 'sensor.disk', name: 'Disk usage /', state: '40', unit: '%' },
      { key: 'throughput_network_in', entity_id: 'sensor.rx', name: 'Network in eth0', state: '1.5', unit: 'MB/s' },
    ],
  };
  const p = panel(state);
  const calls = [];
  const now = Date.now() / 1000;
  p._hass.callWS = async (msg) => {
    calls.push(msg);
    return Object.fromEntries(msg.entity_ids.map((id) => [id, [{ s: '10', lu: now - 3600 }, { s: '30', lu: now - 60 }]]));
  };
  let html = p._content();
  assert.match(html, /class="ring link" data-more="sensor.cpu"/);
  assert.match(html, /<b>95<\/b><span>%<\/span>/);
  assert.match(html, /CPU, RAM and temperature/);
  assert.match(html, /data-action="period" data-chart="system" data-hours="24" aria-pressed="true"/);
  assert.match(html, /Loading/);
  await new Promise((resolve) => setImmediate(resolve));
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(calls[0].type, 'history/history_during_period');
  html = p._content();
  assert.match(html, /<polyline points="[^"]+" stroke="#03a9f4"\/>/);
  assert.match(html, /Network/);
  assert.match(html, /Disk usage/);
  assert.match(panel({ loaded: true, modules: [], tabs: ['system'], system: [] })._content(), /domain=systemmonitor/);
});

test('containers tab: the down ones first, monitoring only (no restart button)', () => {
  const html = panel(
    {
      loaded: true,
      modules: ['containers'],
      tabs: ['containers'],
      containers: {
        last_update: '2026-11-10T20:00:00+00:00',
        containers: [
          { slug: 'homeassistant', name: 'Home Assistant Core', kind: 'core', state: 'started', cpu_percent: 12, memory_percent: 30, memory_usage: 300 * 1048576, version: '2026.11.0' },
          { slug: 'mosquitto', name: 'Mosquitto <broker>', kind: 'addon', state: 'stopped', down: true, update_available: true, version_latest: '7.0' },
        ],
        history: { homeassistant: [['t1', 10, 30], ['t2', 20, 31]] },
      },
    },
    'containers',
  )._content();
  assert.ok(html.indexOf('Mosquitto &#60;broker&#62;') < html.indexOf('Home Assistant Core'));
  assert.match(html, /Update 7\.0/);
  assert.match(html, /300 MiB/);
  assert.match(html, /<polyline/);
  assert.doesNotMatch(html, /restart/i);
  assert.match(html, /data-action="containers_refresh"/);
});

test('watchdog tab: try again on each unavailable integration', () => {
  const html = panel(
    {
      loaded: true,
      modules: ['watchdog'],
      tabs: ['watchdog'],
      watchdog: { unavailable: [{ entry_id: 'abc', title: 'Hue', domain: 'hue', gave_up: true, since: null }], history: [], reloads: 2 },
    },
    'watchdog',
  )._content();
  assert.match(html, /data-action="watchdog_reset:abc"/);
  assert.match(html, /Given up/);
  assert.match(html, /Check now/);
});

test('watchdog tab (4.21.0): why each integration and device waits, under its row', () => {
  const html = panel(
    {
      loaded: true,
      modules: ['watchdog'],
      tabs: ['watchdog'],
      watchdog: {
        unavailable: [{ entry_id: 'abc', title: 'Hue', domain: 'hue', gave_up: false, since: null }],
        power_cycles: [{ device_id: 'd1', device_name: 'Hub', switch: 'switch.p', delay: 10, off_time: 10, unavailable: true, count: 0 }],
        decisions: [
          { kind: 'integration', id: 'abc', decision: 'waiting', reason: 'grace', until: '2026-12-19T12:05:00Z' },
          { kind: 'device', id: 'd1', decision: 'held', reason: 'gave_up', until: null },
        ],
        history: [],
      },
    },
    'watchdog',
  )._content();
  assert.match(html, /mdi:timer-sand[^<]*<\/ha-icon>Waits for its grace period \(until \d/);
  assert.match(html, /wdwhy warn-text"><ha-icon icon="mdi:hand-back-left-outline"><\/ha-icon>Held: given up until it recovers/);
});

test('marketplace tab: update all asks first', () => {
  const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace: { state: 'idle', updates: 1, pending: ['juju35/ha-parcel'] } }, 'marketplace');
  assert.match(p._content(), /data-action="confirm_install"/);
  assert.doesNotMatch(p._content(), /data-action="marketplace_install_updates"/);
  p._confirm = 'install';
  assert.match(p._content(), /data-action="marketplace_install_updates"/);
});

test('marketplace tab: Update all waits for the installs, a failed one shows next to the buttons and in the list', async () => {
  const marketplace = { state: 'idle', updates: 1, list: [], install_failed: ['ESPSomfy RTS: The espsomfy_rts directory belongs to rstrouse/ESPSomfy-RTS-HA'] };
  const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace }, 'marketplace');
  let html = p._content();
  assert.match(html, /class="mkhead warn"/);
  assert.match(html, /<div class="n">ESPSomfy RTS<\/div><div class="s">Could not be installed · The espsomfy_rts directory belongs to rstrouse\/ESPSomfy-RTS-HA<\/div>/);
  // Hidden while installing: the list is emptied at the start of the next install
  p._busy.marketplace_install_updates = true;
  assert.doesNotMatch(p._content(), /Could not be installed/);
  delete p._busy.marketplace_install_updates;
  const calls = [];
  p._hass.callService = async (...args) => {
    calls.push(args);
    throw new Error('Could not install: ESPSomfy RTS: The espsomfy_rts directory belongs to rstrouse/ESPSomfy-RTS-HA');
  };
  p._render = () => {};
  p._load = async () => {};
  p._confirm = 'install';
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'marketplace_install_updates' } } : null) } });
  await new Promise((r) => setImmediate(r));
  assert.deepEqual(JSON.parse(JSON.stringify(calls[0])), ['system_hub', 'marketplace_install_updates', { wait: true }]);
  html = p._content();
  assert.match(html, /class="msg[^"]*"[^>]*>[^<]*directory belongs to rstrouse/);
});

test('batteries tab: lowest first, unavailable on top', () => {
  const html = panel(
    {
      loaded: true,
      modules: ['batteries'],
      tabs: ['batteries'],
      batteries: {
        threshold: 20,
        low: 1,
        batteries: [
          { entity_id: 'sensor.a', name: 'Lock', level: 80 },
          { entity_id: 'sensor.b', name: 'Door', level: 8, low: true, alert: true },
          { entity_id: 'sensor.c', name: 'Smoke', level: null, unavailable: true, alert: true },
        ],
      },
    },
    'batteries',
  )._content();
  assert.ok(html.indexOf('Smoke') < html.indexOf('Door') && html.indexOf('Door') < html.indexOf('Lock'));
  assert.match(html, /Notify now/);
});

test('batteries tab: by room, by battery type, by replacement date', () => {
  const state = {
    loaded: true,
    modules: ['batteries'],
    tabs: ['batteries'],
    batteries: {
      threshold: 20,
      batteries: [
        { entity_id: 'sensor.a', name: 'Door', area: 'Entrance', level: 8, low: true, battery_type: 'CR2032' },
        { entity_id: 'sensor.b', name: 'Remote', area: 'Kitchen', level: 40, battery_type: '2× AAA', days_left: 20, drain_per_day: 1 },
        { entity_id: 'sensor.c', name: 'Window', area: 'Kitchen', level: 70, battery_type: 'CR2032', days_left: 120 },
        { entity_id: 'sensor.d', name: 'Lamp', level: 90 },
      ],
    },
  };
  const p = panel(state, 'batteries');
  const names = (view) => JSON.parse(JSON.stringify(p._battGroups(state.batteries.batteries, view).map((g) => [g.name, g.items.map((x) => x.b.name)])));
  // By level: what to replace beside the ones that are fine
  assert.deepEqual(names('level'), [
    ['To replace', ['Door']],
    ['Fine', ['Remote', 'Window', 'Lamp']],
  ]);
  assert.deepEqual(names('room'), [
    ['Entrance', ['Door']],
    ['Kitchen', ['Remote', 'Window']],
    ['No room', ['Lamp']],
  ]);
  assert.deepEqual(names('type'), [
    ['CR2032', ['Door', 'Window']],
    ['AAA', ['Remote']],
    ['Unknown type', ['Lamp']],
  ]);
  assert.deepEqual(names('forecast'), [
    ['To replace now', ['Door']],
    ['Within 30 days', ['Remote']],
    ['Later', ['Window']],
    ['No forecast yet', ['Lamp']],
  ]);
  p._battView = 'type';
  const html = p._content();
  assert.match(html, /data-view="type" aria-pressed="true"/);
  assert.match(html, /By replacement date/);
});

test('batteries tab: what to replace, and the fine batteries hidden when asked', () => {
  const state = {
    loaded: true,
    modules: ['batteries'],
    tabs: ['batteries'],
    batteries: {
      threshold: 20,
      hide_ok: true,
      batteries: [
        { entity_id: 'sensor.a', name: 'Door', level: 8, low: true, battery_type: '2× AA' },
        { entity_id: 'sensor.b', name: 'Smoke', level: null, unavailable: true },
        { entity_id: 'sensor.c', name: 'Lamp', level: 90, battery_type: 'CR2032', days_left: 40, replace_by: '2026-12-20T00:00:00+01:00' },
      ],
    },
  };
  const html = panel(state, 'batteries')._content();
  assert.match(html, /<b>2×<\/b> AA/);
  assert.match(html, /<b>1×<\/b> Unknown type/);
  assert.match(html, /Next replacement/);
  assert.match(html, /Door/);
  assert.doesNotMatch(html, /class="brow[^"]*" data-more="sensor.c"/);
  state.batteries.hide_ok = false;
  assert.match(panel(state, 'batteries')._content(), /class="brow ok" data-more="sensor.c"/);
});

// #202: a battery without a level (Tado X binary sensor `off`, a "normal" state) reads "OK", not "Low" nor 0 %
test('batteries tab: a battery without a level follows what the integration worked out', () => {
  const state = {
    loaded: true,
    modules: ['batteries'],
    tabs: ['status', 'batteries'],
    batteries: {
      threshold: 20,
      low: 2,
      batteries: [
        { entity_id: 'binary_sensor.tado_battery', name: 'Tado valve', level: null, low: false, alert: false, due: false, unavailable: false, icon: 'mdi:battery' },
        { entity_id: 'sensor.tado_enum', name: 'Tado room', level: null, low: false, alert: false, unavailable: false, icon: 'mdi:battery' },
        { entity_id: 'binary_sensor.smoke', name: 'Smoke', level: null, low: true, alert: true, unavailable: false },
        { entity_id: 'sensor.door', name: 'Door', level: 8, low: true, alert: true, unavailable: false },
      ],
    },
  };
  const p = panel(state, 'batteries');
  const row = (id) => new RegExp(`<button class="brow ([^"]*)" data-more="${id.replace('.', '\\.')}"[^>]*>[\\s\\S]*?<span class="lvl">([^<]*)<`).exec(p._content()).slice(1);
  assert.deepEqual(row('binary_sensor.tado_battery'), ['ok', 'OK']);
  assert.deepEqual(row('sensor.tado_enum'), ['ok', 'OK']);
  assert.deepEqual(row('binary_sensor.smoke'), ['warn', 'Low batteries']);
  assert.deepEqual(row('sensor.door'), ['warn', '8 %']);
  const groups = JSON.parse(JSON.stringify(p._battGroups(state.batteries.batteries, 'level').map((g) => [g.key, g.items.map((x) => x.b.name)])));
  assert.deepEqual(groups, [
    ['replace', ['Door', 'Smoke']],
    ['fine', ['Tado room', 'Tado valve']],
  ]);
  // Status: the low ones only, a binary sensor without "0 %"
  const status = p._stArea('batteries');
  assert.equal(status[0], 'warn');
  assert.doesNotMatch(status[2], /Tado/);
  assert.doesNotMatch(status[2], /Smoke \d+ %/);
  assert.match(status[2], /Door 8 %/);
  assert.match(status[2], /Smoke/);
});

test('system tab: swap from its use and free, uptime, IP address, database, backups, processes', () => {
  const now = Date.now();
  const html = panel({
    loaded: true,
    modules: [],
    tabs: ['system'],
    system: [
      { key: 'swap_use', entity_id: 'sensor.su', name: 'Swap use', state: '256', unit: 'MiB' },
      { key: 'swap_free', entity_id: 'sensor.sf', name: 'Swap free', state: '768', unit: 'MiB' },
      { key: 'last_boot', entity_id: 'sensor.boot', name: 'Last boot', state: new Date(now - (2 * 24 + 3) * 3600000).toISOString() },
      { key: 'ipv4_address', entity_id: 'sensor.ip', name: 'IPv4 address eth0', state: '192.168.1.2' },
      { key: 'database_size', entity_id: 'sensor.db', name: 'DB size', state: '612.4', unit: 'MB' },
      { key: 'backup_last_successful_automatic_backup', entity_id: 'sensor.ok', name: 'Last ok', state: new Date(now - 10 * 86400000).toISOString() },
      { key: 'process', entity_id: 'binary_sensor.p1', name: 'System Monitor Process frigate', state: 'off' },
      { key: 'process', entity_id: 'binary_sensor.p2', name: 'System Monitor Process mosquitto', state: 'on' },
    ],
  })._content();
  assert.match(html, /<b>25<\/b>%/);
  assert.match(html, /<b>2<\/b>d <b>3<\/b>h/);
  assert.match(html, /192\.168\.1\.2/);
  assert.match(html, /<b>612<\/b>MB/);
  assert.match(html, /tile bad link" data-more="sensor.ok"/);
  assert.ok(html.indexOf('frigate') < html.indexOf('mosquitto'));
  assert.match(html, /1 Stopped/);
});

test('watchdog tab: the power cycles, and the rooms of the batteries with their own icons', () => {
  const html = panel(
    {
      loaded: true,
      modules: ['watchdog', 'batteries'],
      tabs: ['watchdog'],
      watchdog: {
        max_reloads: 3,
        unavailable: [],
        history: [{ kind: 'power_cycled', title: 'Hub', domain: 'box', at: new Date().toISOString(), affected: 7, recovered: 6 }],
        power_cycles: [
          { device_id: 'd1', device_name: 'Hub', min_devices: 4, affected: 7, area: 'Hall', switch: 'switch.p', switch_name: 'Hub plug', switch_state: 'off', delay: 20, off_time: 10, unavailable: true, count: 1 },
        ],
      },
    },
    'watchdog',
  )._content();
  assert.match(html, /Power cycles/);
  assert.match(html, /Available at next check 6\/7/);
  assert.match(html, /Hub plug · Unavailable 7 · Minimum unavailable devices 4 · unavailable for 20 min · off for 10 s · power cycles: 1\/3/);
  assert.match(html, /Plug off: left alone/);
  assert.match(html, /href="\/config\/devices\/device\/d1"/);
  const p = panel({ loaded: true, modules: ['batteries'], tabs: ['batteries'], batteries: { batteries: [] } }, 'batteries');
  p._hass.areas = { k: { name: 'Kitchen', icon: 'mdi:fridge-outline' }, b: { name: 'Bath' } };
  assert.equal(p._areaIcon('Kitchen'), 'mdi:fridge-outline');
  assert.equal(p._areaIcon('Bath'), 'mdi:door-open');
  assert.equal(p._areaIcon(''), 'mdi:home-outline');
});

test('updates tab: Home Assistant, the add-ons and the devices before the Marketplace, each installed once asked', async () => {
  const state = {
    loaded: true,
    modules: ['marketplace'],
    tabs: ['marketplace'],
    marketplace: { state: 'idle', list: [], backup_before_install: true },
    system_updates: {
      available: [
        { entity_id: 'update.core', kind: 'core', title: 'Home Assistant Core', installed: '2026.11.1', latest: '2026.11.2', release_summary: 'Fixes', backup: true },
        { entity_id: 'update.mosquitto', kind: 'addon', title: 'Mosquitto broker', installed: '6.5.1', latest: '6.5.2', backup: true },
        { entity_id: 'update.lamp', kind: 'device', title: 'Lamp', installed: '1.0.21', latest: '1.0.24', backup: false, integration: 'zha' },
      ],
      up_to_date: { system: 1, addon: 10, device: 23 },
    },
  };
  const p = panel(state, 'marketplace');
  p._brandsToken = 'tok';
  const html = p._content();
  // A device's firmware without a picture: the logo of its integration, its initial if that doesn't load
  assert.match(html, /<img class="mklogo" src="\/api\/brands\/integration\/zha\/icon\.png\?token=tok"[^>]*><div class="mklogo" style="--logo:hsl[^"]*">L<\/div>/);
  const sections = [...html.matchAll(/<h2 class="stsec">([^<]+)<\/h2>/g)].map((m) => m[1]);
  // One grid before the Marketplace, each card saying what it is
  assert.deepEqual(sections, ['Home Assistant, add-ons and devices', 'Marketplace']);
  assert.match(html, /Core · update\.core/);
  assert.match(html, /Add-on · update\.mosquitto/);
  assert.match(html, /Device · update\.lamp/);
  // As tiles, the detail by kind in their tooltip
  assert.match(html, /<ha-card class="tile warn" title="Available: 3 \(3 outside the Marketplace, 0 Marketplace\)\nUp to date: Home Assistant 1, add-ons 10, devices and services 23">[\s\S]*?<b>3<\/b><\/div><div class="s">Available</);
  assert.match(html, /<b>34<\/b><\/div><div class="s">Up to date</);
  assert.match(html, /Restarts Home Assistant/);
  // The backup chosen in the Updates settings, switched here
  assert.match(html, /data-action="upd_backup" aria-pressed="true"/);
  // Install asks first, then calls update.install with the backup where the update can make one
  const calls = [];
  p._hass.callService = async (domain, service, data) => calls.push([domain, service, data]);
  p._hass.callWS = async () => state;
  p._render = () => {};
  const click = (action, dataset) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action, ...dataset } } : null) } });
  click('upd_confirm', { entity: 'update.core' });
  const asked = p._content();
  assert.match(asked, /Install Home Assistant Core 2026.11.2\?/);
  assert.match(asked, /data-action="upd_install" data-entity="update.core" data-backup="1"/);
  await click('upd_install', { entity: 'update.core', backup: '1' });
  assert.equal(JSON.stringify(calls), JSON.stringify([['update', 'install', { entity_id: 'update.core', backup: true }]]));
  // Status: every update counted
  assert.equal(p._stArea('marketplace')[1], '3 available');
});

test('updates tab: Update all, the Marketplace first and Home Assistant itself last, asked first', async () => {
  const sys = (entity_id, kind, backup = true) => ({ entity_id, kind, title: entity_id, installed: '1', latest: '2', backup });
  const state = {
    loaded: true,
    modules: ['marketplace'],
    tabs: ['marketplace'],
    marketplace: { state: 'idle', list: [{ entity_id: 'update.mushroom', title: 'Mushroom' }], backup_before_install: false },
    system_updates: {
      available: [sys('update.core', 'core'), sys('update.os', 'os'), sys('update.sup', 'supervisor'), sys('update.mqtt', 'addon'), sys('update.plug', 'device', false)],
      up_to_date: {},
    },
  };
  const p = panel(state, 'marketplace');
  // OS left out while Core waits: two restarts
  assert.match(p._content(), /data-action="upd_all_confirm"[^>]*>[\s\S]*?Update all \(5\)/);
  // The Marketplace's own button says it is the Marketplace's
  assert.match(p._content(), /Update the Marketplace \(1\)/);
  p._render = () => {};
  const click = (action) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action } } : null) } });
  click('upd_all_confirm');
  assert.match(p._content(), /Install the 5 updates one after the other\? Home Assistant restarts at the end\. Home Assistant OS is left for afterwards/);
  const calls = [];
  p._hass.callService = async (domain, service, data) => calls.push(`${domain}.${service} ${data.entity_id}${data.wait ? ' wait' : ''}`);
  p._hass.callWS = async () => state;
  await click('upd_all');
  assert.equal(
    JSON.stringify(calls),
    JSON.stringify([
      'system_hub.marketplace_install_updates update.mushroom wait',
      'update.install update.mqtt',
      'update.install update.plug',
      'update.install update.sup',
      'update.install update.core',
    ]),
  );
});

test('updates tab: an update its integration cannot install is shown without Install and left out of Update all (#197)', async () => {
  const sys = (entity_id, installable) => ({ entity_id, kind: 'device', title: entity_id, installed: '1', latest: '2', backup: false, installable });
  const state = {
    loaded: true,
    modules: ['marketplace'],
    tabs: ['marketplace'],
    marketplace: { state: 'idle', list: [], backup_before_install: false },
    system_updates: { available: [sys('update.plug', true), sys('update.pi_hole_core_update_available', false)], up_to_date: {} },
  };
  const p = panel(state, 'marketplace');
  const html = p._content();
  // Still listed with its versions, but no Install button
  assert.match(html, /Device · update\.pi_hole_core_update_available/);
  assert.doesNotMatch(html, /data-action="upd_confirm" data-entity="update\.pi_hole_core_update_available"/);
  assert.match(html, /data-action="upd_confirm" data-entity="update\.plug"/);
  assert.match(html, /Update all \(1\)/);
  p._render = () => {};
  const calls = [];
  p._hass.callService = async (domain, service, data) => calls.push(`${domain}.${service} ${data.entity_id}`);
  p._hass.callWS = async () => state;
  await p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'upd_all' } } : null) } });
  assert.deepEqual(calls, ['update.install update.plug']);
});

test('updates tab: an update ignored for good, listed apart and offered again', async () => {
  const state = {
    loaded: true,
    modules: ['marketplace'],
    tabs: ['marketplace'],
    marketplace: { state: 'idle', list: [{ entity_id: 'update.mushroom', title: 'Mushroom', installed: '1', latest: '2' }] },
    system_updates: { available: [{ entity_id: 'update.db', kind: 'device', title: 'DB', installed: '1', latest: '2' }], up_to_date: {} },
    ignored_updates: [{ entity_id: 'update.old', title: 'Old <b>', installed: '1', latest: '3', kind: 'addon', auto_update: true }],
  };
  const p = panel(state, 'marketplace');
  const html = p._content();
  for (const id of ['mushroom', 'db']) assert.match(html, new RegExp(`data-action="upd_ignore" data-entity="update\\.${id}" data-ignore="true"`));
  assert.match(html, /Ignored updates[\s\S]*Old &#60;b&#62;[\s\S]*1 → 3 · update\.old · updates by itself[\s\S]*data-entity="update\.old" data-ignore="false"/);
  assert.match(html, /Update all \(2\)/);
  p._render = () => {};
  const calls = [];
  p._hass.callWS = async (msg) => {
    if (msg.type === 'system_hub/updates_ignore') calls.push([msg.entity_id, msg.ignore]);
    return state;
  };
  const click = (dataset) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'upd_ignore', ...dataset } } : null) } });
  await click({ entity: 'update.db', ignore: 'true' });
  await click({ entity: 'update.old', ignore: 'false' });
  assert.equal(JSON.stringify(calls), JSON.stringify([['update.db', true], ['update.old', false]]));
});

test('marketplace tab: the progress of a check running', () => {
  const started = new Date(Date.now() - 40000).toISOString();
  const html = panel(
    { loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace: { state: 'running', done: 10, total: 40, failed: ['X'], started_at: started } },
    'marketplace',
  )._content();
  assert.match(html, /role="progressbar"[^>]*aria-valuenow="10"/);
  assert.match(html, /25 %/);
  assert.match(html, /10 of 40 checked/);
  assert.match(html, /≈ 2 min left/);
  assert.match(html, /1 failed/);
  const reading = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace: { state: 'running', done: 0, total: 0 } }, 'marketplace')._content();
  assert.match(reading, /class="pbar busy"/);
});

test('git sync tab: the diff viewer opens on the changes', () => {
  const html = panel(
    { loaded: true, modules: ['git_sync'], tabs: ['git_sync'], git_sync: { status: 'dirty', branch: 'main', changed: 2, files: [] } },
    'git_sync',
  )._content();
  assert.match(html, /data-action="git_sync_diff"[^>]*>\s*<ha-icon icon="mdi:file-compare"><\/ha-icon>View changes/);
  const clean = panel(
    { loaded: true, modules: ['git_sync'], tabs: ['git_sync'], git_sync: { status: 'clean', branch: 'main', changed: 0, ahead: 0, files: [] } },
    'git_sync',
  )._content();
  assert.match(clean, /data-action="git_sync_diff" disabled/);
});

test('git sync tab: commit form, or the repository to set up', () => {
  const html = panel(
    {
      loaded: true,
      modules: ['git_sync'],
      tabs: ['git_sync'],
      git_sync: { status: 'dirty', branch: 'main', changed: 1, files: ['automations.yaml'], ahead: 1, behind: 0, ai_task: 'ai_task.x' },
    },
    'git_sync',
  )._content();
  assert.match(html, /automations\.yaml/);
  assert.match(html, /data-action="git_sync_generate_message"/);
  assert.match(html, /1 to push/);
  assert.match(panel({ loaded: true, modules: ['git_sync'], tabs: ['git_sync'] }, 'git_sync')._content(), /repository/);
});

test('settings tab: every module with its switch, the tabs to order', () => {
  const html = panel({ loaded: true, modules: ['watchdog'], tabs: ['system', 'watchdog'] }, 'settings')._content();
  for (const m of ['containers', 'watchdog', 'marketplace', 'batteries', 'git_sync', 'automations']) assert.match(html, new RegExp(`data-module="${m}"`));
  assert.match(html, /data-module="watchdog" checked/);
  // One section per group with ↑ ↓; in each, its modules turned on, then the ones turned off; the first one opened by
  // default; no handle where there is nothing to order
  assert.match(html, /System<\/span><button class="icon-btn" data-action="cfg_group" data-group="system" data-dir="-1" disabled/);
  assert.match(html, /<div class="cfglist" data-group="system"><div class="row cfgrow" data-row-tab="system"><span class="cfgpad">/);
  assert.match(html, /data-row-tab="system">.*?<span class="pill cfgdef">default/s);
  assert.match(html, /data-row-tab="system">.*?<div class="cfglist off"><div class="row cfgrow off" data-row-tab="containers"/s);
  assert.match(html, /Reliability<\/span>.*?data-row-tab="watchdog".*?Devices<\/span>/s);
  assert.doesNotMatch(html, /ha-switch data-module="status"|data-module="system" checked/);
  // A group moved with ↑: its modules side by side, before the group above it
  const q = panel({ loaded: true, modules: ['watchdog', 'automations'], tabs: ['system', 'watchdog'] }, 'settings');
  q._render = () => {};
  q._cfgMoveGroup('reliability', -1);
  assert.deepEqual([...q._draft.tabs.slice(0, 4)], ['watchdog', 'logs', 'automations', 'system']);
  // A row dragged, or moved with ↓ from its handle: the order inside its group, the ones turned off after
  q._cfgMove('automations', 0);
  assert.deepEqual([...q._draft.tabs.slice(0, 4)], ['automations', 'watchdog', 'logs', 'system']);
  q._cfgDragKey({ key: 'ArrowDown', preventDefault() {}, target: { closest: () => ({ dataset: { tab: 'automations' } }) } });
  assert.deepEqual([...q._draft.tabs.slice(0, 4)], ['watchdog', 'automations', 'logs', 'system']);
  // Nothing changed: no save bar; a change brings it, with Discard
  assert.doesNotMatch(html, /data-action="save"/);
  const p = panel({ loaded: true, modules: ['watchdog'], tabs: ['system', 'watchdog'] }, 'settings');
  p._draft.tabs = ['watchdog', 'system'];
  const changed = p._content();
  assert.match(changed, /class="savebar"/);
  assert.match(changed, /Unsaved changes/);
  assert.match(changed, /data-action="save">/);
  assert.match(changed, /data-action="discard"/);
});

test('settings tab: the top bar hidden for no one, everyone or the non-admins', () => {
  const p = panel({ loaded: true, modules: ['watchdog'], tabs: ['system', 'watchdog'], hide_header: 'off' }, 'settings');
  p._render = () => {};
  // Display: its own sub-tab of Settings
  p._setView = 'display';
  const html = p._content();
  assert.match(html, /Hide the top bar/);
  assert.match(html, /data-action="hide_header" data-value="off" aria-pressed="true">No</);
  assert.doesNotMatch(html, /class="savebar"/);
  // A choice: the save bar, the note on non-admins; the saved one again: nothing to save
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'hide_header', value: 'non_admin' } } : null) } });
  assert.equal(p._draft.hide_header, 'non_admin');
  const changed = p._content();
  assert.match(changed, /class="savebar"/);
  assert.match(changed, /only open to administrators/);
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'hide_header', value: 'off' } } : null) } });
  assert.equal(p._draft.hide_header, null);
  // Applied to the panel: hidden for everyone, or for a user who is not an administrator only
  const attrs = {};
  const q = panel({ loaded: true, modules: [], tabs: [], hide_header: 'non_admin' });
  q.toggleAttribute = (name, on) => {
    attrs[name] = on;
  };
  q._hass.user = { is_admin: true };
  q._applyHeader();
  assert.equal(attrs['hide-bar'], false);
  q._hass.user = { is_admin: false };
  q._applyHeader();
  assert.equal(attrs['hide-bar'], true);
  q._state.hide_header = 'all';
  q._hass.user = { is_admin: true };
  q._applyHeader();
  assert.equal(attrs['hide-bar'], true);
  q._state.hide_header = 'off';
  q._applyHeader();
  assert.equal(attrs['hide-bar'], false);
  // Before the state is read: the choice last seen in this browser (none here: the bar shows)
  q._state = null;
  q._applyHeader();
  assert.equal(attrs['hide-bar'], false);
});

test('automations tab: failures and unavailable linked entities found by the module', () => {
  const failures = Array.from({ length: 7 }, (_v, i) => ({
    entity_id: `automation.a${i}`,
    name: `Automation ${i}`,
    last_error_time: '2026-11-10T08:00:00+00:00',
    error_message: i ? null : 'Entity <light.hall> is unavailable',
    error_step: i ? null : 'action/0',
    consecutive_failures: i ? 1 : 3,
    trace: i ? null : '/config/automation/trace/1',
    edit: '/config/automation/edit/1',
  }));
  const state = {
    loaded: true,
    modules: ['automations'],
    tabs: ['system', 'automations'],
    automations: {
      available: true,
      failed_entity: 'sensor.system_hub_automations_failed_automations',
      linked_entity: 'sensor.system_hub_automations_unavailable_linked_entities',
      automations: 12,
      failures,
      linked: [{ entity_id: 'light.hall', name: 'Hall', unavailable_since: null, used_by: [{ entity_id: 'script.x', name: 'X', edit: '/config/script/edit/x' }] }],
    },
  };
  const p = panel(state, 'automations');
  assert.deepEqual([...p._tabs()], ['system', 'automations', 'yaml', 'settings']);
  const html = p._content();
  assert.match(html, /Failed automations/);
  assert.match(html, /&#60;light.hall&#62;/);
  assert.match(html, /action\/0/);
  assert.match(html, /3 failures in a row/);
  assert.match(html, /href="\/config\/automation\/trace\/1"/);
  assert.match(html, /data-action="auto_clear_all"/);
  assert.match(html, /data-action="auto_rebuild"/);
  // 5 shown, then "Show 2 more"; one linked entity counted
  assert.equal((html.match(/data-action="auto_clear" /g) || []).length, 5);
  assert.match(html, /Show 2 more/);
  assert.match(html, /<b>1<\/b>/);
  assert.doesNotMatch(html, /<b>—<\/b>/);
  assert.match(html, /Used by/);
  p._render = () => {};
  p._autoAction('auto_more:failed', {});
  assert.equal((p._content().match(/data-action="auto_clear" /g) || []).length, 7);
  p._autoAction('auto_fold:failed', {});
  assert.doesNotMatch(p._content(), /data-action="auto_clear" /);

  // Nothing to add from elsewhere: no link to another integration
  const none = panel({ ...state, automations: { available: false } }, 'automations')._content();
  assert.doesNotMatch(none, /dashboard\/add\?domain=/);
  assert.doesNotMatch(none, /data-action="auto_rebuild"/);
});

test('automations tab: Clear asks first, then calls the module\'s actions', async () => {
  const calls = [];
  const p = panel(
    { loaded: true, modules: ['automations'], tabs: ['automations'], automations: { available: true, failures: [{ entity_id: 'automation.a', name: 'A' }], linked: [] } },
    'automations',
  );
  p._hass.callService = async (domain, service, data) => calls.push([domain, service, data]);
  p._hass.callWS = async () => p._state;
  p._render = () => {};
  p._autoAction('auto_clear', { dataset: { entity: 'automation.a' } });
  assert.equal(calls.length, 0);
  assert.match(p._content(), /Clear the failure of A\?/);
  await p._autoAction('auto_clear_ok', { dataset: { entity: 'automation.a' } });
  p._autoAction('auto_clear_all', { dataset: {} });
  assert.match(p._content(), /Clear all failed automations\?/);
  await p._autoAction('auto_clear_all_ok', { dataset: {} });
  await p._autoAction('auto_rebuild', { dataset: {} });
  assert.deepEqual(JSON.parse(JSON.stringify(calls)), [
    ['system_hub', 'automations_clear', { entity_id: 'automation.a' }],
    ['system_hub', 'automations_clear', {}],
    ['system_hub', 'automations_rebuild', {}],
  ]);
  assert.equal(p._confirm, null);
});

test('system tab: Reload configuration asks first, then reloads every YAML configuration', async () => {
  const calls = [];
  const p = panel({ loaded: true, modules: [], tabs: ['system'], system: [] });
  p._hass.callService = async (domain, service, data) => calls.push([domain, service, data]);
  p._hass.callWS = async () => p._state;
  p._render = () => {};
  p._toast = () => {};
  assert.match(p._content(), /data-action="ha_ask:reload"/);
  assert.match(p._content(), /data-action="ha_ask:restart"/);
  await p._haAction('ha_ask:reload');
  assert.equal(calls.length, 0);
  assert.match(p._content(), /role="alertdialog"[\s\S]*Reload the configuration\?/);
  await p._haAction('ha_ok:reload');
  assert.deepEqual(JSON.parse(JSON.stringify(calls)), [['homeassistant', 'reload_all', {}]]);
  assert.doesNotMatch(p._content(), /role="alertdialog"/);
});

test('system tab: Restart checks the configuration first and is refused while it is invalid', async () => {
  const calls = [];
  const p = panel({ loaded: true, modules: [], tabs: ['system'], system: [] });
  p._hass.callService = async (domain, service, data) => calls.push([domain, service, data]);
  p._render = () => {};
  p._toast = () => {};
  p._hass.callApi = async () => ({ result: 'invalid', errors: "Invalid config for 'automation'" });
  await p._haAction('ha_ask:restart');
  var html = p._content();
  assert.match(html, /Restart Home Assistant\?/);
  assert.match(html, /The configuration is invalid/);
  assert.match(html, /Invalid config for &#39;automation&#39;|Invalid config for 'automation'/);
  assert.match(html, /data-action="ha_ok:restart"[^>]* disabled/);
  // Cancelled; then valid: restarts
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'cancel' } } : null) } });
  assert.equal(p._confirm, null);
  p._hass.callApi = async () => ({ result: 'valid' });
  await p._haAction('ha_ask:restart');
  assert.match(p._content(), /The configuration is valid/);
  assert.doesNotMatch(p._content(), /data-action="ha_ok:restart"[^>]* disabled/);
  await p._haAction('ha_ok:restart');
  assert.deepEqual(JSON.parse(JSON.stringify(calls)), [['homeassistant', 'restart', {}]]);
  assert.equal(p._confirm, null);
});

test('system tab: a restart that drops the connection is no failure', async () => {
  const p = panel({ loaded: true, modules: [], tabs: ['system'], system: [] });
  p._render = () => {};
  p._toast = () => {};
  p._hass.callService = async () => {
    throw { code: 3, message: 'Connection lost' };
  };
  await p._haAction('ha_ok:restart');
  assert.equal(p._messages.ha, undefined);
  p._hass.callService = async () => {
    throw new Error('Unauthorized');
  };
  await p._haAction('ha_ok:restart');
  assert.match(p._messages.ha.text, /Unauthorized/);
});

test('system tab: Reboot the host, with the Supervisor only, asks first then calls hassio.host_reboot', async () => {
  const calls = [];
  const p = panel({ loaded: true, modules: [], tabs: ['system'], system: [] });
  p._hass.callService = async (domain, service, data) => calls.push([domain, service, data]);
  p._render = () => {};
  p._toast = () => {};
  p._hass.config = { ...(p._hass.config || {}), components: ['systemmonitor'] };
  assert.doesNotMatch(p._content(), /data-action="ha_ask:reboot"/);
  p._hass.config = { ...p._hass.config, components: ['hassio', 'systemmonitor'] };
  assert.match(p._content(), /data-action="ha_ask:reboot"/);
  await p._haAction('ha_ask:reboot');
  assert.equal(calls.length, 0);
  assert.match(p._content(), /role="alertdialog"[\s\S]*Reboot the host\?/);
  assert.doesNotMatch(p._content(), /data-action="ha_ok:reboot"[^>]* disabled/);
  await p._haAction('ha_ok:reboot');
  assert.deepEqual(JSON.parse(JSON.stringify(calls)), [['hassio', 'host_reboot', {}]]);
  assert.equal(p._confirm, null);
});

test('system tab: shortcuts to the File editor and the Marketplace when their panel is in the sidebar (#133)', () => {
  const p = panel({ loaded: true, modules: [], tabs: ['system'], system: [] });
  assert.doesNotMatch(p._content(), /data-nav="\/core_configurator"/);
  p._hass.panels = { core_configurator: {}, marketplace: {} };
  const html = p._content();
  assert.match(html, /class="act quiet sc" href="\/core_configurator" data-nav="\/core_configurator" title="File editor"/);
  assert.match(html, /data-nav="\/marketplace" title="Marketplace"/);
  assert.ok(html.indexOf('data-nav="/marketplace"') < html.indexOf('data-action="ha_ask:reload"'));
});

test('system tab: the shortcuts chosen in Settings, Settings by default, each when its page is there (#144)', () => {
  const p = panel({ loaded: true, modules: [], tabs: ['system'], system: [] });
  p._hass.panels = { core_configurator: {}, marketplace: {}, config: {}, 'developer-tools': {} };
  let html = p._content();
  assert.match(html, /class="act quiet sc" href="\/config\/dashboard" data-nav="\/config\/dashboard" title="Settings" aria-label="Settings"><ha-icon icon="mdi:cog">/);
  assert.doesNotMatch(html, /data-nav="\/developer-tools/);
  p._state.shortcuts = ['settings', 'developer_tools'];
  html = p._content();
  assert.doesNotMatch(html, /data-nav="\/core_configurator"/);
  assert.doesNotMatch(html, /data-nav="\/marketplace"/);
  assert.match(html, /data-nav="\/developer-tools\/state" title="Developer tools"/);
  p._state.shortcuts = [];
  assert.doesNotMatch(p._content(), /class="act quiet sc"/);
});

test('system tab: the buttons chosen in Settings, all by default, no bar with nothing to show (#146)', () => {
  const p = panel({ loaded: true, modules: [], tabs: ['system'], system: [] });
  p._hass.config = { ...(p._hass.config || {}), components: ['hassio'] };
  p._hass.panels = {};
  let html = p._content();
  assert.match(html, /data-action="ha_ask:reload"/);
  assert.match(html, /data-action="ha_ask:restart"/);
  assert.match(html, /data-action="ha_ask:reboot"/);
  p._state.buttons = ['restart'];
  html = p._content();
  assert.doesNotMatch(html, /data-action="ha_ask:reload"/);
  assert.match(html, /data-action="ha_ask:restart"/);
  assert.doesNotMatch(html, /data-action="ha_ask:reboot"/);
  p._state.buttons = [];
  assert.doesNotMatch(p._content(), /class="actions ha-ctl"/);
});

test('settings: the buttons toggled on and off, saved with the other settings (#146)', async () => {
  const calls = [];
  const p = panel({ loaded: true, modules: [], tabs: ['system'], hide_header: 'off', buttons: ['reload', 'restart', 'reboot'] }, 'settings');
  p._render = () => {};
  p._hass.config = { ...(p._hass.config || {}), components: ['hassio'] };
  p._hass.callWS = async (msg) => {
    calls.push(msg);
    return {};
  };
  const click = (value) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'ha_button', value } } : null) } });
  assert.match(p._settingsButtons(), /data-action="ha_button" data-value="reboot" aria-pressed="true"><ha-icon icon="mdi:power-cycle"><\/ha-icon>Reboot the host/);
  click('reload');
  assert.deepEqual([...p._draft.buttons], ['restart', 'reboot']);
  click('reload');
  assert.equal(p._draft.buttons, null);
  click('reboot');
  click('reload');
  assert.deepEqual([...p._draft.buttons], ['restart']);
  p._save();
  assert.deepEqual(JSON.parse(JSON.stringify(calls[0])), { type: 'system_hub/update_settings', buttons: ['restart'] });
});

test('settings: the shortcuts toggled on and off, saved with the other settings (#144)', async () => {
  const calls = [];
  const p = panel({ loaded: true, modules: [], tabs: ['system'], hide_header: 'off', shortcuts: ['file_editor', 'marketplace'] }, 'settings');
  p._render = () => {};
  p._hass.callWS = async (msg) => {
    calls.push(msg);
    return {};
  };
  const click = (value) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'shortcut', value } } : null) } });
  const html = p._settingsShortcuts();
  assert.match(html, /data-action="shortcut" data-value="marketplace" aria-pressed="true"/);
  assert.match(html, /data-action="shortcut" data-value="settings" aria-pressed="false"><ha-icon icon="mdi:cog"><\/ha-icon>Settings/);
  click('settings');
  assert.deepEqual([...p._draft.shortcuts], ['file_editor', 'marketplace', 'settings']);
  click('marketplace');
  assert.deepEqual([...p._draft.shortcuts], ['file_editor', 'settings']);
  // Back to what is saved: nothing to save
  click('marketplace');
  click('settings');
  assert.equal(p._draft.shortcuts, null);
  click('file_editor');
  assert.deepEqual([...p._draft.shortcuts], ['marketplace']);
  assert.match(p._settings(), /data-action="save"/);
  // The entry reloads after saving (a timer the test does not run): the message sent is what counts
  p._save();
  assert.deepEqual(JSON.parse(JSON.stringify(calls.find((c) => c.type === 'system_hub/update_settings'))), { type: 'system_hub/update_settings', shortcuts: ['marketplace'] });
});

test('automations tab: Clear all with failures left out clears the listed ones only', async () => {
  const calls = [];
  const p = panel(
    {
      loaded: true,
      modules: ['automations'],
      tabs: ['automations'],
      automations: { available: true, failures: [{ entity_id: 'automation.a' }, { entity_id: 'automation.b' }], failures_hidden: 1, linked: [] },
    },
    'automations',
  );
  p._hass.callService = async (domain, service, data) => calls.push([domain, service, data]);
  p._hass.callWS = async () => p._state;
  p._render = () => {};
  p._toast = () => {};
  await p._autoAction('auto_clear_all_ok', { dataset: {} });
  assert.deepEqual(JSON.parse(JSON.stringify(calls)), [
    ['system_hub', 'automations_clear', { entity_id: 'automation.a' }],
    ['system_hub', 'automations_clear', { entity_id: 'automation.b' }],
  ]);
});

test('automations tab: its settings open from the tab', () => {
  const html = panel({ loaded: true, modules: ['automations'], tabs: ['automations'], automations: { available: true, failures: [], linked: [] } }, 'automations')._content();
  assert.match(html, /data-action="open_settings:automations"/);
});

test('git sync tab: a chip per repository, the actions on the one shown', async () => {
  const repos = [
    { id: '', title: 'config', path: '/config', status: 'clean', branch: 'main', changed: 0, files: [] },
    { id: 'ab12cd34', title: 'esphome', path: '/config/esphome', status: 'dirty', branch: 'dev', changed: 1, files: ['node.yaml'] },
  ];
  const calls = [];
  const p = panel({ loaded: true, modules: ['git_sync'], tabs: ['git_sync'], git_sync: repos[0], git_sync_repos: repos }, 'git_sync');
  p._hass.callService = async (_domain, service, data) => calls.push([service, data]);
  p._hass.callWS = async () => p._state;
  p._render = () => {};
  p._toast = () => {};
  let html = p._content();
  assert.match(html, /data-action="git_repo" data-id="ab12cd34"[^>]*>esphome</);
  assert.doesNotMatch(html, /node\.yaml/);
  const click = (action, dataset = {}) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action, ...dataset }, disabled: false } : null) } });
  click('git_repo', { id: 'ab12cd34' });
  html = p._content();
  assert.match(html, /node\.yaml/);
  assert.match(html, /<b>dev<\/b>/);
  await click('git_sync_pull');
  assert.deepEqual(JSON.parse(JSON.stringify(calls)), [['git_sync_pull', { repository: '/config/esphome' }]]);
  // A single repository: no chip, no repository named
  const one = panel({ loaded: true, modules: ['git_sync'], tabs: ['git_sync'], git_sync: repos[0], git_sync_repos: [repos[0]] }, 'git_sync');
  assert.doesNotMatch(one._content(), /git_repo/);
  assert.equal(JSON.stringify(one._gitTarget()), '{}');
});

test('system tab: virtual interfaces left out, totals received and sent, Core and OS versions', () => {
  const html = panel({
    loaded: true,
    modules: [],
    tabs: ['system'],
    system: [
      { key: 'throughput_network_in', entity_id: 'sensor.rx_eth0', name: 'Network throughput in eth0', state: '1.5', unit: 'MB/s' },
      { key: 'throughput_network_in', entity_id: 'sensor.rx_docker0', name: 'Network throughput in docker0', state: '40', unit: 'MB/s' },
      { key: 'throughput_network_out', entity_id: 'sensor.tx_veth', name: 'Network throughput out veth1a2b', state: '30', unit: 'MB/s' },
      { key: 'throughput_network_out', entity_id: 'sensor.tx_eth0', name: 'Network throughput out eth0', state: '0.5', unit: 'MB/s' },
      { key: 'network_in', entity_id: 'sensor.in_eth0', name: 'Network in eth0', state: '1024', unit: 'MiB' },
      { key: 'network_in', entity_id: 'sensor.in_hassio', name: 'Network in hassio', state: '9999', unit: 'MiB' },
      { key: 'network_out', entity_id: 'sensor.out_eth0', name: 'Network out eth0', state: '512', unit: 'MiB' },
    ],
    updates: [
      { key: 'core', entity_id: 'update.home_assistant_core_update', state: 'on', installed: '2026.10.4', latest: '2026.11.1' },
      { key: 'os', entity_id: 'update.home_assistant_operating_system_update', state: 'off', installed: '16.3', latest: '16.3' },
    ],
  })._content();
  assert.match(html, />1\.5<\/b>\/ <b[^>]*>0\.5<\/b>MB\/s/);
  assert.match(html, /<b class="ver">1.00 GiB<\/b> <span class="more">\/ 512 MiB<\/span>/);
  assert.match(html, /Received \/ sent/);
  assert.match(html, /<a class="tilelink" href="\/config\/updates"[^>]*><ha-card class="tile warn link" title="Core 2026.10.4 · OS 16.3"/);
  assert.match(html, /<b class="ver">2026.10.4<\/b> <span class="more">OS 16.3<\/span>/);
  assert.match(html, /Update to Core 2026.11.1/);
  const fine = panel({
    loaded: true,
    modules: [],
    tabs: ['system'],
    system: [{ key: 'ipv4_address', entity_id: 'sensor.ip', name: 'IP', state: '10.0.0.2' }],
    updates: [{ key: 'core', entity_id: 'update.home_assistant_core_mise_a_jour', state: 'off', installed: '2026.11.1', latest: '2026.11.1' }],
  })._content();
  assert.match(fine, /class="tile good link"/);
  assert.match(fine, /Up to date/);
  // Without the Supervisor: the version running, no update to tell
  var bare = panel({
    loaded: true,
    modules: [],
    tabs: ['system'],
    system: [{ key: 'ipv4_address', entity_id: 'sensor.ip', name: 'IP', state: '10.0.0.2' }],
    updates: [{ key: 'core', entity_id: null, state: 'off', installed: '2026.11.1', latest: null }],
  })._content();
  assert.match(bare, /class="tile {2}link" title="Core 2026.11.1">[\s\S]*?<b class="ver">2026.11.1<\/b><\/div><div class="s">Home Assistant</);
  assert.doesNotMatch(bare, /Up to date/);
});

test('system tab: the thresholds chosen colour the rings, the swap and the disks', () => {
  const state = {
    loaded: true,
    modules: [],
    tabs: ['system'],
    system: [
      { key: 'processor_use', entity_id: 'sensor.cpu', name: 'CPU', state: '65', unit: '%' },
      { key: 'disk_use_percent', entity_id: 'sensor.disk', name: 'Disk usage /', state: '85', unit: '%' },
      { key: 'swap_use_percent', entity_id: 'sensor.swap', name: 'Swap', state: '60', unit: '%' },
    ],
  };
  let html = panel(state)._content();
  // The defaults: CPU 65 % is fine, the disk at 85 % orange, the swap at 60 % orange
  assert.match(html, /<div class="rv "><b>65<\/b>/);
  assert.match(html, /<div class="rv warn"><b>85<\/b>/);
  assert.match(html, /class="tile warn link" data-more="sensor.swap"/);
  assert.match(html, /class="item link warn" data-more="sensor.disk"/);
  state.thresholds = { cpu: [50, 60], disk: [90, 95], swap: [70, 80] };
  html = panel(state)._content();
  assert.match(html, /<div class="rv bad"><b>65<\/b>/);
  assert.match(html, /class="item link good" data-more="sensor.disk"/);
  assert.match(html, /class="tile good link" data-more="sensor.swap"/);
});

test('system tab: a disk without its percentage sensor, worked out from the space used and free', async () => {
  const state = {
    loaded: true,
    modules: [],
    tabs: ['system'],
    system: [
      { key: 'disk_use', entity_id: 'sensor.disk_used', name: 'Disk use /', state: '42.6', unit: 'GiB' },
      { key: 'disk_free', entity_id: 'sensor.disk_free', name: 'Disk free /', state: '51.1', unit: 'GiB' },
      // A free space in MiB: converted before the sum
      { key: 'disk_use', entity_id: 'sensor.media_used', name: 'Disk use /media', state: '90', unit: 'GiB' },
      { key: 'disk_free', entity_id: 'sensor.media_free', name: 'Disk free /media', state: '10240', unit: 'MiB' },
      // A mount with its percentage sensor keeps it, not worked out twice
      { key: 'disk_use_percent', entity_id: 'sensor.data', name: 'Disk usage /data', state: '20', unit: '%' },
      { key: 'disk_use', entity_id: 'sensor.data_used', name: 'Disk use /data', state: '1', unit: 'GiB' },
      { key: 'disk_free', entity_id: 'sensor.data_free', name: 'Disk free /data', state: '9', unit: 'GiB' },
    ],
  };
  const p = panel(state);
  const now = Date.now() / 1000;
  p._hass.callWS = async (msg) =>
    Object.fromEntries(msg.entity_ids.map((id) => [id, [{ s: id === 'sensor.disk_used' ? '25' : id === 'sensor.disk_free' ? '75' : '50', lu: now - 60 }]]));
  let html = p._content();
  assert.match(html, /class="ring link" data-more="sensor.data"/);
  assert.match(html, /class="item link good" data-more="sensor.disk_used"[\s\S]*?<span>46%<\/span>/);
  assert.match(html, /class="item link bad" data-more="sensor.media_used"[\s\S]*?<span>90%<\/span>/);
  assert.equal((html.match(/data-more="sensor.data_used"/g) || []).length, 0);
  await new Promise((resolve) => setImmediate(resolve));
  await new Promise((resolve) => setImmediate(resolve));
  // The history of the used and free sensors, as a usage in %
  html = p._content();
  assert.match(html, /chart_disks|Disks/);
  assert.deepEqual([...p._values({ 'sensor.disk_used': [25, null], 'sensor.disk_free': [75, 5] }, { derive: ['sensor.disk_used', 'sensor.disk_free', 1] })], [25, null]);
  // The Status tab checks it too
  const status = p._stArea('system');
  assert.match(status[2], /90 %/);
});

test('batteries tab: search, spares and their stock, CSV export', async () => {
  const state = {
    loaded: true,
    modules: ['batteries'],
    tabs: ['batteries'],
    batteries: {
      threshold: 20,
      batteries: [
        { entity_id: 'sensor.a', name: 'Door', area: 'Entrance', level: 8, low: true, battery_type: 'CR2032', below_since: '2026-11-01T10:00:00+00:00' },
        { entity_id: 'sensor.b', name: 'Remote, living', area: 'Kitchen', level: 40, battery_type: '2× AAA', days_left: 20, drain_per_day: 1.2, replace_by: '2026-12-01T00:00:00+01:00' },
        { entity_id: 'sensor.c', name: 'Smoke', level: null, unavailable: true },
      ],
      spares: { CR2032: { stock: 0, needed: 1, short: 1 }, AAA: { stock: 6, needed: 2, short: 0 } },
    },
  };
  const p = panel(state, 'batteries');
  let html = p._content();
  assert.match(html, /data-draft="batt_search"/);
  assert.match(html, /data-action="batt_csv"/);
  assert.match(html, /<button class="spare short" data-action="stock_edit" data-kind="CR2032"><b>0×<\/b> CR2032 · 1 to buy<\/button>/);
  assert.match(html, /<button class="spare" data-action="stock_edit" data-kind="AAA"><b>6×<\/b> AAA<\/button>/);
  // The search: by room, by type, or nothing
  p._draft.batt_search = 'kitchen';
  html = p._content();
  assert.match(html, /data-more="sensor.b"/);
  assert.doesNotMatch(html, /data-more="sensor.a"/);
  p._draft.batt_search = 'cr20';
  assert.match(p._content(), /data-more="sensor.a"/);
  p._draft.batt_search = 'nothing';
  assert.match(p._content(), /No battery matches/);
  p._draft.batt_search = '';
  // CSV: every battery, quoted where needed
  const csv = p._battCsv().split('\r\n');
  assert.equal(csv[0], 'name,area,type,level,status,drain_per_day,days_left,replace_by,below_since,entity_id');
  assert.equal(csv[1], 'Door,Entrance,CR2032,8,low,,,,2026-11-01T10:00:00+00:00,sensor.a');
  assert.equal(csv[2], '"Remote, living",Kitchen,2× AAA,40,ok,1.2,20,2026-12-01,,sensor.b');
  assert.equal(csv[3], 'Smoke,,,,unavailable,,,,,sensor.c');
  // The stock of a type: the form filled from the chip, then the service
  const calls = [];
  p._hass.callService = async (...args) => calls.push(args);
  p._hass.callWS = async () => state;
  p._render = () => {};
  const click = (dataset) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset } : null) } });
  click({ action: 'stock_edit', kind: 'AAA' });
  assert.equal(p._stockForm, true);
  assert.equal(p._draft.stock_type, 'AAA');
  assert.equal(p._draft.stock_count, '6');
  assert.match(p._content(), /data-draft="stock_count" type="number"[^>]*value="6"/);
  p._draft.stock_count = '4';
  await click({ action: 'set_stock' });
  assert.deepEqual(JSON.parse(JSON.stringify(calls)), [['system_hub', 'batteries_set_stock', { battery_type: 'AAA', count: 4 }]]);
  assert.equal(p._stockForm, false);
});

test('a running action spins its own button until the state is read again; done in a toast, a failure stays', async () => {
  const state = { loaded: true, modules: ['watchdog'], tabs: ['system', 'watchdog'], watchdog: { unavailable: [{ entry_id: 'e1', title: 'Plugs', domain: 'tuya', count: 1, max: 5 }] } };
  const p = panel(state, 'watchdog');
  const seen = [];
  p._render = () => seen.push(p._content());
  p._load = async () => {};
  let fail = false;
  p._hass.callService = async () => {
    if (fail) throw new Error('Nope');
  };
  await p._run('watchdog_reset', 'watchdog_reset', { entry_id: 'e1' }, null, 'system_hub', 'watchdog_reset:e1');
  // While it ran: that button spun and was disabled, the others did not
  assert.match(seen[0], /data-action="watchdog_reset:e1" disabled aria-busy="true">\s*<ha-icon class="spin" icon="mdi:loading">/);
  assert.doesNotMatch(seen[0], /data-action="watchdog_check"[^>]*aria-busy/);
  assert.doesNotMatch(seen.at(-1), /aria-busy="true"/);
  assert.equal(p.events.at(-1).type, 'hass-notification');
  assert.equal(p.events.at(-1).detail.message, 'Done');
  fail = true;
  await p._run('watchdog_check', 'watchdog_check', {});
  assert.match(p._content(), /Failed: Nope/);
});

test('times near now in words, the date beyond a week', () => {
  const p = panel({ loaded: true });
  const at = (ms) => new Date(Date.now() + ms).toISOString();
  assert.equal(p._rel(at(-5000)), 'now');
  assert.equal(p._rel(at(-5 * 60000)), '5 minutes ago');
  assert.equal(p._rel(at(3 * 3600000)), 'in 3 hours');
  assert.equal(p._rel(at(-3 * 86400000)), '3 days ago');
  assert.equal(p._rel(at(-10 * 86400000)), p._ago(at(-10 * 86400000)));
  assert.equal(p._rel(null), 'Never');
});

test('containers tab: the Docker containers with their image', () => {
  const state = {
    loaded: true,
    modules: ['containers'],
    tabs: ['system', 'containers'],
    system: [
      { key: 'processor_use', entity_id: 'sensor.cpu', name: 'CPU', state: '10', unit: '%' },
      { key: 'process', entity_id: 'binary_sensor.process_frigate', name: 'Process frigate', state: 'off', attributes: { process: 'frigate' } },
    ],
    containers: {
      containers: [
        { slug: 'dns', name: 'DNS', kind: 'plugin', state: 'started', container: 'hassio_dns', image: 'ghcr.io/home-assistant/amd64-hassio-dns:2026.10.0' },
        { slug: 'a0d7b954_vscode', name: 'Studio Code Server', kind: 'addon', state: 'started', container: 'app_a0d7b954_vscode', image: 'ghcr.io/hassio-addons/vscode:7.2.0', update_available: true, version_latest: '7.3.0' },
        { slug: 'supervisor', name: 'Supervisor', kind: 'supervisor', state: 'started', container: 'hassio_supervisor' },
      ],
      history: {},
    },
  };
  const p = panel(state, 'containers');
  const html = p._content();
  assert.ok(html.indexOf('hassio_supervisor') < html.indexOf('hassio_dns'));
  assert.ok(html.indexOf('hassio_dns') < html.indexOf('app_a0d7b954_vscode'));
  assert.match(html, /<div class="n">Studio Code Server<\/div><div class="s mono"[^>]*>app_a0d7b954_vscode · ghcr\.io\/hassio-addons\/vscode:7\.2\.0/);
  assert.match(html, /7\.3\.0/);
  // The processes are listed with the containers, no longer in the System tab
  assert.equal(p._tabName('containers'), 'Containers & process');
  assert.match(html, /Processes/);
  assert.match(html, /binary_sensor\.process_frigate/);
  p._tab = 'system';
  assert.doesNotMatch(p._content(), /binary_sensor\.process_frigate/);
});

test('marketplace tab: the notes in both formats of Home Assistant, and System Hub\'s own while a restart is pending', async () => {
  const update = { entity_id: 'update.x', title: 'X', installed: '1.0.0', latest: '1.1.0', release_summary: null, picture: null };
  const answers = [
    ['**Breaking**: a new editor', true],
    // Home Assistant 2026.12
    [{ release_notes: '**Breaking**: a new editor', messages: [] }, true],
    [{ release_notes: null, messages: [] }, false],
    [null, false],
  ];
  for (const [answer, shown] of answers) {
    const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'] }, 'marketplace');
    p._hass.callWS = async () => answer;
    p._render = () => {};
    p._mkFetchNotes([update]);
    await new Promise((r) => setImmediate(r));
    const html = p._mkCard(update);
    assert.equal(/mknotes">Breaking: a new editor/.test(html), shown);
    assert.equal(html.includes(p._t('bc_flag')), shown);
    assert.doesNotMatch(html, /Restart pending/);
  }

  const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'] }, 'marketplace');
  const asked = [];
  let own = '';
  p._hass.callWS = async (msg) => {
    asked.push(msg.type);
    return msg.type === 'system_hub/pending_notes' ? { release_notes: own } : { release_notes: 'Better', messages: [] };
  };
  p._render = () => {};
  const waiting = { ...update, restart_pending: true };
  const read = async (u) => {
    p._mkFetchNotes([u]);
    // Nothing said while they are read
    if (!own && u.restart_pending) assert.doesNotMatch(p._mkCard(u), /Restart pending/);
    await new Promise((r) => setImmediate(r));
  };
  await read(waiting);
  assert.deepEqual(asked, ['system_hub/pending_notes']);
  assert.match(p._mkCard(waiting), /mkmsg warning"><ha-icon icon="mdi:restart"><\/ha-icon>Restart pending: no release notes until Home Assistant restarts/);
  // Home Assistant has restarted: read at once
  await read(update);
  assert.deepEqual(asked, ['system_hub/pending_notes', 'update/release_notes']);
  assert.match(p._mkCard(update), /mknotes">Better/);
  // Read from the Marketplace's releases while it waits: shown, without the message, and not asked again after it
  p._mkNotes = {};
  own = '# v1.1.0\n\nFixed';
  await read(waiting);
  assert.match(p._mkCard(waiting), /mknotes">v1\.1\.0 Fixed/);
  assert.doesNotMatch(p._mkCard(waiting), /Restart pending/);
  await read(update);
  assert.equal(asked.length, 3);
});

test('marketplace tab: a breaking change told after the excerpt, and the warnings of Home Assistant', async () => {
  const update = { entity_id: 'update.x', title: 'X', installed: '1.0.0', latest: '2.0.0', release_summary: null, picture: null };
  const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'] }, 'marketplace');
  p._render = () => {};
  const messages = [{ severity: 'warning', message: 'Do **not** <i>interrupt</i> it & wait' }, { severity: 'other', message: 'Told' }, { severity: 'error', message: '' }];
  p._hass.callWS = async () => ({ release_notes: `### Features\n- ${'A new option. '.repeat(20)}\n\n### Breaking changes\n- The old option is gone`, messages });
  p._mkFetchNotes([update]);
  await new Promise((r) => setImmediate(r));
  const html = p._mkCard(update);
  assert.doesNotMatch(html, /The old option is gone/);
  assert.ok(html.includes(p._t('bc_flag')));
  assert.match(html, /class="mkmsg warning"><ha-icon icon="mdi:alert-outline"><\/ha-icon><span>Do not interrupt it &#38; wait</);
  assert.match(html, /class="mkmsg info"/);
  assert.equal(html.match(/class="mkmsg/g).length, 2);
  // The summary of the entity wins over the notes, the warnings stay
  const short = p._mkCard({ ...update, release_summary: 'Short' });
  assert.match(short, /mknotes">Short/);
  assert.match(short, /mkmsg warning/);
});

test('marketplace tab: notes that could not be read are asked for again, later and later', async () => {
  const update = { entity_id: 'update.x', title: 'X', installed: '1.0.0', latest: '1.1.0', release_summary: null, picture: null };
  const real = vm.runInContext('Date.now', context);
  let now = 1e12;
  vm.runInContext('Date', context).now = () => now;
  try {
    const run = async (answer) => {
      const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'] }, 'marketplace');
      p._render = () => {};
      let asked = 0;
      p._hass.callWS = async () => {
        asked += 1;
        return answer();
      };
      const read = async (minutes) => {
        now += minutes * 60000;
        p._mkFetchNotes([update]);
        p._mkFetchNotes([update]);
        await new Promise((r) => setImmediate(r));
        return asked;
      };
      return { p, read };
    };
    const lost = () => {
      throw new Error('Connection lost');
    };
    for (const failing of [lost, () => ({ release_notes: '', messages: [] })]) {
      let answer = failing;
      const { p, read } = await run(() => answer());
      assert.equal(await read(0), 1);
      assert.equal(await read(0.5), 1);
      assert.equal(await read(0.6), 2);
      // Twice as long
      assert.equal(await read(1.5), 2);
      answer = () => ({ release_notes: 'Better', messages: [] });
      assert.equal(await read(0.6), 3);
      assert.match(p._mkCard(update), /mknotes">Better/);
      assert.equal(await read(600), 3);
    }
    // No notes at all: asked once
    const none = [
      () => ({ release_notes: null, messages: [] }),
      () => null,
      () => {
        throw Object.assign(new Error('x'), { code: 'not_supported' });
      },
    ];
    for (const answer of none) {
      const { read } = await run(answer);
      await read(0);
      assert.equal(await read(600), 1);
    }
  } finally {
    vm.runInContext('Date', context).now = real;
  }
});

test('marketplace tab: a card per update with the size of the change, its notes, its own Update; GitHub kept', async () => {
  const marketplace = {
    state: 'idle',
    updates: 2,
    github_connected: true,
    rate_limit_remaining: 4812,
    retry_after: new Date(Date.now() + 2 * 3600000).toISOString(),
    failed: ['someone/abandoned-card'],
    list: [
      { entity_id: 'update.mushroom', title: 'Mushroom', installed: 'v4.4.0', latest: 'v5.0.0', release_url: 'https://x/rel', release_summary: null, picture: null, installing: false },
      { entity_id: 'update.card_mod', title: 'card-mod', installed: '3.4.4', latest: '3.4.5', release_url: null, release_summary: 'Fix', picture: '/p.png', installing: true },
    ],
  };
  const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace }, 'marketplace');
  p._hass.callWS = async () => '## v5.0.0\n\n**Breaking**: a [new editor](https://x) and <b>more</b>';
  p._render = () => {};
  let html = p._content();
  assert.match(html, /2 updates available/);
  assert.match(html, /GitHub connected · 4812 requests left/);
  assert.match(html, /limit reached, next try in 2 hours/);
  assert.match(html, /class="pill bad">major/);
  assert.match(html, /class="pill good">patch/);
  assert.match(html, /href="https:\/\/x\/rel"/);
  // card-mod is installing: its button spins
  assert.match(html, /data-action="mk_install" data-entity="update.card_mod" disabled aria-busy="true"/);
  assert.match(html, /href="https:\/\/github.com\/someone\/abandoned-card"/);
  await new Promise((r) => setImmediate(r));
  html = p._content();
  assert.match(html, /v5\.0\.0 Breaking: a new editor and more/);
  // Mushroom has neither a picture nor a project of juju35: its initial
  assert.match(html, /class="mklogo" style="--logo:hsl[^"]*">M<\/div>/);
  // A card of juju35 without a picture: the icon its repository ships, at the tag of the release
  const card = (url) => p._mkCard({ entity_id: 'update.x', title: 'X', installed: '1.0.0', latest: '1.0.1', release_url: url, category: 'plugin', picture: null });
  assert.match(card('https://github.com/juju35/ha-airing-card/releases/tag/v1.0.1'), /<span class="mklogos"><img class="mklogo own" src="https:\/\/cdn\.jsdelivr\.net\/gh\/juju35\/ha-airing-card@v1\.0\.1\/images\/icon\.svg"[^>]*><div class="mklogo mkproj good"/);
  assert.doesNotMatch(card('https://github.com/someone/ha-heating-card/releases/tag/v1.0.1'), /jsdelivr/);
  assert.doesNotMatch(card('https://github.com/juju35/ha-airing-card'), /jsdelivr/);
  // A card or a theme of someone else without a picture: its kind's icon, round, in the tone of its row (a minor or a
  // major release); an integration keeps its initial
  const kind = (category, latest) => p._mkCard({ entity_id: 'update.y', title: 'Y', installed: '1.0.0', latest, category, picture: null });
  assert.match(kind('plugin', '1.1.0'), /<div class="mklogo mkproj warn" style="--logo:var\(--tone\)"><ha-icon icon="mdi:view-dashboard">/);
  assert.match(kind('theme', '2.0.0'), /<div class="mklogo mkproj bad" style="--logo:var\(--tone\)"><ha-icon icon="mdi:palette">/);
  assert.match(kind('theme', '1.0.1'), /mklogo mkproj good/);
  assert.match(kind('integration', '1.0.1'), /class="mklogo" style="--logo:hsl[^"]*">Y<\/div>/);
  // A theme's own icon wins over the kind's
  assert.match(p._mkCard({ entity_id: 'update.z', title: 'Z', category: 'theme', release_url: 'https://github.com/juju35/ha-heating-card/releases/tag/v1', picture: null }), /jsdelivr\.net\/gh\/juju35\/ha-heating-card@v1\/images/);
  // With a picture (an integration's brand icon), that picture, the initial if it doesn't load
  assert.match(
    p._mkCard({ entity_id: 'update.parcel', title: 'Parcel', release_url: 'https://github.com/juju35/ha-parcel/releases/tag/v1.6.0', picture: '/p.png' }),
    /<span class="mklogos"><img class="mklogo" src="\/p\.png"[^>]*><div class="mklogo" style="--logo:hsl[^"]*">P</,
  );
  // Update on one card installs that one
  const calls = [];
  p._hass.callService = async (...args) => calls.push(args);
  p._load = async () => {};
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'mk_install', entity: 'update.mushroom' } } : null) } });
  await new Promise((r) => setImmediate(r));
  assert.deepEqual(JSON.parse(JSON.stringify(calls[0])), ['system_hub', 'marketplace_install_updates', { entity_id: ['update.mushroom'], wait: true }]);
});

test('settings tab: a module opens on its Configure form, driven through the options flow, and saves', async () => {
  const realGet = context.customElements.get;
  context.customElements.get = (name) => (name === 'ha-form' ? class {} : undefined);
  try {
    const state = { loaded: true, entry_id: 'E1', modules: ['watchdog', 'batteries'], tabs: ['system', 'watchdog', 'batteries'] };
    const p = panel(state, 'settings');
    p._render = () => {};
    p._load = async () => {};
    const calls = [];
    let submit = { type: 'form', step_id: 'watchdog', data_schema: [{ name: 'max_reloads', default: 5 }], errors: { max_reloads: 'too_low' } };
    p._hass.callWS = async (msg) => (msg.type === 'system_hub/options_flow' ? p._hass.callApi('POST', 'config/config_entries/options/flow', { handler: 'E1', show_advanced_options: true }) : '');
    p._hass.callApi = async (method, path, body) => {
      calls.push([method, path, body]);
      if (method === 'DELETE') return {};
      if (path === 'config/config_entries/options/flow') return { type: 'menu', flow_id: `F${calls.length}`, menu_options: ['modules', 'system', 'watchdog', 'watchdog_add_power_cycle', 'batteries'] };
      if (body?.next_step_id) {
        return { type: 'form', step_id: body.next_step_id, data_schema: [{ name: 'scan_interval', default: 10 }, { name: 'max_reloads', description: { suggested_value: 3 } }], errors: {} };
      }
      return submit;
    };
    // Every module has its row, the System thresholds too; a module turned off can't be opened
    let html = p._content();
    assert.match(html, /data-action="cfg_toggle" data-module="system"/);
    assert.match(html, /data-action="cfg_toggle" data-module="watchdog"/);
    assert.doesNotMatch(html, /data-action="cfg_toggle" data-module="containers"/);
    await p._cfgOpen('watchdog');
    assert.deepEqual(JSON.parse(JSON.stringify(calls[0])), ['POST', 'config/config_entries/options/flow', { handler: 'E1', show_advanced_options: true }]);
    assert.deepEqual(JSON.parse(JSON.stringify(calls[1])), ['POST', 'config/config_entries/options/flow/F1', { next_step_id: 'watchdog' }]);
    assert.deepEqual({ ...p._cfg.data }, { scan_interval: 10, max_reloads: 3 });
    html = p._content();
    assert.match(html, /class="cfgform" data-step="watchdog"/);
    // Its further steps that Configure offers now
    assert.match(html, /data-action="cfg_step" data-step="watchdog_add_power_cycle"/);
    assert.doesNotMatch(html, /data-step="watchdog_remove_power_cycle"/);
    // A form sent back with its errors stays open; saved: closed, in a toast
    await p._cfgSubmit();
    assert.equal(p._cfg.errors.max_reloads, 'too_low');
    assert.equal(p._cfg.step, 'watchdog');
    submit = { type: 'create_entry' };
    await p._cfgSubmit();
    assert.equal(p._cfg.module, null);
    assert.equal(p.events.at(-1).detail.message, 'Saved');
  } finally {
    context.customElements.get = realGet;
  }
});

test('settings tab: a step that gets no answer at all (connection cut) is tried once more on a new flow', async () => {
  const realGet = context.customElements.get;
  context.customElements.get = (name) => (name === 'ha-form' ? class {} : undefined);
  try {
    const p = panel({ loaded: true, entry_id: 'E1', modules: ['git_sync'], tabs: ['git_sync'] }, 'settings');
    p._render = () => {};
    p._load = async () => {};
    const calls = [];
    let cut = 1;
    p._hass.callWS = async (msg) => (msg.type === 'system_hub/options_flow' ? p._hass.callApi('POST', 'config/config_entries/options/flow', {}) : '');
    p._hass.callApi = async (method, path, body) => {
      calls.push([method, path, body]);
      if (method === 'DELETE') return {};
      if (path === 'config/config_entries/options/flow') return { type: 'menu', flow_id: `F${calls.length}`, menu_options: ['modules', 'git_sync_repository', 'git_sync'] };
      if (cut-- > 0) throw { error: 'Request error' };
      return { type: 'form', step_id: body.next_step_id, data_schema: [], errors: {} };
    };
    await p._cfgOpen('git_sync');
    assert.equal(p._cfg.error, null);
    assert.equal(p._cfg.step, 'git_sync');
    assert.deepEqual(
      calls.map((c) => `${c[0]} ${c[1]}`),
      ['POST config/config_entries/options/flow', 'POST config/config_entries/options/flow/F1', 'DELETE config/config_entries/options/flow/F1', 'POST config/config_entries/options/flow', 'POST config/config_entries/options/flow/F4'],
    );
    // Twice: the error said in words, not as JSON
    cut = 2;
    await p._cfgOpen('git_sync');
    assert.equal(p._cfg.error, 'Failed: Request error');
  } finally {
    context.customElements.get = realGet;
  }
});

test('marketplace tab: a brand image gets its access token; read once', async () => {
  const marketplace = { state: 'idle', updates: 1, list: [{ entity_id: 'update.system_hub', title: 'System Hub', installed: 'v0.5.1', latest: 'v0.5.2', picture: '/api/brands/integration/system_hub/icon.png' }] };
  const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace }, 'marketplace');
  const calls = [];
  p._hass.callWS = async (msg) => {
    calls.push(msg.type);
    return msg.type === 'brands/access_token' ? { token: 'T 1' } : '';
  };
  p._render = () => {};
  assert.doesNotMatch(p._content(), /<img/);
  await new Promise((r) => setImmediate(r));
  assert.match(p._content(), /src="\/api\/brands\/integration\/system_hub\/icon\.png\?token=T%201"/);
  p._content();
  assert.equal(calls.filter((c) => c === 'brands/access_token').length, 1);
});

test('marketplace tab: the count is that of the updates waiting now, not of the last check', () => {
  const marketplace = { state: 'idle', updates: 1, list: [] };
  const html = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace }, 'marketplace')._content();
  assert.doesNotMatch(html, /1 update available/);
  assert.doesNotMatch(html, /data-action="confirm_install"/);
  assert.match(html, /Everything is up to date/);
});

test('git sync tab: the count of changed files always; more than 5 folded until opened', () => {
  const files = Array.from({ length: 7 }, (_v, i) => `f${i}.yaml`);
  const state = (n) => ({ loaded: true, modules: ['git_sync'], tabs: ['git_sync'], git_sync: { available: true, branch: 'main', status: 'changes', changed: n, files: files.slice(0, n) } });
  const few = panel(state(3), 'git_sync')._content();
  assert.match(few, /<span class="muted">3<\/span>/);
  assert.match(few, /f2\.yaml/);
  const p = panel(state(7), 'git_sync');
  p._render = () => {};
  let many = p._content();
  assert.match(many, /<span class="muted">7<\/span>/);
  assert.doesNotMatch(many, /f0\.yaml/);
  assert.match(many, /data-action="git_files_fold" aria-expanded="false"/);
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'git_files_fold' } } : null) } });
  many = p._content();
  assert.match(many, /f6\.yaml/);
  assert.match(many, /aria-expanded="true"/);
});

test('groups: Status, the groups with a module turned on, Settings; the modules of a group as sub-tabs', () => {
  const state = {
    loaded: true,
    modules: ['watchdog', 'automations', 'batteries'],
    tabs: ['status', 'system', 'watchdog', 'automations', 'batteries'],
    watchdog: { unavailable: [{ title: 'Printer', gave_up: true }], max_reloads: 5 },
    automations: { available: true, failures: [], linked: [] },
    batteries: { batteries: [] },
  };
  const p = panel(state, 'automations');
  assert.deepEqual([...p._groups()], ['status', 'system', 'reliability', 'devices', 'yaml', 'settings']);
  assert.equal(p._groupName('reliability'), 'Reliability');
  assert.equal(p._groupName('system'), 'System');
  assert.equal(p._tabName('system'), 'Resources');
  assert.equal(p._tabName('watchdog'), 'Sentinel');
  assert.equal(p._tabName('git_sync'), 'Versioning');
  // Two modules in Reliability: sub-tabs, the one shown selected, a dot on the one needing action
  const subs = p._subtabs();
  assert.match(subs, /data-subtab="watchdog" aria-selected="false"[^>]*>.*?Sentinel<span class="subdot bad"/);
  assert.match(subs, /class="subtab active" role="tab" data-subtab="automations" aria-selected="true"/);
  // One module: no sub-tabs
  assert.equal(panel(state, 'batteries')._subtabs(), '');
  // The group's badge: one module to look at, in the colour of the worst
  assert.match(p._groupBadge('reliability'), /class="tbadge bad"[^>]*>1</);
  assert.equal(p._groupBadge('devices'), '');
  // A group chosen: its first sub-tab, even when another one was shown last in it
  p._render = () => {};
  p._selectTab('reliability');
  assert.equal(p._tab, 'watchdog');
  p._selectTab('automations');
  p._selectTab('batteries');
  p._goGroup('reliability');
  assert.equal(p._tab, 'watchdog');
  // The group shown, clicked again: back to its first sub-tab too
  p._selectTab('automations');
  p._goGroup('reliability');
  assert.equal(p._tab, 'watchdog');
});

test('another tab shown: what was typed, chosen, sorted or ticked in the one left goes', () => {
  const state = { loaded: true, modules: ['database', 'batteries', 'orphans'], tabs: ['status', 'database', 'batteries', 'orphans'] };
  const p = panel(state, 'batteries');
  p._render = () => {};
  p._draft = { batt_search: 'salon', orph_q: 'zha', message: 'wip' };
  p._battView = 'room';
  p._periods = { cpu: 168 };
  p._dbSel = new Set(['sensor.power']);
  p._dbOpen = new Set(['dev1']);
  p._slFilter = 'weak';
  p._confirm = 'db_purge';
  p._messages = { db: { text: 'Failed', tone: 'bad' } };
  p._orphState = { data: { entities: [] }, sel: new Set(['sensor.old']), dsel: new Set(['d1']), all: true, confirm: 'remove' };
  p._db = { data: { top: [] } };
  // The same tab chosen again: nothing changes
  p._selectTab('batteries');
  assert.equal(p._battView, 'room');
  p._selectTab('database');
  assert.equal(Object.keys(p._draft).length, 0);
  assert.equal(p._battView, 'level');
  assert.equal(Object.keys(p._periods).length, 0);
  assert.equal(p._dbSel, null);
  assert.equal(p._dbOpen, null);
  assert.equal(p._slFilter, null);
  assert.equal(p._confirm, null);
  assert.equal(Object.keys(p._messages).length, 0);
  assert.equal(p._orphState.sel.size + p._orphState.dsel.size, 0);
  assert.equal(p._orphState.all, false);
  assert.equal(p._orphState.confirm, null);
  // What was read stays
  assert.deepEqual(p._orphState.data, { entities: [] });
  assert.deepEqual(p._db, { data: { top: [] } });
});

test('status tab: a score, one line per area in the order of the tabs, each opening its tab', () => {
  const state = {
    loaded: true,
    modules: ['watchdog', 'batteries', 'git_sync', 'orphans', 'containers', 'marketplace'],
    tabs: ['status', 'batteries', 'system', 'watchdog', 'git_sync', 'containers', 'marketplace', 'orphans'],
    thresholds: { cpu: [70, 90], ram: [70, 90], disk: [80, 90], temperature: [70, 85], swap: [50, 80] },
    system: [
      { key: 'processor_use', entity_id: 'sensor.cpu', name: 'CPU', state: '14' },
      { key: 'memory_use_percent', entity_id: 'sensor.ram', name: 'RAM', state: '48' },
      { key: 'disk_use_percent', entity_id: 'sensor.disk', name: 'Disk', state: '93' },
      { key: 'process', entity_id: 'binary_sensor.process_frigate', name: 'Process frigate', state: 'off' },
    ],
    updates: [{ key: 'core', state: 'on', installed: '2026.11.0', latest: '2026.11.1' }],
    watchdog: { unavailable: [{ title: 'Printer', gave_up: true }], max_reloads: 5 },
    batteries: { low: 1, unavailable: 0, batteries: [{ name: 'Door', level: '8', low: true }] },
    git_sync: { available: true, branch: 'main', changed: 0, ahead: 0, behind: 0 },
    orphans: { total: 0, devices: 0 },
    containers: { containers: [{ name: 'Core', container: 'homeassistant', state: 'started' }] },
    marketplace: { state: 'idle', list: [{ title: 'Mushroom', latest: 'v5.0.0' }] },
  };
  const p = panel(state, 'status');
  assert.deepEqual([...p._tabs()].slice(0, 2), ['status', 'batteries']);
  const html = p._content();
  const order = [...html.matchAll(/class="stline \w+" data-action="st_open" data-tab="(\w+)"/g)].map((m) => m[1]);
  // By group, in the order of their first tab, under the group's name
  assert.deepEqual(order, ['batteries', 'orphans', 'system', 'containers', 'watchdog', 'git_sync', 'marketplace']);
  const sections = [...html.matchAll(/<ha-card class="stgroup (\w+)"><h2 class="stsec"><span class="stgname">([^<]+)<\/span><span class="stgscore \w+" title="[^"]*">(\d+)<small>\/100<\/small><\/span><\/h2>\s*<div class="stbar"><span style="width:(\d+)%"><\/span><\/div>/g)].map((m) => `${m[2]} ${m[1]} ${m[3]} ${m[4]}`);
  // Each group in its card with its worst tone and its own score, as a number and as a bar
  assert.deepEqual(sections, ['Devices warn 95 95', 'System bad 70 70', 'Reliability bad 85 85', 'Maintenance warn 95 95']);
  // The score card first (the ring, the title, the counts as pills), then the areas to handle first, each with a
  // button to its tab, and beside them what System Hub did in the last 24 hours
  assert.match(html, /^<div class="stcols"><div class="stmain"><ha-card class="stscore"><svg class="string bad"[^>]*aria-label="45 \/ 100"/);
  assert.match(html, /<div class="ststitle">5 points to check<\/div><div class="stpills"><span class="pill bad">3 critical<\/span><span class="pill warn">2 to watch<\/span><span class="pill good">2 OK<\/span><\/div>/);
  assert.match(html, /<aside class="stside"><ha-card class="list stlast">[\s\S]*?Last 24 hours[\s\S]*?Nothing in the last 24 hours/);
  const prio = html.match(/<ha-card class="list stprio">[\s\S]*?<\/ha-card>/)[0];
  // Every area that is not good, the one gaining the most points first
  assert.match(prio, /To handle first · 5/);
  assert.deepEqual([...prio.matchAll(/data-action="st_open" data-tab="(\w+)"/g)].map((m) => m[1]), ['system', 'containers', 'watchdog', 'batteries', 'marketplace']);
  assert.deepEqual([...prio.matchAll(/class="stgain"[^>]*>\+(\d+) pts</g)].map((m) => Number(m[1])), [15, 15, 15, 5, 5]);
  // The disk above its red threshold caps the score at 60: named over the list, the score without the cap beside
  assert.match(html, /<div class="stcap bad">[\s\S]*?Score capped at 60<\/b> · the disk is nearly full[\s\S]*?without it: 45/);
  // Batteries to watch, the disk above its red threshold, a given-up integration and a process stopped: needing action
  assert.match(html, /stline warn" data-action="st_open" data-tab="batteries"/);
  assert.match(html, /stline bad" data-action="st_open" data-tab="system"/);
  assert.match(html, /High: Disk/);
  assert.match(html, /stline bad" data-action="st_open" data-tab="containers"[\s\S]*?1 stopped/);
  assert.match(html, /stline warn" data-action="st_open" data-tab="marketplace"[\s\S]*?2 available/);
  assert.match(html, /stline good" data-action="st_open" data-tab="git_sync"/);
  // 100 − 3 × 15 − 2 × 5
  assert.match(html, /<text x="50" y="52" class="stnum">45<\/text>/);
  assert.match(p._banner(), /<span class="shtitle">5 points to check<\/span><span class="shpill">3 critical · 2 to watch<\/span>/);
  p._render = () => {};
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'st_open', tab: 'watchdog' } } : null) } });
  assert.equal(p._tab, 'watchdog');
});

test('status tab: what System Hub did in the last 24 hours, the latest first, and what runs now', () => {
  const ago = (h) => new Date(Date.now() - h * 3600000).toISOString();
  const state = {
    loaded: true,
    modules: ['watchdog', 'purge', 'logs'],
    tabs: ['status', 'watchdog', 'purge', 'logs'],
    watchdog: {
      unavailable: [],
      history: [
        { kind: 'reloaded', at: ago(2), domain: 'met', title: 'Weather' },
        { kind: 'gave_up', at: ago(5), domain: 'ipp', title: 'Office printer' },
        { kind: 'power_cycled', at: ago(30), domain: 'zha', title: 'Garage hub' },
      ],
    },
    purge: { last_run: ago(3), last_files: 24, last_bytes: 1845493, last_errors: 0 },
  };
  const p = panel(state, 'status');
  p._render = () => {};
  const until = new Date(Date.now() + 600000).toISOString();
  p._in = { dbg: { at: Date.now(), data: { running: [{ domain: 'zha', ends: until, lines: 1842 }], done: [] } } };
  // Every kind the Sentinel writes has its line
  for (const kind of ['reloaded', 'reload_failed', 'gave_up', 'power_cycled', 'power_cycle_failed', 'power_cycle_gave_up']) assert.ok(en.selector.panel.options[`st_tl_${kind}`], kind);
  // Older than a day is left out
  assert.deepEqual(Array.from(p._stLast24(), ([, text, tone]) => `${tone} ${text}`), [
    'good Weather reloaded by the Sentinel',
    'good Purge: 24 files deleted, 1.76 MiB freed',
    'bad Office printer: the Sentinel gave up',
  ]);
  const html = p._content();
  assert.match(html, /<div class="sttlitem good"><b>[^<]+<\/b> Weather reloaded by the Sentinel<\/div>/);
  assert.match(html, /<ha-card class="list strun">[\s\S]*?<b>Debug logging of [^<]+<\/b> · until [^·]+ · 1842 lines/);
  // Nothing runs: no card
  p._in.dbg.data.running = [];
  assert.doesNotMatch(p._content(), /strun/);
});

test('status tab: a cap holds the score down, and its area gains what the cap took', () => {
  const state = {
    loaded: true,
    modules: ['batteries'],
    tabs: ['status', 'batteries', 'system'],
    thresholds: { cpu: [70, 90], ram: [70, 90], disk: [80, 90], temperature: [70, 85], swap: [50, 80] },
    system: [{ key: 'disk_use_percent', entity_id: 'sensor.disk', name: 'Disk', state: '95' }],
    batteries: { low: 1, unavailable: 0, batteries: [{ name: 'Door', level: '8', low: true }] },
  };
  const p = panel(state, 'status');
  const { score, raw, caps, gains, tone } = p._stTone();
  // 100 − 15 (disk) − 5 (battery) = 80, capped at 60 by the full disk: to watch
  assert.equal(raw, 80);
  assert.equal(score, 60);
  assert.equal(tone, 'warn');
  assert.deepEqual([...caps.map(([key]) => key)], ['system']);
  // The disk fixed lifts the cap too: 95 − 60; the battery alone, still capped: nothing
  assert.deepEqual({ ...gains }, { system: 35, batteries: 0 });
  const prio = p._content().match(/<ha-card class="list stprio">[\s\S]*?<\/ha-card>/)[0];
  assert.deepEqual([...prio.matchAll(/data-action="st_open" data-tab="(\w+)"/g)].map((m) => m[1]), ['system', 'batteries']);
  assert.match(prio, /\+35 pts/);
  assert.doesNotMatch(prio, /\+0 pts/);
  state.system[0].state = '40';
  assert.equal(p._stTone().caps.length, 0);
  assert.equal(p._stTone().score, 95);
});

test('load: the words of the error, and what is shown kept while the connection is lost', async () => {
  // A command cut by a lost connection: {error: {code, message}}, not [object Object]
  assert.equal(shErr({ type: 'result', success: false, error: { code: 3, message: 'Connection lost' } }), 'Connection lost');
  assert.equal(shErr({ code: 'unknown_command', message: 'Unknown command.' }), 'Unknown command.');
  assert.equal(shErr({ body: { message: 'Invalid flow' } }), 'Invalid flow');
  assert.equal(shErr(3), '3');
  const lost = async () => {
    throw { type: 'result', success: false, error: { code: 3, message: 'Connection lost' } };
  };
  // Nothing read yet: the message, in words
  const first = panel(null);
  first._hass.callWS = lost;
  first._render = () => {};
  await first._load();
  assert.equal(first._error, 'Connection lost');
  // Already shown: kept, no message
  const shown = panel({ loaded: true, modules: [], tabs: ['system'] });
  shown._hass.callWS = lost;
  let renders = 0;
  shown._render = () => renders++;
  await shown._load();
  assert.ok(!shown._error);
  assert.equal(shown._state.loaded, true);
  assert.equal(renders, 0);
});

test('tabs: none before the state is read, then the first of the configured order (Status)', () => {
  const p = panel(null);
  p._tab = null;
  assert.deepEqual([...p._tabs()], []);
  p._state = { loaded: true, modules: ['watchdog'], tabs: ['status', 'system', 'watchdog'] };
  assert.deepEqual([...p._tabs()], ['status', 'system', 'watchdog', 'yaml', 'settings']);
  // What _render does with no tab picked yet
  if (!p._tabs().includes(p._tab)) p._tab = p._tabs()[0];
  assert.equal(p._tab, 'status');
});

test('processes: one that may be stopped is grey, not counted on the Status tab', () => {
  const state = {
    loaded: true,
    modules: ['containers'],
    tabs: ['status', 'system', 'containers'],
    containers: { containers: [{ slug: 'core', name: 'Core', state: 'started' }] },
    system: [
      { key: 'process', entity_id: 'binary_sensor.p_backup', name: 'Process rsync', state: 'off', stoppable: true },
      { key: 'process', entity_id: 'binary_sensor.p_z2m', name: 'Process zigbee2mqtt', state: 'on' },
    ],
  };
  const p = panel(state, 'containers');
  const html = p._processList();
  assert.match(html, /<span class="pill good">Running<\/span><\/div>/);
  assert.match(html, /Stopped \(allowed\)/);
  assert.doesNotMatch(html, /pill bad/);
  const [tone] = p._stArea('containers');
  assert.equal(tone, 'good');
  // Not allowed: a problem
  state.system[0].stoppable = false;
  assert.equal(p._stArea('containers')[0], 'bad');
});

test('status: all good, no area to handle first, the score as the pill', () => {
  const base = { loaded: true, modules: [], tabs: ['status', 'system'], system: [{ key: 'processor_use', entity_id: 'sensor.cpu', state: '10' }] };
  const p = panel(base, 'status');
  assert.doesNotMatch(p._content(), /stprio/);
  assert.match(p._banner(), /<span class="shtitle">All good<\/span><span class="shpill">100 \/ 100<\/span>/);
});

test('backups tab: the last success, the locations and their failures, the last 30 days; Back up now', async () => {
  const now = Date.now();
  const iso = (hours) => new Date(now - hours * 3600000).toISOString();
  const state = { loaded: true, modules: ['backups'], tabs: ['backups'], backups: { max_age: 3 }, system: [] };
  const info = {
    state: 'idle',
    last_completed_automatic_backup: iso(9),
    last_attempted_automatic_backup: iso(9),
    next_automatic_backup: new Date(now + 10 * 3600000).toISOString(),
    agent_errors: { 'cloud.cloud': 'Token expired' },
    backups: [
      { backup_id: 'a1', name: 'Automatic', date: iso(9), with_automatic_settings: true, failed_agent_ids: ['cloud.cloud'], agents: { 'backup.local': { size: 1073741824 }, 'hassio.nas': { size: 1073741824 } } },
      { backup_id: 'm1', name: 'Before an update', date: iso(57), with_automatic_settings: false, agents: { 'backup.local': { size: 314572800 } } },
    ],
  };
  const agents = { agents: [{ agent_id: 'backup.local', name: 'Local' }, { agent_id: 'hassio.nas', name: 'NAS' }, { agent_id: 'cloud.cloud', name: 'Cloud' }] };
  const p = panel(state, 'backups');
  p._hass.callWS = async (msg) => (msg.type === 'backup/info' ? info : agents);
  p._render = () => {};
  await p._bkLoad(true);
  const html = p._content();
  assert.match(html, /2 \/ 3 up to date/);
  assert.match(html, /Cloud<\/div><div class="s">[^<]*Token expired/);
  assert.match(html, /1.00 GiB/);
  assert.equal((html.match(/class="bkday ok"/g) || []).length, 2);
  // The list opens on what the retention never deletes; every backup with All
  assert.match(html, /href="\/config\/backup\/details\/m1"/);
  assert.doesNotMatch(html, /details\/a1"/);
  p._bxView = 'all';
  assert.match(p._content(), /href="\/config\/backup\/details\/a1"/);
  // Status: a location failing, the last backup recent
  const area = p._stArea('backups');
  assert.equal(area[0], 'warn');
  assert.match(area[2], /Cloud/);
  // Too old: a problem from the age set
  info.last_completed_automatic_backup = iso(24 * 4);
  info.last_attempted_automatic_backup = iso(24 * 4);
  info.agent_errors = {};
  info.backups[0].failed_agent_ids = [];
  assert.equal(p._stArea('backups')[0], 'warn');
  assert.match(p._content(), /older than 3 days/);
  // Back up now: Home Assistant's automatic backup
  const calls = [];
  p._hass.callService = async (domain, service) => calls.push(`${domain}.${service}`);
  p._load = async () => {};
  await p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'bk_now' } } : null) } });
  assert.equal(JSON.stringify(calls), JSON.stringify(['backup.create_automatic']));
});

test('silent devices tab: the silent devices then the weak signals, a filter per integration, Ignore without a reload', async () => {
  const ago = (hours) => new Date(Date.now() - hours * 3600000).toISOString();
  const state = {
    loaded: true,
    modules: ['silent'],
    tabs: ['silent'],
    silent: {
      tracked: 42,
      ignored: 1,
      integrations: ['mqtt', 'zha'],
      battery_hours: 24,
      mains_hours: 24,
      devices: [
        { device_id: 'd1', name: 'Cellar sensor', area: 'Cellar', integration: 'zha', last_heard: ago(72), unavailable: false, silent: true, battery: true, level: 62, signal: null },
        { device_id: 'd2', name: 'Garage plug', area: 'Garage', integration: 'mqtt', last_heard: ago(5), unavailable: true, silent: true, battery: false, level: null, signal: null },
        { device_id: 'd3', name: 'Gate', area: 'Outside', integration: 'mqtt', last_heard: ago(0.2), unavailable: false, silent: false, battery: true, level: 78, signal: { kind: 'lqi', value: 31, weak: true } },
      ],
    },
  };
  const p = panel(state, 'silent');
  const html = p._content();
  assert.match(html, /Cellar sensor<\/div><div class="s">Cellar · ZHA · heard [^·]+ · battery 62 %/);
  assert.match(html, /Garage plug<\/div><div class="s">Garage · MQTT · unavailable since/);
  assert.match(html, /Gate<\/div><div class="s">[^<]*LQI 31[^<]*<\/div><\/div>\s*<span class="pill info">Weak signal/);
  assert.match(html, /href="\/config\/devices\/device\/d1"/);
  // Status: two silent devices to watch
  assert.deepEqual([...p._stArea('silent')].slice(0, 2), ['warn', '2 silent']);
  // A filter per integration
  p._render = () => {};
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_filter', kind: 'zha' } } : null) } });
  assert.doesNotMatch(p._content(), /Garage plug/);
  // Ignore: saved by System Hub's own command
  const calls = [];
  p._hass.callWS = async (msg) => {
    calls.push(msg.type === 'system_hub/silent_ignore' ? `${msg.type} ${msg.device_id}` : msg.type);
    return state;
  };
  await p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_ignore', device: 'd1', name: 'Cellar sensor' } } : null) } });
  assert.equal(calls[0], 'system_hub/silent_ignore d1');
});

test('silent devices networks: the Zigbee mesh from ZHA or Zigbee2MQTT, Matter by network, a map beside a tree', async () => {
  // ZHA: the coordinator, two routers, an end device its router names as a child, a silent one heard by a router only
  const zha = [
    { ieee: 'c', device_type: 'Coordinator', name: 'Coordinator', device_reg_id: 'dc', available: true, neighbors: [
      { ieee: 'r1', lqi: 220, relationship: 'Child' }, { ieee: 'r2', lqi: 90, relationship: 'Child' }] },
    { ieee: 'r1', device_type: 'Router', name: 'Living plug', device_reg_id: 'd1', lqi: 220, available: true, neighbors: [
      { ieee: 'e1', lqi: 180, relationship: 'Child' }, { ieee: 'r2', lqi: 60, relationship: 'Sibling' }, { ieee: 'e2', lqi: 20, relationship: 'None' }] },
    { ieee: 'r2', device_type: 'Router', name: 'Garage plug', device_reg_id: 'd2', lqi: 90, available: true, neighbors: [
      { ieee: 'e2', lqi: 40, relationship: 'Child' }] },
    { ieee: 'e1', device_type: 'EndDevice', name: 'Living sensor', device_reg_id: 'd3', lqi: null, available: true, neighbors: [] },
    { ieee: 'e2', device_type: 'EndDevice', name: 'Front door', user_given_name: 'Front door', device_reg_id: 'd4', available: false, neighbors: [] },
  ];
  const graph = shZhaGraph(zha);
  const node = (id) => graph.nodes.find((n) => n.id === id);
  assert.equal(node('r1').parent, 'c');
  assert.equal(node('e1').parent, 'r1');
  assert.equal(node('e1').lqi, 180);
  assert.deepEqual([...node('e1').observedPath], ['Living plug', 'Living sensor']);
  assert.equal(node('r1').observedPath, undefined);
  // A child in r2's table beats a neighbour with no relationship in r1's
  assert.equal(node('e2').parent, 'r2');
  assert.equal(graph.links.length, 6);
  // Every node on the map, the coordinator in the middle
  const pos = shNetLayout(graph.nodes, 400);
  assert.deepEqual([...pos.c], [200, 200]);
  assert.equal(Object.keys(pos).length, 5);

  // Zigbee2MQTT: its links read from their target's table, its nodes matched to the MQTT devices
  const z2m = shZ2mGraph(
    {
      nodes: [{ ieeeAddr: '0xC0', type: 'Coordinator', friendlyName: 'Coordinator' }, { ieeeAddr: '0xA1', type: 'EndDevice', friendlyName: 'Window', lastSeen: 0 }],
      links: [{ source: { ieeeAddr: '0xa1' }, target: { ieeeAddr: '0xc0' }, lqi: 77, relationship: 1 }],
    },
    [{ id: 'dw', identifiers: [['mqtt', 'zigbee2mqtt_0xa1']] }],
  );
  assert.equal(z2m.source, 'z2m');
  const win = z2m.nodes.find((n) => n.name === 'Window');
  assert.deepEqual([win.parent, win.lqi, win.device_id], ['0xc0', 77, 'dw']);

  // Matter: by network, a bridge's devices under it
  const reg = [
    { id: 'm1', name: 'Bulb', identifiers: [['matter', 'a']] },
    { id: 'm2', name: 'Hub', identifiers: [['matter', 'b']] },
    { id: 'm3', name: 'Bridged sensor', identifiers: [['matter', 'c']], via_device_id: 'm2' },
    { id: 'x', name: 'Hue', identifiers: [['hue', 'x']] },
  ];
  const matter = shMatterGraph(reg, [
    ['m1', { network_type: 'thread', network_name: 'Home', node_type: 'routing_end_device', available: true }],
    ['m2', { network_type: 'wifi', node_type: 'bridge', available: false }],
  ]);
  const m = (id) => matter.nodes.find((n) => n.id === id);
  assert.deepEqual([m('m1').parent, m('m1').role], ['net:thread:Home', 'router']);
  assert.deepEqual([m('m3').parent, m('m3').available], ['m2', false]);
  assert.equal(matter.nodes.filter((n) => n.role === 'hub').length, 2);

  // The panel: the views offered from the device registry, ZHA read when its view is shown
  const ago = (hours) => new Date(Date.now() - hours * 3600000).toISOString();
  const state = {
    loaded: true,
    modules: ['silent'],
    tabs: ['silent'],
    silent: { tracked: 4, ignored: 0, integrations: ['zha'], devices: [
      { device_id: 'd4', name: 'Front door', area: 'Hall', integration: 'zha', last_heard: ago(48), unavailable: false, silent: true, battery: true, level: 12, signal: null }] },
  };
  const p = panel(state, 'silent');
  const calls = [];
  p._hass.config = { components: ['zha'] };
  p._hass.callWS = async (msg) => {
    calls.push(msg.type);
    if (msg.type === 'config/device_registry/list') return [{ id: 'd1', identifiers: [['zha', 'r1']] }];
    if (msg.type === 'zha/devices') return zha;
    return state;
  };
  p._render = () => {};
  assert.doesNotMatch(p._content(), /data-view="zigbee"/);
  await new Promise((resolve) => setImmediate(resolve));
  let html = p._content();
  assert.match(html, /data-action="sl_view" data-view="zigbee"/);
  assert.doesNotMatch(html, /data-view="matter"/);
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_view', view: 'zigbee' } } : null) } });
  p._content();
  await new Promise((resolve) => setImmediate(resolve));
  assert.ok(calls.includes('zha/devices'));
  html = p._content();
  // The map and the tree: the silent door in red, under its router, with since when
  // The map: laid out once, a search, the tools, the silent door red with since when, its link dashed to its parent
  assert.match(html, /<svg class="nsvg" data-net="zigbee" viewBox="[-\d. ]+"/);
  assert.match(html, /data-draft="sl_search"/);
  assert.match(html, /data-action="sl_fit"[\s\S]*?data-action="sl_labels"[\s\S]*?data-action="sl_only"/);
  assert.match(html, /class="nn end silent" data-action="sl_pick" data-node="e2"/);
  assert.match(html, /<polyline class="nl gone end" data-a="e2" data-b="r2"[^>]*marker-mid="url\(#sh-arrow-gone\)"/);
  assert.match(html, /<text class="sub"[^>]*>Silent · /);
  assert.match(html, /3 heard/);
  const laid = p._slMap.zigbee.pos;
  p._content();
  assert.equal(p._slMap.zigbee.pos, laid);
  // Every node on the map, the coordinator pinned in the middle
  assert.deepEqual([...laid.c].slice(0, 2), [500, 320]);
  // The pointer over the door: its router and its details
  assert.ok(p._slHover.adj.get('e2').has('r2'));
  assert.match(p._slHover.tips.get('e2'), /<b>Front door<\/b>[\s\S]*?Parent<\/span>Garage plug[\s\S]*?Area<\/span>Hall/);
  // The list by router, folded at first
  assert.doesNotMatch(html, /class="nrow/);
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_tree' } } : null) } });
  html = p._content();
  assert.match(html, /nrow silent[^>]*data-node="e2"[\s\S]*?Front door<\/span><span class="pill warn">Silent · /);
  // The search: the rest fades
  p._draft.sl_search = 'door';
  html = p._content();
  assert.match(html, /class="nn end silent hit" data-action="sl_pick" data-node="e2"/);
  assert.match(html, /class="nn router dim" data-action="sl_pick" data-node="r1"/);
  p._draft.sl_search = '';
  // Picked: detailed below, its parent and its battery, Ignore
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_pick', node: 'e2' } } : null) } });
  html = p._content();
  assert.match(html, /ndetail silent[\s\S]*?End device · Hall · heard [^·]+ · via Garage plug \(LQI 40\) · battery 12 %/);
  assert.match(html, /data-action="sl_ignore" data-device="d4"/);
  // Silent only: the living room fades
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_only' } } : null) } });
  html = p._content();
  assert.match(html, /class="nn router dim" data-action="sl_pick" data-node="r1"/);
  assert.doesNotMatch(html, /nrow[^>]*data-node="e1"/);
  // Another tab: back to the list
  p._resetTabState();
  assert.equal(p._slView, 'list');
  assert.equal(p._slOnly, false);
});

test('silent devices networks: Z-Wave from Z-Wave JS, each node under the last repeater of its route', async () => {
  const reg = [
    { id: 'zc', name: 'Z-Stick', identifiers: [['zwave_js', '42-1'], ['zwave_js', '42-1-134:1:90']] },
    { id: 'zr1', name: 'Hall plug', identifiers: [['zwave_js', '42-2']] },
    { id: 'zr2', name: 'Attic plug', identifiers: [['zwave_js', '42-3']] },
    { id: 'ze1', name: 'Attic sensor', identifiers: [['zwave_js', '42-4']] },
    { id: 'ze2', name_by_user: 'Back door', name: 'Door sensor', identifiers: [['zwave_js', '42-5']] },
  ];
  const status = {
    home_id: 42,
    nodes: [
      { node_id: 1, is_controller_node: true, is_routing: true, status: 4 },
      { node_id: 2, is_controller_node: false, is_routing: true, status: 4 },
      { node_id: 3, is_controller_node: false, is_routing: true, status: 4 },
      { node_id: 4, is_controller_node: false, is_routing: false, status: 1 },
      { node_id: 5, is_controller_node: false, is_routing: false, status: 3 },
    ],
  };
  const stats = {
    zr1: { rssi: -62, lwr: { repeaters: [], rssi: -62 } },
    zr2: { rssi: 127, lwr: { repeaters: ['zr1'], rssi: -77 } },
    ze1: { rssi: -88, lwr: { repeaters: ['zr1', 'zr2'] }, nlwr: { repeaters: ['zr2'] } },
    ze2: { rssi: null, lwr: null },
  };
  const graph = shZwaveGraph([status], reg, Object.entries(stats));
  const node = (id) => graph.nodes.find((n) => n.id === id);
  assert.equal(graph.source, 'zwave');
  assert.deepEqual([node('42-1').role, node('42-2').role, node('42-4').role], ['coordinator', 'router', 'end']);
  assert.deepEqual([node('42-2').parent, node('42-3').parent, node('42-4').parent, node('42-5').parent], ['42-1', '42-2', '42-3', '42-1']);
  assert.deepEqual([...node('42-4').observedPath], ['42-1', '42-2', '42-3', '42-4'].map((id) => node(id).name));
  assert.equal(node('42-5').observedPath, undefined);
  // 127: no reading, so the last route's RSSI
  assert.deepEqual([node('42-2').rssi, node('42-3').rssi, node('42-4').rssi, node('42-5').rssi], [-62, -77, -88, null]);
  assert.deepEqual([node('42-5').available, node('42-5').name, node('42-4').available], [false, 'Back door', true]);
  const keys = Array.from(graph.links, (l) => [l.a, l.b].sort().join('|')).sort();
  assert.deepEqual(keys, ['42-1|42-2', '42-1|42-3', '42-2|42-3', '42-3|42-4']);
  // Routes that loop: the node goes back under its controller
  const loop = shZwaveGraph([status], reg, [['zr1', { lwr: { repeaters: ['zr2'] } }], ['zr2', { lwr: { repeaters: ['zr1'] } }]]);
  assert.ok(['42-2', '42-3'].some((id) => loop.nodes.find((n) => n.id === id).parent === '42-1'));

  // The panel: a Z-Wave view, read from the network status and each node's statistics
  const state = { loaded: true, modules: ['silent'], tabs: ['silent'], silent: { tracked: 4, ignored: 0, integrations: ['zwave_js'], devices: [] } };
  const p = panel(state, 'silent');
  const calls = [];
  p._hass.config = { components: ['zwave_js'] };
  p._hass.callWS = async (msg) => {
    calls.push(msg);
    if (msg.type === 'config/device_registry/list') return reg;
    if (msg.type === 'zwave_js/network_status') return { controller: status };
    return state;
  };
  const subs = [];
  p._hass.connection = {
    subscribeMessage: async (cb, msg) => {
      subs.push(msg);
      setImmediate(() => cb(stats[msg.device_id]));
      return () => {};
    },
  };
  p._render = () => {};
  p._content();
  await new Promise((resolve) => setImmediate(resolve));
  assert.match(p._content(), /data-action="sl_view" data-view="zwave"/);
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_view', view: 'zwave' } } : null) } });
  p._content();
  for (let i = 0; i < 6; i++) await new Promise((resolve) => setImmediate(resolve));
  assert.ok(calls.some((m) => m.type === 'zwave_js/network_status' && m.device_id === 'zc'));
  assert.equal(subs.length, 4);
  assert.ok(subs.every((m) => m.type === 'zwave_js/subscribe_node_statistics'));
  const html = p._content();
  assert.match(html, /<svg class="nsvg" data-net="zwave"/);
  assert.match(html, /Z-Wave JS/);
  assert.match(html, /last working route/);
  assert.match(html, /class="nn end silent" data-action="sl_pick" data-node="42-5"/);
  assert.match(p._slHover.tips.get('42-4'), /RSSI<\/span>-88 dBm[\s\S]*?Parent<\/span>Attic plug/);
});

test('silent devices networks: Z-Wave from Z-Wave JS UI over MQTT, without the Z-Wave integration', async () => {
  const hex = 'e1c2b3a4';
  const home = Number.parseInt(hex, 16);
  const uid = (n) => ['mqtt', `zwavejs2mqtt_0x${hex}_node${n}`];
  const reg = [
    { id: 'uc', name: 'Z-Stick', identifiers: [uid(1)] },
    { id: 'ur', name: 'Hall plug', identifiers: [uid(2)] },
    { id: 'ue', name: 'Door sensor', identifiers: [uid(5)] },
    { id: 'zb', name: 'Zigbee plug', identifiers: [['mqtt', 'zigbee2mqtt_0x00124b']] },
  ];
  const gw = 'ZWAVE_GATEWAY-zui';
  const nodes = [
    { id: 1, isControllerNode: true, productLabel: 'ZST39', status: 'Alive', sdkVersion: '7.21.4', firmwareVersion: '1.50', RFRegion: 0 },
    { id: 2, status: 'Alive', isRouting: true, security: 'S2_Authenticated', zwavePlusVersion: 2, statistics: { rssi: -60, rtt: 32.4, lwr: { repeaters: [], protocolDataRate: 3 } } },
    { id: 5, status: 'Asleep', isRouting: false, security: 'None', isSecure: false, statistics: { rssi: -84, lwr: { repeaters: [2], protocolDataRate: 2 } } },
  ];
  const info = { homeid: home, controllerId: 1, zwaveVersion: '15.0.0' };
  const { networks, stats } = shZuiNetworks([{ info, nodes }], reg);
  const graph = shZwaveGraph(networks, reg, stats);
  const node = (id) => graph.nodes.find((n) => n.id === id);
  assert.deepEqual([node(`${home}-1`).role, node(`${home}-2`).role, node(`${home}-5`).role], ['coordinator', 'router', 'end']);
  assert.equal(node(`${home}-5`).parent, `${home}-2`);
  assert.equal(node(`${home}-5`).name, 'Door sensor');
  assert.deepEqual([node(`${home}-2`).zwave.security, node(`${home}-2`).zwave.rate, node(`${home}-2`).zwave.rtt], ['S2 Auth', '100 kbit/s', 32]);
  assert.deepEqual([node(`${home}-5`).zwave.status, node(`${home}-5`).zwave.security, node(`${home}-5`).rssi], ['asleep', 'none', -84]);
  assert.deepEqual({ ...node(`${home}-1`).zwave.controller }, { home: '0xE1C2B3A4', region: 'EU', sdk: '7.21.4', firmware: '1.50', driver: '15.0.0' });

  // Z-Wave JS UI doesn't discover its controller as a device: named after its product
  const bare = shZwaveGraph(networks, reg.filter((d) => d.id !== 'uc'), stats);
  assert.equal(bare.nodes.find((n) => n.id === `${home}-1`).name, 'ZST39');

  // The panel, over MQTT: `debug` is what mqtt/device/debug_info answers, `fail` makes getNodes fail
  // `client` is the gateway answering, `lost` the number of first asks that reach it before Home Assistant has
  // subscribed at the broker (their answers lost), `wait` the time the view may take
  const open = async ({ debug, prefix, fail = false, client = gw, lost = 0, wait = 0 }) => {
    const state = { loaded: true, modules: ['silent'], tabs: ['silent'], silent: { tracked: 3, ignored: 0, integrations: ['mqtt'], devices: [] } };
    const p = panel(state, 'silent');
    p._hass.config = { components: ['mqtt'] };
    const asked = [];
    p._hass.callWS = async (msg) => {
      if (msg.type === 'config/device_registry/list') return reg;
      if (msg.type === 'mqtt/device/debug_info') {
        asked.push(msg.device_id);
        if (!debug) throw new Error('unknown_command');
        return debug;
      }
      return state;
    };
    const subs = [];
    const published = [];
    const handlers = [];
    const send = (topic, payload) => {
      for (const cb of handlers) cb({ topic, payload: JSON.stringify(payload) });
    };
    p._hass.callService = async (domain, service, data) => {
      published.push([domain, service, data.topic, data.payload]);
      if (!data.topic.startsWith(`${prefix}/_CLIENTS/${client}/api/`) || lost-- > 0) return;
      if (data.topic.endsWith('/getInfo/set')) setImmediate(() => send(`${prefix}/_CLIENTS/${client}/api/getInfo`, { success: true, result: info }));
      if (data.topic.endsWith('/getNodes/set')) setImmediate(() => send(`${prefix}/_CLIENTS/${client}/api/getNodes`, fail ? { success: false, message: 'Driver not ready' } : { success: true, result: nodes }));
    };
    p._hass.connection = {
      subscribeMessage: async (cb, msg) => {
        subs.push(msg.topic);
        handlers.push(cb);
        if (msg.topic === '+/_CLIENTS/+/status') setImmediate(() => send(`${prefix}/_CLIENTS/${client}/status`, { value: true, time: 1 }));
        return () => {};
      },
    };
    p._render = () => {};
    // With `wait`, the panel's timers run for real meanwhile, and are all stopped after
    const stubs = { setTimeout: context.setTimeout, setInterval: context.setInterval };
    const timers = [];
    if (wait) {
      context.setTimeout = (fn, ms) => timers.push(setTimeout(fn, ms)) && timers.at(-1);
      context.setInterval = (fn, ms) => timers.push(setInterval(fn, ms)) && timers.at(-1);
    }
    p._content();
    await new Promise((resolve) => setImmediate(resolve));
    assert.match(p._content(), /data-action="sl_view" data-view="zwave"/);
    p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_view', view: 'zwave' } } : null) } });
    p._content();
    for (let i = 0; i < 12; i++) await new Promise((resolve) => setImmediate(resolve));
    if (wait) {
      await new Promise((resolve) => setTimeout(resolve, wait));
      for (const t of timers) {
        clearTimeout(t);
        clearInterval(t);
      }
      Object.assign(context, stubs);
    }
    return { p, subs, published, asked };
  };
  const asks = (prefix, client = gw) => [
    ['mqtt', 'publish', `${prefix}/_CLIENTS/${client}/api/getInfo/set`, '{"args":[]}'],
    ['mqtt', 'publish', `${prefix}/_CLIENTS/${client}/api/getNodes/set`, '{"args":[]}'],
  ];

  // The gateway from the discovery's topics: any prefix, even of several levels, and no status needed (not retained)
  const debug = { entities: [{ subscriptions: [{ topic: `home/zwave/_CLIENTS/${gw}/status` }, { topic: 'home/zwave/hall/plug/37/0/currentValue' }], discovery_data: { payload: {} } }] };
  const a = await open({ debug, prefix: 'home/zwave' });
  assert.deepEqual(a.asked, ['uc']);
  assert.deepEqual(a.subs, [
    'home/zwave/_CLIENTS/+/api/getInfo',
    'home/zwave/_CLIENTS/+/api/getNodes',
    '+/_CLIENTS/+/api/getInfo',
    '+/_CLIENTS/+/api/getNodes',
    'home/zwave/_CLIENTS/+/status',
    '+/_CLIENTS/+/status',
  ]);
  assert.deepEqual(a.published, asks('home/zwave'));
  assert.match(a.p._content(), /<svg class="nsvg" data-net="zwave"/);
  assert.match(a.p._content(), new RegExp(`data-node="${home}-5"`));

  // Without the discovery's topics: the gateways from their retained status, under any one-level prefix
  const b = await open({ prefix: 'zw2' });
  assert.deepEqual(b.subs, ['+/_CLIENTS/+/api/getInfo', '+/_CLIENTS/+/api/getNodes', '+/_CLIENTS/+/status']);
  assert.deepEqual(b.published, asks('zw2'));
  assert.match(b.p._content(), /<svg class="nsvg" data-net="zwave"/);

  // A gateway that can't answer (driver not ready): the error at once, without waiting
  const c = await open({ debug, prefix: 'home/zwave', fail: true });
  assert.equal(c.p._slMap.zwave.error, en.selector.panel.options.sl_zui_none);

  // Home Assistant's discovery payload as a text (YAML, its topics quoted) and no availability subscription: the
  // gateway from the payload, not a prefix with its quote (#234)
  const zui = 'ZWAVE_GATEWAY-zwave-js-ui';
  const yaml = `name: Switch\navailability:\n- payload_available: 'true'\n  topic: 'zwave/nodeID_11/status'\n- topic: 'zwave/_CLIENTS/${zui}/status'\n  value_template: "{{'online' if value_json.value else 'offline'}}"\n- topic: zwave/driver/status\n`;
  const d = await open({ debug: { entities: [{ subscriptions: [], discovery_data: { payload: yaml } }] }, prefix: 'zwave', client: zui });
  assert.deepEqual(d.published, asks('zwave', zui));
  assert.match(d.p._content(), /<svg class="nsvg" data-net="zwave"/);

  // The first asks reach the gateway before Home Assistant has subscribed to its answers: asked again
  const e = await open({ debug, prefix: 'home/zwave', lost: 2, wait: 2500 });
  assert.deepEqual(e.published, [...asks('home/zwave'), ...asks('home/zwave')]);
  assert.match(e.p._content(), /<svg class="nsvg" data-net="zwave"/);

  // A gateway slow to answer (a big network): asked again after 2 s, then not before 4 s more — never in a loop
  const slow = await open({ debug, prefix: 'home/zwave', lost: Number.POSITIVE_INFINITY, wait: 4500 });
  assert.deepEqual(slow.published, [...asks('home/zwave'), ...asks('home/zwave')]);

  // A gateway of the discovery that doesn't answer: the one online under any prefix still read, without waiting 15 s
  const f = await open({ debug, prefix: 'zwave', client: zui, wait: 3300 });
  assert.deepEqual(f.published.slice(0, 4), [...asks('home/zwave'), ...asks('zwave', zui)]);
  assert.match(f.p._content(), /<svg class="nsvg" data-net="zwave"/);
});

test('silent devices networks: Z-Wave JS UI gateways from the debug info of its discovered devices', () => {
  const gw = 'ZWAVE_GATEWAY-zwave-js-ui';
  const plain = (r) => JSON.parse(JSON.stringify(r));
  // Topics as Home Assistant subscribes to them, a discovery payload as an object
  assert.deepEqual(plain(shZuiTopics([`zwave/_CLIENTS/${gw}/status`, 'zwave/nodeID_11/status', { availability: [{ topic: 'home/zw/driver/status' }] }])), {
    gateways: [{ prefix: 'zwave', client: gw }],
    prefixes: ['zwave', 'home/zw'],
  });
  // A text: YAML (quoted, single or double), JSON escaped in a string, flow style
  for (const text of [
    `availability:\n- topic: 'zwave/_CLIENTS/${gw}/status'\n`,
    `availability:\n- topic: "zwave/_CLIENTS/${gw}/status"\n`,
    JSON.stringify(JSON.stringify({ availability: [{ topic: `zwave/_CLIENTS/${gw}/status` }] })),
    `availability: [{topic: zwave/_CLIENTS/${gw}/status}]`,
    `availability:\n  - topic: |-\n      zwave/_CLIENTS/${gw}/status`,
  ]) {
    assert.deepEqual(plain(shZuiTopics([text]).gateways), [{ prefix: 'zwave', client: gw }], text);
  }
  // Wildcards, quotes or empty levels are never a prefix
  assert.deepEqual(plain(shZuiTopics(['+/_CLIENTS/+/status', `/_CLIENTS/${gw}/status`, `a//b/_CLIENTS/${gw}/status`, null, 3])), { gateways: [], prefixes: [] });
});

test('silent devices networks: Z-Wave nodes carry what Z-Wave JS tells (status, security, rate, controller)', async () => {
  const reg = [
    { id: 'zc', name: 'Z-Stick', identifiers: [['zwave_js', '3824032301-1']] },
    { id: 'za', name: 'Sensor', identifiers: [['zwave_js', '3824032301-4']] },
    { id: 'zl', name: 'LR plug', identifiers: [['zwave_js', '3824032301-257']] },
  ];
  const status = {
    home_id: 3824032301,
    rf_region: 0,
    sdk_version: '7.21.4',
    firmware_version: '7.21.3',
    client: { driver_version: '15.4.1' },
    nodes: [
      { node_id: 1, is_controller_node: true, is_routing: true, status: 4 },
      { node_id: 4, is_routing: false, status: 1, is_secure: true, highest_security_class: 7, zwave_plus_version: 2 },
      { node_id: 257, is_routing: false, status: 4, is_secure: false, highest_security_class: -1 },
    ],
  };
  const stats = [
    ['za', { rssi: -70, rtt: 34.6, lwr: { repeaters: [], protocol_data_rate: 2 } }],
    ['zl', { rssi: -60, rtt: -1, lwr: { repeaters: [], protocol_data_rate: 4 } }],
  ];
  const graph = shZwaveGraph([status], reg, stats);
  const zw = (id) => graph.nodes.find((n) => n.id === id).zwave;
  assert.deepEqual({ ...zw('3824032301-1').controller }, { home: '0xE3EE1A2D', region: 'EU', sdk: '7.21.4', firmware: '7.21.3', driver: '15.4.1' });
  assert.deepEqual([zw('3824032301-4').status, zw('3824032301-4').security, zw('3824032301-4').plus, zw('3824032301-4').rate, zw('3824032301-4').rtt, zw('3824032301-4').lr], ['asleep', 'S0', 2, '40 kbit/s', 35, false]);
  assert.deepEqual([zw('3824032301-257').security, zw('3824032301-257').lr, zw('3824032301-257').rate, zw('3824032301-257').rtt], ['none', true, '100 kbit/s LR', null]);

  // The panel: the asleep pill and ring, the facts in the tooltip and the detail
  const state = { loaded: true, modules: ['silent'], tabs: ['silent'], silent: { tracked: 2, ignored: 0, integrations: ['zwave_js'], devices: [] } };
  const p = panel(state, 'silent');
  p._slReg = { devices: reg };
  p._slMap = { zwave: { ...graph, loading: false, at: Date.now() } };
  p._slView = 'zwave';
  p._render = () => {};
  const html = p._slNetwork('zwave');
  assert.match(html, /sl_zw_n_asleep|1 asleep/);
  assert.match(html, /class="nn end asleep" data-action="sl_pick" data-node="3824032301-4"/);
  assert.match(p._slHover.tips.get('3824032301-4'), /S0[\s\S]*?40 kbit\/s[\s\S]*?35 ms/);
  assert.match(p._slHover.tips.get('3824032301-1'), /0xE3EE1A2D[\s\S]*?EU[\s\S]*?7\.21\.4[\s\S]*?15\.4\.1/);
  p._slSel = '3824032301-257';
  assert.match(p._slNetwork('zwave'), /class="ndetail[^"]*"[\s\S]*?Long Range · 100 kbit\/s LR/);
});

test('network map tooltip: beside the node and its name, never over them, inside the map', () => {
  const box = { w: 1000, h: 600 };
  const tip = { w: 200, h: 180 };
  const over = (n, at) => at.x < n.r && at.x + tip.w > n.l && at.y < n.b && at.y + tip.h > n.t;
  const inside = (at) => at.x >= 8 && at.y >= 8 && at.x + tip.w <= box.w - 8 && at.y + tip.h <= box.h - 8;
  // Room on the right: right of the label, centred on it
  const mid = { l: 400, t: 300, r: 560, b: 330 };
  assert.deepEqual({ ...shTipPlace(mid, tip, box) }, { x: 572, y: 225 });
  // Near each edge and corner: another side, still clear of the node and inside the map
  for (const n of [
    { l: 760, t: 280, r: 990, b: 310 },
    { l: 10, t: 10, r: 980, b: 40 },
    { l: 10, t: 560, r: 980, b: 590 },
    { l: 850, t: 520, r: 995, b: 595 },
    { l: 5, t: 5, r: 120, b: 40 },
  ]) {
    const at = shTipPlace(n, tip, box);
    assert.ok(!over(n, at), JSON.stringify([n, at]));
    assert.ok(inside(at), JSON.stringify([n, at]));
  }
  // A controller's name centred under it, the tip bigger than the room under: right of it
  const ctrl = { l: 480, t: 420, r: 620, b: 520 };
  const at = shTipPlace(ctrl, { w: 260, h: 260 }, box);
  assert.ok(at.x >= ctrl.r);
  // A neighbour on the right: the side that covers no other node (left), not the first one
  const n = { l: 400, t: 300, r: 500, b: 330 };
  const right = { l: 530, t: 290, r: 650, b: 340 };
  const left = { ...shTipPlace(n, tip, box, [right]) };
  assert.ok(left.x + tip.w <= n.l, JSON.stringify(left));
  // Neighbours all around but one corner free: the place that covers the fewest
  const crowd = [right, { l: 150, t: 290, r: 380, b: 340 }, { l: 380, t: 360, r: 520, b: 400 }];
  const free = { ...shTipPlace(n, tip, box, crowd) };
  assert.equal(crowd.filter((o) => free.x < o.r && free.x + tip.w > o.l && free.y < o.b && free.y + tip.h > o.t).length, 0, JSON.stringify(free));
});

test('z-wave node statistics: read once, unsubscribed once even when more messages come', async () => {
  const p = panel({ loaded: true, modules: ['silent'], tabs: ['silent'] }, 'silent');
  let stops = 0;
  p._hass.connection = {
    subscribeMessage: async (cb) => {
      cb({ rssi: -60 });
      cb({ rssi: -61 });
      return () => {
        stops += 1;
      };
    },
  };
  assert.deepEqual(await p._slZwaveStats('d1'), { rssi: -60 });
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(stops, 1);
  // No connection that subscribes: no statistics
  p._hass.connection = {};
  assert.equal(await p._slZwaveStats('d1'), null);
});

test('logs tab: the errors and warnings by integration, a level and a period; Ignore, Reload, Clear', async () => {
  const now = Date.now() / 1000;
  const entry = (name, level, message, count, hoursAgo, exception = '') => ({
    name, level, message: [message], count, timestamp: now - hoursAgo * 3600, first_occurred: now - 48 * 3600, source: ['/config/custom_components/x/coordinator.py', 142], exception,
  });
  const entries = [
    entry('custom_components.tapo_cameras.coordinator', 'ERROR', 'Error fetching Salon C200 data: TimeoutError', 21, 0.05, 'Traceback (most recent call last):\n  File "coordinator.py"'),
    entry('homeassistant.components.mqtt.client', 'ERROR', 'Disconnected from MQTT server', 9, 1.5),
    entry('homeassistant.components.meteo_france', 'WARNING', 'Update of weather.rennes is taking over 10 seconds', 38, 0.2),
    entry('homeassistant.components.hue', 'ERROR', 'Old error', 3, 30),
  ];
  const state = { loaded: true, modules: ['logs'], tabs: ['logs'], logs: { error_threshold: 10, ignored_messages: [] } };
  const p = panel(state, 'logs');
  p._hass.callWS = async (msg) => (msg.type === 'system_log/list' ? entries : []);
  await p._lgLoad(true);
  // 24 h by default: hue left out; the most errors first
  const groups = p._lgGroups('all', 'day');
  assert.deepEqual([...groups.map((g) => g.domain)], ['tapo_cameras', 'mqtt', 'meteo_france']);
  assert.equal(groups[0].errors, 21);
  assert.ok(groups[0].custom);
  const html = p._content();
  assert.match(html, /<b>30<\/b>[\s\S]*?Errors · 21 frequent</);
  assert.doesNotMatch(html, /lgnote/);
  assert.match(html, /lggroup bad[\s\S]*?tapo_cameras[\s\S]*?21 errors/);
  assert.match(html, /<details><summary class="s">Traceback/);
  assert.match(html, /×21 · [^·]+ · custom_components\.tapo_cameras\.coordinator<[\s\S]*title="x\/coordinator\.py:142"/);
  // Status: only the integration beyond the threshold counts (mqtt's 9 errors are occasional)
  assert.deepEqual([...p._stArea('logs')], ['bad', '21 frequent errors · 24 h', 'tapo_cameras ×21']);
  // Below the threshold, occasional errors leave the status in good health
  state.logs.error_threshold = 50;
  assert.deepEqual([...p._stArea('logs')], ['good', 'No frequent errors', '30 occasional errors']);
  state.logs.error_threshold = 10;
  // A single one is in the singular
  assert.equal(p._count('lg_n_errors', 1), '1 error');
  assert.equal(p._count('lg_n_warnings', 1), '1 warning');
  assert.equal(p._count('lg_n_errors', 2), '2 errors');
  assert.equal(p._count('sc_n_unprotected', 1), '1 add-on not protected');
  // Without a string of its own, the plural
  assert.equal(p._count('sl_n_weak', 1), '1 with a weak signal');
  p._lg.entries = [entry('homeassistant.components.hue', 'ERROR', 'Once', 1, 1), entry('homeassistant.components.hue', 'WARNING', 'Once too', 1, 1)];
  assert.match(p._content(), />1 error · 1 warning</);
  assert.deepEqual([...p._stArea('logs')], ['good', 'No frequent errors', '1 occasional error']);
  p._lg.entries = entries;
  // Errors only, since start: hue back, meteo_france out
  p._render = () => {};
  const click = (action, dataset) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action, ...dataset } } : null) } });
  click('lg_level', { value: 'error' });
  click('lg_period', { value: 'all' });
  assert.match(p._content(), /<div class="lgnote">The list shows errors only/);
  assert.match(p._content(), /hue/);
  assert.doesNotMatch(p._content(), /meteo_france/);
  // An ignored message is left out everywhere
  state.logs.ignored_messages = ['homeassistant.components.mqtt.client|Disconnected from MQTT server'];
  assert.deepEqual([...p._lgGroups('all', 'day').map((g) => g.domain)], ['tapo_cameras', 'meteo_france']);
  // Ignore, Reload and Clear call Home Assistant
  const calls = [];
  p._hass.callWS = async (msg) => {
    calls.push(`${msg.type}${msg.key ? ` ${msg.key}` : ''}${msg.domain ? ` ${msg.domain}` : ''}`);
    return msg.type === 'config_entries/get' ? [{ entry_id: 'e1' }] : msg.type === 'system_log/list' ? entries : state;
  };
  p._hass.callService = async (domain, service, data) => calls.push(`${domain}.${service}${data.entry_id ? ` ${data.entry_id}` : ''}`);
  await click('lg_ignore', { key: 'custom_components.tapo_cameras.coordinator|Error fetching Salon C200 data: TimeoutError' });
  await click('lg_reload', { domain: 'tapo_cameras' });
  click('lg_clear_confirm');
  assert.match(p._content(), /Clear Home Assistant&#39;s log\?/);
  await click('lg_clear');
  assert.equal(
    JSON.stringify(calls.filter((c) => !c.startsWith('system_hub/state') && !c.startsWith('system_log/list'))),
    JSON.stringify([
      'system_hub/logs_ignore custom_components.tapo_cameras.coordinator|Error fetching Salon C200 data: TimeoutError',
      'config_entries/get tapo_cameras',
      'homeassistant.reload_config_entry e1',
      'system_log.clear',
    ]),
  );
});

test('database tab: size against the limit, retention, the devices that write the most; purge, exclude, purge and repack', async () => {
  const data = {
    engine: 'sqlite',
    size: 2.4 * 1073741824,
    keep_days: 10,
    auto_purge: true,
    total_day: 20000,
    counted_at: Date.now() / 1000 - 600,
    free: 300 * 1048576,
    entity_id: 'sensor.system_hub_database_database_size',
    tables: [
      { name: 'states', rows: 900000, size: 1.8 * 1073741824 },
      { name: 'statistics', rows: 120000, size: 0.6 * 1073741824 },
    ],
    top: [
      {
        device_id: 'dev1',
        name: 'Linky',
        area: 'Garage',
        count: 9000,
        excluded: 1,
        entity_ids: ['sensor.power', 'sensor.current', 'sensor.voltage'],
        entities: [
          { entity_id: 'sensor.power', name: 'Power', count: 8000, excluded: false },
          { entity_id: 'sensor.current', name: 'Current', count: 900, excluded: true },
        ],
      },
      { device_id: null, name: 'Uptime', area: null, count: 2000, excluded: 1, entity_ids: ['sensor.uptime'], entities: [{ entity_id: 'sensor.uptime', name: 'Uptime', count: 2000, excluded: true }] },
    ],
  };
  const state = { loaded: true, modules: ['database'], tabs: ['database'], database: { max_size: 2 } };
  const p = panel(state, 'database');
  const calls = [];
  p._hass.callWS = async (msg) => {
    calls.push(`${msg.type}${msg.force ? ' force' : ''}`);
    if (msg.type === 'recorder/statistics_during_period') {
      // A week ago 2.30 GiB, today 2.40 GiB
      const day = 86400e3;
      return { [msg.statistic_ids[0]]: [8, 7, 1].map((d) => ({ start: Date.now() - d * day, mean: (d === 1 ? 2.39 : 2.3) * 1073741824 })) };
    }
    return msg.type === 'system_hub/database' ? data : state;
  };
  p._hass.callService = async (domain, service, d) => calls.push(`${domain}.${service} ${JSON.stringify(d)}`);
  p._render = () => {};
  await p._dbLoad(true);
  let html = p._content();
  assert.match(html, /tile bad[\s\S]*?2\.40 GiB[\s\S]*?Size/);
  assert.match(html, /Beyond 2 GiB/);
  assert.match(html, /10 days[\s\S]*?Retention/);
  assert.match(html, /Devices that write the most/);
  // The growth from the size sensor's daily means, what a repack would free, the tables the biggest first
  assert.match(html, /\+102 MiB[\s\S]*?Growth in 7 days/);
  assert.ok(calls.includes('recorder/statistics_during_period'));
  assert.match(html, /300 MiB[\s\S]*?Freed by a repack/);
  assert.match(html, /Tables[\s\S]*?states[\s\S]*?900,000 rows[\s\S]*?width:75%[\s\S]*?1\.80 GiB[\s\S]*?statistics/);
  // A device: its area, its entities that wrote, its share; an entity without a device on its own row, no chevron
  assert.match(html, /Linky <span class="pill">1 excluded<\/span>[\s\S]*?Garage · 3 entities[\s\S]*?width:45%[\s\S]*?<b>9,000<\/b><span class="s">45 %/);
  assert.match(html, /Uptime <span class="pill">Excluded<\/span>[\s\S]*?sensor\.uptime · No device/);
  assert.equal((html.match(/data-action="db_open"/g) || []).length, 1);
  assert.doesNotMatch(html, /data-entity="sensor\.power"/);
  assert.match(html, /Choose devices/);
  assert.deepEqual([...p._stArea('database')].slice(0, 2), ['warn', '2.40 GiB']);
  const click = (action, dataset) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action, ...dataset } } : null) } });
  // Unfolded: its entities that wrote the most, and how many are not shown
  click('db_open', { key: 'dev1' });
  html = p._content();
  assert.match(html, /aria-expanded="true"/);
  assert.match(html, /data-entity="sensor\.power"[\s\S]*?Power[\s\S]*?<b>8,000<\/b><span class="s">40 %/);
  assert.match(html, /Current <span class="pill">Excluded/);
  assert.match(html, /1 more entity</);
  // One entity of the device: half ticked; the device: all its entities, the one not shown included
  click('db_pick', { entity: 'sensor.power' });
  assert.match(p._content(), /mdi:checkbox-intermediate/);
  click('db_pick_device', { key: 'dev1' });
  assert.deepEqual([...p._dbSel].sort(), ['sensor.current', 'sensor.power', 'sensor.voltage']);
  click('db_pick_device', { key: 'dev1' });
  assert.equal(p._dbSel.size, 0);
  click('db_pick_device', { key: 'dev1' });
  click('db_pick_device', { key: 'sensor.uptime' });
  html = p._content();
  assert.match(html, /Purge their history \(4\)/);
  assert.match(html, /recorder:\n {2}exclude:\n {4}entities:\n {6}- sensor\.power\n {6}- sensor\.current\n {6}- sensor\.voltage\n {6}- sensor\.uptime/);
  click('db_purge_confirm');
  assert.match(p._content(), /Remove the whole history of the 4 entities chosen\?/);
  await click('db_purge');
  click('db_repack_confirm');
  assert.match(p._content(), /older than 10 days and repack/);
  await click('db_repack');
  assert.deepEqual(
    calls.filter((c) => c.startsWith('recorder.')),
    ['recorder.purge_entities {"entity_id":["sensor.power","sensor.current","sensor.voltage","sensor.uptime"],"keep_days":0}', 'recorder.purge {"keep_days":10,"repack":true}'],
  );
  assert.ok(calls.includes('system_hub/database force'));
  // Another engine: no size, the tile says so
  data.engine = 'postgresql';
  data.size = null;
  await p._dbLoad(true);
  assert.match(p._content(), /title="Size unknown for this engine"[\s\S]*?—/);
  assert.match(p._content(), /PostgreSQL/);
  // MariaDB / MySQL: the size the server tells, the rows estimated
  data.engine = 'mysql';
  data.size = 1.2 * 1073741824;
  await p._dbLoad(true);
  assert.match(p._content(), /1\.20 GiB[\s\S]*?MariaDB \/ MySQL/);
  assert.match(p._content(), /≈ 900,000 rows/);
});

test('database tab: the advised configuration, wildcards quoted, with the lines already there and the kept ones on demand', async () => {
  const advice = {
    total_day: 20000,
    counted_at: Date.now() / 1000,
    current: { domains: [], entity_globs: ['sensor.juju35_*'], entities: [], event_types: ['call_service'] },
    groups: [
      { key: 'domain:update', domain: 'update', name: 'Update', whole_domain: true, count: 400, entities: 75, kept: 0, advised: true, lines: { domains: ['update'] }, lines_all: { domains: ['update'] } },
      {
        key: 'dockhand', domain: 'dockhand', name: 'Dockhand', whole_domain: false, count: 6000, count_all: 6200, entities: 390, kept: 4, advised: true,
        lines: { entity_globs: ['*.dockhand_*', 'sensor.nas_*'], entities: ['sensor.home_assistant_type_de_connexion'] },
        lines_all: { entity_globs: ['*.dockhand_*', 'sensor.nas_*', 'switch.nas_*'], entities: ['sensor.home_assistant_type_de_connexion'] },
      },
      { key: 'carburants_france', domain: 'carburants_france', name: 'Carburants', whole_domain: false, count: 50, count_all: 900, entities: 2, kept: 12, advised: false, lines: { entity_globs: [], entities: ['sensor.a', 'sensor.b'] }, lines_all: { entity_globs: ['sensor.carb_*'], entities: [] } },
    ],
  };
  const state = { loaded: true, modules: ['database'], tabs: ['database'], database: { max_size: 2 } };
  const p = panel(state, 'database');
  p._hass.callWS = async (msg) => (msg.type === 'system_hub/database_advice' ? advice : state);
  p._render = () => {};
  await p._dbAdvLoad(true);
  let html = p._dbAdvice();
  // The advised ones ticked at once; the gain over the states of the day
  assert.match(html, /Advised configuration[\s\S]*?−32 % of the states a day · 465 entities → 6 lines/);
  assert.match(html, /Dockhand[\s\S]*?390 entities · 2 wildcards \+ 1 entities · 6,000 states a day[\s\S]*?Display only/);
  assert.match(html, /Carburants[\s\S]*?Mostly statistics/);
  assert.match(html, /\+12 kept/);
  // The lines already there first, a wildcard first quoted
  assert.match(html, /recorder:\n {2}exclude:\n {4}domains:\n {6}- update\n {4}entity_globs:\n {6}- sensor\.juju35_\*\n {6}- &#34;\*\.dockhand_\*&#34;\n {6}- sensor\.nas_\*\n {4}entities:\n {6}- sensor\.home_assistant_type_de_connexion\n {4}event_types:\n {6}- call_service/);
  assert.match(html, /Replace the exclude: section/);
  const click = (action, dataset) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action, ...dataset } } : null) } });
  // The kept ones of Carburants: ticked with them, their own wildcard
  click('dbadv_all', { key: 'carburants_france' });
  html = p._dbAdvice();
  assert.match(html, /- sensor\.carb_\*/);
  assert.doesNotMatch(html, /- sensor\.a\n/);
  // Another tab and back: ticked as advised again, the kept ones out
  p._resetTabState();
  assert.deepEqual([...p._dbAdv.picked].sort(), ['dockhand', 'domain:update']);
  assert.equal(p._dbAdv.all.size, 0);
  // Nothing ticked: nothing to copy
  for (const key of ['domain:update', 'dockhand']) click('dbadv_pick', { key });
  html = p._dbAdvice();
  assert.match(html, /Tick the integrations/);
  assert.doesNotMatch(html, /data-action="dbadv_copy"/);
  // configuration.yaml not read: only the new lines, and how to add them
  advice.current = null;
  await p._dbAdvLoad(true);
  assert.match(p._dbAdvice(), /could not be read/);
  // The advice refused at its first read: the error, and Refresh to ask again
  p._hass.callWS = async () => {
    throw new Error('boom');
  };
  p._dbAdv = null;
  await p._dbAdvLoad(true);
  assert.match(p._dbAdvice(), /boom[\s\S]*?data-action="dbadv_retry"/);
});

test('sidebar icon: the Status tab tone given to this browser at each read, the panel never registered again', async () => {
  const state = { loaded: true, modules: ['logs'], tabs: ['logs'], logs: { error_threshold: 10, ignored_messages: [] } };
  const p = panel(state, 'status');
  const tones = [];
  context.systemHubSetTone = (tone) => tones.push(tone);
  const ws = [];
  p._hass.callWS = async (msg) => {
    ws.push(msg.type);
    return msg.type === 'system_log/list' ? [] : state;
  };
  p._lg = { entries: [], at: Date.now() };
  p._reportTone();
  assert.deepEqual([...tones], ['good']);
  // Errors beyond the threshold: one problem, the score still good; two: warn
  const now = Date.now() / 1000;
  p._lg.entries = [{ name: 'custom_components.x', level: 'ERROR', message: ['Boom'], count: 40, timestamp: now }];
  assert.equal(p._stTone().score, 85);
  assert.equal(p._stTone().tone, 'good');
  p._stArea = (tab) => (tab === 'logs' ? ['bad', '', ''] : null);
  state.modules = ['logs', 'silent'];
  state.tabs = ['logs', 'silent'];
  p._stArea = () => ['bad', '', ''];
  assert.equal(p._stTone().tone, 'warn');
  p._reportTone();
  assert.deepEqual([...tones], ['good', 'warn']);
  // Read without being shown (system-hub-icons.js): nothing rendered, the tone given with the read; no command sent
  const probe = panel(state, 'status');
  probe._headless = true;
  probe._renderShell = () => assert.fail('rendered');
  probe._hass.callWS = async (msg) => {
    ws.push(msg.type);
    return msg.type === 'system_log/list' ? [] : { loaded: true, modules: [], tabs: [] };
  };
  await probe._load();
  assert.equal(tones.at(-1), 'good');
  assert.ok(!ws.includes('system_hub/sidebar_icon'));
  delete context.systemHubSetTone;
});

test('security tab: refused logins, accounts, tokens (Revoke), exposure, add-ons, credentials in clear', async () => {
  const now = Date.now() / 1000;
  const data = {
    refused: [
      { ip: '8.8.8.8', host: 'dns.google', count: 5, day: 5, last: now - 7200, url: '/auth/token', internet: true, ignored: false },
      { ip: '192.168.1.37', host: null, count: 1, day: 0, last: now - 90000, url: null, internet: false, ignored: false },
    ],
    bans: [{ ip: '8.8.8.8', at: now - 7000, internet: true }],
    exposure: { external_url: 'https://ha.example.org', https: true, trusted_proxies: ['172.30.33.0/24'], ip_ban: true, login_threshold: 5, cloud: false },
    users: [
      { id: 'u1', name: 'Julien', owner: true, admin: true, active: true, local_only: false, mfa: true, sessions: 3, last_used: now - 180 },
      { id: 'u2', name: 'Marie', owner: false, admin: true, active: true, local_only: false, mfa: false, sessions: 2, last_used: now - 172800 },
    ],
    tokens: [{ id: 't1', name: 'Old script', user: 'Julien', created: now - 60000000, last_used: null, last_ip: null, unused: true }],
    addons: [
      { slug: 'ssh', name: 'Advanced SSH', protected: false, full_access: true, host_network: true, rating: 2 },
      { slug: 'mqtt', name: 'Mosquitto', protected: true, full_access: false, host_network: false, rating: 6 },
      { slug: 'terminal', name: 'Terminal', protected: false, full_access: false, host_network: false, rating: 5, allowed: true },
    ],
    config: [{ file: 'configuration.yaml', line: 142, key: 'password' }],
    scanned_at: now - 600,
    token_unused_days: 90,
  };
  const state = { loaded: true, modules: ['security'], tabs: ['security'], security: { notify: true, ignored_ips: [] } };
  const p = panel(state, 'security');
  const calls = [];
  p._hass.callWS = async (msg) => {
    calls.push(`${msg.type}${msg.ip ? ` ${msg.ip}` : ''}${msg.token_id ? ` ${msg.token_id}` : ''}${msg.force ? ' force' : ''}`);
    return msg.type === 'system_hub/security' ? data : state;
  };
  p._render = () => {};
  await p._scLoad(true);
  // Its four sub-tabs, each with its own sections; the first keeps the module's name
  const subs = ['security', 'security_accounts', 'security_system', 'security_outbound'];
  assert.equal(JSON.stringify(p._tabs().filter((t) => t.startsWith('security'))), JSON.stringify(subs));
  assert.equal(p._groupName('security'), 'Security');
  const content = (tab) => {
    p._tab = tab;
    return p._content();
  };
  assert.match(content('security'), /Refused logins · 24 h[\s\S]*?Exposure/);
  assert.doesNotMatch(content('security'), /Old script|Advanced SSH/);
  assert.match(content('security_accounts'), /Admins without 2FA[\s\S]*?Marie[\s\S]*?Old script/);
  assert.match(content('security_system'), /Advanced SSH[\s\S]*?configuration\.yaml/);
  assert.match(content('security_outbound'), /Not tracked/);
  // The sub-tabs' dots: logins and add-ons in red, accounts in amber, outbound fine
  p._tab = 'security';
  assert.match(p._subtabs(), /data-subtab="security"[^>]*>[\s\S]*?Logins<span class="subdot bad"[\s\S]*?Accounts<span class="subdot warn"[\s\S]*?Add-ons &#38; config<span class="subdot bad"[\s\S]*?Outbound<\/button>/);
  const html = subs.map(content).join('');
  assert.match(html, /tile bad[\s\S]*?<b>5<\/b>[\s\S]*?Refused logins · 24 h/);
  assert.match(html, /1 of 2[\s\S]*?Admins without 2FA/);
  assert.match(html, /8\.8\.8\.8[\s\S]*?dns\.google · Internet · ×5[\s\S]*?Banned/);
  assert.match(html, /Automatic ban on: an IP is banned after 5 failures[\s\S]*?1 IP banned/);
  assert.match(html, /Marie[\s\S]*?Administrator[\s\S]*?No 2FA/);
  assert.match(html, /Old script[\s\S]*?never used[\s\S]*?Unused/);
  assert.match(html, /Advanced SSH[\s\S]*?protection mode off · full hardware access · host network access · security rating 2\/8[\s\S]*?Not protected/);
  assert.doesNotMatch(html, /Mosquitto/);
  assert.match(html, /3 · 1 without remark/);
  // Allowed to run unprotected: listed, not a problem, Withdraw offered; the other one Allow
  assert.match(html, /Terminal[\s\S]*?protection mode off · security rating 5\/8[\s\S]*?Allowed[\s\S]*?data-action="sc_allow"[^>]*data-slug="terminal"[^>]*data-allow="false"[\s\S]*?Withdraw/);
  assert.match(html, /data-action="sc_allow"[^>]*data-slug="ssh"[^>]*data-allow="true"[\s\S]*?Allow/);
  assert.equal(p._scSummary().unprotected.length, 1);
  assert.match(html, /<code>configuration\.yaml<\/code> line 142 · <code>password<\/code>/);
  assert.deepEqual([...p._stArea('security')].slice(0, 2), ['bad', '5 refused logins']);
  // Revoke asks first; Ignore and Scan now call the server
  const click = (action, dataset) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action, ...dataset } } : null) } });
  click('sc_revoke_confirm', { token: 't1' });
  assert.match(content('security_accounts'), /Revoke the token “Old script”\?/);
  await click('sc_revoke', { token: 't1' });
  await click('sc_ignore', { ip: '192.168.1.37', ignore: 'true' });
  await click('sc_allow', { slug: 'ssh', allow: 'true' });
  await click('sc_scan');
  assert.deepEqual(
    calls.filter((c) => !c.startsWith('system_hub/state') && c !== 'system_hub/security' && c !== 'system_hub/access_review'),
    ['system_hub/security_revoke t1', 'system_hub/security_ignore 192.168.1.37', 'system_hub/security_allow_addon', 'system_hub/security force'],
  );
  // Acknowledge on the banned address: no more a problem, listed with Acknowledged and the way back, not ignored
  assert.match(content('security'), /8\.8\.8\.8[\s\S]*?Banned[\s\S]*?data-action="sc_ack"[^>]*data-ip="8\.8\.8\.8"[^>]*data-ack="true"[\s\S]*?Acknowledge/);
  await click('sc_ack', { ip: '8.8.8.8', ack: 'true' });
  assert.ok(calls.includes('system_hub/security_ack 8.8.8.8'));
  data.refused[0].acked = true;
  data.bans[0].acked = true;
  await p._scLoad(true);
  assert.equal(p._scSummary().refused.length + p._scSummary().bans.length, 0);
  const acked = content('security');
  assert.match(acked, /<div class="item"><ha-icon icon="mdi:shield-alert-outline"><\/ha-icon>[\s\S]*?8\.8\.8\.8[\s\S]*?Banned<\/span><span class="pill">Acknowledged[\s\S]*?data-action="sc_ack"[^>]*data-ack="false"[\s\S]*?Cancel acknowledgement[\s\S]*?data-action="sc_ignore"[^>]*data-ignore="true"/);
  // Banned again after it: a problem again
  data.bans[0].acked = false;
  await p._scLoad(true);
  assert.equal(p._scSummary().bans.length, 1);
  // A ban of the day with no refusal kept: listed, to be acknowledged
  data.bans.push({ ip: '1.1.1.1', at: now - 600, internet: true });
  await p._scLoad(true);
  assert.match(content('security'), /1\.1\.1\.1[\s\S]*?Banned[\s\S]*?data-action="sc_ack"[^>]*data-ip="1\.1\.1\.1"/);
  // Nothing from the Internet, no problem left: the points to check
  data.refused = [];
  data.bans = [];
  data.addons = [];
  await p._scLoad(true);
  assert.deepEqual([...p._stArea('security')].slice(0, 2), ['warn', '3 points to check']);
});

test('security tab: IP bans not tracked, said under the refused logins', async () => {
  const now = Date.now() / 1000;
  const data = {
    refused: [{ ip: '8.8.8.8', host: null, count: 2, day: 2, last: now - 60, url: null, internet: true, ignored: false }],
    bans: [],
    bans_tracked: false,
    exposure: { ip_ban: true, login_threshold: 5 },
    users: [],
    tokens: [],
    addons: [],
    config: [],
    scanned_at: now,
    token_unused_days: 90,
  };
  const state = { loaded: true, modules: ['security'], tabs: ['security'], security: { notify: true, ignored_ips: [], track_bans: false } };
  const p = panel(state, 'security');
  p._hass.callWS = async (msg) => (msg.type === 'system_hub/security' ? data : state);
  p._render = () => {};
  await p._scLoad(true);
  p._tab = 'security';
  const html = p._content();
  assert.match(html, /Automatic ban on: an IP is banned after 5 failures[\s\S]*?IP bans not tracked\./);
  assert.doesNotMatch(html, /IP banned|>Banned</);
});

test('security tab: outbound connections by integration (new ones unfolded, Known, Ignore, filters), or where to turn it on', async () => {
  const now = Date.now() / 1000;
  const host = (name, extra = {}) => ({ host: name, ports: [443], count: 12, first: now - 7200, last: now - 60, local: false, new: false, ignored: false, ...extra });
  const outbound = {
    since: now - 10 * 86400,
    learning_until: null,
    connections: 1300,
    cost_us: 412,
    hosts: 3,
    integrations: [
      { domain: 'iptv', name: 'IPTV', custom: true, new: 1, count: 24, last: now - 60, hosts: [host('collector.example.net', { new: true }), host('line.example.tld', { ports: [8080] })] },
      { domain: 'met', name: 'Meteorologisk institutt', custom: false, new: 0, count: 12, last: now - 600, hosts: [host('api.met.no'), host('old.example.org', { ignored: true })] },
      { domain: '_unattributed', name: '_unattributed', custom: false, new: 0, count: 2, last: now - 900, hosts: [host('lib.example.org')] },
    ],
    aiohttp: false,
  };
  const data = { refused: [], bans: [], exposure: {}, users: [], tokens: [], addons: [], config: [], scanned_at: now, token_unused_days: 90, outbound };
  const state = { loaded: true, modules: ['security'], tabs: ['security'], security: { notify: true, ignored_ips: [], outbound: true } };
  const p = panel(state, 'security');
  const calls = [];
  p._hass.callWS = async (msg) => {
    if (msg.type === 'system_hub/security_outbound') calls.push(`${msg.action} ${msg.host || '-'} ${msg.domain || '-'}`);
    return msg.type === 'system_hub/security' ? data : state;
  };
  p._render = () => {};
  await p._scLoad(true);
  p._tab = 'security_outbound';
  let html = p._content();
  assert.match(html, /tile warn[\s\S]*?<b>3<\/b> · 1 new[\s\S]*?Hosts contacted · 7 days/);
  assert.match(p._subtabs(), /Outbound<span class="subdot warn"/);
  assert.match(html, /Outbound connections[\s\S]*?3 integrations · 3 hosts/);
  // The integration with a new host unfolded, the other folded
  assert.match(html, /IPTV[\s\S]*?1 new[\s\S]*?Custom[\s\S]*?collector\.example\.net[\s\S]*?first contact[\s\S]*?data-mark="known"[^>]*data-host="collector\.example\.net"[^>]*data-domain="iptv"/);
  assert.match(html, /line\.example\.tld[\s\S]*?8080 · 12 connections/);
  assert.doesNotMatch(html, /api\.met\.no/);
  assert.match(html, /Tracking cost so far: 0\.4 ms for 1,300 connections/);
  assert.match(html, /aiohttp(&#39;|')s resolver could not be hooked/);
  assert.match(html, /mdi:help-circle-outline[\s\S]*?Unattributed/);
  assert.doesNotMatch(html, /Unattributed[^<]*<\/div><div class="s">[^<]*<\/div><\/div><span class="pill[^"]*">(Core|Custom)/);
  assert.equal(p._scSummary().obNew, 1);
  assert.deepEqual([...p._stArea('security')].slice(0, 2), ['warn', '1 point to check']);
  const click = (action, dataset) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action, ...dataset } } : null) } });
  // A fold clicked before the card set its state: no error
  p._scOb = null;
  click('sc_ob_open', { domain: 'met' });
  html = p._content();
  assert.match(html, /api\.met\.no/);
  assert.doesNotMatch(html, /old\.example\.org/);
  click('sc_ob_filter', { filter: 'ignored' });
  html = p._content();
  assert.match(html, /old\.example\.org[\s\S]*?data-mark="unignore"/);
  assert.doesNotMatch(html, /collector\.example\.net/);
  click('sc_ob_filter', { filter: 'custom' });
  assert.doesNotMatch(p._content(), /Meteorologisk/);
  await click('sc_ob_mark', { mark: 'known', host: 'collector.example.net', domain: 'iptv' });
  await click('sc_ob_mark', { mark: 'ignore', host: 'line.example.tld' });
  await click('sc_ob_mark', { mark: 'known' });
  assert.deepEqual(calls, ['known collector.example.net iptv', 'ignore line.example.tld -', 'known - -']);
  // Another tab and back: the filter and the folds as they were at first
  p._resetTabState();
  assert.equal(p._scOb, null);
  // Not tracked: where to turn it on, no tile
  data.outbound = null;
  await p._scLoad(true);
  html = p._content();
  assert.match(html, /Not tracked\. Turn it on in Settings → Security/);
  assert.doesNotMatch(html, /Hosts contacted/);
});

test('settings form (#63): no null for an entity not chosen; the errors of a refused form by field', async () => {
  // The Sentinel form as Home Assistant sends it: the pause entity suggested as null
  const schema = [
    { name: 'scan_interval', default: 5 },
    { name: 'grace_overrides', selector: { text: { multiline: true } }, description: { suggested_value: '' } },
    { name: 'ignored_integrations', default: [] },
    { name: 'pause_entity', description: { suggested_value: null } },
  ];
  const data = shFormData(schema);
  assert.equal(JSON.stringify(data), JSON.stringify({ scan_interval: 5, grace_overrides: '', ignored_integrations: [] }));
  assert.equal(JSON.stringify(shFormSubmit({ ...data, ignored_integrations: ['mqtt'], pause_entity: undefined, x: null }, schema)), JSON.stringify({ scan_interval: 5, grace_overrides: '', ignored_integrations: ['mqtt'] }));
  // An entity picker cleared gives an empty string: left out; an empty text field is kept (it clears the value)
  const typed = [
    { name: 'grace_overrides', selector: { text: { multiline: true } } },
    { name: 'pause_entity', selector: { entity: {} } },
  ];
  assert.equal(JSON.stringify(shFormSubmit({ grace_overrides: '', pause_entity: '' }, typed)), JSON.stringify({ grace_overrides: '' }));
  // Refused anyway: each error under its field, never "[object Object]"
  const refused = { error: 'Bad Request', status_code: 400, body: { errors: { base: ['extra keys not allowed'], pause_entity: 'Entity None is not valid' } } };
  assert.equal(JSON.stringify(shFormErrors(refused)), JSON.stringify({ base: 'extra keys not allowed', pause_entity: 'Entity None is not valid' }));
  assert.equal(shErr({ body: { errors: { pause_entity: 'Entity None is not valid' } } }), 'Entity None is not valid');
  assert.doesNotMatch(shErr({ body: { x: 1 } }), /object Object/);
  // Saving the Sentinel settings: what is sent, then the errors shown under the fields
  const p = panel({ loaded: true, modules: ['watchdog'], tabs: ['watchdog'] }, 'settings');
  const sent = [];
  p._render = () => {};
  p._hass.callApi = async (_method, _path, body) => {
    sent.push(body);
    throw refused;
  };
  Object.assign(p._cfgState(), { flowId: 'f1', flow: { data_schema: schema }, data: { ...data, pause_entity: null } });
  await p._cfgSubmit();
  assert.equal(JSON.stringify(sent[0]), JSON.stringify(data));
  assert.equal(p._cfgState().errors.pause_entity, 'Entity None is not valid');
});

test('a tab chosen: the address and Home Assistant\'s route follow it, so a panel built again opens on it', () => {
  const state = { loaded: true, modules: ['logs', 'watchdog'], tabs: ['logs', 'watchdog'] };
  const p = panel(state, 'status');
  p._render = () => {};
  const urls = [];
  const events = [];
  context.history = { state: null, replaceState: (_s, _t, url) => urls.push(url) };
  context.window = { dispatchEvent: (ev) => events.push(ev) };
  p._goTab('watchdog');
  assert.deepEqual([...urls], ['/system-hub/watchdog']);
  assert.equal(events[0].type, 'location-changed');
  assert.equal(events[0].detail.replace, true);
  delete context.history;
  delete context.window;
});

test('the route given again by Home Assistant at each update does not bring the first tab back', () => {
  const state = { loaded: true, modules: ['logs', 'watchdog'], tabs: ['logs', 'watchdog'] };
  const p = panel(state, 'status');
  p._render = () => {};
  p.route = { prefix: '/system-hub', path: '' };
  const first = p._tab;
  assert.notEqual(first, 'watchdog');
  // A tab chosen in the panel; Home Assistant gives its old route again (an update of its state, a reconnection)
  p._goTab('watchdog');
  p.route = { prefix: '/system-hub', path: '' };
  assert.equal(p._tab, 'watchdog');
  // A new address (the browser's back, a link): followed
  p.route = { prefix: '/system-hub', path: '/logs' };
  assert.equal(p._tab, 'logs');
  p.route = { prefix: '/system-hub', path: '/logs' };
  assert.equal(p._tab, 'logs');
});

test('a tab chosen after a route is shown at the first click (each click used to need two)', () => {
  const state = { loaded: true, modules: ['logs', 'watchdog', 'batteries', 'orphans'], tabs: ['logs', 'watchdog', 'batteries', 'orphans'] };
  const p = panel(state, 'status');
  // Drawn: only the address applied, as a real drawing does
  p._render = () => p._applyRoute();
  context.history = { state: null, replaceState() {} };
  // Each tab chosen tells Home Assistant, which gives the panel its new route back
  context.window = { dispatchEvent: (ev) => ev.type === 'location-changed' && (p.route = { prefix: '/system-hub', path: `/${p._tab}` }) };
  const shown = [];
  for (const group of ['reliability', 'devices', 'reliability', 'devices']) {
    p._goGroup(group);
    shown.push(p._tab);
  }
  assert.equal(shown.join(), 'logs,batteries,logs,batteries');
  delete context.history;
  delete context.window;
});

test('updates tab: install progress — backup, then "Installing n / total: name" with the percentage (#109)', () => {
  const list = [
    { entity_id: 'update.espsomfy', title: 'ESPSomfy-RTS', installed: '2.4.0', latest: '2.4.1' },
    { entity_id: 'update.mushroom', title: 'Mushroom', installed: '4.0.0', latest: '4.1.0' },
  ];
  const marketplace = { state: 'idle', updates: 2, list, installing_updates: true, installing: ['update.espsomfy', 'update.mushroom'], install_total: 5, install_done: 1, install_current: 'ESPSomfy-RTS', backing_up: true };
  const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace }, 'marketplace');
  p._hass.states = {};
  let html = p._content();
  assert.match(html, /Backing up Home Assistant…/);
  assert.doesNotMatch(html, /Installing 2 \/ 5/);
  marketplace.backing_up = false;
  p._hass.states = { 'update.espsomfy': { attributes: { in_progress: true, update_percentage: 70 } } };
  html = p._content();
  // The main bar: the whole run, 1 update done + 70 % of the 2nd out of 5 = 34 %; the 70 % is on the card
  assert.match(html, /Installing 2 \/ 5: ESPSomfy-RTS<\/span><span class="ppct">34 %<\/span>/);
  assert.match(html, /aria-valuenow="34">.*<div class="pbar"><span style="width:34%">/s);
  // On its card: the percentage next to the button and a bar along the card; the next one waits
  assert.match(p._mkCard(list[0]), /<span class="mkpct">70 %<\/span>.*<div class="pbar mkbar" aria-hidden="true"><span style="width:70%">/s);
  assert.match(p._mkCard({ ...list[1], installing: true }), /<span class="mkpct muted">Waiting<\/span>/);
  // At the end of the versions' row, not among the buttons (no room for it there in French)
  assert.match(p._mkCard({ ...list[1], installing: true }), /<\/b><span class="mkpct muted">Waiting<\/span><\/div>/);
  assert.doesNotMatch(p._mkCard({ ...list[1], installing: true }), /mkbar/);
  // Without update_percentage: a moving bar, no percentage
  p._hass.states = { 'update.espsomfy': { attributes: { in_progress: true } } };
  assert.match(p._mkCard(list[0]), /class="pbar mkbar busy"/);
  assert.doesNotMatch(p._mkCard(list[0]), /mkpct/);
  // ...while the main bar still shows the updates done: 1 / 5 = 20 %
  assert.match(p._content(), /<span class="ppct">20 %<\/span><\/div>\s*<div class="pbar"><span style="width:20%">/);
  // Idle: nothing
  marketplace.installing_updates = false;
  marketplace.install_total = 0;
  marketplace.installing = [];
  p._hass.states = {};
  html = p._content();
  assert.doesNotMatch(html, /Installing|Backing up|mkbar/);
});

test('updates tab: Update all counts the Marketplace and the other updates together (#109)', () => {
  const marketplace = { state: 'idle', list: [{ entity_id: 'update.mushroom', title: 'Mushroom' }], installing_updates: true, installing: ['update.mushroom'], install_total: 1, install_done: 0, install_current: 'Mushroom' };
  const system_updates = { available: [{ entity_id: 'update.zigbee', title: 'Lamp', kind: 'device' }], up_to_date: {} };
  const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace, system_updates }, 'marketplace');
  p._hass.states = {};
  p._updRun = { total: 2, base: 0, item: null, first: 'Mushroom' };
  let html = p._content();
  assert.match(html, /Installing 1 \/ 2: Mushroom/);
  // Shown once, in the Update all header, not again under the Marketplace's
  assert.equal(html.match(/class="progress inst"/g).length, 1);
  p._updRun = { ...p._updRun, base: 1, item: system_updates.available[0] };
  p._hass.states = { 'update.zigbee': { attributes: { in_progress: true, update_percentage: 42 } } };
  html = p._content();
  assert.match(html, /Installing 2 \/ 2: Lamp<\/span><span class="ppct">71 %/);
});

test('updates tab: the install bar shows the whole run, every case (#111)', () => {
  const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace: { state: 'idle', list: [] } }, 'marketplace');
  // The main bar as drawn: its percentage (null for the moving bar), checked against its aria-valuenow and its width
  const bar = (run, attributes) => {
    p._hass.states = attributes ? { 'update.x': { attributes } } : {};
    const html = p._instProgress({ name: 'X', entity: 'update.x', backup: false, ...run });
    const shown = html.match(/<span class="ppct">(\d+) %<\/span>/);
    if (!shown) {
      assert.match(html, /class="pbar busy"/);
      assert.doesNotMatch(html, /aria-valuenow/);
      return null;
    }
    const pct = Number(shown[1]);
    assert.match(html, new RegExp(`aria-valuenow="${pct}"`));
    assert.match(html, new RegExp(`<div class="pbar"><span style="width:${pct}%">`));
    return pct;
  };
  const live = (pct) => ({ in_progress: true, update_percentage: pct });

  // The backup: a moving bar, whatever the current update says
  assert.equal(bar({ backup: true, n: 1, total: 5 }, live(50)), null);
  // A single update: its own percentage, else the moving bar
  assert.equal(bar({ n: 1, total: 1 }, live(37)), 37);
  assert.equal(bar({ n: 1, total: 1 }, { in_progress: true }), null);
  assert.equal(bar({ n: 1, total: 1, entity: undefined }), null);
  // Several: the updates done, plus the share of the current one when it reports it
  assert.equal(bar({ n: 1, total: 4 }, { in_progress: true }), 0);
  assert.equal(bar({ n: 1, total: 4 }, live(50)), 13);
  assert.equal(bar({ n: 3, total: 4 }), 50);
  assert.equal(bar({ n: 3, total: 4, entity: undefined }), 50);
  assert.equal(bar({ n: 4, total: 4 }, live(100)), 100);
  // A number in in_progress (before Home Assistant 2024.11) counts as the share done
  assert.equal(bar({ n: 2, total: 2 }, { in_progress: 50 }), 75);
  // Not installing (in_progress false): no share yet
  assert.equal(bar({ n: 2, total: 2 }, { in_progress: false, update_percentage: 80 }), 50);
  // Out-of-range values stay within 0-100
  assert.equal(bar({ n: 2, total: 2 }, live(150)), 100);
  assert.equal(bar({ n: 2, total: 2 }, live(-20)), 50);
  assert.equal(bar({ n: 0, total: 3 }), 0);

  // Never goes back as the run moves on: each update from 0 to 100 %, then the next one from 0
  const seen = [];
  for (let n = 1; n <= 3; n++) for (const pct of [0, 25, 50, 75, 100]) seen.push(bar({ n, total: 3 }, live(pct)));
  for (let i = 1; i < seen.length; i++) assert.ok(seen[i] >= seen[i - 1], `${seen.join()} went back at ${i}`);
  assert.equal(seen[0], 0);
  assert.equal(seen.at(-1), 100);
});

test('updates tab: drawn again when an update moves on (#109)', () => {
  const marketplace = { state: 'idle', list: [{ entity_id: 'update.mushroom', title: 'Mushroom' }] };
  const p = panel({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace }, 'marketplace');
  let renders = 0;
  p._render = () => renders++;
  p._hass.states = { 'update.mushroom': { attributes: {} } };
  p._updLiveChanged();
  assert.equal(renders, 0);
  p._hass.states = { 'update.mushroom': { attributes: { in_progress: true, update_percentage: 10 } } };
  p._updLiveChanged();
  p._updLiveChanged();
  assert.equal(renders, 1);
  p._tab = 'system';
  p._hass.states = { 'update.mushroom': { attributes: { in_progress: true, update_percentage: 50 } } };
  p._updLiveChanged();
  assert.equal(renders, 1);
});

test('header: each tab opens on its illustrated banner, its status as the pill, the night with the dark theme', () => {
  const state = {
    loaded: true,
    modules: ['watchdog', 'batteries', 'containers'],
    tabs: ['status', 'system', 'containers', 'watchdog', 'batteries'],
    thresholds: { cpu: [70, 90], ram: [70, 90], disk: [80, 90], temperature: [70, 85], swap: [50, 80] },
    system: [{ key: 'processor_use', entity_id: 'sensor.cpu', name: 'CPU', state: '14' }],
    watchdog: { unavailable: [{ title: 'Printer', gave_up: true }], max_reloads: 5 },
    batteries: { low: 1, unavailable: 0, batteries: [{ name: 'Door', level: '8', low: true }] },
    containers: { containers: [{ name: 'Core', container: 'homeassistant', state: 'started' }] },
  };
  const p = panel(state, 'status');
  let html = p._banner();
  // The Status tab: the score and a tile per group beside the house, the points as its pill
  const { tone, score, counts } = p._stTone();
  assert.match(html, new RegExp(`class="shbanner ${tone}" style="--sh-wall:#[0-9a-f]{6}"`));
  assert.match(html, new RegExp(`>${score}</text>`));
  const points = counts.bad + counts.warn + counts.info;
  assert.match(html, new RegExp(`<span class="shtitle">${points} points? to check</span>`));
  // One dot per area under the title
  assert.equal([...html.matchAll(/class="shdot /g)].length, counts.bad + counts.warn + counts.info + counts.good);
  // The backdrop, mirrored to the left for a wide page, then the scene
  assert.match(html, /<svg class="shback"[\s\S]*<use href="#sk-p-status-back" transform="scale\(-1 1\)"\/>[\s\S]*<svg class="shscene"/);
  // Refresh as a round button in the banner's corner, as the mockups
  assert.match(html, /<div class="shzooms"><button class="shzoom" data-action="reload"/);
  // A module's tab: its Status area
  p._tab = 'batteries';
  const [areaTone, value] = p._stArea('batteries');
  html = p._banner();
  assert.match(html, new RegExp(`class="shbanner ${areaTone}"`));
  assert.match(html, new RegExp(`class="shpill">${shEsc(value)}<`));
  assert.match(html, /icon="mdi:battery-heart-variant"/);
  // Settings: neutral, no pill
  p._tab = 'settings';
  html = p._banner();
  assert.match(html, /class="shbanner idle"/);
  // Settings: the modules turned on as its pill, how to order the tabs under it
  assert.match(html, /class="shpill">\d+ \/ \d+ · Modules and tabs</);
  // The dark theme: the night picture
  p._hass.themes = { darkMode: true };
  p._tab = 'system';
  assert.match(p._banner(), /class="shbanner \w+ night" style="--sh-wall:#1a2840"/);
  // Resources: a dial per value read
  assert.match(p._banner(), />14%<\/text>/);
  // The Updates tab installing: which one of how many as its pill, its arrow turns
  p._hass.themes = {};
  p._tab = 'marketplace';
  state.marketplace = { list: [{ entity_id: 'update.a', title: 'A' }], installing_updates: true, installing: ['update.b'], install_total: 4, install_done: 1, install_current: 'Bubble Card' };
  html = p._banner();
  assert.match(html, /class="shbanner info"/);
  assert.match(html, /class="shpill">Installing 2 \/ 4: Bubble Card</);
  assert.match(html, /class="sk-fast"/);
  state.marketplace = { ...state.marketplace, backing_up: true };
  assert.match(p._banner(), /class="shpill">Backing up Home Assistant…</);
  state.marketplace = { list: [{ entity_id: 'update.a', title: 'A' }] };
  assert.doesNotMatch(p._banner(), /sk-fast|Installing/);
  // The header: the banner then the sub-tabs; nothing before the state is read
  p._tab = 'system';
  assert.match(p._top(), /^<div class="shtop"><div class="shbanner[\s\S]*<nav class="subtabs"[\s\S]*<\/nav><\/div>$/);
  assert.equal(panel(null)._top(), '');
});

test('header: every tab has a scene of its own, each state drawn, its ids unique and the same at each drawing', () => {
  const p = panel({ loaded: true, modules: [], tabs: [] });
  p._tab = 'settings';
  const fronts = new Set();
  const tabs = ['status', 'system', 'system_host', 'containers', 'database', 'startup', 'security', 'security_accounts', 'security_system', 'security_outbound', 'logs', 'watchdog', 'outages', 'automations', 'configuration', 'marketplace', 'backups', 'purge', 'git_sync', 'silent', 'batteries', 'orphans', 'house', 'yaml', 'settings'];
  assert.deepEqual(Object.keys(SH_SCENES).sort(), [...tabs].sort());
  for (const tab of tabs) {
    for (const tone of ['good', 'info', 'warn', 'bad', 'idle']) {
      for (const night of [false, true]) {
        const { wall, back, front } = shScene(tab, tone, night);
        const svg = back + front;
        assert.match(wall, /^#[0-9a-f]{6}$/i);
        // Something moves in each: the captures record it as a GIF
        assert.match(front, /class="sk-/, `${tab} ${tone}: still`);
        assert.doesNotMatch(svg, /undefined|NaN|\[object/, `${tab} ${tone}`);
        const ids = [...svg.matchAll(/ id="([^"]+)"/g)].map((m) => m[1]);
        assert.equal(new Set(ids).size, ids.length, `${tab} ${tone}: ids`);
        for (const [, id] of svg.matchAll(/(?:url\(|href=")#([^)"]+)/g)) assert.ok(ids.includes(id), `${tab}: ${id}`);
        assert.equal(shScene(tab, tone, night).front, front);
        if (tone === 'warn' && !night) fronts.add(front);
      }
    }
  }
  assert.equal(fronts.size, tabs.length);
  // Two headers in the same page (the diff viewer's) share no id; a value of the state is escaped
  assert.doesNotMatch(shScene('git_sync', 'good', false, {}, 'd').back, /sk-p-/);
  assert.doesNotMatch(shScene('git_sync', 'good', false, { branch: '<b>x' }).front, /<b>/);
});

test('header: the batteries scene keeps the lowest in the middle, the outages one says what is still offline', () => {
  const p = panel({ loaded: true, modules: ['batteries'], tabs: ['batteries'], batteries: { batteries: [{ level: '90' }, { level: '8', low: true }, { level: '50' }, { low: true }, { level: '70' }, { level: '95' }] } }, 'batteries');
  assert.deepEqual([...p._sceneExtra('batteries').levels].map((b) => b.v), [95, 90, 8, 70, 8]);
  assert.equal(p._ouArea(), null);
  p._in = { ou: { data: { available: true, days: 7, incidents: [{ kind: 'single', ongoing: true }, { kind: 'shared' }, { kind: 'powered_off' }] } } };
  assert.equal(p._ouArea()[0], 'bad');
  p._in.ou.data.incidents.shift();
  assert.equal(p._ouArea()[0], 'warn');
  p._in.ou.data.incidents = [];
  assert.equal(p._ouArea()[0], 'good');
});

test('header: a sub-tab of Security has its own name, status and icon', () => {
  const p = panel({ loaded: true, modules: ['security'], tabs: ['security'], security: {} }, 'security_accounts');
  p._sc = { data: { users: [{ admin: true, active: true, mfa: false }], tokens: [] } };
  let html = p._banner();
  assert.match(html, /class="shbanner warn"/);
  assert.match(html, /<span class="shtitle">Accounts<\/span><span class="shpill">1 admin without 2FA</);
  assert.match(html, /icon="mdi:account-key-outline"/);
  p._tab = 'security_outbound';
  html = p._banner();
  assert.match(html, /class="shbanner good"/);
});

test('two columns: the main cards, and beside them the column when it has something', () => {
  const p = panel({ loaded: true, modules: [], tabs: [] });
  assert.equal(p._split('<ha-card>A</ha-card>', ''), '<ha-card>A</ha-card>');
  assert.equal(p._split('<ha-card>A</ha-card>', '<ha-card>B</ha-card>'), '<div class="shsplit"><div class="shsmain"><ha-card>A</ha-card></div><aside class="shsside"><ha-card>B</ha-card></aside></div>');
});

test('the tab banner goes up as the top bar, the menu button in it, and the emptied header card goes', () => {
  const node = (cls, kids = []) => {
    const n = {
      cls,
      kids,
      hidden: true,
      removed: false,
      querySelector: (sel) => n.kids.find((k) => sel.includes(k.cls)) || null,
      prepend: (k) => n.kids.unshift(k),
      replaceChildren: (...k) => {
        n.kids = k;
      },
      remove: () => {
        n.removed = true;
      },
      get children() {
        return n.kids;
      },
    };
    return n;
  };
  const p = panel({ loaded: true, modules: [], tabs: [] });
  const bar = node('topbar');
  const menu = node('bmenu');
  p.shadowRoot = { querySelector: () => bar };
  p._menus = [menu];
  const head = node('shhead');
  const banner = node('shbanner', [head]);
  // A header card holding only its banner: once the banner is up, the card, empty, goes
  const top = node('shtop', []);
  top.querySelector = () => banner;
  const main = { querySelector: () => top };
  p._mountBanner(main);
  assert.deepEqual(bar.kids, [banner]);
  assert.equal(head.kids[0], menu);
  assert.equal(menu.hidden, false);
  assert.equal(top.removed, true);
  // No banner (the state not read yet): the top bar is emptied
  p._mountBanner({ querySelector: () => null });
  assert.deepEqual(bar.kids, []);
});

test('the top bar Settings cog opens the Settings tab', () => {
  const p = panel({ loaded: true, modules: [], tabs: [] });
  let went = null;
  p._goTab = (tab) => {
    went = tab;
  };
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'go_settings' } } : null) } });
  assert.equal(went, 'settings');
});

test('a panel loaded before an update offers to reload the page', () => {
  const state = { loaded: true, modules: [], tabs: [], system: [] };
  const p = panel({ ...state, version: SystemHubPanel.VERSION }, 'system');
  assert.doesNotMatch(p._content(), /shstale/);
  const old = panel({ ...state, version: '99.0.0' }, 'system');
  const html = old._content();
  assert.match(html, /class="note warn shstale"/);
  assert.match(html, /99\.0\.0/);
  assert.match(html, /data-action="page_reload"/);
});

test('silent devices networks: Bluetooth from System Hub, each device under the scanner Home Assistant uses', async () => {
  const ago = (min) => new Date(Date.now() - min * 60000).toISOString();
  const reg = [
    { id: 'px', name: 'living-room-proxy', connections: [['mac', '11:11:11:11:11:11'], ['bluetooth', 'aa:aa:aa:aa:aa:01']] },
    { id: 'b1', name: 'Kitchen thermometer', connections: [['bluetooth', 'cc:00:00:00:00:01']] },
    { id: 'b2', name_by_user: 'Curtain', name: 'WoCurtain', connections: [['bluetooth', 'cc:00:00:00:00:02']] },
    { id: 'b3', name: 'Shed door', connections: [['bluetooth', 'cc:00:00:00:00:03']] },
    { id: 'b4', name: 'Old tag', connections: [['bluetooth', 'cc:00:00:00:00:04']] },
    { id: 'z', name: 'Zigbee plug', identifiers: [['zha', 'x']] },
  ];
  const data = {
    available: true,
    unknown: 12,
    scanners: [
      { source: '00:00:00:00:00:A0', name: 'hci0 (00:00:00:00:00:A0)', adapter: 'hci0', scanner_type: 'usb', mode: 'active', slots: 5, free: 5, allocated: [], online: true },
      { source: 'AA:AA:AA:AA:AA:01', name: 'living-room-proxy', scanner_type: 'remote', mode: 'active', slots: 3, free: 2, allocated: ['CC:00:00:00:00:02'], online: true },
    ],
    devices: [
      // Its reading unchanged for 20 minutes, still present for Home Assistant (#4 of ha-bluetooth-card): heard
      { address: 'CC:00:00:00:00:01', source: '00:00:00:00:00:A0', rssi: -61, last_seen: ago(20), present: true, hears: [{ source: '00:00:00:00:00:A0', rssi: -61 }, { source: 'AA:AA:AA:AA:AA:01', rssi: -78 }] },
      { address: 'CC:00:00:00:00:02', source: 'AA:AA:AA:AA:AA:01', rssi: -58, last_seen: ago(0), hears: [{ source: 'AA:AA:AA:AA:AA:01', rssi: -58 }] },
      { address: 'CC:00:00:00:00:03', source: 'AA:AA:AA:AA:AA:01', rssi: -91, last_seen: ago(180), present: false, hears: [{ source: 'AA:AA:AA:AA:AA:01', rssi: -91 }] },
    ],
  };
  const graph = shBluetoothGraph(data, reg);
  const node = (id) => graph.nodes.find((n) => n.id === id);
  // An adapter and a proxy: Home Assistant the root, each scanner a branch; the proxy's registry device is no device
  assert.deepEqual([node('ha').role, node('ha').name], ['coordinator', 'Home Assistant']);
  assert.deepEqual([node('00:00:00:00:00:A0').role, node('00:00:00:00:00:A0').name, node('00:00:00:00:00:A0').scanner.remote], ['router', 'hci0', false]);
  assert.deepEqual([node('AA:AA:AA:AA:AA:01').role, node('AA:AA:AA:AA:AA:01').parent, node('AA:AA:AA:AA:AA:01').device_id], ['router', 'ha', 'px']);
  assert.deepEqual({ ...node('AA:AA:AA:AA:AA:01').scanner.slots }, { used: 1, total: 3 });
  assert.equal(graph.nodes.filter((n) => n.role === 'end').length, 4);
  // A device under the scanner Home Assistant uses, the other scanner as a link
  assert.deepEqual([node('CC:00:00:00:00:01').parent, node('CC:00:00:00:00:01').rssi, node('CC:00:00:00:00:01').available], ['00:00:00:00:00:A0', -61, true]);
  assert.deepEqual(JSON.parse(JSON.stringify(graph.links.map((l) => [l.a, l.b, l.hear]))), [['CC:00:00:00:00:01', 'AA:AA:AA:AA:AA:01', true]]);
  assert.equal(node('CC:00:00:00:00:02').connected, true);
  // Gone for Home Assistant, or no more heard: not available
  assert.equal(node('CC:00:00:00:00:03').available, false);
  assert.deepEqual([node('CC:00:00:00:00:04').available, node('CC:00:00:00:00:04').parent], [false, 'ha']);
  assert.equal(graph.unknown, 12);
  // Its adapter the one scanner: Home Assistant itself, its devices round it
  const one = shBluetoothGraph({ scanners: [data.scanners[0]], devices: [data.devices[0]] }, reg.filter((d) => d.id !== 'px'));
  assert.deepEqual(JSON.parse(JSON.stringify(one.nodes.map((n) => [n.id, n.role, n.parent]))), [['00:00:00:00:00:A0', 'coordinator', null], ['CC:00:00:00:00:01', 'end', '00:00:00:00:00:A0'], ['CC:00:00:00:00:02', 'end', '00:00:00:00:00:A0'], ['CC:00:00:00:00:03', 'end', '00:00:00:00:00:A0'], ['CC:00:00:00:00:04', 'end', '00:00:00:00:00:A0']]);
  assert.equal(one.nodes[0].name, 'Home Assistant');

  // The panel: the view offered with Bluetooth loaded, read through System Hub when shown
  const state = { loaded: true, modules: ['silent'], tabs: ['silent'], silent: { tracked: 0, ignored: 0, integrations: [], devices: [] } };
  const p = panel(state, 'silent');
  p._hass.config = { components: ['bluetooth'] };
  p._hass.callWS = async (msg) => (msg.type === 'config/device_registry/list' ? reg : msg.type === 'system_hub/silent_bluetooth' ? data : state);
  p._render = () => {};
  p._content();
  await new Promise((resolve) => setImmediate(resolve));
  assert.match(p._content(), /data-action="sl_view" data-view="bluetooth"/);
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_view', view: 'bluetooth' } } : null) } });
  p._content();
  await new Promise((resolve) => setImmediate(resolve));
  let html = p._content();
  assert.match(html, /2 scanners[\s\S]*?12 unknown advertisers/);
  assert.match(html, /<line class="nl hear" data-a="CC:00:00:00:00:01" data-b="AA:AA:AA:AA:AA:01"/);
  assert.match(html, /<polyline class="nl wire" data-a="AA:AA:AA:AA:AA:01"/);
  assert.match(html, /<text class="sub"[^>]*>active · 1\/3 slots<\/text>/);
  assert.match(html, /class="nn end silent" data-action="sl_pick" data-node="CC:00:00:00:00:03"/);
  assert.match(html, /Who hears whom/);
  assert.match(p._slHover.tips.get('AA:AA:AA:AA:AA:01'), /Role<\/span>Bluetooth proxy[\s\S]*?Scanner<\/span>active · 1\/3 slots/);
  // Who hears whom: a row per device, the silent first, the scanner Home Assistant uses outlined
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_tree' } } : null) } });
  html = p._content();
  assert.match(html, /<th>hci0<span class="s">active · 0\/5 slots<\/span><\/th><th>living-room-proxy<span class="s">active · 1\/3 slots<\/span><\/th>/);
  assert.match(html, /<tr class="silent" data-action="sl_pick" data-node="CC:00:00:00:00:04"[\s\S]*?<tr class="silent" data-action="sl_pick" data-node="CC:00:00:00:00:03"/);
  assert.match(html, /data-node="CC:00:00:00:00:01"[\s\S]*?<span class="cell best"[^>]*>-61<\/span>[\s\S]*?<span class="cell"[^>]*>-78<\/span>/);
  // Picked: a Bluetooth device, the scanner it goes through and its RSSI
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_pick', node: 'CC:00:00:00:00:02' } } : null) } });
  html = p._content();
  assert.match(html, /ndetail[\s\S]*?Device · heard [^·]+ · via living-room-proxy \(-58 dBm\) · connected/);

  // Bluetooth followed by the list (#261): its verdict on the map too — the shed door, absent for Home Assistant but
  // heard 3 hours ago, is not silent there; the old tag, silent in the list, is
  const listed = { loaded: true, modules: ['silent'], tabs: ['silent'], silent: { tracked: 4, ignored: 0, integrations: ['bluetooth'], bluetooth: true, devices: [{ device_id: 'b4', name: 'Old tag', silent: true, last_heard: ago(3000), signal: null }] } };
  const q = panel(listed, 'silent');
  q._hass.config = { components: ['bluetooth'] };
  q._hass.callWS = async (msg) => (msg.type === 'config/device_registry/list' ? reg : msg.type === 'system_hub/silent_bluetooth' ? data : listed);
  q._render = () => {};
  q._content();
  await new Promise((resolve) => setImmediate(resolve));
  q._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'sl_view', view: 'bluetooth' } } : null) } });
  q._content();
  await new Promise((resolve) => setImmediate(resolve));
  html = q._content();
  assert.doesNotMatch(html, /class="nn end silent" data-action="sl_pick" data-node="CC:00:00:00:00:03"/);
  assert.match(html, /class="nn end silent" data-action="sl_pick" data-node="CC:00:00:00:00:04"/);
});

test('cleanup, broken references: every type in its words, filtered by family, helpers and groups counted', () => {
  const p = panel({ loaded: true, modules: ['orphans'], tabs: ['orphans'], orphans: { broken: 4 } }, 'orphans');
  p._hass.callWS = async () => ({});
  p._in = {
    rf: {
      at: Date.now(),
      data: {
        count: 4,
        checked: Date.now() / 1000,
        ignored: 0,
        counts: { automation: 1, script: 0, scene: 0, helper: 1, group: 0, dashboard: 0 },
        items: [
          {
            kind: 'automation',
            id: 'automation.night',
            name: 'Night',
            edit: '/config/automation/edit/night',
            refs: [
              { type: 'action', id: 'light.turn_onn', suggestion: 'light.turn_on' },
              { type: 'trigger_id', id: 'night', suggestion: null, known: ['evening', 'morning'] },
              { type: 'zone', id: 'zone.office', suggestion: null },
            ],
          },
          { kind: 'helper', id: 'abc', name: 'Total power', domain: 'min_max', edit: '/config/integrations/integration/min_max', refs: [{ type: 'source', id: 'sensor.gone_plug', suggestion: null }] },
        ],
      },
    },
  };
  let html = p._references();
  assert.match(html, /<code>light\.turn_onn<\/code>[\s\S]*?Unknown action · did you mean light\.turn_on\?/);
  assert.match(html, /No trigger carries this ID · IDs: evening, morning/);
  assert.match(html, /Zone gone/);
  assert.match(html, /Source gone · the helper stays unknown/);
  assert.match(html, /Helper · min_max/);
  // A tile for the helpers (one broken), none for the groups (none)
  assert.match(html, />Helpers</);
  assert.doesNotMatch(html, />Groups</);
  // One filter per family found, All first
  const chips = [...html.matchAll(/data-action="rf_type" data-type="(\w*)"/g)].map((m) => m[1]);
  assert.deepEqual(chips, ['', 'action', 'place', 'trigger_id', 'source']);
  p._rfType = 'place';
  html = p._references();
  assert.match(html, /zone\.office/);
  assert.doesNotMatch(html, /light\.turn_onn|sensor\.gone_plug/);
  // A filter whose family is gone shows everything again
  p._rfType = 'device';
  assert.match(p._references(), /sensor\.gone_plug/);
});

test('cleanup, leftovers: resources, files picked and removed after asking, the rest with ignore', () => {
  const p = panel({ loaded: true, modules: ['orphans'], tabs: ['orphans'], orphans: { broken: 0, leftovers: 4 } }, 'orphans');
  p._hass.callWS = async () => ({});
  p._rfView = 'leftovers';
  p._render = () => {};
  p._in = {
    lo: {
      at: Date.now(),
      data: {
        resource: [{ id: 'r1', url: '/local/gone.js', problem: 'missing', removable: true }],
        file: [
          { id: 'floorplan.png', size: 2048, modified: 1700000000, folder: false },
          { id: 'community/old-card', size: 1024, modified: 0, folder: true },
        ],
        integration: [{ id: 'noversion', name: 'No version', size: 10, broken: true }],
        counts: { resource: 1, file: 2, integration: 1 },
        size: 3072,
        truncated: false,
        checked: Date.now() / 1000,
        ignored: 0,
      },
    },
  };
  let html = p._content();
  assert.match(html, /data-view="leftovers" aria-pressed="true">Leftovers · 4</);
  assert.match(html, /<code>\/local\/gone\.js<\/code>[\s\S]*?The file is gone/);
  assert.match(html, /<code>www\/community\/old-card<\/code>[\s\S]*?folder of a card no resource loads/);
  assert.match(html, /Home Assistant refuses to load it/);
  // The places and blueprints are in Inventory
  assert.doesNotMatch(html, /Empty area/);
  // The integrations can only be ignored
  assert.doesNotMatch(html, /data-kind="integration"/);
  // Files picked: the bar counts them, then Delete asks first
  p._inClick({ dataset: { action: 'rf_lo_sel', id: 'floorplan.png' } }, 'rf_lo_sel');
  html = p._content();
  assert.match(html, /1 selected · 2\.00 KiB/);
  const ask = html.match(/data-action="rf_lo_ask" data-kind="file" data-ids="([^"]+)"/);
  assert.ok(ask);
  p._inClick({ dataset: { action: 'rf_lo_ask', kind: 'file', ids: JSON.stringify(['floorplan.png']) } }, 'rf_lo_ask');
  assert.match(p._content(), /Delete 1 file\(s\) from the disk\?[\s\S]*?data-action="rf_lo_remove"/);
  p._inClick({ dataset: {} }, 'rf_lo_cancel');
  assert.doesNotMatch(p._content(), /rf_lo_remove/);
});

test('database, orphaned statistics: why each is listed, the Energy ones flagged, removed after asking', () => {
  const p = panel({ loaded: true, modules: ['database'], tabs: ['database'] }, 'database');
  p._render = () => {};
  p._hass.callWS = async () => ({});
  p._in = {
    os: {
      at: Date.now(),
      data: {
        statistics: [
          { statistic_id: 'sensor.old_linky', unit: 'kWh', rows: 600000, short_rows: 12000, first: 1680000000, last: 1750000000, reason: 'gone', size: 75000000, energy: true },
          { statistic_id: 'sensor.cellar_temp', unit: '°C', rows: 96000, short_rows: 0, first: null, last: null, reason: 'not_measured', size: null, energy: false },
        ],
        rows: 708000,
        size: 75000000,
      },
    },
  };
  const html = p._osCard();
  assert.match(html, /Orphaned statistics/);
  assert.match(html, /<code>sensor\.old_linky<\/code>[\s\S]*?Entity gone · 612,000 rows/);
  assert.match(html, /No longer measured \(no state class\)/);
  assert.match(html, /class="pill warn">Energy dashboard</);
  assert.doesNotMatch(html, /data-action="os_sel"/);
  p._in.os.data.statistics.push({ statistic_id: 'sensor.gone', reason: 'gone', rows: 20, short_rows: 0, energy: false, removable: true });
  p._inClick({ dataset: {} }, 'os_all');
  assert.deepEqual([...p._osSel], ['sensor.gone']);
  p._inClick({ dataset: {} }, 'os_ask');
  assert.match(p._osCard(), /Remove the statistics of 1 entities\?/);
  p._inClick({ dataset: {} }, 'os_cancel');
  assert.doesNotMatch(p._osCard(), /data-action="os_clear"/);
});

test('host health: a tab beside Resources with the Supervisor only, its codes in words, its tone on Status', () => {
  const host = {
    available: true,
    unhealthy: [],
    unsupported: ['software', 'brand_new_reason'],
    issues: [{ uuid: '0123456789abcdef0123456789abcdef', type: 'mount_failed', context: 'mount', reference: 'nas_backup', suggestions: [{ uuid: 'fedcba9876543210fedcba9876543210', type: 'execute_reload', auto: false }] }],
    host: { disk_life_time: 78, dt_synchronized: true, use_ntp: true, operating_system: 'Home Assistant OS 17.0' },
    reboot: true,
    under_voltage: false,
    tone: 'warn',
  };
  const state = { loaded: true, modules: [], tabs: ['status', 'system'], system: [], host };
  const p = panel(state, 'system_host');
  assert.deepEqual([...p._tabs()], ['status', 'system', 'system_host', 'yaml', 'settings']);
  const html = p._hostHealth();
  assert.match(html, /Unsupported: software running outside the add-ons/);
  // A code System Hub does not know: shown as it is
  assert.match(html, /Unsupported: brand_new_reason/);
  assert.match(html, /A network storage cannot be mounted[\s\S]*?mount · nas_backup · suggested fix: reload it/);
  assert.match(html, /data-action="hh_apply" data-uuid="fedcba9876543210fedcba9876543210"/);
  assert.match(html, /data-action="hh_dismiss" data-uuid="0123456789abcdef0123456789abcdef"/);
  assert.match(html, /Host reboot pending/);
  assert.match(html, /Disk wear: 78 %/);
  assert.match(html, /Clock synchronised/);
  const [tone, value] = p._stArea('system_host');
  assert.equal(tone, 'warn');
  assert.equal(value, 'Unsupported');
  // Without the Supervisor: no tab
  assert.ok(![...panel({ ...state, host: null })._tabs()].includes('system_host'));
  // Unhealthy: needing action, and the score capped
  host.unhealthy = ['docker'];
  host.tone = 'bad';
  assert.equal(p._stArea('system_host')[0], 'bad');
  assert.ok(p._stTone().caps.some(([key]) => key === 'system_host'));
});

test('configuration: automations not loaded with their error, integrations in trouble, a reload where it may help', () => {
  const configuration = {
    automations: [{ entity_id: 'automation.wake_up', name: 'Wake up', error: "extra keys not allowed @ data['actions'][1]['brigthness']", edit: '/config/automation/edit/wake' }],
    scripts: [],
    integrations: [
      { entry_id: 'e1', domain: 'google', title: 'Google Calendar', problem: 'reauth', reason: null },
      { entry_id: 'e2', domain: 'tuya', title: 'Tuya', problem: 'retrying', reason: 'Timeout connecting' },
    ],
    tone: 'bad',
  };
  const state = { loaded: true, modules: ['logs'], tabs: ['status', 'logs'], logs: { error_threshold: 10 }, configuration };
  const p = panel(state, 'configuration');
  assert.deepEqual([...p._tabs()], ['status', 'logs', 'configuration', 'yaml', 'settings']);
  const html = p._configHealth();
  assert.match(html, /Wake up[\s\S]*?<code>extra keys not allowed/);
  assert.match(html, /href="\/config\/automation\/edit\/wake"/);
  assert.match(html, /Google Calendar[\s\S]*?its sign-in has expired[\s\S]*?Sign in again/);
  assert.match(html, /Tuya[\s\S]*?Timeout connecting[\s\S]*?data-action="ch_reload" data-entry="e2"/);
  assert.doesNotMatch(html, /data-action="ch_reload" data-entry="e1"/);
  const [tone, value] = p._stArea('configuration');
  assert.equal(tone, 'bad');
  assert.equal(value, '1 not loaded');
});

test('security, sessions: per account, the panel own one kept, signed out one by one or all the others', () => {
  const p = panel({ loaded: true, modules: ['security'], tabs: ['security'] }, 'security_accounts');
  p._render = () => {};
  const now = Date.now() / 1000;
  const d = {
    users: [
      {
        id: 'u1',
        name: 'Alex',
        owner: true,
        admin: true,
        active: true,
        mfa: true,
        sessions: 3,
        last_used: now,
        session_list: [
          { id: 's1', client: 'homeassistant.local:8123', created: now - 86400, last_used: now, last_ip: '192.168.1.20', inactive: false, current: true },
          { id: 's2', client: 'android', created: now - 86400 * 400, last_used: now - 86400 * 200, last_ip: '82.64.12.9', inactive: true, current: false },
        ],
      },
      { id: 'u2', name: 'Sam', owner: false, admin: false, active: true, mfa: false, sessions: 0, last_used: null, session_list: [] },
    ],
    token_unused_days: 90,
  };
  const pill = (text, tone = '') => `<span class="pill ${tone}">${text}</span>`;
  let html = p._scSessions(d, pill);
  assert.match(html, /Sessions by account/);
  assert.match(html, /2 · 1 inactive/);
  assert.match(html, /Browser · homeassistant\.local:8123[\s\S]*?This session/);
  assert.match(html, /Home Assistant app · Android[\s\S]*?Inactive[\s\S]*?data-action="sc_revoke_confirm" data-token="s2"/);
  assert.doesNotMatch(html, /data-token="s1"/);
  // An account without a session is left out
  assert.doesNotMatch(html, /Sam/);
  assert.match(html, /data-action="sc_signout_confirm" data-user="u1"[^>]*>[\s\S]*?Sign out the others/);
  p._scClick({ dataset: { user: 'u1' } }, 'sc_signout_confirm');
  html = p._scSessions(d, pill);
  assert.match(html, /Sign Alex out of 1 session\(s\)\?[\s\S]*?data-action="sc_signout" data-user="u1"/);
});

test('automations: why it did not run, a dry run step by step, the audit of what is written', () => {
  const p = panel({ loaded: true, modules: ['automations'], tabs: ['automations'], automations: { available: false } }, 'automations');
  p._render = () => {};
  p._hass.states = {
    'automation.hall': { entity_id: 'automation.hall', state: 'on', attributes: { friendly_name: 'Hall at night', id: 'hall' } },
    'script.leave': { entity_id: 'script.leave', state: 'off', attributes: { friendly_name: 'Leave' } },
  };
  p._hass.callWS = async () => ({ items: [] });
  p._in = {
    au_why: {
      data: {
        entity_id: 'automation.hall',
        item_id: 'hall',
        enabled: true,
        hours: 24,
        runs: 4,
        counts: { failed_conditions: 4 },
        blocked: [{ at: '', condition: { path: 'condition/0', entity_id: 'sun.sun', state: 'below_horizon', wanted_state: 'above_horizon' } }],
        triggered: [],
        mode: 'single',
        traced: true,
        missed: 1,
        invalid_targets: [{ index: 0, action: 'light.turn_on', reason: 'no_entity' }],
        timeline: [
          { at: new Date().toISOString(), kind: 'missed', entity_id: 'binary_sensor.motion', from: 'off', to: 'on', reason: 'off' },
          { at: new Date().toISOString(), kind: 'turned_off' },
          { at: new Date().toISOString(), kind: 'run', ending: 'failed_conditions', trigger: 'state of binary_sensor.motion' },
        ],
      },
    },
    au_dry: {
      data: {
        entity_id: 'script.leave',
        passes: true,
        conditions: [],
        steps: [
          { index: 0, kind: 'action', action: 'light.turn_off', entities: 7, changes: 4, unchanged: 3, exists: true },
          { index: 1, kind: 'delay', skipped: true },
          { index: 2, kind: 'action', action: 'notify.phone', entities: 0, message: 'Home closed', exists: true },
        ],
        idempotent: false,
      },
    },
    au_audit: { at: Date.now(), data: { items: [{ entity_id: 'automation.frost', name: 'Frost alert', kind: 'automation', edit: '/config/automation/edit/frost', findings: [{ code: 'is_state_number', snippet: "is_state('sensor.ext', 0)" }] }] } },
  };
  const html = p._content();
  assert.match(html, /Why didn&#39;t it run\?/);
  assert.match(html, /Stopped by a condition[\s\S]*?condition #1 on sun\.sun: read below_horizon, wanted above_horizon[\s\S]*?×4/);
  assert.match(html, /href="\/config\/automation\/trace\/hall"/);
  // 4.22.0: what reaches nothing, then the timeline
  assert.match(html, /Step 1 · light\.turn_on: its target reaches no entity/);
  assert.match(html, /1 trigger changes started nothing/);
  assert.match(html, /Timeline[\s\S]*?binary_sensor\.motion → on: started nothing[\s\S]*?The automation was off[\s\S]*?Turned off[\s\S]*?Stopped by a condition[\s\S]*?state of binary_sensor\.motion/);
  assert.match(html, /Step 1 · <code>light\.turn_off<\/code>[\s\S]*?7 entities[\s\S]*?4 would change/);
  assert.match(html, /Step 2 · delay[\s\S]*?not walked/);
  assert.match(html, /« Home closed »/);
  assert.match(html, /Frost alert[\s\S]*?can never be true[\s\S]*?Never true/);
});

test('house single points of failure: proven from the neighbour tables, simulated, not enough evidence said', () => {
  const node = (id, role) => ({ id, device_id: `d-${id}`, name: id, role });
  const graph = {
    source: 'zha',
    nodes: [node('C', 'coordinator'), node('R1', 'router'), node('R2', 'router'), node('R3', 'router'), node('R4', 'router'), node('R5', 'router'), node('E1', 'end'), node('E2', 'end')],
    links: [
      { a: 'C', b: 'R1', lqi: 200 },
      { a: 'C', b: 'R2', lqi: 190 },
      { a: 'R1', b: 'R3', lqi: 210 },
      { a: 'R2', b: 'R3', lqi: 41 },
      { a: 'R1', b: 'R4', lqi: 150 },
      { a: 'R2', b: 'R4', lqi: 120 },
      { a: 'R3', b: 'E1', lqi: 230 },
      { a: 'R1', b: 'E2', lqi: 140 },
      { a: 'R2', b: 'E2', lqi: 160 },
      { a: 'C', b: 'R5', lqi: 30 },
    ],
  };
  const result = shRedundancy(graph, 80);
  const plain = (v) => JSON.parse(JSON.stringify(v));
  assert.deepEqual(plain(result.counts), { points: 1, lost: 1, redundant: 4, insufficient: 2 });
  const [point] = result.points;
  assert.equal(point.id, 'R1');
  assert.deepEqual(plain(point.lost.map((x) => x.id)), ['R3']);
  assert.deepEqual(plain(point.lost[0].peers), [{ name: 'R1', lqi: 210, weak: false }, { name: 'E1', lqi: 230, weak: false }, { name: 'R2', lqi: 41, weak: true }].sort((a, b) => b.lqi - a.lqi));
  assert.deepEqual(plain(point.moved.map((x) => [x.id, x.via])), [['R4', 'R2'], ['E2', 'R2']]);
  assert.deepEqual(plain(result.insufficient.map((x) => [x.id, x.reason]).sort()), [['E1', 'end'], ['R5', 'no_link']]);
  // A lower threshold: the weak link counts, R3 has a second way, no single point is left
  assert.equal(shRedundancy(graph, 40).counts.points, 0);
  // In the panel: the tiles, the relay and, opened, what its loss would do
  const p = panel({ loaded: true, house: true, tabs: ['house'] }, 'house');
  p._render = () => {};
  assert.match(p._hrSection(['Zigbee']), /Read the Zigbee routes above/);
  p._slMap = { zigbee: graph };
  let html = p._hrSection(['Zigbee', 'Z-Wave']);
  assert.match(html, /Single points of failure/);
  assert.match(html, /<b>1<\/b><\/div><div class="s">proven single points/);
  assert.match(html, /1 with no other path/);
  assert.match(html, /E1[\s\S]*?end device seen through one parent/);
  assert.match(html, /Z-Wave[\s\S]*?no neighbor tables in Home Assistant/);
  assert.doesNotMatch(html, /hrsim/);
  p._hrClick({ dataset: { id: 'R1' } }, 'hs_red_open');
  html = p._hrSection(['Zigbee']);
  assert.match(html, /If R1 goes down/);
  assert.match(html, /R2 \(LQI 41 · too weak\)/);
  assert.match(html, /→ R2 \(LQI 160\)/);
  assert.match(html, /Read-only simulation/);
  // The threshold is the one chosen
  p._draft.hs_net_lqi = '40';
  assert.match(p._hrSection(['Zigbee']), /No single point of failure/);
});

test('house: the plan by floor and room, a floor zoomed, the list of what to watch, the device picked', () => {
  const p = panel({ loaded: true, modules: [], tabs: [], house: true }, 'house');
  p._render = () => {};
  assert.ok(p._tabs().includes('house'));
  const dev = (id, name, status, extra = {}) => ({ id, name, kind: 'plug', status, hub: status === 'hub', battery: null, integration: 'zha', entities: 1, via: null, area_id: 'hall', ...extra });
  p._in = {
    hs: {
      at: Date.now(),
      data: {
        floors: [{ id: 'up', name: 'Upstairs', areas: [{ id: 'hall', name: 'Hall', icon: null, kind: 'hall', devices: [dev('a', 'Hall plug', 'hub'), dev('b', 'Hall bulb', 'unreachable', { via: 'a', kind: 'light', entity: 'light.hall' })] }] }],
        loose: [{ id: 'garden', name: 'Garden', icon: null, kind: 'terrace', devices: [dev('c', 'Rain sensor', 'battery', { battery: 9, area_id: 'garden' }), dev('e', 'Pump', 'ok', { area_id: 'garden', area_inferred: true })] }],
        no_area: [dev('d', 'Phone', 'ok', { area_id: null, kind: 'phone' })],
        counts: { floors: 1, areas: 2, devices: 4, entities: 4, hubs: 1, unreachable: 1, battery: 1, no_area: 1 },
      },
    },
    'hs_dev:a': { at: Date.now(), data: { id: 'a', name: 'Hall plug', kind: 'plug', status: 'hub', integration: 'zha', area: 'Hall', floor: 'Upstairs', entities: 2, battery: null, chain: [{ id: 'z', name: 'Coordinator', kind: 'device', status: 'hub' }], used_by: [{ type: 'automation', id: 'automation.leave', name: 'Leave', path: '/config/automation/edit/1', how: 'area' }], below: [{ id: 'b', name: 'Hall bulb' }], depends: 2, entity_list: [{ entity_id: 'switch.hall_plug', name: 'Hall plug', state: 'on', unit: null, since: null }, { entity_id: 'sensor.hall_power', name: 'Power', state: '12', unit: 'W', since: null }] } },
  };
  let html = p._content();
  assert.match(html, /Upstairs[\s\S]*?Hall[\s\S]*?Unreachable : Hall bulb/);
  assert.match(html, /Whole house · 4/);
  assert.match(html, /<b>Hall<\/b><span>2</);
  assert.match(html, /class="hsroom bad"[^>]*data-action="hs_room" data-id="hall"/);
  assert.match(html, /class="hsart yard"[\s\S]*?Garden/);
  assert.match(html, /No area · 1/);
  // The devices with no area on one line: no mark for each, Put away opens the list of them alone
  assert.doesNotMatch(html.match(/<div class="hsnone">[\s\S]*?<\/div>/)[0], /hsmark/);
  assert.match(html, /data-action="hs_view"[^>]*data-only="none"/);
  p._hsZoom = 'up';
  html = p._content();
  assert.match(html, /class="hsrcard"[\s\S]*?class="hstile bad"[\s\S]*?Hall bulb[\s\S]*?Unreachable/);
  // A room picked: all its devices in a window; one picked there takes its place, and gives it back once closed
  p._hsZoom = '';
  p._hsClick({ dataset: { id: 'hall' } }, 'hs_room');
  html = p._content();
  assert.match(html, /class="hsrdlg" role="dialog"[\s\S]*?Upstairs · 2 devices[\s\S]*?Hall plug/);
  p._hsClick({ dataset: { id: 'a' } }, 'hs_pick');
  html = p._content();
  assert.doesNotMatch(html, /hsrdlg/);
  assert.match(html, /<div class="ha-backdrop" data-action="hs_close"><\/div><div class="hsdlg" role="dialog"/);
  p._hsClick({ dataset: {} }, 'hs_close');
  assert.match(p._content(), /hsrdlg/);
  p._hsClick({ dataset: {} }, 'hs_room_close');
  assert.doesNotMatch(p._content(), /hsrdlg/);
  p._hsView = 'list';
  html = p._content();
  assert.match(html, /4 of 5/);
  assert.match(html, /data-draft="hs_area" data-id="e"[\s\S]*?Garden \(from its entities\)/);
  assert.match(html, /Upstairs › Hall[\s\S]*?Hall bulb[\s\S]*?via Hall plug/);
  assert.match(html, /data-draft="hs_area" data-id="d"/);
  p._hsOnly = 'none';
  html = p._content();
  assert.match(html, /2 of 5/);
  assert.match(html, /Show all/);
  p._hsOnly = null;
  assert.doesNotMatch(html, /role="dialog"/);
  p._hsPick = 'a';
  // The device picked opens its sheet in the column beside the plan, a dialog on a narrow screen
  assert.match(p._content(), /<aside class="shsside"><ha-card class="hsdlg hsside" role="region"/);
  assert.doesNotMatch(p._content(), /ha-backdrop/);
  p._narrow = true;
  html = p._content();
  // What is wrong in words, its entities with their state
  assert.match(html, /<div class="ha-backdrop" data-action="hs_close"><\/div><div class="hsdlg" role="dialog"/);
  assert.doesNotMatch(html, /shsside/);
  assert.match(html, /hsprobbox info[\s\S]*?Hub[\s\S]*?Works\. 1 device connects through it\./);
  assert.match(html, /data-more="sensor\.hall_power"><span class="grow">Power<\/span><span class="hsval">12 W</);
  assert.match(html, /How it connects[\s\S]*?Coordinator[\s\S]*?Used by · 1[\s\S]*?Leave[\s\S]*?through its area/);
  assert.match(html, /If it goes down: 1 device connects through it \(Hall bulb\), and 2/);
  assert.match(html, /2 entities/);
  assert.match(html, /href="\/config\/devices\/device\/a"/);
  // Unreachable but its integration ignored in System Hub's settings: said so, not a problem
  p._in['hs_dev:a'].data = { ...p._in['hs_dev:a'].data, status: 'ignored', below: [] };
  html = p._content();
  assert.match(html, /hsprobbox good[\s\S]*?Ignored[\s\S]*?its integration is ignored in the Cleanup or Sentinel settings \(or the device in Silent devices\)/);
  // Its area only deduced from its entities: Put away in the dialog, that area first
  p._in['hs_dev:a'].data = { ...p._in['hs_dev:a'].data, status: 'ok', area: 'Hall', area_id: 'hall', area_inferred: true };
  html = p._content();
  assert.match(html, /hsdfoot[\s\S]*?data-draft="hs_area" data-id="a"[\s\S]*?Hall \(from its entities\)/);
});

test('security: a ban acknowledged with a labelled button, a credential in clear ignored or marked as a backup copy', () => {
  const p = panel({ loaded: true, modules: ['security'], tabs: ['security'], security: true }, 'security_system');
  p._render = () => {};
  const now = Date.now() / 1000;
  p._sc = {
    at: Date.now(),
    data: {
      refused: [],
      bans: [{ ip: '203.0.113.9', at: now - 600, internet: true, acked: false }],
      users: [],
      tokens: [],
      addons: [],
      exposure: { ip_ban: true, login_threshold: 5 },
      config: [
        { file: 'zigbee2mqtt/configuration.yaml', line: 3, key: 'password', id: 'zigbee2mqtt/configuration.yaml:password', backup: false, ignored: true },
        { file: 'zigbee2mqtt/configuration_backup_v3.yaml', line: 4, key: 'password', id: 'zigbee2mqtt/configuration_backup_v3.yaml:password', backup: true, ignored: false },
      ],
      scanned_at: now,
    },
  };
  // Only the one not ignored counts
  assert.equal(p._scSummary().clear.length, 1);
  let html = p._content();
  assert.match(html, /configuration_backup_v3\.yaml[\s\S]*?a copy the application wrote[\s\S]*?Backup copy/);
  assert.match(html, /data-action="sc_clear_ignore" data-ip="zigbee2mqtt\/configuration\.yaml:password" data-ignore="false"/);
  p._tab = 'security';
  html = p._content();
  assert.match(html, /<button class="act quiet" data-action="sc_ack" data-ip="203\.0\.113\.9" data-ack="true"[^>]*>[\s\S]*?Acknowledge<\/button>/);
});

test('security: an administrator without 2FA ignored stays listed, no longer counted, and can be taken back', async () => {
  const p = panel({ loaded: true, modules: ['security'], tabs: ['security'], security: true }, 'security_accounts');
  p._render = () => {};
  const user = { owner: false, admin: true, active: true, local_only: false, mfa: false, sessions: 0, last_used: null };
  p._sc = {
    at: Date.now(),
    data: {
      users: [
        { ...user, id: 'u1', name: 'Marie', mfa_ignored: false },
        { ...user, id: 'u2', name: 'MQTT', mfa_ignored: true },
        { ...user, id: 'u3', name: 'Tablet', admin: false, mfa_ignored: false },
        { ...user, id: 'u4', name: 'Paul', mfa: true, mfa_ignored: true },
      ],
      exposure: {},
    },
  };
  assert.equal(p._scSummary().noMfa.map((u) => u.id).join(), 'u1');
  const html = p._content();
  assert.match(html, /Marie[\s\S]*?No 2FA[\s\S]*?data-action="sc_mfa_ignore" data-ip="u1" data-ignore="true"[^>]*aria-label="Ignore · Marie"/);
  assert.match(html, /MQTT[\s\S]*?2FA ignored[\s\S]*?data-action="sc_mfa_ignore" data-ip="u2" data-ignore="false"[^>]*aria-label="Stop ignoring · MQTT"/);
  assert.doesNotMatch(html, /data-ip="u3"/);
  // Ignored and now with 2FA: the way back stays
  assert.match(html, /Paul[\s\S]*?>2FA<[\s\S]*?data-action="sc_mfa_ignore" data-ip="u4" data-ignore="false"/);
  const calls = [];
  p._scCall = async (_key, msg) => calls.push(msg);
  await p._scClick({ dataset: { ip: 'u2', ignore: 'false' } }, 'sc_mfa_ignore');
  assert.equal(JSON.stringify(calls), JSON.stringify([{ type: 'system_hub/security_ignore_mfa', user_id: 'u2', ignore: false }]));
  // All ignored: the tab is in order
  p._sc.data.users[0].mfa_ignored = true;
  assert.equal(p._scSummary().tone, 'good');
});

test('cleanup separates static checks by confidence and escapes source names', () => {
  const p = panel({ loaded: true, modules: ['orphans'], tabs: ['orphans'], orphans: {} }, 'orphans');
  p._in = { rf: { at: Date.now(), data: { count: 0, counts: {}, items: [], checked: Date.now()/1000, checks: [
    {source: '<name>', id: 'other', confidence: 'review', code: 'attribute'},
    {source: 'automation.test', id: 'false', confidence: 'confirmed', code: 'never'},
    {source: 'configuration.yaml', id: 'YAML', confidence: 'incomplete', code: 'incomplete'}
  ] } } };
  const html = p._references();
  assert.match(html, /Configuration checks · Confirmed/);
  assert.match(html, /Configuration checks · Review/);
  assert.match(html, /Configuration checks · Incomplete/);
  assert.doesNotMatch(html, /<name>|rf_lo_remove|orph_confirm/);
});

test('late state responses and errors cannot overwrite a newer panel snapshot', async () => {
  const p = panel({}, 'status');
  const pending = [];
  p._hass.callWS = () => new Promise((resolve, reject) => pending.push({ resolve, reject }));
  p._idleRender = () => {};
  p._reportTone = () => {};
  const requests = [p._load(), p._load(), p._load()];
  pending[2].resolve({ loaded: true, revision: 3 });
  await requests[2];
  pending[1].resolve({ loaded: true, revision: 2 });
  pending[0].reject(new Error('late'));
  await Promise.all(requests);
  assert.equal(p._state.revision, 3);
  assert.equal(p._error, null);
});

test('the last backup is the newest complete one, whoever made it; a failed automatic one stays a failure (#347)', async () => {
  const now = Date.now();
  const iso = (hours) => new Date(now - hours * 3600000).toISOString();
  const system = [{ key: 'backup_last_successful_automatic_backup', entity_id: 'sensor.ok', state: iso(24 * 300) }];
  const p = panel({ loaded: true, modules: ['backups'], tabs: ['backups'], backups: { max_age: 3, latest: { last: iso(6), automatic: false } }, system }, 'backups');
  p._render = () => {};
  // From the server, before the tab is opened: Status
  assert.equal(p._bkSummary().tone, 'good');
  assert.equal(p._bkSummary().manual, true);
  // The next one: the add-on's, without an automatic backup planned
  assert.equal(p._bkSummary().next, null);
  p._state.backups.next = iso(-5);
  assert.equal(p._bkSummary().next, p._state.backups.next);
  // From the list, once read: the incomplete ones left out
  p._state.backups.latest = null;
  const b = (hours, over) => ({ backup_id: String(hours), name: 'B', date: iso(hours), homeassistant_included: true, database_included: true, agents: { 'hassio.local': { size: 1 } }, ...over });
  const info = { state: 'idle', last_completed_automatic_backup: iso(24 * 300), last_attempted_automatic_backup: iso(24 * 300), backups: [b(1, { database_included: false }), b(2, { failed_agent_ids: ['cloud.cloud'] }), b(6)] };
  p._hass.callWS = async (msg) => (msg.type === 'backup/info' ? info : { agents: [] });
  await p._bkLoad(true);
  assert.equal(p._bkSummary().lastOk, info.backups[2].date);
  assert.match(p._content(), /Last backup · Manual/);
  assert.doesNotMatch(p._content(), /older than 3 days/);
  info.last_attempted_automatic_backup = iso(3);
  assert.equal(p._bkSummary().tone, 'bad');
  // An automatic one, the newest: no mention
  Object.assign(info, { last_completed_automatic_backup: iso(2.9), backups: [b(3, { with_automatic_settings: true })] });
  assert.equal(p._bkSummary().manual, false);
});

test('each backup source followed has its line; a VM failure is not an attempt of Home Assistant (#356)', () => {
  const now = Date.now();
  const iso = (hours) => new Date(now - hours * 3600000).toISOString();
  const system = [
    { key: 'backup_last_successful_automatic_backup', entity_id: 'sensor.ok', state: iso(22) },
    { key: 'backup_last_attempted_automatic_backup', entity_id: 'sensor.try', state: iso(22) },
  ];
  const vm = { key: 'vm', entity: 'sensor.vm', last: iso(3), state: 'failed' };
  const selected = { source: 'each', entity: 'sensor.vm', vm: 'sensor.vm', last: vm.last, failed: true, state: 'failed', sources: [vm, { key: 'ha', entity: 'sensor.ok', last: iso(22), state: 'good' }] };
  const p = panel({ loaded: true, modules: ['backups'], tabs: ['backups'], backups: { max_age: 3, selected }, system }, 'backups');
  p._bk = { at: Date.now(), agents: [], info: { state: 'idle', backups: [], last_completed_automatic_backup: iso(22), last_attempted_automatic_backup: iso(22) } };
  const html = p._content();
  assert.match(html, /Backups followed/);
  assert.match(html, /class="item bad link" data-more="sensor\.vm"[\s\S]*?Proxmox VE[\s\S]*?>Failed</);
  assert.match(html, /class="item good link" data-more="sensor\.ok"[\s\S]*?Home Assistant[\s\S]*?>Up to date</);
  assert.doesNotMatch(html, /bkday bad/);
  assert.equal(p._bkSummary().autoFailed, false);
  assert.equal(p._stArea('backups')[0], 'bad');
  Object.assign(selected, { state: 'unavailable' });
  vm.state = 'unavailable';
  assert.match(p._stArea('backups')[2], /Proxmox VE backup sensors unavailable/);
  assert.match(p._content(), />Unavailable</);
  // Unavailable is not a failure: no cap on the score. Each source tells its own backup in the timeline
  const told = () => Array.from(p._stLast24(), ([, text, tone]) => `${tone} ${text}`);
  assert.equal(p._stCaps().length, 0);
  assert.deepEqual(told(), ['good Automatic backup done']);
  Object.assign(selected, { source: 'proxmox', failed: false, state: 'good', sources: [vm] });
  vm.state = 'good';
  system[1].state = iso(10);
  p._bk.info.last_attempted_automatic_backup = iso(10);
  assert.deepEqual(told(), ['good Proxmox VE · Last backup']);
  Object.assign(selected, { failed: true, state: 'failed' });
  vm.state = 'failed';
  assert.deepEqual(told(), ['bad Proxmox VE · Last backup failed']);
  assert.equal(p._stCaps().length, 1);
  // Never backed up: red, without "older than"
  Object.assign(selected, { last: null, failed: false, state: 'never' });
  Object.assign(vm, { last: null, state: 'never' });
  assert.equal(p._bkSummary().tone, 'bad');
  assert.doesNotMatch(p._content(), /older than/);
  // Home Assistant only: no such list
  delete p._state.backups.selected;
  assert.doesNotMatch(p._content(), /Backups followed/);
});

test('a backup still running is not a failed one, from the sensors as from the list', () => {
  const iso = (hours) => new Date(Date.now() - hours * 3600000).toISOString();
  const manager = { key: 'backup_backup_manager_state', entity_id: 'sensor.manager', state: 'create_backup' };
  const system = [
    { key: 'backup_last_successful_automatic_backup', entity_id: 'sensor.ok', state: iso(22) },
    { key: 'backup_last_attempted_automatic_backup', entity_id: 'sensor.try', state: iso(0.02) },
    { key: 'backup_next_scheduled_automatic_backup', entity_id: 'sensor.next', state: iso(-1) },
    manager,
  ];
  const p = panel({ loaded: true, modules: ['backups'], backups: { max_age: 3 }, system }, 'status');
  assert.equal(p._bkSummary().failed, false);
  assert.equal(p._stArea('backups')[0], 'good');
  assert.match(p._stArea('backups')[2], /^Backing up/);
  assert.doesNotMatch(p._system(), /Last backup failed/);
  // Only the virtual machine followed: Home Assistant's own backup is not announced
  p._state.backups.selected = { source: 'proxmox', last: iso(3), failed: false };
  assert.equal(p._bkSummary().running, false);
  delete p._state.backups.selected;
  // Ended without a success: a failure
  manager.state = 'idle';
  assert.equal(p._bkSummary().failed, true);
  assert.equal(p._stArea('backups')[0], 'bad');
  assert.match(p._system(), /Last backup failed/);
  // The list just read tells its own state, then the sensor does
  const info = { state: 'create_backup', last_completed_automatic_backup: iso(22), last_attempted_automatic_backup: iso(0.02), backups: [] };
  p._bk = { at: Date.now(), info, agents: [] };
  assert.equal(p._bkSummary().failed, false);
  p._bk.at -= 120000;
  assert.equal(p._bkSummary().failed, true);
});

test('a database in an add-on: complete with that add-on; on another server, the configuration is enough', () => {
  const iso = (hours) => new Date(Date.now() - hours * 3600000).toISOString();
  const b = (hours, over) => ({ backup_id: String(hours), date: iso(hours), homeassistant_included: true, database_included: false, addons: [], agents: { 'hassio.local': { size: 1 } }, ...over });
  const old = b(240, { database_included: true, addons: [{ slug: 'core_mariadb' }] });
  const held = b(5, { addons: [{ slug: 'core_mariadb' }] });
  const backups = [b(1), b(2, { addons: [{ slug: 'core_mariadb' }], failed_addons: [{ slug: 'core_mariadb' }] }), held, old];
  const p = panel({ loaded: true, modules: ['backups'], backups: { max_age: 3, database_addon: 'core_mariadb' } }, 'backups');
  p._bk = { at: Date.now(), info: { state: 'idle', backups }, agents: [] };
  assert.equal(p._bkLatest().last, held.date);
  assert.equal(p._brPlan(p._bkSummary()).good, held);
  p._state.backups.database_addon = '';
  assert.equal(p._brPlan(p._bkSummary()).good, backups[0]);
  p._state.backups.database_addon = null;
  assert.equal(p._brPlan(p._bkSummary()).good, old);
});

function cleanup() {
  const iso = (days) => new Date(Date.now() - days * 86400000).toISOString();
  const addon = (slug, name) => ({ slug, name });
  const MATTER = addon('core_matter', 'Matter Server');
  const MEALIE = addon('x_mealie', 'Mealie');
  const DB = addon('core_mariadb', 'MariaDB');
  const b = (id, days, over) => ({ backup_id: id, name: id, date: iso(days), with_automatic_settings: false, homeassistant_included: false, database_included: false, addons: [], folders: [], agents: { local: { size: 1048576 } }, ...over });
  const info = {
    state: 'idle',
    backups: [
      b('fresh', 0.1, { addons: [MATTER] }),
      b('auto', 1, { with_automatic_settings: true, homeassistant_included: true, addons: [MATTER, DB], folders: ['ssl'] }),
      b('recent', 2, { addons: [MATTER] }),
      b('full', 10, { homeassistant_included: true, database_included: true, addons: [MATTER, DB], folders: ['ssl', 'media'] }),
      b('mealie', 90, { addons: [MEALIE], agents: { local: { size: 2097152 }, nas: { size: 2097152 } } }),
      b('old', 200, { addons: [MATTER] }),
    ],
  };
  const sent = [];
  const p = panel({ loaded: true, modules: ['backups'], backups: { max_age: 3, database_addon: 'core_mariadb' } }, 'backups');
  p._render = () => {};
  p._bxAddons = { slugs: ['core_matter', 'core_mariadb'], at: Date.now() };
  p._hass.config = { components: ['hassio'] };
  p._hass.callWS = async (msg) => {
    if (msg.type === 'backup/info') return JSON.parse(JSON.stringify(info));
    if (msg.type === 'backup/agents/info') return { agents: [] };
    sent.push(msg);
    info.backups = info.backups.filter((x) => x.backup_id !== msg.backup_id);
    return { agent_errors: {} };
  };
  const click = (action, data = {}) => p._bxClick({ dataset: data }, action);
  return { p, info, sent, click, plan: () => p._bxPlan(p._bkSummary()) };
}

test('backups outside the retention: why each stays, the old replaced ones ticked, the last good copy locked', async () => {
  const { p, info, click, plan } = cleanup();
  await p._bkLoad(true);
  assert.deepEqual(JSON.parse(JSON.stringify(plan().out.map((i) => [i.b.backup_id, i.kind]))), [['fresh', 'new'], ['recent', 'old'], ['full', 'uniq'], ['mealie', 'gone'], ['old', 'old']]);
  let html = p._bxCard(p._bkSummary());
  assert.match(html, /Outside retention · 5/);
  assert.match(html, /1 selected · 1.00 MiB freed/);
  assert.match(html, /data-id="old" checked/);
  assert.doesNotMatch(html, /data-id="recent" checked/);
  assert.match(html, /· media</);
  // What only the ticked ones hold is said before anything is deleted, every location counted
  click('bx_sel', { id: 'mealie' });
  click('bx_ask');
  html = p._bxCard(p._bkSummary());
  // The question comes before the list, and the bar leaves its place
  assert.ok(html.indexOf('class="bxask"') < html.indexOf('data-id="old"'));
  assert.doesNotMatch(html, /bxbar/);
  assert.match(html, /will be lost: Mealie</);
  assert.match(html, /5.00 MiB freed/);
  // Without the Supervisor's list, an add-on missing is not said to be uninstalled
  p._bxAddons.slugs = null;
  assert.equal(plan().out[3].kind, 'uniq');
  // No automatic backup: the newest complete one is locked, ticked or not
  info.backups = info.backups.filter((b) => b.backup_id !== 'auto');
  await p._bkLoad(true);
  click('bx_sel', { id: 'full' });
  assert.equal(plan().out.find((i) => i.b.backup_id === 'full').locked, true);
  assert.ok(!p._bxPicked(plan()).some((i) => i.b.backup_id === 'full'));
  assert.doesNotMatch(p._bxCard(p._bkSummary()), /data-id="full"/);
});

test('backups outside the retention: an add-on just uninstalled is not replaced, though the last automatic one has it', async () => {
  const { p, info, plan } = cleanup();
  const auto = info.backups[1];
  auto.addons.push({ slug: 'x_mealie', name: 'Mealie' });
  await p._bkLoad(true);
  const mealie = () => plan().out.find((i) => i.b.backup_id === 'mealie');
  const lost = () => {
    const now = plan();
    return [...p._bxLost(now, now.out.filter((i) => i.b.backup_id === 'mealie'))];
  };
  assert.equal(mealie().kind, 'gone');
  assert.deepEqual(lost(), ['Mealie']);
  // Installed, it is replaced; held by an older automatic backup only, it is lost
  p._bxAddons.slugs.push('x_mealie');
  assert.equal(mealie().kind, 'old');
  assert.deepEqual(lost(), []);
  info.backups.splice(2, 0, { ...auto, backup_id: 'auto2', date: new Date(Date.now() - 1.5 * 86400000).toISOString() });
  auto.addons = auto.addons.filter((a) => a.slug !== 'x_mealie');
  await p._bkLoad(true);
  assert.deepEqual(lost(), ['Mealie']);
  // The add-ons installed not read yet: nothing ticked beforehand
  p._bxSel = null;
  p._bxAddons = { slugs: null, at: Date.now() };
  assert.equal(p._bxPicked(plan()).length, 0);
  p._bxAddons.slugs = ['core_matter', 'core_mariadb'];
  assert.deepEqual([...p._bxPicked(plan()).map((i) => i.b.backup_id)], ['old']);
});

test('backups outside the retention: those of another Home Assistant are neither ticked, nor ours', async () => {
  const { p, info, click, plan } = cleanup();
  const foreign = { with_automatic_settings: null, extra_metadata: { instance_id: 'other' } };
  const auto = info.backups[1];
  // Newer and complete, but not ours; an old replaced one, and one of the Supervisor alone
  info.backups.unshift({ ...auto, ...foreign, backup_id: 'theirs', name: 'theirs', date: new Date().toISOString() });
  info.backups.push({ ...info.backups.at(-1), ...foreign, backup_id: 'theirs2', name: 'theirs2' });
  info.backups.push({ ...info.backups.at(-2), with_automatic_settings: null, extra_metadata: {}, backup_id: 'cli' });
  await p._bkLoad(true);
  const kinds = Object.fromEntries(plan().out.map((i) => [i.b.backup_id, i.kind]));
  assert.equal(kinds.theirs, 'foreign');
  assert.equal(kinds.theirs2, 'foreign');
  assert.equal(kinds.cli, 'old');
  assert.equal(plan().good.backup_id, 'auto');
  assert.equal(p._bkLatest().last, auto.date);
  assert.deepEqual([...p._bxPicked(plan()).map((i) => i.b.backup_id)], ['old']);
  click('bx_sel', { id: 'theirs2' });
  click('bx_ask');
  const html = p._bxCard(p._bkSummary());
  assert.match(html, /may still need it: theirs2</);
  assert.doesNotMatch(html, /will be lost/);
});

test('backups cleanup: the Supervisor not read, the add-ons to check are named', async () => {
  const { p, info, click } = cleanup();
  const html = () => p._bxCard(p._bkSummary());
  info.backups = info.backups.filter((b) => ['auto', 'old', 'mealie'].includes(b.backup_id));
  await p._bkLoad(true);
  p._bxAddons.slugs = null;
  click('bx_sel', { id: 'old' });
  click('bx_ask');
  assert.match(html(), /could not be read[^<]*: Matter Server</);
  p._bxAddons.slugs = ['core_matter', 'core_mariadb'];
  assert.doesNotMatch(html(), /could not be read/);
  // Without the Supervisor there is no add-on to check
  p._bxAddons.slugs = null;
  p._hass.config.components = [];
  assert.doesNotMatch(html(), /could not be read/);
  // A read that fails is tried again after a minute, not five
  p._hass.config.components = ['hassio'];
  p._hass.callWS = async () => Promise.reject(new Error('no'));
  p._bxAddons = null;
  await p._bxLoad();
  assert.ok(Date.now() - p._bxAddons.at >= 240000);
});

test('a tick box keeps the focus on its own row after a render', () => {
  const attrs = { 'data-action': 'bx_sel', 'data-id': 'old' };
  assert.equal(shFocusSelector({ hasAttribute: (a) => a in attrs, getAttribute: (a) => attrs[a] }), '[data-action="bx_sel"][data-id="old"]');
  // The nodes and the filters of the ESPHome view, each its own
  const node = { 'data-action': 'es_pick', 'data-node': 'n2' };
  assert.equal(shFocusSelector({ hasAttribute: (a) => a in node, getAttribute: (a) => node[a] }), '[data-action="es_pick"][data-node="n2"]');
  const chip = { 'data-action': 'es_filter', 'data-value': 'todo' };
  assert.equal(shFocusSelector({ hasAttribute: (a) => a in chip, getAttribute: (a) => chip[a] }), '[data-action="es_filter"][data-value="todo"]');
  // A dialog's Cancel, not its backdrop: the same action, on a div
  const cancel = { 'data-action': 'cancel' };
  assert.equal(shFocusSelector({ localName: 'button', hasAttribute: (n) => n in cancel, getAttribute: (n) => cancel[n] }), 'button[data-action="cancel"]');
});

test('backups cleanup: only what was confirmed is deleted; a change since asks again', async () => {
  const { p, info, sent, click, plan } = cleanup();
  await p._bkLoad(true);
  p._bxCard(p._bkSummary());
  // The latest automatic backup gone since the question: the last copy of something may be ticked
  click('bx_sel', { id: 'mealie' });
  click('bx_ask');
  info.backups = info.backups.filter((b) => b.backup_id !== 'old');
  await click('bx_delete');
  assert.equal(sent.length, 0);
  assert.match(p._messages.bx.text, /changed/);
  // A backup running: nothing deleted
  info.state = 'create_backup';
  await click('bx_delete');
  assert.equal(sent.length, 0);
  info.state = 'idle';
  await p._bkLoad(true);
  await click('bx_delete');
  assert.deepEqual(JSON.parse(JSON.stringify(sent)), [{ type: 'backup/delete', backup_id: 'mealie' }]);
  assert.equal(p._messages.bx.tone, 'good');
  assert.ok(!plan().out.some((i) => i.b.backup_id === 'mealie'));
  // A location that refuses: said, and the backup still ticked
  p._hass.callWS = async (msg) => (msg.type === 'backup/info' ? info : msg.type === 'backup/delete' ? { agent_errors: { local: 'busy' } } : { agents: [] });
  click('bx_sel', { id: 'recent' });
  await click('bx_delete');
  assert.match(p._messages.bx.text, /^Failed.*recent: local busy/);
  assert.ok(p._bxSel.has('recent'));
});

test('Status uses the latest backup sensors after leaving Backups', async () => {
  const p = panel({}, 'status');
  const now = new Date().toISOString();
  p._hass.callWS = async () => ({
    loaded: true,
    backups: { max_age: 3 },
    system: [{ key: 'backup_last_successful_automatic_backup', state: now }],
  });
  p._idleRender = () => {};
  p._reportTone = () => {};
  p._bk = { at: Date.now() - 86400000, info: { last_completed_automatic_backup: new Date(Date.now() - 10 * 86400000).toISOString() } };
  await p._load();
  assert.equal(p._bkSummary().tone, 'good');
  assert.equal(p._bkSummary().lastOk, now);
});

test('house connections keep remote parents and compare the whole gateway, including when filtered', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  const hub = { id: 'hub', name: 'Gateway <A>', kind: 'device', status: 'hub' };
  const peers = Array.from({ length: 7 }, (_, i) => ({
    id: 'd' + i, name: 'Outlet ' + i, via: 'hub', status: 'unreachable', protocols: ['Zigbee'], down_since: new Date(1700000000000 + i * 1000).toISOString(),
  }));
  const area = { id: 'hall', name: 'Hall', devices: peers };
  const d = { floors: [{ id: 'up', name: 'Upstairs', areas: [area] }], loose: [], no_area: [hub], counts: {} };
  p._in = { hs: { at: Date.now(), data: d } };
  p._hsView = 'connections';
  p._hsMode = 'list';
  Object.assign(p._draft, { hs_net_floor: 'up', hs_net_room: 'hall', hs_net_protocol: 'Zigbee', hs_q: 'Outlet 0' });
  let html = p._content();
  assert.match(html, /Gateway &#60;A&#62;[\s\S]*Unreachable 7\/7 · Possible shared outage[\s\S]*Outlet 0/);
  assert.doesNotMatch(html, /Outlet 1|Gateway <A>/);
  for (const peer of peers.slice(1)) peer.status = 'ok';
  peers[0].status = 'ok';
  peers[0].signal = { kind: 'rssi', value: -86, weak: true, source: 'sensor.rx', reported: new Date().toISOString() };
  peers[1].status = 'unreachable';
  html = p._content();
  assert.match(html, /Unreachable 1\/7/);
  assert.match(html, /RSSI -86 dBm[\s\S]*sensor.rx/);
  assert.doesNotMatch(html, /Possible shared outage/);
  peers[2].status = 'unreachable';
  peers[2].down_since = new Date(1700000150000).toISOString();
  assert.doesNotMatch(p._content(), /Possible shared outage/);
  p._draft.hs_net_seconds = '300';
  assert.match(p._content(), /Possible shared outage/);
  p._draft.hs_net_seconds = '15';
  assert.doesNotMatch(p._content(), /Possible shared outage/);
  Object.assign(p._draft, { hs_net_protocol: 'Matter', hs_net_floor: 'removed', hs_net_room: 'removed' });
  assert.match(p._content(), /Outlet 0/);
  assert.equal(p._draft.hs_net_protocol, undefined);
  assert.equal(p._draft.hs_net_floor, undefined);
  assert.equal(p._draft.hs_net_room, undefined);
  p._draft.hs_q = 'absent';
  assert.match(p._content(), /No device found/);
  p._draft = {};
  hub.via = peers[0].id;
  peers[1].via = 'missing';
  assert.equal((p._content().match(/class="hsbranch"/g) || []).length, 8);
});

test('house: folding, unknown reports, requested routes and safe access to an existing rule', async () => {
  const p = panel({ loaded: true, house: true, modules: ['watchdog'], tabs: ['watchdog'], watchdog: { power_cycles: [{ device_id: 'kid' }] } }, 'house');
  p._render = () => {};
  const d = { floors: [], loose: [], no_area: [
    { id: 'root', name: 'Root', status: 'hub' },
    { id: 'kid', name: 'Remote sensor', status: 'ok', via: 'root', protocols: ['Zigbee'] },
    { id: 'other', name: 'Empty', status: 'unknown', via: 'root' },
  ] };
  const calls = [];
  p._hass.config = { components: ['zha'] };
  p._hass.callWS = async ({type}) => {
    calls.push(type);
    if (type === 'config/device_registry/list') return [];
    return [
      { ieee: '1', device_reg_id: 'root', device_type: 'Coordinator', name: 'Root', neighbors: [{ ieee: '2', relationship: 'Child' }] },
      { ieee: '2', device_reg_id: 'kid', device_type: 'EndDevice', name: 'Remote sensor' },
    ];
  };
  p._hsMode = 'list';
  d.no_area[2].z2m = true;
  const first = p._hsConnections(d);
  assert.match(first, /Zigbee2MQTT/);
  assert.match(first, /ZHA/);
  assert.match(first, /No data/);
  assert.match(first, /Unreachable 0\/1/);
  assert.match(first, /Reported path · No data/);
  assert.deepEqual(calls, []);
  p._hsClick({ dataset: {id: 'root'} }, 'hs_fold');
  assert.doesNotMatch(p._hsConnections(d), /Remote sensor/);
  p._draft.hs_q = 'remote';
  assert.match(p._hsConnections(d), /Remote sensor/);
  await p._hsReadRoutes('zigbee');
  assert.deepEqual(calls, ['config/device_registry/list', 'zha/devices']);
  p._slMap.zigbee.nodes.find((node) => node.device_id === 'kid').seen = new Date().toISOString();
  assert.match(p._hsConnections(d), /Last heard/);
  assert.match(p._hsConnections(d), /Reported path · ZHA · Root → Remote sensor/);
  p._slZ2m = async () => ({ source: 'z2m', nodes: [{ device_id: 'kid', observedPath: ['Relay', 'Remote sensor'] }] });
  await p._hsReadRoutes('z2m');
  assert.match(p._hsConnections(d), /ZHA · Root → Remote sensor.*Zigbee2MQTT · Relay → Remote sensor/);
  assert.match(first, /data-action="hs_rule"[^>]*data-id="kid"/);
  p._cfgOpen = async (module, step) => {
    p._cfg = { module, flowId: 'abc', flow: {step_id: step}, step };
  };
  const writes = [];
  p._hass.callApi = async (method, url, data) => {
    writes.push(JSON.stringify(data));
    return { type: 'form', step_id: 'watchdog_add_power_cycle', data_schema: [] };
  };
  await p._hsRule('other');
  assert.equal(p._tab, 'house');
  await p._hsRule('kid');
  assert.equal(p._tab, 'settings');
  assert.deepEqual(writes, ['{"device_id":"kid"}']);
  assert.equal(p._cfg.step, 'watchdog_add_power_cycle');
});

test('house map distinguishes gateway links, measured hops and Matter transport with no inferred route', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  p._render = () => {};
  const root = { id: 'h', name: 'Gateway', status: 'hub' };
  const relay = { id: 'r', name: 'Relay', status: 'ok', protocols: ['Zigbee'] };
  const tag = { id: 't', name: 'Tag', via: 'h', status: 'ok', protocols: ['Zigbee'], signal: { weak: true, reported: new Date().toISOString() } };
  const wifi = { id: 'w', name: 'Meter', status: 'ok', protocols: ['Matter'] };
  const d = { floors: [{ id: 'up', name: 'Upper', areas: [{ id: 'a', name: 'Room <A>', devices: [tag, wifi] }] }], loose: [{ id: 'yard', name: 'Yard', devices: [relay] }], no_area: [root] };
  p._hass.config = { components: ['zha'] };
  p._slMap = {
    matter: { nodes: [{ id: 'net', hub: 'wifi' }, { device_id: 'w', parent: 'net' }] },
    zigbee: { nodes: [{ device_id: 't', observedIds: ['r', 't'], observedPath: ['Relay', 'Tag'] }] },
  };
  p._draft.hs_net_room = 'a';
  const html = p._hsConnections(d);
  assert.match(html, /Room &#60;A&#62;/);
  assert.match(html, /data-from="h" data-to="t"[^>]+stroke-dasharray/);
  assert.match(html, /data-from="r" data-to="t"/);
  assert.doesNotMatch(html, /data-from="r"[^>]*stroke-dasharray|data-to="w"/);
  assert.match(html, /Wi-Fi · 1/);
  assert.match(html, /1 with a weak signal/);
  p._hsClick({ dataset: { net: 'Wi-Fi' } }, 'hs_protocol');
  const filtered = p._hsConnections(d);
  assert.match(filtered, /Meter/);
  assert.doesNotMatch(filtered, /data-from=|class="hmnode[^"]*"[^>]*>[^<]*<button[^>]*data-id="t"/);
  p._hsClick({ dataset: { op: 'plus' } }, 'hs_scale');
  assert.match(p._hsConnections(d), /zoom:1.25/);
  p._hsClick({ dataset: { mode: 'list' } }, 'hs_mode');
  assert.match(p._hsConnections(d), /class="hsbranch"/);
  assert.equal(p._draft.hs_net_room, 'a');
});

test('house impact links a unique reference to its devices and isolates the selected gateway', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  p._render = () => {};
  const root = { id: 'root', name: 'Root', status: 'hub' };
  const relay = { id: 'relay', name: 'Repeater', via: 'root', status: 'hub' };
  const sensor = { id: 'sensor', name: 'Leak <sensor>', via: 'relay', status: 'ok' };
  const other = { id: 'other', name: 'Remote', via: 'root', status: 'ok' };
  const data = { floors: [], loose: [], no_area: [root, sensor, other, relay] };
  const detail = p._hsImpact({
    ...relay, below: [sensor], dashboards_incomplete: true,
    impact: [
      { type: 'automation', name: 'Alarm <test>', path: '/config/automation/edit/alarm', devices: ['sensor'], areas: [] },
      { type: 'script', name: 'Leave home', path: null, devices: [], areas: ['sensor'] },
    ],
  });
  assert.match(detail, /Dashboard · Incomplete/);
  assert.match(detail, /Alarm &#60;test&#62;.*href="\/config\/automation\/edit\/alarm"/);
  assert.match(detail, /Review · through its area/);
  assert.match(detail, /data-action="hs_branch"[^>]*data-id="relay"/);
  p._draft.hs_q = 'Remote';
  p._hsClick({ dataset: { id: 'relay' } }, 'hs_branch');
  const map = p._hsConnections(data);
  assert.match(map, /Repeater/);
  assert.match(map, /Leak &#60;sensor&#62;/);
  assert.doesNotMatch(map, /Remote|Root/);
  p._hsClick({ dataset: {mode: 'list'} }, 'hs_mode');
  const list = p._hsConnections(data);
  assert.match(list, /Repeater[\s\S]*Leak &#60;sensor&#62;/);
  assert.doesNotMatch(list, /Remote/);
  p._hsClick({ dataset: {} }, 'hs_branch');
  assert.match(p._hsConnections(data), /Remote/);
  p._draft.hs_branch = 'removed';
  assert.match(p._hsConnections(data), /Root/);
  assert.equal(p._draft.hs_branch, undefined);
});

test('House reads cached Thread observations, separates neighbors from routes and limits filter context to one hop', async () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  const devices = ['a', 'b', 'c', 'w'].map((id) => ({ id, name: 'Device ' + id, protocols: ['Matter'], status: 'ok', identifiers: [['matter', id]], access: { matter: 'local' } }));
  const snapshot = {
    nodes: [...devices.map(({id}) => ({ id, kind: 'matter', ha_device_id: id, network_type: id === 'w' ? 'wifi' : 'thread' })), { id: 'hidden-bssid', kind: 'wifi_ap' }],
    connections: [
      { source: 'a', target: 'b', network: 'thread', source_to_target: { rssi: -65, lqi: 3 }, target_to_source: { rssi: -84, lqi: 1 } },
      { source: 'b', target: 'c', network: 'thread', source_to_target: { lqi: 2 } },
      { source: 'a', target: 'c', network: 'thread', source_to_target: { lqi: 1 }, via_route_table: true },
      { source: 'w', target: 'hidden-bssid', network: 'wifi', source_to_target: { rssi: -57 } },
    ],
  };
  p._slReg = { devices };
  p._hass.callWS = async (msg) => {
    if (msg.type === 'matter/network_topology') return msg.refresh === false ? snapshot : null;
    return {};
  };
  const graph = await p._slMatter();
  assert.equal(graph.topology.peers.size, 2);
  assert.equal(graph.topology.peers.get('b').get('a').rssi, -84);
  const d = { floors: [], loose: [], no_area: devices };
  p._slMap = { matter: graph };
  p._draft.hs_q = 'Device a';
  const map = p._hsConnections(d);
  assert.match(map, /Thread neighbors/);
  assert.match(map, /data-from="a" data-to="b"[^>]+stroke-dasharray="1 5"/);
  assert.doesNotMatch(map, /Device c|Device w|hidden-bssid/);
  p._hsMode = 'list';
  p._draft.hs_q = '';
  const list = p._hsConnections(d);
  assert.match(list, /Thread neighbors · Device b · -65 dBm · LQI 3\/3/);
  assert.match(list, /Wi-Fi access point · -57 dBm/);
  assert.match(list, /Local/);
  assert.doesNotMatch(list, /hidden-bssid|Reported path · Thread/);
  p._hass.callWS = async (msg) => {
    if (msg.type === 'matter/network_topology') throw Error('unsupported');
    return { network_type: 'wifi', available: true };
  };
  p._slMap.matter = await p._slMatter();
  assert.equal(p._slMap.matter.topology, null);
  const fallback = p._hsConnections(d);
  assert.match(fallback, /Thread neighbors · No data/);
  assert.match(fallback, /Wi-Fi/);
  assert.doesNotMatch(fallback, /-65 dBm/);
});

test('House draws only resolved controller links and lists switch ports separately from LAN presence', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  const no_area = [
    { id: 's', name: 'Switch <1>' },
    { id: 'c', name: 'Desk', attachment: { source: 'UniFi', protocol: 'Ethernet', parent: 's', port: 3 } },
    { id: 'f', name: 'Laptop', attachment: { source: 'Freebox', protocol: 'LAN' } },
  ].map(dev => ({ ...dev, status: 'ok', protocols: dev.attachment ? [dev.attachment.protocol] : [] }));
  const d = { floors: [], loose: [], no_area };
  p._draft.hs_q = 'Desk';
  assert.match(p._hsConnections(d), /data-from="s" data-to="c"/);
  p._draft.hs_q = '';
  assert.doesNotMatch(p._hsConnections(d), /data-(from|to)="f"/);
  p._hsMode = 'list';
  const list = p._hsConnections(d);
  assert.match(list, /UniFi · Ethernet · Switch &#60;1&#62; · #3/);
  assert.match(list, /Freebox · LAN/);
});

test('House dependencies search, follow sources, separate area matches and navigate back', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  const data = { nodes: {
    'area:den': { kind: 'area', name: 'Den' },
    'entity:sensor.a': { kind: 'entity', name: 'Meter <A>' },
    'entity:automation.run': { kind: 'automation', name: 'Run', path: '/config/automation/edit/1' },
    'entity:script.desk': { kind: 'script', name: 'Desk' },
    'dashboard:home/views[0].cards[1]': { kind: 'dashboard', name: 'Home', path: '/home/0' },
  }, links: [
    ['area:den','entity:sensor.a','registered'],
    ['entity:sensor.a','entity:automation.run','direct'],
    ['area:den','entity:automation.run','direct'],
    ['area:den','entity:script.desk','direct'],
    ['entity:sensor.a','dashboard:home/views[0].cards[1]','possible'],
  ], incomplete: true };
  p._in = { hsDeps: { at: Date.now(), data } };
  p._render = () => {};
  p._draft.hs_dep_kind = 'script';
  assert.match(p._hsDependencies(), /Desk/);
  assert.doesNotMatch(p._hsDependencies(), /Meter/);
  p._draft.hs_dep_kind = '';
  p._draft.hs_dep_q = 'sensor.a';
  assert.doesNotMatch(p._hsDependencies(), /Desk|Meter <A>/);
  const click = (id) => p._hsClick({ dataset: { id } }, id ? 'hs_dep' : 'hs_dep_back');
  click('entity:sensor.a');
  const detail = p._hsDependencies();
  assert.match(detail, /Incomplete[\s\S]*Meter &#60;A&#62;[\s\S]*Sources · 1[\s\S]*Used by · 1[\s\S]*Possible references · 2/);
  assert.match(detail, /href="\/home\/0"/);
  assert.match(detail, /href="\/config\/automation\/edit\/1"/);
  click('entity:automation.run');
  assert.match(p._hsDependencies(), /Sources · 2/);
  click();
  assert.equal(p._hsDependencies(), detail);
  click();
  assert.doesNotMatch(p._hsDependencies(), /Desk/);
});

test('Dependency previews stop cycles, separate possible matches and limit ID changes to immediate references', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  const focus = 'entity:sensor.input';
  const graph = {
    nodes: Object.fromEntries([focus, 'a', 'b', 'c', 'd', 'e', 'area:den'].map(id => [id, { name: id, kind: 'entity' }])),
    links: [[focus, 'a', 'direct'], [focus, 'b', 'direct'], ['a', 'c', 'direct'], ['b', 'c', 'direct'],
      ['c', focus, 'direct'], [focus, 'd', 'possible'], ['d', 'e', 'direct'], ['area:den', focus, 'registered'],
      ['area:den', 'b', 'direct'], ['area:den', 'e', 'direct']],
  };
  const loss = p._hsPreview(graph, focus, 'loss');
  assert.deepEqual([...loss.direct.keys()], ['a', 'b']);
  assert.deepEqual([...loss.indirect.keys()], ['c']);
  assert.deepEqual([...loss.review.keys()], ['d', 'e']);
  assert.equal(p._hsPreview(graph, 'area:den', 'loss').direct.has(focus), false);
  const rename = p._hsPreview(graph, focus, 'rename');
  assert.equal(rename.indirect.size, 0);
  assert.deepEqual([...rename.review.keys()], ['d']);
  p._in = { hsDeps: { at: Date.now(), data: graph } };
  p._hsTrail = [{ id: focus }];
  p._hsPreviewMode = 'loss';
  assert.match(p._hsDependencies(), /Preview only[\s\S]*Indirect impact · 1/);
  graph.nodes[focus].status = 'missing';
  assert.doesNotMatch(p._hsDependencies(), /data-more="sensor.input"|data-action="hs_preview"/);
});

test('Dependency history restores a later page, preview mode and focused result', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  const source = 'entity:script.callee';
  const nodes = { [source]: { name: 'Callee', kind: 'script' } };
  const links = Array.from({ length: 60 }, (_, i) => {
    const id = 'entity:script.caller_' + String(i).padStart(2, '0');
    nodes[id] = { name: id, kind: 'script' };
    return [source, id, 'service'];
  });
  const graph = { nodes, links, incomplete: true, incomplete_kinds: ['script', 'device'] };
  p._in = { hsDeps: { at: Date.now(), data: graph } };
  let focused = false, centered = false;
  const last = links.at(-1)[1];
  p.shadowRoot.querySelectorAll = () => [{
    dataset: { id: last },
    focus: () => { focused = true; },
    scrollIntoView: ({ block }) => { centered = block === 'center'; },
  }];
  p._render = () => {};
  const run = (action, dataset = {}) => p._hsClick({ dataset }, action);
  run('hs_dep', { id: source });
  run('hs_preview', { mode: 'rename' });
  assert.match(p._hsDependencies(), /Used by · 0/);
  run('hs_preview', { mode: 'loss' });
  assert.match(p._hsDependencies(), /Incomplete · Script · Device[\s\S]*Used by · 60/);
  assert.doesNotMatch(p._hsDependencies(), /caller_59/);
  run('hs_dep_more');
  const expanded = p._hsDependencies();
  assert.match(expanded, /caller_59/);
  run('hs_dep', { id: last });
  run('hs_dep_back');
  assert.equal(p._hsDependencies(), expanded);
  assert.ok(focused && centered);
});

test('Dependency index visits a shared area once and refreshes on a new snapshot', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  const nodes = { 'area:a': { name: 'Room' }, hub: { name: 'Hub' } };
  const links = [['area:a', 'caller', 'direct']];
  for (let i = 0; i < 1000; i++) {
    links.push(['hub', String(i), 'registered'], ['area:a', String(i), 'registered']);
  }
  const graph = { nodes, links };
  const index = p._hsIndex(graph);
  let reads = 0;
  index.targets.get = () => { reads++; return ['caller']; };
  const preview = p._hsPreview(graph, 'hub', 'loss');
  assert.equal(reads, 1);
  assert.equal(preview.direct.size, 1000);
  assert.deepEqual([...preview.review.keys()], ['caller']);
  assert.equal(p._hsPreview({ nodes, links: [] }, 'hub', 'loss').direct.size, 0);
});

test('House compares all selected consumers, follows definite links and avoids an intermediate', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  p._render = () => {};
  const nodes = Object.fromEntries(['hub', 'a', 'b', 'c', 'left', 'right', 'area:den', 'maybe', 'first'].map(id =>
    [id, { name: id === 'hub' ? 'Hub <1>' : id, kind: 'device' }]));
  const links = [['hub','left','registered'], ['hub','right','registered'], ['left','a','direct'],
    ['right','a','service'], ['left','b','direct'], ['hub','c','direct'], ['first','a','direct'],
    ['first','b','direct'], ['a','right','direct'], ['left','left','direct']];
  for (const id of ['a','b','c']) links.push(['area:den',id,'registered'], ['maybe',id,'possible']);
  const graph = { nodes, links };
  p._in = { hsDeps: { at: Date.now(), data: graph } };
  const pick = id => p._hsClick({ dataset: { id } }, 'hs_choose');
  pick('a');
  pick('b');
  assert.deepEqual([...p._hsShared(graph, p._hsSelection).sources].sort(), ['first','hub','left']);
  p._draft.hs_dep_q = 'c';
  pick('c');
  const html = p._hsDependencies();
  assert.match(html, /Shared sources · 1/);
  assert.match(html, /Hub &#60;1&#62;/);
  assert.doesNotMatch(html, /Hub <1>/);
  p._draft.hs_dep_avoid = 'left';
  p._hsDependencies();
  const comparison = p._hsShared(graph, p._hsSelection);
  assert.deepEqual([...comparison.alternatives[0]], ['hub','right','a']);
  assert.equal(comparison.alternatives[1].length, 0);
  assert.equal(comparison.alternatives[2].length, 0);
  assert.deepEqual([...p._hsShared({ nodes, links: [] }, p._hsSelection).sources], []);
  pick('b');
  assert.equal(p._draft.hs_dep_avoid, undefined);
  assert.match(p._hsComparison({ nodes: {}, links: [] }, p._hsSelection), /Not found/);
  assert.deepEqual([...p._hsShared(graph, ['a','a']).sources], []);
});

test('Alternative dependency paths agree with exhaustive simple paths on all four-node directed graphs', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  const ids = ['s','a','b','t'];
  const edges = ids.flatMap(a => ids.filter(b => a !== b).map(b => [a,b]));
  for (let mask = 0; mask < 2 ** edges.length; mask++) {
    const out = new Map(ids.map(id => [id, new Set()]));
    edges.forEach(([a,b], bit) => { if (mask & (1 << bit)) out.get(a).add(b); });
    const paths = ['st','sat','sbt','sabt','sbat'].filter(path =>
      [...path].slice(1).every((node, i) => out.get(path[i]).has(node)));
    const main = p._hsRoutes(out, 's')('t');
    assert.equal(main.length, paths[0]?.length || 0);
    const alt = p._hsAlternative(out, main).join('');
    assert.equal(!!alt, paths.length > 1);
    if (alt) assert.ok(paths.includes(alt) && alt !== main.join(''));
    const bypass = p._hsRoutes(out, 's', 'a')('t').join('');
    assert.equal(bypass, paths.find(path => !path.includes('a')) || '');
  }
});

test('House dependencies show declared integration modes across links, previews and comparison', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  p._render = () => {};
  const graph = {
    nodes: {
      'entity:binary_sensor.auth': { name: 'Authorization', kind: 'entity' },
      'entity:climate.heater': { name: 'Heater', kind: 'entity' },
      'entity:sensor.reserve': { name: 'Power Reserve', kind: 'entity' },
      'entity:automation.boost': { name: 'Boost', kind: 'automation' },
      'entity:sensor.plain': { name: 'Plain', kind: 'entity' },
    },
    links: [
      ['entity:binary_sensor.auth', 'entity:climate.heater', 'registered'],
      ['entity:binary_sensor.auth', 'entity:climate.heater', 'declared_blocking'],
      ['entity:sensor.reserve', 'entity:binary_sensor.auth', 'declared_fallback'],
      ['entity:sensor.plain', 'entity:climate.heater', 'declared'],
      ['entity:sensor.plain', 'entity:automation.boost', 'declared_degraded'],
      ['entity:climate.heater', 'entity:automation.boost', 'direct'],
    ],
  };
  p._in = { hsDeps: { at: Date.now(), data: graph } };
  p._hsClick({ dataset: { id: 'entity:binary_sensor.auth' } }, 'hs_dep');
  const linksHtml = p._hsDependencies();
  assert.match(linksHtml, /Sources · 1[\s\S]*Power Reserve[\s\S]*Declared by integration · Fallback/);
  assert.match(linksHtml, /Used by · 1[\s\S]*Heater[\s\S]*Declared by integration · Blocking/);

  p._hsClick({ dataset: { mode: 'rename' } }, 'hs_preview');
  const renameHtml = p._hsDependencies();
  assert.match(renameHtml, /Used by · 1[\s\S]*Heater[\s\S]*Declared by integration · Blocking/);

  p._hsClick({ dataset: { mode: 'loss' } }, 'hs_preview');
  const lossHtml = p._hsDependencies();
  assert.match(lossHtml, /Used by · 1[\s\S]*Heater[\s\S]*Declared by integration · Blocking/);
  assert.match(lossHtml, /Indirect impact · 1[\s\S]*Boost/);

  p._hsClick({ dataset: { id: 'entity:sensor.plain' } }, 'hs_dep');
  const plainHtml = p._hsDependencies();
  assert.match(plainHtml, /Heater[\s\S]*Declared by integration(?! ·)/);
  assert.match(plainHtml, /Boost[\s\S]*Declared by integration · Degraded operation/);

  const shared = p._hsShared(graph, ['entity:climate.heater', 'entity:automation.boost']);
  assert.ok(shared.sources.includes('entity:sensor.plain'));
  assert.ok(shared.sources.includes('entity:binary_sensor.auth'));
});

test('Dependency search and detail stay fast on a large installation', () => {
  const p = panel({ loaded: true, house: true, modules: [] }, 'house');
  const nodes = {}, links = [];
  for (let d = 0; d < 400; d++) {
    const device = `device:d${d}`;
    nodes[device] = { kind: 'device', name: `Device ${d}`, path: `/config/devices/device/d${d}` };
    links.push([`integration:i${d % 20}`, device, 'registered'], [`area:a${d % 40}`, device, 'registered']);
    for (let e = 0; e < 10; e++) {
      const entity = `entity:sensor.d${d}_${e}`;
      nodes[entity] = { kind: 'entity', name: `Device ${d} sensor ${e}`, path: null };
      links.push([device, entity, 'registered'], [`area:a${d % 40}`, entity, 'registered']);
      if (e % 2 === 0) {
        const card = `dashboard:big/views[${d % 40}].cards[${e}]`;
        nodes[card] = { kind: 'dashboard', name: 'Big', path: `/big/${d % 40}` };
        links.push([entity, card, 'direct']);
      }
    }
  }
  for (let i = 0; i < 20; i++) nodes[`integration:i${i}`] = { kind: 'integration', name: `Hub ${i} · demo` };
  for (let a = 0; a < 40; a++) nodes[`area:a${a}`] = { kind: 'area', name: `Room ${a}` };
  p._in = { hsDeps: { at: Date.now(), data: { nodes, links, incomplete: false } } };
  p._render = () => {};
  const time = (fn) => { const start = performance.now(); const out = fn(); return [performance.now() - start, out]; };
  time(() => p._hsDependencies());  // warm-up
  p._draft.hs_dep_q = 'sensor 7';
  const [search, list] = time(() => p._hsDependencies());
  assert.match(list, /Device 0 sensor 7/);
  p._hsTrail = [{ id: 'area:a3' }];
  const [detail, page] = time(() => p._hsDependencies());
  assert.match(page, /Room 3/);
  const [preview] = time(() => p._hsPreview(p._in.hsDeps.data, 'integration:i3', 'loss'));
  console.log(`${Object.keys(nodes).length} nodes, ${links.length} links: search ${search.toFixed(0)} ms, detail ${detail.toFixed(0)} ms, removal preview ${preview.toFixed(0)} ms`);
  // Generous bounds for a slow runner: one render each, per keystroke for the search.
  assert.ok(search < 500 && detail < 1000 && preview < 1000);
});

test('Outages: incidents, an unfolded one with its log and the Sentinel, and the House history', () => {
  const p = panel({ loaded: true, outages: true, house: true, modules: ['watchdog', 'logs'] }, 'outages');
  p._render = () => {};
  assert.ok(p._tabs().includes('outages'));
  const at = (m) => new Date(Date.UTC(2026, 11, 19, 8, m)).toISOString();
  const dev = (id, name, down, up = null) => ({ id, name, area: null, integration: 'zha', entry_id: 'z', down, up });
  const shared = {
    id: 'a', kind: 'shared', start: at(0), end: null, ongoing: true, spread: 20, first: 'd1', repeats: 3, first_times: 3, plug: null,
    devices: [dev('d1', 'Kitchen plug <1>', at(0)), dev('d2', 'Hall bulb', at(0))],
    upstream: { id: 'c', name: 'Coordinator', count: 2, behind: 9 },
    integration: { domain: 'zha', title: 'Zigbee', count: 2, total: 31 },
    logs: [{ level: 'ERROR', count: 3, message: 'MAC_NO_ACK', first: at(0), last: at(1) }],
    sentinel: { on: true, actions: [], rules: [{ device_id: 'd1', name: 'Kitchen plug', delay: 900, threshold: 4, offline: 2, due: at(15), paused: false }] },
  };
  const tv = { ...shared, id: 'b', kind: 'powered_off', ongoing: false, end: at(30), devices: [dev('t', 'TV', at(0), at(30))], plug: { switch: 'switch.tv', name: 'TV plug' }, logs: [], sentinel: { on: true, actions: [], rules: [] }, first_times: 1 };
  p._in = { ou: { at: Date.now(), data: { available: true, days: 7, window: 60, read: at(10), total: 2, incidents: [shared, tv] } } };
  let html = p._outages();
  assert.match(html, /2 devices went offline together/);
  assert.match(html, /TV · TV plug off on purpose/);
  assert.doesNotMatch(html, /oudetail/);
  p._ouClick({ dataset: { id: 'a' } }, 'ou_pick');
  html = p._outages();
  assert.match(html, /Kitchen plug &#60;1&#62;/);
  assert.match(html, /2 of 2 route through it/);
  assert.match(html, /3 × error/);
  assert.match(html, /waits: 2 offline, 4 needed for a shared gateway/);
  p._in.ou.data = { available: false, days: 7, window: 60, incidents: [], total: 0 };
  assert.match(p._outages(), /recorder/);
  p._in['ou_dev:d1'] = { at: Date.now(), data: { available: true, days: 7, since: at(0), now: at(10), spells: [{ down: at(1), up: at(2) }], disconnects: 1, availability: 99.9, last_reading: at(9), first_times: 2, incident: 'a', peers: [{ id: 'd2', name: 'Hall bulb', after: 20 }], peers_total: 1 } };
  const history = p._ouHistory('d1');
  assert.match(history, /Hall bulb · \+20 s/);
  assert.match(history, /It went offline first 2 times/);
  assert.match(history, /data-action="ou_open" data-id="a"/);
});

test('house inventory: table columns, sort, sub-rows, YAML/server rows, CSV export, print & batteries print', async () => {
  const p = panel({
    loaded: true,
    house: true,
    modules: ['batteries'],
    tabs: ['batteries', 'house'],
    batteries: {
      threshold: 20,
      batteries: [
        { entity_id: 'sensor.hall_batt', device_id: 'plug1', name: 'Hall Sensor', area: 'Hall', battery_type: 'CR2032', level: 15, low: true },
      ],
    },
  }, 'house');
  p._render = () => {};
  const houseData = {
    counts: { floors: 1, areas: 1, devices: 1, entities: 3, unreachable: 0, battery: 1, no_area: 0, hubs: 0 },
    floors: [
      {
        id: 'f1',
        name: 'Ground',
        level: 0,
        devices: 1,
        areas: [
          {
            id: 'a1',
            name: 'Hall',
            devices: [
              {
                id: 'plug1',
                name: 'Hall Relay',
                manufacturer: 'Shelly',
                model: 'Pro 2PM',
                integration: 'shelly',
                protocols: ['Wi-Fi'],
                ip: '192.168.1.40',
                mac: 'AA:BB:CC:DD:EE:01',
                status: 'ok',
                battery: 15,
                temp: 31.4,
                internet_switch: 'switch.hall_internet',
                channels: [
                  { id: 'plug1~switch.ch1', name: 'Channel 1', domain: 'switch', entity_id: 'switch.ch1', online: true, last_seen: '2026-12-18T08:00:00Z' },
                ],
                domains: ['shelly'],
                entities: ['switch.ch1'],
              },
            ],
          },
        ],
      },
    ],
    loose: [],
    no_area: [],
    server_ip: '192.168.1.10',
    yaml_entities: [
      { id: 'modbus~sensor.grid', entity_id: 'sensor.grid', name: 'Grid Meter', domain: 'sensor', integration: 'modbus', area: 'Garage', online: true },
    ],
    docs: {
      notes: { plug1: { t: 'Breaker B2', ts: '2026-12-18T07:00:00Z' } },
      photos: {},
      manuals: {},
      ai: false,
    },
  };
  p._in = { hs: { at: Date.now(), data: houseData } };
  p._hass = { ...p._hass, states: { 'switch.hall_internet': { state: 'on' } }, entities: { 'sensor.hall_batt': { device_id: 'plug1' } } };

  // Switch to Inventory view
  await p._hsClick({ dataset: { view: 'inventory' } }, 'hs_view');
  const html = p._house();
  assert.match(html, /table class="hsinv"/);
  assert.match(html, /Hall Relay/);
  assert.match(html, /Grid Meter/);
  assert.match(html, /192\.168\.1\.10/);
  assert.match(html, /Breaker B2/);
  assert.doesNotMatch(html, /Channel 1/);

  // Expand sub-rows
  await p._hsClick({ dataset: { id: 'plug1' } }, 'hs_inv_kids');
  assert.match(p._house(), /Channel 1/);

  // Sub-modals (note / ip) and column editor toggle
  await p._hsClick({ dataset: { id: 'plug1' } }, 'hs_inv_note');
  assert.match(p._house(), /hs_note_text/);
  await p._hsClick({ dataset: {} }, 'hs_sub_close');
  await p._hsClick({ dataset: {} }, 'hs_inv_edit');
  assert.match(p._house(), /data-tgt="print">Printout/);

  // CSV generation includes Hall Relay, Server, and Grid Meter
  const rows = p._invRows(houseData);
  assert.ok(rows.some((r) => r.ip === '192.168.1.10'));
  assert.ok(rows.some((r) => r.integration === 'modbus'));

  // Batteries view includes Print / PDF alongside Export CSV
  p._tab = 'batteries';
  const battHtml = p._batteries();
  assert.match(battHtml, /data-action="batt_csv"/);
  assert.match(battHtml, /data-action="batt_print"/);
  assert.doesNotThrow(() => p._battPrint());
});

test('network health (4.23.0): weak links, busy parents, dead, slow and far nodes, unreachable, what is not told', () => {
  const zha = shNetHealth({
    source: 'zha',
    nodes: [
      { id: 'c', name: 'Coordinator', role: 'coordinator' },
      { id: 'r', name: 'Plug', role: 'router', parent: 'c', available: true },
      { id: 'e1', name: 'Door', role: 'end', parent: 'r', lqi: 30, available: true },
      { id: 'e2', name: 'Window', role: 'end', parent: 'c', lqi: 200, available: true, unlinked: true },
      ...Array.from({ length: 20 }, (_, i) => ({ id: `x${i}`, name: `Bulb ${i}`, role: 'end', parent: 'r', lqi: 120, available: true })),
    ],
    links: [{ a: 'r', b: 'e1', lqi: 30 }, { a: 'c', b: 'r', lqi: 210 }],
  });
  assert.deepEqual(JSON.parse(JSON.stringify(zha.found.map((f) => f.code))), ['weak_links', 'weak_devices', 'busy_routers', 'unlinked']);
  assert.equal(zha.found[0].items[0], 'Plug ↔ Door · LQI 30');
  assert.equal(zha.found[2].items[0], 'Plug · 21');
  assert.deepEqual(JSON.parse(JSON.stringify(shNetHealth({ source: 'z2m', nodes: [], links: [] }).notes)), ['na_z2m_routes']);
  const zw = shNetHealth({
    source: 'zwave',
    nodes: [
      { id: 'c', role: 'coordinator', name: 'Stick' },
      { id: 'a', role: 'end', name: 'Lock', rssi: -88, zwave: { status: 'alive', rtt: 700 }, observedPath: ['Stick', 'R1', 'R2', 'R3', 'Lock'] },
      { id: 'b', role: 'end', name: 'Siren', zwave: { status: 'dead' } },
    ],
  });
  assert.deepEqual(JSON.parse(JSON.stringify(zw.found.map((f) => f.code))), ['dead', 'weak_devices', 'slow', 'many_hops']);
  assert.equal(zw.found[3].items[0], 'Lock · 3');
  const matter = shNetHealth({ source: 'matter', thread: null, nodes: [{ id: 'h', role: 'hub', hub: 'thread' }, { id: 'p', role: 'end', name: 'Plug', available: false }] });
  assert.deepEqual(JSON.parse(JSON.stringify(matter.found.map((f) => f.code))), ['unreachable']);
  assert.deepEqual(JSON.parse(JSON.stringify(matter.notes)), ['na_matter_signal', 'na_thread']);
  // In the view: the card, the Thread networks
  const p = new SystemHubPanel();
  p._hass = { language: 'en', localize };
  p._localize = localize;
  p._state = { loaded: true };
  const html = p._slHealth({ source: 'matter', nodes: [{ id: 'p', role: 'end', name: 'Plug', available: true }], thread: [{ network_name: 'MyHome', channel: 15, pan_id: 'ABCD', preferred: true }] });
  assert.match(html, /Network health[\s\S]*Nothing to report[\s\S]*Thread networks[\s\S]*MyHome[\s\S]*Channel 15 · PAN ABCD[\s\S]*Preferred/);
});

test('house troubleshoot, Zigbee: a read of the Basic cluster, a reconfiguration waited for to its end', async () => {
  const p = panel({ loaded: true, house: true, tabs: ['house'] }, 'house');
  p._busy = {};
  p._render = () => {};
  p._inLoad = async () => {};
  const ieee = '00:11:22:33:44:55:66:77';
  p._in = {
    'ts:z1': {
      at: Date.now(),
      data: {
        steps: [
          { id: 'zha_read', kind: 'check', zha: { ieee } },
          { id: 'zha_reconfigure', kind: 'deep', subscribe: { type: 'zha/devices/reconfigure', ieee } },
        ],
        reload_shared: 0,
        history: [],
      },
    },
  };
  const html = p._tsSection({ id: 'z1', name: 'Plug' });
  assert.match(html, /data-step="zha_read"[^>]*>[\s\S]*?Ping/);
  assert.match(html, /data-step="zha_reconfigure"[^>]*>[\s\S]*?Reconfigure/);
  const sent = [];
  let value = '3';
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    if (msg.type === 'zha/devices/clusters') return [{ id: 6, type: 'in', endpoint_id: 1 }, { id: 0, type: 'in', endpoint_id: 11 }];
    if (msg.type === 'zha/devices/clusters/attributes/value') return value;
    return {};
  };
  await p._tsRun('z1', 'zha_read');
  assert.deepEqual(sent[1], { type: 'zha/devices/clusters/attributes/value', ieee, endpoint_id: 11, cluster_id: 0, cluster_type: 'in', attribute: 0 });
  assert.equal(sent[2].result, 'ok');
  value = 'None';
  await p._tsRun('z1', 'zha_read');
  assert.equal(sent.at(-1).result, 'no_answer');
  // The reconfiguration: one bind refused, then done
  p._hass.connection = {
    subscribeMessage: async (cb, msg) => {
      assert.deepEqual(JSON.parse(JSON.stringify(msg)), { type: 'zha/devices/reconfigure', ieee });
      cb({ type: 'zha_channel_bind', zha_channel_msg_data: { cluster_name: 'on_off', success: true } });
      cb({ type: 'zha_channel_bind', zha_channel_msg_data: { cluster_name: 'electrical_measurement', success: false } });
      cb({ type: 'zha_channel_configure_reporting', zha_channel_msg_data: {} });
      cb({ type: 'zha_channel_cfg_done' });
      return () => {};
    },
  };
  await p._tsRun('z1', 'zha_reconfigure');
  assert.equal(sent.at(-1).result, 'failed');
  assert.equal(sent.at(-1).error, 'not bound: electrical_measurement');
});

test('house troubleshoot: steps, a deeper step asked for first, outcomes, a reload not offered', async () => {
  const p = panel({ loaded: true, house: true, tabs: ['house'] }, 'house');
  p._busy = {};
  p._render = () => {};
  const at = new Date().toISOString();
  p._in = {
    'ts:d1': {
      at: Date.now(),
      data: {
        steps: [{ id: 'refresh', kind: 'check' }, { id: 'reload', kind: 'deep' }],
        reload_shared: 0,
        down: 1,
        total: 2,
        history: [
          { at, step: 'refresh', result: 'still_down', before: 1, after: 1, total: 2 },
          { at, step: 'reload', result: 'failed', error: 'busy' },
          { at, step: 'refresh', result: 'recovered', before: 2, after: 0, total: 2 },
        ],
      },
    },
  };
  const d = { id: 'd1', name: 'Plug' };
  const html = p._tsSection(d);
  assert.match(html, /Troubleshoot/);
  assert.match(html, /data-action="ts_run" data-device="d1" data-step="refresh"/);
  assert.match(html, /1 of 2 entities still unavailable/);
  assert.match(html, /failed: busy/);
  assert.match(html, /back: 2 entities available again/);
  // A deeper step is asked for first, a check runs at once
  p._tsClick({ dataset: { device: 'd1', step: 'reload' } }, 'ts_run');
  assert.match(p._tsSection(d), /Reload the integration of Plug\?/);
  p._tsClick({ dataset: {} }, 'ts_cancel');
  assert.doesNotMatch(p._tsSection(d), /alertdialog/);
  const sent = [];
  p._hass.callWS = async (msg) => {
    sent.push(msg.type);
    return {};
  };
  p._inLoad = async () => {};
  await p._tsClick({ dataset: { device: 'd1', step: 'refresh' } }, 'ts_run');
  assert.deepEqual(sent, ['system_hub/troubleshoot_run']);
  // A Matter ping goes through Matter, its outcome kept here
  p._in['ts:d1'].data.steps = [{ id: 'matter_ping', kind: 'check', ws: { type: 'matter/ping_node', device_id: 'd1' } }];
  const recorded = [];
  p._hass.callWS = async (msg) => {
    if (msg.type === 'matter/ping_node') return { 'fd00::1': false };
    recorded.push(JSON.parse(JSON.stringify(msg)));
    return {};
  };
  await p._tsRun('d1', 'matter_ping');
  assert.equal(recorded[0].result, 'no_answer');
  // Shared with other devices: no reload, the count says why
  p._in['ts:d1'].data = { steps: [{ id: 'refresh', kind: 'check' }], reload_shared: 3, history: [] };
  assert.match(p._tsSection(d), /also restart 3 other devices/);
});

test('logs debug sessions: start, a session running with its end, one ended, a refusal in words', async () => {
  const p = panel({ loaded: true, modules: ['logs'], tabs: ['logs'], logs: { error_threshold: 10, ignored_messages: [] } }, 'logs');
  p._busy = {};
  p._messages = {};
  p._draft = {};
  p._render = () => {};
  p._hass.config = { components: ['zha', 'esphome', 'sensor.esphome'] };
  p._integrationName = (d) => ({ zha: 'Zigbee Home Automation', esphome: 'ESPHome' })[d] || d;
  const ends = new Date(Date.now() + 600000).toISOString();
  p._in = {
    dbg: {
      at: Date.now(),
      data: {
        max_minutes: 120,
        running: [{ domain: 'zha', loggers: ['bellows', 'homeassistant.components.zha'], started: ends, ends, ended: null, reason: null, lines: 42, dropped: false, restored: {} }],
        done: [{ domain: 'esphome', loggers: ['aioesphomeapi'], started: ends, ends, ended: ends, reason: 'time_up', lines: 20000, dropped: true, restored: {} }],
      },
    },
  };
  const html = p._dbgCard();
  assert.match(html, /Debug sessions/);
  assert.match(html, /<option value="zha" disabled>Zigbee Home Automation/);
  assert.doesNotMatch(html, /sensor\.esphome/);
  assert.match(html, /until .* · 42 lines/);
  assert.match(html, /ended at .*, time up · 20000 lines · the oldest dropped/);
  assert.match(html, /data-action="dbg_stop" data-domain="zha"/);
  assert.match(html, /data-action="dbg_report" data-domain="esphome"/);
  const sent = [];
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    if (msg.type === 'system_hub/debug_start') throw { code: 'running' };
    return p._in.dbg.data;
  };
  p._draft.dbg_minutes = '30';
  await p._dbgClick({ dataset: { domain: 'zha' } }, 'dbg_start');
  assert.deepEqual(sent[0], { type: 'system_hub/debug_start', domain: 'zha', minutes: 30 });
  assert.match(p._dbgCard(), /A session already runs for this integration/);
  await p._dbgClick({ dataset: { domain: 'zha' } }, 'dbg_stop');
  assert.equal(sent.filter((m) => m.type !== 'config_entries/get')[1].type, 'system_hub/debug_stop');
});

test('logs debug sessions, more sources: an ESPHome device, an MQTT topic, retained messages previewed then cleared', async () => {
  const p = panel({ loaded: true, modules: ['logs'], tabs: ['logs'], logs: { error_threshold: 10, ignored_messages: [] } }, 'logs');
  p._busy = {};
  p._messages = {};
  p._draft = {};
  p._render = () => {};
  p._hass.config = { components: ['esphome', 'mqtt'] };
  const ends = new Date(Date.now() + 600000).toISOString();
  p._in = {
    dbg_esp: { at: Date.now(), data: [{ entry_id: 'E1', title: 'garage-sensor', state: 'loaded' }, { entry_id: 'E2', title: 'off', state: 'setup_retry' }] },
    dbg: {
      at: Date.now(),
      data: {
        max_minutes: 120,
        running: [{ domain: 'mqtt:zigbee2mqtt/#', kind: 'mqtt', label: 'zigbee2mqtt/#', loggers: [], started: ends, ends, ended: null, reason: null, lines: 3, dropped: false, restored: {} }],
        done: [],
      },
    },
  };
  let html = p._dbgCard();
  assert.match(html, /data-action="dbg_kind" data-kind="esphome"/);
  assert.match(html, /zigbee2mqtt\/#[\s\S]*?MQTT topic/);
  assert.match(html, /Retained messages/);
  p._dbgClick({ dataset: { kind: 'esphome' } }, 'dbg_kind');
  html = p._dbgCard();
  assert.match(html, /<option value="E1">garage-sensor/);
  assert.doesNotMatch(html, /value="E2"/);
  const sent = [];
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    if (msg.type === 'system_hub/mqtt_retained') return { filter: 'zigbee2mqtt/#', messages: [{ topic: 'zigbee2mqtt/old_plug', payload: '{}', size: 2 }], truncated: false };
    if (msg.type === 'system_hub/mqtt_retained_clear') return { cleared: ['zigbee2mqtt/old_plug'] };
    return p._in.dbg.data;
  };
  await p._dbgClick({ dataset: { kind: 'esphome', target: 'E1' } }, 'dbg_source');
  assert.deepEqual(sent.at(-1), { type: 'system_hub/debug_source_start', kind: 'esphome', target: 'E1', minutes: 15 });
  p._draft.dbg_ret_topic = 'zigbee2mqtt/#';
  await p._dbgClick({ dataset: {} }, 'dbg_ret_read');
  assert.match(p._dbgRetained(), /zigbee2mqtt\/old_plug/);
  p._dbgClick({ dataset: {} }, 'dbg_ret_ask');
  assert.match(p._dbgRetained(), /Clear the 1 retained messages under zigbee2mqtt\/#\?/);
  await p._dbgClick({ dataset: {} }, 'dbg_ret_clear');
  assert.deepEqual(sent.at(-1), { type: 'system_hub/mqtt_retained_clear', topic: 'zigbee2mqtt/#', topics: ['zigbee2mqtt/old_plug'] });
  assert.match(p._dbgRetained(), /1 retained messages cleared/);
});

test('status tab: a suggestion for the device that writes the most, and the one given-up integration tried again', () => {
  const state = {
    loaded: true,
    modules: ['database', 'watchdog'],
    tabs: ['status', 'database', 'watchdog'],
    database: { max_size: 2000 },
    watchdog: { unavailable: [{ title: 'Printer', entry_id: 'e2', gave_up: true }], max_reloads: 5 },
  };
  const p = panel(state, 'status');
  p._db = { data: { size: 1000, keep_days: 10, total_day: 41250, top: [{ device_id: 'd1', name: 'Linky', count: 23040, entities: [{ entity_id: 'sensor.papp', excluded: false }] }] } };
  let html = p._content();
  assert.match(html, /<ha-card class="list stsug">[\s\S]*?Leave Linky out of the recorder\?[\s\S]*?56 % of the states written[\s\S]*?data-action="st_open" data-tab="database">Advised configuration/);
  // The Sentinel's row: Try again first, View after it
  assert.match(html, /data-action="watchdog_reset:e2"[\s\S]*?Try again[\s\S]*?data-action="st_open" data-tab="watchdog"/);
  // Under a quarter of the states: no suggestion
  p._db.data.top[0].count = 4000;
  html = p._content();
  assert.doesNotMatch(html, /stsug/);
});

test('house troubleshoot, reach: the device itself on the local network, answered or not', async () => {
  const p = panel({ loaded: true, house: true, tabs: ['house'] }, 'house');
  p._busy = {};
  p._render = () => {};
  const at = new Date().toISOString();
  p._in = {
    'ts:d2': {
      at: Date.now(),
      data: {
        steps: [{ id: 'reach', kind: 'check', address: '192.168.1.40:80' }, { id: 'refresh', kind: 'check' }],
        reload_shared: 0,
        down: 0,
        total: 2,
        history: [
          { at, step: 'reach', result: 'no_answer', address: '192.168.1.40:80', after: 2, total: 2 },
          { at, step: 'reach', result: 'ok', address: '192.168.1.40:80', ms: 14, after: 0, total: 2 },
        ],
      },
    },
  };
  const html = p._tsSection({ id: 'd2', name: 'Plug' });
  assert.match(html, /data-step="reach"[\s\S]*?Reach/);
  assert.match(html, /no answer at 192\.168\.1\.40:80 · 2 of 2 entities still unavailable/);
  assert.match(html, /answered at 192\.168\.1\.40:80 in 14 ms/);
  const sent = [];
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    return msg.type === 'system_hub/troubleshoot' ? p._in['ts:d2'].data : {};
  };
  await p._tsClick({ dataset: { device: 'd2', step: 'reach' } }, 'ts_run');
  assert.deepEqual(sent[0], { type: 'system_hub/troubleshoot_run', device_id: 'd2', step: 'reach' });
});

test('an open plug or exclusion form is not drawn again by the refresh, so its picker list stays (#320)', () => {
  let drawn = 0;
  const settings = panel({ loaded: true }, 'settings');
  settings._render = () => drawn++;
  settings._idleRender();
  assert.equal(drawn, 1);
  settings._pwState().edit = 'new';
  settings._idleRender();
  assert.equal(drawn, 1);
  settings._pwState().edit = null;
  settings._idleRender();
  assert.equal(drawn, 2);
  const silent = panel({ loaded: true }, 'silent');
  silent._render = () => drawn++;
  silent._wt().exAdd = true;
  silent._idleRender();
  assert.equal(drawn, 2);
});

test('house: an attic is under the roof of a house open there, else a room over every floor; on no floor it is in the house too', () => {
  const p = panel({ loaded: true, modules: [], tabs: [], house: true }, 'house');
  const area = (kind) => ({ id: kind, name: kind, kind, devices: [{ id: `${kind}_light`, name: 'Light', kind: 'light', status: 'ok', entity: 'light.x' }] });
  const floors = [
    { id: 'up', name: 'Up', level: 1, areas: ['bedroom', 'attic'].map(area) },
    { id: 'low', name: 'Low', level: 0, areas: ['living', 'kitchen'].map(area) },
  ];
  assert.equal(p._hsLevels(floors, 4).map((l) => l.areas.map((a) => a.id).join(' ')).join(' / '), 'attic / bedroom / living kitchen');
  for (const [style, loft] of Object.entries({ juju35: true, country: true, chalet: true, coastal: false, modern: false, apartment: false, cabin: false })) {
    p._state.house_style = style;
    const rooms = [...p._hsCut(floors).matchAll(/class="hsroom([^"]*)"[^>]*data-id="(\w+)"/g)];
    assert.deepEqual(rooms.map((m) => m[2]), ['attic', 'bedroom', 'living', 'kitchen'], style);
    assert.deepEqual(rooms.map((m) => / loft/.test(m[1])), [loft, false, false, false], style);
  }
  const plan = p._hsPlan({ floors: [floors[1]], loose: ['attic', 'garden'].map(area), no_area: [] });
  assert.match(plan, /class="hsroom[^"]*"[^>]*data-id="attic"/);
  assert.equal(plan.match(/data-id="attic"/g).length, plan.match(/data-id="living"/g).length);
});

test('house: a crowded floor over several rows, the basement in the ground, every style drawn with ids of its own', () => {
  const p = panel({ loaded: true, modules: [], tabs: [], house: true }, 'house');
  const kinds = ['living', 'kitchen', 'bedroom', 'kids', 'bathroom', 'toilet', 'office', 'hall', 'garage', 'cellar', 'balcony', 'castle'];
  const area = (kind) => ({ id: kind, name: kind, kind, devices: [{ id: `${kind}_light`, name: 'Light', kind: 'light', status: 'ok', entity: 'light.x' }] });
  const floors = [
    { id: 'up', name: 'Up', level: 0, areas: kinds.slice(0, 9).map(area) },
    { id: 'low', name: 'Low', level: -1, areas: kinds.slice(9).map(area) },
  ];
  const levels = p._hsLevels(floors, 4);
  assert.deepEqual(levels.map((l) => l.areas.length), [3, 3, 3, 3]);
  assert.deepEqual(levels.map((l) => l.under), [false, false, false, true]);
  assert.deepEqual(p._hsLevels(floors.toReversed(), 4).map((l) => l.under), [false, false, false, false]);
  for (const style of ['juju35', 'country', 'modern', 'apartment', 'chalet', 'coastal', 'cabin', 'castle']) {
    p._state.house_style = style;
    const html = p._hsCut(floors) + p._hsArt.svg;
    assert.equal(html.match(/class="hsroom/g).length, 12, style);
    assert.doesNotMatch(html, /NaN|undefined/, style);
    const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map((m) => m[1]);
    for (const id of new Set([...html.matchAll(/url\(#([^)]+)\)/g)].map((m) => m[1]))) assert.ok(ids.includes(id), `${style}: ${id}`);
  }
  // Its drawing is parsed once, then kept as the same element while it does not change
  const draw = () => {
    p._hsCut(floors);
    let shown;
    const spot = { firstElementChild: {}, replaceWith: (el) => (shown = el) };
    p._hsKeepArt({ querySelector: () => spot });
    return [shown, spot.innerHTML];
  };
  const [first] = draw();
  assert.deepEqual(draw(), [first, undefined]);
  p._state.house_style = 'chalet';
  assert.notEqual(draw()[0], first);
  // By night, the walls and the roof of every house are darkened, not only its rooms
  p._state.house_style = 'apartment';
  p._hsNight = () => true;
  p._hsCut(floors);
  assert.doesNotMatch(p._hsArt.svg.replace(/<defs>.*?<\/defs>/gs, '').replace(/<svg x=.*<\/svg>(?=.*<\/svg>)/s, ''), /#(?:f[0-9a-f]){3}"/i);
  // The style picked in Settings → Display
  p._render = () => {};
  p._state.house_style = 'country';
  assert.match(p._settingsHouse(), /data-value="country" aria-pressed="true"/);
  p._draft.house_style = 'cabin';
  assert.match(p._settingsHouse(), /data-value="cabin" aria-pressed="true"/);
});

test('house: its data drawn on the tab open once they are in, asked for from Settings or not', async () => {
  const p = panel({ loaded: true, modules: [], tabs: [] }, 'settings');
  let answer;
  let drawn = 0;
  p._render = () => drawn++;
  Object.defineProperty(p, 'isConnected', { value: true });
  p._hass.callWS = () => new Promise((resolve) => (answer = resolve));
  p._rmSettings();
  p._tab = 'house';
  answer({ floors: [], loose: [], no_area: [] });
  await new Promise((resolve) => setTimeout(resolve));
  assert.equal(drawn, 1);
});

test('settings: the illustration of a room is picked, kept as a draft, then set back to automatic', () => {
  const p = panel({ loaded: true, modules: [], tabs: [], house_rooms: { attic: 'office' } }, 'settings');
  p._render = () => {};
  p._onceDrawn = () => {};
  const area = (id, told) => ({ id, name: id, kind: told || 'living', told, devices: [] });
  p._in = { hs: { at: Date.now(), data: { floors: [{ id: 'up', name: 'Up', areas: [area('suite', null), area('attic', 'attic')] }], loose: [area('garden', 'garden')], no_area: [] } } };
  const row = (id) => p._rmRow(p._rmAreas().find((a) => a.id === id), false, false, 'inside');
  assert.match(row('suite'), /Not recognised/);
  for (const id of ['garden', 'attic']) assert.doesNotMatch(row(id), /Not recognised/);
  assert.match(row('attic'), />Office · change</);
  const click = (action, id) => p._rmClick({ dataset: { id } }, action);
  click('rm_open', 'suite');
  // Every illustration once, as a picture whose drawing is well formed
  const html = p._rmDialog();
  assert.equal(html.match(/data-action="rm_pick"/g).length, 30);
  for (const [, uri] of html.matchAll(/src="data:image\/svg\+xml,([^"]+)"/g)) {
    const svg = decodeURIComponent(uri);
    assert.doesNotMatch(svg, /NaN|undefined/);
    for (const [tag] of svg.matchAll(/<\w[^>]*>/g)) {
      const names = [...tag.matchAll(/\s([\w:-]+)="/g)].map((m) => m[1]);
      assert.equal(new Set(names).size, names.length, tag);
    }
  }
  click('rm_pick', 'guest');
  click('rm_close');
  assert.equal(p._draft.house_rooms, undefined);
  click('rm_open', 'suite');
  click('rm_pick', 'guest');
  click('rm_apply');
  assert.equal(JSON.stringify(p._draft.house_rooms), '{"attic":"office","suite":"guest"}');
  assert.equal(p._rmKind(p._rmAreas()[0]), 'guest');
  // Back to what is saved: nothing left to save
  click('rm_open', 'suite');
  click('rm_pick', '');
  click('rm_apply');
  assert.equal(p._draft.house_rooms, null);
  click('rm_auto_all');
  assert.equal(JSON.stringify(p._draft.house_rooms), '{}');
});

test('house: a cellar on no floor is in the basement, a room is put there or out of it, ordered and left out', () => {
  const p = panel({ loaded: true, modules: [], tabs: [], house: true }, 'house');
  const area = (kind) => ({ id: kind, name: kind, kind, told: kind, devices: [{ id: `${kind}_light`, name: 'Light', kind: 'light', status: 'ok', entity: 'light.x' }] });
  const data = { floors: [{ id: 'low', name: 'Low', level: 0, areas: ['kitchen', 'living', 'office'].map(area) }], loose: ['cellar', 'garden'].map(area), no_area: [] };
  const drawn = (more) => {
    Object.assign(p._state, { house_basement: {}, house_order: [], house_hidden: [], ...more });
    return p._hsLevels(data.floors, 4, data.loose).map((l) => `${l.under ? '_' : ''}${l.areas.map((a) => a.id).join(' ')}`).join(' / ');
  };
  assert.equal(drawn({}), 'kitchen living office / _cellar');
  assert.equal(drawn({ house_basement: { office: true, cellar: false } }), 'kitchen living cellar / _office');
  assert.equal(drawn({ house_order: ['office', 'living'] }), 'office living kitchen / _cellar');
  // Where such a room can't be, the choice is ignored; everything underground, then nothing in the house
  assert.equal(drawn({ house_basement: { kitchen: true, living: 'outside', office: true } }), 'kitchen living / _office cellar');
  assert.equal(p._hsLevels([{ ...data.floors[0], areas: [area('office')] }], 4, data.loose).map((l) => `${l.under ? '_' : ''}${l.areas.map((a) => a.id).join(' ')}`).join(' / '), '_office cellar');
  p._state.house_hidden = ['living', 'garden'];
  const plan = p._hsPlan(data);
  assert.doesNotMatch(plan, /data-id="(living|garden)"/);
  assert.match(plan, /data-id="cellar"/);
  p._state.house_hidden = ['living', 'garden', 'kitchen', 'office', 'cellar'];
  assert.doesNotMatch(p._hsPlan(data), /NaN|undefined/);

  // A cellar in the house is not said to be outside
  p._state.house_hidden = [];
  assert.equal(p._hsLoose(data).map((a) => a.id).join(), 'garden');
  p._hsOpen = 'cellar';
  assert.doesNotMatch(p._hsRoomDialog(data), /Outdoors/);
  p._hsOpen = 'garden';
  assert.match(p._hsRoomDialog(data), /Outdoors/);
  // A room taken out of the basement stays on the ground floor, all the others of that floor left out
  const up = { id: 'up', name: 'Up', level: 1, areas: [area('bedroom')] };
  Object.assign(p._state, { house_basement: { cellar: false }, house_hidden: ['kitchen', 'living', 'office'] });
  assert.equal(p._hsLevels([up, ...data.floors], 4, data.loose).map((l) => l.areas.map((a) => a.id).join()).join(' / '), 'bedroom / cellar');

  // The same in the settings, as a draft
  Object.assign(p._state, { house_basement: {}, house_order: [], house_hidden: [] });
  p._render = () => {};
  p._onceDrawn = () => {};
  p._in = { hs: { at: Date.now(), data } };
  const click = (action, id) => p._rmClick({ dataset: { id } }, action);
  click('rm_right', 'kitchen');
  assert.equal(JSON.stringify(p._draft.house_order), '["living","kitchen","office","cellar","garden"]');
  click('rm_show', 'office');
  assert.equal(JSON.stringify(p._draft.house_hidden), '["office"]');
  assert.match(p._rmSettings(), /Left out<\/h3>[\s\S]*class="rmback" data-action="rm_show" data-id="office"/);
  click('rm_show', 'office');
  assert.equal(p._draft.house_hidden, null);
  assert.match(p._rmSettings(), /data-id="cellar" data-place="basement" aria-pressed="true"/);
  p._rmClick({ dataset: { id: 'cellar', place: 'inside' } }, 'rm_place');
  assert.equal(JSON.stringify(p._draft.house_basement), '{"cellar":false}');
  assert.match(p._rmSettings(), /data-id="cellar" data-place="inside" aria-pressed="true"/);
  p._rmClick({ dataset: { id: 'office', place: 'outside' } }, 'rm_place');
  assert.match(p._rmSettings(), /Outdoors<\/h3>[\s\S]*data-id="office" data-place="outside" aria-pressed="true"/);
  p._rmClick({ dataset: { id: 'office', place: 'inside' } }, 'rm_place');
  // Only the places such a room can have; no buttons with a single one
  const places = (id) => [...p._rmSettings().matchAll(new RegExp(`data-id="${id}" data-place="(\\w+)"`, 'g'))].map((m) => m[1]).join();
  assert.deepEqual(['kitchen', 'living', 'office', 'cellar', 'garden'].map(places), ['inside,outside', '', 'inside,basement,outside', 'inside,basement', '']);
  // A room nothing tells goes anywhere; one of a floor under the ground stays there
  data.floors[0].areas.push({ ...area('living'), id: 'den', told: null });
  data.floors.push({ id: 'deep', name: 'Deep', level: -1, areas: [{ ...area('kitchen'), id: 'cook' }] });
  assert.deepEqual([places('den'), places('cook')], ['inside,basement,outside', 'inside,basement,outside']);
  assert.match(p._rmSettings(), /data-id="cook" data-place="basement" aria-pressed="true"/);
  data.floors[0].areas.pop();
  data.floors.pop();
  // The place it has changes nothing; the one it goes to by itself is not kept
  p._rmClick({ dataset: { id: 'cellar', place: 'basement' } }, 'rm_place');
  assert.equal(p._draft.house_basement, null);
  p._rmClick({ dataset: { id: 'kitchen', place: 'inside' } }, 'rm_place');
  assert.equal(p._draft.house_basement, null);
});

test('house: a room on a floor goes outside, one outside comes into the house, with floors or without', () => {
  const p = panel({ loaded: true, modules: [], tabs: [], house: true }, 'house');
  const area = (kind) => ({ id: kind, name: kind, kind, told: kind, devices: [] });
  const home = { floors: [{ id: 'low', name: 'Low', level: 0, areas: ['kitchen', 'office'].map(area) }], loose: ['garden', 'pool'].map(area), no_area: [] };
  const put = (data, house_basement, house_order = []) => {
    Object.assign(p._state, { house_basement, house_order, house_hidden: [] });
    const [floors, loose] = p._hsHome(data);
    return [p._hsLevels(floors, 4, loose).map((l) => l.areas.map((a) => a.id).join(' ')).join(' / '), p._hsLoose(data).map((a) => a.id).join(' ')];
  };
  assert.deepEqual(put(home, {}), ['kitchen office', 'garden pool']);
  assert.deepEqual(put(home, { office: 'outside', pool: false }), ['kitchen pool', 'garden office']);
  assert.deepEqual(put(home, {}, ['pool', 'garden']), ['kitchen office', 'pool garden']);
  p._hsOpen = 'office';
  p._state.house_basement = { office: 'outside' };
  assert.match(p._hsRoomDialog(home), /Outdoors/);
  const flat = { floors: [], loose: ['kitchen', 'garden'].map(area), no_area: [] };
  assert.deepEqual(put(flat, { garden: false }), ['kitchen', 'garden'], 'a garden is never in the house');
  assert.deepEqual(put({ ...flat, loose: ['kitchen', 'pool'].map(area) }, { pool: false }), ['kitchen pool', '']);
  // Drawn as a garden, a room is outside by itself, on a floor as well
  assert.deepEqual(put({ ...home, floors: [{ ...home.floors[0], areas: ['kitchen', 'terrace'].map(area) }], loose: [] }, {}), ['kitchen', 'terrace']);
  assert.deepEqual(put(flat, {}), ['kitchen', 'garden']);
  assert.match(p._hsPlan(flat), /class="hsart yard"[\s\S]*data-id="garden"/);
  // Counted once: outside, no longer on its floor; a balcony on no floor is part of the house
  Object.assign(p._state, { house_basement: { office: 'outside' }, house_order: [] });
  p._hsZoom = 'low';
  const low = p._hsPlan(home);
  assert.equal(low.match(/class="hsrcard"/g).length, 1);
  assert.match(low, /1 rooms/);
  p._hsZoom = null;
  assert.deepEqual(put({ ...home, loose: [area('balcony')] }, {}), ['kitchen office balcony', '']);
  assert.deepEqual(put(flat, { garden: 'outside' }), ['kitchen', 'garden']);
  assert.deepEqual(put(flat, { garden: 'outside', kitchen: 'outside' }), ['', 'kitchen garden']);
  assert.doesNotMatch(p._hsPlan(flat), /NaN|undefined/);
});

test('updates: the logos stay the same elements from one drawing to the next', () => {
  const p = panel({}, 'marketplace');
  const draw = (...htmls) => {
    const shown = [];
    const logos = htmls.map((outerHTML, i) => {
      const el = { outerHTML, replaceWith: (other) => (shown[i] = other) };
      shown[i] = el;
      return el;
    });
    p._mkKeepLogos({ querySelectorAll: () => logos });
    return shown;
  };
  const first = draw('<a>', '<a>', '<b>');
  // A picture that didn't load is marked as broken after its drawing: kept so
  first[2].outerHTML = '<b broken>';
  const second = draw('<b>', '<a>', '<a>', '<c>');
  assert.equal(second[0], first[2]);
  assert.equal(second[1], first[0]);
  assert.equal(second[2], first[1]);
  assert.equal(draw('<c>')[0], second[3]);
  // Another tab shown in between: drawn anew
  p._tab = 'system';
  p._mkKeepLogos({});
  p._tab = 'marketplace';
  assert.notEqual(draw('<c>')[0], second[3]);
});

// Where each kind of room can really be, on every floor and with every setting, against the table written out here
const TABLE = {
  'living lounge open_plan dining baby hall attic balcony veranda': ['inside'],
  'bedroom kids teen games cinema bathroom laundry corridor cellar': ['inside', 'basement'],
  kitchen: ['inside', 'outside'],
  'office guest gym toilet garage workshop pool': ['inside', 'basement', 'outside'],
  'facade garden terrace': ['outside'],
  // A room nothing tells
  '': ['inside', 'basement', 'outside'],
};
const SAYS = { inside: false, basement: true, outside: 'outside' };
/** Runs `check` for each case: the levels of the floors, the one the room is on (null: none), its kind, what the settings say, where it can be. */
const everyPlace = (check) => {
  let n = 0;
  for (const levels of [[], [0], [1, 0], [0, -1], [-1]])
    for (const on of [...levels.keys(), null])
      for (const [kinds, can] of Object.entries(TABLE))
        for (const kind of kinds.split(' '))
          for (const said of [undefined, false, true, 'outside']) {
            const at = `floors ${levels}, on ${on}, ${kind || 'unknown'}, said ${said}`;
            check({ levels, on, kind, said, at, can, told: can.find((to) => SAYS[to] === said) });
            n++;
          }
  assert.equal(n, 1320);
};
/** The places offered: those of the table and the one it goes to by itself, no choice with a single one. */
const offered = (can, auto) => {
  const all = Object.keys(SAYS).filter((to) => can.includes(to) || to === auto);
  return all.length > 1 ? all : [];
};

test('house: a room goes only where such a room can be, whatever its floor and the settings', () => {
  const p = panel({ loaded: true, modules: [], tabs: [], house: true }, 'house');
  Object.assign(p, { _render() {}, _onceDrawn() {} });
  everyPlace(({ levels, on, kind, said, at, can, told }) => {
    const area = (id, own) => ({ id, name: id, kind: own || 'living', told: own || null, devices: [] });
    const room = area('x', kind);
    const data = { floors: levels.map((level, i) => ({ id: `f${i}`, name: `F${i}`, level, areas: [...(i === on ? [room] : []), ...(i ? [] : [area('o', 'living')])] })), loose: on === null ? [room] : [], no_area: [] };
    p._in = { hs: { at: Date.now(), data } };
    p._draft = {};
    Object.assign(p._state, { house_basement: said === undefined ? {} : { x: said }, house_order: [], house_hidden: [] });
    const auto = p._rmWhere('x', p._rmAutos());
    const now = p._rmWhere('x');
    assert.equal(now, told || auto, at);
    assert.equal(p._hsLoose(data).includes(room), now === 'outside', at);
    const buttons = [...p._rmSettings().matchAll(/data-id="x" data-place="(\w+)" aria-pressed="(\w+)"/g)];
    assert.deepEqual(buttons.map((m) => m[1]), offered(can, auto), at);
    assert.equal(buttons.filter((m) => m[2] === 'true').map((m) => m[1]).join(), buttons.length ? now : '', at);
    for (const to of offered(can, auto)) {
      p._rmClick({ dataset: { id: 'x', place: to } }, 'rm_place');
      assert.equal(p._rmWhere('x'), to, at);
    }
  });
});

test('house: a room dragged by its handle is a draft in its new order, nothing drawn again meanwhile', () => {
  const p = panel({ loaded: true, modules: [], tabs: [], house: true }, 'settings');
  const area = (id) => ({ id, name: id, kind: 'office', told: 'office', devices: [] });
  p._in = { hs: { at: Date.now(), data: { floors: [{ id: 'f', name: 'F', level: 0, areas: ['a', 'b', 'c', 'd'].map(area) }], loose: [], no_area: [] } } };
  Object.assign(p._state, { house_basement: {}, house_order: [], house_hidden: ['b'] });
  assert.equal(p._rmSettings().match(/<div class="rmrow" data-room="\w"><span class="rgrip"/g).length, 3, 'none on the room left out');
  let shells = 0;
  p._renderShell = () => shells++;
  p._rmDrag = true;
  p._render();
  assert.equal(shells, 0);
  p._render = () => {};
  p._rmDrop(['a', 'c', 'd']);
  assert.equal(p._draft.house_order, undefined, 'put back where it was');
  assert.equal(p._rmDrag, false);
  p._rmDrop(['d', 'a', 'c']);
  assert.equal(JSON.stringify(p._draft.house_order), '["d","b","a","c"]', 'the one left out keeps its place');
  p._rmDragStart({ target: { closest: () => null } });
  assert.equal(p._rmDrag, false, 'not on a handle');
});

/** Rows laid out by hand (100 px and a gap of 6), to drag without a browser. */
const dragged = (names, start, ROW) => {
  let scroll = 0;
  const list = { children: [], insertBefore(el, ref) {
    this.children = this.children.filter((x) => x !== el);
    this.children.splice(ref ? this.children.indexOf(ref) : this.children.length, 0, el);
  } };
  const target = () => Object.assign(new EventTarget(), { setPointerCapture() {} });
  for (const name of names) {
    const at = () => list.children.indexOf(el);
    const el = { dataset: { room: name }, style: {}, parentElement: list, classList: { add() {}, remove() {} }, scrollIntoView() {},
      get previousElementSibling() { return list.children[at() - 1] || null; },
      get nextElementSibling() { return list.children[at() + 1] || null; },
      getBoundingClientRect() {
        const top = at() * 106 - scroll + Number(/-?[\d.]+/.exec(el.style.transform || '')?.[0] || 0);
        return { top, bottom: top + 100, height: 100 };
      } };
    list.children.push(el);
  }
  const item = list.children[0];
  const grip = Object.assign(target(), { closest: (sel) => (sel === ROW ? item : grip) });
  const page = target();
  context.window = page;
  const got = [];
  const took = start({ target: grip, button: 0, clientY: 20, pointerId: 1, preventDefault() {} }, (rows) => got.push(rows.map((r) => r.dataset?.room ?? r).join()));
  const fire = (on, type, more) => on.dispatchEvent(Object.assign(new Event(type), more));
  return { got, took, item, move: (clientY) => fire(grip, 'pointermove', { clientY }), drop: () => fire(grip, 'lostpointercapture'), cancel: () => fire(grip, 'pointercancel'), key: (key) => fire(page, 'keydown', { key }), scroll: (by) => { scroll += by; fire(page, 'scroll'); } };
};
test('house: a room dragged past every row it crosses, under the pointer when the page scrolls, Escape to give up', () => {
  const { window } = context;
  Object.assign(context, { AbortController });
  const start = () => dragged(['a', 'b', 'c', 'd'], (ev, done) => vm.runInContext('shDragRow', context)(ev, '.rmrow', done), '.rmrow');
  let d = start();
  assert.equal(d.took, true);
  d.move(330);
  d.drop();
  assert.deepEqual(d.got, ['b,c,d,a'], 'in one move, past every row');
  d.move(20);
  assert.equal(d.got.length, 1, 'put down: it follows no more');
  d = start();
  d.move(130);
  d.scroll(200);
  assert.equal(d.item.getBoundingClientRect().top, 110, 'under the pointer though the page scrolled');
  d.drop();
  assert.deepEqual(d.got, ['b,c,d,a']);
  for (const end of ['key', 'cancel']) {
    d = start();
    d.move(330);
    d.key('a');
    assert.equal(d.got.length, 0);
    d[end]('Escape');
    assert.deepEqual(d.got, ['a,b,c,d'], 'back where it was');
    assert.equal(d.item.style.transform, '');
  }
  context.window = window;
});

test('updates tab: once Update all has ended, the restart is offered when an integration was updated', async () => {
  const run = async ({ action = 'upd_all', pending = [{ entity_id: 'update.git', name: 'Git Sync' }], core = false, fails = null } = {}) => {
    const list = [{ entity_id: 'update.git', title: 'Git Sync', category: 'integration' }];
    const available = core ? [{ entity_id: 'update.core', title: 'Core', kind: 'core' }] : [];
    const state = (marketplace) => ({ loaded: true, modules: ['marketplace'], tabs: ['marketplace'], marketplace, system_updates: { available, up_to_date: {} } });
    const p = panel(state({ state: 'idle', list }), 'marketplace');
    Object.defineProperty(p, 'isConnected', { value: true });
    p._render = () => {};
    p._toast = () => {};
    p._kickLoad = () => {};
    p._hass.states = {};
    p._hass.callApi = async () => ({ result: 'valid' });
    p._hass.callService = async (domain) => {
      if (fails && domain === 'update') throw fails;
      // Still installing: not offered yet
      assert.doesNotMatch(p._content(), /Restart needed|alertdialog/);
    };
    p._load = async () => {
      p._state = state({ state: 'idle', list: [], restart_pending: pending });
    };
    await p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action } } : null) } });
    for (let i = 0; i < 10; i++) await new Promise((r) => setImmediate(r));
    return p;
  };
  for (const action of ['upd_all', 'marketplace_install_updates']) {
    const p = await run({ action });
    assert.equal(p._confirm, 'ha_restart');
    assert.match(p._content(), /role="alertdialog"[\s\S]*Restart Home Assistant\?[\s\S]*<p>The new version runs once Home Assistant restarts: Git Sync<\/p>/);
    // Put off: the card stays, with its button
    p._confirm = null;
    assert.doesNotMatch(p._content(), /alertdialog/);
    assert.match(p._content(), /Restart needed[\s\S]*restarts: Git Sync[\s\S]*data-action="ha_ask:restart"/);
  }
  // Only cards or themes updated: nothing to offer
  const cards = await run({ pending: [] });
  assert.equal(cards._confirm, null);
  assert.doesNotMatch(cards._content(), /Restart needed/);
  // Another integration was waiting already: its card, no dialog
  const other = await run({ pending: [{ entity_id: 'update.other', name: 'Other' }] });
  assert.equal(other._confirm, null);
  assert.match(other._content(), /restarts: Other/);
  // Core installed last: Home Assistant restarts by itself
  assert.equal((await run({ core: true }))._confirm, null);
  // ...not when Core fails: offered; the connection dropped by its restart is no failure
  assert.equal((await run({ core: true, fails: new Error('No space left') }))._confirm, 'ha_restart');
  assert.equal((await run({ core: true, fails: { code: 3, message: 'Connection lost' } }))._confirm, null);
});

test('house: the car chosen is parked in the garage; its picker stands under the garage alone', () => {
  const p = panel({ loaded: true, modules: [], tabs: [], house: true, house_cars: { g: { model: 'renault-espace' }, k: { model: 'renault-espace' } } }, 'house');
  p._render = () => {};
  const area = (id, name, kind) => ({ id, name, icon: null, kind, told: kind, devices: [] });
  assert.match(p._garageCar(area('g', 'Garage', 'garage')), /<image[^>]*renault-espace\.svg/);
  assert.equal(p._garageCar(area('k', 'Kitchen', 'kitchen')), undefined);
  assert.equal(p._garageCar(area('other', 'Garage', 'garage')), undefined);
  assert.match(p._rmRow(area('g', 'Garage', 'garage'), false, false, 'inside', { levels: [], outside: [] }), /class="rmcar" data-car="g"/);
  assert.doesNotMatch(p._rmRow(area('k', 'Kitchen', 'kitchen'), false, false, 'inside', { levels: [], outside: [] }), /rmcar/);
});

test("house: the building goes without its neighbours' floors when the whole of it does not fit on the screen", () => {
  const p = panel({ loaded: true, modules: [], tabs: [], house: true }, 'house');
  const area = (kind) => ({ id: kind, name: kind, kind, devices: [] });
  const floors = [{ id: 'up', name: 'Up', level: 0, areas: ['living', 'kitchen', 'bedroom', 'bathroom'].map(area) }];
  const kept = [context.innerWidth, context.innerHeight];
  p._hsKeepArt = () => {};
  let drawn = 0;
  // 800 px wide, the garden under it ends 100 px lower
  const box = (more) => ({
    getBoundingClientRect: () => ({ width: 800, bottom: more + 800 / p._hsArt.ratio }),
    set outerHTML(v) { drawn += 1; },
  });
  const main = { querySelector: (q) => (q.includes('.hsyard') ? box(100) : box(0)) };
  const at = (width, height) => {
    [context.innerWidth, context.innerHeight] = [width, height];
    p._hsFit(main);
    return Boolean(p._hsShort);
  };
  try {
    p._state.house_style = 'apartment';
    p._hsCut(floors);
    const whole = 100 + 800 / p._hsArt.ratio;
    assert.equal(at(1440, whole + 1), false, 'it fits');
    assert.equal(at(1440, whole - 1), true, 'the garden would be out');
    assert.ok(100 + 800 / p._hsArt.ratio < whole - 100, 'drawn short');
    assert.equal(at(1440, whole + 10), true, 'not back for a scrollbar');
    assert.equal(at(1440, whole + 25), false);
    assert.equal(drawn, 2, 'drawn again when it changes, only then');
    assert.equal(at(390, 500), false, 'a phone keeps it whole');
    p._state.house_style = 'chalet';
    p._hsCut(floors);
    assert.equal(at(1440, 300), false, 'the other houses have nothing to lose');
  } finally {
    [context.innerWidth, context.innerHeight] = kept;
  }
});

test('house: its drawings are fetched when it is first shown, next to the panel, and asked again after a failure', async () => {
  const asked = [];
  const later = [];
  let there = false;
  const own = { ...context, setTimeout: (fn, ms) => later.push({ fn, ms }) };
  delete own.systemHubHouses;
  delete own.panel;
  own.importFile = async (url) => {
    asked.push(url);
    if (!there) throw new Error('404');
    return context.systemHubHouses;
  };
  vm.createContext(own);
  // a sandbox has no import() of its own
  vm.runInContext(`${source.replace('import(url)', 'importFile(url)')}\nthis.panel = { SystemHubPanel };`, own);
  const p = new own.panel.SystemHubPanel();
  let drawn = 0;
  Object.assign(p, { _hass: { language: 'en', localize }, _localize: localize, _state: { loaded: true, modules: [], tabs: [], house: true }, _tab: 'house', isConnected: true, _render: () => { drawn += 1; } });
  p.panel = { config: { _panel_custom: { module_url: '/system_hub_static/system-hub-panel.js?v=1.2.3' } } };
  const area = { id: 'hall', name: 'Hall', icon: null, kind: 'hall', devices: [] };
  const data = { floors: [{ id: 'up', name: 'Upstairs', areas: [area] }], loose: [], no_area: [] };
  const settle = () => new Promise((resolve) => { setImmediate(resolve); });
  assert.deepEqual(asked, []);
  assert.match(p._hsPlan(data), /Loading/);
  assert.match(p._rmPic('hall'), /^<img class="rmpic" alt="">$/);
  p._hsZoom = 'up';
  assert.match(p._hsPlan(data), /class="hsrart"><\/div>[\s\S]*Hall/);
  p._hsZoom = null;
  await settle();
  assert.deepEqual(asked, ['/system_hub_static/system-hub-houses.js?v=1.2.3']);
  assert.match(p._hsPlan(data), /Failed: 404/);
  assert.equal(drawn, 1);
  there = true;
  assert.equal(later.length, 1);
  later[0].fn();
  await settle();
  assert.deepEqual(asked, ['/system_hub_static/system-hub-houses.js?v=1.2.3', '/system_hub_static/system-hub-houses.js?v=1.2.3&retry=1']);
  assert.equal(drawn, 2);
  assert.match(p._hsPlan(data), /class="hsroom/);
  assert.match(p._rmPic('hall'), /src="data:image\/svg/);
  // Another tab is left alone
  p._tab = 'status';
  p._housesDrawn();
  assert.equal(drawn, 2);
  // So is a form open in the settings: drawn again, it would lose what is typed
  p._tab = 'settings';
  p._cfg = { flow: { type: 'form' } };
  p._housesDrawn();
  assert.equal(drawn, 2);
  p._cfg = null;
  p._housesDrawn();
  assert.equal(drawn, 3);
});

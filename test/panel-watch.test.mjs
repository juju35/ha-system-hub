// Unit tests for the early warnings of the panel: recycle bin, expected updates, state storms, extension health.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import vm from 'node:vm';

const source = readFileSync(new URL('../custom_components/system_hub/frontend/system-hub-panel.js', import.meta.url), 'utf8');
const en = JSON.parse(readFileSync(new URL('../custom_components/system_hub/translations/en.json', import.meta.url), 'utf8'));
const context = {
  HTMLElement: class {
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
  clearTimeout() {},
  setTimeout: () => 0,
};
vm.createContext(context);
vm.runInContext(`${source}\nthis.panel = { SystemHubPanel, shEhSplit };`, context);
const { SystemHubPanel, shEhSplit } = context.panel;

function localize(key, vars = {}) {
  let value = en;
  for (const part of key.replace('component.system_hub.', '').split('.')) value = value?.[part];
  if (typeof value !== 'string') return '';
  return value.replace(/\{(\w+)\}/g, (_m, name) => String(vars[name] ?? `{${name}}`));
}

const minutesAgo = (m) => new Date(Date.now() - m * 60000).toISOString();

function panel(state = {}, replies = {}) {
  const p = new SystemHubPanel();
  const calls = [];
  p._hass = {
    language: 'en',
    localize,
    callWS: async (msg) => {
      calls.push(msg);
      return replies[msg.type] ?? {};
    },
  };
  p._localize = localize;
  p._state = { loaded: true, modules: [], tabs: ['system'], ...state };
  p._render = () => {};
  return { p, calls };
}

test('recycle bin: listed with restore, hidden when turned off', async () => {
  const items = [{ id: 'a1', kind: 'entity', name: 'Old lamp', entity_id: 'light.old_lamp', platform: 'hue', entities: 0, removed_at: minutesAgo(90), expires_at: minutesAgo(-43200) }];
  const { p, calls } = panel({ orphans: { recycle_days: 30 } }, { 'system_hub/recycle_bin': { days: 30, items } });
  p._rbSection();
  await new Promise((r) => setImmediate(r));
  const html = p._rbSection();
  assert.match(html, /Recycle bin · 1/);
  assert.match(html, /Old lamp/);
  assert.match(html, /data-action="rb_restore" data-id="a1"/);
  assert.equal(calls[0].type, 'system_hub/recycle_bin');
  const off = panel({ orphans: { recycle_days: 0 } }).p;
  assert.equal(off._rbSection(), '');
});

test('recycle bin: read again once a removal changed its count', async () => {
  const { p, calls } = panel({ orphans: { recycle_days: 30, recycle: 2 } }, { 'system_hub/recycle_bin': { days: 30, items: [] } });
  p._wt().bin = { days: 30, items: [] };
  p._wt().binAt = Date.now() - 10000;
  p._rbSection();
  assert.equal(calls.length, 1);
  // Not again within a few seconds
  await new Promise((r) => setImmediate(r));
  p._rbSection();
  assert.equal(calls.length, 1);
});

test('status: late updates, storms and severe extensions are worth a look', () => {
  const { p } = panel({
    silent: { devices: [], tracked: 3, expected: { late: 2, items: [] } },
    database: { max_size: 2, storms: { total: 1 } },
    marketplace: { list: [] },
    updates: [],
  });
  p._db = { data: { size: 1000, keep_days: 10, total_day: 5, top: [] } };
  p._wt().health = { severe: 1, items: [] };
  const [silentTone, silentText] = p._stArea('silent');
  assert.equal(silentTone, 'warn');
  assert.match(silentText, /Late updates · 2/);
  const [dbTone, , dbDetail] = p._stArea('database');
  assert.equal(dbTone, 'warn');
  assert.match(dbDetail, /State storms · 1/);
  const [mkTone, mkText] = p._stArea('marketplace');
  assert.equal(mkTone, 'warn');
  assert.match(mkText, /Extension health · 1/);
});

test('recycle bin: a restore that fails says why', async () => {
  const { p } = panel({ orphans: { recycle_days: 30 } }, { 'system_hub/recycle_restore': { days: 30, items: [], restored: [], failed: [{ id: 'a1', reason: 'no_config_entry' }] } });
  await p._rbCall('system_hub/recycle_restore', { ids: ['a1'] }, 'rb:a1');
  assert.equal(p._messages.rb.text, 'Its integration is no longer set up');
});

test('expected updates: late first, tile counts them, remove sends the rest', async () => {
  const expected = {
    late: 1,
    items: [
      { entity_id: 'sensor.freezer', minutes: 30, name: 'Freezer', status: 'late', reported: minutesAgo(120), integration: 'zha' },
      { entity_id: 'sensor.outdoor', minutes: 15, name: 'Outdoor', status: 'ok', reported: minutesAgo(2) },
    ],
  };
  const { p, calls } = panel({ silent: { expected } }, { 'system_hub/expected_save': { items: [expected.items[1]], late: 0 } });
  const html = p._exSection();
  assert.match(html, /Expected updates · 2/);
  assert.match(html, /every 30 min/);
  assert.ok(html.indexOf('Freezer') < html.indexOf('Outdoor'));
  assert.match(p._exTile(), /Late updates/);
  await p._wtClick({ dataset: { entity: 'sensor.freezer' } }, 'ex_remove');
  assert.deepEqual(JSON.parse(JSON.stringify(calls[0])), { type: 'system_hub/expected_save', items: [{ entity_id: 'sensor.outdoor', minutes: 15 }] });
  assert.equal(p._state.silent.expected.late, 0);
  assert.equal(panel({ silent: {} }).p._exTile(), '');
});

test('state storms: the fastest with its pace, none while counting', () => {
  const storms = { rate: 60, minutes: 5, window: 5, total: 1, storms: [{ entity_id: 'sensor.power', name: 'Power', integration: 'esphome', device: 'Plug', per_minute: 240, since: minutesAgo(10) }] };
  const html = panel({ database: { storms } }).p._stSection();
  assert.match(html, /State storms · 1/);
  assert.match(html, /240 \/ min/);
  const warming = panel({ database: { storms: { ...storms, minutes: 2, total: 0, storms: [] } } }).p._stSection();
  assert.match(warming, /Counting: 2 of 5 minutes/);
  assert.equal(panel({ database: { storms: null } }).p._stSection(), '');
});

test('extension health: open first, checked folded, check sends the findings', async () => {
  const items = [
    { name: 'someone/abandoned', title: 'Abandoned', kind: 'repository', findings: ['archived', 'stale'], severe: true, checked: false, url: 'https://github.com/someone/abandoned' },
    { name: 'addon:old', title: 'Old add-on', kind: 'addon', findings: ['deprecated'], severe: true, checked: true, url: '/hassio/addon/old/info' },
  ];
  assert.equal(shEhSplit(items).open.length, 1);
  const { p, calls } = panel({}, { 'system_hub/extension_health': { items, stale_days: 365 }, 'system_hub/extension_check': { checked: [] } });
  p._ehSection();
  await new Promise((r) => setImmediate(r));
  const html = p._ehSection();
  assert.match(html, /Extension health · 1/);
  assert.match(html, /Archived/);
  assert.match(html, /Checked: 1/);
  assert.doesNotMatch(html, /Old add-on/);
  await p._wtClick({ dataset: { name: 'someone/abandoned', findings: '["archived","stale"]', checked: '1' } }, 'eh_check');
  const sent = JSON.parse(JSON.stringify(calls.find((c) => c.type === 'system_hub/extension_check')));
  assert.deepEqual(sent, { type: 'system_hub/extension_check', name: 'someone/abandoned', findings: ['archived', 'stale'], checked: true });
  assert.equal(p._wt().health.items[0].checked, true);
});

test('light / dark: the panel is drawn again, not under an open form', () => {
  const { p } = panel();
  const hass = (darkMode) => ({ ...p._hass, themes: { darkMode } });
  let renders = 0;
  p.classList = { toggle() {} };
  p._render = () => renders++;
  p._start = () => {};
  p._hass = hass(false);
  p._tab = 'system';
  p.hass = hass(false);
  assert.equal(renders, 0);
  p.hass = hass(true);
  assert.equal(renders, 1);
  // A form open: the page stays, the banner is looked for where _mountBanner puts it
  const asked = [];
  p.shadowRoot = { querySelector: (sel) => asked.push(sel) && null };
  p._formOpen = () => true;
  p.hass = hass(false);
  assert.equal(renders, 1);
  assert.deepEqual(asked, ['.topbar > .shbanner']);
});

test('the map of Zigbee2MQTT is waited for as long as its bridge is online', async () => {
  const later = [];
  const { setTimeout: noTimer, clearTimeout: noClear } = context;
  context.setTimeout = (fn, ms) => later.push({ fn, ms });
  context.clearTimeout = (id) => id && (later[id - 1].cleared = true);
  // What the bridge says of itself, then what is waited for: the timer still running when the scan is asked for
  const scan = async (state) => {
    later.length = 0;
    const { p } = panel();
    const topics = {};
    const stopped = [];
    const sent = [];
    p._hass.connection = {
      subscribeMessage: async (cb, { topic }) => {
        topics[topic] = cb;
        if (topic.endsWith('/state') && state) cb({ payload: state });
        return () => stopped.push(topic);
      },
    };
    p._hass.callService = async (_domain, _service, data) => sent.push(data.topic);
    const map = p._slZ2m().then(
      (graph) => ({ graph }),
      (err) => ({ error: err.message }),
    );
    await new Promise((r) => setImmediate(r));
    return { map, topics, stopped, sent, running: later.filter((x) => !x.cleared) };
  };
  try {
    for (const state of ['{"state":"online"}', 'online']) {
      const { map, topics, stopped, sent, running } = await scan(state);
      assert.deepEqual(sent, ['zigbee2mqtt/bridge/request/networkmap']);
      assert.deepEqual(running.map((x) => x.ms), [900000], 'routers that are off make a scan long');
      topics['zigbee2mqtt/bridge/response/networkmap']({
        payload: JSON.stringify({ status: 'ok', data: { type: 'raw', value: { nodes: [{ ieeeAddr: '0xc0', type: 'Coordinator', friendlyName: 'Coordinator' }], links: [] } } }),
      });
      assert.equal((await map).graph.source, 'z2m');
      assert.ok(later.every((x) => x.cleared));
      assert.equal(stopped.length, 2);
    }
    // Nothing said, or something else: two minutes, as before
    for (const state of [null, '{}']) {
      const { map, running } = await scan(state);
      assert.deepEqual(running.map((x) => x.ms), [120000]);
      running[0].fn();
      assert.match((await map).error, /didn't answer on zigbee2mqtt\/bridge/);
    }
    // Offline: told at once
    const off = await scan('{"state":"offline"}');
    assert.match((await off.map).error, /didn't answer/);
    assert.equal(off.stopped.length, 2);
  } finally {
    context.setTimeout = noTimer;
    context.clearTimeout = noClear;
  }
});

// Unit tests for the panel's 3.21.0 parts: breaking changes, broken references, Startup tab, disk forecast,
// certificates, inactive automations, firmware, maintenance mode and the weekly report's preview.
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
vm.runInContext(`${source}\nthis.panel = { SystemHubPanel, SH_GROUPS, shEqSeries, shEqStanding };`, context);
const { SystemHubPanel, SH_GROUPS, shEqSeries, shEqStanding } = context.panel;

function localize(key, vars = {}) {
  const path = key.replace('component.system_hub.', '').split('.');
  let value = en;
  for (const part of path) value = value?.[part];
  if (typeof value !== 'string') return '';
  return value.replace(/\{(\w+)\}/g, (_m, name) => String(vars[name] ?? `{${name}}`));
}

function panel(state, tab, calls = []) {
  const p = new SystemHubPanel();
  p._hass = {
    language: 'en',
    localize,
    callWS: async (msg) => {
      calls.push(msg);
      return p._answers?.[msg.type] ?? null;
    },
    callService: async (domain, service, data) => calls.push({ domain, service, data }),
  };
  p._localize = localize;
  p._state = { loaded: true, modules: [], tabs: [], ...state };
  p._tab = tab;
  return p;
}

const tick = () => new Promise((resolve) => setImmediate(resolve));
// Objects made in the panel's context: compared as plain data
const plain = (value) => JSON.parse(JSON.stringify(value));

test('startup: a tab of the System group', () => {
  assert.ok(SH_GROUPS.system.includes('startup'));
});

test('startup tab: the last start against the usual, the starts, the slowest integrations', () => {
  const startup = {
    runs: [
      { at: '2026-12-01T08:00:00Z', duration: 41, version: '2026.11.4' },
      { at: '2026-12-05T08:00:00Z', duration: 48, version: '2026.12.0' },
    ],
    last: { at: '2026-12-05T08:00:00Z', duration: 48, version: '2026.12.0' },
    median: 41,
    delta: 7,
    integrations: [
      { domain: 'matter', seconds: 11.2, median: 7.1, delta: 4.1, slower: true },
      { domain: 'zha', seconds: 5.9, median: 5.8, delta: 0.1, slower: false },
    ],
    slower: ['matter'],
  };
  const p = panel({ modules: ['startup'], startup }, 'startup');
  const html = p._content();
  assert.match(html, /48 s/);
  assert.match(html, /\+7 s/);
  assert.match(html, /Slower than usual: matter/);
  assert.match(html, /class="subar last"/);
  assert.match(html, /\+4\.1 s/);
  assert.doesNotMatch(html, /\+0\.1 s/);
  const area = p._stArea('startup');
  assert.equal(area[0], 'warn');
  assert.equal(area[1], '48 s');
  assert.match(panel({ startup: { ...startup, last: null, runs: [] } }, 'startup')._content(), /No start recorded yet/);
  // The rule shown with the thresholds set, and Acknowledge
  assert.match(html, /at least 1 s and 30 % slower/);
  assert.match(html, /data-action="su_ack"/);
});

test('startup tab: acknowledged, no warning until the next start', async () => {
  const startup = {
    runs: [{ at: '2026-12-05T08:00:00Z', duration: 48, version: '2026.12.0' }],
    last: { at: '2026-12-05T08:00:00Z', duration: 48, version: '2026.12.0' },
    median: 41,
    delta: 7,
    integrations: [{ domain: 'matter', seconds: 11.2, median: 7.1, delta: 4.1, slower: true }],
    slower: [],
    acknowledged: ['matter'],
    slower_seconds: 2,
    slower_percent: 50,
  };
  const calls = [];
  const p = panel({ modules: ['startup'], startup }, 'startup', calls);
  const html = p._content();
  assert.match(html, /Seen: matter\. No warning until the next start/);
  assert.doesNotMatch(html, /data-action="su_ack"/);
  assert.match(html, /at least 2 s and 50 % slower/);
  assert.equal(p._stArea('startup')[0], 'good');
  // Acknowledge sends its command, then reads the state again
  const q = panel({ modules: ['startup'], startup: { ...startup, slower: ['matter'], acknowledged: [] } }, 'startup', calls);
  q._render = () => {};
  q._load = async () => calls.push({ load: true });
  await q._inClick({ dataset: {} }, 'su_ack');
  assert.deepEqual(plain(calls.slice(-2)), [{ type: 'system_hub/startup_ack' }, { load: true }]);
});

test('maintenance: the band over every tab, +1 h and End; the form on Status', async () => {
  const calls = [];
  const until = new Date(Date.now() + 3600000).toISOString();
  const p = panel({ maintenance: { active: true, until, reason: 'Zigbee' }, modules: ['watchdog'] }, 'watchdog', calls);
  let html = p._content();
  assert.match(html, /class="mtband"/);
  assert.match(html, /« Zigbee »/);
  assert.match(html, /data-action="mt_extend"/);
  p._answers = { 'system_hub/maintenance': { active: false } };
  p._render = () => {};
  await p._inClick({ dataset: {} }, 'mt_stop');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/maintenance', action: 'stop' });
  assert.equal(p._state.maintenance.active, false);

  const s = panel({ maintenance: { active: false } }, 'status', calls);
  s._render = () => {};
  assert.match(s._content(), /data-action="mt_open"/);
  s._inClick({ dataset: {} }, 'mt_open');
  s._inClick({ dataset: { minutes: '120' } }, 'mt_minutes');
  s._draft.mt_reason = 'Works';
  html = s._content();
  assert.match(html, /data-minutes="120" aria-pressed="true"/);
  await s._inClick({ dataset: {} }, 'mt_go');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/maintenance', action: 'start', minutes: 120, reason: 'Works' });
});

test('updates: Core lists the breaking changes that concern this instance; a Marketplace one flags "breaking"', async () => {
  const core = { entity_id: 'update.home_assistant_core_update', title: 'Home Assistant Core', kind: 'core', installed: '2026.11.4', latest: '2026.12.0' };
  const p = panel({ modules: ['marketplace'], system_updates: { available: [core], up_to_date: {} }, marketplace: { list: [] } }, 'marketplace');
  p._answers = { 'system_hub/breaking_changes': { version: '2026.12.0', relevant: [{ name: 'MQTT', summary: 'discovery_prefix is removed' }], others: 11, error: null } };
  p._content();
  await tick();
  const html = p._mkCard(core, false);
  assert.match(html, /Breaking changes for you: 1/);
  assert.match(html, /MQTT/);
  assert.match(html, /11 other breaking changes/);
  assert.match(p._bcFlag(true), /Breaking change/);
  assert.equal(p._bcFlag(false), '');
  for (const notes of ['Breaking: the card editor is new', 'No new feature. Breaking: removed `foo`', '## Features\n- A\n\n### ⚠️ Breaking\n- B', 'Two **breaking** changes', 'BREAKING - new editor', '### Breaking changes\n- None of the old options work']) assert.equal(p._bcTold(notes), true, notes);
  for (const notes of [undefined, null, '', 'A fix', 'Fixes only.\nNo breaking changes in this release', 'There are no **breaking** changes', '### Breaking changes\n\nNone', 'Fix a long name breaking the layout']) assert.equal(p._bcTold(notes), false, String(notes));
  p._confirm = 'upd_all';
  assert.match(p._sysUpdates(p._state.system_updates), /breaking changes that concern you \(1\)/);
});

test('cleanup: the broken references, each with its suggestion, Ignore and Edit', async () => {
  const calls = [];
  const p = panel({ modules: ['orphans'], orphans: { broken: 1 } }, 'orphans', calls);
  p._answers = {
    'system_hub/references': {
      items: [
        {
          kind: 'automation',
          id: 'automation.evening',
          name: 'Evening',
          edit: '/config/automation/edit/1',
          last_triggered: null,
          refs: [{ type: 'entity', id: 'light.old', suggestion: 'light.new' }],
        },
      ],
      count: 1,
      counts: { automation: 1, script: 0, scene: 0, dashboard: 0 },
      checked: Date.now() / 1000,
      ignored: 0,
    },
  };
  p._rfView = 'refs';
  p._references();
  await tick();
  const html = p._content();
  assert.match(html, /Broken references · 1/);
  assert.match(html, /<code>light.old<\/code>/);
  assert.match(html, /renamed light.new\?/);
  assert.match(html, /data-nav="\/config\/automation\/edit\/1"/);
  assert.match(html, /data-key="automation.evening\|light.old"/);
  assert.equal(p._stArea('orphans')[0], 'warn');
});

test('cleanup: what names the old ID of a split device, apart from what is broken; an event trigger among the checks', () => {
  const p = panel({ modules: ['orphans'], orphans: { broken: 0 } }, 'orphans');
  const devices = [{ id: 'd1', name: 'Garden <b>', integration: 'onvif' }, { id: 'd2', name: 'Camera', integration: null }];
  p._in = { rf: { data: {
    items: [], count: 0, counts: {}, checked: Date.now() / 1000, ignored: 0,
    split: [{ kind: 'script', id: 'script.record', name: 'Record', edit: '/config/script/edit/record', refs: [{ type: 'split_device', id: 'old', key: 'script.record|old', fp: 'x', devices }] }],
    checks: [{ source: 'Waits', code: 'split_event', id: 'old', confidence: 'confirmed', path: 'triggers[0]', edit: null, suggestion: null, devices }],
  }, at: Date.now() } };
  p._rfView = 'refs';
  const html = p._references();
  assert.match(html, /Nothing points at something gone/);
  const split = html.slice(html.lastIndexOf('<ha-card class="list">'));
  assert.match(split, /Split devices<\/span><span class="muted">1</);
  assert.match(split, /href="\/config\/devices\/device\/d1" data-nav="\/config\/devices\/device\/d1">Garden &#60;b&#62; \(/);
  assert.match(split, /device\/d2">Camera</);
  assert.match(split, /data-key="script.record\|old"/);
  assert.match(html, /Event trigger waiting for the old ID of a split device[^<]* · old · now Garden &#60;b&#62; \([^)]*\), Camera · <code>triggers\[0\]</);
  assert.equal(p._lcWhat('split_device'), 'Split devices');
});

test('cleanup: a deleted entity in the options of an integration, with where and no Fix', () => {
  const p = panel({ modules: ['orphans'], orphans: { broken: 1 } }, 'orphans');
  const ref = { type: 'option', id: 'sensor.attic', suggestion: null, paths: ['rooms[0].sensor', 'offsets.<b>'], more: 2 };
  p._in = { rf: { data: {
    items: [{ kind: 'integration', id: 'e1', name: 'Comfort', domain: 'comfort', edit: '/config/integrations/integration/comfort', refs: [ref] }],
    count: 1, counts: { integration: 1 }, checked: Date.now() / 1000, ignored: 0,
  }, at: Date.now() } };
  p._rfView = 'refs';
  const html = p._references();
  assert.match(html, /<code>sensor.attic<\/code>/);
  assert.match(html, /Entity deleted · still in the options · <code>rooms\[0\].sensor<\/code> · <code>offsets.&#60;b&#62;<\/code> · \+2</);
  assert.match(html, /Integration · comfort/);
  assert.match(html, /data-nav="\/config\/integrations\/integration\/comfort"/);
  assert.doesNotMatch(html, /fx_open/);
  assert.equal(p._lcWhat('option'), 'Entity deleted · still in the options');
});

test('cleanup: Fix previews the replacement as a diff, writes it with the previewed hash, then offers Undo', async () => {
  const calls = [];
  const p = panel({ modules: ['orphans'], orphans: { broken: 2 } }, 'orphans', calls);
  p._hass.states = { 'light.new': { attributes: { friendly_name: 'New' } }, 'light.other': { attributes: { friendly_name: 'Other' } }, 'switch.x': { attributes: {} } };
  const item = { kind: 'automation', id: 'automation.evening', name: 'Evening', edit: '/config/automation/edit/1', fixable: true, last_triggered: null,
    refs: [{ type: 'entity', id: 'light.old', suggestion: 'light.new' }, { type: 'device', id: 'd1', suggestion: null }] };
  p._answers = {
    'system_hub/references': { items: [item], count: 2, counts: { automation: 1 }, checked: Date.now() / 1000, ignored: 0 },
    'system_hub/repair_preview': { old: 'light.old', new: 'light.new', others: 2, blocked: [],
      targets: [{ kind: 'automation', id: 'automation.evening', name: 'Evening', hash: 'h1', paths: ['actions[0].target.entity_id'], diff: [['-', 'entity_id: light.old'], ['+', 'entity_id: light.new']] }] },
    'system_hub/repair_apply': { done: [{ kind: 'automation', id: 'automation.evening', name: 'Evening' }], changed: [], failed: [], repair: 'r1', left: 0 },
  };
  p._rfView = 'refs';
  p._render = () => {};
  p._load = async () => {};
  p._references();
  await tick();
  let html = p._content();
  // A Fix on the entity, none on the device
  assert.equal((html.match(/data-action="fx_open"/g) || []).length, 1);
  p._fxOpen({ kind: 'automation', item: 'automation.evening', type: 'entity', old: 'light.old', suggestion: 'light.new' });
  await tick();
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/repair_preview', kind: 'automation', item: 'automation.evening', ref_type: 'entity', old: 'light.old', new: 'light.new', everywhere: false });
  html = p._fxDialog();
  assert.match(html, /<option value="light.new" selected>/);
  assert.doesNotMatch(html, /switch\.x/);
  assert.match(html, /class="fxdel">- entity_id: light.old/);
  assert.match(html, /Also in the 2 other places using it/);
  assert.match(html, /actions\[0\]\.target\.entity_id/);
  await p._fxApply();
  assert.deepEqual(plain(calls.find((c) => c.type === 'system_hub/repair_apply')), { type: 'system_hub/repair_apply', ref_type: 'entity', old: 'light.old', new: 'light.new', targets: [{ kind: 'automation', id: 'automation.evening', hash: 'h1' }] });
  assert.equal(p._fx, null);
  assert.match(p._fxBand(), /Repaired: Evening/);
  assert.match(p._fxBand(), /data-action="fx_undo" data-repair="r1"/);
});

test('cleanup: Hide snoozes, ignores or excludes a finding; the Hidden view says why, with Show and the rules', async () => {
  const calls = [];
  const p = panel({ modules: ['orphans'], orphans: { broken: 1 } }, 'orphans', calls);
  const until = Date.now() / 1000 + 7 * 86400;
  p._answers = {
    'system_hub/references': {
      items: [{ kind: 'automation', id: 'automation.evening', name: 'Evening', edit: '/e', labels: ['Testing'], last_triggered: null,
        refs: [{ type: 'entity', id: 'light.old', suggestion: null, key: 'automation.evening|light.old', fp: 'f1', state: { new: false, times: 3 } }] }],
      checks: [], count: 1, counts: { automation: 1 }, checked: Date.now() / 1000, ignored: 1,
      hidden: [
        { kind: 'ref', key: 'automation.a|light.x', fp: 'f2', name: 'A', what: 'entity', id: 'light.x', reason: 'snoozed', until },
        { kind: 'ref', key: 'automation.b|light.y', fp: 'f3', name: 'B', what: 'entity', id: 'light.y', reason: 'rule', rule: { type: 'source', value: 'automation.b*' } },
        { kind: 'check', key: 's|attribute|x', fp: 'f4', name: 's', what: 'attribute', id: 'x', reason: 'ignored' },
      ],
      rules: [{ type: 'source', value: 'automation.b*' }],
    },
  };
  p._rfView = 'refs';
  p._render = () => {};
  p._load = async () => {};
  p._references();
  await tick();
  let html = p._content();
  assert.match(html, /Shown · 1/);
  assert.match(html, /Hidden · 3/);
  assert.match(html, /back ×3/);
  p._lcClick({ dataset: { key: 'automation.evening|light.old' } }, 'lc_menu');
  html = p._content();
  assert.match(html, /data-action="lc_snooze" data-key="automation.evening\|light.old" data-fp="f1" data-days="7"/);
  assert.match(html, /data-action="lc_snooze"[^>]*data-days=""[^>]*>Until it changes/);
  assert.match(html, /Label · Testing/);
  assert.match(html, /Source · automation.evening/);
  await p._lcClick({ dataset: { key: 'automation.evening|light.old', fp: 'f1', days: '' } }, 'lc_snooze');
  assert.deepEqual(plain(calls.find((c) => c.type === 'system_hub/references_snooze')), { type: 'system_hub/references_snooze', key: 'automation.evening|light.old', fp: 'f1', days: null });
  await p._lcClick({ dataset: { key: 'k', type: 'label', value: 'Testing' } }, 'lc_rule');
  assert.deepEqual(plain(calls.find((c) => c.type === 'system_hub/references_rule').rule), { type: 'label', value: 'Testing' });
  p._lcClick({ dataset: { view: 'hidden' } }, 'lc_view');
  html = p._content();
  assert.match(html, /Snoozed until/);
  assert.match(html, /Excluded by the rule Source · automation.b\*/);
  assert.match(html, /Ignored/);
  assert.match(html, /Hides 1/);
  // Show: a snooze woken, an ignore taken back; a rule is removed from the rules
  assert.equal((html.match(/data-action="lc_show"/g) || []).length, 2);
  await p._lcClick({ dataset: { key: 's|attribute|x', reason: 'ignored' } }, 'lc_show');
  assert.deepEqual(plain(calls.at(-2)), { type: 'system_hub/references_ignore', key: 's|attribute|x', ignore: false });
});

test('system tab: the disk forecast, and the Status tab warns before the disk is full', async () => {
  const fc = {
    disks: [{ entity_id: 'sensor.disk', name: 'Disk /', percent: 62, history: [55, 58, 60, 62], per_week: 2.6, days: 20, full: '2026-12-25', tone: 'warn' }],
    folders: [{ key: 'backups', size: 4 * 1024 ** 3, weekly: 620 * 1024 ** 2 }, { key: 'folder:mcp_backups', size: 1024, weekly: null }],
    measured: '2026-12-05',
    days: 30,
  };
  const p = panel({ system: [{ key: 'disk_use_percent', entity_id: 'sensor.disk', name: 'Disk /', state: '62', unit: '%' }], thresholds: {}, forecast: fc.disks[0] }, 'system');
  p._answers = { 'system_hub/forecast': fc };
  p._forecast();
  await tick();
  const html = p._forecast();
  assert.match(html, /Disk forecast/);
  assert.match(html, /Full in about 20 days/);
  assert.match(html, /\+2.6 points a week/);
  assert.match(html, /\+620 MiB a week/);
  assert.match(html, /mcp_backups/);
  const area = p._stArea('system');
  assert.equal(area[0], 'warn');
  assert.match(area[1], /Disk full in about 20 days/);
});

test('security: the certificates, the one that expires first first, counted on Logins', () => {
  const p = panel({ modules: ['security'], security: {} }, 'security');
  p._sc = {
    data: {
      refused: [],
      bans: [],
      users: [],
      tokens: [],
      addons: [],
      config: [],
      exposure: {},
      certificate_days: 30,
      certificates: [
        { source: 'file', where: '/ssl/fullchain.pem', names: ['ha.example.org'], issuer: "Let's Encrypt", self_signed: false, not_after: '2026-12-17T00:00:00Z', days: 12, tone: 'warn' },
        { source: 'url', where: 'ha.example.org', names: ['ha.example.org'], issuer: 'R11', self_signed: false, not_after: '2027-02-01T00:00:00Z', days: 58, tone: 'good' },
      ],
    },
  };
  const html = p._content();
  assert.match(html, /Certificates/);
  assert.match(html, /12 days left/);
  assert.match(html, /Seen at ha.example.org/);
  assert.equal(p._scSubTone('security'), 'warn');
  assert.match(p._stArea('security')[2], /Certificates expiring soon: 1/);
});

test('automations: the inactive ones, with nothing else found', async () => {
  const calls = [];
  const inactive = { days: 60, ignored: 0, list: [{ entity_id: 'automation.garden', name: 'Garden', last_triggered: null, enabled: true, edit: '/config/automation/edit/9', trace: null }] };
  const p = panel({ modules: ['automations'], automations: { available: false, inactive } }, 'automations', calls);
  p._render = () => {};
  p._load = async () => {};
  const html = p._content();
  assert.match(html, /Not run for 60 days/);
  assert.match(html, /never run/);
  assert.match(html, /data-action="ai_disable"/);
  assert.doesNotMatch(html, /dashboard\/add\?domain=/);
  assert.deepEqual(plain(p._stArea('automations').slice(0, 2)), ['info', 'Inactive: 1']);
  await p._inClick({ dataset: { entity: 'automation.garden' } }, 'ai_ignore');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/automations_ignore', entity_id: 'automation.garden' });
});

test('silent devices: the firmware view, installed one at a time', async () => {
  const calls = [];
  const p = panel({ modules: ['silent'], silent: { devices: [], integrations: [] } }, 'silent', calls);
  p._answers = {
    'system_hub/firmware': {
      coordinators: [{ device_id: 'c', name: 'Coordinator', network: 'zigbee', model: 'SONOFF EZSP', version: '7.4.4', entity_id: null, latest: null }],
      updates: [
        { entity_id: 'update.plug', device_id: 'p', name: 'Plug', network: 'zigbee', installed: '1', latest: '2', battery: false, installing: false, percentage: null },
        { entity_id: 'update.remote', device_id: 'r', name: 'Remote', network: 'zigbee', installed: '1', latest: '2', battery: true, installing: false, percentage: null },
      ],
    },
  };
  p._slView = 'firmware';
  p._render = () => {};
  p._content();
  await tick();
  const html = p._content();
  assert.match(html, /data-view="firmware" aria-pressed="true"/);
  assert.match(html, /Coordinator/);
  assert.match(html, /Update all \(2\)/);
  assert.match(html, /on battery/);
  // Zigbee2MQTT only asks for the install: the next one waits until this one is over
  let sleeps = 0;
  p._hass.states = { 'update.plug': { state: 'on', attributes: { in_progress: true } } };
  p._fwSleep = async () => {
    sleeps += 1;
    if (sleeps === 3) p._hass.states['update.plug'] = { state: 'off', attributes: { in_progress: false } };
  };
  await p._fwAll();
  assert.equal(sleeps, 4); // plug: 2 s then two polls; remote: 2 s
  assert.deepEqual(
    plain(calls).filter((c) => c.service === 'install').map((c) => c.data.entity_id),
    ['update.plug', 'update.remote'],
  );
});

test('settings: the weekly report section, edited then saved, and its preview', async () => {
  const calls = [];
  const p = panel({ modules: [] }, 'settings', calls);
  const settings = { enabled: false, weekday: 'sun', time: '19:00', notify_services: [], persistent: true, skip_if_ok: false, sections: ['updates'] };
  p._answers = {
    'system_hub/report': {
      settings,
      notify_services: ['notify.mobile_app_phone'],
      weekdays: ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'],
      parts: [
        { key: 'updates', tone: 'warn', text: '2 updates waiting: Core, Mushroom' },
        { key: 'backups', tone: 'good', text: 'Last backup 2026-12-05 03:12' },
        { key: 'firmware', tone: null, text: null, module: 'silent', off: true, failed: false },
        { key: 'disk', tone: null, text: null, module: null, off: false, failed: true },
        { key: 'startup', tone: null, text: null, module: 'startup', off: false, failed: false },
      ],
      title: 'System Hub weekly report · 2026-12-06',
      empty: 'Nothing to report.',
    },
  };
  p._render = () => {};
  p._toast = (m) => calls.push({ toast: m });
  p._setView = 'report';
  p._settings();
  await tick();
  let html = p._settings();
  assert.match(html, /Weekly report/);
  assert.match(html, /Needs Silent devices, turned off in Modules/);
  assert.match(html, /Unavailable for now/);
  assert.match(html, /Nothing to say yet/);
  // The preview shows only the parts ticked
  assert.match(html, /rpbubble[\s\S]*2 updates waiting/);
  assert.doesNotMatch(html.slice(html.indexOf('rpbubble')), /Last backup/);
  assert.match(html, /data-action="rp_save"[^>]*disabled/);
  // Edited: turned on, Monday, the phone, the backups ticked; the preview follows before it is saved
  for (const [action, value] of [['rp_enabled'], ['rp_day', 'mon'], ['rp_notify', 'notify.mobile_app_phone'], ['rp_part', 'backups']]) {
    p._inClick({ dataset: { value } }, action);
  }
  html = p._settings();
  assert.match(html.slice(html.indexOf('rpbubble')), /Last backup/);
  assert.doesNotMatch(html, /data-action="rp_save"[^>]*disabled/);
  await p._inClick({ dataset: {} }, 'rp_send');
  const sent = plain(calls.find((c) => c.type === 'system_hub/report_save'));
  assert.equal(sent.send, true);
  assert.deepEqual(sent.settings, { ...settings, enabled: true, weekday: 'mon', notify_services: ['notify.mobile_app_phone'], sections: ['updates', 'backups'] });
  await p._inClick({ dataset: {} }, 'rp_save');
  const saved = plain(calls.filter((c) => c.type === 'system_hub/report_save').at(-1));
  assert.equal(saved.send, false);
  assert.deepEqual(plain(calls.filter((c) => c.toast).map((c) => c.toast)), ['Report sent', 'Saved']);
});

test('settings: six sub-tabs, as the mockups; Notifications lists where each module sends its notifications', async () => {
  const calls = [];
  const p = panel({ modules: ['security', 'batteries'], tabs: [] }, 'settings', calls);
  p._render = () => {};
  const tabs = p._subtabs();
  assert.deepEqual([...tabs.matchAll(/data-view="(\w+)"/g)].map((m) => m[1]), ['modules', 'notifications', 'plugs', 'report', 'events', 'display']);
  assert.match(tabs, /data-view="modules" aria-selected="true"/);
  // Modules first, without Display (its own sub-tab now)
  assert.match(p._settings(), /Modules and tabs/);
  assert.doesNotMatch(p._settings(), /data-action="hide_header"/);
  p._answers = {
    'system_hub/notifications': {
      maintenance: true,
      modules: [
        { module: 'security', on: true, services: ['notify.mobile_app_phone'], persistent: true },
        { module: 'batteries', on: false, services: [], persistent: false },
        { module: 'report', on: true, services: [], persistent: true },
      ],
    },
  };
  p._onClick({ target: { closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'set_view', view: 'notifications' } } : null) } });
  assert.equal(p._setView, 'notifications');
  p._settings();
  await tick();
  const html = p._settings();
  assert.match(html, /mobile_app_phone/);
  assert.match(html, /Notifications off/);
  assert.match(html, /Paused now/);
  assert.match(html, /data-action="cfg_toggle" data-module="security"/);
  assert.match(html, /data-action="set_view" data-view="report"/);
  p._setView = 'display';
  assert.match(p._settings(), /data-action="hide_header"/);
});

test('settings → plugs (#262): each plug, its status and devices; edited and saved as a whole list', async () => {
  const calls = [];
  const plugs = [
    { switch: 'switch.tv_plug', name: 'TV plug', area: 'Living room', status: 'off', powered_off: true, when_unavailable: true, grace: 5, devices: [{ id: 'tv', name: 'Living room TV' }, { id: 'gone', name: null, missing: true }] },
    { switch: 'switch.office_pc', name: 'Office PC plug', area: null, status: 'starting', powered_off: true, when_unavailable: false, grace: 10, devices: [{ id: 'pc', name: 'Gaming PC agent' }] },
  ];
  const p = panel({ modules: ['watchdog'], tabs: [], powered: { plugs, off: 3 }, watchdog: { power_cycles: [{ switch: 'switch.office_pc' }] } }, 'settings', calls);
  p._render = () => {};
  p._setView = 'plugs';
  let html = p._settings();
  assert.match(html, /Powered by a plug · 2/);
  assert.match(html, /TV plug <span class="pill ">Off<\/span>[\s\S]*?switch\.tv_plug · Living room[\s\S]*?Living room TV[\s\S]*?ntchip pwmissing/);
  assert.match(html, /Office PC plug <span class="pill info">Just switched on<\/span>/);
  assert.doesNotMatch(html, /pwform/);
  // Edited: its form, the power cycle note, Remove; saved with the whole list
  await p._pwClick({ dataset: { index: '1' } }, 'pw_edit');
  html = p._settings();
  assert.match(html, /class="cfgform pwform"/);
  assert.match(html, /also power cycles a device in the Sentinel/);
  assert.match(html, /data-action="pw_remove"/);
  p._pw.data = { ...p._pw.data, grace: 3 };
  p._answers = { 'system_hub/powered_save': { plugs: [], off: 0 } };
  await p._pwClick({ dataset: {} }, 'pw_save');
  const saved = calls.find((c) => c.type === 'system_hub/powered_save');
  assert.deepEqual(JSON.parse(JSON.stringify(saved.plugs)), [
    { switch: 'switch.tv_plug', devices: ['tv', 'gone'], when_unavailable: true, grace: 5 },
    { switch: 'switch.office_pc', devices: ['pc'], when_unavailable: false, grace: 3 },
  ]);
  assert.equal(p._pw.edit, null);
  // A refusal in its words
  p._state.powered = { plugs, off: 3 };
  await p._pwClick({ dataset: {} }, 'pw_add');
  p._pw.data = { switch: 'switch.tv_plug', devices: ['tv'] };
  p._hass.callWS = async () => {
    throw { code: 'device_twice', message: 'On two plugs' };
  };
  await p._pwClick({ dataset: {} }, 'pw_save');
  assert.match(p._settings(), /A device can be on one plug only/);
});

test('powered off on purpose (#262): grey in Silent devices and in the Sentinel, never silent', () => {
  const p = panel(
    {
      modules: ['silent', 'watchdog'],
      tabs: ['silent', 'watchdog'],
      powered: { plugs: [{ switch: 'switch.strip' }], off: 1 },
      silent: {
        tracked: 3,
        ignored: 0,
        integrations: ['zha'],
        devices: [
          { device_id: 'c', name: 'Cellar sensor', integration: 'zha', silent: true, last_heard: new Date(Date.now() - 3 * 864e5).toISOString(), battery: true, level: 60 },
          { device_id: 'l', name: 'Floor lamp', area: 'Living room', integration: 'zha', silent: false, last_heard: new Date().toISOString(), powered_off: { switch: 'switch.strip', name: 'Living room strip', status: 'off', since: new Date(Date.now() - 36e5).toISOString() } },
        ],
      },
      watchdog: { unavailable: [], history: [], power_cycles: [], unpowered: [{ entry_id: 'e', domain: 'braviatv', title: 'Bravia', plugs: ['TV plug'] }] },
    },
    'silent',
  );
  const silent = p._silentList();
  assert.match(silent, /<b>1<\/b>[\s\S]*?Silent/);
  assert.match(silent, /<b>1<\/b>[\s\S]*?Powered off/);
  assert.match(silent, /Floor lamp<\/div><div class="s">Living room · ZHA · Living room strip off · [^<]+<\/div>[\s\S]*?Powered off/);
  assert.doesNotMatch(silent, /data-action="sl_ignore" data-device="l"/);
  const sentinel = p._watchdog();
  assert.match(sentinel, /Bravia<\/div><div class="s">braviatv · TV plug off on purpose: not reloaded/);
});

test('settings: alert channels, each switched and saved at once', async () => {
  const calls = [];
  const p = panel({ modules: ['batteries', 'containers'], tabs: [] }, 'settings', calls);
  p._render = () => {};
  p._setView = 'notifications';
  p._answers = {
    'system_hub/notifications': {
      maintenance: false,
      modules: [
        { module: 'batteries', on: true, services: [], persistent: true },
        { module: 'containers', on: true, services: ['notify.mobile_app_phone'], persistent: true },
      ],
      alerts: [
        { kind: 'batteries_reminder', module: 'batteries', severity: 'warning', channels: { persistent: true, mobile: true } },
        { kind: 'containers_back', module: 'containers', severity: 'info', channels: { mobile: true } },
      ],
    },
    'system_hub/notifications_save': {
      alerts: [
        { kind: 'batteries_reminder', module: 'batteries', severity: 'warning', channels: { persistent: false, mobile: true } },
        { kind: 'containers_back', module: 'containers', severity: 'info', channels: { mobile: true } },
      ],
    },
  };
  p._settings();
  await tick();
  let html = p._settings();
  assert.match(html, /Alert channels/);
  assert.match(html, /data-action="cfg_alert" data-kind="batteries_reminder" data-channel="persistent" aria-pressed="true"/);
  // No notify action for the batteries: the mobile channel says so
  assert.match(html, /class="nach on empty"[^>]*data-channel="mobile"[^>]*title="No notify action chosen/);
  // Containers' notifications on: its rows are not dimmed
  assert.doesNotMatch(html, /narow off/);
  // A container back has no persistent channel: its place is kept, empty
  assert.match(html, /class="nach none" aria-hidden="true"/);
  assert.doesNotMatch(html, /data-kind="containers_back" data-channel="persistent"/);
  p._onClick({
    target: {
      closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'cfg_alert', kind: 'batteries_reminder', channel: 'persistent' } } : null),
    },
  });
  await tick();
  const save = calls.find((c) => c.type === 'system_hub/notifications_save');
  assert.equal(JSON.stringify(save.alerts), JSON.stringify({ batteries_reminder: { persistent: false } }));
  html = p._settings();
  assert.match(html, /data-kind="batteries_reminder" data-channel="persistent" aria-pressed="false"/);
});

test('settings: one alert channel save at a time, and a failed one is undone', async () => {
  const calls = [];
  const p = panel({ modules: ['batteries'], tabs: [] }, 'settings', calls);
  p._render = () => {};
  p._setView = 'notifications';
  const toasts = [];
  p._toast = (text) => toasts.push(text);
  const alerts = () => [{ kind: 'batteries_reminder', module: 'batteries', severity: 'warning', channels: { persistent: true, mobile: true } }];
  p._answers = {
    'system_hub/notifications': { maintenance: false, modules: [{ module: 'batteries', on: true, services: ['notify.x'], persistent: true }], alerts: alerts() },
  };
  p._settings();
  await tick();
  // The first save hangs: the whole matrix waits, a second switch is ignored
  let release;
  p._hass.callWS = (msg) => {
    calls.push(msg);
    return msg.type === 'system_hub/notifications_save' ? new Promise((_res, rej) => (release = rej)) : Promise.resolve(p._answers[msg.type]);
  };
  const click = (channel) =>
    p._onClick({
      target: {
        closest: (sel) => (sel === '[data-action]' ? { dataset: { action: 'cfg_alert', kind: 'batteries_reminder', channel } } : null),
      },
    });
  click('persistent');
  await tick();
  assert.match(p._settings(), /data-channel="mobile" aria-pressed="true"[^>]* disabled/);
  click('mobile');
  await tick();
  assert.equal(calls.filter((c) => c.type === 'system_hub/notifications_save').length, 1);
  // It fails: the switch goes back, the error is shown, the matrix is free again
  release(new Error('boom'));
  await tick();
  const html = p._settings();
  assert.match(html, /data-channel="persistent" aria-pressed="true"/);
  assert.doesNotMatch(html, /data-action="cfg_alert"[^>]* disabled/);
  assert.equal(toasts.length, 1);
  assert.match(toasts[0], /boom/);
  // The batteries' notifications turned off: their rows dimmed, saying so
  p._inData('nt').modules[0].on = false;
  assert.match(p._settings(), /class="row cfgrow narow off"[\s\S]*Notifications off/);
});

test('firmware: every device with its firmware, by network', () => {
  const p = panel({ modules: ['silent'] }, 'silent');
  p._render = () => {};
  const devices = [
    { device_id: 'a', name: 'ZLinky', network: 'zigbee', integration: 'zha', version: '0x00000001', latest: null, status: 'unknown', entity_id: 'update.zlinky', battery: false },
    { device_id: 'b', name: 'Blind', network: 'matter', version: '2.1', latest: null, status: 'none', entity_id: null, battery: false },
  ];
  let html = p._fwInventory(devices);
  assert.match(html, /ZLinky/);
  assert.match(html, /Not checked/);
  assert.match(html, /No OTA update/);
  assert.match(html, /data-more="update.zlinky"/);
  // Its integration named, and why it is not checked for it (ZHA only: no Zigbee2MQTT device in the list)
  assert.match(html, /Zigbee · ZHA/);
  assert.match(html, /ZHA — add an OTA provider/);
  assert.doesNotMatch(html, /Zigbee2MQTT —/);
  p._inClick({ dataset: { value: 'matter' } }, 'fw_net');
  html = p._fwInventory(devices);
  assert.doesNotMatch(html, /ZLinky/);
  assert.match(html, /Blind/);
  assert.equal(p._fwInventory([]), '');
});

test('#237: explain the full backup requirement only for the Supervisor backup warning', () => {
  const issue = { type: 'no_current_backup', context: 'system', uuid: 'b', suggestions: [{ type: 'create_full_backup', uuid: 'fix' }] };
  const p = panel({ host: { issues: [issue], unhealthy: [], unsupported: [] } }, 'host');
  const html = p._hostHealth();
  assert.match(html, /No recent full backup/);
  assert.match(html, /An automatic backup can be partial/);
  assert.match(html, /hh_apply/);
  assert.match(html, /hh_dismiss/);
  issue.type = 'another_issue';
  assert.doesNotMatch(p._hostHealth(), /An automatic backup can be partial/);
});

test('#259: cross-check no_current_backup levels on Status and Host health, and confirm encryption/location before full backup', async () => {
  const issue = { type: 'no_current_backup', context: 'system', uuid: 'b', suggestions: [{ type: 'create_full_backup', uuid: 'fix-full' }] };
  const nowIso = new Date(Date.now() - 3600 * 1000).toISOString();
  const baseState = {
    loaded: true,
    modules: [],
    tabs: ['status', 'system'],
    system: [],
    host: {
      available: true,
      unhealthy: [],
      unsupported: [],
      issues: [issue],
      host: {},
      reboot: false,
      under_voltage: false,
      tone: 'good',
      backup_check: {
        status: 'covered',
        backup_name: 'Nightly',
        backup_date: nowIso,
        days_until_stale: 30,
        missing: [],
        unverified: [],
        excluded_optional: ['media'],
      },
      backup_target: { encrypted: false, location: 'mount', mount: 'nas_backup' },
    },
  };
  const p = panel(baseState, 'system_host');
  // 1. Covered: no Status penalty, Status tile says All good, Host health keeps original issue visible
  assert.equal(p._stTone().score, 100);
  assert.deepEqual([...p._stArea('system_host').slice(0, 2)], ['good', 'All good']);
  let html = p._hostHealth();
  assert.match(html, /No recent full backup/);
  assert.match(html, /Covered/);
  assert.match(html, /Nightly/);
  assert.match(html, /Media folder/);
  assert.match(html, /Supervisor classifies it as partial/);

  // 2. Pre-launch confirmation shows encryption & destination before calling system_hub/host_fix
  const calls = [];
  p._hass.callWS = async (msg) => {
    calls.push(msg);
    if (msg.type === 'system_hub/state') return baseState;
    return {};
  };
  p._render = () => {};
  await p._inClick({ dataset: { uuid: 'fix-full', kind: 'create_full_backup' } }, 'hh_apply');
  assert.equal(calls.length, 0);
  html = p._hostHealth();
  assert.match(html, /role="alertdialog"/);
  assert.match(html, /not encrypted/);
  assert.match(html, /network storage “nas_backup”/);
  await p._inClick({ dataset: {} }, 'hh_apply_cancel');
  assert.doesNotMatch(p._hostHealth(), /role="alertdialog"/);
  await p._inClick({ dataset: { uuid: 'fix-full', kind: 'create_full_backup' } }, 'hh_apply');
  await p._inClick({ dataset: { uuid: 'fix-full' } }, 'hh_apply_confirm');
  assert.equal(calls.filter((c) => c.type === 'system_hub/host_fix' && c.action === 'apply').length, 1);

  // 3. Partial: -5 penalty, Status & Host health list missing components
  baseState.host.tone = 'warn';
  baseState.host.backup_check = {
    status: 'partial',
    backup_name: 'Manual',
    backup_date: nowIso,
    days_until_stale: 30,
    missing: [{ kind: 'database' }, { kind: 'addon', slug: 'core_mosquitto', name: 'Mosquitto broker' }],
    unverified: [],
    excluded_optional: [],
  };
  assert.equal(p._stTone().score, 95);
  assert.deepEqual([...p._stArea('system_host').slice(0, 2)], ['warn', 'Incomplete backup']);
  assert.match(p._stArea('system_host')[2], /History \(database\), Mosquitto broker/);
  html = p._hostHealth();
  assert.match(html, /Incomplete/);
  assert.match(html, /History \(database\), Mosquitto broker/);

  // 4. None: -15 penalty, red tone
  baseState.host.tone = 'bad';
  baseState.host.backup_check = { status: 'none', days_until_stale: 30, missing: [], unverified: [], excluded_optional: [] };
  assert.equal(p._stTone().score, 85);
  assert.deepEqual([...p._stArea('system_host').slice(0, 2)], ['bad', 'No recent backup']);
  html = p._hostHealth();
  assert.match(html, /No backup found within the last 30 days/);

  // 5. Unknown: -5 penalty, clearly marked unverified
  baseState.host.tone = 'warn';
  baseState.host.backup_check = { status: 'unknown', reason: 'metadata_unavailable', missing: [], unverified: [], excluded_optional: [] };
  assert.equal(p._stTone().score, 95);
  assert.match(p._stArea('system_host')[2], /Backup coverage unverified/);
  assert.match(p._hostHealth(), /Backup coverage could not be verified/);
});

test('#236: a good VM backup removes the native failed-attempt cap only with a selected source', () => {
  const p = panel({ backups: { max_age: 3 }, system: [{key:'backup_last_attempted_automatic_backup',state:new Date().toISOString()}] }, 'backups');
  assert.equal(p._bkSummary().failed, true);
  p._state.backups.selected = { source:'both', last:new Date().toISOString(), failed:false, vm:'sensor.vm_100_last_backup' };
  assert.equal(p._bkSummary().tone, 'good');
  assert.equal(p._bkSummary().failed, false);
  p._state.backups.selected.failed = true;
  assert.equal(p._bkSummary().tone, 'bad');
});

test('the YAML tab: the document read, checked before it is applied, what is wrong path by path', async () => {
  const calls = [];
  const p = panel({ modules: ['logs'], tabs: [] }, 'yaml', calls);
  p._render = () => {};
  p._answers = { 'system_hub/options_yaml': { yaml: 'logs:\n  threshold: 10\n', hidden: '<hidden>' } };
  p._content();
  await tick();
  let html = p._content();
  assert.match(html, /<textarea class="ymtext" data-draft="yaml_text"[^>]*>logs:\n {2}threshold: 10\n<\/textarea>/);
  // The band: as saved, Apply off; the source pill, the editor
  assert.match(html, /As saved/);
  assert.match(html, /class="pill srcpill grey">Saved by Home Assistant</);
  assert.match(html, /data-action="ym_ask"[^>]*disabled/);
  // Its own tab, before Settings; no YAML pill in the headers any more (as House Rules), Export and Import beside Copy
  assert.deepEqual([...p._tabs()].slice(-2), ['yaml', 'settings']);
  p._tab = 'logs';
  assert.doesNotMatch(p._banner(), /data-action="go_yaml"/);
  p._tab = 'yaml';
  assert.match(html, /class="ymhead"[\s\S]*?data-action="ym_copy"[\s\S]*?data-action="ym_export"[\s\S]*?data-action="ym_import"[\s\S]*?<\/div><div class="ymgrid"><textarea/);
  assert.doesNotMatch(html, /ymfoot/);
  p._draft.yaml_text = 'logs:\n  threshold: 12\n';
  // Edited: Apply off until a check finds changes
  assert.match(p._content(), /data-action="ym_ask"[^>]*disabled/);
  p._answers['system_hub/options_yaml_apply'] = { valid: true, errors: [], changes: [{ path: 'logs.threshold', old: 10, new: 12 }], applied: false };
  await p._ymClick('ym_check');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/options_yaml_apply', yaml: 'logs:\n  threshold: 12\n', dry_run: true });
  html = p._content();
  assert.match(html, /<code>logs\.threshold<\/code>[\s\S]*?10 → <b>12<\/b>/);
  assert.doesNotMatch(html, /data-action="ym_ask"[^>]*disabled/);
  assert.match(html, /Before applying[\s\S]*?<code>logs\.threshold<\/code>/);
  assert.match(html, /<b>1<\/b><\/div><div class="s">lines changed, not applied/);
  assert.match(p._banner(), /class="shpill">1 lines edited</);
  // Edited again: the check no longer holds
  p._draft.yaml_text = 'logs: [1]\n';
  assert.match(p._content(), /Check the document to see what it changes/);
  assert.match(p._content(), /data-action="ym_ask"[^>]*disabled/);
  p._answers['system_hub/options_yaml_apply'] = { valid: false, errors: [{ path: 'logs', code: 'bad_type', detail: 'map' }], changes: [], applied: false };
  await p._ymClick('ym_check');
  assert.match(p._content(), /<code>logs<\/code>[\s\S]*?Another kind of value than the one saved \(map\)/);
  // Discard: back to the text saved
  p._ymClick('ym_revert');
  assert.equal(p._draft.yaml_text, 'logs:\n  threshold: 10\n');
});

test('the YAML tab with system_hub.yaml: the file shown with its comments, where it is and what it includes', async () => {
  const p = panel({ modules: ['logs'], tabs: [] }, 'yaml', []);
  p._render = () => {};
  const file = { name: 'system_hub.yaml', mtime: 1, included: ['system_hub/logs.yaml'], invalid: null };
  p._answers = { 'system_hub/options_yaml': { yaml: '# mine\nlogs: !include system_hub/logs.yaml\n', hidden: '<hidden>', file } };
  p._content();
  await tick();
  const html = p._content();
  assert.match(html, /class="pill srcpill">YAML<\/span><span class="grow srcsub">The whole \/config\/system_hub\.yaml, as written/);
  assert.match(html, />[#] mine\nlogs: !include system_hub\/logs\.yaml\n<\/textarea>/);
  assert.match(html, /they stay saved in System Hub/);
  // Settings → Modules opens with where the settings live: the file, when it changed, Reload, what it includes
  const card = p._ymSourceCard();
  assert.match(card, /Configuration file[\s\S]*?<code class="grow">\/config\/system_hub\.yaml<\/code>[\s\S]*?Modified at[\s\S]*?data-action="ym_reload"/);
  assert.match(card, /Includes system_hub\/logs\.yaml/);
  assert.match(card, /kept as system_hub\.yaml\.bak/);
  p._ym.file = { ...file, invalid: 'logs: bad_type (map)' };
  assert.match(p._content(), /Not applied, the options in use are kept: logs: bad_type \(map\)/);
  assert.match(p._ymSourceCard(), /class="srcnote bad">Not applied/);
});

test('containers: the Supervisor plugins in one row of chips, one down on its own row; a module settings card', async () => {
  const plugin = (name, extra = {}) => ({ name, slug: name.toLowerCase(), container: `hassio_${name.toLowerCase()}`, kind: 'plugin', state: 'started', version: '2026.10.0', version_latest: '2026.10.0', memory_usage: 4194304, ...extra });
  const state = {
    modules: ['containers'],
    containers: { containers: [{ name: 'Core', container: 'homeassistant', kind: 'core', state: 'started' }, plugin('Audio'), plugin('DNS', { update_available: true, version_latest: '2026.11.0' }), plugin('CLI', { state: 'stopped', down: true })] },
  };
  const calls = [];
  const p = panel(state, 'containers', calls);
  p._render = () => {};
  p._answers = { 'system_hub/options_yaml': { yaml: '', options: { containers: { scan_interval: 60, internal_thing: 1 } } } };
  p._content();
  await tick();
  const html = p._content();
  const group = html.match(/<div class="item ctgroup warn">[\s\S]*?<\/div><\/div><\/div>/)[0];
  assert.match(group, /Supervisor plugins · 2/);
  assert.match(group, /Updates: 1/);
  assert.match(group, /<div class="ctchip warn" title="hassio_dns · RAM 4\.00 MiB"><div class="n">DNS <span class="upd">↑ 2026\.11\.0<\/span>/);
  assert.match(group, /<div class="ctchip" title="hassio_audio[^"]*"><div class="n">Audio<\/div><div class="s mono">2026\.10\.0 · 4\.00 MiB/);
  // The one down: its own row, not in the group
  assert.doesNotMatch(group, /CLI/);
  assert.match(html, /<div class="item bad">[\s\S]*?CLI/);
  // The module's settings its form names, read only, with Edit and YAML
  const card = html.match(/<ha-card class="list mscard">[\s\S]*?<\/ha-card>/)[0];
  assert.match(card, /<b>60<\/b>/);
  assert.doesNotMatch(card, /internal_thing/);
  assert.match(card, /data-action="ms_edit"[^>]*data-module="containers"/);
  assert.match(card, /data-action="go_yaml"/);
});

test('database, energy: each source checked, jumps, gaps and resets found, standing load, rooms, a replacement previewed', async () => {
  const calls = [];
  const p = panel({ modules: ['database'], tabs: ['database'] }, 'database', calls);
  p._render = () => {};
  const hour = 3600000;
  const now = Date.UTC(2026, 11, 19, 12);
  const from = now - 30 * 24 * hour;
  const series = (fn, skip = () => false) => {
    const rows = [];
    for (let at = from; at < now; at += hour) if (!skip(at)) rows.push({ start: at, change: fn(at) });
    return rows;
  };
  const night = (at) => [2, 3, 4].includes(new Date(at).getHours());
  const grid = series((at) => (night(at) ? 0.18 : 0.6));
  const washer = series((at) => (at === from + 100 * hour ? 4812 : 0.1));
  const solar = series(() => 0.5, (at) => at >= from + 200 * hour && at < from + 206 * hour);
  const gas = series((at) => (at === from + 50 * hour ? -12 : 0.2));
  p._hass.states = { 'sensor.washer': { attributes: { friendly_name: 'Washer energy' } }, 'sensor.washer_v2': { attributes: { state_class: 'total_increasing' } } };
  p._hass.entities = { 'sensor.washer': { area_id: 'laundry' } };
  p._hass.areas = { laundry: { name: 'Laundry' } };
  p._hass.devices = {};
  p._eq = {
    at: Date.now(),
    data: {
      prefs: {},
      validation: { energy_sources: [[{ type: 'entity_state_class_measurement_no_last_reset', affected_entities: [['sensor.grid', 'measurement']] }], [], []], device_consumption: [[]] },
      sources: [
        { stat: 'sensor.grid', kind: 'grid', role: 'import', index: 0 },
        { stat: 'sensor.solar', kind: 'solar', role: 'source', index: 1 },
        { stat: 'sensor.gas', kind: 'gas', role: 'source', index: 2 },
        { stat: 'sensor.washer', kind: 'device', role: 'device', index: 0 },
      ],
      stats: { 'sensor.grid': grid, 'sensor.washer': washer, 'sensor.solar': solar, 'sensor.gas': gas },
      meta: [
        { statistic_id: 'sensor.grid', statistics_unit_of_measurement: 'kWh', unit_class: 'energy', has_sum: true },
        { statistic_id: 'sensor.washer', statistics_unit_of_measurement: 'kWh', unit_class: 'energy', has_sum: true },
        { statistic_id: 'sensor.washer_v2', statistics_unit_of_measurement: 'kWh', unit_class: 'energy', has_sum: true },
        { statistic_id: 'sensor.gas', statistics_unit_of_measurement: 'm³', unit_class: 'volume', has_sum: true },
      ],
      from,
      now,
    },
  };
  p._dbView = 'energy';
  let html = p._content();
  assert.match(html, /data-action="db_view" data-view="energy"[^>]*aria-pressed="true"/);
  assert.match(html, /state class measurement without last_reset/);
  assert.match(html, /Washer energy[\s\S]*?jump of 4[,.]?812 kWh/);
  assert.match(html, /6 hours missing from/);
  assert.match(html, /drop of -12 m³/);
  assert.match(html, /<b>3<\/b><\/div><div class="s">sources with a problem/);
  assert.match(html, /<b>180 W<\/b>/);
  assert.match(html, /Laundry/);
  // Opened: the correction of the jump, the replacement preview
  p._eqClick({ dataset: { stat: 'sensor.washer' } }, 'eq_open');
  p._draft['eq_new:sensor.washer'] = 'sensor.washer_v2';
  p._hass.callWS = async (msg) => {
    calls.push(msg.type);
    return { [msg.statistic_ids[0]]: [{ start: msg.statistic_ids[0] === 'sensor.washer' ? Date.UTC(2025, 0, 1) : Date.UTC(2026, 11, 1), change: 1 }] };
  };
  p._content();
  await tick();
  await tick();
  html = p._content();
  assert.match(html, /Correct the jump of/);
  assert.match(html, /href="\/developer-tools\/statistics"/);
  assert.match(html, /sensor\.washer_v2[\s\S]*?>compatible</);
  assert.match(html, /the current one since[\s\S]*?2025[\s\S]*?this one since[\s\S]*?2026/);
  assert.doesNotMatch(html, /<option value="sensor.gas"/);
});

test('database, statistics: the heaviest first, a unit changed corrected step by step, export required before applying', async () => {
  const calls = [];
  const p = panel({ modules: ['database'], tabs: ['database'] }, 'database', calls);
  p._render = () => {};
  const stat = (id, size, extra = {}) => ({ statistic_id: id, unit: 'W', rows: 100, short_rows: 2000, first: 1700000000, last: 1760000000, size, energy: false, reason: null, ...extra });
  p._rs = {
    data: {
      statistics: [stat('sensor.papp', 300000, { unit: 'VA' }), stat('sensor.index', 200000, { energy: true }), stat('sensor.old', 100000, { reason: 'gone' })],
      count: 3,
      rows: 6300,
      size: 600000,
      orphaned: 1,
      issues: { 'sensor.papp': [{ type: 'units_changed', data: { statistic_id: 'sensor.papp', state_unit: 'W', metadata_unit: 'kW', state_unit_class: 'power', supported_unit: 'kW' } }] },
    },
  };
  p._dbView = 'stats';
  const html = p._content();
  assert.match(html, /data-view="stats"[^>]*aria-pressed="true"/);
  assert.match(html, /<b>1<\/b><\/div><div class="s">units changed/);
  assert.match(html, /sensor\.papp[\s\S]*?unit changed kW → W[\s\S]*?data-action="rs_open" data-id="sensor.papp"/);
  assert.match(html, /sensor\.index[\s\S]*?>Energy</);
  assert.match(html, /sensor\.old[\s\S]*?Entity gone/);
  p._rsClick({ dataset: { id: 'sensor.papp' } }, 'rs_open');
  assert.match(p._content(), /its whole history/);
  // Apply stays off until the export
  assert.match(p._content(), /data-step="apply"[^>]*disabled/);
  p._rsClick({ dataset: {} }, 'rs_next');
  assert.match(p._content(), /kW → W can&#39;t be converted: only the unit is renamed/);
  p._rsClick({ dataset: {} }, 'rs_next');
  p._rsClick({ dataset: {} }, 'rs_next');
  assert.equal(p._rsFix.step, 'export');
  const sent = [];
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    if (msg.type === 'recorder/statistics_during_period') return { 'sensor.papp': [{ start: 0, mean: 1 }] };
    if (msg.type === 'system_hub/statistics_all') return p._rs?.data || {};
    if (msg.type === 'recorder/validate_statistics') return { 'sensor.papp': [{ type: 'units_changed', data: { state_unit: 'W', metadata_unit: 'kW', supported_unit: 'kW' } }] };
    return null;
  };
  context.document.createElement = () => ({ click() {} });
  context.URL = { createObjectURL: () => 'blob:', revokeObjectURL() {} };
  context.Blob = class {};
  await p._rsClick({ dataset: {} }, 'rs_csv');
  assert.equal(p._rsFix.exported, true);
  p._rsClick({ dataset: {} }, 'rs_next');
  assert.match(p._content(), /rename its unit from kW to W without converting/);
  const all = p._rs.data;
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    if (msg.type === 'system_hub/statistics_all') return all;
    if (msg.type === 'recorder/validate_statistics') return all.issues;
    return null;
  };
  await p._rsClick({ dataset: {} }, 'rs_apply');
  assert.deepEqual(sent.find((m) => m.type.startsWith('recorder/update_statistics_metadata')), { type: 'recorder/update_statistics_metadata', statistic_id: 'sensor.papp', unit_class: 'power', unit_of_measurement: 'W' });
  assert.ok(!sent.some((m) => m.type === 'recorder/change_statistics_unit'));
  assert.equal(p._rsFix, null);
});

test('security, access review: the riskiest first, a revocation shows what it stops, an address kept as known', async () => {
  const calls = [];
  const p = panel({ modules: ['security'], tabs: ['security'] }, 'security_accounts', calls);
  p._render = () => {};
  p._in = {
    ac: {
      at: Date.now(),
      data: {
        items: [
          { kind: 'new_ip', level: 'bad', user: 'Julien', user_id: 'u1', ip: '1.1.1.1', token_id: 't1', client: 'Node-RED', last_used: Date.now() / 1000 - 60 },
          { kind: 'exposed', level: 'warn', count: 142, by_assistant: { conversation: 142 }, sensitive: ['lock.front'] },
          { kind: 'new_app', level: 'warn', name: 'Julien phone', user: 'Julien', created: Date.now() / 1000 - 86400, entry_id: 'm1' },
          { kind: 'reauth', level: 'info', name: 'Netatmo', domain: 'netatmo' },
        ],
        effects: { t1: { kind: 'token', name: 'Node-RED', user: 'Julien', last_used: Date.now() / 1000 - 60 } },
        first: false,
      },
    },
  };
  let html = p._acCard();
  assert.match(html, /Access review/);
  assert.match(html, /Used from a new address: 1\.1\.1\.1[\s\S]*?Julien · Node-RED/);
  assert.match(html, /142 entities exposed to the assistants[\s\S]*?1 sensitive: lock\.front/);
  assert.match(html, /New mobile app: Julien phone/);
  assert.match(html, /Sign-in asked again: Netatmo/);
  await p._acClick({ dataset: { token: 't1' } }, 'ac_ask');
  html = p._acCard();
  assert.match(html, /Revoke the token “Node-RED”\? Whatever uses it loses its access at once/);
  const sent = [];
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    if (msg.type === 'system_hub/access_known') return { items: [], effects: {}, first: false };
    return { revoked: 't1' };
  };
  await p._acClick({ dataset: { token: 't1' } }, 'ac_revoke_go');
  assert.deepEqual(sent[0], { type: 'system_hub/security_revoke', token_id: 't1' });
  await p._acClick({ dataset: { user: 'u1', ip: '1.1.1.1' } }, 'ac_known');
  assert.deepEqual(sent.find((m) => m.type === 'system_hub/access_known'), { type: 'system_hub/access_known', user_id: 'u1', ip: '1.1.1.1' });
  assert.match(p._acCard(), /Nothing new opens the house/);
});

test('configuration, voice assistants: a missing engine, failed runs, a sentence tested without being carried out', async () => {
  const p = panel({ modules: ['configuration'], tabs: ['configuration'] }, 'configuration', []);
  p._render = () => {};
  p._hass.config = { ...(p._hass.config || {}), components: ['assist_pipeline', 'conversation'] };
  p._hass.states = { ...(p._hass.states || {}), 'tts.piper': { state: 'unavailable', attributes: { friendly_name: 'Piper' } }, 'stt.whisper': { state: 'unknown', attributes: { friendly_name: 'Whisper' } } };
  const sent = [];
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    if (msg.type === 'assist_pipeline/pipeline/list') return { pipelines: [{ id: 'p1', name: 'Home', language: 'fr', stt_engine: 'stt.whisper', conversation_engine: 'conversation.home_assistant', tts_engine: 'tts.piper' }], preferred_pipeline: 'p1' };
    if (msg.type === 'assist_pipeline/pipeline_debug/list') return { pipeline_runs: [{ pipeline_run_id: 'r1' }, { pipeline_run_id: 'r2' }] };
    if (msg.type === 'assist_pipeline/pipeline_debug/get') return { events: msg.pipeline_run_id === 'r1' ? [{ type: 'error' }] : [{ type: 'run-end' }] };
    if (msg.type === 'conversation/agent/homeassistant/debug') return { results: [{ intent: { name: 'HassTurnOn' }, slots: { name: { value: 'kitchen', text: 'kitchen' } }, targets: { 'light.kitchen': { matched: true } } }] };
    return {};
  };
  await p._ahLoad(true);
  let html = p._ahCard();
  assert.match(html, /Voice assistants/);
  assert.match(html, /Home[\s\S]*?preferred/);
  assert.match(html, /Text-to-speech Piper \(missing\)/);
  assert.match(html, /1 of the last 2 runs failed/);
  assert.match(html, /Engine missing/);
  p._draft.ah_sentence = 'turn on the kitchen';
  await p._ahClick({ dataset: {} }, 'ah_try');
  assert.deepEqual(sent.at(-1), { type: 'conversation/agent/homeassistant/debug', sentences: ['turn on the kitchen'], language: 'fr' });
  html = p._ahCard();
  assert.match(html, /HassTurnOn · name kitchen/);
  assert.match(html, /light\.kitchen/);
  assert.ok(!sent.some((m) => m.type === 'conversation/process'));
});

test('cleanup, without observed use: verdicts on complete sources, a filter per reason, where we looked, marked as checked', async () => {
  const calls = [];
  const p = panel({ modules: ['orphans'], tabs: ['orphans'], orphans: { broken: 0, leftovers: 0 } }, 'orphans', calls);
  p._render = () => {};
  p._rfView = 'usage';
  const item = (id, name, kind, verdict, reasons = [], extra = {}) => ({ id, name, kind, verdict, reasons, path: `/edit/${id}`, marked: false, signature: 's', ...extra });
  const data = {
    items: [
      item('input_boolean.holidays', 'Holidays', 'helper', 'unused'),
      item('sensor.pump_power', 'Pump power', 'helper', 'review', [{ code: 'dynamic', detail: 'Template power' }]),
      item('script.watering', 'Watering', 'script', 'review', [{ code: 'yaml', detail: 'packages/garden.yaml' }]),
      item('input_number.meter', 'Meter', 'helper', 'indirect', [{ code: 'integration', detail: 'Utility meter' }]),
    ],
    totals: { unused: 1, review: 2, indirect: 1 },
    counts: { automation: 40, script: 2, dashboard: 7, yaml: 12 },
    incomplete: [],
    checked: Date.now() / 1000,
  };
  p._in = { uu: { data, at: Date.now() } };
  let html = p._content();
  assert.match(html, /data-action="rf_view" data-view="usage"[^>]*aria-pressed="true"[^>]*>Without observed use/);
  assert.match(html, /<b>1<\/b><\/div><div class="s">unused \(sources complete\)/);
  assert.match(html, /<b>2<\/b><\/div><div class="s">to check/);
  assert.match(html, /Holidays[\s\S]*?>Unused</);
  assert.match(html, /Pump power[\s\S]*?Template[\s\S]*?>To check</);
  // A filter per reason present
  assert.match(html, /data-reason="dynamic"/);
  assert.doesNotMatch(html, /data-reason="recent"/);
  await p._uuClick({ dataset: { reason: 'yaml' } }, 'uu_reason');
  html = p._content();
  assert.match(html, /Watering/);
  assert.doesNotMatch(html, /Holidays/);
  await p._uuClick({ dataset: { reason: '' } }, 'uu_reason');
  // Where we looked
  await p._uuClick({ dataset: { id: 'sensor.pump_power' } }, 'uu_open');
  html = p._content();
  assert.match(html, /Where we looked/);
  assert.match(html, /42 read, none uses it/);
  assert.match(html, /a template builds or names it: Template power/);
  assert.match(html, /12 read, none names it/);
  assert.match(html, /href="\/edit\/sensor.pump_power"/);
  assert.match(html, /data-action="uu_mark" data-id="sensor.pump_power" data-checked="1"/);
  // Marked as checked: the answer is the new list
  p._hass.callWS = async (msg) => {
    calls.push(plain(msg));
    return { ...data, items: [{ ...data.items[1], verdict: 'unused', marked: true }], totals: { unused: 1, review: 0, indirect: 0 } };
  };
  await p._uuClick({ dataset: { id: 'sensor.pump_power', checked: '1' } }, 'uu_mark');
  assert.deepEqual(calls.at(-1), { type: 'system_hub/usage_mark', entity_id: 'sensor.pump_power', checked: true });
  html = p._content();
  assert.match(html, />checked</);
  assert.match(html, /data-checked="0"/);
  // A source not read in full: said, nothing called unused
  p._in.uu.data = { ...data, incomplete: ['dashboard'] };
  assert.match(p._content(), /Not read in full: dashboards/);
});

test('cleanup, inventory: usages first, evidence per item, a removal confirmed then checked again', async () => {
  const calls = [];
  const p = panel({ modules: ['orphans'], tabs: ['orphans'], orphans: { broken: 0, leftovers: 0 } }, 'orphans', calls);
  p._render = () => {};
  p._rfView = 'inventory';
  const item = (kind, id, name, verdict, detail = {}, refs = []) => ({ kind, id, name, verdict, detail, refs });
  const data = {
    items: [
      item('floor', 'attic', 'Attic', 'unused'),
      item('label', 'test', 'Test', 'unused'),
      item('blueprint', 'automation/homeassistant/motion_light.yaml', 'motion light', 'unused', { domain: 'automation', path: 'homeassistant/motion_light.yaml' }),
      item('area', 'cellar', 'Cellar', 'review', {}, ['.storage/lovelace']),
      item('customize', 'sensor.old_temp', 'sensor.old_temp', 'obsolete', {}, ['customize.yaml']),
      item('integration', 'e1', 'Music', 'review', { domain: 'spotify', actions: true }),
      item('sensors', 'office', 'Office', 'info', { missing: ['temperature', 'motion'], devices: 3 }),
    ],
    usages: { label: [{ name: 'Test', uses: 0 }, { name: 'Winter', uses: 3 }], blueprint: [{ name: 'homeassistant/motion_light.yaml', uses: 0 }], integration: [{ name: 'Music', uses: 0 }, { name: 'Weather', uses: 22 }] },
    totals: { unused: 3, review: 2, obsolete: 1, info: 1 },
    incomplete: [],
    counts: { yaml: 12, dashboard: 3 },
    checked: Date.now() / 1000,
  };
  p._in = { iv: { data, at: Date.now() } };
  let html = p._content();
  assert.match(html, /data-view="inventory"[^>]*aria-pressed="true"[^>]*>Inventory/);
  assert.match(html, /Usages[\s\S]*?Labels[\s\S]*?Test 0 · Winter 3[\s\S]*?1 empty/);
  assert.match(html, /Floor · Attic[\s\S]*?Looked for in 12 YAML files and 3 dashboards · no reference/);
  assert.match(html, /Area · Cellar[\s\S]*?Named in \.storage\/lovelace/);
  assert.match(html, /Its entity no longer exists · in customize\.yaml/);
  assert.match(html, /it offers actions, which may be in use[\s\S]*?\/config\/integrations\/integration\/spotify/);
  assert.match(html, /3 devices, no sensor for: temperature, motion/);
  assert.doesNotMatch(html, /data-action="iv_ask" data-key="area:cellar"/);
  await p._ivClick({ dataset: { kind: 'label' } }, 'iv_kind');
  html = p._content();
  assert.doesNotMatch(html, /Floor · Attic/);
  await p._ivClick({ dataset: { kind: 'label' } }, 'iv_kind');
  await p._ivClick({ dataset: { key: 'floor:attic' } }, 'iv_ask');
  assert.match(p._content(), /Remove the floor “Attic”\? It holds no area and nothing names it/);
  const sent = [];
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    if (msg.type === 'blueprint/delete' || msg.type === 'system_hub/blueprint_keep') return null;
    return { ...data, items: data.items.slice(1) };
  };
  await p._ivClick({ dataset: { key: 'floor:attic' } }, 'iv_remove');
  assert.deepEqual(sent[0], { type: 'system_hub/inventory_remove', kind: 'floor', item_id: 'attic' });
  assert.match(p._content(), /“Attic” removed/);
  await p._ivClick({ dataset: { key: 'blueprint:automation/homeassistant/motion_light.yaml' } }, 'iv_remove');
  assert.deepEqual(sent.slice(1), [
    { type: 'system_hub/blueprint_keep', domain: 'automation', path: 'homeassistant/motion_light.yaml' },
    { type: 'blueprint/delete', domain: 'automation', path: 'homeassistant/motion_light.yaml' },
    { type: 'system_hub/inventory', force: true },
  ]);
  p._hass.callWS = async () => {
    throw { code: 'in_use', message: 'in_use' };
  };
  p._in.iv.data = data;
  await p._ivClick({ dataset: { key: 'label:test' } }, 'iv_remove');
  assert.match(p._content(), /“Test” is in use now: nothing was removed/);
});

test('energy: a jump is over 1 kWh in any unit, the night hours are those of Home Assistant\'s time zone', () => {
  const hour = 3600000;
  const start = Date.UTC(2026, 11, 1);
  const rows = Array.from({ length: 48 }, (_, i) => ({ start: start + i * hour, change: 0.1 }));
  rows[30].change = 2.5;
  // 2.5 kWh over 20 times the usual hour: a jump; 2.5 Wh is not one
  assert.equal(shEqSeries(rows, start, start + 48 * hour, 'kWh').jumps.length, 1);
  assert.equal(shEqSeries(rows, start, start + 48 * hour, 'Wh').jumps.length, 0);
  const wh = rows.map((r) => ({ ...r, change: r.change * 1000 }));
  assert.equal(shEqSeries(wh, start, start + 48 * hour, 'Wh').jumps.length, 1);
  // 01:00 UTC is 02:00 in Paris and 20:00 the day before in New York: only Paris counts it as night
  const night = [0, 1, 2].map((d) => ({ at: Date.UTC(2026, 11, 2 + d, 1), change: 0.2 }));
  const now = Date.UTC(2026, 11, 6);
  assert.equal(shEqStanding(night, 'kWh', now, 'Europe/Paris'), 200);
  assert.equal(shEqStanding(night, 'kWh', now, 'America/New_York'), null);
});

test('the YAML tab: an error is shown once, not asked again at every render, and Refresh asks again', async () => {
  const p = panel({ modules: [], tabs: ['yaml'] }, 'yaml', []);
  p._render = () => {};
  let asked = 0;
  p._hass.callWS = async () => {
    asked += 1;
    throw { code: 'unknown_error', message: 'Unknown error' };
  };
  await p._ymLoad();
  p._ymView();
  p._ymView();
  await Promise.resolve();
  assert.equal(asked, 1);
  assert.match(p._ymView(), /Unknown error[\s\S]*?data-action="ym_reload"/);
  await p._ymClick('ym_reload');
  assert.equal(asked, 2);
});

test('cleanup, helpers: the most serious first, the chain of sources, a source checked then replaced, members dropped', async () => {
  const p = panel({ modules: ['orphans'], tabs: ['orphans'], orphans: { broken: 0, leftovers: 0 } }, 'orphans', []);
  p._render = () => {};
  p._rfView = 'helpers';
  const data = {
    items: [
      { kind: 'source', entry_id: 'e1', domain: 'utility_meter', title: 'Daily', entity_id: 'sensor.daily', level: 'bad', detail: { source: 'sensor.gone' }, chain: [{ entity_id: 'sensor.daily', exists: true, state: '3', unit: 'kWh', kind: 'utility_meter' }, { entity_id: 'sensor.gone', exists: false, kind: 'sensor' }] },
      { kind: 'members', entry_id: 'e2', domain: 'group', title: 'Lounge', entity_id: 'light.lounge', level: 'bad', detail: { gone: ['light.b'], count: 3 }, chain: [] },
      { kind: 'margin', entry_id: 'e3', domain: 'threshold', title: 'Humid', entity_id: 'binary_sensor.humid', level: 'warn', detail: {}, chain: [] },
    ],
  };
  p._in = { hrv: { data, at: Date.now() } };
  let html = p._content();
  assert.match(html, /data-view="helpers"[^>]*aria-pressed="true"[^>]*>Helpers/);
  assert.match(html, /Daily[\s\S]*?Its source sensor\.gone no longer exists/);
  assert.match(html, /1 of 3 members no longer exist: light\.b/);
  await p._hrvClick({ dataset: { key: 'e1' } }, 'hr_open');
  html = p._content();
  assert.match(html, /Chain of sources[\s\S]*?sensor\.daily[\s\S]*?sensor\.gone[\s\S]*?gone/);
  const sent = [];
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    if (msg.type === 'system_hub/helpers_preview') return { source: msg.source, fits: true, checks: [{ what: 'unit', ok: true, have: 'kWh', want: 'kWh' }] };
    return { items: [] };
  };
  p._draft.hr_new = 'sensor.zlinky';
  await p._hrvClick({ dataset: { key: 'e1' } }, 'hr_check');
  assert.match(p._content(), /data-action="hr_replace"/);
  await p._hrvClick({ dataset: { key: 'e1' } }, 'hr_replace');
  assert.deepEqual(sent.at(-1), { type: 'system_hub/helpers_replace', entry_id: 'e1', old: 'sensor.gone', new: 'sensor.zlinky' });
  p._in.hrv.data = data;
  await p._hrvClick({ dataset: { key: 'e2' } }, 'hr_drop');
  assert.deepEqual(sent.at(-1), { type: 'system_hub/helpers_drop', entry_id: 'e2', gone: ['light.b'] });
});

test('cleanup, dashboards: resources with their cards, an unused one removed after asking, public files, restore points', async () => {
  const p = panel({ modules: ['orphans'], tabs: ['orphans'], orphans: { broken: 0, leftovers: 0 } }, 'orphans', []);
  p._render = () => {};
  p._rfView = 'dashboards';
  const data = {
    resources: [
      { id: 'r3', url: '/local/mini-graph-card.js', name: 'mini-graph-card', uses: [], cards: 0, verdict: 'unused', removable: true },
      { id: 'r1', url: '/hacsfiles/button-card/button-card.js', name: 'button-card', uses: [{ dashboard: 'Home', path: '/lovelace', cards: 14 }], cards: 14, verdict: 'used', removable: false },
    ],
    missing: [{ url: '/local/icons/pump.svg', dashboard: 'Garage', path: '/garage' }],
    public: [{ path: 'bills.pdf', url: '/local/bills.pdf', size: 1200 }],
    public_complete: true,
    restore_points: [{ id: 'p1', at: Date.now() / 1000 - 60, old: 'sensor.a', new: 'sensor.b', items: [{ kind: 'dashboard', id: 'lovelace', name: 'Home' }] }],
    unreadable: [],
  };
  p._in = { dbr: { data, at: Date.now() } };
  const html = p._content();
  assert.match(html, /data-view="dashboards"[^>]*aria-pressed="true"/);
  assert.match(html, /mini-graph-card\.js[\s\S]*?No card uses it[\s\S]*?data-action="dr_ask" data-id="r3"/);
  assert.match(html, /button-card\.js[\s\S]*?14 cards: Home \(14\)/);
  assert.match(html, /pump\.svg[\s\S]*?Named by the dashboard Garage/);
  assert.match(html, /www\/bills\.pdf/);
  assert.match(html, /Restore points[\s\S]*?Home[\s\S]*?sensor\.a → sensor\.b[\s\S]*?data-action="dr_restore" data-id="p1"/);
  await p._dbrClick({ dataset: { id: 'r3' } }, 'dr_ask');
  assert.match(p._content(), /Remove the resource \/local\/mini-graph-card\.js\?/);
  const sent = [];
  p._hass.callWS = async (msg) => {
    sent.push(JSON.parse(JSON.stringify(msg)));
    return msg.type === 'system_hub/repair_undo' ? { done: [{}], changed: [] } : data;
  };
  await p._dbrClick({ dataset: { id: 'r3' } }, 'dr_remove');
  assert.deepEqual(sent[0], { type: 'system_hub/dashboards_resource_remove', resource_id: 'r3' });
  await p._dbrClick({ dataset: { id: 'p1' } }, 'dr_restore');
  assert.deepEqual(sent[1], { type: 'system_hub/repair_undo', repair: 'p1' });
});

test('backups: the retention of each location says what the next backup deletes, the last good copy when it goes', () => {
  const p = panel({}, 'backups');
  p._render = () => {};
  const day = 86400000;
  const iso = (n) => new Date(Date.now() - n * day).toISOString();
  const bk = {
    agents: [{ id: 'local', name: 'This system' }],
    backups: [
      { backup_id: 'a', date: iso(1), with_automatic_settings: true, agents: { local: {} }, failed_agent_ids: ['cloud'] },
      { backup_id: 'b', date: iso(2), with_automatic_settings: true, agents: { local: {} }, failed_agent_ids: [] },
      { backup_id: 'c', date: iso(3), with_automatic_settings: false, agents: { local: {} }, failed_agent_ids: [] },
    ],
  };
  p._br = { config: { retention: { copies: 2, days: null } }, at: Date.now() };
  const plan = p._brPlan(bk);
  // Two kept, two automatic: the next one deletes the oldest automatic, which is the last good copy
  assert.deepEqual(plain(plan.plans[0].going.map((b) => b.backup_id)), ['b']);
  assert.equal(plan.good.backup_id, 'b');
  assert.equal(plan.plans[0].goodGoing, true);
  p._br.config.retention = { copies: 5 };
  assert.equal(p._brPlan(bk).plans[0].going.length, 0);
});

test('updates: the blueprint check compares the inputs with the source, then saves only once confirmed', async () => {
  const calls = [];
  const p = panel({}, 'marketplace', calls);
  p._render = () => {};
  p._messages = {};
  p._busy = {};
  p._hass.callWS = async (msg) => {
    calls.push(msg);
    if (msg.type === 'blueprint/list') return msg.domain === 'automation' ? { 'me/motion.yaml': { metadata: { source_url: 'https://x/m.yaml', input: { light: {} } } }, 'me/local.yaml': { metadata: {} } } : {};
    if (msg.type === 'blueprint/import') return { raw_data: 'blueprint: new', blueprint: { metadata: { input: { light: {}, delay: {} } } } };
    return {};
  };
  await p._buClick({ dataset: {} }, 'bu_bp_check');
  assert.equal(p._bp.checked, 1);
  assert.deepEqual(plain(p._bp.found[0].added), ['delay']);
  assert.ok(!calls.some((c) => c.type === 'system_hub/blueprint_update'));
  await p._buClick({ dataset: { n: '0' } }, 'bu_bp_ask');
  assert.match(p._buBlueprints(), /Replace me\/motion\.yaml/);
  await p._buClick({ dataset: { n: '0' } }, 'bu_bp_save');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/blueprint_update', domain: 'automation', path: 'me/motion.yaml', previewed: 'blueprint: new' });
  assert.equal(p._bp.found.length, 0);
  // The copy kept, put back only once asked
  p._bpBackups = [{ domain: 'automation', path: 'me/motion.yaml', at: new Date().toISOString() }];
  assert.match(p._buBlueprints(), /Copy kept[\s\S]*?data-action="bu_bp_restore_ask"/);
  await p._buClick({ dataset: { key: 'automation/me/motion.yaml' } }, 'bu_bp_restore_ask');
  assert.match(p._buBlueprints(), /Put back the copy of me\/motion\.yaml/);
  await p._buClick({ dataset: { key: 'automation/me/motion.yaml' } }, 'bu_bp_restore');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/blueprint_restore', domain: 'automation', path: 'me/motion.yaml' });
  assert.equal(p._bpBackups.length, 0);
});

test('updates: a Marketplace card carries the findings of its extension, with "Don\'t flag again"', () => {
  const p = panel({}, 'marketplace');
  p._busy = {};
  p._watch = { health: { items: [{ name: 'me/beta-card', title: 'Beta card', kind: 'repository', findings: ['prerelease'], severe: false, checked: false }] } };
  p._wt = () => p._watch;
  const html = p._ehBadges({ release_url: 'https://github.com/me/beta-card/releases/tag/v0.2.0b1', title: 'Beta card' });
  assert.match(html, /Pre-releases only[\s\S]*?data-action="eh_check"[\s\S]*?Don&#39;t flag again|Pre-releases only[\s\S]*?Don't flag again/);
  assert.equal(p._ehBadges({ release_url: 'https://github.com/me/other/releases', title: 'Other' }), '');
});

test('maintenance: automations paused by label or area, counted before, listed in the band with the time left', async () => {
  const calls = [];
  const s = panel({ maintenance: { active: false } }, 'status', calls);
  s._render = () => {};
  s._answers = { 'config/label_registry/list': [{ label_id: 'zigbee', name: 'Zigbee' }] };
  s._hass.areas = { garage: { area_id: 'garage', name: 'Garage' } };
  s._hass.devices = { d1: { area_id: 'garage' } };
  s._hass.entities = {
    'automation.a': { entity_id: 'automation.a', labels: ['zigbee'] },
    'automation.b': { entity_id: 'automation.b', labels: [], device_id: 'd1' },
    'automation.c': { entity_id: 'automation.c', labels: ['zigbee'] },
  };
  s._hass.states = { 'automation.a': { state: 'on' }, 'automation.b': { state: 'on' }, 'automation.c': { state: 'off' } };
  s._inClick({ dataset: {} }, 'mt_open');
  s._content();
  await tick();
  assert.match(s._content(), /data-action="mt_pick" data-kind="pickLabels" data-id="zigbee"/);
  s._inClick({ dataset: { kind: 'pickLabels', id: 'zigbee' } }, 'mt_pick');
  s._inClick({ dataset: { kind: 'pickAreas', id: 'garage' } }, 'mt_pick');
  assert.match(s._content(), /2 automations on now will be paused/);
  s._answers['system_hub/maintenance'] = { active: true };
  await s._inClick({ dataset: {} }, 'mt_go');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/maintenance', action: 'start', minutes: 60, reason: '', target: { labels: ['zigbee'], areas: ['garage'] } });
  const until = new Date(Date.now() + 1800000).toISOString();
  const p = panel({ maintenance: { active: true, until, reason: '', paused: ['automation.a', 'automation.b'] }, modules: ['watchdog'] }, 'watchdog');
  assert.match(p._content(), /ends in 30 minutes[\s\S]*?2 automations paused/);
});

test('settings: the health events, sent and held per kind, and an automation made from one', async () => {
  const calls = [];
  const p = panel({}, 'settings', calls);
  p._render = () => {};
  p._messages = {};
  p._busy = {};
  p._setView = 'events';
  p._hass.services = { notify: { mobile_app_phone: {}, notify: {} } };
  p._in = { he: { at: Date.now(), data: { event: 'system_hub_health', held: 7, kinds: [
    { kind: 'stale', delay: 15, per_hour: 10, sent: 3, held: 7, last: null },
    { kind: 'recovered', delay: null, per_hour: null, sent: 5, held: 0, last: null },
  ] } } };
  let html = p._content();
  assert.match(html, /<code>stale<\/code>[\s\S]*?3 sent · 7 held[\s\S]*?15 min · 10\/h/);
  assert.match(html, /<code>recovered<\/code>[\s\S]*?always sent/);
  assert.match(html, /7 events held back/);
  p._draft.he_domains = 'Freebox, netatmo, bad-name';
  await p._heClick({ dataset: { notify: 'notify.mobile_app_phone' } }, 'he_notify');
  html = p._content().replace(/&#34;/g, '"').replace(/&#39;/g, "'");
  assert.match(html, /event_type: "system_hub_health"[\s\S]*?kind: "integration_failed"[\s\S]*?trigger\.event\.data\.domain in \['freebox','netatmo'\][\s\S]*?action: "notify\.mobile_app_phone"/);
  p._hass.callApi = async (method, path, body) => calls.push({ method, path, body: plain(body) });
  await p._heClick({ dataset: {} }, 'he_create');
  const sent = calls.at(-1);
  assert.equal(sent.method, 'POST');
  assert.match(sent.path, /^config\/automation\/config\/system_hub_integration_failed_\d+$/);
  assert.deepEqual(sent.body.triggers, [{ trigger: 'event', event_type: 'system_hub_health', event_data: { kind: 'integration_failed' } }]);
  assert.match(p._messages.he.text, /created/);
});

test('settings: the weekly report shows the 8-week trend of outages, recovery and open repairs', () => {
  const p = panel({}, 'settings');
  const html = p._rpTrend([
    { week: '2026-W50', faults: 9, recovery: 85, repairs: 1 },
    { week: '2026-W51', faults: 6, recovery: 92, repairs: 3 },
  ]);
  assert.match(html, /Trend · 2 weeks/);
  assert.match(html, /Outages[\s\S]*?9 · 6[\s\S]*?better/);
  assert.match(html, /Sentinel recovery[\s\S]*?85 · 92 %[\s\S]*?better/);
  assert.match(html, /Open repairs[\s\S]*?1 · 3[\s\S]*?worse/);
  assert.equal(p._rpTrend([]), '');
});

test('statistics: a recorder older than 2025.11 gets no unit class (its schema refuses the key)', async () => {
  const p = panel({ modules: ['database'] }, 'database');
  p._render = () => {};
  const sent = [];
  p._hass.callWS = async (msg) => sent.push(plain(msg));
  p._rsIssue = () => ({ data: { state_unit: 'W', metadata_unit: 'kW' } });
  p._rsLoad = async () => {};
  p._rs = { data: { statistics: [{ statistic_id: 'sensor.papp', energy: false }] } };
  p._rsFix = { id: 'sensor.papp', step: 4, exported: true };
  await p._rsApply();
  assert.deepEqual(sent.find((m) => m.type === 'recorder/update_statistics_metadata'), { type: 'recorder/update_statistics_metadata', statistic_id: 'sensor.papp', unit_of_measurement: 'W' });
});

test('the YAML tab: the plan lists the top-level keys, how many items a list holds, and a click goes to the key', async () => {
  const p = panel({ modules: ['logs'], tabs: [] }, 'yaml', []);
  p._render = () => {};
  const yaml = '# mine\nmodules:\n- logs\n- watchdog\nwatchdog:\n  grace_minutes: 15\n  notify:\n  - notify.phone\nignored: []\npurge:\n  directories: [a, b]\nrooms:\n  - name: A\n  - name: B\n    lights:\n    - light.x\n';
  p._answers = { 'system_hub/options_yaml': { yaml, hidden: '<hidden>' } };
  p._content();
  await tick();
  const html = p._content();
  const keys = [...html.matchAll(/data-action="ym_jump" data-line="(\d+)" data-key="(\w+)"><code>\w+<\/code>(?:<span class="muted"> · (\d+)<\/span>)?/g)].map((m) => [m[2], Number(m[1]), m[3] ? Number(m[3]) : null]);
  assert.deepEqual(keys, [['modules', 1, 2], ['watchdog', 4, null], ['ignored', 8, 0], ['purge', 9, null], ['rooms', 11, 2]]);
  assert.match(html, /class="ymgrid"><textarea[\s\S]*?class="cfgcard ymplan"[\s\S]*?Plan[\s\S]*?Before applying[\s\S]*?Check the document to see what it changes/);
  // A click: the caret at the key's line, the key marked
  const area = { value: yaml, focus() {}, setSelectionRange(a) { this.at = a; }, scrollTop: 0 };
  const buttons = [{ dataset: { key: 'watchdog' }, classList: { toggle(c, on) { this.on = on; } } }];
  p.shadowRoot = { querySelector: () => area, querySelectorAll: () => buttons };
  context.getComputedStyle = () => ({ lineHeight: '20px' });
  p._ymClick('ym_jump', { dataset: { line: '4', key: 'watchdog' } });
  assert.equal(area.at, yaml.split('\n').slice(0, 4).join('\n').length + 1);
  assert.equal(area.scrollTop, 80);
  assert.equal(buttons[0].classList.on, true);
});

test('silent devices: the ESPHome view, its health, its filters and the details of a node', async () => {
  const calls = [];
  const p = panel({ modules: ['silent', 'logs'], tabs: ['silent', 'logs'], silent: { devices: [], integrations: [] } }, 'silent', calls);
  p._hass.config = { components: ['esphome', 'bluetooth'] };
  const node = (id, more) => ({ entry_id: id, device_id: `d-${id}`, name: `Node ${id}`, area: null, state: 'online', heard: new Date().toISOString(), ignored: false, hardware: 'Espressif esp32', version: '2026.12.1', compiled: null, project: '', roles: [], deep_sleep: false, sub_devices: 0, slots: null, signal: null, up_since: null, update: null, api: 'encrypted', configured: true, updatable: true, installable: true, ...more });
  const data = {
    builder: { available: true, version: '2026.12.1' },
    nodes: [
      node('off', { state: 'offline' }),
      node('muted', { state: 'offline', ignored: true }),
      node('full', { roles: ['bluetooth'], slots: { used: 3, total: 3 }, up_since: new Date(Date.now() - 12.5 * 86400000).toISOString() }),
      node('weak', { signal: { kind: 'rssi', value: -84, weak: true }, api: 'plain' }),
      node('late', { update: { entity_id: null, installed: '2026.9.1', latest: '2026.12.1' } }),
      node('foreign', { configured: false, updatable: false }),
      node('<b>x', { state: 'asleep', deep_sleep: true }),
    ],
  };
  p._answers = { 'system_hub/esphome': data };
  p._slView = 'esphome';
  p._render = () => {};
  p._content();
  await tick();
  let html = p._content();
  assert.match(html, /data-view="esphome" aria-pressed="true"/);
  assert.match(html, /Nodes offline · 1/);
  assert.match(html, /without a free slot · 1/);
  assert.match(html, /weak signal · 1/);
  assert.match(html, /Firmware updates available · 1/);
  assert.match(html, /without a Device Builder configuration · 1/);
  assert.match(html, /Device Builder 2026\.12\.1/);
  assert.match(html, /12 days/);
  assert.match(html, /data-action="sl_view" data-view="firmware"[^>]*>\s*<ha-icon/);
  // Its update entity turned off, as Home Assistant adds it: the Firmware view would be empty, the way to it is said
  data.nodes[4].installable = false;
  const row = p._esHealth(data.nodes, data.builder);
  assert.doesNotMatch(row, /data-view="firmware"/);
  assert.match(row, /Node late: turn on the device/);
  data.nodes[4].installable = true;
  assert.doesNotMatch(html, /<b>x/);
  assert.doesNotMatch(html, /esdetail/);
  // The offline node is found from its finding, its details unfolded
  p._esClick({ dataset: { node: 'weak' } }, 'es_see');
  html = p._content();
  assert.match(html, /class="esdetail"/);
  assert.match(html, /Not encrypted/);
  assert.match(html, /No sensor/);
  p._esClick({ dataset: { node: 'weak' } }, 'es_pick');
  assert.doesNotMatch(p._content(), /esdetail/);
  p._esClick({ dataset: { value: 'proxies' } }, 'es_filter');
  assert.equal(p._content().match(/class="estile"/g).length, 1);
  p._esClick({ dataset: { value: 'todo' } }, 'es_filter');
  assert.equal(p._content().match(/class="estile"/g).length, 5);
  data.builder = { available: false, version: null };
  assert.match(p._content(), /Device Builder can&#39;t be reached|Device Builder can't be reached/);
  // Its logs: Debug sessions on this device
  p._goTab = (tab) => (p._tab = tab);
  p._esClick({ dataset: { node: 'late' } }, 'es_logs');
  assert.deepEqual([p._tab, p._dbgKind, p._draft.dbg_esp], ['logs', 'esphome', 'late']);
});

test('security: the ESPHome nodes whose API is not encrypted', () => {
  const p = panel({ modules: ['security'] }, 'security');
  const html = p._scEsphome({ esphome: [{ device_id: 'a', name: 'Voice', api: 'plain' }, { device_id: null, name: 'Gate', api: 'password' }, { device_id: 'c', name: 'Safe', api: 'encrypted' }] });
  assert.match(html, /Voice · Not encrypted/);
  assert.match(html, /Gate · Password, deprecated/);
  assert.match(html, /Encrypted nodes · 1/);
  assert.equal(p._scEsphome({}), '');
});

test('#357: an unavailable linked entity ignored, listed apart and taken back', async () => {
  const calls = [];
  const automations = {
    available: true,
    failures: [],
    linked: [{ entity_id: 'light.hall', name: 'Hall', unavailable_since: null, used_by: [] }],
    linked_ignored: [{ entity_id: 'sensor.phone_next_alarm', name: '<b>Phone', unavailable_since: null }],
  };
  const p = panel({ modules: ['automations'], automations }, 'automations', calls);
  p._render = () => {};
  p._load = async () => {};
  const html = p._content();
  assert.match(html, /data-action="ai_link_ignore" data-entity="light.hall"/);
  assert.match(html, /Linked entities ignored/);
  assert.match(html, /data-action="ai_link_unignore" data-entity="sensor.phone_next_alarm"/);
  assert.doesNotMatch(html, /<b>Phone/);
  await p._inClick({ dataset: { entity: 'light.hall' } }, 'ai_link_ignore');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/linked_ignore', entity_id: 'light.hall', ignore: true });
  await p._inClick({ dataset: { entity: 'sensor.phone_next_alarm' } }, 'ai_link_unignore');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/linked_ignore', entity_id: 'sensor.phone_next_alarm', ignore: false });
  // Only ignored ones left: nothing to watch
  automations.linked = [];
  assert.equal(p._stArea('automations')[0], 'good');
  automations.linked_ignored = [];
  assert.doesNotMatch(p._content(), /Linked entities ignored/);
});

test('#355: a Supervisor issue always ignored, listed apart and taken back', async () => {
  const calls = [];
  const key = 'rpi_firmware_update_blocked|system|';
  const host = { issues: [{ type: 'rpi_firmware_update_blocked', context: 'system', uuid: 'b', key, suggestions: [] }], ignored_issues: [], unhealthy: [], unsupported: [] };
  const p = panel({ host }, 'system_host', calls);
  p._render = () => {};
  p._load = async () => {};
  let html = p._hostHealth();
  assert.match(html, /data-action="hh_dismiss"/);
  assert.match(html, /data-action="hh_ignore" data-key="rpi_firmware_update_blocked\|system\|"/);
  assert.doesNotMatch(html, /Ignored issues/);
  await p._inClick({ dataset: { key } }, 'hh_ignore');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/host_ignore', key, ignore: true });
  host.issues = [];
  host.ignored_issues = [{ key, type: 'rpi_firmware_update_blocked', context: 'system', reference: '<i>x', raised: true }];
  html = p._hostHealth();
  assert.match(html, /Ignored issues/);
  assert.match(html, /The Supervisor reports nothing/);
  assert.doesNotMatch(html, /<i>x/);
  await p._inClick({ dataset: { key } }, 'hh_unignore');
  assert.deepEqual(plain(calls.at(-1)), { type: 'system_hub/host_ignore', key, ignore: false });
});

test('automations: a condition among the steps and a repeated conflict say so', () => {
  const p = panel({ modules: ['automations'] }, 'automations');
  p._in = {
    au_dry: { at: Date.now(), data: { entity_id: 'automation.a', name: 'A', conditions: [], passes: true, idempotent: false, steps: [{ index: 0, kind: 'condition', condition: 'state', entity_id: 'light.hall', read: 'off', passed: false, skipped: false }] } },
    au_audit: { at: Date.now(), data: { items: [], conflicts: [{ key: 'light.hall|automation.a|automation.b', target: 'light.<hall>', name: 'Hall', automations: { 'automation.a': { name: 'Hall at <night>', edit: '/config/automation/edit/a' }, 'automation.b': { name: 'Leaving', edit: null } }, first: 'automation.a', second: 'automation.b', before: 'turn_on', after: 'turn_off', seconds: 1.5, at: '2026-12-05T08:00:00Z', count: 3 }], normal: [{ key: 'lock.door|automation.a|automation.b', target: 'lock.door', name: 'Door', automations: { 'automation.a': { name: 'A' }, 'automation.b': { name: 'B' } } }] } },
  };
  const html = p._content();
  assert.match(html, /light\.hall = off/);
  assert.match(html, /×3 · 1\.5 s/);
  assert.match(html, /light\.&#60;hall&#62;/);
  assert.match(html, /href="\/config\/automation\/edit\/a"[^>]*>Hall at &#60;night&#62;</);
  for (const action of ['done', 'normal']) assert.match(html, new RegExp(`data-action="au_conflict_${action}" data-key="light\\.hall\\|automation\\.a\\|automation\\.b"`));
  assert.match(html, /data-action="au_conflict_watch" data-key="lock\.door\|/);
});

test('automations: an opposing command dealt with, normal or watched again', async () => {
  for (const action of ['done', 'normal', 'watch']) {
    const p = panel({ modules: ['automations'] }, 'automations');
    const sent = [];
    p._render = () => {};
    p._hass = { ...p._hass, callWS: async (msg) => { sent.push(msg); return { items: [], conflicts: [], normal: [] }; } };
    await p._inClick({ dataset: { key: 'light.hall|automation.a|automation.b' } }, `au_conflict_${action}`);
    assert.deepEqual(plain(sent[0]), { type: 'system_hub/conflict', key: 'light.hall|automation.a|automation.b', action });
    assert.equal(sent[1].type, 'system_hub/automation_audit');
  }
});

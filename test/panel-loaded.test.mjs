// Updates → Versions not running yet, and Batteries → several sensors of one battery
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import vm from 'node:vm';

const source = readFileSync(new URL('../custom_components/system_hub/frontend/system-hub-panel.js', import.meta.url), 'utf8');
const en = JSON.parse(readFileSync(new URL('../custom_components/system_hub/translations/en.json', import.meta.url), 'utf8'));
let timed = [];
const ctx = {
  HTMLElement: class { attachShadow() { this.shadowRoot = { addEventListener() {}, querySelector: () => null, querySelectorAll: () => [] }; return this.shadowRoot; } },
  CustomEvent: class {}, URL, Intl, console, setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {},
  customElements: { get: () => undefined, define() {} },
  document: { addEventListener() {}, removeEventListener() {}, querySelectorAll: () => [], createElement: () => ({ style: {} }) },
  location: { origin: 'http://ha.local:8123', pathname: '/system-hub', search: '' },
  performance: { getEntriesByType: () => timed.map((name) => ({ name })) },
  addEventListener() {}, removeEventListener() {},
};
ctx.window = ctx;
vm.createContext(ctx);
const { SystemHubPanel, shCardLoaded, shScriptIndex } = vm.runInContext(`${source}\n({ SystemHubPanel, shCardLoaded, shScriptIndex })`, ctx);
const localize = (key, vars = {}) => {
  const name = key.match(/^component\.system_hub\.selector\.panel\.options\.(\w+)$/)?.[1];
  const text = name ? en.selector.panel.options[name] : '';
  return String(text || '').replace(/\{(\w+)\}/g, (m, k) => vars[k] ?? m);
};
const panel = (state, tab) => {
  const p = new SystemHubPanel();
  p._hass = { language: 'en', localize };
  p._localize = localize;
  p._state = { loaded: true, modules: [tab], tabs: [tab], ...state };
  p._tab = tab;
  return p;
};
const at = 'http://ha.local:8123';

test('a card: the file this page has loaded against its dashboard resource', () => {
  const urls = ['/local/community/mushroom/mushroom.js?tag=500'];
  const of = (...loaded) => shCardLoaded(urls, shScriptIndex(loaded, at), at);
  assert.equal(of(`${at}/local/community/mushroom/mushroom.js?tag=500`), 'ok');
  assert.equal(of(`${at}/local/community/mushroom/mushroom.js?tag=440`), 'page');
  // Both: the new one was loaded since
  assert.equal(of(`${at}/local/community/mushroom/mushroom.js?tag=440`, `${at}/local/community/mushroom/mushroom.js?tag=500`), 'ok');
  assert.equal(of(`${at}/local/community/other/other.js`, 'http://elsewhere/local/community/mushroom/mushroom.js?tag=1'), 'unknown');
  assert.equal(of(), 'unknown');
  assert.equal(shCardLoaded([], new Map(), at), 'unknown');
  assert.equal(shCardLoaded(['http://[bad'], shScriptIndex(['::'], undefined), undefined), 'unknown');
});

const ROWS = [
  { entity_id: 'update.hub', name: 'Hub <b>', kind: 'integration', available: '2.4.0', installed: '2.4.0', loaded: '2.3.1', restart: true },
  { entity_id: 'update.fine', name: 'Fine', kind: 'integration', available: '1', installed: '1', loaded: '1', restart: false },
  { entity_id: 'update.mushroom', name: 'Mushroom', kind: 'plugin', available: 'v5', installed: 'v5', urls: ['/local/community/mushroom/mushroom.js?tag=5'] },
  { entity_id: 'update.bubble', name: 'Bubble', kind: 'plugin', available: 'v3', installed: 'v3', urls: ['/local/community/bubble/bubble.js?tag=3'] },
];

test('the section: shown for a gap only, never for what is not checked', () => {
  const p = panel({ marketplace: { restart_pending: [] } }, 'marketplace');
  const draw = (versions) => {
    p._lv = { versions, at: Date.now() };
    return p._lvSection();
  };
  timed = [];
  assert.equal(draw([]), '');
  assert.equal(draw(ROWS.slice(1)), '', 'cards not loaded here do not open it');
  const html = draw(ROWS);
  assert.match(html, /Hub &#60;b&#62;/);
  assert.match(html, /Loaded<\/span><b class="warn-text">2\.3\.1/);
  assert.match(html, /Restart needed[\s\S]*data-action="ha_ask:restart"/);
  assert.match(html, /Not checked · 2[\s\S]*Mushroom, Bubble/);
  assert.doesNotMatch(html, /Fine/);
  // The restart is already offered at the top of the tab
  p._state.marketplace.restart_pending = [{ entity_id: 'update.hub', name: 'Hub' }];
  assert.doesNotMatch(draw(ROWS), /ha_ask:restart/);
  timed = [`${at}/local/community/mushroom/mushroom.js?tag=4`];
  const page = draw(ROWS.slice(1));
  assert.match(page, /Mushroom[\s\S]*Refresh the page[\s\S]*Previous version[\s\S]*data-action="page_reload"/);
  assert.match(page, /Not checked · 1/);
});

test('the versions are asked once a minute at most, and a refusal is silent', async () => {
  const p = panel({}, 'marketplace');
  let calls = 0;
  p._readRender = () => {};
  p._hass.callWS = async () => { calls++; throw new Error('unknown command'); };
  await Promise.all([p._lvLoad(), p._lvLoad()]);
  await p._lvLoad();
  assert.equal(calls, 1);
  assert.equal(p._lvSection(), '');
});

test('several sensors of one battery: one line, its sources on a click', () => {
  const b = {
    entity_id: 'sensor.rtsp', name: 'Camera', area: 'Garden', level: 14, low: true, disagree: true,
    sources: [
      { entity_id: 'sensor.rtsp', platform: 'onvif', level: 14, reported: new Date().toISOString() },
      { entity_id: 'sensor.cloud', platform: '<i>', level: null, unavailable: true, old: true, reported: '2026-01-01T00:00:00Z' },
    ],
  };
  const p = panel({ batteries: { threshold: 20, low: 1, batteries: [b] } }, 'batteries');
  const closed = p._battRow(b, 'Garden');
  assert.match(closed, /data-action="batt_sources"[^>]*aria-expanded="false"/);
  assert.match(closed, /Garden · 2 sources/);
  assert.match(closed, /Sources disagree/);
  assert.match(closed, /Source unavailable/);
  assert.doesNotMatch(p._battRow({ ...b, unavailable: true }, ''), /Source unavailable/);
  assert.doesNotMatch(closed, /bsource"|data-more/);
  p._battOpen = 'sensor.rtsp';
  const open = p._battRow(b, 'Garden');
  assert.match(open, /data-more="sensor.cloud"/);
  assert.match(open, /&#60;i&#62; · .* · Old reading<\/span><b>Unavailable/);
  assert.match(p._battRow({ entity_id: 'sensor.a', name: 'Door', level: 50 }, ''), /data-more="sensor.a"/);
});

test('the cards are compared once by reading of the versions, not at each drawing', () => {
  const p = panel({ marketplace: { restart_pending: [] } }, 'marketplace');
  p._lv = { versions: ROWS, at: Date.now() };
  const html = p._lvSection();
  const { rows } = p._lv;
  assert.equal(p._lvSection(), html);
  assert.equal(p._lv.rows, rows);
});

test('batteries: the source to check is named on its line, counted and filtered', () => {
  const lost = (id) => [{ entity_id: `${id}_rtsp`, level: 70 }, { entity_id: `${id}_cloud`, level: null, unavailable: true }];
  const batteries = [
    { entity_id: 'sensor.door', name: 'Door', level: 9, low: true },
    { entity_id: 'sensor.cam_rtsp', name: 'Camera', level: 70, sources: lost('sensor.cam') },
    { entity_id: 'sensor.gate_rtsp', name: 'Gate', level: null, unavailable: true, sources: lost('sensor.gate').map((s) => ({ ...s, unavailable: true })) },
  ];
  const p = panel({ batteries: { threshold: 20, low: 1, unavailable: 1, hide_ok: true, batteries } }, 'batteries');
  p._render = () => {};
  const names = () => p._battFiltered(p._state.batteries).list.map((b) => b.name);
  const click = (action) => p._onClick({ target: { closest: (sel) => (sel === '[data-action]' || sel.startsWith('button') ? { dataset: { action }, hasAttribute: () => false } : null) } });
  assert.match(p._batteries(), /data-action="batt_check" aria-pressed="false">Source to check · 1</);
  // Without its friendly name, its entity ID
  assert.match(p._battRow(batteries[1], ''), /Source unavailable · sensor\.cam_cloud</);
  p._hass.states = { 'sensor.cam_cloud': { attributes: { friendly_name: 'Cloud <b>' } } };
  assert.match(p._battRow(batteries[1], ''), /Source unavailable · Cloud &#60;b&#62;</);
  assert.doesNotMatch(p._battRow(batteries[2], ''), /Source unavailable/);
  assert.deepEqual([...names()], ['Door', 'Gate']);
  click('batt_check');
  // Fine otherwise, so hidden without the filter; the group with no source left is not one of them
  assert.deepEqual([...names()], ['Camera']);
  assert.match(p._batteries(), /data-action="batt_check" aria-pressed="true"/);
  p._draft.batt_search = 'door';
  assert.deepEqual([...names()], []);
  delete p._draft.batt_search;
  // The source is back: no filter left, and the list is whole again
  batteries[1].sources[1].unavailable = false;
  assert.doesNotMatch(p._batteries(), /batt_check/);
  assert.deepEqual([...names()], ['Door', 'Gate']);
  // Lost again: the filter does not come back by itself
  batteries[1].sources[1].unavailable = true;
  assert.match(p._batteries(), /data-action="batt_check" aria-pressed="false"/);
  assert.deepEqual([...names()], ['Door', 'Gate']);
});

test('updates: one date of check, or the attempt and the success when they are not the same', () => {
  const p = panel({}, 'marketplace');
  const [early, late] = ['2027-01-01T08:00:00+00:00', '2027-01-02T08:00:00+00:00'];
  p._rel = (when) => (when === early ? 'yesterday' : 'today');
  const told = (data) => [...p._mkChecked(data)];
  assert.deepEqual(told({ last_check: null, last_success: null }), []);
  assert.deepEqual(told({ last_check: late, last_success: late }), ['Checked today']);
  assert.deepEqual(told({ last_check: late, last_success: early }), ['Last attempt today', 'last successful check yesterday']);
  assert.deepEqual(told({ last_check: late, last_success: null }), ['Last attempt today', 'last successful check unknown']);
  // A server not restarted yet
  assert.deepEqual(told({ last_check: late }), ['Checked today']);
});

test('updates: a note on a repository, escaped, written and cleared from its update', async () => {
  const u = { entity_id: 'update.parcel', title: 'Parcel', installed: '1', latest: '2', note: '<b>Check</b>' };
  const p = panel({ marketplace: { list: [u] } }, 'marketplace');
  const asked = [];
  let fail = false;
  p._render = () => {};
  p._onceDrawn = () => {};
  p._toast = () => {};
  p._hass.callWS = async (msg) => {
    asked.push(msg);
    if (fail) throw new Error('offline');
    return { note: msg.text.trim() };
  };
  assert.match(p._mkCard(u), /class="mknote">[\s\S]*&#60;b&#62;Check&#60;\/b&#62;/);
  assert.match(p._mkCard(u), /data-action="mk_note_edit"/);
  // Not on an update that is not a repository's
  assert.doesNotMatch(p._mkCard({ ...u, kind: 'addon' }), /mknote/);
  p._mkNoteClick('mk_note_edit', u.entity_id);
  assert.match(p._mkCard(u), /<textarea[^>]*maxlength="300"[^>]*data-draft="mk_note_text"[^>]*>&#60;b&#62;Check/);
  p._draft.mk_note_text = '</textarea><i>';
  assert.match(p._mkCard(u), />&#60;\/textarea&#62;&#60;i&#62;<\/textarea>/);
  // Refused: what was typed stays
  fail = true;
  await p._mkNoteClick('mk_note_save', u.entity_id);
  assert.match(p._mkCard(u), /offline/);
  assert.equal(p._draft.mk_note_text, '</textarea><i>');
  fail = false;
  p._draft.mk_note_text = 'Groups ';
  await p._mkNoteClick('mk_note_save', u.entity_id);
  assert.equal(u.note, 'Groups');
  assert.equal(p._mkNoteEdit, null);
  p._mkNoteClick('mk_note_edit', u.entity_id);
  p._draft.mk_note_text = 'dropped';
  p._mkNoteClick('mk_note_cancel');
  assert.match(p._mkCard(u), /class="mknote">[\s\S]*Groups/);
  await p._mkNoteClick('mk_note_remove', u.entity_id);
  assert.doesNotMatch(p._mkCard(u), /class="mknote"/);
  assert.match(p._mkCard(u), /Add a note/);
  assert.deepEqual(asked.map((m) => [m.type, m.entity_id, m.text]), ['</textarea><i>', 'Groups ', ''].map((text) => ['system_hub/marketplace_note', u.entity_id, text]));
});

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

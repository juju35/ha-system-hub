// The page does not move when the panel is drawn again, every ten seconds (skipped without Chromium, but not in CI): <ha-card> shows
// its content a moment after it is drawn, and a page measured before that is empty, hence brought back to its top.
// Without the browser's scroll anchoring, which hides the jump in Chromium.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

let chromium;
try {
  ({ chromium } = await import('playwright'));
} catch (err) {
  if (process.env.CI) throw err;
}
const browser = await chromium?.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}).catch((err) => {
  if (process.env.CI) throw err;
  return null;
});
test.after(() => browser?.close());

// <ha-card> like Home Assistant's (Lit): its slot comes a moment after it enters the page.
const HA_CARD = `customElements.define("ha-card", class extends HTMLElement {
  connectedCallback() {
    if (this.shadowRoot) return;
    this.attachShadow({ mode: "open" }).innerHTML = "<style>:host{display:block}</style>";
    Promise.resolve().then(() => this.shadowRoot.append(document.createElement("slot")));
  }
});`;
const panelSource = readFileSync(new URL('../custom_components/system_hub/frontend/system-hub-panel.js', import.meta.url), 'utf8');

const filler = '<div style="height:900px"></div>';
const list = (cls, key) => `<div class="${cls}" ${key ? `data-scroll="${key}"` : ''} style="height:200px;overflow:auto"><div style="height:800px"></div></div>`;
const VIEWS = {
  'the network map': ['silent', '<svg class="nsvg" viewBox="0 0 600 300" style="width:100%;height:300px"></svg>'],
  'the map of the house': ['house', '<div class="hmviewport" data-scroll="map:" style="overflow:auto"><div class="hmboard" style="width:2000px;height:300px"></div></div>'],
  'the inventory': ['house', list('hsinvwrap', 'inventory')],
  'the details of a device': ['house', list('hsdbody', 'device:a')],
  'the folder picker': ['purge', list('pklist', 'pk:media')],
};

test('a redraw keeps the scroll of the page, of its lists and the focus', { skip: !browser && 'no Chromium' }, async () => {
  for (const [name, [tab, html]] of Object.entries(VIEWS)) {
    const page = await browser.newPage({ viewport: { width: 900, height: 400 } });
    await page.setContent('<!doctype html><body style="margin:0"></body>');
    for (const content of [HA_CARD, panelSource]) await page.addScriptTag({ content });
    const out = await page.evaluate(
      async ({ tab, html }) => {
        const frames = async (n) => {
          while (n--) await new Promise(requestAnimationFrame);
        };
        document.scrollingElement.style.overflowAnchor = 'none';
        const el = document.createElement('system-hub-panel');
        // The drawing itself: a tab with its content, without the data of Home Assistant
        Object.assign(el, { _tabs: () => [tab], _groups: () => [], _applyRoute() {}, _applyHeader() {}, _mountBanner() {}, _load() {}, _start() {} });
        el._top = () => '';
        el._content = () => `<ha-card>${html}<button data-action="refresh">Refresh</button></ha-card>`;
        el._tab = tab;
        document.body.appendChild(el);
        el._render();
        await frames(4);
        const root = el.shadowRoot;
        window.scrollTo(0, 1e6);
        for (const box of root.querySelectorAll('[data-scroll]')) box.scrollTop = 120;
        root.querySelector('button[data-action="refresh"]').focus({ preventScroll: true });
        await frames(2);
        const state = () => [window.scrollY, [...root.querySelectorAll('[data-scroll]')].map((box) => box.scrollTop), root.activeElement?.dataset.action, root.querySelector('main').style.minHeight];
        const drawn = root.querySelector('ha-card');
        const before = state();
        el._render();
        await frames(4);
        const once = state();
        // Twice before a frame: the second drawing does not take the lists of the first one, not back in place yet
        el._render();
        el._render();
        await frames(4);
        return { redrawn: !drawn.isConnected, before, once, twice: state() };
      },
      { tab, html: filler + html },
    );
    assert.ok(out.redrawn && out.before[0] > 0 && out.before[2] === 'refresh', `${name}: drawn again, on a scrolled page`);
    assert.deepEqual(out.once, out.before, name);
    assert.deepEqual(out.twice, out.before, `${name}, drawn twice`);
    await page.close();
  }
});

test('what an action brings into view is shown, with the focus, once drawn', { skip: !browser && 'no Chromium' }, async () => {
  const page = await browser.newPage({ viewport: { width: 900, height: 400 } });
  await page.setContent('<!doctype html><body style="margin:0"></body>');
  for (const content of [HA_CARD, panelSource]) await page.addScriptTag({ content });
  const out = await page.evaluate(async () => {
    const frames = async (n) => {
      while (n--) await new Promise(requestAnimationFrame);
    };
    const el = document.createElement('system-hub-panel');
    Object.assign(el, { _messages: {}, _tabs: () => ['backups'], _groups: () => [], _applyRoute() {}, _applyHeader() {}, _mountBanner() {}, _load() {}, _start() {} });
    el._top = () => '';
    el._content = () =>
      `<ha-card>${el._bxAsk ? '<div class="bxask"><button data-action="bx_cancel">Cancel</button></div>' : ''}<div style="height:900px"></div><button data-action="bx_ask">Delete</button></ha-card>`;
    el._tab = 'backups';
    document.body.appendChild(el);
    el._render();
    await frames(4);
    const root = el.shadowRoot;
    const button = root.querySelector('[data-action="bx_ask"]');
    window.scrollTo(0, 1e6);
    button.focus({ preventScroll: true });
    await frames(2);
    el._bxClick(button, 'bx_ask');
    await frames(4);
    const seen = () => root.querySelector('.bxask').getBoundingClientRect();
    const asked = { shown: seen().top >= 0 && seen().bottom <= 400, focus: root.activeElement?.dataset.action };
    // A measure that fails leaves neither the height nor the old positions behind
    el._slFixZoom = () => {
      throw new Error('measure');
    };
    el._content = () => '<ha-card><svg class="nsvg"></svg></ha-card>';
    el._render();
    await frames(4);
    return { asked, height: root.querySelector('main').style.minHeight, scrolls: el._scrolls };
  });
  assert.deepEqual(out, { asked: { shown: true, focus: 'bx_cancel' }, height: '', scrolls: null });
  await page.close();
});

test('every list that scrolls by itself says what it shows', () => {
  for (const cls of ['hmviewport', 'hsdbody', 'pktree', 'pklist', 'hsinvwrap']) {
    const drawn = panelSource.match(new RegExp(`<(?:div|nav) class="${cls}[" $][^\\n]*`, 'g')) || [];
    assert.ok(drawn.length, cls);
    for (const line of drawn) assert.match(line, /data-scroll="/, cls);
  }
});

test('a read of the state that changes nothing shown leaves the tab as it is', { skip: !browser && 'no Chromium' }, async () => {
  const page = await browser.newPage({ viewport: { width: 900, height: 400 } });
  await page.setContent('<!doctype html><body style="margin:0"></body>');
  for (const content of [HA_CARD, panelSource]) await page.addScriptTag({ content });
  const out = await page.evaluate(() => {
    const el = document.createElement('system-hub-panel');
    let tab = 'backups';
    let text = 'one';
    Object.assign(el, { _tabs: () => [tab], _groups: () => [], _applyRoute() {}, _applyHeader() {}, _mountBanner() {}, _load() {}, _start() {}, _hsKeepArt() {}, _hsMountMap() {}, _hsFitMap() {} });
    el._top = () => '';
    el._content = () => `<ha-card>${text}</ha-card>`;
    el._tab = tab;
    document.body.appendChild(el);
    el._render();
    // Whether the tab is written again
    const written = (draw) => {
      const before = el.shadowRoot.querySelector('main ha-card');
      draw();
      return el.shadowRoot.querySelector('main ha-card') !== before;
    };
    const out = { same: written(() => el._idleRender()), asked: written(() => el._render()) };
    text = 'two';
    out.other = written(() => el._idleRender());
    tab = el._tab = 'house';
    el._render();
    out.house = written(() => el._idleRender());
    return out;
  });
  assert.deepEqual(out, { same: false, asked: true, other: true, house: true });
  await page.close();
});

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
  assert.deepEqual(out, { same: false, asked: true, other: true, house: false });
  await page.close();
});

// A panel with one tab, its content given by `content`, its banner by `title`
const onePage = async (run, arg) => {
  const page = await browser.newPage({ viewport: { width: 900, height: 400 } });
  await page.setContent('<!doctype html><body style="margin:0"></body>');
  for (const content of [HA_CARD, panelSource]) await page.addScriptTag({ content });
  await page.evaluate(() => {
    window.frames4 = async () => {
      for (let n = 0; n < 4; n++) await new Promise(requestAnimationFrame);
    };
    window.panelOf = (tab, title, content) => {
      const el = document.createElement('system-hub-panel');
      Object.assign(el, { _tabs: () => [tab], _groups: () => [tab], _applyRoute() {}, _applyHeader() {}, _load() {}, _start() {} });
      el._top = () => `<div class="shtop"><div class="shbanner good"><svg class="shscene"></svg><div class="shhead"><span class="shtitle">${title()}</span><span class="shzooms"></span></div></div></div>`;
      el._content = content;
      el._tab = tab;
      document.body.appendChild(el);
      el._render();
      return el;
    };
  });
  const out = await page.evaluate(run, arg);
  await page.close();
  return out;
};

test('a read of the state writes only what shows something else: the rest, the focus and the text selected stay', { skip: !browser && 'no Chromium' }, async () => {
  const out = await onePage(async () => {
    let [seen, title] = ['1 minute', 'one'];
    const el = panelOf('silent', () => title, () => `<ha-card><p class="a">Read ${seen} ago</p><p class="b">Some text</p><button data-action="refresh">Refresh</button><input data-draft="q" value=""></ha-card>`);
    await frames4();
    const root = el.shadowRoot;
    const at = (sel) => root.querySelector(sel);
    const kept = ['ha-card', '.a', '.b', '.shbanner', '.shscene', '.tab', 'ha-menu-button.bmenu', 'button[data-action="refresh"]'].map((sel) => [sel, at(sel)]);
    at('.tab').focus();
    at('input').value = 'typed';
    getSelection().selectAllChildren(at('.b'));
    seen = '2 minutes';
    title = 'two';
    el._idleRender();
    await frames4();
    return {
      lost: kept.filter(([sel, node]) => at(sel) !== node).map(([sel]) => sel),
      texts: [at('.a').textContent, at('.shtitle').textContent],
      typed: at('input').value,
      focus: root.activeElement?.dataset.group,
      menu: at('.shhead').firstElementChild.localName,
      cogs: root.querySelectorAll('[data-action="go_settings"]').length,
    };
  });
  assert.deepEqual(out, { lost: [], texts: ['Read 2 minutes ago', 'two'], typed: 'typed', focus: 'silent', menu: 'ha-menu-button', cogs: 1 });
});

test('a page brought up to date shows the same as one drawn whole', { skip: !browser && 'no Chromium' }, async () => {
  const wrong = await onePage(async () => {
    let seed = 5;
    const rnd = (n) => (seed = (seed * 48271) % 2147483647) % n;
    const rows = [];
    const row = (r) => `<div class="item ${r.tone}"${r.tip ? ` title="${r.tip}"` : ''}><b>${r.id}</b>${r.on ? '<i class="on"></i>' : ''}<img alt="${r.tone}"><select><option ${r.on ? 'selected' : ''}>a</option></select><textarea>${r.tip}</textarea><input value="${r.tip}" type="text"></div>`;
    const el = panelOf('house', () => rows.length, () => `<ha-card>${rows.map(row).join('')}</ha-card>${rows.length % 2 ? '<h2>Odd</h2>' : ''}<ha-card>end</ha-card>`);
    const shown = () => ['.topbar', 'main'].map((sel) => el.shadowRoot.querySelector(sel).innerHTML).join('') + [...el.shadowRoot.querySelectorAll('input, textarea')].map((f) => f.value);
    const out = [];
    for (let n = 0; n < 150; n++) {
      const at = rnd(rows.length + 1);
      if (rnd(3)) rows.splice(at, 0, { id: n, tone: ['good', 'bad'][rnd(2)], tip: ['', 'tip'][rnd(2)], on: rnd(2) });
      else rows.splice(at, 1 + rnd(3));
      if (rows[0]) Object.assign(rows[rnd(rows.length)], { tone: 'warn', on: rnd(2), tip: `t${n}` });
      if (!rnd(9)) rows.reverse();
      el._idleRender();
      const patched = shown();
      el._render();
      if (patched !== shown()) out.push(n);
    }
    return out;
  });
  assert.deepEqual(wrong, []);
});

test('a list left in place is where it was put since, one written again goes back there', { skip: !browser && 'no Chromium' }, async () => {
  const out = await onePage(async () => {
    let [text, kind] = ['one', 'div'];
    const el = panelOf('house', () => 'House', () => `<ha-card><p>${text}</p><${kind}><div class="hsinvwrap" data-scroll="inventory" style="height:200px;overflow:auto"><div style="height:800px"></div></div></${kind}><div style="height:900px"></div></ha-card>`);
    await frames4();
    const list = () => el.shadowRoot.querySelector('.hsinvwrap');
    window.scrollTo(0, 300);
    list().scrollTop = 120;
    const first = list();
    text = 'two';
    el._idleRender();
    list().scrollTop = 150;
    await frames4();
    const inPlace = [list() === first, list().scrollTop, window.scrollY];
    kind = 'section';
    el._idleRender();
    await frames4();
    return { inPlace, again: [list() === first, list().scrollTop, window.scrollY] };
  });
  assert.deepEqual(out, { inPlace: [true, 150, 300], again: [false, 150, 300] });
});

test('what a part of a tab reads by itself leaves an open form alone, but for what is asked for', () => {
  const at = panelSource.indexOf('_readRender(force) {');
  assert.ok(at > 0);
  // Every background read (`_xxLoad`) goes by _readRender or _idleRender
  for (const name of ['_inLoad', '_bkLoad', '_pgLoad', '_scLoad', '_rsLoad']) {
    const from = panelSource.indexOf(`async ${name}(`);
    const body = panelSource.slice(from, panelSource.indexOf('\n  }', from));
    assert.match(body, /_readRender\(force\)/, name);
  }
});

test('an element that fills itself is not emptied when only its attributes change', { skip: !browser && 'no Chromium' }, async () => {
  const out = await onePage(async () => {
    customElements.define('ha-icon', class extends HTMLElement {
      static observedAttributes = ['icon'];
      connectedCallback() {
        this.innerHTML = `<b>${this.getAttribute('icon')}</b>`;
      }
      attributeChangedCallback() {
        if (this.isConnected) this.connectedCallback();
      }
    });
    let busy = true;
    const el = panelOf('house', () => 'House', () => `<ha-card><button><ha-icon${busy ? ' class="spin"' : ''} icon="${busy ? 'loading' : 'refresh'}"></ha-icon>Refresh</button></ha-card>`);
    busy = false;
    el._idleRender();
    const icon = el.shadowRoot.querySelector('main ha-icon');
    return [icon.className, icon.innerHTML];
  });
  assert.deepEqual(out, ['', '<b>refresh</b>']);
});

test('a row gone while the count at the head and the footer change: the other rows stay, with the focus', { skip: !browser && 'no Chromium' }, async () => {
  const out = await onePage(async () => {
    let ids = [1, 2, 3, 4, 5, 6];
    const el = panelOf('silent', () => 'one', () => `<ha-card><div class="lhead">${ids.length}</div>${ids.map((i) => `<div class="row" id="r${i}"><button data-action="refresh">${i}</button></div>`).join('')}<div class="foot">Hidden: ${6 - ids.length}</div></ha-card>`);
    await frames4();
    const root = el.shadowRoot;
    const draw = async (next) => {
      const rows = new Map([...root.querySelectorAll('.row')].map((row) => [row.id, row]));
      ids = next;
      el._idleRender();
      await frames4();
      const shown = [...root.querySelectorAll('.row')];
      return { shown: root.querySelector('ha-card').textContent, kept: shown.filter((row) => rows.get(row.id) === row).length };
    };
    root.querySelector('#r5 button').focus();
    const out = [await draw([1, 2, 4, 5, 6]), await draw([1, 2, 4, 5]), await draw([0, 1, 2, 4, 5])];
    return { out, focus: root.activeElement?.textContent };
  });
  assert.deepEqual(out.out.map((o) => o.shown), ['512456Hidden: 1', '41245Hidden: 2', '501245Hidden: 1']);
  assert.deepEqual(out.out.map((o) => o.kept), [5, 4, 4]);
  assert.equal(out.focus, '5');
});

test('drawn whole, the focus stays on the button of its own row', { skip: !browser && 'no Chromium' }, async () => {
  const focus = await onePage(async () => {
    const el = panelOf('silent', () => 'one', () => `<ha-card>${['a', 'b', 'c'].map((key) => `<button data-action="lc_menu" data-key="${key}">Hide</button>`).join('')}</ha-card>`);
    await frames4();
    el.shadowRoot.querySelector('[data-key="b"]').focus();
    el._render();
    await frames4();
    return el.shadowRoot.activeElement?.dataset.key;
  });
  assert.equal(focus, 'b');
});

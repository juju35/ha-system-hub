// What the panel draws, and when (skipped without Chromium, but not in CI): only what shows something else, once per
// read, a tab opened at its top, and nothing left behind once the panel is closed.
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

const panelSource = readFileSync(new URL('../custom_components/system_hub/frontend/system-hub-panel.js', import.meta.url), 'utf8');
const options = { skip: !browser && 'no Chromium' };

// The panel with a tab of its own content: a long page, a search field and a row per update
const open = async () => {
  const page = await browser.newPage({ viewport: { width: 900, height: 400 } });
  await page.setContent('<!doctype html><body style="margin:0"></body>');
  await page.addScriptTag({ content: panelSource });
  await page.evaluate(() => {
    window.frames2 = async () => {
      for (let i = 0; i < 4; i++) await new Promise(requestAnimationFrame);
    };
    window.listening = new Set();
    window.connection = {
      addEventListener: (_type, fn) => window.listening.add(fn),
      removeEventListener: (_type, fn) => window.listening.delete(fn),
    };
    window.make = (tab, answers = {}) => {
      const el = document.createElement('system-hub-panel');
      Object.assign(el, { _tabs: () => ['marketplace', 'orphans'], _groups: () => [], _groupTabs: () => [], _applyRoute() {}, _applyHeader() {}, _start() {}, _reportTone() {}, _kinds: [] });
      el._banner = () => '<div class="shbanner"><div class="shhead"></div><div class="shzooms"></div></div>';
      el._subtabs = () => '';
      el._content = () => {
        el.contents = (el.contents || 0) + 1;
        const { pct } = el._updLive('update.a');
        return `<ha-card><input data-draft="orph_q" value="${el._draft.orph_q || ''}"><p class="pct">${pct ?? ''}</p><p class="q">${el._draft.orph_q || ''}</p><img class="logo" alt="">
          <div style="height:2000px">${el._tab}</div></ha-card>`;
      };
      el._tab = tab;
      el._state = { loaded: true, marketplace: { list: [{ entity_id: 'update.a' }] } };
      el._hass = { language: 'en' };
      el.hass = { language: 'en', states: {}, connection: window.connection, callWS: async (msg) => answers[msg.type]?.() };
      return el;
    };
  });
  return page;
};

test('the progress of an update and a key typed write only what changes', options, async () => {
  const page = await open();
  const out = await page.evaluate(async () => {
    const el = window.make('marketplace');
    el._load = () => {};
    document.body.append(el);
    el._render();
    await window.frames2();
    const main = el.shadowRoot.querySelector('main');
    const [logo, input] = [main.querySelector('.logo'), main.querySelector('input')];
    const installing = (n) => ({ ...el._hass, states: { 'update.a': { attributes: { in_progress: true, update_percentage: n } } } });
    for (const n of [0, 20, 40]) el.hass = installing(n);
    const pct = main.querySelector('.pct').textContent;
    input.focus();
    input.value = 'kit';
    input.dispatchEvent(new Event('input', { bubbles: true }));
    await window.frames2();
    return { pct, typed: main.querySelector('.q').textContent, logo: logo.isConnected, input: input.isConnected && el.shadowRoot.activeElement === input && input.value };
  });
  assert.deepEqual(out, { pct: '40', typed: 'kit', logo: true, input: 'kit' });
  await page.close();
});

test('another tab opens at its top', options, async () => {
  const page = await open();
  const out = await page.evaluate(async () => {
    const el = window.make('marketplace');
    el._load = () => {};
    document.body.append(el);
    el._render();
    await window.frames2();
    window.scrollTo(0, 900);
    await window.frames2();
    const before = window.scrollY;
    el._selectTab('marketplace');
    const same = window.scrollY;
    el._selectTab('orphans');
    await window.frames2();
    return { before, same, after: window.scrollY, tab: el._tab };
  });
  assert.deepEqual(out, { before: 900, same: 900, after: 0, tab: 'orphans' });
  await page.close();
});

test('a read draws once, and again only when a slow read brings something', options, async () => {
  const page = await open();
  const out = await page.evaluate(async () => {
    let answer;
    const el = window.make('orphans', {
      'system_hub/state': () => ({ loaded: true, database: {} }),
      'system_hub/database': () => new Promise((resolve) => (answer = resolve)),
    });
    document.body.append(el);
    await window.frames2();
    const counts = [];
    const count = async (act) => {
      el.contents = 0;
      await act();
      await window.frames2();
      counts.push(el.contents);
    };
    await count(() => answer({}));
    await count(() => el._load());
    await count(() => el._load());
    return counts;
  });
  assert.deepEqual(out, [1, 1, 1]);
  await page.close();
});

test('a closed panel no longer listens to the connection', options, async () => {
  const page = await open();
  const out = await page.evaluate(async () => {
    const counts = [];
    for (let i = 0; i < 3; i++) {
      const el = window.make('orphans');
      let loads = 0;
      el._load = () => loads++;
      document.body.append(el);
      for (const fn of window.listening) fn();
      counts.push([window.listening.size, loads > 0]);
      el.remove();
      counts.push(window.listening.size);
      // Put back (moved in the page): listens again, once
      document.body.append(el);
      counts.push(window.listening.size);
      el.remove();
    }
    return counts;
  });
  assert.deepEqual(out, Array(3).fill([[1, true], 0, 1]).flat());
  await page.close();
});

test('a note being written stays, with its caret, when the state is read again', options, async () => {
  const page = await open();
  const out = await page.evaluate(async () => {
    const el = window.make('marketplace');
    el._load = () => {};
    const list = [{ entity_id: 'update.a', title: 'A', installed: '1', latest: '2', note: 'Old' }];
    el._state.marketplace.list = list;
    el._content = () => el._state.marketplace.list.map((u) => el._mkCard(u)).join('');
    document.body.append(el);
    el._render();
    await window.frames2();
    const main = el.shadowRoot.querySelector('main');
    main.querySelector('[data-action="mk_note_edit"]').click();
    await window.frames2();
    const field = main.querySelector('textarea');
    const opened = [el.shadowRoot.activeElement === field, field.value];
    field.value = 'Check the groups';
    field.dispatchEvent(new Event('input', { bubbles: true }));
    field.setSelectionRange(5, 5);
    const seen = [];
    const kept = [];
    // Nothing new, then a newer version and one more update above it
    for (const next of [list, [{ entity_id: 'update.0', title: '0', installed: '1', latest: '2' }, { ...list[0], latest: '3' }]]) {
      el._state = { ...el._state, marketplace: { list: next } };
      el._idleRender();
      await window.frames2();
      const now = main.querySelector('textarea');
      seen.push([el.shadowRoot.activeElement === now, now.value, now.selectionStart]);
      kept.push(now === field);
    }
    let more = 0;
    el.addEventListener('hass-more-info', () => more++);
    main.querySelector('textarea').click();
    return { opened, seen, kept: kept[0], more };
  });
  assert.deepEqual(out, { opened: [true, 'Old'], seen: Array(2).fill([true, 'Check the groups', 5]), kept: true, more: 0 });
  await page.close();
});

test('a note opened, cancelled and saved writes its own card only, and gives the focus back', options, async () => {
  const page = await open();
  const out = await page.evaluate(async () => {
    const el = window.make('marketplace');
    el._load = () => {};
    el._toast = () => {};
    el._hass.callWS = async (msg) => ({ note: msg.text });
    el._state.marketplace.list = ['a', 'b'].map((id) => ({ entity_id: `update.${id}`, title: id, installed: '1', latest: '2' }));
    el._content = () => el._state.marketplace.list.map((u) => el._mkCard(u)).join('');
    document.body.append(el);
    el._render();
    await window.frames2();
    const main = el.shadowRoot.querySelector('main');
    const [first, banner] = [main.querySelector('.mkcard'), el.shadowRoot.querySelector('.shbanner')];
    const press = async (action) => {
      main.querySelector(`[data-action="${action}"][data-entity="update.b"], .mknoteform [data-action="${action}"]`).click();
      await window.frames2();
    };
    const focus = () => [el.shadowRoot.activeElement?.dataset.action, el.shadowRoot.activeElement?.dataset.entity];
    const seen = [];
    for (const end of ['mk_note_cancel', 'mk_note_save']) {
      await press('mk_note_edit');
      main.querySelector('[data-draft="mk_note_text"]').value = 'Groups';
      main.querySelector('[data-draft="mk_note_text"]').dispatchEvent(new Event('input', { bubbles: true }));
      await press(end);
      seen.push([first.isConnected && banner.isConnected, main.querySelector('.mknote')?.textContent.trim() ?? '', main.querySelector('textarea') === null, ...focus()]);
    }
    return seen;
  });
  assert.deepEqual(out, [
    [true, '', true, 'mk_note_edit', 'update.b'],
    [true, 'Groups', true, 'mk_note_edit', 'update.b'],
  ]);
  await page.close();
});

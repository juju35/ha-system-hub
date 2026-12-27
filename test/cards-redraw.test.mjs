// A card drawn again keeps what it already shows: the same elements, brought up to date, and the page in place
// (skipped without Chromium, but not in CI).
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { devices, entities, states } from './system-monitor-card/mock-states.mjs';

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

const source = readFileSync(new URL('../custom_components/system_hub/frontend/cards/system-monitor-card.js', import.meta.url), 'utf8');

test('a new state updates the card in place, on a page scrolled to its end', { skip: !browser && 'no Chromium' }, async () => {
  const page = await browser.newPage({ viewport: { width: 400, height: 400 } });
  await page.setContent('<!doctype html><body style="margin:0"><div style="height:900px"></div><div id="root" style="width:300px"></div></body>');
  await page.addScriptTag({ content: source, type: 'module' });
  const out = await page.evaluate(
    async ({ states, entities, devices }) => {
      const frames = async (n) => {
        while (n--) await new Promise(requestAnimationFrame);
      };
      await customElements.whenDefined('sh-system-card');
      document.scrollingElement.style.overflowAnchor = 'none';
      const el = document.createElement('sh-system-card');
      el.setConfig({ type: 'custom:sh-system-card', illustration: false, title: 'A title longer than this card' });
      const hass = (cpu) => {
        const next = structuredClone(states);
        for (const [id, st] of Object.entries(next)) if (/processor_use|cpu/.test(id) && !Number.isNaN(Number(st.state))) st.state = String(cpu);
        return { states: next, entities, devices, language: 'en', locale: { language: 'en' }, themes: { darkMode: false }, callWS: () => new Promise(() => {}) };
      };
      el.hass = hass(12);
      document.querySelector('#root').append(el);
      await frames(4);
      window.scrollTo(0, 1e6);
      await frames(2);
      const nodes = [...el.shadowRoot.querySelectorAll('ha-card, ha-card *')];
      const [text, scroll] = [el.shadowRoot.querySelector('ha-card').textContent, window.scrollY];
      el.hass = hass(57);
      await frames(4);
      return { nodes: nodes.length, kept: nodes.filter((n) => n.isConnected).length, changed: el.shadowRoot.querySelector('ha-card').textContent !== text, scroll, after: window.scrollY };
    },
    { states, entities, devices },
  );
  assert.ok(out.changed && out.nodes > 20 && out.scroll > 0, JSON.stringify(out));
  assert.equal(out.kept, out.nodes, 'no element is replaced');
  assert.equal(out.after, out.scroll);
  await page.close();
});

// The header's round button to the panel, on every module card: the card's own tab, only with the panel in
// `hass.panels` (Home Assistant leaves it out for a user who is not an administrator), first of the header's buttons.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

const TABS = {
  'battery-monitor': 'batteries',
  'git-sync': 'git_sync',
  'marketplace-refresh': 'marketplace',
  'integration-watchdog': 'watchdog',
  'orphan-entities': 'orphans',
  security: 'security',
  'automation-monitor': 'automations',
  'system-monitor': 'system',
};
const panel = readFileSync(new URL('../src/system-hub-panel/core.js', import.meta.url), 'utf8');

for (const [card, tab] of Object.entries(TABS)) {
  const { shbOpenPanel, shBanner } = await import(`../src/${card}-card/illustrated-header.js`);

  test(`${card}: the button opens the ${tab} tab, only with the panel`, () => {
    const link = shbOpenPanel({ panels: { 'system-hub': {} } }, tab, 'Open the panel');
    assert.match(link, new RegExp(`^<a class="open-panel" [^>]*href="/system-hub/${tab}" title="Open the panel" aria-label="Open the panel">`));
    assert.equal(shbOpenPanel({ panels: { config: {} } }, tab, 'Open the panel'), '');
    assert.equal(shbOpenPanel({}, tab, 'Open the panel'), '');
    const built = readFileSync(new URL(`../custom_components/system_hub/frontend/cards/${card}-card.js`, import.meta.url), 'utf8');
    assert.ok(built.includes(`shbOpenPanel(this._hass, '${tab}', this._t('open_panel'))`));
    assert.match(panel, new RegExp(`'${tab}'`), 'a tab of the panel');
  });

  test(`${card}: the button is styled on the illustrated and the classic header`, () => {
    const link = shbOpenPanel({ panels: { 'system-hub': {} } }, tab, 'Open');
    const html = `<ha-card><div class="head"><div class="title">T</div>${link}<button class="zoom"></button></div></ha-card>`;
    const illustrated = shBanner(html, { hass: {}, config: {}, scene: 'system' });
    assert.match(illustrated, /\.sh-banner \.open-panel:has\(~ button\) \{ right:33px; \}/);
    assert.match(shBanner(html, { hass: {}, config: { illustration: false } }), /\.open-panel \{ flex:none; width:24px; height:24px;/);
    assert.doesNotMatch(shBanner('<ha-card></ha-card>', { hass: {}, config: { illustration: false } }), /open-panel/);
  });
}

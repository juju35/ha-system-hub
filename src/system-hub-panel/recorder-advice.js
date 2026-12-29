// Database tab, Advised configuration: the integrations that write much that nobody reads, from
// system_hub/database_advice, each ticked to leave it out of the recorder. The lines are wildcards where they reach no
// other entity, whole domains for update and calendar, the rest one by one; the entities kept for their history or
// their statistics are added only when asked. The block shown and copied carries the lines configuration.yaml
// already has (recorder: exclude:) and the new ones, without twice the same line.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_ADV_KEYS = ['domains', 'entity_globs', 'entities'];
// Kept as configuration.yaml has them, since the block replaces the whole exclude: section
var SH_ADV_KEPT_KEYS = ['event_types'];

// A YAML list item: quoted when YAML would read it otherwise (a wildcard first is an alias)
function shAdvItem(value) {
  return /^[*&!%@`|>'"{}[\],#?:-]|[:#]\s|\s$/.test(value) ? `"${value.replace(/["\\]/g, '\\$&')}"` : value;
}

export var SH_ADVICE_METHODS = {
  // Read once the counts are there, again with them (Recount)
  async _dbAdvLoad(force) {
    if (!this._hass?.callWS || (!force && this._dbAdv?.at)) return;
    this._dbAdv = { ...(this._dbAdv || {}), at: Date.now() };
    try {
      var data = await this._hass.callWS({ type: 'system_hub/database_advice' });
      this._dbAdv = { data, at: Date.now(), error: null };
      this._dbAdvReset();
    } catch (err) {
      this._dbAdv = { ...this._dbAdv, error: shErr(err) };
    }
    if (this._tab === 'database') this._readRender(force);
  },

  // The integrations ticked as advised, none of the kept entities added: when read, and on a tab change
  _dbAdvReset() {
    var adv = this._dbAdv;
    if (!adv?.data) return;
    adv.picked = new Set((adv.data.groups || []).filter((g) => g.advised).map((g) => g.key));
    adv.all = new Set();
  },

  // The lines of the integrations ticked, after those already in configuration.yaml, each once
  _dbAdvLines() {
    var adv = this._dbAdv;
    var current = adv?.data?.current || null;
    var lines = Object.fromEntries([...SH_ADV_KEYS, ...SH_ADV_KEPT_KEYS].map((k) => [k, [...(current?.[k] || [])]]));
    var added = 0;
    for (var g of adv?.data?.groups || []) {
      if (!adv.picked.has(g.key)) continue;
      var own = adv.all.has(g.key) ? g.lines_all : g.lines;
      for (var key of SH_ADV_KEYS) {
        for (var value of own?.[key] || []) {
          if (lines[key].includes(value)) continue;
          lines[key].push(value);
          added += 1;
        }
      }
    }
    return { lines, added, current };
  },

  _dbAdvYaml(lines) {
    var out = ['recorder:', '  exclude:'];
    for (var key of [...SH_ADV_KEYS, ...SH_ADV_KEPT_KEYS]) {
      if (!lines[key]?.length) continue;
      out.push(`    ${key}:`, ...lines[key].map((v) => `      - ${shAdvItem(v)}`));
    }
    return out.join('\n');
  },

  // The states a day the integrations ticked would no longer write, and how many entities they hold
  _dbAdvGain() {
    var adv = this._dbAdv;
    var states = 0;
    var entities = 0;
    for (var g of adv?.data?.groups || []) {
      if (!adv.picked.has(g.key)) continue;
      var all = adv.all.has(g.key);
      states += all ? (g.count_all ?? g.count) : g.count;
      entities += g.entities + (all ? g.kept : 0);
    }
    var total = adv?.data?.total_day || 0;
    return { states, entities, pct: total ? Math.round((states / total) * 100) : 0 };
  },

  _dbAdvAction(action, button) {
    if (action === 'dbadv_retry') return this._dbAdvLoad(true);
    var adv = this._dbAdv;
    if (!adv?.picked) return;
    var key = button.dataset.key;
    if (action === 'dbadv_pick') {
      if (adv.picked.has(key)) adv.picked.delete(key);
      else adv.picked.add(key);
    } else if (action === 'dbadv_all') {
      if (adv.all.has(key)) adv.all.delete(key);
      else {
        adv.all.add(key);
        adv.picked.add(key);
      }
    } else if (action === 'dbadv_copy') return this._dbCopy(this._dbAdvYaml(this._dbAdvLines().lines));
    return this._render();
  },

  // An integration's line: ticked to leave it out, its entities and lines, its states a day; a chip adds the kept ones
  _dbAdvRow(g) {
    var adv = this._dbAdv;
    var lang = this._hass?.language;
    var on = adv.picked.has(g.key);
    var all = adv.all.has(g.key);
    var own = all ? g.lines_all : g.lines;
    var globs = (own.entity_globs || []).length;
    var single = (own.entities || []).length;
    var day = all ? (g.count_all ?? g.count) : g.count;
    var sub = g.whole_domain
      ? [this._t('db_adv_whole'), this._t('db_adv_entities', { n: g.entities })]
      : [
          this._t('db_adv_entities', { n: g.entities + (all ? g.kept : 0) }),
          this._t('db_adv_lines', { g: globs, e: single }),
        ];
    sub.push(this._t('db_adv_day', { n: day.toLocaleString(lang) }));
    var tone = g.whole_domain ? '' : g.advised ? 'warn' : 'good';
    var pill = g.whole_domain ? '' : `<span class="pill ${tone}">${shEsc(this._t(g.advised ? 'db_adv_noisy' : 'db_adv_stats'))}</span>`;
    var kept = g.kept
      ? `<button class="pkchip dbadv-kept${all ? ' on' : ''}" data-action="dbadv_all" data-key="${shEsc(g.key)}" aria-pressed="${all}"
          title="${shEsc(this._t('db_adv_kept_title', { n: g.kept }))}">${all ? '<ha-icon icon="mdi:check"></ha-icon>' : ''}${shEsc(this._t('db_adv_kept', { n: g.kept }))}</button>`
      : '';
    return `<div class="dbdev dbadv${on ? ' on' : ''}">
      <button class="item dbrow" data-action="dbadv_pick" data-key="${shEsc(g.key)}" aria-pressed="${on}">
        <ha-icon icon="mdi:checkbox-${on ? 'marked' : 'blank-outline'}"></ha-icon>
        <div class="who"><div class="n">${shEsc(g.name)}</div><div class="s">${shEsc(sub.join(' · '))}</div></div>${pill}</button>${kept}</div>`;
  },

  // The Advised configuration card: what leaving the integrations ticked out would save, their lines, Copy
  _dbAdvice() {
    var adv = this._dbAdv;
    if (!adv) this._dbAdvLoad();
    var head = (sub, copy) => `<div class="lhead"><ha-icon icon="mdi:auto-fix"></ha-icon>
      <div class="dbadv-t"><span class="lname">${shEsc(this._t('db_adv_title'))}</span>${sub ? `<span class="s">${shEsc(sub)}</span>` : ''}</div>${copy || ''}</div>`;
    if (!adv?.data) {
      var body = adv?.error
        ? `<div class="item"><div class="who"><div class="s">${shEsc(this._t('failed', { error: adv.error }))}</div></div>
          ${this._button('dbadv_retry', 'mdi:refresh', this._t('refresh'), { quiet: true })}</div>`
        : `<div class="item">${this._spinner(this._t('loading'), true)}</div>`;
      return `<ha-card class="list">${head('')}${body}</ha-card>`;
    }
    var groups = adv.data.groups || [];
    if (!groups.length) {
      return `<ha-card class="list">${head('')}<div class="item"><div class="who"><div class="s">${shEsc(this._t('db_adv_none'))}</div></div></div></ha-card>`;
    }
    var { lines, added, current } = this._dbAdvLines();
    var gain = this._dbAdvGain();
    var count = [...SH_ADV_KEYS, ...SH_ADV_KEPT_KEYS].reduce((n, k) => n + lines[k].length, 0);
    var sub = added
      ? this._t('db_adv_sub', { pct: gain.pct, n: gain.entities.toLocaleString(this._hass?.language), lines: count })
      : this._t('db_adv_pick');
    var copy = added ? this._button('dbadv_copy', 'mdi:content-copy', this._t('db_copy'), { quiet: true }) : '';
    var yaml = added
      ? `<div class="dbpick"><div class="dbadv-hint">${shEsc(this._t(current ? 'db_adv_replace' : 'db_adv_add'))}</div>
        <div class="dbyaml"><pre class="lgpre">${shEsc(this._dbAdvYaml(lines))}</pre></div></div>`
      : '';
    return `<ha-card class="list">${head(sub, copy)}${groups.map((g) => this._dbAdvRow(g)).join('')}${yaml}</ha-card>`;
  },
};

Object.assign(SystemHubPanel.prototype, SH_ADVICE_METHODS);

SystemHubPanel.STYLE += `
    .dbadv-t { flex:1; min-width:0; display:flex; flex-direction:column; }
    .dbadv-t .s, .dbadv-hint { font-size:12px; color:var(--secondary-text-color); }
    .dbadv .dbrow .who { display:block; }
    .dbadv .dbrow .pill { margin-left:8px; }
    .dbadv-kept { flex:none; margin-right:10px; background:none; border:1px solid var(--divider-color, rgba(127,127,127,.3)); color:var(--secondary-text-color); }
    .dbadv-kept.on { color:var(--primary-color); border-color:transparent; background:color-mix(in srgb, var(--primary-color) 12%, transparent); }
    @media (max-width: 600px) {
      .dbadv { flex-wrap:wrap; }
      .dbadv-kept { margin-left:42px; margin-bottom:6px; }
    }`;

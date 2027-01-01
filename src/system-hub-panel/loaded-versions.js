// Updates → the versions not running yet: what the Marketplace installed against what really runs. An integration runs the
// version Home Assistant read at its start (system_hub/loaded_versions); a card the file this page has loaded, whose
// address changes with each version of its dashboard resource. Shown only when there is a gap.
import { shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_LV_EVERY = 60000;

// The addresses of the scripts this page has loaded: the script tags, then what the browser timed (a list it may stop
// filling after a few hundred files: a card missing from it is not checked, never said to be up to date)
export function shLoadedScripts() {
  var tags = [...(document.querySelectorAll?.('script[src], link[rel="modulepreload"]') || [])].map((el) => el.src || el.href);
  var timed = (globalThis.performance?.getEntriesByType?.('resource') || []).map((e) => e.name);
  return new Set([...tags, ...timed].filter(Boolean));
}

var shLvUrl = (url, origin) => {
  try {
    return new URL(url, origin);
  } catch (_e) {
    return null;
  }
};
// Those addresses by file: what follows the ? of each time it was loaded
export function shScriptIndex(loaded, origin = globalThis.location?.origin) {
  var index = new Map();
  for (var url of [...loaded].map((u) => shLvUrl(u, origin)).filter(Boolean)) {
    var file = url.origin + url.pathname;
    if (!index.has(file)) index.set(file, new Set());
    index.get(file).add(url.search);
  }
  return index;
}

// Of a card: 'ok' (this page loaded each of its files at the address of now), 'page' (at another one: an earlier version),
// 'unknown' (not loaded here)
export function shCardLoaded(urls, index, origin = globalThis.location?.origin) {
  var states = (urls || []).map((u) => shLvUrl(u, origin)).filter(Boolean).map((url) => {
    var seen = index.get(url.origin + url.pathname);
    return !seen ? 'unknown' : seen.has(url.search) ? 'ok' : 'page';
  });
  return states.includes('page') ? 'page' : states.includes('unknown') || !states.length ? 'unknown' : 'ok';
}

export var SH_LOADED_METHODS = {
  // Asked when the tab is shown, and again after a minute (an update installed meanwhile)
  async _lvLoad() {
    if (!this._hass?.callWS || this._lv?.busy || (this._lv?.at && Date.now() - this._lv.at < SH_LV_EVERY)) return;
    this._lv = { ...(this._lv || {}), busy: true };
    var versions = this._lv.versions || [];
    try {
      versions = (await this._hass.callWS({ type: 'system_hub/loaded_versions' }))?.versions || [];
    } catch (_e) {
      // A nicety: the tab goes on without it
    }
    this._lv = { versions, at: Date.now() };
    if (this._tab === 'marketplace' && this.isConnected && versions.length) this._readRender();
  },

  _lvRows(versions) {
    var index = shScriptIndex(shLoadedScripts());
    return versions.map((v) => ({ ...v, state: v.kind === 'integration' ? (v.restart ? 'restart' : 'ok') : shCardLoaded(v.urls, index) }));
  },

  _lvSection() {
    this._lvLoad();
    if (!this._lv?.versions?.length) return '';
    // Compared once by reading, not at each drawing of the tab
    var rows = (this._lv.rows ??= this._lvRows(this._lv.versions));
    var gaps = rows.filter((r) => r.state === 'restart' || r.state === 'page');
    if (!gaps.length) return '';
    var banner = new Set((this._state.marketplace?.restart_pending || []).map((r) => r.entity_id));
    var unknown = rows.filter((r) => r.state === 'unknown').map((r) => r.name);
    var cell = (label, value, cls = '') => `<div class="lvc"><span class="s">${shEsc(this._t(label))}</span><b class="${cls}">${shEsc(value || '—')}</b></div>`;
    var items = gaps
      .map((r) => {
        var page = r.state === 'page';
        // The restart is offered at the top of the tab for those the Marketplace knows to be waiting
        var button = page
          ? this._button('page_reload', 'mdi:refresh', this._t('lv_refresh'), { quiet: true })
          : banner.has(r.entity_id)
            ? ''
            : this._button('ha_ask:restart', 'mdi:restart', this._t('ha_restart'), { quiet: true });
        return `<div class="item lvrow"><ha-icon icon="${page ? 'mdi:view-dashboard' : 'mdi:puzzle-outline'}"></ha-icon>
          <div class="who"><div class="n">${shEsc(r.name)} <span class="pill warn">${shEsc(this._t(page ? 'lv_refresh' : 'lv_restart'))}</span></div>
            <div class="lvs">${cell('lv_available', r.available)}${cell('lv_installed', r.installed)}${cell('lv_loaded', page ? this._t('lv_previous') : r.loaded, 'warn-text')}</div>
            <div class="s">${shEsc(this._t(page ? 'lv_why_page' : 'lv_why_restart'))}</div></div>${button}</div>`;
      })
      .join('');
    return `<ha-card class="list lvcard"><div class="lhead"><ha-icon icon="mdi:restart-alert"></ha-icon><span class="lname">${shEsc(this._t('lv_title'))}</span><span class="pill warn">${gaps.length}</span></div>${items}
      ${unknown.length ? `<details class="lvmore"><summary>${shEsc(this._t('lv_unknown'))} · ${unknown.length}</summary><div class="s">${shEsc(this._t('lv_unknown_hint', { names: unknown.join(', ') }))}</div></details>` : ''}</ha-card>
      ${banner.size ? '' : this._haDialog()}`;
  },
};

Object.assign(SystemHubPanel.prototype, SH_LOADED_METHODS);

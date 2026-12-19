// Logs → Debug sessions (4.27.0): debug logging for one integration for a set time, then put back as it was found,
// and a redacted report to download. system_hub/debug_sessions lists them; system_hub/debug_start and
// system_hub/debug_stop start and end one; system_hub/debug_report answers its redacted lines.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_DBG_MINUTES = [5, 15, 30, 60, 120];
var SH_DBG_ERRORS = ['running', 'not_found', 'bad_duration', 'not_running', 'not_enabled'];

export var SH_DEBUG_METHODS = {
  _dbgState() {
    this._inLoad('dbg', { type: 'system_hub/debug_sessions' }, 15000, false, 'logs');
    return this._in?.dbg?.data;
  },

  _dbgClock(iso) {
    return new Date(iso).toLocaleTimeString(this._hass?.locale?.language || this._hass?.language || undefined, { hour: '2-digit', minute: '2-digit' });
  },

  // The integrations that can be put in debug: those with a config entry, by name
  _dbgChoices() {
    var domains = new Set();
    for (var domain of this._hass?.config?.components || []) if (!domain.includes('.')) domains.add(domain);
    return [...domains].map((d) => [d, this._integrationName(d)]).sort((a, b) => a[1].localeCompare(b[1]));
  },

  _dbgCard() {
    var s = this._dbgState();
    if (!s?.running) return '';
    var running = new Set(s.running.map((r) => r.domain));
    var pick = this._draft.dbg_domain || '';
    var minutes = Number(this._draft.dbg_minutes || 15);
    var options = this._dbgChoices()
      .map(([d, name]) => `<option value="${shEsc(d)}"${d === pick ? ' selected' : ''}${running.has(d) ? ' disabled' : ''}>${shEsc(name)}</option>`)
      .join('');
    var durations = SH_DBG_MINUTES.filter((m) => m <= (s.max_minutes || 120))
      .map((m) => `<option value="${m}"${m === minutes ? ' selected' : ''}>${shEsc(this._t('dbg_minutes', { n: m }))}</option>`)
      .join('');
    var start = `<div class="actions dbgstart"><select class="hsput" data-draft="dbg_domain" aria-label="${shEsc(this._t('dbg_integration'))}"><option value="">${shEsc(this._t('dbg_pick'))}</option>${options}</select>
      <select class="hsput" data-draft="dbg_minutes" aria-label="${shEsc(this._t('dbg_duration'))}">${durations}</select>
      ${this._button('dbg_start', 'mdi:bug-play-outline', this._t('dbg_start'), { disabled: !pick || running.has(pick), data: { domain: pick } })}</div>`;
    var row = (r) => {
      var live = !r.ended;
      var when = live
        ? this._t('dbg_until', { time: this._dbgClock(r.ends) })
        : this._t(`dbg_ended_${r.reason || 'stopped'}`, { time: this._dbgClock(r.ended) });
      var lines = this._t('dbg_lines', { n: r.lines }) + (r.dropped ? ` · ${this._t('dbg_dropped')}` : '');
      var stop = live ? this._button('dbg_stop', 'mdi:stop-circle-outline', this._t('dbg_stop'), { quiet: true, data: { domain: r.domain }, busy: this._busy[`dbg_stop:${r.domain}`] }) : '';
      var download = this._button('dbg_report', 'mdi:download', this._t('dbg_report'), { quiet: true, data: { domain: r.domain }, busy: this._busy[`dbg_report:${r.domain}`] });
      return `<div class="item dbgrow${live ? ' live' : ''}"><ha-icon icon="${live ? 'mdi:bug-outline' : 'mdi:bug-check-outline'}"></ha-icon>
        <div class="who grow"><div class="n">${shEsc(this._integrationName(r.domain))}</div><div class="s">${shEsc([when, lines].join(' · '))}</div><div class="s">${shEsc(r.loggers.join(', '))}</div></div>${stop}${download}</div>`;
    };
    var rows = [...s.running, ...s.done].map(row).join('');
    return `<ha-card class="list dbgcard"><div class="hstitle">${shEsc(this._t('dbg_title'))}</div><div class="scnote">${shEsc(this._t('dbg_note'))}</div>${start}${this._message('dbg')}${rows}</ha-card>`;
  },

  async _dbgCall(key, msg) {
    this._busy[key] = true;
    this._render();
    try {
      var answer = await this._hass.callWS(msg);
      this._in = this._in || {};
      if (msg.type !== 'system_hub/debug_report') this._in.dbg = { at: Date.now(), data: answer };
      delete this._messages.dbg;
      return answer;
    } catch (err) {
      this._messages.dbg = { text: SH_DBG_ERRORS.includes(err?.code) ? this._t(`dbg_err_${err.code}`) : this._t('failed', { error: shErr(err) }), tone: 'bad' };
      return null;
    } finally {
      delete this._busy[key];
      this._render();
    }
  },

  _dbgDownload(report) {
    var url = URL.createObjectURL(new Blob([report.text], { type: 'text/plain;charset=utf-8' }));
    var a = document.createElement('a');
    a.href = url;
    a.download = report.filename;
    (this.shadowRoot || document.body).appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  },

  _dbgClick(button, action) {
    var domain = button.dataset.domain;
    if (action === 'dbg_start' && domain) {
      return this._dbgCall('dbg_start', { type: 'system_hub/debug_start', domain, minutes: Number(this._draft.dbg_minutes || 15) }).then((ok) => {
        if (ok) delete this._draft.dbg_domain;
      });
    }
    if (action === 'dbg_group' && domain) {
      this._draft.dbg_domain = domain;
      return this._dbgCall('dbg_start', { type: 'system_hub/debug_start', domain, minutes: Number(this._draft.dbg_minutes || 15) });
    }
    if (action === 'dbg_stop') return this._dbgCall(`dbg_stop:${domain}`, { type: 'system_hub/debug_stop', domain });
    if (action === 'dbg_report') {
      return this._dbgCall(`dbg_report:${domain}`, { type: 'system_hub/debug_report', domain }).then((report) => report && this._dbgDownload(report));
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_DEBUG_METHODS);

SystemHubPanel.STYLE += `
    .dbgcard { margin-bottom:12px; }
    .dbgcard { padding:14px 16px 6px; }
    .dbgcard .hstitle { margin-top:0; }
    .dbgstart { padding:4px 0 10px; flex-wrap:wrap; }
    .dbgrow.live > ha-icon { color:var(--warning-color, #ffa600); }
`;

// Logs → Debug sessions (4.27.0): debug logging for one integration for a set time, then put back as it was found,
// and a redacted report to download. system_hub/debug_sessions lists them; system_hub/debug_start and
// system_hub/debug_stop start and end one; system_hub/debug_report answers its redacted lines. A session can also follow
// an ESPHome device's own logs or an MQTT topic (5.0.0, system_hub/debug_source_start), and the retained messages of a
// topic are previewed, then cleared (system_hub/mqtt_retained, system_hub/mqtt_retained_clear).
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_DBG_MINUTES = [5, 15, 30, 60, 120];
var SH_DBG_ERRORS = ['running', 'not_found', 'bad_duration', 'not_running', 'not_enabled', 'not_connected', 'bad_topic', 'preview_first'];
var SH_DBG_KINDS = { integration: 'mdi:puzzle-outline', esphome: 'mdi:chip', mqtt: 'mdi:message-processing-outline' };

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

  // The ESPHome devices (their config entries), read once
  _dbgEsphome() {
    if (!(this._hass?.config?.components || []).includes('esphome')) return [];
    this._inLoad('dbg_esp', { type: 'config_entries/get', domain: 'esphome' }, 300000, false, 'logs');
    return (this._in?.dbg_esp?.data || []).filter((e) => e.state === 'loaded').map((e) => [e.entry_id, e.title]).sort((a, b) => a[1].localeCompare(b[1]));
  },

  _dbgCard() {
    var s = this._dbgState();
    if (!s?.running) return '';
    var running = new Set(s.running.map((r) => r.domain));
    var hasMqtt = (this._hass?.config?.components || []).includes('mqtt');
    var esphome = this._dbgEsphome();
    var kinds = ['integration', ...(esphome.length ? ['esphome'] : []), ...(hasMqtt ? ['mqtt'] : [])];
    var kind = kinds.includes(this._dbgKind) ? this._dbgKind : 'integration';
    var seg = kinds.length > 1 ? `<div class="hssegs" role="group">${kinds.map((k) => `<button class="hsseg${k === kind ? ' on' : ''}" data-action="dbg_kind" data-kind="${k}" aria-pressed="${k === kind}">${shEsc(this._t(`dbg_k_${k}`))}</button>`).join('')}</div>` : '';
    var pick = this._draft.dbg_domain || '';
    var minutes = Number(this._draft.dbg_minutes || 15);
    var options = this._dbgChoices()
      .map(([d, name]) => `<option value="${shEsc(d)}"${d === pick ? ' selected' : ''}${running.has(d) ? ' disabled' : ''}>${shEsc(name)}</option>`)
      .join('');
    var durations = SH_DBG_MINUTES.filter((m) => m <= (s.max_minutes || 120))
      .map((m) => `<option value="${m}"${m === minutes ? ' selected' : ''}>${shEsc(this._t('dbg_minutes', { n: m }))}</option>`)
      .join('');
    var duration = `<select class="hsput" data-draft="dbg_minutes" aria-label="${shEsc(this._t('dbg_duration'))}">${durations}</select>`;
    var start;
    if (kind === 'esphome') {
      var device = this._draft.dbg_esp || '';
      var devices = esphome.map(([id, title]) => `<option value="${shEsc(id)}"${id === device ? ' selected' : ''}${running.has(`esphome:${id}`) ? ' disabled' : ''}>${shEsc(title)}</option>`).join('');
      start = `<div class="actions dbgstart"><select class="hsput" data-draft="dbg_esp" aria-label="${shEsc(this._t('dbg_k_esphome'))}"><option value="">${shEsc(this._t('dbg_pick_device'))}</option>${devices}</select>${duration}
        ${this._button('dbg_source', 'mdi:bug-play-outline', this._t('dbg_start'), { disabled: !device || running.has(`esphome:${device}`), data: { kind: 'esphome', target: device } })}</div>`;
    } else if (kind === 'mqtt') {
      var topic = (this._draft.dbg_topic || '').trim();
      start = `<div class="actions dbgstart"><input class="hsput" data-draft="dbg_topic" value="${shEsc(this._draft.dbg_topic || '')}" placeholder="zigbee2mqtt/#" aria-label="${shEsc(this._t('dbg_topic'))}">${duration}
        ${this._button('dbg_source', 'mdi:bug-play-outline', this._t('dbg_start'), { disabled: !topic || running.has(`mqtt:${topic}`), data: { kind: 'mqtt', target: topic } })}</div>
        <div class="scnote">${shEsc(this._t('dbg_topic_note'))}</div>`;
    } else {
      start = `<div class="actions dbgstart"><select class="hsput" data-draft="dbg_domain" aria-label="${shEsc(this._t('dbg_integration'))}"><option value="">${shEsc(this._t('dbg_pick'))}</option>${options}</select>${duration}
        ${this._button('dbg_start', 'mdi:bug-play-outline', this._t('dbg_start'), { disabled: !pick || running.has(pick), data: { domain: pick } })}</div>`;
    }
    var row = (r) => {
      var live = !r.ended;
      var when = live
        ? this._t('dbg_until', { time: this._dbgClock(r.ends) })
        : this._t(`dbg_ended_${r.reason || 'stopped'}`, { time: this._dbgClock(r.ended) });
      var lines = this._t('dbg_lines', { n: r.lines }) + (r.dropped ? ` · ${this._t('dbg_dropped')}` : '');
      var stop = live ? this._button('dbg_stop', 'mdi:stop-circle-outline', this._t('dbg_stop'), { quiet: true, data: { domain: r.domain }, busy: this._busy[`dbg_stop:${r.domain}`] }) : '';
      var download = this._button('dbg_report', 'mdi:download', this._t('dbg_report'), { quiet: true, data: { domain: r.domain }, busy: this._busy[`dbg_report:${r.domain}`] });
      var other = r.kind && r.kind !== 'integration';
      var name = other ? r.label : this._integrationName(r.domain);
      var detail = other ? this._t(`dbg_k_${r.kind}`) : r.loggers.join(', ');
      var icon = other ? SH_DBG_KINDS[r.kind] : live ? 'mdi:bug-outline' : 'mdi:bug-check-outline';
      return `<div class="item dbgrow${live ? ' live' : ''}"><ha-icon icon="${icon}"></ha-icon>
        <div class="who grow"><div class="n">${shEsc(name)}</div><div class="s">${shEsc([when, lines].join(' · '))}</div><div class="s">${shEsc(detail)}</div></div>${stop}${download}</div>`;
    };
    var rows = [...s.running, ...s.done].map(row).join('');
    return `<ha-card class="list dbgcard"><div class="hstitle">${shEsc(this._t('dbg_title'))}</div><div class="scnote">${shEsc(this._t('dbg_note'))}</div>${seg}${start}${this._message('dbg')}${rows}</ha-card>${hasMqtt ? this._dbgRetained() : ''}`;
  },

  // Retained messages of a topic filter: previewed (read a few seconds), then cleared, asked first
  _dbgRetained() {
    var preview = this._dbgRet;
    var topic = this._draft.dbg_ret_topic || '';
    var head = `<div class="actions dbgstart"><input class="hsput" data-draft="dbg_ret_topic" value="${shEsc(topic)}" placeholder="zigbee2mqtt/#" aria-label="${shEsc(this._t('dbg_topic'))}">
      ${this._button('dbg_ret_read', 'mdi:magnify', this._t('dbg_ret_read'), { quiet: true, disabled: !topic.trim(), busy: this._busy.dbg_ret_read })}</div>`;
    var body = '';
    if (preview) {
      var list = preview.messages.slice(0, 50).map((m) => this._inRow('mdi:message-outline', `<code>${shEsc(m.topic)}</code>`, shEsc(m.payload), '')).join('');
      var more = preview.messages.length > 50 ? `<div class="scnote">${shEsc(this._t('dbg_ret_more', { n: preview.messages.length - 50 }))}</div>` : '';
      var ask = this._dbgRetAsk
        ? `<div class="note warn loask" role="alertdialog"><ha-icon icon="mdi:alert-outline"></ha-icon><span class="grow">${shEsc(this._t('dbg_ret_confirm', { n: preview.messages.length, filter: preview.filter }))}</span>${this._button('dbg_ret_clear', 'mdi:delete-outline', this._t('dbg_ret_clear', { n: preview.messages.length }), { danger: true, busy: this._busy.dbg_ret_clear })}${this._button('dbg_ret_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`
        : preview.messages.length
          ? `<div class="actions">${this._button('dbg_ret_ask', 'mdi:delete-outline', this._t('dbg_ret_clear', { n: preview.messages.length }), { quiet: true })}</div>`
          : '';
      body = `<div class="scnote">${shEsc(this._t(preview.messages.length ? 'dbg_ret_found' : 'dbg_ret_none', { n: preview.messages.length, filter: preview.filter }))}</div>${list}${more}${ask}`;
    }
    return `<ha-card class="list dbgcard"><div class="hstitle">${shEsc(this._t('dbg_ret_title'))}</div><div class="scnote">${shEsc(this._t('dbg_ret_note'))}</div>${head}${this._message('dbg_ret')}${body}</ha-card>`;
  },

  // One call with the button busy meanwhile; its error goes in the message slot given (dbg or dbg_ret)
  async _dbgWs(key, msg, slot, done) {
    this._busy[key] = true;
    this._render();
    try {
      var answer = await this._hass.callWS(msg);
      done?.(answer);
      return answer;
    } catch (err) {
      this._messages[slot] = { text: SH_DBG_ERRORS.includes(err?.code) ? this._t(`dbg_err_${err.code}`) : this._t('failed', { error: shErr(err) }), tone: 'bad' };
      return null;
    } finally {
      delete this._busy[key];
      this._render();
    }
  },

  _dbgRetCall(key, msg) {
    return this._dbgWs(key, msg, 'dbg_ret');
  },

  _dbgCall(key, msg) {
    return this._dbgWs(key, msg, 'dbg', (answer) => {
      this._in = this._in || {};
      if (msg.type !== 'system_hub/debug_report') this._in.dbg = { at: Date.now(), data: answer };
      delete this._messages.dbg;
    });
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
    if (action === 'dbg_kind') {
      this._dbgKind = button.dataset.kind;
      return this._render();
    }
    if (action === 'dbg_source') {
      var data = button.dataset;
      if (!data.target) return true;
      return this._dbgCall('dbg_start', { type: 'system_hub/debug_source_start', kind: data.kind, target: data.target, minutes: Number(this._draft.dbg_minutes || 15) });
    }
    if (action === 'dbg_ret_read') {
      var filter = (this._draft.dbg_ret_topic || '').trim();
      delete this._messages.dbg_ret;
      this._dbgRetAsk = false;
      return this._dbgRetCall('dbg_ret_read', { type: 'system_hub/mqtt_retained', topic: filter }).then((answer) => {
        this._dbgRet = answer;
        this._render();
      });
    }
    if (action === 'dbg_ret_ask' || action === 'dbg_ret_cancel') {
      this._dbgRetAsk = action === 'dbg_ret_ask';
      return this._render();
    }
    if (action === 'dbg_ret_clear') {
      var shown = this._dbgRet;
      if (!shown?.messages.length) return true;
      return this._dbgRetCall('dbg_ret_clear', { type: 'system_hub/mqtt_retained_clear', topic: shown.filter, topics: shown.messages.map((m) => m.topic) }).then((answer) => {
        if (answer) {
          // A topic the broker refused is said; the others are cleared all the same
          this._messages.dbg_ret = answer.failed?.length
            ? { tone: 'bad', text: `${this._t('dbg_ret_cleared', { n: answer.cleared.length })} ${this._t('dbg_ret_failed', { names: answer.failed.join(', ') })}` }
            : { tone: 'good', text: this._t('dbg_ret_cleared', { n: answer.cleared.length }) };
          this._dbgRet = { ...shown, messages: shown.messages.filter((m) => !answer.cleared.includes(m.topic)) };
        }
        this._dbgRetAsk = false;
        this._render();
      });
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

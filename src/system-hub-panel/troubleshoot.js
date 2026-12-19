// House → a device → Troubleshoot (4.26.0): a check of that device alone and, where its integration offers one, a
// deeper step, asked for first: a Matter ping and interview, a Z-Wave ping and re-interview, a Zigbee read and
// reconfiguration (4.38.0), otherwise a connection to its own address on the local network (4.46.0), its entities
// asked for a fresh value and, when its config entry holds it alone, the entry reloaded. Never a step on the whole
// network. system_hub/troubleshoot lists the steps and the last outcomes; system_hub/troubleshoot_run runs a step
// here; a Matter or Z-Wave step goes through the integration's own command, its outcome kept by
// system_hub/troubleshoot_record.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_TS_ICONS = {
  matter_ping: 'mdi:access-point-check',
  zwave_ping: 'mdi:access-point-check',
  zha_read: 'mdi:access-point-check',
  zha_reconfigure: 'mdi:link-variant',
  reach: 'mdi:lan-connect',
  refresh: 'mdi:refresh',
  matter_interview: 'mdi:clipboard-search-outline',
  zwave_interview: 'mdi:clipboard-search-outline',
  reload: 'mdi:reload',
};
var SH_TS_TONES = { ok: 'good', recovered: 'good', started: 'good', still_down: 'warn', no_answer: 'bad', failed: 'bad' };
var SH_TS_RESULT_ICONS = { good: 'mdi:check-circle-outline', warn: 'mdi:alert-outline', bad: 'mdi:close-circle-outline' };
// How long a Z-Wave re-interview may take to say it started
var SH_TS_WAIT = 30000;
// How long a Zigbee reconfiguration may take to bind everything (a sleepy device answers slowly); past it, what
// already answered says it started, and it goes on by itself
var SH_TS_ZHA_WAIT = 60000;

export var SH_TROUBLESHOOT_METHODS = {
  _tsKey(id) {
    return `ts:${id}`;
  },

  _tsSection(d) {
    var key = this._tsKey(d.id);
    this._inLoad(key, { type: 'system_hub/troubleshoot', device_id: d.id }, 60000, false, 'house');
    var plan = this._in?.[key]?.data;
    if (!plan || (!plan.steps.length && !plan.history.length && !plan.reload_shared)) return '';
    var running = this._busy[key];
    var buttons = plan.steps
      .map((s) => this._button('ts_run', SH_TS_ICONS[s.id] || 'mdi:stethoscope', this._t(`ts_step_${s.id}`), { quiet: s.kind === 'deep', data: { device: d.id, step: s.id }, busy: running === s.id, disabled: Boolean(running) }))
      .join('');
    var ask = this._tsAsk?.device === d.id ? this._tsAsk.step : null;
    var confirm = ask
      ? `<div class="note warn loask" role="alertdialog"><ha-icon icon="mdi:alert-outline"></ha-icon><span class="grow">${shEsc(this._t(`ts_confirm_${ask}`, { name: d.name }))}</span>${this._button('ts_go', SH_TS_ICONS[ask], this._t(`ts_step_${ask}`), { danger: true, data: { device: d.id, step: ask } })}${this._button('ts_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`
      : '';
    var shared = plan.reload_shared ? `<div class="scnote">${shEsc(this._t('ts_reload_shared', { n: plan.reload_shared }))}</div>` : '';
    var error = this._tsError?.device === d.id ? `<div class="scnote bad">${shEsc(this._tsError.text)}</div>` : '';
    var rows = plan.history
      .slice(0, 5)
      .map((h) => {
        var tone = SH_TS_TONES[h.result] || 'warn';
        return `<div class="tsrow ${tone}"><ha-icon icon="${SH_TS_RESULT_ICONS[tone]}"></ha-icon><span class="grow"><b>${shEsc(this._t(`ts_step_${h.step}`))}</b> · ${shEsc(this._tsText(h))}</span><span class="muted">${shEsc(this._ago(h.at))}</span></div>`;
      })
      .join('');
    return `<div class="hstitle">${shEsc(this._t('ts_title'))}</div><div class="scnote">${shEsc(this._t('ts_note'))}</div><div class="actions hsbar">${buttons}</div>${confirm}${shared}${error}${rows ? `<div class="tslist">${rows}</div>` : ''}`;
  },

  _tsText(h) {
    if (h.step === 'reach' && h.address) {
      var reached = h.result === 'ok' ? this._t('ts_res_reach_ok', { address: h.address, ms: h.ms ?? '?' }) : this._t('ts_res_reach_none', { address: h.address });
      return h.after ? `${reached} · ${this._t('ts_res_still_down', { n: h.after, total: h.total })}` : reached;
    }
    if (h.result === 'failed') return this._t('ts_res_failed', { error: h.error || '' });
    if (h.result === 'still_down') return this._t('ts_res_still_down', { n: h.after, total: h.total });
    if (h.result === 'recovered') return this._t('ts_res_recovered', { n: h.before });
    var text = this._t(`ts_res_${h.result}`);
    return h.result === 'ok' && h.after ? `${text} · ${this._t('ts_res_still_down', { n: h.after, total: h.total })}` : text;
  },

  // A Z-Wave re-interview answers with events: started is enough, it goes on by itself. A Zigbee reconfiguration
  // answers a bind and a reporting setup per cluster, then a last "done": waited for, the failed binds counted
  _tsSubscribe(message) {
    var zha = message.type === 'zha/devices/reconfigure';
    var seen = 0;
    var failed = [];
    return new Promise((resolve) => {
      var unsub = null;
      var over = false;
      var done = (result, error) => {
        if (over) return;
        over = true;
        clearTimeout(timer);
        if (unsub) unsub();
        resolve({ result, error });
      };
      var timer = setTimeout(() => done(seen ? 'started' : 'no_answer'), zha ? SH_TS_ZHA_WAIT : SH_TS_WAIT);
      this._hass.connection
        .subscribeMessage((ev) => {
          if (zha) {
            var data = ev?.zha_channel_msg_data || {};
            if (ev?.type === 'zha_channel_cfg_done') done(failed.length ? 'failed' : 'ok', failed.length ? this._t('ts_zha_unbound', { clusters: failed.join(', ') }) : undefined);
            else if (ev?.type) {
              seen += 1;
              if (ev.type === 'zha_channel_bind' && data.success === false) failed.push(data.cluster_name || String(data.cluster_id ?? '?'));
            }
            return;
          }
          if (ev?.event === 'interview failed') done('failed', ev.args?.errorMessage || '');
          else if (ev?.event === 'interview completed') done('ok');
          else if (ev?.event === 'interview started' || ev?.event === 'interview stage completed') done('started');
        }, message)
        .then((u) => {
          unsub = u;
          if (over) u();
        })
        .catch((err) => done('failed', shErr(err)));
    });
  },

  // A read of the device's Basic cluster, on the endpoint that has it: ZHA asks the device itself, not its cache
  async _tsZhaRead(ieee) {
    var clusters = await this._hass.callWS({ type: 'zha/devices/clusters', ieee });
    var basic = (clusters || []).find((c) => c.id === 0 && c.type === 'in');
    if (!basic) return { result: 'failed', error: this._t('ts_zha_no_basic') };
    var value = await this._hass.callWS({ type: 'zha/devices/clusters/attributes/value', ieee, endpoint_id: basic.endpoint_id, cluster_id: 0, cluster_type: 'in', attribute: 0 });
    return { result: value == null || value === 'None' ? 'no_answer' : 'ok' };
  },

  async _tsIntegration(step) {
    if (step.subscribe) return this._tsSubscribe(step.subscribe);
    if (step.zha) {
      try {
        return await this._tsZhaRead(step.zha.ieee);
      } catch (err) {
        return { result: 'failed', error: shErr(err) };
      }
    }
    try {
      var answer = await this._hass.callWS(step.ws);
      if (step.id === 'matter_ping') return { result: answer && Object.values(answer).some(Boolean) ? 'ok' : 'no_answer' };
      return { result: 'ok' };
    } catch (err) {
      return { result: 'failed', error: shErr(err) };
    }
  },

  async _tsRun(device, id) {
    var key = this._tsKey(device);
    var step = this._in?.[key]?.data?.steps.find((s) => s.id === id);
    if (!step || this._busy[key]) return;
    this._tsAsk = null;
    this._tsError = null;
    this._busy[key] = id;
    this._render();
    try {
      if (step.ws || step.subscribe || step.zha) {
        var outcome = await this._tsIntegration(step);
        await this._hass.callWS({ type: 'system_hub/troubleshoot_record', device_id: device, step: id, result: outcome.result, ...(outcome.error ? { error: outcome.error } : {}) });
      } else {
        await this._hass.callWS({ type: 'system_hub/troubleshoot_run', device_id: device, step: id });
      }
    } catch (err) {
      this._tsError = { device, text: this._t('failed', { error: shErr(err) }) };
    }
    delete this._busy[key];
    await this._inLoad(key, { type: 'system_hub/troubleshoot', device_id: device }, 0, true, 'house');
    this._render();
  },

  _tsClick(button, action) {
    var data = button.dataset;
    if (action === 'ts_run') {
      var step = this._in?.[this._tsKey(data.device)]?.data?.steps.find((s) => s.id === data.step);
      if (step?.kind === 'deep') {
        this._tsAsk = { device: data.device, step: data.step };
        return this._render();
      }
      return this._tsRun(data.device, data.step);
    }
    if (action === 'ts_go') return this._tsRun(data.device, data.step);
    if (action === 'ts_cancel') {
      this._tsAsk = null;
      return this._render();
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_TROUBLESHOOT_METHODS);

SystemHubPanel.STYLE += `
    .tslist { display:flex; flex-direction:column; gap:4px; margin:2px 0 8px; }
    .tsrow { display:flex; align-items:center; gap:8px; font-size:13px; padding:6px 10px; border-radius:10px; background:var(--secondary-background-color); }
    .tsrow ha-icon { --mdc-icon-size:18px; flex:none; }
    .tsrow.good ha-icon { color:var(--success-color, #43a047); }
    .tsrow.warn ha-icon { color:var(--warning-color, #ffa600); }
    .tsrow.bad ha-icon { color:var(--error-color, #db4437); }
    .scnote.bad { color:var(--error-color, #db4437); }
`;

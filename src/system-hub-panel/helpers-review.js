// Cleanup → Helpers (5.0.0): the helpers and groups set up in the UI that can't work as meant, from
// system_hub/helpers_review — a source gone, members gone, a statistics window shorter than its source's updates, a
// threshold with no margin, an empty schedule — the most serious first. A row opened shows its chain of sources down
// to the real entity; a source gone is replaced after a check of the new one (system_hub/helpers_preview: unit, state
// class) and a group's gone members removed after a preview of the members kept, both through the helper's own options.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_HR_ICONS = { source: 'mdi:link-variant-off', members: 'mdi:account-group-outline', window: 'mdi:timer-sand', margin: 'mdi:swap-vertical', empty: 'mdi:calendar-blank-outline' };

export var SH_HELPERS_METHODS = {
  _hrvView() {
    this._inLoad('hrv', { type: 'system_hub/helpers_review' }, 300000, false, 'orphans');
    var hr = this._in?.hrv;
    var head = this._rfViews('helpers');
    if (!hr?.data) {
      var note = hr?.error ? shEsc(this._t('failed', { error: hr.error })) : this._spinner(this._t('loading'));
      return `${head}<ha-card class="note">${note}</ha-card>`;
    }
    var items = hr.data.items || [];
    var bad = items.filter((i) => i.level === 'bad').length;
    var tiles = `<div class="tiles">${this._tile('mdi:alert-circle-outline', `<b>${bad}</b>`, this._t('hr_bad_n'), bad ? 'bad' : 'good')}${this._tile('mdi:help-circle-outline', `<b>${items.length - bad}</b>`, this._t('hr_warn_n'), '')}</div>`;
    var actions = `<div class="actions">${head}<span class="grow"></span>${this._button('hr_scan', 'mdi:magnify-scan', this._t('rf_scan'), { quiet: true, busy: hr.busy })}</div>`;
    var rows = items.map((i) => this._hrvRow(i)).join('') || this._inRow('mdi:check-circle-outline', '', shEsc(this._t('hr_none')), 'good');
    return `${tiles}${actions}${this._message('hrv')}${this._scList('mdi:tools', this._t('hr_title'), String(items.length), rows, shEsc(this._t('hr_note')))}`;
  },

  _hrvKey(i) {
    return i.entry_id || i.entity_id;
  },

  _hrvSub(i) {
    var d = i.detail || {};
    if (i.kind === 'source') return this._t('hr_d_source', { source: d.source });
    if (i.kind === 'members') return this._t('hr_d_members', { n: d.gone.length, total: d.count, names: d.gone.join(', ') });
    if (i.kind === 'window') return this._t('hr_d_window', { window: Math.round(d.window / 60), when: this._rel(d.since) });
    if (i.kind === 'margin') return this._t('hr_d_margin');
    return this._t('hr_d_empty');
  },

  _hrvRow(i) {
    var key = this._hrvKey(i);
    var open = this._hrvOpen === key;
    var tone = i.level === 'bad' ? 'bad' : i.level === 'warn' ? 'warn' : '';
    var end = `${this._inPill(this._t(`hr_k_${i.kind}`), tone || 'info')}<button class="icon-btn" data-action="hr_open" data-key="${shEsc(key)}" aria-expanded="${open}" aria-label="${shEsc(this._t('hr_chain'))} · ${shEsc(i.title)}"><ha-icon icon="mdi:chevron-${open ? 'up' : 'down'}"></ha-icon></button>`;
    return this._inRow(SH_HR_ICONS[i.kind] || 'mdi:tools', shEsc(i.title), shEsc(this._hrvSub(i)), tone, end) + (open ? this._hrvDetail(i) : '');
  },

  // Opened: the chain of sources, then what can be done here
  _hrvDetail(i) {
    var links = (i.chain || []).map((l, n) => this._inRow(n ? 'mdi:arrow-down-right' : 'mdi:tools', `<code>${shEsc(l.entity_id)}</code>`, shEsc([l.kind, l.exists ? [l.state, l.unit].filter(Boolean).join(' ') : this._t('hr_gone')].filter(Boolean).join(' · ')), l.exists ? '' : 'bad', this._inPill(this._t(l.exists ? 'hr_ok' : 'hr_gone'), l.exists ? 'good' : 'bad'))).join('');
    var act = '';
    if (i.kind === 'source') {
      var pick = this._draft.hr_new || '';
      var check = this._hrvCheck?.key === this._hrvKey(i) ? this._hrvCheck.data : null;
      var checks = check ? check.checks.map((c) => this._inRow(c.ok ? 'mdi:check' : 'mdi:close', shEsc(this._t(`hr_c_${c.what}`)), shEsc([c.have || '—', c.want ? `(${c.want})` : ''].join(' ')), c.ok ? '' : 'bad')).join('') : '';
      act = `<div class="actions"><input class="hsput grow" data-draft="hr_new" value="${shEsc(pick)}" placeholder="sensor.…" aria-label="${shEsc(this._t('hr_new'))}">
        ${this._button('hr_check', 'mdi:check-decagram-outline', this._t('hr_check'), { quiet: true, disabled: !pick.trim(), data: { key: this._hrvKey(i) }, busy: this._busy.hr_check })}
        ${check?.fits ? this._button('hr_replace', 'mdi:swap-horizontal', this._t('hr_replace'), { primary: true, data: { key: this._hrvKey(i) }, busy: this._busy.hr_replace }) : ''}</div>${checks}${check && !check.fits ? `<div class="scnote">${shEsc(this._t('hr_not_fit'))}</div>` : ''}`;
    } else if (i.kind === 'members') {
      act = `<div class="scnote">${shEsc(this._t('hr_drop_preview', { kept: i.detail.count - i.detail.gone.length, names: i.detail.gone.join(', ') }))}</div><div class="actions">${this._button('hr_drop', 'mdi:account-remove-outline', this._t('hr_drop'), { danger: true, data: { key: this._hrvKey(i) }, busy: this._busy.hr_drop })}</div>`;
    } else {
      act = `<div class="actions">${this._inLink('/config/helpers', 'mdi:open-in-new', this._t('uu_open'))}</div>`;
    }
    return `<div class="uuwhere"><b>${shEsc(this._t('hr_chain'))}</b>${links}${act}</div>`;
  },

  async _hrvCall(busy, msg) {
    this._busy[busy] = true;
    this._render();
    try {
      return await this._hass.callWS(msg);
    } catch (err) {
      this._messages.hrv = { tone: 'bad', text: this._t(`hr_err_${err?.code}`) !== `hr_err_${err?.code}` ? this._t(`hr_err_${err.code}`) : this._t('failed', { error: shErr(err) }) };
      return null;
    } finally {
      delete this._busy[busy];
      this._render();
    }
  },

  async _hrvClick(button, action) {
    var data = button.dataset;
    var item = (this._in?.hrv?.data?.items || []).find((i) => this._hrvKey(i) === data.key);
    if (action === 'hr_open') {
      this._hrvOpen = this._hrvOpen === data.key ? null : data.key;
      this._hrvCheck = null;
      return this._render();
    }
    if (action === 'hr_scan') return this._inLoad('hrv', { type: 'system_hub/helpers_review' }, 0, true, 'orphans');
    if (!item) return false;
    if (action === 'hr_check') {
      var check = await this._hrvCall('hr_check', { type: 'system_hub/helpers_preview', entry_id: item.entry_id, source: this._draft.hr_new.trim() });
      if (check) this._hrvCheck = { key: data.key, data: check };
      return this._render();
    }
    var answer = null;
    if (action === 'hr_replace') answer = await this._hrvCall('hr_replace', { type: 'system_hub/helpers_replace', entry_id: item.entry_id, old: item.detail.source, new: this._draft.hr_new.trim() });
    else if (action === 'hr_drop') answer = await this._hrvCall('hr_drop', { type: 'system_hub/helpers_drop', entry_id: item.entry_id, gone: item.detail.gone });
    else return false;
    if (answer) {
      this._in.hrv = { ...this._in.hrv, data: answer, at: Date.now() };
      // Saved but not reloaded: said, with where to reload it
      this._messages.hrv = answer.reload_failed ? { tone: 'bad', text: this._t('hr_reload_failed', { name: item.title }) } : { tone: 'good', text: this._t('hr_done', { name: item.title }) };
      this._hrvOpen = null;
      this._hrvCheck = null;
    }
    return this._render();
  },
};

Object.assign(SystemHubPanel.prototype, SH_HELPERS_METHODS);

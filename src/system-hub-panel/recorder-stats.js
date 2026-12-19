// Database → Statistics (4.42.0): the space each statistic of the recorder takes (system_hub/statistics_all, the
// heaviest first) with what Home Assistant's own check says of it (recorder/validate_statistics): a unit changed, a
// state class gone. A statistic whose unit changed opens the correction assistant, step by step: the range (its whole
// history: Home Assistant converts all of it), the preview (rows rewritten, factor), the export (its hourly values as
// a CSV, required before applying) and the apply, through the recorder's own commands — the values converted
// (recorder/change_statistics_unit) when the units convert, else only the unit renamed
// (recorder/update_statistics_metadata). A statistic the Energy settings name, or that another source imported, is
// never changed here.
import { shBytes, shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_RS_STEPS = ['range', 'preview', 'export', 'apply'];

export var SH_RECORDER_STATS_METHODS = {
  async _rsLoad(force) {
    if (!this._hass?.callWS || (!force && (this._rs?.data || this._rs?.busy))) return;
    this._rs = { ...(this._rs || {}), busy: true };
    try {
      var [all, issues] = await Promise.all([this._hass.callWS({ type: 'system_hub/statistics_all' }), this._hass.callWS({ type: 'recorder/validate_statistics' }).catch(() => ({}))]);
      this._rs = { data: { ...all, issues: issues || {} }, error: null };
    } catch (err) {
      this._rs = { error: shErr(err) };
    }
    if (this._tab === 'database') this._render();
  },

  _rsIssue(d, id) {
    return (d.issues?.[id] || []).find((i) => i.type === 'units_changed') || null;
  },

  _rsView() {
    this._rsLoad();
    var rs = this._rs;
    var head = this._dbViews('stats');
    if (!rs?.data) {
      var note = rs?.error ? shEsc(this._t('failed', { error: rs.error })) : this._spinner(this._t('loading'));
      return `${head}<ha-card class="note">${note}</ha-card>`;
    }
    var d = rs.data;
    var lang = this._hass?.language;
    var changed = Object.values(d.issues || {}).filter((list) => list.some((i) => i.type === 'units_changed')).length;
    var tiles = [
      this._tile('mdi:database-outline', d.size == null ? '—' : shEsc(shBytes(d.size)), this._t('rs_size'), ''),
      this._tile('mdi:chart-box-outline', `<b>${(d.count || 0).toLocaleString(lang)}</b>`, this._t('rs_count'), ''),
      this._tile('mdi:link-variant-off', `<b>${d.orphaned || 0}</b>`, this._t('rs_orphaned'), d.orphaned ? 'warn' : 'good'),
      this._tile('mdi:swap-horizontal', `<b>${changed}</b>`, this._t('rs_units'), changed ? 'warn' : 'good'),
    ];
    var actions = `<div class="actions">${head}<span class="grow"></span>${this._button('rs_refresh', 'mdi:refresh', this._t('refresh'), { quiet: true, busy: rs.busy })}</div>`;
    var total = d.size || d.statistics.reduce((sum, s) => sum + s.rows + s.short_rows, 0) || 1;
    var rows = d.statistics
      .slice(0, 50)
      .map((s) => {
        var issue = this._rsIssue(d, s.statistic_id);
        var share = Math.round((((s.size ?? s.rows + s.short_rows) || 0) / total) * 100);
        var sub = [s.size == null ? null : shBytes(s.size), this._t('rs_rows', { long: s.rows.toLocaleString(lang), short: s.short_rows.toLocaleString(lang) }), s.unit || null].filter(Boolean);
        var pills = [];
        if (s.energy) pills.push(this._inPill(this._t('rs_protected'), 'info'));
        if (s.reason) pills.push(this._inPill(this._t(`os_${s.reason}`), 'warn'));
        if (issue) {
          sub.push(this._t('rs_changed', { from: issue.data?.metadata_unit || '—', to: issue.data?.state_unit || '—' }));
          pills.push(this._inPill(this._t('rs_unit_pill'), 'warn'));
          if (!s.energy) pills.push(this._button('rs_open', 'mdi:wrench-outline', this._t('rs_preview'), { quiet: true, data: { id: s.statistic_id } }));
        }
        pills.push(`<span class="dbcount"><b>${share} %</b></span>`);
        var open = this._rsFix?.id === s.statistic_id;
        return this._inRow('mdi:chart-box-outline', `<code>${shEsc(s.statistic_id)}</code>`, shEsc(sub.join(' · ')), issue ? 'warn' : '', pills.join('')) + (open ? this._rsWizard(s, issue) : '');
      })
      .join('');
    var list = this._scList('mdi:chart-box-outline', this._t('rs_heaviest'), String(Math.min(50, d.statistics.length)), rows || this._inRow('mdi:check-circle-outline', '', shEsc(this._t('rs_none'))), shEsc(this._t('rs_note')));
    return `<div class="tiles">${tiles.join('')}</div>${actions}${this._message('rs')}${list}`;
  },

  // The correction assistant of a statistic whose unit changed: range, preview, export, apply
  _rsWizard(s, issue) {
    var fix = this._rsFix;
    var lang = this._hass?.language;
    var from = issue?.data?.metadata_unit || '';
    var to = issue?.data?.state_unit || '';
    var convert = (issue?.data?.supported_unit || '') === from;
    var step = fix.step;
    var tabs = SH_RS_STEPS.map((k, i) => `<button class="hsseg${k === step ? ' on' : ''}" data-action="rs_step" data-step="${k}" aria-pressed="${k === step}"${k === 'apply' && !fix.exported ? ' disabled' : ''}>${i + 1} · ${shEsc(this._t(`rs_s_${k}`))}</button>`).join('');
    var date = (ts) => (ts ? new Date(ts * 1000).toLocaleDateString(lang, { day: 'numeric', month: 'short', year: 'numeric' }) : '—');
    var body = '';
    if (step === 'range') body = this._inRow('mdi:calendar-range', shEsc(this._t('rs_range')), shEsc(this._t('rs_range_text', { from: date(s.first), to: date(s.last) })), '', this._inPill(this._t('rs_whole'), ''));
    if (step === 'preview') {
      var what = convert ? this._t('rs_convert', { from, to, long: s.rows.toLocaleString(lang), short: s.short_rows.toLocaleString(lang) }) : this._t('rs_rename', { from, to });
      body = this._inRow('mdi:swap-horizontal', shEsc(this._t('rs_effect')), shEsc(what), convert ? 'warn' : 'bad', this._inPill(this._t(convert ? 'rs_rewritten' : 'rs_not_converted'), convert ? 'warn' : 'bad'));
      body += this._inRow('mdi:shield-outline', shEsc(this._t('rs_protected_title')), shEsc(this._t('rs_protected_text')), 'info');
    }
    if (step === 'export') body = this._inRow('mdi:download', shEsc(this._t('rs_export')), shEsc(this._t(fix.exported ? 'rs_exported' : 'rs_export_text')), fix.exported ? 'good' : '', this._button('rs_csv', 'mdi:download', this._t('rs_csv'), { quiet: true, busy: this._busy.rs_csv }));
    if (step === 'apply') {
      body = this._inRow('mdi:alert-outline', shEsc(this._t('rs_apply_title')), shEsc(this._t(convert ? 'rs_apply_convert' : 'rs_apply_rename', { from, to })), 'warn', this._button('rs_apply', 'mdi:check', this._t('rs_apply'), { danger: true, busy: this._busy.rs_apply }));
    }
    var nav = `<div class="actions"><span class="grow"></span>${this._button('rs_close', 'mdi:close', this._t('cancel'), { quiet: true })}${step !== 'apply' ? this._button('rs_next', 'mdi:arrow-right', this._t('rs_next'), { quiet: true, disabled: step === 'export' && !fix.exported }) : ''}</div>`;
    return `<div class="rswizard"><div class="actions"><div class="hssegs" role="group">${tabs}</div></div>${body}${nav}</div>`;
  },

  async _rsCsv() {
    var id = this._rsFix?.id;
    if (!id) return;
    this._busy.rs_csv = true;
    this._render();
    try {
      var answer = await this._hass.callWS({ type: 'recorder/statistics_during_period', start_time: new Date(0).toISOString(), statistic_ids: [id], period: 'hour', types: ['mean', 'min', 'max', 'sum', 'state'] });
      var rows = answer?.[id] || [];
      var cols = ['start', 'mean', 'min', 'max', 'sum', 'state'];
      var lines = [cols.join(','), ...rows.map((r) => cols.map((c) => (c === 'start' ? new Date(r.start).toISOString() : (r[c] ?? ''))).join(','))];
      var link = document.createElement('a');
      link.href = URL.createObjectURL(new Blob([`${lines.join('\n')}\n`], { type: 'text/csv' }));
      link.download = `${id.replace(/[^\w.-]/g, '_')}.csv`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      this._rsFix = { ...this._rsFix, exported: true };
    } catch (err) {
      this._messages.rs = { tone: 'bad', text: this._t('failed', { error: shErr(err) }) };
    }
    delete this._busy.rs_csv;
    this._render();
  },

  // Applied through the recorder, after the statistic and its issue are read again: still changed, still not
  // protected
  async _rsApply() {
    var id = this._rsFix?.id;
    if (!id || !this._rsFix.exported) return;
    this._busy.rs_apply = true;
    this._render();
    try {
      await this._rsLoad(true);
      var d = this._rs?.data;
      var s = d?.statistics.find((x) => x.statistic_id === id);
      var issue = d && this._rsIssue(d, id);
      if (!s || !issue || s.energy) throw new Error(this._t('rs_changed_meanwhile'));
      var from = issue.data?.metadata_unit;
      var to = issue.data?.state_unit;
      if (issue.data?.supported_unit === from) await this._hass.callWS({ type: 'recorder/change_statistics_unit', statistic_id: id, old_unit_of_measurement: from, new_unit_of_measurement: to });
      else await this._hass.callWS({ type: 'recorder/update_statistics_metadata', statistic_id: id, unit_of_measurement: to });
      await this._hass.callWS({ type: 'recorder/update_statistics_issues' }).catch(() => null);
      this._messages.rs = { tone: 'good', text: this._t('rs_done', { id }) };
      this._rsFix = null;
      await this._rsLoad(true);
    } catch (err) {
      this._messages.rs = { tone: 'bad', text: this._t('failed', { error: shErr(err) }) };
    }
    delete this._busy.rs_apply;
    this._render();
  },

  _rsClick(button, action) {
    var data = button.dataset;
    if (action === 'rs_refresh') return this._rsLoad(true);
    if (action === 'rs_open') {
      this._rsFix = this._rsFix?.id === data.id ? null : { id: data.id, step: 'range', exported: false };
      return this._render();
    }
    if (action === 'rs_close') {
      this._rsFix = null;
      return this._render();
    }
    if (action === 'rs_step') {
      if (data.step === 'apply' && !this._rsFix?.exported) return true;
      this._rsFix = { ...this._rsFix, step: data.step };
      return this._render();
    }
    if (action === 'rs_next') {
      var next = SH_RS_STEPS[SH_RS_STEPS.indexOf(this._rsFix?.step) + 1];
      if (!next || (next === 'apply' && !this._rsFix.exported)) return true;
      this._rsFix = { ...this._rsFix, step: next };
      return this._render();
    }
    if (action === 'rs_csv') return this._rsCsv();
    if (action === 'rs_apply') return this._rsApply();
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_RECORDER_STATS_METHODS);

SystemHubPanel.STYLE += `
    .rswizard { margin:0 0 8px 24px; padding:8px 10px; border-radius:12px; border:1px solid var(--divider-color, #e0e0e0); display:flex; flex-direction:column; gap:6px; }
`;

// Cleanup → Dashboards (5.0.0), from system_hub/dashboards_review: each dashboard resource with the cards that use
// it (an unused card resource removed after asking, system_hub/dashboards_resource_remove checking it again), the
// /local/ pictures and icons whose file is gone, the data files of www/ that anyone can read at /local/, and the
// restore points of the repairs (Broken references → Fix keeps a copy; Restore is system_hub/repair_undo). The cards
// themselves are repaired, one by one with a preview, from Broken references.
import { shBytes, shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

export var SH_DASHBOARDS_METHODS = {
  _dbrView() {
    this._inLoad('dbr', { type: 'system_hub/dashboards_review' }, 300000, false, 'orphans');
    var dr = this._in?.dbr;
    var head = this._rfViews('dashboards');
    if (!dr?.data) {
      var note = dr?.error ? shEsc(this._t('failed', { error: dr.error })) : this._spinner(this._t('loading'));
      return `${head}<ha-card class="note">${note}</ha-card>`;
    }
    var d = dr.data;
    var unused = d.resources.filter((r) => r.verdict === 'unused').length;
    var tiles = `<div class="tiles">${this._tile('mdi:package-variant', `<b>${unused}</b>`, this._t('dr_unused_n'), unused ? 'warn' : 'good')}${this._tile('mdi:image-broken-variant', `<b>${d.missing.length}</b>`, this._t('dr_missing_n'), d.missing.length ? 'bad' : 'good')}${this._tile('mdi:earth', `<b>${d.public.length}</b>`, this._t('dr_public_n'), d.public.length ? 'warn' : 'good')}</div>`;
    var actions = `<div class="actions">${head}<span class="grow"></span><button class="act quiet" data-action="rf_view" data-view="refs"><ha-icon icon="mdi:wrench-outline"></ha-icon>${shEsc(this._t('dr_repair_cards'))}</button>${this._button('dr_scan', 'mdi:magnify-scan', this._t('rf_scan'), { quiet: true, busy: dr.busy })}</div>`;
    var ask = this._dbrAsk;
    var res = d.resources
      .map((r) => {
        var where = r.uses.map((u) => `${u.dashboard} (${u.cards})`).join(' · ');
        var sub = r.uses.length ? this._t('dr_used', { n: r.cards, where }) : this._t(r.verdict === 'unused' ? 'dr_unused' : 'dr_review');
        var tone = r.verdict === 'unused' ? 'warn' : r.verdict === 'review' ? 'info' : '';
        var end = this._inPill(this._t(`dr_v_${r.verdict}`), r.verdict === 'used' ? 'good' : tone) + (r.removable ? this._button('dr_ask', 'mdi:delete-outline', this._t('iv_remove'), { quiet: true, data: { id: r.id } }) : '');
        var row = this._inRow('mdi:package-variant', `<code>${shEsc(r.url)}</code>`, shEsc(sub), tone, end);
        return ask === r.id ? row + `<div class="note warn loask" role="alertdialog"><ha-icon icon="mdi:alert-outline"></ha-icon><span class="grow">${shEsc(this._t('dr_confirm', { url: r.url }))}</span>${this._button('dr_remove', 'mdi:delete-outline', this._t('iv_remove_go'), { danger: true, data: { id: r.id }, busy: this._busy.dr_remove })}${this._button('dr_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>` : row;
      })
      .join('');
    var cards = [this._scList('mdi:package-variant', this._t('dr_resources'), String(d.resources.length), res || this._inRow('mdi:check-circle-outline', '', shEsc(this._t('dr_no_resource')), 'good'), shEsc(this._t('dr_resources_note')))];
    if (d.missing.length) cards.push(this._scList('mdi:image-broken-variant', this._t('dr_missing'), String(d.missing.length), d.missing.map((m) => this._inRow('mdi:image-broken-variant', `<code>${shEsc(m.url)}</code>`, shEsc(this._t('dr_missing_in', { dashboard: m.dashboard })), 'bad', this._inLink(m.path, 'mdi:open-in-new', this._t('uu_open')))).join('')));
    var pub = d.public.map((f) => this._inRow('mdi:file-alert-outline', `<code>www/${shEsc(f.path)}</code>`, shEsc(`${shBytes(f.size)} · ${f.url}`), 'warn', this._inPill(this._t('dr_v_public'), 'warn'))).join('');
    cards.push(this._scList('mdi:earth', this._t('dr_public'), String(d.public.length), pub || this._inRow('mdi:check-circle-outline', '', shEsc(this._t('dr_no_public')), 'good'), shEsc(this._t(d.public_complete ? 'dr_public_note' : 'dr_public_partial'))));
    var points = d.restore_points.map((p) => this._inRow('mdi:history', shEsc(p.items.map((i) => i.name).join(', ')), shEsc(this._t('dr_point', { when: this._rel(new Date(p.at * 1000).toISOString()), old: p.old, new: p.new ?? '—' })), '', this._button('dr_restore', 'mdi:restore', this._t('dr_restore'), { quiet: true, data: { id: p.id }, busy: this._busy[`dr_restore:${p.id}`] }))).join('');
    cards.push(this._scList('mdi:history', this._t('dr_points'), String(d.restore_points.length), points || this._inRow('mdi:information-outline', '', shEsc(this._t('dr_no_point'))), shEsc(this._t('dr_points_note'))));
    return `${tiles}${actions}${this._message('dbr')}${cards.join('')}`;
  },

  async _dbrClick(button, action) {
    var data = button.dataset;
    if (action === 'dr_scan') return this._inLoad('dbr', { type: 'system_hub/dashboards_review' }, 0, true, 'orphans');
    if (action === 'dr_ask' || action === 'dr_cancel') {
      this._dbrAsk = action === 'dr_ask' ? data.id : null;
      return this._render();
    }
    var busy = action === 'dr_remove' ? 'dr_remove' : `dr_restore:${data.id}`;
    if (action !== 'dr_remove' && action !== 'dr_restore') return false;
    this._busy[busy] = true;
    this._dbrAsk = null;
    this._render();
    try {
      if (action === 'dr_remove') {
        this._in.dbr = { ...this._in.dbr, data: await this._hass.callWS({ type: 'system_hub/dashboards_resource_remove', resource_id: data.id }), at: Date.now() };
        this._messages.dbr = { tone: 'good', text: this._t('dr_removed') };
      } else {
        var result = await this._hass.callWS({ type: 'system_hub/repair_undo', repair: data.id });
        this._messages.dbr = result.changed?.length ? { tone: 'warn', text: this._t('fx_undo_changed', { names: result.changed.map((r) => r.name).join(', ') }) } : { tone: 'good', text: this._t('fx_undone') };
        await this._inLoad('dbr', { type: 'system_hub/dashboards_review' }, 0, true, 'orphans');
      }
    } catch (err) {
      this._messages.dbr = { tone: 'bad', text: err?.code === 'in_use' ? this._t('dr_err_in_use') : this._t('failed', { error: shErr(err) }) };
    }
    delete this._busy[busy];
    return this._render();
  },
};

Object.assign(SystemHubPanel.prototype, SH_DASHBOARDS_METHODS);

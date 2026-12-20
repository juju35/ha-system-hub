// Cleanup → Inventory (5.0.0): what the inventory holds for nothing, from system_hub/inventory. On top, the usages of
// the labels, blueprints and integrations, the empty ones first (a row filters the list); then one list, unused first:
// empty floors and areas, labels on nothing, customizations of an entity gone, unused blueprints, integrations without
// a device or an entity, areas without sensor. Each row says where its id was looked for; "Remove…" only for an
// unused floor, area or label (system_hub/inventory_remove checks it again) or blueprint (Home Assistant's own
// blueprint/delete, which refuses one in use, after a copy kept by system_hub/blueprint_keep that Updates → Before
// updating can restore), confirmed first. Nothing else is changed here.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_IV_ICONS = {
  floor: 'mdi:home-floor-1',
  area: 'mdi:texture-box',
  label: 'mdi:label-outline',
  customize: 'mdi:pencil-ruler',
  blueprint: 'mdi:floor-plan',
  integration: 'mdi:puzzle-outline',
  sensors: 'mdi:thermometer-off',
};
var SH_IV_KINDS = ['floor', 'area', 'label', 'customize', 'blueprint', 'integration', 'sensors'];
var SH_IV_TONES = { unused: 'warn', review: 'info', obsolete: 'bad', info: '' };
var SH_IV_REMOVABLE = ['floor', 'area', 'label', 'blueprint'];

export var SH_INVENTORY_METHODS = {
  _ivView() {
    this._inLoad('iv', { type: 'system_hub/inventory' }, 300000, false, 'orphans');
    var iv = this._in?.iv;
    var head = this._rfViews('inventory');
    if (!iv?.data) {
      var note = iv?.error ? shEsc(this._t('failed', { error: iv.error })) : this._spinner(this._t('loading'));
      return `${head}<ha-card class="note">${note}</ha-card>`;
    }
    var d = iv.data;
    var t = d.totals || {};
    var tiles = [
      this._tile('mdi:delete-sweep-outline', `<b>${t.unused || 0}</b>`, this._t('iv_unused_n'), t.unused ? 'warn' : 'good'),
      this._tile('mdi:help-circle-outline', `<b>${t.review || 0}</b>`, this._t('iv_review_n'), ''),
      this._tile('mdi:alert-circle-outline', `<b>${t.obsolete || 0}</b>`, this._t('iv_obsolete_n'), t.obsolete ? 'bad' : 'good'),
    ];
    var actions = `<div class="actions">${head}<span class="grow"></span><span class="scnote">${shEsc(this._t('sc_scanned', { when: this._scWhen(d.checked) }))}</span>
      ${this._button('iv_scan', 'mdi:magnify-scan', this._t('rf_scan'), { quiet: true, busy: iv.busy })}</div>`;
    var present = SH_IV_KINDS.filter((k) => d.items.some((i) => i.kind === k));
    var kind = present.includes(this._ivKind) ? this._ivKind : '';
    var chip = (k, label) => `<button class="hsseg${k === kind ? ' on' : ''}" data-action="iv_kind" data-kind="${k}" aria-pressed="${k === kind}">${shEsc(label)}</button>`;
    var filter = present.length > 1 ? `<div class="actions"><div class="hssegs" role="group">${chip('', this._t('uu_all'))}${present.map((k) => chip(k, this._t(`iv_k_${k}`))).join('')}</div></div>` : '';
    var shown = d.items.filter((i) => !kind || i.kind === kind);
    var rows = shown.map((i) => this._ivRow(i, d)).join('');
    if (!d.items.length) rows = this._inRow('mdi:check-circle-outline', '', shEsc(this._t('iv_none')), 'good');
    var footer = d.incomplete?.length ? this._t('iv_incomplete', { kinds: d.incomplete.map((k) => this._t(`iv_src_${k}`)).join(', ') }) : this._t('iv_note');
    var list = this._scList('mdi:clipboard-search-outline', this._t('iv_title'), String(shown.length), filter + rows, shEsc(footer));
    return `<div class="tiles">${tiles.join('')}</div>${actions}${this._message('iv')}${this._ivUsages(d)}${list}`;
  },

  // The usages of the labels, blueprints and integrations, the empty ones first; a row filters the list on its kind
  _ivUsages(d) {
    var rows = ['label', 'blueprint', 'integration']
      .map((k) => {
        var all = d.usages?.[k] || [];
        if (!all.length) return '';
        var empty = all.filter((u) => !u.uses).length;
        var list = all.slice(0, 4).map((u) => `${u.name} ${u.uses}`).join(' · ') + (all.length > 4 ? ` · ${this._t('iv_more', { n: all.length - 4 })}` : '');
        var pill = empty ? this._inPill(this._t('iv_empty_n', { n: empty }), 'warn') : this._inPill(this._t('iv_all_used'), 'good');
        var open = `<button class="icon-btn" data-action="iv_kind" data-kind="${k}" aria-label="${shEsc(this._t('iv_show', { what: this._t(`iv_u_${k}`) }))}"><ha-icon icon="mdi:filter-variant"></ha-icon></button>`;
        return this._inRow(SH_IV_ICONS[k], shEsc(this._t(`iv_u_${k}`)), shEsc(list), '', pill + open);
      })
      .join('');
    return rows ? this._scList('mdi:chart-bar', this._t('iv_usages'), '', rows, shEsc(this._t('iv_usages_note'))) : '';
  },

  _ivSub(i, d) {
    if (i.kind === 'sensors') return this._t('iv_d_sensors', { n: i.detail.devices, what: i.detail.missing.map((s) => this._t(`iv_sense_${s}`)).join(', ') });
    if (i.kind === 'customize') return i.refs.length ? this._t('iv_d_customize_in', { files: i.refs.join(', ') }) : this._t('iv_d_customize');
    if (i.kind === 'integration') return i.detail.actions ? this._t('iv_d_integration_actions') : this._t('iv_d_integration');
    if (i.refs.length) return this._t('iv_d_named', { files: i.refs.slice(0, 3).join(', ') + (i.refs.length > 3 ? ` · ${this._t('iv_more', { n: i.refs.length - 3 })}` : '') });
    if (i.verdict === 'unused') return this._t('iv_d_searched', { yaml: d.counts?.yaml || 0, dashboards: d.counts?.dashboard || 0 });
    return this._t('iv_d_incomplete');
  },

  _ivRow(i, d) {
    var key = `${i.kind}:${i.id}`;
    var tone = SH_IV_TONES[i.verdict];
    var name = i.kind === 'customize' ? `<code>${shEsc(i.name)}</code>` : shEsc(i.name);
    var title = `${shEsc(this._t(`iv_k_${i.kind}`))} · ${name}`;
    var end = this._inPill(this._t(`iv_v_${i.verdict}`), tone);
    if (i.verdict === 'unused' && SH_IV_REMOVABLE.includes(i.kind)) {
      end += this._button('iv_ask', 'mdi:delete-outline', this._t('iv_remove'), { quiet: true, data: { key }, busy: this._busy[`iv:${key}`] });
    } else if (i.kind === 'integration') {
      end += this._inLink(`/config/integrations/integration/${encodeURIComponent(i.detail.domain)}`, 'mdi:open-in-new', this._t('uu_open'));
    } else if (i.kind === 'blueprint') {
      end += this._inLink(`/config/blueprint/dashboard`, 'mdi:open-in-new', this._t('uu_open'));
    }
    var row = this._inRow(SH_IV_ICONS[i.kind], title, shEsc(this._ivSub(i, d)), tone, end);
    if (this._ivAsk !== key) return row;
    var ask = `<div class="note warn loask" role="alertdialog"><ha-icon icon="mdi:alert-outline"></ha-icon><span class="grow">${shEsc(this._t(`iv_confirm_${i.kind}`, { name: i.name }))}</span>${this._button('iv_remove', 'mdi:delete-outline', this._t('iv_remove_go'), { danger: true, data: { key } })}${this._button('iv_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`;
    return row + ask;
  },

  async _ivRemove(key) {
    var item = this._in?.iv?.data?.items.find((i) => `${i.kind}:${i.id}` === key);
    this._ivAsk = null;
    if (!item) return this._render();
    this._busy[`iv:${key}`] = true;
    this._render();
    var answer;
    try {
      if (item.kind === 'blueprint') {
        // A copy first, put back from Updates → Before updating → Restore; no copy, no removal
        await this._hass.callWS({ type: 'system_hub/blueprint_keep', domain: item.detail.domain, path: item.detail.path });
        await this._hass.callWS({ type: 'blueprint/delete', domain: item.detail.domain, path: item.detail.path });
        // Removed: a review that fails to load again only drops its row until the next scan
        answer = await this._hass.callWS({ type: 'system_hub/inventory', force: true }).catch(() => ({ ...this._in.iv.data, items: this._in.iv.data.items.filter((i) => i !== item) }));
      } else {
        answer = await this._hass.callWS({ type: 'system_hub/inventory_remove', kind: item.kind, item_id: item.id });
      }
      this._in.iv = { ...(this._in.iv || {}), data: answer, at: Date.now() };
      this._messages.iv = { tone: 'good', text: this._t('iv_removed', { name: item.name }) };
    } catch (err) {
      this._messages.iv = { tone: 'bad', text: err?.code === 'in_use' ? this._t('iv_err_in_use', { name: item.name }) : this._t('failed', { error: shErr(err) }) };
    }
    delete this._busy[`iv:${key}`];
    this._render();
  },

  _ivClick(button, action) {
    var data = button.dataset;
    if (action === 'iv_kind') {
      this._ivKind = this._ivKind === data.kind ? '' : data.kind || '';
      return this._render();
    }
    if (action === 'iv_scan') return this._inLoad('iv', { type: 'system_hub/inventory', force: true }, 0, true, 'orphans');
    if (action === 'iv_ask') {
      this._ivAsk = data.key;
      return this._render();
    }
    if (action === 'iv_cancel') {
      this._ivAsk = null;
      return this._render();
    }
    if (action === 'iv_remove') return this._ivRemove(data.key);
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_INVENTORY_METHODS);

// Cleanup → Without observed use (4.40.0): the helpers, scripts, scenes and groups nothing is seen to use, from
// system_hub/usage. One list, unused first, then to check, then used indirectly, a filter per reason; a row opens
// "Where we looked": the sources read (automations and scripts, dashboards, templates, YAML files, Energy and the
// integrations' settings), complete or not. "Unused" only on complete sources; "Mark as checked" keeps a to-check
// item unused until its reasons change (system_hub/usage_mark). Read only: each item opens its own editor.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_UU_ICONS = { helper: 'mdi:tools', script: 'mdi:script-text-outline', scene: 'mdi:palette-outline', group: 'mdi:group' };
var SH_UU_TONES = { unused: 'good', review: 'warn', indirect: 'info' };
var SH_UU_REASONS = ['dynamic', 'area', 'yaml', 'inventory', 'recent'];

export var SH_USAGE_METHODS = {
  _uuView() {
    this._inLoad('uu', { type: 'system_hub/usage' }, 300000, false, 'orphans');
    var uu = this._in?.uu;
    var head = this._rfViews('usage');
    if (!uu?.data) {
      var note = uu?.error ? shEsc(this._t('failed', { error: uu.error })) : this._spinner(this._t('loading'));
      return `${head}<ha-card class="note">${note}</ha-card>`;
    }
    var d = uu.data;
    var t = d.totals || {};
    var tiles = [
      this._tile('mdi:check-circle-outline', `<b>${t.unused || 0}</b>`, this._t('uu_unused_n'), t.unused ? 'warn' : 'good'),
      this._tile('mdi:help-circle-outline', `<b>${t.review || 0}</b>`, this._t('uu_review_n'), t.review ? 'warn' : 'good'),
      this._tile('mdi:link-variant', `<b>${t.indirect || 0}</b>`, this._t('uu_indirect_n'), ''),
    ];
    var actions = `<div class="actions">${head}<span class="grow"></span><span class="scnote">${shEsc(this._t('sc_scanned', { when: this._scWhen(d.checked) }))}</span>
      ${this._button('uu_scan', 'mdi:magnify-scan', this._t('rf_scan'), { quiet: true, busy: uu.busy })}</div>`;
    var present = SH_UU_REASONS.filter((code) => d.items.some((i) => i.reasons.some((r) => r.code === code)));
    var reason = present.includes(this._uuReason) ? this._uuReason : '';
    var chip = (code, label) => `<button class="hsseg${code === reason ? ' on' : ''}" data-action="uu_reason" data-reason="${code}" aria-pressed="${code === reason}">${shEsc(label)}</button>`;
    var filter = present.length ? `<div class="actions"><div class="hssegs" role="group">${chip('', this._t('uu_all'))}${present.map((c) => chip(c, this._t(`uu_r_${c}`))).join('')}</div></div>` : '';
    var shown = d.items.filter((i) => !reason || i.reasons.some((r) => r.code === reason));
    var rows = shown
      .map((i) => {
        var open = this._uuOpen === i.id;
        var tone = SH_UU_TONES[i.verdict];
        var why = [...new Set(i.reasons.map((r) => this._t(`uu_r_${r.code}`)))].join(' · ');
        var sub = [`<code>${shEsc(i.id)}</code>`, why && shEsc(why)].filter(Boolean).join(' · ');
        var end = `${i.marked ? this._inPill(this._t('uu_marked'), 'good') : ''}${this._inPill(this._t(`uu_v_${i.verdict}`), tone)}<button class="icon-btn" data-action="uu_open" data-id="${shEsc(i.id)}" aria-expanded="${open}" aria-label="${shEsc(this._t('uu_where'))} · ${shEsc(i.name)}"><ha-icon icon="mdi:chevron-${open ? 'up' : 'down'}"></ha-icon></button>`;
        return this._inRow(SH_UU_ICONS[i.kind] || 'mdi:shape-outline', shEsc(i.name), sub, tone === 'good' ? '' : tone, end) + (open ? this._uuWhere(i, d) : '');
      })
      .join('');
    if (!d.items.length) rows = this._inRow('mdi:check-circle-outline', '', shEsc(this._t('uu_none')), 'good');
    var footer = d.incomplete?.length ? this._t('uu_incomplete', { kinds: d.incomplete.map((k) => (this._t(`uu_k_${k}`) !== `uu_k_${k}` ? this._t(`uu_k_${k}`) : k)).join(', ') }) : this._t('uu_note');
    var list = this._scList('mdi:eye-off-outline', this._t('uu_title'), String(shown.length), filter + rows, shEsc(footer));
    return `<div class="tiles">${tiles.join('')}</div>${actions}${this._message('uu')}${list}`;
  },

  // Where we looked, for one item: each source read, complete or not, and what it says of this item
  _uuWhere(item, d) {
    var incomplete = new Set(d.incomplete || []);
    var of = (code) => item.reasons.filter((r) => r.code === code);
    var c = d.counts || {};
    var source = (icon, title, text, state) => this._inRow(icon, shEsc(title), shEsc(text), state === 'complete' ? '' : state === 'info' ? 'info' : 'warn', this._inPill(this._t(`uu_st_${state}`), state === 'complete' ? 'good' : state === 'info' ? 'info' : 'warn'));
    var rows = [];
    var loaded = incomplete.has('automation') || incomplete.has('script') ? 'incomplete' : 'complete';
    var areas = of('area');
    rows.push(source('mdi:robot-outline', this._t('uu_s_automations'), areas.length ? this._t('uu_s_area', { what: areas.map((r) => r.detail).join(' · ') }) : this._t('uu_s_read', { n: (c.automation || 0) + (c.script || 0) }), areas.length ? 'dynamic' : loaded));
    rows.push(source('mdi:view-dashboard-outline', this._t('uu_s_dashboards'), this._t('uu_s_read', { n: c.dashboard || 0 }), incomplete.has('dashboard') ? 'incomplete' : 'complete'));
    var dynamic = of('dynamic');
    rows.push(source('mdi:code-braces', this._t('uu_s_templates'), dynamic.length ? this._t('uu_s_dynamic', { what: dynamic.map((r) => r.detail).join(' · ') }) : this._t('uu_s_none'), dynamic.length ? 'dynamic' : 'complete'));
    var yaml = of('yaml');
    rows.push(source('mdi:file-code-outline', this._t('uu_s_yaml'), yaml.length ? this._t('uu_s_named', { what: yaml.map((r) => r.detail).join(' · ') }) : incomplete.has('yaml') ? this._t('uu_s_limit') : this._t('uu_s_files', { n: c.yaml || 0 }), yaml.length ? 'dynamic' : incomplete.has('yaml') ? 'incomplete' : 'complete'));
    if (of('energy').length) rows.push(source('mdi:lightning-bolt-outline', this._t('uu_s_energy'), this._t('uu_s_energy_named'), 'info'));
    for (var s of of('integration')) rows.push(source('mdi:puzzle-outline', this._t('uu_s_integration'), s.detail, 'info'));
    for (var n of of('recent')) rows.push(source('mdi:clock-outline', this._t('uu_r_recent'), this._t('uu_s_created', { when: this._rel(n.detail) }), 'dynamic'));
    var open = this._inLink(item.path, 'mdi:open-in-new', this._t('uu_open'));
    var busy = this._busy[`uu_mark:${item.id}`];
    var mark = item.marked
      ? this._button('uu_mark', 'mdi:undo', this._t('uu_unmark'), { quiet: true, data: { id: item.id, checked: '0' }, busy })
      : item.verdict === 'review'
        ? this._button('uu_mark', 'mdi:check', this._t('uu_mark'), { quiet: true, data: { id: item.id, checked: '1' }, busy })
        : '';
    return `<div class="uuwhere"><div class="actions"><b class="grow">${shEsc(this._t('uu_where'))}</b>${open}${mark}</div>${rows.join('')}<div class="scnote">${shEsc(this._t('uu_readonly'))}</div></div>`;
  },

  async _uuClick(button, action) {
    var data = button.dataset;
    if (action === 'uu_open') {
      this._uuOpen = this._uuOpen === data.id ? null : data.id;
      return this._render();
    }
    if (action === 'uu_reason') {
      this._uuReason = data.reason || '';
      return this._render();
    }
    if (action === 'uu_scan') return this._inLoad('uu', { type: 'system_hub/usage', force: true }, 0, true, 'orphans');
    if (action === 'uu_mark') {
      var key = `uu_mark:${data.id}`;
      this._busy[key] = true;
      this._render();
      try {
        var answer = await this._hass.callWS({ type: 'system_hub/usage_mark', entity_id: data.id, checked: data.checked === '1' });
        this._in.uu = { ...(this._in.uu || {}), data: answer, at: Date.now() };
      } catch (err) {
        this._messages.uu = { tone: 'bad', text: this._t('failed', { error: shErr(err) }) };
      }
      delete this._busy[key];
      return this._render();
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_USAGE_METHODS);

SystemHubPanel.STYLE += `
    .uuwhere { margin:0 0 8px 24px; padding:8px 10px; border-radius:12px; border:1px solid var(--divider-color, #e0e0e0); display:flex; flex-direction:column; gap:6px; }
`;

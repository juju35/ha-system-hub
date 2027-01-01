// Cleanup → Broken references (4.20.0): what happens to a finding over time. Each one has Hide: snoozed for 1, 7 or
// 30 days or until it changes, ignored for good, or excluded with a rule (its label, its type, its source). The
// Hidden view lists what is hidden and why, with Show, and the exclusion rules. A finding seen for the first time in
// the last day is "new", one that came back says how many times. system_hub/references_snooze and
// system_hub/references_rule save at once (no reload); the alerts are in Settings → Notifications.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

export var SH_LIFECYCLE_METHODS = {
  // The pills of a finding followed: new, or back (how many times)
  _lcPills(row) {
    var state = row.state;
    if (!state) return '';
    if (state.times > 1) return this._inPill(this._t('lc_back', { n: state.times }), 'warn');
    return state.new ? this._inPill(this._t('lc_new'), 'info') : '';
  },

  // Hide, and its choices unfolded under the row when open
  _lcHide(row) {
    var open = this._lcMenu === row.key;
    return `<button class="act quiet" data-action="lc_menu" data-key="${shEsc(row.key)}" aria-expanded="${open}"><ha-icon icon="mdi:bell-sleep-outline"></ha-icon>${shEsc(this._t('lc_hide'))}</button>`;
  },

  // ctx: { key, fp, source (item ID or check source), what (type), labels }
  _lcMenuRow(ctx) {
    if (this._lcMenu !== ctx.key) return '';
    var busy = this._busy[`lc:${ctx.key}`];
    var data = (extra) => Object.entries({ key: ctx.key, fp: ctx.fp, ...extra }).map(([k, v]) => ` data-${k}="${shEsc(v)}"`).join('');
    var chip = (action, label, extra = {}) => `<button class="hschipf" data-action="${action}"${data(extra)}${busy ? ' disabled' : ''}>${shEsc(label)}</button>`;
    var snooze = [
      chip('lc_snooze', this._t('lc_day'), { days: 1 }),
      chip('lc_snooze', this._t('lc_days', { n: 7 }), { days: 7 }),
      chip('lc_snooze', this._t('lc_days', { n: 30 }), { days: 30 }),
      chip('lc_snooze', this._t('lc_until_change'), { days: '' }),
      chip('lc_ignore', this._t('lc_ignore')),
    ].join('');
    var rules = [
      ...(ctx.labels || []).map((label) => chip('lc_rule', `${this._t('lc_rule_label')} · ${label}`, { type: 'label', value: label })),
      chip('lc_rule', `${this._t('lc_rule_check')} · ${this._lcWhat(ctx.what)}`, { type: 'check', value: ctx.what }),
      chip('lc_rule', `${this._t('lc_rule_source')} · ${ctx.source}`, { type: 'source', value: ctx.source }),
    ].join('');
    return `<div class="lcmenu" role="group" aria-label="${shEsc(this._t('lc_hide'))}"><div class="lcline"><span class="muted">${shEsc(this._t('lc_hide'))}</span>${snooze}</div>
      <div class="lcline"><span class="muted">${shEsc(this._t('lc_rule'))}</span>${rules}</div></div>`;
  },

  // A type of finding in words: a broken reference's (Entity gone…) or a check's
  _lcWhat(what) {
    var refs = { entity: 'rf_gone_entity', device: 'rf_gone_device', action: 'rf_gone_action', notify: 'rf_gone_notify', area: 'rf_gone_area', floor: 'rf_gone_floor', label: 'rf_gone_label', zone: 'rf_gone_zone', trigger_id: 'rf_gone_trigger_id', source: 'rf_gone_source', member: 'rf_gone_member', option: 'rf_gone_option', split_device: 'rf_split_title', never: 'au_never_true' };
    return this._t(refs[what] || `rf_check_${what}`);
  },

  // Shown · n | Hidden · n, above the list
  _lcViews(shown, hidden) {
    var view = this._lcView === 'hidden' ? 'hidden' : 'shown';
    var tab = (v, label, n) => `<button class="btab${v === view ? ' on' : ''}" data-action="lc_view" data-view="${v}" aria-pressed="${v === view}">${shEsc(label)} · ${n}</button>`;
    return `<div class="btabs lcviews" role="group">${tab('shown', this._t('lc_shown'), shown)}${tab('hidden', this._t('lc_hidden'), hidden)}</div>`;
  },

  _lcReason(h) {
    if (h.reason === 'ignored') return this._t('lc_reason_ignored');
    if (h.reason === 'rule') return this._t('lc_reason_rule', { rule: `${this._t(`lc_rule_${h.rule.type}`)} · ${h.rule.type === 'check' ? this._lcWhat(h.rule.value) : h.rule.value}` });
    if (h.until == null) return this._t('lc_reason_until_change');
    var when = new Date(h.until * 1000).toLocaleDateString(this._hass?.language, { day: 'numeric', month: 'short' });
    return this._t('lc_reason_snoozed', { when });
  },

  // The Hidden view: what is hidden and why, then the exclusion rules with how many each one hides
  _lcHidden(d) {
    var hidden = d.hidden || [];
    var rows = hidden
      .map((h) => {
        var show = h.reason === 'rule' ? '' : this._button('lc_show', 'mdi:eye-outline', this._t('lc_show'), { quiet: true, data: { key: h.key, reason: h.reason }, busy: this._busy[`lc:${h.key}`] });
        return this._inRow(h.reason === 'rule' ? 'mdi:filter-remove-outline' : h.reason === 'ignored' ? 'mdi:eye-off-outline' : 'mdi:bell-sleep-outline', shEsc(h.name), `${shEsc([this._lcWhat(h.what), h.id].join(' · '))}<br>${shEsc(this._lcReason(h))}`, '', show);
      })
      .join('');
    var list = this._scList('mdi:eye-off-outline', this._t('lc_hidden'), String(hidden.length), rows || this._inRow('mdi:check-circle-outline', '', shEsc(this._t('lc_hidden_none'))));
    var count = (rule) => hidden.filter((h) => h.reason === 'rule' && h.rule.type === rule.type && h.rule.value === rule.value).length;
    var ruleRows = (d.rules || [])
      .map((rule) => this._inRow('mdi:filter-outline', `${shEsc(this._t(`lc_rule_${rule.type}`))} · <code>${shEsc(rule.type === 'check' ? this._lcWhat(rule.value) : rule.value)}</code>`, shEsc(this._t('lc_rule_hides', { n: count(rule) })), '',
        this._button('lc_unrule', 'mdi:delete-outline', this._t('lc_rule_remove'), { quiet: true, data: { type: rule.type, value: rule.value }, busy: this._busy[`lc:${rule.type}|${rule.value}`] })))
      .join('');
    var rules = this._scList('mdi:filter-outline', this._t('lc_rules'), String((d.rules || []).length), ruleRows || this._inRow('mdi:information-outline', '', shEsc(this._t('lc_rules_none'))), shEsc(this._t('lc_rule_hint')));
    return `${list}${rules}<div class="scnote">${shEsc(this._t('lc_notify_note'))}</div>`;
  },

  async _lcCall(busyKey, msg) {
    this._busy[busyKey] = true;
    this._render();
    try {
      await this._hass.callWS(msg);
      this._lcMenu = null;
      await this._inLoad('rf', { type: 'system_hub/references' }, 0, true, 'orphans');
      await this._load();
    } catch (err) {
      this._toast(this._t('failed', { error: shErr(err) }));
    }
    delete this._busy[busyKey];
    this._render();
  },

  _lcClick(button, action) {
    var data = button.dataset;
    if (action === 'lc_menu') {
      this._lcMenu = this._lcMenu === data.key ? null : data.key;
      return this._render();
    }
    if (action === 'lc_view') {
      this._lcView = data.view;
      this._lcMenu = null;
      return this._render();
    }
    if (action === 'lc_snooze') return this._lcCall(`lc:${data.key}`, { type: 'system_hub/references_snooze', key: data.key, fp: data.fp, days: data.days ? Number(data.days) : null });
    if (action === 'lc_ignore') return this._lcCall(`lc:${data.key}`, { type: 'system_hub/references_ignore', key: data.key });
    if (action === 'lc_rule') return this._lcCall(`lc:${data.key}`, { type: 'system_hub/references_rule', rule: { type: data.type, value: data.value } });
    if (action === 'lc_unrule') return this._lcCall(`lc:${data.type}|${data.value}`, { type: 'system_hub/references_rule', rule: { type: data.type, value: data.value }, add: false });
    if (action === 'lc_show') {
      var msg = data.reason === 'ignored' ? { type: 'system_hub/references_ignore', key: data.key, ignore: false } : { type: 'system_hub/references_snooze', key: data.key, snooze: false };
      return this._lcCall(`lc:${data.key}`, msg);
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_LIFECYCLE_METHODS);

SystemHubPanel.STYLE += `
    .lcmenu { display:flex; flex-direction:column; gap:6px; margin:-2px 0 8px 52px; padding:10px 12px; border-radius:12px;
              background:var(--secondary-background-color); border:1px solid var(--divider-color); }
    .lcline { display:flex; flex-wrap:wrap; align-items:center; gap:6px; } .lcline .muted { font-size:12px; min-width:96px; }
    .lcviews { margin:0 0 12px; }
    @media (max-width: 600px) { .lcmenu { margin-left:0; } }
`;

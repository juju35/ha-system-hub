// Early warnings (4.25.0): Cleanup's recycle bin, the expected updates of Silent devices, the state storms of Database
// and the extension health of Updates. Each section reads its own command; the bin and the extension health on demand,
// the expected updates and the storms come with system_hub/state.
import { shErr, shEsc, shIntegration } from "./core.js";
import { SystemHubPanel } from "./panel.js";
import { shLoadHaForm } from "./settings.js";

export var SH_EX_TONES = { ok: 'good', late: 'warn', missing: 'bad', unavailable: 'info', restored: '', powered_off: '', maintenance: 'info' };
export var SH_EH_ICONS = { repository: 'mdi:package-variant-closed', addon: 'mdi:puzzle-outline' };

// The extensions to show: the open ones first, then the checked ones once asked
export function shEhSplit(items) {
  var open = (items || []).filter((i) => !i.checked);
  var checked = (items || []).filter((i) => i.checked);
  return { open, checked };
}

export var SH_WATCH_METHODS = {
  _wt() {
    this._wtState ??= { bin: null, binError: null, binLoading: false, health: null, healthError: null, healthLoading: false, showChecked: false, exForm: null, exData: null, exAdd: false };
    return this._wtState;
  },

  _wtDate(iso) {
    var d = new Date(iso);
    if (!iso || Number.isNaN(d.getTime())) return '';
    try {
      return d.toLocaleDateString(this._hass?.locale?.language || this._hass?.language || undefined, { day: 'numeric', month: 'short' });
    } catch (_err) {
      return d.toISOString().slice(0, 10);
    }
  },

  // Cleanup → Recycle bin
  async _rbLoad() {
    var w = this._wt();
    if (w.binLoading || !this._hass) return;
    w.binLoading = true;
    w.binAt = Date.now();
    try {
      w.bin = await this._hass.callWS({ type: 'system_hub/recycle_bin' });
      w.binError = null;
    } catch (err) {
      w.binError = shErr(err);
    }
    w.binLoading = false;
    if (this.isConnected && this._tab === 'orphans') this._idleRender();
  },

  _rbSection() {
    var days = this._state.orphans?.recycle_days ?? 0;
    if (!days) return '';
    var w = this._wt();
    // Read again when a removal (or another tab) changed the count, at most every few seconds
    var count = this._state.orphans?.recycle;
    var stale = w.bin && typeof count === 'number' && count !== (w.bin.items || []).length && Date.now() - (w.binAt || 0) > 5000;
    if ((!w.bin || stale) && !w.binLoading && !w.binError) this._rbLoad();
    var items = w.bin?.items || [];
    var rows = items
      .map((i) => {
        var what = i.kind === 'device' ? this._t('rb_device', { n: i.entities }) : [i.entity_id, i.platform].filter(Boolean).join(' · ');
        var when = `${this._t('rb_removed', { when: this._rel(i.removed_at) })} · ${this._t('rb_until', { date: this._wtDate(i.expires_at) })}`;
        var busy = this._busy[`rb:${i.id}`];
        return `<div class="item"><ha-icon icon="${i.kind === 'device' ? 'mdi:devices' : 'mdi:delete-restore'}"></ha-icon>
          <div class="who"><div class="n">${shEsc(i.name)}</div><div class="s">${shEsc(`${what} · ${when}`)}</div></div>
          ${this._button('rb_restore', 'mdi:restore', this._t('rb_restore'), { quiet: true, busy, data: { id: i.id } })}
          <button class="icon-btn" data-action="rb_delete" data-id="${shEsc(i.id)}" title="${shEsc(this._t('rb_delete'))}" aria-label="${shEsc(`${this._t('rb_delete')} · ${i.name}`)}"${busy ? ' disabled' : ''}><ha-icon icon="mdi:delete-forever-outline"></ha-icon></button></div>`;
      })
      .join('');
    var confirm =
      this._confirm === 'rb_empty'
        ? `<div class="confirm" role="alertdialog">${shEsc(this._t('rb_empty_confirm', { n: items.length }))}
          ${this._button('rb_empty', 'mdi:delete-forever-outline', this._t('rb_empty'), { danger: true })}${this._button('cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`
        : '';
    var body = w.binError
      ? `<div class="empty">${shEsc(this._t('failed', { error: w.binError }))}</div>`
      : !w.bin
        ? `<div class="empty">${this._spinner(this._t('loading'), true)}</div>`
        : rows || `<div class="empty good"><ha-icon icon="mdi:check-circle-outline"></ha-icon>${shEsc(this._t('rb_none'))}</div>`;
    return `<ha-card class="list wtbin"><div class="lhead"><ha-icon icon="mdi:delete-restore"></ha-icon><span class="lname">${shEsc(this._t('rb_title'))} · ${items.length}</span>
        <span class="grow"></span>${this._message('rb')}${items.length ? this._button('rb_empty_ask', 'mdi:delete-sweep-outline', this._t('rb_empty'), { quiet: true, busy: this._busy.rb_empty }) : ''}</div>
      ${confirm}${body}<span class="msg slhint">${shEsc(this._t('rb_hint', { days }))}</span></ha-card>`;
  },

  async _rbCall(type, data, busyKey) {
    this._busy[busyKey] = true;
    this._render();
    try {
      var res = await this._hass.callWS({ type, ...data });
      this._wt().bin = res;
      var failed = (res.failed || []).map((f) => this._t(`rb_fail_${f.reason}`));
      if (res.restored) {
        this._messages.rb = failed.length
          ? { text: failed.join(' · '), tone: 'bad' }
          : { text: this._t('rb_restored', { n: res.restored.length }), tone: 'good' };
        this._orph().data = null;
      }
    } catch (err) {
      this._messages.rb = { text: this._t('failed', { error: shErr(err) }), tone: 'bad' };
    }
    delete this._busy[busyKey];
    this._confirm = null;
    this._render();
  },

  // Silent devices → Expected updates
  _exTile() {
    var ex = this._state.silent?.expected;
    if (!ex?.items?.length) return '';
    return this._tile('mdi:timer-sand-alert', `<b>${ex.late}</b>`, this._t('ex_late'), ex.late ? 'warn' : 'good');
  },

  _exSection() {
    var ex = this._state.silent?.expected || { items: [], late: 0 };
    var w = this._wt();
    var rows = ex.items
      .map((i) => {
        var tone = SH_EX_TONES[i.status] ?? '';
        var last = i.reported ? this._t('ex_last', { when: this._rel(i.reported) }) : this._t('ex_never');
        var sub = [i.area, i.integration ? shIntegration(i.integration) : '', this._t('ex_every', { n: i.minutes }), last].filter(Boolean).join(' · ');
        return `<div class="item ${tone}" data-more="${shEsc(i.entity_id)}"><ha-icon icon="${i.status === 'late' ? 'mdi:timer-sand-alert' : 'mdi:timer-sand'}"></ha-icon>
          <div class="who"><div class="n">${shEsc(i.name)}</div><div class="s">${shEsc(sub)}</div></div>
          <span class="pill ${tone}">${shEsc(this._t(`ex_status_${i.status}`))}</span>
          <button class="icon-btn" data-action="ex_remove" data-entity="${shEsc(i.entity_id)}" title="${shEsc(this._t('ex_remove'))}" aria-label="${shEsc(`${this._t('ex_remove')} · ${i.name}`)}"${this._busy.ex ? ' disabled' : ''}><ha-icon icon="mdi:close"></ha-icon></button></div>`;
      })
      .join('');
    var form = w.exAdd
      ? `<div class="wtexform"><div class="wtexslot"></div><div class="actions"><span class="grow"></span>
          ${this._button('ex_cancel', 'mdi:close', this._t('cancel'), { quiet: true, disabled: this._busy.ex })}
          ${this._button('ex_save', 'mdi:content-save-outline', this._t('save'), { primary: true, busy: this._busy.ex })}</div></div>`
      : '';
    return `<ha-card class="list wtex"><div class="lhead"><ha-icon icon="mdi:timer-sand"></ha-icon><span class="lname">${shEsc(this._t('ex_title'))} · ${ex.items.length}</span>
        <span class="grow"></span>${this._message('ex')}${w.exAdd ? '' : this._button('ex_add', 'mdi:plus', this._t('ex_add'), { quiet: true })}</div>
      ${form}${rows || `<div class="empty">${shEsc(this._t('ex_none'))}</div>`}<span class="msg slhint">${shEsc(this._t('ex_hint'))}</span></ha-card>`;
  },

  _wtMount(main) {
    var w = this._wt();
    var slot = main.querySelector('.wtexslot');
    if (!slot) return;
    if (!customElements.get('ha-form')) {
      slot.textContent = this._t('loading');
      return;
    }
    var form = w.exForm || document.createElement('ha-form');
    if (!w.exForm) {
      form.addEventListener('value-changed', (ev) => {
        w.exData = ev.detail.value;
      });
      w.exForm = form;
    }
    form.hass = this._hass;
    form.schema = [
      { name: 'entity_id', required: true, selector: { entity: {} } },
      { name: 'minutes', required: true, selector: { number: { min: 1, max: 10080, step: 1, mode: 'box', unit_of_measurement: 'min' } } },
    ];
    form.data = w.exData;
    form.computeLabel = (field) => this._t(`ex_f_${field.name}`);
    form.disabled = Boolean(this._busy.ex);
    slot.appendChild(form);
  },

  async _exSave(items) {
    this._busy.ex = true;
    this._render();
    try {
      var res = await this._hass.callWS({ type: 'system_hub/expected_save', items });
      this._state.silent = { ...(this._state.silent || {}), expected: res };
      Object.assign(this._wt(), { exAdd: false, exForm: null, exData: null });
      this._messages.ex = null;
      this._toast(this._t('saved'));
    } catch (err) {
      this._messages.ex = { text: err?.code === 'unknown_entity' ? this._t('ex_unknown') : this._t('failed', { error: shErr(err) }), tone: 'bad' };
    }
    delete this._busy.ex;
    this._render();
  },

  _exItems() {
    return (this._state.silent?.expected?.items || []).map((i) => ({ entity_id: i.entity_id, minutes: i.minutes }));
  },

  // Database → State storms
  _stSection() {
    var st = this._state.database?.storms;
    if (!st) return '';
    var rows = (st.storms || [])
      .map(
        (s) => `<div class="item warn" data-more="${shEsc(s.entity_id)}"><ha-icon icon="mdi:weather-lightning"></ha-icon>
          <div class="who"><div class="n">${shEsc(s.name)}</div><div class="s">${shEsc([s.entity_id, s.integration, s.device, this._t('sm_since', { when: this._rel(s.since) })].filter(Boolean).join(' · '))}</div></div>
          <span class="pill warn">${shEsc(this._t('sm_rate', { n: s.per_minute }))}</span></div>`
      )
      .join('');
    var empty = st.minutes < st.window ? this._t('sm_warming', { n: st.minutes, m: st.window }) : this._t('sm_none');
    return `<ha-card class="list wtst"><div class="lhead"><ha-icon icon="mdi:weather-lightning"></ha-icon><span class="lname">${shEsc(this._t('sm_title'))} · ${st.total}</span></div>
      ${rows || `<div class="empty good"><ha-icon icon="mdi:check-circle-outline"></ha-icon>${shEsc(empty)}</div>`}
      <span class="msg slhint">${shEsc(this._t('sm_hint', { n: st.rate, m: st.window }))}</span></ha-card>`;
  },

  // Updates → Extension health
  async _ehLoad() {
    var w = this._wt();
    if (w.healthLoading || !this._hass) return;
    w.healthLoading = true;
    try {
      w.health = await this._hass.callWS({ type: 'system_hub/extension_health' });
      w.healthError = null;
    } catch (err) {
      w.healthError = shErr(err);
    }
    w.healthLoading = false;
    if (this.isConnected && this._tab === 'marketplace') this._idleRender();
  },

  // On an update's card: the findings of its extension not marked checked, with "Don't flag again"
  _ehBadges(u) {
    var items = this._wt().health?.items || [];
    var repo = /^https:\/\/github\.com\/([^/]+\/[^/#?]+)/i.exec(u.release_url || '')?.[1]?.toLowerCase();
    var i = items.find((x) => !x.checked && ((repo && x.name.toLowerCase() === repo) || (x.kind === 'addon' && x.title === u.title)));
    if (!i) return '';
    var tone = i.severe ? 'bad' : 'warn';
    var pills = i.findings.map((f) => `<span class="pill ${tone}">${shEsc(this._t(`eh_f_${f}`))}</span>`).join('');
    return `<div class="bcpill wtpills">${pills}${this._button('eh_check', 'mdi:bell-off-outline', this._t('eh_dont_flag'), { quiet: true, busy: this._busy[`eh:${i.name}`], data: { name: i.name, findings: JSON.stringify(i.findings), checked: '1' } })}</div>`;
  },

  _ehRow(i) {
    var tone = i.checked ? '' : i.severe ? 'bad' : 'warn';
    var pills = i.findings.map((f) => `<span class="pill ${tone}">${shEsc(this._t(`eh_f_${f}`))}</span>`).join('');
    var sub = [
      i.kind === 'addon' ? this._t('eh_addon') : i.name,
      i.last_commit ? this._t('eh_last_commit', { when: this._rel(i.last_commit) }) : '',
      i.homeassistant ? `Home Assistant ${i.homeassistant}` : '',
    ]
      .filter(Boolean)
      .join(' · ');
    var href = i.link || i.url;
    var external = /^https?:/.test(href || '');
    return `<div class="item ${tone}"><ha-icon icon="${SH_EH_ICONS[i.kind] || 'mdi:package-variant'}"></ha-icon>
      <div class="who"><div class="n">${shEsc(i.title)}</div><div class="s">${shEsc(sub)}</div><div class="ntchips wtpills">${pills}</div></div>
      ${href ? `<a class="icon-btn" href="${shEsc(href)}"${external ? ' target="_blank" rel="noreferrer"' : ` data-nav="${shEsc(href)}"`} title="${shEsc(this._t('eh_open'))}" aria-label="${shEsc(`${this._t('eh_open')} · ${i.title}`)}"><ha-icon icon="mdi:open-in-new"></ha-icon></a>` : ''}
      ${this._button('eh_check', i.checked ? 'mdi:eye-outline' : 'mdi:check', this._t(i.checked ? 'eh_uncheck' : 'eh_check'), { quiet: true, busy: this._busy[`eh:${i.name}`], data: { name: i.name, findings: JSON.stringify(i.findings), checked: i.checked ? '0' : '1' } })}</div>`;
  },

  _ehSection() {
    var w = this._wt();
    if (!w.health && !w.healthLoading && !w.healthError) this._ehLoad();
    var { open, checked } = shEhSplit(w.health?.items);
    var body = w.healthError
      ? `<div class="empty">${shEsc(this._t('failed', { error: w.healthError }))}</div>`
      : !w.health
        ? `<div class="empty">${this._spinner(this._t('loading'), true)}</div>`
        : open.map((i) => this._ehRow(i)).join('') || `<div class="empty good"><ha-icon icon="mdi:check-circle-outline"></ha-icon>${shEsc(this._t('eh_none'))}</div>`;
    var more = checked.length
      ? w.showChecked
        ? checked.map((i) => this._ehRow(i)).join('')
        : `<div class="omore">${this._button('eh_show_checked', 'mdi:chevron-down', this._t('eh_checked', { n: checked.length }), { quiet: true })}</div>`
      : '';
    return `<ha-card class="list wteh"><div class="lhead"><ha-icon icon="mdi:package-variant-closed-check"></ha-icon><span class="lname">${shEsc(this._t('eh_title'))} · ${open.length}</span>
        <span class="grow"></span>${this._message('eh')}${this._button('eh_refresh', 'mdi:refresh', this._t('refresh'), { quiet: true, busy: w.healthLoading })}</div>
      ${body}${more}<span class="msg slhint">${shEsc(this._t('eh_hint', { n: w.health?.stale_days ?? 365 }))}</span></ha-card>`;
  },

  async _ehCheck(button) {
    var name = button.dataset.name;
    var key = `eh:${name}`;
    this._busy[key] = true;
    this._render();
    try {
      await this._hass.callWS({ type: 'system_hub/extension_check', name, findings: JSON.parse(button.dataset.findings || '[]'), checked: button.dataset.checked === '1' });
      var health = this._wt().health;
      var item = (health?.items || []).find((i) => i.name === name);
      if (item) {
        item.checked = button.dataset.checked === '1';
        // The counts the Status tab reads follow
        var open = health.items.filter((i) => !i.checked);
        health.open = open.length;
        health.severe = open.filter((i) => i.severe).length;
      }
    } catch (err) {
      this._messages.eh = { text: this._t('failed', { error: shErr(err) }), tone: 'bad' };
    }
    delete this._busy[key];
    this._render();
  },

  // false: not one of these controls
  _wtClick(button, action) {
    var w = this._wt();
    if (action === 'rb_restore') return this._rbCall('system_hub/recycle_restore', { ids: [button.dataset.id] }, `rb:${button.dataset.id}`);
    if (action === 'rb_delete') return this._rbCall('system_hub/recycle_empty', { ids: [button.dataset.id] }, `rb:${button.dataset.id}`);
    if (action === 'rb_empty_ask') {
      this._confirm = 'rb_empty';
      return this._render();
    }
    if (action === 'rb_empty') return this._rbCall('system_hub/recycle_empty', {}, 'rb_empty');
    if (action === 'ex_add') {
      Object.assign(w, { exAdd: true, exForm: null, exData: { minutes: 60 } });
      this._render();
      return shLoadHaForm().then(() => this._render());
    }
    if (action === 'ex_cancel') {
      Object.assign(w, { exAdd: false, exForm: null, exData: null });
      return this._render();
    }
    if (action === 'ex_save') {
      var d = w.exData || {};
      if (!d.entity_id) {
        this._messages.ex = { text: this._t('ex_unknown'), tone: 'bad' };
        return this._render();
      }
      var items = this._exItems().filter((i) => i.entity_id !== d.entity_id);
      return this._exSave([...items, { entity_id: d.entity_id, minutes: Number(d.minutes) || 60 }]);
    }
    if (action === 'ex_remove') return this._exSave(this._exItems().filter((i) => i.entity_id !== button.dataset.entity));
    if (action === 'eh_check') return this._ehCheck(button);
    if (action === 'eh_refresh') {
      w.health = null;
      return this._ehLoad();
    }
    if (action === 'eh_show_checked') {
      w.showChecked = true;
      return this._render();
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_WATCH_METHODS);

SystemHubPanel.STYLE += `
    .wtpills { margin-top:6px; }
    .wtpills .pill { margin:0 4px 4px 0; }
    .wtexform { padding:8px 16px 4px; border-bottom:1px solid var(--divider-color); }
    .wtbin .lhead .act, .wtex .lhead .act, .wteh .lhead .act { margin-left:6px; }
`;

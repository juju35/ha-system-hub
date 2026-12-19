// Settings → Plugs (#262): the smart plugs switched off on purpose and the devices on each. While a plug is off (or
// unavailable, if chosen) and for its grace period after it is switched on, its devices are "powered off": the
// Sentinel does not reload them, Silent devices does not count them, Automations does not list their entities.
// The list is edited here and saved at once (system_hub/powered_save); System Hub reloads with it.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";
import { shLoadHaForm } from "./settings.js";

// The entities that can power a device, as the server accepts them
export var SH_PLUG_DOMAINS = ['switch', 'input_boolean', 'light'];

export var SH_PLUGS_METHODS = {
  _pwState() {
    this._pw ??= { edit: null, data: null, busy: false, error: null, form: null };
    return this._pw;
  },

  // The plugs (left) and, while one is added or edited, its form (right)
  _pwSettings() {
    var pw = this._pwState();
    var plugs = this._state.powered?.plugs || [];
    var status = (p) => {
      var key = p.status === 'unavailable' ? (p.powered_off ? 'pw_unavailable_off' : 'pw_unavailable') : `pw_${p.status}`;
      var tone = p.status === 'on' ? 'good' : p.status === 'starting' ? 'info' : '';
      return `<span class="pill ${tone}">${shEsc(this._t(key))}</span>`;
    };
    var rows = plugs
      .map((p, i) => {
        var devices = p.devices
          .map((d) => `<span class="ntchip${d.missing ? ' pwmissing' : ''}">${shEsc(d.name || this._t('unknown_device'))}</span>`)
          .join('');
        var label = `${this._t('pw_edit')} · ${p.name}`;
        return `<div class="row cfgrow pwrow${pw.edit === i ? ' open' : ''}"><ha-icon icon="${p.powered_off ? 'mdi:power-plug-off-outline' : 'mdi:power-socket-eu'}"></ha-icon>
          <div class="who"><div class="n">${shEsc(p.name)} ${status(p)}</div><div class="s">${shEsc([p.switch, p.area].filter(Boolean).join(' · '))}</div><div class="ntchips">${devices}</div></div>
          <button class="icon-btn" data-action="pw_edit" data-index="${i}" title="${shEsc(this._t('pw_edit'))}" aria-label="${shEsc(label)}"><ha-icon icon="mdi:pencil-outline"></ha-icon></button></div>`;
      })
      .join('');
    var list = `<section class="cfgcard"><div class="cfgsec cfggroup"><ha-icon icon="mdi:power-socket-eu"></ha-icon><span class="grow">${shEsc(this._t('pw_section', { n: plugs.length }))}</span></div>
      <div class="ntnote"><ha-icon icon="mdi:information-outline"></ha-icon><span>${shEsc(this._t('pw_hint'))}</span></div>
      <div class="cfglist">${rows || `<div class="empty">${shEsc(this._t('pw_none'))}</div>`}</div>
      <div class="actions">${this._button('pw_add', 'mdi:plus', this._t('pw_add'), { quiet: true, disabled: pw.edit !== null })}</div></section>`;
    return `<ha-card class="block cfg"><div class="cfggrid">${list}${pw.edit !== null ? this._pwForm(plugs) : ''}</div></ha-card>`;
  },

  _pwForm(plugs) {
    var pw = this._pwState();
    var title = pw.edit === 'new' ? this._t('pw_add') : `${this._t('pw_edit')} · ${plugs[pw.edit]?.name || ''}`;
    // A plug of the Sentinel's power cycles too: both work together
    var cycled = (this._state.watchdog?.power_cycles || []).some((c) => c.switch === pw.data?.switch);
    return `<section class="cfgcard"><div class="cfgsec cfggroup"><ha-icon icon="mdi:pencil-outline"></ha-icon><span class="grow">${shEsc(title)}</span></div>
      <div class="cfgform pwform"></div>
      ${cycled ? `<div class="ntnote"><ha-icon icon="mdi:power-plug-outline"></ha-icon><span>${shEsc(this._t('pw_cycled'))}</span></div>` : ''}
      ${pw.error ? `<span class="msg bad">${shEsc(pw.error)}</span>` : ''}
      <div class="actions">${pw.edit !== 'new' ? this._button('pw_remove', 'mdi:delete-outline', this._t('pw_remove'), { quiet: true, danger: true, disabled: pw.busy }) : ''}
        <span class="grow"></span>${this._button('pw_cancel', 'mdi:close', this._t('cancel'), { quiet: true, disabled: pw.busy })}
        ${this._button('pw_save', 'mdi:content-save-outline', this._t('save'), { primary: true, busy: pw.busy })}</div></section>`;
  },

  // The form: Home Assistant's own pickers (the plug, the devices), as the other settings
  _pwSchema() {
    return [
      { name: 'switch', required: true, selector: { entity: { domain: SH_PLUG_DOMAINS } } },
      { name: 'devices', required: true, selector: { device: { multiple: true } } },
      { name: 'when_unavailable', selector: { boolean: {} } },
      { name: 'grace', selector: { number: { min: 0, max: 120, step: 1, mode: 'box', unit_of_measurement: 'min' } } },
    ];
  },

  _pwMount(main) {
    var pw = this._pwState();
    var slot = main.querySelector('.pwform');
    if (!slot) return;
    if (!customElements.get('ha-form')) {
      slot.textContent = this._t('loading');
      return;
    }
    var form = pw.form || document.createElement('ha-form');
    if (!pw.form) {
      form.addEventListener('value-changed', (ev) => {
        pw.data = ev.detail.value;
      });
      pw.form = form;
    }
    form.hass = this._hass;
    form.schema = this._pwSchema();
    form.data = pw.data;
    form.computeLabel = (field) => this._t(`pw_f_${field.name}`);
    form.computeHelper = (field) => this._t(`pw_h_${field.name}`);
    form.disabled = pw.busy;
    slot.appendChild(form);
  },

  async _pwOpen(index) {
    var pw = this._pwState();
    var plug = index === 'new' ? null : this._state.powered?.plugs?.[index];
    Object.assign(pw, {
      edit: index,
      error: null,
      form: null,
      data: plug
        ? { switch: plug.switch, devices: plug.devices.map((d) => d.id), when_unavailable: plug.when_unavailable, grace: plug.grace }
        : { devices: [], when_unavailable: true, grace: 5 },
    });
    this._render();
    if (!(await shLoadHaForm())) pw.error = this._t('settings_unavailable');
    this._render();
  },

  // The whole list sent, with the plug added, changed or removed (null)
  async _pwSave(remove = false) {
    var pw = this._pwState();
    var plugs = (this._state.powered?.plugs || []).map((p) => ({
      switch: p.switch,
      devices: p.devices.map((d) => d.id),
      when_unavailable: p.when_unavailable,
      grace: p.grace,
    }));
    var d = pw.data || {};
    var edited = { switch: d.switch || '', devices: d.devices || [], when_unavailable: d.when_unavailable !== false, grace: Number(d.grace ?? 5) };
    if (pw.edit === 'new') plugs.push(edited);
    else if (remove) plugs.splice(pw.edit, 1);
    else plugs[pw.edit] = edited;
    pw.busy = true;
    pw.error = null;
    this._render();
    try {
      var saved = await this._hass.callWS({ type: 'system_hub/powered_save', plugs });
      this._state.powered = saved;
      Object.assign(pw, { edit: null, data: null, form: null, busy: false });
      this._toast(this._t('saved'));
      // System Hub reloads with the new plugs: read its state again once it has
      setTimeout(() => this._load(), 1500);
    } catch (err) {
      pw.busy = false;
      pw.error = err?.code && this._t(`pw_err_${err.code}`) !== `pw_err_${err.code}` ? this._t(`pw_err_${err.code}`) : this._t('failed', { error: shErr(err) });
    }
    this._render();
  },

  _pwClick(button, action) {
    if (action === 'pw_add') return this._pwOpen('new');
    if (action === 'pw_edit') return this._pwOpen(Number(button.dataset.index));
    if (action === 'pw_cancel') {
      Object.assign(this._pwState(), { edit: null, data: null, form: null, error: null });
      return this._render();
    }
    if (action === 'pw_save') return this._pwSave();
    if (action === 'pw_remove') return this._pwSave(true);
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_PLUGS_METHODS);

SystemHubPanel.STYLE += `
    .pwrow .n .pill { margin-left:6px; vertical-align:1px; }
    .pwrow .ntchips { margin-top:6px; }
    .ntchip.pwmissing { text-decoration:line-through; color:var(--secondary-text-color); }
    .pwform { margin:4px 0 10px; }
`;

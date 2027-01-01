// Settings tab: each module's settings, edited in the panel. The panel drives System Hub's own options flow (the
// form Configure shows) through Home Assistant's flow API, so the fields, their checks and their errors are the same;
// the forms are Home Assistant's <ha-form>. A module's further steps (power cycles, battery types, the import, the Git
// repository) open from its section the same way.
import { SH_DOMAIN, SH_MODULE_ICONS, shAllTabs, shErr, shEsc, shGroupOf } from "./core.js";
import { SystemHubPanel } from "./panel.js";

export var SH_SETTINGS_STEPS = {
  system: ['system'],
  containers: ['containers'],
  watchdog: ['watchdog', 'watchdog_add_power_cycle', 'watchdog_edit_power_cycle', 'watchdog_remove_power_cycle'],
  marketplace: ['marketplace'],
  backups: ['backups'],
  purge: ['purge'],
  database: ['database'],
  startup: ['startup'],
  security: ['security'],
  logs: ['logs'],
  silent: ['silent'],
  batteries: ['batteries', 'batteries_types', 'batteries_groups', 'batteries_import'],
  git_sync: ['git_sync', 'git_sync_repository', 'git_sync_add_repository', 'git_sync_other', 'git_sync_remove_repository'],
  automations: ['automations'],
  orphans: ['orphans'],
};
export var SH_SETTINGS_ICONS = { system: 'mdi:chip' };
// The Settings tab's views, as sub-tabs (as its mockup): the modules, where notifications go, the devices powered by a
// plug, the weekly report, display
export var SH_SETTINGS_VIEWS = {
  modules: 'mdi:puzzle-outline',
  notifications: 'mdi:bell-outline',
  plugs: 'mdi:power-socket-eu',
  report: 'mdi:email-fast-outline',
  events: 'mdi:lightning-bolt-outline',
  display: 'mdi:monitor-dashboard',
};

// Home Assistant loads <ha-form> with its config pages: loaded here through them when no page has needed it yet
export async function shLoadHaForm() {
  if (customElements.get('ha-form')) return true;
  try {
    await customElements.whenDefined('partial-panel-resolver');
    var resolver = document.createElement('partial-panel-resolver');
    resolver.hass = { panels: [{ url_path: 'tmp', component_name: 'config' }] };
    resolver._updateRoutes();
    await resolver.routerOptions.routes.tmp.load();
    await customElements.whenDefined('ha-panel-config');
    var config = document.createElement('ha-panel-config');
    await config.routerOptions.routes.automation.load();
  } catch (_err) {
    // Not loaded: the section links to Configure instead
  }
  return Boolean(customElements.get('ha-form'));
}

// The values a form starts from: those it suggests, else its defaults
// A form's values to start with: its suggested values, else its defaults; an empty suggestion (an entity not chosen)
// is left out, as Home Assistant's own forms do: sent as null, it would not pass the field's check (#63)
export function shFormData(schema) {
  var data = {};
  for (var field of schema || []) {
    var suggested = field.description?.suggested_value;
    if (suggested !== undefined && suggested !== null) data[field.name] = suggested;
    else if (field.default !== undefined && field.default !== null) data[field.name] = field.default;
  }
  return data;
}

// The values sent: the empty ones left out, as Home Assistant's own forms do: null or undefined, and an empty string
// but in a text field (an entity or a device picker cleared gives one, which its check refuses)
export function shFormSubmit(data, schema) {
  var text = new Set((schema || []).filter((f) => f.selector && ('text' in f.selector || 'template' in f.selector)).map((f) => f.name));
  return Object.fromEntries(Object.entries(data || {}).filter(([key, value]) => value !== null && value !== undefined && (value !== '' || text.has(key))));
}

// A form refused by Home Assistant (400: the values did not pass the checks): its errors by field, as the form shows
// them; "base" for those of the whole form
export function shFormErrors(err) {
  var errors = err?.body?.errors;
  if (!errors || typeof errors !== 'object') return { base: shErr(err) };
  return Object.fromEntries(Object.entries(errors).map(([key, value]) => [key, Array.isArray(value) ? value.join(' · ') : String(value)]));
}

export var SH_SETTINGS_METHODS = {
  _cfgState() {
    this._cfg ??= { module: null, step: null, flow: null, data: {}, errors: {}, menu: [], busy: false, error: null, haForm: null };
    return this._cfg;
  },

  // One row per module (and the System thresholds): its switch, what it does, and its settings once opened
  // The modules and the tabs in one list, as Home Assistant's sidebar editor: the ones turned on in the order of the
  // tabs (dragged by their handle, or moved with ↑ ↓ from it), each with its switch and its settings opened in place;
  // the ones turned off below
  _settingsModules(modules) {
    var cfg = this._cfgState();
    var tabs = shAllTabs(this._draft.tabs || this._state.tabs);
    var on = (t) => t === 'status' || t === 'system' || modules.includes(t);
    var row = (tab, enabled) => {
      var fixed = tab === 'status' || tab === 'system';
      var steps = SH_SETTINGS_STEPS[tab] || [];
      var saved = tab === 'system' || tab === 'status' || (this._state.modules || []).includes(tab);
      var open = cfg.module === tab;
      var name = this._tabName(tab);
      var hint =
        tab === 'status'
          ? this._t('st_hint')
          : tab === 'system'
            ? this._t('settings_system_hint')
            : this._l(`component.${SH_DOMAIN}.config.step.user.data_description.${tab}`);
      var first = enabled && tabs.find(on) === tab;
      // A handle only where there is something to order: two modules or more of the group turned on
      var handle = enabled && tabs.filter((t) => on(t) && shGroupOf(t) === shGroupOf(tab)).length > 1
        ? `<button class="icon-btn dragh" data-tab="${tab}" title="${shEsc(this._t('drag'))}" aria-label="${shEsc(`${this._t('drag')} · ${name}`)}"><ha-icon icon="mdi:drag-horizontal-variant"></ha-icon></button>`
        : '<span class="cfgpad"></span>';
      var head = `<div class="row cfgrow${open ? ' open' : ''}${enabled ? '' : ' off'}" data-row-tab="${tab}">${handle}<ha-icon icon="${SH_MODULE_ICONS[tab]}"></ha-icon>
        <div class="who"><div class="n">${shEsc(name)}${first ? `<span class="pill cfgdef">${shEsc(this._t('tab_default'))}</span>` : ''}</div>${hint ? `<div class="s">${shEsc(hint)}</div>` : ''}</div>
        ${fixed ? '' : `<ha-switch data-module="${tab}"${enabled ? ' checked' : ''} aria-label="${shEsc(name)}"></ha-switch>`}
        ${
          steps.length && saved
            ? `<button class="icon-btn" data-action="cfg_toggle" data-module="${tab}" aria-expanded="${open}" title="${shEsc(this._t('settings'))}" aria-label="${shEsc(`${this._t('settings')} · ${name}`)}"><ha-icon icon="mdi:cog${open ? '' : '-outline'}"></ha-icon></button>`
            : '<span class="cfgpad"></span>'
        }</div>`;
      return head + (open ? this._cfgBody(tab) : '');
    };
    // One section per group, moved with ↑ ↓; its modules turned on (dragged among themselves), then the ones turned off
    var groups = [...new Set(tabs.map(shGroupOf))];
    var sections = groups.map((group, i) => {
      var mine = tabs.filter((t) => shGroupOf(t) === group);
      var gname = this._groupName(group);
      var arrow = (dir, icon, disabled) =>
        `<button class="icon-btn" data-action="cfg_group" data-group="${group}" data-dir="${dir}"${disabled ? ' disabled' : ''} title="${shEsc(this._t(dir < 0 ? 'move_up' : 'move_down'))}" aria-label="${shEsc(`${this._t(dir < 0 ? 'move_up' : 'move_down')} · ${gname}`)}"><ha-icon icon="${icon}"></ha-icon></button>`;
      var enabledRows = mine.filter(on).map((t) => row(t, true)).join('');
      var disabledRows = mine.filter((t) => !on(t)).map((t) => row(t, false)).join('');
      return `<section class="cfgcard"><div class="cfgsec cfggroup"><ha-icon icon="${SH_MODULE_ICONS[mine[0]]}"></ha-icon><span class="grow">${shEsc(gname)}</span>${arrow(-1, 'mdi:arrow-up', i === 0)}${arrow(1, 'mdi:arrow-down', i === groups.length - 1)}</div>
        ${enabledRows ? `<div class="cfglist" data-group="${group}">${enabledRows}</div>` : ''}${disabledRows ? `<div class="cfglist off">${disabledRows}</div>` : ''}</section>`;
    });
    // Where the settings live first, as House Rules: system_hub.yaml or Home Assistant's storage
    return `<ha-card class="block cfg"><h2>${shEsc(this._t('modules_tabs'))}</h2><span class="msg">${shEsc(this._t('modules_tabs_hint'))}</span>
      <div class="cfggrid">${this._ymSourceCard()}${sections.join('')}</div></ha-card>`;
  },

  // Moves a tab among the ones of its group turned on (the ones turned off keep their place): to the index `to` of that list
  _cfgMove(tab, to) {
    var modules = this._draft.modules || this._state.modules || [];
    var tabs = shAllTabs(this._draft.tabs || this._state.tabs);
    var on = (t) => t === 'status' || t === 'system' || modules.includes(t);
    var group = shGroupOf(tab);
    var mine = tabs.filter((t) => shGroupOf(t) === group);
    var enabled = mine.filter(on).filter((t) => t !== tab);
    enabled.splice(Math.max(0, Math.min(to, enabled.length)), 0, tab);
    var block = [...enabled, ...mine.filter((t) => !on(t))];
    var next = [...new Set(tabs.map(shGroupOf))].flatMap((g) => (g === group ? block : tabs.filter((t) => shGroupOf(t) === g)));
    if (next.join() !== tabs.join()) this._draft.tabs = next;
    this._render();
  },

  // Moves a whole group one place up (-1) or down (1) among the tabs
  _cfgMoveGroup(group, dir) {
    var tabs = shAllTabs(this._draft.tabs || this._state.tabs);
    var groups = [...new Set(tabs.map(shGroupOf))];
    var i = groups.indexOf(group);
    var j = i + dir;
    if (i < 0 || j < 0 || j >= groups.length) return;
    [groups[i], groups[j]] = [groups[j], groups[i]];
    this._draft.tabs = groups.flatMap((g) => tabs.filter((t) => shGroupOf(t) === g));
    this._render();
    this._onceDrawn(() => this.shadowRoot.querySelector(`[data-action="cfg_group"][data-group="${group}"][data-dir="${dir}"]:not([disabled])`)?.focus());
  },

  // Dragging a row by its handle (mouse, finger, pen): the row follows among those turned on, the order is kept once
  // let go. Followed on the window: a row moved in the page loses the pointer capture
  _cfgDragStart(ev) {
    var handle = ev.target.closest?.('.dragh');
    if (!handle || ev.button > 0) return;
    var list = handle.closest('.cfglist');
    var row = handle.closest('[data-row-tab]');
    if (!list || !row) return;
    ev.preventDefault();
    var cfg = this._cfgState();
    if (cfg.module) {
      this._cfgAbort();
      Object.assign(cfg, { module: null, step: null, error: null, haForm: null });
    }
    this._drag = { tab: row.dataset.rowTab };
    row.classList.add('dragging');
    var move = (e) => {
      var over = this.shadowRoot.elementFromPoint?.(e.clientX, e.clientY)?.closest?.('[data-row-tab]');
      if (!over || over === row || over.parentNode !== list) return;
      var box = over.getBoundingClientRect();
      list.insertBefore(row, e.clientY > box.top + box.height / 2 ? over.nextSibling : over);
    };
    var end = () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', end);
      window.removeEventListener('pointercancel', end);
      var order = [...list.querySelectorAll('[data-row-tab]')].map((el) => el.dataset.rowTab);
      this._drag = null;
      this._cfgMove(row.dataset.rowTab, order.indexOf(row.dataset.rowTab));
    };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', end);
    window.addEventListener('pointercancel', end);
  },

  // ↑ ↓ on a handle: the row one place up or down
  _cfgDragKey(ev) {
    var handle = ev.target.closest?.('.dragh');
    if (!handle || (ev.key !== 'ArrowUp' && ev.key !== 'ArrowDown')) return;
    ev.preventDefault();
    var tab = handle.dataset.tab;
    var modules = this._draft.modules || this._state.modules || [];
    var enabled = shAllTabs(this._draft.tabs || this._state.tabs).filter(
      (t) => shGroupOf(t) === shGroupOf(tab) && (t === 'status' || t === 'system' || modules.includes(t)),
    );
    this._cfgMove(tab, enabled.indexOf(tab) + (ev.key === 'ArrowUp' ? -1 : 1));
    this._onceDrawn(() => this.shadowRoot.querySelector(`.dragh[data-tab="${tab}"]`)?.focus());
  },

  // An open section: the step's form, its further steps, Save
  // The views' sub-tabs, under the banner as the groups' sub-tabs
  _setSubtabs() {
    var view = this._setView || 'modules';
    return `<nav class="subtabs" role="tablist" aria-label="${shEsc(this._t('settings'))}">${Object.entries(SH_SETTINGS_VIEWS)
      .map(([key, icon]) => {
        var on = key === view;
        return `<button class="subtab${on ? ' active' : ''}" role="tab" data-action="set_view" data-view="${key}" aria-selected="${on}" tabindex="${on ? 0 : -1}"><ha-icon icon="${icon}"></ha-icon>${shEsc(this._setViewName(key))}</button>`;
      })
      .join('')}</nav>`;
  },

  // A card of the Settings tab, as House Rules: its round icon and title, a count, its rows divided by a line, a note
  _setCard(icon, title, count, rows, note = '') {
    return `<section class="cfgcard"><div class="cfgsec cfggroup"><ha-icon icon="${icon}"></ha-icon><span class="grow">${shEsc(title)}</span>${count ? `<span class="pill">${shEsc(count)}</span>` : ''}</div>
      <div class="cfglist">${rows}</div>${note ? `<div class="cfgsub">${note}</div>` : ''}</section>`;
  },

  _setViewName(key) {
    if (key === 'modules') return this._t('modules');
    if (key === 'notifications') return this._t('set_notifications');
    if (key === 'display') return this._t('settings_display');
    if (key === 'plugs') return this._t('pw_title');
    if (key === 'events') return this._t('he_title');
    return this._l(`component.${SH_DOMAIN}.options.step.report.title`) || key;
  },

  // Settings → Notifications: where each module sends its notifications, each with its settings in place
  _ntSettings() {
    this._inLoad('nt', { type: 'system_hub/notifications' }, 60 * 1000, false, 'settings');
    var d = this._inData('nt');
    var head = `<h2>${shEsc(this._t('set_notifications'))}</h2><span class="msg">${shEsc(this._t('nt_hint'))}</span>`;
    if (!d) return `<ha-card class="block cfg">${head}${this._in?.nt?.error ? `<span class="msg bad">${shEsc(this._in.nt.error)}</span>` : this._spinner(this._t('loading'))}</ha-card>`;
    var cfg = this._cfgState();
    var chip = (icon, text) => `<span class="ntchip"><ha-icon icon="${icon}"></ha-icon>${shEsc(text)}</span>`;
    var rows = d.modules
      .map((m) => {
        var report = m.module === 'report';
        var name = report ? this._setViewName('report') : this._tabName(m.module);
        var targets = m.on
          ? [...m.services.map((svc) => chip('mdi:cellphone-message', svc.replace(/^notify\./, ''))), m.persistent ? chip('mdi:bell-outline', this._t('nt_persistent')) : ''].join('')
          : `<span class="s">${shEsc(this._t('nt_off'))}</span>`;
        var open = !report && cfg.module === m.module;
        var cog = report
          ? `<button class="icon-btn" data-action="set_view" data-view="report" title="${shEsc(name)}" aria-label="${shEsc(`${this._t('settings')} · ${name}`)}"><ha-icon icon="mdi:cog-outline"></ha-icon></button>`
          : `<button class="icon-btn" data-action="cfg_toggle" data-module="${m.module}" aria-expanded="${open}" title="${shEsc(this._t('settings'))}" aria-label="${shEsc(`${this._t('settings')} · ${name}`)}"><ha-icon icon="mdi:cog${open ? '' : '-outline'}"></ha-icon></button>`;
        return `<div class="row cfgrow ntrow${open ? ' open' : ''}${m.on ? '' : ' off'}" data-row-tab="${m.module}"><ha-icon icon="${report ? SH_SETTINGS_VIEWS.report : SH_MODULE_ICONS[m.module]}"></ha-icon>
          <div class="who"><div class="n">${shEsc(name)}</div><div class="ntchips">${targets}</div></div>${cog}</div>${open ? this._cfgBody(m.module) : ''}`;
      })
      .join('');
    var paused = d.maintenance ? 'nt_paused' : 'nt_maintenance';
    return `<ha-card class="block cfg">${head}
      <div class="cfggrid"><section class="cfgcard ntcard"><div class="cfgsec cfggroup"><ha-icon icon="${SH_SETTINGS_VIEWS.notifications}"></ha-icon><span class="grow">${shEsc(this._t('set_notifications'))}</span></div><div class="cfgsub">${shEsc(this._t('nt_hint'))}</div>
        <div class="ntnote${d.maintenance ? ' warn' : ''}"><ha-icon icon="mdi:account-wrench-outline"></ha-icon><span>${shEsc(this._t(paused))}</span></div>
        <div class="cfglist">${rows}</div></section>${this._qhCard(d)}${this._ntAlerts(d)}</div></ha-card>`;
  },

  // Settings → Notifications → Alert channels: each kind of alert of the modules turned on, sent as a persistent
  // notification, to the module's notify actions ("mobile"), both or neither. The monitoring stays on either way.
  _ntAlerts(d) {
    if (!d.alerts?.length) return '';
    var services = Object.fromEntries(d.modules.map((m) => [m.module, m.services]));
    // A module whose notifications are off sends none of its alerts, whatever their channels: its rows say so, dimmed
    var off = new Set(d.modules.filter((m) => !m.on).map((m) => m.module));
    var channel = (a, key, icon) => {
      // A channel this kind has not (a container back makes no persistent notification): its place kept, empty
      if (!(key in a.channels)) return `<span class="nach none" aria-hidden="true"><ha-icon icon="${icon}"></ha-icon><span>${shEsc(this._t(`na_${key}`))}</span></span>`;
      var on = a.channels[key];
      var empty = key === 'mobile' && !services[a.module]?.length;
      var label = this._t(`na_${key}`);
      var title = empty ? this._t('na_no_mobile') : label;
      return `<button class="nach${on ? ' on' : ''}${empty ? ' empty' : ''}" data-action="cfg_alert" data-kind="${a.kind}" data-channel="${key}" aria-pressed="${on}" title="${shEsc(title)}" aria-label="${shEsc(`${this._t(`na_${a.kind}`)} · ${label}`)}"${this._busy.na ? ' disabled' : ''}><ha-icon icon="${icon}"></ha-icon><span>${shEsc(label)}</span></button>`;
    };
    var rows = d.alerts
      .map(
        (a) => `<div class="row cfgrow narow${off.has(a.module) ? ' off' : ''}"><ha-icon icon="${SH_MODULE_ICONS[a.module]}"></ha-icon>
          <div class="who"><div class="n">${shEsc(this._t(`na_${a.kind}`))}</div><div class="s"><i class="nadot ${a.severity}"></i>${shEsc(this._tabName(a.module))}${off.has(a.module) ? ` · ${shEsc(this._t('nt_off'))}` : ''}</div></div>
          <div class="nachs">${channel(a, 'persistent', 'mdi:bell-outline')}${channel(a, 'mobile', 'mdi:cellphone-message')}</div></div>`,
      )
      .join('');
    return `<section class="cfgcard ntcard"><div class="cfgsec cfggroup"><ha-icon icon="mdi:bell-cog-outline"></ha-icon><span class="grow">${shEsc(this._t('na_title'))}</span></div>
      <div class="ntnote"><ha-icon icon="mdi:radar"></ha-icon><span>${shEsc(this._t('na_hint'))}</span></div>
      <div class="cfglist">${rows}</div>
      <div class="ntnote"><ha-icon icon="mdi:lightning-bolt-outline"></ha-icon><span>${shEsc(this._t('na_event'))}</span></div></section>`;
  },

  // A channel switched: saved at once (no reload), the matrix drawn again with what System Hub kept. One save at a
  // time for the whole matrix: two options updates in flight would let the second one reload System Hub.
  async _ntAlertToggle(kind, key) {
    var d = this._inData('nt');
    var alert = d?.alerts?.find((a) => a.kind === kind);
    if (!alert || this._busy.na) return;
    var next = !alert.channels[key];
    alert.channels[key] = next;
    this._busy.na = true;
    this._render();
    try {
      var saved = await this._hass.callWS({ type: 'system_hub/notifications_save', alerts: { [kind]: { [key]: next } } });
      d.alerts = saved.alerts;
    } catch (err) {
      alert.channels[key] = !next;
      this._toast(this._t('failed', { error: shErr(err) }));
    }
    delete this._busy.na;
    this._render();
  },

  _cfgBody(m) {
    var cfg = this._cfgState();
    if (cfg.error) {
      return `<div class="cfgbody"><span class="msg bad">${shEsc(cfg.error)}</span>
        <a class="act quiet" href="/config/integrations/integration/${SH_DOMAIN}"><ha-icon icon="mdi:cog-outline"></ha-icon>${shEsc(this._t('configure'))}</a></div>`;
    }
    if (!cfg.flow) return `<div class="cfgbody">${this._spinner(this._t('loading'))}</div>`;
    var others = (SH_SETTINGS_STEPS[m] || []).filter((s) => cfg.menu.includes(s));
    var tabs = others.length > 1
      ? `<div class="btabs cfgtabs" role="group">${others
          .map((s) => `<button class="btab${s === cfg.step ? ' on' : ''}" data-action="cfg_step" data-step="${s}" aria-pressed="${s === cfg.step}">${shEsc(this._cfgTitle(s))}</button>`)
          .join('')}</div>`
      : '';
    var description = this._l(`component.${SH_DOMAIN}.options.step.${cfg.step}.description`, cfg.flow.description_placeholders || {});
    var base = cfg.errors?.base ? this._l(`component.${SH_DOMAIN}.options.error.${cfg.errors.base}`) || cfg.errors.base : '';
    // The Purge folders: chosen in the folder picker too, which fills the form
    var browse = cfg.step === 'purge' ? this._button('pk_open', 'mdi:folder-search-outline', this._t('pg_choose'), { quiet: true, data: { origin: 'settings' } }) : '';
    return `<div class="cfgbody">${tabs}
      ${description ? `<div class="s cfgdesc">${shEsc(description)}</div>` : ''}
      <div class="cfgform" data-step="${shEsc(cfg.step)}"></div>
      ${base ? `<span class="msg bad">${shEsc(base)}</span>` : ''}
      <div class="actions">${browse}<span class="grow"></span>${this._button('cfg_close', 'mdi:close', this._t('cancel'), { quiet: true, disabled: cfg.busy })}
        ${this._button('cfg_submit', 'mdi:content-save-outline', this._t('save'), { primary: true, busy: cfg.busy })}</div>${cfg.step === 'purge' ? this._pkDialog() : ''}</div>`;
  },

  _cfgTitle(step) {
    return this._l(`component.${SH_DOMAIN}.options.step.${step}.title`) || step;
  },

  // The form of the open step, put in its place after each drawing (the same element: what is typed stays)
  _cfgMount(main) {
    var cfg = this._cfgState();
    var slot = main.querySelector('.cfgform');
    if (!slot || !cfg.flow) return;
    if (!customElements.get('ha-form')) {
      slot.textContent = this._t('loading');
      return;
    }
    var form = cfg.haForm || document.createElement('ha-form');
    if (!cfg.haForm) {
      form.addEventListener('value-changed', (ev) => {
        cfg.data = ev.detail.value;
      });
      cfg.haForm = form;
    }
    var step = cfg.step;
    form.hass = this._hass;
    form.schema = cfg.flow.data_schema || [];
    form.data = cfg.data;
    form.error = Object.fromEntries(
      Object.entries(cfg.errors || {})
        .filter(([key]) => key !== 'base')
        .map(([key, value]) => [key, this._l(`component.${SH_DOMAIN}.options.error.${value}`) || value]),
    );
    form.computeLabel = (field) => this._l(`component.${SH_DOMAIN}.options.step.${step}.data.${field.name}`) || field.name;
    form.computeHelper = (field) => this._l(`component.${SH_DOMAIN}.options.step.${step}.data_description.${field.name}`);
    form.computeError = (error) => this._l(`component.${SH_DOMAIN}.options.error.${error}`) || error;
    form.disabled = cfg.busy;
    slot.appendChild(form);
  },

  // Opens a module's section on its first step (the one Configure would show), or closes it
  async _cfgOpen(module, step) {
    var cfg = this._cfgState();
    await this._cfgAbort();
    Object.assign(cfg, { module, step: step || SH_SETTINGS_STEPS[module][0], flow: null, data: {}, errors: {}, menu: [], error: null, busy: false });
    this._render();
    var ready = await shLoadHaForm();
    if (!ready) {
      cfg.error = this._t('settings_unavailable');
      return this._render();
    }
    try {
      var menu = await this._hass.callWS({ type: 'system_hub/options_flow' });
      cfg.menu = menu.menu_options || [];
      cfg.flowId = menu.flow_id;
      await this._cfgGo(cfg.step);
    } catch (err) {
      cfg.error = this._t('failed', { error: shErr(err) });
      this._render();
    }
  },

  async _cfgGo(step) {
    var cfg = this._cfgState();
    if (!cfg.menu.includes(step)) step = cfg.menu.find((s) => (SH_SETTINGS_STEPS[cfg.module] || []).includes(s)) || step;
    // A flow goes one way: another step starts it again from its menu
    if (cfg.flow) {
      await this._cfgAbort();
      var menu = await this._hass.callWS({ type: 'system_hub/options_flow' });
      cfg.menu = menu.menu_options || [];
      cfg.flowId = menu.flow_id;
    }
    var form;
    try {
      form = await this._hass.callApi('POST', `config/config_entries/options/flow/${cfg.flowId}`, { next_step_id: step });
    } catch (err) {
      // No answer at all (the connection dropped, a proxy cut it): the flow may be gone, so one more try on a new one
      if (err?.status_code || err?.error !== 'Request error') throw err;
      await this._cfgAbort();
      var again = await this._hass.callWS({ type: 'system_hub/options_flow' });
      cfg.menu = again.menu_options || [];
      cfg.flowId = again.flow_id;
      form = await this._hass.callApi('POST', `config/config_entries/options/flow/${cfg.flowId}`, { next_step_id: step });
    }
    this._cfgShow(form);
  },

  // What the flow answered: a form (the first time, or with its errors), the settings saved, or an abort
  _cfgShow(result) {
    var cfg = this._cfgState();
    cfg.busy = false;
    if (result.type === 'form') {
      var first = !cfg.flow || cfg.step !== result.step_id;
      cfg.flow = result;
      cfg.step = result.step_id;
      cfg.errors = result.errors || {};
      if (first) {
        cfg.data = shFormData(result.data_schema);
        cfg.haForm = null;
      }
      return this._render();
    }
    if (result.type === 'create_entry') {
      this._toast(this._t('saved'));
      Object.assign(cfg, { module: null, step: null, flow: null, flowId: null, haForm: null });
      // Where notifications go is read again with the new settings
      if (this._in) delete this._in.nt;
      this._render();
      // The entry reloads with its new options: read them once it has
      setTimeout(() => this._load(), 1500);
      return;
    }
    cfg.flow = null;
    cfg.flowId = null;
    cfg.error = this._l(`component.${SH_DOMAIN}.options.abort.${result.reason}`) || result.reason || this._t('settings_unavailable');
    this._render();
  },

  async _cfgSubmit() {
    var cfg = this._cfgState();
    if (!cfg.flowId) return;
    cfg.busy = true;
    this._render();
    try {
      this._cfgShow(await this._hass.callApi('POST', `config/config_entries/options/flow/${cfg.flowId}`, shFormSubmit(cfg.data, cfg.flow?.data_schema)));
    } catch (err) {
      cfg.busy = false;
      cfg.errors = shFormErrors(err);
      this._render();
    }
  },

  async _cfgAbort() {
    var cfg = this._cfgState();
    var id = cfg.flowId;
    cfg.flowId = null;
    cfg.flow = null;
    if (id) await this._hass.callApi('DELETE', `config/config_entries/options/flow/${id}`).catch(() => {});
  },

  // The Settings tab's buttons for the sections; true when the click was one of them
  _cfgClick(button) {
    var action = button.dataset.action;
    var cfg = this._cfgState();
    if (action === 'cfg_group') {
      this._cfgMoveGroup(button.dataset.group, Number(button.dataset.dir));
      return true;
    }
    if (action === 'set_view') {
      if (cfg.module) {
        this._cfgAbort();
        Object.assign(cfg, { module: null, step: null, error: null, haForm: null });
      }
      this._setView = button.dataset.view;
      if (this._pw) Object.assign(this._pw, { edit: null, data: null, form: null, error: null });
      this._render();
      return true;
    }
    if (action === 'cfg_alert') {
      this._ntAlertToggle(button.dataset.kind, button.dataset.channel);
      return true;
    }
    if (action === 'cfg_toggle') {
      var module = button.dataset.module;
      if (cfg.module === module) {
        this._cfgAbort();
        Object.assign(cfg, { module: null, step: null, error: null, haForm: null });
        this._render();
      } else this._cfgOpen(module);
      return true;
    }
    if (action === 'cfg_step') {
      this._cfgGo(button.dataset.step).catch((err) => {
        cfg.error = this._t('failed', { error: shErr(err) });
        this._render();
      });
      return true;
    }
    if (action === 'cfg_submit') {
      this._cfgSubmit();
      return true;
    }
    if (action === 'cfg_close') {
      this._cfgAbort();
      Object.assign(cfg, { module: null, step: null, error: null, haForm: null });
      this._render();
      return true;
    }
    if (action.startsWith('open_settings')) {
      var target = action.split(':')[1];
      this._selectTab('settings');
      // Status's settings are the weekly report's
      this._setView = target === 'status' ? 'report' : 'modules';
      if (target && SH_SETTINGS_STEPS[target]) this._cfgOpen(target);
      return true;
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_SETTINGS_METHODS);

SystemHubPanel.STYLE += `
    .ntchips { display:flex; flex-wrap:wrap; gap:6px; margin-top:4px; }
    .ntchip { display:inline-flex; align-items:center; gap:6px; padding:3px 10px; border-radius:999px; font-size:13px; background:var(--secondary-background-color); color:var(--primary-text-color); }
    .ntchip ha-icon { --mdc-icon-size:16px; color:var(--secondary-text-color); }
    .ntcard { grid-column:1 / -1; }
    .ntcard .cfgsec .grow { text-transform:none; letter-spacing:0; }
    .ntnote { display:flex; align-items:center; gap:10px; padding:10px 14px; border-radius:12px; margin:0 0 10px; font-size:14px; background:var(--secondary-background-color); color:var(--secondary-text-color); }
    .ntnote ha-icon { --mdc-icon-size:20px; flex:none; }
    .ntnote.warn { color:var(--warning-color, #ffa600); }
    .cfglist.dim { opacity:.55; }
    .qhtimes { display:flex; align-items:center; gap:6px; flex:none; color:var(--secondary-text-color); }
    .qhtime { width:112px; }
    .qhtime input { font:inherit; width:100%; }
    .ntrow.off .n { color:var(--secondary-text-color); }
    .narow .s { display:flex; align-items:center; gap:6px; }
    .nadot { width:8px; height:8px; border-radius:50%; flex:none; background:var(--info-color, #039be5); }
    .nadot.warning { background:var(--warning-color, #ffa600); }
    .nadot.error { background:var(--error-color, #db4437); }
    .nachs { display:flex; gap:6px; flex:none; }
    .nach { display:inline-flex; align-items:center; gap:6px; min-width:44px; min-height:32px; padding:4px 12px; border-radius:999px; border:1px solid var(--divider-color); background:transparent; color:var(--secondary-text-color); font:inherit; font-size:13px; cursor:pointer; }
    .nach ha-icon { --mdc-icon-size:16px; }
    .nach.on { border-color:transparent; background:color-mix(in srgb, var(--primary-color) 14%, transparent); color:var(--primary-color); }
    .nach.empty { border-style:dashed; }
    .nach.on.empty { border-color:var(--divider-color); background:transparent; color:var(--secondary-text-color); }
    .narow.off > ha-icon, .narow.off .who, .narow.off .nachs { opacity:.55; }
    .nach.none { visibility:hidden; }
    .nach:disabled { opacity:.6; cursor:progress; }
    @media (max-width: 600px) { .nach span { display:none; } .narow { flex-wrap:nowrap; } }
    /* Settings as House Rules (5.0.0): a card per section, its round icon and title in bold, rows divided by a line,
       the controls on the right; where the settings live first */
    :host { --sh-indigo:#4338ca; --sh-indigo-bg:#e0e7ff; }
    :host(.contrast-dark) { --sh-indigo:#a5b4fc; --sh-indigo-bg:#312e81; }
    section.cfgcard { border:0; border-radius:16px; box-shadow:0 0 0 1px var(--divider-color, rgba(127,127,127,.2)); padding:16px 20px; gap:10px; }
    section.cfgcard > .cfgsec.cfggroup { gap:10px; min-height:40px; padding:0; text-transform:none; letter-spacing:0; color:var(--primary-text-color); --mdc-icon-size:22px; }
    section.cfgcard > .cfggroup > ha-icon:first-child { width:40px; height:40px; border-radius:50%; display:grid; place-items:center; flex:none; color:var(--sh-indigo); background:var(--sh-indigo-bg); }
    section.cfgcard > .cfggroup .grow { font-size:16px; font-weight:700; line-height:20px; }
    section.cfgcard .cfgsub, .srcsub { font-size:12px; line-height:16px; color:var(--secondary-text-color); }
    section.cfgcard .cfglist { gap:0; }
    section.cfgcard .cfglist > .cfgrow { background:none; border-radius:0; padding:12px 0; border-bottom:1px solid var(--divider-color, rgba(127,127,127,.2)); }
    section.cfgcard .cfglist:last-child > .cfgrow:last-child, section.cfgcard .cfglist:last-child > .cfgbody:last-child { border-bottom:0; }
    section.cfgcard .cfgrow > ha-icon:first-of-type { display:none; }
    section.cfgcard .cfglist > .item { background:none; border:0; border-radius:0; padding:12px 0; border-bottom:1px solid var(--divider-color, rgba(127,127,127,.2)); }
    section.cfgcard .cfglist > .item:last-child { border-bottom:0; }
    section.cfgcard .cfgform { display:flex; flex-direction:column; gap:10px; }
    section.cfgcard .cfgrow.open { background:none; }
    section.cfgcard .cfgrow .who .n { font-size:13px; font-weight:600; }
    section.cfgcard .cfgrow .who .s { color:var(--secondary-text-color); }
    .ntnote { border-radius:12px; font-size:13px; }
    .srccard { grid-column:1 / -1; }
    ha-card.rpcard + .cfgcard { margin-top:16px; }
    .srcbar { display:flex; gap:12px; align-items:center; flex-wrap:wrap; padding:12px 14px; border-radius:12px; background:var(--sh-sec); }
    .srcbar code { font:13px var(--code-font-family, ui-monospace, monospace); min-width:0; overflow:hidden; text-overflow:ellipsis; }
    .pill.srcpill { --tone:var(--sh-indigo); color:var(--sh-indigo); background:var(--sh-indigo-bg); font-weight:600; }
    .pill.srcpill.grey { --tone:var(--secondary-text-color); color:var(--secondary-text-color); background:var(--sh-sec); }
    .srcnote { padding:10px 14px; border-radius:12px; font-size:13px; background:color-mix(in srgb, var(--primary-color) 14%, transparent); display:flex; flex-direction:column; gap:4px; }
    .srcnote.bad { background:color-mix(in srgb, var(--error-color, #db4437) 14%, transparent); color:var(--error-color, #db4437); }
    /* YAML as House Rules: one line (Copy, Export, Import), the editor with its plan and Before applying beside it, the bar of the changes */
    .ymstack { display:flex; flex-direction:column; gap:16px; }
    .ymhead { display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
    .ymhead .srcsub { flex:1 1 300px; font-size:13px; line-height:18px; }
    .ymstack .ymtext { min-height:calc(100vh - 260px); background:var(--card-background-color, #fff); }
    .ymgrid { display:grid; grid-template-columns:minmax(0, 1fr) 300px; gap:16px; align-items:start; }
    .ymside { position:sticky; top:12px; display:flex; flex-direction:column; gap:16px; min-width:0; }
    .ymkeys { display:flex; flex-direction:column; gap:2px; }
    .ymkey { display:flex; align-items:baseline; gap:2px; padding:6px 8px; border:0; border-radius:8px; background:none; color:var(--primary-text-color); font:inherit; text-align:left; cursor:pointer; }
    .ymkey code { font:13px var(--code-font-family, ui-monospace, monospace); }
    .ymkey .muted { font-size:12px; }
    section.cfgcard .cfglist > .item .who .s { white-space:normal; }
    .ymkey:hover, .ymkey.on { background:var(--sh-sec); }
    .ymkey:focus-visible { outline:2px solid var(--primary-color); outline-offset:-2px; }
    @media (max-width:760px) { .ymgrid { grid-template-columns:minmax(0, 1fr); } .ymside { position:static; } section.cfgcard.ymplan { display:none; } }
    .ymstack > .savebar { margin-top:0; }
`;

// Silent devices → ESPHome (5.9.0): what is worth a look first, then every node as a tile, its details unfolded under
// its row on a click. Read from system_hub/esphome when the view is shown, kept a minute.
import { shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

export var SH_ES_ROLES = { bluetooth: 'sl_role_proxy', voice: 'es_voice', zwave: 'es_zwave', serial: 'es_serial' };
export var SH_ES_STATES = { online: ['es_online', 'good'], offline: ['es_offline', 'bad'], asleep: ['sl_zw_asleep', 'rest'], powered_off: ['pw_powered_off', 'rest'] };

// What is worth a look on a node; a node ignored in Silent devices is never named
export function shEsPoints(n) {
  if (n.ignored) return [];
  return [
    n.state === 'offline' && 'offline',
    n.slots && n.slots.used >= n.slots.total && 'slots',
    n.signal?.weak && 'weak',
    n.update && 'update',
    n.configured === false && !n.updatable && 'config',
  ].filter(Boolean);
}

export var SH_ESPHOME_METHODS = {
  _esphome() {
    this._inLoad('es', { type: 'system_hub/esphome' }, 60000, false, 'silent');
    var es = this._in?.es;
    if (!es?.data) {
      var note = es?.error ? shEsc(this._t('failed', { error: es.error })) : this._spinner(this._t('loading'));
      return `<ha-card class="note">${note}</ha-card>`;
    }
    var { nodes, builder } = es.data;
    var refresh = this._button('es_refresh', 'mdi:refresh', this._t('refresh'), { quiet: true, busy: es.busy });
    var count = (state) => {
      var n = nodes.filter((x) => x.state === state).length;
      var [label, tone] = SH_ES_STATES[state];
      return n ? this._inPill(`${this._t(label)} · ${n}`, tone === 'rest' ? '' : tone) : '';
    };
    var version = builder?.available && builder.version ? this._inPill(`Device Builder ${builder.version}`) : '';
    var bar = `<div class="actions"><div class="nbar">${['online', 'asleep', 'powered_off', 'offline'].map(count).join('')}${version}</div><span class="grow"></span>${refresh}</div>`;
    if (!nodes.length) return `${bar}<ha-card class="note">${shEsc(this._t('es_none'))}</ha-card>`;
    return `${bar}${this._esHealth(nodes, builder)}${this._esNodes(nodes)}`;
  },

  // The findings, the worst first, each with the way to it
  _esHealth(nodes, builder) {
    var having = (point) => nodes.filter((n) => shEsPoints(n).includes(point));
    var names = (list) => list.map((n) => n.name).join(' · ');
    var see = (list) => (list.length === 1 ? this._button('es_see', 'mdi:arrow-down', this._t('es_see'), { quiet: true, data: { node: list[0].entry_id } }) : '');
    var view = (id, icon) => this._button('sl_view', icon, this._t(id === 'firmware' ? 'fw_view' : `sl_view_${id}`), { quiet: true, data: { view: id } });
    var offline = having('offline');
    var slots = having('slots');
    var weak = having('weak');
    var updates = having('update');
    // Installed from the Firmware view when its update entity is on; Home Assistant adds the one of Device Builder off
    var ready = updates.filter((n) => n.installable);
    var off = updates.filter((n) => !n.installable);
    var updatesSub = [names(ready), off.length ? this._t('es_h_updates_s', { names: names(off) }) : ''].filter(Boolean).join(' · ');
    var config = having('config');
    var bluetooth = this._slNets().includes('bluetooth');
    var rows = [
      offline.length && this._inRow('mdi:lan-disconnect', shEsc(this._t('es_h_offline', { n: offline.length })), shEsc(offline.map((n) => this._esSince(n)).join(' · ')), 'bad', see(offline)),
      builder && !builder.available && this._inRow('mdi:alert-circle-outline', shEsc(this._t('es_h_builder')), shEsc(this._t('es_h_builder_s')), 'warn'),
      slots.length && this._inRow('mdi:bluetooth', shEsc(this._t('es_h_slots', { n: slots.length })), shEsc(names(slots)), 'warn', bluetooth ? view('bluetooth', 'mdi:bluetooth') : ''),
      weak.length && this._inRow('mdi:wifi-strength-1-alert', shEsc(this._t('sl_h_weak_devices', { n: weak.length })), shEsc(weak.map((n) => `${n.name} (${this._esSignal(n)})`).join(' · ')), 'warn', see(weak)),
      updates.length && this._inRow('mdi:package-up', shEsc(this._t('es_h_updates', { n: updates.length })), shEsc(updatesSub), 'info', ready.length ? view('firmware', 'mdi:chip') : see(updates)),
      config.length && this._inRow('mdi:file-document-outline', shEsc(this._t('es_h_config', { n: config.length })), shEsc(`${names(config)} · ${this._t('es_h_config_s')}`), 'info', see(config)),
    ].filter(Boolean);
    return this._scList('mdi:heart-pulse', this._t('es_health'), rows.length ? String(rows.length) : '', rows.join('') || this._inRow('mdi:check-circle-outline', shEsc(this._t('sl_h_ok')), '', 'good'));
  },

  _esSince(n) {
    return n.heard ? `${n.name} (${this._rel(n.heard)})` : n.name;
  },

  _esSignal(n) {
    return n.signal ? (n.signal.kind === 'lqi' ? `LQI ${n.signal.value}` : `${n.signal.value} dBm`) : '';
  },

  // How long a node has been running: "12 days", "3 hours"
  _esUp(iso) {
    var secs = iso ? (Date.now() - new Date(iso).getTime()) / 1000 : Number.NaN;
    if (!(secs >= 0)) return '';
    var [value, unit] = secs < 3600 ? [secs / 60, 'minute'] : secs < 48 * 3600 ? [secs / 3600, 'hour'] : [secs / 86400, 'day'];
    return new Intl.NumberFormat(this._hass?.locale?.language || this._hass?.language || undefined, { style: 'unit', unit, unitDisplay: 'long' }).format(Math.floor(value));
  },

  _esRoles(n) {
    var slots = n.slots ? this._t('sl_net_slots', n.slots) : '';
    var roles = n.roles.map((r) => this._t(SH_ES_ROLES[r]) + (r === 'bluetooth' && slots ? ` (${slots})` : ''));
    return [...roles, n.deep_sleep ? this._t('es_sleep') : ''].filter(Boolean).join(' · ');
  },

  // Every node, those offline first; the details of the one picked follow its tile and take the next whole row
  _esNodes(nodes) {
    var tests = { all: () => true, todo: (n) => shEsPoints(n).length > 0, proxies: (n) => n.roles.some((r) => r !== 'voice') };
    var filter = tests[this._esFilter] ? this._esFilter : 'all';
    var labels = { all: 'fw_net_all', todo: 'es_todo', proxies: 'es_proxies' };
    var chips = Object.keys(tests)
      .map((key) => `<button class="seg${key === filter ? ' active' : ''}" data-action="es_filter" data-value="${key}" aria-pressed="${key === filter}">${shEsc(this._t(labels[key]))} <span class="muted">${nodes.filter(tests[key]).length}</span></button>`)
      .join('');
    var tiles = nodes.filter(tests[filter]).map((n) => this._esTile(n)).join('');
    var body = `<div class="segs scsegs esfilter" role="group">${chips}</div><div class="estiles">${tiles}</div>`;
    return this._scList('mdi:chip', this._t('es_nodes'), String(nodes.length), tiles ? body : `<div class="segs scsegs esfilter" role="group">${chips}</div>${this._inRow('mdi:check-circle-outline', shEsc(this._t('sl_h_ok')), '', 'good')}`, shEsc(this._t('es_note')));
  },

  _esTile(n) {
    var open = this._esPick === n.entry_id;
    var [label, tone] = SH_ES_STATES[n.state];
    var state = n.state === 'online' || !n.heard ? this._t(label) : `${this._t(label)} · ${this._rel(n.heard)}`;
    var version = n.update ? `${shEsc(n.update.installed || n.version || '—')} <span class="fwarrow">→</span> <b>${shEsc(n.update.latest || '—')}</b>` : shEsc(n.version || '—');
    var live = [this._esSignal(n), this._esUp(n.up_since)].filter(Boolean).join(' · ');
    var icon = n.state === 'asleep' ? 'mdi:sleep' : n.state === 'powered_off' ? 'mdi:power-plug-off-outline' : 'mdi:chip';
    var tile = `<button class="estile${open ? ' on' : ''}" data-action="es_pick" data-node="${shEsc(n.entry_id)}" aria-expanded="${open}">
      <span class="fwhead"><span class="fwico ${tone}"><ha-icon icon="${icon}"></ha-icon></span><span class="eswho"><span class="n">${shEsc(n.name)}</span><span class="esst ${tone}">${shEsc(state)}</span></span></span>
      <span class="s">${shEsc([n.area, this._esRoles(n)].filter(Boolean).join(' · ') || n.hardware || ' ')}</span><span class="fwver">${version}</span><span class="s">${shEsc(live || ' ')}</span></button>`;
    return open ? tile + this._esDetail(n) : tile;
  },

  _esDetail(n) {
    var none = this._t('es_no_sensor');
    var online = n.state === 'online';
    var api = { encrypted: ['es_encrypted', ''], password: ['es_password', 'warn'], plain: ['es_plain', 'warn'] }[n.api];
    var compiled = n.compiled && !Number.isNaN(new Date(n.compiled).getTime()) ? this._day(n.compiled) : n.compiled;
    var facts = [
      [this._t('es_hardware'), n.hardware],
      ['ESPHome', n.version],
      [this._t('es_compiled'), compiled],
      [this._t('es_project'), n.project],
      [this._t('sl_net_role'), this._esRoles(n), n.slots && n.slots.used >= n.slots.total ? 'warn' : ''],
      [this._t('es_subs'), n.sub_devices || ''],
      [this._t('es_signal'), online ? this._esSignal(n) || none : '', n.signal?.weak ? 'bad' : ''],
      [this._t('es_since'), online ? this._esUp(n.up_since) || none : ''],
      ['API', this._t(api[0]), api[1]],
      ['Device Builder', n.configured === null ? '' : this._t(n.configured ? 'es_found' : 'es_missing'), n.configured === false && !n.updatable ? 'warn' : ''],
    ].filter(([, v]) => v);
    var logs = online && this._tabs().includes('logs') ? this._button('es_logs', 'mdi:text-box-outline', this._t('es_logs'), { quiet: true, data: { node: n.entry_id } }) : '';
    var device = n.device_id ? this._inLink(`/config/devices/device/${encodeURIComponent(n.device_id)}`, 'mdi:open-in-new', this._t('open_device')) : '';
    return `<div class="esdetail" role="group" aria-label="${shEsc(n.name)}"><div class="n">${shEsc(n.name)}</div>
      <dl>${facts.map(([k, v, tone]) => `<div><dt>${shEsc(k)}</dt><dd${tone ? ` class="${tone}"` : ''}>${shEsc(v)}</dd></div>`).join('')}</dl><div class="esacts">${logs}${device}</div></div>`;
  },

  _esClick(button, action) {
    var node = button.dataset.node;
    if (action === 'es_refresh') return this._inLoad('es', { type: 'system_hub/esphome' }, 0, true, 'silent');
    if (action === 'es_filter') {
      this._esFilter = button.dataset.value;
      return this._render();
    }
    if (action === 'es_pick') {
      this._esPick = this._esPick === node ? null : node;
      return this._render();
    }
    if (action === 'es_see') {
      this._esPick = node;
      this._esFilter = null;
      this._render();
      this._onceDrawn(() => this.shadowRoot?.querySelector('.estile.on')?.scrollIntoView?.({ block: 'center' }));
      return;
    }
    if (action === 'es_logs') {
      // Logs → Debug sessions, on this device: the duration is still to choose
      this._goTab('logs');
      this._dbgKind = 'esphome';
      this._draft.dbg_esp = node;
      return this._render();
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_ESPHOME_METHODS);

SystemHubPanel.STYLE += `
    .esfilter { align-self:flex-start; margin:0 0 6px; }
    .estiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(min(100%, 260px), 1fr)); grid-auto-flow:row dense; gap:12px; }
    .estile { display:flex; flex-direction:column; align-items:stretch; gap:6px; padding:12px 14px; border:2px solid transparent; border-radius:14px; background:var(--secondary-background-color);
      color:var(--primary-text-color); font:inherit; text-align:left; cursor:pointer; min-width:0; }
    .estile:hover { background:color-mix(in srgb, var(--primary-color) 8%, var(--secondary-background-color)); }
    .estile.on { border-color:var(--primary-color); }
    .estile:focus-visible { outline:2px solid var(--primary-color); outline-offset:2px; }
    .estile > .s { min-height:1.3em; font-size:12.5px; line-height:1.3; color:var(--secondary-text-color); overflow-wrap:anywhere; }
    .estile .fwver { font-size:13px; }
    .eswho { display:flex; flex-direction:column; min-width:0; }
    .eswho .n { font-weight:500; overflow-wrap:anywhere; }
    .esst { font-size:12.5px; color:var(--secondary-text-color); }
    .estile .esst.bad, .esdetail dd.bad { color:var(--error-color, #db4437); font-weight:500; }
    .esdetail dd.warn { font-weight:500; text-decoration:underline; text-decoration-color:var(--warning-color, #ffa600); text-decoration-thickness:2px; text-underline-offset:3px; }
    .fwico.bad { background:color-mix(in srgb, var(--error-color, #db4437) 18%, transparent); color:var(--error-color, #db4437); }
    .fwico.rest { background:color-mix(in srgb, var(--secondary-text-color) 16%, transparent); color:var(--secondary-text-color); }
    .esdetail { grid-column:1 / -1; padding:14px 16px; border:1px solid var(--primary-color); border-radius:14px; background:color-mix(in srgb, var(--primary-color) 5%, var(--card-background-color, #fff)); }
    .esdetail > .n { font-size:16px; font-weight:500; }
    .esdetail dl { display:grid; grid-template-columns:repeat(auto-fill, minmax(150px, 1fr)); gap:12px 16px; margin:12px 0; }
    .esdetail dt { font-size:12px; color:var(--secondary-text-color); }
    .esdetail dd { margin:2px 0 0; font-size:13.5px; overflow-wrap:anywhere; }
    .esacts { display:flex; gap:8px; flex-wrap:wrap; }
`;

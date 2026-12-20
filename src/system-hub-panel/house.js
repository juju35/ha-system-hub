// Devices → House: the home drawn floor by floor (Plan, a floor zoomed with its chips), or as a list (List), each
// device a round mark by what it is and how it does: unreachable (dashed, a cross), battery low (a dot), hub (double
// ring), disabled (dotted). A device picked shows how it connects, what uses it, and what depends on it. The devices
// with no area are Put away (Ranger) from a list of the areas. Read from system_hub/house, at most once a minute.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

export var SH_HOUSE_KIND_ICONS = {
  camera: 'mdi:cctv',
  lock: 'mdi:lock-outline',
  vacuum: 'mdi:robot-vacuum',
  mower: 'mdi:robot-mower-outline',
  speaker: 'mdi:speaker',
  tv: 'mdi:television',
  thermostat: 'mdi:thermostat',
  water_heater: 'mdi:water-boiler',
  cover: 'mdi:window-shutter',
  light: 'mdi:lightbulb-outline',
  fan: 'mdi:fan',
  siren: 'mdi:bullhorn-outline',
  alarm: 'mdi:shield-home-outline',
  leak: 'mdi:water-outline',
  smoke: 'mdi:smoke-detector-outline',
  door: 'mdi:door',
  window: 'mdi:window-closed-variant',
  motion: 'mdi:motion-sensor',
  plug: 'mdi:power-socket-eu',
  thermometer: 'mdi:thermometer',
  meter: 'mdi:flash-outline',
  phone: 'mdi:cellphone',
  button: 'mdi:gesture-tap-button',
  sensor: 'mdi:leak',
  device: 'mdi:chip',
};
var SH_HOUSE_TONES = { unknown: 'info', unreachable: 'bad', battery: 'warn', hub: 'info', ok: '', ignored: '', disabled: '' };

export var SH_HOUSE_METHODS = {
  // "1 device" / "{n} devices": the key's _one string for one
  _hsN(key, n, vars = {}) {
    return this._t(n === 1 ? `${key}_one` : key, { n, ...vars });
  },

  _hsLoad(force) {
    this._inLoad('hs', { type: 'system_hub/house' }, 60000, force, 'house');
  },

  // Every device with where it is: [device, floor or null, area or null]
  _hsAll(d) {
    var out = [];
    for (var f of d.floors) for (var a of f.areas) for (var dev of a.devices) out.push([dev, f, a]);
    for (var a2 of d.loose) for (var dev2 of a2.devices) out.push([dev2, null, a2]);
    for (var dev3 of d.no_area) out.push([dev3, null, null]);
    return out;
  },

  _hsMatch(dev, area) {
    var q = (this._draft.hs_q || '').trim().toLowerCase();
    return !q || [dev.name, dev.integration, area?.name].some((s) => s && s.toLowerCase().includes(q));
  },

  _hsMark(dev, withName = false) {
    var tone = SH_HOUSE_TONES[dev.status];
    var badge = dev.status === 'unreachable' ? '<span class="hsbadge bad">×</span>' : dev.status === 'battery' ? '<span class="hsbadge warn">!</span>' : dev.status === 'unknown' ? '<span class="hsbadge">?</span>' : '';
    var picked = this._hsPick === dev.id ? ' picked' : '';
    var status = this._t(`hs_status_${dev.status}`);
    var label = `${dev.name} · ${status}`;
    var mark = `<span class="hsdot ${dev.status}${tone ? ` ${tone}` : ''}${picked}"><ha-icon icon="${SH_HOUSE_KIND_ICONS[dev.kind] || 'mdi:chip'}"></ha-icon>${badge}</span>`;
    if (!withName) return `<button class="hsmark" data-action="hs_pick" data-id="${shEsc(dev.id)}" title="${shEsc(label)}" aria-label="${shEsc(label)}">${mark}</button>`;
    var sub = dev.status === 'battery' && typeof dev.battery === 'number' ? this._t('hs_battery_at', { n: Math.round(dev.battery) }) : dev.status === 'ok' ? '' : status;
    return `<button class="hschip${picked}" data-action="hs_pick" data-id="${shEsc(dev.id)}" aria-label="${shEsc(label)}">${mark}<span class="who"><span class="n">${shEsc(dev.name)}</span>${sub ? `<span class="s">${shEsc(sub)}</span>` : ''}</span></button>`;
  },

  // A room: its name, its count, the first problem in words, its devices (marks, or chips when zoomed)
  _hsRoom(area, zoomed) {
    var devices = area.devices.filter((dev) => this._hsMatch(dev, area));
    var worst = devices.find((dev) => dev.status === 'unreachable') || devices.find((dev) => dev.status === 'battery');
    var tone = worst ? SH_HOUSE_TONES[worst.status] : '';
    var problem = worst ? `<div class="hsprob">${shEsc(this._t(`hs_status_${worst.status}`))} : ${shEsc(worst.name)}</div>` : '';
    var count = zoomed ? this._hsN('hs_n_devices', devices.length) : String(devices.length);
    var marks = devices.map((dev) => this._hsMark(dev, zoomed)).join('');
    return `<div class="hsroom${tone ? ` ${tone}` : ''}"><div class="hsrhead"><ha-icon icon="${shEsc(area.icon || 'mdi:texture-box')}"></ha-icon><span class="grow">${shEsc(area.name)}</span><span class="muted">${shEsc(count)}</span></div>${problem}<div class="hsmarks">${marks || `<span class="muted">${shEsc(this._t('hs_room_empty'))}</span>`}</div></div>`;
  },

  _hsPlan(d) {
    var zoom = this._hsZoom;
    var floor = zoom && zoom !== '_loose' ? d.floors.find((f) => f.id === zoom) : null;
    if (floor) {
      var n = floor.areas.reduce((sum, a) => sum + a.devices.length, 0);
      return `<div class="hshead"><b>${shEsc(floor.name)}</b><span class="muted">${shEsc(this._t('hs_floor_sum', { rooms: floor.areas.length, n }))}</span></div>
        <div class="hshouse zoomed"><div class="hsrooms">${floor.areas.map((a) => this._hsRoom(a, true)).join('') || `<span class="muted">${shEsc(this._t('hs_floor_empty'))}</span>`}</div></div>`;
    }
    if (zoom === '_loose') return `<div class="hsout zoomed"><div class="hsrooms">${d.loose.map((a) => this._hsRoom(a, true)).join('')}</div></div>`;
    var floors = d.floors
      .map((f) => {
        var n = f.areas.reduce((sum, a) => sum + a.devices.length, 0);
        return `<div class="hsfloor"><button class="hsfname" data-action="hs_zoom" data-id="${shEsc(f.id)}"><b>${shEsc(f.name)}</b><span class="muted">${shEsc(this._hsN('hs_n_devices', n))}</span></button>
          <div class="hsrooms">${f.areas.map((a) => this._hsRoom(a, false)).join('') || `<span class="muted">${shEsc(this._t('hs_floor_empty'))}</span>`}</div></div>`;
      })
      .join('');
    // The roof, as the mockup: tiled, its ridge outlined, a chimney and a round window under the ridge
    var roof = `<div class="hsroof" aria-hidden="true"><span class="hschim"></span><svg viewBox="0 0 640 96" preserveAspectRatio="none">
      <path d="M0 96 L320 8 L640 96 Z" class="hsrfill"/><path d="M70 76 L570 76 M140 57 L500 57 M210 38 L430 38" class="hsrtile"/>
      <path d="M0 96 L320 8 L640 96" class="hsredge"/></svg><svg class="hsrwin" viewBox="0 0 30 30"><circle cx="15" cy="15" r="12"/><path d="M15 4 V26 M4 15 H26"/></svg></div>`;
    var house = d.floors.length ? `${roof}<div class="hshouse">${floors}</div>` : '';
    var loose = d.loose.length ? `<div class="hsout"><button class="hsfname" data-action="hs_zoom" data-id="_loose"><b>${shEsc(this._t(d.floors.length ? 'hs_outside' : 'hs_rooms'))}</b></button><div class="hsrooms">${d.loose.map((a) => this._hsRoom(a, false)).join('')}</div></div>` : '';
    var nowhere = d.no_area.filter((dev) => this._hsMatch(dev, null));
    // The devices with no area: one line — how many, those with a problem in words, Put away (the list, where each
    // has its row); the marks of a whole house that is not set up yet would fill the screen
    var count = (status) => nowhere.filter((dev) => dev.status === status).length;
    var parts = ['unreachable', 'battery']
      .filter((status) => count(status))
      .map((status) => this._inPill(`${count(status)} · ${this._t(`hs_status_${status}`)}`, SH_HOUSE_TONES[status]))
      .join('');
    var none = nowhere.length
      ? `<div class="hsnone"><ha-icon icon="mdi:map-marker-question-outline"></ha-icon><b>${shEsc(this._t('hs_no_area_n', { n: nowhere.length }))}</b>${parts}<span class="grow muted hsnonehint">${shEsc(this._t('hs_no_area_hint'))}</span>${this._button('hs_view', 'mdi:map-marker-outline', this._t('hs_put_away'), { quiet: true, data: { view: 'list', watch: '', only: 'none' } })}</div>`
      : '';
    var hint = d.floors.length ? `<div class="scnote">${shEsc(this._t('hs_plan_hint'))}</div>` : `<div class="scnote">${shEsc(this._t('hs_no_floor'))}</div>`;
    return `${hint}${house}${loose}${none}`;
  },

  // The areas to put a device in; one only deduced from its entities comes first, to confirm it in the registry
  _hsPutAway(dev, areas, guess = '') {
    var options = areas.map((a) => `<option value="${shEsc(a.id)}">${shEsc(a.id === guess ? this._t('hs_confirm_area', { name: a.name }) : a.name)}</option>`).join('');
    return `<select class="hsput" data-draft="hs_area" data-id="${shEsc(dev.id)}" aria-label="${shEsc(this._t('hs_put_away'))}"><option value="">${shEsc(this._t('hs_put_away'))}…</option>${options}</select>`;
  },

  _hsList(d) {
    var watch = this._hsWatch !== false;
    var all = this._hsAll(d).filter(([dev, , area]) => this._hsMatch(dev, area));
    var only = this._hsOnly === 'none';
    var shown = all.filter(([dev, , area]) => (only ? !area || dev.area_inferred : !watch || !area || dev.area_inferred || ['unreachable', 'battery', 'unknown'].includes(dev.status)));
    var areas = [...d.floors.flatMap((f) => f.areas), ...d.loose];
    var names = Object.fromEntries(this._hsAll(d).map(([dev]) => [dev.id, dev.name]));
    var groups = new Map();
    for (var [dev, floor, area] of shown) {
      var key = area ? area.id : '_none';
      if (!groups.has(key)) groups.set(key, { title: area ? [floor?.name, area.name].filter(Boolean).join(' › ') : this._t('hs_no_area'), items: [] });
      groups.get(key).items.push(dev);
    }
    var filter = only
      ? `<span class="pill info">${shEsc(this._t('hs_no_area'))}</span>${this._button('hs_view', 'mdi:close', this._t('hs_show_all'), { quiet: true, data: { view: 'list' } })}`
      : `<label class="hscheck"><input type="checkbox" data-action="hs_watch"${watch ? ' checked' : ''}>${shEsc(this._t('hs_watch_only'))}</label>`;
    var bar = `<div class="actions hsbar">${filter}<span class="muted">${shEsc(this._t('hs_n_of', { n: shown.length, total: all.length }))}</span></div>`;
    var body = [...groups.values()]
      .map((g) => {
        var rows = g.items
          .map((dev) => {
            var tone = SH_HOUSE_TONES[dev.status];
            var sub = [dev.integration && this._integrationName(dev.integration), dev.via && names[dev.via] && this._t('hs_via', { name: names[dev.via] })].filter(Boolean).join(' · ');
            var end = dev.area_inferred || !dev.area_id || !areas.some((a) => a.id === dev.area_id) ? this._hsPutAway(dev, areas, dev.area_inferred ? dev.area_id : '') : dev.status === 'ok' ? '' : this._inPill(dev.status === 'battery' && typeof dev.battery === 'number' ? `${this._t('hs_status_battery')} · ${Math.round(dev.battery)} %` : this._t(`hs_status_${dev.status}`), tone);
            return `<div class="item hsrow${tone ? ` ${tone}` : ''}">${this._hsMark(dev)}<div class="who" data-action="hs_pick" data-id="${shEsc(dev.id)}"><div class="n">${shEsc(dev.name)}</div><div class="s">${shEsc(sub)}</div></div>${end}</div>`;
          })
          .join('');
        return `<div class="hsgroup"><b>${shEsc(g.title)}</b><span class="muted">${g.items.length}</span></div>${rows}`;
      })
      .join('');
    return `${bar}${body || this._inRow('mdi:check-circle-outline', '', shEsc(this._t('hs_nothing_to_watch')))}<div class="scnote">${shEsc(this._t('hs_list_note'))}</div>`;
  },

  // The device picked: what is wrong in words, its entities with their state, how it connects, what uses it and, for
  // a hub, what depends on it. As the mockup, in the column beside the plan (side); in a dialog on a narrow screen
  _hsDialog(side) {
    if (!this._hsPick) return '';
    this._inLoad(`hs_dev:${this._hsPick}`, { type: 'system_hub/house_device', device_id: this._hsPick }, 60000, false, 'house');
    var cur = this._in?.[`hs_dev:${this._hsPick}`];
    var d = cur?.data;
    var frame = (body) =>
      side
        ? `<ha-card class="hsdlg hsside" role="region" aria-labelledby="hs-title">${body}</ha-card>`
        : `<div class="ha-backdrop" data-action="hs_close"></div><div class="hsdlg" role="dialog" aria-modal="true" aria-labelledby="hs-title">${body}</div>`;
    var close = `<button class="hsx" data-action="hs_close" aria-label="${shEsc(this._t('hs_close'))}"><ha-icon icon="mdi:close"></ha-icon></button>`;
    if (!d) return frame(`<div class="hsdhead"><span class="grow" id="hs-title"></span>${close}</div><div class="scnote">${cur?.error ? shEsc(this._t('failed', { error: cur.error })) : this._spinner(this._t('loading'))}</div>`);
    var tone = SH_HOUSE_TONES[d.status];
    var icon = SH_HOUSE_KIND_ICONS[d.kind] || 'mdi:chip';
    var what = [d.manufacturer, d.model, d.sw_version && `v${String(d.sw_version).split(' ')[0]}`, d.integration && this._integrationName(d.integration)].filter(Boolean).join(' · ');
    var where = [d.floor, d.area].filter(Boolean).join(' › ') || this._t('hs_no_area');
    var meta = [
      d.ip ? `<a class="hschipf" href="${shEsc(/^https?:\/\//i.test(d.ip) ? d.ip : `http://${d.ip}`)}" target="_blank" rel="noopener">${shEsc(d.ip)}</a>` : '',
      d.mac ? `<button class="hschipf" data-action="hs_inv_copy" data-copy="${shEsc(d.mac)}">${shEsc(d.mac)}</button>` : '',
      d.temp != null ? `<span class="hschipf">${shEsc(this._invTempText(d.temp))}</span>` : '',
      d.added ? `<span class="hschipf">${shEsc(this._t('hs_col_added'))}: ${shEsc(new Date(d.added).toLocaleDateString(this._hass?.language || 'en'))}</span>` : '',
    ].filter(Boolean);
    var metaBar = meta.length ? `<div class="actions hsmeta">${meta.join('')}</div>` : '';
    var docs = this._invDocs();
    var devNote = docs.notes?.[d.id]?.t || '';
    var devPhotos = docs.photos?.[d.id] || [];
    var devDocs = this._invManualDocs(d);
    var docRow = `<div class="hstitle">${shEsc(this._t('hs_doc_title'))}</div>
      ${devNote ? `<div class="scnote">${shEsc(devNote)}</div>` : ''}
      ${devPhotos.length ? `<div class="actions hsbar">${devPhotos.slice(0, 4).map((p) => `<img class="hsthumb" src="${shEsc(p.url)}" alt="">`).join('')}</div>` : ''}
      <div class="actions hsbar">
        ${this._button('hs_inv_note', 'mdi:note-edit-outline', this._t('hs_col_note'), { quiet: true, data: { id: d.id } })}
        ${this._button('hs_inv_gallery', 'mdi:image-multiple-outline', `${this._t('hs_col_photos')}${devPhotos.length ? ` (${devPhotos.length})` : ''}`, { quiet: true, data: { id: d.id } })}
        ${this._button('hs_inv_docs', 'mdi:book-open-page-variant-outline', `${this._t('hs_doc_title')}${devDocs.length ? ` (${devDocs.length})` : ''}`, { quiet: true, data: { id: d.id } })}
        ${!d.ip || d.ip_manual || d.ip_stale ? this._button('hs_inv_ip', 'mdi:ip-network-outline', this._t('hs_col_ip'), { quiet: true, data: { id: d.id } }) : ''}
      </div>`;
    var list = d.entity_list || [];
    var down = list.filter((e) => e.state === 'unavailable');
    var latest = down.map((e) => e.since).filter(Boolean).sort().pop();
    var problems = {
      unreachable: ['mdi:lan-disconnect', this._hsN('hs_problem_unreachable', d.entities, { since: this._ago(latest) })],
      battery: ['mdi:battery-low', this._t('hs_problem_battery', { n: typeof d.battery === 'number' ? Math.round(d.battery) : '?' })],
      disabled: ['mdi:cancel', this._t('hs_problem_disabled', { by: d.disabled_by || '' })],
      ignored: ['mdi:eye-off-outline', this._t('hs_problem_ignored', { cleanup: this._tabName('orphans'), sentinel: this._tabName('watchdog'), silent: this._tabName('silent') })],
      hub: ['mdi:hub-outline', this._hsN('hs_problem_hub', d.below.length)],
      unknown: ['mdi:help-circle-outline', this._t('hs_status_unknown')],
      ok: ['mdi:check-circle-outline', this._t('hs_problem_ok')],
    };
    var [pIcon, pText] = problems[d.status] || problems.ok;
    var problem = `<div class="hsprobbox ${tone || 'good'}"><ha-icon icon="${pIcon}"></ha-icon><div><b>${shEsc(this._t(`hs_status_${d.status}`))}</b><div>${shEsc(pText)}</div></div></div>`;
    var value = (e) => (e.state == null ? '—' : e.state === 'unavailable' ? this._t('hs_status_unreachable') : `${e.state}${e.unit ? ` ${e.unit}` : ''}`);
    var rule = this._state.watchdog?.power_cycles?.some((cycle) => cycle.device_id === d.id)
      ? this._button('hs_rule', 'mdi:cog', this._tabName('watchdog'), { quiet: true, data: { id: d.id } }) : '';
    var entities = list.length
      ? `<div class="hstitle">${shEsc(this._hsN('hs_n_entities', d.entities))}</div><div class="hsents">${list
          .map((e) => `<div class="hsent${e.state === 'unavailable' ? ' bad' : ''}" data-more="${shEsc(e.entity_id)}"><span class="grow">${shEsc(e.name)}</span><span class="hsval">${shEsc(value(e))}</span></div>`)
          .join('')}${d.entities > list.length ? `<div class="scnote">${shEsc(this._t('hs_more_entities', { n: d.entities - list.length }))}</div>` : ''}</div>`
      : '';
    var step = (s, me) => `<div class="hsstep${me ? ' me' : ''}"><span class="hsdot ${s.status} ${SH_HOUSE_TONES[s.status] || ''}"><ha-icon icon="${SH_HOUSE_KIND_ICONS[s.kind] || 'mdi:chip'}"></ha-icon></span><div class="who"><div class="n">${shEsc(s.name)}</div><div class="s">${shEsc([s.area, s.integration && this._integrationName(s.integration)].filter(Boolean).join(' · '))}</div></div></div>`;
    var chain = d.chain.length ? `<div class="hstitle">${shEsc(this._t('hs_connects'))}</div><div class="hschain">${[...d.chain.map((s) => step(s)), step(d, true)].join('')}</div>` : '';
    var how = (u) => this._t(`hs_how_${u.how}`);
    var used = d.used_by.length
      ? d.used_by.map((u) => this._inRow(u.type === 'dashboard' ? 'mdi:view-dashboard-outline' : u.type === 'script' ? 'mdi:script-text-outline' : u.type === 'scene' ? 'mdi:palette-outline' : 'mdi:robot-outline', shEsc(u.name), shEsc(`${this._t(`rf_kind1_${u.type}`)} · ${how(u)}`), '', (u.mode === 'yaml' ? this._inLink(u.path, 'mdi:open-in-new', this._t('pk_open')) : this._inLink(u.path, 'mdi:pencil-outline', this._t('rf_edit'))))).join('')
      : d.dashboards_incomplete ? '' : `<div class="scnote">${shEsc(this._t('hs_used_none'))}</div>`;
    var ifDown = d.below.length ? `<div class="hsdown warn"><ha-icon icon="mdi:alert-outline"></ha-icon><span>${shEsc(this._hsN('hs_if_down', d.below.length, { names: d.below.slice(0, 3).map((b) => b.name).join(', '), uses: d.depends }))}</span></div>` : '';
    var areas = [...(this._in?.hs?.data?.floors || []).flatMap((f) => f.areas), ...(this._in?.hs?.data?.loose || [])];
    var putAway = (!d.area || d.area_inferred) && areas.length ? this._hsPutAway({ id: d.id }, areas, d.area_inferred ? d.area_id || '' : '') : '';
    var open = this._inLink(`/config/devices/device/${encodeURIComponent(d.id)}`, 'mdi:open-in-new', this._t('hs_open_device'));
    var explore = this._button('hs_dep', 'mdi:source-branch', this._t('hs_view_dependencies'), { quiet: true, data: { id: 'device:' + d.id } });
    return frame(`<div class="hsdhead"><span class="hsdot ${d.status}${tone ? ` ${tone}` : ''}"><ha-icon icon="${icon}"></ha-icon></span><div class="who grow"><div class="n" id="hs-title">${shEsc(d.name)}</div><div class="s">${shEsc(what)}</div><div class="s">${shEsc(where)}</div>${metaBar}</div>${close}</div>
      <div class="hsdbody">${problem}${this._tsSection(d)}${docRow}${entities}${chain}${this._ouHistory(d.id)}<div class="hstitle">${shEsc(this._t('hs_used_by', { n: d.used_by.length }))}</div>${used}${ifDown}${this._hsImpact(d)}</div>
      <div class="actions hsdfoot">${explore}${rule}${putAway}<span class="grow"></span>${open}</div>`);
  },


  _hsImpact(d) {
    var warning = d.dashboards_incomplete ? this._inPill(`${this._t('rf_kind1_dashboard')} · ${this._t('rf_check_incomplete')}`, 'warn') : '';
    if (!d.below.length) return warning;
    var children = new Map(d.below.map((item) => [item.id, item]));
    var pick = (id) => {
      var child = children.get(id);
      if (!child) return '';
      return `<button class="hschipf" data-action="hs_pick" data-id="${shEsc(id)}">${shEsc(child.name)}${child.area ? ` · ${shEsc(child.area)}` : ''}</button>`;
    };
    var links = [];
    for (var ref of d.impact || []) {
      var direct = ref.devices.map(pick).join('');
      var area = ref.areas.map(pick).join('');
      var type = this._t(`rf_kind1_${ref.type}`);
      var open = this._inLink(ref.path, 'mdi:open-in-new', type);
      links.push(`<div class="hsimpact"><div class="actions"><b class="grow">${shEsc(ref.name)}</b>${open || shEsc(type)}</div>
        ${direct ? `<div class="actions">${direct}</div>` : ''}
        ${area ? `<div class="actions"><span class="muted">${shEsc(this._t('rf_check_review'))} · ${shEsc(this._t('hs_how_area'))}</span>${area}</div>` : ''}</div>`);
    }
    var branch = this._button('hs_branch', 'mdi:lan', this._t('hs_branch'), { quiet: true, data: { id: d.id } });
    return `<div class="actions"><b class="grow">${shEsc(this._t('hs_impact'))}</b>${branch}</div>
      <div class="actions">${d.below.map((child) => pick(child.id)).join('')}</div>${warning}${links.join('')}`;
  },

  _hsSeconds() {
    var seconds = Number(this._draft.hs_net_seconds);
    try {
      if (!seconds) seconds = Number(localStorage.getItem('system_hub.house.window'));
    } catch { /* Storage is optional. */ }
    return [15, 30, 60, 120, 300].includes(seconds) ? seconds : 60;
  },

  async _hsReadRoutes(net) {
    if (this._hsReading || !['zigbee', 'zwave', 'z2m', 'matter'].includes(net)) return;
    this._hsReading = true;
    delete this._messages.hs_routes;
    this._render();
    try {
      var devices = await this._hass.callWS({ type: 'config/device_registry/list' });
      this._slReg = { devices };
      await this._slNetLoad(net, true);
    } catch (err) {
      this._messages.hs_routes = { tone: 'bad', text: this._t('sl_net_failed', { error: shErr(err) }) };
    } finally {
      this._hsReading = false;
      if (this._tab === 'house') this._render();
    }
  },

  async _hsRule(id) {
    if (!this._state.watchdog?.power_cycles?.some((rule) => rule.device_id === id)) return;
    this._goTab('settings');
    this._setView = 'modules';
    var step = 'watchdog_edit_power_cycle';
    await this._cfgOpen('watchdog', step);
    var cfg = this._cfgState();
    if (this._tab !== 'settings' || cfg.module !== 'watchdog' || cfg.flow?.step_id !== step || cfg.error) return;
    // Only advance the device selection. Saving the actual rule always requires user input.
    cfg.data = { device_id: id };
    await this._cfgSubmit();
    this.shadowRoot?.querySelector('[data-row-tab="watchdog"]')?.scrollIntoView({ block: 'center' });
  },

  // Each room has a strip below each row of icons and a gutter on the right.
  // Cross-floor links use the outside margin so they never pass through an icon.
  _hsMap(rows, visible, hops, children, neighbors) {
    var floors = new Map();
    var totals = new Map();
    var colors = new Map([['Zigbee', '#df9b13'], ['Matter', '#9671ed'], ['Thread', '#9671ed'], ['Z-Wave', '#3996d9'], ['Bluetooth', '#13a6b0'], ['Wi-Fi', '#1ca779'], ['Ethernet', '#7086ac'], ['MQTT', '#ce6d98']]);
    var color = (name) => colors.get(name) || '#88929d';
    var network = (dev) => dev.protocols?.find((p) => !['Matter', 'MQTT'].includes(p)) || dev.protocols?.[0] || '';
    for (var [dev, floor, area] of rows) {
      if (!visible.has(dev.id)) continue;
      if (!floors.has(floor)) floors.set(floor, new Map());
      var rooms = floors.get(floor);
      if (!rooms.has(area)) rooms.set(area, []);
      rooms.get(area).push(dev);
      var key = network(dev);
      if (!totals.has(key)) totals.set(key, { count: 0, weak: 0, measured: 0, oldest: Infinity });
      var info = totals.get(key);
      info.count++;
      if (dev.signal) {
        info.measured++;
        if (dev.signal.weak) info.weak++;
        var stamp = Date.parse(dev.signal.reported);
        if (Number.isFinite(stamp)) info.oldest = Math.min(info.oldest, stamp);
      }
    }
    var available = Math.max(260, (this.clientWidth || 1080) - 100);
    var columns = this._narrow ? 1 : Math.max(1, Math.min(3, Math.floor((available - 28) / 252)));
    var width = columns * 252 + 28;
    var y = 8;
    var points = new Map();
    var cards = [];
    for (var [level, group] of floors) {
      cards.push(`<b class="hmfloor" style="top:${y}px">${shEsc(level?.name || this._t('hs_outside'))}</b>`);
      y += 34;
      var chunks = [...group];
      for (var start = 0; start < chunks.length; start += columns) {
        var line = chunks.slice(start, start + columns);
        var height = 48 + Math.max(...line.map(([, list]) => Math.ceil(list.length / 5))) * 56;
        line.forEach(([room, list], col) => {
          var x = 22 + col * 252;
          var name = room?.name || this._t('hs_no_area');
          var icons = list.map((item, index) => {
            var left = 10 + (index % 5) * 44;
            var top = 40 + Math.floor(index / 5) * 56;
            var net = network(item);
            points.set(item.id, { x: x + left + 18, y: y + top + 36, gutter: x + 238, lane: y + height + 10, net });
            var mark = this._hsMark(item);
            var style = `left:${left}px;top:${top}px;--network:${color(net)}`;
            return `<span class="hmnode${item.signal?.weak ? ' weak' : ''}${children.has(item.id) ? ' relay' : ''}" style="${style}">${mark}</span>`;
          }).join('');
          cards.push(`<div class="hmroom" style="left:${x}px;top:${y}px;height:${height}px"><div class="hmname"><ha-icon icon="${shEsc(room?.icon || 'mdi:map-marker-outline')}"></ha-icon><b title="${shEsc(name)}">${shEsc(name)}</b><span>${list.length}</span></div>${icons}</div>`);
        });
        y += height + 26;
      }
    }
    var edges = [];
    var draw = (from, to, observed, protocol) => {
      var a = points.get(from);
      var b = points.get(to);
      if (!a || !b || from === to) return;
      var ink = color(protocol || b.net);
      var track = (Math.max(0, [...colors.keys()].indexOf(protocol || b.net)) % 5) * 2;
      var exit = (p) => p.y + 7 + track;
      var route = `M${a.x} ${a.y} V${exit(a)}`;
      if (a.gutter !== b.gutter || a.lane !== b.lane) {
        route += ` H${a.gutter + track} V${a.lane + track}`;
        if (a.lane !== b.lane) route += ` H${7 + track} V${b.lane + track}`;
        route += ` H${b.gutter + track} V${exit(b)}`;
      } else if (a.y !== b.y) route += ` H${a.gutter + track} V${exit(b)}`;
      route += ` H${b.x} V${b.y}`;
      edges.push(`<path data-from="${shEsc(from)}" data-to="${shEsc(to)}" d="${route}" stroke="${ink}"${observed === 'neighbor' ? ' stroke-dasharray="1 5" stroke-linecap="round"' : observed ? '' : ' stroke-dasharray="4 4"'} />`);
    };
    for (var [item] of rows) {
      if (!visible.has(item.id)) continue;
      if (item.via && !hops.get(item.id)?.has(item.via)) draw(item.via, item.id, false);
      for (var [parent, protocol] of hops.get(item.id) || []) draw(parent, item.id, true, protocol);
    }
    for (var [first, second] of neighbors) draw(first, second, 'neighbor', 'Thread');
    var stats = [...totals].map(([net, info]) => {
      var oldest = Number.isFinite(info.oldest) ? this._t('pg_oldest', { when: this._rel(info.oldest) }) : this._t('hs_status_unknown');
      return `<button class="hmstat" style="--network:${color(net)}" data-action="hs_protocol" data-net="${shEsc(net || '_unknown')}" aria-pressed="${this._draft.hs_net_protocol === (net || '_unknown')}"><b>${shEsc(net || this._t('au_unknown'))} · ${info.count}</b><span>${shEsc(this._t('hs_report'))} ${info.measured}/${info.count}</span><span>${shEsc(oldest)}</span>${info.weak ? `<span class="pill warn">${shEsc(this._t('sl_n_weak', { n: info.weak }))}</span>` : ''}</button>`;
    }).join('');
    var zoom = this._hsScale || 1;
    var adjust = (op, text) => `<button class="hsseg" data-action="hs_scale" data-op="${op}">${shEsc(text)}</button>`;
    var controls = `<div class="actions hsbar"><span class="hmkey">${shEsc(this._t('hs_registered'))}</span><span class="hmkey solid">${shEsc(this._t('hs_path'))}</span>${neighbors.length ? `<span class="hmkey neighbor">${shEsc(this._t('hs_neighbors'))}</span>` : ''}<span class="grow"></span><div class="hssegs">${adjust('minus', '−')}${adjust('reset', this._hsScale ? `${Math.round(zoom * 100)} %` : this._t('sl_net_fit'))}${adjust('plus', '+')}</div></div>`;
    var canvas = `<div class="hmviewport"><div class="hmboard" style="width:${width}px;height:${y}px;zoom:${zoom}">${cards.join('')}<svg aria-hidden="true" width="${width}" height="${y}" fill="none" stroke-width="2" stroke-linejoin="round">${edges.join('')}</svg></div></div>`;
    return `${controls}<div class="hmlayout">${canvas}<aside class="hmstats">${stats}</aside></div>`;
  },

  _hsMountMap(main, previous) {
    var viewport = main.querySelector('.hmviewport');
    if (!viewport) return;
    viewport.dataset.branch = this._draft.hs_branch || '';
    var board = viewport.querySelector('.hmboard');
    if (!this._hsScale && viewport.clientWidth && board.offsetWidth > viewport.clientWidth) {
      board.style.zoom = String(viewport.clientWidth / board.offsetWidth);
    }
    if (previous && previous.branch === (this._draft.hs_branch || '')) {
      viewport.scrollLeft = previous.left;
      viewport.scrollTop = previous.top;
    }
    var lines = [...viewport.querySelectorAll('path[data-from]')];
    var highlight = (event) => {
      var id = event.target.closest?.('.hsmark')?.dataset.id;
      for (var line of lines) {
        var match = id && (id === line.dataset.from || id === line.dataset.to);
        line.style.opacity = id && !match ? '0.13' : '1';
        line.style.strokeWidth = match ? '3.5' : '2';
      }
    };
    viewport.addEventListener('pointerover', highlight);
    viewport.addEventListener('focusin', highlight);
    viewport.addEventListener('pointerleave', highlight);
    viewport.addEventListener('focusout', () => highlight({ target: viewport }));
  },

  _hsConnections(d) {
    var rows = this._hsAll(d);
    var matter = this._slMap?.matter;
    var topology = !matter?.loading && !matter?.error ? matter?.topology : null;
    if (matter?.nodes && !matter.loading && !matter.error) {
      var transports = new Map(matter.nodes.filter((n) => n.hub).map((n) => [n.id, { thread: 'Thread', wifi: 'Wi-Fi', ethernet: 'Ethernet' }[n.hub]]));
      var byDevice = new Map(matter.nodes.map((n) => [n.device_id, transports.get(n.parent)]));
      rows = rows.map(([dev, floor, area]) => {
        var transport = topology?.transports.get(dev.id) || byDevice.get(dev.id);
        return [transport ? { ...dev, protocols: [...(dev.protocols || []), transport] } : dev, floor, area];
      });
    }
    var devices = new Map(rows.map((row) => [row[0].id, row]));
    var children = new Map();
    for (var [child] of rows) {
      if (!child.via || !devices.has(child.via)) continue;
      if (!children.has(child.via)) children.set(child.via, []);
      children.get(child.via).push(child);
    }
    var focus = this._draft.hs_branch;
    if (focus && !devices.has(focus)) {
      delete this._draft.hs_branch;
      focus = null;
    }
    var branch = new Set();
    if (focus) {
      branch.add(focus);
      for (var member of branch) {
        for (var next of children.get(member) || []) branch.add(next.id);
      }
    }
    var visible = new Set();
    var matches = 0;
    var pick = (key, label, options) => {
      if (!options.some(([id]) => id === this._draft[key])) delete this._draft[key];
      var value = this._draft[key];
      var html = [...options].map(([id, name]) => `<option value="${shEsc(id)}"${id === value ? ' selected' : ''}>${shEsc(name)}</option>`).join('');
      return `<select class="hsput" data-draft="${key}" aria-label="${shEsc(this._t(label))}"><option value="">${shEsc(this._t(label))} · ${shEsc(this._t('hs_show_all'))}</option>${html}</select>`;
    };
    var areas = [...d.floors.flatMap((f) => f.areas), ...d.loose];
    var protocols = [...new Set(rows.flatMap(([dev]) => dev.protocols || []))].sort();
    var modes = [['map', 'sl_net_map'], ['list', 'hs_view_list']].map(([mode, label]) => {
      var selected = (this._hsMode || 'map') === mode;
      return `<button class="hsseg${selected ? ' on' : ''}" data-action="hs_mode" data-mode="${mode}" aria-pressed="${selected}">${shEsc(this._t(label))}</button>`;
    });
    var filters = [
      `<div class="hssegs" role="group">${modes.join('')}</div>`,
      pick('hs_net_floor', 'hs_floor', d.floors.map((f) => [f.id, f.name])),
      pick('hs_net_room', 'sl_net_area', areas.map((a) => [a.id, a.name])),
      pick('hs_net_protocol', 'sl_zw_protocol', [...protocols.map((p) => [p, p]), ...(rows.some(([dev]) => !dev.protocols?.length) ? [['_unknown', this._t('au_unknown')]] : [])]),
    ];
    var windowSeconds = this._hsSeconds();
    var choices = [15, 30, 60, 120, 300].map((n) => `<option value="${n}"${n === windowSeconds ? ' selected' : ''}>${n} s</option>`).join('');
    filters.push(`<label>${shEsc(this._t('hs_window'))} <select class="hsput" data-draft="hs_net_seconds">${choices}</select></label>`);
    for (var [dev, floor, area] of rows) {
      if (focus && !branch.has(dev.id)) continue;
      if (!this._hsMatch(dev, area)) continue;
      if (this._draft.hs_net_floor && floor?.id !== this._draft.hs_net_floor) continue;
      if (this._draft.hs_net_room && area?.id !== this._draft.hs_net_room) continue;
      var filter = this._draft.hs_net_protocol;
      if (filter === '_unknown' ? dev.protocols?.length : filter && !dev.protocols?.includes(filter)) continue;
      matches++;
      // Keep every ancestor, including gateways outside the selected room.
      for (var node = dev; node && !visible.has(node.id); node = devices.get(node.via)?.[0]) {
        visible.add(node.id);
        if (node.id === focus) break;
      }
    }
    if (focus) {
      var title = `${devices.get(focus)[0].name} · ${this._t('hs_show_all')}`;
      filters.unshift(this._button('hs_branch', 'mdi:close', title, { quiet: true }));
    }
    var bar = `<div class="actions hsbar">${filters.join('')}<span class="muted">${shEsc(this._t('hs_n_of', { n: matches, total: rows.length }))}</span></div>`;
    var links = ['silent', 'watchdog'].filter((tab) => this._tabs().includes(tab))
      .map((tab) => `<button class="act quiet" data-subtab="${tab}">${shEsc(this._tabName(tab))}</button>`).join('');
    var paths = new Map();
    var heard = new Map();
    var neighbors = [];
    var observed = new Set();
    for (var [listener, readings] of topology?.peers || []) {
      if (!devices.has(listener)) continue;
      for (var [peer, reading] of readings) {
        if (!devices.has(peer)) continue;
        var key = [listener, peer].sort().join(':');
        if (!observed.has(key)) neighbors.push([listener, peer]);
        observed.add(key);
        if (!paths.has(listener)) paths.set(listener, []);
        var quality = [reading.rssi != null && `${reading.rssi} dBm`, reading.lqi != null && `LQI ${reading.lqi}/3`].filter(Boolean);
        paths.get(listener).push([this._t('hs_neighbors'), devices.get(peer)[0].name, ...quality].join(' · '));
      }
    }
    var hops = new Map();
    for (var [client, ap] of topology?.wifi || []) {
      var accessPoint = devices.get(ap.device)?.[0].name;
      if (accessPoint && client !== ap.device) hops.set(client, new Map([[ap.device, 'Wi-Fi']]));
      paths.set(client, [[this._t('hs_ap'), accessPoint, ap.rssi != null && `${ap.rssi} dBm`].filter(Boolean).join(' · ')]);
    }
    for (var [endpoint] of rows) {
      var link = endpoint.attachment;
      if (!link) continue;
      var upstream = devices.get(link.parent)?.[0];
      if (link.parent && (!upstream || upstream.id === endpoint.id)) continue;
      if (upstream) {
        if (!hops.has(endpoint.id)) hops.set(endpoint.id, new Map());
        hops.get(endpoint.id).set(upstream.id, link.protocol);
      }
      var medium = link.protocol === 'Wi-Fi' ? this._t('hs_ap') : link.protocol;
      var details = [link.source, medium, upstream?.name, link.port && '#' + link.port];
      if (!paths.has(endpoint.id)) paths.set(endpoint.id, []);
      paths.get(endpoint.id).push(details.filter(Boolean).join(' · '));
    }
    var radios = [];
    var hasZha = this._hass?.config?.components?.includes('zha');
    var hasBridge = rows.some(([dev]) => dev.z2m);
    for (var [net, protocol, available] of [['zigbee', 'ZHA', hasZha && protocols.includes('Zigbee')], ['z2m', 'Zigbee2MQTT', hasBridge], ['zwave', 'Z-Wave', protocols.includes('Z-Wave')], ['matter', 'Matter', protocols.includes('Matter')]]) {
      if (!available) continue;
      var graph = this._slMap?.[net];
      if (net === 'zigbee' && graph?.source === 'z2m') graph = null;
      var label = `${protocol} · ${this._t('sl_net_reload')}`;
      radios.push(this._button('hs_routes', 'mdi:routes', label, { quiet: true, data: { net }, busy: graph?.loading || this._hsReading }));
      if (graph?.error) radios.push(shEsc(this._t('sl_net_failed', { error: graph.error })));
      if (!graph?.nodes || graph.error || graph.loading) continue;
      if (net === 'matter') {
        if (!topology || (!neighbors.length && protocols.includes('Thread'))) radios.push(shEsc(`${this._t('hs_neighbors')} · ${this._t('hs_status_unknown')}`));
        continue;
      }
      var found = false;
      for (var n of graph.nodes) {
        if (n.seen && Number.isFinite(Date.parse(n.seen))) heard.set(n.device_id, n.seen);
        if (!n.observedPath || !devices.has(n.device_id)) continue;
        found = true;
        var ids = n.observedIds || [];
        for (let i = 1; i < ids.length; i++) {
          if (!devices.has(ids[i - 1]) || !devices.has(ids[i])) continue;
          if (!hops.has(ids[i])) hops.set(ids[i], new Map());
          hops.get(ids[i]).set(ids[i - 1], net === 'zwave' ? 'Z-Wave' : 'Zigbee');
        }
        if (!paths.has(n.device_id)) paths.set(n.device_id, []);
        paths.get(n.device_id).push(`${this._t('hs_path')} · ${protocol} · ${n.observedPath.join(' → ')} · ${this._rel(graph.at)}`);
      }
      if (!found) radios.push(shEsc(this._t('hs_status_unknown')));
    }
    var hint = `<div class="actions hsbar">${radios.join('')}${links}</div>${this._message('hs_routes')}`;
    if (!matches) return bar + hint + this._inRow('mdi:magnify', '', shEsc(this._t('sl_net_empty')));
    if (this._hsMode !== 'list') {
      // A filtered room still needs its upstream relays. Set iteration visits each added id once.
      for (var id of visible) {
        for (var parentId of hops.get(id)?.keys() || []) {
          if (!focus || branch.has(parentId)) visible.add(parentId);
        }
      }
      // Only include one hop of context. Walking the entire mesh would undo the room filter.
      var context = new Set(visible);
      var shown = neighbors.filter(([a, b]) => {
        if (focus && (!branch.has(a) || !branch.has(b))) return false;
        if (!context.has(a) && !context.has(b)) return false;
        visible.add(a);
        visible.add(b);
        return true;
      });
      return bar + hint + this._hsMap(rows, visible, hops, children, shown) + this._hrSection(protocols);
    }
    // Draw gateway trees first. The final pass also covers cycles without a root.
    var roots = rows.filter(([dev]) => dev.id === focus || !devices.has(dev.via)).sort(([a], [b]) => Number(children.has(b.id)) - Number(children.has(a.id)));
    var stack = [...roots, ...rows].reverse().map(([dev]) => [dev, 0, false]);
    var cycles = new Set((this._state.watchdog?.power_cycles || []).map((rule) => rule.device_id));
    var filtering = matches !== rows.length;
    var html = [];
    while (stack.length) {
      var [item, depth, hidden] = stack.pop();
      if (!visible.delete(item.id)) continue;
      var peers = children.get(item.id) || [];
      var folded = !filtering && this._hsFolded?.has(item.id);
      for (var i = peers.length - 1; i >= 0; i--) stack.push([peers[i], depth + 1, hidden || folded]);
      if (hidden) continue;
      var toggle = peers.length && !filtering ? `<button class="icon-btn" data-action="hs_fold" data-id="${shEsc(item.id)}" aria-expanded="${!folded}" aria-label="${shEsc(item.name)}"><ha-icon icon="mdi:chevron-${folded ? 'right' : 'down'}"></ha-icon></button>` : '';
      var edit = cycles.has(item.id) ? this._button('hs_rule', 'mdi:cog', this._tabName('watchdog'), { quiet: true, data: { id: item.id } }) : '';
      var path = paths.get(item.id)?.join(' · ');
      if (!path && item.protocols?.some((protocol) => ['Zigbee', 'Z-Wave'].includes(protocol))) path = `${this._t('hs_path')} · ${this._t('hs_status_unknown')}`;
      var [, level, room] = devices.get(item.id);
      var parent = devices.get(item.via)?.[0];
      var via = parent && depth ? this._t('hs_via', { name: parent.name }) : this._t(item.via ? 'au_unknown' : 'hs_no_gateway');
      var info = [level?.name, room?.name || this._t('hs_no_area'), ...(item.protocols || []), item.integration && !item.access?.[item.integration] && this._integrationName(item.integration), via];
      for (var [domain, access] of Object.entries(item.access || {})) {
        info.push(`${this._integrationName(domain)} · ${this._t(access === 'local' ? 'sc_local_pill' : 'hs_cloud')}`);
      }
      if (heard.has(item.id)) info.push(`${this._t('sl_net_grid_last')} · ${this._rel(heard.get(item.id))}`);
      var time = item.down_since || item.reported;
      if (time) info.push(`${this._t(item.down_since ? 'hs_status_unreachable' : 'hs_report')} · ${this._rel(time)}`);
      var signal = item.signal;
      var strength = signal ? `<div class="s"><span class="pill ${signal.weak ? 'warn' : ''}">${shEsc(signal.kind.toUpperCase())} ${shEsc(String(signal.value))}${signal.kind === 'rssi' ? ' dBm' : ''}</span> ${shEsc(signal.source)} · ${shEsc(this._rel(signal.reported))}</div>` : '';
      var summary = this._hsOutage(peers, windowSeconds);
      html.push(`<div class="hsbranch" style="--level:${Math.min(depth, 6)}"><div class="item hsrow ${SH_HOUSE_TONES[item.status] || ''}">
        ${toggle}${this._hsMark(item)}<div class="who" data-action="hs_pick" data-id="${shEsc(item.id)}"><div class="n">${shEsc(item.name)}</div>
        <div class="s">${shEsc([...new Set(info.filter(Boolean))].join(' · '))}</div>${strength}${summary}${path ? `<div class="s hsroute">${shEsc(path)}</div>` : ''}</div>${edit}
        ${item.status === 'ok' ? '' : this._inPill(this._t(`hs_status_${item.status}`), SH_HOUSE_TONES[item.status])}</div></div>`);
    }
    return bar + hint + html.join('') + this._hrSection(protocols);
  },

  // Counts always refer to all monitored direct children, even in a filtered view.
  _hsOutage(peers, windowSeconds) {
    var active = peers.filter((p) => !['ignored', 'disabled', 'unknown'].includes(p.status));
    if (!active.length) return '';
    var down = active.filter((p) => p.status === 'unreachable');
    var times = down.map((p) => Date.parse(p.down_since)).filter(Number.isFinite).sort((a, b) => a - b);
    var windowMs = windowSeconds * 1000;
    var shared = times.some((t, i) => i > 0 && t - times[i - 1] <= windowMs);
    var label = shared ? ` · ${this._t('hs_shared')}` : '';
    return `<div class="s"><span class="pill ${down.length ? 'warn' : 'info'}">${shEsc(this._t('hs_status_unreachable'))} ${down.length}/${active.length}${shEsc(label)}</span></div>`;
  },

  _hsIndex(graph) {
    if (this._hsDepIndex?.graph === graph) return this._hsDepIndex;
    var outgoing = new Map(), incoming = new Map(), areas = new Map(), targets = new Map();
    for (var [from, to, how] of graph.links) {
      if (!outgoing.has(from)) outgoing.set(from, []);
      if (!incoming.has(to)) incoming.set(to, []);
      outgoing.get(from).push([to, how]);
      incoming.get(to).push([from, how]);
      if (!from.startsWith('area:')) continue;
      if (how === 'registered') areas.set(to, from);
      if (how === 'direct') {
        if (!targets.has(from)) targets.set(from, []);
        targets.get(from).push(to);
      }
    }
    this._hsDepIndex = { graph, outgoing, incoming, areas, targets };
    return this._hsDepIndex;
  },

  _hsRank(how) {
    if (how.startsWith('declared')) return 4;
    if (how === 'direct') return 3;
    if (how === 'service') return 2;
    return how === 'registered' ? 1 : 0;
  },

  _hsEvidence(how) {
    if (how === 'registered') return this._t('hs_registered');
    if (how === 'possible') return this._t('hs_dep_possible');
    var modeKeys = {
      declared_blocking: 'hs_dep_blocking',
      declared_degraded: 'hs_dep_degraded',
      declared_fallback: 'hs_dep_fallback',
    };
    if (modeKeys[how]) return `${this._t('hs_dep_declared')} · ${this._t(modeKeys[how])}`;
    if (how.startsWith('declared')) return this._t('hs_dep_declared');
    return this._t('hs_dep_direct');
  },

  // Only definite links extend a path. A possible reference never promotes its own consumers.
  _hsPreview(graph, focus, mode) {
    var { outgoing, areas, targets } = this._hsIndex(graph);
    var reviewedAreas = new Set();
    var visited = new Set([focus]), direct = new Map(), directRank = new Map(), indirect = new Map(), review = new Map();
    var via = (id) => this._t('hs_via', { name: graph.nodes[id].name });
    for (var source of visited) {
      for (var [target, relation] of outgoing.get(source) || []) {
        var rank = this._hsRank(relation);
        if (visited.has(target) && (source !== focus || (directRank.get(target) ?? -1) >= rank)) continue;
        if (relation === 'possible') {
          review.set(target, via(source));
          continue;
        }
        var definite = relation === 'direct' || relation.startsWith('declared');
        if ((mode === 'rename' || source.startsWith('area:')) && !definite) continue;
        if (source === focus) {
          direct.set(target, this._hsEvidence(relation));
          directRank.set(target, rank);
        } else indirect.set(target, via(source));
        if (mode !== 'rename') visited.add(target);
      }
      var area = areas.get(source);
      if (mode !== 'rename' && area && !reviewedAreas.has(area)) {
        reviewedAreas.add(area);
        for (var user of targets.get(area) || []) review.set(user, via(area));
      }
    }
    for (var id of visited) review.delete(id);
    for (var reference of direct.keys()) review.delete(reference);
    return { direct, indirect, review };
  },

  // Area membership is context. Only an explicit area target supplies a dependency.
  _hsShared(graph, selection) {
    var index = this._hsIndex(graph);
    var ids = [...new Set(selection)];
    var cached = index.comparison;
    if (cached && ids.length === cached.ids.length && ids.every((id, i) => cached.ids[i] === id)) return cached;
    var incoming = new Map(), outgoing = new Map();
    for (var [from, to, how] of graph.links) {
      if (how === 'possible' || (how === 'registered' && from.startsWith('area:'))) continue;
      if (!incoming.has(to)) incoming.set(to, new Set());
      if (!outgoing.has(from)) outgoing.set(from, new Set());
      incoming.get(to).add(from);
      outgoing.get(from).add(to);
    }
    // Intersect upstream closures. Rank the nearest common sources by total distance.
    var scores = new Map();
    for (var target of ids) {
      var distance = new Map([[target, 0]]);
      for (var [node, depth] of distance) {
        for (var parent of incoming.get(node) || []) {
          if (!distance.has(parent)) distance.set(parent, depth + 1);
        }
      }
      if (target === ids[0]) {
        scores = distance;
        for (var selected of ids) scores.delete(selected);
      } else {
        for (var [candidate, total] of scores) {
          if (distance.has(candidate)) scores.set(candidate, total + distance.get(candidate));
          else scores.delete(candidate);
        }
      }
      if (!scores.size) break;
    }
    var sources = ids.length < 2 ? [] : [...scores.keys()].sort((a, b) => scores.get(a) - scores.get(b) || a.localeCompare(b));
    index.comparison = { ids, sources, outgoing };
    return index.comparison;
  },

  // Walk only once per origin. First discovery gives a shortest path even in a cycle.
  _hsRoutes(outgoing, origin, excluded) {
    var previous = new Map([[origin, null]]);
    for (var current of previous.keys()) {
      for (var next of outgoing.get(current) || []) {
        if (next !== excluded && !previous.has(next)) previous.set(next, current);
      }
    }
    return (target) => {
      if (!previous.has(target)) return [];
      var path = [];
      for (var step = target; step != null; step = previous.get(step)) path.push(step);
      return path.reverse();
    };
  },

  // A distinct simple path must leave this path and rejoin it farther down.
  // An exhausted detour cannot reach a later join from a subsequent departure.
  _hsAlternative(outgoing, path, excluded) {
    var position = new Map(path.map((id, i) => [id, i]));
    var visited = new Map();
    for (let i = 0; i + 1 < path.length; i++) {
      var queue = [path[i]];
      for (var current of queue) {
        for (var next of outgoing.get(current) || []) {
          if (next === excluded || (current === path[i] && next === path[i + 1])) continue;
          if (position.has(next)) {
            if (position.get(next) <= i) continue;
            var middle = [];
            for (var step = current; step !== path[i]; step = visited.get(step)) middle.push(step);
            return [...path.slice(0, i + 1), ...middle.reverse(), ...path.slice(position.get(next))];
          }
          if (visited.has(next)) continue;
          visited.set(next, current);
          queue.push(next);
        }
      }
    }
    return [];
  },

  _hsComparison(graph, selection) {
    var { nodes } = graph;
    var name = (id) => nodes[id]?.name || id;
    var label = (id) => `${name(id)} · ${id.slice(id.indexOf(':') + 1)}`;
    var chips = selection.map((id) => `<button class="hschipf" data-action="hs_choose" data-id="${shEsc(id)}" title="${shEsc(label(id))}" aria-label="${shEsc(this._t('hs_close') + ' ' + label(id))}">${shEsc(name(id))} ×</button>`).join('');
    var header = `<div class="actions hsbar"><b>${shEsc(this._t('hs_compare'))} · ${selection.length}</b>${chips}</div>`;
    if (selection.some((id) => !nodes[id])) return header + this._inPill(this._t('pg_missing_short'), 'warn');
    if (selection.length < 2) return header + `<div class="scnote">${shEsc(this._t('hs_compare_hint'))}</div>`;
    var comparison = this._hsShared(graph, selection);
    var { sources, outgoing } = comparison;
    var source = sources.includes(this._draft.hs_dep_source) ? this._draft.hs_dep_source : sources[0];
    var caption = `${this._t('hs_common')} · ${sources.length}`;
    header += `<div class="scnote">${shEsc(this._t('hs_paths_note'))}</div>`;
    if (!source) return header + `<div class="hstitle">${shEsc(caption)}</div>`;
    var select = (field, title, choices, value) => {
      var options = choices.map((id) => `<option value="${shEsc(id)}"${id === value ? ' selected' : ''}>${id ? shEsc(label(id)) : '—'}</option>`).join('');
      return `<label class="hscheck">${shEsc(title)} <select class="hsput" data-draft="${field}">${options}</select></label>`;
    };
    if (comparison.source !== source) {
      var route = this._hsRoutes(outgoing, source);
      comparison.paths = selection.map(route);
      comparison.source = source;
      comparison.excluded = null;
    }
    var relays = [...new Set(comparison.paths.flatMap((path) => path.slice(1, -1)))].filter((id) => !selection.includes(id));
    var excluded = relays.includes(this._draft.hs_dep_avoid) ? this._draft.hs_dep_avoid : '';
    if (comparison.excluded !== excluded) {
      var bypass = excluded && this._hsRoutes(outgoing, source, excluded);
      comparison.alternatives = comparison.paths.map((path) => bypass && path.includes(excluded)
        ? bypass(path.at(-1)) : this._hsAlternative(outgoing, path, excluded));
      comparison.excluded = excluded;
    }
    var controls = select('hs_dep_source', caption, sources, source);
    if (relays.length) controls += select('hs_dep_avoid', this._t('hs_avoid'), ['', ...relays], excluded);
    var draw = (path) => path.map((id) => `<button class="hsdep" data-action="hs_dep" data-id="${shEsc(id)}" title="${shEsc(label(id))}">${shEsc(name(id))}</button>`).join(' → ');
    var rows = comparison.paths.map((path, i) => {
      var other = comparison.alternatives[i];
      var alternative = other.length ? draw(other) : shEsc(this._t('hs_no_alternative'));
      return `<div class="hspath"><b>${shEsc(label(selection[i]))}</b><div>${draw(path)}</div><div class="muted">${shEsc(this._t('hs_alternative'))} · ${alternative}</div></div>`;
    });
    return header + `<div class="actions hsbar">${controls}</div>` + rows.join('');
  },

  _hsDependencies() {
    this._inLoad('hsDeps', { type: 'system_hub/dependencies' }, 60000, false, 'house');
    var cache = this._in?.hsDeps;
    var graph = cache?.data;
    var trail = this._hsTrail || [];
    var focus = trail.at(-1)?.id;
    var back = trail.length ? this._button('hs_dep_back', 'mdi:arrow-left', this._t('pk_back'), { quiet: true }) : '';
    var refresh = this._button('hs_dep_refresh', 'mdi:refresh', this._t('refresh'), { quiet: true, busy: cache?.busy });
    var header = '<div class="actions hsbar">' + back + refresh + '</div>';
    if (cache?.error) return header + '<div class="scnote">' + shEsc(this._t('failed', { error: cache.error })) + '</div>';
    if (!graph) return header + this._spinner(this._t('loading'));
    var { nodes } = graph;
    var labels = { device: 'open_device', area: 'sl_net_area', integration: 'hs_dep_integration', entity: 'hs_dep_entity' };
    var icons = { device: 'mdi:chip', area: 'mdi:map-marker-outline', integration: 'mdi:puzzle-outline', dashboard: 'mdi:view-dashboard-outline', automation: 'mdi:robot-outline', script: 'mdi:script-text-outline', helper: 'mdi:cog-outline', group: 'mdi:folder-multiple-outline', scene: 'mdi:palette-outline' };
    var kind = (node) => this._t(labels[node.kind] || 'rf_kind1_' + node.kind);
    if (graph.incomplete) {
      var categories = (graph.incomplete_kinds || []).map((name) => kind({ kind: name }));
      header += this._inPill([this._t('rf_check_incomplete'), ...categories].join(' · '), 'warn');
    }
    var selection = this._hsSelection || [];
    var sort = (a, b) => nodes[a].name.localeCompare(nodes[b].name) || a.localeCompare(b);
    var statuses = { missing: 'lo_missing', disabled: 'disabled', not_loaded: 'ch_pill_not_loaded', unavailable: 'unavailable', unknown: 'orph_reason_unknown' };
    var row = (key, how, selected = false) => {
      var node = nodes[key];
      var id = key.slice(key.indexOf(':') + 1);
      var detail = [kind(node), id, statuses[node.status] && this._t(statuses[node.status]), how].filter(Boolean).join(' · ');
      var open = this._inLink(node.path, 'mdi:open-in-new', this._t('pk_open'));
      if (!open && node.status !== 'missing' && key.startsWith('entity:')) open = `<button class="act quiet" data-more="${shEsc(id)}">${shEsc(this._t('pk_open'))}</button>`;
      var title = selected ? shEsc(node.name) : `<button class="hsdep" data-action="hs_dep" data-id="${shEsc(key)}">${shEsc(node.name)} <ha-icon icon="mdi:chevron-right"></ha-icon></button>`;
      if (!focus) {
        var checked = selection.includes(key);
        title = `<button class="hschoose" data-action="hs_choose" data-id="${shEsc(key)}" aria-pressed="${checked}" aria-label="${shEsc(this._t('hs_compare') + ' ' + node.name)}">${checked ? '✓' : '+'}</button>` + title;
      }
      return this._inRow(icons[node.kind] || 'mdi:link-variant', title, shEsc(detail), '', open);
    };
    var limit = this._hsDepLimit || 40;
    var section = (label, items) => {
      var keys = [...items.keys()].sort(sort);
      var more = keys.length > limit ? this._button('hs_dep_more', 'mdi:chevron-down', this._t('hs_n_of', { n: limit, total: keys.length }), { quiet: true }) : '';
      return `<div class="hstitle">${shEsc(label)} · ${keys.length}</div>` + keys.slice(0, limit).map((key) => row(key, items.get(key))).join('') + more;
    };
    if (!focus) {
      var query = (this._draft.hs_dep_q || '').trim().toLowerCase();
      var results = new Map();
      var kinds = new Map();
      for (var [key, node] of Object.entries(nodes)) {
        if (!kinds.has(node.kind)) kinds.set(node.kind, kind(node));
        if (this._draft.hs_dep_kind && this._draft.hs_dep_kind !== node.kind) continue;
        if (!query || [node.name, key, kind(node)].some((value) => value.toLowerCase().includes(query))) results.set(key, '');
      }
      var options = [...kinds].sort((a, b) => a[1].localeCompare(b[1])).map(([value, name]) =>
        `<option value="${shEsc(value)}"${value === this._draft.hs_dep_kind ? ' selected' : ''}>${shEsc(name)}</option>`).join('');
      var select = `<select class="hsput" data-draft="hs_dep_kind" aria-label="${shEsc(this._t('hs_view_dependencies'))}"><option value="">${shEsc(this._t('hs_show_all'))}</option>${options}</select>`;
      return header + this._hsComparison(graph, selection) + select + section(this._t('orph_search'), results);
    }
    if (!nodes[focus]) return header + this._inPill(this._t('pg_missing_short'), 'warn');
    var sources = new Map(), sourceRank = new Map(), users = new Map(), userRank = new Map(), possible = new Map();
    var { outgoing, incoming, areas, targets } = this._hsIndex(graph);
    for (var [sourceId, reason] of incoming.get(focus) || []) {
      var rank = this._hsRank(reason);
      if (!sources.has(sourceId) || rank > sourceRank.get(sourceId)) {
        sources.set(sourceId, this._hsEvidence(reason));
        sourceRank.set(sourceId, rank);
      }
    }
    for (var [userId, relation] of outgoing.get(focus) || []) {
      if (relation === 'possible') possible.set(userId, this._hsEvidence(relation));
      else {
        var outRank = this._hsRank(relation);
        if (!users.has(userId) || outRank > userRank.get(userId)) {
          users.set(userId, this._hsEvidence(relation));
          userRank.set(userId, outRank);
        }
      }
    }
    var area = areas.get(focus);
    for (var consumer of targets.get(area) || []) {
      if (consumer !== focus) possible.set(consumer, this._t('hs_how_area') + ' · ' + nodes[area].name);
    }
    for (var directUser of users.keys()) possible.delete(directUser);
    var modes = ['links'];
    if (nodes[focus].status !== 'missing' && !focus.startsWith('dashboard:')) {
      if (focus.startsWith('entity:')) modes.push('rename');
      modes.push('loss');
    }
    var mode = modes.includes(this._hsPreviewMode) ? this._hsPreviewMode : 'links';
    var captions = { links: 'hs_view_dependencies', rename: 'hs_dep_rename', loss: 'hs_dep_loss' };
    var controls = modes.length > 1 ? `<div class="actions hsbar"><div class="hssegs" role="group" aria-label="${shEsc(this._t('hs_impact'))}">${modes.map((choice) =>
      `<button class="hsseg${choice === mode ? ' on' : ''}" data-action="hs_preview" data-mode="${choice}" aria-pressed="${choice === mode}">${shEsc(this._t(captions[choice]))}</button>`).join('')}</div></div>` : '';
    var top = header + row(focus, '', true) + controls;
    if (mode !== 'links') {
      var { direct, indirect, review } = this._hsPreview(graph, focus, mode);
      return top + `<div class="scnote">${shEsc(this._t('hs_dep_note'))}</div>`
        + section(this._t('auto_used_by'), direct)
        + (indirect.size ? section(this._t('hs_dep_indirect'), indirect) : '')
        + (review.size ? section(this._t('hs_dep_possible'), review) : '');
    }
    return top + section(this._t('hs_dep_sources'), sources) + section(this._t('auto_used_by'), users)
      + (possible.size ? section(this._t('hs_dep_possible'), possible) : '');
  },

  _house() {
    this._hsLoad(false);
    var cur = this._in?.hs;
    var d = cur?.data;
    if (!d) return `<ha-card class="note">${cur?.error ? shEsc(this._t('failed', { error: cur.error })) : this._spinner(this._t('loading'))}</ha-card>`;
    var c = d.counts;
    var tiles = [
      this._tile('mdi:home-floor-1', `<b>${c.floors}</b>`, this._t('hs_floors_rooms', { n: c.areas }), ''),
      this._tile('mdi:chip', `<b>${c.devices}</b>`, this._t('hs_devices_entities', { n: c.entities }), ''),
      this._tile('mdi:hub-outline', `<b>${c.hubs}</b>`, this._t('hs_hubs'), c.hubs ? 'info' : ''),
      this._tile('mdi:lan-disconnect', `<b>${c.unreachable}</b>`, this._t('hs_unreachable'), c.unreachable ? 'bad' : 'good'),
      this._tile('mdi:battery-low', `<b>${c.battery}</b>`, this._t('hs_battery_low'), c.battery ? 'warn' : 'good'),
      this._tile('mdi:map-marker-question-outline', `<b>${c.no_area}</b>`, this._t('hs_no_area'), c.no_area ? 'warn' : 'good'),
    ];
    var view = this._hsView || 'plan';
    var seg = ['plan', 'list', 'inventory', 'connections', 'dependencies'].map((v) => `<button class="hsseg${v === view ? ' on' : ''}" data-action="hs_view" data-view="${v}" aria-pressed="${v === view}">${shEsc(this._t(`hs_view_${v}`))}</button>`).join('');
    var exploring = view === 'dependencies';
    var field = exploring ? 'hs_dep_q' : 'hs_q';
    var search = exploring && this._hsTrail?.length ? '' : `<label class="box bsearch"><ha-icon icon="mdi:magnify"></ha-icon><input data-draft="${field}" aria-label="${shEsc(this._t('orph_search'))}" placeholder="${shEsc(this._t(exploring ? 'orph_search' : 'hs_search'))}" value="${shEsc(this._draft[field] || '')}"></label>`;
    var chip = (id, label, on) => `<button class="hschipf${on ? ' on info' : ''}" data-action="hs_zoom" data-id="${shEsc(id)}">${shEsc(label)}</button>`;
    var floorN = (f) => f.areas.reduce((sum, a) => sum + a.devices.length, 0);
    var zoom = this._hsZoom || '';
    var chips = view === 'plan' && (d.floors.length > 1 || (d.floors.length && d.loose.length))
      ? `<div class="actions hschips">${chip('', this._t('hs_whole_house', { n: c.devices }), !zoom)}${d.floors.map((f) => chip(f.id, `${f.name} · ${floorN(f)}`, zoom === f.id)).join('')}${d.loose.length ? chip('_loose', `${this._t('hs_outside')} · ${d.loose.reduce((s, a) => s + a.devices.length, 0)}`, zoom === '_loose') : ''}</div>`
      : '';
    var main = exploring ? this._hsDependencies() : view === 'connections' ? this._hsConnections(d) : view === 'inventory' ? this._hsInventory(d) : view === 'list' ? this._hsList(d) : this._hsPlan(d);
    return `<div class="tiles">${tiles.join('')}</div><div class="actions hstools"><div class="hssegs" role="group">${seg}</div>${search}</div>${chips}${this._message('hs')}
      ${this._split(`<ha-card class="list hsmain">${main}${view === 'plan' ? this._hsLegend() : ''}</ha-card>`, this._narrow ? '' : this._hsDialog(true))}${this._narrow ? this._hsDialog() : ''}${this._invSubDialog()}`;
  },

  _hsLegend() {
    var item = (status, label) => `<span class="hsleg"><span class="hsdot ${status} ${SH_HOUSE_TONES[status]}"><ha-icon icon="mdi:lightbulb-outline"></ha-icon>${status === 'unreachable' ? '<span class="hsbadge bad">×</span>' : status === 'battery' ? '<span class="hsbadge warn">!</span>' : status === 'unknown' ? '<span class="hsbadge">?</span>' : ''}</span>${shEsc(label)}</span>`;
    return `<div class="hslegend">${['ok', 'hub', 'unreachable', 'battery', 'unknown', 'ignored', 'disabled'].map((s) => item(s, this._t(`hs_status_${s}`))).join('')}</div>`;
  },

  _hsClick(button, action) {
    if (
      action.startsWith('hs_inv_') ||
      action.startsWith('hs_doc_') ||
      action === 'hs_sub_close' ||
      action === 'hs_ai_cancel'
    ) {
      return this._invClick(button, action);
    }
    if (action.startsWith('hs_red_')) return this._hrClick(button, action);
    var data = button.dataset;
    if (action === 'hs_routes') return this._hsReadRoutes(data.net);
    if (action === 'hs_rule') return this._hsRule(data.id);
    if (action === 'hs_choose') {
      var selection = new Set(this._hsSelection);
      if (!selection.delete(data.id)) selection.add(data.id);
      this._hsSelection = [...selection];
      delete this._draft.hs_dep_source;
      delete this._draft.hs_dep_avoid;
    } else if (action === 'hs_preview') {
      this._hsPreviewMode = data.mode;
      this._hsDepLimit = 40;
    } else if (action === 'hs_dep') {
      var previous = { id: data.id, mode: this._hsPreviewMode || 'links', limit: this._hsDepLimit || 40 };
      this._hsPreviewMode = 'links';
      this._hsPick = null;
      this._hsView = 'dependencies';
      this._hsTrail = [...(this._hsTrail || []), previous].slice(-50);
      this._hsDepLimit = 40;
    } else if (action === 'hs_dep_back') {
      var restore = this._hsTrail?.pop();
      this._hsPreviewMode = restore?.mode || 'links';
      this._hsDepLimit = restore?.limit || 40;
    } else if (action === 'hs_dep_more') {
      this._hsDepLimit = (this._hsDepLimit || 40) + 40;
    } else if (action === 'hs_dep_refresh') {
      if (!this._in?.hsDeps?.busy && this._in) delete this._in.hsDeps;
    } else if (action === 'hs_branch') {
      this._hsPick = null;
      this._hsFolded = null;
      this._hsView = 'connections';
      this._hsMode = 'map';
      for (var key of ['hs_q', 'hs_net_floor', 'hs_net_room', 'hs_net_protocol']) delete this._draft[key];
      this._draft.hs_branch = data.id || null;
    } else if (action === 'hs_mode') {
      this._hsMode = data.mode;
    } else if (action === 'hs_protocol') {
      this._draft.hs_net_protocol = this._draft.hs_net_protocol === data.net ? '' : data.net;
    } else if (action === 'hs_scale') {
      this._hsScale = data.op === 'reset' ? null : Math.max(0.5, Math.min(2, (this._hsScale || 1) + (data.op === 'plus' ? 0.25 : -0.25)));
    } else if (action === 'hs_fold') {
      this._hsFolded ||= new Set();
      if (!this._hsFolded.delete(data.id)) this._hsFolded.add(data.id);
    } else if (action === 'hs_view') {
      this._hsView = data.view;
      this._hsTrail = [];
      this._hsPreviewMode = 'links';
      this._hsDepLimit = 40;
      if (data.watch !== undefined) this._hsWatch = true;
      // Put away from the plan: the list of the devices with no area alone
      this._hsOnly = data.only || null;
    } else if (action === 'hs_zoom') {
      this._hsZoom = data.id || '';
      this._hsView = 'plan';
    } else if (action === 'hs_pick') {
      this._hsPick = this._hsPick === data.id ? null : data.id;
    } else if (action === 'hs_close') {
      this._hsPick = null;
    } else if (action === 'hs_watch') {
      this._hsWatch = !(this._hsWatch !== false);
    } else return false;
    this._render();
    if (restore || action === 'hs_dep') {
      var destination = restore
        ? [...(this.shadowRoot?.querySelectorAll?.('.hsdep') || [])].find((item) => item.dataset.id === restore.id)
        : this.shadowRoot?.querySelector?.('[data-action="hs_dep_back"]');
      destination?.focus({ preventScroll: true });
      destination?.scrollIntoView({ block: restore ? 'center' : 'nearest' });
    }
    return true;
  },

  // A device with no area put in the one picked
  async _hsArea(select) {
    var id = select.dataset.id;
    if (!select.value || !this._hass?.callWS) return;
    try {
      await this._hass.callWS({ type: 'config/device_registry/update', device_id: id, area_id: select.value });
      this._messages.hs = { text: this._t('hs_put_done'), tone: 'good' };
      // The device picked shows its new area at once, not in a minute
      if (this._in) delete this._in[`hs_dev:${id}`];
    } catch (err) {
      this._messages.hs = { text: this._t('failed', { error: shErr(err) }), tone: 'bad' };
    }
    this._hsLoad(true);
  },
};

Object.assign(SystemHubPanel.prototype, SH_HOUSE_METHODS);

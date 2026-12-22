// Reliability → Outages: the devices that went offline over the last days, grouped when they did so together
// (system_hub/outages, read at most every 5 minutes). Each incident, picked, shows the first device, the group, the
// upstream device most of them route through, how often it happened, a timeline, the log of the integration at the
// time and what the Sentinel did or why it waits. Nothing is restarted from here. The House dialog's History
// (system_hub/device_history) shows one device's last days and the devices that went offline with it.
import { shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_OU_TONES = { shared: 'bad', single: 'warn', powered_off: '' };
var SH_OU_ICONS = { shared: 'mdi:lan-disconnect', single: 'mdi:power-plug-off-outline', powered_off: 'mdi:power-sleep' };

export var SH_OUTAGES_METHODS = {
  _ouN(key, n, vars = {}) {
    return this._t(n === 1 ? `${key}_one` : key, { n, ...vars });
  },

  // Seconds or minutes in short words: 48 s, 23 min, 3 h 10 min
  _ouSpan(seconds) {
    var s = Math.max(0, Math.round(seconds));
    if (s < 90) return this._t('ou_s', { n: s });
    var m = Math.round(s / 60);
    if (m < 90) return this._t('ou_min', { n: m });
    return this._t('ou_h', { h: Math.floor(m / 60), m: m % 60 });
  },

  _ouTitle(i) {
    if (i.kind === 'powered_off') return this._t('ou_title_powered', { name: i.devices[0].name, plug: i.plug?.name || '' });
    if (i.kind === 'single') return this._t('ou_title_single', { name: i.devices[0].name });
    return this._ouN('ou_title_shared', i.devices.length, { integration: i.integration ? this._integrationName(i.integration.domain) : '' });
  },

  _ouPill(i) {
    if (i.kind === 'powered_off') return this._inPill(this._t('pw_powered_off'));
    if (i.ongoing) return this._inPill(this._t('ou_ongoing'), 'bad');
    var end = new Date(i.end).getTime() - new Date(i.start).getTime();
    return this._inPill(this._t('ou_recovered', { span: this._ouSpan(end / 1000) }), 'good');
  },

  // The header of the tab, once the outages are read: the devices still offline, else the incidents of the last days
  _ouArea() {
    var d = this._in?.ou?.data;
    if (!d?.available) return null;
    var real = d.incidents.filter((i) => i.kind !== 'powered_off');
    var ongoing = real.filter((i) => i.ongoing).length;
    var incidents = `${this._t('ou_tile_incidents', { days: d.days })} : ${real.length}`;
    if (ongoing) return ['bad', `${this._t('ou_tile_ongoing')} · ${ongoing}`, incidents];
    return real.length ? ['warn', incidents, ''] : ['good', this._t('st_all_good'), this._t('ou_none', { days: d.days })];
  },

  _outages() {
    this._inLoad('ou', { type: 'system_hub/outages' }, 300000, false, 'outages');
    var cur = this._in?.ou;
    var d = cur?.data;
    var refresh = this._button('ou_refresh', 'mdi:refresh', this._t('refresh'), { quiet: true, busy: cur?.busy });
    if (!d) return `<ha-card class="note">${cur?.error ? shEsc(this._t('failed', { error: cur.error })) : this._spinner(this._t('loading'))}</ha-card>`;
    if (!d.available) return `<ha-card class="note">${shEsc(this._t('ou_no_recorder'))}</ha-card>`;
    var list = d.incidents;
    var real = list.filter((i) => i.kind !== 'powered_off');
    var ongoing = real.filter((i) => i.ongoing).length;
    var shared = real.filter((i) => i.kind === 'shared').length;
    var repeated = new Set(real.filter((i) => i.first_times > 1).map((i) => i.first)).size;
    var tiles = [
      this._tile('mdi:flash-alert-outline', `<b>${real.length}</b>`, this._t('ou_tile_incidents', { days: d.days }), real.length ? 'warn' : 'good'),
      this._tile('mdi:lan-disconnect', `<b>${ongoing}</b>`, this._t('ou_tile_ongoing'), ongoing ? 'bad' : 'good'),
      this._tile('mdi:account-group-outline', `<b>${shared}</b>`, this._t('ou_tile_shared'), shared ? 'warn' : 'good'),
      this._tile('mdi:repeat', `<b>${repeated}</b>`, this._t('ou_tile_repeated'), repeated ? 'warn' : 'good'),
    ];
    var pick = this._ouPick && list.find((i) => i.id === this._ouPick);
    var rows = list
      .map((i) => {
        var sub = [this._mtClock(i.start), i.kind === 'shared' && i.upstream ? this._t('ou_behind', { name: i.upstream.name }) : '', i.first_times > 1 ? this._t('ou_times', { n: i.first_times, days: d.days }) : '']
          .filter(Boolean).join(' · ');
        var open = i === pick;
        var button = `<button class="ourow${open ? ' open' : ''}" data-action="ou_pick" data-id="${shEsc(i.id)}" aria-expanded="${open}">${this._inRow(SH_OU_ICONS[i.kind], shEsc(this._ouTitle(i)), shEsc(sub), SH_OU_TONES[i.kind], this._ouPill(i))}</button>`;
        return button + (open ? this._ouDetail(i, d) : '');
      })
      .join('');
    var more = d.total > list.length ? `<div class="scnote">${shEsc(this._t('ou_more', { n: d.total - list.length }))}</div>` : '';
    var body = list.length ? rows + more : this._inRow('mdi:check-circle-outline', '', shEsc(this._t('ou_none', { days: d.days })));
    var note = shEsc(this._t('ou_note', { window: d.window }));
    return `<div class="tiles">${tiles.join('')}</div><div class="actions">${refresh}</div>${this._scList('mdi:flash-alert-outline', this._t('ou_list', { days: d.days }), String(list.length), body, note)}`;
  },

  // An incident picked: the facts in tiles, the timeline, the log at the time and the Sentinel
  _ouDetail(i, d) {
    var start = new Date(i.start).getTime();
    var end = i.end ? new Date(i.end).getTime() : new Date(d.read).getTime();
    var from = start - 60000;
    var to = Math.max(end, start + 5 * 60000) + 60000;
    var pos = (t) => `${Math.min(100, Math.max(0, ((t - from) / (to - from)) * 100)).toFixed(1)}%`;
    var first = i.devices[0];
    var facts = [
      [this._t('ou_first'), first.name, this._mtClock(first.down)],
      [this._t('ou_group'), i.integration ? `${i.devices.length} / ${i.integration.total}` : String(i.devices.length), [i.integration && this._integrationName(i.integration.domain), i.spread ? this._t('ou_within', { span: this._ouSpan(i.spread) }) : ''].filter(Boolean).join(' · ')],
      i.upstream ? [this._t('ou_upstream'), i.upstream.name, this._t('ou_route', { n: i.upstream.count, total: i.devices.length })] : null,
      [this._t('ou_repeated'), this._t('ou_times', { n: i.first_times, days: d.days }), this._t('ou_same_first')],
    ].filter(Boolean);
    var tiles = facts.map(([label, value, sub], k) => `<div class="oufact${k === facts.length - 1 && i.first_times > 1 ? ' warn' : ''}"><div class="s">${shEsc(label)}</div><div class="n">${shEsc(value)}</div><div class="s">${shEsc(sub)}</div></div>`).join('');
    var shown = i.devices.slice(0, 6);
    var bar = (dev) => {
      var down = new Date(dev.down).getTime();
      var up = dev.up ? new Date(dev.up).getTime() : end;
      return `<div class="oubar"><span class="ouname" title="${shEsc(dev.name)}">${shEsc(dev.name)}</span><span class="outrack"><span class="ouoff" style="left:${pos(down)};width:calc(${pos(up)} - ${pos(down)})"></span></span></div>`;
    };
    var marks = (label, tone, times) => (times.length ? `<div class="oubar ${tone}"><span class="ouname">${shEsc(label)}</span><span class="outrack bare">${times.map((t) => `<span class="oumark" style="left:${pos(t)}"></span>`).join('')}</span></div>` : '');
    var logTimes = i.logs.map((l) => new Date(l.first).getTime());
    var actTimes = i.sentinel.actions.map((a) => new Date(a.at).getTime());
    var timeline = `<div class="hstitle">${shEsc(this._t('ou_timeline'))} · ${shEsc(this._mtClock(new Date(from).toISOString()))} → ${shEsc(this._mtClock(new Date(to).toISOString()))}</div>
      <div class="outime">${shown.map(bar).join('')}${i.devices.length > shown.length ? `<div class="scnote">${shEsc(this._t('ou_more_devices', { n: i.devices.length - shown.length }))}</div>` : ''}
      ${marks(i.integration ? this._integrationName(i.integration.domain) : this._t('tab_logs'), 'warn', logTimes)}${marks(this._tabName('watchdog'), 'info', actTimes)}</div>`;
    var logs = i.logs.length
      ? `<div class="oubox warn"><div class="hstitle">${shEsc(this._t('ou_logs'))}</div>${i.logs.map((l) => `<div><b>${shEsc(this._t('ou_log_count', { n: l.count, level: l.level.toLowerCase() }))}</b> · ${shEsc(this._mtClock(l.first))}</div><code>${shEsc(l.message)}</code>`).join('')}<div class="actions">${this._button('ou_logs', 'mdi:text-box-search-outline', this._t('ou_open_logs', { logs: this._tabName('logs') }), { quiet: true })}</div></div>`
      : '';
    return `<div class="oudetail"><div class="oufacts">${tiles}</div>${timeline}<div class="oupair">${logs}${this._ouSentinel(i)}</div>
      <div class="actions"><span class="grow"></span>${this._button('ou_house', 'mdi:home-outline', this._t('ou_on_map', { house: this._tabName('house') }), { quiet: true, data: { id: first.id } })}</div></div>`;
  },

  // What the Sentinel did, and for a rule still waiting, why
  _ouSentinel(i) {
    var s = i.sentinel;
    if (!s.on) return '';
    var lines = s.actions.map((a) => `<div>${shEsc(this._mtClock(a.at))} · <b>${shEsc(this._t(`ou_act_${a.kind}`))}</b>${a.title ? ` · ${shEsc(a.title)}` : ''}</div>`);
    for (var r of s.rules) {
      var why = r.paused ? this._t('ou_rule_paused')
        : r.threshold > 1 && r.offline < r.threshold ? this._t('ou_rule_threshold', { n: r.offline, need: r.threshold })
        : r.due ? this._t('ou_rule_due', { span: this._ouSpan(r.delay), when: this._mtClock(r.due) })
        : '';
      if (why) lines.push(`<div><b>${shEsc(r.name)}</b> · ${shEsc(why)}</div>`);
    }
    if (!lines.length) lines.push(`<div>${shEsc(this._t(i.ongoing ? 'ou_sentinel_none' : 'ou_sentinel_nothing'))}</div>`);
    var rule = s.rules[0] ? this._button('hs_rule', 'mdi:cog', this._t('ou_open_rule'), { quiet: true, data: { id: s.rules[0].device_id } }) : '';
    return `<div class="oubox info"><div class="hstitle">${shEsc(this._tabName('watchdog'))}</div>${lines.join('')}<div class="actions">${rule}</div></div>`;
  },

  // House dialog: the device's last days, its disconnects and the devices that went offline with it last time
  _ouHistory(id) {
    this._inLoad(`ou_dev:${id}`, { type: 'system_hub/device_history', device_id: id }, 300000, false, 'house');
    var h = this._in?.[`ou_dev:${id}`]?.data;
    if (!h?.available) return '';
    var since = new Date(h.since).getTime();
    var now = new Date(h.now).getTime();
    var days = [];
    for (var k = 0; k < h.days; k++) {
      var dayEnd = now - k * 86400000;
      var dayStart = dayEnd - 86400000;
      var cuts = h.spells
        .map((s) => [Math.max(new Date(s.down).getTime(), dayStart), Math.min(s.up ? new Date(s.up).getTime() : now, dayEnd)])
        .filter(([a, b]) => b > a)
        .map(([a, b]) => `<span class="ouoff" style="left:${(((a - dayStart) / 86400000) * 100).toFixed(1)}%;width:${Math.max(0.6, ((b - a) / 86400000) * 100).toFixed(1)}%"></span>`)
        .join('');
      var label = new Date(dayEnd).toLocaleDateString(this._hass?.language, { weekday: 'short' });
      days.push(`<div class="oubar"><span class="ouname">${shEsc(label)}</span><span class="outrack day">${cuts}</span></div>`);
    }
    var peers = h.peers.length
      ? `<div class="hstitle">${shEsc(this._t('ou_with_it'))}</div><div class="actions">${h.peers.map((p) => `<button class="hschipf" data-action="hs_pick" data-id="${shEsc(p.id)}">${shEsc(p.name)} · ${shEsc((p.after >= 0 ? '+' : '−') + this._ouSpan(Math.abs(p.after)))}</button>`).join('')}${h.peers_total > h.peers.length ? `<span class="muted">${shEsc(this._t('ou_more_devices', { n: h.peers_total - h.peers.length }))}</span>` : ''}</div>${h.first_times > 1 ? `<div class="scnote">${shEsc(this._t('ou_first_often', { n: h.first_times }))}</div>` : ''}`
      : '';
    var facts = `<div class="oufacts"><div class="oufact${h.disconnects > 1 ? ' warn' : ''}"><div class="s">${shEsc(this._t('ou_disconnects', { days: h.days }))}</div><div class="n">${h.disconnects}</div></div><div class="oufact"><div class="s">${shEsc(this._t('ou_available'))}</div><div class="n">${h.availability} %</div></div><div class="oufact"><div class="s">${shEsc(this._t('ou_last_reading'))}</div><div class="n">${shEsc(h.last_reading ? this._mtClock(h.last_reading) : '—')}</div></div></div>`;
    var open = h.incident ? this._button('ou_open', 'mdi:flash-alert-outline', this._t('ou_open'), { quiet: true, data: { id: h.incident } }) : '';
    return `<div class="hstitle">${shEsc(this._t('ou_history', { days: h.days }))}</div>${facts}<div class="outime days">${days.join('')}</div>${peers}<div class="actions">${open}</div>`;
  },

  _ouClick(button, action) {
    if (action === 'ou_pick') {
      this._ouPick = this._ouPick === button.dataset.id ? null : button.dataset.id;
      return this._render();
    }
    if (action === 'ou_refresh') return this._inLoad('ou', { type: 'system_hub/outages', force: true }, 0, true, 'outages');
    if (action === 'ou_logs') return this._goTab('logs');
    if (action === 'ou_house') {
      this._hsPick = button.dataset.id;
      return this._goTab('house');
    }
    if (action === 'ou_open') {
      this._ouPick = button.dataset.id;
      this._hsPick = null;
      return this._goTab('outages');
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_OUTAGES_METHODS);

SystemHubPanel.STYLE += `
    button.ourow { all:unset; display:block; width:100%; cursor:pointer; box-sizing:border-box; }
    button.ourow:focus-visible { outline:2px solid var(--primary-color); outline-offset:-2px; border-radius:10px; }
    button.ourow.open .item { background:var(--secondary-background-color); }
    .oudetail { padding:4px 14px 14px; display:flex; flex-direction:column; gap:10px; }
    .oufacts { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:8px; }
    .oufact { background:var(--secondary-background-color); border-radius:10px; padding:8px 12px; min-width:0; }
    .oufact.warn { background:rgba(var(--rgb-warning-color, 255,152,0), .12); }
    .oufact .n { font-weight:500; font-size:15px; margin:2px 0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
    .oufact .s { font-size:12px; color:var(--secondary-text-color); }
    .outime { display:flex; flex-direction:column; gap:5px; background:var(--secondary-background-color); border-radius:10px; padding:10px 12px; }
    .oubar { display:grid; grid-template-columns:minmax(70px, 140px) minmax(0, 1fr); gap:10px; align-items:center; font-size:13px; }
    .outime.days .oubar { grid-template-columns:48px minmax(0, 1fr); }
    .oubar .ouname { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
    .oubar.warn .ouname { color:var(--warning-color); }
    .oubar.info .ouname { color:var(--info-color, var(--primary-color)); }
    .outrack { position:relative; height:12px; border-radius:6px; background:rgba(var(--rgb-success-color, 76,175,80), .35); }
    .outrack.bare { background:none; }
    .ouoff { position:absolute; top:0; bottom:0; border-radius:6px; background:var(--error-color); min-width:3px; }
    .oumark { position:absolute; top:0; width:8px; height:12px; margin-left:-4px; border-radius:2px; background:currentColor; }
    .oubar.warn .oumark { background:var(--warning-color); }
    .oubar.info .oumark { background:var(--info-color, var(--primary-color)); border-radius:50%; width:12px; margin-left:-6px; }
    .oupair { display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:10px; }
    .oubox { border-radius:10px; padding:10px 12px; font-size:13px; display:flex; flex-direction:column; gap:4px; background:var(--secondary-background-color); }
    .oubox.warn { background:rgba(var(--rgb-warning-color, 255,152,0), .12); }
    .oubox.info { background:rgba(var(--rgb-info-color, 3,155,229), .10); }
    .oubox code { font-size:12px; overflow-wrap:anywhere; }
    .oubox .hstitle { margin:0 0 2px; }
`;

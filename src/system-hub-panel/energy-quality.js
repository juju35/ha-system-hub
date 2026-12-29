// Database → Energy (5.0.0): the quality of what the Energy dashboard reads, read through Home Assistant's own
// commands, nothing stored: energy/get_prefs and energy/validate for each source's problems, the recorder's hourly
// statistics of the last 30 days (recorder/statistics_during_period) for its jumps, gaps and resets, the standing load
// (the lowest grid use between 2 and 5 at night over 7 nights) and the share of each room (the individual devices,
// by area). A source opened shows what a correction of a jump would do (read only: the sum is adjusted in Developer
// tools → Statistics), its hours as a CSV, and the preview of replacing it with another statistic: units, state
// class, and the history each one has.
import { shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_EQ_DAYS = 30;
var SH_EQ_HOUR = 3600000;
// A jump: a change of an hour over 20 times the usual one (the median of the hours that moved), and over 1 kWh (or
// 1 unit when the unit is not an energy one)
var SH_EQ_JUMP = 20;
var SH_EQ_PER_KWH = { Wh: 1000, kWh: 1, MWh: 0.001, MJ: 3.6, GJ: 0.0036 };
// A gap: hours with no statistic in a row, from that many on
var SH_EQ_GAP = 2;
var SH_EQ_KINDS = { grid: 'mdi:transmission-tower', solar: 'mdi:solar-power-variant', battery: 'mdi:home-battery-outline', gas: 'mdi:fire', water: 'mdi:water', device: 'mdi:power-plug-outline' };

export function shEqSources(prefs) {
  var out = [];
  var add = (stat, kind, role, index) => {
    if (stat) out.push({ stat, kind, role, index });
  };
  (prefs?.energy_sources || []).forEach((s, index) => {
    if (s.type === 'grid') {
      for (var f of s.flow_from || []) add(f.stat_energy_from, 'grid', 'import', index);
      for (var t of s.flow_to || []) add(t.stat_energy_to, 'grid', 'export', index);
      add(s.stat_energy_from, 'grid', 'import', index);
      add(s.stat_energy_to, 'grid', 'export', index);
    } else if (s.type === 'battery') {
      add(s.stat_energy_from, 'battery', 'out', index);
      add(s.stat_energy_to, 'battery', 'in', index);
    } else add(s.stat_energy_from, s.type, 'source', index);
  });
  (prefs?.device_consumption || []).forEach((d, index) => {
    add(d.stat_consumption, 'device', 'device', index);
  });
  var seen = new Set();
  return out.filter((s) => !seen.has(s.stat) && seen.add(s.stat));
}

// Jumps, gaps and resets of an hourly series ([{start, change}], start in ms or ISO), hours missing between two read
export function shEqSeries(rows, from, to, unit) {
  var least = SH_EQ_PER_KWH[unit] ?? 1;
  var points = (rows || []).map((r) => ({ at: typeof r.start === 'number' ? r.start : Date.parse(r.start), change: Number(r.change) })).filter((p) => Number.isFinite(p.at)).sort((a, b) => a.at - b.at);
  var moved = points.map((p) => Math.abs(p.change)).filter((v) => v > 0).sort((a, b) => a - b);
  var usual = moved.length ? moved[Math.floor(moved.length / 2)] : 0;
  var jumps = points.filter((p) => usual > 0 && p.change > SH_EQ_JUMP * usual && p.change > least).map((p) => ({ at: p.at, change: p.change }));
  var resets = points.filter((p) => p.change < 0).map((p) => ({ at: p.at, change: p.change }));
  var gaps = [];
  var prev = points.length ? points[0].at : null;
  for (var p of points.slice(1)) {
    var missing = Math.round((p.at - prev) / SH_EQ_HOUR) - 1;
    if (missing >= SH_EQ_GAP) gaps.push({ at: prev + SH_EQ_HOUR, hours: missing });
    prev = p.at;
  }
  if (prev != null && to - prev > (SH_EQ_GAP + 1) * SH_EQ_HOUR) gaps.push({ at: prev + SH_EQ_HOUR, hours: Math.round((to - prev) / SH_EQ_HOUR) - 1, open: true });
  var total = points.reduce((sum, q) => sum + (q.change > 0 ? q.change : 0), 0);
  return { points, jumps, resets, gaps, total, first: points[0]?.at ?? null, from };
}

// The standing load: for each of the last nights, the lowest hour of grid import between 2 and 5 (in Home Assistant's
// time zone, the browser's when unknown); the median of the nights, in W (kWh and Wh read)
export function shEqStanding(series, unit, now, timeZone) {
  var parts;
  try {
    parts = new Intl.DateTimeFormat('en-CA', { timeZone: timeZone || undefined, year: 'numeric', month: '2-digit', day: '2-digit', hour: 'numeric', hourCycle: 'h23' });
  } catch (_err) {
    parts = new Intl.DateTimeFormat('en-CA', { year: 'numeric', month: '2-digit', day: '2-digit', hour: 'numeric', hourCycle: 'h23' });
  }
  var nights = new Map();
  for (var p of series) {
    if (now - p.at > 7 * 24 * SH_EQ_HOUR) continue;
    var at = Object.fromEntries(parts.formatToParts(new Date(p.at)).map((x) => [x.type, x.value]));
    var hour = Number(at.hour);
    if (hour < 2 || hour > 4) continue;
    var key = `${at.year}-${at.month}-${at.day}`;
    nights.set(key, Math.min(nights.get(key) ?? Infinity, p.change));
  }
  var values = [...nights.values()].filter((v) => Number.isFinite(v) && v >= 0).sort((a, b) => a - b);
  if (values.length < 3) return null;
  var per = values[Math.floor(values.length / 2)];
  var factor = { kWh: 1000, Wh: 1, MWh: 1000000 }[unit];
  return factor ? Math.round(per * factor) : null;
}

export var SH_ENERGY_METHODS = {
  async _eqLoad(force) {
    if (!this._hass?.callWS || (this._eq?.busy && !force) || (!force && this._eq?.data)) return;
    this._eq = { ...(this._eq || {}), busy: true };
    try {
      var [prefs, validation] = await Promise.all([this._hass.callWS({ type: 'energy/get_prefs' }), this._hass.callWS({ type: 'energy/validate' }).catch(() => null)]);
      var sources = shEqSources(prefs);
      var now = Date.now();
      var from = now - SH_EQ_DAYS * 24 * SH_EQ_HOUR;
      var ids = sources.map((s) => s.stat);
      var stats = ids.length
        ? await this._hass.callWS({ type: 'recorder/statistics_during_period', start_time: new Date(from).toISOString(), end_time: new Date(now).toISOString(), statistic_ids: ids, period: 'hour', types: ['change'] })
        : {};
      var meta = await this._hass.callWS({ type: 'recorder/list_statistic_ids', statistic_type: 'sum' }).catch(() => []);
      this._eq = { data: { prefs, validation, sources, stats, meta, from, now }, error: null, at: now };
    } catch (err) {
      this._eq = { error: err?.message || err?.code || String(err), at: Date.now() };
    }
    if (this._tab === 'database') this._readRender(force);
  },

  // energy/validate answers in the order of the sources, then of the devices
  _eqIssues(d, source) {
    var list = source.kind === 'device' ? d.validation?.device_consumption?.[source.index] : d.validation?.energy_sources?.[source.index];
    return (list || []).filter((i) => (i.affected_entities || []).some(([id]) => id === source.stat) || !(i.affected_entities || []).length);
  },

  _eqIssueText(issue) {
    var type = String(issue.type || '');
    var key = type.startsWith('entity_unexpected_unit') ? 'eq_i_unit' : `eq_i_${type}`;
    var text = this._t(key);
    return text !== key ? text : type.replace(/_/g, ' ');
  },

  _eqView() {
    this._eqLoad();
    var eq = this._eq;
    var head = this._dbViews('energy');
    if (!eq?.data) {
      var note = eq?.error ? shEsc(this._t('failed', { error: eq.error })) : this._spinner(this._t('loading'));
      return `${head}<ha-card class="note">${note}</ha-card>`;
    }
    var d = eq.data;
    var unitOf = new Map((d.meta || []).map((m) => [m.statistic_id, m.statistics_unit_of_measurement || m.display_unit_of_measurement || '']));
    var rows = d.sources.map((s) => {
      var series = shEqSeries(d.stats?.[s.stat], d.from, d.now, unitOf.get(s.stat));
      var issues = this._eqIssues(d, s);
      var tone = issues.length || series.jumps.length || series.resets.length ? 'bad' : series.gaps.length ? 'warn' : 'good';
      return { ...s, series, issues, tone, unit: unitOf.get(s.stat) || '' };
    });
    var rank = { bad: 0, warn: 1, good: 2 };
    rows.sort((a, b) => rank[a.tone] - rank[b.tone] || a.stat.localeCompare(b.stat));
    var bad = rows.filter((r) => r.tone === 'bad').length;
    var warn = rows.filter((r) => r.tone === 'warn').length;
    var imports = rows.filter((r) => r.kind === 'grid' && r.role === 'import');
    var standing = this._eqStanding(imports, d.now);
    var tiles = [
      this._tile('mdi:alert-circle-outline', `<b>${bad}</b>`, this._t('eq_bad'), bad ? 'bad' : 'good'),
      this._tile('mdi:help-circle-outline', `<b>${warn}</b>`, this._t('eq_warn'), warn ? 'warn' : 'good'),
      this._tile('mdi:check-circle-outline', `<b>${rows.length - bad - warn}</b>`, this._t('eq_good'), 'good'),
      this._tile('mdi:power-sleep', standing == null ? '—' : `<b>${standing.toLocaleString(this._hass?.language)} W</b>`, this._t('eq_standing'), ''),
    ];
    var actions = `<div class="actions">${head}<span class="grow"></span>${this._inLink('/config/energy', 'mdi:open-in-new', this._t('eq_settings'))}${this._button('eq_refresh', 'mdi:refresh', this._t('refresh'), { quiet: true, busy: eq.busy })}</div>`;
    if (!rows.length) return `${actions}<ha-card class="list">${this._inRow('mdi:lightning-bolt-outline', '', shEsc(this._t('eq_none')))}</ha-card>`;
    var list = rows.map((r) => this._eqRow(r, d)).join('');
    var main = this._scList('mdi:lightning-bolt-outline', this._t('eq_sources'), String(rows.length), list, shEsc(this._t('eq_note', { n: SH_EQ_DAYS })));
    return `<div class="tiles">${tiles.join('')}</div>${actions}${this._split(main, this._eqSide(rows, d, standing))}`;
  },

  _eqStanding(imports, now) {
    if (!imports.length) return null;
    var hours = new Map();
    for (var r of imports) for (var p of r.series.points) hours.set(p.at, (hours.get(p.at) || 0) + p.change);
    var merged = [...hours].map(([at, change]) => ({ at, change }));
    return shEqStanding(merged, imports[0].unit, now, this._hass?.config?.time_zone);
  },

  _eqName(stat) {
    return this._hass?.states?.[stat]?.attributes?.friendly_name || stat;
  },

  _eqRow(r, d) {
    var lang = this._hass?.language;
    var when = (at) => new Date(at).toLocaleString(lang, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
    var num = (v) => `${(Math.round(v * 100) / 100).toLocaleString(lang)} ${r.unit}`.trim();
    var why = [
      ...r.issues.map((i) => this._eqIssueText(i)),
      ...r.series.jumps.map((j) => this._t('eq_jump', { value: num(j.change), when: when(j.at) })),
      ...r.series.resets.map((j) => this._t('eq_reset', { value: num(j.change), when: when(j.at) })),
      ...r.series.gaps.map((g) => this._t(g.open ? 'eq_gap_open' : 'eq_gap', { n: g.hours, when: when(g.at) })),
    ];
    var pill = r.issues.length ? this._t('eq_p_config') : r.series.jumps.length ? this._t('eq_p_jump') : r.series.resets.length ? this._t('eq_p_reset') : r.series.gaps.length ? this._t('eq_p_gap') : this._t('eq_p_ok');
    var open = this._eqOpen === r.stat;
    var sub = why.length ? why.join(' · ') : `${r.unit || '—'} · ${this._t('eq_total', { value: num(r.series.total), n: SH_EQ_DAYS })}`;
    var end = `${this._inPill(pill, r.tone === 'good' ? 'good' : r.tone)}<button class="icon-btn" data-action="eq_open" data-stat="${shEsc(r.stat)}" aria-expanded="${open}" aria-label="${shEsc(this._eqName(r.stat))}"><ha-icon icon="mdi:chevron-${open ? 'up' : 'down'}"></ha-icon></button>`;
    var title = `${shEsc(this._eqName(r.stat))} <span class="muted">· ${shEsc(this._t(`eq_k_${r.kind}`))}</span>`;
    return this._inRow(SH_EQ_KINDS[r.kind] || 'mdi:lightning-bolt-outline', title, shEsc(sub), r.tone === 'good' ? '' : r.tone, end) + (open ? this._eqDetail(r, d, num, when) : '');
  },

  // A source opened: the correction a jump would need (read only), the CSV of its hours, the preview of a replacement
  _eqDetail(r, d, num, when) {
    var parts = [];
    for (var j of r.series.jumps) {
      parts.push(this._inRow('mdi:chart-line-variant', shEsc(this._t('eq_fix_title', { when: when(j.at) })), shEsc(this._t('eq_fix', { value: num(j.change) })), 'warn', this._inLink('/developer-tools/statistics', 'mdi:open-in-new', this._t('eq_fix_open'))));
    }
    var unitOf = new Map((d.meta || []).map((m) => [m.statistic_id, m]));
    var mine = unitOf.get(r.stat);
    var candidates = (d.meta || []).filter((m) => m.statistic_id !== r.stat && m.has_sum && (!mine?.unit_class || m.unit_class === mine.unit_class)).map((m) => m.statistic_id).sort();
    var pick = this._draft[`eq_new:${r.stat}`] || '';
    var options = candidates.map((id) => `<option value="${shEsc(id)}"${id === pick ? ' selected' : ''}>${shEsc(this._eqName(id))} · ${shEsc(id)}</option>`).join('');
    var select = `<select class="hsput" data-draft="eq_new:${shEsc(r.stat)}" aria-label="${shEsc(this._t('eq_replace'))}"><option value="">${shEsc(this._t('eq_replace_pick'))}</option>${options}</select>`;
    var preview = pick ? this._eqReplace(r, pick, unitOf) : '';
    var csv = this._button('eq_csv', 'mdi:download', this._t('eq_csv'), { quiet: true, data: { stat: r.stat } });
    return `<div class="eqdetail"><div class="actions"><b class="grow">${shEsc(this._t('eq_replace'))}</b>${select}${csv}</div>${parts.join('')}${preview}<div class="scnote">${shEsc(this._t('eq_readonly'))}</div></div>`;
  },

  _eqReplace(r, pick, unitOf) {
    var key = `eq_first:${pick}`;
    var firstOld = r.series.first;
    this._eqFirst(pick, key);
    var mine = unitOf.get(r.stat);
    var other = unitOf.get(pick);
    var unitOk = (other?.statistics_unit_of_measurement || '') === (mine?.statistics_unit_of_measurement || '') || other?.unit_class === mine?.unit_class;
    var state = this._hass?.states?.[pick];
    var sc = state?.attributes?.state_class;
    var classOk = !state || ['total', 'total_increasing'].includes(sc);
    var rows = [
      this._inRow('mdi:swap-horizontal', shEsc(this._eqName(pick)), shEsc([other?.statistics_unit_of_measurement || '—', sc || this._t('eq_no_state')].join(' · ')), unitOk && classOk ? '' : 'bad', this._inPill(this._t(unitOk && classOk ? 'eq_ok' : 'eq_bad_fit'), unitOk && classOk ? 'good' : 'bad')),
    ];
    var first = this._in?.[key]?.data;
    if (first !== undefined) {
      var lang = this._hass?.language;
      var date = (at) => (at ? new Date(at).toLocaleDateString(lang, { day: 'numeric', month: 'short', year: 'numeric' }) : '—');
      rows.push(this._inRow('mdi:history', shEsc(this._t('eq_history')), shEsc(this._t('eq_history_text', { old: date(this._eqOldFirst?.[r.stat] ?? firstOld), new: date(first) })), 'warn', this._inPill(this._t('eq_break'), 'warn')));
    }
    rows.push(this._inRow('mdi:view-dashboard-outline', shEsc(this._t('eq_follow')), shEsc(this._t('eq_follow_text')), 'info', this._inLink('/config/energy', 'mdi:open-in-new', this._t('eq_settings'))));
    this._eqFirstOld(r.stat);
    return rows.join('');
  },

  // The first month a statistic has (its history, all of it), read once per statistic
  async _eqFirst(id, key) {
    if (this._in?.[key]) return;
    (this._in ??= {})[key] = { busy: true };
    try {
      var answer = await this._hass.callWS({ type: 'recorder/statistics_during_period', start_time: new Date(Date.now() - 20 * 365 * 24 * SH_EQ_HOUR).toISOString(), statistic_ids: [id], period: 'month', types: ['change'] });
      var row = (answer?.[id] || [])[0];
      this._in[key] = { data: row ? (typeof row.start === 'number' ? row.start : Date.parse(row.start)) : null };
    } catch {
      this._in[key] = { data: null };
    }
    if (this._tab === 'database') this._render();
  },

  async _eqFirstOld(stat) {
    this._eqOldFirst ??= {};
    if (stat in this._eqOldFirst) return;
    this._eqOldFirst[stat] = null;
    var key = `eq_first:${stat}`;
    await this._eqFirst(stat, key);
    this._eqOldFirst[stat] = this._in[key]?.data ?? null;
  },

  // The side column: the standing load and the share of each room
  _eqSide(rows, d, standing) {
    var side = [];
    if (standing != null) {
      var year = Math.round((standing * 24 * 365) / 1000);
      side.push(this._scList('mdi:power-sleep', this._t('eq_standing'), '', this._inRow('mdi:power-sleep', `<b>${shEsc(`${standing.toLocaleString(this._hass?.language)} W`)}</b>`, shEsc(this._t('eq_standing_text', { kwh: year.toLocaleString(this._hass?.language) })), 'info')));
    }
    var devices = rows.filter((r) => r.kind === 'device');
    var imports = rows.filter((r) => r.kind === 'grid' && r.role === 'import').reduce((sum, r) => sum + r.series.total, 0);
    if (devices.length) {
      var areas = new Map();
      var tracked = 0;
      for (var r of devices) {
        var entity = this._hass?.entities?.[r.stat];
        var area = entity?.area_id || this._hass?.devices?.[entity?.device_id]?.area_id || '';
        areas.set(area, (areas.get(area) || 0) + r.series.total);
        tracked += r.series.total;
      }
      var list = [...areas].sort((a, b) => b[1] - a[1]).slice(0, 8).map(([area, value]) => {
        var pct = tracked ? Math.round((value / tracked) * 100) : 0;
        var name = area ? this._hass?.areas?.[area]?.name || area : this._t('hs_no_area');
        return `<div class="item dbtable"><ha-icon icon="mdi:texture-box"></ha-icon><div class="who"><div class="n">${shEsc(name)}</div><div class="dbbar"><span style="width:${Math.max(pct, 1)}%"></span></div></div><span class="dbcount"><b>${pct} %</b></span></div>`;
      }).join('');
      var share = imports ? Math.min(100, Math.round((tracked / imports) * 100)) : null;
      side.push(this._scList('mdi:texture-box', this._t('eq_rooms'), share == null ? '' : this._t('eq_tracked', { n: share }), list, shEsc(this._t('eq_rooms_note'))));
    }
    return side.join('');
  },

  _eqCsv(stat) {
    var d = this._eq?.data;
    var series = shEqSeries(d?.stats?.[stat], d?.from, d?.now);
    var lines = ['start,change', ...series.points.map((p) => `${new Date(p.at).toISOString()},${p.change}`)];
    var link = document.createElement('a');
    link.href = URL.createObjectURL(new Blob([`${lines.join('\n')}\n`], { type: 'text/csv' }));
    link.download = `${stat.replace(/[^\w.-]/g, '_')}.csv`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  },

  _eqClick(button, action) {
    var data = button.dataset;
    if (action === 'eq_open') {
      this._eqOpen = this._eqOpen === data.stat ? null : data.stat;
      return this._render();
    }
    if (action === 'eq_refresh') return this._eqLoad(true);
    if (action === 'eq_csv') return this._eqCsv(data.stat);
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_ENERGY_METHODS);

SystemHubPanel.STYLE += `
    .eqdetail { margin:0 0 8px 24px; padding:8px 10px; border-radius:12px; border:1px solid var(--divider-color, #e0e0e0); display:flex; flex-direction:column; gap:6px; }
    .eqdetail select { max-width:100%; }
`;

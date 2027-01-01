// 3.21.0: breaking changes (Updates), broken references (Cleanup), Startup tab, disk forecast (Resources), certificates
// (Security · Logins), inactive automations (Automations), firmware (Silent devices) and the maintenance mode (a
// band over every tab, started from Status). Each reads its own command (system_hub/…) when its tab is shown, kept a
// while, as the Purge and Security tabs do.
import { SH_DOMAIN, shErr, shEsc } from "./core.js";
import { shBytes } from "./network-graphs.js";
import { SystemHubPanel } from "./panel.js";

// The durations offered for the maintenance mode, in minutes (0: until turned off)
export var SH_MT_DURATIONS = [30, 60, 120, 240, 0];
// The Zigbee integrations (their firmware sources differ), as their own names
export var SH_FW_INTEGRATIONS = { zha: 'ZHA', z2m: 'Zigbee2MQTT', deconz: 'deCONZ' };
export var SH_FW_NETWORKS = { zigbee: 'mdi:zigbee', zwave: 'mdi:z-wave', matter: 'mdi:hexagon-multiple-outline', thread: 'mdi:access-point-network', esphome: 'mdi:chip' };

// A day ("YYYY-MM-DD") as a local date: new Date() would read it as UTC midnight, a day early west of UTC
export function shDay(day) {
  var [y, m, d] = String(day).split('-').map(Number);
  return d ? new Date(y, m - 1, d) : new Date(day);
}

export var SH_INSIGHTS_METHODS = {
  // A command read once and kept `ttl` ms (or read again at once with force); the tab drawn again once read
  async _inLoad(key, msg, ttl, force, tab) {
    var cur = (this._in ??= {})[key];
    if (!this._hass?.callWS || (!force && cur && (cur.busy || (cur.at && Date.now() - cur.at < ttl)))) return;
    this._in[key] = { ...(cur || {}), busy: true };
    try {
      this._in[key] = { data: await this._hass.callWS(msg), at: Date.now(), error: null };
    } catch (err) {
      this._in[key] = { ...(cur || {}), busy: false, at: Date.now(), error: shErr(err) };
    }
    if (this.isConnected && (!tab || [tab].flat().includes(this._tab))) this._readRender(force);
  },

  _inData(key) {
    return this._in?.[key]?.data;
  },

  _inRow(icon, name, sub, tone = '', end = '') {
    return this._scRow(icon, name, sub, tone, end);
  },

  _inPill(text, tone = '') {
    return `<span class="pill${tone ? ` ${tone}` : ''}">${shEsc(text)}</span>`;
  },

  _inLink(href, icon, label) {
    return href ? `<a class="act quiet" href="${shEsc(href)}" data-nav="${shEsc(href)}"><ha-icon icon="${icon}"></ha-icon>${shEsc(label)}</a>` : '';
  },

  // ── Maintenance mode ──
  // The band over every tab while it is on: until when, why, +1 h and End
  _mtBand() {
    var m = this._state?.maintenance;
    if (!m?.active) return '';
    // Until when, and how long is left
    var until = m.until ? `${this._t('mt_until', { when: this._mtClock(m.until) })} (${this._t('mt_left', { when: this._rel(m.until) })})` : this._t('mt_no_end');
    var paused = m.paused?.length ? this._count('mt_autos_paused', m.paused.length) : '';
    return `<ha-card class="mtband" role="status"><div class="avatar"><ha-icon icon="mdi:account-wrench-outline"></ha-icon></div>
      <div class="who"><div class="n">${shEsc(this._t('mt_on'))} · ${shEsc(until)}</div><div class="s" title="${shEsc((m.paused || []).join('\n'))}">${shEsc([this._t('mt_paused'), paused, m.reason ? `« ${m.reason} »` : ''].filter(Boolean).join(' · '))}</div></div>
      ${m.until ? this._button('mt_extend', 'mdi:clock-plus-outline', this._t('mt_extend'), { quiet: true }) : ''}${this._button('mt_stop', 'mdi:stop-circle-outline', this._t('mt_stop'), { quiet: true })}</ha-card>`;
  },

  _mtClock(iso) {
    var d = new Date(iso);
    var opts = { hour: '2-digit', minute: '2-digit' };
    if (d.toDateString() !== new Date().toDateString()) Object.assign(opts, { weekday: 'short', day: 'numeric' });
    return d.toLocaleString(this._hass?.language, opts);
  },

  // Status tab: the button that opens the form, or the form (motif, duration)
  _mtControl() {
    if (this._state?.maintenance?.active) return '';
    if (!this._mtForm) return this._button('mt_open', 'mdi:account-wrench-outline', this._t('mt_start'), { quiet: true });
    var chosen = this._mtForm.minutes;
    var chips = SH_MT_DURATIONS.map(
      (m) => `<button class="btab${m === chosen ? ' on' : ''}" data-action="mt_minutes" data-minutes="${m}" aria-pressed="${m === chosen}">${shEsc(m ? this._t(m < 60 ? 'mt_min' : 'mt_hours', { n: m < 60 ? m : m / 60 }) : this._t('mt_no_end_short'))}</button>`,
    ).join('');
    return `<div class="confirm mtform" role="dialog" aria-label="${shEsc(this._t('mt_start'))}">
      <span class="s">${shEsc(this._t('mt_explain'))}</span>
      <label class="box"><input data-draft="mt_reason" type="text" maxlength="100" placeholder="${shEsc(this._t('mt_reason'))}" aria-label="${shEsc(this._t('mt_reason'))}" value="${shEsc(this._draft.mt_reason || '')}"></label>
      <div class="btabs" role="group">${chips}</div>
      ${this._mtTargets()}
      ${this._button('mt_go', 'mdi:account-wrench-outline', this._t('mt_go'), { primary: true, busy: this._busy.mt_start })}${this._button('mt_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`;
  },

  // The automations to pause: by label or area (a chip each), counted as they will be, on now
  _mtTargets() {
    var f = this._mtForm;
    if (!f.labels) {
      f.labels = [];
      this._hass.callWS({ type: 'config/label_registry/list' }).then((list) => {
        f.labels = (list || []).map((l) => ({ id: l.label_id, name: l.name }));
        this._render();
      }).catch(() => {});
    }
    var areas = Object.values(this._hass.areas || {}).map((a) => ({ id: a.area_id, name: a.name }));
    var pick = (kind, items) => items.map((i) => {
      var on = (f[kind] || []).includes(i.id);
      return `<button class="btab${on ? ' on' : ''}" data-action="mt_pick" data-kind="${kind}" data-id="${shEsc(i.id)}" aria-pressed="${on}">${shEsc(i.name)}</button>`;
    }).join('');
    var n = this._mtCount();
    return `<div class="s">${shEsc(this._t('mt_pause_autos'))}</div>
      ${f.labels.length ? `<div class="btabs" role="group" aria-label="${shEsc(this._t('mt_by_label'))}"><span class="s">${shEsc(this._t('mt_by_label'))}</span>${pick('pickLabels', f.labels)}</div>` : ''}
      ${areas.length ? `<div class="btabs" role="group" aria-label="${shEsc(this._t('mt_by_area'))}"><span class="s">${shEsc(this._t('mt_by_area'))}</span>${pick('pickAreas', areas)}</div>` : ''}
      ${n !== null ? `<span class="s">${shEsc(this._t('mt_autos_will', { n }))}</span>` : ''}`;
  },

  // How many automations on now the chosen labels and areas name (null: nothing chosen)
  _mtCount() {
    var f = this._mtForm;
    var labels = f.pickLabels || [];
    var areas = f.pickAreas || [];
    if (!labels.length && !areas.length) return null;
    var entities = this._hass.entities || {};
    var devices = this._hass.devices || {};
    return Object.values(entities).filter((e) => {
      if (!e.entity_id.startsWith('automation.') || this._hass.states?.[e.entity_id]?.state !== 'on') return false;
      var area = e.area_id || devices[e.device_id]?.area_id;
      return (e.labels || []).some((l) => labels.includes(l)) || (area && areas.includes(area));
    }).length;
  },

  async _mtCall(action, extra = {}) {
    if (this._busy[`mt_${action}`]) return; // a double click starts it once
    this._busy[`mt_${action}`] = true;
    this._render();
    try {
      var state = await this._hass.callWS({ type: 'system_hub/maintenance', action, ...extra });
      this._state = { ...this._state, maintenance: state };
      this._mtForm = null;
      if (action === 'start') delete this._draft.mt_reason;
    } catch (err) {
      this._toast(this._t('failed', { error: shErr(err) }));
    }
    delete this._busy[`mt_${action}`];
    this._render();
  },

  // ── Breaking changes (Updates tab, Core's card) ──
  _bcCore() {
    if (!this._state?.modules?.includes('marketplace')) return null;
    this._inLoad('bc', { type: 'system_hub/breaking_changes' }, 3600000, false, 'marketplace');
    return this._inData('bc');
  },

  // The pill and the list on Core's card: the changes that concern this instance, the others counted
  _bcBlock(u) {
    var bc = this._bcCore();
    if (!bc || (u.latest && bc.version && bc.version !== u.latest)) return { pill: '', body: '' };
    if (bc.error) return { pill: '', body: `<div class="s bcnote">${shEsc(this._t(bc.error === 'unreachable' ? 'bc_unreachable' : 'bc_no_notes'))}</div>` };
    var n = bc.relevant.length;
    var pill = n ? this._inPill(this._t('bc_n', { n }), 'bad') : this._inPill(this._t('bc_none'), 'good');
    var rows = bc.relevant
      .map((r) => `<div class="bcitem"><ha-icon icon="mdi:alert-outline"></ha-icon><div><b>${shEsc(r.name)}</b><div class="s">${shEsc(r.summary)}</div></div></div>`)
      .join('');
    var others = bc.others ? `<div class="s bcnote"><ha-icon icon="mdi:check"></ha-icon>${shEsc(this._t('bc_others', { n: bc.others }))}</div>` : '';
    // Several releases skipped: only the latest one's notes are read
    if (bc.skipped) others += `<div class="s bcnote">${shEsc(this._t('bc_skipped', { version: bc.version }))}</div>`;
    return { pill, body: n || others ? `<div class="bclist">${n ? `<div class="bchead">${shEsc(this._t('bc_title'))}</div>${rows}` : ''}${others}</div>` : '' };
  },

  // Whether release notes tell of a breaking change: "breaking change(s)", "Breaking:", a "Breaking" heading or BREAKING.
  // "No breaking change" and "Breaking changes: none" are not one, nor is a fix of something "breaking the layout"
  _bcTold(notes) {
    if (typeof notes !== 'string') return false;
    var told = notes
      .replace(/\b(no|without|non|not any|zero)\b[\s*_-]*(\w+[\s*_-]+)?breaking\b/gi, '')
      .replace(/\bbreaking([\s*_-]+changes?)?[\s*_:#-]*\b(none|nothing|n\/a)\b(?!\s+of\b)/gi, '');
    return /\bbreaking[\s*_-]+changes?\b|\bbreaking[\s*_]*:|^[^\w\n]*breaking[^\w\n]*$/im.test(told) || /\bBREAKING\b/.test(told);
  },

  // The pill of a Marketplace or device update with a breaking change
  _bcFlag(told) {
    return told ? this._inPill(this._t('bc_flag'), 'bad') : '';
  },

  // ── Broken references (Cleanup tab) ──
  _rfViews(view) {
    var count = this._state?.orphans?.broken;
    var tab = (v, label) => `<button class="btab${v === view ? ' on' : ''}" data-action="rf_view" data-view="${v}" aria-pressed="${v === view}">${shEsc(label)}</button>`;
    var left = this._state?.orphans?.leftovers;
    return `<div class="btabs nviews" role="group">${tab('orphans', this._t('rf_view_orphans'))}${tab('refs', count ? `${this._t('rf_view_refs')} · ${count}` : this._t('rf_view_refs'))}${tab(
      'leftovers',
      left ? `${this._t('lo_view')} · ${left}` : this._t('lo_view'),
    )}${tab('usage', this._t('uu_view'))}${tab('inventory', this._t('iv_view'))}${tab('helpers', this._t('hr_view'))}${tab('dashboards', this._t('dr_view'))}</div>`;
  },

  _references() {
    this._inLoad('rf', { type: 'system_hub/references' }, 300000, false, 'orphans');
    var rf = this._in?.rf;
    var head = this._rfViews('refs');
    if (!rf?.data) {
      var note = rf?.error ? shEsc(this._t('failed', { error: rf.error })) : this._spinner(this._t('loading'));
      return `${head}<ha-card class="note">${note}</ha-card>`;
    }
    var d = rf.data;
    var kinds = ['automation', 'script', 'scene', 'helper', 'group', 'integration', 'dashboard'];
    var icons = {
      automation: 'mdi:robot-outline',
      script: 'mdi:script-text-outline',
      scene: 'mdi:palette-outline',
      helper: 'mdi:tools',
      group: 'mdi:group',
      integration: 'mdi:puzzle-outline',
      dashboard: 'mdi:view-dashboard-outline',
    };
    // Helpers, groups and integrations get a tile once one of them is broken: few have any
    var tiles = kinds.filter((k) => !['helper', 'group', 'integration'].includes(k) || d.counts[k]).map((k) => this._tile(icons[k], `<b>${d.counts[k] || 0}</b>`, this._t(`rf_kind_${k}`), d.counts[k] ? 'warn' : 'good'));
    var actions = `<div class="actions">${head}<span class="grow"></span><span class="scnote">${shEsc(this._t('sc_scanned', { when: this._scWhen(d.checked) }))}</span>
      ${this._button('rf_scan', 'mdi:magnify-scan', this._t('rf_scan'), { quiet: true, busy: rf.busy })}</div>`;
    // What a gone reference is, by type: its icon, its words, and the family its filter groups it in
    var types = {
      entity: ['mdi:link-variant-off', 'rf_gone_entity', 'entity'],
      device: ['mdi:devices', 'rf_gone_device', 'device'],
      action: ['mdi:lightning-bolt-outline', 'rf_gone_action', 'action'],
      notify: ['mdi:bell-off-outline', 'rf_gone_notify', 'action'],
      area: ['mdi:texture-box', 'rf_gone_area', 'place'],
      floor: ['mdi:home-floor-1', 'rf_gone_floor', 'place'],
      label: ['mdi:label-off-outline', 'rf_gone_label', 'place'],
      zone: ['mdi:map-marker-off-outline', 'rf_gone_zone', 'place'],
      trigger_id: ['mdi:identifier', 'rf_gone_trigger_id', 'trigger_id'],
      source: ['mdi:link-variant-off', 'rf_gone_source', 'source'],
      member: ['mdi:link-variant-off', 'rf_gone_member', 'source'],
      option: ['mdi:link-variant-off', 'rf_gone_option', 'entity'],
    };
    var family = (r) => (types[r.type] || types.entity)[2];
    var counted = {};
    for (var item of d.items) for (var r of item.refs) counted[family(r)] = (counted[family(r)] || 0) + 1;
    var only = this._rfType && counted[this._rfType] ? this._rfType : '';
    var chip = (f, label, n) => `<button class="btab${f === only ? ' on' : ''}" data-action="rf_type" data-type="${f}" aria-pressed="${f === only}">${shEsc(label)} · ${n}</button>`;
    var families = ['entity', 'device', 'action', 'place', 'trigger_id', 'source'].filter((f) => counted[f]);
    var filter = families.length > 1 ? `<div class="btabs rftypes" role="group">${chip('', this._t('rf_type_all'), d.count)}${families.map((f) => chip(f, this._t(`rf_type_${f}`), counted[f])).join('')}</div>` : '';
    var items = d.items
      .map((item) => {
        var shown = item.refs.filter((ref) => !only || family(ref) === only);
        if (!shown.length) return '';
        var refs = shown
          .map((ref) => {
            var key = `${item.id}|${ref.id}`;
            var [icon, words] = types[ref.type] || types.entity;
            var hint = ref.suggestion ? this._t(ref.type === 'action' || ref.type === 'notify' ? 'rf_suggest_action' : 'rf_suggest', { id: ref.suggestion }) : '';
            var known = ref.type === 'trigger_id' && ref.known?.length ? this._t('rf_trigger_ids', { ids: ref.known.join(', ') }) : '';
            var sub = [this._t(words), hint, known].filter(Boolean).join(' · ');
            var where = (ref.paths || []).map((path) => ` · <code>${shEsc(path)}</code>`).join('') + (ref.more ? ` · +${Number(ref.more)}` : '');
            var row = { ...ref, key: ref.key || key };
            return this._inRow(icon, `<code>${shEsc(ref.id)}</code>`, shEsc(sub) + where, 'warn', this._lcPills(ref) + this._fxButton(item, ref) + this._lcHide(row)) +
              this._lcMenuRow({ key: row.key, fp: ref.fp || '', source: item.id, what: ref.type, labels: item.labels });
          })
          .join('');
        var sub = [this._t(`rf_kind1_${item.kind}`), item.domain ? item.domain : '', item.last_triggered ? this._t('rf_ran', { when: this._rel(item.last_triggered) }) : ''].filter(Boolean).join(' · ');
        var end = this._inPill(this._t('rf_n', { n: item.refs.length }), 'bad') + this._inLink(item.edit, 'mdi:pencil-outline', this._t('rf_edit'));
        return `<div class="rfgroup">${this._inRow(icons[item.kind] || icons.automation, shEsc(item.name), shEsc(sub), '', end)}<div class="rfrefs">${refs}</div></div>`;
      })
      .join('');
    var list = this._scList(
      'mdi:link-variant-off',
      this._t('rf_title'),
      String(d.count),
      items || this._inRow('mdi:check-circle-outline', '', shEsc(this._t('rf_none'))),
      d.ignored ? shEsc(this._t('rf_ignored', { n: d.ignored })) : '',
    );
    var checks = d.checks || [];
    var labels = { source: 'rf_gone_source', never: 'au_never_true' };
    var checksHtml = ['confirmed', 'review', 'incomplete'].map((level) => {
      var group = checks.filter((row) => row.confidence === level);
      if (!group.length) return '';
      var rows = group.map((row) => {
        var key = `${row.source}|${row.code}|${row.id}`;
        var hint = row.devices ? this._rfInto(row.devices) : row.suggestion ? this._t(row.code === 'action' || row.code === 'notify' ? 'rf_suggest_action' : 'rf_suggest', { id: row.suggestion }) : '';
        var label = this._t(labels[row.code] || types[row.code]?.[1] || `rf_check_${row.code}`);
        var end = this._lcPills(row) + this._inLink(row.edit, 'mdi:pencil-outline', this._t('rf_edit'));
        var ctx = { key: row.key || key, fp: row.fp || '', source: row.source, what: row.code, labels: row.labels };
        if (level !== 'incomplete') end += this._lcHide(ctx);
        var where = row.path ? ` · <code>${shEsc(row.path)}</code>` : '';
        return this._inRow('mdi:clipboard-check-outline', shEsc(row.source), shEsc([label, row.id, hint].filter(Boolean).join(' · ')) + where, level === 'confirmed' ? 'bad' : 'warn', end) +
          (level !== 'incomplete' ? this._lcMenuRow(ctx) : '');
      }).join('');
      return this._scList('mdi:clipboard-text-search-outline', `${this._t('rf_check_checks')} · ${this._t(`rf_check_${level}`)}`, String(group.length), rows, level === 'review' ? shEsc(this._t('rf_review_note')) : '');
    }).join('');
    var hidden = d.hidden || [];
    var shownCount = d.count + checks.filter((row) => row.confidence !== 'incomplete').length;
    var views = this._lcViews(shownCount, hidden.length);
    if (this._lcView === 'hidden') return `<div class="tiles">${tiles.join('')}</div>${actions}${views}${this._message('rf')}${this._lcHidden(d)}`;
    return `<div class="tiles">${tiles.join('')}</div>${actions}${views}${filter}${this._message('rf')}${this._fxBand()}${list}${checksHtml}${this._rfSplit(d.split || [], icons)}${this._fxDialog()}`;
  },

  // The devices a split one became, each with its integration
  _rfInto(devices) {
    return this._t('rf_split_into', { names: devices.map((x) => (x.integration ? `${x.name} (${this._integrationName(x.integration)})` : x.name)).join(', ') });
  },

  // What names the old ID of a device Home Assistant split: nothing broken, listed for information after the rest
  _rfSplit(items, icons) {
    if (!items.length) return '';
    var n = 0;
    var rows = items.map((item) => {
      var refs = item.refs.map((ref) => {
        n += 1;
        var ctx = { key: ref.key, fp: ref.fp || '', source: item.id, what: ref.type, labels: item.labels };
        var links = ref.devices.map((x) => {
          var href = shEsc(`/config/devices/device/${encodeURIComponent(x.id)}`);
          return `<a href="${href}" data-nav="${href}">${shEsc(x.integration ? `${x.name} (${this._integrationName(x.integration)})` : x.name)}</a>`;
        });
        // Every device that took over in full, on as many lines as it takes
        return `<div class="item"><ha-icon icon="mdi:devices"></ha-icon><div class="who"><div class="n"><code>${shEsc(ref.id)}</code></div><div class="s wrap">${links.join('')}</div></div>${this._lcHide(ctx)}</div>${this._lcMenuRow(ctx)}`;
      });
      return `<div class="rfgroup">${this._inRow(icons[item.kind] || icons.automation, shEsc(item.name), shEsc(this._t(`rf_kind1_${item.kind}`)), '', this._inLink(item.edit, 'mdi:pencil-outline', this._t('rf_edit')))}<div class="rfrefs">${refs.join('')}</div></div>`;
    });
    return this._scList('mdi:call-split', this._t('rf_split_title'), String(n), rows.join(''), shEsc(this._t('rf_split_note')));
  },

  // ── Leftovers (Cleanup tab) ──
  // What stays behind once nothing uses it: resources, www files, blueprints, custom integrations, labels, areas,
  // floors. Removing asks first, in a band over the list; the www files are picked with checkboxes.
  _leftovers() {
    this._inLoad('lo', { type: 'system_hub/leftovers' }, 300000, false, 'orphans');
    var lo = this._in?.lo;
    var head = this._rfViews('leftovers');
    if (!lo?.data) {
      var note = lo?.error ? shEsc(this._t('failed', { error: lo.error })) : this._spinner(this._t('loading'));
      return `${head}<ha-card class="note">${note}</ha-card>`;
    }
    var d = lo.data;
    var c = d.counts || {};
    var sel = (this._loSel ??= new Set());
    var tiles = [
      this._tile('mdi:view-dashboard-outline', `<b>${c.resource || 0}</b>`, this._t('lo_resources'), d.resource.some((r) => r.problem === 'missing') ? 'bad' : c.resource ? 'warn' : 'good'),
      this._tile('mdi:file-outline', `<b>${c.file || 0}</b>${d.size ? ` · ${shEsc(shBytes(d.size))}` : ''}`, this._t('lo_files'), c.file ? 'warn' : 'good'),
      this._tile('mdi:puzzle-outline', `<b>${c.integration || 0}</b>`, this._t('lo_integrations'), d.integration.some((i) => i.broken) ? 'bad' : c.integration ? 'warn' : 'good'),
    ];
    var actions = `<div class="actions">${head}<span class="grow"></span><span class="scnote">${shEsc(this._t('sc_scanned', { when: this._scWhen(d.checked) }))}</span>
      ${this._button('rf_lo_scan', 'mdi:magnify-scan', this._t('rf_scan'), { quiet: true, busy: lo.busy })}</div>`;
    var ignore = (kind, id) => this._button('rf_lo_ignore', 'mdi:eye-off-outline', this._t('sc_ignore'), { quiet: true, data: { key: `${kind}|${id}` }, busy: this._busy[`rf_lo_ignore:${kind}|${id}`] });
    var remove = (kind, ids, label = this._t('orph_remove')) => this._button('rf_lo_ask', 'mdi:delete-outline', label, { quiet: true, data: { kind, ids: JSON.stringify(ids) } });
    var ask = this._loAsk;
    var confirm = (kind) =>
      ask?.kind === kind
        ? `<div class="note warn loask"><ha-icon icon="mdi:alert-outline"></ha-icon><span class="grow">${shEsc(this._t(kind === 'file' ? 'lo_confirm_files' : 'lo_confirm', { n: ask.ids.length }))}</span>
          ${this._button('rf_lo_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}${this._button('rf_lo_remove', 'mdi:delete-outline', this._t('orph_remove'), { primary: true, danger: true, busy: this._busy.rf_lo_remove })}</div>`
        : '';
    var cards = [];
    if (d.resource.length) {
      var rows = d.resource
        .map((r) => {
          var sub = r.problem === 'missing' ? this._t('lo_res_missing') : this._t('lo_res_duplicate', { url: r.of });
          var end = this._inPill(this._t(r.problem === 'missing' ? 'lo_missing' : 'lo_duplicate'), r.problem === 'missing' ? 'bad' : 'warn') + (r.removable ? remove('resource', [r.id], this._t('lo_remove_resource')) : '') + ignore('resource', r.id);
          return this._inRow('mdi:view-dashboard-outline', `<code>${shEsc(r.url)}</code>`, shEsc(sub), r.problem === 'missing' ? 'bad' : 'warn', end);
        })
        .join('');
      cards.push(this._scList('mdi:view-dashboard-outline', this._t('lo_resources'), String(d.resource.length), confirm('resource') + rows));
    }
    if (d.file.length) {
      var picked = d.file.filter((f) => sel.has(f.id));
      var bar = `<div class="actions lobar"><input type="checkbox" data-action="rf_lo_all" aria-label="${shEsc(this._t('orph_select_all', { n: d.file.length }))}"${picked.length === d.file.length ? ' checked' : ''}>
        <span class="muted">${shEsc(this._t('lo_selected', { n: picked.length, size: shBytes(picked.reduce((sum, f) => sum + f.size, 0)) }))}</span><span class="grow"></span>
        ${picked.length ? remove('file', picked.map((f) => f.id), this._t('lo_remove_selected')) : ''}</div>`;
      var fileRows = d.file
        .map((f) => {
          var box = `<input type="checkbox" data-action="rf_lo_sel" data-id="${shEsc(f.id)}"${sel.has(f.id) ? ' checked' : ''} aria-label="${shEsc(f.id)}">`;
          var sub = [shBytes(f.size), f.modified ? this._t('lo_modified', { when: this._rel(new Date(f.modified * 1000).toISOString()) }) : '', f.folder ? this._t('lo_card_folder') : ''].filter(Boolean).join(' · ');
          return `<div class="item">${box}<ha-icon icon="${f.folder ? 'mdi:folder-outline' : 'mdi:file-outline'}"></ha-icon><div class="who"><div class="n"><code>www/${shEsc(f.id)}</code></div><div class="s">${shEsc(sub)}</div></div>${ignore('file', f.id)}</div>`;
        })
        .join('');
      var fileNote = [this._t('lo_files_note'), d.truncated ? this._t('lo_truncated') : ''].filter(Boolean).join(' ');
      cards.push(this._scList('mdi:file-outline', this._t('lo_files'), String(d.file.length), bar + confirm('file') + fileRows, shEsc(fileNote)));
    }
    var other = [
      ...d.integration.map((i) =>
        this._inRow(
          'mdi:puzzle-outline',
          `${shEsc(i.name)} <code>custom_components/${shEsc(i.id)}</code>`,
          shEsc([this._t(i.broken ? 'lo_integration_broken' : 'lo_integration_unused'), shBytes(i.size)].join(' · ')),
          i.broken ? 'bad' : 'warn',
          this._inPill(this._t(i.broken ? 'lo_broken' : 'lo_unused'), i.broken ? 'bad' : 'warn') + ignore('integration', i.id),
        ),
      ),
    ];
    if (other.length) cards.push(this._scList('mdi:broom', this._t('lo_other'), String(other.length), other.join('')));
    if (d.truncated && !d.file.length) cards.push(`<ha-card class="note warn">${shEsc(this._t('rf_check_incomplete'))} · ${shEsc(this._t('lo_files_note'))}</ha-card>`);
    var empty = cards.length ? '' : `<ha-card class="list">${this._inRow('mdi:check-circle-outline', '', shEsc(this._t('lo_none')))}</ha-card>`;
    var ignored = d.ignored ? `<div class="scnote">${shEsc(this._t('rf_ignored', { n: d.ignored }))}</div>` : '';
    return `<div class="tiles">${tiles.join('')}</div>${actions}${this._message('lo')}${cards.join('')}${empty}${ignored}`;
  },

  // ── Host health (System group) ──
  // What the Supervisor says is wrong (its codes in words; an unknown code as it is), the fixes it suggests, and the
  // host's vitals: a reboot it waits for, disk wear, the clock, under-voltage
  _hhWords(kind, code) {
    var key = `hh_${kind}_${code}`;
    var words = this._t(key);
    return words !== key ? words : code;
  },

  _hhFolderLabel(id) {
    var key = `hh_bk_folder_${id.replace('/', '_')}`;
    var label = this._t(key);
    return label !== key ? label : id;
  },

  _hhMissingLabel(item) {
    if (item.kind === 'homeassistant') return this._t('hh_bk_part_ha');
    if (item.kind === 'database') return this._t('hh_bk_part_db');
    if (item.kind === 'folder') return this._hhFolderLabel(item.id);
    return item.name || item.slug || '';
  },

  _hostHealth() {
    var h = this._state.host;
    if (!h || h.loading) return `<ha-card class="note">${this._spinner(this._t('loading'))}</ha-card>`;
    var host = h.host || {};
    var wear = typeof host.disk_life_time === 'number' ? Math.round(host.disk_life_time) : null;
    var wearTone = wear === null ? '' : wear >= 90 ? 'bad' : wear >= 75 ? 'warn' : 'good';
    var problems = h.unhealthy.length + h.unsupported.length;
    var bkCheck = h.issues.some((i) => i.type === 'no_current_backup') ? h.backup_check : null;
    var activeIssues = bkCheck?.status === 'covered' ? h.issues.filter((i) => i.type !== 'no_current_backup') : h.issues;
    var issuesTone = bkCheck?.status === 'none' ? 'bad' : activeIssues.length ? 'warn' : 'good';
    var tiles = [
      this._tile('mdi:alert-circle-outline', `<b>${problems}</b>`, this._t('hh_tile_problems'), h.unhealthy.length ? 'bad' : problems ? 'warn' : 'good'),
      this._tile('mdi:wrench-outline', `<b>${h.issues.length}</b>`, this._t('hh_tile_issues'), issuesTone),
      this._tile('mdi:restart', `<b>${h.reboot ? 1 : 0}</b>`, this._t('hh_tile_reboot'), h.reboot ? 'warn' : 'good'),
      this._tile('mdi:sd', wear === null ? '—' : `<b>${wear} %</b>`, this._t('hh_tile_wear'), wearTone),
    ];
    var actions = `<div class="actions">${this._message('hh')}<span class="grow"></span>${h.error ? `<span class="msg warn-text">${shEsc(this._t('failed', { error: h.error }))}</span>` : ''}
      ${this._button('hh_scan', 'mdi:magnify-scan', this._t('rf_scan'), { quiet: true, busy: this._busy.hh_scan })}</div>`;
    var fix = (s) =>
      this._button('hh_apply', 'mdi:auto-fix', this._t('hh_apply', { fix: this._hhWords('fix', s.type) }), {
        quiet: true,
        data: { uuid: s.uuid, ...(s.type === 'create_full_backup' ? { kind: 'create_full_backup' } : {}) },
        busy: this._busy[`hh_apply:${s.uuid}`],
      });
    var bkLocation = () => {
      var target = h.backup_target;
      if (target?.location === 'mount' && target.mount) return this._t('hh_bk_target_mount', { mount: target.mount });
      if (target?.location === 'local') return this._t('hh_bk_target_local');
      return this._t('hh_bk_target_unknown');
    };
    var rows = [
      ...h.unhealthy.map((code) => this._inRow('mdi:alert-circle-outline', shEsc(this._t('hh_unhealthy', { what: this._hhWords('unhealthy', code) })), `<code>${shEsc(code)}</code> · ${shEsc(this._t('hh_unhealthy_hint'))}`, 'bad', this._inPill(this._t('hh_pill_unhealthy'), 'bad'))),
      ...h.unsupported.map((code) => this._inRow('mdi:alert-outline', shEsc(this._t('hh_unsupported', { what: this._hhWords('unsupported', code) })), `<code>${shEsc(code)}</code> · ${shEsc(this._t('hh_unsupported_hint'))}`, 'warn', this._inPill(this._t('hh_pill_unsupported'), 'warn'))),
      ...h.issues.map((i) => {
        var icon = 'mdi:wrench-outline';
        var tone = 'warn';
        var pill = '';
        var sub = [i.reference ? `${i.context} · ${i.reference}` : i.context, ...i.suggestions.map((s) => this._t('hh_suggested', { fix: this._hhWords('fix', s.type) }))].filter(Boolean).join(' · ');
        if (i.type === 'no_current_backup') {
          icon = 'mdi:alert';
          if (bkCheck?.status === 'covered') {
            icon = 'mdi:check-circle-outline';
            tone = 'good';
            pill = this._inPill(this._t('hh_bk_pill_covered'), 'good');
            var when = bkCheck.backup_date ? this._rel(bkCheck.backup_date) : '—';
            var opt = bkCheck.excluded_optional?.length ? this._t('hh_bk_excluded_opt', { items: bkCheck.excluded_optional.map((f) => this._hhFolderLabel(f)).join(', ') }) : '';
            sub = [this._t('hh_bk_covered', { name: bkCheck.backup_name || '—', when }), opt, this._t('hh_bk_supervisor_origin')].filter(Boolean).join(' · ');
          } else if (bkCheck?.status === 'partial') {
            icon = 'mdi:alert-outline';
            pill = this._inPill(this._t('hh_bk_pill_partial'), 'warn');
            var whenPartial = bkCheck.backup_date ? this._rel(bkCheck.backup_date) : '—';
            var missing = (bkCheck.missing || []).map((m) => this._hhMissingLabel(m)).join(', ');
            sub = [this._t('hh_bk_partial', { name: bkCheck.backup_name || '—', when: whenPartial, missing }), bkCheck.unverified?.length ? this._t('hh_bk_unverified') : ''].filter(Boolean).join(' · ');
          } else if (bkCheck?.status === 'none') {
            icon = 'mdi:alert-circle-outline';
            tone = 'bad';
            pill = this._inPill(this._t('hh_bk_pill_none'), 'bad');
            sub = [this._t('hh_bk_none', { days: bkCheck.days_until_stale ?? 30 }), this._t('hh_backup_hint')].join(' · ');
          } else if (bkCheck?.status === 'unknown') {
            pill = this._inPill(this._t('hh_bk_pill_unknown'), 'warn');
            sub = [this._t('hh_bk_unknown'), this._t('hh_backup_hint')].join(' · ');
          } else {
            sub = this._t('hh_backup_hint');
          }
        }
        var end = pill + i.suggestions.map(fix).join('') + this._button('hh_dismiss', 'mdi:eye-off-outline', this._t('hh_dismiss'), { quiet: true, data: { uuid: i.uuid }, busy: this._busy[`hh_dismiss:${i.uuid}`] }) + this._button('hh_ignore', 'mdi:eye-off-outline', this._t('hh_always_ignore'), { quiet: true, data: { key: i.key }, busy: this._busy[`hh_ignore:${i.key}`] });
        var row = this._inRow(icon, shEsc(this._hhWords('issue', i.type)), shEsc(sub), tone, end);
        var full = i.suggestions.find((s) => s.type === 'create_full_backup' && this._confirm === `hh_apply:${s.uuid}`);
        if (!full) return row;
        var confirm = `<div class="confirm" role="alertdialog"><span class="grow">${shEsc(this._t('hh_bk_confirm_full', { encryption: this._t('hh_bk_target_unencrypted'), location: bkLocation() }))}</span>
          ${this._button('hh_apply_confirm', 'mdi:content-save-outline', this._t('hh_apply', { fix: this._hhWords('fix', full.type) }), { primary: true, data: { uuid: full.uuid }, busy: this._busy[`hh_apply:${full.uuid}`] })}
          ${this._button('hh_apply_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`;
        return `${row}${confirm}`;
      }),
    ];
    var supervisor = this._scList('mdi:lifebuoy', this._t('hh_supervisor'), String(rows.length), rows.length ? `<div class="hhissues">${rows.join('')}</div>` : this._inRow('mdi:check-circle-outline', '', shEsc(this._t('hh_none'))), shEsc(this._t('hh_note')));
    // Always ignored: listed apart, even while the Supervisor does not raise them
    var ignored = (h.ignored_issues || []).map((i) =>
      this._inRow(
        'mdi:eye-off-outline',
        shEsc(this._hhWords('issue', i.type)),
        shEsc([i.context, i.reference].filter(Boolean).join(' · ')),
        '',
        this._button('hh_unignore', 'mdi:eye-outline', this._t('sc_unignore'), { quiet: true, data: { key: i.key }, busy: this._busy[`hh_unignore:${i.key}`] }),
      ),
    );
    if (ignored.length) supervisor += this._scList('mdi:eye-off-outline', this._t('hh_ignored'), String(ignored.length), `<div class="hhissues">${ignored.join('')}</div>`, shEsc(this._t('hh_ignored_note')));
    var ok = (good) => this._inPill(this._t(good ? 'st_all_good' : 'hh_to_watch'), good ? 'good' : 'warn');
    var vitals = [
      h.reboot
        ? this._inRow('mdi:restart', shEsc(this._t('hh_reboot')), shEsc(this._t('hh_reboot_hint')), 'warn', this._haButtons().includes('reboot') ? this._button('ha_ask:reboot', 'mdi:restart', this._t('ha_reboot'), { danger: true }) : '')
        : this._inRow('mdi:restart', shEsc(this._t('hh_reboot_none')), '', '', ok(true)),
      wear === null ? '' : this._inRow('mdi:sd', shEsc(this._t('hh_wear', { n: wear })), shEsc(this._t('hh_wear_hint')), wearTone === 'good' ? '' : wearTone, ok(wearTone === 'good')),
      h.under_voltage === null || h.under_voltage === undefined ? '' : this._inRow('mdi:flash-alert-outline', shEsc(this._t(h.under_voltage ? 'hh_voltage_bad' : 'hh_voltage_ok')), shEsc(this._t('hh_voltage_hint')), h.under_voltage ? 'warn' : '', ok(!h.under_voltage)),
      host.dt_synchronized === null || host.dt_synchronized === undefined ? '' : this._inRow('mdi:clock-check-outline', shEsc(this._t(host.dt_synchronized ? 'hh_clock_ok' : 'hh_clock_bad')), shEsc(host.use_ntp ? 'NTP' : ''), host.dt_synchronized ? '' : 'warn', ok(host.dt_synchronized)),
      host.operating_system ? this._inRow('mdi:harddisk', shEsc(host.operating_system), shEsc([host.chassis, host.deployment].filter(Boolean).join(' · ')), '', '') : '',
    ].join('');
    var hostCard = this._scList('mdi:chip', this._t('hh_host'), '', vitals);
    // As the mockup: what the Supervisor reports, the host's vitals in the column beside it
    return `<div class="tiles">${tiles.join('')}</div>${actions}${this._split(supervisor, hostCard)}${this._haDialog()}`;
  },

  // ── Automations: why, dry run, audit ──
  // Why an automation did not run (its traces over a period), what one would do now (nothing run), and what is
  // written wrong in all of them. Each card reads on demand.
  _auInsights() {
    var states = Object.values(this._hass?.states || {});
    var autos = states.filter((s) => s.entity_id.startsWith('automation.')).sort((a, b) => String(a.attributes.friendly_name || a.entity_id).localeCompare(String(b.attributes.friendly_name || b.entity_id)));
    var runnable = [...autos, ...states.filter((s) => s.entity_id.startsWith('script.'))];
    var name = (s) => s.attributes.friendly_name || s.entity_id;
    var options = (list, chosen) => list.map((s) => `<option value="${shEsc(s.entity_id)}"${s.entity_id === chosen ? ' selected' : ''}>${shEsc(name(s))}</option>`).join('');
    var whyPick = this._draft.au_why || autos[0]?.entity_id || '';
    var hours = this._draft.au_hours || '24';
    var why = this._in?.au_why;
    var whyRows = '';
    if (why?.error) whyRows = this._inRow('mdi:alert-outline', shEsc(this._t('failed', { error: why.error })), '', 'warn');
    else if (why?.data) {
      var w = why.data;
      var endings = { finished: ['mdi:check-circle-outline', 'good'], failed_conditions: ['mdi:filter-off-outline', 'bad'], failed_single: ['mdi:lock-clock', 'warn'], failed_max_runs: ['mdi:lock-clock', 'warn'], error: ['mdi:alert-circle-outline', 'bad'], aborted: ['mdi:stop-circle-outline', 'warn'] };
      var rows = [];
      if (!w.enabled) rows.push(this._inRow('mdi:power', shEsc(this._t('au_off')), shEsc(this._t('au_off_hint')), 'bad', this._inPill(this._t('au_blocking'), 'bad')));
      if (!w.runs) rows.push(this._inRow('mdi:timer-sand', shEsc(this._t('au_no_run', { n: w.hours })), shEsc(this._t(w.traced ? 'au_no_run_hint' : 'au_no_trace')), 'warn'));
      for (var [ending, count] of Object.entries(w.counts)) {
        var [icon, tone] = endings[ending] || ['mdi:help-circle-outline', ''];
        var blocked = ending === 'failed_conditions' ? w.blocked[0]?.condition : null;
        var detail = blocked
          ? this._t('au_condition_read', { path: blocked.path.replace(/^condition\/(\d+).*$/, (_m, i) => `#${Number(i) + 1}`), entity: blocked.entity_id || '', read: blocked.state ?? '—', wanted: blocked.wanted_state ?? '—' })
          : ending === 'failed_single'
            ? this._t('au_single_hint', { mode: w.mode })
            : '';
        rows.push(this._inRow(icon, shEsc(this._t(`au_end_${ending}`) === `au_end_${ending}` ? ending : this._t(`au_end_${ending}`)), shEsc(detail), tone === 'good' ? 'good' : tone, this._inPill(this._t('au_n_times', { n: count }), tone)));
      }
      // 4.22.0: the actions that reach nothing, then the timeline (runs, off / on, trigger changes that started nothing)
      for (var bad of w.invalid_targets || []) rows.push(this._inRow('mdi:target', shEsc(this._t(`au_invalid_${bad.reason}`, { n: bad.index + 1, action: bad.action })), '', 'bad'));
      if (w.missed) rows.push(this._inRow('mdi:bell-off-outline', shEsc(this._t('au_missed_n', { n: w.missed })), '', 'warn'));
      var line = (r) => {
        var when = this._rel(r.at);
        if (r.kind === 'run') {
          var [icon, tone] = endings[r.ending] || ['mdi:help-circle-outline', ''];
          var label = this._t(`au_end_${r.ending}`) === `au_end_${r.ending}` ? r.ending : this._t(`au_end_${r.ending}`);
          return this._inRow(icon, shEsc(label), shEsc([r.trigger, r.error].filter(Boolean).join(' · ')), tone === 'good' ? '' : tone, `<span class="side muted">${shEsc(when)}</span>`);
        }
        if (r.kind === 'missed') return this._inRow('mdi:bell-off-outline', shEsc(this._t('au_tl_missed', { entity: r.entity_id, to: r.to })), shEsc(this._t(`au_missed_${r.reason}`)), 'warn', `<span class="side muted">${shEsc(when)}</span>`);
        return this._inRow('mdi:power', shEsc(this._t(`au_tl_${r.kind}`)), '', r.kind === 'turned_off' ? 'warn' : '', `<span class="side muted">${shEsc(when)}</span>`);
      };
      var timeline = (w.timeline || []).length ? `<div class="hstitle">${shEsc(this._t('au_timeline'))}</div>${w.timeline.map(line).join('')}` : '';
      var trace = w.item_id ? this._inLink(`/config/automation/trace/${encodeURIComponent(w.item_id)}`, 'mdi:timeline-text-outline', this._t('au_traces')) : '';
      whyRows = `${rows.join('')}${timeline}${trace ? `<div class="actions">${trace}</div>` : ''}`;
    }
    var whyCard = this._scList(
      'mdi:help-circle-outline',
      this._t('au_why_title'),
      '',
      `<div class="actions auform"><select data-draft="au_why" aria-label="${shEsc(this._t('au_pick'))}">${options(autos, whyPick)}</select>
        <select data-draft="au_hours" aria-label="${shEsc(this._t('au_period'))}">${['24', '72', '168'].map((h) => `<option value="${h}"${h === hours ? ' selected' : ''}>${shEsc(this._t(`au_period_${h}`))}</option>`).join('')}</select>
        ${this._button('au_why', 'mdi:magnify', this._t('au_explain'), { quiet: true, busy: why?.busy, disabled: !whyPick })}</div>${whyRows}`,
      shEsc(this._t('au_why_note')),
    );
    var dryPick = this._draft.au_dry || runnable[0]?.entity_id || '';
    var dry = this._in?.au_dry;
    var dryRows = '';
    if (dry?.error) dryRows = this._inRow('mdi:alert-outline', shEsc(this._t('failed', { error: dry.error })), '', 'warn');
    else if (dry?.data) {
      var r = dry.data;
      var condRow = (c) =>
        this._inRow(
          c.passed === false ? 'mdi:close-circle-outline' : c.passed ? 'mdi:check-circle-outline' : 'mdi:help-circle-outline',
          shEsc(this._t('au_dry_condition', { n: c.index + 1, kind: c.condition || '' })),
          shEsc([c.entity_id ? `${c.entity_id}${c.read != null ? ` = ${c.read}` : ''}` : '', c.error || ''].filter(Boolean).join(' · ')),
          c.passed === false ? 'bad' : c.passed ? 'good' : 'warn',
          this._inPill(this._t(c.passed === false ? 'au_fails' : c.passed ? 'au_passes' : 'au_unknown'), c.passed === false ? 'bad' : c.passed ? 'good' : 'warn'),
        );
      var conds = r.conditions.map(condRow);
      var steps = r.steps.map((s) => {
        if (s.kind === 'branch') return this._inRow('mdi:source-branch', shEsc(s.branch), s.skipped ? shEsc(this._t('au_unknown')) : '', s.skipped ? 'warn' : 'good');
        if (s.kind === 'condition') return condRow(s);
        if (s.kind !== 'action') return this._inRow('mdi:debug-step-over', shEsc(this._t('au_dry_step', { n: s.index + 1, kind: s.kind })), shEsc(this._t(s.skipped ? 'au_not_walked' : 'au_not_action')), '', '');
        var parts = [this._t(s.entities === 1 ? 'au_n_entities_one' : 'au_n_entities', { n: s.entities }), s.templated ? this._t('au_templated') : '', s.message ? `« ${s.message} »` : '', s.exists === false ? this._t('rf_gone_action') : ''].filter(Boolean);
        var pillText = 'changes' in s ? (s.changes ? this._t('au_n_changes', { n: s.changes }) : this._t('au_nothing')) : this._t('au_would_call');
        return this._inRow('mdi:lightning-bolt-outline', `${shEsc(this._t('au_step', { n: s.index + 1 }))} · <code>${shEsc(s.action)}</code>`, shEsc(parts.join(' · ')), s.exists === false ? 'bad' : '', this._inPill(pillText, 'changes' in s && !s.changes ? '' : 'info'));
      });
      var verdict = !r.passes ? this._t('au_dry_stops') : r.idempotent ? this._t('au_idempotent') : '';
      dryRows = `${conds.join('')}${r.passes ? steps.join('') : ''}${verdict ? `<div class="scnote">${shEsc(verdict)}</div>` : ''}`;
    }
    var dryCard = this._scList(
      'mdi:play-circle-outline',
      this._t('au_dry_title'),
      '',
      `<div class="actions auform"><select data-draft="au_dry" aria-label="${shEsc(this._t('au_pick'))}">${options(runnable, dryPick)}</select>
        <label class="box">trigger.id<input type="text" maxlength="128" data-draft="au_trigger" value="${shEsc(this._draft.au_trigger || '')}" placeholder="motion"></label>
        <label class="box">entity_id = state<input type="text" maxlength="2048" data-draft="au_states" value="${shEsc(this._draft.au_states || '')}" placeholder="light.hall=on, person.alex=home"></label>
        ${this._button('au_dry', 'mdi:play-outline', this._t('au_simulate'), { quiet: true, busy: dry?.busy, disabled: !dryPick })}</div>${dryRows}`,
      shEsc(this._t('au_dry_note')),
    );
    this._inLoad('au_audit', { type: 'system_hub/automation_audit' }, 300000, false, 'automations');
    var audit = this._in?.au_audit?.data?.items;
    var auditRows = audit
      ? audit.length
        ? audit
            .map((i) =>
              i.findings
                .map((f, k) =>
                  this._inRow(
                    'mdi:code-braces',
                    k ? '' : shEsc(i.name),
                    `<code>${shEsc(f.snippet)}</code> · ${shEsc(this._t(`au_audit_${f.code}`))}`,
                    f.code === 'is_state_number' ? 'bad' : 'warn',
                    this._inPill(this._t(f.code === 'is_state_number' ? 'au_never_true' : 'au_warning'), f.code === 'is_state_number' ? 'bad' : 'warn') + (k ? '' : this._inLink(i.edit, 'mdi:pencil-outline', this._t('rf_edit'))),
                  ),
                )
                .join(''),
            )
            .join('')
        : this._inRow('mdi:check-circle-outline', '', shEsc(this._t('au_audit_none')))
      : this._inRow('', '', this._spinner(this._t('loading')));
    var auditCard = this._scList('mdi:code-braces', this._t('au_audit_title'), audit ? String(audit.reduce((n, i) => n + i.findings.length, 0)) : '', auditRows);
    // The tools (why, dry run) for the column beside the lists, the code audit under them
    var conflicts = this._in?.au_audit?.data?.conflicts || [];
    var conflictCard = conflicts.length ? this._autoSection('conflicts', 'mdi:swap-horizontal-bold', this._t('au_conflicts'), conflicts, (c) => this._auConflict(c)) : '';
    conflictCard += this._auNormal(this._in?.au_audit?.data?.normal || []);
    return [`${whyCard}${dryCard}`, conflictCard + auditCard];
  },

  // Two automations against each other on one entity: what each did, and what to do about it
  _auConflict(c) {
    var side = (id, service) => {
      var a = c.automations?.[id] || {};
      var name = shEsc(a.name || id);
      return `<div class="s wrap"><code>${shEsc(service)}</code> ${a.edit ? `<a class="pill" href="${shEsc(a.edit)}" title="${shEsc(id)}">${name}</a>` : `<span class="pill" title="${shEsc(id)}">${name}</span>`}</div>`;
    };
    var button = (action, icon, label) => `<span title="${shEsc(this._t(`au_conflict_${label}_title`))}">${this._button(action, icon, this._t(`au_conflict_${label}`), { quiet: true, data: { key: c.key }, busy: this._busy[`${action}:${c.key}`] })}</span>`;
    return `<div class="item warn link" data-more="${shEsc(c.target)}"><ha-icon icon="mdi:swap-horizontal-bold"></ha-icon>
      <div class="who"><div class="n">${shEsc(c.name || c.target)} ${this._inPill(`${c.count > 1 ? `×${c.count} · ` : ''}${c.seconds} s`, 'warn')}</div><div class="s">${shEsc(c.target)} · ${shEsc(this._rel(c.at))}</div>
        ${side(c.first, c.before)}${side(c.second, c.after)}
        <div class="actions">${button('au_conflict_done', 'mdi:check', 'done')}${button('au_conflict_normal', 'mdi:eye-off-outline', 'normal')}</div></div></div>`;
  },

  // Those said normal: told nowhere, kept here to be taken back
  _auNormal(items) {
    if (!items.length) return '';
    var rows = items.map((c) =>
      this._inRow('mdi:eye-off-outline', shEsc(c.name || c.target), shEsc(Object.entries(c.automations || {}).map(([id, a]) => a.name || id).join(' · ')), '',
        this._button('au_conflict_watch', 'mdi:eye-outline', this._t('sc_unignore'), { quiet: true, data: { key: c.key }, busy: this._busy[`au_conflict_watch:${c.key}`] })),
    );
    return this._scList('mdi:eye-off-outline', this._t('au_conflicts_normal'), String(items.length), rows.join(''));
  },

  // ── Configuration (Reliability group) ──
  // What Home Assistant could not load or set up: automations and scripts with their error, integrations to sign in
  // again, retrying, failed or not loaded; Reload for those a reload may fix
  _configHealth() {
    var c = this._state.configuration;
    if (!c) return `<ha-card class="note">${this._spinner(this._t('loading'))}</ha-card>`;
    var count = (problem) => c.integrations.filter((i) => i.problem === problem).length;
    var tiles = [
      this._tile('mdi:robot-off-outline', `<b>${c.automations.length}</b>`, this._t('ch_automations'), c.automations.length ? 'bad' : 'good'),
      this._tile('mdi:script-text-outline', `<b>${c.scripts.length}</b>`, this._t('ch_scripts'), c.scripts.length ? 'bad' : 'good'),
      this._tile('mdi:account-key-outline', `<b>${count('reauth')}</b>`, this._t('ch_reauth'), count('reauth') ? 'bad' : 'good'),
      this._tile('mdi:refresh-circle', `<b>${count('retrying')}</b>`, this._t('ch_retrying'), count('retrying') ? 'warn' : 'good'),
      this._tile('mdi:alert-circle-outline', `<b>${count('setup_error') + count('not_loaded') + count('migration_error') + count('failed_unload')}</b>`, this._t('ch_failed'), count('setup_error') + count('not_loaded') ? 'bad' : count('migration_error') + count('failed_unload') ? 'warn' : 'good'),
    ];
    var edit = (a) => this._inLink(a.edit, 'mdi:pencil-outline', this._t('rf_edit'));
    var loaded = [...c.automations.map((a) => ['automation', a]), ...c.scripts.map((a) => ['script', a])]
      .map(([kind, a]) => this._inRow(kind === 'automation' ? 'mdi:robot-off-outline' : 'mdi:script-text-outline', shEsc(a.name), `${shEsc(this._t(kind === 'automation' ? 'rf_kind1_automation' : 'rf_kind1_script'))} · <code>${shEsc(a.error)}</code>`, 'bad', this._inPill(this._t('ch_pill_not_loaded'), 'bad') + edit(a)))
      .join('');
    var tones = { reauth: 'bad', setup_error: 'bad', not_loaded: 'bad', migration_error: 'warn', failed_unload: 'warn', retrying: 'warn' };
    var icons = { reauth: 'mdi:account-key-outline', retrying: 'mdi:refresh-circle', not_loaded: 'mdi:puzzle-remove-outline' };
    var integrations = c.integrations
      .map((i) => {
        var page = `/config/integrations/integration/${encodeURIComponent(i.domain)}`;
        var open = this._inLink(page, 'mdi:open-in-new', this._t(i.problem === 'reauth' ? 'ch_reauth_do' : 'ch_open'));
        var reload = ['retrying', 'setup_error', 'failed_unload'].includes(i.problem) ? this._button('ch_reload', 'mdi:reload', this._t('ch_reload'), { quiet: true, data: { entry: i.entry_id }, busy: this._busy[`ch_reload:${i.entry_id}`] }) : '';
        var sub = [this._integrationName(i.domain), this._t(`ch_problem_${i.problem}`), i.reason].filter(Boolean).join(' · ');
        return this._inRow(icons[i.problem] || 'mdi:puzzle-outline', shEsc(i.title || this._integrationName(i.domain)), shEsc(sub), tones[i.problem], this._inPill(this._t(`ch_pill_${i.problem}`), tones[i.problem]) + reload + open);
      })
      .join('');
    var cards = [];
    if (loaded) cards.push(this._scList('mdi:file-alert-outline', this._t('ch_not_loaded_title'), String(c.automations.length + c.scripts.length), loaded));
    if (integrations) cards.push(this._scList('mdi:puzzle-outline', this._t('ch_integrations_title'), String(c.integrations.length), integrations, shEsc(this._t('ch_note'))));
    var none = cards.length ? '' : `<ha-card class="list">${this._inRow('mdi:check-circle-outline', '', shEsc(this._t('ch_none')))}</ha-card>`;
    return `<div class="tiles">${tiles.join('')}</div><div class="actions">${this._message('ch')}</div>${cards.join('')}${none}${this._ahCard()}`;
  },

  // ── Orphaned statistics (Database tab) ──
  // The recorder's statistics kept for nothing (entity gone, or no longer measured): ticked, removed after asking
  _osCard() {
    this._inLoad('os', { type: 'system_hub/statistics' }, 600000, false, 'database');
    var os = this._in?.os;
    var head = (count, extra = '') => `<div class="lhead"><ha-icon icon="mdi:chart-box-outline"></ha-icon><span class="lname">${shEsc(this._t('os_title'))}</span><span class="muted">${shEsc(count)}</span>${extra}</div>`;
    if (!os?.data) {
      var note = os?.error ? shEsc(this._t('failed', { error: os.error })) : this._spinner(this._t('loading'));
      return `<ha-card class="list">${head('')}<div class="item"><div class="who"><div class="s">${note}</div></div></div></ha-card>`;
    }
    var list = os.data.statistics || [];
    if (!list.length) return `<ha-card class="list">${head('0')}${this._inRow('mdi:check-circle-outline', '', shEsc(this._t('os_none')))}</ha-card>`;
    var sel = (this._osSel ??= new Set());
    var eligible = list.filter((s) => s.removable === true);
    for (var id of [...sel]) if (!eligible.some((s) => s.statistic_id === id)) sel.delete(id);
    var lang = this._hass?.language;
    var picked = list.filter((s) => sel.has(s.statistic_id));
    var size = (items) => {
      var sized = items.filter((s) => typeof s.size === 'number');
      return sized.length ? shBytes(sized.reduce((sum, s) => sum + s.size, 0)) : '';
    };
    var rowsOf = (items) => items.reduce((sum, s) => sum + s.rows + s.short_rows, 0).toLocaleString(lang);
    var bar = `<div class="actions lobar"><input type="checkbox" data-action="os_all" aria-label="${shEsc(this._t('orph_select_all', { n: eligible.length }))}"${eligible.length ? '' : ' disabled'}${picked.length === eligible.length && eligible.length ? ' checked' : ''}>
      <span class="muted">${shEsc([this._t('os_selected', { n: picked.length, rows: rowsOf(picked) }), size(picked)].filter(Boolean).join(' · '))}</span><span class="grow"></span>
      ${picked.length ? this._button('os_ask', 'mdi:delete-outline', this._t('os_remove'), { quiet: true }) : ''}</div>`;
    var energyPicked = picked.filter((s) => s.energy).length;
    var ask = this._osAsk
      ? `<div class="note warn loask"><ha-icon icon="mdi:alert-outline"></ha-icon><span class="grow">${shEsc(this._t('os_confirm', { n: picked.length }))}${energyPicked ? ` ${shEsc(this._t('os_confirm_energy', { n: energyPicked }))}` : ''}</span>
        ${this._button('os_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}${this._button('os_clear', 'mdi:delete-outline', this._t('os_remove'), { primary: true, danger: true, busy: this._busy.os_clear })}</div>`
      : '';
    var day = (ts) => (ts ? new Date(ts * 1000).toLocaleDateString(lang, { month: 'short', year: 'numeric' }) : '');
    var rows = list
      .map((s) => {
        var box = s.removable !== true ? '<ha-icon icon="mdi:lock-outline"></ha-icon>' : `<input type="checkbox" data-action="os_sel" data-id="${shEsc(s.statistic_id)}"${sel.has(s.statistic_id) ? ' checked' : ''} aria-label="${shEsc(s.statistic_id)}">`;
        var span = s.first ? `${day(s.first)} → ${day(s.last)}` : '';
        var sub = [this._t(s.reason === 'gone' ? 'os_gone' : 'os_not_measured'), this._t('os_rows', { n: (s.rows + s.short_rows).toLocaleString(lang) }), span, typeof s.size === 'number' ? shBytes(s.size) : ''].filter(Boolean).join(' · ');
        var end = s.energy ? this._inPill(this._t('os_energy'), 'warn') : '';
        return `<div class="item${s.energy ? ' warn' : ''}">${box}<ha-icon icon="mdi:chart-line"></ha-icon><div class="who"><div class="n"><code>${shEsc(s.statistic_id)}</code></div><div class="s">${shEsc(sub)}</div></div>${end}</div>`;
      })
      .join('');
    var total = [this._t('os_rows', { n: rowsOf(list) }), size(list)].filter(Boolean).join(' · ');
    return `<ha-card class="list">${head(String(list.length), `<span class="muted">${shEsc(total)}</span>`)}${bar}${ask}${rows}<div class="scnote">${shEsc(this._t('os_note'))}</div></ha-card>`;
  },

  // ── Startup tab ──
  _startup() {
    var s = this._state.startup;
    if (!s) return `<ha-card class="note">${this._spinner(this._t('loading'))}</ha-card>`;
    var last = s.last;
    if (!last) return `<ha-card class="note">${shEsc(this._t('su_none'))}</ha-card>`;
    var secs = (v) => (v === null || v === undefined ? '—' : this._t('su_s', { n: v.toLocaleString(this._hass?.language, { maximumFractionDigits: 1 }) }));
    var delta = s.delta;
    var acked = (s.acknowledged || []).length > 0;
    var deltaTone = delta === null || acked ? '' : delta > 5 ? 'warn' : 'good';
    var tiles = [
      this._tile('mdi:timer-outline', shEsc(secs(last.duration)), this._t('su_last', { when: this._rel(last.at) }), deltaTone),
      this._tile('mdi:chart-bell-curve', shEsc(secs(s.median)), this._t('su_median', { n: Math.max(s.runs.length - 1, 0) }), ''),
      this._tile('mdi:trending-up', shEsc(delta === null ? '—' : `${delta > 0 ? '+' : ''}${secs(delta)}`), this._t('su_delta'), deltaTone),
      this._tile('mdi:home-assistant', shEsc(last.version || '—'), this._t('su_version'), ''),
    ];
    var max = Math.max(...s.runs.map((r) => r.duration || 0), 1);
    var bars = s.runs
      .map((r, i) => {
        var h = r.duration ? Math.max(6, Math.round((r.duration / max) * 120)) : 4;
        var lastOne = i === s.runs.length - 1;
        var title = `${new Date(r.at).toLocaleString(this._hass?.language)} · ${secs(r.duration)} · ${r.version || ''}`;
        return `<div class="subar${lastOne ? ' last' : ''}" title="${shEsc(title)}"><span class="s">${shEsc(r.duration ? Math.round(r.duration) : '—')}</span><i style="height:${h}px"></i><span class="s">${shEsc(new Date(r.at).toLocaleDateString(this._hass?.language, { day: 'numeric', month: 'numeric' }))}</span></div>`;
      })
      .join('');
    var top = Math.max(...s.integrations.map((i) => i.seconds), 0.01);
    var rows = s.integrations
      .map((i) => {
        var tone = i.slower && !acked ? 'warn' : '';
        var end = `<div class="subarrow"><div class="dbbar"><span style="width:${Math.max(2, Math.round((i.seconds / top) * 100))}%"></span></div></div><b class="sunum">${shEsc(secs(i.seconds))}</b>${
          i.delta !== null && Math.abs(i.delta) >= 0.5 ? this._inPill(`${i.delta > 0 ? '+' : ''}${secs(i.delta)}`, i.slower ? 'warn' : i.delta < 0 ? 'good' : '') : ''
        }`;
        return this._inRow(i.slower ? 'mdi:speedometer-slow' : 'mdi:puzzle-outline', shEsc(this._integrationName(i.domain)), `<code>${shEsc(i.domain)}</code>${i.median !== null ? ` · ${shEsc(this._t('su_usual', { n: secs(i.median) }))}` : ''}`, tone, end);
      })
      .join('');
    var names = (list) => list.map((d) => this._integrationName(d)).join(', ');
    // Slower integrations: acknowledged, they stay listed without a warning until the next start
    var slower = s.slower.length
      ? `<ha-card class="note warn suack"><ha-icon icon="mdi:speedometer-slow"></ha-icon><span class="grow">${shEsc(this._t('su_slower', { names: names(s.slower) }))}</span>${this._button('su_ack', 'mdi:check', this._t('su_ack'), { quiet: true, busy: this._busy.su_ack })}</ha-card>`
      : acked
        ? `<ha-card class="note suack"><ha-icon icon="mdi:check-circle-outline"></ha-icon><span class="grow">${shEsc(this._t('su_acked', { names: names(s.acknowledged) }))}</span></ha-card>`
        : '';
    var rule = this._t('su_rule', { seconds: (s.slower_seconds ?? 1).toLocaleString(this._hass?.language), percent: s.slower_percent ?? 30 });
    // As the mockup: the last starts and the integrations, what was slower than usual in the column beside them
    var main = `<ha-card class="list"><div class="lhead"><ha-icon icon="mdi:chart-bar"></ha-icon><span class="lname">${shEsc(this._t('su_runs'))}</span><span class="muted">${s.runs.length}</span></div><div class="subars">${bars}</div></ha-card>
      ${this._scList('mdi:puzzle-outline', this._t('su_integrations'), String(s.integrations.length), rows || this._inRow('mdi:information-outline', '', shEsc(this._t('su_no_timings'))), shEsc(`${this._t('su_note')} ${rule}`))}`;
    return `<div class="tiles">${tiles.join('')}</div>${this._split(main, `${slower}${this._msCard('startup')}`)}`;
  },

  // An integration's name from the translations Home Assistant has loaded, else its domain
  _integrationName(domain) {
    return this._hass?.localize?.(`component.${domain}.title`) || domain;
  },

  // ── Disk forecast (System tab, Resources) ──
  // Two cards for the column beside the System tab's charts: the disks under the forecast's title, what grows the most
  _forecast() {
    this._inLoad('fc', { type: 'system_hub/forecast' }, 600000, false, 'system');
    var d = this._inData('fc');
    if (!d || (!d.disks.length && !d.folders.length)) return '';
    var disks = d.disks
      .map((k) => {
        var when = k.days === null ? this._t(k.per_week === null ? 'fc_unknown' : 'fc_stable') : this._t('fc_full', { n: k.days, date: shDay(k.full).toLocaleDateString(this._hass?.language) });
        var pace = k.per_week === null ? this._t('fc_need_days') : this._t('fc_pace', { n: `${k.per_week > 0 ? '+' : ''}${k.per_week}` });
        return this._inRow('mdi:harddisk', shEsc(`${k.name} · ${k.percent === null ? '—' : `${Math.round(k.percent)} %`}`), shEsc(pace), k.tone === 'good' || !k.tone ? '' : k.tone, `${this._fcSpark(k.history, k.tone)}${this._inPill(when, k.tone || '')}`);
      })
      .join('');
    var top = Math.max(...d.folders.map((f) => f.size), 1);
    var folders = d.folders
      .map((f) => {
        var name = f.key.startsWith('folder:') ? f.key.slice(7) : this._t(`fc_${f.key}`);
        var grow = f.weekly === null ? this._t('fc_measuring') : this._t('fc_week', { size: `${f.weekly >= 0 ? '+' : '−'}${shBytes(Math.abs(f.weekly))}` });
        return this._inRow(
          { backups: 'mdi:backup-restore', media: 'mdi:image-multiple-outline', share: 'mdi:folder-network-outline', database: 'mdi:database-outline', logs: 'mdi:text-box-outline' }[f.key] || 'mdi:folder-outline',
          shEsc(name),
          shEsc(shBytes(f.size)),
          '',
          `<div class="subarrow"><div class="dbbar"><span style="width:${Math.max(2, Math.round((f.size / top) * 100))}%"></span></div></div>${this._inPill(grow, f.weekly > 0 ? 'warn' : '')}`,
        );
      })
      .join('');
    return `${d.disks.length ? this._scList('mdi:harddisk', this._t('fc_title'), String(d.disks.length), disks, shEsc(this._t('fc_note'))) : ''}${
      d.folders.length ? this._scList('mdi:folder-arrow-up-outline', this._t('fc_grows'), d.measured ? this._t('fc_measured', { when: shDay(d.measured).toLocaleDateString(this._hass?.language) }) : '', folders) : ''
    }`;
  },

  // The disk use of the last 30 days, a line in the tone of its forecast
  _fcSpark(values, tone) {
    if (!values || values.length < 2) return '';
    var min = Math.min(...values);
    var max = Math.max(...values);
    var span = max - min || 1;
    var pts = values.map((v, i) => `${((i / (values.length - 1)) * 80).toFixed(1)},${(22 - ((v - min) / span) * 20).toFixed(1)}`).join(' ');
    return `<svg class="fcspark ${tone || ''}" viewBox="0 0 80 24" aria-hidden="true"><polyline points="${pts}" fill="none" stroke="var(--tone, var(--primary-color))" stroke-width="2" stroke-linejoin="round"/></svg>`;
  },

  // ── Certificates (Security · Logins) ──
  _ceCard(d) {
    var certs = d.certificates;
    if (!certs) return '';
    var rows = certs
      .map((c) => {
        var name = (c.names || []).slice(0, 2).join(', ') || c.where;
        var sub = [c.source === 'url' ? this._t('ce_seen_at', { where: c.where }) : c.where, c.issuer, c.self_signed ? this._t('ce_self_signed') : ''].filter(Boolean).join(' · ');
        var when = c.days < 0 ? this._t('ce_expired', { n: -c.days }) : this._t('ce_days', { n: c.days });
        var date = new Date(c.not_after).toLocaleDateString(this._hass?.language);
        return this._inRow(c.tone === 'good' ? 'mdi:certificate-outline' : 'mdi:certificate', shEsc(name), shEsc(`${sub} · ${this._t('ce_until', { date })}`), c.tone === 'good' ? '' : c.tone, this._inPill(when, c.tone));
      })
      .join('');
    return this._scList(
      'mdi:certificate-outline',
      this._t('ce_title'),
      String(certs.length),
      rows || this._inRow('mdi:information-outline', '', shEsc(this._t('ce_none'))),
      shEsc(this._t('ce_note', { n: d.certificate_days ?? 30 })),
    );
  },

  // ── Inactive automations (Automations tab) ──
  _aiSection() {
    var ai = this._state.automations?.inactive;
    if (!ai) return '';
    var rows = ai.list
      .map((a) => {
        var sub = [a.last_triggered ? this._t('ai_last', { when: this._rel(a.last_triggered) }) : this._t('ai_never'), a.enabled ? '' : this._t('ai_off')].filter(Boolean).join(' · ');
        var end = (a.enabled ? '' : this._inPill(this._t('ai_off'), '')) +
          this._inLink(a.trace, 'mdi:timeline-text-outline', this._t('auto_trace')) +
          this._inLink(a.edit, 'mdi:pencil-outline', this._t('rf_edit')) +
          (a.enabled ? this._button('ai_disable', 'mdi:toggle-switch-off-outline', this._t('ai_disable'), { quiet: true, data: { entity: a.entity_id }, busy: this._busy[`ai_disable:${a.entity_id}`] }) : '') +
          this._button('ai_ignore', 'mdi:eye-off-outline', this._t('sc_ignore'), { quiet: true, data: { entity: a.entity_id }, busy: this._busy[`ai_ignore:${a.entity_id}`] });
        return this._inRow(a.enabled ? 'mdi:robot-off-outline' : 'mdi:robot-dead-outline', shEsc(a.name), shEsc(sub), a.enabled ? 'warn' : '', end);
      })
      .join('');
    return this._scList(
      'mdi:sleep',
      this._t('ai_title', { n: ai.days }),
      String(ai.list.length),
      rows || this._inRow('mdi:check-circle-outline', '', shEsc(this._t('ai_none', { n: ai.days }))),
      ai.ignored ? shEsc(this._t('rf_ignored', { n: ai.ignored })) : '',
    );
  },

  // ── Firmware (Silent devices, a view of its own) ──
  _firmware(views) {
    this._inLoad('fw', { type: 'system_hub/firmware' }, 60000, false, 'silent');
    var fw = this._in?.fw;
    if (!fw?.data) {
      var note = fw?.error ? shEsc(this._t('failed', { error: fw.error })) : this._spinner(this._t('loading'));
      return `${views}<ha-card class="note">${note}</ha-card>`;
    }
    var d = fw.data;
    // As its mockup: the coordinators as tiles, their firmware version first, then the devices' updates with the actions
    var coords = d.coordinators
      .map((c) => {
        var tone = c.latest ? 'warn' : 'good';
        var version = c.latest ? `${shEsc(c.version || '—')} <span class="fwarrow">→</span> <b>${shEsc(c.latest)}</b>` : shEsc(c.version || '—');
        var pill = this._inPill(this._t(c.latest ? 'fw_available' : 'fw_current'), tone);
        var more = c.entity_id ? ` data-more="${shEsc(c.entity_id)}"` : '';
        return `<div class="fwtile${c.entity_id ? ' link' : ''}"${more}><div class="fwhead"><span class="fwico ${tone}"><ha-icon icon="${SH_FW_NETWORKS[c.network] || 'mdi:chip'}"></ha-icon></span><span class="n">${shEsc(c.name)}</span></div>
          <span class="s">${shEsc([this._fwWhere(c), c.model].filter(Boolean).join(' · '))}</span><span class="fwver">${version}</span><div class="fwfoot">${pill}${c.latest && c.entity_id ? this._button('fw_install', 'mdi:package-down', this._t('mk_install'), { primary: true, data: { entity: c.entity_id }, busy: this._busy[`fw_install:${c.entity_id}`], disabled: Boolean(this._busy.fw_all) }) : ''}</div></div>`;
      })
      .join('');
    var running = Boolean(this._busy.fw_all);
    var rows = d.updates
      .map((u) => {
        var busy = u.installing || this._busy[`fw_install:${u.entity_id}`];
        var status = u.percentage !== null ? `<span class="mkpct">${Math.round(u.percentage)} %</span>` : '';
        var end = `${status}${this._button('fw_install', 'mdi:package-down', this._t('mk_install'), { primary: true, data: { entity: u.entity_id }, busy, disabled: running })}`;
        var sub = [this._fwWhere(u), u.battery ? this._t('fw_battery') : '', `${u.installed || '—'} → ${u.latest || '—'}`].filter(Boolean).join(' · ');
        return this._inRow(SH_FW_NETWORKS[u.network] || 'mdi:chip', shEsc(u.name), shEsc(sub), '', end).replace('<div class="item"', `<div class="item link" data-more="${shEsc(u.entity_id)}"`);
      })
      .join('');
    var all = d.updates.length ? this._button('fw_all', 'mdi:package-down', `${this._t('install_all')} (${d.updates.length})`, { primary: true, busy: running }) : '';
    var progress = this._fwRun ? `<span class="msg">${shEsc(this._t('fw_progress', { n: this._fwRun.done + 1, total: this._fwRun.total, name: this._fwRun.name }))}</span>` : '';
    var refresh = this._button('fw_refresh', 'mdi:refresh', this._t('refresh'), { quiet: true, busy: fw.busy });
    var coordCard = coords
      ? `<ha-card class="list"><div class="lhead"><ha-icon icon="mdi:access-point-network"></ha-icon><span class="lname">${shEsc(this._t('fw_coordinators'))}</span><span class="muted">${d.coordinators.length}</span></div><div class="fwtiles">${coords}</div></ha-card>`
      : '';
    var actions = `<div class="actions fwactions">${progress}${this._message('fw')}<span class="grow"></span>${refresh}${all}</div>`;
    return `${views}${coordCard}${this._scList('mdi:chip', this._t('fw_title'), String(d.updates.length), actions + (rows || this._inRow('mdi:check-circle-outline', '', shEsc(this._t('fw_none')))), shEsc(this._t('fw_note')))}${this._fwInventory(d.devices || [])}`;
  },

  // "Zigbee · ZHA": a device's network, and its Zigbee integration when it has one
  _fwWhere(x) {
    return [this._t(`fw_net_${x.network}`), SH_FW_INTEGRATIONS[x.integration]].filter(Boolean).join(' · ');
  },

  // Every device of the networks with its firmware and where it stands, by network (the mockup's chips)
  _fwInventory(devices) {
    if (!devices.length) return '';
    var nets = [...new Set(devices.map((x) => x.network))];
    var net = nets.includes(this._fwNet) ? this._fwNet : 'all';
    var chip = (key, label, count) =>
      `<button class="seg${key === net ? ' active' : ''}" data-action="fw_net" data-value="${key}" aria-pressed="${key === net}">${shEsc(label)} <span class="muted">${count}</span></button>`;
    var chips = `<div class="segs scsegs fwnets" role="group">${chip('all', this._t('fw_net_all'), devices.length)}${nets.map((n) => chip(n, this._t(`fw_net_${n}`), devices.filter((x) => x.network === n).length)).join('')}</div>`;
    var pills = { update: ['fw_available', 'warn'], current: ['fw_current', 'good'], unknown: ['fw_unknown', ''], none: ['fw_no_ota', ''] };
    var rows = devices
      .filter((x) => net === 'all' || x.network === net)
      .map((x) => {
        var [label, tone] = pills[x.status];
        var version = x.latest ? `${x.version || '—'} → ${x.latest}` : x.version || '—';
        var sub = [this._fwWhere(x), x.battery ? this._t('fw_battery') : '', version].filter(Boolean).join(' · ');
        var row = this._inRow(SH_FW_NETWORKS[x.network] || 'mdi:chip', shEsc(x.name), shEsc(sub), '', this._inPill(this._t(label), tone));
        return x.entity_id ? row.replace('<div class="item"', `<div class="item link" data-more="${shEsc(x.entity_id)}"`) : row;
      })
      .join('');
    // Why one is not checked, for each Zigbee integration of the list (their firmware sources differ)
    var unknown = new Set(devices.filter((x) => x.status === 'unknown').map((x) => x.integration).filter(Boolean));
    var notes = [this._t('fw_inventory_note'), ...['zha', 'z2m', 'deconz'].filter((i) => unknown.has(i)).map((i) => `${SH_FW_INTEGRATIONS[i]} — ${this._t(`fw_unknown_${i}`)}`)];
    return this._scList('mdi:format-list-bulleted', this._t('fw_inventory'), String(devices.length), chips + rows, notes.map((n) => shEsc(n)).join('<br>'));
  },

  // One at a time, mains devices first (the server's order): each install waited for before the next
  // An install's end: ZHA, Z-Wave JS and Matter wait for it in update.install; Zigbee2MQTT only asks for it
  async _fwWait(entityId) {
    var end = Date.now() + 30 * 60 * 1000;
    await this._fwSleep(2000);
    while (Date.now() < end) {
      var st = this._hass.states?.[entityId];
      if (!st || st.state !== 'on' || !st.attributes?.in_progress) return;
      await this._fwSleep(5000);
    }
  },

  _fwSleep(ms) {
    return new Promise((r) => setTimeout(r, ms));
  },

  async _fwAll() {
    var list = this._inData('fw')?.updates || [];
    this._busy.fw_all = true;
    delete this._messages.fw;
    try {
      for (var [i, u] of list.entries()) {
        this._fwRun = { done: i, total: list.length, name: u.name };
        this._busy[`fw_install:${u.entity_id}`] = true;
        this._render();
        await this._hass.callService('update', 'install', { entity_id: u.entity_id });
        await this._fwWait(u.entity_id);
        delete this._busy[`fw_install:${u.entity_id}`];
      }
      this._toast(this._t('done'));
    } catch (err) {
      this._messages.fw = { text: this._t('failed', { error: shErr(err) }), tone: 'bad' };
    }
    for (var key of Object.keys(this._busy)) if (key.startsWith('fw_install:')) delete this._busy[key];
    delete this._busy.fw_all;
    this._fwRun = null;
    await this._inLoad('fw', { type: 'system_hub/firmware' }, 0, true, 'silent');
  },

  // ── Weekly report (Settings tab) ──
  // Its settings as edited (the saved ones until changed), and each part as it reads now
  _rpDraft() {
    var saved = this._inData('rp')?.settings;
    if (!saved) return null;
    this._rpEdit ??= {};
    return { ...saved, ...this._rpEdit, time: this._draft.rp_time || this._rpEdit.time || saved.time };
  },

  _rpChanged() {
    var saved = this._inData('rp')?.settings;
    var draft = this._rpDraft();
    return Boolean(saved && draft && JSON.stringify(saved) !== JSON.stringify(draft));
  },

  _rpSettings() {
    this._inLoad('rp', { type: 'system_hub/report' }, 60 * 1000, false, 'settings');
    var d = this._inData('rp');
    var title = this._l(`component.${SH_DOMAIN}.options.step.report.title`) || 'Weekly report';
    if (!d) return `<ha-card class="block"><h2>${shEsc(title)}</h2>${this._in?.rp?.error ? `<span class="msg bad">${shEsc(this._in.rp.error)}</span>` : this._spinner(this._t('loading'))}</ha-card>`;
    var r = this._rpDraft();
    var label = (field) => this._l(`component.${SH_DOMAIN}.options.step.report.data.${field}`) || field;
    var dayName = (day) => this._l(`component.${SH_DOMAIN}.selector.weekday.options.${day}`) || day;
    var partName = (key) => this._l(`component.${SH_DOMAIN}.selector.report_section.options.${key}`) || key;
    var check = (on) => `<ha-icon class="rpcheck${on ? ' on' : ''}" icon="mdi:${on ? 'checkbox-marked' : 'checkbox-blank-outline'}"></ha-icon>`;
    var chip = (action, value, on, text, icon = '') =>
      `<button class="seg${on ? ' active' : ''}" data-action="${action}" data-value="${shEsc(value)}" aria-pressed="${on}">${icon ? `<ha-icon icon="${icon}"></ha-icon>` : ''}${shEsc(text)}</button>`;
    var days = d.weekdays.map((day) => chip('rp_day', day, r.weekday === day, dayName(day).slice(0, 3), '')).join('');
    var targets = [
      ...d.notify_services.map((svc) => chip('rp_notify', svc, r.notify_services.includes(svc), svc.replace(/^notify\./, ''), 'mdi:cellphone-message')),
      chip('rp_persistent', '1', r.persistent, label('persistent'), 'mdi:bell-outline'),
    ].join('');
    var tiles = d.parts
      .map((p) => {
        var on = r.sections.includes(p.key);
        // Nothing said: its module is off (named, to turn on in Modules), it failed, or nothing to say yet
        var sub =
          p.text !== null
            ? p.text
            : p.off
              ? this._t('rp_part_off', { module: this._tabName(p.module) })
              : p.failed
                ? this._t('rp_part_failed')
                : this._t('rp_part_none');
        return `<button class="rptile${on ? ' on' : ''}${p.text === null ? ' off' : ''}" data-action="rp_part" data-value="${p.key}" aria-pressed="${on}">${check(on)}
          <span class="who"><span class="n">${shEsc(partName(p.key))}</span><span class="s">${p.tone ? `<i class="rpdot ${p.tone}"></i>` : ''}<span class="rptext">${shEsc(sub)}</span></span></span></button>`;
      })
      .join('');
    // The notification as it would read now, with the parts ticked
    var lines = d.parts.filter((p) => r.sections.includes(p.key) && p.text !== null);
    var preview = lines.length
      ? lines.map((p) => `<div class="rpline"><i class="rpdot ${p.tone}"></i><span>${shEsc(p.text)}</span></div>`).join('')
      : `<div class="rpline">${shEsc(d.empty)}</div>`;
    var changed = this._rpChanged();
    return `<ha-card class="block rpcard"><div class="rpgrid">
      <div class="rpform">
        <div class="rphead"><div class="avatar"><ha-icon icon="mdi:email-fast-outline"></ha-icon></div>
          <div class="who"><div class="n">${shEsc(title)}</div><div class="s">${shEsc(this._t('rp_hint'))}</div></div>
          <ha-switch data-action="rp_enabled"${r.enabled ? ' checked' : ''} aria-label="${shEsc(label('enabled'))}"></ha-switch></div>
        <div class="rpfields${r.enabled ? '' : ' dim'}">
          <div class="rprow"><div class="rpfield"><span class="rplabel">${shEsc(label('weekday'))}</span><div class="segs" role="group" aria-label="${shEsc(label('weekday'))}">${days}</div></div>
          <div class="rpfield"><span class="rplabel">${shEsc(label('time'))}</span><label class="box rptime"><input type="time" data-draft="rp_time" value="${shEsc(r.time)}" aria-label="${shEsc(label('time'))}"></label></div></div>
          <div class="rpfield wide"><span class="rplabel">${shEsc(label('notify_services'))}</span><div class="segs scsegs" role="group">${targets}</div></div>
          <button class="rpskip" data-action="rp_skip" aria-pressed="${r.skip_if_ok}">${check(r.skip_if_ok)}<span>${shEsc(label('skip_if_ok'))}</span></button>
          <div class="rpcap">${shEsc(this._t('rp_content'))}</div>
          <div class="rptiles">${tiles}</div>
        </div>
        <div class="actions">${this._message('rp')}<span class="grow"></span>
          ${this._button('rp_send', 'mdi:send-outline', this._t('rp_preview'), { quiet: true, busy: this._busy.rp_send })}
          ${this._button('rp_save', 'mdi:content-save-outline', this._t('save'), { primary: true, busy: this._busy.rp_save, disabled: !changed })}</div>
      </div>
      <div class="rpprev"><div class="rpcap">${shEsc(this._t('rp_notif'))}</div>
        <div class="rpbubble"><div class="rpapp"><i></i>HOME ASSISTANT · ${shEsc(dayName(r.weekday).slice(0, 3))}. ${shEsc(r.time)}</div>
          <b>${shEsc(d.title)}</b>${preview}</div>
        <div class="s">${shEsc(this._l(`component.${SH_DOMAIN}.options.step.report.description`))}</div></div>
    </div></ha-card>${this._rpTrend(d.trend)}`;
  },

  // The same figures week after week (8 weeks): faults, Sentinel's recovery, open repairs, with their direction
  _rpTrend(weeks) {
    if (!weeks?.length) return '';
    var rows = [
      ['faults', 'mdi:flash-alert-outline', '', false],
      ['recovery', 'mdi:restart', ' %', true],
      ['repairs', 'mdi:wrench-outline', '', false],
    ]
      .map(([key, icon, unit, higherIsBetter]) => {
        var values = weeks.map((w) => w[key]);
        var known = values.filter((v) => v !== null && v !== undefined);
        if (!known.length) return '';
        var [before, now] = known.length > 1 ? known.slice(-2) : [known[0], known[0]];
        var better = higherIsBetter ? now > before : now < before;
        var dir = now === before ? 'rp_trend_stable' : better ? 'rp_trend_better' : 'rp_trend_worse';
        var tone = now === before ? '' : better ? 'good' : 'warn';
        var line = values.map((v) => (v === null || v === undefined ? '—' : v)).join(' · ');
        return this._inRow(icon, shEsc(this._t(`rp_tr_${key}`)), shEsc(`${line}${unit}`), tone, this._inPill(this._t(dir), tone));
      })
      .join('');
    return rows ? this._setCard('mdi:chart-timeline-variant', this._t('rp_trend', { n: weeks.length }), '', rows, shEsc(this._t('rp_trend_note'))) : '';
  },

  async _rpSave(send) {
    var key = send ? 'rp_send' : 'rp_save';
    var settings = this._rpDraft();
    if (!settings || this._busy[key]) return;
    this._busy[key] = true;
    delete this._messages.rp;
    this._render();
    try {
      await this._hass.callWS({ type: 'system_hub/report_save', settings, send: Boolean(send) });
      if (send) this._toast(this._t('rp_sent'));
      else {
        this._rpEdit = {};
        delete this._draft.rp_time;
        this._toast(this._t('saved'));
        await this._inLoad('rp', { type: 'system_hub/report' }, 0, true, 'settings');
      }
    } catch (err) {
      this._messages.rp = { text: this._t('failed', { error: shErr(err) }), tone: 'bad' };
    }
    delete this._busy[key];
    this._render();
  },

  _rpToggle(field, value) {
    var r = this._rpDraft();
    if (!r) return;
    this._rpEdit ??= {};
    if (this._draft.rp_time) this._rpEdit.time = this._draft.rp_time;
    if (field === 'notify_services' || field === 'sections') {
      var list = new Set(r[field]);
      list.has(value) ? list.delete(value) : list.add(value);
      var order = field === 'sections' ? this._inData('rp').parts.map((p) => p.key) : [...list].sort();
      this._rpEdit[field] = order.filter((v) => list.has(v));
    } else this._rpEdit[field] = value === undefined ? !r[field] : value;
    this._render();
  },

  // The clicks of these parts: true when handled
  _inClick(button, action) {
    var data = button.dataset;
    var call = async (busyKey, msg, after) => {
      this._busy[busyKey] = true;
      this._render();
      try {
        await (msg.service ? this._hass.callService(msg.domain, msg.service, msg.data) : this._hass.callWS(msg));
        if (after) await after();
      } catch (err) {
        this._toast(this._t('failed', { error: shErr(err) }));
      }
      delete this._busy[busyKey];
      this._render();
    };
    switch (action) {
      case 'mt_open':
        this._mtForm = { minutes: 60 };
        return this._render();
      case 'mt_cancel':
        this._mtForm = null;
        return this._render();
      case 'mt_minutes':
        this._mtForm = { ...(this._mtForm || {}), minutes: Number(data.minutes) };
        return this._render();
      case 'mt_pick': {
        const picked = new Set(this._mtForm[data.kind] || []);
        if (picked.has(data.id)) picked.delete(data.id);
        else picked.add(data.id);
        this._mtForm = { ...this._mtForm, [data.kind]: [...picked] };
        return this._render();
      }
      case 'mt_go': {
        const form = this._mtForm || {};
        const target = form.pickLabels?.length || form.pickAreas?.length ? { labels: form.pickLabels || [], areas: form.pickAreas || [] } : undefined;
        return this._mtCall('start', { minutes: form.minutes || null, reason: this._draft.mt_reason || '', ...(target ? { target } : {}) });
      }
      case 'mt_extend':
        return this._mtCall('extend', { minutes: 60 });
      case 'mt_stop':
        return this._mtCall('stop');
      case 'rf_view':
        this._rfView = data.view;
        return this._render();
      case 'au_why': {
        var picked = this._draft.au_why || Object.keys(this._hass?.states || {}).find((e) => e.startsWith('automation.'));
        return this._inLoad('au_why', { type: 'system_hub/automation_why', entity_id: picked, hours: Number(this._draft.au_hours || 24) }, 0, true, 'automations');
      }
      case 'au_dry': {
        var runnable = Object.keys(this._hass?.states || {}).filter((e) => e.startsWith('automation.') || e.startsWith('script.')).sort();
        var pairs = (this._draft.au_states || '').split(',').map((v) => v.trim()).filter(Boolean);
        if (pairs.some((v) => !/^[a-z_]+\.[a-z0-9_]+\s*=\s*.+$/i.test(v))) {
          this._in.au_dry = { error: 'entity_id = state' };
          return this._render();
        }
        var mock = Object.fromEntries(pairs.map((v) => [v.split('=')[0].trim(), v.slice(v.indexOf('=') + 1).trim()]));
        return this._inLoad('au_dry', { type: 'system_hub/automation_dry_run', trigger: this._draft.au_trigger || '', states: mock, entity_id: this._draft.au_dry || runnable[0] }, 0, true, 'automations');
      }
      case 'ch_reload':
        return call(`ch_reload:${data.entry}`, { domain: 'homeassistant', service: 'reload_config_entry', data: { entry_id: data.entry } }, () => this._load());
      case 'hh_scan':
        return call('hh_scan', { type: 'system_hub/host', recheck: true }, () => this._load());
      case 'hh_apply':
        if (data.kind === 'create_full_backup') {
          this._confirm = `hh_apply:${data.uuid}`;
          return this._render();
        }
        return call(`${action}:${data.uuid}`, { type: 'system_hub/host_fix', action: 'apply', uuid: data.uuid }, () => this._load());
      case 'hh_apply_cancel':
        this._confirm = null;
        return this._render();
      case 'hh_apply_confirm':
        this._confirm = null;
        return call(`hh_apply:${data.uuid}`, { type: 'system_hub/host_fix', action: 'apply', uuid: data.uuid }, () => this._load());
      case 'hh_dismiss':
        return call(`${action}:${data.uuid}`, { type: 'system_hub/host_fix', action: 'dismiss', uuid: data.uuid }, () => this._load());
      case 'hh_ignore':
      case 'hh_unignore':
        return call(`${action}:${data.key}`, { type: 'system_hub/host_ignore', key: data.key, ignore: action === 'hh_ignore' }, () => this._load());
      case 'os_sel':
        this._osSel ??= new Set();
        if (this._osSel.has(data.id)) this._osSel.delete(data.id);
        else this._osSel.add(data.id);
        this._osAsk = false;
        return this._render();
      case 'os_all': {
        var stats = (this._in?.os?.data?.statistics || []).filter((s) => s.removable === true);
        this._osSel = new Set(this._osSel?.size === stats.length ? [] : stats.map((s) => s.statistic_id));
        this._osAsk = false;
        return this._render();
      }
      case 'os_ask':
        this._osAsk = true;
        return this._render();
      case 'os_cancel':
        this._osAsk = false;
        return this._render();
      case 'os_clear':
        return call('os_clear', { type: 'system_hub/statistics_clear', statistic_ids: [...(this._osSel || [])] }, async () => {
          this._osAsk = false;
          this._osSel = new Set();
          await this._inLoad('os', { type: 'system_hub/statistics' }, 0, true, 'database');
        });
      case 'rf_lo_scan':
        this._loAsk = null;
        return this._inLoad('lo', { type: 'system_hub/leftovers', force: true }, 0, true, 'orphans').then(() => this._load());
      case 'rf_lo_sel':
        this._loSel ??= new Set();
        if (this._loSel.has(data.id)) this._loSel.delete(data.id);
        else this._loSel.add(data.id);
        this._loAsk = null;
        return this._render();
      case 'rf_lo_all': {
        var files = this._in?.lo?.data?.file || [];
        this._loSel = new Set(this._loSel?.size === files.length ? [] : files.map((f) => f.id));
        this._loAsk = null;
        return this._render();
      }
      case 'rf_lo_ask':
        this._loAsk = { kind: data.kind, ids: JSON.parse(data.ids) };
        return this._render();
      case 'rf_lo_cancel':
        this._loAsk = null;
        return this._render();
      case 'rf_lo_remove': {
        var ask = this._loAsk;
        if (!ask) return;
        return call('rf_lo_remove', { type: 'system_hub/leftovers_remove', kind: ask.kind, ids: ask.ids }, async () => {
          this._loAsk = null;
          this._loSel = new Set();
          await this._inLoad('lo', { type: 'system_hub/leftovers' }, 0, true, 'orphans');
          await this._load();
        });
      }
      case 'rf_lo_ignore':
        return call(`rf_lo_ignore:${data.key}`, { type: 'system_hub/leftovers_ignore', key: data.key }, () => this._inLoad('lo', { type: 'system_hub/leftovers' }, 0, true, 'orphans'));
      case 'rf_type':
        this._rfType = data.type;
        return this._render();
      case 'rf_scan':
        return this._inLoad('rf', { type: 'system_hub/references', force: true }, 0, true, 'orphans').then(() => this._load());
      case 'rf_ignore':
        return call(`rf_ignore:${data.key}`, { type: 'system_hub/references_ignore', key: data.key }, () => this._inLoad('rf', { type: 'system_hub/references' }, 0, true, 'orphans'));
      case 'ai_ignore':
        return call(`ai_ignore:${data.entity}`, { type: 'system_hub/automations_ignore', entity_id: data.entity }, () => this._load());
      case 'ai_link_ignore':
      case 'ai_link_unignore':
        return call(`${action}:${data.entity}`, { type: 'system_hub/linked_ignore', entity_id: data.entity, ignore: action === 'ai_link_ignore' }, () => this._load());
      case 'au_conflict_done':
      case 'au_conflict_normal':
      case 'au_conflict_watch':
        return call(`${action}:${data.key}`, { type: 'system_hub/conflict', key: data.key, action: action.slice(12) }, () => this._inLoad('au_audit', { type: 'system_hub/automation_audit' }, 0, true, 'automations'));
      case 'ai_disable':
        return call(`ai_disable:${data.entity}`, { domain: 'automation', service: 'turn_off', data: { entity_id: data.entity } }, () => this._load());
      case 'fw_refresh':
        return this._inLoad('fw', { type: 'system_hub/firmware' }, 0, true, 'silent');
      case 'fw_install':
        return call(`fw_install:${data.entity}`, { domain: 'update', service: 'install', data: { entity_id: data.entity } }, () => this._inLoad('fw', { type: 'system_hub/firmware' }, 0, true, 'silent'));
      case 'fw_all':
        return this._fwAll();
      case 'fw_net':
        this._fwNet = data.value;
        return this._render();
      case 'su_ack':
        return call('su_ack', { type: 'system_hub/startup_ack' }, () => this._load());
      case 'rp_send':
        return this._rpSave(true);
      case 'rp_save':
        return this._rpSave(false);
      case 'rp_enabled':
        return this._rpToggle('enabled');
      case 'rp_skip':
        return this._rpToggle('skip_if_ok');
      case 'rp_persistent':
        return this._rpToggle('persistent');
      case 'rp_day':
        return this._rpToggle('weekday', data.value);
      case 'rp_notify':
        return this._rpToggle('notify_services', data.value);
      case 'rp_part':
        return this._rpToggle('sections', data.value);
      default:
        return false;
    }
  },
};

Object.assign(SystemHubPanel.prototype, SH_INSIGHTS_METHODS);

SystemHubPanel.STYLE += `
    ha-card.mtband { display:flex; align-items:center; gap:14px; flex-wrap:wrap; padding:12px 16px; color:#fff; background:#5b4bc4; }
    ha-card.mtband .avatar { width:40px; height:40px; border-radius:50%; display:grid; place-items:center; background:rgba(255,255,255,.18); color:#fff; flex:none; }
    ha-card.mtband .avatar ha-icon { color:#fff; }
    ha-card.mtband .who { flex:1; min-width:200px; }
    ha-card.mtband .n { font-weight:500; color:#fff; }
    ha-card.mtband .s { color:rgba(255,255,255,.85); font-size:13px; }
    ha-card.mtband .act, ha-card.mtband .act ha-icon { color:#fff; }
    ha-card.mtband .act { background:transparent; border-color:rgba(255,255,255,.6); box-shadow:none; }
    .mtform { flex-wrap:wrap; }
    .mtform .box { flex:1 1 200px; }
    .bclist { display:flex; flex-direction:column; gap:8px; padding:10px 12px; border-radius:10px; background:var(--card-background-color, #fff); box-shadow:0 0 0 1px var(--divider-color); }
    .bchead { font-size:12px; font-weight:500; letter-spacing:.06em; text-transform:uppercase; color:var(--secondary-text-color); }
    .bcitem { display:flex; gap:10px; align-items:flex-start; font-size:14px; }
    .bcitem ha-icon { --mdc-icon-size:18px; color:var(--error-color, #db4437); flex:none; margin-top:1px; }
    .bcnote { display:flex; align-items:center; gap:6px; font-size:13px; }
    .bcpill { display:flex; }
    .bcitem .s { font-size:13px; }
    .bcnote ha-icon { --mdc-icon-size:16px; color:var(--success-color, #43a047); }
    .rfgroup { border-top:1px solid var(--divider-color); }
    .rfgroup:first-of-type { border-top:0; }
    .rfrefs { padding-left:28px; }
    .rfrefs .who .s { white-space:normal; overflow-wrap:anywhere; }
    .rfrefs code, .item code { font-size:12px; }
    .subars { display:flex; align-items:flex-end; gap:8px; height:170px; padding:12px 16px 14px; }
    .subar { flex:1; display:flex; flex-direction:column; align-items:center; gap:6px; min-width:0; }
    .subar i { display:block; width:100%; max-width:42px; border-radius:8px 8px 4px 4px; background:color-mix(in srgb, var(--primary-color) 35%, transparent); }
    .subar.last i { background:var(--primary-color); }
    .subar .s { font-size:11px; white-space:nowrap; }
    .subarrow { width:clamp(60px, 18vw, 220px); }
    .subarrow .dbbar { margin-top:0; height:6px; border-radius:3px; }
    .sunum { min-width:56px; text-align:right; font-weight:500; }
    .fcspark { width:80px; height:24px; flex:none; }
    .suack { display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
    .fwtiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(220px, 1fr)); gap:12px; }
    .fwtile { display:flex; flex-direction:column; align-items:flex-start; gap:6px; padding:14px 16px; border-radius:14px; background:var(--secondary-background-color); min-width:0; }
    .fwtile.link { cursor:pointer; }
    .fwhead { display:flex; align-items:center; gap:10px; width:100%; min-width:0; }
    .fwhead .n { font-weight:500; flex:1; min-width:0; overflow-wrap:anywhere; }
    .fwtile > .s { font-size:13px; color:var(--secondary-text-color); max-width:100%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
    .fwico { width:38px; height:38px; border-radius:50%; display:grid; place-items:center; flex:none; background:color-mix(in srgb, var(--success-color, #43a047) 18%, transparent); color:var(--success-color, #43a047); }
    .fwico.warn { background:color-mix(in srgb, var(--warning-color, #ffa600) 18%, transparent); color:var(--warning-color, #ffa600); }
    .fwico ha-icon { --mdc-icon-size:20px; }
    .fwver { font-family:var(--code-font-family, ui-monospace, monospace); font-size:14px; overflow-wrap:anywhere; }
    .fwarrow { color:var(--primary-color); }
    .fwactions { margin:0 0 8px; }
    .fwnets { margin:0 0 10px; flex-wrap:wrap; }
    .fwfoot { display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap; width:100%; }
    .rpgrid { display:flex; gap:18px; flex-wrap:wrap; align-items:flex-start; }
    .rpform { flex:1 1 520px; min-width:0; display:flex; flex-direction:column; gap:14px; }
    .rphead { display:flex; align-items:center; gap:12px; }
    .rphead .avatar { width:44px; height:44px; border-radius:50%; display:grid; place-items:center; flex:none; background:color-mix(in srgb, var(--warning-color, #ffa600) 18%, transparent); color:var(--warning-color, #ffa600); }
    .rphead .who { flex:1; min-width:0; }
    .rphead .n { font-size:18px; font-weight:500; }
    .rpfields { display:flex; flex-direction:column; gap:12px; }
    .rpfields.dim { opacity:.55; }
    .rprow { display:flex; gap:16px; flex-wrap:wrap; align-items:flex-end; }
    .rpfield { display:flex; flex-direction:column; gap:6px; }
    .rplabel { font-size:14px; color:var(--secondary-text-color); }
    .rptime { max-width:160px; }
    .rptime input { font:inherit; }
    .rpskip { display:flex; align-items:center; gap:10px; border:0; background:none; padding:4px 0; font:inherit; color:var(--primary-text-color); cursor:pointer; text-align:left; min-height:44px; }
    .rpcheck { --mdc-icon-size:22px; color:var(--secondary-text-color); flex:none; }
    .rpcheck.on { color:var(--primary-color); }
    .rpcap { font-size:12px; font-weight:500; letter-spacing:.06em; text-transform:uppercase; color:var(--secondary-text-color); margin-top:4px; }
    .rptiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(240px, 1fr)); gap:10px; }
    .rptile { display:flex; align-items:center; gap:12px; padding:10px 14px; border:0; border-radius:14px; background:var(--secondary-background-color); color:var(--primary-text-color); font:inherit; text-align:left; cursor:pointer; min-height:56px; }
    .rptile .who { display:flex; flex-direction:column; min-width:0; }
    .rptile .n { font-weight:500; }
    .rptile .s { display:flex; align-items:center; gap:6px; font-size:13px; color:var(--secondary-text-color); min-width:0; }
    .rptext { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; min-width:0; }
    .rptile.off .n { color:var(--secondary-text-color); }
    .rpdot { display:inline-block; width:9px; height:9px; border-radius:50%; flex:none; background:var(--success-color, #43a047); }
    .rpdot.warn { background:var(--warning-color, #ffa600); }
    .rpdot.bad { background:var(--error-color, #db4437); }
    .rpprev { flex:0 1 380px; min-width:280px; display:flex; flex-direction:column; gap:12px; padding:18px; border-radius:16px; background:#1c1c1e; color:#fff; }
    .rpprev .rpcap { color:#bbb; margin:0; }
    .rpprev > .s { color:#aaa; font-size:13px; }
    .rpbubble { display:flex; flex-direction:column; gap:8px; padding:14px 16px; border-radius:16px; background:#2c2c2e; font-size:14px; line-height:1.45; }
    .rpapp { display:flex; align-items:center; gap:8px; color:#bbb; font-size:12px; }
    .rpapp i { width:18px; height:18px; border-radius:5px; background:#03a9f4; }
    .rpline { display:flex; gap:8px; align-items:baseline; }
    .rpline .rpdot { transform:translateY(-1px); }
    .fcspark.warn { --tone:var(--warning-color, #ffa600); }
    .fcspark.bad { --tone:var(--error-color, #db4437); }
    @media (max-width: 600px) {
      .subarrow, .fcspark { display:none; }
      .rfrefs { padding-left:0; }
    }`;

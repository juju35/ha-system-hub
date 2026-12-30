// Status tab: the health of the instance at a glance. A score out of 100 (100, less 15 per area needing action, 5 per
// area to watch, 1 per area with something to know, capped at 60 by a failed backup, a full disk or passwords in clear), then one tile per area in the order of the tabs: its level, what
// it says in a few words, its details; a click opens its tab. Worked out here from what the panel already reads.
import { SH_MODULE_ICONS, shEsc, shGroupOf, shIntegration, shNum } from "./core.js";
import { shBytes, shTone } from "./network-graphs.js";
import { SH_THRESHOLDS, shDisks, shProcess } from "./monitor-helpers.js";
import { SystemHubPanel } from "./panel.js";

export var SH_STATUS_WEIGHTS = { bad: 15, warn: 5, info: 1, good: 0 };
// The highest score while a cap holds (_stCaps): to watch at best
export var SH_STATUS_CAP = 60;

// The emblem beside the score, drawn after System Hub's logo in the colour of the ring: the house with its hub (the
// modules around a centre) and a badge cut out of its roof, a pulse in good health, "!" to watch, "×" with a problem
export var SH_STATUS_GLYPHS = {
  good: '<polyline points="-34,3 -16,3 -7,-20 6,24 15,-4 34,-4" fill="none" stroke="#fff" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>',
  warn: '<line x1="0" y1="-24" x2="0" y2="6" stroke="#fff" stroke-width="12" stroke-linecap="round"/><circle cx="0" cy="25" r="7.5" fill="#fff"/>',
  bad: '<path d="M-18 -18 L18 18 M18 -18 L-18 18" stroke="#fff" stroke-width="12" stroke-linecap="round"/>',
};

export var SH_STATUS_METHODS = {
  // One area: [tone, value, details] or null when there is nothing to show (module off, nothing read yet)
  _stArea(tab) {
    var s = this._state;
    var n = (key, count) => this._t(key, { n: count });
    var join = (parts) => parts.filter(Boolean).join(' · ');
    if (tab === 'system') {
      var sensors = s.system || [];
      if (!sensors.length) return null;
      var one = (key) => sensors.find((x) => x.key === key);
      var th = { ...SH_THRESHOLDS, ...(s.thresholds || {}) };
      var disks = shDisks(sensors);
      var disk = disks.map((d) => shNum(d.state)).filter((v) => v !== null);
      var checks = [
        ['cpu', shNum(one('processor_use')?.state), 'CPU', '%'],
        ['ram', shNum(one('memory_use_percent')?.state), 'RAM', '%'],
        ['temperature', shNum(one('processor_temperature')?.state), '', '°C'],
        ['disk', disk.length ? Math.max(...disk) : null, this._t('disk'), '%'],
      ].filter(([, v]) => v !== null);
      var tones = checks.map(([key, v]) => shTone(v, th[key][0], th[key][1]));
      // The disk forecast: full within 30 days is to watch, within 7 days a problem
      var fc = s.forecast;
      if (fc?.tone && fc.tone !== 'good') tones.push(fc.tone);
      var tone = tones.includes('bad') ? 'bad' : tones.includes('warn') ? 'warn' : 'good';
      var high = checks.filter((_c, i) => tones[i] !== 'good').map(([, , label]) => label || this._t('temperature'));
      var value = high.length ? this._t('st_high', { what: high.join(', ') }) : fc?.tone && fc.tone !== 'good' ? this._t('fc_full_short', { n: fc.days }) : this._t('st_normal');
      return [tone, value, join([...checks.map(([, v, label, unit]) => `${label ? `${label} ` : ''}${Math.round(v)} ${unit}`), fc?.days != null ? this._t('fc_full_short', { n: fc.days }) : ''])];
    }
    if (tab === 'system_host') {
      var hh = s.host;
      if (!hh || hh.loading) return null;
      var hhWear = typeof hh.host?.disk_life_time === 'number' ? Math.round(hh.host.disk_life_time) : null;
      var hhProblems = hh.unhealthy.length + hh.unsupported.length;
      var bkCheck = hh.issues.some((i) => i.type === 'no_current_backup') ? hh.backup_check : null;
      var hhIssues = bkCheck?.status === 'covered' ? hh.issues.filter((i) => i.type !== 'no_current_backup') : hh.issues;
      var bkHeadline =
        bkCheck?.status === 'none'
          ? this._t('hh_bk_status_none')
          : bkCheck?.status === 'partial'
            ? this._t('hh_bk_status_partial')
            : '';
      var bkMissing =
        bkCheck?.status === 'partial' && bkCheck.missing?.length
          ? this._t('hh_bk_missing_short', { items: bkCheck.missing.map((m) => this._hhMissingLabel(m)).join(', ') })
          : bkCheck?.status === 'unknown'
            ? this._t('hh_bk_status_unknown')
            : '';
      var hhValue = hh.unhealthy.length
        ? this._t('hh_pill_unhealthy')
        : hhProblems
          ? this._t('hh_pill_unsupported')
          : hhIssues.length === 1 && hhIssues[0].type === 'no_current_backup' && bkHeadline
            ? bkHeadline
            : hhIssues.length
              ? n('hh_n_issues', hhIssues.length)
              : hh.reboot
                ? this._t('hh_reboot')
                : this._t('st_all_good');
      return [
        hh.tone || 'good',
        hhValue,
        join([
          hhIssues.length && hhProblems ? n('hh_n_issues', hhIssues.length) : '',
          bkMissing,
          hh.reboot && (hhProblems || hhIssues.length) ? this._t('hh_reboot') : '',
          hhWear !== null ? this._t('hh_wear', { n: hhWear }) : '',
          hh.under_voltage ? this._t('hh_voltage_bad') : '',
        ]),
      ];
    }
    if (tab === 'configuration') {
      var cf = s.configuration;
      if (!cf) return null;
      var cfLoaded = cf.automations.length + cf.scripts.length;
      var cfReauth = cf.integrations.filter((i) => i.problem === 'reauth');
      return [
        cf.tone || 'good',
        cfLoaded ? n('ch_n_not_loaded', cfLoaded) : cfReauth.length ? n('ch_n_reauth', cfReauth.length) : cf.integrations.length ? n('ch_n_integrations', cf.integrations.length) : this._t('st_all_good'),
        join([...cf.automations.map((a) => a.name), ...cf.integrations.map((i) => i.title)]),
      ];
    }
    if (tab === 'containers') {
      var data = s.containers;
      if (!data) return null;
      var list = data.containers || [];
      var down = list.filter((c) => c.down);
      var procs = (s.system || []).filter((x) => x.key === 'process');
      // The processes that may be stopped (System settings) are no problem
      var stopped = procs.filter((p) => p.state !== 'on' && !p.stoppable);
      var images = list.filter((c) => c.update_available);
      var running = list.filter((c) => c.state === 'started' || c.state === 'startup').length;
      var problems = down.length + stopped.length;
      return [
        problems ? 'bad' : images.length || data.error ? 'warn' : 'good',
        problems ? n('st_stopped', problems) : images.length ? n('st_available', images.length) : this._t('st_all_running'),
        join([...down.map((c) => c.container || c.name), ...stopped.map((p) => shProcess(p)), `${running}/${list.length}`]),
      ];
    }
    if (tab === 'marketplace') {
      var market = s.marketplace;
      // Home Assistant, the add-ons and the devices when the module reads them; else Core and OS alone
      var others = s.system_updates
        ? (s.system_updates.available || []).map((u) => `${u.title} ${u.latest}`)
        : (s.updates || []).filter((u) => u.state === 'on').map((u) => `${u.key === 'core' ? 'Core' : 'OS'} ${u.latest}`);
      if (!market && !others.length) return null;
      var repos = market?.list || [];
      var count = repos.length + others.length;
      // Extension health, once the Updates tab read it: an archived, removed or deprecated extension is worth a look
      var severe = this._wtState?.health?.severe || 0;
      return [
        market?.state === 'error' ? 'bad' : count || severe ? 'warn' : 'good',
        count ? n('st_available', count) : severe ? `${this._t('eh_title')} · ${severe}` : this._t('up_to_date'),
        join([...others, ...repos.map((u) => `${u.title} ${u.latest}`), count && severe ? `${this._t('eh_title')} · ${severe}` : '']),
      ];
    }
    if (tab === 'database') {
      var db = this._db?.data;
      if (!s.database || !db) return null;
      var dbTone = this._dbTone(db.size);
      // State storms caught live: worth a look
      var storms = s.database.storms?.total || 0;
      return [
        dbTone === 'bad' || storms ? 'warn' : dbTone || 'good',
        typeof db.size === 'number' ? shBytes(db.size) : this._t('db_days', { n: db.keep_days }),
        join([
          dbTone === 'bad' ? this._t('db_over', { n: s.database.max_size }) : '',
          this._t('db_days', { n: db.keep_days }),
          this._t('db_n_states', { n: (db.total_day ?? 0).toLocaleString(this._hass?.language) }),
          storms ? `${this._t('sm_title')} · ${storms}` : '',
          db.top?.[0] ? `${db.top[0].name} ×${db.top[0].count}` : '',
        ]),
      ];
    }
    if (tab === 'startup') {
      var su = s.startup;
      if (!su?.last) return null;
      var secs = (v) => this._t('su_s', { n: Math.round(v) });
      return [
        su.slower.length ? 'warn' : 'good',
        su.last.duration != null ? secs(su.last.duration) : this._t('su_unknown'),
        join([
          su.delta != null ? `${su.delta > 0 ? '+' : ''}${secs(su.delta)}` : '',
          su.slower.length ? this._t('su_slower_short', { names: su.slower.map((d) => this._integrationName(d)).join(', ') }) : '',
          su.integrations[0] ? `${this._integrationName(su.integrations[0].domain)} ${secs(su.integrations[0].seconds)}` : '',
        ]),
      ];
    }
    if (tab === 'security') {
      var sc = s.security && this._scSummary();
      if (!sc) return null;
      var refusedN = sc.refused.reduce((sum, r) => sum + r.day, 0);
      return [
        sc.tone,
        sc.refused.length ? n('sc_n_refused', refusedN) : sc.unprotected.length ? n('sc_n_unprotected', sc.unprotected.length) : sc.warn ? n('sc_n_points', sc.warn) : this._t('sc_all_good'),
        join([
          ...sc.refused.slice(0, 2).map((r) => `${r.ip} ×${r.day}`),
          sc.refused.length && sc.unprotected.length ? n('sc_n_unprotected', sc.unprotected.length) : '',
          sc.noMfa.length ? n('sc_n_no_mfa', sc.noMfa.length) : '',
          sc.clear.length ? n('sc_n_in_clear', sc.clear.length) : '',
          sc.unused.length ? n('sc_n_unused', sc.unused.length) : '',
          sc.obNew ? n('sc_n_outbound_new', sc.obNew) : '',
          sc.http ? this._t('sc_https_no') : '',
          sc.certsBad.length ? n('ce_n_expired', sc.certsBad.length) : sc.certsWarn.length ? n('ce_n_soon', sc.certsWarn.length) : '',
        ]),
      ];
    }
    if (tab === 'logs') {
      if (!s.logs || !this._lg?.entries) return null;
      // Only the frequent errors make a problem (an integration at the threshold in 24 h): an occasional error is
      // part of a normal day and stays in the Logs tab, without lowering the score
      var day = this._lgGroups('error', 'day');
      var worst = day.filter((g) => g.errors >= (s.logs.error_threshold ?? 10));
      var frequent = worst.reduce((sum, g) => sum + g.errors, 0);
      var occasional = day.reduce((sum, g) => sum + g.errors, 0) - frequent;
      if (!worst.length) return ['good', this._t('lg_no_frequent'), occasional ? this._lgCount('lg_n_occasional', occasional) : ''];
      return ['bad', this._lgCount('lg_n_errors', frequent), join(worst.slice(0, 3).map((g) => `${shIntegration(g.domain)} ×${g.errors}`))];
    }
    if (tab === 'silent') {
      var sl = s.silent;
      if (!sl) return null;
      var quiet = (sl.devices || []).filter((d) => d.silent);
      var weak = (sl.devices || []).filter((d) => !d.silent && d.signal?.weak);
      // Expected updates late: as a silent device, worth a look
      var late = sl.expected?.late || 0;
      return [
        quiet.length || late ? 'warn' : weak.length ? 'info' : 'good',
        quiet.length ? n('sl_n_silent', quiet.length) : late ? `${this._t('ex_late')} · ${late}` : weak.length ? n('sl_n_weak', weak.length) : this._t('sl_all_heard'),
        join([
          ...quiet.map((d) => d.name),
          quiet.length && late ? `${this._t('ex_late')} · ${late}` : '',
          weak.length && (quiet.length || late) ? n('sl_n_weak', weak.length) : '',
          quiet.length ? '' : this._t('sl_followed', { n: sl.tracked ?? 0 }),
        ]),
      ];
    }
    if (tab === 'backups') {
      if (!s.backups) return null;
      var bk = this._bkSummary();
      if (!bk) return null;
      return [
        bk.tone,
        bk.lastOk ? this._t('bk_ago', { when: this._rel(bk.lastOk) }) : this._t('bk_none'),
        join([bk.failed ? this._bkFailLabel(bk) : '', ...bk.failing.map((a) => a.name), bk.running ? this._t('backing_up') : bk.next ? `${this._t('next_backup')} ${this._rel(bk.next)}` : '']),
      ];
    }
    if (tab === 'purge') {
      var pg = s.purge;
      if (!pg) return null;
      var pgSum = this._pgSummary();
      return [
        pg.last_errors ? 'warn' : pgSum?.refused.length ? 'info' : 'good',
        pg.last_run ? this._t('pg_last_done', { n: pg.last_files ?? 0, size: shBytes(pg.last_bytes || 0) }) : this._t('pg_never'),
        join([
          pg.last_run ? this._rel(pg.last_run) : '',
          pg.last_errors ? this._t('pg_errors', { n: pg.last_errors }) : '',
          pgSum?.refused.length ? this._t('pg_n_left_out', { n: pgSum.refused.length }) : '',
          this._t('pg_rule', { n: pg.max_age ?? 30 }),
        ]),
      ];
    }
    if (tab === 'watchdog') {
      var wd = s.watchdog;
      if (!wd) return null;
      var unavailable = wd.unavailable || [];
      var gaveUp = unavailable.filter((u) => u.gave_up);
      return [
        gaveUp.length ? 'bad' : unavailable.length || wd.paused ? 'warn' : 'good',
        gaveUp.length ? n('st_gave_up', gaveUp.length) : unavailable.length ? n('st_unavailable', unavailable.length) : this._t('all_available'),
        join(unavailable.map((u) => `${u.title}${u.gave_up ? '' : ` ${u.reloads ?? 0}/${wd.max_reloads ?? ''}`}`)),
      ];
    }
    if (tab === 'automations') {
      var au = s.automations;
      var idle = au?.inactive?.list?.filter((a) => a.enabled).length || 0;
      if (au && !au.available) return au.inactive ? [idle ? 'info' : 'good', idle ? n('ai_n', idle) : this._t('auto_all_ok'), ''] : null;
      if (!au?.available) return null;
      var failures = au.failures || [];
      var linked = au.linked || [];
      var repeated = failures.some((f) => f.consecutive_failures > 1);
      return [
        repeated ? 'bad' : failures.length || linked.length ? 'warn' : 'good',
        failures.length ? n('st_failing', failures.length) : linked.length ? n('st_unavailable', linked.length) : this._t('auto_all_ok'),
        join([...failures.map((f) => `${f.name}${f.consecutive_failures > 1 ? ` ×${f.consecutive_failures}` : ''}`), linked.length ? n('st_linked', linked.length) : '', idle ? n('ai_n', idle) : '']),
      ];
    }
    if (tab === 'batteries') {
      var bat = s.batteries;
      if (!bat) return null;
      var low = (bat.batteries || []).filter((b) => b.low).sort((a, b) => (shNum(a.level) ?? 0) - (shNum(b.level) ?? 0));
      return [
        low.length ? 'warn' : bat.unavailable ? 'info' : 'good',
        low.length ? n('st_to_replace', low.length) : bat.unavailable ? n('st_unavailable', bat.unavailable) : this._t('st_all_good'),
        // A battery without a level (a binary sensor) is named alone, not shown at 0 %
        join(low.map((b) => (shNum(b.level) === null ? b.name : `${b.name} ${Math.round(shNum(b.level))} %`))),
      ];
    }
    if (tab === 'git_sync') {
      var git = s.git_sync;
      if (!git || git.available === false) return null;
      // With several repositories, the one most in need of action speaks for all
      var gitRepos = (s.git_sync_repos || []).filter((r) => r.available !== false);
      var weight = (r) => (r.last_error || r.status === 'error' || (r.ahead && r.behind) ? 2 : r.changed || r.ahead || r.behind ? 1 : 0);
      if (gitRepos.length > 1) git = gitRepos.reduce((a, b) => (weight(b) > weight(a) ? b : a));
      var error = git.last_error || git.status === 'error' || (git.ahead && git.behind);
      var changed = git.changed || 0;
      return [
        error ? 'bad' : changed || git.ahead || git.behind ? 'warn' : 'good',
        error ? this._t('st_error') : changed ? n('st_changed', changed) : git.ahead ? n('st_to_push', git.ahead) : git.behind ? this._t('behind', { n: git.behind }) : this._t('clean'),
        join([git.branch, git.ahead ? this._t('ahead', { n: git.ahead }) : '', git.last_push ? this._t('st_pushed', { when: this._rel(git.last_push) }) : '']),
      ];
    }
    if (tab === 'orphans') {
      var orph = s.orphans;
      if (!orph) return null;
      var total = orph.total ?? Object.values(orph.counts || {}).reduce((a, b) => a + b, 0);
      var devices = orph.devices ?? 0;
      // A broken reference breaks an automation, a script or a card: to watch
      var broken = orph.broken || 0;
      // Leftovers (a resource gone, files nothing uses…): something to know
      var left = orph.leftovers || 0;
      return [
        broken ? 'warn' : total || devices || left ? 'info' : 'good',
        broken ? n('rf_n_short', broken) : total ? n('st_entities', total) : devices ? n(devices === 1 ? 'st_device' : 'st_devices', devices) : left ? n('lo_n_short', left) : this._t('st_none'),
        join([
          broken && total ? n('st_entities', total) : '',
          devices ? n(devices === 1 ? 'st_device' : 'st_devices', devices) : '',
          left && (broken || total || devices) ? n('lo_n_short', left) : '',
          orph.last_scan ? this._t('st_scanned', { when: this._rel(orph.last_scan) }) : '',
        ]),
      ];
    }
    return null;
  },

  // What holds the score down whatever else passes: a failed backup, a disk about to fill, passwords in clear. Each
  // caps the score at SH_STATUS_CAP, so a home with one of them never reads healthy. [key, label] of those found.
  _stCaps() {
    var s = this._state;
    var caps = [];
    var bk = s.backups ? this._bkSummary() : null;
    // Proxmox VE's sensors that can't be read say nothing of the backup: shown, without a cap
    if (bk?.failed && !bk.unavailable) caps.push(['backups', this._t('st_cap_backup')]);
    var th = { ...SH_THRESHOLDS, ...(s.thresholds || {}) };
    var disks = shDisks(s.system || []).map((d) => shNum(d.state)).filter((v) => v !== null);
    if ((disks.length && Math.max(...disks) >= th.disk[1]) || s.forecast?.tone === 'bad') caps.push(['system', this._t('st_cap_disk')]);
    if (s.security && this._scSummary()?.clear.length) caps.push(['security', this._t('st_cap_clear')]);
    if (s.host?.unhealthy?.length) caps.push(['system_host', this._t('st_cap_unhealthy')]);
    return caps;
  },

  // The areas of the Status tab, how many of each tone, the score and its tone (the ring, the emblem, the sidebar icon).
  // The score is 100 less the weight of each area, capped by _stCaps(); each area that is not good carries its gain:
  // the points the score would win were it good (worked out again, caps included), the areas to handle first by gain.
  _stTone() {
    var areas = this._tabs()
      .filter((t) => t !== 'status' && t !== 'settings' && t !== 'yaml')
      .map((tab) => [tab, this._stArea(tab)])
      .filter(([, a]) => a);
    var counts = { bad: 0, warn: 0, info: 0, good: 0 };
    for (var [, [tone]] of areas) counts[tone] += 1;
    var caps = this._stCaps();
    var scoreOf = (list, capped) => {
      var raw = Math.max(0, 100 - list.reduce((sum, [, [t]]) => sum + SH_STATUS_WEIGHTS[t], 0));
      return capped.length ? Math.min(raw, SH_STATUS_CAP) : raw;
    };
    var raw = scoreOf(areas, []);
    var score = scoreOf(areas, caps);
    var gains = {};
    for (var [tab, [areaTone]] of areas) {
      if (areaTone === 'good') continue;
      var fixed = areas.map((a) => (a[0] === tab ? [tab, ['good']] : a));
      gains[tab] = scoreOf(fixed, caps.filter(([key]) => key !== tab)) - score;
    }
    return { areas, counts, score, raw, caps, gains, tone: score >= 80 ? 'good' : score >= 50 ? 'warn' : 'bad' };
  },

  // The score of one group of tabs: 100 less the weights of its areas
  _stGroupScore(mine) {
    return Math.max(0, 100 - mine.reduce((sum, [, [t]]) => sum + SH_STATUS_WEIGHTS[t], 0));
  },

  // The sidebar icon and its badge follow the Status tab: drawn again in this browser when they change
  // (system-hub-icons.js). Both take the overall tone (the ring): the icon its shape, the badge its colour, so the
  // badge matches the Status emblem. The badge counts the points to check (critical, to watch and info together).
  _reportTone() {
    if (!this._state?.loaded) return;
    var { counts, tone } = this._stTone();
    globalThis.systemHubSetTone?.(tone);
    globalThis.systemHubSetBadge?.(counts.bad + counts.warn + counts.info, tone);
  },

  // The version of Home Assistant and how long it has been up: the Status header's subtitle
  _stMeta() {
    var core = (this._state.updates || []).find((u) => u.key === 'core');
    var os = (this._state.updates || []).find((u) => u.key === 'os');
    var boot = (this._state.system || []).find((x) => x.key === 'last_boot');
    var bootAt = boot ? Date.parse(boot.state) : NaN;
    return [
      core?.installed ? `Home Assistant ${core.installed}` : '',
      os?.installed ? `OS ${os.installed}` : '',
      Number.isNaN(bootAt) ? '' : this._t('st_up', { time: this._uptime(Date.now() - bootAt).replace(/<[^>]+>/g, '') }),
    ].filter(Boolean);
  },

  // What System Hub did in the last 24 hours, the latest first: the Sentinel's reloads and plug cycles, the automatic
  // backup and the night's purge. [time, text, tone] of each, eight at most.
  _stLast24() {
    var s = this._state;
    var since = Date.now() - 86400000;
    var recent = (iso) => {
      var at = Date.parse(iso || '');
      return Number.isNaN(at) || at < since ? null : at;
    };
    var items = [];
    for (var h of s.watchdog?.history || []) {
      var at = recent(h.at);
      if (at === null) continue;
      var bad = h.kind.endsWith('failed') || h.kind.endsWith('gave_up');
      items.push([at, this._t(`st_tl_${h.kind}`, { name: h.title }), bad ? 'bad' : 'good']);
    }
    var bk = s.backups ? this._bkSummary() : null;
    // Each source followed tells its own: Home Assistant's backup, the virtual machine's
    var followed = s.backups?.selected?.sources;
    var ha = followed ? followed.find((x) => x.key === 'ha') : { last: bk?.lastOk };
    if (ha) {
      var bkOk = recent(ha.last);
      var bkTry = recent(bk?.lastTry);
      if (bk?.autoFailed && bkTry !== null) items.push([bkTry, this._t('st_tl_backup_failed'), 'bad']);
      else if (bkOk !== null) items.push([bkOk, this._t('st_tl_backup'), 'good']);
    }
    var vm = followed?.find((x) => x.key === 'vm');
    var vmAt = recent(vm?.last);
    if (vmAt !== null && vm.state !== 'unavailable') {
      items.push([vmAt, `Proxmox VE · ${this._t(vm.state === 'failed' ? 'backup_failed' : 'last_backup')}`, vm.state === 'failed' ? 'bad' : 'good']);
    }
    var pg = s.purge;
    var pgAt = recent(pg?.last_run);
    if (pgAt !== null) {
      var done = this._t('pg_last_done', { n: pg.last_files ?? 0, size: shBytes(pg.last_bytes || 0) });
      items.push([pgAt, this._t('st_tl_purge', { what: done }), pg.last_errors ? 'warn' : 'good']);
    }
    return items.sort((a, b) => b[0] - a[0]).slice(0, 8);
  },

  // What runs right now and will end by itself: the debug sessions of the Logs module
  _stRunning() {
    if (!this._tabs().includes('logs')) return [];
    this._inLoad('dbg', { type: 'system_hub/debug_sessions' }, 15000, false, 'status');
    var running = this._in?.dbg?.data?.running || [];
    return running.map((r) => [this._t('st_run_debug', { name: r.kind && r.kind !== 'integration' ? r.label : this._integrationName(r.domain) }), [this._t('dbg_until', { time: this._dbgClock(r.ends) }), this._t('dbg_lines', { n: r.lines })].join(' · ')]);
  },

  // A suggestion, as the mockup: the device that writes the most when it fills a quarter of the database's states or more,
  // to leave out of the recorder from the Database tab's advised configuration; Ignore hides it in this browser
  _stSuggestion() {
    var db = this._db?.data;
    var top = db?.top?.[0];
    if (!this._tabs().includes('database') || !top || !db.total_day) return null;
    var share = Math.round((top.count * 100) / db.total_day);
    var key = `${top.device_id || top.entity_id || top.name}`;
    var hidden = '';
    try {
      hidden = localStorage.getItem('system_hub.status.suggestion') || '';
    } catch {
      hidden = this._stSugHidden || '';
    }
    if (share < 25 || hidden === key || (top.entities || []).every((e) => e.excluded)) return null;
    return { key, name: top.name, share };
  },

  // What can be done from the list itself, as the mockup: the Sentinel's one integration given up tried again
  _stAction(tab) {
    if (tab !== 'watchdog') return '';
    var gaveUp = (this._state.watchdog?.unavailable || []).filter((u) => u.gave_up);
    return gaveUp.length === 1 ? this._button(`watchdog_reset:${gaveUp[0].entry_id}`, 'mdi:restart', this._t('try_again'), { primary: true }) : '';
  },

  // The score as a ring in its tone, with the number in the middle
  _stRing(score, tone) {
    var c = 2 * Math.PI * 42;
    return `<svg class="string ${tone}" viewBox="0 0 100 100" role="img" aria-label="${shEsc(`${score} / 100`)}"><circle cx="50" cy="50" r="42" class="sttrack"/>
      <circle cx="50" cy="50" r="42" class="starc" stroke-dasharray="${((c * score) / 100).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 50 50)"/>
      <text x="50" y="52" class="stnum">${score}</text><text x="50" y="68" class="stof">/ 100</text></svg>`;
  },

  // The Status tab, as its mockup: the score card (the ring, the counts, the cap, the maintenance mode) and the areas
  // to handle first, beside them what System Hub did and what runs; under them one card per group, its score as a bar
  // and a line per area
  _status() {
    var { areas, counts, score, raw, caps, gains, tone: ringTone } = this._stTone();
    var points = counts.bad + counts.warn + counts.info;
    var pills = [
      ['bad', 'st_n_bad', counts.bad],
      ['warn', 'st_n_warn', counts.warn],
      ['info', 'st_n_info', counts.info],
      ['good', 'st_n_good', counts.good],
    ]
      .filter(([, , n]) => n)
      .map(([tone, key, n]) => `<span class="pill ${tone}">${shEsc(this._t(key, { n }))}</span>`)
      .join('');
    // A cap that holds the score down, named under the counts, with the score it would have without it
    var capBand = caps.length
      ? `<div class="stcap bad"><ha-icon icon="mdi:lock-outline"></ha-icon><span class="grow"><b>${shEsc(this._t('st_cap', { n: SH_STATUS_CAP }))}</b> · ${shEsc(caps.map(([, label]) => label).join(' · '))}</span><span class="muted">${shEsc(this._t('st_cap_without', { n: raw }))}</span></div>`
      : '';
    var maintenance = this._state.maintenance?.active ? '' : this._mtForm ? this._mtControl() : `<div class="actions"><span class="grow"></span>${this._mtControl()}</div>`;
    var title = points ? this._t(points === 1 ? 'st_point' : 'st_points', { n: points }) : this._t('st_all_good');
    var scoreCard = `<ha-card class="stscore">${this._stRing(score, ringTone)}<div class="stsbody"><div class="ststitle">${shEsc(title)}</div><div class="stpills">${pills}</div>${capBand}${maintenance}</div></ha-card>`;
    // The areas to handle first: every area that is not good, the one that gains the most points first
    var rank = { bad: 3, warn: 2, info: 1, good: 0 };
    var worst = areas.filter(([, [tone]]) => tone !== 'good').sort(([a, [ta]], [b, [tb]]) => gains[b] - gains[a] || rank[tb] - rank[ta]);
    var priority = worst.length
      ? `<ha-card class="list stprio"><div class="lhead"><span class="lname">${shEsc(this._t('st_priority'))} · ${worst.length}</span><span class="grow"></span><span class="muted">${shEsc(this._t('st_priority_hint'))}</span></div>
        ${worst
          .map(
            ([tab, [tone, value, details]]) => `<div class="item ${tone}"><ha-icon icon="${SH_MODULE_ICONS[tab]}"></ha-icon>
          <div class="who"><div class="n">${shEsc(value)}</div>${details ? `<div class="s">${shEsc(details.split(' · ').slice(0, 3).join(' · '))}</div>` : ''}</div>
          <span class="muted stwhere">${shEsc(this._tabName(tab))}</span>${gains[tab] > 0 ? `<span class="stgain" title="${shEsc(this._t('st_gain_hint'))}">${shEsc(this._t('st_gain', { n: gains[tab] }))}</span>` : ''}${this._stAction(tab)}<button class="act${this._stAction(tab) ? ' quiet' : ' primary'}" data-action="st_open" data-tab="${tab}">${shEsc(this._t('st_view'))}</button></div>`,
          )
          .join('')}</ha-card>`
      : '';
    // Beside them: what System Hub did in the last 24 hours, as a timeline, and what runs now
    var last = this._stLast24();
    var timeline = last.length
      ? `<div class="sttl">${last.map(([at, text, tone]) => `<div class="sttlitem ${tone}"><b>${shEsc(this._mtClock(new Date(at).toISOString()))}</b> ${shEsc(text)}</div>`).join('')}</div>`
      : `<div class="muted">${shEsc(this._t('st_tl_none'))}</div>`;
    var running = this._stRunning();
    var sug = this._stSuggestion();
    var suggestion = sug
      ? `<ha-card class="list stsug"><div class="lhead"><span class="lname">${shEsc(this._t('st_suggestion'))}</span></div>
        <div class="strunrow"><b>${shEsc(this._t('st_sug_title', { name: sug.name }))}</b></div><div class="muted">${shEsc(this._t('st_sug_share', { n: sug.share }))}</div>
        <div class="actions"><button class="act primary" data-action="st_open" data-tab="database">${shEsc(this._t('db_adv_title'))}</button>${this._button('st_sug_hide', 'mdi:eye-off-outline', this._t('sc_ignore'), { quiet: true, data: { key: sug.key } })}</div></ha-card>`
      : '';
    var side = `<aside class="stside"><ha-card class="list stlast"><div class="lhead"><span class="lname">${shEsc(this._t('st_last24'))}</span><span class="grow"></span><span class="muted">${shEsc(this._t('st_last24_hint'))}</span></div>${timeline}</ha-card>
      ${running.length ? `<ha-card class="list strun"><div class="lhead"><span class="lname">${shEsc(this._t('st_running'))}</span></div>${running.map(([name, sub]) => `<div class="strunrow"><b>${shEsc(name)}</b> · ${shEsc(sub)}</div>`).join('')}</ha-card>` : ''}${suggestion}</aside>`;
    // One card per group shown, in the order of the tabs: its score as a bar in its worst tone, then a line per area
    var line = ([tab, [tone, value, details]]) => `<button class="stline ${tone}" data-action="st_open" data-tab="${tab}" aria-label="${shEsc(`${this._tabName(tab)}: ${value}`)}">
        <span class="stldot"></span><span class="sttxt"><span class="stname">${shEsc(this._tabName(tab))}</span><span class="stval">${shEsc(value)}</span>${details ? `<span class="stdet">${shEsc(details)}</span>` : ''}</span></button>`;
    var shown = this._groups().filter((group) => areas.some(([tab]) => shGroupOf(tab) === group));
    var groups = shown
      .map((group) => {
        var mine = areas.filter(([tab]) => shGroupOf(tab) === group);
        var gtone = mine.reduce((w, [, [t]]) => (rank[t] > rank[w] ? t : w), 'good');
        var gscore = this._stGroupScore(mine);
        return `<ha-card class="stgroup ${gtone}"><h2 class="stsec"><span class="stgname">${shEsc(this._groupName(group))}</span><span class="stgscore ${gtone}" title="${shEsc(this._t('st_group_score', { n: gscore }))}">${gscore}<small>/100</small></span></h2>
          <div class="stbar"><span style="width:${gscore}%"></span></div>${mine.map(line).join('')}</ha-card>`;
      })
      .join('');
    return `<div class="stcols"><div class="stmain">${scoreCard}${priority}</div>${side}</div><div class="stgroups">${groups}</div>`;
  },
};

Object.assign(SystemHubPanel.prototype, SH_STATUS_METHODS);
// For the status cards (system-hub-card.js), which read the panel without showing it
SystemHubPanel.ICONS = SH_MODULE_ICONS;
SystemHubPanel.groupOf = shGroupOf;

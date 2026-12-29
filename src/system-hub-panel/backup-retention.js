// Maintenance → Backups (5.0.0): the retention of each location, read from Home Assistant's own backup settings
// (backup/config/info): how many copies it keeps, which ones the next automatic backup deletes, and the last good copy
// (complete, database included, no location failed) — said when the next backup would delete it, and kept for good by
// a manual backup (Home Assistant's retention only deletes automatic ones).
// Maintenance → Updates: before installing a batch, what to know — the breaking changes of Core that concern this
// instance, the Marketplace updates that need a newer Home Assistant (installed after Core), and the blueprints with a
// newer version at their source (blueprint/import reads it without saving; system_hub/blueprint_update writes it once
// confirmed, only if the source still gives what was previewed, keeping a copy that Restore puts back).
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

export var SH_RETENTION_METHODS = {
  async _brLoad() {
    if (!this._hass?.callWS || this._br?.busy || (this._br?.at && Date.now() - this._br.at < 60000)) return;
    this._br = { ...(this._br || {}), busy: true };
    try {
      var answer = await this._hass.callWS({ type: 'backup/config/info' });
      this._br = { config: answer?.config || null, at: Date.now() };
    } catch (_err) {
      this._br = { config: null, at: Date.now() };
    }
    if (this._tab === 'backups') this._idleRender();
  },

  // Per location: its automatic backups newest first, those past the retention (copies or days) going next
  _brPlan(bk) {
    var r = this._br?.config?.retention || {};
    var auto = bk.backups.filter((b) => b.with_automatic_settings);
    var good = bk.backups.find((b) => !this._bkForeign(b) && this._bkHasDb(b) && b.homeassistant_included !== false && !(b.failed_agent_ids || []).length);
    var plans = bk.agents.map((a) => {
      var mine = auto.filter((b) => b.agents?.[a.id]);
      var going = [];
      if (Number.isInteger(r.copies) && r.copies > 0 && mine.length >= r.copies) going = mine.slice(r.copies - 1);
      if (Number.isInteger(r.days) && r.days > 0) going = [...new Set([...going, ...mine.filter((b) => Date.now() - Date.parse(b.date) > r.days * 86400000)])];
      return { ...a, kept: mine.length, going, goodGoing: Boolean(good && going.includes(good)) };
    });
    return { retention: r, plans, good };
  },

  _brCard(bk) {
    this._brLoad();
    if (!this._br?.config) return '';
    var plan = this._brPlan(bk);
    var r = plan.retention;
    var rule = Number.isInteger(r.copies) ? this._t('br_copies', { n: r.copies }) : Number.isInteger(r.days) ? this._t('br_days', { n: r.days }) : this._t('br_forever');
    var rows = plan.plans
      .map((p) => {
        var sub = p.going.length ? this._t('br_going', { n: p.going.length, when: this._rel(p.going.at(-1).date) }) : this._t('br_none_going');
        var tone = p.goodGoing ? 'bad' : p.going.length ? 'warn' : '';
        return this._inRow('mdi:server-network', shEsc(p.name), shEsc(`${rule} · ${this._t('bk_kept', { n: p.kept })} · ${sub}`), tone, this._inPill(p.goodGoing ? this._t('br_good_going') : `${p.kept}`, tone || 'good'));
      })
      .join('');
    var good = plan.good
      ? this._inRow('mdi:shield-check-outline', shEsc(this._t('br_good')), shEsc([this._rel(plan.good.date), this._bkSize(plan.good), this._t(plan.good.with_automatic_settings ? 'br_good_auto' : 'br_good_manual')].join(' · ')), plan.plans.some((p) => p.goodGoing) ? 'bad' : '', plan.good.with_automatic_settings ? this._button('bk_now', 'mdi:content-save-outline', this._t('br_keep'), { quiet: true }) : this._inPill(this._t('br_kept_for_good'), 'good'))
      : this._inRow('mdi:shield-alert-outline', shEsc(this._t('br_good')), shEsc(this._t('br_no_good')), 'bad');
    return this._scList('mdi:delete-clock-outline', this._t('br_title'), '', rows + good, shEsc(this._t('br_note')));
  },

  // Before a batch: what concerns this instance
  _buPreflight(list) {
    var rows = [];
    var core = (this._state.system_updates?.available || []).find((u) => u.kind === 'core');
    var bc = core ? this._bcCore() : null;
    if (bc && !bc.error && bc.relevant?.length) rows.push(this._inRow('mdi:alert-outline', shEsc(`Home Assistant ${bc.version}`), shEsc(this._t('bu_breaking', { n: bc.relevant.length, names: bc.relevant.map((x) => x.name).join(', ') })), 'bad', this._inPill(this._t('bu_read'), 'bad')));
    var needs = (this._wt?.().health?.items || []).filter((i) => i.findings?.includes('needs_ha') && list.some((u) => u.title === i.name || u.entity_id?.includes(i.name)));
    for (var i of needs) rows.push(this._inRow('mdi:sort-ascending', shEsc(i.name), shEsc(this._t('bu_order')), 'warn', this._inPill(this._t('bu_after_core'), 'warn')));
    rows.push(this._buBlueprints());
    return this._scList('mdi:clipboard-check-outline', this._t('bu_title'), '', this._message('bu') + rows.join(''), shEsc(this._t('bu_note')));
  },

  _buBlueprints() {
    return this._buBlueprintRows() + this._buBackups();
  },

  // The copies of the blueprints replaced, each with Restore (asked first)
  _buBackups() {
    if (this._bpBackups === undefined && this._hass?.callWS) {
      this._bpBackups = null;
      this._hass.callWS({ type: 'system_hub/blueprint_backups' }).then((list) => {
        this._bpBackups = Array.isArray(list) ? list : [];
        this._render();
      }).catch(() => { this._bpBackups = []; });
    }
    return (this._bpBackups || [])
      .map((b) => {
        var key = `${b.domain}/${b.path}`;
        var ask = this._bpRestore === key
          ? `<div class="note warn loask" role="alertdialog"><ha-icon icon="mdi:alert-outline"></ha-icon><span class="grow">${shEsc(this._t('bu_bp_restore_confirm', { path: b.path, when: this._rel(b.at) }))}</span>${this._button('bu_bp_restore', 'mdi:backup-restore', this._t('bu_bp_restore'), { danger: true, data: { key }, busy: this._busy.bu_bp_restore })}${this._button('bu_bp_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`
          : '';
        return this._inRow('mdi:backup-restore', `<code>${shEsc(b.path)}</code>`, shEsc(this._t('bu_bp_copy', { when: this._rel(b.at) })), '', this._button('bu_bp_restore_ask', 'mdi:backup-restore', this._t('bu_bp_restore'), { quiet: true, data: { key } })) + ask;
      })
      .join('');
  },

  _buBlueprintRows() {
    var bp = this._bp;
    if (!bp?.done) return this._inRow('mdi:floor-plan', shEsc(this._t('bu_bp')), shEsc(this._t('bu_bp_hint')), '', this._button('bu_bp_check', 'mdi:magnify', this._t('bu_bp_check'), { quiet: true, busy: bp?.busy }));
    if (!bp.found.length) return this._inRow('mdi:floor-plan', shEsc(this._t('bu_bp')), shEsc(this._t('bu_bp_none', { n: bp.checked })), 'good');
    return bp.found
      .map((b, n) => {
        var open = this._bpOpen === n;
        var diff = open ? `<div class="scnote">${shEsc(this._t('bu_bp_inputs', { added: b.added.join(', ') || '—', removed: b.removed.join(', ') || '—' }))}</div>` : '';
        var ask = this._bpAsk === n ? `<div class="note warn loask" role="alertdialog"><ha-icon icon="mdi:alert-outline"></ha-icon><span class="grow">${shEsc(`${this._t('bu_bp_confirm', { path: b.path })} ${this._t('bu_bp_copy_kept')}`)}</span>${this._button('bu_bp_save', 'mdi:download', this._t('bu_bp_update'), { danger: true, data: { n }, busy: this._busy.bu_bp_save })}${this._button('bu_bp_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>` : '';
        var end = `${this._inPill(this._t('bu_bp_new'), 'info')}${this._button('bu_bp_diff', 'mdi:compare-horizontal', this._t('bu_bp_compare'), { quiet: true, data: { n } })}${this._button('bu_bp_ask', 'mdi:download', this._t('bu_bp_update'), { quiet: true, data: { n } })}`;
        return this._inRow('mdi:floor-plan', `<code>${shEsc(b.path)}</code>`, shEsc(this._t('bu_bp_changed', { added: b.added.length, removed: b.removed.length })), 'info', end) + diff + ask;
      })
      .join('');
  },

  // Each blueprint with a source: its newer version read (not saved), compared on its inputs and its text
  async _buCheckBlueprints() {
    this._bp = { busy: true };
    this._render();
    var found = [];
    var checked = 0;
    for (var domain of ['automation', 'script']) {
      var list = await this._hass.callWS({ type: 'blueprint/list', domain }).catch(() => ({}));
      for (var [path, entry] of Object.entries(list || {})) {
        var meta = entry?.metadata;
        if (!meta?.source_url) continue;
        checked += 1;
        var remote = await this._hass.callWS({ type: 'blueprint/import', url: meta.source_url }).catch(() => null);
        var theirs = remote?.blueprint?.metadata;
        if (!theirs) continue;
        var mine = Object.keys(meta.input || {});
        var next = Object.keys(theirs.input || {});
        var added = next.filter((k) => !mine.includes(k));
        var removed = mine.filter((k) => !next.includes(k));
        if (added.length || removed.length || (theirs.description || '') !== (meta.description || '')) {
          found.push({ domain, path, raw: remote.raw_data, added, removed });
        }
      }
    }
    this._bp = { done: true, found, checked };
    this._render();
  },

  async _buClick(button, action) {
    var n = Number(button.dataset.n);
    if (action === 'bu_bp_check') return this._buCheckBlueprints();
    if (action === 'bu_bp_diff') {
      this._bpOpen = this._bpOpen === n ? null : n;
      return this._render();
    }
    if (action === 'bu_bp_ask' || action === 'bu_bp_cancel') {
      this._bpAsk = action === 'bu_bp_ask' ? n : null;
      this._bpRestore = null;
      return this._render();
    }
    if (action === 'bu_bp_restore_ask') {
      this._bpRestore = button.dataset.key;
      return this._render();
    }
    if (action === 'bu_bp_restore') return this._buRestore(button.dataset.key);
    if (action !== 'bu_bp_save') return false;
    var b = this._bp?.found?.[n];
    if (!b) return this._render();
    this._busy.bu_bp_save = true;
    this._render();
    try {
      await this._hass.callWS({ type: 'system_hub/blueprint_update', domain: b.domain, path: b.path, previewed: b.raw });
      this._bp.found = this._bp.found.filter((x) => x !== b);
      this._bpBackups = undefined;
      this._messages.bu = { tone: 'good', text: this._t('bu_bp_saved', { path: b.path }) };
    } catch (err) {
      // Changed at its source since the check: checked again rather than written
      this._messages.bu = { tone: 'bad', text: err?.code === 'changed' ? this._t('bu_bp_changed_since') : this._t('failed', { error: shErr(err) }) };
    }
    this._bpAsk = null;
    delete this._busy.bu_bp_save;
    return this._render();
  },

  async _buRestore(key) {
    var b = (this._bpBackups || []).find((x) => `${x.domain}/${x.path}` === key);
    if (!b || this._busy.bu_bp_restore) return this._render();
    this._busy.bu_bp_restore = true;
    this._render();
    try {
      await this._hass.callWS({ type: 'system_hub/blueprint_restore', domain: b.domain, path: b.path });
      this._bpBackups = this._bpBackups.filter((x) => x !== b);
      this._messages.bu = { tone: 'good', text: this._t('bu_bp_restored', { path: b.path }) };
    } catch (err) {
      this._messages.bu = { tone: 'bad', text: this._t('failed', { error: shErr(err) }) };
    }
    this._bpRestore = null;
    delete this._busy.bu_bp_restore;
    return this._render();
  },
};

Object.assign(SystemHubPanel.prototype, SH_RETENTION_METHODS);

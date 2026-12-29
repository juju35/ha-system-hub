// Maintenance → Backups (5.8.0): the backups Home Assistant's retention never deletes (all but the automatic ones), why
// each is still there, and their deletion once ticked and confirmed (backup/delete, from every location).
// Replaced: all it holds is in the latest automatic backup, made since. An add-on no longer installed never counts as held
// there: the next automatic backups won't have it, and the retention deletes the last one that does. Add-on uninstalled:
// what is missing there is add-ons no longer installed. Unique content: something else is missing there. Not replaced
// yet: no automatic backup since. Another Home Assistant: made by another instance that shares a location. The last good
// copy can't be ticked, and what no other backup holds is named before anything is deleted.
import { shErr, shEsc } from "./core.js";
import { shBytes } from "./network-graphs.js";
import { SystemHubPanel } from "./panel.js";

export var SH_BX_OLD_DAYS = 30;
export var SH_BX_SHOWN = 10;
export var SH_BX_KINDS = { old: ['bx_old', 'good'], gone: ['bx_gone', 'warn'], uniq: ['bx_uniq', 'bad'], new: ['bx_new', ''], foreign: ['bx_foreign', 'warn'], unknown: ['bk_manual', ''] };

export var SH_BACKUP_CLEANUP_METHODS = {
  // The add-ons installed (the Supervisor's list), read every 5 minutes at most, every minute while it can't be; null then
  async _bxLoad() {
    if (!this._hass?.config?.components?.includes('hassio') || (this._bxAddons && Date.now() - this._bxAddons.at < 300000)) return;
    this._bxAddons = { slugs: this._bxAddons?.slugs || null, at: Date.now() };
    try {
      var answer = await this._hass.callWS({ type: 'supervisor/api', endpoint: '/addons', method: 'get' });
      this._bxAddons.slugs = Array.isArray(answer?.addons) ? answer.addons.map((a) => a.slug) : null;
    } catch (_err) {
      this._bxAddons.slugs = null;
    }
    if (!this._bxAddons.slugs) this._bxAddons.at -= 240000;
    if (this._tab === 'backups') this._idleRender();
  },

  // Whether an add-on of a backup (its key) is known to be uninstalled
  _bxGone(key) {
    var slugs = this._bxAddons?.slugs;
    return Boolean(slugs && key.startsWith('addon:') && !slugs.includes(key.slice(6)));
  },

  // The latest automatic backup, the only one of them the retention keeps for sure
  _bxAuto(backups) {
    return backups.find((b) => b.with_automatic_settings && Object.keys(b.agents || {}).length);
  },

  // What a backup holds, by key: { key: name }; what failed in it is not held
  _bxParts(b) {
    var parts = {};
    var failed = (list) => new Set((list || []).map((x) => x?.slug || x));
    if (b.homeassistant_included) parts.ha = 'Home Assistant';
    // Home Assistant's own database file, unless the history is kept elsewhere: the file is then a leftover
    if (b.database_included && typeof this._state.backups?.database_addon !== 'string') parts.db = this._t('database');
    var noAddon = failed(b.failed_addons);
    for (var a of b.addons || []) if (!noAddon.has(a.slug)) parts[`addon:${a.slug}`] = a.name || a.slug;
    var noFolder = failed(b.failed_folders);
    for (var f of b.folders || []) if (!noFolder.has(f)) parts[`folder:${f}`] = f;
    return parts;
  },

  // The backups with, for each one outside the retention, its kind, what the latest automatic one lacks, and whether it
  // may be deleted
  _bxPlan(bk) {
    var auto = this._bxAuto(bk.backups);
    var held = auto ? this._bxParts(auto) : {};
    var good = this._brPlan(bk).good;
    var items = bk.backups.map((b) => {
      if (b.with_automatic_settings) return { b, auto: true };
      var parts = this._bxParts(b);
      var missing = Object.keys(parts).filter((k) => !(k in held) || this._bxGone(k));
      var kind = this._bkForeign(b) ? 'foreign' : !Object.keys(parts).length ? 'unknown' : !auto || Date.parse(auto.date) < Date.parse(b.date) ? 'new' : !missing.length ? 'old' : missing.every((k) => this._bxGone(k)) ? 'gone' : 'uniq';
      return { b, auto: false, kind, missing: missing.map((k) => parts[k]), locked: b === good };
    });
    return { items, out: items.filter((i) => !i.auto), good };
  },

  // What is ticked: at first, the replaced ones older than 30 days that Home Assistant knows it made (not those of the
  // Supervisor alone, which another machine may have left in a shared location), once the add-ons installed are known (with the
  // Supervisor): before, or without them, nothing says that an add-on is still backed up
  _bxPicked(plan) {
    var before = Date.now() - SH_BX_OLD_DAYS * 86400000;
    if (!this._bxSel && this._hass?.config?.components?.includes('hassio') && !this._bxAddons?.slugs) return [];
    this._bxSel ??= new Set(plan.out.filter((i) => i.kind === 'old' && i.b.with_automatic_settings === false && Date.parse(i.b.date) < before).map((i) => i.b.backup_id));
    return plan.out.filter((i) => !i.locked && this._bxSel.has(i.b.backup_id));
  },

  // What only the ticked backups hold: gone with them. Of the automatic ones, only the latest counts, without the add-ons
  // uninstalled: the retention soon deletes the rest. Those of another Home Assistant replace none of ours
  _bxLost(plan, picked) {
    var auto = this._bxAuto(plan.items.map((i) => i.b));
    var stays = plan.items.filter((i) => (i.auto ? i.b === auto : i.kind !== 'foreign' && !picked.includes(i) && Object.keys(i.b.agents || {}).length));
    var kept = new Set(stays.flatMap((i) => Object.keys(this._bxParts(i.b)).filter((k) => !i.auto || !this._bxGone(k))));
    var lost = {};
    for (var i of picked.filter((x) => x.kind !== 'foreign')) for (var [k, name] of Object.entries(this._bxParts(i.b))) if (!kept.has(k)) lost[k] = name;
    return Object.values(lost);
  },

  // With the Supervisor's list not read: the add-ons of the ticked backups that only the latest automatic one holds too.
  // Uninstalled, they would go with it
  _bxUnsure(plan, picked) {
    if (this._bxAddons?.slugs || !this._hass?.config?.components?.includes('hassio')) return [];
    var stays = plan.out.filter((i) => i.kind !== 'foreign' && !picked.includes(i) && Object.keys(i.b.agents || {}).length);
    var kept = new Set(stays.flatMap((i) => Object.keys(this._bxParts(i.b))));
    var auto = this._bxAuto(plan.items.map((i) => i.b));
    var held = auto ? this._bxParts(auto) : {};
    var mine = Object.assign({}, ...picked.filter((i) => i.kind !== 'foreign').map((i) => this._bxParts(i.b)));
    return Object.keys(mine).filter((k) => k.startsWith('addon:') && k in held && !kept.has(k)).map((k) => mine[k]);
  },

  // The space given back, every location counted
  _bxFreed(picked) {
    return shBytes(picked.flatMap((i) => Object.values(i.b.agents || {})).reduce((sum, a) => sum + (a?.size || 0), 0));
  },

  // The card of the list: filters, a tick box per backup outside the retention, then the deletion
  _bxCard(bk) {
    this._bxLoad();
    var plan = this._bxPlan(bk);
    var n = { all: plan.items.length, auto: plan.items.length - plan.out.length, out: plan.out.length };
    var view = n.out ? this._bxView || 'out' : 'all';
    var picked = this._bxPicked(plan);
    var shown = plan.items.filter((i) => view === 'all' || i.auto === (view === 'auto'));
    var more = view !== 'out' && !this._bxAll && shown.length > SH_BX_SHOWN;
    var where = (b) => Object.keys(b.agents || {}).map((id) => bk.agents.find((a) => a.id === id)?.name || id).join(', ');
    var rows = shown
      .slice(0, more ? SH_BX_SHOWN : undefined)
      .map((i) => {
        var name = i.b.name || i.b.backup_id;
        var why = i.auto ? ['bk_auto', ''] : i.locked ? ['br_good', 'good'] : SH_BX_KINDS[i.kind];
        var hint = this._t(i.auto ? 'bx_managed' : 'br_good');
        var box = i.auto || i.locked
          ? `<ha-icon icon="mdi:lock-outline" role="img" aria-label="${shEsc(hint)}" title="${shEsc(hint)}"></ha-icon>`
          : `<input type="checkbox" data-action="bx_sel" data-id="${shEsc(i.b.backup_id)}"${picked.includes(i) ? ' checked' : ''}${this._busy.bx_delete ? ' disabled' : ''} aria-label="${shEsc(name)}">`;
        var sub = [this._rel(i.b.date), where(i.b), i.kind === 'uniq' || i.kind === 'gone' ? i.missing.join(', ') : ''].filter(Boolean).join(' · ');
        return `<div class="item bxrow">${box}<a class="who bxlink" href="/config/backup/details/${encodeURIComponent(i.b.backup_id)}"><div class="n">${shEsc(name)}</div><div class="s" title="${shEsc(sub)}">${shEsc(sub)}</div></a>${this._inPill(this._t(why[0]), why[1])}<span class="bxsize">${shEsc(this._bkSize(i.b))}</span></div>`;
      })
      .join('');
    var chips = n.out
      ? `<div class="actions lobar">${['all', 'auto', 'out'].map((v) => `<button class="act quiet${v === view ? ' primary' : ''}" data-action="bx_view" data-view="${v}" aria-pressed="${v === view}">${shEsc(this._t(`bx_${v}`, { n: n[v] }))}</button>`).join('')}</div>`
      : '';
    var foot = more ? `<div class="actions lobar"><span class="grow"></span>${this._button('bx_more', 'mdi:chevron-down', this._t('bx_more', { n: shown.length }), { quiet: true })}</div>` : '';
    // The question at the top of the card, in place of the bar; what came of it at the same place
    var ask = n.out && this._bxAsk && picked.length ? this._bxConfirm(plan, picked) : '';
    if (n.out && !ask) foot += this._bxBar(picked);
    var said = !ask && this._messages.bx ? `<div class="actions lobar">${this._message('bx')}</div>` : '';
    return `<ha-card class="list"><div class="lhead"><ha-icon icon="mdi:archive-outline"></ha-icon><span class="lname">${shEsc(this._t('bk_list'))}</span><span class="muted">${n.all}</span></div>${ask}${chips}${said}${
      rows || `<div class="item"><div class="who"><div class="s">${shEsc(this._t('bk_none'))}</div></div></div>`
    }${foot}${n.out ? `<div class="scnote">${shEsc(this._t('bx_note'))}</div>` : ''}</ha-card>`;
  },

  _bxBar(picked) {
    return `<div class="actions bxbar"><span>${shEsc(this._t('bx_selected', { n: picked.length, size: this._bxFreed(picked) }))}</span><span class="grow"></span>
      ${this._button('bx_ask', 'mdi:delete-outline', this._t('bx_delete'), { danger: true, disabled: !picked.length || this._bxWorking() })}</div>`;
  },

  _bxConfirm(plan, picked) {
    var lost = this._bxLost(plan, picked);
    var foreign = picked.filter((i) => i.kind === 'foreign').map((i) => i.b.name || i.b.backup_id);
    var warn = (key, names) => (names.length ? `<span class="bxlost"><ha-icon icon="mdi:alert-outline"></ha-icon>${shEsc(this._t(key, { names: names.join(', ') }))}</span>` : '');
    return `<div class="bxask" role="alertdialog" aria-label="${shEsc(this._t('bx_title', { n: picked.length }))}">
      <b>${shEsc(this._t('bx_title', { n: picked.length }))}</b>
      <span>${shEsc(picked.map((i) => i.b.name || i.b.backup_id).join(', '))}</span>
      <span>${shEsc(this._t('bx_confirm', { size: this._bxFreed(picked) }))}</span>
      ${warn('bx_lost', lost)}${warn('bx_unsure', this._bxUnsure(plan, picked))}${warn('bx_foreign_warn', foreign)}
      ${plan.good ? `<span class="muted">${shEsc(this._t('bx_kept', { when: this._rel(plan.good.date) }))}</span>` : ''}
      <div class="actions">${this._message('bx')}<span class="grow"></span>${this._button('bx_cancel', 'mdi:close', this._t('cancel'), { quiet: true, disabled: this._busy.bx_delete })}${this._button('bx_delete', 'mdi:delete-outline', this._t('bx_final'), { danger: true })}</div></div>`;
  },

  // Nothing is deleted while the backup manager works
  _bxWorking() {
    return Boolean(this._bk?.info?.state && this._bk.info.state !== 'idle');
  },

  _bxClick(button, action) {
    if (action === 'bx_delete') return this._bxDelete();
    delete this._messages.bx;
    if (action === 'bx_view') this._bxView = button.dataset.view;
    else if (action === 'bx_more') this._bxAll = true;
    else if (action === 'bx_sel') {
      this._bxSel ??= new Set();
      if (!this._bxSel.delete(button.dataset.id)) this._bxSel.add(button.dataset.id);
      this._bxAsk = false;
    } else if (action === 'bx_ask' || action === 'bx_cancel') this._bxAsk = action === 'bx_ask';
    else return false;
    this._render();
    // Asked from the bottom of the list: the question brought into view, on its safe answer
    if (action === 'bx_ask') {
      this._onceDrawn(() => {
        var box = this.shadowRoot?.querySelector('.bxask');
        box?.scrollIntoView({ block: 'center' });
        box?.querySelector('[data-action="bx_cancel"]')?.focus({ preventScroll: true });
      });
    }
    return undefined;
  },

  // What was confirmed, and nothing else: the backups are read again first, and asked again if the answer would change
  async _bxDelete() {
    if (this._busy.bx_delete) return;
    var confirmed = () => {
      var plan = this._bxPlan(this._bkSummary());
      var picked = this._bxPicked(plan);
      return { picked, key: JSON.stringify([picked.map((i) => i.b.backup_id).sort(), this._bxLost(plan, picked).sort(), this._bxUnsure(plan, picked).sort()]) };
    };
    var asked = confirmed();
    this._busy.bx_delete = true;
    delete this._messages.bx;
    this._render();
    await this._bkLoad(true);
    var now = this._bk?.error ? null : confirmed();
    if (!now || now.key !== asked.key || this._bxWorking()) {
      this._messages.bx = { tone: 'bad', text: now ? this._t(this._bxWorking() ? 'backing_up' : 'bx_changed') : this._t('failed', { error: this._bk.error }) };
      delete this._busy.bx_delete;
      return this._render();
    }
    var done = 0;
    var errors = [];
    for (var { b } of now.picked) {
      try {
        var answer = await this._hass.callWS({ type: 'backup/delete', backup_id: b.backup_id });
        var failed = Object.entries(answer?.agent_errors || {});
        if (failed.length) errors.push(`${b.name || b.backup_id}: ${failed.map(([id, e]) => `${id} ${e}`).join(', ')}`);
        else {
          done += 1;
          this._bxSel?.delete(b.backup_id);
        }
      } catch (err) {
        errors.push(`${b.name || b.backup_id}: ${shErr(err)}`);
      }
    }
    var said = [done || !errors.length ? this._t('bx_done', { n: done }) : '', errors.length ? this._t('failed', { error: errors.join(' · ') }) : ''];
    this._messages.bx = { tone: errors.length ? 'bad' : 'good', text: said.filter(Boolean).join(' · ') };
    this._bxAsk = false;
    delete this._busy.bx_delete;
    await this._bkLoad(true);
    return this._render();
  },
};

Object.assign(SystemHubPanel.prototype, SH_BACKUP_CLEANUP_METHODS);

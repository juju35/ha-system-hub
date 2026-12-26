// Cleanup → Broken references → Fix (4.19.0): a gone entity or action replaced, or removed, in a dialog that shows
// where it is, the change as a diff and what is done before and after (a copy kept, the value read again before
// writing, the item reloaded and scanned again). Optionally in the other places using it too. Undo afterwards.
// system_hub/repair_preview writes nothing; system_hub/repair_apply writes; system_hub/repair_undo takes it back.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

// The reference types a repair rewrites (an entity, an action written out)
var SH_FX_TYPES = ['entity', 'action', 'notify'];

export var SH_REPAIR_METHODS = {
  // Whether a broken reference gets a Fix button: an item Home Assistant's editors write, an entity or an action
  _fxCan(item, ref) {
    return Boolean(item.fixable) && SH_FX_TYPES.includes(ref.type);
  },

  _fxButton(item, ref) {
    if (!this._fxCan(item, ref)) return '';
    return this._button('fx_open', 'mdi:auto-fix', this._t('fx_fix'), { quiet: true, data: { kind: item.kind, item: item.id, type: ref.type, old: ref.id, suggestion: ref.suggestion || '' } });
  },

  // What can take its place: the entities of the same domain (the suggestion first), or the actions of the domain
  _fxChoices(fx) {
    var domain = fx.old.split('.')[0];
    if (fx.type === 'entity') {
      var states = this._hass?.states || {};
      var ids = Object.keys(states).filter((id) => id.startsWith(`${domain}.`) && id !== fx.old);
      var name = (id) => states[id]?.attributes?.friendly_name || id;
      ids.sort((a, b) => name(a).localeCompare(name(b)));
      return ids.map((id) => [id, `${name(id)} · ${id}`]);
    }
    var services = Object.keys(this._hass?.services?.[domain] || {}).sort();
    return services.map((s) => [`${domain}.${s}`, `${domain}.${s}`]);
  },

  _fxOpen(data) {
    var fx = { kind: data.kind, item: data.item, type: data.type, old: data.old, mode: 'replace', everywhere: false };
    var choices = this._fxChoices(fx);
    fx.new = data.suggestion && choices.some(([id]) => id === data.suggestion) ? data.suggestion : choices[0]?.[0] || '';
    this._fx = fx;
    this._draft.fx_new = fx.new;
    this._fxPreview();
  },

  async _fxPreview() {
    var fx = this._fx;
    if (!fx) return;
    fx.new = this._draft.fx_new || fx.new;
    var replacement = fx.mode === 'remove' ? null : fx.new;
    if (fx.mode === 'replace' && !replacement) {
      fx.preview = null;
      return this._render();
    }
    var ask = (fx.asked = (fx.asked || 0) + 1);
    fx.loading = true;
    fx.error = null;
    this._render();
    try {
      var preview = await this._hass.callWS({ type: 'system_hub/repair_preview', kind: fx.kind, item: fx.item, ref_type: fx.type, old: fx.old, new: replacement, everywhere: fx.everywhere });
      if (this._fx !== fx || fx.asked !== ask) return;
      fx.preview = preview;
    } catch (err) {
      if (this._fx !== fx || fx.asked !== ask) return;
      fx.preview = null;
      fx.error = this._fxWhy(err?.code) || this._t('failed', { error: shErr(err) });
    }
    fx.loading = false;
    this._render();
  },

  _fxWhy(code) {
    if (code === 'reload_failed') code = 'write_failed';
    var known = ['not_in_file', 'yaml_dashboard', 'unreadable', 'not_supported', 'not_found', 'not_removable', 'bad_replacement', 'write_failed', 'unknown_repair'];
    return known.includes(code) ? this._t(`fx_why_${code}`) : '';
  },

  _fxDiff(lines) {
    return `<div class="fxdiff">${lines
      .map(([sign, text]) => (sign === '…' ? '<div class="fxgap">…</div>' : `<div class="${sign === '-' ? 'fxdel' : sign === '+' ? 'fxadd' : ''}">${shEsc(sign === ' ' ? ' ' : sign)} ${shEsc(text)}</div>`))
      .join('')}</div>`;
  },

  // The dialog, over the Broken references list
  _fxDialog() {
    var fx = this._fx;
    if (!fx) return '';
    var p = fx.preview;
    var first = p?.targets.find((t) => t.id === fx.item) || p?.targets[0];
    var blockedHere = p?.blocked.find((b) => b.id === fx.item);
    var close = `<button class="hsx" data-action="fx_close" aria-label="${shEsc(this._t('cancel'))}"><ha-icon icon="mdi:close"></ha-icon></button>`;
    var name = first?.name || blockedHere?.name || fx.item;
    var where = first?.paths?.length ? ` · <code>${shEsc(first.paths.join(', '))}</code>` : '';
    var head = `<div class="hsdhead"><span class="hsdot fxdot"><ha-icon icon="mdi:auto-fix"></ha-icon></span><div class="who grow"><div class="n" id="fx-title">${shEsc(this._t('fx_title', { id: fx.old }))}</div><div class="s">${shEsc(`${name} · ${this._t(`rf_kind1_${fx.kind}`)}`)}${where}</div></div>${close}</div>`;
    var choices = this._fxChoices(fx);
    var options = choices.map(([id, label]) => `<option value="${shEsc(id)}"${id === fx.new ? ' selected' : ''}>${shEsc(label)}</option>`).join('');
    var mode = (m, label) => `<button class="btab${fx.mode === m ? ' on' : ''}" data-action="fx_mode" data-mode="${m}" aria-pressed="${fx.mode === m}">${shEsc(label)}</button>`;
    var modes = `<div class="btabs" role="group">${mode('replace', this._t('fx_replace'))}${mode('remove', this._t('fx_remove'))}</div>`;
    var pick = fx.mode === 'replace'
      ? choices.length
        ? `<label class="fxpick">${shEsc(this._t('fx_with'))}<select class="hsput" data-draft="fx_new">${options}</select></label>`
        : `<div class="scnote">${shEsc(this._t('fx_no_choice'))}</div>`
      : '';
    var others = p?.others || 0;
    var all = others
      ? `<button class="hschipf${fx.everywhere ? ' on' : ''}" data-action="fx_all" role="checkbox" aria-checked="${fx.everywhere}"><ha-icon icon="${fx.everywhere ? 'mdi:checkbox-marked' : 'mdi:checkbox-blank-outline'}"></ha-icon> ${shEsc(this._t(others === 1 ? 'fx_everywhere_one' : 'fx_everywhere', { n: others }))}</button>`
      : '';
    var body;
    if (fx.error) body = `<div class="msg bad" role="alert">${shEsc(fx.error)}</div>`;
    else if (!p) body = fx.loading ? this._spinner(this._t('loading')) : '';
    else {
      var diffs = p.targets.map((t) => `${p.targets.length > 1 ? `<div class="hstitle">${shEsc(t.name)} · ${shEsc(this._t(`rf_kind1_${t.kind}`))}</div>` : ''}${this._fxDiff(t.diff)}`).join('');
      var blocked = p.blocked.map((b) => this._inRow('mdi:pencil-off-outline', shEsc(b.name), shEsc(this._fxWhy(b.reason) || b.reason), 'warn')).join('');
      var checks = p.targets.length
        ? `<div class="hstitle">${shEsc(this._t('fx_before_after'))}</div><ul class="fxchecks"><li>${shEsc(this._t('fx_check_backup'))}</li><li>${shEsc(this._t('fx_check_reread'))}</li><li>${shEsc(this._t('fx_check_reload'))}</li></ul>`
        : '';
      body = `${diffs}${blocked}${checks}`;
    }
    var can = Boolean(p?.targets.length) && !fx.loading && !fx.error;
    var n = p?.targets.length || 0;
    var label = `${this._t(fx.mode === 'remove' ? 'fx_go_remove' : 'fx_go_replace')}${n > 1 ? ` · ${n}` : ''}`;
    var editLink = this._in?.rf?.data?.items?.find((i) => i.id === fx.item)?.edit;
    var foot = `<div class="actions hsdfoot">${this._inLink(editLink, 'mdi:pencil-outline', this._t('fx_open_editor'))}<span class="grow"></span>${this._button('fx_close', 'mdi:close', this._t('cancel'), { quiet: true })}${this._button('fx_apply', fx.mode === 'remove' ? 'mdi:link-variant-remove' : 'mdi:swap-horizontal', label, { primary: true, disabled: !can, busy: this._busy.fx_apply })}</div>`;
    return `<div class="ha-backdrop" data-action="fx_close"></div><div class="hsdlg fxdlg" role="dialog" aria-modal="true" aria-labelledby="fx-title">${head}
      <div class="hsdbody" data-scroll="${shEsc(`fix:${fx.item}:${fx.mode}`)}"><div class="actions fxtop">${modes}${pick}</div>${all}${body}</div>${foot}</div>`;
  },

  async _fxApply() {
    var fx = this._fx;
    var p = fx?.preview;
    if (!p?.targets.length) return;
    this._busy.fx_apply = true;
    this._render();
    try {
      var result = await this._hass.callWS({
        type: 'system_hub/repair_apply',
        ref_type: fx.type,
        old: fx.old,
        new: fx.mode === 'remove' ? null : fx.new,
        targets: p.targets.map((t) => ({ kind: t.kind, id: t.id, hash: t.hash })),
      });
      var parts = [];
      if (result.done.length) parts.push(this._t('fx_done', { names: result.done.map((r) => r.name).join(', ') }));
      if (result.changed.length) parts.push(this._t('fx_changed', { names: result.changed.map((r) => r.name).join(', ') }));
      if (result.failed.length) parts.push(result.failed.map((r) => `${r.name}: ${this._fxWhy(r.reason) || r.reason}`).join(' · '));
      this._fxDone = { tone: result.failed.length || result.changed.length ? 'warn' : 'good', text: parts.join(' · '), repair: result.repair };
      this._fx = null;
      await this._inLoad('rf', { type: 'system_hub/references' }, 0, true, 'orphans');
      await this._load();
    } catch (err) {
      fx.error = this._fxWhy(err?.code) || this._t('failed', { error: shErr(err) });
    }
    delete this._busy.fx_apply;
    this._render();
  },

  async _fxUndo(repair) {
    this._busy.fx_undo = true;
    this._render();
    try {
      var result = await this._hass.callWS({ type: 'system_hub/repair_undo', repair });
      this._fxDone = result.changed.length
        ? { tone: 'warn', text: this._t('fx_undo_changed', { names: result.changed.map((r) => r.name).join(', ') }) }
        : { tone: 'good', text: this._t('fx_undone') };
      await this._inLoad('rf', { type: 'system_hub/references' }, 0, true, 'orphans');
      await this._load();
    } catch (err) {
      this._fxDone = { tone: 'bad', text: this._fxWhy(err?.code) || this._t('failed', { error: shErr(err) }) };
    }
    delete this._busy.fx_undo;
    this._render();
  },

  // The band after a repair, with Undo while it can be taken back
  _fxBand() {
    var done = this._fxDone;
    if (!done) return '';
    var undo = done.repair ? this._button('fx_undo', 'mdi:undo', this._t('fx_undo'), { quiet: true, data: { repair: done.repair }, busy: this._busy.fx_undo }) : '';
    return `<div class="fxband ${done.tone}" role="status"><ha-icon icon="${done.tone === 'good' ? 'mdi:check-circle-outline' : 'mdi:alert-outline'}"></ha-icon><span class="grow">${shEsc(done.text)}</span>${undo}${this._button('fx_band_close', 'mdi:close', this._t('hs_close'), { quiet: true })}</div>`;
  },

  _fxClick(button, action) {
    var data = button.dataset;
    if (action === 'fx_open') return this._fxOpen(data);
    if (action === 'fx_close') {
      this._fx = null;
      return this._render();
    }
    if (action === 'fx_mode' && this._fx) {
      this._fx.mode = data.mode;
      return this._fxPreview();
    }
    if (action === 'fx_all' && this._fx) {
      this._fx.everywhere = !this._fx.everywhere;
      return this._fxPreview();
    }
    if (action === 'fx_apply') return this._fxApply();
    if (action === 'fx_undo') return this._fxUndo(data.repair);
    if (action === 'fx_band_close') {
      this._fxDone = null;
      return this._render();
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_REPAIR_METHODS);

SystemHubPanel.STYLE += `
    .fxdlg { width:min(720px, calc(100vw - 32px)); }
    .fxdot { background:rgba(var(--rgb-info-color, 3,155,229), .14); color:var(--info-color, var(--primary-color)); }
    .fxtop { flex-wrap:wrap; align-items:flex-end; margin:4px 0 10px; }
    .fxpick { display:flex; flex-direction:column; gap:4px; font-size:12px; color:var(--secondary-text-color); flex:1 1 260px; min-width:0; }
    .fxpick select { width:100%; max-width:none; }
    .fxdiff { font-family:var(--code-font-family, ui-monospace, monospace); font-size:12.5px; line-height:1.6; background:var(--secondary-background-color);
              border:1px solid var(--divider-color); border-radius:10px; padding:8px 0; margin:8px 0; overflow-x:auto; }
    .fxdiff > div { padding:0 12px; white-space:pre; color:var(--secondary-text-color); }
    .fxdiff .fxdel { background:rgba(var(--rgb-error-color, 219,68,55), .14); color:var(--error-color); }
    .fxdiff .fxadd { background:rgba(var(--rgb-success-color, 76,175,80), .16); color:var(--success-color, #2e7d32); }
    .fxdiff .fxgap { text-align:center; }
    .fxchecks { margin:4px 0 8px; padding-left:20px; font-size:13px; line-height:1.6; }
    .fxdlg .hschipf { display:inline-flex; align-items:center; gap:6px; margin:2px 0 6px; }
    .fxdlg .hschipf ha-icon { --mdc-icon-size:18px; }
    .fxband { display:flex; align-items:center; gap:10px; flex-wrap:wrap; padding:8px 12px; border-radius:12px; margin:0 0 12px; font-size:14px;
              background:rgba(var(--rgb-success-color, 76,175,80), .14); }
    .fxband.warn { background:rgba(var(--rgb-warning-color, 255,152,0), .14); }
    .fxband.bad { background:rgba(var(--rgb-error-color, 219,68,55), .14); }
    .fxband > ha-icon { flex:none; }
`;

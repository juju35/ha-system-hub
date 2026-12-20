// The YAML tab (4.34.0): all of System Hub's options as one YAML document, its secrets hidden. Check reads it
// without saving (what is wrong, path by path, or what it changes); Apply saves it and System Hub reloads, as with the
// other settings. Export downloads it as system_hub.yaml, Import puts a file in the editor to check before applying.
// system_hub/options_yaml reads it, system_hub/options_yaml_apply checks it (dry_run) or applies it.
import { SH_DOMAIN, shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_YAML_ERRORS = ['syntax', 'not_a_map', 'unknown_key', 'bad_type', 'bad_key', 'bad_value', 'unknown_value', 'git_sync_needs_repository', 'too_large', 'file'];

export var SH_YAML_METHODS = {
  // The document saved, read once (Revert reads it again); the text being edited in _draft.yaml_text
  async _ymLoad(force) {
    // An error stays shown until Revert (force): read again at every render, it would ask without end
    if (!this._hass?.callWS || (!force && (this._ym?.saved != null || this._ym?.error)) || this._ym?.busy) return;
    this._ym = { ...(this._ym || {}), busy: true };
    try {
      var answer = await this._hass.callWS({ type: 'system_hub/options_yaml' });
      // Read again after an apply: the text being edited follows it only when it is the one applied
      if (this._draft.yaml_text == null || this._draft.yaml_text === this._ym.saved) this._draft.yaml_text = answer.yaml;
      this._ym = { saved: answer.yaml, hidden: answer.hidden, file: answer.file || null, check: null, error: null };
    } catch (err) {
      this._ym = { saved: null, error: shErr(err) };
    }
    if (this._tab === 'yaml') this._render();
  },

  // Checked (dry run) or applied: the answer kept to show what is wrong or what changes
  async _ymSend(apply) {
    var key = apply ? 'ym_apply' : 'ym_check';
    this._busy[key] = true;
    this._render();
    try {
      var answer = await this._hass.callWS({ type: 'system_hub/options_yaml_apply', yaml: this._draft.yaml_text ?? '', dry_run: !apply });
      this._ym.check = { ...answer, text: this._draft.yaml_text };
      this._ym.error = null;
      this._ym.ask = false;
      if (answer.applied) {
        this._messages.ym = { tone: 'good', text: this._t('ym_applied', { n: answer.changes.length }) };
        // Read again as saved, once System Hub has reloaded
        this._ym.saved = this._draft.yaml_text;
        setTimeout(() => this._ymLoad(true), 3000);
      }
    } catch (err) {
      this._ym.error = shErr(err);
    } finally {
      delete this._busy[key];
      this._render();
    }
  },

  _ymDownload() {
    var url = URL.createObjectURL(new Blob([this._draft.yaml_text ?? ''], { type: 'text/yaml;charset=utf-8' }));
    var a = document.createElement('a');
    a.href = url;
    a.download = 'system_hub.yaml';
    (this.shadowRoot || document.body).appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  },

  async _ymImport() {
    var input = document.createElement('input');
    input.type = 'file';
    input.accept = '.yaml,.yml,text/yaml,text/plain';
    input.style.display = 'none';
    document.body.appendChild(input);
    var file = await new Promise((resolve) => {
      input.onchange = () => {
        resolve(input.files?.[0] || null);
        input.remove();
      };
      input.click();
    });
    if (!file) return;
    this._draft.yaml_text = await file.text();
    this._ym.check = null;
    this._render();
    this._ymSend(false);
  },

  // The YAML tab's pill: as saved, edited (how many lines), checked valid or not
  _ymPill() {
    var ym = this._ym;
    if (!ym || ym.saved == null) return '';
    var text = this._draft.yaml_text ?? ym.saved;
    var check = ym.check && ym.check.text === text ? ym.check : null;
    if (check && !check.valid) return this._t('ym_invalid');
    var n = this._ymLines(ym.saved, text);
    return n ? this._t('ym_pill_edited', { n }) : this._t('ym_saved');
  },

  _ymLines(a, b) {
    var x = a.split('\n');
    var y = b.split('\n');
    var n = 0;
    for (var i = 0; i < Math.max(x.length, y.length); i++) if (x[i] !== y[i]) n += 1;
    return n;
  },

  _ymError(e) {
    var what = SH_YAML_ERRORS.includes(e.code) ? this._t(`ym_err_${e.code}`, { detail: e.detail }) : e.code;
    return this._scRow('mdi:alert-circle-outline', e.path ? `<code>${shEsc(e.path)}</code>` : shEsc(this._t('ym_document')), shEsc(what), 'bad');
  },

  _ymSource(file) {
    var rows = this._scRow('mdi:folder-cog-outline', `<code>${shEsc(file.name)}</code>`, shEsc(this._t('ym_source_file')), file.invalid ? 'bad' : 'good');
    if (file.invalid) rows += this._scRow('mdi:alert-circle-outline', '', shEsc(this._t('ym_source_invalid', { error: file.invalid })), 'bad');
    if (file.included?.length) rows += this._scRow('mdi:file-link-outline', '', shEsc(this._t('ym_source_includes', { files: file.included.join(', ') })));
    return this._scList('mdi:sync', this._t('ym_source'), '', rows, shEsc(this._t('ym_source_note', { name: file.name })));
  },

  _ymValue(v) {
    if (v === undefined) return '—';
    return typeof v === 'string' ? v : JSON.stringify(v);
  },

  _ymView() {
    this._ymLoad();
    var ym = this._ym;
    if (!ym || (ym.saved == null && !ym.error)) return `<ha-card class="note">${this._spinner(this._t('loading'))}</ha-card>`;
    if (ym.saved == null) return `<ha-card class="note error" role="alert">${shEsc(this._t('failed', { error: ym.error }))}<div class="actions">${this._button('ym_reload', 'mdi:refresh', this._t('refresh'), { quiet: true, busy: ym.busy })}</div></ha-card>`;
    var text = this._draft.yaml_text ?? ym.saved;
    var edited = text !== ym.saved;
    // The last check holds for the text it read; edited since, it is to do again
    var check = ym.check && ym.check.text === text ? ym.check : null;
    var changedLines = edited ? this._ymLines(ym.saved, text) : 0;
    var state = !check ? ['mdi:help-circle-outline', this._t(edited ? 'ym_to_check' : 'ym_saved'), edited ? '' : 'good'] : check.valid ? ['mdi:check-circle-outline', this._t('ym_valid'), 'good'] : ['mdi:alert-circle-outline', this._t('ym_invalid'), 'bad'];
    var tiles = `<div class="tiles">${this._tile(state[0], shEsc(state[1]), this._t(check ? 'ym_checked' : 'ym_not_checked'), state[2])}${this._tile('mdi:file-document-edit-outline', `<b>${changedLines}</b>`, this._t('ym_lines_changed'), changedLines ? 'warn' : '')}</div>`;
    var canApply = Boolean(check?.valid && check.changes.length);
    var confirm = ym.ask
      ? `<div class="confirm" role="alertdialog"><span class="grow">${shEsc(this._t('ym_confirm', { n: check?.changes.length || 0 }))}</span>
        ${this._button('ym_apply', 'mdi:content-save-outline', this._t('ym_apply'), { primary: true })}${this._button('ym_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`
      : '';
    var actions = `<div class="actions">${this._message('ym')}${ym.error ? `<span class="msg bad">${shEsc(this._t('failed', { error: ym.error }))}</span>` : ''}<span class="grow"></span>
      ${this._button('ym_revert', 'mdi:undo', this._t('discard'), { quiet: true, disabled: !edited })}
      ${this._button('ym_check', 'mdi:check-decagram-outline', this._t('ym_check'), { quiet: true })}
      ${this._button('ym_ask', 'mdi:content-save-outline', this._t('ym_apply'), { primary: true, disabled: !canApply })}</div>${confirm}`;
    // system_hub.yaml in the configuration folder (4.37.0): the editor shows that file, comments and !secret kept
    var title = ym.file ? ym.file.name : this._t('ym_title');
    var editor = `<ha-card class="list ymcard"><div class="lhead"><span class="lname">${shEsc(title)}</span><span class="grow"></span><span class="muted">${shEsc(this._t('ym_hint'))}</span></div>
      <textarea class="ymtext" data-draft="yaml_text" spellcheck="false" autocapitalize="off" autocomplete="off" aria-label="${shEsc(this._t('ym_title'))}">${shEsc(text)}</textarea>
      <div class="scnote">${shEsc(ym.file ? this._t('ym_file_secrets') : this._t('ym_secrets', { hidden: ym.hidden || '<hidden>' }))}</div></ha-card>`;
    var before = check
      ? check.valid
        ? check.changes.length
          ? check.changes.map((c) => this._scRow('mdi:pencil-outline', `<code>${shEsc(c.path)}</code>`, `${shEsc(this._ymValue(c.old))} → <b>${shEsc(this._ymValue(c.new))}</b>`, 'warn')).join('') + `<div class="scnote">${shEsc(this._t('ym_reload'))}</div>`
          : this._scRow('mdi:check-circle-outline', '', shEsc(this._t('ym_no_change')))
        : check.errors.map((e) => this._ymError(e)).join('')
      : this._scRow('mdi:information-outline', '', shEsc(this._t('ym_check_first')));
    var side = `${this._scList('mdi:clipboard-check-outline', this._t('ym_before'), check ? String(check.valid ? check.changes.length : check.errors.length) : '', before)}
      ${ym.file ? this._ymSource(ym.file) : ''}
      ${this._scList('mdi:file-outline', this._t('ym_file'), '', `<div class="actions">${this._button('ym_export', 'mdi:download', this._t('ym_export'), { quiet: true })}${this._button('ym_import', 'mdi:upload', this._t('ym_import'), { quiet: true })}</div>`, shEsc(this._t('ym_file_note')))}`;
    return `${tiles}${actions}${this._split(editor, side)}`;
  },

  // A module's settings in the column beside its tab (4.36.0), as the mockup: what is set now, read only, each under
  // the name its settings form gives it; Edit opens that form, YAML the YAML tab. Read from system_hub/options_yaml
  // (secrets hidden), again every minute
  _msCard(module) {
    this._inLoad('ms_opts', { type: 'system_hub/options_yaml' }, 60000, false, null);
    var opts = this._in?.ms_opts?.data?.options;
    if (!opts) return '';
    var mine = opts[module] && typeof opts[module] === 'object' && !Array.isArray(opts[module]) ? opts[module] : {};
    var label = (k) => this._l(`component.${SH_DOMAIN}.options.step.${module}.data.${k}`);
    var value = (v) => {
      if (v === null || v === undefined || v === '' || (Array.isArray(v) && !v.length)) return '—';
      if (typeof v === 'boolean') return v ? '✓' : '✗';
      if (Array.isArray(v)) return v.length > 2 ? this._t('ms_n_items', { n: v.length }) : v.map((x) => (typeof x === 'object' ? '…' : String(x))).join(', ');
      if (typeof v === 'object') return this._t('ms_n_items', { n: Object.keys(v).length });
      return String(v);
    };
    // The settings its form names, in their saved order; the others (kept by the module itself) are left out
    var rows = Object.keys(mine)
      .filter((k) => label(k))
      .slice(0, 6)
      .map((k) => `<div class="msrow"><span class="muted">${shEsc(label(k))}</span><b>${shEsc(value(mine[k]))}</b></div>`)
      .join('');
    if (!rows) return '';
    return `<ha-card class="list mscard"><div class="lhead"><span class="lname">${shEsc(this._t('ms_title'))}</span></div>${rows}
      <div class="actions">${this._button('ms_edit', 'mdi:cog-outline', this._t('ms_edit'), { primary: true, data: { module } })}${this._button('go_yaml', 'mdi:code-braces', 'YAML', { quiet: true })}</div></ha-card>`;
  },

  _ymClick(action) {
    if (action === 'ym_check') return this._ymSend(false);
    if (action === 'ym_ask') {
      this._ym.ask = true;
      return this._render();
    }
    if (action === 'ym_cancel') {
      this._ym.ask = false;
      return this._render();
    }
    if (action === 'ym_apply') return this._ymSend(true);
    if (action === 'ym_revert') {
      this._draft.yaml_text = this._ym.saved;
      this._ym.check = null;
      return this._render();
    }
    if (action === 'ym_reload') return this._ymLoad(true);
    if (action === 'ym_export') return this._ymDownload();
    if (action === 'ym_import') return this._ymImport();
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_YAML_METHODS);

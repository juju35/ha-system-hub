// The YAML tab (4.34.0, laid out as House Rules' in 5.0.0): all of System Hub's options as one YAML document, its secrets hidden. Check reads it
// without saving (what is wrong, path by path, or what it changes); Apply saves it and System Hub reloads, as with the
// other settings. Export downloads it as system_hub.yaml, Import puts a file in the editor to check before applying.
// system_hub/options_yaml reads it, system_hub/options_yaml_apply checks it (dry_run) or applies it.
import { SH_DOMAIN, shCopyText, shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_YAML_ERRORS = ['syntax', 'not_a_map', 'unknown_key', 'bad_type', 'bad_key', 'bad_value', 'unknown_value', 'git_sync_needs_repository', 'too_large', 'file'];

// The plan of a YAML document: each top-level key, its line, and how many items it holds when it is a list
export function shYamlPlan(text) {
  var lines = String(text || '').split('\n');
  var plan = [];
  lines.forEach((line, i) => {
    var m = /^([A-Za-z_][\w-]*):(.*)$/.exec(line);
    if (!m) return;
    var item = { key: m[1], line: i, count: null };
    var inline = m[2].replace(/\s+#.*$/, '').trim();
    if (inline.startsWith('[') && inline.endsWith(']')) item.count = inline.slice(1, -1).trim() ? inline.slice(1, -1).split(',').length : 0;
    else if (!inline) {
      // A list under the key: its items at the indentation of the first one
      var j = i + 1;
      while (j < lines.length && /^\s*(#.*)?$/.test(lines[j])) j += 1;
      var first = /^(\s*)- /.exec(lines[j] || '');
      if (first && (lines[j].match(/^\s*/)[0].length < 3)) {
        var lead = first[1];
        item.count = 0;
        for (; j < lines.length && !/^[A-Za-z_][\w-]*:/.test(lines[j]); j++) if (lines[j].startsWith(`${lead}- `)) item.count += 1;
      }
    }
    plan.push(item);
  });
  return plan;
}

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

  // Settings → Modules, first (as House Rules): where the settings live — system_hub.yaml (modified when, Reload) or
  // Home Assistant's own storage — what the file includes and why it is not read, if so
  _ymSourceCard() {
    this._ymLoad();
    var ym = this._ym;
    if (!ym || ym.saved == null) return '';
    var file = ym.file;
    var when = file?.mtime ? this._t('ym_modified', { time: new Date(file.mtime * 1000).toLocaleTimeString(this._hass?.language, { hour: '2-digit', minute: '2-digit' }) }) : '';
    var bar = file
      ? `<div class="srcbar"><span class="pill srcpill">YAML</span><code class="grow">/config/${shEsc(file.name)}</code>${when ? `<span class="srcsub">${shEsc(when)}</span>` : ''}${this._button('ym_reload', 'mdi:refresh', this._t('ym_reload_file'), { quiet: true, busy: ym.busy })}</div>`
      : `<div class="srcbar"><span class="pill srcpill grey">${shEsc(this._t('ym_storage'))}</span><span class="grow srcsub">${shEsc(this._t('ym_storage_help'))}</span>${this._button('go_yaml', 'mdi:code-braces', 'YAML', { quiet: true })}</div>`;
    var notes = file?.invalid ? `<div class="srcnote bad">${shEsc(this._t('ym_source_invalid', { error: file.invalid }))}</div>` : '';
    if (file?.included?.length) notes += `<div class="srcnote">${shEsc(this._t('ym_source_includes', { files: file.included.join(', ') }))}</div>`;
    return `<section class="cfgcard srccard"><div class="cfgsec cfggroup"><ha-icon icon="mdi:file-code-outline"></ha-icon><span class="grow">${shEsc(this._t('ym_source'))}</span></div>
      ${bar}${notes}<div class="srcsub">${shEsc(file ? this._t('ym_source_note', { name: file.name }) : this._t('ym_secrets', { hidden: ym.hidden || '<hidden>' }))}</div></section>`;
  },

  _ymValue(v) {
    if (v === undefined) return '—';
    return typeof v === 'string' ? v : JSON.stringify(v);
  },

  // As House Rules (5.0.0): one line — where the document comes from, Copy, Export, Import — the editor with, beside it,
  // its plan and what the last check found (Before applying); the band on top keeps the state, the lines changed,
  // Discard, Check and Apply (asked first)
  _ymView() {
    this._ymLoad();
    var ym = this._ym;
    if (!ym || (ym.saved == null && !ym.error)) return `<ha-card class="note">${this._spinner(this._t('loading'))}</ha-card>`;
    if (ym.saved == null) return `<ha-card class="note error" role="alert">${shEsc(this._t('failed', { error: ym.error }))}<div class="actions">${this._button('ym_reload', 'mdi:refresh', this._t('refresh'), { quiet: true, busy: ym.busy })}</div></ha-card>`;
    var text = this._draft.yaml_text ?? ym.saved;
    var edited = text !== ym.saved;
    // The last check holds for the text it read; edited since, it is to do again
    var check = ym.check && ym.check.text === text ? ym.check : null;
    var file = ym.file;
    var help = file ? this._t('ym_whole_file', { name: `/config/${file.name}` }) : this._t('ym_whole_storage');
    var head = `<div class="ymhead"><span class="pill srcpill${file ? '' : ' grey'}">${shEsc(file ? 'YAML' : this._t('ym_storage'))}</span><span class="grow srcsub">${shEsc(help)} ${shEsc(file ? this._t('ym_file_secrets') : this._t('ym_secrets', { hidden: ym.hidden || '<hidden>' }))}</span>
      ${this._message('ym')}${this._button('ym_copy', 'mdi:content-copy', this._t('ym_copy'), { quiet: true })}${this._button('ym_export', 'mdi:download', this._t('ym_export'), { quiet: true })}${this._button('ym_import', 'mdi:upload', this._t('ym_import'), { quiet: true })}</div>`;
    var notes = file?.invalid ? `<div class="srcnote bad" role="alert">${shEsc(this._t('ym_source_invalid', { error: file.invalid }))}</div>` : '';
    if (ym.error) notes += `<div class="srcnote bad" role="alert">${shEsc(this._t('failed', { error: ym.error }))}</div>`;
    // Before applying, beside the editor under the plan: what the last check found, path by path
    var before = check
      ? check.valid
        ? check.changes.length
          ? check.changes.map((c) => this._scRow('mdi:pencil-outline', `<code>${shEsc(c.path)}</code>`, `${shEsc(this._ymValue(c.old))} → <b>${shEsc(this._ymValue(c.new))}</b>`, 'warn')).join('') + `<div class="cfgsub">${shEsc(this._t('ym_reload'))}</div>`
          : this._scRow('mdi:check-circle-outline', '', shEsc(this._t('ym_no_change')), 'good')
        : check.errors.map((e) => this._ymError(e)).join('')
      : this._scRow('mdi:information-outline', '', shEsc(this._t('ym_check_first')));
    var count = check ? String(check.valid ? check.changes.length : check.errors.length) : '';
    var canApply = Boolean(check?.valid && check.changes.length);
    // The band at the top, in the header card: valid or not, the lines changed, Discard, Check, Apply (asked first)
    var changedLines = edited ? this._ymLines(ym.saved, text) : 0;
    var state = !check ? ['mdi:help-circle-outline', this._t(edited ? 'ym_to_check' : 'ym_saved'), edited ? '' : 'good'] : check.valid ? ['mdi:check-circle-outline', this._t('ym_valid'), 'good'] : ['mdi:alert-circle-outline', this._t('ym_invalid'), 'bad'];
    var tiles = `<div class="tiles">${this._tile(state[0], shEsc(state[1]), this._t(check ? 'ym_checked' : 'ym_not_checked'), state[2])}${this._tile('mdi:file-document-edit-outline', `<b>${changedLines}</b>`, this._t('ym_lines_changed'), changedLines ? 'warn' : '')}</div>`;
    var confirm = ym.ask
      ? `<div class="confirm" role="alertdialog"><span class="grow">${shEsc(this._t('ym_confirm', { n: check?.changes.length || 0 }))}</span>
        ${this._button('ym_apply', 'mdi:content-save-outline', this._t('ym_apply'), { primary: true, busy: this._busy.ym_apply })}${this._button('ym_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`
      : '';
    var actions = `<div class="actions"><span class="grow"></span>
      ${this._button('ym_revert', 'mdi:undo', this._t('discard'), { quiet: true, disabled: !edited })}
      ${this._button('ym_check', 'mdi:check-decagram-outline', this._t('ym_check'), { quiet: true, busy: this._busy.ym_check })}
      ${this._button('ym_ask', 'mdi:content-save-outline', this._t('ym_apply'), { primary: true, disabled: !canApply })}</div>${confirm}`;
    // The plan beside the editor: each top-level key (with how many items a list holds), a click goes to it
    var plan = shYamlPlan(text)
      .map((p) => `<button class="ymkey${this._ymAt === p.key ? ' on' : ''}" data-action="ym_jump" data-line="${p.line}" data-key="${shEsc(p.key)}"><code>${shEsc(p.key)}</code>${p.count != null ? `<span class="muted"> · ${p.count}</span>` : ''}</button>`)
      .join('');
    var editor = `<textarea class="ymtext" data-draft="yaml_text" spellcheck="false" autocapitalize="off" autocomplete="off" aria-label="${shEsc(this._t('ym_title'))}">${shEsc(text)}</textarea>`;
    var side = `<div class="ymside">${plan ? `<section class="cfgcard ymplan"><div class="cfgsec cfggroup"><ha-icon icon="mdi:file-tree-outline"></ha-icon><span class="grow">${shEsc(this._t('ym_plan'))}</span></div><nav class="ymkeys" aria-label="${shEsc(this._t('ym_plan'))}">${plan}</nav></section>` : ''}
      ${this._setCard('mdi:clipboard-check-outline', this._t('ym_before'), count, before)}</div>`;
    return `${tiles}${actions}<section class="ymstack">${head}${notes}<div class="ymgrid">${editor}${side}</div></section>`;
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

  // The editor on a key of the plan: its line at the top, the caret at its start
  _ymJump(line, key) {
    var area = this.shadowRoot?.querySelector('.ymtext');
    if (!area || !Number.isInteger(line)) return;
    var at = area.value.split('\n').slice(0, line).reduce((n, l) => n + l.length + 1, 0);
    var height = parseFloat(getComputedStyle(area).lineHeight) || 20;
    area.focus({ preventScroll: true });
    area.setSelectionRange(at, at);
    area.scrollTop = line * height;
    this._ymAt = key;
    this.shadowRoot.querySelectorAll('.ymkey').forEach((b) => b.classList.toggle('on', b.dataset.key === key));
  },

  _ymClick(action, button) {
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
    if (action === 'ym_jump') return this._ymJump(Number(button?.dataset.line), button?.dataset.key);
    if (action === 'ym_copy') {
      return shCopyText(this._draft.yaml_text ?? this._ym?.saved ?? '', this.shadowRoot)
        .then(() => { this._messages.ym = { tone: 'good', text: this._t('ym_copied') }; })
        .catch((err) => { this._messages.ym = { tone: 'bad', text: this._t('failed', { error: shErr(err) }) }; })
        .then(() => this._render());
    }
    if (action === 'ym_export') return this._ymDownload();
    if (action === 'ym_import') return this._ymImport();
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_YAML_METHODS);

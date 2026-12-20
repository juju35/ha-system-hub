// Settings → Events (5.0.0): the system_hub_health events — each kind with what it carries, how many were sent and
// held back over 24 h, its limits (delay from the same source, maximum per hour) — and a new automation made from one:
// the kind, an optional filter on the integrations, a notify action; its YAML shown, then created (Home Assistant's
// automation editor API, which reloads the automations) or copied.
import { shCopyText, shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

export var SH_HE_KINDS = ['stale', 'flapping', 'recovered', 'integration_failed', 'repair', 'update'];

// The automation: a trigger on the event, the integrations as a condition, a notification as the action
export function shHeConfig(kind, domains, notify, alias) {
  var message = kind === 'update' ? '{{ trigger.event.data.title }} {{ trigger.event.data.latest }}' : '{{ trigger.event.data.title or trigger.event.data.source }}: {{ trigger.event.data.kind }}';
  return {
    alias,
    description: '',
    triggers: [{ trigger: 'event', event_type: 'system_hub_health', event_data: { kind } }],
    conditions: domains.length ? [{ condition: 'template', value_template: `{{ trigger.event.data.domain in ${JSON.stringify(domains).replace(/"/g, "'")} }}` }] : [],
    actions: [{ action: notify || 'persistent_notification.create', data: { message } }],
    mode: 'queued',
  };
}

// Its YAML, as the automation editor shows it (strings quoted as JSON, which YAML reads the same)
export function shHeYaml(value, indent = '') {
  if (Array.isArray(value)) {
    if (!value.length) return ' []';
    return value.map((v) => `\n${indent}- ${shHeYaml(v, `${indent}  `).replace(/^\n\s*/, '')}`).join('');
  }
  if (value && typeof value === 'object') {
    return Object.entries(value)
      .map(([k, v]) => `\n${indent}${k}:${v && typeof v === 'object' ? shHeYaml(v, Array.isArray(v) ? indent : `${indent}  `) : ` ${JSON.stringify(v)}`}`)
      .join('');
  }
  return ` ${JSON.stringify(value)}`;
}

export var SH_HE_METHODS = {
  _heSettings() {
    this._inLoad('he', { type: 'system_hub/health_events' }, 60 * 1000, false, 'settings');
    var d = this._inData('he');
    var err = this._in?.he?.error;
    var rows = d
      ? d.kinds
          .map((k) => {
            var limit = k.delay === null ? this._t('he_no_limit') : this._t('he_limit', { delay: k.delay, n: k.per_hour });
            var sub = [this._t(`he_k_${k.kind}`), this._t('he_sent', { n: k.sent }), k.held ? this._t('he_held_n', { n: k.held }) : ''].filter(Boolean).join(' · ');
            return this._inRow('mdi:lightning-bolt-outline', `<code>${shEsc(k.kind)}</code>`, shEsc(sub), k.held ? 'warn' : '', this._inPill(limit, k.delay === null ? 'good' : ''));
          })
          .join('')
      : `<div class="empty">${err ? shEsc(this._t('failed', { error: err })) : this._spinner(this._t('loading'), true)}</div>`;
    var held = d?.held ? `<div class="ntnote warn"><ha-icon icon="mdi:weather-lightning"></ha-icon><span>${shEsc(this._t('he_held', { n: d.held }))}</span></div>` : '';
    return `<ha-card class="block cfg"><div class="cfggrid">${this._setCard('mdi:lightning-bolt-outline', 'system_hub_health', '24 h', rows + held, shEsc(this._t('he_note')))}${this._heBuilder()}</div></ha-card>`;
  },

  _heBuilder() {
    var f = (this._heForm ||= { kind: 'integration_failed', notify: '' });
    var kinds = SH_HE_KINDS.map((k) => `<button class="btab${k === f.kind ? ' on' : ''}" data-action="he_kind" data-kind="${k}" aria-pressed="${k === f.kind}">${shEsc(k)}</button>`).join('');
    var notifies = Object.keys(this._hass.services?.notify || {}).filter((s) => s !== 'notify' && s !== 'persistent_notification').sort();
    var targets = [''].concat(notifies.map((s) => `notify.${s}`));
    var chips = targets.map((t) => `<button class="btab${t === f.notify ? ' on' : ''}" data-action="he_notify" data-notify="${shEsc(t)}" aria-pressed="${t === f.notify}">${shEsc(t || this._t('he_persistent'))}</button>`).join('');
    var yaml = shHeYaml(this._heConfig()).trimStart();
    return `<section class="cfgcard"><div class="cfgsec cfggroup"><ha-icon icon="mdi:robot-outline"></ha-icon><span class="grow">${shEsc(this._t('he_new'))}</span>${this._message('he')}</div><div class="cfgform">
      <div class="cfgsub">${shEsc(this._t('he_kind'))}</div><div class="btabs" role="group">${kinds}</div>
      ${f.kind === 'update' ? '' : `<label class="box"><input data-draft="he_domains" type="text" maxlength="300" placeholder="${shEsc(this._t('he_domains'))}" aria-label="${shEsc(this._t('he_domains'))}" value="${shEsc(this._draft.he_domains || '')}"></label>`}
      <div class="cfgsub">${shEsc(this._t('he_send'))}</div><div class="btabs" role="group">${chips}</div>
      <pre class="code">${shEsc(yaml)}</pre>
      <div class="actions">${this._button('he_create', 'mdi:plus', this._t('he_create'), { primary: true, busy: this._busy.he_create })}${this._button('he_copy', 'mdi:content-copy', this._t('he_copy'), { quiet: true })}</div></div></section>`;
  },

  _heConfig() {
    var f = this._heForm;
    return shHeConfig(f.kind, this._heDomains(), f.notify, this._t('he_alias', { kind: f.kind }));
  },

  // The integrations typed, as domains (lower case, letters, digits and _)
  _heDomains() {
    if (this._heForm?.kind === 'update') return [];
    return [...new Set(String(this._draft.he_domains || '').split(/[\s,;]+/).map((d) => d.trim().toLowerCase()).filter((d) => /^[a-z0-9_]+$/.test(d)))];
  },

  async _heClick(button, action) {
    var f = (this._heForm ||= { kind: 'integration_failed', notify: '' });
    if (action === 'he_kind' || action === 'he_notify') {
      this._heForm = action === 'he_kind' ? { ...f, kind: button.dataset.kind } : { ...f, notify: button.dataset.notify };
      return this._render();
    }
    var config = this._heConfig();
    if (action === 'he_copy') {
      try {
        await shCopyText(`${shHeYaml(config).trimStart()}\n`, this.shadowRoot);
        this._messages.he = { tone: 'good', text: this._t('he_copied') };
      } catch (err) {
        this._messages.he = { tone: 'bad', text: this._t('failed', { error: shErr(err) }) };
      }
      return this._render();
    }
    if (action !== 'he_create') return false;
    this._busy.he_create = true;
    this._render();
    var id = `system_hub_${f.kind}_${Date.now()}`;
    try {
      await this._hass.callApi('POST', `config/automation/config/${id}`, config);
      this._messages.he = { tone: 'good', text: this._t('he_created', { name: config.alias }) };
    } catch (err) {
      this._messages.he = { tone: 'bad', text: this._t('failed', { error: shErr(err) }) };
    }
    delete this._busy.he_create;
    return this._render();
  },
};

Object.assign(SystemHubPanel.prototype, SH_HE_METHODS);

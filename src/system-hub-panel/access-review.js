// Security → Accounts → Access review (4.44.0): what opens the house to the outside, the riskiest first
// (system_hub/access_review): a session or a token used from a public address its account never used, what Assist and
// the cloud may control (the locks, alarms, garage doors and gates named), a phone registered this week, a sign-in an
// integration asks again. Revoking shows first what it stops (the client signed out, or whatever uses the token losing
// its access, last used when), then asks; "It's me" keeps an address as known (system_hub/access_known).
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_AC_ICONS = { new_ip: 'mdi:map-marker-alert-outline', exposed: 'mdi:account-voice', new_app: 'mdi:cellphone-arrow-down', reauth: 'mdi:account-key-outline' };

export var SH_ACCESS_METHODS = {
  _acCard() {
    this._inLoad('ac', { type: 'system_hub/access_review' }, 120000, false, 'security_accounts');
    var d = this._in?.ac?.data;
    if (!d) return this._in?.ac?.error ? `<ha-card class="note">${shEsc(this._t('failed', { error: this._in.ac.error }))}</ha-card>` : '';
    var rows = d.items
      .map((i) => {
        var tone = i.level === 'info' ? 'info' : i.level;
        if (i.kind === 'new_ip') {
          var open = this._acAsk === i.token_id;
          var end = `${this._button('ac_known', 'mdi:check', this._t('ac_me'), { quiet: true, data: { user: i.user_id, ip: i.ip }, busy: this._busy[`ac_known:${i.ip}`] })}${this._button('ac_ask', 'mdi:logout', this._t('ac_revoke'), { quiet: true, data: { token: i.token_id } })}`;
          var sub = [i.user, i.client, i.last_used ? this._rel(new Date(i.last_used * 1000).toISOString()) : null].filter(Boolean).join(' · ');
          return this._inRow(SH_AC_ICONS.new_ip, shEsc(this._t('ac_new_ip', { ip: i.ip })), shEsc(sub), tone, `${this._inPill(this._t('ac_p_new_ip'), 'bad')}${end}`) + (open ? this._acEffect(d, i.token_id) : '');
        }
        if (i.kind === 'exposed') {
          var who = Object.entries(i.by_assistant).map(([a, n]) => `${this._t(`ac_a_${a.replace('.', '_')}`)} ${n}`).join(' · ');
          var sensitive = i.sensitive.length ? this._t('ac_sensitive', { n: i.sensitive.length, list: i.sensitive.slice(0, 5).join(', ') }) : '';
          return this._inRow(SH_AC_ICONS.exposed, shEsc(this._t('ac_exposed', { n: i.count })), shEsc([sensitive, who].filter(Boolean).join(' · ')), tone, `${this._inPill(this._t('ac_p_exposed'), tone)}${this._inLink('/config/voice-assistants/expose', 'mdi:open-in-new', this._t('ac_see'))}`);
        }
        if (i.kind === 'new_app') {
          var when = this._rel(new Date(i.created * 1000).toISOString());
          return this._inRow(SH_AC_ICONS.new_app, shEsc(this._t('ac_new_app', { name: i.name })), shEsc(this._t('ac_new_app_text', { user: i.user, when })), tone, `${this._inPill(this._t('ac_p_new'), tone)}${this._inLink(`/config/integrations/integration/mobile_app`, 'mdi:open-in-new', this._t('ac_see'))}`);
        }
        return this._inRow(SH_AC_ICONS.reauth, shEsc(this._t('ac_reauth', { name: i.name })), shEsc(this._integrationName?.(i.domain) || i.domain || ''), tone, `${this._inPill(this._t('ac_p_info'), 'info')}${this._inLink('/config/integrations', 'mdi:open-in-new', this._t('ac_see'))}`);
      })
      .join('');
    if (!rows) rows = this._inRow('mdi:shield-check-outline', '', shEsc(this._t('ac_none')), 'good');
    var note = d.first ? this._t('ac_first') : this._t('ac_note');
    return this._scList('mdi:shield-account-outline', this._t('ac_title'), String(d.items.length), `${this._message('ac')}${rows}`, shEsc(note));
  },

  // What revoking a session or a token stops, then the confirmation
  _acEffect(d, token) {
    var e = d.effects?.[token];
    if (!e) return '';
    var when = e.last_used ? this._rel(new Date(e.last_used * 1000).toISOString()) : this._t('ac_never');
    var text = e.kind === 'token' ? this._t('ac_effect_token', { name: e.name, when }) : this._t('ac_effect_session', { name: e.name });
    return `<div class="note warn loask" role="alertdialog"><ha-icon icon="mdi:alert-outline"></ha-icon><span class="grow">${shEsc(text)}</span>
      ${this._button('ac_revoke_go', 'mdi:logout', this._t('ac_revoke_go'), { danger: true, data: { token }, busy: this._busy[`ac_revoke:${token}`] })}${this._button('ac_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`;
  },

  async _acCall(key, msg) {
    this._busy[key] = true;
    this._render();
    try {
      var answer = await this._hass.callWS(msg);
      delete this._messages.ac;
      return answer;
    } catch (err) {
      this._messages.ac = { tone: 'bad', text: this._t('failed', { error: shErr(err) }) };
      return null;
    } finally {
      delete this._busy[key];
      this._render();
    }
  },

  async _acClick(button, action) {
    var data = button.dataset;
    if (action === 'ac_ask' || action === 'ac_cancel') {
      this._acAsk = action === 'ac_ask' ? data.token : null;
      return this._render();
    }
    if (action === 'ac_known') {
      var review = await this._acCall(`ac_known:${data.ip}`, { type: 'system_hub/access_known', user_id: data.user, ip: data.ip });
      if (review) this._in.ac = { at: Date.now(), data: review };
      return this._render();
    }
    if (action === 'ac_revoke_go') {
      var done = await this._acCall(`ac_revoke:${data.token}`, { type: 'system_hub/security_revoke', token_id: data.token });
      if (done) {
        this._acAsk = null;
        this._messages.ac = { tone: 'good', text: this._t('ac_revoked') };
        await this._inLoad('ac', { type: 'system_hub/access_review' }, 0, true, 'security_accounts');
        if (this._scLoad) this._scLoad(true);
      }
      return this._render();
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_ACCESS_METHODS);

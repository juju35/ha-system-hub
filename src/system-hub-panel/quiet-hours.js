// Settings → Notifications → Quiet hours (5.1.0): during the window, the alerts for the phone wait and arrive as one
// message at its end. Persistent notifications and the system_hub_alert event are not held. Saved at once, no reload.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

// "22:00:00" → "22:00", as a time input shows it
export function shQhTime(value) {
  return String(value || '').slice(0, 5);
}

export var SH_QH_METHODS = {
  _qhCard(d) {
    var q = d?.quiet;
    if (!q) return '';
    var busy = this._busy.qh ? ' disabled' : '';
    var toggle = (key, label) => `<ha-switch data-action="qh_toggle" data-key="${key}"${q[key] ? ' checked' : ''}${busy} aria-label="${shEsc(label)}"></ha-switch>`;
    var time = (key) => `<label class="box qhtime"><input type="time" data-qh="${key}" value="${shEsc(shQhTime(q[key]))}" aria-label="${shEsc(this._t(`qh_${key}`))}"${busy}></label>`;
    var state = !q.enabled ? this._t('qh_off') : q.now ? this._t('qh_now', { n: q.held, end: shQhTime(q.end) }) : this._t('qh_later', { start: shQhTime(q.start), n: q.held });
    return `<section class="cfgcard ntcard"><div class="cfgsec cfggroup"><ha-icon icon="mdi:weather-night"></ha-icon><span class="grow">${shEsc(this._t('qh_title'))}</span>${toggle('enabled', this._t('qh_title'))}</div>
      <div class="cfgsub">${shEsc(this._t('qh_hint'))}</div>
      <div class="cfglist${q.enabled ? '' : ' dim'}">
        <div class="row cfgrow"><ha-icon icon="mdi:clock-outline"></ha-icon><div class="who"><div class="n">${shEsc(this._t('qh_window'))}</div><div class="s">${shEsc(this._t('qh_window_hint'))}</div></div><div class="qhtimes">${time('start')}<span>→</span>${time('end')}</div></div>
        <div class="row cfgrow"><ha-icon icon="mdi:alert-octagon-outline"></ha-icon><div class="who"><div class="n">${shEsc(this._t('qh_errors'))}</div><div class="s">${shEsc(this._t('qh_errors_hint'))}</div></div>${toggle('errors_through', this._t('qh_errors'))}</div>
      </div>
      <div class="ntnote${q.enabled && q.now ? ' warn' : ''}"><ha-icon icon="mdi:bell-sleep-outline"></ha-icon><span>${shEsc(state)}</span></div></section>`;
  },

  // One field changed: saved at once, the card drawn again with what System Hub kept
  async _qhSave(change) {
    var d = this._inData('nt');
    if (!d?.quiet || this._busy.qh) return;
    var before = { ...d.quiet };
    Object.assign(d.quiet, change);
    this._busy.qh = true;
    this._render();
    try {
      d.quiet = await this._hass.callWS({ type: 'system_hub/quiet_hours_save', ...change });
    } catch (err) {
      d.quiet = before;
      this._toast(this._t('failed', { error: shErr(err) }));
    }
    delete this._busy.qh;
    this._render();
  },

  _qhClick(button, action) {
    if (action !== 'qh_toggle') return false;
    var key = button.dataset.key;
    var d = this._inData('nt');
    if (d?.quiet) this._qhSave({ [key]: !d.quiet[key] });
    return true;
  },
};

Object.assign(SystemHubPanel.prototype, SH_QH_METHODS);

// Reliability → Configuration → Assist (5.0.0): the voice pipelines and what they need, read through Home Assistant's
// own commands, nothing run: each pipeline (assist_pipeline/pipeline/list) with its speech-to-text, conversation and
// text-to-speech engines present or not, its language, and the failures of its last runs
// (assist_pipeline/pipeline_debug/list and …/get); then a sentence tester (conversation/agent/homeassistant/debug)
// that says what Assist would understand — the intent, the entities aimed at — without carrying it out.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

var SH_AH_RUNS = 10;

export var SH_ASSIST_METHODS = {
  async _ahLoad(force) {
    if (!this._hass?.callWS || !(this._hass?.config?.components || []).includes('assist_pipeline')) return;
    if (!force && (this._ah?.data || this._ah?.busy)) return;
    this._ah = { ...(this._ah || {}), busy: true };
    try {
      var list = await this._hass.callWS({ type: 'assist_pipeline/pipeline/list' });
      var runs = {};
      for (var p of list.pipelines || []) {
        var answer = await this._hass.callWS({ type: 'assist_pipeline/pipeline_debug/list', pipeline_id: p.id }).catch(() => null);
        var recent = (answer?.pipeline_runs || []).slice(-SH_AH_RUNS);
        var failed = 0;
        for (var run of recent) {
          var events = await this._hass.callWS({ type: 'assist_pipeline/pipeline_debug/get', pipeline_id: p.id, pipeline_run_id: run.pipeline_run_id }).catch(() => null);
          if ((events?.events || []).some((e) => e.type === 'error')) failed += 1;
        }
        runs[p.id] = { total: recent.length, failed };
      }
      this._ah = { data: { ...list, runs } };
    } catch (err) {
      this._ah = { error: shErr(err) };
    }
    if (this._tab === 'configuration') this._readRender(force);
  },

  // An engine is there when its entity has a state that is not unavailable (a conversation agent may be an id)
  _ahEngine(id, domain) {
    if (!id) return { id: null, ok: domain === 'conversation' ? false : null };
    var entity = id.includes('.') ? id : `${domain}.${id}`;
    var state = this._hass?.states?.[entity];
    if (domain === 'conversation' && (id === 'conversation.home_assistant' || id === 'homeassistant')) return { id, ok: true, name: 'Home Assistant' };
    if (!state) return { id, ok: !id.includes('.') ? null : false };
    return { id, ok: state.state !== 'unavailable', name: state.attributes?.friendly_name || id };
  },

  _ahCard() {
    if (!(this._hass?.config?.components || []).includes('assist_pipeline')) return '';
    this._ahLoad();
    var ah = this._ah;
    if (!ah?.data) return ah?.error ? `<ha-card class="note">${shEsc(this._t('failed', { error: ah.error }))}</ha-card>` : '';
    var d = ah.data;
    var rows = (d.pipelines || [])
      .map((p) => {
        var engines = [['stt', p.stt_engine, 'stt'], ['conversation', p.conversation_engine, 'conversation'], ['tts', p.tts_engine, 'tts']].map(([kind, id, domain]) => ({ kind, ...this._ahEngine(id, domain) }));
        var missing = engines.filter((e) => e.id && e.ok === false);
        var run = d.runs?.[p.id] || { total: 0, failed: 0 };
        var share = run.total ? Math.round((run.failed / run.total) * 100) : 0;
        var tone = missing.length ? 'bad' : share >= 20 ? 'warn' : '';
        var parts = engines.map((e) => (e.id ? `${this._t(`ah_${e.kind}`)} ${e.name || e.id}${e.ok === false ? ` (${this._t('ah_missing')})` : ''}` : `${this._t(`ah_${e.kind}`)} —`));
        parts.push(p.language);
        if (run.total) parts.push(this._t('ah_runs', { failed: run.failed, total: run.total }));
        var pill = missing.length ? this._inPill(this._t('ah_p_missing'), 'bad') : share >= 20 ? this._inPill(this._t('ah_p_failures', { n: share }), 'warn') : this._inPill(this._t('ah_p_ok'), 'good');
        var name = `${shEsc(p.name)}${p.id === d.preferred_pipeline ? ` <span class="muted">· ${shEsc(this._t('ah_preferred'))}</span>` : ''}`;
        return this._inRow('mdi:account-voice', name, shEsc(parts.join(' · ')), tone, `${pill}${this._inLink(`/config/voice-assistants/assistants`, 'mdi:open-in-new', this._t('ac_see'))}`);
      })
      .join('');
    if (!rows) rows = this._inRow('mdi:account-voice', '', shEsc(this._t('ah_none')));
    var sentence = this._draft.ah_sentence || '';
    var test = `<div class="actions dbgstart"><input class="hsput grow" data-draft="ah_sentence" value="${shEsc(sentence)}" placeholder="${shEsc(this._t('ah_placeholder'))}" aria-label="${shEsc(this._t('ah_test'))}">
      ${this._button('ah_try', 'mdi:play-outline', this._t('ah_try'), { quiet: true, disabled: !sentence.trim(), busy: this._busy.ah_try })}</div>${this._ahResult()}`;
    return `${this._scList('mdi:account-voice', this._t('ah_title'), String((d.pipelines || []).length), rows, shEsc(this._t('ah_note')))}
      ${this._scList('mdi:message-text-outline', this._t('ah_test'), '', `${this._message('ah')}${test}`, shEsc(this._t('ah_dry')))}`;
  },

  _ahResult() {
    var r = this._ahTried;
    if (!r) return '';
    if (!r.match) return this._inRow('mdi:help-circle-outline', shEsc(`« ${r.sentence} »`), shEsc(this._t('ah_not_understood')), 'warn', this._inPill(this._t('ah_p_fail'), 'warn'));
    var targets = Object.entries(r.targets || {}).filter(([, t]) => t?.matched !== false).map(([id]) => id);
    var slots = Object.entries(r.slots || {}).map(([k, v]) => `${k} ${typeof v === 'object' ? v?.text ?? v?.value ?? '' : v}`).join(' · ');
    return `${this._inRow('mdi:check-circle-outline', shEsc(this._t('ah_intent')), shEsc([r.intent, slots].filter(Boolean).join(' · ')), '', this._inPill(this._t('ah_p_understood'), 'good'))}
      ${this._inRow('mdi:target', shEsc(this._t('ah_targets')), shEsc(targets.join(', ') || this._t('ah_no_target')), targets.length ? '' : 'warn', this._inPill(this._t('ah_n_targets', { n: targets.length }), targets.length ? '' : 'warn'))}`;
  },

  async _ahTry() {
    var sentence = (this._draft.ah_sentence || '').trim();
    if (!sentence) return;
    this._busy.ah_try = true;
    this._render();
    try {
      // In the language of the preferred pipeline (the one Assist answers with), else the interface's
      var pipelines = this._ah?.data?.pipelines || [];
      var pipeline = pipelines.find((p) => p.id === this._ah?.data?.preferred_pipeline) || pipelines[0];
      var answer = await this._hass.callWS({ type: 'conversation/agent/homeassistant/debug', sentences: [sentence], language: pipeline?.language || this._hass.language });
      var result = (answer?.results || [])[0];
      this._ahTried = result ? { sentence, match: Boolean(result.intent), intent: result.intent?.name, slots: result.slots, targets: result.targets } : { sentence, match: false };
      delete this._messages.ah;
    } catch (err) {
      this._messages.ah = { tone: 'bad', text: this._t('failed', { error: shErr(err) }) };
    }
    delete this._busy.ah_try;
    this._render();
  },

  _ahClick(button, action) {
    if (action === 'ah_try') return this._ahTry();
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_ASSIST_METHODS);

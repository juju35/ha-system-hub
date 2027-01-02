// Updates → a short personal note per Marketplace repository ("check the battery groups after the update"): on its card
// before installing, written and cleared there (system_hub/marketplace_note), kept whatever the version.
import { shErr, shEsc } from "./core.js";
import { SystemHubPanel } from "./panel.js";

// As MAX_NOTE_LENGTH on the server
var SH_MK_NOTE_MAX = 300;

export var SH_MK_NOTE_METHODS = {
  // The button that opens it, at the end of the versions' row; an update installing has its progress there
  _mkNoteButton(u, busy) {
    if (busy || this._mkNoteEdit === u.entity_id) return '';
    var label = this._t(u.note ? 'hs_doc_edit_note' : 'mk_note_add');
    return `<button class="icon-btn mknotebtn" data-action="mk_note_edit" data-entity="${shEsc(u.entity_id)}" title="${shEsc(label)}" aria-label="${shEsc(`${label} · ${u.title}`)}"><ha-icon icon="${u.note ? 'mdi:note-edit-outline' : 'mdi:note-plus-outline'}"></ha-icon></button>`;
  },

  _mkNote(u) {
    if (this._mkNoteEdit !== u.entity_id)
      return u.note ? `<div class="mknote"><ha-icon icon="mdi:note-text-outline"></ha-icon><span>${shEsc(u.note)}</span></div>` : '';
    var busy = this._busy.mk_note;
    var data = { entity: u.entity_id };
    return `<div class="mknoteform"><textarea class="hsnotearea" rows="2" maxlength="${SH_MK_NOTE_MAX}" data-draft="mk_note_text" aria-label="${shEsc(`${this._t('hs_col_note')} · ${u.title}`)}" placeholder="${shEsc(this._t('mk_note_hint'))}">${shEsc(this._draft.mk_note_text ?? u.note ?? '')}</textarea>
      ${this._message('mk_note')}
      <div class="actions">${u.note ? this._button('mk_note_remove', 'mdi:delete-outline', this._t('orph_remove'), { quiet: true, data, busy }) : ''}<span class="grow"></span>
        ${this._button('mk_note_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}${this._button('mk_note_save', 'mdi:content-save-outline', this._t('save'), { data, busy })}</div></div>`;
  },

  _mkNoteClose() {
    this._mkNoteEdit = null;
    delete this._draft.mk_note_text;
    delete this._messages.mk_note;
  },

  // Closed: its button is back, and takes the focus the form had
  _mkNoteLeave(entityId) {
    this._render(true);
    this._onceDrawn(() => {
      var root = this.shadowRoot;
      if (!root?.activeElement) root?.querySelector(`[data-action="mk_note_edit"][data-entity="${entityId}"]`)?.focus({ preventScroll: true });
    });
  },

  // false: not one of its buttons
  _mkNoteClick(action, entityId) {
    if (action === 'mk_note_edit') {
      this._mkNoteClose();
      this._mkNoteEdit = entityId;
      this._render(true);
      return this._onceDrawn(() => this.shadowRoot?.querySelector('[data-draft="mk_note_text"]')?.focus());
    }
    if (action === 'mk_note_cancel') {
      var left = this._mkNoteEdit;
      this._mkNoteClose();
      return this._mkNoteLeave(left);
    }
    if (action === 'mk_note_remove') return this._mkNoteSave(entityId, '');
    if (action === 'mk_note_save') {
      var saved = (this._state.marketplace?.list || []).find((u) => u.entity_id === entityId)?.note;
      return this._mkNoteSave(entityId, this._draft.mk_note_text ?? saved ?? '');
    }
    return false;
  },

  async _mkNoteSave(entityId, text) {
    if (this._busy.mk_note) return;
    this._busy.mk_note = true;
    delete this._messages.mk_note;
    this._render(true);
    try {
      var { note } = await this._hass.callWS({ type: 'system_hub/marketplace_note', entity_id: entityId, text });
      for (var u of this._state.marketplace?.list || []) if (u.entity_id === entityId) u.note = note;
      // Another one opened meanwhile stays open
      if (this._mkNoteEdit === entityId) this._mkNoteClose();
      this._toast(this._t('done'));
    } catch (err) {
      // What was typed stays in the field
      this._messages.mk_note = { text: this._t('failed', { error: shErr(err) }), tone: 'bad' };
    }
    delete this._busy.mk_note;
    if (this._mkNoteEdit) this._render(true);
    else this._mkNoteLeave(entityId);
  },
};

Object.assign(SystemHubPanel.prototype, SH_MK_NOTE_METHODS);

SystemHubPanel.STYLE += `
    .mknotebtn { margin:-8px 0 -8px auto; flex:none; }
    .mkver .mknotebtn ha-icon { color:var(--secondary-text-color); }
    .mknote { display:flex; align-items:flex-start; gap:6px; padding:8px 10px; border-radius:10px; font-size:13px; line-height:1.4; --mdc-icon-size:18px; background:color-mix(in srgb, var(--primary-color) 9%, transparent); }
    .mknote > ha-icon { flex:none; color:var(--primary-color); }
    .mknote > span { min-width:0; overflow-wrap:anywhere; white-space:pre-line; }
    .mknoteform { display:flex; flex-direction:column; gap:8px; cursor:auto; }
`;

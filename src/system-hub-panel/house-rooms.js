// Settings → Display → Rooms and illustrations: the drawing each area has in Devices → House, floor by floor, with how
// it was found (told by its name or icon, not recognised, or picked here) and a window to pick another one.
// The choices are a draft until Save, as the rest of the settings; an area left automatic is not stored.
import { shEsc } from "./core.js";
import { hmRoomSvg } from "./house-art.js";
import { SystemHubPanel } from "./panel.js";

// The families of the window, and their illustrations: the 28 of HOUSE_ROOM_KINDS
export var SH_ROOM_GROUPS = {
  living: ['living', 'lounge', 'kitchen', 'dining', 'office', 'games', 'cinema', 'gym'],
  bedrooms: ['bedroom', 'baby', 'kids', 'teen', 'guest'],
  water: ['bathroom', 'toilet', 'laundry'],
  passages: ['hall', 'corridor', 'garage', 'workshop', 'cellar', 'attic'],
  outside: ['facade', 'garden', 'pool', 'terrace', 'balcony', 'veranda'],
};
var SH_ROOM_DEFAULT = 'living';
var _shRoomPics = new Map();

export var SH_HOUSE_ROOMS_METHODS = {
  // An illustration as a picture: drawn once by kind and theme, out of the page's ids
  _rmPic(kind) {
    var night = this._hsNight();
    var key = `${kind}${night}`;
    if (!_shRoomPics.has(key)) {
      var svg = hmRoomSvg({ type: kind, on: true, night, w: 260, h: 156, u: 'rm' }).replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ').replace('width="100%"', 'width="260" height="156"');
      _shRoomPics.set(key, `data:image/svg+xml,${encodeURIComponent(svg)}`);
    }
    return `<img class="rmpic" src="${_shRoomPics.get(key)}" alt="">`;
  },

  _rmAreas() {
    var d = this._in?.hs?.data;
    return d ? [...d.floors.flatMap((f) => f.areas), ...d.loose] : [];
  },

  _rmChoices() {
    return this._draft.house_rooms || this._state.house_rooms || {};
  },

  _rmKind(area) {
    return this._rmChoices()[area.id] || area.told || SH_ROOM_DEFAULT;
  },

  // The choices as they will be saved, or no draft when they are those already saved
  _rmSet(next) {
    var text = (choices) => JSON.stringify(Object.entries(choices).sort(([a], [b]) => (a < b ? -1 : 1)));
    this._draft.house_rooms = text(next) === text(this._state.house_rooms || {}) ? null : next;
  },

  _rmRow(area) {
    var picked = this._rmChoices()[area.id];
    var [icon, tone, status] = picked ? ['mdi:account-check-outline', 'info', 'hsr_chosen'] : area.told ? ['mdi:auto-fix', '', 'hsr_auto'] : ['mdi:alert-outline', 'warn', 'hsr_unknown'];
    var kind = this._t(`room_${this._rmKind(area)}`);
    var back = this._t('hsr_reset', { name: area.name });
    return `<div class="rmrow">${this._rmPic(this._rmKind(area))}
      <div class="rmwho"><b>${shEsc(area.name)}</b><span class="rmst${tone ? ` ${tone}` : ''}"><ha-icon icon="${icon}"></ha-icon>${shEsc(this._t(status))}</span></div>
      <button class="rmsel" data-action="rm_open" data-id="${shEsc(area.id)}" aria-haspopup="dialog" aria-label="${shEsc(`${this._t('hsr_pick', { name: area.name })} · ${kind}`)}"><span>${shEsc(kind)}</span><ha-icon icon="mdi:chevron-down"></ha-icon></button>
      ${picked ? `<button class="hsx rmback" data-action="rm_auto" data-id="${shEsc(area.id)}" title="${shEsc(back)}" aria-label="${shEsc(back)}"><ha-icon icon="mdi:restore"></ha-icon></button>` : '<span class="rmback"></span>'}</div>`;
  },

  _rmSettings() {
    this._hsLoad(false);
    var cur = this._in?.hs;
    var d = cur?.data;
    var groups = d ? [...d.floors.map((f) => [f.name, f.areas]), [d.floors.length ? this._t('hs_outside') : '', d.loose]].filter(([, areas]) => areas.length) : [];
    var body = d
      ? groups.map(([name, areas]) => `${name ? `<h3 class="rmfloor">${shEsc(name)}</h3>` : ''}<div class="rmgrid">${areas.map((a) => this._rmRow(a)).join('')}</div>`).join('')
      : `<div class="scnote">${cur?.error ? shEsc(this._t('failed', { error: cur.error })) : this._spinner(this._t('loading'))}</div>`;
    var all = Object.keys(this._rmChoices()).length ? this._button('rm_auto_all', 'mdi:restore', this._t('hsr_reset_all'), { quiet: true }) : '';
    return `<section class="cfgcard srccard rmcard"><div class="cfgsec cfggroup"><ha-icon icon="mdi:floor-plan"></ha-icon><span class="grow">${shEsc(this._t('hsr_title'))}</span>${all}</div>
      <div class="cfgsub">${shEsc(this._t('hsr_hint'))}</div>${body}</section>`;
  },

  // The window to pick from: automatic first, then the families, narrowed by the search
  _rmDialog() {
    var area = this._rmOpen && this._rmAreas().find((a) => a.id === this._rmOpen);
    if (!area) return '';
    var plain = (s) => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    var q = plain((this._draft.rm_q || '').trim());
    var tile = (kind) => {
      var on = this._rmPick === kind;
      return `<button class="rmtile${on ? ' on' : ''}" data-action="rm_pick" data-id="${kind}" aria-pressed="${on}">${this._rmPic(kind)}<span>${on ? '<ha-icon icon="mdi:check-circle"></ha-icon>' : ''}${shEsc(this._t(`room_${kind}`))}</span></button>`;
    };
    var groups = Object.entries(SH_ROOM_GROUPS)
      .map(([group, kinds]) => {
        var title = this._t(`hsr_group_${group}`);
        var shown = plain(title).includes(q) ? kinds : kinds.filter((kind) => plain(this._t(`room_${kind}`)).includes(q));
        return shown.length ? `<h3 class="rmfloor">${shEsc(title)}</h3><div class="rmtiles">${shown.map(tile).join('')}</div>` : '';
      })
      .join('');
    var auto = !this._rmPick;
    var told = area.told ? this._t('hsr_told', { kind: this._t(`room_${area.told}`) }) : this._t('hsr_untold', { name: area.name });
    return `<div class="ha-backdrop" data-action="rm_close"></div><div class="hsdlg rmdlg" tabindex="-1" role="dialog" aria-modal="true" aria-labelledby="rm-title">
      <div class="hsdhead"><span class="n grow" id="rm-title">${shEsc(this._t('hsr_pick', { name: area.name }))}</span><button class="hsx" data-action="rm_close" aria-label="${shEsc(this._t('hs_close'))}"><ha-icon icon="mdi:close"></ha-icon></button></div>
      <div class="rmtop"><label class="box"><ha-icon icon="mdi:magnify"></ha-icon><input data-draft="rm_q" value="${shEsc(this._draft.rm_q || '')}" placeholder="${shEsc(this._t('hsr_search'))}" aria-label="${shEsc(this._t('hsr_search'))}"></label></div>
      <div class="hsdbody" data-scroll="rooms"><button class="rmauto${auto ? ' on' : ''}" data-action="rm_pick" data-id="" aria-pressed="${auto}"><ha-icon icon="${auto ? 'mdi:check-circle' : 'mdi:auto-fix'}"></ha-icon><span><b>${shEsc(this._t('hsr_auto'))}</b><small>${shEsc(told)}</small></span></button>
      ${groups || `<div class="scnote">${shEsc(this._t('hsr_none'))}</div>`}</div>
      <div class="actions hsdfoot"><span class="grow"></span>${this._button('rm_close', 'mdi:close', this._t('cancel'), { quiet: true })}${this._button('rm_apply', 'mdi:check', this._t('hsr_apply'), { primary: true })}</div></div>`;
  },

  // Tab stays in the window while it is open
  _rmTab(ev) {
    var fields = [...(this.shadowRoot?.querySelectorAll('.rmdlg :is(button, input):not([disabled])') || [])];
    var at = fields.indexOf(this.shadowRoot?.activeElement);
    var out = at < 0 || at === (ev.shiftKey ? 0 : fields.length - 1);
    if (!fields.length || !out) return;
    ev.preventDefault();
    fields.at(ev.shiftKey ? -1 : 0).focus();
  },

  _rmClick(button, action) {
    var id = button.dataset.id;
    var back = null;
    if (action === 'rm_open') {
      this._rmOpen = id;
      this._rmPick = this._rmChoices()[id] || '';
      this._draft.rm_q = '';
    } else if (action === 'rm_pick') this._rmPick = id;
    else if (action === 'rm_auto_all') this._rmSet({});
    else if (action === 'rm_auto' || action === 'rm_apply' || action === 'rm_close') {
      back = id || this._rmOpen;
      if (action !== 'rm_close') {
        var next = { ...this._rmChoices() };
        delete next[back];
        if (action === 'rm_apply' && this._rmPick) next[back] = this._rmPick;
        this._rmSet(next);
      }
      this._rmOpen = null;
    } else return false;
    this._render();
    // The keyboard follows: into the window, then back to the room it was opened from
    if (action === 'rm_open') {
      this._onceDrawn(() => {
        this.shadowRoot?.querySelector('.rmdlg .hsx')?.focus({ preventScroll: true });
        this.shadowRoot?.querySelector('.rmtile.on')?.scrollIntoView({ block: 'nearest' });
      });
    }
    if (back) this._onceDrawn(() => [...(this.shadowRoot?.querySelectorAll('.rmsel') || [])].find((el) => el.dataset.id === back)?.focus({ preventScroll: true }));
    return true;
  },
};

export var SH_HOUSE_ROOMS_STYLE = `
    .rmpic { display:block; width:128px; aspect-ratio:5/3; object-fit:cover; border-radius:10px; flex:none; }
    .rmfloor { margin:16px 0 8px; font-size:13px; line-height:18px; font-weight:600; color:var(--secondary-text-color); }
    .rmgrid { display:grid; grid-template-columns:repeat(auto-fill, minmax(min(440px, 100%), 1fr)); gap:10px 20px; }
    .rmrow { display:flex; align-items:center; gap:12px; min-width:0; }
    .rmwho { flex:1; min-width:0; } .rmwho b { display:block; font-size:14px; line-height:19px; font-weight:600; overflow-wrap:anywhere; }
    .rmst { display:inline-flex; align-items:center; gap:4px; font-size:12px; line-height:16px; --mdc-icon-size:15px; color:var(--secondary-text-color); } .rmst:is(.info, .warn) { color:var(--tone-text, var(--tone)); }
    .rmsel { font:inherit; font-size:13px; width:150px; min-height:44px; flex:none; display:flex; align-items:center; gap:6px; padding:4px 8px 4px 14px; text-align:start; cursor:pointer; --mdc-icon-size:20px;
             border:1px solid var(--divider-color); border-radius:12px; background:var(--card-background-color); color:var(--primary-text-color); }
    .rmsel span { flex:1; min-width:0; overflow-wrap:anywhere; line-height:17px; } .rmsel:hover, .rmtile:hover, .rmauto:hover { border-color:var(--primary-color); }
    .rmback { width:36px; height:44px; flex:none; box-sizing:border-box; }
    .hsdlg.rmdlg { outline:none; width:min(900px, calc(100vw - 32px)); }
    .rmtop { display:flex; padding:0 18px 12px; } .rmtop .box { min-height:44px; }
    .rmtiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(130px, 1fr)); gap:10px; }
    .rmtile, .rmauto { font:inherit; cursor:pointer; padding:4px; min-width:0; text-align:start; border:2px solid var(--divider-color); border-radius:14px; background:var(--card-background-color); color:var(--primary-text-color); }
    .rmtile .rmpic { width:100%; } .rmtile span { display:flex; align-items:center; gap:4px; min-height:26px; padding:2px 6px 0; font-size:13px; line-height:16px; --mdc-icon-size:16px; }
    .rmtile ha-icon, .rmauto ha-icon { flex:none; color:var(--primary-color); }
    .rmtile.on, .rmauto.on { border-color:var(--primary-color); background:color-mix(in srgb, var(--primary-color) 10%, var(--card-background-color, #fff)); }
    .rmauto { display:flex; align-items:center; gap:12px; width:100%; min-height:56px; padding:6px 14px; } .rmauto b { display:block; font-size:14px; font-weight:600; } .rmauto small { font-size:12px; line-height:16px; color:var(--secondary-text-color); }
    @media (max-width: 600px) {
      .rmrow { display:grid; grid-template-columns:104px minmax(0, 1fr) 36px; gap:6px 12px; } .rmrow .rmpic { width:104px; grid-row:1 / 3; } .rmrow .rmwho { grid-column:2 / 4; } .rmrow .rmsel { width:auto; } .rmgrid { gap:14px; }
      .rmtiles { grid-template-columns:repeat(2, minmax(0, 1fr)); }
    }
`;

Object.assign(SystemHubPanel.prototype, SH_HOUSE_ROOMS_METHODS);
SystemHubPanel.STYLE += SH_HOUSE_ROOMS_STYLE;

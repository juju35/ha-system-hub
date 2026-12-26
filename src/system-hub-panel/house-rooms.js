// Settings → Display → Rooms and illustrations: the drawing each area has in Devices → House, floor by floor, with how
// it was found (told by its name or icon, not recognised, or picked here) and a window to pick another one.
// The choices are a draft until Save, as the rest of the settings; an area left automatic is not stored.
import { shEsc } from "./core.js";
import { hmRoomSvg } from "./house-art.js";
import { shMove } from "./house-places.js";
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
// The settings of the rooms, and their empty value: the pictures, in the basement or not, the order, those left out
export var SH_ROOM_KEYS = { house_rooms: {}, house_basement: {}, house_order: [], house_hidden: [] };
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

  // The choices as they will be saved, or no draft when they are those already saved: `key`, one of SH_ROOM_KEYS
  _rmSet(key, next) {
    var text = (value) => JSON.stringify(Array.isArray(value) ? value : Object.entries(value).sort(([a], [b]) => (a < b ? -1 : 1)));
    this._draft[key] = text(next) === text(this._state[key] || SH_ROOM_KEYS[key]) ? null : next;
  },

  _rmGet(key) {
    return this._draft[key] || this._state[key] || SH_ROOM_KEYS[key];
  },

  // The areas where the choices draw them: { levels, auto, outside }
  _rmPlaced() {
    var d = this._in?.hs?.data;
    var floors = d.floors.length ? d.floors : [{ id: '', name: '', level: 0, areas: d.loose }];
    return this._hsPlaced(floors, d.floors.length ? d.loose : [], { kind: (a) => this._rmKind(a), basement: this._rmGet('house_basement'), order: this._rmGet('house_order') });
  },

  _rmRow(area, before, after) {
    var picked = this._rmChoices()[area.id];
    var shown = !this._rmGet('house_hidden').includes(area.id);
    var [icon, tone, status] = picked ? ['mdi:account-check-outline', 'info', 'hsr_chosen'] : area.told ? ['mdi:auto-fix', '', 'hsr_auto'] : ['mdi:alert-outline', 'warn', 'hsr_unknown'];
    var kind = this._t(`room_${this._rmKind(area)}`);
    var tool = (action, text, face, more) => `<button class="hsx" data-action="${action}" data-id="${shEsc(area.id)}" title="${shEsc(this._t(text, { name: area.name }))}" aria-label="${shEsc(this._t(text, { name: area.name }))}"${more}><ha-icon icon="${face}"></ha-icon></button>`;
    return `<div class="rmrow${shown ? '' : ' out'}">${this._rmPic(this._rmKind(area))}
      <div class="rmwho"><b>${shEsc(area.name)}</b><span class="rmst${tone ? ` ${tone}` : ''}"><ha-icon icon="${icon}"></ha-icon>${shEsc(this._t(status))}</span></div>
      <div class="rmdo"><button class="rmsel" data-action="rm_open" data-id="${shEsc(area.id)}" aria-haspopup="dialog" aria-label="${shEsc(`${this._t('hsr_pick', { name: area.name })} · ${kind}`)}"><span>${shEsc(kind)}</span><ha-icon icon="mdi:chevron-down"></ha-icon></button>
      <span class="rmtools">${tool('rm_left', 'hsr_left', 'mdi:arrow-left', before ? '' : ' disabled')}${tool('rm_right', 'hsr_right', 'mdi:arrow-right', after ? '' : ' disabled')}${tool('rm_show', 'hsr_shown', shown ? 'mdi:eye-outline' : 'mdi:eye-off-outline', ` aria-pressed="${shown}"`)}</span></div></div>`;
  },

  _rmSettings() {
    this._hsLoad(false);
    var cur = this._in?.hs;
    var d = cur?.data;
    // As they are drawn: by floor, from top to bottom, from left to right, then outside
    var placed = d && this._rmPlaced();
    var title = (l) => l.name || (l.under ? this._t('hsr_basement') : l.attic ? this._t('room_attic') : '');
    var groups = d ? [...placed.levels.map((l) => [title(l), l.rooms]), [this._t('hs_outside'), placed.outside]].filter(([, areas]) => areas.length) : [];
    var body = d
      ? groups.map(([name, areas]) => `${name && groups.length > 1 ? `<h3 class="rmfloor">${shEsc(name)}</h3>` : ''}<div class="rmgrid">${areas.map((a, n) => this._rmRow(a, n > 0, n < areas.length - 1)).join('')}</div>`).join('')
      : `<div class="scnote">${cur?.error ? shEsc(this._t('failed', { error: cur.error })) : this._spinner(this._t('loading'))}</div>`;
    var all = ['house_rooms', 'house_basement', 'house_order'].some((key) => Object.keys(this._rmGet(key)).length) ? this._button('rm_auto_all', 'mdi:restore', this._t('hsr_reset_all'), { quiet: true }) : '';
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
      <button class="rmunder" role="switch" data-action="rm_under" aria-checked="${this._rmUnder}"><ha-icon icon="${this._rmUnder ? 'mdi:checkbox-marked' : 'mdi:checkbox-blank-outline'}"></ha-icon>${shEsc(this._t('hsr_basement'))}</button>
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
    var tool = null;
    if (action === 'rm_open') {
      this._rmOpen = id;
      this._rmPick = this._rmChoices()[id] || '';
      this._rmUnder = this._rmPlaced().levels.some((l) => l.under && l.rooms.some((a) => a.id === id));
      this._draft.rm_q = '';
    } else if (action === 'rm_pick') this._rmPick = id;
    else if (action === 'rm_under') this._rmUnder = !this._rmUnder;
    else if (action === 'rm_auto_all') for (var key of ['house_rooms', 'house_basement', 'house_order']) this._rmSet(key, SH_ROOM_KEYS[key]);
    else if (action === 'rm_left' || action === 'rm_right') {
      var placed = this._rmPlaced();
      var ids = [...placed.levels.map((l) => l.rooms), placed.outside].map((areas) => areas.map((a) => a.id));
      this._rmSet('house_order', shMove(ids, id, action === 'rm_left' ? -1 : 1));
      tool = action;
    } else if (action === 'rm_show') {
      var hidden = this._rmGet('house_hidden');
      this._rmSet('house_hidden', hidden.includes(id) ? hidden.filter((other) => other !== id) : [...hidden, id]);
      tool = action;
    } else if (action === 'rm_apply' || action === 'rm_close') {
      back = this._rmOpen;
      if (action === 'rm_apply') {
        var { [back]: _, ...kinds } = this._rmChoices();
        this._rmSet('house_rooms', this._rmPick ? { ...kinds, [back]: this._rmPick } : kinds);
        // Said only when it is not what goes by itself, with the picture just picked
        var { [back]: __, ...under } = this._rmGet('house_basement');
        this._rmSet('house_basement', this._rmPlaced().auto.has(back) === this._rmUnder ? under : { ...under, [back]: this._rmUnder });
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
    if (tool) this._onceDrawn(() => {
      var of = (name) => [...(this.shadowRoot?.querySelectorAll(`.rmrow [data-action="${name}"]:not([disabled])`) || [])].find((el) => el.dataset.id === id);
      (of(tool) || of('rm_open'))?.focus({ preventScroll: true });
    });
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
    .rmrow.out > :is(.rmpic, .rmwho) { opacity:.45; } .rmdo { flex:none; width:150px; display:grid; gap:6px; } .rmrow .rmsel { width:100%; box-sizing:border-box; }
    .rmtools { display:flex; gap:6px; } .rmtools .hsx { flex:1; width:auto; min-width:0; height:34px; border:1px solid var(--divider-color); border-radius:17px; color:var(--primary-text-color); --mdc-icon-size:18px; } .rmtools .hsx[disabled] { opacity:.35; cursor:default; }
    .rmunder { font:inherit; font-size:14px; display:flex; align-items:center; gap:10px; align-self:flex-start; margin:0 18px 10px; padding:4px 0; border:0; background:none; color:var(--primary-text-color); cursor:pointer; } .rmunder[aria-checked=true] ha-icon { color:var(--primary-color); }
    .hsdlg.rmdlg { outline:none; width:min(900px, calc(100vw - 32px)); }
    .rmtop { display:flex; padding:0 18px 12px; } .rmtop .box { min-height:44px; }
    .rmtiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(130px, 1fr)); gap:10px; }
    .rmtile, .rmauto { font:inherit; cursor:pointer; padding:4px; min-width:0; text-align:start; border:2px solid var(--divider-color); border-radius:14px; background:var(--card-background-color); color:var(--primary-text-color); }
    .rmtile .rmpic { width:100%; } .rmtile span { display:flex; align-items:center; gap:4px; min-height:26px; padding:2px 6px 0; font-size:13px; line-height:16px; --mdc-icon-size:16px; }
    .rmtile ha-icon, .rmauto ha-icon { flex:none; color:var(--primary-color); }
    .rmtile.on, .rmauto.on { border-color:var(--primary-color); background:color-mix(in srgb, var(--primary-color) 10%, var(--card-background-color, #fff)); }
    .rmauto { display:flex; align-items:center; gap:12px; width:100%; min-height:56px; padding:6px 14px; } .rmauto b { display:block; font-size:14px; font-weight:600; } .rmauto small { font-size:12px; line-height:16px; color:var(--secondary-text-color); }
    @media (max-width: 600px) {
      .rmrow { display:grid; grid-template-columns:104px minmax(0, 1fr); gap:6px 12px; } .rmrow .rmpic { width:104px; grid-row:1 / 3; } .rmdo { width:auto; } .rmgrid { gap:14px; }
      .rmtiles { grid-template-columns:repeat(2, minmax(0, 1fr)); }
    }
`;

Object.assign(SystemHubPanel.prototype, SH_HOUSE_ROOMS_METHODS);
SystemHubPanel.STYLE += SH_HOUSE_ROOMS_STYLE;

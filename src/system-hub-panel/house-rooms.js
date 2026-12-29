// Settings → Display → Rooms and illustrations: the drawing each area has in Devices → House, floor by floor, where
// it is (house, basement, outdoors) and a window to pick another drawing.
// The choices are a draft until Save, as the rest of the settings; an area left automatic is not stored.
import { shEsc } from "./core.js";
import { ccCarOf, ccWritten } from "./catalogue.js";
import { SH_PLACES, shChoices, shMove } from "./house-places.js";
import { SystemHubPanel } from "./panel.js";
import { shDeal, shDragRow } from "./room-drag.js";

// The families of the window, and their illustrations: the 28 of HOUSE_ROOM_KINDS
export var SH_ROOM_GROUPS = {
  living: ['living', 'lounge', 'open_plan', 'kitchen', 'dining', 'office', 'games', 'cinema', 'gym'],
  bedrooms: ['bedroom', 'baby', 'kids', 'teen', 'guest'],
  water: ['bathroom', 'toilet', 'laundry'],
  passages: ['hall', 'corridor', 'garage', 'workshop', 'cellar', 'attic'],
  outside: ['facade', 'garden', 'pool', 'terrace', 'balcony', 'veranda'],
};
var SH_ROOM_DEFAULT = 'living';
// The settings of the rooms, and their empty value: the pictures, the place (SH_PLACES), the order, those left out, the cars of the garages
export var SH_ROOM_KEYS = { house_rooms: {}, house_basement: {}, house_order: [], house_hidden: [], house_cars: {} };
var _shRoomPics = new Map();

export var SH_HOUSE_ROOMS_METHODS = {
  // An illustration as a picture: drawn once by kind and theme, out of the page's ids
  _rmPic(kind) {
    var art = this._houses();
    if (!art) return '<img class="rmpic" alt="">';
    var night = this._hsNight();
    var key = `${kind}${night}`;
    if (!_shRoomPics.has(key)) {
      var svg = art.hmRoomSvg({ type: kind, on: true, night, w: 260, h: 156, u: 'rm' }).replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ').replace('width="100%"', 'width="260" height="156"');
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

  // What an area is, nothing when neither the settings nor its name tell it
  _rmKnown(area) {
    return this._rmChoices()[area.id] || area.told || undefined;
  },

  _rmKind(area) {
    return this._rmKnown(area) || SH_ROOM_DEFAULT;
  },

  // The choices as they will be saved, or no draft when they are those already saved: `key`, one of SH_ROOM_KEYS
  _rmSet(key, next) {
    var text = (value) => JSON.stringify(Array.isArray(value) ? value : Object.entries(value).sort(([a], [b]) => (a < b ? -1 : 1)));
    this._draft[key] = text(next) === text(this._state[key] || SH_ROOM_KEYS[key]) ? null : next;
  },

  _rmGet(key) {
    return this._draft[key] || this._state[key] || SH_ROOM_KEYS[key];
  },

  // The areas where the choices draw them: { levels, outside }
  _rmPlaced(basement = this._rmGet('house_basement')) {
    return this._hsPlaced(...this._hsHome(this._in.hs.data), { kind: (a) => this._rmKnown(a), basement, order: this._rmGet('house_order') });
  },

  // Where an area is with these choices, one of SH_PLACES
  _rmWhere(id, { levels, outside } = this._rmPlaced()) {
    if (outside.some((a) => a.id === id)) return 'outside';
    return levels.some((l) => l.under && l.rooms.some((a) => a.id === id)) ? 'basement' : 'inside';
  },

  // The areas where they go by themselves: the place of one says nothing of the others
  _rmAutos() {
    return this._rmPlaced({});
  },

  // A line: the picture, the name, the drawing to change, then its place among those it can have (`place`: where it is now, one of SH_PLACES;
  // `autos`: _rmAutos()), its order (the handle, the arrows) and the eye; with no place, a room left out, to show again
  _rmRow(area, before, after, place, autos) {
    var id = shEsc(area.id);
    var kind = this._t(`room_${this._rmKind(area)}`);
    var unknown = !this._rmKnown(area);
    var choices = place ? shChoices(this._rmKnown(area), this._rmWhere(area.id, autos)) : [];
    var texts = { inside: 'hsr_inside', basement: 'hsr_basement', outside: 'hs_outside' };
    var places = choices.map((to) => `<button data-action="rm_place" data-id="${id}" data-place="${to}" aria-pressed="${to === place}">${shEsc(this._t(texts[to]))}</button>`).join('');
    var where = choices.length > 1 ? `<div class="rmplace" role="group" aria-label="${shEsc(this._t('hsr_place', { name: area.name }))}">${places}</div>` : '';
    var tool = (action, text, face, more = '') => `<button class="hsx" data-action="${action}" data-id="${id}" title="${shEsc(this._t(text, { name: area.name }))}" aria-label="${shEsc(this._t(text, { name: area.name }))}"${more}><ha-icon icon="${face}"></ha-icon></button>`;
    var tools = place
      ? `${where}<span class="rmud">${tool('rm_left', 'hsr_left', 'mdi:chevron-up', before ? '' : ' disabled')}${tool('rm_right', 'hsr_right', 'mdi:chevron-down', after ? '' : ' disabled')}</span>${tool('rm_show', 'hsr_shown', 'mdi:eye-off-outline')}`
      : `<button class="rmback" data-action="rm_show" data-id="${id}" aria-label="${shEsc(`${this._t('hsr_show')} · ${area.name}`)}"><ha-icon icon="mdi:eye-outline"></ha-icon>${shEsc(this._t('hsr_show'))}</button>`;
    return `<div class="rmrow${place ? '' : ' out'}" data-room="${id}">${place ? '<span class="rgrip" aria-hidden="true"><ha-icon icon="mdi:drag-vertical"></ha-icon></span>' : ''}${this._rmPic(this._rmKind(area))}
      <div class="rmwho"><b>${shEsc(area.name)}</b><button class="rmsel" data-action="rm_open" data-id="${id}" aria-haspopup="dialog" aria-label="${shEsc(`${this._t('hsr_pick', { name: area.name })} · ${kind}`)}">${shEsc(`${kind} · ${this._t('hsr_change').toLocaleLowerCase(this._hass?.language)}`)}</button>${unknown ? `<span class="rmst">${shEsc(this._t('hsr_unknown'))}</span>` : ''}</div>
      <div class="rmtools">${tools}</div>${place && this._rmKind(area) === 'garage' ? `<div class="rmcar" data-car="${id}"></div>` : ''}</div>`;
  },

  // The pickers of the cars in the garages: each keeps its element from one drawing of the page to the next, with what is
  // open, scrolled or typed in it
  _rmCarsHeld() {
    return [...(this._rmCars?.values() || [])].filter((el) => el.isConnected).map((el) => ({ el, focus: el.shadowRoot.activeElement, at: [...el.shadowRoot.querySelectorAll('.grid, .brands, .row')].map((n) => [n, n.scrollLeft, n.scrollTop]) }));
  },

  _rmCarOpen() {
    return [...(this._rmCars?.values() || [])].some((el) => el.isConnected && el._open);
  },

  _rmKeepCars(main, held = []) {
    this._rmCars ||= new Map();
    for (const spot of main.querySelectorAll('.rmcar')) {
      const id = spot.dataset.car;
      let el = this._rmCars.get(id);
      if (!el) {
        el = document.createElement('system-hub-car-picker');
        el.addEventListener('car-changed', (ev) => {
          ev.stopPropagation();
          const { [id]: _, ...rest } = this._rmGet('house_cars');
          this._rmSet('house_cars', ev.detail.value.car ? { ...rest, [id]: ccWritten(ev.detail.value) } : rest);
          this._render();
        });
        this._rmCars.set(id, el);
      }
      if (el.parentNode !== spot) spot.append(el);
      el.setup?.({ t: (key, vars) => this._t(key, vars), lang: this._hass?.language, value: ccCarOf(this._rmGet('house_cars')[id]) });
    }
    for (const { el, focus, at } of held) {
      if (!el.isConnected) continue;
      for (const [n, left, top] of at) Object.assign(n, { scrollLeft: left, scrollTop: top });
      focus?.focus({ preventScroll: true });
    }
  },

  _rmSettings() {
    this._hsLoad(false);
    var cur = this._in?.hs;
    var d = cur?.data;
    // As they are drawn: by floor, from top to bottom, from left to right, then outside, and those left out
    var placed = d && this._rmPlaced();
    var hidden = this._rmGet('house_hidden');
    var title = (l) => l.name || this._t(l.under ? 'hsr_basement' : l.attic ? 'room_attic' : 'hsr_inside');
    var autos = d && this._rmAutos();
    var levels = d ? [...placed.levels.map((l) => [title(l), l.rooms, l.under ? 'basement' : 'inside']), [this._t('hs_outside'), placed.outside, 'outside']] : [];
    var groups = [
      ...levels.map(([name, areas, place]) => [name, areas.filter((a) => !hidden.includes(a.id)), place]),
      [this._t('hsr_left_out'), levels.flatMap(([, areas]) => areas).filter((a) => hidden.includes(a.id))],
    ].filter(([, areas]) => areas.length);
    var body = d
      ? groups.map(([name, areas, place]) => `<h3 class="rmfloor">${shEsc(name)}</h3><div class="rmgrid">${areas.map((a, n) => this._rmRow(a, n > 0, n < areas.length - 1, place, autos)).join('')}</div>`).join('')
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

  // The areas as they are drawn, level by level, by their ids
  _rmIds() {
    var placed = this._rmPlaced();
    return [...placed.levels.map((l) => l.rooms), placed.outside].map((areas) => areas.map((a) => a.id));
  },

  // A row dragged by its handle: nothing is drawn again under the finger (_render)
  _rmDragStart(ev) {
    if (this._rmDrag) return;
    this._rmDrag = shDragRow(ev, '.rmrow', (rows) => this._rmDrop(rows.map((row) => row.dataset.room)));
  },

  _rmDrop(ids) {
    this._rmDrag = false;
    var all = this._rmIds().flat();
    var order = shDeal(all, ids);
    if (order.join() !== all.join()) this._rmSet('house_order', order);
    this._render();
  },

  _rmClick(button, action) {
    var id = button.dataset.id;
    var back = null;
    var tool = null;
    if (action === 'rm_open') {
      this._rmOpen = id;
      this._rmPick = this._rmChoices()[id] || '';
      this._draft.rm_q = '';
    } else if (action === 'rm_pick') this._rmPick = id;
    else if (action === 'rm_place') {
      var to = button.dataset.place;
      var { [id]: ___, ...elsewhere } = this._rmGet('house_basement');
      // Nothing is kept of where it goes by itself
      if (to !== this._rmWhere(id)) this._rmSet('house_basement', to === this._rmWhere(id, this._rmAutos()) ? elsewhere : { ...elsewhere, [id]: SH_PLACES[to] });
      tool = action;
    } else if (action === 'rm_auto_all') for (var key of ['house_rooms', 'house_basement', 'house_order']) this._rmSet(key, SH_ROOM_KEYS[key]);
    else if (action === 'rm_left' || action === 'rm_right') {
      this._rmSet('house_order', shMove(this._rmIds(), id, action === 'rm_left' ? -1 : 1, this._rmGet('house_hidden')));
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
      var of = (name) => [...(this.shadowRoot?.querySelectorAll(`.rmrow [data-action="${name}"]:not([disabled]):not([aria-pressed=false][data-place])`) || [])].find((el) => el.dataset.id === id);
      (of(tool) || of('rm_open'))?.focus({ preventScroll: true });
    });
    return true;
  },
};

export var SH_HOUSE_ROOMS_STYLE = `
    .rmpic { display:block; width:128px; aspect-ratio:5/3; object-fit:cover; border-radius:10px; flex:none; }
    .rmfloor { margin:16px 0 8px; font-size:13px; line-height:18px; font-weight:600; color:var(--secondary-text-color); }
    .rmgrid { display:grid; gap:6px; }
    .rmrow { display:flex; flex-wrap:wrap; align-items:center; gap:8px 12px; min-width:0; padding:8px 10px; border-radius:12px; background:var(--secondary-background-color); } .rmrow .rmpic { width:96px; }
    .rgrip { display:grid; place-items:center; flex:none; width:28px; height:44px; margin-inline:-6px -4px; color:var(--secondary-text-color); cursor:grab; touch-action:none; --mdc-icon-size:20px; }
    .rmrow.drag { position:relative; z-index:3; background:var(--card-background-color, #fff); box-shadow:0 0 0 2px var(--primary-color), 0 10px 24px rgb(10 20 50/.3); } .rmrow.drag .rgrip { cursor:grabbing; }
    .rmwho { flex:1 1 130px; min-width:0; } .rmwho b { display:block; font-size:15px; line-height:20px; font-weight:600; overflow-wrap:anywhere; }
    .rmst { display:inline-block; margin-inline-start:8px; padding:1px 8px; border-radius:10px; font-size:12px; line-height:16px; color:color-mix(in srgb, #f5a623 45%, var(--primary-text-color)); background:color-mix(in srgb, #f5a623 18%, transparent); }
    .rmsel { all:unset; cursor:pointer; font-size:13px; line-height:18px; color:var(--secondary-text-color); text-decoration:underline; text-underline-offset:3px; } .rmsel:focus-visible { outline:2px solid var(--primary-color); outline-offset:3px; border-radius:4px; } .rmtile:hover, .rmauto:hover { border-color:var(--primary-color); }
    .rmcar { flex:1 1 100%; min-width:0; } .rmcar > * { margin:0; }
    .rmrow.out .rmpic { filter:grayscale(1); opacity:.55; } .rmrow.out b { color:var(--secondary-text-color); }
    .rmtools { flex:0 1 auto; margin-inline-start:auto; min-width:0; display:flex; align-items:center; justify-content:flex-end; gap:8px; } .rmud { display:flex; } .rmtools .hsx { width:38px; height:38px; padding:0; display:grid; place-items:center; border:1px solid var(--divider-color); background:var(--card-background-color, #fff); color:var(--primary-text-color); --mdc-icon-size:20px; } .rmtools .hsx[disabled] { opacity:.3; cursor:default; }
    .rmback { font:inherit; font-size:14px; font-weight:500; display:inline-flex; align-items:center; gap:8px; min-height:38px; padding:0 16px; border:1px solid var(--divider-color); border-radius:19px; background:var(--card-background-color, #fff); color:var(--primary-text-color); cursor:pointer; --mdc-icon-size:18px; }
    .rmplace { flex:1 1 auto; display:flex; box-sizing:border-box; overflow:hidden; border:1px solid var(--divider-color); border-radius:19px; }
    .rmplace button { font:inherit; font-size:13px; line-height:16px; font-weight:500; flex:1 1 auto; min-width:0; min-height:36px; padding:4px 12px; overflow-wrap:anywhere; cursor:pointer; border:0; background:none; color:var(--secondary-text-color); }
    .rmplace button[aria-pressed=true] { background:color-mix(in srgb, var(--primary-color) 16%, transparent); color:var(--primary-text-color); } .rmplace button:focus-visible { outline:2px solid var(--primary-color); outline-offset:-3px; border-radius:18px; }
    .hsdlg.rmdlg { outline:none; width:min(900px, calc(100vw - 32px)); }
    .rmtop { display:flex; padding:0 18px 12px; } .rmtop .box { min-height:44px; }
    .rmtiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(130px, 1fr)); gap:10px; }
    .rmtile, .rmauto { font:inherit; cursor:pointer; padding:4px; min-width:0; text-align:start; border:2px solid var(--divider-color); border-radius:14px; background:var(--card-background-color); color:var(--primary-text-color); }
    .rmtile .rmpic { width:100%; } .rmtile span { display:flex; align-items:center; gap:4px; min-height:26px; padding:2px 6px 0; font-size:13px; line-height:16px; --mdc-icon-size:16px; }
    .rmtile ha-icon, .rmauto ha-icon { flex:none; color:var(--primary-color); }
    .rmtile.on, .rmauto.on { border-color:var(--primary-color); background:color-mix(in srgb, var(--primary-color) 10%, var(--card-background-color, #fff)); }
    .rmauto { display:flex; align-items:center; gap:12px; width:100%; min-height:56px; padding:6px 14px; } .rmauto b { display:block; font-size:14px; font-weight:600; } .rmauto small { font-size:12px; line-height:16px; color:var(--secondary-text-color); }
    @media (max-width: 600px) {
      .rmtools { flex:1 1 100%; flex-wrap:wrap; } .rmplace { flex-basis:100%; } .rmplace button { padding:4px 6px; }
      .rmtiles { grid-template-columns:repeat(2, minmax(0, 1fr)); }
    }
`;

Object.assign(SystemHubPanel.prototype, SH_HOUSE_ROOMS_METHODS);
SystemHubPanel.STYLE += SH_HOUSE_ROOMS_STYLE;

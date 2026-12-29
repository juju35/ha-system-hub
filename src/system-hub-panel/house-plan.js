// Devices → House → Plan: the home cut open (src/system-hub-houses), each room with its furniture, its first problem in words
// and its devices as marks. A room opens in a window of its own: the same room in large, all its devices on its wall
// with their state. A floor picked shows its rooms that way, one beside the other.
import { shEsc } from "./core.js";
import { SH_HOUSE_KIND_ICONS, SH_HOUSE_TONES } from "./house.js";
import { ccCarImage, ccCarOf } from "./catalogue.js";
import { shHouses } from "./houses.js";
import { shTooTall } from "./house-fit.js";
import { shPlace, shSaid } from "./house-places.js";
import { SystemHubPanel } from "./panel.js";

export var SH_HOUSE_STYLES = ['juju35', 'country', 'modern', 'apartment', 'chalet', 'coastal', 'cabin'];
// How the house is drawn by the width of the page: the rooms a row holds, the drawing's width, the outside of its walls.
// An apartment block has neighbours, no garden.
var SH_HOUSE_SIZES = [
  { from: 0, rooms: 2, w: 560, x0: 52, x1: 508 },
  { from: 620, rooms: 3, w: 800, x0: 98, x1: 660 },
  { from: 900, rooms: 4, w: 1040, x0: 106, x1: 934 },
];
var SH_HOUSE_MAX = 1180; // px, as .hscut
var SH_HOUSE_MARK = 33; // px, a mark and its gap

export var SH_HOUSE_PLAN_METHODS = {
  _hsStyle() {
    return SH_HOUSE_STYLES.includes(this._state?.house_style) ? this._state.house_style : 'juju35';
  },

  _hsNight() {
    return Boolean(this._hass?.themes?.darkMode);
  },

  // The car of a garage, already drawn in its place: undefined, the one of the drawing
  _garageCar(area) {
    var car = area.kind === 'garage' && this._state.house_cars?.[area.id];
    return car ? ccCarImage({ ...ccCarOf(car), redraw: this._carDrawn }, 835, 279, 296) : undefined;
  },

  _hsLit(area) {
    return area.devices.some((dev) => dev.kind === 'light' && this._hass?.states?.[dev.entity]?.state === 'on');
  },

  // A device's state in words: its problem first, else what its main entity says
  _hsState(dev) {
    if (dev.status === 'unreachable') return [this._t('hs_status_unreachable'), dev.down_since && this._ago(dev.down_since)].filter(Boolean).join(' · ');
    if (dev.status === 'battery' && typeof dev.battery === 'number') return this._t('hs_battery_at', { n: Math.round(dev.battery) });
    if (dev.status !== 'ok' && dev.status !== 'hub') return this._t(`hs_status_${dev.status}`);
    var state = this._hass?.states?.[dev.entity];
    if (state && !['unknown', 'unavailable'].includes(state.state)) {
      var unit = state.attributes?.unit_of_measurement;
      return this._hass.formatEntityState?.(state) ?? `${state.state}${unit ? ` ${unit}` : ''}`;
    }
    return dev.status === 'hub' ? this._t('hs_status_hub') : '';
  },

  _hsWorst(devices) {
    return devices.find((dev) => dev.status === 'unreachable') || devices.find((dev) => dev.status === 'battery');
  },

  // A room's name, its count and its first problem, over the drawing
  _hsTag(area, devices) {
    var worst = this._hsWorst(devices);
    var problem = worst ? `<span class="hsprob ${SH_HOUSE_TONES[worst.status]}">${shEsc(worst.name)}</span>` : '';
    var label = [area.name, this._hsN('hs_n_devices', devices.length), worst && `${this._t(`hs_status_${worst.status}`)} : ${worst.name}`].filter(Boolean).join(' · ');
    return `<button class="hstag" data-action="hs_room" data-id="${shEsc(area.id)}" title="${shEsc(label)}" aria-label="${shEsc(label)}"><span class="hstname"><b>${shEsc(area.name)}</b><span>${devices.length}</span></span>${problem}</button>`;
  },

  // The marks that fit, then how many more: a click on the count opens the room
  _hsMarks(area, devices, fit) {
    var shown = devices.length > fit ? devices.slice(0, Math.max(1, fit - 1)) : devices;
    var rest = devices.length - shown.length;
    var more = rest ? `<button class="hsmore" data-action="hs_room" data-id="${shEsc(area.id)}" aria-label="${shEsc(`${area.name} · ${this._hsN('hs_n_devices', devices.length)}`)}">+${rest}</button>` : '';
    return `<div class="hsmarks">${shown.map((dev) => this._hsMark(dev)).join('')}${more}</div>`;
  },

  _hsRoomTone(devices) {
    var worst = this._hsWorst(devices);
    return worst ? ` ${SH_HOUSE_TONES[worst.status]}` : '';
  },

  _hsSize() {
    var width = this.clientWidth || 1100;
    return SH_HOUSE_SIZES.findLast((size) => width >= size.from);
  },

  // The plan drawn again once the page is wider or narrower by a mark: other rooms in a row, other marks in a room
  _hsResized() {
    var step = Math.round(this.clientWidth / SH_HOUSE_MARK);
    if (step === this._hsStep) return;
    this._hsStep = step;
    if (this._tab === 'house' && this._state && (this._hsView || 'plan') === 'plan') this._render();
  },

  // The floors with what the settings say of each room (shPlace), the basement in the ground when nothing stands under
  // it. An area on no floor is outside, but for an attic, a cellar, a balcony, a conservatory, or one put in the house.
  // `kind`: what a room is, nothing when it is not known
  _hsPlaced(floors, loose, { kind = (a) => (a.told === null && !this._state.house_rooms?.[a.id] ? undefined : a.kind), basement = {}, order = [] } = {}) {
    var said = (a) => shSaid(kind(a), basement[a.id]);
    var levels = floors.map((floor) => ({ floor, name: floor.name, under: false, rooms: [...floor.areas] }));
    var under = true;
    for (var level of levels.toReversed()) {
      under = under && (level.floor.level ?? 0) < 0;
      level.under = under;
    }
    var home = (a) => said(a) !== 'outside' && (['attic', 'cellar', 'balcony', 'veranda'].includes(kind(a)) || said(a) !== undefined);
    var inside = loose.filter(home);
    if (inside.length) {
      var ground = levels.findLast((l) => !l.under);
      if (ground) ground.rooms.push(...inside);
      else levels.unshift({ name: '', under: false, rooms: inside });
    }
    // With no floor at all, none has one
    var alone = floors.length === 1 && !floors[0].id;
    var of = (a) => ({ id: a.id, kind: kind(a), loose: alone || inside.includes(a), basement: said(a) });
    return shPlace(levels, order, of, loose.filter((a) => !home(a)));
  },

  _hsShown(areas) {
    return areas.filter((a) => !this._state.house_hidden?.includes(a.id));
  },

  // The floors and the areas on none; with no floor, every area is a room of the same level
  _hsHome(d) {
    return d.floors.length ? [d.floors, d.loose] : [[{ id: '', name: '', level: 0, areas: d.loose }], []];
  },

  // The areas that are not in the house
  _hsLoose(d) {
    return this._hsPlaced(...this._hsHome(d), { basement: this._state.house_basement, order: this._state.house_order }).outside;
  },

  // The areas of a floor, without those put outside
  _hsOn(floor, out) {
    return floor.areas.filter((a) => !out.includes(a));
  },

  // The levels as drawn: a crowded one spread over rows
  _hsLevels(floors, rooms, loose = []) {
    var { house_basement: basement, house_order: order } = this._state;
    var none = { id: '', name: '', areas: [] };
    // Those left out go once placed: the others stay on their level
    var levels = this._hsPlaced(floors, loose, { basement, order }).levels.map((l) => ({ ...l, rooms: this._hsShown(l.rooms) }));
    return levels.flatMap((level) => {
      // The name of a floor that is an attic alone goes with it
      var floor = level.floor || (level.attic && floors.find((f) => f.areas.length === 1 && f.areas[0] === level.rooms[0])) || none;
      var rows = Math.ceil(level.rooms.length / rooms);
      var cut = (k) => Math.round((k * level.rooms.length) / rows);
      return Array.from({ length: rows }, (_, k) => ({ floor, first: k === 0, under: level.under, areas: level.rooms.slice(cut(k), cut(k + 1)) }));
    });
  },

  // A room over its drawing: its name, its first problem and the marks that fit; `scale`: px for a unit of the drawing
  _hsSpot(area, p, w, scale) {
    var place = ['left', 'top', 'width', 'height'].map((side) => `${side}:${p[side].toFixed(2)}%`).join(';') + (p.loft ? `;--head:${p.loft * 100}%` : '');
    var devices = area.devices.filter((dev) => this._hsMatch(dev, area));
    var fit = Math.max(1, Math.floor((((p.width * (p.loft ? 0.4 : 1)) / 100) * w * scale - 14) / SH_HOUSE_MARK));
    return `<div class="hsroom${this._hsRoomTone(devices)}${devices.length ? '' : ' none'}${p.loft ? ' loft' : ''}" style="${place}" data-action="hs_room" data-id="${shEsc(area.id)}">${p.loft ? SH_ROOF : ''}${this._hsTag(area, devices)}${this._hsMarks(area, devices, fit)}</div>`;
  },

  _hsUnit(w) {
    return Math.min(SH_HOUSE_MAX, Math.max(300, (this.clientWidth || 1100) - 66)) / w;
  },

  _hsCut(floors, loose = []) {
    this._hsCutOf = [floors, loose];
    var style = this._hsStyle();
    var size = this._hsSize();
    var { w, x0, x1 } = style === 'apartment' ? { ...size, x0: size.rooms > 2 ? 70 : 44, x1: size.w - (size.rooms > 2 ? 70 : 44) } : size;
    var levels = this._hsLevels(floors, size.rooms, loose);
    if (!levels.length) return '';
    var spec = { style, night: this._hsNight(), w, x0, x1, short: !!this._hsShort, u: 'hc', floors: levels.map((l) => ({ under: l.under, rooms: l.areas.map((a) => ({ type: a.kind, on: this._hsLit(a), car: this._garageCar(a) })) })) };
    var key = JSON.stringify(spec);
    if (this._hsArt?.key !== key) this._hsArt = { key, ...this._houses().hmHouseSvg(spec) };
    var art = this._hsArt;
    var scale = this._hsUnit(w);
    var areas = levels.flatMap((l) => l.areas);
    var rooms = art.places.map((p, i) => this._hsSpot(areas[i], p, w, scale)).join('');
    // The floors' names on the left of the walls, where there is room for them
    var { outside: out } = this._hsPlaced(floors, loose, { basement: this._state.house_basement });
    var at = 0;
    var names = levels
      .map((l) => {
        var p = art.places[at];
        at += l.areas.length;
        if (!l.first || !l.floor.name || size.rooms < 3) return '';
        var n = this._hsOn(l.floor, out).reduce((sum, a) => sum + a.devices.length, 0);
        return `<button class="hstag hsfname" style="top:${(p.top + p.height / 2).toFixed(2)}%;width:${Math.floor(x0 * scale - 14)}px" data-action="hs_zoom" data-id="${shEsc(l.floor.id)}"><b>${shEsc(l.floor.name)}</b><span class="muted">${shEsc(this._hsN('hs_n_devices', n))}</span></button>`;
      })
      .join('');
    return `<div class="hscut hshouse" style="aspect-ratio:${art.ratio.toFixed(4)}"><div class="hsart house"></div>${rooms}${names}</div>`;
  },

  // The building without its neighbours' floors when the whole of it does not fit on the screen, drawn again in its place
  _hsFit(main) {
    var house = main?.querySelector?.('.hscut.hshouse');
    var short = shTooTall(house, main?.querySelector?.('.hsyard + .hscut'), { short: !!this._hsShort, spare: this._hsArt?.spare });
    if (!house || !this._hsCutOf || short === !!this._hsShort) return;
    this._hsShort = short;
    house.outerHTML = this._hsCut(...this._hsCutOf);
    // Not what was drawn any more: the next drawing is a whole one
    this._drawnHtml = null;
    this._hsKeepArt(main);
  },

  // The drawings in their place: the same element from one drawing of the page to the next, parsed again only when it changes
  _hsKeepArt(main) {
    for (var [name, art] of [['house', this._hsArt], ['yard', this._hsYard]]) {
      var spot = main.querySelector(`.hsart.${name}`);
      // The page left as it was: the drawing there gives way to one that shows something else
      var there = spot || (this._hsPlaced?.[name]?.isConnected ? this._hsPlaced[name] : null);
      if (!there || !art || there === art.node) continue;
      if (!art.node) {
        // Parsed in the place it goes to, or in one of its own when that is the drawing before
        var box = spot || document.createElement('div');
        box.innerHTML = art.svg;
        art.node = box.firstElementChild;
      }
      there.replaceWith(art.node);
      (this._hsPlaced ||= {})[name] = art.node;
    }
  },

  // What is outside, on the grass under the house, drawn as wide
  _hsOutside(areas) {
    if (!areas.length) return '';
    var { rooms: per, w } = this._hsSize();
    var spec = { rooms: areas.map((a) => ({ type: a.kind, on: this._hsLit(a), car: this._garageCar(a) })), per: Math.min(3, per), night: this._hsNight(), w, u: 'hy' };
    var key = JSON.stringify(spec);
    if (this._hsYard?.key !== key) this._hsYard = { key, ...this._houses().hmYardSvg(spec) };
    var { ratio, places } = this._hsYard;
    return `<h3 class="hsyard">${shEsc(this._t('hs_outside'))}</h3><div class="hscut" style="aspect-ratio:${ratio.toFixed(4)}"><div class="hsart yard"></div>${places.map((p, i) => this._hsSpot(areas[i], p, w, this._hsUnit(w))).join('')}</div>`;
  },

  _hsPlan(d) {
    var zoom = this._hsZoom;
    var out = this._hsLoose(d);
    var floor = zoom && d.floors.find((f) => f.id === zoom);
    var picked = zoom === '_loose' ? out.length && { areas: out } : floor && { name: floor.name, areas: this._hsOn(floor, out) };
    if (picked) {
      var total = picked.areas.reduce((sum, a) => sum + a.devices.length, 0);
      var title = picked.name || this._t('hs_outside');
      return `<div class="hshead"><b>${shEsc(title)}</b><span class="muted">${shEsc(this._t('hs_floor_sum', { rooms: picked.areas.length, n: total }))}</span></div>
        <div class="hscards">${picked.areas.map((a) => `<section class="hsrcard">${this._hsRoomIn(a)}</section>`).join('') || `<span class="muted">${shEsc(this._t('hs_floor_empty'))}</span>`}</div>`;
    }
    // The rooms are placed by the drawing: nothing to show before it
    if (!this._houses()) return `<div class="scnote">${shHouses.error ? shEsc(this._t('failed', { error: shHouses.error })) : this._spinner(this._t('loading'))}</div>${this._hsNowhere(d)}`;
    var hint = `<div class="scnote">${shEsc(this._t(d.floors.length ? 'hs_plan_hint' : 'hs_no_floor'))}</div>`;
    var [floors, own] = this._hsHome(d);
    return `${hint}${this._hsCut(floors, own)}${this._hsOutside(this._hsShown(out))}${this._hsNowhere(d)}`;
  },

  // The devices with no area: one line — how many, those with a problem in words, Put away (the list, where each has
  // its row); the marks of a whole house that is not set up yet would fill the screen
  _hsNowhere(d) {
    var nowhere = d.no_area.filter((dev) => this._hsMatch(dev, null));
    if (!nowhere.length) return '';
    var count = (status) => nowhere.filter((dev) => dev.status === status).length;
    var parts = ['unreachable', 'battery']
      .filter((status) => count(status))
      .map((status) => this._inPill(`${count(status)} · ${this._t(`hs_status_${status}`)}`, SH_HOUSE_TONES[status]))
      .join('');
    return `<div class="hsnone"><ha-icon icon="mdi:map-marker-question-outline"></ha-icon><b>${shEsc(this._t('hs_no_area_n', { n: nowhere.length }))}</b>${parts}<span class="grow muted hsnonehint">${shEsc(this._t('hs_no_area_hint'))}</span>${this._button('hs_view', 'mdi:map-marker-outline', this._t('hs_put_away'), { quiet: true, data: { view: 'list', watch: '', only: 'none' } })}</div>`;
  },

  // A room in large: its drawing behind, its devices on the wall, the furniture left clear under them. In the window
  // (`floor`: where it is, a close button) or as a card of the floor picked
  _hsRoomIn(area, floor) {
    var devices = area.devices.filter((dev) => this._hsMatch(dev, area));
    var spec = { type: area.kind, on: this._hsLit(area), car: this._garageCar(area), night: this._hsNight(), w: floor !== undefined && !this._narrow ? 410 : 270, u: `hr${shEsc(area.id).replace(/\W/g, '')}` };
    var problems = ['unreachable', 'battery']
      .map((status) => [status, devices.filter((dev) => dev.status === status).length])
      .filter(([, n]) => n)
      .map(([status, n]) => this._inPill(`${n} · ${this._t(`hs_status_${status}`)}`, SH_HOUSE_TONES[status]))
      .join('');
    var tiles = devices
      .map((dev) => {
        var state = this._hsState(dev);
        var tone = SH_HOUSE_TONES[dev.status];
        return `<button class="hstile${tone ? ` ${tone}` : ''}" data-action="hs_pick" data-id="${shEsc(dev.id)}"><span class="hsdot ${dev.status}${tone ? ` ${tone}` : ''}"><ha-icon icon="${SH_HOUSE_KIND_ICONS[dev.kind] || 'mdi:chip'}"></ha-icon></span><span class="who"><span class="n">${shEsc(dev.name)}</span>${state ? `<span class="s">${shEsc(state)}</span>` : ''}</span></button>`;
      })
      .join('');
    var title = `<div class="hstag hsrtitle"><b${floor !== undefined ? ' id="hs-room-title"' : ''}>${shEsc(area.name)}</b><span class="muted">${shEsc([floor, this._hsN('hs_n_devices', devices.length)].filter(Boolean).join(' · '))}</span></div>`;
    var close = floor !== undefined ? `<button class="hsx" data-action="hs_room_close" aria-label="${shEsc(this._t('hs_close'))}"><ha-icon icon="mdi:close"></ha-icon></button>` : '';
    return `<div class="hsrart">${this._houses()?.hmRoomSvg(spec) ?? ''}</div><div class="hsrhead">${title}${problems}<span class="grow"></span>${close}</div>
      <div class="hsrbody"><div class="hstiles">${tiles || `<span class="hstag">${shEsc(this._t('hs_room_empty'))}</span>`}</div></div>`;
  },

  // The window of the room open, until a device is picked in it: its sheet takes its place, and gives it back
  _hsRoomDialog(d) {
    if (!this._hsOpen || this._hsPick) return '';
    var floor = d.floors.find((f) => f.areas.some((a) => a.id === this._hsOpen));
    var area = (floor?.areas || d.loose).find((a) => a.id === this._hsOpen);
    if (!area) return '';
    var where = this._hsLoose(d).includes(area) ? this._t('hs_outside') : floor?.name || '';
    return `<div class="ha-backdrop" data-action="hs_room_close"></div><div class="hsrdlg" role="dialog" aria-modal="true" aria-labelledby="hs-room-title">${this._hsRoomIn(area, where)}</div>`;
  },
};

// The shape of a room under the roof
var SH_ROOF = '<svg class="roof" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="M50 0L100 100H0Z"/></svg>';
export var SH_HOUSE_PLAN_STYLE = `
    .hscut { position:relative; width:100%; max-width:1180px; margin:0 auto; border-radius:14px; overflow:hidden; isolation:isolate; }
    .hscut > svg { position:absolute; inset:0; width:100%; height:100%; display:block; font-family:Roboto,sans-serif; }
    .hstag { font:inherit; font-size:13px; line-height:17px; text-align:start; border:0; border-radius:8px; padding:3px 8px; box-sizing:border-box; max-width:100%; min-width:0;
             background:color-mix(in srgb, var(--card-background-color, #fff) 95%, transparent); color:var(--primary-text-color); box-shadow:0 1px 4px rgba(10,20,40,.28); }
    button.hstag { cursor:pointer; }
    .hstag b { font-weight:500; }
    .hstname { display:flex; gap:6px; align-items:baseline; } .hstname b { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .hstname span { color:var(--secondary-text-color); }
    .hstag .hsprob { display:block; margin:0; font-size:12px; line-height:15px; color:var(--tone-text, var(--tone)); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .hsroom { position:absolute; box-sizing:border-box; cursor:pointer; padding:5px; display:flex; flex-direction:column; align-items:flex-start; justify-content:space-between; }
    .hsroom:is(.bad, .warn) { box-shadow:inset 0 0 0 3px var(--tone), inset 0 0 26px color-mix(in srgb, var(--tone) 45%, transparent); }
    .hsroom:hover { box-shadow:inset 0 0 0 3px var(--tone, var(--primary-color)); }
    .hsroom.none { opacity:.55; }
    .hsroom.loft { align-items:center; justify-content:flex-start; gap:5px; padding:0; } .hsroom.loft, .hsroom.loft:hover { box-shadow:none; } .loft > :not(.roof) { position:relative; top:var(--head); }
    .roof { position:absolute; inset:0; width:100%; height:100%; overflow:visible; } .roof path { fill:transparent; stroke:transparent; stroke-width:3px; stroke-linejoin:round; vector-effect:non-scaling-stroke; }
    .loft:is(.bad, .warn) path { fill:color-mix(in srgb, var(--tone) 24%, transparent); stroke:var(--tone); } .loft:hover path { stroke:var(--tone, var(--primary-color)); }
    .hsroom .hsmarks { flex-wrap:nowrap; gap:5px; margin:0 0 6px 2px; }
    .hscut .hsdot { width:28px; height:28px; box-shadow:0 1px 3px rgba(10,20,40,.35); } .hscut .hsdot ha-icon { --mdc-icon-size:16px; }
    .hscut .hsbadge { width:14px; height:14px; line-height:14px; font-size:10px; }
    .hsmore { font:inherit; font-size:12px; font-weight:500; flex:none; min-width:28px; height:28px; padding:0 6px; border:0; border-radius:14px; cursor:pointer;
              background:var(--card-background-color, #fff); color:var(--primary-text-color); box-shadow:0 1px 3px rgba(10,20,40,.35); }
    .hscut .hsfname { position:absolute; left:6px; transform:translateY(-50%); display:block; padding:4px 6px; font-size:12px; line-height:15px; overflow-wrap:anywhere; }
    .hsfname .muted { display:block; font-size:12px; }
    .hsyard { width:100%; max-width:1180px; margin:16px auto 8px; font-size:14px; line-height:20px; font-weight:600; }
    .hslegend { margin-top:12px; }
    .tiles.hssum { grid-template-columns:repeat(6, minmax(0, 1fr)); }
    @media (max-width: 1000px) { .tiles.hssum { grid-template-columns:repeat(3, minmax(0, 1fr)); } }
    @media (max-width: 600px) { .tiles.hssum { grid-template-columns:repeat(2, minmax(0, 1fr)); } }
    /* A room in large: the drawing stands on the bottom edge, its wall as high as the devices need */
    .hsrdlg, .hsrcard { position:relative; display:flex; flex-direction:column; overflow:hidden; isolation:isolate; background:var(--secondary-background-color); color:var(--primary-text-color); }
    .hsrcard { border-radius:14px; min-height:300px; }
    .hscards { display:grid; grid-template-columns:repeat(auto-fill, minmax(min(420px, 100%), 1fr)); gap:12px; }
    .hsrdlg { position:fixed; z-index:1001; left:50%; top:50%; transform:translate(-50%, -50%); width:min(820px, calc(100vw - 32px)); max-height:calc(100vh - 48px); max-height:calc(100dvh - 48px); border-radius:16px; box-shadow:0 18px 50px rgba(5,12,28,.5); }
    .hsrart { position:absolute; inset:auto 0 0; z-index:-1; } .hsrart svg { display:block; width:100%; height:auto; }
    .hsrhead { display:flex; align-items:center; gap:8px; padding:14px 16px 12px; min-width:0; }
    .hsrtitle { padding:5px 14px 6px; border-radius:12px; min-width:0; } .hsrtitle b { display:block; font-size:18px; line-height:23px; overflow-wrap:anywhere; } .hsrtitle .muted { font-size:12px; line-height:16px; }
    .hsrhead .hsx { width:44px; height:44px; flex:none; background:color-mix(in srgb, var(--card-background-color, #fff) 95%, transparent); color:var(--primary-text-color); box-shadow:0 1px 4px rgba(10,20,40,.28); }
    /* The problems' pills are see-through: the card's colour under them, not the wall */
    .hsrhead > .pill { background:color-mix(in srgb, var(--tone) 16%, var(--card-background-color, #fff)); }
    .hsrbody { overflow:auto; min-height:0; padding:2px 16px 0; }
    /* The furniture under the last row: 190 px of it for a window, less for a card */
    .hstiles { display:grid; grid-template-columns:repeat(auto-fill, minmax(min(220px, 100%), 1fr)); gap:8px; padding-bottom:200px; }
    .hsrcard .hstiles { padding-bottom:150px; grid-template-columns:repeat(auto-fill, minmax(min(180px, 100%), 1fr)); }
    .hstiles > .hstag { justify-self:start; }
    .hstile { font:inherit; min-height:58px; box-sizing:border-box; display:flex; align-items:center; gap:10px; padding:6px 12px 6px 10px; text-align:start; cursor:pointer; min-width:0; border-radius:12px;
              border:1px solid var(--divider-color); background:color-mix(in srgb, var(--card-background-color, #fff) 96%, transparent); color:var(--primary-text-color); box-shadow:0 1px 4px rgba(10,20,40,.2); }
    .hstile:is(.bad, .warn) { border:2px solid var(--tone); } .hstile.info { border-color:var(--tone); }
    .hstile:hover { background:color-mix(in srgb, var(--primary-color) 10%, var(--card-background-color, #fff)); }
    .hstile .who { min-width:0; display:flex; flex-direction:column; } .hstile .n { font-size:14px; font-weight:500; } .hstile .s { font-size:12px; color:var(--secondary-text-color); }
    .hstile :is(.n, .s) { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; } .hstile:is(.bad, .warn) .s { color:var(--tone-text, var(--tone)); }
    @media (max-width: 600px) { .hsrdlg { left:0; right:0; top:auto; bottom:0; transform:none; width:auto; max-height:88vh; max-height:88dvh; border-radius:18px 18px 0 0; } .hsrdlg .hstiles { padding-bottom:160px; } }
`;

Object.assign(SystemHubPanel.prototype, SH_HOUSE_PLAN_METHODS);
SystemHubPanel.STYLE += SH_HOUSE_PLAN_STYLE;

// ── Devices → House: the house, cut open ──
// One generator for every home: the levels from top to bottom, each split evenly between its rooms, inside the walls,
// the roof and the landscape of its style, at the width asked. The rooms are HTML over the drawing, placed in percents
// of it. A room is also drawn alone, for its own window.
import { haR, haRng, hrDefs, hrPaint } from "./house-art-kit.js";
import { haId, haLg, haPapers, haRad, haRoom, haStart } from "./house-art-rooms.js";
import { hrTree } from "./house-art-outdoors.js";
import { HA_SHELL, HA_STYLE, haFir, haMountains } from "./house-art-shells.js";

// A floor of planks, wider than the walls
const haSlab = (x, y, w, h, c) => `<rect x="${x - 3}" y="${y}" width="${w + 6}" height="${h}" fill="${c}"/><path d="M${x - 3} ${y + 1.5}h${w + 6}" stroke="#fff" stroke-opacity=".28" stroke-width="2.5"/><path d="M${x - 3} ${y + h - 1.5}h${w + 6}" stroke="#000" stroke-opacity=".18" stroke-width="2.5"/>`;
// A room in its box, the shade under the ceiling, dimmed when its light is off
const haBox = ({ x, y, w, h, type, on, night, car, u, attrs = `x="${x}" y="${y}" width="${w}" height="${h}"` }) =>
  `<svg ${attrs} viewBox="0 0 ${w} ${h}" overflow="hidden">${haRoom({ type, w, h, on, night, car })}<rect width="${w}" height="10" fill="url(#${u}sh)"/>${on ? "" : `<rect width="${w}" height="${h}" fill="#1b3358" opacity="${night ? 0.3 : 0.1}"/>`}</svg>`;
// The gradients and the wallpapers a drawing uses
const haDefs = (u, svg, night) => `<linearGradient id="${u}sh" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b1a0e" stop-opacity=".38"/><stop offset="1" stop-color="#2b1a0e" stop-opacity="0"/></linearGradient>${haRad("GLOW", "#ffd56b", "#ffd56b", 0.62)}${haRad("FIRE", "#ff9a3c", "#ff9a3c", 0.55)}${hrDefs(svg)}${haPapers(svg, night)}`;
// By night, the walls, the roof and the garden of a house whose colours are those of the day: as a filter
// brightness(.66) saturate(.9) would, without one (the rooms have their own night)
const haDim = (svg) =>
  svg.replace(/url\([^)]*\)|#(?:[0-9a-f]{6}|[0-9a-f]{3})\b/gi, (m) => {
    if (m[0] !== "#") return m;
    const hex = m.length === 4 ? [...m.slice(1)].map((c) => c + c).join("") : m.slice(1);
    const rgb = [0, 2, 4].map((i) => Number.parseInt(hex.slice(i, i + 2), 16) * 0.66);
    const grey = (0.213 * rgb[0] + 0.715 * rgb[1] + 0.072 * rgb[2]) * 0.1;
    return `#${rgb.map((v) => Math.round(v * 0.9 + grey).toString(16).padStart(2, "0")).join("")}`;
  });
// Ids of its own for a drawing among others in the page
const haFinish = (svg, prefix) => svg.replace(/\bid="([^"]+)"/g, `id="${prefix}$1"`).replace(/url\(#([^)]+)\)/g, `url(#${prefix}$1)`);
export const HA_LOOK = "juju35";
const haStyleOf = (look, bw, night) => {
  const ST = { ...HA_STYLE.chalet, boards: 0, ...(HA_STYLE[look] || HA_STYLE[HA_LOOK]) };
  const now = (v) => (Array.isArray(v) ? v[night ? 1 : 0] : v);
  return { ...ST, top: typeof ST.top === "function" ? Math.round(ST.top(bw)) : ST.top, beam: now(ST.beam), slab: now(ST.slab) };
};

/**
 * The attic of a house open under its roof, null for the others: half the width of its floor, its ridge, and how far down
 * its label goes, in parts of its height.
 */
const haAttic = (style, bw, top) => {
  const k = (bw + 76) / 1208;
  if (style === "juju35") return { half: 516 * k, ridge: top - 238 * k, head: 0.45 };
  if (style === "country") return { half: bw / 2, ridge: 70, head: 0.3 };
  return style === "chalet" ? { half: bw / 2 - 6, ridge: 74, head: 0.5 } : null;
};

/** One room alone, its furniture at the bottom of a wall as high as asked. */
export const hmRoomSvg = ({ type, on = false, night = false, w = 410, h = 640, car, u: prefix }) => {
  haStart();
  const u = haId();
  const box = haBox({ w, h, type, on, night, car, u, attrs: 'width="100%"' });
  return haFinish(box.replace(">", ` aria-hidden="true" focusable="false"><defs>${haDefs(u, box, night)}</defs>`), prefix);
};

// A short building: the roof on the flat, the flat on the shops, without the floors of the neighbours
const HA_SHORT = { top: 62, foot: 104 };

/**
 * The drawing and where its rooms are. `floors`: from top to bottom, `{ under, rooms: [{ type, on, … }] }`; `lived`: lights
 * outside, smoke, dusk; `night`: the sky of the dark theme; `w`, `x0` and `x1`: its width and the outside of the walls;
 * `rh`: the height of a level; `u`: the prefix of its ids, one per drawing of the page; `short`: a building without its other floors. An attic alone
 * on the first level goes under the roof where the house is open there; its place then has a `loft`.
 */
export const hmHouseSvg = ({ floors: levels, lived = false, night = false, style: look = HA_LOOK, u: prefix, label = "", w = 1040, x0 = 106, x1: X1 = 858, rh = 142, short = false }) => {
  const style = HA_STYLE[look] ? look : HA_LOOK;
  // Nothing is dug under a pool, a shop window or wheels: the basement is their lowest level
  const gable = haAttic(style, X1 - x0, haStyleOf(style, X1 - x0, night).top);
  const [loft] = gable && levels.length > 1 && levels[0].rooms.length === 1 && levels[0].rooms[0].type === "attic" ? levels[0].rooms : [];
  const drawn = loft ? levels.slice(1) : levels;
  const floors = ["modern", "apartment", "cabin"].includes(style) ? drawn.map((l) => ({ ...l, under: false })) : drawn;
  const bw = X1 - x0;
  const cut = short && style === "apartment";
  const whole = haStyleOf(style, bw, night);
  const ST = { ...whole, ...(cut && HA_SHORT) };
  const on = lived;
  haStart();
  const u = haId();
  const { top, wall } = ST;
  const slab = 11;
  const c = (x0 + X1) / 2;
  let y = top;
  let g = "";
  let inside = "";
  let ground = 0;
  const places = [];
  const dusk = (lived || night) && !ST.own;
  floors.forEach((fl) => {
    if (fl.under && !ground) ground = y + 2;
    const h = fl.under ? rh - 14 : rh, n = fl.rooms.length, iw = (bw - wall * 2 - 7 * (n - 1)) / n;
    g += `<rect x="${x0}" y="${y}" width="${bw}" height="${h + slab}" fill="${fl.under && !ST.own ? "#4e4945" : ST.beam || `url(#${u}b)`}"/>${ST.slab ? haSlab(x0, y, bw, slab, ST.slab) : ""}`;
    fl.rooms.forEach((room, k) => {
      const t = room.type;
      const on = !!room.on;
      const x = haR(x0 + wall + k * (iw + 7)), W = haR(iw);
      inside += haBox({ x, y: y + slab, w: W, h: h - slab + 1, type: t, on, night, car: room.car, u });
      places.push({ room, x, y: y + slab + ST.sky, w: W, h: h - slab });
    });
    // Beam ends and the slab's grain.
    if (!fl.under && ST.boards) g += `<path d="M${x0} ${y + 3.500}H${X1}M${x0} ${y + 7.500}H${X1}" stroke="#5b3a22" stroke-opacity=".45" stroke-width=".9"/>${Array.from({ length: 9 }, (_, a) => `<rect x="${haR(x0 + 12 + (a * (bw - 34)) / 8)}" y="${y + 1.500}" width="9" height="8" rx="1" fill="#7a4c29"/><path d="M${haR(x0 + 14 + (a * (bw - 34)) / 8)} ${y + 5.500}h5" stroke="#b98253" stroke-width=".9"/>`).join("")}`;
    y += h;
  });
  g += `<rect x="${x0}" y="${y}" width="${bw}" height="${slab}" fill="${ground && !ST.own ? "#4e4945" : ST.beam || "#6b4226"}"/>${ST.slab ? haSlab(x0, y, bw, slab, ST.slab) : ""}`;
  if (loft) places.unshift({ room: loft, loft: gable.head, x: c - gable.half, y: gable.ridge + ST.sky, w: gable.half * 2, h: top - gable.ridge });
  const G = ground || y + slab, H = y + slab + (ground ? 22 : ST.foot);
  // Attic: the frame, the insulation and what is stored there.
  const a0 = top + 2, ap = 74, slope = (a0 - ap) / (c - x0);
  const attic = `<path d="M${x0 + 6} ${a0}L${c} ${ap}L${X1 - 6} ${a0}Z" fill="url(#${u}w)"/><path d="M${x0 + 30} ${a0}L${c} ${ap + 14}L${X1 - 30} ${a0}" fill="none" stroke="#e8c26a" stroke-width="9"/><path d="M${x0 + 30} ${a0}L${c} ${ap + 14}L${X1 - 30} ${a0}" fill="none" stroke="#f6dd97" stroke-width="9" stroke-dasharray="3 5"/>
<circle cx="${c}" cy="${ap + 55}" r="17" fill="#6b4226"/><circle cx="${c}" cy="${ap + 55}" r="13" fill="${on ? "#5f7fb0" : "#cfe3f2"}"/><path d="M${c - 13} ${ap + 55}H${c + 13}M${c} ${ap + 42}V${ap + 68}" stroke="#6b4226" stroke-width="2"/>
<path d="M${c - 74} ${a0}V${a0 - 66 * slope * 1.35}M${c + 74} ${a0}V${a0 - 66 * slope * 1.35}" stroke="#7a4c29" stroke-width="7"/><path d="M${c - 102} ${a0 - 54}H${c + 102}" stroke="#8d5a32" stroke-width="7"/><path d="M${c - 74} ${a0 - 20}L${c - 44} ${a0 - 52}M${c + 74} ${a0 - 20}L${c + 44} ${a0 - 52}" stroke="#7a4c29" stroke-width="5"/>
<g transform="translate(${c - 136} ${a0})"><rect x="0" y="-22" width="34" height="22" fill="#c69a64"/><path d="M0 -14H34M17 -22V-14" stroke="#93683a"/><rect x="6" y="-36" width="24" height="14" fill="#d9b07c"/><path d="M18 -36V-28" stroke="#93683a" stroke-width="3"/></g>
<g transform="translate(${c - 52} ${a0})"><path d="M0 0V-14Q0 -22 9 -22H31Q40 -22 40 -14V0Z" fill="#7d3f2a"/><path d="M0 -12H40M10 -22V0M30 -22V0" stroke="#c9a24a" stroke-width="2"/><rect x="17" y="-14" width="6" height="6" fill="#e6c25a"/></g>
<g transform="translate(${c + 22} ${a0})"><path d="M0 0L7 -46Q9 -51 11 -46L5 0ZM10 0L20 -46Q23 -50 24 -45L15 0Z" fill="#c8483c"/><path d="M4 -20L8 -20M14 -20L19 -20" stroke="#20262f" stroke-width="4"/><path d="M29 0L34 -42M36 0L38 -42" stroke="#59616c" stroke-width="1.800"/><circle cx="29.500" cy="-5" r="3.500" fill="none" stroke="#59616c"/><circle cx="36.300" cy="-5" r="3.500" fill="none" stroke="#59616c"/></g>
<g transform="translate(${c + 92} ${a0})"><path d="M0 -4H44Q52 -4 52 -12" stroke="#8d5a32" stroke-width="3.500" fill="none"/><path d="M2 -14H42" stroke="#b98253" stroke-width="4.500"/><path d="M8 -4V-13M34 -4V-13" stroke="#8d5a32" stroke-width="3"/></g>${on ? "" : `<path d="M${x0 + 6} ${a0}L${c} ${ap}L${X1 - 6} ${a0}Z" fill="#27466f" opacity=".12"/>`}`;
  const L = [x0 - 54, top + 14], Rr = [X1 + 54, top + 14], A = [c, 44];
  const roof = `<path d="M${L[0]} ${L[1]}L${A[0]} ${A[1]}L${Rr[0]} ${Rr[1]}L${Rr[0] - 12} ${Rr[1] + 15}L${A[0]} ${A[1] + 27}L${L[0] + 12} ${L[1] + 15}Z" fill="url(#${u}r)"/><path d="M${L[0] + 6} ${L[1] + 7}L${A[0]} ${A[1] + 12}L${Rr[0] - 6} ${Rr[1] + 7}" fill="none" stroke="#3f2816" stroke-width="1.300"/><path d="M${L[0] + 9} ${L[1] + 11}L${A[0]} ${A[1] + 19}L${Rr[0] - 9} ${Rr[1] + 11}" fill="none" stroke="#a06b3e" stroke-width="1.200"/>
${Array.from({ length: 13 }, (_, n) => { const t = (n + 0.5) / 13; return [t, -t].map((s) => { const x = c + s * (c - L[0] - 16), yy = A[1] + 27 + Math.abs(s) * (L[1] + 15 - A[1] - 27); return `<path d="M${haR(x - 7)} ${haR(yy + Math.sign(s) * -3.500)}Q${haR(x)} ${haR(yy + 9)} ${haR(x + 7)} ${haR(yy + Math.sign(s) * 3.500)}Z" fill="#5b3a22"/>`; }).join(""); }).join("")}
<path d="M${A[0]} ${A[1] + 15}l9 12l-9 16l-9 -16Z" fill="#6b4226" stroke="#a06b3e"/><circle cx="${A[0]}" cy="${A[1] + 28}" r="2.600" fill="#f3e3c2"/>`;
  const drift = `<path d="M${L[0] - 7} ${L[1] + 4}Q${L[0] - 9} ${L[1] - 13} ${L[0] + 12} ${L[1] - 21}L${A[0] - 20} ${A[1] - 14}Q${A[0]} ${A[1] - 25} ${A[0] + 20} ${A[1] - 14}L${Rr[0] - 12} ${Rr[1] - 21}Q${Rr[0] + 9} ${Rr[1] - 13} ${Rr[0] + 7} ${Rr[1] + 4}Q${Rr[0] - 2} ${Rr[1] + 9} ${Rr[0] - 12} ${Rr[1] - 2}L${A[0]} ${A[1] + 5}L${L[0] + 12} ${L[1] - 2}Q${L[0] + 2} ${L[1] + 9} ${L[0] - 7} ${L[1] + 4}Z" fill="#fff"/><path d="M${L[0] - 5} ${L[1] + 3}Q${L[0] + 2} ${L[1] + 7} ${L[0] + 12} ${L[1] - 3}L${A[0]} ${A[1] + 4}L${Rr[0] - 12} ${Rr[1] - 3}Q${Rr[0] - 2} ${Rr[1] + 7} ${Rr[0] + 5} ${Rr[1] + 3}" fill="none" stroke="#c3d6ea" stroke-width="4"/>${[[6, 17], [15, 11], [25, 20], [36, 9], [47, 14]].map(([d, k]) => [[L[0] + d, 1], [Rr[0] - d, -1]].map(([x]) => { const yy = L[1] + 9 - d * 0.42; return `<path d="M${x - 2.400} ${haR(yy)}L${x} ${haR(yy + k)}L${x + 2.400} ${haR(yy)}Z" fill="#dcedfa" stroke="#b5d0e8" stroke-width=".6"/>`; }).join("")).join("")}`;
  const cr = haRng(11); let cs = ""; for (let yy = 0; yy < 94; yy += 9) for (let xx = (yy / 9) % 2 ? -7 : 0; xx < 40; xx += 14) { const a = Math.max(0, xx), b = Math.min(40, xx + 13); if (b - a > 2) cs += `<rect x="${472 + a}" y="${26 + yy}" width="${b - a}" height="8" rx="2" fill="${["#a59c93", "#b5ada4", "#8f867d"][Math.floor(cr() * 3)]}"/>`; }
  // On the right slope, whatever the width
  const chim = `<g transform="translate(${haR(c + 0.49 * (Rr[0] - c) - 492)} ${haR(44 + 0.49 * (Rr[1] - 44) - 131)})"><rect x="472" y="26" width="40" height="96" fill="#756d65"/>${cs}<rect x="466" y="18" width="52" height="9" rx="2" fill="#8f867d"/><path d="M464 19Q464 7 478 7H506Q520 7 520 19Z" fill="#fff"/><path d="M466 18H518" stroke="#c3d6ea" stroke-width="2.500"/>${on ? '<g fill="#fff" opacity=".8"><circle cx="496" cy="-2" r="7"/><circle cx="505" cy="-12" r="9"/><circle cx="518" cy="-24" r="11"/></g>' : ""}</g>`;
  const out = `<g transform="translate(${x0 - 46} ${G})"><path d="M-2 -52H44L46 -58H-4Z" fill="#6b4226"/><path d="M-6 -58Q-4 -67 6 -67H38Q48 -66 48 -58Z" fill="#fff"/><path d="M1 -52V0M41 -52V0" stroke="#7a4c29" stroke-width="3"/>${[0, 1, 2, 3, 4].map((a) => [0, 1, 2].map((b) => `<circle cx="${9 + b * 12 + (a % 2) * 3}" cy="${-5 - a * 9.500}" r="4.900" fill="${(a + b) % 2 ? "#d9ae7c" : "#c99762"}" stroke="#7a4c29" stroke-width="1.200"/><circle cx="${9 + b * 12 + (a % 2) * 3}" cy="${-5 - a * 9.500}" r="2" fill="none" stroke="#a9753f" stroke-width=".8"/>`).join("")).join("")}</g>
<g transform="translate(${X1 + 10} ${G})"><path d="M8 0L20 -58" stroke="#8d5a32" stroke-width="3"/><path d="M20 0L30 -56" stroke="#8d5a32" stroke-width="3"/>${[12, 24, 36, 48].map((a) => `<path d="M${8 + a * 0.2} ${-a}L${20 + a * 0.18} ${-a}" stroke="#b98253" stroke-width="3"/>`).join("")}<path d="M20 -58Q22 -66 29 -64T30 -56" stroke="#8d5a32" stroke-width="3" fill="none"/></g>`;
  const lamp = `<g transform="translate(${X1 - 2} ${G - 78})">${on ? `<circle cx="12" cy="6" r="42" fill="url(#GLOW)"/>` : ""}<path d="M0 -8H12V-3" stroke="#2b313c" stroke-width="2.500" fill="none"/><path d="M6 -3H18L16 12H8Z" fill="${on ? "#ffe39a" : "#dfe6ee"}" stroke="#2b313c" stroke-width="1.800"/><path d="M4 -3L12 -9L20 -3Z" fill="#2b313c"/></g>`;
  const sr = haRng(91);
  const soil = ground ? `<rect y="${G}" width="${w}" height="${H - G}" fill="url(#${u}e)"/>${Array.from({ length: 26 }, (_, _n) => { const q = sr, xx = q() * w; q(); q(); return xx > x0 - 12 && xx < X1 + 12 ? "" : `<ellipse cx="${haR(xx)}" cy="${haR(G + 22 + q() * (H - G - 32))}" rx="${haR(4 + q() * 8)}" ry="${haR(2.5 + q() * 3.500)}" fill="${q() > 0.5 ? "#6d543f" : "#a08a72"}"/>`; }).join("")}<path d="M0 ${G + 46}Q${w * 0.06} ${G + 40} ${x0} ${G + 48}M${X1} ${G + 48}Q${w * 0.95} ${G + 40} ${w} ${G + 47}" stroke="#6d543f" stroke-width="2" fill="none"/>` : "";
  const snow = `<path d="M0 ${G - 12}Q${x0 * 0.5} ${G - 24} ${x0 - 4} ${G - 7}V${G + 8}H0ZM${X1 + 4} ${G - 7}Q${w - x0 * 0.45} ${G - 24} ${w} ${G - 12}V${G + 8}H${X1 + 4}Z" fill="#fff"/><path d="M0 ${G + 6}Q${x0 * 0.5} ${G + 2} ${x0} ${G + 7}M${X1} ${G + 7}Q${w - x0 * 0.5} ${G + 2} ${w} ${G + 6}" stroke="#c3d6ea" stroke-width="3" fill="none"/>${ground ? "" : `<path d="M0 ${G - 4}H${w}V${H}H0Z" fill="#fff"/>`}`;
  const q = haRng(5), flakes = Array.from({ length: 70 }, () => `<circle cx="${haR(q() * w)}" cy="${haR(q() * (G - 30))}" r="${haR(0.9 + q() * 1.500)}" fill="#fff" opacity="${haR(0.65 + q() * 0.35)}"/>`);
  const S = ST.own ? (night ? ST.dark : ST.air) : night ? ["#0c1430", "#35466f"] : dusk ? ["#2a3d6b", "#e8b48a"] : ST.air;
  const veil = night ? 0.62 : 0.32;
  const sh = style === "chalet" ? null : HA_SHELL[style]({ w, x0, X1, c, top, G, H, on, u, ground, night, short: cut });
  const dim = night && !ST.own ? haDim : (part) => part;
  const svg = `<svg viewBox="0 ${-ST.sky} ${w} ${H + ST.sky}" role="img" aria-label="${label}"><defs>${haLg(`${u}s`, ...S)}${dim(`${haLg(`${u}b`, "#a06b3e", "#7a4c29", 1)}${haLg(`${u}r`, "#8d5a32", "#5b3a22")}${haLg(`${u}e`, "#8d755d", "#6f5a46")}${haLg(`${u}w`, ...ST.paper)}`)}@@DEFS@@</defs>
<rect y="${-ST.sky}" width="${w}" height="${H + ST.sky}" fill="url(#${u}s)"/>${sh ? `${dim(sh.back)}${dusk ? `<rect y="${-ST.sky}" width="${w}" height="${G + ST.sky}" fill="#101a3a" opacity="${veil}"/>` : ""}${dim(soil + (sh.behind || "") + g)}${inside}${dim(sh.front)}` : `${dim(haMountains(G, w))}${dusk ? `<rect y="-40" width="${w}" height="${G + 40}" fill="#101a3a" opacity="${veil}"/>` : ""}${dim(`<path d="M0 ${G - 30}Q${w * 0.25} ${G - 48} ${w * 0.5} ${G - 34}T${w} ${G - 36}V${G + 8}H0Z" fill="#eef4fa"/>${haFir(22, G - 18, 1.35)}${haFir(w - 22, G - 20, 1.5)}${haFir(66, G - 26, 0.9)}${haFir(w - 68, G - 26, 0.85)}${haFir(4, G - 4, 1)}
${soil}${chim}${attic}${g}`)}${inside}${dim(`${roof}${drift}${snow}${out}${lamp}${flakes.filter((f) => { const x = +f.match(/cx="([\d.]+)/)[1], yy = +f.match(/cy="([\d.]+)/)[1]; return x < x0 - 6 || x > X1 + 6 || yy < 40 + Math.abs(x - c) * 0.5 - 26; }).join("")}`)}`}</svg>`;
  const height = H + ST.sky;
  return {
    svg: haFinish(svg.replace("@@DEFS@@", haDefs(u, svg, night)), prefix),
    ratio: w / height,
    // What a building saves without its other floors, as a part of its width
    spare: style === "apartment" ? (whole.top + whole.foot - HA_SHORT.top - HA_SHORT.foot) / w : 0,
    places: places.map((p) => ({ room: p.room, loft: p.loft, left: (p.x / w) * 100, top: (p.y / height) * 100, width: (p.w / w) * 100, height: (p.h / height) * 100 })),
  };
};

/**
 * What is outside, on the grass: the rooms in rows of `per` at most, each without its walls on the same hills, a tree
 * where two of them meet. Answers as hmHouseSvg: the drawing and where its rooms are.
 */
export const hmYardSvg = ({ rooms, per = 3, night = false, w = 1040, rh = 172, u: prefix, label = "" }) => {
  haStart();
  const u = haId();
  const rows = Math.ceil(rooms.length / per);
  const cut = (k) => Math.round((k * rooms.length) / rows);
  const height = rows * rh, s = rh / 284, grass = haR(rh - 14 * s);
  const [far, near] = night ? ["#1f4040", "#173230"] : ["#a5dc85", "#7cc45a"];
  const places = [];
  let art = "";
  for (let r = 0; r < rows; r++) {
    const own = rooms.slice(cut(r), cut(r + 1));
    const y = r * rh, cell = w / own.length, up = r % 2 ? 0.08 : 0;
    art += `<svg y="${y}" width="${w}" height="${rh}" viewBox="0 0 ${w} ${rh}" overflow="hidden"><rect width="${w}" height="${rh}" fill="url(#${u}s)"/>${r ? "" : `<circle cx="${w - 44}" cy="34" r="${night ? 12 : 26}" fill="${night ? "#e9e2c4" : "#ffc83c"}"${night ? "" : ' opacity=".28"'}/>${night ? "" : `<circle cx="${w - 44}" cy="34" r="15" fill="#ffc83c"/>`}`}
<path d="M0 ${haR(rh * (0.6 - up))}Q${haR(w * 0.16)} ${haR(rh * 0.42)} ${haR(w * 0.36)} ${haR(rh * (0.56 + up))}T${haR(w * 0.7)} ${haR(rh * 0.5)}T${w} ${haR(rh * 0.54)}V${rh}H0Z" fill="${far}"/><path d="M0 ${haR(rh * 0.76)}Q${haR(w * 0.22)} ${haR(rh * (0.62 + up))} ${haR(w * 0.46)} ${haR(rh * 0.74)}T${w} ${haR(rh * (0.7 - up))}V${rh}H0Z" fill="${near}"/><rect y="${grass}" width="${w}" height="${haR(rh - grass)}" fill="#6bb548"/><path d="M0 ${haR((grass + rh) / 2)}H${w}" stroke="#5aa53a" stroke-width="${haR(rh - grass)}" stroke-dasharray="${haR(14 * s)} ${haR(14 * s)}"/>`;
    own.forEach((room, k) => {
      const x = haR(k * cell), W = haR(cell);
      art += `<svg x="${x}" width="${W}" height="${rh}" viewBox="0 0 ${W} ${rh}" overflow="hidden">${haRoom({ type: room.type, w: W, h: rh, on: !!room.on, night, open: true, car: room.car })}</svg>`;
      places.push({ room, left: (x / w) * 100, top: (y / height) * 100, width: (W / w) * 100, height: 100 / rows });
    });
    art += `${own.slice(1).map((_, k) => hrPaint(hrTree(haR((k + 1) * cell), haR(rh - 5 * s), haR(s)), "", { on: true, night })).join("")}</svg>`;
  }
  const veil = night ? `<rect width="${w}" height="${height}" fill="#1b3358" opacity=".16"/>` : "";
  const svg = `<svg viewBox="0 0 ${w} ${height}" class="cut" role="img" aria-label="${label}"><defs>${haLg(`${u}s`, ...(night ? ["#0c1430", "#35466f"] : ["#a8d8fb", "#eef8fd"]))}${haDefs(u, art, night)}</defs>${art}${veil}</svg>`;
  return { svg: haFinish(svg, prefix), ratio: w / height, places };
};

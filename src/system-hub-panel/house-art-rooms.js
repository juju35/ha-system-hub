// ── The rooms of the house: what each kind draws, its wall and its floor, scaled into the box of the plan ──
import { haR, hrPaint } from "./house-art-kit.js";
import { HR_INDOORS } from "./house-art-indoors.js";
import { HR_OUTDOORS } from "./house-art-outdoors.js";
import { HR_SITE, hrPanels, hrPipes } from "./house-art-site.js";

let haCount = 0;
/** A new id; the count starts again with each drawing, so that the same house gives the same markup. */
export const haId = () => `u${haCount++}`;
export const haStart = () => {
  haCount = 0;
};
export const haRad = (id, a, b, o = 1) => `<radialGradient id="${id}"><stop offset="0" stop-color="${a}" stop-opacity="${o}"/><stop offset="1" stop-color="${b}" stop-opacity="0"/></radialGradient>`;
export const haLg = (id, a, b, h) => `<linearGradient id="${id}" x1="0" y1="0" x2="${h ? 1 : 0}" y2="${h ? 0 : 1}"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;

// By day, by night, and what covers it
const HA_WALLS = {
  boards: ["#f3dfc3", "#5a4335", "boards"], blue: ["#d9e6f7", "#32457a", "dots"], warm: ["#f6e6d8", "#573a4c", "stripes"], green: ["#dcefe6", "#23514c", "tiles"], stone: ["#d5d8de", "#38415a", "bricks"],
  peach: ["#fbe3d0", "#573f38", "stripes"], mint: ["#dcefe0", "#274a45", "dots"], lilac: ["#e6defa", "#3a2f66", "stripes"], sage: ["#e4ecd9", "#384a3c", "stripes"], aqua: ["#d8eef3", "#234a5c", "dots"], sand: ["#f6e9d2", "#54422f", "stripes"],
  plum: ["#e9d5e2", "#33203f", "stripes"], cool: ["#dfe7ee", "#2c3950", "stripes"], paper: ["#f4efe4", "#344063", ""], sky: ["#a8d8fb", "#16244f", ""],
};
const HA_COVERS = {
  stripes: [22, 10, '<rect width="11" height="10" fill="#fff" opacity="'],
  dots: [16, 16, '<circle cx="8" cy="8" r="1.7" fill="#fff" opacity="'],
  tiles: [22, 22, '<path d="M0 .6H22M.6 0V22" stroke="#fff" stroke-width="1.2" opacity="'],
  bricks: [28, 24, '<path d="M0 .6H28M0 12.6H28M7 0V12M21 12V24" stroke="#000" stroke-width="1.1" opacity="'],
  boards: [30, 10, '<path d="M.6 0V10" stroke="#784614" stroke-width="1.1" opacity="'],
};
const haStrength = (cover, night) => (cover === "bricks" ? (night ? 0.16 : 0.09) : cover === "boards" ? (night ? 0.5 : 0.18) : night ? 0.06 : 0.38);
/** The wallpapers used in `svg`. */
export const haPapers = (svg, night) =>
  Object.entries(HA_COVERS)
    .filter(([k]) => svg.includes(`url(#wp-${k})`))
    .map(([k, [w, h, d]]) => `<pattern id="wp-${k}" width="${w}" height="${h}" patternUnits="userSpaceOnUse">${d}${haStrength(k, night)}"/></pattern>`)
    .join("");
export const haWall = (wall, w, h, night) => {
  const [day, dark, cover] = HA_WALLS[wall];
  return `<rect width="${w}" height="${h}" fill="${night ? dark : day}"/>${cover ? `<rect width="${w}" height="${h}" fill="url(#wp-${cover})"/>` : ""}`;
};

const HA_BOARD = ["#ffffff", "#8791ab"], HA_CONCRETE = ["#a9b1bd", "#5b6377"], HA_TILED = ["#c3d0d7", "#8d9ba6"];
// The picture's left edge and width, the height it needs, its wall and floor. `more`: the other parts of it a wide room can
// show, each cut between two pieces of furniture (left edge, width); `back`: what runs along the whole wall behind them
const haKind = (draw, wall, floor = HA_BOARD, x = 0, w = 548, h = 256, more = null, back = null) => ({ draw, wall, floor, x, w, h, more, back });
export const HA_KINDS = {
  living: haKind(HR_SITE.living, "warm", HA_BOARD, 0, 545, 280, [[0, 802], [0, 890], [0, 1092]]),
  lounge: haKind(HR_INDOORS.lounge, "warm"),
  open_plan: haKind(HR_INDOORS.open_plan, "warm", HA_BOARD, 0, 808, 280),
  kitchen: haKind(HR_SITE.kitchen, "green", HA_TILED, 6, 602, 280),
  dining: haKind(HR_INDOORS.dining, "peach"),
  office: haKind(HR_SITE.office, "boards", ["#8c9cb5", "#66779a"], 344, 456, 280),
  games: haKind(HR_INDOORS.games, "peach"),
  cinema: haKind(HR_INDOORS.cinema, "plum", ["#7a2c50", "#4e1c35"]),
  gym: haKind(HR_INDOORS.gym, "cool", ["#4b5866", "#333d49"]),
  bedroom: haKind(HR_INDOORS.bedroom, "blue", HA_BOARD, 0, 618, 280),
  baby: haKind(HR_INDOORS.baby, "mint"),
  kids: haKind(HR_SITE.kids, "blue", HA_BOARD, 0, 628, 280, [[0, 628], [0, 802], [0, 1072]], hrPanels),
  teen: haKind(HR_INDOORS.teen, "lilac"),
  guest: haKind(HR_INDOORS.guest, "sage"),
  bathroom: haKind(HR_INDOORS.bathroom, "aqua", HA_TILED),
  toilet: haKind(HR_INDOORS.toilet, "mint", HA_TILED),
  laundry: haKind(HR_INDOORS.laundry, "aqua", HA_TILED),
  hall: haKind(HR_INDOORS.hall, "sand", HA_CONCRETE),
  corridor: haKind(HR_INDOORS.corridor, "sage"),
  garage: haKind(HR_SITE.garage, "green", HA_CONCRETE, 640, 452, 280),
  workshop: haKind(HR_INDOORS.workshop, "paper", HA_CONCRETE),
  cellar: haKind(HR_SITE.cellar, "stone", HA_CONCRETE, 575, 517, 280, [[256, 836], [0, 1092]], hrPipes),
  attic: haKind(HR_SITE.attic, "boards", ["#8c5526", "#6b3c1c"], 0, 682, 280),
  facade: haKind(HR_OUTDOORS.facade, "sky", null, 0, 548, 270),
  garden: haKind(HR_OUTDOORS.garden, "sky", null),
  pool: haKind(HR_OUTDOORS.pool, "sky", null),
  terrace: haKind(HR_OUTDOORS.terrace, "sky", null),
  balcony: haKind(HR_OUTDOORS.balcony, "sky", null),
  veranda: haKind(HR_OUTDOORS.veranda, "sky", null),
};
// The sun and the hills an outdoor picture brings: the yard has its own (hmYardSvg)
const HA_SKY = /<g class="h-day"><circle [^>]*r="31"[^>]*\/>.*?<\/g><g class="h-night">.*?<\/g>|<path d="M-540 [^>]*class="h-hill2?"[^>]*\/>/g;
/** A drawing given to a() and l(), painted for the hour and the light. */
export const haDraw = (draw, look) => {
  const art = [], lit = [];
  draw((...x) => art.push(...x), (...x) => lit.push(...x), look);
  return hrPaint(look.open ? art.join("").replace(HA_SKY, "") : art.join(""), lit.join(""), look);
};
// How a picture fits its box: its scale, the part of it seen and where. The whole of it, never cut: a narrow room shows
// more of its wall, a wide one another part of the picture when it has one, else its picture in the middle
const haFit = (k, w, h) => {
  const s = Math.min(h / (k.h + 4), w / k.w);
  const seen = w / s;
  const [from, wide] = (k.more || []).findLast((part) => part[1] <= seen) || [k.x, k.w];
  return { s, from, left: (seen - wide) / 2, wide };
};
/** A room in a box of w × h: the whole of its picture. */
export const haRoom = ({ type, w, h, on, night, open = false, car }) => {
  const k = HA_KINDS[type] || HA_KINDS.living;
  const { s, from, left, wide } = haFit(k, w, h);
  const look = { on, night, open, car };
  const floor = k.floor && !open ? `<rect y="${haR(h - 12 * s)}" width="${w}" height="${haR(12 * s)}" fill="${k.floor[night ? 1 : 0]}"/><rect y="${haR(h - 14 * s)}" width="${w}" height="${haR(2 * s)}" fill="#000" opacity=".12"/>` : "";
  const layer = (draw, x) => `<g transform="scale(${s.toFixed(4)}) translate(${haR(x)} ${haR(h / s - 280)})">${haDraw(draw, look)}</g>`;
  // Cut to its part: the furniture of the others stays out
  const art = k.more ? `<svg x="${haR(left * s)}" width="${haR(wide * s)}" height="${h}" viewBox="0 0 ${haR(wide * s)} ${h}" overflow="hidden">${layer(k.draw, -from)}</svg>` : layer(k.draw, left - from);
  if (open) return art;
  return `${haWall(k.wall, w, h, night)}${floor}${k.back ? layer(k.back, left - from) : ""}${art}`;
};

// ── The pieces the rooms of the house are made of ──
// Small SVG helpers: a room is drawn on a wall of 280 with its floor at the bottom, then scaled into its box
// (house-art.js). `a()` takes what stands in the room, `l()` what lights up, drawn over it.
export const HR_FLOOR = 280;
export const haRng = (s) => () => ((s = (s * 16807) % 2147483647) / 2147483647);
export const haR = (n) => +n.toFixed(1);
export const hrN = (n) => Array.from({ length: n }, (_, i) => i);
const hrAt = (extra) => (extra ? ` ${extra}` : "");
/** A gradient of hrDefs(). */
export const hrU = (k) => `url(#gr-${k})`;
export const hrR = (x, y, w, h, f, r = 0, e = "") => `<rect x="${x}" y="${y}" width="${w}" height="${h}"${r ? ` rx="${r}"` : ""} fill="${f}"${hrAt(e)}/>`;
export const hrC = (x, y, r, f, e = "") => `<circle cx="${x}" cy="${y}" r="${r}" fill="${f}"${hrAt(e)}/>`;
export const hrE = (x, y, a, b, f, e = "") => `<ellipse cx="${x}" cy="${y}" rx="${a}" ry="${b}" fill="${f}"${hrAt(e)}/>`;
export const hrP = (d, f, e = "") => `<path d="${d}" fill="${f}"${hrAt(e)}/>`;
export const hrL = (d, c, w = 2, e = "") => `<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}"${e.includes("linecap") ? "" : ' stroke-linecap="round"'} stroke-linejoin="round"${hrAt(e)}/>`;
export const hrG = (x, y, c, k = 1, rot = 0) => `<g transform="translate(${x} ${y})${rot ? ` rotate(${rot})` : ""}${k !== 1 ? ` scale(${k})` : ""}">${c}</g>`;
export const hrSh = (x, w, y = HR_FLOOR - 1) => hrE(x, y, w, 4, "#000", 'opacity=".2"');
export const hrT = (x, y, t, s, c) => `<text x="${x}" y="${y}" text-anchor="middle" font-size="${s}" font-weight="700" fill="${c}">${t}</text>`;
/** The light around a lamp: hrPaint() leaves it out when the room is dark. */
export const hrHalo = (x, y, k) => hrC(x, y, k, hrU("glow"), 'class="h-glow"');
const HR_COLOURS = {
  wood: ["#d09552", "#8c5526"], wood2: ["#a9683a", "#6b3c1c"], pale: ["#f0d3a4", "#cfa468"], white: ["#ffffff", "#cdd5de"], steel: ["#b4bfca", "#66737f"], dark: ["#465365", "#1a212c"], purple: ["#a862dc", "#672a99"], plum: ["#8641b8", "#4f1f78"],
  pot: ["#ff9450", "#cc4c17"], leaf: ["#86d650", "#3a8729"], leaf2: ["#5fae3c", "#2a6a22"], paint: ["#56cf76", "#098343"], rim: ["#bccad4", "#627281"], blue: ["#5b98f7", "#2152b8"], navy: ["#33507d", "#182a4a"], lamp: ["#ffe894", "#f5a300"], unlit: ["#efe4c8", "#c2ab7c"], red: ["#ff7453", "#c42f12"],
  teal: ["#38d9c3", "#0d8579"], copper: ["#f4ae7c", "#ab5825"], oven: ["#ffc15c", "#dd5518"], kraft: ["#d3a066", "#a87440"], glass: ["#d9f0fd", "#9dcdf0"], green: ["#5cc27f", "#23754a"],
};
/** The gradients used in `svg`, once for the whole drawing. */
export const hrDefs = (svg) =>
  Object.entries(HR_COLOURS)
    .filter(([k]) => svg.includes(`url(#gr-${k})`))
    .map(([k, [from, to]]) => `<linearGradient id="gr-${k}" x1="0" y1="0" x2=".15" y2="1"><stop offset="0" stop-color="${from}"/><stop offset="1" stop-color="${to}"/></linearGradient>`)
    .join("") +
  `<radialGradient id="gr-glow"><stop offset="0" stop-color="#ffd76a" stop-opacity=".85"/><stop offset="1" stop-color="#ffd76a" stop-opacity="0"/></radialGradient><linearGradient id="gr-neon" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a86bff" stop-opacity=".45"/><stop offset="1" stop-color="#a86bff" stop-opacity="0"/></linearGradient>`;
const HR_OUTSIDE = { "h-sky": ["#aedafe", "#14224a"], "h-hill": ["#8ccf6b", "#1f4040"], "h-hill2": ["#5ba83f", "#173230"] };
/** What a room shows by day or by night, its lamps lit or not. `art` and `lit`: what a() and l() were given. */
export const hrPaint = (art, lit, { on, night }) => {
  const lamps = on ? lit : lit.replace(/<circle [^>]*class="h-glow"\/>|<rect [^>]*class="h-glow"\/>/g, "").replaceAll("url(#gr-lamp)", "url(#gr-unlit)").replaceAll('"#fff3c4"', '"#e9dfc6"');
  return (art + lamps)
    .replace(/fill="[^"]*" class="(h-sky|h-hill2?)"/g, (_, k) => `fill="${HR_OUTSIDE[k][night ? 1 : 0]}"`)
    .replace(night ? /<g class="h-day">.*?<\/g>/g : /<g class="h-night">.*?<\/g>/g, "")
    .replaceAll('class="h-glow"', `opacity="${night ? 1 : 0.35}"`)
    .replace(/ class="h-[a-z0-9]+"/g, "")
    .replace(/-?\d+\.\d{3,}/g, (n) => `${+(+n).toFixed(2)}`);
};
export const hrGrain = (x, y, w, h, n = 3, c = "#5b3213") => {
  return hrN(n).map((i) => hrL(`M${x + 4} ${y + h * (i + 1) / (n + 1)}q${w * .25} ${(i % 2 ? -3 : 3)} ${w * .5} 0t${w * .5 - 8} 0`, c, 1, 'opacity=".28"')).join("");
};
export const hrSocket = (x, y = 246) => {
  return hrR(x, y, 15, 15, "#fff", 3, 'stroke="#c6ced6"') + hrC(x + 7.5, y + 7.5, 4.6, "#e3e8ed") + hrC(x + 5.8, y + 7.5, .9, "#59636e") + hrC(x + 9.2, y + 7.5, .9, "#59636e");
};
export const hrBooks = (x, y, items) => {
  let o = "";
  for (const [w, h, c] of items) {
    o += hrR(x, y - h, w, h, c, 1) + hrR(x, y - h + 4, w, 2, "#fff", 0, 'opacity=".55"') + hrR(x, y - 7, w, 1.6, "#000", 0, 'opacity=".25"') + hrR(x + w - 1.4, y - h, 1.4, h, "#000", 0, 'opacity=".18"');
    x += w + .6;
  }
  return o;
};
export const hrFrame = (x, y, w, h, inner, c = "wood") => {
  return hrL(`M${x + w * .3} ${y}L${x + w / 2} ${y - 9}L${x + w * .7} ${y}`, "#7d6a58", 1) + hrR(x + 2, y + 3, w, h, "#000", 2, 'opacity=".16"') + hrR(x, y, w, h, hrU(c), 2) + hrR(x + 4, y + 4, w - 8, h - 8, "#fffaf0") + hrG(x + 7, y + 7, inner);
};
export const hrWindow = (x, y, w, h, bars = true, sill = true) => {
  let o = hrR(x - 6, y - 6, w + 12, h + 12, hrU("white"), 4) + hrR(x, y, w, h, "#aedafe", 0, 'class="h-sky"');
  o += `<g class="h-day">${hrC(x + w * .76, y + h * .24, h * .09, "#ffc02e")}${hrE(x + w * .3, y + h * .26, w * .13, h * .05, "#fff")}${hrE(x + w * .38, y + h * .22, w * .09, h * .05, "#fff")}</g>`;
  o += `<g class="h-night">${hrC(x + w * .74, y + h * .24, h * .085, "#fff4c9")}` + [[.12, .16], [.3, .34], [.45, .12], [.56, .38], [.9, .44], [.2, .5]].map(([a, b]) => hrC(x + w * a, y + h * b, 1.1, "#fff")).join("") + "</g>";
  o += hrP(`M${x} ${y + h}v${-h * .3}q${w * .22} ${-h * .2} ${w * .5} ${-h * .04}t${w * .5} ${-h * .06}V${y + h}z`, "#8ccf6b", 'class="h-hill"') + hrP(`M${x} ${y + h}v${-h * .14}q${w * .3} ${-h * .12} ${w * .6} 0t${w * .4} ${-h * .02}V${y + h}z`, "#5ba83f", 'class="h-hill2"');
  if (bars) {
    o += hrR(x + w / 2 - 2, y, 4, h, "#fff") + hrR(x, y + h * .42, w, 3, "#fff");
  }
  o += hrP(`M${x + 6} ${y + h - 6}L${x + w * .36} ${y + 6}h${w * .09}L${x + w * .16} ${y + h - 6}z`, "#fff", 'opacity=".22"');
  if (sill) {
    o += hrR(x - 11, y + h + 5, w + 22, 7, hrU("white"), 2) + hrR(x - 11, y + h + 11, w + 22, 2, "#000", 0, 'opacity=".14"');
  }
  return o;
};
export const hrCurtain = (x, y, w, h, c, d, flip = false) => {
  const n = 4;
  const s = w / n;
  let o = hrP(`M0 0H${w}` + `Q${w * .98} ${h * .5} ${w * .72} ${h}H0z`, c);
  o += hrN(n).map((i) => hrP(`M${i * s + s * .55} 0h${s * .4}Q${(i * s + s * .7) * .95} ${h * .5} ${(i * s + s * .6) * .74} ${h}h${-s * .3}Q${(i * s + s * .45) * .95} ${h * .5} ${i * s + s * .55} 0z`, d, 'opacity=".55"')).join("");
  o += hrL(`M0 ${h * .62}q${w * .4} 9 ${w * .84} -2`, "#ffe0a0", 3);
  return `<g transform="translate(${x} ${y})` + (flip ? " scale(-1 1)" : "") + `">${o}</g>`;
};
export const hrRod = (x, y, w) => {
  return hrR(x, y, w, 4, "#7b4a22", 2) + hrC(x, y + 2, 5, "#a9683a") + hrC(x + w, y + 2, 5, "#a9683a");
};
export const hrPot = (x, w, h, y = HR_FLOOR, saucer = true) => {
  return (saucer ? hrE(x, y - 2, w * .62, 4, "#a5441a") : "") + hrP(`M${x - w / 2} ${y - h}h${w}l${-w * .13} ${h - 3}h${-w * .74}z`, hrU("pot")) + hrR(x - w * .56, y - h - 4, w * 1.12, 10, hrU("pot"), 3) + hrR(x - w * .5, y - h + 6, w, 2, "#000", 0, 'opacity=".15"') + hrP(`M${x - w * .36} ${y - h + 10}l${w * .06} ${h - 18}`, "none", 'stroke="#fff" stroke-width="3" opacity=".25" stroke-linecap="round"') + hrE(x, y - h - 3, w * .46, 3, "#4a2a16");
};
export const hrLeafy = (x, y, n, h, s) => {
  let o = hrL(`M${x} ${y}q-6 ${-h * .5} 0 ${-h}`, "#3b7426", 3.5);
  for (const i of hrN(n)) {
    const yy = y - h * (i + .6) / n;
    const d = (i % 2 ? 1 : -1);
    const q = s * (1 - i / n * .35);
    o += `<g transform="translate(${x} ${yy}) scale(${d} 1) rotate(-22)">` + hrP(`M0 0C${q * .25} ${-q * .5} ${q * .85} ${-q * .42} ${q} 0C${q * .75} ${q * .3} ${q * .25} ${q * .28} 0 0z`, hrU((i % 3 ? "leaf" : "leaf2"))) + hrL(`M2 0H${q * .88}M${q * .3} 0l${q * .14} ${-q * .2}M${q * .52} 0l${q * .14} ${-q * .18}M${q * .4} 0l${q * .14} ${q * .13}`, "#d7f3b8", 1, 'opacity=".6"') + "</g>";
  }
  return o;
};
export const hrCat = (x, y, c = "#f0a04b", d = "#c9742a", flip = false) => {
  let o = hrL("M22 -6q20 2 17 -16q-2 -9 -9 -8", c, 7) + hrP("M-18 0q-6 -30 10 -36h12q22 6 20 36z", c) + hrP("M-13 0q-2 -16 8 -20q10 4 8 20z", "#ffe3bd") + hrC(-7, -42, 13, c) + hrP("M-19 -47l-1 -14l10 6zM5 -47l1 -14l-10 6z", c) + hrP("M-17 -49l-1 -7l5 3zM3 -49l1 -7l-5 3z", "#ffc9a5");
  o += hrL("M8 -28q7 2 10 7M10 -20q6 2 8 6M-12 -54l2 5M-7 -55v5M-2 -54l-2 5", d, 2.2) + hrE(-12, -43, 1.9, 2.6, "#243018") + hrE(-2, -43, 1.9, 2.6, "#243018") + hrP("M-9 -38h4l-2 2.500z", "#d9694f") + hrL("M-16 -37l-9 -1M-16 -35l-8 3M2 -37l9 -1M2 -35l8 3", "#fff", .8) + hrE(-11, -1, 6, 3.5, "#ffe3bd") + hrE(1, -1, 6, 3.5, "#ffe3bd");
  return `<g transform="translate(${x} ${y})` + (flip ? " scale(-1 1)" : "") + `">${o}</g>`;
};
export const hrBox = (x, y, w, h, label = null) => {
  return hrR(x, y, w, h, hrU("kraft"), 2) + hrR(x, y, w, 5, "#fff", 0, 'opacity=".2"') + hrR(x + w / 2 - 6, y, 12, h * .55, "#ecd3a8") + hrR(x + w / 2 - 6, y, 12, 2, "#fff") + hrP(`M${x + w - 3} ${y}v${h}h3v${-h}z`, "#000", 'opacity=".12"') + hrL(`M${x + 7} ${y + h - 8}h10M${x + 7} ${y + h - 12}h6`, "#7a5128", 1.4) + (label ? hrT(x + w * .74, y + h - 8, label, 8, "#6b4320") : "") + hrL(`M${x + w - 16} ${y + 12}v8M${x + w - 19} ${y + 15}l3 -4l3 4`, "#7a5128", 1.4);
};
export const hrJar = (x, y, w, h, c) => {
  return hrR(x, y - h, w, h, "#e8f4fb", 3, 'opacity=".85"') + hrR(x + 1.5, y - h * .68, w - 3, h * .64, c, 2) + hrR(x - 1, y - h - 4, w + 2, 6, hrU("wood2"), 2) + hrR(x + 3, y - h + 4, 2, h - 9, "#fff", 1, 'opacity=".7"');
};
export const hrScrew = (...pts) => {
  return pts.map(([x, y]) => hrC(x, y, 1.6, "#8b97a3") + hrL(`M${x - 1} ${y}h2`, "#56616c", .6)).join("");
};

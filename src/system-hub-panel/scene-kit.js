// ── The headers' scenes: what they are drawn with ──
// Short names, kept inside one function: every module of the panel shares one scope. Each scene is drawn in 0-560 × 0-90
// (the floor from y = 80), its backdrop and floor in 0-900 × 0-90. Gradients, patterns and clips need ids: `reset` gives
// them the same ones at each drawing of a scene.
import { shEsc } from "./core.js";
import { SH_SCENE_ICONS } from "./scene-icons.js";

export var SH_KIT = (() => {
  let prefix = 'sk';
  let count = 0;
  const reset = (name) => {
    prefix = `sk-${name}-`;
    count = 0;
  };
  const uid = () => `${prefix}${count++}_`;
  const D = (s) => `<defs>${s}</defs>`;
  const lg=(id,a,b,h)=>`<linearGradient id="${id}" x1="0" y1="0" x2="${h?1:0}" y2="${h?0:1}"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></linearGradient>`;
  const house=(x,y,s,o={})=>{const u=uid(),n=o.n,lit=o.lit??true,R=o.roof??(n?["#b8461c","#93300f"]:["#ff6a2a","#f6461a"]);
   const g=(k,a,b,h)=>lg(u+k,a,b,h);
   const W=n?["#2a4666","#2c3e56"]:["#3f6790","#48607f"],V=n?["#233b58","#26374d"]:["#375a80","#405874"];
   const win=(x0,w)=>{const p=(w-40)/2;return `<rect x="${x0}" y="412" width="${w}" height="138" rx="4" fill="${n?"#7a4b0b":"#a5680f"}"/><rect x="${x0+12}" y="423" width="${p}" height="118" fill="url(#${u}g)"/><rect x="${x0+28+p}" y="423" width="${p}" height="118" fill="url(#${u}g)"/><path d="M${x0+12} 482H${x0+w-12}" stroke="${n?"#7a4b0b":"#a5680f"}" stroke-width="5"/><path d="M${x0+24} 536L${x0+p} 440M${x0+40+p} 536L${x0+w-22} 440" stroke="#fff" stroke-width="9" opacity="${lit?.4:.18}"/>`};
   let pv="";const cell=(a,b,w,h,f,st)=>{const k=60/103;return `<path d="M${a} ${b}h${w}l${(h*k).toFixed(1)} ${h}h${-w}Z" fill="${f}" stroke="${st}" stroke-width="5"/>`};
   const st=n?"#5b7fc0":"#cfe0ff";
   if(o.pv!==0)pv=[756,820,948,1012].map(a=>cell(a,197,62,103,`url(#${u}p)`,st)).join("")+`<path d="M786 249H913M978 249H1105" stroke="${st}" stroke-width="4"/>`;
   const edge=o.edge??(n?"#d0662f":"#ff9a4a"),low=o.low??(n?"#7a270b":"#dd3a10");
   const door=o.open?`<path d="M880 414H1010V668H880Z" fill="#ffdf8a"/><path d="M880 414L930 440V690L880 668Z" fill="url(#${u}d)"/><circle cx="921" cy="560" r="7" fill="#e6c25a"/>`:`<path d="M880 414H1010V668H880Z" fill="#1b3350"/><rect x="882" y="420" width="112" height="250" fill="url(#${u}d)"/><rect x="917" y="465" width="42" height="44" fill="${lit?"#ffe680":"#8fb0c0"}"/><circle cx="894" cy="556" r="8" fill="#e6c25a"/>`;
   return D(g("w",...W)+g("v",...V)+g("r",...R)+g("p",...(n?["#1a3f88","#12306c"]:["#1f63dc","#1450bd"]))+g("c",...(n?["#666c76","#858b95"]:["#8f8f8f","#b9b9b9"]),1)+g("g",...(lit?["#fff0a0","#ffd94a"]:n?["#33475e","#22334a"]:["#cfe6f5","#93bfdf"]))+g("d",...(n?["#0f9c86","#0a7f6d"]:["#17d0b4","#0bb79c"])))+
   `<g transform="translate(${(x-863*s).toFixed(2)} ${(y-690*s).toFixed(2)}) scale(${s})"><ellipse cx="863" cy="692" rx="470" ry="16" fill="#0b2239" opacity=".22"/><path d="M445 350L638 190L820 350V690H445Z" fill="url(#${u}w)"/><path d="M820 345H1285V690H820Z" fill="url(#${u}v)"/><path d="M820 345H1285V378H820Z" fill="#0c1f38" opacity=".3"/><path d="M445 420h375M445 480h375M445 560h375M445 620h375M820 420h465M820 560h465M820 620h465" stroke="#0c1f38" stroke-width="3" opacity=".13"/><path d="M676 82H772V190H730L676 160Z" fill="url(#${u}c)"/><rect x="661" y="45" width="126" height="38" rx="7" fill="${n?"#767c86":"#a6a6a6"}"/><path d="M638 160H1085L1312 345V356H832Z" fill="url(#${u}r)"/><path d="M700 212h440M765 270h447M812 322h465" stroke="#5c1500" stroke-width="3" opacity=".14"/><path d="M830 342H1312V357H830Z" fill="${low}"/><path d="M414 345L638 163L834 340V357H820L638 197L446 357H414Z" fill="url(#${u}r)"/><path d="M416 344L638 164L832 341" stroke="${edge}" stroke-width="6" fill="none"/>${pv}<circle cx="638" cy="286" r="25" fill="${lit?"#ffe27a":"#17304f"}" stroke="#5a7796" stroke-width="5"/>${win(531,210)}${win(1057,178)}${door}<rect x="855" y="669" width="177" height="21" rx="3" fill="#8593a3"/></g>`+(n&&lit?`<radialGradient id="${u}h"><stop offset="0" stop-color="#ffd45a" stop-opacity=".38"/><stop offset="1" stop-color="#ffd45a" stop-opacity="0"/></radialGradient><ellipse cx="${x-230*s}" cy="${y-205*s}" rx="${250*s}" ry="${200*s}" fill="url(#${u}h)"/><ellipse cx="${x+285*s}" cy="${y-205*s}" rx="${230*s}" ry="${200*s}" fill="url(#${u}h)"/>`:"")};
  const cloud=(x,y,s,t="day",op=1)=>{const u=uid(),T={day:["#ffffff","#cfe1f2","#b7cfe6"],night:["#5a6f92","#36486a","#2c3c5b"],rain:["#9aa8b8","#66778c","#55657a"],rainn:["#4a5a72","#2f3d54","#263247"],warm:["#fffaf0","#ffd9b0","#f3bf92"],green:["#fff","#cfe9dc","#b5d8c6"]}[t];
   return `<g transform="translate(${x} ${y}) scale(${s})" opacity="${op}"><defs><linearGradient id="${u}" gradientUnits="userSpaceOnUse" x1="0" y1="-20" x2="0" y2="8"><stop offset="0" stop-color="${T[0]}"/><stop offset=".45" stop-color="${T[0]}"/><stop offset="1" stop-color="${T[1]}"/></linearGradient></defs><g fill="url(#${u})"><circle cx="-17" cy="0" r="7.5"/><circle cx="-8" cy="-7" r="9.5"/><circle cx="5" cy="-10" r="12"/><circle cx="17" cy="-3" r="9"/><circle cx="25" cy="2" r="5.6"/><rect x="-25" y="-2" width="56" height="9.6" rx="4.8"/></g><path d="M-15 -6a9 9 0 0 1 9 -7M-1 -17a11 11 0 0 1 9 -2.4" stroke="#fff" stroke-width="1.6" stroke-linecap="round" fill="none" opacity="${t==="day"?1:.22}"/><path d="M-7 3a7 7 0 0 1 9 -5M9 4a8 8 0 0 1 9 -6" stroke="${T[2]}" stroke-width="1.5" stroke-linecap="round" fill="none" opacity=".75"/></g>`};
  const sun=(x,y,r=7.5,k="#ffb400")=>{const u=uid();return D(`<radialGradient id="${u}"><stop offset="0" stop-color="#ffdf70" stop-opacity=".75"/><stop offset=".4" stop-color="#ffdf70" stop-opacity=".3"/><stop offset="1" stop-color="#ffdf70" stop-opacity="0"/></radialGradient><radialGradient id="${u}b" cx=".38" cy=".35"><stop offset="0" stop-color="#fff3ad"/><stop offset="1" stop-color="${k}"/></radialGradient>`)+`<circle cx="${x}" cy="${y}" r="${r*3}" fill="url(#${u})"/><circle cx="${x}" cy="${y}" r="${r}" fill="url(#${u}b)"/>`};
  const moon=(x,y,r=6.5)=>{const u=uid();return D(`<radialGradient id="${u}"><stop offset="0" stop-color="#dfe8ff" stop-opacity=".4"/><stop offset="1" stop-color="#dfe8ff" stop-opacity="0"/></radialGradient>`)+`<circle cx="${x}" cy="${y}" r="${r*3}" fill="url(#${u})"/><circle cx="${x}" cy="${y}" r="${r}" fill="#f1ecd2"/><g fill="#d6cfae" opacity=".8"><circle cx="${x-2}" cy="${y-1.5}" r="${r*.24}"/><circle cx="${x+2.2}" cy="${y+1.4}" r="${r*.3}"/><circle cx="${x-.6}" cy="${y+3.4}" r="${r*.15}"/></g>`};
  const tree=(x,y,s,n)=>{const u=uid();return D(lg(u,...(n?["#3c6b45","#234a35"]:["#a8cf3f","#6fae28"])))+`<g transform="translate(${x} ${y}) scale(${s})"><ellipse cx="0" cy="0" rx="13" ry="2" fill="#0b2239" opacity=".2"/><path d="M-1.8 0L-1.2 -17H1.2L1.8 0Z" fill="${n?"#4a3020":"#6e4027"}"/><g fill="url(#${u})"><circle cx="-8" cy="-22" r="8"/><circle cx="8" cy="-21" r="8.5"/><circle cx="-4" cy="-31" r="9"/><circle cx="6" cy="-32" r="8"/><circle cx="0" cy="-24" r="9"/></g><path d="M0 -14V-28M0 -20L-5 -25M0 -22L5 -27" stroke="${n?"#4a3020":"#6e4027"}" stroke-width="1.3" stroke-linecap="round"/><g fill="none" stroke="${n?"#5c8f60":"#d3ea7a"}" stroke-width="1.2" stroke-linecap="round" opacity=".8"><path d="M-10 -34a7 7 0 0 1 5 -4.500M3 -38a6 6 0 0 1 6 0M-14 -25a6 6 0 0 1 2 -3"/></g></g>`};
  const bush=(x,y,s,n)=>{const u=uid();return D(lg(u,...(n?["#35633f","#204632"]:["#8cc63a","#5a9e24"])))+`<g transform="translate(${x} ${y}) scale(${s})" fill="url(#${u})"><circle cx="-6" cy="-3.500" r="4.500"/><circle cx="0" cy="-6" r="5.500"/><circle cx="6.500" cy="-4" r="5"/><rect x="-10.500" y="-4" width="22" height="4" rx="2"/></g>`};
  const flowers=(L,n)=>L.map(([x,y,c])=>`<path d="M${x} ${y}v-4" stroke="${n?"#3d7a55":"#4d9438"}" stroke-width=".8"/><circle cx="${x}" cy="${y-4.600}" r="1.500" fill="${c}" opacity="${n?.6:1}"/><circle cx="${x}" cy="${y-4.600}" r=".55" fill="#fff3b0"/>`).join("");
  const plant=(x,y,s,n)=>`<g transform="translate(${x} ${y}) scale(${s})"><path d="M0 -10Q-9 -16 -10 -27Q-1 -22 0 -10M0 -10Q9 -15 11 -25Q2 -21 0 -10M0 -10Q-3 -22 1 -33Q5 -22 0 -10M0 -10Q-10 -10 -14 -17Q-5 -18 0 -10M0 -10Q9 -9 14 -15Q6 -17 0 -10" fill="${n?"#2f7a4e":"#4aa564"}"/><path d="M0 -10Q-5 -18 -9 -25M0 -10Q5 -17 10 -24M0 -10Q0 -22 1 -31" stroke="${n?"#235e3b":"#2f8048"}" stroke-width=".8" fill="none"/><path d="M-7 -11H7L5 0H-5Z" fill="${n?"#8a4a2c":"#d0744a"}"/><rect x="-8" y="-13" width="16" height="3.200" rx="1" fill="${n?"#9b5635":"#e08a5e"}"/></g>`;
  const sofa=(x,y,s,n,c)=>{const u=uid(),[a,b,d]=c;return D(lg(u,a,b))+`<g transform="translate(${x} ${y}) scale(${s})"><ellipse cx="35" cy="0" rx="38" ry="2" fill="#000" opacity=".16"/><path d="M8 -4v4M62 -4v4" stroke="${n?"#3c2b20":"#7a5438"}" stroke-width="2.600" stroke-linecap="round"/><path d="M8 -28Q8 -33 13 -33H57Q62 -33 62 -28V-10H8Z" fill="url(#${u})"/><path d="M35 -32V-15" stroke="${d}" stroke-width="1"/><rect x="8" y="-17" width="54" height="10" rx="2.500" fill="${a}"/><path d="M35 -17v10M10 -7.500H60" stroke="${d}" stroke-width="1"/><path d="M0 -18Q0 -23 5 -23Q10 -23 10 -18V-4H2Q0 -4 0 -6ZM60 -18Q60 -23 65 -23Q70 -23 70 -18V-6Q70 -4 68 -4H60Z" fill="url(#${u})" stroke="${d}" stroke-width=".7"/><rect x="13" y="-28" width="13" height="12" rx="2.500" fill="#ffd166" transform="rotate(-8 19 -22)" opacity="${n?.75:1}"/></g>`};
  const TONE = { good: "#2f9e44", warn: "#f08c00", bad: "#e03131", info: "#1c7ed6", idle: "#7b8794" };
  const BW = 900;
  const R = (x, y, w, h, f, rx = 0, a = "") => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${f}"${rx ? ` rx="${rx}"` : ""} ${a}/>`;
  const C = (x, y, r, f, a = "") => `<circle cx="${x}" cy="${y}" r="${r}" fill="${f}" ${a}/>`;
  const F = (d, f, a = "") => `<path d="${d}" fill="${f}" ${a}/>`;
  const L = (d, s, w = 1.4, a = "") => `<path d="${d}" stroke="${s}" stroke-width="${w}" fill="none" stroke-linecap="round" stroke-linejoin="round" ${a}/>`;
  const T = (x, y, s, f, t, a = "") => `<text x="${x}" y="${y}" font-size="${s}" font-weight="700" fill="${f}" text-anchor="middle" ${a}>${t}</text>`;
  const G = (x, y, s, c, o = "") => `<g transform="translate(${x} ${y}) scale(${s})" ${o}>${c}</g>`;
  const A = (cls, c) => `<g class="${cls}">${c}</g>`;
  const led = (x, y, c, cls = "", r = 1.5) => `<circle class="${cls}" cx="${x}" cy="${y}" r="${r}" fill="${c}"/>`;
  const grad = (a, b, h) => { const u = uid(); return [D(lg(u, a, b, h)), `url(#${u})`]; };
  const glow = (x, y, rx, ry, c, o = 0.5) => { const u = uid(); return `<defs><radialGradient id="${u}"><stop offset="0" stop-color="${c}" stop-opacity="${o}"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient></defs><ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="url(#${u})"/>`; };
  const shade = (x, y, rx) => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="1.8" fill="#0b1d33" opacity=".2"/>`;

  // A status badge set in the scene: a tick, an exclamation mark, a cross, or a short text
    const mark = (x, y, t, txt, r = 7) => `<g transform="translate(${x} ${y})"><g class="${t === "good" ? "" : "sk-pulse"}"><circle r="${r + 1.6}" fill="#fff"/><circle r="${r}" fill="${TONE[t]}"/>${txt ? T(0, r * (String(txt).length > 2 ? 0.3 : 0.42), r * (String(txt).length > 2 ? 0.85 : 1.2), "#fff", txt) : t === "good" ? L("M-3 .2l2.2 2.300l4.200 -4.800", "#fff", 1.9) : t === "bad" ? L("M-2.700 -2.700l5.400 5.400M2.700 -2.700l-5.400 5.400", "#fff", 1.9) : L("M0 -3.600V.8M0 3.500v.1", "#fff", 2)}</g></g>`;

  // Backdrops and floors, 0-900 wide
    const sky = (a, b) => { const [d, f] = grad(a, b); return d + R(0, 0, BW, 81, f); };
  const hillsW = (n, a, b) => F("M0 70Q90 56 190 64T380 54T560 60T900 50V81H0Z", a ?? (n ? "#214454" : "#bfe3b4")) + F("M0 77Q120 66 260 72T500 66T900 70V81H0Z", b ?? (n ? "#22503d" : "#8fcb70"));
  const starsW = `<g fill="#fff" opacity=".8">${[[210,12],[262,30],[318,9],[352,24],[398,7],[440,20],[486,10],[530,28],[572,8],[618,18],[660,6],[706,22],[742,11],[120,8],[60,20]].map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="${0.6 + (i % 3) * 0.2}"/>`).join("")}</g>`;
  const GOOD = TONE.good;
  const ok = t => t === "good" || t === "info" || t === "idle";
  // A text of the scene: an escaped value of the state, cut to what its place holds
  const say = (v, max) => { const s = String(v ?? ""); return shEsc(s.length > max ? `${s.slice(0, max - 1)}…` : s); };
  const tally = (v) => (v > 99 ? "99+" : v || "");
  // An icon, centred
  const PAL = { // wall: day top, bottom, night top, bottom; floor: day, night
    sys: ["#eaf3fe", "#c9e0f9", "#1a2840", "#101a2c", "#6aa5e6", "#2f5c92", "#1c7ed6"],
    sec: ["#fdeff0", "#f9d5d8", "#30202b", "#20151d", "#e3929b", "#7a3b47", "#e03131"],
    rel: ["#fff6e3", "#fce4b8", "#2f271b", "#1e1810", "#e6b45c", "#7d5c26", "#f08c00"],
    mnt: ["#e5f9f4", "#c4eee2", "#16332f", "#0e211f", "#53c8b2", "#256f63", "#0ca678"],
    dev: ["#f0f9e6", "#d5edbc", "#20301d", "#151f13", "#8cc55e", "#436d2c", "#5c940d"],
    set: ["#f3f1fd", "#ddd7f7", "#26213d", "#181528", "#a294e4", "#544a8c", "#7048e8"] };
  const room = g => n => { const p = PAL[g], [d, f] = grad(n ? p[2] : p[0], n ? p[3] : p[1]); return d + R(0, 0, BW, 81, f) + R(0, 60, BW, 20, "#fff", 0, `opacity="${n ? 0.04 : 0.4}"`) + R(0, 80, BW, 10, n ? p[5] : p[4]) + R(0, 80, BW, 1.6, "#000", 0, 'opacity=".16"'); };
  const outside = (n, t) => (n ? sky("#14233f", "#33507a") + starsW : sky(...(ok(t) ? ["#a6d8f8", "#eaf7fe"] : t === "warn" ? ["#bccddd", "#fbead0"] : ["#7f8da1", "#c6ccd6"]))) + hillsW(n) + R(0, 80, BW, 10, n ? "#2b5a38" : "#69b84a") + R(0, 80, BW, 1.6, "#000", 0, 'opacity=".16"');
  const I = (m, x, y, s, c, a = "") => `<path transform="translate(${x - s / 2} ${y - s / 2}) scale(${s / 24})" d="${SH_SCENE_ICONS[m]}" fill="${c}" ${a}/>`;
  // Colours of the objects, light and dark
  const colors = n => ({ card: n ? "#2b3850" : "#ffffff", edge: n ? "#50617f" : "#c5d0dd", line: n ? "#61738f" : "#cfd8e3", ink: n ? "#dfe7f2" : "#33445c", scr: n ? "#0c1420" : "#1b2738", metal: n ? "#8593a9" : "#e6ebf1", metal2: n ? "#5d6b82" : "#b3bfcd", wood: n ? "#7a5a3c" : "#c98f55", wood2: n ? "#533b26" : "#9c6a3a", good: n ? "#3fbf62" : GOOD });
  const card = (n, x, y, w, h, r = 5, e) => { const p = colors(n); return R(x + 1, y + 2, w, h, "#0b1d33", r, 'opacity=".12"') + R(x, y, w, h, p.card, r, `stroke="${e || p.edge}" stroke-width="${e ? 2 : 1}"`); };
  const table = (n, x, w, y = 62) => { const p = colors(n); return shade(x + w / 2, 80, w / 2) + R(x + 9, y + 4, 5, 76 - y, p.wood2) + R(x + w - 14, y + 4, 5, 76 - y, p.wood2) + R(x, y, w, 5, p.wood, 2); };
  const potted = (n, x, k = 1.25) => G(x, 80, k, K.plant(0, 0, 1, n));
  const bars = (x, y, rows, w, c) => rows.map((r, i) => R(x, y + i * 6, w * r, 2.6, c, 1.3)).join("");
  const ring = (x, y, r, v, c, w, bg) => { const l = 2 * Math.PI * r; return C(x, y, r, "none", `stroke="${bg}" stroke-width="${w}"`) + `<circle cx="${x}" cy="${y}" r="${r}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-dasharray="${(l * v / 100).toFixed(1)} ${l.toFixed(1)}" transform="rotate(-90 ${x} ${y})"/>`; };
  const mono = 'font-family="Roboto Mono,monospace"';
  const cal = (n, x, y, w, h, txt, c, icon) => { const p = colors(n), m = y + 15 + (h - 15) / 2; return card(n, x, y, w, h, 4) + F(`M${x} ${y + 15}V${y + 4}a4 4 0 0 1 4 -4H${x + w - 4}a4 4 0 0 1 4 4V${y + 15}Z`, c) + [0.27, 0.73].map(k => R(x + w * k - 1.5, y - 3, 3, 8, p.ink, 1.5)).join("") + (txt ? T(x + w / 2, m + (h - 15) * 0.22, (h - 15) * (String(txt).length > 2 ? 0.45 : 0.62), p.ink, txt) : I(icon, x + w / 2, m, (h - 15) * 0.7, c)); };
  const server = (n, x, y, w, h, u, c, bad) => { const p = colors(n), s = h / u; return shade(x + w / 2, 80, w * 0.56) + R(x, y, w, h, n ? "#33425a" : "#4c607d", 5) + Array.from({ length: u }, (_, i) => R(x + 4, y + 3 + i * (s - 0.6), w - 8, s - 4, n ? "#1b2638" : "#2a3a52", 2.5) + [0, 1, 2, 3].map(k => R(x + 9 + k * 5, y + 3 + i * (s - 0.6) + (s - 4) / 2 - 2.5, 2.6, 5, n ? "#46587a" : "#5e769a", 1)).join("") + led(x + w - 11, y + 3 + i * (s - 0.6) + (s - 4) / 2, i === 1 && bad ? c : "#5fe08a", i === 0 || (i === 1 && bad) ? "sk-blink" : "", 2.2)).join(""); };
  const dials = { good: [22, 48, 45, 39], warn: [38, 82, 55, 61], bad: [96, 88, 91, 62] };
  const K = { lg, D, uid, house, cloud, sun, moon, tree, bush, flowers, plant, sofa };
  return { reset, K, TONE, GOOD, R, C, F, L, T, G, A, led, grad, glow, shade, mark, sky, hillsW, starsW, ok, say, tally, I, room, outside, colors, card, table, plant: potted, bars, ring, cal, server, mono };
})();

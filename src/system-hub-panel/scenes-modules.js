// ── The headers' scenes: Reliability, Maintenance, Devices, YAML and Settings ──
import { shEsc } from "./core.js";
import { SH_KIT } from "./scene-kit.js";

export var SH_SCENES_MODULES = (({ K, TONE, R, C, F, L, T, G, A, led, grad, glow, shade, mark, sky, wallpaper, skirt, hillsW, starsW }) => {
  const GOOD = TONE.good; const ok = t => t === "good" || t === "info" || t === "idle"; const dn = n => (n ? "night" : "day");
  const S = {};
  // A text of the scene: an escaped value of the state, cut to what its place holds
  const say = (v, max) => { const s = String(v ?? ""); return shEsc(s.length > max ? `${s.slice(0, max - 1)}…` : s); };
  const count = (v) => (v > 99 ? "99+" : v || "");
  // ── Logs: the detective's office ──
  S.logs = { bg: n => wallpaper(...(n ? ["#2b2d2a", "#1b1d1b"] : ["#e6ebdf", "#cbd5bf"]), "stripe", n) + skirt(n), fl: "wood", f: (n, t, x) => {
    const c = TONE[t], s = [], w = n ? "#6b4d33" : "#a8744a", wd = n ? "#46301f" : "#7c5231";
    // The filing cabinet
    s.push(shade(88, 80, 24), R(68, 26, 38, 54, n ? "#4d5a52" : "#7f958a", 2), [0, 1, 2].map(i => R(71, 29 + i * 17, 32, 14.5, n ? "#5d6c63" : "#9bb0a4", 1) + R(80, 33 + i * 17, 14, 4, "#fff", 0.6) + R(83, 39.5 + i * 17, 8, 1.8, "#33423a", 0.9)).join(""), R(72, 17, 26, 9, n ? "#9a8058" : "#d9b683", 1), L("M76 17v-3h5v3M84 17v-4h6v4", "#fff", 1.8));
    // The cork board
    s.push(R(120, 2, 180, 54, wd, 2), R(123.5, 5.5, 173, 47, n ? "#8a6540" : "#d6a268", 1), Array.from({ length: 34 }, (_, i) => C(128 + (i * 47) % 166, 9 + (i * 29) % 41, 0.8, "#7a4f28", 'opacity=".4"')).join(""));
    const note = (x, y, r, k, lines, w2 = 25, h = 19) => `<g transform="rotate(${r} ${x + w2 / 2} ${y + h / 2})">${R(x + 0.8, y + 1.2, w2, h, "#000", 0.6, 'opacity=".2"')}${R(x, y, w2, h, k, 0.6)}${lines}${C(x + w2 / 2, y + 1.6, 1.9, "#e03131")}</g>`;
    const ln = (x, y, w2, k = "#8b98a8") => L([0, 1, 2].map(i => `M${x + 3} ${y + 7 + i * 4}h${w2 - [6, 10, 8][i]}`).join(""), k, 1.3);
    s.push(note(130, 9, -5, "#fff", ln(130, 9, 25)), note(130, 32, 4, "#fff2a8", ln(130, 32, 25, "#b99a2e")), note(170, 20, 2, "#fff", R(172, 24, 27, 14, "#0e1826", 0.6) + L("M175 28h12M175 31.500h18M175 35h9", ok(t) ? "#8fd6a4" : "#ff8a8a", 1.3), 31, 22), note(214, 8, 5, "#cfe8ff", ln(214, 8, 25, "#4f86b8")), note(214, 33, -4, "#fff", ln(214, 33, 25)), note(256, 14, -3, "#fff", L("M260 33v-6M265 33v-10M270 33v-5M275 33v-13M280 33v-8", ok(t) ? "#2f9e44" : c, 2.6), 31, 24));
    s.push(L("M143 11L186 22L227 10M143 34L186 22L227 35M227 10L272 16L227 35", "#d7263d", 1.2));
    if (!ok(t)) s.push(A("sk-glow", L("M166 32a20 15 0 1 1 6 11", c, 2.6)), mark(292, 9, t));
    else s.push(mark(292, 9, "good"));
    // The desk, the lamp, the typewriter, the magnifier
    s.push(R(124, 64, 254, 4.5, w, 1.5), L("M132 68V80M370 68V80", wd, 4), R(330, 68, 34, 12, wd, 1), R(341, 72, 12, 2, "#e2b65b", 1));
    s.push(R(196, 57, 40, 3, "#fff", 1), R(194, 60.5, 44, 3.4, n ? "#cfd7e0" : "#eef2f6", 1));
    s.push(F("M312 64L316 52H346L350 64Z", n ? "#2f3b4c" : "#44566d"), R(315, 47, 32, 7, "#1f2938", 2), F("M320 48V30H342V48Z", "#fff"), L("M324 35h13M324 39h14M324 43h8", ok(t) ? "#8b98a8" : c, 1.4), [0, 1, 2, 3, 4].map(i => C(320 + i * 5.4, 58.5, 1.5, "#dfe6ee")).join(""));
    s.push(L("M362 64V44L376 30", "#c4761d", 2.4), F("M368 24L386 36L378 42Q366 40 364 31Z", "#e8890c"), A("sk-glow", glow(364, 52, 34, 26, "#ffd873", n ? 0.6 : 0.4)), R(355, 61.6, 14, 2.6, "#c4761d", 1));
    s.push(`<g transform="rotate(-32 262 54)">${C(262, 50, 10, "#bfe3f7", 'opacity=".55"')}${C(262, 50, 10, "none", 'stroke="#33415a" stroke-width="2.600"')}${L("M256 46a7 7 0 0 1 6 -3.500", "#fff", 1.6)}${R(260, 60.5, 4, 15, "#7c4a26", 2)}</g>`);
    return s.join("");
  }};
  // ── Sentinel: the guard dog ──
  S.watchdog = { bg: n => (n ? sky("#14223f", "#36557f") + starsW : sky("#a4dcf6", "#f3fbf2")) + hillsW(n), fl: "grass", f: (n, t, x) => {
    const c = TONE[t], s = [];
    s.push(n ? K.moon(80, 17, 6) : K.sun(80, 18, 7), A("sk-drift", K.cloud(120, 20, 0.6, dn(n)) + K.cloud(290, 15, 0.7, dn(n))));
    const fc = n ? "#8c96a6" : "#fff", fe = n ? "#5d6777" : "#cfd9e2"; s.push(R(56, 58, 344, 3.4, fc), R(56, 69, 344, 3.4, fc), Array.from({ length: 25 }, (_, i) => F(`M${58 + i * 14} 80V54L${61.5 + i * 14} 50L${65 + i * 14} 54V80Z`, fc, `stroke="${fe}" stroke-width=".6"`)).join(""));
    s.push(K.tree(78, 80, 1.2, n));
    // The kennel
    const [d, f] = grad(...(n ? ["#a3442b", "#7a2f1c"] : ["#e4572e", "#c23f1c"]));
    s.push(shade(152, 80, 34), R(124, 44, 56, 36, n ? "#8a6240" : "#d9a066"), L("M124 52H180M124 60H180M124 68H180", "#7a4f28", 0.9, 'opacity=".45"'), F("M137 80V64a15 15 0 0 1 30 0V80Z", "#2b1d14"), d + F("M116 46L152 20L188 46L183 51L152 29L121 51Z", f), R(136, 40, 32, 7.5, "#fff", 1.5), `<g fill="#7a4f28"><ellipse cx="152" cy="45" rx="2.300" ry="1.800"/><circle cx="148.800" cy="43" r=".9"/><circle cx="151" cy="41.700" r=".9"/><circle cx="153.200" cy="41.700" r=".9"/><circle cx="155.200" cy="43" r=".9"/></g>`);
    // The dog
    const b = n ? "#b9773a" : "#d98f45", bd = n ? "#8a5526" : "#b26d2b", cr = n ? "#e0cdb4" : "#fdeed8";
    s.push(shade(228, 80, 24), `<g class="sk-glow">${L("M206 74Q194 70 197 60", b, 5)}</g>`, F("M206 80Q204 62 216 52Q226 46 238 50L246 80Z", b), F("M206 80Q206 68 217 68Q227 69 227 80Z", bd), F("M232 54Q242 60 240 74L236 80H246Q250 64 243 50Z", cr), R(236, 62, 6.6, 18, b, 3), R(234, 76.5, 11, 3.6, cr, 1.8), R(212, 76.5, 14, 3.6, cr, 1.8));
    s.push(F("M222 38Q220 22 236 20Q250 20 252 30L264 34Q267 38 262 42L250 45Q236 52 226 46Z", b), F("M249 35L264 34Q267 38 262 42L250 45Q245 40 249 35Z", cr), F("M225 24Q214 26 214 41Q218 47 225 41Q230 32 231 24Z", bd), C(244, 30, 2.3, "#22180f"), C(244.8, 29.2, 0.8, "#fff"), F("M260 33.500q5 -.5 5 2.500q-2.500 2.500 -5 1Z", "#22180f"));
    s.push(ok(t) ? L("M258 41.500q-4 2.500 -8 1", "#22180f", 1.3) + F("M253 43q1 6 4.500 5q2 -2 .5 -6Z", "#f08080") : F("M250 42L264 41L260 49L252 48Z", "#7a1f1f") + L("M270 32L280 26M272 39H284M270 46L280 51", c, 2.6, 'class="sk-blink"'));
    s.push(L("M226 46Q236 53 247 46", c, 4), C(238, 52.5, 3, "#ffd257", 'stroke="#b98a1e" stroke-width=".7"'));
    // What it guards: a router, a plug, a bulb
    const post = x => R(x - 2, 56, 4, 24, n ? "#6b533c" : "#8a6440"), st = (x, y, g) => (g === "good" ? mark(x, y, "good", "", 4.4) : mark(x, y, g, "", 6));
    const g1 = t === "good" ? "good" : t;
    s.push([304, 342, 380].map(post).join(""), R(290, 46, 28, 10, n ? "#cfd7e2" : "#fff", 2.5, 'stroke="#8b98a8" stroke-width=".7"'), L("M294 46V34M314 46V34", "#4a5a70", 1.8), led(297, 51, GOOD), led(302, 51, GOOD), led(307, 51, "#1c7ed6", "sk-blink"), L("M299 38a7 7 0 0 1 10 0M302 41.500a3 3 0 0 1 4 0", "#1c7ed6", 1.3));
    s.push(glow(342, 45, 26, 22, c, t === "good" ? 0 : 0.7), R(330, 34, 24, 22, n ? "#cfd7e2" : "#fff", 4, `stroke="${t === "good" ? "#8b98a8" : c}" stroke-width="${t === "good" ? 0.7 : 1.8}"`), C(342, 45, 7.4, "#dfe6ee"), C(339.4, 45, 1.3, "#33415a"), C(344.6, 45, 1.3, "#33415a"));
    s.push(glow(380, 40, 20, 20, "#ffd257", n ? 0.8 : 0.5), F("M380 28a9.500 9.500 0 0 1 5 17.500V51H375V45.500A9.500 9.500 0 0 1 380 28Z", "#ffdf6b"), R(375, 51, 10, 5, "#8b98a8", 1), st(318, 36, "good"), st(355, 33, g1), st(391, 30, "good"));
    s.push(K.bush(276, 80, 0.8, n));
    return s.join("");
  }};
  // ── Outages: the street in the evening ──
  S.outages = { bg: (n, t) => (n ? sky("#0b1226", "#28315a") + starsW : sky("#7d8fc4", "#ffd2ad")) + F("M0 66L40 58L90 64L150 52L230 62L300 50L380 60L470 48L560 60L650 50L740 60L820 52L900 58V81H0Z", n ? "#1c2747" : "#a493bd"), fl: "road", f: (n, t, x) => {
    const s = [], out = t === "bad", y = "#ffd86b";
    s.push(A("sk-drift", K.cloud(112, 17, 0.8, out ? (n ? "rainn" : "rain") : n ? "night" : "warm") + K.cloud(268, 14, 0.6, n ? "night" : "warm")));
    const col = n ? ["#4a5d86", "#7a5a6e", "#4d6b66", "#6e6450"] : ["#5f86c4", "#d98a8f", "#6bab9c", "#d9b26a"], rf = n ? "#3a2b3c" : "#7a4a55";
    const home = (x, k, w, lit, kind) => { const wn = lit ? y : "#1b2236", h = kind ? 36 : 28, t0 = 80 - h; return (lit ? glow(x + w / 2, 66, w * 0.8, 26, y, n ? 0.45 : 0.3) : "") + R(x, t0, w, h, lit ? col[k] : n ? "#262d42" : "#4d5670") + F(kind ? `M${x - 3} ${t0}V${t0 - 5}H${x + w + 3}V${t0}Z` : `M${x - 5} ${t0 + 1}L${x + w / 2} ${t0 - 15}L${x + w + 5} ${t0 + 1}Z`, lit ? rf : "#2b2f42") + (kind ? "" : R(x + w - 10, t0 - 14, 5, 10, lit ? rf : "#2b2f42")) + [x + 5, x + w - 14].map(a => R(a, t0 + 6, 9, 8, wn, 0.8) + L(`M${a + 4.5} ${t0 + 6}v8`, lit ? "#8a6420" : "#39435e", 0.9)).join("") + (kind ? [x + 5, x + w - 14].map(a => R(a, t0 + 19, 9, 8, wn, 0.8)).join("") : "") + R(x + w / 2 - 3.5, 67, 7, 13, lit ? "#5b3a2a" : "#1b2236", 0.6); };
    s.push(home(66, 0, 36, true), home(116, 1, 34, true, 1), home(238, 2, 40, !out), home(354, 3, 36, true, 1));
    // The poles and wires
    const po = n ? "#7b6248" : "#5c4433", pole = x => R(x - 1.8, 12, 3.6, 68, po) + R(x - 13, 16, 26, 3, po, 1) + [-11, 11].map(d => R(x + d - 1.2, 12, 2.4, 4, "#dbe5ee")).join("");
    s.push(L("M20 14Q90 30 167 12M189 12Q250 28 317 12M339 12Q370 22 420 14", "#2b3246", 1.1), pole(178), pole(328), L("M178 24Q210 44 240 50M178 24Q150 40 134 44M328 24Q345 40 356 44", "#2b3246", 1));
    if (out) s.push(A("sk-blink", F("M206 36l6 -7l-1 6l7 -2l-5 6l6 3l-7 0l1 6l-5 -5l-5 4l2 -6l-6 -2Z", "#ffe066")), glow(212, 38, 22, 18, "#ffe066", 0.7), A("sk-blink", F("M116 24l-7 12h5l-3 10l11 -14h-6l5 -8Z", "#ffe066")), mark(258, 30, "bad"));
    else s.push(mark(258, 30, t));
    // The bucket truck
    const or = n ? "#c97a12" : "#ff9d1e";
    s.push(shade(300, 80, 26), R(280, 64, 30, 11, or, 1.5), F("M310 58H320L327 66V75H310Z", or), F("M312 60H319L324 66H312Z", "#cfeafc"), R(280, 70, 47, 2, "#fff"), C(289, 76.5, 4.2, "#20262e"), C(318, 76.5, 4.2, "#20262e"), C(289, 76.5, 1.7, "#b7c1cc"), C(318, 76.5, 1.7, "#b7c1cc"), R(311, 55, 5, 3, "#1c7ed6", 1, 'class="sk-blink"'), L(out ? "M294 64L304 44L212 52" : "M294 64L304 50L284 58", n ? "#d7dee8" : "#eef2f6", 3), C(304, out ? 44 : 50, 2.4, "#5d6b7d"));
    if (out) s.push(R(202, 48, 14, 11, or, 1.5), C(209, 41, 3.4, "#f0bf98"), F("M205 40.500a4.200 4.200 0 0 1 8.400 0Z", "#ffd257"), R(205.4, 44, 7.4, 6, "#1c7ed6", 1.5)); else s.push(R(274, 53, 13, 10, or, 1.5));
    return s.join("");
  }};
  // ── Automations: the assembly line ──
  S.automations = { bg: n => wallpaper(...(n ? ["#25304a", "#182036"] : ["#e2ecfb", "#c6d8f0"]), "", n), fl: "hazard", f: (n, t, x) => {
    const c = TONE[t], s = [], fr = n ? "#55637c" : "#fff";
    // The windows
    [70, 126, 182].forEach(x => { const [d, f] = grad(...(n ? ["#14233f", "#31507e"] : ["#7fc4f3", "#dff2fd"])); s.push(d + R(x, 5, 50, 26, f, 1, `stroke="${fr}" stroke-width="2.400"`), L(`M${x + 16.6} 5V31M${x + 33.3} 5V31M${x} 18H${x + 50}`, fr, 1.3)); });
    s.push(R(56, 34, 344, 2.6, n ? "#3b4964" : "#9fb4cf"), [250, 330].map(x => L(`M${x} 0V9`, "#5d6b7d", 1.3) + F(`M${x - 12} 17Q${x - 11} 9 ${x} 9T${x + 12} 17Z`, n ? "#d18a1c" : "#f5a623") + glow(x, 32, 34, 26, "#ffe08a", n ? 0.5 : 0.45)).join(""));
    // The conveyor
    s.push(R(70, 62, 270, 8.4, "#2a3344", 4.2), R(74, 62, 262, 1.8, n ? "#6e7d94" : "#8fa1b8"), Array.from({ length: 13 }, (_, i) => `<g class="sk-fast">${C(79 + i * 21, 66.6, 2.9, "#aeb9c7")}${L(`M${79 + i * 21} 64.500v4`, "#4a586c", 1)}</g>`).join(""), [92, 160, 250, 318].map(x => R(x, 70, 6, 10, n ? "#4a586e" : "#7c8da3")).join(""));
    // The parts
    const pc = (x, y, k, st) => R(x, y, 18, 14, "#fff", 2.5, 'stroke="#8b98a8" stroke-width=".7"') + R(x + 3, y + 4.5, 12, 5.4, k, 2.7) + C(x + (st ? 12 : 6), y + 7.2, 2, "#fff");
    s.push(pc(86, 48, GOOD, 1), pc(118, 48, GOOD, 1), pc(296, 48, "#aab6c4", 0));
    s.push(ok(t) ? pc(252, 48, GOOD, 1) : `<g transform="rotate(24 262 74)">${pc(254, 66, c, 0)}</g>` + mark(284, 72, t, count(x.count), 6));
    // The robot arm
    const ar = n ? "#d9641c" : "#ff7a1f", ad = n ? "#9c4310" : "#d4570a";
    s.push(R(184, 54, 34, 9, "#33415a", 2), R(190, 46, 22, 9, ad, 2), L("M201 46L186 22", ar, 9), L("M186 22L226 12", ar, 7), C(201, 46, 6, ad), C(186, 22, 5.6, ad), C(226, 12, 4.8, ad), C(201, 46, 2.4, "#fff"), C(186, 22, 2.2, "#fff"), L("M226 14V24", "#4a586c", 3.4), L("M219 32V26H233V32", "#33415a", 2.6));
    s.push(ok(t) ? A("sk-float", pc(217, 30, "#1c7ed6", 1)) : A("sk-blink", L("M212 38l-5 5M240 38l5 5M226 38v7", c, 2)));
    // The stack light and the robot
    const lamp = ok(t) ? "good" : t;
    s.push(R(352, 30, 3.4, 50, "#5d6b7d"), R(347, 78, 13.4, 2, "#5d6b7d"), ["bad", "warn", "good"].map((g, i) => (g === lamp ? glow(353.700, 13 + i * 8.5, 20, 14, TONE[g], 0.85) : "") + R(348, 9 + i * 8.5, 11.4, 7.5, g === lamp ? TONE[g] : n ? "#3b4762" : "#b9c6d6", 1.5, g === lamp && !ok(t) ? 'class="sk-blink"' : "")).join(""));
    s.push(shade(382, 80, 13), R(372, 56, 20, 18, n ? "#c3ccda" : "#fff", 4, 'stroke="#8b98a8" stroke-width=".8"'), R(370, 37, 24, 17, n ? "#c3ccda" : "#fff", 5, 'stroke="#8b98a8" stroke-width=".8"'), R(373, 41, 18, 9, "#16202f", 3), led(378, 45.5, ok(t) ? "#6fe3ff" : c, "", 1.9), led(386, 45.5, ok(t) ? "#6fe3ff" : c, "", 1.9), L("M382 37V32", "#8b98a8", 1.5), led(382, 31, c, ok(t) ? "" : "sk-blink", 2.2), C(382, 64, 2.6, c), R(374, 74, 6, 6, "#33415a", 1.5), R(384, 74, 6, 6, "#33415a", 1.5), L("M372 60L364 66M392 60L399 66", "#8b98a8", 2.6));
    return s.join("");
  }};
  // ── Configuration: the architect's studio ──
  S.configuration = { bg: n => wallpaper(...(n ? ["#2a2a3a", "#1b1b28"] : ["#f2f0f8", "#dcd8ea"]), "dots", n) + skirt(n), fl: "wood", f: (n, t, x) => {
    const c = TONE[t], s = [], w = n ? "#7a5a3c" : "#c08a55", wd = n ? "#4f3823" : "#8a5f36";
    // The blueprint
    const [d, f] = grad(...(n ? ["#1f4f94", "#163a70"] : ["#2f74d0", "#1f57a8"]));
    s.push(d + R(112, 3, 186, 58, f, 1.5, `stroke="${n ? "#8aa9d6" : "#fff"}" stroke-width="2"`), L(Array.from({ length: 15 }, (_, i) => `M${124 + i * 12} 4V60`).join("") + [15, 27, 39, 51].map(y => `M113 ${y}H297`).join(""), "#fff", 0.5, 'opacity=".2"'));
    s.push(L("M126 12H198V52H126ZM160 12V30M126 32H146M160 40V52M160 32H198M178 32V44", "#fff", 1.8), L("M146 32a10 10 0 0 1 10 -10M160 30a9 9 0 0 0 9 9", "#cfe2ff", 1), R(131, 16, 12, 8, "none", 1, 'stroke="#cfe2ff" stroke-width="1"'), C(189, 21, 4, "none", 'stroke="#cfe2ff" stroke-width="1"'), L("M126 56.500H198M126 55v3M198 55v3", "#cfe2ff", 0.9));
    // The links, right of the plan
    const nd = (x, y, k) => R(x - 9, y - 4.5, 18, 9, k ?? "#1b4a90", 2, 'stroke="#fff" stroke-width="1.200"') + R(x - 5, y - 1, 10, 2, "#fff", 1);
    s.push(L("M248 18V26M248 26H222V34M248 26H274V34M222 42V50M274 42V50", "#fff", 1.3), nd(248, 14), nd(222, 37), nd(274, 37, ok(t) ? undefined : c), nd(222, 53), nd(274, 53));
    s.push(ok(t) ? mark(292, 10, "good") : A("sk-glow", `<ellipse cx="274" cy="37" rx="15" ry="10" fill="none" stroke="${n ? "#ffb35c" : "#ffd08a"}" stroke-width="2.400"/>`) + mark(294, 26, t));
    // The rolls
    s.push(shade(84, 80, 20), F("M68 80L71 52H97L100 80Z", n ? "#5d6b7d" : "#8fa1b5"), [[74, -10, "#fff"], [82, 0, "#cfe2ff"], [90, 9, "#fff"]].map(([x, r, k]) => `<g transform="rotate(${r} ${x} 54)">${R(x - 3.4, 22, 6.8, 32, k, 2, 'stroke="#8b98a8" stroke-width=".6"')}<ellipse cx="${x}" cy="23" rx="3.400" ry="1.500" fill="#2f74d0"/></g>`).join(""));
    // The drawing table
    s.push(L("M322 80L336 52M376 80L354 48M330 70H368", wd, 3.4), F("M302 62L380 34L384 41L306 69Z", w), F("M312 55L366 36L371 42L317 62Z", "#fff"), L("M322 56L360 42.500M326 58.500L352 49", "#2f74d0", 1.3), F("M352 47L364 36.500L366.500 45Z", "none", `stroke="#0c8577" stroke-width="1.800"`), L("M316 50L304 34", "#f0b429", 3), F("M317.400 52.500L314 49.200L317.600 47.400Z", "#33261a"));
    s.push(L("M384 36V16L366 10", "#33415a", 2.2), F("M356 8L372 5L374 15L360 18Z", "#e64980"), A("sk-glow", glow(352, 34, 34, 28, "#ffe08a", n ? 0.6 : 0.45)), R(200, 74, 0, 0, "none"));
    s.push(R(190, 66, 60, 4, w, 1), L("M196 70V80M244 70V80", wd, 3), R(202, 57, 12, 9, "#e64980", 1.5), L("M205 57V48M208 57V46M211 57V50", "#f0b429", 1.8), G(234, 66, 0.55, K.plant(0, 0, 1, n)));
    return s.join("");
  }};
  // ── Updates: the shop ──
  S.marketplace = { bg: n => (n ? sky("#17203f", "#4a4478") + starsW : sky("#ffd9b8", "#fff4e6")) + F("M0 40H60V30H110V44H150V26H200V42H260V34H310V46H372V28H420V40H480V32H530V46H590V24H640V44H700V34H760V46H810V30H860V42H900V81H0Z", n ? "#2a3058" : "#f3bf98", 'opacity=".75"'), fl: "road", f: (n, t, x) => {
    const s = [], c = TONE[t], wl = n ? "#7c5264" : "#fff3e4", fr = n ? "#1f5f5a" : "#1c8f86";
    s.push(K.tree(82, 80, 1.15, n), R(110, 20, 156, 60, wl), R(110, 16, 156, 6, n ? "#5a3a49" : "#e3b793", 1));
    const [d, f] = grad(...(n ? ["#ffe08a", "#e8a838"] : ["#d9f1fb", "#a9d9ef"]));
    s.push(R(114, 5, 148, 13, fr, 2), [148, 168, 188, 208, 228].map((q, i) => L(`M${q} 15.500V8.500M${q - 3.2} 11.500L${q} 8.300L${q + 3.2} 11.500`, i === 2 ? "#ffd257" : "#fff", 2, i === 2 ? 'class="sk-glow"' : "")).join(""), d + R(118, 38, 88, 36, f, 1, `stroke="${fr}" stroke-width="2.600"`), R(214, 38, 30, 42, fr, 1), R(218, 42, 22, 24, n ? "#ffd873" : "#c9e9f6", 1), C(239, 62, 0.1, "#fff"), C(221, 70, 1.5, "#ffd257"));
    // The shop window
    s.push(R(120, 57, 84, 2, fr), [["#1c7ed6", 124], ["#e64980", 142], ["#7c4ddb", 160], ["#0c8577", 178]].map(([k, x]) => R(x, 46, 13, 11, k, 2.5) + L(`M${x + 3.5} 51.500h6M${x + 6.5} 48.500v6`, "#fff", 1.6)).join(""), [["#f08c00", 128], ["#2f9e44", 150], ["#d9480f", 172]].map(([k, x]) => R(x, 62, 16, 11, k, 1.5) + R(x + 6, 62, 4, 11, "#fff", 0, 'opacity=".5"')).join(""));
    // The awning
    s.push(Array.from({ length: 12 }, (_, i) => F(`M${112 + i * 12.7} 22h12.700l1 14a6.300 5 0 0 1 -12.700 0Z`, i % 2 ? "#fff" : n ? "#b8392f" : "#e8503f")).join(""), R(110, 21, 156, 2.4, n ? "#5a3a49" : "#c23a2c"));
    // The crates
    const cr = (x, y, k = "#1c7ed6") => R(x, y, 22, 17, n ? "#a07a4a" : "#dcae6c", 1.5) + R(x + 9, y, 4, 5, n ? "#d8b98a" : "#f6dcae") + C(x + 11, y + 10, 4.6, k) + L(`M${x + 11} ${y + 12.6}v-5M${x + 8.8} ${y + 9.4}l2.200 -2.200l2.200 2.200`, "#fff", 1.4);
    if (t === "warn" || t === "bad") s.push(cr(252, 63), cr(275, 63, "#7c4ddb"), cr(298, 63), cr(263, 46, "#0c8577"), cr(286, 46), cr(275, 29, c), x.count ? mark(300, 27, t, count(x.count)) : "");
    else if (t === "good") s.push(mark(188, 28, "good", "", 7.5), G(262, 80, 1.2, K.plant(0, 0, 1, n)), R(280, 72, 40, 2.6, n ? "#7a5a3c" : "#b9824e", 1), L("M285 74V80M315 74V80", "#5d6b7d", 2), L("M281 66H319", n ? "#7a5a3c" : "#b9824e", 2.4));
    else s.push(cr(252, 63), cr(263, 46, "#0c8577"));
    // The street lamp, then the van
    s.push(L("M326 80V24M326 26h7", "#3b4760", 2), R(329, 25, 8, 9, "#ffe08a", 2), glow(333, 32, 18, 20, "#ffd873", n ? 0.8 : 0));
    const v = t === "info" ? 296 : 336, bl = n ? "#2b6cb8" : "#1c7ed6";
    s.push(A(t === "info" ? "sk-ride" : "", shade(v + 33, 80, 36) + R(v, 40, 42, 34, n ? "#dfe5ee" : "#fff", 3, 'stroke="#a9b6c6" stroke-width=".7"') + R(v, 59, 42, 6, bl) + F(`M${v + 42} 48H${v + 55}L${v + 66} 61V74H${v + 42}Z`, bl) + F(`M${v + 45} 51H${v + 54}L${v + 61} 61H${v + 45}Z`, n ? "#ffe9a8" : "#d9f1fd") + C(v + 21, 50, 6.6, GOOD) + L(`M${v + 21} 53.600v-7M${v + 17.8} 49.400l3.200 -3.200l3.200 3.200`, "#fff", 1.8) + `<g class="${t === "info" ? "sk-fast" : ""}">${C(v + 12, 75, 5.4, "#20262e")}${C(v + 12, 75, 2.2, "#b7c1cc")}</g>${C(v + 52, 75, 5.4, "#20262e")}${C(v + 52, 75, 2.2, "#b7c1cc")}${R(v + 63, 66, 4, 3, "#ffe27a", 1)}` + (t === "info" ? L(`M${v - 8} 48h-12M${v - 6} 57h-18M${v - 8} 66h-10`, n ? "#9fb4d6" : "#fff", 2.2) : "")));
    return s.join("");
  }};
  // ── Backups: the shelter in the mountain ──
  S.backups = { bg: n => (n ? sky("#0f1b36", "#3b5a8a") + starsW : sky("#7ec0ee", "#eaf6fd")) + F("M0 70L70 44L130 64L220 30L300 60L380 34L460 62L560 26L660 60L740 36L820 60L900 40V81H0Z", n ? "#2a4066" : "#b3cfe6"), fl: "grass", f: (n, t, x) => {
    const c = TONE[t], s = [], fail = Boolean(x.failing) || t === "bad", r1 = n ? ["#5a6780", "#37435a"] : ["#93a3b8", "#6b7c94"], [d, f] = grad(...r1);
    s.push(n ? K.moon(76, 16, 6) : K.sun(76, 18, 7));
    // The mountain
    s.push(d + F("M94 81L140 44L160 52L206 3L240 30L258 22L306 81Z", f), F("M206 3L226 19L217 24L210 19L203 27L194 22L186 25Z", "#fff"), F("M258 22L268 34L260 37L253 32L247 27Z", "#fff"), F("M140 44L148 47L141 54L134 51Z", "#fff"), F("M206 3L240 30L258 22L306 81H250L228 44Z", "#0b1d33", 'opacity=".14"'));
    // The gallery
    s.push(R(140, 36, 114, 44, n ? "#93a0b4" : "#d5dde6", 7), F("M145 80V47a6 6 0 0 1 6 -6H243a6 6 0 0 1 6 6V80Z", n ? "#18222f" : "#2b3a4e"), glow(197, 48, 58, 30, fail ? "#ffb08a" : "#8fd8ff", 0.4), R(158, 42, 26, 2, "#dff4ff", 1), R(210, 42, 26, 2, "#dff4ff", 1));
    const disk = (x, y, k, b) => R(x, y, 11, 24, n ? "#56657c" : "#7d8ea6", 1.5) + L(`M${x + 2.5} ${y + 5}h6M${x + 2.5} ${y + 9}h6M${x + 2.5} ${y + 13}h6`, "#1b2738", 1.2) + led(x + 5.5, y + 19, k, b, 1.7);
    s.push(R(156, 49, 56, 31, "#3c4a60", 2), [0, 1, 2, 3].map(i => disk(159 + i * 12.8, 52.5, fail && i === 3 ? TONE.bad : "#5fe08a", i === 0 || (fail && i === 3) ? "sk-blink" : "")).join(""), R(160, 77.4, 48, 1.4, "#5fd0ff", 0.7));
    s.push(C(230, 63, 13.5, n ? "#8b98ab" : "#dfe6ed", 'stroke="#5d6b7d" stroke-width="1.600"'), C(230, 63, 9, "none", 'stroke="#5d6b7d" stroke-width="1.600"'), `<g class="sk-spin">${L("M230 56V70M223 63H237", "#5d6b7d", 2.2)}</g>`, C(230, 63, 2.8, c));
    s.push(K.tree(112, 80, 0.95, n), K.bush(292, 80, 1, n));
    // The fir trees
    const fir = (x, k) => G(x, 80, k, F("M0 -34L8 -20H4L11 -10H-11L-4 -20H-8Z", n ? "#2c5a48" : "#3f8f63") + F("M0 -34L4 -27L0 -25L-4 -27Z", "#fff") + R(-1.6, -10, 3.2, 10, "#6e4027")); s.push(fir(82, 0.95), fir(384, 1), fir(366, 0.75));
    // The copy to the cloud
    s.push(L("M250 56C286 56 284 24 306 22", fail ? TONE.bad : n ? "#9fdcff" : "#1c7ed6", 2.4, 'class="sk-dash"'), K.cloud(332, 28, 1.35, fail ? (n ? "rainn" : "rain") : dn(n)), fail ? mark(334, 22, "bad", "", 8) : `<g class="sk-float">${C(334, 22, 8, GOOD)}${L("M334 26.500V18M330.400 21.400l3.600 -3.600l3.600 3.600", "#fff", 2.1)}</g>`);
    s.push(R(320, 62, 32, 13, n ? "#cfd7e2" : "#fff", 2, 'stroke="#8b98a8" stroke-width=".7"'), L("M326 75V80M346 75V80", "#8b98a8", 2), fail ? L("M332.500 65.200l7 6.600M339.500 65.200l-7 6.600", TONE.bad, 2) : L("M331.500 68.600l3.200 3.200l6 -6.600", c, 2.1));
    return s.join("");
  }};
  // ── Purge: the paper shredder ──
  S.purge = { bg: n => wallpaper(...(n ? ["#1f2c3f", "#152030"] : ["#e4f1fb", "#c9e0f2"]), "", n) + skirt(n), fl: "tiles", f: (n, t, x) => {
    const c = TONE[t], s = [], w = n ? "#cfd7e2" : "#fff";
    s.push(K.windowp(74, 9, 44, 30, n, {}));
    // The calendar
    s.push(R(136, 6, 52, 46, w, 3, 'stroke="#a9b6c6" stroke-width=".8"'), R(136, 6, 52, 11, "#e03131", 3), R(136, 13, 52, 4, "#e03131"), T(162, 14.6, 8.4, "#fff", say(x.days ?? 30, 4)), [148, 176].map(x => R(x - 1, 3, 2, 6, "#33415a", 1)).join(""));
    for (let r = 0; r < 4; r++) for (let i = 0; i < 6; i++) { const x = 140 + i * 7.6, y = 20 + r * 7.6, old = r < 2 || (r === 2 && i < 3); s.push(R(x, y, 5.8, 5.8, old ? "#dfe5ec" : "#bfe3c8", 1), old ? L(`M${x + 1.4} ${y + 1.4}l3 3M${x + 4.4} ${y + 1.4}l-3 3`, "#e0525a", 0.9) : ""); }
    // The archive boxes
    const bx = (x, y, l) => R(x, y, 34, 21, n ? "#8f6f48" : "#d6ab74", 1.5) + R(x - 1, y, 36, 5, n ? "#a9875a" : "#e8c593", 1) + R(x + 9, y + 9, 16, 8, "#fff", 1) + T(x + 17, y + 15.4, 5.4, "#5a4630", l);
    s.push(shade(98, 80, 40), bx(64, 59, "2025"), bx(100, 59, ".bak"), bx(82, 38, "logs"));
    // What the next run would delete
    if (x.count) s.push(mark(117, 37, "info", count(x.count), 6));
    // The shredder
    const [d, f] = grad(...(n ? ["#4a5a74", "#2f3c52"] : ["#5d7596", "#3d536f"]));
    s.push(shade(236, 80, 34), R(208, 52, 56, 28, "#cfe6f5", 2, `opacity="${n ? 0.35 : 0.85}"`), Array.from({ length: 24 }, (_, i) => L(`M${211 + i * 2.2} ${79}q${(i % 3) - 1} -${5 + (i * 5) % 7} ${(i % 2) * 2 - 1} -${10 + (i * 7) % 9}`, ["#fff", "#ffe9a8", "#cfe2ff", "#fff"][i % 4], 1.5)).join(""), d + F("M202 38H270L266 54H206Z", f), R(200, 34, 72, 6, "#1f2c40", 3), R(214, 35.6, 44, 2.2, "#000", 1), led(261, 47, c, ok(t) ? "" : "sk-blink", 2.4), R(212, 45, 16, 3, "#8fa3bd", 1.5));
    s.push(`<g class="sk-float">${F("M220 36V8H244L252 16V36Z", "#fff", 'stroke="#8b98a8" stroke-width=".8"')}${F("M244 8V16H252Z", "#cfd9e4")}${L("M225 16h14M225 21h22M225 26h22M225 31h16", "#9aa9ba", 1.5)}</g>`, Array.from({ length: 11 }, (_, i) => L(`M${213 + i * 4.8} 54v${5 + (i * 3) % 5}`, "#fff", 1.6, 'class="sk-glow"')).join(""));
    if (t !== "good") s.push(`<g transform="rotate(-16 284 28)">${R(276, 14, 20, 26, "#fff", 1, `stroke="${c}" stroke-width="1.200"`)}${L("M280 22h12M280 27h12M280 32h7", c, 1.3)}</g>`, mark(300, 14, t, count(x.errors)));
    // The table, the space freed, the plant
    s.push(R(300, 60, 74, 4, n ? "#7a5a3c" : "#c08a55", 1.5), L("M308 64V80M366 64V80", n ? "#4f3823" : "#8a5f36", 3), R(320, 31, 40, 25, "#1f2c40", 2.5), R(323, 34, 34, 19, "#0e1826", 1), R(327, 45, 26, 4, "#22334b", 2), R(327, 45, 9, 4, "#5fe08a", 2), T(340, 42, 6.4, "#5fe08a", x.freed ? `−${say(x.freed, 9)}` : "—"), R(337, 56, 6, 4, "#1f2c40"), G(388, 80, 1.2, K.plant(0, 0, 1, n)));
    return s.join("");
  }};
  // ── Versioning: the metro station ──
  S.git_sync = { bg: n => wallpaper(...(n ? ["#2b3846", "#1d2833"] : ["#ffffff", "#e3edf3"]), "metro", n) + A("sk-top", R(0, 0, 900, 5, n ? "#1f5f5a" : "#1c8f86")) + R(0, 66, 900, 3, n ? "#1f5f5a" : "#1c8f86"), fl: "platform", f: (n, t, x) => {
    const c = TONE[t], s = [], e = n ? "#8b98ab" : "#33415a";
    // The station sign
    s.push(R(62, 24, 56, 18, "#1f4fa8", 2, 'stroke="#fff" stroke-width="1.600"'), T(90, 36.6, String(x.branch || "").length > 6 ? 7.4 : 10, "#fff", say(x.branch || "main", 11)), L("M74 5V24M106 5V24", e, 1.4));
    // The line map: the branches
    s.push(R(130, 9, 168, 50, n ? "#e6ebf1" : "#fff", 3, `stroke="${e}" stroke-width="2"`));
    const bl = "#1c7ed6", pk = "#d6336c", or = c, st = (x, y, k, r = 3.4) => C(x, y, r, "#fff", `stroke="${k}" stroke-width="2.200"`);
    s.push(L("M140 40H288", bl, 4.4), L("M158 40C168 40 166 22 178 22H214C226 22 224 40 234 40", pk, 4.4), L(t === "bad" ? "M190 40C200 40 198 52 208 52H238" : "M190 40C200 40 198 52 208 52H254C262 52 262 40 270 40", ok(t) ? "#2f9e44" : or, 4.4, t === "good" ? "" : 'class="sk-glow"'));
    s.push([[142, 40], [158, 40], [190, 40], [234, 40], [252, 40], [270, 40]].map(([x, y]) => st(x, y, bl)).join(""), [[182, 22], [198, 22], [212, 22]].map(([x, y]) => st(x, y, pk)).join(""), [[212, 52], [228, 52]].map(([x, y]) => st(x, y, ok(t) ? GOOD : or)).join(""), R(236, 22.5, 32, 5, "#e2e8ef", 1), R(236, 22.5, 20, 5, bl, 1), C(286, 40, 5, bl), C(286, 40, 2.2, "#fff"));
    s.push(t === "bad" ? mark(246, 52, "bad", "", 6) : t === "warn" ? mark(244, 52, "warn", count(x.count), 6) : "");
    // The bench
    s.push(R(140, 68, 60, 3.4, n ? "#8a5f36" : "#d08b46", 1), R(140, 62, 60, 3, n ? "#8a5f36" : "#d08b46", 1), L("M148 71V80M192 71V80", e, 2.4));
    // The train
    const [d, f] = grad(...(n ? ["#c3ccd8", "#8794a8"] : ["#ffffff", "#d3dde6"]));
    s.push(`<g class="${t === "good" ? "sk-ride" : ""}">` + d + F("M306 78V24Q306 16 314 16H404V78Z", f, 'stroke="#8b98a8" stroke-width=".8"') + R(306, 52, 98, 7, bl) + F("M310 46V26Q310 21 315 21H326V46Z", n ? "#ffe9a8" : "#23405f") + R(334, 22, 20, 24, n ? "#ffe9a8" : "#a9d9ef", 2) + R(360, 20, 24, 54, n ? "#aab5c5" : "#e9eff4", 1, 'stroke="#8b98a8" stroke-width=".8"') + R(363, 23, 8, 24, n ? "#ffe9a8" : "#a9d9ef", 1) + R(373, 23, 8, 24, n ? "#ffe9a8" : "#a9d9ef", 1) + L("M372 20V74", "#8b98a8", 1) + R(388, 22, 12, 24, n ? "#ffe9a8" : "#a9d9ef", 2) + C(313, 66, 3, "#ffe27a", 'stroke="#c9a53a" stroke-width=".6"') + R(312, 10, 34, 9, "#16202f", 1.5) + T(329, 16.8, 6.4, t === "good" ? "#5fe08a" : "#ffb020", { good: "ORIGIN", warn: x.ahead ? `PUSH ${count(x.ahead)}` : "COMMIT", bad: "ERROR" }[t] || "ORIGIN") + C(343, 34, 4, "#c98a4a") + F("M337 46Q337 38 343 38T349 46Z", "#d6336c") + R(306, 76, 98, 3, "#33415a") + "</g>");
    return s.join("");
  }};
  // ── Silent devices: the bedroom ──
  S.silent = { bg: n => wallpaper(...(n ? ["#2a2750", "#1b1a38"] : ["#dcd9fb", "#c3c0f0"]), "dots", n) + skirt(n), fl: "wood", f: (n, t, x) => {
    const c = TONE[t], s = [], q = t === "warn" || t === "bad", w = n ? "#cfd3ea" : "#fff", e = n ? "#8d92b8" : "#a5a6cf", bl = "#1c7ed6";
    s.push(K.windowp(78, 9, 44, 32, true, { curtain: n ? "#6d62b8" : "#8f86e0" }));
    // The hub
    const y = n ? "#7a5a3c" : "#c99058", yd = n ? "#57402a" : "#a26f3e";
    s.push(shade(98, 80, 32), R(68, 56, 60, 22, y, 2), R(66, 53, 64, 4, yd, 1), R(72, 60, 52, 7, yd, 1), R(72, 69, 52, 7, yd, 1), C(98, 63.5, 1.4, "#ffe0b0"), C(98, 72.5, 1.4, "#ffe0b0"));
    s.push(R(84, 42, 30, 11, w, 5.5, `stroke="${e}"`), led(91, 47.5, GOOD), led(97, 47.5, bl, "sk-blink"), led(103, 47.5, GOOD));
    s.push(L("M124 40a11 11 0 0 1 0 14M129 35a18 18 0 0 1 0 24", bl, 2.2, 'class="sk-glow"'));
    // The shelf: the sensors heard
    s.push(R(160, 34, 132, 4, y, 1), L("M170 38v6h4M282 38v6h-4", yd, 1.6));
    const face = (x, y0, awake, kind) => { const body = kind === 1 ? R(x - 11, y0 - 20, 22, 20, w, 5, `stroke="${e}"`) : kind === 2 ? F(`M${x - 11} ${y0}V${y0 - 9}a11 11 0 0 1 22 0V${y0}Z`, w, `stroke="${e}"`) : R(x - 9, y0 - 24, 18, 24, w, 7, `stroke="${e}"`); const ey = y0 - (kind === 2 ? 9 : kind === 1 ? 11 : 14); return body + (awake ? C(x - 4, ey, 1.8, "#2a2f4a") + C(x + 4, ey, 1.8, "#2a2f4a") + L(`M${x - 3} ${ey + 4.4}q3 2.600 6 0`, "#2a2f4a", 1.4) : L(`M${x - 6} ${ey}q2 2 4 0M${x + 2} ${ey}q2 2 4 0`, "#2a2f4a", 1.5)); };
    s.push([[178, 0], [212, 1], [246, 2], [276, 0]].map(([x, k]) => face(x, 34, true, k) + led(x + 8, 34 - (k === 2 ? 17 : 24), GOOD, "", 2.6)).join(""));
    s.push(L("M136 44Q150 26 166 26", bl, 1.5, 'class="sk-dash"'));
    // The bed
    s.push(shade(330, 80, 64), R(272, 44, 6, 36, yd, 2), R(384, 52, 6, 28, yd, 2), R(276, 66, 112, 8, y, 1), R(278, 57, 108, 11, "#fff", 3), R(281, 48, 30, 13, n ? "#dfe3f5" : "#fff", 5, `stroke="${e}" stroke-width=".7"`));
    if (q) s.push(`<g transform="translate(300 54) rotate(-90)">${face(0, 12, false, 0)}</g>`.replace(/<path[^>]*M-6[^>]*\/>/, ""), "");
    const [d, f] = grad(...(n ? ["#5e8fd6", "#3f66a8"] : ["#7fb2f5", "#5a8fe0"]));
    if (q) s.push(R(290, 44, 24, 18, w, 7, `stroke="${c}" stroke-width="1.800"`), L("M296 53q2.200 2.200 4.400 0M304 53q2.200 2.200 4.400 0M300.500 57.500q1.800 -1.600 3.600 0", "#2a2f4a", 1.5), F("M291 47Q300 30 318 38Q312 44 313 48Q302 42 291 47Z", "#e64980"), C(319, 39, 3, "#fff"), T(330, 30, 10, c, "Z", 'class="sk-float"'), T(342, 20, 13, c, "Z", 'class="sk-float"'), T(357, 11, 16, c, "Z", 'class="sk-float"'));
    s.push(d + F(q ? "M308 60Q316 48 334 50H378Q388 50 388 60V71H308Z" : "M312 60H378Q388 58 388 63V71H312Z", f), L(q ? "M322 58h58M318 65h66" : "M320 65h62", "#fff", 1.6, 'stroke-dasharray="1 6"'), F(q ? "M308 60Q316 48 334 50L329 60L322 71H308Z" : "M312 60H326L322 71H312Z", "#fff", 'opacity=".55"'));
    if (q) s.push(L("M148 58Q210 66 262 58", c, 1.6, 'stroke-dasharray="4 5"'), mark(212, 60, t, "", 6)); else s.push(mark(346, 40, "good"), t === "info" ? L("M148 58Q210 66 262 58", c, 1.6, 'stroke-dasharray="4 5"') + mark(212, 60, t, "", 6) : "");
    return s.join("");
  }};
  // ── Batteries: the charging station ──
  S.batteries = { bg: n => (n ? wallpaper("#16332f", "#0e2422", "", n) : wallpaper("#d9f5e6", "#b4e4cf", "", n)) + A("sk-top", R(0, 0, 900, 5, n ? "#0f5f52" : "#19a37f")) + R(0, 60, 900, 20, n ? "#0f4a42" : "#8fd3b8", 0, 'opacity=".5"'), fl: "concrete", f: (n, t, x) => {
    const s = [], q = (x.levels || []).some((b) => b.low);
    s.push(R(66, 14, 42, 42, n ? "#0f5f52" : "#19a37f", 6), F("M90 18L76 37H86L83 52L99 32H89Z", "#ffe066"), L("M87 56V80", n ? "#5d6b7d" : "#7b8da3", 4));
    const bat = (x, { v: lv, low, text }, big) => { const h = big ? 58 : 50, wd = big ? 30 : 26, y = 78 - h, col = low ? (lv < 10 ? "#e03131" : TONE.warn) : "#2fb457", u = K.uid(), bh = h - 8, fill = Math.max(4, bh * lv / 100); return `<defs>${K.lg(u, "#ffffff", n ? "#93a1b4" : "#cbd6e0", 1)}</defs>` + (low ? glow(x + wd / 2, 52, 36, 42, col, 0.65) : "") + shade(x + wd / 2, 80, wd * 0.7) + R(x + wd / 2 - 5, y - 5, 10, 6, "#8b98a8", 1.5) + R(x, y, wd, h, `url(#${u})`, 5, 'stroke="#7b8da3" stroke-width="1"') + R(x + 4, y + 4, wd - 8, bh, n ? "#22303f" : "#e6edf3", 3) + `<g class="${low ? "sk-blink" : ""}">${R(x + 4, y + 4 + bh - fill, wd - 8, fill, col, 3)}</g>` + R(x + 5.4, y + 5, 3, bh - 2, "#fff", 1.5, 'opacity=".4"') + T(x + wd / 2, y + 4 + bh * 0.56, 8, lv > 45 ? "#fff" : n ? "#e6edf3" : "#22303f", text ?? "") + R(x - 2, 78, wd + 4, 2.4, "#33415a", 1); };
    // Five of them, the lowest in the middle; one that only says low or fine is drawn without a number
    const V = x.levels?.length ? x.levels : [{ v: 92 }, { v: 71 }, { v: 88 }, { v: 64 }, { v: 79 }];
    const px = (i) => 124 + i * 40 + (i > 2 ? 4 : 0);
    s.push(V.map((b, i) => bat(px(i), b, i === 2)).join(""));
    if (q) V.forEach((b, i) => { if (b.low) s.push(mark(px(i) + (i === 2 ? 30 : 26), i === 2 ? 18 : 27, "warn", "", 6)); });
    else s.push(mark(219, 12, "good", "", 6));
    // The charger and its cable
    s.push(R(342, 24, 34, 56, n ? "#cfd7e2" : "#fff", 5, 'stroke="#7b8da3"'), R(347, 30, 24, 16, "#10202c", 2), F("M360.500 32L354 39.500H358.500L357 45L364 37H359.500Z", q ? "#ffb020" : "#5fe08a", 'class="sk-glow"'), R(348, 51, 10, 3, "#19a37f", 1.5), R(348, 57, 22, 3, "#c3ccd6", 1.5), R(338, 78, 42, 2.4, "#33415a", 1));
    s.push(L(q ? "M342 66C326 90 250 92 219 76" : "M342 66C334 84 330 84 322 76", "#16202f", 3), L(q ? "M342 66C326 90 250 92 219 76" : "M342 66C334 84 330 84 322 76", "#ffe066", 1.2, 'class="sk-dash"'), G(394, 80, 1.1, K.plant(0, 0, 1, n)));
    return s.join("");
  }};
  // ── Cleanup: the attic ──
  S.orphans = { bg: n => wallpaper(...(n ? ["#3a2a22", "#241a15"] : ["#e9cda6", "#cfa878"]), "plank", n), fl: "dark", f: (n, t, x) => {
    const c = TONE[t], s = [], bm = n ? "#241812" : "#8f623a", ok0 = t === "good";
    // The beams
    s.push(L("M56 78L150 -6M400 78L306 -6", bm, 7), L("M56 14H400", bm, 5), L("M228 14V-4", bm, 5));
    // The skylight
    s.push(C(228, 36, 17.5, bm), C(228, 36, 14, n ? "#23406e" : "#9ed6f7"), n ? K.moon(232, 32, 5) : K.cloud(226, 38, 0.36, "day"), L("M228 22V50M214 36H242", bm, 2), F("M218 48L196 80H280L238 48Z", n ? "#cfe0ff" : "#fff6d0", `opacity="${n ? 0.12 : 0.4}"`));
    // The cobwebs
    if (!ok0) s.push(L("M124 17Q134 26 150 17M118 23Q134 40 164 17M124 17L138 38M136 17L139 31", "#fff", 0.9, 'opacity=".75"'), L("M142 17V34", "#fff", 0.7), `<g class="sk-float">${C(142, 37, 3, "#22180f")}${L("M139 36l-4 -2M139 38l-4 2M145 36l4 -2M145 38l4 2", "#22180f", 1)}</g>`);
    // The trunk
    s.push(shade(110, 80, 34), R(80, 56, 60, 24, n ? "#7a4a2a" : "#a8622f", 2), F("M80 57Q80 42 94 42H126Q140 42 140 57Z", n ? "#8d5833" : "#c07a40"), R(80, 55, 60, 3, "#e2b65b"), R(90, 43, 4, 37, "#e2b65b"), R(126, 43, 4, 37, "#e2b65b"), R(105, 53, 10, 9, "#e2b65b", 1.5), C(110, 57, 1.5, "#4a2f1a"));
    // The boxes
    const bx = (x, y, w, h, k, l) => R(x, y, w, h, n ? "#8f6f48" : "#dcb27c", 1) + R(x + w / 2 - 2.5, y, 5, h, n ? "#b0905f" : "#f0d3a6") + R(x + 3, y + h - 9, 13, 6, "#fff", 0.6) + (k ? mark(x + w - 3, y + 2, k, l, 5.4) : "");
    s.push(shade(300, 80, 30), bx(272, 60, 30, 20), bx(304, 64, 26, 16), bx(282, 42, 30, 18, ok0 ? "" : t, count(x.count)));
    // The ghost
    if (!ok0) s.push(glow(206, 48, 42, 40, "#dff0ff", 0.8), `<g class="sk-float">${F("M184 74V40a21 21 0 0 1 42 0V74L219 68L212 74L205 68L198 74L191 68Z", "#fff", `stroke="${c}" stroke-width="1.800"`)}${C(198, 41, 3.4, "#22303f")}${C(212, 41, 3.4, "#22303f")}${C(199.200, 39.800, 1.1, "#fff")}${C(213.200, 39.800, 1.1, "#fff")}<ellipse cx="205" cy="51" rx="3.600" ry="4.600" fill="#22303f"/>${C(192.500, 48, 2.6, "#ffb3c1", 'opacity=".8"')}${C(217.500, 48, 2.6, "#ffb3c1", 'opacity=".8"')}${L("M184 50q-8 -2 -10 -9M226 50q8 -2 10 -9", "#fff", 5)}</g>`);
    else s.push(A("sk-glow", F("M196 60l2 -6l2 6l6 2l-6 2l-2 6l-2 -6l-6 -2ZM216 44l1.500 -4.500l1.500 4.500l4.500 1.500l-4.500 1.500l-1.500 4.500l-1.500 -4.500l-4.500 -1.500ZM170 46l1.200 -3.600l1.200 3.600l3.600 1.200l-3.600 1.200l-1.200 3.600l-1.200 -3.600l-3.600 -1.200Z", "#fff6c9")), mark(206, 72, "good", "", 6));
    // The broom and the bucket
    s.push(L("M346 14L360 58", n ? "#b98a55" : "#8a5f36", 3.4), `<g transform="rotate(-16 361 60)">${R(353, 56, 16, 5, "#d9480f", 1.5)}${F("M352 61H370L374 80H348Z", "#f0c04a")}${L("M355 64L353 79M361 64V79M367 64L369 79", "#b98a1e", 1.1)}</g>`, F("M376 60H398L394 80H380Z", n ? "#2b6cb8" : "#3b8fd6"), R(374, 58, 26, 3.4, n ? "#1f5494" : "#2570b0", 1.5), L("M377 58q10 -14 20 0", "#5d6b7d", 1.5));
    s.push([[260, 74, 1.6], [252, 66, 1.2], [168, 70, 1.4], [244, 58, 1]].map(([x, y, r]) => C(x, y, r, "#fff", 'opacity=".6" class="sk-float"')).join(""));
    return s.join("");
  }};
  // ── House: the house cut open ──
  S.house = { bg: n => (n ? sky("#14233f", "#3a5c8a") + starsW : sky("#93d0f6", "#e8f6fd")) + hillsW(n), fl: "grass", f: (n, t, x) => {
    const s = [], w = n ? "#c9b79a" : "#fff6e8", br = n ? "#8a4a33" : "#c9674a", lit = n ? 1 : 0;
    s.push(n ? K.moon(372, 15, 6) : K.sun(372, 17, 7), A("sk-drift", K.cloud(98, 17, 0.65, dn(n)) + K.cloud(330, 22, 0.5, dn(n))), K.tree(84, 80, 1.35, n), K.tree(386, 80, 1.05, n));
    s.push(`<g transform="translate(232 80) scale(.9) translate(-232 -80)">`);
    const [d, f] = grad(...(n ? ["#a3442b", "#7a2f1c"] : ["#ee6a3e", "#cf4620"]));
    s.push(shade(232, 80, 104), R(288, 2, 12, 18, n ? "#6d5548" : "#a97a62"), R(286, 0, 16, 4, n ? "#594438" : "#8c6049", 1), d + F("M122 26L232 -10L342 26L338 31H126Z", f), F("M150 26L232 1L314 26Z", w), R(130, 28, 204, 52, br));
    const room = (x, y, W, H, k) => R(x, y, W, H, k) + (lit ? glow(x + W / 2, y + 7, W * 0.6, H * 0.9, "#ffd873", 0.6) : "");
    const P = n ? ["#5a6a96", "#7d6a4c", "#5d7f78", "#8a5a5f", "#6b5d8c", "#6f7d56"] : ["#cfe0ff", "#ffe7b8", "#c9f0e2", "#ffd6d0", "#e3d9ff", "#dff0c4"];
    s.push(room(133, 31, 64, 22, P[0]), room(200, 31, 62, 22, P[2]), room(265, 31, 66, 22, P[4]), room(133, 56, 86, 23, P[1]), room(222, 56, 60, 23, P[3]), room(285, 56, 46, 23, P[5]));
    // Upstairs: bedroom, bathroom, office
    s.push(R(138, 45, 28, 5, "#fff", 1.5), R(146, 43.5, 20, 6, "#3b82e6", 2), R(136, 39, 3, 14, "#7a4f28", 1), R(138, 50, 29, 3, "#7a4f28", 1), R(180, 40, 12, 13, "#a8683b", 1), L("M186 41V52", "#6b4023", 0.8), C(172, 46, 0.1, "#fff"), R(170, 36, 7, 5, "#fff", 0.6));
    s.push(F("M206 44H234Q234 53 228 53H212Q206 53 206 44Z", "#fff", 'stroke="#9fb4c6" stroke-width=".7"'), [[212, 42], [217, 40.5], [222, 42.4]].map(([x, y]) => C(x, y, 2, "#fff", 'stroke="#9fd3ea" stroke-width=".6"')).join(""), R(243, 36, 12, 7, "#e9f8ff", 1, 'stroke="#8fb6c9" stroke-width=".7"'), R(242, 46, 14, 7, "#fff", 1), L("M206 44v-6h4", "#8b98a8", 1.3));
    s.push(R(271, 45, 30, 2, "#8a5f36"), L("M273 47V53M299 47V53", "#8a5f36", 1.6), R(279, 36, 14, 8, "#1b2738", 1), R(280.4, 37.4, 11.2, 5, "#5fc0ff"), R(308, 34, 18, 19, "#8a5f36", 1), ["#e03131", "#1c7ed6", "#f5b301", "#2f9e44", "#7c4ddb"].map((k, i) => R(310 + i * 3, 36, 2.4, 6, k) + R(310 + i * 3, 45, 2.4, 6, k)).join(""), R(309, 42.5, 16, 1.2, "#5f3d20"));
    // Downstairs: living room, kitchen, entrance
    s.push(G(137, 79, 0.5, K.sofa(0, 0, 1, n, n ? ["#8a73d6", "#6a55b0", "#4d3d8a"] : ["#a48cf2", "#836ad8", "#5f49b0"])), R(180, 61, 26, 12, "#14181f", 1), R(181.4, 62.4, 23.2, 9, "#e8890c"), F("M181.400 71.400L189 65L195 69L199 66L204.600 71.400Z", "#7a3b8f"), R(178, 75, 30, 4, "#8a5f36", 1), L("M213 79V63", "#6b7585", 1), F("M209 64L211 58H215L217 64Z", "#ffd873"));
    s.push(R(226, 69, 40, 10, "#fff", 0.6), R(225, 67.4, 42, 2.4, "#5d6b7d", 0.6), R(238, 70.5, 12, 8, "#2b3444", 1), C(244, 74.5, 2, "#ff9a3c"), R(268, 60, 11, 19, "#dfe6ec", 1, 'stroke="#9aa9b8" stroke-width=".6"'), L("M268 67H279", "#9aa9b8", 0.8), R(228, 59, 26, 5, "#d6776a", 0.6), L("M243 67l-1 -3M246 67l1 -3", "#fff", 1));
    s.push(R(303, 60, 14, 19, "#17a08b", 1), C(314, 70, 1, "#ffe27a"), R(306, 62.5, 8, 6, "#bfe9f7", 0.5), R(290, 62, 7, 9, "#f0c04a", 0.6), G(325, 79, 0.42, K.plant(0, 0, 1, n)));
    // The devices
    s.push([[191, 34.5], [258, 34], [303, 34], [198, 59], [274, 58.6], [293, 59]].map(([x, y], i) => C(x, y, 3.4, "#1c7ed6", 'opacity=".3" class="sk-glow"') + C(x, y, 1.8, i === 4 ? "#2f9e44" : "#1c7ed6", 'stroke="#fff" stroke-width=".7"')).join(""));
    s.push("</g>");
    s.push(K.bush(112, 80, 0.9, n), K.bush(350, 80, 0.8, n), K.flowers([[118, 80, "#e64980"], [104, 80, "#f5b301"], [360, 80, "#e64980"], [367, 80, "#7c4ddb"]], n));
    return s.join("");
  }};
  // ── YAML: the blackboard ──
  S.yaml = { bg: n => wallpaper(...(n ? ["#33302a", "#211f1b"] : ["#fbf3d6", "#f0e2b4"]), "", n) + skirt(n), fl: "wood", f: (n, t, x) => {
    const s = [], w = n ? "#7a5a3c" : "#c08a55", wd = n ? "#4f3823" : "#8a5f36";
    // The poster and the clock
    s.push(R(66, 12, 34, 42, n ? "#cfd7e2" : "#fff", 1.5, 'stroke="#c3a86a" stroke-width=".8"'), T(83, 39, 20, "#e8590c", "{ }"), R(71, 45, 24, 3, "#1c7ed6", 1.5));
    s.push(C(120, 20, 11, "#33415a"), C(120, 20, 8.8, "#fff"), L("M120 20L124 22", "#33415a", 1.6), A("sk-spin", C(120, 20, 8.8, "none") + L("M120 20V13.500", "#33415a", 1.4)));
    const [d, f] = grad(...(n ? ["#1f4a3c", "#16362c"] : ["#2f6d58", "#215142"]));
    s.push(R(140, 2, 176, 60, w, 2), d + R(144, 6, 168, 50, f, 1), R(140, 58, 176, 4, wd, 1), R(156, 56, 12, 2.2, "#fff", 1), R(172, 56, 8, 2.2, "#ffd257", 1), R(280, 53.4, 20, 5, "#8a5f36", 1));
    const m = 'font-family="Roboto Mono,monospace"', tx = (x, y, t, k) => `<text x="${x}" y="${y}" font-size="7.600" font-weight="500" fill="${k}" ${m}>${t}</text>`;
    s.push(tx(150, 15.6, "system_hub:", "#ffe08a"), tx(160, 25, "modules:", "#9fdcff"), tx(170, 34.4, "- watchdog", "#fff"), tx(170, 43.8, "- batteries", "#fff"), tx(160, 53.2, "purge: 30", "#9fdcff"), L("M154.500 18V51M154.500 22.600h3M154.500 51h3M164.500 27.600V41.500M164.500 32h3M164.500 41.500h3", "#fff", 0.8, 'opacity=".5"'));
    s.push(L("M244 12V52", "#fff", 0.8, 'opacity=".35" stroke-dasharray="3 3"'), L("M277 14V20M277 20H260V26M277 20H294V26", "#fff", 1.3), [[277, 12, "#ffe08a"], [260, 30, "#9fdcff"], [294, 30, "#9fdcff"]].map(([x, y, k]) => R(x - 10, y - 4, 20, 8, "none", 2, `stroke="${k}" stroke-width="1.400"`)).join(""), L("M264 45l5 5l11 -11", "#8df0ac", 2.6, 'class="sk-glow"'));
    // The teacher's desk
    s.push(shade(352, 80, 38), R(320, 60, 66, 4, w, 1.5), R(324, 64, 58, 16, wd, 1), R(328, 67, 22, 5, w, 1), R(356, 67, 22, 5, w, 1), C(334, 54, 5.6, "#e03131"), L("M334 49q0 -3 2.500 -4", "#5a3a20", 1.4), F("M335 47q4 -4 6 0q-3 2 -6 0Z", "#2f9e44"), R(346, 56, 24, 4, "#1c7ed6", 1), R(348, 52, 21, 4, "#f0c04a", 1), R(347, 48, 20, 4, "#7c4ddb", 1));
    s.push(L("M377 60V45", "#5d6b7d", 1.6), C(377, 32, 13, n ? "#2f7fc4" : "#4db4f0"), F("M368 26q8 -8 14 -3q3 5 -3 8q-7 2 -11 -5ZM374 36q8 -2 10 3q-4 6 -8 5Z", "#5cc06d"), L("M364 24a16 16 0 0 0 23 21", "#c98a2e", 2), R(369, 58, 16, 2.4, "#c98a2e", 1));
    // The pupils' desks
    s.push([[196, 0], [262, 1]].map(([x]) => R(x - 18, 68, 36, 3, w, 1) + L(`M${x - 14} 71V80M${x + 14} 71V80`, "#5d6b7d", 2) + R(x - 8, 65.6, 13, 2.6, "#fff", 0.5)).join(""));
    return s.join("");
  }};
  // ── Settings: the workshop ──
  const COG = "M12,15.5A3.5,3.5 0 0,1 8.5,12A3.5,3.5 0 0,1 12,8.5A3.5,3.5 0 0,1 15.5,12A3.5,3.5 0 0,1 12,15.5M19.43,12.97C19.47,12.65 19.5,12.33 19.5,12C19.5,11.67 19.47,11.34 19.43,11L21.54,9.37C21.73,9.22 21.78,8.95 21.66,8.73L19.66,5.27C19.54,5.05 19.27,4.96 19.05,5.05L16.56,6.05C16.04,5.66 15.5,5.32 14.87,5.07L14.5,2.42C14.46,2.18 14.25,2 14,2H10C9.75,2 9.54,2.18 9.5,2.42L9.13,5.07C8.5,5.32 7.96,5.66 7.44,6.05L4.95,5.05C4.73,4.96 4.46,5.05 4.34,5.27L2.34,8.73C2.21,8.95 2.27,9.22 2.46,9.37L4.57,11C4.53,11.34 4.5,11.67 4.5,12C4.5,12.33 4.53,12.65 4.57,12.97L2.46,14.63C2.27,14.78 2.21,15.05 2.34,15.27L4.34,18.73C4.46,18.95 4.73,19.03 4.95,18.95L7.44,17.94C7.96,18.34 8.5,18.68 9.13,18.93L9.5,21.58C9.54,21.82 9.75,22 10,22H14C14.25,22 14.46,21.82 14.5,21.58L14.87,18.93C15.5,18.67 16.04,18.34 16.56,17.94L19.05,18.95C19.27,19.03 19.54,18.95 19.66,18.73L21.66,15.27C21.78,15.05 21.73,14.78 21.54,14.63L19.43,12.97Z";
  S.settings = { bg: n => wallpaper(...(n ? ["#2c323c", "#1c2129"] : ["#e9edf2", "#d0d8e1"]), "", n), fl: "concrete", f: (n, t, x) => {
    const s = [], w = n ? "#7a5a3c" : "#c99058", wd = n ? "#4f3823" : "#94673b", st = n ? "#a9b5c6" : "#74869c";
    s.push(R(66, 3, 150, 52, w, 2), R(69, 6, 144, 46, n ? "#5a4a38" : "#e6c897", 1), Array.from({ length: 17 * 5 }, (_, i) => C(75 + (i % 17) * 8.3, 11 + ((i / 17) | 0) * 9, 0.9, n ? "#3a2f22" : "#b8935c")).join(""));
    const cog = (x, y, k, f, c) => `<g class="${c}"><path transform="translate(${x - 12 * k} ${y - 12 * k}) scale(${k})" d="${COG}" fill="${f}"/></g>`;
    // The tools
    s.push(F("M82 12a7 7 0 0 1 3 13V46a3 3 0 0 1 -6 0V25a7 7 0 0 1 -1 -12.500V19h4Z", st), R(98, 12, 6, 15, "#e03131", 2.5), R(99.8, 27, 2.4, 18, st, 1), L("M116 46V20", "#b9763a", 4), R(108, 12, 17, 9, st, 2), F("M136 14Q131 26 137 31L133 46h4L140 33L143 46h4L143 31Q149 26 144 14L141 27h-2Z", "#1c7ed6"), F("M158 12h7V40l-3.500 6l-3.500 -6Z", "#f5b301"), L("M158 18h3M158 23h4M158 28h3M158 33h4", "#5a4320", 1));
    s.push(cog(188, 24, 1.15, n ? "#8fa3bd" : "#52677f", "sk-spin"), cog(202, 42, 0.72, "#1c7ed6", "sk-rev"));
    // The workbench
    s.push(R(62, 62, 168, 5, w, 1), L("M72 67V80M220 67V80", wd, 5), R(90, 68, 40, 11, wd, 1), R(106, 72, 8, 2, "#ffe0b0", 1), R(74, 49, 38, 13, "#d9322b", 2), R(74, 47, 38, 4, "#a8231d", 1), L("M86 47v-4h14v4", "#33415a", 2), R(90, 53, 6, 4, "#ffd257", 1), R(176, 54, 26, 5, st, 1), R(180, 46, 6, 9, st, 1), R(192, 46, 6, 9, st, 1), L("M202 50h9M211 46v8", "#33415a", 2), R(186, 58, 8, 4, st));
    // The mixing desk: a slider per module
    const [d, f] = grad(...(n ? ["#3b485e", "#283345"] : ["#4a5d78", "#33445c"]));
    s.push(shade(310, 80, 74), d + R(240, 10, 138, 58, f, 4), R(246, 68, 10, 12, "#2a3545", 1), R(362, 68, 10, 12, "#2a3545", 1), R(245, 15, 128, 48, n ? "#1c2533" : "#22304a", 2));
    const on = x.modules?.length ? x.modules : [true, true, true, true];
    const gap = Math.min(13.6, 102 / on.length), knob = Math.min(9.2, gap * 0.78);
    on.forEach((v, i) => { const cx = 252 + i * gap, y = v ? 24 + ((i * 7) % 5) * 4 : 48; s.push(R(cx - 1, 21, 2, 32, "#0e1622", 1), R(cx - 1, y, 2, 53 - y, v ? "#3aa0ff" : "#4a586c", 1), R(cx - knob / 2, y - 2.6, knob, 5.2, v ? "#fff" : "#8b98a8", 1.4), led(cx, 58, v ? "#5fe08a" : "#4a586c", "", 1.6)); });
    s.push(C(365, 27, 5, "#8b98a8"), L("M365 27V23.500", "#16202f", 1.6), C(365, 41, 5, "#8b98a8"), L("M365 41L368 38.500", "#16202f", 1.6), R(360.500, 51, 9, 5, "#2f9e44", 2.5), C(367, 53.5, 1.7, "#fff"));
    s.push(G(394, 80, 1.15, K.plant(0, 0, 1, n)));
    return s.join("");
  }};
  return S;
})(SH_KIT);

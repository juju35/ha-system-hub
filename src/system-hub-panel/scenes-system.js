// ── The headers' scenes: Status, System and Security ──
import { shEsc } from "./core.js";
import { SH_KIT } from "./scene-kit.js";

export var SH_SCENES_SYSTEM = (({ K, TONE, R, C, F, L, T, G, A, led, grad, glow, shade, mark, sky, wallpaper, skirt, hillsW, starsW }) => {
  const GOOD = TONE.good;
  const ok = t => t === "good" || t === "info" || t === "idle";
  const S = {};
  // A text of the scene: an escaped value of the state, cut to what its place holds
  const say = (v, max) => { const s = String(v ?? ""); return shEsc(s.length > max ? `${s.slice(0, max - 1)}…` : s); };
  // ── Status: the control room, the house and its weather behind the window ──
  S.status = { bg: n => wallpaper(...(n ? ["#1b2436", "#101725"] : ["#dfe8f3", "#c3d1e2"]), "", n), fl: "tiles", f: (n, t, x) => {
    const c = TONE[t], g5 = x.groups || [], sc = x.score ?? 100, s = [], u = K.uid(), ct = n ? (t === "bad" ? "rainn" : "night") : t === "bad" ? "rain" : "day", fr = n ? "#3d4b62" : "#fff";
    const [d, f] = grad(...(n ? ["#14233f", "#3a5a88"] : { good: ["#7fc8f5", "#e6f5fd"], warn: ["#a9bfd3", "#fbe3c0"], bad: ["#5f6d82", "#aab2be"] }[ok(t) ? "good" : t]));
    // The window
    s.push(`<defs><clipPath id="${u}"><rect x="62" y="5" width="126" height="58"/></clipPath></defs>`, R(58, 1, 134, 66, fr, 2), `<g clip-path="url(#${u})">`, d + R(62, 5, 126, 58, f));
    s.push(t === "bad" ? "" : n ? K.moon(166, 17, 5.5) : K.sun(166, 18, 6.5), F("M62 50Q90 42 124 48T188 44V63H62Z", n ? "#214454" : "#bfe3b4"), F("M62 57Q100 50 140 55T188 53V63H62Z", n ? "#22503d" : "#8fcb70"));
    s.push(K.tree(76, 61, 0.85, n), K.tree(174, 61, 0.95, n), K.house(124, 61, 0.066, { n, lit: n || t === "bad", pv: 4 }), A("sk-drift", K.cloud(86, 17, 0.5, ct) + (ok(t) ? "" : K.cloud(152, 19, 0.75, ct) + K.cloud(116, 13, 0.6, ct))));
    if (t === "bad") s.push(L("M80 26l-3 8M92 26l-3 8M112 24l-3 8M142 28l-3 8M166 28l-3 8M178 30l-3 8", "#dbe8f5", 1.1), A("sk-blink", F("M157 27l-7 12h5l-3 10l11 -14h-6l4 -8Z", "#ffe066")));
    s.push("</g>", L("M104 5V63M146 5V63", fr, 2.2), R(56, 65, 138, 3, n ? "#55647c" : "#dfe6ee", 1));
    // The screen: the score, a line per group
    s.push(glow(268, 34, 104, 58, c, n ? 0.5 : 0.38), R(202, 1, 134, 61, n ? "#2a3548" : "#4a586e", 4), R(206, 5, 126, 53, "#0e1826", 2));
    s.push(C(235, 31, 19, "none", 'stroke="#22334b" stroke-width="6.500"'), `<circle cx="235" cy="31" r="19" fill="none" stroke="${c}" stroke-width="6.500" stroke-linecap="round" stroke-dasharray="${(119.4 * sc / 100).toFixed(1)} 200" transform="rotate(-90 235 31)"/>`, T(235, 36.4, 15, "#fff", sc));
    g5.forEach((g, i) => { const y = 12 + i * 9.6; s.push(led(268, y, TONE[g], g === "bad" ? "sk-blink" : "", 2.7), R(275, y - 2, 51, 4, "#22334b", 2), R(275, y - 2, { good: 49, info: 49, warn: 35, bad: 19 }[g] ?? 49, 4, TONE[g], 2)); });
    // The desk
    const [d1, f1] = grad(...(n ? ["#3d4b62", "#28344a"] : ["#8294ab", "#5d7089"]));
    s.push(d1 + F("M206 67H332L342 73V80H196V73Z", f1), R(198, 72, 142, 1.4, "#fff", 0, 'opacity=".25"'), [204, 226, 296, 318].map((x, i) => R(x, 74, 16, 4, "#1c2738", 1) + led(x + 4, 76, i % 2 ? "#3aa0ff" : GOOD) + led(x + 9, 76, i === 2 ? c : "#ffb020")).join(""));
    // The beacon
    s.push(R(364, 40, 5, 40, n ? "#4a5668" : "#7a8799"), R(357, 76, 19, 4, n ? "#4a5668" : "#7a8799", 1), ok(t) ? "" : A("sk-blink", F("M366 30L340 16V44ZM367 30L396 16V44Z", c, 'opacity=".34"')), R(358, 37, 17, 4, "#2a3240", 1), F("M360 37V30a6.500 6.500 0 0 1 13 0V37Z", c), R(363, 27, 2.4, 7, "#fff", 1.2, 'opacity=".6"'), G(394, 80, 0.95, K.plant(0, 0, 1, n)));
    return s.join("");
  }};
  // ── Resources: the machine room ──
  S.system = { bg: n => wallpaper(...(n ? ["#2b2a33", "#1d1e28"] : ["#f3e2d6", "#e2c6b4"]), "brick", n), fl: "concrete", f: (n, t, x) => {
    const c = TONE[t], s = [], pipe = n ? "#6e7c90" : "#8fa0b3", pd = n ? "#4c586a" : "#6c7e92";
    s.push(L("M20 9H330Q340 9 340 19V34", pipe, 6), L("M20 7.500H330", "#fff", 1.2, 'opacity=".45"'), [70, 130, 190, 250].map(q => R(q + 2, 4, 5, 10, pd, 1)).join(""));
    // One dial per value read, its green, amber and red arcs from the module's thresholds
    (x.gauges || []).slice(0, 4).forEach(({ label, value, unit, warn, bad, tone }, i) => {
      const cx = 92 + i * 52, y = 42, at = (p) => ((-210 + 2.4 * Math.max(0, Math.min(100, p))) * Math.PI) / 180;
      const pt = (p, r) => `${(cx + Math.cos(at(p)) * r).toFixed(1)} ${(y + Math.sin(at(p)) * r).toFixed(1)}`;
      s.push(L(`M${cx} 12V22`, pipe, 5), tone === "good" ? "" : glow(cx, y, 32, 32, TONE[tone], 0.55), C(cx, y, 22.5, n ? "#8a6a34" : "#c99a4a"), C(cx, y, 19.6, n ? "#dfe5ec" : "#fff"));
      for (const [from, to, k] of [[0, warn - 1.5, GOOD], [warn, bad - 1.5, TONE.warn], [bad, 100, TONE.bad]]) if (to > from) s.push(L(`M${pt(from, 15.6)}A15.600 15.600 0 ${to - from > 75 ? 1 : 0} 1 ${pt(to, 15.6)}`, k, 3));
      s.push(L(`M${cx} ${y}L${pt(value, 12.5)}`, "#1d2a3c", 2, tone === "bad" ? 'class="sk-glow"' : ""), C(cx, y, 2.4, "#1d2a3c"), T(cx, y + 13.5, 6, "#33445a", `${Math.round(value)}${unit}`), R(cx - 17, 67, 34, 9, n ? "#39465a" : "#33445a", 2), T(cx, 73.8, 6.6, "#fff", say(label, 7)));
    });
    // The processor and its fan
    const [d, f] = grad(...(n ? ["#46546c", "#2e3a4e"] : ["#5f7a9c", "#41597a"]));
    s.push(shade(346, 80, 38), d + R(314, 32, 64, 48, f, 3), [36, 44, 52, 60, 68].map(y => R(308, y, 7, 4, "#d9b45a", 1) + R(377, y, 7, 4, "#d9b45a", 1)).join(""), C(346, 55, 20, "#16202f"), `<g class="${ok(t) ? "sk-spin" : "sk-fast"}">` + C(346, 55, 18, "#16202f") + [0, 60, 120, 180, 240, 300].map(a => `<path transform="rotate(${a} 346 55)" d="M346 55Q340 43 347 38Q356 42 346 55Z" fill="${n ? "#8fa3bd" : "#c9d8ea"}"/>`).join("") + "</g>", C(346, 55, 4, c), led(319, 37, c, ok(t) ? "" : "sk-blink", 2));
    if (!ok(t)) s.push(A("sk-float", L("M326 28q-4 -5 0 -9t0 -9M344 28q-4 -5 0 -9t0 -9M362 28q-4 -5 0 -9t0 -9", t === "bad" ? "#ff7a5a" : n ? "#d6dee9" : "#fff", 2.4, 'opacity=".85"')));
    return s.join("");
  }};
  // ── Host health: the sickroom ──
  S.system_host = { bg: n => wallpaper(...(n ? ["#1e3038", "#15222b"] : ["#e3f5f2", "#c4e5e0"]), "tile", n) + R(0, 56, 900, 24, n ? "#1c4a49" : "#8fd0c6", 0, 'opacity=".55"'), fl: "tiles", f: (n, t, x) => {
    const c = TONE[t], s = [], w = n ? "#c9d3de" : "#fff", e = n ? "#8492a4" : "#b9c6d2";
    // The medicine cabinet
    s.push(R(70, 8, 38, 34, w, 2, `stroke="${e}"`), R(74, 12, 30, 26, n ? "#23404a" : "#d9f1f5", 1), R(74, 24.5, 30, 1.6, e), F("M86 14h6v3.500h3.500v0V22H92v0h-6v0h-3.500v-4.500H86Z", "#2f9e44"), [[77, "#f08c00"], [83, "#1c7ed6"], [89, "#e64980"], [96, "#2f9e44"]].map(([x, k]) => R(x, 29, 4.4, 8, k, 1) + R(x + 0.8, 27.4, 2.8, 2, "#fff")).join(""));
    // The drip
    s.push(L("M130 80V10H142", e, 2), L("M122 80H138", e, 2.4), R(138, 11, 10, 15, n ? "#7fc4d8" : "#bfe8f4", 2, `stroke="${e}" stroke-width=".8"`), R(138, 19, 10, 7, "#4db6d8", 2), L("M143 26Q143 44 164 50", "#4db6d8", 1.2, 'class="sk-dash"'));
    // The bed and the mini PC
    s.push(shade(210, 80, 56), L("M166 66V80M254 66V80M166 74H254", e, 2.4), R(156, 60, 108, 7, w, 3, `stroke="${e}" stroke-width=".8"`), R(156, 55, 30, 7, n ? "#a9c7cf" : "#d5eef0", 3));
    const [d, f] = grad(...(n ? ["#516078", "#333f54"] : ["#5d7390", "#3e526d"]));
    s.push(d + R(172, 33, 74, 27, f, 4), R(178, 39, 34, 3, "#1b2738", 1.5), R(178, 45, 34, 3, "#1b2738", 1.5), R(178, 51, 22, 5, "#1b2738", 1), led(238, 40, c, ok(t) ? "" : "sk-blink", 2.2), led(231, 40, GOOD), C(222, 49, 1.3, "#1b2738"), C(234, 49, 1.3, "#1b2738"), L(ok(t) ? "M224 53q4 3 8 0" : "M224 55q4 -3 8 0", "#1b2738", 1.3), C(222, 49, 0.1, "#fff"));
    if (!ok(t)) s.push(`<g transform="rotate(-18 184 34)">${R(172, 30, 24, 8, "#f3c9a0", 4)}${R(180, 30, 8, 8, "#e4ad7c")}</g>`, L("M242 47l14 -10", "#fff", 3), L("M243 46l9 -6.500", TONE.bad, 1.4), C(257, 36, 2.4, "#fff"));
    s.push(L("M182 33Q176 12 196 14Q212 17 206 33", n ? "#8e9db3" : "#33465e", 2.2), C(206, 37, 4.6, n ? "#c3ccd8" : "#dfe6ee", 'stroke="#7c8b9d"'), C(206, 37, 1.8, "#7c8b9d"));
    // The monitor on its trolley
    s.push(shade(322, 80, 30), L("M322 58V74M304 74H340", e, 3), C(306, 77.5, 2.5, "#33465e"), C(338, 77.5, 2.5, "#33465e"), R(284, 8, 76, 50, w, 4, `stroke="${e}"`), R(289, 13, 66, 34, "#0d1d26", 2), L({ good: "M291 32H304l3 -5l4 14l5 -24l5 21l3 -6h28", warn: "M291 32H300l3 -5l4 12l4 -20l4 17l3 -4h6l3 -5l4 12l4 -20l4 17l3 -4h9", bad: "M291 34h8l3 -16l5 24l4 -20l3 14l4 -22l5 26l4 -12h26" }[ok(t) ? "good" : t], c, 2, 'class="sk-glow"'), T(345, 23, 8, c, { good: "OK", warn: "!", bad: "!!" }[t] || "OK"), led(292, 52, GOOD), led(298, 52, "#ffb020"), R(330, 50, 22, 4, e, 2));
    s.push(R(376, 26, 14, 20, w, 2, `stroke="${e}"`), R(376, 26, 14, 5, TONE.idle, 1), L("M379 35h8M379 38h8M379 41h5", e, 1.1));
    return s.join("");
  }};
  // ── Containers: the harbour ──
  S.containers = { bg: n => (n ? sky("#122140", "#2f527c") + starsW : sky("#8fcdf5", "#e9f6fd")) + F("M0 62H900V81H0Z", n ? "#14385f" : "#4ea6d9") + L("M30 70q5 -3 10 0t10 0M190 72q5 -3 10 0t10 0M330 68q5 -3 10 0t10 0", "#fff", 1, 'opacity=".5"'), fl: "sea", f: (n, t, x) => {
    const c = TONE[t], s = [];
    s.push(n ? K.moon(76, 15, 6) : K.sun(76, 17, 7), A("sk-drift", K.cloud(118, 18, 0.65, n ? "night" : "day") + K.cloud(262, 14, 0.5, n ? "night" : "day")));
    s.push(n ? "" : L("M150 30q3 -3 5 0q2 -3 5 0M166 24q2.500 -2.500 4 0q2 -2.500 4 0", "#4a6076", 1.2));
    const box = (x, y, k, o = "") => { const w = 26, h = 11.5; return `<g ${o}>${R(x, y, w, h, k, 0.8)}${L([4, 8, 12, 16, 20].map(i => `M${x + i} ${y + 2}v${h - 4}`).join(""), "#000", 1, 'opacity=".2"')}${R(x, y, w, 1.4, "#fff", 0, 'opacity=".35"')}</g>`; };
    const col = n ? ["#a83b32", "#1f6aa5", "#c2831a", "#2f7d4a", "#5d4a9c"] : ["#e2503f", "#2a8bd6", "#f5a623", "#3aa65d", "#7a62c9"];
    // The ship
    s.push(A("sk-float", box(94, 37, col[1]) + box(121, 37, col[3]) + box(148, 37, col[0]) + box(94, 25, col[2]) + box(121, 25, col[4]) + R(180, 20, 20, 29, n ? "#c3ccd8" : "#fff", 1) + R(178, 18, 24, 4, n ? "#8593a5" : "#dbe4ec", 1) + [183, 189, 195].map(x => R(x, 25, 4, 4, n ? "#ffd86b" : "#3a87b5")).join("") + [183, 189, 195].map(x => R(x, 34, 4, 4, n ? "#ffd86b" : "#3a87b5")).join("") + R(187, 8, 6, 11, "#e03131") + R(187, 8, 6, 3, "#22303f") + F("M80 48.500H212L202 76H94Q84 68 80 48.500Z", n ? "#22364f" : "#24486e") + F("M86.500 66H205.500L202 76H94Q89 72 86.500 66Z", n ? "#8f2d25" : "#c8392c") + C(94, 56, 2, "#fff", 'opacity=".8"')));
    // The quay and its stack
    s.push(R(232, 66, 200, 24, n ? "#3b444f" : "#a3adb7"), R(232, 66, 200, 2.4, n ? "#5a6572" : "#cfd6dc"), [246, 280, 314, 348, 382].map(x => R(x, 72, 12, 9, "#20262e", 3)).join(""));
    s.push(box(318, 54.5, col[1]) + box(345, 54.5, col[2]) + box(372, 54.5, col[3]) + box(331, 43, col[4]) + box(358, 43, col[0]) + box(345, 31.5, col[3]));
    // The gantry crane
    const y = n ? "#c98a12" : "#f5b301", yd = n ? "#93640b" : "#c98a00";
    s.push(L("M254 66L262 8M302 66L294 8", y, 4), L("M257 44H299M259 28H297M257 44L297 28M299 44L259 28", yd, 1.6), R(150, 5, 168, 5, y, 1), L("M278 -4L170 6M278 -4L312 6", yd, 1.4), R(268, 10, 14, 9, n ? "#c3ccd8" : "#fff", 1), R(270, 12, 6, 4, "#3a87b5"));
    s.push(R(218, 9, 12, 4, "#33415a", 1), `<g class="sk-sway">` + L("M220 13V26M228 13V26", "#33415a", 1) + R(212, 25, 24, 2.4, "#33415a") + box(211, 27, ok(t) ? col[2] : c) + "</g>");
    if (!ok(t)) s.push(mark(238, 27, t, t === "warn" ? "↑" : ""));
    return s.join("");
  }};
  // ── Database: the archives ──
  S.database = { bg: n => wallpaper(...(n ? ["#2a2430", "#1c1822"] : ["#f1e6d3", "#dfcba9"]), "", n), fl: "dark", f: (n, t, x) => {
    const c = TONE[t], s = [], w = n ? "#5e4532" : "#a9764a", wd = n ? "#3f2d20" : "#7d5432", bk = ["#c0453a", "#2f6fb3", "#d9982b", "#3f8f5a", "#7459b0", "#cf6a3c"];
    const shelfU = (x, W) => { let o = R(x, 2, W, 78, wd, 1) + R(x + 3, 5, W - 6, 72, n ? "#2a1e16" : "#5f3d24"); [0, 1, 2].forEach(r => { const y = 5 + r * 24; let q = x + 5, i = r * 3 + (x % 5); while (q < x + W - 11) { const k = i++ % 6, bw = [5, 4, 6, 5, 7, 4][k], bh = [17, 14, 18, 15, 16, 19][k]; if (k === 4) { o += R(q, y + 21 - 13, 13, 13, n ? "#9a8058" : "#d9b683", 1) + R(q + 3.5, y + 13, 6, 2.6, "#fff", 0.5); q += 14.5; } else { o += R(q, y + 21 - bh, bw, bh, bk[(k + r) % 6], 0.6, n ? 'opacity=".75"' : "") + R(q + 1, y + 24 - bh, bw - 2, 1.2, "#fff", 0, 'opacity=".5"'); q += bw + 0.7; } } o += R(x, y + 21, W, 3.4, w); }); return o; };
    s.push(shelfU(66, 82), shelfU(150, 64));
    s.push(L("M176 80L190 4M190 80L204 4", n ? "#8a6a42" : "#e0ae6a", 2.4), L([14, 26, 38, 50, 62, 74].map(y => { const k = (80 - y) / 76 * 14; return `M${176 + k} ${y}H${190 + k}`; }).join(""), n ? "#8a6a42" : "#e0ae6a", 2));
    // The cylinders
    s.push(glow(278, 42, 62, 48, t === "good" ? "#3aa0ff" : c, 0.45), shade(278, 80, 40));
    [0, 1, 2].forEach(i => { const y = 74 - i * 21, k = i === 2 && t !== "good" ? [c, "#c96f00", "#ffd08a"] : n ? ["#2f7fd1", "#1b508c", "#6fb1ee"] : ["#3b97ea", "#1f69b8", "#9fd0fb"], [d, f] = grad(k[0], k[1], 1); s.push(d + F(`M246 ${y - 16}V${y}a32 7 0 0 0 64 0V${y - 16}Z`, f), `<ellipse cx="278" cy="${y - 16}" rx="32" ry="7" fill="${k[2]}"/>`, `<ellipse cx="278" cy="${y - 16}" rx="25" ry="4.600" fill="${k[0]}" opacity=".55"/>`, led(296, y - 3, "#fff", i === 0 ? "sk-blink" : "", 1.8), led(302, y - 4, "#9dffb0", "", 1.8)); });
    // The lamp, the table, the cards
    s.push(L("M340 0V12", n ? "#6b7585" : "#4a4238", 1.4), F("M328 20Q328 11 340 11T352 20Z", n ? "#2f7d5a" : "#2f8f63"), glow(340, 34, 42, 30, "#ffd873", n ? 0.6 : 0.5), C(340, 21, 3, "#fff3b0"));
    s.push(R(320, 56, 62, 4, w, 1), L("M326 60V80M376 60V80", wd, 3), R(328, 47, 18, 9, n ? "#9a8058" : "#d9b683", 1), L("M331 47v-3h4v3M337 47v-4h4v4", "#fff", 1.6), R(334, 50.5, 6, 2.4, "#fff"));
    const N = t === "good" ? 2 : 8; s.push(Array.from({ length: N }, (_, i) => R(354 + (i % 3) - 1, 53.6 - i * 3, 20, 2.6, i % 2 ? "#fff" : n ? "#c3cad4" : "#e7edf3", 0.5, 'stroke="#8b98a8" stroke-width=".3"')).join(""));
    if (t !== "good") s.push(mark(364, 22, t, "↑"));
    return s.join("");
  }};
  // ── Startup: the launch pad ──
  S.startup = { bg: n => (n ? sky("#0c1530", "#3a2f63") + starsW : sky("#6fb4ec", "#ffe3c9")) + F("M0 72Q150 62 320 69T900 64V81H0Z", n ? "#2a2c4d" : "#d9a978"), fl: "concrete", f: (n, t, x) => {
    const c = TONE[t], s = [], st = n ? "#8593a8" : "#6b7c90";
    s.push(n ? K.moon(80, 17, 6) : K.sun(80, 20, 7, "#ff9a3c"), A("sk-drift", K.cloud(114, 28, 0.6, n ? "night" : "warm") + K.cloud(330, 14, 0.55, n ? "night" : "warm")));
    // The service tower
    s.push(R(196, 4, 4, 76, "#d9480f"), R(220, 4, 4, 76, "#d9480f"), L([6, 20, 34, 48, 62].map(y => `M198 ${y}L222 ${y + 14}M222 ${y}L198 ${y + 14}M198 ${y}H222`).join(""), n ? "#a23c12" : "#f06a2a", 1.6), L("M209 4V-4", st, 1.4), led(209, 1, TONE.bad, "sk-blink", 2), R(222, 24, 22, 3.4, st), R(222, 46, 20, 3.4, st));
    // The smoke
    s.push(A("sk-float", [[232, 77, 9], [246, 80, 11], [262, 82, 12], [280, 80, 12], [296, 78, 9], [308, 81, 7], [220, 81, 6]].map(([x, y, r]) => C(x, y, r, n ? "#77809c" : "#fff", 'opacity=".95"')).join("") + [[240, 82, 8], [270, 84, 9], [290, 84, 8]].map(([x, y, r]) => C(x, y, r, n ? "#5d6684" : "#dbe3ea")).join("")));
    // The rocket
    const [d, f] = grad("#ffffff", n ? "#aab4c6" : "#cfd9e4", 1);
    s.push(A("sk-glow", F("M257 66Q264 84 271 66Z", "#ffb020") + F("M260 66Q264 77 268 66Z", "#fff3b0")), d + F("M250 58V28Q250 12 264 4Q278 12 278 28V58Z", f), F("M253.500 16Q258 7.500 264 4Q270 7.500 274.500 16Z", "#e03131"), F("M250 44L240 58V66L250 60ZM278 44L288 58V66L278 60Z", "#e03131"), R(254, 58, 20, 6, "#33415a", 1), C(264, 28, 6.4, "#33415a"), C(264, 28, 4.6, "#6cc4f5"), L("M261 27a3.400 3.400 0 0 1 3 -2.600", "#fff", 1.2), R(250, 41, 28, 3.4, "#1c7ed6"));
    // How long the startup took
    s.push(L("M326 46V80M362 46V80", st, 3), R(312, 24, 66, 30, "#141c2b", 3, `stroke="${st}" stroke-width="1.600"`), T(345, 45, String(x.text || "").length > 5 ? 13 : 17, c === TONE.good ? "#5fe08a" : "#ffb020", say(x.text || "—", 6), 'font-family="Roboto Mono,ui-monospace,monospace"'));
    s.push(...["bad", "warn", "good"].map((g, i) => led(388, 28 + i * 9, g === t ? TONE[g] : "#47526a", "", 3.4)));
    s.push(R(120, 58, 50, 22, n ? "#4a5670" : "#eef2f6", 1), F("M116 58H174L168 51H122Z", n ? "#39445a" : "#8b9bb0"), [126, 138, 150].map(x => R(x, 63, 8, 6, n ? "#ffd86b" : "#7fbfe8")).join(""), R(161, 66, 6, 14, "#55657d"), L("M145 51V38", st, 1.4), F("M136 40Q145 48 154 40Z", n ? "#a9b4c6" : "#fff", `stroke="${st}"`));
    if (t === "warn") s.push(mark(300, 40, "warn"));
    return s.join("");
  }};
  // ── Logins: the castle gate ──
  S.security = { bg: n => (n ? sky("#121c38", "#374a75") + starsW : sky("#93cdf3", "#eef8fd")) + hillsW(n), fl: "grass", f: (n, t, x) => {
    const c = TONE[t], s = [], a = n ? "#6a7488" : "#c3cad3", b = n ? "#545d70" : "#a9b2bd", dk = n ? "#3a4254" : "#7e8896", u = K.uid();
    s.push(n ? K.moon(72, 16, 6) : K.sun(72, 18, 7), A("sk-drift", K.cloud(110, 22, 0.6, n ? "night" : "day") + K.cloud(388, 18, 0.6, n ? "night" : "day")));
    const st = `<defs><pattern id="${u}" width="16" height="10" patternUnits="userSpaceOnUse"><path d="M0 .5H16M0 5.500H16M4 .5V5.500M12 5.500V10.500" stroke="#26303f" stroke-width=".7" opacity=".28" fill="none"/></pattern></defs>`;
    const cren = (x, w, y) => { let o = ""; for (let i = 0; i < w; i += 9) o += R(x + i, y - 5, 5.4, 6, a); return o; };
    const wallS = (x, y, w, k) => R(x, y, w, 80 - y, k) + R(x, y, w, 80 - y, `url(#${u})`);
    s.push(st, wallS(182, 38, 200, b), cren(182, 200, 38), wallS(196, 20, 34, a), wallS(330, 20, 34, a), R(192, 16, 42, 6, a), R(326, 16, 42, 6, a), cren(192, 42, 16), cren(326, 42, 16), wallS(238, 28, 84, a), cren(238, 84, 28));
    for (const x of [213, 347]) s.push(L(`M${x} 11V-3`, dk, 1.4), `<g transform="translate(${x} -2)"><path d="M0 0H18L13 4L18 8H0Z" fill="${c}"/></g>`, F(`M${x - 3.5} 42V32a3.500 3.500 0 0 1 7 0V42Z`, n ? "#ffd86b" : "#3b4760"));
    // The gate and its portcullis
    s.push(F("M258 80V54a22 22 0 0 1 44 0V80Z", dk), F("M262 80V54a18 18 0 0 1 36 0V80Z", "#231a16"), L("M268 80V43M274 80V38M280 80V36M286 80V38M292 80V43M262 50H298M262 60H298M262 70H298", n ? "#8a95a8" : "#5c6878", 2.2));
    s.push(F("M280 34l9 3.400v6.600c0 6 -4 9.800 -9 12c-5 -2.200 -9 -6 -9 -12v-6.600Z", c, 'stroke="#fff" stroke-width="1.400"'), t === "bad" ? L("M277 42l6 6M283 42l-6 6", "#fff", 1.9) : t === "warn" ? L("M280 40v6M280 49.500v.1", "#fff", 2) : L("M276.500 45l2.600 2.700l4.600 -5.200", "#fff", 1.9));
    for (const x of [250, 310]) s.push(glow(x, 48, 15, 15, "#ffb545", n ? 0.9 : 0.5), R(x - 1, 50, 2, 9, "#4a3222"), A("sk-glow", F(`M${x} 41q5 5 2.500 9h-5q-2.500 -4 2.500 -9Z`, "#ff9a1f")));
    // The visitors turned away
    if (t !== "good") { const bot = (x, k) => shade(x, 80, 8) + R(x - 6, 66, 12, 11, "#2b3344", 2.5) + R(x - 7, 55, 14, 10, "#2b3344", 3) + led(x - 2.8, 60, k, "sk-blink", 1.5) + led(x + 2.8, 60, k, "sk-blink", 1.5) + L(`M${x} 55v-4M${x - 4} 77v3M${x + 4} 77v3`, "#2b3344", 1.8) + C(x, 50, 1.6, k); const L2 = t === "bad" ? [110, 134, 158] : [150]; s.push(L2.map(x => bot(x, "#ff5b5b")).join(""), L("M176 44Q188 56 178 68", c, 2.4), L("M183 40Q197 56 185 72", c, 2, 'opacity=".5"'), t === "bad" ? mark(134, 36, "bad", x.count > 99 ? "99+" : x.count || "") : ""); }
    s.push(K.tree(384, 80, 0.95, n), K.bush(236, 80, 0.8, n), K.bush(326, 80, 0.8, n));
    return s.join("");
  }};
  // ── Accounts: the reception desk and its keys ──
  S.security_accounts = { bg: n => wallpaper(...(n ? ["#33232c", "#21171f"] : ["#fbe4dc", "#f0c9bd"]), "stripe", n), fl: "dark", f: (n, t, x) => {
    const c = TONE[t], s = [], w = n ? "#6e4b32" : "#a8683b", wd = n ? "#482f1f" : "#7a4726";
    s.push(R(84, 5, 168, 52, wd, 3), R(88, 9, 160, 44, n ? "#3b2719" : "#c98f5c", 1.5));
    const key = (x, y, k, cls) => L(`M${x - 5} ${y}H${x + 5}`, "#e7c25a", 2) + `<g class="${cls}">` + C(x, y + 5, 3.3, "none", 'stroke="#e7c25a" stroke-width="2"') + L(`M${x} ${y + 8}V${y + 16}M${x} ${y + 13}h3M${x} ${y + 16}h3`, "#e7c25a", 2) + R(x - 9, y + 4, 5, 9, k, 1) + "</g>";
    const tags = ["#2f80ed", "#2f9e44", "#e64980", "#7c4ddb", "#0c8577", "#f08c00"];
    for (let r = 0; r < 2; r++) for (let i = 0; i < 6; i++) { const x = 103 + i * 26, y = 13 + r * 21; if (r === 1 && i === 4 && t !== "good") { s.push(glow(x, y + 8, 18, 14, c, 0.9), key(x, y, c, "sk-sway")); continue; } if (r === 0 && i === 2) { s.push(L(`M${x - 5} ${y}H${x + 5}`, "#e7c25a", 2)); continue; } s.push(key(x, y, tags[(i + r) % 6], "")); }
    // The badges
    const id = (x, k, hair, bad) => R(x, 9, 24, 32, n ? "#cfd6df" : "#fff", 2.5, 'stroke="#9aa7b6" stroke-width=".7"') + R(x, 9, 24, 7, k, 2) + C(x + 12, 23.5, 4.4, "#f0bf98") + F(`M${x + 7.4} 22.500a4.600 4.600 0 0 1 9.200 0q-4.600 -2.500 -9.200 0Z`, hair) + F(`M${x + 5} 34Q${x + 5} 28 ${x + 12} 28T${x + 19} 34Z`, k) + L(`M${x + 6} 37.500h12`, "#9aa7b6", 1.4) + (bad ? mark(x + 23, 11, t, "", 5.4) : "");
    s.push(id(270, "#1c7ed6", "#4a3222"), id(300, "#2f9e44", "#d39a4a"), id(330, t === "good" ? "#7c4ddb" : c, "#22262e", t !== "good"));
    // The counter
    const [d, f] = grad(w, wd);
    s.push(d + R(74, 62, 298, 18, f), R(68, 58, 310, 5, n ? "#8d6343" : "#d69a63", 1.5), [100, 160, 220, 280, 340].map(x => R(x - 22, 66, 44, 11, "#000", 1.5, 'opacity=".13"')).join(""));
    s.push(F("M118 58a10 9 0 0 1 20 0Z", "#f2c94c"), R(115, 56.4, 26, 2.2, "#a97b1e", 1), C(128, 48, 1.7, "#a97b1e"), L("M121 54a7 6 0 0 1 4 -4", "#fff", 1.3));
    s.push(F("M176 57L180 49H204L206 57Z", n ? "#c9d1db" : "#fff", 'stroke="#8b98a8" stroke-width=".6"'), F("M206 57L204 49H228L234 57Z", n ? "#b4bdc9" : "#eef2f6", 'stroke="#8b98a8" stroke-width=".6"'), L("M183 52h17M182 54.500h17M209 52h16M210 54.500h17", "#7f8ea0", 0.8), L("M226 54L240 44", "#1c7ed6", 1.8));
    s.push(L("M354 57V46", "#b98a2e", 2), F("M343 47L348 33H360L365 47Z", n ? "#ffd98a" : "#fff0c4", 'stroke="#d9ac4c" stroke-width=".7"'), A("sk-glow", glow(354, 48, 34, 26, "#ffcf66", n ? 0.55 : 0.25)), R(347, 56, 14, 2.4, "#b98a2e", 1), G(392, 80, 1.3, K.plant(0, 0, 1, n)));
    return s.join("");
  }};
  // ── Add-ons and config: the vault ──
  S.security_system = { bg: n => wallpaper(...(n ? ["#262f3d", "#1a212c"] : ["#dde3ea", "#bcc6d1"]), "stone", n), fl: "concrete", f: (n, t, x) => {
    const c = TONE[t], s = [], m1 = n ? "#8b98ab" : "#dfe6ed", m2 = n ? "#566277" : "#98a6b6", dk = n ? "#2e3848" : "#5d6b7d";
    // The boxes, one per add-on
    s.push(R(72, 8, 130, 66, dk, 2));
    const pz = "M-5 -5H-1.600a1.900 1.900 0 1 1 3.200 0H5V-1.600a1.900 1.900 0 1 1 0 3.200V5H-5Z", pc = ["#2f80ed", "#f08c00", "#2f9e44", "#e64980", "#7c4ddb", "#0c8577", "#d9480f", "#1c9bd1"];
    for (let r = 0; r < 3; r++) for (let i = 0; i < 4; i++) { const x = 76 + i * 31, y = 11 + r * 21, k = r * 4 + i, op = t !== "good" && k === 6; if (op) s.push(R(x, y, 29, 19, "#141b26", 1), glow(x + 14, y + 10, 20, 14, c, 0.9), G(x + 14, y + 10, 1.05, F(pz, c)), F(`M${x} ${y}L${x - 9} ${y + 4}V${y + 22}L${x} ${y + 19}Z`, m1)); else s.push(R(x, y, 29, 19, m1, 1), R(x, y, 29, 1.4, "#fff", 0, 'opacity=".5"'), G(x + 10, y + 10, 0.85, F(pz, pc[k % 8])), C(x + 23, y + 10, 2, dk), R(x + 22.4, y + 10, 1.2, 4, dk)); }
    // The round door
    const [d, f] = grad(m1, m2);
    s.push(R(222, 0, 126, 80, m2), R(226, 0, 118, 80, dk), C(285, 42, 38, "#141b26"), glow(285, 42, 60, 48, c, 0.5));
    const door = d + C(285, 42, 35, m2) + C(285, 42, 32.5, f) + C(285, 42, 24, "none", `stroke="${m2}" stroke-width="2"`) + [0, 45, 90, 135, 180, 225, 270, 315].map(a => `<circle transform="rotate(${a} 285 42)" cx="313.500" cy="42" r="2" fill="${dk}"/>`).join("") + `<g class="sk-spin">${C(285, 42, 13, "none", `stroke="${dk}" stroke-width="3"`)}${L("M285 25V59M268 42H302M273 30L297 54M297 30L273 54", dk, 2.6)}</g>` + C(285, 42, 5.5, c) + C(285, 42, 2.4, "#fff");
    s.push(door, R(316, 28, 8, 8, dk, 1), R(316, 48, 8, 8, dk, 1), [14, 40, 66].map(y => R(341, y - 4, 10, 9, m1, 1.5)).join(""));
    // The keypad and its light
    s.push(R(362, 28, 20, 30, m1, 2.5, `stroke="${m2}"`), R(365, 31, 14, 7, "#10202c", 1), T(372, 36.9, 5.4, c, t === "good" ? "OK" : "!!"), [0, 1, 2].map(r => [0, 1, 2].map(i => R(365.5 + i * 4.8, 41 + r * 5, 3.6, 3.4, dk, 0.8)).join("")).join(""), led(372, 14, c, ok(t) ? "" : "sk-blink", 4), ok(t) ? "" : glow(372, 14, 22, 18, c, 0.8), R(366, 17, 12, 3, dk, 1));
    if (t !== "good") s.push(mark(174, 16, t));
    return s.join("");
  }};
  // ── Outbound: the ground station ──
  S.security_outbound = { bg: n => (n ? sky("#0b1330", "#35356b") + starsW : sky("#5f9fe0", "#dcecfb")) + F("M0 74Q120 60 250 70T500 60T900 68V81H0Z", n ? "#27405a" : "#7fb89a"), fl: "grass", f: (n, t, x) => {
    const c = TONE[t], s = [], me = n ? "#c3ccda" : "#fff", ed = n ? "#7d8aa0" : "#8fa1b5";
    s.push(A("sk-drift", K.cloud(170, 14, 0.5, n ? "night" : "day")));
    // The globe
    const [d, f] = grad(...(n ? ["#2f7fc4", "#17406f"] : ["#5cc0f5", "#1f7fc9"])), u = K.uid(), gr = n ? "#3f9a62" : "#5cc06d";
    s.push(glow(322, 38, 58, 54, "#8fd0ff", 0.5), d + C(322, 38, 33, f), `<defs><clipPath id="${u}"><circle cx="322" cy="38" r="33"/></clipPath></defs><g clip-path="url(#${u})">`, F("M296 12q14 -6 22 2q6 8 -2 14q-4 8 -12 6q-8 -4 -12 -10ZM306 40q10 -4 16 4q4 10 -4 18q-4 10 -8 12q-6 -14 -8 -22ZM332 14q14 -8 26 4v18q-10 6 -14 -2q-12 -4 -12 -20ZM338 44q10 -4 16 4q0 14 -8 18q-10 -4 -8 -22Z", gr), L("M289 38H355M294 22H350M294 54H350M322 5V71", "#fff", 0.6, 'opacity=".35"'), `<ellipse cx="322" cy="38" rx="16" ry="33" fill="none" stroke="#fff" stroke-width=".6" opacity=".35"/></g>`, L("M298 20a29 29 0 0 1 12 -11", "#fff", 2, 'opacity=".7"'));
    // The dish
    s.push(shade(152, 80, 24), F("M138 80L146 56H156L166 80Z", ed), L("M150 58L156 80M144 70H161", n ? "#5c6980" : "#6c7e92", 1.6), `<g transform="rotate(38 152 46)">` + F("M126 40a26 26 0 0 0 52 0Z", me, `stroke="${ed}"`) + `<ellipse cx="152" cy="40" rx="26" ry="6" fill="${n ? "#93a0b5" : "#dbe5ee"}" stroke="${ed}"/>` + L("M136 40L152 18L168 40", ed, 1.4) + C(152, 17, 3, "#e03131") + "</g>");
    // The satellite
    s.push(A("sk-float", `<g transform="translate(232 12) rotate(-16)">${R(-22, -5, 14, 10, "#2f6fd1", 1, 'stroke="#bcd3f5" stroke-width=".7"')}${R(8, -5, 14, 10, "#2f6fd1", 1, 'stroke="#bcd3f5" stroke-width=".7"')}${L("M-15 -5V5M15 -5V5M-8 0H8", "#bcd3f5", 0.8)}${R(-5, -6, 10, 12, "#f0c04a", 1.5)}${C(0, 8, 2.4, me)}</g>`));
    // The house and its links
    s.push(K.house(92, 80, 0.043, { n, lit: true, pv: 0 }), K.bush(118, 80, 0.7, n), K.tree(64, 80, 0.75, n));
    const arc = (p, k, w = 2) => L(p, k, w, 'class="sk-dash"');
    s.push(arc("M172 32Q206 2 226 14", n ? "#9fd8ff" : "#fff"), arc("M240 14Q280 2 306 22", n ? "#9fd8ff" : "#fff"), arc("M242 18Q290 12 344 22", "#5fe08a"), arc("M176 40Q240 34 312 50", t === "good" ? "#5fe08a" : c, 2.4));
    s.push(...[[306, 22, GOOD], [344, 22, GOOD], [312, 50, t === "good" ? GOOD : c]].map(([x, y, k]) => C(x, y, 5, k, 'opacity=".3" class="sk-glow"') + C(x, y, 2.6, k, 'stroke="#fff" stroke-width=".9"')));
    if (t !== "good") s.push(mark(262, 46, t, "?"));
    s.push(L("M384 80V34M378 80L384 52L390 80M380 66h8", ed, 1.6), led(384, 32, TONE.bad, "sk-blink", 2.2), K.bush(366, 80, 0.8, n));
    return s.join("");
  }};
  return S;
})(SH_KIT);

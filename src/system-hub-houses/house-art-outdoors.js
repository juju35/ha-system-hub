// ── Outside: what stands on the grass, a terrace or a balcony, in the open air ──
import { HR_FLOOR, hrC, hrCat, hrE, hrG, hrGrain, hrHalo, hrL, hrLeafy, hrN, hrP, hrPot, hrR, hrSh, hrU, hrWindow } from "./house-art-kit.js";
import { hrArmchair, hrChair, hrCross, hrRug } from "./house-art-indoors.js";

export const hrSun = (x, y) => `<g class="h-day">${hrC(x, y, 31, "#ffc83c", 'opacity=".22"') + hrC(x, y, 23.500, "#ffc83c", 'opacity=".3"') + hrC(x, y, 17.500, "#ffc83c")}</g><g class="h-night">${hrC(x, y, 24, "#fff4c9", 'opacity=".16"') + hrC(x, y, 15.500, "#e9e2c4") + hrC(x - 4, y - 3, 3, "#cfc7a4") + hrC(x + 5, y + 4, 4, "#cfc7a4") + [[-90, 30], [-150, -20], [-210, 24], [-270, -10], [-330, 20], [-400, -16]].map(([dx, dy]) => hrC(x + dx, y + dy, 1.300, "#fff")).join("")}</g>`;
export const hrHills = () => hrP("M-540 208Q-300 160 -120 212Q60 172 170 186T400 212T1080 190V282H-540z", "#8ccf6b", 'class="h-hill"') + hrP("M-540 240Q-200 214 0 238Q130 214 280 228T640 244T1080 236V282H-540z", "#5ba83f", 'class="h-hill2"');
const hrGrass = (y = 266) => hrR(-540, y, 1620, 280 - y, "#6bb548") + hrL(`M-540 ${y + (280 - y) / 2}H1080`, "#5aa53a", 280 - y, 'stroke-dasharray="14 14" stroke-linecap="butt"');
const hrDeck = (y = 260) => hrR(-540, y, 1620, 20, hrU("wood")) + hrL(`M-540 ${y + 1}H1080`, "#d9a566", 2) + hrL(`M-540 ${y + 10}H1080`, "#6b3c1c", 1, 'opacity=".5"') + hrN(26).map((i) => hrL(`M${-530 + i * 62} ${y + 2}v8M${-500 + i * 62} ${y + 10}v10`, "#6b3c1c", 1, 'opacity=".5"')).join("");
export const hrTree = (x, y, k = 1) => hrG(x, y, hrE(0, -1, 34, 4, "#000", 'opacity=".2"') + hrP("M-7 0Q-3 -26 -6 -54H7Q4 -26 8 0z", hrU("wood2")) + hrL("M0 -40L-15 -58", "#6b3c1c", 5) + hrC(-30, -80, 22, hrU("leaf2")) + hrC(32, -80, 24, hrU("leaf2")) + hrC(2, -100, 32, hrU("leaf")) + hrC(-22, -96, 22, hrU("leaf2")) + hrC(24, -98, 23, hrU("leaf")) + hrC(-2, -76, 31, hrU("leaf2")) + hrE(-12, -122, 8, 3.200, "#fff", 'opacity=".4"') + hrE(20, -98, 8, 3.200, "#fff", 'opacity=".4"'), k);
export const hrBush = (x, y, k = 1) => hrG(x, y, hrE(0, -1, 30, 3, "#000", 'opacity=".2"') + hrC(-18, -13, 13, hrU("leaf2")) + hrC(18, -13, 13, hrU("leaf2")) + hrC(0, -22, 17, hrU("leaf")) + hrC(-7, -11, 11, hrU("leaf2")) + hrC(8, -11, 11, hrU("leaf")), k);
const hrParasol = (x, y, w, h, fill, foot) => hrR(x - 2.500, y + 10, 5, foot - y - 10, fill === "red" ? "#fff" : hrU("wood"), 2) + hrP(`M${x - w / 2} ${y + h}Q${x - w * .33} ${y} ${x} ${y}T${x + w / 2} ${y + h}q-${w / 12} -7 -${w / 6} 0t-${w / 6} 0t-${w / 6} 0t-${w / 6} 0t-${w / 6} 0t-${w / 6} 0z`, hrU(fill)) + [-1, 1].map((d) => hrP(`M${x} ${y}q${d * w * .2} ${h * .25} ${d * w / 3} ${h}q${-d * w / 12} -7 ${-d * w / 6} 0q${-d * 2} -${h * .75} ${-d * w / 6} -${h}z`, "#fff", 'opacity=".88"')).join("") + hrC(x, y - 1, 4.500, "#e8b84a");
/** Strings of lights: arcs from (x, y), `n` of them, with a bulb every 44. */
const hrStrings = (x, y, step, n, colours) => {
  const sag = (d) => 26 * 4 * (d / step) * (1 - d / step);
  return [hrL(`M${x} ${y}${hrN(n).map(() => `q${step / 2} 52 ${step} 0`).join("")}`, "#3b4a3a", 1.400), hrN(Math.floor((step * n - 10) / 46)).map((i) => { const a = 22 + i * 46, b = y + sag(a % step); return hrHalo(x + a, b + 7, 15) + hrR(x + a - 1.600, b, 3.200, 3, "#3b4a3a") + hrE(x + a, b + 8, 3.700, 5.500, colours[i % colours.length]); }).join("")];
};
const hrGlass = (x, y, c = "#ffd9a0") => hrP(`M${x - 5} ${y - 12}h10l-1.500 12h-7z`, c, 'stroke="#fff" stroke-width="1"');
const hrMug = (x, y, d = 1) => hrR(x - 6, y - 10, 12, 10, "#fff", 1.500) + hrL(`M${x + d * 6} ${y - 8}q${d * 5} 0 ${d * 5} 3t${d * -5} 3`, "#fff", 1.800);
const hrBoxFlowers = (x, y, w) => hrR(x, y, w, 12, hrU("pot"), 1) + hrN(6).map((i) => hrC(x + 6 + i * (w - 10) / 5, y - 3, 5.700, ["#ff5fa8", "#ffd34d", "#ff5fa8", "#fff", "#ffd34d", "#ff5fa8"][i]) + hrC(x + 12 + i * (w - 10) / 5, y, 4, "#57a05a")).join("");
export const hrBloom = (x, y, h, c, m = "#ffd34d") => hrL(`M${x} ${y}v${-h}`, "#3a8729", 2) + hrP(`M${x} ${y - h * .35}q10 0 12 -9q-10 -1 -12 9zM${x} ${y - h * .25}q-10 0 -12 -9q10 -1 12 9z`, "#57a05a") + [0, 60, 120, 180, 240, 300].map((d) => hrC(x + 6.500 * Math.cos(d * Math.PI / 180), y - h + 6.500 * Math.sin(d * Math.PI / 180), 5, c)).join("") + hrC(x, y - h, 4, m);
const hrLamppost = (x, y) => [hrR(x - 1.700, y - 36, 3.400, 36, "#2a323d"), hrHalo(x, y - 41, 28) + hrP(`M${x - 8.500} ${y - 47}h17l-3 12h-11z`, hrU("lamp"))];

const hrFacade = (a, l) => {
  a(hrSun(38, 61), hrHills(), hrTree(36, 266, .950), hrGrass());
  a(hrR(340, 24, 30, 45, hrU("copper")), hrR(334, 18, 40, 8, hrU("steel"), 2), hrR(84, 120, 359, 147, "#4b6e96"), hrN(11).map((i) => hrR(84, 127 + i * 13.200, 359, 1, "#000", 0, 'opacity=".18"')).join(""), hrP("M62 116L154 47H382L465 116z", hrU("red")), hrL("M142 60H393M125 72H407M109 84H422M93 96H437M76 108H452", "#a32509", 1.500), hrR(56, 115.500, 415, 8, "#a32509", 1.500));
  a([105, 348].map((x) => hrR(x - 16, 145, 14, 65, hrU("teal"), 1) + hrR(x + 73, 145, 14, 65, hrU("teal"), 1) + hrWindow(x + 5, 149, 62, 58) + hrBoxFlowers(x, 216, 72)).join(""));
  a(hrR(207, 142, 6.500, 124, hrU("white")), hrR(312, 142, 6.500, 124, hrU("white")), hrP("M201 137L263 98L327 137z", hrU("red")), hrR(198, 136, 131, 7.500, "#fff", 1.500), hrR(226, 149, 75, 117, hrU("wood2"), 1), hrR(231, 154, 65, 111, hrU("green"), 1), hrR(243, 163, 40, 26, "#ffe9a3", 2), hrR(241, 201, 44, 52, "#000", 1, 'opacity=".2"'), hrC(287, 211, 3.500, "#e8b84a"), hrR(229, 262.500, 69, 4, hrU("copper"), 1), hrR(304, 189, 9, 15, hrU("dark"), 2), hrC(308.500, 194, 2, "#5ec8ff"));
  l([[187, 0], [339, 0]].map(([x]) => hrHalo(x, 166, 36) + hrP(`M${x - 6.500} 158h13l3 17h-19z`, hrU("lamp"))).join(""));
  a(hrBush(103, 268), hrBush(420, 268, 1.100), hrP("M184 274h158l20 6H166z", "#d9cdb6"), hrR(486, 202, 6.500, 67, hrU("wood2"), 1), hrP("M478 174h26q14 0 14 14v17h-40z", hrU("blue")), hrP("M465 205v-17q0 -14 12.500 -14t12.500 14v17z", "#17408f"), hrR(469, 189, 16, 3.500, "#fff", 1), hrL("M511 185v-20", "#e8b84a", 2.500), hrR(511, 163, 12, 8.500, "#ff4d3d", 1));
};
const hrGarden = (a, l) => {
  a(hrSun(490, 66), hrHills(), hrGrass(255));
  a(hrN(72).map((i) => hrP(`M${105 + (i - 6) * 17.500} 256v-39l5.500 -7l6 7v39z`, "#fff", 'opacity=".95"')).filter((_, i) => i > 5 && i < 60).join(""), hrR(105, 224, 975, 5, "#dfe3ee"), hrR(105, 245, 975, 5, "#dfe3ee"), hrTree(54, 254, 1.050), hrBush(105, 268, 1.100));
  a(hrSh(178, 50, 261), hrR(131, 166, 91, 95, hrU("wood")), hrN(7).map((i) => hrR(131, 176 + i * 12.200, 91, 1.300, "#6b3c1c", 0, 'opacity=".7"')).join(""), hrP("M119 168L176 119L234 168z", hrU("red")), hrC(176, 150, 7, "#ffe9a3"), hrR(138, 189, 18, 22, "#aedafe", 2, 'class="h-sky"'), hrR(138, 189, 18, 22, "none", 2, 'stroke="#fff" stroke-width="3"'), hrR(163, 192, 37, 69, hrU("teal")), hrL("M165 195l33 63M198 195l-33 63", "#fff", 3.500));
  l(...hrLamppost(236, 256), ...hrLamppost(318, 256));
  a(hrSh(277, 30, 269), hrP("M249 264q-1 -20 20 -20h17q20 0 22 20z", hrU("green")), hrL("M258 251q12 -5 31 -1", "#fff", 2, 'opacity=".5"'), hrR(268, 239, 14, 7, hrU("red"), 2), hrC(290, 254, 2, "#3ddc84"), [[259, 7.500], [297, 6]].map(([x, k]) => hrC(x, 265, k, "#1a212c") + hrC(x, 265, k * .45, "#8b97a3")).join(""));
  a([[350, 38, "#ff5fa8"], [373, 57, "#ffd34d", "#a5642c"], [397, 41, "#fff"], [422, 60, "#ff7a4d"], [446, 43, "#8a6bea"], [469, 54, "#ff5fa8"]].map(([x, h, c, m]) => hrBloom(x, 242, h, c, m)).join(""), hrR(336, 240, 147, 7, "#4a2a16", 1), hrR(331, 245, 157, 26, hrU("wood"), 2), hrGrain(331, 245, 157, 26, 3), hrSh(515, 26, 270), hrR(500, 247, 30, 23, hrU("steel"), 2), hrL("M505 246q11 -14 22 0M502 262q-14 -2 -12 -10q4 -4 10 -3M530 254l14 -14", "#8b97a3", 3.500));
};
const hrPool = (a) => {
  a(hrSun(495, 65), hrHills(), hrTree(26, 247, 1.050), hrBush(526, 247, 1.250), hrR(-540, 247, 1620, 33, "#e8d3b0"), hrL("M-540 248H1080", "#f6e8d0", 2), hrN(32).map((i) => hrR(-539 + i * 49, 249, 1.500, 31, "#c9b088")).join(""));
  a(hrP("M205 255h290l24 25H186z", "#f2f6f9"), hrP("M214 259h272l19 21H198z", "#4aaee8"), hrL("M229 266q9 -5 18 0t18 0M280 272q9 -5 18 0t18 0M382 272q9 -5 18 0t18 0M432 266q9 -5 18 0t18 0", "#d8f0fd", 2.200));
  a(hrP("M259 264q-3 -13 6 -15q2 -13 11 -13q10 0 10 11q0 4 -3 6q7 0 9 -5q3 16 -13 16z", "#ffd34d"), hrC(276, 245, 1.700, "#222"), hrP("M284 246l8 2.500l-8 3z", "#ff9a3d"), hrE(341, 262, 25, 7, "none", 'stroke="#fff" stroke-width="7"'), hrE(341, 262, 25, 7, "none", 'stroke="#ff5f8a" stroke-width="7" stroke-dasharray="14 14"'));
  a(hrR(395, 207, 49, 40, hrU("white"), 4), hrC(415, 226, 14, "#c3ccd6"), [0, 72, 144, 216, 288].map((r) => hrG(415, 226, hrP("M0 0q-7 -9 1 -13q8 3 -1 13z", "#66737f"), 1, r)).join(""), hrR(434, 213, 6, 12, "#121a24", 1), hrL("M460 264v-49q0 -8 9 -8t9 8v10M483 264v-49q0 -8 9 -8t9 8v10M460 234h23M460 248h23", "#8b97a3", 4));
  a(hrParasol(128, 80, 154, 46, "red", 266), hrSh(130, 74, 266), hrL("M74 246l-5 19M168 246l4 19", "#8c5526", 5), hrL("M152 243L184 208", "#8c5526", 5), hrP("M61 241h92l36 -36l7 7l-34 38H61z", hrU("teal")), hrL("M71 246h86L191 215", "#fff", 2.700, 'stroke-dasharray="8 5" opacity=".65"'), hrL("M31 243v22M51 243v22", "#8c5526", 3.500), hrR(26, 239, 30, 6, hrU("wood"), 2), hrP("M32 220h16l-3 19h-11z", hrU("lamp")), hrL("M44 220l7 -13", "#ff4d3d", 2.200));
};
export const hrFence = (y, c) => hrR(-540, y, 1620, 4, c) + hrR(-540, y + 63, 1620, 4, c) + hrN(110).map((i) => hrR(-538 + i * 14.700, y, 4, 66, c)).join("");
const hrTerrace = (a, l) => {
  a(hrSun(40, 64), hrHills(), hrTree(522, 257, 1.100), hrFence(189, "#fff"), hrR(114, 180, 9.500, 80, hrU("white"), 2), hrR(350, 180, 9.500, 80, hrU("white"), 2), hrDeck(260));
  a(hrParasol(245, 64, 224, 51, "teal", 267), hrSh(245, 110, 268));
  l(...hrStrings(-215, 62, 230, 4, ["#ff7a5c", "#6fc6ff", "#8be08b", "#ffd34d"]));
  a(hrChair(143, "lamp"), hrChair(348, "lamp", true), hrL("M203 220l-11 57M286 220l12 57", "#8c5526", 6), hrR(182, 213, 126, 8, hrU("wood"), 3), hrGlass(201, 213), hrGlass(285, 213), hrP("M216 190h16l-2 23h-12z", "#dff0f5", 'opacity=".8"'), hrP("M216.500 197h15l-1.500 15h-12z", "#ffb63d"), hrE(262, 212, 15, 3, "#fff"), hrP("M252 210q1 -12 11 -12t10 12z", "#ff5f6d"), hrP("M251 209q11 4 23 0v2q-11 4 -23 0z", "#57a05a"));
  a(hrSh(430, 47, 264), hrL("M411 232l-6 46M450 232l6 46M406 264h50", "#465365", 5), hrP("M390 208h81q-1 28 -41 28t-40 -28z", hrU("dark")), hrP("M390 204q1 -29 40 -29t41 29z", hrU("red")), hrR(388.500, 203, 84, 6, "#1a212c", 2), hrL("M420 175q10 -9 21 0", "#1a212c", 4), hrR(470, 210, 30, 6, hrU("wood"), 1));
  a(hrLeafy(48, 234, 7, 102, 40), hrPot(48, 46, 40, HR_FLOOR), hrL("M101 253q-6 -26 -18 -50M101 253q-2 -28 -8 -50M101 253q0 -28 4 -50M101 253q6 -26 14 -50", "#5c8f46", 1.800), [[83, 0], [93, 0], [105, 0], [115, 0]].map(([x]) => hrN(4).map((k) => hrC(x + (x - 101) * -.05 * k, 201 + k * 6, 2.900, "#6d4fd0")).join("")).join(""), hrPot(101, 28, 22, HR_FLOOR));
};
const hrBalcony = (a, l) => {
  a(hrSun(280, 85), hrR(166, 173, 26, 90, "#9db2ca"), hrR(196, 154, 23, 110, "#88a1bb"), hrR(350, 164, 30, 100, "#9db2ca"), hrR(383, 180, 25, 80, "#88a1bb"), hrHills(), hrN(94).map((i) => hrR(-520 + i * 14.600, 194, 3, 66, "#465365")).join(""), hrR(-540, 189, 1620, 6, hrU("dark")), hrDeck(260));
  a(hrR(-540, 42, 1620, 14, hrU("wood")), hrGrain(30, 42, 488, 14, 2));
  l(...hrStrings(-298, 56, 163, 7, ["#ffe894"]));
  a(hrRug(273, 340, "#b5402a", "#f0c24b"), hrArmchair(121, false, "teal", -10), hrArmchair(425, true, "lamp", 10), hrL("M259 236l-6 40M288 236l6 40", "#8c5526", 4), hrR(241, 229, 63, 7, hrU("wood"), 3), hrMug(258, 229), hrMug(286, 229), hrP("M267 229v-8l5 -6l5 6v8z", hrU("copper")));
  a(hrLeafy(70, 232, 9, 115, 40), hrPot(70, 43, 38, 273), hrLeafy(476, 234, 7, 92, 38), hrPot(476, 41, 36, 273));
};
const hrVeranda = (a, l) => {
  a(hrSun(105, 88), hrHills(), hrTree(84, 256, .980), hrTree(411, 256, .800), hrDeck(260), hrP("M-540 81L1080 1V16L-540 96z", hrU("white")));
  a([[8, 60, 35], [114, 56, 23], [223, 51, 35], [331, 46, 23], [440, 41, 35]].map(([x, y, h]) => hrR(x, y, 101, h, "#f6d6a4") + hrN(Math.floor(h / 8)).map((i) => hrL(`M${x} ${y + 7 + i * 7.800}h101`, "#d9a35c", 1.400)).join("")).join(""), [0, 106.500, 215, 323.500, 432, 540].map((x) => hrR(x, 58 - x * .045, 8, 206 + x * .045, hrU("white"))).join(""), hrR(0, 159, 548, 5, hrU("white")));
  l([[180, 80], [278, 80]].map(([x, y]) => hrL(`M${x} 26V${y}`, "#3d4854", 1.700) + hrHalo(x, y + 8, 36) + hrC(x, y + 8, 8, hrU("lamp"))).join(""));
  a(hrL("M376 38V70M364 73q-12 14 -12 42M376 73q6 12 11 32M388 73q12 14 11 50", "#8b97a3", 1.400), [[364, 73, -11, 42], [377, 74, 10, 30], [389, 74, 10, 50]].map(([x, y, dx, h]) => hrN(6).map((k) => hrE(x + dx * k / 5, y + 8 + h * k / 6, 4.500, 3.300, hrU("leaf"))).join("")).join(""));
  a(hrRug(290, 280, "#2f6f8f", "#eaf3e6"), hrL("M185 256l-6 20M273 256l6 20", "#a87440", 5.500), hrP("M170 253q-6 -81 59 -82t59 82z", hrU("pale")), hrL("M184 238q1 -40 12 -58M198 235q0 -36 9 -55M212 235q0 -34 4 -56M227 235v-56M242 235q0 -34 -3 -56M256 235q0 -36 -8 -55M271 238q0 -40 -4 -58", "#a87440", 1.300, 'opacity=".8"'), hrR(183, 225, 92, 24, "#fdf3e1", 7), hrR(176, 246, 106, 11, hrU("pale"), 4), hrCross(230, 213, "teal", 8));
  a(hrL("M317 235l-4 40M351 235l4 40", "#8c5526", 4), hrR(306, 229, 56, 7, hrU("wood"), 3), hrP("M314 229q-3 -15 5 -15h13q8 0 5 15z", hrU("red")), hrL("M315 217q-8 0 -8 7M336 219l10 -6", "#c42f12", 3), hrC(325.500, 211, 2.700, "#c42f12"), hrR(343, 220.500, 11, 9, "#fff", 1.500));
  a(hrLeafy(34, 230, 9, 128, 44), hrPot(34, 46, 40, 273), hrL("M124 240q-4 -28 0 -46", "#6b4423", 4), hrC(124, 170, 15, hrU("leaf")), hrC(107, 184, 12, hrU("leaf")), hrC(139, 183, 12.500, hrU("leaf2")), hrC(116, 194, 10, hrU("leaf2")), hrC(133, 195, 10, hrU("leaf2")), [[127, 168], [110, 180], [120, 192], [136, 189]].map(([x, y]) => hrC(x, y, 4, "#ff9a3d")).join(""), hrPot(124, 35, 30, 273), hrLeafy(507, 232, 7, 106, 40), hrPot(507, 45, 38, 273), hrCat(438, 275));
};
/** The rooms in the open air. */
export const HR_OUTDOORS = { facade: hrFacade, garden: hrGarden, pool: hrPool, terrace: hrTerrace, balcony: hrBalcony, veranda: hrVeranda };

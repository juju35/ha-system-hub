// ── Illustrated header ─────────────────────────────────────────────────────────────────────────────────────────────
// Each tab opens on a 90 px header drawn like the ha-* cards': the tab's icon, its name and its status pill, and at the
// right a few objects of its own (scenes-system.js, scenes-modules.js) that follow its status, on a wall in the colour of
// its group. Two pictures: the wall and its floor over the whole width, anchored at the right and mirrored to the left as far as the header goes, then the
// scene. Night with Home Assistant's dark theme. Nothing moves with prefers-reduced-motion.
import { SH_KIT } from "./scene-kit.js";
import { SH_SCENES_SYSTEM } from "./scenes-system.js";
import { SH_SCENES_MODULES } from "./scenes-modules.js";

export var SH_TONE_HEX = { good: '#43a047', warn: '#f5b400', bad: '#e5484d', info: '#2f80ed', idle: '#8a96a6' };
export var SH_SCENES = { ...SH_SCENES_SYSTEM, ...SH_SCENES_MODULES };

// The scene of a tab: { wall, back, front }. `extra`: the values of the state it shows (the score, the counts, the
// levels…); `where` tells apart the ids of two headers drawn in the same page (the diff viewer's over the panel's)
export function shScene(name, tone, night, extra = {}, where = 'p') {
  var scene = SH_SCENES[name] || SH_SCENES.status;
  SH_KIT.reset(`${where}-${name}`);
  var back = (scene.bg || SH_KIT.room(scene.g))(night, tone);
  var id = `sk-${where}-${name}-back`;
  return {
    // The colour at the top of the backdrop: the header's own, above it on a tall header
    wall: back.match(/stop-color="([^"]+)"/)?.[1] || (night ? '#262c3a' : '#eef1f6'),
    back: `<g id="${id}">${back}</g><use href="#${id}" transform="scale(-1 1)"/><use href="#${id}" transform="translate(-1800 0)"/>`,
    front: scene.f(night, tone, extra),
  };
}

// Entry point: the drawings of Devices → House and the pictures of its rooms, assembled into a module of its own
// (scripts/bundle.mjs) the panel imports when the house, or the settings of its rooms, is first shown.
import "./house-art-kit.js";
import "./house-art-site.js";
import "./house-art-indoors.js";
import "./house-art-outdoors.js";
import "./house-art-rooms.js";
import "./house-art-shells.js";
import "./house-art.js";
export { hmHouseSvg, hmRoomSvg, hmYardSvg } from "./house-art.js";

// Entry point: the modules in their original order. scripts/build-frontend.mjs (scripts/bundle.mjs) concatenates them
// in this order into the single classic script the integration serves.
import "./in-place-redraw.js";
import "./card-picker.js";
import "./core.js";
import "./i18n/gs-i18n.js";
import "./i18n-helpers.js";
import "./illustrated-header.js";
import "./card.js";
import "./mini-card.js";
import "./diff-viewer.js";
import "./editor.js";

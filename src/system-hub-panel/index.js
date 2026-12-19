// Entry point: the modules in their original order. scripts/build-frontend.mjs (scripts/bundle.mjs) concatenates them
// in this order into the single classic script the integration serves.
import "./core.js";
import "./network-graphs.js";
import "./diff-dialog.js";
import "./monitor-helpers.js";
import "./fold-css.js";
import "./fold.js";
import "./panel.js";
import "./orphans.js";
import "./security.js";
import "./purge.js";
import "./insights.js";
import "./house.js";
import "./house-inventory.js";
import "./recorder-advice.js";
import "./register.js";
import "./settings.js";
import "./plugs.js";
import "./watch.js";
import "./outages.js";
import "./repair.js";
import "./lifecycle.js";
import "./troubleshoot.js";
import "./logs-debug.js";
import "./status.js";
import "./illustrated-header.js";
import "./banner-style.js";

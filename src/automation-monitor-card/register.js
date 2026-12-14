// ---------------------------------------------------------------------------
// Registration
// ---------------------------------------------------------------------------
import { pickerDefine } from "./card-picker.js";
import { VERSION } from "./core.js";
import { AutomationMonitorCard } from "./full-card.js";
import { AutomationMonitorMiniCard } from "./mini-card.js";
import { AutomationMonitorCardEditor, AutomationMonitorMiniCardEditor } from "./visual-editors.js";

export const define = (name, cls) => {
  if (!customElements.get(name)) pickerDefine(name, cls);
};
define("sh-automations-card", AutomationMonitorCard);
define("sh-automations-mini-card", AutomationMonitorMiniCard);
define("sh-automations-card-editor", AutomationMonitorCardEditor);
define("sh-automations-mini-card-editor", AutomationMonitorMiniCardEditor);

window.systemHubCards = window.systemHubCards || [];
for (const card of [
  {
    type: "sh-automations-card",
    name: "Automations Card",
    description: "Failed automations and unavailable linked entities found by System Hub, with error details, trace and editor links.",
  },
  {
    type: "sh-automations-mini-card",
    name: "Automations Mini Card",
    description: "Compact automations overview: number of failed automations and unavailable linked entities.",
  },
]) {
  if (!window.systemHubCards.some((c) => c.type === card.type))
    window.systemHubCards.push({ ...card, preview: true, documentationURL: "https://github.com/juju35/ha-system-hub#automations-card" });
}

console.info(
  `%c AUTOMATIONS-CARD %c v${VERSION} `,
  "color: white; background: #1db6ec; font-weight: 700;",
  "color: #1db6ec; background: white; font-weight: 700;"
);

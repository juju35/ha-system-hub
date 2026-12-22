import { systemHubPanelPhoneWatch } from "./phone.js";
import { SystemHubDiffDialog } from "./diff-dialog.js";
import { SystemHubPanel } from "./panel.js";

if (!customElements.get('system-hub-diff-dialog')) {
  customElements.define('system-hub-diff-dialog', SystemHubDiffDialog);
}
systemHubPanelPhoneWatch(SystemHubPanel, (panel) => panel._state?.phone_header);
if (!customElements.get('system-hub-panel')) {
  // Home Assistant paints the custom panel's wrapper (ha-panel-custom) with the page color, as an inline style:
  // make it transparent, so the page background a theme sets (ha-panel-background) shows behind the panel.
  {
    const connected = SystemHubPanel.prototype.connectedCallback;
    SystemHubPanel.prototype.connectedCallback = function (...args) {
      const wrapper = this.parentElement;
      if (wrapper?.localName === "ha-panel-custom") wrapper.style.backgroundColor = "transparent";
      return connected?.apply(this, args);
    };
  }
  customElements.define('system-hub-panel', SystemHubPanel);
}

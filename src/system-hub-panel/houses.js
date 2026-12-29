// The drawings of the house (src/system-hub-houses), a file of their own next to the panel's and with its version:
// fetched when the house, or the settings of its rooms, is first shown.
import { SH_DOMAIN, SH_RETRY_MS, shErr } from "./core.js";
import { SystemHubPanel } from "./panel.js";

export const shHouses = { art: null, error: "", asked: false, waiting: new Set() };

const shHousesLoad = (panelUrl, tries = 0) => {
  const url = panelUrl.replace("system-hub-panel.js", "system-hub-houses.js") + (tries ? `${panelUrl.includes("?") ? "&" : "?"}retry=${tries}` : "");
  const drawn = () => {
    for (const panel of shHouses.waiting) if (panel.isConnected) panel._housesDrawn();
  };
  import(url).then(
    (art) => {
      Object.assign(shHouses, { art, error: "" });
      drawn();
      shHouses.waiting.clear();
    },
    (err) => {
      shHouses.error = shErr(err);
      setTimeout(() => shHousesLoad(panelUrl, tries + 1), SH_RETRY_MS);
      if (!tries) drawn();
    }
  );
};

export var SH_HOUSES_METHODS = {
  // The drawings ({ hmHouseSvg, hmRoomSvg, hmYardSvg }), or null: the page is drawn again once they are there
  _houses() {
    // A page given them beforehand (the captures)
    shHouses.art ??= globalThis.systemHubHouses ?? null;
    if (shHouses.art) return shHouses.art;
    shHouses.waiting.add(this);
    if (!shHouses.asked) {
      shHouses.asked = true;
      shHousesLoad(this._panel?.config?._panel_custom?.module_url || `/${SH_DOMAIN}_static/system-hub-panel.js`);
    }
    return null;
  },

  _housesDrawn() {
    // A form open in the settings is left as it is: they come with its next drawing
    if (this._state && ['house', 'settings'].includes(this._tab)) this._idleRender();
  },
};

Object.assign(SystemHubPanel.prototype, SH_HOUSES_METHODS);

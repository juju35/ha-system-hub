import assert from "node:assert/strict";
import { test } from "node:test";
import { systemHubPanelPhone } from "../src/system-hub-panel/phone.js";

test("phones: the header is drawn up to the screen's edges, taller when chosen", () => {
  const set = {};
  const host = (width) => ({ clientWidth: width, parentElement: {}, style: { setProperty: (k, v) => { set[k] = v; } }, toggleAttribute: (k, v) => { set[k] = v; } });
  const before = globalThis.getComputedStyle;
  globalThis.getComputedStyle = () => ({ paddingTop: "47px", paddingRight: "84px", paddingLeft: "0px" });
  try {
    systemHubPanelPhone(host(382), "tall");
    assert.deepEqual(set, { "--ph-t": "47px", "--ph-r": "84px", "--ph-l": "0px", "ph-tall": true });
    systemHubPanelPhone(host(382), "normal");
    assert.equal(set["ph-tall"], false);
    systemHubPanelPhone(host(1200), "tall");
    assert.equal(set["ph-tall"], false);
  } finally {
    globalThis.getComputedStyle = before;
  }
});

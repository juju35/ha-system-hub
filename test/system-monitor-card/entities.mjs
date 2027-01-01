import assert from "node:assert/strict";
import { test } from "node:test";
import { devices, entities, states } from "./mock-states.mjs";
import { load } from "./load.mjs";

const lib = load();
lib.document.createElement = () => ({ addEventListener() {} });

// Sensors of another integration: a CPU, two disks of a NAS (one by its usage, one by used and free), a LAN.
const OWN = {
  "sensor.nas_cpu": { entity_id: "sensor.nas_cpu", state: "23", attributes: { unit_of_measurement: "%" } },
  "sensor.hdd1_usage": { entity_id: "sensor.hdd1_usage", state: "41", attributes: { unit_of_measurement: "%" } },
  "sensor.hdd2_used": { entity_id: "sensor.hdd2_used", state: "300", attributes: { unit_of_measurement: "GB" } },
  "sensor.hdd2_free": { entity_id: "sensor.hdd2_free", state: "700", attributes: { unit_of_measurement: "GB" } },
  "sensor.lan_in": { entity_id: "sensor.lan_in", state: "1.5", attributes: { unit_of_measurement: "MB/s" } },
  "sensor.lan_out": { entity_id: "sensor.lan_out", state: "0.2", attributes: { unit_of_measurement: "MB/s" } },
};
const CONFIG = {
  entities: {
    processor_use: "sensor.nas_cpu",
    disks: { "/mnt/hdd1": "sensor.hdd1_usage", "/mnt/hdd2": { use: "sensor.hdd2_used", free: "sensor.hdd2_free" }, "/bad": "not an id" },
    interfaces: { lan: { in: "sensor.lan_in", out: "sensor.lan_out" } },
  },
};

test("entities: the sensors chosen replace or add to the discovered ones; a cached result per discovery and option", () => {
  const hass = { states: { ...states, ...OWN }, entities, devices, language: "en" };
  const plain = lib.discover(hass);
  const sm = lib.discover(hass, CONFIG);
  assert.equal(sm.scalars.processor_use, "sensor.nas_cpu");
  assert.equal(sm.scalars.memory_use_percent, plain.scalars.memory_use_percent);
  assert.deepEqual({ ...sm.disks["/mnt/hdd1"] }, { disk_use_percent: "sensor.hdd1_usage" });
  assert.deepEqual({ ...sm.disks["/mnt/hdd2"] }, { disk_use: "sensor.hdd2_used", disk_free: "sensor.hdd2_free" });
  assert.equal(sm.disks["/bad"], undefined);
  assert.deepEqual({ ...sm.nets.lan }, { throughput_network_in: "sensor.lan_in", throughput_network_out: "sensor.lan_out" });
  // The discovery itself is untouched, and the same option gives the same object
  assert.notEqual(plain.scalars.processor_use, "sensor.nas_cpu");
  assert.equal(lib.discover(hass, { entities: JSON.parse(JSON.stringify(CONFIG.entities)) }), sm);
  // Tracked: a change of a chosen sensor renders again
  assert.ok(lib.trackedIds(hass, CONFIG).includes("sensor.hdd2_free"));
});

test("entities: without System Monitor, the card shows the sensors chosen", () => {
  const hass = { states: { ...OWN }, entities: {}, devices: {}, language: "en" };
  assert.equal(lib.discover(hass).found, false);
  const card = new lib.SystemMonitorCard();
  card._hass = hass;
  card._config = CONFIG;
  const html = card._render();
  assert.match(html, /sensor\.nas_cpu/);
  assert.match(html, /\/mnt\/hdd1/);
  assert.match(html, /\/mnt\/hdd2/);
});

test("editor: the main sensors chosen under entities, the YAML disks kept, emptied ones dropped", () => {
  const e = new lib.SystemMonitorCardEditor();
  e.appendChild = () => {};
  // The sandbox's CustomEvent keeps nothing: the config saved is the editor's own.
  const sent = [];
  e.dispatchEvent = () => sent.push(e._config);
  e.setConfig({ type: "custom:system-monitor-card", entities: { disks: { "/mnt/hdd1": "sensor.hdd1_usage" } } });
  let changed;
  lib.document.createElement = () => ({ addEventListener: (_n, fn) => (changed = fn) });
  e._form = undefined;
  e.hass = { states: { ...states }, entities, devices, language: "en" };
  const fold = e._form.schema.find((f) => f.name === "entities");
  assert.equal(fold.type, "expandable");
  assert.deepEqual([...fold.schema.map((f) => f.name)], ["processor_use", "processor_temperature", "memory_use_percent", "swap_use_percent", "last_boot"]);
  assert.equal(e._form.computeLabel({ name: "processor_use" }), "CPU usage (%)");
  changed({ stopPropagation() {}, detail: { value: { ...e._form.data, entities: { ...e._form.data.entities, processor_use: "sensor.nas_cpu", last_boot: "" } } } });
  assert.deepEqual(JSON.parse(JSON.stringify(sent.at(-1).entities)), { disks: { "/mnt/hdd1": "sensor.hdd1_usage" }, processor_use: "sensor.nas_cpu" });
  changed({ stopPropagation() {}, detail: { value: { ...e._form.data, entities: { processor_use: "" } } } });
  assert.equal(sent.at(-1).entities, undefined);
});

const HEALTH = {
  "sensor.ssd_life": { entity_id: "sensor.ssd_life", state: "92.4", attributes: { unit_of_measurement: "%" } },
  "sensor.ssd_temp": { entity_id: "sensor.ssd_temp", state: "41", attributes: { unit_of_measurement: "°C" } },
  "binary_sensor.ssd_problem": { entity_id: "binary_sensor.ssd_problem", state: "off", attributes: {} },
  "sensor.hdd_life": { entity_id: "sensor.hdd_life", state: "8", attributes: { unit_of_measurement: "%" } },
  "binary_sensor.hdd_problem": { entity_id: "binary_sensor.hdd_problem", state: "on", attributes: {} },
};
const row = (html, mount) => html.split('<div class="vol ').find((r) => r.includes(`>${mount}</span>`));

test("entities: the health of a disk under its name, added to the usage System Monitor gives (#414)", () => {
  const disks = {
    "/": { life_left: "sensor.ssd_life", temperature: "sensor.ssd_temp", problem: "binary_sensor.ssd_problem" },
    "/mnt/hdd": { life_left: "sensor.hdd_life", problem: "binary_sensor.hdd_problem" },
  };
  const hass = { states: { ...states, ...HEALTH }, entities, devices, language: "en" };
  const plain = lib.discover(hass).disks["/"];
  const sm = lib.discover(hass, { entities: { disks } });
  assert.equal(sm.disks["/"].disk_use, plain.disk_use);
  assert.equal(plain.life_left, undefined);
  assert.ok(lib.trackedIds(hass, { entities: { disks } }).includes("binary_sensor.hdd_problem"));
  const card = new lib.SystemMonitorCard();
  card._hass = hass;
  card._config = { entities: { disks } };
  const html = card._render();
  const root = row(html, "/");
  assert.match(root, /data-entity="sensor\.ssd_life">Life 92%</);
  assert.match(root, />41°C</);
  assert.doesNotMatch(root, /Problem|sick/);
  const hdd = row(html, "/mnt/hdd");
  assert.match(hdd, /sick.*data-entity="binary_sensor\.hdd_problem"/);
  assert.match(hdd, /class="crit" data-entity="binary_sensor\.hdd_problem">Problem</);
  assert.match(hdd, /class="crit" data-entity="sensor\.hdd_life">Life 8%</);
  // A disk known by its health only is never the gauge's
  assert.equal(lib.mainDisk({ disks: { "/a": { life_left: "sensor.x" }, "/b": { disk_use: "sensor.y" } } }), "/b");
});

test("the Supervisor's disk wear is the health of the system disk, unless the card names another", () => {
  const wear = { entity_id: "sensor.host_wear", state: "85", attributes: { unit_of_measurement: "%" } };
  const registry = { ...entities, "sensor.host_wear": { entity_id: "sensor.host_wear", platform: "hassio", translation_key: "disk_life_time" } };
  const hass = { states: { ...states, ...HEALTH, "sensor.host_wear": wear }, entities: registry, devices, language: "en" };
  const text = (d, mount = "/") => lib.diskHealth(hass, mount, d).map(([id, kind, value, level]) => [id, kind, value, level].join("|"));
  assert.deepEqual([...text({})], ["sensor.host_wear|life|15|warn"]);
  assert.deepEqual([...text({}, "/media")], []);
  assert.deepEqual([...text({ life_left: "sensor.ssd_life" })], ["sensor.ssd_life|life|92|"]);
  assert.deepEqual([...text({ problem: "binary_sensor.ssd_problem" }, "/media")], ["binary_sensor.ssd_problem|ok||"]);
  assert.ok(lib.trackedIds(hass, {}).includes("sensor.host_wear"));
});

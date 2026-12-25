import assert from "node:assert/strict";
import { test } from "node:test";
import { devices, entities, states } from "./mock-states.mjs";
import { load } from "./load.mjs";

const lib = load();
const LAST = "sensor.backup_last_successful_automatic_backup";
const ATTEMPT = "sensor.backup_last_attempted_automatic_backup";
const STATE = "sensor.backup_backup_manager_state";
const at = (hours) => new Date(Date.now() + hours * 3600 * 1000).toISOString();
const hassWith = (over = {}) => {
  const s = { ...states };
  for (const [id, state] of Object.entries(over)) s[id] = { ...s[id], state };
  return { states: s, entities, devices, language: "en" };
};
const card = (Cls, hass, config = {}) => {
  const c = new Cls();
  c._hass = hass;
  c._config = config;
  return c;
};
const status = (over, config = {}) => {
  const hass = hassWith(over);
  return lib.backupStatus(hass, config, lib.discoverBackup(hass));
};

test("the backup sensors are found by their translation keys", () => {
  const b = lib.discoverBackup(hassWith());
  assert.equal(b.last_successful_automatic_backup, LAST);
  assert.equal(b.backup_manager_state, STATE);
  assert.equal(lib.discoverBackup({ states: {}, entities: {}, devices: {} }), null);
});

test("the level follows the age of the last backup, the thresholds can be set", () => {
  assert.equal(status({}).level, "ok");
  assert.equal(status({ [LAST]: at(-60), [ATTEMPT]: at(-60.1) }).level, "warn");
  assert.equal(status({ [LAST]: at(-24 * 8), [ATTEMPT]: at(-24 * 8 - 0.1) }).level, "crit");
  assert.equal(status({ [LAST]: at(-60), [ATTEMPT]: at(-60.1) }, { backup_warning: 5 }).level, "ok");
});

test("a failed last attempt or no backup at all is critical, a backup running is not", () => {
  const failed = status({ [ATTEMPT]: at(-2) });
  assert.equal(failed.failed, true);
  assert.equal(failed.level, "crit");
  assert.equal(status({ [LAST]: "unknown", [ATTEMPT]: "unknown" }).level, "crit");
  const running = status({ [ATTEMPT]: at(-0.01), [STATE]: "create_backup" });
  assert.equal(running.running, true);
  assert.equal(running.level, "ok");
});

test("the newest complete backup from System Hub counts when newer; a failed automatic one stays critical (#347)", () => {
  const old = hassWith({ [LAST]: at(-24 * 30), [ATTEMPT]: at(-24 * 30) });
  const source = { latest: { last: at(-6), automatic: false } };
  const b = (hass, src) => lib.backupStatus(hass, {}, lib.discoverBackup(hass), src);
  assert.equal(b(old).level, "crit");
  assert.equal(b(old, source).level, "ok");
  assert.equal(b(old, source).last, Date.parse(source.latest.last));
  assert.equal(b(old, { latest: null }).level, "crit");
  const unplanned = hassWith({ "sensor.backup_next_scheduled_automatic_backup": "unknown" });
  assert.equal(b(unplanned, { next: at(5) }).next !== null, true);
  assert.equal(b(unplanned).next, null);
  assert.equal(b(hassWith({ [ATTEMPT]: at(-2) }), source).level, "crit");
});

test("the full card shows the backup in Storage, the mini card only when it needs attention", () => {
  const full = card(lib.SystemMonitorCard, hassWith())._storage(lib.discover(hassWith()));
  assert.match(full, /class="vol clickable backup ok" data-entity="sensor\.backup_last_successful_automatic_backup"/);
  assert.match(full, /Next in 10 hours/);
  assert.match(full, /27 hours ago/);
  assert.doesNotMatch(card(lib.SystemMonitorCard, hassWith(), { show_backups: false })._storage(lib.discover(hassWith())), /backup/);

  const ok = card(lib.SystemMonitorMiniCard, hassWith())._compactRender();
  assert.doesNotMatch(ok, /data-entity="sensor\.backup_last/);
  const failed = hassWith({ [ATTEMPT]: at(-2) });
  assert.match(card(lib.SystemMonitorMiniCard, failed)._compactRender(), /class="clickable crit" data-entity="sensor\.backup_last_successful_automatic_backup"[^>]*><span class="dot"><\/span>&nbsp;Last attempt failed/);
});

test("a backup state change re-renders the card", () => {
  assert.ok(lib.trackedIds(hassWith()).includes(LAST));
});

test("Proxmox VE sensors that can't be read are told as such, not as a failed or missing backup", () => {
  const source = { source: "proxmox", entity: "sensor.vm", last: null, failed: true, state: "unavailable" };
  const full = card(lib.SystemMonitorCard, hassWith());
  const mini = card(lib.SystemMonitorMiniCard, hassWith());
  full._backupSource = source;
  mini._backupSource = source;
  for (const html of [full._storage(lib.discover(hassWith())), mini._compactRender()]) {
    assert.match(html, /Proxmox VE backup sensors unavailable/);
    assert.doesNotMatch(html, /Last attempt failed|No backup yet/);
  }
  full._backupSource = { ...source, last: at(-3), state: "failed" };
  assert.match(full._storage(lib.discover(hassWith())), /Last attempt failed/);
});

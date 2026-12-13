// Copy to the clipboard (#206): the Clipboard API when it works, a textarea and execCommand('copy') otherwise (plain
// HTTP), and a failure reported when neither works.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import vm from 'node:vm';

const source = readFileSync(new URL('../custom_components/system_hub/frontend/system-hub-panel.js', import.meta.url), 'utf8');

function setup({ clipboard, execResult = true } = {}) {
  const log = { appended: 0, removed: 0, exec: 0, refocused: 0, written: [] };
  const previous = { focus: () => log.refocused++ };
  const document = {
    hidden: false,
    activeElement: previous,
    body: { appendChild: () => log.appended++ },
    createElement: () => ({ style: {}, focus() {}, select() {}, remove: () => log.removed++ }),
    execCommand: (cmd) => {
      log.exec++;
      assert.equal(cmd, 'copy');
      return execResult;
    },
  };
  const context = {
    HTMLElement: class {
      dispatchEvent() {}
      attachShadow() {
        this.shadowRoot = { querySelector: () => null };
        return this.shadowRoot;
      }
    },
    customElements: { get: () => undefined, define() {} },
    CustomEvent: class {},
    document,
    navigator: clipboard === undefined ? {} : { clipboard },
    setInterval: () => 0,
    clearInterval() {},
    setTimeout: () => 0,
    clearTimeout() {},
  };
  vm.createContext(context);
  vm.runInContext(`${source}\nthis.copy = shCopyText;`, context);
  return { copy: context.copy, log };
}

test('clipboard: the Clipboard API is used in a secure context', async () => {
  const written = [];
  const { copy, log } = setup({ clipboard: { writeText: async (t) => written.push(t) } });
  await copy('recorder:');
  assert.deepEqual(written, ['recorder:']);
  assert.equal(log.exec, 0);
  assert.equal(log.appended, 0);
});

test('clipboard: without the Clipboard API (plain HTTP) the textarea fallback copies and is removed', async () => {
  const { copy, log } = setup();
  await copy('recorder:');
  assert.equal(log.exec, 1);
  assert.equal(log.appended, 1);
  assert.equal(log.removed, 1);
  assert.equal(log.refocused, 1);
});

test('clipboard: a refused writeText falls back too', async () => {
  const { copy, log } = setup({ clipboard: { writeText: async () => Promise.reject(new Error('NotAllowedError')) } });
  await copy('x');
  assert.equal(log.exec, 1);
});

test('clipboard: when both fail, the copy throws and leaves no textarea', async () => {
  const { copy, log } = setup({ clipboard: { writeText: async () => Promise.reject(new Error('denied')) }, execResult: false });
  await assert.rejects(() => copy('x'), /denied/);
  assert.equal(log.removed, 1);
  assert.equal(log.refocused, 1);
});

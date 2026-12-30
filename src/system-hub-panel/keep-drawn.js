// ── What is drawn stays ──
// The state is read every few seconds: only what shows something else than before is written again, so the picture of the
// banner goes on, and the focus, the text selected and the scroll of a list are not lost.

// `was` is the page as it was drawn, `next` as it would be now (both detached), `live` the one shown: what the panel, a
// custom element or the user changed in it since is not a difference.
// The panel's own menu button, put in the banner once drawn, belongs to neither.
const shDrawnNodes = (el) => [...el.childNodes].filter((n) => n.localName !== 'ha-menu-button');
const shSameNodes = (a, b) => a.length === b.length && a.every((n, i) => n.nodeName === b[i].nodeName);

const shKeepAttributes = (live, was, next) => {
  for (const { name, value } of next.attributes) {
    if (was.getAttribute(name) === value) continue;
    live.setAttribute(name, value);
    if (name === 'value' && live.localName === 'input' && live.value !== value) live.value = value;
    if (name === 'checked') live.checked = true;
  }
  for (const { name } of was.attributes) {
    if (next.hasAttribute(name)) continue;
    live.removeAttribute(name);
    if (name === 'value' && live.localName === 'input') live.value = '';
    if (name === 'checked') live.checked = false;
  }
};

// A node for the page shown: the one of the detached page has pictures not loaded and handlers not set
const shShown = (n) => document.importNode(n, true);

/** `live` brought to what `next` shows, each part that shows the same as `was` left alone. */
export const shPatch = (live, was, next) => {
  if (was.isEqualNode(next)) return;
  if (live.nodeType !== 1) {
    live.nodeValue = next.nodeValue;
    return;
  }
  // A picture, or a logo the panel keeps from one drawing to the next: one for another, never changed in place
  if (live.localName === 'img' || live.shLogo) {
    live.replaceWith(shShown(next));
    return;
  }
  shKeepAttributes(live, was, next);
  const [now, before, after] = [live, was, next].map(shDrawnNodes);
  // Only its attributes differ: what an element put in itself stays (an icon draws itself again)
  if (before.length === after.length && before.every((n, i) => n.isEqualNode(after[i]))) return;
  // Not as it was drawn any more, or a field whose text is its value: written whole
  if (!shSameNodes(now, before) || ['select', 'textarea'].includes(live.localName)) {
    live.replaceChildren(...after.map(shShown));
    if (live.localName === 'textarea') live.value = live.defaultValue;
    return;
  }
  // A row added or gone: those the same before and after it stay, and one that changed beside them (the count at the head
  // of the list, its footer) is written in place
  let start = 0;
  let end = 0;
  if (!shSameNodes(before, after)) {
    const most = Math.min(before.length, after.length);
    const beside = (a, b, c, d) => a.nodeName === b.nodeName && c?.nodeType === 1 && Boolean(d) && c.isEqualNode(d);
    const changed = [];
    for (; start < most; start++) {
      const [a, b] = [before[start], after[start]];
      if (a.isEqualNode(b)) continue;
      if (!beside(a, b, before[start + 1], after[start + 1])) break;
      changed.push([now[start], a, b]);
    }
    for (; end < most - start; end++) {
      const [i, j] = [before.length - 1 - end, after.length - 1 - end];
      if (before[i].isEqualNode(after[j])) continue;
      if (end + 1 >= most - start || !beside(before[i], after[j], before[i - 1], after[j - 1])) break;
      changed.push([now[i], before[i], after[j]]);
    }
    const at = now[now.length - end] || null;
    for (const n of now.slice(start, now.length - end)) n.remove();
    for (const n of after.slice(start, after.length - end)) live.insertBefore(shShown(n), at);
    for (const nodes of changed) shPatch(...nodes);
    return;
  }
  for (const [i, n] of now.entries()) shPatch(n, before[i], after[i]);
};

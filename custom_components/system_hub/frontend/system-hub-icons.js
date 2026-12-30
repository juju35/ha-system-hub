// System Hub's sidebar icon, loaded on every page: the Status tab's emblem as an icon set (system-hub:good, :warn,
// :bad). The panel's icon is system-hub:status: the emblem of the status this page last read, its badge as in the
// Status tab. An administrator's page reads the status every 5 minutes (the panel's own code, without showing it), the
// panel when open at each read; the icon is drawn again when it changes, here only: the panel is never registered
// again for it (Home Assistant would rebuild an open panel, back on its first tab). The last one is kept by the
// browser, so that the sidebar shows it at once.
var SH_ICON_PATHS = {
  good: 'M84.5 222.1 244.5 90.1Q249.5 86 256 86Q262.5 86 267.5 90.1L293.7 111.7C292.6 117.7 292 123.8 292 130C292 140.9 293.7 151.3 296.9 161.1L256 127.3L151 214H156V386H356V223.3C367.2 227.6 379.3 230 392 230C404.9 230 417.2 227.6 428.6 223.1Q430.6 225.1 431.9 227.6Q433.6 230.7 433.9 234.3Q434.3 237.8 433.2 241.3Q432.2 244.7 429.9 247.5Q427.6 250.2 424.4 251.9Q421.3 253.6 417.7 253.9Q414.2 254.3 410.7 253.2Q407.3 252.2 404.5 249.9L392 239.5V388Q392 403.5 382.7 412.7Q373.5 422 358 422H154Q138.5 422 129.3 412.7Q120 403.5 120 388V239.5L107.5 249.9Q104.7 252.2 101.3 253.2Q97.8 254.3 94.3 253.9Q90.7 253.6 87.6 251.9Q84.4 250.2 82.1 247.5Q79.8 244.7 78.8 241.3Q77.7 237.8 78.1 234.3Q78.4 230.7 80.1 227.6Q81.8 224.4 84.5 222.1ZM474 130C474 175.3 437.3 212 392 212C346.7 212 310 175.3 310 130C310 84.7 346.7 48 392 48C437.3 48 474 84.7 474 130ZM290 300C290 305.3 288.8 310.2 286.7 314.7L306.7 332C309.5 330.7 312.7 330 316 330C328.2 330 338 339.8 338 352C338 364.2 328.2 374 316 374C303.8 374 294 364.2 294 352C294 349.8 294.3 347.7 294.9 345.6L274.9 328.3C269.5 331.9 263 334 256 334C249 334 242.5 331.9 237.1 328.3L217.1 345.6C217.7 347.7 218 349.8 218 352C218 364.2 208.2 374 196 374C183.8 374 174 364.2 174 352C174 339.8 183.8 330 196 330C199.3 330 202.5 330.7 205.3 332L225.3 314.7C223.2 310.2 222 305.3 222 300C222 295 223.1 290.2 225 285.9L205.7 269.8C202.7 271.2 199.5 272 196 272C183.8 272 174 262.2 174 250C174 237.8 183.8 228 196 228C208.2 228 218 237.8 218 250C218 252.1 217.7 254.1 217.2 255.9L236.6 272.1C242.1 268.3 248.8 266 256 266C263.2 266 269.9 268.3 275.4 272.1L294.8 255.9C294.3 254.1 294 252.1 294 250C294 237.8 303.8 228 316 228C328.2 228 338 237.8 338 250C338 262.2 328.2 272 316 272C312.5 272 309.3 271.2 306.3 269.8L287 285.9C288.9 290.2 290 295 290 300ZM339.3 126.1Q335.8 126.1 333.3 128.6Q330.8 131.1 330.8 134.6Q330.8 138.2 333.3 140.7Q335.8 143.2 339.3 143.2H367.2Q373 143.2 375.1 137.8L380 125.3L393.1 169.6Q394.1 173 397.2 174.7Q400.3 176.4 403.7 175.4Q408 174.1 409.4 169.8L421.5 132.3H444.7Q448.2 132.3 450.7 129.8Q453.2 127.3 453.2 123.8Q453.2 120.3 450.7 117.8Q448.2 115.3 444.7 115.3H415.2Q409 115.3 407.1 121.2L401.6 138.3L389.3 96.6Q388.1 92.6 384.3 91.1Q381 89.8 377.7 91.2Q374.5 92.6 373.2 95.9L361.4 126.1Z',
  warn: 'M84.5 222.1 244.5 90.1Q249.5 86 256 86Q262.5 86 267.5 90.1L293.7 111.7C292.6 117.7 292 123.8 292 130C292 140.9 293.7 151.3 296.9 161.1L256 127.3L151 214H156V386H356V223.3C367.2 227.6 379.3 230 392 230C404.9 230 417.2 227.6 428.6 223.1Q430.6 225.1 431.9 227.6Q433.6 230.7 433.9 234.3Q434.3 237.8 433.2 241.3Q432.2 244.7 429.9 247.5Q427.6 250.2 424.4 251.9Q421.3 253.6 417.7 253.9Q414.2 254.3 410.7 253.2Q407.3 252.2 404.5 249.9L392 239.5V388Q392 403.5 382.7 412.7Q373.5 422 358 422H154Q138.5 422 129.3 412.7Q120 403.5 120 388V239.5L107.5 249.9Q104.7 252.2 101.3 253.2Q97.8 254.3 94.3 253.9Q90.7 253.6 87.6 251.9Q84.4 250.2 82.1 247.5Q79.8 244.7 78.8 241.3Q77.7 237.8 78.1 234.3Q78.4 230.7 80.1 227.6Q81.8 224.4 84.5 222.1ZM474 130C474 175.3 437.3 212 392 212C346.7 212 310 175.3 310 130C310 84.7 346.7 48 392 48C437.3 48 474 84.7 474 130ZM290 300C290 305.3 288.8 310.2 286.7 314.7L306.7 332C309.5 330.7 312.7 330 316 330C328.2 330 338 339.8 338 352C338 364.2 328.2 374 316 374C303.8 374 294 364.2 294 352C294 349.8 294.3 347.7 294.9 345.6L274.9 328.3C269.5 331.9 263 334 256 334C249 334 242.5 331.9 237.1 328.3L217.1 345.6C217.7 347.7 218 349.8 218 352C218 364.2 208.2 374 196 374C183.8 374 174 364.2 174 352C174 339.8 183.8 330 196 330C199.3 330 202.5 330.7 205.3 332L225.3 314.7C223.2 310.2 222 305.3 222 300C222 295 223.1 290.2 225 285.9L205.7 269.8C202.7 271.2 199.5 272 196 272C183.8 272 174 262.2 174 250C174 237.8 183.8 228 196 228C208.2 228 218 237.8 218 250C218 252.1 217.7 254.1 217.2 255.9L236.6 272.1C242.1 268.3 248.8 266 256 266C263.2 266 269.9 268.3 275.4 272.1L294.8 255.9C294.3 254.1 294 252.1 294 250C294 237.8 303.8 228 316 228C328.2 228 338 237.8 338 250C338 262.2 328.2 272 316 272C312.5 272 309.3 271.2 306.3 269.8L287 285.9C288.9 290.2 290 295 290 300ZM401.3 92.8Q401.3 88.9 398.6 86.2Q395.9 83.5 392 83.5Q388.1 83.5 385.4 86.2Q382.7 88.9 382.7 92.8V139.3Q382.7 143.2 385.4 145.9Q388.1 148.6 392 148.6Q395.9 148.6 398.6 145.9Q401.3 143.2 401.3 139.3ZM403.6 168.8C403.6 162.3 398.4 157.1 392 157.1C385.6 157.1 380.4 162.3 380.4 168.8C380.4 175.2 385.6 180.4 392 180.4C398.4 180.4 403.6 175.2 403.6 168.8Z',
  bad: 'M84.5 222.1 244.5 90.1Q249.5 86 256 86Q262.5 86 267.5 90.1L293.7 111.7C292.6 117.7 292 123.8 292 130C292 140.9 293.7 151.3 296.9 161.1L256 127.3L151 214H156V386H356V223.3C367.2 227.6 379.3 230 392 230C404.9 230 417.2 227.6 428.6 223.1Q430.6 225.1 431.9 227.6Q433.6 230.7 433.9 234.3Q434.3 237.8 433.2 241.3Q432.2 244.7 429.9 247.5Q427.6 250.2 424.4 251.9Q421.3 253.6 417.7 253.9Q414.2 254.3 410.7 253.2Q407.3 252.2 404.5 249.9L392 239.5V388Q392 403.5 382.7 412.7Q373.5 422 358 422H154Q138.5 422 129.3 412.7Q120 403.5 120 388V239.5L107.5 249.9Q104.7 252.2 101.3 253.2Q97.8 254.3 94.3 253.9Q90.7 253.6 87.6 251.9Q84.4 250.2 82.1 247.5Q79.8 244.7 78.8 241.3Q77.7 237.8 78.1 234.3Q78.4 230.7 80.1 227.6Q81.8 224.4 84.5 222.1ZM474 130C474 175.3 437.3 212 392 212C346.7 212 310 175.3 310 130C310 84.7 346.7 48 392 48C437.3 48 474 84.7 474 130ZM290 300C290 305.3 288.8 310.2 286.7 314.7L306.7 332C309.5 330.7 312.7 330 316 330C328.2 330 338 339.8 338 352C338 364.2 328.2 374 316 374C303.8 374 294 364.2 294 352C294 349.8 294.3 347.7 294.9 345.6L274.9 328.3C269.5 331.9 263 334 256 334C249 334 242.5 331.9 237.1 328.3L217.1 345.6C217.7 347.7 218 349.8 218 352C218 364.2 208.2 374 196 374C183.8 374 174 364.2 174 352C174 339.8 183.8 330 196 330C199.3 330 202.5 330.7 205.3 332L225.3 314.7C223.2 310.2 222 305.3 222 300C222 295 223.1 290.2 225 285.9L205.7 269.8C202.7 271.2 199.5 272 196 272C183.8 272 174 262.2 174 250C174 237.8 183.8 228 196 228C208.2 228 218 237.8 218 250C218 252.1 217.7 254.1 217.2 255.9L236.6 272.1C242.1 268.3 248.8 266 256 266C263.2 266 269.9 268.3 275.4 272.1L294.8 255.9C294.3 254.1 294 252.1 294 250C294 237.8 303.8 228 316 228C328.2 228 338 237.8 338 250C338 262.2 328.2 272 316 272C312.5 272 309.3 271.2 306.3 269.8L287 285.9C288.9 290.2 290 295 290 300ZM370.7 95.5Q368 92.8 364.1 92.8Q360.2 92.8 357.5 95.5Q354.8 98.2 354.8 102.1Q354.8 106 357.5 108.7L378.8 130L357.5 151.3Q354.8 154 354.8 157.9Q354.8 161.8 357.5 164.5Q360.2 167.2 364.1 167.2Q368 167.2 370.7 164.5L392 143.2L413.3 164.5Q416 167.2 419.9 167.2Q423.8 167.2 426.5 164.5Q429.2 161.8 429.2 157.9Q429.2 154 426.5 151.3L405.2 130L426.5 108.7Q429.2 106 429.2 102.1Q429.2 98.2 426.5 95.5Q423.8 92.8 419.9 92.8Q416 92.8 413.3 95.5L392 116.8Z',
};
var SH_ICON_VIEWBOX = '48 24 444 444';
var SH_ICON_EVERY_MS = 300000;
var SH_TONE_KEY = 'system-hub-tone';

function shToneSaved() {
  try {
    var tone = localStorage.getItem(SH_TONE_KEY);
    return tone in SH_ICON_PATHS ? tone : 'good';
  } catch (_err) {
    return 'good';
  }
}
window.__systemHubTone ??= shToneSaved();

var SH_COUNT_KEY = 'system-hub-count';
var SH_BADGE_TONE_KEY = 'system-hub-badge-tone';
// The badge takes the overall tone, the same as the Status emblem (the sidebar icon): healthy, to watch or a problem.
var SH_BADGE_COLORS = {
  bad: 'var(--error-color, #db4437)',
  warn: 'var(--warning-color, #ffa600)',
  good: 'var(--success-color, #43a047)',
};
// Dark text reads on the amber badge, white on the others.
var SH_BADGE_TEXT = { warn: 'rgba(0,0,0,.87)' };

function shBadgeSaved() {
  try {
    var n = parseInt(localStorage.getItem(SH_COUNT_KEY), 10);
    var tone = localStorage.getItem(SH_BADGE_TONE_KEY);
    return { count: Number.isFinite(n) && n > 0 ? n : 0, tone: tone in SH_BADGE_COLORS ? tone : 'good' };
  } catch (_err) {
    return { count: 0, tone: 'good' };
  }
}
window.__systemHubBadge ??= shBadgeSaved();

window.customIcons = window.customIcons || {};
window.customIcons['system-hub'] = {
  getIcon: async (name) => ({
    path: SH_ICON_PATHS[name === 'status' ? window.__systemHubTone : name] || SH_ICON_PATHS.good,
    viewBox: SH_ICON_VIEWBOX,
  }),
  getIconList: async () => Object.keys(SH_ICON_PATHS).map((name) => ({ name })),
};

// The icons drawn before this set was known: drawn again. The number found. Home Assistant draws an icon whose set is
// not registered yet as a legacy <iron-icon>, and that ha-icon keeps the legacy mode for good (the flag is only cleared
// for MDI icons), so changing its icon alone left it blank until the page was reloaded: the flag is cleared first.
function shIconRedraw(root, depth = 0) {
  if (!root || depth > 8) return 0;
  let found = 0;
  for (const el of root.querySelectorAll('*')) {
    if (el.localName === 'ha-icon' && String(el.icon || '').startsWith('system-hub:')) {
      const icon = el.icon;
      el._legacy = false;
      el.icon = '';
      requestAnimationFrame(() => {
        el.icon = icon;
      });
      found += 1;
    }
    if (el.shadowRoot) found += shIconRedraw(el.shadowRoot, depth + 1);
  }
  return found;
}

// Home Assistant clears an ha-icon's legacy flag only for MDI icons, so an icon drawn before this set was known stayed
// blank even when drawn again. Patched once (shared with the other icon sets): ha-icon clears the flag itself whenever
// the icon's set is known.
customElements.whenDefined('ha-icon').then(() => {
  var proto = customElements.get('ha-icon')?.prototype;
  if (!proto || proto.__customIconsLegacyFix || typeof proto._loadIcon !== 'function') return;
  proto.__customIconsLegacyFix = true;
  var load = proto._loadIcon;
  proto._loadIcon = function (...args) {
    var prefix = String(this.icon || '').split(':')[0];
    if (prefix && window.customIcons?.[prefix]) this._legacy = false;
    return load.apply(this, args);
  };
});

// The sidebar's System Hub icons stuck in legacy mode (drawn before this module ran: first load, app resumed, panel
// added while the page was open), drawn again once evaluated (updateComplete).
function shIconFixLegacy(root) {
  for (var el of root?.querySelectorAll('ha-icon') || []) {
    if (!String(el.icon || '').startsWith('system-hub:')) continue;
    const icon = el;
    icon.updateComplete?.then(() => {
      if (!icon._legacy) return;
      const name = icon.icon;
      icon._legacy = false;
      icon.icon = '';
      requestAnimationFrame(() => {
        icon.icon = name;
      });
    });
  }
}

function shSidebarRoot() {
  return document
    .querySelector('home-assistant')
    ?.shadowRoot?.querySelector('home-assistant-main')
    ?.shadowRoot?.querySelector('ha-sidebar')?.shadowRoot;
}

// Until the sidebar exists (every 250 ms, up to 60 s), then for good: its icons fixed now and whenever it rebuilds
// its items. The one-shot redraw used before stopped at the first icon found, even one not evaluated yet, and missed
// the sidebar rebuilt later: the emblem stayed blank until the page was reloaded.
function shIconWatch(tries = 240) {
  var root = shSidebarRoot();
  if (!root) {
    if (tries > 1) setTimeout(() => shIconWatch(tries - 1), 250);
    return;
  }
  shIconFixLegacy(root);
  if (root.__systemHubIconWatch) return;
  root.__systemHubIconWatch = true;
  var queued = 0;
  new MutationObserver(() => {
    if (queued) return;
    queued = requestAnimationFrame(() => {
      queued = 0;
      shIconFixLegacy(root);
    });
  }).observe(root, { childList: true, subtree: true });
}

// The status read (good, warn or bad): the sidebar icon drawn again when it changes, the tone kept for the next page
window.systemHubSetTone = (tone) => {
  if (!(tone in SH_ICON_PATHS) || tone === window.__systemHubTone) return;
  window.__systemHubTone = tone;
  try {
    localStorage.setItem(SH_TONE_KEY, tone);
  } catch (_err) {
    // drawn anyway, not kept
  }
  shIconRedraw(document.querySelector('home-assistant')?.shadowRoot);
};

// The System Hub item in Home Assistant's sidebar, or null until the sidebar is drawn. The recent sidebar gives each
// item the id `sidebar-panel-<path>` and sets its href as a property (not an attribute), so the id is the reliable
// hook; `[href]` and `[data-panel]` catch the older sidebars (an <a> wrapping a paper-icon-item).
function shSidebarItem() {
  var ha = document.querySelector('home-assistant')?.shadowRoot;
  var sidebar = ha?.querySelector('home-assistant-main')?.shadowRoot?.querySelector('ha-sidebar')?.shadowRoot;
  if (!sidebar) return null;
  return (
    sidebar.querySelector('#sidebar-panel-system-hub') ||
    sidebar.querySelector('[href="/system-hub"]') ||
    sidebar.querySelector('[data-panel="system-hub"]')
  );
}

// One badge span, styled as Home Assistant's own sidebar badge (class `badge`, so the sidebar's CSS places it and
// shows or hides it by slot and expanded state) but in our tone instead of the accent colour.
function shBadgeSpan(text, tone, slot, key) {
  var el = document.createElement('span');
  el.className = 'badge system-hub-badge';
  el.slot = slot;
  el.dataset.key = key;
  el.textContent = text;
  // The start badge (shown collapsed, over the icon) is placed by Home Assistant's `ha-svg-icon + .badge` rule — but a
  // custom panel's sidebar icon is an <ha-icon>, not a bare <ha-svg-icon>, so that rule does not match and the badge
  // would sit in the start slot and push the panel label to the right. Position it ourselves (over the icon, like
  // Home Assistant's own: top var(--ha-space-1), left 26px) so it never affects the row's layout; the end badge stays
  // in flow at the trailing edge. The host's expanded/collapsed opacity rules still show the right one by slot.
  var place = slot === 'start' ? 'position:absolute; top:var(--ha-space-1, 4px); left:26px; z-index:1; pointer-events:none; ' : '';
  el.style.cssText = `${place}display:inline-flex; justify-content:center; min-width:18px; height:18px; box-sizing:border-box; padding:0 5px; align-items:center; border-radius:9px; font-size:11px; font-weight:500; line-height:1; color:${SH_BADGE_TEXT[tone] || '#fff'}; background:${SH_BADGE_COLORS[tone]};`;
  return el;
}

// The badge on the sidebar item: the number of points to check, in the overall tone, like the notifications count;
// none when all is good. On the recent sidebar (ha-list-item-button / ha-md-list-item) it mirrors Home Assistant's
// own badge — a span in the start slot (shown when the sidebar is collapsed, over the icon) and one in the end slot
// (shown when expanded) — so the sidebar's CSS handles the placement and the collapsed/expanded switch. On the older
// sidebar (an <a>) a single span is placed at the right. Redrawn when Home Assistant rebuilds its items; unchanged,
// it writes nothing (so the observer below does not loop).
function shBadgeRedraw() {
  var item = shSidebarItem();
  if (!item) return false;
  var count = window.__systemHubBadge.count;
  var tone = window.__systemHubBadge.tone;
  var spans = item.querySelectorAll(':scope > .system-hub-badge');
  if (!count) {
    for (var b of spans) b.remove();
    return true;
  }
  var text = count > 99 ? '99+' : String(count);
  var key = `${tone}:${text}`;
  if (item.localName === 'a') {
    var badge = spans[0];
    if (badge && badge.dataset.key === key) return true;
    if (!badge) {
      badge = document.createElement('span');
      badge.className = 'system-hub-badge';
      item.style.position = 'relative';
      item.appendChild(badge);
    }
    badge.dataset.key = key;
    badge.textContent = text;
    badge.style.cssText = `position:absolute; right:12px; top:50%; transform:translateY(-50%); min-width:18px; height:18px; box-sizing:border-box; padding:0 5px; display:inline-flex; align-items:center; justify-content:center; border-radius:9px; font-size:11px; font-weight:500; line-height:1; pointer-events:none; z-index:1; color:${SH_BADGE_TEXT[tone] || '#fff'}; background:${SH_BADGE_COLORS[tone]};`;
    return true;
  }
  if (spans.length === 2 && spans[0].dataset.key === key) return true;
  for (var old of spans) old.remove();
  // The start badge goes right after the icon, so the sidebar's `ha-svg-icon + .badge` rule places it over the icon.
  var icon = item.querySelector(':scope > ha-svg-icon[slot="start"]') || item.querySelector(':scope > ha-icon[slot="start"]');
  var start = shBadgeSpan(text, tone, 'start', key);
  if (icon) item.insertBefore(start, icon.nextSibling);
  else item.appendChild(start);
  item.appendChild(shBadgeSpan(text, tone, 'end', key));
  return true;
}

// Until the sidebar has drawn the item (it may come after this module): every 250 ms for 5 seconds
function shBadgeRedrawSoon(tries = 20) {
  if (shBadgeRedraw() || tries <= 1) return;
  setTimeout(() => shBadgeRedrawSoon(tries - 1), 250);
}

// The sidebar rebuilds its items (opened, folded, panels changed, the item shown again): the badge is added again when
// it is dropped. The sidebar itself is watched, with or without the item: a user who does not have it (not an
// administrator, item hidden) costs nothing. Until the sidebar exists: every 500 ms, up to 60 s, a single wait at a time.
function shBadgeObserve(tries = 120) {
  clearTimeout(window.__systemHubBadgeWait);
  var sidebar = shSidebarRoot();
  if (!sidebar) {
    if (tries > 1) window.__systemHubBadgeWait = setTimeout(() => shBadgeObserve(tries - 1), 500);
    return;
  }
  if (sidebar.__systemHubBadgeObserved) return;
  sidebar.__systemHubBadgeObserved = true;
  new MutationObserver(() => {
    if (window.__systemHubBadgeRaf) return;
    window.__systemHubBadgeRaf = requestAnimationFrame(() => {
      window.__systemHubBadgeRaf = 0;
      shBadgeRedraw();
    });
  }).observe(sidebar, { childList: true, subtree: true });
}

// The number of points to check and the most serious one, from the panel's read: the sidebar badge drawn again when
// it changes, kept for the next page
window.systemHubSetBadge = (count, tone) => {
  count = Math.max(0, parseInt(count, 10) || 0);
  if (!(tone in SH_BADGE_COLORS)) tone = 'good';
  if (window.__systemHubBadge.count === count && window.__systemHubBadge.tone === tone) return;
  window.__systemHubBadge = { count: count, tone: tone };
  try {
    localStorage.setItem(SH_COUNT_KEY, String(count));
    localStorage.setItem(SH_BADGE_TONE_KEY, tone);
  } catch (_err) {
    // drawn anyway, not kept
  }
  shBadgeRedraw();
};

// When the status was last read by this browser, in any of its tabs
var SH_READ_KEY = 'system-hub-read';
function shReadLately() {
  try {
    var ago = Date.now() - Number(localStorage.getItem(SH_READ_KEY));
    return ago >= 0 && ago < SH_ICON_EVERY_MS - 1000;
  } catch (_err) {
    return false;
  }
}

// The status, read as the panel reads it (its module, without showing it), reported for the sidebar icon. The panel's
// module is large: loaded only when the sidebar shows the item, and not when the badge kept by the browser is recent.
async function shIconFollow() {
  var hass = document.querySelector('home-assistant')?.hass;
  var panel = hass?.panels?.['system-hub'];
  if (!hass?.user?.is_admin || !panel || document.hidden || !shSidebarItem() || shReadLately()) return;
  try {
    if (!customElements.get('system-hub-panel')) await import(panel.config._panel_custom.module_url);
    var Panel = customElements.get('system-hub-panel');
    var probe = (window.__systemHubProbe ??= new Panel());
    probe._headless = true;
    probe._hass = hass;
    // Its tone sent with the read when the sidebar shows another one
    await probe._load();
    localStorage.setItem(SH_READ_KEY, String(Date.now()));
  } catch (_err) {
    // read again next time
  }
}

// The sidebar as this page last drew it. Home Assistant can rebuild it without reloading the page (restart or update of
// Home Assistant, connection lost and back, app resumed): the observers and the redraws are tied to the sidebar element,
// so a new one is taken up again — otherwise the icon and the badge stayed missing until the page was reloaded.
function shSidebarCheck(force) {
  var root = shSidebarRoot();
  if (!root || (!force && root === window.__systemHubSidebarRoot)) return;
  window.__systemHubSidebarRoot = root;
  shIconRedraw(document.querySelector('home-assistant')?.shadowRoot);
  shIconWatch(1);
  shBadgeRedrawSoon();
  shBadgeObserve();
}

// At each load of this module (a new version included), even on a page that already ran an older one
shIconRedraw(document.querySelector('home-assistant')?.shadowRoot);
shIconWatch();
shBadgeRedrawSoon();
shBadgeObserve();

if (!window.__systemHubIcons) {
  window.__systemHubIcons = true;
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') shSidebarCheck(true);
  });
  window.addEventListener('connection-status', (ev) => {
    if (ev.detail === 'connected') setTimeout(() => shSidebarCheck(true), 1000);
  });
  // A sidebar replaced without any event: looked for every 5 seconds (a single element lookup)
  setInterval(() => shSidebarCheck(false), 5000);
  // The status read a few seconds after the page, once Home Assistant has drawn it, then every 5 minutes
  setTimeout(() => (window.requestIdleCallback ? window.requestIdleCallback(shIconFollow, { timeout: 10000 }) : shIconFollow()), 5000);
  setInterval(shIconFollow, SH_ICON_EVERY_MS);
}

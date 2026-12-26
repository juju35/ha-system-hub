// Devices → House (Inventory view, column editor, CSV/PDF export, privacy blur, and device documentation:
// notes, photos, uploaded files, links, manual archiving, and AI manual lookup).
import { shCopyText, shDownloadCsv, shErr, shEsc, shPrintTable } from "./core.js";
import { SystemHubPanel } from "./panel.js";

export var SH_INV_COLS = [
  'num',
  'status',
  'internet',
  'kids',
  'name',
  'model',
  'area',
  'distance',
  'home',
  'ip',
  'mac',
  'bleaddr',
  'scanner',
  'scannerip',
  'maker',
  'integration',
  'fw',
  'signal',
  'temp',
  'ble',
  'battery',
  'added',
  'seen',
  'photos',
  'manual',
  'files',
  'note',
];

export var SH_INV_OPTIONAL = new Set([
  'kids',
  'model',
  'maker',
  'fw',
  'seen',
  'internet',
  'distance',
  'home',
  'ip',
  'mac',
  'bleaddr',
  'scanner',
  'scannerip',
  'signal',
  'temp',
  'ble',
  'battery',
  'added',
  'manual',
  'files',
]);

export var SH_INV_BLUR = new Set(['ip', 'mac', 'bleaddr', 'scannerip']);

export var SH_INV_HEAD_ICONS = {
  status: 'mdi:circle-medium',
  internet: 'mdi:earth',
  distance: 'mdi:ruler',
  home: 'mdi:home-outline',
  signal: 'mdi:wifi',
  temp: 'mdi:thermometer',
  ble: 'mdi:bluetooth',
  battery: 'mdi:battery-70',
  photos: 'mdi:image-outline',
  manual: 'mdi:book-open-page-variant-outline',
  note: 'mdi:note-text-outline',
};

export var SH_INV_DEFAULT = {
  view: { order: SH_INV_COLS.filter((c) => c !== 'kids'), off: ['files', 'added'], w: {}, n: {} },
  print: {
    order: SH_INV_COLS.filter((c) => c !== 'kids'),
    off: ['status', 'seen', 'added', 'manual'],
    w: { num: 7, internet: 10, name: 24, model: 20, area: 18, ip: 24, mac: 28, maker: 16, fw: 18, signal: 14, temp: 11, battery: 13, photos: 20, files: 24, note: 48 },
    n: {},
  },
};

var SH_INV_MM = 3.7795;

export var SH_HOUSE_INV_METHODS = {
  _invPref(key, fallback) {
    try {
      var val = localStorage.getItem(`system_hub.inv.${key}`);
      return val === null ? fallback : val;
    } catch {
      return fallback;
    }
  },

  _invSetPref(key, val) {
    try {
      localStorage.setItem(`system_hub.inv.${key}`, String(val));
    } catch {
      /* Storage optional. */
    }
  },

  _invCfg(tgt) {
    var side = tgt === 'print' ? 'print' : 'view';
    var saved = null;
    try {
      saved = JSON.parse(localStorage.getItem(`system_hub.inv.layout.${side}`) || 'null');
    } catch {
      saved = null;
    }
    var base = SH_INV_COLS.filter((k) => k !== 'kids');
    var fallback = SH_INV_DEFAULT[side];
    var src = saved || fallback;
    var order = (src.order || []).filter((k) => base.includes(k));
    var off = new Set(src.off || []);
    base.forEach((k, i) => {
      if (order.includes(k)) return;
      var j = i - 1;
      while (j >= 0 && !order.includes(base[j])) j--;
      order.splice(j >= 0 ? order.indexOf(base[j]) + 1 : 0, 0, k);
      if (fallback.off.includes(k)) off.add(k);
    });
    return { order, off, w: { ...(src.w || {}) }, n: { ...(src.n || {}) } };
  },

  _invSaveCfg(tgt, cfg) {
    var side = tgt === 'print' ? 'print' : 'view';
    this._invSetPref(`layout.${side}`, JSON.stringify({ order: cfg.order, off: [...cfg.off], w: cfg.w || {}, n: cfg.n || {} }));
  },

  _invColTitle(col) {
    if (col === 'num') return '#';
    return this._t(`hs_col_${col}`);
  },

  _invTempText(c) {
    if (c == null) return '';
    var unit = this._hass?.config?.unit_system?.temperature;
    return unit === '°F' ? `${((c * 9) / 5 + 32).toFixed(1)} °F` : `${Number(c).toFixed(1)} °C`;
  },

  _invDocs(d) {
    return d?.docs || this._in?.hs?.data?.docs || {};
  },

  _invManualDocs(dev) {
    if (!dev || String(dev.id).includes('~')) return [];
    var m = (this._invDocs().manuals || {})[dev.id] || {};
    var out = [];
    var shortName = (n, lim = 24) => {
      var clean = String(n || '').replace(/\.[A-Za-z0-9]{1,8}$/, '').replace(/^www\./, '');
      return clean.length > lim ? `${clean.slice(0, 12)}…${clean.slice(-9)}` : clean;
    };
    var hostOf = (u) => {
      try {
        return new URL(u).hostname;
      } catch {
        return u;
      }
    };
    if (m.file) {
      out.push({ href: m.file, kind: 'local', name: m.name || 'PDF', short: `PDF · ${shortName(m.name || 'PDF', 20)}`, title: `${this._t('hs_doc_local')}: ${m.name || 'PDF'}` });
    } else if (m.link) {
      var h = hostOf(m.link);
      out.push({ href: m.link, kind: m.ai ? 'ai' : 'link', name: h, short: shortName(h), title: `${this._t(m.ai ? 'hs_doc_ai_link' : 'hs_doc_link')}: ${h}` });
    }
    (m.links || []).forEach((x) => {
      var h2 = hostOf(x.url);
      out.push({ href: x.url, kind: 'link', linkId: x.id, name: x.title || h2, short: shortName(x.title || h2), title: x.title || h2 });
    });
    (m.docs || []).forEach((x) => {
      out.push({ href: x.url, kind: 'own', id: x.id, name: x.name || 'document', short: `${String(x.ext || 'file').toUpperCase()} · ${shortName(x.name || 'doc', 20)}`, title: x.name || 'document' });
    });
    return out;
  },

  _invFileNames(dev) {
    return [...new Set(this._invManualDocs(dev).map((x) => x.name).filter(Boolean))];
  },

  _invRows(d) {
    var areas = new Map([...d.floors.flatMap((f) => f.areas), ...d.loose].map((a) => [a.id, a.name]));
    var list = [];
    for (var [dev, , area] of this._hsAll(d)) {
      list.push({
        ...dev,
        area_name: area?.name || areas.get(dev.area_id) || '',
        online: dev.status !== 'unreachable' && dev.status !== 'disabled',
        is_channel: false,
        parent: null,
      });
      for (var ch of dev.channels || []) {
        list.push({
          id: ch.id,
          parent: dev.id,
          is_channel: true,
          name: ch.name,
          model: ch.domain,
          manufacturer: dev.manufacturer,
          area_id: dev.area_id,
          area_name: area?.name || areas.get(dev.area_id) || '',
          integration: dev.integration,
          protocols: dev.protocols,
          status: ch.online ? 'ok' : 'unreachable',
          online: ch.online,
          reported: ch.last_seen,
          entity_id: ch.entity_id,
        });
      }
    }
    if (d.server_ip) {
      list.push({
        id: 'ha~server',
        name: `${this._hass?.config?.location_name || 'Home Assistant'} (Server)`,
        manufacturer: 'Home Assistant',
        model: 'Server',
        integration: 'homeassistant',
        protocols: [],
        ip: d.server_ip,
        online: true,
        status: 'ok',
        area_name: '',
        is_channel: false,
        parent: null,
      });
    }
    for (var ent of d.yaml_entities || []) {
      list.push({
        id: ent.id,
        entity_id: ent.entity_id,
        name: ent.name,
        model: ent.domain,
        integration: ent.integration,
        protocols: [ent.integration.toUpperCase()],
        area_name: ent.area || '',
        online: ent.online,
        status: ent.online ? 'ok' : 'unreachable',
        reported: ent.reported,
        is_channel: false,
        parent: null,
      });
    }
    return list;
  },

  _invSw(entityId) {
    if (!entityId || !this._hass?.states) return null;
    var st = this._hass.states[entityId];
    return st ? st.state : 'unavailable';
  },

  _invHas(dev, col, presentIds) {
    switch (col) {
      case 'kids':
        return Boolean(dev.parent && presentIds.has(dev.parent));
      case 'internet':
        return Boolean(dev.internet_switch);
      case 'model':
        return Boolean(dev.model);
      case 'maker':
        return Boolean(dev.manufacturer);
      case 'fw':
        return Boolean(dev.sw_version);
      case 'seen':
        return Boolean(dev.reported);
      case 'distance':
        return dev.ble?.distance != null;
      case 'home':
        return dev.ble?.home != null;
      case 'ip':
        return Boolean(dev.ip);
      case 'mac':
        return Boolean(dev.mac);
      case 'bleaddr':
        return Boolean(dev.ble?.address);
      case 'scanner':
        return Boolean(dev.ble?.scanner);
      case 'scannerip':
        return Boolean(dev.ble?.scanner_ip);
      case 'signal':
        return dev.signal?.value != null;
      case 'temp':
        return dev.temp != null;
      case 'ble':
        return Boolean(dev.ble_switch);
      case 'battery':
        return dev.battery != null;
      case 'added':
        return Boolean(dev.added);
      case 'manual':
        return this._invManualDocs(dev).length > 0;
      case 'files':
        return this._invFileNames(dev).length > 0;
      default:
        return true;
    }
  },

  _invVal(dev, col) {
    var docs = this._invDocs();
    switch (col) {
      case 'status':
        return dev.online ? 1 : 0;
      case 'internet': {
        var s = this._invSw(dev.internet_switch);
        return s === 'on' ? 2 : s === 'off' ? 1 : 0;
      }
      case 'name':
        return String(dev.name || '').toLowerCase();
      case 'model':
        return String(dev.model || '').toLowerCase();
      case 'area':
        return String(dev.area_name || 'zzz').toLowerCase();
      case 'distance':
        return dev.ble?.distance ?? 9999;
      case 'home':
        return dev.ble?.home == null ? -1 : dev.ble.home ? 1 : 0;
      case 'ip':
        return String(dev.ip || '')
          .split('.')
          .map((x) => x.padStart(3, '0'))
          .join('.');
      case 'mac':
        return dev.mac || '';
      case 'bleaddr':
        return dev.ble?.address || '';
      case 'scanner':
        return dev.ble?.scanner || '';
      case 'scannerip':
        return dev.ble?.scanner_ip || '';
      case 'maker':
        return String(dev.manufacturer || '').toLowerCase();
      case 'integration':
        return String(dev.integration || '').toLowerCase();
      case 'fw':
        return String(dev.sw_version || '');
      case 'signal':
        return dev.signal?.value ?? -999;
      case 'temp':
        return dev.temp ?? -999;
      case 'ble': {
        var b = this._invSw(dev.ble_switch);
        return b === 'on' ? 2 : b === 'off' ? 1 : 0;
      }
      case 'battery':
        return dev.battery ?? -1;
      case 'added':
        return dev.added || '';
      case 'seen':
        return dev.reported || '';
      case 'photos':
        return (docs.photos?.[dev.id] || []).length;
      case 'manual':
        return this._invManualDocs(dev).length ? 0 : 1;
      case 'files':
        return this._invFileNames(dev).join(', ');
      case 'note':
        return String(docs.notes?.[dev.id]?.t || '').toLowerCase();
      default:
        return 0;
    }
  },

  _invMatch(dev, cat, q) {
    if (cat === 'offline' && dev.online) return false;
    if (cat === 'battery' && dev.battery == null) return false;
    if (cat === 'hub' && !dev.hub) return false;
    if (cat?.startsWith('int:') && dev.integration !== cat.slice(4) && !(dev.domains || []).includes(cat.slice(4))) return false;
    if (cat?.startsWith('proto:') && !(dev.protocols || []).includes(cat.slice(6))) return false;
    if (!q) return true;
    var note = this._invDocs().notes?.[dev.id]?.t || '';
    var hay = [dev.name, dev.model, dev.manufacturer, dev.area_name, dev.ip, dev.mac, dev.integration, dev.sw_version, note, dev.online ? 'online' : 'offline']
      .filter(Boolean)
      .join(' ')
      .toLowerCase();
    return hay.includes(q);
  },

  _invSorted(rows, forceOpen = false) {
    var cat = this._draft.hs_inv_cat || '';
    var q = (this._draft.hs_q || '').trim().toLowerCase();
    var match = new Set(rows.filter((dev) => this._invMatch(dev, cat, q)).map((dev) => dev.id));
    var col = this._hsInvSortCol || 'area';
    var dir = this._hsInvSortDir || 1;
    var nat = { numeric: true, sensitivity: 'base' };
    var sorted = rows.slice().sort((a, b) => {
      var x = this._invVal(a, col);
      var y = this._invVal(b, col);
      var cmp = typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), undefined, nat);
      return (cmp || String(a.name).localeCompare(String(b.name), undefined, nat)) * (this._hsInvSortCol ? dir : 1);
    });
    if (this._hsFreeze && this._hsInvLastOrder) {
      var pos = new Map(this._hsInvLastOrder.map((id, i) => [id, i]));
      var old = sorted.filter((dev) => pos.has(dev.id)).sort((a, b) => pos.get(a.id) - pos.get(b.id));
      var fresh = sorted.filter((dev) => !pos.has(dev.id));
      sorted = [...old, ...fresh];
    }
    this._hsInvLastOrder = sorted.map((dev) => dev.id);
    var present = new Set(sorted.map((dev) => dev.id));
    var kids = new Map();
    for (var dev of sorted) {
      if (dev.parent && present.has(dev.parent)) {
        if (!kids.has(dev.parent)) kids.set(dev.parent, []);
        kids.get(dev.parent).push(dev);
      }
    }
    var docs = this._invDocs();
    var kidFilter = this._invPref('kidfilter', '0') === '1';
    var expAll = this._invPref('expand', '0') === '1';
    var expSet = (this._hsInvExp ||= new Set());
    var out = [];
    var kidCounts = new Map();
    for (var parent of sorted) {
      if (parent.parent && present.has(parent.parent)) continue;
      var list = kids.get(parent.id) || [];
      if (kidFilter) list = list.filter((c) => docs.notes?.[c.id]?.t?.trim() || (docs.photos?.[c.id] || []).length);
      var shownKids = q || cat ? list.filter((c) => match.has(c.id)) : list;
      if ((q || cat) && !match.has(parent.id) && !shownKids.length) continue;
      out.push({ dev: parent, depth: 0, kids: shownKids.length });
      if (list.length) kidCounts.set(parent.id, shownKids.length);
      var auto = (q || cat) && !match.has(parent.id) && shownKids.length > 0;
      if (shownKids.length && (forceOpen || expAll || expSet.has(parent.id) || auto)) {
        for (var child of shownKids) out.push({ dev: child, depth: 1, kids: 0 });
      }
    }
    return { rows: out, matchCount: match.size, kidCounts };
  },

  _hsInventory(d) {
    var allRows = this._invRows(d);
    var presentIds = new Set(allRows.map((r) => r.id));
    var edit = Boolean(this._hsInvEdit);
    var tgt = this._hsInvTgt || this._invPref('tgt', 'view');
    var vcfg = this._invCfg('view');
    var act = tgt === 'print' ? this._invCfg('print') : vcfg;
    var activeCfg = edit ? act : vcfg;
    var { rows, matchCount, kidCounts } = this._invSorted(allRows);
    var hasTree = [...kidCounts.values()].some((n) => n > 0);
    var hidden = new Set(edit ? [] : vcfg.off);
    SH_INV_OPTIONAL.forEach((col) => {
      if (!allRows.some((dev) => this._invHas(dev, col, presentIds))) hidden.add(col);
    });
    if (!hasTree) hidden.add('kids');
    var shownCols = activeCfg.order.filter((col) => !hidden.has(col));
    if (!hidden.has('kids')) shownCols.splice(Math.max(0, shownCols.indexOf('name')), 0, 'kids');

    var integrations = [...new Set(allRows.map((r) => r.integration).filter(Boolean))].sort();
    var protocols = [...new Set(allRows.flatMap((r) => r.protocols || []))].sort();
    var cat = this._draft.hs_inv_cat || '';
    var catOpts = [
      ['', this._t('hs_show_all')],
      ['offline', this._t('hs_status_unreachable')],
      ['battery', this._t('tab_batteries')],
      ['hub', this._t('hs_hubs')],
      ...protocols.map((p) => [`proto:${p}`, p]),
      ...integrations.map((i) => [`int:${i}`, this._integrationName(i)]),
    ]
      .map(([v, lbl]) => `<option value="${shEsc(v)}"${v === cat ? ' selected' : ''}>${shEsc(lbl)}</option>`)
      .join('');

    var blur = this._invPref('blur', '0') === '1';
    var thumbs = this._invPref('thumbs', '1') !== '0';
    var comments = this._invPref('comments', '1') !== '0';
    var dense = this._invPref('dense', '0') === '1';
    var ori = this._invPref('ori', 'portrait');
    var pcolor = this._invPref('pcolor', '1') !== '0';
    var expAll = this._invPref('expand', '0') === '1';
    var kidFilter = this._invPref('kidfilter', '0') === '1';
    var docs = this._invDocs();

    var iconBtn = (action, icon, title, on = false, extra = '') =>
      `<button class="act quiet${on ? ' primary' : ''}" data-action="${action}" aria-pressed="${on}" title="${shEsc(title)}" aria-label="${shEsc(title)}"${extra}><ha-icon icon="${icon}"></ha-icon></button>`;

    var toolbar = `<div class="actions hsbar hsinvbar">
      <select class="hsput" data-draft="hs_inv_cat" aria-label="${shEsc(this._t('hs_inv_filter'))}">${catOpts}</select>
      ${iconBtn('hs_inv_refresh', 'mdi:refresh', this._t('refresh'))}
      ${iconBtn('hs_inv_pause', this._paused ? 'mdi:play' : 'mdi:pause', this._t(this._paused ? 'hs_inv_resume' : 'hs_inv_pause'), Boolean(this._paused))}
      ${iconBtn('hs_inv_csv', 'mdi:file-delimited-outline', this._t('export_csv'))}
      ${iconBtn('hs_inv_print', 'mdi:printer-outline', this._t('hs_inv_print'))}
      ${iconBtn('hs_inv_pcolor', 'mdi:palette-outline', this._t(pcolor ? 'hs_inv_color' : 'hs_inv_bw'), !pcolor)}
      ${iconBtn('hs_inv_ori', ori === 'portrait' ? 'mdi:crop-portrait' : 'mdi:crop-landscape', this._t(ori === 'portrait' ? 'hs_inv_portrait' : 'hs_inv_landscape'))}
      ${iconBtn('hs_inv_blur', blur ? 'mdi:eye-off-outline' : 'mdi:eye-outline', this._t('hs_inv_blur'), blur)}
      ${iconBtn('hs_inv_thumbs', thumbs ? 'mdi:image-outline' : 'mdi:image-off-outline', this._t('hs_inv_thumbs'), !thumbs)}
      ${iconBtn('hs_inv_comments', comments ? 'mdi:comment-text-outline' : 'mdi:comment-off-outline', this._t('hs_inv_comments'), !comments)}
      ${iconBtn('hs_inv_dense', 'mdi:format-line-spacing', this._t('hs_inv_dense'), dense)}
      ${hasTree ? iconBtn('hs_inv_expand', expAll ? 'mdi:unfold-less-horizontal' : 'mdi:unfold-more-horizontal', this._t('hs_inv_expand'), expAll) : ''}
      ${hasTree ? iconBtn('hs_inv_kidfilter', 'mdi:filter-outline', this._t('hs_inv_kidfilter'), kidFilter) : ''}
      ${docs.ai ? iconBtn('hs_inv_ai', 'mdi:creation', this._t('hs_inv_ai_all')) : ''}
      <span class="muted">${shEsc(this._t('hs_n_of', { n: matchCount, total: allRows.length }))}</span>
      <span class="grow"></span>
      ${iconBtn('hs_inv_edit', 'mdi:table-column', this._t('hs_inv_columns'), edit)}
    </div>`;

    var editBar = '';
    if (edit) {
      var impBox = this._hsInvImport
        ? `<div class="actions hsbar"><input class="hsput" style="max-width:340px;flex:1" data-draft="hs_inv_import_json" placeholder="${shEsc(this._t('hs_inv_import_hint'))}" value="${shEsc(this._draft.hs_inv_import_json || '')}">${this._button('hs_inv_import_apply', 'mdi:check', this._t('save'), { primary: true })}${this._button('hs_inv_import_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`
        : '';
      var rstBox =
        this._confirm === 'hs_inv_reset'
          ? `<div class="confirm" role="alertdialog">${shEsc(this._t('hs_inv_reset_confirm'))}${this._button('hs_inv_reset_ok', 'mdi:restore', this._t('hs_inv_reset'), { danger: true })}${this._button('cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`
          : '';
      editBar = `<div class="actions hsbar hsinvedit ${tgt}">
        <div class="hssegs" role="group">
          <button class="hsseg${tgt === 'view' ? ' on' : ''}" data-action="hs_inv_tgt" data-tgt="view">${shEsc(this._t('hs_inv_tgt_view'))}</button>
          <button class="hsseg${tgt === 'print' ? ' on' : ''}" data-action="hs_inv_tgt" data-tgt="print">${shEsc(this._t('hs_inv_tgt_print'))}</button>
        </div>
        ${this._button('hs_inv_auto', 'mdi:arrow-expand-horizontal', 'Auto', { quiet: true })}
        ${this._button('hs_inv_copy_layout', 'mdi:content-copy', this._t('hs_inv_copy_layout'), { quiet: true })}
        ${this._button('hs_inv_import_open', 'mdi:import', this._t('hs_inv_import_layout'), { quiet: true })}
        ${this._button('hs_inv_reset', 'mdi:restore', this._t('hs_inv_reset'), { quiet: true })}
        <span class="grow"></span>
        ${this._button('hs_inv_edit', 'mdi:check', this._t('hs_close'), { primary: true })}
      </div>${impBox}${rstBox}`;
    }

    var netAsk = '';
    if (this._hsNetConfirm) {
      var nc = this._hsNetConfirm;
      netAsk = `<div class="confirm" role="alertdialog">${shEsc(this._t(nc.on ? 'hs_inv_net_block' : 'hs_inv_net_allow', { name: nc.name }))}
        ${this._button('hs_inv_net_ok', nc.on ? 'mdi:web-off' : 'mdi:web', this._t(nc.on ? 'hs_inv_block' : 'hs_inv_allow'), { danger: nc.on, primary: !nc.on })}
        ${this._button('hs_inv_net_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`;
    }

    var aiBar = this._hsAiRun
      ? `<div class="ha-check good"><span>${shEsc(this._t('hs_ai_running', { done: this._hsAiRun.done, total: this._hsAiRun.total, found: this._hsAiRun.found, name: this._hsAiRun.name }))}</span><span class="grow"></span>${this._button('hs_ai_cancel', 'mdi:close', this._t('cancel'), { quiet: true })}</div>`
      : '';

    var widths = {};
    Object.entries(activeCfg.w || {}).forEach(([c, val]) => {
      if (val > 0) widths[c] = edit && tgt === 'print' ? Math.round(val * SH_INV_MM) : val;
    });

    var ths = shownCols
      .map((col) => {
        var w = widths[col] ? `width:${widths[col]}px;max-width:${widths[col]}px;min-width:${widths[col]}px;` : '';
        var customName = activeCfg.n?.[col];
        var icon = SH_INV_HEAD_ICONS[col];
        var baseHead = col === 'kids' ? '<ha-icon icon="mdi:file-tree"></ha-icon>' : customName ? shEsc(customName) : icon ? `<ha-icon icon="${icon}"></ha-icon>` : shEsc(this._invColTitle(col));
        var arrow = !edit && this._hsInvSortCol === col ? (this._hsInvSortDir > 0 ? ' ▲' : ' ▼') : '';
        var tip = customName || this._invColTitle(col);
        if (col === 'kids') {
          return `<th data-col="kids" style="${w}" data-action="hs_inv_expand" title="${shEsc(this._t('hs_inv_expand'))}">${baseHead}</th>`;
        }
        if (edit) {
          var dim = activeCfg.off.has(col) ? ' dim' : '';
          var checked = !activeCfg.off.has(col) ? ' checked' : '';
          return `<th class="editing${dim}" data-col="${col}" draggable="true" style="${w}" title="${shEsc(tip)}">
            <span class="cfgl">${baseHead}</span>
            <div class="cfgbox">
              <div class="cfgc">
                <input type="checkbox" data-inv-col-vis="${col}"${checked}>
                <button type="button" data-action="hs_inv_col_move" data-col="${col}" data-dir="-1">◀</button>
                <button type="button" data-action="hs_inv_col_move" data-col="${col}" data-dir="1">▶</button>
              </div>
              <input type="text" data-inv-col-name="${col}" value="${shEsc(customName || '')}" placeholder="${shEsc(this._invColTitle(col))}">
            </div>
            <span class="grip" data-inv-grip="${col}" title="↔"></span>
          </th>`;
        }
        return `<th data-col="${col}" data-action="hs_inv_sort" style="${w}" title="${shEsc(tip)}">${baseHead}${arrow}</th>`;
      })
      .join('');

    var trs = rows
      .map(({ dev, depth, kids }, idx) => {
        var dimCols = edit ? activeCfg.off : new Set();
        var tds = shownCols
          .map((col) => {
            var w = widths[col] ? `width:${widths[col]}px;max-width:${widths[col]}px;min-width:${widths[col]}px;` : '';
            var cls = [dimCols.has(col) ? 'dim' : '', blur && SH_INV_BLUR.has(col) ? 'blur' : ''].filter(Boolean).join(' ');
            var cellHtml = this._invCell(dev, col, idx + 1, depth, kidCounts.get(dev.id) || kids, thumbs, comments);
            return `<td data-col="${col}"${cls ? ` class="${cls}"` : ''}${w ? ` style="${w}"` : ''}>${cellHtml}</td>`;
          })
          .join('');
        return `<tr>${tds}</tr>`;
      })
      .join('');

    var empty = rows.length ? '' : `<div class="empty">${shEsc(this._t('no_match'))}</div>`;
    return `${toolbar}${editBar}${netAsk}${aiBar}
      <div class="hsinvwrap${edit ? ` editing ${tgt}` : ''}${dense ? ' wide' : ''}" data-scroll="inventory">
        <table class="hsinv"><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>
      </div>${empty}`;
  },

  _invCell(dev, col, num, depth, kidCount, thumbs, comments) {
    var docs = this._invDocs();
    var pickAttr = !dev.is_channel && !String(dev.id).includes('~') ? `data-action="hs_pick" data-id="${shEsc(dev.id)}"` : dev.entity_id ? `data-more="${shEsc(dev.entity_id)}"` : '';
    switch (col) {
      case 'num':
        return String(num);
      case 'status':
        return `<span class="hsled ${dev.online ? 'on' : 'off'}" title="${shEsc(this._t(dev.online ? 'hs_inv_online' : 'hs_inv_offline'))}"></span>`;
      case 'internet': {
        var st = this._invSw(dev.internet_switch);
        if (!st) return '–';
        var on = st === 'on';
        var off = st === 'off';
        var tone = on ? 'good' : off ? 'bad' : 'muted';
        var icon = on ? 'mdi:check-circle-outline' : off ? 'mdi:cancel' : 'mdi:help-circle-outline';
        return `<button class="hsinvbtn ${tone}" data-action="hs_inv_inet" data-id="${shEsc(dev.id)}" title="${shEsc(this._t(on ? 'hs_inv_allowed' : 'hs_inv_blocked'))}"><ha-icon icon="${icon}"></ha-icon></button>`;
      }
      case 'kids': {
        if (!kidCount) return '';
        var expAll = this._invPref('expand', '0') === '1';
        var open = expAll || this._hsInvExp?.has(dev.id);
        return `<button class="hsinvbtn" data-action="hs_inv_kids" data-id="${shEsc(dev.id)}">${open ? '▾' : '▸'}${kidCount}</button>`;
      }
      case 'name': {
        var indent = depth ? '<span class="hskid">└</span>' : '';
        return `${indent}<button class="hsdep" ${pickAttr}>${shEsc(dev.name || dev.id)}</button>`;
      }
      case 'model':
        return shEsc(dev.model || '–');
      case 'area':
        return shEsc(dev.area_name || '–');
      case 'distance':
        return dev.ble?.distance != null ? `${dev.ble.distance.toFixed(1)} m` : '–';
      case 'home':
        return dev.ble?.home == null ? '–' : `<ha-icon class="${dev.ble.home ? 'good' : 'bad'}" icon="${dev.ble.home ? 'mdi:check-circle-outline' : 'mdi:close-circle-outline'}"></ha-icon>`;
      case 'ip': {
        if (!dev.ip && String(dev.id).includes('~')) return '–';
        var link = dev.ip
          ? `<a href="${shEsc(/^https?:\/\//i.test(dev.ip) ? dev.ip : `http://${dev.ip.includes(':') ? `[${dev.ip}]` : dev.ip}`)}" target="_blank" rel="noopener"${dev.ip_stale ? ' class="stale"' : ''}>${shEsc(dev.ip.replace(/^https?:\/\//i, '').replace(/\/$/, ''))}</a>`
          : '–';
        var sug = !dev.ip && dev.ip_suggest?.length;
        var editBtn = !String(dev.id).includes('~') && (!dev.ip || dev.ip_stale || dev.ip_manual)
          ? `<button class="hsinvbtn hv${sug ? ' warn' : ''}" data-action="hs_inv_ip" data-id="${shEsc(dev.id)}" title="${shEsc(this._t(sug ? 'hs_ip_suggest_tip' : 'hs_ip_edit'))}"><ha-icon icon="${sug ? 'mdi:lightbulb-outline' : 'mdi:pencil-outline'}"></ha-icon></button>`
          : '';
        return `${link}${editBtn}`;
      }
      case 'mac':
        return dev.mac ? `<button class="hsinvbtn mono" data-action="hs_inv_copy" data-copy="${shEsc(dev.mac)}" title="${shEsc(this._t('hs_copy'))}">${shEsc(dev.mac)}</button>` : '–';
      case 'bleaddr':
        return dev.ble?.address ? `<button class="hsinvbtn mono" data-action="hs_inv_copy" data-copy="${shEsc(String(dev.ble.address).toUpperCase())}">${shEsc(String(dev.ble.address).toUpperCase())}</button>` : '–';
      case 'scanner':
        return shEsc(dev.ble?.scanner ? String(dev.ble.scanner).split(' (')[0] : '–');
      case 'scannerip':
        return dev.ble?.scanner_ip ? `<a href="http://${shEsc(dev.ble.scanner_ip)}" target="_blank" rel="noopener">${shEsc(dev.ble.scanner_ip)}</a>` : '–';
      case 'maker':
        return shEsc(dev.manufacturer || '–');
      case 'integration':
        return shEsc(dev.integration ? this._integrationName(dev.integration) : '–');
      case 'fw':
        return shEsc(dev.sw_version ? String(dev.sw_version).split(' ')[0] : '–');
      case 'signal': {
        if (dev.signal?.value == null) return '–';
        var sig = dev.signal;
        var toneS = sig.weak ? 'bad' : 'good';
        return `<span class="hstxt ${toneS}">${shEsc(String(sig.value))}${sig.kind === 'rssi' ? ' dBm' : ' LQI'}</span>`;
      }
      case 'temp': {
        if (dev.temp == null) return '–';
        var toneT = dev.temp <= 55 ? 'good' : dev.temp <= 65 ? 'warn' : 'bad';
        return `<span class="hstxt ${toneT}">${shEsc(this._invTempText(dev.temp))}</span>`;
      }
      case 'ble': {
        var bst = this._invSw(dev.ble_switch);
        if (!bst) return '–';
        var bon = bst === 'on';
        return `<button class="hsinvbtn ${bon ? 'info' : 'muted'}" data-action="hs_inv_ble" data-id="${shEsc(dev.id)}"><ha-icon icon="mdi:bluetooth"></ha-icon></button>`;
      }
      case 'battery': {
        if (dev.battery == null) return '–';
        var b = Math.round(dev.battery);
        var toneB = b <= 20 ? 'bad' : b <= 40 ? 'warn' : 'good';
        return `<span class="hstxt ${toneB}">${b} %</span>`;
      }
      case 'added':
        return dev.added ? shEsc(new Date(dev.added).toLocaleDateString(this._hass?.language || 'en')) : '–';
      case 'seen':
        return dev.reported ? shEsc(this._ago(dev.reported)) : '–';
      case 'photos': {
        if (String(dev.id).includes('~')) return '–';
        var ps = docs.photos?.[dev.id] || [];
        var list = ps.length
          ? thumbs
            ? `<button class="hsinvbtn" data-action="hs_inv_gallery" data-id="${shEsc(dev.id)}">${ps.slice(0, 3).map((p) => `<img class="hsthumb" src="${shEsc(p.url)}" alt="">`).join('')}${ps.length > 3 ? `<small>+${ps.length - 3}</small>` : ''}</button>`
            : `<button class="hsinvbtn" data-action="hs_inv_gallery" data-id="${shEsc(dev.id)}"><ha-icon icon="mdi:image-outline"></ha-icon>${ps.length > 1 ? `<small>${ps.length}</small>` : ''}</button>`
          : '';
        return `${list}<button class="hsinvbtn hv" data-action="hs_inv_photo_add" data-id="${shEsc(dev.id)}" title="${shEsc(this._t('hs_doc_add_photo'))}"><ha-icon icon="mdi:camera-plus-outline"></ha-icon></button>`;
      }
      case 'manual': {
        if (String(dev.id).includes('~')) return '–';
        var mdocs = this._invManualDocs(dev);
        var kind = mdocs[0]?.kind || 'none';
        var mTone = kind === 'local' ? 'good' : kind === 'ai' ? 'info' : kind === 'none' ? 'muted' : '';
        var manualLink = mdocs.length === 1
          ? `<a class="hsinvbtn ${mTone}" href="${shEsc(mdocs[0].href)}" target="_blank" rel="noopener" title="${shEsc(mdocs[0].title)}"><ha-icon icon="mdi:book-open-page-variant-outline"></ha-icon></a>`
          : `<button class="hsinvbtn ${mTone}" data-action="hs_inv_docs" data-id="${shEsc(dev.id)}" title="${shEsc(this._t('hs_doc_title'))}"><ha-icon icon="mdi:book-open-page-variant-outline"></ha-icon>${mdocs.length > 1 ? `<small>${mdocs.length}</small>` : ''}</button>`;
        return `${manualLink}<button class="hsinvbtn hv" data-action="hs_inv_docs" data-id="${shEsc(dev.id)}" title="${shEsc(this._t('hs_doc_manage'))}"><ha-icon icon="mdi:pencil-outline"></ha-icon></button>`;
      }
      case 'files': {
        var names = this._invFileNames(dev);
        return names.length ? shEsc(names.join(', ')) : '–';
      }
      case 'note': {
        var note = docs.notes?.[dev.id]?.t || '';
        var txt = note && comments ? `<span class="hsnote">${shEsc(note.replace(/\s+/g, ' '))}</span>` : '';
        return `<button class="hsinvbtn" data-action="hs_inv_note" data-id="${shEsc(dev.id)}" title="${shEsc(note || this._t('hs_doc_edit_note'))}"><ha-icon icon="${note ? 'mdi:note-text-outline' : 'mdi:pencil-outline'}"></ha-icon>${txt}</button>`;
      }
      default:
        return '–';
    }
  },

  _invExportCsv(d) {
    if (typeof document === 'undefined') return;
    var allRows = this._invRows(d);
    var presentIds = new Set(allRows.map((r) => r.id));
    var vcfg = this._invCfg('view');
    var cols = vcfg.order.filter((c) => !vcfg.off.has(c) && (!SH_INV_OPTIONAL.has(c) || allRows.some((r) => this._invHas(r, c, presentIds))));
    var { rows } = this._invSorted(allRows, true);
    var byId = new Map(allRows.map((r) => [r.id, r.name]));
    var withParent = rows.some(({ dev }) => dev.parent && byId.has(dev.parent));
    var sep = (this._hass?.language || 'en').startsWith('de') ? ';' : ',';
    var q = (v) => {
      var s = String(v ?? '');
      return /[";,\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
    };
    var docs = this._invDocs();
    var head = cols.map((c) => q(vcfg.n?.[c] || this._invColTitle(c)));
    if (withParent) head.push(q(this._t('hs_inv_parent')));
    var lines = [head.join(sep)];
    rows.forEach(({ dev }, idx) => {
      var cells = {
        num: idx + 1,
        status: this._t(dev.online ? 'hs_inv_online' : 'hs_inv_offline'),
        internet: (() => {
          var s = this._invSw(dev.internet_switch);
          return s === 'on' ? this._t('hs_inv_allowed') : s === 'off' ? this._t('hs_inv_blocked') : '';
        })(),
        name: dev.name || '',
        model: dev.model || '',
        area: dev.area_name || '',
        distance: dev.ble?.distance ?? '',
        home: dev.ble?.home == null ? '' : dev.ble.home ? 'yes' : 'no',
        ip: dev.ip || '',
        mac: dev.mac || '',
        bleaddr: dev.ble?.address || '',
        scanner: dev.ble?.scanner || '',
        scannerip: dev.ble?.scanner_ip || '',
        maker: dev.manufacturer || '',
        integration: dev.integration || '',
        fw: (dev.sw_version || '').split(' ')[0],
        signal: dev.signal?.value ?? '',
        temp: dev.temp != null ? this._invTempText(dev.temp) : '',
        ble: this._invSw(dev.ble_switch) || '',
        battery: dev.battery != null ? `${Math.round(dev.battery)} %` : '',
        added: dev.added ? new Date(dev.added).toLocaleDateString(this._hass?.language || 'en') : '',
        seen: dev.reported || '',
        photos: (docs.photos?.[dev.id] || []).length || '',
        manual: docs.manuals?.[dev.id]?.link || '',
        files: this._invFileNames(dev).join('; '),
        note: docs.notes?.[dev.id]?.t || '',
      };
      var row = cols.map((c) => q(cells[c]));
      if (withParent) row.push(q(dev.parent ? byId.get(dev.parent) || '' : ''));
      lines.push(row.join(sep));
    });
    shDownloadCsv(`system-hub-devices-${new Date().toISOString().slice(0, 10)}.csv`, lines.join('\r\n'), this.shadowRoot);
  },

  _invPrint(d) {
    var allRows = this._invRows(d);
    var presentIds = new Set(allRows.map((r) => r.id));
    var pcfg = this._invCfg('print');
    var cols = pcfg.order
      .filter((c) => !pcfg.off.has(c) && (!SH_INV_OPTIONAL.has(c) || allRows.some((r) => this._invHas(r, c, presentIds))))
      .map((c) => ({
        key: c,
        label: pcfg.n?.[c] || this._invColTitle(c),
        widthMm: pcfg.w?.[c] || null,
        html: c === 'photos',
      }));
    var { rows } = this._invSorted(allRows);
    var docs = this._invDocs();
    var ori = this._invPref('ori', 'portrait');
    var pcolor = this._invPref('pcolor', '1') !== '0';
    var blur = this._invPref('blur', '0') === '1';
    var origin = typeof location !== 'undefined' ? location.origin : '';
    var G = '#2e7d32';
    var O = '#e65100';
    var R = '#c62828';
    var printable = rows.map(({ dev, depth }, idx) => {
      var photosHtml = (docs.photos?.[dev.id] || [])
        .slice(0, 8)
        .map((p) => `<img src="${shEsc(String(p.url || '').startsWith('http') ? p.url : origin + p.url)}">`)
        .join('');
      return {
        num: idx + 1,
        status: this._t(dev.online ? 'hs_inv_online' : 'hs_inv_offline'),
        internet: this._invSw(dev.internet_switch) || '–',
        name: `${depth ? '└ ' : ''}${dev.name || ''}`,
        model: dev.model || '–',
        area: dev.area_name || '–',
        distance: dev.ble?.distance != null ? `${dev.ble.distance.toFixed(1)} m` : '–',
        home: dev.ble?.home == null ? '–' : dev.ble.home ? '✔' : '✘',
        ip: dev.ip || '–',
        mac: dev.mac || '–',
        bleaddr: dev.ble?.address || '–',
        scanner: dev.ble?.scanner || '–',
        scannerip: dev.ble?.scanner_ip || '–',
        maker: dev.manufacturer || '–',
        integration: dev.integration ? this._integrationName(dev.integration) : '–',
        fw: (dev.sw_version || '–').split(' ')[0],
        signal: dev.signal?.value != null ? `${dev.signal.value}${dev.signal.kind === 'rssi' ? ' dBm' : ' LQI'}` : '–',
        temp: dev.temp != null ? this._invTempText(dev.temp) : '–',
        ble: this._invSw(dev.ble_switch) || '–',
        battery: dev.battery != null ? `${Math.round(dev.battery)} %` : '–',
        added: dev.added ? new Date(dev.added).toLocaleDateString(this._hass?.language || 'en') : '–',
        seen: dev.reported ? this._ago(dev.reported) : '–',
        photos: photosHtml || '–',
        files: this._invFileNames(dev).join('\n') || '–',
        note: docs.notes?.[dev.id]?.t || '',
        _tint: {
          battery: dev.battery == null ? null : dev.battery <= 20 ? R : dev.battery <= 40 ? O : G,
          signal: dev.signal?.value == null ? null : dev.signal.weak ? R : G,
          temp: dev.temp == null ? null : dev.temp <= 55 ? G : dev.temp <= 65 ? O : R,
        },
      };
    });
    shPrintTable({
      title: `System Hub · ${this._t('hs_view_inventory')}`,
      subtitle: `${new Date().toLocaleString(this._hass?.language || 'en')} · ${printable.length}`,
      columns: cols,
      rows: printable,
      color: pcolor,
      orientation: ori,
      blurCols: SH_INV_BLUR,
      blur,
    });
  },

  _invSyncDocs(res) {
    if (!res) return;
    if (res.floors) {
      if (this._in?.hs) this._in.hs.data = res;
    } else if (this._in?.hs?.data) {
      this._in.hs.data.docs = res;
    }
    this._hsFreeze = true;
  },

  async _invPickAndUpload(deviceId, accept, endpoint, msgTarget, transform) {
    if (typeof document === 'undefined' || !this._hass?.fetchWithAuth) return;
    var input = document.createElement('input');
    input.type = 'file';
    if (accept) input.accept = accept;
    input.multiple = true;
    input.style.display = 'none';
    document.body.appendChild(input);
    var files = await new Promise((resolve) => {
      input.onchange = () => {
        var list = [...(input.files || [])];
        input.remove();
        resolve(list);
      };
      input.click();
    });
    if (!files.length) return;
    try {
      for (var file of files) {
        var payload = transform ? await transform(file) : file;
        var fd = new FormData();
        fd.append('file', payload, file.name || 'file');
        var resp = await this._hass.fetchWithAuth(`/api/system_hub/${endpoint}/${encodeURIComponent(deviceId)}`, { method: 'POST', body: fd });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      }
      this._hsFreeze = true;
      this._hsLoad(true);
    } catch (err) {
      this._messages[msgTarget] = { text: this._t('failed', { error: shErr(err) }), tone: 'bad' };
      this._render();
    }
  },

  async _invPickPhotos(deviceId) {
    var resize = (file) =>
      new Promise((resolve) => {
        var url = URL.createObjectURL(file);
        var img = new Image();
        img.onload = () => {
          try {
            var sc = Math.min(1, 1600 / Math.max(img.width, img.height));
            var cv = document.createElement('canvas');
            cv.width = Math.round(img.width * sc);
            cv.height = Math.round(img.height * sc);
            cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
            URL.revokeObjectURL(url);
            cv.toBlob((blob) => resolve(blob || file), 'image/jpeg', 0.85);
          } catch {
            resolve(file);
          }
        };
        img.onerror = () => {
          URL.revokeObjectURL(url);
          resolve(file);
        };
        img.src = url;
      });
    return this._invPickAndUpload(deviceId, 'image/*', 'house_photo', 'hs', resize);
  },

  async _invUploadDocs(deviceId) {
    return this._invPickAndUpload(deviceId, '', 'house_doc', 'hs_doc', null);
  },

  async _invRunAi(ids, overwrite = false, hint = undefined) {
    var docs = this._invDocs();
    if (!docs.ai) {
      this._messages.hs = { text: this._t('hs_ai_none'), tone: 'warn' };
      return this._render();
    }
    var scan = Date.now().toString(36);
    var rowsById = new Map(this._invRows(this._in.hs.data).map((r) => [r.id, r]));
    var aiEntity = this._draft.hs_ai_entity || docs.ai_task || undefined;
    this._hsAiRun = { done: 0, total: ids.length, found: 0, name: '', cancelled: false };
    this._render();
    var tot = { found: 0, missing: 0, copied: 0, images: 0, quota: false, error: null, local: '' };
    for (var i = 0; i < ids.length && !this._hsAiRun.cancelled && !tot.quota; i++) {
      this._hsAiRun.done = i + 1;
      this._hsAiRun.name = rowsById.get(ids[i])?.name || ids[i];
      this._render();
      try {
        var res = await this._hass.callWS({
          type: 'system_hub/house_find_manuals',
          device_ids: [ids[i]],
          overwrite,
          scan,
          ...(hint !== undefined ? { hint } : {}),
          ...(aiEntity ? { ai_task_entity: aiEntity } : {}),
        });
        this._invSyncDocs(res);
        var st = res.stats || {};
        tot.found += st.found || 0;
        tot.missing += st.missing || 0;
        tot.copied += st.copied || 0;
        tot.images += st.images || 0;
        tot.quota = tot.quota || Boolean(st.quota);
        tot.error = tot.error || st.error;
        tot.local = st.local || tot.local;
        this._hsAiRun.found = tot.found;
      } catch (err) {
        tot.error = shErr(err);
        break;
      }
    }
    var cancelled = this._hsAiRun?.cancelled;
    this._hsAiRun = null;
    var msgKey = tot.quota ? 'hs_ai_quota' : cancelled ? 'hs_ai_cancelled' : tot.found ? 'hs_ai_done' : 'hs_ai_empty';
    var msgTone = tot.quota || (tot.error && !tot.found) ? 'bad' : tot.found ? 'good' : 'warn';
    this._messages[ids.length === 1 ? 'hs_doc' : 'hs'] = {
      text: tot.error && !tot.found && !tot.quota ? this._t('failed', { error: tot.error }) : this._t(msgKey, { found: tot.found, missing: tot.missing, images: tot.images }),
      tone: msgTone,
    };
    this._render();
  },

  _invMount(main) {
    var wrap = main.querySelector('.hsinvwrap');
    if (!wrap) return;
    if (!wrap._hsBound) {
      wrap._hsBound = true;
      wrap.addEventListener('mouseover', (ev) => {
        var td = ev.target.closest?.('td[data-col]');
        if (!td) return;
        var text = td.textContent.trim();
        if (text && td.scrollWidth > td.clientWidth + 1) td.title = text;
        else if (td.dataset.col !== 'note' && td.dataset.col !== 'photos' && td.dataset.col !== 'manual') td.removeAttribute('title');
      });
      wrap.addEventListener('contextmenu', (ev) => {
        var th = ev.target.closest?.('th[data-col]');
        if (!th || this._hsInvEdit || th.dataset.col === 'num' || th.dataset.col === 'kids') return;
        ev.preventDefault();
        this._hsInvEdit = true;
        this._render();
      });
      wrap.addEventListener('change', (ev) => {
        var vis = ev.target.dataset?.invColVis;
        if (vis) {
          var tgt = this._hsInvTgt || this._invPref('tgt', 'view');
          var cfg = this._invCfg(tgt);
          if (ev.target.checked) cfg.off.delete(vis);
          else cfg.off.add(vis);
          this._invSaveCfg(tgt, cfg);
          return this._render();
        }
        var nm = ev.target.dataset?.invColName;
        if (nm) {
          var tgt2 = this._hsInvTgt || this._invPref('tgt', 'view');
          var cfg2 = this._invCfg(tgt2);
          var val = ev.target.value.trim();
          if (val) cfg2.n[nm] = val;
          else delete cfg2.n[nm];
          this._invSaveCfg(tgt2, cfg2);
          this._render();
        }
      });
      wrap.addEventListener('dragstart', (ev) => {
        var th = ev.target.closest?.('th.editing[data-col]');
        if (!th || ev.target.closest?.('input,button')) return ev.preventDefault();
        this._hsDragCol = th.dataset.col;
      });
      wrap.addEventListener('dragover', (ev) => {
        if (!this._hsDragCol) return;
        var th = ev.target.closest?.('th.editing[data-col]');
        if (th) ev.preventDefault();
      });
      wrap.addEventListener('drop', (ev) => {
        var from = this._hsDragCol;
        this._hsDragCol = null;
        var th = ev.target.closest?.('th.editing[data-col]');
        if (!from || !th || from === th.dataset.col) return;
        ev.preventDefault();
        var tgt = this._hsInvTgt || this._invPref('tgt', 'view');
        var cfg = this._invCfg(tgt);
        var i = cfg.order.indexOf(from);
        var j = cfg.order.indexOf(th.dataset.col);
        if (i < 0 || j < 0) return;
        cfg.order.splice(i, 1);
        cfg.order.splice(cfg.order.indexOf(th.dataset.col) + (i < j ? 1 : 0), 0, from);
        this._invSaveCfg(tgt, cfg);
        this._render();
      });
      wrap.addEventListener('dblclick', (ev) => {
        var grip = ev.target.dataset?.invGrip;
        if (!grip) return;
        var tgt = this._hsInvTgt || this._invPref('tgt', 'view');
        var cfg = this._invCfg(tgt);
        delete cfg.w[grip];
        this._invSaveCfg(tgt, cfg);
        this._render();
      });
      wrap.addEventListener('mousedown', (ev) => {
        var col = ev.target.dataset?.invGrip;
        if (!col) return;
        ev.preventDefault();
        ev.stopPropagation();
        var th = ev.target.closest('th');
        var tgt = this._hsInvTgt || this._invPref('tgt', 'view');
        var x0 = ev.clientX;
        var w0 = th.getBoundingClientRect().width;
        var cur = w0;
        var mv = (e) => {
          cur = Math.max(24, w0 + e.clientX - x0);
          wrap.querySelectorAll(`[data-col="${col}"]`).forEach((cell) => {
            cell.style.width = cell.style.maxWidth = cell.style.minWidth = `${cur}px`;
          });
        };
        var up = () => {
          document.removeEventListener('mousemove', mv);
          document.removeEventListener('mouseup', up);
          var cfg = this._invCfg(tgt);
          cfg.w[col] = tgt === 'print' ? Math.round(cur / SH_INV_MM) : Math.round(cur);
          this._invSaveCfg(tgt, cfg);
        };
        document.addEventListener('mousemove', mv);
        document.addEventListener('mouseup', up);
      });
    }
  },

  _invSubDialog() {
    var modal = this._hsSubModal;
    if (!modal) return '';
    var d = this._in?.hs?.data;
    if (!d) return '';
    var dev = this._invRows(d).find((r) => r.id === modal.id);
    if (!dev) return '';
    var docs = this._invDocs();
    var close = `<button class="hsx" data-action="hs_sub_close" aria-label="${shEsc(this._t('hs_close'))}"><ha-icon icon="mdi:close"></ha-icon></button>`;
    var wrap = (title, body, foot = '') =>
      `<div class="ha-backdrop" data-action="hs_sub_close"></div><div class="hsdlg" role="dialog" aria-modal="true"><div class="hsdhead"><div class="who grow"><div class="n">${shEsc(title)}</div><div class="s">${shEsc(dev.name)}</div></div>${close}</div><div class="hsdbody" data-scroll="${shEsc(`${modal.kind}:${dev.id}`)}">${body}</div>${foot ? `<div class="actions hsdfoot">${foot}</div>` : ''}</div>`;

    if (modal.kind === 'note') {
      var curNote = docs.notes?.[dev.id]?.t || '';
      if (this._draft.hs_note_text === undefined) this._draft.hs_note_text = curNote;
      var body = `<textarea class="hsnotearea" rows="7" data-draft="hs_note_text" placeholder="${shEsc(this._t('hs_doc_note_hint'))}">${shEsc(this._draft.hs_note_text)}</textarea>`;
      var foot = `${curNote ? this._button('hs_doc_note_del', 'mdi:delete-outline', this._t('orph_remove'), { danger: true }) : ''}<span class="grow"></span>${this._button('hs_sub_close', 'mdi:close', this._t('cancel'), { quiet: true })}${this._button('hs_doc_note_save', 'mdi:content-save-outline', this._t('save'), { primary: true })}`;
      return wrap(this._t('hs_col_note'), body, foot);
    }

    if (modal.kind === 'ip') {
      if (this._draft.hs_ip_val === undefined) this._draft.hs_ip_val = dev.ip_manual || dev.ip_stale ? dev.ip || '' : '';
      var sugs = (dev.ip_suggest || [])
        .map((s) => `<button class="item link hsiprow" data-action="hs_doc_ip_pick" data-ip="${shEsc(s.ip)}" data-mac="${shEsc(s.mac || '')}"><b>${shEsc(s.ip)}</b><span class="grow">${shEsc(s.name)}</span><span class="muted">${shEsc(s.mac || '')}</span></button>`)
        .join('');
      var bodyIp = `<input class="hsput" style="max-width:100%;width:100%" data-draft="hs_ip_val" placeholder="192.168.1.20" value="${shEsc(this._draft.hs_ip_val)}">${sugs ? `<div class="hstitle">${shEsc(this._t('hs_ip_suggest'))}</div>${sugs}` : ''}`;
      var footIp = `${dev.ip_manual ? this._button('hs_doc_ip_del', 'mdi:delete-outline', this._t('orph_remove'), { danger: true }) : ''}<span class="grow"></span>${this._button('hs_sub_close', 'mdi:close', this._t('cancel'), { quiet: true })}${this._button('hs_doc_ip_save', 'mdi:content-save-outline', this._t('save'), { primary: true })}`;
      return wrap(this._t('hs_col_ip'), bodyIp, footIp);
    }

    if (modal.kind === 'gallery') {
      var ps = docs.photos?.[dev.id] || [];
      var grid = ps.length
        ? `<div class="hsgal">${ps
            .map((p) => `<div class="hsgalitem"><a href="${shEsc(p.url)}" target="_blank" rel="noopener"><img src="${shEsc(p.url)}" alt=""></a><button class="hsx" data-action="hs_doc_photo_del" data-photo="${shEsc(p.id)}" title="${shEsc(this._t('orph_remove'))}"><ha-icon icon="mdi:close"></ha-icon></button></div>`)
            .join('')}</div>`
        : `<div class="scnote">${shEsc(this._t('hs_doc_no_photos'))}</div>`;
      var footG = `${this._button('hs_inv_photo_add', 'mdi:camera-plus-outline', this._t('hs_doc_add_photo'), { primary: true, data: { id: dev.id } })}<span class="grow"></span>${this._button('hs_sub_close', 'mdi:close', this._t('hs_close'), { quiet: true })}`;
      return wrap(this._t('hs_col_photos'), grid, footG);
    }

    if (modal.kind === 'docs') {
      var m = docs.manuals?.[dev.id] || {};
      if (this._draft.hs_ai_hint === undefined) this._draft.hs_ai_hint = m.hint || '';
      var mlist = this._invManualDocs(dev);
      var rowsHtml = mlist.length
        ? mlist
            .map((item) => {
              var delBtn = item.id
                ? `<button class="hsx" data-action="hs_doc_file_del" data-doc="${shEsc(item.id)}" title="${shEsc(this._t('orph_remove'))}"><ha-icon icon="mdi:delete-outline"></ha-icon></button>`
                : item.linkId
                  ? `<button class="hsx" data-action="hs_doc_link_del" data-link="${shEsc(item.linkId)}" title="${shEsc(this._t('orph_remove'))}"><ha-icon icon="mdi:delete-outline"></ha-icon></button>`
                  : '';
              return `<div class="item"><ha-icon icon="${item.kind === 'link' ? 'mdi:web' : 'mdi:file-document-outline'}"></ha-icon><a class="who" href="${shEsc(item.href)}" target="_blank" rel="noopener">${shEsc(item.title)}</a>${delBtn}</div>`;
            })
            .join('')
        : `<div class="scnote">${shEsc(this._t('hs_doc_none'))}</div>`;
      var aiPick = docs.ai_entities?.length
        ? `<select class="hsput" data-draft="hs_ai_entity">${docs.ai_entities.map((e) => `<option value="${shEsc(e.entity_id)}"${(this._draft.hs_ai_entity || docs.ai_task) === e.entity_id ? ' selected' : ''}>${shEsc(e.name)}</option>`).join('')}</select>`
        : '';
      var actions = `<div class="actions hsbar">
        ${docs.ai ? this._button('hs_doc_ai_one', 'mdi:creation', this._t('hs_ai_find'), { data: { id: dev.id } }) : ''}
        ${this._button('hs_doc_upload', 'mdi:upload', this._t('hs_doc_upload'), { primary: true, data: { id: dev.id } })}
        ${m.link && !m.file ? this._button('hs_doc_fetch', 'mdi:download-outline', this._t('hs_doc_archive'), { data: { id: dev.id } }) : ''}
        ${m.link || m.file ? this._button('hs_doc_manual_del', 'mdi:delete-outline', this._t('orph_remove'), { danger: true, data: { id: dev.id } }) : ''}
        ${aiPick}
      </div>`;
      var hintBox = docs.ai ? `<div class="hstitle">${shEsc(this._t('hs_ai_hint'))}</div><input class="hsput" style="max-width:100%;width:100%" data-draft="hs_ai_hint" placeholder="${shEsc(this._t('hs_ai_hint_ph'))}" value="${shEsc(this._draft.hs_ai_hint)}">` : '';
      var linkForm = `<div class="hstitle">${shEsc(this._t('hs_doc_add_link'))}</div><div class="actions hsbar">
        <input class="hsput" style="flex:2;max-width:none" type="url" data-draft="hs_link_url" placeholder="https://…" value="${shEsc(this._draft.hs_link_url || '')}">
        <input class="hsput" style="flex:1" data-draft="hs_link_title" placeholder="${shEsc(this._t('hs_doc_link_title'))}" value="${shEsc(this._draft.hs_link_title || '')}">
        ${this._button('hs_doc_link_add', 'mdi:link-plus', this._t('hs_doc_add'), { data: { id: dev.id } })}
      </div>`;
      var warn = `<div class="ha-check bad" style="margin-top:10px"><ha-icon icon="mdi:alert-outline"></ha-icon><span>${shEsc(this._t('hs_doc_sec_warn'))}</span></div>`;
      return wrap(this._t('hs_doc_title'), `${this._message('hs_doc')}${rowsHtml}${hintBox}${actions}${linkForm}${warn}`, this._button('hs_sub_close', 'mdi:close', this._t('hs_close'), { quiet: true }));
    }
    return '';
  },

  async _invClick(button, action) {
    var data = button.dataset;
    var d = this._in?.hs?.data;
    if (action === 'hs_inv_refresh') return this._hsLoad(true);
    if (action === 'hs_inv_pause') {
      this._paused = !this._paused;
      if (!this._paused) this._load();
      return this._render();
    }
    if (action === 'hs_inv_csv') return d && this._invExportCsv(d);
    if (action === 'hs_inv_print') return d && this._invPrint(d);
    if (action === 'hs_inv_pcolor') {
      this._invSetPref('pcolor', this._invPref('pcolor', '1') === '0' ? '1' : '0');
      return this._render();
    }
    if (action === 'hs_inv_ori') {
      this._invSetPref('ori', this._invPref('ori', 'portrait') === 'portrait' ? 'landscape' : 'portrait');
      return this._render();
    }
    if (action === 'hs_inv_blur') {
      this._invSetPref('blur', this._invPref('blur', '0') === '1' ? '0' : '1');
      return this._render();
    }
    if (action === 'hs_inv_thumbs') {
      this._invSetPref('thumbs', this._invPref('thumbs', '1') === '0' ? '1' : '0');
      return this._render();
    }
    if (action === 'hs_inv_comments') {
      this._invSetPref('comments', this._invPref('comments', '1') === '0' ? '1' : '0');
      return this._render();
    }
    if (action === 'hs_inv_dense') {
      this._invSetPref('dense', this._invPref('dense', '0') === '1' ? '0' : '1');
      return this._render();
    }
    if (action === 'hs_inv_expand') {
      this._invSetPref('expand', this._invPref('expand', '0') === '1' ? '0' : '1');
      this._hsInvExp?.clear();
      return this._render();
    }
    if (action === 'hs_inv_kidfilter') {
      this._invSetPref('kidfilter', this._invPref('kidfilter', '0') === '1' ? '0' : '1');
      return this._render();
    }
    if (action === 'hs_inv_kids') {
      this._hsInvExp ||= new Set();
      if (!this._hsInvExp.delete(data.id)) this._hsInvExp.add(data.id);
      return this._render();
    }
    if (action === 'hs_inv_edit') {
      this._hsInvEdit = !this._hsInvEdit;
      this._hsInvImport = false;
      return this._render();
    }
    if (action === 'hs_inv_tgt') {
      this._hsInvTgt = data.tgt;
      this._invSetPref('tgt', data.tgt);
      return this._render();
    }
    if (action === 'hs_inv_col_move') {
      var tgt = this._hsInvTgt || this._invPref('tgt', 'view');
      var cfg = this._invCfg(tgt);
      var i = cfg.order.indexOf(data.col);
      var j = i + Number(data.dir || 0);
      if (i >= 0 && j >= 0 && j < cfg.order.length) {
        [cfg.order[i], cfg.order[j]] = [cfg.order[j], cfg.order[i]];
        this._invSaveCfg(tgt, cfg);
      }
      return this._render();
    }
    if (action === 'hs_inv_auto') {
      var tbl = this.shadowRoot?.querySelector('table.hsinv');
      if (!tbl) return;
      var tgtA = this._hsInvTgt || this._invPref('tgt', 'view');
      var cfgA = this._invCfg(tgtA);
      var widths = {};
      tbl.querySelectorAll('th[data-col], td[data-col]').forEach((cell) => {
        var c = cell.dataset.col;
        if (!c || c === 'kids') return;
        var w = Math.ceil(cell.scrollWidth) + 6;
        if (!(widths[c] >= w)) widths[c] = w;
      });
      Object.entries(widths).forEach(([c, w]) => {
        cfgA.w[c] = tgtA === 'print' ? Math.max(8, Math.round(w / SH_INV_MM)) : Math.max(36, w);
      });
      this._invSaveCfg(tgtA, cfgA);
      return this._render();
    }
    if (action === 'hs_inv_copy_layout') {
      var ser = (c) => ({ order: c.order, off: [...c.off], w: c.w, n: c.n || {} });
      var json = JSON.stringify({ view: ser(this._invCfg('view')), print: ser(this._invCfg('print')) });
      try {
        await shCopyText(json, this.shadowRoot);
        this._toast(this._t('hs_inv_layout_copied'));
      } catch (err) {
        this._messages.hs = { text: this._t('failed', { error: shErr(err) }), tone: 'bad' };
        this._render();
      }
      return;
    }
    if (action === 'hs_inv_import_open' || action === 'hs_inv_import_cancel') {
      this._hsInvImport = action === 'hs_inv_import_open';
      return this._render();
    }
    var tryHs = async (fn) => {
      try {
        await fn();
      } catch (err) {
        this._messages.hs = { text: this._t('failed', { error: shErr(err) }), tone: 'bad' };
      }
    };
    if (action === 'hs_inv_import_apply') {
      await tryHs(() => {
        var parsed = JSON.parse(this._draft.hs_inv_import_json || '');
        ['view', 'print'].forEach((side) => {
          if (!parsed[side]) return;
          var cur = this._invCfg(side);
          if (Array.isArray(parsed[side].order)) cur.order = parsed[side].order;
          if (Array.isArray(parsed[side].off)) cur.off = new Set(parsed[side].off);
          if (parsed[side].w) cur.w = parsed[side].w;
          if (parsed[side].n) cur.n = parsed[side].n;
          this._invSaveCfg(side, cur);
        });
        this._hsInvImport = false;
        this._draft.hs_inv_import_json = '';
      });
      return this._render();
    }
    if (action === 'hs_inv_reset') {
      this._confirm = 'hs_inv_reset';
      return this._render();
    }
    if (action === 'hs_inv_reset_ok') {
      var tgtR = this._hsInvTgt || this._invPref('tgt', 'view');
      try {
        localStorage.removeItem(`system_hub.inv.layout.${tgtR}`);
      } catch {
        /* ignore */
      }
      this._confirm = null;
      return this._render();
    }
    if (action === 'hs_inv_sort') {
      var col = button.dataset.col;
      if (!col || col === 'num') return;
      if (this._hsInvSortCol === col) this._hsInvSortDir = -(this._hsInvSortDir || 1);
      else {
        this._hsInvSortCol = col;
        this._hsInvSortDir = 1;
      }
      this._hsFreeze = false;
      return this._render();
    }
    if (action === 'hs_inv_copy') {
      try {
        await shCopyText(data.copy || '', this.shadowRoot);
        this._toast(this._t('hs_copied'));
      } catch {
        /* ignore */
      }
      return;
    }
    if (action === 'hs_inv_inet') {
      var dev = d && this._invRows(d).find((r) => r.id === data.id);
      var st = dev && this._invSw(dev.internet_switch);
      if (st !== 'on' && st !== 'off') return;
      this._hsNetConfirm = { id: dev.id, name: dev.name, entity_id: dev.internet_switch, on: st === 'on' };
      return this._render();
    }
    if (action === 'hs_inv_net_cancel') {
      this._hsNetConfirm = null;
      return this._render();
    }
    if (action === 'hs_inv_net_ok' && this._hsNetConfirm) {
      var nc = this._hsNetConfirm;
      this._hsNetConfirm = null;
      await tryHs(() => this._hass.callService('switch', nc.on ? 'turn_off' : 'turn_on', { entity_id: nc.entity_id }));
      return this._render();
    }
    if (action === 'hs_inv_ble') {
      var devB = d && this._invRows(d).find((r) => r.id === data.id);
      var bst = devB && this._invSw(devB.ble_switch);
      if (bst !== 'on' && bst !== 'off') return;
      await tryHs(() => this._hass.callService('switch', bst === 'on' ? 'turn_off' : 'turn_on', { entity_id: devB.ble_switch }));
      return this._render();
    }
    if (action === 'hs_inv_ai') {
      if (!d) return;
      var docs = this._invDocs();
      var { rows } = this._invSorted(this._invRows(d));
      var ids = rows
        .map((r) => r.dev)
        .filter((dev) => {
          if (String(dev.id).includes('~') || dev.is_channel) return false;
          var m = docs.manuals?.[dev.id] || {};
          var noPhoto = !(docs.photos?.[dev.id] || []).length;
          return !this._invManualDocs(dev).length || noPhoto || (m.ai && m.link && !m.pdf && !m.file);
        })
        .map((dev) => dev.id);
      if (!ids.length) {
        this._messages.hs = { text: this._t('hs_ai_nothing'), tone: 'good' };
        return this._render();
      }
      return this._invRunAi(ids, false);
    }
    if (action === 'hs_ai_cancel') {
      if (this._hsAiRun) this._hsAiRun.cancelled = true;
      return this._render();
    }
    if (action === 'hs_inv_note' || action === 'hs_inv_ip' || action === 'hs_inv_gallery' || action === 'hs_inv_docs') {
      delete this._draft.hs_note_text;
      delete this._draft.hs_ip_val;
      delete this._draft.hs_ai_hint;
      delete this._messages.hs_doc;
      this._hsSubModal = { kind: action.replace('hs_inv_', ''), id: data.id };
      return this._render();
    }
    if (action === 'hs_sub_close') {
      this._hsSubModal = null;
      return this._render();
    }
    if (action === 'hs_inv_photo_add') return this._invPickPhotos(data.id);
    if (action === 'hs_doc_upload') return this._invUploadDocs(data.id);
    if (action === 'hs_doc_ai_one') return this._invRunAi([data.id], true, (this._draft.hs_ai_hint || '').trim());

    var modalId = this._hsSubModal?.id;
    var callWS = async (msg, closeModal = false) => {
      try {
        var res = await this._hass.callWS(msg);
        this._invSyncDocs(res);
        if (closeModal) this._hsSubModal = null;
      } catch (err) {
        this._messages[closeModal ? 'hs' : 'hs_doc'] = { text: this._t('failed', { error: shErr(err) }), tone: 'bad' };
      }
      return this._render();
    };
    if (action === 'hs_doc_note_save' && modalId) {
      return callWS({ type: 'system_hub/house_set_note', device_id: modalId, text: this._draft.hs_note_text || '' }, true);
    }
    if (action === 'hs_doc_note_del' && modalId) {
      return callWS({ type: 'system_hub/house_set_note', device_id: modalId, text: '' }, true);
    }
    if (action === 'hs_doc_ip_pick') {
      this._draft.hs_ip_val = data.ip || '';
      this._hsIpMac = data.mac || null;
      return this._render();
    }
    if (action === 'hs_doc_ip_save' && modalId) {
      return callWS({ type: 'system_hub/house_set_ip', device_id: modalId, ip: this._draft.hs_ip_val || '', mac: this._hsIpMac || null }, true);
    }
    if (action === 'hs_doc_ip_del' && modalId) {
      return callWS({ type: 'system_hub/house_set_ip', device_id: modalId, ip: '' }, true);
    }
    if (action === 'hs_doc_photo_del' && modalId) {
      return callWS({ type: 'system_hub/house_delete_photo', device_id: modalId, photo_id: data.photo });
    }
    if (action === 'hs_doc_file_del' && modalId) {
      return callWS({ type: 'system_hub/house_delete_doc', device_id: modalId, doc_id: data.doc });
    }
    if (action === 'hs_doc_link_del' && modalId) {
      return callWS({ type: 'system_hub/house_delete_link', device_id: modalId, link_id: data.link });
    }
    if (action === 'hs_doc_link_add' && modalId) {
      var u = (this._draft.hs_link_url || '').trim();
      if (!u) return;
      var ttl = (this._draft.hs_link_title || '').trim();
      this._draft.hs_link_url = '';
      this._draft.hs_link_title = '';
      return callWS({ type: 'system_hub/house_add_link', device_id: modalId, url: u, title: ttl });
    }
    if (action === 'hs_doc_fetch') {
      return callWS({ type: 'system_hub/house_fetch_manual', device_id: data.id });
    }
    if (action === 'hs_doc_manual_del') {
      return callWS({ type: 'system_hub/house_delete_manual', device_id: data.id });
    }
    return false;
  },
};

Object.assign(SystemHubPanel.prototype, SH_HOUSE_INV_METHODS);

// Tone of a percentage: good below 70, warn below 90, bad above
// Silent devices, network views. A Zigbee mesh as ZHA's zha/devices gives it (each device with its neighbour table):
// the nodes (coordinator, routers, end devices) and the links between them; an end device's parent is the router or
// coordinator whose table names it as a child, else its best neighbour among them; a router hangs from the coordinator
import { shNum } from "./core.js";

export function shZhaGraph(list) {
  var roles = { Coordinator: 'coordinator', Router: 'router', EndDevice: 'end' };
  var nodes = (list || []).map((d) => ({
    id: String(d.ieee),
    device_id: d.device_reg_id || null,
    name: d.user_given_name || d.name || String(d.ieee),
    role: roles[d.device_type] || 'end',
    lqi: shNum(d.lqi),
    available: d.available !== false,
    seen: d.last_seen || null,
    parent: null,
  }));
  var byId = new Map(nodes.map((n) => [n.id, n]));
  var links = new Map();
  var best = new Map();
  var offer = (child, parent, lqi, rank) => {
    var had = best.get(child.id);
    if (!had || rank > had.rank || (rank === had.rank && (lqi ?? -1) > (had.lqi ?? -1))) best.set(child.id, { parent: parent.id, lqi, rank });
  };
  for (var d of list || []) {
    var self = byId.get(String(d.ieee));
    for (var nb of d.neighbors || []) {
      var other = byId.get(String(nb.ieee));
      if (!self || !other || other === self) continue;
      var lqi = shNum(nb.lqi);
      var key = [self.id, other.id].sort().join('|');
      if (!links.has(key) || (lqi ?? -1) > (links.get(key).lqi ?? -1)) links.set(key, { a: self.id, b: other.id, lqi });
      var rel = String(nb.relationship || '');
      // The table of self names other: its child, its parent, or a neighbour only (weaker)
      if (other.role === 'end' && self.role !== 'end') offer(other, self, lqi, rel === 'Child' ? 2 : 1);
      else if (self.role === 'end' && other.role !== 'end') offer(self, other, lqi, rel === 'Parent' ? 2 : 1);
    }
  }
  var coordinator = nodes.find((n) => n.role === 'coordinator');
  for (var n of nodes) {
    if (n.role === 'router') n.parent = coordinator?.id || null;
    else if (n.role === 'end') {
      var found = best.get(n.id);
      if (found?.rank === 2) {
        n.observedPath = [byId.get(found.parent).name, n.name];
        n.observedIds = [byId.get(found.parent).device_id, n.device_id];
      }
      n.parent = found?.parent || coordinator?.id || null;
      // No neighbour table names it: hung from the coordinator by default (4.23.0, Network health)
      if (!found) n.unlinked = true;
      if (n.lqi === null && found) n.lqi = found.lqi;
    }
  }
  return { source: 'zha', nodes, links: [...links.values()] };
}

// Zigbee2MQTT's raw network map (bridge/request/networkmap): its links are read from the table of their target, so
// they become the neighbour tables ZHA gives; the Home Assistant device of a node is the MQTT device named after it
export function shZ2mGraph(value, registry) {
  var rel = { 0: 'Parent', 1: 'Child', 2: 'Sibling' };
  var ids = new Map();
  for (var dev of registry || []) {
    for (var [dom, id] of dev.identifiers || []) {
      var m = dom === 'mqtt' && /^zigbee2mqtt_(0x[0-9a-f]+)$/i.exec(String(id));
      if (m) ids.set(m[1].toLowerCase(), dev.id);
    }
  }
  var list = (value?.nodes || []).map((n) => {
    var ieee = String(n.ieeeAddr || '').toLowerCase();
    return {
      ieee,
      device_reg_id: ids.get(ieee) || null,
      name: n.friendlyName || ieee,
      device_type: n.type,
      last_seen: typeof n.lastSeen === 'number' ? new Date(n.lastSeen).toISOString() : n.lastSeen || null,
      neighbors: (value.links || [])
        .filter((l) => String(l.target?.ieeeAddr || '').toLowerCase() === ieee)
        .map((l) => ({ ieee: String(l.source?.ieeeAddr || '').toLowerCase(), lqi: l.lqi ?? l.linkquality, relationship: rel[l.relationship] || '' })),
    };
  });
  return { ...shZhaGraph(list), source: 'z2m' };
}

// Retain only observations that can be attributed to Home Assistant devices.
// A Thread neighbor table describes reception, not a parent or a forwarding path.
export function shMatterLinks(snapshot) {
  if (!Array.isArray(snapshot?.nodes) || !Array.isArray(snapshot?.connections)) return null;
  var nodes = new Map(snapshot.nodes.filter((n) => n?.id).map((n) => [n.id, n]));
  var peers = new Map();
  var wifi = new Map();
  var transports = new Map();
  for (var n of nodes.values()) {
    if (!n.ha_device_id) continue;
    var transport = { wifi: 'Wi-Fi', thread: 'Thread', ethernet: 'Ethernet' }[n.network_type];
    if (typeof transport === 'string') transports.set(n.ha_device_id, transport);
  }
  var record = (listener, sender, reading, network) => {
    var id = listener?.ha_device_id;
    if (!id || !sender || !reading || typeof reading !== 'object') return;
    var rssi = Number.isFinite(reading.rssi) && reading.rssi < 0 && reading.rssi > -128 ? reading.rssi : null;
    if (network === 'wifi' && sender.kind === 'wifi_ap') {
      wifi.set(id, { rssi, device: sender.ha_device_id || null });
      return;
    }
    var peer = sender.ha_device_id;
    if (network !== 'thread' || !peer || peer === id) return;
    if (!peers.has(id)) peers.set(id, new Map());
    var lqi = Number.isInteger(reading.lqi) && reading.lqi >= 0 && reading.lqi <= 3 ? reading.lqi : null;
    peers.get(id).set(peer, { rssi, lqi });
  };
  for (var link of snapshot.connections) {
    if (!link || link.via_route_table) continue;
    var source = nodes.get(link.source);
    var target = nodes.get(link.target);
    record(source, target, link.source_to_target, link.network);
    record(target, source, link.target_to_source, link.network);
  }
  return { peers, wifi, transports };
}

// The Matter devices by network (matter/node_diagnostics of each node): Thread (by network name), Wi-Fi, Ethernet;
// Matter gives no neighbour table, so a node hangs from its network, the devices a bridge exposes from the bridge
export function shMatterGraph(registry, diagnostics) {
  var mine = (registry || []).filter((d) => !d.disabled_by && (d.identifiers || []).some(([dom]) => dom === 'matter'));
  var ids = new Set(mine.map((d) => d.id));
  var diag = new Map(diagnostics || []);
  var hubs = new Map();
  var nodes = [];
  for (var dev of mine) {
    var bridged = ids.has(dev.via_device_id);
    var info = diag.get(dev.id) || null;
    var parent = dev.via_device_id;
    if (!bridged) {
      var kind = ['thread', 'wifi', 'ethernet'].includes(info?.network_type) ? info.network_type : 'other';
      var label = kind === 'thread' ? info.network_name || '' : '';
      parent = `net:${kind}:${label}`;
      if (!hubs.has(parent)) hubs.set(parent, { id: parent, device_id: null, name: label, hub: kind, role: 'hub', lqi: null, available: true, seen: null, parent: null });
    }
    var type = info?.node_type;
    nodes.push({
      id: dev.id,
      device_id: dev.id,
      name: dev.name_by_user || dev.name || dev.id,
      role: type === 'bridge' ? 'bridge' : type === 'routing_end_device' ? 'router' : 'end',
      lqi: null,
      available: bridged ? diag.get(dev.via_device_id)?.available !== false : info?.available !== false,
      seen: null,
      parent,
    });
  }
  return { source: 'matter', nodes: [...hubs.values(), ...nodes], links: [] };
}

// Z-Wave JS node statuses (NodeStatus), its security classes (SecurityClass, the highest one a node was included
// with), its RF regions (RFRegion) and its data rates (ProtocolDataRate), by their usual short names
export var SH_ZW_STATUS = ['unknown', 'asleep', 'awake', 'dead', 'alive'];
export var SH_ZW_SECURITY = { 2: 'S2 Access', 1: 'S2 Auth', 0: 'S2', 7: 'S0' };
export var SH_ZW_REGIONS = { 0: 'EU', 1: 'US', 2: 'ANZ', 3: 'HK', 5: 'IN', 6: 'IL', 7: 'RU', 8: 'CN', 9: 'US LR', 10: 'US LR', 11: 'EU LR', 32: 'JP', 33: 'KR' };
export var SH_ZW_RATES = { 1: '9.6 kbit/s', 2: '40 kbit/s', 3: '100 kbit/s', 4: '100 kbit/s LR' };

// Z-Wave JS UI over MQTT (without the Z-Wave integration): its discovery identifier of a node,
// `zwavejs2mqtt_0x<home id in hex>_node<node id>`, and its security classes (SecurityClass names)
export var SH_ZUI_UID = /^zwavejs2mqtt_0x([0-9a-f]+)_node(\d+)$/i;
export var SH_ZUI_SECURITY = { S2_AccessControl: 2, S2_Authenticated: 1, S2_Unauthenticated: 0, S0_Legacy: 7, None: -1 };

// A Z-Wave node's "<home id>-<node id>" from a device identifier: Z-Wave JS's, or Z-Wave JS UI's MQTT discovery one
export function shZwKey(dom, id) {
  var m = dom === 'zwave_js' && /^(\d+)-(\d+)$/.exec(String(id));
  if (m) return `${m[1]}-${m[2]}`;
  m = dom === 'mqtt' && SH_ZUI_UID.exec(String(id));
  return m ? `${Number.parseInt(m[1], 16)}-${m[2]}` : null;
}

// Z-Wave JS UI's MQTT gateways and prefixes named in the debug info of its discovered devices: the topics Home Assistant
// subscribes to (`<prefix>/_CLIENTS/<gateway>/status`, the gateway's status, and `<prefix>/driver/status`, the prefix
// alone) and every string of their discovery payloads, an object or a text (JSON, YAML: its topics quoted or escaped)
export function shZuiTopics(values) {
  var gateways = new Map();
  var prefixes = new Set();
  var ok = (p) => !!p && !/[+#'"`\\\s]/.test(p) && !p.startsWith('/') && !p.endsWith('/') && !p.includes('//');
  var topic = (t) => {
    var m = /^(.+)\/_CLIENTS\/([^/]+)\/status$/.exec(t);
    if (m && ok(m[1]) && ok(m[2])) {
      gateways.set(`${m[1]}/${m[2]}`, { prefix: m[1], client: m[2] });
      prefixes.add(m[1]);
    }
    m = /^(.+)\/(?:_CLIENTS\/[^/]+\/[^/]+|driver\/status)$/.exec(t);
    if (m && ok(m[1])) prefixes.add(m[1]);
  };
  var walk = (v, depth) => {
    if (typeof v === 'string') {
      // A text: its topics between quotes, spaces, separators or escapes (`\n`, `\"`)
      for (var tok of v.replace(/\\[nrt"'\\/]/g, ' ').split(/[\s"'`,;{}[\]()<>=|]+/)) topic(tok.replace(/^[-:]+|[:]+$/g, ''));
    } else if (v && typeof v === 'object' && depth < 8) {
      for (var x of Object.values(v)) walk(x, depth + 1);
    }
  };
  for (var v of values || []) walk(v, 0);
  return { gateways: [...gateways.values()], prefixes: [...prefixes] };
}

// Z-Wave JS UI's gateways (their getInfo and getNodes answers over MQTT) in the shape of zwave_js/network_status, and
// each node's statistics with its routes' repeaters as Home Assistant device ids, as shZwaveGraph reads them
export function shZuiNetworks(gateways, registry) {
  var ids = new Map();
  for (var d of registry || []) {
    if (d.disabled_by) continue;
    for (var [dom, id] of d.identifiers || []) {
      var k = dom === 'mqtt' && shZwKey(dom, id);
      if (k) ids.set(k, d.id);
    }
  }
  var networks = [];
  var stats = [];
  for (var g of gateways || []) {
    var home = g?.info?.homeid;
    if (home === null || home === undefined || !Array.isArray(g.nodes)) continue;
    var list = g.nodes.filter((n) => n && typeof n.id === 'number');
    var ctrl = list.find((n) => n.isControllerNode) || null;
    var dev = (n) => ids.get(`${home}-${n}`) || null;
    var route = (r) => r && { repeaters: r.repeaters?.map(dev), protocol_data_rate: r.protocolDataRate, rssi: r.rssi };
    networks.push({
      home_id: home,
      sdk_version: ctrl?.sdkVersion ?? null,
      firmware_version: ctrl?.firmwareVersion ?? null,
      rf_region: ctrl?.RFRegion,
      client: { driver_version: g.info.zwaveVersion ?? null },
      nodes: list.map((n) => ({
        node_id: n.id,
        // Its name in Z-Wave JS UI, else the controller's product (not a discovered device)
        name: n.name || (n.isControllerNode ? n.productLabel : '') || '',
        status: Math.max(0, SH_ZW_STATUS.indexOf(String(n.status ?? '').toLowerCase())),
        is_controller_node: !!n.isControllerNode,
        is_routing: !!n.isRouting,
        highest_security_class: SH_ZUI_SECURITY[n.security] ?? null,
        is_secure: typeof n.isSecure === 'boolean' ? n.isSecure : undefined,
        zwave_plus_version: n.zwavePlusVersion ?? null,
        long_range: n.protocol === 1,
      })),
    });
    for (var n of list) {
      var device = !n.isControllerNode && dev(n.id);
      var st = n.statistics;
      if (device && st) stats.push([device, { rssi: st.rssi, rtt: st.rtt, lwr: route(st.lwr), nlwr: route(st.nlwr) }]);
    }
  }
  return { networks, stats };
}

// A Z-Wave node's security: its highest class's name, 'none' when it was included without security, else null
export function shZwSecurity(z) {
  var v = z?.highest_security_class;
  if (v !== null && v !== undefined && SH_ZW_SECURITY[v]) return SH_ZW_SECURITY[v];
  return z?.is_secure === false || v === -1 ? 'none' : null;
}

// A Z-Wave controller's facts: its home id in hex, its region, its SDK and firmware, the Z-Wave JS driver
export function shZwController(net) {
  var home = shNum(net?.home_id);
  return {
    home: home === null ? null : `0x${home.toString(16).toUpperCase().padStart(8, '0')}`,
    region: SH_ZW_REGIONS[net?.rf_region] ?? null,
    sdk: net?.sdk_version || null,
    firmware: net?.firmware_version || null,
    driver: net?.client?.driver_version || null,
  };
}

// A Z-Wave network as Z-Wave JS gives it: the nodes of zwave_js/network_status (the controller, the always listening
// nodes that route, the others) and each node's last working route (zwave_js node statistics: the repeaters from the
// controller to it, as Home Assistant device ids); a node hangs from its last repeater, else from the controller, the
// hops of its routes are the mesh between repeaters; its signal is its RSSI (dBm). Several controllers, several networks
export function shZwaveGraph(networks, registry, stats) {
  var ids = new Map();
  var names = new Map();
  for (var dev of registry || []) {
    for (var [dom, id] of dev.identifiers || []) {
      // Z-Wave JS's device first, when Z-Wave JS UI's MQTT discovery also names the node
      var zk = shZwKey(dom, id);
      if (zk && !dev.disabled_by && (dom === 'zwave_js' || !ids.has(zk))) {
        ids.set(zk, dev.id);
        names.set(dev.id, dev.name_by_user || dev.name || '');
      }
    }
  }
  var info = new Map(stats || []);
  var nodes = [];
  var byDevice = new Map();
  var controllers = new Map();
  for (var net of networks || []) {
    var home = String(net?.home_id ?? '');
    for (var z of net?.nodes || []) {
      var key = `${home}-${z.node_id}`;
      var device = ids.get(key) || null;
      // Its RSSI, else its last route's (Z-Wave JS reports 125 to 127 when it has no reading)
      var st = info.get(device);
      var rssi = [st?.rssi, st?.lwr?.rssi].map(shNum).find((v) => v !== null && v < 0) ?? null;
      var rtt = shNum(st?.rtt);
      var node = {
        id: key,
        device_id: device,
        name: names.get(device) || z.name || `Node ${z.node_id}`,
        role: z.is_controller_node ? 'coordinator' : z.is_routing ? 'router' : 'end',
        lqi: null,
        rssi,
        available: z.status !== 3,
        seen: null,
        parent: null,
        home,
        // What Z-Wave JS tells of it: its node id, status, security, protocol, Z-Wave Plus version, its last working
        // route's data rate and its round trip time (ms)
        zwave: {
          node: z.node_id,
          status: SH_ZW_STATUS[z.status] || 'unknown',
          security: z.is_controller_node ? null : shZwSecurity(z),
          lr: z.node_id >= 256 || z.long_range === true,
          plus: shNum(z.zwave_plus_version),
          rate: SH_ZW_RATES[st?.lwr?.protocol_data_rate] || null,
          rtt: rtt !== null && rtt >= 0 ? Math.round(rtt) : null,
          controller: z.is_controller_node ? shZwController(net) : null,
        },
      };
      nodes.push(node);
      if (device) byDevice.set(device, node);
      if (node.role === 'coordinator') controllers.set(home, node);
    }
  }
  var links = new Map();
  var tie = (a, b) => {
    if (!a || !b || a === b) return;
    var key = [a.id, b.id].sort().join('|');
    if (!links.has(key)) links.set(key, { a: a.id, b: b.id, lqi: null });
  };
  for (var n of nodes) {
    if (n.role === 'coordinator') continue;
    var root = controllers.get(n.home) || null;
    var route = (r) => (r?.repeaters || []).map((d) => byDevice.get(d)).filter((x) => x && x !== n && x.home === n.home);
    var last = route(info.get(n.device_id)?.lwr);
    var reported = info.get(n.device_id)?.lwr?.repeaters;
    if (root && Array.isArray(reported) && last.length === reported.length && new Set([root, ...last]).size === last.length + 1) {
      var chain = [root, ...last, n];
      n.observedPath = chain.map((hop) => hop.name);
      n.observedIds = chain.map((hop) => hop.device_id);
    }
    n.parent = (last.length ? last[last.length - 1] : root)?.id || null;
    var routes = [info.get(n.device_id)?.lwr, info.get(n.device_id)?.nlwr].filter(Boolean).map(route);
    for (var r of routes) {
      var hops = [root, ...r, n];
      for (var i = 1; i < hops.length; i++) tie(hops[i - 1], hops[i]);
    }
  }
  // Routes read at different times can loop (A through B, B through A): such a node hangs from its controller
  var byId = new Map(nodes.map((x) => [x.id, x]));
  for (var x of nodes) {
    var seen = new Set([x.id]);
    for (var at = byId.get(x.parent); at; at = byId.get(at.parent)) {
      if (seen.has(at.id)) {
        x.parent = controllers.get(x.home)?.id || null;
        break;
      }
      seen.add(at.id);
    }
  }
  for (var y of nodes) delete y.home;
  return { source: 'zwave', nodes, links: [...links.values()] };
}

// "aa:bb:cc:dd:ee:ff" → "AA:BB:CC:DD:EE:FF"; anything else in upper case
export function shMac(value) {
  var s = String(value ?? '').trim();
  var hex = s.replace(/[^0-9a-f]/gi, '');
  return hex.length === 12 && /^[0-9a-f:-]+$/i.test(s) ? hex.toUpperCase().match(/../g).join(':') : s.toUpperCase();
}

// A Bluetooth network as system_hub/silent_bluetooth gives it: the scanners (Home Assistant's own adapters and the
// Bluetooth proxies) with their scan mode and connection slots, and the Bluetooth devices of the device registry with
// the scanner Home Assistant uses for each and every scanner that heard it (RSSI). Bluetooth has no mesh: Home
// Assistant is the root (merged with its adapter when that is the one scanner), each scanner hangs from it, a device
// from the scanner Home Assistant uses, the other scanners that hear it are links; a device Home Assistant no longer
// counts present (its delay follows each device's advertising interval) is not available. The other addresses heard
// are only counted.
export var SH_BT_STALE = 15 * 60 * 1000;
export function shBluetoothGraph(data, registry, now = Date.now()) {
  var byMac = new Map();
  for (var dev of registry || []) {
    for (var [kind, mac] of dev.connections || []) if (kind === 'bluetooth' && !dev.disabled_by) byMac.set(shMac(mac), dev);
  }
  var used = new Set();
  for (var s of data?.scanners || []) for (var m of s.allocated || []) used.add(shMac(m));
  var scannerNode = (x, role, parent) => {
    var dev = byMac.get(shMac(x.source));
    var total = shNum(x.slots);
    return {
      id: shMac(x.source),
      device_id: dev?.id || null,
      name: dev?.name_by_user || dev?.name || String(x.name || x.source).replace(/\s*\([0-9A-F:]{17}\)\s*$/i, '') || x.source,
      role,
      lqi: null,
      rssi: null,
      available: x.online !== false,
      seen: null,
      parent,
      scanner: { adapter: x.adapter || null, remote: x.scanner_type === 'remote', mode: x.mode || null, slots: total ? { used: Math.max(0, total - (shNum(x.free) ?? total)), total } : null },
    };
  };
  var list = data?.scanners || [];
  var local = list.filter((x) => x.scanner_type !== 'remote' && x.online !== false);
  var root;
  // Home Assistant merged with its adapter only when that adapter is the one scanner: with proxies, each scanner is a
  // branch with its devices round it, as the routers of a mesh
  if (local.length === 1 && list.length === 1) root = { ...scannerNode(local[0], 'coordinator', null), name: 'Home Assistant', device_id: null };
  else root = { id: 'ha', device_id: null, name: 'Home Assistant', role: 'coordinator', lqi: null, rssi: null, available: true, seen: null, parent: null };
  var nodes = [root, ...list.filter((x) => shMac(x.source) !== root.id).map((x) => scannerNode(x, 'router', root.id))];
  var isScanner = new Set(nodes.filter((n) => n.scanner).map((n) => n.id));
  var links = [];
  var seenDevice = new Set();
  for (var d of data?.devices || []) {
    var id = shMac(d.address);
    var reg = byMac.get(id);
    if (!reg || seenDevice.has(reg.id)) continue;
    seenDevice.add(reg.id);
    var time = d.last_seen ? Date.parse(d.last_seen) : NaN;
    var hears = (d.hears || []).map((h) => ({ source: shMac(h.source), rssi: shNum(h.rssi), seen: h.last_seen || null })).filter((h) => isScanner.has(h.source));
    var best = isScanner.has(shMac(d.source)) ? shMac(d.source) : hears[0]?.source || root.id;
    nodes.push({
      id,
      device_id: reg.id,
      name: reg.name_by_user || reg.name || id,
      role: 'end',
      lqi: null,
      rssi: shNum(d.rssi),
      // Home Assistant's own verdict, else not heard for 15 minutes (its default delay)
      available: typeof d.present === 'boolean' ? d.present : Number.isFinite(time) && now - time < SH_BT_STALE,
      seen: Number.isFinite(time) ? new Date(time).toISOString() : null,
      parent: best,
      connected: used.has(id),
      hears,
    });
    for (var h of hears) if (h.source !== best) links.push({ a: id, b: h.source, lqi: null, hear: true });
  }
  // A Bluetooth device of the registry no scanner hears any more: silent, under Home Assistant
  for (var [mac2, dev2] of byMac) {
    if (seenDevice.has(dev2.id) || isScanner.has(mac2) || list.some((x) => byMac.get(shMac(x.source))?.id === dev2.id)) continue;
    seenDevice.add(dev2.id);
    nodes.push({ id: mac2, device_id: dev2.id, name: dev2.name_by_user || dev2.name || mac2, role: 'end', lqi: null, rssi: null, available: false, seen: null, parent: root.id, connected: false, hears: [] });
  }
  return { source: 'bluetooth', nodes, links, unknown: shNum(data?.unknown) ?? 0 };
}

// The order of a network's nodes: the coordinator or the network, the routers and bridges, the devices
export var SH_NET_RANK = { coordinator: 0, hub: 0, bridge: 1, router: 1, end: 2 };

// A network as a tree: each node's children (by its id), and the nodes without a parent among them
export function shNetTree(nodes) {
  var ids = new Set(nodes.map((n) => n.id));
  var kids = new Map();
  var roots = [];
  for (var n of nodes) {
    if (n.parent && ids.has(n.parent) && n.parent !== n.id) {
      if (!kids.has(n.parent)) kids.set(n.parent, []);
      kids.get(n.parent).push(n);
    } else roots.push(n);
  }
  return { kids, roots };
}

// Where each node goes on a square map of the given size: the root in the middle (several roots around it), every
// subtree in a slice of the circle as wide as its leaves, one ring per depth
export function shNetLayout(nodes, size) {
  var { kids, roots } = shNetTree(nodes);
  for (var list of kids.values()) list.sort((a, b) => SH_NET_RANK[a.role] - SH_NET_RANK[b.role] || a.name.localeCompare(b.name));
  var top = roots.length === 1 ? roots[0] : { id: '', virtual: true };
  if (top.virtual) kids.set('', roots);
  var leaves = new Map();
  var count = (node, seen) => {
    if (seen.has(node.id)) return 0;
    seen.add(node.id);
    var k = kids.get(node.id) || [];
    var total = k.length ? k.reduce((s, c) => s + count(c, seen), 0) : 1;
    leaves.set(node.id, total || 1);
    return total || 1;
  };
  count(top, new Set());
  var depth = (node, seen) => {
    if (seen.has(node.id)) return 0;
    seen.add(node.id);
    return 1 + Math.max(0, ...(kids.get(node.id) || []).map((c) => depth(c, seen)));
  };
  var rings = Math.max(1, depth(top, new Set()) - 1);
  var mid = size / 2;
  var step = (mid - 40) / rings;
  var pos = {};
  var place = (node, d, a0, a1) => {
    if (pos[node.id] || (node.virtual && d)) return;
    var a = (a0 + a1) / 2;
    if (!node.virtual) pos[node.id] = d ? [mid + Math.cos(a) * d * step, mid + Math.sin(a) * d * step] : [mid, mid];
    var k = kids.get(node.id) || [];
    var total = k.reduce((s, c) => s + (leaves.get(c.id) || 1), 0) || 1;
    var at = a0;
    for (var c of k) {
      var span = ((a1 - a0) * (leaves.get(c.id) || 1)) / total;
      place(c, d + 1, at, at + span);
      at += span;
    }
  };
  place(top, 0, -Math.PI / 2, Math.PI * 1.5);
  return pos;
}

// The map's layout. The nodes without children go round their parent in a crown (a gap under it for its name), or,
// past 8 end devices, those in two columns on its left and right and the routers on an arc above, the ones on the
// left with their name on the left; the rest (coordinator, networks, routers with children) is laid out as a graph of
// forces, each pushing the others as far as its crown reaches, every
// link pulling its two ends together, a light pull keeping everything near the middle. It starts from the rings of
// shNetLayout and is computed once per reading, so the same network is always drawn the same way; a single root stays
// in the middle. Each node gets [x, y, side], side -1 when its name goes on its left.
export function shNetForce(nodes, links, width, height) {
  var { kids } = shNetTree(nodes);
  var leaf = (n) => n.parent && !(kids.get(n.id) || []).length;
  var core = nodes.filter((n) => !leaf(n));
  var crown = new Map();
  for (var n of nodes) if (leaf(n)) crown.set(n.parent, [...(crown.get(n.parent) || []), n]);
  var COLUMNS = 8;
  var ringOf = (count) => (count ? Math.max(110, (count * 46) / (2 * Math.PI)) : 0);
  var ends = (list) => list.filter((u) => u.role === 'end').length;
  // How far a node's crown reaches: its ring, or its columns (180 to the side, names 200 beyond, 40 per row) and arc
  var reachOf = (list) => (ends(list) > COLUMNS ? Math.max(380, Math.ceil(ends(list) / 2) * 20 + (list.length > ends(list) ? 130 : 0)) : ringOf(list.length));
  var reach = new Map(core.map((c) => [c.id, reachOf(crown.get(c.id) || [])]));
  var ring = shNetLayout(core, Math.min(width, height));
  var pts = core.map((c) => {
    var p = ring[c.id] || [Math.min(width, height) / 2, Math.min(width, height) / 2];
    return { id: c.id, r: reach.get(c.id) || 0, x: p[0] + (width - Math.min(width, height)) / 2, y: p[1] + (height - Math.min(width, height)) / 2, vx: 0, vy: 0 };
  });
  var at = new Map(pts.map((p, i) => [p.id, i]));
  // A chain of routers (Z-Wave routes through repeaters) starts on one line, and the forces would keep it there: each
  // node two hops or more from the root starts turned round its parent, one way then the other
  var turn = 0;
  for (var c0 of core) {
    var up = at.has(c0.parent) ? core[at.get(c0.parent)] : null;
    if (!up || !at.has(up.parent)) continue;
    var me = pts[at.get(c0.id)];
    var pa = pts[at.get(up.id)];
    var ang = (turn++ % 2 ? -1 : 1) * 0.9;
    var ox = me.x - pa.x;
    var oy = me.y - pa.y;
    me.x = pa.x + ox * Math.cos(ang) - oy * Math.sin(ang);
    me.y = pa.y + ox * Math.sin(ang) + oy * Math.cos(ang);
  }
  var springs = [];
  for (var c of core) if (at.has(c.parent)) springs.push([at.get(c.id), at.get(c.parent), 0.6]);
  for (var l of links || []) {
    if (!at.has(l.a) || !at.has(l.b)) continue;
    var a = core[at.get(l.a)];
    var b = core[at.get(l.b)];
    if (a.parent === b.id || b.parent === a.id) continue;
    springs.push([at.get(l.a), at.get(l.b), 0.15]);
  }
  var roots = core.filter((x) => !at.has(x.parent));
  var pinned = roots.length === 1 ? at.get(roots[0].id) : -1;
  // Several roots (Matter networks, nothing between them): each pulled hard to the middle, so they stay together
  var anchored = new Set(roots.length > 1 ? roots.map((x) => at.get(x.id)) : []);
  var k = 130;
  var cx = width / 2;
  var cy = height / 2;
  var steps = pts.length > 200 ? 150 : 300;
  for (var step = 0; step < steps; step++) {
    var heat = 1 - step / steps;
    for (var i = 0; i < pts.length; i++) {
      var p = pts[i];
      for (var j = i + 1; j < pts.length; j++) {
        var q = pts[j];
        var ddx = p.x - q.x;
        var ddy = p.y - q.y;
        var d2 = ddx * ddx + ddy * ddy || 0.01;
        var room = k + p.r + q.r;
        // Far apart, they no longer push: the light pull to the middle keeps the parts together
        if (d2 > 4 * room * room) continue;
        var push = (room * room) / d2;
        p.vx += ddx * push;
        p.vy += ddy * push;
        q.vx -= ddx * push;
        q.vy -= ddy * push;
      }
    }
    for (var [s, t, w] of springs) {
      var ps = pts[s];
      var pt = pts[t];
      var sx = pt.x - ps.x;
      var sy = pt.y - ps.y;
      var pull = (Math.hypot(sx, sy) / (k + ps.r + pt.r)) * w;
      ps.vx += sx * pull;
      ps.vy += sy * pull;
      pt.vx -= sx * pull;
      pt.vy -= sy * pull;
    }
    var limit = 60 * heat + 0.5;
    for (var m = 0; m < pts.length; m++) {
      var r = pts[m];
      var g = anchored.has(m) ? 0.3 : 0.03;
      r.vx += (cx - r.x) * g;
      r.vy += (cy - r.y) * g;
      var v = Math.hypot(r.vx, r.vy);
      if (m !== pinned && v > 0) {
        r.x += (r.vx / v) * Math.min(v, limit);
        r.y += (r.vy / v) * Math.min(v, limit);
      }
      r.vx = 0;
      r.vy = 0;
    }
    if (pinned >= 0) Object.assign(pts[pinned], { x: cx, y: cy });
  }
  var pos = Object.fromEntries(pts.map((p) => [p.id, [p.x, p.y, 1]]));
  // The crowns: round the parent, away from the grandparent (a half circle at least), else all the way round with a
  // gap at the bottom; past 8 end devices, those in two columns and the routers on an arc above
  for (var [pid, list] of crown) {
    var o = pos[pid];
    if (!o) continue;
    list.sort((u, v) => (u.role === 'end') - (v.role === 'end') || u.name.localeCompare(v.name));
    var gp = pos[core.find((x) => x.id === pid)?.parent];
    if (ends(list) > COLUMNS) {
      var cols = list.filter((u) => u.role === 'end');
      var arc = list.filter((u) => u.role !== 'end');
      var half = Math.ceil(cols.length / 2);
      cols.forEach((u, idx) => {
        // The first half on the right, names on the right; the rest on the left, names on the left
        var right = idx < half;
        var row = right ? idx : idx - half;
        var rows = right ? half : cols.length - half;
        pos[u.id] = [o[0] + (right ? 180 : -180), o[1] + (row - (rows - 1) / 2) * 40, right ? 1 : -1, true];
      });
      var top = o[1] - (half * 20 + 110);
      arc.forEach((u, idx) => {
        pos[u.id] = [o[0] + (idx - (arc.length - 1) / 2) * 280, top + Math.abs(idx - (arc.length - 1) / 2) * 18, 1];
      });
      continue;
    }
    var count = list.length;
    var radius = ringOf(count);
    var span = gp ? Math.min(2 * Math.PI, Math.max(Math.PI, count * 0.45)) : 2 * Math.PI;
    var base = gp ? Math.atan2(o[1] - gp[1], o[0] - gp[0]) : Math.PI / 2;
    // A few nodes round a coordinator or a network (its name under it): on an arc above it
    var role = core.find((x) => x.id === pid)?.role;
    if (!gp && count <= 6 && (role === 'coordinator' || role === 'hub')) {
      span = Math.PI + 0.8;
      base = -Math.PI / 2;
    }
    // A crown of 3 or more turned to the right would run into its router's name, on its right: that name goes left
    if (gp && count >= 3 && Math.cos(base) > 0.3 && span < 2 * Math.PI) o[2] = -1;
    list.forEach((u, idx) => {
      // All the way round: from just after the bottom to just before it, the bottom left free for the parent's name
      var ang = span >= 2 * Math.PI ? Math.PI / 2 + 0.7 + (2 * Math.PI - 1.4) * (count > 1 ? idx / (count - 1) : 0.5) : base - span / 2 + (span * (idx + 0.5)) / count;
      pos[u.id] = [o[0] + Math.cos(ang) * radius, o[1] + Math.sin(ang) * radius, Math.cos(ang) < -0.2 ? -1 : 1];
    });
  }
  return pos;
}

// The box that shows every node with its name, for a map of pxW × pxH screen pixels. The names keep their size in
// pixels, so the margins are in pixels: the units per pixel are the smallest that fit the nodes inside them, and at
// least 1 so that a small network is not blown up (zoomed out, the map leaves out names: see _slFixZoom)
export function shNetBox(pos, pxW, pxH) {
  var pts = Object.values(pos);
  if (!pts.length) return [0, 0, pxW, pxH];
  var xs = pts.map((p) => p[0]);
  var ys = pts.map((p) => p[1]);
  var left = pts.some((p) => p[2] === -1) ? 260 : 40;
  var right = 260;
  var top = 80;
  var bottom = 50;
  var x0 = Math.min(...xs);
  var y0 = Math.min(...ys);
  var w = Math.max(...xs) - x0;
  var h = Math.max(...ys) - y0;
  var unit = Math.max(1, w / Math.max(pxW - left - right, 100), h / Math.max(pxH - top - bottom, 100));
  var bw = pxW * unit;
  var bh = pxH * unit;
  return [x0 - left * unit - (bw - w - (left + right) * unit) / 2, y0 - top * unit - (bh - h - (top + bottom) * unit) / 2, bw, bh];
}

// The tone of a link quality: strong, medium, weak (the module's weak signal is below 50)
export function shLqiTone(lqi) {
  if (lqi === null || lqi === undefined) return '';
  return lqi >= 100 ? 'good' : lqi >= 50 ? 'warn' : 'bad';
}

// Tone of a Z-Wave RSSI (dBm): good from −70, warn from −80, weak below
export function shRssiTone(rssi) {
  if (rssi === null || rssi === undefined) return '';
  return rssi >= -70 ? 'good' : rssi >= -80 ? 'warn' : 'bad';
}

// A node's signal: its LQI (Zigbee) or its RSSI (Z-Wave), its tone and its strength from 0 to 1
export function shSignal(n) {
  if (n?.lqi !== null && n?.lqi !== undefined) return { text: `LQI ${n.lqi}`, tone: shLqiTone(n.lqi), level: Math.min(255, n.lqi) / 255 };
  if (n?.rssi !== null && n?.rssi !== undefined) return { text: `${n.rssi} dBm`, tone: shRssiTone(n.rssi), level: Math.max(0, Math.min(1, (n.rssi + 100) / 60)) };
  return null;
}

export function shTone(pct, warn = 70, bad = 90) {
  if (pct === null || pct === undefined) return '';
  return pct >= bad ? 'bad' : pct >= warn ? 'warn' : 'good';
}

// Sizes in base 1024 (KiB, MiB, GiB), 2/1/0 decimals, as the other ha-* cards
export function shBytes(bytes) {
  var n = shNum(bytes);
  if (n === null) return '—';
  var units = ['B', 'KiB', 'MiB', 'GiB', 'TiB'];
  var i = 0;
  while (n >= 1024 && i < units.length - 1) {
    n /= 1024;
    i += 1;
  }
  var digits = i === 0 ? 0 : n < 10 ? 2 : n < 100 ? 1 : 0;
  return `${n.toFixed(digits)} ${units[i]}`;
}

// A small line of the last values (0-100 scale), behind a gauge: SVG, no library
export function shSpark(values) {
  var points = (values || []).filter((v) => v !== null && v !== undefined);
  if (points.length < 2) return '';
  var w = 100;
  var step = w / (points.length - 1);
  var d = points.map((v, i) => `${(i * step).toFixed(1)},${(30 - (Math.min(Math.max(v, 0), 100) * 30) / 100).toFixed(1)}`);
  return `<svg class="spark" viewBox="0 0 100 30" preserveAspectRatio="none" aria-hidden="true"><polyline points="${d.join(' ')}"/></svg>`;
}

// Where a map's tooltip goes so it never covers the node pointed at nor its name: `node` is the box of the node and
// its label ({ l, t, r, b }), `tip` the tooltip's size ({ w, h }), `box` the map's ({ w, h }) and `others` the boxes of
// the other nodes and names, all in the map's pixels. Beside the node (right, left, below, above; centred on it, else
// aligned on one of its edges), the place that fits and covers the fewest other nodes, the first of them on a tie; when
// none fits, the side with the most room, kept inside
export function shTipPlace(node, tip, box, others = [], gap = 12, edge = 8) {
  var clamp = (v, lo, hi) => Math.max(lo, Math.min(v, hi));
  var ys = [(node.t + node.b) / 2 - tip.h / 2, node.t, node.b - tip.h].map((y) => clamp(y, edge, box.h - tip.h - edge));
  var xs = [(node.l + node.r) / 2 - tip.w / 2, node.l, node.r - tip.w].map((x) => clamp(x, edge, box.w - tip.w - edge));
  var sides = [
    { room: box.w - edge - (node.r + gap), need: tip.w, at: ys.map((y) => ({ x: node.r + gap, y })) },
    { room: node.l - gap - edge, need: tip.w, at: ys.map((y) => ({ x: node.l - gap - tip.w, y })) },
    { room: box.h - edge - (node.b + gap), need: tip.h, at: xs.map((x) => ({ x, y: node.b + gap })) },
    { room: node.t - gap - edge, need: tip.h, at: xs.map((x) => ({ x, y: node.t - gap - tip.h })) },
  ];
  var covers = (at) => others.filter((o) => at.x < o.r && at.x + tip.w > o.l && at.y < o.b && at.y + tip.h > o.t).length;
  var best = null;
  for (var side of sides.filter((x) => x.room >= x.need)) {
    for (var at of side.at) {
      var n = covers(at);
      if (!best || n < best.n) best = { at, n };
    }
  }
  if (!best) best = { at: sides.reduce((a, b) => (b.room - b.need > a.room - a.need ? b : a)).at[0] };
  return { x: Math.round(clamp(best.at.x, edge, Math.max(edge, box.w - tip.w - edge))), y: Math.round(clamp(best.at.y, edge, Math.max(edge, box.h - tip.h - edge))) };
}

// Network health (4.23.0): what a network view's graph says is worth a look, by kind of finding, the worst first in
// each; and what the provider can't tell (a note, no finding). Thresholds: an LQI under 50 or an RSSI under −80 dBm is
// weak, a round trip of 500 ms slow, a parent with 20 end devices busy, a route of 3 repeaters or more long.
export var SH_HEALTH = { lqi: 50, rssi: -80, rtt: 500, children: 20, repeaters: 3 };

export function shNetHealth(map) {
  var nodes = map?.nodes || [];
  var byId = new Map(nodes.map((n) => [n.id, n]));
  var name = (n) => n?.name || n?.id || '?';
  var found = [];
  var notes = [];
  var add = (code, tone, items) => {
    if (items.length) found.push({ code, tone, n: items.length, items: items.slice(0, 6) });
  };
  var devices = nodes.filter((n) => n.role !== 'coordinator' && n.role !== 'hub' && !n.scanner);
  var num = (v) => v !== null && v !== undefined;
  if (map?.source === 'zha' || map?.source === 'z2m') {
    var links = (map.links || []).filter((l) => num(l.lqi) && l.lqi < SH_HEALTH.lqi).sort((x, y) => x.lqi - y.lqi);
    add('weak_links', 'warn', links.map((l) => `${name(byId.get(l.a))} ↔ ${name(byId.get(l.b))} · LQI ${l.lqi}`));
    var weak = devices.filter((n) => n.role === 'end' && num(n.lqi) && n.lqi < SH_HEALTH.lqi).sort((x, y) => x.lqi - y.lqi);
    add('weak_devices', 'warn', weak.map((n) => `${name(n)} · LQI ${n.lqi}`));
    var children = new Map();
    for (var n of devices) if (n.role === 'end' && n.parent) children.set(n.parent, (children.get(n.parent) || 0) + 1);
    var busy = [...children].filter(([, c]) => c >= SH_HEALTH.children).sort((x, y) => y[1] - x[1]);
    add('busy_routers', 'info', busy.map(([id, c]) => `${name(byId.get(id))} · ${c}`));
    add('unlinked', 'warn', devices.filter((x) => x.unlinked && x.available).map(name));
    if (map.source === 'z2m') notes.push('na_z2m_routes');
  } else if (map?.source === 'zwave') {
    add('dead', 'bad', devices.filter((x) => x.zwave?.status === 'dead').map(name));
    var low = devices.filter((x) => num(x.rssi) && x.rssi < SH_HEALTH.rssi).sort((a, b) => a.rssi - b.rssi);
    add('weak_devices', 'warn', low.map((x) => `${name(x)} · ${x.rssi} dBm`));
    var slow = devices.filter((x) => num(x.zwave?.rtt) && x.zwave.rtt >= SH_HEALTH.rtt).sort((a, b) => b.zwave.rtt - a.zwave.rtt);
    add('slow', 'warn', slow.map((x) => `${name(x)} · ${x.zwave.rtt} ms`));
    var far = devices.filter((x) => (x.observedPath?.length || 0) - 2 >= SH_HEALTH.repeaters).sort((a, b) => b.observedPath.length - a.observedPath.length);
    add('many_hops', 'info', far.map((x) => `${name(x)} · ${x.observedPath.length - 2}`));
    if (devices.length && !devices.some((x) => num(x.rssi) || num(x.zwave?.rtt))) notes.push('na_zwave_stats');
  } else if (map?.source === 'matter') {
    add('unreachable', 'bad', devices.filter((x) => !x.available).map(name));
    notes.push('na_matter_signal');
    if (map.thread === null && nodes.some((x) => x.hub === 'thread')) notes.push('na_thread');
  }
  return { found, notes };
}

// Single points of failure in a Zigbee mesh (4.39.0), from the neighbour tables alone: a link counts only from the
// LQI threshold on; routers (and the coordinator) carry traffic, end devices do not. A relay is a single point when,
// taken out, a device the coordinator reached no longer reaches it through any counted link. A router with no counted
// link, and an end device seen through one parent only (it rejoins another router by itself, which no table shows
// beforehand), are not judged: not enough evidence.
export function shRedundancy(graph, threshold = 80) {
  var nodes = new Map((graph?.nodes || []).map((n) => [n.id, n]));
  var coordinator = [...nodes.values()].find((n) => n.role === 'coordinator');
  if (!coordinator) return null;
  var good = new Map();
  var seen = new Map();
  var add = (map, a, b, lqi) => {
    if (!map.has(a)) map.set(a, new Map());
    var had = map.get(a).get(b);
    if (had == null || (lqi ?? -1) > had) map.get(a).set(b, lqi ?? null);
  };
  for (var link of graph.links || []) {
    if (!nodes.has(link.a) || !nodes.has(link.b) || link.a === link.b) continue;
    add(seen, link.a, link.b, link.lqi);
    add(seen, link.b, link.a, link.lqi);
    if (link.lqi != null && link.lqi >= threshold) {
      add(good, link.a, link.b, link.lqi);
      add(good, link.b, link.a, link.lqi);
    }
  }
  var carries = (id) => nodes.get(id)?.role !== 'end';
  var relays = (id) => [...(good.get(id) || new Map()).keys()].filter(carries);
  var reach = (skip) => {
    var found = new Set([coordinator.id]);
    var queue = [coordinator.id];
    while (queue.length) {
      for (var next of relays(queue.shift())) {
        if (next === skip || found.has(next)) continue;
        found.add(next);
        queue.push(next);
      }
    }
    return found;
  };
  var base = reach(null);
  var judged = [];
  var insufficient = [];
  for (var n of nodes.values()) {
    if (n === coordinator) continue;
    if (n.role === 'end') {
      var parents = relays(n.id).filter((p) => base.has(p));
      if (parents.length >= 2) judged.push(n);
      else insufficient.push({ ...n, reason: parents.length ? 'end' : 'no_link', parent: parents[0] || null });
    } else if (base.has(n.id)) judged.push(n);
    else insufficient.push({ ...n, reason: 'no_link', parent: null });
  }
  var peers = (id) => [...(seen.get(id) || new Map())].map(([peer, lqi]) => ({ name: nodes.get(peer).name, lqi, weak: lqi == null || lqi < threshold })).sort((a, b) => (b.lqi ?? -1) - (a.lqi ?? -1));
  var best = (id, alive) => {
    var options = [...(good.get(id) || new Map())].filter(([p]) => carries(p) && alive.has(p)).sort((a, b) => b[1] - a[1]);
    return options.length ? { via: nodes.get(options[0][0]).name, lqi: options[0][1] } : null;
  };
  var points = [];
  var fragile = new Set();
  for (var relay of judged.filter((x) => x.role !== 'end')) {
    var alive = reach(relay.id);
    var lost = [];
    var moved = [];
    for (var item of judged) {
      if (item === relay) continue;
      var linked = good.get(item.id)?.has(relay.id);
      var other = best(item.id, alive);
      var reached = item.role === 'end' ? Boolean(other) : alive.has(item.id);
      if (!reached) lost.push({ ...item, peers: peers(item.id) });
      else if (linked) moved.push({ ...item, ...other });
    }
    var unknown = insufficient.filter((x) => x.parent === relay.id).length;
    for (var gone of lost) fragile.add(gone.id);
    if (lost.length) points.push({ ...relay, lost, moved, unknown });
  }
  points.sort((a, b) => b.lost.length - a.lost.length || a.name.localeCompare(b.name));
  return {
    threshold,
    points,
    insufficient,
    counts: { points: points.length, lost: fragile.size, redundant: judged.length - fragile.size, insufficient: insufficient.length },
  };
}

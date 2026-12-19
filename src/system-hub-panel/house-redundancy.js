// House → Connections → Single points of failure (4.39.0): under the map or the list, the Zigbee relays that some
// devices can't do without, read from the neighbour tables of the routes read (ZHA or Zigbee2MQTT), most devices
// first; a relay opened shows, read only, what would happen if it went down: who loses every path, who switches to
// another relay (through which), who can't be told. Not enough evidence is said, never guessed: a link counts only
// from the LQI chosen (80 by default, kept per browser), a router with no such link and an end device seen through
// one parent only are left out, and so are the networks Home Assistant gives no neighbour table of.
import { shEsc } from "./core.js";
import { shRedundancy } from "./network-graphs.js";
import { SystemHubPanel } from "./panel.js";

var SH_RED_LQI = [40, 60, 80, 100, 120];

export var SH_REDUNDANCY_METHODS = {
  _hrThreshold() {
    var value = Number(this._draft.hs_net_lqi);
    if (SH_RED_LQI.includes(value)) {
      try {
        localStorage.setItem('system_hub.house.lqi', String(value));
      } catch { /* Keep the choice for this view. */ }
      return value;
    }
    try {
      value = Number(localStorage.getItem('system_hub.house.lqi'));
    } catch { /* Storage is optional. */ }
    return SH_RED_LQI.includes(value) ? value : 80;
  },

  // The Zigbee graph read last (Zigbee2MQTT's when that is the bridge in use) and the other networks shown, which
  // have no neighbour table to judge
  _hrSection(protocols) {
    var graph = [this._slMap?.z2m, this._slMap?.zigbee].find((g) => g?.nodes && !g.loading && !g.error);
    var others = protocols.filter((p) => ['Z-Wave', 'Thread'].includes(p));
    var zigbee = protocols.includes('Zigbee');
    if (!zigbee && !graph) return '';
    var title = `<div class="hstitle">${shEsc(this._t('hs_red_title'))}</div>`;
    if (!graph) return `${title}<div class="scnote">${shEsc(this._t('hs_red_load'))}</div>`;
    var threshold = this._hrThreshold();
    var result = shRedundancy(graph, threshold);
    if (!result) return `${title}<div class="scnote">${shEsc(this._t('hs_red_load'))}</div>`;
    var choices = SH_RED_LQI.map((n) => `<option value="${n}"${n === threshold ? ' selected' : ''}>${n}</option>`).join('');
    var bar = `<div class="actions hsbar"><span class="grow scnote">${shEsc(this._t('hs_red_note'))}</span><label>${shEsc(this._t('hs_red_lqi'))} <select class="hsput" data-draft="hs_net_lqi">${choices}</select></label></div>`;
    var c = result.counts;
    var tiles = `<div class="tiles">${this._tile('mdi:source-branch-remove', `<b>${c.points}</b>`, this._t('hs_red_points'), c.points ? 'bad' : 'good')}${this._tile('mdi:link-variant-off', `<b>${c.lost}</b>`, this._t('hs_red_lost'), c.lost ? 'warn' : '')}${this._tile('mdi:source-branch', `<b>${c.redundant}</b>`, this._t('hs_red_redundant'), 'good')}${this._tile('mdi:help-circle-outline', `<b>${c.insufficient}</b>`, this._t('hs_red_unknown'), '')}</div>`;
    var open = this._hrOpen;
    var rows = result.points
      .map((p) => {
        var opened = open === p.id;
        var tone = p.lost.length >= 3 ? 'bad' : 'warn';
        var end = `${this._inPill(this._t('hs_red_lost_n', { n: p.lost.length }), tone)}<button class="act quiet" data-action="hs_red_open" data-id="${shEsc(p.id)}" aria-expanded="${opened}"><ha-icon icon="mdi:chevron-${opened ? 'up' : 'down'}"></ha-icon>${shEsc(this._t('hs_red_sim', { name: p.name }))}</button>`;
        var sub = p.lost.map((x) => x.name).join(' · ');
        return this._inRow('mdi:router-wireless', shEsc(p.name), shEsc(sub), tone, end) + (opened ? this._hrSimulation(p) : '');
      })
      .join('');
    if (!rows) rows = this._inRow('mdi:check-circle-outline', '', shEsc(this._t('hs_red_none')), 'good');
    var lacking = result.insufficient
      .slice(0, 12)
      .map((x) => this._inRow('mdi:help-circle-outline', shEsc(x.name), shEsc(this._t(`hs_red_${x.reason}`)), 'info'))
      .join('');
    if (result.insufficient.length > 12) lacking += `<div class="scnote">${shEsc(this._t('hs_red_more', { n: result.insufficient.length - 12 }))}</div>`;
    if (others.length) lacking += this._inRow('mdi:lan-pending', shEsc(others.join(' · ')), shEsc(this._t('hs_red_other_nets')), 'info');
    var proof = lacking ? `<div class="hstitle">${shEsc(this._t('hs_red_insufficient'))}</div>${lacking}` : '';
    return `${title}${bar}${tiles}${rows}${proof}`;
  },

  _hrSimulation(p) {
    var lqi = (v) => (v == null ? '?' : String(v));
    var lost = p.lost
      .map((x) => {
        var peers = x.peers.map((n) => `${n.name} (LQI ${lqi(n.lqi)}${n.weak ? ` · ${this._t('hs_red_weak')}` : ''})`).join(' · ');
        return this._inRow('mdi:link-variant-off', shEsc(x.name), shEsc(peers || this._t('hs_red_no_link')), 'bad', this._inPill(this._t('hs_red_proven'), 'bad'));
      })
      .join('');
    var moved = p.moved.map((x) => this._inRow('mdi:source-branch', shEsc(x.name), shEsc(`→ ${x.via} (LQI ${lqi(x.lqi)})`), 'good', this._inPill(this._t('hs_red_backup'), 'good'))).join('');
    var unknown = p.unknown ? this._inRow('mdi:help-circle-outline', '', shEsc(this._t('hs_red_sim_unknown', { n: p.unknown })), 'info') : '';
    return `<div class="hrsim"><div class="actions"><b class="grow">${shEsc(this._t('hs_red_if', { name: p.name }))}</b></div>
      <div class="scnote">${shEsc(this._t('hs_red_sim_lost', { n: p.lost.length }))}</div>${lost}
      ${moved ? `<div class="scnote">${shEsc(this._t('hs_red_sim_moved', { n: p.moved.length }))}</div>${moved}` : ''}${unknown}
      <div class="scnote">${shEsc(this._t('hs_red_sim_note'))}</div></div>`;
  },

  _hrClick(button, action) {
    if (action !== 'hs_red_open') return false;
    this._hrOpen = this._hrOpen === button.dataset.id ? null : button.dataset.id;
    this._render();
    return true;
  },
};

Object.assign(SystemHubPanel.prototype, SH_REDUNDANCY_METHODS);

SystemHubPanel.STYLE += `
    .hrsim { margin:0 0 8px 24px; padding:8px 10px; border-radius:12px; border:1px solid var(--divider-color, #e0e0e0); display:flex; flex-direction:column; gap:6px; }
`;

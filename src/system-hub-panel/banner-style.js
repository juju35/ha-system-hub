import { SH_GROUPS, SH_MODULE_ICONS, SH_SUBTABS, SH_SUBTAB_ICONS, shEsc, shGroupOf, shNum, shTabBase } from "./core.js";
import { SH_THRESHOLDS, shDisks } from "./monitor-helpers.js";
import { shBytes, shTone } from "./network-graphs.js";
import { SystemHubPanel } from "./panel.js";
import { shScene } from "./illustrated-header.js";

export var SH_BANNER_STYLE = `
    .shtop { display:flex; flex-direction:column; gap:12px; }
    .shbanner { position:relative; height:90px; overflow:hidden; color:#1d2733; background:var(--sh-wall); --sh-sub:#4a5a6c; container-type:inline-size; }
    .shbanner.night { color:#fff; --sh-sub:rgba(255,255,255,.78); }
    .shback { position:absolute; right:0; bottom:0; display:block; overflow:visible; }
    /* The text side of the wall, paler (darker at night) up to the scene */
    .shveil { position:absolute; left:0; top:0; bottom:10px; width:max(320px, 62%); background:linear-gradient(90deg, rgba(255,255,255,.62) 55%, rgba(255,255,255,0)); }
    .night .shveil { background:linear-gradient(90deg, rgba(12,20,36,.55) 55%, rgba(12,20,36,0)); }
    .shscene { position:absolute; right:58px; bottom:0; height:90px; width:min(370px, 44%); font-family:Roboto,sans-serif;
               -webkit-mask-image:linear-gradient(90deg, transparent, #000 26px); mask-image:linear-gradient(90deg, transparent, #000 26px); }
    .shhead { position:absolute; z-index:1; left:0; top:0; bottom:10px; right:calc(min(370px, 44%) + 66px); padding:6px 12px; box-sizing:border-box;
              display:flex; align-items:center; gap:10px; min-width:0; }
    .shbadge { width:40px; height:40px; flex:none; border-radius:50%; display:grid; place-items:center; --mdc-icon-size:24px; color:var(--tone);
               background:rgba(255,255,255,.62); box-shadow:inset 0 0 0 1px color-mix(in srgb, var(--tone) 24%, transparent); }
    .night .shbadge { background:rgba(255,255,255,.12); color:color-mix(in srgb, var(--tone) 78%, #fff); box-shadow:inset 0 0 0 1px rgba(255,255,255,.14); }
    .shtitles { flex:1; min-width:0; display:flex; flex-direction:column; gap:2px; }
    .shtrow { display:flex; align-items:center; gap:8px; min-width:0; }
    .shtitle { flex:0 1 auto; min-width:0; font-size:16px; font-weight:500; line-height:1.25; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .shpill { flex:none; display:inline-flex; align-items:center; gap:4px; padding:1px 8px; border-radius:12px; font-size:11px; font-weight:500; line-height:16px;
              white-space:nowrap; max-width:60%; overflow:hidden; text-overflow:ellipsis;
              background:color-mix(in srgb, var(--tone) 18%, rgba(255,255,255,.78)); color:color-mix(in srgb, var(--tone) 45%, #0d2a45); }
    .shpill::before { content:""; flex:none; width:7px; height:7px; border-radius:50%; background:var(--tone); }
    .night .shpill { background:color-mix(in srgb, var(--tone) 30%, rgba(8,18,38,.55)); color:color-mix(in srgb, var(--tone) 35%, #fff); }
    .shsub { font-size:13px; line-height:18px; color:var(--sh-sub); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .idle { --tone:#8a96a6; }
    @container (max-width:560px) { .shscene { width:40%; right:34px; } .shhead { right:calc(40% + 34px); } .shtrow { flex-wrap:wrap; row-gap:2px; } .shpill { max-width:100%; } }
    @container (max-width:340px) { .shscene { display:none; } .shhead { right:0; } }
    /* Sub-tabs, as the mockups: pills over the tab's card, each icon in its module's tone, the one shown filled */
    .shtop .subtabs { gap:8px; padding:0; overflow-x:auto; flex-wrap:nowrap; scrollbar-width:none; }
    .shtop .subtab { --zc:var(--tone-good); min-height:34px; padding:0 14px; border:1px solid var(--divider-color, rgba(127,127,127,.25)); border-radius:17px;
                     background:var(--card-background-color, #fff); color:var(--primary-text-color); font-size:13px; font-weight:500; white-space:nowrap; gap:6px; --mdc-icon-size:16px; }
    .shtop .subtab:has(.subdot.warn) { --zc:var(--tone-warn); }
    .shtop .subtab:has(.subdot.bad) { --zc:var(--tone-bad); }
    .shtop .subtab:has(.subdot.info) { --zc:var(--info-color, #039be5); }
    .shtop .subtab ha-icon, .shtop .subtab.active ha-icon { color:var(--zc); }
    .shtop .subtab:hover { border-color:color-mix(in srgb, var(--primary-color) 45%, transparent); }
    .shtop .subtab.active { color:var(--primary-text-color); border-color:color-mix(in srgb, var(--primary-color) 45%, transparent);
                            background:color-mix(in srgb, var(--primary-color) 13%, var(--card-background-color, #fff)); }
    .shtop .subdot { width:7px; height:7px; }
    .shscene .sk-blink { animation:sk-blink 1.2s steps(2) infinite; }
    .shscene .sk-glow { animation:sk-glow 2.6s ease-in-out infinite; }
    .shscene .sk-float { animation:sk-float 3.4s ease-in-out infinite; }
    .shscene .sk-drift { animation:sk-drift 9s ease-in-out infinite alternate; }
    .shscene .sk-ride { animation:sk-ride 5s ease-in-out infinite alternate; }
    .shscene .sk-dash { stroke-dasharray:3 4; animation:sk-dash 1.4s linear infinite; }
    .shscene :is(.sk-pulse, .sk-spin, .sk-rev, .sk-fast) { transform-box:fill-box; transform-origin:center; }
    .shscene .sk-pulse { animation:sk-pulse 1.8s ease-in-out infinite; }
    .shscene .sk-spin { animation:sk-spin 8s linear infinite; }
    .shscene .sk-rev { animation:sk-spin 6s linear infinite reverse; }
    .shscene .sk-fast { animation:sk-spin 1.8s linear infinite; }
    .shscene .sk-sway { transform-box:fill-box; transform-origin:50% 0; animation:sk-sway 3.6s ease-in-out infinite; }
    @keyframes sk-blink { 50% { opacity:.25; } }
    @keyframes sk-glow { 50% { opacity:.45; } }
    @keyframes sk-float { 50% { transform:translateY(-3px); } }
    @keyframes sk-drift { to { transform:translateX(10px); } }
    @keyframes sk-ride { to { transform:translateX(5px); } }
    @keyframes sk-dash { to { stroke-dashoffset:-14; } }
    @keyframes sk-pulse { 50% { transform:scale(1.12); } }
    @keyframes sk-spin { to { transform:rotate(360deg); } }
    @keyframes sk-sway { 0%, 100% { transform:rotate(-5deg); } 50% { transform:rotate(5deg); } }
    @media (prefers-reduced-motion: reduce) { .shscene * { animation:none !important; } }
    /* The cards' charter, as the mockups: the tab's header card holds what opens it; tiles and rows are filled and
       rounded (tile B: a round icon, tinted unless all is well), an alert's row tinted and outlined; pill buttons;
       uppercase list titles */
    :host { --sh-sec: color-mix(in srgb, var(--primary-text-color) 6%, var(--card-background-color, #fff)); }
    .shtop .shbody { padding:12px 16px 16px; display:flex; flex-direction:column; gap:12px; }
    /* The tab's buttons to the right of its card, as the mockups */
    .shtop .shbody > .actions { justify-content:flex-end; }
    .tiles { gap:8px; }
    .tile { background:var(--sh-sec); box-shadow:none; border:1px solid transparent; border-radius: 10px; min-height:56px; box-sizing:border-box;
            padding:8px 10px 8px 8px; gap:10px; }
    .tile { padding:10px 12px; }
    .tile .avatar { display:none; }
    .tile:is(.warn, .bad, .info) { background:color-mix(in srgb, var(--tone) 13%, var(--sh-sec)); }
    .tile .who .n b { font-weight:500; }
    .tile:is(.warn, .bad, .info) .who .n b { color:var(--tone-text); }
    .tile .who .s { font-size:12px; }
    ha-card.list { padding:12px 16px 14px; display:flex; flex-direction:column; gap:6px; }
    .list .lhead { padding:0 0 4px; min-height:30px; }
    .lhead .lname { font-size:12px; letter-spacing:.05em; text-transform:uppercase; color:var(--secondary-text-color); }
    .list .item { background:var(--sh-sec); border:1px solid transparent; border-radius:12px; min-height:56px; box-sizing:border-box; padding:8px 10px 8px 8px; gap:10px; }
    .list .item:is(.bad, .warn) { background:color-mix(in srgb, var(--tone) 9%, var(--sh-sec)); border-color:color-mix(in srgb, var(--tone) 22%, transparent); }
    .list .item.link:hover { background:color-mix(in srgb, var(--primary-color) 8%, var(--sh-sec)); }
    .list .item > :is(ha-icon:first-child, input[type='checkbox'] + ha-icon) { width:40px; height:40px; border-radius:50%; display:grid; place-items:center; --mdc-icon-size:22px;
                                        color:var(--tone-text, var(--primary-text-color));
                                        background:color-mix(in srgb, var(--tone, var(--secondary-text-color)) 16%, transparent); }
    .list .item.good > :is(ha-icon:first-child, input[type='checkbox'] + ha-icon) { color:var(--primary-text-color); background:color-mix(in srgb, var(--secondary-text-color) 14%, transparent); }
    .act { min-height:34px; box-sizing:border-box; padding:0 13px; border-radius:18px; }
    .lhead .act { min-height:30px; padding:0 11px; }
    .stprio .stwhere { flex:none; font-size:12px; }
    .rftypes { flex-wrap:wrap; margin:0 0 12px; }
    .scsess { margin-left:28px; }
    .auform { flex-wrap:wrap; margin:0 0 8px; }
    .auform select { font:inherit; min-height:36px; padding:0 10px; border-radius:10px; border:1px solid var(--divider-color); background:var(--card-background-color); color:var(--primary-text-color); max-width:100%; }
    .loask { display:flex; align-items:center; gap:10px; flex-wrap:wrap; margin:0 0 8px; }
    .lobar { margin:0 0 8px; }
    /* House: the plan (floors under a roof, rooms, round marks), the list, the device picked beside */
    .hschoose { cursor:pointer; font:inherit; border:1px solid var(--divider-color); border-radius:50%; width:30px; height:30px; margin-inline-end:8px; background:transparent; color:var(--primary-color); }
    .hschoose[aria-pressed=true] { background:var(--primary-color); color:var(--text-primary-color,white); }
    .hspath { margin:8px 0; padding:12px; border-inline-start:3px solid var(--primary-color); background:var(--secondary-background-color); border-radius:8px; overflow-wrap:anywhere; }
    .hsdep { color:var(--primary-color); background:none; border:0; font:inherit; cursor:pointer; padding:4px 0; text-align:start; overflow-wrap:anywhere; }
    .hsdep ha-icon { --mdc-icon-size:16px; }
    .hstools { flex-wrap:wrap; margin:0 0 8px; } .hstools .bsearch { flex:1; min-width:180px; }
    .hmlayout { display:flex; flex-wrap:wrap; gap:14px; align-items:flex-start; }
    .hmviewport { flex:4 1 540px; min-width:0; overflow:auto; max-height:72vh; border:1px solid var(--divider-color); border-radius:16px; background:radial-gradient(var(--divider-color) 1px, transparent 1px) 0 0/18px 18px; }
    .hmboard { direction:ltr; margin:auto; position:relative; }
    .hmboard svg { position:absolute; inset:0; pointer-events:none; opacity:.85; }
    .hmfloor { position:absolute; left:22px; right:12px; font-size:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .hmroom { position:absolute; width:232px; background:var(--card-background-color); border-radius:14px; box-shadow:inset 0 0 0 1px var(--divider-color); }
    .hmname { padding:9px 12px; display:flex; align-items:center; gap:7px; font-size:13px; --mdc-icon-size:16px; }
    .hmname b { flex:1; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .hmnode { position:absolute; z-index:1; }
    .hmnode .hsdot { border-color:var(--network); border-radius:11px; }
    .hmnode.relay .hsdot { box-shadow:0 0 0 2px var(--network); }
    .hmnode.weak .hsdot { outline:2px dashed var(--tone-warn); outline-offset:2px; }
    .hmnode .hsmark:hover { transform:scale(1.12); }
    .hmstats { flex:1 1 180px; display:grid; grid-template-columns:repeat(auto-fit,minmax(min(158px,100%),1fr)); gap:10px; }
    .hmstat { display:grid; text-align:start; gap:5px; font:inherit; font-size:12px; color:var(--secondary-text-color); background:var(--secondary-background-color); border:0; border-inline-start:4px solid var(--network); border-radius:10px; padding:12px; cursor:pointer; }
    .hmstat b { color:var(--primary-text-color); font-size:14px; }
    .hmstat:hover,.hmstat[aria-pressed=true] { box-shadow:inset 0 0 0 1px var(--network); }
    .hmkey { display:flex; align-items:center; gap:6px; font-size:12px; }
    .hmkey::before { content:''; width:23px; border-top:2px dashed var(--secondary-text-color); }
    .hmkey.neighbor::before { border-top:3px dotted #9671ed; }
    .hmkey.solid::before { border-style:solid none none; }
    .hsbranch { margin-inline-start:calc(var(--level) * clamp(10px,2vw,24px)); border-inline-start:2px solid var(--divider-color); }
    .hsbranch .item { flex-wrap:wrap; }
    .hsbranch .who { flex:1 1 145px; min-width:0; }
    .hsbranch .who .s { white-space:normal; overflow-wrap:anywhere; line-height:1.6; }
    .hsbranch .pill { white-space:normal; }
    .hssegs { display:inline-flex; flex-wrap:wrap; padding:3px; border-radius:12px; background:color-mix(in srgb, var(--secondary-text-color) 12%, transparent); }
    .hsseg { font:inherit; border:0; background:none; color:var(--secondary-text-color); padding:6px 16px; border-radius:9px; cursor:pointer; }
    .hsseg.on { background:var(--card-background-color); color:var(--primary-text-color); font-weight:500; box-shadow:0 1px 2px rgba(0,0,0,.12); }
    .hschips { flex-wrap:wrap; margin:0 0 12px; } .hschipf { font:inherit; font-size:13px; cursor:pointer; border:1px solid var(--divider-color); border-radius:16px; background:none; color:var(--primary-text-color); padding:5px 14px; }
    .hschipf.on { border-color:var(--tone); color:var(--tone); background:color-mix(in srgb, var(--tone) 12%, transparent); font-weight:500; }
    .hsdlg { position:fixed; z-index:1001; left:50%; top:50%; transform:translate(-50%, -50%); width:min(560px, calc(100vw - 32px)); max-height:calc(100vh - 48px);
             display:flex; flex-direction:column; box-sizing:border-box; border-radius:16px; background:var(--card-background-color, #fff); color:var(--primary-text-color); box-shadow:0 12px 40px rgba(0,0,0,.35); }
    .hsdhead { display:flex; align-items:flex-start; gap:12px; padding:18px 18px 10px; } .hsdhead .n { font-size:18px; font-weight:500; } .hsdhead .s { font-size:13px; color:var(--secondary-text-color); }
    .hsdhead .hsdot { width:44px; height:44px; } .hsdhead .hsdot ha-icon { --mdc-icon-size:22px; }
    .hsx { border:0; background:none; color:var(--secondary-text-color); cursor:pointer; padding:6px; border-radius:50%; } .hsx:hover { background:color-mix(in srgb, var(--secondary-text-color) 14%, transparent); }
    .hsdbody { overflow:auto; padding:0 18px 8px; } .hsdfoot { padding:10px 18px 16px; margin:0; border-top:1px solid var(--divider-color); flex-wrap:wrap; }
    .hsprobbox { display:flex; gap:12px; align-items:flex-start; padding:12px 14px; border-radius:12px; font-size:14px; line-height:1.4;
                 background:color-mix(in srgb, var(--tone) 12%, transparent); border:1px solid color-mix(in srgb, var(--tone) 35%, transparent); }
    .hsprobbox > ha-icon { color:var(--tone); flex:none; } .hsprobbox b { color:var(--tone-text, var(--tone)); }
    .hsents { display:flex; flex-direction:column; gap:2px; } .hsent { display:flex; gap:10px; padding:6px 10px; border-radius:8px; font-size:14px; cursor:pointer; }
    .hsent:hover { background:color-mix(in srgb, var(--secondary-text-color) 10%, transparent); } .hsent .hsval { color:var(--secondary-text-color); font-variant-numeric:tabular-nums; }
    .hsent.bad .hsval { color:var(--tone-bad); font-weight:500; }
    @media (max-width: 600px) { .hsdlg { width:calc(100vw - 16px); max-height:calc(100vh - 16px); } }
    /* The device's sheet in the column beside the plan, as the mockup: a card, not a dialog */
    .hsdlg.hsside { position:static; z-index:auto; transform:none; width:auto; max-height:none; border-radius:var(--ha-card-border-radius, 12px);
                    box-shadow:var(--ha-card-box-shadow, none); }
    .hsroof { position:relative; height:72px; margin:0 -10px; }
    .hsroof > svg:first-of-type { position:absolute; inset:0; width:100%; height:100%; display:block; }
    .hsrfill { fill:#d9785a; } .hsrtile { stroke:#e99a7f; stroke-width:3; vector-effect:non-scaling-stroke; fill:none; }
    .hsredge { fill:none; stroke:#b45c40; stroke-width:6; stroke-linejoin:round; vector-effect:non-scaling-stroke; }
    .hschim { position:absolute; left:70%; top:8px; width:26px; height:44px; background:#b9886a; }
    .hschim::before { content:""; position:absolute; left:-4px; right:-4px; top:-6px; height:8px; border-radius:2px; background:#8f6249; }
    .hsrwin { position:absolute; left:50%; top:34px; width:26px; height:26px; transform:translateX(-50%); }
    .hsrwin circle { fill:#fffaf3; stroke:#b45c40; stroke-width:2.5; } .hsrwin path { stroke:#b45c40; stroke-width:2; }
    .hshouse { border:6px solid #c98d5f; border-top-width:0; background:color-mix(in srgb, #c98d5f 14%, var(--card-background-color)); }
    .hsfloor { display:grid; grid-template-columns:120px minmax(0, 1fr); border-top:6px solid #c98d5f; }
    .hsfname { font:inherit; text-align:left; border:0; background:none; color:var(--primary-text-color); cursor:pointer; padding:12px; display:flex; flex-direction:column; justify-content:center; gap:2px; }
    .hsfname .muted { font-size:12px; }
    .hsrooms { display:flex; flex-wrap:wrap; gap:10px; padding:10px; }
    .hsroom { flex:1 1 200px; min-width:0; border-radius:12px; padding:10px 12px; background:var(--card-background-color); border:1px solid var(--divider-color); }
    .hsroom.bad, .hsroom.warn { background:color-mix(in srgb, var(--tone) 8%, var(--card-background-color)); border-color:color-mix(in srgb, var(--tone) 35%, transparent); }
    .hsrhead { display:flex; align-items:center; gap:8px; font-weight:500; } .hsrhead ha-icon { --mdc-icon-size:18px; color:var(--secondary-text-color); }
    .hsprob { font-size:12px; color:var(--tone-text, var(--tone)); margin:4px 0 0; }
    .hsmarks { display:flex; flex-wrap:wrap; gap:8px; margin-top:8px; align-items:center; }
    .hsmark { border:0; background:none; padding:0; cursor:pointer; border-radius:50%; }
    .hsdot { position:relative; flex:none; display:inline-flex; align-items:center; justify-content:center; width:36px; height:36px; border-radius:50%; box-sizing:border-box;
      border:1.5px solid color-mix(in srgb, var(--secondary-text-color) 45%, transparent); background:var(--card-background-color); color:var(--primary-text-color); }
    .hsdot ha-icon { --mdc-icon-size:18px; }
    .hsdot.hub { border:2px solid var(--tone); outline:2px solid color-mix(in srgb, var(--tone) 35%, transparent); outline-offset:2px; color:var(--tone); }
    .hsdot.unreachable { border:2px dashed var(--tone); color:var(--tone); }
    .hsdot.battery { border:2px solid var(--tone); color:var(--tone); background:color-mix(in srgb, var(--tone) 14%, var(--card-background-color)); }
    .hsdot.ignored { border:1.5px dashed var(--secondary-text-color); color:var(--secondary-text-color); }
    .hsdot.disabled { border:1.5px dotted var(--secondary-text-color); color:var(--secondary-text-color); opacity:.75; }
    .hsdot.picked, .hschip.picked .hsdot { background:var(--primary-color); color:var(--text-primary-color, #fff); border-color:var(--primary-color); }
    .hsbadge { position:absolute; top:-5px; right:-5px; width:16px; height:16px; border-radius:50%; font-size:11px; font-weight:700; line-height:16px; text-align:center; color:#fff; background:var(--tone); }
    .hschip { font:inherit; display:inline-flex; align-items:center; gap:8px; cursor:pointer; padding:4px 12px 4px 4px; border-radius:24px; border:1px solid var(--divider-color); background:var(--card-background-color); color:var(--primary-text-color); text-align:left; }
    .hschip .who { display:flex; flex-direction:column; } .hschip .s { font-size:11px; color:var(--secondary-text-color); }
    .hshouse.zoomed { border-top-width:6px; } .hshead { display:flex; justify-content:space-between; gap:8px; margin:0 0 10px; }
    .hsout { margin-top:8px; display:grid; grid-template-columns:120px minmax(0, 1fr); border-radius:0 0 12px 12px; background:color-mix(in srgb, var(--tone-good) 14%, var(--card-background-color)); }
    .hsout.zoomed { display:block; border-radius:12px; }
    .hsnone { margin-top:14px; display:flex; align-items:center; gap:10px; flex-wrap:wrap; border:2px dashed var(--divider-color); border-radius:12px; padding:8px 12px; }
    .hsnone > ha-icon { color:var(--secondary-text-color); --mdc-icon-size:20px; } .hsnonehint { font-size:13px; min-width:0; }
    .hslegend { display:flex; flex-wrap:wrap; gap:14px; margin-top:14px; font-size:13px; } .hsleg { display:inline-flex; align-items:center; gap:6px; }
    .hsleg .hsdot { width:28px; height:28px; } .hsleg .hsdot ha-icon { --mdc-icon-size:14px; }
    .hstitle { font-size:12px; font-weight:500; letter-spacing:.06em; text-transform:uppercase; color:var(--secondary-text-color); margin:14px 0 6px; }
    .hschain { display:flex; flex-direction:column; gap:6px; } .hsstep { display:flex; align-items:center; gap:10px; } .hsstep .s { font-size:12px; color:var(--secondary-text-color); }
    .hsstep.me .n { font-weight:600; } .hsdown { margin-top:12px; display:flex; gap:8px; align-items:flex-start; padding:10px 12px; border-radius:12px; font-size:13px; line-height:1.4; background:color-mix(in srgb, var(--tone) 12%, transparent); border:1px solid color-mix(in srgb, var(--tone) 35%, transparent); }
    .hsimpact { margin-top:10px; padding:10px; background:var(--secondary-background-color); border-radius:12px; overflow-wrap:anywhere; }
    .hsimpact .actions { flex-wrap:wrap; gap:6px; }
    .hsdbody .hschipf { max-width:100%; white-space:normal; overflow-wrap:anywhere; }
    .hsdown ha-icon { --mdc-icon-size:18px; color:var(--tone); flex:none; }
    .hsbar { flex-wrap:wrap; margin:0 0 8px; } .hscheck { display:inline-flex; align-items:center; gap:6px; }
    .hsgroup { display:flex; justify-content:space-between; padding:12px 4px 4px; border-bottom:2px solid #c98d5f; margin-bottom:6px; }
    .hsrow .who { cursor:pointer; } .hsput { font:inherit; font-size:14px; min-height:34px; padding:0 10px; border-radius:17px; border:1px solid var(--divider-color); background:var(--card-background-color); color:var(--primary-text-color); max-width:180px; }
    .hsinvbar { gap:4px; align-items:center; } .hsinvbar .act { min-width:34px; padding:0 8px; }
    .hsinvedit { padding:6px 8px; border-radius:12px; background:var(--secondary-background-color); margin-bottom:8px; }
    .hsinvwrap { width:100%; overflow:auto; border:1px solid var(--divider-color); border-radius:12px; background:var(--card-background-color); max-height:72vh; }
    .hsinvwrap.editing.print { border-color:color-mix(in srgb, var(--primary-color) 45%, var(--divider-color)); }
    table.hsinv { width:max-content; min-width:100%; border-collapse:collapse; font-size:13px; line-height:1.3; table-layout:fixed; }
    table.hsinv th, table.hsinv td { padding:7px 9px; border-bottom:1px solid var(--divider-color); text-align:left; vertical-align:middle; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; position:relative; }
    .hsinvwrap.wide table.hsinv th, .hsinvwrap.wide table.hsinv td { padding:4px 7px; font-size:12px; }
    table.hsinv thead th { position:sticky; top:0; z-index:2; background:var(--secondary-background-color); font-size:12px; font-weight:600; color:var(--secondary-text-color); cursor:pointer; user-select:none; }
    table.hsinv thead th ha-icon { --mdc-icon-size:16px; vertical-align:middle; }
    table.hsinv tbody tr:hover td { background:color-mix(in srgb, var(--primary-color) 6%, transparent); }
    table.hsinv a { color:var(--primary-color); text-decoration:none; } table.hsinv a:hover { text-decoration:underline; }
    table.hsinv a.stale { opacity:.65; font-style:italic; }
    table.hsinv td.dim, table.hsinv th.dim { opacity:.4; }
    table.hsinv td.blur { color:transparent; text-shadow:0 0 7px var(--primary-text-color); user-select:none; }
    table.hsinv th.editing { vertical-align:top; cursor:grab; white-space:normal; padding-right:12px; }
    .cfgl { display:block; margin-bottom:4px; color:var(--primary-text-color); }
    .cfgbox { display:flex; flex-direction:column; gap:4px; }
    .cfgc { display:flex; align-items:center; gap:3px; } .cfgc input { accent-color:var(--primary-color); }
    .cfgc button { appearance:none; border:1px solid var(--divider-color); background:var(--card-background-color); color:var(--primary-text-color); border-radius:4px; padding:1px 5px; font-size:10px; cursor:pointer; }
    .cfgbox input[type='text'] { width:100%; min-width:54px; box-sizing:border-box; font:inherit; font-size:11px; padding:2px 5px; border-radius:6px; border:1px solid var(--divider-color); background:var(--card-background-color); color:var(--primary-text-color); }
    .grip { position:absolute; top:0; right:0; bottom:0; width:7px; cursor:col-resize; } .grip:hover { background:color-mix(in srgb, var(--primary-color) 35%, transparent); }
    .hsled { display:inline-block; width:9px; height:9px; border-radius:50%; background:var(--secondary-text-color); }
    .hsled.on { background:var(--tone-good); box-shadow:0 0 0 2px color-mix(in srgb, var(--tone-good) 22%, transparent); } .hsled.off { background:var(--tone-bad); }
    .hsinvbtn { appearance:none; border:0; background:none; padding:2px 4px; margin:0; font:inherit; color:inherit; cursor:pointer; display:inline-flex; align-items:center; gap:3px; border-radius:6px; vertical-align:middle; text-decoration:none; max-width:100%; }
    .hsinvbtn:hover { background:color-mix(in srgb, var(--primary-color) 12%, transparent); }
    .hsinvbtn ha-icon { --mdc-icon-size:16px; }
    .hsinvbtn.mono { font-family:ui-monospace, SFMono-Regular, Menlo, monospace; font-size:12px; }
    .hsinvbtn.good { color:var(--tone-good); } .hsinvbtn.bad { color:var(--tone-bad); } .hsinvbtn.warn { color:var(--tone-warn); } .hsinvbtn.info { color:var(--primary-color); } .hsinvbtn.muted { color:var(--secondary-text-color); opacity:.7; }
    .hsinvbtn.hv { opacity:.25; transition:opacity .15s; } tr:hover .hsinvbtn.hv, .hsinvbtn.hv.warn { opacity:1; }
    .hstxt { font-weight:500; font-variant-numeric:tabular-nums; }
    .hstxt.good { color:var(--tone-good); } .hstxt.warn { color:var(--tone-warn); } .hstxt.bad { color:var(--tone-bad); }
    .hsthumb { width:26px; height:26px; object-fit:cover; border-radius:4px; vertical-align:middle; border:1px solid var(--divider-color); }
    .hsnote { display:inline-block; max-width:160px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:12px; color:var(--secondary-text-color); }
    .hsnotearea { width:100%; box-sizing:border-box; font:inherit; font-size:14px; padding:10px 12px; border-radius:12px; border:1px solid var(--divider-color); background:var(--card-background-color); color:var(--primary-text-color); resize:vertical; }
    .hsgal { display:grid; grid-template-columns:repeat(auto-fill, minmax(110px, 1fr)); gap:10px; margin-bottom:10px; }
    .hsgalitem { position:relative; aspect-ratio:1; border-radius:10px; overflow:hidden; border:1px solid var(--divider-color); background:var(--secondary-background-color); }
    .hsgalitem img { width:100%; height:100%; object-fit:cover; display:block; }
    .hsgalitem .hsx { position:absolute; top:4px; right:4px; width:24px; height:24px; border-radius:50%; background:rgba(0,0,0,.6); color:#fff; border:0; display:grid; place-items:center; cursor:pointer; }
    .hsiprow { margin-top:4px; border-radius:10px; } .hskid { padding-left:16px; color:var(--secondary-text-color); }
    @media (max-width: 600px) { .hsfloor, .hsout { grid-template-columns:minmax(0, 1fr); } .hsfname { flex-direction:row; justify-content:space-between; } }
    .list .item > input[type='checkbox'] { width:20px; height:20px; flex:none; accent-color:var(--primary-color); }
    .stgain { flex:none; font-size:13px; font-weight:500; padding:3px 9px; border-radius:10px; color:var(--success-color, #2e7d32); background:color-mix(in srgb, var(--success-color, #2e7d32) 14%, transparent); white-space:nowrap; }
    /* Status, as its mockup: the score card and the areas to handle first, beside them what System Hub did and what
       runs; under them one card per group, its score as a bar and a line per area */
    .stcols { display:grid; grid-template-columns:minmax(0, 1fr) 340px; gap:16px; align-items:start; }
    .stmain, .stside { display:flex; flex-direction:column; gap:16px; min-width:0; }
    .stscore { display:flex; align-items:center; gap:20px; padding:16px 20px; }
    .string { flex:none; width:112px; height:112px; }
    .sttrack { fill:none; stroke:var(--sh-sec); stroke-width:10; }
    .starc { fill:none; stroke:var(--tone); stroke-width:10; stroke-linecap:round; }
    .stnum { font-size:28px; font-weight:500; text-anchor:middle; fill:var(--tone-text, var(--tone)); }
    .stof { font-size:11px; text-anchor:middle; fill:var(--secondary-text-color); }
    .stsbody { flex:1; min-width:0; display:flex; flex-direction:column; gap:10px; }
    .ststitle { font-size:20px; font-weight:500; line-height:1.3; }
    .stpills { display:flex; flex-wrap:wrap; gap:6px; }
    .stpills .pill { font-size:12px; padding:3px 10px; background:color-mix(in srgb, var(--tone) 16%, transparent); }
    .stsbody .actions { margin:0; }
    .stcap { display:flex; align-items:center; gap:12px; flex-wrap:wrap; padding:8px 12px; border-radius:10px; font-size:13px; color:var(--primary-text-color); background:color-mix(in srgb, var(--tone) 13%, var(--sh-sec)); border:1px solid color-mix(in srgb, var(--tone) 28%, transparent); }
    .stcap > ha-icon { color:var(--tone); flex:none; --mdc-icon-size:18px; }
    .stprio .act { flex:none; }
    .sttl { position:relative; padding-left:18px; display:flex; flex-direction:column; gap:10px; font-size:13px; line-height:1.4; }
    .sttl::before { content:""; position:absolute; left:4px; top:6px; bottom:6px; width:2px; background:var(--divider-color, rgba(127,127,127,.2)); }
    .sttlitem { position:relative; }
    .sttlitem::before { content:""; position:absolute; left:-18px; top:4px; width:10px; height:10px; border-radius:50%; background:var(--tone); }
    .sttlitem b { font-weight:500; font-variant-numeric:tabular-nums; }
    .stside .lname { white-space:nowrap; }
    /* A module's settings beside its tab, read only */
    .msrow { display:flex; justify-content:space-between; gap:10px; padding:6px 0; border-top:1px solid var(--divider-color, rgba(127,127,127,.15)); font-size:13px; }
    .msrow:first-of-type { border-top:0; } .msrow b { font-weight:500; text-align:right; overflow-wrap:anywhere; }
    .mscard .actions { margin-top:6px; }
    /* Containers: the Supervisor's plugins in one row, a chip each with its version and memory */
    .ctchips { display:grid; grid-template-columns:repeat(auto-fill, minmax(150px, 1fr)); gap:6px; width:100%; }
    .ctchip { padding:7px 10px; border-radius:9px; background:color-mix(in srgb, var(--secondary-text-color) 9%, transparent); min-width:0; }
    .ctchip.warn { background:color-mix(in srgb, var(--tone-warn) 16%, transparent); color:var(--tone-text); }
    .ctchip .n { font-size:13px; font-weight:500; } .ctchip .s { font-size:11.5px; color:var(--secondary-text-color); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .item.ctgroup { flex-wrap:wrap; }
    .strunrow { font-size:13px; line-height:1.5; }
    .strunrow b { font-weight:500; }
    .stgroups { display:grid; grid-template-columns:repeat(auto-fit, minmax(190px, 1fr)); gap:12px; align-items:start; margin-top:16px; }
    .stgroup { padding:12px 14px; display:flex; flex-direction:column; }
    .stgroup .stsec { display:flex; align-items:center; gap:8px; margin:0; font-size:14px; font-weight:500; letter-spacing:0; text-transform:none; color:var(--primary-text-color); white-space:nowrap; min-width:0; }
    .stgname { min-width:0; overflow:hidden; text-overflow:ellipsis; }
    .stgscore { margin-left:auto; flex:none; font-size:12px; font-weight:600; padding:2px 8px; border-radius:10px; color:var(--tone-text, var(--tone)); background:color-mix(in srgb, var(--tone) 14%, transparent); font-variant-numeric:tabular-nums; }
    .stgscore small { font-size:10px; font-weight:400; opacity:.75; margin-left:1px; }
    .stbar { height:5px; border-radius:3px; background:var(--sh-sec); margin:8px 0 4px; overflow:hidden; }
    .stbar > span { display:block; height:100%; border-radius:3px; background:var(--tone); }
    .stline { display:flex; align-items:flex-start; gap:8px; width:100%; padding:7px 0; border:0; border-top:1px solid var(--divider-color, rgba(127,127,127,.15)); background:none;
              font:inherit; color:var(--primary-text-color); text-align:left; cursor:pointer; }
    .stline:first-of-type { border-top:0; }
    .stline:hover .stname { color:var(--primary-color); }
    .stline:focus-visible { outline:2px solid var(--primary-color); outline-offset:2px; border-radius:6px; }
    .stldot { flex:none; width:8px; height:8px; margin-top:5px; border-radius:50%; background:var(--tone); }
    .sttxt { flex:1; min-width:0; display:flex; flex-direction:column; gap:1px; }
    .stline .stname { font-size:13px; font-weight:500; line-height:1.3; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .stline .stval { font-size:12px; line-height:1.3; color:var(--tone-text, var(--primary-text-color)); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .stline.good .stval { color:var(--secondary-text-color); }
    .stline .stdet { font-size:12px; line-height:1.3; color:var(--secondary-text-color); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .shsplit { display:grid; grid-template-columns:minmax(0, 1fr) 340px; gap:16px; align-items:start; }
    .shsmain, .shsside { display:flex; flex-direction:column; gap:16px; min-width:0; }
    .shsside .list .item { flex-wrap:wrap; row-gap:6px; }
    .shsside .list .item > .who { flex:1 1 60%; }
    .shsside .list .item > .who > :is(.n, .s) { white-space:normal; overflow-wrap:anywhere; }
    @media (max-width: 1000px) { .stcols, .shsplit { grid-template-columns:minmax(0, 1fr); } }
    @media (max-width: 600px) { .stscore { gap:14px; padding:14px; } .string { width:84px; height:84px; } .ststitle { font-size:17px; } }
    .shdots { display:inline-flex; gap:4px; margin-left:10px; vertical-align:middle; }
    .shdot { width:7px; height:7px; border-radius:50%; background:var(--tone); }
    /* Updates: kept as tiles, filled and rounded, each group in its card under an uppercase title */
    .mksec { padding:12px 16px 14px; display:flex; flex-direction:column; gap:10px; }
    .mksec > h2.stsec { margin:0; min-height:30px; display:flex; align-items:center; }
    .mksec .mkgrid { gap:8px; }
    .mksec .mkcard, .mksec .mkhead { background:var(--sh-sec); box-shadow:none; border:1px solid transparent; border-radius:12px; }
    .mksec .mkhead { padding:10px 12px; }
    .mksec .mkcard { padding:12px; }
    .mksec .mkcard.link:hover { background:color-mix(in srgb, var(--primary-color) 8%, var(--sh-sec)); }
    div.mklogo:not(.mkproj) { border-radius:50%; }
    /* System: the rings as tiles, the charts' titles as the sections' */
    .ring { background:var(--sh-sec); box-shadow:none; border:1px solid transparent; border-radius:12px; }
    .ctitle { font-size:12px; font-weight:500; letter-spacing:.05em; text-transform:uppercase; color:var(--secondary-text-color); }
    /* As the mockups: the page as wide, the rows and tiles denser, the status pills with their dot, two columns */
    main { max-width:1180px; }
    .list .item { min-height:48px; }
    .list .item .who .n { font-size:13.5px; font-weight:500; }
    .list .item .who .s { font-size:12px; }
    .tile .who .n { font-size:20px; font-weight:500; line-height:26px; }
    .tile .who .n b { font-size:20px; }
    .tile .who .s { font-size:12px; }
    .pill { display:inline-flex; align-items:center; gap:4px; padding:1px 8px; line-height:16px; }
    .pill::before { content:""; width:6px; height:6px; border-radius:50%; flex:none; background:var(--tone, var(--secondary-text-color)); }
    .shzooms { position:absolute; z-index:2; top:5px; right:5px; display:flex; gap:5px; }
    .shzoom { appearance:none; border:0; padding:0; cursor:pointer; width:24px; height:24px; border-radius:50%; display:grid; place-items:center;
              --mdc-icon-size:16px; color:#33506b; background:rgba(255,255,255,.55); box-shadow:inset 0 0 0 1px rgba(255,255,255,.7); }
    .shzoom:hover { background:rgba(255,255,255,.75); }
    .night .shzoom { color:#fff; background:rgba(255,255,255,.12); box-shadow:inset 0 0 0 1px rgba(255,255,255,.2); }
    ha-card.block > h2 { font-size:12px; font-weight:500; letter-spacing:.05em; text-transform:uppercase; color:var(--secondary-text-color); }
    /* Settings → YAML: the document in a monospace editor */
    .ymtext { width:100%; min-height:520px; box-sizing:border-box; padding:10px 12px; border-radius:10px; border:1px solid var(--divider-color, rgba(127,127,127,.25));
              background:var(--sh-sec); color:var(--primary-text-color); font:13px/1.55 var(--code-font-family, ui-monospace, monospace); tab-size:2; resize:vertical; white-space:pre; }
    .ymtext:focus { outline:2px solid var(--primary-color); outline-offset:-1px; }
    /* Settings, as its mockup: a card per group, two by two, its modules as filled rows */
    ha-card.block.cfg { background:none; box-shadow:none; border:0; padding:0; }
    .cfggrid { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:16px; align-items:start; margin-top:10px; }
    .cfgcard { background:var(--card-background-color, #fff); border:1px solid var(--divider-color, rgba(127,127,127,.15)); border-radius:var(--ha-card-border-radius, 12px);
               padding:12px 16px 14px; display:flex; flex-direction:column; gap:6px; min-width:0; }
    .cfgcard .cfggroup { display:flex; align-items:center; gap:6px; padding:0; min-height:30px; --mdc-icon-size:16px; }
    .cfgcard .cfggroup .icon-btn { --mdc-icon-size:18px; }
    .cfgcard .cfglist { gap:6px; }
    /* Settings → Display: the hint on as many lines as it needs, the choices under the row */
    .cfgcard .cfgrow.cfgdisplay .who .s { white-space:normal; }
    .cfgsegs { align-self:flex-start; margin-left:4px; }
    .scsegs { flex-wrap:wrap; --mdc-icon-size:16px; }
    .cfgcard .cfgrow { border:0; padding:6px 10px 6px 4px; border-radius:12px; background:var(--sh-sec); align-items:center; }
    .cfgcard .cfgrow > ha-icon { width:40px; height:40px; border-radius:50%; display:grid; place-items:center; --mdc-icon-size:22px; flex:none;
                                 color:var(--primary-color); background:color-mix(in srgb, var(--primary-color) 14%, transparent); }
    .cfgcard .cfgrow.off > ha-icon { color:var(--secondary-text-color); background:color-mix(in srgb, var(--secondary-text-color) 14%, transparent); }
    .cfgcard .cfgrow .who .n { font-size:13.5px; font-weight:500; }
    .cfgcard .cfgrow .who .s { font-size:12px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .cfgcard .cfgrow.open { margin:0; background:color-mix(in srgb, var(--primary-color) 8%, var(--sh-sec)); }
    .cfgcard .cfgbody { padding:8px 4px 12px; }
    .cfgcard:has(.cfgrow.open) { grid-column:1 / -1; }
    @media (max-width:900px) { .cfggrid { grid-template-columns:minmax(0, 1fr); } }
    /* Logs, as its mockup: the integration's name as is beside its round icon, each message in its box */
    .lggroup .lhead > ha-icon { width:40px; height:40px; border-radius:50%; display:grid; place-items:center; --mdc-icon-size:22px; flex:none;
                                color:var(--tone-text); background:color-mix(in srgb, var(--tone) 16%, transparent); }
    .lggroup .lhead .lname { font-family:var(--code-font-family, monospace); font-size:14px; letter-spacing:0; text-transform:none; color:var(--primary-text-color); }
    .lggroup .lgentry { border-top:0; padding:0; gap:6px; }
    .lgtop { display:flex; align-items:center; gap:8px; min-width:0; }
    .lgtop .s { flex:1; min-width:0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .lggroup .lgmsg { background:var(--sh-sec); border-radius:10px; padding:8px 10px; font-size:12.5px; }
    .who .s.mono { font-size:12px; }
    .item .side.fixed + .pill { margin-left:4px; }
    /* One look for the controls of every tab, as the mockups: segmented choices on a filled track, the one picked
       raised on the card's background; search fields and lists filled pills; round icon buttons */
    .btabs, .segs { display:inline-flex; gap:4px; padding:3px; border-radius:12px; background:var(--sh-sec); overflow:visible; }
    .btab, .seg { padding:6px 10px; border-radius:9px; font-size:12.5px; font-weight:500; color:var(--secondary-text-color); background:none; }
    .btab.on, .seg.active { background:var(--card-background-color, #fff); color:var(--primary-text-color); box-shadow:0 1px 3px rgba(0, 0, 0, .15); }
    .box { border:0; border-radius:18px; background:var(--sh-sec); min-height:34px; padding:0 4px 0 12px; box-sizing:border-box; --mdc-icon-size:18px; color:var(--secondary-text-color); }
    .box:focus-within { box-shadow:inset 0 0 0 2px var(--primary-color); }
    .box input { font-size:13px; padding:6px 8px; color:var(--primary-text-color); }
    .ofilters select { border:0; border-radius:18px; background:var(--sh-sec); padding:7px 12px; font-size:13px; min-height:34px; }
    .icon-btn { border-radius:50%; }
    .icon-btn:hover:not([disabled]) { background:color-mix(in srgb, var(--secondary-text-color) 16%, transparent); color:var(--primary-text-color); }
    .shtop .shbody .msg { font-size:12px; }
    .bgroup .ghead .gname { font-size:12px; font-weight:500; letter-spacing:.05em; text-transform:uppercase; color:var(--secondary-text-color); }
    .bgroup .ghead { --mdc-icon-size:16px; color:var(--secondary-text-color); min-height:30px; }
    /* The round icons in their tone itself, as the mockups (the text keeps its readable shade) */
    .list .item:is(.bad, .warn, .info) > :is(ha-icon:first-child, input[type='checkbox'] + ha-icon), .tile:is(.bad, .warn, .info) .avatar,
    .lggroup .lhead > ha-icon { color:var(--tone); }
    /* Settings: its title and how to order the tabs are in the banner */
    ha-card.block.cfg > h2, ha-card.block.cfg > .msg { display:none; }
    ha-card.block.cfg .cfggrid { margin-top:0; }
    /* Database, as its mockup: the checkbox then the bar beside the name, the counts small at the right */
    .tiles { grid-template-columns:repeat(auto-fit, minmax(170px, 1fr)); }
    .list .item.dbrow > ha-icon:first-child { width:auto; height:auto; background:none; --mdc-icon-size:20px; color:var(--secondary-text-color); }
    .dbrow.on > ha-icon:first-child { color:var(--primary-color); }
    :is(.dbrow, .dbtable) .who { display:grid; grid-template-columns:minmax(0, 1fr) minmax(80px, 38%); column-gap:16px; align-items:center; }
    :is(.dbrow, .dbtable) .who > :not(.dbbar) { grid-column:1; }
    :is(.dbrow, .dbtable) .who .dbbar { grid-column:2; grid-row:1 / span 2; margin:0; }
    .dbcount { font-size:12px; color:var(--secondary-text-color); min-width:64px; }
    .dbcount b { font-size:13px; font-weight:500; color:var(--primary-text-color); }
    .dbents { border-left:0; margin-left:28px; display:flex; flex-direction:column; gap:6px; }
    .dbdev { gap:6px; padding-right:0; border-radius:12px; }
    .dbdev.on { background:none; }
    .dbtable { padding-right:10px; }
    .dbtable .who .n { font-family:var(--code-font-family, monospace); font-size:13px; }
    /* System's rings, as its mockup: a compact 64 px ring, the name under it, the last 24 hours as a thin line below */
    .ring { padding:12px 10px 34px; gap:4px; }
    .ring .gauge { width:64px; height:64px; }
    .ring .gauge circle { stroke-width:8; }
    .ring .rv { top:12px; height:64px; }
    .ring .rv b { font-size:16px; }
    .ring .rv span { font-size:10px; margin-top:3px; }
    .ring .rl { font-size:13.5px; }
    .ring .behind { height:30px; }
    .ring .behind polygon { opacity:.08; }
    /* Logs, as its mockup: one row per integration (its name, the first message's count, time and logger, its pills,
       Reload and Ignore), the message in its box under it */
    .lggroup { padding:8px 10px 10px; gap:8px; }
    .lggroup .lgrow { background:none; border:0; padding:0; min-height:48px; }
    .lggroup .lgrow:is(.bad, .warn) { background:none; border:0; }
    .lggroup .lgname { font-family:var(--code-font-family, monospace); font-size:13.5px; }
    .lggroup .lgentry { margin-left:0; }
    .lggroup .lgrow .act { min-height:32px; }
    /* <ha-icon> is an inline element whose icon sits on the line's middle: as a box of its own, it is centred in its
       round badge instead of riding a few pixels high */
    ha-icon { display:inline-flex; align-items:center; justify-content:center; flex:none; line-height:0; }
    @media (max-width:900px) { .stgroups { grid-template-columns:repeat(2, minmax(0, 1fr)); } .stkpis { grid-template-columns:repeat(3, minmax(0, 1fr)); } }
    @media (max-width:600px) { .stgroups { grid-template-columns:minmax(0, 1fr); } .stkpis { grid-template-columns:repeat(2, minmax(0, 1fr)); } .shdots { display:none; } }
`;

export var SH_BANNER_METHODS = {
  // The header of the tab shown: the module's status (its Status area) as its pill and subtitle, and the sub-tabs
  // of its group under it. `over` draws another tab's, or another title, pill, subtitle and corner buttons on it (the
  // diff viewer's header is Versioning's)
  _banner(over = {}) {
    if (!this._state?.loaded) return '';
    // A sub-tab (a module's section): its own name, status and scene
    var shown = over.tab || this._tab;
    var tab = shTabBase(shown);
    var section = Boolean(SH_SUBTABS[tab]);
    var night = Boolean(this._hass?.themes?.darkMode);
    var tone = 'good';
    var pill = '';
    var sub = '';
    var extra = {};
    var statusTitle = '';
    var dots = '';
    if (tab === 'status') {
      var { areas, counts, score, tone: ringTone } = this._stTone();
      var points = counts.bad + counts.warn + counts.info;
      tone = ringTone;
      // As its mockup: the points to check as the title, the critical and to-watch counts as the pill, Home Assistant's
      // version and uptime then one dot per area under it
      statusTitle = points ? this._t(points === 1 ? 'st_point' : 'st_points', { n: points }) : this._t('st_all_good');
      pill = [
        ['bad', 'st_n_bad'],
        ['warn', 'st_n_warn'],
      ]
        .filter(([t]) => counts[t])
        .map(([t, key]) => this._t(key, { n: counts[t] }))
        .join(' · ');
      if (!pill) pill = `${score} / 100`;
      sub = this._stMeta().join(' · ');
      dots = areas.map(([t, [areaTone]]) => `<span class="shdot ${areaTone}" title="${shEsc(this._tabName(t))}"></span>`).join('');
      // The worst tone of each group of modules: the lines of the screen
      var worst = (list) => (list.includes('bad') ? 'bad' : list.includes('warn') ? 'warn' : list.includes('info') ? 'info' : 'good');
      extra = { score, groups: Object.keys(SH_GROUPS).map((g) => worst(areas.filter(([t]) => shGroupOf(t) === g).map(([, a]) => a[0]))) };
    } else if (tab === 'settings') {
      // As its mockup: the modules turned on out of all of them as the pill, how to order them as the subtitle
      tone = 'idle';
      var all = Object.keys(SH_MODULE_ICONS).filter((t) => t !== 'status' && t !== 'settings' && t !== 'yaml');
      var on = all.filter((t) => t === 'system' || (this._state.modules || []).includes(t));
      pill = `${on.length} / ${all.length} · ${this._t('modules_tabs')}`;
      sub = this._t('set_sub');
    } else if (tab === 'yaml') {
      // The YAML tab: whether the document is as saved, checked or edited, in the settings' room
      tone = 'idle';
      pill = this._ymPill();
      sub = this._t('ym_sub');
    } else if (tab === 'outages') {
      [tone, pill, sub] = this._ouArea() || [tone, pill, sub];
    } else if (section) {
      [tone, pill, sub, extra] = this._scSection(shown) || [tone, pill, sub, extra];
    } else {
      var area = this._stArea(tab);
      if (area) [tone, pill, sub] = area;
      if (tab === 'marketplace') {
        var mk = this._state.marketplace || {};
        // Installs running (the tab's Update all, or the Marketplace's): which one of how many as the pill, the
        // delivery truck at the shelves
        var run = this._updRunNow() || (mk.installing_updates || mk.backing_up ? this._mkRunNow(mk) : null);
        if (run) {
          tone = 'info';
          pill = run.backup ? this._t('mk_backing_up') : this._t('mk_installing', { n: run.n, total: run.total, name: run.name || '' });
        }
        extra = { installing: Boolean(run), count: (mk.list || []).length + (this._state.system_updates?.available || []).length };
      }
      extra = { ...extra, ...this._sceneExtra(tab, pill) };
    }
    if (tab === 'settings') extra = { modules: all.map((t) => on.includes(t)) };
    var title = over.title || (tab === 'status' ? statusTitle : section ? this._t(`sub_${shown}`) : this._tabName(tab));
    if (over.pill !== undefined) pill = over.pill;
    if (over.sub !== undefined) sub = over.sub;
    var buttons = over.buttons ?? `<button class="shzoom" data-action="reload" title="${shEsc(this._t('refresh'))}" aria-label="${shEsc(this._t('refresh'))}"><ha-icon icon="mdi:refresh"></ha-icon></button>`;
    var scene = shScene(section ? shown : tab, tone, night, extra, over.tab ? 'd' : 'p');
    return `<div class="shbanner ${tone}${night ? ' night' : ''}" style="--sh-wall:${scene.wall}">
      <svg class="shback" width="2700" height="90" viewBox="-1800 0 2700 90" aria-hidden="true" focusable="false">${scene.back}</svg><div class="shveil"></div>
      <svg class="shscene" viewBox="36 0 370 90" preserveAspectRatio="xMaxYMax slice" aria-hidden="true" focusable="false">${scene.front}</svg>
      <div class="shzooms">${buttons}</div>
      <div class="shhead"><span class="shbadge" aria-hidden="true"><ha-icon icon="${(section && SH_SUBTAB_ICONS[shown]) || SH_MODULE_ICONS[tab] || SH_MODULE_ICONS.status}"></ha-icon></span>
        <div class="shtitles"><div class="shtrow"><span class="shtitle">${shEsc(title)}</span>${pill ? `<span class="shpill">${shEsc(pill)}</span>` : ''}</div>
          ${sub || dots ? `<span class="shsub">${shEsc(sub)}${dots ? `<span class="shdots">${dots}</span>` : ''}</span>` : ''}</div></div></div>`;
  },

  // What a module's scene shows of its state: the values of the dials, the counts on the badges, the levels…
  _sceneExtra(tab, pill) {
    var s = this._state;
    if (tab === 'system') {
      var sensors = s.system || [];
      var th = { ...SH_THRESHOLDS, ...(s.thresholds || {}) };
      var read = (key) => shNum(sensors.find((x) => x.key === key)?.state);
      var disks = shDisks(sensors).map((d) => shNum(d.state)).filter((v) => v !== null);
      var gauges = [
        ['cpu', 'CPU', read('processor_use'), ' %'],
        ['ram', 'RAM', read('memory_use_percent'), ' %'],
        ['temperature', '°C', read('processor_temperature'), '°'],
        ['disk', this._t('disk'), disks.length ? Math.max(...disks) : null, ' %'],
      ];
      return {
        gauges: gauges
          .filter(([, , v]) => v !== null)
          .map(([key, label, value, unit]) => ({ label, value, unit, warn: th[key][0], bad: th[key][1], tone: shTone(value, th[key][0], th[key][1]) })),
      };
    }
    if (tab === 'startup') return { text: s.startup?.last?.duration != null ? pill : '' };
    if (tab === 'automations') return { count: s.automations?.failures?.length || s.automations?.linked?.length || 0 };
    if (tab === 'backups') return { failing: Boolean(this._bkSummary?.()?.failing?.length) };
    if (tab === 'purge') {
      var pg = s.purge || {};
      return { count: this._pgSummary?.()?.old || 0, days: pg.max_age ?? 30, errors: pg.last_errors || 0, freed: pg.last_bytes ? shBytes(pg.last_bytes) : '' };
    }
    if (tab === 'git_sync') {
      var git = s.git_sync || {};
      return { branch: git.branch, count: git.changed || git.ahead || git.behind || 0, ahead: git.changed ? 0 : git.ahead || 0 };
    }
    if (tab === 'orphans') {
      var orph = s.orphans || {};
      return { count: orph.broken || (orph.total ?? Object.values(orph.counts || {}).reduce((a, b) => a + b, 0)) || orph.devices || orph.leftovers || 0 };
    }
    if (tab === 'batteries') {
      // Five batteries: the lowest in the middle, the next one at the right, the fullest around them
      var all = (s.batteries?.batteries || [])
        .map((b) => ({ low: Boolean(b.low), level: shNum(b.level) }))
        .map((b) => ({ low: b.low, v: b.level ?? (b.low ? 8 : 90), text: b.level === null ? '' : String(Math.round(b.level)) }))
        .sort((a, b) => Number(b.low) - Number(a.low) || a.v - b.v);
      var high = all.slice(2).reverse();
      return { levels: [high[0], high[1], all[0], high[2], all[1]].filter(Boolean) };
    }
    return {};
  },
};
Object.assign(SystemHubPanel.prototype, SH_BANNER_METHODS);
SystemHubPanel.STYLE += SH_BANNER_STYLE;

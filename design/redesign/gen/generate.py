import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "..", "project") + "/"
HOUSE = open(os.path.join(HERE, "house_block.html")).read()

HELMET = """<helmet>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&amp;family=Roboto+Mono&amp;display=swap">
<style>
body{margin:0;font-family:Roboto,system-ui,sans-serif;color:#212121;-webkit-font-smoothing:antialiased}
.top{height:100px;box-sizing:border-box;background:#f3eee4;border-bottom:10px solid #c8956a;display:flex;align-items:center;gap:14px;padding:0 20px}
.logo{flex:none;width:40px;height:40px;border-radius:50%;background:#fff;display:grid;place-items:center}
.tabs{display:flex;gap:4px;padding:0 12px;background:#fff;border-bottom:1px solid #e0e0e0}button.tab{background:none;border:0;border-bottom:2px solid transparent;font:500 14px Roboto,sans-serif;padding:12px 12px 10px;color:#6b6b6b}button.tab.on{color:#212121;border-bottom-color:#21b7b6}
.card{background:#fff;border:1px solid #e3e3e3;border-radius:12px;padding:16px;box-shadow:0 2px 8px rgba(0,0,0,.06)}
.ch{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#555;margin-bottom:10px}.ch .r{margin-left:auto;font-weight:400;letter-spacing:0;text-transform:none;color:#5a5a5a}
.t{font-size:14px;font-weight:500}.d{font-size:13px;color:#5a5a5a;margin-top:2px;line-height:1.35}.lbl{font-size:13px;color:#5a5a5a}.mono{font-family:'Roboto Mono',ui-monospace,monospace}
.pill{display:inline-flex;align-items:center;gap:5px;height:24px;padding:0 9px;border-radius:12px;font:500 12px Roboto,sans-serif;border:0;box-sizing:border-box;white-space:nowrap}
.btn{flex:none;display:inline-flex;align-items:center;gap:5px;height:32px;padding:0 13px;border-radius:16px;font:500 13px Roboto,sans-serif;border:1px solid #7cc8ec;color:#0f5e86;background:transparent;white-space:nowrap}.ghost{flex:none;display:inline-flex;align-items:center;height:32px;padding:0 12px;border-radius:16px;font:500 13px Roboto,sans-serif;border:1px solid #d6d6d6;color:#555;background:transparent;white-space:nowrap}.dang{border-color:#e38b84;color:#8f251c}
.ic{flex:none;width:30px;height:30px;border-radius:50%;border:0;background:transparent;display:grid;place-items:center;color:#6b6b6b}
.row{display:flex;align-items:center;gap:10px;padding:9px 12px;border-radius:10px;border:1px solid;flex-wrap:wrap}.am{background:#fff6e6;border-color:#f6dcae}.rd{background:#fdeceb;border-color:#f3c4c0}.bl{background:#eaf2fd;border-color:#c6daf8}.wh{background:#fff;border-color:#e3e3e3}
.kp{flex:1 1 130px;min-width:0;padding:10px 12px;border-radius:10px;background:#f2f2f2}.kp b{display:block;font-size:20px;font-weight:500;line-height:26px}.kp small{font-size:12px;color:#5a5a5a}
.why{display:inline-flex;align-items:center;gap:4px;font-size:12px;font-weight:500;padding:2px 8px;border-radius:9px;background:#eef1f4;color:#3c4a57}
.seg{display:inline-flex;gap:2px;padding:2px;border-radius:16px;background:#f0f0f0}.seg button{height:26px;padding:0 10px;border:0;border-radius:13px;background:transparent;font:500 12px Roboto,sans-serif;color:#555}.seg button.on{background:#fff;color:#212121;box-shadow:0 1px 2px rgba(0,0,0,.12)}
.inp{display:inline-block;padding:2px 8px;border:1px solid #cfcfcf;border-radius:8px;font-weight:500;color:#212121;background:#fafafa}
.field{height:32px;box-sizing:border-box;padding:0 12px;border:1px solid #d6d6d6;border-radius:16px;font:13px Roboto,sans-serif;color:#555;background:#fafafa;display:inline-flex;align-items:center}
</style>
</helmet>"""

TONE = {
    "r": ("#fbd9d6", "#8f251c"),
    "a": ("#fde6bf", "#7a4c00"),
    "b": ("#dbe8fb", "#1f5fae"),
    "g": ("#dbefdc", "#245f28"),
    "t": ("#e0f3f3", "#0b5e5d"),
    "n": ("#ececec", "#4f4f4f"),
}
KPT = {
    "r": ("#fdeceb", "#8f251c"),
    "a": ("#fff6e6", "#7a4c00"),
    "b": ("#eaf2fd", "#1f5fae"),
    "g": ("#ebf6ec", "#245f28"),
    "n": ("#f2f2f2", "#212121"),
}
DOTS = [
    "#43a047",
    "#f5a623",
    "#f5a623",
    "#e8553f",
    "#f5a623",
    "#e8553f",
    "#43a047",
    "#f5a623",
    "#e8553f",
    "#f5a623",
    "#43a047",
    "#43a047",
    "#f5a623",
    "#f5a623",
    "#2f6fc4",
]
GROUPS = {
    "Système": ["Ressources", "Hôte", "Conteneurs et processus", "Base de données", "Démarrage"],
    "Sécurité": ["Connexions", "Comptes", "Modules et config", "Sortant"],
    "Fiabilité": ["Journaux", "Sentinelle", "Pannes", "Automatisations", "Configuration"],
    "Maintenance": ["Mises à jour", "Sauvegardes", "Purge", "Versions"],
    "Appareils": ["Appareils muets", "Batteries", "Nettoyage", "Maison"],
    "Réglages": ["Modules", "Notifications", "Prises", "Rapport hebdo", "Affichage"],
    "État": [],
    "YAML": [],
}
SUBK = {
    "Base de données": "1",
    "Démarrage": "1",
    "Connexions": "6",
    "Journaux": "4",
    "Sentinelle": "1",
    "Automatisations": "3",
    "Mises à jour": "7",
    "Versions": "3",
    "Appareils muets": "2",
    "Batteries": "2",
    "Nettoyage": "7",
    "Modules et config": "2",
}
TABS = [
    ("État", ""),
    ("Système", "a2"),
    ("Sécurité", "r1"),
    ("Fiabilité", "r2"),
    ("Maintenance", "a2"),
    ("Appareils", "a3"),
    ("Réglages", ""),
    ("YAML", ""),
]


def pill(c, t, h=""):
    bg, fg = TONE[c]
    return f'<span class="pill" style="background:{bg};color:{fg}{";" + h if h else ""}">{t}</span>'


def header(title, status, sub, icolor):
    st = pill(status[0], "● " + status[1]) if status else ""
    dots = "".join(f'<i style="width:7px;height:7px;border-radius:50%;background:{c}"></i>' for c in DOTS)
    return f"""  <div class="top">
    <div class="logo" style="color:{icolor}"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8z"/><path d="M3 12h4l2-3 3 6 2-3h7"/></svg></div>
    <div style="flex:1;min-width:0">
      <div style="display:flex;align-items:center;gap:10px"><div style="font-size:20px;font-weight:500">{title}</div>{st}<span class="pill" style="background:#fff;border:1px solid #d9cfbd;color:#4f4f4f">YAML · synchronisé</span></div>
      <div style="display:flex;align-items:center;gap:8px;font-size:13px;color:#555;margin-top:3px"><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:560px">{sub}</span><span style="display:inline-flex;gap:3px">{dots}</span></div>
    </div>
    <svg width="250" height="70" viewBox="0 0 250 70" aria-hidden="true"><rect x="10" y="6" width="58" height="48" rx="3" fill="#fff" stroke="#c9b89a"/><rect x="14" y="10" width="50" height="40" fill="#cfe6f7"/><circle cx="52" cy="20" r="6" fill="#f6c33b"/><path d="M14 40 l16-10 14 8 20-12 v24 H14z" fill="#9fcf8f"/><rect x="110" y="10" width="70" height="40" rx="6" fill="#2b3440"/><circle cx="130" cy="30" r="11" fill="none" stroke="#4a5562" stroke-width="4"/><path d="M130 19 a11 11 0 0 1 10 7" fill="none" stroke="#e8553f" stroke-width="4"/><text x="130" y="34" text-anchor="middle" font-size="10" font-family="Roboto" fill="#fff" font-weight="700">39</text><rect x="148" y="22" width="24" height="3" rx="1.5" fill="#e8553f"/><rect x="148" y="29" width="18" height="3" rx="1.5" fill="#f5a623"/><rect x="148" y="36" width="22" height="3" rx="1.5" fill="#43a047"/><rect x="200" y="20" width="22" height="30" rx="3" fill="#fff" stroke="#c9b89a"/><circle cx="211" cy="14" r="6" fill="#e8553f"/></svg>
    <div style="display:flex;gap:6px"><button aria-label="Actualiser" style="width:34px;height:34px;border-radius:50%;border:0;background:rgba(255,255,255,.6);display:grid;place-items:center;color:#33506b"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7"/></svg></button><button aria-label="Réglages du module" style="width:34px;height:34px;border-radius:50%;border:0;background:rgba(255,255,255,.6);display:grid;place-items:center;color:#33506b"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1"/></svg></button></div>
  </div>
"""


def tabs(group):
    out = []
    for n, b in TABS:
        badge = ""
        if b:
            bg, fg = TONE[b[0]]
            badge = f' <span class="pill" style="height:18px;padding:0 6px;font-size:11px;background:{bg};color:{fg}">{b[1:]}</span>'
        out.append(f'<button class="tab{" on" if n == group else ""}">{n}{badge}</button>')
    return '  <div class="tabs">' + "".join(out) + "</div>\n"


def subs(group, name):
    items = GROUPS[group]
    if not items:
        return ""
    o = []
    for n in items:
        on = n == name
        st = "background:#e0f3f3;color:#0b5e5d" if on else "background:transparent;border:1px solid #d6d6d6;color:#555"
        k = SUBK.get(n)
        c = (
            f' <span style="font-size:11px;padding:0 6px;border-radius:8px;background:#fde6bf;color:#7a4c00">{k}</span>'
            if k
            else ""
        )
        o.append(f'<button class="pill" style="height:30px;padding:0 12px;font-size:13px;{st}">{n}{c}</button>')
    return '<div style="display:flex;gap:6px;flex-wrap:wrap">' + "".join(o) + "</div>\n"


def tiles(items, actions=""):
    t = "".join(
        f'<div class="kp" style="background:{KPT[c][0]}"><b style="color:{KPT[c][1]}">{v}</b><small>{l}</small></div>'
        for c, v, l in items
    )
    a = (
        f'<div style="display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end;margin-top:10px">{actions}</div>'
        if actions
        else ""
    )
    return (
        f'<div class="card" style="padding:12px"><div style="display:flex;gap:8px;flex-wrap:wrap">{t}</div>{a}</div>\n'
    )


def card(title, body, r="", bg=""):
    rr = f'<span class="r">{r}</span>' if r else ""
    b = f' style="background:{bg}"' if bg else ""
    return f'<div class="card"{b}><div class="ch">{title}{rr}</div>{body}</div>\n'


def btn(t, k="btn"):
    if k == "d":
        return f'<button class="btn dang">{t}</button>'
    return f'<button class="{k}">{t}</button>'


EYE = '<button class="ic" aria-label="Ignorer"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 3l18 18M10.6 6.1A10 10 0 0 1 22 12a14 14 0 0 1-2.6 3.4M6.6 6.6A14 14 0 0 0 2 12s3.6 7 10 7a9.6 9.6 0 0 0 5.4-1.6M9.9 9.9a3 3 0 0 0 4.2 4.2"/></svg></button>'
OPEN = '<button class="ic" aria-label="Ouvrir"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg></button>'


def row(c, t, d="", *end, extra=""):
    dd = f'<div class="d">{d}</div>' if d else ""
    return f'<div class="row {c}"><div style="flex:1;min-width:200px"><div class="t">{t}</div>{dd}{extra}</div>{"".join(end)}</div>'


def rows(*r):
    return '<div style="display:flex;flex-direction:column;gap:8px">' + "".join(r) + "</div>"


def note(t):
    return f'<div class="lbl" style="margin-top:10px;font-size:12px">{t}</div>'


def bar(w, c):
    return f'<span style="display:inline-block;width:110px;height:6px;border-radius:3px;background:#e6e6e6;vertical-align:middle"><i style="display:block;width:{w}%;height:6px;border-radius:3px;background:{c}"></i></span>'


def sw(on=True):
    return f'<span role="img" aria-label="{"activé" if on else "désactivé"}" style="display:inline-block;position:relative;width:34px;height:20px;border-radius:10px;background:{"#1a9fd6" if on else "#cfcfcf"};vertical-align:middle;flex:none"><i style="position:absolute;top:2px;left:{16 if on else 2}px;width:16px;height:16px;border-radius:50%;background:#fff"></i></span>'


def seg(items, on=0):
    return (
        '<div class="seg">'
        + "".join(f"<button{' class="on"' if i == on else ''}>{x}</button>" for i, x in enumerate(items))
        + "</div>"
    )


def chart(series, h=110, labels=("−24 h", "−18 h", "−12 h", "−6 h", "maintenant"), legend=""):
    lines = "".join(
        f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2" vector-effect="non-scaling-stroke"/>'
        for pts, c in series
    )
    lab = "".join(f"<span>{x}</span>" for x in labels)
    return f'<svg width="100%" height="{h}" viewBox="0 0 300 100" preserveAspectRatio="none" aria-hidden="true" style="display:block;background:linear-gradient(#fff,#fafafa);border-bottom:1px solid #eee">{lines}</svg><div style="display:flex;justify-content:space-between;font-size:11px;color:#6b6b6b;margin-top:4px">{lab}</div>{legend}'


def legend(items):
    return (
        '<div style="display:flex;gap:14px;font-size:12px;margin-top:6px">'
        + "".join(
            f'<span style="display:inline-flex;align-items:center;gap:5px"><i style="width:10px;height:3px;background:{c}"></i>{n}</span>'
            for n, c in items
        )
        + "</div>"
    )


def change(t):
    return card("Ce qui change", f'<div class="d" style="margin-top:0">{t}</div>', bg="#f6f8fa")


def page(group, name, title, status, sub, top, left, right="", two=True):
    body = f'<div style="max-width:1068px;margin:0 auto;padding:16px;display:flex;flex-direction:column;gap:16px">\n{subs(group, name)}{top}'
    if two:
        body += f'<div style="display:flex;gap:16px;align-items:flex-start">\n<div style="flex:1;min-width:0;display:flex;flex-direction:column;gap:16px">\n{left}</div>\n<div style="width:340px;flex:none;display:flex;flex-direction:column;gap:16px">\n{right}</div>\n</div>\n'
    else:
        body += left
    body += "</div>\n"
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>System Hub — {name or group}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
{HELMET}
<div style="width:1100px;min-height:1000px;background:#fafafa;box-sizing:border-box">
{header(title, status, sub, "#d6453a")}{tabs(group)}{body}</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1100,"height":1000}}}}'>
class Component extends DCLogic {{
  renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>
"""


R, O, G, B, GY, V = "#e8553f", "#f5a623", "#43a047", "#2f6fc4", "#9a9a9a", "#8e44ad"
S = {}

# ================= État
items = [
    (
        "rd",
        "6 connexions refusées",
        "185.220.101.42 ×5 · 45.155.205.7 ×1 · 1 module non protégé",
        "Sécurité",
        "+15",
        btn("Bannir", "d"),
    ),
    (
        "rd",
        "Sentinelle : 1 abandon",
        "Prises du salon 2/5 · Imprimante du bureau",
        "Sentinelle",
        "+15",
        btn("Réessayer", "d"),
    ),
    (
        "am",
        "Base de données 1,78 Gio",
        "10 jours · 41 250 états en 24 h · Linky ×23 040",
        "Base de données",
        "+5",
        btn("Voir"),
    ),
    ("am", "Démarrage 48 s", "+7 s · plus lent : matter, freebox · matter 11 s", "Démarrage", "+5", btn("Voir")),
    (
        "am",
        "7 mises à jour",
        "Core 2026.11.1 · Mosquitto 6.5.2 · Prise garage 1.0.24",
        "Mises à jour",
        "+5",
        btn("Mettre à jour"),
    ),
    ("am", "3 fichiers modifiés", "main · 1 à pousser · poussé il y a 11 h", "Versions", "+5", btn("Commiter")),
    (
        "am",
        "2 appareils muets",
        "Capteur cave · Prise garage · 2 au signal faible",
        "Appareils muets",
        "+5",
        btn("Voir"),
    ),
    ("am", "2 piles à remplacer", "Porte d'entrée 8 % · Fuite cuisine 17 %", "Batteries", "+5", btn("Voir")),
    ("bl", "7 entités orphelines", "1 appareil · analysé il y a 15 min", "Nettoyage", "+1", btn("Voir")),
]
todo = rows(
    *[
        row(
            c,
            t,
            d,
            f'<span class="lbl">{m}</span>',
            f'<span class="pill" style="background:#d9efdb;color:#245f28">{p} pts</span>',
            b,
        )
        for c, t, d, m, p, b in items
    ]
)
maint = '<div class="card" style="background:#5b4bc4;border-color:#5b4bc4;color:#fff;display:flex;align-items:center;gap:12px;padding:12px 16px"><div style="flex:1"><div style="font-weight:500">Mode maintenance · jusqu\'à 10:40</div><div style="font-size:13px;opacity:.9">Notifications, rechargements de la Sentinelle et purge de la nuit en pause · « Migration Zigbee »</div></div><button class="ghost" style="color:#fff;border-color:rgba(255,255,255,.6)">+1 h</button><button class="ghost" style="color:#fff;border-color:rgba(255,255,255,.6)">Terminer</button></div>\n'
ring = (
    """<div class="card" style="display:flex;gap:20px;align-items:center">
<svg width="120" height="120" viewBox="0 0 132 132" role="img" aria-label="Santé 39 sur 100, plafonnée à 60"><circle cx="66" cy="66" r="54" fill="none" stroke="#efe7da" stroke-width="12"/><circle cx="66" cy="66" r="54" fill="none" stroke="#f5c36b" stroke-width="12" stroke-dasharray="204 340" transform="rotate(-90 66 66)" opacity=".45"/><circle cx="66" cy="66" r="54" fill="none" stroke="#e8553f" stroke-width="12" stroke-linecap="round" stroke-dasharray="133 340" transform="rotate(-90 66 66)"/><text x="66" y="68" text-anchor="middle" font-size="34" font-weight="500" font-family="Roboto" fill="#8f251c">39</text><text x="66" y="90" text-anchor="middle" font-size="12" font-family="Roboto" fill="#5a5a5a">/ 100</text></svg>
<div style="flex:1;min-width:0"><div style="font-size:20px;font-weight:500">9 points à regarder</div>
<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:6px">"""
    + pill("r", "2 critiques")
    + pill("a", "6 à surveiller")
    + pill("b", "1 info")
    + pill("g", "3 OK")
    + """</div>
<div class="row rd" style="margin-top:10px;padding:7px 12px"><div style="flex:1;font-size:13px"><b>Score plafonné à 60</b> · des mots de passe sont écrits en clair</div><span class="lbl">sans plafond : 39</span></div>
<div style="display:flex;justify-content:flex-end;margin-top:8px">"""
    + btn("Mode maintenance", "ghost")
    + """</div></div></div>
"""
)


def gcard(name, score, color, mods):
    m = "".join(
        f'<div style="display:flex;gap:8px;align-items:flex-start;padding:7px 0;border-top:1px solid #f0f0f0"><i style="flex:none;width:8px;height:8px;margin-top:5px;border-radius:50%;background:{c}"></i><div style="min-width:0"><div style="font-size:13px;font-weight:500">{n}</div><div style="font-size:12px;color:{fg}">{v}</div><div style="font-size:12px;color:#6b6b6b;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{d}</div></div></div>'
        for n, c, v, fg, d in mods
    )
    return f'<div class="card" style="padding:12px 14px"><div style="display:flex;align-items:center;gap:8px"><b style="font-size:14px">{name}</b><span style="margin-left:auto" class="pill">{score}/100</span></div><div style="height:5px;border-radius:3px;background:#eee;margin:6px 0 4px"><div style="width:{score}%;height:5px;border-radius:3px;background:{color}"></div></div>{m}</div>'


AMB, RED, OK = "#7a4c00", "#8f251c", "#5a5a5a"
groups = (
    '<div style="display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px">'
    + "".join(
        [
            gcard(
                "Système",
                90,
                O,
                [
                    ("Ressources", G, "Tout va bien", OK, "CPU 14 % · RAM 48 %"),
                    ("Base de données", O, "1,78 Gio", AMB, "10 jours · 41 250 états"),
                    ("Démarrage", O, "48 s", AMB, "+7 s · matter"),
                ],
            ),
            gcard("Sécurité", 85, R, [("Sécurité", R, "6 connexions refusées", RED, "185.220.101.42 ×5")]),
            gcard(
                "Fiabilité",
                85,
                R,
                [
                    ("Sentinelle", R, "1 abandon", RED, "Prises du salon 2/5"),
                    ("Automatisations", R, "3 en échec", RED, "Porte du garage la nuit"),
                ],
            ),
            gcard(
                "Maintenance",
                90,
                O,
                [
                    ("Mises à jour", O, "7 disponibles", AMB, "Core 2026.11.1"),
                    ("Sauvegardes", G, "il y a 3 h", OK, "prochaine dans 21 h"),
                    ("Purge", G, "24 fichiers, 1,76 Mio", OK, "il y a 6 h · chaque nuit"),
                    ("Versions", O, "3 fichiers modifiés", AMB, "main · 1 à pousser"),
                ],
            ),
            gcard(
                "Appareils",
                89,
                O,
                [
                    ("Appareils muets", O, "2 muets", AMB, "Capteur cave · Prise garage"),
                    ("Batteries", O, "2 à remplacer", AMB, "Porte d'entrée 8 %"),
                    ("Nettoyage", B, "7 entités", "#1f5fae", "1 appareil · il y a 15 min"),
                ],
            ),
        ]
    )
    + "</div>\n"
)
timeline = (
    """<div style="position:relative;padding-left:18px"><div style="position:absolute;left:5px;top:6px;bottom:6px;width:2px;background:#e3e3e3"></div>"""
    + "".join(
        f'<div style="position:relative;padding:4px 0 8px"><i style="position:absolute;left:-17px;top:8px;width:10px;height:10px;border-radius:50%;background:{c}"></i><b style="font-size:13px">{h}</b> <span style="font-size:13px">{t}</span></div>'
        for h, t, c in [
            ("03:15", "Météo rechargée par la Sentinelle, revenue en 40 s", G),
            ("04:00", "Sauvegarde automatique 2026.11.10 · 1,24 Gio", G),
            ("04:30", "Purge : 24 fichiers, 1,76 Mio", G),
            ("08:37", "7 appareils hors ligne derrière la Prise couloir", R),
            ("09:12", "Imprimante du bureau : abandon après 3 essais", R),
        ]
    )
    + "</div>"
)
S["Main"] = page(
    "État",
    "",
    "9 points à regarder",
    ("r", "2 critiques · 6 à surveiller"),
    "Home Assistant 2026.10.4 · OS 16.3 · en ligne depuis 8 j 1 h",
    maint,
    ring + card("À traiter en premier · 9", todo, "les plus de points d'abord"),
    card("Dernières 24 h", timeline, "ce que System Hub a fait")
    + card(
        "En cours",
        '<div style="font-size:13px;line-height:1.6"><b>Débogage</b> ZHA jusqu\'à 10:55 · 1 842 lignes<br><b>Réparation guidée</b> annulable · sensor.cuisine remplacé dans 2 automatisations</div>',
    )
    + card(
        "Suggestion",
        '<div class="t">Exclure sensor.linky_papp du recorder ?</div><div class="d">42 % des écritures de la base.</div><div style="display:flex;gap:6px;margin-top:8px">'
        + btn("Configuration conseillée")
        + btn("Ignorer", "ghost")
        + "</div>",
        bg="#f6f8fa",
    ),
)
S["Main"] = (
    S["Main"].replace(
        "</div>\n</div>\n</div>\n</x-dc>",
        "</div>\n"
        + '<div style="max-width:1068px;margin:0 auto;padding:0 16px 16px">'
        + groups
        + "</div>\n</div>\n</div>\n</x-dc>",
        1,
    )
    if False
    else S["Main"]
)
# put groups after the two columns
S["Main"] = S["Main"].replace(
    '<div style="width:340px;flex:none;display:flex;flex-direction:column;gap:16px">\n'
    + card("Dernières 24 h", timeline, "ce que System Hub a fait"),
    '<div style="width:340px;flex:none;display:flex;flex-direction:column;gap:16px">\n'
    + card("Dernières 24 h", timeline, "ce que System Hub a fait"),
    1,
)
S["Main"] = S["Main"].replace("</div>\n</div>\n</div>\n</x-dc>", "</div>\n" + groups + "</div>\n</div>\n</x-dc>", 1)

# ================= Système
sysbtn = '<button class="ic" aria-label="Notes de version"></button>'
S["Systeme"] = page(
    "Système",
    "Ressources",
    "Ressources",
    ("r", "Disque élevé"),
    "CPU 14 % · RAM 48 % · 52 °C · disque 93 % · plein dans environ 99 jours",
    tiles(
        [
            ("n", "14 %", "CPU"),
            ("n", "48 %", "RAM"),
            ("a", "52 °C", "température"),
            ("n", "38 %", "disque /"),
            ("n", "3 % · 131 Mio", "swap"),
            ("n", "0,42 · 0,37 · 0,31", "charge 1, 5, 15 min"),
            ("n", "18,3 / 4,03 Gio", "reçu / envoyé"),
            ("a", "2026.10.4", "OS · Core 2026.11.1 dispo"),
            ("n", "8 j 1 h", "en ligne"),
            ("n", "192.168.1.20", "adresse IP"),
            ("n", "612 Mo", "base de données"),
            ("n", "il y a 3 h", "dernière sauvegarde"),
            ("n", "dans 21 h", "prochaine sauvegarde"),
            ("n", "1,8 / 0,4 Mo/s", "débit descendant / montant"),
        ],
        btn("Recharger la configuration", "ghost") + btn("Redémarrer Home Assistant", "d"),
    ),
    card(
        "CPU, RAM et température",
        chart(
            [
                (
                    "0,70 20,60 40,72 60,50 80,66 100,58 120,70 140,40 160,62 180,55 200,68 220,52 240,64 260,45 280,60 300,58",
                    B,
                ),
                ("0,52 300,50", V),
                ("0,40 30,38 60,42 90,36 120,40 150,34 180,40 210,36 240,42 270,38 300,40", "#e8743b"),
            ],
            legend=legend([("CPU", B), ("RAM", V), ("Température (°C)", "#e8743b")]),
        ),
        seg(["1 h", "6 h", "24 h", "7 j"], 2),
    )
    + '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px">'
    + card(
        "Réseau",
        chart(
            [
                (
                    "0,80 20,60 40,75 60,40 80,70 100,55 120,78 140,35 160,72 180,50 200,76 220,30 240,70 260,45 280,74 300,40",
                    G,
                ),
                ("0,90 300,88", B),
            ],
            80,
            ("−24 h", "−12 h", "maintenant"),
            legend([("Descendant", G), ("Montant", B)]),
        ),
    )
    + card(
        "Usage des disques",
        chart(
            [("0,10 300,9", R), ("0,20 300,19", V), ("0,62 300,60", "#1a8a7a")],
            80,
            ("−24 h", "−12 h", "maintenant"),
            legend([("/", "#1a8a7a"), ("/media", V), ("/backup", R)]),
        ),
    )
    + "</div>\n"
    + card(
        "Disques",
        rows(
            row("wh", "Disque /", "", bar(38, G), "<b>38 %</b>"),
            row("am", "Disque /media", "", bar(83, O), "<b>83 %</b>"),
            row("rd", "Disque /backup", "", bar(93, R), "<b>93 %</b>"),
        ),
    ),
    card(
        "Prévision du disque",
        rows(
            row(
                "wh",
                "Disque / · 62 %",
                "+2,66 points par semaine",
                pill("a", "plein dans environ 99 jours (17/02/2027)"),
            )
        )
        + note(
            "Une droite tirée sur les 30 derniers jours (statistiques longue durée). Plein sous 30 jours : à surveiller ; sous 7 jours : un problème."
        ),
    )
    + card(
        "Ce qui grossit le plus",
        rows(
            row("wh", "Sauvegardes locales", "11,4 Gio", pill("a", "+620 Mio / semaine")),
            row("wh", "Base de données", "1,78 Gio", pill("a", "+65 Mio / semaine")),
            row("wh", "Médias", "2,6 Gio", pill("n", "+12 Mio / semaine")),
        ),
        "mesuré le 10/11/2026",
    )
    + change(
        "Les tuiles, les graphes et les disques restent ; les deux actions passent dans la carte des tuiles, la prévision dans la colonne."
    ),
)

S["Hote"] = page(
    "Système",
    "Hôte",
    "Hôte",
    ("a", "1 à surveiller"),
    "Ce que remonte le Supervisor · 1 redémarrage en attente",
    tiles(
        [
            ("g", "0", "défaillant ou non supporté"),
            ("a", "1", "problème"),
            ("a", "oui", "redémarrage en attente"),
            ("n", "6 %", "usure du disque"),
        ]
    ),
    card(
        "Ce que remonte le Supervisor",
        rows(
            row(
                "am",
                "Aucune sauvegarde complète récente",
                "Une sauvegarde automatique peut être partielle : la dernière complète date de 9 jours",
                btn("Appliquer : sauvegarde complète"),
                btn("Ignorer", "ghost"),
            ),
            row(
                "am",
                "Redémarrage de l'hôte en attente",
                "demandé par une mise à jour : pris en compte après le redémarrage",
                btn("Redémarrer l'hôte", "d"),
            ),
        ),
    )
    + card(
        "Couverture de la sauvegarde",
        rows(
            row(
                "am",
                "Sauvegarde « Automatic backup 2026.11.10 » incomplète",
                "Manquent : historique (base de données) · dossier SSL",
                pill("a", "Incomplète"),
            )
        )
        + note(
            "Lu dans la dernière sauvegarde : configuration, historique, dossiers share, ssl, media, modules locaux."
        ),
    ),
    card(
        "À surveiller",
        '<div style="font-size:13px;line-height:1.8">'
        + pill("g", "OK")
        + " Pas de sous-tension (alimentation du Raspberry Pi)<br>"
        + pill("g", "OK")
        + " Horloge synchronisée<br>"
        + pill("n", "6 %")
        + " Usure du disque · prévoir un neuf à partir de 75 %</div>",
    )
    + note("Depuis le centre de résolution du Supervisor ; un code inconnu de System Hub est affiché tel quel."),
)

ctr = [
    (
        "rd",
        "Matter Server",
        "app_core_matter_server · ghcr.io/home-assistant/app-matter-server:8.1.0",
        "",
        pill("r", "Devrait tourner"),
    ),
    (
        "wh",
        "Home Assistant Core",
        "homeassistant · …/qemux86-64-homeassistant:2026.11.1",
        "CPU 6 % · RAM 30 % · 1,15 Gio",
        pill("g", "En marche"),
    ),
    (
        "wh",
        "Supervisor",
        "hassio_supervisor · …/amd64-hassio-supervisor",
        "CPU 1 % · RAM 5 % · 210 Mio",
        pill("a", "↑ 2026.11.1") + pill("g", "En marche"),
    ),
    (
        "wh",
        "Audio · CLI · DNS · Multicast · Observer",
        "5 conteneurs du Supervisor",
        "RAM 3 à 22 Mio",
        pill("g", "En marche"),
    ),
    ("wh", "Studio Code Server", "app_a0d7b954_vscode · …/vscode/amd64:5.20.0", "", pill("n", "Arrêté")),
    (
        "wh",
        "Zigbee2MQTT",
        "app_a0d7b954_zigbee2mqtt · …/zigbee2mqtt-amd64:2.6.2",
        "CPU 2 % · RAM 4 % · 164 Mio",
        pill("a", "↑ 2.7.0") + pill("g", "En marche"),
    ),
    (
        "wh",
        "Mosquitto broker",
        "app_core_mosquitto · …/amd64-addon-mosquitto:6.5.1",
        "CPU 0 % · 18 Mio",
        pill("g", "En marche"),
    ),
]
S["Conteneurs"] = page(
    "Système",
    "Conteneurs et processus",
    "Conteneurs et processus",
    ("r", "2 arrêtés"),
    "app_core_matter_server · frigate · 9/11",
    tiles(
        [("a", "9 / 11", "en marche"), ("r", "1", "devrait tourner"), ("n", "maintenant", "dernier contrôle")],
        btn("Actualiser les conteneurs", "ghost"),
    ),
    card(
        "Conteneurs",
        rows(
            *[
                row(
                    c,
                    n,
                    f'<span class="mono" style="font-size:12px">{d}</span>',
                    f'<span class="lbl" style="font-size:12px">{m}</span>' if m else "",
                    '<svg width="70" height="16" aria-hidden="true"><polyline points="0,10 10,8 20,11 30,7 40,9 50,8 60,10 70,8" fill="none" stroke="#43a047" stroke-width="1.5"/></svg>'
                    if m
                    else "",
                    p,
                )
                for c, n, d, m, p in ctr
            ]
        ),
        "9 / 11",
    ),
    card(
        "Processus",
        rows(
            row("rd", "frigate", "", pill("r", "Arrêté")),
            row("wh", "rsync", "", pill("n", "Arrêté (autorisé)")),
            row("wh", "mosquitto", "", pill("g", "En marche")),
            row("wh", "zigbee2mqtt", "", pill("g", "En marche")),
        ),
        "1 arrêté",
    )
    + change(
        "Chaque conteneur garde son image, sa version, sa mise à jour et sa consommation ; les processus suivis restent dessous."
    ),
)

dev = lambda c, n, s, v, p: row(
    c,
    '<span style="display:inline-flex;align-items:center;gap:8px"><input type="checkbox" aria-label="Choisir">'
    + n
    + "</span>",
    s,
    bar(p, B),
    f"<b>{v}</b>",
    f'<span class="lbl">{p} %</span>',
)
S["BaseDeDonnees"] = page(
    "Système",
    "Base de données",
    "Base de données",
    ("a", "1,78 Gio"),
    "10 jours · 41 250 états en 24 h · Linky ×23 040",
    tiles(
        [
            ("a", "1,78 Gio", "taille"),
            ("n", "+65,5 Mio", "croissance en 7 jours"),
            ("n", "212 Mio", "libérés par un repack"),
            ("n", "10 jours", "rétention"),
            ("n", "41 250", "états en 24 h"),
            ("n", "SQLite", "moteur"),
        ],
        btn("Compter à nouveau", "ghost") + btn("Purger et compacter", "ghost"),
    ),
    card(
        "Appareils qui écrivent le plus (24 h)",
        rows(
            dev("wh", "Linky", "Garage · 3 entités", "23 040", 56),
            '<div style="padding-left:24px;display:flex;flex-direction:column;gap:6px">'
            + dev("wh", "Linky Puissance apparente", "sensor.linky_papp", "17 280", 42)
            + dev("wh", "Linky Courant", "sensor.linky_iinst", "4 320", 10)
            + "</div>",
            dev("wh", "Shelly EM", "Garage · 2 entités", "10 080", 24),
            dev("wh", "System Monitor · 1 exclue", "2 entités", "5 760", 14),
            dev("wh", "Capteur salon", "Salon · 1 entité", "1 420", 3),
        )
        + note(
            "Cocher des appareils, ou déplier pour choisir des entités, pour purger leur historique ou les sortir du recorder."
        )
        + '<div style="display:flex;gap:6px;margin-top:8px">'
        + btn("Purger la sélection", "ghost")
        + btn("Exclure du recorder", "ghost")
        + "</div>",
        "compté il y a 25 min",
    )
    + card(
        "Configuration conseillée",
        rows(
            row(
                "wh",
                "☑ Transports en commun",
                "14 entités · 1 motif · 8 640 états par jour",
                pill("a", "Affichage seul"),
            ),
            row(
                "wh",
                "☑ Docker Monitor",
                "96 entités · 2 motifs + 1 · 2 880 états par jour",
                pill("a", "Affichage seul"),
                btn("+3 gardées", "ghost"),
            ),
            row("wh", "☑ Update", "domaine entier · 310 états par jour"),
            row(
                "wh",
                "☐ Prix carburants",
                "2 entités · 40 états par jour",
                pill("g", "Surtout des statistiques"),
                btn("+12 gardées", "ghost"),
            ),
        )
        + '<pre class="mono" style="margin:10px 0 0;font-size:12px;line-height:1.5;background:#f6f8fa;border-radius:8px;padding:10px">recorder:\n  exclude:\n    domains: [update]\n    entity_globs:\n      - sensor.switch_*_status\n      - sensor.docker_*\n    entities:\n      - binary_sensor.docker_online</pre>',
        "−29 % des états par jour · " + btn("Copier", "ghost"),
    ),
    card(
        "Statistiques orphelines · 0", '<div class="d" style="margin-top:0">Aucune statistique gardée pour rien.</div>'
    )
    + card(
        "Tempêtes d'états",
        rows(row("am", "sensor.linky_papp", "96 changements par minute · ZLinky", btn("Voir"))),
        "à partir de 60 / min",
    )
    + change(
        "Le détail par appareil et la configuration conseillée sont gardés à l'identique ; Copier passe dans l'en-tête de la carte."
    ),
)

S["Demarrage"] = page(
    "Système",
    "Démarrage",
    "Démarrage",
    ("a", "48 s"),
    "+7 s · plus lent : matter, freebox · matter 11 s",
    tiles(
        [
            ("a", "48,2 s", "dernier démarrage · il y a 24 h"),
            ("n", "40,8 s", "habituel (médiane de 9)"),
            ("a", "+7,4 s", "par rapport à l'habitude"),
            ("n", "2026.11.1", "version au dernier démarrage"),
        ],
        btn("Marquer comme vu", "ghost"),
    ),
    card(
        "Les 10 derniers démarrages (secondes)",
        '<div style="display:flex;align-items:flex-end;gap:10px;height:120px">'
        + "".join(
            f'<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:4px"><span style="font-size:11px">{v}</span><div style="width:100%;height:{(v - 30) * 5}px;border-radius:4px 4px 0 0;background:{"#1a9fd6" if i == 9 else "#a9d8f2"}"></div><span style="font-size:10px;color:#6b6b6b">{d}</span></div>'
            for i, (v, d) in enumerate(
                zip(
                    [38, 41, 40, 40, 42, 41, 40, 44, 41, 48],
                    ["22/10", "24/10", "26/10", "28/10", "30/10", "1/11", "3/11", "5/11", "7/11", "9/11"],
                )
            )
        )
        + "</div>",
    )
    + card(
        "Intégrations, les plus lentes d'abord",
        rows(
            row("am", "matter", "habituellement 7,1 s", bar(95, B), "<b>11,2 s</b>", pill("a", "+4,1 s")),
            row("wh", "tuya", "habituellement 6,5 s", bar(60, B), "<b>6,8 s</b>"),
            row("wh", "zha", "habituellement 5,8 s", bar(52, B), "<b>5,9 s</b>"),
            row("am", "freebox", "habituellement 3,2 s", bar(40, B), "<b>4,4 s</b>", pill("a", "+1,2 s")),
            row("wh", "cast", "habituellement 3 s", bar(28, B), "<b>3,1 s</b>"),
        ),
    )
    + note(
        "Temps de mise en place de chaque intégration au dernier démarrage, comparé à sa médiane. Les intégrations lancées en parallèle ne s'additionnent pas."
    ),
    card(
        "Plus lent que d'habitude",
        '<div class="t">matter, freebox</div><div class="d">au moins 1 s et 30 % de plus que d\'habitude</div><div style="margin-top:8px">'
        + btn("Marquer comme vu", "ghost")
        + "</div>",
    ),
)

# ================= Sécurité
S["Connexions"] = page(
    "Sécurité",
    "Connexions",
    "Sécurité",
    ("r", "6 connexions refusées"),
    "185.220.101.42 ×5 · 45.155.205.7 ×1 · 1 module non protégé · 1 admin sans 2FA",
    tiles(
        [("r", "6", "connexions refusées · 24 h"), ("g", "HTTPS", "ha.example.org")],
        '<span class="lbl" style="align-self:center">analysé il y a 15 min</span>' + btn("Analyser", "ghost"),
    ),
    card(
        "Connexions refusées",
        rows(
            row(
                "rd",
                "185.220.101.42",
                "Internet · ×5 · il y a 2 h",
                pill("r", "Bannie"),
                btn("Acquitter", "ghost"),
                EYE,
            ),
            row(
                "am",
                "45.155.205.7",
                "Internet · ×1 · il y a 9 h",
                pill("a", "Internet"),
                btn("Acquitter", "ghost"),
                EYE,
            ),
            row("wh", "192.168.1.37", "tablette-salon.lan · réseau local · ×1 · /api/websocket", EYE),
        )
        + note(
            "Bannissement automatique : une adresse est bannie après 5 échecs (http: login_attempts_threshold). 1 adresse dans ip_bans.yaml."
        ),
        "7 jours",
    )
    + card(
        "Certificats",
        rows(
            row(
                "am",
                "ha.example.org",
                "/ssl/fullchain.pem · Let's Encrypt · jusqu'au 22/11/2026",
                pill("a", "12 jours restants"),
            ),
            row(
                "wh",
                "ha.example.org",
                "vu à ha.example.org · Let's Encrypt · jusqu'au 07/01/2027",
                pill("g", "58 jours"),
            ),
            row("wh", "mqtt.local", "/ssl/mqtt.crt · auto-signé · jusqu'au 12/06/2027", pill("g", "214 jours")),
        )
        + note(
            "Lus dans /ssl, dans l'intégration http et à l'adresse externe. Orange sous 30 jours, rouge une fois expiré."
        ),
        "3",
    ),
    card(
        "Exposition",
        rows(
            row("wh", "URL externe en HTTPS", "https://ha.example.org", pill("g", "OK")),
            row("wh", "Proxys de confiance", "172.30.33.0/24", pill("g", "OK")),
            row("wh", "IP ban", "activé · 5 essais", pill("g", "OK")),
            row("wh", "Home Assistant Cloud", "non connecté", pill("b", "Info")),
        ),
    ),
)

S["Comptes"] = page(
    "Sécurité",
    "Comptes",
    "Sécurité",
    ("r", "6 connexions refusées"),
    "185.220.101.42 ×5 · 45.155.205.7 ×1 · 1 module non protégé · 1 admin sans 2FA",
    tiles(
        [("a", "1 sur 2", "admins sans 2FA"), ("a", "4 · 2 inutilisés", "jetons longue durée")],
        '<span class="lbl" style="align-self:center">analysé il y a 15 min</span>' + btn("Analyser", "ghost"),
    ),
    card(
        "Comptes",
        rows(
            row("wh", "Julien", "Propriétaire · actif il y a 3 min · 3 sessions", pill("g", "2FA")),
            row("am", "Marie", "Administratrice · active il y a 2 jours · 2 sessions", pill("a", "Sans 2FA")),
            row("wh", "Tablette du salon", "Utilisateur · connexion locale seulement · 1 session", pill("n", "Local")),
            row("wh", "Invité", "Utilisateur · actif le 11/07/26 · 0 session", pill("n", "Désactivé")),
        ),
        "4",
    ),
    card(
        "Jetons longue durée",
        rows(
            row(
                "am",
                "Old backup script",
                "Julien · créé le 11/11/24 · utilisé il y a 4 mois",
                pill("a", "Inutilisé"),
                btn("Révoquer", "ghost"),
            ),
            row(
                "am",
                "API test",
                "Marie · créé le 19/09/25 · jamais utilisé",
                pill("a", "Inutilisé"),
                btn("Révoquer", "ghost"),
            ),
            row("wh", "Node-RED", "Julien · créé le 16/11/25 · utilisé il y a 1 min", btn("Révoquer", "ghost")),
            row("wh", "Grafana", "Julien · créé le 11/11/24 · utilisé il y a 3 h", btn("Révoquer", "ghost")),
        )
        + note(
            "Seuls les jetons longue durée sont listés ; les sessions des applis et navigateurs sont dans le compte."
        ),
        "4",
    ),
)

S["SecuSysteme"] = page(
    "Sécurité",
    "Modules et config",
    "Sécurité",
    ("r", "6 connexions refusées"),
    "185.220.101.42 ×5 · 45.155.205.7 ×1 · 1 module non protégé · 1 admin sans 2FA",
    tiles(
        [("r", "1", "module non protégé"), ("a", "2", "identifiants en clair")],
        '<span class="lbl" style="align-self:center">analysé il y a 15 min</span>' + btn("Analyser", "ghost"),
    ),
    card(
        "Modules complémentaires",
        rows(
            row(
                "rd",
                "Advanced SSH &amp; Web Terminal",
                "mode protection désactivé · accès complet au matériel",
                pill("r", "Non protégé"),
                btn("Autoriser", "ghost"),
            ),
            row("am", "Frigate", "accès complet au matériel · note de sécurité 4/8", pill("a", "Accès complet")),
            row(
                "wh",
                "Terminal &amp; SSH",
                "mode protection désactivé · réseau de l'hôte",
                pill("b", "Autorisé"),
                btn("Retirer", "ghost"),
            ),
            row("wh", "Zigbee2MQTT", "réseau de l'hôte · note de sécurité 5/8", pill("b", "Réseau de l'hôte")),
        ),
        "15 · 11 sans remarque",
    ),
    card(
        "Configuration",
        rows(
            row(
                "am",
                "Identifiant en clair",
                '<span class="mono">configuration.yaml ligne 142 · password</span>',
                pill("a", "!secret"),
                EYE,
            ),
            row(
                "am",
                "Identifiant en clair",
                '<span class="mono">packages/weather.yaml ligne 18 · api_key</span>',
                pill("a", "!secret"),
                EYE,
            ),
        )
        + note(
            "Les valeurs ne sont jamais affichées : seulement le fichier, la ligne et la clé. Les déplacer dans secrets.yaml, ou Ignorer ce qui n'est pas un identifiant."
        ),
        "2",
    ),
)

host = lambda c, h, d, *e: row(c, f'<span class="mono">{h}</span>', d, *e)
S["Sortant"] = page(
    "Sécurité",
    "Sortant",
    "Sécurité",
    ("r", "6 connexions refusées"),
    "185.220.101.42 ×5 · 45.155.205.7 ×1 · 1 module non protégé · 1 admin sans 2FA",
    tiles(
        [("a", "9 · 1 nouveau", "hôtes contactés · 7 jours")],
        '<span class="lbl" style="align-self:center">analysé il y a 15 min</span>' + btn("Analyser", "ghost"),
    ),
    card(
        "Connexions sortantes",
        '<div style="display:flex;gap:8px;align-items:center;margin-bottom:10px">'
        + seg(["Toutes", "Nouvelles · 1", "Personnalisées", "Ignorées · 0"])
        + '<span style="flex:1"></span>'
        + btn("Tout marquer comme connu", "ghost")
        + "</div>"
        + rows(
            row(
                "am",
                "▾ Tapo Cameras",
                "3 hôtes · 2 862 connexions · à l'instant",
                pill("a", "1 nouveau"),
                pill("b", "Personnalisée"),
            ),
            '<div style="padding-left:24px;display:flex;flex-direction:column;gap:6px">'
            + host(
                "am",
                "collector.example.net",
                "443 · 12 connexions · premier contact il y a 2 h",
                pill("a", "Nouveau"),
                btn("Connu", "ghost"),
                btn("Ignorer", "ghost"),
            )
            + host("wh", "line.example.tld", "8080 · 2 310 connexions", btn("Ignorer", "ghost"))
            + "</div>",
            row("wh", "▸ GitHub", "1 hôte · 1 300 connexions · il y a 3 min", pill("b", "Personnalisée")),
            row("wh", "▸ Meteorologisk institutt (Met.no)", "1 hôte · 672 connexions", pill("n", "Core")),
            row("wh", "▸ MQTT", "1 hôte · 3 connexions", pill("n", "Core")),
        )
        + note(
            "Connexions ouvertes par Home Assistant Core, par l'intégration qui les demande ; gardées 7 jours (modules et Supervisor non vus). Coût du suivi : 1,8 ms pour 8 412 connexions."
        ),
        "5 intégrations · 9 hôtes",
    ),
    two=False,
)
S["Sortant"] = S["Sortant"]


# ================= Fiabilité
def lg(c, name, meta, cnt, msg, tb=False):
    t = '<div class="lbl" style="margin-top:4px">▸ Trace</div>' if tb else ""
    return f'<div class="row {c}" style="align-items:flex-start"><div style="flex:1;min-width:0"><div style="display:flex;gap:8px;align-items:center"><span class="t">{name}</span><span class="lbl" style="font-size:12px">{meta}</span></div><div class="mono" style="font-size:12px;margin-top:6px;padding:6px 8px;border-radius:6px;background:rgba(255,255,255,.7)">{msg}</div>{t}</div>{cnt}{btn("Déboguer", "ghost")}{btn("Recharger")}{EYE}</div>'


S["Logs"] = page(
    "Fiabilité",
    "Journaux",
    "Journaux",
    ("r", "21 erreurs"),
    "tapo_cameras ×21",
    tiles(
        [("r", "34", "erreurs"), ("a", "38", "avertissements"), ("n", "4", "intégrations"), ("n", "1", "ignoré")],
        seg(["Erreurs", "Avertissements", "Tout"], 2)
        + seg(["1 h", "24 h", "Depuis le démarrage"], 1)
        + '<a class="ghost" href="#" style="text-decoration:none">Journal complet</a>'
        + btn("Vider le journal", "ghost"),
    ),
    card(
        "Par intégration",
        rows(
            lg(
                "rd",
                "tapo_cameras",
                "×21 · il y a 3 min · custom_components.tapo_cameras.coordinator",
                pill("r", "Fréquent") + pill("r", "21 erreurs"),
                "Error fetching Living room camera data: TimeoutError",
                True,
            ),
            lg(
                "am",
                "MQTT",
                "×9 · il y a 1 h · homeassistant.components.mqtt.client",
                pill("a", "9 erreurs"),
                "Disconnected from MQTT server core-mosquitto:1883 (7)",
            ),
            lg(
                "am",
                "hp",
                "×4 · il y a 6 h · homeassistant.components.hp",
                pill("a", "4 erreurs"),
                "Unable to reach 192.168.1.40: the printer is asleep",
            ),
            lg(
                "bl",
                "meteo_france",
                "×38 · il y a 12 min",
                pill("b", "38 avertissements"),
                "Update of weather.home is taking over 10 seconds",
            ),
        ),
        "les plus d'erreurs d'abord",
    ),
    card(
        "Sessions de débogage",
        '<div class="d" style="margin-top:0">Une intégration en débogage pour un temps donné ; ses niveaux sont remis comme avant, le rapport masque adresses, e-mails, jetons et sa configuration. Un redémarrage termine la session.</div><div style="display:flex;gap:6px;margin:10px 0;flex-wrap:wrap"><span class="field">Choisir une intégration ▾</span><span class="field">15 min ▾</span>'
        + btn("Déboguer")
        + "</div>"
        + rows(
            row(
                "am",
                "ZHA",
                "jusqu'à 10:55 · 1 842 lignes · bellows, zigpy",
                btn("Arrêter", "ghost"),
                btn("Télécharger", "ghost"),
            ),
            row("wh", "ESPHome", "terminée à 09:40 · 6 310 lignes", btn("Télécharger", "ghost")),
        ),
    )
    + card(
        "Réglages du module",
        '<div style="font-size:13px;line-height:1.8">Problème à partir de <span class="inp">10</span> erreurs en 24 h<br>Ignoré : recorder.core « Setup of platform » '
        + btn("Rétablir", "ghost")
        + "</div>",
    ),
)

S["Sentinelle"] = page(
    "Fiabilité",
    "Sentinelle",
    "Sentinelle",
    ("r", "1 abandon"),
    "Prises du salon 2/5 · Imprimante du bureau",
    tiles(
        [
            ("a", "2", "intégrations indisponibles"),
            ("r", "1", "abandon"),
            ("n", "4", "rechargements"),
            ("n", "il y a 5 min", "dernier contrôle"),
        ],
        btn("Vérifier maintenant", "ghost"),
    ),
    card(
        "Intégrations indisponibles",
        rows(
            row(
                "am",
                "Prises du salon",
                "tuya · indisponible depuis le 10/11/26 08:30 · attend avant le prochain essai (09:20)",
                pill("a", "2/5"),
                btn("Réessayer"),
            ),
            row(
                "rd",
                "Imprimante du bureau",
                "ipp · indisponible depuis le 09/11/26 18:05 · retenue : abandon jusqu'au retour",
                pill("r", "Abandon"),
                btn("Réessayer", "d"),
            ),
        ),
    )
    + card(
        "Coupures par prise",
        rows(
            row(
                "wh",
                "Box internet · Bureau",
                "prise du routeur · indisponible 10 min · coupée 15 s",
                pill("g", "Disponible"),
                OPEN,
            ),
            row(
                "am",
                "Hub Zigbee · Couloir",
                "prise du hub · indisponible 20 min · coupée 10 s · attend : moins d'appareils hors ligne que demandé",
                pill("a", "Indisponible"),
                OPEN,
            ),
            row(
                "am",
                "Caméra jardin · Jardin",
                "prise du jardin · indisponible 30 min · coupée 30 s · prise éteinte : laissée telle quelle",
                pill("a", "Indisponible"),
                OPEN,
            ),
        ),
        btn("Ajouter ou retirer dans Réglages", "ghost"),
    ),
    card(
        "Derniers rechargements",
        rows(
            row("wh", "Prises du salon", "tuya · rechargée · il y a 10 min"),
            row("rd", "Imprimante du bureau", "ipp · abandon · il y a 13 h"),
            row("am", "Hub du garage", "zha · prise coupée et rallumée · il y a 26 h"),
            row("wh", "Météo", "met · rechargée · il y a 35 h"),
        ),
    )
    + card(
        "Réglages du module",
        '<div style="font-size:13px;line-height:1.8">Délai de grâce <span class="inp">15 min</span><br>Essais avant abandon <span class="inp">3</span><br>Entité de pause <span class="inp">input_boolean.travaux</span></div>',
    ),
)

S["Pannes"] = page(
    "Fiabilité",
    "Pannes",
    "Pannes",
    None,
    "3 pannes sur 7 jours · 1 encore en cours",
    tiles(
        [
            ("a", "3", "pannes · 7 jours"),
            ("r", "1", "encore hors ligne"),
            ("a", "2", "plusieurs appareils ensemble"),
            ("a", "1", "premier plus d'une fois"),
        ],
        btn("Actualiser", "ghost"),
    ),
    card(
        "7 derniers jours",
        rows(
            row(
                "rd",
                "7 appareils hors ligne ensemble",
                "08:37 · derrière la Prise couloir · 4 fois en 7 jours",
                pill("r", "Encore hors ligne"),
            )
        )
        + '<div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:10px 0">'
        + "".join(
            f'<div class="kp" style="background:{bg}"><small>{a}</small><b style="font-size:15px">{b}</b><small>{c}</small></div>'
            for a, b, c, bg in [
                ("Premier touché", "Prise couloir", "08:37", "#f2f2f2"),
                ("Groupe", "7 / 31", "zha · en 48 s", "#f2f2f2"),
                ("Passerelle commune", "Prise couloir", "5 sur 7 passent par elle", "#f2f2f2"),
                ("Répété", "4 × en 7 jours", "même premier appareil", "#fff6e6"),
            ]
        )
        + "</div>"
        + '<div class="lbl" style="font-weight:600;margin-bottom:6px">FRISE · 08:36 → 09:01</div><div style="display:grid;grid-template-columns:120px 1fr;gap:5px 10px;font-size:13px;align-items:center">'
        + "".join(
            f'<span>{n}</span><div style="position:relative;height:8px;border-radius:4px;background:#cfe8cf"><i style="position:absolute;left:{a}%;right:4%;top:0;bottom:0;border-radius:4px;background:#e8553f"></i></div>'
            for n, a in [
                ("Prise couloir", 4),
                ("Capteur frigo", 5),
                ("Ampoule couloir", 6),
                ("Lumière cellier", 6),
                ("Contact porte", 7),
                ("Mouvement escalier", 8),
            ]
        )
        + '</div><div class="lbl" style="margin:4px 0 10px">+ 1 de plus</div>'
        + '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px"><div class="row am" style="display:block"><div class="lbl" style="font-weight:600">DANS LES JOURNAUX À CE MOMENT</div><div style="font-size:13px;margin-top:4px"><b>3 × erreur</b> · 08:36</div><div class="mono" style="font-size:12px">Failed to deliver message: MAC_NO_ACK</div><div style="margin-top:6px">'
        + btn("Ouvrir les journaux", "ghost")
        + '</div></div><div class="row bl" style="display:block"><div class="lbl" style="font-weight:600">SENTINELLE</div><div style="font-size:13px;margin-top:4px"><b>Prise couloir</b> · attend : hors ligne 30 min demandées (09:07)</div><div style="margin-top:6px">'
        + btn("Ouvrir la règle", "ghost")
        + '</div></div></div><div style="display:flex;justify-content:flex-end;margin-top:8px">'
        + btn("Voir dans la maison", "ghost")
        + "</div>"
        + '<div style="display:flex;flex-direction:column;gap:8px;margin-top:10px">'
        + row(
            "rd",
            "3 appareils hors ligne ensemble",
            "lun. 21:00 · derrière le pont Hue",
            pill("g", "Revenus après 4 min"),
        )
        + row(
            "wh", "TV du salon · prise de la TV éteinte exprès", "lun. 19:00 · 3 fois en 7 jours", pill("n", "Éteint")
        )
        + row("am", "Détecteur du garage hors ligne", "sam. 09:00", pill("g", "Revenu après 38 min"))
        + "</div>"
        + note(
            "Les appareils hors ligne à moins de 60 s d'écart forment une panne ; les premières minutes après un démarrage sont ignorées. Une panne commune est un indice, pas une cause prouvée : rien n'est redémarré d'ici."
        ),
        "4",
    ),
    "",
    two=False,
)

S["Automatisations"] = page(
    "Fiabilité",
    "Automatisations",
    "Automatisations",
    ("r", "3 en échec"),
    "Porte du garage la nuit ×3 · Chauffage du matin · Lave-linge terminé",
    tiles(
        [
            ("r", "3", "automatisations en échec"),
            ("a", "2", "entités liées indisponibles"),
            ("n", "il y a 18 min", "dernier échec"),
            ("n", "48", "automatisations"),
        ],
        btn("Actualiser", "ghost") + btn("Tout effacer", "ghost"),
    ),
    card(
        "Automatisations en échec",
        rows(
            *[
                row(
                    "rd",
                    n,
                    f'<span class="mono" style="font-size:12px">{i}</span>',
                    f'<span class="lbl">{w}</span>',
                    extra=f'<div class="mono" style="font-size:12px;margin-top:4px">{e}</div><div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap">{p}{btn("Trace", "ghost")}{btn("Modifier", "ghost")}{btn("Effacer", "ghost")}</div>',
                )
                for n, i, e, p, w in [
                    (
                        "Porte du garage la nuit",
                        "automation.garage_door_closes_at_night",
                        "Entity cover.garage_door is unavailable",
                        pill("r", "action/1") + pill("r", "3 échecs d'affilée"),
                        "il y a 18 min",
                    ),
                    (
                        "Chauffage du matin",
                        "automation.morning_heating",
                        "Template error: float got invalid input 'unknown'",
                        pill("r", "condition/0"),
                        "il y a 2 h",
                    ),
                    (
                        "Lave-linge terminé",
                        "automation.notify_washing_machine_done",
                        "Action notify.mobile_app_phone not found",
                        pill("r", "action/0") + pill("r", "2 échecs d'affilée"),
                        "il y a 14 h",
                    ),
                ]
            ]
        ),
        "3/3",
    )
    + card(
        "Entités liées indisponibles",
        rows(
            row(
                "am",
                "Porte du garage",
                "cover.garage_door · indisponible depuis le 10/11/26 02:15",
                extra='<div style="display:flex;gap:6px;margin-top:4px">Utilisée par '
                + pill("a", "Porte du garage la nuit")
                + pill("a", "Départ de la maison")
                + "</div>",
            ),
            row(
                "am",
                "Température extérieure",
                "sensor.outdoor · indisponible depuis le 09/11/26 23:50",
                extra='<div style="display:flex;gap:6px;margin-top:4px">Utilisée par '
                + pill("a", "Chauffage du matin")
                + "</div>",
            ),
        ),
        "2/2",
    )
    + card(
        "Pas lancées depuis 60 jours",
        rows(
            row(
                "am",
                "Arrosage du potager",
                "jamais lancée",
                btn("Trace", "ghost"),
                btn("Modifier", "ghost"),
                btn("Désactiver", "ghost"),
                btn("Ignorer", "ghost"),
            ),
            row(
                "am",
                "Chauffage vacances",
                "dernière le 10/04/26",
                btn("Trace", "ghost"),
                btn("Modifier", "ghost"),
                btn("Désactiver", "ghost"),
                btn("Ignorer", "ghost"),
            ),
            row(
                "wh",
                "Volets d'été",
                "dernière le 13/07/26 · désactivée",
                pill("n", "Désactivée"),
                btn("Trace", "ghost"),
                btn("Modifier", "ghost"),
                btn("Ignorer", "ghost"),
            ),
        ),
        "3",
    ),
    card(
        "Pourquoi ne s'est-elle pas lancée ?",
        '<div style="display:flex;gap:6px;flex-wrap:wrap"><span class="field">Porte du garage la nuit ▾</span><span class="field">Dernières 24 h ▾</span>'
        + btn("Expliquer")
        + '</div><div style="font-size:13px;line-height:1.6;margin-top:10px"><b>22:00</b> lancée · échec à l\'étape 2<br><b>23:00</b> déclencheur manqué : un lancement en cours (mode single)<br><b>23:40</b> désactivée puis réactivée</div>'
        + note("Lu dans les traces de Home Assistant : rien n'est relancé."),
    )
    + card(
        "Essai à blanc",
        '<div style="display:flex;gap:6px"><span class="field">Choisir une automatisation ▾</span>'
        + btn("Simuler", "ghost")
        + "</div>"
        + note(
            "Rien n'est appelé : les conditions sont testées maintenant et les étapes lues, avec un allumage/extinction comparé aux états."
        ),
    ),
)

S["Configuration"] = page(
    "Fiabilité",
    "Configuration",
    "Configuration",
    ("a", "4 à revoir"),
    "Ce que Home Assistant n'a pas pu charger",
    tiles(
        [
            ("a", "2", "automatisations non chargées"),
            ("n", "0", "scripts non chargés"),
            ("a", "1", "à reconnecter"),
            ("a", "1", "nouvel essai en cours"),
            ("r", "1", "échec ou non chargée"),
        ]
    ),
    card(
        "Ce que Home Assistant n'a pas pu charger",
        rows(
            row(
                "am",
                "Alarme",
                "automations.yaml · déclencheur inconnu : platform zoneX",
                pill("a", "Non chargée"),
                btn("Ouvrir", "ghost"),
            ),
            row(
                "am",
                "Lumières du soir",
                "automations.yaml · condition inconnue",
                pill("a", "Non chargée"),
                btn("Ouvrir", "ghost"),
            ),
        ),
    )
    + card(
        "Intégrations en difficulté",
        rows(
            row("am", "Netatmo", "sa connexion a expiré", pill("a", "Connexion"), btn("Se reconnecter")),
            row(
                "am",
                "Freebox",
                "pas encore prête, Home Assistant réessaie",
                pill("a", "Nouvel essai"),
                btn("Recharger", "ghost"),
            ),
            row(
                "rd",
                "old_tuya",
                "configurée mais non chargée : son code manque ou n'a pas pu se charger",
                pill("r", "Échec"),
                btn("Ouvrir", "ghost"),
            ),
        ),
    )
    + note(
        "La Sentinelle recharge les intégrations dont toutes les entités sont indisponibles ; cette liste montre celles que Home Assistant n'a pas pu mettre en place."
    )
    + card(
        "Points de configuration",
        rows(
            row("am", "Icône invalide", "dashboard Maison › vue Cuisine · mdi:fridge-alt2"),
            row("am", "Thème absent", "dashboard Tablette → « Midnight »"),
            row("wh", "Vue manquante", "navigation_path /lovelace/garage"),
        ),
    ),
    "",
    two=False,
)


# ================= Maintenance
def upd(av, name, sub, frm, to, tag, desc, extra=""):
    tc = {"mineure": "a", "patch": "g", "majeure": "r"}[tag]
    return f'<div class="card" style="padding:12px;background:#fafafa;display:flex;flex-direction:column;gap:6px"><div style="display:flex;align-items:center;gap:10px"><span style="width:34px;height:34px;border-radius:50%;background:{av[1]};color:#fff;display:grid;place-items:center;font-weight:700">{av[0]}</span><div style="flex:1;min-width:0"><div class="t">{name}</div><div class="lbl" style="font-size:12px">{sub}</div></div>{pill(tc, tag)}</div><div class="mono" style="font-size:13px">{frm} → <b>{to}</b></div><div class="d">{desc}</div>{extra}<div style="display:flex;justify-content:space-between;margin-top:4px">{btn("Notes de version", "ghost")}{btn("Mettre à jour")}</div></div>'


core_extra = (
    pill("r", "Changements cassants pour toi : 2")
    + '<div class="wh" style="border:1px solid #e3e3e3;border-radius:8px;padding:8px;font-size:12px;line-height:1.5"><b>MQTT</b> : l\'option discovery_prefix sous mqtt: disparaît<br><b>Template</b> : la plateforme template historique n\'est plus chargée<br>✓ 11 autres ne concernent aucune intégration installée</div><div class="lbl" style="font-size:12px">↻ Redémarre Home Assistant</div>'
)
S["MisesAJour"] = page(
    "Maintenance",
    "Mises à jour",
    "Mises à jour",
    ("a", "7 disponibles"),
    "Home Assistant Core 2026.11.1 · Mosquitto broker 6.5.2 · Prise garage 1.0.24 · auto-entities",
    tiles(
        [("a", "7", "disponibles"), ("g", "34", "à jour")],
        '<label class="ghost" style="gap:6px"><input type="checkbox"> Sauvegarder avant d\'installer</label>'
        + btn("Tout mettre à jour (7)"),
    ),
    card(
        "Home Assistant, modules et appareils",
        '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;align-items:start">'
        + upd(
            ("H", "#43a047"),
            "Home Assistant Core",
            "Core · update.home_assistant_core",
            "2026.10.4",
            "2026.11.1",
            "mineure",
            "Le Marketplace, des tableaux de bord plus rapides et de nouvelles intégrations.",
            core_extra,
        )
        + upd(
            ("M", "#b07a2a"),
            "Mosquitto broker",
            "Module · update.mosquitto_broker",
            "6.5.1",
            "6.5.2",
            "patch",
            "Passe le broker à Mosquitto 2.0.22.",
        )
        + upd(
            ("G", "#c2185b"),
            "Prise garage",
            "Appareil · update.garage_plug_firmware",
            "1.0.21",
            "1.0.24",
            "patch",
            "Firmware via Zigbee.",
        )
        + "</div>",
    )
    + card(
        "Marketplace",
        rows(
            row(
                "wh",
                "4 mises à jour disponibles",
                "vérifié il y a 3 h · prochaine dans 3 h · 1 n'a pas pu être vérifié · GitHub connecté · 4 812 requêtes restantes",
                btn("Vérifier", "ghost"),
                btn("Mettre à jour le Marketplace (4)"),
            )
        )
        + '<div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-top:10px;align-items:start">'
        + upd(
            ("A", "#f5a623"),
            "auto-entities",
            "update.auto_entities_update",
            "v1.13.0",
            "v1.14.1",
            "mineure",
            "Tri par attribut, correctif des cartes imbriquées.",
        )
        + upd(
            ("B", "#43a047"),
            "Bubble Card",
            "update.bubble_card_update",
            "v3.0.4",
            "v3.0.5",
            "patch",
            "Corrige le hash des pop-ups sur iOS.",
        )
        + upd(
            ("M", "#e8553f"),
            "Mushroom",
            "update.mushroom_update",
            "v4.4.0",
            "v5.0.0",
            "majeure",
            "Nouvel éditeur ; options YAML renommées.",
            pill("r", "Changement cassant"),
        )
        + "</div>"
        + '<div style="margin-top:10px">'
        + row("am", "someone/abandoned-card", "n'a pas pu être vérifié", btn("GitHub", "ghost"))
        + "</div>",
    )
    + card(
        "Santé des extensions · 0",
        '<div class="d" style="margin-top:0">✓ Toutes les extensions semblent maintenues.</div>'
        + note(
            "Lu dans ce que savent déjà le Marketplace et le Supervisor, rien n'est changé. Ancienne : pas de commit depuis 365 jours."
        ),
        btn("Actualiser", "ghost"),
    ),
    "",
    two=False,
)

S["Sauvegardes"] = page(
    "Maintenance",
    "Sauvegardes",
    "Sauvegardes",
    ("a", "Dernière il y a 4 h"),
    "Home Assistant Cloud · prochaine dans 20 h",
    tiles(
        [
            ("n", "il y a 4 h", "dernière sauvegarde"),
            ("n", "dans 20 h", "prochaine"),
            ("n", "1,24 Gio", "taille de la dernière"),
            ("a", "2 / 3 à jour", "emplacements"),
        ],
        btn("Réglages des sauvegardes", "ghost") + btn("Sauvegarder maintenant"),
    ),
    card(
        "Sauvegardes",
        rows(
            *[
                row("wh", n, d, pill("n", s))
                for n, d, s in [
                    ("Automatic backup 2026.11.10", "il y a 4 h · automatique · Local, NAS", "1,24 Gio"),
                    ("Avant Zigbee2MQTT 2.7.0", "il y a 15 h · manuelle · Local", "310 Mio"),
                    ("Automatic backup 2026.11.9", "il y a 28 h · automatique · Local, NAS", "1,24 Gio"),
                    ("Automatic backup 2026.11.8", "il y a 2 jours · Local, NAS", "1,24 Gio"),
                    ("Automatic backup 2026.11.5", "il y a 5 jours · Local, NAS, Home Assistant Cloud", "1,24 Gio"),
                ]
            ]
        )
        + note("+ 25 sauvegardes plus anciennes"),
        "30",
    ),
    card(
        "Emplacements",
        rows(
            row("wh", "Local", "dernière il y a 4 h · 30 gardées", pill("g", "À jour")),
            row("wh", "NAS", "dernière il y a 4 h · 29 gardées", pill("g", "À jour")),
            row("am", "Home Assistant Cloud", "dernière il y a 5 jours · 24 gardées", pill("r", "Échec")),
        ),
    )
    + card(
        "30 derniers jours",
        '<div style="display:grid;grid-template-columns:repeat(10,1fr);gap:4px">'
        + "".join(
            f'<i style="aspect-ratio:1;border-radius:3px;background:{"#e3e3e3" if i == 17 else "#43a047"}"></i>'
            for i in range(30)
        )
        + "</div>",
    )
    + card(
        "Couverture",
        '<div class="d" style="margin-top:0">La dernière complète couvre la configuration, l\'historique et les dossiers essentiels.</div>',
    ),
)

S["Purge"] = page(
    "Maintenance",
    "Purge",
    "Purge",
    ("g", "24 fichiers supprimés, 1,76 Mio libérés"),
    "il y a 6 h · chaque nuit : fichiers de plus de 30 jours",
    tiles(
        [
            ("a", "2", "dossiers"),
            ("a", "11", "fichiers de plus de 30 jours"),
            ("n", "825 Kio", "à libérer"),
            ("n", "il y a 6 h", "24 fichiers supprimés, 1,76 Mio libérés"),
        ],
        btn("Choisir les dossiers", "ghost") + btn("Actualiser", "ghost") + btn("Purger maintenant", "ghost"),
    ),
    card(
        "Dossiers",
        rows(
            row(
                "wh",
                "mcp_backups",
                "/config/mcp_backups · 132 fichiers, 9,50 Mio · le plus ancien du 10/10/26",
                pill("a", "11 à supprimer · 825 Kio"),
                '<button class="ic" aria-label="Retirer">✕</button>',
            ),
            row(
                "am",
                "exports",
                "/config/exports · dossier introuvable : rien à purger pour l'instant",
                pill("a", "Introuvable"),
                '<button class="ic" aria-label="Retirer">✕</button>',
            ),
        ),
        "chaque nuit : fichiers de plus de 30 jours",
    ),
    "",
    two=False,
)

S["Versions"] = page(
    "Maintenance",
    "Versions",
    "Versions",
    ("a", "3 fichiers modifiés"),
    "main · 1 à pousser · poussé il y a 11 h",
    tiles(
        [
            ("a", "main", "changements en attente"),
            ("a", "3", "fichiers modifiés"),
            ("n", "il y a 1 h", "Ajout de l'automatisation des lumières du garage"),
            ("n", "il y a 11 h", "dernier push"),
        ]
    ),
    card(
        "Commit",
        '<div style="display:flex;gap:8px"><span class="field" style="flex:1">Message de commit (facultatif)</span>'
        + btn("Écrire avec l'IA", "ghost")
        + '</div><div style="display:flex;gap:6px;margin-top:10px;flex-wrap:wrap">'
        + btn("Commiter et pousser")
        + btn("Voir les changements", "ghost")
        + btn("Pull", "ghost")
        + btn("Exporter les tableaux de bord", "ghost")
        + pill("a", "1 à pousser")
        + '</div><div class="mono lbl" style="margin-top:8px;font-size:12px">git@github.com:example/home-assistant-config.git</div>',
    )
    + card(
        "Fichiers modifiés",
        rows(
            row("wh", '<span class="mono">automations.yaml</span>'),
            row("wh", '<span class="mono">dashboards/home.yaml</span>'),
            row("wh", '<span class="mono">scripts.yaml</span>'),
        ),
        "3",
    ),
    "",
    two=False,
)

# ================= Appareils
S["Muets"] = page(
    "Appareils",
    "Appareils muets",
    "Appareils muets",
    ("a", "2 muets"),
    "Capteur cave · Prise garage · 2 au signal faible",
    tiles(
        [("a", "2", "muets"), ("b", "2", "signal faible"), ("n", "87", "appareils suivis"), ("n", "2", "ignorés")],
        seg(["Liste", "Réseau Zigbee", "Réseau Z-Wave", "Réseau Matter", "Réseau Bluetooth", "Firmware"])
        + seg(["Tout", "ESPHome", "MQTT", "ZHA"]),
    ),
    card(
        "Appareils muets · 4",
        rows(
            row("am", "Capteur cave", "Cave · ZHA · entendu il y a 3 jours · pile 62 %", pill("a", "Muet"), OPEN, EYE),
            row(
                "am", "Prise garage", "Garage · MQTT · indisponible depuis 5 h · secteur", pill("a", "Muet"), OPEN, EYE
            ),
            row(
                "wh",
                "Contact du portail",
                "Dehors · MQTT · entendu il y a 14 min · LQI 31 · pile 78 %",
                pill("b", "Signal faible"),
                OPEN,
                EYE,
            ),
            row(
                "wh",
                "Capteur de l'abri",
                "Jardin · ESPHome · il y a 2 min · RSSI −84 dBm · secteur",
                pill("b", "Signal faible"),
                OPEN,
                EYE,
            ),
        ),
    )
    + note(
        "Muet : rien depuis plus de 24 h sur pile, 24 h sur secteur. Signal faible : LQI sous 50, RSSI sous −80 dBm."
    )
    + card(
        "Mises à jour attendues · 0",
        '<div class="d" style="margin-top:0">Aucune entité suivie : ajouter les capteurs qui doivent écrire régulièrement.</div>'
        + note("Une entité figée sur sa dernière valeur est en retard même si son appareil répond encore."),
        btn("+ Ajouter", "ghost"),
    ),
    "",
    two=False,
)

bat = lambda c, n, d, v, w, col: row(c, n, d, bar(w, col), f"<b>{v}</b>")
S["Batteries"] = page(
    "Appareils",
    "Batteries",
    "Batteries",
    ("a", "2 à remplacer"),
    "Porte d'entrée 8 % · Capteur de fuite cuisine 17 %",
    tiles([("a", "2", "piles faibles"), ("r", "1", "indisponible"), ("n", "il y a 14 h", "dernière notification")]),
    '<div class="card" style="display:flex;flex-direction:column;gap:10px"><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">'
    + seg(["Par niveau", "Par pièce", "Par type de pile", "Par date de remplacement"])
    + '<span class="lbl">À ACHETER</span>'
    + pill("a", "1× CR2032")
    + pill("a", "1× CR2450")
    + pill("a", "1× 9V")
    + '<span class="lbl">PROCHAIN</span>'
    + pill("t", "Télécommande cuisine · 4 déc.")
    + '</div><div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap"><span class="lbl">RÉSERVE</span>'
    + pill("a", "0× CR2032 · 1 à acheter")
    + pill("g", "6× AAA")
    + btn("+", "ghost")
    + '<span class="field" style="flex:1;min-width:180px">Rechercher : nom, pièce, type</span>'
    + btn("Export CSV", "ghost")
    + btn("Imprimer / PDF", "ghost")
    + btn("Notifier maintenant", "ghost")
    + "</div></div>\n"
    + '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px">'
    + card(
        "À remplacer",
        rows(
            row("rd", "Détecteur de fumée", "Couloir · 9V", pill("r", "Indisponible")),
            bat("am", "Porte d'entrée", "Entrée · CR2032 · environ 3 semaines", "8 %", 8, R),
            bat("am", "Capteur de fuite cuisine", "Cuisine · CR2450 · environ 2 mois", "17 %", 17, O),
        ),
        "3 à vérifier · 3 piles",
    )
    + card(
        "OK",
        rows(
            bat("wh", "Télécommande cuisine", "Cuisine · 2× AAA", "31 %", 31, G),
            bat("wh", "Thermostat", "Salon · 2× AA", "54 %", 54, G),
            bat("wh", "Capteur fenêtre", "Chambre · CR2032", "71 %", 71, G),
            bat("wh", "Détecteur de mouvement", "Garage · CR123A", "93 %", 93, G),
        ),
        "4 piles",
    )
    + "</div>\n",
    "",
    two=False,
)

orph = lambda c, n, e, d, tag, used="": (
    f'<div class="row {c}"><input type="checkbox" aria-label="Choisir"><div style="flex:1;min-width:0"><div class="t">{n}</div><div class="d"><span class="mono">{e}</span> · {d}</div>{used}</div>{tag}</div>'
)
S["Nettoyage"] = page(
    "Appareils",
    "Nettoyage",
    "Nettoyage",
    ("b", "7 entités"),
    "1 appareil · analysé il y a 15 min",
    tiles(
        [
            ("r", "2", "intégration supprimée"),
            ("r", "1", "intégration non chargée"),
            ("r", "2", "non fournie"),
            ("a", "1", "indisponible"),
            ("a", "1", "inconnue"),
            ("r", "1", "appareil orphelin"),
            ("n", "12", "supprimées"),
            ("n", "il y a 15 min", "dernière analyse"),
        ],
        seg(["Orphelines", "Références cassées", "Restes"]) + btn("Analyser", "ghost") + pill("n", "Ignorées 3"),
    ),
    card(
        "Entités orphelines",
        '<div style="display:flex;gap:8px;margin-bottom:10px;flex-wrap:wrap"><span class="field" style="flex:1">Rechercher</span><span class="field">Toutes les intégrations ▾</span><span class="field">Tout ▾</span></div>'
        + btn("Sélectionner les 7 affichées", "ghost")
        + '<div style="height:8px"></div>'
        + rows(
            orph(
                "rd",
                "Température ancien hub",
                "sensor.old_hub_temperature",
                "acme_hub · Ancien hub · supprimée depuis 12 j",
                pill("r", "Intégration supprimée"),
            ),
            orph(
                "rd",
                "Pompe de piscine",
                "switch.pool_pump",
                "pool_controller · non chargée depuis 7 j",
                pill("r", "Non chargée"),
            ),
            orph(
                "rd",
                "Lumière du porche",
                "light.porch",
                "Philips Hue · Porche · non fournie depuis 4 j",
                pill("r", "Non fournie"),
                '<div style="display:flex;gap:6px;margin-top:4px" class="lbl">Utilisée par 2 '
                + pill("n", "Porche au coucher")
                + pill("n", "Vue d'ensemble")
                + "</div>",
            ),
            orph(
                "am",
                "Pile porte du garage",
                "sensor.garage_door_battery",
                "ZHA · indisponible depuis 2 j",
                pill("a", "Indisponible"),
            ),
            orph(
                "am",
                "UV station météo",
                "sensor.weather_station_uv",
                "weather_station · inconnue depuis 5 j",
                pill("a", "Inconnue"),
            ),
        )
        + note("+ 2 autres")
        + '<div style="display:flex;gap:6px;margin-top:8px">'
        + btn("Supprimer la sélection", "d")
        + "</div>",
        "7",
    )
    + card(
        "Appareils orphelins",
        '<div class="d" style="margin-top:0">Leur intégration a été supprimée : plus rien ne les fournit.</div><div style="display:flex;gap:6px;margin:8px 0">'
        + btn("Supprimer les appareils", "d")
        + btn("Ignorer", "ghost")
        + "</div>"
        + orph("rd", "Ancien hub", "Acme Hub H1", "2 entités · depuis 12 j", OPEN),
        "1",
    ),
    card(
        "Références cassées",
        rows(
            row(
                "am", "Salon au coucher", "automatisation · 2 cassées", btn("Réparer", "ghost"), btn("Masquer", "ghost")
            ),
            row("am", "Mode cinéma", "script · 1 cassée", btn("Réparer", "ghost"), btn("Masquer", "ghost")),
            row("am", "Énergie", "tableau de bord · 1 cassée", btn("Réparer", "ghost")),
        )
        + note("Affichées 5 · masquées 4 · détails dans la vue Références cassées."),
    )
    + card(
        "Corbeille",
        '<div class="d" style="margin-top:0">12 supprimées gardées 30 jours, restaurables.</div><div style="margin-top:8px">'
        + btn("Ouvrir la corbeille", "ghost")
        + "</div>",
    ),
)

fiche = card(
    "Lampe du salon",
    '<div class="d" style="margin-top:0">Acme · Ampoule E27 · v1.4 · ZHA · Rez-de-chaussée › Séjour</div><div style="display:flex;gap:6px;flex-wrap:wrap;margin:8px 0">'
    + pill("n", "192.168.1.48")
    + pill("n", "AA:BB:CC:11:22:33")
    + pill("n", "41 °C")
    + pill("n", "ajoutée : 12/03/2025")
    + "</div>"
    + rows(row("rd", "Injoignable", "Aucune de ses 2 entités ne répond, depuis 14:12"))
    + '<div class="lbl" style="font-weight:700;margin:12px 0 4px">DÉPANNAGE</div><div style="display:flex;gap:6px">'
    + btn("Actualiser")
    + '</div><div class="lbl" style="font-size:12px;margin-top:4px">Recharger ZHA redémarrerait 23 autres appareils : pas proposé.</div>'
    + '<div class="lbl" style="font-weight:700;margin:12px 0 4px">DOCUMENTATION</div><div style="display:flex;gap:6px;flex-wrap:wrap">'
    + btn("Note", "ghost")
    + btn("Photos", "ghost")
    + btn("Manuels (2)", "ghost")
    + btn("IP", "ghost")
    + "</div>"
    + '<div class="lbl" style="font-weight:700;margin:12px 0 4px">2 ENTITÉS</div><div style="font-size:13px;line-height:1.7;color:#8f251c">Lampe du salon <span style="float:right">injoignable</span><br>Puissance <span style="float:right">injoignable</span></div>'
    + '<div class="lbl" style="font-weight:700;margin:12px 0 4px">COMMENT ELLE SE CONNECTE</div><div style="font-size:13px">Coordinateur Zigbee › Prise couloir › <b>Lampe du salon</b></div>'
    + '<div class="lbl" style="font-weight:700;margin:12px 0 4px">7 DERNIERS JOURS</div><div style="display:flex;gap:6px"><div class="kp" style="background:#fff6e6"><small>Coupures</small><b>4</b></div><div class="kp"><small>Disponible</small><b>98,6 %</b></div></div><div class="lbl" style="font-size:12px;margin-top:4px">Tombée avec : Ampoule couloir · +20 s</div>'
    + '<div class="lbl" style="font-weight:700;margin:12px 0 4px">UTILISÉE PAR 2</div><div style="font-size:13px;line-height:1.7">Soirée cinéma · automatisation · via son entité<br>Salon · tableau de bord · via la pièce</div>'
    + '<div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:12px">'
    + btn("Dépendances", "ghost")
    + btn("Sentinelle", "ghost")
    + btn("Ouvrir l'appareil", "ghost")
    + "</div>",
    '<button class="ic" aria-label="Fermer">✕</button>',
)
S["Maison"] = page(
    "Appareils",
    "Maison",
    "Maison",
    None,
    "2 étages · 41 appareils · 3 injoignables",
    tiles(
        [
            ("n", "2", "étages · 8 pièces"),
            ("n", "41", "appareils · 91 entités"),
            ("b", "2", "passerelles"),
            ("r", "3", "injoignables"),
            ("a", "3", "piles faibles"),
            ("a", "12", "sans pièce"),
        ],
        seg(["Plan", "Liste", "Inventaire", "Connexions", "Dépendances"])
        + '<span class="field" style="flex:1;min-width:220px">Rechercher un appareil, une pièce…</span>',
    ),
    HOUSE
    + '<div class="row wh" style="margin:12px 0 4px;border-style:dashed"><div style="flex:1"><b>Sans pièce · 12</b> '
    + pill("r", "1 · injoignable")
    + " "
    + pill("a", "1 · pile faible")
    + ' <span class="lbl">Range chacun dans sa pièce pour le voir sur le plan.</span></div>'
    + btn("Ranger", "ghost")
    + '</div><div class="lbl" style="margin:8px 0 14px;display:flex;gap:14px;flex-wrap:wrap"><span>○ appareil</span><span>◎ passerelle</span><span style="color:#b3261e">⦸ injoignable</span><span style="color:#7a4c00">● pile faible</span><span>? sans donnée</span><span>◌ ignoré</span><span>◌ désactivé</span></div></div>\n',
    fiche + change("La fiche s'ouvre à droite au lieu d'une fenêtre ; elle garde tout ce que la fenêtre montrait."),
)

# ================= Réglages
mod = lambda ic, n, d, on, gear=True: (
    f'<div class="row wh"><span class="lbl" style="cursor:grab">≡</span><div style="flex:1;min-width:0"><div class="t">{n}</div><div class="d" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{d}</div></div>{sw(on) if on is not None else pill("n", "par défaut")}{'<button class="ic" aria-label="Réglages">⚙</button>' if gear else ""}</div>'
)
grp = lambda n, mods: card(
    n,
    rows(*mods),
    '<button class="ic" aria-label="Monter">↑</button><button class="ic" aria-label="Descendre">↓</button>',
)
S["Reglages"] = page(
    "Réglages",
    "Modules",
    "Réglages",
    ("n", "14 / 19 · modules et onglets"),
    "Modules, notifications et rapport hebdomadaire",
    "",
    '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-items:start">'
    + grp("État", [mod("", "État", "La santé de l'instance d'un coup d'œil", None, False)])
    + grp(
        "Système",
        [
            mod("", "Ressources", "Quand CPU, RAM, disque, température et swap passent à l'orange", None),
            mod("", "Conteneurs et processus", "Surveille Core, le Supervisor et les modules", True),
            mod("", "Base de données", "Taille, rétention, ce qui écrit le plus", True),
            mod("", "Démarrage", "Le temps de démarrage et les intégrations lentes", True),
        ],
    )
    + grp("Sécurité", [mod("", "Sécurité", "Connexions refusées (gardées 7 jours, notifiées depuis Internet)", True)])
    + grp(
        "Fiabilité",
        [
            mod("", "Journaux", "Le journal groupé par intégration", True),
            mod("", "Sentinelle", "Recharge les intégrations dont tout est indisponible", True),
            mod("", "Automatisations", "Celles qui échouent ou ne tournent plus", False),
        ],
    )
    + grp(
        "Maintenance",
        [
            mod("", "Mises à jour", "Vérifie les dépôts installés depuis le Marketplace", True),
            mod("", "Sauvegardes", "La dernière réussie, la prochaine, les emplacements", True),
            mod("", "Purge", "Supprime chaque nuit les fichiers trop anciens", True),
            mod("", "Versions", "Le dossier de Home Assistant versionné avec Git", True),
        ],
    )
    + grp(
        "Appareils",
        [
            mod("", "Appareils muets", "Suit les appareils ZHA, Zigbee2MQTT, Z-Wave…", True),
            mod("", "Batteries", "Notifie deux fois par jour les piles faibles", True),
            mod("", "Nettoyage", "Les entités que leur intégration ne fournit plus", True),
        ],
    )
    + "</div>\n"
    + change(
        "Mêmes sous-onglets qu'aujourd'hui (Modules, Notifications, Prises, Rapport hebdo, Affichage) ; ⚙ ouvre les réglages du module dans sa page."
    ),
    "",
    two=False,
)

S["ReglagesNotif"] = page(
    "Réglages",
    "Notifications",
    "Réglages",
    ("n", "14 / 19 · modules et onglets"),
    "Modules, notifications et rapport hebdomadaire",
    "",
    card(
        "Où chaque module envoie ses notifications",
        '<div class="row bl" style="margin-bottom:8px"><div style="flex:1;font-size:13px">Un mode maintenance les met toutes en pause, sauf les connexions refusées depuis Internet.</div></div>'
        + rows(
            *[
                row("wh", n, " · ".join(t), '<button class="ic" aria-label="Réglages">⚙</button>')
                for n, t in [
                    ("Sécurité", ["mobile_app_phone", "notification persistante"]),
                    ("Conteneurs et processus", ["notifications coupées"]),
                    ("Sentinelle", ["mobile_app_phone", "notification persistante"]),
                    ("Batteries", ["mobile_app_phone", "mobile_app_tablet", "notification persistante"]),
                    ("Versions", ["mobile_app_phone"]),
                    ("Rapport hebdo", ["mobile_app_phone", "notification persistante"]),
                ]
            ]
        ),
        "⚙ ouvre ses réglages",
    )
    + card(
        "Canaux d'alerte",
        '<div class="d" style="margin-top:0;margin-bottom:8px">Surveillance, compteurs et historique restent actifs : choisir où va chaque alerte. Mobile = les actions de notification du module.</div>'
        + rows(
            *[
                row("wh", n, m, btn("Persistante", "btn" if p else "ghost"), btn("Mobile", "btn" if mo else "ghost"))
                for n, m, p, mo in [
                    ("Rappels piles faibles (planifiés)", "Batteries", 1, 0),
                    ("Rétabli (rechargement ou coupure réussie)", "Sentinelle", 0, 0),
                    ("Essai raté", "Sentinelle", 1, 0),
                    ("Abandon", "Sentinelle", 1, 1),
                    ("Conteneur arrêté", "Conteneurs · notifications coupées", 1, 0),
                    ("Conteneur revenu", "Conteneurs · notifications coupées", 0, 0),
                    ("Connexion refusée depuis Internet", "Sécurité", 1, 1),
                    ("Référence cassée apparue / revenue", "Nettoyage", 1, 0),
                ]
            ]
        )
        + note(
            "Chaque alerte déclenche aussi l'événement system_hub_alert, même envoyée nulle part, pour tes automatisations."
        ),
    ),
    "",
    two=False,
)

S["ReglagesPrises"] = page(
    "Réglages",
    "Prises",
    "Réglages",
    ("n", "14 / 19 · modules et onglets"),
    "Modules, notifications et rapport hebdomadaire",
    "",
    card(
        "Alimentés par une prise · 2",
        '<div class="d" style="margin-top:0">Tant qu\'une prise est éteinte (ou indisponible), ses appareils sont éteints comme prévu : pas de rechargement, pas d\'alerte.</div><div style="height:8px"></div>'
        + rows(
            row(
                "wh",
                "Prise TV",
                "switch.prise_tv · TV du salon, Barre de son · délai 3 min",
                pill("n", "Éteinte"),
                btn("Modifier", "ghost"),
                btn("Retirer", "ghost"),
            ),
            row(
                "wh",
                "Prise bureau",
                "switch.prise_bureau · Imprimante, Écran · aussi si indisponible",
                pill("g", "Allumée"),
                btn("Modifier", "ghost"),
                btn("Retirer", "ghost"),
            ),
        )
        + '<div style="margin-top:10px">'
        + btn("Ajouter une prise")
        + "</div>",
        btn("Ajouter", "ghost"),
    )
    + '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px">'
    + card(
        "Rapport hebdo",
        '<div style="font-size:13px;line-height:1.8">Le dimanche à <span class="inp">09:00</span><br>vers <span class="inp">notify.mobile_app_phone</span> et une notification persistante</div>',
    )
    + card(
        "Affichage",
        '<div style="display:flex;align-items:center;gap:10px;font-size:13px">'
        + sw(False)
        + ' Masquer la barre du haut de Home Assistant</div><div class="lbl" style="font-size:12px;margin-top:6px">Pour les administrateurs ; les autres utilisateurs la gardent.</div>',
    )
    + "</div>\n",
    "",
    two=False,
)

# ================= YAML (unchanged content)
yaml_lines = [
    "system_hub:",
    "  modules: [containers, database, security, logs, watchdog,",
    "            marketplace, backups, purge, batteries, orphans]",
    "  watchdog:",
    "    grace_minutes: 15",
    "    attempts: 3",
    "    pause_entity: input_boolean.travaux",
    "    power_cycles:",
    "      - device: Prises du salon",
    "        plug: switch.prise_salon",
    "        minimum_unavailable: 3",
    "  batteries:",
    "    threshold: 20",
    "  logs:",
    "    error_threshold: 10",
    "  notifications:",
    "    watchdog_gave_up: [mobile, persistent]",
    "    battery_low: [persistent]",
    "  report:",
    "    weekly: sunday 09:00",
    "    target: notify.mobile_app_phone",
]
num = "".join(
    f'<div style="display:flex;{"background:#fff6e6;" if i in (8, 9, 10) else ""}"><span style="width:34px;flex:none;text-align:right;padding-right:10px;color:#9a9a9a">{i + 1}</span><span style="white-space:pre">{l}</span></div>'
    for i, l in enumerate(yaml_lines)
)
S["Yaml"] = page(
    "YAML",
    "",
    "YAML",
    ("a", "3 lignes modifiées"),
    "Toute la configuration de System Hub, validée avant d'appliquer",
    tiles(
        [("g", "valide", "vérifié à l'instant"), ("a", "3 lignes", "modifiées, pas appliquées")],
        btn("Annuler", "ghost") + btn("Appliquer"),
    ),
    card(
        "Configuration de System Hub",
        f'<div class="mono" style="font-size:13px;line-height:1.6;background:#fbfbfb;border:1px solid #e3e3e3;border-radius:8px;padding:8px 0">{num}</div>',
        "éditable · toutes les options",
    )
    + card(
        "Avant d'appliquer",
        rows(
            row(
                "am",
                "Sentinelle · nouvelle coupure par prise",
                "Prises du salon : couper switch.prise_salon dès 3 appareils hors ligne",
            ),
            row("wh", "Rechargement", "System Hub se recharge, rien d'autre ne redémarre"),
        ),
    ),
    card(
        "Synchronisation",
        '<div style="font-size:13px;line-height:1.7">Le YAML et les écrans montrent les mêmes réglages<br>Dernier changement : Réglages, il y a 2 h</div>',
    )
    + card(
        "Fichier",
        '<div style="font-size:13px;line-height:1.7">Exporter en <span class="mono">system_hub.yaml</span><br>Importer : aperçu des différences avant d\'appliquer</div><div style="display:flex;gap:6px;margin-top:8px">'
        + btn("Exporter", "ghost")
        + btn("Importer", "ghost")
        + "</div>",
    )
    + change("Nouvel onglet : tout régler d'un coup, validé avant d'appliquer ; les secrets restent des !secret."),
)

for k, v in S.items():
    open(P + k + ".dc.html", "w").write(v)
print(len(S), sorted(S))

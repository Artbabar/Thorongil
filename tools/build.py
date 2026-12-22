#!/usr/bin/env python3
"""
Thorongil — générateur du site statique (FR + EN).

Lit data/site.json (produit par tools/update.py) et data/config.json et écrit :
  index.html      (choix de la langue)
  fr.html   (page française)
  en.html   (page anglaise)

Utilisation, depuis la racine du dépôt :
    python3 tools/update.py && python3 tools/build.py
Uniquement la bibliothèque standard de Python.
"""
import html, json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, "data", "site.json"), encoding="utf-8"))
CFG = json.load(open(os.path.join(ROOT, "data", "config.json"), encoding="utf-8"))
BASE = CFG.get("base_url", "").rstrip("/")

ROLES = ["Jungle", "Mid", "Top", "ADC", "Support"]
POOL_DEFAULT = CFG.get("pool", ["Jarvan IV", "Lillia", "Graves", "Viego", "Lee Sin"])
CUR = D["season"]
SEASONS = [x for x in D["seasons"] if x == CUR or any(D["games"].get(r, {}).get(x) for r in ROLES)]
PREV = SEASONS[SEASONS.index(CUR) - 1] if CUR in SEASONS and SEASONS.index(CUR) > 0 else None
MAIN = D["accounts"][0]
TIERS = ["IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND", "MASTER", "GRANDMASTER", "CHALLENGER"]
e = html.escape

T = {
 "fr": dict(
  title="Thorongil — journal de progression League of Legends",
  desc="Le journal de progression de Thorongil, jungler EUW : saison en cours, courbe d'elo, stats par champion (KDA, CS/min, gold diff @15, vision) et arcs de progression.",
  nav=["Maintenant", "Saison", "Champions", "Journal", "À propos"],
  s1="01 — Maintenant", tag1="Welcome to the jungle.", tag2="Contrôler la forêt, gravir les sommets.",
  games="Parties", gShort="p.", cN="N — Rang", cE="E — Winrate", cS="S — Parties", cW="O — Champions",
  curve="La courbe", curveSub_dpm="Elo · {acc} · relevé sur DPM, à ±10 LP près", curveSub_api="Elo · {acc} · relevé chaque nuit via l'API Riot",
  curveAria="Courbe d'elo {s} sur {acc} : de {a} à {b}", curveEmpty="La courbe {s} démarre avec la saison : un point est ajouté chaque nuit.",
  promo="PASSAGE {tier}", gameLbl="PARTIE", tick="P. ",
  season="Saison {n}", seasonSub="02 — En cours · deux comptes fusionnés",
  terrain="Le terrain", terrainSub="Une courbe = 4 parties · ★ = pool actuel",
  mapAria="Carte topographique des champions joués en jungle en saison 26, pool marqué d'une étoile",
  poolAria="Pool jungle, cliquer pour ajouter ou retirer", poolEdit="Pool · modifier →", pShort=" P · ",
  period="Période", role="Rôle", career="Carrière", all="Tous", champs="champions",
  journalSub="04 — Contexte & arcs", ctxLbl="Contexte · S26",
  ctx="Venu du mid, passé jungle. Une saison à comprendre ce qui marche : farm, contrôle, scaling. La suivante servira à combler le reste.",
  about="À propos",
  manifesto="Devenir le jungler le plus complet possible. Engager, farmer, tempo, carry : savoir tout jouer, et choisir au bon moment.",
  showAll="Voir les {n} champions", real="tableurs", api="API Riot",
  perGame="par partie", peak="pic {v} sur {c}", vsJg="vs jungler adverse · {n} parties", visSc="{v} de score par partie",
  kpSub="aux kills de l'équipe", acrossRoles="sur 5 rôles", ptsVs="{d} pts vs {p}",
  source="Sources : {s} — API Riot ({n} parties classées et normales sur les deux comptes, mise à jour chaque nuit, dernière partie le {d}) ; saisons précédentes — tableurs personnels ; courbe d'elo — {c}.", srcDpm="relevé du graphique DPM", srcApi="rang relevé chaque nuit via l'API Riot",
  langName="Français", other="en", otherName="English", skip="Aller au contenu",
  facts=[["Comptes", "Thorongil #G2WIN · Akhilleus21 #GOD"], ["Rôles", "Jungle · mid en second"], ["Ban", "Briar, toujours"], ["Références", "Canyon · Oner · SkewMond"], ["Données", "API Riot et tableurs personnels"]],
  arcs=[
   dict(n="Arc 01", status="Succès", title="Passer Gold", text="Sortir de Silver I (97 LP) et passer Gold. Zyra a porté la montée, Graves l'a tenue ; Wukong n'a pas suivi.", champs="Zyra 74 % · Graves 56 % · Wukong 47 %", foot="Bilan : 102 p. · 58 %"),
   dict(n="Arc 02", status="Validé à moitié", title="Devenir proactif", text="Prendre l'initiative tôt. Ça marche sur les junglers d'early à mécanique — Lee Sin, Nidalee, Elise : 31 V – 14 D. Pas sur les assassins ni l'off-role : Qiyana et Jayce, 6 V – 12 D.", champs="Lee Sin 79 % · Nidalee 67 % · Elise 62 % · Qiyana 33 % · Jayce 33 %", foot="Bilan : 63 p. · 59 %"),
   dict(n="Arc 03", status="Concluant · en pause", title="Carry la jungle", text="Gagner par les ressources plutôt que par l'engage. 29 V – 18 D, le meilleur bilan des quatre arcs — mais sur de petits échantillons (Kindred 4 parties, Karthus 8). Viego et Lillia passent en S27.", champs="Karthus 75 % · Kindred 75 % · Viego 57 % · Lillia 57 %", foot="Bilan : 47 p. · 62 %"),
   dict(n="Arc 04", status="En cours", title="Préparer la S27", text="Devenir un jungler complet : un engage (Jarvan IV), un tempo (Lillia), des carrys (Graves, Viego), un playmaker (Lee Sin). Départ en Iron IV avec le Ranked Rush.", champs="Jarvan IV · Lillia · Graves · Viego · Lee Sin", foot="Pool saison 2027")]),
 "en": dict(
  title="Thorongil — a League of Legends progression journal",
  desc="Thorongil's progression journal, an EUW jungler: current season, elo curve, per-champion stats (KDA, CS/min, gold diff @15, vision) and progression arcs.",
  nav=["Now", "Season", "Champions", "Journal", "About"],
  s1="01 — Now", tag1="Welcome to the jungle.", tag2="Control the forest, climb the peaks.",
  games="Games", gShort="g.", cN="N — Rank", cE="E — Winrate", cS="S — Games", cW="W — Champions",
  curve="The climb", curveSub_dpm="Elo · {acc} · traced from DPM, within ±10 LP", curveSub_api="Elo · {acc} · recorded nightly from the Riot API",
  curveAria="{s} elo curve on {acc}: from {a} to {b}", curveEmpty="The {s} curve starts with the season: a new point is added every night.",
  promo="{tier} REACHED", gameLbl="GAME", tick="G. ",
  season="Season {n}", seasonSub="02 — Ongoing · both accounts merged",
  terrain="The terrain", terrainSub="One line = 4 games · ★ = current pool",
  mapAria="Topographic map of champions played in the jungle in season 26, pool marked with a star",
  poolAria="Jungle pool, click to add or remove", poolEdit="Pool · edit →", pShort=" G · ",
  period="Period", role="Role", career="Career", all="All", champs="champions",
  journalSub="04 — Context & arcs", ctxLbl="Context · S26",
  ctx="Came from mid, moved to jungle. A season spent understanding what works: farm, control, scaling. The next one is about filling in the rest.",
  about="About",
  manifesto="Becoming the most complete jungler I can be. Engage, farm, tempo, carry — play it all, and pick the right one at the right time.",
  showAll="Show all {n} champions", real="sheets", api="Riot API",
  perGame="per game", peak="peak {v} on {c}", vsJg="vs enemy jungler · {n} games", visSc="{v} vision score per game",
  kpSub="of team kills", acrossRoles="across 5 roles", ptsVs="{d} pts vs {p}",
  source="Sources: {s} — Riot API ({n} ranked and normal games across both accounts, updated nightly, last game on {d}); previous seasons — personal sheets; elo curve — {c}.", srcDpm="traced from the DPM graph", srcApi="rank recorded nightly from the Riot API",
  langName="English", other="fr", otherName="Français", skip="Skip to content",
  facts=[["Accounts", "Thorongil #G2WIN · Akhilleus21 #GOD"], ["Roles", "Jungle · mid second"], ["Ban", "Briar, always"], ["References", "Canyon · Oner · SkewMond"], ["Data", "Riot API and personal sheets"]],
  arcs=[
   dict(n="Arc 01", status="Success", title="Reach Gold", text="Climb out of Silver I (97 LP) and reach Gold. Zyra carried the climb, Graves held it; Wukong didn't follow.", champs="Zyra 74% · Graves 56% · Wukong 47%", foot="Total: 102 g. · 58%"),
   dict(n="Arc 02", status="Half-validated", title="Play proactive", text="Taking the initiative early. It works on mechanical early-game junglers — Lee Sin, Nidalee, Elise: 31W–14L. Not on assassins or off-role picks: Qiyana and Jayce, 6W–12L.", champs="Lee Sin 79% · Nidalee 67% · Elise 62% · Qiyana 33% · Jayce 33%", foot="Total: 63 g. · 59%"),
   dict(n="Arc 03", status="Positive · paused", title="Carry the jungle", text="Winning through resources rather than engage. 29W–18L, the best record of the four arcs — on small samples though (Kindred 4 games, Karthus 8). Viego and Lillia carry over to S27.", champs="Karthus 75% · Kindred 75% · Viego 57% · Lillia 57%", foot="Total: 47 g. · 62%"),
   dict(n="Arc 04", status="Ongoing", title="Prepare S27", text="Becoming a complete jungler: an engage (Jarvan IV), a tempo pick (Lillia), carries (Graves, Viego), a playmaker (Lee Sin). Starting from Iron IV with Ranked Rush.", champs="Jarvan IV · Lillia · Graves · Viego · Lee Sin", foot="Season 2027 pool")]),
}

ARC_STY = [("#232220", "#E4DFD3", "#3A3833", ""), ("#232220", "#E4DFD3", "#3A3833", ""),
           ("#4A5670", "#E4DFD3", "#6B7A99", ""), ("#E4DFD3", "#1B1A18", "#1B1A18", "badge")]


def num(x, d, L):
    s = f"{x:.{d}f}"
    return s.replace(".", ",") if L == "fr" else s


def signed(v):
    return ("+" if v >= 0 else "−") + str(abs(v))


def agg(seasons, roles):
    m = {}
    for r in roles:
        for se in seasons:
            for name, g, w in D["games"].get(r, {}).get(se, []):
                x = m.setdefault((name, r), {"name": name, "role": r, "g": 0, "w": 0})
                x["g"] += g
                x["w"] += w
    return list(m.values())


def total(lst):
    return sum(x["g"] for x in lst), sum(x["w"] for x in lst), len({x["name"] for x in lst})


# ---------- dessins ----------
def ring(cx, cy, rr, s1, s2):
    p = []
    for i in range(48):
        a = i / 48 * math.pi * 2
        k = 1 + 0.13 * math.sin(3 * a + s1) + 0.07 * math.sin(5 * a + s2)
        p.append(f"{cx + rr * k * math.cos(a):.1f},{cy + rr * k * 0.78 * math.sin(a):.1f}")
    return "M" + "L".join(p) + "Z"


def star(cx, cy, s):
    q = s * 0.22
    pts = [(cx, cy - s), (cx + q, cy - q), (cx + s, cy), (cx + q, cy + q), (cx, cy + s), (cx - q, cy + q), (cx - s, cy), (cx - q, cy - q)]
    return "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z"


SLOTS = [[250, 250], [640, 430], [1030, 170], [290, 460], [1150, 400], [770, 230], [520, 100], [930, 470], [90, 90], [1260, 70], [470, 300], [90, 420], [1090, 320], [720, 90]]
SLOTS_M = [[150, 110], [470, 200], [170, 300], [480, 390], [150, 490], [470, 580], [170, 680], [480, 770], [150, 860], [470, 950], [170, 1040], [480, 1130], [150, 1220], [470, 1290]]


def map_champs():
    jg = sorted(D["games"].get("Jungle", {}).get(CUR, []), key=lambda c: -c[1])
    pick = [c for c in jg if c[0] in POOL_DEFAULT]
    for c in jg:
        if len(pick) < 14 and c not in pick:
            pick.append(c)
    return sorted(pick, key=lambda c: -c[1])


def terrain_svg(L, mobile):
    t = T[L]
    slots, step, vb = (SLOTS_M, 9, "0 0 700 1350") if mobile else (SLOTS, 14, "0 0 1360 560")
    fs, fs2, sw, sw2, off = (34, 20, 7, 5, 24) if mobile else (22, 11, 5, 4, 18)
    out = [f'<svg class="{"mob" if mobile else "dsk"} terrain" viewBox="{vb}" role="img" aria-label="{e(t["mapAria"])}">']
    river = ("M-20 40 C 260 200, 120 420, 380 560 S 620 900, 360 1080 S 520 1260, 720 1330" if mobile
             else "M-20 30 C 200 110, 300 50, 470 190 S 760 300, 900 380 S 1180 470, 1380 560")
    rings, labels = [], []
    for j, (name, g, w) in enumerate(map_champs()):
        x, y = slots[j]
        wr = w / g
        cnt = max(1, math.ceil(g / 4))
        grp = [f'<g class="peak" data-champ="{e(name)}">']
        for i in range(cnt, 0, -1):
            fill = ("#E4DFD3" if wr >= 0.5 else "#6E6B52") if i == 1 else "none"
            grp.append(f'<path class="r{0 if i % 3 else 3}" d="{ring(x, y, i * step, j * 1.7, j * 2.9)}" fill="{fill}"/>')
        grp.append("</g>")
        rings.append("".join(grp))
        labels.append(
            f'<g class="lbl" data-champ="{e(name)}"><path class="st" d="{star(x + (8 if mobile else 6), y - (26 if mobile else 22), 11 if mobile else 9)}"/>'
            f'<text class="mn" x="{x + off}" y="{y + (8 if mobile else 4)}" font-size="{fs}" stroke-width="{sw}">{e(name.upper())}</text>'
            f'<text class="ms" x="{x + off}" y="{y + (32 if mobile else 20)}" font-size="{fs2}" stroke-width="{sw2}">{g}{t["pShort"]}{round(wr * 100)}%</text></g>')
    out += rings
    out.append(f'<path d="{river}" fill="none" stroke="#4A5670" stroke-width="{12 if mobile else 10}" stroke-opacity="0.5"/>')
    out += labels
    out.append("</svg>")
    return "".join(out)


def lp_name(v):
    t = min(v // 400, 7)
    if t >= 7:
        return TIERS[7]
    return f"{TIERS[t]} {['IV', 'III', 'II', 'I'][(v % 400) // 100]}"


def pretty(v):
    n = lp_name(v).split(" ")
    return " ".join([n[0].capitalize()] + n[1:]) + f" {v % 100 if v < 2800 else v - 2800} LP"


def fmt_date(d, L):
    if L == "fr":
        return f"{d[8:]}/{d[5:7]}"
    return __import__("datetime").date.fromisoformat(d).strftime("%b %-d")


def elo_svg(L, mobile):
    t = T[L]
    pts = D["elo"]["points"]
    unit = D["elo"]["unit"]
    W, top, bot = (354, 10, 280) if mobile else (1376, 20, 360)
    cls = f'{"mob" if mobile else "dsk"} elo'
    if len(pts) < 2:
        msg = e(t["curveEmpty"].format(s=CUR))
        return (f'<svg class="{cls}" viewBox="0 0 {W} 120" role="img" aria-label="{msg}">'
                f'<rect x="0" y="0" width="{W}" height="120" fill="#1F1E1B"/><text class="tk" x="{W / 2:.0f}" y="66" text-anchor="middle" font-size="{10 if mobile else 13}">{msg}</text></svg>')
    lp = [p[0] for p in pts]
    NG = len(lp) - 1
    LO = (min(lp) // 100) * 100
    HI = max(LO + 300, -(-max(lp) // 100) * 100)
    nb = (HI - LO) // 100
    ey = lambda v: bot - (v - LO) / (HI - LO) * (bot - top)
    line = "".join(("L" if i else "M") + f"{i / NG * W:.1f},{ey(v):.1f}" for i, v in enumerate(lp))
    h = (bot - top) / nb
    o = [f'<svg class="{cls}" viewBox="0 0 {W} {bot + 20}" role="img" aria-label="{e(t["curveAria"].format(s=CUR, acc=MAIN, a=pretty(lp[0]), b=pretty(lp[-1])))}">']
    for i in range(nb):
        v = LO + i * 100
        o.append(f'<rect x="0" y="{ey(v + 100):.1f}" width="{W}" height="{h:.1f}" fill="{"#232220" if i % 2 else "#1F1E1B"}"/>'
                 f'<text class="tk" x="{6 if mobile else 12}" y="{ey(v) - (5 if mobile else 8):.1f}" font-size="{9 if mobile else 10}">{lp_name(v)}</text>')
    o.append(f'<path d="{line}L{W},{bot}L0,{bot}Z" fill="#6E6B52" fill-opacity="0.45"/>')
    o.append(f'<path d="{line}" fill="none" stroke="#E4DFD3" stroke-width="{1.6 if mobile else 2}" stroke-linejoin="round"/>')
    base = min(lp[-1] // 400, 7) * 400
    cross = next((i for i in range(1, len(lp)) if lp[i] >= base and lp[i - 1] < base and all(v >= base for v in lp[i:i + 3])), None)
    if cross is not None and lp[0] < base:
        gx = cross / NG * W
        tier = TIERS[min(base // 400, 7)]
        when = (f'{t["gameLbl"]} {cross} · ' if unit == "game" else "") + fmt_date(pts[cross][1], L)
        o.append(f'<line x1="{gx:.1f}" x2="{gx:.1f}" y1="{top}" y2="{bot}" stroke="#BFB49A" stroke-dasharray="3 5"/>')
        anchor, tx = ("end", gx - (6 if mobile else 12)) if gx > W * 0.35 else ("start", gx + (6 if mobile else 12))
        o.append(f'<text class="gl" x="{tx:.1f}" y="{26 if mobile else 60}" text-anchor="{anchor}" font-size="{13 if mobile else 18}">{t["promo"].format(tier=tier)} · {when}</text>')
    if not mobile:
        o.append(f'<circle cx="{W - 6}" cy="{ey(lp[-1]):.1f}" r="6" fill="#E4DFD3"/>')
    n = 3 if mobile else 5
    for k in sorted({round(NG * j / (n - 1)) for j in range(n)}):
        a = "start" if k == 0 else ("end" if k == NG else "middle")
        lbl = f'{t["tick"]}{k}' if unit == "game" else fmt_date(pts[k][1], L)
        o.append(f'<text class="tk" x="{k / NG * W:.1f}" y="{bot + 16}" text-anchor="{a}" font-size="{9 if mobile else 10}">{lbl}</text>')
    o.append("</svg>")
    return "".join(o)


def compass():
    shades = ['#E4DFD3', '#3A3833', '#45423B', '#504C43', '#5B574C', '#666155', '#726C5F', '#7E7869', '#8B8473', '#98917F', '#BFB49A', '#E4DFD3']
    return "".join(f'<svg viewBox="0 0 28 28" aria-hidden="true" style="transform:translateZ({(i - 11) * 3}px)"><path d="M14 0L17 11L28 14L17 17L14 28L11 17L0 14L11 11Z" fill="{c}"/></svg>' for i, c in enumerate(shades))


# ---------- page ----------
def page(L):
    t = T[L]
    rank = next((r for r in D["rank"] if r["account"] == MAIN and r["queue"] == "RANKED_SOLO_5x5"), None)
    rk = f'{rank["tier"].capitalize()} {rank["rank"]}' if rank else "Unranked"
    rlp = f' · {rank["lp"]} LP' if rank else ""
    S = D["S"] or dict(n=0, k=0, d=0, a=0, kda=0, cs=0, peak=["—", 0], gd=0, gdn=0, vis=0, vsc=0, kp=0, last=D["updated"])
    EMPTY = not D["S"]
    g26, w26, c26 = total(agg([CUR], ROLES))
    wr26 = w26 / g26 * 100 if g26 else 0
    if PREV:
        g25, w25, _ = total(agg([PREV], ROLES))
        dlt = wr26 - (w25 / g25 * 100 if g25 else 0)
        vs = t["ptsVs"].format(d=("+" if dlt >= 0 else "−") + num(abs(dlt), 1, L), p=PREV)
    else:
        vs = ""
    rg = " · ".join(f"{r} {total(agg([CUR], [r]))[0]}" for r in ROLES)
    tiles = [
        (t["games"], str(g26), rg, "api", "#4A5670", "#E4DFD3"),
        ("Winrate", num(wr26, 1, L) + "%", vs, "api", "#E4DFD3", "#1B1A18"),
        ("Champions", str(c26), t["acrossRoles"], "api", "#232220", "#E4DFD3"),
        ("KDA", num(S["kda"], 2, L), f'{num(S["k"],1,L)} / {num(S["d"],1,L)} / {num(S["a"],1,L)} {t["perGame"]}', "api", "#232220", "#E4DFD3"),
        ("CS / min", num(S["cs"], 1, L), t["peak"].format(v=num(S["peak"][1], 1, L), c=S["peak"][0]), "api", "#232220", "#E4DFD3"),
        ("Gold diff @15", signed(S["gd"]), t["vsJg"].format(n=S["gdn"]), "api", "#232220", "#E4DFD3"),
        ("Vision / min", num(S["vis"], 2, L), t["visSc"].format(v=S["vsc"]), "api", "#232220", "#E4DFD3"),
        ("Participation" if L == "fr" else "Kill part.", f'{S["kp"]}%', t["kpSub"], "api", "#232220", "#E4DFD3"),
    ]
    if EMPTY:
        tiles = [(k, "—", "", src, bg, fg) for k, v, sub, src, bg, fg in tiles]
    elif not g26:
        tiles = [(k, v if i > 2 else "—", sub, src, bg, fg) for i, (k, v, sub, src, bg, fg) in enumerate(tiles)]
    tiles_html = "".join(
        f'<div class="tile" style="background:{bg};color:{fg}"><div class="m tl"><span>{e(k)}</span><span class="o7">{t[src]}</span></div>'
        f'<div><div class="n num tv">{e(v)}</div><div class="m ts">{e(sub)}</div></div></div>' for k, v, sub, src, bg, fg in tiles)

    pool_chips = "".join(f'<button type="button" class="chip" data-champ="{e(c[0])}" aria-pressed="false">{e(c[0])}</button>' for c in map_champs())
    arcs = ""
    for i, a in enumerate(t["arcs"]):
        bg, fg, rule, badge = ARC_STY[i]
        st = f'<span class="badge">{e(a["status"])}</span>' if badge else f'<span>{e(a["status"])}</span>'
        arcs += (f'<article class="arc" style="background:{bg};color:{fg}"><div class="m row"><span>{a["n"]}</span>{st}</div>'
                 f'<h3 class="n">{e(a["title"])}</h3><p>{e(a["text"])}</p>'
                 f'<div class="mt"><div class="m o7">Champions</div><div class="n ac">{e(a["champs"])}</div></div>'
                 f'<div class="m row foot" style="border-top-color:{rule}"><span>{e(a["foot"])}</span></div></article>')
    facts = "".join(f'<dt class="m mute">{e(k)}</dt><dd>{e(v)}</dd>' for k, v in t["facts"])
    nav = "".join(f'<a href="#c{i + 1}">{i + 1:02d} {e(x)}</a>' for i, x in enumerate(t["nav"]))
    other = t["other"]
    canon = f'<link rel="canonical" href="{BASE}/{L}.html">' if BASE else ""
    alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{BASE}/{x}.html">' for x in ("fr", "en")) + f'<link rel="alternate" hreflang="x-default" href="{BASE}/">' if BASE else (
        '<link rel="alternate" hreflang="fr" href="fr.html"><link rel="alternate" hreflang="en" href="en.html">')
    payload = {"lang": L, "games": D["games"], "adv": D["adv"], "cur": CUR, "seasons": SEASONS, "pool": POOL_DEFAULT,
               "t": {k: t[k] for k in ("career", "all", "champs", "showAll", "gShort", "role", "games")}}
    src_note = t["source"].format(s=CUR, n=S["n"], d=fmt_date(S["last"], L), c=t["srcDpm"] if D["elo"]["source"] == "dpm" else t["srcApi"])
    sub = (t["curveSub_dpm"] if D["elo"]["source"] == "dpm" else t["curveSub_api"]).format(acc=MAIN.replace("#", " #"))
    stabs = "".join(f'<button type="button" class="tab" data-s="{x}" aria-pressed="{str(x == CUR).lower()}">{x}</button>' for x in SEASONS)

    return f"""<!doctype html>
<html lang="{L}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t["title"])}</title>
<meta name="description" content="{e(t["desc"])}">
{canon}{alts}
<meta property="og:title" content="{e(t["title"])}">
<meta property="og:description" content="{e(t["desc"])}">
<meta property="og:type" content="website">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo+Narrow:wght@500;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="site.css">
</head>
<body>
<a class="skip m" href="#c1">{t["skip"]}</a>
<svg aria-hidden="true" width="0" height="0" style="position:absolute"><defs>
<filter id="rough"><feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="3" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="5"/></filter>
<filter id="grain"><feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="3" stitchTiles="stitch"/><feColorMatrix type="saturate" values="0"/></filter>
</defs></svg>
<svg class="grain" aria-hidden="true"><rect width="100%" height="100%" filter="url(#grain)"/></svg>
<div class="wrap">
<header class="m hdr">
<nav aria-label="Navigation">{nav}</nav>
<a href="#c1" class="n logo">THORONGIL</a>
<div class="right"><span class="mute">Jungle club · {CUR} · {rk}{rlp}</span>
<a class="tab lang" href="{other}.html" hreflang="{other}" lang="{other}">{other.upper()}</a></div>
</header>
<main>
<section id="c1">
<div class="m mute">{t["s1"]}</div>
<h1 class="n rough hero-t">THORONGIL</h1>
<div class="hero">
<div>
<p class="n tag">{e(t["tag1"])}<br><span class="mute">{e(t["tag2"])}</span></p>
<div class="m mute acc">Thorongil #G2WIN — Akhilleus21 #GOD</div>
<div class="chips3">
<div style="background:#4A5670"><div class="m">{t["games"]}</div><div class="n big">{g26}</div></div>
<div style="background:#6E6B52;transform:translateY(10px)"><div class="m">Elo</div><div class="n big">{rk}</div></div>
<div style="background:#BFB49A;color:#1B1A18"><div class="m">Winrate</div><div class="n big">{round(wr26)}%</div></div>
</div>
</div>
<div class="compass" aria-hidden="true">
<div class="starwrap"><div class="rot3d">{compass()}</div></div>
<div class="cp n-"><div class="m mute">{t["cN"]}</div><div class="n cv2">{rk}</div></div>
<div class="cp e-"><div class="m mute">{t["cE"]}</div><div class="n cv">{round(wr26)}%</div></div>
<div class="cp s-"><div class="n cv2">{g26}</div><div class="m mute">{t["cS"]}</div></div>
<div class="cp w-"><div class="m mute">{t["cW"]}</div><div class="n cv">{c26}</div></div>
</div>
</div>
<div class="curve">
<div class="hrow"><h2 class="n h3">{e(t["curve"])}</h2><span class="m mute">{e(sub)}</span></div>
{elo_svg(L, False)}{elo_svg(L, True)}
</div>
</section>

<section id="c2">
<div class="sec"><h2 class="n h2">{e(t["season"].format(n=CUR[1:]))}</h2><span class="m mute">{e(t["seasonSub"])}</span></div>
<div class="tiles">{tiles_html}</div>
<div class="hrow mt64"><h3 class="n h3">{e(t["terrain"])}</h3><span class="m mute">{e(t["terrainSub"])}</span></div>
{terrain_svg(L, False)}{terrain_svg(L, True)}
<div class="pool" role="group" aria-label="{e(t["poolAria"])}"><span class="m mute">{e(t["poolEdit"])}</span>{pool_chips}</div>
</section>

<section id="c3">
<div class="sec"><h2 class="n h2">Champions</h2><span class="m mute" id="countLabel"></span></div>
<div class="filters">
<div role="group" aria-label="{e(t["period"])}" class="tabs" id="seasonTabs">
{stabs}<button type="button" class="tab" data-s="Career" aria-pressed="false">{e(t["career"])}</button>
</div>
<div role="group" aria-label="{e(t["role"])}" class="tabs" id="roleTabs">
<button type="button" class="tab" data-r="All" aria-pressed="true">{e(t["all"])}</button>{"".join(f'<button type="button" class="tab" data-r="{r}" aria-pressed="false">{r}</button>' for r in ROLES)}
</div>
</div>
<div class="tbl"><table class="t">
<thead><tr><th scope="col" style="width:19%">Champion</th><th scope="col" style="width:9%">{e(t["role"])}</th><th scope="col" class="r" style="width:8%">{e(t["games"])}</th><th scope="col" style="width:17%">Winrate</th><th scope="col" style="width:17%">KDA (K / D / A)</th><th scope="col" class="r" style="width:9%">CS/min</th><th scope="col" class="r" style="width:11%">Gold diff @15</th><th scope="col" class="r" style="width:10%">Vision/min</th></tr></thead>
<tbody id="rows"></tbody></table></div>
<div class="cards" id="cards"></div>
<button type="button" class="tab more" id="more" hidden></button>
</section>

<section id="c4">
<div class="sec"><h2 class="n h2">Journal</h2><span class="m mute">{e(t["journalSub"])}</span></div>
<div class="ctx"><div class="m mute">{e(t["ctxLbl"])}</div><p class="ctxp">{e(t["ctx"])}</p></div>
<div class="arcs">{arcs}</div>
</section>

<section id="c5">
<div class="sec"><h2 class="n h2">{e(t["about"])}</h2><span class="m mute">05</span></div>
<div class="about"><p class="n rough mani">{e(t["manifesto"])}</p><dl>{facts}</dl></div>
</section>
</main>
<footer class="m foot">
<span class="n logo">THORONGIL</span>
<span class="src">{e(src_note)}</span>
<span class="legal">Thorongil isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games and all associated properties are trademarks or registered trademarks of Riot Games, Inc.</span>
</footer>
</div>
<script type="application/json" id="data">{json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")}</script>
<script src="site.js" defer></script>
</body>
</html>
"""


def root_index():
    alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{BASE}/{x}.html">' for x in ("fr", "en")) if BASE else ""
    return f"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Thorongil</title>
{alts}
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#1B1A18;color:#E4DFD3;font:14px 'IBM Plex Mono',monospace}}a{{color:#E4DFD3;margin:0 12px;letter-spacing:.1em}}</style>
<script>
(function(){{try{{var l=(navigator.language||'fr').slice(0,2).toLowerCase();location.replace(l==='fr'?'fr.html':'en.html');}}catch(e){{}}}})();
</script>
</head>
<body><p>THORONGIL — <a href="fr.html" hreflang="fr">Français</a> <a href="en.html" hreflang="en">English</a></p></body>
</html>
"""


def sitemap():
    if not BASE:
        return None
    urls = "".join(f'<url><loc>{BASE}/{L}.html</loc>' + "".join(f'<xhtml:link rel="alternate" hreflang="{x}" href="{BASE}/{x}.html"/>' for x in ("fr", "en")) + '</url>' for L in ("fr", "en"))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">{urls}</urlset>\n'


if __name__ == "__main__":
    for L in ("fr", "en"):
        open(os.path.join(ROOT, L + ".html"), "w", encoding="utf-8").write(page(L))
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(root_index())
    sm = sitemap()
    if sm:
        open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(sm)
        open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    print("Site généré : index.html, fr.html, en.html" + (" + sitemap.xml" if sm else ""))

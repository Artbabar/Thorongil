#!/usr/bin/env python3
"""
Thorongil — mise à jour des données (lancée chaque nuit par GitHub Actions).

1. Récupère uniquement les NOUVELLES parties des comptes listés dans data/config.json
   (classées + normales) et les ajoute à data/matches.csv.
2. Enregistre le rang du jour dans data/lp_history.csv (une ligne par jour et par compte).
3. Calcule data/site.json, lu ensuite par tools/build.py.

La clé Riot est lue dans la variable d'environnement RIOT_API_KEY (secret GitHub).
Sans clé, le script saute l'étape 1-2 et recalcule seulement site.json.
Uniquement la bibliothèque standard de Python.
"""
import csv, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
CFG = json.load(open(os.path.join(DATA, "config.json"), encoding="utf-8"))
KEY = os.environ.get("RIOT_API_KEY", "").strip()
REGION, PLATFORM = CFG.get("region", "europe"), CFG.get("platform", "euw1")
QUEUES = {int(k): v for k, v in CFG["queues"].items()}
PAUSE = 1.25
FIELDS = ["match_id", "account", "queue", "date", "ts", "champion", "role", "win", "kills", "deaths", "assists",
          "cs", "cs_min", "gold_diff_15", "vision", "vision_min", "kill_part", "duration_min"]
MATCHES = os.path.join(DATA, "matches.csv")
LPH = os.path.join(DATA, "lp_history.csv")
LPH_FIELDS = ["date", "account", "queue", "tier", "rank", "lp", "wins", "losses"]
TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")


# ---------------- API ----------------
def get(url):
    for attempt in range(6):
        req = urllib.request.Request(url, headers={"X-Riot-Token": KEY, "User-Agent": "Thorongil/2.0 (github.com/artbabar/Thorongil)"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(PAUSE)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", "10")) + 1
                print(f"  limite atteinte, pause {wait}s")
                time.sleep(wait)
                continue
            if e.code in (500, 502, 503, 504):
                time.sleep(5 * (attempt + 1))
                continue
            if e.code in (401, 403):
                sys.exit("Clé Riot refusée (401/403) : vérifie le secret RIOT_API_KEY du dépôt.")
            if e.code == 404:
                return None
            raise
        except urllib.error.URLError:
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("Échec répété sur " + url.split("?")[0])


def read_csv(path, fields):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def season_starts():
    return [(s["id"], int(datetime.strptime(s["start"], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())) for s in CFG["seasons"]]


def fetch():
    rows = read_csv(MATCHES, FIELDS)
    known = {r["match_id"] for r in rows}
    hist = read_csv(LPH, LPH_FIELDS)
    first_api = next(ts for sid, ts in season_starts() if sid == CFG["api_from"])
    added = 0
    for acc in CFG["accounts"]:
        name, tag = acc.split("#")
        a = get(f"https://{REGION}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/{urllib.parse.quote(name)}/{urllib.parse.quote(tag)}")
        if not a:
            print(f"Compte introuvable : {acc}")
            continue
        puuid = a["puuid"]
        # rang du jour
        for e in get(f"https://{PLATFORM}.api.riotgames.com/lol/league/v4/entries/by-puuid/{puuid}") or []:
            hist = [h for h in hist if not (h["date"] == TODAY and h["account"] == acc and h["queue"] == e.get("queueType"))]
            hist.append({"date": TODAY, "account": acc, "queue": e.get("queueType"), "tier": e.get("tier"), "rank": e.get("rank"),
                         "lp": e.get("leaguePoints"), "wins": e.get("wins"), "losses": e.get("losses")})
        # nouvelles parties
        mine = [int(r["ts"]) for r in rows if r["account"] == acc and r.get("ts")]
        start = max(first_api, (max(mine) - 3 * 86400) if mine else first_api)
        ids = []
        for q in QUEUES:
            s = 0
            while True:
                batch = get(f"https://{REGION}.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids?startTime={start}&queue={q}&start={s}&count=100") or []
                ids += batch
                if len(batch) < 100:
                    break
                s += 100
        new = [i for i in dict.fromkeys(ids) if i not in known]
        print(f"{acc} : {len(new)} nouvelle(s) partie(s)")
        for mid in new:
            m = get(f"https://{REGION}.api.riotgames.com/lol/match/v5/matches/{mid}")
            if not m:
                continue
            info = m["info"]
            known.add(mid)
            if info.get("gameDuration", 0) < 300:
                continue
            parts = info["participants"]
            me = next((p for p in parts if p["puuid"] == puuid), None)
            if not me:
                continue
            pos = me.get("teamPosition")
            opp = next((p for p in parts if p["teamId"] != me["teamId"] and pos and p.get("teamPosition") == pos), None)
            minutes = info["gameDuration"] / 60
            team_kills = sum(p["kills"] for p in parts if p["teamId"] == me["teamId"]) or 1
            gd15 = ""
            if opp and info["gameDuration"] >= 15 * 60:
                tl = get(f"https://{REGION}.api.riotgames.com/lol/match/v5/matches/{mid}/timeline") or {}
                fr = tl.get("info", {}).get("frames", [])
                if len(fr) > 15:
                    pf = fr[15]["participantFrames"]
                    gd15 = pf[str(me["participantId"])]["totalGold"] - pf[str(opp["participantId"])]["totalGold"]
            cs = me["totalMinionsKilled"] + me["neutralMinionsKilled"]
            ts = int(info["gameStartTimestamp"] / 1000)
            rows.append({"match_id": mid, "account": acc, "queue": QUEUES.get(info.get("queueId"), info.get("queueId")),
                         "date": time.strftime("%Y-%m-%d", time.gmtime(ts)), "ts": ts, "champion": me["championName"], "role": pos or "?",
                         "win": int(me["win"]), "kills": me["kills"], "deaths": me["deaths"], "assists": me["assists"],
                         "cs": cs, "cs_min": round(cs / minutes, 2), "gold_diff_15": gd15, "vision": me["visionScore"],
                         "vision_min": round(me["visionScore"] / minutes, 2), "kill_part": round((me["kills"] + me["assists"]) / team_kills, 3),
                         "duration_min": round(minutes, 1)})
            added += 1
    rows.sort(key=lambda r: (int(r["ts"]), r["match_id"]))
    write_csv(MATCHES, FIELDS, rows)
    hist.sort(key=lambda h: (h["date"], h["account"], h["queue"] or ""))
    write_csv(LPH, LPH_FIELDS, hist)
    print(f"{added} partie(s) ajoutée(s).")


# ---------------- calculs ----------------
OV = {"MonkeyKing": "Wukong", "DrMundo": "Dr. Mundo", "KSante": "K'Santé", "Belveth": "Bel'Veth", "Chogath": "Cho'Gath",
      "Khazix": "Kha'Zix", "Nunu": "Nunu & Willump", "Leblanc": "LeBlanc", "FiddleSticks": "Fiddlesticks", "RekSai": "Rek'Sai",
      "KogMaw": "Kog'Maw", "Velkoz": "Vel'Koz", "Kaisa": "Kai'Sa", "JarvanIV": "Jarvan IV", "TahmKench": "Tahm Kench",
      "MasterYi": "Master Yi", "MissFortune": "Miss Fortune", "XinZhao": "Xin Zhao", "AurelionSol": "Aurelion Sol",
      "TwistedFate": "Twisted Fate", "LeeSin": "Lee Sin", "RenataGlasc": "Renata Glasc", "Renata": "Renata Glasc"}
RM = {"JUNGLE": "Jungle", "MIDDLE": "Mid", "TOP": "Top", "BOTTOM": "ADC", "UTILITY": "Support"}
TIERS = ["IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND", "MASTER", "GRANDMASTER", "CHALLENGER"]
DIVS = {"IV": 0, "III": 1, "II": 2, "I": 3}


def nm(c):
    return OV.get(c) or re.sub(r"(?<=[a-z])(?=[A-Z])", " ", c)


def abs_lp(tier, rank, lp):
    t = TIERS.index(tier)
    return (2800 if t >= 7 else t * 400 + DIVS.get(rank, 0) * 100) + int(lp)


def season_of(ts, starts):
    cur = None
    for sid, st in starts:
        if ts >= st:
            cur = sid
    return cur


def compute():
    starts = season_starts()
    ids = [s for s, _ in starts]
    cur = ids[-1]
    sheets = json.load(open(os.path.join(DATA, "sheets.json"), encoding="utf-8"))
    api_seasons = ids[ids.index(CFG["api_from"]):]
    rows = read_csv(MATCHES, FIELDS)
    for r in rows:
        r["season"] = season_of(int(r["ts"]), starts)
    # parties par champion / rôle / saison
    games = {role: {s: v for s, v in d.items() if s not in api_seasons} for role, d in sheets.items()}
    cnt = {}
    for r in rows:
        if r["season"] not in api_seasons or r["role"] not in RM:
            continue
        k = (RM[r["role"]], r["season"], nm(r["champion"]))
        g, w = cnt.get(k, (0, 0))
        cnt[k] = (g + 1, w + int(r["win"]))
    for (role, s, name), (g, w) in cnt.items():
        games.setdefault(role, {}).setdefault(s, []).append([name, g, w])
    for d in games.values():
        for s in d:
            d[s].sort(key=lambda x: -x[1])
    # stats détaillées par saison API (KDA, CS/min, gold diff @15, vision)
    def detail(sub):
        adv = {}
        for r in sub:
            if r["role"] not in RM:
                continue
            a = adv.setdefault(nm(r["champion"]) + "|" + RM[r["role"]], dict(g=0, w=0, k=0, d=0, a=0, cs=0, vis=0, gd=0, gn=0))
            a["g"] += 1; a["w"] += int(r["win"]); a["k"] += int(r["kills"]); a["d"] += int(r["deaths"]); a["a"] += int(r["assists"])
            a["cs"] += float(r["cs_min"]); a["vis"] += float(r["vision_min"])
            if r["gold_diff_15"] != "":
                a["gd"] += int(r["gold_diff_15"]); a["gn"] += 1
        return {k: [a["g"], a["w"], round(a["k"] / a["g"], 1), round(a["d"] / a["g"], 1), round(a["a"] / a["g"], 1),
                    round((a["k"] + a["a"]) / max(a["d"], 1), 2), round(a["cs"] / a["g"], 1),
                    round(a["gd"] / a["gn"]) if a["gn"] else None, round(a["vis"] / a["g"], 2)] for k, a in adv.items()}
    ADVS = {s: detail([r for r in rows if r["season"] == s]) for s in api_seasons}
    cr = [r for r in rows if r["season"] == cur]
    ADV = ADVS.get(cur, {})
    S = None
    if cr:
        n = len(cr)
        K = sum(int(r["kills"]) for r in cr); D = sum(int(r["deaths"]) for r in cr); A = sum(int(r["assists"]) for r in cr)
        jg = [r for r in cr if r["role"] == "JUNGLE" and r["gold_diff_15"] != ""]
        peaks = [(k, v) for k, v in ADV.items() if v[0] >= 5] or list(ADV.items())
        pk = max(peaks, key=lambda x: x[1][6])
        S = dict(n=n, k=round(K / n, 1), d=round(D / n, 1), a=round(A / n, 1), kda=round((K + A) / max(D, 1), 2),
                 cs=round(sum(float(r["cs_min"]) for r in cr) / n, 1), peak=[pk[0].split("|")[0], pk[1][6]],
                 gd=round(sum(int(r["gold_diff_15"]) for r in jg) / len(jg)) if jg else 0, gdn=len(jg),
                 vis=round(sum(float(r["vision_min"]) for r in cr) / n, 2), vsc=round(sum(int(r["vision"]) for r in cr) / n),
                 kp=round(sum(float(r["kill_part"]) for r in cr) / n * 100), first=cr[0]["date"], last=cr[-1]["date"])
    # rang : dernière ligne connue de chaque compte
    hist = read_csv(LPH, LPH_FIELDS)
    rank = {}
    for h in hist:
        rank[(h["account"], h["queue"])] = h
    rank = [dict(account=a, queue=q, tier=h["tier"], rank=h["rank"], lp=int(h["lp"]), wins=int(h["wins"]), losses=int(h["losses"]), date=h["date"])
            for (a, q), h in sorted(rank.items())]
    # courbe d'elo de la saison en cours (compte principal, Solo/Duo)
    main = CFG["accounts"][0]
    cur_start = dict(starts)[cur]
    snaps = [h for h in hist if h["account"] == main and h["queue"] == "RANKED_SOLO_5x5"
             and int(datetime.strptime(h["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()) >= cur_start]
    dpm_path = os.path.join(DATA, f"elo_{cur}_dpm.json")
    if os.path.exists(dpm_path):
        dpm = json.load(open(dpm_path, encoding="utf-8"))
        elo = {"unit": "game", "source": "dpm", "points": [[v, d] for v, d in zip(dpm["lp"], [dpm["dates"][0]] + dpm["dates"])]}
    else:
        elo = {"unit": "day", "source": "api", "points": [[abs_lp(h["tier"], h["rank"], h["lp"]), h["date"]] for h in snaps]}
    site = {"updated": TODAY, "season": cur, "seasons": ids, "api_seasons": api_seasons, "accounts": CFG["accounts"],
            "games": games, "adv": ADVS, "S": S, "rank": rank, "elo": elo}
    json.dump(site, open(os.path.join(DATA, "site.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(f"site.json : saison {cur}, {len(cr)} parties, {len(ADV)} champion/rôle en {cur}, {len(elo['points'])} points d'elo.")


if __name__ == "__main__":
    if KEY:
        fetch()
    else:
        print("Pas de RIOT_API_KEY : données non rafraîchies, recalcul seulement.")
    compute()

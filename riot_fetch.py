#!/usr/bin/env python3
"""
Thorongil — récupère les parties classées de la saison sur tes comptes Riot
et calcule, par champion et par rôle : V/D, KDA, CS/min, gold diff @15, vision/min,
participation aux kills.

Uniquement la bibliothèque standard de Python : aucune installation nécessaire.

Utilisation (Terminal, dans le dossier du fichier) :
    RIOT_API_KEY=RGAPI-xxxx python3 riot_fetch.py

Le script reprend là où il s'est arrêté si tu le relances : chaque partie
téléchargée est gardée dans thorongil-data/cache/.
"""
import csv, json, os, sys, time, urllib.error, urllib.parse, urllib.request

ACCOUNTS = [("Thorongil", "G2WIN"), ("Akhilleus21", "GOD")]
REGION = "europe"          # routage Account-V1 / Match-V5 pour l'EUW
PLATFORM = "euw1"          # routage League-V4
SEASON_START = 1767830400  # 8 janvier 2026, 00:00 UTC (début de la S26)
QUEUES = {420: "Solo/Duo", 440: "Flex", 400: "Normal Draft", 430: "Normal Blind", 480: "Swiftplay", 490: "Quickplay"}
OUT = "thorongil-data"
PAUSE = 1.3                # clé de dev : 100 requêtes / 2 min -> ~1 requête / 1,2 s

KEY = os.environ.get("RIOT_API_KEY") or input("Clé API Riot (RGAPI-...) : ").strip()


def get(url):
    for attempt in range(6):
        req = urllib.request.Request(url, headers={"X-Riot-Token": KEY, "User-Agent": "Thorongil/1.0 (riot_fetch.py)"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(PAUSE)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", "10")) + 1
                print(f"  limite atteinte, pause {wait}s…")
                time.sleep(wait)
                continue
            if e.code in (500, 502, 503, 504):
                time.sleep(5 * (attempt + 1))
                continue
            if e.code in (401, 403):
                sys.exit("Clé refusée (401/403) : elle a peut-être expiré. Régénère-la sur developer.riotgames.com.")
            if e.code == 404:
                return None
            raise
        except urllib.error.URLError:
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("Échec répété sur " + url)


def cached(name, url):
    path = os.path.join(OUT, "cache", name)
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    data = get(url)
    if data is not None:
        with open(path, "w") as f:
            json.dump(data, f)
    return data


def main():
    os.makedirs(os.path.join(OUT, "cache"), exist_ok=True)
    rows, ranks = [], []

    for name, tag in ACCOUNTS:
        acc = get(f"https://{REGION}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/"
                  f"{urllib.parse.quote(name)}/{urllib.parse.quote(tag)}")
        if not acc:
            print(f"Compte introuvable : {name}#{tag}")
            continue
        puuid = acc["puuid"]
        print(f"\n{name}#{tag}")

        league = get(f"https://{PLATFORM}.api.riotgames.com/lol/league/v4/entries/by-puuid/{puuid}") or []
        for e in league:
            ranks.append({"account": f"{name}#{tag}", "queue": e.get("queueType"), "tier": e.get("tier"),
                          "rank": e.get("rank"), "lp": e.get("leaguePoints"),
                          "wins": e.get("wins"), "losses": e.get("losses")})

        ids = []
        for q in QUEUES:
            start = 0
            while True:
                batch = get(f"https://{REGION}.api.riotgames.com/lol/match/v5/matches/by-puuid/{puuid}/ids"
                            f"?startTime={SEASON_START}&queue={q}&start={start}&count=100") or []
                ids += batch
                if len(batch) < 100:
                    break
                start += 100
        print(f"  {len(ids)} parties classées depuis le début de la saison")

        for i, mid in enumerate(ids, 1):
            m = cached(mid + ".json", f"https://{REGION}.api.riotgames.com/lol/match/v5/matches/{mid}")
            if not m:
                continue
            info = m["info"]
            if info.get("gameDuration", 0) < 300:   # remakes
                continue
            parts = info["participants"]
            me = next((p for p in parts if p["puuid"] == puuid), None)
            if not me:
                continue
            opp = next((p for p in parts if p["teamId"] != me["teamId"]
                        and p.get("teamPosition") == me.get("teamPosition") and me.get("teamPosition")), None)
            minutes = info["gameDuration"] / 60
            team_kills = sum(p["kills"] for p in parts if p["teamId"] == me["teamId"]) or 1

            gd15 = ""
            if opp and info["gameDuration"] >= 15 * 60:
                tl = cached(mid + "_tl.json", f"https://{REGION}.api.riotgames.com/lol/match/v5/matches/{mid}/timeline")
                frames = (tl or {}).get("info", {}).get("frames", [])
                if len(frames) > 15:
                    pf = frames[15]["participantFrames"]
                    gd15 = pf[str(me["participantId"])]["totalGold"] - pf[str(opp["participantId"])]["totalGold"]

            cs = me["totalMinionsKilled"] + me["neutralMinionsKilled"]
            rows.append({
                "match_id": mid, "account": f"{name}#{tag}", "queue": QUEUES.get(info.get("queueId"), info.get("queueId")),
                "date": time.strftime("%Y-%m-%d", time.gmtime(info["gameStartTimestamp"] / 1000)),
                "champion": me["championName"], "role": me.get("teamPosition") or "?",
                "win": int(me["win"]), "kills": me["kills"], "deaths": me["deaths"], "assists": me["assists"],
                "cs": cs, "cs_min": round(cs / minutes, 2), "gold_diff_15": gd15,
                "vision": me["visionScore"], "vision_min": round(me["visionScore"] / minutes, 2),
                "kill_part": round((me["kills"] + me["assists"]) / team_kills, 3),
                "duration_min": round(minutes, 1),
            })
            if i % 25 == 0:
                print(f"  {i}/{len(ids)}")

    rows.sort(key=lambda r: r["date"])
    with open(os.path.join(OUT, "matches.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["match_id"])
        w.writeheader()
        w.writerows(rows)

    champs = {}
    for r in rows:
        c = champs.setdefault((r["champion"], r["role"]), {"champion": r["champion"], "role": r["role"], "games": 0,
                                                          "wins": 0, "k": 0, "d": 0, "a": 0, "cs_min": 0, "vision_min": 0,
                                                          "kp": 0, "gd15_sum": 0, "gd15_n": 0})
        c["games"] += 1; c["wins"] += r["win"]
        c["k"] += r["kills"]; c["d"] += r["deaths"]; c["a"] += r["assists"]
        c["cs_min"] += r["cs_min"]; c["vision_min"] += r["vision_min"]; c["kp"] += r["kill_part"]
        if r["gold_diff_15"] != "":
            c["gd15_sum"] += r["gold_diff_15"]; c["gd15_n"] += 1
    summary = []
    for c in champs.values():
        g = c["games"]
        summary.append({"champion": c["champion"], "role": c["role"], "games": g, "wins": c["wins"],
                        "winrate": round(c["wins"] / g, 3),
                        "kills": round(c["k"] / g, 1), "deaths": round(c["d"] / g, 1), "assists": round(c["a"] / g, 1),
                        "kda": round((c["k"] + c["a"]) / max(c["d"], 1), 2),
                        "cs_min": round(c["cs_min"] / g, 1), "vision_min": round(c["vision_min"] / g, 2),
                        "kill_part": round(c["kp"] / g, 2),
                        "gold_diff_15": round(c["gd15_sum"] / c["gd15_n"]) if c["gd15_n"] else None})
    summary.sort(key=lambda s: -s["games"])
    with open(os.path.join(OUT, "champions.json"), "w") as f:
        json.dump({"generated": time.strftime("%Y-%m-%d %H:%M"), "rank": ranks, "champions": summary},
                  f, ensure_ascii=False, indent=1)

    print(f"\nTerminé : {len(rows)} parties.")
    print(f"→ {OUT}/matches.csv  (une ligne par partie)")
    print(f"→ {OUT}/champions.json  (stats par champion et par rôle + rang actuel)")


if __name__ == "__main__":
    main()

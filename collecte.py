"""Note les prix de l'hôtel des ventes WoW Forever, EU PvP Horde, heure par heure.

Une seule demande à auctionhouse.tk.gg rend les 24 dernières heures de tous les objets.
Seules les heures pas encore notées sont gardées : un passage manqué ne perd rien.
"""
import gzip, json, os, sys, time, urllib.request

MARCHE = "eu-2-113"
SOURCE = os.environ.get("SOURCE", "https://auctionhouse.tk.gg/api/m/" + MARCHE)
H = 3600


def lire():
    if not SOURCE.startswith("https://"):
        return json.load(open(SOURCE, encoding="utf-8"))
    for essai in range(3):
        try:
            r = urllib.request.Request(SOURCE, headers={"User-Agent": "auctionator-companion/2.0", "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(r, timeout=60) as rep:
                b = rep.read()
            return json.loads(gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b)
        except Exception as e:
            print("essai", essai + 1, ":", e)
            if essai == 2:
                raise
            time.sleep(60)


def main():
    index = json.load(open("index.json", encoding="utf-8")) if os.path.exists("index.json") else {"marche": MARCHE, "fichiers": []}
    connues = {h for f in index["fichiers"] for h in f["heures"]}
    d = lire()
    if not d.get("t") or len(d["items"]) < 1000:
        sys.exit("réponse incomplète : rien n'est noté")
    fin = int(d["t"] // 1000 // H * H)
    if time.time() - fin > 12 * H and SOURCE.startswith("https://"):
        sys.exit("la source n'avance plus : rien n'est noté")  # GitHub prévient par courriel
    n = len(d["items"][0]["s"])
    # une heure compte si au moins 1000 objets y ont un prix ; Blizzard en saute parfois une
    garder = []
    for i in range(n):
        h = fin - (n - 1 - i) * H
        if h not in connues and sum(o["s"][i] is not None for o in d["items"]) >= 1000:
            garder.append((h, i))
    if not garder:
        print("rien de nouveau")
        return
    objets = {}
    for o in d["items"]:
        prix = [o["s"][i] for _, i in garder]
        if any(p is not None for p in prix):
            objets[str(o["id"])] = [prix, [o["v"][i] for _, i in garder]]  # prix mini, unités vendues (estimées)
    heures = [h for h, _ in garder]
    nom = time.strftime("prix/%Y/%m/%d-%H.json.gz", time.gmtime(heures[-1]))
    os.makedirs(os.path.dirname(nom), exist_ok=True)
    texte = json.dumps({"heures": heures, "objets": objets}, separators=(",", ":")).encode()
    with open(nom, "wb") as f:
        f.write(gzip.compress(texte, 9, mtime=0))
    index["fichiers"].append({"nom": nom, "heures": heures})
    with open("index.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, separators=(",", ":"))
    print(len(heures), "heures,", len(objets), "objets,", os.path.getsize(nom), "octets")


main()

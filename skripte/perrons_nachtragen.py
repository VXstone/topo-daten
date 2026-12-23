"""Fehlende Perrons in bestehende Werkstatt-Ausschnitte nachtragen (T0 «Perrons», 23.12.2026).

  python3 skripte/perrons_nachtragen.py schweiz_bahn.json.gz spurplan/werkstatt/ne/colombier.json [weitere …] [--nur-zeigen]

Die Ausschnitte Olten, Thun und Neuchâtel (Oktober, Colab) enthalten einen Teil der Perrons nicht (Mittelperrons, die in OSM
Flächen mit Loch sind). Ganz neu schneiden hiesse auch andere Gleise und fremde Bahnhöfe im Ausschnitt; hier kommen nur die
Perrons dazu, die zum Bahnhof der Datei gehören: Umriss im Mittel < 12 m an einem Gleis des Ausschnitts, nächster
Bahnhof/Halt in OSM ist der Bahnhof der Datei (Dateiname). Gleise, Weichen und ihre Tags (auch Gleisnummern) bleiben gleich.
"""
import gzip, json, math, os, re, sys, unicodedata

KY, KX = 110540.0, 111320.0 * math.cos(math.radians(47.0))
xy = lambda g: (g["lon"] * KX, g["lat"] * KY)


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def ist_perron(e):
    t = e.get("tags", {})
    return e["type"] == "way" and (t.get("railway") == "platform" or (t.get("public_transport") == "platform" and t.get("train") == "yes"))


def abstand(p, linie):
    best = 1e9
    for (ax, ay), (bx, by) in zip(linie, linie[1:]):
        dx, dy = bx - ax, by - ay
        q = dx * dx + dy * dy
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / q)) if q else 0.0
        best = min(best, math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy))
    return best


def fehlende(ausschnitt, schweiz, name):
    ids = {(e["type"], e["id"]) for e in ausschnitt}
    gleise = [[xy(g) for g in e["geometry"]] for e in ausschnitt if e["type"] == "way" and e.get("tags", {}).get("railway") == "rail"]
    pkt = [p for l in gleise for p in l]
    x0, x1, y0, y1 = min(p[0] for p in pkt), max(p[0] for p in pkt), min(p[1] for p in pkt), max(p[1] for p in pkt)
    halte = [(e["lon"] * KX, e["lat"] * KY, e["tags"].get("name", "")) for e in schweiz
             if e["type"] == "node" and e.get("tags", {}).get("railway") in ("station", "halt")]
    neu = []
    for e in schweiz:
        if not ist_perron(e) or ("way", e["id"]) in ids: continue
        pp = [xy(g) for g in e["geometry"]]
        mx, my = sum(p[0] for p in pp) / len(pp), sum(p[1] for p in pp) / len(pp)
        if not (x0 <= mx <= x1 and y0 <= my <= y1): continue
        if slug(min(halte, key=lambda h: math.hypot(h[0] - mx, h[1] - my))[2]) != name: continue
        d = sorted(min(abstand(p, l) for l in gleise) for p in pp)
        if d[len(d) // 2] < 12: neu.append(e)
    return neu


def main(argv):
    zeigen = "--nur-zeigen" in argv
    dateien = [a for a in argv[1:] if not a.startswith("--")]
    with gzip.open(argv[0], "rt", encoding="utf-8") as f: schweiz = json.load(f)["elements"]
    for p in dateien:
        roh = open(p, encoding="utf-8").read(); d = json.loads(roh)
        neu = fehlende(d["elements"], schweiz, os.path.splitext(os.path.basename(p))[0])
        print(p, [(e["id"], e["tags"].get("ref")) for e in neu] or "vollständig")
        if neu and not zeigen:
            d["elements"] += neu
            json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1:])

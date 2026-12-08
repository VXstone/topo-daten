"""Pilot P0: heutigen Plan und SAT-Plan mit denselben Prüfungen messen (grundpruefung.py G0, id_topologie.py GG/HT auf IDs).

  python3 pilot/vergleich.py --osm schweiz_bahn.json.gz --heute <ordner mit <st>.svg, grundpruefung_<st>.json, netz_<st>.json>
                             --pilot <ordner mit <st>.svg, <st>_netz.json, <st>_layout.json> --out <ordner>

Für den heutigen Plan zählen die Befunde aus dem Workflow `seite` (ergebnisse/seite/grundpruefung, id_topologie), sonst wird
lokal gerechnet. Zusätzlich zwei einfache Ruhe-Masse aus der Zeichnung: Knicke (Ecken ≥ 10° in Gleisen, Ausrundung = Ecke)
und Winkel (Anzahl verschiedener Schrägen, auf 5° gerundet).
"""
import collections, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "spurplan", "code"))
import grundpruefung as GP          # noqa: E402
import id_topologie as IT           # noqa: E402

REGELN_G = ["GS", "GG", "GE", "GW", "GP", "GQ", "GT"]
REGELN_ID = ["GGk", "GGv", "HT1", "HT2", "HT3", "HT4", "HT5", "GF"]


def ruhe(svg):
    D = GP.lesen(svg)
    knicke, winkel = 0, set()
    for l in D["linien"]:
        p = l["pts"]
        for a, b, c in zip(p, p[1:], p[2:]):
            u, v = b - a, c - b
            nu, nv = math.hypot(*u), math.hypot(*v)
            if nu < 0.5 or nv < 0.5: continue
            w = math.degrees(math.acos(max(-1, min(1, (u @ v) / nu / nv))))
            if w >= 10: knicke += 1
        for a, b in zip(p, p[1:]):
            d = b - a
            if math.hypot(*d) < 6: continue
            w = abs(math.degrees(math.atan2(-d[1], d[0]))) % 180
            w = min(w, 180 - w)
            if 3 < w < 87: winkel.add(5 * round(w / 5))
    return dict(knicke=knicke, winkel=len(winkel))


def messen(svg, O, netz=None, gp_json=None, id_json=None):
    if gp_json and os.path.exists(gp_json):
        gb = json.load(open(gp_json))["befunde"]; gq = "Workflow seite"
    else:
        gb = GP.pruefen(svg, netz=netz)["befunde"]; gq = "lokal"
    if 'class="osm-ids"' in svg:
        if id_json and os.path.exists(id_json): ib = json.load(open(id_json))["befunde"]; iq = "Workflow seite"
        else: ib, _ = IT.pruefen(svg, O); iq = "lokal"
    else:
        ib, iq = None, "keine ID-Schicht"
    g = collections.Counter(b["regel"] for b in gb)
    r = dict(grund={k: g.get(k, 0) for k in REGELN_G}, grund_quelle=gq, grund_befunde=gb, id_quelle=iq)
    if ib is not None:
        c = collections.Counter(b["regel"] for b in ib)
        r["id"] = {k: c.get(k, 0) for k in REGELN_ID}; r["id_befunde"] = ib
    r.update(ruhe(svg))
    return r


if __name__ == "__main__":
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    O = IT.osm_laden(arg("--osm"))
    H, P, OUT = arg("--heute"), arg("--pilot"), arg("--out")
    os.makedirs(OUT, exist_ok=True)
    st = json.load(open(os.path.join(HERE, "stationen.json")))["stationen"]
    alle = {}
    for s in st:
        e = dict(name=st[s]["name"], heute_quelle=st[s]["heute"])
        hs = os.path.join(H, f"{s}.svg")
        if os.path.exists(hs):
            nz = os.path.join(H, f"netz_{s}.json")
            e["heute"] = messen(open(hs).read(), O, json.load(open(nz)) if os.path.exists(nz) else None,
                                os.path.join(H, f"grundpruefung_{s}.json"), os.path.join(H, f"id_topologie_{s}.json"))
        ps = os.path.join(P, f"{s}.svg")
        if os.path.exists(ps):
            e["pilot"] = messen(open(ps).read(), O, json.load(open(os.path.join(P, f"{s}_netz.json"))))
            e["layout"] = json.load(open(os.path.join(P, f"{s}_layout.json")))
        alle[s] = e
        kurz = lambda r: {**r.get("grund", {}), **r.get("id", {}), "knicke": r.get("knicke"), "winkel": r.get("winkel")} if r else None
        print(s, "heute", kurz(e.get("heute")), "\n", " " * len(s), "pilot", kurz(e.get("pilot")))
    json.dump(alle, open(os.path.join(OUT, "vergleich.json"), "w"), ensure_ascii=False, indent=1)

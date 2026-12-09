"""Pilot P0: heutigen Plan und SAT-Plan mit denselben Prüfungen messen (grundpruefung.py G0, id_topologie.py GG/HT auf IDs).

  python3 pilot/vergleich.py --osm schweiz_bahn.json.gz --heute <ordner mit <st>.svg, grundpruefung_<st>.json, netz_<st>.json>
                             --pilot <ordner mit <st>.svg, <st>_netz.json, <st>_layout.json> --out <ordner>

Für den heutigen Plan zählen die Befunde aus dem Workflow `seite` (ergebnisse/seite/grundpruefung, id_topologie), sonst wird
lokal gerechnet. Zusätzlich zwei einfache Ruhe-Masse aus der Zeichnung: Knicke (Ecken ≥ 10° in Gleisen, Ausrundung = Ecke)
und Winkel (Anzahl verschiedener Schrägen, auf 5° gerundet).
"""
import collections, json, math, os, re, sys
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
    # Zwischengerade: waagrechtes Stück < 40 px, an beiden Enden geht eine Schräge weg (auch über Weichen hinweg)
    segs = [(a, b) for l in D["linien"] for a, b in zip(l["pts"], l["pts"][1:]) if math.hypot(*(b - a)) >= 0.5]
    schraeg = [(a, b) for a, b in segs if abs(b[1] - a[1]) > 0.5 and abs(b[0] - a[0]) > 0.5]
    ends = [p for a, b in schraeg for p in (a, b)]
    nah = lambda p: any(abs(p[0] - q[0]) < 1.5 and abs(p[1] - q[1]) < 1.5 for q in ends)
    zw = sum(1 for a, b in segs if abs(b[1] - a[1]) < 0.5 and abs(b[0] - a[0]) < 40 and nah(a) and nah(b))
    vb = re.search(r'viewBox="([^"]+)"', svg)
    w, h = (float(v) for v in vb.group(1).split()[2:]) if vb else (0, 0)
    return dict(knicke=knicke, winkel=len(winkel), zwischengeraden=zw, breite_px=round(w), hoehe_px=round(h))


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
    if arg("--region"):            # P0T2: Regionalplan (kein heutiger Plan) messen
        b = arg("--region"); r = messen(open(b + ".svg").read(), O, json.load(open(b + "_netz.json")))
        json.dump(r, open(b + "_pruefung.json", "w"), ensure_ascii=False, indent=1)
        print({**r["grund"], **r.get("id", {}), **{k: r[k] for k in ("knicke", "winkel", "zwischengeraden", "breite_px", "hoehe_px")}})
        sys.exit(0)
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
        kurz = lambda r: {**r.get("grund", {}), **r.get("id", {}), "knicke": r.get("knicke"), "winkel": r.get("winkel"), "zw": r.get("zwischengeraden"), "breite": r.get("breite_px")} if r else None
        print(s, "heute", kurz(e.get("heute")), "\n", " " * len(s), "pilot", kurz(e.get("pilot")))
    json.dump(alle, open(os.path.join(OUT, "vergleich.json"), "w"), ensure_ascii=False, indent=1)

"""Pilot P0: heutigen Plan und SAT-Plan mit denselben Prüfungen messen (grundpruefung.py G0, id_topologie.py GG/HT auf IDs).

  python3 pilot/vergleich.py --osm schweiz_bahn.json.gz --heute <ordner mit <st>.svg, grundpruefung_<st>.json, netz_<st>.json>
                             --pilot <ordner mit <st>.svg, <st>_netz.json, <st>_layout.json> --out <ordner>

Für den heutigen Plan zählen die Befunde aus dem Workflow `seite` (ergebnisse/seite/grundpruefung, id_topologie), sonst wird
lokal gerechnet. Zusätzlich zwei einfache Ruhe-Masse aus der Zeichnung: Knicke (Ecken ≥ 10° in Gleisen, Ausrundung = Ecke)
und Winkel (Anzahl verschiedener Schrägen, auf 5° gerundet); seit P1 «Ebenenwechsel in Hauptgleisen» (`ebenenwechsel`, REGELN 2.15/5.3).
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
    # P1 Teil B: Stücke unter 3 px sind Teile einer Ausrundung (in gedrehten Fenstern sonst als «waagrecht» gezählt), keine Gerade
    zw_orte = [[round(float((a[0] + b[0]) / 2)), round(float((a[1] + b[1]) / 2))] for a, b in segs
               if abs(b[1] - a[1]) < 0.5 and 3 <= abs(b[0] - a[0]) < 40 and nah(a) and nah(b)]
    zw = len(zw_orte)
    vb = re.search(r'viewBox="([^"]+)"', svg)
    w, h = (float(v) for v in vb.group(1).split()[2:]) if vb else (0, 0)
    return dict(knicke=knicke, winkel=len(winkel), zwischengeraden=zw, zwischengeraden_orte=zw_orte, breite_px=round(w), hoehe_px=round(h))


def _winkel(u, v):
    c = max(-1.0, min(1.0, float(u @ v) / (math.hypot(*u) * math.hypot(*v) or 1)))
    return math.degrees(math.acos(c))


def _dp(pts, eps):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; L = math.hypot(*(b - a)) or 1e-9
    d = [abs(float((b - a)[0] * (p - a)[1] - (b - a)[1] * (p - a)[0])) / L for p in pts[1:-1]]
    i = max(range(len(d)), key=lambda k: d[k]) + 1
    return _dp(pts[:i + 1], eps)[:-1] + _dp(pts[i:], eps) if d[i - 1] > eps else [pts[0], pts[-1]]


def ebenenwechsel(svg, D=None):
    """P1 (REGELN 2.15, 0.6, 5.3): Ebenenwechsel in Hauptgleisen – ein grünes Gleis geht schräg auf eine andere Ebene und läuft dort
    parallel zur alten Richtung weiter (S), ohne dass an der Ecke ein anderes grünes Gleis geradeaus weiterläuft. Ein Abzweig zweier
    Hauptgleise (Doppelspurbeginn, Linie zweigt ab) zählt also nicht, ein Hauptgleis, das wegen eines Nebengleises ausweicht, schon.
    Gemessen auf der Zeichnung (Ausrundung = Ecke), gleich für heutigen Plan und Pilot. Ergebnis: Anzahl und Orte (px, Mitte der Schräge)."""
    import numpy as np
    D = D or GP.lesen(svg)
    seg = []                                                       # (p, q) grüner Gleise, kollineare Stücke zusammengefasst
    for l in D["linien"]:
        if l["col"] not in GP.GRUEN: continue
        p = _dp([q for q in l["pts"]], 3.0)                       # Ausrundung (r ≤ 6 px) zurück zur Ecke
        roh = [(a, b) for a, b in zip(p, p[1:]) if math.hypot(*(b - a)) >= 0.5]
        for a, b in roh:
            if seg and seg[-1][2] is l and np.allclose(seg[-1][1], a, atol=0.05) and _winkel(seg[-1][1] - seg[-1][0], b - a) < 3:
                seg[-1] = (seg[-1][0], b, l)
            else:
                seg.append((a, b, l))
    key = lambda p: (round(p[0] / 2.0), round(p[1] / 2.0))
    an = collections.defaultdict(list)                             # Punkt -> [(Segment, Richtung von hier weg)]
    for i, (a, b, _) in enumerate(seg):
        an[key(a)].append((i, b - a)); an[key(b)].append((i, a - b))
    def nachbarn(p):
        k = key(p); out = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1): out += an.get((k[0] + dx, k[1] + dy), [])
        return out
    def gerade_weiter(p, rein, ohne):
        """läuft an p ein anderes grünes Gleis in Richtung rein geradeaus weiter (Ende an p oder durch p hindurch)?"""
        r = rein / (math.hypot(*rein) or 1)
        for j, (a, b, _) in enumerate(seg):
            if j in ohne: continue
            d = b - a; L = math.hypot(*d)
            if L < 1: continue
            if min(_winkel(rein, d), _winkel(rein, -d)) >= 10: continue
            t = float((p - a) @ d) / L ** 2
            q = a + max(0.0, min(1.0, t)) * d
            if math.hypot(*(p - q)) > 2.5: continue
            vor = max(float((a - p) @ r), float((b - p) @ r))      # wie weit das Gleis ab p in Fahrrichtung weitergeht
            if vor > 5: return True
        return False
    gesehen, orte = set(), []
    for i, (a, b, _) in enumerate(seg):
        for (p, v) in ((a, b - a), (b, a - b)):                    # Schräge i verlässt p in Richtung v
            for j, u in nachbarn(p):
                if j == i: continue
                rein = -u                                          # Fahrrichtung auf j in p hinein
                w = _winkel(rein, v)
                if not (10 <= w <= 90): continue
                if gerade_weiter(p, rein, {i, j}): continue       # Abzweig zweier Hauptgleise
                # der Schräge folgen bis zur nächsten Ecke
                lauf, cur, ende, d = [i], i, (b if np.allclose(p, a) else a), v
                while True:
                    nx = [(k, z) for k, z in nachbarn(ende) if k not in lauf and _winkel(d, z) < 10]
                    if len(nx) != 1: break
                    k, z = nx[0]; lauf.append(k); ka, kb, _ = seg[k]
                    ende = kb if np.allclose(ende, ka, atol=2.5) else ka
                lauf_key = frozenset(lauf)
                if lauf_key in gesehen: continue
                for k, z in nachbarn(ende):
                    if k in lauf or _winkel(rein, z) >= 10: continue
                    if gerade_weiter(ende, -z, set(lauf) | {k}): continue     # Einmündung in ein durchgehendes Hauptgleis
                    gesehen.add(lauf_key)
                    orte.append([round(float((p[0] + ende[0]) / 2)), round(float((p[1] + ende[1]) / 2))])
                    break
    return dict(ebenenwechsel_haupt=len(orte), ebenenwechsel_orte=orte)


def perron_mass(svg, D=None):
    """P2 Teil A (REGELN 1.7/1.17/1.20): Perronbalken (Pilot data-perron, heute rect 8 px hoch), Balken, die ein gezeichnetes Gleis
    berühren (1.7), Gleisnummern (Text auf weissem Schild) und «?»."""
    from shapely.geometry import Polygon, LineString, box
    D = D or GP.lesen(svg)
    balken = []
    for m in re.finditer(r'<path data-perron="1" d="([^"]+)"', svg):
        pts = [tuple(map(float, t.split(","))) for t in re.findall(r"[ML]([-\d.]+,[-\d.]+)", m.group(1))]
        if len(pts) >= 3: balken.append(Polygon(pts))
    for m in re.finditer(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="8"', svg):
        x, y, w = (float(v) for v in m.groups()); balken.append(box(x, y, x + w, y + 8))
    ls = [LineString(l["pts"]).buffer(l["w"] / 2) for l in D["linien"] if len(l["pts"]) >= 2]
    auf = [[round(b.centroid.x), round(b.centroid.y)] for b in balken if any(b.intersects(l) for l in ls)]
    nr = re.findall(r'height="16" fill="#fff"/>\s*<text[^>]*>([^<]+)</text>', svg)
    return dict(perrons=len(balken), perron_auf_gleis=len(auf), perron_auf_gleis_orte=auf, gleisnummern=len(nr), gleis_fragezeichen=nr.count("?"))


def planlaengen(svg, O, umfang, layout):
    """P2 Teil B (REGELN 5.6/4.9): Planlänge je Bahnhofsfenster der Region – Ausdehnung seiner Weichen, Kreuzungen und Prellböcke
    (Ellipsen der ID-Schicht, data-n) längs der Fensterachse (Drehung aus <region>_layout.json), in px. Gleich für vorher und nachher."""
    import region as RG
    an = collections.defaultdict(set)                       # Gleisgraph wie sat_layout.osm_laden (id_topologie: Liste (way, index))
    for w, ns in O["W"].items():
        t = O["WT"][w]
        if t.get("railway") in ("rail", "narrow_gauge", "light_rail") and not t.get("disused") and not t.get("abandoned"):
            for n in ns: an[n].add(w)
    R = RG.Region(dict(O, an=an), umfang).zerlegen()
    pos = {int(n): (float(x), float(y)) for x, y, n in re.findall(r'<ellipse cx="([-\d.]+)" cy="([-\d.]+)" rx="5" data-n="(\d+)"', svg)}
    lage = layout.get("fenster_lage", {})
    out = {}
    for g, f in R.fenster.items():
        th = lage.get(f["id"], {}).get("drehung")
        if th is None: continue
        u = (math.cos(math.radians(th)), -math.sin(math.radians(th)))
        t = [pos[n][0] * u[0] + pos[n][1] * u[1] for n in f["knoten"] if n in pos]
        if len(t) >= 2: out[f["id"]] = round(max(t) - min(t))
    return out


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
    r.update(ebenenwechsel(svg))
    r.update(perron_mass(svg))
    return r


if __name__ == "__main__":
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    O = IT.osm_laden(arg("--osm"))
    if arg("--region"):            # P0T2: Regionalplan (kein heutiger Plan) messen
        b = arg("--region"); r = messen(open(b + ".svg").read(), O, json.load(open(b + "_netz.json")))
        if os.path.exists(b + "_umfang.json") and os.path.exists(b + "_layout.json"):        # P2 Teil B: Planlänge je Bahnhof
            r["planlaenge"] = planlaengen(open(b + ".svg").read(), O, json.load(open(b + "_umfang.json")), json.load(open(b + "_layout.json")))
            r["planlaenge_summe"] = sum(r["planlaenge"].values())
        json.dump(r, open(b + "_pruefung.json", "w"), ensure_ascii=False, indent=1)
        print({**r["grund"], **r.get("id", {}), **{k: r[k] for k in ("ebenenwechsel_haupt", "knicke", "winkel", "zwischengeraden", "breite_px", "hoehe_px", "perrons", "perron_auf_gleis", "gleisnummern", "gleis_fragezeichen")}, "planlaenge": r.get("planlaenge")})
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
        kurz = lambda r: {**r.get("grund", {}), **r.get("id", {}), "ew_haupt": r.get("ebenenwechsel_haupt"), "knicke": r.get("knicke"), "winkel": r.get("winkel"), "zw": r.get("zwischengeraden"), "breite": r.get("breite_px"), "perrons": r.get("perrons"), "pf_auf_gleis": r.get("perron_auf_gleis"), "nr": r.get("gleisnummern")} if r else None
        print(s, "heute", kurz(e.get("heute")), "\n", " " * len(s), "pilot", kurz(e.get("pilot")))
    json.dump(alle, open(os.path.join(OUT, "vergleich.json"), "w"), ensure_ascii=False, indent=1)

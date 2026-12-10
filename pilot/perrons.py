"""Pilot P2 Teil A – Perrons und Gleisnummern im SAT-Kern (Daniel 10.12.2026, schritte.json P2; REGELN 1.17–1.20, 1.7).

Stufen (wie sat_layout: Topologie/Daten → Bedingungen im Löser → Zeichnen):
  finden(G)    – Perronflächen aus OSM (railway=platform, ohne disused) im Fenster; je Fläche die bedienten Kanten (Gleis läuft
                 auf ≥ 15 m höchstens 3,5 m neben dem Perronrand, wie perron_inventar.py) mit Seite (oben/unten im Plan nach der
                 Kantenrichtung). Je Gleisseite eine Hauptkante (längster bedienter Teil). Flächen, die dieselbe Gleisseite bedienen,
                 werden zu einem Perron vereinigt. Ein Perron mit einer Kante unten und einer oben ist ein Mittelperron (ein Balken
                 zwischen beiden), sonst je Gleisseite ein Seitenperron. Gleise mit SBB-Perronkante, aber ohne OSM-Fläche bekommen
                 einen Seitenperron auf der Seite der Kante (Quelle SBB).
  nummern(G)   – REGELN 1.20: SBB (gleisnummern.json aus der Vorbereitung: Perronkanten > Perronflächen > OSM) je Way, sonst OSM
                 railway:track_ref; nur Gleise mit Perron; ein Fenster mit nur einem Perrongleis (Halt mit einem Gleis) ohne
                 Nummer; Perrongleis ohne Nummer in allen Quellen «?».
  bedingungen  – im CP-SAT-Modell (sat_layout.layout): Balken [lo, hi] (≥ 12 Spalten = 84 px ≥ 80 px, REGELN 1.18) auf dem
                 waagrechten Stück der Hauptkante; Perronseite hart frei (REGELN 1.7, «keine Nebengleis-Ebene dazwischen»): jede
                 andere Kante liegt ganz links/rechts des Balkens oder ganz auf der anderen Seite (Seitenperron: mindestens 1,5 Ebenen
                 Abstand = 36 px; Mittelperron: die zwei Gleise 2 Ebenen auseinander, Abstand darüber kostet).
  zeichnen     – Balken 8 px (grün, Meterspur braun, data-perron), Nummer in der Perronmitte auf dem Gleis (weisses Schild), «?» rot.
"""
import collections, gzip, json, math, os

KANTE_M, MIN_LAUF, SCHRITT = 3.5, 15.0, 2.0
BALKEN = 12                  # Spalten (× 7 px = 84 px) – REGELN 1.18 Perronlänge 80 px
RAND = 1                     # Spalten zwischen Balken und Schräge der eigenen Kante
SEITE_FREI = 3               # halbe Ebenen frei auf der Perronseite eines Seitenperrons (36 px)
INSEL = 4                    # halbe Ebenen zwischen den Gleisen eines Mittelperrons (48 px)
GEW_INSEL = 60               # je halbe Ebene, die ein Mittelperron breiter ist als INSEL
_GN = None


def _gleisnummern():
    """Way → Nummer aus gleisnummern.json (Release «vorbereitung»; Quelle SBB vor OSM, REGELN 1.20). Pfad: PILOT_GLEISNUMMERN."""
    global _GN
    if _GN is None:
        _GN = {}
        p = os.environ.get("PILOT_GLEISNUMMERN", "/tmp/gleisnummern.json")
        if os.path.exists(p):
            for bp, v in json.load(open(p)).items():
                for q in v.get("querschnitt", []):
                    if q.get("way"): _GN.setdefault(q["way"], dict(nr=q.get("nr"), bp=bp, quelle=v.get("quelle")))
    return _GN


def _perronkanten():
    p = os.environ.get("PILOT_PERRONKANTEN", "/tmp/perronkanten.json")
    return json.load(open(p)) if os.path.exists(p) else []


def _ist_perron(t):
    if any(k.startswith("disused") or k.startswith("abandoned") for k in t) or t.get("disused") or t.get("abandoned"): return False
    return t.get("railway") == "platform"


def perrongleis(G, i):
    """Kann Kante i ein Perrongleis sein? Hauptgleis, oder ein Way mit SBB-Perronkante/-fläche (REGELN 1.20: SBB vor OSM).
    Ein Nebengleis ohne SBB-Eintrag neben einem Perron (Konolfingen Spur S41, Solothurn Abstellgleis 370) ist keins."""
    k = G.K[i]
    return k["haupt"] or any(w in _gleisnummern() for w in k["ways"])


def _gleisform(r):
    """OSM-Nummer nur in Gleisnummernform (1–2 Ziffern, evtl. Buchstabe) – «431», «S41» sind Linien/Anlagen (REGELN 1.20)."""
    import re
    return r if r and re.fullmatch(r"\d{1,2}[A-Za-z]?", r.strip()) else None


def finden(G):
    from shapely.geometry import LineString, Polygon, Point
    from shapely.strtree import STRtree
    O, K = G.O, G.K
    proj = G.proj
    xs = [p[0] for p in G.P.values()]; ys = [p[1] for p in G.P.values()]
    box = (min(xs) - 30, min(ys) - 30, max(xs) + 30, max(ys) + 30)
    kanten = [i for i, k in enumerate(K) if k["a"] != k["b"] and len(k["nodes"]) >= 2]
    lin = {i: LineString(G.geo(i)) for i in kanten}
    baum = STRtree([lin[i] for i in kanten])
    flaechen = []
    for w, t in O["WT"].items():
        if not _ist_perron(t): continue
        g = O["WG"].get(w) or []
        q = [proj(p) for p in g if p]
        if len(q) < 2 or not any(box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3] for p in q): continue
        geo = Polygon(q) if len(q) >= 4 and q[0] == q[-1] else LineString(q).buffer(1.5)
        if not geo.is_valid: geo = geo.buffer(0)
        flaechen.append((w, geo))
    G.perron_flaechen = len(flaechen)
    # je Fläche: bediente Kanten mit Seite
    dienst = []                                                 # (w, geo, {(i, s): Meter})
    for w, geo in flaechen:
        rand = geo.boundary
        d = collections.Counter()
        for ii in baum.query(geo.buffer(KANTE_M + 1)):
            i = kanten[int(ii)]; Ls = lin[i]
            n = max(2, int(Ls.length / SCHRITT))
            for j in range(n + 1):
                p = Ls.interpolate(j * Ls.length / n)
                if geo.contains(p) or rand.distance(p) > KANTE_M: continue
                a = Ls.interpolate(max(0.0, j * Ls.length / n - 1.0)); b = Ls.interpolate(min(Ls.length, j * Ls.length / n + 1.0))
                v = (b.x - a.x, b.y - a.y)
                c = geo.centroid if geo.geom_type == "Polygon" and geo.area < 1e9 else geo.representative_point()
                from shapely.ops import nearest_points
                z = nearest_points(p, rand)[1]
                u = (z.x - p.x, z.y - p.y)
                kr = v[0] * u[1] - v[1] * u[0]
                if abs(kr) < 1e-6: continue
                d[(i, 1 if kr > 0 else -1)] += Ls.length / n
        dien = {k_: m for k_, m in d.items() if m >= min(MIN_LAUF, 0.5 * geo.length / 2) and perrongleis(G, k_[0])}
        if dien: dienst.append((w, geo, dien))
    # SBB-Perronkanten ohne OSM-Fläche (Gleis mit Kante, aber kein OSM-Perron daneben): Seitenperron auf der Seite der Kante
    bedient = {i for _, _, dd in dienst for (i, _) in dd}
    for e in _perronkanten():
        p = Point(proj(tuple(e["mitte"])))
        if not (box[0] <= p.x <= box[2] and box[1] <= p.y <= box[3]): continue
        # nur an das Gleis mit derselben SBB-Nummer (sonst hängt die Kante am Nachbargleis, Solothurn 9.12.)
        GN = _gleisnummern()
        best = min(((lin[i].distance(p), i) for i in kanten
                    if any(GN.get(w, {}).get("nr") == str(e.get("gleis")) for w in K[i]["ways"])), default=None)
        if not best or best[0] > 4.0: continue
        i = best[1]
        if i in bedient: continue
        Ls = lin[i]; t_ = Ls.project(p); a = Ls.interpolate(max(0, t_ - 1)); b = Ls.interpolate(min(Ls.length, t_ + 1)); z = Ls.interpolate(t_)
        kr = (b.x - a.x) * (p.y - z.y) - (b.y - a.y) * (p.x - z.x)
        if abs(kr) < 1e-6: continue
        dienst.append((f"sbb{e['id']}", p.buffer(max(5.0, e.get("laenge", 50) / 2)), {(i, 1 if kr > 0 else -1): e.get("laenge", 50)}))
        bedient.add(i)
    # Flächen derselben Gleisseite zu einem Perron vereinigen (Union-Find über die Gleisseiten)
    par = {}
    def f(x):
        while par.setdefault(x, x) != x: x = par[x]
        return x
    for _, _, dd in dienst:
        ks = list(dd)
        for k_ in ks[1:]: par[f(k_)] = f(ks[0])
    gruppen = collections.defaultdict(lambda: dict(ways=[], meter=collections.Counter()))
    for w, geo, dd in dienst:
        r = f(next(iter(dd)))
        gruppen[r]["ways"].append(w)
        for k_, m in dd.items(): gruppen[r]["meter"][k_] += m
    perrons = []
    for r, gr in gruppen.items():
        seiten = collections.defaultdict(list)                  # Seite des Perrons (vom Gleis aus) → Kanten
        for (i, s), m in gr["meter"].items(): seiten[s].append((m, i))
        haupt = {s: max(l)[1] for s, l in seiten.items()}
        # Perron oben an Kante e (s=+1) und unten an Kante f (s=-1): Mittelperron zwischen e (unten) und f (oben)
        if 1 in haupt and -1 in haupt and haupt[1] != haupt[-1]:
            perrons.append(dict(art="insel", unten=haupt[1], oben=haupt[-1], ways=gr["ways"],
                                alle=sorted(gr["meter"]), meter=round(sum(gr["meter"].values()))))
        else:
            for s, e in haupt.items():
                perrons.append(dict(art="seite", kante=e, s=s, ways=gr["ways"], alle=sorted(k_ for k_ in gr["meter"] if k_[1] == s),
                                    meter=round(sum(m for k_, m in gr["meter"].items() if k_[1] == s))))
    # Zwei Seitenperrons an derselben Kante und Seite (getrennte Anlagen): einer genügt – sie liegen im Plan am selben Gleisstück
    gesehen, aus = set(), []
    for p in perrons:
        k_ = ("insel", p["unten"], p["oben"]) if p["art"] == "insel" else ("seite", p["kante"], p["s"])
        if k_ in gesehen: continue
        gesehen.add(k_); aus.append(p)
    G.perrons = aus
    nummern(G)
    return aus


def nummern(G):
    """REGELN 1.20 – Nummer je Perrongleis (Kante), sonst nichts."""
    GN = _gleisnummern()
    gleise = set()
    for p in G.perrons:
        gleise |= {p["unten"], p["oben"]} if p["art"] == "insel" else {p["kante"]}
    G.nummer = {}
    if len(gleise) <= 1: return                                   # Halt mit einem Gleis: ohne Nummer
    for i in gleise:
        k = G.K[i]
        nr = None
        for w in k["ways"]:
            if w in GN and GN[w]["nr"]: nr = GN[w]["nr"]; break
        if not nr:
            nr = next((_gleisform(G.O["WT"][w].get("railway:track_ref")) for w in k["ways"] if _gleisform(G.O["WT"][w].get("railway:track_ref"))), None)
        nr = nr or "?"
        G.nummer[i] = nr


def bedingungen(G, M, x, y, L, dl, dr, kosten, YM, XM):
    """Perron-Bedingungen im CP-SAT-Modell (aus sat_layout.layout). Gibt {Perron-Index: (lo, hi)} zurück."""
    K = G.K
    perrons = getattr(G, "perrons", [])
    if not perrons: return {}
    kanten = [i for i, k in enumerate(K) if k["a"] != k["b"]]
    ymin, ymax = {}, {}
    for i in kanten:
        a, b = K[i]["a"], K[i]["b"]
        ymin[i] = M.NewIntVar(-YM, YM, ""); ymax[i] = M.NewIntVar(-YM, YM, "")
        M.AddMinEquality(ymin[i], [L[i], y[a], y[b]]); M.AddMaxEquality(ymax[i], [L[i], y[a], y[b]])
    bars = {}
    for ip, p in enumerate(perrons):
        lo, hi = M.NewIntVar(0, XM, f"plo{ip}"), M.NewIntVar(0, XM, f"phi{ip}")
        M.Add(hi - lo >= BALKEN)
        eig = [p["unten"], p["oben"]] if p["art"] == "insel" else [p["kante"]]
        for e in eig:
            a, b = K[e]["a"], K[e]["b"]
            M.Add(lo >= x[a] + dl[e] + RAND); M.Add(hi <= x[b] - dr[e] - RAND)
        if p["art"] == "insel":
            u, o = p["unten"], p["oben"]
            M.Add(L[o] >= L[u] + INSEL)
            ex = M.NewIntVar(0, 2 * YM, ""); M.Add(ex == L[o] - L[u] - INSEL); kosten.append(GEW_INSEL * ex)
            unten_grenze, oben_grenze = L[u], L[o]          # andere Kanten: ganz ≥ oben oder ganz ≤ unten
        else:
            e, s = p["kante"], p["s"]
            if s > 0: unten_grenze, oben_grenze = L[e], L[e] + SEITE_FREI
            else: unten_grenze, oben_grenze = L[e] - SEITE_FREI, L[e]
        for f in kanten:
            if f in eig: continue
            a, b = K[f]["a"], K[f]["b"]
            z = [M.NewBoolVar("") for _ in range(4)]           # links, rechts, darüber, darunter
            M.AddBoolOr(z)
            # Pfeil eines Stummels ragt 9 px über sein Ende hinaus (P2 Teil B, Solothurn): dort 2 Spalten Luft zum Balken
            pa_ = 2 if G.typ.get(a) == "offen" else 0; pb_ = 2 if G.typ.get(b) == "offen" else 0
            M.Add(x[b] + pb_ <= lo).OnlyEnforceIf(z[0]); M.Add(x[a] - pa_ >= hi).OnlyEnforceIf(z[1])
            M.Add(ymin[f] >= oben_grenze).OnlyEnforceIf(z[2]); M.Add(ymax[f] <= unten_grenze).OnlyEnforceIf(z[3])
        bars[ip] = (lo, hi)
    return bars


def zeichnen(G, Lo, px, farbe_kante, SX=7.0, SY=12.0):
    """SVG-Teile: Perronbalken (Polygon, auch in gedrehten Fenstern), Nummernschilder. Lo['perron'] = {ip: (lo, hi)}."""
    teile, schilder = [], []
    bars = Lo.get("perron", {})
    for ip, p in enumerate(getattr(G, "perrons", [])):
        if ip not in bars: continue
        lo, hi = bars[ip]
        m = (lo + hi) / 2; h = 80 / SX / 2
        x0, x1 = m - h, m + h
        if p["art"] == "insel":
            yc = (Lo["L"][p["unten"]] + Lo["L"][p["oben"]]) / 2; k = G.K[p["unten"]]
        else:
            yc = Lo["L"][p["kante"]] + p["s"] * 1.5; k = G.K[p["kante"]]
        d = 4 / SY                                              # halbe Balkenhöhe 4 px in Ebenen
        q = [px((x0, yc - d)), px((x1, yc - d)), px((x1, yc + d)), px((x0, yc + d))]
        teile.append(f'<path data-perron="1" d="M{q[0][0]:.1f},{q[0][1]:.1f}' + "".join(f"L{a:.1f},{b:.1f}" for a, b in q[1:]) +
                     f'Z" fill="{farbe_kante(dict(k, haupt=True))}" stroke="none"/>')   # Perron grün, Meterspur braun
        p["_mitte"] = m
    # Nummern: je Perrongleis einmal, auf dem Gleis in der Mitte des (ersten) Balkens
    fertig = set()
    for ip, p in enumerate(getattr(G, "perrons", [])):
        if ip not in bars: continue
        for e in ([p["unten"], p["oben"]] if p["art"] == "insel" else [p["kante"]]):
            if e in fertig or e not in getattr(G, "nummer", {}): continue
            fertig.add(e)
            c = px((p["_mitte"], Lo["L"][e]))
            nr = G.nummer[e]; fb = "#c00" if nr == "?" else farbe_kante(G.K[e])
            w = 12 + 9 * len(nr)
            schilder.append(f'<rect x="{c[0] - w / 2:.1f}" y="{c[1] - 8:.1f}" width="{w}" height="16" fill="#fff"/>'
                            f'<text x="{c[0]:.1f}" y="{c[1] + 6:.1f}" font-size="17" font-weight="600" text-anchor="middle" fill="{fb}">{nr}</text>')
    return teile, schilder


def pruefen(svg_text):
    """REGELN 1.7: kein Perronbalken auf einem Gleis. Zählt Balken und Balken, die eine gezeichnete Gleislinie berühren."""
    import re
    from shapely.geometry import Polygon
    import grundpruefung as GP
    lin = GP.lesen(svg_text)
    balken = []
    for m in re.finditer(r'<path data-perron="1" d="([^"]+)"', svg_text):
        pts = [tuple(map(float, t.split(","))) for t in re.findall(r"[ML]([-\d.]+,[-\d.]+)", m.group(1))]
        if len(pts) >= 3: balken.append(Polygon(pts))
    from shapely.geometry import LineString
    ls = [LineString(g["pts"]).buffer(g["w"] / 2) for g in lin["linien"] if len(g["pts"]) >= 2]
    auf = sum(1 for b in balken if any(b.intersects(l) for l in ls))
    return dict(perrons=len(balken), perron_auf_gleis=auf)

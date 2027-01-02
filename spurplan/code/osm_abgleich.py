"""Abgleich Plan gegen OSM (Schritt V1, 12.11.2026 – D. Eckenstein «wir übersehen was»: Zähler messen die Topologie nicht;
Konolfingen sah mit Regionsregeln nach Zahlen besser aus, aber DKW 1689230829 fehlte und das Gleisfeld West hing an Gl. 5).

  python3 osm_abgleich.py <plan.svg> <netz.json> --osm <schweiz_bahn.json.gz> [--json out.json] [--key name]
  python3 osm_abgleich.py --alle <plaene_dir> <netz_dir> --osm <...> --out <ordner>     (alle Pläne mit Netzmodell)

Vergleicht die GEZEICHNETE Geometrie (SVG wie auf der Seite) mit OSM über das Netzmodell des Bahnhofs (<key>_netz.json aus
spurplan_schema: OSM-Knoten mit Plankoordinaten). Befunde (Regel, x, y, Text, OSM-IDs):
  VA1  OSM-DKW/EKW (railway:switch=double_slip/single_slip) im Plan nicht als DKW gezeichnet (keine DKW-Bögen)
  VA2  im Plan als DKW gezeichnet, in OSM keine DKW/EKW
  VB1  OSM-Weiche im Plan (Knoten auf gezeichnetem Gleis) ohne Abzweig im Plan
  VB2  Abzweig im Plan (>= 3 Richtungen), in OSM dort keine Weiche, DKW oder Kreuzung (auch «Gleis über Gleis»)
  VC1  Abzweig im Plan an einer OSM-Weiche, aber ein angeschlossenes Gleis gehört in OSM nicht zu dieser Weiche
       (falsch angebunden, z. B. Gleisfeld an Gl. 5 statt an Gl. 4)
  VD1  Gleis auf Gleis: zwei Gleise laufen über mehr als 12 px aufeinander (0,5 px Toleranz)
  VD2  Perron auf Gleis: ein Gleis läuft durch ein gezeichnetes Perron
Niveaugetrennte Kreuzungen (weisse Lücke im Plan) zählen nicht als Berührung. Exit-Stummel ohne Netzbezug werden nur für
VB2/VD geprüft. Toleranzen in Plan-px (Gleisabstand 24 px): Knoten 9 px, DKW 16 px.
"""
import argparse, collections, gzip, json, math, os, re, sys
import xml.etree.ElementTree as ET
import numpy as np
from svgpathtools import parse_path
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree

TRACK = {"#00862f": "gruen", "#111": "schwarz", "#111111": "schwarz", "#000": "schwarz", "#9a5b1e": "braun"}
R_KNOTEN, R_DKW = 9.0, 16.0


def mat(tr):
    M = np.eye(3)
    for f, a in re.findall(r"(\w+)\(([^)]*)\)", tr or ""):
        v = [float(x) for x in re.split(r"[ ,]+", a.strip()) if x]
        if f == "translate": T = np.array([[1, 0, v[0]], [0, 1, v[1] if len(v) > 1 else 0], [0, 0, 1]])
        elif f == "scale": T = np.diag([v[0], v[1] if len(v) > 1 else v[0], 1])
        elif f == "rotate":
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            T = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
            if len(v) == 3: T = np.array([[1, 0, v[1]], [0, 1, v[2]], [0, 0, 1]]) @ T @ np.array([[1, 0, -v[1]], [0, 1, -v[2]], [0, 0, 1]])
        elif f == "matrix": T = np.array([[v[0], v[2], v[4]], [v[1], v[3], v[5]], [0, 0, 1]])
        else: continue
        M = M @ T
    return M


def plan_lesen(svg_text):
    """Gleise (Teilpfade als Polylinien), DKW-Bögen, Perrons, Lücken (Niveautrennung) aus dem SVG"""
    root = ET.fromstring(re.sub(r'\sxmlns="[^"]+"', "", svg_text, count=1))
    gleise, boegen, perrons, luecken = [], [], [], []

    def walk(el, st, M):
        if el.get("class") == "befund": return
        st = dict(st); M = M @ mat(el.get("transform"))
        for k in ("stroke", "stroke-width", "fill", "stroke-opacity", "stroke-dasharray"):
            if el.get(k) is not None: st[k] = el.get(k)
        tag = el.tag.split("}")[-1]
        tp = lambda P: [tuple((M @ np.array([x, y, 1.0]))[:2]) for x, y in P]
        if tag == "path" and el.get("d") and not el.get("data-pfeil"):
            col, w = st.get("stroke"), float(st.get("stroke-width", "1") or 1)
            if col in ("#fff", "#ffffff", "white") and w >= 5:
                for sp in _teilpfade(el.get("d")): luecken.append(LineString(tp(sp)).buffer(w / 2))
            elif col in TRACK and 1.3 <= w <= 4.5 and st.get("fill", "none") == "none":
                tps = [tp(sp) for sp in _teilpfade(el.get("d"))]
                L = sum(LineString(p).length for p in tps if len(p) > 1)
                if float(st.get("stroke-opacity", "1")) < 0.9 or (len(tps) == 1 and L < 9 and "Q" in el.get("d")):
                    boegen.append(LineString(tps[0]).interpolate(0.5, normalized=True))
                else:
                    for p in tps:
                        if len(p) > 1 and LineString(p).length > 0.5:
                            gleise.append(dict(geo=LineString(p), farbe=TRACK[col], breite=w))
        elif tag == "rect" and el.get("height") == "8" and el.get("rx"):
            x, y, w_ = float(el.get("x")), float(el.get("y")), float(el.get("width"))
            perrons.append(LineString(tp([(x, y + 4), (x + w_, y + 4)])))
        for ch in el: walk(ch, st, M)
    walk(root, {}, np.eye(3))
    return gleise, boegen, perrons, luecken


def _teilpfade(d):
    out = []
    for sub in parse_path(d).continuous_subpaths():
        P = []
        for seg in sub:
            n = 1 if type(seg).__name__ == "Line" else 6
            for t in np.linspace(0, 1, n + 1)[(1 if P else 0):]:
                z = seg.point(t); P.append((round(z.real, 2), round(z.imag, 2)))
        if len(P) > 1: out.append(P)
    return out


def _richtung(g, p, weg=15.0):
    """Richtungen (Grad) der Äste eines Gleises am Punkt p: Ende -> eine, Inneres -> zwei"""
    L = g.length; t = g.project(p); out = []
    for s_ in (-1, 1):
        u = t + s_ * min(weg, L)
        u = min(max(u, 0.0), L)
        if abs(u - t) < 1.0: continue
        q = g.interpolate(u)
        out.append(math.degrees(math.atan2(q.y - p.y, q.x - p.x)) % 360)
    return out


def _verschieden(R, tol=8.0):
    V = []
    for r in R:
        if all(min(abs(r - v), 360 - abs(r - v)) > tol for v in V): V.append(r)
    return V


def plan_knoten(gleise, luecken):
    """Abzweige im Plan: Punkte, an denen sich Gleise berühren und mindestens drei verschiedene Richtungen abgehen
    (Weiche, Kreuzung, DKW). Zwei Enden in einer Flucht (Stummel über Streckengleis, Teilpfade) zählen nicht.
    [(x, y, art, {gleis-idx}, n_richtungen)]"""
    G = [g["geo"] for g in gleise]
    tree = STRtree(G)
    gap = lambda p: any(l.contains(p) for l in luecken)
    kand = []
    for i, g in enumerate(G):
        kand += [Point(g.coords[0]), Point(g.coords[-1])]
        for j in tree.query(g):
            j = int(j)
            if j <= i: continue
            x = g.intersection(G[j])
            for q in getattr(x, "geoms", [x]):
                if not q.is_empty and q.geom_type == "Point": kand.append(q)
    seen, leer, out = [], [], []
    for p in kand:
        # Ein Punkt ohne Abzweig (Naht zweier Teilpfade) sperrt nur sich selbst, nicht den Abzweig 2–3 px daneben (Landquart 1.1.2027)
        if any(p.distance(s_) < 3 for s_ in seen) or any(p.distance(s_) < 0.3 for s_ in leer): continue
        leer.append(p)
        if gap(p): continue
        idx = [int(j) for j in tree.query(p.buffer(1.2)) if G[int(j)].distance(p) < 1.2]
        if len(idx) < 2: continue
        R = _verschieden([r for j in idx for r in _richtung(G[j], p)])
        # V4e (22.11.2026, Onnens): ein Ast beginnt auf dem Gleis und läuft erst ein Stück darauf, bevor er abbiegt (gerades
        # Vorstück + Ausrundung): auf 15 px nur zwei Richtungen – mit 30 px gemessen, wenn ein Gleis hier anfängt
        if len(R) == 2 and any(min(Point(G[j].coords[0]).distance(p), Point(G[j].coords[-1]).distance(p)) < 1.2 for j in idx):
            R2 = _verschieden([r for j in idx for r in _richtung(G[j], p, 30.0)])
            if len(R2) >= 3: R = R2; vorstueck = True
            else: vorstueck = False
        else:
            # Ast beginnt in der Flucht des Gleises (auf 6 px gleiche Richtung, eine Ausrundung weicht dort schon ab) und biegt danach ab: gehört zum Abzweig am
            # Ende des Vorstücks (Cornaux: Hand-Linie beginnt 7 px vor der Weiche)
            ende = [j for j in idx if min(Point(G[j].coords[0]).distance(p), Point(G[j].coords[-1]).distance(p)) < 1.2]
            kurz = lambda j: _richtung(G[j], p, 6.0)
            vorstueck = any(_verschieden(kurz(j) + [r for k in idx if k != j for r in kurz(k)]) != (kurz(j) + [r for k in idx if k != j for r in kurz(k)])
                            for j in ende) and len(R) >= 3
        naht = any(0.3 <= p.distance(s_) < 3 for s_ in leer)      # Abzweig neben einer Naht
        if naht and vorstueck: continue                           # gehört zum Abzweig am Ende des Vorstücks (Neuchâtel)
        if len(R) >= 3:
            seen.append(p)
            art = "X" if len(R) >= 4 and all(G[j].project(p) > 1.5 and G[j].project(p) < G[j].length - 1.5 for j in idx) else "W"
            # Ast mit Vorstück = Gleis, das hier beginnt und auf 30 px von allen anderen abweicht (nicht die Fortsetzung des Gleises)
            def _weg(j):
                r = _richtung(G[j], p, 30.0); o_ = [q for k in idx if k != j for q in _richtung(G[k], p, 30.0)]
                o_ += [(q + 180) % 360 for q in o_]          # auch keine Fortsetzung (Gegenrichtung) eines anderen Gleises
                return len(_verschieden(r + o_)) == len(_verschieden(o_)) + len(r)
            ende_ = {j for j in idx if min(Point(G[j].coords[0]).distance(p), Point(G[j].coords[-1]).distance(p)) < 1.2 and _weg(j)}
            out.append([p.x, p.y, art, set(idx), len(R), vorstueck, ende_ if vorstueck else set(), naht])
    # ein Abzweig im Plan liefert oft zwei Punkte (Teilpfad endet an der Weiche, Ast beginnt 2–5 px daneben): 6 px zusammen
    # Abzweige mit geradem Vorstück (V4e) gehören zum Abzweig am Ende des Vorstücks (bis 12 px)
    zus = []
    for o in sorted(out, key=lambda o: (o[7], o[5])):
        for z in zus:
            # Vorstück: nur mit dem Abzweig desselben Asts (das Gleis, das hier beginnt, gehört auch dorthin) – nicht mit
            # einer Nachbarweiche (Bevaix/Aarburg: Spurwechsel 8 px hinter dem Ende des vorigen)
            d_ = math.hypot(z[0] - o[0], z[1] - o[1])
            # neben einer Naht gesehen: bis 15 px (Messweite der Richtungen) derselbe Abzweig (Olten: Naht 7 px vor der Weiche)
            if d_ < 6.6 or (o[7] and d_ < 15) or (d_ < 12 and ((o[5] and o[6] & z[3]) or (z[5] and z[6] & o[3]))):
                z[3] |= o[3]; z[4] = max(z[4], o[4]); break
        else: zus.append(o)
    return [tuple(z[:5]) for z in zus]


# REGELN 2.4 (T-SZU1, 18.11.2026)
def dkw_4arme_finden(D_, max_seite=20.0):
    """Knoten-IDs der X-förmigen 4-Arm-Weichen (Kopie aus spurplan_schema.py, dort einzeln lauffähig)"""
    _sw = {e["id"] for e in D_ if e["type"] == "node" and e.get("tags", {}).get("railway") == "switch"
           and not e["tags"].get("railway:switch")}
    arme = collections.defaultdict(dict)
    for e in D_:
        if e["type"] != "way" or e.get("tags", {}).get("railway") != "rail" or "geometry" not in e: continue
        nd, ge = e["nodes"], e["geometry"]
        for i_, n_ in enumerate(nd):
            if n_ not in _sw: continue
            for d_ in (-1, 1):
                j_ = i_ + d_
                if not 0 <= j_ < len(nd): continue
                L_, k_ = 0.0, i_
                while 0 <= k_ + d_ < len(nd) and L_ < 10:
                    a_, b_ = ge[k_], ge[k_ + d_]
                    L_ += math.hypot((a_["lon"] - b_["lon"]) * 111320 * math.cos(math.radians(a_["lat"])), (a_["lat"] - b_["lat"]) * 110540); k_ += d_
                g0, g1 = ge[i_], ge[k_]
                arme[n_][nd[j_]] = math.degrees(math.atan2(g1["lat"] - g0["lat"], (g1["lon"] - g0["lon"]) * math.cos(math.radians(g0["lat"]))))
    _dw = lambda a, b: abs((a - b + 180) % 360 - 180)
    erg = {}                            # Knoten -> zwei gerade Linien als Paare der Nachbarknoten (Arm Seite A, Arm Seite B)
    for n_, am in arme.items():
        if len(am) != 4: continue
        k_ = list(am); r_ = [am[x] for x in k_]
        for p_ in ((0, 1, 2, 3), (0, 2, 1, 3), (0, 3, 1, 2)):
            a1, a2, b1, b2 = (r_[q] for q in p_)
            if _dw(a1, a2) <= max_seite and _dw(b1, b2) <= max_seite:
                ma = math.degrees(math.atan2(math.sin(math.radians(a1)) + math.sin(math.radians(a2)), math.cos(math.radians(a1)) + math.cos(math.radians(a2))))
                mb = math.degrees(math.atan2(math.sin(math.radians(b1)) + math.sin(math.radians(b2)), math.cos(math.radians(b1)) + math.cos(math.radians(b2))))
                if _dw(ma, mb) < 150: continue
                # Linien: jeder Arm der Seite A mit dem Arm der Seite B, der ihn am geradesten fortsetzt
                g1 = abs(180 - _dw(a1, b1)) + abs(180 - _dw(a2, b2)); g2 = abs(180 - _dw(a1, b2)) + abs(180 - _dw(a2, b1))
                A1, A2, B1, B2 = (k_[q] for q in p_)
                erg[n_] = [(A1, B1), (A2, B2)] if g1 <= g2 else [(A1, B2), (A2, B1)]
                break
    return erg


_ARME = {}
def osm_arme(TAGS, WAYN):
    """Arme (Nachbarknoten über alle Ways) je OSM-DKW/EKW, einmal für alle Pläne"""
    if not _ARME:
        slip = {n for n, t in TAGS.items() if "slip" in t.get("railway:switch", "")}
        nb = collections.defaultdict(set)
        for nd in WAYN.values():
            for i, a in enumerate(nd):
                if a in slip: nb[a].update(nd[j] for j in (i - 1, i + 1) if 0 <= j < len(nd))
        _ARME.update({n: len(nb[n]) for n in slip}); _ARME[None] = 0
    return _ARME


def weichenarten(T):
    """Weichenart als Ortswissen (netz/osm_luecken.json «weichenarten») geht dem OSM-Tag vor, REGELN 2.4, wie spurplan_schema"""
    for e in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "netz", "osm_luecken.json"))).get("weichenarten", []):
        if e["knoten"] in T: T[e["knoten"]] = {"railway": "railway_crossing"} if e["art"] == "railway_crossing" else {**T[e["knoten"]], "railway": "switch", "railway:switch": e["art"]}


def osm_tags(pfad):
    T, W = {}, {}
    D = json.load(gzip.open(pfad) if pfad.endswith(".gz") else open(pfad))
    E_ = D["elements"] if isinstance(D, dict) else D
    for e in E_:
        if e["type"] == "node": T[e["id"]] = e.get("tags", {})
        elif e["type"] == "way": W[e["id"]] = e.get("nodes", [])
    for n in dkw_4arme_finden(E_):      # REGELN 2.4 (T-SZU1): X-förmige 4-Arm-Weiche = DKW, wie spurplan_schema
        T[n] = {**T.get(n, {}), "railway:switch": "double_slip", "dkw_4arme": "yes"}
    weichenarten(T)
    return T, W


def abgleich(svg_text, N, TAGS, WAYN):
    gleise, boegen, perrons, luecken = plan_lesen(svg_text)
    BEF = []
    bef = lambda r, x, y, t, **o: BEF.append(dict(regel=r, x=round(x, 1), y=round(y, 1), text=t, **o))
    KN = {int(k): v for k, v in N["knoten"].items() if v.get("y") is not None}
    K_LL = {int(k): (v["lat"], v["lon"]) for k, v in N["knoten"].items() if v.get("lat") is not None}
    _m = lambda a, b: math.hypot((a[1] - b[1]) * 111320 * math.cos(math.radians(a[0])), (a[0] - b[0]) * 110540)
    # OSM-Graph aus den gezeichneten Gleisstücken (Kanten zwischen aufeinanderfolgenden Knoten der ganzen Ways)
    ways = {g["way"] for g in N["gleise"]}
    nachbarn = collections.defaultdict(set)
    for w in ways:
        nd = WAYN.get(w, [])
        for a, b in zip(nd, nd[1:]): nachbarn[a].add(b); nachbarn[b].add(a)
    way_von_knoten = collections.defaultdict(set)
    for w in ways:
        for a in WAYN.get(w, []): way_von_knoten[a].add(w)
    typ = lambda n: TAGS.get(n, {}).get("railway")
    swt = lambda n: TAGS.get(n, {}).get("railway:switch", "")
    G = [g["geo"] for g in gleise]
    tree = STRtree(G) if G else None
    # Versatz Netzmodell -> gezeichneter Plan (Ins 12.11.: ganzer Plan 10,8 px tiefer gezeichnet als im Netzmodell):
    # je Weiche die senkrechten Abstände zu den Gleisen an ihrem x; der häufigste Wert gewinnt, wenn er klar vor 0 liegt
    stimmen = collections.Counter()
    for n, v in KN.items():
        if typ(n) != "switch" or tree is None: continue
        sonde = LineString([(v["x"], v["y"] - 60), (v["x"], v["y"] + 60)])
        for j in tree.query(sonde):
            q = G[int(j)].intersection(sonde)
            for t in getattr(q, "geoms", [q]):
                if not t.is_empty and t.geom_type == "Point": stimmen[round((t.y - v["y"]) * 2) / 2] += 1
    versatz = 0.0
    if stimmen:
        dy, c = stimmen.most_common(1)[0]
        if dy != 0 and c >= 3 and c > 1.5 * stimmen.get(0.0, 0): versatz = dy
    if versatz:
        KN = {n: dict(v, y=v["y"] + versatz) for n, v in KN.items()}
    # mögliche Lagen eines Knotens quer: eigene Ebene und die Ebenen aller Gleisstücke, zu denen er gehört (eine Weiche
    # hat ihre «Heimat» oft auf dem abzweigenden Gleis, gezeichnet wird sie am durchgehenden)
    lagen = collections.defaultdict(set)
    for gl in N["gleise"]:
        if gl.get("y") is None: continue
        for n in gl["knoten"]:
            if n in KN: lagen[n].add(gl["y"] + versatz)
    for n, v in KN.items(): lagen[n].add(v["y"])
    # Knoten, die nicht auf einem gezeichneten Gleis liegen (Olten 12.11.: 18 % der Knoten um 1 Ebene daneben – das
    # Netzmodell folgt einer späteren Ebenenverschiebung nicht): zusätzlich die nächste gezeichnete Lage an ihrem x
    neben = set()
    for n, v in KN.items():
        p = Point(v["x"], v["y"])
        if tree is None or any(G[int(j)].distance(p) < 1.5 for j in tree.query(p.buffer(1.5))): continue
        neben.add(n)
        sonde = LineString([(v["x"], v["y"] - 30), (v["x"], v["y"] + 30)])
        ys = [t.y for j in tree.query(sonde) for q in [G[int(j)].intersection(sonde)] for t in getattr(q, "geoms", [q])
              if not t.is_empty and t.geom_type == "Point"]
        if ys: lagen[n].add(min(ys, key=lambda y: abs(y - v["y"])))
    osm_kn = {n: v for n, v in KN.items() if typ(n) in ("switch", "railway_crossing") or len(nachbarn[n]) >= 3}
    # Plan-Gleis -> Ways (Knoten mit Plankoordinate auf dem Gleis)
    g_ways = collections.defaultdict(set)
    for gl in N["gleise"]:
        for n in gl["knoten"]:
            v = KN.get(n)
            if not v or tree is None: continue
            p = Point(v["x"], v["y"])
            for j in tree.query(p.buffer(1.5)):
                if G[int(j)].distance(p) < 1.5: g_ways[int(j)].add(gl["way"])
    # doppelt gezeichnete Stücke (Abgangsstummel über dem Streckengleis, gleiches Gleis zweimal) weglassen: Linie liegt
    # fast ganz auf einer anderen, gleiche Farbe, und ihre Ways sind dort schon gezeichnet (oder sie hat keine)
    weg = set()
    for i, g in enumerate(G):
        for j in tree.query(g.buffer(1.0)) if tree else []:
            j = int(j)
            if j == i or j in weg or gleise[i]["farbe"] != gleise[j]["farbe"]: continue
            if g.length <= G[j].length + 1e-6 and g.intersection(G[j].buffer(1.0)).length >= 0.9 * g.length \
                    and g_ways.get(i, set()) <= g_ways.get(j, set()) and (g.length < G[j].length or i > j):
                weg.add(i); break
    if weg:
        alt = list(range(len(G))); keep = [i for i in alt if i not in weg]
        gleise = [gleise[i] for i in keep]; G = [G[i] for i in keep]
        g_ways = collections.defaultdict(set, {n: g_ways[o] for n, o in enumerate(keep) if o in g_ways})
        tree = STRtree(G) if G else None
    PK = plan_knoten(gleise, luecken) if G else []
    # DKW-Bögen clustern
    dkw_plan = []
    for b in boegen:
        for c in dkw_plan:
            if math.hypot(c[0] - b.x, c[1] - b.y) < 12: c[2] += 1; break
        else: dkw_plan.append([b.x, b.y, 1])
    # REGELN 2.4 (S2, 17.11.2026): OSM-DKW/EKW mit weniger als vier Armen in OSM (alle Ways) gilt als einfache Weiche
    # (Tag unvollständig, Konolfingen 1689231106) – kein VA1, sondern Prüfung wie eine Weiche (VB1)
    arme = osm_arme(TAGS, WAYN)
    unvollst = sorted(n for n in KN if "slip" in swt(n) and arme.get(n, 0) < 4)
    swt0 = swt
    swt = lambda n: "default" if n in unvollst else swt0(n)
    # VA1 / VA2
    for n, v in KN.items():
        if typ(n) == "switch" and ("double_slip" in swt(n) or "single_slip" in swt(n)):
            if not any(math.hypot(c[0] - v["x"], c[1] - v["y"]) < R_DKW for c in dkw_plan):
                bef("VA1", v["x"], v["y"], f"OSM-{'DKW' if 'double' in swt(n) else 'EKW'} {n} im Plan nicht als DKW gezeichnet", osm=n)
    for c in dkw_plan:
        if not any(("slip" in swt0(n)) and math.hypot(c[0] - v["x"], c[1] - v["y"]) < R_DKW for n, v in KN.items()):   # EKW-Bogenweiche hat 3 Arme (V4e)
            bef("VA2", c[0], c[1], "im Plan als DKW gezeichnet, in OSM keine DKW/EKW in der Nähe")
    # Zuordnung OSM-Knoten <-> Plan-Abzweig eins zu eins (nächste zuerst). Längs des Gleises darf der Plan den Abzweig
    # verschieben (Spurwechsel in Standardlänge, Entzerrung): Abstand quer zählt vierfach, Grenze 40 px längs.
    def kosten(n, p):
        v = KN[n]; dx = abs(v["x"] - p[0])
        dy = min(abs(y - p[1]) for y in lagen[n])
        return math.hypot(dx, 4 * dy) if dy < 10 else 1e9
    paare = sorted((kosten(n, p), n, i) for n in osm_kn for i, p in enumerate(PK))
    zu_osm, zu_plan = {}, {}
    for c, n, i in paare:
        if c > 40: break
        if n in zu_osm or i in zu_plan: continue
        zu_osm[n] = i; zu_plan[i] = n
    # zweiter Durchgang über die Topologie (Olten 12.11.: Weichenstrassen im Plan stark gestaucht, Abzweig > 40 px längs
    # neben der OSM-Weiche): gleiche Lage quer, bis 150 px längs, und mindestens zwei Äste des Abzweigs gehören zu Ways
    # dieser Weiche
    def aeste(i):
        return sum(1 for j in PK[i][3] if g_ways.get(j) and g_ways[j] & way_von_knoten.get(n_, set()))
    paare2 = []
    for n_ in osm_kn:
        if n_ in zu_osm: continue
        v = KN[n_]
        for i, p in enumerate(PK):
            if i in zu_plan: continue
            dy = min(abs(y - p[1]) for y in lagen[n_]); dx = abs(v["x"] - p[0])
            if dy < 4 and dx < 150 and aeste(i) >= 2: paare2.append((dx, n_, i))
    for c, n_, i in sorted(paare2):
        if n_ in zu_osm or i in zu_plan: continue
        zu_osm[n_] = i; zu_plan[i] = n_
    # dritter Durchgang (REGELN 2.3 Weichenstrasse, S2 18.11.2026): der Plan zeichnet den näheren Ast aus der Schrägen heraus,
    # die an der OSM-Weiche beginnt – Abzweig liegt schräg daneben (bis 60 px), mindestens zwei Äste gehören zu dieser Weiche
    paare3 = []
    for n_ in osm_kn:
        if n_ in zu_osm: continue
        v = KN[n_]
        for i, p in enumerate(PK):
            if i in zu_plan: continue
            dd = math.hypot(v["x"] - p[0], v["y"] - p[1])
            if dd < 60 and aeste(i) >= 2: paare3.append((dd, n_, i))
    for c, n_, i in sorted(paare3):
        if n_ in zu_osm or i in zu_plan: continue
        zu_osm[n_] = i; zu_plan[i] = n_
    # zwei OSM-Weichen dicht beieinander (< 12 m) zeichnet der Plan oft als einen Abzweig: zweite gilt als gezeichnet
    for n, v in osm_kn.items():
        if n in zu_osm: continue
        for m, i in list(zu_osm.items()):
            w = osm_kn[m]
            if m in nachbarn[n] and kosten(n, PK[i]) < 40: zu_osm[n] = i; break
    # REGELN 2.4 (V4e 22.11.2026, Neuchâtel DKW 3 und Gl. 2/1): OSM bildet eine DKW oft als Kreuzung mit vier Weichen
    # (double_slip, je 3 Arme) und zwei Bogen-Ways ab. Eine solche Bogenweiche gilt als gezeichnet, wenn der Plan an der
    # Kreuzung daneben (≤ 30 m) ein DKW-Symbol hat – sie ist Teil der DKW, kein eigener Abzweig
    kreuz_alle = {int(k): v for k, v in N["knoten"].items() if TAGS.get(int(k), {}).get("railway") == "railway_crossing"}
    def _dkw_teil(n, v):
        if "slip" not in swt0(n) or not dkw_plan or n not in K_LL: return False
        for X, w in kreuz_alle.items():
            if X not in K_LL or _m(K_LL[n], K_LL[X]) > 30: continue
            # Lage der Kreuzung im Plan; ohne eigene Ebene (Zwischenknoten) die Weiche selbst
            xy = (w["x"], w["y"] + versatz) if w.get("x") is not None and w.get("y") is not None else (v["x"], v["y"])
            if any(math.hypot(c[0] - xy[0], c[1] - xy[1]) < R_DKW for c in dkw_plan): return True
        return False
    # VB1: OSM-Weiche ohne Abzweig im Plan (DKW zählt über VA1)
    for n, v in KN.items():
        if typ(n) != "switch" or "slip" in swt(n) or n in zu_osm: continue
        if _dkw_teil(n, v): continue
        if len(nachbarn[n]) < 3: continue           # Ast nicht gezeichnet (stillgelegt, ausserhalb): kein Befund hier
        bef("VB1", v["x"], v["y"], f"OSM-Weiche {n} ohne Abzweig im Plan", osm=n)
    # VB2 / VC1
    for i, (x, y, art, idx, nr) in enumerate(PK):
        n0 = zu_plan.get(i)
        if n0 is None:
            if any(math.hypot(c[0] - x, c[1] - y) < R_DKW for c in dkw_plan): continue
            # V4e (22.11.2026, Vauseyon): Weiche hinter dem Planrand, auf der Abgangsschräge angedeutet (Regel 39b) – der
            # Stummel steht für eine OSM-Weiche ausserhalb des Plans, nicht für einen Abzweig an dieser Stelle
            if any(math.hypot(a_["x"] - x, a_["y"] - y) < 4 for a_ in N.get("angedeutet", [])): continue
            # V4e (22.11.2026, Chambrelien): OSM-DKW als Weichenpaar gezeichnet (zwei Abzweige dicht nacheinander, gleiche
            # Fahrmöglichkeiten) – zweiter Abzweig ist kein VB2; die Fahrwege prüft HT5
            if any("slip" in swt(n_) and math.hypot(v_["x"] - x, v_["y"] - y) < R_DKW for n_, v_ in KN.items()
                   if v_.get("x") is not None and v_.get("y") is not None): continue
            bef("VB2", x, y, f"Gleise {'kreuzen' if art == 'X' else 'berühren'} sich ({nr} Richtungen), in OSM keine Weiche/Kreuzung",
                ways=sorted({w for j in idx for w in g_ways.get(j, ())}), farben=sorted({gleise[j]["farbe"] for j in idx}))
            continue
        umg = {n0}
        for _ in range(3): umg |= {m for k in umg for m in nachbarn[k]}
        for j in idx:
            ws = g_ways.get(j)
            if ws and not any(any(k in WAYN.get(w, ()) for k in umg) for w in ws):
                bef("VC1", x, y, f"Gleis (Way {sorted(ws)[0]}) im Plan an Knoten {n0} angebunden, in OSM nicht", osm=n0, ways=sorted(ws))
    # VD1 Gleis auf Gleis
    for i, g in enumerate(G):
        for j in tree.query(g.buffer(0.5)) if tree else []:
            j = int(j)
            if j <= i: continue
            ov = g.intersection(G[j].buffer(0.5))      # 0,5 px: Abzweig mit Ausrundung liegt nur wenige px tangential an
            if ov.length > 12 and G[j].intersection(g.buffer(0.5)).length > 12:
                c = ov.centroid
                if not any(l.contains(c) for l in luecken):
                    bef("VD1", c.x, c.y, f"zwei Gleise {ov.length:.0f} px aufeinander")
    # VD2 Perron auf Gleis
    for p in perrons:
        pb = p.buffer(3.0, cap_style=2)
        for j in tree.query(pb) if tree else []:
            L = G[int(j)].intersection(pb).length
            if L > 4:
                c = G[int(j)].intersection(pb).centroid
                bef("VD2", c.x, c.y, f"Gleis läuft {L:.0f} px durch ein Perron")
    return BEF, dict(dkw_osm_unvollstaendig=unvollst, gleise=len(G), knoten_plan=len(PK), dkw_plan=len(dkw_plan), knoten_osm=len(osm_kn), versatz_y=versatz,
                    netz_auf_plan=round(1 - len(neben) / max(1, len(KN)), 2))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("--osm", required=True)
    ap.add_argument("--json"); ap.add_argument("--key"); ap.add_argument("--alle", action="store_true"); ap.add_argument("--out")
    A = ap.parse_args()
    TAGS, WAYN = osm_tags(A.osm)
    jobs = []
    if A.alle:
        for f in sorted(os.listdir(A.b)):
            k = f[:-len("_netz.json")] if f.endswith("_netz.json") else f[:-5] if f.endswith(".json") else None
            if k and os.path.exists(os.path.join(A.a, f"{k}.svg")): jobs.append((k, os.path.join(A.a, f"{k}.svg"), os.path.join(A.b, f)))
        os.makedirs(A.out, exist_ok=True)
    else:
        jobs = [(A.key or os.path.basename(A.a)[:-4], A.a, A.b)]
    summe = {}
    for k, s, n in jobs:
        try:
            B, info = abgleich(open(s).read(), json.load(open(n)), TAGS, WAYN)
        except Exception as e:
            print(k, "Fehler", e, file=sys.stderr); summe[k] = dict(fehler=str(e)[:200]); continue
        z = dict(collections.Counter(b["regel"] for b in B))
        summe[k] = dict(z, **info)
        print(f"{k:<34} {z}")
        ziel = os.path.join(A.out, f"{k}.json") if A.alle else A.json
        if ziel: json.dump(dict(plan=k, befunde=B, info=info), open(ziel, "w"), ensure_ascii=False, indent=0)
    if A.alle:
        json.dump(summe, open(os.path.join(A.out, "_summe.json"), "w"), ensure_ascii=False, indent=1)
        t = collections.Counter()
        for v in summe.values(): t.update({r: c for r, c in v.items() if r[:1] == "V" and isinstance(c, int)})
        print("OSM-Abgleich:", len(summe), "Pläne", dict(sorted(t.items())))


if __name__ == "__main__":
    main()

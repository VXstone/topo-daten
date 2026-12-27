"""Netz-Topologie für Linien-Regionen (Region MOB, 21.10.2026): Betriebspunkte entlang der Linien statt Achsensuche.

  python3 topologie_linien.py <region.json> <betriebspunkte.json> <konfig.json> <name>

Für jede Linie (ref) die Achse = längster Weg über die Streckengleise mit dieser Nummer (Gleise ohne Nummer übernehmen
die Nummer der Nachbarn). Betriebspunkte bis 400 m neben der Achse liegen in Achsrichtung auf der Linie; Kanten verbinden
aufeinanderfolgende Punkte. Achsenden ohne Betriebspunkt = Abgang (Ort aus region_lines.json / orte.json nach Peilung).
Betriebspunkte mit Weichen (betriebspunkte.json "weichen" > 0) sind Bahnhöfe (eigener Spurplan), sonst Halte.
Schreibt <name>_topologie.json (Format wie netz_topologie.py) und <slug>_axis.json je Bahnhof (Regel 25).
"""
import json, math, sys, os, collections, re, unicodedata
import numpy as np
import networkx as nx
from shapely.geometry import LineString, Point, MultiPoint
from shapely.ops import substring

SRC, BPF, KONF, NAME = sys.argv[1:5]
D = json.load(open(SRC))["elements"]; BP = json.load(open(BPF)); K = json.load(open(KONF))
ORTE = json.load(open("orte.json")) if os.path.exists("orte.json") else {}
FERN_E = json.load(open("fern_enden.json")) if os.path.exists("fern_enden.json") else {}
LINE_TOWNS = {k: v for k, v in (json.load(open("region_lines.json")).items() if os.path.exists("region_lines.json") else []) if not k.startswith("_")}
lats = [g["lat"] for e in D if e["type"] == "way" for g in e["geometry"]]
lons = [g["lon"] for e in D if e["type"] == "way" for g in e["geometry"]]
LAT0, LON0 = (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110540
xy = lambda la, lo: ((lo - LON0) * KX, (la - LAT0) * KY)
to_ll = lambda x, y: [LAT0 + y / KY, LON0 + x / KX]
run = [e for e in D if e["type"] == "way" and e["tags"].get("railway") == "rail" and not e["tags"].get("service")]
P = {n: xy(g["lat"], g["lon"]) for w in run for n, g in zip(w["nodes"], w["geometry"])}
G = nx.Graph()
for w in run:
    for a, b in zip(w["nodes"], w["nodes"][1:]): G.add_edge(a, b, way=w["id"])
wref = {w["id"]: w["tags"].get("ref") for w in run}
WSP = {w["id"]: w["tags"].get("spur", "1435") for w in run}
_deg = collections.Counter(n for e in D if e["type"] == "way" and e["tags"].get("railway") == "rail" for n in (e["nodes"][0], e["nodes"][-1]))
_mid = {n for e in D if e["type"] == "way" and e["tags"].get("railway") == "rail" for n in e["nodes"][1:-1]}
_stop = {e["id"] for e in D if e["type"] == "node" and e.get("tags", {}).get("railway") == "buffer_stop"}
for _ in range(40):
    ch = False
    for w in run:
        if wref[w["id"]]: continue
        _sp = w["tags"].get("spur", "1435")          # Nummer nur innerhalb derselben Spur übernehmen (Zweisimmen: 320 neben 120/321)
        nb = collections.Counter(wref[G[n][m]["way"]] for n in (w["nodes"][0], w["nodes"][-1]) for m in G[n]
                                 if wref[G[n][m]["way"]] and WSP[G[n][m]["way"]] == _sp)
        if nb: wref[w["id"]] = nb.most_common(1)[0][0]; ch = True
    if not ch: break
WL = {w["id"]: LineString([P[n] for n in w["nodes"]]) for w in run if len(w["nodes"]) > 1}

def spine(ref):
    H = nx.Graph()
    for w in run:
        if wref[w["id"]] != ref: continue
        for a, b in zip(w["nodes"], w["nodes"][1:]): H.add_edge(a, b, w=math.dist(P[a], P[b]))
    if not H.number_of_nodes(): return None
    # Eine Linie, die ein Stück weit unter der Nummer einer anderen läuft, bleibt eine Linie (27.12.2026, 910 Landquart – Klosters – Sagliains:
    # zwischen Klosters Dorf und Platz trägt das Gleis die 915; sonst fiel die kürzere Hälfte weg; REGELN 1.27). Nur Teile ab 1 km,
    # höchstens 2 km Lücke, auf Gleisen derselben Spur; dafür zählen auch Spurwechsel und Bahnhofgleise (service=crossover, siding).
    lang = lambda c: sum(d_["w"] for _, _, d_ in H.subgraph(c).edges(data=True))
    teile = sorted((c for c in nx.connected_components(H) if lang(c) >= 1000), key=lang, reverse=True)
    if len(teile) > 1 and ref in K.get("linien", []):             # nur Linien der Region, nicht die daneben gezeichnete Normalspur
        sp_ = collections.Counter(WSP[w["id"]] for w in run if wref[w["id"]] == ref).most_common(1)[0][0]
        A = nx.Graph()
        for w in D:
            if w["type"] != "way" or w["tags"].get("railway") != "rail" or w["tags"].get("service", "siding") not in ("siding", "crossover") or w["tags"].get("spur", "1435") != sp_: continue
            for n, g in zip(w["nodes"], w["geometry"]): P.setdefault(n, xy(g["lat"], g["lon"]))
            for a, b in zip(w["nodes"], w["nodes"][1:]): A.add_edge(a, b, w=math.dist(P[a], P[b]))
        ganz = set(teile.pop(0))
        while teile:
            d_, weg = nx.multi_source_dijkstra(A, {n for n in ganz if n in A}, cutoff=2000, weight="w")
            mp_ = MultiPoint([P[n] for n in ganz])                    # Parallelgleis: verlängert die Linie nicht (Killwangen 710)
            teile = [c for c in teile if max(mp_.distance(Point(P[n])) for n in c if H.degree(n) == 1 or len(c) < 3) >= 1000]
            nah = [(min((d_[n], n) for n in c if n in d_), c) for c in teile if any(n in d_ for n in c)]
            if not nah: break
            (l_, n), c = min(nah, key=lambda t: t[0])
            for a, b in zip(weg[n], weg[n][1:]): H.add_edge(a, b, w=math.dist(P[a], P[b]))
            print(f"Linie {ref}: Teilstück angeschlossen ({l_:.0f} m unter anderer Nummer)"); ganz |= set(c) | set(weg[n]); teile.remove(c)
    comp = max(nx.connected_components(H), key=lambda c: sum(math.dist(P[a], P[b]) for a, b in H.subgraph(c).edges))
    Hc = H.subgraph(comp)
    # Enden = Knoten mit einem Nachbarn; das Paar mit dem grössten Luftlinienabstand, dazwischen der kürzeste Weg
    # (nicht der längste Weg: der läuft in Bahnhöfen über Parallelgleise hin und zurück, Zweisimmen 320)
    ends = [n for n in Hc if Hc.degree(n) == 1] or list(Hc)
    a, b = max(((u, v) for i, u in enumerate(ends) for v in ends[i + 1:]), key=lambda t: math.dist(P[t[0]], P[t[1]]), default=(ends[0], ends[0]))
    # Am Rand des Ausschnitts (geschnittene Knoten, negative Nummer) enden Parallelgleise fast gleich weit weg; dann entscheidet nicht der Zufall von
    # einem Meter, sondern der kürzeste Weg (RG4 27.12.2026: die 710 sprang in Killwangen aufs Nachbargleis, als der Plan im Westen länger wurde)
    _lw = lambda u, v: nx.shortest_path_length(Hc, u, v, weight="w")
    a, b = min(((u, v) for u in [a] + [n for n in ends if n < 0 and a < 0] for v in [b] + [n for n in ends if n < 0 and b < 0]
                if u != v and math.dist(P[u], P[v]) > math.dist(P[a], P[b]) - 1.2 and math.dist(P[u], P[a]) < 30 and math.dist(P[v], P[b]) < 30), key=lambda t: _lw(*t), default=(a, b))
    p = nx.shortest_path(Hc, a, b, weight="w")
    return LineString([P[n] for n in p]) if len(p) > 1 else None

def cross_count(x, y, ux, uy, half=16, ref=None):
    """Gleise quer zur Achse; mit ref nur Gleise dieser Linie (Sagliains: Vereina- und Engadinerlinie nebeneinander, 29.10.2026)."""
    seg = LineString([(x - uy * half, y + ux * half), (x + uy * half, y - ux * half)]); c = 0
    for wid, ls in WL.items():
        if ref is not None and wref.get(wid) != ref: continue
        if ls.distance(Point(x, y)) > half + 2: continue
        it = ls.intersection(seg)
        if not it.is_empty: c += len(getattr(it, "geoms", [it]))
    return c
def tracks_at(ln, s_, half=16, ref=None):
    p0, p1 = ln.interpolate(max(s_ - 5, 0)), ln.interpolate(min(s_ + 5, ln.length))
    L_ = math.dist((p0.x, p0.y), (p1.x, p1.y)) or 1
    return cross_count((p0.x + p1.x) / 2, (p0.y + p1.y) / 2, (p1.x - p0.x) / L_, (p1.y - p0.y) / L_, half, ref)

refs = sorted({r for r in wref.values() if r})
SP = {r: spine(r) for r in refs}; SP = {r: ln for r, ln in SP.items() if ln is not None and ln.length > 150}
SPUR = {r: collections.Counter(w["tags"].get("spur", "1435") for w in run if wref[w["id"]] == r).most_common(1)[0][0] for r in SP}
print("Achsen:", {r: round(ln.length) for r, ln in SP.items()})
nodes, edges = [], []
def add(**kw): kw["id"] = len(nodes); nodes.append(kw); return kw["id"]
bpid = {}
for key, b in BP.items():
    x, y = xy(b["lat"], b["lon"])
    kind = "station" if b.get("weichen", 0) > 0 or b.get("normalspur") or key in K.get("als_bahnhof", []) else "halt"
    if b["name"] in K.get("als_halt", []): kind = "halt"
    bpid[key] = add(name=b["name"], kind=kind, x=x, y=y)
for r, ln in SP.items():
    on = []
    for key, b in BP.items():
        pt = Point(nodes[bpid[key]]["x"], nodes[bpid[key]]["y"])
        if SPUR[r] not in b.get("spuren", []): continue          # nur Betriebspunkte derselben Spur (Montreux: 100/120/121 nebeneinander)
        _d = ln.distance(pt)
        # Liegt der Punkt direkt auf einer Linie (< 60 m), gehören nur Linien bis 100 m dazu (Sasslatsch: 960 bei 1 m, 910 bei 269 m)
        _auf = min(l_.distance(pt) for r_, l_ in SP.items() if SPUR[r_] in b.get("spuren", [])) < 60
        if _auf and _d >= 100 and b["name"] not in K.get("bp_abstand_je", {}): continue
        if _d < K.get("bp_abstand_je", {}).get(b["name"], K.get("bp_abstand_m", 300)): on.append((ln.project(pt), bpid[key]))
    on.sort()
    # Achsenden ohne Betriebspunkt: Abgang
    for s_end in (0.0, ln.length):
        q = ln.interpolate(s_end)
        # Abgang nur an offenen Enden (Gleis endet ohne Prellbock und ohne Anschluss: Ausschnittrand oder Datenrand)
        _n_end = min(P, key=lambda n_: math.dist(P[n_], (q.x, q.y)))
        if _deg[_n_end] != 1 or _n_end in _mid or _n_end in _stop: continue
        if on and min(math.dist((q.x, q.y), (nodes[i_]["x"], nodes[i_]["y"])) for _, i_ in on) < K.get("abgang_ab_m", 150): continue
        inner = ln.interpolate(min(max(s_end + (300 if s_end == 0 else -300), 0), ln.length))
        bx, by = q.x - inner.x, q.y - inner.y; town, best = None, None
        if str(_n_end) in FERN_E:          # Fernpunkt 3 km weiter auf der Strecke (region_vorbereiten): Peilung von dort
            fx, fy = xy(*FERN_E[str(_n_end)]); bx, by = fx - q.x, fy - q.y
        for t in LINE_TOWNS.get(r, list(ORTE)):
            if t not in ORTE: continue
            tx, ty = xy(*ORTE[t])
            if math.hypot(tx - q.x, ty - q.y) < 1200: continue
            ca = (bx * (tx - q.x) + by * (ty - q.y)) / (math.hypot(bx, by) * math.hypot(tx - q.x, ty - q.y) + 1e-9)
            if best is None or ca > best: best, town = ca, t
        if not (best and best > 0.2): continue          # kein Zielort in dieser Richtung: Bahnhofsgleis am Ausschnittrand, kein Abgang
        on.append((s_end, add(name=f"Abgang {r}", kind="exit", x=q.x, y=q.y, ref=r, town=town if best and best > 0.2 else None)))
    on.sort()
    for (s0, a), (s1, b) in zip(on, on[1:]):
        if a == b or s1 - s0 < 20: continue
        sub = substring(ln, s0, s1)
        gg = [(round(x, 1), round(y, 1)) for x, y in sub.coords]
        gg = [(nodes[a]["x"], nodes[a]["y"])] + gg + [(nodes[b]["x"], nodes[b]["y"])]
        tr = sorted(tracks_at(ln, s0 + (s1 - s0) * f, ref=r) for f in (0.3, 0.5, 0.7))[1]
        edges.append(dict(a=a, b=b, ref=r, refs=[r], tracks=int(max(1, min(4, tr))), length=round(s1 - s0, 1), geom=[list(p) for p in gg]))
for n in nodes:
    if n["kind"] not in ("station", "halt"): continue
    best = min(SP.items(), key=lambda t: t[1].distance(Point(n["x"], n["y"])))
    n["tracks"] = tracks_at(best[1], best[1].project(Point(n["x"], n["y"])), half=30)
# Parallele Abgänge zusammenlegen (30.10.2026, Klosters Platz – Klosters Dorf: 910 und 915 laufen auf der Doppelspur
# nebeneinander und wurden zwei getrennte Strecken mit zwei Beschriftungen): zwei Abgänge desselben Bahnhofs, deren
# Strecken über mindestens 70 % der kürzeren Länge höchstens 30 m auseinanderliegen, sind eine Strecke mit der Summe
# der Gleise und beiden Liniennummern. Konfig «abgaenge_zusammen»: false schaltet ab.
if K.get("abgaenge_zusammen", True):
    _ex = {n["id"] for n in nodes if n["kind"] == "exit"}
    _ee = [e for e in edges if (e["a"] in _ex) != (e["b"] in _ex)]
    _weg = set()
    for i_, e1 in enumerate(_ee):
        for e2 in _ee[i_ + 1:]:
            if id(e1) in _weg or id(e2) in _weg: continue
            s1 = e1["b"] if e1["a"] in _ex else e1["a"]; s2 = e2["b"] if e2["a"] in _ex else e2["a"]
            if s1 != s2: continue
            l1, l2 = LineString(e1["geom"]), LineString(e2["geom"])
            kurz, lang = (l1, l2) if l1.length <= l2.length else (l2, l1)
            if kurz.length < 100 or kurz.intersection(lang.buffer(30)).length < 0.7 * kurz.length: continue
            haupt, neben = (e1, e2) if l1.length >= l2.length else (e2, e1)
            haupt["refs"] = sorted(set(haupt.get("refs", [haupt["ref"]])) | set(neben.get("refs", [neben["ref"]])))
            haupt["tracks"] = int(min(4, haupt["tracks"] + neben["tracks"]))
            xh = haupt["a"] if haupt["a"] in _ex else haupt["b"]; xn = neben["a"] if neben["a"] in _ex else neben["b"]
            nodes[xh]["refs"] = haupt["refs"]
            if not nodes[xh].get("town"): nodes[xh]["town"] = nodes[xn].get("town")
            _weg.add(id(neben))
            print("Abgänge zusammengelegt:", nodes[s1]["name"], haupt["refs"], "->", nodes[xh].get("town"), haupt["tracks"], "Gleise")
    edges = [e for e in edges if id(e) not in _weg]
used = {e["a"] for e in edges} | {e["b"] for e in edges}
BB = [min(x for x, _ in P.values()), min(y for _, y in P.values()), max(x for x, _ in P.values()), max(y for _, y in P.values())]
json.dump(dict(nodes=[n for n in nodes if n["id"] in used], edges=edges, bbox=BB), open(f"{NAME}_topologie.json", "w"), ensure_ascii=False)
print("Kanten:", len(edges), "Knoten:", collections.Counter(n["kind"] for n in nodes if n["id"] in used))
fehlt = [n["name"] for n in nodes if n["id"] not in used]
if fehlt: print("ohne Strecke:", fehlt)
# Achsen der Bahnhöfe (Regel 25): Linie nach Konfig "achse_linie" {Bahnhof: ref}, sonst die nächste Achse, ±3 km
def slug(s_):
    s_ = unicodedata.normalize("NFKD", s_).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s_).strip("_")
def _durchgehend(ln, r, s_, pt):
    """Achse durchgehend (REGELN 1.27, B1/G1 17.11.2026, Glion: «keine Spitzkehre – die Strecke läuft durch den Bahnhof»):
    liegt der Bahnhof näher als 3 km am Ende seiner Linie und beginnt/endet dort eine andere Linie (Enden ≤ 120 m) ohne
    Richtungsumkehr (Winkel zwischen ankommender und weiterführender Richtung ≤ 75°), wird die Achse über das Ende hinaus
    auf dieser Linie fortgesetzt. Sonst endet die Achse am Linienende und alles dahinter fiele auf den letzten Achspunkt.
    Konfig «achse_durchgehend»: false schaltet ab."""
    if not K.get("achse_durchgehend", True): return ln, s_
    def richtung(l_, am_ende):          # Richtung, mit der l_ an diesem Ende ankommt (vom Inneren zum Ende)
        e = l_.interpolate(l_.length if am_ende else 0.0); i = l_.interpolate(max(0.0, l_.length - 300) if am_ende else min(300.0, l_.length))
        v = np.array([e.x - i.x, e.y - i.y]); return v / (np.linalg.norm(v) or 1)
    for am_ende in (False, True):
        if (ln.length - s_ if am_ende else s_) >= 3000: continue
        e = ln.interpolate(ln.length if am_ende else 0.0)
        kand = []
        for r2, l2 in SP.items():
            if r2 == r: continue
            for e2_ende in (False, True):
                q = l2.interpolate(l2.length if e2_ende else 0.0)
                if math.dist((q.x, q.y), (e.x, e.y)) > 120: continue
                # Fahrt über den Treffpunkt: am Ende von ln ankommen und auf l2 weg – bzw. auf l2 ankommen und auf ln weg
                if am_ende: v_in, v_out = richtung(ln, True), -richtung(l2, e2_ende)
                else: v_in, v_out = richtung(l2, e2_ende), -richtung(ln, False)
                w = math.degrees(math.acos(max(-1.0, min(1.0, float(v_in @ v_out)))))
                if w <= 75: kand.append((w, r2, e2_ende, l2))
        if not kand: continue
        w, r2, e2_ende, l2 = min(kand, key=lambda t: t[0])
        c2 = list(l2.coords)
        if am_ende:
            c2 = c2 if not e2_ende else c2[::-1]               # l2 ab dem Treffpunkt weg
            ln = LineString(list(ln.coords) + c2[1:])
        else:
            c2 = c2 if e2_ende else c2[::-1]                   # l2 zum Treffpunkt hin
            ln = LineString(c2[:-1] + list(ln.coords)); s_ = ln.project(pt)
        print(f"Achse durchgehend: {n['name']} {r} {'→' if am_ende else '←'} {r2} ({w:.0f}°)")
    return ln, s_


def _gerader(r, pt, nah):
    """Knickt die Linie r am Bahnhof (> 60°) und eine andere verbundene Linie läuft dort gerade durch (≤ 30°), folgt die Achse der
    geraden (REGELN 1.27, 26.12.2026, Bever: die Engadinerlinie 960 endet im Bahnhof und führt gerade nach Samedan weiter, die
    Albulalinie 940 biegt am Kopf um 90° ab und ist der seitliche Abgang). Gemessen über Sehnen von 700 m beidseits.
    Endet die gerade Linie im Bahnhof (≤ 800 m), läuft die Achse dort auf r weiter."""
    def knick(l_):
        s0 = l_.project(pt)
        if s0 < 700 or l_.length - s0 < 700: return None
        a, m, b = (l_.interpolate(s0 + d_) for d_ in (-700, 0, 700))
        w = math.degrees(math.atan2(b.y - m.y, b.x - m.x) - math.atan2(m.y - a.y, m.x - a.x))
        return abs((w + 180) % 360 - 180)
    k0 = knick(SP[r])
    if k0 is None or k0 <= 60: return None
    kand = []
    for r2 in nah:
        if r2 == r: continue
        l2 = SP[r2]; fas = [l2]
        for e2_ende in (False, True):                            # Fortsetzung auf r, in beiden Richtungen probieren
            e = Point(l2.coords[-1 if e2_ende else 0])
            if e.distance(pt) > 800 or e.distance(SP[r]) > 20: continue
            c2 = list(l2.coords) if e2_ende else list(l2.coords)[::-1]; q = SP[r].project(e)
            for t in (substring(SP[r], q, SP[r].length), substring(SP[r], q, 0)):
                if t.length > 100: fas.append(LineString(c2 + [p_ for p_ in t.coords if math.dist(p_, c2[-1]) > 25]))
        kand += [(k_, r2, l_) for l_ in fas if (k_ := knick(l_)) is not None and k_ <= 30]
    if not kand: return None
    k_, r2, l_ = min(kand, key=lambda t: t[0])
    print(f"Achse gerade durch: {n['name']} {r2} ({k_:.0f}°) statt {r} ({k0:.0f}°)")
    return r2, l_


GX = nx.Graph()                                                       # alle Gleise samt Weichenverbindungen
for w in D:
    if w["type"] == "way" and w["tags"].get("railway") == "rail":
        for n_, g_ in zip(w["nodes"], w["geometry"]): P.setdefault(n_, xy(g_["lat"], g_["lon"]))
        for a_, b_ in zip(w["nodes"], w["nodes"][1:]):
            if a_ != b_: GX.add_edge(a_, b_, way=w["id"], l=math.dist(P[a_], P[b_]))
for n in nodes:
    if n["kind"] != "station" or n["id"] not in used: continue
    pt = Point(n["x"], n["y"])
    # Liegen mehrere Linien am Bahnhof (≤ 60 m), folgt die Achse der mehrgleisigen (RG2 25.12.2026, Wettingen: die zweigleisige 710
    # läuft beidseits weiter, die einspurige 703 lag 5 m näher am Stationsknoten und bog die 710 zum seitlichen Abgang; REGELN 1.27)
    # Nur Linien, die am Bahnhof mit dem nächsten Gleis verbunden sind (Baden Oberstadt: die 710 kreuzt nur, Brücke)
    # Eine Linie, die nur als Ast angedeutet ist (Konfig «aeste»), gibt keine Achse vor, wenn eine Linie der Region am Bahnhof liegt
    # (27.12.2026, Chur: der Stationsknoten liegt am Vorplatz bei der Arosabahn 930, die Hauptgleise der 920 100 m daneben; REGELN 1.27)
    _eig = [r_ for r_ in SP if r_ in K.get("linien", []) and SP[r_].distance(pt) <= 200]
    SPA = {r_: l_ for r_, l_ in SP.items() if r_ in _eig or SPUR[r_] not in {SPUR[e_] for e_ in _eig}} if _eig else SP    # andere Spur (Montreux SBB) bleibt
    _r0 = min(SPA, key=lambda r_: SP[r_].distance(pt)); _k0 = [k_ for k_ in GX if math.dist(P[k_], (pt.x, pt.y)) <= 80 and any(wref.get(GX[k_][m_]["way"]) == _r0 for m_ in GX[k_])]
    _err = nx.multi_source_dijkstra_path_length(GX, set(_k0), cutoff=800, weight="l") if _k0 else {}
    _verb = {wref.get(GX[k_][m_]["way"]) for k_ in _err for m_ in GX[k_]} | {_r0}
    _nah = [r_ for r_ in SPA if SP[r_].distance(pt) <= 60 and r_ in _verb]
    def _mehrgleisig(r_):
        l_ = SP[r_]; s0_ = l_.project(pt)
        q_ = [max(s0_ - 800, 30), min(s0_ + 800, l_.length - 30)]      # höchstens bis zum Datenrand, mindestens 300 m vom Bahnhof
        return all(abs(x_ - s0_) >= 300 and tracks_at(l_, x_, ref=r_) >= 2 for x_ in q_)
    r = K.get("achse_linie", {}).get(n["name"]) or min(_nah or SPA, key=lambda r_: (not _mehrgleisig(r_) if len(_nah) > 1 else 0, SP[r_].distance(pt)))
    _ger = None if n["name"] in K.get("achse_linie", {}) else _gerader(r, pt, _nah)
    if _ger: r, ln = _ger; s_ = ln.project(pt)
    else:
        ln = SP[r]; s_ = ln.project(pt)
        ln, s_ = _durchgehend(ln, r, s_, pt)
    sub = substring(ln, max(s_ - 3000, 0), min(s_ + 3000, ln.length))
    # Achse der mehrgleisigen Linie neben einer anderen: nur an deren Gleise anschmiegen (spurplan_schema Regel 26)
    # (auch wenn die andere Linie erst am Bahnhofskopf abzweigt und dort ≥ 100 m dicht daneben läuft: Mägenwil West, 646)
    def _neben(x):
        return SP[x].intersection(SP[r].buffer(12)).length >= 100 and SP[x].intersection(SP[r].buffer(12)).distance(pt) <= 700
    # Knickt die Strecke am Bahnhof (REGELN 2.15, knick_abgaenge.json: Giesshübel 712), bleibt das Anschmiegen an alle Gleise
    _kn = {k_["bahnhof"] for k_ in (json.load(open("knick_abgaenge.json")) if os.path.exists("knick_abgaenge.json") else [])}
    _mg = {"nur_linie": True} if slug(n["name"]) not in _kn and _mehrgleisig(r) and any(x != r and not _mehrgleisig(x) and (x in _nah or _neben(x)) for x in SP) else {}
    json.dump(dict(**_mg, ref=r, coords=[to_ll(x, y) for x, y in sub.coords]), open(slug(n["name"]) + "_axis.json", "w"))


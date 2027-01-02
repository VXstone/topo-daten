"""
Netzplan mit eingebetteten Spurplänen (Prinzip Dreieck Kerzers–Ins–Murten, vollautomatisch).

1. Topologie bereinigen (wie netz_layout.py); Bahnhöfe mit Spurplan = starre Kästen (waagrecht).
   Bahnhöfe, deren Gleise schon im Plan eines grösseren Nachbarn liegen, werden Halte.
2. Jede Netzkante an einem Bahnhof wird einer Anschlussgruppe im Spurplan zugeordnet
   (Peilung Strecke ↔ Peilung Anschluss, Linie als Zusatzkriterium). Daraus: Ankerpunkt im Kasten
   und Austrittsrichtung (rechts, links oder schräg).
3. Kantenrichtungen: 0/60/90/120° (+Gegenrichtungen); an Ankern nur Richtungen, die nicht in den
   Bahnhof zurückführen (±60° um die Austrittsrichtung).
4. Ausgleichsrechnung: Unbekannte = Kastenmittelpunkte und Punktknoten; Kantenendpunkte = Mittelpunkt
   + Anker. Richtung exakt, Länge ~ L_geo^0.75, schwacher Zug zur Geografie. Überlappen Kästen,
   wird der Massstab vergrössert.
5. Zeichnen: Spurpläne, je Strecke k parallele Gleise exakt an die Anschlüsse, Halte, Kreuzungsstellen,
   Abgänge.
Aufruf: python3 netz_plan.py olten_region "Region Olten" ausgabe.svg
"""
import json, math, sys, os, re, unicodedata, collections, heapq, itertools
import numpy as np
def _cr(a, b): return float(a[0] * b[1] - a[1] * b[0])

NAME, TITLE, OUTF = sys.argv[1], sys.argv[2], sys.argv[3]
GEO_W = float(os.environ.get("GEO_W", "0.03"))
CFG = dict(S=0.42, lane=24, scale=0.30, len_pow=0.75, merge_station_m=1250, merge_junction_m=420,
           drop_end_m=700, snap_end_m=150, cover_m=1300, stub=14, R=9, min_len=dict(inset=60, halt=55, junction=45, exit=60, via=40),
           box_gap=30)
G, BK = "#00862f", "#111"
TAN60 = math.tan(math.radians(60))
TG = CFG["lane"] * CFG["S"]                     # Gleisabstand Strecke = Ebenenabstand im Spurplan
T = json.load(open(f"{NAME}_topologie.json"))
def slug_de(s):
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue")): s = s.replace(a, b)
    return slug(s)


def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")
nodes = {n["id"]: dict(n) for n in T["nodes"]}
# Lage "knoten_bahnhof": {"#<id>": "Name"} – ein Abzweig der Topologie ist ein Bahnhof mit eigenem Spurplan
# (27.10.2026: Abzweig #54 = Neuchâtel Vauseyon, Hinweis 2ayi)
_L00 = json.load(open(f"{NAME}_lage.json")) if os.path.exists(f"{NAME}_lage.json") else {}
for _k, _nm in _L00.get("knoten_bahnhof", {}).items():
    if int(_k.lstrip("#")) in nodes: nodes[int(_k.lstrip("#"))].update(name=_nm, kind="station")
edges = [dict(e) for e in T["edges"]]
def dist(a, b): return math.hypot(nodes[a]["x"] - nodes[b]["x"], nodes[a]["y"] - nodes[b]["y"])
def relabel(old, new):
    for e in edges:
        if e["a"] == old: e["a"] = new
        if e["b"] == old: e["b"] = new
    nodes.pop(old, None)
def drop_loops():
    global edges
    edges = [e for e in edges if e["a"] != e["b"]]
    uniq = {}
    for e in edges:
        k = tuple(sorted((e["a"], e["b"]))) + (e.get("_eigen"),)     # "_eigen": eigene Strecke, nicht mit paralleler zusammenlegen (531 Olten, 15.10.)
        if k in uniq:
            u = uniq[k]; u["tracks"] = max(u["tracks"], e["tracks"]); u["refs"] = sorted(set(u["refs"]) | set(e["refs"]))
            if e["length"] < u["length"]: u["geom"], u["length"] = (e["geom"] if e["a"] == u["a"] else e["geom"][::-1]), e["length"]
        else: uniq[k] = e
    edges = list(uniq.values())

# ------------------------------------------------------------------ 1. Bereinigen, Kästen
PORTS = {}
L0 = json.load(open(f"{NAME}_lage.json")) if os.path.exists(f"{NAME}_lage.json") else {}
CFG.update(L0.get("cfg", {}))       # Lage "cfg": Grundwerte je Region (Region MOB: dichte Betriebspunkte, cover_m/merge_station_m kleiner)
for i, n in nodes.items():
    n["inset"] = None
    # V4e (22.11.2026): Schlüssel mit Umlaut als ae/oe/ue zuerst (Zihlbrücke = «zihlbruecke»; «zihlbrucke» war eine
    # veraltete Oktober-Fassung in der Werkstatt – der Regionalplan zeigte sie statt des Bahnhofplans, REGELN 0.9)
    _sl = next((c for c in (slug_de(n["name"]), slug(n["name"])) if os.path.exists(c + "_ports.json")), None)
    if n["kind"] == "station" and _sl:
        n["inset"] = _sl
        # keine eigene Fassung für den Regionalplan mehr (E1 30.11.2026, REGELN 4.11 «eine Fassung je Bahnhof»):
        # der Regionalplan nimmt immer den Bahnhofplan <b>_ports.json / <b>_bare.svg
        PORTS[i] = json.load(open(n["inset"] + "_ports.json")); PORTS[i]["_inset"] = n["inset"]
        # Abgang der Meterspur im Bahnhofplan (REGELN 2.12; Biel und Ins, 26.12.2026): Anschluss, sobald eine Strecke der Region auf
        # seinem OSM-Way liegt; sonst bleiben Pfeil und Ziel wie im Bahnhofplan
        _wh = {w_ for e_ in edges if i in (e_["a"], e_["b"]) for w_ in e_.get("ways", ())}
        PORTS[i]["ports"] += [p_ for p_ in PORTS[i].get("meterspur_ports", []) if p_["way"] in _wh]
for a in [i for i in nodes if nodes[i]["inset"]]:
    for b in [i for i in nodes if nodes[i]["inset"]]:
        if a != b and dist(a, b) < CFG["cover_m"] and nodes[b]["name"] not in L0.get("als_halt", []) \
                and nodes[a]["name"] not in L0.get("eigenes_feld", []):
            ka = (PORTS[a]["W"] * PORTS[a]["H"], len(PORTS[a]["ports"])); kb = (PORTS[b]["W"] * PORTS[b]["H"], len(PORTS[b]["ports"]))
            if ka < kb: nodes[a]["covered"] = b
for i, n in nodes.items():
    if n.get("covered") is not None or (n["kind"] == "station" and not n["inset"]) or n["name"] in L0.get("als_halt", []):
        n["inset"] = None; n["kind"] = "halt"; PORTS.pop(i, None)
# Lose Enden, die nahe an einer anderen Strecke enden (Gleisdreieck/Schleife, deren Anfang beim
# Abziehen paralleler Achsen verloren ging): Strecke dort teilen und anschliessen
from shapely.geometry import LineString as _LSg, Point as _Pt
from shapely.ops import substring as _sub
for nid in [n for n in nodes if nodes[n]["kind"] == "end"]:
    own = [e for e in edges if nid in (e["a"], e["b"])]
    if len(own) != 1: continue
    p = _Pt(nodes[nid]["x"], nodes[nid]["y"]); best = None
    for e in edges:
        if e is own[0] or len(e["geom"]) < 2: continue
        gg = list(e["geom"])
        if math.dist(gg[0], (nodes[e["a"]]["x"], nodes[e["a"]]["y"])) > math.dist(gg[-1], (nodes[e["a"]]["x"], nodes[e["a"]]["y"])): gg = gg[::-1]
        L = _LSg(gg); d_ = L.distance(p)
        if d_ < CFG["snap_end_m"] and (best is None or d_ < best[0]): best = (d_, e, L)
    if not best: continue
    d_, e, L = best; t = L.project(p)
    if t < 30 or t > L.length - 30: continue
    jid = max(nodes) + 1; q = L.interpolate(t)
    nodes[jid] = dict(id=jid, name="Abzweig", kind="junction", x=q.x, y=q.y, inset=None)
    g1 = list(_sub(L, 0, t).coords); g2 = list(_sub(L, t, L.length).coords)
    edges.remove(e)
    edges.append(dict(e, b=jid, geom=g1, length=t)); edges.append(dict(e, a=jid, geom=g2, length=L.length - t))
    o = own[0]
    if o["a"] == nid: o["a"] = jid; o["geom"] = [(q.x, q.y)] + list(o["geom"])
    else: o["b"] = jid; o["geom"] = list(o["geom"]) + [(q.x, q.y)]
    o["length"] += d_; nodes.pop(nid)
    print(f"  loses Ende #{nid} an Strecke {e['refs']} angeschlossen (Abzweig #{jid}, {d_:.0f} m)")
for nid in [n for n in nodes if nodes[n]["kind"] == "end"]:
    edges = [e for e in edges if nid not in (e["a"], e["b"]) or e["length"] > CFG["drop_end_m"]]
    if not any(nid in (e["a"], e["b"]) for e in edges): nodes.pop(nid)
for j in [n for n in nodes if nodes[n]["kind"] == "junction"]:
    st = [s for s in nodes if nodes[s]["inset"] and dist(j, s) < L0.get("merge_radius", {}).get(nodes[s]["name"], CFG["merge_station_m"])]
    if st: relabel(j, min(st, key=lambda s: dist(j, s)))
drop_loops()
changed = True
while changed:
    changed = False
    J = [n for n in nodes if nodes[n]["kind"] == "junction"]
    for a in J:
        for b in J:
            if a != b and a in nodes and b in nodes and dist(a, b) < CFG["merge_junction_m"]:
                relabel(b, a); drop_loops(); changed = True
changed = True
while changed:
    changed = False
    for j in list(nodes):
        if nodes[j]["kind"] != "junction": continue
        inc = [e for e in edges if j in (e["a"], e["b"])]
        if len(inc) == 2:
            e1, e2 = inc
            o1 = e1["b"] if e1["a"] == j else e1["a"]; o2 = e2["b"] if e2["a"] == j else e2["a"]
            pj = (nodes[j]["x"], nodes[j]["y"])
            g1 = list(e1["geom"]); g2 = list(e2["geom"])
            if math.dist(g1[0], pj) < math.dist(g1[-1], pj): g1 = g1[::-1]      # g1 endet am Abzweig
            if math.dist(g2[-1], pj) < math.dist(g2[0], pj): g2 = g2[::-1]      # g2 beginnt am Abzweig
            edges.remove(e1); edges.remove(e2)
            edges.append(dict(a=o1, b=o2, tracks=e1["tracks"] if e1["length"] >= e2["length"] else e2["tracks"],
                              length=e1["length"] + e2["length"], refs=sorted(set(e1["refs"]) | set(e2["refs"])), geom=g1 + g2,
                              _eigen=e1.get("_eigen") or e2.get("_eigen")))
            nodes.pop(j); changed = True; break
drop_loops()
ids = sorted(nodes); idx = {n: k for k, n in enumerate(ids)}
inc = collections.defaultdict(list)
for e in edges: inc[e["a"]].append(e); inc[e["b"]].append(e)
print("Knoten:", collections.Counter("spurplan" if nodes[n]["inset"] else nodes[n]["kind"] for n in ids), "Kanten:", len(edges))

# ------------------------------------------------------------------ 2. Anschlüsse zuordnen
def adiff(a, b): return abs((a - b + 180) % 360 - 180)
def geo_bearing(e, at, reach=500):
    g = e["geom"] if e["a"] == at else e["geom"][::-1]
    if math.dist(g[0], (nodes[at]["x"], nodes[at]["y"])) > math.dist(g[-1], (nodes[at]["x"], nodes[at]["y"])): g = g[::-1]
    p0 = np.array(g[0]); L = 0; q = p0
    for p in g[1:]:
        L += math.dist(q, p); q = np.array(p)
        if L > reach: break
    return math.degrees(math.atan2(q[1] - p0[1], q[0] - p0[0])) % 360
S = CFG["S"]
_GA = {}
def _gleise_aussen(P, p):
    """REGELN 2.15 «Strecke ist Fixpunkt», HT-R (25.11.2026, Giesshübel 713 / Hinweis 20cc «die Strecke müsste noch etwas länger
    geradeausgehen, damit die Strecke nach Binz nicht durch die Abstellanlage geht»): liegen Gleise des Bahnhofs (bare) weiter
    aussen als das Ende eines Streckengleises, läuft die Strecke bis zum Planrand geradeaus weiter, erst dann folgt der Knick."""
    k_ = (P.get("_inset"), round(float(p["x"]), 1), round(float(p["y"]), 1))
    if k_ not in _GA:
        try: bd_ = open(P["_inset"] + "_bare.svg").read()
        except Exception: bd_ = ""
        xs_ = [float(v_) for d_ in re.findall(r'<path d="([^"]+)"', bd_) for v_ in re.findall(r'[MLQ ](-?[\d.]+),-?[\d.]+', d_)]
        xs_ += [float(v_) for d_ in re.findall(r'<path d="([^"]+)"', bd_) for v_ in re.findall(r'H(-?[\d.]+)', d_)]
        _GA[k_] = any((v_ < p["x"] - 15) if p["dx"] < 0 else (v_ > p["x"] + 15) for v_ in xs_)
    return _GA[k_]
def port_xy(P, p, cx, cy):
    x = p["x"]
    if p["kind"] == "edge" and not ("auto" in L0 and L0.get("port_am_gleisende", True)):     # automatische Lage: Port am Gleisende (Knick direkt am Bahnhof, 18.10.)
        x = max(P["x_hi"], x) if p["dx"] > 0 else min(P["x_lo"], x)
    elif p["kind"] == "edge" and L0.get("abgang_planrand", CFG.get("abgang_planrand", True)) and _gleise_aussen(P, p):
        x = max(P["x_hi"], x) if p["dx"] > 0 else min(P["x_lo"], x)
    return np.array([(x - cx) * S, (p["y"] - cy) * S]), np.array([(p["x"] - cx) * S, (p["y"] - cy) * S])
def port_vec(p):
    if "vx" in p: return np.array([float(p["vx"]), float(p["vy"])])                 # U-Abgang: Austritt in Fortsetzungsrichtung (7.11.)
    if p["kind"] == "side": return np.array([p["dx"] * 0.5, -p["dy"] * 0.866 * -1])   # SVG-y nach unten: dy=+1 -> unten
    return np.array([float(p["dx"]), 0.0])
FREI = {}          # HT-R (25.11.2026): Abgänge ohne Strecke in der Region -> Pfeil wie im Bahnhofplan
anchor = {}        # (id(e), node) -> dict(off=np.array (px, rel. Kastenmitte, SVG-Koordinaten), v=Austritt, ports=[...])
for i in [i for i in ids if nodes[i]["inset"]]:
    P = PORTS[i]["ports"]; cx = (PORTS[i]["x_lo"] + PORTS[i]["x_hi"]) / 2; cy = (PORTS[i]["y_lo"] + PORTS[i]["y_hi"]) / 2
    es = [(e, geo_bearing(e, i)) for e in inc[i]]
    taken = set()
    # Liniennummer des Abgangs, die an diesem Betriebspunkt keine Kante hat, ist eine OSM-Unschärfe (Sasslatsch: Ast 914 in
    # OSM teils als 910) und zählt wie «ohne Nummer» (29.10.2026)
    _refs_hier = {r_ for e_ in inc[i] for r_ in e_["refs"]}
    # Verkettung (30.10.2026, verkettung.py): ein Abgang, dessen Gleis im Nachbarplan X ankommt, gehört zur Strecke nach X
    _ende = lambda e: nodes[e["b"] if e["a"] == i else e["a"]].get("inset")
    def _strafe(p, e):
        z_ = p.get("ziel")
        if z_ and _ende(e): return -40 if z_ == _ende(e) else 80
        # Topologie mit OSM-Ways je Strecke (RG1, Solothurn: das Gleis Richtung Wanzwil hat in OSM keine Liniennummer und lief
        # sonst in die 410 nach Luterbach): der Way des Abgangs entscheidet, nicht die geratene Nummer
        if p.get("way") and any(p["way"] in f_.get("ways", ()) for f_ in inc[i]): return 0 if p["way"] in e.get("ways", ()) else 80
        return 0 if p["ref"] in e["refs"] else (12 if p["ref"] is None or p["ref"] not in _refs_hier else 45)
    for e, br in sorted(es, key=lambda t: min([adiff(t[1], p["bearing"]) for p in P] or [999])):
        cand = sorted((adiff(br, p["bearing"]) + _strafe(p, e), k) for k, p in enumerate(P) if k not in taken)
        cand = [c for c in cand if c[0] < 70]
        if cand:
            k0 = cand[0][1]; v0 = port_vec(P[k0])
            grp = [k for sc, k in cand if sc < cand[0][0] + 30 and np.allclose(port_vec(P[k]), v0)]
            g_ref = [k for k in grp if P[k]["ref"] in e["refs"]]; g_oth = [k for k in grp if k not in g_ref]
            nt = max(1, min(6, e["tracks"]))
            _dn = lambda k: min([abs(P[k]["y"] - P[j]["y"]) for j in g_ref] or [0])
            grp = g_ref[:6] if len(g_ref) >= nt else g_ref + [k for k in sorted(g_oth, key=_dn) if _dn(k) <= 30 or not g_ref][:nt - len(g_ref)]
            # Verbindung nach Strang (3.11.2026, oberste Regel Topologie; Selfranga: oberes Streckengleis ohne Liniennummer,
            # 61 px neben dem Hauptgleis, blieb frei und die Strecke fächerte zwei Phantomgleise auf): alle freien Anschlüsse
            # derselben Austrittsrichtung, deren Gleis im Plan am anderen Ende der Strecke ankommt, gehören ins Bündel.
            if _ende(e):
                g_z = [k for k in range(len(P)) if k not in taken and P[k].get("ziel") == _ende(e) and np.allclose(port_vec(P[k]), v0)]
                if g_z and set(grp) <= set(g_z) | set(k for k in grp if not P[k].get("ziel")) and len(g_z) > len(grp):
                    grp = g_z[:6]
            grp = sorted(grp, key=lambda k: P[k]["y"])
            # REGELN 4.16 (R5c, 2.12.2026, Daniel: «die Linien sind ab der Verzweigung in Rothrist separat»): erreicht das Bündel aus
            # einer Austrittsrichtung die Gleiszahl der Strecke nicht und fehlt eine Linie der Strecke, gehören seitliche Abgänge
            # dieser Linie (andere Austrittsrichtung, aber nach vorn) mit ins Bündel. Sie laufen als eigene Gleise vom Abgang schräg
            # auf eine eigene Spur neben dem Bündel («Zulauf»); vorher blieben sie freie Pfeile und die Strecke fächerte am Abzweig auf.
            zu_ = []
            if L0.get("zulauf_seitlich", CFG.get("zulauf_seitlich", True)) and grp and len(grp) < nt:
                _rg = {P[k]["ref"] for k in grp}
                # nur Linien, die am anderen Ende der Strecke weitergehen (Rothrist West: 400 ab Abzweig #31 zum Abgang 400); eine
                # Linie, die dort endet, verlässt die Region am Bahnhof und behält ihren Pfeil (4.13, Giesshübel 717 nach Wiedikon)
                _o = e["b"] if e["a"] == i else e["a"]
                _fehlt = [r_ for r_ in e["refs"] if r_ not in _rg and any(r_ in f_["refs"] for f_ in inc[_o] if f_ is not e)]
                _zk = [k for sc, k in cand if k not in grp and P[k]["ref"] in _fehlt and P[k]["kind"] == "side" and not P[k].get("u")
                       and not np.allclose(port_vec(P[k]), v0) and float(port_vec(P[k]) @ v0) > 0]
                if _zk and all(np.allclose(port_vec(P[k]), port_vec(P[_zk[0]])) for k in _zk):
                    zu_ = _zk[:nt - len(grp)]
            for k in grp + zu_: taken.add(k)
            pp = [port_xy(PORTS[i], P[k], cx, cy) for k in grp]
            if len(pp) > 1:            # Abgänge eines Bündels auf eine gemeinsame Front (quer zur Austrittsrichtung) verlängern
                vn = v0 / np.linalg.norm(v0); fr = max(float(a @ vn) for a, b in pp)
                pp = [(a + vn * (fr - float(a @ vn)), b) for a, b in pp]
            pts = [a for a, b in pp]
            _zu = []
            if zu_:
                vn = v0 / np.linalg.norm(v0); nr_ = np.array([-vn[1], vn[0]]); fr = max(float(a @ vn) for a in pts)
                vs_ = port_vec(P[zu_[0]]); vs_ = vs_ / np.linalg.norm(vs_)
                sg_ = 1.0 if float(vs_ @ nr_) > 0 else -1.0             # Seite, zu der die seitlichen Abgänge laufen
                c_ = [float(a @ nr_) for a in pts]; c0_ = max(c_) if sg_ > 0 else min(c_)
                # der Abgang, der weiter vorn liegt, nimmt die nächste Spur (keine Kreuzung der Zuläufe)
                for j_, k in enumerate(sorted(zu_, key=lambda k: -float(port_xy(PORTS[i], P[k], cx, cy)[1] @ vn))):
                    sp_ = port_xy(PORTS[i], P[k], cx, cy)[1]
                    vp_ = vn * fr + nr_ * (c0_ + sg_ * (j_ + 1) * TG)
                    pts.append(vp_); pp.append((vp_, vp_))       # keine Verlängerungslinie: den Zulauf zeichnet route_geom
                    grp = grp + [k]; _zu.append(dict(pt=vp_, sp=sp_, vs=vs_))
                print(f"  {nodes[i]['name']}: seitliche Abgänge {[P[k]['ref'] for k in zu_]} laufen ins Bündel ({len(pts)} Gleise)")
            anchor[(id(e), i)] = dict(off=np.mean(pts, axis=0), v=v0, pts=pts, pax=all(P[k]["pax"] for k in grp), ext=pp, refs=[P[k]["ref"] for k in grp], side=all(P[k]["kind"] == "side" for k in grp),
                                      strang=[P[k].get("strang") for k in grp], port_plan=[(float(P[k]["x"]), float(P[k]["y"])) for k in grp], port_way=[P[k].get("way") for k in grp], gueter=[bool(P[k].get("gueter")) for k in grp], zu=_zu,
                                      vk=[port_vec(P[k]) for k in grp])          # eigene Austrittsrichtung je Gleis (ungedreht)
        elif [k for k in range(len(P)) if k not in taken and P[k]["ref"] in e["refs"]]:
            # Fallback: freier Anschluss derselben Linie
            k0 = [k for k in range(len(P)) if k not in taken and P[k]["ref"] in e["refs"]][0]; v0 = port_vec(P[k0])
            grp = [k for k in range(len(P)) if k not in taken and P[k]["ref"] == P[k0]["ref"] and np.allclose(port_vec(P[k]), v0)][:4]
            for k in grp: taken.add(k)
            pp = [port_xy(PORTS[i], P[k], cx, cy) for k in grp]
            if len(pp) > 1:            # Abgänge eines Bündels auf eine gemeinsame Front (quer zur Austrittsrichtung) verlängern
                vn = v0 / np.linalg.norm(v0); fr = max(float(a @ vn) for a, b in pp)
                pp = [(a + vn * (fr - float(a @ vn)), b) for a, b in pp]
            pts = [a for a, b in pp]
            anchor[(id(e), i)] = dict(off=np.mean(pts, axis=0), v=v0, pts=pts, pax=all(P[k]["pax"] for k in grp), ext=pp, refs=[P[k]["ref"] for k in grp], side=all(P[k]["kind"] == "side" for k in grp),
                                      strang=[P[k].get("strang") for k in grp], port_plan=[(float(P[k]["x"]), float(P[k]["y"])) for k in grp], port_way=[P[k].get("way") for k in grp], gueter=[bool(P[k].get("gueter")) for k in grp])
        else:     # kein passender Anschluss: Kastenende in Streckenrichtung
            right = math.cos(math.radians(br)) >= 0
            off = np.array([((PORTS[i]["x_hi"] - cx) if right else (PORTS[i]["x_lo"] - cx)) * S, 0.0])
            anchor[(id(e), i)] = dict(off=off, v=np.array([1.0 if right else -1.0, 0.0]), pts=[off], pax=True)
            print(f"  {nodes[i]['name']}: Strecke Richtung {br:.0f}° ohne Anschluss")
    # Strecke mit mehreren Linien (z. B. 540 + 531 Olten Ost): freie Anschlüsse derselben Linien gehören ins selbe Bündel
    for e in inc[i]:
        a_ = anchor.get((id(e), i))
        _nm = {nodes[e["a"]]["name"], nodes[e["b"]]["name"]}
        if not any(set(x.split("|")) == _nm for x in L0.get("buendel_zusatz", [])): continue     # nur von Hand freigegeben
        if not a_ or len(a_["pts"]) >= 6 or len(set(e["refs"])) < 2: continue
        add = [k for k in range(len(P)) if k not in taken and P[k]["ref"] in e["refs"]][:6 - len(a_["pts"])]
        for k in add:
            taken.add(k); a_["pts"].append(port_xy(PORTS[i], P[k], cx, cy)[0]); a_["refs"].append(P[k]["ref"]); a_["ext"].append(port_xy(PORTS[i], P[k], cx, cy)); a_.get("vk", []).append(port_vec(P[k]))
        if add: a_["off"] = np.mean(a_["pts"], axis=0)
    free = [k for k in range(len(P)) if k not in taken]; FREI[i] = free
    if free: print(f"  {nodes[i]['name']}: freie Anschlüsse {[(P[k]['ref'], round(P[k]['bearing'])) for k in free]}")

# REGELN 4.1 (RG1, 25.12.2026, Biel – Biel Mett: das Gütergleis 265 unterquert die 410 und liegt in Biel unten, in Mett oben):
# Strecken mit drei und mehr Gleisen ohne Strang-Nummern (Regionen aus der Werkstatt) – welche Anschlüsse zusammengehören,
# sagt der Weg im OSM-Gleisnetz. Eindeutig heisst: jedes Gleis hat seinen Partner, und jede andere Paarung ist mindestens
# 300 m «teurer» (Spurwechsel zählen 400 m).
def _niveau(t_):
    """Ebene eines Gleises in OSM: Brücke +1, Tunnel -1, dazu layer"""
    return (1 if t_.get("bridge") not in (None, "no") else 0) - (1 if t_.get("tunnel") not in (None, "no") else 0) + float(t_.get("layer", 0) or 0)
def _strang_aus_osm():
    faelle = []
    for e in edges:
        a_, b_ = anchor.get((id(e), e["a"])), anchor.get((id(e), e["b"]))
        if not a_ or not b_ or not nodes[e["a"]]["inset"] or not nodes[e["b"]]["inset"]: continue
        if len({len(d_.get(x, [])) for d_ in (a_, b_) for x in ("pts", "port_way")}) > 1 or len(a_["pts"]) < 3: continue
        if any(x is not None for d_ in (a_, b_) for x in d_.get("strang", [])) or None in a_.get("port_way", [None]) + b_.get("port_way", [None]): continue
        faelle.append((e, a_, b_))
    f_ = L0.get("osm", "region.json")
    if not faelle or not os.path.exists(f_): return
    W_ = {w["id"]: w for w in json.load(open(f_))["elements"] if w["type"] == "way" and w.get("nodes") and w.get("geometry") and len(w["nodes"]) == len(w["geometry"])}
    xy_ = {}; nb_ = collections.defaultdict(list)
    for w in W_.values():
        z_ = 400.0 if w.get("tags", {}).get("service") == "crossover" else 0.0
        for n_, g_ in zip(w["nodes"], w["geometry"]): xy_[n_] = np.array([g_["lon"] * 75000.0, g_["lat"] * 110540.0])
        for i_, (u_, v_) in enumerate(zip(w["nodes"], w["nodes"][1:])):
            c_ = float(np.linalg.norm(xy_[u_] - xy_[v_])) + z_ / (len(w["nodes"]) - 1)
            nb_[u_].append((v_, c_)); nb_[v_].append((u_, c_))
    WEG_ = {}; kante_ = {}; tun_ = set()
    for w in W_.values():
        for u_, v_ in zip(w["nodes"], w["nodes"][1:]): 
            kante_[(u_, v_)] = kante_[(v_, u_)] = _niveau(w.get("tags", {}))
            if w.get("tags", {}).get("tunnel") not in (None, "no"): tun_ |= {(u_, v_), (v_, u_)}
    def unten(k1, k2):
        """liegt der Weg k1 an der Stelle, wo er k2 kreuzt, in OSM tiefer? 2 = im Tunnel"""
        for u_, v_ in k1:
            for x_, y_ in k2:
                if {u_, v_} & {x_, y_} or kante_.get((u_, v_), 0) >= kante_.get((x_, y_), 0): continue
                if _LSg([xy_[u_], xy_[v_]]).crosses(_LSg([xy_[x_], xy_[y_]])): return 2 if (u_, v_) in tun_ else 1
        return 0
    def weg(w0, w1):
        """kürzester fahrbarer Weg (ohne Spitzkehre) zwischen zwei Ways"""
        if w0 not in W_ or w1 not in W_: return None
        if w0 == w1: return 0.0
        ziel = set(W_[w1]["nodes"]); q_ = []; fertig = set(); her_ = {}
        for l_ in (W_[w0]["nodes"], W_[w0]["nodes"][::-1]): heapq.heappush(q_, (0.0, l_[-1], l_[-2]))
        while q_:
            c_, n_, v_ = heapq.heappop(q_)
            if n_ in ziel:
                k_ = [n_, v_]
                while (k_[-2], k_[-1]) in her_ and len(k_) < 5000: k_.append(her_[(k_[-2], k_[-1])])
                WEG_[(w0, w1)] = k_
                return c_
            if (n_, v_) in fertig or c_ > 8000: continue
            fertig.add((n_, v_)); d0_ = xy_[n_] - xy_[v_]
            for m_, l_ in nb_[n_]:
                d1_ = xy_[m_] - xy_[n_]
                if m_ != v_ and float(d0_ @ d1_) > 0.5 * float(np.linalg.norm(d0_) * np.linalg.norm(d1_)):
                    heapq.heappush(q_, (c_ + l_, m_, n_)); her_.setdefault((m_, n_), v_)
        return None
    for e, a_, b_ in faelle:
        k_ = len(a_["pts"]); M_ = [[weg(x, y) for y in b_["port_way"]] for x in a_["port_way"]]
        P_ = sorted((sum(9999.0 if M_[i_][j_] is None else M_[i_][j_] for i_, j_ in enumerate(p_)), p_) for p_ in itertools.permutations(range(k_)))
        if P_[0][0] >= 9999 or P_[1][0] - P_[0][0] < 300: continue
        # liegen die Gleise in den beiden Plänen in anderer Reihenfolge, braucht die Strecke Platz für die Querung (lage_auto need)
        qa_, qb_ = ([float(p_[1]) for p_ in d_["pts"]] for d_ in (a_, b_)); v_ = [qb_[P_[0][1][i_]] - qa_[i_] for i_ in range(k_)]
        if list(P_[0][1]) not in (list(range(k_)), list(range(k_))[::-1]):
            e["quer_platz"] = (max(v_) - min(v_)) / TAN60 + 4 * CFG["R"]
            # die grösste Gruppe, die ihre Reihenfolge behält, läuft gerade durch (Bezug der Lage); nur der Rest wechselt die Seite
            for z_ in range(k_ - 1, 0, -1):
                g_ = [c_ for c_ in itertools.combinations(range(k_), z_) if len({round(v_[i_], 1) for i_ in c_}) == 1]
                if g_:
                    for d_, m_ in ((a_, g_[0]), (b_, [P_[0][1][i_] for i_ in g_[0]])): d_["off"] = np.mean([d_["pts"][i_] for i_ in m_], axis=0)
                    break
        w_ = []                     # Kanten je Gleis: Way am einen Anschluss, Weg dazwischen, Way am anderen
        for i_, j_ in enumerate(P_[0][1]):
            x, y = a_["port_way"][i_], b_["port_way"][j_]
            w_.append([z_ for l_ in (W_[x]["nodes"], WEG_.get((x, y), []), W_[y]["nodes"]) for z_ in zip(l_, l_[1:])])
        e["osm_knoten"] = [{n_ for k2_ in l_ for n_ in k2_} for l_ in w_]
        e["unten"] = [i_ for i_ in range(k_) if any(j_ != i_ and unten(w_[i_], w_[j_]) for j_ in range(k_))]
        e["unten_tunnel"] = any(unten(w_[i_], w_[j_]) == 2 for i_ in e["unten"] for j_ in range(k_) if j_ != i_)
        a_["strang"] = [f"osm{i_}" for i_ in range(k_)]; b_["strang"] = [f"osm{P_[0][1].index(j_)}" for j_ in range(k_)]
        print(f"  Gleise nach OSM gepaart: {nodes[e['a']]['name']} – {nodes[e['b']]['name']}, {k_} Gleise")
_strang_aus_osm()

# ------------------------------------------------------------------ Drehung: aus dem Achsen-Gerüst (lage_auto, REGELN 4.15), Lage «drehung» nur als feste Vorgabe.
# Lagedatei ohne «auto»: feste Punkte, nur noch für die künstlichen Fälle des Prüfstands (L1, 24.12.2026)
ROT = {}
OVR_LAGE = json.load(open(f"{NAME}_lage.json")) if os.path.exists(f"{NAME}_lage.json") else {}
AUTO = OVR_LAGE.get("auto") if "auto" in OVR_LAGE else None
_LINIEN = isinstance(AUTO, dict) and bool(AUTO.get("linien_region"))     # Linien-Region (region_lauf), 4.11. abends
if AUTO is not None and not AUTO: AUTO = {"_": 1}
def rotv(v, a):
    if a == -90: return np.array([v[1], -v[0]])
    if a == 90: return np.array([-v[1], v[0]])
    if a in (180, -180): return -np.array(v, float)
    if a:          # auch 60°-Lagen (Daniel 16.10.: Bahnhöfe dürfen im Regionalplan schräg liegen); Drehsinn wie SVG rotate()
        c_, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        return np.array([v[0] * c_ - v[1] * s_, v[0] * s_ + v[1] * c_])
    return np.array(v, float)
for i in [i for i in ids if nodes[i]["inset"]]:
    ROT[i] = 0
    ov = OVR_LAGE.get("drehung", {}).get(nodes[i]["name"]) if "OVR_LAGE" in globals() else None
    if ov is not None: ROT[i] = ov
for (eid, i), a_ in anchor.items():
    r_ = ROT.get(i, 0)
    if r_:
        a_["off"] = rotv(a_["off"], r_); a_["v"] = rotv(a_["v"], r_); a_["pts"] = [rotv(p, r_) for p in a_["pts"]]
        a_["ext"] = [(rotv(p, r_), rotv(q, r_)) for p, q in a_.get("ext", [])]
        a_["zu"] = [dict(z_, pt=rotv(z_["pt"], r_), sp=rotv(z_["sp"], r_), vs=rotv(z_["vs"], r_)) for z_ in a_.get("zu", [])]
print("senkrecht:", [nodes[i]["name"] for i in ROT if ROT[i]])

# REGELN 4.12: Stummel seitlicher Abgänge im Spurplan finden (Lage ab der Weiche, Abgangswinkel im Regionalplan)
def _teilpfade(body):
    subs = []                                   # (Pfad-Text, Teilpfad-Text, Punkte)
    for m_ in re.finditer(r'<path d="([^"]+)"[^>]*/>', body):
        for sp_ in re.split(r'(?=M)', m_.group(1)):
            if not sp_.strip(): continue
            nums = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', sp_)]
            subs.append((m_.group(0), sp_, [np.array(nums[i:i + 2]) for i in range(0, len(nums) - 1, 2)]))
    return subs
def _stummel(body, pp_):
    """Stummel eines seitlichen Abgangs: Teilpfad, der am Anschlusspunkt endet und an einer Weiche auf einem geraden,
    waagrechten Gleis beginnt. Ergebnis dict(sw, m, e, a_alt, sub) in Planpixeln oder None."""
    from shapely.geometry import LineString as _LSa, Point as _PTa
    subs = _teilpfade(body); pp_ = np.asarray(pp_, float)
    stub = [t for t in subs if len(t[2]) >= 3 and np.linalg.norm(t[2][-1] - pp_) < 0.8]
    if len(stub) != 1: return None
    pts_ = stub[0][2]; sw = pts_[0]; m0 = pts_[1] - sw; ln0 = np.linalg.norm(m0)
    if ln0 < 1e-6 or abs(m0[1]) > 0.05 * ln0: return None          # Weiche ab geradem (waagrechtem) Gleis
    m_pl = m0 / ln0; e_pl = pts_[-1] - pts_[-2]; e_pl = e_pl / (np.linalg.norm(e_pl) or 1)
    if not any(t is not stub[0] and len(t[2]) >= 2 and _LSa(t[2]).distance(_PTa(sw)) < 0.8 for t in subs): return None
    return dict(sw=sw, m=m_pl, e=e_pl, a_alt=math.degrees(math.acos(max(-1, min(1, float(m_pl @ e_pl))))), sub=stub[0][1], subs=subs)
# ------------------------------------------------------------------ 3. Hauptknoten, Strecken, Lage
MAJOR = [n for n in ids if nodes[n]["inset"] or nodes[n]["kind"] in ("junction", "exit")]
routes, used = [], set()
for m in MAJOR:
    for e in inc[m]:
        if id(e) in used: continue
        chain, seq = [e], [m]; used.add(id(e))
        nxt = e["b"] if e["a"] == m else e["a"]
        while nxt not in MAJOR:
            seq.append(nxt)
            cand = [f for f in inc[nxt] if id(f) not in used]
            if not cand: break
            f = cand[0]; used.add(id(f)); chain.append(f); nxt = f["b"] if f["a"] == nxt else f["a"]
        seq.append(nxt)
        routes.append(dict(a=m, b=nxt, seq=seq, edges=chain, first=chain[0], last=chain[-1],
                           tracks=max(f["tracks"] for f in chain), length=sum(f["length"] for f in chain)))
_tot = [r for r in routes if r["b"] not in MAJOR]
if _tot: print("Stichstrecken ohne Endknoten weggelassen:", [nodes[r["a"]]["name"] + " -> " + nodes[r["b"]]["name"] for r in _tot])
routes = [r for r in routes if r["b"] in MAJOR]
LAGE_F = f"{NAME}_lage.json"
K0 = 0.16
if os.path.exists(LAGE_F):
    L_ = json.load(open(LAGE_F))
    pos = {n: np.array(L_.get(nodes[n]["name"] + ("" if nodes[n]["inset"] else f" #{n}"), [nodes[n]["x"] * K0, -nodes[n]["y"] * K0]), float) for n in MAJOR}   # neue Knoten: geografisch
else:
    pos = {n: np.array([nodes[n]["x"] * K0, -nodes[n]["y"] * K0]) for n in MAJOR}
    json.dump({nodes[n]["name"] + ("" if nodes[n]["inset"] else f" #{n}"): [round(float(pos[n][0])), round(float(pos[n][1]))] for n in MAJOR},
              open(LAGE_F, "w"), ensure_ascii=False, indent=1)
    print("Lagedatei angelegt:", LAGE_F)
def off(e, n): return anchor[(id(e), n)]["off"] if (id(e), n) in anchor else np.zeros(2)
def _fenster_xy(xy):
    """Planfenster aller Bahnhofpläne der Region (<bahnhof>_fenster.json: Achse + d_lim) als eine Fläche, None ohne Fenster"""
    from shapely.geometry import LineString as _L
    from shapely.ops import unary_union as _uu
    fen = []
    for n in MAJOR:
        q = (nodes[n].get("inset") or "").replace("_regional", "") + "_fenster.json"
        if nodes[n].get("inset") and os.path.exists(q):
            F = json.load(open(q))
            if len(F["achse"]) > 1: fen.append(_L([xy(a, b) for a, b in F["achse"]]).buffer(F["d_lim"], cap_style=2))
    return _uu(fen) if fen else None
ANLAGE_PX = 45.0          # kleinster Abstand zweier Anlagen (Spurwechsel, Anschluss) der freien Strecke, REGELN 4.7
def _neben_platz():
    """REGELN 4.7 (25.12.2026, Reste RG1, Hägendorf – Egerkingen): Platz für Spurwechsel und Anschlüsse der freien Strecke. Zählt je
    Strecke die Anlagen aus Nebengleisen, deren Weichen an ihren Gleisen und ausserhalb der Planfenster liegen; je Anlage 46 px,
    sonst lägen sie übereinander oder fielen weg. Die Lage (lage_auto need/place) nimmt das als kleinsten Abstand."""
    from shapely.geometry import LineString as _L, MultiLineString as _ML, Point as _P0
    f_ = L0.get("osm", "region.json")
    if not os.path.exists(f_): return
    el = json.load(open(f_))["elements"]; W = {w["id"]: w for w in el if w["type"] == "way" and w.get("tags", {}).get("railway") in ("rail", "narrow_gauge") and len(w.get("nodes", [])) > 1}
    alle = [g for e in el if e["type"] == "way" for g in e["geometry"]]
    la0, lo0 = ((min(g[k] for g in alle) + max(g[k] for g in alle)) / 2 for k in ("lat", "lon"))
    kx = 111320 * math.cos(math.radians(la0)); ov = L0.get("osm_versatz", [0, 0])
    xy = lambda la, lo: ((lo - lo0) * kx - ov[0], (la - la0) * 110540 - ov[1])
    P = {n: xy(g["lat"], g["lon"]) for w in W.values() for n, g in zip(w["nodes"], w["geometry"])}
    fen = _fenster_xy(xy)
    if fen is None: return
    weiche = {e["id"] for e in el if e["type"] == "node" and e.get("tags", {}).get("railway") == "switch"}
    inc = collections.defaultdict(set)
    for w in W.values():
        for n in w["nodes"]: inc[n].add(w["id"])
    svc = {i for i, w in W.items() if w["tags"].get("service")}; gruppe = {}
    for i in sorted(svc):
        if i in gruppe: continue
        todo = [i]
        while todo:
            x = todo.pop()
            if x in gruppe: continue
            gruppe[x] = i; todo += [y for n in W[x]["nodes"] for y in inc[n] if y in svc and y not in gruppe]
    # Anlagen, die an einer Weiche ohne Fortsetzung enden, zeichnet die Strecke nicht («unsicher», _nebengleise): kein Platz nötig
    anw = {e["id"] for e in el if e["type"] == "node" and e.get("tags", {}).get("anschluss")}
    offen = {gruppe[i] for i in svc for n in (W[i]["nodes"][0], W[i]["nodes"][-1]) if n in weiche and n not in anw and len(inc[n]) == 1}
    for r in routes:
        if "exit" in (nodes[r["a"]]["kind"], nodes[r["b"]]["kind"]): continue
        G_ = _ML([[tuple(p) for p in e["geom"]] for e in r["edges"] if len(e.get("geom") or []) > 1])
        rf = {f for e in r["edges"] for f in e["refs"] if f}
        haupt = {i for i, w in W.items() if i not in svc and not (rf and w["tags"].get("ref") and not rf & set(re.split(r"[;,/ ]+", w["tags"]["ref"])))
                 and G_.distance(_L([P[n] for n in w["nodes"]])) < 15}
        frei = {n for i in haupt for n in W[i]["nodes"] if n in weiche and G_.distance(_P0(P[n])) < 40 and not fen.contains(_P0(P[n]))}
        k_ = len({gruppe[y] for n in frei for y in inc[n] if y in svc} - offen)
        if k_ > 1: r["edges"][0]["neben_platz"] = (ANLAGE_PX + 1) * (k_ + 1)
        if k_ > 1: print("  Platz für Anlagen der freien Strecke:", nodes[r["a"]]["name"], nodes[r["b"]]["name"], k_)
if AUTO:
    import lage_auto
    _neben_platz()
    _fix = {i: ROT[i] for i in ROT if nodes[i]["name"] in OVR_LAGE.get("drehung", {})}
    for (eid, i), a_ in anchor.items():          # Anker zurück in Kastenlage (ungedreht), lage_auto dreht selbst
        r_ = _fix.get(i, 0)
        if r_:
            a_["off"] = rotv(a_["off"], -r_); a_["v"] = rotv(a_["v"], -r_); a_["pts"] = [rotv(p, -r_) for p in a_["pts"]]
            a_["ext"] = [(rotv(p, -r_), rotv(q, -r_)) for p, q in a_.get("ext", [])]
            a_["zu"] = [dict(z_, pt=rotv(z_["pt"], -r_), sp=rotv(z_["sp"], -r_), vs=rotv(z_["vs"], -r_)) for z_ in a_.get("zu", [])]
    for (eid_, i_), a_ in anchor.items():       # Portrichtung von Hand (Lage port_richtung {"Bahnhof|Linie": Grad im Bahnhof}), Murten 255 (18.10.)
        for k_, wk_ in L0.get("port_richtung", {}).items():
            nm_, rf_ = k_.split("|")
            if nodes[i_]["name"] == nm_ and rf_ in a_.get("refs", []):
                a_["v"] = np.array([math.cos(math.radians(wk_)), -math.sin(math.radians(wk_))])
    # REGELN 4.12: seitlicher Abgang mit einem Gleis und einfachem Stummel – die Lage rechnet ab der Weiche
    if L0.get("abgang_winkel", True):
        for (eid_, i_), a_ in anchor.items():
            if not a_.get("side") or len(a_.get("pts", [])) != 1 or not a_.get("port_plan") or not nodes[i_].get("inset"): continue
            try: _bd = open(nodes[i_]["inset"] + "_bare.svg").read()
            except Exception: continue
            _st = _stummel(_bd, a_["port_plan"][0])
            if _st is None: continue
            _c = np.array([(PORTS[i_]["x_lo"] + PORTS[i_]["x_hi"]) / 2, (PORTS[i_]["y_lo"] + PORTS[i_]["y_hi"]) / 2])
            a_["weiche"] = dict(off=(_st["sw"] - _c) * S, a_alt=_st["a_alt"], m=_st["m"], e=_st["e"])
    if os.environ.get("REFDBG"): [print("REF", nodes[i_]["name"], a_.get("refs"), a_["v"], a_["off"], a_.get("ext")) for (e_, i_), a_ in anchor.items() if nodes[i_]["name"] == os.environ["REFDBG"]]
    pos, rot_ = lage_auto.ketten(nodes, MAJOR, routes, anchor, PORTS, S, AUTO, _fix, L0)
    for i in ROT: ROT[i] = rot_.get(i, 0)
    for (eid, i), a_ in anchor.items():
        r_ = ROT.get(i, 0)
        if r_:
            a_["off"] = rotv(a_["off"], r_); a_["v"] = rotv(a_["v"], r_); a_["pts"] = [rotv(p, r_) for p in a_["pts"]]
            a_["ext"] = [(rotv(p, r_), rotv(q, r_)) for p, q in a_.get("ext", [])]
            a_["zu"] = [dict(z_, pt=rotv(z_["pt"], r_), sp=rotv(z_["sp"], r_), vs=rotv(z_["vs"], r_)) for z_ in a_.get("zu", [])]
    _L = json.load(open(LAGE_F)) if os.path.exists(LAGE_F) else {}
    for n in MAJOR: _L[nodes[n]["name"] + ("" if nodes[n]["inset"] else f" #{n}")] = [round(float(pos[n][0])), round(float(pos[n][1]))]
    _L["drehung_auto"] = {nodes[i]["name"]: round(ROT[i], 1) for i in ROT if ROT[i]}
    _L["achsen_auto"] = lage_auto.LETZTE_ACHSEN          # REGELN 4.15 (L1): Achsen-Gerüst, Stellschrauben der Lagesuche
    json.dump(_L, open(LAGE_F, "w"), ensure_ascii=False, indent=1)
# Regel F11 (früher S1; 27.10.2026, Hinweis c8i4 Region Olten: «solche S-Kurven vermeiden, da passiert ja nichts»): liegen die
# Anschlüsse zweier Bahnhöfe auf einer geraden Strecke fast auf einer Linie (Versatz unter einer halben Gleisachse),
# wird ein Bahnhof quer verschoben, damit die Gleise ohne Versatz durchlaufen. Verschoben wird der Bahnhof mit weniger
# Strecken (bei Gleichstand der zweite). Seit 25.12. (RG1, Tüscherz – Biel – Lengnau) bis zu zwei Ebenen; angenommen wird
# nur, was die Zahl der Strecken mit Versatz senkt
_S1 = {}; _S1_EXIT = set()
def _s1_q(r_):
    """Querversatz einer geraden Strecke zwischen zwei Kästen (None, wenn nicht gerade gegenüber)"""
    a_, b_ = r_["a"], r_["b"]
    if not (nodes[a_]["inset"] and nodes[b_]["inset"]) or a_ not in pos or b_ not in pos: return None
    aa_ = anchor.get((id(r_["first"]), a_)); ab_ = anchor.get((id(r_["last"]), b_))
    if not aa_ or not ab_: return None
    va_ = np.asarray(aa_["v"], float); vb_ = np.asarray(ab_["v"], float)
    if float(va_ @ vb_) > -0.995: return None
    d_ = pos[b_] + np.asarray(ab_["off"], float) - pos[a_] - np.asarray(aa_["off"], float)
    if float(d_ @ va_) <= 0: return None
    nrm_ = np.array([-va_[1], va_[0]]); return float(d_ @ nrm_), nrm_
def _s1_schlecht(n_):
    """Anzahl Strecken am Bahnhof n_ mit kleinem Versatz (S-Kurve)"""
    k_ = 0
    for r_ in routes:
        if n_ not in (r_["a"], r_["b"]): continue
        q_ = _s1_q(r_)
        if q_ and 0.3 < abs(q_[0]) <= 3 * TG: k_ += 1          # auch grössere Versätze: sonst gilt ein verdoppelter Versatz als behoben (RG1, Biel – Biel Mett)
    return k_
def _s1_seite(r_, dv_, kette_):
    """Die Kette endet an einem seitlichen Abgang (eine Strecke, ein Gleis): die Ecke hinter dem Stummel rückt mit und bleibt 10–80 px
    vor dem Stummelende auf der Geraden der Kette, es entsteht keine Stufe (26.12.2026, Preda Nord – Preda vor Bever; REGELN 4.5).
    Reicht der Platz nicht, rückt der Bahnhof mit dem Abgang höchstens 60 px entlang seiner eigenen geraden Strecke.
    Rückgabe: (Bahnhof, Verschiebung) oder None"""
    k_, o_ = (r_["a"], r_["b"]) if r_["a"] in kette_ else (r_["b"], r_["a"])
    ak_, ao_ = (anchor.get((id(r_["first" if n_ == r_["a"] else "last"]), n_)) for n_ in (k_, o_))
    if not ak_ or not ao_ or not ao_.get("side") or len(ao_["pts"]) != 1 or len(ak_["pts"]) != 1: return None
    vk_, vo_ = (np.asarray(a_["v"], float) / (np.linalg.norm(a_["v"]) or 1) for a_ in (ak_, ao_))
    den_ = _cr(vo_, vk_)
    if abs(den_) < 0.2: return None
    K_, O_ = pos[k_] + np.asarray(ak_["pts"][0], float) + dv_, pos[o_] + np.asarray(ao_["pts"][0], float)
    t_ = _cr(K_ - O_, vk_) / den_; h_ = np.zeros(2)
    if not 10 <= t_ <= 80:
        rest_ = [x_ for x_ in routes if x_ is not r_ and o_ in (x_["a"], x_["b"])]
        if len(rest_) != 2 or any(_s1_q(x_) is None for x_ in rest_): return None
        u_ = np.asarray(anchor[(id(rest_[0]["first" if rest_[0]["a"] == o_ else "last"]), o_)]["v"], float)
        c_ = _cr(u_, vk_) / den_
        if abs(c_) < 0.2: return None
        d_ = (t_ - (15 if t_ < 10 else 75)) / c_
        frei_ = min(float(np.linalg.norm(pos[x_["b"]] + np.asarray(anchor[(id(x_["last"]), x_["b"])]["off"], float) - pos[x_["a"]] - np.asarray(anchor[(id(x_["first"]), x_["a"])]["off"], float))) for x_ in rest_)
        if abs(d_) > 60 or frei_ < abs(d_) + 40: return None
        h_ = u_ * d_; O_ = O_ + h_; t_ = _cr(K_ - O_, vk_) / den_
    if float((O_ + vo_ * t_ - K_) @ vk_) < 30: return None
    return o_, h_
for _ in range(3):
    for _r in routes:
        _qq = _s1_q(_r)
        if not _qq or not (0.3 < abs(_qq[0]) <= 2 * TG + 0.05): continue
        _q, _nrm = _qq; _a, _b = _r["a"], _r["b"]
        # leicht gekippter Nachbar (Paccot – Jaman 3°): der Versatz gehört zur Schräge, nur der kleine wird ausgerichtet
        if abs(_q) > 0.5 * TG + 0.05 and float(np.asarray(anchor[(id(_r["first"]), _a)]["v"], float) @ np.asarray(anchor[(id(_r["last"]), _b)]["v"], float)) > -0.9998: continue
        # Verschiebung nur, wenn dabei am verschobenen Bahnhof keine neue S-Kurve entsteht (Hinweis l4t5 28.10.:
        # «nun sind die S-Kurven hier entstanden?» – Dulliken auf der Seite Richtung Olten)
        for _m, _sg in ((_b, -1), (_a, 1)):
            # mitverschieben: Bahnhöfe, die über gerade Strecken weiter in derselben Richtung folgen (Kette), damit der
            # Versatz nicht nur auf die andere Seite wandert; angenommen wird nur, wenn es insgesamt weniger S-Kurven gibt
            _kette, _pr, _cur = [_m], _r, _m
            for __ in range(8):
                _nx = [r_ for r_ in routes if _cur in (r_["a"], r_["b"]) and r_ is not _pr and _s1_q(r_)]
                if len(_nx) != 1: break
                _o = _nx[0]["b"] if _nx[0]["a"] == _cur else _nx[0]["a"]
                if _o in _kette or _o in (_a, _b) or sum(1 for r_ in routes if _o in (r_["a"], r_["b"]) and nodes[r_["a"]]["kind"] != "exit" and nodes[r_["b"]]["kind"] != "exit") > 2: break
                _kette.append(_o); _pr, _cur = _nx[0], _o
            _kette += [k_ for r_ in routes for k_, o_ in ((r_["a"], r_["b"]), (r_["b"], r_["a"])) if o_ in _kette and nodes[k_]["kind"] == "exit"]      # Abgänge gehen mit
            _ns = set(_kette) | {(r_["b"] if r_["a"] == k_ else r_["a"]) for k_ in _kette for r_ in routes if k_ in (r_["a"], r_["b"])}
            # mehr als eine halbe Gleisebene nur, wenn die Kette nirgends an einen Knick anschliesst (sonst bekommt der Knick eine Stufe: MOB La Tine – Montbovon)
            if abs(_q) > 0.5 * TG + 0.05 and any(_s1_q(r_) is None and "exit" not in (nodes[r_["a"]]["kind"], nodes[r_["b"]]["kind"]) and not _s1_seite(r_, _sg * _q * _nrm, _kette) for r_ in routes if (r_["a"] in _kette) != (r_["b"] in _kette)): continue
            _nach = [h_ for r_ in routes if (r_["a"] in _kette) != (r_["b"] in _kette) and _s1_q(r_) is None and (h_ := _s1_seite(r_, _sg * _q * _nrm, _kette))] if abs(_q) > 0.5 * TG + 0.05 else []
            _ns |= {h_[0] for h_ in _nach}
            _vor = sum(_s1_schlecht(k_) for k_ in _ns); _alt = {k_: pos[k_].copy() for k_ in _kette + [h_[0] for h_ in _nach]}
            for k_ in _kette: pos[k_] = pos[k_] + _sg * _q * _nrm
            for k_, h_ in _nach: pos[k_] = pos[k_] + h_
            if sum(_s1_schlecht(k_) for k_ in _ns) < _vor:
                for k_ in _kette: _S1[k_] = round(_S1.get(k_, 0) + _sg * _q, 1)
                break
            for k_ in _alt: pos[k_] = _alt[k_]
# F11c – Ecke hinter einem seitlichen Abgang (26.12.2026, Filisur 915, REGELN 4.5): trifft die Gerade des Nachbarbahnhofs den Abgang nicht
# 10–80 px hinter seinem Stummelende, rückt der Bahnhof mit dem Abgang höchstens eine Ebene entlang seiner eigenen geraden Strecke (Ring Vereina)
for _r in routes:
    for _k, _o in ((_r["a"], _r["b"]), (_r["b"], _r["a"])):
        _ak, _ao = (anchor.get((id(_r["first" if n_ == _r["a"] else "last"]), n_)) for n_ in (_k, _o))
        if _k not in pos or _o not in pos or not _ak or not _ao or not _ao.get("side") or _ak.get("side") or len(_ak["pts"]) != 1 or len(_ao["pts"]) != 1: continue
        _v = np.asarray(_ak["v"], float) / (np.linalg.norm(_ak["v"]) or 1); _d = pos[_o] + np.asarray(_ao["pts"][0], float) - pos[_k] - np.asarray(_ak["pts"][0], float)
        if math.degrees(math.atan2(abs(_cr(_v, _d)), float(_v @ _d))) > 8: continue          # der Nachbar zeigt nicht auf den Abgang
        _h = _s1_seite(_r, np.zeros(2), [_k])
        if _h and 0.3 < np.linalg.norm(_h[1]) <= TG: pos[_o] = pos[_o] + _h[1]; print(f"F11c {nodes[_o]['name']}: {np.linalg.norm(_h[1]):.0f} px längs, Ecke auf der Geraden von {nodes[_k]['name']}")
# F11b – Bündel docken an (R1b, 11.11.2026, Prüfstand «buendel_versatz»): liegen die Anschlüsse an beiden Enden einer
# geraden Strecke verschieden verteilt (Lücke zwischen zwei Doppelspuren nur in einem Bahnhof), schiebt sich ein
# Bahnhof quer so, dass das grösste Teilbündel gerade durchläuft und nur der Rest gemeinsam versetzt (statt alle Paare
# je um eine halbe Ebene). Höchstens eine Ebene, nur wenn am verschobenen Bahnhof insgesamt weniger Gleise versetzen.
def _b_lats(r_):
    a_, b_ = r_["a"], r_["b"]
    if _s1_q(r_) is None: return None
    aa_ = anchor[(id(r_["first"]), a_)]; ab_ = anchor[(id(r_["last"]), b_)]
    if len(aa_["pts"]) != len(ab_["pts"]) or len(aa_["pts"]) < 2: return None
    va_ = np.asarray(aa_["v"], float); nrm_ = np.array([-va_[1], va_[0]])
    if r_["edges"][0].get("quer_platz"):         # Paare nach OSM (4.1), nicht nach der Querlage
        return [float((pos[b_] + ab_["pts"][ab_["strang"].index(x)] - pos[a_] - p) @ nrm_) for x, p in zip(aa_["strang"], aa_["pts"])], nrm_
    qa = sorted(float((pos[a_] + p) @ nrm_) for p in aa_["pts"]); qb = sorted(float((pos[b_] + p) @ nrm_) for p in ab_["pts"])
    return [y - x for x, y in zip(qa, qb)], nrm_
def _b_schlecht(n_):
    k_ = 0
    for r_ in routes:
        if n_ in (r_["a"], r_["b"]):
            l_ = _b_lats(r_)
            if l_: k_ += sum(1 for x in l_[0] if abs(x) > 0.3)
    return k_
if L0.get("buendel_ausrichten", True):
    _B1 = {}
    for _r in routes:
        _l = _b_lats(_r)
        if not _l or max(abs(x) for x in _l[0]) < 0.3: continue
        _lats, _nrm = _l
        if max(_lats) - min(_lats) < 0.3: continue           # alle gleich: Sache von F11/ein_versatz
        _grp = collections.Counter(round(x / 0.5) * 0.5 for x in _lats)
        _d = max(_grp, key=lambda x: (_grp[x], -abs(x)))
        if abs(_d) < 0.3 or abs(_d) > 2 * TG + 0.5: continue
        # Knoten, an dem die Strecke schräg auf eine andere gerade Strecke trifft (25.12.2026, Langacher – Killwangen: beide Gleise
        # machten je einen halben Versatz): er rückt entlang der anderen Strecke, bis das Teilbündel gerade durchläuft; bis zwei Ebenen
        _fertig = False
        for _m, _sg in ((_r["b"], -1), (_r["a"], 1)):
            if _m in _S1 or _m in _B1: continue
            _q = [r_ for r_ in routes if r_ is not _r and _m in (r_["a"], r_["b"]) and _s1_q(r_)]
            if len(_q) != 1: continue
            _u = np.asarray(anchor[(id(_q[0]["first"] if _q[0]["a"] == _m else _q[0]["last"]), _m)]["v"], float); _qu = float(_u @ _nrm)
            if abs(_qu) < 0.5: continue                      # läuft fast in derselben Richtung: Sache der Querverschiebung unten
            _ns = {_m} | {(r_["b"] if r_["a"] == _m else r_["a"]) for r_ in routes if _m in (r_["a"], r_["b"])}
            _uebrige = lambda: sum(1 for r_ in routes if r_ is not _r and _m in (r_["a"], r_["b"]) and _s1_q(r_) and abs(_s1_q(r_)[0]) > 0.3)
            _vor, _vor1 = sum(_b_schlecht(k_) for k_ in _ns), _uebrige(); _alt = pos[_m].copy()
            pos[_m] = pos[_m] + _sg * _d / _qu * _u
            if sum(_b_schlecht(k_) for k_ in _ns) < _vor and _uebrige() <= _vor1: _B1[_m] = _S1[_m] = round(_sg * _d, 1); _fertig = True; break
            pos[_m] = _alt
        if _fertig or abs(_d) > TG + 0.5: continue
        for _m, _sg in ((_r["b"], -1), (_r["a"], 1)):
            if _m in _S1 or _m in _B1: continue
            _ns = {_m} | {(r_["b"] if r_["a"] == _m else r_["a"]) for r_ in routes if _m in (r_["a"], r_["b"])}
            _vor = sum(_b_schlecht(k_) for k_ in _ns); _alt = pos[_m].copy()
            pos[_m] = pos[_m] + _sg * _d * _nrm
            if sum(_b_schlecht(k_) for k_ in _ns) < _vor: _B1[_m] = _S1[_m] = round(_sg * _d, 1); break
            pos[_m] = _alt
    if _B1: print("F11b Bündel ausgerichtet:", {nodes[k]["name"]: v for k, v in _B1.items()})
_S1_EXIT.update(n_ for n_ in MAJOR if nodes[n_]["kind"] == "exit" and any(n_ in (r_["a"], r_["b"]) and (r_["a"] in _S1 or r_["b"] in _S1) for r_ in routes))
if _S1: print("F11 quer ausgerichtet:", {nodes[k]["name"]: v for k, v in _S1.items()})
# Abgänge mit kleinem Versatz zum Anschluss auf dessen Linie legen (Hinweis Region Olten 15.10.: "S Kurve" Safenwil–Suhr)
for _n in [n for n in MAJOR if nodes[n]["kind"] == "exit"]:
    for _r in [r for r in routes if _n in (r["a"], r["b"])]:
        _o = _r["b"] if _r["a"] == _n else _r["a"]
        _a = anchor.get((id(_r["first"] if _r["a"] == _o else _r["last"]), _o))
        if _o not in pos or not _a or not nodes[_o]["inset"]: continue
        _v = np.asarray(_a["v"], float); _pp = pos[_o] + np.asarray(_a["off"], float)
        for _ax in (0, 1):
            if abs(_v[_ax]) > 0.98 and 0.5 < abs(pos[_n][1 - _ax] - _pp[1 - _ax]) < 3 * TG and (pos[_n][_ax] - _pp[_ax]) * _v[_ax] > 0:
                pos[_n][1 - _ax] = _pp[1 - _ax]
        # auch schräge Anschlüsse (27.10., nach S1-Ausrichtung): Abgang quer auf die Anschlusslinie
        # seit 25.12.2026 (Otelfingen – Buchs-Dällikon 1.6°) auch ohne Ausrichtung, wenn der Abgang fast in Anschlussrichtung liegt (bis 3°)
        if max(abs(_v[0]), abs(_v[1])) <= 0.98:
            _vn = _v / (np.linalg.norm(_v) or 1); _nr = np.array([-_vn[1], _vn[0]]); _qq = float((pos[_n] - _pp) @ _nr); _lg = float((pos[_n] - _pp) @ _vn)
            if 0.3 < abs(_qq) < 25 and _lg > 0 and (_n in _S1_EXIT or abs(_qq) < math.tan(math.radians(3)) * _lg):
                if _n not in _S1_EXIT: print(f"  Abgang {nodes[_n]['name']} #{_n}: {-_qq:+.1f} px quer auf die Linie von {nodes[_o]['name']}")
                pos[_n] = pos[_n] - _qq * _nr
def boxes(Y=None):
    out = {}
    for n in MAJOR:
        if not nodes[n]["inset"]: continue
        P = PORTS[n]; w = (P["x_hi"] - P["x_lo"] + 40) * S; h = (P["y_hi"] - P["y_lo"] + 50) * S
        r_ = ROT.get(n, 0)
        if abs(r_) == 90: w, h = h, w
        elif r_ and abs(r_) != 180:
            c_, s_ = abs(math.cos(math.radians(r_))), abs(math.sin(math.radians(r_))); w, h = w * c_ + h * s_, w * s_ + h * c_
        c = pos[n]; out[n] = (c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2)
    return out
DIRS = [0, 60, 90, 120, 180, 240, 270, 300]
def uvec(dg): return np.array([math.cos(math.radians(dg)), -math.sin(math.radians(dg))])

# ------------------------------------------------------------------ 5. Zeichnen
out = []
NAME_FLACH = {}         # Namen der übrigen Bahnhöfe, siehe _namen_flach
BILD_LAGE = {}          # je eingesetztem Bahnhofplan (svg, body, cx, cy), für _gleise_lage
NAME_STEIL = {}         # Namen steil liegender Bahnhöfe, siehe _namen_steil
POLYS = []
_LIN_REC = []       # alle gezeichneten Linien ausserhalb der Spurpläne (6.11.2026, Hinweis gx6s: «Portal auch auf den Nebengleisen»)
_PORTAL_Q = []      # vorgemerkte Portale: (Mitte, Richtung, Normale, Gleisoffsets, Öffnungsseite, Gleise am OSM-Portal)
_PORTAL_K = {}      # (Strecke, Anteil) -> Anzahl Gleise, die am OSM-Portal den Tunnel verlassen (inkl. Nebengleise)
_ID_LIN = []       # ID1 (30.11.2026, REGELN Kopf «ID»): gezeichnete Linien der freien Strecke mit Strecke/OSM-Ways (osm_ids.py)
_ID_ZFS = [0]      # Stand von _ID_LIN beim letzten _zfs-Aufruf (Spurwechsel/Nebengleis: die Linie davor bekommt die Ways)
_CUR = [None]      # Strecke, die gerade gezeichnet wird (Farbe je Linie, Lage "linienfarbe")
def _spur_col(r):
    if r is None: return None
    _f = L0.get("linienfarbe", {}) if "L0" in globals() else {}
    refs = [f_.get("ref") for f_ in r.get("edges", [])] + [x for f_ in r.get("edges", []) for x in f_.get("refs", [])]
    return next((_f[x] for x in refs if x in _f), None)
PORTAL = "#8a8a8a"   # Tunnelportale grau und vor Grün (D. Eckenstein 26.10.2026: «Schwarz hinter Grün nur bei Weichen»)
def path(pts, color=G, w=2.4):
    _sc = _spur_col(_CUR[0])
    if _sc and color in (G, BK): color = _sc      # Schmalspur braun (Region MOB 21.10.)
    if os.environ.get("PDBG") and any(abs(float(p[0]) - float(os.environ["PDBG"].split(",")[0])) < 3 and abs(float(p[1]) - float(os.environ["PDBG"].split(",")[1])) < 3 for p in pts):
        import traceback; traceback.print_stack(limit=3)
    pts = [np.array(p, float) for p in pts]; cl = [pts[0]]
    for p in pts[1:]:
        if np.linalg.norm(p - cl[-1]) > 0.3: cl.append(p)
    pts = cl
    if len(pts) < 2: return
    if color != PORTAL: _LIN_REC.append([q_.copy() for q_ in pts])          # alle Linien (Portalbreite, Hinweis gx6s)
    # Regel W8 (27.10.2026, Hinweis x42t: «es kommt schräg, wieso muss es vertikal und dann 90° nach horizontal?»):
    # ein kurzes Zwischenstück (< 1.5 Gleisachsen) zwischen zwei Knicken entfällt, wenn die beiden Nachbarstücke sich
    # direkt unter höchstens 60° treffen; der Knick liegt dann im Schnittpunkt. Abschalten: Lage "w8_aus": true
    if not L0.get("w8_aus"):
        k = 1
        while k < len(pts) - 2:
            a0, a1, a2, a3 = pts[k - 1], pts[k], pts[k + 1], pts[k + 2]
            u1, u2, u3 = a1 - a0, a2 - a1, a3 - a2; l1, l2, l3 = (np.linalg.norm(u1), np.linalg.norm(u2), np.linalg.norm(u3))
            if l2 < 1.5 * TG and min(l1, l3) > l2 and l1 > 0 and l3 > 0:
                cr = _cr(u1, u3)
                ang = math.degrees(math.atan2(abs(cr), float(u1 @ u3)))
                if abs(cr) > 1e-6 and ang <= 61:
                    t = _cr(a2 - a0, u3) / cr; X = a0 + u1 * t
                    t3 = float((X - a2) @ u3) / (l3 * l3)
                    if t > 0.5 and t3 < 0.9 and np.linalg.norm(X - a1) < 2.5 * TG:
                        pts = pts[:k] + [X] + pts[k + 2:]; continue
            k += 1
    POLYS.append([tuple(p) for p in pts])
    if color != PORTAL and 1.0 <= w <= 3.0 and len(pts) > 1:      # ohne Perron-Balken der Halte (3.36) und Portale
        _ID_LIN.append(dict(pts=[(float(p[0]), float(p[1])) for p in pts], r=_CUR[0], w=None))
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for k in range(1, len(pts) - 1):
        p0, p1, p2 = pts[k - 1], pts[k], pts[k + 1]; l1, l2 = np.linalg.norm(p1 - p0), np.linalg.norm(p2 - p1)
        r = min(CFG["R"], l1 / 2, l2 / 2); a = p1 - (p1 - p0) / l1 * r; b = p1 + (p2 - p1) / l2 * r
        d += f"L{a[0]:.1f},{a[1]:.1f}Q{p1[0]:.1f},{p1[1]:.1f} {b[0]:.1f},{b[1]:.1f}"
    d += f"L{pts[-1][0]:.1f},{pts[-1][1]:.1f}"
    out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')
def _halt_perron(m, d, farbe):
    """Perronbalken eines Halts: gleiche Form und Grösse wie im Bahnhofplan (80 x 8 px im Massstab der Bahnhöfe, eckig;
    REGELN 1.18, Daniel 23.12.2026: «runde Perrons und eckige Perrons, Triemli vs Schweighof»)."""
    path([m - d * 40 * S, m + d * 40 * S], farbe, round(8 * S, 2))
    if out and out[-1].startswith("<path "):       # G0: Perron, kein Gleis (1.12.)
        out[-1] = out[-1].replace("<path ", '<path data-perron="1" ', 1).replace('stroke-linecap="round"', 'stroke-linecap="butt"')
def text(x, y, t, size=14, anchor_="middle", weight=400, color=G):
    out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor_}" fill="{color}">{t}</text>')
DV = [uvec(a) for a in DIRS]
def turn(u, v): return math.degrees(math.acos(max(-1, min(1, float(u @ v)))))
def connector(A, a, B, b, direkt=False, pfeil=False):
    st = CFG["stub"] * 2; A1 = A + a * st; B1 = B + b * st; d = B1 - A1; best = None
    def score(dirs, lens):
        sc_ = sum(turn(p, q) ** 1.5 for p, q in zip(dirs, dirs[1:])) * 0.1 + sum(lens) * 0.01
        if max(turn(p, q) for p, q in zip(dirs, dirs[1:])) > 90: sc_ += 1e4
        return sc_
    cands = []
    for u in DV:                                   # 2 Schenkel
        for v in DV:
            M = np.array([u, v]).T
            if abs(np.linalg.det(M)) < 1e-6: continue
            t, s_ = np.linalg.solve(M, d)
            if t < -0.5 or s_ < -0.5: continue
            cands.append((score([a, u, v, -b], [t, s_]), [A, A1, A1 + u * t, B1, B]))
    w = a - b                                      # 3 Schenkel: Port-Richtung / Schräge / Port-Richtung, gleich lang
    if np.linalg.norm(w) > 1e-6:
        for u in DV:
            M = np.array([w, u]).T
            if abs(np.linalg.det(M)) < 1e-6: continue
            t, m = np.linalg.solve(M, d)
            if t < -0.4 * st or m < -0.5: continue
            P1 = A1 + a * t; P2 = P1 + u * m
            if t < -0.5:
                # REGELN 2.7 (F4): die eine Schräge passt, wenn beide Stummel etwas kürzer sind (Däniken – Schönenwerd 2 px). Vorher
                # kam ein kurzer zweiter Schenkel dazu, und die Doppelspur lief auf der Schräge auseinander.
                cands.append((score([a, u, -b], [m]) - 0.5, [A, P1, P2, B])); continue
            cands.append((score([a, a, u, -b, -b], [t, m, t]) - 0.5, [A, A1, P1, P2, B1, B]))
    if np.linalg.norm(d) < 1e-6: return [A, B]
    # Ruhiger Versatz (3.11.2026, Selfranga – Selfranga Süd): gegenüberliegende Anschlüsse mit kleinem Seitenversatz ->
    # gerade, ein Versatz von höchstens 30° in der Mitte, gerade (statt Zickzack über Rasterrichtungen)
    # 21.12.2026 (T0 Parallel, Daniel khzp Rothrist – Abzweig «S-Kurve?», REGELN 4.5): die schräge Gerade gilt auch bei fester
    # Lage (Region Olten/NE) – dort lief ein Versatz von 4 px auf 310 px als 60°-Stufe mitten in der Strecke (S-Kurve am Spurwechsel)
    if L0.get("ein_versatz", True) and turn(a, -b) < 2:
        dd_ = B - A; nn_ = np.array([-a[1], a[0]]); al_, la_ = float(dd_ @ a), float(dd_ @ nn_)
        if al_ > 0 and abs(la_) < 0.5: return [A, B]
        # kleiner Versatz auf langer Strecke: eine leicht schräge Gerade statt Treppe (4.11.2026, T7: Sasslatsch –
        # Autoverlad, Selfranga – Selfranga Süd); Knick an den Anschlüssen höchstens «schraeg_max» (8°)
        # bei fester Lage nur bis eine Gleisebene Versatz (grössere Versätze sind dort gewollte Stufen, z. B. Däniken – Aarau)
        if al_ > 0 and math.degrees(math.atan2(abs(la_), al_)) <= L0.get("schraeg_max", 8) and (AUTO or abs(la_) <= TG): return [A, B]
    if AUTO and L0.get("ein_versatz", True) and turn(a, -b) < 2:
        dd_ = B - A; nn_ = np.array([-a[1], a[0]]); al_, la_ = float(dd_ @ a), float(dd_ @ nn_)
        run_ = abs(la_) / math.tan(math.radians(30))
        if al_ > 0 and run_ < al_ - 8:
            P1 = A + a * (al_ - run_) / 2
            return [A, P1, P1 + a * run_ + nn_ * la_, B]
    for v in DV:                                   # gerade
        if abs(_cr(v, d)) < 1e-6 and v @ d > 0: cands.append((score([a, v, -b], [np.linalg.norm(d)]) - 1, [A, A1, B1, B]))
    if AUTO:                                       # automatische Lage: gerade Strecke in beliebiger Richtung (16.10.)
        dn = d / np.linalg.norm(d)
        if turn(a, dn) <= L0.get("auto_knick", 61) and turn(dn, -b) <= L0.get("auto_knick", 61):
            # schiefe Knicke (zwischen 8° und 52°) nur, wenn es keinen sauberen 60°-Knick gibt (D. Eckenstein 28.10.,
            # Müntschemier: «oben ein Winkel, der es in die Ebene Richtung Neuenburg bringt»)
            _schief = sum(1 for q_ in (turn(a, dn), turn(dn, -b)) if 8 < q_ < 52)
            cands.append((score([a, dn, -b], [np.linalg.norm(d)]) - 3 + 40 * _schief, [A, A1, B1, B]))
        # direkte Gerade von Anschluss zu Anschluss (4.11. abends, Sagliains Sasslatsch – Sasslatsch: 60°-Abgang, senkrechte
        # Einfahrt; die Gerade zwischen den Stummelenden hatte zwei schiefe Knicke und verlor gegen einen Absatz = Treppe)
        dAB0 = (B - A) / (np.linalg.norm(B - A) or 1)
        if _LINIEN and direkt and turn(a, dAB0) <= L0.get("auto_knick", 61) and turn(dAB0, -b) <= L0.get("auto_knick", 61):
            _schief0 = sum(1 for q_ in (turn(a, dAB0), turn(dAB0, -b)) if 8 < q_ < 52)
            _s0 = CFG["stub"]; A0_, B0_ = A + a * _s0, B + b * _s0      # kurze Stummel: dort wird ausgerundet (G2)
            dAB1 = (B0_ - A0_) / (np.linalg.norm(B0_ - A0_) or 1)
            if float(dAB1 @ dAB0) > 0.9:
                cands.append((score([a, dAB1, -b], [np.linalg.norm(B0_ - A0_)]) - 3 + 40 * _schief0, [A, A0_, B0_, B]))
        # genau ein Knick am Schnittpunkt der beiden Portgeraden (Hinweis 18.10.: "mit den Ästen aus dem Bahnhof raus auf 60 Grad
        # gehen, dann braucht es den Knick nicht"): liegt ein Ende auf der Kettenachse, knickt die Strecke direkt am Port
        dAB = (B - A) / (np.linalg.norm(B - A) or 1)
        # Pfeilverbindung (4.11. spät, Sagliains Ladegleise): an der Pfeilspitze nicht abknicken - dort stösst der Stummel
        # aus dem Spurplan an, zwei Pfade mit Knick ergaben einen Knubbel (G6) und ein V
        if (not pfeil or turn(a, dAB) <= 3) and turn(a, dAB) <= L0.get("auto_knick", 61) and turn(dAB, -b) <= 8:      # Knick direkt am Port (andere Ende liegt auf der Linie)
            cands.append((score([a, dAB, -b], [np.linalg.norm(B - A)]) - 8, [A, B]))
        # Schräge Gerade mit Knick am Port (21.11.2026, V4b Les Deurres – Neuchâtel Vauseyon, REGELN 4.5): liegt das andere
        # Ende fast auf der Portgeraden (höchstens «schraeg_max» Grad daneben), gerade hin und erst dort abknicken – auf
        # welcher Seite der Portgeraden es liegt, darf nicht entscheiden (sonst blieb dort nur die Treppe; Murten verschob
        # das Netz um 4 px und die Seite wechselte). Schalter Lage «schraeg_port».
        if (L0.get("schraeg_port", True) and not pfeil and turn(a, dAB) <= L0.get("schraeg_max", 8)
                and turn(dAB, -b) <= L0.get("auto_knick", 61)):
            cands.append((score([a, dAB, -b], [np.linalg.norm(B - A)]) - 6, [A, B]))
        M_ = np.array([a, -b]).T
        if abs(np.linalg.det(M_)) > 1e-6:
            t_, s_ = np.linalg.solve(M_, B - A)
            if t_ > -1 and s_ > -1:
                P_ = A + a * max(t_, 0.0)
                e1, e2 = P_ - A, B - P_
                dirs = [a] + ([e1 / np.linalg.norm(e1)] if np.linalg.norm(e1) > 1 else []) + ([e2 / np.linalg.norm(e2)] if np.linalg.norm(e2) > 1 else []) + [-b]
                if len(dirs) > 2 and max(turn(p, q) for p, q in zip(dirs, dirs[1:])) <= 91:
                    # L1 (24.12.2026, Olten – Olten Ost): hat der Knick auf beiden Portgeraden Platz, geht er der leicht schrägen Geraden vor
                    _platz = not pfeil and t_ > 1.5 * CFG["R"] and s_ > 1.5 * CFG["R"]
                    cands.append((score(dirs, [np.linalg.norm(e1), np.linalg.norm(e2)]) - (9 if _platz else 6), [A, P_, B]))
        # ein Knick: erst ein Stück in Portrichtung, dann gerade frei zum anderen Ende (keine Stufen an Knoten-Bahnhöfen)
        for t in np.arange(st / 2, 6 * st + 1, st / 2):
            for P1 in (A1 + a * t, B1 + b * t):
                pl = [A1, P1, B1]; segs = [q - p for p, q in zip(pl, pl[1:])]
                if min(np.linalg.norm(x) for x in segs) < 1: continue
                dirs = [a] + [x / np.linalg.norm(x) for x in segs] + [-b]
                if max(turn(p, q) for p, q in zip(dirs, dirs[1:])) > 91: continue
                if sum(1 for p, q in zip(dirs, dirs[1:]) if turn(p, q) > 3) > 1: continue
                cands.append((score(dirs, [np.linalg.norm(x) for x in segs]) - 2, [A, A1, P1, B1, B]))
    # Steile Ausfahrt (3.11.2026, Hinweis Klosters Platz → Selfranga: «kurze Zwischengerade beim Tunnelportal»): liegt das
    # andere Ende mehr als 90° neben der Portrichtung, gibt es keinen erlaubten Kandidaten und die Strecke lief direkt
    # quer zum Port (Zickzack mit kurzer Zwischengeraden). Dann ein Bogen aus höchstens zwei 60°-Knicken: ein Stück in
    # Portrichtung, dann in der Richtung (Raster), die dem Ziel am nächsten kommt, dann frei zum anderen Ende.
    def _maxturn(pl):
        ds = [a] + [(q - p) / np.linalg.norm(q - p) for p, q in zip(pl, pl[1:]) if np.linalg.norm(q - p) > 1] + [-b]
        return max(turn(p, q) for p, q in zip(ds, ds[1:]))
    _bc = min(cands, key=lambda c: c[0]) if cands else None
    if _bc is None or _bc[0] >= 1e4 or _maxturn(_bc[1]) > 75:
        best_ = None
        for u in DV:
            if turn(a, u) > 61 or turn(a, u) < 3: continue
            # dazu genau der Schnittpunkt mit der Geraden des anderen Anschlusses: dort bleibt kein kleiner Knick vor dem Ziel (26.12.2026, Biel – Nidau 6°)
            _Mx = np.array([u, -b]).T; _tx = np.linalg.solve(_Mx, B1 - A1) if abs(np.linalg.det(_Mx)) > 1e-3 else (-1.0, -1.0)
            for t in list(np.arange(st / 2, 8 * st + 1, st / 4)) + ([float(_tx[0])] if st / 2 <= _tx[0] <= 8 * st and _tx[1] > 1 else []):
                P1 = A1 + u * t; e = B1 - P1; Le = float(np.linalg.norm(e))
                if Le < 1: continue
                dirs = [a, u, e / Le, -b]
                mx = max(turn(p, q) for p, q in zip(dirs, dirs[1:]))
                if mx > 61: continue
                sc_ = score(dirs, [t, Le])
                if best_ is None or sc_ < best_[0]: best_ = (sc_, [A, A1, P1, B1, B])
        if best_: return best_[1]
    return min(cands, key=lambda c: c[0])[1] if cands else [A, B]
RAUS_S = False      # Versuch "kleine Versätze direkt verbinden": erzeugte mehr Stufen, deshalb aus
def track_line(core, ps, pe, o, defer_px=250, stub=6, defer_s=True, defer_e=True):
    """Ein Gleis entlang der Streckenachse: bleibt gerade auf seiner Spur und wechselt die Spur nur an einem
    Knick der Strecke (Seitenversatz geht im Knick auf) oder - wenn bis zum Knick zu weit - gleich am Anfang
    bzw. Ende mit einem 60°-Versatz."""
    C = [np.array(core[0], float)]
    for c in core[1:]:
        c = np.array(c, float)
        if np.linalg.norm(c - C[-1]) > 0.5: C.append(c)
    # REGELN 2.7 (F4): zuerst Punkte auf der Geraden weglassen, sonst fällt unten die echte Ecke neben einem kurzen Stück weg, und
    # die Gleise laufen schief zum Knick (Dulliken – Olten Ost)
    C = [c_ for i_, c_ in enumerate(C) if i_ in (0, len(C) - 1) or turn((c_ - C[i_ - 1]) / np.linalg.norm(c_ - C[i_ - 1]), (C[i_ + 1] - c_) / np.linalg.norm(C[i_ + 1] - c_)) > 0.5]
    _ch = True                      # Mini-Schenkel (< 3 px) und fast gerade Knicke (< 4°) entfernen
    while _ch and len(C) > 2:
        _ch = False
        for i in range(1, len(C) - 1):
            u1 = C[i] - C[i - 1]; u2 = C[i + 1] - C[i]
            if np.linalg.norm(u1) < 3 or np.linalg.norm(u2) < 3 or turn(u1 / np.linalg.norm(u1), u2 / np.linalg.norm(u2)) < 4:
                if 0 < i < len(C) - 1 and not (i == 1 and np.linalg.norm(u1) >= 3 and np.linalg.norm(u2) < 3 and len(C) == 3):
                    C.pop(i); _ch = True; break
    if len(C) < 2: return [ps, pe]
    m = len(C) - 1
    U = [(C[i + 1] - C[i]) / np.linalg.norm(C[i + 1] - C[i]) for i in range(m)]
    N = [np.array([-u[1], u[0]]) for u in U]
    hs = float((ps - C[0]) @ N[0]); he = float((pe - C[-1]) @ N[-1])
    corners = [i for i in range(1, m) if turn(U[i - 1], U[i]) > 5]
    W = [o] * m; jog_s = jog_e = False
    # kleiner Seitenversatz (< 6 px) an beiden Enden auf gerader Strecke: direkt verbinden statt S-Kurve
    # (Hinweise Region: "alle Gleise eine S-Kurve")
    if RAUS_S and not corners and max(abs(hs - o), abs(he - o)) < 6 and (abs(hs - o) > 0.5 or abs(he - o) > 0.5):
        return [np.array(ps, float), np.array(pe, float)]
    # Ein ruhiger Versatz (3.11.2026, Selfranga – Selfranga Süd: zwei 60°-Haken an beiden Enden der kurzen Strecke):
    # gerade Strecke ohne Knick, Seitenversatz zwischen den Enden -> ein einziger Versatz von höchstens 30° in der Mitte.
    # Lage-Option «ein_versatz» (Standard: an bei automatischer Lage).
    if not corners and L0.get("ein_versatz", AUTO is not None):
        ps_, pe_ = np.array(ps, float), np.array(pe, float); u_ = U[0]; n_ = N[0]
        along, lat = float((pe_ - ps_) @ u_), float((pe_ - ps_) @ n_)
        if along > 2 * stub and abs(lat) > 0.5:
            run = abs(lat) / math.tan(math.radians(30))
            if run > along - 2 * stub: run = abs(lat) / TAN60          # zu kurz für 30°: 60°
            if run <= along - 2 * stub:
                a_ = (along - run) / 2
                return [ps_, ps_ + u_ * a_, ps_ + u_ * (a_ + run) + n_ * lat, pe_]
        elif abs(lat) <= 0.5: return [ps_, pe_]
    if abs(hs - o) > 0.5:
        if defer_s and corners and np.linalg.norm(C[corners[0]] - C[0]) < defer_px:
            for i in range(corners[0]): W[i] = hs
        else: jog_s = True
    if abs(he - o) > 0.5:
        if defer_e and corners and np.linalg.norm(C[-1] - C[corners[-1]]) < defer_px and (not corners or corners[-1] >= (corners[0] if not jog_s and abs(hs - o) > 0.5 else 0)) \
                and all(W[i] == o for i in range(corners[-1], m)):
            for i in range(corners[-1], m): W[i] = he
        else: jog_e = True
    pts = [np.array(ps, float)]
    if jog_s:
        q1 = ps + U[0] * stub; pts += [q1, q1 + U[0] * abs(o - hs) / TAN60 + N[0] * (o - hs)]
    for i in range(1, m):
        a0 = C[i] + N[i - 1] * W[i - 1]; b0 = C[i] + N[i] * W[i]
        M_ = np.array([U[i - 1], -U[i]]).T
        if turn(U[i - 1], U[i]) > 25:
            t_ = np.linalg.solve(M_, b0 - a0)[0]; _q = a0 + U[i - 1] * t_
            if float((_q - pts[-1]) @ U[i - 1]) > 0.5 or not L0.get("port_knick_parallel", True): pts.append(_q)   # F4a: kein Rückwärtsstück
        elif abs(W[i] - W[i - 1]) > 0.5:
            run = abs(W[i] - W[i - 1]) / TAN60
            run = min(run, 0.9 * np.linalg.norm(C[i] - C[i - 1]), 0.9 * np.linalg.norm(C[i + 1] - C[i]))
            pts += [a0 - U[i - 1] * run / 2, b0 + U[i] * run / 2]
        elif turn(U[i - 1], U[i]) > L0.get("schraeg_max", 8) and L0.get("port_knick_parallel", True):
            # REGELN 2.7 (F4a, 26.11.2026, Hinweis qzk1 Giesshübel–Selnau, Saalsporthalle): auch am flachen Knick (8°–25°) bekommt jedes
            # Gleis seinen eigenen Eckpunkt im gleichen Seitenabstand – vorher lief es gerade über die Ecke, die Gleise einer
            # Doppelspur schnitten sie verschieden und liefen zusammen (10 -> 6 px).
            t_ = np.linalg.solve(M_, b0 - a0)[0]; _q = a0 + U[i - 1] * t_
            if float((_q - pts[-1]) @ U[i - 1]) > 0.5: pts.append(_q)
    if jog_e:
        r2 = pe - U[-1] * stub; pts += [r2 - U[-1] * abs(o - he) / TAN60 + N[-1] * (o - he), r2]
    pts.append(np.array(pe, float))
    return pts
def offset_poly(pts, o):
    pts = [p for k_, p in enumerate(pts) if k_ == 0 or np.linalg.norm(p - pts[k_ - 1]) > 0.3]
    if len(pts) < 2 or abs(o) < 1e-9: return pts
    nrm = []
    for p, q in zip(pts, pts[1:]):
        u = (q - p) / np.linalg.norm(q - p); nrm.append(np.array([-u[1], u[0]]))
    res = [pts[0] + nrm[0] * o]
    for k_ in range(1, len(pts) - 1):
        m = nrm[k_ - 1] + nrm[k_]; m = m / (np.linalg.norm(m) or 1); res.append(pts[k_] + m * o / max(m @ nrm[k_], 0.3))
    res.append(pts[-1] + nrm[-1] * o)
    return res
# Verkettung der Pfeile (30.10.2026, Wunsch D. Eckenstein: «merken, dass die Pfeile beim nächsten Bahnhof ankommen»):
# zeigt ein Pfeil in Plan A auf ein Gleis, das in Plan B als Pfeil zurückkommt (verkettung.py, Feld "ziel"), werden die
# beiden Pfeilspitzen durch ein Gleis verbunden und die Pfeile entfallen. Lage "pfeile_verbinden": false schaltet ab.
PF_WEG = collections.defaultdict(set); PF_LINIEN = []; PF_STUMMEL = collections.defaultdict(list)
def _pf_reg(n, q):
    P_ = PORTS[n]; cx_ = (P_["x_lo"] + P_["x_hi"]) / 2; cy_ = (P_["y_lo"] + P_["y_hi"]) / 2; a_ = ROT.get(n, 0)
    p_ = pos[n] + rotv(np.array([q["x"] * S - cx_ * S, q["y"] * S - cy_ * S]), a_)
    u_ = rotv(np.array([math.cos(q["a"]), math.sin(q["a"])]), a_)
    return p_, u_ / (np.linalg.norm(u_) or 1)
def _pf_gerade(n, q):
    """Verbundener Pfeil mit schräger Spitze (25.12.2026, Pin 3i05 Biel Mett; REGELN 4.7): die Verbindung setzt am geraden Gleis vor
    der Schräge an, die Schräge fällt weg – das Gleis läuft neben der Strecke weiter statt mit einem Zacken."""
    b_ = open(PORTS[n]["_inset"] + "_bare.svg").read()
    m = re.search(r"M([-\d.]+),([-\d.]+)Q([-\d.]+),([-\d.]+) [-\d.]+,[-\d.]+L%.1f,%.1f(?=[\s\"])" % (q["x"], q["y"]), b_)
    if not m: return q
    x0, y0, x1, y1 = map(float, m.groups())
    return dict(q, spitze=(q["x"], q["y"]), x=x0, y=y0, a=math.atan2(y1 - y0, x1 - x0))
if L0.get("pfeile_verbinden", True):
    _key = {nodes[n]["inset"]: n for n in ids if nodes[n]["inset"]}
    _pf = {n: [q for q in PORTS[n].get("pfeile", []) if q.get("ziel") and not q.get("doppelt")] for n in _key.values()}
    for a_n in _key.values():
        for b_n in _key.values():
            if a_n >= b_n: continue
            pa = [q for q in _pf[a_n] if q["ziel"] == nodes[b_n]["inset"] and q.get("gegen") is not None]
            pb = [q for q in _pf[b_n] if q["ziel"] == nodes[a_n]["inset"] and q.get("gegen") is not None]
            if not pa or not pb: continue
            ga, gb = [_pf_gerade(a_n, q) for q in pa], [_pf_gerade(b_n, q) for q in pb]
            # nur wenn die geraden Gleise in einer Flucht liegen; sonst braucht der Versatz die Schräge (Sagliains – Sasslatsch)
            _fl = []
            for q in ga:
                (p1, u1), g_ = _pf_reg(a_n, q), next((g_ for g_ in gb if g_["id"] == q["gegen"]), None)
                if g_: d_ = _pf_reg(b_n, g_)[0] - p1; _fl.append(abs(float(d_[0] * u1[1] - d_[1] * u1[0])))
            if _fl and max(_fl) < 12:
                pa, pb = ga, gb
                for n_, l_ in ((a_n, pa), (b_n, pb)): PF_STUMMEL[n_] += [q["spitze"] for q in l_ if q.get("spitze")]
            A_ = [(q, *_pf_reg(a_n, q)) for q in pa]; B_ = [(q, *_pf_reg(b_n, q)) for q in pb]
            # Paarung in Querreihenfolge (4.11.2026, Sagliains Sasslatsch – Autoverlad: nächste Spitze zuerst kreuzte die
            # beiden Ladegleise, Treppen): beide Seiten quer zur Verbindungsrichtung sortiert, das k-te mit dem k-ten
            _d0 = pos[b_n] - pos[a_n] if math.dist(pos[a_n], pos[b_n]) > 1 else np.array([1.0, 0.0])
            _d0 = _d0 / (np.linalg.norm(_d0) or 1); _n0 = np.array([-_d0[1], _d0[0]])
            if L0.get("pfeile_reihenfolge", True) and len(A_) == len(B_):
                _pa = sorted(A_, key=lambda t: float(t[1] @ _n0)); _pb = sorted(B_, key=lambda t: float(t[1] @ _n0))
                _paare = list(zip(_pa, _pb))
            else:
                _paare = []
                while A_ and B_:
                    ta = min(A_, key=lambda t: min(np.linalg.norm(t[1] - b[1]) for b in B_))
                    tb = min(B_, key=lambda t: np.linalg.norm(t[1] - ta[1]))
                    A_ = [t for t in A_ if t is not ta]; B_ = [t for t in B_ if t is not tb]; _paare.append((ta, tb))
            # R1b (11.11.2026): parallele Pfeilpaare (Spitzen gleich gerichtet an beiden Enden, nebeneinander) sind ein Bündel:
            # eine gemeinsame Achse aus der Mitte, jedes Gleis hält seine Querlage, ein nötiger Versatz gilt fürs ganze
            # Bündel (statt je Paar ein eigener connector mit eigenen Knicken). Lage-Option «pfeile_buendel» (Standard an).
            _bnd = {}
            if L0.get("pfeile_buendel", True) and L0.get("pfeile_connector", True) and AUTO and len(_paare) >= 2:
                _gr = [[_paare[0]]]
                for _pp in _paare[1:]:
                    (_q0, _a0, _u0), (_r0, _b0, _w0) = _gr[-1][-1]; (_q1, _a1, _u1), (_r1, _b1, _w1) = _pp
                    if turn(_u0, _u1) < 3 and turn(_w0, _w1) < 3 and math.dist(_a0, _a1) < 2.6 * TG and math.dist(_b0, _b1) < 2.6 * TG:
                        _gr[-1].append(_pp)
                    else: _gr.append([_pp])
                for _g in _gr:
                    if len(_g) < 2: continue
                    _A0 = np.mean([t[0][1] for t in _g], axis=0); _B0 = np.mean([t[1][1] for t in _g], axis=0)
                    _ua = _g[0][0][2]; _ub = _g[0][1][2]
                    # Mittelpunkte quer auf die Pfeilrichtung: Achse beginnt auf der Front der Spitzen
                    _cr_ = connector(_A0, _ua, _B0, _ub, pfeil=bool(_LINIEN))
                    _d0 = _cr_[1] - _cr_[0]; _d0 = _d0 / (np.linalg.norm(_d0) or 1); _n0 = np.array([-_d0[1], _d0[0]])
                    for t in _g:
                        _bnd[id(t)] = track_line(_cr_, t[0][1], t[1][1], float((t[0][1] - _cr_[0]) @ _n0), defer_s=False, defer_e=True)      # anderer Abstand am Ende geht im letzten Knick auf, kein Haken davor (REGELN 5.1, Pin 454z Chur)
            for _pp_ in _paare:
                (qa, pa_, ua), (qb, pb_, ub) = _pp_
                PF_WEG[a_n].add(qa["id"]); PF_WEG[b_n].add(qb["id"])
                if id(_pp_) in _bnd: PF_LINIEN.append(((a_n, b_n), _bnd[id(_pp_)])); continue
                # Verbindung wie ein Parallelgleis zur Strecke (Richtung Plan A -> Plan B): ab der Spitze parallel, in der
                # Mitte unter 60° auf die Seitenlage der anderen Spitze, dann parallel bis zu ihr (keine Spitze, kein Zickzack)
                d_ = pos[b_n] - pos[a_n] if math.dist(pos[a_n], pos[b_n]) > 1 else pb_ - pa_
                d_ = d_ / (np.linalg.norm(d_) or 1); nr_ = np.array([-d_[1], d_[0]])
                A_l = float((pb_ - pa_) @ d_); D_l = float((pb_ - pa_) @ nr_)
                # ruhiger Versatz: unter 30° statt 60° (wie die Strecken), kleiner Versatz gerade
                t_ = abs(D_l) / (math.tan(math.radians(30)) if A_l > abs(D_l) / math.tan(math.radians(30)) + 12 else TAN60)
                if L0.get("pfeile_connector", True) and AUTO:
                    # wie die Strecken: aus der Pfeilrichtung heraus, möglichst wenige Knicke (4.11.2026, Treppen Sagliains)
                    PF_LINIEN.append(((a_n, b_n), connector(pa_, ua, pb_, ub, pfeil=bool(_LINIEN))))
                elif abs(D_l) < 2.5: PF_LINIEN.append(((a_n, b_n), [pa_, pb_]))
                elif A_l > t_ + 12:
                    m_ = A_l / 2
                    PF_LINIEN.append(((a_n, b_n), [pa_, pa_ + d_ * (m_ - t_ / 2), pa_ + d_ * (m_ + t_ / 2) + nr_ * D_l, pb_]))
                else:
                    PF_LINIEN.append(((a_n, b_n), [pa_, pb_]))
    # Pfeil auf einem Abgang (dasselbe Gleis läuft als Strecke weiter): im Regionalplan überflüssig
    for n_ in _key.values():
        for q in PORTS[n_].get("pfeile", []):
            _p = any(p_.get("pax") and (p_.get("way"), p_.get("knoten")) == (q.get("way"), q.get("knoten")) for p_ in PORTS[n_].get("ports", []))
            if q.get("doppelt") and (q.get("ziel") or _p): PF_WEG[n_].add(q["id"])
            # der Stummel des Pfeils fällt mit weg, sonst bleibt ein loses Ende neben der Strecke (T0 lose Enden A, 23.12.2026,
            # Chamby Pin lotw/l2xy, Giesshübel 713; REGELN 1.30)
            if q.get("doppelt") and _p: PF_STUMMEL[n_].append((q["x"], q["y"]))
# Spurpläne
from shapely.geometry import LineString, box as shapely_box
STOUT = {}
for n in [n for n in ids if nodes[n]["inset"]]:
    P = PORTS[n]; cx = (P["x_lo"] + P["x_hi"]) / 2; cy = (P["y_lo"] + P["y_hi"]) / 2
    svg = open(nodes[n]["inset"] + "_bare.svg").read()
    for _id in PF_WEG.get(n, ()):           # verbundene Pfeile: Spitze weglassen, der Stummel bleibt
        svg = re.sub(r'<path[^>]*data-pfeil="%d"[^>]*/>' % _id, "", svg)
    for _p in P.get("meterspur_ports", []):  # Meterspur läuft als Strecke weiter: Pfeil und Ziel weg (REGELN 2.12)
        if _p in P["ports"]: svg = re.sub(r'<path[^>]*data-ms-abgang="%s"/>|<text[^>]*data-ms-abgang="%s">[^<]*</text>' % (_p["way"], _p["way"]), "", svg)
    svg = re.sub(r' data-ms-abgang="[^"]*"', "", svg)
    for _x, _y in PF_STUMMEL.get(n, ()):
        svg = re.sub(r"\s?M[-\d.,]+(?:Q[-\d., ]+)?L%.1f,%.1f(?=[\s\"])" % (_x, _y), "", svg)
    a_ = ROT.get(n, 0)
    body = re.sub(r"^.*?<svg[^>]*>", "", svg, flags=re.S).replace("</svg>", "").replace('<rect width="100%" height="100%" fill="#fff"/>', "")
    body = re.sub(r'<rect[^>]*width="100%"[^>]*/>', "", body)   # Blatt-Hintergrund jeder Form (auch mit x/y): deckt sonst Nachbarpläne ab
    body = re.sub(r'stroke-width="([\d.]+)"', lambda m: f'stroke-width="{float(m.group(1)) * 0.72 / S:.2f}"', body)
    body = re.sub(r'font-size="([\d.]+)"', lambda m: f'font-size="{float(m.group(1)) * 0.6 / S:.1f}"', body)
    # Gleisnummer mitten auf ihr Gleis, 1,5 px vom Perron weg (22.12.2026, Pins s0io/t24i/nmq2: «wieso wird manchmal die Zahl über
    # und manchmal unter das Perron gelegt?», REGELN 1.20): die Schrift ist im Regionalplan grösser als im Bahnhofplan, die
    # Grundlinie blieb aber die alte – je nach Drehung rutschte die Zahl vom Gleis weg oder in den Perron. Höchstens 22 px
    # Schrift (vorher 27): so hat die Zahl zwischen Perron und Nachbargleis Platz
    _prn = [(float(x), float(x) + float(w), float(y) + 4) for x, y, w in re.findall(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="8" rx="1.5"', body)]
    def _nummer(m):
        x, yg, fs = float(m.group(1)), float(m.group(2)) - 6.5, min(22.0, float(m.group(3)))
        _d = {1 if py > yg else -1 for x0, x1, py in _prn if x0 - 2 <= x <= x1 + 2 and 6 <= abs(py - yg) <= 16}
        yc = yg - 1.5 * _d.pop() if len(_d) == 1 else yg
        return (f'<text transform="rotate({-a_:.2f} {x:.1f} {yc:.1f})" x="{x:.1f}" y="{yc + 0.36 * fs:.1f}" font-size="{fs:.1f}"{m.group(4)}>{m.group(5)}</text>')
    body = re.sub(r'<text x="([-\d.]+)" y="([-\d.]+)" font-size="(%.1f)"([^>]*)>(\d{1,2}[a-z]?|\?)</text>' % (19 * 0.6 / S), _nummer, body)
    if a_:      # Schrift aufrecht halten
        body = re.sub(r'<text x="([-\d.]+)" y="([-\d.]+)"', lambda m: f'<text transform="rotate({-a_} {m.group(1)} {float(m.group(2)) - 4:.1f})" x="{m.group(1)}" y="{m.group(2)}"', body)
    STOUT[n] = len(out)     # REGELN 4.12: Abgangswinkel im Regionalplan ändert den Stummel nachträglich
    out.append(f'<g data-st="{nodes[n]["inset"].replace("_regional", "")}" data-name="{nodes[n]["name"]}" transform="translate({pos[n][0]:.1f},{pos[n][1]:.1f}) rotate({a_}) translate({-cx * S:.1f},{-cy * S:.1f}) scale({S})">{body}</g>')
    bx_ = boxes()[n]
    BILD_LAGE[n] = (svg, body, cx, cy)
    if abs(a_) == 90: text(bx_[2] + 8, pos[n][1] + 6, nodes[n].get("titel", nodes[n]["name"]), 16, "start", 700)
    elif a_ and abs(a_) != 180 and 40 < abs(a_) % 180 < 140: text(pos[n][0] + 34, pos[n][1] + 6, nodes[n].get("titel", nodes[n]["name"]), 16, "start", 700); NAME_STEIL[n] = (out[-1], svg, body, cx, cy)   # steil: rechts neben der Mitte
    elif a_ and abs(a_) != 180:       # leicht schräg: über dem Kasten, quer zur Achse versetzt
        _h = (P["y_hi"] - P["y_lo"] + 50) * S / 2 + 10; _aa = a_ if abs(a_) < 90 else a_ - math.copysign(180, a_)
        _o = rotv(np.array([0.0, -_h]), _aa); _nm = nodes[n].get("titel", nodes[n]["name"]); _nh, _dx = 0.29 * 16 * len(_nm) + 4, 0.0
        # lange Namen liegen sonst auf Gleisen und Perrons (RG1, Bözingenfeld): längs auf die freie Seite rücken, bis nichts mehr darunter liegt
        _tr = lambda x, y: tuple(pos[n] + rotv(np.array([(float(x) - cx) * S, (float(y) - cy) * S]), a_))
        _bel = [LineString([_tr(*q_) for q_ in zip(z_[::2], z_[1::2])]) for z_ in (l_.replace(",", " ").split() for l_ in re.findall(r'<polyline points="([^"]+)"', svg)) if len(z_) > 3]
        _bel += [LineString([_tr(float(x), float(y) + 4), _tr(float(x) + float(w), float(y) + 4)]) for x, y, w in re.findall(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="8"', body)]
        while _dx < 2 * _nh:
            _tx = pos[n][0] + _o[0] - math.copysign(_dx, -_aa); _tb = shapely_box(_tx - _nh, pos[n][1] + _o[1] - 14, _tx + _nh, pos[n][1] + _o[1] + 6)
            if not any(b_.intersects(_tb) for b_ in _bel): break
            _dx += 6
        else: _dx = 0.0
        text(pos[n][0] + _o[0] - math.copysign(_dx, -_aa), pos[n][1] + _o[1], _nm, 16, weight=700)
        NAME_FLACH[n] = (out[-1], pos[n][0] + _o[0] - math.copysign(_dx, -_aa), pos[n][1] + _o[1], _nm, "middle")
    else:
        # Name frei von der Schrift des Bahnhofplans und von seitlichen Abgängen nach oben (RG1: Solothurn «Langenthal (asm)», Oensingen 412)
        _nm = nodes[n].get("titel", nodes[n]["name"]); _nx, _ny, _nh = pos[n][0], bx_[1] + 4, 0.29 * 16 * len(_nm) + 4; _na = "middle"
        for _t in re.finditer(r'<text x="([-\d.]+)" y="([-\d.]+)" font-size="([\d.]+)"([^>]*)>([^<]{3,})</text>', body if not a_ else ""):
            _tb = 0.56 * float(_t[3]) * S * len(_t[5]); _tx, _ty = pos[n][0] + (float(_t[1]) - cx) * S, pos[n][1] + (float(_t[2]) - cy) * S
            _t0 = _tx - (_tb if 'anchor="end"' in _t[4] else _tb / 2 if 'anchor="middle"' in _t[4] else 0)
            if _t0 < _nx + _nh and _t0 + _tb > _nx - _nh and abs(_ty - _ny) < 15: _ny = min(_ny, _ty - 15)
        for _q in ([] if a_ else [q_ for q_ in P["ports"] if q_["kind"] == "side" and q_.get("dy", 0) < 0 and any(q_.get("ref") in e_["refs"] for e_ in inc[n])]):
            _qy = pos[n][1] + (float(_q["y"]) - cy) * S; _qx = pos[n][0] + (float(_q["x"]) - cx) * S + (1 if _q["dx"] > 0 else -1) * max(_qy - _ny, 0) / 1.73
            if abs(_qx - _nx) < _nh + 6: _na, _nx = ("start", _qx + 14) if _q["dx"] < 0 or _qx < _nx else ("end", _qx - 14); break
        text(_nx, _ny, _nm, 16, _na, 700)
        NAME_FLACH[n] = (out[-1], _nx, _ny, _nm, _na)
# Strecken
def track_ends(e, n, k):
    """k Anschlusspunkte (SVG) am Knoten n, quer sortiert."""
    a = anchor.get((id(e), n))
    if a:
        pts = [pos[n] + p for p in a["pts"]]
        if len(pts) >= k: return pts[:k], a["v"]
        base = pos[n] + a["off"]; return [base] * k, a["v"]
    return [pos[n]] * k, None
_VERT = {}
def VERT(n):
    """Liegt die durchgehende Strecke am Abzweig n eher senkrecht? Bei automatischer Lage aus der Achse durch den Abzweig (die zwei
    Strecken mit den meisten Gleisen, bei Gleichstand die sich am besten gegenüberliegen, REGELN 4.15)."""
    if not AUTO or nodes[n]["kind"] != "junction": return False
    if n not in _VERT:
        d_ = [(pos[r_["b"] if r_["a"] == n else r_["a"]] - pos[n], rtracks(r_)) for r_ in routes if n in (r_["a"], r_["b"]) and r_["a"] != r_["b"]]
        d_ = [(x / (np.linalg.norm(x) or 1), k_) for x, k_ in d_]
        paar_ = min(((x, y) for i_, x in enumerate(d_) for y in d_[i_ + 1:]), key=lambda t: (-min(t[0][1], t[1][1]), float(t[0][0] @ t[1][0])), default=None)
        ax_ = paar_[0][0] - paar_[1][0] if paar_ else np.array([1.0, 0.0]); _VERT[n] = bool(abs(ax_[1]) > abs(ax_[0]))
    return _VERT[n]
def far_y(r, n):
    """Querlage des anderen Endes: y bei waagrechtem Abzweig, x bei senkrechtem."""
    o = r["b"] if r["a"] == n else r["a"]; e = r["last"] if r["a"] == n else r["first"]
    q = 0 if VERT(n) else 1
    a_ = anchor.get((id(e), o)); return float(pos[o][q] + (a_["off"][q] if a_ else 0)), o
def rtracks(r):
    k = max(1, min(6, r["tracks"])); kk = []
    for n, e in ((r["a"], r["first"]), (r["b"], r["last"])):
        a_ = anchor.get((id(e), n))
        if a_: kk.append(max(1, min(6, len(a_["pts"]))))
    return max(kk) if kk else k
JLANE = {}
JMERGE = {}     # (Abzweig, Strecke) -> (halbe Breite der Gegenseite, Seite): überzählige Gleise münden ein
for n in [n for n in MAJOR if nodes[n]["kind"] in ("junction", "exit")]:
    rs = [r for r in routes if n in (r["a"], r["b"])]
    K = max(rtracks(r) for r in rs); sides = {}
    for r in rs:
        y_, o = far_y(r, n); ax_ = 1 if VERT(n) else 0
        sides.setdefault(pos[o][ax_] > pos[n][ax_], []).append((y_, id(r), rtracks(r)))
    for sd, lst in sides.items():
        lst.sort()
        _Ko = max([k_ for k_ in [rtracks(r_) for r_ in rs] ] or [K])
        _oth = [t for s2, l2 in sides.items() if s2 != sd for t in l2]
        _Kother = max([k_ for _, _, k_ in _oth] or [0])
        if sum(k_ for _, _, k_ in lst) > _Kother and _Kother and sum(k_ for _, _, k_ in lst) > 4:
            # mehr Gleise als auf der Gegenseite: Bündel nebeneinander, überzählige Gleise münden am Abzweig ein
            # (keine überlagerten Achsen, Olten Nordost 531/540, 15.10.)
            m_ = max(range(len(lst)), key=lambda q: lst[q][2]); Kc = _Kother
            lo_ = -(Kc - 1) / 2; cur_lo, cur_hi = lo_, lo_ + lst[m_][2] - 1
            JLANE[(n, lst[m_][1])] = [lo_ + j for j in range(lst[m_][2])]
            for q in range(m_ - 1, -1, -1):
                k_ = lst[q][2]; JLANE[(n, lst[q][1])] = [cur_lo - k_ + j for j in range(k_)]; cur_lo -= k_
            for q in range(m_ + 1, len(lst)):
                k_ = lst[q][2]; JLANE[(n, lst[q][1])] = [cur_hi + 1 + j for j in range(k_)]; cur_hi += k_
            for _, rid, _ in lst: JMERGE[(n, rid)] = ((Kc - 1) / 2, sd)
            continue
        for q, (y_, rid, k) in enumerate(lst):
            st0 = 0 if q == 0 else (K - k if q == len(lst) - 1 else (K - k) // 2)
            if len(lst) == 1 and k < K: st0 = 0
            JLANE[(n, rid)] = [(st0 + j) - (K - 1) / 2 for j in range(k)]
# Bündel je Spurplanseite stapeln: verlassen mehrere Strecken eine Spurplanseite in dieselbe Richtung, liegen
# ihre Gleisbündel nebeneinander in der Reihenfolge ihrer Ziele (keine verschränkten Bündel; ein Gleis, das
# in ein anderes Bündel wechselt, kreuzt gleich am Kastenrand = Über-/Unterwerfung)
STACK = {}
_grp = collections.defaultdict(list)
for r in routes:
    for n, e, o in ((r["a"], r["first"], r["b"]), (r["b"], r["last"], r["a"])):
        a_ = anchor.get((id(e), n))
        if a_ is None: continue
        _grp[(n, tuple(np.round(a_["v"], 2)))].append(((id(e), n), r, o, a_))
for (n, vk), lst in _grp.items():
    if len(lst) < 2: continue
    v = np.array(vk, float); nrm = np.array([-v[1], v[0]])
    allp = [p for _, _, _, a_ in lst for p in a_["pts"]]
    c = float(np.mean([p @ nrm for p in allp])); al = float(np.mean([p @ v for p in allp]))
    spans = [(min(p @ nrm for p in a_["pts"]), max(p @ nrm for p in a_["pts"])) for _, _, _, a_ in lst]
    if not any(spans[i][0] < spans[j][1] and spans[j][0] < spans[i][1] for i in range(len(spans)) for j in range(i + 1, len(spans))):
        continue                                             # Bündel liegen schon getrennt nebeneinander
    lst = sorted(lst, key=lambda t: float((pos[t[2]] - pos[n]) @ nrm))
    ks = [rtracks(r) for _, r, _, _ in lst]; Kt = sum(ks); i0 = 0
    for (key, r, o, a_), k_ in zip(lst, ks):
        mid = c + ((i0 + (k_ - 1) / 2) - (Kt - 1) / 2) * TG
        STACK[key] = v * al + nrm * mid; i0 += k_
HALT_AT = {}
HALT_RT = {}        # Halt -> id(Strecke), für die Perronseite aus OSM (REGELN 1.17)
ROUTE_X = {}
LANE_REFS = collections.defaultdict(list)
# REGELN 2.7 (22.12.2026, T0 Parallel, Daniel t4f8 Sagliains: «Parallel aus dem Tunnel»): laufen neben einer Strecke Nebengleise
# von Plan zu Plan (verbundene Pfeile, PF_LINIEN), knicken Strecke und Nebengleise gemeinsam: die Schräge der Strecke nimmt den
# Winkel der Nebengleise (die kommen fest aus den Bahnhofplänen) und liegt im Gleisabstand daneben. Nur wenn beide Eckpunkte
# zwischen den Anschlüssen Platz haben; sonst bleibt die Strecke, wie sie ist.
def _mit_nebengleisen(r, ls, va, vb):
    pf = [[np.asarray(p_, float) for p_ in l_] for (x_, y_), l_ in PF_LINIEN if {x_, y_} == {r["a"], r["b"]}]
    if not pf or not ls or any(len(l_) < 2 for l_ in ls): return None
    va = np.asarray(va, float) / (np.linalg.norm(va) or 1); vb = np.asarray(vb, float) / (np.linalg.norm(vb) or 1)
    def _schraege(l_):          # längstes Stück, das quer zur Anschlussrichtung läuft: (Punkt, Richtung a -> b)
        st_ = [(float(np.linalg.norm(q - p)), p, (q - p) / np.linalg.norm(q - p)) for p, q in zip(l_, l_[1:]) if np.linalg.norm(q - p) > 1]
        st_ = [(n_, p, u if float(u @ va) > 0 else -u) for n_, p, u in st_ if 3 < min(turn(va, u), turn(va, -u)) < 87]
        return max(st_, key=lambda t: t[0])[1:] if st_ else None
    sp = [x_ for x_ in map(_schraege, pf) if x_ is not None]
    sl = [_schraege([np.asarray(p_, float) for p_ in l_]) for l_ in ls]
    if len(sp) != len(pf) or any(x_ is None for x_ in sl): return None
    u = sp[0][1]; nv = np.array([-u[1], u[0]])
    if any(turn(u, x_[1]) > 1 for x_ in sp) or not all(3 < turn(u, x_[1]) < 60 for x_ in sl): return None
    # Seite der Strecke neben den Nebengleisen; das nächste Streckengleis liegt einen Gleisabstand daneben
    qa = np.array([-va[1], va[0]])
    mitte = np.mean([np.mean([l_[0], l_[-1]], axis=0) for l_ in ls], axis=0)
    c_pf = [float(x_[0] @ nv) for x_ in sp]; c_m = float(mitte @ nv)
    if min(c_pf) - 0.5 * TG < c_m < max(c_pf) + 0.5 * TG: return None          # Strecke liegt nicht eindeutig auf einer Seite
    sg = 1.0 if c_m > max(c_pf) else -1.0
    rand = max(c_pf) if sg > 0 else min(c_pf)
    lat = [float(np.asarray(l_[0], float) @ qa) for l_ in ls]
    nah = (min if sg * float(nv @ qa) > 0 else max)(lat)
    neu = []
    for l_, la_ in zip(ls, lat):
        P0, P3 = np.asarray(l_[0], float), np.asarray(l_[-1], float)
        c_ = rand + sg * (TG + abs(la_ - nah))
        da, db = float(va @ nv), float(vb @ nv)
        if abs(da) < 1e-6 or abs(db) < 1e-6: return None
        ta, tb = (c_ - float(P0 @ nv)) / da, (c_ - float(P3 @ nv)) / db
        J0, J1 = P0 + va * ta, P3 + vb * tb
        if ta < 1 or tb < 1 or float((J1 - J0) @ u) < 2 * CFG["R"]: return None
        neu.append([P0, J0, J1, P3])
    print(f"  REGELN 2.7: {nodes[r['a']]['name']}–{nodes[r['b']]['name']} knickt parallel zu {len(pf)} Nebengleisen")
    return neu
def _eigen(n_, e_, p_, v_):
    """Austrittsrichtung des Gleises, das am Bahnhof n_ in p_ ankommt (531 verlässt Olten anders als die 540 im selben Bündel)."""
    a_ = anchor.get((id(e_), n_)) or {}
    for q_, x_ in zip(a_.get("pts") or [], a_.get("vk") or []):
        if np.linalg.norm(pos[n_] + q_ - p_) < 0.1: x_ = rotv(np.asarray(x_, float), ROT.get(n_, 0)); return x_ / (np.linalg.norm(x_) or 1)
    return np.asarray(v_, float)
RAND_ECKE = {}          # Planrand mit einem flachen Knick (REGELN 4.5): Knoten -> Richtung zum Bahnhof
def _spitz_teilen(ls):
    """REGELN 1.2 (2.1.2027, Pins 0ncr, 6wqy, afor, 8d7x, gxna, r0ap, ze3h: «unter 90 Grad», «in mehrere Abschnitte unterteilen»): dreht die Strecke
    an einer Ecke um mehr als 90°, dreht sie in zwei gleichen Schritten mit einer kurzen Geraden dazwischen. Die Gleise eines Bündels
    bleiben dabei parallel im gleichen Querabstand (REGELN 2.7). Gleicher Gedanke wie beim U-Abgang (REGELN 4.12). Kein Schalter."""
    ls = [[np.asarray(p_, float) for p_ in l] for l in ls]; rand_ = 1.2 * CFG["R"]; eck_ = []
    for i_, l in enumerate(ls):
        l[:] = [p_ for k_, p_ in enumerate(l) if k_ in (0, len(l) - 1) or np.linalg.norm(p_ - l[k_ - 1]) > 0.3]
        k_ = 1
        while k_ < len(l) - 2:          # zwei Ecken dicht hintereinander in dieselbe Richtung, zusammen über 90°: wie eine Ecke (Gexi, Gleis innen)
            a_, q_, b_ = l[k_] - l[k_ - 1], l[k_ + 1] - l[k_], l[k_ + 2] - l[k_ + 1]; la_, lq_, lb_ = (np.linalg.norm(x_) for x_ in (a_, q_, b_))
            if min(la_, lb_) > 0.3 and lq_ < 1.2 * CFG["R"] and _cr(a_, q_) * _cr(q_, b_) > 0 and max(turn(a_ / la_, q_ / lq_), turn(q_ / lq_, b_ / lb_)) < 90 \
                    and turn(a_ / la_, q_ / lq_) + turn(q_ / lq_, b_ / lb_) > 90.5:
                t_ = _cr(q_, b_) / _cr(a_, b_) * la_; X_ = l[k_] + a_ / la_ * t_
                if 0 < t_ < 3 * CFG["R"]: l[k_:k_ + 2] = [X_]
            k_ += 1
        for k_ in range(1, len(l) - 1):
            a_, b_ = l[k_] - l[k_ - 1], l[k_ + 1] - l[k_]; la_, lb_ = np.linalg.norm(a_), np.linalg.norm(b_)
            if min(la_, lb_) > 0.3 and 90.5 < turn(a_ / la_, b_ / lb_) < 170: eck_.append((i_, k_, l[k_], a_ / la_, b_ / lb_, la_, lb_))
    neu_ = {}
    while eck_:
        e0_ = eck_[0]; g_ = [e_ for e_ in eck_ if turn(e_[3], e0_[3]) < 3 and turn(e_[4], e0_[4]) < 3]; eck_ = [e_ for e_ in eck_ if not any(e_ is q_ for q_ in g_)]
        m_ = e0_[4] - e0_[3]; m_ = m_ / np.linalg.norm(m_); cw_ = float(m_ @ e0_[4]); n_ = np.array([-e0_[3][1], e0_[3][0]]); n_ = n_ if float(n_ @ m_) > 0 else -n_
        inn_ = max(g_, key=lambda e_: float(e_[2] @ n_))          # innerstes Gleis der Kurve
        d_ = [float((inn_[2] - e_[2]) @ n_) for e_ in g_]; zus_ = [float((inn_[2] - e_[2]) @ m_) / cw_ - q_ / cw_ for e_, q_ in zip(g_, d_)]
        c_ = min([60.0] + [min(e_[5], e_[6]) - rand_ - z_ for e_, z_ in zip(g_, zus_)])
        if c_ < CFG["R"]: continue                       # kein Platz: bleibt eine Ecke
        for e_, z_ in zip(g_, zus_): neu_[(e_[0], e_[1])] = [e_[2] - e_[3] * (c_ + z_), e_[2] + e_[4] * (c_ + z_)]
    return [[q_ for k_, p_ in enumerate(l) for q_ in neu_.get((i_, k_), [p_])] for i_, l in enumerate(ls)], len(neu_)
def route_geom(r):
    na, nb = r["a"], r["b"]; ea, eb = r["first"], r["last"]
    k = max(1, min(6, r["tracks"])); kk = []
    for n, e in ((na, ea), (nb, eb)):
        a_ = anchor.get((id(e), n))
        if a_: kk.append(max(1, min(6, len(a_["pts"]))))
    if kk: k = max(kk)
    # R1b (11.11.2026, Aarau Ost – Rupperswil, Prüfstand «buendel_versatz»): Bündel docken an. Endet die Strecke an einem
    # Abgang ohne Plan (kind "exit") und kommt sie aus einem Plan, dessen Anschlüsse nicht im Regel-Gleisabstand liegen
    # (Lücke zwischen zwei Doppelspuren), übernimmt der Abgang die Querlage des Bahnhofs: das Bündel läuft parallel weiter,
    # statt dass jedes Gleis einzeln auf TG zusammenrückt (Trichter). Lage-Option «buendel_andocken» (Standard an).
    _dock = {}
    if L0.get("buendel_andocken", True):
        for n_, e_, o_, eo_ in ((na, ea, nb, eb), (nb, eb, na, ea)):
            a_o = anchor.get((id(eo_), o_))
            if anchor.get((id(e_), n_)) or not a_o or nodes[n_]["kind"] != "exit": continue
            if sum(1 for r_ in routes if n_ in (r_["a"], r_["b"])) > 1: continue        # Abgang mehrerer Strecken: JLANE
            if (id(eo_), o_) in STACK or len(a_o["pts"]) != k or k < 2: continue
            nv_o = np.array([-a_o["v"][1], a_o["v"][0]]); c_ = sorted(float((p - a_o["off"]) @ nv_o) for p in a_o["pts"])
            if max(abs((c_[j + 1] - c_[j]) - TG) for j in range(k - 1)) < 0.5: continue      # schon im Regelabstand
            _dock[n_] = (nv_o, c_)
    _ecken = []          # (Ecke, Punkt auf der Stammstrecke am Abzweig): Verlängerung bis zur Ecke
    def endinfo(n, e, other):
        if n in _dock:          # Bündel docken an (R1b): Abgang in der Querlage des Bahnhofplans
            nv_o, c_ = _dock[n]
            v = pos[other] - pos[n]; u = v / (np.linalg.norm(v) or 1)
            # gerade weiter, wenn die Strecke in Austrittsrichtung liegt: Querachse = Normale des Bahnhofabgangs
            pp_ = [pos[n] + nv_o * c for c in c_]
            return np.mean(pp_, axis=0), u, pp_, True
        a_ = anchor.get((id(e), n))
        if a_:
            pts = [pos[n] + p for p in a_["pts"]]
            if len(pts) < k:      # weniger Abgänge im Spurplan als Streckengleise: quer zur Austrittsrichtung auffächern
                nrm_ = np.array([-a_["v"][1], a_["v"][0]])
                pts = [pos[n] + a_["off"] + nrm_ * (j - (k - 1) / 2) * TG for j in range(k)]
            return pos[n] + STACK.get((id(e), n), a_["off"]), a_["v"], pts[:k], a_["pax"]
        v = pos[other] - pos[n]; v = v / (np.linalg.norm(v) or 1)
        u = max([uvec(0), uvec(180)] if not VERT(n) or nodes[n]["kind"] == "exit" and False else [uvec(90), uvec(270)], key=lambda q: q @ v) \
            if nodes[n]["kind"] == "junction" else max([uvec(0), uvec(90), uvec(180), uvec(270)], key=lambda q: q @ v - (0.35 if abs(q[1]) > 0.5 else 0))
        if AUTO:          # automatische Lage: Abzweig/Abgang zeigt gerade auf das andere Ende (keine Haken)
            u = v / (np.linalg.norm(v) or 1)
            _ao = anchor.get((id(eb if n == na else ea), other))
            if _ao and nodes[n]["kind"] == "exit" and float(np.linalg.norm(_ao["v"])) > 0 and sum(1 for r_ in routes if n in (r_["a"], r_["b"])) == 1:
                # ein flacher Knick statt drei (REGELN 4.5, 26.12.2026, Samedan – Pontresina): liegt der Planrand weniger als einen Gleisabstand
                # neben der Rasterrichtung (<= 32°) hinter dem Bahnhof, rückt er auf sie (vorher drei Knicke für 3 px).
                Pe_ = pos[other] + np.asarray(_ao["off"], float); ve_ = np.asarray(_ao["v"], float) / float(np.linalg.norm(_ao["v"]))
                for w_ in ([uvec(z_) for z_ in DIRS] if n not in RAND_ECKE and turn(ve_, -u) > 8 else []):          # w_: vom Bahnhof weg
                    if not 2 < turn(ve_, w_) <= 32: continue
                    t_, s_ = np.linalg.solve(np.array([ve_, w_]).T, pos[n] - Pe_)
                    if s_ > 4 * CFG["R"] and 0 <= t_ * abs(_cr(ve_, w_)) < TG:
                        pos[n] = pos[n] - ve_ * t_; RAND_ECKE[n] = -w_; break
                if n in RAND_ECKE: u = RAND_ECKE[n]
                # Richtung vom Anschluss des Bahnhofs aus statt von seiner Mitte (REGELN 4.5, RG4 27.12.2026, Lenzburg – Abgang 651: der Anschluss
                # liegt weit neben der Mitte, der Rand 63° neben der Austrittsrichtung; die Strecke lief senkrecht und machte vor dem Rand
                # einen Haken): der Rand dreht auf die nächste Rasterrichtung bis 61°, ein Knick statt drei
                elif turn(ve_, (_dr := (pos[n] - Pe_) / (np.linalg.norm(pos[n] - Pe_) or 1))) > 61 and turn(_dr, -u) > 8:
                    w_ = min((w_ for w_ in DV if 20 < turn(ve_, w_) <= 61), key=lambda w_: turn(w_, _dr), default=None)
                    if w_ is not None and turn(w_, _dr) <= 45:
                        pos[n] = Pe_ + w_ * float(np.linalg.norm(pos[n] - Pe_)); RAND_ECKE[n] = u = -w_
            if _ao and nodes[n]["kind"] == "junction":          # auf den Anschluss des Bahnhofs, nicht auf seine Mitte (L1, Aarburg)
                u = pos[other] + np.asarray(_ao["off"], float) - pos[n]; u = u / (np.linalg.norm(u) or 1)
                # ein Knick statt zwei: die durchgehende Doppelspur läuft auf ihrer Achse weiter, bis sie die Austrittsrichtung des
                # Nachbarbahnhofs trifft (Rothrist – Aarburg), wenn beidseits Platz für die Ausrundung bleibt
                d_ = np.array([0.0, 1.0]) if VERT(n) else np.array([1.0, 0.0]); d_ = d_ if float(d_ @ u) >= 0 else -d_
                Pp_ = pos[other] + np.asarray(_ao["off"], float); vp_ = np.asarray(_ao["v"], float); vp_ = vp_ / (np.linalg.norm(vp_) or 1)
                M_ = np.array([d_, -vp_]).T
                if k >= 2 and 2 < turn(d_, u) and 8 < turn(d_, -vp_) <= 62 and abs(float(np.linalg.det(M_))) > 1e-3:
                    t_, w_ = np.linalg.solve(M_, Pp_ - pos[n])
                    if min(t_, w_) > 1.5 * CFG["R"] + TG: u = d_
        nv_ = np.array([1.0, 0.0]) if VERT(n) or (nodes[n]["kind"] != "junction" and abs(u[0]) <= 0.5) else np.array([0.0, 1.0])
        lanes = JLANE.get((n, id(r)))
        if lanes is None: lanes = [j - (k - 1) / 2 for j in range(k)]
        # R1 (9.11.2026, Prüfstand Q bei ±60°): Gleise einer schrägen Strecke liegen am Abgang auf der Achse nv_, aber
        # quer zur Strecke im Gleisabstand TG -> Schritt auf der Achse TG / |nv_ · Normale|; waagrecht/senkrecht unverändert
        # R1a (9.11.): nicht an Abzweigknoten (junction) – dort müssen die Gleise auf den Gleisen der durchgehenden Strecke
        # ankommen (Aarburg: Verbindung Richtung Rothrist hing sonst ½ Ebene neben dem Streckengleis, G7)
        _nq = abs(float(nv_ @ np.array([-u[1], u[0]])))
        _tg = TG / _nq if 0.3 < _nq < 0.999 and nodes[n]["kind"] != "junction" else TG
        pp_ = [pos[n] + nv_ * o * _tg for o in lanes[:k]]
        # Doppelspur biegt am Abzweig ab (REGELN 2.7, L1 24.12.2026, Rothrist West – Linie 400 geht fast rechtwinklig weg): der Knick
        # liegt auf der Winkelhalbierenden, das äussere Gleis läuft ein Stück weiter geradeaus. Vorher begannen beide Gleise auf
        # derselben Querlinie und lagen auf dem Ast aufeinander.
        if AUTO and nodes[n]["kind"] == "junction" and len(pp_) == k >= 2:
            d_ = np.array([nv_[1], nv_[0]]); d_ = d_ if float(d_ @ u) >= 0 else -d_
            if turn(d_, u) > 30:
                Nd_, Nu_ = np.array([-d_[1], d_[0]]), np.array([-u[1], u[0]])
                w_ = [float((p_ - pos[n]) @ Nd_) * float(Nu_ @ d_) / (1 + float(Nd_ @ Nu_)) for p_ in pp_]
                ek_ = [p_ + d_ * (x_ - min(w_) + 1.5 * CFG["R"]) for p_, x_ in zip(pp_, w_)]
                _ecken.extend((e_, p_) for e_, p_ in zip(ek_, pp_) if np.linalg.norm(e_ - p_) > 0.5)
                return np.mean(ek_, axis=0), u, ek_, True
        return np.mean(pp_, axis=0), u, pp_ + [pos[n] + nv_ * lanes[-1] * _tg] * max(0, k - len(lanes)), True
    A, va, pa, xa = endinfo(na, ea, nb); B, vb, pb, xb = endinfo(nb, eb, na)
    core = connector(A, va, B, vb, direkt=bool(nodes[na]["inset"] and nodes[nb]["inset"]))   # direkte Gerade nur zwischen zwei Plänen
    # R1b: ungleich verteiltes Bündel zwischen zwei Plänen gegenüber (nach F11b): laufen einige Gleise ohne Versatz durch,
    # folgt die Achse ihnen gerade (nicht Kastenmitte zu Kastenmitte, sonst kippt das ganze Bündel leicht schräg); nur die
    # übrigen Gleise versetzen sich gemeinsam.
    _bund = False
    if L0.get("buendel_andocken", True) and anchor.get((id(ea), na)) and anchor.get((id(eb), nb)) and len(pa) == len(pb) >= 2 \
            and float(va @ vb) < -0.995 and float((B - A) @ va) > 0:
        _nr = np.array([-va[1], va[0]])
        _lt = [y - x for x, y in zip(sorted(float(p @ _nr) for p in pa), sorted(float(p @ _nr) for p in pb))]
        if min(abs(x) for x in _lt) < 0.3 and max(abs(x) for x in _lt) > 0.3:
            core = [A, A + va * float((B - A) @ va)]; _bund = True
    # REGELN 2.7 (F4a, 26.11.2026, Hinweis qzk1 Giesshübel–Selnau, Saalsporthalle): knickt die Strecke direkt am Anschluss (Gerade
    # von Port zu Port, Knick zwischen letzter Richtung und Portrichtung), war der Knick nicht Teil der Achse – alle Gleise knickten
    # auf derselben Querlinie, die Doppelspur lief schräg zusammen (10 -> 6 px). Jetzt bekommt die Achse dort einen Eckpunkt kurz vor
    # dem Anschluss, so dass jedes Gleis im eigenen Abstand um die Ecke geht (Gehrung in track_line). Lage-Option «port_knick_parallel».
    if L0.get("port_knick_parallel", True) and len(core) >= 2 and max(len(pa), len(pb)) >= 2:
        def _pk(c0, c1, v_, pp_):
            d_ = c1 - c0; L_ = float(np.linalg.norm(d_))
            if L_ < 1: return None
            th = turn(v_, d_ / L_)
            if not L0.get("schraeg_max", 8) < th < 89: return None     # bis 8° gilt die schräge Gerade (REGELN 4.5), Abstand ändert sich kaum
            nv_ = np.array([-v_[1], v_[0]])                  # Querlage der Gleise am Anschluss (tatsächlich, nicht Regelabstand)
            hb_ = max([abs(float((np.array(q_, float) - c0) @ nv_)) for q_ in pp_] + [(k - 1) / 2 * TG])
            m_ = hb_ * math.tan(math.radians(th / 2)) + CFG["R"]   # auch das innere Gleis knickt vor dem Anschluss, mit Ausrundung
            return c0 + v_ * m_ if m_ < 0.4 * L_ else None
        _ka = _pk(np.array(core[0], float), np.array(core[1], float), va, pa)
        if _ka is not None: core = [core[0], _ka] + list(core[1:])
        _kb = _pk(np.array(core[-1], float), np.array(core[-2], float), vb, pb)
        if _kb is not None: core = list(core[:-1]) + [_kb, core[-1]]
        # Abstand zur Strecke nebenan (REGELN 2.7, RG4 27.12.2026, Brugg 640 neben 647): biegen zwei Strecken, die am Anschluss desselben
        # Bahnhofs nebeneinander liegen, zur selben Seite ab, lief die äussere quer über die innere. Sie läuft jetzt so weit gerade
        # weiter, bis ihre Schräge im Gleisabstand neben der inneren liegt.
        def _vor(n_, e_, C_, v_, pp_, c_):
            """So viele px fehlen dem ersten Knick der Achse c_ (ab dem Anschluss C_ in Richtung v_) bis zum Gleisabstand"""
            if not (AUTO and anchor.get((id(e_), n_))): return 0.0
            v_ = v_ / (np.linalg.norm(v_) or 1); m_ = th_ = 0.0
            for p_, q_ in zip(c_, c_[1:]):
                d_ = (np.asarray(q_, float) - p_) / (np.linalg.norm(np.asarray(q_, float) - p_) or 1); th_ = turn(v_, d_)
                if th_ > 8 and np.linalg.norm(np.asarray(q_, float) - p_) > 1: m_ = float((np.asarray(p_, float) - C_) @ v_); break
            if not 20 < th_ <= 75: return 0.0
            s_ = np.array([-v_[1], v_[0]]); s_ = s_ if float(d_ @ s_) > 0 else -s_; fehlt = 0.0          # s_: Seite, zu der die Strecke abbiegt
            o_ = max(float((np.asarray(p_, float) - C_) @ s_) for p_ in pp_); ecke = m_ - o_ * math.tan(math.radians(th_ / 2))
            for r2_ in routes:
                e2_ = r2_["first"] if r2_["a"] == n_ else r2_["last"] if r2_["b"] == n_ else None
                b_ = anchor.get((id(e2_), n_)) if e2_ is not None and r2_ is not r and not r2_.get("_vor") else None
                if not b_ or float(np.asarray(b_["v"], float) @ v_) < 0.99 * float(np.linalg.norm(b_["v"])): continue
                if not any(0 < float((pos[n_] + p_ - C_) @ s_) - o_ < 1.6 * TG for p_ in b_["pts"]): continue      # liegt am Anschluss gleich daneben
                r["_vor"] = True
                try: g2_ = route_geom(r2_)
                finally: r.pop("_vor", None)
                for l_ in g2_["lines"]:
                    l_ = [np.asarray(p_, float) for p_ in (l_ if r2_["a"] == n_ else l_[::-1])]; q_ = float((l_[0] - C_) @ s_) - o_
                    if not 0 < q_ < 1.6 * TG: continue
                    w_ = next((p_ for p_, z_ in zip(l_, l_[1:]) if np.linalg.norm(z_ - p_) > 1 and turn(v_, (z_ - p_) / np.linalg.norm(z_ - p_)) > 8 and float((z_ - p_) @ s_) > 0), None)
                    if w_ is not None: fehlt = max(fehlt, float((w_ - C_) @ v_) + (TG - q_ * math.cos(math.radians(th_))) / math.sin(math.radians(th_)) - ecke)
            return fehlt
        for ende_ in (0, 1):
            n_, e_, C_, v_, pp_ = ((na, ea, A, va, pa), (nb, eb, B, vb, pb))[ende_]
            f_ = _vor(n_, e_, C_, np.asarray(v_, float), pp_, core if not ende_ else core[::-1])
            if not 1 < f_ < 6 * TG: continue
            C2_ = C_ + np.asarray(v_, float) / (np.linalg.norm(v_) or 1) * f_
            c2_ = connector(C2_, va, B, vb) if not ende_ else connector(A, va, C2_, vb)[::-1]
            k2_ = _pk(np.array(c2_[0], float), np.array(c2_[1], float), v_, [np.asarray(p_, float) + C2_ - C_ for p_ in pp_])
            c2_ = [C_] + ([k2_] if k2_ is not None else [c2_[0]]) + list(c2_[1:])
            core = c2_ if not ende_ else c2_[::-1]
            print(f"  REGELN 2.7: {nodes[na]['name']}–{nodes[nb]['name']} biegt {f_:.0f} px später ab (Strecke nebenan, {nodes[n_]['name']})")
    if os.environ.get("CDBG") and os.environ["CDBG"] in (nodes[na]["name"], nodes[nb]["name"]): print("CORE", nodes[na]["name"], nodes[nb]["name"], A.round(1), va.round(2), B.round(1), vb.round(2), [np.round(c_, 1).tolist() for c_ in core])
    col, w = (G, 2.4) if (xa and xb) else (BK, 1.3)
    offs = [(j - (k - 1) / 2) * TG for j in range(k)]
    # Querreihenfolge an beiden Enden relativ zur ersten/letzten Teilstrecke
    d0 = core[1] - core[0]; d0 = d0 / (np.linalg.norm(d0) or 1); n0 = np.array([-d0[1], d0[0]])
    d1 = core[-1] - core[-2]; d1 = d1 / (np.linalg.norm(d1) or 1); n1 = np.array([-d1[1], d1[0]])
    pa = sorted(pa, key=lambda p: float((p - A) @ n0)); pb = sorted(pb, key=lambda p: float((p - B) @ n1))
    from shapely.geometry import LineString as _LSx
    def _lines(pa_, pb_):
        _fr = any({nodes[na]["name"], nodes[nb]["name"]} == set(x.split("|")) for x in L0.get("frueh", []))
        # R1b: angedockte Bündel behalten ihre Querlage (Spur = Lage am Anfang quer zur Achse), sonst gleichmässig TG
        _o = [float((pa_[j] - core[0]) @ n0) for j in range(len(offs))] if (_dock or _bund) else offs
        return [track_line(core, pa_[j], pb_[j], o, defer_s=(id(ea), na) not in STACK and not _fr, defer_e=(id(eb), nb) not in STACK and not _fr) for j, o in enumerate(_o)]
    def _cross(ls):
        G_ = [_LSx([tuple(p) for p in l]) for l in ls]
        # auch aufeinanderliegende Gleise zählen (V4c 21.11.: Concise – Onnens lagen 14 px aufeinander, crosses() = False; G0 GG)
        return sum(1 for i in range(len(G_)) for j in range(i + 1, len(G_))
                   if G_[i].crosses(G_[j]) or G_[i].intersection(G_[j].buffer(0.5)).length > 6)
    # Paarung nach Strang (3.11.2026): tragen beide Enden dieselben Strang-Nummern, verbindet jedes Gleis seinen Partner
    # (nicht oberstes mit oberstem). Kreuzen sich die Gleise dabei, liegen die Stränge in den beiden Plänen verschieden
    # (Gleissprung ohne Weiche) -> Befund T2.
    def _sm(n, e):
        a_ = anchor.get((id(e), n))
        if not a_ or not a_.get("strang") or None in a_["strang"]: return None
        return {tuple(np.round(pos[n] + p, 3)): s_ for p, s_ in zip(a_["pts"], a_["strang"])}
    sa_, sb_ = _sm(na, ea), _sm(nb, eb)
    _paare = [(pa, pb), (pa, pb[::-1]), (pa[::-1], pb), (pa[::-1], pb[::-1])]
    if sa_ and sb_ and len(sa_) == len(pa) == len(pb) == len(sb_) and set(sa_.values()) == set(sb_.values()):
        _q = {s_: p for p in pb for t_, s_ in sb_.items() if np.allclose(t_, np.round(p, 3))}
        pb_s = [_q.get(sa_.get(tuple(np.round(p, 3)))) for p in pa]
        if all(x is not None for x in pb_s): _paare = [(pa, pb_s)]; r["_strangpaar"] = True
    best_ = None
    for pa_, pb_ in _paare:
        if True:
            ls = _lines(pa_, pb_); sc = (_cross(ls), sum(_LSx([tuple(p) for p in l]).length for l in ls))
            if best_ is None or sc < best_[0]: best_ = (sc, ls)
    _mn = _mit_nebengleisen(r, best_[1], va, vb)       # REGELN 2.7: Strecke knickt parallel zu ihren Nebengleisen
    if _mn is not None:
        best_ = (best_[0], _mn); r["_mit_nb"] = True
        if k == 1: core = [np.asarray(p_, float) for p_ in _mn[0]]
    # REGELN 4.16 (R5c): Zulauf seitlicher Abgänge – das Gleis beginnt am seitlichen Abgang und läuft in dessen Richtung bis auf
    # seine Spur neben dem Bündel, dann weiter wie die übrigen Gleise
    for n_, e_, fe_ in ((na, ea, 0), (nb, eb, -1)):
        a_ = anchor.get((id(e_), n_))
        if not a_ or not a_.get("zu"): continue
        for z_ in a_["zu"]:
            F_ = pos[n_] + z_["pt"]; SP_ = pos[n_] + z_["sp"]; vs_ = z_["vs"]
            for l in best_[1]:
                if float(np.linalg.norm(np.asarray(l[fe_], float) - F_)) > 0.05: continue
                l_ = list(l) if fe_ == 0 else list(l)[::-1]
                d_ = np.asarray(l_[1], float) - F_; d_ = d_ / (np.linalg.norm(d_) or 1)      # Richtung der Spur ab der Front
                M_ = np.array([vs_, -d_]).T
                try: t_ = np.linalg.solve(M_, F_ - SP_)
                except np.linalg.LinAlgError: continue
                Q_ = SP_ + vs_ * t_[0]
                neu_ = [SP_, Q_] + l_[1:] if t_[0] > 0 and t_[1] <= 0 else [SP_] + l_
                neu_ = neu_ if fe_ == 0 else neu_[::-1]
                l[:] = [np.asarray(p_, float) for p_ in neu_]
    for l in best_[1]:          # Verlängerung der Stammstrecke bis zur Ecke am Abzweig
        for e_, p_ in _ecken:
            if np.linalg.norm(np.asarray(l[0], float) - e_) < 0.05: l[:] = [p_] + list(l)
            elif np.linalg.norm(np.asarray(l[-1], float) - e_) < 0.05: l[:] = list(l) + [p_]
    # Gleis ohne Gegenknick (REGELN 4.5, L1 24.12.2026, Olten – Olten Ost, 531 im Bündel der 540): liegt der Anschluss eines Gleises
    # weiter draussen als der Knick des Bündels, lief es zurück auf seine Spur (Haken). Schneiden sich die Geraden der beiden
    # Anschlüsse mit Platz für die Ausrundung, hat das Gleis genau diesen einen Knick – wenn dabei keine neue Kreuzung entsteht.
    if anchor.get((id(ea), na)) and anchor.get((id(eb), nb)) and turn(va, -vb) > 8:
        def _dreh(l, va, vb):
            ds_ = [va] + [(q - p) / np.linalg.norm(q - p) for p, q in zip(l, l[1:]) if np.linalg.norm(q - p) > 0.5] + [-np.asarray(vb, float)]
            return sum(turn(p, q) for p, q in zip(ds_, ds_[1:]))
        neu_, kn_ = [], 0
        for l in best_[1]:
            l_ = [np.asarray(p_, float) for p_ in l]; neu_.append(l)
            ua_, ub_ = _eigen(na, ea, l_[0], va), _eigen(nb, eb, l_[-1], vb)
            M_ = np.array([ua_, -ub_]).T
            if (_dreh(l_, ua_, ub_) < turn(ua_, -ub_) + 10 and max(turn(ua_, va), turn(ub_, np.asarray(vb, float))) < 5) or abs(np.linalg.det(M_)) < 1e-6: continue
            t_, s_ = np.linalg.solve(M_, l_[-1] - l_[0])
            if min(t_, s_) > 1.5 * CFG["R"]: neu_[-1] = [l_[0], l_[0] + ua_ * t_, l_[-1]]; kn_ += 1
        def _krz(ls):          # Kreuzungen; Gleise mit demselben Endpunkt dürfen aufeinander einmünden
            G_ = [_LSx([tuple(p) for p in l]) for l in ls]; gl_ = lambda p, q: np.linalg.norm(np.asarray(p, float) - np.asarray(q, float)) < 0.5
            return sum(1 for i in range(len(G_)) for j in range(i + 1, len(G_)) if not gl_(ls[i][0], ls[j][0]) and not gl_(ls[i][-1], ls[j][-1])
                       and (G_[i].crosses(G_[j]) or G_[i].intersection(G_[j].buffer(0.5)).length > 6))
        if kn_ and _krz(neu_) <= _krz(best_[1]):
            best_ = (best_[0], neu_); print(f"  Ein Knick statt Haken: {nodes[na]['name']} – {nodes[nb]['name']}, {kn_} Gleise")
    _sp, _nsp = _spitz_teilen(best_[1])
    if _nsp:
        best_ = (best_[0], _sp)
        if k == 1: core = [np.asarray(p_, float) for p_ in _sp[0]]
    def _refs(n, e):
        a_ = anchor.get((id(e), n))
        if not a_ or not a_.get("refs"): return {}
        d_ = {tuple(np.round(pos[n] + p, 3)): rf for p, rf in zip(a_["pts"], a_["refs"])}
        for z_ in a_.get("zu", []):          # R5c: Zulauf beginnt am seitlichen Abgang
            d_[tuple(np.round(pos[n] + z_["sp"], 3))] = d_.get(tuple(np.round(pos[n] + z_["pt"], 3)))
        return d_
    ra, rb = _refs(na, ea), _refs(nb, eb)
    ref_of = [ra.get(tuple(np.round(l[0], 3))) or rb.get(tuple(np.round(l[-1], 3))) for l in best_[1]]
    if os.environ.get("CDBG") and os.environ["CDBG"] in (nodes[na]["name"], nodes[nb]["name"]):
        print("LINES", nodes[na]["name"], nodes[nb]["name"], "pa", [np.round(p, 1).tolist() for p in pa], "pb", [np.round(p, 1).tolist() for p in pb], [[np.round(q, 1).tolist() for q in l] for l in best_[1]])
    return dict(lines=best_[1], nx=best_[0][0], core=core, k=k, col=col, w=w, ref_of=ref_of)

# Spurfolge an Abzweigen: Stammstrecke mit bekannten Gleis-Linien (aus dem Spurplan) auf die Äste verteilen,
# z. B. Rothrist West: 450 / 400 / 400 / 450 -> 450 nimmt die äusseren, 400 (NBS) die mittleren Spuren
for n in [n for n in MAJOR if nodes[n]["kind"] == "junction"]:
    rs = [r for r in routes if n in (r["a"], r["b"])]; ax_ = 1 if VERT(n) else 0
    side = collections.defaultdict(list)
    for r in rs:
        o = r["b"] if r["a"] == n else r["a"]; side[pos[o][ax_] > pos[n][ax_]].append(r)
    for sd, lst in side.items():
        if len(lst) != 1 or len(side.get(not sd, [])) < 2: continue
        tr = lst[0]; g_ = route_geom(tr)
        if not any(g_["ref_of"]): continue
        endpts = [l[-1] if tr["b"] == n else l[0] for l in g_["lines"]]
        q_ = 0 if VERT(n) else 1
        order = sorted(range(len(endpts)), key=lambda j: endpts[j][q_])
        K = len(order); lane_ref = [g_["ref_of"][j] for j in order]
        ok, assign = True, {}
        for br in side[not sd]:
            refs_br = set(f for e in br["edges"] for f in e["refs"])
            ln = [i for i, rf in enumerate(lane_ref) if rf in refs_br and rf is not None]
            if len(ln) != rtracks(br): ok = False; break
            assign[id(br)] = [i - (K - 1) / 2 for i in ln]
        if ok and len({tuple(v) for v in assign.values()}) == len(assign) and not set(sum(assign.values(), [])) ^ set(i - (K - 1) / 2 for i in range(K)):
            JLANE.update({(n, rid): v for rid, v in assign.items()})
            JLANE[(n, id(tr))] = [i - (K - 1) / 2 for i in range(K)]
            print(f"  Spurfolge {nodes[n]['name']} #{n}: " + " | ".join(str(x) for x in lane_ref))
# REGELN 4.16 (R5c, 2.12.2026): ein Abgang ohne Plan, der gerade hinter einem Abzweig liegt, übernimmt die Querlage seiner Gleise
# am Abzweig (Rothrist West: die 400 nimmt am Abzweig #31 die Spuren 3/4 des Bündels – ohne das machte sie vor dem Planrand
# einen Versatz zurück auf die Mitte). Nur bei gerader Strecke (Abgang quer zur Spurachse nicht verschoben), sonst geht der
# Versatz im Knick auf. Lage-Option «abgang_querlage».
if L0.get("abgang_querlage", True):
    for n in [n for n in MAJOR if nodes[n]["kind"] == "exit"]:
        rs_ = [r for r in routes if n in (r["a"], r["b"])]
        if len(rs_) != 1: continue
        r_ = rs_[0]; o_ = r_["b"] if r_["a"] == n else r_["a"]
        if nodes[o_]["kind"] != "junction" or abs(float(np.mean(JLANE.get((n, id(r_)), [0])))) > 0.01: continue
        ln_ = JLANE.get((o_, id(r_)))
        if not ln_ or abs(float(np.mean(ln_))) < 0.01: continue
        u_ = pos[n] - pos[o_]; u_ = u_ / (np.linalg.norm(u_) or 1)
        nv_o = np.array([1.0, 0.0]) if VERT(o_) else np.array([0.0, 1.0])
        if abs(float(u_ @ nv_o)) > 0.02: continue                   # Strecke nicht gerade quer zur Spurachse
        pos[n] = pos[n] + nv_o * float(np.mean(ln_)) * TG
        print(f"  Abgang {nodes[n]['name']} #{n}: Querlage vom Abzweig #{o_} übernommen ({float(np.mean(ln_)) * TG:+.1f} px)")
# Spurwechsel auf freier Strecke (D. Eckenstein 13.10.: "reine Spurwechsel auf der Strecke zeichnen, sind wichtig"):
# OSM-Verbindungen zwischen zwei Streckengleisen, die in keinem Spurplan liegen, als Diagonale im Streckenbündel
XO = collections.defaultdict(list)
# T0 Topologie-Register (29.11.2026, Daniel: «alles nur an einem Ort der Wahrheit»): was netz_lage selbst auf der freien
# Strecke zeichnet (oder weglässt), mit OSM-Ways -> <NAME>_freie_strecke.json; topologie_register.py zählt jede Weiche genau einmal
ZFS = []
def _zfs(art, ways, r_=None, **kw):
    if art in ("spurwechsel", "hand_spurwechsel", "hand_nebengleis", "nebengleis") and len(_ID_LIN) > _ID_ZFS[0] and _ID_LIN[-1].get("w") is None:
        _ID_LIN[-1]["w"] = sorted(int(w_) for w_ in ways); _ID_LIN[-1]["art"] = art
    _ID_ZFS[0] = len(_ID_LIN)
    ZFS.append(dict(art=art, ways=sorted(int(w_) for w_ in ways), a=nodes[r_["a"]]["name"] if r_ else None,
                    b=nodes[r_["b"]]["name"] if r_ else None, **kw))
_OSM_F = L0.get("osm", "region.json")          # OSM-Daten der Region (NE: ne_region.json, 17.10.)
if os.path.exists(_OSM_F):
    _D = json.load(open(_OSM_F))["elements"]
    _lat = [g["lat"] for e in _D if e["type"] == "way" for g in e["geometry"]]; _lon = [g["lon"] for e in _D if e["type"] == "way" for g in e["geometry"]]
    _LAT0, _LON0 = (min(_lat) + max(_lat)) / 2, (min(_lon) + max(_lon)) / 2
    _KX = 111320 * math.cos(math.radians(_LAT0))
    _OV = L0.get("osm_versatz", [0, 0])          # Bezugspunkt der Topologie weicht vom OSM-Ausschnitt ab (NE: Topologie aus kleinerem Ausschnitt)
    _xy = lambda la, lo: ((lo - _LON0) * _KX - _OV[0], (la - _LAT0) * 110540 - _OV[1])
    # TG1 (16.12.2026, HT8b): auch Meterspur (railway=narrow_gauge, MOB/RhB) – vorher fehlten dort Nebengleise und
    # Spurwechsel der freien Strecke ganz; eine Strecke nimmt nur Gleise ihrer Spur (_spur, in _nebengleise)
    _R = [e for e in _D if e["type"] == "way" and e["tags"].get("railway") in ("rail", "narrow_gauge")]
    _P = {n: _xy(g["lat"], g["lon"]) for w_ in _R for n, g in zip(w_["nodes"], w_["geometry"])}
    _main = [w_ for w_ in _R if not w_["tags"].get("service")]
    _inc_R = collections.defaultdict(set)
    for w_ in _R:
        for n_ in w_["nodes"]: _inc_R[n_].add(w_["id"])
    _thru = collections.defaultdict(set)
    for w_ in _main:
        for n_ in w_["nodes"]: _thru[n_].add(w_["id"])
    _drawn = set()
    for n_ in nodes:
        if nodes[n_].get("inset"): _drawn |= set(PORTS[n_].get("ways", []))
    # T0 (29.11.2026): eine Wahrheit je Weiche – was ein Bahnhofplan zeichnet (Netzmodell bzw. Ways des Plans), zeichnet die
    # freie Strecke nicht nochmals (Neuchâtel–Vauseyon: Spurwechsel im Plan Vauseyon und auf der Strecke, Hinweis u8yd)
    import topologie_orte as _TO
    _SWN = {e["id"] for e in _D if e["type"] == "node" and e.get("tags", {}).get("railway") == "switch"}
    _ANW = {e["id"]: e["tags"]["anschluss"] for e in _D if e["type"] == "node" and e.get("tags", {}).get("anschluss")}   # region_vorbereiten.py: «weiter»/«ende»
    # «weiter» gilt nur, solange das Gleis dahinter fehlt: hat eine Erweiterung es dazugeholt, ist die Anlage ganz bekannt und endet mit
    # Prellbock (Aarberg – Lyss, Cugy – Estavayer; Pins 5b6e, ltyi, 1.1.2027, REGELN 4.7)
    _anw_n = collections.Counter(n_ for w_ in _D if w_["type"] == "way" and w_.get("tags", {}).get("railway") in ("rail", "narrow_gauge") for i_, n_ in enumerate(w_["nodes"]) for _ in range(1 if i_ in (0, len(w_["nodes"]) - 1) else 2))
    _ANW = {n_: v_ for n_, v_ in _ANW.items() if v_ != "weiter" or _anw_n[n_] < 2}
    _OWN = set(_TO.alle_plan_weichen(".", sorted({nodes[n_]["inset"].replace("_regional", "") for n_ in nodes if nodes[n_].get("inset")}),
                                     _TO.inzidenz([w_ for w_ in _D if w_["type"] == "way"]), _SWN,
                                     ways=[w_ for w_ in _D if w_["type"] == "way"]))

    _mainpts = np.array([_P[n_] for w_ in _main for n_ in w_["nodes"]])
    def _route_poly(r):
        pts = []
        for i_, e in enumerate(r["edges"]):
            g = [tuple(p) for p in e["geom"]]
            n0 = r["seq"][i_]
            if math.dist(g[-1], (nodes[n0]["x"], nodes[n0]["y"])) < math.dist(g[0], (nodes[n0]["x"], nodes[n0]["y"])): g = g[::-1]
            pts += g if not pts else g[1:]
        return np.array(pts, float)
    _RP = {id(r): _route_poly(r) for r in routes if r["tracks"] >= 2}
    _RPT = {id(r): _route_poly(r) for r in routes}
    from shapely.geometry import LineString as _LSg, Point as _Ptg
    _RL = {k_: _LSg(v_) for k_, v_ in _RP.items() if len(v_) > 1}
    _FEN0 = _fenster_xy(_xy); _SPR = {}
    def _spreizung(r, linie):
        """Anlagen der freien Strecke, die im Plan dichter als ANLAGE_PX lägen, rücken in OSM-Reihenfolge auseinander (REGELN 4.7,
        25.12.2026, Hägendorf – Egerkingen: drei Spurwechsel und drei Anschlüsse, fünf davon auf 400 m). Gibt zwei Listen: Lage in m
        längs der Strecke nach OSM und gedehnt; reicht der Abstand schon, sind sie gleich."""
        if id(r) in _SPR: return _SPR[id(r)]
        G = _LSg(_RPT[id(r)]); L = G.length; _SPR[id(r)] = ([0.0, L], [0.0, L])
        frei = [s_ for s_ in np.arange(0, L, 10.0) if _FEN0 is None or not _FEN0.contains(G.interpolate(s_))]
        if len(frei) < 3: return _SPR[id(r)]
        sA, sB = min(frei), max(frei); W = {w_["id"]: w_ for w_ in _R}
        rf = {f_ for e_ in r["edges"] for f_ in e_["refs"] if f_}
        haupt = {w_["id"] for w_ in _main if len(w_["nodes"]) > 1 and not (rf and w_["tags"].get("ref") and not rf & set(re.split(r"[;,/ ]+", w_["tags"]["ref"])))
                 and _LSg([_P[n_] for n_ in w_["nodes"]]).distance(G) < 15}
        hn = {n_ for i_ in haupt for n_ in W[i_]["nodes"] if n_ in _SWN and G.distance(_Ptg(_P[n_])) < 40 and not _FEN0.contains(_Ptg(_P[n_]))} if _FEN0 is not None else set()
        ges = set(); mitte = []
        for n0 in sorted(hn):
            for w0 in sorted(_inc_R[n0]):
                if w0 in ges or not W[w0]["tags"].get("service"): continue
                c_, todo = set(), [w0]
                while todo:
                    x_ = todo.pop()
                    if x_ in c_: continue
                    c_.add(x_); todo += [y_ for n_ in W[x_]["nodes"] for y_ in _inc_R[n_] if W[y_]["tags"].get("service") and y_ not in c_]
                ges |= c_
                if any(n_ in _SWN and n_ not in _ANW and _inc_R[n_] == {x_} for x_ in c_ for n_ in (W[x_]["nodes"][0], W[x_]["nodes"][-1])): continue     # «unsicher», nicht gezeichnet
                mitte.append(float(np.mean([G.project(_Ptg(_P[n_])) for n_ in {n_ for x_ in c_ for n_ in W[x_]["nodes"]} & hn])))
        mitte = sorted(m_ for m_ in mitte if sA < m_ < sB)
        px = float(np.sum(np.hypot(*np.diff(np.asarray(linie, float), axis=0).T))) or 1
        ab = min(ANLAGE_PX, 0.95 * px / (len(mitte) + 1)) * (sB - sA) / px
        if len(mitte) < 2 or min(np.diff(mitte)) >= ab: _SPR[id(r)] = ([sA, sB], [sA, sB]); return _SPR[id(r)]
        z_ = list(mitte)
        for _ in range(400):
            z_[0] = max(z_[0], sA + 0.6 * ab); z_[-1] = min(z_[-1], sB - 0.6 * ab)
            for k_ in range(len(z_) - 1):
                d_ = ab - (z_[k_ + 1] - z_[k_])
                if d_ > 0: z_[k_] -= d_ / 2; z_[k_ + 1] += d_ / 2
        _SPR[id(r)] = ([sA] + mitte + [sB], [sA] + z_ + [sB]); return _SPR[id(r)]
    for w_ in _R:
        t_ = w_["tags"]
        if w_["id"] in _drawn or (t_.get("usage") == "main" and not t_.get("service")): continue
        a_, b_ = w_["nodes"][0], w_["nodes"][-1]
        if a_ in _OWN or b_ in _OWN: continue          # T0: Weiche liegt in einem Bahnhofplan und wird dort gezeichnet (geteilte Spurwechsel nicht, T0b)
        if not (_thru.get(a_) and _thru.get(b_)) or not (_thru[a_] ^ _thru[b_] or len(_thru[a_] | _thru[b_]) >= 2): continue
        if _thru[a_] == _thru[b_]: continue
        L_ = sum(math.dist(_P[u], _P[v]) for u, v in zip(w_["nodes"], w_["nodes"][1:]))
        if L_ > 300 or L_ < 20: continue
        m_ = _Ptg(((_P[a_][0] + _P[b_][0]) / 2, (_P[a_][1] + _P[b_][1]) / 2))
        best = min(((ln.distance(m_), rid) for rid, ln in _RL.items()), default=None)
        if not best or best[0] > 40: continue
        ln = _RL[best[1]]; sa, sb = ln.project(_Ptg(_P[a_])), ln.project(_Ptg(_P[b_]))
        sm = (sa + sb) / 2
        p0, p1 = ln.interpolate(max(sm - 10, 0)), ln.interpolate(min(sm + 10, ln.length))
        dv = np.array([p1.x - p0.x, p1.y - p0.y]); dv = dv / (np.linalg.norm(dv) or 1); cpt = np.array(ln.interpolate(sm).coords[0])
        lat_ = lambda q: float(dv[0] * (q[1] - cpt[1]) - dv[1] * (q[0] - cpt[0]))       # links der Richtung positiv
        near = _mainpts[np.hypot(*(_mainpts - cpt).T) < 120]
        offs_ = sorted(lat_(q) for q in near)
        cl = []
        for o_ in offs_:
            if cl and o_ - cl[-1][-1] < 2.2: cl[-1].append(o_)
            else: cl.append([o_])
        lanes_ = [float(np.mean(c_)) for c_ in cl if len(c_) >= 2]
        if len(lanes_) < 2: continue
        la_ = min(range(len(lanes_)), key=lambda i_: abs(lanes_[i_] - lat_(_P[a_])))
        lb_ = min(range(len(lanes_)), key=lambda i_: abs(lanes_[i_] - lat_(_P[b_])))
        if la_ == lb_: continue
        XO[best[1]].append(dict(t=sm / ln.length, sa=sa, sb=sb, la=la_, lb=lb_, n=len(lanes_), way=w_["id"]))
    print(f"  Spurwechsel auf freier Strecke: {sum(len(v) for v in XO.values())}")
    # Tunnel auf freier Strecke (Hinweis Hauenstein 15.10.: "Tunnelportal mitnehmen"): Anteile der Strecke im Tunnel
    TUN = collections.defaultdict(list); _TUN_K = {}
    _tw = collections.defaultdict(set)                 # Knoten -> Tunnel ja/nein der Streckengleise, die dort enden/beginnen
    for w_ in _R:
        if w_["tags"].get("service") or len(w_["nodes"]) < 2: continue
        t_ = w_["tags"].get("tunnel") in ("yes", "building_passage")
        for n_ in (w_["nodes"][0], w_["nodes"][-1]): _tw[n_].add(t_)
    _PORTALE_OSM = [_P[n_] for n_, v_ in _tw.items() if v_ == {True, False} and n_ in _P]
    # Portalbreite aus OSM (6.11.2026, Hinweis gx6s, Vereina Süd: Streckengleis und zwei Nebengleise verlassen den Tunnel):
    # Gleisenden mit Tunnelwechsel inkl. Nebengleise, zu Portalen zusammengefasst (Kette < 60 m)
    _twa = collections.defaultdict(set)
    for w_ in _R:
        if len(w_["nodes"]) < 2: continue
        t_ = w_["tags"].get("tunnel") in ("yes", "building_passage")
        for n_ in (w_["nodes"][0], w_["nodes"][-1]): _twa[n_].add(t_)
    _PA = [_P[n_] for n_, v_ in _twa.items() if v_ == {True, False} and n_ in _P]
    def _gleise_am_portal(q_):
        if not _PA: return 0
        i0_ = min(range(len(_PA)), key=lambda i_: math.dist(_PA[i_], (q_.x, q_.y)))
        if math.dist(_PA[i0_], (q_.x, q_.y)) > 150: return 0
        cl_, neu_ = {i0_}, [i0_]
        while neu_:
            j_ = neu_.pop()
            for i_ in range(len(_PA)):
                if i_ not in cl_ and math.dist(_PA[i_], _PA[j_]) < 60: cl_.add(i_); neu_.append(i_)
        return len(cl_)
    _RLT = {k_: _LSg(v_) for k_, v_ in _RPT.items() if len(v_) > 1}
    # Tunnel gehört zu seiner Linie (REGELN 2.5, T0 19.12.2026, Eppenberg 64hb/8tuh): bisher reichte «beide Enden ≤ 60 m»;
    # in Viergleiskorridoren bekamen so beide Strecken die Tunnel der anderen (Tunnel Aarau West der 650 auch auf der 540,
    # Unterquerung der 540 auch am Eppenberg der 650). Trägt der Tunnel-Way eine Liniennummer (OSM ref) und kennt die Strecke
    # Liniennummern, zählt er nur für Strecken mit dieser Nummer; ohne Nummer wie bisher.
    _RREF = {id(r_): {str(f_) for e_ in r_["edges"] for f_ in (e_.get("refs") or [])} for r_ in routes}
    _RWAY = {id(r_): {w_ for e_ in r_["edges"] for w_ in e_.get("ways", ())} if all(e_.get("ways") for e_ in r_["edges"]) else set() for r_ in routes}
    def _tunnel_hier(w_, rid_):
        ref_ = {x_.strip() for x_ in str(w_["tags"].get("ref", "")).split(";") if x_.strip()}
        return not ref_ or not _RREF.get(rid_) or bool(ref_ & _RREF[rid_])
    for rid, ln in _RLT.items():
        iv = []
        for w_ in _R:
            if w_["tags"].get("tunnel") not in ("yes", "building_passage") or w_["tags"].get("service"): continue
            ps_ = [_P[n_] for n_ in w_["nodes"]]
            if len(ps_) < 2 or max(ln.distance(_Ptg(q)) for q in (ps_[0], ps_[-1])) > 60: continue
            if not _tunnel_hier(w_, rid): continue
            if _RWAY.get(rid) and w_["id"] not in _RWAY[rid]: continue      # Tunnel im Bahnhof (Biel Gl. 11): sein Portal liegt vor der letzten Weiche des Bahnhofplans, nicht auf der Strecke
            a_, b_ = sorted((ln.project(_Ptg(ps_[0])), ln.project(_Ptg(ps_[-1]))))
            iv.append([a_, b_, w_["id"], w_["id"]])
            if os.environ.get("TUNDBG"): print("  tw", w_["id"], w_["tags"].get("name"), w_["tags"].get("tunnel:name"), round(b_ - a_), round(a_))
        iv.sort(); mg = []
        for a_, b_, wa_, wb_ in iv:
            if mg and a_ < mg[-1][1] + 80:
                if b_ > mg[-1][1]: mg[-1][1] = b_; mg[-1][3] = wb_
            else: mg.append([a_, b_, wa_, wb_])
        # Portal nur, wo der Tunnel in OSM wirklich endet (3.11.2026, Vereinatunnel: «nur drei Portale – Selfranga,
        # Sagliains und vor dem Einmünden Richtung Susch»): Tunnel-Streckengleis trifft ein Gleis ohne Tunnel. Endet das
        # Tunnelstück nur am Bahnhofsplan (Betriebspunkt im Tunnel), kein Portal.
        def _echt(t_):
            q_ = ln.interpolate(t_); return any(math.dist((q_.x, q_.y), pp_) < 150 for pp_ in _PORTALE_OSM)
        # kurze Stücke (< 400 m) nur, wenn sie Fortsetzung eines Tunnels aus dem Bahnhof sind (914 Sagliains Sasslatsch –
        # Sasslatsch: Portal vor dem Einmünden in die Linie nach Susch)
        # Länge aus OSM, nicht als Projektion auf die Strecke (24.12.2026); kurze Tunnel mit zwei Portalen nur, wenn ein Bahnhofplan
        # das eine zeichnet («jedes Portal hat ein Gegenstück», Valmont 390 m) – _TUN_K, geprüft beim Zeichnen
        _TUN_K[rid] = [(a_ / ln.length, b_ / ln.length, wa_, wb_) for a_, b_, wa_, wb_ in mg if 60 < b_ - a_ <= 400 and _echt(a_) and _echt(b_)]
        TUN[rid] = [((a_ / ln.length) if _echt(a_) else -1.0, (b_ / ln.length) if _echt(b_) else 2.0, wa_, wb_)
                    for a_, b_, wa_, wb_ in mg if b_ - a_ > 400 or (b_ - a_ > 60 and (_echt(a_) != _echt(b_)))]
        for a_, b_, *_ in mg:
            for t_ in (a_, b_):
                if _echt(t_): _PORTAL_K[(rid, round(t_ / ln.length, 5))] = _gleise_am_portal(ln.interpolate(t_))
        if os.environ.get("TUNDBG") and TUN[rid]: print("TUN", rid, [(round(a_), round(b_), round(ln.length), wa_, wb_) for a_, b_, wa_, wb_ in mg if b_ - a_ > 400])
    print(f"  Tunnel auf freier Strecke: {sum(len(v) for v in TUN.values())}")
    if os.environ.get("TUNDBG"):
        for r_ in routes:
            if TUN.get(id(r_)): print("TUN", nodes[r_["a"]]["name"], nodes[r_["b"]]["name"], [(round(a,3),round(b,3)) for a,b,*_ in TUN[id(r_)]], round(_RLT[id(r_)].length))
XO_N = [0]
XO_T = {}
_ORD_F = collections.defaultdict(list)     # je Strecke: beide Enden (Lage in OSM in m, gezeichneter Ort) der Spurwechsel und Nebengleise
_PORTAL_O = {}                             # Nummer in _PORTAL_Q -> (Strecke, Lage in OSM in m)
def _at(l, t_):
    """Punkt auf Polylinie l bei Anteil t_ der Länge"""
    l = np.asarray(l, float); seg_ = np.hypot(*np.diff(l, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg_)])
    s_ = t_ * cum[-1]; i_ = min(max(int(np.searchsorted(cum, s_) - 1), 0), len(seg_) - 1)
    f_ = (s_ - cum[i_]) / (seg_[i_] or 1); return l[i_] + (l[i_ + 1] - l[i_]) * f_, (l[i_ + 1] - l[i_]) / (seg_[i_] or 1)
_STW = {}
def ST_WAYS(n):
    if not nodes[n].get("inset"): return set()
    k_ = nodes[n]["inset"]
    if k_ not in _STW:
        f_ = k_.replace("_regional", "") + ".json"
        try: _STW[k_] = {e["id"] for e in json.load(open(f_))["elements"] if e.get("type") == "way"}
        except Exception: _STW[k_] = set()
    return _STW[k_]
_PK = {}
def _ganz_im_plan(n, w):
    """beide Endknoten des Ways w liegen unter den gezeichneten Knoten des Bahnhofplans am Knoten n"""
    k_ = nodes[n].get("inset")
    if not k_ or w is None or w not in ST_WAYS(n): return False
    if k_ not in _PK:
        try: _PK[k_] = set(json.load(open(f"{k_.replace('_regional', '')}_ports.json")).get("knoten", []))
        except Exception: _PK[k_] = set()
    wn_ = next((w_["nodes"] for w_ in _R if w_["id"] == w), None)
    return bool(wn_) and wn_[0] in _PK[k_] and wn_[-1] in _PK[k_]
_PPN = {}
def _portal_im_plan(n, w):
    """Der Bahnhofplan am Knoten n hat am Ende des Tunnel-Ways w ein Portal gezeichnet (ports.json «portale», REGELN 2.5)."""
    k_ = nodes[n].get("inset")
    if not k_ or w is None: return False
    if k_ not in _PPN:
        _PPN[k_] = set()
        for f_ in (f"{k_}_ports.json", f"{k_.replace('_regional', '')}_ports.json"):
            try: _PPN[k_] = set(json.load(open(f_)).get("portale", [])); break
            except Exception: pass
    wn_ = next((w_["nodes"] for w_ in _R if w_["id"] == w), None)
    return bool(wn_) and bool({wn_[0], wn_[-1]} & _PPN[k_])
def _hat_portale(n):
    k_ = nodes[n].get("inset")
    if not k_: return False
    for f_ in (f"{k_}_override.json", f"{k_.replace('_regional', '')}_override.json"):
        try: return bool(json.load(open(f_)).get("portale"))
        except Exception: pass
    return False
# REGELN 4.12 (23.11.2026, Daniel zu vpkw Muntelier: «weniger Knicke vor festem Winkel»): kommt eine Strecke schräg an einen
# seitlichen Abzweig eines Spurplans, bekommt im Regionalplan diese eine Weiche den Winkel der Strecke (ausgerundet, 20–75°)
# statt Stummel unter 60° plus Knick – auch kein Knick beim Nachbarbahnhof: die Lage (lage_auto) rechnet die Strecke ab der
# Weiche statt ab dem Stummelende. Nur «einfache Situation»: ein Gleis, Stummel = eine Weiche ab einem geraden Gleis, kein
# anderes Gleis des Plans im neuen Weg. Der Stummel im Spurplan entfällt, die Strecke beginnt an der Weiche.
# Lage «abgang_winkel» (Standard an), Grenzen «abgang_winkel_min»/«_max»/«_dmax».
def _abgang_winkel(n_, a_, pe, q):
    if not L0.get("abgang_winkel", True) or n_ not in STOUT or not (a_.get("weiche") or {}).get("lage"): return None   # nur wenn die Lage ab der Weiche rechnete
    from shapely.geometry import LineString as _LSa
    P_ = PORTS[n_]; c_ = np.array([(P_["x_lo"] + P_["x_hi"]) / 2, (P_["y_lo"] + P_["y_hi"]) / 2]); r_ = ROT.get(n_, 0)
    body = out[STOUT[n_]]; st_ = _stummel(body, a_["port_plan"][0])
    if st_ is None: return None
    sw, m_pl, e_pl, a_alt = st_["sw"], st_["m"], st_["e"], st_["a_alt"]
    m_rg = rotv(m_pl, r_); lk = 2 * CFG["R"]; sw_rg = pos[n_] + rotv((sw - c_) * S, r_)
    u_ = np.asarray(q, float) - sw_rg; lu_ = np.linalg.norm(u_)
    if lu_ < 4 * CFG["R"]: return None
    u_ = u_ / lu_; a_neu = math.degrees(math.acos(max(-1, min(1, float(m_rg @ u_)))))
    if _cr(m_rg, u_) * _cr(m_rg, rotv(e_pl, r_)) <= 0: return None    # gleiche Seite wie der Stummel
    if not (L0.get("abgang_winkel_min", 20) <= a_neu <= L0.get("abgang_winkel_max", 75)): return None
    if abs(a_neu - a_alt) > L0.get("abgang_winkel_dmax", 40): return None
    # neuer Weg im Plan (Planpixel) ab der Ausrundung (Ecke an der Weiche) bis über das Stummelende hinaus: kein anderes Gleis darf ihn berühren
    u_pl = rotv(u_, -r_); L_st = float(np.linalg.norm(a_["port_plan"][0] - sw))
    neu = _LSa([sw + u_pl * CFG["R"] / S, sw + u_pl * L_st * 1.5])
    for t in st_["subs"]:
        if t[1] == st_["sub"] or len(t[2]) < 2: continue
        if _LSa(t[2]).distance(neu) < 6: return None
    out[STOUT[n_]] = re.sub(r'<path d="([^"]+)"', lambda mm: '<path d="' + (mm.group(1).replace(st_["sub"], "").strip() or "M0,0") + '"', body)
    print(f"  REGELN 4.12: {nodes[n_]['name']} Abgang {a_alt:.0f}° -> {a_neu:.0f}° (Weiche an die Strecke angepasst)")
    ABGANG_W.append(dict(plan=nodes[n_]["name"], alt=round(a_alt), neu=round(a_neu)))
    return [sw_rg - m_rg * lk, sw_rg]
# REGELN 4.12, Abgang ohne Stummel (22.12.2026, T0 Parallel, Daniel 5tzi Montreux 121 «Winkelknick beim Portal»): endet das Gleis im
# Bahnhofplan waagrecht direkt am Anschluss (kein gezeichneter Stummel, die Austrittsrichtung stammt nur aus der Karte), biegt die
# Strecke dort in einem Zug in ihre Richtung ab, statt zuerst in die Austrittsrichtung und dann zurück zu knicken.
def _abgang_ohne_stummel(n_, a_, pe, q):
    if not L0.get("abgang_winkel", True) or n_ not in STOUT or len(a_.get("port_plan") or []) != 1: return None
    body = out[STOUT[n_]]; xp, yp = (float(z_) for z_ in a_["port_plan"][0]); r_ = ROT.get(n_, 0)
    if any(len(t[2]) >= 3 and "H" not in t[1] and min(np.linalg.norm(t[2][0] - (xp, yp)), np.linalg.norm(t[2][-1] - (xp, yp))) < 0.8 for t in _teilpfade(body)): return None
    ms = [m_ for m_ in re.finditer(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)(?=[\sM\"])", body) if abs(float(m_.group(2)) - yp) < 0.8 and abs(float(m_.group(3)) - xp) < 0.8]
    if len(ms) != 1: return None
    x0 = float(ms[0].group(1)); sg = 1.0 if xp > x0 else -1.0; kurz = 5.5 / S          # so weit reicht die Ausrundung ins Gleis zurück
    if abs(xp - x0) < 5: return None
    kurz = min(kurz, abs(xp - x0) - 1)      # Weiche kurz vor dem Anschluss (24.12.2026, Montreux): die Rundung beginnt auf dem Gleis davor
    m = rotv(np.array([sg, 0.0]), r_); u = np.asarray(q, float) - pe; lu = np.linalg.norm(u)
    v = np.asarray(a_["v"], float); v = v / (np.linalg.norm(v) or 1)
    if lu < 4 * CFG["R"]: return None
    u = u / lu; th = turn(m, u)
    if not 8 < th <= 60.5 or th >= turn(m, v) + turn(v, u) - 8: return None          # nur wenn es weniger dreht als der Umweg
    out[STOUT[n_]] = body[:ms[0].start(3)] + f"{xp - sg * kurz:.1f}" + body[ms[0].end(3):]
    print(f"  REGELN 4.12: {nodes[n_]['name']} Abgang ohne Stummel {turn(m, v):.0f}° + {turn(v, u):.0f}° -> {th:.0f}°")
    ABGANG_W.append(dict(plan=nodes[n_]["name"], alt=round(turn(m, v)), neu=round(th), stummel=False))
    return [pe - m * 10, pe]
U_NEU = {}      # Knoten -> U-Weg im Regionalplan (Ersatz für den U-Abgang des Bahnhofplans)
# REGELN 4.12, U-Abgang (22.12.2026, T0 Parallel, Daniel 3ctb/u4i9/2hui/lj5j Montreux – Vuarennes: «direkt mit dem Winkel, der in
# Vuarennes existiert, weg», «unnötiger Gegenknick»): der U-Abgang des Bahnhofplans dreht um einen festen Winkel (cfg «u_winkel»),
# im Regionalplan dreht er nur so weit, bis er in der Richtung des Nachbarbahnhofs läuft, und liegt auf dessen Geraden.
def _u_winkel(n_, a_, F, vb):
    """Neuer Weg [Anfang, Ecken…, F] ab dem letzten Gleis vor dem U bis zum Anschluss F des Nachbarn (Austritt vb) oder None."""
    from shapely.geometry import LineString as _LSa
    if not L0.get("abgang_winkel", True) or n_ not in STOUT or n_ in U_NEU or vb is None: return None
    body = out[STOUT[n_]]; m_ = re.search(r'<path d="([^"]*)"[^>]*data-u="1"[^>]*/>', body)
    if not m_: return None
    P_ = PORTS[n_]; c_ = np.array([(P_["x_lo"] + P_["x_hi"]) / 2, (P_["y_lo"] + P_["y_hi"]) / 2]); r_ = ROT.get(n_, 0)
    reg = lambda p_: pos[n_] + rotv((np.asarray(p_, float) - c_) * S, r_)
    nums = [float(v_) for v_ in re.findall(r"-?\d+(?:\.\d+)?", m_.group(1))]
    alt = [reg(nums[i:i + 2]) for i in range(0, len(nums) - 1, 2)]
    if len(alt) < 3 or min(np.linalg.norm(alt[-1] - (pos[n_] + p_)) for p_ in a_["pts"]) > 1.5: return None      # U einer anderen Strecke
    P0 = alt[0]; m0 = alt[1] - P0; m0 = m0 / (np.linalg.norm(m0) or 1); F = np.asarray(F, float)
    d = -np.asarray(vb, float); d = d / (np.linalg.norm(d) or 1)
    v_ = np.asarray(a_["v"], float); th = turn(m0, d); den = _cr(m0, d)
    if _cr(m0, d) * _cr(m0, v_) <= 0 or not 60 <= th < turn(m0, v_) + 5: return None       # gleiche Drehrichtung, nicht weiter als im Bahnhofplan
    t = _cr(F - P0, d) / den; s_ = _cr(F - P0, m0) / den          # Schnitt P0 + m0·t = F + d·s_
    if s_ > -4 * CFG["R"] or t <= 2 * CFG["R"]: return None
    X = P0 + m0 * t; b_ = (m0 + d) / np.linalg.norm(m0 + d)
    andere = [[reg(q_) for q_ in t_[2]] for t_ in _teilpfade(body) if t_[0] != m_.group(0) and len(t_[2]) >= 2]
    for h in (30, 25, 20, 16, 12):          # Drehung in zwei gleichen Schritten (keine Ecke über 60°), möglichst grosszügig
        if h > t - CFG["R"] or h > -s_ - CFG["R"]: continue
        A, B = X - m0 * h, X + d * h
        if turn(m0, B - A) > 60.5: return None
        neu = _LSa([P0 + m0 * min(8.0, t - h), A, B, B + d * min(60.0, -s_ - h)])
        if any(_LSa(q_).distance(neu) < 6 for q_ in andere): continue
        body = body.replace(m_.group(0), "")
        for l_ in re.finditer(r'<polyline points="([^"]+)"[^>]*/>', body):      # ID-Schicht: das U gehört jetzt zur Strecke
            z_ = [float(v_) for v_ in l_.group(1).split(",")]
            if len(z_) > 4 and math.dist(z_[:2], nums[:2]) < 12 and math.dist(z_[-2:], nums[-2:]) < 1.5: body = body.replace(l_.group(0), "")
        out[STOUT[n_]] = body; a_["u_start"] = P0 - pos[n_]
        U_NEU[n_] = [P0, A, B, F]
        print(f"  REGELN 4.12: {nodes[n_]['name']} U-Abgang {turn(m0, v_):.0f}° -> {th:.0f}° (Richtung des Nachbarbahnhofs)")
        ABGANG_W.append(dict(plan=nodes[n_]["name"], alt=round(turn(m0, v_)), neu=round(th), u=True))
        return [P0, A, B]
    return None
ABGANG_W = []
RLINES = []
EINM_L = []          # Einmündungslinien überzähliger Gleise (T0 20.12.2026)
DEFER_L = []
_XOPTS = []   # bereits gesetzte Spurwechsel (nicht übereinander)
_XO_ORD = []  # (Strecke, Soll-Lage, gesetzte Lage) für die Reihenfolge
for r in routes:
    _CUR[0] = r
    na, nb = r["a"], r["b"]
    g_ = route_geom(r); core, k, col, w = g_["core"], g_["k"], g_["col"], g_["w"]
    # REGELN 1.21 (RG1, Biel – Biel Mett 265): ein reines Gütergleis bleibt auch zwischen zwei Plänen schwarz
    def _guet(l_):
        def _e(n_, e_, q_):
            if nodes[n_]["kind"] == "exit": return True          # Abgang ohne Plan: der Bahnhof entscheidet (Solothurn 415, Pin erj6, 31.12.2026)
            a_ = anchor.get((id(e_), n_)) or {}
            return any(gu_ and np.linalg.norm(pos[n_] + p_ - np.asarray(q_, float)) < 1.5 for p_, gu_ in zip(a_.get("pts", []), a_.get("gueter", [])))
        return (_e(na, r["first"], l_[0]) and _e(nb, r["last"], l_[-1])) or (_e(na, r["first"], l_[-1]) and _e(nb, r["last"], l_[0]))
    _schwarz = r["_schwarz"] = [_guet(l_) for l_ in g_["lines"]]
    ROUTE_X[(r["a"], r["b"])] = g_["nx"]
    for n_j in (na, nb):
        if (n_j, id(r)) not in JMERGE: continue
        hw_, _ = JMERGE[(n_j, id(r))]; VJ = np.array([1.0, 0.0]) if VERT(n_j) else np.array([0.0, 1.0])
        for li_, l in enumerate(g_["lines"]):
            at_end = math.dist(l[-1], pos[n_j]) < math.dist(l[0], pos[n_j])
            pe = np.array(l[-1] if at_end else l[0], float); o_ = float((pe - pos[n_j]) @ VJ) / TG
            if abs(o_) <= hw_ + 0.01: continue
            o2 = math.copysign(hw_, o_); q_ = np.array(l[-2] if at_end else l[1], float)
            d_ = pe - q_; d_ = d_ / (np.linalg.norm(d_) or 1)
            back = abs(o_ - o2) * TG / TAN60 + 6
            p1 = pe - d_ * back; p2 = pe + VJ * (o2 - o_) * TG
            nl = list(l[:-1]) + [p1, p2] if at_end else [p2, p1] + list(l[1:])
            g_["lines"][li_] = nl
    _shk = f'{nodes[na]["name"]}|{nodes[nb]["name"]}'
    if os.environ.get("LINDBG"):
        for li_, l in enumerate(g_["lines"]): print("LIN", _shk, li_, [[round(float(v), 1) for v in p_] for p_ in l])
    if AUTO and L0.get("port_bogen", True):
        # Knick am Gleisende als Bogen (Hinweis Region NE 19.10. Murten–Faoug "knick/Bogen"): Linie beginnt ein Stück
        # im Bahnhof, das Gleisende darunter wird weiss abgedeckt, damit die Ecke nicht übersteht
        for li_, l in enumerate(g_["lines"]):
            l = [np.asarray(p_, float) for p_ in l]
            for end_ in (0, -1):
                pe, q_ = l[end_], l[1 if end_ == 0 else -2]
                dl_ = q_ - pe; ln_ = np.linalg.norm(dl_)
                if ln_ < 8:
                    if r.get("_mit_nb") and ln_ > 0.5 and len(l) > 2:      # REGELN 2.7: Ecke dicht am Anschluss – im Plan beginnen, damit sie ausgerundet ist
                        _pi = pe - dl_ * 0.4; l = [_pi] + l[1:] if end_ == 0 else l[:-1] + [_pi]
                    continue
                dl_ = dl_ / ln_; v_ = None; _side = False
                for n_, e_ in ((na, r["first"]), (nb, r["last"])):
                    a_ = anchor.get((id(e_), n_))
                    if a_ and n_ in pos and any(np.linalg.norm(pos[n_] + p_ - pe) < 1.5 for p_ in a_["pts"] + [a_["off"]]):
                        v_ = _eigen(n_, e_, pe, np.asarray(a_["v"], float) / (np.linalg.norm(a_["v"]) or 1))
                        # seitlicher Abgang (Stummel im Spurplan): kein Bogen, sonst deckt die Maske den Stummel ab und das Gleis
                        # hängt in der Luft (Hinweise Region NE 20.10.: Ins, Murten, Auvernier "nicht mehr angebunden")
                        _side = bool(a_.get("side"))
                if os.environ.get("BOGDBG") and (nodes[na]["name"] == os.environ["BOGDBG"] or nodes[nb]["name"] == os.environ["BOGDBG"]): print("BOG", nodes[na]["name"], nodes[nb]["name"], np.round(pe, 1), None if v_ is None else round(turn(v_, dl_), 1), [np.round(pos[n_] + p_, 1) for n_, e_ in ((na, r["first"]), (nb, r["last"])) for a_ in [anchor.get((id(e_), n_))] if a_ for p_ in a_["pts"] + [a_["off"]]])
                # Ecke hinter dem Stummel so, dass der Nachbar gerade angefahren wird (REGELN 4.5, Bever – Spinas)
                _gg = [(pos[n_] + a_["pts"][0], np.asarray(a_["v"], float)) for n_, e_ in ((na, r["first"]), (nb, r["last"])) for a_ in [anchor.get((id(e_), n_))]
                       if a_ and not a_.get("side") and n_ in pos and len(a_["pts"]) == 1 and len(l) == 2 and np.linalg.norm(pos[n_] + a_["pts"][0] - q_) < 1.5]
                if _side and v_ is not None and len(g_["lines"]) == 1 and _gg and abs(_cr(v_, _gg[0][1] / (np.linalg.norm(_gg[0][1]) or 1))) > 0.2:
                    _N, _vn = _gg[0]; _vn = _vn / (np.linalg.norm(_vn) or 1); _t = _cr(_N - pe, _vn) / _cr(v_, _vn)
                    if 1.5 < turn(_vn, (pe - _N) / np.linalg.norm(pe - _N)) < 12 and 10 <= _t <= 80 and float((pe + v_ * _t - _N) @ _vn) > 30:
                        _X = pe + v_ * _t; print(f"  REGELN 4.5: {nodes[na]['name']}–{nodes[nb]['name']} Ecke hinter dem Stummel, Nachbar gerade")
                        l = [pe, _X] + l[1:] if end_ == 0 else l[:-1] + [_X, pe]; continue
                if v_ is None or not 8 < turn(v_, dl_) < 125: continue
                inner = pe - v_ * (5 if _side else 9)
                if _side:          # seitlicher Abgang: erst ein Stück in Stummelrichtung weiter, dann abbiegen; keine Maske (sie deckte
                    # Stummel und Nachbargleise ab, Hinweise Region NE 20.10.: Ins, Murten "nicht mehr angebunden")
                    _aw = next((_abgang_winkel(n_, a_, pe, q_) for n_, e_ in ((na, r["first"]), (nb, r["last"])) for a_ in [anchor.get((id(e_), n_))]
                                if a_ and n_ in pos and any(np.linalg.norm(pos[n_] + p_ - pe) < 1.5 for p_ in a_["pts"] + [a_["off"]])
                                and len(g_["lines"]) == 1), None)
                    if _aw is not None:        # REGELN 4.12: Strecke beginnt an der Weiche, Winkel der Strecke
                        l = _aw + l[1:] if end_ == 0 else l[:-1] + _aw[::-1]; continue
                    # REGELN 4.12: U-Abgang dreht nur bis in die Richtung des Nachbarn
                    _an = [(n_, anchor.get((id(e_), n_))) for n_, e_ in ((na, r["first"]), (nb, r["last"]))]
                    _hier = [(n_, a_) for n_, a_ in _an if a_ and n_ in pos and any(np.linalg.norm(pos[n_] + p_ - pe) < 1.5 for p_ in a_["pts"] + [a_["off"]])]
                    _dort = [a_ for n_, a_ in _an if a_ and _hier and n_ != _hier[0][0]]
                    _uw = _u_winkel(*_hier[0], l[-1 if end_ == 0 else 0], _dort[0]["v"]) if len(g_["lines"]) == 1 and _hier and _dort else None
                    if _uw is not None:
                        l = _uw + [l[-1]] if end_ == 0 else [l[0]] + _uw[::-1]; continue
                    _os = _abgang_ohne_stummel(*_hier[0], pe, q_) if len(g_["lines"]) == 1 and _hier else None
                    if _os is not None:
                        l = _os + l[1:] if end_ == 0 else l[:-1] + _os[::-1]; continue
                    ext_ = pe + v_ * 10
                    l = [pe, ext_] + l[1:] if end_ == 0 else l[:-1] + [ext_, pe]; continue
                out.append(f'<path d="M{(pe - v_ * 9.5)[0]:.1f},{(pe - v_ * 9.5)[1]:.1f}L{(pe + v_ * 2.5)[0]:.1f},{(pe + v_ * 2.5)[1]:.1f}" stroke="#fff" stroke-width="{w + 2.4:.1f}" fill="none"/>')
                l = [inner] + l if end_ == 0 else l + [inner]
            g_["lines"][li_] = l
    # REGELN 4.5 (26.12.2026, Ring Vereina: Davos Wiesen – Filisur, Spinas – Bever): biegt die Strecke an einem Ende ohnehin ab, liegt
    # die Ecke auf der Geraden des Bahnhofs am anderen Ende; sonst knickte sie dort nochmals um 2–8° (die Lage kannte den Ort der Ecke nicht)
    for li_, l in enumerate(g_["lines"]):
        l = [np.asarray(p_, float) for p_ in l]
        for end_ in (0, -1):
            L_ = l if end_ == 0 else l[::-1]
            if len(L_) < 3 or min(np.linalg.norm(L_[-2] - L_[-3]), np.linalg.norm(L_[-1] - L_[-2])) < 1: continue
            n_, e_ = (nb, r["last"]) if end_ == 0 else (na, r["first"]); B_, C_, N_ = L_[-3:]
            a_ = anchor.get((id(e_), n_))
            if not a_ or a_.get("side") or n_ not in pos or not any(np.linalg.norm(pos[n_] + p_ - N_) < 1.5 for p_ in a_["pts"]): continue
            v_ = np.asarray(a_["v"], float); v_ = v_ / (np.linalg.norm(v_) or 1); m_ = (C_ - B_) / np.linalg.norm(C_ - B_)
            w_, den_ = turn(v_, (C_ - N_) / np.linalg.norm(C_ - N_)), _cr(m_, v_)
            if not 2 < w_ < 8 or abs(den_) < 0.2: continue          # unter 2° sieht man den Knick nicht
            t_ = _cr(N_ - B_, v_) / den_; X_ = B_ + m_ * t_
            if t_ > 80 or float((X_ - N_) @ v_) < 30: continue
            if t_ >= 5: L_ = L_[:-2] + [X_, N_]
            else: continue
            print(f"  REGELN 4.5: {nodes[na]['name']}–{nodes[nb]['name']} Ecke auf der Geraden von {nodes[n_]['name']} (vorher {w_:.1f}° daneben)")
            l = L_ if end_ == 0 else L_[::-1]
        g_["lines"][li_] = l
    # R5 (2.12.2026, Rothrist–Born, REGELN 2.7): ein Gleis, das aus einem seitlichen Abgang kommt, läuft in Stummelrichtung
    # gerade weiter bis zum ersten echten Knick der Strecke. Vorher setzte die Strecke mit ihrem eigenen Querabstand (1 Ebene)
    # an, der Stummel des Bahnhofplans hat aber den Abstand seiner Weichen: kleiner Versatz (2–3 px, «Knubbel») am Stummelende.
    if L0.get("abgang_gerade", True):
        for li_, l in enumerate(g_["lines"]):
            l = [np.asarray(p_, float) for p_ in l]
            for end_ in (0, -1):
                L_ = l if end_ == 0 else l[::-1]
                if len(L_) < 3: continue
                pe = L_[0]; v_ = None
                for n_, e_ in ((na, r["first"]), (nb, r["last"])):
                    a_ = anchor.get((id(e_), n_))
                    if a_ and a_.get("side") and n_ in pos and any(np.linalg.norm(pos[n_] + p_ - pe) < 1.5 for p_ in a_["pts"]):
                        v_ = np.asarray(a_["v"], float) / (np.linalg.norm(a_["v"]) or 1)
                if v_ is None: continue
                nv_ = np.array([-v_[1], v_[0]]); k_ = 1; quer_ = 0.0
                while k_ < len(L_) - 1 and abs(float((L_[k_] - pe) @ nv_)) < 4 and float((L_[k_] - pe) @ v_) > -0.5:
                    quer_ = max(quer_, abs(float((L_[k_] - pe) @ nv_))); k_ += 1
                if k_ < 2 or quer_ < 0.3: continue                  # kein Versatz: nichts zu tun
                J_, K_ = L_[k_ - 1], L_[k_]; dk_ = K_ - J_
                if np.linalg.norm(dk_) < 1e-6 or turn(v_, dk_ / np.linalg.norm(dk_)) < 8: continue
                den_ = float(v_ @ np.array([dk_[1], -dk_[0]]))
                if abs(den_) < 1e-9: continue
                t_ = float((J_ - pe) @ np.array([dk_[1], -dk_[0]])) / den_
                if t_ <= 2: continue
                X_ = pe + v_ * t_
                L_ = [pe, X_] + L_[k_:]
                l = L_ if end_ == 0 else L_[::-1]
                print(f"  R5 Abgang gerade: {nodes[na]['name']}–{nodes[nb]['name']} Gleis {li_}: Versatz {quer_:.1f} px weg")
            g_["lines"][li_] = l
    for li_, l in enumerate(g_["lines"]): DEFER_L.append((r, l, *((BK, 1.3) if _schwarz[li_] else (col, w))))      # gezeichnet nach der Schleife (Stösse glätten, 20.10.)
    RLINES.append((r, [np.asarray(l, float) for l in g_["lines"]], col, w))
    # Gleiszahl von Hand kleiner als Abgänge des Spurplans: überzählige Gleise laufen mit 60° in das durchgehende Gleis ein
    for n_, e_ in ((na, r["first"]), (nb, r["last"])):
        a_ = anchor.get((id(e_), n_))
        if not a_ or len(a_["pts"]) <= k or rtracks(r) != k: continue
        v_ = np.asarray(a_["v"], float); v_ = v_ / (np.linalg.norm(v_) or 1)
        _nv = np.array([-v_[1], v_[0]])
        _ex = sorted((pos[n_] + p_ for p_ in a_["pts"][k:]), key=lambda p_: min(abs(float(np.dot(p_ - (pos[n_] + q), _nv))) for q in a_["pts"][:k]))
        _ln = sorted(g_["lines"], key=lambda l: min(math.dist(l[0], _ex[0]), math.dist(l[-1], _ex[0])))
        for _j, pj in enumerate(_ex):
            q0 = min((pos[n_] + q for q in a_["pts"][:k]), key=lambda q: abs(float(np.dot(pj - q, np.array([-v_[1], v_[0]])))))   # nächstes durchgehendes Gleis
            dl = abs(float(np.dot(pj - q0, np.array([-v_[1], v_[0]]))))
            # ohne Vorlauf in Bündelrichtung: der Zusatz-Abgang kommt schräg an, ein Vorlauf gäbe einen S-Knick (Olten 531, 15.10.)
            # in das tatsächlich gezeichnete Gleis einmünden (Hinweis Region Olten 15.10.: "münden 90 Grad ins äusserste"):
            # Ziel auf der gezeichneten Linie so weit voraus, dass die Einmündung höchstens 30° zur Linie steht
            from shapely.geometry import LineString as _L3, Point as _P3
            Ld = min(g_["lines"], key=lambda l: min(math.dist(l[0], q0), math.dist(l[-1], q0)))
            # mehrere überzählige Gleise: je ein eigenes Zielgleis (Hinweis Region Olten 17.10. "Anbindung?": beide 531-Gleise
            # liefen ins äusserste Gleis; laut OSM schliessen sie an beide 540-Gleise an)
            if len(_ex) > 1 and not L0.get("einmuenden_ein_gleis") and _j < len(_ln): Ld = _ln[_j]
            Ld = [np.asarray(p, float) for p in (Ld if math.dist(Ld[0], q0) <= math.dist(Ld[-1], q0) else Ld[::-1])]
            if L0.get("einmuenden_alt") or len(Ld) < 2:
                path([pj, q0 + v_ * ((L0.get("einmuenden_versatz", 8)) + dl / TAN60)], col, w); continue
            _ls = _L3(Ld); p1 = pj + v_ * 6
            s0 = _ls.project(_P3(p1)); d0 = _ls.distance(_P3(p1))
            s1 = min(s0 + d0 * TAN60 + 4, _ls.length * 0.85)
            tq = _ls.interpolate(s1)
            path([pj, p1, np.array([tq.x, tq.y])], col, w)
            EINM_L.append((n_, pj, [pj, p1, np.array([tq.x, tq.y])], col, w))      # Kreuzungen wie ab Abgang (T0 20.12., Aarau West)
    for xo in sorted(XO.get(id(r), []), key=lambda x_: x_["t"]):
        if os.environ.get("XODBG"): print("XO", nodes[na]["name"], nodes[nb]["name"], xo, len(g_["lines"]))
        if xo["n"] != len(g_["lines"]) or xo["n"] != 2: continue     # vorerst nur Doppelspur (Zuordnung bei 4 Gleisen unsicher)
        _Lp0 = float(np.sum(np.hypot(*np.diff(np.asarray(g_["lines"][0], float), axis=0).T))) or 1
        _mg = max(0.06, (30 + TG) / _Lp0)        # Abstand zu Knoten/Abzweigen am Streckenende (Rothrist Ost 19.10.: sah aus wie DKW)
        tt = min(max(xo["t"], _mg), 1 - _mg)
        pts_ = [_at(l, tt) for l in g_["lines"]]
        dsv = pts_[0][1]; nsv = np.array([-dsv[1], dsv[0]])                       # Normale im Plan (y nach unten)
        ordr = sorted(range(len(pts_)), key=lambda j: float((pts_[j][0] - pts_[0][0]) @ nsv))
        # geografisch links (lane hoch) = im Plan entgegen nsv
        lane_line = {len(ordr) - 1 - q: ordr[q] for q in range(len(ordr))}
        Li, Lj = g_["lines"][lane_line[xo["la"]]], g_["lines"][lane_line[xo["lb"]]]
        _Lpi = np.sum(np.hypot(*np.diff(np.asarray(Li, float), axis=0).T)) or 1
        def _good(_t2):
            _a2, _d2 = _at(Li, _t2); _n2 = np.array([-_d2[1], _d2[0]]); _sp = (TG / TAN60 / 2 + 9) / _Lpi
            if not (0.04 < _t2 - _sp and _t2 + _sp < 0.96): return False
            # nicht an einem Abzweig/Knoten (sonst wirkt es wie eine DKW, Rothrist Ost 19.10.)
            if any(np.linalg.norm(_a2 - pos[n_]) < 28 + TG for n_ in MAJOR if nodes[n_]["kind"] == "junction" and n_ in pos): return False
            if any(np.linalg.norm(_a2 - np.asarray(l_[e_], float)) < 28 + TG for r2_, L2_, _c, _w in RLINES if r2_ is not r for l_ in L2_ for e_ in (0, -1)): return False
            return all(abs(float(_at(L_, _t2 + q_)[1] @ _d2)) > 0.9995 and abs(abs(float((_at(Li, _t2 + q_)[0] - _at(Lj, _t2 + q_)[0]) @ _n2)) - TG) < 1
                       for L_ in (Li, Lj) for q_ in (-_sp, -_sp / 2, 0, _sp / 2, _sp))   # beide gerade, parallel, benachbart
        if not _good(tt):
            # Gleise hier nicht benachbart oder im Bogen (Rothrist Ost: fremdes Bündel dazwischen): nächste gerade Stelle
            _ok = next((q for q in sorted(np.arange(_mg, 1 - _mg, 0.004), key=lambda q: abs(q - tt)) if _good(q)), None)
            if _ok is None: continue
            tt = _ok
        _spv, _spn = _spreizung(r, Li)
        if len(_spv) > 2 and _spv[0] < xo["t"] * _RL[id(r)].length < _spv[-1]:          # mehrere Anlagen dicht beieinander: gemeinsam gespreizt (REGELN 4.7)
            tt = (float(np.interp(xo["t"] * _RL[id(r)].length, _spv, _spn)) - _spv[0]) / (_spv[-1] - _spv[0])
        _used = XO_T.setdefault(id(r), [])
        _Lp = np.sum(np.hypot(*np.diff(np.asarray(Li, float), axis=0).T)) or 1
        _gap = (TG / TAN60 + 18) / _Lp
        while any(abs(tt - u_) < _gap for u_ in _used): tt += _gap if xo["sa"] >= min(x_["sa"] for x_ in XO.get(id(r), [])) else -_gap
        _used.append(tt)
        # gleiche Stelle auf beiden Linien über Projektion (Linien können verschieden lang sein, 17.10. Schafis)
        from shapely.geometry import LineString as _L6, Point as _P6
        gi, gj = _L6(Li), _L6(Lj); ci = gi.length * tt
        ci += float(OVR_LAGE.get("xo_versatz", {}).get(str(xo.get("way")), 0))     # Lage {way: px}: Spurwechsel verschieben (Platz für den nächsten)
        cj = gj.project(gi.interpolate(ci))
        run_ = gi.interpolate(ci).distance(gj.interpolate(cj)) / TAN60
        first_a = xo["sa"] < xo["sb"]; _sg = 1 if first_a else -1
        # Lage "xo_umkehren" [[x, y], ...]: Richtung eines Spurwechsels umkehren (Ortskenntnis; Ligerz 20.10.: OSM-Richtung vertauscht)
        if os.environ.get("XODBG2"): print("XOBASIS", nodes[na]["name"], nodes[nb]["name"], np.round(_at(Li, tt)[0], 1), xo.get("way"))
        if any(np.linalg.norm(np.asarray(_at(Li, tt)[0], float) - np.asarray(q_, float)) < 6 for q_ in OVR_LAGE.get("xo_umkehren", [])): _sg = -_sg
        a_, b_ = ci - _sg * run_ / 2, cj + _sg * run_ / 2      # ausgerundet wie im Spurplan (Hinweis 14.10.: "ausrunden")
        # Abstand zu Abzweigen/Streckenenden (Rothrist Ost 19.10.: Spurwechsel direkt am Abzweig wirkte wie eine DKW)
        _jp = [np.asarray(pos[n_], float) for n_ in MAJOR if nodes[n_]["kind"] == "junction" and n_ in pos] + \
              [np.asarray(l_[e_], float) for r2_, L2_, _c, _w in RLINES if r2_ is not r for l_ in L2_ for e_ in (0, -1)] + _XOPTS
        _ok2 = False
        for _sh in [0] + [k_ * sgn_ for k_ in range(3, int(max(gi.length, gj.length)), 3) for sgn_ in (-1, 1)]:
            a2 = a_ + _sh
            if not (9 < a2 < gi.length - 9 and 9 < a2 + _sg * (run_ + 7) < gi.length - 9): continue
            # Gegenstück über Projektion (Linien können gegenläufig orientiert sein, Ligerz 20.10.: Z-förmiger Spurwechsel)
            b2 = gj.project(gi.interpolate(a2 + _sg * run_)); _b7 = gj.project(gi.interpolate(a2 + _sg * (run_ + 7)))
            _sgj = 1 if _b7 >= b2 else -1
            if min(a2, a2 - _sg * 7) < 2 or max(a2, a2 - _sg * 7) > gi.length - 2 or min(b2, b2 + _sgj * 7) < 2 or max(b2, b2 + _sgj * 7) > gj.length - 2: continue
            pa_, pb_ = np.array(gi.interpolate(a2).coords[0]), np.array(gj.interpolate(b2).coords[0])
            if any(min(np.linalg.norm(pa_ - q_), np.linalg.norm(pb_ - q_)) < 22 + TG for q_ in _jp[:len(_jp) - len(_XOPTS)]): continue
            if any(np.linalg.norm((pa_ + pb_) / 2 - q_) < 24 for q_ in _XOPTS): continue   # nicht ineinander (sonst Kreuzung wie DKW)
            # Reihenfolge der Spurwechsel entlang der Strecke wie in OSM (Ligerz 20.10.: zwei Spurwechsel vertauscht)
            if any((a2 - ps_) * (ci - bs_) < 0 for rid_, bs_, ps_ in _XO_ORD if rid_ == id(r)): continue
            def _dir(g_, t_):
                p0_ = np.array(g_.interpolate(max(0, t_ - 12)).coords[0]); p1_ = np.array(g_.interpolate(min(g_.length, t_ + 12)).coords[0])
                return np.degrees(np.arctan2(p1_[1] - p0_[1], p1_[0] - p0_[0]))
            _da = [_dir(gi, a2 - _sg * 7), _dir(gi, a2), _dir(gj, b2), _dir(gj, b2 + _sgj * 7)]
            if max(min(abs((d_ - _da[0] + 180) % 360 - 180), 180 - abs((d_ - _da[0] + 180) % 360 - 180)) for d_ in _da) > 6: continue
            _v = pb_ - pa_; _u = np.array(gi.interpolate(a2 + _sg * 5).coords[0]) - pa_
            _w = math.degrees(math.acos(abs(float(_v @ _u)) / ((np.linalg.norm(_v) * np.linalg.norm(_u)) or 1)))
            if not 40 < _w < 75: continue                 # Spurwechsel als 60°-Schräge, nie quer
            if gj.distance(_Pt(pa_)) > 1.6 * TG or gi.distance(_Pt(pb_)) > 1.6 * TG: continue   # Nachbargleis, nicht über ein drittes   # nur im geraden, parallelen Stück
            if os.environ.get("XODBG2"): print("XOOK", nodes[na]["name"], nodes[nb]["name"], np.round(pa_, 1), np.round(pb_, 1), round(_w, 1), round(run_, 1), _sg, _sgj)
            a_, b_, _ok2 = a2, b2, True; _XOPTS.append((pa_ + pb_) / 2); _SGJ = _sgj; _XO_ORD.append((id(r), ci, a2)); xo["mid"] = (pa_ + pb_) / 2; break
        if not _ok2:
            # kein gerader Platz abseits Abzweig: weglassen statt als 90°-Strich (Nebengleise zeichnet ihn sonst senkrecht)
            xo["gez"] = True; print(f"  Spurwechsel ohne Platz weggelassen: {nodes[na]['name']}–{nodes[nb]['name']}"); _zfs("weggelassen", [xo["way"]], r); continue
        path([np.array(q_.coords[0]) for q_ in (gi.interpolate(a_ - _sg * 7), gi.interpolate(a_), gj.interpolate(b_), gj.interpolate(b_ + _SGJ * 7))], BK, 1.3)
        _ORD_F[id(r)].append(((xo["sa"], pa_), (xo["sb"], pb_)))
        XO_N[0] += 1; xo["gez"] = True; _zfs("spurwechsel", [xo["way"]], r, weg="XO", xy=[round(float(v_), 1) for v_ in (pa_ + pb_) / 2])
    # Tunnelportale (Blaupause E7): Klammer quer über alle Gleise, öffnet nach aussen
    _tun_ = TUN.get(id(r), []) if "TUN" in globals() else []
    if "TUN" in globals():
        _tun_ = list(_tun_) + [t_ for t_ in _TUN_K.get(id(r), []) if _portal_im_plan(na, t_[2]) != _portal_im_plan(nb, t_[3])]
    for ta_, tb_, wa_, wb_ in _tun_:
        _s0_ = {-1: ta_, 1: tb_}
        _K_ = {-1: _PORTAL_K.get((id(r), round(ta_, 5)), 0), 1: _PORTAL_K.get((id(r), round(tb_, 5)), 0)}
        # kurzer Tunnel: Portale mindestens 18 px auseinander, sonst liegen sie aufeinander (Kerzers–Gümmenen 20.10.)
        _Lp_ = float(np.sum(np.hypot(*np.diff(np.asarray(g_["lines"][0], float), axis=0).T))) or 1
        if (tb_ - ta_) * _Lp_ < 18:
            _m_ = (ta_ + tb_) / 2; ta_, tb_ = _m_ - 9 / _Lp_, _m_ + 9 / _Lp_
        # Portal nicht in einen Bogen setzen (Kerzers–Gümmenen 20.10.): beide gemeinsam ins nächste gerade Stück schieben
        # alle Gleise gerade und parallel (4.11. spät, Selfranga: Klammer im S-Bogen der Doppelspur lag neben dem Gleis)
        def _quer_(t_):
            """Punkte aller Gleise quer zur Strecke an der Stelle t_ des ersten Gleises (statt gleicher Längenanteil)."""
            c0_, d0_ = _at(g_["lines"][0], t_); out_ = [(c0_, d0_)]
            for l_ in g_["lines"][1:]:
                L2_ = _LSg([tuple(map(float, q_)) for q_ in l_])
                if L2_.length < 1e-6: out_.append((c0_, d0_)); continue
                t2_ = L2_.project(_Ptg(tuple(map(float, c0_)))) / L2_.length
                out_.append(_at(l_, t2_))
            return out_
        _GW = float(L0.get("portal_gerade_px", 18 if _LINIEN else 9))     # gerades Stück beidseits (Klammer + Ausrundung)
        def _gerade_(t_):
            if not 0.02 < t_ < 0.98: return True
            dm_ = _at(g_["lines"][0], t_)[1]
            for k_ in (-1, -0.5, 0.5, 1):
                if float(_at(g_["lines"][0], min(1, max(0, t_ + k_ * _GW / _Lp_)))[1] @ dm_) <= 0.996: return False
            if len(g_["lines"]) > 1:
                Q_ = _quer_(t_)
                if any(abs(float(q_[1] @ Q_[0][1])) < 0.996 for q_ in Q_[1:]): return False
                for l_ in g_["lines"][1:]:
                    L2_ = _LSg([tuple(map(float, q_)) for q_ in l_]); t2_ = L2_.project(_Ptg(tuple(map(float, Q_[0][0])))) / (L2_.length or 1)
                    e0_ = _at(l_, max(0, t2_ - _GW / (L2_.length or 1)))[1]; e1_ = _at(l_, min(1, t2_ + _GW / (L2_.length or 1)))[1]
                    if float(e0_ @ e1_) <= 0.996: return False
            return True
        if not (_gerade_(ta_) and _gerade_(tb_)):
            _GW0 = _GW
            # kein Platz mit vollem Fenster (kurze Strecke, Selfranga – Selfranga Süd 61 px): Fenster schrittweise kleiner
            for _GW in ([_GW0, 0.6 * _GW0, 6.0] if _LINIEN else [_GW0]):
                _ok = False
                for _k in [k_ * sg2_ for k_ in range(1, 70) for sg2_ in (1, -1)]:
                    _d = 3 * _k / _Lp_
                    if _gerade_(ta_ + _d) and _gerade_(tb_ + _d) and (0.02 < ta_ + _d or ta_ <= 0) and (tb_ + _d < 0.98 or tb_ >= 1) \
                            and all(0.02 < q_ + _d < 0.98 for q_ in (ta_, tb_) if 0 < q_ < 1): ta_, tb_ = ta_ + _d, tb_ + _d; _ok = True; break
                if _ok: break
            _GW = _GW0
        # Tunnel ganz im Bahnhofplan (T0 20.12.2026, Daniel zu Schönenwerd–Aarau: «Tunnel gehört nur zum unteren Gleis und zur
        # Unterführung»): liegen beide Enden der Tunnel-Ways im gezeichneten Bahnhofplan eines Streckenendes, zeichnet der
        # Bahnhofplan den Tunnel (T4: Lücke und Portale an der Unterführung) – auf der freien Strecke kein zweites Paar
        if any(all(_ganz_im_plan(m_, w_) for w_ in (wa_, wb_)) for m_ in (na, nb)): continue
        for tt_, sg_, wq_, nq_ in ((ta_, -1, wa_, na), (tb_, 1, wb_, nb)):
            if not 0.02 < tt_ < 0.98:
                # knapp neben dem Bahnhof (L1 24.12.2026, Eppenberg-Tunnel gleich nach Däniken): Portal 9 px neben das Streckenende
                if not 0 < tt_ < 1 or _Lp_ < 40: continue
                tt_ = min(max(tt_, 9 / _Lp_), 1 - 9 / _Lp_)
            # Portal liegt im Spurplan des Bahnhofs und wird dort gezeichnet (Olten 17.10.) - nur, wenn der Spurplan Portale hat;
            # sonst fehlte das zweite Portal (Gümmenen 20.10.: "Tunnelportale beidseitig vom Tunnel")
            if wq_ in ST_WAYS(nq_) and _hat_portale(nq_): continue
            # REGELN 2.5 Grundsatz Portale (T0 20.12.2026): liegt die OSM-Portalstelle (Ende des Tunnel-Ways mit Gleis ohne
            # Tunnel) im gezeichneten Bahnhofplan des Streckenendes, zeichnet der Bahnhofplan das Portal – hier keins
            if _portal_im_plan(nq_, wq_): continue
            P_ = _quer_(tt_)
            d_ = P_[0][1]; n_ = np.array([-d_[1], d_[0]])
            ofs = sorted(float((p_[0] - P_[0][0]) @ n_) for p_ in P_)
            c_ = P_[0][0]; grp_ = [[ofs[0]]]
            for o_ in ofs[1:]:          # nicht benachbarte Gleise (fremdes Bündel dazwischen): je eigene Klammer
                if o_ - grp_[-1][-1] <= 1.5 * TG: grp_[-1].append(o_)
                else: grp_.append([o_])
            for gq in grp_:
                _PORTAL_Q.append((c_.copy(), d_.copy(), n_.copy(), list(gq), sg_, _K_[sg_] if len(grp_) == 1 else 0))
                if id(r) in _RLT and len(grp_) == 1: _PORTAL_O[len(_PORTAL_Q) - 1] = (id(r), _s0_[sg_] * _RLT[id(r)].length)
    # manuelle Spurwechsel (Ortskenntnis, z. B. Abzweig Zofingen Nord): Lage "xo_manuell" [{"a","b","t"}]
    for xm in OVR_LAGE.get("xo_manuell", []):
        nm_a, nm_b = nodes[na]["name"], nodes[nb]["name"]
        if {nm_a, nm_b} != {xm["a"], xm["b"]} or len(g_["lines"]) != 2: continue
        tt = xm["t"] if nm_a == xm["a"] else 1 - xm["t"]
        La_, Lb_ = g_["lines"]
        if xm.get("kehren"): La_, Lb_ = Lb_, La_
        Lpx = np.sum(np.hypot(*np.diff(np.asarray(La_, float), axis=0).T))
        dt = (TG / TAN60) / (Lpx or 1)
        _e = 7 / (Lpx or 1)
        path([_at(La_, tt - dt / 2 - _e)[0], _at(La_, tt - dt / 2)[0], _at(Lb_, tt + dt / 2)[0], _at(Lb_, tt + dt / 2 + _e)[0]], *((G, 2.4) if xm.get("pax") else (BK, 1.3))); XO_N[0] += 1
        # T0b (30.11.2026, REGELN Kopf HT8): der Hand-Spurwechsel steht für den nächsten OSM-Spurwechsel dieser Strecke
        # (Gleis < 300 m zwischen zwei Weichen, Mitte ≤ 200 m, keine Weiche in einem Bahnhofplan) – das Register zählt dessen Weichen dann hier (sonst HT8b + HT8c)
        _xw = []
        if "_RPT" in globals() and id(r) in _RPT and len(_RPT[id(r)]) > 1:
            _pl = _RPT[id(r)]; _cum = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(_pl, axis=0).T))])
            _t0 = xm["t"] if nodes[r["a"]]["name"] == xm["a"] else 1 - xm["t"]
            _q = _pl[min(int(np.searchsorted(_cum, _t0 * _cum[-1])), len(_pl) - 1)]
            _kand = [(math.dist(((_P[w_["nodes"][0]][0] + _P[w_["nodes"][-1]][0]) / 2, (_P[w_["nodes"][0]][1] + _P[w_["nodes"][-1]][1]) / 2), _q), w_["id"])
                     for w_ in _R if w_["nodes"][0] in _SWN and w_["nodes"][-1] in _SWN and w_["nodes"][0] in _P and w_["nodes"][-1] in _P
                     and not (w_["nodes"][0] in _OWN or w_["nodes"][-1] in _OWN) and w_["tags"].get("service") in (None, "crossover")
                     and sum(math.dist(_P[u], _P[v]) for u, v in zip(w_["nodes"], w_["nodes"][1:]) if u in _P and v in _P) < 300]
            _kand = sorted(k_ for k_ in _kand if k_[0] <= 200)
            if _kand: _xw = [_kand[0][1]]
        if xm.get("way"): _xw = [int(xm["way"])]          # OSM-Way von Hand (1.12.2026: Lage t verschoben, Zuordnung bleibt)
        _zfs("hand_spurwechsel", _xw, r, t=xm["t"])
    rr_ = set(f for e in r["edges"] for f in e["refs"])
    for l, rf in zip(g_["lines"], g_["ref_of"]):
        for n_, p_ in ((na, l[0]), (nb, l[-1])):
            if nodes[n_]["kind"] == "junction":
                o_ = nb if n_ == na else na; ax_ = 1 if VERT(n_) else 0
                LANE_REFS[(n_, tuple(np.round(p_, 1)))].append((pos[o_][ax_] > pos[n_][ax_], rf, rr_, f"{nodes[o_]['name']}"))
    # Halte entlang der Strecke (geografischer Anteil)
    from shapely.geometry import LineString as _LS
    segs_ = [(np.linalg.norm(np.array(q) - np.array(p)), np.array(p, float), np.array(q, float)) for p, q in zip(core[1:-2], core[2:-1])] or \
            [(np.linalg.norm(np.array(core[-1]) - np.array(core[0])), np.array(core[0], float), np.array(core[-1], float))]
    Ls, P0, P1 = max(segs_, key=lambda t: t[0]); acc = 0.0
    u = (P1 - P0) / (np.linalg.norm(P1 - P0) or 1)
    _hl = [nid for nid in r["seq"][1:-1] if nodes[nid]["kind"] == "halt"]
    for f, nid in zip(r["edges"][:-1], r["seq"][1:-1]):
        acc += f["length"]
        if nodes[nid]["kind"] != "halt": continue
        t = 0.15 + 0.7 * acc / r["length"]
        if len(_hl) >= 2: t = 0.12 + 0.76 * (_hl.index(nid) + 0.5) / len(_hl)     # mehrere Halte: gleichmässig
        HALT_AT[nid] = (P0 + (P1 - P0) * t, u, k)
        HALT_RT[nid] = id(r)
    # Mindestabstand zwischen Halten (Hinweis fw9u 17.10., D. Eckenstein 26.10.: Sommerau, Rümlingen, Buckten zu nah):
    # reicht das längste gerade Stück nicht, verteilen sich die Halte über die ganze gezeichnete Strecke
    _MINH = float(L0.get("halt_abstand_min", 60))
    if len(_hl) >= 2 and 0.76 * Ls / len(_hl) < _MINH and len(core) >= 2:
        _PLh = _LS([tuple(map(float, p_)) for p_ in core])
        _a0, _a1 = 0.10 * _PLh.length, 0.90 * _PLh.length
        for i_, nid in enumerate(_hl):
            s_ = _a0 + (_a1 - _a0) * (i_ + 0.5) / len(_hl)
            if _LINIEN: s_ = _PLh.length * (i_ + 1) / (len(_hl) + 1)   # automatische Lage: gleichmässig, auch zu den Plänen (4.11. abends, Château-d'Oex)
            p_ = np.array(_PLh.interpolate(s_).coords[0]); q0_ = np.array(_PLh.interpolate(max(0, s_ - 6)).coords[0])
            q1_ = np.array(_PLh.interpolate(min(_PLh.length, s_ + 6)).coords[0]); u_ = (q1_ - q0_) / (np.linalg.norm(q1_ - q0_) or 1)
            HALT_AT[nid] = (p_, u_, k)
            HALT_RT[nid] = id(r)
    # REGELN 1.17 (27.12.2026, Malans): die Lage oben folgt der Strecke vor dem Glätten. Liegt der Perron neben dem gezeichneten Gleis oder
    # quer dazu, kommt der Halt auf das längste gerade Stück der gezeichneten Gleise (gleicher Anteil)
    _gz = [_LS([tuple(map(float, q_)) for q_ in l_]) for l_ in g_["lines"] if len(l_) > 1]
    for nid in _hl if _gz else []:
        p_, u_, _ = HALT_AT[nid]; m_ = _Pt(p_)
        def _winkel(l_, s_):
            q0_, q1_ = (np.array(l_.interpolate(min(max(s_ + d_, 0), l_.length)).coords[0]) for d_ in (-20, 20)); v_ = (q1_ - q0_) / (np.linalg.norm(q1_ - q0_) or 1)
            return math.degrees(math.acos(min(1.0, abs(float(v_ @ np.asarray(u_, float))))))
        if all(l_.distance(m_) <= (k - 1) / 2 * TG + 8 and _winkel(l_, l_.project(m_)) < 10 for l_ in _gz):
            # mehr als 3 Grad schräg oder 5 px daneben, der Balken läge auf dem Gleis (Malans, 27.12.2026): Mitte und Richtung vom Gleis an derselben Stelle, sofern es dort gerade ist
            def _gerade(l_):
                s0_ = l_.project(m_); q0_, qm_, q1_ = (np.array(l_.interpolate(min(max(s0_ + d_, 0), l_.length)).coords[0]) for d_ in (-20, 0, 20))
                v0_, v1_ = qm_ - q0_, q1_ - qm_; n0_, n1_ = np.linalg.norm(v0_), np.linalg.norm(v1_)
                return (q1_ - q0_) / np.linalg.norm(q1_ - q0_) if min(n0_, n1_) > 10 and turn(v0_ / n0_, v1_ / n1_) < 0.5 else None
            r_ = [_gerade(l_) for l_ in _gz]
            if any(v_ is None for v_ in r_) or any(abs(float(v_ @ r_[0])) < 0.9999 for v_ in r_): continue
            v_ = r_[0] if float(r_[0] @ u_) > 0 else -r_[0]
            q_ = np.mean([l_.interpolate(l_.project(m_)).coords[0] for l_ in _gz], axis=0)
            if turn(v_, np.asarray(u_, float)) > 3 or np.linalg.norm(q_ - p_) > 5:
                print(f"REGELN 1.17 Halt {nodes[nid]['name']} am Gleis ausgerichtet ({turn(v_, np.asarray(u_, float)):.1f} Grad, {np.linalg.norm(q_ - p_):.1f} px)")
                HALT_AT[nid] = (q_, v_, k)
            continue
        c_ = np.asarray(g_["lines"][0], float); i_ = int(np.argmax(np.hypot(*np.diff(c_, axis=0).T))); A_, B_ = c_[i_], c_[i_ + 1]
        if np.linalg.norm(B_ - A_) < 60: continue
        s_ = min(max(LineString(c_).project(m_) / (LineString(c_).length or 1), 0.2), 0.8) if len(_hl) == 1 else (_hl.index(nid) + 1) / (len(_hl) + 1)
        q_ = A_ + (B_ - A_) * s_; v_ = (B_ - A_) / np.linalg.norm(B_ - A_)
        q_ = np.mean([l_.interpolate(l_.project(_Pt(q_))).coords[0] for l_ in _gz], axis=0)
        print(f"REGELN 1.17 Halt {nodes[nid]['name']} auf das gerade Gleis gelegt ({p_[0]:.0f}/{p_[1]:.0f} -> {q_[0]:.0f}/{q_[1]:.0f})"); HALT_AT[nid] = (q_, v_, k)
print(f"  Spurwechsel gezeichnet: {XO_N[0]}")
# Stösse zwischen Strecken an Abzweigen (Vauseyon 20.10.: "Doppelspur Achsabstand springt oder Winkel"): enden zwei Linien
# verschiedener Strecken fast am selben Punkt in ähnlicher Richtung, werden beide Enden auf den Mittelpunkt gelegt und
# die Linie dort zusammengeführt (eine Linie mit Ausrundung statt zwei Stummel)
def _stoesse():
    if L0.get("ohne_stossglaettung"): return
    E_ = []
    for k, (r_, l_, c_, w_) in enumerate(DEFER_L):
        if len(l_) < 2: continue
        for e_ in (0, -1):
            p_ = np.asarray(l_[e_], float); q_ = np.asarray(l_[1 if e_ == 0 else -2], float)
            d_ = p_ - q_; n_ = np.linalg.norm(d_)
            if n_ > 1e-6: E_.append((k, e_, id(r_), p_, d_ / n_, c_))
    # 1.12.2026 (Aarburg Süd, Daniel: «das linke Gleis von Aarburg ist nicht richtig angebunden»): Paare nach bester Fortsetzung,
    # nicht nach Reihenfolge – das gerade durchgehende Gleis (Aarburg–Zofingen) geht vor dem Abzweig (Kriegsschlaufe 30°);
    # ein schon gerade anschliessendes Paar belegt seine beiden Enden (sonst nahm der Abzweig das durchgehende Gleis weg)
    kand = []
    for i, (ka, ea, ra, pa, da, ca) in enumerate(E_):
        for j, (kb, eb, rb, pb, db, cb) in enumerate(E_):
            if j <= i or rb == ra or ca != cb: continue
            dist = np.linalg.norm(pa - pb); c_ = float(da @ -db)
            if dist > 0.7 * TG or c_ < math.cos(math.radians(35)): continue
            kand.append(((1 - c_) * 100 + dist, i, j, dist, c_))
    used, paare = set(), []
    for _, i, j, dist, c_ in sorted(kand):
        if i in used or j in used: continue
        used |= {i, j}
        if dist < 0.05 and c_ > 0.999: continue           # schon durchgehend: nichts zu tun, Enden bleiben belegt
        ka, ea = E_[i][0], E_[i][1]; kb, eb = E_[j][0], E_[j][1]
        paare.append((ka, ea, kb, eb))
    merged = set()
    for ka, ea, kb, eb in paare:
        if ka in merged or kb in merged: continue
        la = [np.asarray(p_, float) for p_ in DEFER_L[ka][1]]; lb = [np.asarray(p_, float) for p_ in DEFER_L[kb][1]]
        if ea == 0: la = la[::-1]
        if eb == -1: lb = lb[::-1]
        m_ = (la[-1] + lb[0]) / 2
        neu = la[:-1] + [m_] + lb[1:]
        r_, _, c_, w_ = DEFER_L[ka]; DEFER_L[ka] = (r_, neu, c_, w_); DEFER_L[kb] = (DEFER_L[kb][0], [], c_, w_)
        merged |= {ka, kb}
    if paare: print(f"  Stösse an Abzweigen zusammengeführt: {len(merged) // 2}")
_stoesse()
def _durchgehend():
    """1.12.2026 (Aarburg Süd, Daniel: «das linke Gleis von Aarburg ist nicht richtig angebunden»): endet Linie A genau an einem
    Knick von Linie B und setzt dort B's Stück davor gerade fort, ist A+B-davor das durchgehende Gleis und B-danach der Abzweig
    (Weiche dort, mit Ausrundung). Vorher lief B durch (Zofingen -> Kriegsschlaufe) und A (Aarburg Gl. links) endete als Stummel."""
    if L0.get("ohne_durchgehend"): return
    n_ = 0
    for ka in range(len(DEFER_L)):
        ra_, la_, ca_, wa_ = DEFER_L[ka]
        if len(la_) < 2: continue
        for ea in (0, -1):
            la_ = DEFER_L[ka][1]
            if len(la_) < 2: break
            pa = np.asarray(la_[ea], float); qa = np.asarray(la_[1 if ea == 0 else -2], float)
            da = (pa - qa) / (np.linalg.norm(pa - qa) or 1)            # Richtung von A in den Endpunkt hinein
            for kb in range(len(DEFER_L)):
                rb_, lb_, cb_, wb_ = DEFER_L[kb]
                if kb == ka or cb_ != ca_ or len(lb_) < 3: continue
                L_ = [np.asarray(p_, float) for p_ in lb_]
                for iv in range(1, len(L_) - 1):
                    v = L_[iv]
                    if np.linalg.norm(v - pa) > 1.0: continue
                    u_in = (v - L_[iv - 1]) / (np.linalg.norm(v - L_[iv - 1]) or 1)
                    u_out = (L_[iv + 1] - v) / (np.linalg.norm(L_[iv + 1] - v) or 1)
                    if float(u_in @ u_out) > math.cos(math.radians(15)): continue        # kein Knick
                    for vor, nach, u_ in ((L_[:iv + 1], L_[iv:], u_in), (L_[iv:][::-1], L_[:iv + 1][::-1], -u_out)):
                        if float(da @ -u_) < 0.995: continue                     # A setzt dieses Stück nicht gerade fort
                        A_ = [np.asarray(p_, float) for p_ in la_]
                        if ea == 0: A_ = A_[::-1]                                # A endet am Knick
                        durch = list(vor[:-1]) + [v] + A_[::-1][1:]
                        r_ = 1.25 * TG
                        abzw = [v - u_ * r_] + list(nach)
                        DEFER_L[ka] = (ra_, durch, ca_, wa_); DEFER_L[kb] = (rb_, abzw, cb_, wb_)
                        n_ += 1; break
                    else: continue
                    break
                else: continue
                break
    if n_: print(f"  durchgehendes Gleis statt Abzweig an Knicken: {n_}")
_durchgehend()
def _abzweig_ausrunden():
    """1.12.2026 (Aarburg Süd, Kriegsschlaufe): endet ein Gleis schräg (15–75°) an einem durchgehenden Gleis, beginnt es dort mit
    einem kurzen Stück auf dem durchgehenden Gleis, damit die Weiche wie überall ausgerundet ist (REGELN 1.2) statt spitz anzustossen."""
    if L0.get("ohne_abzweig_ausrunden"): return
    def _u(a, b):
        d_ = np.asarray(b, float) - np.asarray(a, float); n_ = np.linalg.norm(d_); return d_ / n_ if n_ > 1e-6 else None
    n_ = 0
    for kb in range(len(DEFER_L)):
        rb_, lb_, cb_, wb_ = DEFER_L[kb]
        if len(lb_) < 2: continue
        for eb in (0, -1):
            lb_ = DEFER_L[kb][1]
            p = np.asarray(lb_[eb], float); w = _u(p, lb_[1 if eb == 0 else -2])
            if w is None: continue
            dirs = []
            for ka, (ra_, la_, ca_, wa_) in enumerate(DEFER_L):
                if ka == kb or ca_ != cb_ or len(la_) < 2: continue
                for i_, q_ in enumerate(la_):
                    if np.linalg.norm(np.asarray(q_, float) - p) > 1.0: continue
                    if i_ > 0: dirs.append(_u(p, la_[i_ - 1]))
                    if i_ < len(la_) - 1: dirs.append(_u(p, la_[i_ + 1]))
            dirs = [d_ for d_ in dirs if d_ is not None]
            durch = [d_ for d_ in dirs if any(float(d_ @ e_) < -0.995 for e_ in dirs)]
            cand = [d_ for d_ in durch if math.cos(math.radians(75)) < float(d_ @ w) < math.cos(math.radians(15))]
            if not cand: continue
            d_ = max(cand, key=lambda d_: float(d_ @ w))
            s_ = p - d_ * 1.25 * TG
            neu = [s_] + [np.asarray(q_, float) for q_ in (lb_ if eb == 0 else lb_[::-1])]
            DEFER_L[kb] = (rb_, neu if eb == 0 else neu[::-1], cb_, wb_); n_ += 1
    if n_: print(f"  Abzweige an durchgehenden Gleisen ausgerundet: {n_}")
_abzweig_ausrunden()
def _dp(pts, eps=1.6):       # kleine Versätze in einer Linie weg (Vauseyon 20.10.: Knubbel an Stössen)
    if len(pts) < 3: return pts
    a_, b_ = np.asarray(pts[0], float), np.asarray(pts[-1], float); L_ = np.linalg.norm(b_ - a_) or 1e-9
    dd_ = [abs(float((b_ - a_)[0] * (np.asarray(p_, float) - a_)[1] - (b_ - a_)[1] * (np.asarray(p_, float) - a_)[0])) / L_ for p_ in pts[1:-1]]   # 2D-Kreuzprodukt (numpy 2: np.cross nur 3D)
    i_ = int(np.argmax(dd_)) + 1
    return _dp(pts[:i_ + 1], eps)[:-1] + _dp(pts[i_:], eps) if dd_[i_ - 1] > eps else [pts[0], pts[-1]]
for r_, l_, c_, w_ in DEFER_L:
    _CUR[0] = r_
    if len(l_) > 1: path(_dp([np.asarray(p_, float) for p_ in l_]) if not L0.get("ohne_glaettung") else l_, c_, w_)
_CUR[0] = None
# verbundene Pfeile (Verkettung): dünnes Gleis von Spitze zu Spitze, Farbe wie die Strecke zwischen den beiden Plänen
for (a_n, b_n), pts_ in PF_LINIEN:
    _CUR[0] = next((r_ for r_ in routes if {r_["a"], r_["b"]} == {a_n, b_n}), next((r_ for r_ in routes if a_n in (r_["a"], r_["b"])), None))
    path(pts_, BK, 1.3)
_CUR[0] = None
# Kreuzungen ohne Verbindung (Hinweis Region Olten 15.10.: "Unterführungssymbol?"): obere Strecke mit Brückenflügeln,
# untere unterbrochen. Oben/unten aus OSM (bridge/tunnel/layer der Gleise am Kreuzungspunkt).
def _bruecke(X, Lo, co, wo, Lu, wu, tunnel=False, schwarz=()):
    """untere Strecke Lu mit Lücke, obere Lo durchgezogen mit Brückenflügeln (REGELN 2.5);
    tunnel: keine Flügel, dafür an der unteren Strecke beidseits das Portal (Daniel 3.12.2026)"""
    from shapely.geometry import LineString as _L2, Point as _Pt2
    from shapely.ops import substring as _sub, unary_union
    def richtung(Ls):      # Sehne über ±12 px: eine Stufe genau an der Kreuzung zählt nicht (RG1, Lengnau 232)
        l = min((_L2(l_) for l_ in Ls if len(l_) > 1), key=lambda l_: l_.distance(_Pt2(X))); t = l.project(_Pt2(X))
        a, b = (l.interpolate(min(max(t + d_, 0), l.length)) for d_ in (-12, 12)); v = np.array([b.x - a.x, b.y - a.y])
        return v / (np.linalg.norm(v) or 1)
    uo = richtung(Lo); no = np.array([-uo[1], uo[0]])
    uu = richtung(Lu)
    # Breite der oberen Strecke am Kreuzungspunkt
    offs = []
    for l in Lo:
        p_ = _L2(l).interpolate(_L2(l).project(_Pt2(X)))
        offs.append(float((np.array([p_.x, p_.y]) - X) @ no))
    lo_, hi_ = min(offs) - 5, max(offs) + 5
    sn = abs(float(uu @ no)) or 1.0
    # Lücke bis vor die Flügel, auch bei flacher Querung (Pin 7ahh 25.12.2026, Lengnau): die Ecke der unteren Linie zählt
    half = (hi_ - lo_) / 2 / sn + 3 if tunnel else ((hi_ - lo_) / 2 + 3 + wu / 2 * abs(float(uu @ uo))) / sn; cm = X + no * (lo_ + hi_) / 2
    # flache Querung (Rückfrage Daniel 26.12.2026 zu 7ahh: «dass das Gleis unter die Brücke führt»): das untere Gleis reicht bis an den Flügel
    flach = not tunnel and sn < 0.75
    if flach: half = ((hi_ - lo_) / 2 + 1 + wu / 2 * abs(float(uu @ uo))) / sn + 2
    weiss_ = []
    for l in Lu:      # untere Strecke: Lücke (nur Gleise, die die obere Strecke wirklich kreuzen; Rothrist 20.10.)
        if len(l) < 2 or not any(len(l2_) > 1 and _L2(l).intersects(_L2(l2_)) for l2_ in Lo): continue
        # Lücke am Schnittpunkt dieses Gleises, dem Gleis entlang (vorher am Lot der Mitte: bei schräger Querung mehrerer Gleise daneben)
        l_ = _L2(l); t_ = np.mean([l_.project(g_) for l2_ in Lo if len(l2_) > 1 for x_ in [l_.intersection(_L2(l2_))] for g_ in getattr(x_, "geoms", [x_]) if g_.geom_type == "Point" and not g_.is_empty] or [l_.project(_Pt2(cm))])
        weiss_.append(_sub(l_, max(t_ - half, 0), min(t_ + half, l_.length)))
        out.append('<path d="M' + "L".join(f"{x_:.1f},{y_:.1f}" for x_, y_ in weiss_[-1].coords) + f'" stroke="#fff" stroke-width="{wu + 3.5:.1f}" fill="none"/>')
    for i_, l in enumerate(Lo):      # obere Strecke darüber neu (reines Gütergleis schwarz wie auf der Strecke, REGELN 1.21)
        p_ = _L2(l).project(_Pt2(cm)); Ll = _L2(l)
        # Knick in der Nähe ganz mitnehmen (gleiche Ausrundung wie das Original, Rothrist 20.10.: Knubbel/Kerbe)
        _cum = np.r_[0, np.cumsum(np.hypot(*np.diff(np.asarray(l, float), axis=0).T))][1:-1]
        _q0, _q1 = p_ - half - 3, p_ + half + 3
        # so weit, wie die Lücke die obere Strecke überdeckt (untere läuft im Versatz fast gleich: Baden – Wettingen, RG2 25.12.2026)
        for w_ in weiss_:
            x_ = Ll.intersection(w_.buffer((wu + 3.5) / 2 + 1))
            for g_ in getattr(x_, "geoms", [x_]):
                if g_.is_empty or g_.geom_type != "LineString": continue
                ts_ = [Ll.project(_Pt2(c_)) for c_ in g_.coords]
                if min(ts_) < p_ + 60 and max(ts_) > p_ - 60 and (min(ts_) < _q0 - 0.5 or max(ts_) > _q1 + 0.5): _q0, _q1 = min(_q0, min(ts_) - 1), max(_q1, max(ts_) + 1)
        for _ in range(4):
            _q0 = min([_q0] + [v_ - 15 for v_ in _cum if _q0 - 15 < v_ < p_])
            _q1 = max([_q1] + [v_ + 15 for v_ in _cum if p_ < v_ < _q1 + 15])
        q = _sub(Ll, max(0, _q0), min(Ll.length, _q1))
        path([np.array(c_) for c_ in q.coords], *((BK, 1.3) if i_ < len(schwarz) and schwarz[i_] else (co, wo)))
        if i_ < len(schwarz) and schwarz[i_] and out[-1].startswith("<path "): out[-1] = out[-1].replace("<path ", '<path data-fluegel="1" ', 1)      # bleibt über der Lücke
    if tunnel == "luecke": return
    if tunnel:
        nu = np.array([-uu[1], uu[0]])      # Portal öffnet nach aussen wie im Bahnhofplan (Pin 9rx8 25.12.2026)
        for l in Lu:
            p_ = _L2(l).interpolate(_L2(l).project(_Pt2(cm))); pc = np.array([p_.x, p_.y])
            for sg_ in (-1, 1):
                e_ = pc + sg_ * uu * half
                out.append('<path d="M' + "L".join(f"{q_[0]:.1f},{q_[1]:.1f}" for q_ in (e_ + sg_ * uu * 2.1 - nu * 3.8, e_ - nu * 2.5, e_ + nu * 2.5, e_ + sg_ * uu * 2.1 + nu * 3.8)) + '" fill="none" stroke="#8a8a8a" stroke-width="1" data-portal="osm"/>')
        return
    ln_ = ln0_ = half * abs(float(uu @ uo)) + 6      # Brückenflügel beidseits der oberen Strecke
    # flache Querung: Flügel so kurz, dass seine Haken die untere Strecke nicht berühren (Pin 7ahh)
    rest_ = [_L2(l).difference(unary_union([w_.buffer(0.05) for w_ in weiss_])) for l in Lu if len(l) > 1]
    def _frei(ln):
        return all(r_.distance(_L2([X + no * o_ + uo * v_ * ln, X + no * (o_ + sg_ * 4) + uo * v_ * (ln + 3)])) > wu / 2 + 2
                   for sg_, o_ in ((-1, lo_ - 1), (1, hi_ + 1)) for v_ in (-1, 1) for r_ in rest_ if not r_.is_empty)
    ln_ = next((v_ for v_ in np.arange(ln_, 5.9, -0.5) if _frei(v_)), ln_)
    def _ueber(b0, sg_, v_):      # flache Querung: der Flügel reicht über alle unteren Gleise hinaus, sein Haken liegt neben ihnen
        ist_ = [_L2(l) for l in Lu if len(l) > 1]; oben_ = [_L2(l) for l in Lo if len(l) > 1]
        t_ = [float((np.array([g_.x, g_.y]) - b0) @ uo) * v_ for l in ist_ for x_ in [l.intersection(_L2([b0, b0 + uo * v_ * 60]))]
              for g_ in getattr(x_, "geoms", [x_]) if g_.geom_type == "Point" and not g_.is_empty]
        for q_ in np.arange(max(max(t_ + [3]) + 3, ln0_), max(t_ + [ln0_]) + 25, 0.5):
            e_ = b0 + uo * v_ * q_; h_ = _L2([e_, e_ + no * sg_ * 4 + uo * v_ * 3])
            if all(l.distance(h_) > wu / 2 + 1.5 for l in ist_):
                return q_ if all(l.distance(_L2([b0, e_])) > wo / 2 + 1.5 and l.distance(h_) > wo / 2 + 1.5 for l in oben_) else ln_
        return ln_
    for sg_, o_ in ((-1, lo_ - 1), (1, hi_ + 1)):
        b0 = X + no * o_; la_, lb_ = (_ueber(b0, sg_, v_) for v_ in (-1, 1)) if flach else (ln_, ln_); a0 = b0 - uo * la_; a1 = b0 + uo * lb_
        path([a0 + no * sg_ * 4 - uo * 3, a0, a1, a1 + no * sg_ * 4 + uo * 3], BK, 1.2)
        if out[-1].startswith("<path "): out[-1] = out[-1].replace("<path ", '<path data-fluegel="1" ', 1)      # Symbol, kein Gleis (wie bei den anderen Brücken; Prüfungen GE/HT7)
def _kreuzungen():
    from shapely.geometry import LineString as _L2, Point as _Pt2
    n_br = 0
    pts_nodes = [np.asarray(pos[n], float) for n in pos]
    for i1 in range(len(RLINES)):
        for i2 in range(i1 + 1, len(RLINES)):
            r1, L1, c1, w1 = RLINES[i1]; r2, L2, c2, w2 = RLINES[i2]
            hits = []
            for l1 in L1:
                for l2 in L2:
                    if len(l1) < 2 or len(l2) < 2: continue
                    x_ = _L2(l1).intersection(_L2(l2))
                    for g in getattr(x_, "geoms", [x_]):
                        if g.is_empty or g.geom_type != "Point": continue
                        p = np.array([g.x, g.y])
                        if os.environ.get("KRDBG"): print("   hit", nodes[r1["a"]]["name"], nodes[r1["b"]]["name"], "/", nodes[r2["a"]]["name"], nodes[r2["b"]]["name"], p.round(), round(min(np.linalg.norm(p - q) for q in pts_nodes)))
                        if min(np.linalg.norm(p - q) for q in pts_nodes) < 30: continue
                        hits.append(p)
            if not hits: continue
            cl = []
            for p in hits:
                for c in cl:
                    if np.linalg.norm(c[0] - p) < 45: c.append(p); break
                else: cl.append([p])
            for c in cl:
                X = np.mean(c, axis=0)
                # oben/unten aus OSM
                g1, g2 = _RPT.get(id(r1)), _RPT.get(id(r2))
                if g1 is None or g2 is None or len(g1) < 2 or len(g2) < 2: continue
                gx = _L2(g1).intersection(_L2(g2))
                gp = [g for g in getattr(gx, "geoms", [gx]) if not g.is_empty and g.geom_type == "Point"]
                if not gp: continue
                s1 = s2 = 0; t1, t2 = {}, {}
                _lev = _niveau
                def _zu(l_, G_):      # mittlerer Abstand des Ways zu den beiden Strecken bis 150 m um die Kreuzung (der kleinste ist an der Kreuzung
                    #                    für beide 0: Baden – Wettingen im Tunnel lag über der Linie von Baden Oberstadt; RG2, 25.12.2026)
                    q_ = l_.intersection(G_.buffer(150)); q_ = [q_.interpolate(t_, normalized=True) for t_ in np.linspace(0, 1, 9)]
                    return float(np.mean([_L2(g1).distance(v_) - _L2(g2).distance(v_) for v_ in q_]))
                for G_ in gp:
                    near = []
                    for w_ in _R:
                        ps_ = [_P[n_] for n_ in w_["nodes"]]
                        if len(ps_) < 2: continue
                        lw = _L2(ps_)
                        if lw.distance(G_) > 60: continue
                        near.append((w_, lw))
                    for ia in range(len(near)):
                        for ib in range(ia + 1, len(near)):
                            (wa, la), (wb, lb) = near[ia], near[ib]
                            if set(wa["nodes"]) & set(wb["nodes"]) or not la.crosses(lb): continue
                            va, vb = _lev(wa["tags"]), _lev(wb["tags"])
                            if va == vb: continue
                            # welche gehört zu welcher Strecke
                            da, db = _zu(la, G_), _zu(lb, G_)
                            if da < db: s1, s2, t1, t2 = va, vb, wa["tags"], wb["tags"]
                            else: s1, s2, t1, t2 = vb, va, wb["tags"], wa["tags"]
                            if os.environ.get("KRDBG"): print("    Paar", wa["id"], wb["id"], va, vb, round(da), round(db))
                if s1 == s2:        # die Kreuzung liegt ausserhalb der Daten (Abgang): Ebene der Rampe, die nur die eine Strecke trägt (RG1, Lengnau 232)
                    tg_ = {w_["id"]: w_["tags"] for w_ in _R}
                    def _rampe(r_):
                        n_ = next((x_ for x_, y_ in ((r_["a"], r_["b"]), (r_["b"], r_["a"])) if nodes[y_]["kind"] == "exit"), None)
                        an_ = anchor.get((id(r_["first"] if n_ == r_["a"] else r_["last"]), n_)) if n_ is not None else None
                        return max([_lev(tg_.get(x_, {})) for x_ in (an_ or {}).get("port_way", [])] or [0], key=abs)
                    s1, s2 = _rampe(r1), _rampe(r2)
                    if os.environ.get("KRDBG"): print("  Rampe", s1, s2)
                if s1 == s2:
                    if os.environ.get("KRDBG"): print("  Kreuzung ohne OSM-Ebene", nodes[r1["a"]]["name"], nodes[r1["b"]]["name"], "/", nodes[r2["a"]]["name"], nodes[r2["b"]]["name"], X.round())
                    continue
                (ro, Lo, co, wo), (ru, Lu, cu, wu) = (RLINES[i1], RLINES[i2]) if s1 > s2 else (RLINES[i2], RLINES[i1])
                # untere Strecke im Tunnel (REGELN 2.5): keine Flügel. Zeichnet die Strecke ihre Tunnelportale selbst, bleibt nur die Lücke
                ru_, tu_, to_ = (r2, t2, t1) if s1 > s2 else (r1, t1, t2)
                tun_ = tu_.get("tunnel") not in (None, "no") and to_.get("bridge") in (None, "no")
                if os.environ.get("KRDBG"): print("    unten", nodes[ru_["a"]]["name"], nodes[ru_["b"]]["name"], "Tunnel", tun_, len(TUN.get(id(ru_), [])))
                _bruecke(X, Lo, co, wo, Lu, wu, ("luecke" if TUN.get(id(ru_)) else True) if tun_ else False,
                         (r1 if s1 > s2 else r2).get("_schwarz", ()))
                n_br += 1
                if tun_ and TUN.get(id(ru_)) and id(ru_) in _RLT:
                    # REGELN 2.5 «Reihenfolge am Portal» (25.12.2026, Pin w5d1 Baden – Wettingen): das Portal liegt auch auf derselben Seite
                    # einer Kreuzung mit einer anderen Strecke wie in OSM
                    rl_ = _RLT[id(ru_)]; sk_ = [v_ for v_ in map(rl_.project, gp) if 30 < v_ < rl_.length - 30]      # ohne den gemeinsamen Bahnhof
                    l_ = _L2([tuple(map(float, q_)) for q_ in Lu[0]]); tk_ = l_.project(_Ptg(tuple(map(float, X))))
                    if len(sk_) == 1: _ORD_F[id(ru_)].append(tuple((sk_[0], np.array(l_.interpolate(tk_ + v_).coords[0])) for v_ in (-3, 3)))
    # Gleise derselben Strecke, die die Seite wechseln (4.1, Biel 265 unter 410)
    for r_, L_, c_, w_ in RLINES:
        u_ = r_["edges"][0].get("unten") if len(r_["edges"]) == 1 else None
        ea_ = r_["edges"][0]["a"]              # «unten» zählt am Bahnhof a der Kante; die Strecke kann andersherum laufen (Biel Ost)
        an_ = anchor.get((id(r_["edges"][0]), ea_)) if u_ else None
        if not an_: continue
        q_ = [pos[ea_] + np.asarray(p_, float) for p_ in an_["pts"]]
        tief = {k_ for k_, l_ in enumerate(L_) for i_ in u_ if min(np.linalg.norm(q_[i_] - l_[0]), np.linalg.norm(q_[i_] - l_[-1])) < 1.5}
        Lu, Lo = [L_[k_] for k_ in sorted(tief)], [l_ for k_, l_ in enumerate(L_) if k_ not in tief]
        P_ = [np.array([g_.x, g_.y]) for a_ in Lu for b_ in Lo for x_ in [_L2(a_).intersection(_L2(b_))] for g_ in getattr(x_, "geoms", [x_]) if g_.geom_type == "Point" and not g_.is_empty]
        if P_: _bruecke(np.mean(P_, axis=0), Lo, c_, w_, Lu, 1.6, r_["edges"][0].get("unten_tunnel")); n_br += 1
    print(f"  Kreuzungen mit Brücke: {n_br}")
if not os.environ.get("OHNE_KREUZUNG") and not OVR_LAGE.get("ohne_kreuzungen"): _kreuzungen()
# U-Abgang (Schritt M, 7.11.2026, Montreux): das U liegt im Bahnhofplan, eine Strecke desselben Bahnhofs kreuzt es
# ausserhalb des Kastens (Linie 121 unter der Schleife der Linie 120). Oben/unten aus OSM (Ebene der beiden Abgangsgleise);
# untere Linie mit Lücke, obere mit Brückenflügeln. Gleiche Ebene: beide durchgezogen (Gleisdurchschneidung, 6.11.).
def _u_kreuzungen():
    from shapely.geometry import LineString as _L2, Point as _Pt2
    n_u = 0
    def _lev(t_): return (1 if t_.get("bridge") not in (None, "no") else 0) - (1 if t_.get("tunnel") not in (None, "no") else 0) + float(t_.get("layer", 0) or 0)
    for n in [n for n in ids if nodes[n]["inset"]]:
        P = PORTS[n]; up = [p for p in P["ports"] if p.get("u")]
        if not up: continue
        svg = open(nodes[n]["inset"] + "_bare.svg").read()
        m_ = re.search(r'<path d="([^"]*)" stroke="([^"]*)"[^>]*data-u="1"', svg)
        if not m_: continue
        cx = (P["x_lo"] + P["x_hi"]) / 2; cy = (P["y_lo"] + P["y_hi"]) / 2; a_ = ROT.get(n, 0)
        nums = [float(v) for v in re.findall(r"-?[\d.]+", m_.group(1))]
        pts = [np.array(nums[i:i + 2]) for i in range(0, len(nums), 2)]
        poly = [pos[n] + rotv(np.array([(p_[0] - cx) * S, (p_[1] - cy) * S]), a_) for p_ in pts]
        if n in U_NEU: poly = U_NEU[n]          # REGELN 4.12: U-Weg im Regionalplan angepasst
        try: _W = {e["id"]: e["tags"] for e in json.load(open(nodes[n]["inset"] + ".json"))["elements"] if e["type"] == "way"}
        except Exception: _W = {}
        lev_u = _lev(_W.get(up[0].get("way"), {}))
        LU = _L2(poly); wu = 3.6 * 0.72
        for r, Ls, col, w in RLINES:
            if n not in (r["a"], r["b"]): continue
            e_ = r["first"] if r["a"] == n else r["last"]; an_ = anchor.get((id(e_), n))
            if not an_ or any(rf_ == up[0]["ref"] for rf_ in an_["refs"]): continue
            pw = [p for p in P["ports"] if not p.get("u") and p["ref"] in an_["refs"]]
            t_o = _W.get(pw[0]["way"], {}) if pw else {}
            lev_o = _lev(t_o) if pw else lev_u
            for l in Ls:
                if len(l) < 2: continue
                x_ = LU.intersection(_L2(l))
                for g in getattr(x_, "geoms", [x_]):
                    if g.is_empty or g.geom_type != "Point": continue
                    X_ = np.array([g.x, g.y])
                    def _ri(LL_):
                        d_ = LL_.project(_Pt2(X_)); a0 = LL_.interpolate(max(0, d_ - 2)); a1 = LL_.interpolate(min(LL_.length, d_ + 2))
                        v_ = np.array([a1.x - a0.x, a1.y - a0.y]); return v_ / (np.linalg.norm(v_) or 1)
                    uu_, uo_ = _ri(LU), _ri(_L2(l))
                    if lev_u == lev_o: continue
                    (uo, wo, co, uu, wu_) = (uu_, wu, m_.group(2), uo_, w) if lev_u > lev_o else (uo_, w, col, uu_, wu)
                    no = np.array([-uo[1], uo[0]]); sn = abs(float(uu @ no)) or 1.0; half = (wo / 2 + 3) / sn + 1.5
                    out.append(f'<path d="M{(X_ - uu * half)[0]:.1f},{(X_ - uu * half)[1]:.1f}L{(X_ + uu * half)[0]:.1f},{(X_ + uu * half)[1]:.1f}" stroke="#fff" stroke-width="{wu_ + 3.5:.1f}" fill="none"/>')
                    _lr = (wu_ + 3.5) / 2 / (abs(float(uu @ no)) or 1.0) + 2      # nur so weit, wie die Lücke die obere Linie anschneidet
                    _f = lambda q_: " ".join(f"{v_[0]:.1f},{v_[1]:.1f}" for v_ in q_)
                    a_l, b_l = X_ - uo * _lr, X_ + uo * _lr      # direkt ins SVG (nicht über path(): zählt nicht als Linie)
                    out.append(f'<path d="M{a_l[0]:.1f},{a_l[1]:.1f}L{b_l[0]:.1f},{b_l[1]:.1f}" stroke="{co}" stroke-width="{wo:.2f}" fill="none" data-fluegel="1"/>')
                    # untere Linie im Tunnel (Hinweis xntw 7.11.): nur Lücke, kein Brückensymbol
                    t_unten = t_o if lev_u > lev_o else _W.get(up[0].get("way"), {})
                    _fl = [] if t_unten.get("tunnel") not in (None, "no") else ((-1, -wo / 2 - 3), (1, wo / 2 + 3))
                    ln_ = half * abs(float(uu @ uo)) + 6
                    for sg_, o_ in _fl:
                        b0 = X_ + no * o_; a0 = b0 - uo * ln_; a1 = b0 + uo * ln_
                        q_ = [a0 + no * sg_ * 4 - uo * 3, a0, a1, a1 + no * sg_ * 4 + uo * 3]
                        out.append(f'<path d="M{_f(q_[:1])}L{_f(q_[1:2])}L{_f(q_[2:3])}L{_f(q_[3:])}" stroke="{BK}" stroke-width="1.2" fill="none" stroke-linecap="round" data-fluegel="1"/>')
                    n_u += 1
    if n_u: print(f"  U-Abgang-Kreuzungen: {n_u}")
if not os.environ.get("OHNE_KREUZUNG") and not OVR_LAGE.get("ohne_kreuzungen"): _u_kreuzungen()
# R5 (2.12.2026, Rothrist West, Pin e020, REGELN 2.5): eine Strecke, die einen Bahnhof über einen seitlichen Abgang verlässt,
# kreuzt noch im Kasten ein Gleis desselben Bahnhofs (Rothrist: Linie 400 im Tunnel unter Gl. 671 der 450). Im Bahnhofplan
# zeichnet T4 die Lücke am Abgangsstrich; im Regionalplan zeichnet netz_lage den Abgang, darum hier: Ebenen aus OSM
# (Way des Abgangs gegen Way des Bahnhofsgleises aus der ID-Schicht), untere Linie mit Lücke, obere durchgezogen,
# Brückenflügel nur, wenn das untere Gleis nicht im Tunnel liegt. Gleiche Ebene: nichts (Gleisdurchschneidung).
_AK_GL = {}; _AK_N = [0]
def _ak_gleise(n):
    """Bahnhofsgleise aus der ID-Schicht des bare-Plans im Regionalplan: [(Way, Linie, Farbe, Breite)], OSM-Tags je Way"""
    if n in _AK_GL: return _AK_GL[n]
    from shapely.geometry import LineString as _L3
    from svgpathtools import parse_path as _pp3
    P = PORTS[n]; cx = (P["x_lo"] + P["x_hi"]) / 2; cy = (P["y_lo"] + P["y_hi"]) / 2; a_ = ROT.get(n, 0)
    T_ = lambda q_: pos[n] + rotv(np.array([(q_[0] - cx) * S, (q_[1] - cy) * S]), a_)
    try:
        bd_ = open(nodes[n]["inset"] + "_bare.svg").read()
        _W = {e["id"]: e["tags"] for e in json.load(open(nodes[n]["inset"] + ".json"))["elements"] if e["type"] == "way"}
    except Exception:
        _AK_GL[n] = ([], {}, T_); return _AK_GL[n]
    gr_L = []                                    # gezeichnete Gleise mit Farbe und Breite (grün, schwarz, braun)
    for m_ in re.finditer(r'<path d="([^"]+)" stroke="(#[0-9a-fA-F]+)" stroke-width="([\d.]+)"', bd_):
        if m_.group(2).lower() in ("#fff", "#ffffff"): continue
        for sp in re.split(r"(?=M)", m_.group(1)):
            if not sp.strip(): continue
            try:
                q = _pp3(sp); L_ = q.length()
                if L_ > 0.5: gr_L.append((_L3([(q.point(t).real, q.point(t).imag) for t in np.linspace(0, 1, max(2, int(L_ / 3)))]), m_.group(2), float(m_.group(3))))
            except Exception: pass
    gl_ = []
    for m_ in re.finditer(r'<polyline points="([^"]+)"([^>]*)/>', bd_):
        w_ = re.search(r'data-w="(\d+)"', m_.group(2))
        if not w_: continue
        v_ = [float(z) for z in re.split(r"[\s,]+", m_.group(1).strip())]
        pl_ = list(zip(v_[0::2], v_[1::2]))
        if len(pl_) < 2: continue
        mid_ = _L3(pl_).interpolate(0.5, normalized=True)
        nah_ = min(gr_L, key=lambda g: g[0].distance(mid_)) if gr_L else None
        if nah_ is None or nah_[0].distance(mid_) > 1.5: continue
        gl_.append((int(w_.group(1)), _L3([tuple(T_(q_)) for q_ in pl_]), nah_[1], nah_[2] * 0.72))
    _AK_GL[n] = (gl_, _W, T_); return _AK_GL[n]
def _ak_weiss():
    """weisse Lücken, die schon im Regionalplan liegen (Strecken-Kreuzungen, U-Abgänge)"""
    erg_ = []
    for o_ in out:
        m_ = re.match(r'<path d="([^"]+)" stroke="#fff"', o_)
        if not m_: continue
        v_ = [float(z) for z in re.findall(r"-?[\d.]+", m_.group(1))]
        if len(v_) >= 4: erg_.append(list(zip(v_[0::2], v_[1::2])))
    return erg_
def _ak_lev(t_):
    try: lay_ = float(t_.get("layer", 0) or 0)
    except ValueError: lay_ = 0
    return (1 if t_.get("bridge") not in (None, "no") else 0) - (1 if t_.get("tunnel") not in (None, "no") else 0) + lay_
_AK_TUN = []          # Tunnel-Lücken im Regionalplan (zusammengefasst je unterem Gleis)
_RW_ID = None
def _ak_osm_kreuzer(po_, wo_):
    """OSM-Way derselben Linie wie der Abgang po_ (ref), höchstens 1.5 km vom Abgangsknoten, der den Way wo_ in OSM
    ohne gemeinsamen Knoten kreuzt (Tunnel oder Brücke); sonst None"""
    global _RW_ID
    from shapely.geometry import LineString as _L4
    if _RW_ID is None: _RW_ID = {w_["id"]: w_ for w_ in _R}
    wg_ = _RW_ID.get(wo_); ref_ = str(po_.get("ref") or "")
    if wg_ is None or not ref_: return None
    # das Bahnhofsgleis und seine direkt anschliessenden Ways (zwei Schritte, wie T4 ±40 px «Kette»)
    kette_ = [wg_]; ends_ = {wg_["nodes"][0], wg_["nodes"][-1]}
    for _ in range(2):
        neu_ = [v_ for v_ in _R if v_ not in kette_ and v_["tags"].get("railway") == wg_["tags"].get("railway")
                and {v_["nodes"][0], v_["nodes"][-1]} & ends_]
        kette_ += neu_; ends_ |= {q_ for v_ in neu_ for q_ in (v_["nodes"][0], v_["nodes"][-1])}
    kn_ = po_.get("knoten"); q0_ = _P.get(kn_) if kn_ is not None else None
    for w_ in _R:
        t_ = w_["tags"]
        if t_.get("tunnel") in (None, "no") and t_.get("bridge") in (None, "no"): continue
        if ref_ not in {x_.strip() for x_ in str(t_.get("ref", "")).split(";")}: continue
        ps_ = [_P[n_] for n_ in w_["nodes"] if n_ in _P]
        if len(ps_) < 2: continue
        if q0_ is not None and min(math.dist(q0_, p_) for p_ in ps_) > 1500: continue
        for v_ in kette_:
            if set(w_["nodes"]) & set(v_["nodes"]): continue
            pg_ = [_P[n_] for n_ in v_["nodes"] if n_ in _P]
            if len(pg_) > 1 and _L4(ps_).crosses(_L4(pg_)): return w_
    return None
def _ak_linie(n, po_, l, col, w):
    """eine Linie (Strecke oder freier Pfeil), die am seitlichen Abgang po_ des Bahnhofs n beginnt: Kreuzungen mit den Gleisen
    dieses Bahnhofs nach OSM-Ebene zeichnen (untere Linie Lücke, obere durchgezogen, Flügel ausser über Tunnel)"""
    from shapely.geometry import LineString as _L3, Point as _P3
    if L0.get("abgang_kreuzungen") is False or os.environ.get("OHNE_KREUZUNG") or OVR_LAGE.get("ohne_kreuzungen"): return
    gl_, _W, T_ = _ak_gleise(n)
    st_ = np.asarray(l[0], float); lev_a = _ak_lev(_W.get(po_["way"], {})); LR_ = _L3([tuple(p_) for p_ in l])
    for wo_, LG_, cg_, wg_ in gl_:
        if wo_ == po_["way"]: continue
        if not LR_.crosses(LG_): continue
        lev_a, t_ab_ = _ak_lev(_W.get(po_["way"], {})), _W.get(po_["way"], {}); tw_ = None
        if _ak_lev(_W.get(wo_, {})) == lev_a:
            # wie T4 im Bahnhofplan (T0 20.12.2026, Aarau West): gleich hoch – dann zählt ein Way derselben Linie, der das
            # Bahnhofsgleis in OSM wirklich kreuzt (540 im Tunnel 313264477 unter der 650; der Abgangs-Way selbst liegt oben)
            _x2 = _ak_osm_kreuzer(po_, wo_)
            if _x2 is None: continue
            lev_a, t_ab_ = _ak_lev(_x2["tags"]), _x2["tags"]; tw_ = _x2["id"]
            if _ak_lev(_W.get(wo_, {})) == lev_a: continue
        x_ = LR_.intersection(LG_)
        for g in getattr(x_, "geoms", [x_]):
            if g.is_empty or g.geom_type != "Point" or g.distance(_P3(st_)) < 3: continue
            X_ = np.array([g.x, g.y])
            if any(_L3(q_).distance(g) < 6 for q_ in _ak_weiss()): continue      # Kreuzung schon gezeichnet (U-Abgang, Montreux 121)
            def _ri(LL_):
                d_ = LL_.project(_P3(X_)); a0 = LL_.interpolate(max(0, d_ - 2)); a1 = LL_.interpolate(min(LL_.length, d_ + 2))
                v_ = np.array([a1.x - a0.x, a1.y - a0.y]); return v_ / (np.linalg.norm(v_) or 1)
            if lev_a < _ak_lev(_W.get(wo_, {})): uu, wu_, uo, wo, co, t_unten, t_oben, LU_, ku_ = _ri(LR_), w, _ri(LG_), wg_, cg_, t_ab_, _W.get(wo_, {}), LR_, (n, "a", po_["way"], round(float(st_[0]), 1))
            else: uu, wu_, uo, wo, co, t_unten, t_oben, LU_, ku_ = _ri(LG_), wg_, _ri(LR_), w, col, _W.get(wo_, {}), t_ab_, LG_, (n, "g", wo_)
            # Masse wie T4 im Bahnhofplan (Lücke ±10 Plan-px, Strich +4 px), auf den Regionalmassstab
            no = np.array([-uo[1], uo[0]]); sn = abs(float(uu @ no)) or 1.0; half = 10 * S
            _lr = (wu_ + 4 * S) / 2 / sn + 2
            a_l, b_l = X_ - uo * _lr, X_ + uo * _lr
            strich_ = f'<path d="M{a_l[0]:.1f},{a_l[1]:.1f}L{b_l[0]:.1f},{b_l[1]:.1f}" stroke="{co}" stroke-width="{wo:.2f}" fill="none" data-fluegel="1"/>'
            tun_ = t_unten.get("tunnel") not in (None, "no") and t_oben.get("bridge") in (None, "no")
            if tun_:
                # REGELN 2.5 (Daniel 3.12.2026: «keine Brücke über Tunnel, aber dann hat das Portal gefehlt»): Tunnel = Lücke mit
                # Portalen wie T4 im Bahnhofplan; Kreuzungen am selben unteren Gleis bis 40 Plan-px: ein Tunnel
                # derselbe OSM-Tunnel-Way ist ein Tunnel, auch über 40 Plan-px (T0 20.12.2026, Aarau West)
                t_ = LU_.project(_P3(X_)); e_ = next((e for e in _AK_TUN if e["k"] == ku_ and (min(abs(t_ - v) for v in e["t"]) < 40 * S
                                                                                       or (tw_ is not None and e.get("tw") == tw_))), None)
                if e_ is None: e_ = {"k": ku_, "t": [], "i": [], "s": [], "tw": tw_}; _AK_TUN.append(e_)
                for k_ in e_["i"]: out[k_] = ""
                e_["t"].append(t_); e_["s"].append(strich_); e_["i"] = []
                ta_, tb_ = min(e_["t"]) - half, max(e_["t"]) + half
                def _am(v):                      # über die Enden gerade verlängert
                    if 0 <= v <= LU_.length: return LU_.interpolate(v)
                    c0, c1 = (LU_.coords[0], LU_.coords[1]) if v < 0 else (LU_.coords[-1], LU_.coords[-2])
                    u0 = np.array(c0) - np.array(c1); u0 = u0 / (np.linalg.norm(u0) or 1); d0 = -v if v < 0 else v - LU_.length
                    return _P3(c0[0] + u0[0] * d0, c0[1] + u0[1] * d0)
                vv_ = [_am(v) for v in np.linspace(ta_, tb_, 8)]
                e_["i"].append(len(out)); out.append(f'<path d="M{vv_[0].x:.1f},{vv_[0].y:.1f}' + "".join(f"L{p_.x:.1f},{p_.y:.1f}" for p_ in vv_[1:]) + f'" stroke="#fff" stroke-width="{wu_ + 4 * S:.1f}" fill="none"/>')
                for tp_, sg_ in ((ta_, -1), (tb_, 1)):
                    p_ = _am(tp_); q_ = _am(tp_ + 1); r_ = _am(tp_ - 1)
                    u_ = np.array([q_.x - r_.x, q_.y - r_.y]); u_ = u_ / (np.linalg.norm(u_) or 1); n_ = np.array([-u_[1], u_[0]])
                    P_ = np.array([p_.x, p_.y]); h_ = wu_ / 2 + 4.2 * S
                    e0, e1 = P_ - n_ * h_, P_ + n_ * h_; f0 = e0 + u_ * sg_ * 5 * S - n_ * 3 * S; f1 = e1 + u_ * sg_ * 5 * S + n_ * 3 * S
                    e_["i"].append(len(out)); out.append(f'<path d="M{f0[0]:.1f},{f0[1]:.1f}L{e0[0]:.1f},{e0[1]:.1f}L{e1[0]:.1f},{e1[1]:.1f}L{f1[0]:.1f},{f1[1]:.1f}" fill="none" stroke="{PORTAL}" stroke-width="{1.4 * 0.72:.2f}" data-portal="1"/>')
                for st2_ in e_["s"]: e_["i"].append(len(out)); out.append(st2_)
            else:
                out.append(f'<path d="M{(X_ - uu * half)[0]:.1f},{(X_ - uu * half)[1]:.1f}L{(X_ + uu * half)[0]:.1f},{(X_ + uu * half)[1]:.1f}" stroke="#fff" stroke-width="{wu_ + 4 * S:.1f}" fill="none"/>')
                out.append(strich_)
                # Brückenflügel wie T4 im Bahnhofplan (±9 längs, Abstand Strich/2 + 3.5, Haken 3), auf den Regionalmassstab;
                # Strichstärke wie die Flügel im eingesetzten Bahnhofplan (1.2 · 0.72)
                _f = lambda q_: f"{q_[0]:.1f},{q_[1]:.1f}"
                for sg_ in (-1, 1):
                    o_ = wo / 2 + 3.5 * S
                    q0 = X_ - uo * 9 * S + no * sg_ * o_; q1 = X_ + uo * 9 * S + no * sg_ * o_
                    q_ = [q0 - uo * 3 * S + no * sg_ * 3 * S, q0, q1, q1 + uo * 3 * S + no * sg_ * 3 * S]
                    out.append(f'<path d="M{_f(q_[0])}L{_f(q_[1])}L{_f(q_[2])}L{_f(q_[3])}" stroke="{BK}" stroke-width="{1.2 * 0.72:.2f}" fill="none" data-fluegel="1"/>')
            _AK_N[0] += 1
            print(f"  R5 Abgang kreuzt Bahnhofsgleis: {nodes[n]['name']} Abgang {po_.get('ref')} (Way {po_['way']}) × Way {wo_}")
def _abgang_kreuzungen():
    for n in [n for n in ids if nodes[n]["inset"] and n in pos]:
        sp_ = [p for p in PORTS[n]["ports"] if p.get("kind") == "side" and not p.get("u") and p.get("way")]
        if not sp_: continue
        T_ = _ak_gleise(n)[2]
        for r, Ls, col, w in RLINES:
            if n not in (r["a"], r["b"]): continue
            for l in Ls:
                if len(l) < 2: continue
                if math.dist(l[-1], pos[n]) < math.dist(l[0], pos[n]): l = l[::-1]
                po_ = min(sp_, key=lambda p_: float(np.linalg.norm(T_((p_["x"], p_["y"])) - np.asarray(l[0], float))))
                # R5b (2.12.2026): die Strecke darf am Abgang wenige px versetzt beginnen (Bündel im Ebenenabstand, Rothrist Ost
                # 450: 5,8 px) – sonst fehlte die Lücke an der zweiten Kreuzung
                if float(np.linalg.norm(T_((po_["x"], po_["y"])) - np.asarray(l[0], float))) > L0.get("abgang_kreuzung_tol_px", 8.0): continue
                _ak_linie(n, po_, l, col, w)
_abgang_kreuzungen()
# Planfenster der Spurpläne und Nebengleise/Spurwechsel auf der freien Strecke (17.10., Hinweis "zwischen Stuhl und Bank":
# Schafis, Serrières–Neuchâtel, Olten–Dulliken). Fenster: spurplan_schema.py mit SPUR_FENSTER=1 -> <bahnhof>_fenster.json
_NB_GEZ = []; FEN_U = None; NEBEN_DONE = set(); NEBEN_N = [0]
if "_R" in globals():
    from shapely.geometry import LineString as _L5, Point as _P5
    from shapely.ops import unary_union as _uu5
    FEN_U = _fenster_xy(_xy)
def in_plan(p):
    return FEN_U is not None and FEN_U.contains(p)
def _spur(w_):
    """Spurweiten eines Ways (gauge «1000;1435» = beide); ohne Tag: narrow_gauge 1000, sonst 1435"""
    g_ = w_["tags"].get("gauge") or ("1000" if w_["tags"].get("railway") == "narrow_gauge" else "1435")
    return set(x_.strip() for x_ in g_.split(";") if x_.strip())
def _nebengleise():
    if "_R" not in globals() or FEN_U is None: return
    NEBEN_DONE.update(x_["way"] for v_ in XO.values() for x_ in v_ if x_.get("gez"))     # schon als Spurwechsel gezeichnet
    wl = {w_["id"]: _L5([_P[n_] for n_ in w_["nodes"]]) for w_ in _R if len(w_["nodes"]) > 1}
    wby = {w_["id"]: w_ for w_ in _R}
    rl_by = {id(r_): (L_, c_, w_) for r_, L_, c_, w_ in RLINES}
    # Linie, die der Regionalplan nicht zeigt (25.12.2026, Reste RG1, Biel: die 266 zweigt von der 260 Richtung Lyss in den Rangierbahnhof
    # ab): ihre Weiche steht als kurzer Anschluss mit Pfeil an der Strecke (REGELN 4.7), sonst fehlte sie im Plan (HT8b)
    _ref_gez = {f_ for r_ in routes for e_ in r_["edges"] for f_ in e_["refs"] if f_}
    _andere = {w_["id"] for w_ in _R if not w_["tags"].get("service") and w_["tags"].get("ref") and w_["tags"].get("railway") == "rail"
               and not _ref_gez & set(re.split(r"[;,/ ]+", w_["tags"]["ref"]))}
    for r in routes:
        _CUR[0] = r
        gp = _RPT.get(id(r))
        if gp is None or len(gp) < 2 or id(r) not in rl_by: continue
        G = _L5(gp); L = G.length
        lines, col, wd = rl_by[id(r)]
        if not lines: continue
        lines = [np.asarray(l_, float)[::-1] if math.dist(l_[0], pos[r["a"]]) > math.dist(l_[-1], pos[r["a"]]) else np.asarray(l_, float)
                 for l_ in lines]                     # jede Linie von a nach b
        # Hauptgleise dieser Strecke (OSM), ausserhalb der Spurpläne
        _pf_kn = {q_.get("knoten") for x_ in (r["a"], r["b"]) for q_ in (PORTS.get(x_) or {}).get("pfeile", [])}
        mains = []; _rf = {f_ for e_ in r["edges"] for f_ in e_["refs"] if f_}
        def _fremd(w_): return bool(_rf and w_["tags"].get("ref") and not _rf & set(re.split(r"[;,/ ]+", w_["tags"]["ref"])))
        for w_ in _R:
            if w_["tags"].get("service"): continue
            if _fremd(w_): continue      # Gleis einer anderen Linie (Biel 266): Anschluss dort ist keiner an dieser Strecke
            ln = wl.get(w_["id"])
            if ln is None or ln.length < 50 or ln.distance(G) > 40: continue
            pp = [_P[n_] for n_ in w_["nodes"]]
            if sum(1 for q_ in pp if G.distance(_P5(q_)) < 40) >= 0.5 * len(pp): mains.append(w_)
        _rs = collections.Counter(g_ for w_ in mains for g_ in _spur(w_))
        if _rs:                                   # Spur der Strecke (Meterspur/Normalspur): nur deren Gleise
            _sp = {_rs.most_common(1)[0][0]}; mains = [w_ for w_ in mains if _spur(w_) & _sp]
        else: _sp = None
        main_n = {}
        for w_ in mains:
            for n_ in w_["nodes"]: main_n.setdefault(n_, w_["id"])
        # freier Bereich in s: zwischen den Planfenstern der beiden Enden
        ss = np.arange(0, L, 10.0); free = [s_ for s_ in ss if not in_plan(G.interpolate(s_))]
        if len(free) < 3: continue
        sA, sB = min(free), max(free)
        def plan_at(s_, off=0.0):
            t_ = min(max((s_ - sA) / ((sB - sA) or 1), 0.0), 1.0)
            return _at(lines[0], t_)
        def geo_side(pt, s_):
            a_ = G.interpolate(max(s_ - 15, 0)); b_ = G.interpolate(min(s_ + 15, L))
            d_ = np.array([b_.x - a_.x, b_.y - a_.y]); v_ = np.array([pt[0] - a_.x, pt[1] - a_.y])
            return float(d_[0] * v_[1] - d_[1] * v_[0])          # >0 links (Karte, y nach Norden)
        # Komponenten aus Nebengleisen (service), die an Hauptgleise dieser Strecke anschliessen
        svc = [w_ for w_ in _R if w_["tags"].get("service") and w_["id"] not in NEBEN_DONE and wl.get(w_["id"]) is not None
               and wl[w_["id"]].distance(G) < 120 and (_sp is None or _spur(w_) & _sp)]
        _mref = {n_ for w_ in mains if _rf & set(re.split(r"[;,/ ]+", w_["tags"].get("ref", ""))) for n_ in w_["nodes"]}      # Gleise mit Liniennummer
        _aw = {w_["id"] for w_ in _R if w_["id"] in _andere and w_["id"] not in NEBEN_DONE and w_["id"] in wl and (_sp is None or _spur(w_) & _sp)
               and any(n_ in _SWN and n_ in _mref and not in_plan(_P5(_P[n_])) for n_ in (w_["nodes"][0], w_["nodes"][-1]))}
        while (_nx := {y_ for x_ in _aw for n_ in wby[x_]["nodes"] for y_ in _inc_R.get(n_, ()) if y_ in _andere and y_ in wl and not _OWN & set(wby[y_]["nodes"])} - _aw - NEBEN_DONE): _aw |= _nx      # ganze Linie, der Pfeil steht für sie
        svc += [wby[y_] for y_ in sorted(_aw)]
        adj = collections.defaultdict(set)
        for w_ in svc:
            for n_ in w_["nodes"]: adj[n_].add(w_["id"])
        _von, _nach = _spreizung(r, lines[0])
        def _sp_(s_): return float(np.interp(s_, _von, _nach)) if sA < s_ < sB else s_
        seen = set()
        for w0 in svc:
            if w0["id"] in seen: continue
            comp, todo = set(), [w0["id"]]
            while todo:
                x_ = todo.pop()
                if x_ in comp: continue
                comp.add(x_)
                for n_ in wby[x_]["nodes"]: todo += [y for y in adj[n_] if y not in comp]
            seen |= comp
            _hand = [h_ for h_ in L0.get("nebengleis_hand", []) if comp & set(h_["weg"])]
            if _hand:      # von Hand (Olten Ost 20.10.: Anschluss aus dem 531-Gleis Richtung Hauenstein)
                NEBEN_DONE.update(comp)
                for h_ in _hand:
                    if h_.get("_gez") or not h_.get("pts"): continue        # leere pts: Nebengleis bewusst weglassen
                    h_["_gez"] = True; path([np.array(p_, float) for p_ in h_["pts"]], BK, 1.3)
                    if h_.get("punkt", True): out.append(f'<circle cx="{h_["pts"][-1][0]:.1f}" cy="{h_["pts"][-1][1]:.1f}" r="{3.2 * S:.2f}" fill="{BK}"/>')
                    NEBEN_N[0] += 1; _zfs("hand_nebengleis", comp, r)
                continue
            att = [n_ for x_ in comp for n_ in wby[x_]["nodes"] if n_ in main_n]
            # TG1 (16.12.2026, Zweisimmen–Oeschseite): auch eine Weiche an einem Hauptgleis gleicher Spur, das nicht als Gleis
            # dieser Strecke erkannt ist (Ausweichgleis neben dem Streckengleis) – sonst wird die Schleife zum Stumpen
            for x_ in comp - _andere:
                for n_ in wby[x_]["nodes"]:
                    if n_ not in main_n and n_ in _SWN and any((_sp is None or _spur(wby[y_]) & _sp) and not _fremd(wby[y_]) for y_ in _thru.get(n_, ())):
                        main_n[n_] = min(y_ for y_ in _thru[n_] if (_sp is None or _spur(wby[y_]) & _sp) and not _fremd(wby[y_])); att.append(n_)
            # TG1 (16.12.2026, Selnau 259699992): endet die Anlage an einer Weiche, deren weitere Gleise nicht in den Daten der
            # Region liegen, führt sie aus dem Plan hinaus – kein Prellbock; bleibt «unsicher» (Befund HT8b), statt falsch gezeichnet
            # ... und eine Anlage, die an einem Hauptgleis einer anderen Strecke hängt (Weiche > 40 m neben dieser Strecke,
            # Verbindungskurve wie Zweisimmen–Oeschseite 655293896 zur Linie nach Lenk), ist kein Nebengleis dieser Strecke
            # (Les Deurres 49801712: auf Serrières–Vauseyon weit weg, die Nachbarstrecke Les Deurres–Vauseyon zeichnet ihn)
            if any(G.distance(_P5(_P[n_])) > 40 for n_ in att if n_ in _P): continue      # die Nachbarstrecke zeichnet sie, sonst keine
            _deg = collections.Counter(n_ for x_ in comp for n_ in (wby[x_]["nodes"][0], wby[x_]["nodes"][-1]))
            _mitt = {n_ for x_ in comp for n_ in wby[x_]["nodes"][1:-1]}          # Weiche mitten in einem anderen Gleis der Anlage: kein Ende
            if any(c_ == 1 and n_ in _SWN and n_ not in _mitt and n_ not in main_n and n_ not in _ANW and not (_inc_R.get(n_, set()) - comp) for n_, c_ in _deg.items()):
                NEBEN_DONE.update(comp); _zfs("unsicher", comp, r); continue
            if not att: continue
            # läuft die Anlage in ein Gleis weiter, das ein Bahnhofplan als Pfeil zeichnet, ist sie kein Stumpen (Biel 697/698): nicht
            # erfinden, der Pfeil steht im Plan
            if any(c_ == 1 and n_ not in main_n and any(wby[y_]["tags"].get("service") and _pf_kn & set(wby[y_]["nodes"]) for y_ in _inc_R.get(n_, set()) - comp if y_ in wby) for n_, c_ in _deg.items()):
                NEBEN_DONE.update(comp); _zfs("unsicher", comp, r); continue
            pts_all = [_P[n_] for x_ in comp for n_ in wby[x_]["nodes"]]
            if any(in_plan(_P5(_P[n_])) for n_ in att): continue           # Anschluss liegt im Spurplan: dort gezeichnet
            if any(n_ in _OWN for x_ in comp for n_ in wby[x_]["nodes"]): continue   # T0: eine Weiche davon zeichnet ein Bahnhofplan
            # HT9 (1.12.2026, Aarburg P21 4xdm): ein Anschluss, dessen Weichen alle hinter einem Ende dieser Strecke liegen,
            # gehört zur Nachbarstrecke (dort zeichnen, nicht hier an den Rand schieben)
            if all((G.project(_P5(_P[n_])) <= 1.0 or G.project(_P5(_P[n_])) >= L - 1.0) and G.distance(_P5(_P[n_])) > 8 for n_ in att):
                continue
            s_att = sorted({round(G.project(_P5(_P[n_])), 1) for n_ in att})
            s_all = [_sp_(min(max(G.project(_P5(q_)), sA), sB)) for q_ in pts_all if not in_plan(_P5(q_))] or [_sp_(G.project(_P5(_P[att[0]])))]
            NEBEN_DONE.update(comp)
            tracks_att = {main_n[n_] for n_ in att}
            # Verbindung zu einem Gleis ohne Liniennummer, das der Plan auf dieser Strecke nicht zeigt (25.12.2026, Biel – Biel Mett 1519295721:
            # Gleis B1 in den Rangierbahnhof): kein Spurwechsel, sondern Anschluss mit Pfeil am gezeichneten Gleis (REGELN 4.7)
            _weg = False
            if len(tracks_att) == 2 and len(lines) > 2:
                _mit = [n_ for n_ in att if n_ in _mref]
                _sm = G.project(_P5(_P[_mit[0]])) if _mit else 0; _pm = G.interpolate(_sm)
                _nr = [w_ for w_ in mains if wl[w_["id"]].distance(_pm) < 8 + 5 * len(lines)]
                _weg = len(set(_mit)) == 1 and sum(_mit[0] in w_["nodes"] or bool(_rf & set(re.split(r"[;,/ ]+", w_["tags"].get("ref", "")))) for w_ in _nr) >= 1
                if _weg: att = _mit; tracks_att = {main_n[_mit[0]]}
            if os.environ.get("NBDBG"): print("NB", nodes[r["a"]]["name"], nodes[r["b"]]["name"], sorted(comp), tracks_att, round(min(s_all)), round(max(s_all)), round(sA), round(sB))
            # Spurwechsel: kurze Verbindung zwischen zwei verschiedenen Hauptgleisen
            # (Länge in OSM, nicht in der gespreizten Strecke: Othmarsingen – Brunegg stand sonst als Schlaufe an einem Gleis, RG4 27.12.2026)
            if len(tracks_att) >= 2 and len(lines) >= 2 and min(max(s_all) - min(s_all), max(s_att) - min(s_att)) < 400:
                sides = sorted(((geo_side(_P[n_], G.project(_P5(_P[n_]))), G.project(_P5(_P[n_])), main_n[n_]) for n_ in att))
                (_, s_r, w_r), (_, s_l, w_l) = sides[0], sides[-1]          # rechtes / linkes Gleis (Karte)
                tm = (_sp_(np.mean([s_l, s_r])) - sA) / ((sB - sA) or 1)
                # liegt er dicht hinter dem Plan eines Bahnhofs, rückt er auf die freie Strecke statt wegzufallen (RG4 27.12.2026, Brugg 640)
                if not -0.02 < tm < 1.02: continue
                tm = min(max(tm, 0.03), 0.97)
                # Rang der beiden Gleise unter den OSM-Hauptgleisen an dieser Stelle (von rechts nach links)
                sm_ = float(np.mean([s_l, s_r])); pm_ = G.interpolate(sm_)
                here = sorted({w_["id"]: geo_side(np.array(wl[w_["id"]].interpolate(wl[w_["id"]].project(pm_)).coords[0]), sm_)
                               for w_ in mains if wl[w_["id"]].distance(pm_) < 8 + 5 * len(lines)}.items(), key=lambda t_: t_[1])
                rk = [w for w, _ in here]
                if w_r not in rk or w_l not in rk or len(rk) != len(lines):
                    if len(lines) != 2: NEBEN_DONE.difference_update(comp); _zfs("unsicher", comp, r); continue      # Zuordnung unsicher: bleibt Befund in Prüfung 4
                    i_r, i_l = 0, 1
                else: i_r, i_l = rk.index(w_r), rk.index(w_l)
                # Linien quer sortieren (Plan-Normale), links in der Karte = Plan-Normale gespiegelt (y nach unten)
                p0, d0 = _at(lines[0], tm); nv = np.array([d0[1], -d0[0]])     # Plan-Links bei y nach unten
                order = sorted(range(len(lines)), key=lambda j: float((_at(lines[j], tm)[0] - p0) @ nv))
                if i_r == i_l: continue
                Lr, Ll = lines[order[i_r]], lines[order[i_l]]
                # gleiche Stelle auf beiden Linien über Projektion (Linien sind verschieden lang)
                L1, L2 = (Lr, Ll) if s_r < s_l else (Ll, Lr)
                g1, g2 = _L5(L1), _L5(L2)
                pc = _P5(_at(lines[order[0]], tm)[0]); c1 = g1.project(pc); c2 = g2.project(pc)
                dq = g1.interpolate(c1).distance(g2.interpolate(c2)); run = dq / TAN60
                a1 = c1 - run / 2
                # Gegenstück über Projektion (gegenläufige Linien, Ligerz 20.10.: steiler Z-Spurwechsel)
                pts_ = [g1.interpolate(a1 - 7), g1.interpolate(a1), g2.interpolate(g2.project(g1.interpolate(a1 + run))),
                        g2.interpolate(g2.project(g1.interpolate(a1 + run + 7)))]
                # HT9 (1.12.2026, Gorgier–Concise): nicht über einen schon gesetzten Spurwechsel (sonst Schere/Kreuzung) –
                # längs verschieben, auf die Seite, auf der er in OSM liegt (Reihenfolge wie OSM)
                _mid = lambda P_: np.mean([q_.coords[0] for q_ in P_[1:3]], axis=0)
                _xo_hier = [(xo_["t"], np.asarray(xo_["mid"], float)) for xo_ in XO.get(id(r), []) if "mid" in xo_]
                for tg_, xm_ in _xo_hier:
                    if np.linalg.norm(_mid(pts_) - xm_) >= run + TG + 7: continue
                    sg_ = 1.0 if tm * 1.0 >= (tg_ * L - sA) / ((sB - sA) or 1) else -1.0
                    for k_ in range(1, 40):
                        a2_ = a1 + sg_ * 2.0 * k_
                        q2_ = [g1.interpolate(a2_ - 7), g1.interpolate(a2_), g2.interpolate(g2.project(g1.interpolate(a2_ + run))),
                               g2.interpolate(g2.project(g1.interpolate(a2_ + run + 7)))]
                        # Seite: in Linienrichtung a->b liegt der neue Spurwechsel vor/nach dem alten wie in OSM
                        rel_ = g1.project(_P5(tuple(_mid(q2_)))) - g1.project(_P5(tuple(xm_)))
                        if np.linalg.norm(_mid(q2_) - xm_) >= run + TG + 7 and rel_ * sg_ > 0:
                            pts_, a1 = q2_, a2_; break
                path([np.array(q_.coords[0]) for q_ in pts_], BK, 1.3)
                _ORD_F[id(r)].append(tuple(zip(sorted((s_r, s_l)), [np.array(q_.coords[0]) for q_ in pts_[1:3]])))
                NEBEN_N[0] += 1; _zfs("spurwechsel", comp, r, weg="NB", xy=[round(float(v_), 1) for v_ in np.mean([q_.coords[0] for q_ in pts_], axis=0)]); continue
            # Nebengleis / Anschluss: parallel neben dem äussersten Gleis auf seiner Seite
            sd = np.sign(np.mean([geo_side(q_, G.project(_P5(q_))) for q_ in pts_all])) or 1.0
            sa_, sb_ = min(s_all), max(s_all)
            ta, tb = (sa_ - sA) / ((sB - sA) or 1), (sb_ - sA) / ((sB - sA) or 1)
            if tb - ta < 0.02: tb = min(ta + 0.04, 0.98)
            ta, tb = max(ta, 0.03), min(tb, 0.97)
            pm, dm = _at(lines[0], (ta + tb) / 2); nv = np.array([dm[1], -dm[0]]) * sd       # Seite im Plan
            # äusserstes Gleis auf der Seite: geometrisch quer an derselben Stelle (Linien sind verschieden lang, Ligerz 20.10.)
            _pmP = _P5(tuple(pm))
            j_out = max(range(len(lines)), key=lambda j: float((np.array(_L5([tuple(q_) for q_ in lines[j]]).interpolate(
                _L5([tuple(q_) for q_ in lines[j]]).project(_pmP)).coords[0]) - pm) @ nv))
            Lo = lines[j_out]
            # wechselt ein Gleis der Strecke die Seite, liegt aussen nicht immer das Gleis mit der Weiche (Biel Ost – Mett, 265 unter 410)
            _ek = r["edges"][0] if len(r["edges"]) == 1 else {}
            _an = anchor.get((id(_ek), _ek["a"])) if _ek.get("unten") else None
            _gl = [i_ for i_, k_ in enumerate(_ek.get("osm_knoten", [])) if set(att) & k_] if _an else []
            if len(_gl) == 1:
                _q0 = pos[_ek["a"]] + np.asarray(_an["pts"][_gl[0]], float)
                j_out = min(range(len(lines)), key=lambda j: min(np.linalg.norm(_q0 - lines[j][0]), np.linalg.norm(_q0 - lines[j][-1])))
                Lo = lines[j_out]
            Lpx = float(np.sum(np.hypot(*np.diff(np.asarray(Lo, float), axis=0).T))) or 1
            off = 0.8 * TG; run = (off / TAN60) / Lpx
            def offp(t_):
                p_, d_ = _at(Lo, t_); n_ = np.array([d_[1], -d_[0]]) * sd
                if float(n_ @ nv) < 0: n_ = -n_          # Lo gegenläufig zu lines[0] (Ligerz 20.10.: Stummel quer über das Nachbargleis)
                return p_ + n_ * off
            ends_att = [(_sp_(G.project(_P5(_P[n_]))) - sA) / ((sB - sA) or 1) for n_ in att]
            a_att = any(abs(t_ - ta) < 0.03 for t_ in ends_att); b_att = any(abs(t_ - tb) < 0.03 for t_ in ends_att)
            if a_att and b_att and len(set(att)) == 1 and max(s_all) - min(s_all) > 20:          # kurzer Anschluss mit einer Weiche: nur das Ende an der Weiche
                a_att = abs(ends_att[0] - ta) <= abs(ends_att[0] - tb); b_att = not a_att
            if not b_att and not a_att:
                # HT9 (1.12.2026, Hägendorf): Weiche mitten im Nebengleis – Stumpen ab der Weiche zum ferneren Ende zeichnen,
                # nicht an einem beliebigen Ende anhängen (sonst liegt die Weiche im Plan auf der falschen Seite eines Spurwechsels)
                t_w = float(np.mean([min(max(t_, ta), tb) for t_ in ends_att]))
                if t_w - ta >= tb - t_w: tb, b_att = t_w, True
                else: ta, a_att = t_w, True
            _mn = 2 * run + 10 / Lpx                       # kurzer Stumpen: nicht zurückknicken (Aarburg 19.10.: Haken 90°)
            if tb - ta < _mn:
                if a_att and not b_att: tb = min(ta + _mn, 0.97); ta = min(ta, tb - _mn)
                elif b_att and not a_att: ta = max(tb - _mn, 0.03); tb = max(tb, ta + _mn)
                else: ta, tb = max(0.03, (ta + tb) / 2 - _mn / 2), min(0.97, (ta + tb) / 2 + _mn / 2)
            _pf = bool(_weg or comp & _andere or any(_ANW.get(n_) == "weiter" for x_ in comp for n_ in wby[x_]["nodes"]))       # Anlage geht weiter: Pfeil
            if a_att != b_att and _pf:
                # Anschluss mit Pfeil: seine Länge sagt nichts aus, kurz halten, damit der nächste daneben Platz hat (REGELN 4.7)
                _kz = max(_mn, (ANLAGE_PX - 21) / Lpx)          # Rest: Pfeilspitze 6 px und 15 px Luft (Prüfung GP)
                if a_att: tb = min(tb, ta + _kz)
                else: ta = max(ta, tb - _kz)
            def _seq(ta, tb):
                q = []
                if a_att: q += [_at(Lo, ta)[0]]
                q += [offp(ta + (run if a_att else 0))] + [offp(t_) for t_ in np.linspace(ta + run, tb - run, 6)[1:-1]] + [offp(tb - (run if b_att else 0))]
                if b_att: q += [_at(Lo, tb)[0]]
                return q
            # Regel R3 (Reihenfolge, Schafis 21.10.: "Anschlussgleis auf der Seite Biel der beiden Spurwechsel"): ein Nebengleis
            # bleibt auf derselben Seite jedes Spurwechsels dieser Strecke wie in OSM
            _ta0, _tb0 = ta, tb
            _LoL = _L5([tuple(q_) for q_ in Lo])
            _xo_t = [((xo_["t"] * L - sA) / ((sB - sA) or 1), _LoL.project(_P5(tuple(xo_["mid"]))) / Lpx) for xo_ in XO.get(id(r), []) if "mid" in xo_]
            _xo_t = [((_sp_(xo_["t"] * L) - sA) / ((sB - sA) or 1), p_) for xo_, (_, p_) in zip([x_ for x_ in XO.get(id(r), []) if "mid" in x_], _xo_t)]
            if os.environ.get("ORDDBG") and _xo_t: print("ORD", nodes[r["a"]]["name"], nodes[r["b"]]["name"], round(_ta0,3), round(_tb0,3), [(round(a,3), round(b,3)) for a, b in _xo_t], a_att, b_att)
            _tw_osm = [min(max(t_, 0.0), 1.0) for t_ in ends_att]          # OSM-Lage der Anschlussweichen (Anteil)
            _ha_t = [((_sp_(G.project(_P5((nodes[h_]["x"], nodes[h_]["y"])))) - sA) / ((sB - sA) or 1), _LoL.project(_P5(tuple(HALT_AT[h_][0]))) / Lpx)
                     for h_ in r.get("seq", [])[1:-1] if h_ in HALT_AT]
            def _ordnung_ok(q):
                t0_ = _LoL.project(_P5(tuple(q[0]))) / Lpx; t1_ = _LoL.project(_P5(tuple(q[-1]))) / Lpx
                lo_, hi_ = min(t0_, t1_), max(t0_, t1_); m_ = (4 + TG) / Lpx
                for tg_, tx_ in _xo_t:
                    if _tb0 < tg_ and hi_ > tx_ - m_: return False
                    if _ta0 > tg_ and lo_ < tx_ + m_: return False
                    # HT9 (1.12.2026, Hägendorf): auch die Anschlussweiche selbst liegt auf derselben Seite des Spurwechsels wie in OSM
                    for tw_, qa_ in ((tw_, q_) for tw_ in _tw_osm for q_, at_ in ((q[0], a_att), (q[-1], b_att)) if at_):
                        ta_p = _LoL.project(_P5(tuple(qa_))) / Lpx
                        if abs(tw_ - tg_) * L < 10: continue
                        if tw_ < tg_ and ta_p > tx_ - m_: return False
                        if tw_ > tg_ and ta_p < tx_ + m_: return False
                # auch auf derselben Seite jedes Halts wie in OSM (25.12.2026, Selzach: Anschluss westlich von Bellach)
                for th_, xh_ in _ha_t:
                    for tw_, qa_ in ((tw_, q_) for tw_ in _tw_osm for q_, at_ in ((q[0], a_att), (q[-1], b_att)) if at_):
                        if abs(tw_ - th_) * L > 20 and (tw_ - th_) * (_LoL.project(_P5(tuple(qa_))) / Lpx - xh_) <= 0: return False
                return True
            _knicke = [np.asarray(Lo[i_], float) for i_ in range(1, len(Lo) - 1)
                       if float(((np.asarray(Lo[i_], float) - Lo[i_ - 1]) / (np.linalg.norm(np.asarray(Lo[i_], float) - Lo[i_ - 1]) or 1))
                                @ ((np.asarray(Lo[i_ + 1], float) - Lo[i_]) / (np.linalg.norm(np.asarray(Lo[i_ + 1], float) - Lo[i_]) or 1))) < math.cos(math.radians(15))]
            # ... und nicht an einem Abzweig der freien Strecke: Enden anderer Linien, die auf Lo liegen (Weiche dort)
            _LoS = _L5([tuple(q_) for q_ in Lo])
            _knicke += [np.asarray(l_[e_], float) for r2_, L2_, _c, _w in RLINES for l_ in L2_ if len(l_) > 1 and l_ is not Lo
                        for e_ in (0, -1) if _LoS.distance(_P5(tuple(np.asarray(l_[e_], float)))) < 1.5
                        and _LoS.project(_P5(tuple(np.asarray(l_[e_], float)))) > 1.0 and _LoS.project(_P5(tuple(np.asarray(l_[e_], float)))) < _LoS.length - 1.0]
            if len(Lo) > 1:
                for e_ in (0, -1):
                    pe_ = np.asarray(Lo[e_], float)
                    if any(np.linalg.norm(np.asarray(l_[f_], float) - pe_) < 1.5 for r2_, L2_, _c, _w in RLINES if r2_ is not r for l_ in L2_ if len(l_) > 1 for f_ in (0, -1)):
                        _knicke.append(pe_)                       # Lo endet an einem Abzweig-Knoten (Aarburg Süd 9008)
            _streng = [True]
            def _stoert(q):
                if not _ordnung_ok(q): return True
                # 1.12.2026 (Aarburg, Daniel: «mitten in der Ausrundung»): Anschlussweiche nicht in der Ausrundung einer Weiche/eines Knicks
                for qa_, at_ in ((q[0], a_att), (q[-1], b_att)):
                    if at_ and any(np.linalg.norm(np.asarray(qa_, float) - k_) < 1.6 * TG for k_ in _knicke): return True
                sq_ = _L5([tuple(q_) for q_ in q]).buffer(5.5)
                qe_ = np.asarray(q[-1] if a_att else q[0], float); qd_ = qe_ - np.asarray(q[-2] if a_att else q[1], float)
                _qh = [tuple(q_) for q_ in q] if a_att and b_att else [tuple(q_) for q_ in (q if a_att else q[::-1])] + [tuple(qe_ + qd_ / (np.linalg.norm(qd_) or 1) * 6)]     # mit Pfeilspitze/Prellbock
                # 1.12.2026 (Hägendorf): nicht über die Perronbalken eines Halts (werden nach den Nebengleisen gezeichnet)
                for hp_, hd_, hk_ in HALT_AT.values():
                    hn_ = np.array([-hd_[1], hd_[0]]); hh_ = (hk_ - 1) / 2 * TG
                    for o_ in (-(hh_ + 6), hh_ + 6, -6, TG + 6):
                        if _L5([tuple(hp_ - hd_ * 15 + hn_ * o_), tuple(hp_ + hd_ * 15 + hn_ * o_)]).distance(_L5(_qh)) < 3.5:
                            return True
                # nicht im Spurwechsel abzweigen (Ligerz 20.10.: "nach dem Spurwechsel raus", wirkte wie Kreuzung)
                if any(np.linalg.norm(np.asarray(q_, float) - x_) < 4 + TG for x_ in _XOPTS for q_ in (q[0], q[-1])): return True
                if _pf and a_att != b_att and _streng[0]:          # der Pfeil zeigt nicht auf eine Strecke (Prüfung GP: 15 px), wenn Platz ist
                    _vor = _L5([_qh[-1], tuple(np.asarray(_qh[-1]) + qd_ / (np.linalg.norm(qd_) or 1) * 16)])
                    if any(_L5(l_).intersects(_vor) for _r, L2_, _c, _w in RLINES for l_ in L2_ if len(l_) > 1): return True
                if any(_L5(_qh).distance(o_) < 5.5 for o_ in _NB_GEZ): return True          # nicht auf ein schon gezeichnetes Nebengleis
                return any(_L5(l_).intersects(sq_) for r2_, L2_, _c, _w in RLINES for l_ in L2_ if len(l_) > 1 and l_ is not Lo
                           and not (r2_ is r and len(l_) == len(Lo) and np.allclose(l_, Lo))) or \
                       _L5([tuple(q_) for q_ in q[1:-1]] if len(q) > 3 else [tuple(q_) for q_ in q]).distance(_L5([tuple(q_) for q_ in Lo])) > 2 * TG
            for _streng[0] in ((True, False) if _pf else (False,)):          # zuerst mit freiem Platz vor dem Pfeil, sonst ohne
                seq, ok_ = _seq(ta, tb), True
                if not _stoert(seq): break
                # nicht weglassen (Aarburg 20.10.: "dazwischen geht noch ein Gleisanschluss raus"): entlang der Strecke
                # verschieben, bis er frei liegt (Weiche sichtbar vor genauer Lage)
                ok_ = False
                for sh_ in [k_ * sg_ for k_ in np.arange(0.02, 0.5, 0.02) for sg_ in (-1, 1)]:
                    ta2, tb2 = ta + sh_, tb + sh_
                    if ta2 < 0.03 or tb2 > 0.97: continue
                    q2 = _seq(ta2, tb2)
                    if not _stoert(q2): seq, ok_ = q2, True; break
                    if os.environ.get("NBDBG3"): print("NB3", round(sh_,2), np.round(q2[0],1), np.round(q2[-1],1))
                if not ok_:
                    # kürzer zeichnen (Schafis 21.10.: Platz zwischen Spurwechsel und Bahnhof knapp, Reihenfolge geht vor Länge)
                    # zuletzt in feinen Schritten: ein Platz, der nur auf 1 px passt, zählt auch (Selzach – Bellach, RG4 27.12.2026)
                    for f_, sc_ in ((0.6, 0.01), (0.4, 0.01), (0.25, 0.01), (0.25, 0.002)):
                        ln_ = max(_mn, (tb - ta) * f_)
                        for c_ in np.arange(0.04, 0.96, sc_):
                            ta2, tb2 = c_ - ln_ / 2, c_ + ln_ / 2
                            if ta2 < 0.03 or tb2 > 0.97: continue
                            q2 = _seq(ta2, tb2)
                            if not _stoert(q2): seq, ok_ = q2, True; break
                        if ok_: break
                if ok_: break
            if not ok_:
                if os.environ.get("NBDBG3"): print("NB3 weg", nodes[r["a"]]["name"], nodes[r["b"]]["name"])
                _zfs("weggelassen", comp, r); continue
            if os.environ.get("NBDBG"): print("NBSEQ", np.round(seq[0],1), np.round(seq[-1],1), [round(_L5(l_).distance(_sq), 1) for r2_, L2_, _c, _w in RLINES for l_ in L2_ if len(l_) > 1 and _L5(l_).distance(_sq) < 10])
            if os.environ.get("NBDBG2"): print("NB2", nodes[r["a"]]["name"], nodes[r["b"]]["name"], sorted(comp), sorted(tracks_att), [list(np.round(q_, 1)) for q_ in seq], "j_out", j_out, len(lines), "sd", sd, a_att, b_att, round(ta, 3), round(tb, 3))
            # TG1 (16.12.2026): Farbe der Strecke (REGELN 1.22, Meterspur braun – Lage «linienfarbe» nach Liniennummer)
            _nbc = next((L0.get("linienfarbe", {})[wby[y_]["tags"]["ref"]] for y_ in sorted(tracks_att) if y_ in wby
                         and wby[y_]["tags"].get("ref") in L0.get("linienfarbe", {})), BK)
            path(seq, _nbc, 1.3); _NB_GEZ.append(_L5([tuple(q_) for q_ in seq]))
            _ORD_F[id(r)].append(((min(s_att) if a_att else sa_, np.asarray(seq[0], float)), (max(s_att) if b_att else sb_, np.asarray(seq[-1], float))))
            if not (a_att and b_att):          # Stumpengleis: Endpunkt
                q_ = seq[-1] if a_att else seq[0]
                if _pf:          # Anlage geht weiter: Pfeil statt Prellbock (REGELN 4.7)
                    d_ = np.asarray(q_, float) - np.asarray(seq[-2] if a_att else seq[1], float); d_ = d_ / (np.linalg.norm(d_) or 1); m_ = np.array([-d_[1], d_[0]])
                    p_ = [np.asarray(q_, float) + d_ * 6, np.asarray(q_, float) - d_ * 1.5 + m_ * 2.8, np.asarray(q_, float) - d_ * 1.5 - m_ * 2.8]
                    out.append(f'<path d="M{p_[0][0]:.1f},{p_[0][1]:.1f}L{p_[1][0]:.1f},{p_[1][1]:.1f}L{p_[2][0]:.1f},{p_[2][1]:.1f}Z" fill="{_nbc}" data-pfeil="n"/>')
                else: out.append(f'<circle cx="{q_[0]:.1f}" cy="{q_[1]:.1f}" r="{3.2 * S:.2f}" fill="{_nbc}"/>')      # Punkt gleich gross wie im Bahnhofplan (Pin n9e8, 1.1.2027)
            NEBEN_N[0] += 1; _zfs("nebengleis", comp, r, xy=[round(float(v_), 1) for v_ in seq[len(seq) // 2]])
    print(f"  Nebengleise/Spurwechsel freie Strecke gezeichnet: {NEBEN_N[0]}")
if not L0.get("ohne_nebengleise"): _nebengleise()
def _portale_zeichnen():
    """Tunnelportale (Blaupause E7) nach allen Linien: Klammer quer über die Gleise der Strecke; verlassen am OSM-Portal
    mehr Gleise den Tunnel (Nebengleise, Abstellgleise), greift die Klammer über so viele benachbarte, an der
    Portalstelle parallel (< 20°) durchlaufende Planlinien (6.11.2026, Vereina Süd/Sagliains, Hinweis gx6s)."""
    lin_ = [_LSg([tuple(map(float, q_)) for q_ in l_]) for l_ in _LIN_REC if len(l_) > 1]
    if os.environ.get("PORTDBG"): print("PORTDBG", [(round(float(c_[0])), round(float(c_[1])), len(gq), k_) for c_, d_, n_, gq, sg_, k_ in _PORTAL_Q])
    for c_, d_, n_, gq, sg_, k_ in _PORTAL_Q:
        gq = sorted(gq)
        while len(gq) < k_:
            best_ = None
            for o_lo, o_hi in ((gq[0] - 1.6 * TG, gq[0] - 0.5), (gq[-1] + 0.5, gq[-1] + 1.6 * TG)):
                q_ = _LSg([tuple(c_ + n_ * o_lo), tuple(c_ + n_ * o_hi)])
                for L_ in lin_:
                    x_ = L_.intersection(q_)
                    for pt_ in getattr(x_, "geoms", [x_]):
                        if pt_.is_empty or pt_.geom_type != "Point": continue
                        s_ = L_.project(pt_); a_ = L_.interpolate(max(s_ - 3, 0)); b_ = L_.interpolate(min(s_ + 3, L_.length))
                        v_ = np.array([b_.x - a_.x, b_.y - a_.y]); nv_ = float(np.linalg.norm(v_))
                        if nv_ < 1e-6 or abs(float(v_ @ d_)) / nv_ < math.cos(math.radians(20)): continue
                        o_ = float((np.array([pt_.x, pt_.y]) - c_) @ n_)
                        if any(abs(o_ - g_) < 0.5 for g_ in gq): continue
                        r_ = min(abs(o_ - gq[0]), abs(o_ - gq[-1]))
                        if best_ is None or r_ < best_[0]: best_ = (r_, o_)
            if best_ is None: break
            gq = sorted(gq + [best_[1]])
        # Grösse und Strich wie die Klammer im eingesetzten Bahnhofplan (REGELN 2.5, Daniel 24.12.2026: Valmont war doppelt so
        # gross wie Toveyre): Masse des Bahnhofplans × Regionalmassstab S
        a0, a1 = c_ + n_ * (gq[0] - 6 * S), c_ + n_ * (gq[-1] + 6 * S)
        kl_ = [tuple(float(v_) for v_ in q_) for q_ in (a0 + d_ * sg_ * 5 * S - n_ * 3 * S, a0, a1, a1 + d_ * sg_ * 5 * S + n_ * 3 * S)]
        POLYS.append(kl_)                              # Beschriftung weicht der Klammer aus
        out.append('<path d="M' + "L".join(f"{x_:.1f},{y_:.1f}" for x_, y_ in kl_)
                   + f'" fill="none" stroke="{PORTAL}" stroke-width="{1.4 * 0.72:.2f}"/>')
def _portale_ordnen():
    """REGELN 2.5 «Reihenfolge am Portal» (24.12.2026, T0, Hinweise b6kr Oeschseite und e011 Concise): ein Portal der freien
    Strecke liegt auf derselben Seite jedes gezeichneten Spurwechsels und jedes Endes eines Nebengleises wie in OSM. Verschoben
    wird nur, wo die Reihenfolge nicht stimmt, und so wenig wie möglich: 9 px neben die Weiche, mindestens 18 px im Tunnel und
    14 px zwischen zwei Tunneln. Beginnt ein Spurwechsel höchstens 10 m neben dem Portal, zählt seine Mitte."""
    je_ = collections.defaultdict(list)
    for i_, (rid_, s_) in _PORTAL_O.items(): je_[rid_].append((s_, i_))
    for r in routes:
        P = sorted(je_.get(id(r), [])); F = list(_ORD_F.get(id(r), []))
        for nid_ in r["seq"][1:-1]:                    # auch der Perron eines Halts liegt vor oder hinter dem Portal wie in OSM (Valmont)
            if HALT_RT.get(nid_) != id(r): continue
            hp_, hu_ = np.asarray(HALT_AT[nid_][0], float), np.asarray(HALT_AT[nid_][1], float)
            sh_ = _RLT[id(r)].project(_Ptg((nodes[nid_]["x"], nodes[nid_]["y"]))); F.append(((sh_, hp_ - hu_ * 15), (sh_, hp_ + hu_ * 15)))
        if not P or not F: continue
        ls_ = next(L_ for r_, L_, _c, _w in RLINES if r_ is r)
        LS_ = [_LSg([tuple(map(float, q_)) for q_ in l_]) for l_ in ls_ if len(l_) > 1]; LL_ = LS_[0]; Lp = LL_.length
        vor = math.dist(ls_[0][0], pos[r["a"]]) <= math.dist(ls_[0][-1], pos[r["a"]])      # gezeichnete Linie läuft von a nach b
        def _u(p_):
            t_ = LL_.project(_Ptg(tuple(map(float, p_)))); return t_ if vor else Lp - t_
        def _seite(sp_):
            """Weichen vor und hinter dem Portal (gezeichnete Lage)."""
            v_, h_ = [-14.0], [Lp + 14.0]
            for (s1_, p1_), (s2_, p2_) in F:
                if min(abs(s1_ - sp_), abs(s2_ - sp_)) <= 10: s1_ = s2_ = (s1_ + s2_) / 2
                for s_, p_ in ((s1_, p1_), (s2_, p2_)): (v_.append(_u(p_) + 9) if s_ < sp_ else h_.append(_u(p_) - 9))
            return max(v_), min(h_)
        def _richtung(L_, t_):
            a_, b_ = L_.interpolate(max(t_ - 3, 0)), L_.interpolate(min(t_ + 3, L_.length))
            v_ = np.array([b_.x - a_.x, b_.y - a_.y]); return v_ / (np.linalg.norm(v_) or 1)
        u0 = [_u(_PORTAL_Q[i_][0]) for _, i_ in P]; gr_ = [_seite(s_) for s_, _i in P]
        if os.environ.get("PORTDBG"): print("PORTORD", nodes[r["a"]]["name"], nodes[r["b"]]["name"], round(Lp), [(round(p_[0]), round(u_, 1), round(g_[0], 1), round(g_[1], 1)) for p_, u_, g_ in zip(P, u0, gr_)], [(round(s_), round(_u(p_), 1)) for f_ in F for s_, p_ in f_])
        if all(a_ <= u_ <= b_ for u_, (a_, b_) in zip(u0, gr_)): continue
        sg = [_PORTAL_Q[i_][4] * (1 if vor else -1) for _, i_ in P]                     # -1 = Tunnelanfang (von a her), 1 = Ende
        gap = [18.0 if x_ < 0 < y_ else 14.0 for x_, y_ in zip(sg, sg[1:])]
        u = [min(max(u_, a_), b_) if a_ <= b_ else (a_ + b_) / 2 for u_, (a_, b_) in zip(u0, gr_)]
        for k_ in range(len(u) - 2, -1, -1): u[k_] = min(u[k_], u[k_ + 1] - gap[k_])
        for k_ in range(1, len(u)): u[k_] = max(u[k_], u[k_ - 1] + gap[k_ - 1])
        for (s_, i_), un_, ua_ in zip(P, u, u0):
            if abs(un_ - ua_) < 0.5: continue
            t_ = min(max(un_ if vor else Lp - un_, 3.0), Lp - 3.0)
            c_ = np.array(LL_.interpolate(t_).coords[0]); d_ = _richtung(LL_, t_); nn_ = np.array([-d_[1], d_[0]]); alt_ = _PORTAL_Q[i_]
            ofs_ = [float((np.array(L_.interpolate(L_.project(_Ptg(tuple(c_)))).coords[0]) - c_) @ nn_) for L_ in LS_]
            _PORTAL_Q[i_] = (c_, d_, nn_, sorted(ofs_), alt_[4], alt_[5])
            print(f"  Portal {nodes[r['a']]['name']}–{nodes[r['b']]['name']}: Reihenfolge wie OSM, {un_ - ua_:+.0f} px verschoben")
_portale_ordnen()
_portale_zeichnen()
_CUR[0] = None
for (eid_, n_), a_ in anchor.items():
    if n_ not in pos: continue
    _CUR[0] = next((r for r in routes if id(r["first"]) == eid_ or id(r["last"]) == eid_), None)   # Schmalspur braun (4.14, Chamby)
    for (p, q), gu_ in zip(a_.get("ext", []), a_.get("gueter", []) + [False] * len(a_.get("ext", []))):
        if np.linalg.norm(p - q) > 1:
            cw_ = (G, 2.4) if a_["pax"] and not gu_ else (BK, 1.3)          # reines Gütergleis schwarz (1.21)
            path([pos[n_] + q, pos[n_] + p], *cw_)
            EINM_L.append((n_, None, [pos[n_] + q, pos[n_] + p], *cw_))   # T0 20.12.
_CUR[0] = None
def _einm_kreuzungen():
    # T0 20.12.2026 (Aarau West, Daniel: «Tunnel gehört zum unteren Gleis und zur Unterführung»): eine Einmündungslinie eines
    # überzähligen Gleises beginnt am eigenen seitlichen Abgang und kreuzt Gleise desselben Bahnhofs – dieselbe Lücke (REGELN 2.5)
    for n_, pj_, l_, col_, w_ in EINM_L:
        if not nodes[n_].get("inset") or n_ not in PORTS: continue
        sp_ = [p for p in PORTS[n_]["ports"] if p.get("kind") == "side" and not p.get("u") and p.get("way")]
        if not sp_: continue
        T_ = _ak_gleise(n_)[2]
        l_ = [np.asarray(q_, float) for q_ in l_]
        _d = lambda p_, e_: float(np.linalg.norm(T_((p_["x"], p_["y"])) - e_))
        po_, e0_ = min(((p_, e_) for p_ in sp_ for e_ in (l_[0], l_[-1])), key=lambda t_: _d(*t_))
        if _d(po_, e0_) > L0.get("abgang_kreuzung_tol_px", 8.0): continue
        if e0_ is l_[-1]: l_ = l_[::-1]
        _ak_linie(n_, po_, l_, col_, w_)
_einm_kreuzungen()
from shapely.geometry import LineString as _LS2, box as _box
def _gleise_lage(n):       # Gleise und Perrons eines eingesetzten Bahnhofplans in Plankoordinaten
    svg_, body_, cx_, cy_ = BILD_LAGE[n]
    tr_ = lambda x, y: tuple(pos[n] + rotv(np.array([(float(x) - cx_) * S, (float(y) - cy_) * S]), ROT.get(n, 0)))
    l_ = [_LS2([tr_(*q_) for q_ in zip(z_[::2], z_[1::2])]) for z_ in (t_.replace(",", " ").split() for t_ in re.findall(r'<polyline points="([^"]+)"', svg_)) if len(z_) > 3]
    return l_ + [_LS2([tr_(float(x), float(y) + 4), tr_(float(x) + float(w), float(y) + 4)]).buffer(3) for x, y, w in re.findall(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="8"', body_)]
def _lab_hits(lab, txt, anc, size=12):
    w_ = 0.56 * size * len(txt); x0 = lab[0] - (w_ if anc == "end" else w_ / 2 if anc == "middle" else 0)
    b_ = _box(x0 - 2, lab[1] - 0.75 * size, x0 + w_ + 2, lab[1] + 0.3 * size)
    hits = sum(1 for q in POLYS if len(q) > 1 and _LS2(q).intersects(b_))
    hits += sum(3 for bb in boxes().values() if _box(*bb).intersects(b_))
    return hits + sum(2 for t_ in LABS if t_.intersects(b_)), b_
def _name_hits(n, p, nv_, half):
    """Überlagerungen des Haltnamens auf der Seite nv_ der Strecke; im Kasten eines Bahnhofs (Trimbach neben Olten) zählt die Seite
    zu dessen Mitte hin zusätzlich, dort liegen seine Gleise."""
    anc_ = "middle" if abs(nv_[0]) < 0.4 else ("start" if nv_[0] > 0 else "end")
    h_ = _lab_hits(p + nv_ * (half + 20) + np.array([0, 4]), nodes[n]["name"], anc_)[0]
    for b_ in boxes().values():
        if b_[0] - 60 <= p[0] <= b_[2] + 60 and b_[1] <= p[1] <= b_[3]:
            m_ = np.array([(b_[0] + b_[2]) / 2, (b_[1] + b_[3]) / 2]); quer = int(b_[2] - b_[0] > b_[3] - b_[1])   # quer zur Längsachse
            h_ += 4 if (m_[quer] - p[quer]) * nv_[quer] > 0 else 0
    return h_
def _halt_seite_osm(n):
    """+1: OSM-Perron links der Strecke (Richtung a → b), -1: rechts, 0: unbekannt oder beidseits."""
    if "_D" not in globals() or "_RPT" not in globals() or n not in HALT_RT: return 0
    _pl = next((v_ for k_, v_ in _RPT.items() if k_ == HALT_RT[n]), None)
    if _pl is None or len(_pl) < 2: return 0
    q_ = np.array([float(nodes[n]["x"]), float(nodes[n]["y"])])
    _ls = _LS2([tuple(map(float, x_)) for x_ in _pl])
    if _ls.distance(_Pt2(*q_)) > 200: return 0
    stimmen = collections.Counter()
    for e_ in _D:
        if e_["type"] != "way" or not e_.get("geometry"): continue
        t_ = e_["tags"]
        if not (t_.get("railway") == "platform" or t_.get("public_transport") == "platform"): continue
        if t_.get("disused") == "yes" or "disused:public_transport" in t_: continue
        pts_ = [np.array(_xy(g_["lat"], g_["lon"])) for g_ in e_["geometry"]]
        if min(np.linalg.norm(x_ - q_) for x_ in pts_) > 120: continue
        sw_ = 0.0
        for x_ in pts_:
            s0_ = _ls.project(_Pt2(*x_)); f_ = np.array(_ls.interpolate(s0_).coords[0])
            g0_ = np.array(_ls.interpolate(max(0.0, s0_ - 5)).coords[0]); g1_ = np.array(_ls.interpolate(min(_ls.length, s0_ + 5)).coords[0])
            tv_ = g1_ - g0_; dv_ = x_ - f_
            if np.linalg.norm(dv_) > 25: continue
            sw_ += np.sign(tv_[0] * dv_[1] - tv_[1] * dv_[0])
        if sw_: stimmen[1 if sw_ > 0 else -1] += 1
    if len(stimmen) != 1: return 0
    return next(iter(stimmen))
def _halt_nummern(n):
    """(links, rechts) in Richtung a → b: Gleisnummern eines Halts an einer Doppelspur aus den zwei OSM-Haltepunkten
    (REGELN 1.20, Daniel 27.12.2026, Pin 8kyo Bettlach: «Mehrgleisige Bahnhöfe brauchen Nummern»); None, wenn nicht eindeutig."""
    if "_D" not in globals() or "_RPT" not in globals() or n not in HALT_RT: return None
    _pl = next((v_ for k_, v_ in _RPT.items() if k_ == HALT_RT[n]), None)
    if _pl is None or len(_pl) < 2: return None
    q_ = np.array([float(nodes[n]["x"]), float(nodes[n]["y"])]); _ls = _LS2([tuple(map(float, x_)) for x_ in _pl])
    s0_ = _ls.project(_Pt2(*q_)); ri_ = np.array(_ls.interpolate(min(_ls.length, s0_ + 60)).coords[0]) - np.array(_ls.interpolate(max(0.0, s0_ - 60)).coords[0])
    halt_ = {}
    for e_ in _D:
        t_ = e_.get("tags") or {}; nr_ = t_.get("local_ref") or t_.get("ref") or ""
        if e_["type"] != "node" or "lat" not in e_ or t_.get("railway") != "stop" or not re.fullmatch(r"\d{1,2}", nr_): continue
        x_ = np.array(_xy(e_["lat"], e_["lon"]))
        if np.linalg.norm(x_ - q_) > 200: continue
        if nr_ in halt_: return None
        w_ = next((w_ for w_ in _D if w_["type"] == "way" and w_.get("geometry") and e_["id"] in w_.get("nodes", []) and w_["tags"].get("railway") in ("rail", "narrow_gauge")), None)
        if w_ is None: return None
        g_ = [np.array(_xy(z_["lat"], z_["lon"])) for z_ in w_["geometry"]]; i_ = w_["nodes"].index(e_["id"])
        u_ = g_[min(i_ + 1, len(g_) - 1)] - g_[max(i_ - 1, 0)]; u_ = u_ / (np.linalg.norm(u_) or 1)
        halt_[nr_] = (x_, u_ if float(u_ @ ri_) > 0 else -u_)
    if len(halt_) != 2: return None
    (na_, (xa_, ua_)), (nb_, (xb_, ub_)) = halt_.items(); u_ = ua_ + ub_; u_ = u_ / (np.linalg.norm(u_) or 1)      # mittlere Richtung: stimmt auch im Bogen
    v_ = float(u_[0] * (xb_ - xa_)[1] - u_[1] * (xb_ - xa_)[0])                                                     # b links von a: positiv
    return None if abs(v_) < 2 else (nb_, na_) if v_ > 0 else (na_, nb_)
from shapely.geometry import Point as _Pt2
LABS = []
for hi_, (n, (p, d, k)) in enumerate(HALT_AT.items()):
    nv = np.array([-d[1], d[0]]); half = (k - 1) / 2 * TG
    # Perronfarbe nach Linie (3.11.2026, «Perrons in braun allgemein»: Halte der Schmalspur grün gezeichnet)
    _hc = next((_spur_col(r_) for r_ in routes if n in r_.get("seq", [])), None) or G
    # Perronseite aus OSM (REGELN 1.17, T0 «Perrons», 19.12.2026, Uitikon Waldegg txe3): liegt der Perron in OSM links der
    # Strecke (Richtung a → b), kommt er im Plan auf die linke Seite; sonst rechts. Nur ohne OSM-Perron (oder Perrons beidseits)
    # wählt die Beschriftung die Seite. Plan-y zeigt nach unten: nv = rechts der Fahrrichtung.
    _seite = _halt_seite_osm(n) if k == 1 else 0
    if _seite: nv = -nv if _seite > 0 else nv
    if k == 1 and not _seite:          # Seite mit weniger Überlagerung wählen
        if _name_hits(n, p, -nv, half) < _name_hits(n, p, nv, half): nv = -nv
    nt = nodes[n].get("tracks", 1) or 1
    # Halt bleibt Halt (3.11.2026, La Chaudanne-Les Moulins, Les Granges: Halt ohne Weiche als Kreuzungsstelle mit
    # S-Kurve gezeichnet, weil OSM dort zwei Gleise kennt): nur ein Betriebspunkt mit Weichen bekommt die Schlaufe
    if nodes[n]["kind"] == "halt" and L0.get("halt_ohne_schlaufe", True): nt = 1
    if k == 1 and nt >= 2:
        L_ = 30; run = TG / TAN60 + 3
        path([p - d * L_, p - d * (L_ - run) + nv * TG, p + d * (L_ - run) + nv * TG, p + d * L_], _hc, 2.4)
        for o in (-6, TG + 6):
            _halt_perron(p + nv * o, d, _hc)
        lab = p + nv * (TG + 20)
    else:
        for o in ((-(half + 6), half + 6) if k >= 2 else (half + 6,)):
            _halt_perron(p + nv * o, d, _hc)
        if k == 2 and (_hn := _halt_nummern(n)):      # Nummer in der Perronmitte wie im eingesetzten Bahnhofplan (Lücke 26 x 16, Schrift 22 mal Massstab)
            for nr_, o_ in zip(_hn, (-half, half)):
                m_ = p + np.array([-d[1], d[0]]) * o_; z_ = m_ - np.array([-d[1], d[0]]) * np.sign(o_) * 1.5 * S
                a_, b_ = m_ - d * 13 * S, m_ + d * 13 * S
                out.append(f'<path d="M{a_[0]:.1f},{a_[1]:.1f}L{b_[0]:.1f},{b_[1]:.1f}" stroke="#fff" stroke-width="{16 * S:.1f}" fill="none"/>')
                out.append(f'<text x="{z_[0]:.1f}" y="{z_[1] + 0.36 * 22 * S:.1f}" font-size="{22 * S:.1f}" text-anchor="middle" fill="{_hc}">{nr_}</text>')
            print(f"  Halt {nodes[n]['name']}: Gleisnummern {_hn[0]}/{_hn[1]} (REGELN 1.20)")
        elif k == 2: print(f"  Halt {nodes[n]['name']}: Gleisnummern in OSM nicht eindeutig, keine gezeichnet")
        lab = p + nv * (half + 20)
        if k == 1 and _seite:          # Perronseite fest: liegt der Name dort auf einem Gleis, kommt er auf die andere Seite (Trimbach, L1)
            if _name_hits(n, p, -nv, half) < _name_hits(n, p, nv, half): nv = -nv; lab = p + nv * (half + 20)
        # Doppelspur: liegt der Name auf einer anderen Strecke, kommt er auf die andere Seite (REGELN 0.8, Schinznach Bad, 27.12.2026)
        if k >= 2:
            _hb = _lab_hits(lab + np.array([0, 4]), nodes[n]["name"], "middle" if abs(nv[0]) < 0.4 else "start" if nv[0] > 0 else "end")[1]
            if (any(len(q_) > 1 and _LS2(q_).intersects(_hb) for q_ in POLYS) or any(q_.intersects(_hb) for o_, b_ in boxes().items() if o_ in BILD_LAGE and _box(*b_).intersects(_hb) for q_ in _gleise_lage(o_))) and not _name_hits(n, p, -nv, half): nv = -nv; lab = p + nv * (half + 20)
        if k >= 2 and (_hb := _lab_hits(lab + np.array([0, 4]), nodes[n]["name"], "middle")[1]) and any(t_.intersects(_hb) for t_ in LABS):      # Doppelspur: nicht auf den Namen des Nachbarhalts (Bellach – Solothurn Allmend)
            if _name_hits(n, p, -nv, half) < _name_hits(n, p, nv, half): nv = -nv; lab = p + nv * (half + 20)
            else: lab = lab + nv * 14
    anc = "middle" if abs(nv[0]) < 0.4 else ("start" if nv[0] > 0 else "end")
    text(lab[0], lab[1] + 4, nodes[n]["name"], 12, anc)
    LABS.append(_lab_hits(lab + np.array([0, 4]), nodes[n]["name"], anc)[1])
# Name eines steil liegenden Bahnhofs: liegt er auf Gleisen, Perrons, Strecken oder anderen Namen, rückt er an die nächste freie
# Stelle, zuerst nach oben (REGELN 0.8, 25.12.2026, Pin 7ala Montreux «nach oben wegziehen?»). Erst hier, weil Strecken und
# Haltnamen vorher gezeichnet sein müssen.
def _namen_steil():
    bel_ = [q_ for n in NAME_STEIL for q_ in _gleise_lage(n)] + [_LS2(q_) for q_ in POLYS if len(q_) > 1] + LABS + [_box(*b_) for n, b_ in boxes().items() if n not in NAME_STEIL]
    for n, (alt_, *_r) in NAME_STEIL.items():
        if alt_ not in out: continue
        nm_ = nodes[n].get("titel", nodes[n]["name"]); br_ = 0.6 * 16 * len(nm_); x0_, y0_ = pos[n][0] + 34, pos[n][1] + 6
        def frei_(dx_, dy_, rand_):
            t_ = _box(x0_ + dx_ - rand_, y0_ + dy_ - 12 - rand_, x0_ + dx_ + br_ + rand_, y0_ + dy_ + 3 + rand_)
            return not any(q_.intersects(t_) for q_ in bel_)
        if frei_(0, 0, 0): continue
        ziel_ = min(((math.hypot(dx_, dy_ * (1 if dy_ <= 0 else 1.5)), dx_, dy_) for dx_ in range(-60, 181, 6) for dy_ in range(-180, 121, 6) if frei_(dx_, dy_, 5)), default=None)
        if ziel_ is None: print(f"  Name {nm_}: keine freie Stelle"); continue
        i_ = out.index(alt_); text(x0_ + ziel_[1], y0_ + ziel_[2], nm_, 16, "start", 700); out[i_] = out.pop()
        print(f"  Name {nm_}: um {ziel_[1]}/{ziel_[2]} px verschoben (lag auf Linien, REGELN 0.8)")
_namen_steil()
# Name eines übrigen Bahnhofs auf einer fremden Strecke: rückt waagrecht daneben (REGELN 0.8, Montreux-Les Planches auf 120)
def _namen_flach():
    st_ = [_LS2(q_) for q_ in POLYS if len(q_) > 1]
    for n, (alt_, x_, y_, nm_, anc_) in NAME_FLACH.items():
        if alt_ not in out: continue
        br_ = 0.6 * 16 * len(nm_); x0_ = x_ - (br_ / 2 if anc_ == "middle" else br_ if anc_ == "end" else 0)
        frei_ = lambda dx_, r_: not any(q_.intersects(_box(x0_ + dx_ - r_, y_ - 12 - r_, x0_ + dx_ + br_ + r_, y_ + 3 + r_)) for q_ in st_)
        if frei_(0, 0): continue
        dx_ = next((d_ for d_ in sorted(range(-60, 61, 4), key=abs) if frei_(d_, 5)), None)
        if dx_ is None: print(f"  Name {nm_}: liegt auf einer Strecke, daneben kein Platz"); continue
        i_ = out.index(alt_); text(x_ + dx_, y_, nm_, 16, anc_, 700); out[i_] = out.pop()
        print(f"  Name {nm_}: um {dx_} px verschoben (lag auf einer Strecke, REGELN 0.8)")
_namen_flach()
for n in [n for n in MAJOR if nodes[n]["kind"] == "exit"]:
    r = next(r for r in routes if n in (r["a"], r["b"])); other = r["b"] if r["a"] == n else r["a"]
    v = pos[n] - pos[other]; v = v / (np.linalg.norm(v) or 1); v = max(DV, key=lambda q: q @ v)
    p = pos[n] + v * 12
    arrow = "→" if v[0] > 0.3 else ("←" if v[0] < -0.3 else ("↑" if v[1] < 0 else "↓"))
    anc = "start" if v[0] > 0.3 else ("end" if v[0] < -0.3 else "middle")
    dy = -5 if abs(v[1]) < 0.7 else (-22 if v[1] < 0 else 14)
    _rl = nodes[n].get("refs") or [nodes[n].get("ref", "")]
    cx_ = BK if r.get("_schwarz") and all(r["_schwarz"]) else G          # reines Gütergleis: Beschriftung schwarz (REGELN 1.21)
    if any(_rl): text(p[0], p[1] + dy, ("Linien " if len(_rl) > 1 else "Linie ") + " / ".join(str(x_) for x_ in _rl), 13, anc, color=cx_)     # Strecke ohne Nummer: nur der Ort
    town = nodes[n].get("town") or ""
    text(p[0], p[1] + dy + 16, (f"{arrow} {town}" if anc == "end" else f"{town} {arrow}").strip(), 13, anc, color=cx_)

# HT-R (25.11.2026, REGELN 4.13, Giesshübel 717 – Daniel: «jede Linie kommt mit Pfeil an»): ein Abgang eines Bahnhofs, an den in
# der Region keine Strecke anschliesst (Ziel ausserhalb der Region, z. B. 717 nach Wiedikon), behält Gleis und Pfeil wie im
# Bahnhofplan: Linie in Abgangsrichtung, Beschriftung «Linie … / Ort →». Lage «abgang_frei_pfeil»: false schaltet ab.
if L0.get("abgang_frei_pfeil", CFG.get("abgang_frei_pfeil", True)):
    for n_, fr_ in FREI.items():
        if n_ not in pos or not fr_: continue
        P_ = PORTS[n_]; cx_ = (P_["x_lo"] + P_["x_hi"]) / 2; cy_ = (P_["y_lo"] + P_["y_hi"]) / 2; r_ = ROT.get(n_, 0)
        _CUR[0] = next((r for r in routes if n_ in (r["a"], r["b"])), None)
        for k_ in fr_:
            p_ = P_["ports"][k_]
            q0 = pos[n_] + rotv(np.array([(p_["x"] - cx_) * S, (p_["y"] - cy_) * S]), r_)
            v_ = rotv(port_vec(p_), r_); v_ = v_ / (np.linalg.norm(v_) or 1)
            q1 = q0 + v_ * 40
            # nur wenn der Pfeil frei liegt: läuft er in eine gezeichnete Linie (Klosters Platz: zweites Gleis Richtung Landquart
            # neben der Strecke – ein Einspurwechsel nach 4.2, kein Abgang), bleibt der Abgang wie bisher (HT6 meldet ihn)
            _Lq = _LSg([q0 + v_ * 3, q1 + v_ * 12])
            if any(len(pl_) > 1 and _Lq.distance(_LSg(pl_)) < 3 for pl_ in POLYS):
                print(f"  {nodes[n_]['name']}: freier Abgang {p_.get('ref')} ({p_.get('town')}) – Pfeil läge auf einer Linie, nicht gezeichnet"); continue
            _gu = bool(p_.get("gueter")) or not p_.get("pax", True)
            _nid = len(_ID_LIN); path([q0, q1], BK if _gu else G, 1.3 if _gu else 2.4)
            if p_.get("way") and len(_ID_LIN) > _nid:      # R5: ID-Schicht – der Pfeil ist das Abgangsgleis, nicht die erste Strecke des Bahnhofs
                _ID_LIN[-1]["w"] = [int(p_["way"])]; _ID_LIN[-1]["art"] = "abgang"
            if p_.get("kind") == "side" and p_.get("way"): _ak_linie(n_, p_, [q0, q1], BK if _gu else G, 1.3 if _gu else 2.4)   # R5: Pfeil unter/über Bahnhofsgleis
            arrow = "→" if v_[0] > 0.3 else ("←" if v_[0] < -0.3 else ("↑" if v_[1] < 0 else "↓"))
            if abs(v_[1]) > 0.3 and abs(v_[0]) > 0.3:      # schräg: Beschriftung neben dem Linienende (nicht über dem Bahnhofstitel)
                anc = "start" if v_[0] > 0 else "end"; lab_ = q1 + np.array([6.0 if v_[0] > 0 else -6.0, 0.0]); dy_ = -2
            else:
                lab_ = q1 + v_ * 10
                anc = "start" if v_[0] > 0.3 else ("end" if v_[0] < -0.3 else "middle")
                dy_ = -5 if abs(v_[1]) < 0.7 else (-22 if v_[1] < 0 else 14)
            _fc = BK if _gu else (_spur_col(_CUR[0]) or G)
            # REGELN 4.13 (26.12.2026, «Biel RB» lag auf der 410): läge die Beschriftung auf einer Strecke, rückt sie quer zum Gleis ins
            # Freie, und das Gleis bekommt eine eigene Pfeilspitze
            _tx = [t_ for t_ in (f"Linie {p_['ref']}" if p_.get("ref") else "", p_.get("town") or "") if t_]
            _bw = max([len(t_) for t_ in _tx] + [1]) * 6.8 + 16
            _fremd = [_LSg(pl_) for pl_ in POLYS if len(pl_) > 1 and not all(np.allclose(u_, w_) for u_, w_ in zip(pl_, [q0, q1]))]
            def _belegt(l_, an_):
                x0_ = l_[0] - (0 if an_ == "start" else _bw if an_ == "end" else _bw / 2)
                k_ = _LSg([(x0_, l_[1] + dy_ + (-14 if p_.get("ref") else 3)), (x0_ + _bw, l_[1] + dy_ + 17)]).envelope
                return any(k_.intersects(z_) for z_ in _fremd)
            if _belegt(lab_, anc):
                _nq = np.array([-v_[1], v_[0]]); _nq = _nq if _nq[1] < 0 else -_nq; _wahl = []         # _nq zeigt nach oben
                for m_, an_ in ((1, "end" if _nq[0] < 0 else "start"), (-1, "start" if _nq[0] < 0 else "end")):
                    k_ = next((k_ for k_ in range(6, 91, 6) if not _belegt(q1 + _nq * k_ * m_, an_)), None)
                    if k_: _wahl.append((sum(z_.intersects(_LSg([q1, q1 + _nq * k_ * m_])) for z_ in _fremd), k_, tuple(q1 + _nq * k_ * m_), an_))
                _fr = None
                if _wahl: _, _, _fr, anc = min(_wahl); _fr = np.array(_fr)          # die Seite mit weniger Gleisen dazwischen
                if _fr is not None:
                    lab_ = _fr; _sp = q1 + v_ * 5; _qr = _nq * 2.2
                    out.append('<path d="M' + "L".join(f"{x_[0]:.1f},{x_[1]:.1f}" for x_ in (_sp, q1 + _qr, q1 - _qr)) + f'Z" fill="{_fc}"/>')
            if p_.get("ref"): text(lab_[0], lab_[1] + dy_, f"Linie {p_['ref']}", 13, anc, color=_fc)
            town_ = p_.get("town") or ""
            if town_: text(lab_[0], lab_[1] + dy_ + 16, (f"{arrow} {town_}" if arrow == "←" else f"{town_} {arrow}"), 13, anc, color=_fc)
            print(f"  {nodes[n_]['name']}: freier Abgang {p_.get('ref')} ({town_}) mit Pfeil gezeichnet")
        _CUR[0] = None
# Regel «Schwarz hinter grün» (Hinweis Region Olten 19.10.): schwarze Linien (Spurwechsel, Nebengleise, Klammern) unter die grünen
_gi = next((i_ for i_, o_ in enumerate(out) if o_.startswith("<path") and f'stroke="{G}"' in o_), None)
if _gi is not None and not L0.get("schwarz_oben"):
    _bk = [o_ for o_ in out[_gi:] if o_.startswith("<path") and f'stroke="{BK}"' in o_ and 'fill="none"' in o_ and 'stroke-width="1.3"' in o_ and 'data-fluegel' not in o_]
    _bks = set(map(id, _bk))
    out = out[:_gi] + _bk + [o_ for o_ in out[_gi:] if id(o_) not in _bks]
# Tunnelportale ganz nach vorn (über Grün)
_pt = [o_ for o_ in out if o_.startswith("<path") and f'stroke="{PORTAL}"' in o_]
if _pt: _pts_ = set(map(id, _pt)); out = [o_ for o_ in out if id(o_) not in _pts_] + _pt
# ID1: ID-Schicht der freien Strecke. Spurwechsel/Nebengleise mit ihren Ways (wie im Topologie-Register); Streckengleise
# vorerst mit der Strecke A–B und allen OSM-Streckengleisen dazwischen (data-ebene="strecke": noch nicht je Gleis, Schritt ID1b).
try:
    import osm_ids as _OI
    _RW = {}
    _BHF_WAYS = set()          # R5b: Ways, die ein Bahnhofplan (bare) zeichnet
    for n_ in ids:
        try:
            for m_ in re.finditer(r'data-w="([\d ]+)"', open(nodes[n_]["inset"] + "_bare.svg").read()): _BHF_WAYS.update(int(z) for z in m_.group(1).split())
        except Exception: pass
    if "_R" in globals():
        from shapely.geometry import Point as _Pid
        for r_ in routes:
            _pl_ = _RPT.get(id(r_))
            if _pl_ is None or len(_pl_) < 2: continue
            _ls_ = _LSg(_pl_); _ws_ = []
            for w_ in _R:
                if w_["tags"].get("service"): continue          # lange Ways reichen aus dem Bahnhofplan auf die Strecke: nicht ausschliessen
                q_ = [_P[n_] for n_ in w_["nodes"] if n_ in _P]
                if q_ and _ls_.distance(_Pid(q_[len(q_) // 2])) <= 40 and _ls_.distance(_Pid(q_[0])) <= 60 and _ls_.distance(_Pid(q_[-1])) <= 60:
                    # R5b (2.12.2026): ein Way, den ein Bahnhofplan zeichnet, gehört dem Bahnhofplan, nicht der Strecke
                    # (Rothrist: 453-Unterführung 45838707 stand in der ID der Strecke Rothrist–Olten)
                    if L0.get("strecke_ohne_bahnhofways", False) and w_["id"] in _BHF_WAYS: continue
                    _ws_.append(w_["id"])
            _RW[id(r_)] = sorted(_ws_)
    # ID1b (30.11.2026): Streckengleise je Gleis. Die gezeichneten Gleise einer Strecke und ihre OSM-Ways werden quer zur
    # Strecke geordnet – gezeichnet relativ zur Linie a→b im Plan, OSM relativ zum Streckenpolygon a→b (lokal, je Punkt der
    # nächste Abschnitt; Drehung im Plan ändert die Seite nicht). Gleis i (von links) bekommt die Ways der i-ten OSM-Gruppe,
    # die längs mit ihm überlappen. Einspur: alle Ways der Strecke.
    _GLW = {}
    if "_R" in globals():
        from shapely.geometry import Point as _Pid
        _wq = {w_["id"]: [_P[n_] for n_ in w_["nodes"] if n_ in _P] for w_ in _R}
        def _quer(pl_, pts_, ys_):
            L_ = _LSg(pl_); o_, t_ = [], []
            for p_ in pts_:
                P_ = _Pid(p_); tt = L_.project(P_)
                a_ = L_.interpolate(max(0.0, tt - 2.0)); c_ = L_.interpolate(min(L_.length, tt + 2.0))
                tx, ty = c_.x - a_.x, c_.y - a_.y; cr = tx * (p_[1] - a_.y) - ty * (p_[0] - a_.x)
                o_.append(math.copysign(L_.distance(P_), cr * ys_)); t_.append(tt / (L_.length or 1))
            return sum(o_) / len(o_), min(t_), max(t_)
        def _gruppen(werte, k, spalt):
            ix = sorted(range(len(werte)), key=lambda i: werte[i])
            if k <= 1 or len(ix) <= 1: return [ix]
            lu = sorted(range(1, len(ix)), key=lambda j: werte[ix[j]] - werte[ix[j - 1]], reverse=True)
            cut = sorted(j for j in lu[:k - 1] if werte[ix[j]] - werte[ix[j - 1]] > spalt)
            gr, a_ = [], 0
            for j in cut + [len(ix)]: gr.append(ix[a_:j]); a_ = j
            return gr
        for r_ in routes:
            ws_ = [w_ for w_ in _RW.get(id(r_), []) if len(_wq.get(w_, [])) >= 1]
            es_ = [i_ for i_, e_ in enumerate(_ID_LIN) if e_.get("r") is r_ and not e_.get("w")]
            if not ws_ or not es_: continue
            pd_ = next((L_[0] for r2_, L_, _c, _w in RLINES if r2_ is r_ and L_ and len(L_[0]) > 1), None)
            pg_ = _RPT.get(id(r_))
            if pd_ is None or pg_ is None or len(pg_) < 2:
                for i_ in es_: _GLW[i_] = ws_
                continue
            pd_ = [tuple(map(float, q_)) for q_ in pd_]
            if math.dist(pd_[0], pos[r_["a"]]) > math.dist(pd_[-1], pos[r_["a"]]): pd_ = pd_[::-1]
            pg_ = [tuple(map(float, q_)) for q_ in pg_]
            _A = (nodes[r_["a"]]["x"], nodes[r_["a"]]["y"])
            if math.dist(pg_[0], _A) > math.dist(pg_[-1], _A): pg_ = pg_[::-1]
            dq = {i_: _quer(pd_, _ID_LIN[i_]["pts"], -1.0) for i_ in es_}
            gq = {w_: _quer(pg_, _wq[w_], 1.0) for w_ in ws_}
            dgr = _gruppen([dq[i_][0] for i_ in es_], 99, TG * 0.4)
            k_ = len(dgr)
            ggr = _gruppen([gq[w_][0] for w_ in ws_], k_, 1.2)
            # eine Gruppe nur aus Ways, die ein Bahnhofplan zeichnet, ist kein Gleis dieser Strecke (L1 24.12.2026, Zofingen Gl. 11 stand
            # als zweites Gleis der Strecke zum Abzweig)
            while len(ggr) > 1:
                weg_ = {ws_[j] for g_ in ggr if all(ws_[j] in _BHF_WAYS for j in g_) for j in g_}
                if not weg_ or len(weg_) == len(ws_): break
                ws_ = [w_ for w_ in ws_ if w_ not in weg_]; ggr = _gruppen([gq[w_][0] for w_ in ws_], k_, 1.2)
            for rang, g_ in enumerate(dgr):
                wg = [ws_[j] for j in ggr[min(rang, len(ggr) - 1)]] if len(ggr) == k_ else ws_
                for j in g_:
                    i_ = es_[j]; _, t0, t1 = dq[i_]
                    uw = [w_ for w_ in wg if gq[w_][1] <= t1 + 0.05 and gq[w_][2] >= t0 - 0.05]
                    _GLW[i_] = sorted(uw or wg)
    # TG1 Teil 3 (16.12.2026, Daniel: Verbindung nach OSM-Knoten statt Geometrie): ein Streckengleis, das zwei Bahnhofsabgänge
    # verbindet, bekommt die Ways des OSM-Fahrwegs zwischen den beiden Abgangs-Ways (über gemeinsame Knoten, Durchgang wie
    # osm_ids.osm_durchgang, ohne Ways, die ein Bahnhofplan zeichnet). Gibt es diesen Fahrweg nicht, bleibt die Zuordnung nach
    # Geometrie (ID1b) – die Prüfung meldet dann die Verbindung, die es in OSM nicht gibt. Zeichnung unverändert.
    _OSMW = {}
    if "_R" in globals():
        _wn_ = {w_["id"]: w_["nodes"] for w_ in _R}
        _ll_ = {n_: (g_["lat"], g_["lon"]) for w_ in _R for n_, g_ in zip(w_["nodes"], w_["geometry"])}
        _kw_ = collections.defaultdict(set)
        for w_ in _R:
            for n_ in w_["nodes"]: _kw_[n_].add(w_["id"])
        _lw_ = {w_["id"]: sum(math.dist(_P[a_], _P[b_]) for a_, b_ in zip(w_["nodes"], w_["nodes"][1:]) if a_ in _P and b_ in _P) for w_ in _R}
        def _osm_weg(wa_, wb_, grenze_):
            if wa_ == wb_: return [wa_]
            if wa_ not in _wn_ or wb_ not in _wn_: return None
            dist_ = {wa_: 0.0}; prev_ = {}; hq_ = [(0.0, wa_)]
            while hq_:
                d_, w_ = heapq.heappop(hq_)
                if w_ == wb_: break
                if d_ > dist_.get(w_, 1e18) or d_ > grenze_: continue
                for n_ in _wn_[w_]:
                    for c_ in _kw_[n_]:
                        if c_ == w_ or (c_ != wb_ and c_ in _BHF_WAYS): continue
                        if _OI.osm_durchgang(_wn_, _ll_, w_, c_) is not True: continue
                        nd_ = d_ + _lw_.get(c_, 0.0)
                        if nd_ < dist_.get(c_, 1e18): dist_[c_] = nd_; prev_[c_] = w_; heapq.heappush(hq_, (nd_, c_))
            if wb_ not in prev_: return None
            weg_ = [wb_]
            while weg_[-1] != wa_: weg_.append(prev_[weg_[-1]])
            return weg_[::-1]
        def _port_way(n_, e_, q_):
            a_ = anchor.get((id(e_), n_))
            if not a_ or not a_.get("port_way"): return None
            kand_ = [(min(math.dist(q_, tuple(pos[n_] + np.asarray(p_))) for p_ in (a_["pts"][k_], a_["ext"][k_][0] if a_.get("ext") and k_ < len(a_["ext"]) else a_["pts"][k_])), w_)
                     for k_, w_ in enumerate(a_["port_way"]) if w_ and k_ < len(a_["pts"])]
            if a_.get("u_start") is not None: kand_.append((math.dist(q_, tuple(pos[n_] + a_["u_start"])), a_["port_way"][0]))      # U-Abgang im Regionalplan (4.12)
            kand_ = [c_ for c_ in kand_ if c_[0] <= 15]
            return min(kand_)[1] if kand_ else None
        for i_, e_ in enumerate(_ID_LIN):
            r_ = e_.get("r")
            if r_ is None or e_.get("w") or len(e_["pts"]) < 2: continue
            q0_, q1_ = e_["pts"][0], e_["pts"][-1]
            pa_, pb_ = pos[r_["a"]], pos[r_["b"]]
            if math.dist(q0_, pa_) > math.dist(q1_, pa_): q0_, q1_ = q1_, q0_
            wa_ = _port_way(r_["a"], r_["first"], q0_); wb_ = _port_way(r_["b"], r_["last"], q1_)
            if not wa_ or not wb_: continue
            weg_ = _osm_weg(wa_, wb_, 3.0 * float(np.linalg.norm(np.subtract(_P.get(_wn_.get(wa_, [None])[0], (0, 0)), _P.get(_wn_.get(wb_, [None])[0], (0, 0))))) + 2000.0)
            if weg_ is None: continue
            _OSMW[i_] = sorted(set(weg_))      # mit den beiden Abgangs-Ways: die Linie beginnt am Abgang (Weichen dort auf der Strecke)
    _ab_ = []
    for i_, e_ in enumerate(_ID_LIN):
        r_ = e_.get("r"); at_ = {}
        if r_ is not None: at_["data-r"] = nodes[r_["a"]]["name"] + "|" + nodes[r_["b"]]["name"]
        if e_.get("w"): at_["data-w"] = " ".join(map(str, e_["w"])); at_["data-ebene"] = e_.get("art")
        elif _OSMW.get(i_): at_["data-w"] = " ".join(map(str, _OSMW[i_])); at_["data-ebene"] = "streckengleis"
        elif _GLW.get(i_): at_["data-w"] = " ".join(map(str, _GLW[i_])); at_["data-ebene"] = "streckengleis"
        elif r_ is not None and _RW.get(id(r_)): at_["data-w"] = "S"; at_["data-ebene"] = "strecke"   # Ways je Strecke: freie_strecke.json «ways»
        _ab_.append((at_ or None, e_["pts"]))
    if L0.get("osm_ids", True): out.append(_OI.schicht(_ab_, []))
except Exception as e_:
    print("OSM-IDs (freie Strecke):", e_)
xs = [float(v) for v in re.findall(r'[MLQ ](-?[\d.]+),', "".join(out))] + [p[0] for p in pos.values()]
ys = [float(v) for v in re.findall(r'[MLQ ]-?[\d.]+,(-?[\d.]+)', "".join(out))] + [p[1] for p in pos.values()]
bx = boxes()
xs += [b[0] for b in bx.values()] + [b[2] for b in bx.values()]; ys += [b[1] for b in bx.values()] + [b[3] for b in bx.values()]
minx, maxx, miny, maxy = min(xs) - 200, max(xs) + 200, min(ys) - 140, max(ys) + 120
W, H = maxx - minx, maxy - miny
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{minx:.0f} {miny:.0f} {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" '
       f'font-family="Fira Sans, Source Sans 3, Helvetica, Arial, sans-serif"><rect x="{minx:.0f}" y="{miny:.0f}" width="{W:.0f}" height="{H:.0f}" fill="#fff"/>'
       + "".join(out) + f'<text x="{minx + 40:.0f}" y="{miny + 56:.0f}" font-size="32" font-weight="700" fill="{G}">{TITLE}</text>'
       f'<text x="{maxx - 40:.0f}" y="{maxy - 20:.0f}" font-size="12" text-anchor="end" fill="#888">Gleisdaten © OpenStreetMap-Mitwirkende (ODbL) · schematisch, nicht massstäblich</text></svg>')
if "_D" in globals():       # Betriebspunkte und Anschlussgleise in kleiner Schrift (REGELN 4.17); auch mit --pruefen, region_lauf.py schreibt den Plan dort zuletzt
    import kleine_namen
    svg = kleine_namen.anschreiben(svg, _D, json.load(open("betriebspunkte.json")) if os.path.exists("betriebspunkte.json") else None)
open(OUTF, "w").write(svg)
if "_R" in globals() and "--pruefen" not in sys.argv:       # T0: Register-Eingang (Strecken in lat/lon, Zeichnung freie Strecke, Pläne)
    def _a_zuerst(r_, P_):          # Streckenpolygon von a nach b (wie die gezeichnete Linie «px»)
        A_ = (nodes[r_["a"]]["x"], nodes[r_["a"]]["y"])
        return P_ if math.dist(P_[0], A_) <= math.dist(P_[-1], A_) else P_[::-1]
    _ll = lambda q_: [round((q_[1] + _OV[1]) / 110540 + _LAT0, 7), round((q_[0] + _OV[0]) / _KX + _LON0, 7)]
    json.dump(dict(osm=_OSM_F, plaene=sorted({nodes[n_]["inset"].replace("_regional", "") for n_ in nodes if nodes[n_].get("inset")}),
                   plan_von_knoten={nodes[n_]["name"]: nodes[n_]["inset"].replace("_regional", "") for n_ in nodes if nodes[n_].get("inset")},
                   strecken=[dict(a=nodes[r_["a"]]["name"], b=nodes[r_["b"]]["name"], gleise=r_["tracks"], ways=_RW.get(id(r_), []) if "_RW" in globals() else [],
                                  refs=sorted({str(f_) for e_ in r_["edges"] for f_ in e_.get("refs", []) if f_}),
                                  px=next(([[round(float(q_[0]), 1), round(float(q_[1]), 1)] for q_ in (L_[0] if math.dist(L_[0][0], pos[r_["a"]]) <= math.dist(L_[0][-1], pos[r_["a"]]) else L_[0][::-1])]
                                           for r2_, L_, _c, _w in RLINES if r2_ is r_ and L_ and len(L_[0]) > 1), None), ll=[_ll(q_) for q_ in _a_zuerst(r_, _RPT[id(r_)])[::max(1, len(_RPT[id(r_)]) // 400)]])
                             for r_ in routes if id(r_) in _RPT and len(_RPT[id(r_)]) > 1],
                   zeichnung=ZFS), open(f"{NAME}_freie_strecke.json", "w"), ensure_ascii=False)
print("ok", round(W), round(H))
if "--info" in sys.argv:
    for r in routes:
        def side(n, e):
            a_ = anchor.get((id(e), n))
            if not a_: return nodes[n]["kind"]
            v = a_["v"]; return ("rechts" if v[0] > 0.6 else "links" if v[0] < -0.6 else ("schräg-oben" if v[1] < 0 else "schräg-unten") + ("-re" if v[0] > 0 else "-li")) + f" x{a_['off'][0]:+.0f} y{a_['off'][1]:+.0f}"
        print(f"#{r['a']}-#{r['b']} {nodes[r['a']]['name']:18s} [{side(r['a'], r['first'])}]  →  {nodes[r['b']]['name']:18s} [{side(r['b'], r['last'])}]  Gleise {r['tracks']}  {round(r['length'])} m  via {[nodes[x]['name'] for x in r['seq'][1:-1]]}")

# ------------------------------------------------------------------ Prüfungen (--pruefen)
if "--pruefen" in sys.argv:
    nm = lambda n: nodes[n]["name"] + ("" if nodes[n]["inset"] else f" #{n}")
    # ---- Topologie über die ganze Region (3.11.2026, oberste Regel D. Eckenstein: «topologische Verbindungen stimmen –
    # keine 1-2-Gleissprünge oder nicht verbundene Gleise über Strecken»). Grundlage: Strang-Nummern der Anschlüsse
    # (verkettung.py) und das Strangbild (straenge.py).
    #   T1  Gleis endet im Leeren: Anschluss eines Plans, dessen Gleis im Nachbarplan ankommt, ist mit keiner Strecke verbunden
    #   T2  Gleissprung: Gleise einer Strecke sind nach Strang verbunden und kreuzen sich (Reihenfolge in den Plänen verschieden)
    #   T3  Strang fehlt: Streckengleis zwischen zwei Plänen laut Strangbild ist an einem Ende nicht als Anschluss gezeichnet
    #   T4  Gleise nicht nach Strang verbunden: Strecke zwischen zwei Plänen, deren Enden verschiedene Stränge tragen
    TOPO_R = []
    _ins = {nodes[i]["inset"]: i for i in ids if nodes[i]["inset"]}
    for i in _ins.values():
        P_ = PORTS[i]["ports"]
        _belegt = {(round(float(a_["pts"][j][0]), 2), round(float(a_["pts"][j][1]), 2)) for (eid, n), a_ in anchor.items() if n == i for j in range(len(a_["pts"]))}
        _str_belegt = {s_ for (eid, n), a_ in anchor.items() if n == i for s_ in (a_.get("strang") or [])}
        for p_ in P_:
            if p_.get("ziel") in _ins and p_.get("ziel") != nodes[i]["inset"] and p_.get("strang") is not None and p_["strang"] not in _str_belegt:
                TOPO_R.append(dict(regel="T1", plan=nodes[i]["name"], strang=p_["strang"], text=f"{nodes[i]['name']}: Gleis (Strang {p_['strang']}) nach {nodes[_ins[p_['ziel']]]['name']} endet im Leeren"))
    for r in routes:
        sa = anchor.get((id(r["first"]), r["a"])); sb = anchor.get((id(r["last"]), r["b"]))
        if not (sa and sb and nodes[r["a"]]["inset"] and nodes[r["b"]]["inset"]): continue
        A_, B_ = set(x for x in (sa.get("strang") or []) if x is not None), set(x for x in (sb.get("strang") or []) if x is not None)
        nm_ = f"{nodes[r['a']]['name']} – {nodes[r['b']]['name']}"
        if A_ and B_ and A_ != B_ and r["first"] is r["last"]:      # über Halte hinweg wechselt die Strang-Nummer (MOB)
            TOPO_R.append(dict(regel="T4", plan=nm_, text=f"{nm_}: Stränge {sorted(A_)} / {sorted(B_)} – Gleise nach Lage statt nach Strang verbunden"))
        if r.get("_strangpaar") and ROUTE_X.get((r["a"], r["b"])):
            TOPO_R.append(dict(regel="T2", plan=nm_, text=f"{nm_}: Gleissprung ({ROUTE_X[(r['a'], r['b'])]} Kreuzung ohne Weiche)"))
    if os.path.exists(f"{NAME}_straenge.json"):
        _SB = json.load(open(f"{NAME}_straenge.json"))
        _str_an = collections.defaultdict(set)
        for (eid, n), a_ in anchor.items():
            if nodes[n]["inset"]: _str_an[nodes[n]["inset"]] |= {x for x in (a_.get("strang") or []) if x is not None}
        for j_, s_ in enumerate(_SB["straenge"]):
            a_, b_ = str(s_["a"]), str(s_["b"])
            if a_ in _ins and b_ in _ins:
                for k_ in (a_, b_):
                    if j_ not in _str_an[k_]:
                        TOPO_R.append(dict(regel="T3", plan=nodes[_ins[k_]]["name"], strang=j_, text=f"{nodes[_ins[k_]]['name']}: Streckengleis {nodes[_ins[a_]]['name']} – {nodes[_ins[b_]]['name']} (Strang {j_}) nicht angeschlossen"))
    if os.environ.get("TDBG"):
        for (eid, n), a_ in anchor.items():
            if nodes[n]["name"] == os.environ["TDBG"]: print("ANKER", [nodes[x]["name"] for r_ in routes for x in (r_["a"], r_["b"]) if id(r_["first"]) == eid or id(r_["last"]) == eid], a_.get("strang"), a_.get("refs"))
    # T6 Haken (3.11.2026, Sendy-Sollard; 4.11. abends neu gefasst): die Strecke kehrt auf kurzem Weg um. Gezählt wird die
    # aufsummierte Richtungsänderung über höchstens «haken_px» (120 px) Strecke, Grenze «haken_grad» (110°), einschliesslich der Anschlussrichtung an
    # beiden Plänen (Anker sind schon gedreht). Umkehr > 120° = Haken - auch aus zwei Knicken unter 120° (Montbovon,
    # Zweisimmen – Oeschseite, Rochers de Naye); die alte Fassung sah nur Einzelknicke und drehte die Anker doppelt.
    _HL = float(L0.get("haken_px", 120))
    def _sturn(u_, v_): return math.degrees(math.atan2(u_[0] * v_[1] - u_[1] * v_[0], float(u_ @ v_)))
    for r in routes:
        try: g_ = route_geom(r)
        except Exception: continue
        nm_ = f"{nodes[r['a']]['name']} – {nodes[r['b']]['name']}"; _h = 0
        for l_ in g_["lines"]:
            q_ = [np.asarray(p_, float) for k_, p_ in enumerate(l_) if k_ == 0 or np.linalg.norm(np.asarray(p_) - np.asarray(l_[k_ - 1])) > 1.5]
            if len(q_) < 2: continue
            ds_ = [(b - a) / np.linalg.norm(b - a) for a, b in zip(q_, q_[1:])]
            ls_ = [float(np.linalg.norm(b - a)) for a, b in zip(q_, q_[1:])]
            # Anschlussrichtungen als Anfangs-/Endrichtung (Länge 0), nur wenn der Linienanfang am Anschluss liegt
            for n_, e_, am_anfang in ((r["a"], r["first"], True), (r["b"], r["last"], False)):
                a_ = anchor.get((id(e_), n_))
                if a_ is None: continue
                v_ = np.asarray(a_["v"], float); v_ = v_ / (np.linalg.norm(v_) or 1)
                base_ = pos[n_] + STACK.get((id(e_), n_), a_["off"]) if n_ in pos else None
                p_ = q_[0] if am_anfang else q_[-1]
                if base_ is not None and np.linalg.norm(p_ - np.asarray(base_, float)) > 3 * TG: continue
                # seitlicher Anschluss (5.11.2026, Les Sciernes – Montbovon): im Plan biegt das Gleis nach dem 60°-Stummel
                # noch auf die Planachse ab - diese Richtung zählt mit (sonst sieht T6 nur den halben Haken)
                _in = None
                if a_.get("side"):
                    v0_ = rotv(v_, -ROT.get(n_, 0)); sx_ = 1.0 if v0_[0] > 0 else -1.0
                    _in = rotv(np.array([sx_, 0.0]), ROT.get(n_, 0)); _in = _in / (np.linalg.norm(_in) or 1)
                if am_anfang:
                    ds_.insert(0, v_); ls_.insert(0, 0.0)
                    if _in is not None: ds_.insert(0, _in); ls_.insert(0, 0.0)
                else:
                    ds_.append(-v_); ls_.append(0.0)
                    if _in is not None: ds_.append(-_in); ls_.append(0.0)
            i_ = 0
            while i_ < len(ds_) - 1:
                acc_, L_, hit_ = 0.0, 0.0, False
                for j_ in range(i_ + 1, len(ds_)):
                    if j_ > i_ + 1: L_ += ls_[j_ - 1]
                    if L_ > _HL: break
                    acc_ += _sturn(ds_[j_ - 1], ds_[j_])
                    if abs(acc_) > float(L0.get("haken_grad", 110)): hit_ = True; break
                if hit_: _h += 1; i_ = j_
                else: i_ += 1
        if _h: TOPO_R.append(dict(regel="T6", plan=nm_, text=f"{nm_}: {_h} Haken (Umkehr > {L0.get('haken_grad', 110)}° auf kurzem Stück)"))
    # T8 Halte zu nah (4.11. abends, Château-d'Oex – Flendruz): zwei aufeinanderfolgende Halte einer Strecke liegen näher
    # als 90 % von «halt_abstand_min» (Regel vom 26.10.: Sommerau, Rümlingen, Buckten)
    _hm8 = float(L0.get("halt_abstand_min", 60))
    for r in routes:
        hl_ = [nid for nid in r["seq"][1:-1] if nodes[nid]["kind"] == "halt" and nid in HALT_AT]
        for h1_, h2_ in zip(hl_, hl_[1:]):
            d8_ = float(np.linalg.norm(np.asarray(HALT_AT[h1_][0], float) - np.asarray(HALT_AT[h2_][0], float)))
            if d8_ < 0.9 * _hm8:
                TOPO_R.append(dict(regel="T8", plan=f"{nodes[h1_]['name']} – {nodes[h2_]['name']}",
                                   text=f"Halte {nodes[h1_]['name']} – {nodes[h2_]['name']}: {d8_:.0f} px statt mindestens {_hm8:.0f} px"))
    print("\n== Topologie Region (T1–T6) ==")
    for t_ in TOPO_R: print(" ", t_["regel"], t_["text"])
    if not TOPO_R: print("  keine Befunde")
    json.dump(TOPO_R, open("topologie_region.json", "w"), ensure_ascii=False, indent=1)
    print("\n== Prüfung 1: Gleise entlang der Strecken ==")
    bad1 = 0
    for r in routes:
        ends = []
        for n, e in ((r["a"], r["first"]), (r["b"], r["last"])):
            a_ = anchor.get((id(e), n)); ends.append(len(a_["pts"]) if a_ else None)
        topo = min(6, r["tracks"]); drawn = rtracks(r)
        msg = []
        if drawn != topo: msg.append(f"gezeichnet {drawn} statt {topo} Gleise (OSM-Querschnitt)")
        for (n, cnt) in zip((r["a"], r["b"]), ends):
            if cnt is not None and cnt != drawn: msg.append(f"{nm(n)}: {cnt} Anschlüsse für {drawn} Gleise")
        if msg:
            bad1 += 1; print(f"  {nm(r['a'])} – {nm(r['b'])}: " + "; ".join(msg))
    for i in [i for i in ids if nodes[i]["inset"]]:
        used = {k for (eid, n), a_ in anchor.items() if n == i for k in range(len(a_["pts"]))}
        P_ = PORTS[i]["ports"]; nused = sum(len(a_["pts"]) for (eid, n), a_ in anchor.items() if n == i)
        if nused < len(P_):
            bad1 += 1; print(f"  {nodes[i]['name']}: {len(P_) - nused} Abgänge des Spurplans ohne Strecke")
    for n in [n for n in MAJOR if nodes[n]["kind"] == "junction"]:
        sides = collections.defaultdict(set)
        for r in routes:
            if n not in (r["a"], r["b"]): continue
            lanes = JLANE.get((n, id(r)), [])
            o = r["b"] if r["a"] == n else r["a"]
            ax_ = 1 if VERT(n) else 0
            sides[pos[o][ax_] > pos[n][ax_]] |= set(lanes)
        if len(sides) == 2 and sides[True] != sides[False]:
            bad1 += 1; print(f"  {nm(n)}: Spuren nur auf einer Seite {sorted(sides[True] ^ sides[False])}")
    for (n_, p_), lst in LANE_REFS.items():
        sides_ = {sd for sd, *_ in lst}
        if len(sides_) < 2: continue
        known = [(sd, rf, o) for sd, rf, rr, o in lst if rf]
        for sd, rf, o in known:
            other = [(rr, o2) for sd2, rf2, rr, o2 in lst if sd2 != sd]
            if other and not any(rf in rr for rr, _ in other):
                print(f"  Hinweis {nm(n_)}: Gleis der Linie {rf} (von {o}) wechselt auf {', '.join(o2 for _, o2 in other)} ({'/'.join(sorted(set().union(*[rr for rr, _ in other])))})")
    for (a_, b_), nx_ in ROUTE_X.items():
        if nx_: bad1 += 1; print(f"  {nm(a_)} – {nm(b_)}: Gleise kreuzen sich {nx_}× (Fahrrichtungsseite wechselt)")
    print(f"  → {bad1} Befunde")
    # Massgebend ist der Zielort (orte.json), nicht der Datenrand: die 915 fährt ab Klosters zuerst nach Nordwesten (Kehre)
    _ORTE_ = json.load(open("orte.json")) if os.path.exists("orte.json") else {}
    _BP_ = json.load(open("betriebspunkte.json")) if os.path.exists("betriebspunkte.json") else {}
    _ref_ = [(v_["lon"], v_["lat"], n_["x"], n_["y"]) for n_ in (nodes.values() if isinstance(nodes, dict) else nodes)
             for v_ in _BP_.values() if v_.get("name") == n_.get("name") and n_.get("kind") != "exit"]
    _geo_xy = None
    if len(_ref_) >= 2:                       # lineare Abbildung lon/lat -> Topologie-Koordinaten (gleiche Achsen, je ein Massstab)
        _A = np.array(_ref_, float)
        kx_, x0_ = np.polyfit(_A[:, 0], _A[:, 2], 1); ky_, y0_ = np.polyfit(_A[:, 1], _A[:, 3], 1)
        _geo_xy = lambda la, lo: (kx_ * lo + x0_, ky_ * la + y0_)
    def _G(n_):                               # Kartenlage; Abgang: Lage des Zielorts (falls bekannt)
        o_ = nodes[n_].get("town")
        if nodes[n_]["kind"] == "exit" and _geo_xy and o_ in _ORTE_: return _geo_xy(*_ORTE_[o_])
        return nodes[n_]["x"], nodes[n_]["y"]
    print("\n== Prüfung 2: Lage Nord/Süd und Ost/West gegenüber Geografie ==")
    bad2 = []
    # Grob parallele Linien (D. Eckenstein 5.11.2026, Rochers de Naye neben MOB 100): bei Paaren auf verschiedenen Linien zählt
    # nur die Seite (welche Linie liegt nördlich/südlich bzw. östlich/westlich), nicht die Lage längs der gemeinsamen Richtung.
    _nref = {n_: {r_ for e_ in inc[n_] for r_ in e_.get("refs", []) if r_} for n_ in MAJOR}
    _rdir = {}
    for r_ in {r_ for v_ in _nref.values() for r_ in v_}:
        P_ = np.array([(nodes[n_]["x"], nodes[n_]["y"]) for n_ in MAJOR if r_ in _nref[n_] and nodes[n_]["kind"] != "exit"], float)
        if len(P_) >= 3 and np.ptp(P_, 0).max() > 2000:
            _w, _v = np.linalg.eigh(np.cov((P_ - P_.mean(0)).T)); _rdir[r_] = _v[:, -1]
    def _laengs(a_, b_):                                   # Achse längs der gemeinsamen Richtung ("x"/"y") oder None
        ra_, rb_ = _nref.get(a_, set()), _nref.get(b_, set())
        if not ra_ or not rb_ or ra_ & rb_: return None
        D_ = [(_rdir[x_], _rdir[y_]) for x_ in ra_ for y_ in rb_ if x_ in _rdir and y_ in _rdir]
        if not D_: return None
        u_, w_ = D_[0]
        if abs(float(u_ @ w_)) < math.cos(math.radians(60)): return None      # nicht grob parallel: volle Prüfung
        m_ = u_ + (w_ if float(u_ @ w_) >= 0 else -w_)
        return "x" if abs(m_[0]) >= abs(m_[1]) else "y"
    for i, a in enumerate(MAJOR):
        for b in MAJOR[i + 1:]:
            if nodes[a]["kind"] == "exit" or nodes[b]["kind"] == "exit": continue      # Abgänge: Richtung prüft L4 (5.11.2026)
            gx = nodes[b]["x"] - nodes[a]["x"]; gy = nodes[b]["y"] - nodes[a]["y"]; gd = math.hypot(gx, gy)
            if gd < 1500: continue
            px_, py_ = pos[b][0] - pos[a][0], -(pos[b][1] - pos[a][1])
            _lg = _laengs(a, b)
            if _lg == "y": gy = 0.0
            if _lg == "x": gx = 0.0
            if abs(gy) > 0.5 * gd and abs(gy) > 1500 and py_ * gy < 0 and abs(py_) > 60:
                bad2.append((abs(gy), f"{nm(b)} liegt {abs(gy)/1000:.1f} km {'nördlich' if gy > 0 else 'südlich'} von {nm(a)}, im Plan {'darunter' if gy > 0 else 'darüber'}"))
            if abs(gx) > 0.5 * gd and abs(gx) > 1500 and px_ * gx < 0 and abs(px_) > 60:
                bad2.append((abs(gx), f"{nm(b)} liegt {abs(gx)/1000:.1f} km {'östlich' if gx > 0 else 'westlich'} von {nm(a)}, im Plan {'links' if gx > 0 else 'rechts'} davon"))
    for _, m in sorted(bad2, reverse=True): print("  " + m)
    print(f"  → {len(bad2)} Befunde")
    LAGE_R = [dict(regel="L2", text=m) for _, m in sorted(bad2, reverse=True)]     # Grundsatz 2 als Befund (5.11.2026)
    # L4 Abgangsrichtung (5.11.2026, Vereina: Abgang 915 Davos lief nach Osten, Davos liegt im Südwesten): Richtung vom
    # Bahnhof zum Abgang im Plan gegen die Richtung zum Fernpunkt bzw. Abgangspunkt auf der Karte, Abweichung > 100°
    for r_ in routes:
        for a_, b_ in ((r_["a"], r_["b"]), (r_["b"], r_["a"])):
            if nodes[b_]["kind"] != "exit" or not nodes[a_].get("inset") or a_ not in pos or b_ not in pos: continue
            gx_, gy_ = nodes[b_]["x"] - nodes[a_]["x"], nodes[b_]["y"] - nodes[a_]["y"]
            _ort = nodes[b_].get("town")
            if _geo_xy and _ort in _ORTE_:
                tx_, ty_ = _geo_xy(*_ORTE_[_ort]); gx_, gy_ = tx_ - nodes[a_]["x"], ty_ - nodes[a_]["y"]
            if math.hypot(gx_, gy_) < 200: continue
            px_, py_ = pos[b_][0] - pos[a_][0], -(pos[b_][1] - pos[a_][1])
            if math.hypot(px_, py_) < 1: continue
            w_ = math.degrees(math.acos(max(-1, min(1, (gx_ * px_ + gy_ * py_) / (math.hypot(gx_, gy_) * math.hypot(px_, py_))))))
            if w_ > 100:
                LAGE_R.append(dict(regel="L4", plan=nodes[a_]["name"], text=f"{nodes[a_]['name']}: {nm(b_)} weicht im Plan {w_:.0f}° von der Kartenrichtung ab"))
                print(f"  L4 {nodes[a_]['name']}: {nm(b_)} weicht im Plan {w_:.0f}° von der Kartenrichtung ab")
    # ---------------------------------------------------------------- Prüfung 3: Achs- und Seitenlage gegen die Karte
    print("\n== Prüfung 3: Achsen und Seiten der Spurpläne gegen die Karte ==")
    bad3 = 0
    def geo(p): return np.array([(p["lon"] - 7.9) * 75500, (p["lat"] - 47.35) * 111200])
    def plan_map(v): return np.array([v[0], -v[1]])          # SVG (y nach unten) -> Kartenrichtung (y nach Norden)
    def compass(v):
        a = math.degrees(math.atan2(v[0], v[1])) % 360
        return ["N", "NO", "O", "SO", "S", "SW", "W", "NW"][int((a + 22.5) // 45) % 8]
    for i in [i for i in ids if nodes[i]["inset"]]:
        P_ = PORTS[i]; ports = [p for p in P_["ports"] if "lat" in p]
        if not ports: continue
        cx = (P_["x_lo"] + P_["x_hi"]) / 2; cy = (P_["y_lo"] + P_["y_hi"]) / 2; r_ = ROT.get(i, 0)
        R_ = [geo(p) for p in ports if p["kind"] == "edge" and p["dx"] > 0]; L_ = [geo(p) for p in ports if p["kind"] == "edge" and p["dx"] < 0]
        if not R_ or not L_: continue
        sg_ = np.mean(R_, 0) - np.mean(L_, 0); sg_ /= np.linalg.norm(sg_)
        sp_ = plan_map(rotv(np.array([1.0, 0.0]), r_))
        ang = math.degrees(math.acos(max(-1, min(1, float(sg_ @ sp_)))))
        name = nodes[i]["name"]
        if ang > 60:
            print(f"  {name}: Achse zeigt im Plan nach {compass(sp_)}, auf der Karte nach {compass(sg_)} ({ang:.0f}°)")
            # Geografie leitet die Reihenfolge, nicht die Lage (D. Eckenstein 5.11.2026): gedrehte Achse allein ist kein Mangel,
            # nur Hinweis L3a (Gewicht 0); Mängel sind vertauschte Paare (L2), Seiten/Reihenfolge (L3) und Abgangsrichtung (L4)
            LAGE_R.append(dict(regel="L3a", plan=name, text=f"{name}: Achse im Plan nach {compass(sp_)}, auf der Karte nach {compass(sg_)} ({ang:.0f}°)"))
        # Seitenlage: Abgänge am selben Ende / seitliche Abgänge links oder rechts der Achse wie auf der Karte?
        cg = np.mean([geo(p) for p in ports], 0)
        cp = np.mean([plan_map(rotv(np.array([(p["x"] - cx) * S, (p["y"] - cy) * S]), r_)) for p in ports], 0)
        for end in (1, -1):
            E_ = [p for p in ports if (p["kind"] == "edge" and p["dx"] == end)]
            if len(E_) < 2: continue
            for a in range(len(E_)):
                for b in range(a + 1, len(E_)):
                    pa_, pb_ = E_[a], E_[b]
                    if abs(float(sg_ @ (geo(pb_) - geo(pa_)))) > 40: continue      # nur Abgänge auf gleicher Höhe vergleichen
                    gside = float(_cr(sg_, geo(pb_) - geo(pa_)))
                    pside = float(_cr(sp_, plan_map(rotv(np.array([(pb_["x"] - pa_["x"]) * S, (pb_["y"] - pa_["y"]) * S]), r_))))
                    if abs(gside) > 8 and abs(pside) > 3 and gside * pside < 0:
                        bad3 += 1; LAGE_R.append(dict(regel="L3", plan=name, text=f"{name}: Abgänge {pa_['ref']}/{pb_['ref']} seitenverkehrt"))
                        print(f"  {name}: Abgang {pb_['ref']} ({pb_['town']}) liegt auf der Karte {'links' if gside > 0 else 'rechts'} von {pa_['ref']} ({pa_['town']}), im Plan {'links' if pside > 0 else 'rechts'} (Blick in Achsrichtung)")
        for p in [p for p in ports if p["kind"] == "side"]:
            gside = float(_cr(sg_, geo(p) - cg))
            pside = float(_cr(sp_, plan_map(rotv(np.array([(p["x"] - cx) * S, (p["y"] - cy) * S]), r_)) - cp))
            if abs(gside) > 30 and gside * pside < 0:
                bad3 += 1; LAGE_R.append(dict(regel="L3", plan=name, text=f"{name}: seitlicher Abgang {p['ref']} auf der falschen Seite")); print(f"  {name}: seitlicher Abgang {p['ref']} ({p['town']}) liegt auf der Karte {'links' if gside > 0 else 'rechts'} der Achse, im Plan auf der anderen Seite")
    # Strecken an derselben Spurplanseite: Reihenfolge wie auf der Karte?
    for (n, vk), lst in _grp.items():
        if len(lst) < 2 or not nodes[n]["inset"]: continue
        v = np.array(vk, float); nrm = np.array([-v[1], v[0]])
        def gdir(r, n):
            e = r["first"] if r["a"] == n else r["last"]
            g = e["geom"]; p0 = np.array([nodes[n]["x"], nodes[n]["y"]])
            if math.dist(g[0], p0) > math.dist(g[-1], p0): g = g[::-1]
            L = 0; q = np.array(g[0])
            for pt in g[1:]:
                L += math.dist(q, pt); q = np.array(pt)
                if L > 1500: break
            return q - np.array(g[0])
        nrm_map = plan_map(nrm)
        order_plan = sorted(lst, key=lambda t: float(STACK.get(t[0], t[3]["off"]) @ nrm))
        # Kartenreihenfolge: Richtung der Strecke 1.5 km weg, quer zur Austrittsrichtung (in Karten-Koordinaten)
        vmap = plan_map(v)
        def gkey(t):
            d = gdir(t[1], n); return float(_cr(vmap, d))     # >0 = links der Austrittsrichtung
        order_geo = sorted(lst, key=lambda t: -gkey(t))
        if [t[0] for t in order_plan] != [t[0] for t in order_geo]:
            a_ = [nm(t[2]) for t in order_plan]; b_ = [nm(t[2]) for t in order_geo]
            bad3 += 1; print(f"  {nodes[n]['name']}: Strecken-Reihenfolge an einer Seite im Plan {a_}, auf der Karte {b_}")
            LAGE_R.append(dict(regel="L3", plan=nodes[n]["name"], text=f"{nodes[n]['name']}: Streckenreihenfolge {a_} statt {b_}"))
    print(f"  → {bad3} Befunde")
    json.dump(LAGE_R, open("lage_pruefung.json", "w"), ensure_ascii=False, indent=1)

    # ---------------------------------------------------------------- Prüfung 4: freie Strecke gegen OSM (17.10.)
    # Hinweis D. Eckenstein: "Zwischen Regionalplan und Bahnhöfen können Dinge zwischen Stuhl und Bank fallen"
    # (Olten–Dulliken, Schafis, Serrières–Neuchâtel). Alles, was auf der freien Strecke liegt (nicht in einem
    # gezeichneten Spurplan), wird mit dem Regionalplan verglichen: Gleiszahl, Spurwechsel, Abzweige/Nebengleise.
    print("\n== Prüfung 4: freie Strecke gegen OSM ==")
    bad4 = 0; P4 = []
    if "_R" in globals():
        from shapely.geometry import LineString as _L4, Point as _P4
        from shapely.strtree import STRtree as _T4
        _wl = {w_["id"]: _L4([_P[n_] for n_ in w_["nodes"]]) for w_ in _R if len(w_["nodes"]) > 1}
        _wid = list(_wl); _tree = _T4([_wl[i] for i in _wid])
        _wby = {w_["id"]: w_ for w_ in _R}
        _FEN = {}
        for n_ in MAJOR:                      # Planfenster der Spurpläne (spurplan_schema.py mit SPUR_FENSTER=1)
            k_ = nodes[n_].get("inset")
            if not k_: continue
            f_ = k_.replace("_regional", "") + "_fenster.json"
            if os.path.exists(f_):
                F_ = json.load(open(f_))
                if len(F_["achse"]) > 1: _FEN[n_] = _L4([_xy(a, b) for a, b in F_["achse"]]).buffer(F_["d_lim"], cap_style=2)
        _FALL = _P4(0, 0).buffer(0)
        _FENU = None
        if _FEN:
            from shapely.ops import unary_union as _uu
            _FENU = _uu(list(_FEN.values()))
        print(f"  Planfenster: {len(_FEN)} von {sum(1 for n_ in MAJOR if nodes[n_].get('inset'))} Spurplänen")
        def _in_plan(p): return _FENU is not None and _FENU.contains(p)
        _xo_w = {x_["way"] for v_ in XO.values() for x_ in v_}
        _deg4 = collections.Counter(n_ for w_ in _R for n_ in w_["nodes"])
        for r in routes:
            g_poly = _RPT.get(id(r))
            if g_poly is None or len(g_poly) < 2: continue
            G = _L4(g_poly); L = G.length; k_draw = rtracks(r)
            cov = set()
            nm_ = f"{nodes[r['a']]['name']} – {nodes[r['b']]['name']}"
            runs = []; cur = None
            for s_ in np.arange(30, L - 30, 25.0):
                p = G.interpolate(s_); q = G.interpolate(min(s_ + 5, L)); d_ = np.array([q.x - p.x, q.y - p.y]); d_ /= (np.linalg.norm(d_) or 1)
                _rad = 8 + 5 * k_draw                 # Suchbreite je nach Gleiszahl (4 Gleise liegen bis 20 m auseinander)
                near = [_wid[i] for i in _tree.query(p.buffer(_rad))]
                near = [w for w in near if _wl[w].distance(p) < _rad]
                if _in_plan(p): cur = None; continue          # im Spurplan eines Bahnhofs
                par = []
                for w in near:
                    t_ = _wby[w]["tags"]
                    if t_.get("service") in ("yard", "spur", "siding", "crossover"): continue
                    ln = _wl[w]; s2 = ln.project(p); a_ = ln.interpolate(max(s2 - 6, 0)); b_ = ln.interpolate(min(s2 + 6, ln.length))
                    v_ = np.array([b_.x - a_.x, b_.y - a_.y]); v_ /= (np.linalg.norm(v_) or 1)
                    if abs(float(v_ @ d_)) > 0.94: par.append(w)
                k_osm = len(par)
                if k_osm == 0: cur = None; continue                          # Achse liegt neben den Gleisen (grobe Topologie)
                if cur and cur[2] == k_osm: cur[1] = s_
                else: cur = [s_, s_, k_osm]; runs.append(cur)
            for a_, b_, k_ in runs:
                if k_ != k_draw and b_ - a_ >= 75:
                    bad4 += 1; P4.append(dict(art="gleiszahl", strecke=nm_, s0=round(a_), s1=round(b_), osm=k_, plan=k_draw))
                    print(f"  {nm_}: {round(a_)}–{round(b_)} m ab {nodes[r['a']]['name']}: OSM {k_} Gleise, Plan {k_draw}")
            # Abzweige/Nebengleise und Spurwechsel auf der freien Strecke
            main_n = set()
            for w_ in _R:
                if w_["tags"].get("service") or w_["id"] in cov: continue
                ln = _wl.get(w_["id"])
                if ln is None or ln.length < 50 or ln.distance(G) > 40: continue
                _pp = [_P[n_] for n_ in w_["nodes"]]
                if sum(1 for q_ in _pp if G.distance(_P4(q_)) < 40) >= 0.5 * len(_pp): main_n |= set(w_["nodes"])
            for w_ in _R:
                t_ = w_["tags"]
                if w_["id"] in cov or not t_.get("service") or w_["id"] in _xo_w or w_["id"] in NEBEN_DONE: continue
                ends = [n_ for n_ in (w_["nodes"][0], w_["nodes"][-1]) if n_ in main_n]
                if not ends: continue
                pt = _P4(_P[ends[0]]); s_ = G.project(pt)
                if G.distance(pt) > 40 or s_ < 30 or s_ > L - 30 or _in_plan(pt): continue
                both = all(n_ in main_n for n_ in (w_["nodes"][0], w_["nodes"][-1]))
                art = "spurwechsel" if (both and t_.get("service") == "crossover") else "nebengleis"
                bad4 += 1; P4.append(dict(art=art, strecke=nm_, s=round(s_), way=w_["id"], service=t_.get("service"), name=t_.get("name")))
                print(f"  {nm_}: {round(s_)} m ab {nodes[r['a']]['name']}: {'Spurwechsel' if art == 'spurwechsel' else 'Nebengleis/Anschluss'} "
                      f"(Way {w_['id']}, {t_.get('service')}{', ' + t_['name'] if t_.get('name') else ''}) nicht im Plan")
        json.dump(P4, open(f"{NAME}_pruef4.json", "w"), ensure_ascii=False, indent=1)
    print(f"  → {bad4} Befunde")

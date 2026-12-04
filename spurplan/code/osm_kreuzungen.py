"""OSM-Kreuzungen gegen den gezeichneten Plan (R5, 2.12.2026, REGELN 2.5 / 0.1).

Gegenrichtung zu osm_ids.py «GS» (Kreuzung im Plan ohne OSM-Grund): jede Stelle, an der sich zwei **gezeichnete** OSM-Gleise
in OSM kreuzen (ohne gemeinsamen Knoten), muss im Plan als Kreuzung erscheinen – und bei Niveautrennung (bridge/tunnel/layer)
mit Lücke im unteren Gleis. Anlass Rothrist–Born: die Unterführung 45838707 war im Plan auf 17 px gestaucht, die Kreuzung
lag auf dem Nachbarstück, keine Prüfung meldete die fehlende Lücke als solche.

  OK1  OSM-Kreuzung fehlt im Plan: die beiden Gleise (mit ihren durchgehenden Fortsetzungen) kreuzen sich im Plan nicht –
       ein Gleis liegt auf der falschen Seite (oder ein Ende ist weggeschnitten, dann Ausnahme)
  OK2  OSM-Niveautrennung, im Plan Kreuzung ohne Lücke

  python3 osm_kreuzungen.py --plaene <dir mit *.svg> --osm <datei|ordner>[,<datei|ordner>…] [--json out.json] [--nur region]
                            [--tests spurplan/tests_plaene.json]

Tests (R5b, 2.12.2026, Daniel: «data-hand = 0 als Test verankern, dazu ein Test Lücke genau dort, wo OSM-layer sich
unterscheiden»): Testfälle aus der JSON-Datei, Ergebnis unter «_tests» im --json; urteil.py --tests macht einen
gescheiterten Test zur Sperre (nicht veröffentlichbar).

--osm: OSM-JSON(.gz) mit «elements» (Way mit nodes + geometry oder Knoten-Elemente); Ordner = alle *.json darin.
Bahnhofpläne zählen nur Kreuzungen innerhalb der gezeichneten Weichen/Prellböcke (± 60 m), Regionalpläne alle.
"""
import glob, gzip, json, math, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osm_ids
from shapely.geometry import LineString, Point, MultiPoint
from shapely.strtree import STRtree


def osm_laden(quellen):
    W, WT, N = {}, {}, {}
    for q in quellen:
        fs = sorted(glob.glob(os.path.join(q, "*.json"))) if os.path.isdir(q) else [q]
        for f in fs:
            try:
                D = json.load(gzip.open(f) if f.endswith(".gz") else open(f))
            except Exception:
                continue
            el = D.get("elements") if isinstance(D, dict) else None
            if not isinstance(el, list): continue
            for e in el:
                if not isinstance(e, dict): continue
                if e.get("type") == "node" and "lat" in e: N[e["id"]] = (e["lon"], e["lat"])
                elif e.get("type") == "way" and e.get("nodes"):
                    W[e["id"]] = e["nodes"]; WT[e["id"]] = e.get("tags", {})
                    for n, g in zip(e["nodes"], e.get("geometry") or []):
                        if g: N[n] = (g["lon"], g["lat"])
    return W, WT, N


def _xy(ll, lat0):
    return (ll[0] * 111320 * math.cos(math.radians(lat0)), ll[1] * 110540)


def niveau(t):
    try: lay = float(t.get("layer", 0) or 0)
    except ValueError: lay = 0
    return (1 if t.get("bridge") not in (None, "no") else 0) - (1 if t.get("tunnel") not in (None, "no") else 0) + lay


def pruefen(svg, W, WT, N, regional):
    L, K = osm_ids.lesen(svg)
    WS = [LineString(q) for q in osm_ids.weiss(svg) if len(q) > 1]
    je_way = collections.defaultdict(list)
    for l in L:
        if len(l["pts"]) > 1:
            for w in l["ways"]: je_way[w].append(LineString(l["pts"]))
    D = [w for w in je_way if w in W and all(n in N for n in W[w]) and len(W[w]) > 1
         and WT[w].get("railway") in ("rail", "narrow_gauge", "light_rail", "tram", "subway", "funicular")]
    if not D: return [], 0
    lat0 = sum(N[W[D[0]][0]][1] for _ in [0])
    G = {w: LineString([_xy(N[n], lat0) for n in W[w]]) for w in D}
    # Bahnhofplan: nur innerhalb der gezeichneten Knoten (± 60 m)
    huelle = None
    if not regional:
        kp = [_xy(N[k["n"]], lat0) for k in K if k["n"] in N]
        if len(kp) >= 3: huelle = MultiPoint(kp).convex_hull.buffer(60)
    end = collections.defaultdict(set)
    for w in D:
        end[W[w][0]].add(w); end[W[w][-1]].add(w)

    def kette(w, tiefe=3):
        """gezeichnete durchgehende Fortsetzungen (Endknoten mit genau einem anderen gezeichneten Way)"""
        ws, rand = {w}, [w]
        for _ in range(tiefe):
            neu = []
            for v in rand:
                for n in (W[v][0], W[v][-1]):
                    o = [x for x in end[n] if x != v]
                    if len(o) == 1 and o[0] not in ws: ws.add(o[0]); neu.append(o[0])
            rand = neu
        return ws

    baum = STRtree([G[w] for w in D]); bef = []; n_k = 0
    for i, a in enumerate(D):
        for j in baum.query(G[a]):
            b = D[int(j)]
            if b <= a or set(W[a]) & set(W[b]) or not G[a].crosses(G[b]): continue
            X = G[a].intersection(G[b])
            ps = [X] if X.geom_type == "Point" else [g for g in getattr(X, "geoms", []) if g.geom_type == "Point"]
            if not ps: continue
            if huelle is not None and not huelle.contains(ps[0]): continue
            n_k += 1
            ka, kb = kette(a), kette(b)
            la = [g for w in ka for g in je_way[w]]; lb = [g for w in kb for g in je_way[w]]
            schnitt = []
            for ga in la:
                for gb in lb:
                    if ga.crosses(gb):          # Berühren/Einmünden ist keine Kreuzung (Aarau West: 540 mündet statt zu kreuzen)
                        Y = ga.intersection(gb)
                        schnitt += [Y] if Y.geom_type == "Point" else [g for g in getattr(Y, "geoms", []) if g.geom_type == "Point"]
            # Ort im Plan: nächstes Punktpaar der beiden gezeichneten Gleise
            from shapely.ops import nearest_points
            best = None
            for ga in je_way[a]:
                for gb in je_way[b]:
                    p, q = nearest_points(ga, gb); d = p.distance(q)
                    if best is None or d < best[0]: best = (d, ((p.x + q.x) / 2, (p.y + q.y) / 2))
            if best is None: continue
            va, vb = niveau(WT[a]), niveau(WT[b])
            txt_w = f"Way {a} ({WT[a].get('ref', '')}{' ' + WT[a].get('railway:track_ref', '') if WT[a].get('railway:track_ref') else ''}, Ebene {va:g}) × Way {b} ({WT[b].get('ref', '')}{' ' + WT[b].get('railway:track_ref', '') if WT[b].get('railway:track_ref') else ''}, Ebene {vb:g})"
            if not schnitt:
                bef.append(dict(regel="OK1", x=round(best[1][0], 1), y=round(best[1][1], 1), ways=[a, b], abstand=round(best[0], 1),
                                text=f"OSM-Kreuzung fehlt im Plan: {txt_w} kreuzen sich in OSM, im Plan nicht (nächster Abstand {best[0]:.0f} px)"))
                continue
            if va != vb:
                # Stelle im Plan: Schnitt der beiden Ways selbst, sonst der Kettenschnitt am nächsten bei ihnen
                eigen = [q for ga in je_way[a] for gb in je_way[b] if ga.crosses(gb) for Y in [ga.intersection(gb)]
                         for q in ([Y] if Y.geom_type == "Point" else [g for g in getattr(Y, "geoms", []) if g.geom_type == "Point"])]
                p = eigen[0] if eigen else min(schnitt, key=lambda q: q.distance(Point(best[1])))
                if not any(g.distance(p) <= 4.0 for g in WS):
                    bef.append(dict(regel="OK2", x=round(p.x, 1), y=round(p.y, 1), ways=[a, b],
                                    text=f"OSM-Niveautrennung, im Plan ohne Lücke: {txt_w}"))
    return bef, n_k


def gezeichnete_kreuzungen(svg, W, WT, nur_st=None):
    """Alle Kreuzungen zweier gezeichneter Gleise (ID-Schicht) ohne gemeinsamen OSM-Knoten: [(Punkt, ways_a, ways_b, Lücke?)].
    nur_st: im Regionalplan nur Linien dieses Bahnhofs (data-st)."""
    L, _K = osm_ids.lesen(svg)
    L = [l for l in L if len(l["pts"]) > 1 and l["ways"]]
    WS = [LineString(q) for q in osm_ids.weiss(svg) if len(q) > 1]
    G = [LineString(l["pts"]) for l in L]
    kn = [set(n for w in l["ways"] for n in W.get(w, [])) for l in L]
    erg = []
    baum = STRtree(G)
    for i, a in enumerate(G):
        for j in baum.query(a):
            j = int(j)
            if j <= i or L[i]["ways"] & L[j]["ways"] or kn[i] & kn[j] or not a.crosses(G[j]): continue
            if nur_st is not None and nur_st not in (L[i]["st"], L[j]["st"]): continue     # Region: Kreuzungen mit Gleisen des Bahnhofs
            X = a.intersection(G[j])
            for p in ([X] if X.geom_type == "Point" else [g for g in getattr(X, "geoms", []) if g.geom_type == "Point"]):
                if any(p.distance(Point(q)) < 0.5 for l in (L[i], L[j]) for q in (l["pts"][0], l["pts"][-1])): continue   # Einmündung
                erg.append((p, L[i]["ways"], L[j]["ways"], any(g.distance(p) <= 4.0 for g in WS)))
    return erg, WS


def test_luecke_wie_osm(svg, W, WT, nur_st=None):
    """R5b (Daniel 2.12.2026): Lücke genau dort, wo sich die OSM-Ebenen (layer/bridge/tunnel) unterscheiden.
    Jede gezeichnete Kreuzung mit verschiedener OSM-Ebene hat eine Lücke, jede mit gleicher keine, und jede Lücke liegt an
    einer Kreuzung mit verschiedener Ebene."""
    erg, WS = gezeichnete_kreuzungen(svg, W, WT, nur_st)
    fehler = []
    for p, wa, wb, luecke in erg:
        na, nb = {niveau(WT[w]) for w in wa if w in WT}, {niveau(WT[w]) for w in wb if w in WT}
        if not na or not nb: continue
        verschieden = not (na & nb)
        if verschieden and not luecke:
            fehler.append(dict(x=round(p.x, 1), y=round(p.y, 1), text=f"Niveautrennung ohne Lücke: {sorted(wa)} × {sorted(wb)}"))
        if luecke and not verschieden:
            fehler.append(dict(x=round(p.x, 1), y=round(p.y, 1), text=f"Lücke ohne Niveautrennung: {sorted(wa)} × {sorted(wb)}"))
    kpts = [p for p, wa, wb, lu in erg if lu]
    huelle = None
    if nur_st is not None:
        from shapely.ops import unary_union
        Ls, _K = osm_ids.lesen(svg)
        gs = [LineString(l["pts"]) for l in Ls if l["st"] == nur_st and len(l["pts"]) > 1]
        huelle = unary_union(gs).buffer(6.0) if gs else None
    for g in WS:
        if nur_st is not None and (huelle is None or not huelle.intersects(g)): continue   # Region: nur Lücken an Gleisen des Bahnhofs
        if not any(g.distance(p) <= 4.0 for p in kpts):
            c = g.centroid; fehler.append(dict(x=round(c.x, 1), y=round(c.y, 1), text="Lücke ohne Kreuzung"))
    return fehler, len(erg)


def test_ohne_handlinien(svg, nur_st=None):
    L, _K = osm_ids.lesen(svg)
    h = [l for l in L if "data-hand" in l["attrs"] and (nur_st is None or l["st"] == nur_st)]
    return [dict(x=round(l["pts"][0][0], 1), y=round(l["pts"][0][1], 1), text=f"Handlinie (data-hand), Ways {sorted(l['ways'])}") for l in h]


def tests_laufen(datei, plaene_dir, W, WT):
    """Testfälle aus spurplan/tests_plaene.json: [{id, art, plan, bahnhof?}] -> Liste mit ok/fehler"""
    T = json.load(open(datei)); aus = []
    for t in T.get("tests", []):
        f = os.path.join(plaene_dir, t["plan"] + ".svg")
        if not os.path.exists(f):
            aus.append(dict(t, ok=False, fehler=[dict(text=f"Plan {t['plan']} fehlt")])); continue
        svg = open(f).read(); st = t.get("bahnhof") if t["plan"].startswith("region") else None
        if t["art"] == "ohne_handlinien": fe = test_ohne_handlinien(svg, st); n = None
        elif t["art"] == "luecke_wie_osm": fe, n = test_luecke_wie_osm(svg, W, WT, st)
        else: fe, n = [dict(text=f"unbekannte Testart {t['art']}")], None
        aus.append(dict(t, ok=not fe, fehler=fe, kreuzungen=n))
        print(f"Test {t['id']:28s} {t['plan']:12s} {'bestanden' if not fe else 'NICHT bestanden'}"
              + (f" ({n} Kreuzungen)" if n is not None else "") + "".join(f"\n    {x['text']} @ {x.get('x')},{x.get('y')}" for x in fe[:8]))
    return aus


if __name__ == "__main__":
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    W, WT, N = osm_laden(arg("--osm").split(","))
    print(f"OSM: {len(W)} Ways, {len(N)} Knoten")
    alle = {}; summe = collections.Counter()
    for f in sorted(g for g in glob.glob(os.path.join(arg("--plaene"), "*.svg")) if not g.endswith("schalter_inventur.svg")):   # V2a-Karte, keine Gleise
        plan = os.path.basename(f)[:-4]
        if arg("--nur") and not re.search(arg("--nur"), plan): continue
        svg = open(f).read()
        if 'class="osm-ids"' not in svg: continue
        b, n = pruefen(svg, W, WT, N, plan.startswith("region"))
        alle[plan] = dict(osm_kreuzungen=n, befunde=b); summe.update(x["regel"] for x in b)
        if b or n: print(f"{plan:28s} OSM-Kreuzungen {n:3d}  OK1 {sum(1 for x in b if x['regel'] == 'OK1')}  OK2 {sum(1 for x in b if x['regel'] == 'OK2')}")
    print("gesamt:", dict(summe))
    if arg("--tests"):
        alle["_tests"] = tests_laufen(arg("--tests"), arg("--plaene"), W, WT)
        print("Tests:", sum(1 for t in alle["_tests"] if t["ok"]), "von", len(alle["_tests"]), "bestanden")
    if arg("--json"): json.dump(alle, open(arg("--json"), "w"), ensure_ascii=False, indent=1)

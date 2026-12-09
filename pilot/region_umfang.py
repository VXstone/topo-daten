"""Pilot P0T2 (Daniel 8.12.2026, schritte.json P0T2) – Umfang einer Region aus OSM, ohne heutigen Plan und ohne ID-Schicht.

Eingabe pilot/regionen/<region>.json: Bahnhöfe (SBB-Kürzel), Strecken als Kürzel-Folgen, Planränder (Kürzel + Meter über den
Bahnhof hinaus). Ablauf:
  1 Bahnhöfe: SBB-Dienststellen (atlas) → Koordinate; OSM-Station mit gleichem Kürzel/UIC → Abstand prüfen (> 150 m = Verdacht).
  2 Strecken: kürzester Weg im OSM-Gleisgraph (nur Streckengleise usage=main/branch, ohne service) zwischen aufeinanderfolgenden
    Kürzeln → Achse der Region.
  3 Gleise: jedes Rail-Way, das an einer Achse liegt (≤ quer_m), dazu Nebengleise, die mit diesen verbunden sind und nahe einem
    Bahnhof der Liste liegen (≤ bahnhof_m). Planränder: über den Randbahnhof hinaus nur rand_m Gleis, dann offenes Ende (Pfeil).
    Ausschluss-Kreise (z. B. RBL) schneiden ab.
  4 Ausgabe: <out>/<region>_umfang.json (ways, knoten je Bahnhof, Ränder, Prüfung) und <out>/<region>_umfang.png (Karte).

  python3 pilot/region_umfang.py baden_limmattal --osm schweiz_bahn.json.gz --dst dienststellen.csv.gz --out <ordner>
"""
import collections, csv, gzip, heapq, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def laden(osm):
    D = json.load(gzip.open(osm) if osm.endswith(".gz") else open(osm))
    E = D["elements"] if isinstance(D, dict) else D
    W, WT, LL, NT = {}, {}, {}, {}
    for e in E:
        if e["type"] == "way":
            t = e.get("tags", {})
            if t.get("railway") != "rail" or t.get("disused") or t.get("abandoned"): continue
            W[e["id"]] = e["nodes"]; WT[e["id"]] = t
            for n, p in zip(e["nodes"], e.get("geometry", [])):
                if p: LL[n] = (p["lat"], p["lon"])
        elif e["type"] == "node":
            NT[e["id"]] = (e.get("tags", {}), e.get("lat"), e.get("lon"))
    return W, WT, LL, NT


def main():
    region = sys.argv[1]
    cfg = json.load(open(os.path.join(HERE, "regionen", region + ".json")))
    W, WT, LL, NT = laden(arg("--osm"))
    R = {r["abk"]: r for r in csv.DictReader(gzip.open(arg("--dst"), "rt", encoding="utf-8"), delimiter=";") if r["abk"]}
    out = arg("--out", "/tmp"); os.makedirs(out, exist_ok=True)
    lat0, lon0 = cfg["mitte"]; kx = 111320 * math.cos(math.radians(lat0))
    xy = lambda ll: ((ll[1] - lon0) * kx, (ll[0] - lat0) * 110540)
    P = {n: xy(ll) for n, ll in LL.items()}
    dist = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1])

    # 1 Bahnhöfe
    bf, pruef = {}, []
    osm_st = {}
    for nid, (t, la, lo) in NT.items():
        if la is None: continue
        for k in ("railway:ref",):
            if t.get(k): osm_st.setdefault(t[k], (nid, (la, lo), t.get("name")))
    for abk in cfg["bahnhoefe"]:
        r = R.get(abk)
        if not r or not r["lat"]:
            pruef.append(f"{abk}: nicht in Dienststellen"); continue
        p = xy((float(r["lat"]), float(r["lon"])))
        bf[abk] = dict(name=r["name"], uic=r["nummer"], p=p)
        o = osm_st.get(abk)
        if o:
            d = dist(p, xy(o[1])); bf[abk]["osm"] = o[0]
            pruef.append(f"{abk} {r['name']}: OSM-Station {o[0]} «{o[2]}» {d:.0f} m" + ("  VERDACHT" if d > 150 else ""))
        else:
            pruef.append(f"{abk} {r['name']}: keine OSM-Station mit Kürzel (nur Betriebspunkt)")

    # Gleisgraph
    adj = collections.defaultdict(list)          # n -> [(m, w, länge)]
    for w, ns in W.items():
        for a, b in zip(ns, ns[1:]):
            if a in P and b in P:
                d = dist(P[a], P[b]); adj[a].append((b, w, d)); adj[b].append((a, w, d))
    strecke = lambda w: WT[w].get("usage") in ("main", "branch") and not WT[w].get("service")
    fahrbar = lambda w: WT[w].get("service") not in ("yard", "siding", "spur")       # Weg suchen: auch Verbinder/ohne usage
    strafe = lambda w: 1.0 if strecke(w) else 3.0
    aus = [(xy(k["mitte"]), k["r"]) for k in cfg.get("ausschluss", [])]
    gesperrt = lambda n: any(dist(P[n], c) < r for c, r in aus)

    def naechster(p, nur_strecke=True):
        best = None
        for n, q in P.items():
            if n not in adj: continue
            if nur_strecke and not any(strecke(w) for _, w, _ in adj[n]): continue
            d = dist(p, q)
            if best is None or d < best[0]: best = (d, n)
        return best[1]

    def weg(a, b):
        D, prev, h = {a: 0}, {}, [(0, a)]
        while h:
            d, n = heapq.heappop(h)
            if n == b: break
            if d > D.get(n, 1e18): continue
            for m, w, l in adj[n]:
                if not fahrbar(w) or gesperrt(m): continue
                l = l * strafe(w)
                if d + l < D.get(m, 1e18): D[m] = d + l; prev[m] = (n, w); heapq.heappush(h, (d + l, m))
        if b not in D: return None
        pf, ws, n = [b], [], b
        while n != a: n, w = prev[n]; pf.append(n); ws.append(w)
        return pf[::-1], ws

    # 2 Achsen
    achsen, achs_ways = [], set()
    for folge in cfg["strecken"]:
        for s, z in zip(folge, folge[1:]):
            r = weg(naechster(bf[s]["p"]), naechster(bf[z]["p"]))
            if not r: pruef.append(f"Strecke {s}–{z}: kein Weg"); continue
            L = sum(dist(P[a], P[b]) for a, b in zip(r[0], r[0][1:])); luft = dist(bf[s]["p"], bf[z]["p"])
            if L > 2 * luft + 500: pruef.append(f"Strecke {s}–{z}: Umweg {L:.0f} m bei {luft:.0f} m Luftlinie – Achse verworfen")
            achsen.append(dict(von=s, bis=z, knoten=r[0], laenge=round(L)))
            achs_ways |= set(r[1])
    achs_pkt = [P[n] for a in achsen for n in a["knoten"]]
    # Raster für Abstand zur Achse
    G = collections.defaultdict(list)
    for q in achs_pkt: G[(int(q[0] // 100), int(q[1] // 100))].append(q)

    def d_achse(p):
        i, j = int(p[0] // 100), int(p[1] // 100); best = 1e9
        for di in (-2, -1, 0, 1, 2):
            for dj in (-2, -1, 0, 1, 2):
                for q in G.get((i + di, j + dj), ()): best = min(best, dist(p, q))
        return best

    rand = list(cfg["raender"])
    def im_rand(n):                               # Knoten jenseits eines Planrands
        p = P[n]
        for k in rand:
            c = bf[k["abk"]]["p"]; ax = k["richtung"]                 # Einheitsvektor nach aussen (Ost, Nord)
            vx, vy = p[0] - c[0], p[1] - c[1]
            if vx * ax[0] + vy * ax[1] > k["rand_m"] and abs(vx * ax[1] - vy * ax[0]) < k.get("breite_m", 700): return True
        return False

    def nah_bf(p):
        return min(dist(p, b["p"]) for b in bf.values())
    bm = cfg.get("bahnhof_m_je", {})
    def nah_knoten(n):          # im Umfang: an einer Achse oder im Bahnhofsbereich (Radius je Bahnhof, sonst bahnhof_m)
        p = P[n]
        return d_achse(p) <= cfg["quer_m"] or any(dist(p, b["p"]) <= bm.get(k, cfg["bahnhof_m"]) for k, b in bf.items())

    # 3 Gleise: Ways mit Knoten an der Achse oder im Bahnhofsbereich, zusammenhängend mit der Achse
    q, ways = collections.deque(achs_ways), set(achs_ways)
    while q:
        w = q.popleft()
        for n in W[w]:
            for m, w2, _ in adj.get(n, ()):
                if w2 in ways: continue
                ps = [P[x] for x in W[w2] if x in P]
                if not ps: continue
                nah = sum(1 for x in W[w2] if x in P and nah_knoten(x))
                if nah * 2 >= len(ps) and not all(gesperrt(x) for x in W[w2] if x in P):
                    ways.add(w2); q.append(w2)
    # Knoten im Fenster: nicht jenseits Rand, nicht gesperrt
    innen = {n for w in ways for n in W[w] if n in P and not im_rand(n) and not gesperrt(n)
             and nah_knoten(n)}
    ways = {w for w in ways if sum(1 for n in W[w] if n in innen) >= 2}
    # Enden im Umfang: Planrand (Nachbar jenseits eines Rands oder im Ausschluss) oder Lücke (Nachbar zu weit von Achse/Bahnhof)
    planrand, luecke = set(), set()
    for w in ways:
        ns = W[w]
        for a, b in list(zip(ns, ns[1:])) + list(zip(ns[1:], ns)):
            if a in innen and b in P and b not in innen:
                (planrand if (im_rand(b) or gesperrt(b)) else luecke).add(a)
    for n in luecke: pruef.append(f"Lücke im Umfang bei Knoten {n} ({LL[n][0]:.5f}, {LL[n][1]:.5f})")
    knoten_bf = collections.defaultdict(list)
    for n in innen:
        t = NT.get(n, ({},))[0]
        if t.get("railway") in ("switch", "buffer_stop", "railway_crossing"):
            b = min(bf, key=lambda k: dist(P[n], bf[k]["p"]))
            knoten_bf[b].append(n)
    erg = dict(region=region, ways=sorted(ways), knoten_innen=sorted(innen), planrand=sorted(planrand), luecke=sorted(luecke), bahnhoefe={k: dict(v, p=[round(v["p"][0]), round(v["p"][1])]) for k, v in bf.items()},
               achsen=[dict(a, knoten=len(a["knoten"])) for a in achsen], weichen_je_bahnhof={k: len(v) for k, v in knoten_bf.items()},
               pruefung=pruef, mitte=cfg["mitte"])
    json.dump(erg, open(os.path.join(out, region + "_umfang.json"), "w"), indent=1, ensure_ascii=False)
    print("\n".join(pruef)); print(f"Achsen {len(achsen)}, Ways {len(ways)}, Knoten {len(innen)}, Weichen/Prellböcke je Bahnhof {dict(erg['weichen_je_bahnhof'])}")

    # 4 Karte
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(16, 11), dpi=110)
    xs = [P[n][0] for n in innen]; ys = [P[n][1] for n in innen]
    x0, x1, y0, y1 = min(xs) - 800, max(xs) + 800, min(ys) - 600, max(ys) + 600
    for w, ns in W.items():
        ps = [P[n] for n in ns if n in P]
        if not ps or not any(x0 < p[0] < x1 and y0 < p[1] < y1 for p in ps): continue
        if w in ways:
            seg, segs = [], []
            for n in ns:
                if n in innen and n in P: seg.append(P[n])
                else:
                    if len(seg) > 1: segs.append(seg)
                    seg = []
            if len(seg) > 1: segs.append(seg)
            for s in segs:
                ax.plot([p[0] for p in s], [p[1] for p in s], color="#1a8a3a" if strecke(w) else "#222", lw=1.6 if strecke(w) else 0.8, zorder=3)
        else:
            ax.plot([p[0] for p in ps], [p[1] for p in ps], color="#c8c8c8", lw=0.6, zorder=1)
    for k, b in bf.items():
        ax.plot(*b["p"], "o", ms=6, mfc="white", mec="#c0392b", zorder=5)
        ax.annotate(f"{b['name']} ({k})", b["p"], xytext=(6, 6), textcoords="offset points", fontsize=8.5, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    for k in rand:
        c = bf[k["abk"]]["p"]; ax_ = k["richtung"]; e = (c[0] + ax_[0] * k["rand_m"], c[1] + ax_[1] * k["rand_m"])
        ax.plot([e[0] - ax_[1] * 250, e[0] + ax_[1] * 250], [e[1] + ax_[0] * 250, e[1] - ax_[0] * 250], color="#e67e22", lw=2.2, zorder=4)
        ax.annotate(f"Planrand ({k['wohin']})", e, xytext=(4, -14), textcoords="offset points", fontsize=8, color="#e67e22")
    for c, r in aus:
        ax.add_patch(plt.Circle(c, r, fill=True, fc="#e67e22", alpha=0.08, ec="#e67e22", ls="--"))
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title(f"Pilot P0T2 – Umfang Region {cfg['titel']} aus OSM: grün Streckengleis, schwarz Nebengleis, grau nicht im Plan, orange Planrand/Ausschluss", fontsize=10)
    ax.plot([x0 + 300, x0 + 1300], [y0 + 250, y0 + 250], color="k", lw=2); ax.text(x0 + 300, y0 + 320, "1 km", fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(out, region + "_umfang.png"))
    # Lupen: Knoten im Detail (grün/schwarz im Plan, grau nicht)
    lupen = cfg.get("lupen", [])
    if lupen:
        fig, axs = plt.subplots(2, (len(lupen) + 1) // 2, figsize=(18, 10), dpi=100)
        for a, (abk, r) in zip(axs.flat, lupen):
            c = bf[abk]["p"]
            for w, ns in W.items():
                ps = [P[n] for n in ns if n in P]
                if not any(abs(p[0] - c[0]) < r * 1.5 and abs(p[1] - c[1]) < r for p in ps): continue
                a.plot([p[0] for p in ps], [p[1] for p in ps], color="#c8c8c8", lw=0.7, zorder=1)
                if w in ways:
                    seg = []
                    for n in ns + [None]:
                        if n in innen: seg.append(P[n]); continue
                        if len(seg) > 1: a.plot([p[0] for p in seg], [p[1] for p in seg], color="#1a8a3a" if strecke(w) else "#222", lw=1.6 if strecke(w) else 0.9, zorder=3)
                        seg = []
            for k, b in bf.items():
                if abs(b["p"][0] - c[0]) < r * 1.5 and abs(b["p"][1] - c[1]) < r:
                    a.plot(*b["p"], "o", ms=5, mfc="white", mec="#c0392b", zorder=5); a.annotate(k, b["p"], xytext=(4, 4), textcoords="offset points", fontsize=8)
            a.set_xlim(c[0] - r * 1.5, c[0] + r * 1.5); a.set_ylim(c[1] - r, c[1] + r); a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([])
            a.set_title(f"{bf[abk]['name']} (±{r} m)", fontsize=10)
        for a in list(axs.flat)[len(lupen):]: a.axis("off")
        fig.tight_layout(); fig.savefig(os.path.join(out, region + "_lupen.png"))


if __name__ == "__main__":
    main()

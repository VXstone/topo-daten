"""Pilot P0T2 (Daniel 8.12.2026, schritte.json P0T2) – Regionalplan mit dem SAT-Kern: zerlegen, Fenster einzeln lösen, zusammensetzen.

Eingabe: <region>_umfang.json aus pilot/region_umfang.py (Ways und Knoten der Region, Bahnhöfe nach SBB-Kürzel).
Stufen:
  1 Gleisgraph der Region (nur Knoten im Umfang); Topologie-Knoten = Weiche, Kreuzung, Prellbock, Planrand.
  2 Zerlegung: Weichen/Kreuzungen, die längs Gleis ≤ CLUSTER_M auseinander liegen, bilden ein Bahnhofsfenster (Killwangen West +
    Killwangen-Spreitenbach werden so ein Fenster); Prellbock-Gleise und Gleise zum Planrand gehören zum Fenster ihrer Weiche.
    Alles zwischen zwei Fenstern ist Strecke; parallele Streckengleise zwischen denselben Fenstern bilden ein Bündel.
    Bahnhöfe ohne Weiche (Neuenhof, Dättwil) sind Punkte auf der Strecke.
  3 Fenster: je Fenster pilot/sat_layout.py (Graph mit innen_menge, richtung, layout) – Ports = offene Enden zu den Strecken.
  4 Anordnung (CP-SAT): jedes Fenster wird nach seiner geografischen Achse gedreht (45°-Schritte) und verschoben; jede Strecke
    läuft oktilinear von Port zu Port (aus dem Fenster gerade heraus, höchstens eine Richtungsänderung dazwischen).
    Hart: Reihenfolge nach Geografie (REGELN «Geografie leitet die Reihenfolge»: klar nördlich bleibt nördlich, klar östlich
    bleibt östlich), Fenster überlappen nicht. Weich: kurze Strecken, wenig Knicke, Richtung nahe der Geografie.
  5 Zeichnen: ein SVG mit ID-Schicht (wie sat_layout), damit grundpruefung.py und id_topologie.py prüfen.

  python3 pilot/region.py baden_limmattal --osm schweiz_bahn.json.gz --umfang <ordner>/baden_limmattal_umfang.json --out <ordner> [--zeit 60]
"""
import collections, json, math, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sat_layout as SL

CLUSTER_M = 500.0        # Weichen näher als das (längs Gleis) gehören in dasselbe Fenster; dazu: gleicher nächster SBB-Bahnhof
RAND_M = 800.0           # längere Gleise bis zu einem Ende im Umfang sind eine Lücke im Umfang (Befund), kein Planrand
STUMMEL_M = 40.0         # so viel Strecke zeigt ein Fenster an seinem Port


def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


# ---------------------------------------------------------------- 1 Gleisgraph der Region
class Region:
    def __init__(self, O, U):
        self.O, self.U = O, U
        self.ways = [w for w in U["ways"] if w in O["W"]]
        innen = set(U["knoten_innen"]); self.planrand = set(U.get("planrand", [])); self.luecke = set(U.get("luecke", []))
        lat0, lon0 = U["mitte"]; kx = 111320 * math.cos(math.radians(lat0))
        self.P = {}
        for w in self.ways:
            for n, g in zip(O["W"][w], O["WG"][w]):
                if g and n in innen: self.P.setdefault(n, ((g[1] - lon0) * kx, (g[0] - lat0) * 110540))
        self.adj = collections.defaultdict(list)
        for w in self.ways:
            ns = O["W"][w]
            for a, b in zip(ns, ns[1:]):
                if a in self.P and b in self.P: self.adj[a].append((b, w)); self.adj[b].append((a, w))
        NT = O["NT"]
        def typ(n):
            d = len(self.adj[n])
            if d == 2: return None
            if d == 1:
                weiter = O["an"].get(n, set()) - set(self.ways)
                if NT.get(n, {}).get("railway") == "buffer_stop": return "prellbock"
                # Ende im Umfang, aber in OSM geht ein Gleis der Region weiter → Planrand; sonst Ende eines Nebengleises
                if n in self.planrand: return "rand"
                return "luecke" if n in self.luecke else ("rand" if weiter else "prellbock")
            return "weiche" if d == 3 else "kreuzung"
        self.typ = {n: t for n in self.adj if (t := typ(n))}
        # Ketten zwischen Topologie-Knoten
        self.ketten, besucht = [], set()
        for s in self.typ:
            for m, w in self.adj[s]:
                if (s, m, w) in besucht: continue
                pf, prev, cur, cw = [s], s, m, w
                besucht |= {(s, m, w), (m, s, w)}
                while cur not in self.typ:
                    pf.append(cur)
                    nx = [(x, ww) for x, ww in self.adj[cur] if not (x == prev and ww == cw)]
                    if not nx: break
                    x, ww = nx[0]; besucht |= {(cur, x, ww), (x, cur, ww)}; prev, cur, cw = cur, x, ww
                pf.append(cur)
                L = sum(math.dist(self.P[a], self.P[b]) for a, b in zip(pf, pf[1:]))
                ws = {ww for a, b in zip(pf, pf[1:]) for (x, ww) in self.adj[a] if x == b}
                self.ketten.append(dict(a=s, b=cur, nodes=pf, laenge=L, ways=ws,
                                        haupt=all(not O["WT"][ww].get("service") for ww in ws)))

    # ------------------------------------------------------------ 2 Zerlegung
    def zerlegen(self):
        par = {n: n for n in self.typ}
        def f(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        kern = lambda n: self.typ[n] in ("weiche", "kreuzung")
        for k in self.ketten:
            a, b = k["a"], k["b"]
            if a == b: continue
            # Weichen nah beisammen; Prellbock und Planrand zum Fenster ihrer Weiche
            if (kern(a) and kern(b) and k["laenge"] <= CLUSTER_M) or (kern(a) != kern(b) and "luecke" not in (self.typ[a], self.typ[b])):
                par[f(a)] = f(b)
        # Weichen, deren nächster SBB-Betriebspunkt derselbe ist und die über Gleis ≤ 1500 m verbunden sind: ein Fenster
        bf = self.U["bahnhoefe"]
        naechst = {n: min(bf, key=lambda k: math.dist(self.P[n], bf[k]["p"])) for n in self.typ if kern(n)}
        for k in self.ketten:
            a, b = k["a"], k["b"]
            if a != b and kern(a) and kern(b) and naechst[a] == naechst[b] and k["laenge"] <= 1500: par[f(a)] = f(b)
        gruppen = collections.defaultdict(set)
        for n in self.typ: gruppen[f(n)].add(n)
        # Fenster nur, wo eine Weiche/Kreuzung ist (ein reines Stück Planrand–Planrand bleibt Strecke)
        self.fenster = {}
        bf = self.U["bahnhoefe"]
        for g, ns in gruppen.items():
            if not any(kern(n) for n in ns): continue
            pts = [self.P[n] for n in ns if kern(n)]
            c = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
            name = min(bf, key=lambda k: math.dist(c, bf[k]["p"]))
            self.fenster[g] = dict(knoten=ns, mitte=c, bahnhof=name)
        # Namen eindeutig (zwei Fenster beim selben Bahnhof: Spurwechsel davor/danach)
        zahl = collections.Counter(f_["bahnhof"] for f_ in self.fenster.values())
        for g, f_ in sorted(self.fenster.items(), key=lambda kv: (kv[1]["bahnhof"], kv[1]["mitte"][0])):
            f_["id"] = f_["bahnhof"] if zahl[f_["bahnhof"]] == 1 else f'{f_["bahnhof"]}_{sum(1 for x in self.fenster.values() if x["bahnhof"] == f_["bahnhof"] and "id" in x) + 1}'
        self.fen_von = {n: g for g, f_ in self.fenster.items() for n in f_["knoten"]}
        # Ketten: innen (beide Enden im selben Fenster) oder Strecke (zwischen zwei Fenstern / Fenster und Planrand ohne Fenster)
        self.strecken = []
        for i, k in enumerate(self.ketten):
            fa, fb = self.fen_von.get(k["a"]), self.fen_von.get(k["b"])
            if fa is not None and fa == fb: k["fenster"] = fa; continue
            k["fenster"] = None; self.strecken.append(i)
        return self

    def fenster_knoten(self, g):
        """OSM-Knoten des Fensters: innere Ketten ganz, Strecken als Stummel (≥ STUMMEL_M, mindestens ein Knoten)."""
        S = set()
        for k in self.ketten:
            if k["fenster"] == g: S |= set(k["nodes"])
        ports = []
        for i in self.strecken:
            k = self.ketten[i]
            for ende, ns in ((k["a"], k["nodes"]), (k["b"], k["nodes"][::-1])):
                if self.fen_von.get(ende) != g: continue
                s, j = 0.0, 1
                S.add(ns[0])
                while j < len(ns) - 1:
                    S.add(ns[j]); s += math.dist(self.P[ns[j - 1]], self.P[ns[j]])
                    if s >= STUMMEL_M: break
                    j += 1
                ports.append(dict(kette=i, knoten=ns[min(j, len(ns) - 2)], von_a=ende == k["a"] and ns is k["nodes"]))
        return S, ports


def main():
    region = sys.argv[1]
    out = arg("--out", "/tmp/p0t2"); os.makedirs(out, exist_ok=True)
    lauf(region, arg("--osm"), arg("--umfang"), out, float(arg("--zeit", 60)))




# ---------------------------------------------------------------- 3 Fenster einzeln lösen
def fenster_loesen(R, g, zeit):
    S, ports = R.fenster_knoten(g)
    ways = sorted({w for n in S for w in R.O["an"].get(n, ()) if w in set(R.ways)})
    G = SL.Graph(R.O, ways, [], innen_menge=S)
    SL.richtung(G)
    Lo, info = SL.layout(G, zeit=zeit)
    weich = set()
    if not Lo and info["status"] == "INFEASIBLE":
        # unlösbar (Killwangen mit Abzweig Heitersberg, 9.12.): «Endpunkt im Bereich eines anderen Gleises auf dessen Seite» weich,
        # jede Verletzung sehr teuer und als Befund gemeldet
        G.weich_p2 = []
        Lo, info = SL.layout(G, zeit=zeit, weich_p2=True); weich = {"p2"}
    info["weich"] = sorted(weich)
    info["befunde_topologie"] = G.befunde + [f"Kantenpaar {i}/{j} übereinander verletzt (Fenster sonst unlösbar)" for i, j in info.get("verletzt", [])]
    return G, Lo, info, ports


# ---------------------------------------------------------------- 4 Anordnung der Fenster (CP-SAT)
RICHT = [(1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1)]     # Plan-px (y nach unten), 45°-Schritte
GEW_R = dict(laenge=10, knick=3000, knick90=9000, geo=1500, rand=40)
M0 = 40                  # px gerade aus dem Fenster heraus und in das nächste hinein
FENSTER_ABSTAND = 60     # px frei zwischen zwei Fenstern
ORDNUNG_M = 800.0        # ab diesem Abstand (Nord–Süd bzw. Ost–West) ist die Reihenfolge hart (REGELN «Geografie leitet die Reihenfolge»)


def _rot(th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return lambda v: (v[0] * c + v[1] * s, -v[0] * s + v[1] * c)


def _int_richtung(v):
    a = math.degrees(math.atan2(-v[1], v[0]))
    return RICHT[int(round(a / 45.0)) % 8]


def _winkel(d1, d2):
    a1 = math.atan2(-d1[1], d1[0]); a2 = math.atan2(-d2[1], d2[0])
    d = abs(math.degrees(a1 - a2)) % 360
    return min(d, 360 - d)


class Fenster:
    def __init__(self, R, g, G, Lo, info, ports):
        self.g, self.G, self.Lo, self.info = g, G, Lo, info
        self.id = R.fenster[g]["id"]; self.bahnhof = R.fenster[g]["bahnhof"]; self.mitte_geo = R.fenster[g]["mitte"]
        ymax = max(list(Lo["y"].values()) + list(Lo["L"].values())); ymin = min(list(Lo["y"].values()) + list(Lo["L"].values()))
        self.px0 = SL._px(Lo, ymax)
        w = Lo["breite"] * SL.SX; h = (ymax - ymin) * SL.SY
        self.c = (SL.RAND + w / 2, SL.RAND + h / 2)
        ax = G.achse
        self.theta = 45 * round(math.degrees(math.atan2(ax[1], ax[0])) / 45)
        self.R = _rot(self.theta)
        ecken = [self.R((x - self.c[0], y - self.c[1])) for x in (SL.RAND - 20, SL.RAND + w + 20) for y in (SL.RAND - 20, SL.RAND + h + 20)]
        self.hw = max(abs(e[0]) for e in ecken); self.hh = max(abs(e[1]) for e in ecken)
        # Ports: offene Enden des Fensters, die auf eine Strecke gehen
        self.port = {}                    # kette -> dict(r=Vektor ab Mitte, d=Richtung nach aussen, knoten)
        for p in ports:
            n = p["knoten"]
            if n not in Lo["x"]: continue
            q = self.px0((Lo["x"][n], Lo["y"][n]))
            aussen = (-1, 0) if Lo["x"][n] * 2 < Lo["breite"] else (1, 0)
            self.port[p["kette"]] = dict(r=self.R((q[0] - self.c[0], q[1] - self.c[1])), d=_int_richtung(self.R(aussen)), knoten=n)

    def tf(self, X, Y):
        return lambda p: (X + self.R((p[0] - self.c[0], p[1] - self.c[1]))[0], Y + self.R((p[0] - self.c[0], p[1] - self.c[1]))[1])


def anordnen(R, F, zeit=60):
    from ortools.sat.python import cp_model
    M = cp_model.CpModel(); B = 60000
    X = {g: M.NewIntVar(-B, B, f"X{g}") for g in F}; Y = {g: M.NewIntVar(-B, B, f"Y{g}") for g in F}
    kosten, befunde = [], []
    # Bündel: Strecken zwischen denselben zwei Fenstern, die auf derselben Seite hinausgehen
    buendel = collections.defaultdict(list)
    for i in R.strecken:
        k = R.ketten[i]
        enden = [g for g in F if i in F[g].port]
        if len(enden) != 2:
            befunde.append(f"Strecke {i} ({k['laenge']:.0f} m) hat {len(enden)} Fenster-Ports – nicht gezeichnet"); continue
        a, b = sorted(enden, key=lambda g: F[g].id)
        buendel[(a, F[a].port[i]["d"], b, F[b].port[i]["d"])].append(i)
    BU = []
    for (a, da, b, db), ks in buendel.items():
        ra = [sum(F[a].port[i]["r"][j] for i in ks) / len(ks) for j in (0, 1)]
        rb = [sum(F[b].port[i]["r"][j] for i in ks) / len(ks) for j in (0, 1)]
        ende_b = (-db[0], -db[1])                           # Fahrtrichtung beim Einlaufen in b
        # Querversatz je Gleis an beiden Enden; Sprung am Ende b (45°-Schräge) braucht Länge
        na = (-da[1] / math.hypot(*da), da[0] / math.hypot(*da)); nb = (-ende_b[1] / math.hypot(*ende_b), ende_b[0] / math.hypot(*ende_b))
        sa = {i: (F[a].port[i]["r"][0] - ra[0]) * na[0] + (F[a].port[i]["r"][1] - ra[1]) * na[1] for i in ks}
        sb = {i: (F[b].port[i]["r"][0] - rb[0]) * nb[0] + (F[b].port[i]["r"][1] - rb[1]) * nb[1] for i in ks}
        sprung = max(abs(sa[i] - sb[i]) for i in ks)
        if len(ks) > 1 and sorted(ks, key=lambda i: sa[i]) != sorted(ks, key=lambda i: sb[i]):
            befunde.append(f"Bündel {F[a].id}–{F[b].id}: Gleisfolge an den Enden vertauscht (Kreuzung auf der Strecke)")
        geo = (F[b].mitte_geo[0] - F[a].mitte_geo[0], -(F[b].mitte_geo[1] - F[a].mitte_geo[1]))
        l1 = M.NewIntVar(M0, B, ""); l3 = M.NewIntVar(M0 + int(sprung) + 10, B, "")
        wahl, l2 = {}, {}
        for d in RICHT:
            if (d[0] * da[0] + d[1] * da[1]) < 0 or (d[0] * ende_b[0] + d[1] * ende_b[1]) < 0: continue      # keine Spitzkehre
            wahl[d] = M.NewBoolVar(""); l2[d] = M.NewIntVar(0, B, ""); M.Add(l2[d] == 0).OnlyEnforceIf(wahl[d].Not())
            for d1 in (da, ende_b):
                w_ = _winkel(d1, d)
                if w_ > 1: kosten.append((GEW_R["knick90"] if w_ > 46 else GEW_R["knick"]) * wahl[d])
            kosten.append(int(GEW_R["geo"] * _winkel(d, geo) / 45) * wahl[d])
            kosten.append((14 if d[0] and d[1] else 10) * l2[d])
        if not wahl:
            befunde.append(f"Bündel {F[a].id}–{F[b].id}: keine Richtung ohne Spitzkehre"); continue
        M.AddExactlyOne(wahl.values())
        # Knick direkt zwischen Ausfahrt a und Einfahrt b, wenn das Mittelstück 0 ist
        for j in (0, 1):
            M.Add(X[a] * (j == 0) + Y[a] * (j == 1) + round(ra[j]) + l1 * da[j] + sum(l2[d] * d[j] for d in l2) + l3 * ende_b[j]
                  == X[b] * (j == 0) + Y[b] * (j == 1) + round(rb[j]))
        kosten += [GEW_R["laenge"] * l1, GEW_R["laenge"] * l3]
        # Punkte ohne Weiche auf der Strecke (Neuenhof, Dättwil) brauchen Platz
        hal = [k_ for k_, bfv in R.U["bahnhoefe"].items() if k_ not in {F[g].bahnhof for g in F}
               and not any(math.dist(R.P[n], bfv["p"]) < 400 for g in F for n in R.fenster[g]["knoten"])      # liegt in einem Fenster
               and any(min(math.dist(R.P[n], bfv["p"]) for n in R.ketten[i]["nodes"]) < 120 for i in ks)]
        if hal: M.Add(l1 + l3 + sum(l2.values()) >= 260 * len(hal))
        BU.append(dict(a=a, b=b, da=da, db=db, ende_b=ende_b, ks=ks, ra=ra, rb=rb, sa=sa, sb=sb, l1=l1, l2=l2, l3=l3, wahl=wahl, halte=hal))
    # Fenster überlappen nicht
    ix, iy = [], []
    for g, f in F.items():
        hw, hh = int(f.hw) + FENSTER_ABSTAND // 2, int(f.hh) + FENSTER_ABSTAND // 2
        sx = M.NewIntVar(-B, B, ""); M.Add(sx == X[g] - hw); sy = M.NewIntVar(-B, B, ""); M.Add(sy == Y[g] - hh)
        ix.append(M.NewFixedSizeIntervalVar(sx, 2 * hw, "")); iy.append(M.NewFixedSizeIntervalVar(sy, 2 * hh, ""))
    M.AddNoOverlap2D(ix, iy)
    # Reihenfolge nach Geografie (hart, ab ORDNUNG_M): klar nördlich bleibt oben, klar östlich bleibt rechts
    gs = list(F)
    for i_, g in enumerate(gs):
        for h in gs[i_ + 1:]:
            p, q = F[g].mitte_geo, F[h].mitte_geo
            if abs(p[1] - q[1]) > ORDNUNG_M: M.Add(Y[g] < Y[h]) if p[1] > q[1] else M.Add(Y[h] < Y[g])
            if abs(p[0] - q[0]) > ORDNUNG_M: M.Add(X[g] < X[h]) if p[0] < q[0] else M.Add(X[h] < X[g])
    M.Add(X[gs[0]] == 0); M.Add(Y[gs[0]] == 0)
    M.Minimize(sum(kosten))
    S = cp_model.CpSolver(); S.parameters.max_time_in_seconds = zeit; S.parameters.num_workers = 8; S.parameters.random_seed = 1
    st = S.Solve(M)
    info = dict(status=S.StatusName(st), kosten=S.ObjectiveValue() if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None,
                schranke=S.BestObjectiveBound(), fenster=len(F), buendel=len(BU))
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None, info, befunde
    pos = {g: (S.Value(X[g]), S.Value(Y[g])) for g in F}
    for bu in BU:
        bu["L1"], bu["L3"] = S.Value(bu["l1"]), S.Value(bu["l3"])
        bu["d2"] = next(d for d, v in bu["wahl"].items() if S.Value(v)); bu["L2"] = S.Value(bu["l2"][bu["d2"]])
    return dict(pos=pos, buendel=BU), info, befunde


# ---------------------------------------------------------------- 5 Zeichnen der Region
def _versatz(pts, s):
    """Polylinie um s px nach links (Normale (-dy, dx) in Plan-px) versetzt, Ecken als Gehrung."""
    def n(a, b):
        d = (b[0] - a[0], b[1] - a[1]); L = math.hypot(*d) or 1; return (-d[1] / L, d[0] / L)
    segs = [(a, b) for a, b in zip(pts, pts[1:]) if math.dist(a, b) > 1e-6]
    out = []
    for k, (a, b) in enumerate(segs):
        na = n(a, b)
        if k == 0: out.append((a[0] + s * na[0], a[1] + s * na[1]))
        if k + 1 < len(segs):
            nb = n(*segs[k + 1]); m = (na[0] + nb[0], na[1] + nb[1]); c = na[0] * m[0] + na[1] * m[1]
            out.append((b[0] + s * m[0] / c, b[1] + s * m[1] / c))
        else: out.append((b[0] + s * na[0], b[1] + s * na[1]))
    return out


def zeichnen_region(R, F, A, titel):
    teile = collections.defaultdict(list); pfeile, punkte, ids, luecken, fluegel, texte = [], [], [], [], [], []
    netz = {}
    ports_alle = {p["knoten"] for f in F.values() for p in f.port.values()}
    for g, f in F.items():
        X, Y = A["pos"][g]
        d = SL.zeichnen(f.G, f.Lo, f.id, tf=f.tf(X, Y), teile_nur=True, ohne_pfeil=ports_alle)
        for k_, v in d["pfade"].items(): teile[k_] += v
        pfeile += d["pfeile"]; punkte += d["punkte"]; ids += d["ids"]; luecken += d["luecken"]; fluegel += d["fluegel"]
        netz.update(f.G.netz["knoten"])
        name = R.U["bahnhoefe"][f.bahnhof]["name"]
        pts = [p for q in d["gez"].values() for p in q]
        texte.append(((min(p[0] for p in pts) + max(p[0] for p in pts)) / 2, min(p[1] for p in pts) - 16, name, 22) if pts else (X, Y, name, 22))
    for bu in A["buendel"]:
        a, b = bu["a"], bu["b"]
        Xa, Ya = A["pos"][a]; Xb, Yb = A["pos"][b]
        q0 = (Xa + round(bu["ra"][0]), Ya + round(bu["ra"][1]))
        q1 = (q0[0] + bu["L1"] * bu["da"][0], q0[1] + bu["L1"] * bu["da"][1])
        q2 = (q1[0] + bu["L2"] * bu["d2"][0], q1[1] + bu["L2"] * bu["d2"][1])
        q3 = (q2[0] + bu["L3"] * bu["ende_b"][0], q2[1] + bu["L3"] * bu["ende_b"][1])
        mitte = [p for p in (q0, q1, q2, q3)]
        eb = bu["ende_b"]; Le = math.hypot(*eb); eb = (eb[0] / Le, eb[1] / Le); nb = (-eb[1], eb[0])
        for i in bu["ks"]:
            k = R.ketten[i]
            pa = F[a].tf(Xa, Ya)(F[a].px0((F[a].Lo["x"][F[a].port[i]["knoten"]], F[a].Lo["y"][F[a].port[i]["knoten"]])))
            pb = F[b].tf(Xb, Yb)(F[b].px0((F[b].Lo["x"][F[b].port[i]["knoten"]], F[b].Lo["y"][F[b].port[i]["knoten"]])))
            sa, sb = bu["sa"][i], bu["sb"][i]
            q = _versatz(mitte, sa)
            if abs(sa - sb) > 0.5:          # Querversatz am Ende b: 45°-Schräge vor dem Einlaufen
                ds = abs(sa - sb); last = q[-1]
                q = q[:-1] + [(last[0] - eb[0] * (ds + 12), last[1] - eb[1] * (ds + 12)), (q3[0] + nb[0] * sb - eb[0] * 12, q3[1] + nb[1] * sb - eb[1] * 12)]
            q = [pa] + q[1:-1] + [pb] if len(q) > 2 else [pa, pb]
            farbe, br = (SL.GRUEN, 3.6) if k["haupt"] else (SL.SCHWARZ, 1.6)
            teile[(farbe, br)].append(SL._rund(q, r=10))
            # ID-Schicht: Ways der Strecke nach Länge auf die gezeichnete Linie
            ns = k["nodes"] if F[a].port[i]["knoten"] in k["nodes"][: len(k["nodes"]) // 2 + 1] else k["nodes"][::-1]
            gm = [0.0]
            for u, v in zip(ns, ns[1:]): gm.append(gm[-1] + math.dist(R.P[u], R.P[v]))
            T = gm[-1] or 1; cur, start, tl = None, 0.0, []
            for j in range(len(ns) - 1):
                w = next((w for (x_, w) in R.adj[ns[j]] if x_ == ns[j + 1]), None)
                if w != cur:
                    if cur is not None: tl.append((cur, start / T, gm[j] / T))
                    cur, start = w, gm[j]
            if cur is not None: tl.append((cur, start / T, 1.0))
            for w, t0, t1 in tl:
                seg = SL._teilstueck(q, t0, t1)
                if len(seg) >= 2: ids.append(f'<polyline points="{",".join(f"{x:.0f},{y:.0f}" for x, y in seg)}" data-w="{w}"/>')
        # Halte ohne Weiche: Strich quer über das Bündel und Name
        for h in bu["halte"]:
            bfv = R.U["bahnhoefe"][h]; i = bu["ks"][0]; k = R.ketten[i]
            ns = k["nodes"] if F[a].port[i]["knoten"] in k["nodes"][: len(k["nodes"]) // 2 + 1] else k["nodes"][::-1]
            gm = [0.0]
            for u, v in zip(ns, ns[1:]): gm.append(gm[-1] + math.dist(R.P[u], R.P[v]))
            j = min(range(len(ns)), key=lambda j: math.dist(R.P[ns[j]], bfv["p"]))
            from shapely.geometry import LineString
            Ls = LineString(mitte); p = Ls.interpolate(gm[j] / (gm[-1] or 1), normalized=True)
            texte.append((p.x + 30, p.y - 18, bfv["name"], 18))
            punkte.append(f'<circle cx="{p.x:.1f}" cy="{p.y:.1f}" r="7" fill="#fff" stroke="{SL.SCHWARZ}" stroke-width="2"/>')
    # Rahmen
    import re
    xs, ys = [], []
    for v in list(teile.values()):
        for dstr in v:
            nums = [float(t) for t in re.findall(r"-?\d+\.?\d*", dstr)]
            xs += nums[0::2]; ys += nums[1::2]
    for x, y, t, fs in texte: xs += [x - len(t) * fs * 0.3, x + len(t) * fs * 0.3]; ys += [y - fs, y]
    x0, y0, x1, y1 = min(xs) - 80, min(ys) - 80, max(xs) + 80, max(ys) + 80
    W, H = x1 - x0, y1 - y0 + 60
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} {W:.0f} {H:.0f}" font-family="Fira Sans, Source Sans 3, Helvetica, Arial, sans-serif">',
           f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{W:.0f}" height="{H:.0f}" fill="#fff"/>', '<g fill="none" stroke-linecap="round" stroke-linejoin="round">']
    for (c, w), ds in sorted(teile.items(), key=lambda kv: kv[0][1]):
        if c != SL.GRUEN: out.append(f'<path d="{" ".join(ds)}" stroke="{c}" stroke-width="{w}"/>')
    out += luecken
    for (c, w), ds in teile.items():
        if c == SL.GRUEN: out.append(f'<path d="{" ".join(ds)}" stroke="{c}" stroke-width="{w}"/>')
    out += fluegel + ["</g>"] + pfeile + punkte
    for x, y, t, fs in texte:
        out.append(f'<text x="{x:.0f}" y="{y:.0f}" font-size="{fs}" font-weight="600" text-anchor="middle" fill="#333">{t}</text>')
    out.append(f'<text x="{x0 + W / 2:.0f}" y="{y1 + 30:.0f}" font-size="34" font-weight="700" text-anchor="middle" fill="{SL.GRUEN}">{titel} – Pilot SAT</text>')
    out.append('<g class="osm-ids" fill="none" stroke="#000" stroke-opacity="0" stroke-width="6" pointer-events="stroke">' + "".join(ids) + "</g>")
    out.append("</svg>")
    return "\n".join(out), dict(knoten=netz)


def lauf(region, osm, umfang, out, zeit=60.0):
    t0 = time.time()
    O = SL.osm_laden(osm); U = json.load(open(umfang))
    R = Region(O, U).zerlegen()
    F, fen_info = {}, {}
    for g, f_ in sorted(R.fenster.items(), key=lambda kv: kv[1]["id"]):
        nk = sum(1 for n in f_["knoten"] if R.typ[n] in ("weiche", "kreuzung"))
        G, Lo, info, ports = fenster_loesen(R, g, zeit * min(4.0, max(1.0, nk / 12)))     # grosse Knoten länger
        fen_info[f_["id"]] = dict({k: v for k, v in info.items() if k not in ("konflikt",)}, ports=len(ports),
                                  typen=dict(collections.Counter(G.typ.values())))
        print(f'Fenster {f_["id"]}: {info["status"]} {info["zeit_s"]} s, {info["knoten"]} Knoten, weich {len(info.get("weich", []))}, verletzt {info.get("verletzt")}', flush=True)
        if Lo: F[g] = Fenster(R, g, G, Lo, info, ports)
    A, ainfo, befunde = anordnen(R, F, zeit=zeit)
    print("Anordnung", ainfo, befunde, flush=True)
    erg = dict(region=region, fenster=fen_info, anordnung=ainfo, befunde=befunde, laufzeit_s=round(time.time() - t0),
               umfang=dict(ways=len(U["ways"]), pruefung=U["pruefung"]))
    if A:
        svg, netz = zeichnen_region(R, F, A, R.U.get("titel", region) if "titel" in R.U else "Baden–Limmattal")
        open(os.path.join(out, f"{region}.svg"), "w").write(svg)
        json.dump(netz, open(os.path.join(out, f"{region}_netz.json"), "w"))
        erg["fenster_lage"] = {F[g].id: dict(pos=A["pos"][g], drehung=F[g].theta) for g in F}
        erg["buendel"] = [dict(von=F[b["a"]].id, nach=F[b["b"]].id, gleise=len(b["ks"]), knick=[b["da"] != b["d2"], b["d2"] != b["ende_b"]], halte=b["halte"]) for b in A["buendel"]]
    json.dump(erg, open(os.path.join(out, f"{region}_layout.json"), "w"), ensure_ascii=False, indent=1)
    return erg


if __name__ == "__main__":
    main()

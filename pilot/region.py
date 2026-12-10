"""Pilot P0T2 (Daniel 8.12.2026, schritte.json P0T2) – Regionalplan mit dem SAT-Kern: zerlegen, Fenster einzeln lösen, zusammensetzen.

Eingabe: <region>_umfang.json aus pilot/region_umfang.py (Ways und Knoten der Region, Bahnhöfe nach SBB-Kürzel).
Stufen:
  1 Gleisgraph der Region (nur Knoten im Umfang); Topologie-Knoten = Weiche, Kreuzung, Prellbock, Planrand.
  2 Zerlegung: Weichen/Kreuzungen, die längs Gleis ≤ CLUSTER_M auseinander liegen, bilden ein Bahnhofsfenster (Killwangen West +
    Killwangen-Spreitenbach werden so ein Fenster); Prellbock-Gleise und Gleise zum Planrand gehören zum Fenster ihrer Weiche.
    Alles zwischen zwei Fenstern ist Strecke; parallele Streckengleise zwischen denselben Fenstern bilden ein Bündel.
    Bahnhöfe ohne Weiche (Neuenhof, Dättwil) sind Punkte auf der Strecke.
  2b Korridore (P1 Teil B, REGELN 4.15/1.27): je Linie die Folge der Fenster, geteilt nur an starken Knicken (> 75° oder Abweichung
    von der Sehne > 0,35); Rang nach Gleiszahl und Länge; jedes Fenster gehört zum ranghöchsten Korridor, in dem es liegt. Ein Korridor
    mit ≥ 2 eigenen Fenstern ist eine Achse; Richtung = Sehne, gerundet auf 15°.
  3 Fenster: je Fenster pilot/sat_layout.py (Graph mit innen_menge, richtung, layout) – Ports = offene Enden zu den Strecken. Grosse
    Fenster zuerst; jedes weitere übernimmt die Gleisfolge an den Ports seiner schon gelösten Nachbarn als harte Vorgabe (REGELN 4.1/4.5,
    unlösbar → ohne, als Befund).
  4 Anordnung (CP-SAT): jedes Fenster liegt in der Richtung seiner Achse (ohne Achse: eigene Richtung auf 15°), statt in 45°-Schritten.
    Jede Strecke läuft vom Port gerade hinaus, dann in freier Richtung (≤ 75° gegen beide Ports, REGELN 4.12) und gerade in den nächsten
    Port; zwischen zwei Fenstern derselben Achse gerade ohne Querversatz (4.5). Eine Linie, die am Port > 30° von der Bahnhofsachse
    weggeht, geht seitlich ab (2.15). Länge Port zu Port ≈ c0 + c1 · km^p (gestaucht, gleichmässig, 4.9/5.5). Hart: Reihenfolge nach
    Geografie ab 1,5 km (4.3), Fenster überlappen nicht (getrennt längs einer Achsrichtung), ein Fenster neben einer Achse liegt ganz
    auf seiner Seite (Nachbarn: Seite aus der Gleisfolge am Port, ausser die Strecke kreuzt die Achse in OSM).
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
        # Strecken, die sich in OSM kreuzen (Über-/Unterführung zwischen zwei Fenstern, z. B. Nationalbahn bei Baden Oberstadt)
        from shapely.geometry import LineString
        ls = {i: LineString([self.P[n] for n in k["nodes"]]) for i, k in enumerate(self.ketten) if len(k["nodes"]) > 1}
        st = [i for i, k in enumerate(self.ketten) if self.fen_von.get(k["a"]) != self.fen_von.get(k["b"]) or self.fen_von.get(k["a"]) is None]
        self.osm_kreuzt = {(i, j) for i in st for j in st if i != j and i in ls and j in ls and ls[i].crosses(ls[j])}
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
    lauf(region, arg("--osm"), arg("--umfang"), out, float(arg("--zeit", 60)), cache=arg("--cache"))




# ---------------------------------------------------------------- 2b Korridore (P1 Teil B, REGELN 4.15/1.27/4.4)
ACHS_SCHRITT = 15        # Richtung je Korridor = Sehne, gerundet (REGELN 4.15 `achs_schritt`)
ACHS_KNICK = 75          # Korridor wird geteilt, wo die Geografie stärker knickt (REGELN 4.15 `achs_knick`) …
ACHS_ABW = 0.35          # … oder ein Fenster weiter als 0,35 × Sehne von der Sehne liegt (REGELN 4.15 `achs_abw`)


def _linie(R, k):
    c = collections.Counter(R.O["WT"][w].get("ref") for w in k["ways"] if R.O["WT"][w].get("ref"))
    return c.most_common(1)[0][0] if c else None


def _grad(v):
    return math.degrees(math.atan2(v[1], v[0]))


def _ost(th):
    """Richtung auf (-90, 90] (West links, wie die Fensterachse in sat_layout.richtung)"""
    th = (th + 180) % 360 - 180
    return th - 180 if th > 90 else (th + 180 if th <= -90 else th)


def _teilen(R, pfad):
    """Fensterfolge einer Linie in Abschnitte teilen, wo die Geografie stark knickt (REGELN 4.15)."""
    M_ = lambda g: R.fenster[g]["mitte"]
    out, cur = [], [pfad[0], pfad[1]]
    for w in pfad[2:]:
        a, b = M_(cur[-2]), M_(cur[-1]); c = M_(w)
        knick = abs((_grad((c[0] - b[0], c[1] - b[1])) - _grad((b[0] - a[0], b[1] - a[1])) + 180) % 360 - 180)
        s0, s1 = M_(cur[0]), c; L = math.dist(s0, s1) or 1
        d = ((s1[0] - s0[0]) / L, (s1[1] - s0[1]) / L)
        abw = max(abs((M_(g)[0] - s0[0]) * d[1] - (M_(g)[1] - s0[1]) * d[0]) for g in cur[1:]) / L
        if knick > ACHS_KNICK or abw > ACHS_ABW: out.append(cur); cur = [cur[-1], w]
        else: cur.append(w)
    out.append(cur)
    return out


def korridore(R):
    """Achsen zuerst (REGELN 4.15): je Linie die Folge der Fenster, geteilt an starken Knicken; Rang nach Gleiszahl und Länge.
    Jedes Fenster gehört zum ranghöchsten Korridor, in dem es liegt; ein Korridor mit ≥ 2 eigenen Fenstern ist eine Achse:
    seine Fenster liegen in seiner Richtung (gerundet auf 15°), die Strecken zwischen ihnen laufen gerade (REGELN 4.4/4.5)."""
    paar = collections.defaultdict(collections.Counter)
    for i in R.strecken:
        k = R.ketten[i]; fa, fb = R.fen_von.get(k["a"]), R.fen_von.get(k["b"])
        if fa is None or fb is None or fa == fb: continue
        paar[_linie(R, k) or f"?{i}"][tuple(sorted((fa, fb), key=str))] += 1
    stuecke = []
    for lin, cnt in sorted(paar.items()):
        adj = collections.defaultdict(set)
        for a, b in cnt: adj[a].add(b); adj[b].add(a)
        gesehen = set()
        for s in sorted([g for g in adj if len(adj[g]) != 2] or [min(adj, key=str)], key=str):
            for m in sorted(adj[s], key=str):
                if frozenset((s, m)) in gesehen: continue
                pfad = [s, m]; gesehen.add(frozenset((s, m)))
                while len(adj[pfad[-1]]) == 2:
                    nx = [x for x in adj[pfad[-1]] if frozenset((pfad[-1], x)) not in gesehen]
                    if not nx: break
                    gesehen.add(frozenset((pfad[-1], nx[0]))); pfad.append(nx[0])
                for p in _teilen(R, pfad):
                    gl = max(cnt[tuple(sorted((a, b), key=str))] for a, b in zip(p, p[1:]))
                    s0, s1 = R.fenster[p[0]]["mitte"], R.fenster[p[-1]]["mitte"]
                    stuecke.append(dict(linie=lin, glieder=p, gleise=gl, laenge=math.dist(s0, s1),
                                        theta=_ost(ACHS_SCHRITT * round(_grad((s1[0] - s0[0], s1[1] - s0[1])) / ACHS_SCHRITT))))
    stuecke.sort(key=lambda k: (-k["gleise"], -k["laenge"], k["linie"]))
    zu = {}
    for j, k in enumerate(stuecke):
        for g in k["glieder"]: zu.setdefault(g, j)
    for j, k in enumerate(stuecke):
        k["eigen"] = [g for g in k["glieder"] if zu[g] == j]; k["achse"] = len(k["eigen"]) >= 2
    theta = {g: stuecke[j]["theta"] for g, j in zu.items() if stuecke[j]["achse"]}
    return dict(stuecke=stuecke, theta=theta, zu={g: j for g, j in zu.items() if stuecke[j]["achse"]})


# ---------------------------------------------------------------- 3 Fenster lösen, Gleisfolge vom Nachbarn (REGELN 4.1/4.5)
def fenster_graph(R, g):
    S, ports = R.fenster_knoten(g)
    ways = sorted({w for n in S for w in R.O["an"].get(n, ()) if w in set(R.ways)})
    G = SL.Graph(R.O, ways, [], innen_menge=S)
    SL.richtung(G)
    for p in ports:                     # Seite des Ports im Fenster (vor dem Lösen bekannt: Kantenrichtung links → rechts)
        n = p["knoten"]
        p["links"] = bool(G.inz.get(n)) and G.K[G.inz[n][0]]["a"] == n if G.typ.get(n) == "offen" else None
    return G, ports


def folge_vorgabe(R, g, ports, geloest):
    """Paare (n1, n2) mit y[n1] < y[n2] im neuen Fenster g, damit die Gleise jedes Bündels zu einem schon gelösten Nachbarn
    in derselben Folge ankommen, in der sie dort abgehen (keine Kreuzung auf der Strecke, REGELN 4.1)."""
    meine = {p["kette"]: p for p in ports if p.get("links") is not None}
    gruppen = collections.defaultdict(list)
    for h, (Gh, Loh, ports_h) in geloest.items():
        for p in ports_h:
            i = p["kette"]
            if i not in meine or p["knoten"] not in Loh["x"]: continue
            links_h = Loh["x"][p["knoten"]] == 0
            sa = Loh["y"][p["knoten"]] if links_h else -Loh["y"][p["knoten"]]
            gruppen[(h, links_h, meine[i]["links"])].append((sa, i))
    paare = []
    for (h, _, links_g), l in gruppen.items():
        l.sort()
        for (_, i), (_, j) in zip(l, l[1:]):
            ni, nj = meine[i]["knoten"], meine[j]["knoten"]
            paare.append((nj, ni) if links_g else (ni, nj))
    return paare


def fenster_loesen(R, g, zeit, G=None, ports=None):
    if G is None: G, ports = fenster_graph(R, g)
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


# ---------------------------------------------------------------- 4 Anordnung der Fenster (CP-SAT) auf den Korridoren
GEW_R = dict(laenge=4,        # je px Abweichung von der gestauchten Soll-Länge (REGELN 4.9/5.5)
             knick=3000,      # Strecke knickt am Port (Abgangswinkel frei, REGELN 4.12) …
             quer=2,          # … je px Querversatz gegen die Port-Richtung
             geo=1,           # je px Querversatz gegen die Luftlinie
             ordnung=50000,   # Reihenfolge/Seite, nur wenn hart unlösbar (Befund)
             rand=40)
M0 = 40                  # px gerade aus dem Fenster heraus und in das nächste hinein
FENSTER_ABSTAND = 60     # px frei zwischen zwei Fenstern
ORDNUNG_M = 1500.0       # ab diesem Abstand (Nord–Süd bzw. Ost–West) ist die Reihenfolge hart (REGELN 4.3: 1,5 km)
SEITE_M = 300.0          # Fenster weiter als das neben einer Achse bleibt auf seiner Seite (REGELN 0.2 «nur die Seite muss stimmen»)
KEGEL = 75               # Strecke verlässt den Port höchstens so schräg (REGELN 4.12: Abgang 20–75°)
QUER_ABGANG = 30         # Linie, die am Port > 30° von der Fensterachse weggeht, geht seitlich ab (REGELN 2.15)
STAUCH = dict(c0=60, c1=90, p=0.75)   # Soll-Länge Port zu Port [px] = c0 + c1 · km^p (REGELN 4.9, wie lage_auto mit Pilot-Massstab)
HALT_PX = 120            # Platz je Halt ohne Weiche auf der Strecke
SK = 1000                # Skalierung für Gleitkomma-Koeffizienten im Modell


def _rot(th):
    c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
    return lambda v: (v[0] * c + v[1] * s, -v[0] * s + v[1] * c)


def _einheit(v):
    L = math.hypot(*v) or 1.0
    return (v[0] / L, v[1] / L)


def _drehe(v, grad):
    c, s = math.cos(math.radians(grad)), math.sin(math.radians(grad))
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


class Fenster:
    def __init__(self, R, g, G, Lo, info, ports, theta=None, korr=None):
        self.g, self.G, self.Lo, self.info = g, G, Lo, info
        self.id = R.fenster[g]["id"]; self.bahnhof = R.fenster[g]["bahnhof"]; self.mitte_geo = R.fenster[g]["mitte"]
        ymax = max(list(Lo["y"].values()) + list(Lo["L"].values())); ymin = min(list(Lo["y"].values()) + list(Lo["L"].values()))
        self.px0 = SL._px(Lo, ymax)
        w = Lo["breite"] * SL.SX; h = (ymax - ymin) * SL.SY
        self.c = (SL.RAND + w / 2, SL.RAND + h / 2)
        ax = G.achse; th_geo = math.degrees(math.atan2(ax[1], ax[0]))
        if theta is None: theta = ACHS_SCHRITT * round(th_geo / ACHS_SCHRITT)          # kein Korridor: eigene Achse, auf 15°
        elif abs((theta - th_geo + 180) % 360 - 180) > 90: theta += 180                # Korridor gegen die Fensterachse: umdrehen
        self.theta, self.kipp = theta, (theta - th_geo + 180) % 360 - 180
        self.R = _rot(self.theta); Rinv = _rot(-self.theta)
        ecken = [self.R((x - self.c[0], y - self.c[1])) for x in (SL.RAND - 20, SL.RAND + w + 20) for y in (SL.RAND - 20, SL.RAND + h + 20)]
        self.hw = max(abs(e[0]) for e in ecken); self.hh = max(abs(e[1]) for e in ecken); self.ecken = ecken
        # Ports: offene Enden des Fensters, die auf eine Strecke gehen; Richtung nach aussen (Plan-px, Einheitsvektor)
        self.port = {}
        for p in ports:
            n = p["knoten"]
            if n not in Lo["x"]: continue
            q = self.px0((Lo["x"][n], Lo["y"][n]))
            sx = -1 if Lo["x"][n] * 2 < Lo["breite"] else 1
            aussen, seitlich = (sx, 0), False
            # REGELN 2.15: geht die Linie geografisch > 30° von der Bahnhofsachse weg (im eigenen Geo-Rahmen des Fensters, nicht
            # im Korridor), verlässt sie den Port seitlich (Schräge zur Geoseite) – nie zwischen zwei Fenstern derselben Achse
            k = R.ketten[p["kette"]]
            nachbar = next((x for x in (R.fen_von.get(k["a"]), R.fen_von.get(k["b"])) if x is not None and x != g), None)
            gleiche_achse = korr is not None and nachbar is not None and korr.get(g) is not None and korr.get(g) == korr.get(nachbar)
            if n in k["nodes"] and not gleiche_achse:
                j0 = k["nodes"].index(n); weiter = k["nodes"][j0:] if j0 < len(k["nodes"]) / 2 else k["nodes"][: j0 + 1][::-1]
                s_, ziel = 0.0, weiter[-1]
                for u, v in zip(weiter, weiter[1:]):
                    s_ += math.dist(R.P[u], R.P[v]); ziel = v
                    if s_ >= 300: break
                gv = (R.P[ziel][0] - R.P[n][0], R.P[ziel][1] - R.P[n][1])            # Geo (Ost, Nord)
                laengs = gv[0] * G.achse[0] + gv[1] * G.achse[1]; quer = gv[0] * G.oben[0] + gv[1] * G.oben[1]
                if math.hypot(laengs, quer) > 1 and abs(math.degrees(math.atan2(quer, laengs * sx))) > QUER_ABGANG:
                    aussen, seitlich = (sx, -1 if quer > 0 else 1), True
            self.port[p["kette"]] = dict(r=self.R((q[0] - self.c[0], q[1] - self.c[1])), d=_einheit(self.R(aussen)),
                                         knoten=n, seite="L" if sx < 0 else "R", seitlich=seitlich)

    def tf(self, X, Y):
        return lambda p: (X + self.R((p[0] - self.c[0], p[1] - self.c[1]))[0], Y + self.R((p[0] - self.c[0], p[1] - self.c[1]))[1])


def anordnen(R, F, KO, zeit=60, stufe=0):
    """Fenster auf ihre Korridore legen. Jede Strecke (Bündel) läuft vom Port a gerade hinaus (l1), dann in einer freien Richtung
    (m, höchstens KEGEL° gegen beide Ports) und gerade in den Port b hinein (l3). Zwischen zwei Fenstern derselben Achse ist m in
    Achsrichtung (gerade Strecke ohne Querversatz, REGELN 4.5). Länge Port zu Port ≈ gestauchte Soll-Länge (4.9/5.5)."""
    from ortools.sat.python import cp_model
    M = cp_model.CpModel(); B = 60000
    X = {g: M.NewIntVar(-B, B, f"X{g}") for g in F}; Y = {g: M.NewIntVar(-B, B, f"Y{g}") for g in F}
    kosten, befunde, weich = [], [], []
    def lin(terme, konst=0.0):
        """Σ c·v + konst mit Gleitkomma-c, skaliert mit SK"""
        return sum(int(round(SK * c)) * v for c, v in terme if abs(c) > 1e-9) + int(round(SK * konst))
    def hart(bed, was, form=False):
        """stufe 0: alles hart; 1: Reihenfolge/Seite als Kosten; 2: auch Form (Kegel, gerade Achse) – jede Verletzung ein Befund"""
        if stufe == 0 or (form and stufe < 2): M.Add(bed)
        else:
            b = M.NewBoolVar(""); M.Add(bed).OnlyEnforceIf(b); kosten.append(GEW_R["ordnung"] * b.Not()); weich.append((was, b))
    # Lauf am Port: Gleise einer Fensterseite nach Höhe; ein Bündel sind nur nebeneinanderliegende Gleise zum selben Nachbarn
    # (liegt ein Gleis zu einem anderen Ziel dazwischen, laufen die zwei Teile getrennt – sonst spreizt das Bündel über fremde Gleise)
    lauf_id = {}
    for g, f in F.items():
        for seite in ("L", "R"):
            ps = sorted((f.Lo["y"][p["knoten"]], i) for i, p in f.port.items() if p["seite"] == seite)
            nbs = []
            for _, i in ps:
                k = R.ketten[i]; nbs.append(next((x for x in (R.fen_von.get(k["a"]), R.fen_von.get(k["b"])) if x != g), None))
            # REGELN 4.16 / Achse zuerst: alle Gleise zum Nachbarn auf derselben Achse sind ein Bündel, auch wenn am Port Gleise anderer
            # Linien dazwischen liegen (Killwangen: 698 und 704 zwischen den 710-Gleisen) – die Doppelspur läuft durch (Daniel 10.12.);
            # für die übrigen Nachbarn teilt jedes fremde Gleis den Lauf
            achs_nb = {x for x in nbs if x is not None and KO["zu"].get(g) is not None and KO["zu"].get(g) == KO["zu"].get(x)}
            nr, vorher = 0, None
            for j, (_, i) in enumerate(ps):
                if nbs[j] in achs_nb: lauf_id[(g, i)] = 500; vorher = "achse"; continue
                if vorher is not None and nbs[j] != vorher: nr += 1
                lauf_id[(g, i)] = nr; vorher = nbs[j]
    buendel = collections.defaultdict(list)
    for i in R.strecken:
        enden = [g for g in F if i in F[g].port]
        if len(enden) != 2:
            befunde.append(f"Strecke {i} ({R.ketten[i]['laenge']:.0f} m) hat {len(enden)} Fenster-Ports – nicht gezeichnet"); continue
        a, b = sorted(enden, key=lambda g: F[g].id)
        buendel[(a, F[a].port[i]["seite"], lauf_id[(a, i)], b, F[b].port[i]["seite"], lauf_id[(b, i)])].append(i)
    BU, achse_paar, halt_vergeben = [], set(), set()
    bahnhof_fenster = {F[g].bahnhof for g in F}
    for (a, _, _, b, _, _), ks in sorted(buendel.items(), key=lambda kv: (F[kv[0][0]].id, F[kv[0][3]].id, -len(kv[1]), kv[0][1:3], kv[0][4:])):
        ra = [sum(F[a].port[i]["r"][j] for i in ks) / len(ks) for j in (0, 1)]
        rb = [sum(F[b].port[i]["r"][j] for i in ks) / len(ks) for j in (0, 1)]
        da = _einheit([sum(F[a].port[i]["d"][j] for i in ks) for j in (0, 1)])
        db = _einheit([sum(F[b].port[i]["d"][j] for i in ks) for j in (0, 1)])
        eb = (-db[0], -db[1])                                  # Fahrtrichtung beim Einlaufen in b
        na = (-da[1], da[0]); nb = (-eb[1], eb[0])
        sa = {i: (F[a].port[i]["r"][0] - ra[0]) * na[0] + (F[a].port[i]["r"][1] - ra[1]) * na[1] for i in ks}
        sb = {i: (F[b].port[i]["r"][0] - rb[0]) * nb[0] + (F[b].port[i]["r"][1] - rb[1]) * nb[1] for i in ks}
        sprung = max(abs(sa[i] - sb[i]) for i in ks)
        spreiz = lambda s: max(s.values()) - min(s.values())
        # Querversatz gleich am Ende a, wenn dort ein Gleis das Bündel in OSM überquert und es spreizt (Killwangen: 698 zwischen den
        # 710-Gleisen) – die Doppelspur läuft dann im Normalabstand bis Wettingen (REGELN 4.16); sonst wie bisher am Ende b
        ya = [F[a].Lo["y"][F[a].port[i]["knoten"]] for i in ks]; seite_a = F[a].port[ks[0]]["seite"]
        fremd_a = any(min(ya) < F[a].Lo["y"][p_["knoten"]] < max(ya) for j, p_ in F[a].port.items() if j not in ks and p_["seite"] == seite_a)
        jog_a = fremd_a and spreiz(sa) > spreiz(sb) + 12
        if len(ks) > 1 and sorted(ks, key=lambda i: sa[i]) != sorted(ks, key=lambda i: sb[i]):
            befunde.append(f"Bündel {F[a].id}–{F[b].id}: Gleisfolge an den Enden vertauscht (Kreuzung auf der Strecke)")
        l1 = M.NewIntVar(M0 + (int(sprung) + 10 if jog_a else 0), B, ""); l3 = M.NewIntVar(M0 + (0 if jog_a else int(sprung) + 10), B, "")
        # m = Pb − l3·eb − Pa − l1·da  (Mittelstück), als lineare Ausdrücke je Komponente
        def m_dot(u):
            return lin([(u[0], X[b]), (u[1], Y[b]), (-u[0], X[a]), (-u[1], Y[a]),
                        (-(u[0] * eb[0] + u[1] * eb[1]), l3), (-(u[0] * da[0] + u[1] * da[1]), l1)],
                       u[0] * (rb[0] - ra[0]) + u[1] * (rb[1] - ra[1]))
        # Kegel: Mittelstück höchstens KEGEL° gegen die Ausfahrt aus a und gegen die Einfahrt in b
        for d_ in (da, eb):
            for s_ in (1, -1): hart(m_dot(_drehe(d_, s_ * (90 - KEGEL))) >= 0, f"Abgang > {KEGEL}° {F[a].id}–{F[b].id}", form=True)
        # Ausfahrt und Einfahrt stärker als KEGEL° gegeneinander: das Mittelstück muss es geben (zwei Ecken ≤ KEGEL° statt einer)
        um0 = _einheit((da[0] + eb[0], da[1] + eb[1]))
        if math.degrees(math.acos(max(-1.0, min(1.0, da[0] * eb[0] + da[1] * eb[1])))) > KEGEL:
            hart(m_dot(um0) >= SK * 30, f"Wende ohne Mittelstück {F[a].id}–{F[b].id}", form=True)
        achse = KO["zu"].get(a) is not None and KO["zu"].get(a) == KO["zu"].get(b) and \
            not any(F[a].port[i]["seitlich"] or F[b].port[i]["seitlich"] for i in ks)
        knick = []
        for d_ in (da, eb):
            n_ = (-d_[1], d_[0]); e_ = m_dot(n_)
            q_px = M.NewIntVar(0, B, ""); M.Add(SK * q_px >= e_); M.Add(SK * q_px >= -e_)
            gerade = M.NewBoolVar(""); M.Add(e_ <= 2 * SK).OnlyEnforceIf(gerade); M.Add(e_ >= -2 * SK).OnlyEnforceIf(gerade)
            kosten += [GEW_R["quer"] * q_px, GEW_R["knick"] * gerade.Not()]; knick.append(gerade)
        if achse and (a, b) in achse_paar: achse = False     # zweites Bündel desselben Paars (Abzweig dazwischen): nur Kosten
        if achse:      # gerade Strecke auf der Achse (REGELN 4.5): kein Knick an beiden Ports
            achse_paar.add((a, b))
            for gl in knick: hart(gl == 1, f"Achse nicht gerade {F[a].id}–{F[b].id}", form=True)
        # Luftlinie: Querversatz des Mittelstücks gegen die Geografie (schwach)
        geo = _einheit((F[b].mitte_geo[0] - F[a].mitte_geo[0], -(F[b].mitte_geo[1] - F[a].mitte_geo[1])))
        e_ = m_dot((-geo[1], geo[0])); gq = M.NewIntVar(0, B, ""); M.Add(SK * gq >= e_); M.Add(SK * gq >= -e_)
        kosten.append(GEW_R["geo"] * gq)
        # Länge Port zu Port ≈ c0 + c1 · km^p (gestaucht, gleichmässig, REGELN 4.9/5.5)
        km = sum(R.ketten[i]["laenge"] for i in ks) / len(ks) / 1000.0
        soll = STAUCH["c0"] + STAUCH["c1"] * km ** STAUCH["p"]
        um = _einheit((da[0] + eb[0], da[1] + eb[1]))
        laenge = lin([(1, l1), (1, l3)]) + m_dot(um)                 # skaliert mit SK
        hal = [k_ for k_, bfv in R.U["bahnhoefe"].items() if k_ not in bahnhof_fenster
               and not any(math.dist(R.P[n], bfv["p"]) < 400 for g in F for n in R.fenster[g]["knoten"])
               and any(min(math.dist(R.P[n], bfv["p"]) for n in R.ketten[i]["nodes"]) < 120 for i in ks)]
        hal = [h for h in hal if (h, a, b) not in halt_vergeben]          # ein Halt nur einmal je Fensterpaar (grösstes Bündel zuerst)
        halt_vergeben |= {(h, a, b) for h in hal}
        if hal: M.Add(laenge >= SK * HALT_PX * (len(hal) + 1)); soll = max(soll, HALT_PX * (len(hal) + 1))
        ab = M.NewIntVar(0, B, ""); M.Add(SK * ab >= laenge - int(SK * soll)); M.Add(SK * ab >= int(SK * soll) - laenge)
        kosten.append(GEW_R["laenge"] * ab)
        BU.append(dict(a=a, b=b, da=da, db=db, ende_b=eb, ks=ks, jog_a=jog_a, ra=ra, rb=rb, sa=sa, sb=sb, l1=l1, l3=l3, halte=hal,
                       knick=knick, achse=achse, soll=soll, km=km))
    # Fenster überlappen nicht: je Paar getrennt längs einer der Achsrichtungen beider Fenster oder waagrecht/senkrecht
    # (gedrehte Fenster nicht als umschreibendes Rechteck – sonst stehen Fenster auf einer 45°-Achse weit auseinander)
    gs_ = sorted(F, key=lambda g: F[g].id)
    for i_, g in enumerate(gs_):
        for h in gs_[i_ + 1:]:
            winkel = {round(w_ % 180) for w_ in (F[g].theta, F[g].theta + 90, F[h].theta, F[h].theta + 90, 0, 90)}
            wahl = []
            for w_ in sorted(winkel):
                u = (math.cos(math.radians(w_)), -math.sin(math.radians(w_)))          # Plan-px
                pg = [e[0] * u[0] + e[1] * u[1] for e in F[g].ecken]; ph = [e[0] * u[0] + e[1] * u[1] for e in F[h].ecken]
                d_ = lin([(u[0], X[h]), (u[1], Y[h]), (-u[0], X[g]), (-u[1], Y[g])])
                for vz, frei in ((1, max(pg) - min(ph) + FENSTER_ABSTAND), (-1, max(ph) - min(pg) + FENSTER_ABSTAND)):
                    b_ = M.NewBoolVar(""); M.Add(vz * d_ >= int(SK * frei)).OnlyEnforceIf(b_); wahl.append(b_)
            M.AddBoolOr(wahl)
    # Reihenfolge nach Geografie (REGELN 4.3, ab ORDNUNG_M): klar nördlich bleibt oben, klar östlich bleibt rechts
    gs = sorted(F, key=lambda g: F[g].id)
    for i_, g in enumerate(gs):
        for h in gs[i_ + 1:]:
            p, q = F[g].mitte_geo, F[h].mitte_geo
            if abs(p[1] - q[1]) > ORDNUNG_M: hart(Y[g] < Y[h] if p[1] > q[1] else Y[h] < Y[g], f"Nord–Süd {F[g].id}/{F[h].id}")
            if abs(p[0] - q[0]) > ORDNUNG_M: hart(X[g] < X[h] if p[0] < q[0] else X[h] < X[g], f"Ost–West {F[g].id}/{F[h].id}")
    # Seite einer Achse (REGELN 0.2/4.3): ein Fenster neben einer Achse liegt ganz auf seiner Seite der Achslinie.
    # Direkter Nachbar eines Achsfensters: Seite aus der Gleisfolge an dessen Port (Topologie vor Geografie, 0.1/0.2) –
    # liegen seine Gleise dort über allen Achsgleisen, liegt er über der Achse; übrige Fenster: Seite aus der Geografie (≥ SEITE_M).
    for j, k in enumerate(KO["stuecke"]):
        if not k["achse"]: continue
        eig = [g for g in k["eigen"] if g in F]
        if len(eig) < 2: continue
        th = math.radians(k["theta"]); dg = (math.cos(th), math.sin(th))                 # Geo-Richtung (Ost, Nord)
        proj = {g: F[g].mitte_geo[0] * dg[0] + F[g].mitte_geo[1] * dg[1] for g in eig}
        lo, hi = min(proj.values()) - 500, max(proj.values()) + 500
        for w in gs:
            if w in eig: continue
            seite, m_ = None, None
            for m in eig:                                      # Nachbar: Gleisfolge am Port des Achsfensters m
                f = F[m]
                for s_ in ("L", "R"):
                    zu_w = [f.Lo["y"][p["knoten"]] for i, p in f.port.items() if p["seite"] == s_ and w in (R.fen_von.get(R.ketten[i]["a"]), R.fen_von.get(R.ketten[i]["b"]))]
                    achs = [f.Lo["y"][p["knoten"]] for i, p in f.port.items() if p["seite"] == s_ and
                            any(x in eig and x != m for x in (R.fen_von.get(R.ketten[i]["a"]), R.fen_von.get(R.ketten[i]["b"])))]
                    ketten_w = [i for i, p in f.port.items() if p["seite"] == s_ and w in (R.fen_von.get(R.ketten[i]["a"]), R.fen_von.get(R.ketten[i]["b"]))]
                    if any((i, j) in R.osm_kreuzt for i in ketten_w for j in f.port): continue    # kreuzt die Achse in OSM: Geografie
                    if zu_w and achs:
                        if min(zu_w) > max(achs): seite, m_ = 1, m
                        elif max(zu_w) < min(achs): seite, m_ = -1, m
            if seite is not None:
                n_pl = F[m_].R((0, -seite))                    # Plan-px: lokale Oberseite (Lo y gross = oben) bzw. Unterseite
            else:
                pw = F[w].mitte_geo[0] * dg[0] + F[w].mitte_geo[1] * dg[1]
                if not (lo <= pw <= hi): continue
                m_ = min(eig, key=lambda g: abs(proj[g] - pw)); pm = F[m_].mitte_geo
                sg = (F[w].mitte_geo[0] - pm[0]) * (-dg[1]) + (F[w].mitte_geo[1] - pm[1]) * dg[0]   # > 0: links (Geo, Nord oben)
                if abs(sg) < SEITE_M: continue
                n_pl = (-dg[1], -dg[0]) if sg > 0 else (dg[1], dg[0])                           # Geo-links in Plan-px (y nach unten)
            e_ = lin([(n_pl[0], X[w]), (n_pl[1], Y[w]), (-n_pl[0], X[m_]), (-n_pl[1], Y[m_])])
            frei = -min(e[0] * n_pl[0] + e[1] * n_pl[1] for e in F[w].ecken) + 40
            hart(e_ >= int(SK * frei), f"Seite {F[w].id} an Achse {k['linie']}")
    M.Add(X[gs[0]] == 0); M.Add(Y[gs[0]] == 0)
    M.Minimize(sum(kosten))
    S = cp_model.CpSolver(); S.parameters.max_time_in_seconds = zeit; S.parameters.num_workers = 8; S.parameters.random_seed = 1
    st = S.Solve(M)
    info = dict(status=S.StatusName(st), kosten=S.ObjectiveValue() if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None,
                schranke=S.BestObjectiveBound(), fenster=len(F), buendel=len(BU), stufe=stufe)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        if stufe < 2:
            A, info2, bef2 = anordnen(R, F, KO, zeit, stufe=stufe + 1)
            info2.setdefault("vorher", []).insert(0, info["status"]); return A, info2, bef2
        return None, info, befunde
    befunde += [f"verletzt (nur als Kosten lösbar): {w}" for w, b in weich if not S.Value(b)]
    pos = {g: (S.Value(X[g]), S.Value(Y[g])) for g in F}
    for bu in BU:
        a, b = bu["a"], bu["b"]
        q0 = (pos[a][0] + bu["ra"][0], pos[a][1] + bu["ra"][1]); q3 = (pos[b][0] + bu["rb"][0], pos[b][1] + bu["rb"][1])
        L1, L3 = S.Value(bu["l1"]), S.Value(bu["l3"])
        q1 = (q0[0] + L1 * bu["da"][0], q0[1] + L1 * bu["da"][1]); q2 = (q3[0] - L3 * bu["ende_b"][0], q3[1] - L3 * bu["ende_b"][1])
        bu["q"] = [q0, q1, q2, q3]; bu["L1"], bu["L3"] = L1, L3
        bu["knicke"] = [not S.Value(g_) for g_ in bu["knick"]]
        bu["laenge_px"] = round(sum(math.dist(u, v) for u, v in zip(bu["q"], bu["q"][1:])))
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
    pbalken, schilder = [], []                               # P2 Teil A: Perrons und Gleisnummern der Fenster
    netz = {}
    ports_alle = {p["knoten"] for f in F.values() for p in f.port.values()}
    for g, f in F.items():
        X, Y = A["pos"][g]
        d = SL.zeichnen(f.G, f.Lo, f.id, tf=f.tf(X, Y), teile_nur=True, ohne_pfeil=ports_alle)
        for k_, v in d["pfade"].items(): teile[k_] += v
        pfeile += d["pfeile"]; punkte += d["punkte"]; ids += d["ids"]; luecken += d["luecken"]; fluegel += d["fluegel"]
        pbalken += d["perrons"]; schilder += d["schilder"]
        netz.update(f.G.netz["knoten"])
        name = R.U["bahnhoefe"][f.bahnhof]["name"]
        pts = [p for q in d["gez"].values() for p in q]
        texte.append(((min(p[0] for p in pts) + max(p[0] for p in pts)) / 2, min(p[1] for p in pts) - 16, name, 22) if pts else (X, Y, name, 22))
    for bu in A["buendel"]:
        a, b = bu["a"], bu["b"]
        Xa, Ya = A["pos"][a]; Xb, Yb = A["pos"][b]
        mitte = list(bu["q"]); q3 = mitte[-1]
        eb = bu["ende_b"]; nb = (-eb[1], eb[0])
        for i in bu["ks"]:
            k = R.ketten[i]
            pa = F[a].tf(Xa, Ya)(F[a].px0((F[a].Lo["x"][F[a].port[i]["knoten"]], F[a].Lo["y"][F[a].port[i]["knoten"]])))
            pb = F[b].tf(Xb, Yb)(F[b].px0((F[b].Lo["x"][F[b].port[i]["knoten"]], F[b].Lo["y"][F[b].port[i]["knoten"]])))
            sa, sb = bu["sa"][i], bu["sb"][i]
            ds = abs(sa - sb)
            if bu.get("jog_a") and ds > 0.5:      # Querversatz am Ende a: gleich nach dem Ausfahren
                da_ = bu["da"]; na_ = (-da_[1], da_[0]); q0 = mitte[0]; q = _versatz(mitte, sb)
                q = [q[0], (q0[0] + na_[0] * sa + da_[0] * 12, q0[1] + na_[1] * sa + da_[1] * 12),
                     (q[0][0] + da_[0] * (ds + 12), q[0][1] + da_[1] * (ds + 12))] + q[1:]
            else:
                q = _versatz(mitte, sa)
                if ds > 0.5:          # Querversatz am Ende b: Schräge vor dem Einlaufen
                    last = q[-1]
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
           f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{W:.0f}" height="{H:.0f}" fill="#fff"/>'] + pbalken + ['<g fill="none" stroke-linecap="round" stroke-linejoin="round">']
    for (c, w), ds in sorted(teile.items(), key=lambda kv: kv[0][1]):
        if c != SL.GRUEN: out.append(f'<path d="{" ".join(ds)}" stroke="{c}" stroke-width="{w}"/>')
    out += luecken
    for (c, w), ds in teile.items():
        if c == SL.GRUEN: out.append(f'<path d="{" ".join(ds)}" stroke="{c}" stroke-width="{w}"/>')
    out += fluegel + ["</g>"] + pfeile + punkte + schilder
    for x, y, t, fs in texte:
        out.append(f'<text x="{x:.0f}" y="{y:.0f}" font-size="{fs}" font-weight="600" text-anchor="middle" fill="#333">{t}</text>')
    out.append(f'<text x="{x0 + W / 2:.0f}" y="{y1 + 30:.0f}" font-size="34" font-weight="700" text-anchor="middle" fill="{SL.GRUEN}">{titel} – Pilot SAT</text>')
    out.append('<g class="osm-ids" fill="none" stroke="#000" stroke-opacity="0" stroke-width="6" pointer-events="stroke">' + "".join(ids) + "</g>")
    out.append("</svg>")
    return "\n".join(out), dict(knoten=netz)


def lauf(region, osm, umfang, out, zeit=60.0, cache=None):
    t0 = time.time()
    O = SL.osm_laden(osm); U = json.load(open(umfang))
    R = Region(O, U).zerlegen()
    KO = korridore(R)
    print("Korridore:", [(k["linie"], [R.fenster[g]["id"] for g in k["glieder"]], k["theta"], k["achse"]) for k in KO["stuecke"]], flush=True)
    F, fen_info, geloest = {}, {}, {}
    # P1 Teil B: grosse Fenster zuerst; jedes weitere übernimmt die Gleisfolge seiner schon gelösten Nachbarn (REGELN 4.1)
    reihe = sorted(R.fenster, key=lambda g: (-sum(1 for n in R.fenster[g]["knoten"] if R.typ[n] in ("weiche", "kreuzung")), R.fenster[g]["id"]))
    for g in reihe:
        f_ = R.fenster[g]
        nk = sum(1 for n in f_["knoten"] if R.typ[n] in ("weiche", "kreuzung"))
        G, ports = fenster_graph(R, g)
        G.folge = folge_vorgabe(R, g, ports, geloest)
        z = zeit * min(4.0, max(1.0, nk / 12))                                  # grosse Knoten länger
        G, Lo, info, ports = fenster_loesen(R, g, z, G, ports)
        info["folge"] = len(G.folge)
        if not Lo and G.folge:                                                  # Vorgabe unlösbar: ohne, als Befund
            # (nur dann – eine Vorgabe, die die Strecke unruhiger macht, bleibt: Topologie vor Ruhe, CLAUDE.md 6; Mellingen 10.12.)
            G, ports = fenster_graph(R, g)
            G, Lo, info, ports = fenster_loesen(R, g, z, G, ports)
            info["folge"] = 0; info["befunde_topologie"].append("Gleisfolge vom Nachbarn nicht einzuhalten (Fenster sonst unlösbar)")
        fen_info[f_["id"]] = dict({k: v for k, v in info.items() if k not in ("konflikt",)}, ports=len(ports),
                                  typen=dict(collections.Counter(G.typ.values())))
        print(f'Fenster {f_["id"]}: {info["status"]} {info["zeit_s"]} s, {info["knoten"]} Knoten, Folge {info["folge"]}, weich {len(info.get("weich", []))}, verletzt {info.get("verletzt")}', flush=True)
        if Lo:
            geloest[g] = (G, Lo, ports)
            F[g] = Fenster(R, g, G, Lo, info, ports, theta=KO["theta"].get(g), korr=KO["zu"])
    if cache:                                                                   # Entwicklung: Fenster für anordnen_zeichnen
        import pickle
        for g, (G, Lo, ports) in geloest.items(): G.O = None; G.weich_lit = []; G.weich_p2 = []
        pickle.dump(({g: (G, Lo, F[g].info, ports) for g, (G, Lo, ports) in geloest.items()}, fen_info), open(cache, "wb"))
        for G, _, _ in geloest.values(): G.O = O
    return anordnen_zeichnen(region, R, F, KO, fen_info, U, out, zeit, t0)


def anordnen_zeichnen(region, R, F, KO, fen_info, U, out, zeit, t0):
    A, ainfo, befunde = anordnen(R, F, KO, zeit=zeit)
    print("Anordnung", ainfo, befunde, flush=True)
    erg = dict(region=region, fenster=fen_info, anordnung=ainfo, befunde=befunde, laufzeit_s=round(time.time() - t0),
               umfang=dict(ways=len(U["ways"]), pruefung=U["pruefung"]),
               korridore=[dict(linie=k["linie"], fenster=[R.fenster[g]["id"] for g in k["glieder"]], eigen=[R.fenster[g]["id"] for g in k["eigen"]],
                               richtung=k["theta"], achse=k["achse"]) for k in KO["stuecke"]])
    if A:
        svg, netz = zeichnen_region(R, F, A, R.U.get("titel", region) if "titel" in R.U else "Baden–Limmattal")
        open(os.path.join(out, f"{region}.svg"), "w").write(svg)
        json.dump(netz, open(os.path.join(out, f"{region}_netz.json"), "w"))
        def folge(f, s_):                                   # Gleise am Port von unten nach oben: Kette und Ziel
            return [f"{i}>{F[x].id if (x := next((y for y in (R.fen_von.get(R.ketten[i]['a']), R.fen_von.get(R.ketten[i]['b'])) if y != f.g), None)) in F else '?'}"
                    for _, i in sorted((f.Lo["y"][p["knoten"]], i) for i, p in f.port.items() if p["seite"] == s_)]
        erg["fenster_lage"] = {F[g].id: dict(pos=A["pos"][g], drehung=round(F[g].theta), kipp=round(F[g].kipp),
                                             ports={s_: folge(F[g], s_) for s_ in ("L", "R")}) for g in F}
        erg["buendel"] = [dict(von=F[b["a"]].id, nach=F[b["b"]].id, gleise=len(b["ks"]), achse=b["achse"], knick=b["knicke"],
                               km=round(b["km"], 2), soll_px=round(b["soll"]), laenge_px=b["laenge_px"], halte=b["halte"]) for b in A["buendel"]]
    json.dump(erg, open(os.path.join(out, f"{region}_layout.json"), "w"), ensure_ascii=False, indent=1)
    return erg


if __name__ == "__main__":
    main()

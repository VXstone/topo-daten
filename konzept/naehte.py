"""SK1 – Nähte und gleicher Haltepunkt-Abstand im Code (Daniel 14.12.2026, Fortsetzung von osm_test.py).

Baut auf osm_test.py auf (Blöcke, Achsen, Ports, Stränge aus OSM) und testet den Rest von Daniels Bild (12.12. 21:11):
«Netz mit durchgehender Ein-/Doppelspur, Bahnhöfe als Layer drüber, Abstand Haltepunkte gleich, bei Platzmangel rechte oder
linke Planhälfte verschieben».

  1 Skelett allein: Knoten = Blöcke (Mitte), Halte ohne Weiche, Strangwechsel, Planrand. Haltepunkt = Bahnhof-Block oder Halt
    (gleichnamige Blöcke zählen einmal, Spurwechsel/Strangwechsel/Rand sind keine Haltepunkte). Jeder Abschnitt von Haltepunkt zu
    Haltepunkt bekommt dieselbe Länge D (Teilstücke anteilig nach OSM-Länge); Stücke zum Planrand die Stauchlänge (Pilot).
    Lage = kleinste Quadrate: jedes Stück soll Länge × Richtung aus OSM haben. In Schleifen geht das nicht exakt auf – gemessen.
  2 Blöcke einsetzen: ein Stück braucht Platz für die halben Blocklängen an beiden Enden + G_MIN freie Strecke (Halt: halber Perron).
  3a Naht: fehlt Platz, eine gerade Linie (Naht) quer durch das Stück; alles jenseits wird längs des Stücks um den Fehlbetrag
    verschoben («Planhälfte verschieben»). Die Naht darf schräg liegen (−60°…+60° gegen quer); gewählt wird die, die keinen Block
    schneidet und die wenigsten und kleinsten Knicke in anderen Strängen macht. Gekreuzte Stränge werden länger und kippen – gemessen.
  3b Zum Vergleich ohne Naht: die zu kurzen Stücke bekommen ihre Mindestlänge als Ziel, kleinste Quadrate neu (Verzug verteilt sich).
Gemessen je Variante: Haltepunkt-Abstand (Abschnitt / D: min, max), Richtung gegen OSM (max, Mittel), Nähte, Nähte durch Blöcke,
Kippen gekreuzter Stränge, Blöcke berühren sich, Stränge kreuzen sich, Reihenfolge N/S bzw. O/W gegen Geografie (> 1,5 km), dazu
Ecken/S-Knicke mit Abgang 0°/±30°/±45° (zeichnen() aus osm_test).

  python3 konzept/naehte.py <skelett.pkl> <aus-ordner> <name> [--D 160,200,240] [--bild 200]
"""
import contextlib, io, json, math, os, runpy, sys

import numpy as np

PKL, AUS, NAME = sys.argv[1:4]
def arg(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
DS_LISTE = [float(x) for x in arg("--D", "200,280,360").split(",")]
D_BILD = float(arg("--bild", 200))
W_RICHTUNG = float(arg("--w", 2.0))           # Gewicht Richtung (OSM) gegen gleichen Abstand
os.makedirs(AUS, exist_ok=True)
HALB_PERRON, ORDNUNG_M = 20.0, 1500.0

sys.argv = ["osm_test.py", PKL, os.path.join(AUS, "_osm"), NAME]
with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "osm_test.py"))
G = G["zeichnen"].__globals__                               # echte Modul-Globals (run_path gibt eine Kopie zurück)
F_OSM = G["F"]
INFO, STR, D, P, px = G["INFO"], G["STR"], G["D"], G["P"], G["px"]
G_MIN = G["G_MIN"]


# ------------------------------------------------------------ Skelett-Graph
def geo_block(g):
    I = INFO[g]; return (I["c"][0] + I["mitte_s"] * I["u"][0], I["c"][1] + I["mitte_s"] * I["u"][1])
KN = {}                                                     # id → dict(geo, art, name, halb)
for g, I in INFO.items():
    KN[("B", g)] = dict(geo=geo_block(g), art="block", name=I["name"], halb=I["L"] / 2, blockart=I["art"])
H_NAME = {}
for h in D["halte"]:
    KN[("H", h["name"])] = dict(geo=tuple(h["p"]), art="halt", name=h["name"], halb=HALB_PERRON)
    H_NAME[tuple(h["p"])] = h["name"]
def knoten(e):
    if e[0] == "B": return ("B", e[1])
    k = (e[0], e[1])
    if k not in KN: KN[k] = dict(geo=tuple(P[e[1]]), art={"W": "strangwechsel", "R": "rand"}[e[0]], name={"W": "Strangwechsel", "R": "Rand"}[e[0]], halb=0.0)
    return k
# Haltepunkte: Bahnhof-Blöcke (gleicher Name: nur der längste) und Halte
beste = {}
for k, v in KN.items():
    if v["art"] == "block" and v["blockart"] == "bahnhof":
        if v["name"] not in beste or v["halb"] > KN[beste[v["name"]]]["halb"]: beste[v["name"]] = k
HALTEPUNKT = set(beste.values()) | {k for k, v in KN.items() if v["art"] == "halt"}

KANTEN = []                                                 # dict(u, v, str_i, geo_len)
for i, st in enumerate(STR):
    kette = [knoten(st["a"])] + [("H", nm) for p, nm in st["halte"]] + [knoten(st["b"])]
    for u, v in zip(kette, kette[1:]):
        KANTEN.append(dict(u=u, v=v, st=i, geo=math.dist(KN[u]["geo"], KN[v]["geo"]) or 1.0, gl=st["gl"]))
IDX = {k: i for i, k in enumerate(KN)}
N = len(KN)

# Abschnitte Haltepunkt → Haltepunkt (über Spurwechsel/Strangwechsel hinweg)
nachbarn = {k: [] for k in KN}
for j, e in enumerate(KANTEN): nachbarn[e["u"]].append((j, e["v"])); nachbarn[e["v"]].append((j, e["u"]))
ABSCHNITTE, in_abschnitt = [], set()
for h in HALTEPUNKT:
    for j0, w in nachbarn[h]:
        weg, cur, prev, ok = [j0], w, h, True
        while cur not in HALTEPUNKT:
            weiter = [(j, x) for j, x in nachbarn[cur] if j not in weg]
            if KN[cur]["art"] == "rand" or len(weiter) != 1: ok = False; break
            j, x = weiter[0]; weg.append(j); prev, cur = cur, x
        if ok and cur != h:
            key = tuple(sorted(weg))
            if key not in {tuple(sorted(a["kanten"])) for a in ABSCHNITTE}:
                ABSCHNITTE.append(dict(a=h, b=cur, kanten=weg)); in_abschnitt |= set(weg)


def ziele(Dh):
    t = []
    for j, e in enumerate(KANTEN):
        t.append(max(px(e["geo"]), bedarf(e)))              # Rand, Stück ohne Haltepunkt-Abschnitt: Stauchlänge (Stummel nie im Block)
    for a in ABSCHNITTE:
        s = sum(KANTEN[j]["geo"] for j in a["kanten"])
        for j in a["kanten"]: t[j] = Dh * KANTEN[j]["geo"] / s
    return t
def richtung(e):
    a, b = KN[e["u"]]["geo"], KN[e["v"]]["geo"]; L = math.dist(a, b) or 1.0
    return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
def loesen(t):
    """Kleinste Quadrate: X_v − X_u = t · Richtung(OSM) für jedes Stück; ein Knoten fest."""
    A = np.zeros((len(KANTEN) + 1, N)); bx = np.zeros(len(KANTEN) + 1); by = np.zeros(len(KANTEN) + 1)
    for j, e in enumerate(KANTEN):
        d = richtung(e); A[j, IDX[e["u"]]] = -1; A[j, IDX[e["v"]]] = 1; bx[j] = t[j] * d[0]; by[j] = t[j] * d[1]
    A[-1, 0] = 1
    x = np.linalg.lstsq(A, bx, rcond=None)[0]; y = np.linalg.lstsq(A, by, rcond=None)[0]
    return {k: (x[IDX[k]], y[IDX[k]]) for k in KN}


def loesen_frei(t, X0, w_richtung=None):
    """Gleicher Abstand hart(er), Richtung weich: Länge je Stück soll t sein (Gewicht 1 pro t), Richtung aus OSM nur w_richtung.
    Daniel 20.11./REGELN: Geografie gibt Reihenfolge und Seite, nicht Winkel und Abstand. Start = Lösung mit fester Richtung."""
    from scipy.optimize import least_squares
    w_richtung = W_RICHTUNG if w_richtung is None else w_richtung
    ks = list(KN); x0 = np.array([c for k in ks for c in X0[k]])
    E = [(IDX[e["u"]], IDX[e["v"]], richtung(e), t[j]) for j, e in enumerate(KANTEN)]
    def res(x):
        r = []
        for iu, iv, d, tt in E:
            dx, dy = x[2 * iv] - x[2 * iu], x[2 * iv + 1] - x[2 * iu + 1]; L = math.hypot(dx, dy) or 1e-6
            r.append(4.0 * (L - tt) / tt); r.append(w_richtung * (dx / L - d[0])); r.append(w_richtung * (dy / L - d[1]))
        r.append(x[0] - x0[0]); r.append(x[1] - x0[1])
        return r
    x = least_squares(res, x0, method="trf", x_scale=50.0, max_nfev=4000).x
    return {k: (x[2 * IDX[k]], x[2 * IDX[k] + 1]) for k in ks}


# ------------------------------------------------------------ Messen
def bedarf(e):
    """Platz für die halben Blocklängen (Halt: halber Perron) + G_MIN freie Strecke; zu Strangwechsel/Planrand nur 10 px Luft."""
    a, b = KN[e["u"]]["halb"], KN[e["v"]]["halb"]
    return a + b + (G_MIN if a and b else 10.0)
def seg_kreuz(a, b, c, d):
    def o(p, q, r): return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0
def rechteck(k, X):
    g = k[1]; I = INFO[g]; h = (I["gleise"] - 1) * G["DS"] / 2 + 6; L = I["L"] / 2 + 6; c = X[k]
    return [(c[0] + x * I["u"][0] + y * I["v"][0], c[1] + x * I["u"][1] + y * I["v"][1]) for x, y in ((-L, -h), (L, -h), (L, h), (-L, h))]
def messen(X, Dh, naehte=None):
    m = {}
    ab = [sum(math.dist(X[KANTEN[j]["u"]], X[KANTEN[j]["v"]]) for j in a["kanten"]) / Dh for a in ABSCHNITTE]
    m["abstand_min"], m["abstand_max"] = round(min(ab), 2), round(max(ab), 2)
    m["abstand_gleich"] = sum(1 for x in ab if abs(x - 1) <= 0.05); m["abschnitte"] = len(ab)
    dw = []
    for e in KANTEN:
        a, b = X[e["u"]], X[e["v"]]; d0 = richtung(e)
        w = math.degrees(abs((math.atan2(b[1] - a[1], b[0] - a[0]) - math.atan2(d0[1], d0[0]) + math.pi) % (2 * math.pi) - math.pi))
        dw.append(w)
    m["richtung_max"], m["richtung_mittel"] = round(max(dw)), round(sum(dw) / len(dw), 1)
    m["zu_kurz"] = [f'{KN[e["u"]]["name"]}–{KN[e["v"]]["name"]}' for e in KANTEN if math.dist(X[e["u"]], X[e["v"]]) < bedarf(e) - 0.5]
    bl = [k for k in KN if k[0] == "B"]; R_ = {k: rechteck(k, X) for k in bl}
    m["bloecke_beruehren"] = [f'{KN[a]["name"]} / {KN[b]["name"]}' for i, a in enumerate(bl) for b in bl[i + 1:] if G["ueberlapp"](R_[a], R_[b])]
    kr = []
    for i, e in enumerate(KANTEN):
        for f_ in KANTEN[i + 1:]:
            if {e["u"], e["v"]} & {f_["u"], f_["v"]}: continue
            if seg_kreuz(X[e["u"]], X[e["v"]], X[f_["u"]], X[f_["v"]]):
                kr.append(f'{KN[e["u"]]["name"]}–{KN[e["v"]]["name"]} × {KN[f_["u"]]["name"]}–{KN[f_["v"]]["name"]}')
    m["straenge_kreuzen"] = kr
    def im(p, R):
        return all(((R[(i + 1) % 4][0] - R[i][0]) * (p[1] - R[i][1]) - (R[(i + 1) % 4][1] - R[i][1]) * (p[0] - R[i][0])) >= 0 for i in range(4)) or \
               all(((R[(i + 1) % 4][0] - R[i][0]) * (p[1] - R[i][1]) - (R[(i + 1) % 4][1] - R[i][1]) * (p[0] - R[i][0])) <= 0 for i in range(4))
    m["halt_im_block"] = [f'{KN[h]["name"]} in {KN[b]["name"]}' for h in KN if h[0] == "H" for b in bl if im(X[h], R_[b])]
    db = []
    for e in KANTEN:
        for b in bl:
            if b in (e["u"], e["v"]) or KN[b]["name"] in (KN[e["u"]]["name"], KN[e["v"]]["name"]): continue   # gleichnamiger Block = derselbe Bahnhof
            R = R_[b]; p, q = X[e["u"]], X[e["v"]]
            if im(p, R) or im(q, R) or any(seg_kreuz(p, q, R[i], R[(i + 1) % 4]) for i in range(4)):
                db.append(f'{KN[e["u"]]["name"]}–{KN[e["v"]]["name"]} durch {KN[b]["name"]}')
    m["strang_durch_block"] = db
    hp = [k for k in KN if k in HALTEPUNKT]; fo = []
    for i, a in enumerate(hp):
        for b in hp[i + 1:]:
            ga, gb = KN[a]["geo"], KN[b]["geo"]
            for ax, nm in ((1, "N/S"), (0, "O/W")):
                if abs(ga[ax] - gb[ax]) > ORDNUNG_M and (ga[ax] - gb[ax]) * (X[a][ax] - X[b][ax]) < 0:
                    fo.append(f'{KN[a]["name"]} / {KN[b]["name"]} ({nm})')
    m["reihenfolge_falsch"] = fo
    if naehte is not None:
        m["naehte"] = len(naehte); m["naehte_durch_block"] = sum(1 for n in naehte if n["durch_block"])
        k = [x for n in naehte for x in n["gekippt"]]
        m["gekippt"] = len(k); m["kippen_max"] = round(max([x["grad"] for x in k], default=0))
    return m


# ------------------------------------------------------------ 3a Nähte
PAARE = []
def naht_setzen(X, Dh, max_n=40):
    X = dict(X); naehte = []
    for _ in range(max_n):
        PAARE.clear()
        defizit = [(bedarf(e) - math.dist(X[e["u"]], X[e["v"]]), j) for j, e in enumerate(KANTEN)]
        defizit = [(d, j) for d, j in defizit if d > 0.5]
        bl = [k for k in KN if k[0] == "B"]
        for i, ka in enumerate(bl):                         # Blöcke ohne gemeinsamen Strang, die sich berühren: Paar wie ein Stück
            for kb in bl[i + 1:]:
                if not G["ueberlapp"](rechteck(ka, X), rechteck(kb, X)): continue
                a, b = X[ka], X[kb]; L = math.dist(a, b) or 1.0; d_ = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); dd = 0.0
                while dd < 600:
                    dd += 4.0; Y = dict(X); Y[kb] = (b[0] + dd * d_[0], b[1] + dd * d_[1])
                    if not G["ueberlapp"](rechteck(ka, Y), rechteck(kb, Y)): break
                PAARE.append(dict(u=ka, v=kb, st=None, geo=L, gl=0)); defizit.append((dd, len(KANTEN) + len(PAARE) - 1))
        if not defizit: break
        dlt, j = max(defizit); e = (KANTEN + PAARE)[j]
        a, b = X[e["u"]], X[e["v"]]; L = math.dist(a, b) or 1.0
        d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if L < 1.0: d = richtung(e)
        best = None
        for rot in range(-60, 61, 15):
            r = math.radians(rot); n = (d[0] * math.cos(r) - d[1] * math.sin(r), d[0] * math.sin(r) + d[1] * math.cos(r))
            seite = {k: ((X[k][0] - m[0]) * n[0] + (X[k][1] - m[1]) * n[1]) > 0 for k in KN}
            if not seite[e["v"]] or seite[e["u"]]: continue
            if e["st"] is None and len({((p[0] - m[0]) * n[0] + (p[1] - m[1]) * n[1]) > 0 for k_ in (e["u"], e["v"]) for p in rechteck(k_, X)}) == 1: pass
            durch = [KN[k]["name"] for k in KN if k[0] == "B" and k not in (e["u"], e["v"]) and len({((p[0] - m[0]) * n[0] + (p[1] - m[1]) * n[1]) > 0 for p in rechteck(k, X)}) > 1]
            gek = []
            for i, f_ in enumerate(KANTEN):
                if i == j or seite[f_["u"]] == seite[f_["v"]]: continue
                p, q = X[f_["u"]], X[f_["v"]]; s = 1 if seite[f_["v"]] else -1
                q2 = (q[0] + s * dlt * d[0], q[1] + s * dlt * d[1])
                w = math.degrees(abs((math.atan2(q2[1] - p[1], q2[0] - p[0]) - math.atan2(q[1] - p[1], q[0] - p[0]) + math.pi) % (2 * math.pi) - math.pi))
                gek.append(dict(strang=f'{KN[f_["u"]]["name"]}–{KN[f_["v"]]["name"]}', grad=round(w, 1), rand=KN[f_["u"]]["art"] == "rand" or KN[f_["v"]]["art"] == "rand"))
            kosten = 1000 * len(durch) + sum(x["grad"] for x in gek if not x["rand"]) + 5 * sum(1 for x in gek if not x["rand"]) + abs(rot) / 10
            if best is None or kosten < best[0]: best = (kosten, rot, n, seite, durch, gek)
        if best is None: break
        _, rot, n, seite, durch, gek = best
        for k in KN:
            if seite[k]: X[k] = (X[k][0] + dlt * d[0], X[k][1] + dlt * d[1])
        naehte.append(dict(strang=f'{KN[e["u"]]["name"]}–{KN[e["v"]]["name"]}' + (" (Blöcke berühren sich)" if e["st"] is None else ""), px=round(dlt), schraeg=rot, m=m, n=n,
                           durch_block=durch, gekippt=[x for x in gek if not x["rand"] and x["grad"] >= 2]))
    return X, naehte


# ------------------------------------------------------------ 3b ohne Naht (Verzug verteilt)
def lokal(Dh, X0, runden=8):
    t = ziele(Dh); X = loesen_frei(t, X0)
    for _ in range(runden):
        neu = False
        for j, e in enumerate(KANTEN):
            if math.dist(X[e["u"]], X[e["v"]]) < bedarf(e) - 0.5: t[j] = max(t[j], bedarf(e)) * 1.05; neu = True
        if not neu: break
        X = loesen_frei(t, X)
    return X


# ------------------------------------------------------------ Zeichnen mit osm_test.zeichnen
def setzen(X):
    G["F"] = 1.0
    for k, (x, y) in X.items():
        if k[0] == "B": INFO[k[1]]["c"] = (x, y); INFO[k[1]]["mitte_s"] = 0.0
        elif k[0] in ("W", "R"): P[k[1]] = (x, y)
    pos_h = {nm: X[("H", nm)] for (t, nm) in KN if t == "H"}
    for st in STR: st["halte"] = [(pos_h[nm], nm) for p, nm in st["halte"]]
    for h in D["halte"]: h["p"] = pos_h[h["name"]]
URSPR = dict(info={g: (I["c"], I["mitte_s"]) for g, I in INFO.items()}, P=dict(P), halte=[list(st["halte"]) for st in STR], dh=[tuple(h["p"]) for h in D["halte"]])
def zurueck():
    G["F"] = F_OSM
    for g, (c, ms) in URSPR["info"].items(): INFO[g]["c"] = c; INFO[g]["mitte_s"] = ms
    P.update(URSPR["P"])
    for st, hh in zip(STR, URSPR["halte"]): st["halte"] = list(hh)
    for h, p in zip(D["halte"], URSPR["dh"]): h["p"] = p
def bild(X, titel, naehte=(), skelett=False):
    setzen(X)
    svg, stat, det = G["zeichnen"]((0, 30, 45), titel)
    extra = []
    for n in naehte:
        m, nv = n["m"], n["n"]; t = (-nv[1], nv[0]); r = 2000
        a = (m[0] - r * t[0], -(m[1] - r * t[1])); b = (m[0] + r * t[0], -(m[1] + r * t[1]))
        farbe = "#d11" if n["durch_block"] else "#1f5fd1"
        extra.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="{farbe}" stroke-width="1.4" stroke-dasharray="7 5" opacity="0.8"/>')
        extra.append(f'<text x="{m[0] + 6:.1f}" y="{-m[1] - 6:.1f}" font-size="11" fill="{farbe}" font-weight="700">+{n["px"]} px</text>')
    import re
    svg = re.sub(r"Lage = Geografie, Massstab [^;]*;", "Lage = Skelett mit gleichem Haltepunkt-Abstand D, Richtung weich nach OSM; Nähte blau gestrichelt (rot = schneidet einen Block);", svg)
    svg = svg.replace("</svg>", "".join(extra) + "</svg>")
    zurueck()
    return svg, stat
def skelett_bild(X, Dh, titel):
    """Nur das Skelett: Haltepunkte als Punkte, Stränge als gerade Linien, Abschnittslänge angeschrieben."""
    xs = [p[0] for p in X.values()]; ys = [-p[1] for p in X.values()]
    x0, y0, x1, y1 = min(xs) - 60, min(ys) - 80, max(xs) + 60, max(ys) + 50
    els = [f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{x1 - x0:.0f}" height="{y1 - y0:.0f}" fill="#fff"/>']
    for e in KANTEN:
        a, b = X[e["u"]], X[e["v"]]; rand = "rand" in (KN[e["u"]]["art"], KN[e["v"]]["art"])
        els.append(f'<line x1="{a[0]:.1f}" y1="{-a[1]:.1f}" x2="{b[0]:.1f}" y2="{-b[1]:.1f}" stroke="{"#9a9a9a" if rand else "#00862f"}" stroke-width="{3.2 if e["gl"] >= 2 else 1.8}"/>')
    for a in ABSCHNITTE:
        j = a["kanten"][len(a["kanten"]) // 2]; e = KANTEN[j]; p, q = X[e["u"]], X[e["v"]]
        L = sum(math.dist(X[KANTEN[i]["u"]], X[KANTEN[i]["v"]]) for i in a["kanten"])
        els.append(f'<text x="{(p[0] + q[0]) / 2 + 5:.1f}" y="{-(p[1] + q[1]) / 2 - 5:.1f}" font-size="10" fill="{"#555" if abs(L / Dh - 1) <= 0.05 else "#d11"}">{L / Dh:.2f}</text>')
    for k, v in KN.items():
        if v["art"] == "rand": continue
        x, y = X[k][0], -X[k][1]
        if k in HALTEPUNKT:
            els.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{6 if k[0] == "B" else 4.5}" fill="{"#f0a020" if k[0] == "B" else "#111"}" stroke="#111" stroke-width="1"/>')
            els.append(f'<text x="{x:.1f}" y="{y - 10:.1f}" font-size="11.5" text-anchor="middle" font-weight="{700 if k[0] == "B" else 400}" fill="#111">{G["html_esc"](v["name"]) if "html_esc" in G else v["name"].replace("&", "&amp;")}</text>')
        else:
            els.append(f'<rect x="{x - 3:.1f}" y="{y - 3:.1f}" width="6" height="6" fill="#fff" stroke="#555"/>')
    kopf = (f'<text x="{x0 + 20:.0f}" y="{y0 + 24:.0f}" font-size="15" font-weight="700" fill="#111">{titel}</text>'
            f'<text x="{x0 + 20:.0f}" y="{y0 + 42:.0f}" font-size="11.5" fill="#555">Zahl = Abschnitt / D (1,00 = gleicher Haltepunkt-Abstand, rot = weicht &gt; 5 % ab); orange = Bahnhof, schwarz = Halt, □ = Spurwechsel/Strangwechsel</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} {x1 - x0:.0f} {y1 - y0:.0f}" font-family="Fira Sans, Helvetica, Arial, sans-serif">'
            + "".join(els) + kopf + "</svg>")


# ------------------------------------------------------------ Lauf
erg = dict(region=NAME, haltepunkte=sorted(KN[k]["name"] for k in HALTEPUNKT), abschnitte=len(ABSCHNITTE), g_min=G_MIN, je_D={})
for Dh in DS_LISTE:
    Xf = loesen(ziele(Dh))                                 # Richtung fest wie OSM
    X0 = loesen_frei(ziele(Dh), Xf)                         # Richtung weich: gleicher Abstand zuerst
    Xn, naehte = naht_setzen(X0, Dh)
    Xl = lokal(Dh, X0)
    r = dict(skelett_fest=messen(Xf, Dh), skelett=messen(X0, Dh), naht=messen(Xn, Dh, naehte), ohne_naht=messen(Xl, Dh),
             naht_liste=[{k: v for k, v in n.items() if k not in ("m", "n")} for n in naehte])
    for key, X, nn in (("naht", Xn, naehte), ("ohne_naht", Xl, ())):
        svg, stat = bild(X, f"{NAME} · D = {Dh:.0f} px · {'mit Nähten (Planhälfte verschoben)' if key == 'naht' else 'ohne Naht (Verzug verteilt)'} · Abgang 0°/±30°/±45°", nn)
        r[key]["ecken"], r[key]["s_knicke"], r[key]["rueckwaerts"] = stat["ecken"], stat["s_knicke"], stat["rueckwaerts"]
        if Dh == D_BILD: open(os.path.join(AUS, f"{NAME}_{key}.svg"), "w").write(svg)
    svg, stat = bild(X0, f"{NAME} · D = {Dh:.0f} px · Blöcke eingesetzt, ohne Naht und ohne Verschieben", ())
    r["skelett"]["ecken"], r["skelett"]["s_knicke"], r["skelett"]["rueckwaerts"] = stat["ecken"], stat["s_knicke"], stat["rueckwaerts"]
    if Dh == D_BILD:
        open(os.path.join(AUS, f"{NAME}_bloecke.svg"), "w").write(svg)
        open(os.path.join(AUS, f"{NAME}_skelett.svg"), "w").write(skelett_bild(X0, Dh, f"{NAME} · Skelett allein · D = {Dh:.0f} px · Mittelweg (Richtung Gewicht {W_RICHTUNG:g})"))
        open(os.path.join(AUS, f"{NAME}_skelett_fest.svg"), "w").write(skelett_bild(Xf, Dh, f"{NAME} · Skelett allein · D = {Dh:.0f} px · Richtung fest wie OSM"))
    erg["je_D"][str(int(Dh))] = r
# Abwägung gleicher Abstand gegen Geografie: Skelett allein je Gewicht der Richtung
erg["gewicht_richtung"] = W_RICHTUNG; erg["abwaegung"] = {}
Xf = loesen(ziele(D_BILD))
for w in (8.0, 4.0, 2.0, 1.0, 0.5):
    Xw = loesen_frei(ziele(D_BILD), Xf, w)
    m = messen(Xw, D_BILD); erg["abwaegung"][str(w)] = {k: m[k] for k in ("abstand_min", "abstand_max", "abstand_gleich", "abschnitte", "richtung_max", "richtung_mittel", "reihenfolge_falsch", "halt_im_block")}
    if w == 0.5: open(os.path.join(AUS, f"{NAME}_skelett_gleich.svg"), "w").write(skelett_bild(Xw, D_BILD, f"{NAME} · Skelett allein · D = {D_BILD:.0f} px · alle Abstände gleich (Richtung sehr weich)"))
m = messen(Xf, D_BILD); erg["abwaegung"]["fest"] = {k: m[k] for k in erg["abwaegung"]["8.0"]}
erg["vorher_osm_test"] = {k: {x: v[x] for x in ("ecken", "s_knicke", "rueckwaerts")} for k, v in json.load(open(os.path.join(AUS, "_osm", f"{NAME}_osm_test.json")))["varianten"].items()}
json.dump(erg, open(os.path.join(AUS, f"{NAME}_naehte.json"), "w"), ensure_ascii=False, indent=1)
for Dh, r in erg["je_D"].items():
    print(f"D={Dh}")
    for k in ("skelett_fest", "skelett", "naht", "ohne_naht"):
        m = r[k]; print(f"  {k:12s} Abstand {m['abstand_min']}–{m['abstand_max']} gleich {m['abstand_gleich']}/{m['abschnitte']} Richtung max {m['richtung_max']}° Ø {m['richtung_mittel']}° "
                        f"zu_kurz {len(m['zu_kurz'])} Blöcke× {len(m['bloecke_beruehren'])} HaltImBlock {len(m['halt_im_block'])} StrDurchBlock {len(m['strang_durch_block'])} Kreuz {len(m['straenge_kreuzen'])} Reihenf {len(m['reihenfolge_falsch'])} "
                        f"Ecken {m.get('ecken')} S {m.get('s_knicke')} rück {m.get('rueckwaerts')}" + (f" Nähte {m['naehte']} durchBlock {m['naehte_durch_block']} gekippt {m['gekippt']} max {m['kippen_max']}°" if k == "naht" else ""))
    for n in r["naht_liste"]: print("   naht", n["strang"], n["px"], n["schraeg"], n["durch_block"], [(x["strang"], x["grad"]) for x in n["gekippt"]])

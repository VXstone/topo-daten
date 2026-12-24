"""GG und HT1–HT5 auf der OSM-ID-Schicht (Schritt ID1c, Daniel 30.11.2026; REGELN Kopf «ID» und «HT»).

Die alten Prüfungen GG (grundpruefung.py) und HT1–HT5 (hauptgleis.py) deuten die Geometrie bzw. legen das Netzmodell auf die
Zeichnung – die Eichung 30.11. (T0b) fand GG 3/20 und HT1–6 6/20 «Fehler» fürs Auge, der Rest waren Zuordnungsfehler der
Prüfung oder deckende Gleise ohne sichtbare Wirkung. Hier liest die Prüfung, welches gezeichnete Gleis welcher OSM-Way ist
(ID-Schicht, osm_ids.lesen), und welche Linien sich im gezeichneten Plan berühren (grundpruefung.lesen):

  GG  Knubbel – nur, was man sieht (Eichung 30.11.: «genau deckend übereinander seh ich nicht … kein Problem, solange es keine
      Knubbel gibt»):
        GGk  Endkappe sticht heraus: ein Gleisende mündet in ein anderes Gleis, liegt aber neben dessen Mitte, so dass die runde
             Kappe über den Rand des anderen Strichs hinausragt (≥ 0,75 px; Olten Ost j57v, Konolfingen tnvp)
        GGv  versetzt aufeinander: zwei Gleise laufen ≥ 8 px parallel mit 0,9 … (wA+wB)/2 px Mittenabstand – der Strich
             wird sichtbar dicker (kein Einlauf an einer Weiche: Abstand über die Strecke etwa gleich)
      nur gemeldet (Text «deckend», nicht in GG): zwei fremde Gleise (Ways ohne gemeinsamen Knoten) ≥ 12 px genau deckend
  HT  an jeder Berührung im Plan (Gleisende mündet in ein Gleis oder ≥ 3 Gleisenden an einem Punkt), mit den Ways beidseits:
        HT1  OSM-Weiche, deren Äste alle gezeichnet sind, ohne Berührung dieser Äste im Plan (Weiche fehlt)
        HT2  Berührung zwischen Ways ohne gemeinsamen OSM-Knoten (Verbindung, die es nicht gibt)
        HT3  Berührung an falscher Stelle: der gemeinsame Knoten ist im Plan > 15 px entfernt gezeichnet
        HT4  Abzweig zur falschen Seite: an der Weiche liegen die zwei Äste im Plan links/rechts vertauscht gegenüber OSM
        HT5  Fahrweg falsch: im Plan führt das einmündende Gleis auf den Ast, der in OSM nicht der Weichenanfang ist
             (Fahrweg je Way-Folge: Ast = Way + Richtung ab der Weiche, im Plan über die nächste gezeichnete OSM-Ellipse)
      HT nur, wo ein Hauptgleis (grün) beteiligt ist (REGELN 0.1).
  GF  nur Bericht (nicht geeicht): zwei gezeichnete Stücke stossen aneinander (Bahnhofplan → Streckengleis), deren Ways in OSM
      nicht geradeaus zusammenhängen – Gleissprung im Plan oder falsch zugeordnetes Streckengleis in der ID-Schicht

  python3 id_topologie.py --alle <plaene-dir> --osm <schweiz_bahn.json.gz> --out <dir>   (je Plan <plan>.json)
  python3 id_topologie.py <plan.svg> --osm <…>                                            (Befunde ausgeben)
"""
import collections, glob, gzip, json, math, os, sys
import numpy as np


def _kx(a, b): return float(a[0] * b[1] - a[1] * b[0])
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import grundpruefung as GP
import osm_ids as OI

GRUEN = "#00862f"
REGELN = ["GGk", "GGv", "HT1", "HT2", "HT3", "HT4", "HT5", "GF"]


# ---------------------------------------------------------------- OSM
def osm_laden(pfad):
    D = json.load(gzip.open(pfad) if pfad.endswith(".gz") else open(pfad))
    E = D["elements"] if isinstance(D, dict) else D
    W, WT, WG, NT = {}, {}, {}, {}
    for e in E:
        if e["type"] == "way":
            W[e["id"]] = e.get("nodes", []); WT[e["id"]] = e.get("tags", {})
            WG[e["id"]] = [(p["lat"], p["lon"]) if p else None for p in e.get("geometry", [])]
        elif e["type"] == "node":
            NT[e["id"]] = e.get("tags", {})
    an = collections.defaultdict(list)                      # Knoten -> [(way, index)]
    for w, ns in W.items():
        for i, n in enumerate(ns): an[n].append((w, i))
    return dict(W=W, WT=WT, WG=WG, NT=NT, an=an)


def _osm_richtung(O, w, i, schritt):
    """Richtung (Ost, Nord) in m ab Knoten-Index i längs Way w in Richtung schritt (±1), über ~35 m."""
    g = O["WG"].get(w) or []
    if not g or i >= len(g) or g[i] is None: return None
    lat0, lon0 = g[i]; c = math.cos(math.radians(lat0))
    xy = lambda p: np.array([(p[1] - lon0) * 111320 * c, (p[0] - lat0) * 110540])
    j, L, q = i, 0.0, np.zeros(2)
    while 0 <= j + schritt < len(g) and g[j + schritt] is not None:
        j += schritt; q = xy(g[j]); L = np.linalg.norm(q)
        if L >= 35: break
    return q / L if L > 0.5 else None


def osm_aeste(O, n):
    """Äste einer Weiche: [(way, schritt, richtung)] – ein Ast je Way-Richtung ab dem Knoten."""
    R = []
    for w, i in O["an"].get(n, []):
        for s in (-1, 1):
            if 0 <= i + s < len(O["W"][w]):
                v = _osm_richtung(O, w, i, s)
                if v is not None: R.append((w, s, v))
    return R


def stamm(aeste):
    """Index des Weichenanfangs: der Ast, der den beiden anderen am meisten entgegen zeigt."""
    if len(aeste) != 3: return None
    best = None
    for k in range(3):
        o = [aeste[m][2] for m in range(3) if m != k]
        s = -(float(aeste[k][2] @ o[0]) + float(aeste[k][2] @ o[1]))
        if best is None or s > best[0]: best = (s, k)
    return best[1]


def _osm_weiter(O, ws):
    """ws und die Ways, auf die man in OSM von ws aus geradeaus weiterfährt (osm_ids.osm_durchgang): das Gleis hinter dem
    Linienende, das unter einer Brücke/durch eine gezeichnete Lücke weiterläuft."""
    erg = set(ws)
    for w in ws:
        for n in O["W"].get(w, []):
            for c, _ in O["an"].get(n, []):
                if c in erg: continue
                wn = {x: O["W"][x] for x in (w, c)}
                ll = {m: g for x in (w, c) for m, g in zip(O["W"][x], O["WG"].get(x) or []) if g}
                if OI.osm_durchgang(wn, ll, w, c) is True: erg.add(c)
    return erg


def _osm_kreuzen(O, wa, wb):
    """TG1 Teil 3 (16.12.2026, Rothrist 453-Unterführung 45838707 unter der 450): kreuzen sich Ways von wa und wb in OSM ohne
    gemeinsamen Knoten (Brücke/Tunnel oder Kreuzung)? Dann ist eine Berührung im Plan die gezeichnete Kreuzung (Lücke mit
    Brückenflügeln, REGELN 2.5), keine Einmündung – Kreuzungen prüfen GS/OK."""
    from shapely.geometry import LineString as _L
    ls = lambda w: _L([(p[1], p[0]) for p in (O["WG"].get(w) or []) if p]) if len([p for p in (O["WG"].get(w) or []) if p]) > 1 else None
    for a in wa:
        la = ls(a)
        if la is None: continue
        for b in wb:
            if set(O["W"].get(a, [])) & set(O["W"].get(b, [])): continue
            lb = ls(b)
            if lb is not None and la.crosses(lb): return True
    return False


def _osm_abstand(O, wa, wb, grenze=60.0):
    """Kürzester Weg im OSM-Gleisnetz (m) von einem Knoten der Ways wa zu einem der Ways wb, bis `grenze`."""
    import heapq
    ziel = {n for w in wb for n in O["W"].get(w, [])}
    def nb(n):
        for w, i in O["an"].get(n, []):
            g = O["WG"].get(w) or []; ns = O["W"][w]
            for j in (i - 1, i + 1):
                if 0 <= j < len(ns) and j < len(g) and i < len(g) and g[i] and g[j]:
                    c = math.cos(math.radians(g[i][0]))
                    yield ns[j], math.hypot((g[j][1] - g[i][1]) * 111320 * c, (g[j][0] - g[i][0]) * 110540)
    start = {n for w in wa for n in O["W"].get(w, [])}
    if start & ziel: return 0.0
    # nur von den Enden der Ways aus (Weichen liegen an Way-Enden oder darauf)
    H = [(0.0, n) for n in start]; heapq.heapify(H); best = {n: 0.0 for n in start}
    while H:
        d, n = heapq.heappop(H)
        if d > grenze: break
        if n in ziel: return d
        for m, l in nb(n):
            if m in start: continue
            d2 = d + l
            if d2 < best.get(m, 1e18) and d2 <= grenze: best[m] = d2; heapq.heappush(H, (d2, m))
    return 1e9


def _nk(O, n):
    """Lage (Ost, Nord in m, grob ab 47°/8°) eines OSM-Knotens"""
    for w, i in O["an"].get(n, []):
        g = O["WG"].get(w) or []
        if i < len(g) and g[i]: return ((g[i][1] - 8.0) * 76000.0, (g[i][0] - 47.0) * 110540.0)
    return None


def fahrbar(O, wa, wb, anker=None, grenze=300.0, knick=45.0):
    """Logische Verbindung (Daniel 7.12.2026, REGELN Kopf «ID»): kommt man in OSM von Way-Menge wa ohne Spitzkehre
    (an jedem Knoten ≤ `knick`° Richtungsänderung) auf einen Way aus wb, innert `grenze` m? Start auf wa nur bis
    `grenze` m (Luftlinie) um den Anker (Weiche, sonst die nächsten Punkte von wa und wb) – zurück auf A und vorwärts auf B
    je bis 300 m, egal über welche und wie viele Weichen. -> gefahrene Meter oder None."""
    import heapq
    wa, wb = set(wa), set(wb)
    xy = {}
    def P(n):
        if n not in xy: xy[n] = _nk(O, n)
        return xy[n]
    na = [n for w in wa for n in O["W"].get(w, []) if P(n)]
    nb = [n for w in wb for n in O["W"].get(w, []) if P(n)]
    if not na or not nb: return None
    if anker is None or not P(anker):
        best = None
        for a in na[::max(1, len(na) // 80)]:
            for b in nb[::max(1, len(nb) // 80)]:
                d = math.dist(P(a), P(b))
                if best is None or d < best[0]: best = (d, a, b)
        ax = ((P(best[1])[0] + P(best[2])[0]) / 2, (P(best[1])[1] + P(best[2])[1]) / 2)
    else: ax = P(anker)
    cosk = math.cos(math.radians(knick))
    H, seen = [], {}
    for w in wa:
        ns = O["W"].get(w, [])
        for i in range(len(ns) - 1):
            for p, n in ((ns[i], ns[i + 1]), (ns[i + 1], ns[i])):
                if P(p) and P(n) and math.dist(P(n), ax) <= grenze and math.dist(P(n), ax) < math.dist(P(p), ax):
                    H.append((0.0, p, n))                # auf A in Richtung Anker fahren (kein Rückweg über A)
    heapq.heapify(H)
    while H:
        d, p, n = heapq.heappop(H)
        if seen.get((p, n), 1e18) <= d: continue
        seen[(p, n)] = d
        u = (P(n)[0] - P(p)[0], P(n)[1] - P(p)[1]); lu = math.hypot(*u)
        for w, i in O["an"].get(n, []):
            ns = O["W"][w]
            for j in (i - 1, i + 1):
                if not 0 <= j < len(ns) or ns[j] == p or not P(ns[j]): continue
                m = ns[j]; v = (P(m)[0] - P(n)[0], P(m)[1] - P(n)[1]); lv = math.hypot(*v)
                if lu > 0.1 and lv > 0.1 and (u[0] * v[0] + u[1] * v[1]) / lu / lv < cosk: continue
                if w in wb: return d
                d2 = d + (0.0 if w in wa and math.dist(P(m), ax) <= grenze else lv)
                if d2 <= grenze and seen.get((n, m), 1e18) > d2: heapq.heappush(H, (d2, n, m))
    return None


def _ways_linie(P, k, t0, reich=60.0, schritt=3.0, seite=0):
    """Alle Ways der ID-Schicht längs der gezeichneten Linie k im Bereich t0 ± reich px (die Linie als ein Gleis);
    seite +1/-1: nur auf dieser Seite von t0."""
    g = P.G[k]; W = set()
    t = t0 if seite > 0 else max(0.0, t0 - reich); ende = t0 if seite < 0 else min(g.length, t0 + reich)
    while t <= ende:
        q = np.array(g.interpolate(t).coords[0]); w_, _ = P.ways_bei(q)
        W |= set(w_); t += schritt
    return W


def _anderer_partner(P, i, j, b, r=3.0):
    """Treffen am Berührpunkt mehrere Linienenden zusammen (Weiche als Knoten gezeichnet): setzt eine andere Linie als j
    die einmündende Linie i gerader fort? Dann führt A im Plan nicht auf j weiter."""
    p = np.asarray(b["p"], float); v = np.asarray(b["v"], float)
    def gerade(k):
        q = np.asarray(P.lin[k]["echt"], float); best = None
        for e, idx in ((q[0], 0), (q[-1], -1)):
            if np.linalg.norm(e - p) <= r:
                d = _richt(q, idx)          # Richtung am Ende, nach aussen
                if d is not None:
                    g = float(-d @ v)       # Fortsetzung: Linie läuft vom Punkt weg in Richtung v
                    best = g if best is None else max(best, g)
        return best
    gj = gerade(j)
    if gj is None: return False             # j läuft durch: klassische Einmündung
    for k in P.baum.query(Point(p).buffer(r)):
        k = int(k)
        if k in (i, j): continue
        gk = gerade(k)
        if gk is not None and gk > gj + 0.2: return True
    return False


def _geradeaus(O, wa, wb, grenze=3000.0):
    """Läuft man von den Enden der Ways wa in OSM geradeaus (an jeder Weiche der am wenigsten abknickende Ast), erreicht
    man innert `grenze` m einen Way aus wb? (Stoss zweier gezeichneter Stücke = dasselbe Gleis, kein Gleissprung)"""
    def xy(w, i):
        g = O["WG"].get(w) or []
        return None if i >= len(g) or g[i] is None else np.array([g[i][1] * 111320 * math.cos(math.radians(g[i][0])), g[i][0] * 110540])
    for w0 in wa:
        ns0 = O["W"].get(w0, [])
        if len(ns0) < 2: continue
        for i0, s0 in ((0, -1), (len(ns0) - 1, 1)):
            w, i, s, L = w0, i0, s0, 0.0
            p_prev = xy(w, i - s); p = xy(w, i)
            if p is None or p_prev is None: continue
            v = p - p_prev; besucht = {w}
            for _ in range(200):
                n = O["W"][w][i]
                cand = []
                for w2, i2 in O["an"].get(n, []):
                    for s2 in (-1, 1):
                        if (w2, s2) == (w, -s) or not (0 <= i2 + s2 < len(O["W"][w2])): continue
                        if w2 == w and i2 == i and s2 == -s: continue
                        q = xy(w2, i2 + s2); q0 = xy(w2, i2)
                        if q is None or q0 is None: continue
                        u = q - q0; nu = np.linalg.norm(u); nv = np.linalg.norm(v)
                        if nu < 1e-6 or nv < 1e-6: continue
                        cand.append((float(u @ v) / nu / nv, w2, i2, s2, nu))
                if not cand: break
                c, w, i, s, l = max(cand)
                if c < 0.5: break
                if w in wb: return True
                besucht.add(w)
                v = xy(w, i + s) - xy(w, i); i += s; L += l
                if L > grenze: break
    return False


# ---------------------------------------------------------------- Plan
class Plan:
    def __init__(self, svg):
        self.D = GP.lesen(svg)
        self.lin = [l for l in self.D["linien"] if len(l["echt"]) > 1 and LineString(l["echt"]).length >= 0.5]
        self.G = [LineString(l["echt"]) for l in self.lin]
        self.baum = STRtree(self.G) if self.G else None
        L, K = OI.lesen(svg)
        self.idl = [l for l in L if l["ways"] and len(l["pts"]) > 1]
        self.idg = [LineString(l["pts"]) for l in self.idl]
        self.idb = STRtree(self.idg) if self.idg else None
        self.K = K
        self.kn = collections.defaultdict(list)
        for k in K: self.kn[k["n"]].append(k)
        self.punkte = [np.asarray(p) for p in self.D["punkte"]]
        self.pfeile = self.D["pfeile"]

    def ways_bei(self, q, v=None, r=3.5):
        """Ways der ID-Linie am Punkt q (≤ r px; mit Richtung v: nur annähernd parallele Stücke)."""
        if self.idb is None: return set(), None
        P = Point(q); best = None
        for j in self.idb.query(P.buffer(r)):
            j = int(j); g = self.idg[j]; d = g.distance(P)
            if d > r: continue
            if v is not None:
                t = g.project(P); a = np.array(g.interpolate(max(t - 3, 0)).coords[0]); b = np.array(g.interpolate(min(t + 3, g.length)).coords[0])
                u = b - a
                if np.linalg.norm(u) > 0.5 and abs(float(u @ v)) / np.linalg.norm(u) < 0.8: continue
            if best is None or d < best[0]: best = (d, j)
        return (self.idl[best[1]]["ways"], self.idl[best[1]]["st"]) if best else (set(), None)

    def gruen(self, i): return self.lin[i]["col"] == GRUEN


def _richt(q, k, nach_aussen=True):
    """Einheitsrichtung am Ende k (0 oder -1) einer Punktfolge, über ~6 px."""
    q = np.asarray(q)
    if k == 0: a, idx = q[0], range(1, len(q))
    else: a, idx = q[-1], range(len(q) - 2, -1, -1)
    for j in idx:
        d = a - q[j]
        if np.linalg.norm(d) >= 6 or j in (0, len(q) - 1): break
    n = np.linalg.norm(d)
    return d / n if n > 1e-6 else None


def beruehrungen(P):
    """Gleisenden, die in ein anderes Gleis münden (Einmündung) oder an einem Punkt mit anderen Enden zusammentreffen."""
    J, enden = [], []
    for i, l in enumerate(P.lin):
        q = l["echt"]
        for k in (0, -1):
            e = np.asarray(q[k]); v = _richt(q, k)
            if v is None: continue
            enden.append((i, k, e, v))
    for i, k, e, v in enden:
        if any(np.linalg.norm(e - p) < 4.5 for p in P.punkte): continue                     # Prellbock
        if any(np.linalg.norm(e - np.asarray(a)) < 7 or np.linalg.norm(e - np.asarray(t)) < 7 for a, t, _ in P.pfeile): continue
        E = Point(e); wA = P.lin[i]["w"]
        for j in P.baum.query(E.buffer(8)):
            j = int(j)
            if j == i: continue
            wB = P.lin[j]["w"]; d = P.G[j].distance(E)
            if d > (wA + wB) / 2 + 0.3: continue
            qb = P.lin[j]["echt"]
            stoss = min(np.linalg.norm(e - np.asarray(qb[0])), np.linalg.norm(e - np.asarray(qb[-1]))) <= 1.5
            t = P.G[j].project(E); p = np.array(P.G[j].interpolate(t).coords[0])
            J.append(dict(a=i, k=k, e=e, v=v, b=j, p=p, t=t, d=d, stoss=stoss, wA=wA, wB=wB))
    return J


def _ohne_kurzstuecke(P, kurz=12.0):
    """Für HT (24.12.2026, Neuchâtel 631669669, Zofingen 2055879903, Olten 635801267/12328327452): Linienstücke unter `kurz` px an
    einer Weiche tragen keinen lesbaren Way. Deckt eine längere Linie das Stück, fällt es weg; sonst wird es mit der Linie
    verschweisst, die es gerade fortsetzt (die längste). -> Kopie des Plans mit neuen Linien."""
    import copy
    lin = [dict(l) for l in P.lin]; weg = set()
    for i in sorted(range(len(lin)), key=lambda i: P.G[i].length):
        q = [tuple(p) for p in lin[i]["echt"]]; g = LineString(q)
        if g.length >= kurz: break
        nb = [int(j) for j in P.baum.query(g.buffer(3)) if int(j) != i and int(j) not in weg]
        if any(P.G[j].length > g.length and P.lin[j]["col"] == lin[i]["col"] and P.G[j].buffer(0.6).covers(g) for j in nb):
            weg.add(i); continue
        best = None
        for j in nb:
            r = [tuple(p) for p in lin[j]["echt"]]
            if lin[j]["col"] != lin[i]["col"] or LineString(r).length < kurz: continue
            for a in (0, -1):
                for b in (0, -1):
                    if math.dist(q[a], r[b]) > 1.5: continue
                    u, v = _richt(q, a), _richt(r, b)
                    if u is None or v is None or float(u @ v) > -0.97: continue
                    L = LineString(r).length
                    if best is None or L > best[0]: best = (L, j, (q if a == -1 else q[::-1]) + (r if b == 0 else r[::-1])[1:])
        if best: lin[best[1]]["echt"] = best[2]; weg.add(i)
    if not weg: return P
    Z = copy.copy(P)
    Z.lin = [l for i, l in enumerate(lin) if i not in weg]; Z.G = [LineString(l["echt"]) for l in Z.lin]; Z.baum = STRtree(Z.G)
    return Z


def _seiten_b(P, j, t, weite=10.0):
    """Punkte und Richtungen auf Linie j beidseits des Parameters t (Richtung weg vom Berührpunkt)."""
    g = P.G[j]; R = []
    p0 = np.array(g.interpolate(t).coords[0])
    for s in (-1, 1):
        t2 = t + s * weite
        if t2 < 0 or t2 > g.length:
            t2 = 0.0 if s < 0 else g.length
            if abs(t2 - t) < 2: R.append(None); continue
        q = np.array(g.interpolate(t2).coords[0]); u = q - p0; n = np.linalg.norm(u)
        R.append((q, u / n, s) if n > 1e-6 else None)
    return R


def _ellipse_seite(P, j, t, st, way, n_idx, O, reach=400.0):
    """Auf welcher Seite (±1 längs Linie j ab t) liegt im Plan ein gezeichneter Knoten von `way`, und ist er in OSM vor oder
    nach dem Weichenknoten (Index n_idx)? Rückgabe {seite_im_plan: schritt_in_osm} (nur eindeutige)."""
    g = P.G[j]; ns = O["W"].get(way, []); R = {}
    for m, ks in P.kn.items():
        if m not in ns: continue
        im = ns.index(m)
        if im == n_idx: continue
        for k in ks:
            if (k["st"] or None) != (st or None): continue
            pt = Point(k["x"], k["y"])
            if g.distance(pt) > 4: continue
            tm = g.project(pt)
            if abs(tm - t) < 2 or abs(tm - t) > reach: continue
            R.setdefault(1 if tm > t else -1, set()).add(1 if im > n_idx else -1)
    return {s: next(iter(v)) for s, v in R.items() if len(v) == 1}


def pruefen(svg, O):
    P = Plan(svg)
    bef = []
    if P.baum is None or P.idb is None: return bef, P
    J = beruehrungen(P)
    gesehen = set()
    def add(regel, q, text, **kw):
        key = (regel, round(q[0] / 5), round(q[1] / 5))
        if key in gesehen: return
        gesehen.add(key); bef.append(dict(regel=regel, x=round(float(q[0]), 1), y=round(float(q[1]), 1), text=text, **kw))

    # ---- GGk Endkappe sticht heraus: Teil der runden Kappe eines Gleisendes, das ein anderes Gleis berührt, liegt weder
    #      auf dem eigenen Strich noch auf einem anderen gezeichneten Gleis (sichtbarer Knubbel)
    enden_k = {}
    for b in J: enden_k.setdefault((b["a"], b["k"]), []).append(b)
    for (i, k), bs in enden_k.items():
        if any(b["stoss"] for b in bs): continue        # Gelenk zweier Stücke: Kappe liegt auf dem Folgestück
        e = bs[0]["e"]; wA = bs[0]["wA"]
        if all(b["wB"] < wA - 0.3 for b in bs): continue   # Dickenwechsel (dickes Gleis endet an dünnerem) zulässig, REGELN 1.6 (Daniel 17.12.)
        disc = Point(e).buffer(wA / 2, 32)
        body = P.G[i].buffer(wA / 2, cap_style=2)
        andere = [P.G[j].buffer(P.lin[j]["w"] / 2, 16) for j in (int(x) for x in P.baum.query(Point(e).buffer(wA + 8))) if j != i]
        frei = disc.difference(body)
        for g in andere: frei = frei.difference(g)
        if frei.is_empty or frei.area < 0.12 * disc.area: continue
        tief = max(Point(e).distance(Point(c)) for c in (frei.exterior.coords if frei.geom_type == "Polygon" else
                                                          [c for g in frei.geoms for c in g.exterior.coords]))
        if tief < wA / 2 - 0.05: continue
        add("GGk", e, f"Knubbel: Gleisende sticht {frei.area:.1f} px² neben dem Gleis heraus, in das es mündet")

    # ---- GGv versetzt aufeinander / deckend fremd (nur Text)
    for i, gi in enumerate(P.G):
        for j in P.baum.query(gi.buffer(4)):
            j = int(j)
            if j <= i: continue
            gj = P.G[j]; lim = (P.lin[i]["w"] + P.lin[j]["w"]) / 2
            L = gi.length; n = int(L) + 1
            if n < 8: continue
            ts = np.linspace(0, L, n); d = np.array([gj.distance(gi.interpolate(t)) for t in ts])
            nah = d <= lim - 0.3
            if not nah.any(): continue
            # zusammenhängende Läufe
            z = np.flatnonzero(np.diff(np.r_[0, nah.astype(int), 0]))
            for a_, e_ in zip(z[::2], z[1::2]):
                lauf = ts[e_ - 1] - ts[a_]
                if lauf < 8: continue
                dd = d[a_:e_]; mid = np.array(gi.interpolate(ts[(a_ + e_) // 2]).coords[0])
                if np.median(dd) >= 0.9 and dd.max() - dd.min() <= 1.2 and dd.min() >= 0.6:
                    add("GGv", mid, f"Knubbel: zwei Gleise {lauf:.0f} px versetzt aufeinander ({np.median(dd):.1f} px)")
                elif np.median(dd) < 0.6 and lauf >= 12:
                    wa, _ = P.ways_bei(mid); wb, _ = P.ways_bei(np.array(gj.interpolate(gj.project(Point(mid))).coords[0]))
                    if wa and wb and not (wa & wb):
                        na = set().union(*[set(O["W"].get(w, [])) for w in wa]); nb = set().union(*[set(O["W"].get(w, [])) for w in wb])
                        if not (na & nb):
                            bef.append(dict(regel="GGd", x=round(float(mid[0]), 1), y=round(float(mid[1]), 1),
                                            text=f"deckend: fremde Gleise {lauf:.0f} px aufeinander (Way {'/'.join(map(str, sorted(wa)))} × {'/'.join(map(str, sorted(wb)))})"))

    # ---- HT an Berührungen
    P = _ohne_kurzstuecke(P); J = beruehrungen(P)
    paare = set()                                      # (frozenset ways A, frozenset ways B, knoten) für HT1
    for b in J:
        i, j = b["a"], b["b"]
        if not (P.gruen(i) or P.gruen(j)): continue
        # Ways der einmündenden Linie: Mehrheit über 4 … 18 px zurück (7.12.: an der Weiche ist die ID-Schicht unscharf,
        # Neuchâtel 416783508 las 4 px vor dem Ende den Nachbarast)
        zaehl_a = collections.Counter(); sta = None; ga_ = P.G[i]; te = ga_.project(Point(b["e"]))
        for dist in (4, 6, 9, 12, 15, 18):
            t2 = te - dist if te > ga_.length / 2 else te + dist
            if t2 < 0 or t2 > ga_.length: break
            w_, st2 = P.ways_bei(np.array(ga_.interpolate(t2).coords[0]), b["v"])
            if w_: zaehl_a[frozenset(w_)] += 1; sta = sta or st2
        wa = set(zaehl_a.most_common(1)[0][0]) if zaehl_a else set()
        # kurze Verbindung zwischen zwei gezeichneten Weichen, die in OSM genau ein Way verbindet: das ist A (24.12.2026, Cornaux
        # 184653995: die Schicht las auf der Schräge das Nachbargleis)
        z_ab = None
        if 16 <= ga_.length <= 40:                       # kürzer: nur die Rundung einer anderen Linie
            nn = [{n_ for n_, ks_ in P.kn.items() for k_ in ks_ if (k_["st"] or None) == (sta or None)
                   and math.hypot(k_["x"] - c_[0], k_["y"] - c_[1]) <= 8} for c_ in (ga_.coords[0], ga_.coords[-1])]
            zw = {w for n0 in nn[0] for n1 in nn[1] if n0 != n1 for w in {w_ for w_, _ in O["an"].get(n0, [])} & {w_ for w_, _ in O["an"].get(n1, [])}
                  if (O["WT"].get(w) or {}).get("service") in ("crossover", "siding")}
            if len(zw) == 1: z_ab = zw; wa = set(zw)
        S = _seiten_b(P, j, b["t"])
        wbs = []
        for s in S:
            if s is None: wbs.append((set(), None)); continue
            # Ways der Seite: Mehrheit über 6 … 18 px ab dem Berührpunkt (an der Weiche selbst ist die Schicht unscharf)
            g_ = P.G[j]; zaehl = collections.Counter(); st_ = None
            for dist in (6, 9, 12, 15, 18):
                t2 = b["t"] + s[2] * dist
                if t2 < 0 or t2 > g_.length: break
                q2 = np.array(g_.interpolate(t2).coords[0])
                w_, st2 = P.ways_bei(q2, s[1])
                if w_: zaehl[frozenset(w_)] += 1; st_ = st_ or st2
            wbs.append((set(zaehl.most_common(1)[0][0]) if zaehl else set(), st_))
        if z_ab: wbs = [(w - z_ab, st_) for w, st_ in wbs]
        wb = set().union(*[w for w, _ in wbs])
        if not wa or not wb: continue
        hand = False
        if wa & wb:
            continue                                    # dasselbe Gleis (Stück einer Linie, Handlinie)
        na = {n: w for w in wa for n in O["W"].get(w, [])}
        gem = [n for w in wb for n in O["W"].get(w, []) if n in na]
        if not gem:
            ab = _osm_abstand(O, wa, wb, grenze=2000)
            if ab <= 60: continue                       # über ein kurzes, nicht eigens gezeichnetes Stück verbunden
            if not b["stoss"]:                          # Gelenk eines durchlaufenden Gleises, keine Einmündung (24.12.2026)
                eb = min(b["t"], P.G[j].length - b["t"]); sj = next((s_ for s_ in S if s_ is not None and float(s_[1] @ b["v"]) > 0.97), None)
                if (eb <= 5 and sj is not None and P.lin[i]["col"] == P.lin[j]["col"]) or _anderer_partner(P, i, j, b, r=5.0): continue
            if not b["stoss"]:                          # logische Verbindung (7.12.): ganze gezeichnete Linien, ≤ 300 m fahrbar
                ga = P.G[i]; ta = ga.project(Point(b["e"]))
                la_ = _ways_linie(P, i, ta) or wa; lb_ = _ways_linie(P, j, b["t"]) or wb
                if fahrbar(O, la_, lb_ - la_ or wb) is not None: continue
            # A hängt am selben Gleis wie B, nur weiter vorn (Aarburg 195005892 am 451er-Gleis, 478 m): die Schicht nennt auf dem langen
            # Gleis den Nachbarway – geradeaus ab B kommt man an das Ende von A (24.12.2026)
            enden_a = {w2 for w in wa for n_ in (O["W"].get(w) or [None])[::max(1, len(O["W"].get(w) or [1]) - 1)] for w2, _ in O["an"].get(n_, [])} - wa
            if not b["stoss"] and enden_a and _geradeaus(O, wb, enden_a, grenze=600.0): continue
            if b["stoss"] and _geradeaus(O, wa, wb): continue   # zwei Stücke desselben Gleises (Bahnhofplan → Strecke)
            if not b["stoss"] and _osm_kreuzen(O, _osm_weiter(O, wa | (_ways_linie(P, i, P.G[i].project(Point(b["e"]))) or set())), wb):
                continue                                # gezeichnete Kreuzung (Niveautrennung), keine Einmündung (TG1 Teil 3)
            art = "Stoss" if b["stoss"] else "Einmündung"
            add("GF" if b["stoss"] else "HT2", b["p"], f"{art} ohne OSM-Verbindung: Way {'/'.join(map(str, sorted(wa)))} × {'/'.join(map(str, sorted(wb)))}"
                               f" ({'nicht verbunden' if ab > 2000 else f'in OSM erst über {ab:.0f} m verbunden'})",
                ways=sorted(wa | wb), stoss=bool(b["stoss"]), osm_m=None if ab > 2000 else round(ab)); continue
        # gemeinsamer Knoten: Ort im Plan
        lage = [k for n in gem for k in P.kn.get(n, []) if (k["st"] or None) == (sta or None)]
        if lage and min(math.hypot(k["x"] - b["p"][0], k["y"] - b["p"][1]) for k in lage) > 15:
            fremd = [k for ks in P.kn.values() for k in ks if k["t"] == "switch" and math.hypot(k["x"] - b["p"][0], k["y"] - b["p"][1]) <= 8 and k["n"] not in gem]
            if fremd:
                if fahrbar(O, wa, wb, anker=gem[0]) is not None: continue   # logisch verbunden, nur andere Weiche (7.12.)
                add("HT3", b["p"], f"Gleis an falscher Weiche: Way {'/'.join(map(str, sorted(wa)))} hängt im Plan an Weiche {fremd[0]['n']}, "
                                   f"in OSM an {gem[0]}", ways=sorted(wa | wb), weichen=[gem[0], fremd[0]["n"]])
                continue
        # TG1 Teil 3 (16.12.2026, Läufelfingen 181150964 × 57042500 mit zwei gemeinsamen Knoten): Weiche = der gemeinsame Knoten,
        # der im Plan am Berührpunkt gezeichnet ist (nicht der erste aus der Liste)
        def _d_kn(n_):
            ks_ = [k for k in P.kn.get(n_, []) if (k["st"] or None) == (sta or None)]
            return min((math.hypot(k["x"] - b["p"][0], k["y"] - b["p"][1]) for k in ks_), default=1e9)
        n = min(dict.fromkeys(gem), key=_d_kn) if len(set(gem)) > 1 else gem[0]; paare.add(n)
        if b["stoss"]: continue
        # Seitenways neu ab der gezeichneten Weiche n: liegt sie auf B neben dem Berührpunkt (Ausrundung), zählt erst, was
        # hinter ihr liegt (Olten 635800808: Einmündung 18 px vor der Ellipse)
        tn = None
        for k_ in P.kn.get(n, []):
            if (k_["st"] or None) == (sta or None) and P.G[j].distance(Point(k_["x"], k_["y"])) <= 4:
                tn = P.G[j].project(Point(k_["x"], k_["y"]))
        if tn is not None and abs(tn - b["t"]) > 3:
            wbs = []
            for s in S:
                if s is None: wbs.append((set(), None)); continue
                ab0 = max(0.0, (tn - b["t"]) * s[2]); g_ = P.G[j]; zaehl = collections.Counter(); st_ = None
                for dist in (6, 9, 12, 15, 18):
                    t2 = b["t"] + s[2] * (ab0 + dist)
                    if t2 < 0 or t2 > g_.length: break
                    w_, st2 = P.ways_bei(np.array(g_.interpolate(t2).coords[0]), s[1])
                    if w_: zaehl[frozenset(w_)] += 1; st_ = st_ or st2
                wbs.append((set(zaehl.most_common(1)[0][0]) if zaehl else set(), st_))
        # ---- Fahrweg (HT5) und Seite (HT4) an der Weiche n
        A = osm_aeste(O, n)
        k0 = stamm(A)
        if k0 is None: continue
        if len(wa & {w for w, _, _ in A}) > 1: continue     # A trägt zwei Äste derselben Weiche (kurzes Rundungsstück einer Handlinie): unlesbar
        wa1 = next(iter(wa & set(w for w, _, _ in A)), None)
        if wa1 is None: continue
        ast_a = [k for k, (w, s, _) in enumerate(A) if w == wa1]
        if len(ast_a) != 1: continue                     # A läuft in OSM durch die Weiche: unklar
        ast_a = ast_a[0]
        # Plan: Seite von B, auf die A weiterführt (Tangente gleichgerichtet)
        weiter = None
        for (s, (wbx, _)) in zip(S, wbs):
            if s is None: continue
            if float(-b["v"] @ s[1]) < -0.2: pass
            if float(b["v"] @ s[1]) > 0.2: weiter = (s, wbx)
        if weiter is None: continue
        s, wbx = weiter
        # welcher OSM-Ast ist diese Plan-Seite?
        kand = [k for k, (w, st_, _) in enumerate(A) if w in wbx and k != ast_a]
        if len(kand) > 1:
            way = A[kand[0]][0]; idx = O["W"][way].index(n)
            m = _ellipse_seite(P, j, b["t"], sta, way, idx, O)
            if s[2] in m: kand = [k for k in kand if A[k][1] == m[s[2]]]
            else: kand = []
        if len(kand) != 1: continue
        ast_b = kand[0]
        if ast_a != k0 and ast_b != k0 and _anderer_partner(P, i, j, b):
            continue                                     # Knoten aus ≥ 3 Linienenden: A läuft im Plan auf einer anderen Linie weiter (7.12.)
        wb_ = A[ast_b][0]; ns_b = O["W"].get(wb_, [])
        if ast_a != k0 and ast_b != k0 and ns_b and n in (ns_b[0], ns_b[-1]) \
                and sum(1 for w_, _ in wbs if wb_ in w_) >= 2:
            continue                                     # ID-Schicht verschmiert: B endet an der Weiche, steht im Plan aber beidseits (7.12.)
        if ast_a != k0 and ast_b != k0:
            if fahrbar(O, {wa1}, {A[ast_b][0]}, anker=n) is not None: continue   # über Nachbarweichen fahrbar (7.12.)
            # ganze Linien statt Ways an der Weiche (7.12., Messlatte abgenommene Bahnhöfe): A = Linie i bis 60 px zurück,
            # B = Linie j bis 60 px auf der «weiter»-Seite; an der Weiche ist die ID-Schicht unscharf
            ga_ = P.G[i]; ta_ = ga_.project(Point(b["e"]))
            la_ = _ways_linie(P, i, ta_, seite=-1 if ta_ > ga_.length / 2 else 1) or {wa1}
            zur_ = [ga_.interpolate(ta_ - d_ if ta_ > ga_.length / 2 else ta_ + d_).coords[0] for d_ in (9, 12, 15) if ga_.length > d_]
            if any(wb_ in P.ways_bei(np.array(q_))[0] for q_ in zur_): continue                      # B steht auch auf A: Schicht am Planrand hinter der Weiche verschmiert (Müntschemier 29383771)
            lb_ = _ways_linie(P, j, b["t"], seite=s[2]) - la_
            if lb_ and fahrbar(O, la_, lb_, anker=n) is not None: continue
            add("HT5", b["p"], f"Fahrweg falsch an Weiche {n}: im Plan führt Way {wa1} auf Way {A[ast_b][0]} weiter, "
                               f"in OSM ist der Weichenanfang Way {A[k0][0]}", weichen=[n], ways=sorted(wa | wb))
            continue
        # Seite: Blick vom Weichenanfang auf die zwei anderen Äste – links/rechts wie in OSM?
        if ast_a == k0: continue                        # A ist der Weichenanfang: Seite über B nicht eindeutig
        anderer = [k for k in range(3) if k not in (k0, ast_a)][0]
        so, la, lb = A[k0][2], A[ast_a][2], A[anderer][2]
        osm_x = _kx(la, lb)                 # Nord oben
        # Plan (y nach unten): Ast A = Richtung in A hinein, anderer Ast = Gegenseite von s auf B
        # Richtungen über 15 px, nicht am Berührpunkt: dort läuft die Ausrundung noch mit (24.12.2026, Zofingen 2055859622, Olten 635804013)
        pa = -b["v"]; pb = -s[1]; ga_ = P.G[i]; te = ga_.project(Point(b["e"]))
        q_ = np.array(ga_.interpolate(max(te - 15, 0) if te > ga_.length / 2 else min(te + 15, ga_.length)).coords[0]) - np.asarray(b["p"], float)
        if np.linalg.norm(q_) > 3: pa = q_ / np.linalg.norm(q_)
        for o_ in _seiten_b(P, j, b["t"], 15.0):
            if o_ is not None and o_[2] == -s[2]: pb = o_[1]
        plan_x = -_kx(pa, pb)
        if abs(osm_x) > 0.05 and abs(plan_x) > 0.05 and (osm_x > 0) != (plan_x > 0):
            add("HT4", b["p"], f"Abzweig zur falschen Seite an Weiche {n}: Way {wa1} liegt im Plan auf der anderen Seite als in OSM",
                weichen=[n], ways=sorted(wa | wb))

    # ---- HT1 Weiche, deren Äste alle gezeichnet sind, ohne Berührung im Plan
    gez = collections.defaultdict(set)               # way -> st
    for l in P.idl:
        for w in l["ways"]: gez[w].add(l["st"])
    # 24.12.2026 (Olten 635801508/2068970968/2696673789/635800896, Handlinien): die Weiche ist gezeichnet, nur neben ihrer Ellipse –
    # a) ihr Verbindungsgleis steht als eigene Schräge im Plan (ID-Schicht nennt genau diesen Way) und mündet ein, oder
    # b) die Ellipse liegt auf der Linie, die ≤ 60 px weiter abzweigt, und deren Schräge trägt zwei Äste der Weiche
    schraeg = []
    for l, g in zip(P.idl, P.idg):
        d_ = np.abs(np.asarray(l["pts"][-1], float) - np.asarray(l["pts"][0], float)); m_ = g.interpolate(0.5, normalized=True)
        if min(d_) < 5: continue
        for J_ in J:
            if P.G[J_["a"]].distance(m_) <= 2: schraeg.append((set(l["ways"]), J_, g))
    def _verbindung_da(k, ws):
        for w_, J_, g_ in schraeg:
            if len(w_) == 1 and w_ <= ws and (O["WT"].get(next(iter(w_))) or {}).get("service") in ("crossover", "siding"): return True
            if len(w_ & ws) >= 2 and P.G[J_["a"]].distance(Point(k["x"], k["y"])) <= 3 and g_.distance(Point(k["x"], k["y"])) <= 40 \
                    and math.hypot(J_["p"][0] - k["x"], J_["p"][1] - k["y"]) <= 60: return True
        return False
    for n, ks in P.kn.items():
        if (O["NT"].get(n) or {}).get("railway") != "switch" or n in paare: continue
        A = osm_aeste(O, n)
        ws = {w for w, _, _ in A}
        if len(A) != 3 or not all(w in gez for w in ws): continue
        for k in ks:
            if not all(k["st"] in gez[w] for w in ws): continue
            # ist die Weiche im Plan als Berührung da? (Linien der Äste berühren sich ≤ 6 px um die Ellipse)
            if not any(P.G[int(i)].distance(Point(k["x"], k["y"])) <= 3 for i in P.baum.query(Point(k["x"], k["y"]).buffer(3))):
                continue                                # Weiche nicht auf einem gezeichneten Gleis: Lage unbekannt
            nahe = [J_ for J_ in J if math.hypot(J_["p"][0] - k["x"], J_["p"][1] - k["y"]) <= 25]
            if nahe or _verbindung_da(k, ws): continue
            gr = any(P.gruen(int(i)) for i in P.baum.query(Point(k["x"], k["y"]).buffer(4)))
            if gr:
                add("HT1", (k["x"], k["y"]), f"OSM-Weiche {n}: alle Äste gezeichnet, im Plan keine Abzweigung", weichen=[n])
    return bef, P


def alle(plaene, O, out):
    os.makedirs(out, exist_ok=True); summe = collections.Counter()
    for f in sorted(glob.glob(os.path.join(plaene, "*.svg"))):
        svg = open(f).read()
        if 'class="osm-ids"' not in svg or f.endswith(("schalter_inventur.svg", "pruefstand.svg")): continue
        plan = os.path.basename(f)[:-4]
        try: b, _ = pruefen(svg, O)
        except Exception as ex:
            print(f"{plan}: FEHLER {ex}"); continue
        summe.update(x["regel"] for x in b)
        json.dump(dict(plan=plan, befunde=b), open(os.path.join(out, plan + ".json"), "w"), ensure_ascii=False, indent=1)
        c = collections.Counter(x["regel"] for x in b)
        print(f"{plan:28s} " + "  ".join(f"{r} {c.get(r, 0)}" for r in REGELN + ["GGd"]))
    print("ID-GG/HT gesamt:", dict(summe))


if __name__ == "__main__":
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    O = osm_laden(arg("--osm"))
    if "--alle" in sys.argv: alle(arg("--alle"), O, arg("--out"))
    else:
        b, _ = pruefen(open(sys.argv[1]).read(), O)
        for x in b: print(x["regel"], x["x"], x["y"], x["text"])

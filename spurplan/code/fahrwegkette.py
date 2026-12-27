"""Fahrwege statt Weichenort (Daniel 27.12.2026, Olten: «kann es sein, dass es zu eng eingegrenzt keine Weiche findet und wenn alle
drei zusammen betrachtet werden, es über die Pfade stimmt? … nicht einzelne Weiche, Ketten von Fahrwegen»). REGELN Kopf «HT».

Findet eine Prüfung eine OSM-Weiche im Plan nicht an ihrer Stelle, entscheidet der Vergleich der Fahrwege durch die Umgebung:
von der Weiche aus wird jeder Arm in OSM verfolgt, bis das Gleis im Plan sicher liegt. Die Weiche gilt als gezeichnet, wenn alle
Fahrwege (ohne Richtungswechsel) über sie auch auf den gezeichneten Linien bestehen UND ohne sie in OSM eine Verbindung fehlte
(sonst sagt der Vergleich nichts über diese Weiche aus). Sonst bleibt der Befund stehen; er nennt dann die fehlenden Verbindungen, soweit
sie bestimmbar sind.
"""
import collections, itertools, math, os, re, sys
import xml.etree.ElementTree as ET
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osm_abgleich as OA

SCHRITT = 0.5                                             # Abstand der Punkte auf den gezeichneten Linien (px)
KONTAKT, WINKEL = 0.8, math.cos(math.radians(25))         # Übergang auf eine andere Linie: Berührung und fast gleiche Richtung
WEITEN = (15, 30, 45, 60, 80, 100, 125, 150, 180, 220, 260, 320, 400)   # Vergleichsstellen: Abstand von der Weiche (px)
QUER, LANG = 1.5, 8.0                                     # OSM-Gleis liegt auf einem gezeichneten Gleis: Abstand, Länge (px)


class Zeichnung:
    """Gezeichnete Gleise als Punktfolgen (auch die kurzen Bögen einer DKW, ohne die blassen Klammern)"""
    def __init__(self, svg_text):
        root = ET.fromstring(re.sub(r'\sxmlns="[^"]+"', "", svg_text, count=1)); L = []

        def walk(el, st, M):
            if el.get("class") in ("befund", "osm-ids"): return
            st = dict(st); M = M @ OA.mat(el.get("transform"))
            for k in ("stroke", "stroke-width", "fill", "stroke-opacity"):
                if el.get(k) is not None: st[k] = el.get(k)
            if el.tag.split("}")[-1] == "path" and el.get("d") and not el.get("data-pfeil") and st.get("stroke") in OA.TRACK \
                    and 1.3 <= float(st.get("stroke-width", "1") or 1) <= 4.5 and st.get("fill", "none") == "none" \
                    and float(st.get("stroke-opacity", "1")) >= 0.9:
                for sp in OA._teilpfade(el.get("d")):
                    L.append(np.array([(M @ np.array([x, y, 1.0]))[:2] for x, y in sp]))
            for ch in el: walk(ch, st, M)
        walk(root, {}, np.eye(3))
        X, H, self.erste, self.letzte = [], [], set(), set()
        for p in L:
            p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]]
            if len(p) < 2: continue
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            t = np.linspace(0, s[-1], max(2, int(math.ceil(s[-1] / SCHRITT)) + 1))
            q = np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]
            h = np.gradient(q, axis=0); n = np.linalg.norm(h, axis=1); n[n < 1e-9] = 1
            self.erste.add(len(X)); X.extend(q); H.extend(h / n[:, None]); self.letzte.add(len(X) - 1)
        self.X, self.H = np.array(X), np.array(H)
        self.baum = cKDTree(self.X) if len(X) else None

    def achse(self, p):
        """Richtung des Gleises an der Stelle p (Fahrtrichtung der Betrachtung), None ohne Gleis"""
        if self.baum is None: return None
        d, i = self.baum.query(p)
        return self.H[i] if d <= 6 else None

    def weiter(self, z):
        i, r = z
        if not (i in self.letzte if r > 0 else i in self.erste): yield i + r, r
        for k in self.baum.query_ball_point(self.X[i], KONTAKT):
            c = float(self.H[i] @ self.H[k]) * r
            # nie rückwärts auf die andere Linie: sonst kriecht die Suche gegen die Fahrrichtung
            if abs(c) > WINKEL and float((self.X[k] - self.X[i]) @ self.H[i]) * r > -1e-3: yield k, 1 if c > 0 else -1


def _suche(start, weiter):
    seen, stack = set(start), list(start)
    while stack:
        for t in weiter(stack.pop()):
            if t not in seen: seen.add(t); stack.append(t)
    return seen


def kette(Z, lage, n, W, K, T, ways_an):
    """Fahrwege um die Weiche n. Z: Zeichnung, lage: {Knoten: (x, y) im Plan}, W: Way -> Knoten, K: Knoten -> (lat, lon),
    T: Knoten -> Tags, ways_an: Knoten -> gezeichnete Ways. Rückgabe (True, []) = gezeichnet, (False, [fehlende Fahrwege]) = nicht
    gezeichnet oder nicht entscheidbar (leere Liste)"""
    p0 = np.array(lage[n], float); u = Z.achse(p0)
    if u is None: return False, []
    v = np.array([-u[1], u[0]]); lat0 = K[n][0]
    uv = lambda p: (float((np.asarray(p, float) - p0) @ u), float((np.asarray(p, float) - p0) @ v))
    xy = lambda m: np.array([K[m][1] * 111320 * math.cos(math.radians(lat0)), K[m][0] * 110540])
    nachbarn = collections.defaultdict(set); way = {}

    # OSM in der Umgebung: von der Weiche aus, soweit die Knoten im Plan nicht weiter als die weitesten Querschnitte liegen
    rand = max(WEITEN) + 60; offen, da = [n], {n}
    while offen:
        a = offen.pop()
        for w in ways_an.get(a, ()):
            nd = W[w]
            for i, m in enumerate(nd):
                if m != a: continue
                for j in (i - 1, i + 1):
                    if 0 <= j < len(nd) and nd[j] in K:
                        b = nd[j]; nachbarn[a].add(b); nachbarn[b].add(a); way[a, b] = way[b, a] = w
                        if b not in da and (b not in lage or abs(uv(lage[b])[0]) < rand): da.add(b); offen.append(b)

    def gerade(a, m, b):
        p, q = xy(m) - xy(a), xy(b) - xy(m); l = np.linalg.norm(p) * np.linalg.norm(q)
        return float(p @ q) / l if l > 0 else -1.0

    def weiter_osm(z, ohne=frozenset(), im=lambda m: True):
        a, m = z; c = [b for b in nachbarn[m] if b != a and gerade(a, m, b) > 0.8]
        if T.get(m, {}).get("railway") == "railway_crossing" and len(nachbarn[m]) > 2 and c: c = [max(c, key=lambda b: gerade(a, m, b))]
        for b in c:
            if m == n and frozenset((a, b)) in ohne: continue
            if im(b): yield m, b

    arme = sorted(nachbarn[n])
    if len(arme) != 3: return False, []
    wege = [frozenset(p) for p in itertools.combinations(arme, 2) if gerade(p[0], n, p[1]) > 0.8]
    if len(wege) != 2: return False, []

    U, V = (Z.X - p0) @ u, (Z.X - p0) @ v

    def anker(a, b, r):
        """Plan-Zustände (Fahrt von a nach b), wenn das OSM-Stück a–b ≥ r px von der Weiche weg auf einem gezeichneten Gleis liegt"""
        if a not in lage or b not in lage: return None
        p, q = np.array(lage[a], float), np.array(lage[b], float); l = np.linalg.norm(q - p)
        if l < LANG: return None
        for t in np.arange(LANG / 2, l - LANG / 2 + 0.1, 2.0):
            m = p + (q - p) * t / l
            if np.linalg.norm(m - p0) < r: continue
            P = {(int(i), 1 if Z.H[i] @ (q - p) > 0 else -1) for i in Z.baum.query_ball_point(m, QUER) if abs(Z.H[i] @ (q - p)) / l > 0.98}
            if P: return P
        return None

    def strecken(b, r):
        """Gleise, die von der Weiche über den Arm b ohne Richtungswechsel erreicht werden: {(a, b): (Plan-Zustände, ...)}"""
        offen, seen, aus = [((n, b), n)], set(), {}
        while offen:
            (a, m), k = offen.pop()
            if (a, m, k) in seen or len(seen) > 4000: continue
            seen.add((a, m, k))
            if m in lage:                                  # Stück zwischen zwei Knoten mit Planlage fertig
                P = anker(k, m, r)
                if P: aus[a, m] = P; continue
                k = m
            offen += [(z, k) for z in weiter_osm((a, m))]
        return aus

    fehl = []
    for r in WEITEN:
        A = {b: strecken(b, r) for b in arme}
        if not all(A.values()): continue
        # Bereich im Plan: so weit, wie die Anker reichen
        ui = [U[i] for B in A.values() for P in B.values() for i, _ in P]; lo, hi = min(ui) - 5, max(ui) + 5
        ziele = {m for B in A.values() for z in B for m in z}
        drin = lambda m: m not in lage or m in ziele or lo - 5 <= uv(lage[m])[0] <= hi + 5
        f, gilt = set(), False
        for w in wege:
            b, c = sorted(w); noetig = False
            for z, P in A[b].items():
                start = (z[1], z[0]); E = _suche([start], lambda s_: weiter_osm(s_, {w}, drin))      # OSM ohne diesen Weg
                D = _suche([(i, -s_) for i, s_ in P], lambda s_: (t for t in Z.weiter(s_) if lo <= U[t[0]] <= hi))
                for y, Q in A[c].items():
                    noetig |= y not in E
                    if not D & Q: f.add((way[z], way[y]))
            gilt |= noetig
        if not gilt: continue                              # Verbindung besteht in OSM auch ohne die Weiche: nicht aussagekräftig
        if not f: return True, []
        if not fehl or len(f) < len(fehl): fehl = sorted(f)
    return False, fehl


def text(fehl, WT):
    """Fehlende Fahrwege als Zusatz zum Befund, von Gleis zu Gleis"""
    if not fehl: return ""
    nm = lambda w: f"Gl. {WT[w]['railway:track_ref']}" if WT.get(w, {}).get("railway:track_ref") else f"Way {w}"
    P = sorted({tuple(sorted((nm(a), nm(b)))) for a, b in fehl})
    return "; fehlende Fahrwege: " + ", ".join(f"{a} ↔ {b}" for a, b in P[:6]) + (f" (+{len(P) - 6})" if len(P) > 6 else "")

"""Gleisfächer entwirren (REGELN 2.4, Schritt BB1, 26.12.2026, Basel West/Bern).

In grossen Bahnhofköpfen liegen viele lange Schrägen dicht beieinander. Jede für sich ist richtig gelegt, zusammen kreuzen sie sich
aber an Stellen, an denen sich die Gleise in OSM nicht kreuzen. Dieses Modul kennt die fertig gelegten Gleise (Ebene je Gleis, Ebene und
x je Weiche, Fuss je Schräge), zählt die Kreuzungen ohne OSM-Grund und verschiebt Ebenen, Weichen und Schrägen Schritt für Schritt so,
dass sie verschwinden. Jeder Schritt nimmt die Änderung, die am meisten bringt. Bewertet wird in der Rangfolge der Grundsätze: zuerst
Kreuzung, loses Ende und Gleis auf Gleis, dann Platz für die 60°-Schräge, Abstand und zuletzt die Ruhe des Bildes.

spurplan_schema.py ruft entwirren() nur auf, wenn das Modell eine solche Kreuzung findet, und übernimmt das Ergebnis nur, wenn es
weniger davon hat. Haupt- und Perrongleise behalten ihre Ebene.
"""
import collections, math, multiprocessing, random
import numpy as np

KREUZ, DECK, LOSE, UMKEHR = 25.0, 16.0, 25.0, 60.0      # Kosten: Kreuzung/Berührung, Gleis auf Gleis, loses Ende, rückwärts laufende Linie
KOPF = 250.0


def _schnitt(p, q, r, t):
    ax, ay, bx, by = q[0] - p[0], q[1] - p[1], t[0] - r[0], t[1] - r[1]
    den = ax * by - ay * bx
    if abs(den) < 1e-9: return None
    u = ((r[0] - p[0]) * by - (r[1] - p[1]) * bx) / den
    v = ((r[0] - p[0]) * ay - (r[1] - p[1]) * ax) / den
    if -1e-6 <= u <= 1 + 1e-6 and -1e-6 <= v <= 1 + 1e-6: return p[0] + u * ax, p[1] + u * ay


def _abstand(z, linie):
    best = 1e9
    for a, b in zip(linie, linie[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; l2 = dx * dx + dy * dy
        t = 0 if l2 < 1e-9 else min(max(((z[0] - a[0]) * dx + (z[1] - a[1]) * dy) / l2, 0), 1)
        best = min(best, math.hypot(a[0] + t * dx - z[0], a[1] + t * dy - z[1]))
    return best


class Faecher:
    """Zustand: home (Ebene je Knoten), x (px je Knoten), lane (Ebene je waagrechtes Stück), q (Fuss je Schräge, px).
    segs: Stücke {id, way, nodes, flat, pax, s0, s1}; gruppen: Weichenstrassen als Listen von Stück-Nummern mit «mitte» (px, wo die
    Schräge ohne Vorgabe liegt) und «anker» (Knoten eines Polygonzugs oder None); ketten: [(Ebene, s0, s1, [Stück-Nummern])];
    unten: {Kette: Ketten darunter}; fest: Knoten auf Hauptgleisen; eigen: Knoten mit Gleis (nicht nur auf Schrägen); starr: Knoten an
    Brücken und Tunneln, sie bleiben am Ort (dort passen Portale und Durchfahrten zusammen); perron: {Stück: (x von, x bis)}
    seiner Perrons, das Gleis liegt auf der ganzen Länge daneben; dkw: Knoten, durch die eine Schräge gerade weiterläuft; osm_kreuz(w1, w2)."""

    def __init__(o, segs, gruppen, ketten, unten, home, x, lane, fest, eigen, starr, perron, dkw, osm_kreuz, ly, tan60, radius):
        o.dkw = dkw; o.perron = dict(perron); o.ly, o.T, o.r, o._osm, o._osm_c, o._y = ly, tan60, radius, osm_kreuz, {}, {}
        o.seg = {g["id"]: g for g in segs}
        o.ketten, o.unten, o.fest, o.eigen, o.starr = ketten, unten, fest | starr, eigen, starr
        o.home, o.x, o.lane, o.q, o.art = dict(home), dict(x), dict(lane), {}, {}
        o.dehn, o.dehn_px = [], 0.0
        o.el = [("f", [g]) for g in segs if g["flat"]] + [("g", [o.seg[i] for i in gr["segs"]]) for gr in gruppen]
        o.nf = sum(1 for t, _ in o.el if t == "f"); o.gr = gruppen
        o.an_el = collections.defaultdict(set); o.an = collections.defaultdict(list)
        for k, (_, gs) in enumerate(o.el):
            for g in gs:
                for n in {g["nodes"][0], g["nodes"][-1]}: o.an_el[n].add(k); o.an[n].append(k)
        o.kn = [{n for g in gs for n in (g["nodes"][0], g["nodes"][-1])} for _, gs in o.el]
        o.starr = {n for v in o.kn if v & starr for n in v}; o.fest = o.fest | o.starr      # samt den Nachbarweichen
        o.el_starr = {k for k, v in enumerate(o.kn) if v & o.starr}
        o.weichen = {n for n, v in o.an.items() if len(v) > 2}
        o.el_von = {g["id"]: k for k, (t, gs) in enumerate(o.el) if t == "f" for g in gs}
        o.kette_von = {i: k for k, c in enumerate(ketten) for i in c[3]}
        o.kette_fest = {k for k, c in enumerate(ketten) if any(n in o.fest for i in c[3] for n in (o.seg[i]["nodes"][0], o.seg[i]["nodes"][-1]))}
        o.lane0 = {k: c[0] for k, c in enumerate(ketten)}
        o._folge()
        for i in range(len(gruppen)): o._innen(i)
        o.x0 = dict(o.x); o._lane_alt = None
        o.L = [o._linie(k) for k in range(len(o.el))]; o.B = [o._feld(P) for P in o.L]
        o.E = [o._eigen(k) for k in range(len(o.el))]
        o.K = {}
        o._paare(set(range(len(o.el))))
        # nur die Bahnhofköpfe mit einer Kreuzung ohne Grund (KOPF px davor und dahinter), der übrige Plan bleibt wie er ist
        X_ = [B[1] for z in o.K for B in [o.befund(max(z), min(z))] if B and B[0] == "kreuz"]
        o.el_frei = {k for k, v in enumerate(o.kn) if any(abs(o.x[n] - x_) < KOPF for n in v for x_ in X_)}

    def Y(o, l):
        y = o._y.get(l)
        if y is None: y = o._y[l] = o.ly(l)
        return y

    def _folge(o):
        """Ketten, die in OSM übereinander liegen: welche Stücke nebeneinander liegen und ob die Reihenfolge heute stimmt"""
        o.reihe = []
        for i, a in enumerate(o.ketten):
            for j in sorted(j for j in o.unten.get(i, ()) if j < len(o.ketten)):
                b = o.ketten[j]
                neben = min(a[2], b[2]) - max(a[1], b[1]) > -15 and a[0] != b[0]; ordnung = a[0] > b[0]
                P = [(u, v) for u in a[3] for v in b[3] if min(o.seg[u]["s1"], o.seg[v]["s1"]) - max(o.seg[u]["s0"], o.seg[v]["s0"]) > 0]
                if not P: P = [min(((u, v) for u in a[3] for v in b[3]), key=lambda p: max(o.seg[p[0]]["s0"], o.seg[p[1]]["s0"]) - min(o.seg[p[0]]["s1"], o.seg[p[1]]["s1"]))]
                if neben or ordnung: o.reihe.append((P, ordnung, neben))

    # ---- gezeichnete Linie eines Elements
    def _linie(o, k):
        t, gs = o.el[k]; a, b = gs[0]["nodes"][0], gs[-1]["nodes"][-1]
        xa, xb, ya, yb = o.x[a], o.x[b], o.Y(o.home[a]), o.Y(o.home[b])
        if t == "f":
            y = o.Y(o.lane[gs[0]["id"]]); P = []
            if abs(ya - y) > .5: P += [(xa, ya), (xa + min(abs(ya - y) / o.T + 6, (xb - xa) / 2), y)]
            else: P.append((xa, y))
            if abs(yb - y) > .5: P += [(xb - min(abs(yb - y) / o.T + 6, (xb - xa) / 2), y), (xb, yb)]
            else: P.append((xb, y))
            return P
        i = k - o.nf; an = o.gr[i]["anker"]
        if an: return [(o.x[n], o.Y(o.home[n])) for n in an]
        if abs(ya - yb) < .5: return [(xa, ya), (xb, yb)]
        run = abs(ya - yb) / o.T; q = o.q.get(i); vorn, hinten = o._gerade(i, a, b, yb - ya)
        if vorn or hinten: q = xa if vorn else max(xb - run, xa)
        if q is None: q = min(max(o.gr[i]["mitte"] - run / 2, xa + o.r), max(xb - run - o.r, xa + o.r))
        return [(xa, ya), (q, ya), (q + run, yb), (max(xb, q + run), yb)]

    def _gerade(o, i, a, b, dy):
        """Läuft die Schräge i durch die Kreuzungsweiche an ihrem Anfang a oder Ende b gerade weiter (REGELN 2.4, R45 beim Zeichnen)?"""
        def nachbarn(n, e):                     # Schrägen, die n am Ende e haben und in dieselbe Richtung laufen
            for k in o.an_el[n]:
                if o.el[k][0] == "g" and k != o.nf + i:
                    gs = o.el[k][1]; u, v = gs[0]["nodes"][0], gs[-1]["nodes"][-1]
                    if (v if e else u) == n and (o.Y(o.home[v]) - o.Y(o.home[u])) * dy > 0: yield k - o.nf
        art = o.art.get(i)
        hinten = b in o.dkw and any(True for _ in nachbarn(b, 0)) and not (
            art == "a" and any(o.art.get(k) != "a" for k in nachbarn(b, 1)))      # eine andere führt durch
        vorn = a in o.dkw and any(True for _ in nachbarn(a, 1)) and not (art == "b" and any(o.art.get(k) != "b" for k in nachbarn(a, 0)))
        return vorn, hinten

    def _innen(o, i):
        """Zwischenweichen einer Weichenstrasse liegen auf ihr"""
        gs = o.el[o.nf + i][1]; ks = set()
        if len(gs) < 2: return ks
        an = o.gr[i]["anker"]; a, b = gs[0]["nodes"][0], gs[-1]["nodes"][-1]
        if an:
            X_ = [o.x[n] for n in an]; H_ = [o.home[n] for n in an]
            for g in gs[1:]:
                n = g["nodes"][0]
                if n not in an and n not in o.eigen: o.home[n] = float(np.interp(o.x[n], X_, H_)); ks |= o.an_el[n]
            return ks
        P = o._linie(o.nf + i)
        for g in gs[1:]:
            n = g["nodes"][0]
            if n in o.fest: continue
            if len(P) == 2:
                if n not in o.eigen: o.home[n] = o.home[a]; o.x[n] = min(max(o.x[n], P[0][0]), P[1][0]); ks |= o.an_el[n]
                continue
            p, q = P[1], P[2]; lo, hi = sorted((o.home[a], o.home[b]))
            if n not in o.eigen: o.home[n] = min(max(o.home[n], lo), hi)
            f = min(max((o.Y(o.home[n]) - p[1]) / ((q[1] - p[1]) or 1), 0), 1)
            o.x[n] = p[0] + f * (q[0] - p[0]); ks |= o.an_el[n]
        return ks

    # ---- Bewertung
    def _grund(o, k, j):
        """Kreuzen sich die beiden Gleise auch in OSM?"""
        key = (min(k, j), max(k, j))
        if key not in o._osm_c: o._osm_c[key] = any(o._osm(g["way"], h["way"]) for g in o.el[k][1] for h in o.el[j][1])
        return o._osm_c[key]

    def befund(o, k, j):
        """Verstoss zwischen zwei Linien: (Art, x, y, Länge, fremde Weiche dazwischen) oder None"""
        P, Q = o.L[k], o.L[j]
        gem = o.kn[k] & o.kn[j]; hit, auf, eben, fern = [], [], [], True
        for a, b in zip(P, P[1:]):
            x0, x1 = a[0] - 8, b[0] + 8; y0, y1 = (a[1] - 8, b[1] + 8) if a[1] < b[1] else (b[1] - 8, a[1] + 8)
            for c, d in zip(Q, Q[1:]):
                if d[0] < x0 or c[0] > x1 or (c[1] < y0 and d[1] < y0) or (c[1] > y1 and d[1] > y1): continue
                fern = False
                w1, w2 = abs(a[1] - b[1]) < .1, abs(c[1] - d[1]) < .1
                if b[0] - a[0] >= .5 and d[0] - c[0] >= .5:
                    z = _schnitt(a, b, c, d)
                    if z: hit.append(z)
                if w1 and w2 and abs(a[1] - c[1]) < 1:
                    lo, hi = max(a[0], c[0]), min(b[0], d[0])
                    if not gem:
                        if hi - lo > 10: return "deck", lo, a[1], 0, 0
                        continue
                    if hi >= lo - 1: eben.append((lo - 2, hi + 2, a[1]))
                    if hi - lo > 16 and any(o.el[e][0] == "f" and len(gem) == 1 and hi - lo > U[-1][0] - U[0][0] - 3 and all(len(o.an[n]) == 1 for n in o.kn[e] - gem)
                                            for e, U in ((k, P), (j, Q))): return "deck", lo, a[1], 0, 0      # Stumpen ganz verdeckt
                    if hi - lo > 16:
                        auf.append(("auf", lo, a[1], hi - lo, sum(1 for n in o.weichen if n not in gem and lo + 3 < o.x[n] < hi - 3 and abs(o.Y(o.home[n]) - a[1]) < 1)))
                elif gem and abs(a[1] - b[1]) > 5 and abs(c[1] - d[1]) > 5 and (a[1] - b[1]) * (c[1] - d[1]) > 0:
                    f = lambda u: u[0] + (u[1] if a[1] > b[1] else -u[1]) / o.T
                    lo, hi = max(min(a[1], b[1]), min(c[1], d[1])), min(max(a[1], b[1]), max(c[1], d[1]))
                    if abs(f(a) - f(c)) < 16 and abs(f(b) - f(d)) < 16 and hi - lo > 12: return "deck", a[0], hi, 0, 0
        if fern: return None
        if auf: return max(auf, key=lambda z: z[3])
        ort = lambda n: (o.x[n], o.Y(o.home[n]))
        nah = lambda z, m: any(math.dist(z, ort(n)) < m for n in gem)
        def folgt(z, n, j_, m):      # am Ende n geht es mit einem Gleis weiter, das den anderen dort berührt
            return any(math.dist(z, ort(w)) < m for e in o.an[n] for w in o.kn[e] & o.kn[j_])
        if not hit:
            for U, V, k_, j_ in ((P, Q, k, j), (Q, P, j, k)):
                for v in U:
                    if _abstand(v, V) >= 8 or nah(v, 24): continue
                    if any(math.dist(v, ort(n)) < 24 and folgt(v, n, j_, 24) for n in o.kn[k_]): continue
                    return "stoss", v[0], v[1], 0, 0
            return None
        for z in sorted(hit):
            if any(lo <= z[0] <= hi and abs(z[1] - y) < 1 for lo, hi, y in eben) or nah(z, 18): continue
            e, f = min(math.dist(z, P[0]), math.dist(z, P[-1])), min(math.dist(z, Q[0]), math.dist(z, Q[-1]))
            if min(e, f) < 10:
                W, k_, j_ = (P, k, j) if e <= f else (Q, j, k); gs = o.el[k_][1]
                n = gs[0]["nodes"][0] if math.dist(z, W[0]) < math.dist(z, W[-1]) else gs[-1]["nodes"][-1]
                if not folgt(z, n, j_, 18): return "stoss", z[0], z[1], 0, 0
                continue
            if not o._grund(k, j): return "kreuz", z[0], z[1], 0, 0
        return None

    def _paar(o, k, j):
        B = o.befund(k, j)
        if B: return min((B[3] - 16) / 25, 16) + (5 if B[4] else 0) if B[0] == "auf" else DECK if B[0] == "deck" else KREUZ
        P, Q = o.L[k], o.L[j]; c = 0.0
        if len(P) == 4 and len(Q) == 4 and not o.kn[k] & o.kn[j]:      # parallele Schrägen dichter als ein Gleisabstand
            p, q, r, t = P[1], P[2], Q[1], Q[2]
            if (q[1] - p[1]) * (t[1] - r[1]) > 0 and abs(q[1] - p[1]) > 5 and abs(t[1] - r[1]) > 5 \
                    and min(max(p[1], q[1]), max(r[1], t[1])) - max(min(p[1], q[1]), min(r[1], t[1])) > 8:
                v = 1 if q[1] > p[1] else -1; dx = abs((p[0] - v * p[1] / o.T) - (r[0] - v * r[1] / o.T))
                if dx < 22: c += 4 * (22 - dx) / 22 + 1
        for p, q in zip(P, P[1:]):                                       # waagrechte Stücke dichter als ein Gleisabstand
            if abs(p[1] - q[1]) > .5 or q[0] - p[0] < 20: continue
            for r, t in zip(Q, Q[1:]):
                if abs(r[1] - t[1]) < .5 and 1 < abs(p[1] - r[1]) < 20 and min(q[0], t[0]) - max(p[0], r[0]) > 20: c += 3 * (1 - abs(p[1] - r[1]) / 24)
        return c

    def _eigen(o, k):
        t, gs = o.el[k]; P = o.L[k]; dy = sum(abs(a[1] - b[1]) for a, b in zip(P, P[1:])); c = dy / 400
        if t == "g" and o.gr[k - o.nf]["anker"]:
            for a, b in zip(P, P[1:]):
                nd = abs(a[1] - b[1]) / o.T
                if b[0] - a[0] < nd - 2: c += min(4 + (nd - b[0] + a[0]) / 6, 25)          # steiler als 60°
        else:
            nd = dy / o.T + (2 * o.r if dy > 1 else 6) - (o.x[gs[-1]["nodes"][-1]] - o.x[gs[0]["nodes"][0]])
            if nd > 0: c += min(nd / 6, 25)
        if any(b[0] < a[0] - .5 for a, b in zip(P, P[1:])): c += UMKEHR
        if t == "g":
            a, b = gs[0]["nodes"][0], gs[-1]["nodes"][-1]
            if not o.gr[k - o.nf]["anker"] and a in o.dkw and b in o.dkw and all(o._gerade(k - o.nf, a, b, o.Y(o.home[b]) - o.Y(o.home[a]))):
                fehlt = abs(o.x[b] - o.x[a] - dy / o.T)                 # gerade durch beide DKW: ihr Abstand ist die Länge der Schräge
                if fehlt > 4: c += min(10 + fehlt / 4, 25)
            for n in o.kn[k]:
                if n in o.weichen and _abstand((o.x[n], o.Y(o.home[n])), P) > 3: c += LOSE
        else:
            if dy > 1: c += .6
            if gs[0]["id"] in o.perron:                                  # am Perron liegt das Gleis auf der ganzen Länge
                a, b = o.perron[gs[0]["id"]]; W = [p for p in P if abs(p[1] - o.Y(o.lane[gs[0]["id"]])) < .5]
                fehlt = max(W[0][0] - a, 0) + max(b - W[-1][0], 0)
                if fehlt > 2: c += 5 + fehlt / 10
        return c

    def _feld(o, P): return P[0][0] - 23, P[-1][0] + 23, min(p[1] for p in P) - 10, max(p[1] for p in P) + 10

    def kosten(o):
        if o._lane_alt != o.lane:
            o._lane_alt = dict(o.lane); c = 0.0
            for k, (_, _, _, st) in enumerate(o.ketten):
                L = [o.lane[i] for i in st]
                c += .03 * sum(abs(l - o.lane0[k]) for l in sorted(set(L))) + .8 * sum(a != b for a, b in zip(L, L[1:]))
            for P, ordnung, neben in o.reihe:
                c += max((6 if ordnung and o.lane[u] <= o.lane[v] else 0) + (8 if neben and o.lane[u] == o.lane[v] else 0) for u, v in P)
            o._lane_c = c
        c = o._lane_c + o.dehn_px / 150
        for n, v in o.x.items():
            d = abs(v - o.x0[n])
            if d > 1: c += .05 + d / 600
        return c + sum(o.K.values()) + sum(o.E)

    def _paare(o, ks):
        B = np.array(o.B)
        for k in sorted(ks):
            a0, a1, b0, b1 = B[k]
            for j in np.nonzero((B[:, 0] <= a1) & (B[:, 1] >= a0) & (B[:, 2] <= b1) & (B[:, 3] >= b0))[0].tolist():
                if j == k or (j in ks and j > k): continue
                c = o._paar(max(j, k), min(j, k))
                if c: o.K[(min(j, k), max(j, k))] = c

    def _neu(o, ks):
        o.K = {z: c for z, c in o.K.items() if z[0] not in ks and z[1] not in ks}; o.E, o.L, o.B = list(o.E), list(o.L), list(o.B)
        for k in ks: o.L[k] = o._linie(k); o.B[k] = o._feld(o.L[k]); o.E[k] = o._eigen(k)
        o._paare(ks)

    # ---- Änderungen
    def _merken(o): return dict(o.home), dict(o.x), dict(o.lane), dict(o.q), dict(o.x0), dict(o.art), o.dehn_px, o.dehn, o.K, o.E, o.L, o.B, o.perron
    def _zurueck(o, s): o.home, o.x, o.lane, o.q, o.x0, o.art, o.dehn_px, o.dehn, o.K, o.E, o.L, o.B, o.perron = s

    def _fuss(o, i):
        """Fuss der Schräge nach ihrer Lage: a = gleich hinter der ersten Weiche, b = kurz vor der letzten"""
        gs = o.el[o.nf + i][1]; a, b = gs[0]["nodes"][0], gs[-1]["nodes"][-1]
        if o.gr[i]["anker"]: return
        w = o.art.get(i)
        if w == "a": o.q[i] = o.x[a] + o.r
        elif w == "b": o.q[i] = max(o.x[b] - abs(o.Y(o.home[a]) - o.Y(o.home[b])) / o.T - o.r, o.x[a] + o.r)
        else: o.q.pop(i, None)

    def anwenden(o, home=None, x=None, lane=None, dehnen=None, folgen=0, art=None):
        if dehnen: return o._dehnen(*dehnen)
        ks = set(); alt = dict(o.home)
        for n, v in (home or {}).items(): o.home[n] = v; ks |= o.an_el[n]
        for n, v in (x or {}).items():
            if n not in o.starr and len(o.an[n]) > 1: o.x[n] = v; ks |= o.an_el[n]
        for (c, i0, i1, rand_mit), v in (lane or {}).items():
            st = o.ketten[c][3]; vor = {i: o.lane[i] for i in st[i0:i1]}
            rand = {n for z in (i0 - 1, i1) if 0 <= z < len(st) for n in (o.seg[st[z]]["nodes"][0], o.seg[st[z]]["nodes"][-1])}
            for i in st[i0:i1]:
                o.lane[i] = v; ks.add(o.el_von[i])
                for n in (o.seg[i]["nodes"][0], o.seg[i]["nodes"][-1]):
                    if (rand_mit and n not in o.fest) if n in rand else abs(o.home[n] - vor[i]) < .01: o.home[n] = v; ks |= o.an_el[n]
        o.art.update(art or {}); ks |= {o.nf + i for i in art or {}}
        if folgen:                       # Platz für die Schräge: die Weiche rückt nach, höchstens drei weit
            W = [n for n in o.home if o.home[n] != alt[n]]
            for _ in range(3):
                W2 = []
                for n in W:
                    for k in sorted(o.an_el[n]):
                        t, gs = o.el[k]; a, b = gs[0]["nodes"][0], gs[-1]["nodes"][-1]
                        if n not in (a, b) or a == b: continue
                        ya, yb = o.Y(o.home[a]), o.Y(o.home[b])
                        dy = abs(ya - yb) if t == "g" else sum(abs(y - o.Y(o.lane[gs[0]["id"]])) for y in (ya, yb))
                        nd = o.x[a] + dy / o.T + (2 * o.r + 1 if dy > 1 else 6) - o.x[b]
                        if 0 < nd < 150:
                            m, v = (b, nd) if folgen == 1 else (a, -nd)
                            if m in o.starr or len(o.an[m]) == 1: continue
                            o.x[m] += v; W2.append(m); ks |= o.an_el[m]
                W = W2
        ks |= {e for k in ks if o.el[k][0] == "g" for n in o.kn[k] & o.dkw for e in o.an_el[n] if o.el[e][0] == "g"}
        for k in sorted(ks):
            if o.el[k][0] == "g": o._fuss(k - o.nf); ks |= o._innen(k - o.nf)
        o._neu(ks)

    def _dehnen(o, xs, D):
        """Plan ab xs um D px auseinanderziehen"""
        ks = set(); o.L, o.B = list(o.L), list(o.B); alt = {}
        for k, P in enumerate(o.L):
            if P[-1][0] <= xs: continue
            if P[0][0] > xs: o.L[k] = [(p[0] + D, p[1]) for p in P]; b = o.B[k]; o.B[k] = (b[0] + D, b[1] + D, b[2], b[3])
            else: ks.add(k); alt[k] = P[1][0]
        for n in o.x:
            if o.x[n] > xs: o.x[n] += D; o.x0[n] += D
        for i in o.q:
            if o.q[i] > xs: o.q[i] += D
        o.perron = {i: tuple(v + (D if v > xs else 0) for v in z) for i, z in o.perron.items()}
        for i, v in enumerate(o.gr):
            if v["mitte"] > xs: o.q.setdefault(i, None)
        for k in sorted(ks):
            if o.el[k][0] == "g":
                i = k - o.nf
                if o.art.get(i): o._fuss(i)
                elif o.q.get(i) is None and not o.gr[i]["anker"]: o.q[i] = alt[k] + (D if alt[k] > xs else 0)
                ks |= o._innen(i)
        for i in [i for i, v in o.q.items() if v is None]:         # ganz verschoben: Fuss festhalten
            del o.q[i]
            if len(o.L[o.nf + i]) == 4: o.q[i] = o.L[o.nf + i][1][0]
        o.dehn_px += D; o.dehn = o.dehn + [(xs, D)]; o._neu(ks)

    def _zuege(o, konf):
        """Mögliche Änderungen rund um die Verstösse"""
        ende = lambda k: (o.el[k][1][0]["nodes"][0], o.el[k][1][-1]["nodes"][-1])
        kn = {n for k in konf for g in o.el[k][1] for n in (g["nodes"][0], g["nodes"][-1])}
        kn |= {m for n in list(kn) for k in o.an_el[n] for g in o.el[k][1] for m in (g["nodes"][0], g["nodes"][-1])}
        kn = sorted(kn); ks = konf | {k for n in kn for k in o.an_el[n]}
        ebenen = sorted(set(o.lane.values()) | {o.home[n] for n in kn}); ebenen = sorted(set(ebenen) | {(a + b) / 2 for a, b in zip(ebenen, ebenen[1:])})
        for c in sorted({o.kette_von[o.el[k][1][0]["id"]] for k in ks if o.el[k][0] == "f"} - o.kette_fest):
            st = o.ketten[c][3]; N = len(st)
            tl = [i for i in range(1, N) if o.seg[st[i]]["nodes"][0] in o.weichen and o.seg[st[i]]["nodes"][0] in kn]
            for l in ebenen:
                for r in [(c, 0, N, 0)] + [(c, 0, i, m) for i in tl for m in (0, 1)] + [(c, i, N, m) for i in tl for m in (0, 1)]:
                    yield dict(lane={r: l})
                    if r[3] or r[2] - r[1] == N: yield dict(lane={r: l}, folgen=1); yield dict(lane={r: l}, folgen=2)
        for n in kn:
            nb = [] if n in o.fest else sorted({l for k in o.an_el[n] for g in o.el[k][1] for m in (g["nodes"][0], g["nodes"][-1])
                                                for v in (o.home[m],) for l in (v, round(v) - 1, round(v) + 1, round(v) + 2)})
            gr = [k - o.nf for k in sorted(o.an_el[n]) if o.el[k][0] == "g" and n in ende(k)]; A, B_ = {i: "a" for i in gr}, {i: "b" for i in gr}
            for l in nb:
                yield dict(home={n: l})
                for w in (A, B_):
                    for f in (0, 1, 2): yield dict(home={n: l}, art=w, folgen=f)
            gs = [g for k in sorted(o.an_el[n]) for g in o.el[k][1]]
            vor, nach = [g["nodes"][0] for g in gs if g["nodes"][-1] == n], [g["nodes"][-1] for g in gs if g["nodes"][0] == n]
            for v in ([max(o.x[m] for m in vor) + d for d in (10, 24)] if vor else []) + ([min(o.x[m] for m in nach) - 10] if nach else []) + [o.x[n] - 24, o.x[n] + 24]:
                yield dict(x={n: v})
                for l in nb: yield dict(x={n: v}, home={n: l}, art=A)
            for l in nb or [o.home[n]]:
                nd = lambda m: abs(o.Y(l) - o.Y(o.home[m])) / o.T + 2 * o.r
                for v in ([max(o.x[m] + nd(m) for m in vor)] if vor else []) + ([min(o.x[m] - nd(m) for m in nach)] if nach else []):
                    for w in (A, B_): yield dict(x={n: v}, home={n: l}, art=w)
            if n in o.dkw:
                for k in sorted(o.an_el[n]):
                    if o.el[k][0] != "g": continue
                    a, b = ende(k); run = abs(o.Y(o.home[a]) - o.Y(o.home[b])) / o.T
                    if n in (a, b): yield dict(x={n: o.x[a] + run if n == b else o.x[b] - run}); yield dict(x={n: o.x[a] + run if n == b else o.x[b] - run}, folgen=1)
        for xs in sorted({round(o.x[n] + e, 1) for n in kn for e in (-.5, .5)}):
            for D in (24, 48, 96): yield dict(dehnen=(xs, D))
        for k in sorted(konf):
            if o.el[k][0] == "g":
                for w in ("a", "b", None): yield dict(art={k - o.nf: w})

    def _konf(o): return ({k for z, c in o.K.items() if c >= 8 for k in z} | {k for k, e in enumerate(o.E) if e >= 4}) & o.el_frei - o.el_starr

    def abstieg(o, zufall=None, schritte=60, nur=None):
        """Beste Änderung suchen, bis nichts mehr hilft. Die Werte der letzten Runde dienen als Vorauswahl; nur die besten werden neu gerechnet."""
        cur = o.kosten(); wert = {}
        for _ in range(schritte):
            konf = o._konf() if nur is None else o._konf() - nur          # nur: Verstösse, die hier nicht zählen (Anstoss)
            if not konf: break
            Z = {repr(z): z for z in o._zuege(konf)}; wert = {k: v for k, v in wert.items() if k in Z}; frisch = set()
            def rechnen(k):
                s = o._merken(); o.anwenden(**Z[k]); c = o.kosten(); o._zurueck(s); wert[k] = c - cur; frisch.add(k)
            for k in Z:
                if k not in wert: rechnen(k)
            best = None
            for runde in range(2):
                for k in sorted(wert, key=lambda k: (round(wert[k], 6), k)):
                    if wert[k] >= (-.05 if best is None else wert[best]): break
                    if k not in frisch: rechnen(k)
                    if wert[k] < -.05 and (best is None or wert[k] < wert[best]): best = k
                if best: break
                for k in Z:
                    if k not in frisch: rechnen(k)
            if not best: break
            if zufall:                   # andere Reihenfolge der Schritte: eine der guten statt der besten Änderung
                g = wert[best]; W = sorted((wert[k] + zufall.random() * .4 * abs(g), k) for k in sorted(wert) if wert[k] < .6 * g)
                for _, k in W[:6]:
                    if k not in frisch: rechnen(k)
                    if wert[k] < .6 * g: best = k; break
            o.anwenden(**Z[best]); cur = o.kosten()
        return cur

    def anstoss(o, teil, von, breite=12):
        """Hilft kein einzelner Schritt mehr: eine Änderung, die einen Rest-Verstoss löst und dafür anderes verschlechtert, vorläufig annehmen
        und von dort weitersuchen. Bleibt, wenn es danach insgesamt besser ist. teil/von: Aufteilung auf mehrere Prozesse."""
        cur = o.kosten(); rest = [z for z, c in sorted(o.K.items()) if c >= DECK]; W = []
        for z in rest:
            for k, v in {repr(v): v for v in o._zuege(set(z))}.items():
                s = o._merken(); o.anwenden(**v)
                if o.K.get(z, 0) < 8: W.append((o.kosten() - cur, k, v))
                o._zurueck(s)
        W.sort(key=lambda w: w[:2]); wahl, zuletzt = [], None
        for w in W:                      # gleichwertige Änderungen nur einmal
            if zuletzt is None or w[0] - zuletzt > .3: wahl.append(w); zuletzt = w[0]
        best = (cur, o._merken())
        for w in wahl[:breite][teil::von]:
            s = o._merken(); alt = o._konf(); o.anwenden(**w[2]); c = o.abstieg(schritte=8, nur=alt - o._konf_neu(s))
            if c < best[0] - .05: best = (c, o._merken())
            o._zurueck(s)
        o._zurueck(best[1])
        return best[0]

    def _konf_neu(o, s):
        """Elemente mit Verstössen, die es im Stand s nicht gab"""
        return {k for z, c in o.K.items() if c >= 8 and s[8].get(z, 0) < 8 for k in z} | {k for k, e in enumerate(o.E) if e >= 4 and s[9][k] < 4}

    def befunde(o):
        """[(Art, x, y, Way, Way)] – nur Kreuzungen, Berührungen, Gleis auf Gleis"""
        erg = []
        for k, j in sorted(o.K):
            B = o.befund(max(k, j), min(k, j))
            if B and B[0] != "auf": erg.append((B[0], round(B[1]), round(B[2]), o.el[k][1][0]["way"], o.el[j][1][0]["way"]))
        return sorted(erg)

    def ergebnis(o): return dict(home=o.home, x=o.x, lane=o.lane, dehn=o.dehn, linien=[[list(p) for p in P] for P in o.L], befunde=o.befunde())


_BAU = None
def _lauf(nr):
    o = _BAU(); c = o.abstieg(random.Random(nr) if nr else None)
    return round(c, 3), nr, o._merken()


def _weiter(a):
    stand, teil, von = a
    o = _BAU(); o._zurueck(stand); c = o.anstoss(teil, von)
    return round(c, 3), teil, o._merken()


def entwirren(bau, laeufe=8):
    """bau(): neuer Faecher im heutigen Zustand. Mehrere Läufe mit anderer Reihenfolge der Schritte, der beste zählt; bleibt ein Rest,
    Anstösse von dort aus."""
    global _BAU
    _BAU = bau; n = min(4, multiprocessing.cpu_count())
    with multiprocessing.get_context("fork").Pool(n) as p:
        best = min(p.map(_lauf, range(laeufe), 1), key=lambda e: e[:2])
        for _ in range(3):
            if not any(c >= DECK for c in best[2][8].values()): break
            neu = min(p.map(_weiter, [(best[2], i, 4) for i in range(4)], 1), key=lambda e: e[:2])
            if neu[0] >= best[0] - .05: break
            best = neu
    o = bau(); o._zurueck(best[2])
    return best[0], best[1], o.ergebnis()

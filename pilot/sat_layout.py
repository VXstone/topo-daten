"""Pilot P0 – Spurplan-Layout mit CP-SAT nach Luteberget & Johansen («Drawing with SAT», 2021). Branch pilot-sat, nur Gleise.

Daniel 6.12.2026 (schritte.json P0): 2–3 Bahnhofpläne aus der Topologie mit einem Löser zeichnen, neben dem heutigen Plan mit
denselben Prüfungen vergleichen. Bestehender Code bleibt unverändert; hier nur Lesen der OSM-Daten und Schreiben eines SVG.

Stufen (Topologie und Geometrie getrennt, IDEEN_REVIEW «Umbau des Kerns»):
  1 Daten     – OSM-Ways des Bahnhofs (pilot/stationen.json), Planfenster aus den Weichen/Prellböcken des heutigen Plans
  2 Topologie – Graph: Knoten = Weiche (3 Äste), Kreuzung/DKW (4 Äste, 2 Geradeaus-Paare), Prellbock, offenes Ende (Pfeil);
                Kanten = Gleisstücke dazwischen (Folge von OSM-Ways). Keine Meter, keine Pixel.
  3 Richtung  – jede Kante bekommt eine Richtung (links→rechts), so dass an jeder Weiche der Anfang auf der einen und die zwei
                Äste auf der anderen Seite liegen, an jeder Kreuzung je Paar eines hinein, eines hinaus (Paritäts-Union-Find);
                Reihenfolge der Knoten aus der Projektion auf die Hauptachse (= Kilometrierung), mit der Richtung verträglich.
  4 Layout    – CP-SAT: Knoten auf ganzzahlige Spalten x (Reihenfolge fest) und Ebenen y; jede Kante liegt waagrecht auf ihrer
                Ebene L, mit je einer Diagonale (einheitlicher Winkel, dx = dy) an ihren Enden. Hart: Weiche = Äste ober-/unterhalb,
                ein Ast gerade; Kreuzung in der Mitte zweier Diagonalen (REGELN «Durchschneidung wie Mittelstück einer Schere»);
                zwei Kanten, die sich längs überlappen, liegen ganz übereinander oder ganz untereinander (keine ungewollte
                Kreuzung, kein Gleis auf Gleis). Weich (Gewichte unten): Reihenfolge quer wie die Geografie, Seite der Abzweigung
                wie OSM, dann Höhe, Knicke (Hauptgleise schwer), Breite.
  5 Zeichnen  – SVG im Stil der Pläne (grün Hauptgleis, schwarz Nebengleis, braun Meterspur, Ausrundungen, Pfeile, Prellböcke)
                mit der ID-Schicht von osm_ids.py, damit grundpruefung.py und id_topologie.py unverändert prüfen.

  python3 pilot/sat_layout.py <station> --osm schweiz_bahn.json.gz --out <ordner> [--zeit 60]
"""
import collections, gzip, json, math, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import perrons                                                  # noqa: E402  P2 Teil A
DIAG = bool(os.environ.get("PILOT_DIAG")); DIAGL = {}
AUS = set(os.environ.get("PILOT_AUS", "").split(","))     # Diagnose: Bedingungsgruppen ausschalten (laenge, weiche, kreuz, paar, diag, aussen, rand)

# P1 Teil A (Daniel 9.12.2026, Regeltabelle pilot/README.md): Gewichte nach REGELN Ebenen – Reihenfolge der Hauptgleise und die
# Strecke als Fixpunkt sind hart (REGELN 0.2, 2.15), Nebengleise ordnen sich schwach; Weichenseite nur Wunsch unter der Ruhe (2.1);
# Zwischengerade teurer als ein Knick im Hauptgleis (1.9).
GEWICHT = dict(geo_haupt=400,     # Reihenfolge quer zur Achse wie Geografie: zwei Hauptgleise, wo die Lage nicht eindeutig ist (sonst hart)
               geo_misch=60,      # … Hauptgleis ↔ Nebengleis
               geo_neben=30,      # … zwei Nebengleise
               seite=30,          # Abzweigseite an der Weiche wie OSM (REGELN 2.1 seit 9.12.: Wunsch, unter der Ruhe)
               hoehe=40,          # Planhöhe (Ebenen)
               knick_haupt=100,   # Diagonale in einem Hauptgleis (Perrongleis, das keine Strecke ist)
               knick=8,           # Diagonale in einem Nebengleis
               ast_haupt=100,     # Hauptgleis ist an der Weiche der abzweigende Ast, obwohl der andere ein Nebengleis ist (1.24)
               linie=30,          # offene Enden derselben Linie links und rechts auf gleicher Höhe (Strecke ist der Fixpunkt)
               dkw=40,            # Gleis zwischen Weiche und Kreuzung/DKW nicht als eine durchgehende Schräge (Schere)
               zwischen_haupt=150,  # Zwischengerade (Schräge an beiden Enden) in einem Hauptgleis – mehr als ein Knick (1.9)
               zwischen=40,       # … in einem Nebengleis
               doppelspur=150,    # je halbe Ebene, die zwei Gleise einer Doppelspur weiter als 1 Ebene auseinander liegen (1.4)
               zwischengerade=100,  # P2 Teil B: waagrechtes Stück < 40 px zwischen zwei Schrägen (auch über eine Weiche, 1.9); 200 machte die Region länger (Lauf be71ef7)
               breite=25, diag=1,  # P2 Teil B: Planlänge (5.6) schwerer als vorher (8), Daniel 10.12. «Längenentwicklung»
               strecke_weich=5000,  # P1: Strecke-Fixpunkt verletzt – nur in Fenstern, die sonst unlösbar sind (Befund)
               verletzt=20000)    # P0T2: weiches Kantenpaar verletzt (nur in unlösbaren Fenstern, Befund)


# ---------------------------------------------------------------- 1 Daten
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
    an = collections.defaultdict(set)
    for w, ns in W.items():
        t = WT[w]
        if t.get("railway") in ("rail", "narrow_gauge", "light_rail") and not t.get("disused") and not t.get("abandoned"):
            for n in ns: an[n].add(w)
    return dict(W=W, WT=WT, WG=WG, NT=NT, an=an)


# ---------------------------------------------------------------- 2 Topologie
class Graph:
    def __init__(self, O, ways, knoten, rand_m=120.0, innen_menge=None):
        self.O = O
        S = [w for w in ways if w in O["W"] and O["WT"][w].get("railway") in ("rail", "narrow_gauge", "light_rail")]
        self.S = set(S)
        ll = {}
        for w in S:
            for n, g in zip(O["W"][w], O["WG"][w]):
                if g: ll.setdefault(n, g)
        lat0 = sum(g[0] for g in ll.values()) / len(ll); lon0 = sum(g[1] for g in ll.values()) / len(ll)
        kx = 111320 * math.cos(math.radians(lat0))
        self.P = {n: ((g[1] - lon0) * kx, (g[0] - lat0) * 110540) for n, g in ll.items()}     # Meter, x Ost, y Nord
        self.proj = lambda g: ((g[1] - lon0) * kx, (g[0] - lat0) * 110540)                     # (lat, lon) → Meter (P2 Perrons)
        kp = [self.P[n] for n in knoten if n in self.P] or list(self.P.values())
        x0, x1 = min(p[0] for p in kp) - rand_m, max(p[0] for p in kp) + rand_m
        y0, y1 = min(p[1] for p in kp) - rand_m, max(p[1] for p in kp) + rand_m
        innen = lambda n: n in self.P and x0 <= self.P[n][0] <= x1 and y0 <= self.P[n][1] <= y1
        if innen_menge is not None: innen = lambda n: n in self.P and n in innen_menge      # P0T2: Fenster aus der Region (pilot/region.py)
        # Nachbarschaft im Fenster (Stücke zwischen aufeinanderfolgenden inneren Knoten eines Ways)
        adj = collections.defaultdict(list)          # n -> [(m, way)]
        geschnitten = set()                         # innerer Knoten, dessen Way das Fenster verlässt
        for w in S:
            ns = O["W"][w]
            for i, (a, b) in enumerate(zip(ns, ns[1:])):
                if innen(a) and innen(b): adj[a].append((b, w)); adj[b].append((a, w))
                elif innen(a): geschnitten.add(a)
                elif innen(b): geschnitten.add(b)
        NT = O["NT"]; self._stummel = set()
        # P1 (REGELN 0.1): innerer Knoten mit zwei Gleisen im Fenster, an dem ein drittes Gleis das Fenster verlässt, ist eine Weiche –
        # der verlassende Ast wird ein offenes Ende (Pfeil), statt dass die zwei inneren Gleise still zu einer Kante verschmelzen
        # (Konolfingen West: Gleis 44 «siding» lief so in Gleis 13 der Strecke 460)
        self._rand_neu = set()
        for n in [n for n in list(adj) if len(adj[n]) == 2 and n in geschnitten]:
            for w in S:
                ns = O["W"][w]
                if n not in ns: continue
                for j in (ns.index(n) - 1, ns.index(n) + 1):
                    if not (0 <= j < len(ns)) or innen(ns[j]): continue
                    if any(m == ns[j] for m, _ in adj[n]): continue
                    g = O["WG"][w][j] if j < len(O["WG"][w]) else None
                    if not g: continue
                    m = ns[j]; self.P.setdefault(m, ((g[1] - lon0) * kx, (g[0] - lat0) * 110540))
                    adj[n].append((m, w)); adj[m].append((n, w)); geschnitten.add(m); self._rand_neu.add(m)
                    break
                if len(adj[n]) > 2: break
        # Weiche mit nicht gezeichnetem Ast, deren zwei gezeichnete Gleise in dieselbe Richtung gehen (beide Äste): nicht
        # durchverbinden (wäre eine Spitzkehre), sondern den fehlenden Ast als kurzen Stummel mit Pfeil zeigen
        for n in [n for n in list(adj) if len(adj[n]) == 2 and n in self.P]:
            if len(adj[n]) != 2: continue
            (m1, _), (m2, _) = adj[n]
            if m1 not in self.P or m2 not in self.P: continue
            p = self.P[n]; v1 = (self.P[m1][0] - p[0], self.P[m1][1] - p[1]); v2 = (self.P[m2][0] - p[0], self.P[m2][1] - p[1])
            if v1[0] * v2[0] + v1[1] * v2[1] <= 0: continue
            for w in O["an"].get(n, set()) - self.S:
                ns = O["W"][w]; i = ns.index(n); j = i + 1 if i + 1 < len(ns) else i - 1
                g = O["WG"][w][j] if 0 <= j < len(ns) else None
                if not g: continue
                m = ns[j]; self.P.setdefault(m, ((g[1] - lon0) * kx, (g[0] - lat0) * 110540))
                adj[n].append((m, w)); adj[m].append((n, w)); geschnitten.add(m); self.S.add(w); self._stummel.add(m)
                break
        def typ(n):
            d = len(adj[n])
            t = NT.get(n, {})
            if d == 1:
                if n in self._rand_neu and any(O["WT"][w].get("service") for _, w in adj[n]): self._stummel.add(n)
                if n in geschnitten: return "offen"
                if t.get("railway") == "buffer_stop": return "prellbock"
                weiter = O["an"].get(n, set()) - self.S
                # Gleis geht in OSM weiter, ist aber nicht gezeichnet: Hauptgleis = Strecke zum Nachbarort (Planrand, Pfeil),
                # Nebengleis = Stummel im Plan
                if weiter and any(O["WT"][w].get("service") for _, w in adj[n]): self._stummel.add(n)
                return "offen" if weiter else "prellbock"
            if d == 2: return None
            if d == 3: return "weiche"
            if d == 4: return "kreuzung" if t.get("railway") != "switch" else "dkw"
            return "mehrfach"
        self.typ = {n: typ(n) for n in adj}
        self.typ = {n: t for n, t in self.typ.items() if t}
        # Kanten: von jedem Hauptknoten die Ketten über Zwischenknoten
        self.K = []                                  # dict(a, b, nodes, ways)
        besucht = set()
        for s in self.typ:
            for (m, w) in adj[s]:
                key = (s, m, w) if (s, m) < (m, s) else (m, s, w)
                if (s, m, w) in besucht: continue
                pfad, wl, prev, cur, cw = [s], [w], s, m, w
                besucht.add((s, m, w)); besucht.add((m, s, w))
                while cur not in self.typ:
                    pfad.append(cur)
                    nxt = [(x, ww) for (x, ww) in adj[cur] if not (x == prev and ww == cw)]
                    if not nxt: break
                    x, ww = nxt[0]
                    besucht.add((cur, x, ww)); besucht.add((x, cur, ww))
                    prev, cur, cw = cur, x, ww
                    if not wl or wl[-1] != ww: wl.append(ww)
                pfad.append(cur)
                if cur not in self.typ: self.typ[cur] = "offen"
                self.K.append(dict(a=s, b=cur, nodes=pfad, ways=wl))
        # Kreis ohne Hauptknoten (z. B. Wendeschlaufe ohne Weiche im Fenster) wird nicht gezeichnet – selten
        self.inz = collections.defaultdict(list)     # n -> [kante]
        for i, k in enumerate(self.K):
            self.inz[k["a"]].append(i); self.inz[k["b"]].append(i)
            t = [O["WT"][w] for w in k["ways"]]
            lang = self.laenge(i)
            k["laenge"] = lang
            # Hauptgleis aus Funktion (REGELN 1.24, P1): eine Kante aus mehreren Ways ist Hauptgleis, wenn der grössere Teil ihrer
            # Länge ohne service ist (Konolfingen: Strecke 460 und ein kurzes Stück «siding» an der Fenstergrenze in einer Kante)
            lw = collections.Counter()
            for u, v in zip(k["nodes"], k["nodes"][1:]):
                w = next((w for w in k["ways"] if u in O["W"][w] and v in O["W"][w]), None)
                if w is not None: lw[w] += math.dist(self.P[u], self.P[v])
            ohne = sum(l for w, l in lw.items() if not O["WT"][w].get("service"))
            k["haupt"] = ohne > 0.5 * (sum(lw.values()) or 1) if lw else all(not x.get("service") for x in t)
            k["meter"] = any(x.get("railway") == "narrow_gauge" for x in t)
            k["gl"] = next((x.get("railway:track_ref") for x in t if x.get("railway:track_ref")), None)
            k["linie"] = next((x.get("ref") for x in t if x.get("ref")), None)
            k["bruecke"] = any(x.get("bridge") or x.get("tunnel") or x.get("layer") for x in t)
        # Einzelnes Stück ohne Weiche (beide Enden offen, z. B. Linie 415/421 Solothurn, deren Anschluss nicht gezeichnet ist):
        # nicht über die ganze Planbreite ziehen – beide Enden frei
        for k in self.K:
            if self.typ.get(k["a"]) == "offen" and self.typ.get(k["b"]) == "offen":
                self._stummel |= {k["a"], k["b"]}
        self.befunde = []

    def stummel(self, n): return n in self._stummel

    def laenge(self, i):
        q = [self.P[n] for n in self.K[i]["nodes"]]
        return sum(math.dist(a, b) for a, b in zip(q, q[1:]))

    def geo(self, i):
        return [self.P[n] for n in self.K[i]["nodes"]]

    def abgang(self, n, i, weg=25.0):
        """Richtung (Einheitsvektor), in der Kante i den Knoten n verlässt (über ~weg Meter)."""
        q = self.geo(i)
        if self.K[i]["a"] != n: q = q[::-1]
        if self.K[i]["a"] == self.K[i]["b"] == n and q[0] != self.P[n]: q = q[::-1]
        s, ziel = 0.0, q[-1]
        for a, b in zip(q, q[1:]):
            s += math.dist(a, b); ziel = b
            if s >= weg: break
        v = (ziel[0] - q[0][0], ziel[1] - q[0][1]); L = math.hypot(*v) or 1
        return (v[0] / L, v[1] / L)


# ---------------------------------------------------------------- 3 Richtung und Reihenfolge
def richtung(G):
    """Hauptachse (PCA der Hauptgleise), Kantenrichtung (Parität an Weichen/Kreuzungen), Kilometrierung."""
    pts = [G.P[n] for i, k in enumerate(G.K) if k["haupt"] for n in k["nodes"]] or list(G.P.values())
    mx = sum(p[0] for p in pts) / len(pts); my = sum(p[1] for p in pts) / len(pts)
    sxx = sum((p[0] - mx) ** 2 for p in pts); syy = sum((p[1] - my) ** 2 for p in pts); sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
    ang = 0.5 * math.atan2(2 * sxy, sxx - syy)
    ax = (math.cos(ang), math.sin(ang))
    if ax[0] < 0: ax = (-ax[0], -ax[1])              # West links
    up = (-ax[1], ax[0])                             # Nord oben
    km = lambda p: (p[0] - mx) * ax[0] + (p[1] - my) * ax[1]
    qu = lambda p: (p[0] - mx) * up[0] + (p[1] - my) * up[1]
    G.km_roh = {n: km(p) for n, p in G.P.items()}; G.q = {n: qu(p) for n, p in G.P.items()}
    G.achse, G.oben = ax, up

    # Rollen an Weichen und Kreuzungen
    G.rolle = {}                                     # n -> dict(anfang, aeste) | dict(paare)
    for n, t in G.typ.items():
        ks = G.inz[n]
        if t == "weiche" and len(ks) == 3:
            v = [G.abgang(n, i) for i in ks]
            best = max(((a, b) for a in range(3) for b in range(a + 1, 3)), key=lambda ab: v[ab[0]][0] * v[ab[1]][0] + v[ab[0]][1] * v[ab[1]][1])
            c = [x for x in range(3) if x not in best][0]
            G.rolle[n] = dict(anfang=ks[c], aeste=[ks[best[0]], ks[best[1]]])
        elif t in ("kreuzung", "dkw") and len(ks) == 4:
            v = [G.abgang(n, i) for i in ks]
            paarungen = [((0, 1), (2, 3)), ((0, 2), (1, 3)), ((0, 3), (1, 2))]
            dot = lambda a, b: v[a][0] * v[b][0] + v[a][1] * v[b][1]
            pz = min(paarungen, key=lambda pp: dot(*pp[0]) + dot(*pp[1]))
            G.rolle[n] = dict(paare=[(ks[pz[0][0]], ks[pz[0][1]]), (ks[pz[1][0]], ks[pz[1][1]])])
        elif t in ("weiche", "kreuzung", "dkw", "mehrfach"):
            G.befunde.append(f"Knoten {n} ({t}) mit {len(ks)} Kanten – nicht modelliert")
            G.typ[n] = "mehrfach"

    # Parität: s_e = 1 heisst Kante läuft b→a. «verlässt n vorwärts» = [a==n] xor s_e
    par = list(range(len(G.K))); pw = [0] * len(G.K)
    def find(x):
        if par[x] == x: return x, 0
        r, p = find(par[x]); par[x] = r; pw[x] ^= p; return r, pw[x]
    def eins(i, j, wert, wozu):
        (ri, pi), (rj, pj) = find(i), find(j)
        if ri == rj:
            if pi ^ pj != wert: G.befunde.append(f"Richtung widersprüchlich ({wozu}) – Bedingung übergangen")
            return
        par[ri] = rj; pw[ri] = pi ^ pj ^ wert
    f = lambda n, i: 1 if G.K[i]["a"] == n else 0
    bed = []
    for n, r in G.rolle.items():
        if "anfang" in r:
            t, (p, q) = r["anfang"], r["aeste"]
            prio = 0 if (G.K[t]["haupt"] and G.K[p]["haupt"]) else 1
            bed.append((prio, t, p, 1 ^ f(n, t) ^ f(n, p), f"Weiche {n}"))
            bed.append((prio, p, q, f(n, p) ^ f(n, q), f"Weiche {n}"))
        else:
            for a, b in r["paare"]:
                bed.append((0, a, b, 1 ^ f(n, a) ^ f(n, b), f"Kreuzung {n}"))
    for _, i, j, w, wozu in sorted(bed, key=lambda x: x[0]):
        if i == j: G.befunde.append(f"Schleife an {wozu} – übergangen"); continue
        eins(i, j, w, wozu)
    # je Komponente: Gesamtvorzeichen nach der Achse (längengewichtet)
    stimme = collections.Counter()
    for i, k in enumerate(G.K):
        r, p = find(i)
        d = G.km_roh[k["b"]] - G.km_roh[k["a"]]
        stimme[r] += (d if p == 0 else -d)
    for i, k in enumerate(G.K):
        r, p = find(i)
        s = p ^ (1 if stimme[r] < 0 else 0)
        if s: k["a"], k["b"], k["nodes"] = k["b"], k["a"], k["nodes"][::-1]
    # Kilometrierung mit der Richtung verträglich (topologische Ordnung, km(b) > km(a))
    nach = collections.defaultdict(list); ein = collections.Counter()
    for i, k in enumerate(G.K):
        if k["a"] == k["b"]: continue
        nach[k["a"]].append(k["b"]); ein[k["b"]] += 1
    knoten = list(G.typ)
    G.km = dict((n, G.km_roh[n]) for n in knoten)
    bereit = sorted([n for n in knoten if ein[n] == 0], key=lambda n: G.km[n]); fertig = []
    import heapq
    h = [(G.km[n], n) for n in bereit]; heapq.heapify(h)
    while h:
        _, n = heapq.heappop(h); fertig.append(n)
        for m in nach[n]:
            G.km[m] = max(G.km[m], G.km[n] + 3.0)
            ein[m] -= 1
            if ein[m] == 0: heapq.heappush(h, (G.km[m], m))
    if len(fertig) < len(knoten):
        G.befunde.append(f"Kreis in der Richtung ({len(knoten) - len(fertig)} Knoten) – Reihenfolge nach Projektion")
        for n in knoten:
            if n not in fertig: fertig.append(n)
    # offene Enden (Planrand, Pfeil) an den Rand der Reihenfolge – sie stehen im Plan ganz links bzw. rechts
    k0, k1 = min(G.km.values()), max(G.km.values())
    for n in knoten:
        if G.typ[n] == "offen" and not G.stummel(n) and G.inz[n]:
            G.km[n] = (k0 - 1) if G.K[G.inz[n][0]]["a"] == n else (k1 + 1)
    G.reihe = sorted(knoten, key=lambda n: G.km[n])
    G.rang = {n: i for i, n in enumerate(G.reihe)}
    strecken(G)
    perrons.finden(G)                                          # P2 Teil A (REGELN 1.17–1.20): Perrons und Gleisnummern


def strecken(G):
    """P1 (REGELN 1.24, 2.15): durchgehende Streckengleise im Fenster. Ein Streckengleis läuft auf Hauptgleisen (ohne service) von einem
    offenen Ende links zu einem offenen Ende rechts (sonst zu einem Prellbock: Kopfbahnhof) und nimmt an jeder Weiche den geografisch
    geradesten Ast (die Strecke ist der Fixpunkt, Nebengleise zweigen ab); bevorzugt bleibt es auf seiner Linie (OSM ref).
    Ergebnis: G.strecke (Kanten), G.uebergang (n, Kante hinein, Kante hinaus) an jeder Weiche/Kreuzung der Strecke."""
    import heapq
    K = G.K
    gerade = {}                                       # Weiche -> geografisch geradester Ast (zum Anfang)
    for n, r in G.rolle.items():
        if "anfang" in r:
            vt = G.abgang(n, r["anfang"])
            gerade[n] = min(r["aeste"], key=lambda e: vt[0] * G.abgang(n, e)[0] + vt[1] * G.abgang(n, e)[1])
    def weiter(e, v):
        """(Kante, Strafe) nach Kante e an ihrem Ende (v=1: Knoten b, nach rechts; v=0: Knoten a, nach links)"""
        A, B = ("a", "b") if v else ("b", "a")
        m = K[e][B]; r = G.rolle.get(m)
        if not r: return []
        if "anfang" in r:
            if e == r["anfang"]: nx = [f for f in r["aeste"] if K[f][A] == m]
            elif e in r["aeste"] and K[r["anfang"]][A] == m: nx = [r["anfang"]]
            else: return []
            ast = lambda f: f if e == r["anfang"] else e
            return [(f, 0 if ast(f) == gerade.get(m) else 4) for f in nx]
        for p, q in r["paare"]:
            if e in (p, q):
                f = q if e == p else p
                return [(f, 0)] if K[f][A] == m else []
        return []
    # offene Enden: Planrand, und Stummel einer Linie (Hauptgleis mit ref, z. B. Linie 460 Richtung Bern in Konolfingen)
    offen = [n for n, t in G.typ.items() if t == "offen" and G.inz[n]
             and (not G.stummel(n) or (K[G.inz[n][0]]["haupt"] and K[G.inz[n][0]]["linie"]))]
    links = [G.inz[n][0] for n in offen if K[G.inz[n][0]]["a"] == n]
    rechts = [G.inz[n][0] for n in offen if K[G.inz[n][0]]["b"] == n]
    kopf = {G.inz[n][0] for n, t in G.typ.items() if t == "prellbock" and G.inz[n]}
    G.strecke, G.querlinie, uebergang, pfade = set(), set(), {}, []
    for v, starts, ziele in ((1, links, set(rechts)), (0, rechts, set(links))):
        for s in starts:
            if not K[s]["haupt"] or (v == 0 and any(s in p["k"] for p in pfade)): continue
            lin = K[s]["linie"]
            dist, vor, h = {s: 0.0}, {s: None}, [(0.0, s)]
            while h:
                d, e = heapq.heappop(h)
                if d > dist[e]: continue
                for f, strafe in weiter(e, v):
                    if not K[f]["haupt"] or K[f]["a"] == K[f]["b"]: continue
                    nd = d + 1 + strafe + (2 if lin and K[f]["linie"] and K[f]["linie"] != lin else 0)
                    if nd < dist.get(f, 1e18): dist[f], vor[f] = nd, e; heapq.heappush(h, (nd, f))
            ziel = [e for e in dist if e in ziele] or [e for e in dist if e in kopf]
            if not ziel: continue
            e = min(ziel, key=lambda f: (dist[f] + (10 if f in kopf else 0), f))
            pfad = []
            while e is not None: pfad.append(e); e = vor[e]
            pfad = pfad[::-1] if v else pfad                              # immer links → rechts
            p0, p1 = G.P[K[pfad[0]]["a"]], G.P[K[pfad[-1]]["b"]]
            sehne = (p1[0] - p0[0], p1[1] - p0[1]); ls = math.hypot(*sehne) or 1
            pfade.append(dict(k=pfad, lin=lin, quer=abs(sehne[0] * G.oben[0] + sehne[1] * G.oben[1]) / ls))
    # Querlinie (REGELN 2.15): eine Linie, die das Fenster um mehr als 30° gegen die Achse quert, oder die eine andere Strecke über eine
    # Kreuzung/DKW quert (Konolfingen: Linie 430 über die Doppelspur 460 – sie kann ihre Ebene nicht halten; quer wird die steilere),
    # ist keine Strecke im Sinne des Fixpunkts: sie darf als Schräge durch den Bahnhof laufen; der seitliche Abgang folgt in Teil B
    for p in pfade: p["istquer"] = p["quer"] > math.sin(math.radians(30))
    in_pfad = collections.defaultdict(list)
    for ip, p in enumerate(pfade):
        for e in p["k"]: in_pfad[e].append(ip)
    for n, r in G.rolle.items():
        if "paare" not in r: continue
        (e1, e3), (e2, e4) = r["paare"]
        A = set(in_pfad[e1]) & set(in_pfad[e3]); B = set(in_pfad[e2]) & set(in_pfad[e4])
        for ia in A:
            for ib in B:
                pa, pb = pfade[ia], pfade[ib]
                if pa["lin"] == pb["lin"] or pa["istquer"] or pb["istquer"]: continue
                (pa if pa["quer"] >= pb["quer"] else pb)["istquer"] = True
    for p in pfade:
        for i_, e in enumerate(p["k"]):
            (G.querlinie if p["istquer"] else G.strecke).add(e)
            if i_ + 1 < len(p["k"]) and not p["istquer"]:
                uebergang[(K[e]["b"], e, p["k"][i_ + 1])] = 1
    G.querlinie -= G.strecke
    G.uebergang = sorted(uebergang)


def _quer_bei(G, i, m):
    """Querlage (Meter, Nord +) der Kante i an der Kilometrierung m (Bruchteil der Länge nach der korrigierten km)."""
    k = G.K[i]; a, b = G.km[k["a"]], G.km[k["b"]]
    t = 0.5 if b - a < 1e-6 else min(1.0, max(0.0, (m - a) / (b - a)))
    q = G.geo(i); L = sum(math.dist(u, v) for u, v in zip(q, q[1:])) or 1
    ziel, s = t * L, 0.0
    for u, v in zip(q, q[1:]):
        d = math.dist(u, v)
        if s + d >= ziel and d > 0:
            r = (ziel - s) / d; p = (u[0] + r * (v[0] - u[0]), u[1] + r * (v[1] - u[1]))
            return (p[0] - 0) * G.oben[0] + p[1] * G.oben[1]
        s += d
    p = q[-1]; return p[0] * G.oben[0] + p[1] * G.oben[1]


def _kreuzen_geo(G, i, j):
    """Schneiden sich die Kanten i, j in OSM ohne gemeinsamen Knoten (Brücke/Unterführung bzw. Fenster-Projektion)?"""
    from shapely.geometry import LineString
    A, B = LineString(G.geo(i)), LineString(G.geo(j))
    if not A.intersects(B): return False
    x = A.intersection(B)
    gemeinsam = {G.K[i]["a"], G.K[i]["b"]} & {G.K[j]["a"], G.K[j]["b"]}
    for g in getattr(x, "geoms", [x]):
        if g.geom_type != "Point": continue
        if all(math.dist((g.x, g.y), G.P[n]) > 2.0 for n in gemeinsam): return True
    return False


# ---------------------------------------------------------------- 4 Layout (CP-SAT)
def layout(G, zeit=60.0, log=False, weich=(), weich_p2=False, strecke_weich=None):
    """P2 Teil B: zwei Durchgänge. (1) Modell wie P2 Teil A (Schrägen nur hintereinander, Breite leicht, ohne Zwischengeraden-Kosten);
    (2) Modell mit gestapelten Schrägen, Zwischengeraden-Kosten und schwerer Breite (REGELN 1.9/5.6), mit (1) als Startwert – die
    Lösung aus (1) ist in (2) zulässig, (2) wird also nie schlechter als (1) im Mass von (2). Ohne (1) unlösbar: nur (1)."""
    if "p2b" in AUS or "stapel" in AUS:
        return _layout(G, zeit, log, weich, weich_p2, strecke_weich)
    Lo1, info1 = _layout(G, zeit, log, weich, weich_p2, strecke_weich, extra={"stapel", "zw"}, gew=dict(breite=8))
    if not Lo1: return Lo1, info1
    sw = info1.get("strecke_hart") is not None                 # (1) musste die Strecke weich rechnen: (2) ebenso
    vl = list(getattr(G, "weich_lit", [])), list(getattr(G, "weich_p2", []))
    G.weich_lit, G.weich_p2 = [], []
    Lo2, info2 = _layout(G, zeit, log, weich, weich_p2, sw, hint=Lo1)
    if not Lo2:
        G.weich_lit, G.weich_p2 = vl
        info1["p2b"] = f"Durchgang 2 {info2['status']} – Lösung aus Durchgang 1"; return Lo1, info1
    if sw: info2["strecke_hart"] = info1["strecke_hart"]
    info2["durchgang1"] = dict(status=info1["status"], zeit_s=info1["zeit_s"], breite=Lo1["breite"])
    return Lo2, info2


def _layout(G, zeit=60.0, log=False, weich=(), weich_p2=False, strecke_weich=None, extra=(), gew=None, hint=None):
    """weich: Kantenpaare (i, j), deren Übereinander-Bedingung verletzt werden darf (sehr teuer) – P0T2, wenn ein Fenster sonst
    unlösbar ist; jede verletzte Stelle wird als Befund gemeldet (info['verletzt']).
    strecke_weich (P1): None = zuerst hart rechnen und nur, wenn das Fenster so unlösbar ist, nochmals mit den Strecken- und
    Reihenfolge-Bedingungen der Hauptgleise als (sehr teure) Kosten; jede verletzte Bedingung wird Befund (info['strecke_verletzt'])."""
    A_ = AUS | set(extra); GW_ = dict(GEWICHT, **(gew or {}))
    if strecke_weich is None:
        Lo, info = _layout(G, zeit, log, weich, weich_p2, strecke_weich=False, extra=extra, gew=gew, hint=hint)
        if Lo is None and info["status"] in ("INFEASIBLE", "UNKNOWN", "MODEL_INVALID"):
            G.weich_lit, G.weich_p2 = [], []
            Lo, info2 = _layout(G, zeit, log, weich, weich_p2, strecke_weich=True, extra=extra, gew=gew, hint=hint)
            info2["strecke_hart"] = info["status"]; info = info2
        return Lo, info
    from ortools.sat.python import cp_model
    M = cp_model.CpModel()
    ST = getattr(G, "strecke", set())
    fixl = []                                     # (Beschreibung, Literal) der weich gemachten Strecken-Bedingungen
    def fix(was):
        """Enforce-Liste einer Strecken-/Reihenfolge-Bedingung: hart, oder (strecke_weich) mit Literal und hohen Kosten"""
        if not strecke_weich: return []
        b = M.NewBoolVar(""); fixl.append((was, b)); return [b]
    N, K = G.reihe, G.K
    nk = len(K); XM = 8 * len(N) + 40; YM = 4 * nk + 20
    x = {n: M.NewIntVar(0, XM, f"x{n}") for n in N}
    y = {n: M.NewIntVar(-YM, YM, f"y{n}") for n in N}
    breite = M.NewIntVar(0, XM, "breite")
    for a, b in zip(N, N[1:]): M.Add(x[a] <= x[b])            # Reihenfolge nach Kilometrierung, mehrere Knoten auf einer Spalte erlaubt
    for ia, a in enumerate(N):                                 # …aber nie zwei Knoten auf demselben Punkt (sonst Scheinverbindung)
        for b in N[ia + 1: ia + 1 + NACHBARN]:
            gs = M.NewBoolVar(""); M.Add(x[a] == x[b]).OnlyEnforceIf(gs); M.Add(x[a] < x[b]).OnlyEnforceIf(gs.Not())
            dy_ = M.NewIntVar(0, 2 * YM, ""); M.AddAbsEquality(dy_, y[a] - y[b]); M.Add(dy_ >= 2).OnlyEnforceIf(gs)
    for n in N: M.Add(x[n] <= breite)
    # Ebenen in halben Gleisabständen: Gleisebenen gerade, Kreuzungspunkte ungerade
    L, dl, dr, hl, hr, rein, E_ = {}, {}, {}, {}, {}, {}, {}
    kreuzknoten = {n for n in G.typ if n in G.rolle and "paare" in G.rolle[n]}
    kosten = []
    verb_rein = set()                                           # Weichenverbindungen, die eine reine Schräge sein dürfen
    for i, k in enumerate(K):
        a, b = k["a"], k["b"]
        hk = M.NewIntVar(-YM // 2, YM // 2, f"h{i}"); L[i] = M.NewIntVar(-YM, YM, f"L{i}"); M.Add(L[i] == 2 * hk)
        dl[i] = M.NewIntVar(0, 2 * YM, f"dl{i}"); dr[i] = M.NewIntVar(0, 2 * YM, f"dr{i}")
        M.AddAbsEquality(dl[i], L[i] - y[a]); M.AddAbsEquality(dr[i], L[i] - y[b])
        hl[i] = M.NewBoolVar(f"hl{i}"); hr[i] = M.NewBoolVar(f"hr{i}")
        M.Add(dl[i] == 0).OnlyEnforceIf(hl[i].Not()); M.Add(dl[i] >= 1).OnlyEnforceIf(hl[i])
        M.Add(dr[i] == 0).OnlyEnforceIf(hr[i].Not()); M.Add(dr[i] >= 1).OnlyEnforceIf(hr[i])
        if a == b: continue
        # Schere: Gleis zwischen Weiche und Kreuzung/DKW darf eine einzige durchgehende Schräge sein (kein waagrechtes Stück);
        # E = Ebene, nach der die Weiche ihre Äste ordnet (bei der Schräge: die Höhe der Kreuzung)
        E_[i] = L[i]
        kz = [n_ for n_ in (a, b) if n_ in kreuzknoten]
        rolle_an = lambda n_: ("anfang" if G.rolle[n_].get("anfang") == i else "ast") if n_ in G.rolle and "anfang" in G.rolle[n_] else None
        if i in ST or k["gl"]: kz = []
        if (not kz and i not in ST and not k["gl"] and {rolle_an(a), rolle_an(b)} == {"anfang", "ast"} and "leiter" not in A_):
            # P1 (REGELN 1.9/2.3 Weichenstrasse): Gleis zwischen zwei Weichen einer Leiter als eine Schräge ohne waagrechtes Stück;
            # L = Höhe am Ast-Ende, E = Höhe am Anfang-Ende (nach E ordnet die Weiche am Ast-Ende ihre Äste)
            rein[i] = M.NewBoolVar(f"r{i}"); s_ = a if rolle_an(a) == "ast" else b; c_ = b if s_ == a else a
            M.Add(x[b] - x[a] == dl[i] + dr[i]).OnlyEnforceIf(rein[i])
            M.Add(L[i] == y[s_]).OnlyEnforceIf(rein[i])
            E_[i] = M.NewIntVar(-YM, YM, f"E{i}")
            M.Add(E_[i] == y[c_]).OnlyEnforceIf(rein[i]); M.Add(E_[i] == L[i]).OnlyEnforceIf(rein[i].Not())
        if (not kz and i not in ST and not k["gl"] and rolle_an(a) == "ast" and rolle_an(b) == "ast" and "verbrein" not in A_):
            # Daniel 11.12. 15:09 (Wettingen 4 → 5): Weichenverbindung zwischen zwei Weichenästen als eine Schräge – sonst hat sie an
            # beiden Enden eine Schräge und dazwischen mindestens MIN_TREPPE Spalten waagrecht (lange Zwischengerade, Treppe);
            # jede der beiden Weichen ordnet ihre Äste dann nach der Höhe des anderen Endes (Ew)
            rein[i] = M.NewBoolVar(f"r{i}"); verb_rein.add(i)
            M.Add(x[b] - x[a] == dl[i] + dr[i]).OnlyEnforceIf(rein[i])
            M.Add(L[i] == y[a]).OnlyEnforceIf(rein[i]); M.Add(dr[i] >= 1).OnlyEnforceIf(rein[i])
        if len(kz) == 2 and "kreuzrein" not in A_:
            # P2 Teil B (REGELN 1.9, Wettingen): Gleis zwischen zwei Kreuzungen darf eine durchgehende Schräge sein – ein Spurwechsel
            # über mehrere Gleise ist eine Gerade, keine Treppe mit Zwischengeraden; die Kreuzungen sehen dann das andere Ende (Vk)
            rein[i] = M.NewBoolVar(f"r{i}")
            M.Add(x[b] - x[a] == dl[i] + dr[i]).OnlyEnforceIf(rein[i])
            M.Add(L[i] == y[a]).OnlyEnforceIf(rein[i]); M.Add(dr[i] >= 1).OnlyEnforceIf(rein[i])
        if len(kz) == 1:
            rein[i] = M.NewBoolVar(f"r{i}"); c_ = kz[0]; s_ = b if c_ == a else a
            M.Add(x[b] - x[a] == dl[i] + dr[i]).OnlyEnforceIf(rein[i])
            M.Add(L[i] == y[s_]).OnlyEnforceIf(rein[i])                 # Schräge beginnt an der Weiche
            E_[i] = M.NewIntVar(-YM, YM, f"E{i}")
            M.Add(E_[i] == y[c_]).OnlyEnforceIf(rein[i]); M.Add(E_[i] == L[i]).OnlyEnforceIf(rein[i].Not())
            if G.typ.get(s_) == "weiche": kosten.append(GW_["dkw"] * rein[i].Not())
        flach = (MIN_GL if k["gl"] else 1)
        if "laenge" not in A_:
            if i in rein: M.Add(x[b] - x[a] >= dl[i] + dr[i] + flach).OnlyEnforceIf(rein[i].Not())
            else: M.Add(x[b] - x[a] >= dl[i] + dr[i] + flach)   # Gleis mit Nummer: sichtbares waagrechtes Stück
        # P1 Teil B (REGELN 1.11/1.14): vor einem Pfeil am Planrand ein sichtbares gerades Stück – sonst sitzt die letzte Weiche
        # auf der Pfeilspitze und ist im Plan nicht zu sehen (HT1, Killwangen Ost am Planrand)
        if any(G.typ.get(n_) == "offen" and not G.stummel(n_) for n_ in (a, b)):
            M.Add(x[b] - x[a] >= dl[i] + dr[i] + MIN_PFEIL)
        # Keine Treppe (GT, ruhe.py T7): Diagonalen an beiden Enden – dazwischen mindestens MIN_TREPPE Spalten waagrecht (> 100 px)
        M.Add(x[b] - x[a] - dl[i] - dr[i] >= MIN_TREPPE).OnlyEnforceIf([hl[i], hr[i]])
        # Pfeil am Planrand waagrecht (GP): keine Diagonale am offenen Ende
        for n_, h_ in ((a, hl[i]), (b, hr[i])):
            if G.typ.get(n_) == "offen" and not G.stummel(n_): M.Add(h_ == 0)
        w = GW_["knick_haupt"] if k["haupt"] else GW_["knick"]
        kosten += [w * hl[i], w * hr[i], GW_["diag"] * dl[i], GW_["diag"] * dr[i]]
        zw = M.NewBoolVar(""); M.Add(zw >= hl[i] + hr[i] - 1); kosten.append(GW_["zwischen_haupt" if k["haupt"] else "zwischen"] * zw)
        if i in ST:                                                # Strecke am offenen Ende (auch Stummel einer Linie) waagrecht
            for n_, h_ in ((a, hl[i]), (b, hr[i])):
                if G.typ.get(n_) == "offen": M.Add(h_ == 0)
    # P2 Teil B (REGELN 1.9, Daniel 10.12. 22:12 «mir gefallen die Zwischengeraden viel weniger»): ein waagrechtes Stück unter
    # ZW_MIN Spalten (< 40 px), an dessen beiden Enden eine Schräge weggeht – die eigene oder die eines anderen Gleises am selben
    # Knoten (Weichenast) –, ist eine Zwischengerade (wie vergleich.ruhe misst); sie kostet mehr als ein Knick im Hauptgleis.
    if "zw" not in A_:
        def schraeg_an(n_, e):
            lits = []
            for f_ in G.inz.get(n_, []):
                if K[f_]["a"] == K[f_]["b"]: continue
                lits.append(hl[f_] if K[f_]["a"] == n_ else hr[f_])
            s_ = M.NewBoolVar(""); M.AddMaxEquality(s_, lits) if lits else M.Add(s_ == 0)
            return s_
        _sch = {}
        for i, k in enumerate(K):
            a, b = k["a"], k["b"]
            if a == b: continue
            for n_ in (a, b):
                if n_ not in _sch: _sch[n_] = schraeg_an(n_, i)
            kurz = M.NewBoolVar("")
            M.Add(x[b] - x[a] - dl[i] - dr[i] <= ZW_MIN - 1).OnlyEnforceIf(kurz)
            M.Add(x[b] - x[a] - dl[i] - dr[i] >= ZW_MIN).OnlyEnforceIf(kurz.Not())
            z_ = M.NewBoolVar("")
            M.Add(z_ >= _sch[a] + _sch[b] + kurz - 2 - (rein[i] if i in rein else 0))
            kosten.append(GW_["zwischengerade"] * z_)
    def _par(v, r):
        h_ = M.NewIntVar(-YM, YM, ""); M.Add(v == 2 * h_ + r)
    glit, kzv = {}, {}                                          # (Weiche, Ast) -> «Ast gerade»; Kreuzung -> (sch, hp, Paar 1)
    L_alle = L
    def Ew(e, n_):
        """Ebene, nach der die Weiche n_ den Ast e ordnet – bei einer reinen Weichenverbindung die Höhe ihres anderen Endes"""
        if e not in verb_rein: return E_[e]
        if (e, n_) not in _ew:
            ande = K[e]["b"] if K[e]["a"] == n_ else K[e]["a"]
            v_ = M.NewIntVar(-YM, YM, "")
            M.Add(v_ == y[ande]).OnlyEnforceIf(rein[e]); M.Add(v_ == E_[e]).OnlyEnforceIf(rein[e].Not())
            _ew[(e, n_)] = v_
        return _ew[(e, n_)]
    _ew = {}
    def Vk(n_):
        """Sicht der Kreuzung n_ auf ihre Kanten: Gleisebene L, bei einer reinen Schräge die Höhe ihres anderen Endes (P2 Teil B)"""
        d_ = {}
        for e in G.inz.get(n_, []):
            if e not in rein: d_[e] = L_alle[e]; continue
            ande = K[e]["b"] if K[e]["a"] == n_ else K[e]["a"]
            v_ = M.NewIntVar(-YM, YM, "")
            # Daniel 11.12. (Wettingen, Treppe im Nebengleis): eine reine Schräge geht gerade durch die Kreuzung, egal wie weit ihr
            # anderes Ende weg ist – die Kreuzung verlangt nur die Richtung (anderes Ende mindestens so weit wie ihre Ebene ±1/±2),
            # nicht mehr «genau ein Gleis weiter»; sonst muss das Gleis zwischen zwei weit getrennten Gleisen treppen
            auf_ = M.NewBoolVar("")
            M.Add(y[ande] >= v_).OnlyEnforceIf([rein[e], auf_]); M.Add(v_ >= y[n_] + 1).OnlyEnforceIf([rein[e], auf_])
            M.Add(y[ande] <= v_).OnlyEnforceIf([rein[e], auf_.Not()]); M.Add(v_ <= y[n_] - 1).OnlyEnforceIf([rein[e], auf_.Not()])
            M.Add(v_ == L_alle[e]).OnlyEnforceIf(rein[e].Not())
            d_[e] = v_
        return collections.ChainMap(d_, L_alle)
    st_knoten = {n_ for n_, _, _ in getattr(G, "uebergang", [])}
    # Knotentypen
    for n, t in G.typ.items():
        if t == "offen":
            ks = G.inz[n]
            if G.stummel(n): pass
            elif ks and K[ks[0]]["a"] == n: M.Add(x[n] == 0)
            elif ks: M.Add(x[n] == breite)
            _par(y[n], 0)
        elif t == "prellbock":
            _par(y[n], 0)
        elif n in G.rolle and "anfang" in G.rolle[n] and "weiche" not in A_:
            r = G.rolle[n]; t_, (p, q) = r["anfang"], r["aeste"]
            _par(y[n], 0)
            # Seite nach OSM: vom Anfang aus gesehen liegt der eine Ast links (oben, wenn die Äste nach rechts gehen)
            vp, vq = G.abgang(n, p), G.abgang(n, q)
            kreuz = vp[0] * vq[1] - vp[1] * vq[0]        # > 0: q links von p
            rechts = K[p]["a"] == n                       # Äste gehen nach rechts
            # Äste nach rechts: links = oben; Äste nach links: links = unten
            q_oben_osm = (kreuz > 0) == rechts
            o = M.NewBoolVar(f"o{n}")                     # o: p oben, q unten
            for (ob, un, lit) in ((p, q, o), (q, p, o.Not())):
                M.Add(Ew(ob, n) >= y[n]).OnlyEnforceIf(lit); M.Add(Ew(un, n) <= y[n]).OnlyEnforceIf(lit)
                M.Add(Ew(ob, n) >= Ew(un, n) + 1).OnlyEnforceIf(lit)
            g1, g2 = M.NewBoolVar(""), M.NewBoolVar("")  # ein Ast gerade (eine Schere-Schräge ist nie der gerade Ast)
            for e_, g_ in ((p, g1), (q, g2)):
                M.Add(L[e_] == y[n]).OnlyEnforceIf(g_)
                if e_ in rein: M.AddImplication(g_, rein[e_].Not())
                glit[(n, e_)] = g_
            M.AddBoolOr([g1, g2])
            # Seite wie OSM (weich)
            falsch = o if q_oben_osm else o.Not()
            kosten.append(GW_["seite"] * falsch)
            # Weichenanfang gerade in die Weiche (weich)
            # Weichenanfang gerade in die Weiche (hart seit Runde 2: sonst V-Knick mit dem schrägen Ast, GW)
            # P1 Weichenstrasse (REGELN 2.3): ausser an der Strecke darf der Anfang schräg in die Weiche laufen, wenn ein Ast die
            # Schräge in derselben Richtung fortsetzt und der andere waagrecht abzweigt (Schräge läuft durch, nähere Gleise zweigen ab)
            if t_ in ST or n in st_knoten or K[t_]["gl"] or "leiter" in A_:
                if t_ in rein: M.Add(rein[t_] == 0)
                M.Add(L[t_] == y[n])
            else:
                ws, u = M.NewBoolVar(f"ws{n}"), M.NewBoolVar("")
                M.Add(L[t_] == y[n]).OnlyEnforceIf(ws.Not())
                if t_ in rein: M.AddImplication(rein[t_], ws)
                M.Add(L[t_] <= y[n] - 1).OnlyEnforceIf([ws, u]); M.Add(L[t_] >= y[n] + 1).OnlyEnforceIf([ws, u.Not()])
                for lit_o, ob, un, g_ob, g_un in ((o, p, q, g1, g2), (o.Not(), q, p, g2, g1)):
                    M.Add(Ew(ob, n) >= y[n] + 1).OnlyEnforceIf([ws, u, lit_o]); M.AddImplication(lit_o, g_un).OnlyEnforceIf([ws, u])
                    M.Add(Ew(un, n) <= y[n] - 1).OnlyEnforceIf([ws, u.Not(), lit_o]); M.AddImplication(lit_o, g_ob).OnlyEnforceIf([ws, u.Not()])
            # Hauptgleis als gerader Ast, wenn der andere Ast ein Nebengleis ist (weich)
            for h_, ne_, gh in ((p, q, g1), (q, p, g2)):
                if K[h_]["haupt"] and not K[ne_]["haupt"]: kosten.append(GW_["ast_haupt"] * gh.Not())
        elif n in G.rolle and "paare" in G.rolle[n] and "kreuz" not in A_:
            # Kreuzung/DKW in einer von zwei Formen (der Löser wählt je Ort):
            #  Schere – beide Paare schräg, Kreuzungspunkt in der Mitte zwischen zwei Ebenen (y ungerade; REGELN Durchschneidung)
            #  durch  – ein Paar bleibt waagrecht auf seiner Ebene, das andere kreuzt als Schräge über eine ganze Gleisbreite
            sch = M.NewBoolVar(f"s{n}"); hy = M.NewIntVar(-YM, YM, ""); M.Add(y[n] == 2 * hy + sch)
            L = Vk(n)                                      # Ebene, wie die Kreuzung ihre Gleise sieht (reine Schräge: anderes Ende)
            (e1, e3), (e2, e4) = G.rolle[n]["paare"]
            ein1, ein2 = (e1 if K[e1]["b"] == n else e3), (e2 if K[e2]["b"] == n else e4)
            aus1, aus2 = (e3 if ein1 == e1 else e1), (e4 if ein2 == e2 else e2)
            o = M.NewBoolVar(f"k{n}")                      # o: ein1 kommt oben an (und geht unten weg)
            for lit, (a_, b_) in ((o, (ein1, ein2)), (o.Not(), (ein2, ein1))):
                M.Add(L[a_] == y[n] + 1).OnlyEnforceIf([lit, sch]); M.Add(L[b_] == y[n] - 1).OnlyEnforceIf([lit, sch])
            for lit, (a_, b_) in ((o, (aus2, aus1)), (o.Not(), (aus1, aus2))):
                M.Add(L[a_] == y[n] + 1).OnlyEnforceIf([lit, sch]); M.Add(L[b_] == y[n] - 1).OnlyEnforceIf([lit, sch])
            hp = M.NewBoolVar(f"w{n}")                     # durch: hp = Paar 1 waagrecht, sonst Paar 2
            kzv[n] = (sch, hp, {ein1, aus1})
            for wl, (wi, wa), (si, sa), oben_ein in ((hp, (ein1, aus1), (ein2, aus2), False), (hp.Not(), (ein2, aus2), (ein1, aus1), True)):
                c = [sch.Not(), wl]
                M.Add(L[wi] == y[n]).OnlyEnforceIf(c); M.Add(L[wa] == y[n]).OnlyEnforceIf(c)
                # schräges Paar: kommt auf der einen Seite 2 über/unter an und geht auf der anderen Seite 2 unter/über weg
                # (o sagt, welches einlaufende Gleis oben ist: ist das schräge oben, kommt es von oben)
                s_oben = o if oben_ein else o.Not()
                M.Add(L[si] == y[n] + 2).OnlyEnforceIf(c + [s_oben]); M.Add(L[sa] == y[n] - 2).OnlyEnforceIf(c + [s_oben])
                M.Add(L[si] == y[n] - 2).OnlyEnforceIf(c + [s_oben.Not()]); M.Add(L[sa] == y[n] + 2).OnlyEnforceIf(c + [s_oben.Not()])
            L = L_alle
            qa, qb = _quer_bei(G, ein1, G.km[n] - 5), _quer_bei(G, ein2, G.km[n] - 5)
            kosten.append(GW_["seite"] * (o.Not() if qa > qb else o))
        else:
            _par(y[n], 0)
    # P1 Strecke ist Fixpunkt (REGELN 2.15/4.14): an jeder Weiche, an der die Strecke durchläuft und der andere Ast keine Strecke ist,
    # bleibt sie gerade (der andere Ast zweigt ab); an einer Kreuzung/DKW, deren anderes Paar keine Strecke ist, läuft sie waagrecht durch.
    # Zweigen zwei Strecken voneinander ab (Doppelspurbeginn, Abzweig einer Linie), wählt der Löser, welche gerade bleibt.
    for n, e_in, e_out in getattr(G, "uebergang", []):
        r = G.rolle.get(n, {})
        if "anfang" in r:
            ast = e_out if e_in == r["anfang"] else e_in
            anders = [f for f in r["aeste"] if f != ast]
            if anders and anders[0] not in ST and (n, ast) in glit:
                l_ = fix(f"Strecke an Weiche {n}")
                M.Add(L[ast] == y[n]).OnlyEnforceIf(l_)
                if l_: M.AddImplication(l_[0], glit[(n, ast)])
                else: M.Add(glit[(n, ast)] == 1)
        elif n in kzv:
            sch, hp, paar1 = kzv[n]
            anders = [e for pq in r.get("paare", []) for e in pq if e not in (e_in, e_out)]
            if anders and not all(e in ST for e in anders):
                l_ = fix(f"Strecke durch Kreuzung {n}")
                M.Add(sch == 0).OnlyEnforceIf(l_)
                M.Add(hp == (1 if e_in in paar1 else 0)).OnlyEnforceIf(l_)
    # Paare überlappender Kanten: ganz oben oder ganz unten (konservativ), Reihenfolge nach Geografie
    # (P1, REGELN 0.2: hart für zwei Hauptgleise, deren Querlage über die ganze Überlappung eindeutig ist; sonst Kosten nach Klasse)
    R = G.rang
    ds_paare = []
    _db = {}
    def dbereich(e, seite):
        """Höhenbereich (lo, hi) der Diagonale an Ende a (seite 0) bzw. b (1) der Kante e – zwischen Knotenhöhe und Gleisebene"""
        if (e, seite) not in _db:
            n_ = K[e]["b"] if seite else K[e]["a"]
            lo_, hi_ = M.NewIntVar(-YM, YM, ""), M.NewIntVar(-YM, YM, "")
            M.AddMinEquality(lo_, [y[n_], L[e]]); M.AddMaxEquality(hi_, [y[n_], L[e]])
            _db[(e, seite)] = (lo_, hi_)
        return _db[(e, seite)]
    def ybereich(e):
        """Höhenbereich (lo, hi) der ganzen Kante e (Knoten und Gleisebene)"""
        if ("k", e) not in _db:
            lo_, hi_ = M.NewIntVar(-YM, YM, ""), M.NewIntVar(-YM, YM, "")
            M.AddMinEquality(lo_, [y[K[e]["a"]], y[K[e]["b"]], L[e]]); M.AddMaxEquality(hi_, [y[K[e]["a"]], y[K[e]["b"]], L[e]])
            _db[("k", e)] = (lo_, hi_)
        return _db[("k", e)]
    iv = [(min(R[k["a"]], R[k["b"]]), max(R[k["a"]], R[k["b"]])) for k in K]
    npaar = 0; G.kreuzpaare = []
    for i in range(nk):
        for j in range(i + 1, nk):
            lo, hi = max(iv[i][0], iv[j][0]), min(iv[i][1], iv[j][1])
            if lo >= hi: continue
            if K[i]["a"] == K[i]["b"] or K[j]["a"] == K[j]["b"]: continue
            gem = {K[i]["a"], K[i]["b"]} & {K[j]["a"], K[j]["b"]}
            if _kreuzen_geo(G, i, j):
                G.kreuzpaare.append((i, j))
                u = M.NewBoolVar(""); M.Add(L[i] >= L[j] + 2).OnlyEnforceIf(u); M.Add(L[j] >= L[i] + 2).OnlyEnforceIf(u.Not())
                continue
            npaar += 1
            def ende_innen(e, f_):
                """Endknoten von e strikt im Rangintervall von f_ (ohne gemeinsame Knoten)"""
                return [n for n in (K[e]["a"], K[e]["b"]) if n not in gem and iv[f_][0] < R[n] < iv[f_][1]]
            o = M.NewBoolVar(f"u{i}_{j}")                 # o: i oben
            ob, un = o, o.Not()
            if (i, j) in weich or (j, i) in weich:
                ok = M.NewBoolVar(f"ok{i}_{j}"); kosten.append(GW_["verletzt"] * ok.Not()); G.weich_lit = getattr(G, "weich_lit", []) + [((i, j), ok)]
                ob, un = M.NewBoolVar(""), M.NewBoolVar("")
                for l2, l1 in ((ob, o), (un, o.Not())):
                    M.AddBoolAnd([l1, ok]).OnlyEnforceIf(l2); M.AddBoolOr([l1.Not(), ok.Not()]).OnlyEnforceIf(l2.Not())
            if DIAG: aij = M.NewBoolVar(f"A{i}_{j}"); M.AddAssumption(aij); DIAGL[aij.Index()] = (i, j)
            for e, f_, lit in (() if "paar" in A_ else ((i, j, ob), (j, i, un))):
                # Abstand 1 halbe Ebene genügt: Gleisebenen sind gerade, also ergibt das zwischen zwei Gleisen immer 2;
                # nur Kreuzungspunkte (ungerade) dürfen eine halbe Ebene neben einem Gleis liegen
                nr = [rein[g].Not() for g in (e, f_) if g in rein]       # Bedingungen über L nur, wo das Gleis ein waagrechtes Stück hat
                if "p1" not in A_: M.Add(L[e] >= L[f_] + 1).OnlyEnforceIf([lit] + nr)
                p2w = []
                if weich_p2 and (ende_innen(e, f_) or ende_innen(f_, e)):     # P0T2: Endpunkt im Bereich des anderen Gleises darf (teuer) auf der falschen Seite liegen
                    ok2 = M.NewBoolVar(""); kosten.append(GW_["verletzt"] // 4 * ok2.Not()); p2w = [ok2]
                    G.weich_p2 = getattr(G, "weich_p2", []) + [((e, f_), ok2)]
                for n in (ende_innen(e, f_) if "p2" not in A_ else []):
                    M.Add(y[n] >= L[f_] + 1).OnlyEnforceIf([lit] + p2w + ([rein[f_].Not()] if f_ in rein else []) + ([aij] if DIAG else []))
                for n in (ende_innen(f_, e) if "p2" not in A_ else []):
                    M.Add(y[n] <= L[e] - 1).OnlyEnforceIf([lit] + p2w + ([rein[e].Not()] if e in rein else []) + ([aij] if DIAG else []))
                # reine Schräge: liegt ganz zwischen ihren Endpunkten – beide (ausser dem gemeinsamen) gegen das andere Gleis
                if e in rein:
                    for n in (K[e]["a"], K[e]["b"]):
                        if n in gem: continue
                        if f_ in rein: M.Add(y[n] >= E_[f_] + 1).OnlyEnforceIf([lit, rein[e], rein[f_]])
                        M.Add(y[n] >= L[f_] + 1).OnlyEnforceIf([lit, rein[e]] + ([rein[f_].Not()] if f_ in rein else []))
                if f_ in rein:
                    for n in (K[f_]["a"], K[f_]["b"]):
                        if n in gem: continue
                        M.Add(y[n] <= L[e] - 1).OnlyEnforceIf([lit, rein[f_]] + ([rein[e].Not()] if e in rein else []))
                for n in (gem if "p4" not in A_ else []): M.Add(Ew(e, n) >= y[n]).OnlyEnforceIf(lit); M.Add(Ew(f_, n) <= y[n]).OnlyEnforceIf(lit)
            # Diagonalen zweier Kanten liegen nicht über derselben Spalte (ausser beide am gemeinsamen Knoten – dort gehen sie auseinander)
            # P2 Teil B (REGELN 5.6/1.9, Daniel 10.12. «Längenentwicklung»): … oder sie liegen ganz über-/untereinander (Höhenbereiche
            # getrennt) – sonst stehen alle Schrägen eines Bahnhofs hintereinander und der Bahnhof wird so lang wie ihre Summe
            def diags(e):
                return [(K[e]["a"], x[K[e]["a"]], x[K[e]["a"]] + dl[e], hl[e], *dbereich(e, 0)),
                        (K[e]["b"], x[K[e]["b"]] - dr[e], x[K[e]["b"]], hr[e], *dbereich(e, 1))]
            for (na, a0, a1, ha, alo, ahi) in (diags(i) if "diag" not in A_ else []):
                for (nb, b0, b1, hb, blo, bhi) in diags(j):
                    if na == nb and na in gem: continue
                    if "stapel" in A_:
                        z = M.NewBoolVar("")
                        M.Add(a1 <= b0).OnlyEnforceIf([z, ha, hb]); M.Add(b1 <= a0).OnlyEnforceIf([z.Not(), ha, hb])
                        continue
                    z = [M.NewBoolVar("") for _ in range(4)]
                    M.AddBoolOr(z).OnlyEnforceIf([ha, hb])
                    M.Add(a1 <= b0).OnlyEnforceIf(z[0]); M.Add(b1 <= a0).OnlyEnforceIf(z[1])
                    M.Add(ahi + STAPEL <= blo).OnlyEnforceIf(z[2]); M.Add(bhi + STAPEL <= alo).OnlyEnforceIf(z[3])
            # Diagonale eines Endes ausserhalb der Überlappung ist fertig, bevor die andere Kante beginnt bzw. nach ihrem Ende
            # P2 Teil B: … oder die Diagonale liegt ganz über/unter der anderen Kante (Höhenbereich getrennt) – dann darf sie über ihr liegen
            for e, f_ in (((i, j), (j, i)) if "aussen" not in A_ else ()):
                a, b = K[e]["a"], K[e]["b"]
                for n_, seite, bed in ((a, 0, lambda: x[a] + dl[e] <= x[G.reihe[iv[f_][0]]]), (b, 1, lambda: x[b] - dr[e] >= x[G.reihe[iv[f_][1]]])):
                    if n_ in gem or not ((seite == 0 and R[a] < iv[f_][0]) or (seite == 1 and R[b] > iv[f_][1])): continue
                    if "stapel" in A_: M.Add(bed()); continue
                    lo_, hi_ = dbereich(e, seite); flo, fhi = ybereich(f_)
                    z = [M.NewBoolVar("") for _ in range(3)]; M.AddBoolOr(z)
                    M.Add(bed()).OnlyEnforceIf(z[0]); M.Add(lo_ >= fhi + 1).OnlyEnforceIf(z[1]); M.Add(hi_ + 1 <= flo).OnlyEnforceIf(z[2])
            ka, kb = G.km[G.reihe[lo]], G.km[G.reihe[hi]]
            m = (ka + kb) / 2
            qi, qj = _quer_bei(G, i, m), _quer_bei(G, j, m)
            falsch = o.Not() if qi > qj else o
            if K[i]["haupt"] and K[j]["haupt"]:
                proben = [_quer_bei(G, i, t) - _quer_bei(G, j, t) for t in (ka + 0.2 * (kb - ka), m, ka + 0.8 * (kb - ka))]
                if all(d_ > 3 for d_ in proben) or all(d_ < -3 for d_ in proben):
                    l_ = fix(f"Reihenfolge Hauptgleise {i}/{j}")
                    M.AddBoolOr([falsch.Not()]).OnlyEnforceIf(l_)
                elif abs(qi - qj) > 0.5: kosten.append(GW_["geo_haupt"] * falsch)
                # Doppelspur (REGELN 1.4): zwei Strecken derselben Linie 3–6,5 m nebeneinander → 1 Ebene (2 halbe) auseinander
                if i in ST and j in ST and K[i]["linie"] and K[i]["linie"] == K[j]["linie"] and all(3 <= abs(d_) <= 6.5 for d_ in proben):
                    ds_paare.append((i, j))
            elif abs(qi - qj) > 0.5:
                kosten.append(GW_["geo_misch" if (K[i]["haupt"] or K[j]["haupt"]) else "geo_neben"] * falsch)
    for i, j in ds_paare:
        d_ = M.NewIntVar(0, 2 * YM, ""); M.AddAbsEquality(d_, L[i] - L[j]); kosten.append(GW_["doppelspur"] * (d_ - 2))
    kosten += [GW_["strecke_weich"] * b.Not() for _, b in fixl]
    # Strecke durch den Bahnhof waagrecht: mittlere Höhe der offenen Enden einer Linie links = rechts
    enden = collections.defaultdict(lambda: ([], []))
    for n, t in G.typ.items():
        if t != "offen" or not G.inz[n]: continue
        k = K[G.inz[n][0]]
        if k["linie"] and k["haupt"]: enden[k["linie"]][0 if k["a"] == n else 1].append(n)
    for lin, (li, re_) in enden.items():
        if not li or not re_: continue
        # nur, wo die Linie geografisch etwa waagrecht durchläuft (Linie 430 Konolfingen kreuzt quer: Steffisburg Süd, Hasle Nord)
        if abs(sum(G.q[n] for n in li) / len(li) - sum(G.q[n] for n in re_) / len(re_)) > 100: continue
        d = M.NewIntVar(0, 4 * YM * len(li) * len(re_), "")
        M.AddAbsEquality(d, len(re_) * sum(y[n] for n in li) - len(li) * sum(y[n] for n in re_))
        kosten.append(GW_["linie"] * d)
    # P1 Teil B (REGELN 4.1/4.5): Gleisfolge am Port vom schon gelösten Nachbarfenster als feste Vorgabe (G.folge: y[n1] < y[n2])
    for n1, n2 in getattr(G, "folge", []):
        if n1 in y and n2 in y: M.Add(y[n1] < y[n2])
    # P2 Teil A (REGELN 1.17/1.18/1.7): Perronbalken auf dem waagrechten Stück seines Gleises, Perronseite frei
    bars = perrons.bedingungen(G, M, x, y, L, dl, dr, kosten, YM, XM)
    ymax, ymin = M.NewIntVar(-YM, YM, "ymax"), M.NewIntVar(-YM, YM, "ymin")
    M.AddMaxEquality(ymax, [L[i] for i in range(nk)] + [y[n] for n in N]); M.AddMinEquality(ymin, [L[i] for i in range(nk)] + [y[n] for n in N])
    kosten += [GW_["hoehe"] * (ymax - ymin), GW_["breite"] * breite]
    M.Minimize(sum(kosten))
    if hint:                                                   # P2 Teil B: Lösung aus Durchgang 1 als Startwert
        for n in N:
            if n in hint["x"]: M.AddHint(x[n], hint["x"][n]); M.AddHint(y[n], hint["y"][n])
        for i in range(nk):
            if i in hint["L"]: M.AddHint(L[i], hint["L"][i])
        for ip, (lo_, hi_) in bars.items():
            if ip in hint.get("perron", {}): M.AddHint(lo_, hint["perron"][ip][0]); M.AddHint(hi_, hint["perron"][ip][1])
        M.AddHint(breite, hint["breite"])
    S = cp_model.CpSolver(); S.parameters.max_time_in_seconds = zeit; S.parameters.num_workers = 8
    S.parameters.log_search_progress = log; S.parameters.random_seed = 1
    if DIAG: S.parameters.cp_model_presolve = False; S.parameters.num_workers = 1      # Konfliktkern genauer (P0T2)
    t0 = time.time(); st = S.Solve(M)
    info = dict(status=S.StatusName(st), zeit_s=round(time.time() - t0, 1), kosten=S.ObjectiveValue() if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None,
                schranke=S.BestObjectiveBound(), knoten=len(N), kanten=nk, paare=npaar, kreuzpaare=len(G.kreuzpaare))
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        if DIAG and st == cp_model.INFEASIBLE:
            info["konflikt"] = [DIAGL[a] for a in S.SufficientAssumptionsForInfeasibility() if a in DIAGL]
            G.diag_paare = info["konflikt"]
        return None, info
    info["verletzt"] = [ij for ij, ok in getattr(G, "weich_lit", []) if not S.Value(ok)] + [ij for ij, ok in getattr(G, "weich_p2", []) if not S.Value(ok)]
    info["strecke_kanten"] = len(ST); info["doppelspur_paare"] = len(ds_paare)
    if strecke_weich: info["strecke_verletzt"] = [w_ for w_, b in fixl if not S.Value(b)]
    X = {n: S.Value(x[n]) for n in N}; Y = {n: S.Value(y[n]) for n in N}
    LL = {i: S.Value(L[i]) for i in range(nk)}
    info["perrons"] = len(bars); info["perron_flaechen"] = getattr(G, "perron_flaechen", 0)
    return dict(x=X, y=Y, L=LL, breite=S.Value(breite), perron={ip: (S.Value(a), S.Value(b)) for ip, (a, b) in bars.items()}), info


# ---------------------------------------------------------------- 5 Zeichnen
GRUEN, SCHWARZ, BRAUN = "#00862f", "#111", "#9a5b1e"
SX, SY, RAND = 7.0, 12.0, 60.0            # px je Spalte, px je halbe Ebene (Gleisabstand 24 px), Rand – Schräge überall atan(12/7) ≈ 60°
NACHBARN = 24                             # Knotenpaare (in Reihenfolge), die nicht auf denselben Punkt fallen dürfen
MIN_TREPPE = 15                           # Spalten waagrecht zwischen zwei Diagonalen einer Kante (15 × 7 px > 100 px, T7)
MIN_PFEIL = 4                             # Spalten gerade vor einem Pfeil am Planrand (P1 Teil B, REGELN 1.11)
MIN_GL = 6                                # Spalten waagrecht für ein Gleis mit Nummer (Perrongleis)
ZW_MIN = 6                                # P2 Teil B: Spalten waagrecht, ab denen ein Stück keine Zwischengerade ist (6 × 7 px > 40 px)
STAPEL = 2                                # P2 Teil B: halbe Ebenen frei zwischen zwei Schrägen über denselben Spalten (ein Gleisabstand)


def _punkte_kante(G, Lo, i):
    k = G.K[i]; a, b = k["a"], k["b"]
    xa, ya, xb, yb, l = Lo["x"][a], Lo["y"][a], Lo["x"][b], Lo["y"][b], Lo["L"][i]
    q = [(xa, ya)]
    if l != ya: q.append((xa + abs(l - ya), l))
    if l != yb: q.append((xb - abs(l - yb), l))
    q.append((xb, yb))
    out = []
    for p in q:
        if not out or out[-1] != p: out.append(p)
    return out


def _px(Lo, ymax):
    return lambda p: (RAND + p[0] * SX, RAND + (ymax - p[1]) * SY)


def _rund(pts, r=6.0):
    """Pfad mit Ausrundung an jeder Ecke (Q-Kurve), Ecken der Gleisgeometrie bleiben Kontrollpunkt (wie spurplan_schema)."""
    if len(pts) < 3: return "M" + "L".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts)
    d = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        l1, l2 = math.dist(a, b), math.dist(b, c); rr = min(r, l1 / 2, l2 / 2)
        p1 = (b[0] + (a[0] - b[0]) * rr / l1, b[1] + (a[1] - b[1]) * rr / l1)
        p2 = (b[0] + (c[0] - b[0]) * rr / l2, b[1] + (c[1] - b[1]) * rr / l2)
        d.append(f"L{p1[0]:.1f},{p1[1]:.1f}Q{b[0]:.1f},{b[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    d.append(f"L{pts[-1][0]:.1f},{pts[-1][1]:.1f}")
    return "".join(d)


def zeichnen(G, Lo, titel, tf=None, teile_nur=False, ohne_pfeil=()):
    """tf: Abbildung Fenster-px → Plan-px (P0T2: Fenster in der Region gedreht und verschoben); teile_nur: Bausteine als dict."""
    ymax = max(list(Lo["y"].values()) + list(Lo["L"].values())); ymin = min(list(Lo["y"].values()) + list(Lo["L"].values()))
    px0 = _px(Lo, ymax)
    px = (lambda p: tf(px0(p))) if tf else px0
    W = RAND * 2 + Lo["breite"] * SX; H = RAND * 2 + (ymax - ymin) * SY + 50
    pfade = collections.defaultdict(list); ids, pfeile, punkte, luecken, fluegel = [], [], [], [], []
    farbe = lambda k: BRAUN if k["meter"] else (GRUEN if k["haupt"] else SCHWARZ)
    breite = lambda k: 3.6 if k["haupt"] else 1.6
    gez = {}; netz_knoten = {}
    for i, k in enumerate(G.K):
        if k["a"] == k["b"]: continue
        q = [px(p) for p in _punkte_kante(G, Lo, i)]; gez[i] = q
        pfade[(farbe(k), breite(k))].append(_rund(q))
        # ID-Schicht: Polylinie je OSM-Way, nach Länge anteilig auf die gezeichnete Kante gelegt
        ns = k["nodes"]; gm = [0.0]
        for u, v in zip(ns, ns[1:]): gm.append(gm[-1] + math.dist(G.P[u], G.P[v]))
        T = gm[-1] or 1
        # Way-Grenzen entlang der Knotenfolge
        O = G.O; teile = []; cur = None; start = 0.0
        for idx in range(len(ns) - 1):
            u, v = ns[idx], ns[idx + 1]
            w = next((w for w in k["ways"] if u in O["W"][w] and v in O["W"][w] and abs(O["W"][w].index(u) - O["W"][w].index(v)) == 1), None)
            if w != cur:
                if cur is not None: teile.append((cur, start / T, gm[idx] / T))
                cur, start = w, gm[idx]
        if cur is not None: teile.append((cur, start / T, 1.0))
        for w, t0, t1 in teile:
            seg = _teilstueck(q, t0, t1)
            if len(seg) >= 2:
                gl = f' data-gl="{k["gl"]}"' if k["gl"] else ""
                ids.append(f'<polyline points="{",".join(f"{a:.0f},{b:.0f}" for a, b in seg)}"{gl} data-w="{w}"/>')
    for n, t in G.typ.items():
        p = px((Lo["x"][n], Lo["y"][n]))
        if t == "prellbock":
            k = G.K[G.inz[n][0]]
            punkte.append(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="3.2" fill="{BRAUN if k["meter"] else SCHWARZ}"/>')
        elif t == "offen" and n not in ohne_pfeil:
            i = G.inz[n][0]; q = gez.get(i)
            if not q: continue
            s, v = (q[0], q[1]) if G.K[i]["a"] == n else (q[-1], q[-2])
            d = (s[0] - v[0], s[1] - v[1]); L_ = math.hypot(*d) or 1; d = (d[0] / L_, d[1] / L_); nrm = (-d[1], d[0])
            spitze = (s[0] + 9 * d[0], s[1] + 9 * d[1]); a = (s[0] + 4 * nrm[0], s[1] + 4 * nrm[1]); b = (s[0] - 4 * nrm[0], s[1] - 4 * nrm[1])
            k = G.K[i]
            pfade[(farbe(k), breite(k))].append(f"M{s[0]:.1f},{s[1]:.1f}L{spitze[0] - 2 * d[0]:.1f},{spitze[1] - 2 * d[1]:.1f}")
            pfeile.append(f'<path data-pfeil="1" d="M{a[0]:.1f},{a[1]:.1f}L{spitze[0]:.1f},{spitze[1]:.1f}L{b[0]:.1f},{b[1]:.1f}Z" fill="{farbe(k)}"/>')
        if t == "dkw":                                   # DKW-Symbol: zwei Bögen (wie spurplan_schema, halbtransparent)
            for sg in (1, -1):
                punkte.append(f'<path d="M{p[0] - 6:.1f},{p[1] + sg * 5:.1f}Q{p[0]:.1f},{p[1] + sg * 1.5:.1f} {p[0] + 6:.1f},{p[1] + sg * 5:.1f}" '
                              f'fill="none" stroke="{SCHWARZ}" stroke-width="1.2" stroke-opacity="0.6"/>')
        if t in ("kreuzung", "dkw"): netz_knoten[str(n)] = dict(x=round(p[0], 1), y=round(p[1], 1), typ="railway_crossing" if t == "kreuzung" else "double_slip")
        if t in ("weiche", "prellbock", "kreuzung", "dkw"):
            tt = {"weiche": "switch", "dkw": "switch", "prellbock": "buffer_stop", "kreuzung": "railway_crossing"}[t]
            if G.O["NT"].get(n, {}).get("railway") in ("switch", "buffer_stop", "railway_crossing"):
                ids.append(f'<ellipse cx="{p[0]:.0f}" cy="{p[1]:.0f}" rx="5" data-n="{n}" data-t="{tt}"/>')
    # Niveautrennung: Kante mit bridge/tunnel/layer über der anderen – Lücke im unteren Gleis und Flügel (REGELN Kreuzung ohne Verbindung)
    from shapely.geometry import LineString
    for i, j in getattr(G, "kreuzpaare", []):
        if i not in gez or j not in gez: continue
        A, B = LineString(gez[i]), LineString(gez[j])
        x_ = A.intersection(B)
        oben_ = i if G.K[i]["bruecke"] and not G.K[j]["bruecke"] else j
        unten_ = j if oben_ == i else i
        for g in getattr(x_, "geoms", [x_]):
            if g.geom_type != "Point": continue
            U = LineString(gez[unten_]); t = U.project(g)
            a, b = U.interpolate(max(0, t - 7)), U.interpolate(min(U.length, t + 7))
            luecken.append(f'<path d="M{a.x:.1f},{a.y:.1f}L{b.x:.1f},{b.y:.1f}" stroke="#fff" stroke-width="7"/>')
            O_ = LineString(gez[oben_]); t2 = O_.project(g)
            c, d = O_.interpolate(max(0, t2 - 7)), O_.interpolate(min(O_.length, t2 + 7))
            v = (d.x - c.x, d.y - c.y); L_ = math.hypot(*v) or 1; v = (v[0] / L_, v[1] / L_); nr = (-v[1], v[0])
            for sgn in (1, -1):
                o_ = (sgn * 5 * nr[0], sgn * 5 * nr[1])
                p0 = (c.x + o_[0] - 3 * v[0] + 3 * sgn * nr[0], c.y + o_[1] - 3 * v[1] + 3 * sgn * nr[1])
                p1 = (c.x + o_[0], c.y + o_[1]); p2 = (d.x + o_[0], d.y + o_[1])
                p3 = (d.x + o_[0] + 3 * v[0] + 3 * sgn * nr[0], d.y + o_[1] + 3 * v[1] + 3 * sgn * nr[1])
                fluegel.append(f'<path data-fluegel="1" d="M{p0[0]:.1f},{p0[1]:.1f}L{p1[0]:.1f},{p1[1]:.1f}L{p2[0]:.1f},{p2[1]:.1f}L{p3[0]:.1f},{p3[1]:.1f}" stroke="{SCHWARZ}" stroke-width="1.2"/>')
    pbalken, schilder = perrons.zeichnen(G, Lo, px, farbe, SX, SY)      # P2 Teil A: Perrons und Gleisnummern (REGELN 1.17–1.20)
    if teile_nur:
        G.netz = dict(knoten=netz_knoten)
        return dict(pfade=pfade, luecken=luecken, fluegel=fluegel, pfeile=pfeile, punkte=punkte, ids=ids, gez=gez,
                    perrons=pbalken, schilder=schilder)
    teile = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" font-family="Fira Sans, Source Sans 3, Helvetica, Arial, sans-serif">',
             '<rect width="100%" height="100%" fill="#fff"/>'] + pbalken + ['<g fill="none" stroke-linecap="round" stroke-linejoin="round">']
    # Hauptgleise zuletzt (oben), Lücken dazwischen
    for (c, w), ds in sorted(pfade.items(), key=lambda kv: kv[0][1]):
        if c == GRUEN: continue
        teile.append(f'<path d="{" ".join(ds)}" stroke="{c}" stroke-width="{w}"/>')
    teile += luecken
    for (c, w), ds in pfade.items():
        if c == GRUEN: teile.append(f'<path d="{" ".join(ds)}" stroke="{c}" stroke-width="{w}"/>')
    teile += fluegel + ["</g>"] + pfeile + punkte + schilder
    teile.append(f'<text x="{W / 2:.0f}" y="{H - 18:.0f}" font-size="28" font-weight="700" text-anchor="middle" fill="{GRUEN}">{titel} – Pilot SAT</text>')
    teile.append('<g class="osm-ids" fill="none" stroke="#000" stroke-opacity="0" stroke-width="6" pointer-events="stroke">' + "".join(ids) + "</g>")
    teile.append("</svg>")
    G.netz = dict(knoten=netz_knoten)
    return "\n".join(teile)


def _teilstueck(q, t0, t1):
    from shapely.geometry import LineString
    if t1 - t0 < 1e-6: return []
    Ls = LineString(q); L = Ls.length
    a, b = t0 * L, t1 * L
    out = [Ls.interpolate(a).coords[0]]
    s = 0.0
    for u, v in zip(q, q[1:]):
        s += math.dist(u, v)
        if a < s < b: out.append(v)
    out.append(Ls.interpolate(b).coords[0])
    return out


# ---------------------------------------------------------------- Lauf
def lauf(station, osm, out, zeit=60.0, O=None):
    cfg = json.load(open(os.path.join(HERE, "stationen.json")))["stationen"][station]
    O = O or osm_laden(osm)
    G = Graph(O, cfg["ways"], cfg["knoten"])
    richtung(G)
    Lo, info = layout(G, zeit=zeit)
    os.makedirs(out, exist_ok=True)
    info["befunde_topologie"] = G.befunde
    info["typen"] = dict(collections.Counter(G.typ.values()))
    if Lo:
        open(os.path.join(out, f"{station}.svg"), "w").write(zeichnen(G, Lo, cfg["name"]))
        json.dump(G.netz, open(os.path.join(out, f"{station}_netz.json"), "w"))
    json.dump(info, open(os.path.join(out, f"{station}_layout.json"), "w"), ensure_ascii=False, indent=1)
    return info


if __name__ == "__main__":
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    print(json.dumps(lauf(sys.argv[1], arg("--osm"), arg("--out", "/tmp/pilot"), float(arg("--zeit", 60))), ensure_ascii=False, indent=1))

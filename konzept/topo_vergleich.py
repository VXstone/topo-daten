"""SK1 (1): Topologie-Graph Pilot vs. alter Kern je Stelle der T0-Inventur (Daniel 12.12.2026, schritte.json SK1).

Frage je Stelle: entsteht der Fehler schon beim Holen der Topologie (Graph) oder erst beim Zeichnen?

  alter Graph  = was der alte Kern als Topologie gezeichnet hat: ID-Schicht des Plans (Polylinien mit OSM-Ways, Ellipsen mit
                 Weichen-/Prellbock-Knoten, data-hand = Handlinie/Override). Der alte Kern baut Verbindungen aus Geometrie
                 (flache/steile Segmente, Ketten), nicht aus Knoten.
  Pilot-Graph  = pilot/sat_layout.Graph auf denselben OSM-Ways (Knoten-Graph: Weiche = Knoten mit 3 Ästen, Kreuzung/DKW 4,
                 Prellbock, offenes Ende); der Pilot zeichnet keine Kreuzung ohne Kreuzungsknoten (harte Bedingung).
  OSM          = Wahrheit (gemeinsamer Knoten, Geometrie schneidet, bridge/tunnel/layer).

Ergebnis je Stelle: ort ∈ {graph_alt, zeichnen, handlinie, osm, keine_ids, hinweis} und pilot ∈ {ok, gleich, ?}.
Nur Lesen, keine Änderung am Kern. Aufruf:
  python3 konzept/topo_vergleich.py <inventur.json> <plaene-ordner> <osm_ids-ordner> <schweiz_bahn.json.gz> <pilot-ordner> <aus.json>
"""
import collections, json, math, os, re, sys

INV, PLAENE, OSMIDS, OSM, PILOT, AUS = sys.argv[1:7]
sys.path.insert(0, PILOT)
import sat_layout as SL                                         # noqa: E402

O = SL.osm_laden(OSM)
W, WT, WG, NT, AN = O["W"], O["WT"], O["WG"], O["NT"], O["an"]
GEO = {}
for w, ns in W.items():
    for n, g in zip(ns, WG[w]):
        if g: GEO.setdefault(n, g)
KX = lambda lat: 111320 * math.cos(math.radians(lat))
def m(a, b): return math.hypot((a[1] - b[1]) * KX(a[0]), (a[0] - b[0]) * 110540)


# ------------------------------------------------------------ ID-Schicht des alten Kerns
def schicht(plan):
    p = os.path.join(PLAENE, plan + ".svg")
    if not os.path.exists(p): return None
    s = open(p).read()
    L, E = [], []
    for t in re.findall(r"<polyline[^>]*>", s):
        w = re.search(r'data-w="([^"]*)"', t)
        if not w: continue
        pts = [float(v) for v in re.search(r'points="([^"]*)"', t).group(1).replace(",", " ").split()]
        q = list(zip(pts[0::2], pts[1::2]))
        ws = [int(v) for v in w.group(1).split() if v.isdigit()]
        L.append(dict(q=q, ways=ws, hand="data-hand" in t, strecke=w.group(1).strip() == "S"))
    for t in re.findall(r"<ellipse[^>]*data-n[^>]*>", s):
        n = int(re.search(r'data-n="(-?\d+)"', t).group(1))
        E.append(dict(n=n, x=float(re.search(r'cx="([-\d.]+)"', t).group(1)), y=float(re.search(r'cy="([-\d.]+)"', t).group(1)),
                      t=(re.search(r'data-t="([^"]*)"', t) or [None, ""])[1]))
    if not L: return None
    return dict(L=L, E=E, knoten={e["n"] for e in E}, ways=set(w for l in L for w in l["ways"]))


def d_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(a[0] + t * dx - p[0], a[1] + t * dy - p[1])
def d_line(p, q): return min(d_seg(p, a, b) for a, b in zip(q, q[1:])) if len(q) > 1 else math.dist(p, q[0])
def nah(S, p, r): return [l for l in S["L"] if d_line(p, l["q"]) <= r]


# ------------------------------------------------------------ OSM-Fragen
def gemeinsam(A, B):
    na = {n for w in A if w in W for n in W[w]}; nb = {n for w in B if w in W for n in W[w]}
    return na & nb
def niveau(w): t = WT.get(w, {}); return bool(t.get("bridge") or t.get("tunnel") or t.get("layer") not in (None, "0"))
def _sx(a, b, c, d):
    def o(p, q, r): return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0
def osm_schnitt(A, B):
    """Schneiden sich Ways aus A und B in OSM geometrisch (ohne gemeinsamen Knoten)? → (ja, niveau)"""
    for a in A:
        ga = [g for g in WG.get(a, []) if g]
        for b in B:
            if a == b: continue
            gb = [g for g in WG.get(b, []) if g]
            for p, q in zip(ga, ga[1:]):
                for r, s in zip(gb, gb[1:]):
                    if _sx(p, q, r, s): return True, niveau(a) or niveau(b)
    return False, False
def weiche(n): return NT.get(n, {}).get("railway") == "switch"


# ------------------------------------------------------------ Pilot-Graph je Plan
_PG = {}
def pilot_graph(plan, S):
    if plan in _PG: return _PG[plan]
    ways = [w for w in S["ways"] if w in W]
    innen = {n for w in ways for n in W[w]}
    try:
        G = SL.Graph(O, ways, [n for n in innen if weiche(n)], innen_menge=innen)
        SL.richtung(G)
    except Exception as e:                                       # noqa: BLE001
        G = None; print("Pilot-Graph", plan, e, file=sys.stderr)
    _PG[plan] = G
    return G
def pilot_kanten_an(G, n): return [G.K[i] for i in G.inz.get(n, [])] if G else []


# ------------------------------------------------------------ Einordnung
def einordnen(r, S):
    regel, p = r["regel"], (r["x"], r["y"])
    if regel == "Pin": return pin(r)
    if S is None:
        return "keine_ids", "?", "Plan ohne ID-Schicht (Bern/Basel/Thun nicht aus dem Code) – Stelle nicht einer OSM-ID zuordenbar"
    G = pilot_graph(r["plan"], S)
    if regel in ("GS", "HT7"):
        L = nah(S, p, 5)
        if any(l["hand"] for l in L):
            return "handlinie", "ok", "eine der Linien ist Handlinie/Override (alter Graph von Hand) – Pilot ohne Handlinie"
        if any(l["strecke"] for l in L) and len([l for l in L if not l["strecke"]]) < 2:
            return "graph_alt", "ok", "Streckengleis ohne Way je Gleis (Region, data-w=S): Lage aus Geometrie, nicht aus dem Graph"
        if len(L) < 2: return "ohne_id", "ok", "Partnerlinie ohne OSM-ID: der alte Kern zeichnet hier einen Strich, der nicht aus dem Graph kommt"
        paare = [(a, b) for i, a in enumerate(L) for b in L[i + 1:] if set(a["ways"]) != set(b["ways"])]
        if not paare: return "zeichnen", "ok", "zwei Stücke derselben Way-Kette schneiden sich – reine Zeichnung"
        a, b = paare[0]; A, B = (set(a["ways"]) - set(b["ways"])) or set(a["ways"]), (set(b["ways"]) - set(a["ways"])) or set(b["ways"])
        gm = gemeinsam(A, B)
        if gm:
            sw = [n for n in gm if weiche(n)]
            if sw and not (set(sw) & S["knoten"]):
                return "graph_alt", "ok", f"in OSM verbunden (Weiche {sw[0]}), der alte Kern hat die Weiche nicht im Graph und zeichnet eine Kreuzung"
            return "zeichnen", "ok", "in OSM verbunden, Weiche im alten Graph vorhanden – Verbindung erst beim Zeichnen verloren"
        ja, niv = osm_schnitt(A, B)
        if ja and niv: return "zeichnen", "gleich", "echte Niveautrennung in OSM (bridge/tunnel/layer) – Lücke/Portal fehlt beim Zeichnen (Pilot zeichnet sie auch nicht)"
        if ja: return "osm", "gleich", "OSM-Ways schneiden sich ohne gemeinsamen Knoten und ohne Niveautag – OSM-Verdacht"
        return "zeichnen", "ok", "in OSM keine Kreuzung – Reihenfolge erst beim Zeichnen falsch (im Pilot harte Bedingung)"
    if regel == "GE":
        L = sorted(S["L"], key=lambda l: min(math.dist(p, l["q"][0]), math.dist(p, l["q"][-1])))
        if not L or min(math.dist(p, L[0]["q"][0]), math.dist(p, L[0]["q"][-1])) > 8:
            return "ohne_id", "ok", "Gleisende eines Strichs ohne OSM-ID: kommt nicht aus dem Graph (Pfeil-/Stummelstrich, Vorlage)"
        l = L[0]
        if l["hand"]: return "handlinie", "ok", "loses Ende einer Handlinie"
        if l["strecke"]: return "graph_alt", "ok", "loses Ende eines Streckengleises ohne Way-Zuordnung"
        nach = [k for k in nah(S, p, 9) if k is not l and set(k["ways"]) != set(l["ways"])]
        if nach and gemeinsam(set(l["ways"]), {w for k in nach for w in k["ways"]}):
            return "zeichnen", "ok", "in OSM mit dem Nachbargleis verbunden und beide gezeichnet – Stoss beim Zeichnen nicht geschlossen"
        # Enden der Kette in OSM
        ns = collections.Counter(n for w in l["ways"] if w in W for n in (W[w][0], W[w][-1]))
        enden = [n for n, c in ns.items() if c == 1]
        frei = [n for n in enden if NT.get(n, {}).get("railway") == "buffer_stop" or len(AN.get(n, ())) <= 1]
        weg = [n for n in enden if len(AN.get(n, set()) - S["ways"]) > 0]
        if weg: return "graph_alt", "ok", "Gleis geht in OSM weiter, der Anschluss ist im alten Graph nicht (Umfang/Schnitt) – Pilot: offenes Ende = Pfeil/Stummel"
        if frei: return "zeichnen", "ok", "Gleisende in OSM (Prellbock/Ende) – Symbol fehlt beim Zeichnen"
        return "graph_alt", "ok", "gezeichnetes Gleis endet mitten im OSM-Way: Fenster/Querabstand (d_lim) des alten Kerns schneidet es ohne Pfeil – Pilot: offenes Ende = Pfeil"
    if regel in ("GGk", "GG", "GGv"): return "zeichnen", "ok", "Knubbel/Deckung ist Geometrie; Topologie gleich"
    if regel == "HT1":
        n = int(re.search(r"Weiche (\d+)", r["text"]).group(1))
        pg = G and G.typ.get(n) in ("weiche", "dkw")
        if n in S["knoten"]: return "zeichnen", "ok" if pg else "?", "Weiche im alten Graph (Ellipse), Abzweig erst beim Zeichnen weg"
        return "graph_alt", "ok" if pg else "?", "Weiche nicht im alten Graph (flache Kette über die Weiche)" + ("" if pg else " – auch im Pilot nicht als Weiche")
    if regel == "HT2":
        L = nah(S, p, 6)
        if any(l["hand"] for l in L): return "handlinie", "ok", "Einmündung auf einer Handlinie"
        return "graph_alt", "ok", "Verbindung ohne OSM-Knoten: alter Kern verbindet nach Geometrie (Kette), Pilot nur über gemeinsame Knoten"
    if regel == "HT3":
        a, b = [int(v) for v in re.findall(r"\ban (?:Weiche )?(\d{5,})", r["text"])][:2]
        way = int(re.search(r"Way (\d+)", r["text"]).group(1))
        ok = G and any(way in k["ways"] for k in pilot_kanten_an(G, b))
        return "graph_alt", "ok" if ok else "?", f"Gleis an Weiche {a} statt {b}: Zuordnung im alten Graph nach Geometrie" + ("" if ok else " – Pilot-Kante nicht gefunden")
    if regel == "HT4": return "zeichnen", "ok", "Seite des Abzweigs ist Zeichnung (2.1, nur Wunsch)"
    if regel == "HT5":
        n = int(re.search(r"Weiche (\d+)", r["text"]).group(1))
        anf = int(re.search(r"Weichenanfang Way (\d+)", r["text"]).group(1))
        ro = G.rolle.get(n) if G else None
        if ro and "anfang" in ro:
            ok = anf in G.K[ro["anfang"]]["ways"]
            return "graph_alt", "ok" if ok else "gleich", "Weichenrolle (Anfang/Äste) im alten Graph falsch" + ("; Pilot hat den richtigen Anfang" if ok else "; Pilot wählt denselben falschen Anfang")
        return "graph_alt", "?", "Weichenrolle im alten Graph falsch; Weiche im Pilot-Graph nicht als Weiche"
    if regel == "HT8b":
        n = r["weichen"][0]
        grad = len(AN.get(n, ()))
        return "graph_alt", "ok" if grad >= 2 else "?", "Weiche an keinem Ort: Zerlegung des alten Kerns (Fenster/Strecke) verliert sie; im Pilot ist jede Weiche Knoten genau eines Fensters"
    return "?", "?", "nicht eingeordnet"


# Hinweise (Pins): nach Daniels Text eingeordnet, nicht gemessen
PIN = {
    "u8yd": "graph_alt", "0uzf": "graph_alt", "0k4j": "graph_alt", "3za5": "graph_alt", "jbs1": "graph_alt", "4xdm": "graph_alt",
    "ldor": "osm", "lhm4": "zeichnen", "r9xv": "zeichnen", "cw2j": "zeichnen", "ptmf": "zeichnen", "dmr7": "zeichnen",
    "lld9": "osm", "1u2n": "graph_alt", "wvrp": "graph_alt", "q31m": "graph_alt", "b3j5": "graph_alt", "6gk4": "graph_alt",
    "u13h": "graph_alt", "lotw": "zeichnen", "k4qi": "graph_alt", "afkt": "zeichnen", "opsf": "zeichnen", "t8hd": "zeichnen",
    "wt3y": "graph_alt", "qdtv": "zeichnen", "c3s3": "zeichnen", "8pv2": "zeichnen", "gd0v": "handlinie", "0bw9": "zeichnen",
    "t6x0": "zeichnen", "0fpo": "zeichnen", "zcz3": "zeichnen", "1z5a": "handlinie", "3d6h": "zeichnen", "e003": "zeichnen",
    "e006": "zeichnen", "e011": "graph_alt", "e013": "zeichnen", "e066": "graph_alt", "e020": "zeichnen", "e045": "graph_alt",
    "e049": "graph_alt", "e058": "zeichnen", "e065": "zeichnen", "e068": "zeichnen", "e070": "graph_alt", "e080": "graph_alt",
    "64hb": "zeichnen", "a610": "graph_alt", "uyue": "handlinie",
}
CHAT = {"Linie 450 über 453": "zeichnen", "nicht mehr parallel": "zeichnen", "Hägendorf": "graph_alt", "Linie 400 doppelt": "graph_alt"}
def pin(r):
    k = re.search(r"Hinweis Daniel (\w+):", r["text"]).group(1)
    o = PIN.get(k) or next((v for s, v in CHAT.items() if s in r["text"]), "?")
    return o, ("ok" if o in ("graph_alt", "handlinie") else "?"), "Hinweis – nach Text eingeordnet (nicht gemessen)"


zeilen = json.load(open(INV))["zeilen"]
SCH = {}
erg = []
for r in zeilen:
    if r["plan"] not in SCH: SCH[r["plan"]] = schicht(r["plan"])
    o, pi, warum = einordnen(r, SCH[r["plan"]])
    erg.append(dict(nr=r["nr"], plan=r["plan"], regel=r["regel"], art=r["art"], text=r["text"], x=r["x"], y=r["y"],
                    ort=o, pilot=pi, warum=warum))
z = collections.Counter((e["art"], e["ort"]) for e in erg)
zp = collections.Counter((e["ort"], e["pilot"]) for e in erg)
json.dump(dict(zeilen=erg, je_art_ort={f"{a}|{o}": c for (a, o), c in z.items()},
               je_ort_pilot={f"{o}|{p}": c for (o, p), c in zp.items()}), open(AUS, "w"), ensure_ascii=False, indent=1)
for (a, o), c in sorted(z.items()): print(f"{a:18s} {o:10s} {c}")
print(collections.Counter(e["ort"] for e in erg)); print(zp)

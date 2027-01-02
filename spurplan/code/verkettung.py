"""Verkettung der Bahnhofspläne einer Linien-Region (30.10.2026, Wunsch D. Eckenstein: «merken, dass die Pfeile beim
nächsten Bahnhof ankommen»; «Geometrieprüfung insbesondere bei Verkettung von Bhf müsste in den Code»).

  python3 verkettung.py <region.json> <betriebspunkte.json> [--bericht verkettung.json] [--topologie <name>_topologie.json]
  python3 verkettung.py <name>_region.json <name>_topologie.json --nur-pfeile      (Regionen Olten, Neuchâtel)

Für jeden Abgang (Port) und jeden Pfeil eines Bahnhofplans wird dem Gleis in den vollständigen Regionsdaten nach aussen
gefolgt (gleicher Way bevorzugt, sonst der geradeste Ast), bis es auf ein Gleis trifft, das ein anderer Bahnhofplan
zeichnet. Dessen Schlüssel kommt als "ziel" in <b>_ports.json (Ports und Pfeile). Gleise, die keinen Nachbarplan
erreichen (Anschluss, Abstellanlage, Strecke aus der Region), bleiben ohne Ziel.

Mit --topologie werden die Strecken zwischen zwei Bahnhofsplänen nach der Verkettung nachgeführt (die Pläne gelten,
nicht die Linienachsen): fehlt eine Strecke zwischen zwei Plänen, die Personengleise austauschen, kommt sie dazu;
eine Strecke zwischen zwei Plänen ohne gemeinsames Gleis entfällt; die Gleiszahl ist die der verketteten Personengleise
(Sasslatsch: die 960 läuft durch den Plan Sagliains Sasslatsch, nicht direkt zum Autoverlad).

Prüfung (Regel V, Befunde in verkettung.json und im Log):
  V1  zwei Nachbarpläne zeigen verschieden viele Gleise zueinander (A: n Gleise nach B, B: m Gleise nach A)
  V2  ein Gleis ist im einen Plan ein Streckenabgang, im anderen ein Pfeil (Darstellung uneinheitlich)
  V3  ein Gleis kommt beim Nachbarn an, der Nachbar zeigt aber kein Gleis zurück (fehlt dort ganz)
"""
import json, math, sys, os, re, unicodedata, collections, itertools
import networkx as nx
from shapely.geometry import LineString as _LSv, Point as _Ptv

SRC, BPF = sys.argv[1], sys.argv[2]
OUTF = sys.argv[sys.argv.index("--bericht") + 1] if "--bericht" in sys.argv else "verkettung.json"
D = json.load(open(SRC))["elements"]; BP = json.load(open(BPF))
# Regionen Olten und Neuchâtel (region_olten_lauf.py) haben keine betriebspunkte.json: die Orte mit Bahnhofplan aus der Topologie
# (25.12.2026). Dort bestimmt die Verkettung nur die Pfeile; die Abgänge ordnet netz_lage über die Ways der Topologie zu.
NUR_PFEILE = "--nur-pfeile" in sys.argv
if "nodes" in BP:
    def slug(s_): return re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", s_).encode("ascii", "ignore").decode().lower()).strip("_")
    def slug_de(s_): return slug(s_.translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue"})))
    _bp = {}
    for b in (BP["nodes"].values() if isinstance(BP["nodes"], dict) else BP["nodes"]):
        k = next((c for c in (slug_de(b["name"]), slug(b["name"])) if os.path.exists(c + "_ports.json")), None)
        if k and b["kind"] == "station": _bp[k] = dict(name=b["name"])
    BP = _bp
_la = [b["lat"] for b in BP.values() if "lat" in b] or [g["lat"] for w in D for g in w.get("geometry", [])]
lat0 = sum(_la) / max(len(_la), 1); KX = 111320 * math.cos(math.radians(lat0)); KY = 110540
xy = lambda la, lo: (lo * KX, la * KY)

G = nx.Graph(); P = {}; WN = {}
for w in D:
    if w["type"] != "way" or w["tags"].get("railway") != "rail" or "geometry" not in w: continue
    WN[w["id"]] = w["nodes"]
    for n, g in zip(w["nodes"], w["geometry"]): P[n] = xy(g["lat"], g["lon"])
    for a, b in zip(w["nodes"], w["nodes"][1:]): G.add_edge(a, b, way=w["id"])

PL = {}
for k in BP:
    f = f"{k}_ports.json"
    if os.path.exists(f): PL[k] = json.load(open(f))
GEZ = {k: {n for n in p.get("knoten", []) if n in P} for k, p in PL.items()}
OWNER = {}
for k, ns in GEZ.items():
    for n in ns: OWNER.setdefault(n, k)

def _proj(pt, ns):
    """Lage von pt auf der Polylinie ns: (Index des Stücks, Anteil, Abstand)."""
    best = None
    for i in range(len(ns) - 1):
        if ns[i] not in P or ns[i + 1] not in P: continue
        (ax, ay), (bx, by) = P[ns[i]], P[ns[i + 1]]; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
        t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((pt[0] - ax) * dx + (pt[1] - ay) * dy) / L2))
        d = math.dist(pt, (ax + t * dx, ay + t * dy))
        if best is None or d < best[2]: best = (i, t, d)
    return best

SPUR = {}               # Plan -> Knoten des zuletzt gefundenen Wegs zum Nachbarplan
def _walk(own, prev, cur, L=15000.0):
    """Nachbarplan, den das Gleis ab prev → cur zuerst erreicht. An einer Weiche zuerst auf demselben Way, sonst so gerade wie
    möglich; endet dieser Ast an einem Prellbock, der nächste (25.12.2026, Pin 3i05: Gl. 133 Biel Mett – Bözingenfeld geht an der
    Weiche in Gl. 173 weiter, der geradere Ast ist ein Stumpen). Nie rückwärts durch eine Weiche (Knick über 90°)."""
    offen = [(prev, cur, math.dist(P[prev], P[cur]), False, (prev,))]; gesehen = set()
    while offen:
        prev, cur, d, draussen, spur = offen.pop()
        while d < L and (prev, cur) not in gesehen:
            gesehen.add((prev, cur)); w0 = G[prev][cur]["way"]; spur += (cur,)
            o = OWNER.get(cur)
            if o is not None and o != own:
                SPUR[own] = spur
                return o
            if o == own and draussen: break               # zurück im eigenen Plan (Schleife)
            if o is None: draussen = True                  # erst ab dem ersten Knoten ausserhalb des eigenen Plans zählt die Rückkehr
            h0 = math.atan2(P[cur][1] - P[prev][1], P[cur][0] - P[prev][0])
            dreh = lambda m: abs((math.atan2(P[m][1] - P[cur][1], P[m][0] - P[cur][0]) - h0 + math.pi) % (2 * math.pi) - math.pi)
            nx_ = sorted((m for m in G[cur] if m != prev), key=lambda m: (G[cur][m]["way"] != w0, dreh(m)))
            if not nx_: break
            offen += [(cur, m, d + math.dist(P[cur], P[m]), draussen, spur) for m in reversed(nx_[1:]) if dreh(m) < math.pi / 2]
            d += math.dist(P[cur], P[nx_[0]]); prev, cur = cur, nx_[0]
    return None

def ziel(own, it):
    """Nachbarplan, in dem das Gleis eines Abgangs/Pfeils als nächstes gezeichnet ist."""
    w = it.get("way"); ll = it.get("ll")
    if w is not None and w not in WN and w // 100 in WN: w = w // 100       # geteilter Way (Kreisausschnitt)
    if w in WN and ll:
        ns = WN[w]; pt = xy(*ll); pr = _proj(pt, ns)
        if pr is None or pr[2] > 40: return None
        # geht das Gleis am Planrand als anderer Way weiter, führt der Weg über diesen (RG4 27.12.2026, Langacher 650)
        if it.get("knoten") in G and it.get("aus") in G[it["knoten"]] and it["aus"] not in ns and it["aus"] in P and it["knoten"] in P:
            return _walk(own, it["knoten"], it["aus"])
        i, t, _ = pr
        vor = None
        if it.get("aus_ll"):
            pa = _proj(xy(*it["aus_ll"]), ns)
            if pa: vor = (pa[0] + pa[1]) >= (i + t)
        if vor is None:                 # Richtung: die Seite, die nicht im eigenen Plan liegt
            vor = not (i + 1 < len(ns) and ns[i + 1] in GEZ.get(own, ()) and t < 0.99)
        prev, cur = (ns[i], ns[i + 1]) if vor else (ns[i + 1], ns[i])
        if cur not in P or prev not in P: return None
        return _walk(own, prev, cur)
    n = it.get("knoten")
    if n in G:                          # nur Knoten bekannt (Pfeil «läuft weiter»): alle Äste ausserhalb des eigenen Plans
        zs = {}
        for m in G[n]:
            if m not in GEZ.get(own, ()) and (z_ := _walk(own, n, m)): zs.setdefault(z_, SPUR[own])
        if len(zs) != 1: return None
        z_, SPUR[own] = zs.popitem()
        return z_
    return None

# Strangbild (straenge.py): ein Streckenabgang führt zum Betriebspunkt am anderen Ende seines Strangs (Durchfahren eines
# fremden Plans ohne Weiche zählt nicht, Sagliains Sasslatsch / 960)
SB = json.load(open(sys.argv[sys.argv.index("--straenge") + 1])) if "--straenge" in sys.argv else None
STRW = collections.defaultdict(list)          # Way -> Stränge
if SB:
    for i_, st_ in enumerate(SB["straenge"]):
        for w_ in st_["ways"]: STRW[w_].append(i_)
def ziel_strang(own, it):
    w = it.get("way")
    if w is None: return None, None
    kn_, aus_ = it.get("knoten"), it.get("aus")
    if kn_ in G and aus_ in G[kn_] and w in WN and aus_ not in WN[w]: w = G[kn_][aus_]["way"]      # weiter als anderer Way (Gexi 650, RG4)
    cand = STRW.get(w) or STRW.get(w // 100) or []
    ll = it.get("ll")
    best = None
    for i_ in cand:
        st_ = SB["straenge"][i_]
        if own not in (st_["a"], st_["b"]): continue
        pts_ = [P[n] for n in st_["knoten"] if n in P]
        d_ = (_LSv(pts_).distance(_Ptv(xy(*ll))) if len(pts_) > 1 else 1e9) if ll else 0     # Abstand zur Linie (Tunnel: wenige Knoten)
        if best is None or d_ < best[0]: best = (d_, i_)
    if best is None or best[0] > 80: return None, None
    st_ = SB["straenge"][best[1]]
    return (st_["b"] if st_["a"] == own else st_["a"]), best[1]

WAHL_W = {}          # (Plan, Nachbar) -> [(Abgang, Kanten seines Wegs)], nur Abgänge, deren Strang erst nach einer Weiche beginnt
BEF = []; PAAR = collections.defaultdict(lambda: collections.defaultdict(list))
for k, p in PL.items():
    _pk = {it.get("knoten") for it in p.get("ports", [])}
    _belegt = set(); _wahl = collections.defaultdict(list)      # Nachbar -> Abgänge, deren Strang erst nach einer Weiche beginnt
    _seen = set()
    for art in ("ports", "pfeile"):
        for it in p.get(art, []):
            if NUR_PFEILE and art == "ports": continue
            it["ziel"] = None; it["strang"] = None
            if SB and art == "ports" and it.get("pax"):
                z_, i_ = ziel_strang(k, it)
                if i_ is not None: it["ziel"], it["strang"] = (z_ if z_ in BP else None), i_
            if it["strang"] is None:
                # Pfeil vor einem grossen Gleisfeld (REGELN 1.14/3.6): zeigt in die Anlage, nicht zum Nachbarn, auch wenn sie dort wieder
                # herauskommt (Depot Biel, 26.12.2026)
                it["ziel"] = None if it.get("feld") else ziel(k, it)
                if art == "pfeile": it["_spur"] = SPUR[k] if it["ziel"] else ()
                # Abgang auf einem Gleis im Bahnhof, das erst nach einer weiteren Weiche in den Strang übergeht (Autoverlad
                # 910 West): Strang zwischen den beiden Betriebspunkten, dessen eigenes Ende am nächsten liegt
                if SB and art == "ports" and it.get("pax") and it["ziel"] and it.get("ll"):
                    _sp = set(SPUR.get(k) or ())
                    _c = [(-len(_sp & set(st_["knoten"])), math.dist(xy(*it["ll"]), P[st_["knoten"][0] if st_["a"] == k else st_["knoten"][-1]]), i_)
                          for i_, st_ in enumerate(SB["straenge"]) if {st_["a"], st_["b"]} == {k, it["ziel"]}
                          and (st_["knoten"][0] if st_["a"] == k else st_["knoten"][-1]) in P]
                    _frei = [c_ for c_ in _c if c_[2] not in _belegt]
                    if _frei: it["strang"] = min(_frei, key=lambda c_: c_[1:])[2]; _wahl[it["ziel"]].append((it, _c)); WAHL_W.setdefault((k, it["ziel"]), []).append((it, {frozenset(e_) for e_ in zip(SPUR.get(k) or (), (SPUR.get(k) or ())[1:])}))
            if it.get("strang") is not None and art == "ports": _belegt.add(it["strang"])
            # derselbe Randknoten zweimal (Pfeil auf einem Abgang, zwei Pfeile übereinander): nur einmal zählen
            it["doppelt"] = (art == "pfeile" and it.get("knoten") in _pk) or (art, it.get("knoten"), it.get("way")) in _seen
            _seen.add((art, it.get("knoten"), it.get("way")))
            if it["ziel"] and not it["doppelt"] and it["ziel"] in PL:      # nur Pläne (ein Halt ohne Plan zeigt nichts zurück)
                PAAR[tuple(sorted((k, it["ziel"])))][k].append((art, it.get("pax", False), it.get("ref")))
    # Mehrere solche Abgänge zum gleichen Nachbarn (RG4 27.12.2026, Othmarsingen 650 und 647): jedes Gleis bekommt den Strang, auf dem es
    # weiterläuft; laufen zwei auf denselben, zählt die beste Verteilung über alle. Vorher entschied nur der Abstand, und die Doppelspur kreuzte sich.
    for l_ in _wahl.values():
        st_ = sorted({it["strang"] for it, _ in l_})
        if not 2 <= len(l_) <= 5 or len(st_) != len(l_): continue
        wert = [{c_[2]: c_[:2] for c_ in c} for _, c in l_]
        jetzt = tuple(it["strang"] for it, _ in l_)
        best = min(itertools.permutations(st_), key=lambda v_: (sum(w_[x][0] for w_, x in zip(wert, v_)), v_ != jetzt))
        for (it, _), x in zip(l_, best): it["strang"] = x
# Dasselbe Gleis hat in beiden Plänen denselben Strang (2.1.2027, Zürich Selnau – HB SZU; REGELN 4.1): beginnen die Stränge erst hinter
# einem Spurwechsel, entschied in jedem Plan für sich der Abstand, und die Doppelspur kreuzte sich. Massgebend ist das gemeinsame Gleis.
for (k, z_), la in sorted(WAHL_W.items(), key=lambda t: t[0]):
    lb = WAHL_W.get((z_, k))
    if k >= z_ or not lb or len(la) < 2 or len(la) != len(lb) or len({it["strang"] for it, _ in la}) != len(la) or {it["strang"] for it, _ in la} != {it["strang"] for it, _ in lb}: continue
    gl_ = [[j for j, (_, wb) in enumerate(lb) if wa & wb] for _, wa in la]
    if any(len(x) != 1 for x in gl_) or len({x[0] for x in gl_}) != len(la): continue
    for (ia, _), x in zip(la, gl_):
        if lb[x[0]][0]["strang"] != ia["strang"]: print(f"  Strang angeglichen: {k} – {z_}, Gleis {ia.get('way')}")
        lb[x[0]][0]["strang"] = ia["strang"]

# Welcher Pfeil des Nachbarplans dasselbe Gleis ist (25.12.2026, Pin 3i05; REGELN 4.7): beide Wege laufen über dasselbe Gleis und kein
# dritter Pfeil läuft darauf ein. netz_lage verbindet nur solche Paare; die Reihenfolge quer allein verband auch Gleise, zwischen
# denen in OSM eine Weiche liegt (Niederbipp Industrie Gl. 96/97 treffen sich vor Oensingen: dort bleiben die Pfeile)
_kanten = lambda q: {frozenset(e) for e in zip(q["_spur"], q["_spur"][1:])}
_pf = []
for k, p in PL.items():
    _am = set(); _mx = (p.get("x_lo", 0) + p.get("x_hi", 0)) / 2
    for q in p.get("pfeile", []): q["gegen"] = None
    for q in sorted(p.get("pfeile", []), key=lambda q_: -abs(q_["x"] - _mx)):          # am selben Knoten gilt der äussere Pfeil
        if not q.get("ziel") or q["doppelt"]: continue
        if (q.get("knoten"), q["ziel"]) in _am: q["doppelt"] = True; continue       # zweiter Pfeil am selben Knoten zum selben Nachbarn
        _am.add((q.get("knoten"), q["ziel"]))
        if q["ziel"] in PL: _pf.append((k, q, _kanten(q)))
for k, q, e in _pf:
    _mit = [(k2, q2) for k2, q2, e2 in _pf if q2 is not q and e & e2]
    if len(_mit) == 1 and _mit[0][0] == q["ziel"] and _mit[0][1]["ziel"] == k: q["gegen"] = _mit[0][1]["id"]
for k, p in PL.items():
    for q in p.get("pfeile", []): q.pop("_spur", None)
    json.dump(p, open(f"{k}_ports.json", "w"), ensure_ascii=False)

name = lambda k: BP.get(k, {}).get("name", k)
for (a, b), seiten in sorted(PAAR.items()):
    na, nb = len(seiten.get(a, [])), len(seiten.get(b, []))
    pa = collections.Counter(x[0] for x in seiten.get(a, [])); pb = collections.Counter(x[0] for x in seiten.get(b, []))
    if na and nb and na != nb:
        BEF.append(dict(regel="V1", a=a, b=b, text=f"{name(a)}: {na} Gleise nach {name(b)}, {name(b)}: {nb} Gleise nach {name(a)}"))
    if pa["pfeile"] and pb["ports"] and not pb["pfeile"] or pb["pfeile"] and pa["ports"] and not pa["pfeile"]:
        BEF.append(dict(regel="V2", a=a, b=b, text=f"{name(a)} – {name(b)}: Gleis im einen Plan als Pfeil, im anderen als Abgang"))
    if na and not nb or nb and not na:
        x, y = (a, b) if na else (b, a)
        BEF.append(dict(regel="V3", a=x, b=y, text=f"{name(x)}: {len(seiten[x])} Gleis(e) nach {name(y)}, dort kommt keines zurück"))
# Prüfung gegen das Strangbild (Regel S)
#   S1  Streckengleise eines Plans zu einem Nachbarn ≠ Gleiszahl der Strecke im Strangbild
#   S2  Fahrbeziehung X → A → Y, aber Plan A hat keinen Abgang zum Strang nach X oder nach Y
#   S3  Fahrbeziehung X → A → Y: im Plan A sind die beiden Stränge nicht durch gezeichnete Gleise verbunden
if SB:
    for key_, st in SB["strecken"].items():
        a, b = key_.split("|")
        for x, y in ((a, b), (b, a)):
            if x not in PL or y not in BP: continue
            n_ = sum(1 for it in PL[x].get("ports", []) if it.get("ziel") == y and it.get("pax") and not it.get("doppelt"))
            if n_ != st["gleise"]:
                BEF.append(dict(regel="S1", a=x, b=y, text=f"{name(x)}: {n_} Streckengleis(e) nach {name(y)}, Strangbild {st['gleise']}"))
    GA_ = G
    for fb in SB["fahrbeziehungen"]:
        A = fb["bp"]
        if A not in PL: continue
        st_von = [i_ for i_, st_ in enumerate(SB["straenge"]) if {str(st_["a"]), str(st_["b"])} == {fb["von"], A}]
        st_nach = [i_ for i_, st_ in enumerate(SB["straenge"]) if {str(st_["a"]), str(st_["b"])} == {fb["nach"], A}]
        hat = {it.get("strang") for it in PL[A].get("ports", []) if it.get("strang") is not None}
        _nmx = lambda x: name(x) if x in BP else (f"Abgang {SB['abgaenge'].get(x, {}).get('ort') or '/'.join(SB['abgaenge'].get(x, {}).get('refs', []))}")
        nm_v, nm_n = _nmx(fb["von"]), _nmx(fb["nach"])
        if not (hat & set(st_von)) or not (hat & set(st_nach)):
            BEF.append(dict(regel="S2", a=A, text=f"{name(A)}: Fahrbeziehung {nm_v} → {nm_n}, im Plan fehlt der Abgang "
                                                    + (f"nach {nm_v}" if not (hat & set(st_von)) else f"nach {nm_n}")))
            continue
        gez = GEZ.get(A, set())
        H = G.subgraph([n for n in gez if n in G])
        def _q(sts):        # gezeichnete Knoten der Abgänge zu diesen Strängen (Way des Abgangs) und der Stränge selbst
            ws = {it.get("way") for it in PL[A].get("ports", []) if it.get("strang") in sts}
            ws |= {w // 100 for w in ws if w and w not in WN}
            return {n for w in ws if w in WN for n in WN[w] if n in gez} | {n for i_ in sts for n in SB["straenge"][i_]["knoten"] if n in gez}
        qa, qb = _q(set(st_von)), _q(set(st_nach))
        _ok = False
        if qa and qb:
            for comp in nx.connected_components(H):
                if comp & qa and comp & qb: _ok = True; break
        if not _ok:
            BEF.append(dict(regel="S3", a=A, text=f"{name(A)}: Fahrbeziehung {nm_v} → {nm_n} im Plan nicht durchgehend gezeichnet"))
json.dump(dict(paare={f"{a}|{b}": {k: v for k, v in s.items()} for (a, b), s in PAAR.items()}, befunde=BEF),
          open(OUTF, "w"), ensure_ascii=False, indent=1)
for (a, b), s in sorted(PAAR.items()):
    print(f"  {name(a):24s} ↔ {name(b):24s} {len(s.get(a, []))}:{len(s.get(b, []))}  "
          + " / ".join(f"{name(k)}: " + ", ".join(f"{x[0][:4]}{'' if x[1] else '(N)'}" for x in v) for k, v in s.items()))
for b_ in BEF: print(b_["regel"], b_["text"])
print("Verkettung:", len(PAAR), "Nachbarpaare,", collections.Counter(b_["regel"] for b_ in BEF))

# Topologie nach der Verkettung nachführen
if "--topologie" in sys.argv:
    TF = sys.argv[sys.argv.index("--topologie") + 1]; T = json.load(open(TF))
    nid = {n["name"]: n["id"] for n in T["nodes"] if n["kind"] == "station"}
    kid = {k: nid[v["name"]] for k, v in BP.items() if v["name"] in nid and k in PL}
    NB = {n["id"]: n for n in T["nodes"]}
    pax = collections.defaultdict(lambda: collections.Counter()); refs = collections.defaultdict(set)
    for k, p in PL.items():
        for it in p.get("ports", []):
            if it.get("ziel") and it.get("pax") and not it.get("doppelt"):
                pax[tuple(sorted((k, it["ziel"])))][k] += 1
                if it.get("ref"): refs[tuple(sorted((k, it["ziel"])))].add(it["ref"])
    alt = len(T["edges"]); neu, weg, gl = 0, 0, 0
    def _paar(e):
        ka = next((k for k, i in kid.items() if i == e["a"]), None); kb = next((k for k, i in kid.items() if i == e["b"]), None)
        return tuple(sorted((ka, kb))) if ka and kb else None
    keep = []; schon = {}
    for e in T["edges"]:
        pr = _paar(e)
        if pr and not pax.get(pr):
            weg += 1; print("Topologie: Strecke", name(pr[0]), "–", name(pr[1]), "entfällt (kein gemeinsames Gleis in den Plänen)"); continue
        if pr in schon:                 # zweite Linie zwischen denselben Plänen (Sagliains – Autoverlad: 910 und 960): eine Strecke
            schon[pr]["refs"] = sorted(set(schon[pr].get("refs", [])) | set(e.get("refs", [])) | {e.get("ref")} - {None})
            weg += 1; print("Topologie: Strecke", name(pr[0]), "–", name(pr[1]), f"(Linie {e.get('ref')}) mit der parallelen zusammengelegt"); continue
        if pr:
            t_ = min(pax[pr].values()) if len(pax[pr]) == 2 else max(pax[pr].values())   # beide Seiten: die kleinere Zahl (V1 meldet den Unterschied)
            if t_ != e.get("tracks"): gl += 1; print("Topologie:", name(pr[0]), "–", name(pr[1]), "Gleise", e.get("tracks"), "->", t_)
            e["tracks"] = t_; e["refs"] = sorted(set(e.get("refs", [])) | refs[pr]) or e.get("refs", [])
            schon[pr] = e
        keep.append(e)
    da = {_paar(e) for e in keep if _paar(e)}
    _adj = collections.defaultdict(set)
    for e in keep: _adj[e["a"]].add(e["b"]); _adj[e["b"]].add(e["a"])
    def _ueber_halte(a, b):
        """a und b schon verbunden über Halte/Abzweige ohne eigenen Plan (Château-d'Oex – Rossinière über einen Halt)."""
        seen, todo = {a}, [a]
        while todo:
            x = todo.pop()
            for y in _adj[x]:
                if y == b: return True
                if y not in seen and NB.get(y, {}).get("kind") != "station": seen.add(y); todo.append(y)
        return False
    for pr, c in pax.items():
        if pr in da or pr[0] not in kid or pr[1] not in kid: continue
        if _ueber_halte(kid[pr[0]], kid[pr[1]]): continue
        a, b = NB[kid[pr[0]]], NB[kid[pr[1]]]; rs = sorted(refs[pr])
        keep.append(dict(a=a["id"], b=b["id"], ref=rs[0] if rs else None, refs=rs, tracks=min(c.values()) if len(c) == 2 else max(c.values()),
                         length=round(math.dist((a["x"], a["y"]), (b["x"], b["y"])), 1), geom=[[a["x"], a["y"]], [b["x"], b["y"]]], aus_verkettung=True))
        neu += 1; print("Topologie: Strecke", name(pr[0]), "–", name(pr[1]), "neu aus der Verkettung,", max(c.values()), "Gleis(e)")
    T["edges"] = keep
    used = {e["a"] for e in keep} | {e["b"] for e in keep}
    T["nodes"] = [n for n in T["nodes"] if n["id"] in used]
    json.dump(T, open(TF, "w"), ensure_ascii=False)
    print(f"Topologie nachgeführt: {alt} -> {len(keep)} Strecken ({neu} neu, {weg} entfallen, {gl} Gleiszahl geändert)")

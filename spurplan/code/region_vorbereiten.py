"""Region für Spur- und Regionalpläne aus der Schweiz-Datei vorbereiten (auch Schmal- und 800-mm-Spur).

  python3 region_vorbereiten.py <schweiz_bahn.json.gz> <konfig.json> <ausgabeordner>

Konfig (Beispiel spurplan/regionen/mob/region.json):
  bbox            [S, W, N, E]
  linien          Schmalspur-Linien (ref), die ganz gezeichnet werden; dazu alle Nebengleise derselben Betreiber
  betreiber       Betreiber dieser Linien (Nebengleise ohne ref)
  aeste           {"Bahnhof": m} – andere Schmalspurlinien nur in diesem Umkreis um den Bahnhof (Abzweig angedeutet)
  normalspur      {"Bahnhof": m} – Normalspur nur in diesem Umkreis (Spurplan dort mit --hauptgleise)
  radius          Standard-Ausschnitt je Betriebspunkt (m), "radius_je" {Bahnhof: m}
  integriert      {"Halt": "Bahnhof"} – kein eigener Plan, liegt im Spurplan des Bahnhofs (R14)
  perimeter       [[lat, lon], …] – Vieleck der Region (REGELN 4.10): Gleise werden an seinem Rand geschnitten (offenes Ende =
                  Abgang), alles ausserhalb fehlt; ohne Angabe gilt nur bbox
  perimeter_ohne  [[[lat, lon], …], …] – Löcher im Perimeter (Linie, die im Innern eines Rings liegt und nicht dazugehört: Chur – Arosa)
  betriebspunkte  {"Name": [lat, lon]} – SBB-Betriebspunkte (atlas), die in OSM keinen benannten Knoten haben (REGELN 3.4)
  weg_namen       Teilstrings von Stationsnamen, die nicht gezeichnet werden (z. B. "(funi)")

Schmalspur wird für die Skripte als railway=rail / gauge=1435 geführt, die echte Spurweite steht im Tag "spur"
(Zeichnung braun). Ausgabe: region.json (alle Elemente der Region), <slug>.json je Betriebspunkt (Kreis, nur der
eigene Stationsknoten als railway=station), betriebspunkte.json.
"""
import gzip, json, math, os, re, sys, unicodedata, collections
from shapely.geometry import LineString, Point
import osm_ids

SRC, KONF, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
K = json.load(open(KONF))
os.makedirs(OUT, exist_ok=True)
S, W, N, E = K["bbox"]
D = json.load(gzip.open(SRC) if SRC.endswith(".gz") else open(SRC))
D = D["elements"] if "elements" in D else D
LAT0 = (S + N) / 2; KX = 111320 * math.cos(math.radians(LAT0)); KY = 110540
xy = lambda g: ((g["lon"] - W) * KX, (g["lat"] - S) * KY)
inbox = lambda g: S <= g["lat"] <= N and W <= g["lon"] <= E
SCHMAL = {"narrow_gauge"}
def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")

ways = [e for e in D if e["type"] == "way" and "geometry" in e and any(inbox(g) for g in e["geometry"])]
nodes = [e for e in D if e["type"] == "node" and inbox(e)]
# Gleisnummer in "ref" (6.11.2026, Susch Gl. 1: siding mit ref=1 fiel als «fremde Linie 1» weg, Hinweis f72c…): auf
# Nebengleisen (service) oder in Gleisnummernform (1, 12, 3a) ist ref die Gleisnummer, keine Linie -> railway:track_ref
_GLNR = re.compile(r"^\d{1,2}[a-zA-Z]?$")
for w in (ways if K.get("gleisnummer_aus_ref", True) else []):     # Konfig «gleisnummer_aus_ref»: false = alter Stand
    t = w.get("tags", {}); r_ = t.get("ref")
    if t.get("railway") not in SCHMAL | {"rail"}: continue        # nur Gleise: Perron-ref ist die Perronnummer (MOB P1, 6.11.)
    if r_ and r_ not in K.get("linien", []) and (t.get("service") or _GLNR.match(r_)):
        t = dict(t); t.setdefault("railway:track_ref", r_); del t["ref"]; w["tags"] = t
# Anschlussgleis (27.12.2026, Suhr Gl. 966 neben der 645; REGELN 4.7): usage=industrial ohne Liniennummer ist ein Nebengleis, auch wenn in
# OSM «service» fehlt – sonst galt es als Streckengleis und machte aus seiner Weiche einen Abzweig ohne Betriebspunkt
for w in ways:
    t = w.get("tags", {})
    if t.get("usage") == "industrial" and t.get("railway") in SCHMAL | {"rail"} and not t.get("service") and not t.get("ref"): w["tags"] = dict(t, service="siding")
stations = {e["tags"]["name"]: e for e in nodes if e.get("tags", {}).get("railway") in ("station", "halt") and e["tags"].get("name")}

_DEG_D = collections.Counter(n for e in D if e["type"] == "way" and e.get("tags", {}).get("railway") not in (None, "platform")
                             for n in e["nodes"])     # Knotengrad in den vollständigen Daten (Gleisenden)
# Ausstellungsstück ohne Anschluss (railway:preserved, kein Knoten mit einem andern Gleis gemeinsam: Otelfingen, 5 m): nicht zeichnen (REGELN 3.6)
ways = [w for w in ways if not (w.get("tags", {}).get("railway:preserved") == "yes" and w["tags"].get("service") and all(_DEG_D[n] == 1 for n in w["nodes"]))]
osm_ids.doppelt_verknuepft(ways)        # zwei gemeinsame Punkte kurz hintereinander = eine Weiche (REGELN 2.1)
# Industriegleis ohne «service» (usage=industrial, 27.12.2026, Untervaz-Trimmis: das Werkgleis galt als Strecke nach Chur) ist ein Anschlussgleis (REGELN 3.6)
for w in ways:
    if w.get("tags", {}).get("usage") == "industrial" and not w["tags"].get("service") and not w["tags"].get("ref"): w["tags"] = {**w["tags"], "service": "spur"}
# auch ohne diese Kennzeichnung: ein kurzes Stück ohne Liniennummer, das an keinem anderen Gleis hängt (Busswil, 39 m mit dem Wagen eines
# Modellbahnclubs; Filisur, zwei lose Stücke von 16 und 27 m vor dem Prellbock). Es zählt das ganze zusammenhängende Stück, nicht der einzelne Way.
# Gleise an einer Schiebebühne (Erkennung wie spurplan_schema, OSM lässt dort eine Lücke) sind angeschlossen und bleiben (Glion).
def _lose_stuecke(ws, grenze=100):
    an = collections.defaultdict(list)
    buehnen = [LineString([xy(g) for g in e["geometry"]]) for e in D if e["type"] == "way" and len(e.get("geometry", [])) > 1 and e.get("tags", {}).get("railway")
               and (e["tags"]["railway"] == "traverser" or any(k_ in e["tags"].get("note", "").lower() for k_ in ("shifting", "traverser", "schiebeb")))]
    for e in D:
        if e["type"] == "way" and e.get("tags", {}).get("railway") not in (None, "platform"):
            for n in e["nodes"]: an[n].append(e)
    weg, gesehen, lose = set(), set(), []
    for w in ws:
        if w["id"] in gesehen or w.get("tags", {}).get("railway") not in SCHMAL | {"rail"}: continue
        teil, st, lang = {}, [w], 0.0
        while st and lang < grenze:
            v = st.pop()
            if v["id"] in teil: continue
            if v["tags"]["railway"] not in SCHMAL | {"rail"}: lang = grenze; break        # hängt an einem stillgelegten Gleis oder einer Drehscheibe
            teil[v["id"]] = v; lang += LineString([xy(g) for g in v["geometry"]]).length
            st += [u for n in v["nodes"] for u in an[n] if u["id"] not in teil]
        gesehen.add(w["id"])
        if lang < grenze and not any(v["tags"].get("ref") for v in teil.values()): weg |= set(teil); lose.append([LineString([xy(g) for g in v["geometry"]]) for v in teil.values()] + [set(teil)])
    while buehnen:          # an der Bühne liegen die Gleise nebeneinander: vom nächsten aus der Reihe nach
        nah = [t for t in lose if any(b_.distance(l_) < 15 for b_ in buehnen for l_ in t[:-1])]
        if not nah: break
        for t in nah: weg -= t[-1]; buehnen += t[:-1]; lose.remove(t)
    return weg
_LOSE = _lose_stuecke(ways)
ways = [w for w in ways if w["id"] not in _LOSE]
RAND = {}        # künstlicher Randknoten -> (innerer Knoten, äusserer Knoten), für die Fernpunkte
def kreis_runs(w, c, R, innen=None):
    """Teilstücke eines Ways im Kreis R um c (oder im Bereich innen(p)). Am Rand wird ein Punkt eingefügt (29.10.2026,
    Sagliains Nord: der 6,4 km lange Tunnel-Way hat im 400-m-Kreis nur seinen Endknoten und fiel ganz weg)."""
    runs, cur = [], []
    ns, gs = w["nodes"], w["geometry"]
    if innen is None: innen = lambda p_: math.dist(p_, c) <= R
    def rand(i, j):                       # Schnittpunkt der Strecke i→j mit dem Kreis (i innen, j aussen)
        a, b = xy(gs[i]), xy(gs[j]); lo, hi = 0.0, 1.0
        for _ in range(30):
            m = (lo + hi) / 2
            if innen((a[0] + m * (b[0] - a[0]), a[1] + m * (b[1] - a[1]))): lo = m
            else: hi = m
        g = dict(lat=gs[i]["lat"] + lo * (gs[j]["lat"] - gs[i]["lat"]), lon=gs[i]["lon"] + lo * (gs[j]["lon"] - gs[i]["lon"]))
        nid = -(abs(w["id"]) * 1000 + min(i, j) * 2 + (0 if i < j else 1)) - 10 ** 15
        RAND[nid] = (ns[i], ns[j]); return (nid, g)
    for i, (n, g) in enumerate(zip(ns, gs)):
        inn = innen(xy(g))
        if inn:
            if not cur and i > 0: cur.append(rand(i, i - 1))
            cur.append((n, g))
        elif cur:
            cur.append(rand(i - 1, i)); runs.append(cur); cur = []
    if cur: runs.append(cur)
    runs = [r for r in runs if len(r) > 2 or (len(r) == 2 and math.dist(xy(r[0][1]), xy(r[-1][1])) > 1.0)]   # geschlossene Perronflächen behalten
    # Verdichten: Randstücke über 40 m ohne Knoten (Tunnel) alle 25 m teilen, damit das Planfenster nicht an der Weiche schneidet
    out_ = []
    for ri, r in enumerate(runs):
        rr = [r[0]]
        for k_, ((n1, g1), (n2, g2)) in enumerate(zip(r, r[1:])):
            L_ = math.dist(xy(g1), xy(g2)); m_ = int(L_ // 25)
            _rand = lambda n_: -2 * 10 ** 15 < n_ < -10 ** 14
            if L_ > 40 and (_rand(n1) or _rand(n2)):      # nur das Stück am Kreisrand (sonst ändern sich Bahnhofspläne)
                for q in range(1, m_ + 1):
                    f_ = q / (m_ + 1)
                    rr.append((-3 * 10 ** 15 - (abs(w["id"]) * 100 + ri) * 10 ** 5 - k_ * 100 - q,
                               dict(lat=g1["lat"] + f_ * (g2["lat"] - g1["lat"]), lon=g1["lon"] + f_ * (g2["lon"] - g1["lon"]))))
            rr.append((n2, g2))
        out_.append(rr)
    return out_

def kreis(w, name, R):
    """Teil des Ways im Umkreis R um den Stationsknoten (ID wie cut.py)."""
    st = stations[name]; c = xy(st)
    runs = kreis_runs(w, c, R)
    out = []
    for k, r in enumerate(runs):
        v = dict(w); v["id"] = w["id"] if k == 0 else w["id"] * 100 + k
        v["nodes"] = [n for n, _ in r]; v["geometry"] = [g for _, g in r]; out.append(v)
    return out

# Perimeter = Vieleck (REGELN 4.10, RG2 25.12.2026 Region Killwangen: RBL und Brugg liegen im Rahmen, gehören aber nicht dazu).
# Geschnitten wird wie am Kreis eines Astes: künstlicher Randknoten, der die Richtung nach aussen kennt (RAND).
if K.get("perimeter"):
    from shapely.geometry import Polygon
    from shapely.prepared import prep
    _ring = lambda r_: [xy(dict(lat=a, lon=b)) for a, b in r_]
    _pp = prep(Polygon(_ring(K["perimeter"]), [_ring(r_) for r_ in K.get("perimeter_ohne", [])])); _pin = lambda p_: _pp.contains(Point(p_))
    _wn = []
    for w in ways:
        if all(_pin(xy(g)) for g in w["geometry"]): _wn.append(w); continue
        for k, r in enumerate(kreis_runs(w, None, None, _pin)):
            v = dict(w); v["id"] = w["id"] if k == 0 else w["id"] * 100 + k
            v["nodes"] = [n for n, _ in r]; v["geometry"] = [g for _, g in r]; _wn.append(v)
    ways = _wn; nodes = [e for e in nodes if _pin(xy(e))]
    stations = {n_: e for n_, e in stations.items() if _pin(xy(e))}
# SBB-Betriebspunkte ohne OSM-Knoten (REGELN 3.4), Ortswissen aus atlas
for i_, (n_, (la_, lo_)) in enumerate(K.get("betriebspunkte", {}).items()):
    nodes.append(dict(type="node", id=-(1001 + i_), lat=la_, lon=lo_, tags=dict(railway="junction", name=n_)))
keep = []
LIN, BET = set(K["linien"]), set(K.get("betreiber", []))
# Spurweite der Linien aus den Linien selbst (18.11.2026, Testregion SZU: Normalspur-Linien 712/713/727 fielen weg, weil
# nur narrow_gauge als Linie galt). Schmalspur bleibt immer Linientyp; Normalspur nur, wenn eine Linie der Region als
# railway=rail getaggt ist (MOB/Vereina unverändert: dort ist keine Linie Normalspur).
LINIE_RW = SCHMAL | {w["tags"].get("railway") for w in ways if w["tags"].get("railway") == "rail" and w["tags"].get("ref") in LIN}
# Dreischienengleis der Meterspurlinie (27.12.2026, RhB Chur – Ems, OSM railway=rail, gauge 1000;1435; REGELN 1.22): es gehört zur Linie, macht
# aber die reine Normalspur daneben (SBB Chur, Werkgleise Ems) nicht zur Spur der Region – die kommt nur über «normalspur» dazu.
NUR_SCHMAL = "rail" in LINIE_RW and all("1000" in w["tags"].get("gauge", "") for w in ways if w["tags"].get("railway") == "rail" and w["tags"].get("ref") in LIN)
def _linienspur(t): return t.get("railway") in LINIE_RW and (not NUR_SCHMAL or t["railway"] in SCHMAL or "1000" in t.get("gauge", ""))
haupt = [w for w in ways if w["tags"].get("railway") in LINIE_RW and w["tags"].get("ref") in LIN]
H = [LineString([xy(g) for g in w["geometry"]]) for w in haupt]
def nah(w, m):
    L = LineString([xy(g) for g in w["geometry"]]) if len(w["geometry"]) > 1 else Point(xy(w["geometry"][0]))
    return any(L.distance(h) < m for h in H)
# Gleise anderer Linien, die mit einem Ende in ein Streckengleis der Region münden, ganz übernehmen (3.11.2026, Montbovon:
# Südende von Gleis 3 gehört der TPF, wurde am 300-m-Kreis des Astes abgeschnitten und erschien als Abgang «247 Bulle»,
# obwohl es in die MOB nach La Tine mündet). Konfig «aeste_muendung»: false = nur Kreis.
_HN = {n for w in ways if w["tags"].get("railway") in LINIE_RW and w["tags"].get("ref") in LIN for n in w["nodes"]}
def _muendet(w): return K.get("aeste_muendung", True) and not w["tags"].get("ref") and (w["nodes"][0] in _HN or w["nodes"][-1] in _HN)
for w in ways:
    t = w["tags"]; rw = t.get("railway")
    if _linienspur(t):
        if t.get("ref") in LIN or (t.get("operator") in BET and not t.get("ref")) or (not t.get("operator") and not t.get("ref") and nah(w, 60)) or _muendet(w):
            keep.append(w); continue
        for st_, R in K.get("aeste", {}).items(): keep += kreis(w, st_, R)
        if rw == "rail":
            for st_, R in K.get("normalspur", {}).items(): keep += kreis(w, st_, R)
    elif rw == "rail":
        for st_, R in K.get("normalspur", {}).items(): keep += kreis(w, st_, R)
    elif rw == "platform" or t.get("public_transport") == "platform":
        keep.append(w)
# Lücke zwischen zwei übernommenen Gleisen (T0 lose Enden A, 23.12.2026, Zweisimmen Gl. 86/87, Hinweis q31m; REGELN 1.30/2.12): ein
# Gleis der Linienspur ohne Liniennummer, das mit beiden Enden an übernommenen Gleisen hängt, gehört dazu, auch wenn ein anderer
# Betreiber eingetragen ist (dort BLS) – sonst enden beide Nachbarn im Leeren.
_kid = {w["id"] for w in keep}
for _ in range(5):
    _kn = {n for w in keep if w["tags"].get("railway") in SCHMAL | {"rail"} for n in w["nodes"]}
    neu_ = [w for w in ways if _linienspur(w["tags"]) and w["id"] not in _kid and not w["tags"].get("ref")
            and w["nodes"][0] in _kn and w["nodes"][-1] in _kn and w["nodes"][0] != w["nodes"][-1]]
    if not neu_: break
    print("Lücke zwischen übernommenen Gleisen geschlossen:", sorted(w["id"] for w in neu_))
    keep += neu_; _kid |= {w["id"] for w in neu_}
# Perrons nur an gezeichneten Gleisen
G = [LineString([xy(g) for g in w["geometry"]]) for w in keep if w["tags"].get("railway") in SCHMAL | {"rail"} and len(w["geometry"]) > 1]
def an_gleis(w, m=25):
    L = LineString([xy(g) for g in w["geometry"]]) if len(w["geometry"]) > 1 else Point(xy(w["geometry"][0]))
    return any(L.distance(g) < m for g in G)
keep = [w for w in keep if (w["tags"].get("railway") not in ("platform",) and w["tags"].get("public_transport") != "platform") or an_gleis(w)]
# Schmalspur für die Skripte als Normalspur führen, echte Spurweite in "spur"
out_w = []
for w in keep:
    w = dict(w); t = dict(w["tags"])
    if t.get("railway") in SCHMAL:
        t["spur"] = t.get("gauge", "1000"); t["railway"] = "rail"; t["gauge"] = "1435"
    elif t.get("railway") == "rail" and t.get("gauge", "1435") != "1435":
        t["spur"] = t["gauge"]; t["gauge"] = "1435"          # 1000;1435 (Dreischienengleis) zählt als Normalspur
    w["tags"] = t; out_w.append(w)
# Streckengleis endet an der Weiche einer anderen Linie (TG1 Chat 7, 16.12.2026, Daniel 21:51: die 717 Giesshübel – Wiedikon
# mündet in Wiedikon in die 720, «720 nicht aufnehmen»): in den vollständigen Daten läuft dort eine Strecke mit fremder Linie
# weiter. Das Ende ist kein Betriebspunkt und kein Abgang der Region (straenge: kein Strang; die Linie zeichnet der Bahnhofplan
# als seitlichen Abgang, REGELN 2.15). Nebengleise, die nur dort an der Region hängen (Spurwechsel der 720), fallen weg.
_kept_main = {w["id"] for w in out_w if w["tags"].get("railway") == "rail" and not w["tags"].get("service")}
_deg_m = collections.Counter(n for w in out_w if w["id"] in _kept_main for n in (w["nodes"][0], w["nodes"][-1]))
_mid_m = {n for w in out_w if w["id"] in _kept_main for n in w["nodes"][1:-1]}
_kand = {n for n, c in _deg_m.items() if c == 1 and n not in _mid_m}
_kept_ids0 = {w["id"] for w in out_w}
FREMD = set()
for e in D:
    if e["type"] != "way" or e["id"] in _kept_ids0 or e.get("tags", {}).get("service") or e.get("tags", {}).get("railway") not in SCHMAL | {"rail"}: continue
    r_ = e["tags"].get("ref")
    if r_ and r_ not in LIN and _kand & set(e.get("nodes", [])):
        for n in _kand & set(e["nodes"]):
            if n not in FREMD: print("Streckenende an fremder Linie", r_, "Knoten", n)
            FREMD.add(n)
if FREMD:
    _HMN = {n for w in out_w if w["id"] in _kept_main for n in w["nodes"]} - FREMD
    _weg = [w for w in out_w if w["tags"].get("railway") == "rail" and w["tags"].get("service") and set(w["nodes"]) & FREMD
            and not set(w["nodes"]) & _HMN]
    for w in _weg: print("Nebengleis nur an fremder Linie, weg:", w["id"])
    _wid = {w["id"] for w in _weg}; out_w = [w for w in out_w if w["id"] not in _wid]
json.dump(sorted(FREMD), open(os.path.join(OUT, "fremd_enden.json"), "w"))
used = {n for w in out_w for n in w["nodes"]}
weg = K.get("weg_namen", [])
# Betriebspunkte (29.10.2026, Vereina): nicht nur station/halt, sondern jede benannte Betriebsstelle aus OSM
# (Kreuzungs-/Abzweigstellen, Autoverlad, Bahnhofsteile). Gleiche railway:ref = ein Betriebspunkt. Punkte ohne Weiche
# fallen weg (Blockstellen), ausser Personenhalte. Netz: Hauptgleisweichen fern jedes Betriebspunkts werden gemeldet
# und als «?»-Betriebspunkt gezeichnet, damit keine Weiche still verschwindet.
BP_TYP = K.get("bp_typen", ["station", "halt", "yard", "junction", "spur_junction", "crossover", "service_station", "car_shuttle", "site"])
RANG = {t_: i for i, t_ in enumerate(BP_TYP)}
sw_nodes = [e for e in nodes if e.get("tags", {}).get("railway") == "switch" and e["id"] in used]
# Weiche, die in OSM nicht als railway=switch erfasst ist (27.12.2026, Serneus, Trimmis Abzweigung; REGELN 3.4): auf den Streckengleisen der
# Linien treffen sich drei Gleisstücke. Zählt wie eine erfasste Weiche.
_nb = collections.defaultdict(set)
for w in keep:
    if w["tags"].get("railway") in SCHMAL | {"rail"} and w["tags"].get("ref") in LIN | {None} and not w["tags"].get("service"):
        for a_, b_ in zip(w["nodes"], w["nodes"][1:]): _nb[a_].add(b_); _nb[b_].add(a_)
_swi = {e["id"] for e in sw_nodes} | {e["id"] for e in nodes if e.get("tags", {}).get("railway") in ("railway_crossing", "buffer_stop")}
_gg = {n: g for w in keep for n, g in zip(w["nodes"], w["geometry"])}
for n_ in sorted(n_ for n_, v_ in _nb.items() if len(v_) == 3 and n_ not in _swi):
    print(f"  Weiche ohne OSM-Tag: Knoten {n_} bei {_gg[n_]['lat']:.5f},{_gg[n_]['lon']:.5f}")
    _alt = next((e for e in nodes if e["id"] == n_), {})
    sw_nodes.append(dict(type="node", id=n_, lat=_gg[n_]["lat"], lon=_gg[n_]["lon"], tags={**_alt.get("tags", {}), "railway": "switch"}))
    nodes = [e for e in nodes if e["id"] != n_] + [sw_nodes[-1]]
def n_weichen(e, R=250): return sum(1 for q in sw_nodes if math.dist(xy(q), xy(e)) < R)
kand = [e for e in nodes if e.get("tags", {}).get("railway") in BP_TYP and e["tags"].get("name")]
gruppen = {}
for e in sorted(kand, key=lambda e: RANG[e["tags"]["railway"]]):
    t = e["tags"]; key_ = t.get("railway:ref")
    if not key_:                                   # ohne Abkürzung: zum Punkt gleichen Namens oder zum nächsten bis 150 m
        nah_ = [k_ for k_, g_ in gruppen.items() if g_[0]["tags"]["name"] == t["name"] or math.dist(xy(g_[0]), xy(e)) < 150]
        key_ = nah_[0] if nah_ else f"_{e['id']}"
    gruppen.setdefault(key_, []).append(e)
betr, dienst = [], set(); ohne_w = []
for key_, g_ in gruppen.items():
    st = g_[0]; name = st["tags"]["name"]; typ = st["tags"]["railway"]
    if any(x in name for x in weg) or name in K.get("integriert", {}): continue      # integriert: Halt liegt im Plan des Nachbarbahnhofs (Regel R14)
    pv = any(e["tags"]["railway"] in ("station", "halt") for e in g_)
    if min((Point(xy(st)).distance(g) for g in G), default=1e9) > (40 if pv else 80): continue
    if not pv and n_weichen(st) == 0: print(f"  ohne Weiche, kein Plan: {name} ({typ})"); ohne_w.append(st); continue
    stations[name] = st; betr.append(st)
    if not pv: dienst.add(name)
# Netz: jede Weiche auf einem Streckengleis der Linien gehört zu einem Betriebspunkt. Bis «weiche_bp_m» (1000 m) wird sie
# dem nächsten zugeschlagen (dessen Radius wächst bis zur Weiche + 150 m, Kreuzungsschleifen im Vereinatunnel, Weichenkopf
# Selfranga); weiter weg entsteht ein «?»-Betriebspunkt, der im Log gemeldet wird.
haupt_n = {n for w in keep if w["tags"].get("ref") in LIN and not w["tags"].get("service") for n in w["nodes"]}
R_MIN = {}
frei = []
for q in sw_nodes:
    if q["id"] not in haupt_n or not betr: continue
    b_ = min(betr, key=lambda b: math.dist(xy(q), xy(b))); d_ = math.dist(xy(q), xy(b_))
    if d_ <= K.get("weiche_bp_m", 1000): R_MIN[b_["tags"]["name"]] = max(R_MIN.get(b_["tags"]["name"], 0), d_ + 150)
    else: frei.append(q)
# Streckenweichen fern jedes Betriebspunkts: liegt eine benannte Betriebsstelle näher als «weiche_bp_m», die nur keine Weiche im engen
# Umkreis hat (27.12.2026, Kreuzungsstelle Capäls: beide Weichen 450 m entfernt), gehören sie ihr (REGELN 3.4), sonst «?».
for q in list(frei):
    b_ = min(ohne_w, key=lambda b: math.dist(xy(q), xy(b)), default=None)
    if b_ is None or math.dist(xy(q), xy(b_)) > K.get("weiche_bp_m", 1000): continue
    nm = b_["tags"]["name"]; frei.remove(q); R_MIN[nm] = max(R_MIN.get(nm, 0), math.dist(xy(q), xy(b_)) + 150)
    if b_ not in betr: print(f"  Betriebspunkt mit fernen Weichen: {nm}"); stations[nm] = b_; betr.append(b_); dienst.add(nm)
cl = []
for q in frei:
    c_ = next((c_ for c_ in cl if any(math.dist(xy(q), xy(r_)) < 300 for r_ in c_)), None)
    (c_.append(q) if c_ else cl.append([q]))
for i, c_ in enumerate(cl):
    la = sum(q["lat"] for q in c_) / len(c_); lo = sum(q["lon"] for q in c_) / len(c_)
    nm = f"? Weichen {i + 1}"
    print(f"  Hauptgleisweichen ohne Betriebspunkt: {len(c_)} bei {la:.5f},{lo:.5f} -> «{nm}»")
    st = dict(type="node", id=-(i + 1), lat=la, lon=lo, tags=dict(railway="junction", name=nm))
    stations[nm] = st; betr.append(st); dienst.add(nm); nodes.append(st)
    R_MIN[nm] = max(math.dist(xy(q), xy(st)) for q in c_) + 150
# Knotenpläne (3.11.2026): Betriebspunkte ohne ruhige Strecke dazwischen bilden einen gemeinsamen Plan (knoten.json aus
# straenge.py, zweiter Durchgang von region_lauf.py). Der Hauptpunkt behält Namen und Stationsknoten, sein Bereich ist die
# Vereinigung der Bereiche aller Mitglieder; der Plantitel nennt alle.
KNOTEN = json.load(open(sys.argv[4])) if len(sys.argv) > 4 and os.path.exists(sys.argv[4]) else []
ZU = {}                                   # Mitglied -> Hauptpunkt
for g_ in KNOTEN:
    if g_["haupt"] not in stations or not any(b["tags"]["name"] == g_["haupt"] for b in betr): continue
    for m_ in g_["mitglieder"]:
        if m_ != g_["haupt"] and any(b["tags"]["name"] == m_ for b in betr): ZU[m_] = g_["haupt"]
MIT = collections.defaultdict(list)       # Hauptpunkt -> Mitglieder (Knoten), Hauptpunkt zuerst
for b in betr:
    MIT[ZU.get(b["tags"]["name"], b["tags"]["name"])].append(b)
for h_ in MIT: MIT[h_].sort(key=lambda b: b["tags"]["name"] != h_)
alle_bp = list(betr)
betr = [b for b in betr if b["tags"]["name"] not in ZU]
for h_, ms_ in MIT.items():
    if len(ms_) > 1: print(f"  Knotenplan {h_}: " + " · ".join(b["tags"]["name"] for b in ms_))
BPIDS = {b["id"] for b in alle_bp}
out_n = [e for e in nodes if e["id"] in used and e.get("tags", {}).get("railway") not in BP_TYP] + betr
# Anschlussanlage eines anderen Betreibers (25.12.2026, Reste RG1, Hägendorf – Egerkingen, Selzach; REGELN 4.7): endet ein übernommenes
# Nebengleis an einer Weiche, hinter der in den vollständigen Daten nur Nebengleise weitergehen, gehört das Gleis trotzdem an die
# Strecke; netz_lage.py zeichnet es mit Pfeil. Geht an der Weiche in den vollständigen Daten gar nichts weiter, ist es ein Gleisende («ende»). Geht dort eine Strecke weiter (Selnau 110588719), bleibt es wie bisher.
_kid = {w["id"] for w in out_w}
_deg_o = collections.Counter(n for w in out_w if w["tags"].get("railway") == "rail" for n in w["nodes"])
_end_o = {n for w in out_w if w["tags"].get("railway") == "rail" and w["tags"].get("service") for n in (w["nodes"][0], w["nodes"][-1]) if _deg_o[n] == 1}
_weiter = collections.defaultdict(list)
_inw = collections.defaultdict(set)              # Way -> übernommene Knoten (ein am Kreisrand gekürzter Way geht an seinem fehlenden Ende weiter)
for w in out_w: _inw[w["id"]] |= set(w["nodes"])
for e in D:
    if e["type"] == "way" and e.get("tags", {}).get("railway") in SCHMAL | {"rail"}:
        for n in _end_o & set(e.get("nodes", [])) - _inw.get(e["id"], set()): _weiter[n].append(bool(e["tags"].get("service")))
out_n = [dict(e, tags=dict(e["tags"], anschluss="weiter" if _weiter.get(e["id"]) else "ende")) if e["id"] in _end_o
         and e.get("tags", {}).get("railway") == "switch" and all(_weiter.get(e["id"], [])) else e for e in out_n]
# Gleis geht an einem Knoten ohne Weiche weiter (25.12.2026, Pin r20m, Biel Mett): derselbe Vermerk, damit kein Prellbock entsteht
_nda = {e["id"] for e in out_n}
for n in sorted(_end_o - _nda):
    if _weiter.get(n) and all(_weiter[n]):
        g_ = next(g for w in out_w for q, g in zip(w["nodes"], w["geometry"]) if q == n)
        out_n.append(dict(type="node", id=n, lat=g_["lat"], lon=g_["lon"], tags=dict(anschluss="weiter")))
json.dump({"elements": out_n + out_w}, open(os.path.join(OUT, "region.json"), "w"))
# Rohausschnitt (alle Elemente im Rahmen, alle Tags) für lokale Fehlersuche: region_lauf.py --daten roh.json.gz
with gzip.open(os.path.join(OUT, "roh.json.gz"), "wt") as f_: json.dump({"elements": [e for e in D if (e["type"] == "node" and inbox(e)) or (e["type"] == "way" and "geometry" in e and any(inbox(g) for g in e["geometry"]))]}, f_)
# je Betriebspunkt: Kreis, nur der eigene Stationsknoten
BP = {}
def _radius(st):
    name = st["tags"]["name"]
    return K.get("radius_je", {}).get(name, max(K.get("radius_dienst", 400), R_MIN.get(name, 0)) if name in dienst else K.get("radius", 700))   # Bahnhöfe: Radius unverändert (abgenommene Pläne)
# Der Ausschnitt schneidet keinen Spurwechsel entzwei (REGELN 3.2; Grenchen Süd 232216632, Luterbach-Attisholz 251213823, 25.12.2026):
# der abgeschnittene Rest lag als eigenes Gleis zwischen der Doppelspur und schob sie im ganzen Bahnhof auseinander (REGELN 1.4).
# Nur Spurwechsel zwischen zwei Streckengleisen (usage=main an beiden Enden): in Nebengleisen reisst nichts auseinander (Mellingen).
_HGL = {n_ for w in out_w if w["tags"].get("usage") == "main" and not w["tags"].get("service") for n_ in w["nodes"]}
_spwk = collections.Counter(n_ for w in out_w if w["tags"].get("service") == "crossover" for n_ in (w["nodes"][0], w["nodes"][-1]))
_SPWK = {n_ for n_, k_ in _spwk.items() if k_ > 1}      # Spurwechsel aus mehreren Stücken (Luterbach 251213820 + 251213823)
_spww = [w for w in out_w if w["tags"].get("railway") == "rail" and w["tags"].get("service") == "crossover"
         and w["nodes"][0] in _HGL | _SPWK and w["nodes"][-1] in _HGL | _SPWK and {w["nodes"][0], w["nodes"][-1]} & _HGL]
_SPW = []          # Punkte je Spurwechsel, mehrere Stücke hintereinander zählen zusammen (sonst reicht der Ausschnitt nur bis kurz hinter das innere)
while _spww:
    k_ = [_spww.pop(0)]
    while (m_ := next((w for w in _spww if {w["nodes"][0], w["nodes"][-1]} & _SPWK & {n_ for v in k_ for n_ in (v["nodes"][0], v["nodes"][-1])}), None)):
        k_.append(m_); _spww.remove(m_)
    _SPW.append([xy(g) for w in k_ for g in w["geometry"]])
_radius_fest = _radius
def _radius(st):
    R, c = _radius_fest(st), xy(st)
    for q in _SPW:
        d_ = [math.dist(p_, c) for p_ in q]
        if not min(d_) <= R < max(d_) <= R + 150: continue
        # nur der eigene Spurwechsel: der Bahnhof liegt am inneren Ende am nächsten (Mellingen: der Spurwechsel von Gruemet auf der 650)
        p_ = q[d_.index(min(d_))]
        if min(betr, key=lambda b_: min(math.dist(p_, xy(m_)) for m_ in MIT[b_["tags"]["name"]]))["id"] != st["id"]: continue
        R = round(max(d_) + 25)
    return R
_KR = [(st["id"], xy(m_), _radius(m_)) for st in betr for m_ in MIT[st["tags"]["name"]]]   # Knotenplan: ein Kreis je Mitglied, gleiche id
# Bereiche (30.10.2026, Verkettung): überlappen sich zwei Kreise, gehört jeder Punkt nur zum nächsten Betriebspunkt
# (Grenze in der Mitte, «bp_voronoi_m» Zuschlag über die Mitte hinaus). Vorher lagen dieselben Gleise in zwei Plänen
# (Sasslatsch / Sagliains Sasslatsch, Sagliains / Autoverlad) und erschienen im Regionalplan doppelt oder als Pfeile.
# «bp_voronoi»: false = nur Kreise wie bisher.
# Grenze nicht in der Mitte zwischen den Betriebspunkten, sondern zwischen ihren äussersten Weichen (Betriebspunkt und alle
# Verzweigungen, die zu ihm gehören, sind die «Kerne» des Bereichs): so bleibt hinter jeder Weiche Platz für die
# abgehenden Gleise (Sagliains Sasslatsch: Nebengleis 46 m nach der Weiche abgeschnitten, fiel mit dem Streckengleis zusammen).
_VOR = K.get("bp_voronoi", True); _VTOL = K.get("bp_voronoi_m", 0)
import numpy as _np, collections
ntag_ = {e["id"]: e.get("tags", {}) for e in nodes}
_dg_all = collections.Counter(n for w in out_w if w["tags"].get("railway") == "rail" for a_, b_ in zip(w["nodes"], w["nodes"][1:]) for n in (a_, b_))
_npos = {n: xy(g) for w in out_w if w["tags"].get("railway") == "rail" for n, g in zip(w["nodes"], w["geometry"])}
_verzw = [n for n in _npos if _dg_all[n] >= 3 or ntag_.get(n, {}).get("railway") == "switch"]
_KERN = {i_: [c_] for i_, c_, R_ in _KR}
_ZU = {}
# Weiche nur zum Betriebspunkt, den sie auf dem Gleis ohne grossen Umweg erreicht (RG2 25.12.2026, Baden Oberstadt kreuzt die 710
# nur; ≤ 5 × Luftlinie, mindestens 1500 m; gleich in straenge.py «_erreichbar», REGELN 3.2)
import networkx as _nx0
_GA0 = _nx0.Graph()
for w in out_w:
    if w["tags"].get("railway") == "rail":
        for a_, b_ in zip(w["nodes"], w["nodes"][1:]):
            if a_ != b_: _GA0.add_edge(a_, b_, l=math.dist(_npos[a_], _npos[b_]))
_GWEG = {}
def _erreichbar(n, c, luft):
    if c not in _GWEG:
        n0 = min(_GA0, key=lambda m: math.dist(_npos[m], c))      # eigene Gleise: vom nächsten aus
        nah_ = {m for m in _nx0.single_source_dijkstra_path_length(_GA0, n0, cutoff=800, weight="l") if math.dist(_npos[m], c) < 80} | {n0}
        _GWEG[c] = _nx0.multi_source_dijkstra_path_length(_GA0, nah_, cutoff=8000, weight="l") if math.dist(_npos[n0], c) < 80 else None
    return _GWEG[c] is None or _GWEG[c].get(n, 0) <= max(1500, 5 * luft)      # nicht verbunden (andere Spur): kein Urteil
for n in _verzw:
    _cov = [(math.dist(_npos[n], c_), i_, c_) for i_, c_, R_ in _KR if math.dist(_npos[n], c_) <= R_]
    _ce = [x for x in _cov if _erreichbar(n, x[2], x[0])]
    if _ce and min(_ce)[0] <= 1.6 * min(_cov)[0]: _cov = _ce       # nur, wenn der andere Betriebspunkt fast gleich nah liegt
    _cov = [x[:2] for x in _cov]
    if _cov: _ZU[n] = min(_cov)
# Kreuzungsgleis (5.11.2026, Belmont – Châtelard): Nebengleis bis «kreuzungsgleis_m» (600 m) mit beiden Enden auf demselben
# Streckengleis - beide Weichen zum Betriebspunkt des näheren Endes (sonst schneidet die Bereichsgrenze das Gleis)
_mw = collections.defaultdict(set)
for w in out_w:
    if w["tags"].get("railway") == "rail" and not w["tags"].get("service"):
        for n in w["nodes"]: _mw[n].add(w["id"])
for w in out_w:
    if w["tags"].get("railway") != "rail" or not w["tags"].get("service"): continue
    a_, b_ = w["nodes"][0], w["nodes"][-1]
    if a_ not in _ZU or b_ not in _ZU or _ZU[a_][1] == _ZU[b_][1] or not (_mw[a_] and _mw[b_]): continue
    if sum(math.dist(_npos[x], _npos[y]) for x, y in zip(w["nodes"], w["nodes"][1:]) if x in _npos and y in _npos) > K.get("kreuzungsgleis_m", 600): continue
    z_ = min(_ZU[a_], _ZU[b_]); _ZU[a_] = (_ZU[a_][0], z_[1]); _ZU[b_] = (_ZU[b_][0], z_[1])
# Kreuzungsstelle aus Streckengleisen (18.11.2026, Testregion SZU Borrweg: beide Gleise der Kreuzungsstelle sind 713,
# kein service – die Ostweiche ging an Binz (247 gegen 251 m), die Westweiche an Friesenberg; Borrweg blieb eine Doppelspur
# ohne Weichen, Binz hatte die Weiche am Planrand mit zwei aufeinanderliegenden Stumpen, G0 GG). REGELN 3.5: zwei getrennte
# Wege zwischen denselben zwei Verzweigungen, beide ≤ «kreuzungsgleis_m», bilden eine Kreuzungsstelle; ihre Verzweigungen
# gehören zum Betriebspunkt, der der Mitte am nächsten liegt (nur wo die Regel oben sie noch getrennt lässt).
_kg = collections.defaultdict(set)
for w in out_w:
    if w["tags"].get("railway") != "rail": continue
    for a_, b_ in zip(w["nodes"], w["nodes"][1:]):
        if a_ in _npos and b_ in _npos: _kg[a_].add(b_); _kg[b_].add(a_)
_kz = {n for n in _kg if len(_kg[n]) >= 3}
_kst = collections.defaultdict(list)               # (Verzweigung, Verzweigung) -> Längen der Wege dazwischen
for a_ in _kz:
    for n1 in _kg[a_]:
        prev, cur, L_ = a_, n1, math.dist(_npos[a_], _npos[n1])
        while cur not in _kz and len(_kg[cur]) == 2 and L_ <= K.get("kreuzungsgleis_m", 600):
            nx_ = [m for m in _kg[cur] if m != prev][0]; L_ += math.dist(_npos[cur], _npos[nx_]); prev, cur = cur, nx_
        if cur in _kz and cur != a_ and a_ < cur and L_ <= K.get("kreuzungsgleis_m", 600): _kst[(a_, cur)].append(L_)
for (a_, b_), Ls in _kst.items():
    if len(Ls) < 2 or a_ not in _ZU or b_ not in _ZU or _ZU[a_][1] == _ZU[b_][1]: continue
    m_ = ((_npos[a_][0] + _npos[b_][0]) / 2, (_npos[a_][1] + _npos[b_][1]) / 2)
    kand_ = [(math.dist(m_, c_), i_) for i_, c_, R_ in _KR if math.dist(_npos[a_], c_) <= R_ and math.dist(_npos[b_], c_) <= R_]
    if not kand_: continue
    i_ = min(kand_)[1]; _ZU[a_] = (_ZU[a_][0], i_); _ZU[b_] = (_ZU[b_][0], i_)
    print(f"  Kreuzungsstelle {a_}–{b_} ({', '.join(f'{x:.0f}' for x in Ls)} m) -> Betriebspunkt {i_}")
for n, (d_, i_) in _ZU.items(): _KERN[i_].append(_npos[n])
_KERN = {i_: _np.array(v_, float) for i_, v_ in _KERN.items()}
def _dk(p_, i_): return float(_np.min(_np.hypot(*(_KERN[i_] - _np.array(p_, float)).T)))
def _bereich(sid, c, R):
    eigen = [(c1, R1) for i1, c1, R1 in _KR if i1 == sid] or [(c, R)]
    andere = [(i2, c2, R2) for i2, c2, R2 in _KR if i2 != sid and any(math.dist(c1, c2) < R1 + R2 + 200 for c1, R1 in eigen)]
    # Knotenplan: zwischen zwei Mitgliedern bleibt nichts weg (RG2, Heitersberglinie Ost – Killwangen West: 15 m Lücke zwischen den Kreisen)
    _zw = [LineString([c1, c2]).buffer(150) for i_, (c1, R1) in enumerate(eigen) for c2, R2 in eigen[i_ + 1:] if R1 + R2 < math.dist(c1, c2) + 300 and math.dist(c1, c2) <= 1200]
    drin = lambda p_: any(math.dist(p_, c1) <= R1 for c1, R1 in eigen) or any(z_.contains(Point(p_)) for z_ in _zw)
    if not _VOR or not andere: return drin
    return lambda p_: drin(p_) and all(_dk(p_, sid) <= _dk(p_, i2) + _VTOL for i2, c2, R2 in andere if math.dist(p_, c2) <= R2)
# Ganze Anlage bei einem Betriebspunkt (Depot Giesshübel, Daniel 25.12.2026, REGELN 3.6): «anlage_ganz» nennt den Betriebspunkt, dessen
# Nebengleisfeld nicht an der Bereichsgrenze aufhört. Dazu gehören alle Nebengleise, die ohne Streckengleis dazwischen an seinen hängen.
_GANZ = {}                                      # Way -> Betriebspunkt
_neb = [w for w in out_w if w["tags"].get("railway") == "rail" and w["tags"].get("service")]
_nan = collections.defaultdict(list)
for w in _neb:
    for n in w["nodes"]: _nan[n].append(w)
for st in betr:
    if st["tags"]["name"] not in K.get("anlage_ganz", []): continue
    in_ = _bereich(st["id"], xy(st), _radius(st)); feld_ = {}
    q_ = [w for w in _neb if any(_mw[n] and in_(_npos[n]) for n in w["nodes"])]
    while q_:
        w = q_.pop()
        if w["id"] in feld_: continue
        feld_[w["id"]] = w
        q_ += [v for n in w["nodes"] if not _mw[n] for v in _nan[n] if v["id"] not in feld_]
    _GANZ.update({i_: st["id"] for i_ in feld_})
    _neu = sorted(i_ for i_, w in feld_.items() if not all(in_(xy(g)) for g in w["geometry"]))
    print(f"  Anlage ganz bei {st['tags']['name']}: {len(feld_)} Nebengleise, über die Bereichsgrenze: {_neu}")
def _abst(p, a, b):          # Abstand Punkt – Strecke
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = min(max(((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2, 0), 1) if L2 else 0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
for st in betr:
    name = st["tags"]["name"]; key = slug(name); R = _radius(st)
    c = xy(st); el = []; innen_ = _bereich(st["id"], c, R)
    _gkn = {n for w in _neb if _GANZ.get(w["id"]) == st["id"] for n in w["nodes"]}
    _ms = MIT[name]; R = max(math.dist(c, xy(m_)) + _radius(m_) for m_ in _ms)      # Knotenplan: Kreis um alle Mitglieder
    for e in out_n:
        if e["type"] == "node" and e["id"] in BPIDS:
            if e["id"] != st["id"]: continue
            e = dict(e); e["tags"] = dict(e["tags"], railway="station"); e["tags"].pop("public_transport", None)
            el.append(e); continue
        if innen_(xy(e)) or e["id"] in _gkn: el.append(e)
    sp_here = {w["tags"].get("spur", "1435") for w in out_w if w["tags"].get("railway") == "rail" and min(math.dist(xy(g), xy(m_)) for g in w["geometry"] for m_ in _ms) < 100}   # 100 m: Betriebsstellenknoten liegen in OSM oft neben dem Gleis (Selfranga Süd 61 m)
    # Liegt auf einem langen geraden Gleis kein Gleispunkt innert 100 m, zählt der Abstand zur Linie (Zizers Altlöser: Kreuzungsstelle ohne
    # Spur galt als Halt, ihr Kreuzungsgleis fehlte im Plan, 27.12.2026)
    if not sp_here:
        sp_here = {w["tags"].get("spur", "1435") for w in out_w if w["tags"].get("railway") == "rail" and min(_abst(xy(m_), xy(a_), xy(b_)) for a_, b_ in zip(w["geometry"], w["geometry"][1:]) for m_ in _ms) < 100}
    for w in out_w:
        if w["tags"].get("railway") == "rail" and w["tags"].get("spur", "1435") not in sp_here: continue   # nur die Spuren dieses Betriebspunkts (Belmont: keine SBB-Gleise)
        if w["tags"].get("railway") == "platform" or w["tags"].get("public_transport") == "platform":
            # Perron nur beim nächstgelegenen Betriebspunkt (29.10.2026: Perron 3/4 Sagliains lag im Kreis des Autoverlads)
            _pm = (sum(xy(g)[0] for g in w["geometry"]) / len(w["geometry"]), sum(xy(g)[1] for g in w["geometry"]) / len(w["geometry"]))
            if min(alle_bp, key=lambda b_: math.dist(xy(b_), _pm)) not in _ms: continue
        _perron = w["tags"].get("railway") == "platform" or w["tags"].get("public_transport") == "platform"
        if _GANZ.get(w["id"], st["id"]) != st["id"]: continue
        runs = [list(zip(w["nodes"], w["geometry"]))] if w["id"] in _GANZ else kreis_runs(w, c, R, None if _perron else innen_)     # Perrons ganz (schon dem nächsten Betriebspunkt zugeteilt)
        for k, r in enumerate(runs):
            v = dict(w); v["id"] = w["id"] if k == 0 else w["id"] * 100 + k
            v["nodes"] = [n for n, _ in r]; v["geometry"] = [g for _, g in r]; el.append(v)
    json.dump({"elements": el}, open(os.path.join(OUT, f"{key}.json"), "w"))
    # Echte Gleisenden (5.11.2026, Rochers de Naye: das Endgleis der Zahnradbahn endet am Rand des Ausschnitts und galt
    # als Datenrand, also als Abgang «Linie 122 Glion →» mit Pfeil). Die Schweiz-Daten haben dort keinen Rand: ein Knoten,
    # der auch in den vollständigen Daten nur an einem Gleis hängt, ist ein Gleisende (Stumpen), kein Abgang.
    _ge = sorted({v["nodes"][k_] for v in el if v["type"] == "way" and v["tags"].get("railway") in SCHMAL | {"rail"}
                  for k_ in (0, -1) if v["nodes"][k_] > 0 and _DEG_D[v["nodes"][k_]] == 1})
    spuren = sorted({w["tags"].get("spur", "1435") for w in out_w if w["tags"].get("railway") == "rail"
                     and min(math.dist(xy(g), c) for g in w["geometry"]) < 100}) or sorted(sp_here)
    BP[key] = dict(name=name, id=st["id"], lat=st["lat"], lon=st["lon"], radius=R, spuren=spuren, gleisenden=_ge,
                   weichen=sum(1 for e in out_n if e.get("tags", {}).get("railway") == "switch" and math.dist(xy(e), c) < min(R, 600)),
                   normalspur=name in K.get("normalspur", {}), dienst=name in dienst)
    if len(_ms) > 1:
        BP[key]["mitglieder"] = [m_["tags"]["name"] for m_ in _ms]
        # Titel: Hauptpunkt, dann die übrigen ohne wiederholten Ortsnamen (Sagliains · Autoverlad · Sasslatsch)
        _alle = {b_["tags"]["name"] for b_ in alle_bp}
        _kurz = lambda m_: m_[len(name):].strip() if m_.startswith(name + " ") and m_[len(name):].strip() not in _alle else m_
        BP[key]["titel"] = " · ".join([name] + [_kurz(m_) for m_ in BP[key]["mitglieder"][1:]])
        BP[key]["weichen"] = sum(1 for e in out_n if e.get("tags", {}).get("railway") == "switch" and innen_(xy(e)))
json.dump(BP, open(os.path.join(OUT, "betriebspunkte.json"), "w"), ensure_ascii=False, indent=1)
# Fernpunkte für Abgangsziele (29.10.2026, Klosters: 910 und 915 verlassen den Bahnhof in Schleifen, die Peilung am
# Planrand zeigt nach Westen). Aus den vollständigen Daten (nicht dem gekürzten Ausschnitt): je Knoten im Ausschnitt
# eines Betriebspunkts und je Nachbar der erste Punkt 3 km Luftlinie weiter auf dem Streckengleis (gleiche Linie, möglichst gerade).
# spurplan_schema.py peilt mit <slug>_fern.json auf diesen Punkt.
import networkx as _nx
_GF = _nx.Graph(); _PF = {}; _RF = {}
for w in D:
    if w["type"] != "way" or "geometry" not in w or w["tags"].get("railway") not in SCHMAL | {"rail"} or w["tags"].get("service"): continue
    for n, g in zip(w["nodes"], w["geometry"]): _PF[n] = xy(g)
    for a_, b_ in zip(w["nodes"], w["nodes"][1:]): _GF.add_edge(a_, b_); _RF[(a_, b_)] = _RF[(b_, a_)] = w["tags"].get("ref")
def _fern(n0, n1, R_=3000.0, L=15000.0):
    """Weiter auf der Strecke, bis 3 km Luftlinie erreicht sind (Kehren: Klosters–Cavadürli), höchstens 15 km Gleis."""
    prev, cur, d = n0, n1, math.dist(_PF[n0], _PF[n1]); r0 = _RF.get((n0, n1))
    while d < L and math.dist(_PF[cur], _PF[n0]) < R_:
        nx_ = [m for m in _GF[cur] if m != prev]
        if not nx_: break
        h0 = math.atan2(_PF[cur][1] - _PF[prev][1], _PF[cur][0] - _PF[prev][0])
        m = min(nx_, key=lambda m: (_RF.get((cur, m)) != r0, abs((math.atan2(_PF[m][1] - _PF[cur][1], _PF[m][0] - _PF[cur][0]) - h0 + math.pi) % (2 * math.pi) - math.pi)))
        d += math.dist(_PF[cur], _PF[m]); prev, cur = cur, m
    x_, y_ = _PF[cur]
    return [S + y_ / KY, W + x_ / KX]
for key, b in BP.items():
    c = xy(b); F = {}
    for n in _GF:
        if math.dist(_PF[n], c) <= b["radius"]: F[str(n)] = {str(m): _fern(n, m) for m in _GF[n]}
    for rid, (i_, o_) in RAND.items():    # künstliche Randknoten: Richtung innen → aussen
        if i_ in _GF and o_ in _GF[i_]: F[str(rid)] = {str(o_): _fern(i_, o_)}
    json.dump(F, open(os.path.join(OUT, f"{key}_fern.json"), "w"))
# Fernpunkte an den offenen Enden der Regionsdaten (30.10.2026, Abgang 915 West hiess «Landquart»: die Strecke nach
# Davos läuft zuerst nach Westen): je Endknoten eines Streckengleises, das in den vollständigen Daten weiterläuft, der
# erste Punkt 3 km Luftlinie weiter. topologie_linien.py peilt die Abgangsziele darauf.
_kept_ids = {w["id"] for w in out_w}
_deg_k = collections.Counter(n for w in out_w if w["tags"].get("railway") == "rail" for n in (w["nodes"][0], w["nodes"][-1]))
_mid_k = {n for w in out_w if w["tags"].get("railway") == "rail" for n in w["nodes"][1:-1]}
FE = {}
for w in out_w:
    if w["tags"].get("railway") != "rail" or w["tags"].get("service"): continue
    for n in (w["nodes"][0], w["nodes"][-1]):
        if _deg_k[n] != 1 or n in _mid_k: continue
        if n in RAND:                      # künstlicher Randpunkt (Kreis um einen Ast): innen -> aussen
            i_, o_ = RAND[n]
            if i_ in _GF and o_ in _GF[i_]: FE[str(n)] = _fern(i_, o_)
            continue
        if n not in _GF: continue
        drin = w["nodes"][1] if n == w["nodes"][0] else w["nodes"][-2]
        for m in _GF[n]:
            if m != drin and m in _PF: FE[str(n)] = _fern(n, m); break
json.dump(FE, open(os.path.join(OUT, "fern_enden.json"), "w")); print("Fernpunkte an Datenenden:", len(FE))
# Übersicht der Schmalspur-Linien im Ausschnitt (ref / Betreiber), damit neue Regionen die richtigen «linien» bekommen
import collections
_r = collections.Counter((w["tags"].get("ref", "-"), w["tags"].get("operator", "-"), w["tags"].get("name", "")[:30]) for w in ways if w["tags"].get("railway") in SCHMAL | {"rail"} and w["tags"].get("usage") in ("main", "branch", None))
print("Linien im Ausschnitt (ref, Betreiber, Name: Anzahl Ways):")
for (r_, o_, n_), c_ in sorted(_r.items(), key=lambda x: -x[1])[:25]: print(f"  {r_:8s} {o_:20s} {n_:30s} {c_}")
print(f"Region: {len(out_w)} Ways, {len(out_n)} Knoten, {len(BP)} Betriebspunkte")
for k, v in sorted(BP.items(), key=lambda x: x[1]["lon"]): print(f"  {k:28s} {v['name']:28s} Weichen {v['weichen']:2d} Spur {','.join(v['spuren'])}")

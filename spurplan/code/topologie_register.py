"""Topologie-Register und -Inventur (Schritt T0, Daniel 29.11.2026: «jede Weiche genau an einem Ort der Wahrheit»).

  python3 topologie_register.py <arbeitsordner> <NAME> <regionsplan.svg> <ausgabe.json> [--region <schlüssel>]

Liest im Arbeitsordner einer Regionsrechnung (netz_lage.py ist dort gelaufen):
  <NAME>_freie_strecke.json   was netz_lage auf der freien Strecke zeichnet (Spurwechsel, Nebengleise, mit OSM-Ways)
  <osm>.json                  OSM-Daten der Region (Name steht in der Datei oben)
  <plan>_netz.json            Netzmodell je Bahnhofplan (weichen_osm, im_plan) – sonst <plan>_ports.json (ways)
Register: jede OSM-Weiche (railway=switch) an einem Hauptgleis oder Spurwechsel der Region mit ihren Orten
(Bahnhofplan X, Strecke A–B). Befunde (Regel HT8, REGELN Kopf «HT»):
  HT8a doppelt  – dieselbe Weiche an zwei Orten gezeichnet (zwei Bahnhofpläne, oder Bahnhofplan und Strecke)
  HT8b fehlt    – Weiche an der gezeichneten Strecke, aber an keinem Ort gezeichnet (auch «weggelassen»/«unsicher»)
  HT8c ohne OSM – von Hand gezeichneter Spurwechsel ohne OSM-Weiche (Lage «xo_manuell»)
  HT8d geteilt  – die zwei Weichen eines Spurwechsels liegen an verschiedenen Orten (Planfenster schneidet ihn)
Absolut, ohne Basis: offen ist eine Stelle, bis sie behoben oder von Daniel als Ausnahme bestätigt ist
(spurplan/topologie_ausnahmen.json).
"""
import json, os, sys, math, re, collections
W_, NAME, SVG, AUS = sys.argv[1:5]
REG = sys.argv[sys.argv.index("--region") + 1] if "--region" in sys.argv else NAME
HERE = os.path.dirname(os.path.abspath(__file__))
FS = json.load(open(os.path.join(W_, f"{NAME}_freie_strecke.json")))
_osm = json.load(open(os.path.join(W_, FS["osm"])))
D = _osm["elements"] if isinstance(_osm, dict) else _osm
NODE = {e["id"]: e for e in D if e["type"] == "node"}
WAYS = {e["id"]: e for e in D if e["type"] == "way" and e.get("tags", {}).get("railway") in ("rail", "narrow_gauge", "light_rail")
        and not e["tags"].get("disused") and not e["tags"].get("abandoned")}
def ll(n):
    e = NODE.get(n)
    if e and "lat" in e: return (e["lat"], e["lon"])
    for w in WAYS.values():
        if n in w["nodes"]:
            g = w["geometry"][w["nodes"].index(n)]; return (g["lat"], g["lon"])
    return None
GEO = {}
for w in WAYS.values():
    for n, g in zip(w["nodes"], w.get("geometry", [])):
        if g: GEO.setdefault(n, (g["lat"], g["lon"]))
INC = collections.defaultdict(set)
for w in WAYS.values():
    for n in w["nodes"]: INC[n].add(w["id"])
def hauptgleis(w): return not WAYS[w]["tags"].get("service")
SW = [n for n, e in NODE.items() if e.get("tags", {}).get("railway") == "switch" and n in INC and n in GEO]
# relevant: Weiche an einem Hauptgleis oder an einem Spurwechsel (crossover)
SW = [n for n in SW if any(hauptgleis(w) or WAYS[w]["tags"].get("service") == "crossover" for w in INC[n])]
KX = lambda lat: 111320 * math.cos(math.radians(lat))
def dist_m(a, b): return math.hypot((a[1] - b[1]) * KX(a[0]), (a[0] - b[0]) * 110540)
def dist_poly(p, pl):
    best = 1e18
    for (a0, o0), (a1, o1) in zip(pl, pl[1:]):
        k = KX(p[0]); ax, ay = (o0 - p[1]) * k, (a0 - p[0]) * 110540; bx, by = (o1 - p[1]) * k, (a1 - p[0]) * 110540
        dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
        t = 0 if L2 == 0 else max(0, min(1, -(ax * dx + ay * dy) / L2))
        best = min(best, math.hypot(ax + t * dx, ay + t * dy))
    return best
# Orte je Weiche: Bahnhofpläne (dieselbe Funktion wie netz_lage.py, topologie_orte.py) und freie Strecke
sys.path.insert(0, HERE)
import topologie_orte as TO
ORT = collections.defaultdict(list)
for n, pl in TO.alle_plan_weichen(W_, FS["plaene"], INC, set(SW), ways=list(WAYS.values())).items():
    for p in pl: ORT[n].append(("plan", p))
for z in FS["zeichnung"]:
    if z["art"] not in ("spurwechsel", "nebengleis", "hand_nebengleis", "hand_spurwechsel"): continue   # Hand-Spurwechsel mit OSM-Way (T0b)
    zw = set(z["ways"])
    for n in SW:
        if INC[n] & zw: ORT[n].append(("strecke", f'{z["a"]}–{z["b"]}'))
FEHLEN = collections.defaultdict(list)
for z in FS["zeichnung"]:
    if z["art"] in ("weggelassen", "unsicher"):
        for n in SW:
            if INC[n] & set(z["ways"]): FEHLEN[n].append(f'{z["art"]} auf {z["a"]}–{z["b"]}')
STR = [(s["a"], s["b"], s["ll"]) for s in FS["strecken"]]
REFS = {(s["a"], s["b"]): set(s.get("refs", [])) for s in FS["strecken"]}
def strecke_von(p, n=None):
    """nächste gezeichnete Strecke; eine Weiche an einer anderen Linie (eigene Liniennummer, z. B. 717 als Abgang neben
    der SZU, REGELN 2.15) gehört nicht zu dieser Strecke"""
    best = (1e9, None, None, None)
    for i_, (a, b, pl) in enumerate(STR):
        if n is not None and REFS.get((a, b)):
            rf = {WAYS[w]["tags"].get("ref") for w in INC[n] if hauptgleis(w) and WAYS[w]["tags"].get("ref")}
            if rf and not rf & REFS[(a, b)]: continue
        d = dist_poly(p, pl)
        if d < best[0]: best = (d, a, b, i_)
    return best
reg = []
for n in sorted(SW):
    p = GEO[n]; orte = sorted(set(ORT.get(n, [])))
    d, a, b, si = strecke_von(p, n)
    e = dict(id=n, lat=p[0], lon=p[1], orte=[f"{k}:{v}" for k, v in orte], gleise=sorted(INC[n]),
             hauptgleis=any(hauptgleis(w) for w in INC[n]), strecke=f"{a}–{b}" if a else None, _si=si, abstand_strecke_m=round(d))
    if len(orte) >= 2: e["befund"] = "HT8a"
    elif not orte and (FEHLEN.get(n) or d < 40): e["befund"] = "HT8b"; e["grund"] = FEHLEN.get(n) or ["an keinem Ort gezeichnet"]
    reg.append(e)
# HT8d: Spurwechsel (crossover) geteilt – seine beiden Weichen liegen nicht am selben Ort (Planfenster schneidet ihn)
_ids = {e["id"]: e for e in reg if e.get("id")}
_orte0 = {k: list(v["orte"]) for k, v in _ids.items()}
def _laenge(w): return sum(dist_m(GEO[u], GEO[v]) for u, v in zip(w["nodes"], w["nodes"][1:]) if u in GEO and v in GEO)
for w in WAYS.values():
    a, b = w["nodes"][0], w["nodes"][-1]
    if a not in _ids or b not in _ids: continue
    if not (w["tags"].get("service") == "crossover" or (not w["tags"].get("usage") and not w["tags"].get("service") and _laenge(w) < 300)): continue
    oa, ob = _orte0[a], _orte0[b]
    if set(oa) != set(ob) and (oa or ob):
        for n in (a, b):
            if _ids[n].get("befund") in (None, "HT8b"):
                _ids[n]["befund"] = "HT8d"; _ids[n]["grund"] = [f"Spurwechsel {w['id']}: Weiche {a} {oa or ['nirgends']}, Weiche {b} {ob or ['nirgends']}"]
                _ids[n]["orte"] = sorted(set(oa) | set(ob))
for z in FS["zeichnung"]:
    if z["art"] == "hand_spurwechsel" and not z["ways"]:
        reg.append(dict(id=None, befund="HT8c", strecke=f'{z["a"]}–{z["b"]}', t=z.get("t"), orte=[f'strecke:{z["a"]}–{z["b"]}']))
# Ausnahmen (Daniel bestätigt)
AUSN = {}
_af = os.path.join(os.path.dirname(HERE), "topologie_ausnahmen.json")
if os.path.exists(_af): AUSN = {str(a["id"]): a for a in json.load(open(_af)).get("ausnahmen", []) if a.get("region") in (None, REG)}
# Stellen: Weichen mit Befund, die zusammengehören (gemeinsames Gleis oder < 120 m, gleiche Orte), zu einer Zeile
bef = [e for e in reg if e.get("befund")]
grp = []
for e in bef:
    for g in grp:
        f = g[0]
        if f["befund"] == e["befund"] and f.get("orte") == e.get("orte") and e.get("id") and f.get("id") and \
                (INC[e["id"]] & INC[f["id"]] or dist_m((e["lat"], e["lon"]), (f["lat"], f["lon"])) < 120):
            g.append(e); break
    else: grp.append([e])
# Lage im Regionalplan (für Ausschnitte): Mittelpunkt der Bahnhofpläne in der Zeichnung
svg = open(SVG).read() if os.path.exists(SVG) else ""
MITTE = {}
for m in re.finditer(r'<g data-st="([^"]+)"[^>]*transform="translate\(([-\d.]+),([-\d.]+)\)', svg):
    MITTE[m.group(1)] = (float(m.group(2)), float(m.group(3)))
NAMEN = {}
for m in re.finditer(r'<g data-st="([^"]+)" data-name="([^"]+)"', svg): NAMEN[m.group(2)] = m.group(1)
def _matrix(t):
    import numpy as np
    M = np.eye(3)
    for f, a in re.findall(r'(translate|rotate|scale)\(([^)]*)\)', t):
        v = [float(x) for x in re.split(r'[ ,]+', a.strip()) if x]
        if f == "translate": T = np.array([[1, 0, v[0]], [0, 1, v[1] if len(v) > 1 else 0], [0, 0, 1]])
        elif f == "scale": T = np.diag([v[0], v[1] if len(v) > 1 else v[0], 1])
        else:
            c, s_ = math.cos(math.radians(v[0])), math.sin(math.radians(v[0])); T = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
        M = M @ T
    return M
TRF = {m.group(1): _matrix(m.group(2)) for m in re.finditer(r'<g data-st="([^"]+)"[^>]*transform="([^"]+)"', svg)}
PLANXY = {}
for p in FS["plaene"]:
    f = os.path.join(W_, f"{p}_netz.json")
    if p in TRF and os.path.exists(f):
        for k, v in json.load(open(f)).get("knoten", {}).items():
            if v.get("x") is not None and v.get("y") is not None:
                q = TRF[p] @ [v["x"], v["y"], 1]; PLANXY[(p, int(k))] = (round(float(q[0]), 1), round(float(q[1]), 1))
ZXY = {}
for z in FS["zeichnung"]:
    if z.get("xy"):
        for w in z["ways"]: ZXY[w] = tuple(z["xy"])
def lage(e):
    pl = [o.split(":", 1)[1] for o in e.get("orte", []) if o.startswith("plan:")]
    exakt = [PLANXY[(p, e["id"])] for p in pl if (p, e.get("id")) in PLANXY] + [ZXY[w] for w in e.get("gleise", []) if w in ZXY]
    if exakt: return exakt[0]
    # Strecke: Anteil längs der OSM-Strecke auf die gezeichnete Linie übertragen (erste Linie der Strecke, von a nach b)
    if e.get("strecke") and e.get("lat") is not None:
        a, b = e["strecke"].split("–", 1)
        st = FS["strecken"][e["_si"]] if e.get("_si") is not None else None
        st = st if st and st.get("px") else None
        if st:
            pl_ = st["ll"]; cum = [0.0]
            for u, v in zip(pl_, pl_[1:]): cum.append(cum[-1] + dist_m(u, v))
            i = min(range(len(pl_)), key=lambda j: dist_m(pl_[j], (e["lat"], e["lon"]))); t = cum[i] / (cum[-1] or 1)
            px = st["px"]; cp = [0.0]
            for u, v in zip(px, px[1:]): cp.append(cp[-1] + math.dist(u, v))
            z = t * cp[-1]
            for j in range(1, len(px)):
                if cp[j] >= z:
                    f = (z - cp[j - 1]) / ((cp[j] - cp[j - 1]) or 1)
                    return (round(px[j - 1][0] + f * (px[j][0] - px[j - 1][0]), 1), round(px[j - 1][1] + f * (px[j][1] - px[j - 1][1]), 1))
    pts = [MITTE[p] for p in pl if p in MITTE]
    if not pts and e.get("strecke"):
        a, b = e["strecke"].split("–", 1)
        pa, pb = MITTE.get(NAMEN.get(a)), MITTE.get(NAMEN.get(b))
        if pa and pb and e.get("lat"):
            sl = [s for s in STR if s[0] == a and s[1] == b]
            if sl:
                pl_ = sl[0][2]; best = min(range(len(pl_)), key=lambda i: dist_m(pl_[i], (e["lat"], e["lon"])))
                t = best / max(1, len(pl_) - 1); pts = [(pa[0] + t * (pb[0] - pa[0]), pa[1] + t * (pb[1] - pa[1]))]
        elif pa or pb: pts = [pa or pb]
    if not pts: return None
    return (round(sum(p[0] for p in pts) / len(pts), 1), round(sum(p[1] for p in pts) / len(pts), 1))
TXT = dict(HT8a="Weiche an zwei Orten gezeichnet", HT8b="Weiche fehlt im Plan", HT8c="Spurwechsel von Hand ohne OSM-Weiche",
           HT8d="Spurwechsel geteilt (Planrand schneidet ihn)")
stellen = []
for g in grp:
    f = g[0]; ids = [e["id"] for e in g if e.get("id")]
    key = f'{REG}:{f["befund"]}:{min(ids) if ids else f.get("strecke")}'
    st = dict(schluessel=key, region=REG, regel=f["befund"], text=TXT[f["befund"]], weichen=ids, orte=f.get("orte"),
              strecke=f.get("strecke"), grund=f.get("grund"), lage=lage(f), lagen=[lage(e) for e in g],
              osm=[f"https://www.openstreetmap.org/node/{i}" for i in ids[:4]])
    a_ = AUSN.get(key) or next((AUSN[str(i)] for i in ids if str(i) in AUSN), None)
    st["status"] = "ausnahme" if a_ else "offen"
    if a_: st["ausnahme"] = a_.get("grund")
    stellen.append(st)
out = dict(region=REG, plan=os.path.basename(SVG), weichen=len([e for e in reg if e.get("id")]),
           orte=collections.Counter(o.split(":")[0] for e in reg for o in e.get("orte", [])),
           offen=sum(1 for s in stellen if s["status"] == "offen"), stellen=stellen, register=reg)
os.makedirs(os.path.dirname(os.path.abspath(AUS)), exist_ok=True)
json.dump(out, open(AUS, "w"), ensure_ascii=False, indent=1)
print(f"Topologie-Register {REG}: {out['weichen']} Weichen, Orte {dict(out['orte'])}, Stellen offen {out['offen']} "
      f"({collections.Counter(s['regel'] for s in stellen if s['status'] == 'offen')})")

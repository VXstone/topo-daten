"""Eine Werkstatt-Region (Neuchâtel, Olten) um ein Streckenstück aus der Schweiz-Datei erweitern (RG1, Daniel 24.12.2026).

  python3 spurplan/code/region_erweitern.py <werkstatt-ordner> <erweiterung.json> --daten schweiz_bahn.json.gz

Das Stück wird wie eine Linien-Region vorbereitet (region_vorbereiten.py, straenge.py --topologie) und danach in die Dateien
der Region eingetragen: Topologie (<name>_topologie.json), OSM-Daten des Regionalplans, je neuem Bahnhof <b>.json und
<b>_fern.json, Bahnhofliste in region_<x>.json, Orte. Angaben in <erweiterung.json>: alles, was region_vorbereiten.py kennt
(bbox, linien, aeste, radius_je …), dazu
  region            {"konfig": "region_ne.json", "name": "ne_region", "osm": "ne_region.json"}
  naht              Bahnhof, der schon in der Region liegt; an ihm wird angeschlossen (sein Abgang «naht_ref» entfällt).
                    Mehrere Nähte und andere Namen im Stück: {Bahnhof der Region: Betriebspunkt des Stücks} (Meterspur Biel – Ins)
  naht_ref          Liniennummer des bisherigen Abgangs an der Naht (nur nötig, wenn es ihn gibt; mehrere als Liste); bei mehreren Nähten
                    {Bahnhof der Region: Liniennummer}
  spur              "schmal": das Stück ist eine Meterspurstrecke (REGELN 2.12, 4.10); ohne Angabe Normalspur
  knoten            [{"haupt": …, "mitglieder": […]}] – Betriebspunkte in einem gemeinsamen Plan
  optionen_je       {Bahnhof: ["--hauptgleise"]}
  repo_bahnhoefe    Bahnhöfe, deren Plan aus dem Workflow «plaene» kommt (kein eigener Ausschnitt)
  meterspur         {Bahnhof: Ziel} oder {Bahnhof: {"links": Ziel, "rechts": Ziel}} – Meterspur im Bahnhofplan (REGELN 2.12)
  orte, linien_orte Zielorte der neuen Abgänge; linien_orte_neu: Linien, deren bisherige Zielorte ersetzt werden
Mehrfach aufrufen ist erlaubt: ein früher eingetragenes Stück wird zuerst entfernt (Knoten mit "erweiterung": <name>).
"""
import gzip, json, math, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WS, EF = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
DATEN = os.path.abspath(sys.argv[sys.argv.index("--daten") + 1])
K = json.load(open(EF)); STUECK = os.path.splitext(os.path.basename(EF))[0]
TMP = os.path.join("/tmp/region_erweitern", STUECK); shutil.rmtree(TMP, ignore_errors=True); os.makedirs(TMP)
lies = lambda p: json.load(open(p))
def schreib(d, p, **kw): json.dump(d, open(p, "w"), ensure_ascii=False, **kw)

# ---- Vorbereitung wie bei einer Linien-Region, nur eine Spurweite (Meterspur neben der Normalspur kommt über «meterspur» im
# Bahnhofplan, REGELN 2.12; eine Meterspurstrecke ist ein eigenes Stück mit «spur»: "schmal")
D = json.load(gzip.open(DATEN)); D = D["elements"] if "elements" in D else D
METER = [e for e in D if e["type"] == "way" and e.get("tags", {}).get("railway") == "narrow_gauge"]
_ANDERE = ("rail",) if K.get("spur") == "schmal" else ("narrow_gauge",)
D = [e for e in D if e["type"] != "way" or e.get("tags", {}).get("railway") not in _ANDERE + ("funicular", "tram", "light_rail")]
schreib({"elements": D}, os.path.join(TMP, "_daten.json"))
schreib(K.get("knoten", []), os.path.join(TMP, "knoten.json"))
schreib(K.get("orte", {}), os.path.join(TMP, "orte.json")); schreib(K.get("linien_orte", {}), os.path.join(TMP, "region_lines.json"))
KV = os.path.join(TMP, "_konfig.json"); schreib(dict(K, knotenplaene=False), KV)
def sh(*a):
    r = subprocess.run([sys.executable, os.path.join(HERE, a[0]), *a[1:]], cwd=TMP, capture_output=True, text=True)
    print(r.stdout[-6000:], r.stderr[-1500:])
    if r.returncode: sys.exit(f"{a[0]} abgebrochen")
sh("region_vorbereiten.py", "_daten.json", KV, TMP, "knoten.json")
sh("straenge.py", "region.json", "betriebspunkte.json", KV, "stueck", "--topologie")
BP = lies(os.path.join(TMP, "betriebspunkte.json")); TN = lies(os.path.join(TMP, "stueck_topologie.json"))

R = K["region"]; NAME = R["name"]
TF, OF, KF, LF = (os.path.join(WS, f) for f in (f"{NAME}_topologie.json", R["osm"], R["konfig"], f"{NAME}_lage.json"))
T, O, KR, L = lies(TF), lies(OF), lies(KF), lies(LF)

# ---- Koordinaten: Bezugspunkt = Mitte der OSM-Daten der Region (wie netz_lage.py)
def bezug(el):
    la = [g["lat"] for e in el if e["type"] == "way" for g in e["geometry"]]; lo = [g["lon"] for e in el if e["type"] == "way" for g in e["geometry"]]
    m = ((min(la) + max(la)) / 2, (min(lo) + max(lo)) / 2); return m + (111320 * math.cos(math.radians(m[0])),)
def ll(p, b, ov=(0, 0)): return (b[0] + (p[1] + ov[1]) / 110540, b[1] + (p[0] + ov[0]) / b[2])
def xy(q, b): return ((q[1] - b[1]) * b[2], (q[0] - b[0]) * 110540)
B0, OV = bezug(O["elements"]), L.get("osm_versatz", [0, 0])
BN = bezug(lies(os.path.join(TMP, "region.json"))["elements"])

# ---- frühere Fassung desselben Stücks entfernen, Abgang an der Naht entfernen
def ohne(ids):
    T["nodes"] = [n for n in T["nodes"] if n["id"] not in ids]
    T["edges"] = [e for e in T["edges"] if e["a"] not in ids and e["b"] not in ids]
ohne({n["id"] for n in T["nodes"] if n.get("erweiterung") == STUECK})
NAHT = K["naht"] if isinstance(K["naht"], dict) else {K["naht"]: K["naht"]}      # Name in der Region -> Name im Stück
naht = {k: next(n for n in T["nodes"] if n["name"] == k)["id"] for k in NAHT}
NREF = K.get("naht_ref") or {}
for k, r_ in (NREF.items() if isinstance(NREF, dict) else [(k, NREF) for k in NAHT]):
    ohne({n["id"] for n in T["nodes"] if n["kind"] == "exit" and n.get("ref") in (r_ if isinstance(r_, list) else [r_])
          and any({n["id"], naht[k]} == {e["a"], e["b"]} for e in T["edges"])})
_alt = {w for e in O["elements"] if e.get("erweiterung") == STUECK for w in [(e["type"], e["id"])]}
O["elements"] = [e for e in O["elements"] if (e["type"], e["id"]) not in _alt]

# ---- OSM-Daten: neue Elemente anhängen, dann alles auf den neuen Bezugspunkt umrechnen
_da = {(e["type"], e["id"]) for e in O["elements"]}
# ein Gleis, das der Rand des bisherigen Perimeters abschnitt (künstlicher Randknoten < 0), geht im neuen Stück weiter: ganze Fassung nehmen
_ganz = {e["id"]: e for e in lies(os.path.join(TMP, "region.json"))["elements"] if e["type"] == "way" and min(e["nodes"]) > 0}
O["elements"] = [dict(_ganz[e["id"]], **({"erweiterung": e["erweiterung"]} if "erweiterung" in e else {}))
                 if e["type"] == "way" and min(e["nodes"]) < 0 and e["id"] in _ganz else e for e in O["elements"]]
O["elements"] += [dict(e, erweiterung=STUECK) for e in lies(os.path.join(TMP, "region.json"))["elements"] if (e["type"], e["id"]) not in _da]
_anw = {e["id"]: e["tags"]["anschluss"] for e in lies(os.path.join(TMP, "region.json"))["elements"] if e["type"] == "node" and e.get("tags", {}).get("anschluss")}
for e in O["elements"]:          # Kennzeichen von region_vorbereiten.py auch an Knoten, die schon in der Region lagen (REGELN 4.7)
    if e["type"] == "node" and e["id"] in _anw: e["tags"]["anschluss"] = _anw[e["id"]]
B1 = bezug(O["elements"])
def um(p, b, ov=(0, 0)): x, y = xy(ll(p, b, ov), B1); return [round(x, 1), round(y, 1)]
for n in T["nodes"]: n["x"], n["y"] = um((n["x"], n["y"]), B0, OV)
for e in T["edges"]:
    if e.get("geom"): e["geom"] = [um(p, B0, OV) for p in e["geom"]]
L["osm_versatz"] = [0, 0]

# ---- Topologie des Stücks anhängen
NJ = {next(n for n in TN["nodes"] if n["name"] == v)["id"]: naht[k] for k, v in NAHT.items()}
innen = [n for n in TN["nodes"] if n["kind"] != "exit" and n["id"] not in NJ]
# Abgänge, die nur an der Naht hängen, liegen jenseits (dort zeichnet die Region selbst weiter)
weg = {n["id"] for n in TN["nodes"] if n["kind"] == "exit" and all(NJ.keys() & {e["a"], e["b"]} for e in TN["edges"] if n["id"] in (e["a"], e["b"]))}
nr = max(n["id"] for n in T["nodes"]) + 1; neu = dict(NJ)
for n in TN["nodes"]:
    if n["id"] in weg or n["id"] in NJ: continue
    neu[n["id"]] = nr; x, y = um((n["x"], n["y"]), BN)
    T["nodes"].append(dict(n, id=nr, x=x, y=y, erweiterung=STUECK)); nr += 1
# OSM-Ways je Strecke: netz_lage ordnet damit den Abgang eines Bahnhofs der richtigen Strecke zu (gleiche Reihenfolge wie "strecken")
SB = lies(os.path.join(TMP, "stueck_straenge.json"))
if len(SB["strecken"]) != len(TN["edges"]): sys.exit("Strecken und Topologie passen nicht zusammen")
for e, st in zip(TN["edges"], SB["strecken"].values()):
    e["ways"] = sorted({w for i in st["straenge"] for w in SB["straenge"][i]["ways"]})
if K.get("spur") == "schmal":      # Farbe der Strecke (REGELN 1.22) und Platz für die Halte (lage_auto)
    for e in TN["edges"]: e["schmal"] = True
    L.setdefault("linienfarbe", {}).update({r_: "#9a5b1e" for r_ in K["linien"]})
for e in TN["edges"]:
    if e["a"] in weg or e["b"] in weg: continue
    T["edges"].append(dict(e, a=neu[e["a"]], b=neu[e["b"]], geom=[um(p, BN) for p in e["geom"]]))
xs = [p for e in T["edges"] for p in e.get("geom") or []]
T["bbox"] = [min(p[0] for p in xs), min(p[1] for p in xs), max(p[0] for p in xs), max(p[1] for p in xs)]

# ---- Bahnhöfe
REPO = set(K.get("repo_bahnhoefe", [])); KR["bahnhoefe"] = {b: o for b, o in KR["bahnhoefe"].items() if b not in KR.get("erweiterung", {}).get(STUECK, [])}
liste = []
for n in innen:
    b = next(k for k, v in BP.items() if v["name"] == n["name"])
    if n["kind"] != "station" or b in REPO: continue
    liste.append(b); KR["bahnhoefe"][b] = K.get("optionen_je", {}).get(n["name"], [])
    for f in (f"{b}.json", f"{b}_fern.json"): shutil.copy(os.path.join(TMP, f), WS)
    # Gleisenden, die auch in den Schweiz-Daten welche sind (region_vorbereiten): Stumpen, kein Datenrand (Payerne Gl. 55, 27.12.2026)
    if BP[b].get("gleisenden"): schreib(dict(lies(os.path.join(WS, f"{b}_fern.json")), _gleisenden=BP[b]["gleisenden"]), os.path.join(WS, f"{b}_fern.json"))
    ov = os.path.join(EF[:-5], f"{b}_override.json")
    if os.path.exists(ov): shutil.copy(ov, WS)
    # Meterspur neben oder unter dem Bahnhof (REGELN 2.12, Daniel 25.12.2026): «meterspur» {Name: Ziel oder {"links", "rechts"}} –
    # die Gleise kommen aus den Bahndaten, gezeichnet wird nach der Topologie (spurplan_schema _ms_netz)
    if n["name"] in K.get("meterspur", {}):
        la_, lo_ = BP[b]["lat"], BP[b]["lon"]; kx_ = 111320 * math.cos(math.radians(la_))
        ms_ = [e for e in METER if any(math.hypot((p_["lat"] - la_) * 110540, (p_["lon"] - lo_) * kx_) < 700 for p_ in e.get("geometry", []) if p_)]
        # Enden, an denen die Strecke ausserhalb des Ausschnitts weiterläuft: Abgang mit Ziel statt Prellbock (Yverdon, 27.12.2026)
        ids_ = {e["id"] for e in ms_}; kn_ = {n_ for e in METER if e["id"] not in ids_ for n_ in e.get("nodes", [])}
        wt_ = sorted({e["nodes"][k_] for e in ms_ if e.get("nodes") for k_ in (0, -1)} & kn_)
        schreib({"elements": ms_, "ziel": K["meterspur"][n["name"]], **({"weiter": wt_} if wt_ else {})}, os.path.join(WS, f"{b}_meter.json"))
KR.setdefault("erweiterung", {})[STUECK] = liste
# Umkreis über 900 m (radius_je, REGELN 3.2): alle Weichen darin gehören in den Bahnhofplan (Rupperswil: Spurwechsel hinter der Überwerfung, dort
# laufen 640 und 641 als Doppelspur weiter); region_olten_lauf.py gibt den Wert als SPUR_WEICHEN_M weiter
for b in liste:
    if BP[b]["radius"] > 900: KR.setdefault("weichen_m", {})[b] = round(BP[b]["radius"])
# jeder neue Bahnhof zeigt im Regionalplan seinen eigenen Plan, auch nahe beim Nachbarn (REGELN 4.11; sonst wird er zum Halt)
L["eigenes_feld"] = L.get("eigenes_feld", []) + [n["name"] for n in innen if n["kind"] == "station" and n["name"] not in L.get("eigenes_feld", [])]
if REPO: KR["repo_bahnhoefe"] = sorted(set(KR.get("repo_bahnhoefe", [])) | REPO)
# Orte und Zielorte je Linie: vorhandene Linien der Region behalten ihre Zielorte (Beschriftung bestehender Pläne), ausser «linien_orte_neu»
for f, d in (("orte.json", K.get("orte", {})), ("region_lines.json", K.get("linien_orte", {}))):
    p = os.path.join(WS, f); alt = lies(p) if os.path.exists(p) else {}
    for k, v in d.items():
        if k not in alt or k in K.get("linien_orte_neu", []): alt[k] = v
    schreib(alt, p, indent=1)
schreib(T, TF); schreib(O, OF); schreib(KR, KF, indent=1); schreib(L, LF, indent=1)
print(f"{STUECK}: {len(liste)} Bahnhöfe, {sum(1 for n in innen if n['kind'] == 'halt')} Halte, Naht {', '.join(NAHT)}; Abgänge:",
      [(n["name"], n.get("town")) for n in TN["nodes"] if n["kind"] == "exit" and n["id"] not in weg])

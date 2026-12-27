"""Suche für die Regionallage (Stufe C, 5.11.2026, D. Eckenstein: «möglichst weit automatisiert ruhige Pläne»).

Statt für jeden Haken eine neue Lageregel zu bauen, probiert der Code Varianten aus und behält die ruhigste. Massstab ist
der Unruhe-Wert (qualitaet.unruhe) der Regionalprüfungen, die von der Lage abhängen: Topologie im Regionalplan (T1–T8,
netz_lage --pruefen), Lage gegen die Karte (L2/L3, Grundsatz 2), Zeichenregeln (regel_pruefung G2–G8) und Ruhe im
Regionalplan (ruhe.py --region).
Die Bahnhofspläne selbst ändern sich nicht.

Stellschrauben (seit L1, 27.11.2026: je Achsabschnitt, REGELN 4.15; vorher je Knotenbahnhof):
  Drehung ±30°, ±60°, ±90° des Abschnitts (über seinen ersten Knotenbahnhof in Lage «drehung», wird dabei fest);
  je Abschnitt die beste Variante (nicht die erste bessere)

  python3 lage_suche.py <NAME> [--max-sek 900] [--json lage_suche.json]     (im Arbeitsordner der Region)
Ergebnis: <NAME>_lage.json mit «drehung» der besten Variante (nur wenn besser als die Ausgangslage), Protokoll als JSON.
Konfig: Lage auto.suche false = aus; auto.suche_schritte (Standard [30, -30, 60, -60]).
"""
import json, os, sys, shutil, subprocess, time, tempfile, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import grundpruefung
import qualitaet as Q

NAME = sys.argv[1]
MAXS = float(sys.argv[sys.argv.index("--max-sek") + 1]) if "--max-sek" in sys.argv else 900.0
OUTJ = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else "lage_suche.json"
LF = f"{NAME}_lage.json"
L0 = json.load(open(LF))
AUTO = L0.get("auto") or {}
if AUTO.get("suche") is False:
    print("Lagesuche aus (auto.suche false)"); sys.exit(0)
SCHRITTE = AUTO.get("suche_schritte", [30, -30, 60, -60, 90, -90])
MINGEWINN = AUTO.get("suche_min", 6)      # Drehung nur bei spürbarem Gewinn (Vereina: Klosters für 2 Punkte gedreht)
MINGEWINN_START = 20                      # von der veröffentlichten Lage weg nur für einen deutlichen Gewinn (24.12.2026, MOB: Montreux
                                          # kippte für 16 Punkte von 45° auf 15°, die Linie 120 bekam dort einen Haken, den das Mass nicht zählt)

# eigener Arbeitsordner: netz_lage schreibt Lage und Prüfdateien in den aktuellen Ordner
TMP = tempfile.mkdtemp(prefix="lage_suche_")
for f in os.listdir("."):
    if os.path.isfile(f) and not f.endswith((".png", ".gz")): shutil.copy(f, TMP)


def bewerten(drehung):
    """Unruhe des Regionalplans mit fester Drehung {Bahnhof: Grad} (übrige Pläne automatisch)."""
    L = json.loads(json.dumps(L0))
    L["drehung"] = {**L0.get("drehung", {}), **drehung}
    json.dump(L, open(os.path.join(TMP, LF), "w"), ensure_ascii=False, indent=1)
    r = subprocess.run(["python3", os.path.join(HERE, "netz_lage.py"), NAME, "Suche", "suche.svg", "--pruefen"],
                       cwd=TMP, capture_output=True, text=True, timeout=600)
    if r.returncode != 0 or not os.path.exists(os.path.join(TMP, "suche.svg")): return None, {}
    k = collections.Counter()
    tr = os.path.join(TMP, "topologie_region.json")
    if os.path.exists(tr):
        for t in json.load(open(tr)): k[f"topo_{t['regel']}"] += 1
    # Kreuzung ohne Grund durch die Drehung = Topologiefehler (Sagliains 27.12.2026: −75° war ruhiger, ein Nebengleis lief um die Ecke
    # über zwei andere). Schnitte in den Bahnhofplänen selbst sind in jeder Drehung gleich und zählen darum im Vergleich nicht.
    # Erst ab 30°: flachere Schnitte sind Weichenausrundungen (Klosters, Chur 18°), je nach Drehung einmal gemeldet und einmal nicht.
    k["topo_GS"] = sum(w >= 30 for _, w in grundpruefung.schnitte(open(os.path.join(TMP, "suche.svg"), encoding="utf-8").read()))
    lp = os.path.join(TMP, "lage_pruefung.json")                       # Grundsatz 2: Lage gegen die Karte
    if os.path.exists(lp):
        for t in json.load(open(lp)): k[f"lage_{t['regel']}"] += 1
    subprocess.run(["python3", os.path.join(HERE, "regel_pruefung.py"), "suche.svg", "--json", "suche_regeln.json"],
                   cwd=TMP, capture_output=True, text=True, timeout=600)
    rg = os.path.join(TMP, "suche_regeln.json")
    if os.path.exists(rg):
        for x in json.load(open(rg)): k[f"regel_{x.get('regel', '?')}"] += 1
    subprocess.run(["python3", os.path.join(HERE, "ruhe.py"), ".", "--region", "suche.svg", "--json", "suche_ruhe.json"],
                   cwd=TMP, capture_output=True, text=True, timeout=600)
    ru = os.path.join(TMP, "suche_ruhe.json")
    if os.path.exists(ru):
        for x in json.load(open(ru)):
            if x.get("plan") == "Regionalplan": k["ruhe_treppen" if x["art"] == "Treppe" else "ruhe_ecken"] += 1
    u, teile = Q.unruhe(dict(k))
    return u, dict(k)


t0 = time.time()
# Ausgangslage: Drehungen, die netz_lage automatisch gewählt hat (Knotenbahnhöfe sind auf 30° gerundet)
u0, k0 = bewerten({})
L_aus = json.load(open(os.path.join(TMP, LF)))
auto_ = L_aus.get("drehung_auto", {})
# Achsen-Gerüst (REGELN 4.15, L1 27.11.2026): eine Stellschraube je Achsabschnitt – gedreht wird der erste Knotenbahnhof,
# der seine Drehung aus dem Abschnitt hat; netz_lage dreht damit den ganzen Abschnitt (alle Bahnhöfe und Ketten darauf).
# Abschnitte mit einem von Hand gedrehten Bahnhof bleiben fest.
knoten = []
for a_ in L_aus.get("achsen_auto", []):
    if a_.get("fest"): continue
    k_ = [n for n in a_.get("eigen", []) if n not in L0.get("drehung", {})]
    if a_.get("achswechsel"): knoten += [n for n in k_ if n not in knoten]      # Achswechsel: je Knoten eine Schraube
    elif k_ and k_[0] not in knoten: knoten.append(k_[0])
best = {n: int(round(auto_.get(n, 0))) for n in knoten}
best_u, best_k = u0, k0
proto = [dict(schritt="Ausgang", drehung=dict(best), unruhe=u0, kennzahlen=k0)]
print(f"Lagesuche {NAME}: Ausgang Unruhe {u0} {k0}; Knotenbahnhöfe {knoten}")
if u0 is None:
    print("Ausgangslage nicht bewertbar"); sys.exit(0)
# Start von der veröffentlichten Lage (Daniel 22.12.2026 «ja umstellen», REGELN 4.15): die Suche geht von der zuletzt veröffentlichten
# Drehung aus, wenn sie ruhiger ist als die Ausgangslage, und verlässt sie nur für einen spürbaren Gewinn (MINGEWINN, kein Feinschliff).
# Vorher begann sie immer von vorne und blieb nach kleinen Planänderungen an einer schlechteren Lage hängen (MOB 129 statt 94).
START = json.loads(sys.argv[sys.argv.index("--start") + 1]) if "--start" in sys.argv else {}
START = {n: int(w) for n, w in START.items() if n in knoten}
vom_start = False
if START:
    v = {**best, **START}; u, k = bewerten(v)
    proto.append(dict(schritt="Start veröffentlicht", drehung=START, unruhe=u, kennzahlen=k))
    print(f"  Start von der veröffentlichten Lage {START}: Unruhe {u}")
    if v == best and u is not None and u > best_u: v, u, k = dict(best), best_u, best_k      # gleiche Drehung wie die Ausgangslage: gilt auch als veröffentlicht (Killwangen 25.12.2026)
    if u is not None and u <= best_u: best, best_u, best_k, vom_start = v, u, k, True
besser = True; runde = 0; fein = vom_start
# Feinschliff (T0 Parallel 21.12.): nach der Suche mit Mindestgewinn eine Runde, die jeden Gewinn und bei Gleichstand die
# Drehung näher an der Ausgangslage nimmt (Vereina: Klosters 60° → 0° bei gleicher Unruhe, sobald Sagliains liegt)
while (besser or not fein) and time.time() - t0 < MAXS and runde < 6:
    if not besser: fein = True
    besser = False; runde += 1
    for n in knoten:
        if time.time() - t0 > MAXS: break
        kand = None
        for d in SCHRITTE:
            v = dict(best); v[n] = ((best[n] + d + 180) % 360) - 180
            u, k = bewerten(v)
            proto.append(dict(schritt=f"{n} {d:+d}", drehung={n: v[n]}, unruhe=u, kennzahlen=k))
            # Gleichstand: die Drehung näher an der Ausgangslage (Geografie), dann näher bei 0° (waagrecht) – sonst entschied
            # die Reihenfolge der Suche (T0 Parallel 21.12., Vereina: Klosters 0° und 60° gleich ruhig, die Region kippte)
            _ab = lambda w_: (abs(((w_ - auto_.get(n, 0) + 180) % 360) - 180), abs(((w_ + 180) % 360) - 180))
            if u is None: continue
            if fein and not vom_start:      # Feinschliff: jeder Gewinn, Gleichstand nach _ab
                ok_ = u < best_u or (u == best_u and _ab(v[n]) < _ab(best[n]))
            else:
                ok_ = u <= best_u - (MINGEWINN_START if vom_start else MINGEWINN)
            if ok_ and (kand is None or u < kand[1] or (u == kand[1] and _ab(v[n]) < _ab(kand[0][n]))): kand = (v, u, k)
        if kand:
            print(f"  {n}: {best[n]} -> {kand[0][n]}  Unruhe {best_u} -> {kand[1]}")
            best, best_u, best_k = kand; besser = True
print(f"Lagesuche {NAME}: Unruhe {u0} -> {best_u} in {time.time() - t0:.0f} s, {len(proto)} Varianten")
erg = dict(ausgang=dict(unruhe=u0, kennzahlen=k0), ergebnis=dict(unruhe=best_u, kennzahlen=best_k),
           drehung={n: w for n, w in best.items() if w != int(round(auto_.get(n, 0)))}, varianten=proto)
json.dump(erg, open(OUTJ, "w"), ensure_ascii=False, indent=1)
if best_u < u0 or vom_start:
    L = json.load(open(LF)); L["drehung"] = {**L.get("drehung", {}), **erg["drehung"]}
    L.setdefault("suche", {})["drehung"] = erg["drehung"]
    json.dump(L, open(LF, "w"), ensure_ascii=False, indent=1)
    print("Lage übernommen:", erg["drehung"])
shutil.rmtree(TMP, ignore_errors=True)

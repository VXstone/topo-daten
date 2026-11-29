"""Suche für die Regionallage (Stufe C, 5.11.2026, D. Eckenstein: «möglichst weit automatisiert ruhige Pläne»).

Statt für jeden Haken eine neue Lageregel zu bauen, probiert der Code Varianten aus und behält die ruhigste. Massstab ist
der Unruhe-Wert (qualitaet.unruhe) der Regionalprüfungen, die von der Lage abhängen: Grundprüfung G0 (GS/GW/GG/GT/GP, seit L1b 29.11.2026), Topologie im Regionalplan (T1–T8,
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

# eigener Arbeitsordner: netz_lage schreibt Lage und Prüfdateien in den aktuellen Ordner
TMP = tempfile.mkdtemp(prefix="lage_suche_")
for f in os.listdir("."):
    if os.path.isfile(f) and not f.endswith((".png", ".gz")): shutil.copy(f, TMP)


def bewerten(drehung, region_drehung=None):
    """Unruhe des Regionalplans mit fester Drehung {Bahnhof: Grad} (übrige Pläne automatisch); region_drehung True/False
    setzt Lage auto.achs_drehung (REGELN 4.16) für diese Bewertung."""
    L = json.loads(json.dumps(L0))
    if region_drehung is not None: L.setdefault("auto", {})["achs_drehung"] = bool(region_drehung)
    L["drehung"] = {**L0.get("drehung", {}), **drehung}
    json.dump(L, open(os.path.join(TMP, LF), "w"), ensure_ascii=False, indent=1)
    r = subprocess.run(["python3", os.path.join(HERE, "netz_lage.py"), NAME, "Suche", "suche.svg", "--pruefen"],
                       cwd=TMP, capture_output=True, text=True, timeout=600)
    if r.returncode != 0 or not os.path.exists(os.path.join(TMP, "suche.svg")): return None, {}
    k = collections.Counter()
    tr = os.path.join(TMP, "topologie_region.json")
    if os.path.exists(tr):
        for t in json.load(open(tr)): k[f"topo_{t['regel']}"] += 1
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
    # G0 (L1b 29.11.2026): dieselbe Grundprüfung wie die Sperre im Workflow seite, nur gezeichnete Geometrie (ohne Netzmodell)
    if AUTO.get("suche_g0", True):
        subprocess.run(["python3", os.path.join(HERE, "grundpruefung.py"), "suche.svg", "--json", "suche_g0.json"],
                       cwd=TMP, capture_output=True, text=True, timeout=600)
        g0 = os.path.join(TMP, "suche_g0.json")
        if os.path.exists(g0):
            for x in json.load(open(g0)).get("befunde", []): k[f"g0_{x['regel']}"] += 1
    u, teile = Q.unruhe(dict(k))
    return u, dict(k)


t0 = time.time()
# Regionsdrehung (REGELN 4.16, L1b 29.11.2026, Entscheid Daniel «messen statt raten»): die ganze Region wird nur gedreht,
# wenn der Plan damit ruhiger rechnet als ohne (Unruhe inkl. G0). Erste Stellschraube, vor den Abschnitten; Ergebnis in
# Lage auto.achs_drehung. Fest, wenn die Lagedatei auto.achs_drehung schon setzt.
REG_D = None
if "achs_drehung" not in AUTO and AUTO.get("suche_region", False):      # Standard aus bis das Mass geeicht ist (REGELN 4.16)
    u_mit, k_mit = bewerten({}, True); u_ohne, k_ohne = bewerten({}, False)
    REG_D = bool(u_mit is not None and (u_ohne is None or u_mit <= u_ohne - MINGEWINN))
    print(f"Regionsdrehung: mit {u_mit}, ohne {u_ohne} -> {'drehen' if REG_D else 'nicht drehen'}")
    L0.setdefault("auto", {})["achs_drehung"] = REG_D; AUTO = L0["auto"]
    REG_PROTO = dict(mit=dict(unruhe=u_mit, kennzahlen=k_mit), ohne=dict(unruhe=u_ohne, kennzahlen=k_ohne), gewaehlt=REG_D)
if "--nur-region" in sys.argv:          # Werkstatt-Regionen (Olten, NE): nur diese Stellschraube (volle Suche fehlt dort)
    if REG_D is not None:
        L = json.load(open(LF)); L.setdefault("auto", {})["achs_drehung"] = REG_D
        L.setdefault("suche", {})["region_drehung"] = REG_PROTO
        json.dump(L, open(LF, "w"), ensure_ascii=False, indent=1)
        json.dump(dict(region_drehung=REG_PROTO), open(OUTJ, "w"), ensure_ascii=False, indent=1)
    shutil.rmtree(TMP, ignore_errors=True); sys.exit(0)
# Ausgangslage: Drehungen, die netz_lage automatisch gewählt hat (Knotenbahnhöfe sind auf 30° gerundet)
u0, k0 = bewerten({})
L_aus = json.load(open(os.path.join(TMP, LF)))
auto_ = L_aus.get("drehung_auto", {})
# Achsen-Gerüst (REGELN 4.15, L1 27.11.2026): eine Stellschraube je Achsabschnitt – gedreht wird der erste Knotenbahnhof,
# der seine Drehung aus dem Abschnitt hat; netz_lage dreht damit den ganzen Abschnitt (alle Bahnhöfe und Ketten darauf).
# Abschnitte mit einem von Hand gedrehten Bahnhof bleiben fest. Ohne Achsen (auto.achsen false): alter Weg je Bahnhof.
if L_aus.get("achsen_auto"):
    knoten = []
    for a_ in L_aus["achsen_auto"]:
        if a_.get("fest"): continue
        k_ = [n for n in a_.get("eigen", []) if n not in L0.get("drehung", {})]
        if a_.get("achswechsel"): knoten += [n for n in k_ if n not in knoten]      # Achswechsel: je Knoten eine Schraube
        elif k_ and k_[0] not in knoten: knoten.append(k_[0])
else:
    knoten = sorted(n for n, w in auto_.items() if abs(w / 30 - round(w / 30)) < 1e-6)
    knoten = [n for n in knoten if n not in L0.get("drehung", {})]          # von Hand fest: nicht anfassen
best = {n: int(round(auto_.get(n, 0))) for n in knoten}
best_u, best_k = u0, k0
proto = [dict(schritt="Ausgang", drehung=dict(best), unruhe=u0, kennzahlen=k0)]
print(f"Lagesuche {NAME}: Ausgang Unruhe {u0} {k0}; Knotenbahnhöfe {knoten}")
if u0 is None:
    print("Ausgangslage nicht bewertbar"); sys.exit(0)
besser = True; runde = 0
while besser and time.time() - t0 < MAXS and runde < 4:
    besser = False; runde += 1
    for n in knoten:
        if time.time() - t0 > MAXS: break
        kand = None
        for d in SCHRITTE:
            v = dict(best); v[n] = ((best[n] + d + 180) % 360) - 180
            u, k = bewerten(v)
            proto.append(dict(schritt=f"{n} {d:+d}", drehung={n: v[n]}, unruhe=u, kennzahlen=k))
            if u is not None and u <= best_u - MINGEWINN and (kand is None or u < kand[1]): kand = (v, u, k)
        if kand:
            print(f"  {n}: {best[n]} -> {kand[0][n]}  Unruhe {best_u} -> {kand[1]}")
            best, best_u, best_k = kand; besser = True
print(f"Lagesuche {NAME}: Unruhe {u0} -> {best_u} in {time.time() - t0:.0f} s, {len(proto)} Varianten")
erg = dict(ausgang=dict(unruhe=u0, kennzahlen=k0), ergebnis=dict(unruhe=best_u, kennzahlen=best_k),
           drehung={n: w for n, w in best.items() if w != int(round(auto_.get(n, 0)))}, varianten=proto)
json.dump(erg, open(OUTJ, "w"), ensure_ascii=False, indent=1)
if REG_D is not None:            # Regionsdrehung gilt auch, wenn die Abschnitte nichts gewinnen
    L = json.load(open(LF)); L.setdefault("auto", {})["achs_drehung"] = REG_D
    L.setdefault("suche", {})["region_drehung"] = REG_PROTO; json.dump(L, open(LF, "w"), ensure_ascii=False, indent=1)
    erg["region_drehung"] = REG_PROTO; json.dump(erg, open(OUTJ, "w"), ensure_ascii=False, indent=1)
if best_u < u0:
    L = json.load(open(LF)); L["drehung"] = {**L.get("drehung", {}), **erg["drehung"]}
    L.setdefault("suche", {})["drehung"] = erg["drehung"]
    json.dump(L, open(LF, "w"), ensure_ascii=False, indent=1)
    print("Lage übernommen:", erg["drehung"])
shutil.rmtree(TMP, ignore_errors=True)

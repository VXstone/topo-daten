"""Gefundene Fehler zählen im Urteil (Schritt AS, Entscheid D. Eckenstein 1.12.2026: «ich will, dass Prüfungen auch das
machen, was du schreibst»; Anlass Rothrist–Born: die Prüfungen fanden den Fehler, die Regression sagte «vermutlich besser»).

  python3 urteil.py --inventur <inventur.json> --plaene <dir> --seit <commit auf ergebnisse> --abnahmen spurplan/abnahmen.json
                    --out <dir> [--ref origin/ergebnisse] [--tests <osm_kreuzungen.json mit _tests>]
  python3 urteil.py --freigabe <commit auf ergebnisse>     # vor dem Veröffentlichen: 0 = veröffentlichbar, 1 = nicht

REGELN Kopf «AS». Drei Teile:
(1) Urteil je Plan aus der Topologie-Inventur, absolut: ein Plan mit offener Zeile heisst nie «besser/gleichwertig», sondern
    «Topologie offen: n». Gezählt werden die an Daniels Auge geeichten Fehlerarten (Eichung T0b 30.11.: Kreuzungen GS/HT7,
    lose Enden GE, Weichen-Orte HT8a–d) und Daniels eigene Pins; GG und HT1–HT6 stehen als «ungeeicht» daneben, bis ID1c sie
    neu eicht (GG 3/20, HT1–6 6/20 – sie würden sonst fast jeden Plan rot machen, ohne dass das Auge es bestätigt).
(2) Neue Zeilen gegen die veröffentlichte Inventur (`--seit`, Commit aus spurplan/veroeffentlicht.json): eine geeichte Zeile,
    die neu dazukommt, in einem Plan, dessen Zeichnung sich geändert hat, ist **falsch** – der Stand wird nicht veröffentlicht
    (Workflow `seite` rot «Sperre AS», `urteil.json` veroeffentlichbar=false), die Code-Änderung wird zurückgenommen oder
    behoben. Neue Zeile bei unveränderter Zeichnung = «neu gemessen» (Prüfung geändert, kein Code-Fehler); Pins = Hinweise.
    Zuordnung alt↔neu: gleiche OSM-Ways/Weichen/Pin, sonst gleicher Plan + Regel ≤ 30 px.
(3) Abgenommene Bahnhöfe: jede offene Zeile wird ihrem Bahnhof zugeordnet – im Bahnhofplan der Plan selbst, im Regionalplan
    der Bahnhof der nächsten Linie der ID-Schicht (`g[data-st]`, ≤ 15 px). So ist ein abgenommener Bahnhof auch dort sichtbar
    «Topologie offen», wo er nur im Regionalplan steckt; eine neue falsche Zeile in einem abgenommenen Bahnhof heisst
    «abgenommen wird falsch». (Ein ID-Vergleich mit der Fassung der Abnahme selbst ist erst für Abnahmen nach dem 30.11. möglich:
    ältere Fassungen tragen keine ID-Schicht.)
(4) Sperren gegen Ausufern (SP, V2a 4.12.2026, Daniel «wie stellen wir sicher, dass das nicht wieder ausufert?»; REGELN Kopf «SP»):
    SP1 Plan geändert, der nicht in der Liste «plaene» des Schritts «in Arbeit» (spurplan/schritte.json) steht;
    SP2 geänderter Plan mit höherer Zahl je Regel in G0 (`--grund`) oder HT (`--ht`) als die veröffentlichte Fassung;
    SP3 mehr gezeichnete Handlinien (data-hand) als spurplan/sperren_basis.json.
    Jede SP-Stelle heisst nicht veröffentlichbar, ausser Daniel hat sie im Schritt unter «freigegeben» (plan, grund, datum) erlaubt.
Ausgabe: urteil.json, urteil.md. Exit 1, wenn falsch (nach dem Schreiben).
"""
import collections, json, math, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

GEEICHT = {"GS", "HT7", "GE", "HT8a", "HT8b", "HT8c", "HT8d", "Pin", "GGk", "GGv"}   # GGk/GGv: Eichung ID1c 6.12. (20/20)
UNGEEICHT = {"GG", "HT1", "HT2", "HT3", "HT4", "HT5", "HT6", "HT9"}   # HT9 neu 1.12., bis Daniel eicht
TOL = 30.0


def git(*a):
    return subprocess.run(["git"] + list(a), capture_output=True).stdout


HT_ID = {"HT1", "HT2", "HT3", "HT5"}   # HT4 (Seite des Abzweigs) bleibt Bericht: REGELN 22.11., Seite kein harter Fehler


def geeicht(z):
    """GEEICHT, dazu HT1–5 aus id_topologie (Eichung 7.12.: abgenommene Bahnhöfe sind die Messlatte, REGELN Kopf «ID»)"""
    return z["regel"] in GEEICHT or (z["regel"] in HT_ID and z.get("quelle") == "id_topologie")


def messlatte(z, A):
    """Daniel 7.12.: Was er abgenommen hat, gilt. Eine HT-Zeile (id_topologie) in einem abgenommenen Bahnhof ist ein
    Messfehler-Kandidat für Claude, keine offene Stelle für Daniel – ausser sie ist neu in einem geänderten Plan (dann «falsch»)."""
    return z["regel"] in HT_ID and z.get("quelle") == "id_topologie" and z.get("bahnhof") in A


def ways_aus(z):
    if z.get("ways"): return frozenset(int(w) for w in z["ways"])
    m = re.search(r"Way ([\d/]+) × ([\d/]+)", z.get("text", ""))
    return frozenset(int(w) for w in (m.group(1) + "/" + m.group(2)).split("/")) if m else None


def identitaet(z):
    """stabile Kennung einer Zeile über Läufe hinweg, None = nur über die Lage zuzuordnen"""
    if z["regel"] == "Pin": return ("pin", z["schluessel"])
    w = ways_aus(z)
    if w: return (z["plan"], z["regel"], "w", w)
    if z.get("weichen"): return (z["plan"], z["regel"], "n", frozenset(int(x) for x in z["weichen"]))
    ids = tuple(sorted(set(re.findall(r"\b\d{6,}\b", z.get("text", "")))))
    if ids: return (z["plan"], z["regel"], "t", ids)
    return None


def zuordnen(neu, alt):
    """-> (neu ohne Gegenstück, alt ohne Gegenstück); beide Listen nur offene Zeilen"""
    pool = collections.defaultdict(list)
    for a in alt: pool[identitaet(a)].append(a)
    rest_n = []
    for z in neu:
        k = identitaet(z)
        if k is not None and pool.get(k): pool[k].pop(); continue
        rest_n.append(z)
    rest_a = [a for k, v in pool.items() for a in v]
    frei = collections.defaultdict(list)
    for a in rest_a: frei[(a["plan"], a["regel"])].append(a)
    ohne = []
    for z in rest_n:
        kand = [a for a in frei[(z["plan"], z["regel"])] if a.get("x") is not None and z.get("x") is not None]
        if kand:
            a = min(kand, key=lambda a: math.hypot(a["x"] - z["x"], a["y"] - z["y"]))
            if math.hypot(a["x"] - z["x"], a["y"] - z["y"]) <= TOL:
                frei[(z["plan"], z["regel"])].remove(a); continue
        ohne.append(z)
    return ohne, [a for v in frei.values() for a in v]


def ohne_ids(svg):
    """Zeichnung ohne die unsichtbare ID-Schicht und ohne Stand-Texte (für «hat sich die Zeichnung geändert?»)"""
    s = re.sub(r'<g class="osm-ids".*?</g>', "", svg, flags=re.S)
    return re.sub(r"<!--.*?-->", "", s, flags=re.S)


def bahnhof_von_plan(plan):
    return plan.split("__", 1)[1] if "__" in plan else plan


def bahnhoefe_zuordnen(zeilen, plaene_dir):
    """setzt z['bahnhof'] je Zeile (Bahnhofplan: der Plan; Regionalplan: data-st der nächsten ID-Linie ≤ 15 px)"""
    import osm_ids
    from shapely.geometry import LineString, Point
    from shapely.strtree import STRtree
    cache = {}
    for z in zeilen:
        p = z["plan"]
        if not p.startswith("region"):
            z["bahnhof"] = bahnhof_von_plan(p); continue
        z["bahnhof"] = None
        if z.get("x") is None: continue
        if p not in cache:
            f = os.path.join(plaene_dir, p + ".svg")
            L = []
            if os.path.exists(f):
                L, _ = osm_ids.lesen(open(f).read())
            G = [(l["st"], LineString(l["pts"])) for l in L if l["st"] and len(l["pts"]) > 1]
            cache[p] = (G, STRtree([g for _, g in G]) if G else None)
        G, T = cache[p]
        if T is None: continue
        P = Point(z["x"], z["y"])
        best = None
        for i in T.query(P.buffer(15.0)):
            d = G[int(i)][1].distance(P)
            if d <= 15.0 and (best is None or d < best[0]): best = (d, G[int(i)][0])
        if best: z["bahnhof"] = best[1]


def klassieren(zeilen, alt, hat_geaendert):
    """-> (falsch, neu gemessen, neu ungeeicht, neue Pins, behoben)"""
    neu_f, neu_g, neu_u, neu_pin = [], [], [], []
    n_ohne, a_ohne = zuordnen(zeilen, alt)
    for z in n_ohne:
        if z["regel"] == "Pin": neu_pin.append(z)
        elif not geeicht(z): neu_u.append(z)
        elif hat_geaendert(z["plan"]): neu_f.append(z)
        else: neu_g.append(z)
    return neu_f, neu_g, neu_u, neu_pin, a_ohne


def selbsttest():
    """Probe ohne Workflow: eine neue Kreuzung in einem geänderten Plan muss «falsch» sein, eine verschobene (≤ 30 px) oder
    dieselbe über IDs nicht; bei unveränderter Zeichnung «neu gemessen»; GG neu = ungeeicht."""
    Z = lambda plan, regel, x, y, text="", **kw: dict(schluessel=f"{plan}:{regel}:{x}:{y}", plan=plan, regel=regel, x=x, y=y, text=text, status="offen", **kw)
    alt = [Z("a", "GS", 100, 100), Z("a", "GE", 10, 10), Z("b", "GS", 0, 0, "Kreuzung ohne OSM-Grund (IDs): Way 1/2 × 3"),
           Z("a", "GG", 50, 50)]
    neu = [Z("a", "GS", 120, 95), Z("a", "GE", 10, 10), Z("b", "GS", 400, 0, "Kreuzung ohne OSM-Grund (IDs): Way 1/2 × 3"),
           Z("a", "GS", 300, 300), Z("c", "GE", 5, 5), Z("a", "GG", 500, 50)]
    f, g, u, p, b = klassieren(neu, alt, lambda pl: pl == "a")
    ok = ([(z["plan"], z["x"]) for z in f] == [("a", 300)] and [(z["plan"], z["x"]) for z in g] == [("c", 5)]
          and [z["regel"] for z in u] == ["GG"] and [z["regel"] for z in b] == ["GG"])
    print("Selbsttest AS:", "bestanden" if ok else "NICHT bestanden", [(z["plan"], z["x"]) for z in f], [(z["plan"], z["x"]) for z in g])
    sys.exit(0 if ok else 1)


WERKZEUG = {"fragen", "osm_verdacht", "pruefstand", "topologie_inventur", "wirkung", "schalter_inventur", "blaupause", "blaupause2"}
SP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sperren_sp(PL, SEIT, hat_geaendert, grund=None, ht=None, schritte=None, basis=None):
    """-> Liste der SP-Stellen [dict(sperre, plan, text)] und Liste der freigegebenen"""
    import fnmatch, glob
    schritte = schritte or os.path.join(SP, "schritte.json"); basis = basis or os.path.join(SP, "sperren_basis.json")
    S = json.load(open(schritte, encoding="utf-8")) if os.path.exists(schritte) else {"schritte": []}
    aktiv = [x for x in S["schritte"] if x.get("status") == "in Arbeit"]
    erlaubt = (aktiv[0].get("plaene") or []) if aktiv else []
    frei = {f["plan"] for x in aktiv for f in x.get("freigegeben", []) if f.get("datum") or f.get("daniel")}
    nr = aktiv[0]["nr"] if aktiv else "–"
    stellen = []
    plaene = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(PL, "*.svg")))
    for p in plaene:
        if p in WERKZEUG: continue
        g = hat_geaendert(p) if SEIT else False
        if g and not any(fnmatch.fnmatch(p, m) for m in erlaubt):
            stellen.append(dict(sperre="SP1", plan=p, text=f"Plan geändert, nicht in der Liste von Schritt {nr} ({', '.join(erlaubt) or 'keine'})"))
        if g:
            for d, art in ((grund, "G0"), (ht, "HT")):
                f = os.path.join(d, p + ".json") if d else None
                if not f or not os.path.exists(f): continue
                n_ = json.load(open(f)).get("zaehl") or {}
                raw = git("show", f"{SEIT}:ergebnisse/seite/{'grundpruefung' if art == 'G0' else 'hauptgleis'}/{p}.json")
                a_ = json.loads(raw).get("zaehl") or {} if raw else {}
                schl = [f"{k} {a_.get(k, 0)}→{v}" for k, v in n_.items() if v > a_.get(k, 0)]
                if schl: stellen.append(dict(sperre="SP2", plan=p, text=f"{art} schlechter als veröffentlicht: " + ", ".join(schl)))
    B = json.load(open(basis, encoding="utf-8")).get("handlinien_gezeichnet", {}) if os.path.exists(basis) else {}
    for p in plaene:
        n = open(os.path.join(PL, p + ".svg"), encoding="utf-8", errors="replace").read().count("data-hand")
        if n > B.get(p, 0): stellen.append(dict(sperre="SP3", plan=p, text=f"Handlinien gezeichnet {B.get(p, 0)}→{n}"))
    return [x for x in stellen if x["plan"] not in frei], [x for x in stellen if x["plan"] in frei]


def selbsttest_sp():
    """SP: geänderter Plan ausserhalb der Liste sperrt, innerhalb nicht; mehr data-hand sperrt; G0-Zunahme sperrt"""
    import tempfile
    d = tempfile.mkdtemp(); pl = os.path.join(d, "plaene"); os.makedirs(pl); g0 = os.path.join(d, "g0"); os.makedirs(g0)
    for p, t in (("a", "<svg/>"), ("b", "<svg/>"), ("c", '<svg><g data-hand="1"/></svg>')): open(os.path.join(pl, p + ".svg"), "w").write(t)
    json.dump({"zaehl": {"GS": 2}}, open(os.path.join(g0, "b.json"), "w"))
    json.dump({"schritte": [{"nr": "X", "status": "in Arbeit", "plaene": ["b"]}]}, open(os.path.join(d, "s.json"), "w"))
    json.dump({"handlinien_gezeichnet": {}}, open(os.path.join(d, "b.json"), "w"))
    global git
    _g = git; git = lambda *a: json.dumps({"zaehl": {"GS": 1}}).encode() if "grundpruefung" in a[-1] else b""
    st, _ = sperren_sp(pl, "x", lambda p: p in ("a", "b"), grund=g0, schritte=os.path.join(d, "s.json"), basis=os.path.join(d, "b.json"))
    git = _g
    ok = sorted((x["sperre"], x["plan"]) for x in st) == [("SP1", "a"), ("SP2", "b"), ("SP3", "c")]
    print("Selbsttest SP:", "bestanden" if ok else "NICHT bestanden", [(x["sperre"], x["plan"]) for x in st])
    return ok


def kurz(z):
    return dict(schluessel=z["schluessel"], plan=z["plan"], regel=z["regel"], art=z.get("art"), text=z.get("text", "")[:200],
                x=z.get("x"), y=z.get("y"), bahnhof=z.get("bahnhof"))


def main():
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    if "--selbsttest" in sys.argv:
        if not selbsttest_sp(): sys.exit(1)
        selbsttest()
    if "--freigabe" in sys.argv:
        c = arg("--freigabe")
        raw = git("show", f"{c}:ergebnisse/seite/urteil/urteil.json")
        if not raw:
            print(f"AS: {c} hat kein urteil.json – nicht veröffentlichen, Workflow seite abwarten"); sys.exit(1)
        U = json.loads(raw)
        if U.get("veroeffentlichbar"):
            print(f"AS: veröffentlichbar ({U['zusammenfassung']})"); sys.exit(0)
        print(f"AS: NICHT veröffentlichen – {U['zusammenfassung']}")
        for z in U["neu_falsch"]: print("  falsch:", z["plan"], z["regel"], z.get("bahnhof") or "", z["text"][:120])
        for x in U.get("sperre_sp", []): print("  Sperre", x["sperre"], x["plan"], x["text"][:120])
        for t in U.get("tests_nicht_bestanden", []): print("  Test nicht bestanden:", t["id"], t["plan"], "; ".join(f["text"][:80] for f in t["fehler"][:3]))
        sys.exit(1)
    INV, PL, SEIT, ABN, OUT = arg("--inventur"), arg("--plaene"), arg("--seit"), arg("--abnahmen"), arg("--out")
    os.makedirs(OUT, exist_ok=True)
    J = json.load(open(INV))
    zeilen = [z for z in J["zeilen"] if z["status"] == "offen"]
    bahnhoefe_zuordnen(zeilen, PL)
    A = {}
    if ABN and os.path.exists(ABN): A = {k: v for k, v in json.load(open(ABN)).items() if not k.startswith("_")}
    alt = None
    if SEIT:
        raw = git("show", f"{SEIT}:ergebnisse/seite/topologie_inventur/inventur.json")
        if raw: alt = [z for z in json.loads(raw)["zeilen"] if z["status"] == "offen"]
    geaendert = {}
    def hat_geaendert(p):
        if p not in geaendert:
            f = os.path.join(PL, p + ".svg")
            a_svg = git("show", f"{SEIT}:ergebnisse/seite/plaene/{p}.svg").decode("utf-8", "replace")
            n_svg = open(f).read() if os.path.exists(f) else ""
            geaendert[p] = ohne_ids(a_svg) != ohne_ids(n_svg)
        return geaendert[p]
    neu_f, neu_g, neu_u, neu_pin, behoben = klassieren(zeilen, alt, hat_geaendert) if alt is not None else ([], [], [], [], [])
    je_plan = collections.defaultdict(lambda: dict(offen=0, ungeeicht=0, falsch=0))
    mess = [z for z in zeilen if messlatte(z, A)]
    zeilen_offen = [z for z in zeilen if not messlatte(z, A)]
    for z in zeilen_offen:
        je_plan[z["plan"]]["offen" if geeicht(z) else "ungeeicht"] += 1
    for z in neu_f: je_plan[z["plan"]]["falsch"] += 1
    je_bf = collections.defaultdict(lambda: collections.Counter())
    for z in zeilen_offen:
        if z.get("bahnhof") and geeicht(z): je_bf[z["bahnhof"]][z["plan"]] += 1
    abgenommen = {}
    for b, am in sorted(A.items()):
        c = je_bf.get(b)
        f_ = [kurz(z) for z in neu_f if z.get("bahnhof") == b]
        if c or f_:
            abgenommen[b] = dict(am=am, offen=sum(c.values()) if c else 0, je_plan=dict(c or {}), falsch=f_)
    # R5b (2.12.2026): verankerte Testfälle (osm_kreuzungen.py --tests, spurplan/tests_plaene.json) – ein gescheiterter Test
    # heisst nicht veröffentlichbar, wie eine falsche Zeile
    tests_f = []
    if arg("--tests") and os.path.exists(arg("--tests")):
        tests_f = [t for t in json.load(open(arg("--tests"))).get("_tests", []) if not t.get("ok")]
    sp, sp_frei = sperren_sp(PL, SEIT, hat_geaendert, grund=arg("--grund"), ht=arg("--ht")) if SEIT else ([], [])
    ok = not neu_f and not tests_f and not sp
    zus = (f"Topologie offen {sum(v['offen'] for v in je_plan.values())} (geeicht) + {sum(v['ungeeicht'] for v in je_plan.values())} ungeeicht; "
           + (f"neu gegen veröffentlicht: {len(neu_f)} falsch, {len(neu_g)} neu gemessen, {len(neu_u)} ungeeicht, {len(neu_pin)} Pins; "
              f"behoben {len(behoben)}" if alt is not None else "kein Vergleich (keine veröffentlichte Inventur)"))
    if mess: zus += f"; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): {len(mess)}"
    if tests_f: zus += f"; Tests NICHT bestanden: {', '.join(t['id'] for t in tests_f)}"
    if sp: zus += f"; Sperre SP: {len(sp)} ({', '.join(sorted({x['sperre'] + ' ' + x['plan'] for x in sp}))})"
    if sp_frei: zus += f"; SP von Daniel freigegeben: {len(sp_frei)}"
    U = dict(veroeffentlichbar=ok, zusammenfassung=zus, seit=SEIT, geeicht=sorted(GEEICHT), ungeeicht=sorted(UNGEEICHT),
             je_plan=je_plan, abgenommen=abgenommen, plan_geaendert=geaendert, messlatte=[kurz(z) for z in mess],
             neu_falsch=[kurz(z) for z in neu_f], neu_gemessen=[kurz(z) for z in neu_g], neu_ungeeicht=[kurz(z) for z in neu_u],
             neu_pins=[kurz(z) for z in neu_pin], behoben=[kurz(z) for z in behoben],
             sperre_sp=sp, sp_freigegeben=sp_frei,
             tests_nicht_bestanden=[dict(id=t["id"], plan=t["plan"], fehler=t.get("fehler", [])[:10]) for t in tests_f])
    json.dump(U, open(os.path.join(OUT, "urteil.json"), "w"), ensure_ascii=False, indent=1)
    md = [f"# Urteil AS – {'veröffentlichbar' if ok else 'NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)'}", "", zus, ""]
    if sp:
        md += ["## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen", "", "| Sperre | Plan | Text |", "|---|---|---|"]
        md += [f"| {x['sperre']} | {x['plan']} | {x['text']} |" for x in sp] + [""]
    if neu_f:
        md += ["## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)", "", "| Plan | Bahnhof | Regel | Lage | Text |", "|---|---|---|---|---|"]
        md += [f"| {z['plan']} | {z.get('bahnhof') or ''} | {z['regel']} | {z.get('x')}, {z.get('y')} | {z['text'][:120]} |" for z in neu_f]
    for t, L in (("Neu gemessen (Zeichnung unverändert)", neu_g), ("Neu, ungeeicht (zum Ansehen)", neu_u), ("Behoben gegen veröffentlicht", behoben)):
        if L: md += ["", f"## {t}: {len(L)}", ""] + [f"- {z['plan']} {z['regel']} ({z.get('x')}, {z.get('y')}) {z.get('text', '')[:110]}" for z in L[:60]]
    if mess:
        md += ["", f"## Messfehler-Kandidaten: HT in abgenommenen Bahnhöfen ({len(mess)}) – Prüfung anpassen, nicht Daniel fragen (7.12.)", ""]
        md += [f"- {z['plan']} {z.get('bahnhof')} {z['regel']} ({z.get('x')}, {z.get('y')}) {z.get('text', '')[:110]}" for z in mess]
    md += ["", "## Abgenommene Bahnhöfe mit offener Topologie", "", "| Bahnhof | Abnahme | offen | in Plänen | falsch neu |", "|---|---|---|---|---|"]
    md += [f"| {b} | {v['am'][:10]} | {v['offen']} | {', '.join(f'{p} {n}' for p, n in v['je_plan'].items())} | {len(v['falsch'])} |" for b, v in abgenommen.items()]
    md += ["", "## Pläne", "", "| Plan | offen (geeicht) | ungeeicht | falsch neu |", "|---|---|---|---|"]
    md += [f"| {p} | {v['offen']} | {v['ungeeicht']} | {v['falsch']} |" for p, v in sorted(je_plan.items(), key=lambda x: -x[1]['offen'])]
    open(os.path.join(OUT, "urteil.md"), "w").write("\n".join(md) + "\n")
    print("Urteil AS:", "veröffentlichbar" if ok else "NICHT veröffentlichbar", "–", zus)
    for x in sp: print("SPERRE", x["sperre"], x["plan"], x["text"][:120])
    for z in neu_f: print("FALSCH", z["plan"], z["regel"], z.get("bahnhof") or "", z.get("x"), z.get("y"), z.get("text", "")[:100])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

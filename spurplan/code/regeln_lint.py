"""Regel-Lint (13.11.2026, D. Eckenstein: «wie verhindern wir, dass wieder Ergänzungs-md-Sachen entstehen?»).

  python3 spurplan/code/regeln_lint.py [--md bericht.md]

Prüft, dass spurplan/REGELN.md die einzige, hierarchische Regelquelle bleibt:
  FEHLER (Exit 1, Workflow rot)
    R1  Abschnitt ausserhalb der festen Gliederung (## 0.–7., Anhang; ### 1.A–1.D) – z. B. «## Entscheide 20.11.» unten angehängt
    R2  Datum in einer Überschrift (Chronologie gehört ins Feld «seit»/«alt», nicht in die Gliederung)
    R3  Regelnummer doppelt oder nicht in der Form Ebene.Nr / 7.Nr
    R4  neue Markdown-Datei unter spurplan/ mit Regelinhalt (Name enthält REGEL/ENTSCHEID/RULE), ausser den Archiven
    S1–S6 Sperren gegen Ausufern (V2a, Daniel 4.12.2026, CLAUDE.md Punkt 7, REGELN Kopf «SP»; Basis spurplan/sperren_basis.json):
    S1  neuer Schalter im Code ohne Regel in REGELN.md (Altlast = Liste der Basis, darf nur kürzer werden)
    S2  Schalter in einem Plan anders als sein Standard (an/aus), weder in der Basis noch mit Ausnahmezeile in REGELN 6
        «Schalter je Ort» (Plan | Schalter | Wert | Grund | Daniel, Datum)
    S3  mehr Handlinien (`zeichnen.linien`) je Override als in der Basis, oder ein neuer Override mit Handlinien
    S4  mehr Override-Schlüssel je Plan als in der Basis, oder ein neuer Override
    S5  mehr Ausnahmen (hauptgleis_ausnahmen, topologie_ausnahmen, osm_ausnahmen) als in der Basis
    S6  Fahrplan: offener Schritt in UEBERGABE Abschnitt 5 ohne Eintrag in spurplan/schritte.json, mehr als 1 «in Arbeit»
        oder mehr als 7 nicht erledigte, Eintrag ohne Pflichtfeld
  HINWEIS (Workflow bleibt grün, steht im Bericht)
    H1  cfg-Schalter im Code (region_lauf setdefault, spurplan_schema CFG.get(…, True/False)), der in REGELN.md nicht vorkommt
    H2  Zeile in UEBERGABE.md / IDEEN_REVIEW.md, die einen Entscheid Daniels festhält, ohne Verweis «REGELN x.y»
"""
import os, re, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__)); SP = os.path.dirname(HERE)
ERLAUBT_H2 = [r"Wie dieses Regelwerk funktioniert", r"0\. ", r"1\. ", r"2\. ", r"3\. ", r"4\. ", r"5\. ", r"6\. ", r"7\. ", r"Anhang"]
ERLAUBT_H3 = [r"1\.[A-Z] "]
DATUM = re.compile(r"\b\d{1,2}\.\d{1,2}\.(\d{2,4})?\b")


def lint():
    F, H = [], []
    txt = open(os.path.join(SP, "REGELN.md"), encoding="utf-8").read().splitlines()
    nummern = {}
    for i, z in enumerate(txt, 1):
        m = re.match(r"^(#{2,3}) (.*)$", z)
        if m:
            erl = ERLAUBT_H2 if m[1] == "##" else ERLAUBT_H3
            if not any(re.match(e, m[2]) for e in erl): F.append(f"R1 REGELN.md:{i} Abschnitt ausserhalb der Gliederung: «{m[2]}»")
            if DATUM.search(m[2]): F.append(f"R2 REGELN.md:{i} Datum in Überschrift: «{m[2]}»")
        m = re.match(r"^\| *([^|]+?) *\|", z)
        if m and re.match(r"^\d", m[1]):
            nr = m[1]
            if not re.fullmatch(r"[0-7]\.\d{1,2}", nr): F.append(f"R3 REGELN.md:{i} Nummer «{nr}» nicht in der Form Ebene.Nr")
            elif nr in nummern: F.append(f"R3 REGELN.md:{i} Nummer {nr} doppelt (schon Zeile {nummern[nr]})")
            else: nummern[nr] = i
    for f in glob.glob(os.path.join(SP, "**", "*.md"), recursive=True):
        b = os.path.basename(f).upper()
        if f.endswith("REGELN.md") or "ARCHIV" in b or "/werkstatt/" in f: continue
        if any(w in b for w in ("REGEL", "ENTSCHEID", "RULE")): F.append(f"R4 {os.path.relpath(f, SP)}: Regeln gehören in REGELN.md")
    regeln = "\n".join(txt)
    keys = set()
    for f in ("region_lauf.py", "spurplan_schema.py", "netz_lage.py"):
        s = open(os.path.join(HERE, f), encoding="utf-8").read()
        keys |= set(re.findall(r'\["cfg"\](?:\["rules"\])?\.setdefault\("([a-z0-9_]+)"', s))
        keys |= set(re.findall(r'CFG\.get\("([a-z0-9_]+)", (?:True|False)\)', s))
        keys |= set(re.findall(r'L0\.get\("([a-z0-9_]+)", (?:True|False)\)', s))
    keys.discard("rules")
    for k in sorted(keys):
        if k not in regeln: H.append(f"H1 Schalter `{k}` ohne Regel in REGELN.md")
    for f in ("UEBERGABE.md", "IDEEN_REVIEW.md"):
        p = os.path.join(SP, f)
        if not os.path.exists(p): continue
        for i, z in enumerate(open(p, encoding="utf-8"), 1):
            if re.search(r"(Entscheid|Regel) (D\. Eckenstein|Daniel)|Daniel \d{1,2}\.\d{1,2}\.:", z) and "REGELN" not in z:
                H.append(f"H2 {f}:{i} Entscheid ohne Verweis «REGELN x.y»")
    # R5 (W0, 28.11.2026): Spalte «heute aktiv in» muss für die Karte «Wirkung» lesbar sein (code/wirkung.py)
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location("wirkung", os.path.join(HERE, "wirkung.py")); _w = _iu.module_from_spec(_sp); _sp.loader.exec_module(_w)
    for r in _w.regeln(regeln):
        if r["unverstanden"] or r["wirkung"] is None:
            F.append(f"R5 REGELN.md {r['nr']}: Spalte «heute aktiv in» nicht lesbar ({r['unverstanden']}) – Kürzel siehe Kopf «Felder je Regel»")
    sperren(F, H)
    return F, H, len(nummern)


def sperren(F, H):
    """S1–S6 (V2a, 4.12.2026)"""
    import json, importlib.util as _iu
    _sp = _iu.spec_from_file_location("schalter_inventur", os.path.join(HERE, "schalter_inventur.py"))
    si = _iu.module_from_spec(_sp); _sp.loader.exec_module(si)
    B = json.load(open(os.path.join(SP, "sperren_basis.json"), encoding="utf-8"))
    r = si.inventur()
    for k in r["schalter_ohne_regel"]:
        if k not in B["schalter_ohne_regel"]: F.append(f"S1 neuer Schalter `{k}` ohne Regel in REGELN.md – Regel nennen oder Daniel fragen")
    for k in B["schalter_ohne_regel"]:
        if k not in r["schalter_ohne_regel"]: H.append(f"H3 Schalter `{k}` hat jetzt eine Regel – aus sperren_basis.json streichen")
    jetzt = set()
    for x in r["nur_hier"]:
        k = f'{x["plan"]}|{x["schalter"]}'; jetzt.add(k)
        if k not in B["nur_hier"] and not x["ausnahme"]:
            F.append(f"S2 {x['plan']}: Schalter `{x['schalter']}` = {x['wert']} (Standard {x['standard']}) nur hier – Ausnahmezeile mit Daniels Datum in REGELN 6 «Schalter je Ort» oder Standard")
    for k in B["nur_hier"]:
        if k not in jetzt: H.append(f"H3 nur-hier `{k}` ist weg – aus sperren_basis.json streichen")
    for feld, nr, was in (("handlinien_quelle", "S3", "Handlinien"), ("override_schluessel", "S4", "Override-Schlüssel")):
        for pl, n in r[feld].items():
            b = B[feld].get(pl)
            if b is None: F.append(f"{nr} {pl}: {n} {was}, Plan nicht in der Basis (neuer Override) – Daniel fragen")
            elif n > b: F.append(f"{nr} {pl}: {was} {b} → {n} (dürfen nur weniger werden) – Daniel fragen")
            elif n < b: H.append(f"H3 {pl}: {was} {b} → {n} – Basis senken")
        for pl in B[feld]:
            if pl not in r[feld]: H.append(f"H3 {pl}: keine {was} mehr – aus der Basis streichen")
    for k, n in r["ausnahmen"].items():
        b = B["ausnahmen"].get(k)
        if b is None: continue
        if n > b: F.append(f"S5 Ausnahmen {k}: {b} → {n} (dürfen nur weniger werden) – nur mit Daniels Datum in sperren_basis «erhoeht»")
        elif n < b: H.append(f"H3 Ausnahmen {k}: {b} → {n} – Basis senken")
    schritte_pruefen(F)


def schritte_pruefen(F):
    import json
    p = os.path.join(SP, "schritte.json")
    if not os.path.exists(p): F.append("S6 spurplan/schritte.json fehlt"); return
    S = json.load(open(p, encoding="utf-8"))["schritte"]
    nr = {s["nr"] for s in S}
    offen = [s for s in S if s.get("status") != "erledigt"]
    if sum(1 for s in S if s.get("status") == "in Arbeit") > 1: F.append("S6 schritte.json: mehr als 1 Schritt «in Arbeit»")
    if len(offen) > 7: F.append(f"S6 schritte.json: {len(offen)} nicht erledigte Schritte (höchstens 7) – Daniel streicht/ordnet")
    for s in S:
        for f in ("nr", "titel", "status", "ziel", "fertig_wenn", "plaene", "daniel"):
            if f not in s: F.append(f"S6 schritte.json {s.get('nr', '?')}: Feld «{f}» fehlt")
        if not re.search(r"\d{1,2}\.\d{1,2}\.", str(s.get("daniel", ""))): F.append(f"S6 schritte.json {s.get('nr')}: «daniel» ohne Datum (neue Schritte legt nur Daniel an)")
    L = open(os.path.join(SP, "UEBERGABE.md"), encoding="utf-8").read().split("\n")
    a = next((i for i, l in enumerate(L) if l.startswith("## 5.")), None); b = next((i for i, l in enumerate(L) if l.startswith("## 6.")), len(L))
    for i in range(a or 0, b):
        m = re.match(r"^- \[ \] \*\*([^ *]+)", L[i])
        if m and m.group(1) not in nr: F.append(f"S6 UEBERGABE.md:{i + 1} offener Schritt «{m.group(1)}» ohne Eintrag in schritte.json")


if __name__ == "__main__":
    F, H, n = lint()
    L = [f"# Regel-Lint", "", f"{n} Regeln in REGELN.md · {len(F)} Fehler · {len(H)} Hinweise", ""] + [f"- {x}" for x in F + H]
    print("\n".join(L))
    if "--md" in sys.argv: open(sys.argv[sys.argv.index("--md") + 1], "w").write("\n".join(L) + "\n")
    sys.exit(1 if F else 0)

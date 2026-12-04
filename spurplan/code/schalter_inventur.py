"""Schalter-Inventur und Zähler gegen Ausufern (Schritt V2a, 4.12.2026; CLAUDE.md Punkt 7, REGELN Kopf «SP»).

  python3 spurplan/code/schalter_inventur.py [--json aus.json] [--md aus.md] [--plaene <ordner mit gebauten *.svg>]

Liest nur das Repo (kein Lauf nötig) und liefert:
  schalter_ohne_regel  cfg-/rules-Schalter im Code, deren Name in REGELN.md nicht vorkommt
  nur_hier             Schalter, der in einem Plan anders steht als sein Standard im Code (an/aus), samt Linien-Regionen-Weg
                       (region_lauf.py setzt für MOB/Vereina/SZU eigene Standards – Altlast «linien_region»)
  parameter            Zahlen-/Text-Parameter je Plan (Inventur, keine Sperre ausser über override_schluessel)
  handlinien_quelle    Einträge `zeichnen.linien` je Override (von Hand gezogene Gleise)
  override_schluessel  Schlüssel je aktivem Override (ohne «_…»-Notizen), cfg-Einträge und rules einzeln gezählt
  ausnahmen            Einträge in hauptgleis_ausnahmen / topologie_ausnahmen / osm_ausnahmen / REGELN 6 «Schalter je Ort»
  handlinien_gezeichnet (nur mit --plaene) data-hand je gebautem Plan
regeln_lint.py vergleicht das mit `spurplan/sperren_basis.json` (Zahlen dürfen nur sinken).
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); SP = os.path.dirname(HERE)

# Aktive Overrides (Quelle der Pläne). Kopien/Versuche gehören nicht dazu (aufgeräumt 4.12.).
AKTIV = ["werkstatt/olten/*_override.json", "werkstatt/olten/olten_ost/*_override.json", "werkstatt/olten/reg/*_override.json",
         "werkstatt/ne/*_override.json", "werkstatt/ne/regional_kerzers/*_override.json", "bahnhoefe/*/*override*.json",
         "regionen/*/*_override.json"]
CODE = ["spurplan_schema.py", "netz_lage.py", "lage_auto.py", "region_lauf.py", "vorlage.py", "spurplan_warp.py"]
# Parameter, die eine Vorlage für alle Pläne einer Werkstatt gleich setzt (kein Ortsentscheid)
GLEICH_UEBERALL = {"towns", "margin_x", "lt_dist_w", "titel"}


def plan_von(rel):
    """Plan-Kennung mit Herkunft: neuchatel@repo, kerzers@ne, kerzers@olten/reg, zurich_selnau@szu."""
    teile = rel.split("/"); b = os.path.basename(rel).replace("_override.json", "").replace("override.json", "").rstrip("_")
    if teile[0] == "bahnhoefe": return f"{teile[1]}@repo"
    if teile[0] == "regionen": return f"{b}@{teile[1]}"
    return f"{b}@{'/'.join(teile[1:-1])}"


def overrides():
    fs = []
    for m in AKTIV: fs += glob.glob(os.path.join(SP, m))
    return sorted(set(fs))


def standards():
    """Standardwert je Schalter aus dem Code: CFG.get("k", lit) / RU.get("k", lit) / L0.get("k", lit)."""
    st = {}
    for f in CODE:
        p = os.path.join(HERE, f)
        if not os.path.exists(p): continue
        s = open(p, encoding="utf-8").read()
        for art, k, v in re.findall(r'\b(CFG|RU|L0|cfg)\.get\("([a-z0-9_]+)", (True|False)\)', s):
            st.setdefault(k, v == "True")
        # ohne festen Standard (fehlt / None / Umgebungsvariable) = aus
        for art, k in re.findall(r'\b(CFG|RU|L0)\.get\("([a-z0-9_]+)"(?:\)|, os\.environ|, None\))', s):
            st.setdefault(k, False)
    return st


def linien_region_standards():
    """region_lauf.py: setdefault für Linien-Regionen (MOB, Vereina, SZU) – eigener Standard nur dort."""
    s = open(os.path.join(HERE, "region_lauf.py"), encoding="utf-8").read(); d = {}
    for k, v in re.findall(r'setdefault\("([a-z0-9_]+)", (True|False)\)', s): d[k] = v == "True"
    return d


def schalter_ohne_regel(regeln):
    keys = set()
    for f in ("region_lauf.py", "spurplan_schema.py", "netz_lage.py"):
        s = open(os.path.join(HERE, f), encoding="utf-8").read()
        keys |= set(re.findall(r'\["cfg"\](?:\["rules"\])?\.setdefault\("([a-z0-9_]+)"', s))
        keys |= set(re.findall(r'CFG\.get\("([a-z0-9_]+)", (?:True|False)\)', s))
        keys |= set(re.findall(r'L0\.get\("([a-z0-9_]+)", (?:True|False)\)', s))
    keys.discard("rules")
    return sorted(k for k in keys if k not in regeln)


def ausnahmezeilen(regeln):
    """REGELN 6, Tabelle «Schalter je Ort»: | Plan | Schalter | Wert | Grund | Daniel, Datum |"""
    z, drin = set(), False
    for l in regeln.splitlines():
        if l.startswith("**Schalter je Ort**"): drin = True; continue
        if drin and l.startswith("## "): break
        if drin and l.startswith("|") and not l.startswith("|--") and not l.startswith("| Plan"):
            c = [x.strip() for x in l.strip("|").split("|")]
            if len(c) >= 5 and re.search(r"\d{1,2}\.\d{1,2}\.", c[4]): z.add((c[0], c[1]))
    return z


def inventur(plaene=None):
    regeln = open(os.path.join(SP, "REGELN.md"), encoding="utf-8").read()
    st, lr = standards(), linien_region_standards()
    erlaubt = ausnahmezeilen(regeln)
    nur_hier, parameter, hand, schl = [], [], {}, {}
    for f in overrides():
        rel = os.path.relpath(f, SP); pl = plan_von(rel)
        try: d = json.load(open(f, encoding="utf-8"))
        except Exception: continue
        cfg = d.get("cfg") or {}; ru = cfg.get("rules") or {}
        n = sum(1 for k in d if not k.startswith("_") and k != "cfg") + sum(1 for k in cfg if k != "rules" and not k.startswith("_")
                                                                         and k not in GLEICH_UEBERALL) + len(ru)
        schl[pl] = n
        li = (d.get("zeichnen") or {}).get("linien") or []
        if li: hand[pl] = len(li)
        for k, v in list(cfg.items()) + [(k, v) for k, v in ru.items()]:
            if k == "rules" or k.startswith("_") or k in GLEICH_UEBERALL: continue
            if isinstance(v, bool) and k in st:
                if v != st[k]:
                    nur_hier.append(dict(plan=pl, schalter=k, wert=v, standard=st[k], datei=rel,
                                     art="Standard an, hier aus" if st[k] else "Standard aus, hier an",
                                     ausnahme=(pl, k) in erlaubt))
            elif isinstance(v, bool):
                nur_hier.append(dict(plan=pl, schalter=k, wert=v, standard=None, datei=rel, art="Standard unbekannt",
                                     ausnahme=(pl, k) in erlaubt))
            else:
                parameter.append(dict(plan=pl, schalter=k, wert=v if not isinstance(v, (dict, list)) else json.dumps(v)[:60], datei=rel))
    for f in sorted(glob.glob(os.path.join(SP, "regionen", "*", "region.json"))):     # Optionen je Region/Bahnhof
        rg = os.path.basename(os.path.dirname(f)); d = json.load(open(f, encoding="utf-8"))
        for wo in ("override_standard", "optionen_je"):
            def lauf(x, pfad):
                if not isinstance(x, dict): return
                for k, v in x.items():
                    if isinstance(v, bool) and k in st and v != st[k]:
                        pl = f"region_{rg}" + (f" ({pfad})" if pfad else "")
                        nur_hier.append(dict(plan=pl, schalter=k, wert=v, standard=st[k], datei=os.path.relpath(f, SP),
                                             art="Standard an, hier aus" if st[k] else "Standard aus, hier an",
                                             ausnahme=(pl, k) in erlaubt or (f"region_{rg}", k) in erlaubt))
                    elif isinstance(v, dict) and k not in ("towns",): lauf(v, (pfad + "/" if pfad else "") + k if k not in ("cfg", "rules") else pfad)
            lauf(d.get(wo), "")
    for k, v in sorted(lr.items()):
        if st.get(k) is not None and st[k] == v: continue
        nur_hier.append(dict(plan="linien_region (MOB, Vereina, SZU)", schalter=k, wert=v, standard=st.get(k),
                             datei="code/region_lauf.py", art="nur Linien-Regionen " + ("an" if v else "aus"),
                             ausnahme=("linien_region", k) in erlaubt))
    aus = {}
    h = json.load(open(os.path.join(SP, "hauptgleis_ausnahmen.json")))
    aus["hauptgleis"] = sum(len(v) for k, v in h.items() if not k.startswith("_"))
    aus["topologie"] = len(json.load(open(os.path.join(SP, "topologie_ausnahmen.json"))).get("ausnahmen", []))
    aus["osm"] = sum(1 for k in json.load(open(os.path.join(SP, "netz", "osm_ausnahmen.json"))) if not k.startswith("_"))
    aus["schalter_je_ort"] = len(erlaubt)
    r = dict(schalter_ohne_regel=schalter_ohne_regel(regeln), nur_hier=nur_hier, parameter=parameter,
             handlinien_quelle=hand, override_schluessel=schl, ausnahmen=aus)
    if plaene:
        r["handlinien_gezeichnet"] = {os.path.basename(p)[:-4]: open(p, encoding="utf-8").read().count("data-hand")
                                      for p in sorted(glob.glob(os.path.join(plaene, "*.svg")))}
        r["handlinien_gezeichnet"] = {k: v for k, v in r["handlinien_gezeichnet"].items() if v}
    return r


def md(r):
    L = ["# Schalter-Inventur (V2a)", "",
         f"Schalter ohne Regel: {len(r['schalter_ohne_regel'])} · nur-hier-Schalter: {len(r['nur_hier'])} "
         f"(mit Ausnahmezeile {sum(1 for x in r['nur_hier'] if x['ausnahme'])}) · Parameter je Ort: {len(r['parameter'])} · "
         f"Handlinien (Quelle): {sum(r['handlinien_quelle'].values())} · Override-Schlüssel: {sum(r['override_schluessel'].values())}", ""]
    L += ["## Schalter ohne Regel", ""] + [f"- `{k}`" for k in r["schalter_ohne_regel"]]
    L += ["", "## Schalter nur hier an/aus", "", "| Plan | Schalter | hier | Standard | Art | Ausnahmezeile |", "|--|--|--|--|--|--|"]
    for x in sorted(r["nur_hier"], key=lambda x: (x["schalter"], x["plan"])):
        L.append(f"| {x['plan']} | `{x['schalter']}` | {x['wert']} | {x['standard']} | {x['art']} | {'ja' if x['ausnahme'] else '–'} |")
    L += ["", "## Handlinien und Override-Schlüssel je Plan", "", "| Plan | Handlinien | Schlüssel |", "|--|--|--|"]
    for p in sorted(r["override_schluessel"], key=lambda p: -r["override_schluessel"][p]):
        L.append(f"| {p} | {r['handlinien_quelle'].get(p, 0)} | {r['override_schluessel'][p]} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    pl = sys.argv[sys.argv.index("--plaene") + 1] if "--plaene" in sys.argv else None
    r = inventur(pl)
    if "--json" in sys.argv: json.dump(r, open(sys.argv[sys.argv.index("--json") + 1], "w"), ensure_ascii=False, indent=1)
    if "--md" in sys.argv: open(sys.argv[sys.argv.index("--md") + 1], "w").write(md(r))
    print(md(r).split("\n")[2])

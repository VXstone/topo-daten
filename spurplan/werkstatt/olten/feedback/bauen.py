"""
Baut die Feedback-Seite (index.html) aus dem aktuellen Stand:
  Regionalplan (Netzplan mit data-st-Kennungen) + alle Spurpläne des Prüfstands mit Befund-Ebene.
  python3 feedback/bauen.py "Netzplan_09" "../20261012_Region Olten Netzplan_09.svg"
Die Einträge (Klicks) liegen in der Datenbank des Artefakts, nicht in der Seite.
"""
import os, sys, json, re, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); OL = os.path.dirname(HERE)
sys.path.insert(0, OL)
import importlib.util
spec = importlib.util.spec_from_file_location("ps", os.path.join(OL, "pruefstand.py")); ps = importlib.util.module_from_spec(spec)
sys.argv_saved = sys.argv; spec.loader.exec_module(ps)

region_label = sys.argv[1] if len(sys.argv) > 1 else "Netzplan"
region_svg = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "region.svg")
erg = json.load(open(os.path.join(OL, "pruefstand_ergebnis.json")))["ergebnis"]
basis = json.load(open(ps.BASIS)) if os.path.exists(ps.BASIS) else {}
stand = f"{datetime.date.today():%d.%m.%Y}"

def strip(svg):
    svg = re.sub(r"<\?xml[^>]*>", "", svg)
    # nur das äussere <svg>-Tag (16.11.2026: vorher traf die Ersetzung ein eingebettetes <svg>, wenn das äussere kein
    # width/height hatte – Karte «Fragen an Dani» war unlesbar)
    m = re.search(r"<svg\b[^>]*>", svg)
    if not m: return svg
    tag = re.sub(r'\s(width|height)="[^"]*"', "", m.group(0))
    return svg[:m.start()] + tag + svg[m.end():]

_ARB = json.load(open(os.path.join(HERE, "arbeit.json"))) if os.path.exists(os.path.join(HERE, "arbeit.json")) else {}
plans = []
reg = open(region_svg).read()
if "data-st=" not in reg: print("Warnung: Regionalplan ohne data-st-Kennungen")
plans.append(dict(key="region", name="Region Olten", gruppe="Region", label=region_label, svg=strip(reg), counts=None, status=None))
# weitere Regionalpläne (feedback/regionalplaene.json: [{key, name, label, svg}], z. B. Region Neuchâtel 15.10.)
_rp = os.path.join(HERE, "regionalplaene.json")
def _auto_label(_r):
    """Kartenlabel aus dem Bericht des letzten Laufs (3.11.2026, D. Eckenstein: «am Ende eines zufriedenstellenden Laufs
    die Feedback-Karte aktualisieren»): Stand, Topologie- und Verkettungsbefunde; «notiz» aus regionalplaene.json dahinter."""
    _bf = os.path.join(HERE, f"{_r['key']}_bericht.json")
    if not os.path.exists(_bf) or not _r.get("label_auto", True): return _r["label"]
    b = json.load(open(_bf)); import datetime as _dt
    try: t_ = _dt.datetime.strptime(b["erzeugt"], "%Y-%m-%d %H:%M UTC").replace(tzinfo=_dt.timezone.utc).astimezone(_dt.timezone(_dt.timedelta(hours=1))).strftime("%-d.%-m. %H:%M")
    except Exception: t_ = b.get("erzeugt", "?")
    tr = sum((b.get("topologie_region") or {}).values()); vk = sum((b.get("verkettung") or {}).values())
    teile = [f"Stand {t_}", "Topologie ok" if tr == 0 else f"Topologie {tr} Befunde", "Verkettung ok" if vk == 0 else f"Verkettung {vk} Befunde"]
    if b.get("ruhe") is not None:
        r_ = b["ruhe"]; teile.append("Ruhe ok" if not (r_["treppen"] or r_["ecken"]) else f"Ruhe: {r_['treppen']} Treppen, {r_['ecken']} Ecken")
    if b.get("unruhe") is not None:            # Unruhe-Wert (5.11.2026): kleiner ist besser, Δ gegen die Basis der Region
        v_ = b.get("vergleich") or {}; ub_ = v_.get("unruhe_basis")
        teile.append(f"Unruhe {b['unruhe']}" + (f" ({b['unruhe'] - ub_:+d} zur Basis)" if isinstance(ub_, int) and ub_ != b["unruhe"] else (" (= Basis)" if ub_ is not None else "")))
    if _r.get("notiz"): teile.append(_r["notiz"])
    return " · ".join(teile)
for _r in (json.load(open(_rp)) if os.path.exists(_rp) else []):
    plans.append(dict(key=_r["key"], name=_r["name"], gruppe="Region", label=_auto_label(_r), svg=strip(open(_r["svg"]).read()), counts=None, status=None))
# Werkzeugkasten: Blaupausen-Bahnhof (alle Zeichenelemente, für Designentscheide und Hinweise)
import subprocess as _sp; _sp.run(["python3", os.path.join(HERE, "blaupause.py")], check=True)
plans.append(dict(key="blaupause", name="Blaupausen-Bahnhof", gruppe="Werkzeugkasten", label=f"Stand {stand}",
                  svg=strip(open(os.path.join(HERE, "blaupause.svg")).read()), counts=None, status=None))
# Blaupause 2 – Bahnhofstypen (16.10.): aus ne/vorlage.py gezeichnet, also genau wie die Vorlage-Pläne
_vp = next((q for q in (os.path.join(OL, "..", "..", "code", "vorlage.py"), "/home/claude/ne/vorlage.py") if os.path.exists(q)), "")   # Repo: spurplan/code/vorlage.py
if os.path.exists(_vp):
    _sp.run(["python3", _vp, "--blaupause2", os.path.join(HERE, "blaupause2.svg")], check=True, cwd=os.path.dirname(_vp), capture_output=True)
    plans.append(dict(key="blaupause2", name="Blaupause 2 – Bahnhofstypen", gruppe="Werkzeugkasten", label=f"Reinform + Zusätze · Stand {stand}",
                      svg=strip(open(os.path.join(HERE, "blaupause2.svg")).read()), counts=None, status=None))
# Fragen an Dani (13.11.2026): offene Entscheide mit Planausschnitt, Antwort per Pin (spurplan/fragen, code/fragen_bauen.py)
_fq = os.path.join(HERE, "..", "..", "..", "fragen", "fragen.svg")
if os.path.exists(_fq):
    plans.append(dict(key="fragen", name="Fragen an Dani", gruppe="Werkzeugkasten",
                      label="Offene Entscheide · Antwort per Pin «A»/«B» · danach in REGELN.md",
                      svg=strip(open(_fq).read()), counts=None, status=None))
# Topologie-Inventur (T0, 29.11.2026, Daniel: «Topologie als oberstes Gebot, alles an einem Ort der Wahrheit»): alle Stellen
# aller Pläne mit Kreuzung, Gleis auf Gleis, Weiche an zwei/keinem Ort, Fahrweg ≠ OSM, losem Ende (code/topologie_inventur.py)
if os.path.exists(os.path.join(HERE, "topologie_inventur.svg")):
    _ti = open(os.path.join(HERE, "topologie_inventur.svg")).read()
    _tn = re.search(r"offen (\d+)", _ti)
    plans.append(dict(key="topologie_inventur", name="Topologie-Inventur", gruppe="Werkzeugkasten",
                      label=f"T0 · offen {_tn.group(1) if _tn else '?'} · Ziel 0 · Pin «F» = Fehler, «A» = Ausnahme (mit Grund)",
                      svg=strip(_ti), counts=None, status=None))
# OSM-Verdacht und Herkunft (V3, 20.11.2026): Befundliste aus code/bahnhofregister.py (Workflow seite, zweiter Durchgang)
if os.path.exists(os.path.join(HERE, "osm_verdacht.svg")):
    plans.append(dict(key="osm_verdacht", name="OSM-Verdacht und Herkunft", gruppe="Werkzeugkasten",
                      label="Bahnhofregister · Befund je Bahnhof, keine Sperre · Pin «A» = OSM korrigieren, «B» = Ausnahme (REGELN 6)",
                      svg=strip(open(os.path.join(HERE, "osm_verdacht.svg")).read()), counts=None, status=None))
# Wirkung der Regeln je Planart (W0, 28.11.2026, Daniel 27.11.: «Wie soll ich wissen, was wo wirkt?»): aus REGELN.md,
# Spalte «heute aktiv in» (code/wirkung.py) – dieselben Zahlen nennt die Stand-Zeile jeder Regionalplan-Karte
_SPD = os.path.normpath(os.path.join(OL, "..", ".."))
_wsp = importlib.util.spec_from_file_location("wirkung", os.path.join(_SPD, "code", "wirkung.py")); _W = importlib.util.module_from_spec(_wsp)
_wsp.loader.exec_module(_W)
_WR = _W.regeln(open(os.path.join(_SPD, "REGELN.md"), encoding="utf-8").read())
open(os.path.join(HERE, "wirkung.svg"), "w").write(_W.svg(_WR, f"Stand REGELN.md {stand}"))
plans.append(dict(key="wirkung", name="Wirkung der Regeln je Planart", gruppe="Werkzeugkasten",
                  label="aus REGELN.md, Spalte «heute aktiv in» · gilt · teils · fehlt je Planart",
                  svg=strip(open(os.path.join(HERE, "wirkung.svg")).read()), counts=None, status=None))
# Schalter-Inventur (V2a, 4.12.2026, Daniel: «mir scheinen auch noch viele Regeln an vielen Orten ausgeschaltet»; REGELN Kopf «SP»):
# je Schalter, der nur in einem Plan an/aus ist, Bild «so heute» / «Regel wie überall» (spurplan/schalter_probe, code/schalter_probe.py)
try:
    _ssp = importlib.util.spec_from_file_location("schalter_karte", os.path.join(_SPD, "code", "schalter_karte.py")); _SK = importlib.util.module_from_spec(_ssp)
    _ssp.loader.exec_module(_SK)
    _sk_svg, _sk_z, _sk_n = _SK.karte(os.path.join(_SPD, "schalter_probe"), stand)
    open(os.path.join(HERE, "schalter_inventur.svg"), "w").write(_sk_svg)
    json.dump(_sk_z, open(os.path.join(HERE, "schalter_inventur_zeilen.json"), "w"), ensure_ascii=False, indent=1)
    plans.append(dict(key="schalter_inventur", name="Schalter-Inventur", gruppe="Werkzeugkasten",
                      label=f"V2a · {len(_sk_z)} Stellen nur-hier an/aus · {_sk_n['anders']} ändern das Bild · Pin «überall» oder «Ausnahme (Grund)»",
                      svg=strip(_sk_svg), counts=None, status=None))
except Exception as _e:
    print("Schalter-Inventur nicht gebaut:", _e)
# Prüfstand (Schritt 1, 8.11.2026): Kontaktbogen Bausteine × Drehungen vom Workflow «pruefstand» (Branch «ergebnisse»)
if os.path.exists(os.path.join(HERE, "pruefstand.svg")):
    _pl = os.path.join(HERE, "pruefstand_label.txt")
    plans.append(dict(key="pruefstand", name="Prüfstand – Bausteine × Drehungen", gruppe="Werkzeugkasten",
                      label=open(_pl).read().strip() if os.path.exists(_pl) else "Workflow pruefstand",
                      svg=strip(open(os.path.join(HERE, "pruefstand.svg")).read()), counts=None, status=None))
for key, d, extra, name in ps.STATIONS:
    a = open(os.path.join(d, f"{key}_spurplan.svg")).read()
    c = open(os.path.join(d, f"{key}_spurplan_check.svg")).read()
    extra_ = c[len(a) - 7:-7] if c.startswith(a[:-7]) else ""
    ab = json.load(open(os.path.join(d, f"{key}_abstand.json"))) if os.path.exists(os.path.join(d, f"{key}_abstand.json")) else []
    _cm = {"zu nah": ("#c0f", "E"), "Weiche verdeckt": ("#f80", "W"), "90 Grad": ("#e00", "R")}
    mk = "".join(f'<circle cx="{x["x"]}" cy="{x["y"]}" r="12" fill="none" stroke="{_cm[x["art"]][0]}" stroke-width="2.5"/>'
                 f'<text x="{x["x"] + 14}" y="{x["y"] - 9}" font-size="13" fill="{_cm[x["art"]][0]}">{_cm[x["art"]][1]}</text>' for x in ab)
    svg = a[:-7] + f'<g class="befund">{extra_}{mk}</g></svg>'
    cnt = {k: erg.get(key, {}).get(k, 0) for k in ps.KEYS}
    tot = sum(cnt.values())
    _wieder = key in _ARB.get("reihenfolge", [])          # Referenz wieder geöffnet (Arbeitsliste)
    st = "abgenommen" if (key in basis and not _wieder) else ("sauber" if tot == 0 else "offen")
    _lab = f"Stand {stand}"
    if d == ps.REG:   # Referenz = Datei in werkstatt/olten/reg, nicht neu gerechnet (V3, 20.11.2026: stand fälschlich «aus Code»)
        _cs = _sp.run(["git", "log", "-1", "--format=%cs", "--", os.path.join(d, f"{key}_spurplan.svg")], capture_output=True, text=True).stdout.strip()
        if _cs: _lab = f"fest seit {_cs[8:10]}.{_cs[5:7]}.{_cs[:4]} · Referenz (Datei, nicht aus Code)"
    plans.append(dict(key=key, name=name, gruppe="Referenz" if d == ps.REG else "Region Olten", label=_lab,
                      svg=strip(svg), counts=cnt, status=st))
# Bahnhöfe aus dem Workflow «plaene» (spurplan/bahnhoefe.json, 26.10.2026): Plan aus ergebnisse/<b>/spurplan.svg,
# vom Workflow «seite» nach feedback/repo_<b>.svg gelegt; Gruppe/Name aus zusatz_plaene.json, sonst Gruppe «Repo-Bahnhöfe»
_bj = os.path.join(OL, "..", "..", "bahnhoefe.json")
_zmeta = {p_["key"]: p_ for p_ in (json.load(open(os.path.join(HERE, "zusatz_plaene.json"))) if os.path.exists(os.path.join(HERE, "zusatz_plaene.json")) else [])}
_rber = json.load(open(os.path.join(HERE, "repo_bericht.json"))) if os.path.exists(os.path.join(HERE, "repo_bericht.json")) else {}
def _repo_counts(b_):
    """Befundzahlen eines Repo-Bahnhofs für die Abnahme (29.10.2026: ohne counts fehlte der Knopf «Abnehmen»)"""
    e_ = _rber.get("bahnhoefe", {}).get(b_) or {}
    c_ = {f"netz_{k_}": v_ for k_, v_ in (e_.get("netz") or {}).items()}
    import ast as _ast
    try: c_.update({f"topo_{k_}": v_ for k_, v_ in _ast.literal_eval(e_.get("topologie") or "{}").items()})
    except Exception: pass
    return c_ or {"befunde": 0}
for _b in ([k_ for k_ in json.load(open(_bj)) if not k_.startswith("_")] if os.path.exists(_bj) else []):
    _f = os.path.join(HERE, f"repo_{_b}.svg")
    if not os.path.exists(_f) or any(p_["key"] == _b for p_ in plans): continue
    _m = _zmeta.get(_b, {}); _nb = (_rber.get("bahnhoefe", {}).get(_b) or {}).get("netz") or {}
    _svg = open(_f).read(); _tt = re.findall(r'font-weight="700"[^>]*>([^<]+)</text>', _svg)
    plans.append(dict(key=_b, name=_m.get("name") or (_tt[-1] if _tt else _b), gruppe=_m.get("gruppe", "Repo-Bahnhöfe (Workflow plaene)"),
                      label=f"Workflow plaene {_rber.get('erzeugt', '')}" + (" · Netzprüfung " + ", ".join(f"{k_} {v_}" for k_, v_ in sorted(_nb.items())) if _nb else " · Netzprüfung ohne Befunde"),
                      svg=strip(_svg), counts=_m.get("counts") or _repo_counts(_b), status=_m.get("status", "offen"), **({"region": _m["region"]} if _m.get("region") else {})))
# Anker für mitwandernde Hinweis-Pins (26.10.2026): Weichen, Gleisenden, Kreuzungen aus dem Netzmodell des Bahnhofs
def _anker(key_):
    for f_ in (os.path.join(HERE, f"repo_{key_}_netz.json"), os.path.join(OL, f"{key_}_netz.json")):
        if os.path.exists(f_):
            try:
                K_ = json.load(open(f_))["knoten"]
                return [[int(i_), v_["x"], v_["y"]] for i_, v_ in K_.items() if v_.get("y") is not None and v_.get("typ") in ("switch", "buffer_stop", "railway_crossing")]
            except Exception: return None
    return None
_zus = os.path.join(HERE, "zusatz_plaene.json")   # Pläne aus anderen Sitzungen (z. B. Basel/Bern, Grosse Knoten) übernehmen
if os.path.exists(_zus):
    _have = {p_["key"] for p_ in plans}
    plans += [dict(p_, _zusatz=True) for p_ in json.load(open(_zus)) if p_["key"] not in _have]
# V4 (20.11.2026, REGELN 0.9/4.11): NE-Bahnhöfe kommen aus dem gemeinsamen Bauweg (code/region_olten_lauf.py mit
# werkstatt/ne/region_ne.json, im selben Lauf vor bauen.py). Gruppe, Abnahme-Zählung und Status bleiben aus zusatz_plaene.json,
# Plan und Label kommen aus dem Bau («aus Code <Commit> <Datum>» statt «fest seit 21.10.»).
_NE = os.path.join(OL, "..", "ne"); _NEK = os.path.join(_NE, "region_ne.json")
_ne_bau = set(json.load(open(_NEK)).get("bahnhoefe", {})) if os.path.exists(_NEK) else set()
for p_ in plans:
    _f = os.path.join(_NE, f"{p_['key']}_spurplan.svg")
    if p_.get("_zusatz") and p_.get("region") == "ne" and p_["key"] in _ne_bau and os.path.exists(_f):
        _rest = re.sub(r"^(fest seit \S+ · )?Stand [^·]*(· )?", "", p_.get("label") or "").strip()
        p_.update(svg=strip(open(_f).read()), label="aus Code · NE-Bauweg" + (f" · {_rest}" if _rest else ""), _zusatz=False)
# E1 (30.11.2026, REGELN 4.11 «eine Fassung je Bahnhof»): Ins, Murten, Kerzers zeigten als Karte die feste Referenz
# (werkstatt/olten/reg, Oktober), der Regionalplan Neuchâtel aber den NE-Bau – jetzt zeigt die Karte genau den NE-Bau.
for p_ in plans:
    _f = os.path.join(_NE, f"{p_['key']}_spurplan.svg")
    if p_["key"] in ("ins", "murten", "kerzers") and p_.get("gruppe") == "Referenz" and p_["key"] in (_ne_bau | {"kerzers"}) and os.path.exists(_f):
        p_.update(svg=strip(open(_f).read()), label="aus Code · NE-Bauweg (wie im Regionalplan Neuchâtel)", gruppe="")
# Bahnhofspläne der Linien-Regionen (9.11.2026, D. Eckenstein «je Region die Bahnhöfe»): vom Workflow «seite» aus
# ergebnisse/region_<r>/<b>_spurplan.svg nach feedback/regionen/<r>/ gelegt; Schlüssel <r>__<b>
_rg = os.path.join(HERE, "regionen")
for _r in (sorted(os.listdir(_rg)) if os.path.isdir(_rg) else []):
    _ber = {}
    try: _ber = json.load(open(os.path.join(HERE, f"region_{_r}_bericht.json")))
    except Exception: pass
    for _f in sorted(os.listdir(os.path.join(_rg, _r))):
        if not _f.endswith("_spurplan.svg"): continue
        _b = _f[:-len("_spurplan.svg")]; _svg = open(os.path.join(_rg, _r, _f)).read()
        _tt = re.findall(r'font-weight="700"[^>]*>([^<]+)</text>', _svg)
        plans.append(dict(key=f"{_r}__{_b}", name=_tt[-1] if _tt else _b, gruppe=f"{_r.upper() if len(_r) <= 3 else _r.capitalize()} · Bahnhöfe",
                          label=f"Workflow regionen {_ber.get('erzeugt', '')}", svg=strip(_svg), counts={"befunde": 0}, status="offen"))
# E1 (30.11.2026, REGELN 4.11, Daniel 10:55): eigene Karte nur für die Knoten in feedback/karten.json; alle übrigen
# Bahnhofpläne sind Bausteine des Regionalplans (keine Karte, auch nicht im Plan-Verzeichnis für Prüfungen/Galerien)
_KJ = os.path.join(HERE, "karten.json")
if os.path.exists(_KJ):
    _KARTEN = json.load(open(_KJ))["bahnhofplaene"]
    _weg = [p_["key"] for p_ in plans if p_.get("gruppe") not in ("Region", "Werkzeugkasten") and p_["key"] not in _KARTEN]
    plans = [p_ for p_ in plans if p_["key"] not in _weg]
    _fehlt = sorted(set(_KARTEN) - {p_["key"] for p_ in plans})
    print(f"Karten: {len(_KARTEN) - len(_fehlt)} Bahnhofpläne, {len(_weg)} nur im Regionalplan" + (f" · FEHLT: {', '.join(_fehlt)}" if _fehlt else ""))
# Gruppen der Seitenleiste (9.11.2026, D. Eckenstein): Regionalpläne · Werkzeugkasten · Grosse Knoten · Bahnhöfe ohne
# Regionalplan · je Region die Bahnhöfe nach Linien. Label beginnt mit der Herkunft: «aus Code» (rechnet jeder Lauf neu,
# profitiert von Code-Verbesserungen) oder «fest seit …» (eingefrorene Fassung).
_GRP_OLTEN = {"olten": "Olten 1 · Knoten Olten", "olten_hammer": "Olten 1 · Knoten Olten",
              "aarburg_oftringen": "Olten 2 · Olten – Aarburg – Rothrist / Zofingen – Safenwil", "rothrist": "Olten 2 · Olten – Aarburg – Rothrist / Zofingen – Safenwil",
              "zofingen": "Olten 2 · Olten – Aarburg – Rothrist / Zofingen – Safenwil", "safenwil": "Olten 2 · Olten – Aarburg – Rothrist / Zofingen – Safenwil",
              "dulliken": "Olten 3 · Olten – Aarau", "daniken": "Olten 3 · Olten – Aarau", "schonenwerd": "Olten 3 · Olten – Aarau", "aarau": "Olten 3 · Olten – Aarau",
              "laufelfingen": "Olten 4 · Hauenstein", "tecknau": "Olten 4 · Hauenstein", "wangen_bei_olten": "Olten 5 · Olten – Solothurn", "solothurn": "Olten 5 · Olten – Solothurn"}
_GRP_NE = {"ins": "NE 1 · Neuchâtel – Ins – Kerzers – Bern", "kerzers": "NE 1 · Neuchâtel – Ins – Kerzers – Bern",
           "murten": "NE 3 · Lyss – Kerzers – Murten – Payerne", "neuchatel_vauseyon": "NE 8 · Neuchâtel – La Chaux-de-Fonds"}
_OHNE = {"thun", "konolfingen"}
def _gruppe(p_):
    k_, g_ = p_["key"], p_.get("gruppe") or ""
    if g_ == "Region": return "Region"
    if g_ == "Werkzeugkasten": return g_
    if k_ in ("basel", "bern"): return "Grosse Knoten"
    if k_ in _OHNE: return "Bahnhöfe ohne Regionalplan"
    return _GRP_OLTEN.get(k_) or _GRP_NE.get(k_) or g_
_FEST = re.compile(r"Stand (\d{1,2}\.\d{1,2}\.\d{4})")
for p_ in plans:
    p_["gruppe"] = _gruppe(p_)
    l_ = p_.get("label") or ""
    if l_.startswith(("aus Code", "fest seit")): continue
    m_ = _FEST.search(l_)
    if p_.get("_zusatz") and (m_ or p_["key"] in ("basel", "bern")):   # T0 17.12.2026: Basel/Bern aus dem Code (Workflow plaene) = «aus Code»
        p_["label"] = f"fest seit {m_.group(1) if m_ else '?'} · " + l_
    else:
        p_["label"] = "aus Code · " + l_
# Herkunft je Plan sichtbar (REGELN 6/V0, B1 17.11.2026): «aus Code <Commit> <Datum>» = Code-Stand, der den Plan gerechnet
# hat – Werkstatt/Referenzen in diesem Lauf (GITHUB_SHA), Linien-Regionen/Repo-Bahnhöfe aus dem Commit-Text ihres letzten
# Laufs auf «ergebnisse» («Regionen …/Pläne … (<sha>)»); «fest seit <Datum>» bleibt wie es ist.
def _sha_ergebnisse(pfad):
    try:
        t = _sp.run(["git", "log", "-1", "--format=%s", "origin/ergebnisse", "--", ":(top)" + pfad], capture_output=True, text=True).stdout
        m = re.search(r"\(([0-9a-f]{7,40})\)", t); return m.group(1)[:7] if m else None
    except Exception: return None
_SHA = (os.environ.get("GITHUB_SHA") or "")[:7]
_HEUTE = datetime.datetime.now(datetime.timezone.utc).strftime("%d.%m.%Y")
def _code_commit(p_):
    """Code-Stand aus dem Bericht des Laufs, der den Plan gerechnet hat (W0, 28.11.2026: der letzte Commit auf «ergebnisse», der
    die Datei änderte, ist älter, wenn der neue Lauf dasselbe Bild ergab – dann stand fälschlich «neuerer Code wirkt nicht»)"""
    k_ = p_["key"]; l_ = p_.get("label") or ""
    if "Workflow plaene" in l_: b_ = _rber
    elif "__" in k_ or (p_.get("gruppe") == "Region" and k_.startswith("region_")):
        try: b_ = json.load(open(os.path.join(HERE, f"region_{k_.split('__')[0].replace('region_', '')}_bericht.json")))
        except Exception: b_ = {}
    else: return None
    c_ = (b_ or {}).get("code_commit"); e_ = re.match(r"(\d{4})-(\d\d)-(\d\d)", (b_ or {}).get("erzeugt", ""))
    return (c_[:7], f"{e_.group(3)}.{e_.group(2)}.{e_.group(1)}" if e_ else "?") if c_ else None
for p_ in plans:
    l_ = p_.get("label") or ""
    if not l_.startswith("aus Code ·"): continue
    cc_ = _code_commit(p_)
    if cc_:
        p_["label"] = f"aus Code {cc_[0]} {cc_[1]}" + l_[len("aus Code"):]; continue
    m_ = re.search(r"Workflow (regionen|plaene) (\d{4})-(\d\d)-(\d\d)", l_)
    if m_:
        k_ = p_["key"]
        pf_ = f"ergebnisse/region_{k_.split('__')[0]}/bericht.json" if "__" in k_ or k_.startswith("region_") else f"ergebnisse/{k_}"
        if k_.startswith("region_"): pf_ = f"ergebnisse/{k_}/bericht.json"
        sh_ = _sha_ergebnisse(pf_)
        if sh_: p_["label"] = f"aus Code {sh_} {m_.group(4)}.{m_.group(3)}.{m_.group(2)}" + l_[len("aus Code"):]
    elif _SHA:
        p_["label"] = f"aus Code {_SHA} {_HEUTE}" + l_[len("aus Code"):]
# Stand-Zeile je Karte (W0, 28.11.2026, Daniel 27.11.: «… was wo der aktuelle Stand des Code ist?»): welche Seite, aus welchem
# Code-Stand dieser Plan gerechnet ist und welcher neuere Code (spurplan/code) hier noch nicht wirkt; Regionalpläne dazu die
# Regeln, die dort fehlen oder nur teilweise wirken (Karte «Wirkung»). Fassung: spurplan/veroeffentlicht.json + 1.
try: _VER = json.load(open(os.path.join(_SPD, "veroeffentlicht.json"))).get("version", 0) + 1
except Exception: _VER = 0
_JETZT = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1))).strftime("%-d.%-m.%Y %H:%M")
SEITE_STAND = f"Seite v{_VER} · gebaut {_JETZT} aus Code {_SHA or '?'}"
def _neuer(sha_):
    if not sha_ or not _SHA or _SHA.startswith(sha_) or sha_.startswith(_SHA): return []
    r_ = _sp.run(["git", "log", "--format=%h %s", f"{sha_}..HEAD", "--", ":(top)spurplan/code", ":(top)spurplan/regionen"], capture_output=True, text=True)
    if r_.returncode: return ["? (Commit nicht in der Geschichte)"]
    return [z_ for z_ in r_.stdout.splitlines() if z_.strip()]
def _kurz_c(z_):
    t_ = re.sub(r"\s*\(.*$", "", z_.split(" ", 1)[-1]); return t_ if len(t_) <= 48 else t_[:47] + "…"
_WSP = {"region": ["OB", "OR"], "region_ne": ["NB", "NR"]}
for p_ in plans:
    l_ = p_.get("label") or ""; m_ = re.match(r"aus Code ([0-9a-f]{7,40}) (\S+)", l_)
    if l_.startswith("fest seit"): t_ = "fest – Datei, kein neuer Code wirkt hier"; alt_ = False
    elif m_:
        n_ = _neuer(m_.group(1)); alt_ = bool(n_)
        t_ = f"Plan aus Code {m_.group(1)[:7]} ({m_.group(2)})" + (
            f" · neuerer Code wirkt hier noch nicht: " + "; ".join(_kurz_c(z_) for z_ in n_[:3]) + (f" (+{len(n_) - 3})" if len(n_) > 3 else "")
            if n_ else " · aktueller Code")
    else: t_ = "Werkzeug"; alt_ = False
    if p_.get("gruppe") == "Region":
        sp_ = _WSP.get(p_["key"], ["LB", "LR"])
        fe_, te_ = _W.fehlt_in(_WR, sp_)
        t_ += f" · Regeln fehlen hier: {', '.join(fe_) or 'keine'}" + (f" · nur teilweise: {', '.join(te_)}" if te_ else "") + " (Karte «Wirkung»)"
    p_["stand"] = f"{SEITE_STAND} · {t_}"; p_["stand_alt"] = alt_
_ORDER = ["Region", "Werkzeugkasten", "Grosse Knoten", "Bahnhöfe ohne Regionalplan"]
def _gk(p_):
    g_ = p_["gruppe"]
    if g_ in _ORDER: return (_ORDER.index(g_), "", 0)
    r_ = next((i_ for i_, a_ in enumerate(("Olten", "NE", "MOB", "Vereina")) if g_.startswith(a_)), 9)
    return (len(_ORDER) + r_, g_, 0)
plans = sorted(plans, key=_gk)        # stabil: Reihenfolge innerhalb der Gruppe bleibt
import subprocess; subprocess.run(["python3", os.path.join(HERE, "legende.py")], check=True)
leg = open(os.path.join(HERE, "legende.json")).read()
tpl = open(os.path.join(HERE, "seite.html")).read().replace("/*LEGENDE*/[]", leg.replace("</", "<\\/"))
_arb = os.path.join(HERE, "arbeit.json")   # Arbeitsliste: Reihenfolge, aktueller Bahnhof, "Neu in dieser Fassung"
tpl = tpl.replace("/*ARBEIT*/{}", json.dumps(json.load(open(_arb)) if os.path.exists(_arb) else {}, ensure_ascii=False).replace("</", "<\\/"))
tpl = tpl.replace("/*PDFEXPORT*/", open(os.path.join(HERE, "pdf_export.js")).read())   # PDF-Export (27.12.2026)
tpl = tpl.replace("/*PDFSCHRIFT*/{}", open(os.path.join(HERE, "pdf_schrift.json")).read().replace("</", "<\\/"))
for p_ in plans:
    if p_.get("gruppe") != "Region" and p_.get("key"):
        a_ = _anker(p_["key"])
        if a_: p_["anker"] = a_
# REGELN 1.6 (17.12.2026, T0 GGk): einmündende Gleisenden ohne Knubbel – Abschluss für jeden Plan (ein Codeweg)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "code")); import kappen as _kappen
_kn = _ka = 0
for p_ in plans:
    if p_.get("svg"):
        p_["svg"], _a = _kappen.ausrichten(p_["svg"]); _ka += _a        # 17.12. T0 Chat 2: Ende > 1 px neben dem Gleis an den Tangentenpunkt
        p_["svg"], _k = _kappen.kuerzen(p_["svg"]); _kn += _k
print("kappen (REGELN 1.6):", _ka, "Enden ausgerichtet,", _kn, "Enden gekürzt")
for p_ in plans: p_.pop("_zusatz", None)
out = tpl.replace("/*PLANS*/[]", json.dumps(plans, ensure_ascii=False).replace("</", "<\\/")).replace("{{STAND}}", SEITE_STAND)
open(os.path.join(HERE, "index.html"), "w").write(out)
if os.environ.get("PLAENE_DIR"):       # je Plan eine SVG-Datei (Workflow «seite»: Ausschnitte an den Hinweisstellen)
    os.makedirs(os.environ["PLAENE_DIR"], exist_ok=True)
    for p_ in plans: open(os.path.join(os.environ["PLAENE_DIR"], f"{p_['key']}.svg"), "w").write(p_["svg"])
print("index.html", len(out) // 1024, "KB,", len(plans), "Pläne")

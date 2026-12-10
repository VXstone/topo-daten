"""Seite «Pilot SAT-Layout» (Artefakt) aus ergebnisse-pilot: python3 pilot/seite.py <ergebnisse-pilot-ordner> <ausgabe.html>"""
import html, json, os, re, sys

E, AUS = sys.argv[1], sys.argv[2]
VOR = sys.argv[3] if len(sys.argv) > 3 else None          # P1: Stand vor dem Schritt (seit Teil B: vorher_teil_a), für Vorher/Nachher
VOR2 = sys.argv[4] if len(sys.argv) > 4 else None         # P2 Teil B: Zwischenstand Teil A (vorher_p2a) für die Planlängen
V = json.load(open(os.path.join(E, "vergleich.json")))
P = os.path.join(E, "plaene")
VV = json.load(open(os.path.join(VOR, "vergleich.json"))) if VOR else {}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vergleich as VG                                     # noqa: E402  Ebenenwechsel für die Ringe (auch heute und vorher)
RING = "#e8590c"
ZW = "#7048e8"                                           # Zwischengerade (violettes Kästchen)
REIHE = ["konolfingen", "solothurn", "champ_du_moulin"]
TOPO = ["GS", "GG", "GE", "GGk", "GGv", "HT1", "HT2", "HT3", "HT4", "HT5"]
NAME = {"GS": "Kreuzung ohne Grund", "GG": "Gleis auf Gleis", "GE": "loses Ende", "GGk": "Knubbel", "GGv": "versetzt aufeinander",
        "HT1": "Weiche fehlt", "HT2": "Verbindung, die es nicht gibt", "HT3": "Verbindung am falschen Ort", "HT4": "Abzweig zur falschen Seite",
        "HT5": "Fahrweg falsch", "GW": "90°-Knick", "GP": "Pfeil nach innen", "GQ": "Querabstand nach Knick", "GT": "Treppe"}


def svg(f, ordner=None, ringe=True):
    """Plan ohne ID-Schicht; Ringe an jedem Ebenenwechsel eines Hauptgleises (vergleich.ebenenwechsel)"""
    s = open(os.path.join(ordner or P, f)).read()
    if ringe:
        orte = VG.ebenenwechsel(s)["ebenenwechsel_orte"]
        zo = VG.ruhe(s)["zwischengeraden_orte"]
        s = s.replace("</svg>", "".join(f'<circle cx="{x}" cy="{y}" r="16" fill="none" stroke="{RING}" stroke-width="3.5"/>' for x, y in orte)
                      + "".join(f'<rect x="{x - 15}" y="{y - 11}" width="30" height="22" rx="3" fill="none" stroke="{ZW}" stroke-width="3"/>' for x, y in zo) + "</svg>")
    s = re.sub(r'<g class="osm-ids".*?</g>', "", s, flags=re.S)
    s = re.sub(r"<\?xml[^>]*>", "", s)
    return s.replace("<svg ", '<svg role="img" preserveAspectRatio="xMidYMid meet" ', 1)


def topo(r):
    if not r: return None
    g, i = r.get("grund", {}), r.get("id") or {}
    return sum(g.get(k, 0) for k in ("GS", "GG", "GE")) + sum(i.get(k, 0) for k in TOPO[3:])


def zelle3(h, v, p):
    """heute | vorher | P1 – Farbe: P1 gegen vorher (ohne vorher: gegen heute)"""
    ref = v if v is not None else h
    cls = "gut" if isinstance(ref, int) and isinstance(p, int) and p < ref else ("schlecht" if isinstance(ref, int) and isinstance(p, int) and p > ref else "")
    f_ = lambda z: "–" if z is None else z
    return f'<td class="n">{f_(h)}</td><td class="n">{f_(v)}</td><td class="n {cls}">{f_(p)}</td>'


def wert(r, k):
    if not r: return None
    if k in r.get("grund", {}): return r["grund"][k]
    if k in (r.get("id") or {}): return r["id"][k]
    return r.get(k)


def zelle(a, b):
    a = "–" if a is None else a
    cls = "gut" if isinstance(a, int) and isinstance(b, int) and b < a else ("schlecht" if isinstance(a, int) and isinstance(b, int) and b > a else "")
    return f'<td class="n">{a}</td><td class="n {cls}">{b}</td>'


_OC = []
def _O():
    if not _OC:
        import sat_layout as SL_
        _OC.append(SL_.osm_laden(os.environ.get("PILOT_OSM", "/tmp/schweiz_bahn.json.gz")))
    return _OC[0]
_UF = os.path.join(E, "region", "baden_limmattal_umfang.json")
R_N = {}
if os.path.exists(_UF):
    _u = json.load(open(_UF)); _lo = json.load(open(os.path.join(E, "region", "baden_limmattal_layout.json")))
    for fid in _lo.get("fenster", {}):
        b_ = fid.split("_")[0]
        R_N[fid] = _u.get("bahnhoefe", {}).get(b_, {}).get("name", fid)
kpis, abschnitte = [], []
PRUEF = ["GS", "GG", "GE", "GGk", "GGv", "HT1", "HT2", "HT3", "HT4", "HT5", "GW", "GP", "GQ", "GT"]
for s in REIHE:
    e = V[s]; h, p, lo = e.get("heute"), e.get("pilot"), e.get("layout", {})
    v = (VV.get(s) or {}).get("pilot")
    if v is not None and "ebenenwechsel_haupt" not in v:
        v.update(VG.ebenenwechsel(open(os.path.join(VOR, "plaene", s + ".svg")).read()))
    ew = lambda r: r.get("ebenenwechsel_haupt") if r else None
    kpis.append(f'<div class="kpi"><div class="kn">{html.escape(e["name"])}</div><div class="kz"><span class="alt">{ew(v) if v else ew(h)}</span>'
                f'<span class="pf">→</span><span class="neu">{ew(p)}</span></div><div class="kl">Ebenenwechsel in Hauptgleisen {"vorher → P2" if v else "heute → Pilot"}'
                f' (heute {ew(h)}) · Topologie-Befunde {topo(p)}</div></div>')
    zeilen = [f"<tr><td><b>Ebenenwechsel in Hauptgleisen</b> <span class='code'>Ringe</span></td>{zelle3(ew(h), ew(v), ew(p))}</tr>"]
    for k in PRUEF:
        zeilen.append(f"<tr{' class=sep' if k == 'GS' else ''}><td>{NAME[k]} <span class='code'>{k}</span></td>{zelle3(wert(h, k), wert(v, k), wert(p, k))}</tr>")
    zeilen.append(f"<tr class='sep'><td>Zwischengeraden (&lt; 40 px) <span class='code'>Kästchen</span></td>{zelle3(wert(h, 'zwischengeraden'), wert(v, 'zwischengeraden'), wert(p, 'zwischengeraden'))}</tr>")
    zeilen.append(f"<tr><td>Knicke (Ecken ≥ 10°)</td>{zelle3(wert(h, 'knicke'), wert(v, 'knicke'), wert(p, 'knicke'))}</tr>")
    zeilen.append(f"<tr><td>verschiedene Schrägen</td>{zelle3(wert(h, 'winkel'), wert(v, 'winkel'), wert(p, 'winkel'))}</tr>")
    va = ((json.load(open(os.path.join(VOR2, "vergleich.json"))) if VOR2 else {}).get(s) or {}).get("pilot")
    zeilen.append(f"<tr><td><b>Planlänge px</b> (Teil A: {wert(va, 'breite_px') if va else '–'})</td>{zelle3(wert(h, 'breite_px'), wert(v, 'breite_px'), wert(p, 'breite_px'))}</tr>")
    if v is not None and "perrons" not in v: v.update(VG.perron_mass(open(os.path.join(VOR, "plaene", s + ".svg")).read()))
    zeilen.append(f"<tr class='sep'><td><b>Perrons</b> (Balken)</td>{zelle3(wert(h, 'perrons'), wert(v, 'perrons'), wert(p, 'perrons'))}</tr>")
    zeilen.append(f"<tr><td>Perron auf einem Gleis <span class='code'>1.7</span></td>{zelle3(wert(h, 'perron_auf_gleis'), wert(v, 'perron_auf_gleis'), wert(p, 'perron_auf_gleis'))}</tr>")
    zeilen.append(f"<tr><td>Gleisnummern (davon «?»)</td><td class='n'>{wert(h, 'gleisnummern')}</td><td class='n'>{wert(v, 'gleisnummern')}</td><td class='n'>{wert(p, 'gleisnummern')} ({wert(p, 'gleis_fragezeichen')})</td></tr>")
    loeser = (f"Löser: {'optimal' if lo.get('status') == 'OPTIMAL' else 'gute Lösung, nicht bewiesen optimal'} in {lo.get('zeit_s')} s · "
              f"{lo.get('knoten')} Knoten, {lo.get('kanten')} Gleisstücke, davon {lo.get('strecke_kanten', '–')} Strecke (Fixpunkt)")
    if lo.get("strecke_hart"):
        loeser += f" · Strecke hart unlösbar, als Kosten gerechnet – verletzt: {html.escape(', '.join(lo.get('strecke_verletzt') or []) or 'keine')}"
    hq = "ID-Prüfung nicht möglich (Plan ohne ID-Schicht)" if h and not h.get("id") else "Zahlen heute aus Workflow seite"
    fig_v = (f'<figure><figcaption>vorher (P1, nur Gleise)</figcaption><div class="plan">{svg(s + ".svg", os.path.join(VOR, "plaene"))}</div></figure>'
             if v else "")
    abschnitte.append(f'''<section class="band st" id="{s.replace('_', '-')}">
<h2>{html.escape(e["name"])}</h2>
<div class="zwei"><div class="plaene">
<figure><figcaption>Pilot P2 Teil B – gestaucht, mit Perrons</figcaption><div class="plan">{svg(s + ".svg")}</div></figure>
{fig_v}
<figure><figcaption>Heute (main, live)</figcaption><div class="plan">{svg(s + "_heute.svg")}</div></figure>
</div>
<div class="tab"><table><thead><tr><th>Prüfung</th><th class="n">heute</th><th class="n">vorher</th><th class="n">P2</th></tr></thead><tbody>{"".join(zeilen)}</tbody></table>
<p class="klein">Orange Ringe: Ebenenwechsel eines Hauptgleises ohne eigenen Abzweig. Violette Kästchen: Zwischengerade (waagrechtes Stück unter 40 px zwischen zwei Schrägen). Farbe der P2-Zahl: grün besser, rot schlechter als vorher (P1). Grüne Balken: Perrons (80 px), Zahl auf dem Gleis: Gleisnummer (SBB vor OSM). {loeser}. {hq}.</p></div></div></section>''')

# P0T2/P1: Region Baden–Limmattal (eigener Abschnitt, falls gerechnet), vorher (P0T2) und P1
RG = os.path.join(E, "region")
if os.path.exists(os.path.join(RG, "baden_limmattal_pruefung.json")):
    r = json.load(open(os.path.join(RG, "baden_limmattal_pruefung.json")))
    lo = json.load(open(os.path.join(RG, "baden_limmattal_layout.json")))
    RV = os.path.join(VOR, "region") if VOR else None
    rv = json.load(open(os.path.join(RV, "baden_limmattal_pruefung.json"))) if RV and os.path.exists(os.path.join(RV, "baden_limmattal_pruefung.json")) else None
    if rv is not None and "ebenenwechsel_haupt" not in rv:
        rv.update(VG.ebenenwechsel(open(os.path.join(RV, "baden_limmattal.svg")).read()))
    zeilen = f"<tr><td><b>Ebenenwechsel in Hauptgleisen</b> <span class='code'>Ringe</span></td>{zelle(wert(rv, 'ebenenwechsel_haupt'), wert(r, 'ebenenwechsel_haupt'))}</tr>"
    zeilen += "".join(f"<tr{' class=sep' if k == 'GS' else ''}><td>{NAME[k]} <span class='code'>{k}</span></td>{zelle(wert(rv, k), wert(r, k))}</tr>"
                      for k in ["GS", "GG", "GE", "GGk", "GGv", "HT1", "HT2", "HT3", "HT4", "HT5", "GW", "GP", "GQ", "GT"])
    zeilen += (f"<tr class='sep'><td>Zwischengeraden (&lt; 40 px) <span class='code'>Kästchen</span></td>{zelle(wert(rv, 'zwischengeraden'), wert(r, 'zwischengeraden'))}</tr>"
               f"<tr><td>Knicke (Ecken ≥ 10°)</td>{zelle(wert(rv, 'knicke'), wert(r, 'knicke'))}</tr>"
               f"<tr><td>verschiedene Schrägen</td>{zelle(wert(rv, 'winkel'), wert(r, 'winkel'))}</tr>")
    if rv is not None and "perrons" not in rv: rv.update(VG.perron_mass(open(os.path.join(RV, "baden_limmattal.svg")).read()))
    zeilen += (f"<tr class='sep'><td><b>Perrons</b> (Balken)</td>{zelle(wert(rv, 'perrons'), wert(r, 'perrons'))}</tr>"
               f"<tr><td>Perron auf einem Gleis <span class='code'>1.7</span></td>{zelle(wert(rv, 'perron_auf_gleis'), wert(r, 'perron_auf_gleis'))}</tr>"
               f"<tr><td>Gleisnummern (davon «?»)</td><td class='n'>{wert(rv, 'gleisnummern')}</td><td class='n'>{wert(r, 'gleisnummern')} ({wert(r, 'gleis_fragezeichen')})</td></tr>")
    fen = "".join(f"<tr><td>{html.escape(k)}</td><td class='n'>{v['knoten']}</td><td>{'optimal' if v['status'] == 'OPTIMAL' else ('gute Lösung' if v['status'] == 'FEASIBLE' else v['status'])}, {v['zeit_s']} s</td>"
                  f"<td class='n {'schlecht' if (v.get('verletzt') or v.get('strecke_verletzt')) else ''}'>{len(v.get('verletzt') or []) + len(v.get('strecke_verletzt') or [])}</td></tr>" for k, v in sorted(lo["fenster"].items()))
    bef = "".join(f"<li>{html.escape(b)}</li>" for b in lo.get("befunde", []))
    # P2 Teil B (REGELN 5.6/4.9): Planlänge je Bahnhof – Weichen bis Prellböcke längs der Fensterachse, P1 · Teil A · Teil B
    def _pl(ordner):
        if not ordner: return {}
        q = os.path.join(ordner, "baden_limmattal_pruefung.json")
        r_ = json.load(open(q)) if os.path.exists(q) else {}
        if "planlaenge" not in r_ and os.path.exists(os.path.join(ordner, "baden_limmattal.svg")):
            import sat_layout as SL_, id_topologie as IT_
            uf = os.path.join(RG, "baden_limmattal_umfang.json")
            r_["planlaenge"] = VG.planlaengen(open(os.path.join(ordner, "baden_limmattal.svg")).read(), _O(), json.load(open(uf)),
                                              json.load(open(os.path.join(ordner, "baden_limmattal_layout.json"))))
        return r_.get("planlaenge", {})
    pl1, pla, plb = _pl(RV), _pl(os.path.join(VOR2, "region") if VOR2 else None), _pl(RG)
    namen = {k: R_N.get(k, k) for k in plb}
    plz = "".join(f"<tr><td>{html.escape(namen[k])}</td><td class='n'>{pl1.get(k, '–')}</td><td class='n'>{pla.get(k, '–')}</td>"
                  f"<td class='n {'gut' if isinstance(pl1.get(k), int) and plb[k] < pl1[k] else ('schlecht' if isinstance(pl1.get(k), int) and plb[k] > pl1[k] else '')}'>{plb[k]}</td></tr>"
                  for k in sorted(plb, key=lambda k: -plb[k]))
    plz += (f"<tr class='sep'><td><b>Summe</b></td><td class='n'>{sum(pl1.values()) if pl1 else '–'}</td><td class='n'>{sum(pla.values()) if pla else '–'}</td>"
            f"<td class='n'><b>{sum(plb.values())}</b></td></tr>")
    def rsvg_(ordner):
        t = open(os.path.join(ordner, "baden_limmattal.svg")).read()
        orte = VG.ebenenwechsel(t)["ebenenwechsel_orte"]
        zo = VG.ruhe(t)["zwischengeraden_orte"]
        t = t.replace("</svg>", "".join(f'<circle cx="{x}" cy="{y}" r="22" fill="none" stroke="{RING}" stroke-width="5"/>' for x, y in orte)
                      + "".join(f'<rect x="{x - 20}" y="{y - 15}" width="40" height="30" rx="4" fill="none" stroke="{ZW}" stroke-width="4"/>' for x, y in zo) + "</svg>")
        return re.sub(r'<g class="osm-ids".*?</g>', "", t, flags=re.S).replace("<svg ", '<svg role="img" preserveAspectRatio="xMidYMid meet" ', 1)
    topo_r = sum(wert(r, k) or 0 for k in ("GS", "GG", "GE")) + sum(wert(r, k) or 0 for k in TOPO[3:])
    kpis.append(f'<div class="kpi"><div class="kn">Region Baden–Limmattal</div><div class="kz">'
                + (f'<span class="alt">{wert(rv, "ebenenwechsel_haupt")}</span><span class="pf">→</span>' if rv else "")
                + f'<span class="neu">{wert(r, "ebenenwechsel_haupt")}</span></div>'
                f'<div class="kl">Ebenenwechsel in Hauptgleisen {"vorher → P2" if rv else ""} · Topologie-Befunde {topo_r}</div></div>')
    fig_v = (f'<figure><figcaption>vorher (P1, nur Gleise)</figcaption><div class="plan">{rsvg_(RV)}</div></figure>' if rv else "")
    abschnitte.append(f'''<section class="band st" id="region">
<h2>Region Baden–Limmattal</h2>
<p>P2 Teil A setzt in jedes Bahnhofsfenster die Perrons (OSM-Perronflächen, sonst SBB-Perronkante) und die Gleisnummern (SBB vor OSM,
REGELN 1.20). Ein Perron ist ein Balken von 80 px auf dem geraden Stück seines Gleises; auf seiner Seite darf kein anderes Gleis näher als
anderthalb Gleisabstände liegen, ein Mittelperron hat die zwei Gleise zwei Gleisabstände auseinander. «vorher» = P1 (nur Gleise). Halte ohne
Weiche auf der Strecke (Neuenhof, Dättwil, Mellingen Heitersberg) haben noch keinen Perron.</p>
<p class="zhinweis">Zoomen: Knöpfe oben rechts im Plan, Doppelklick, ziehen zum Verschieben; ⛶ öffnet den Plan gross (dort auch Mausrad), Esc schliesst.</p>
<div class="zwei"><div class="plaene">
<figure><figcaption>Pilot P2 Teil B – Regionalplan gestaucht, mit Perrons</figcaption><div class="plan">{rsvg_(RG)}</div></figure>
{fig_v}
<figure><figcaption>OSM – Umfang der Region</figcaption><div class="plan"><img src="region/baden_limmattal_umfang.png" alt="OSM-Karte des Umfangs" style="width:100%"></div></figure>
<figure><figcaption>OSM – Knoten im Detail</figcaption><div class="plan"><img src="region/baden_limmattal_lupen.png" alt="OSM-Lupen der Knoten" style="width:100%"></div></figure>
</div>
<div class="tab"><table><thead><tr><th>Prüfung</th><th class="n">vorher</th><th class="n">P2</th></tr></thead><tbody>{zeilen}</tbody></table>
<table><thead><tr><th>Planlänge je Bahnhof (px)</th><th class="n">P1</th><th class="n">Teil A</th><th class="n">Teil B</th></tr></thead><tbody>{plz}</tbody></table>
<p class="klein">Planlänge: von der ersten bis zur letzten Weiche bzw. zum letzten Prellbock des Bahnhofs, längs seiner Achse. Grün kürzer, rot länger als P1.</p>
<table><thead><tr><th>Fenster</th><th class="n">Knoten</th><th>Löser</th><th class="n">verletzt</th></tr></thead><tbody>{fen}</tbody></table>
<p class="klein">«verletzt»: Bedingungen, die ein Fenster nur als Kosten erfüllen konnte (Gleisende auf der falschen Seite, Strecke nicht gerade an einer Weiche).</p>
<ul class="klein">{bef}</ul></div></div></section>''')

# P1: Regeltabelle aus pilot/README.md (Daniel 9.12.2026) – Abschnitt vor den Plänen
_RM = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "README.md")).read()
_m = re.search(r"<!-- REGELTABELLE -->(.*?)<!-- /REGELTABELLE -->", _RM, re.S)
if _m:
    def _md(t):
        t = html.escape(t)
        return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    rz, nja = [], 0
    for z in _m.group(1).strip().splitlines()[2:]:
        c = [x.strip() for x in z.strip().strip("|").split("|")]
        if len(c) < 6: continue
        ja = c[5].startswith("ja") or c[5].startswith("**ja")
        nja += ja
        rz.append(f"<tr class='{'p1' if ja else ''}'><td class='nr'>{_md(c[0])}</td><td><b>{_md(c[1])}</b><div class='wie'>{_md(c[3])}</div></td>"
                  f"<td>{_md(c[2])}</td><td>{_md(c[4])}</td><td>{_md(c[5])}</td></tr>")
    reihe = re.search(r"\*\*Reihenfolge der Umsetzung in P1\*\*(.*?)(?:\n\n|$)", _RM, re.S)
    abschnitte.append(f'''<section class="band st" id="p1">
<h2>P1 – Regeltabelle: wo jede Regel im SAT-Kern sitzt</h2>
<p>Jede Regelzeile aus REGELN.md (Ebenen 0–5) bekommt ihren Platz: <b>hart</b> = Bedingung im Modell (geht es nicht, wird es ein Befund),
<b>Kosten</b> = Gewicht, <b>Zerlegung</b> = wie Region und Fenster geschnitten werden, <b>Zeichnen</b> = nach dem Löser, <b>entfällt</b> = vom
Modell schon garantiert. Spalte «Pilot» = Stand P0T2, «P1» = was dieser Schritt anfasst ({nja} Zeilen, grün hinterlegt).
Okay zur Tabelle 9.12. abends; Teil A (Fenster) und Teil B (Region) sind umgesetzt.</p>
<div class="rt"><table><thead><tr><th>Nr</th><th>Regel · wie im SAT-Kern</th><th>SAT</th><th>Pilot</th><th>P1</th></tr></thead><tbody>{"".join(rz)}</tbody></table></div>
<p class="klein"><b>Reihenfolge:</b>{_md(reihe.group(1).strip()) if reihe else ""}</p></section>''')

T = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "seite_vorlage.html")).read()
KOPF = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "seite_kopf.html")).read()
open(AUS, "w").write(T.replace("%%KOPF%%", KOPF.split("<!-- SCHLUSS -->")[0]).replace("%%SCHLUSS%%", KOPF.split("<!-- SCHLUSS -->")[1])
                     .replace("%%KPIS%%", "".join(kpis)).replace("%%ABSCHNITTE%%", "".join(abschnitte)))
print("geschrieben", AUS, os.path.getsize(AUS))

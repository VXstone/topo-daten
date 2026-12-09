"""Seite «Pilot SAT-Layout» (Artefakt) aus ergebnisse-pilot: python3 pilot/seite.py <ergebnisse-pilot-ordner> <ausgabe.html>"""
import html, json, os, re, sys

E, AUS = sys.argv[1], sys.argv[2]
V = json.load(open(os.path.join(E, "vergleich.json")))
P = os.path.join(E, "plaene")
REIHE = ["konolfingen", "solothurn", "champ_du_moulin"]
TOPO = ["GS", "GG", "GE", "GGk", "GGv", "HT1", "HT2", "HT3", "HT4", "HT5"]
NAME = {"GS": "Kreuzung ohne Grund", "GG": "Gleis auf Gleis", "GE": "loses Ende", "GGk": "Knubbel", "GGv": "versetzt aufeinander",
        "HT1": "Weiche fehlt", "HT2": "Verbindung, die es nicht gibt", "HT3": "Verbindung am falschen Ort", "HT4": "Abzweig zur falschen Seite",
        "HT5": "Fahrweg falsch", "GW": "90°-Knick", "GP": "Pfeil nach innen", "GQ": "Querabstand nach Knick", "GT": "Treppe"}


def svg(f):
    s = open(os.path.join(P, f)).read()
    s = re.sub(r'<g class="osm-ids".*?</g>', "", s, flags=re.S)
    s = re.sub(r"<\?xml[^>]*>", "", s)
    return s.replace("<svg ", '<svg role="img" preserveAspectRatio="xMidYMid meet" ', 1)


def topo(r):
    if not r: return None
    g, i = r.get("grund", {}), r.get("id") or {}
    return sum(g.get(k, 0) for k in ("GS", "GG", "GE")) + sum(i.get(k, 0) for k in TOPO[3:])


def zelle(a, b):
    a = "–" if a is None else a
    cls = "gut" if isinstance(a, int) and isinstance(b, int) and b < a else ("schlecht" if isinstance(a, int) and isinstance(b, int) and b > a else "")
    return f'<td class="n">{a}</td><td class="n {cls}">{b}</td>'


kpis, abschnitte = [], []
for s in REIHE:
    e = V[s]; h, p, lo = e.get("heute"), e.get("pilot"), e.get("layout", {})
    th, tp = topo(h), topo(p)
    kpis.append(f'<div class="kpi"><div class="kn">{html.escape(e["name"])}</div><div class="kz"><span class="alt">{th}</span>'
                f'<span class="pf">→</span><span class="neu">{tp}</span></div><div class="kl">Topologie-Befunde heute → Pilot</div></div>')
    zeilen = []
    for k in ["GS", "GG", "GE", "GGk", "GGv", "HT1", "HT2", "HT3", "HT4", "HT5", "GW", "GP", "GQ", "GT"]:
        a = (h.get("grund", {}).get(k) if k in h.get("grund", {}) else (h.get("id") or {}).get(k)) if h else None
        b = p.get("grund", {}).get(k) if k in p.get("grund", {}) else (p.get("id") or {}).get(k)
        zeilen.append(f"<tr><td>{NAME[k]} <span class='code'>{k}</span></td>{zelle(a, b)}</tr>")
    zeilen.append(f"<tr class='sep'><td>Knicke (Ecken ≥ 10°)</td>{zelle(h.get('knicke') if h else None, p.get('knicke'))}</tr>")
    zeilen.append(f"<tr><td>verschiedene Schrägen</td>{zelle(h.get('winkel') if h else None, p.get('winkel'))}</tr>")
    zeilen.append(f"<tr><td>Zwischengeraden (&lt; 40 px)</td>{zelle(h.get('zwischengeraden') if h else None, p.get('zwischengeraden'))}</tr>")
    zeilen.append(f"<tr><td>Planbreite px</td>{zelle(h.get('breite_px') if h else None, p.get('breite_px'))}</tr>")
    loeser = (f"Löser: {'optimal' if lo.get('status') == 'OPTIMAL' else 'gute Lösung, nicht bewiesen optimal'} in {lo.get('zeit_s')} s · "
              f"{lo.get('knoten')} Knoten, {lo.get('kanten')} Gleisstücke, {lo.get('paare')} Paare übereinander")
    if lo.get("status") != "OPTIMAL" and lo.get("kosten"):
        loeser += f" · Abstand zur Schranke {100 * (lo['kosten'] - lo['schranke']) / lo['kosten']:.1f} %"
    hq = "ID-Prüfung nicht möglich (Plan ohne ID-Schicht)" if h and not h.get("id") else "Zahlen heute aus Workflow seite"
    abschnitte.append(f'''<section class="band st" id="{s.replace('_', '-')}">
<h2>{html.escape(e["name"])}</h2>
<div class="zwei"><div class="plaene">
<figure><figcaption>Heute (main, live)</figcaption><div class="plan">{svg(s + "_heute.svg")}</div></figure>
<figure><figcaption>Pilot SAT – nur Gleise</figcaption><div class="plan">{svg(s + ".svg")}</div></figure>
</div>
<div class="tab"><table><thead><tr><th>Prüfung</th><th class="n">heute</th><th class="n">Pilot</th></tr></thead><tbody>{"".join(zeilen)}</tbody></table>
<p class="klein">{loeser}. {hq}.</p></div></div></section>''')

# P0T2: Region Baden–Limmattal (eigener Abschnitt, falls gerechnet)
RG = os.path.join(E, "region")
if os.path.exists(os.path.join(RG, "baden_limmattal_pruefung.json")):
    r = json.load(open(os.path.join(RG, "baden_limmattal_pruefung.json")))
    lo = json.load(open(os.path.join(RG, "baden_limmattal_layout.json")))
    g, i = r.get("grund", {}), r.get("id") or {}
    zeilen = "".join(f"<tr><td>{NAME[k]} <span class='code'>{k}</span></td><td class='n'>{g.get(k, i.get(k, 0))}</td></tr>"
                     for k in ["GS", "GG", "GE", "GGk", "GGv", "HT1", "HT2", "HT3", "HT4", "HT5", "GW", "GP", "GQ", "GT"])
    zeilen += f"<tr class='sep'><td>Knicke (Ecken ≥ 10°)</td><td class='n'>{r['knicke']}</td></tr><tr><td>verschiedene Schrägen</td><td class='n'>{r['winkel']}</td></tr>"
    fen = "".join(f"<tr><td>{html.escape(k)}</td><td class='n'>{v['knoten']}</td><td>{'optimal' if v['status'] == 'OPTIMAL' else ('gute Lösung' if v['status'] == 'FEASIBLE' else v['status'])}, {v['zeit_s']} s</td>"
                  f"<td class='n {'schlecht' if v.get('verletzt') else ''}'>{len(v.get('verletzt') or [])}</td></tr>" for k, v in sorted(lo["fenster"].items()))
    bef = "".join(f"<li>{html.escape(b)}</li>" for b in lo.get("befunde", []))
    rsvg = open(os.path.join(RG, "baden_limmattal.svg")).read()
    rsvg = re.sub(r'<g class="osm-ids".*?</g>', "", rsvg, flags=re.S).replace("<svg ", '<svg role="img" preserveAspectRatio="xMidYMid meet" ', 1)
    topo_r = sum(g.get(k, 0) for k in ("GS", "GG", "GE")) + sum(i.get(k, 0) for k in TOPO[3:])
    kpis.append(f'<div class="kpi"><div class="kn">Region Baden–Limmattal</div><div class="kz"><span class="neu">{topo_r}</span></div>'
                f'<div class="kl">Topologie-Befunde im Regionalplan (kein heutiger Plan)</div></div>')
    abschnitte.append(f'''<section class="band st" id="region">
<h2>Test 2 – Region Baden–Limmattal (P0T2)</h2>
<p>Neue Region ohne heutigen Plan: Umfang aus OSM (Daniel 9.12. «So rechnen»), in {len(lo["fenster"])} Bahnhofsfenster zerlegt, jedes Fenster mit
demselben SAT-Kern wie oben gelöst, dann die Fenster gedreht (45°-Schritte) und mit oktilinearen Strecken nach der Geografie angeordnet.
Nur Gleise. Links der Regionalplan, rechts der OSM-Umfang (grün Strecke, schwarz Nebengleis, orange Planrand).</p>
<div class="zwei"><div class="plaene">
<figure><figcaption>Pilot SAT – Regionalplan</figcaption><div class="plan">{rsvg}</div></figure>
<figure><figcaption>OSM – Umfang der Region</figcaption><div class="plan"><img src="region/baden_limmattal_umfang.png" alt="OSM-Karte des Umfangs" style="width:100%"></div></figure>
<figure><figcaption>OSM – Knoten im Detail</figcaption><div class="plan"><img src="region/baden_limmattal_lupen.png" alt="OSM-Lupen der Knoten" style="width:100%"></div></figure>
</div>
<div class="tab"><table><thead><tr><th>Prüfung</th><th class="n">Pilot</th></tr></thead><tbody>{zeilen}</tbody></table>
<table><thead><tr><th>Fenster</th><th class="n">Knoten</th><th>Löser</th><th class="n">verletzt</th></tr></thead><tbody>{fen}</tbody></table>
<p class="klein">«verletzt»: Paare, bei denen das Fenster nur lösbar war, wenn ein Gleisende auf der falschen Seite eines anderen Gleises liegen darf.</p>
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
    abschnitte.insert(0, f'''<section class="band st" id="p1">
<h2>P1 – Regeltabelle: wo jede Regel im SAT-Kern sitzt</h2>
<p>Jede Regelzeile aus REGELN.md (Ebenen 0–5) bekommt ihren Platz: <b>hart</b> = Bedingung im Modell (geht es nicht, wird es ein Befund),
<b>Kosten</b> = Gewicht, <b>Zerlegung</b> = wie Region und Fenster geschnitten werden, <b>Zeichnen</b> = nach dem Löser, <b>entfällt</b> = vom
Modell schon garantiert. Spalte «Pilot» = heutiger Stand (P0T2), «P1» = was dieser Schritt anfasst ({nja} Zeilen, grün hinterlegt).
Code entsteht erst nach deinem Okay zur Tabelle.</p>
<div class="rt"><table><thead><tr><th>Nr</th><th>Regel · wie im SAT-Kern</th><th>SAT</th><th>Pilot</th><th>P1</th></tr></thead><tbody>{"".join(rz)}</tbody></table></div>
<p class="klein"><b>Reihenfolge:</b>{_md(reihe.group(1).strip()) if reihe else ""}</p></section>''')

T = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "seite_vorlage.html")).read()
open(AUS, "w").write(T.replace("%%KPIS%%", "".join(kpis)).replace("%%ABSCHNITTE%%", "".join(abschnitte)))
print("geschrieben", AUS, os.path.getsize(AUS))

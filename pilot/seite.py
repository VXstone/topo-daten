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

T = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "seite_vorlage.html")).read()
open(AUS, "w").write(T.replace("%%KPIS%%", "".join(kpis)).replace("%%ABSCHNITTE%%", "".join(abschnitte)))
print("geschrieben", AUS, os.path.getsize(AUS))

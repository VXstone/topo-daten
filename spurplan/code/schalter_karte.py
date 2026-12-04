"""Karte «Schalter-Inventur» (Schritt V2a, 4.12.2026, REGELN Kopf «SP»).

  python3 spurplan/code/schalter_karte.py [--probe spurplan/schalter_probe] --svg aus.svg [--zeilen aus.json]

Je Stelle «Schalter nur hier an/aus» eine Zeile: links Plan, Schalter, Wert hier / Standard, Regel; daneben der Plan «so heute»
und «Regel wie überall» (Schalter auf Standard), beide mit derselben Kette gebaut (code/schalter_probe.py, Ergebnis im Ordner
spurplan/schalter_probe). «gleich» = der Schalter ändert hier nichts. Daniel setzt einen Pin auf die Zeile: «überall» oder
«Ausnahme (Grund)». Die Zeilen-Lage (y von/bis) steht in --zeilen, damit Pins einer Stelle zugeordnet werden können.
"""
import html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); SP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import schalter_inventur as si

W_TXT, W_PL, GAP, X0 = 560, 1000, 30, 20


def regel_von(regeln, k):
    for l in regeln.splitlines():
        m = re.match(r"^\| *([0-7]\.\d{1,2}) *\|", l)
        if m and re.search(r"`" + re.escape(k) + r"`|\b" + re.escape(k) + r"\b", l): return m.group(1)
    return None


def inneres(svg):
    """-> (viewBox w, h, Inhalt ohne ID-Schicht) eines Plan-SVG"""
    svg = re.sub(r'<g class="osm-ids".*?</g>', "", svg, flags=re.S); svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
    m = re.search(r'viewBox="([-\d. ]+)"', svg)
    vb = [float(v) for v in m.group(1).split()] if m else [0, 0, 1000, 400]
    body = svg[svg.index(">", svg.index("<svg")) + 1:svg.rindex("</svg>")]
    return vb, body


def karte(probe_dir, stand=""):
    R = si.inventur(); regeln = open(os.path.join(SP, "REGELN.md"), encoding="utf-8").read()
    P = {e["id"]: e for e in json.load(open(os.path.join(probe_dir, "probe.json")))} if os.path.exists(os.path.join(probe_dir, "probe.json")) else {}
    zeilen = sorted(R["nur_hier"], key=lambda x: ({"anders": 0, "gleich": 1}.get(P.get(f"{x['plan']}|{x['schalter']}", {}).get("ergebnis"), 2), x["schalter"], x["plan"]))
    W = X0 + W_TXT + 2 * (W_PL + GAP) + 20
    o, Z = [], []
    y = 150
    n = {"anders": 0, "gleich": 0, "rest": 0}
    for x in zeilen:
        sid = f"{x['plan']}|{x['schalter']}"; e = P.get(sid, {}); erg = e.get("ergebnis", "nicht geprobt")
        n["anders" if erg == "anders" else "gleich" if erg == "gleich" else "rest"] += 1
        nr = regel_von(regeln, x["schalter"])
        bilder = []
        if erg == "anders":
            for fall in ("heute", "wie_ueberall"):
                f = os.path.join(probe_dir, f"{e['bild']}_{fall}.svg")
                if os.path.exists(f): bilder.append(inneres(open(f, encoding="utf-8").read()))
        h = 120
        if len(bilder) == 2:
            h = max(120, max(min(420, W_PL * vb[3] / vb[2]) for vb, _ in bilder) + 40)
        y0 = y
        farbe = {"anders": "#fff", "gleich": "#f3f8f3"}.get(erg, "#f6f6f6")
        o.append(f'<rect x="{X0 - 10}" y="{y0}" width="{W - 2 * X0 + 20}" height="{h}" fill="{farbe}" stroke="#bbb"/>')
        t = [(16, 700, f"{x['plan']}"), (15, 400, f"Schalter «{x['schalter']}»: hier {'an' if x['wert'] else 'aus'}, Standard "
              f"{'an' if x['standard'] else 'aus' if x['standard'] is not None else 'unbekannt'}"),
             (14, 400, f"Regel: REGELN {nr}" if nr else "Regel: keine (Schalter ohne Regel)"),
             (14, 700 if erg == "anders" else 400, {"anders": "Bild ändert sich → bitte entscheiden",
                                                     "gleich": "kein Unterschied: Schalter wirkt hier nicht (kann auf Standard)"}.get(erg, erg))]
        for i, (fs, fw, s) in enumerate(t):
            o.append(f'<text x="{X0}" y="{y0 + 26 + 22 * i}" font-size="{fs}" font-weight="{fw}">{html.escape(s)}</text>')
        o.append(f'<text x="{X0}" y="{y0 + 26 + 22 * 4}" font-size="13" fill="#555">Pin: «überall» oder «Ausnahme (Grund)»</text>')
        for j, (vb, body) in enumerate(bilder):
            xx = X0 + W_TXT + j * (W_PL + GAP)
            s_ = min(W_PL / vb[2], (h - 40) / vb[3])
            o.append(f'<text x="{xx}" y="{y0 + 22}" font-size="14" font-weight="700">{"so heute" if j == 0 else "Regel wie überall"}</text>')
            o.append(f'<svg x="{xx}" y="{y0 + 30}" width="{vb[2] * s_:.0f}" height="{vb[3] * s_:.0f}" viewBox="{" ".join(f"{v:g}" for v in vb)}">{body}</svg>')
        Z.append(dict(id=sid, plan=x["plan"], schalter=x["schalter"], ergebnis=erg, y0=y0, y1=y0 + h, regel=nr))
        y += h + 12
    kopf = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {y + 40}" font-family="Helvetica, Arial, sans-serif">',
            '<rect width="100%" height="100%" fill="#fff"/>',
            f'<text x="{X0}" y="40" font-size="26" font-weight="700">Schalter-Inventur – Schalter, die nur in einzelnen Plänen an oder aus sind</text>',
            f'<text x="{X0}" y="70" font-size="15" fill="#333">{len(zeilen)} Stellen: {n["anders"]} ändern das Bild, {n["gleich"]} ändern nichts, '
            f'{n["rest"]} nicht geprobt (Linien-Regionen-Weg, nur über ganzen Regionallauf). Ziel: jeder Schalter gilt überall (Entscheid 13.11.).</text>',
            f'<text x="{X0}" y="94" font-size="15" fill="#333">Je Zeile einen Pin: «überall» = Schalter auf Standard für diesen Plan · «Ausnahme (Grund)» = Zeile in REGELN 6 «Schalter je Ort».</text>',
            f'<text x="{X0}" y="118" font-size="13" fill="#666">Stand {html.escape(stand)} · Bilder: beide Fassungen mit derselben Kette gebaut (code/schalter_probe.py), ohne Regionalplan · Sperren S1–S6/SP1–SP3: REGELN Kopf «SP»</text>']
    return "\n".join(kopf + o + ["</svg>"]), Z, n


if __name__ == "__main__":
    a = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    svg, Z, n = karte(a("--probe", os.path.join(SP, "schalter_probe")), a("--stand", ""))
    open(a("--svg"), "w").write(svg)
    if a("--zeilen"): json.dump(Z, open(a("--zeilen"), "w"), ensure_ascii=False, indent=1)
    print("Schalter-Inventur:", n)

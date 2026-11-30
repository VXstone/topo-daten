"""OSM-IDs im gezeichneten Plan (Schritt ID1, Daniel 30.11.2026: «wir kommen doch langsam nicht mehr dran vorbei, dass du
weisst, welches gezeichnete Element welches OSM-ID-Element ist»; REGELN Kopf «ID»).

Jeder Plan (Bahnhofplan aus spurplan_schema.py, Regionalplan aus netz_lage.py) bekommt am Ende eine unsichtbare Schicht
  <g class="osm-ids" ...>
    <polyline points="x,y,x,y…" data-w="<OSM-Way …>|S" [data-gl] [data-r="A|B"] [data-ebene] [data-hand]/>   je Gleisabschnitt
    (data-w="S" + data-ebene="strecke": Streckengleis, Ways der Strecke in <NAME>_freie_strecke.json «strecken[].ways»)
    <ellipse cx cy rx data-n="<OSM-Node>" data-t="switch|buffer_stop|railway_crossing"/>   je Weiche/Prellbock/Kreuzung
  </g>
Die Zeichnung selbst bleibt unverändert (Schicht ohne Farbe: stroke-opacity 0). Prüfungen lesen die Schicht statt über
die Geometrie zu raten; die Feedback-Seite zeigt beim Klick die ID und hängt Pins an Gleis/Weiche.
Kein Prüfskript liest <polyline>/<ellipse> als Gleis (grundpruefung, wuensche, osm_abgleich … werten path/line/rect/circle).

Messen:  python3 osm_ids.py <plan.svg> [...]   → je Plan: Gleislänge mit ID (je Gleis), nur Strecke (Regionalplan, Streckengleise
         noch ohne Zuordnung je Gleis), ohne ID; Knoten je Typ; Knoten mehrfach gezeichnet (= Weiche an zwei Orten, HT8a)
"""
import re, math, sys, json

GRUPPE = '<g class="osm-ids" fill="none" stroke="#000" stroke-opacity="0" stroke-width="6" pointer-events="stroke">'


def _punkte(d, schritt=4.0):
    """Teilpfade eines SVG-Pfads als Punktlisten (Bögen fein abgetastet)."""
    from svgpathtools import parse_path
    erg = []
    for sp in re.split(r"(?=M)", d):
        if not sp.strip(): continue
        try: P = parse_path(sp)
        except Exception: continue
        q = []
        for s in P:
            L = s.length() if hasattr(s, "length") else 0
            n = max(1, int(L / schritt))
            for t in range(n):
                z = s.point(t / n); q.append((z.real, z.imag))
        if len(P): z = P[-1].end; q.append((z.real, z.imag))
        if len(q) > 1: erg.append(q)
    return erg


def _vereinfachen(q, eps=0.8):
    if len(q) < 3: return q
    a, b = q[0], q[-1]; L = math.dist(a, b) or 1e-9
    dd = [abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) / L for p in q[1:-1]]
    i = max(range(len(dd)), key=dd.__getitem__) + 1
    return _vereinfachen(q[:i + 1], eps)[:-1] + _vereinfachen(q[i:], eps) if dd[i - 1] > eps else [a, b]


def zuordnen(gezeichnet, referenz, toleranz=7.0):
    """gezeichnet: Liste SVG-d-Strings der fertigen Gleislinien.
    referenz: Liste (attrs, d[, malus]) – attrs = {"data-w": …, …}, d = Zeichnung des Gleisstücks beim Entstehen.
    Jeder Abtastpunkt der fertigen Linie bekommt das nächste Referenzstück (≤ toleranz px; Gleisabstand im Plan ~19 px, spätere
    Glättungen verschieben bis ~7 px); gleiche Folgen werden eine Polylinie. Kurze Lücken (≤ 30 px) zwischen zwei Stücken
    desselben Ways bekommen diesen Way.
    Rückgabe: [(attrs|None, punkte)]"""
    from shapely.geometry import LineString, Point
    from shapely.strtree import STRtree
    R, A, M = [], [], []
    for r_ in referenz:
        at, d = r_[0], r_[1]; malus = r_[2] if len(r_) > 2 else 0.0     # Malus: spät gezeichnete Stücke verlieren bei Gleichstand
        for q in _punkte(d, 3.0):
            R.append(LineString(q)); A.append(at); M.append(malus)
    baum = STRtree(R) if R else None
    erg = []
    for d in gezeichnet:
        for q in _punkte(d):
            lauf, akt = [], "∅"
            for p in q:
                bes = None
                if baum is not None:
                    P = Point(p)
                    for i in baum.query(P.buffer(toleranz)):
                        dist = R[int(i)].distance(P)
                        if dist <= toleranz and (bes is None or dist + M[int(i)] < bes[0]): bes = (dist + M[int(i)], int(i))
                at = A[bes[1]] if bes else None
                k = json.dumps(at, sort_keys=True) if at else "-"
                if k != akt and lauf:
                    erg.append((json.loads(akt) if akt != "-" else None, lauf + [p])); lauf = []
                akt = k; lauf.append(p)
            if len(lauf) > 1: erg.append((json.loads(akt) if akt != "-" else None, lauf))
    for i in range(1, len(erg) - 1):          # Lücke füllen: gleicher Way davor und danach, Lücke kurz, Punkte stossen an
        a, q = erg[i]
        if a is None and erg[i - 1][0] and erg[i - 1][0] == erg[i + 1][0] \
                and sum(math.dist(u, v) for u, v in zip(q, q[1:])) <= 30 \
                and erg[i - 1][1][-1] == q[0] and q[-1] == erg[i + 1][1][0]:
            erg[i] = (erg[i - 1][0], q)
    return [(a, _vereinfachen(q)) for a, q in erg if len(q) > 1]


def _attr(at):
    return "".join(f' {k}="{str(v).replace(chr(34), "")}"' for k, v in sorted((at or {}).items()) if v not in (None, ""))


def schicht(abschnitte, knoten):
    """abschnitte: [(attrs|None, punkte)]; knoten: [(id, typ, x, y)] → SVG-Gruppe (String)."""
    z = [GRUPPE]
    for at, q in abschnitte:
        # Punkte nur mit Komma getrennt (gültiges SVG): Ausdehnungs-Muster wie «[MLQ ](-?[\d.]+),» (netz_lage, Prüfungen) treffen sie nicht
        z.append(f'<polyline points="{",".join(f"{x:.0f},{y:.0f}" for x, y in q)}"' + (_attr(at) if at else ' data-w="?"') + "/>")
    for n, t, x, y in knoten:
        z.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="5" data-n="{int(n)}" data-t="{t}"/>')
    z.append("</g>")
    return "".join(z)


def gleislinien(out, farben):
    """Fertige Gleislinien aus der Ausgabeliste eines Plans: <path> mit Gleisfarbe, ohne Füllung (keine Pfeile/Perrons)."""
    d_ = []
    for o in out:
        if not o.startswith("<path") or "data-pfeil" in o: continue
        m = re.search(r' stroke="([^"]+)"', o)
        if not m or m.group(1).lower() not in farben: continue
        f = re.search(r' fill="([^"]+)"', o)
        if f and f.group(1) not in ("none",): continue
        w = re.search(r' stroke-width="([\d.]+)"', o)
        if w and float(w.group(1)) < 1.0: continue
        d_.append(o.split('d="', 1)[1].split('"', 1)[0])
    return d_


# ---------------------------------------------------------------- Messung
def messen(svg):
    """Abdeckung der ID-Schicht eines Plans (Bahnhofplan oder Regionalplan)."""
    gr = re.findall(r'<g class="osm-ids"[^>]*>(.*?)</g>', svg, re.S)
    if not gr: return dict(schicht=False)
    L_mit = L_ohne = L_str = 0.0; ways = set(); kn = {}
    for g in gr:
        for m in re.finditer(r'<polyline points="([^"]+)"([^>]*)/>', g):
            v = [float(t) for t in re.split(r"[\s,]+", m.group(1).strip())]; q = list(zip(v[0::2], v[1::2]))
            L = sum(math.dist(a, b) for a, b in zip(q, q[1:]))
            w = re.search(r'data-w="([^"]*)"', m.group(2))
            if w and w.group(1) not in ("", "?") and 'data-ebene="strecke"' in m.group(2): L_str += L      # nur Strecke A–B, noch nicht je Gleis
            elif w and w.group(1) not in ("", "?"): L_mit += L; ways.update(w.group(1).split())
            else: L_ohne += L
        for m in re.finditer(r'<ellipse[^>]*data-n="(\d+)" data-t="([^"]+)"', g):
            kn.setdefault(m.group(1), []).append(m.group(2))
    typ = {}
    for n, ts in kn.items(): typ[ts[0]] = typ.get(ts[0], 0) + 1
    T = L_mit + L_ohne + L_str
    return dict(schicht=True, gruppen=len(gr), laenge_mit_id=round(L_mit), laenge_nur_strecke=round(L_str), laenge_ohne_id=round(L_ohne),
                anteil_mit_id=round(L_mit / T, 3) if T else None, anteil_nur_strecke=round(L_str / T, 3) if T else None, ways=len(ways),
                knoten=typ, knoten_mehrfach=sorted(int(n) for n, ts in kn.items() if len(ts) > 1))


if __name__ == "__main__":
    for f in sys.argv[1:]:
        print(f, json.dumps(messen(open(f).read()), ensure_ascii=False))

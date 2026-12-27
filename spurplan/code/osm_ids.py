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
import re, math, sys, json, collections

GLEISFARBEN = ("#00862f", "#111", "#9a5b1e")      # Grün, Schwarz, Meterspur braun (wie spurplan_schema)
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


def _osm_arme(wn, ll, w, n, min_m=8.0):
    """Richtungen (Grad) der Arme von Way w am Knoten n (je Seite ein Arm, Punkt ≥ min_m Meter entfernt)."""
    nd = wn.get(w) or []; r = []
    for i, x in enumerate(nd):
        if x != n or x not in ll: continue
        for d in (-1, 1):
            j = i + d
            while 0 <= j < len(nd) and nd[j] in ll:
                a, b = ll[n], ll[nd[j]]
                dx = (b[1] - a[1]) * 111320 * math.cos(math.radians(a[0])); dy = (b[0] - a[0]) * 110540
                if math.hypot(dx, dy) >= min_m or j in (0, len(nd) - 1):
                    if math.hypot(dx, dy) > 0.01: r.append(math.degrees(math.atan2(dy, dx)))
                    break
                j += d
    return r


def osm_durchgang(wn, ll, wa, wb):
    """Kann ein Zug in OSM von Way wa direkt auf Way wb fahren? (TG1 Teil 3, Daniel 16.12.2026: Verbindung und Weichenrolle nach
    OSM-Knoten.) Gemeinsamer Knoten, an dem ein Arm von wa und ein Arm von wb ≥ 120° auseinander liegen (Fahrt geradeaus oder
    Weichenanfang → Ast). Ast → Ast an derselben Weiche (Arme spitz) und Ways ohne gemeinsamen Knoten: nein. None = unbekannt."""
    if wa == wb: return True
    if wa not in wn or wb not in wn: return None
    gem = set(wn[wa]) & set(wn[wb])
    if not gem: return False
    for n in gem:
        A, B = _osm_arme(wn, ll, wa, n), _osm_arme(wn, ll, wb, n)
        if not A or not B: return None
        if any(abs((a - b + 180) % 360 - 180) >= 120 for a in A for b in B): return True
    return False


def zuordnen(gezeichnet, referenz, toleranz=7.0, ende_fortsetzen=False, ende_max=400.0, luecke_max=30.0):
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
            erg0 = len(erg)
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
            # ID1b: Endstück ohne Referenz (Gleis läuft über den letzten OSM-Knoten des Netzmodells hinaus bis Planrand,
            # Prellbock oder Pfeil) gehört zum Gleis davor – eine gezeichnete Linie ohne Weiche ist ein Gleis
            if ende_fortsetzen and len(erg) - erg0 >= 2:
                for i_, j_ in ((erg0, erg0 + 1), (len(erg) - 1, len(erg) - 2)):
                    a_, q_ = erg[i_]; b_, r_ = erg[j_]
                    if a_ is not None or b_ is None or len(r_) < 2: continue
                    u_ = (r_[1][0] - r_[0][0], r_[1][1] - r_[0][1]) if i_ == erg0 else (r_[-1][0] - r_[-2][0], r_[-1][1] - r_[-2][1])
                    v_ = (q_[-1][0] - q_[0][0], q_[-1][1] - q_[0][1])
                    nu, nv = math.hypot(*u_), math.hypot(*v_)
                    if nu and nv and sum(math.dist(u, v) for u, v in zip(q_, q_[1:])) <= ende_max:
                        erg[i_] = (b_, q_)
    # ID1b: kurze Einschübe an Kreuzungen (≤ 12 px, ein anderes Gleis liegt dort näher) gehören zum Gleis davor und danach
    for i in range(1, len(erg) - 1):
        a, q = erg[i]
        if a is not None and erg[i - 1][0] and erg[i - 1][0] == erg[i + 1][0] and a != erg[i - 1][0] \
                and sum(math.dist(u, v) for u, v in zip(q, q[1:])) <= 12 \
                and erg[i - 1][1][-1] == q[0] and q[-1] == erg[i + 1][1][0]:
            erg[i] = (erg[i - 1][0], q)
    for i in range(1, len(erg) - 1):          # Lücke füllen: gleicher Way davor und danach, Lücke kurz, Punkte stossen an
        a, q = erg[i]
        if a is None and erg[i - 1][0] and erg[i - 1][0] == erg[i + 1][0] \
                and sum(math.dist(u, v) for u, v in zip(q, q[1:])) <= luecke_max \
                and erg[i - 1][1][-1] == q[0] and q[-1] == erg[i + 1][1][0]:
            erg[i] = (erg[i - 1][0], q)
    zus = []
    for a, q in erg:
        if zus and zus[-1][0] == a and zus[-1][1][-1] == q[0]: zus[-1] = (a, zus[-1][1] + q[1:])
        else: zus.append((a, q))
    return [(a, _vereinfachen(q)) for a, q in zus if len(q) > 1]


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


def aus_netz(svg, N, toleranz=9.0):
    """ID1b (Typvorlagen vorlage.py und andere Pläne, deren Gleise nicht aus spurplan_schema stammen): Referenz = Netzmodell
    des GEZEICHNETEN Plans (<b>_netz.json, vorlage.netz_mitschreiben legt die OSM-Knoten auf den Plan). Je Gleisstück eine
    Linie durch seine Knoten (x; y vom Knoten oder, wo der Knoten nur längs abgebildet ist, die Höhe des Gleises). Die fertigen
    Gleislinien (Farben Grün/Schwarz/Braun) werden abschnittsweise dem nächsten Stück zugeordnet (wie zuordnen()).
    Knoten: Weichen/Prellböcke/Kreuzungen mit Planlage. Rückgabe: Schicht (String)."""
    KN = N.get("knoten", {})
    ref = []
    for g in N.get("gleise", []):
        q = []
        for n in g.get("knoten", []):
            v = KN.get(str(n)) or {}
            x, y = v.get("x"), v.get("y") if v.get("y") is not None else g.get("y")
            if x is None or y is None: continue
            if not q or math.dist(q[-1], (x, y)) > 0.3: q.append((float(x), float(y)))
        if len(q) < 2: continue
        d = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in q)
        ref.append(({"data-w": int(g["way"]), "data-gl": g.get("gleis")}, d))
    farben = {f.lower() for f in GLEISFARBEN}
    out = re.findall(r"<path [^>]*/?>", svg)
    ab = zuordnen(gleislinien(out, farben), ref, toleranz, ende_fortsetzen=True, luecke_max=800.0)
    kn = [(int(n), v["typ"], v["x"], v["y"]) for n, v in KN.items()
          if v.get("typ") in ("switch", "buffer_stop", "railway_crossing") and v.get("x") is not None and v.get("y") is not None]
    return schicht(ab, kn)


def anhaengen(svg, sch):
    """Schicht vor </svg> einfügen (alte Schicht ersetzen)."""
    svg = re.sub(r'\n?<g class="osm-ids".*?</g>', "", svg, flags=re.S)
    i = svg.rfind("</svg>")
    return svg[:i] + sch + "\n" + svg[i:] if i >= 0 else svg + sch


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


# ---------------------------------------------------------------- Prüfungen auf IDs (ID1b)
def _matrix(tr):
    """SVG-transform (translate/rotate/scale/matrix, Folge) -> 2x3-Matrix (a b c d e f)."""
    M = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    def mul(A, B):
        a, b, c, d, e, f = A; a2, b2, c2, d2, e2, f2 = B
        return (a * a2 + c * b2, b * a2 + d * b2, a * c2 + c * d2, b * c2 + d * d2, a * e2 + c * f2 + e, b * e2 + d * f2 + f)
    for op, args in re.findall(r"(translate|rotate|scale|matrix)\(([^)]*)\)", tr or ""):
        v = [float(t) for t in re.split(r"[\s,]+", args.strip()) if t]
        if op == "translate": B = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif op == "scale": B = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif op == "matrix": B = tuple(v)
        else:
            w = math.radians(v[0]); co, si = math.cos(w), math.sin(w); B = (co, si, -si, co, 0, 0)
            if len(v) == 3: B = mul(mul((1, 0, 0, 1, v[1], v[2]), B), (1, 0, 0, 1, -v[1], -v[2]))
        M = mul(M, B)
    return M


def lesen(svg):
    """Alle Elemente der ID-Schichten eines Plans in Plankoordinaten (Gruppen-Transform der eingebetteten Bahnhofpläne
    angewandt). Rückgabe: (linien, knoten) – linien [dict(ways=set, st, attrs, pts)], knoten [dict(n, t, st, x, y)]."""
    linien, knoten = [], []
    for m in re.finditer(r'<g class="osm-ids"[^>]*>(.*?)</g>', svg, re.S):
        i = m.start(); j = svg.rfind('<g data-st="', 0, i); M = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0); st = None
        if j >= 0 and svg.count("<g", j, i) - svg.count("</g>", j, i) > 0:
            kopf = svg[j:svg.index(">", j)]
            st = re.search(r'data-st="([^"]*)"', kopf).group(1)
            t = re.search(r'transform="([^"]*)"', kopf); M = _matrix(t.group(1) if t else "")
        a, b, c, d, e, f = M
        T = lambda x, y: (a * x + c * y + e, b * x + d * y + f)
        for pm in re.finditer(r'<polyline points="([^"]+)"([^>]*)/>', m.group(1)):
            v = [float(z) for z in re.split(r"[\s,]+", pm.group(1).strip())]
            at = dict(re.findall(r'(data-[\w-]+)="([^"]*)"', pm.group(2)))
            ws = {int(z) for z in at.get("data-w", "").split() if z.isdigit()}
            linien.append(dict(ways=ws, st=st, attrs=at, pts=[T(x, y) for x, y in zip(v[0::2], v[1::2])]))
        for em in re.finditer(r'<ellipse cx="([-\d.]+)" cy="([-\d.]+)"[^>]*data-n="(\d+)" data-t="([^"]+)"', m.group(1)):
            x, y = T(float(em.group(1)), float(em.group(2)))
            knoten.append(dict(n=int(em.group(3)), t=em.group(4), st=st, x=x, y=y))
    return linien, knoten


def weiss(svg):
    """Weisse Abdeckungen (Lücke im unteren Gleis = gezeichnete Niveautrennung, REGELN 2.5) in Plankoordinaten."""
    erg = []
    for m in re.finditer(r'<path d="([^"]*)"([^>]*)>', svg):
        a_ = m.group(2)
        if not re.search(r'stroke="#fff(fff)?"', a_, re.I): continue
        w = re.search(r'stroke-width="([\d.]+)"', a_)
        if not w or float(w.group(1)) < 2.5: continue
        i = m.start(); j = svg.rfind('<g data-st="', 0, i); M = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
        if j >= 0 and svg.count("<g", j, i) - svg.count("</g>", j, i) > 0:
            t = re.search(r'transform="([^"]*)"', svg[j:svg.index(">", j)]); M = _matrix(t.group(1) if t else "")
        a, b, c, d, e, f = M
        for q in _punkte(m.group(1), 2.0):
            erg.append([(a * x + c * y + e, b * x + d * y + f) for x, y in q])
    return erg


def _ebene(t):
    try: return int(float(t.get("layer", "0")))
    except ValueError: return 0


def befunde(svg, W, WT, end_tol=4.0):
    """ID1b: Prüfungen lesen die ID-Schicht statt die Geometrie zu deuten (REGELN Kopf «ID»).
    GS  Kreuzung ohne OSM-Grund: zwei gezeichnete Gleise kreuzen sich (nicht an einem Linienende), ihre OSM-Ways haben keinen
        gemeinsamen Knoten (keine Weiche/DKW/Kreuzung in OSM) und keine Niveautrennung (bridge/tunnel/layer gleich).
    HT8a Weiche an zwei Orten: derselbe OSM-Knoten ist in der Schicht mehrfach gezeichnet (zwei Bahnhofpläne, Plan und Strecke).
    W, WT: OSM-Way -> Knotenliste / Tags."""
    from shapely.geometry import LineString, Point
    from shapely.strtree import STRtree
    L, K = lesen(svg)
    WS = [LineString(q) for q in weiss(svg) if len(q) > 1]
    WB = STRtree(WS) if WS else None
    bef = []
    geo = [(i, LineString(l["pts"])) for i, l in enumerate(L) if l["ways"] and len(l["pts"]) > 1]
    if geo:
        baum = STRtree([g for _, g in geo])
        nset = {}
        def knoten_von(ws):
            k = frozenset(ws)
            if k not in nset: nset[k] = set().union(*[set(W.get(w, [])) for w in ws])
            return nset[k]
        def niveau(ws):
            return {(_ebene(WT.get(w, {})), bool(WT.get(w, {}).get("bridge")), bool(WT.get(w, {}).get("tunnel"))) for w in ws}
        gesehen = set()
        for a_, (i, ga) in enumerate(geo):
            for jj in baum.query(ga):
                b_ = int(jj)
                if b_ <= a_: continue
                j, gb = geo[b_]
                la, lb = L[i], L[j]
                hand = "data-hand" in la["attrs"] or "data-hand" in lb["attrs"]
                if (la["ways"] & lb["ways"] and not hand) or not ga.crosses(gb): continue
                X = ga.intersection(gb)
                pts = [X] if X.geom_type == "Point" else [g for g in getattr(X, "geoms", []) if g.geom_type == "Point"]
                ends = [Point(la["pts"][0]), Point(la["pts"][-1]), Point(lb["pts"][0]), Point(lb["pts"][-1])]
                pts = [p for p in pts if min(p.distance(e) for e in ends) > end_tol]
                # Einmündung statt Kreuzung: eine Linie läuft nach dem Schnitt auf der anderen weiter (≤ 2.5 px über 8 px)
                def _laeuft_mit(g1, g2, p):
                    # 1.12.2026 (Aarburg Hand-Spurwechsel): kurzes Endstück (< 8 px) bis zum Linienende mitprüfen, ab 3 px –
                    # die Schicht rundet auf ganze px, ein Einmünden auf ein leicht schräges Gleis schneidet es sonst scheinbar
                    t = g1.project(p)
                    return any(g2.distance(g1.interpolate(t2)) <= 2.5 for t2 in (max(t - 8.0, 0.0), min(t + 8.0, g1.length)) if abs(t2 - t) >= 3.0)
                pts = [p for p in pts if not (_laeuft_mit(ga, gb, p) or _laeuft_mit(gb, ga, p))]
                # gezeichnete Niveautrennung (weisse Lücke im unteren Gleis) an der Kreuzung: kein Befund
                if WB is not None: pts = [p for p in pts if not any(WS[int(k)].distance(p) <= 3.0 for k in WB.query(p.buffer(3.0)))]
                if not pts: continue
                gem = knoten_von(la["ways"]) & knoten_von(lb["ways"])
                if gem:
                    # gemeinsamer OSM-Knoten (Weiche, DKW, Kreuzung): die gezeichnete Kreuzung ist richtig, wenn sie an diesem
                    # Knoten liegt (≤ 15 px) oder der Knoten im Plan nicht als Element steht; sonst kreuzen sich die Gleise
                    # an falscher Stelle (die Verbindung liegt anderswo)
                    lage = [k for k in K if k["n"] in gem]
                    if not lage or any(math.hypot(k["x"] - pts[0].x, k["y"] - pts[0].y) <= 15 for k in lage): continue
                na, nb = niveau(la["ways"]), niveau(lb["ways"])
                nt = any(x[0] != y[0] or x[1] != y[1] or x[2] != y[2] for x in na for y in nb)
                p = pts[0]; key = (round(p.x / 6), round(p.y / 6))
                if key in gesehen: continue
                gesehen.add(key)
                bef.append(dict(regel="GS", x=round(p.x, 1), y=round(p.y, 1), ways=sorted(la["ways"] | lb["ways"]),
                                text=f"Kreuzung ohne OSM-Grund (IDs): Way {'/'.join(map(str, sorted(la['ways'])))} × "
                                     f"{'/'.join(map(str, sorted(lb['ways'])))} – "
                                     + (f"Verbindung in OSM an Knoten {', '.join(str(k['n']) for k in lage[:2])}, nicht hier" if gem
                                        else "OSM: Niveautrennung (bridge/tunnel/layer), im Plan ohne Lücke" if nt
                                        else "kein gemeinsamer Knoten, gleiche Ebene")
                                     + (f" ({la['st'] or 'Strecke'} / {lb['st'] or 'Strecke'})" if (la['st'] or lb['st']) else "")))
    je = collections.defaultdict(list)
    for k in K:
        if k["t"] == "switch": je[k["n"]].append(k)
    for n, ks in je.items():
        orte = sorted({k["st"] or "Strecke" for k in ks})
        if len(ks) > 1:
            bef.append(dict(regel="HT8a", x=round(ks[0]["x"], 1), y=round(ks[0]["y"], 1), weichen=[n],
                            text=f"Weiche {n} {len(ks)}× gezeichnet (IDs): {', '.join(orte)}"))
    return bef


def doppelt_verknuepft(D):
    """REGELN 2.1 (26.12.2026, Cinuos-chel-Brail, Hinweis Daniel «arg viele Gleise»): zwei Gleise teilen kurz hinter der Weiche (< 20 m) noch
    einen Punkt und liegen dazwischen aufeinander. Das ist eine Weiche, kein Gleis mit Weichen an beiden Enden: der zweite gemeinsame
    Punkt gehört nur dem Gleis, das dort nicht abzweigt. Seit 27.12. (Domat/Ems) auch mehrere Punkte hintereinander und für ein Gleis
    ohne Liniennummer neben einem Streckengleis mit Nummer, sowie für zwei Streckengleise derselben Linie (Rhäzüns, bis 30 m)."""
    W = [e for e in D if e["type"] == "way" and (e.get("tags") or {}).get("railway") in ("rail", "narrow_gauge") and len(e.get("nodes", [])) == len(e.get("geometry", ()))]
    m = lambda p, q: ((p["lat"] - q["lat"]) * 111200, (p["lon"] - q["lon"]) * 111320 * 0.683)
    an = {}
    for w in W:
        for n in set(w["nodes"]): an.setdefault(n, []).append(w)
    weg = set()
    for v in W:
        for s_, r_ in ((0, 1), (-1, -1)):
            S = v["nodes"][s_]; j = 1
            while j < len(v["nodes"]) - 1:
                k = j if r_ == 1 else len(v["nodes"]) - 1 - j
                n, (dx, dy) = v["nodes"][k], m(v["geometry"][k], v["geometry"][s_])
                L = (dx * dx + dy * dy) ** 0.5
                if L > 30: break
                w = next((w for w in an.get(n, ()) if w is not v and S in w["nodes"] and w["nodes"].count(n) == 1
                          and (L <= 20 and (v["tags"].get("service") or (w["tags"].get("ref") and not v["tags"].get("ref")))     # das Streckengleis behält den Punkt
                               or not v["tags"].get("service") and v["tags"].get("ref") == w["tags"].get("ref"))), None)           # zwei Streckengleise (Rhäzüns, 25 m)
                zw = v["geometry"][min(k, s_ % len(v["nodes"])) + 1:max(k, s_ % len(v["nodes"]))]
                if (w is None or L < 0.1 or len(an[n]) != 2
                        or any(abs(m(g, v["geometry"][s_])[0] * dy - m(g, v["geometry"][s_])[1] * dx) / L > 1.5 for g in zw)): j += 1; continue
                v["nodes"], v["geometry"] = v["nodes"][:k] + v["nodes"][k + 1:], v["geometry"][:k] + v["geometry"][k + 1:]; weg.add(n)
    return weg


if __name__ == "__main__":
    if "--alle" in sys.argv:
        # python3 osm_ids.py --alle <plaene-dir> --osm <schweiz_bahn.json.gz> --out <dir>
        import glob, gzip, os
        arg = lambda k: sys.argv[sys.argv.index(k) + 1]
        D = json.load(gzip.open(arg("--osm")) if arg("--osm").endswith(".gz") else open(arg("--osm")))
        W, WT = {}, {}
        for e in (D["elements"] if isinstance(D, dict) else D):
            if e["type"] == "way": W[e["id"]] = e.get("nodes", []); WT[e["id"]] = e.get("tags", {})
        os.makedirs(arg("--out"), exist_ok=True); summe = collections.Counter()
        for f in sorted(g for g in glob.glob(os.path.join(arg("--alle"), "*.svg")) if not g.endswith("schalter_inventur.svg")):   # V2a-Karte
            svg = open(f).read()
            if 'class="osm-ids"' not in svg: continue
            plan = os.path.basename(f)[:-4]; m = messen(svg); b = befunde(svg, W, WT)
            summe.update(x["regel"] for x in b)
            json.dump(dict(plan=plan, abdeckung=m, befunde=b), open(os.path.join(arg("--out"), plan + ".json"), "w"), ensure_ascii=False, indent=1)
            print(f"{plan:28s} IDs {m.get('anteil_mit_id')} (Strecke {m.get('anteil_nur_strecke')})  GS {sum(1 for x in b if x['regel'] == 'GS')}  HT8a {sum(1 for x in b if x['regel'] == 'HT8a')}")
        print("ID-Prüfung gesamt:", dict(summe))
    else:
        for f in sys.argv[1:]:
            print(f, json.dumps(messen(open(f).read()), ensure_ascii=False))

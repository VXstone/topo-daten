"""Kleine Namen im Regionalplan (REGELN 4.17, Daniel 27.12.2026: «auch Betriebspunkte in kleiner Schrift so wie Abzweigungen
oder die Kreuzungsstation oberhalb Triemli»; Anschlussgleise «wenn eindeutig dann in kleiner Schrift anschreiben»).

  python3 spurplan/code/kleine_namen.py --liste <dienststellen.csv.gz>      schreibt spurplan/netz/betriebspunkte_klein.json neu
  python3 spurplan/code/kleine_namen.py <plan.svg> <osm.json> <aus.svg> [betriebspunkte.json]     einzelnen Plan beschriften

netz_lage.py ruft anschreiben() mit dem fertigen Plan auf:
  1. Name eines Betriebspunkts ohne Personenhalt: klein statt fett (Berghof, Gruemet, Olten Ost).
  2. Knotenplan («Killwangen-Spreitenbach · Heitersberglinie Ost · Killwangen West»): nur Bahnhöfe bleiben im Titel, die übrigen
     Betriebspunkte stehen klein an ihrer Weiche.
  3. Betriebspunkte aus atlas, die im Plan noch fehlen, stehen klein an ihrer Weiche, wenn dort Platz ist.
  4. Anschlussgleise aus spurplan/netz/anschlussgleise.json stehen klein an ihrem Gleis.
Der Ort kommt aus der ID-Schicht (osm_ids.py). Es ändert sich nur Text, nie ein Gleis.
"""
import csv, gzip, json, math, os, re, sys, unicodedata
import xml.etree.ElementTree as ET
HERE = os.path.dirname(os.path.abspath(__file__)); NETZ = HERE if os.path.exists(os.path.join(HERE, "betriebspunkte_klein.json")) else os.path.join(os.path.dirname(HERE), "netz")     # Arbeitsordner von region_olten_lauf.py
GR = 11                       # Schriftgrösse (Halte 12, Bahnhöfe 16)
GRUEN = "#00862f"               # alle kleinen Namen grün wie die Bahnhöfe (Pin b15t, 31.12.2026; vorher Anschlussgleise schwarz)
WEICHE_M = 300                # so nah muss eine gezeichnete Weiche beim Betriebspunkt liegen
GLEIS_M = 25                  # und so nah ein gezeichnetes Gleis
NAH_M = 600                   # ohne Art im Namen («Suhr Migros»): so weit weg vom nächsten angeschriebenen Ort
FELD_PX = 40                  # Gleise auf beiden Seiten so nah: der Name läge im Gleisfeld
PLATZ = 46                    # so weit darf der Name vom Ort wegrücken (px)
ART = re.compile(r" \((Abzw|bif|Spw|Agl|embr|diag)\)$")        # Abzweigung, Spurwechsel, Anschlussgleis
FELD = re.compile(r" (GB|RB|Cargo|Triage)$|-Triage$")          # Güter- und Rangierbahnhof
NICHT = re.compile(r"[\[(]|Gleisende|[Tt]unnel|[Vv]iadukt|Unterwerk|Uwerk|sous-station|Betriebszentrale|Bus/|Betriebsgrenze| VL$|LCM|-Gruppe| Kopf ")
KANTONE = set("ag ai ar be bl bs fr ge gl gr ju lu ne nw ow sg sh so sz tg ti ur vd vs zg zh".split())


def woerter(s):
    s = unicodedata.normalize("NFKD", re.sub(r"\([^)]*\)", "", s).lower()).encode("ascii", "ignore").decode()
    w = re.sub(r"[^a-z0-9]+", " ", s).split()
    return frozenset("st" if x == "saint" else x for x in w if x not in KANTONE and x != "cff" and len(x) > 1)


def kurz(n, L, svg=""):
    """Anzeigename (Pins 749m, x7uu, nsyp, n5c8, 31.12.2026): ohne Art «(Spw)», ohne Bahnkürzel am Schluss («Wöschnau SBB») und ohne
    Kantonskürzel («Bifang AG», «Schönenwerd SO Ost»), ausser der Name wäre sonst nicht eindeutig
    oder der Bahnhof steht im Plan selber mit Kürzel («Brugg AG»). None: es bliebe nur der Name eines
    Halts («Solothurn RM»), dann entfällt er."""
    n = re.sub(r" \([^)]*\)$", "", n)
    k = re.sub(r"(?<=\w) (SBB|CFF|RM)$", "", n)
    k = " ".join(x for i, x in enumerate(k.split()) if not (i and x.isupper() and len(x) == 2 and x.lower() in KANTONE))
    if k == n or any(f">{m}<" in svg for m in re.findall(r"^.+? [A-Z]{2}(?= |$)", n) if m != n): return n
    rest = {ART.sub("", x[0]): x[3] for x in L}
    if k not in rest: return k
    return None if n.endswith((" SBB", " CFF", " RM")) and rest[k] == "halt" else n


def dist(a, b):
    return math.hypot((a[0] - b[0]) * 111195, (a[1] - b[1]) * 111195 * math.cos(math.radians((a[0] + b[0]) / 2)))


def liste(quelle, ziel):
    """atlas → [Name, Breite, Länge, Art]; Art: halt (Personenhalt Bahn), art, feld, punkt."""
    aus = []
    for r in csv.DictReader(gzip.open(quelle, "rt", encoding="utf-8"), delimiter=";"):
        if not r["abk"] or not r["lat"] or r["gueltig_bis"] < "2026": continue
        n = r["name_lang"] or r["name"]
        if r["haltestelle"] == "true":
            if not re.search("TRAIN|RACK|METRO", r["verkehrsmittel"]): continue
            a = "halt"
        elif r["betriebspunkt_typ"]: continue                  # Inventar, Bahnstrom, Systeme
        else: a = "art" if ART.search(n) else "feld" if FELD.search(n) else None if NICHT.search(n) else "punkt"
        if a: aus.append([n, round(float(r["lat"]), 5), round(float(r["lon"]), 5), a])
    aus.sort()
    with open(ziel, "w", encoding="utf-8") as f:
        f.write("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False) for x in aus) + "\n]\n")
    print(len(aus), "Einträge")


def _mal(A, B):
    return (A[0] * B[0] + A[2] * B[1], A[1] * B[0] + A[3] * B[1], A[0] * B[2] + A[2] * B[3], A[1] * B[2] + A[3] * B[3],
            A[0] * B[4] + A[2] * B[5] + A[4], A[1] * B[4] + A[3] * B[5] + A[5])


def _matrix(t):
    M = (1, 0, 0, 1, 0, 0)
    for f, z in re.findall(r"(\w+)\(([^)]*)\)", t or ""):
        z = [float(x) for x in re.split(r"[ ,]+", z.strip())]
        if f == "translate": M = _mal(M, (1, 0, 0, 1, z[0], z[1] if len(z) > 1 else 0))
        elif f == "scale": M = _mal(M, (z[0], 0, 0, z[-1], 0, 0))
        elif f == "rotate":
            c, s = math.cos(math.radians(z[0])), math.sin(math.radians(z[0])); x, y = (z + [0, 0])[1:3]
            M = _mal(_mal(_mal(M, (1, 0, 0, 1, x, y)), (c, s, -s, c, 0, 0)), (1, 0, 0, 1, -x, -y))
    return M


def _lesen(svg):
    """Belegte Flächen, Weichen (OSM-Knoten → Punkte) und Gleise (OSM-Way → Linien) in Plankoordinaten."""
    from shapely.geometry import LineString, Polygon
    from osm_ids import _punkte
    belegt, weichen, wege = [], {}, {}
    def gehe(e, M, schicht):
        t = e.tag.split("}")[-1]; g = e.attrib.get
        M = _mal(M, _matrix(g("transform"))) if g("transform") else M
        p = lambda x, y: (M[0] * x + M[2] * y + M[4], M[1] * x + M[3] * y + M[5]); mass = math.hypot(M[0], M[1])
        kasten = lambda x, y, b, h: Polygon([p(x, y), p(x + b, y), p(x + b, y + h), p(x, y + h)])
        if t == "g": schicht = schicht or g("class") == "osm-ids"
        if schicht:
            if t == "ellipse" and g("data-t") == "switch":
                for n in re.findall(r"\d+", g("data-n", "")): weichen.setdefault(int(n), []).append(p(float(g("cx")), float(g("cy"))))
            elif t == "polyline":
                z = [float(x) for x in g("points").replace(",", " ").split()]; q = [p(*u) for u in zip(z[::2], z[1::2])]
                for w in re.findall(r"\d+", g("data-w", "")): wege.setdefault(int(w), []).append(q)
        elif t == "path":
            rand = float(g("stroke-width", 0)) * mass / 2 if g("stroke", "none") != "none" else 0
            belegt.extend(LineString([p(*u) for u in q]).buffer(rand) for q in _punkte(g("d", "")))
        elif t == "polyline":
            z = [float(x) for x in g("points").replace(",", " ").split()]
            if len(z) > 3: belegt.append(LineString([p(*u) for u in zip(z[::2], z[1::2])]).buffer(1.5))
        elif t == "rect" and g("height", "%")[-1] != "%" and float(g("height")) * mass < 300 and float(g("width")) * mass < 600:
            belegt.append(kasten(float(g("x", 0)), float(g("y", 0)), float(g("width")), float(g("height"))))
        elif t == "circle":
            x, y, r = float(g("cx")), float(g("cy")), float(g("r")); belegt.append(kasten(x - r, y - r, 2 * r, 2 * r))
        elif t == "text" and (e.text or "").strip():
            fs = float(g("font-size", 12)); b = 0.58 * fs * len(e.text); a = g("text-anchor", "start")
            x = float(g("x")) - (b if a == "end" else b / 2 if a == "middle" else 0)
            belegt.append(kasten(x, float(g("y")) - 0.78 * fs, b, fs))
        for k in e: gehe(k, M, schicht)
    gehe(ET.fromstring(svg), (1, 0, 0, 1, 0, 0), False)
    return belegt, weichen, wege


def _seite(name, svg):
    """«Chambrelien Nord» steht auf der Nordseite des Namens «Chambrelien» (Pin rvjc, 1.1.2027): Bedingung für die Mitte der Fläche."""
    from html import escape
    m = re.match(r"(.+) (Nord|Süd|Ost|West)$", name)
    t = m and re.search(r'<text x="([-\d.]+)" y="([-\d.]+)" font-size="16"[^>]*text-anchor="(\w+)"[^>]*>%s</text>' % re.escape(escape(m[1], quote=False)), svg)
    if not t: return None
    b = 0.6 * 16 * len(m[1]); x = float(t[1]) + (b / 2 if t[3] == "start" else -b / 2 if t[3] == "end" else 0); y = float(t[2]) - 5
    return {"Nord": lambda f: f[1] < y - 6, "Süd": lambda f: f[1] > y + 6, "Ost": lambda f: f[0] > x, "West": lambda f: f[0] < x}[m[2]]


def _platz(p, name, baum, belegt, weit=PLATZ, fremd=None, gr=GR, gut=None):
    """Nächste freie Stelle für den Namen beim Punkt p: (Abstand, x, y, Anker, Fläche) oder None. y ist die Grundlinie.
    fremd: Gleise, die zwischen Punkt und Name nicht liegen dürfen. gut: Bedingung an die Fläche."""
    from shapely.geometry import LineString, Point, box
    from shapely.ops import nearest_points
    b, bester = (0.58 if gr == GR else 0.62) * gr * len(name), None
    for dy in range(-weit, weit + 1, 3):
        for dx in range(-weit, weit + 1, 3):
            for anker, x0 in (("start", p[0] + dx), ("middle", p[0] + dx - b / 2), ("end", p[0] + dx - b)):
                y = p[1] + dy + 0.36 * gr
                k = (x0 - 3, y - 0.78 * gr - 2, x0 + b + 3, y + 0.22 * gr + 2)
                d = math.hypot(max(k[0] - p[0], 0, p[0] - k[2]), max(k[1] - p[1], 0, p[1] - k[3])) + 0.05 * abs(x0 + b / 2 - p[0])
                if d > weit or (bester and d >= bester[0]): continue
                f = box(*k)
                if any(belegt[i].intersects(f) for i in baum.query(f)): continue
                if fremd is not None and len(fremd.query(LineString(nearest_points(Point(p), f)), predicate="intersects")): continue
                if gut and not gut(f): continue
                bester = (d, p[0] + dx, y, anker, f)
    return bester


HALT_PX = 100          # so weit vom eigenen Perron weg steht ein Haltname im gemeinsamen Titel höchstens
HALT = re.compile(r'<text x="([-\d.]+)" y="([-\d.]+)" font-size="12" font-weight="400" text-anchor="(\w+)" fill="([^"]*)">([^<]+)</text>')


def _halte(svg):
    """Halte ohne Weiche gleich gross wie Bahnhöfe (Daniel 27.12.2026, Valmont). Hat der grössere Name keinen Platz, rückt er
    an die nächste freie Stelle; die Seite des Perrons bleibt, wie netz_lage sie gewählt hat."""
    from shapely.geometry import box
    from shapely.strtree import STRtree
    from html import unescape
    belegt = _lesen(HALT.sub("", svg))[0]; eng = []
    def gross(m):
        x, y, anker = float(m[1]), float(m[2]), m[3]; b = 0.6 * 16 * len(unescape(m[5])); baum = STRtree(belegt)
        x0 = x - (b if anker == "end" else b / 2 if anker == "middle" else 0)
        def flaeche(dx, dy, r): return box(x0 + dx - r, y + dy - 12.5 - r, x0 + dx + b + r, y + dy + 3.5 + r)
        wege = sorted(((math.hypot(dx, dy), dx, dy) for dx in range(-60, 61, 3) for dy in range(-45, 46, 3)))
        ziel = next(((dx, dy) for _, dx, dy in wege if not len(baum.query(flaeche(dx, dy, 2), predicate="intersects"))), None)
        if ziel is None: eng.append(unescape(m[5])); ziel = (0, 0)
        elif math.hypot(*ziel) > 15: print(f"  Halt {unescape(m[5])}: Name um {ziel[0]}/{ziel[1]} px verschoben")
        belegt.append(flaeche(*ziel, 0))
        return f'<text x="{x + ziel[0]:.1f}" y="{y + ziel[1]:.1f}" font-size="16" font-weight="700" text-anchor="{anker}" fill="{m[4]}">{m[5]}</text>'
    svg = HALT.sub(gross, svg)
    if eng: print(f"  Halte ohne freie Stelle: {', '.join(eng)}")
    return svg


def _knotenhalte(svg, osm, bp, L):
    """Zwei Halte in einem Bahnhof («Landquart · Ried», Pin eym5; «Lupfig · Birr», Daniel 1.1.2027: für die S-Bahn zwei Halte): jeder
    Name steht beim eigenen Perron, gleich gross wie ein Bahnhof. Ohne freie Stelle oder Perron bleibt der Name im Titel."""
    from shapely.strtree import STRtree
    from html import escape, unescape
    ort = {x[0]: x[1:3] for x in L if x[3] == "halt"}
    def perron(n, wege, ps):
        """Perronbalken des Halts n im Plan (Abstand zur berechneten Stelle ≤ 150 px) oder None."""
        q = ort[n]
        nah = [(min((dist(q, (g["lat"], g["lon"])), i) for i, g in enumerate(e["geometry"])), e) for e in osm if e["type"] == "way" and e["id"] in wege and len(e.get("geometry") or []) > 1]
        if not nah: return None
        (d, i), e = min(nah, key=lambda x: x[0])
        if d > 120: return None
        # Stelle im Plan: gleicher Anteil am Way wie in OSM (Richtung unbekannt: beide), dann der nächste Perronbalken
        g = [(a["lat"], a["lon"]) for a in e["geometry"]]; lg = [0.0]
        for a, b in zip(g, g[1:]): lg.append(lg[-1] + dist(a, b))
        f = lg[i] / (lg[-1] or 1); li = max(wege[e["id"]], key=lambda l: math.dist(l[0], l[-1]))
        pk = [(li[0][0] + (li[-1][0] - li[0][0]) * u, li[0][1] + (li[-1][1] - li[0][1]) * u) for u in (f, 1 - f)]
        d, m = min(((min(math.dist(p, m) for p in pk), m) for m in ps), default=(1e9, None))
        return m if d <= 150 else None
    text_ = lambda z, n: f'<text x="{z[1]:.1f}" y="{z[2]:.1f}" font-size="16" font-weight="700" text-anchor="{z[3]}" fill="{GRUEN}">{escape(n, quote=False)}</text>'
    for v in (bp or {}).values():
        weg = False
        for n in v.get("mitglieder", [])[1:] if v.get("titel") else []:
            if n not in ort: continue
            belegt, _, wege = _lesen(svg)
            kurzname = next((t for t in v["titel"].split(" · ")[1:] if n.endswith(t)), None)
            t_ = kurzname and re.search(r'<text x="([-\d.]+)" y="([-\d.]+)"([^>]*)>([^<]* · %s(?: · [^<]*)?)</text>' % re.escape(escape(kurzname, quote=False)), svg)
            if not t_ or not t_[4].startswith(escape(v["name"], quote=False)): continue
            m = perron(n, wege, _perrons(svg))
            if not m or math.dist(m, (float(t_[1]), float(t_[2]))) < HALT_PX: continue
            z = _platz(m, n, STRtree(belegt), belegt, PLATZ, None, 16)
            if not z: continue
            titel = escape(" · ".join(x for x in unescape(t_[4]).split(" · ") if x != kurzname), quote=False)
            svg = svg.replace(t_[0], f'<text x="{t_[1]}" y="{t_[2]}"{t_[3]}>{titel}</text>' + text_(z, n)); weg = True
            print(f"  Halt {n}: Name beim Perron statt im Titel")
        # der Hauptname stand in der Mitte zwischen den Halten: auch er kommt zum eigenen Perron
        t_ = weg and v["name"] in ort and re.search(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*font-size="16"[^>]*>%s</text>' % re.escape(escape(v["name"], quote=False)), svg)
        if not t_: continue
        m = perron(v["name"], _lesen(svg)[2], _perrons(svg))
        if not m or math.dist(m, (float(t_[1]), float(t_[2]))) < HALT_PX: continue
        belegt = _lesen(svg.replace(t_[0], ""))[0]; z = _platz(m, v["name"], STRtree(belegt), belegt, PLATZ, None, 16)
        if z: svg = svg.replace(t_[0], text_(z, v["name"])); print(f"  Halt {v['name']}: Name beim Perron")
    return svg


def _titel_am_perron(svg):
    """Bahnhof mit einem Perron (oder zwei nebeneinander), dessen Name weiter als 100 px davon weg steht, weil der Plan lange Nebengleise hat
    (Bôle, Pin nvl4, 1.1.2027): der Name kommt an die nächste freie Stelle beim Perron."""
    from shapely.strtree import STRtree
    from html import unescape
    teile = re.split(r'(?=<g data-st=")', svg); namen = []
    for t in teile[1:]:
        m = re.match(r'<g data-st="[^"]*" data-name="([^"]*)"[^>]*>', t); i, n = 0, 0
        for g in re.finditer(r"<(/?)g\b[^>]*?(/?)>", t):
            n += 0 if g[2] else -1 if g[1] else 1
            if n == 0: i = g.end(); break
        pe = _perrons("<svg>" + t[:i] + "</svg>") if i else []
        if pe and max(math.dist(a, b) for a in pe for b in pe) <= 30: namen.append((m[1], pe))
    for name, pe in namen:
        t = re.search(r'<text x="([-\d.]+)" y="([-\d.]+)" font-size="16" font-weight="700" text-anchor="(\w+)"([^>]*)>%s</text>' % re.escape(name), svg)
        if not t: continue
        n = unescape(name); b = 0.6 * 16 * len(n); x = float(t[1]) - (b if t[3] == "end" else b / 2 if t[3] == "middle" else 0); y = float(t[2])
        if min(math.hypot(max(x - q[0], 0, q[0] - x - b), max(y - 12 - q[1], 0, q[1] - y - 3)) for q in pe) <= 100: continue
        belegt = _lesen(svg.replace(t[0], ""))[0]; m = (sum(q[0] for q in pe) / len(pe), sum(q[1] for q in pe) / len(pe))
        z = _platz(m, n, STRtree(belegt), belegt, PLATZ, None, 16)
        if not z: continue
        svg = svg.replace(t[0], f'<text x="{z[1]:.1f}" y="{z[2]:.1f}" font-size="16" font-weight="700" text-anchor="{z[3]}"{t[4]}>{name}</text>')
        print(f"  Bahnhof {n}: Name zum Perron gerückt")
    return svg


def _perrons(svg):
    """Mitten der Perronbalken in Plankoordinaten."""
    aus = []
    def gehe(e, M):
        g = e.attrib.get; M = _mal(M, _matrix(g("transform"))) if g("transform") else M
        if e.tag.endswith("rect") and g("height") == "8" and g("rx") == "1.5":
            x, y = float(g("x")) + float(g("width")) / 2, float(g("y")) + 4; aus.append((M[0] * x + M[2] * y + M[4], M[1] * x + M[3] * y + M[5]))
        for k in e: gehe(k, M)
    gehe(ET.fromstring(svg), (1, 0, 0, 1, 0, 0)); return aus


def anschreiben(svg, osm, bp=None):
    from shapely.geometry import LineString, Point
    from shapely.strtree import STRtree
    from html import escape, unescape
    L = json.load(open(os.path.join(NETZ, "betriebspunkte_klein.json"), encoding="utf-8"))
    AG = json.load(open(os.path.join(NETZ, "anschlussgleise.json"), encoding="utf-8"))["gleise"]
    bp = bp or {}; nl = {e["id"]: (e["lat"], e["lon"]) for e in osm if e["type"] == "node" and "lat" in e}
    lagen = [g for e in osm if e["type"] == "way" for g in e.get("geometry") or []]
    la, lo = [g["lat"] for g in lagen], [g["lon"] for g in lagen]
    L = [x for x in L if min(la) - 0.01 < x[1] < max(la) + 0.01 and min(lo) - 0.01 < x[2] < max(lo) + 0.01]
    halt = {woerter(x[0]) for x in L if x[3] == "halt"}; ohne = {woerter(x[0]): x for x in L if x[3] != "halt"}
    dienst = {v["name"] for v in bp.values() if v.get("dienst")}
    klein = lambda n: woerter(n) not in halt and (n in dienst or woerter(n) in ohne)
    offen, klein_n = [], 0                                     # offen: (Name, Lage, Pflicht)
    # 1./2. vorhandene Namen
    mit = {escape(v["titel"], quote=False): v for v in bp.values() if v.get("titel")} | {v["titel"]: v for v in bp.values() if v.get("titel")}
    lage = {v["name"]: (v["lat"], v["lon"]) for v in bp.values()}
    def name_(m):
        nonlocal klein_n
        t = unescape(m[2]); v = mit.get(t)
        if v:
            weg = [n for n in v["mitglieder"][1:] if klein(n) and woerter(n) in ohne]
            if not weg: return m[0]
            teile = t.split(" · "); offen.extend((n, tuple(ohne[woerter(n)][1:3]), True) for n in weg)
            t = " · ".join(x for x, n in zip(teile, v["mitglieder"]) if n not in weg)
            return f"<text{m[1]}>{escape(t, quote=False)}</text>"
        if not klein(t): return m[0]
        klein_n += 1
        if t in lage and dist(lage[t], ohne.get(woerter(t), (0, 0, 0))[1:3]) > 300:               # beschreibender Name: heisst der Ort in atlas anders, gilt atlas (Brugg West → Brugg AG Nord)
            a = min((x for x in L if x[3] == "art"), key=lambda x: dist(x[1:3], lage[t]), default=None)
            if a and dist(a[1:3], lage[t]) < 200 and not any(woerter(a[0]) == woerter(n) for n in lage): print(f"  {t} heisst in atlas {a[0]}"); t = ART.sub("", a[0])
        t = kurz(t, L, svg) or t
        if t.startswith("Anschlussgleis "): t = t[15:]      # KMA Davos: wie die übrigen Anschlussgleise
        return "<text" + m[1].replace('font-size="16"', f'font-size="{GR}"').replace('font-weight="700"', 'font-weight="400"') + f">{escape(t, quote=False)}</text>"
    svg = re.sub(r'<text((?=[^>]*font-size="16")(?=[^>]*font-weight="700")[^>]*)>([^<]+)</text>', name_, svg)
    da = {woerter(x) for t in re.findall(r"<text[^>]*>([^<]{3,})</text>", svg) for x in unescape(t).split(" · ")}
    # 3. fehlende Betriebspunkte
    orte = [tuple(x[1:3]) for x in L if woerter(x[0]) in da] + list(lage.values())
    pflicht = {woerter(n) for n, _, _ in offen}
    for n, a, o, art in sorted(L, key=lambda x: ("art", "feld", "punkt", "halt").index(x[3])):
        w = woerter(n)
        if art == "halt" or w in da or w in pflicht or w in halt: continue
        if art == "punkt" and min((dist((a, o), q) for q in orte), default=1e9) < NAH_M: continue
        if art == "feld" and min((dist((a, o), q) for q in orte), default=1e9) < 150: continue     # Däniken Cargo und Däniken RB: derselbe Ort
        da.add(w); orte.append((a, o)); z = kurz(n, L, svg)
        if z: offen.append((z, (a, o), False))
    svg = _titel_am_perron(_knotenhalte(_halte(svg), osm, bp, L))
    belegt, weichen, wege = _lesen(svg); neu, fehlt = [], []
    gleise = [LineString(q) for l in wege.values() for q in l if len(q) > 1]; glp = STRtree(gleise)
    def aussen(f):      # nicht mitten im Gleisfeld (Pin i7mf, 1.1.2027): nicht zwischen zwei Gleisen, die längs am Namen vorbeigehen
        c = f.centroid
        for w in range(0, 180, 30):
            u = (math.cos(math.radians(w)), math.sin(math.radians(w)))
            if all(len(glp.query(LineString([(c.x, c.y), (c.x + s * FELD_PX * u[0], c.y + s * FELD_PX * u[1])]), predicate="intersects")) for s in (1, -1)): return False
        return True
    # freie Strecke: dort hat die ID-Schicht keine Weichen, nur Gleise. Der Ort ist die Mitte des Spurwechsels oder Nebengleises.
    sw = {e["id"] for e in osm if e["type"] == "node" and (e.get("tags") or {}).get("railway") == "switch"}
    gez = [e for e in osm if e["type"] == "way" and e["id"] in wege]
    for e in gez:
        ls = [q for q in wege[e["id"]] if math.dist(q[0], q[-1]) < 150]
        if not ls or not e["tags"].get("service"): continue
        for k in e.get("nodes", []):
            if k in sw and k not in weichen: weichen[k] = [((q[0][0] + q[-1][0]) / 2, (q[0][1] + q[-1][1]) / 2) for q in ls[:1]]
    gl = [LineString([(g["lon"] * math.cos(math.radians(47)) * 111195, g["lat"] * 111195) for g in e["geometry"]]) for e in gez if len(e["geometry"]) > 1]
    glb = STRtree(gl)
    def am_gleis(q):
        z = Point(q[1] * math.cos(math.radians(47)) * 111195, q[0] * 111195)
        return bool(gl) and z.distance(gl[glb.nearest(z)]) < GLEIS_M
    def setzen(name, p, farbe, weit, fremd=None):
        baum, seite = STRtree(belegt), _seite(name, svg)
        z = seite and _platz(p, name, baum, belegt, weit, fremd, gut=lambda f: seite((f.centroid.x, f.centroid.y)) and aussen(f))
        z = z or _platz(p, name, baum, belegt, weit, fremd, gut=aussen) or _platz(p, name, baum, belegt, weit, fremd)
        if not z: return False
        belegt.append(z[4])
        neu.append(f'<text x="{z[1]:.1f}" y="{z[2]:.1f}" font-size="{GR}" font-weight="400" text-anchor="{z[3]}" fill="{farbe}">{escape(name, quote=False)}</text>')
        return True
    for n, q, muss in offen:
        if not muss and not am_gleis(q): continue
        nah = sorted((dist(q, nl[k]), v[0]) for k, v in weichen.items() if k in nl and dist(q, nl[k]) < WEICHE_M * (3 if muss else 1))
        if nah:                                                # Mitte der Weichen, die im Plan bei der nächsten liegen
            c = [p for d, p in nah if d < nah[0][0] + 150 and math.dist(p, nah[0][1]) < 60]; p = (sum(x for x, _ in c) / len(c), sum(y for _, y in c) / len(c))
            if setzen(n, p, GRUEN, PLATZ * (3 if muss else 1)): continue
        if nah or muss: fehlt.append(n)
    # 4. Anschlussgleise
    for g in AG:
        ls = [q for w in g["ways"] for q in wege.get(w, [])]
        if not ls: continue
        lg = max(ls, key=lambda q: math.dist(q[0], q[-1])); m = ((lg[0][0] + lg[-1][0]) / 2, (lg[0][1] + lg[-1][1]) / 2)
        fremd = STRtree([LineString(q) for w, l in wege.items() if w not in g["ways"] for q in l if len(q) > 1])                    # der Name steht auf der Seite seiner Gleise
        orte = [m, lg[-1], lg[0]] + sorted((p for q in ls for p in (q[0], q[-1])), key=lambda p: math.dist(p, m))
        if not any(setzen(g["name"], p, GRUEN, PLATZ, fremd) for p in orte): fehlt.append(g["name"])
    print(f"Kleine Namen (REGELN 4.17): {klein_n} umgestellt, {len(neu)} neu" + (f", kein Platz: {', '.join(fehlt)}" if fehlt else ""))
    return svg.replace("</svg>", "".join(neu) + "</svg>")


if __name__ == "__main__":
    if "--liste" in sys.argv: liste(sys.argv[sys.argv.index("--liste") + 1], os.path.join(NETZ, "betriebspunkte_klein.json"))
    else:
        sys.path.insert(0, HERE); a = sys.argv[1:]
        o = json.load(gzip.open(a[1]) if a[1].endswith(".gz") else open(a[1])); o = o["elements"] if isinstance(o, dict) else o
        b = json.load(open(a[3])) if len(a) > 3 else None
        open(a[2], "w").write(anschreiben(open(a[0]).read(), o, b))

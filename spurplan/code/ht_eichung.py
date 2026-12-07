"""Eichung HT1–HT5 gegen OSM (Schritt ID1c, Entscheid Daniel 6.12.2026 Option C; REGELN Kopf «ID»).

Je HT-Befund aus id_topologie/ eine Karte für die Seite «Topologie-Eichung» (Kennung h001 …):
Planausschnitt (nah/weit) mit den betroffenen Ways farbig und OSM-Ausschnitt derselben Stelle mit denselben Farben,
die Weiche als Ring, dazu ein Satz «im Plan hängt X an …, in OSM an …». Daniel urteilt stimmt / Messfehler / egal
(DB `urteile` h…). Ändert keinen Plan, nur Bericht.

  python3 ht_eichung.py --plaene <ergebnisse/seite/plaene> --ids <ergebnisse/seite/id_topologie> --osm <schweiz_bahn.json.gz> --out probe_h.json
"""
import argparse, base64, collections, glob, gzip, io, json, math, os, re
import sys
import cairosvg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osm_ids as OI

VI, OR, BL = "#7c3aed", "#ea7a00", "#0a66d1"          # A = einmündend/führend, B = im Plan Ziel, C = in OSM richtig


def _ids(s): return [int(x) for x in s.split("/") if x.strip().isdigit()]


def rollen(b):
    """Rollen der Ways/Weichen aus dem Befundtext: A violett, B orange, C blau; Weichen Plan/OSM; Satz für Daniel."""
    t, r = b["text"], b["regel"]
    A = B = C = []; wp = wo = None; satz = t
    if r == "HT2":
        m = re.search(r"Way ([\d/]+) × ([\d/]+)", t); A, B = _ids(m.group(1)), _ids(m.group(2))
        d = re.search(r"erst über (\d+) m", t)
        satz = ("Im Plan mündet das violette Gleis in das orange. In OSM sind die beiden hier nicht verbunden – "
                + (f"erst über {d.group(1)} m Gleis." if d else "gar nicht."))
    elif r == "HT3":
        m = re.search(r"Way ([\d/]+) hängt im Plan an Weiche (\d+), in OSM an (\d+)", t)
        A = _ids(m.group(1)); wp, wo = int(m.group(2)), int(m.group(3))
        satz = "Im Plan hängt das violette Gleis an der Weiche im violetten Ring, in OSM an der Weiche im blauen Ring."
    elif r == "HT4":
        m = re.search(r"Weiche (\d+): Way ([\d/]+)", t); wo = int(m.group(1)); A = _ids(m.group(2))
        satz = "An der Weiche im Ring zweigt das violette Gleis im Plan auf die andere Seite ab als in OSM."
    elif r == "HT5":
        m = re.search(r"Weiche (\d+): im Plan führt Way (\d+) auf Way (\d+) weiter, in OSM ist der Weichenanfang Way (\d+)", t)
        wo = int(m.group(1)); A, B, C = [int(m.group(2))], [int(m.group(3))], [int(m.group(4))]
        satz = ("Im Plan fährt man vom violetten Gleis über die Weiche im Ring aufs orange. In OSM ist das blaue Gleis die "
                "Weichenspitze – vom violetten käme man nur aufs blaue (oder es ist selbst ein Ast).")
    elif r == "HT1":
        m = re.search(r"Weiche (\d+)", t); wo = int(m.group(1))
        satz = "In OSM ist hier eine Weiche (Ring) mit den farbigen Ästen, alle sind gezeichnet – im Plan zweigt dort nichts ab."
    return dict(A=A, B=B, C=C, wp=wp, wo=wo, satz=satz)


def plan_png(svg, x, y, H, R, kpos=None, px=420):
    s = svg
    farbe = {}
    for w in R["A"]: farbe[w] = VI
    for w in R["B"]: farbe.setdefault(w, OR)
    for w in R["C"]: farbe.setdefault(w, BL)

    def faerben(m):
        tag = m.group(0); ws = [int(w) for w in m.group(1).split()]
        col = next((farbe[w] for w in ws if w in farbe), None)
        if not col: return tag
        return tag.replace("<polyline", f'<polyline style="stroke:{col};stroke-opacity:0.6;stroke-width:{H / 14:.1f}"', 1) if tag.startswith("<polyline") \
            else tag.replace(" data-w=", f' style="stroke:{col};stroke-opacity:0.6;stroke-width:{H / 14:.1f}" data-w=', 1)
    s = re.sub(r'<(?:polyline|path|line)\b[^>]*?data-w="([\d ]+)"[^>]*>', faerben, s)
    s = re.sub(r'<g class="befund">.*?</g>', "", s, flags=re.S)
    s = re.sub(r'viewBox="[^"]*"', f'viewBox="{x - H:.1f} {y - H:.1f} {2 * H:.1f} {2 * H:.1f}"', s, count=1)
    for _ in range(2): s = re.sub(r'(<svg[^>]*?)\s(width|height)="[^"]*"', r"\1", s, count=1)
    s = s.replace("<svg ", f'<svg width="{px}" height="{px}" ', 1)
    s = s.replace("</svg>", f'<circle cx="{x}" cy="{y}" r="{H / 9:.1f}" fill="none" stroke="{VI}" stroke-width="{H / 70:.2f}" '
                            f'stroke-dasharray="{H / 30:.1f} {H / 50:.1f}"/></svg>')
    ringe = ""
    for n, col in ((R["wp"], VI), (R["wo"], BL if R["wp"] else VI)):
        if n and kpos and n in kpos:
            X, Y = kpos[n]; ringe += f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="{H / 16:.1f}" fill="none" stroke="{col}" stroke-width="{H / 45:.2f}"/>'
    s = s.replace("</svg>", ringe + "</svg>")
    png = cairosvg.svg2png(bytestring=s.encode(), background_color="white")
    try:                                                     # Palette statt RGBA: Seite bleibt klein
        from PIL import Image
        im = Image.open(io.BytesIO(png)).convert("RGB").quantize(colors=48); buf = io.BytesIO(); im.save(buf, "PNG", optimize=True); png = buf.getvalue()
    except ImportError: pass
    return base64.b64encode(png).decode()


class OSM:
    def __init__(self, pfad):
        D = json.load(gzip.open(pfad) if pfad.endswith(".gz") else open(pfad))
        E = D["elements"] if isinstance(D, dict) else D
        self.W, self.T, self.G, self.NT, self.NK = {}, {}, {}, {}, {}
        for e in E:
            if e["type"] == "way":
                ns, g = e.get("nodes", []), e.get("geometry", [])
                self.W[e["id"]] = ns; self.T[e["id"]] = e.get("tags", {})
                self.G[e["id"]] = [(p["lat"], p["lon"]) if p else None for p in g]
                for n, p in zip(ns, g):
                    if p: self.NK[n] = (p["lat"], p["lon"])
            elif e["type"] == "node":
                self.NT[e["id"]] = e.get("tags", {})
                if "lat" in e: self.NK[e["id"]] = (e["lat"], e["lon"])
        self.an = {}
        for w, ns in self.W.items():
            for n in ns: self.an.setdefault(n, []).append(w)
        self.bbox = {w: (min(p[0] for p in g if p), max(p[0] for p in g if p), min(p[1] for p in g if p), max(p[1] for p in g if p))
                     for w, g in self.G.items() if any(g)}

    def mitte(self, R, hinweis=None):
        """Mittelpunkt: Weiche (OSM), sonst nächstes Punktpaar zwischen A und B (liegt es > 150 m auseinander: der gezeichnete
        OSM-Knoten nächst der Stelle, `hinweis`), sonst Mitte von A."""
        for n in (R["wo"], R["wp"]):
            if n and n in self.NK: return self.NK[n]
        pa = [p for w in R["A"] for p in self.G.get(w, []) if p]
        pb = [p for w in R["B"] for p in self.G.get(w, []) if p]
        if pa and pb:
            c = math.cos(math.radians(pa[0][0]))
            d = lambda p, q: ((p[0] - q[0]) * 110540) ** 2 + ((p[1] - q[1]) * 111320 * c) ** 2
            p, q = min(((p, q) for p in pa[::max(1, len(pa) // 60)] for q in pb[::max(1, len(pb) // 60)]), key=lambda t: d(*t))
            self.paar = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, math.sqrt(d(p, q)))
            if d(p, q) > 150 ** 2 and hinweis: return hinweis
            return ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if pa: return pa[len(pa) // 2]
        return None

    def svg(self, R, m, halb=150.0, px=420, dreh=0.0):
        lat0, lon0 = m; c = math.cos(math.radians(lat0)); cs, sn = math.cos(dreh), math.sin(dreh)
        def xy(p):
            X, Y = (p[1] - lon0) * 111320 * c, -(p[0] - lat0) * 110540
            return (X * cs - Y * sn, X * sn + Y * cs)
        dl, do = halb * 1.5 / 110540, halb * 1.5 / (111320 * c)
        sk = px / (2 * halb); f = lambda v: f"{(v + halb) * sk:.1f}"
        farbe = {}
        for w in R["A"]: farbe[w] = VI
        for w in R["B"]: farbe.setdefault(w, OR)
        for w in R["C"]: farbe.setdefault(w, BL)
        grau, bunt, kn = [], [], set()
        for w, (a, b, cc, d) in self.bbox.items():
            if b < lat0 - dl or a > lat0 + dl or d < lon0 - do or cc > lon0 + do: continue
            t = self.T[w]
            if t.get("railway") not in ("rail", "narrow_gauge", "light_rail", "subway", "tram", "funicular"): continue
            pts = " ".join(f"{f(X)},{f(Y)}" for X, Y in (xy(p) for p in self.G[w] if p))
            haupt = t.get("service") is None
            if w in farbe:
                bunt.append(f'<polyline points="{pts}" fill="none" stroke="{farbe[w]}" stroke-width="4" stroke-linecap="round" stroke-opacity="0.85"/>')
            else:
                grau.append(f'<polyline points="{pts}" fill="none" stroke="{"#7a8a80" if haupt else "#b9c4be"}" stroke-width="{2 if haupt else 1.3}"/>')
            for n in self.W[w]:
                if halb <= 300 and self.NT.get(n, {}).get("railway") == "switch" and n in self.NK: kn.add(n)
        punkte = []
        for n in kn:
            X, Y = xy(self.NK[n])
            if abs(X) < halb and abs(Y) < halb: punkte.append(f'<circle cx="{f(X)}" cy="{f(Y)}" r="2.2" fill="#14201a"/>')
        ringe = []
        for n, col in ((R["wp"], VI), (R["wo"], BL if R["wp"] else VI)):
            if n and n in self.NK:
                X, Y = xy(self.NK[n]); ringe.append(f'<circle cx="{f(X)}" cy="{f(Y)}" r="11" fill="none" stroke="{col}" stroke-width="2.5"/>')
        if not ringe:
            ringe.append(f'<circle cx="{f(0)}" cy="{f(0)}" r="16" fill="none" stroke="{VI}" stroke-width="2" stroke-dasharray="5 3"/>')
        mm = 50 if halb <= 300 else 500
        mass = f'<g font-family="sans-serif" font-size="11" fill="#5b6b62"><line x1="10" y1="{px - 12}" x2="{10 + mm * sk:.1f}" y2="{px - 12}" stroke="#5b6b62" stroke-width="2"/><text x="10" y="{px - 17}">{mm} m</text></g>' + nordpfeil(px, dreh)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {px} {px}" width="{px}" height="{px}">'
                f'<rect width="{px}" height="{px}" fill="#fff"/>' + "".join(grau + bunt + punkte + ringe) + mass + "</svg>")


def nordpfeil(px, dreh):
    cx, cy = px - 22, 24; dx, dy = 12 * math.sin(dreh), -12 * math.cos(dreh)
    return (f'<g stroke="#5b6b62" fill="#5b6b62" font-family="sans-serif" font-size="11"><line x1="{cx - dx:.1f}" y1="{cy - dy:.1f}" '
            f'x2="{cx + dx:.1f}" y2="{cy + dy:.1f}" stroke-width="2"/><circle cx="{cx + dx:.1f}" cy="{cy + dy:.1f}" r="3"/>'
            f'<text x="{cx + 1.6 * dx - 4:.1f}" y="{cy + 1.6 * dy + 4:.1f}" stroke="none">N</text></g>')


def _plan_richtung(linien, x, y, ws):
    """Richtung (rad, y nach unten) des nächsten gezeichneten Stücks eines der Ways ws bei (x, y), Abstand, Stückmitte."""
    best = None
    for l in linien:
        if not l["ways"] & set(ws): continue
        P = l["pts"]
        for (a, b), (c, d) in zip(P, P[1:]):
            L = math.hypot(c - a, d - b)
            if L < 1: continue
            t = max(0, min(1, ((x - a) * (c - a) + (y - b) * (d - b)) / L / L)); D = math.hypot(a + t * (c - a) - x, b + t * (d - b) - y)
            if best is None or D < best[1]: best = (math.atan2(d - b, c - a), D, ((a + c) / 2, (b + d) / 2))
    return best


def _osm_richtung(O, m, ws):
    lat0, lon0 = m; c = math.cos(math.radians(lat0)); best = None
    xy = lambda p: ((p[1] - lon0) * 111320 * c, -(p[0] - lat0) * 110540)
    for w in ws:
        P = [xy(p) for p in O.G.get(w, []) if p]
        for (a, b), (cc, d) in zip(P, P[1:]):
            L = math.hypot(cc - a, d - b)
            if L < 0.5: continue
            t = max(0, min(1, (-a * (cc - a) - b * (d - b)) / L / L)); D = math.hypot(a + t * (cc - a), b + t * (d - b))
            if best is None or D < best[1]: best = (math.atan2(d - b, cc - a), D, ((a + cc) / 2, (b + d) / 2))
    return best


def drehung_knoten(kpos, x, y, O, m, r=250.0):
    """Drehung aus den gezeichneten OSM-Knoten (Ellipsen der ID-Schicht) um die Stelle: beste Drehung ohne Spiegelung."""
    lat0, lon0 = m; c = math.cos(math.radians(lat0)); P = []
    for n, (X, Y) in kpos.items():
        if math.hypot(X - x, Y - y) > r or n not in O.NK: continue
        la, lo = O.NK[n]; P.append(((X, Y), ((lo - lon0) * 111320 * c, -(la - lat0) * 110540)))
    if len(P) < 3: return None
    mp = [sum(p[0][i] for p in P) / len(P) for i in (0, 1)]; mo = [sum(p[1][i] for p in P) / len(P) for i in (0, 1)]
    sd = sc = 0.0
    for (a, b), (u, v) in P:
        a -= mp[0]; b -= mp[1]; u -= mo[0]; v -= mo[1]
        sd += u * a + v * b; sc += u * b - v * a
    return math.atan2(sc, sd) if math.hypot(sd, sc) > 1e-6 else None


def drehung(linien, x, y, R, O, m):
    """OSM-Ausschnitt so drehen, dass das violette Gleis wie im Plan liegt; die 180°-Wahl nach der Lage des
    orangen/blauen Gleises (sonst des violetten Stücks) relativ zur Mitte."""
    pa, oa = _plan_richtung(linien, x, y, R["A"]), _osm_richtung(O, m, R["A"])
    if not pa or not oa: return 0.0
    th = pa[0] - oa[0]
    ref = R["B"] or R["C"]
    pb, ob = (_plan_richtung(linien, x, y, ref), _osm_richtung(O, m, ref)) if ref else (pa, oa)
    if not pb or not ob: pb, ob = pa, oa
    vp = (pb[2][0] - x, pb[2][1] - y); vo = ob[2]
    def fehler(t):
        rx, ry = vo[0] * math.cos(t) - vo[1] * math.sin(t), vo[0] * math.sin(t) + vo[1] * math.cos(t)
        return -(rx * vp[0] + ry * vp[1])
    return min((th, th + math.pi), key=fehler)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plaene", required=True); ap.add_argument("--ids", required=True)
    ap.add_argument("--osm", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--weg", help="früherer id_topologie-Ordner: Stellen, die neu wegfallen, als Stichprobe dazu")
    ap.add_argument("--stichprobe", type=int, default=10); ap.add_argument("--praefix", default="h")
    a = ap.parse_args()
    O = OSM(a.osm); probe = []; k = 0
    def befunde(ordner):
        for f in sorted(glob.glob(os.path.join(ordner, "*.json"))):
            d = json.load(open(f))
            for b in d["befunde"]:
                if b["regel"].startswith("HT"): yield d["plan"], b
    neu = list(befunde(a.ids)); quellen = [(pl, b, True) for pl, b in neu]
    if a.weg:
        da = {(pl, b["regel"], b["x"], b["y"]) for pl, b in neu}
        weg = [(pl, b, False) for pl, b in befunde(a.weg) if (pl, b["regel"], b["x"], b["y"]) not in da]
        schritt = max(1, len(weg) // max(1, a.stichprobe)); quellen += weg[::schritt][:a.stichprobe]
        print(len(weg), "fallen weg, Stichprobe", min(a.stichprobe, len(weg[::schritt])))
    nach_plan = collections.defaultdict(list)
    for pl, b, gem in quellen: nach_plan[pl].append((b, gem))
    for plan in sorted(nach_plan):
        svgp = os.path.join(a.plaene, plan + ".svg")
        if not os.path.exists(svgp): continue
        svg = open(svgp).read(); linien, knoten = OI.lesen(svg); kpos = {k["n"]: (k["x"], k["y"]) for k in knoten}
        for b, gem in nach_plan[plan]:
            k += 1; R = rollen(b)
            if b["regel"] == "HT1" and R["wo"]:
                ws = sorted(set(O.an.get(R["wo"], []))); R["A"], R["B"], R["C"] = ws[:1], ws[1:2], ws[2:]
            O.paar = None
            nah = sorted((math.hypot(X - b["x"], Y - b["y"]), n) for n, (X, Y) in kpos.items() if n in O.NK)
            m = O.mitte(R, O.NK[nah[0][1]] if nah and nah[0][0] < 60 else None); dreh = 0.0
            if m:
                dreh = drehung_knoten(kpos, b["x"], b["y"], O, m)
                if dreh is None: dreh = drehung(linien, b["x"], b["y"], R, O, m)
            e = dict(id=f"{a.praefix}{k:03d}", art="Fahrwege gegen OSM", plan=plan, regel=b["regel"], text=b["text"], satz=R["satz"],
                     x=b["x"], y=b["y"], ways=b.get("ways", []), weichen=b.get("weichen", []), gemeldet=gem,
                     rollen={x: R[x] for x in ("A", "B", "C", "wp", "wo")})
            e["bild"] = plan_png(svg, b["x"], b["y"], 60, R, kpos); e["bild_weit"] = plan_png(svg, b["x"], b["y"], 200, R, kpos)
            if m:
                e["osm"] = O.svg(R, m, 120, dreh=dreh); e["osm_weit"] = O.svg(R, m, 450, dreh=dreh)
                if O.paar and O.paar[2] > 150:
                    e["osm_weit"] = O.svg(R, O.paar[:2], max(450.0, O.paar[2] * 0.7), dreh=dreh)
                e["start_weit"] = not any(f'stroke="{c}" stroke-width="4"' in e["osm"] for c in (VI, OR, BL))
                e["osm_link"] = f"https://www.openstreetmap.org/#map=19/{m[0]:.6f}/{m[1]:.6f}&layers=O"
            probe.append(e)
    json.dump(probe, open(a.out, "w"), ensure_ascii=False)
    print(len(probe), "HT-Stellen,", sum(1 for e in probe if "osm" in e), "mit OSM-Ausschnitt →", a.out)


if __name__ == "__main__":
    main()

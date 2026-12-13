"""SK1 belastbar (Daniel 13.12.2026 20:18, nach «Bastelkurs»): Skelett + Blöcke ohne Handarbeit.

Alles aus OSM über das Skelett von schnitte.py (Blöcke nach Ruhe):
  Block    – Mitte = Mittel der Weichen/Kreuzungen; Achse = Hauptrichtung der Hauptgleise im Block (Längen-gewichtet, Winkel verdoppelt);
             Länge = Stauchung der Ausdehnung längs der Achse (c0 + c1·km^p, wie Pilot); Gleiszahl = Gleise quer durch die Mitte
  Port     – je Bündel von Ketten, die den Block zum selben Ziel verlassen: Seite L/R = Lage der letzten Weiche längs der Achse,
             Lage oben/mitte/unten = Richtung, in der das Gleis den Block verlässt (quer zur Achse > 20° → oben/unten),
             Reihenfolge auf einer Seite = Querlage in OSM; Gleiszahl = Zahl der Ketten im Bündel
  Lage     – Geografie, ein Massstab f (px/m) für alles: der kleinste, bei dem kein Block einen anderen berührt und jedes
             Strangstück zwischen zwei Ports mindestens G_MIN lang ist. Keine Drehung des Bilds, keine Lage von Hand.
  Strang   – Port → gerades Stück im Abgangswinkel → gerade Linie → gerades Stück → Port; Halte, Strangwechsel, Planrand als Punkte.
Varianten: Abgang nur 0° | 0°/±30° | 0°/±30°/±45° (nur Ports oben/unten). Gezählt je Variante: Ecken > 10°, S-Knicke (zwei
gegenläufige Ecken in einem Strang), Rückwärts (Strang dreht > 100° gegen den Abgang = Linie läuft hinter den Block zurück).

  python3 konzept/osm_test.py <skelett.pkl> <aus-ordner> <name>
"""
import collections, json, math, os, pickle, sys

PKL, AUS, NAME = sys.argv[1:4]; os.makedirs(AUS, exist_ok=True)
D = pickle.load(open(PKL, "rb"))
P, KET, TYP = D["P"], D["ketten"], D["typ"]
BLK = {g: set(ns) for g, ns in D["bloecke"].items()}
von = {n: g for g, ns in BLK.items() for n in ns}
SW = set(D["strangwechsel"])
G_MIN, STUB, DS, ECKE = 40.0, 16.0, 12.0, 10.0
C0, C1, PEXP = 60.0, 90.0, 0.75
px = lambda m: C0 + C1 * (m / 1000.0) ** PEXP
kern = lambda n: TYP.get(n) in ("weiche", "kreuzung")


# ------------------------------------------------------------ Blöcke: Mitte, Achse, Länge, Gleiszahl
def abgang_geo(k, n, l=100.0):
    q = [P[m] for m in (k["nodes"] if k["a"] == n else k["nodes"][::-1])]
    acc = 0.0
    for a, b in zip(q, q[1:]):
        acc += math.dist(a, b)
        if acc >= l: return (b[0] - q[0][0], b[1] - q[0][1])
    return (q[-1][0] - q[0][0], q[-1][1] - q[0][1])
def achse(g):
    """Achse aus den Richtungen, in denen die Gleise den Block verlassen (~250 m nach der letzten Weiche), Winkel verdoppelt:
    eine durchgehende Linie zählt mit beiden Enden gleich; gewichtet mit Gleiszahl, Hauptgleise doppelt."""
    sx = sy = 0.0
    for k in KET:
        ia, ib = von.get(k["a"]) == g, von.get(k["b"]) == g
        if ia == ib: continue
        n = k["a"] if ia else k["b"]
        d = abgang_geo(k, n); L = math.hypot(*d)
        if not L: continue
        w = 2 * math.atan2(d[1], d[0]); gew = 2.0 if k["haupt"] else 1.0
        sx += gew * math.cos(w); sy += gew * math.sin(w)
    if sx == sy == 0:
        for k in KET:
            if k["haupt"] and von.get(k["a"]) == g and von.get(k["b"]) == g:
                q = [P[n] for n in k["nodes"]]
                for a, b in zip(q, q[1:]):
                    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
                    if L: w = 2 * math.atan2(dy, dx); sx += L * math.cos(w); sy += L * math.sin(w)
    return math.atan2(sy, sx) / 2
INFO = {}
for g, ns in BLK.items():
    kk = [P[n] for n in ns if kern(n)] or [P[n] for n in ns]
    c = (sum(p[0] for p in kk) / len(kk), sum(p[1] for p in kk) / len(kk))
    th = achse(g); u = (math.cos(th), math.sin(th))
    if u[0] < -1e-9 or (abs(u[0]) < 1e-9 and u[1] < 0): th += math.pi; u = (-u[0], -u[1])   # Achse zeigt nach Osten
    s = [((p[0] - c[0]) * u[0] + (p[1] - c[1]) * u[1]) for p in (P[n] for n in ns)]
    sk = [((p[0] - c[0]) * u[0] + (p[1] - c[1]) * u[1]) for p in (P[n] for n in ns if kern(n))] or s
    ausd = max(s) - min(s)
    # Gleiszahl: Ketten im Block, die die Querlinie durch die Mitte kreuzen
    quer = 0
    for k in KET:
        if von.get(k["a"]) != g or von.get(k["b"]) != g: continue
        ss = [((P[n][0] - c[0]) * u[0] + (P[n][1] - c[1]) * u[1]) for n in k["nodes"]]
        if min(ss) <= 0 <= max(ss): quer += 1
    INFO[g] = dict(c=c, th=th, u=u, v=(-u[1], u[0]), L=max(70.0, px(ausd)), gleise=max(2, min(8, quer)), name=D["name"].get(g) or D["art"][g],
                   art=D["art"][g], mitte_s=(max(sk) + min(sk)) / 2, halb=(max(sk) - min(sk)) / 2)


# ------------------------------------------------------------ Stränge und Ports
def endpunkt(n):
    if n in von: return ("B", von[n])
    if n in SW: return ("W", n)
    return ("R", n)                                        # Planrand, Lücke, Prellbock ausserhalb
BUENDEL = collections.defaultdict(list)
for i, k in enumerate(KET):
    ea, eb = endpunkt(k["a"]), endpunkt(k["b"])
    if ea == eb and ea[0] == "B": continue
    BUENDEL[tuple(sorted([ea, eb], key=str))].append(i)
PORTS = collections.defaultdict(list)                     # g → [port]
STR = []
for key, idx in BUENDEL.items():
    enden = []
    for e in key:
        if e[0] == "B":
            g = e[1]; I = INFO[g]
            ns = [KET[i]["a"] if von.get(KET[i]["a"]) == g else KET[i]["b"] for i in idx]
            pos = (sum(P[n][0] for n in ns) / len(ns), sum(P[n][1] for n in ns) / len(ns))
            # Seite = wo das Gleis den Block verlässt: erster Kettenpunkt ausserhalb der Weichenspanne (+60 m), sonst Lage der letzten Weiche
            d = []; s_aus = []
            for i, n in zip(idx, ns):
                q = [P[m] for m in (KET[i]["nodes"] if KET[i]["a"] == n else KET[i]["nodes"][::-1])]
                ss = [(x[0] - I["c"][0]) * I["u"][0] + (x[1] - I["c"][1]) * I["u"][1] - I["mitte_s"] for x in q]
                j = next((j for j, v in enumerate(ss) if abs(v) > I["halb"] + 60), None)
                if j is None:                     # Gleis verlässt den Block quer (oben/unten): Seite nach der Richtung, in die es geht
                    dd = abgang_geo(KET[i], n, 300.0); al_ = dd[0] * I["u"][0] + dd[1] * I["u"][1]
                    s_aus.append(math.copysign(I["halb"] + 1, al_)); d.append(dd); continue
                s_aus.append(ss[j]); j0 = max(0, j - 1)
                k_ = dict(KET[i], a=None); qq = q[j0:]
                acc = 0.0; e = qq[-1]
                for a_, b_ in zip(qq, qq[1:]):
                    acc += math.dist(a_, b_)
                    if acc >= 100: e = b_; break
                d.append((e[0] - qq[0][0], e[1] - qq[0][1]))
            d = (sum(x[0] for x in d), sum(x[1] for x in d))
            s = sum(s_aus) / len(s_aus)
            t = (pos[0] - I["c"][0]) * I["v"][0] + (pos[1] - I["c"][1]) * I["v"][1]
            al = d[0] * I["u"][0] + d[1] * I["u"][1]; cr = d[0] * I["v"][0] + d[1] * I["v"][1]
            seite = "R" if s > 0 else "L"
            aussen = al if seite == "R" else -al
            phi = math.degrees(math.atan2(cr, max(aussen, 1e-9)))
            lage = "mitte" if abs(phi) < 20 and aussen > 0 else ("oben" if cr > 0 else "unten")
            p = dict(g=g, seite=seite, lage=lage, t=t, phi=round(phi), gl=len(idx), ziel=None, rueck=aussen <= 0)
            PORTS[g].append(p); enden.append(("B", g, p))
        else:
            n = e[1]; enden.append((e[0], n, None))
    # Halte ohne Weiche, die an dieser Kette liegen (≤ 150 m), in Kettenreihenfolge von a nach b
    k0 = KET[idx[0]]; q0 = [P[m] for m in k0["nodes"]]
    if str(endpunkt(k0["a"])) != str(enden[0][:2]) and enden[0][0] == "B" and von.get(k0["a"]) != enden[0][1]: q0 = q0[::-1]
    elif enden[0][0] != "B" and k0["a"] != enden[0][1]: q0 = q0[::-1]
    hz = []
    for h_ in D["halte"]:
        dd = [(math.dist(h_["p"], x), j) for j, x in enumerate(q0)]
        dmin, j = min(dd)
        if dmin <= 150: hz.append((j, tuple(h_["p"]), h_["name"]))
    STR.append(dict(a=enden[0], b=enden[1], gl=len(idx), laenge=max(KET[i]["laenge"] for i in idx), halte=[(p_, nm) for j, p_, nm in sorted(hz)]))
for g, pp in PORTS.items():                                # Querlage je Seite: mitte-Ports in die Mitte, oben/unten nach t geordnet
    I = INFO[g]; hb = (I["gleise"] - 1) * DS / 2
    for sd in ("L", "R"):
        q = sorted([p for p in pp if p["seite"] == sd], key=lambda p: -p["t"])
        n = len(q)
        for i, p in enumerate(q):
            p["y"] = hb - (2 * hb) * (i / (n - 1)) if n > 1 else 0.0            # lokal: +y = oben (Nord-Seite der Achse); grösstes t zuoberst
            if p["lage"] == "mitte" and n == 1: p["y"] = 0.0


# ------------------------------------------------------------ Zeichnen bei Massstab f
def lokal(g, x, y, f):
    I = INFO[g]; cx, cy = I["c"][0] * f, I["c"][1] * f
    cx += I["mitte_s"] * f * I["u"][0]; cy += I["mitte_s"] * f * I["u"][1]
    return (cx + x * I["u"][0] + y * I["v"][0], cy + x * I["u"][1] + y * I["v"][1])
def port_pos(p, f):
    I = INFO[p["g"]]; x = I["L"] / 2 * (1 if p["seite"] == "R" else -1)
    return lokal(p["g"], x, p["y"], f)
def port_dir(p, w):
    """Abgangsrichtung (Bogenmass, Weltkoordinaten y nach Norden) für erlaubten Winkel w in Grad."""
    I = INFO[p["g"]]; basis = I["th"] + (0 if p["seite"] == "R" else math.pi)
    if p["lage"] == "mitte" or w == 0: return basis
    sgn = 1 if (p["lage"] == "oben") == (p["seite"] == "R") else -1
    return basis + sgn * math.radians(w)
def punkt(e, f):
    if e[0] == "B": return port_pos(e[2], f)
    return (P[e[1]][0] * f, P[e[1]][1] * f)
def pfad(st, f, winkel):
    pts = []; enden = []
    for e in (st["a"], st["b"]):
        if e[0] == "B":
            q = port_pos(e[2], f); enden.append((q, e[2]))
        else: enden.append((punkt(e, f), None))
    (qa, pa), (qb, pb) = enden
    def stub(q, p, ziel):
        best = None
        for w in winkel:
            a = port_dir(p, w)
            z = math.atan2(ziel[1] - q[1], ziel[0] - q[0])
            d = abs((z - a + math.pi) % (2 * math.pi) - math.pi)
            if best is None or d < best[0]: best = (d, a)
        a = best[1]; return (q[0] + STUB * math.cos(a), q[1] + STUB * math.sin(a))
    hz = [(x * f, y * f) for (x, y), nm in st.get("halte", [])]
    sa = stub(qa, pa, hz[0] if hz else qb) if pa else None; sb = stub(qb, pb, hz[-1] if hz else qa) if pb else None
    pts = [qa] + ([sa] if sa else []) + hz + ([sb] if sb else []) + [qb]
    return pts
def drehungen(pts):
    t = []
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u = math.atan2(b[1] - a[1], b[0] - a[0]); v = math.atan2(c[1] - b[1], c[0] - b[0])
        t.append(math.degrees((v - u + math.pi) % (2 * math.pi) - math.pi))
    return t


def rechteck(g, f, rand=6):
    I = INFO[g]; h = (I["gleise"] - 1) * DS / 2 + rand; L = I["L"] / 2 + rand
    return [lokal(g, x, y, f) for x, y in ((-L, -h), (L, -h), (L, h), (-L, h))]
def ueberlapp(A, B):
    for poly in (A, B):
        for i in range(4):
            a, b = poly[i], poly[(i + 1) % 4]; n = (b[1] - a[1], a[0] - b[0])
            pa = [n[0] * p[0] + n[1] * p[1] for p in A]; pb = [n[0] * p[0] + n[1] * p[1] for p in B]
            if max(pa) < min(pb) or max(pb) < min(pa): return False
    return True
def konflikte(f, winkel=(0,)):
    out = []
    gs = list(INFO)
    R_ = {g: rechteck(g, f) for g in gs}
    for i, a in enumerate(gs):
        for b in gs[i + 1:]:
            if ueberlapp(R_[a], R_[b]): out.append(("Blöcke berühren sich", INFO[a]["name"], INFO[b]["name"]))
    for st in STR:
        if st["a"][0] == "B" and st["b"][0] == "B":
            q = pfad(st, f, winkel)
            mitte = math.dist(q[1], q[-2])
            if mitte < G_MIN: out.append(("Strang zu kurz", INFO[st["a"][1]]["name"], INFO[st["b"][1]]["name"]))
    return out
f = 0.02
while konflikte(f) and f < 1.0: f *= 1.08
F = round(f, 4)


def zeichnen(winkel, titel):
    els = []; bb = [1e9, 1e9, -1e9, -1e9]
    T = lambda p: (p[0], -p[1])
    def bbx(*pp):
        for x, y in pp: bb[0] = min(bb[0], x); bb[1] = min(bb[1], y); bb[2] = max(bb[2], x); bb[3] = max(bb[3], y)
    def linie(pp, farbe, w, dash=None):
        pp = [T(p) for p in pp]; bbx(*pp)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        els.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pp)}" fill="none" stroke="{farbe}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"{da}/>')
    def text(p, t, gr=11, farbe="#222", anker="middle", fett=False):
        x, y = T(p); bbx((x - 40, y - gr), (x + 40, y + 2))
        t = str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        els.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{gr}" fill="{farbe}" text-anchor="{anker}"{" font-weight=\"700\"" if fett else ""}>{t}</text>')
    stat = dict(ecken=0, s_knicke=0, rueckwaerts=0); detail = []
    for g, I in INFO.items():
        R_ = rechteck(g, F)
        pp = [T(p) for p in R_]; bbx(*pp)
        els.insert(0, f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pp)}" fill="#f0a020" fill-opacity="0.14" stroke="#f0a020" stroke-width="1"/>')
        h = (I["gleise"] - 1) * DS / 2
        for j in range(I["gleise"]):
            y = -h + j * DS
            linie([lokal(g, -I["L"] / 2, y, F), lokal(g, I["L"] / 2, y, F)], "#00862f", 2.2)
        text(lokal(g, 0, h + 16, F), I["name"], 11.5, "#111", fett=True)
    for st in STR:
        q = pfad(st, F, winkel)
        dr = drehungen(q)
        e = [d for d in dr if abs(d) > ECKE]
        sk = sum(1 for a, b in zip(e, e[1:]) if a * b < 0)
        rw = sum(1 for d in dr if abs(d) > 100)
        zum_rand = "R" in (st["a"][0], st["b"][0])           # Stück bis zum Planrand: vom Ausschnitt abhängig, nicht gezählt
        if not zum_rand: stat["ecken"] += len(e); stat["s_knicke"] += sk; stat["rueckwaerts"] += rw
        nm = lambda e_: INFO[e_[1]]["name"] if e_[0] == "B" else {"W": "Strangwechsel", "R": "Rand"}[e_[0]]
        if e and not zum_rand: detail.append(dict(strang=f"{nm(st['a'])}–{nm(st['b'])}", ecken=len(e), s=sk, rueck=rw, drehung=[round(d) for d in dr]))
        farbe = "#9a9a9a" if zum_rand else ("#d11" if rw else "#00862f")
        if st["gl"] >= 2:
            for o in (-DS / 2, DS / 2):
                qq = versatz(q, o); linie(qq, farbe, 2.0)
        else: linie(q, farbe, 2.2)
    for h_ in D["halte"]:
        p = (h_["p"][0] * F, h_["p"][1] * F)
        x, y = T(p); bbx((x - 5, y - 5), (x + 5, y + 5))
        els.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#111"/>'); text((p[0], p[1] + 9), h_["name"], 10, "#333")
    pad = 30; x0, y0, x1, y1 = bb[0] - pad, bb[1] - pad - 44, bb[2] + pad, bb[3] + pad + 24
    kopf = (f'<text x="{x0 + pad:.0f}" y="{y0 + 22:.0f}" font-size="15" font-weight="700" fill="#111">{titel}</text>'
            f'<text x="{x0 + pad:.0f}" y="{y0 + 40:.0f}" font-size="11.5" fill="#555">Lage = Geografie, Massstab {F * 1000:.0f} px/km (kleinster ohne Konflikt); '
            f'Blöcke, Achsen, Ports aus OSM; rot = Strang läuft hinter den Block zurück; grau = bis Planrand, nicht gezählt</text>'
            f'<text x="{x0 + pad:.0f}" y="{y1 - 8:.0f}" font-size="13" font-weight="700" fill="#d11">Ecken &gt; {ECKE:.0f}°: {stat["ecken"]} · S-Knicke: {stat["s_knicke"]} · rückwärts: {stat["rueckwaerts"]}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} {x1 - x0:.0f} {y1 - y0:.0f}" font-family="Fira Sans, Helvetica, Arial, sans-serif">'
           f'<rect x="{x0:.0f}" y="{y0:.0f}" width="100%" height="100%" fill="#fff"/>' + "".join(els) + kopf + "</svg>")
    return svg, stat, detail
def versatz(pts, o):
    out = []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1; n = (-dy / L, dx / L)
        if 0 < i < len(pts) - 1:
            d1 = (p[0] - a[0], p[1] - a[1]); d2 = (b[0] - p[0], b[1] - p[1]); l1, l2 = math.hypot(*d1) or 1, math.hypot(*d2) or 1
            n1 = (-d1[1] / l1, d1[0] / l1); n2 = (-d2[1] / l2, d2[0] / l2)
            m = (n1[0] + n2[0], n1[1] + n2[1]); lm = math.hypot(*m) or 1; m = (m[0] / lm, m[1] / lm)
            k = n1[0] * m[0] + n1[1] * m[1]; n = (m[0] / k, m[1] / k) if k > 0.3 else n1
        out.append((p[0] + n[0] * o, p[1] + n[1] * o))
    return out


erg = dict(region=NAME, massstab_px_km=round(F * 1000), bloecke={}, varianten={})
for g, I in INFO.items():
    erg["bloecke"][I["name"]] = dict(achse_grad=round(math.degrees(I["th"])), laenge_px=round(I["L"]), gleise=I["gleise"],
                                     ports=[dict(seite=p["seite"], lage=p["lage"], gleise=p["gl"], winkel_osm=p["phi"], rueckwaerts_in_osm=p["rueck"],
                                                 ziel=next((INFO[e[1]]["name"] if e[0] == "B" else {"W": "Strangwechsel", "R": "Rand"}[e[0]])
                                                           for st in STR for a_, b_ in ((st["a"], st["b"]), (st["b"], st["a"])) if a_[0] == "B" and a_[2] is p for e in [b_]))
                                            for p in sorted(PORTS[g], key=lambda p: (p["seite"], -p["t"]))])
for w, k in (((0,), "0"), ((0, 30), "0_30"), ((0, 30, 45), "0_30_45")):
    svg, stat, det = zeichnen(w, f"{NAME} · aus OSM · Abgang {'nur 0°' if k == '0' else ' / '.join(['0°'] + [f'±{x}°' for x in w[1:]])}")
    open(os.path.join(AUS, f"{NAME}_{k}.svg"), "w").write(svg)
    erg["varianten"][k] = dict(stat, stränge=det)
json.dump(erg, open(os.path.join(AUS, f"{NAME}_osm_test.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in erg.items() if k != "bloecke"}, ensure_ascii=False)[:1500])
for nm, b in erg["bloecke"].items(): print(nm, b["achse_grad"], [(p["seite"], p["lage"], p["gleise"], p["ziel"], p["winkel_osm"]) for p in b["ports"]])

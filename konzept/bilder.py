"""SK1 (3): Konzepttest von Hand – Netzskelett + Bahnhofblöcke (Daniel 12.12.2026 21:11/21:15, schritte.json SK1).

Von Hand heisst: Lage der Punkte, Blöcke und Ports stehen unten als Zahlen (kein Löser, kein Kern-Code). Gezeigt wird das Verfahren:
  1 Skelett allein    – durchgehende Ein-/Doppelspur, Bahnhöfe als Punkte, gleicher Abstand S zwischen Haltepunkten
  2 Blöcke eingesetzt – jeder Bahnhof als gerader Block (vereinfacht von Hand: Gleiszahl, Perrons, Anschlussseiten wie OSM);
                         rot = zu wenig Platz (Blockende näher als G_MIN am nächsten Element)
  3 Verschieben       – je Konflikt eine Naht quer durch das ruhige Stück; alles jenseits der Naht rückt um Δ («Raum einfügen»).
                         Ein Block, den die Naht träfe, bleibt ganz auf der Seite seiner Mitte (die Naht weicht ihm aus).
                         Stränge, die die Naht schräg kreuzen, kippen (Winkel im Strang frei, REGELN 4.12, Daniel 23.11.) – kein Knick.
  4 Abgangswinkel     – ein Port verlässt den Block nach der letzten Weiche in 0° (Durchgangsgleise) oder, wenn er oben/unten am
                         Block liegt, in 0°, ±30° oder ±45° zur eigenen Seite; gezählt: Ecken und S-Knicke im ganzen Bild.
Strang = Port → gerades Stück (STUB) im Abgangswinkel → gerade Linie → gerades Stück → Port; Doppelspur mit gleichem Querabstand.

  python3 konzept/bilder.py <aus-ordner>
"""
import json, math, os, sys

AUS = sys.argv[1]; os.makedirs(AUS, exist_ok=True)
GR, SW, ROT, BL, OR = "#00862f", "#111", "#d11", "#3557c9", "#f0a020"
S = 170.0          # Abstand zweier Haltepunkte im Skelett (px)
G_MIN = 56.0       # ruhiges Stück zwischen Blockende und nächstem Element (Daniel 10.12.: erkennbarer Streckenabschnitt)
DS = 14.0          # Querabstand der Doppelspur (= Gleisabstand im Block)
STUB = 18.0        # gerades Stück nach der letzten Weiche


# ------------------------------------------------------------------ Blöcke (lokal: x längs Achse, y nach unten, Mitte 0/0)
# Port: (x, y, Seite L/R, Lage mitte/oben/unten, Gleise)
def B_(name, L, g, d=(), p=(), ports=None): return dict(name=name, L=L, g=list(g), d=list(d), p=list(p), ports=ports or {})
def blk_baden():
    return B_("Baden", 150, [(-75, -7, 75, -7, "h"), (-75, 7, 75, 7, "h"), (-55, 21, 50, 21, "h")], [(-69, 7, -55, 21), (50, 21, 64, 7)],
              [(-35, 55, 0), (-35, 55, 28)], {"← Turgi": (-75, 0, "L", "mitte", 2), "Wettingen": (75, 0, "R", "mitte", 2)})
def blk_wettingen():
    return B_("Wettingen", 270,
              [(-135, -7, 135, -7, "h"), (-135, 7, 135, 7, "h"), (-110, 21, 110, 21, "h"), (-100, 35, 80, 35, "h"), (-70, -21, 60, -21, "n"),
               (100, -21, 135, -21, "h")],
              [(-124, 7, -110, 21), (-114, 21, -100, 35), (-84, -7, -70, -21), (110, 21, 124, 7), (80, 35, 94, 21), (60, -21, 74, -7), (86, -7, 100, -21)],
              [(-60, 40, 0), (-60, 50, 28)],
              {"Baden": (-135, 0, "L", "mitte", 2), "Baden Oberstadt": (-100, 35, "L", "unten", 1), "Neuenhof": (135, 0, "R", "mitte", 2),
               "Würenlos": (135, -21, "R", "oben", 1)})
def blk_killwangen():
    return B_("Killwangen-Spreitenbach", 300,
              [(-150, -7, 150, -7, "h"), (-150, 7, 150, 7, "h"), (-125, 21, 130, 21, "h"), (-150, 35, 130, 35, "h"), (-150, -21, -100, -21, "h"),
               (-100, 49, 120, 49, "n"), (-80, 63, 100, 63, "n")],
              [(-139, 7, -125, 21), (-136, 21, -122, 35), (-100, -21, -86, -7), (130, 21, 144, 7), (130, 35, 144, 21), (-110, 35, -96, 49),
               (-96, 49, -82, 63), (120, 49, 134, 35)],
              [(20, 60, 0), (20, 60, 28)],
              {"Neuenhof": (-150, 0, "L", "mitte", 2), "Würenlos": (-150, -21, "L", "oben", 1), "Langacher (Spw)": (-150, 42, "L", "unten", 2),
               "Dietikon →": (150, 0, "R", "mitte", 2)})
def blk_wuerenlos():
    # Linie nach Killwangen zweigt am Westkopf (Seite Wettingen) aus Gl. 2 ab – wie OSM
    return B_("Würenlos", 120, [(-60, 0, 60, 0, "h"), (-60, 14, 40, 14, "h")], [(-45, 14, -31, 0), (26, 0, 40, 14)], [(-25, 50, 7)],
              {"Wettingen": (-60, 0, "L", "mitte", 1), "Otelfingen": (60, 0, "R", "mitte", 1), "Killwangen": (-60, 14, "L", "unten", 1)})
def blk_klein(name, ports, L=90, zwei=True):
    g = [(-L / 2, 0, L / 2, 0, "h")] + ([(-L / 2 + 14, 14, L / 2 - 14, 14, "h")] if zwei else [])
    d = [(-L / 2 + 14, 14, -L / 2 + 28, 0), (L / 2 - 14, 14, L / 2 - 28, 0)] if zwei else []
    return B_(name, L, g, d, [(-L / 4, L / 2, 7)] if zwei else [], ports)
def blk_konolfingen():
    # Gl. 1 Stumpf oben, 2/3 Linie 460 durch, 4 Perron, 5/6 Linie 430; 430 von Gl. 5 links unten hinaus (Thun),
    # über eine Weichenstrasse 5 → 4 → 3 → 2 rechts oben hinaus (Hasle) – wie im Bahnhofplan
    return B_("Konolfingen", 270,
              [(-135, -7, 135, -7, "h"), (-135, 7, 135, 7, "h"), (-20, -21, 70, -21, "n"), (-110, 21, 100, 21, "h"), (-95, 42, 85, 42, "h"),
               (-70, 56, 70, 56, "h"), (-120, -35, 20, -35, "n"), (-115, 70, -30, 70, "n"), (119, -21, 135, -21, "h"), (-135, 56, -109, 56, "h")],
              [(-110, 21, -96, 7), (-96, 7, -82, -7), (70, -21, 84, -7), (85, 42, 99, 28), (99, 28, 105, 21), (100, 21, 114, 7), (105, 7, 119, -7),
               (-95, 42, -81, 56), (56, 56, 70, 42), (20, -35, 34, -21), (-30, 70, -16, 56), (-109, 56, -95, 42), (105, -7, 119, -21)],
              [(-20, 70, -14), (-35, 70, 14), (-50, 90, 49)],
              {"Tägertschi": (-135, 0, "L", "mitte", 2), "Zäziwil": (135, 0, "R", "mitte", 2), "Grosshöchstetten": (135, -21, "R", "oben", 1),
               "Stalden i.E.": (-135, 56, "L", "unten", 1)})


# ------------------------------------------------------------------ Zeichnen
class Bild:
    def __init__(s, titel, unter=""):
        s.el, s.titel, s.unter, s.bb = [], titel, unter, [1e9, 1e9, -1e9, -1e9]
    def _bb(s, *pts):
        for x, y in pts: s.bb = [min(s.bb[0], x), min(s.bb[1], y), max(s.bb[2], x), max(s.bb[3], y)]
    def linie(s, pts, farbe=GR, w=2.6, dash=None, op=1, bb=True):
        if bb: s._bb(*pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        s.el.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" stroke="{farbe}" stroke-width="{w}" fill="none" '
                    f'stroke-linejoin="round" stroke-linecap="round"{da} opacity="{op}"/>')
    def text(s, x, y, t, gr=12, farbe="#222", anker="start", fett=False):
        s._bb((x - (len(t) * gr * 0.28 if anker == "middle" else 0), y - gr), (x + len(t) * gr * (0.55 if anker == "start" else 0.28), y + 2))
        fw = ' font-weight="700"' if fett else ""
        t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        s.el.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{gr}" fill="{farbe}" text-anchor="{anker}"{fw}>{t}</text>')
    def kreis(s, x, y, r, farbe="#222", voll=True):
        s._bb((x - r, y - r), (x + r, y + r))
        s.el.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{farbe if voll else "none"}" stroke="{farbe}" stroke-width="1.6"/>')
    def rect(s, x, y, w, h, farbe, op=0.12, strich=None, bb=True):
        if bb: s._bb((x, y), (x + w, y + h))
        st = f' stroke="{strich}" stroke-width="1.5" stroke-dasharray="5 3"' if strich else ""
        s.el.insert(0, f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{farbe}" fill-opacity="{op}"{st} rx="4"/>')
    def svg(s, pad=26):
        x0, y0, x1, y1 = s.bb; x0 -= pad; y0 -= pad + 40; x1 += pad; y1 += pad
        e = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        k = f'<text x="{x0 + pad:.0f}" y="{y0 + 22:.0f}" font-size="15" font-weight="700" fill="#111">{e(s.titel)}</text>'
        if s.unter: k += f'<text x="{x0 + pad:.0f}" y="{y0 + 40:.0f}" font-size="11.5" fill="#555">{e(s.unter)}</text>'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} {x1 - x0:.0f} {y1 - y0:.0f}" '
                f'font-family="Fira Sans, Helvetica, Arial, sans-serif"><rect x="{x0:.0f}" y="{y0:.0f}" width="100%" height="100%" fill="#fff"/>'
                + "".join(s.el) + k + "</svg>")


def versatz(pts, o):
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 0.5]
    out = []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1; n = (-dy / L, dx / L)
        if 0 < i < len(pts) - 1:                                   # Gehrung: gleicher Querabstand nach dem Knick (REGELN 1.15)
            d1 = (p[0] - a[0], p[1] - a[1]); d2 = (b[0] - p[0], b[1] - p[1]); l1, l2 = math.hypot(*d1) or 1, math.hypot(*d2) or 1
            n1 = (-d1[1] / l1, d1[0] / l1); n2 = (-d2[1] / l2, d2[0] / l2)
            m = (n1[0] + n2[0], n1[1] + n2[1]); lm = math.hypot(*m) or 1; m = (m[0] / lm, m[1] / lm)
            k = n1[0] * m[0] + n1[1] * m[1]; n = (m[0] / k, m[1] / k) if k > 0.3 else n1
        out.append((p[0] + n[0] * o, p[1] + n[1] * o))
    return out
def strang_zeichnen(B, pts, gleise, farbe=GR):
    if gleise == 1: B.linie(pts, farbe, 2.6)
    else:
        for o in (-DS / 2, DS / 2): B.linie(versatz(pts, o), farbe, 2.6)


def drehen(x, y, w):
    c, s_ = math.cos(math.radians(w)), math.sin(math.radians(w)); return x * c - y * s_, x * s_ + y * c
def block_zeichnen(B, blk, X, Y, rot_=False):
    w = blk.get("w", 0)
    T = lambda x, y: (X + drehen(x, y, w)[0], Y + drehen(x, y, w)[1])
    ys = [y for g in blk["g"] for y in (g[1], g[3])] + [p[2] for p in blk["p"]]
    L = blk["L"]
    if w:
        ecken_ = [T(-L / 2 - 4, min(ys) - 10), T(L / 2 + 4, min(ys) - 10), T(L / 2 + 4, max(ys) + 10), T(-L / 2 - 4, max(ys) + 10)]
        B._bb(*ecken_)
        B.el.insert(0, f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in ecken_)}" fill="{ROT if rot_ else OR}" fill-opacity="0.12"/>')
    else:
        B.rect(X - L / 2 - 4, Y + min(ys) - 10, L + 8, max(ys) - min(ys) + 20, ROT if rot_ else OR, 0.16 if rot_ else 0.12, ROT if rot_ else None)
    for x0, y0, x1, y1, t in blk["g"]: B.linie([T(x0, y0), T(x1, y1)], GR if t == "h" else SW, 2.6 if t == "h" else 1.5)
    for x0, y0, x1, y1 in blk["d"]: B.linie([T(x0, y0), T(x1, y1)], GR, 2.0)
    for x0, l, y in blk["p"]: B.linie([T(x0, y), T(x0 + l, y)], GR, 6)
    if w: B.text(X - 30, Y + 4, blk["name"], 12, "#111", "end", True)
    else: B.text(X, Y + min(ys) - 16, blk["name"], 12, "#111", "middle", True)


def port_welt(blk, X, Y, name):
    x, y, seite, lage, gl = blk["ports"][name]
    w = blk.get("w", 0); dx, dy = drehen(x, y, w)
    return (X + dx, Y + dy), seite, lage, gl, w
def abgang(port, ziel, winkel):
    """Abgangsrichtung (Grad, SVG: 0 = rechts, y nach unten), aus den erlaubten Winkeln möglichst nah zur Richtung zum Ziel."""
    (px_, py_), seite, lage, gl = port[:4]
    basis = (0 if seite == "R" else 180) + (port[4] if len(port) > 4 else 0)
    kand = []
    for w in winkel:
        if w and lage == "mitte": continue
        if lage == "oben": a = basis - w if seite == "R" else basis + w     # oben = y kleiner
        elif lage == "unten": a = basis + w if seite == "R" else basis - w
        else: a = basis
        kand.append(a % 360)
    zr = math.degrees(math.atan2(ziel[1] - py_, ziel[0] - px_)) % 360
    return min(kand, key=lambda a: abs((a - zr + 180) % 360 - 180))
def stub(p, a, l=STUB): return (p[0] + l * math.cos(math.radians(a)), p[1] + l * math.sin(math.radians(a)))
def ecken(pts, tol=1.5):
    dr = []
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        u = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); v = math.degrees(math.atan2(c[1] - b[1], c[0] - b[0]))
        t = (v - u + 180) % 360 - 180
        if abs(t) > tol: dr.append(t)
    return len(dr), sum(1 for x, y in zip(dr, dr[1:]) if x * y < 0)


# ------------------------------------------------------------------ ein Netz: Punkte, Blöcke, Stränge
class Netz:
    def __init__(s, punkte, straenge, bloecke, bindung=None):
        s.P, s.ST, s.BLK, s.BIND = dict(punkte), straenge, bloecke, bindung or {}
    def binden(s):
        for kind, (vater, dx) in s.BIND.items():                     # Reihenfolge zählt: Vater vor Kind
            x, y, t = s.P[kind]; s.P[kind] = (s.P[vater][0] + dx, y, t)
    def _ende(s, u, v):
        if u in s.BLK and v in s.BLK[u]["ports"]: return port_welt(s.BLK[u], s.P[u][0], s.P[u][1], v)
        return None
    def konflikte(s, winkel=(0, 30, 45)):
        """Strang von links (R-Port oder Punkt) nach rechts (L-Port oder Punkt): waagrecht mindestens G_MIN zwischen den geraden
        Stücken; zwischen zwei Blöcken zusätzlich höchstens 45° steil (sonst Umweg/Treppe). Punkt-zu-Punkt-Stränge sind frei."""
        out = []
        for a, b, gl in s.ST:
            pa, pb = s._ende(a, b), s._ende(b, a)
            if not pa and not pb: continue
            if (pa and pa[4]) or (pb and pb[4]): continue                       # gedrehter Block: nicht waagrecht messen
            if (pa and pa[1] == "L") or (pb and pb[1] == "R"): a, b, pa, pb = b, a, pb, pa
            if (pa and pa[1] != "R") or (pb and pb[1] != "L"): continue
            if pa and pa[2] != "mitte" and not pb and len(winkel) > 1: continue        # schräger Abgang zu einem Halt: Halt gleitet
            if pb and pb[2] != "mitte" and not pa and len(winkel) > 1: continue
            xa = stub(pa[0], abgang(pa, pb[0] if pb else s.P[b][:2], winkel)) if pa else s.P[a][:2]
            xb = stub(pb[0], abgang(pb, pa[0] if pa else s.P[a][:2], winkel)) if pb else s.P[b][:2]
            need = max(G_MIN, abs(xb[1] - xa[1]) if (pa and pb) else 0)
            if xb[0] - xa[0] < need - 0.5: out.append((a, b, xb[0] - xa[0], need, (xa[0] + xb[0]) / 2))
        return sorted(out, key=lambda k: k[4])
    def verschieben(s, winkel=(0, 30, 45), nur_rechts=True):
        naehte = []
        for _ in range(20):
            s.binden()
            k = s.konflikte(winkel)
            if not k: break
            k = [x for x in k if s.P[x[0]][0] < x[4] < s.P[x[1]][0] or (x[0] not in s.BLK and x[1] not in s.BLK)]
            k = [x for x in k if s.P[x[0]][0] < x[4] < s.P[x[1]][0]]
            if not k: break                                       # mit einer Naht nicht lösbar (Elemente auf derselben Seite)
            a, b, dx, need, nx = k[0]; d = need - dx
            aus = [nm for nm, (x, y, _) in s.P.items() if nm in s.BLK and nm not in (a, b) and abs(x - nx) < s.BLK[nm]["L"] / 2]
            for n in naehte:
                if n["x"] > nx: n["x"] += d
            naehte.append(dict(x=nx + d / 2, d=d, a=a, b=b, ausweichen=aus))
            s.P = {nm: ((x + d, y, t) if x > nx else (x, y, t)) for nm, (x, y, t) in s.P.items()}
        return naehte
    def gleiten(s, winkel):
        """Halt hinter einem schräg verlassenen Port gleitet auf den Strahl (Abstand S, gleiche Seite wie in der Karte); folgende
        Punkte derselben Linie gleiten mit, solange sie auf ihrer Seite bleiben. Nur bei erlaubtem Winkel ≠ 0."""
        if len(winkel) == 1: return
        nb = {}
        for a, b, gl in s.ST: nb.setdefault(a, []).append(b); nb.setdefault(b, []).append(a)
        for blk_nm, blk in s.BLK.items():
            for v in blk["ports"]:
                if v in s.BLK or v not in s.P: continue
                P = s._ende(blk_nm, v)
                if P[2] == "mitte": continue
                y0 = s.P[blk_nm][1]
                a = abgang(P, s.P[v][:2], winkel)
                if a % 180 == 0: continue
                st = stub(P[0], a); vor, cur, dist = blk_nm, v, S
                q = st
                while cur and s.P[cur][2] in ("H", "R"):
                    neu = (q[0] + dist * math.cos(math.radians(a)), q[1] + dist * math.sin(math.radians(a)))
                    alt_y = s.P[cur][1]
                    if (neu[1] - y0) * (alt_y - y0) <= 0 or abs(neu[1] - y0) < 0.4 * S: break
                    s.P[cur] = (neu[0], neu[1], s.P[cur][2]); q = neu
                    nxt = [x for x in nb.get(cur, []) if x != vor]
                    vor, cur = cur, (nxt[0] if len(nxt) == 1 else None)
    def zeichnen(s, titel, unter, winkel=(0, 30, 45), mit_bloecken=True, rot=(), alt=None, baender=()):
        B = Bild(titel, unter)
        ys = [y for x, y, _ in s.P.values()]
        for bd in baender:                    # Naht; wo sie einen Block träfe, ist sie unterbrochen (Block bleibt auf der Seite seiner Mitte)
            luecken = []
            for nm, blk in s.BLK.items():
                X, Y = s.P[nm][0], s.P[nm][1]
                if abs(bd["x"] - X) <= blk["L"] / 2 + 6:
                    yy = [y for g in blk["g"] for y in (g[1], g[3])] + [q[2] for q in blk["p"]]
                    luecken.append((Y + min(yy) - 30, Y + max(yy) + 14))
            y_ = min(ys) - 60
            for a_, b_ in sorted(luecken) + [(max(ys) + 60, max(ys) + 60)]:
                if a_ > y_: B.linie([(bd["x"], y_), (bd["x"], a_)], BL, 1.8, "7 5", bb=False)
                y_ = max(y_, b_)
            B.text(bd["x"], min(ys) - 66, f"+{bd['d']:.0f}", 11, BL, "middle", True)
        if alt:
            for nm, (x, y, t) in alt.items():
                if abs(x - s.P[nm][0]) > 0.5: B.kreis(x, y, 4, "#9a9a9a", False)
        if mit_bloecken:
            for nm, blk in s.BLK.items(): block_zeichnen(B, blk, s.P[nm][0], s.P[nm][1], nm in rot)
        e_sum = s_sum = 0; richt = {}
        for a, b, gl in s.ST:
            def ende(u, v):
                if mit_bloecken and u in s.BLK and v in s.BLK[u]["ports"]: return port_welt(s.BLK[u], s.P[u][0], s.P[u][1], v)
                return None
            pa, pb = ende(a, b), ende(b, a)
            za = pb[0] if pb else s.P[b][:2]; zb = pa[0] if pa else s.P[a][:2]
            pts = []
            if pa: pts += [pa[0], stub(pa[0], abgang(pa, za, winkel))]
            else: pts += [s.P[a][:2]]
            if pb: pts += [stub(pb[0], abgang(pb, zb, winkel)), pb[0]]
            else: pts += [s.P[b][:2]]
            strang_zeichnen(B, pts, gl)
            e, sk = ecken(pts); e_sum += e; s_sum += sk
            for u, q in ((a, (pts[0], pts[1])), (b, (pts[-2], pts[-1]))):
                if s.P[u][2] in ("H", "R"): richt.setdefault(u, []).append(math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]))
        # Richtungswechsel an Halten (Strang knickt im Halt) zählt auch als Ecke
        for u, rr in richt.items():
            if len(rr) == 2:
                t = abs((math.degrees(rr[0] - rr[1]) + 180) % 360 - 180)
                if abs(t) > 1.5 and abs(t - 180) > 1.5: e_sum += 1
        for nm, (x, y, t) in s.P.items():
            if mit_bloecken and nm in s.BLK: continue
            if t == "B": B.kreis(x, y, 9, OR); B.text(x + 13, y - 11, nm, 11.5, "#111", fett=True)
            elif t == "H":
                r_ = richt.get(nm, [0.0])[0]; c_, s_ = math.cos(r_), math.sin(r_); ox, oy = -s_ * 10, c_ * 10
                if oy > 0: ox, oy = -ox, -oy
                B.linie([(x - 11 * c_ + ox, y - 11 * s_ + oy), (x + 11 * c_ + ox, y + 11 * s_ + oy)], GR, 5); B.text(x + ox * 1.6, y + oy * 1.6 - 6, nm, 11, "#333", "middle")
            elif t == "M": B.kreis(x, y, 5, "#8a3fc0"); B.text(x + 9, y + 16, nm, 10.5, "#5a2a80")
            else: B.text(x, y - 14, nm, 11, "#666", "middle")
        return B, e_sum, s_sum


# ================================================================== A: Wettingen – Würenlos – Killwangen (mit Schleife über Mellingen)
PA = {  # Lage von Hand nach Geografie: Achse 710 waagrecht, Nordost oben; B Block, H Halt ohne Weiche, M Mini-Block, R Planrand
    "← Turgi": (-S, 0, "R"), "Baden": (0, 0, "B"), "Wettingen": (S, 0, "B"), "Neuenhof": (2 * S, 0, "H"), "Killwangen": (3 * S, 0, "B"),
    "Dietikon →": (3.85 * S, 0, "R"), "Würenlos": (2 * S, -0.8 * S, "B"), "Otelfingen": (2.9 * S, -1.0 * S, "H"), "Buchs-Dällikon →": (3.8 * S, -1.0 * S, "R"),
    "Baden Oberstadt": (-0.2 * S, 0.75 * S, "B"), "Dättwil": (0.3 * S, 1.45 * S, "H"), "Mellingen": (1.35 * S, 1.75 * S, "B"),
    "Langacher (Spw)": (2.35 * S, 1.0 * S, "M"), "Mägenwil": (0.3 * S, 2.45 * S, "B"), "← Othmarsingen": (-0.6 * S, 2.45 * S, "R")}
SA = [("← Turgi", "Baden", 2), ("Baden", "Wettingen", 2), ("Wettingen", "Neuenhof", 2), ("Neuenhof", "Killwangen", 2), ("Killwangen", "Dietikon →", 2),
      ("Wettingen", "Würenlos", 1), ("Würenlos", "Otelfingen", 1), ("Otelfingen", "Buchs-Dällikon →", 1), ("Würenlos", "Killwangen", 1),
      ("Baden Oberstadt", "Wettingen", 1), ("Baden Oberstadt", "Dättwil", 1), ("Dättwil", "Mellingen", 1), ("Mellingen", "Langacher (Spw)", 2),
      ("Langacher (Spw)", "Killwangen", 2), ("Mägenwil", "Mellingen", 2), ("← Othmarsingen", "Mägenwil", 2)]
def bloecke_A():
    return {"Baden": blk_baden(), "Wettingen": blk_wettingen(), "Killwangen": blk_killwangen(), "Würenlos": blk_wuerenlos(),
            # Nationalbahn kehrt in Achsrichtung um: Wettingen und Dättwil liegen beide rechts von Baden Oberstadt
            # Nationalbahn führt durch Baden Oberstadt (keine Spitzkehre): Block liegt in der Linie, Wettingen oben, Dättwil unten
            "Baden Oberstadt": dict(B_("Baden Oberstadt", 80, [(-40, 0, 40, 0, "h"), (-26, 14, 26, 14, "h")], [(-26, 14, -12, 0), (26, 14, 12, 0)],
                                       [(-12, 24, 7)], {"Dättwil": (-40, 0, "L", "mitte", 1), "Wettingen": (40, 0, "R", "mitte", 1)}), w=-70),
            "Mellingen": blk_klein("Mellingen", {"Dättwil": (-55, 0, "L", "mitte", 1), "Mägenwil": (-55, 14, "L", "unten", 2),
                                                  "Langacher (Spw)": (55, 7, "R", "mitte", 2)}, 110),
            "Mägenwil": blk_klein("Mägenwil", {"Mellingen": (50, 7, "R", "mitte", 2), "← Othmarsingen": (-50, 7, "L", "mitte", 2)}, 100)}
def winkeltext(w): return "nur 0°" if w == (0,) else " / ".join(("0°",) + tuple(f"±{x}°" for x in w[1:]))


def lauf(PUNKTE, STR, BLK, kz, titel_ort, unter1, fuss_x, bindung=None):
    erg = {}
    N = Netz(PUNKTE, STR, BLK)
    B, *_ = N.zeichnen(f"{kz}1 · Skelett allein – {titel_ort}", unter1, mit_bloecken=False)
    open(os.path.join(AUS, f"{kz}1_skelett.svg"), "w").write(B.svg())
    kf = N.konflikte()
    B, *_ = N.zeichnen(f"{kz}2 · Blöcke eingesetzt, noch nicht verschoben",
                       f"rot = zu wenig Platz an {len(kf)} Stellen (ruhiges Stück < {G_MIN:.0f} px oder Strang steiler als 45°): "
                       + ", ".join(f"{a}–{b}" for a, b, g, n, x in kf[:4]) + (" …" if len(kf) > 4 else ""),
                       rot={x for a, b, g, n, _ in kf for x in (a, b) if x in N.BLK})
    open(os.path.join(AUS, f"{kz}2_bloecke.svg"), "w").write(B.svg())
    erg["konflikte"] = [dict(zwischen=f"{a}–{b}", ist=round(g), noetig=round(n)) for a, b, g, n, x in kf]
    for w in ((0,), (0, 30), (0, 30, 45)):
        N = Netz(PUNKTE, STR, BLK, bindung); alt = dict(N.P)
        naehte = N.verschieben(w); N.gleiten(w)
        aus = sorted({x for n in naehte for x in n["ausweichen"]})
        B, e, sk = N.zeichnen(f"{kz}3 · verschoben, Abgang nach der letzten Weiche {winkeltext(w)}",
                              "blau gestrichelt = Naht, dort eingefügter Raum (+px); grau = Lage im Skelett. "
                              + (f"Naht weicht {', '.join(aus)} aus. " if aus else "") + "Ports oben/unten am Block dürfen schräg hinaus, Durchgangsgleise 0°.",
                              winkel=w, alt=alt, baender=naehte)
        xs = [x for x, y, _ in N.P.values()]; ys = [y for x, y, _ in N.P.values()]
        B.text(min(xs), max(ys) + 64, f"Ecken in den Strängen: {e} · davon S-Knicke: {sk} · eingefügt: {sum(n['d'] for n in naehte):.0f} px in {len(naehte)} Nähten", 13, ROT, fett=True)
        f = f"{kz}3_{'_'.join(str(x) for x in w)}"
        open(os.path.join(AUS, f + ".svg"), "w").write(B.svg())
        erg[f] = dict(ecken=e, s_knicke=sk, eingefuegt=round(sum(n["d"] for n in naehte)), naehte=[dict(zwischen=f"{n['a']}–{n['b']}", d=round(n["d"]), ausweichen=n["ausweichen"]) for n in naehte],
                      breite=round(max(xs) - min(xs)))
    return erg


def teil_A():
    return lauf(PA, SA, bloecke_A(), "A", "Wettingen–Würenlos–Killwangen, mit der Schleife über Baden Oberstadt–Mellingen",
                f"Doppelspur = zwei Striche, Einspur = einer; Bahnhöfe als Punkte, Haltepunkt-Abstand gleich (S = {S:.0f} px); Lage von Hand, Reihenfolge wie Karte", 0,
                # Würenlos-Westkopf über Killwangen-Westkopf: die Verbindung Würenlos–Killwangen läuft an beiden Westköpfen (C-Bogen wie OSM)
                bindung={"Würenlos": ("Killwangen", -150 + 60 + 20), "Otelfingen": ("Würenlos", 0.9 * S), "Buchs-Dällikon →": ("Würenlos", 1.8 * S)})


# ================================================================== K: Konolfingen mit Linie 430 Hasle / Thun
PK = {"← Worb SBB": (-2 * S, 0, "H"), "Tägertschi": (-S, 0, "H"), "Konolfingen": (0, 0, "B"), "Zäziwil": (S, 0, "H"), "Bowil →": (2 * S, 0, "H"),
      "Grosshöchstetten": (0.95 * S, -0.75 * S, "H"), "Biglen →": (1.55 * S, -1.5 * S, "H"),
      "Stalden i.E.": (-0.9 * S, 0.75 * S, "H"), "Oberdiessbach →": (-1.5 * S, 1.5 * S, "H")}
SK_ = [("← Worb SBB", "Tägertschi", 2), ("Tägertschi", "Konolfingen", 2), ("Konolfingen", "Zäziwil", 2), ("Zäziwil", "Bowil →", 2),
       ("Konolfingen", "Grosshöchstetten", 1), ("Grosshöchstetten", "Biglen →", 1), ("Konolfingen", "Stalden i.E.", 1), ("Stalden i.E.", "Oberdiessbach →", 1)]
def teil_K():
    return lauf(PK, SK_, {"Konolfingen": blk_konolfingen()}, "K", "Konolfingen: 460 Bern–Luzern (Doppelspur), 430 Hasle oben / Thun unten (Einspur)",
                f"Haltepunkt-Abstand gleich (S = {S:.0f} px) – auch Stalden i.E., das nur 1 km neben Konolfingen liegt", 0)


if __name__ == "__main__":
    erg = dict(A=teil_A(), K=teil_K())
    json.dump(erg, open(os.path.join(AUS, "bilder.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(erg, ensure_ascii=False))

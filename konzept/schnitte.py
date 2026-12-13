"""SK1 (2): Schnitte nach Ruhe aus dem Netzskelett (Daniel 12.12.2026 21:24, schritte.json SK1, IDEEN_REVIEW «Aus dem Pilot SAT»).

Statt Bahnhofsfenster aus Betriebspunkten in OSM: das Skelett selbst sagt, wo es ruhig ist.
  1 Gleisgraph der Region (wie pilot/region.py): Knoten = Weiche, Kreuzung, Prellbock, Planrand; Ketten dazwischen.
  2 Unruhe = Weichen/Kreuzungen. Zwei liegen im selben Block, wenn die Kette zwischen ihnen gestaucht kürzer als RUHE_PX ist
    (Länge nach Stauchung c0 + c1 · km^p wie im Pilot, REGELN 4.9) oder wenn sie quer ≤ QUER_M nebeneinander liegen (Nachbargleis).
  3 Blockarten: Bahnhof (sonst), Spurwechsel auf offener Strecke → Mini-Block, Ein-/Doppelspurwechsel (eine Weiche, alle drei Äste
    Hauptgleis) → Strangart, kein Block; Anschluss (nur Nebengleise, ≤ 5 Gleisenden, kein Personenhalt) → zum nächsten Block, wenn
    ≤ ANSCHLUSS_M längs Gleis, sonst Mini-Block.
  4 Stränge = Ketten zwischen zwei Blöcken (Bündel = gleiche zwei Blöcke); Schnitt in der Mitte des ruhigen Stücks.
    Halt ohne Weiche (SBB-Betriebspunkt mit Personenverkehr ≤ 120 m neben einem Strang, nicht in einem Block) = Punkt mit Perron.
  5 Betriebspunkte nur für Namen und als OSM-Prüfung: Block ohne Betriebspunkt ≤ 600 m, Bahnhof/Spw/Abzw mitten im Strang = Verdacht.
  6 Vergleich mit den heutigen Fenstern (Olten: Ports der Bahnhofpläne; Baden–Limmattal: Fenster des Piloten) und Karte (PNG).

  python3 konzept/schnitte.py <osm.json.gz> <betriebspunkte.json> <pilot-ordner> <aus-ordner> --region olten|baden_limmattal [--umfang …] [--werkstatt …]
"""
import collections, json, math, os, sys

OSM, BP, PILOT, AUS = sys.argv[1:5]
def arg(n, d=None): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
REGION = arg("--region")
RUHE_PX = float(arg("--ruhe", 120))          # ruhiges Stück: gestaucht mindestens so lang (≈ 590 m)
QUER_M = 60.0                                 # Weichen quer so nah = Nachbargleis, selber Block
ANSCHLUSS_M = 1500.0
C0, C1, PEXP = 60.0, 90.0, 0.75               # Stauchung wie Pilot P1 Teil B
px = lambda m: C0 + C1 * (m / 1000.0) ** PEXP
sys.path.insert(0, PILOT)
import sat_layout as SL                       # noqa: E402
import region as RG                           # noqa: E402

O = SL.osm_laden(OSM)
W, WT, WG, NT, AN = O["W"], O["WT"], O["WG"], O["NT"], O["an"]
BPL = json.load(open(BP))
os.makedirs(AUS, exist_ok=True)

# ------------------------------------------------------------ Umfang
if REGION == "baden_limmattal":
    U = json.load(open(arg("--umfang")))
else:                                          # Olten: alle Normalspur-Gleise im Rechteck der Bahnhofplan-Ports + Rand
    WS = arg("--werkstatt")
    NAMEN = [] if arg("--bbox") else None
    if NAMEN is None:
      NAMEN = [f[:-11] for f in sorted(os.listdir(WS)) if f.endswith("_ports.json") and f[:-11] != "olten_ost"]
      if os.path.exists(os.path.join(WS, "olten_ost_ports.json")): NAMEN.append("olten_ost")
    pts = []
    HEUTE = {}
    if arg("--bbox"):                          # Rechteck lat0,lat1,lon0,lon1 (z. B. Konolfingen), keine heutigen Fenster
        b_ = [float(v) for v in arg("--bbox").split(",")]; NAMEN = []; pts = [(b_[0] + 0.004, b_[2] + 0.006), (b_[1] - 0.004, b_[3] - 0.006)]
    for nm in NAMEN:
        P = json.load(open(os.path.join(WS, nm + "_ports.json")))
        ll = [tuple(p.get("ll") or (p["lat"], p["lon"])) for p in P.get("ports", []) if p.get("ll") or p.get("lat")]
        if ll: HEUTE[nm] = ll; pts += ll
    la0, la1 = min(p[0] for p in pts) - 0.004, max(p[0] for p in pts) + 0.004
    lo0, lo1 = min(p[1] for p in pts) - 0.006, max(p[1] for p in pts) + 0.006
    innen = lambda g: g and la0 <= g[0] <= la1 and lo0 <= g[1] <= lo1
    ways, kn, rand = [], set(), set()
    for w, ns in W.items():
        t = WT[w]
        if t.get("railway") != "rail" or t.get("disused") or t.get("abandoned") or t.get("usage") == "tourism": continue
        drin = [bool(innen(g)) for g in WG[w]]
        ii = [n for n, d in zip(ns, drin) if d]
        if not ii: continue
        ways.append(w); kn |= set(ii)
        for i, (n, d) in enumerate(zip(ns, drin)):                # Planrand: innerer Knoten neben einem äusseren
            if d and ((i > 0 and not drin[i - 1]) or (i + 1 < len(ns) and not drin[i + 1])): rand.add(n)
    U = dict(ways=ways, knoten_innen=sorted(kn), planrand=sorted(rand), luecke=[], mitte=[(la0 + la1) / 2, (lo0 + lo1) / 2], bahnhoefe={})
lat0, lon0 = U["mitte"]; KX = 111320 * math.cos(math.radians(lat0))
proj = lambda g: ((g[1] - lon0) * KX, (g[0] - lat0) * 110540)
BPU = {}
for b in BPL:
    p = proj((b["lat"], b["lon"]))
    BPU[b["abk"] or b["name"]] = dict(p=p, name=b["name"], pv=bool(b.get("personenverkehr")), abk=b["abk"] or b["name"])
if not U.get("bahnhoefe"): U["bahnhoefe"] = {k: dict(p=v["p"]) for k, v in BPU.items()}
else: U["bahnhoefe"] = {k: dict(p=proj(v["ll"]) if "ll" in v else tuple(v["p"])) for k, v in U["bahnhoefe"].items()} if isinstance(next(iter(U["bahnhoefe"].values())), dict) and "p" not in next(iter(U["bahnhoefe"].values())) else U["bahnhoefe"]

R = RG.Region(O, U)
P = R.P
xs = [p[0] for p in P.values()]; ys = [p[1] for p in P.values()]
BB = (min(xs), min(ys), max(xs), max(ys))
BPU = {k: v for k, v in BPU.items() if BB[0] - 300 <= v["p"][0] <= BB[2] + 300 and BB[1] - 300 <= v["p"][1] <= BB[3] + 300}
kern = lambda n: R.typ.get(n) in ("weiche", "kreuzung")
K = [n for n in R.typ if kern(n)]
haupt_w = lambda w: not WT[w].get("service")

# ------------------------------------------------------------ 2 Blöcke aus Ruhe
par = {n: n for n in R.typ}
def f(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
def u(a, b): par[f(a)] = f(b)
for k in R.ketten:
    a, b = k["a"], k["b"]
    if a == b: continue
    if kern(a) and kern(b) and px(k["laenge"]) < RUHE_PX: u(a, b)
    elif kern(a) != kern(b) and "rand" not in (R.typ[a], R.typ[b]) and "luecke" not in (R.typ[a], R.typ[b]): u(a, b)   # Prellbock-Gleis
# quer: Weichen auf Nachbargleisen
import bisect
ks = sorted(K, key=lambda n: P[n][0])
xk = [P[n][0] for n in ks]
for n in ks:
    i = bisect.bisect_left(xk, P[n][0] - QUER_M)
    while i < len(ks) and xk[i] <= P[n][0] + QUER_M:
        m = ks[i]
        if m != n and math.dist(P[n], P[m]) <= QUER_M: u(n, m)
        i += 1
gr = collections.defaultdict(set)
for n in R.typ: gr[f(n)].add(n)
BL = {g: ns for g, ns in gr.items() if any(kern(n) for n in ns)}
von = {n: g for g, ns in BL.items() for n in ns}

def ketten_im(g): return [k for k in R.ketten if von.get(k["a"]) == g and von.get(k["b"]) == g]
def mitte(ns):
    q = [P[n] for n in ns if kern(n)] or [P[n] for n in ns]
    return (sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q))
def naechster_bp(c, r=600, nur=None):
    best = None
    for k, v in BPU.items():
        if nur and not nur(v): continue
        d = math.dist(c, v["p"])
        if d <= r and (best is None or d < best[0]): best = (d, k)
    return best

art = {}
for g, ns in BL.items():
    kk = [n for n in ns if kern(n)]
    innen = ketten_im(g)
    ws = {w for k in innen for w in k["ways"]}
    serv = {WT[w].get("service") for w in ws}
    enden = [n for n in ns if R.typ[n] == "prellbock"]
    c = mitte(ns)
    halt = naechster_bp(c, 400, lambda v: v["pv"])
    if len(kk) == 1:
        n = kk[0]
        aeste = [k for k in R.ketten if n in (k["a"], k["b"])]
        if all(k["haupt"] for k in aeste) and not enden: art[g] = "strangwechsel"; continue
    if not enden and serv <= {None, "crossover"} and len(kk) <= 4 and not halt: art[g] = "spurwechsel"; continue
    if not halt and serv - {None, "crossover"} and len(enden) <= 5 and not (serv & {"yard"}) and len(kk) <= 4:
        art[g] = "anschluss"; continue
    art[g] = "bahnhof"

# Anschluss zum nächsten Block (längs Gleis ≤ ANSCHLUSS_M), über Dijkstra auf den Ketten
adjk = collections.defaultdict(list)
for k in R.ketten:
    adjk[k["a"]].append((k["b"], k["laenge"])); adjk[k["b"]].append((k["a"], k["laenge"]))
import heapq
def naechster_block(g):
    start = [n for n in BL[g]]
    dist = {n: 0.0 for n in start}; h = [(0.0, n) for n in start]
    while h:
        d, n = heapq.heappop(h)
        if d > dist.get(n, 1e18) or d > ANSCHLUSS_M: continue
        gg = von.get(n)
        if gg is not None and gg != g and art.get(gg) == "bahnhof": return gg, d
        for m, L in adjk[n]:
            if d + L < dist.get(m, 1e18): dist[m] = d + L; heapq.heappush(h, (d + L, m))
    return None, None
angehaengt = {}
for g in [g for g in BL if art[g] == "anschluss"]:
    z, d = naechster_block(g)
    if z is not None: angehaengt[g] = (z, round(d))
    else: art[g] = "mini_anschluss"
for g, (z, d) in angehaengt.items():
    BL[z] |= BL[g]; art[g] = "angehaengt"
von = {}
for g, ns in BL.items():
    if art[g] == "angehaengt": continue
    for n in ns: von[n] = g
BLOECKE = {g: ns for g, ns in BL.items() if art[g] in ("bahnhof", "spurwechsel", "mini_anschluss")}

# ------------------------------------------------------------ 4 Stränge und Schnitte
def ende_von(n):
    if n in von and art.get(von[n]) in ("bahnhof", "spurwechsel", "mini_anschluss"): return von[n]
    return ("x", n)
straenge = collections.defaultdict(list)
for i, k in enumerate(R.ketten):
    a, b = ende_von(k["a"]), ende_von(k["b"])
    if a == b and not isinstance(a, tuple): continue
    straenge[tuple(sorted([str(a), str(b)]))].append(i)
def punkt_auf(k, s):
    q = [P[n] for n in k["nodes"]]; acc = 0.0
    for a, b in zip(q, q[1:]):
        L = math.dist(a, b)
        if acc + L >= s: t = (s - acc) / (L or 1); return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
        acc += L
    return q[-1]
SCHNITTE = []
SW = {n for g in BL if art[g] == "strangwechsel" for n in BL[g] if kern(n)}
ist_block = lambda e: not e.startswith("('x'") or any(e == str(("x", n)) for n in SW)
for key, idx in straenge.items():
    if not all(ist_block(e) for e in key): continue          # Planrand, Prellbock: kein Schnitt
    ks_ = [R.ketten[i] for i in idx]
    # Strang = Teil zwischen zwei Blöcken (oder Block und Planrand / Strangwechsel); Schnitt mitten im längsten Gleis
    k = max(ks_, key=lambda k: k["laenge"])
    if k["laenge"] < 50: continue
    SCHNITTE.append(dict(p=punkt_auf(k, k["laenge"] / 2), gleise=len(ks_), laenge_m=round(k["laenge"]), px=round(px(k["laenge"])), enden=list(key)))

# Halte ohne Weiche auf einem Strang
def d_kette(p, k):
    q = [P[n] for n in k["nodes"]]
    return min(RG_dseg(p, a, b) for a, b in zip(q, q[1:])) if len(q) > 1 else 1e9
def RG_dseg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(a[0] + t * dx - p[0], a[1] + t * dy - p[1])
blockmitte = {g: mitte(ns) for g, ns in BLOECKE.items()}
def blockspanne(ns):
    q = [P[n] for n in ns if kern(n) or R.typ.get(n) == "prellbock"]
    return q
nahe_block = lambda p, r: any(min(math.dist(p, q) for q in blockspanne(BLOECKE[g])) <= r for g in BLOECKE)
strecken_ketten = [R.ketten[i] for idx in straenge.values() for i in idx]
HALTE, VERDACHT = [], []
for k_, v in BPU.items():
    if nahe_block(v["p"], 350): continue
    if not any(d_kette(v["p"], k) <= 120 for k in strecken_ketten): continue
    if v["pv"]: HALTE.append(dict(abk=k_, name=v["name"], p=v["p"]))
    else: VERDACHT.append(dict(abk=k_, name=v["name"], p=v["p"], text="Betriebspunkt ohne Personenverkehr mitten im Strang (kein Block ≤ 350 m)"))
NAME = {}
def block_name(ns):
    kk = [P[n] for n in ns if kern(n)]
    best = None
    for k_, v in BPU.items():
        z = sum(1 for q in kk if math.dist(q, v["p"]) <= 500)
        if not z: continue
        dm = min(math.dist(q, v["p"]) for q in kk)
        key = (v["pv"] and "(" not in v["name"], z, -dm)
        if best is None or key > best[0]: best = (key, k_)
    return best
for g in BLOECKE:
    b = block_name(BLOECKE[g])
    NAME[g] = BPU[b[1]]["name"] if b else None
    if not b: VERDACHT.append(dict(abk=None, name=None, p=blockmitte[g], text=f"{art[g]} ohne Betriebspunkt ≤ 600 m ({sum(1 for n in BLOECKE[g] if kern(n))} Weichen/Kreuzungen)"))

# ------------------------------------------------------------ 6 Vergleich mit heute
def hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3: return pts
    def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], p) <= 0: hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]
def in_hull(p, H, puffer=40):
    if len(H) < 3: return any(math.dist(p, q) <= puffer for q in H) or (len(H) == 2 and RG_dseg(p, H[0], H[1]) <= puffer)
    inside = all(((H[(i + 1) % len(H)][0] - H[i][0]) * (p[1] - H[i][1]) - (H[(i + 1) % len(H)][1] - H[i][1]) * (p[0] - H[i][0])) >= 0 for i in range(len(H)))
    return inside or min(RG_dseg(p, H[i], H[(i + 1) % len(H)]) for i in range(len(H))) <= puffer
HEUTEF = {}
if REGION == "baden_limmattal":
    R2 = RG.Region(O, U).zerlegen()
    for g, fe in R2.fenster.items():
        HEUTEF[fe["id"]] = dict(knoten={n for n in fe["knoten"] if kern(n)}, hull=hull([P[n] for n in fe["knoten"] if n in P]))
else:
    for nm, ll in HEUTE.items():
        H = hull([proj(g) for g in ll])
        HEUTEF[nm] = dict(knoten={n for n in K if in_hull(P[n], H, 150)}, hull=H)
vgl = []
for g, ns in BLOECKE.items():
    kk = {n for n in ns if kern(n)}
    tr = {nm: len(kk & f_["knoten"]) for nm, f_ in HEUTEF.items() if kk & f_["knoten"]}
    vgl.append(dict(block=str(g), art=art[g], name=NAME[g], weichen=len(kk), heute=tr, ohne_fenster=len(kk - set().union(*[f_["knoten"] for f_ in HEUTEF.values()]))))
zusammen = [v for v in vgl if len(v["heute"]) >= 2]
geteilt = collections.defaultdict(list)
for v in vgl:
    for nm in v["heute"]: geteilt[nm].append(v["name"] or v["block"])
geteilt = {nm: b for nm, b in geteilt.items() if len(b) >= 2}
neu = [v for v in vgl if not v["heute"]]

nm_ = lambda e: next((NAME.get(g) or art.get(g) for g in BLOECKE if str(g) == e), "Strangwechsel" if e.startswith("('x'") else e)
for S_ in SCHNITTE: S_["von_bis"] = [nm_(e) for e in S_["enden"]]; S_["p"] = [round(S_["p"][0]), round(S_["p"][1])]
erg = dict(region=REGION, parameter=dict(ruhe_px=RUHE_PX, ruhe_m=round(1000 * ((RUHE_PX - C0) / C1) ** (1 / PEXP)), quer_m=QUER_M, anschluss_m=ANSCHLUSS_M),
           bloecke=len(BLOECKE), je_art=collections.Counter(art[g] for g in BLOECKE), strangwechsel=sum(1 for g in BL if art[g] == "strangwechsel"),
           angehaengt=[dict(an=NAME.get(z), m=d) for g, (z, d) in angehaengt.items()],
           heute=len(HEUTEF), zusammengelegt=zusammen, geteilt=geteilt, neu=neu, halte=[h["name"] for h in HALTE],
           verdacht=[dict(v, p=[round(v["p"][0]), round(v["p"][1])]) for v in VERDACHT], schnitte=len(SCHNITTE), schnitt_liste=SCHNITTE, vergleich=vgl)
json.dump(erg, open(os.path.join(AUS, f"{REGION}_schnitte.json"), "w"), ensure_ascii=False, indent=1, default=str)
import pickle
pickle.dump(dict(P=P, ketten=R.ketten, typ=R.typ, bloecke={str(g): sorted(ns) for g, ns in BLOECKE.items()}, art={str(g): art[g] for g in BLOECKE},
                 name={str(g): NAME[g] for g in BLOECKE}, strangwechsel=[n for g in BL if art[g] == "strangwechsel" for n in BL[g] if kern(n)],
                 halte=HALTE, bp={k: v for k, v in BPU.items()}, mitte=U["mitte"]),
            open(os.path.join(AUS, f"{REGION}_skelett.pkl"), "wb"))
print(json.dumps({k: v for k, v in erg.items() if k not in ("vergleich",)}, ensure_ascii=False, default=str)[:3000])

# ------------------------------------------------------------ Karte
import cairocffi as cairo
B = 1600.0
sx, sy = BB[2] - BB[0], BB[3] - BB[1]; s = (B - 80) / max(sx, sy)
Wd, Hd = int(sx * s + 80), int(sy * s + 120)
surf = cairo.ImageSurface(cairo.FORMAT_RGB24, Wd, Hd); c = cairo.Context(surf)
c.set_source_rgb(1, 1, 1); c.paint()
T = lambda p: (40 + (p[0] - BB[0]) * s, 80 + (BB[3] - p[1]) * s)
c.select_font_face("DejaVu Sans"); c.set_font_size(15); c.set_source_rgb(0.1, 0.1, 0.1)
c.move_to(40, 30); c.show_text(f"{dict(olten='Region Olten', baden_limmattal='Baden–Limmattal').get(REGION, REGION.capitalize())}: Schnitte nach Ruhe (Blöcke farbig, Schnitte rot) – heutige Fenster gestrichelt")
c.set_font_size(12); c.move_to(40, 52)
c.show_text(f"ruhig = gestaucht ≥ {RUHE_PX:.0f} px (≈ {erg['parameter']['ruhe_m']} m); Halte ohne Weiche als Punkte; ? = OSM-Verdacht")
# heutige Fenster
c.set_dash([6, 4]); c.set_line_width(1.6); c.set_source_rgb(0.25, 0.35, 0.8)
for nm, f_ in HEUTEF.items():
    H = f_["hull"]
    if len(H) < 2: continue
    q = [T(p) for p in H]
    c.move_to(*q[0]); [c.line_to(*p) for p in q[1:]]; c.close_path(); c.stroke()
c.set_dash([])
# Gleise
for k in R.ketten:
    if not k["haupt"] and any(math.dist(P[a], P[b]) > 800 for a, b in zip(k["nodes"], k["nodes"][1:])): continue   # Lücke im Umfang
    q = [T(P[n]) for n in k["nodes"]]
    c.set_source_rgb(*((0.0, 0.53, 0.18) if k["haupt"] else (0.55, 0.55, 0.55))); c.set_line_width(1.6 if k["haupt"] else 0.9)
    c.move_to(*q[0]); [c.line_to(*p) for p in q[1:]]; c.stroke()
FARBE = dict(bahnhof=(0.95, 0.6, 0.1), spurwechsel=(0.6, 0.2, 0.8), mini_anschluss=(0.1, 0.6, 0.7))
for g, ns in BLOECKE.items():
    H = hull([P[n] for n in ns if kern(n) or R.typ.get(n) == "prellbock"])
    col = FARBE[art[g]]
    c.set_source_rgba(*col, 0.28); c.set_line_width(1.2)
    if len(H) >= 3:
        q = [T(p) for p in H]; c.move_to(*q[0]); [c.line_to(*p) for p in q[1:]]; c.close_path(); c.fill_preserve()
        c.set_source_rgba(*col, 0.9); c.stroke()
    else:
        for p in H: c.arc(*T(p), 6, 0, 6.3); c.fill()
    if NAME[g]:
        m = T(blockmitte[g]); c.set_source_rgb(0.15, 0.15, 0.15); c.set_font_size(11); c.move_to(m[0] + 8, m[1] - 8); c.show_text(NAME[g])
for g in BL:
    if art[g] == "strangwechsel":
        n = next(n for n in BL[g] if kern(n)); x, y = T(P[n]); c.set_source_rgb(0, 0.4, 0.15); c.rectangle(x - 4, y - 4, 8, 8); c.stroke()
for S_ in SCHNITTE:
    x, y = T(tuple(S_["p"])); c.set_source_rgb(0.85, 0.05, 0.05); c.set_line_width(3); c.move_to(x - 7, y - 7); c.line_to(x + 7, y + 7); c.stroke()
for h in HALTE:
    x, y = T(h["p"]); c.set_source_rgb(0.1, 0.1, 0.1); c.arc(x, y, 4.5, 0, 6.3); c.fill()
    c.set_font_size(10); c.move_to(x + 6, y + 12); c.show_text(h["name"])
for v in VERDACHT:
    x, y = T(v["p"]); c.set_source_rgb(0.8, 0, 0.5); c.set_font_size(16); c.move_to(x - 4, y + 5); c.show_text("?")
# Legende
c.set_font_size(11); yy = Hd - 18
for i, (t, col) in enumerate([("Bahnhof-Block", FARBE["bahnhof"]), ("Mini-Block Spurwechsel", FARBE["spurwechsel"]), ("Mini-Block Anschluss", FARBE["mini_anschluss"])]):
    c.set_source_rgba(*col, 0.6); c.rectangle(40 + i * 210, yy - 10, 14, 12); c.fill(); c.set_source_rgb(0.1, 0.1, 0.1); c.move_to(60 + i * 210, yy); c.show_text(t)
c.move_to(680, yy); c.show_text("□ Ein-/Doppelspurwechsel (Strangart)   ✕ Schnitt   ● Halt ohne Weiche   – – heutiges Fenster")
surf.write_to_png(os.path.join(AUS, f"{REGION}_schnitte.png"))

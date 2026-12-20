"""Tunnelportale wie OSM (T0 «Portale», Daniel 20.12.2026 20:22/21:06; REGELN 2.5 Grundsatz Portale).

  python3 portale_pruefung.py --plaene <dir mit plan.svg> --osm schweiz_bahn.json.gz --out <dir>

Jeder Tunnel hat als Ganzes zwei Portale (bei einer Verzweigung im Tunnel mehr); jedes Portal steht dort, wo es in OSM liegt,
und zwar in dem Plan, in dessen Fenster die Portalstelle liegt (Strecke oder Bahnhofplan).
Portalstelle (OSM): Endknoten eines Tunnel-Ways (tunnel=yes|building_passage), an dem ein Gleis ohne Tunnel anschliesst;
Knoten bis 60 m auseinander sind eine Stelle (Doppelspur, Nebengleise am selben Portal = eine Klammer).
Je Plan (ID-Schicht aus osm_ids.py, gezeichnete Portale = graue Klammern #8a8a8a):
  PT1  Portal fehlt: Tunnel-Way und anschliessendes Gleis der Stelle sind gezeichnet, aber keine Klammer an der Stelle –
       für Tunnel ab 400 m (Detailgrad der freien Strecke) und für jeden Tunnel, von dem ein anderes Portal gezeichnet ist
  PT3  Portal ohne OSM-Portalstelle: Klammer, zu der keine gezeichnete Portalstelle passt (z. B. Portal von Hand)
  PT4  Portal doppelt: zwei Klammern an derselben Stelle
Ort: wo die ID-Schicht die Ways einzeln trägt (Bahnhofpläne), muss die Klammer an der Stelle stehen (≤ 25 px); auf der freien
Strecke eines Regionalplans (Linie mit mehreren Ways) genügt eine Klammer auf dieser Linie.
Ausgabe: <out>/<plan>.json {plan, stellen, befunde[{regel, text, x, y, stelle}]}, <out>/zusammenfassung.json.
"""
import gzip, json, math, os, re, sys, glob, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import osm_ids as OI

arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
WERKZEUG = {"blaupause", "blaupause2", "pruefstand", "fragen", "osm_verdacht", "wirkung", "topologie_inventur", "schalter_inventur"}
TUN = ("yes", "building_passage")


def osm_stellen(f):
    D = json.load(gzip.open(f) if f.endswith(".gz") else open(f))
    ways, ll = {}, {}
    for e in D["elements"]:
        if e["type"] == "node": ll[e["id"]] = (e["lat"], e["lon"])
    for e in D["elements"]:
        if e["type"] != "way" or not e.get("nodes"): continue
        t = e.get("tags") or {}
        if t.get("railway") not in ("rail", "narrow_gauge", "light_rail", "subway", "tram", "funicular", "construction"): continue
        if t.get("railway") == "construction": continue
        ways[e["id"]] = e
        for n, g in zip(e["nodes"], e.get("geometry") or []):
            if g: ll.setdefault(n, (g["lat"], g["lon"]))
    an = collections.defaultdict(set)
    for w, e in ways.items():
        for n in e["nodes"]: an[n].add(w)
    pk = []                                         # (Knoten, Tunnel-Way, Ways ohne Tunnel)
    for w, e in ways.items():
        if (e.get("tags") or {}).get("tunnel") not in TUN: continue
        for n in (e["nodes"][0], e["nodes"][-1]):
            aus = {v for v in an[n] if (ways[v].get("tags") or {}).get("tunnel") not in TUN}
            tun_ = {v for v in an[n] if v != w and (ways[v].get("tags") or {}).get("tunnel") in TUN}
            if tun_: continue                         # Tunnel läuft am Knoten weiter (Weiche im Tunnel)
            if aus and n in ll: pk.append((n, w, aus))
    def m(a, b):
        (la1, lo1), (la2, lo2) = ll[a], ll[b]
        return math.hypot((la1 - la2) * 111320, (lo1 - lo2) * 111320 * math.cos(math.radians(la1)))
    st = []                                          # Stellen: Knoten bis 60 m = eine Stelle
    for n, w, aus in pk:
        s = next((s for s in st if any(m(n, k) < 60 for k in s["knoten"])), None)
        if s is None: s = dict(knoten=set(), tunnel=set(), aussen=set(), name=set()); st.append(s)
        s["knoten"].add(n); s["tunnel"].add(w); s["aussen"] |= aus
        t = ways[w].get("tags") or {}
        if t.get("tunnel:name") or t.get("name"): s["name"].add(t.get("tunnel:name") or t.get("name"))
    # Tunnel als Ganzes: Tunnel-Ways mit gemeinsamem Knoten; Länge der Gruppe (Detailgrad: auf der freien Strecke zeichnen die
    # Pläne Tunnel ab 400 m, kürzere nur an Unterführungen oder wenn ein Portal davon gezeichnet ist)
    tw = [w for w, e in ways.items() if (e.get("tags") or {}).get("tunnel") in TUN]
    gr = {w: w for w in tw}
    def f_(w):
        while gr[w] != w: gr[w] = gr[gr[w]]; w = gr[w]
        return w
    tn = collections.defaultdict(list)
    for w in tw:
        for n in ways[w]["nodes"]: tn[n].append(w)
    for ws in tn.values():
        for v in ws[1:]: gr[f_(v)] = f_(ws[0])
    laenge = collections.Counter()
    for w in tw:
        ns = [n for n in ways[w]["nodes"] if n in ll]
        laenge[f_(w)] += sum(m(a, b) for a, b in zip(ns, ns[1:]))
    for s in st:
        s["id"] = min(s["knoten"]); s["gruppen"] = {f_(w) for w in s["tunnel"]}
        s["laenge"] = max(laenge[g] for g in s["gruppen"])
    return st


def portale(svg):
    """graue Klammern (#8a8a8a) in Plankoordinaten: Mitte des Querstrichs."""
    erg = []
    for mm in re.finditer(r'<path d="([^"]*)"([^>]*)>', svg):
        if 'stroke="#8a8a8a"' not in mm.group(2): continue
        v = [float(z) for z in re.findall(r"-?\d+(?:\.\d+)?", mm.group(1))]
        if len(v) < 8 or len(v) % 2: continue
        i = mm.start(); j = svg.rfind('<g data-st="', 0, i); M = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0); stn = None
        if j >= 0 and svg.count("<g", j, i) - svg.count("</g>", j, i) > 0:
            kopf = svg[j:svg.index(">", j)]
            t = re.search(r'transform="([^"]*)"', kopf); M = OI._matrix(t.group(1) if t else "")
            stn = re.search(r'data-st="([^"]*)"', kopf).group(1)
        a, b, c, d, e, f = M
        q = list(zip(v[0::2], v[1::2]))[1:-1]          # ohne die beiden Flügelenden (auch ausgerundete Klammern der Linien-Regionen)
        x, y = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
        erg.append(dict(x=a * x + c * y + e, y=b * x + d * y + f, st=stn))
    return erg


def _dist_pl(p, pts):
    best = 1e9
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((p[0] - x1) * dx + (p[1] - y1) * dy) / L))
        best = min(best, math.hypot(p[0] - x1 - t * dx, p[1] - y1 - t * dy))
    return best


def plan_pruefen(name, svg, ST):
    L, _ = OI.lesen(svg)
    D = set().union(*[l["ways"] for l in L]) if L else set()
    P = portale(svg); frei = list(range(len(P))); bef = []; stellen = []; fehl = []
    SD = []                                          # gezeichnete Stellen mit ihren Orten
    for s in ST:
        if not (s["tunnel"] & D and s["aussen"] & D): continue
        einz_t = [l for l in L if l["ways"] & s["tunnel"] and len(l["ways"]) <= 2]
        einz_a = [l for l in L if l["ways"] & s["aussen"] and len(l["ways"]) <= 2]
        orte = []                                    # je Gleis der Stelle: gemeinsames Ende von Tunnel-Way und Gleis ohne Tunnel
        for lt in einz_t:
            best = None
            for la in einz_a:
                for p in (lt["pts"][0], lt["pts"][-1]):
                    for q in (la["pts"][0], la["pts"][-1]):
                        dd = math.dist(p, q)
                        if dd < 8 and (best is None or dd < best[0]): best = (dd, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))
            if best and all(math.dist(best[1], o) > 3 for o in orte): orte.append(best[1])
        lin = [l for l in L if l["ways"] & (s["tunnel"] | s["aussen"])]
        SD.append((s, orte, lin))
    # Stelle, deren Tunnel-Way der Plan nicht zeichnet (Planrand am Portal): eine Klammer am Ende des Gleises ohne Tunnel gilt
    # als ihr Portal (kein PT3), gefordert wird sie hier nicht
    for s in ST:
        if s["tunnel"] & D or not (s["aussen"] & D): continue
        for l in L:
            if not (l["ways"] & s["aussen"]) or len(l["ways"]) > 2: continue
            for i in list(frei):
                if any(math.dist((P[i]["x"], P[i]["y"]), q) <= 25 for q in (l["pts"][0], l["pts"][-1])):
                    frei.remove(i); stellen.append(dict(stelle=s["id"], name=sorted(s["name"])[:1], ort=None, orte=0, portale=[i],
                                                        laenge=round(s["laenge"]), gruppen=sorted(s["gruppen"]), planrand=True))
    # jede Klammer zur Stelle mit dem nächsten Ort (≤ 25 px); Stellen ohne Ort (freie Strecke): nächste freie Klammer auf der Linie
    zu = collections.defaultdict(list)
    for i, pp in enumerate(P):
        if i not in frei: continue
        best = None
        for k, (s, orte, lin) in enumerate(SD):
            for o in orte:
                dd = math.dist((pp["x"], pp["y"]), o)
                if dd <= 25 and (best is None or dd < best[0]): best = (dd, k)
        if best: zu[best[1]].append(i); frei.remove(i)
    for k, (s, orte, lin) in enumerate(SD):
        nimm = zu.get(k, [])
        if not nimm and not orte and lin:
            kand = sorted((min(_dist_pl((P[i]["x"], P[i]["y"]), l["pts"]) for l in lin), i) for i in frei)
            kand = [t for t in kand if t[0] <= 12]
            if kand: nimm = [kand[0][1]]; frei.remove(kand[0][1])
        e = dict(stelle=s["id"], name=sorted(s["name"])[:1], ort=[round(v, 1) for v in orte[0]] if orte else None, orte=len(orte),
                 portale=nimm, laenge=round(s["laenge"]), gruppen=sorted(s["gruppen"]))
        stellen.append(e)
        xy = orte[0] if orte else (lin[0]["pts"][0] if lin else (None, None))
        if not nimm: fehl.append((s, e, xy)); continue
        for i in nimm:
            if any(math.dist((P[i]["x"], P[i]["y"]), (P[j]["x"], P[j]["y"])) <= 4 for j in nimm if j < i):
                bef.append(dict(regel="PT4", stelle=s["id"], x=round(P[i]["x"], 1), y=round(P[i]["y"], 1), text=f'Portal doppelt an OSM-Knoten {s["id"]}'))
    # PT1 nur für Tunnel, die der Plan zeichnen soll: ab 400 m (Detailgrad wie netz_lage) oder ein anderes Portal desselben
    # Tunnels ist gezeichnet («jedes Portal hat ein Gegenstück», Daniel 20.12.)
    gez = {g for e in stellen if e["portale"] for g in e["gruppen"]}
    for s, e, xy in fehl:
        if s["laenge"] < 400 and not (s["gruppen"] & gez): continue
        bef.append(dict(regel="PT1", stelle=s["id"], x=round(xy[0], 1) if xy[0] is not None else None, y=round(xy[1], 1) if xy[1] is not None else None,
                        text=f'Portal fehlt: {"/".join(sorted(s["name"])) or "Tunnel"} {round(s["laenge"])} m (OSM-Knoten {s["id"]}, Tunnel-Way {min(s["tunnel"])})'
                             + (" – Gegenstück gezeichnet" if s["gruppen"] & gez else "")))
    for i in frei:
        bef.append(dict(regel="PT3", x=round(P[i]["x"], 1), y=round(P[i]["y"], 1), text="Portal ohne OSM-Portalstelle" + (f' (Bahnhofplan {P[i]["st"]})' if P[i]["st"] else "")))
    return dict(plan=name, stellen=stellen, portale=len(P), befunde=bef)


if __name__ == "__main__":
    PL, OSM, OUT = arg("--plaene"), arg("--osm"), arg("--out")
    os.makedirs(OUT, exist_ok=True)
    ST = osm_stellen(OSM)
    print(f"Portalstellen in OSM: {len(ST)}")
    zus = {}
    for f in sorted(glob.glob(os.path.join(PL, "*.svg"))):
        name = os.path.basename(f)[:-4]
        if name in WERKZEUG: continue
        J = plan_pruefen(name, open(f).read(), ST)
        json.dump(J, open(os.path.join(OUT, name + ".json"), "w"), ensure_ascii=False, indent=1)
        zus[name] = collections.Counter(b["regel"] for b in J["befunde"]); zus[name]["stellen"] = len(J["stellen"]); zus[name]["portale"] = J["portale"]
        if J["befunde"] or J["stellen"]:
            print(f'{name:28s} Stellen {len(J["stellen"]):3d} Portale {J["portale"]:3d} ' + " ".join(f"{k} {v}" for k, v in sorted(zus[name].items()) if k.startswith("PT")))
    json.dump(zus, open(os.path.join(OUT, "zusammenfassung.json"), "w"), indent=1)

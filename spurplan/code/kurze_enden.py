"""Kurze Reste von Nebengleisen gehören ganz zum Bahnhof, nicht angebundene OSM-Reste fallen weg (REGELN 3.6, Pins 3u9s und ypqg, 1.1.2027).

Der Ausschnitt eines Bahnhofs hört an seinem Kreis oder an der Grenze zum Nachbarn auf. Lag dahinter nur noch ein kurzes Stück bis zum
Prellbock (Yvonand 128 m, Grenchen Süd 68 m), stand im Plan ein Pfeil, als ginge dort eine Anlage weiter.

  ergaenze(el, ch)        holt zu einem Ausschnitt (Liste der OSM-Elemente) die kurzen Reste aus den vollständigen Daten
  lose_stuecke(...)       Ways ohne jede Verbindung zum Netz
  python3 kurze_enden.py <werkstatt/…/region_x.json> --daten schweiz_bahn.json.gz     bestehende Ausschnitte nachführen
"""
import collections, gzip, json, math, os, sys

REST_M = 700             # so viel Gleis darf hinter dem Rand höchstens noch kommen
REST_ENDEN = 3           # … mit höchstens so vielen Gleisenden
REST_WEIT_M = 150        # … und höchstens so weit neben dem nächsten Streckengleis
GRUPPE_M = 150           # Reste, die näher beieinander beginnen, zählen zusammen (Studen: vier Gleise eines Werks bleiben ein Pfeil)
GRUPPE_LANG_M = 500      # … und dürfen zusammen höchstens so lang sein
FELD_M = 400             # liegt ein grosses Gleisfeld so nah (Brugg, Egerkingen), steht der Prellbock am Rand des Ausschnitts; sonst kommt der Rest ganz in den Plan
LUECKE_M = 30             # eine Verbindung bis zu dieser Länge wird auch neben einem grossen Gleisfeld geschlossen (Oberbuchsiten Süd 24 m)
REST_UEBER_M = 400       # so weit dürfen Reste mit mehreren Gleisenden über die Strecke im Ausschnitt hinausreichen (Othmarsingen 391 m)
VERB_UEBER_M = 100       # … eine Verbindung zweier Gleise höchstens so weit (Wangen an der Aare 52 m; Brugg 141 m führt in ein anderes Feld)
REST_KURZ_M = 150        # … ausser das Stück ist so kurz, dass es in jedem Fall fertig gezeichnet wird (Egerkingen Nord 111 m)
GLEIS = {"rail", "narrow_gauge", "light_rail"}

class Schweiz:
    """Gleise der vollständigen Daten: Ways, Knoten, Nachbarschaft"""
    def __init__(self, D):
        self.w = {e["id"]: e for e in D if e["type"] == "way" and "geometry" in e and e.get("tags", {}).get("railway") in GLEIS}
        self.n = {e["id"]: e for e in D if e["type"] == "node" and e.get("tags", {}).get("railway") in ("switch", "buffer_stop", "railway_crossing", "derail")}
        self.ll, self.an, self.haupt = {}, collections.defaultdict(set), set()
        self.raster = collections.defaultdict(list)        # Stücke der Streckengleise je Feld von rund 1 km
        for i, e in self.w.items():
            strecke = not e["tags"].get("service") and e["tags"].get("usage") != "industrial"
            for n, g in zip(e["nodes"], e["geometry"]):
                self.ll[n] = g; self.an[n].add(i)
                if strecke: self.haupt.add(n)
            if strecke:
                for a, b in zip(e["geometry"], e["geometry"][1:]):
                    for f in {(round(g["lat"] * 100), round(g["lon"] * 70)) for g in (a, b)}: self.raster[f].append((a, b))
        self.fest = collections.Counter(n for e in D if e["type"] == "way" and e.get("tags", {}).get("railway") not in (None, "platform")
                                        for i, n in enumerate(e.get("nodes", [])) for _ in range(1 if i in (0, len(e["nodes"]) - 1) else 2))      # 1 = Gleisende
    def m(self, a, b):
        p, q = self.ll[a], self.ll[b]
        return math.hypot((p["lat"] - q["lat"]) * 110540, (p["lon"] - q["lon"]) * 111320 * math.cos(math.radians(p["lat"])))
    def abstand_strecke(self, n):
        p = self.ll[n]; q_ = 111320 * math.cos(math.radians(p["lat"])); best = 1e9; f = (round(p["lat"] * 100), round(p["lon"] * 70))
        for a, b in [s for i in (-1, 0, 1) for j in (-1, 0, 1) for s in self.raster.get((f[0] + i, f[1] + j), ())]:
            ax, ay = (a["lon"] - p["lon"]) * q_, (a["lat"] - p["lat"]) * 110540; dx, dy = (b["lon"] - a["lon"]) * q_, (b["lat"] - a["lat"]) * 110540
            t = max(0.0, min(1.0, -(ax * dx + ay * dy) / ((dx * dx + dy * dy) or 1.0))); best = min(best, math.hypot(ax + t * dx, ay + t * dy))
        return best

def _ist_gleis(e): return e["type"] == "way" and e.get("tags", {}).get("railway") in GLEIS and "geometry" in e

def ergaenze(el, ch):
    """Ausschnitt el ergänzen. Gibt (neue Liste, Gleisenden, Ways der Reste) zurück; ohne kurze Reste el unverändert."""
    gl = [e for e in el if _ist_gleis(e)]
    innen = {n for e in gl for n in e["nodes"] if n > 0}
    echt = lambda e: e["id"] if e["id"] in ch.w else e["id"] // 100 if e["id"] // 100 in ch.w else None
    stuecke = collections.defaultdict(list)
    for e in gl: stuecke[echt(e)].append(e)
    start = []                            # (innerer Knoten, erster Knoten dahinter, Way)
    for e in gl:
        b = echt(e)
        if b is None or not e["tags"].get("service"): continue
        ns = ch.w[b]["nodes"]
        for rand, k in ((e["nodes"][0], 1), (e["nodes"][-1], -1)):
            if rand >= 0: continue
            pos = [n for n in e["nodes"][::k] if n > 0 and n in ns]
            if not pos: continue
            i = ns.index(pos[0]); j = i - k
            if 0 <= j < len(ns): start.append((pos[0], ns[j], b))
    weiter = {e["id"] for e in el if e["type"] == "node" and e.get("tags", {}).get("anschluss") == "weiter"}
    for n in weiter & set(ch.an):
        for b in ch.an[n] - set(stuecke):
            ns = ch.w[b]["nodes"]; i = ns.index(n)
            if ch.w[b]["tags"].get("service"): start += [(n, ns[j], b) for j in (i - 1, i + 1) if 0 <= j < len(ns)]
    spur = lambda e: e["tags"].get("spur") or e["tags"].get("gauge", "1435")
    nur_schmal = all(spur(e) != "1435" for e in gl)           # Plan ohne reine Normalspur: ein Normalspurgleis kommt nur als Verbindung zweier Gleise dazu (Felsberg 970114208, Pin rsh2)
    strecke = [g for e in gl if not e["tags"].get("service") for g in e["geometry"]]
    def ueber(kn):                        # weitester Abstand der Knoten von der Strecke im Ausschnitt
        r = 0.0
        for n in kn:
            p = ch.ll[n]; q_ = 111320 * math.cos(math.radians(p["lat"]))
            r = max(r, min((math.hypot((g["lat"] - p["lat"]) * 110540, (g["lon"] - p["lon"]) * q_) for g in strecke), default=1e9))
        return r
    teile, schon, gross, dazu, kanten_ok, verb = [], set(), [], set(), set(), []
    am_rand, teil_ways = {}, set()        # Rest neben einem grossen Feld: Knoten am Rand -> Ways dahinter
    for n0, n1, b0 in start:
        if n1 in schon | dazu: continue
        kanten, offen, kn, L, gut = set(), [(n0, n1, b0)], set(), 0.0, True; strecke_nah = normal = False
        while offen and gut:
            a, n, b = offen.pop(); k = (b, min(a, n), max(a, n))
            if k in kanten: continue
            kanten.add(k); L += ch.m(a, n)
            if L > REST_M: gut = False; break
            if n in innen: continue                 # mündet wieder in ein Gleis des Ausschnitts
            if nur_schmal and spur(ch.w[b]) == "1435": normal = True
            if n in ch.haupt: gut = False; strecke_nah = L <= REST_KURZ_M; break     # hängt an einer anderen Strecke
            kn.add(n)
            for b2 in ch.an[n]:
                ns = ch.w[b2]["nodes"]; i = ns.index(n)
                offen += [(n, ns[j], b2) for j in (i - 1, i + 1) if 0 <= j < len(ns) and ns[j] != a]
        enden = [n for n in kn if ch.fest[n] == 1]
        if normal and enden: gross.append(n0); continue
        if strecke_nah and not kn: continue            # führt gleich auf die Strecke: kein Gleisfeld (Chur Gl. 37, Pin 0h19)
        if not gut or not kn: gross.append(n0); continue
        if len(enden) > REST_ENDEN: gross.append(n0); continue
        if L > REST_KURZ_M and max(ch.abstand_strecke(n) for n in kn) > REST_WEIT_M: gross.append(n0); continue
        if len(enden) != 1 and ueber(kn) > (REST_UEBER_M if enden else VERB_UEBER_M): gross.append(n0); continue
        if not enden: schon |= kn; verb.append((n0, kn, kanten, L)); continue          # Verbindung zwischen zwei Gleisen des Ausschnitts (Oberbuchsiten, Wangen an der Aare)
        schon |= kn; teile.append(dict(n0=n0, kn=kn, kanten=kanten, L=L, enden=len(enden)))
    for n0, kn, kanten, L in verb:
        if L <= LUECKE_M or not any(ch.m(n0, n) < GRUPPE_M for n in gross): dazu |= kn; kanten_ok |= kanten
    while teile:
        g = [teile.pop()]
        for t in g:
            for u in [u for u in teile if ch.m(t["n0"], u["n0"]) < GRUPPE_M]: teile.remove(u); g.append(u)
        if any(ch.m(t["n0"], n) < GRUPPE_M for t in g for n in gross): continue           # Teil einer grösseren Anlage
        if len(g) > 1 and sum(t["L"] for t in g) > GRUPPE_LANG_M or sum(t["enden"] for t in g) > REST_ENDEN: continue
        for t in g:
            if t["enden"] == 1 and any(ch.m(t["n0"], n) < FELD_M for n in gross): am_rand[t["n0"]] = t; teil_ways |= {k[0] for k in t["kanten"]}
            else: dazu |= t["kn"]; kanten_ok |= t["kanten"]
    # Ein einzelnes Gleis neben einem grossen Feld, das gleich hinter dem Rand endet: nur der Prellbock kommt dazu
    rand_enden = []
    if am_rand:
        for e in gl:
            for i, k in ((0, 1), (-1, -1)):
                if e["nodes"][i] < 0 and next((n for n in e["nodes"][::k] if n > 0), None) in am_rand and echt(e) in teil_ways: rand_enden.append(e["nodes"][i])
        el = [dict(e, tags=dict(e["tags"], anschluss="ende")) if e["type"] == "node" and e["id"] in am_rand and e["id"] in weiter
              and all(b in stuecke or b in teil_ways for b in ch.an[e["id"]]) else e for e in el]
    if not dazu: return el, sorted(rand_enden), set()
    alle = innen | dazu; betroffen = {k[0] for k in kanten_ok}; neu = []
    muster = next((e["tags"] for b in betroffen for e in stuecke.get(b, [])), None)
    for e in el:
        if _ist_gleis(e) and echt(e) in betroffen: continue
        if e["type"] == "node" and e["id"] in weiter and e["tags"].get("anschluss") and not any(b not in betroffen and b not in stuecke for b in ch.an[e["id"]]):
            e = dict(e, tags={k: v for k, v in e["tags"].items() if k != "anschluss"})
            if len(e["tags"]) == 0: continue
        neu.append(e)
    for b in sorted(betroffen):
        w = ch.w[b]; alt = stuecke.get(b, []); tags = dict(alt[0]["tags"]) if alt else dict(w["tags"])
        if not alt and muster: tags.update({k: muster[k] for k in ("railway", "spur") if k in muster})
        # zusammenhängende Stücke des Ways neu: alle Kanten der alten Stücke und der Reste; künstliche Randknoten bleiben, wo nichts dazukommt
        geo = {n: g for e in alt for n, g in zip(e["nodes"], e["geometry"])}
        da = {(min(x, y), max(x, y)) for e in alt for x, y in zip(e["nodes"], e["nodes"][1:])} | {(k[1], k[2]) for k in kanten_ok if k[0] == b}
        lauf, stk = [], []
        for i, n in enumerate(w["nodes"]):
            if lauf and (min(lauf[-1], n), max(lauf[-1], n)) in da: lauf.append(n)
            else:
                if len(lauf) > 1: stk.append(lauf)
                lauf = [n]
        if len(lauf) > 1: stk.append(lauf)
        for e in alt:                        # Rand am anderen Ende des Ways erhalten
            for s in stk:
                for k in (0, -1):
                    if e["nodes"][k] < 0:
                        q = e["nodes"][1] if k == 0 else e["nodes"][-2]
                        if q > 0 and s[k] == q and q not in dazu and not any(k_[0] == b and q in k_[1:] for k_ in kanten_ok):
                            s.insert(0, e["nodes"][0]) if k == 0 else s.append(e["nodes"][-1])
        for k, s in enumerate(stk):
            neu.append(dict(w, id=b if k == 0 else b * 100 + k, tags=tags, nodes=s, geometry=[geo.get(n) or ch.ll[n] for n in s]))
    hat = {e["id"] for e in neu if e["type"] == "node"}
    neu += [ch.n[n] for n in sorted(dazu) if n in ch.n and n not in hat]
    return neu, sorted(rand_enden) + sorted(n for n in dazu if ch.fest[n] == 1), betroffen

def fremde_teile(el, reste, ch):
    """Ausschnitt des Nachbarn ohne die Stücke, die jetzt ganz zu einem anderen Bahnhof gehören (dort hängen sie an keinem Gleis)"""
    return [e for e in el if not (_ist_gleis(e) and (e["id"] in reste or e["id"] not in ch.w and e["id"] // 100 in reste))]

def lose_stuecke(D, ids, grenze=5000):
    """Ways aus ids, deren zusammenhängendes Gleisstück nirgends ans Netz anschliesst (Pin ypqg: «nicht angebunden ignorieren»). Ausnahmen:
    Liniennummer oder Streckengleis, mehr als grenze m, Gleise an einer Schiebebühne oder vor einer Drehscheibe (Lücke in OSM)."""
    an = collections.defaultdict(list); wy = {}; buehne = []
    for e in D:
        if e["type"] != "way" or "geometry" not in e: continue
        r = e.get("tags", {}).get("railway")
        if r in (None, "platform", "disused", "abandoned", "razed", "dismantled", "proposed"): continue        # ein stillgelegtes Gleis verbindet nicht (Gl. 12 am HB Zürich)
        wy[e["id"]] = e
        for n in set(e["nodes"]): an[n].append(e["id"])
        if r in ("traverser", "turntable") or any(k in e["tags"].get("note", "").lower() for k in ("shifting", "traverser", "schiebeb")): buehne.append(e)
    def lg(e): return sum(math.hypot((p["lat"] - q["lat"]) * 110540, (p["lon"] - q["lon"]) * 111320 * math.cos(math.radians(p["lat"]))) for p, q in zip(e["geometry"], e["geometry"][1:]))
    weg, gesehen, lose = set(), set(), []
    for i in ids:
        if i in gesehen or i not in wy: continue
        teil, st, L, frei = set(), [i], 0.0, True
        while st:
            b = st.pop()
            if b in teil: continue
            t = wy[b]["tags"]; L += lg(wy[b])
            if t["railway"] not in GLEIS or t.get("usage") in ("main", "branch") or t.get("ref") and not t.get("service") or L > grenze or b in gesehen: frei = False; break
            teil.add(b); st += [v for n in wy[b]["nodes"] for v in an[n] if v not in teil]
        gesehen |= teil
        if frei: weg |= teil; lose.append(teil)
    pkt = lambda b: [(g["lat"], g["lon"]) for g in (wy[b] if isinstance(b, int) else b)["geometry"]]
    def nah(a, c, m=15):          # Abstand der Endpunkte und Zwischenpunkte
        pa, pc = pkt(a), pkt(c)
        for x in (pa[0], pa[-1]):
            q = 111320 * math.cos(math.radians(x[0]))
            for u, v in zip(pc, pc[1:]):
                ux, uy, dx, dy = (u[1] - x[1]) * q, (u[0] - x[0]) * 110540, (v[1] - u[1]) * q, (v[0] - u[0]) * 110540
                t = max(0.0, min(1.0, -(ux * dx + uy * dy) / ((dx * dx + dy * dy) or 1.0)))
                if math.hypot(ux + t * dx, uy + t * dy) < m: return True
        return False
    rand = [e["id"] for e in buehne]
    while rand:                                # an der Bühne liegen die Gleise nebeneinander: vom nächsten aus der Reihe nach
        t_ = [t for t in lose if any(nah(b, r) or nah(r, b) for b in t for r in rand)]
        if not t_: break
        for t in t_: weg -= t; lose.remove(t); rand += list(t)
    return weg

if __name__ == "__main__":
    KF = sys.argv[1]; WS = os.path.dirname(os.path.abspath(KF)); DAT = sys.argv[sys.argv.index("--daten") + 1]
    D = json.load(gzip.open(DAT)); D = D["elements"] if "elements" in D else D
    ch = Schweiz(D); lies = lambda p: json.load(open(p)) if os.path.exists(p) else {}
    alle = {b: lies(os.path.join(WS, f"{b}.json")) for b in lies(KF)["bahnhoefe"]}; alle = {b: d for b, d in alle.items() if d}
    lose = lose_stuecke(D, sorted({e["id"] for d in alle.values() for e in d["elements"] if _ist_gleis(e) and e["tags"].get("service")}))
    vorher = {b: d["elements"] for b, d in alle.items()}; enden = {}
    for b, d in alle.items(): d["elements"] = [e for e in d["elements"] if not (e["type"] == "way" and e["id"] in lose)]
    for b, d in alle.items():
        d["elements"], enden[b], reste = ergaenze(d["elements"], ch)
        if reste:
            print(b, "| Reste", sorted(reste))
            for b2, d2 in alle.items():
                if b2 != b: d2["elements"] = fremde_teile(d2["elements"], reste, ch)
    for b, d in alle.items():
        if d["elements"] == vorher[b] and not enden[b]: continue
        print("geändert:", b, "| lose weg", sorted({e["id"] for e in vorher[b]} & lose))
        json.dump(d, open(os.path.join(WS, f"{b}.json"), "w"), ensure_ascii=False)
        if enden[b]:
            fp = os.path.join(WS, f"{b}_fern.json"); fern = lies(fp)
            fern["_gleisenden"] = sorted(set(fern.get("_gleisenden", [])) | set(enden[b])); json.dump(fern, open(fp, "w"), ensure_ascii=False)

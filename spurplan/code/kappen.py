"""Einmündende Gleisenden ohne Knubbel (T0, Fehlerart Gleis auf Gleis «GGk», 17.12.2026, REGELN 1.6).

Zeichenregel für alle Pläne (ein Codeweg, im letzten Schritt jedes Plans, `feedback/bauen.py` vor der Seite):
ein Gleisende, das in ein anderes Gleis mündet (kein Prellbock, kein Pfeil, kein Stoss zweier Stücke) und dort schon auf
dessen Mittellinie liegt (≤ 1 px) und an einer OSM-Weiche der ID-Schicht (≤ 8 px), endet so weit im
Strich des anderen Gleises, dass seine runde Endkappe nicht daneben heraussticht. Liegt die Kappe neben dem anderen
Strich (gemessen wie GGk in `id_topologie.py`: Kappe minus eigener Strich minus alle Nachbarstriche), wird das letzte
Stück des Gleises (gerade oder Ausrundung) um das kleinste Mass gekürzt (höchstens 2,5 Strichbreiten), bei dem die Kappe im Nachbarstrich
liegt und das Ende das Gleis noch berührt. Topologie bleibt gleich (das Ende berührt dasselbe Gleis); nur das sichtbare
Überstehen fällt weg. Ein Ende > 1 px neben dem Gleis oder ohne Weiche bleibt unverändert (Fehler nach REGELN 1.6, oft eine
falsche Einmündung: Aarau Gl. links nicht eingebunden e066, Solothurn) – die Kürzung würde ihn nur verstecken. Geändert wird nur das Attribut d der betroffenen Pfade (Text sonst byte-gleich).

  python3 kappen.py <ein.svg> [<aus.svg>]      # Zahl der gekürzten Enden auf stderr
  import kappen; svg, n = kappen.kuerzen(svg)
"""
import math, re, sys
import xml.etree.ElementTree as ET
import numpy as np
from svgpathtools import parse_path, Line, Path
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

TRACK = {"#00862f", "#111", "#111111", "#000", "#9a5b1e", "#9a5b1f"}   # wie grundpruefung.py
MAX_W = 2.5          # höchstens so viele Strichbreiten kürzen


def _mat(tr):
    M = np.eye(3)
    for f, a in re.findall(r"(\w+)\(([^)]*)\)", tr or ""):
        v = [float(x) for x in re.split(r"[ ,]+", a.strip()) if x]
        if f == "translate": T = np.array([[1, 0, v[0]], [0, 1, v[1] if len(v) > 1 else 0], [0, 0, 1]])
        elif f == "scale": T = np.diag([v[0], v[1] if len(v) > 1 else v[0], 1])
        elif f == "rotate":
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            T = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
            if len(v) == 3: T = np.array([[1, 0, v[1]], [0, 1, v[2]], [0, 0, 1]]) @ T @ np.array([[1, 0, -v[1]], [0, 1, -v[2]], [0, 0, 1]])
        elif f == "matrix": T = np.array([[v[0], v[2], v[4]], [v[1], v[3], v[5]], [0, 0, 1]])
        else: continue
        M = M @ T
    return M


def _lesen(root):
    """Gleisstriche wie grundpruefung.lesen (gleiche Auswahl), mit Element, Subpfad und Matrix; Prellböcke; Pfeilspitzen."""
    lin, punkte, pfeile, weichen = [], [], [], []

    def walk(el, M, st):
        if el.get("class") == "befund": return
        tag = el.tag.split("}")[-1]
        M = M @ _mat(el.get("transform")); st = dict(st)
        for k in ("stroke", "stroke-width", "fill", "stroke-opacity", "stroke-dasharray"):
            if el.get(k) is not None: st[k] = el.get(k)
        tp = lambda z: (M @ np.array([z.real, z.imag, 1.0]))[:2]
        if tag == "text": return
        if tag == "ellipse" and el.get("data-t") == "switch":                       # OSM-Weiche aus der ID-Schicht
            weichen.append(tp(complex(float(el.get("cx", 0)), float(el.get("cy", 0)))))
        if tag == "circle": punkte.append(tp(complex(float(el.get("cx", 0)), float(el.get("cy", 0)))))
        if tag == "path" and el.get("d") and el.get("data-perron") is None:
            try: P = parse_path(el.get("d"))
            except Exception: P = None
            col = (st.get("stroke") or "").lower(); fill = (st.get("fill") or "none").lower()
            if P is None: pass
            elif el.get("data-pfeil") is not None or (fill in TRACK and col in ("", "none")):
                for s in P: pfeile.append(tp(s.start))
                if len(P): pfeile.append(tp(P[-1].end))
            elif col in TRACK and fill == "none" and not st.get("stroke-dasharray"):
                subs = list(P.continuous_subpaths())
                L = sum(s.length() for s in P)
                if not (float(st.get("stroke-opacity", "1")) < 0.9 or (len(subs) == 1 and L < 9 and any(not isinstance(s, Line) for s in P))):
                    w = float(st.get("stroke-width") or 1) * math.sqrt(abs(np.linalg.det(M[:2, :2])))
                    for si, sub in enumerate(subs):
                        echt = []
                        for seg in sub:
                            if seg.length() < 0.05: continue
                            r = [seg.start, seg.end] if isinstance(seg, Line) else [seg.point(t) for t in np.linspace(0, 1, 9)]
                            for z in r:
                                p = tp(z)
                                if not echt or np.linalg.norm(p - echt[-1]) > 0.05: echt.append(p)
                        if len(echt) >= 2 and LineString(echt).length >= 0.5:
                            lin.append(dict(el=el, si=si, M=M, w=w, echt=np.array(echt)))
        for ch in el: walk(ch, M, st)

    walk(root, np.eye(3), {})
    return lin, punkte, pfeile, weichen


def _rest_weg(sub, seg, k):
    """Stücke ohne Länge vor dem neuen Ende entfernen (mit runder Kappe blieben sie als Punkt stehen, Solothurn 1100/474)"""
    i = next(n for n, s_ in enumerate(sub) if s_ is seg)
    if k == 0: del sub[:i]
    else: del sub[i + 1:]


def _knubbel(e, i, wA, G, lin, baum, eigen):
    """Fläche der Kappe am Punkt e, die weder auf dem eigenen Strich noch auf einem Nachbarstrich liegt (GGk)."""
    disc = Point(e).buffer(wA / 2, 32)
    frei = disc.difference(eigen.buffer(wA / 2, cap_style=2))
    for j in baum.query(Point(e).buffer(wA + 8)):
        j = int(j)
        if j != i: frei = frei.difference(G[j].buffer(lin[j]["w"] / 2, 16))
    if frei.is_empty or frei.area < 0.12 * disc.area: return False
    cs = frei.exterior.coords if frei.geom_type == "Polygon" else [c for g in frei.geoms for c in g.exterior.coords]
    return max(Point(e).distance(Point(c)) for c in cs) >= wA / 2 - 0.05


def kuerzen(svg_text):
    try: root = ET.fromstring(svg_text)
    except ET.ParseError: return svg_text, 0
    lin, punkte, pfeile, weichen = _lesen(root)
    if not lin: return svg_text, 0
    G = [LineString(l["echt"]) for l in lin]
    baum = STRtree(G)
    neu = {}                                   # Element -> Liste neuer Subpfade
    n = 0
    for i, l in enumerate(lin):
        q = l["echt"]; wA = l["w"]
        for k in (0, -1):
            e = q[k]
            if any(np.linalg.norm(e - p) < 4.5 for p in punkte): continue                  # Prellbock
            if any(np.linalg.norm(e - p) < 7 for p in pfeile): continue                    # Pfeil
            E = Point(e); ziel = None; stoss = False; dicker = False
            for j in baum.query(E.buffer(8)):
                j = int(j)
                if j == i: continue
                if G[j].distance(E) > (wA + lin[j]["w"]) / 2 + 0.3: continue
                qb = lin[j]["echt"]
                if min(np.linalg.norm(e - qb[0]), np.linalg.norm(e - qb[-1])) <= 1.5: stoss = True
                if lin[j]["w"] >= wA - 0.3: dicker = True
                ziel = j if ziel is None or G[j].distance(E) < G[ziel].distance(E) - 1e-6 else ziel
            # Stoss zweier Enden: die Kappe liegt sonst auf dem Folgestück; steht sie frei (24.12.2026, Solothurn 1446/366), wird gekürzt.
            # Dickenwechsel (nur dünnere Gleise am Ende) ist zulässig (REGELN 1.6).
            if ziel is None or not dicker or (stoss and not _knubbel(e, i, wA, G, lin, baum, G[i])): continue
            # nur die sichtbare Kappe: das Ende liegt schon auf dem Gleis (≤ 1 px, REGELN 1.6) und an einer OSM-Weiche (≤ 8 px).
            # Liegt es weiter daneben oder ohne Weiche, ist es ein Gleisende neben dem Gleis (Topologie) – bleibt Befund.
            # Ausnahme (24.12.2026, Solothurn 1100/474): läuft das Gleis selbst durch das andere hindurch und endet gleich dahinter, ist das Überstand.
            if G[ziel].distance(E) > 1.0 and not (G[ziel].distance(E) <= 2.5 and G[i].intersects(G[ziel])): continue
            if not stoss and not any(np.linalg.norm(e - w_) <= 8.0 for w_ in weichen): continue
            if not _knubbel(e, i, wA, G, lin, baum, G[i]): continue
            # letztes Segment des Subpfads am Ende k muss gerade sein
            el = l["el"]
            if el not in neu: neu[el] = [Path(*s) for s in parse_path(el.get("d")).continuous_subpaths()]
            sub = neu[el][l["si"]]
            segs = [s for s in sub if s.length() >= 0.05]
            seg = segs[0] if k == 0 else segs[-1]
            M = l["M"]; tp = lambda z: (M @ np.array([z.real, z.imag, 1.0]))[:2]
            Lw = float(sum(np.linalg.norm(tp(seg.point(t1)) - tp(seg.point(t0))) for t0, t1 in zip(np.linspace(0, 1, 17), np.linspace(0, 1, 17)[1:])))
            if Lw < 1.0: continue
            smax = min(MAX_W * wA, Lw - 0.5)
            qq = q if k == 0 else q[::-1]
            pin = tp(seg.end if k == 0 else seg.start)                            # inneres Ende des Segments
            jn = int(np.argmin([np.linalg.norm(z - pin) for z in qq[:12]]))
            gut = fund = None
            for s_ in np.arange(0.25, smax + 1e-9, 0.25):
                t = s_ / Lw if isinstance(seg, Line) else seg.ilength(seg.length() * s_ / Lw, s_tol=1e-6) if hasattr(seg, "ilength") else s_ / Lw
                t = float(min(max(t, 0.0), 1.0)); t = t if k == 0 else 1.0 - t
                p = tp(seg.point(t))
                if G[ziel].distance(Point(p)) > (wA + lin[ziel]["w"]) / 2 + 0.3: break
                if not _knubbel(p, i, wA, G, lin, baum, LineString([tp(seg.point(u)) for u in (np.linspace(t, 1, 9) if k == 0 else np.linspace(t, 0, 9))] + list(qq[jn + 1:]))):
                    if fund is None: fund = s_                                    # 0,5 px Reserve (Prüfung tastet anders ab)
                    if s_ >= fund + 0.5: gut = t; break
                elif fund is not None: fund = None
            if gut is None: continue
            idx = sub.index(seg)
            if isinstance(seg, Line): sub[idx] = Line(seg.point(gut), seg.end) if k == 0 else Line(seg.start, seg.point(gut))
            else: sub[idx] = seg.cropped(gut, 1.0) if k == 0 else seg.cropped(0.0, gut)
            _rest_weg(sub, sub[idx], k)
            n += 1
    if not n: return svg_text, 0
    # nur d der geänderten Pfade ersetzen (k-tes Vorkommen eines d-Textes = k-tes Element mit diesem d in Dokumentreihenfolge)
    reihen = {}
    for el in root.iter():
        d = el.get("d")
        if d is not None: reihen.setdefault(d, []).append(el)
    out = svg_text
    for d, els in reihen.items():
        if not any(e in neu for e in els): continue
        teile = out.split(f'd="{d}"')
        if len(teile) - 1 != len(els): continue                                          # Text weicht ab: nicht anfassen
        stuecke = [teile[0]]
        for e, rest in zip(els, teile[1:]):
            dn = d if e not in neu else " ".join(p.d() for p in neu[e])
            stuecke.append(f'd="{dn}"' + rest)
        out = "".join(stuecke)
    return out, n


def ausrichten(svg_text, max_m=15.0):
    """Gerades Stück über den Anfang einer Ausrundung hinaus (REGELN 1.6, T0 17.12.2026, GGk > 1 px): ein Gleisende liegt 1–4 px
    neben einem Gleis, dessen Ausrundung die Ecke abschneidet, an der das Ende ansetzt. Läuft das andere Gleis auf der Achse des
    geraden letzten Stücks in dieselbe Richtung weiter (Tangentenpunkt: Ende des anderen Gleises oder Beginn seines geraden Stücks
    nach der Ausrundung, Abweichung ≤ 0,35 px quer), wird das Ende auf diesen Punkt gelegt (kürzen oder verlängern, ≤ max_m px).
    Ist das eigene gerade Stück dafür zu kurz, wird umgekehrt das gerade Ende des anderen Gleises auf dieses Ende gelegt.
    Danach stossen die Gleise sauber aneinander; sie berühren sich wie vorher (Topologie gleich). Prellböcke, Pfeile, Enden, die
    schon auf einem Gleis liegen (≤ 1 px), und Enden ohne solche Tangente bleiben unverändert (Befund GGk bleibt)."""
    try: root = ET.fromstring(svg_text)
    except ET.ParseError: return svg_text, 0
    lin, punkte, pfeile, weichen = _lesen(root)
    if not lin: return svg_text, 0
    G = [LineString(l["echt"]) for l in lin]
    baum = STRtree(G)
    neu = {}; n = 0; belegt = set()
    kreuz = lambda a_, b_: abs(a_[0] * b_[1] - a_[1] * b_[0])
    einheit = lambda v_: v_ / np.linalg.norm(v_) if np.linalg.norm(v_) > 1e-9 else None
    frei_ende = lambda e_: not (any(np.linalg.norm(e_ - p) < 4.5 for p in punkte) or any(np.linalg.norm(e_ - p) < 7 for p in pfeile))

    def end_seg(i_, k_):
        """letztes gerades Stück am Ende k (Line in Weltkoordinaten) oder None"""
        l_ = lin[i_]; el = l_["el"]
        subs = neu[el] if el in neu else [Path(*s_) for s_ in parse_path(el.get("d")).continuous_subpaths()]
        segs = [s_ for s_ in subs[l_["si"]] if s_.length() >= 0.05]
        seg = segs[0] if k_ == 0 else segs[-1]
        if not isinstance(seg, Line): return None
        M = l_["M"]; tp = lambda z: (M @ np.array([z.real, z.imag, 1.0]))[:2]
        aussen, innen = (tp(seg.start), tp(seg.end)) if k_ == 0 else (tp(seg.end), tp(seg.start))
        return aussen, innen

    def setzen(i_, k_, T):
        l_ = lin[i_]; el = l_["el"]
        if el not in neu: neu[el] = [Path(*s_) for s_ in parse_path(el.get("d")).continuous_subpaths()]
        sub = neu[el][l_["si"]]
        segs = [s_ for s_ in sub if s_.length() >= 0.05]
        seg = segs[0] if k_ == 0 else segs[-1]
        Mi = np.linalg.inv(l_["M"]); t_ = Mi @ np.array([T[0], T[1], 1.0]); z = complex(t_[0], t_[1])
        ns = Line(z, seg.end) if k_ == 0 else Line(seg.start, z)
        sub[sub.index(seg)] = ns; _rest_weg(sub, ns, k_)
        belegt.add((i_, k_))

    for i, l in enumerate(lin):
        for k in (0, -1):
            if (i, k) in belegt: continue
            e = l["echt"][k]; E = Point(e)
            if not frei_ende(e): continue
            nah = [int(j) for j in baum.query(E.buffer(5)) if int(j) != i]
            if any(G[j].distance(E) <= 1.0 for j in nah): continue
            if all(lin[j]["w"] < l["w"] - 0.3 for j in nah if G[j].distance(E) <= 4.0): continue   # Dickenwechsel zulässig (REGELN 1.6, wie GGk)
            if not _knubbel(e, i, l["w"], G, lin, baum, G[i]): continue      # nur sichtbare Kappe (GGk); sonst z. B. gerader Weichenschenkel (Region SZU 546/48)
            es = end_seg(i, k)
            if es is None: continue
            u = einheit(es[1] - es[0]); Lu = float(np.linalg.norm(es[1] - es[0]))
            if u is None or Lu < 1.0: continue
            best = None; tausch = None
            for j in nah:
                if not 1.0 < G[j].distance(E) <= 4.0: continue
                qj = lin[j]["echt"]
                for m in range(len(qj) - 1):
                    for T, R in ((qj[m], qj[m + 1]), (qj[m + 1], qj[m])):      # Punkt T, Richtung von T weiter ins Gleis j
                        r = einheit(R - T)
                        if r is None or kreuz(u, r) > 0.1: continue
                        v = T - e; quer = kreuz(u, v); laengs = float(u @ v)
                        if quer > 0.35 or abs(laengs) > max_m: continue
                        ist_ende = (m == 0 and T is qj[0]) or (m == len(qj) - 2 and T is qj[-1])
                        if not ist_ende and float(r @ u) > -0.9: continue      # innen: j muss von T weg nach aussen weiterlaufen
                        if laengs > 0.3: continue   # nie kürzen: das Stück über T hinaus trägt die Verbindung (HT5 Fahrwege fehlten:
                                                    # Aarau 540/878, Solothurn 421/863; gerader Schenkel Region SZU 546/48)
                        if laengs <= Lu - 0.5:
                            if best is None or abs(laengs) < abs(best[1]): best = (T, laengs)
                        elif ist_ende and (j, 0 if T is qj[0] else -1) not in belegt:
                            kj = 0 if T is qj[0] else -1
                            esj = end_seg(j, kj)
                            if esj is not None and frei_ende(T) and np.linalg.norm(esj[1] - esj[0]) > laengs + 0.5: tausch = (j, kj)
            if best is not None: setzen(i, k, best[0]); n += 1
            elif tausch is not None: setzen(tausch[0], tausch[1], e); n += 1
    # Überstand (24.12.2026, Solothurn 855/256, Neuchâtel 765/230): das gerade Ende läuft über den Anfang der Ausrundung eines
    # anderen, gleich dicken Gleises hinaus, das auf derselben Achse beginnt und sich dort abwendet. Das Ende wird auf den Anfang der Ausrundung gekürzt
    # (≤ 12 px) – nur mit sichtbarer Kappe und nur, wenn auf dem wegfallenden Stück kein anderes Gleis endet oder kreuzt.
    for i, l in enumerate(lin):
        for k in (0, -1):
            if (i, k) in belegt: continue
            e = l["echt"][k]; E = Point(e)
            if not frei_ende(e) or not _knubbel(e, i, l["w"], G, lin, baum, G[i]): continue
            es = end_seg(i, k)
            if es is None: continue
            u = einheit(es[1] - es[0]); Lu = float(np.linalg.norm(es[1] - es[0]))
            if u is None: continue
            best = None
            for j in baum.query(E.buffer(14)):
                j = int(j)
                if j == i or abs(lin[j]["w"] - l["w"]) > 0.3 or G[j].distance(E) > l["w"] + 0.3: continue
                qj = lin[j]["echt"]
                for q_ in (qj, qj[::-1]):
                    # q_: Anfang auf der Achse, erst gerade gegen das Ende hin, dann weg
                    if kreuz(u, q_[0] - e) > 0.35: continue
                    m = 0
                    while m + 1 < len(q_) - 1 and kreuz(u, q_[m + 1] - e) <= 0.06: m += 1
                    T = e + u * float(u @ (q_[m] - e)); s_ = float(u @ (T - e))
                    if not 0.5 < s_ <= min(12.0, Lu - 0.5) or float(einheit(q_[m + 1] - q_[m]) @ u) > -0.5: continue
                    if best is None or s_ < best[1]: best = (T, s_, j)
            if best is None: continue
            T, s_, j0 = best; weg = LineString([e, T - u * 0.3])
            if any(G[int(m)].distance(weg) <= 1.0 for m in baum.query(weg.buffer(2)) if int(m) not in (i, j0)): continue
            setzen(i, k, T); n += 1
    # Rest: Ende an einer OSM-Weiche (≤ 8 px), genau ein Gleis 1–2,5 px daneben, das es schon berührt (Striche überlappen):
    # Ende auf die nächste Stelle der Mittellinie dieses Gleises legen (Ecke einer Ausrundung, an der die Weiche sitzt –
    # Zofingen, Olten Hammer). Verschiebung ≤ 2,5 px, letztes Stück bleibt (gerade oder Bogen, nur sein Endpunkt wandert).
    for i, l in enumerate(lin):
        for k in (0, -1):
            if (i, k) in belegt: continue
            e = l["echt"][k]; E = Point(e)
            if not frei_ende(e) or not any(np.linalg.norm(e - w_) <= 8.0 for w_ in weichen): continue
            nah = [int(j) for j in baum.query(E.buffer(5)) if int(j) != i and G[int(j)].distance(E) <= 4.0]
            if len(nah) != 1: continue
            j = nah[0]; d_ = G[j].distance(E)
            if l["w"] > lin[j]["w"] + 0.3: continue                                              # Dickenwechsel
            if not 0.5 < d_ <= min(2.5, (l["w"] + lin[j]["w"]) / 2 + 0.3): continue      # ab 0,5 px seit 24.12. (Giesshübel 361/195), dann nur in Laufrichtung
            qj = lin[j]["echt"]
            if min(np.linalg.norm(e - qj[0]), np.linalg.norm(e - qj[-1])) <= 1.5: continue     # Stoss
            if not _knubbel(e, i, l["w"], G, lin, baum, G[i]): continue                  # nur wo die Kappe sichtbar heraussticht (GGk)
            T = np.array(G[j].interpolate(G[j].project(E)).coords[0])
            if d_ <= 1.0:                                     # knapp daneben: in Laufrichtung verlängern, sonst entstünde ein Haken
                r_ = l["echt"][k] - l["echt"][1 if k == 0 else -2]; r_ = r_ / np.linalg.norm(r_)
                c_ = LineString([e, e + r_ * 2.5]).intersection(G[j])
                if c_.geom_type != "Point": continue
                T = np.array(c_.coords[0])
            q_ = l["echt"]; stueck = LineString([q_[0], q_[1]] if k == 0 else [q_[-1], q_[-2]])
            if any(min(stueck.distance(Point(lin[m]["echt"][0])), stueck.distance(Point(lin[m]["echt"][-1]))) <= 1.0
                   for m in baum.query(stueck.buffer(2)) if int(m) != i): continue   # ein anderes Gleis endet auf dem Stück: es
            # würde beim Kippen abgehängt (Solothurn 863/270: Fahrwege Burgdorf fehlten, HT5 14→26)
            el = l["el"]
            if el not in neu: neu[el] = [Path(*s_) for s_ in parse_path(el.get("d")).continuous_subpaths()]
            sub = neu[el][l["si"]]
            segs = [s_ for s_ in sub if s_.length() >= 0.05]
            seg = segs[0] if k == 0 else segs[-1]
            if seg.length() < 1.5 * d_: continue
            Mi = np.linalg.inv(l["M"]); t_ = Mi @ np.array([T[0], T[1], 1.0]); z = complex(t_[0], t_[1])
            innen = seg.end if k == 0 else seg.start; aussen = seg.start if k == 0 else seg.end
            if ((innen - z) * (innen - aussen).conjugate()).real <= 0.5 * abs(innen - aussen) ** 2: continue   # Stück bleibt gleich gerichtet, ≥ halbe Länge
            if isinstance(seg, Line): ns = Line(z, seg.end) if k == 0 else Line(seg.start, z)
            else:
                pk = list(seg.bpoints()); pk[0 if k == 0 else -1] = z
                ns = type(seg)(*pk)
            sub[sub.index(seg)] = ns; _rest_weg(sub, ns, k); belegt.add((i, k)); n += 1
    # Schnitt (18.12., T0 Einmündungen GGk/Stoss, Konolfingen 372/283, Bern 805/591): das gerade letzte Stück endet 1–6 px vor
    # oder hinter einem schräg (≥ 20°) laufenden Gleis, in das es mündet (jedes Ende ohne Prellbock/Pfeil mündet, REGELN 1.6). Das Ende wird auf den
    # Schnittpunkt seiner Achse mit der Mittellinie dieses Gleises gelegt (kürzen oder verlängern ≤ 6 px). Danach liegt es genau
    # auf dem Gleis (nur wo sich die Striche schon berühren; Topologie: berührt dasselbe Gleis wie vorher, jetzt ohne Kappe daneben und ohne Stoss). Gekürzt wird nur,
    # wenn auf dem wegfallenden Stück kein anderes Gleis endet (sonst würde es abgehängt, Solothurn 863/270).
    for i, l in enumerate(lin):
        for k in (0, -1):
            if (i, k) in belegt: continue
            e = l["echt"][k]; E = Point(e)
            if not frei_ende(e): continue
            nah = [int(j) for j in baum.query(E.buffer(8)) if int(j) != i]
            if any(G[j].distance(E) <= 1.0 for j in nah): continue
            if not any(1.0 < G[j].distance(E) <= 6.5 for j in nah): continue
            es = end_seg(i, k)
            if es is None: continue
            u = einheit(es[1] - es[0]); Lu = float(np.linalg.norm(es[1] - es[0]))
            if u is None or Lu < 2.0: continue
            best = None
            for j in nah:
                if not 1.0 < G[j].distance(E) <= 6.5: continue
                if l["w"] > lin[j]["w"] + 0.3: continue                                    # Dickenwechsel zulässig, nicht anfassen
                if G[j].distance(E) > (l["w"] + lin[j]["w"]) / 2 + 0.3: continue          # nur, wo sich die Striche schon berühren
                qj = lin[j]["echt"]
                if min(np.linalg.norm(e - qj[0]), np.linalg.norm(e - qj[-1])) <= 1.5: continue   # Stoss zweier Enden: nicht hier
                for m in range(len(qj) - 1):
                    A_, B_ = qj[m], qj[m + 1]; r = B_ - A_; Lr = float(np.linalg.norm(r))
                    if Lr < 0.3: continue
                    den = u[0] * r[1] - u[1] * r[0]
                    if abs(den) / Lr < math.sin(math.radians(20)): continue                 # zu flach: kein Schnitt
                    w_ = A_ - e
                    t_ = (w_[0] * r[1] - w_[1] * r[0]) / den                              # e + t_·u = A_ + s_·r
                    s_ = (w_[0] * u[1] - w_[1] * u[0]) / den
                    if not -0.02 <= s_ <= 1.02 or abs(t_) > 6.0: continue
                    if t_ < 0 and -t_ > Lu - 1.0: continue                                 # letztes Stück bliebe zu kurz
                    T = e + t_ * u
                    if best is None or abs(t_) < abs(best[1]): best = (T, t_)
            if best is None: continue
            T, t_ = best
            if t_ < 0:
                weg = LineString([e, T])
                if any(min(weg.distance(Point(lin[m]["echt"][0])), weg.distance(Point(lin[m]["echt"][-1]))) <= 1.0
                       for m in baum.query(weg.buffer(2)) if int(m) != i): continue
            setzen(i, k, T); n += 1
    if not n: return svg_text, 0
    return _ersetzen(svg_text, root, neu), n


def _ersetzen(out, root, neu):
    """nur d der geänderten Pfade ersetzen (k-tes Vorkommen eines d-Textes = k-tes Element mit diesem d in Dokumentreihenfolge)"""
    reihen = {}
    for el in root.iter():
        d = el.get("d")
        if d is not None: reihen.setdefault(d, []).append(el)
    for d, els in reihen.items():
        if not any(e in neu for e in els): continue
        teile = out.split(f'd="{d}"')
        if len(teile) - 1 != len(els): continue                                          # Text weicht ab: nicht anfassen
        stuecke = [teile[0]]
        for e, rest in zip(els, teile[1:]):
            dn = d if e not in neu else " ".join(p.d() for p in neu[e])
            stuecke.append(f'd="{dn}"' + rest)
        out = "".join(stuecke)
    return out


if __name__ == "__main__":
    s = open(sys.argv[1]).read()
    o, n = kuerzen(s)
    print(f"{sys.argv[1]}: {n} Enden gekürzt", file=sys.stderr)
    open(sys.argv[2] if len(sys.argv) > 2 else sys.argv[1], "w").write(o)

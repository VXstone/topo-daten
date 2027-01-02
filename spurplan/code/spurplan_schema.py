"""
Schematischer Spurplan aus OSM-Gleisdaten (Stil: Uppsala-Vorlage).

Ablauf
1. Referenzachse entlang der Stammlinie, alle Gleisknoten -> (s, d)
   (s = Kilometrierung entlang Achse, d = seitlicher Versatz)
2. Gleise an Weichen/Knoten in Segmente teilen
3. Flache Segmente = Gleisspuren, steile = Verbindungen (Weichenstrassen)
4. Durchgehende Spuren zu Ketten verbinden, Ketten per Kompaktierung
   auf ganzzahlige Spuren (y-Ebenen) legen (Reihenfolge bleibt erhalten)
5. SVG zeichnen: horizontale Gleise, S-Kurven an Weichen
"""
import json, math, collections, heapq, itertools, sys, re
import numpy as np

import argparse
ap = argparse.ArgumentParser()
ap.add_argument("--src", default="kim.json")
ap.add_argument("--station", default=None, help="Schlüssel, falls die Datei mehrere Bahnhöfe enthält")
ap.add_argument("--out", default=None)
ap.add_argument("--warp", default=None)
ap.add_argument("--nowarp", action="store_true")
ap.add_argument("--dbg", action="store_true")
ap.add_argument("--bare", action="store_true", help="nur Gleise/Perrons, Anschlusspunkte nach <bahnhof>_ports.json")
ap.add_argument("--axis-ref", default=None, help="Achse entlang dieser Strecke (OSM ref) erzwingen")
ARGS, _ = ap.parse_known_args()

CFG = dict(
    s_pad=110,
    min_half_window_m=350,      # Fenster mindestens ±350 m um den Bahnhof                  # Rand vor erster / nach letzter Weiche [m]
    sw_search_m=900,            # Weichen in diesem Umkreis um den Bahnhof bestimmen den Ausschnitt
    d_lim=60,                   # max. seitlicher Abstand [m], darüber abgeschnitten
    flat_slope=0.06,            # |dd/ds| darunter = Gleisspur
    # REGELN 1.4 (Doppelspur 1 Ebene, Präzisierung 25.11., Testfall Giesshübel) – gelten für alle Pläne:
    linie_fortsetzung=0.5,      # Hauptgleis setzt sich in derselben Linie (ref) fort, nicht in einer anderen / ref-losen
    doppelspur_flach=0,         # Doppelspur im Bogen: Stück bis n × flat_slope bleibt Gleis, wenn die Partnerspur gleich läuft (Linien-Regionen: 1.6)
    lane_guess_nah_m=40,        # Ebene von Knoten knapp hinter dem Ende der Hauptgleise: deren Enden zählen mit
    # Weichen-Standard (alle Verbindungen werden daraus gebaut)
    sw_angle=60,       # Neigung der Diagonale [Grad], wie Uppsala-Vorlage
    sw_radius=7,       # Ausrundung Gleis -> Diagonale [px]
    sw_min_run=10,     # kürzeste Diagonale [px] (auch bei kleinem Lane-Sprung)
    lane_gap_m=30,     # min. Längsabstand zweier Gleise auf derselben Ebene [m]
    long_track_m=1e9,
    rules=dict(r12=True, r13=True, r14a=True, r14b=True, r15=True),   # Regeln einzeln schaltbar
    side_lane_factor=0.55,   # Ebenenabstand Neben-/Abstell-/Gütergleise relativ zu lane_px
    px_per_m=0.92, lane_px=24, margin_x=230, margin_y=110,
    green="#00862f", black="#111",
    # Orte für die Richtungsangabe an Streckenabgängen (Lage der Bahnhöfe)
    towns={"Bern": (46.9490, 7.4391), "Neuchâtel": (46.9967, 6.9358), "Lyss": (47.0742, 7.3063),
           "Murten": (46.9254, 7.1153), "Kerzers": (46.9751, 7.1929), "Ins": (46.9999, 7.0996),
           "Fribourg": (46.8032, 7.1513), "Payerne": (46.8197, 6.9405), "Avenches": (46.8803, 7.0438), "Gümmenen": (46.9446, 7.2393),
           "Spiez": (46.6863, 7.6800), "Olten": (47.3519, 7.9075), "Basel": (47.5476, 7.5897),
           "Aarau": (47.3913, 8.0512), "Solothurn": (47.2035, 7.5422), "Luzern": (47.0502, 8.3102),
           "Zofingen": (47.2880, 7.9429), "Rothrist": (47.3064, 7.8795), "Langenthal": (47.2172, 7.7834),
           "Läufelfingen": (47.3921, 7.8562), "Sissach": (47.4644, 7.8121), "Tecknau": (47.4458, 7.8877),
           "Däniken": (47.3563, 7.9786), "Aarburg": (47.3202, 7.9082), "Wangen b. O.": (47.3414, 7.8682),
           "Oensingen": (47.2868, 7.7206), "Suhr": (47.3727, 8.0798), "Gelterkinden": (47.4652, 7.8559),
           "Trimbach": (47.3661, 7.9043), "Hägendorf": (47.3303, 7.8437), "Schönenwerd": (47.3713, 8.0002),
           "Dulliken": (47.3541, 7.9464), "Safenwil": (47.3217, 7.9835), "Sursee": (47.1716, 8.1055),
           "Lenzburg": (47.3915, 8.1717), "Bern": (46.9490, 7.4391), "Konolfingen": (46.8790, 7.6200), "Steffisburg": (46.7780, 7.6320)},
)

# ---------------------------------------------------------------- Daten
RAW = json.load(open(ARGS.src))
if "elements" not in RAW:
    key = ARGS.station or next(iter(RAW))
    RAW = RAW[key]
else:
    key = ARGS.station or ARGS.src.split(".")[0]
D = RAW["elements"]
def _drehscheibe():
    """REGELN 2.16 (Daniel 26.12.2026, Filisur): das Gleis auf einer Drehscheibe hängt in OSM oft an keinem Nachbargleis. Ein loses Gleis von 10 bis 30 m,
    das an beiden Enden höchstens 3 m vor dem losen Ende eines gleich gerichteten Gleises liegt, wird angeschlossen, wenn dahinter nur noch ein
    Stück bis 60 m folgt. Sonst stehen mehrere winzige Stumpen hintereinander."""
    W_ = [e for e in D if e["type"] == "way" and len(e.get("nodes", [])) > 1 and len(e.get("geometry") or []) == len(e["nodes"])
          and e.get("tags", {}).get("railway") in ("rail", "narrow_gauge", "light_rail")]
    use_ = {}
    for e in D:
        for n_ in e.get("nodes", []) if e["type"] == "way" else []: use_.setdefault(n_, set()).add(e["id"])
    def _m(p_): return np.array([p_["lon"] * math.cos(math.radians(p_["lat"])), p_["lat"]]) * 111200
    lose_ = []
    for e in W_:
        for i_, j_ in ((0, 1), (-1, -2)):
            r_ = _m(e["geometry"][i_]) - _m(e["geometry"][j_]); l_ = float(np.hypot(*r_))
            if len(use_[e["nodes"][i_]]) == 1 and e["nodes"][i_] > 0 and l_ > 0.1: lose_.append((e, i_, _m(e["geometry"][i_]), r_ / l_))
    def _lang(e):
        """Länge aller Gleise, die mit e zusammenhängen."""
        G_, neu_ = {e["id"]}, [e]
        while neu_:
            for n_ in neu_.pop()["nodes"]:
                for w_ in W_:
                    if w_["id"] in use_[n_] and w_["id"] not in G_: G_.add(w_["id"]); neu_.append(w_)
        return sum(float(np.hypot(*(_m(a_) - _m(b_)))) for w_ in W_ if w_["id"] in G_ for a_, b_ in zip(w_["geometry"], w_["geometry"][1:]))
    for e in W_:
        en_ = [q_ for q_ in lose_ if q_[0] is e]
        if len(en_) < 2 or not 10 <= float(np.hypot(*(en_[0][2] - en_[1][2]))) <= 30: continue
        an_ = []
        for _, i_, p_, r_ in en_:
            nah_ = [(float(np.hypot(*(p_ - q_[2]))), q_) for q_ in lose_ if q_[0] is not e and float(r_ @ q_[3]) < -0.7]
            l_, q_ = min(nah_, key=lambda z_: z_[0], default=(99.0, None))
            if l_ <= 3.0: an_.append((i_, l_, q_))
        if len(an_) < 2 or min(_lang(q_[0]) for _, _, q_ in an_) > 60: continue      # dahinter eine eigene Anlage: bleibt wie bisher
        for i_, l_, q_ in an_:
            print(f"REGELN 2.16 Drehscheibe: Gleis {e['id']} schliesst an {q_[0]['id']} an ({l_:.1f} m)")
            e["nodes"][i_] = q_[0]["nodes"][q_[1]]; e["geometry"][i_] = dict(q_[0]["geometry"][q_[1]])
_drehscheibe()
import osm_ids
osm_ids.doppelt_verknuepft(D)        # REGELN 2.1
STN = [e for e in D if e["type"] == "node" and e.get("tags", {}).get("railway") == "station"
       and e["tags"].get("public_transport") in (None, "station")]
CFG["out"] = ARGS.out or f"{key}_spurplan.svg"
import os
OVR = json.load(open(f"{key}_override.json")) if os.path.exists(f"{key}_override.json") else {}
# REGELN 2.12: Meterspur neben dem Bahnhof steht mit ihrem Ziel in <b>_meter.json (region_erweitern), ohne Eintrag im Override
if "meterspur" not in OVR and os.path.exists(f"{key}_meter.json"):
    _mz = json.load(open(f"{key}_meter.json")).get("ziel")
    if _mz: OVR.update(meterspur=f"{key}_meter.json", meterspur_cfg={"ziel": _mz})
for k_, v_ in OVR.get("cfg", {}).items():
    if k_ == "rules": CFG["rules"].update(v_)
    else: CFG[k_] = v_
if os.environ.get("SPUR_WEICHEN_M"): CFG["sw_search_m"] = max(CFG["sw_search_m"], float(os.environ["SPUR_WEICHEN_M"]))   # Umkreis des Betriebspunkts (region_erweitern, REGELN 3.2)
RU = CFG["rules"]
LINIENENDEN = json.load(open("linienenden.json")) if os.path.exists("linienenden.json") else {}   # nur im Workflow «plaene»
PFEIL_ZIEL = []        # (x, y, Winkel, Herkunft) bei der Entstehung eines Pfeils; beim Zeichnen nach Lage zugeordnet
def _herkunft(sg, n, aus=None):
    """Woher ein Abgang/Pfeil kommt: Way, Knoten am Planrand, nächster Knoten nach aussen (für verkettung.py)."""
    if aus is None and sg is not None:
        wn_ = ways[sg["way"]]["nodes"] if sg["way"] in ways else []
        i_ = wn_.index(n) if n in wn_ else None
        aus = next((wn_[j] for j in ((i_ - 1, i_ + 1) if i_ is not None else ()) if 0 <= j < len(wn_) and wn_[j] not in sg["nodes"]), None)
    if aus is None and sg is not None and n in LL and sg["tags"].get("usage") == "main":      # das Gleis geht am Knoten als anderer Way weiter (Gexi 650, RG4)
        in_ = next((m_ for m_ in (sg["nodes"][1:] if sg["nodes"][0] == n else sg["nodes"][-2::-1]) if m_ in LL), None)
        def _ab(a_, b_, c_):
            q_ = math.cos(math.radians(LL[b_][0])); u_ = ((LL[b_][1] - LL[a_][1]) * q_, LL[b_][0] - LL[a_][0]); v_ = ((LL[c_][1] - LL[b_][1]) * q_, LL[c_][0] - LL[b_][0])
            return abs(math.degrees(math.remainder(math.atan2(u_[1], u_[0]) - math.atan2(v_[1], v_[0]), 2 * math.pi)))
        zi_ = {k_ for x in segs for k_ in x["nodes"]}
        wa_ = [(_ab(in_, n, o_), o_) for w in ways.values() if in_ is not None and w["id"] != sg["way"] and w["tags"].get("usage") == "main" and not w["tags"].get("service")
               for o_ in ([w["nodes"][1]] if w["nodes"][0] == n else [w["nodes"][-2]] if w["nodes"][-1] == n else []) if o_ in LL and o_ not in zi_]
        if wa_ and min(wa_)[0] < 20: aus = min(wa_)[1]
    h_ = dict(way=int(sg["way"]) if sg is not None else None, knoten=n, ll=list(LL[n]) if n in LL else None)
    if aus is not None: h_.update(aus=aus, aus_ll=list(LL[aus]) if aus in LL else None)
    return h_
FERN = json.load(open(f"{(ARGS.station or ARGS.src.split('.')[0])}_fern.json")) if os.path.exists(f"{(ARGS.station or ARGS.src.split('.')[0])}_fern.json") else {}   # topologie_linien.py
if "_gleisenden" in FERN: CFG["gleisenden"] = sorted(set(CFG.get("gleisenden", [])) | set(FERN.pop("_gleisenden")))      # region_erweitern: auch in den Schweiz-Daten ein Gleisende
LINE_TOWNS = {k: v for k, v in (json.load(open("region_lines.json")).items() if os.path.exists("region_lines.json") else []) if not k.startswith("_")}
LT_DIST_W = json.load(open("region_lines.json")).get("_naeher", 0) if os.path.exists("region_lines.json") else 0   # Gewicht für den näheren Zielort, für alle Bahnhöfe der Region
ORTE_R = json.load(open("orte.json")) if os.path.exists("orte.json") else {}      # Orte der Region: Zielort einer Linie, der nicht in cfg.towns steht
CFG["warp_file"] = ARGS.warp or f"{key}_warp.json"
CFG["req_file"] = f"{key}_req.json"
ap.add_argument("--hauptgleise", action="store_true", help="nur Strecken-, Perron- und Überholgleise (ohne yard/spur)")
ARGS, _ = ap.parse_known_args()
_DROP = set(CFG.get("drop_service", [])) | ({"yard", "spur"} if ARGS.hauptgleise else set())
ntag = {e["id"]: e["tags"] for e in D if e["type"] == "node"}
def _osm_luecken_datei():    # Schema läuft oft als Kopie in /tmp: Umgebung OSM_LUECKEN, sonst Repo über GITHUB_WORKSPACE oder aufwärts suchen
    if os.environ.get("OSM_LUECKEN"): return os.environ["OSM_LUECKEN"]
    for d_ in (os.path.dirname(os.path.abspath(__file__)), os.getcwd(), os.environ.get("GITHUB_WORKSPACE", "")):
        while d_ and d_ != os.path.dirname(d_):
            for r_ in (("spurplan", "netz"), ("netz",)):
                if os.path.exists(os.path.join(d_, *r_, "osm_luecken.json")): return os.path.join(d_, *r_, "osm_luecken.json")
            d_ = os.path.dirname(d_)
    return None
# REGELN 1.20 (Daniel 27.12.2026, Nidau und Brüttelen): Gleisnummer als Ortswissen, steht nur dort, wo sonst «?» stünde (Zeichnung bleibt gleich)
try: _NR_ORT = {e_["way"]: str(e_["nr"]) for e_ in json.load(open(_osm_luecken_datei() or "osm_luecken.json")).get("gleisnummern", [])}
except (OSError, KeyError, ValueError): _NR_ORT = {}
# REGELN 2.4 (Daniel 2.1.2027, Yverdon): Weichenart als Ortswissen geht vor dem OSM-Tag (gleich in osm_abgleich.py)
try: _WA_ORT = {e_["knoten"]: e_["art"] for e_ in json.load(open(_osm_luecken_datei() or "osm_luecken.json")).get("weichenarten", [])}
except (OSError, KeyError, ValueError): _WA_ORT = {}
for e in D:
    if e["type"] == "node" and e["id"] in _WA_ORT:
        a_ = _WA_ORT[e["id"]]; x_ = a_ == "railway_crossing"           # Durchschneidung: keine Weiche
        e["tags"] = ntag[e["id"]] = {**{k_: v_ for k_, v_ in e["tags"].items() if not k_.startswith("railway")}, "railway": a_ if x_ else "switch", **({} if x_ else {"railway:switch": a_})}
_NORM = {e["id"]: e for e in D if e["type"] == "way" and e["tags"].get("railway") == "rail" and e["tags"].get("gauge", "1435") == "1435"}
_bleibt = lambda e: (e["tags"].get("service") not in _DROP or e["tags"].get("railway:track_ref") in OVR.get("pax", [])
                     or e["id"] in OVR.get("behalten", []))                      # Personengleise bleiben (Neuchâtel 19.10.)
# REGELN 3.6 «auszeichnen statt Pfeil» (T0 lose Enden, Daniel 23.12.2026: «wenn es nur noch 1–2 Gleise sind, die im Bahnhof
# fehlen, kein Pfeil, sondern auszeichnen»): eine weggelassene Anlage mit höchstens zwei Gleisenden wird ganz gezeichnet.
STUMPF_M = 15          # so viele Meter darf ein Stumpengleis über das Planfenster hinausreichen und wird trotzdem ganz gezeichnet
KLEIN_ENDEN, KLEIN_GLEISE, KLEIN_GRUPPE = 2, 3, 5         # kleine Anlage: immer auszeichnen, bis KLEIN_GRUPPE Gleisenden beieinander liegen
STUMPF_KURZ_M = 250                                      # weggelassene Gleise an einer Weiche: so lang höchstens, dann Prellbock statt Pfeil
GROSS_ENDEN, GROSS_GLEISE, GROSS_M, GROSS_WEIT_M = 10, 8, 1200, 200           # Pfeil erst, wenn die Anlage mehr Gleisenden, Gleise oder Gleismeter hat oder weiter wegführt (Daniel 24.12.2026)
_GROSS_KN = set()          # Weichen grösserer Anlagen (bleiben Pfeile)
DICHT_M = 15               # näher liegt nur ein Gleis gleich neben dem Streckengleis
DICHT_LANG_M = 340         # ein solches bleibt bis zu dieser Entfernung von seiner Weiche gezeichnet (Yverdon, Biel; Brugg ist länger)
LANG_M = 300               # «sehr langes Anschlussgleis» (Daniel 24.12.2026): führt es weiter von seiner Weiche weg, steht ein Pfeil (Suhr, RG4)
def _fuehrt_weg(kn, ansch, weg):
    """Das Anschlussgleis führt mehr als LANG_M von seiner Weiche und mehr als GROSS_WEIT_M vom nächsten gezeichneten Gleis weg. Liegt es
    neben den gezeichneten Gleisen (Landquart, Ems Werk 27.12.2026), bleibt es im Plan; ausser es läuft mehr als DICHT_LANG_M dicht am
    Streckengleis entlang (Brugg Ost), dann drängte es die Hauptgleise von ihrer Ebene."""
    q_ = 111320 * math.cos(math.radians(_ALL_LL[next(iter(kn))][0])); X_ = lambda n: (_ALL_LL[n][1] * q_, _ALL_LL[n][0] * 110540)
    fern = [n for n in kn if min(math.dist(X_(n), X_(a_)) for a_ in ansch) > LANG_M]
    if not fern: return False
    def quer(p_, a_, b_):
        dx, dy = b_[0] - a_[0], b_[1] - a_[1]; t = max(0.0, min(1.0, ((p_[0] - a_[0]) * dx + (p_[1] - a_[1]) * dy) / ((dx * dx + dy * dy) or 1.0)))
        return math.hypot(p_[0] - a_[0] - t * dx, p_[1] - a_[1] - t * dy)
    st_ = [(X_(a_), X_(b_)) for i_, w in _NORM.items() if i_ not in weg for a_, b_ in zip(w["nodes"], w["nodes"][1:])]
    ab_ = max(min(quer(X_(n), a_, b_) for a_, b_ in st_) for n in fern)
    return ab_ > GROSS_WEIT_M or (ab_ < DICHT_M and max(min(math.dist(X_(n), X_(a_)) for a_ in ansch) for n in fern) > DICHT_LANG_M)
def _nah(a, b, m=40):
    return any(math.hypot((_ALL_LL[x][0] - _ALL_LL[y][0]) * 110540, (_ALL_LL[x][1] - _ALL_LL[y][1]) * 111320 * math.cos(math.radians(_ALL_LL[x][0]))) <= m
               for x in a for y in b)
def _kleine_anlagen(weg, da):
    """Ways aus «weg» (Id -> Way), die zu einer Anlage bis GROSS_ENDEN Gleisenden, GROSS_GLEISE Gleisen und GROSS_M Metern gehören.
    Gleise = Anschlüsse an gezeichnete Gleise (Knoten in «da») + Gleisenden - 1; ein Ende am Rand der Daten ist keines."""
    an = collections.defaultdict(list)
    for w in weg.values():
        for n in set(w["nodes"]): an[n].append(w["id"])
    alle = collections.Counter(n for w in _NORM.values() for i_, n in enumerate(w["nodes"]) for _ in range(1 if i_ in (0, len(w["nodes"]) - 1) else 2))
    _laenge = lambda k_: sum(math.hypot((p_["lat"] - q_["lat"]) * 110540, (p_["lon"] - q_["lon"]) * 111320 * math.cos(math.radians(p_["lat"])))
                             for w in k_ for p_, q_ in zip(weg[w]["geometry"], weg[w]["geometry"][1:]))
    erg, gesehen, teile = set(), set(), []
    for w0 in weg:
        if w0 in gesehen: continue
        komp, st_ = set(), [w0]
        while st_:
            w = st_.pop()
            if w in komp: continue
            komp.add(w)
            for n in weg[w]["nodes"]:
                if n not in da: st_ += [x for x in an[n] if x not in komp]
        gesehen |= komp
        kn = {n for w in komp for n in weg[w]["nodes"]}
        if komp & _HAND or _nah(kn, _HAND_KN, 100): continue                        # von Hand gezeichnet oder neben Hand-Linien
        ansch = kn & da; enden = {n for n in kn - da if alle[n] == 1}
        offen = {n for n in enden if ntag.get(n, {}).get("railway") != "buffer_stop" and _daten_rand(n)}
        if not ansch: continue
        # Eine Anlage ohne eigenes Gleisende ist eine Verbindung zwischen gezeichneten Gleisen: bis KLEIN_GLEISE Gleise.
        gl = len(ansch) + len(enden) - 1
        teile.append(dict(komp=komp, ansch=ansch, enden=len(enden), m=_laenge(komp),
                          sehr_klein=not offen and len(enden) <= KLEIN_ENDEN and gl <= KLEIN_GLEISE
                          and not (enden and _fuehrt_weg(kn, ansch, weg)),
                          klein=not offen and len(enden) <= GROSS_ENDEN and gl <= (GROSS_GLEISE if enden else KLEIN_GLEISE)))
    # Pfeil nur bei einem grossen Gleisfeld (Aarau GB, Depot Montbovon) oder einem sehr langen Anschlussgleis; sonst auszeichnen.
    # Teile, die am gleichen gezeichneten Nebengleis hängen, sind ein Gleisfeld, mit dessen schon gezeichneten Gleisenden (Depot Montreux: acht hinter einer Weichenstrasse, Pfeile).
    haupt = {n for w in _NORM.values() if not w["tags"].get("service") for n in w["nodes"]}
    neben = collections.defaultdict(set)
    for w in _NORM.values():
        if w["id"] in weg or not w["tags"].get("service"): continue
        for a_, b_ in zip(w["nodes"], w["nodes"][1:]):
            if a_ not in haupt and b_ not in haupt: neben[a_].add(b_); neben[b_].add(a_)
    for t_ in teile:
        gruppe = [t_]
        for g in gruppe: gruppe += [h for h in teile if all(h is not q for q in gruppe) and _nah(g["ansch"], h["ansch"])]
        if t_["sehr_klein"] and sum(g["enden"] for g in gruppe if g["sehr_klein"]) <= KLEIN_GRUPPE: erg |= t_["komp"]
    _abstand = lambda a_, b_: math.hypot((_ALL_LL[a_][0] - _ALL_LL[b_][0]) * 110540, (_ALL_LL[a_][1] - _ALL_LL[b_][1]) * 111320 * math.cos(math.radians(_ALL_LL[a_][0])))
    while teile:
        feld = [teile.pop()]; kn, st_ = set(), list(feld[0]["ansch"])
        while st_:
            n = st_.pop()
            if n in kn: continue
            kn.add(n)
            if n in haupt: continue
            st_ += [m_ for m_ in neben[n] if m_ not in kn]
            for t_ in [x for x in teile if n in x["ansch"]]: teile.remove(t_); feld.append(t_); st_ += list(t_["ansch"])
        weit = max(min(_abstand(q_, n) for n in kn if n in da) for t_ in feld for w in t_["komp"] for q_ in weg[w]["nodes"])
        if weit <= GROSS_WEIT_M and all(t_["klein"] for t_ in feld) and sum(t_["enden"] for t_ in feld) + sum(alle[n] == 1 for n in kn) <= GROSS_ENDEN and sum(t_["m"] for t_ in feld) <= GROSS_M:
            for t_ in feld: erg |= t_["komp"]
        else:
            for t_ in feld:
                if t_["klein"] and not t_["sehr_klein"] and len(t_["ansch"]) == 1 and t_["m"] <= GROSS_M and weit <= GROSS_WEIT_M: erg |= t_["komp"]
            for t_ in feld: _GROSS_KN.update(t_["ansch"] if t_["sehr_klein"] and not t_["komp"] <= erg else ())
    return erg
_HAND = set(OVR.get("zeichnen", {}).get("weg", [])) | {int(w) for w in OVR.get("r38_seite", {}) if str(w).isdigit()}
_HAND_KN = {n for w in _HAND if w in _NORM for n in _NORM[w]["nodes"]}        # Hand-Linien liegen auf festen Ebenen: dort nichts einfügen
_ALL_LL = {n: (g["lat"], g["lon"]) for w in _NORM.values() for n, g in zip(w["nodes"], w["geometry"])}
def _daten_rand(n):
    if n in CFG.get("gleisenden", []): return False         # auch in den Schweiz-Daten ein Gleisende (region_vorbereiten): kein Datenrand
    las_, los_ = [p_[0] for p_ in _ALL_LL.values()], [p_[1] for p_ in _ALL_LL.values()]
    la, lo = _ALL_LL[n]; q_ = math.cos(math.radians(la)) * 111320
    return min(la - min(las_), max(las_) - la) * 110540 < 60 or min(lo - min(los_), max(los_) - lo) * q_ < 60
_da0 = {n for e in _NORM.values() if _bleibt(e) for n in e["nodes"]}
AUSGEZEICHNET = _kleine_anlagen({i_: e for i_, e in _NORM.items() if not _bleibt(e)}, _da0) if _DROP else set()
if AUSGEZEICHNET: print("REGELN 3.6 ausgezeichnet statt Pfeil:", len(AUSGEZEICHNET), "Ways", sorted(AUSGEZEICHNET))
def _perron_ausfahrten(max_m=900):
    """REGELN 1.21/3.6 (25.12.2026, Pin 6iz2, Biel Gl. 9/10): endet ein Perrongleis im Plan nur, weil seine Fortsetzung als
    yard/spur weggelassen ist, bleibt der kürzeste Weg ohne Richtungswechsel bis zum nächsten Streckengleis im Plan
    (dünn). Sonst sähe ein durchgehendes Perrongleis wie ein Stumpen aus."""
    pr = {r_ for e in D if e["type"] == "way" and "platform" in (e.get("tags", {}).get("railway"), e.get("tags", {}).get("public_transport"))
          for r_ in re.split(r"[;,/ ]+", e["tags"].get("ref", "")) if r_}
    da = {i_ for i_, e in _NORM.items() if _bleibt(e) or i_ in AUSGEZEICHNET}
    an = collections.defaultdict(list)                       # Knoten -> (Way, Nachbarknoten, Länge)
    for i_, e in _NORM.items():
        for p_, q_ in zip(e["nodes"], e["nodes"][1:]):
            u, v = _ALL_LL[p_], _ALL_LL[q_]; L_ = math.hypot((u[0] - v[0]) * 110540, (u[1] - v[1]) * 111320 * math.cos(math.radians(u[0])))
            an[p_].append((i_, q_, L_)); an[q_].append((i_, p_, L_))
    def rtg(p_, q_):
        u, v = _ALL_LL[p_], _ALL_LL[q_]; x, y = (v[1] - u[1]) * math.cos(math.radians(u[0])), v[0] - u[0]; h_ = math.hypot(x, y) or 1
        return x / h_, y / h_
    vor = lambda a_, b_, c_: sum(x * y for x, y in zip(rtg(a_, b_), rtg(b_, c_))) > 0.5
    neu = set()
    for i_ in da:
        e = _NORM[i_]
        if e["tags"].get("railway:track_ref") not in pr or e["tags"].get("service") in ("yard", "spur"): continue
        for n0, vr in ((e["nodes"][0], e["nodes"][1]), (e["nodes"][-1], e["nodes"][-2])):
            if any(w_ in da and vor(vr, n0, q_) for w_, q_, _ in an[n0]): continue        # geht im Plan weiter
            hq, ges = [(0.0, n0, vr, ())], set()
            while hq:
                L_, n_, v_, weg = heapq.heappop(hq)
                if (n_, v_) in ges or L_ > max_m: continue
                ges.add((n_, v_))
                am = [w_ for w_, q_, _ in an[n_] if w_ in da and vor(v_, n_, q_)] if weg else []
                if am:                                            # nur bis zu einem Streckengleis; ein Weg in eine Abstellanlage bleibt weg (Bern 49/50)
                    if any(_NORM[w_]["tags"].get("ref") or not _NORM[w_]["tags"].get("service") for w_ in am): neu |= set(weg)
                    break
                for w_, q_, l_ in an[n_]:
                    if w_ not in da and vor(v_, n_, q_): heapq.heappush(hq, (L_ + l_, q_, n_, weg if w_ in weg else weg + (w_,)))
    return neu
AUSFAHRT = _perron_ausfahrten() if _DROP else set()
if AUSFAHRT: print("REGELN 3.6 Fortsetzung eines Perrongleises bleibt im Plan:", sorted(AUSFAHRT)); AUSGEZEICHNET = set(AUSGEZEICHNET) | AUSFAHRT
STRANG_M = 250                                               # gemeinsamer Strang nach dem Zusammenlauf zweier Nebengleise (3.6)
def _durchgehende_nebengleise(schon=(), min_m=180, max_m=600):
    """REGELN 3.6 (26.12.2026, Pins 7j07/jkgy/zy88, Biel Gl. 8 und 28): ein weggelassenes Gleis, das ohne weitere Weiche von einem
    gezeichneten Gleis zum nächsten führt und an beiden Enden ohne Richtungswechsel befahrbar ist, wird durchgezogen (dünn). Sonst
    stünden an seinen Enden ein Prellbock und ein Pfeil, die es nicht gibt. Ebenso zwei solche Gleise, die an derselben Weiche
    zusammenlaufen: gezeichnet bis dorthin (oder kurz weiter bis zum nächsten gezeichneten Gleis), erst dann der Pfeil in die Anlage. Nur Gleise ab min_m, keine kurzen Verbindungen;
    nicht in Plänen mit Hand-Linien (dort sind die Ebenen fest)."""
    if _HAND: return set()
    da = {i_ for i_, e in _NORM.items() if _bleibt(e) or i_ in AUSGEZEICHNET or i_ in schon}
    an = collections.defaultdict(list)                       # Knoten -> (Way, Nachbarknoten, Länge)
    for i_, e in _NORM.items():
        for p_, q_ in zip(e["nodes"], e["nodes"][1:]):
            u, v = _ALL_LL[p_], _ALL_LL[q_]; L_ = math.hypot((u[0] - v[0]) * 110540, (u[1] - v[1]) * 111320 * math.cos(math.radians(u[0])))
            an[p_].append((i_, q_, L_)); an[q_].append((i_, p_, L_))
    def vor(a_, b_, c_):
        (ya, xa), (yb, xb), (yc, xc) = _ALL_LL[a_], _ALL_LL[b_], _ALL_LL[c_]; q_ = math.cos(math.radians(yb)) ** 2
        return ((xb - xa) * (xc - xb) * q_ + (yb - ya) * (yc - yb)) > 0.5 * math.sqrt(((xb - xa) ** 2 * q_ + (yb - ya) ** 2) * ((xc - xb) ** 2 * q_ + (yc - yb) ** 2))
    kn = {n for i_ in da for n in _NORM[i_]["nodes"]}
    neu, treff = set(), collections.defaultdict(list)
    for u in kn:
        for w_, q_, l_ in an[u]:
            if w_ in da or not any(x in da and vor(y, u, q_) for x, y, _ in an[u]): continue
            a_, b_, weg, L_ = u, q_, {w_}, l_
            while b_ not in kn and len(an[b_]) == 2 and L_ <= max_m:
                w2, c_, l2 = next(t for t in an[b_] if t[1] != a_)
                a_, b_, L_ = b_, c_, L_ + l2; weg.add(w2)
            if L_ > max_m or b_ == u: continue
            if not min_m and "railway_crossing" in {ntag.get(n_, {}).get("railway") for n_ in (u, b_)}: continue        # reine Gleiskreuzung, kein Anschluss (Bern 794139722)
            if b_ in kn:
                if min_m <= L_ and any(x in da and vor(a_, b_, y) for x, y, _ in an[b_]): neu |= weg
            elif len(an[b_]) == 3: treff[b_].append((a_, weg, u, L_))
    def bis_gleis(n_, w_, y, l_):          # Ways ab n_ über y ohne weitere Weiche bis an ein gezeichnetes Gleis (höchstens 60 m), sonst None
        weg = {w_}
        while y not in kn:
            if l_ > 60 or len(an[y]) != 2: return None
            w2, c_, l2 = next(t for t in an[y] if t[1] != n_)
            n_, y, l_ = y, c_, l_ + l2; weg.add(w2)
        return weg if l_ <= 60 and any(x in da and vor(n_, y, c_) for x, c_, _ in an[y]) else None
    for b_, t_ in treff.items():
        # gabelt sich das Gleis erst an seinem Ende und münden beide Äste gleich danach in gezeichnete Gleise, gilt es als durchgehend
        # (Chur Gl. 69 nach Gl. 12 und 13, 27.12.2026: sonst stand an Gl. 12 ein Stumpen mit Prellbock quer über Gl. 13)
        for v_, weg, _, L_ in t_:
            if L_ + 60 < min_m: continue
            ast_ = [bis_gleis(b_, w_, y, l_) if vor(v_, b_, y) else None for w_, y, l_ in an[b_] if y != v_]
            if len(ast_) == 2 and all(ast_): neu |= weg | ast_[0] | ast_[1]
        if len(t_) == 2 and t_[0][2] != t_[1][2] and max(t_[0][3], t_[1][3]) >= min_m and all(any(y not in (t_[0][0], t_[1][0]) and vor(z_[0], b_, y) for _, y, _ in an[b_]) for z_ in t_):
            strang = None
            # führt der gemeinsame Strang über die nächsten Weichen kurz bis an ein gezeichnetes Gleis, bleibt auch er im Plan
            # (Chur Gl. 63/64, 27.12.2026: sonst endeten beide Gleise lose)
            hq, ges = [(0.0, b_, z_[0], ()) for z_ in t_], set()
            while hq:
                L_, n_, v_, weg = heapq.heappop(hq)
                if (n_, v_) in ges or L_ > STRANG_M: continue
                ges.add((n_, v_))
                if weg and n_ in kn:
                    if any(x in da and vor(v_, n_, y) for x, y, _ in an[n_]): strang = set(weg); break
                    continue
                for w_, y, l_ in an[n_]:
                    if y not in (v_, t_[0][0], t_[1][0]) and w_ not in da and vor(v_, n_, y): heapq.heappush(hq, (L_ + l_, y, n_, weg if w_ in weg else weg + (w_,)))
            # beginnen beide an derselben Weichenstrasse und führt ihr Strang nur in die Anlage, sind sie Teil des Gleisfelds: Pfeil (Brugg B9/B10, RG4)
            if strang is None and _nah({t_[0][2]}, {t_[1][2]}, 60): continue
            neu |= t_[0][1] | t_[1][1] | (strang or set())
    return neu
DURCH = _durchgehende_nebengleise() if _DROP else set()
if DURCH: DURCH = DURCH | _durchgehende_nebengleise(DURCH)          # an ein durchgezogenes Gleis schliesst oft das nächste an
# REGELN 3.6 (1.1.2027, Pins zc15, s70u, Landquart): auch eine kurze Verbindung (bis 40 m) zwischen zwei gezeichneten Gleisen wird gezeichnet; sonst
# zeigten zwei Pfeile aufeinander. Zuletzt, damit die Gleisfelder oben gleich eingeteilt bleiben.
if _DROP: DURCH = DURCH | _durchgehende_nebengleise(DURCH, 0, 40)
if DURCH: print("REGELN 3.6 Nebengleis durchgezogen:", sorted(DURCH)); AUSGEZEICHNET = set(AUSGEZEICHNET) | DURCH
ways = {i_: e for i_, e in _NORM.items() if _bleibt(e) or i_ in AUSGEZEICHNET}
# REGELN 2.4 (S2, 17.11.2026, Daniel Konolfingen 1689231106 «A ist eine einfache Weiche»): eine OSM-DKW/EKW mit weniger
# als vier Armen in den Daten (alle Ways, auch nicht gezeichnete) ist eine einfache Weiche – der Tag ist unvollständig.
_slip_nb = {e["id"]: set() for e in D if e["type"] == "node" and "slip" in e.get("tags", {}).get("railway:switch", "")}
for e in D:
    if e["type"] != "way" or not _slip_nb: continue
    _nd = e.get("nodes", [])
    for i_, n_ in enumerate(_nd):
        if n_ in _slip_nb: _slip_nb[n_].update(_nd[j_] for j_ in (i_ - 1, i_ + 1) if 0 <= j_ < len(_nd))
DKW_3ARME = sorted(n_ for n_, s_ in _slip_nb.items() if len(s_) < 4)
for n_ in DKW_3ARME: ntag[n_] = {**ntag[n_], "railway:switch": "default", "dkw_osm_unvollstaendig": "yes"}
# REGELN 2.4 (T-SZU1, Entscheid Daniel 18.11.2026, Depot Giesshübel 1263316996/1263338286): eine OSM-Weiche ohne
# railway:switch mit 4 Armen in einem Knoten, je zwei auf jeder Seite (X-Form, Arme einer Seite <= 20° auseinander), ist eine
# DKW mit Symbol. Dreiwegweiche (3 Arme auf einer Seite) bleibt Weiche. cfg «dkw_4arme» (Standard an, alle Pläne).
def dkw_4arme_finden(D_, max_seite=20.0):
    """Knoten-IDs der X-förmigen 4-Arm-Weichen (gleiche Funktion in osm_abgleich.py)"""
    _sw = {e["id"] for e in D_ if e["type"] == "node" and e.get("tags", {}).get("railway") == "switch"
           and not e["tags"].get("railway:switch")}
    arme = collections.defaultdict(dict)
    for e in D_:
        if e["type"] != "way" or e.get("tags", {}).get("railway") != "rail" or "geometry" not in e: continue
        nd, ge = e["nodes"], e["geometry"]
        for i_, n_ in enumerate(nd):
            if n_ not in _sw: continue
            for d_ in (-1, 1):
                j_ = i_ + d_
                if not 0 <= j_ < len(nd): continue
                L_, k_ = 0.0, i_
                while 0 <= k_ + d_ < len(nd) and L_ < 10:
                    a_, b_ = ge[k_], ge[k_ + d_]
                    L_ += math.hypot((a_["lon"] - b_["lon"]) * 111320 * math.cos(math.radians(a_["lat"])), (a_["lat"] - b_["lat"]) * 110540); k_ += d_
                g0, g1 = ge[i_], ge[k_]
                arme[n_][nd[j_]] = math.degrees(math.atan2(g1["lat"] - g0["lat"], (g1["lon"] - g0["lon"]) * math.cos(math.radians(g0["lat"]))))
    _dw = lambda a, b: abs((a - b + 180) % 360 - 180)
    erg = {}                            # Knoten -> zwei gerade Linien als Paare der Nachbarknoten (Arm Seite A, Arm Seite B)
    for n_, am in arme.items():
        if len(am) != 4: continue
        k_ = list(am); r_ = [am[x] for x in k_]
        for p_ in ((0, 1, 2, 3), (0, 2, 1, 3), (0, 3, 1, 2)):
            a1, a2, b1, b2 = (r_[q] for q in p_)
            if _dw(a1, a2) <= max_seite and _dw(b1, b2) <= max_seite:
                ma = math.degrees(math.atan2(math.sin(math.radians(a1)) + math.sin(math.radians(a2)), math.cos(math.radians(a1)) + math.cos(math.radians(a2))))
                mb = math.degrees(math.atan2(math.sin(math.radians(b1)) + math.sin(math.radians(b2)), math.cos(math.radians(b1)) + math.cos(math.radians(b2))))
                if _dw(ma, mb) < 150: continue
                # Linien: jeder Arm der Seite A mit dem Arm der Seite B, der ihn am geradesten fortsetzt
                g1 = abs(180 - _dw(a1, b1)) + abs(180 - _dw(a2, b2)); g2 = abs(180 - _dw(a1, b2)) + abs(180 - _dw(a2, b1))
                A1, A2, B1, B2 = (k_[q] for q in p_)
                erg[n_] = [(A1, B1), (A2, B2)] if g1 <= g2 else [(A1, B2), (A2, B1)]
                break
    return erg
DKW_4ARME = dkw_4arme_finden(D) if CFG.get("dkw_4arme", True) else {}
for n_, linien_ in DKW_4ARME.items():
    ntag[n_] = {**ntag.get(n_, {}), "railway:switch": "double_slip", "dkw_4arme": "yes"}
    # Enden alle vier Arme als eigene Ways am Knoten (Giesshübel), laufen keine Linien durch – der DKW-Zeichner (wie bei
    # OSM-DKW) braucht zwei durchgehende Linien: je Linie die beiden Ways zu einem zusammensetzen (Id und Tags des ersten).
    for na_, nb_ in (linien_ if CFG.get("dkw_4arme_linien", False) else []):     # aus: verschob Aarau (Pfeile nach innen, 24.11.)
        def _w_am(nn_):
            for w_ in ways.values():
                nd_ = w_["nodes"]
                for i_, x_ in enumerate(nd_):
                    if x_ == n_ and ((i_ > 0 and nd_[i_ - 1] == nn_) or (i_ + 1 < len(nd_) and nd_[i_ + 1] == nn_)): return w_
            return None
        wa_, wb_ = _w_am(na_), _w_am(nb_)
        if wa_ is None or wb_ is None or wa_ is wb_ or n_ not in (wa_["nodes"][0], wa_["nodes"][-1]) or n_ not in (wb_["nodes"][0], wb_["nodes"][-1]): continue
        if wa_["nodes"][-1] != n_: wa_ = dict(wa_, nodes=wa_["nodes"][::-1], geometry=wa_["geometry"][::-1])
        if wb_["nodes"][0] != n_: wb_ = dict(wb_, nodes=wb_["nodes"][::-1], geometry=wb_["geometry"][::-1])
        ways.pop(wb_["id"], None)
        ways[wa_["id"]] = dict(wa_, nodes=wa_["nodes"] + wb_["nodes"][1:], geometry=wa_["geometry"] + wb_["geometry"][1:])
# Regel E3 automatisch (Schritt E, 7.11.2026; Ansatz nach Daniels Aufbau Montreux Westende, REGELN «Verschachtelte
# Weichenanlagen» V4): OSM bildet eine DKW oft als Kreuzung (railway=railway_crossing) mit vier Weichen und zwei kurzen
# Bogen-Ways ab. Am Kreuzungsknoten laufen zwei Linien durch – je ein Way, der durchläuft, oder zwei Way-Enden, die sich
# gerade fortsetzen (Montreux DKW 8647/1977: ein Gleis endet am Knoten und läuft als neuer Way weiter). Liegt auf jedem der
# vier Arme höchstens «dkw_m» (20 m) vom Knoten eine Weiche und verbinden zwei kurze Ways (≤ dkw_m + 5) je einen Arm der
# einen Linie mit einem Arm der anderen (alle vier Arme belegt), ist das eine DKW: der Knoten wird ein DKW-Knoten an Ort
# (railway:switch=double_slip wie in OSM getaggte DKW), die Bogen-Ways entfallen und ihre vier Weichen werden gewöhnliche
# Punkte – das Symbol zeigt sie. Die beiden Linien bleiben unverändert (V4: die durchgehenden Gleise laufen gerade weiter;
# die Schräge zieht R45 als eine Linie durch). Mit nur einem Bogen (EKW) bleibt alles wie in OSM. cfg «dkw_auto».
DKW_AUTO = {}; LINIEN_X = {}; DKW_ZURUECK = {}
if CFG.get("dkw_auto", False):
    def _gm(g1, g2): return math.hypot((g1["lon"] - g2["lon"]) * 111320 * math.cos(math.radians(g1["lat"])), (g1["lat"] - g2["lat"]) * 110540)
    _wn = collections.defaultdict(list)
    for w_ in ways.values():
        for i_, n_ in enumerate(w_["nodes"]): _wn[n_].append((w_["id"], i_))
    def _knoten(n_): return len(_wn[n_]) >= 2
    def _nachbar(w_, i_, d_):
        L_ = 0.0; j_ = i_
        while 0 <= j_ + d_ < len(w_["nodes"]):
            L_ += _gm(w_["geometry"][j_], w_["geometry"][j_ + d_]); j_ += d_
            if _knoten(w_["nodes"][j_]): return w_["nodes"][j_], L_
        return None, L_
    def _laenge(w_): return sum(_gm(a_, b_) for a_, b_ in zip(w_["geometry"], w_["geometry"][1:]))
    def _richtung(w_, i_, d_):          # Richtung des Arms (Grad), Punkt rund 10 m vom Knoten
        L_, j_ = 0.0, i_
        while 0 <= j_ + d_ < len(w_["nodes"]) and L_ < 10: L_ += _gm(w_["geometry"][j_], w_["geometry"][j_ + d_]); j_ += d_
        g0, g1 = w_["geometry"][i_], w_["geometry"][j_]
        return math.degrees(math.atan2(g1["lat"] - g0["lat"], (g1["lon"] - g0["lon"]) * math.cos(math.radians(g0["lat"]))))
    def _gegen(a1, a2):                 # Abweichung zweier Arme von der Gegenrichtung (0 = gerade fortgesetzt)
        return abs((a1 - a2) % 360 - 180)
    _dkw_m = CFG.get("dkw_m", 20.0)
    for X_, t_ in list(ntag.items()):
        if t_.get("railway") != "railway_crossing" or X_ not in _wn: continue
        occ = [(w_, i_) for w_, i_ in _wn[X_] if w_ in ways]
        linien, enden = [], []
        for w_, i_ in occ:
            nn_ = len(ways[w_]["nodes"])
            if 0 < i_ < nn_ - 1: linien.append([(w_, i_, -1), (w_, i_, 1)])
            else: enden.append((w_, i_, 1 if i_ == 0 else -1))
        if len(enden) == 2 and len(linien) == 1: linien.append(enden)
        elif len(enden) == 4 and not linien:
            _r = [_richtung(ways[w_], i_, d_) for w_, i_, d_ in enden]
            _p = min(((0, 1, 2, 3), (0, 2, 1, 3), (0, 3, 1, 2)), key=lambda q: _gegen(_r[q[0]], _r[q[1]]) + _gegen(_r[q[2]], _r[q[3]]))
            linien = [[enden[_p[0]], enden[_p[1]]], [enden[_p[2]], enden[_p[3]]]]
        elif enden: continue
        if len(linien) != 2 or {a_[0] for a_ in linien[0]} & {a_[0] for a_ in linien[1]}: continue
        if any(_gegen(_richtung(ways[l_[0][0]], l_[0][1], l_[0][2]), _richtung(ways[l_[1][0]], l_[1][1], l_[1][2])) > 30 for l_ in linien): continue
        nb = {}
        for li_, l_ in enumerate(linien):
            for k_, (w_, i_, d_) in enumerate(l_):
                n_, L_ = _nachbar(ways[w_], i_, d_)
                nb[(li_, k_)] = n_ if n_ is not None and L_ <= _dkw_m else None
        LINIEN_X[X_] = [[a_[0] for a_ in l_] for l_ in linien]      # Linien je Kreuzung (auch ohne DKW, V2/V3)
        if None in nb.values() or len(set(nb.values())) != 4: continue
        _lw = {a_[0] for l_ in linien for a_ in l_}
        boegen = []
        for w_ in ways.values():
            if w_["id"] in _lw or _laenge(w_) > _dkw_m + 5: continue
            if any(_knoten(n_) for n_ in w_["nodes"][1:-1]): continue
            e_ = {w_["nodes"][0], w_["nodes"][-1]}
            for ka in (0, 1):
                for kb in (0, 1):
                    if e_ == {nb[(0, ka)], nb[(1, kb)]}: boegen.append((w_["id"], ka, kb))
        if len(boegen) != 2 or {b_[1] for b_ in boegen} != {0, 1} or {b_[2] for b_ in boegen} != {0, 1}: continue
        DKW_ZURUECK[X_] = ([ways[b_[0]] for b_ in boegen], {n_: dict(ntag.get(n_, {})) for n_ in [X_, *nb.values()]})
        for bid_, _, _ in boegen: ways.pop(bid_, None)
        for n_ in nb.values():                              # Bogenweichen: zeigt das Symbol
            ntag[n_] = {k_: v_ for k_, v_ in ntag.get(n_, {}).items() if k_ not in ("railway", "railway:switch", "railway:switch:configuration")}
        ntag[X_] = {**t_, "railway": "switch", "railway:switch": "double_slip", "dkw_auto": "yes"}
        DKW_AUTO[X_] = dict(linien=[[a_[0] for a_ in l_] for l_ in linien], boegen=[b_[0] for b_ in boegen], weichen=sorted(nb.values()))
    if DKW_AUTO and (ARGS.dbg or os.environ.get("SEGDUMP") or os.environ.get("DKWDBG")): print("DKW_AUTO", DKW_AUTO)
# Bahnhof: Stationsknoten, der dem Normalspurnetz am nächsten liegt
allpts = [(g["lat"], g["lon"]) for w in ways.values() for g in w["geometry"]]
def nearest_rail(e):
    return min((e["lat"] - la) ** 2 + ((e["lon"] - lo) * 0.68) ** 2 for la, lo in allpts)
ST = min(STN, key=nearest_rail) if STN else None
CFG["title"] = CFG.get("titel") or (ST["tags"].get("name", key).split("/")[0].strip() if ST else key)   # «titel»: Knotenplan (3.11.2026)
lat0, lon0 = (ST["lat"], ST["lon"]) if ST else np.mean(allpts, axis=0)
kx = 111320 * math.cos(math.radians(lat0)); ky = 110540
xy = lambda p: ((p["lon"] - lon0) * kx, (p["lat"] - lat0) * ky)
P = {}
for w in [*ways.values(), *(b_ for v_ in DKW_ZURUECK.values() for b_ in v_[0])]:
    for n, g in zip(w["nodes"], w["geometry"]):
        P[n] = xy(g)
LL = {n: (g["lat"], g["lon"]) for w in ways.values() for n, g in zip(w["nodes"], w["geometry"])}
PLAT = [e for e in D if e["type"] == "way" and (e["tags"].get("railway") == "platform"
        or e["tags"].get("public_transport") == "platform")
        and not (e["tags"].get("disused") == "yes" or "disused:public_transport" in e["tags"] or "abandoned:railway" in e["tags"])
        # Verladerampen sind keine Perrons (29.10.2026, Autoverlad Sagliains: railway=platform mit motor_vehicle=designated)
        and not (e["tags"].get("motor_vehicle") in ("designated", "yes") or "loading" in e["tags"].get("description", "").lower()
                 or e["tags"].get("platform") == "loading")]   # stillgelegt nicht zeichnen (20.10.)
# Bushaltekanten sind keine Perrons (5.11.2026, Montbovon: Bushalt «Montbovon, gare» als 16-m-Perron an Gl. 3; Lenk A/B/C):
# highway=platform ohne railway=platform, im Mittel mehr als 6 m vom nächsten Gleis. (St. Stephan: Bahnperron nur als
# highway=platform getaggt, 1,8 m neben dem Gleis – bleibt.)
def _bushalt(e):
    if e["tags"].get("highway") != "platform" or e["tags"].get("railway") == "platform": return False
    # ausdrücklich nur Bus (25.12.2026, Pin g8tc Baden: Bushalt «Stein» auf der Strasse über dem Schlossbergtunnel, unter 6 m neben dem Gleis)
    if e["tags"].get("bus") == "yes" and not any(e["tags"].get(k_) == "yes" for k_ in ("train", "tram", "light_rail", "subway")): return True
    from shapely.geometry import LineString as _LSb, Point as _Pb
    _gl = [_LSb([xy(g) for g in w["geometry"]]) for w in ways.values() if len(w["geometry"]) > 1]
    if not _gl: return False
    _pt = [xy(g) for g in e["geometry"]]
    return sum(min(l_.distance(_Pb(p_)) for l_ in _gl) for p_ in _pt) / len(_pt) > 6
PLAT = [e for e in PLAT if not _bushalt(e)]
# Perronfläche und Perronkanten (REGELN 1.17, T0 «Perrons», 19.12.2026, Uetliberg e92h: Fläche + Kanten «1»/«2» gaben drei
# Perrons, einer davon als Mittelperron): liegt eine Perronkante (offener Way) auf dem Rand einer Perronfläche (≤ 4 m auf
# mindestens 60 % ihrer Länge), gilt die Kante (sie trägt die Gleisnummer); die Fläche wird nicht zusätzlich gezeichnet.
def _pl_layer(e):
    try: return int(float(str(e["tags"].get("layer", "0")).split(";")[0]))
    except ValueError: return 0
def _flaeche_mit_kanten(e):
    g_ = e["geometry"]
    if len(g_) < 4 or (g_[0]["lat"], g_[0]["lon"]) != (g_[-1]["lat"], g_[-1]["lon"]): return False
    from shapely.geometry import LineString as _LSf, Point as _Pf
    _rand = _LSf([xy(p_) for p_ in g_])
    for k_ in PLAT:
        gk_ = k_["geometry"]
        if _pl_layer(k_) != _pl_layer(e): continue          # Perron darunter ist keine Kante der Fläche (Biel: Gl. 11 unter 9/10, 25.12.2026)
        if k_ is e or len(gk_) < 2 or (gk_[0]["lat"], gk_[0]["lon"]) == (gk_[-1]["lat"], gk_[-1]["lon"]): continue
        _pk_ = [xy(p_) for p_ in gk_]; _lk = _LSf(_pk_)
        if _lk.length < 3: continue
        _n = max(2, int(_lk.length / 2)); _qs = [_lk.interpolate(i_ / (_n - 1), normalized=True) for i_ in range(_n)]
        if sum(_rand.distance(q_) <= 4 for q_ in _qs) >= 0.6 * _n: return True
    return False
# Perron eines Gleises, das nicht im Plan ist (REGELN 1.17, T0 «Perrons», 22.12.2026, Aarau mkad: WSB-Perron am Abstellgleis
# der Normalspur; Glion 1vjo: Perron der Standseilbahn; Basel/Brünnen: Tramhalte): ein Bahnperron liegt höchstens ~3 m neben
# seinem Gleis. Liegt der Umriss nirgends näher als 5,5 m an einem Gleis des Plans, gehört er nicht hierher.
def _fremder_perron(e):
    from shapely.geometry import LineString as _LSn
    _gl = [_LSn([xy(g) for g in w["geometry"]]) for w in ways.values() if len(w["geometry"]) > 1]
    return bool(_gl) and len(e["geometry"]) > 1 and min(map(_LSn([xy(g) for g in e["geometry"]]).distance, _gl)) > 5.5
_fr_weg = [e for e in PLAT if _fremder_perron(e)]
if (ARGS.dbg or os.environ.get("PERDBG")) and _fr_weg: print("PERRON-FREMD weg", [(e["id"], e["tags"].get("ref"), e["tags"].get("name") or e["tags"].get("operator")) for e in _fr_weg])
PLAT_FREMD = {e["id"] for e in _fr_weg}       # nur beim Zeichnen weg; Fenster, Ebenen und Meterspur-Zusatz (Solothurn RBS) unverändert
_fl_weg = [e for e in PLAT if _flaeche_mit_kanten(e)]
if (ARGS.dbg or os.environ.get("PERDBG")) and _fl_weg: print("PERRON-FLAECHE weg (Kanten)", [e["id"] for e in _fl_weg])
PLAT = [e for e in PLAT if e not in _fl_weg]
# Perron auf anderer Ebene (K0d 24.11.2026, Selnau/Zürich HB SZU: Tramhaltekanten «Bahnhof Selnau», «Bahnhofplatz/HB» auf dem
# Platz, die SZU-Gleise zwei Ebenen tiefer im Tunnel): liegt jedes Gleis bis 15 m neben dem Perron mindestens zwei Ebenen
# (OSM layer, fehlt = 0) höher oder tiefer, gehört der Perron nicht zu diesen Gleisen. cfg «perron_ebene»: false = aus.
if CFG.get("perron_ebene", True):
    def _anderer_layer(e, ab=2):
        from shapely.geometry import LineString as _LSl, Point as _Pl
        def _ly(t):
            try: return int(float(str(t.get("layer", "0")).split(";")[0]))
            except ValueError: return 0
        _pe = [xy(g) for g in e["geometry"]]
        _pg = _LSl(_pe) if len(_pe) > 1 else _Pl(_pe[0])
        _nah = [w for w in ways.values() if len(w["geometry"]) > 1 and _LSl([xy(g) for g in w["geometry"]]).distance(_pg) <= 15]
        return bool(_nah) and all(abs(_ly(w["tags"]) - _ly(e["tags"])) >= ab for w in _nah)
    _weg = [e for e in PLAT if _anderer_layer(e)]
    if ARGS.dbg and _weg: print("PERRON-EBENE weg", [(e["id"], e["tags"].get("name")) for e in _weg])
    PLAT = [e for e in PLAT if e not in _weg]
    # Perron unter den Gleisen mit eigener Gleisnummer, die kein Gleis des Plans trägt (Biel Gl. 11 der Meterspur, 25.12.2026, Pin
    # 6iz2): schon eine Ebene Unterschied reicht; nur beim Zeichnen weg wie die übrigen fremden Perrons
    _nrn = {w["tags"].get("railway:track_ref") for w in ways.values()}
    for e in PLAT:
        _nr = set(filter(None, re.split(r"[;,/ ]+", e["tags"].get("ref", ""))))
        if _nr and _pl_layer(e) < 0 and not _nr & _nrn and _anderer_layer(e, 1): PLAT_FREMD.add(e["id"])

# Nebengleis-Tag mitten in einem Streckengleis (Pin s0io, 22.12.2026, Klosters Dorf Gl. 1: zwei Ways service=siding zwischen
# zwei Stücken der 910, dazwischen keine Weiche – «wenn ohne Weichen über kurze Strecke dünn, dann durchziehen»): eine Kette
# aus Nebengleis-Ways (bis 300 m), die an beiden Enden ohne Weiche in ein Streckengleis übergeht, ist Streckengleis.
# REGELN 1.24 d; gilt für alle Pläne, kein Schalter.
_sv_an = collections.defaultdict(list)
for w in ways.values():
    for i_, n in enumerate(w["nodes"]): _sv_an[n].append((w["id"], i_ in (0, len(w["nodes"]) - 1)))
# Weichen zählen nach OSM, auch wenn ihr Nebengleis im Plan weggelassen ist (Zweisimmen 23908942: Weiche zu einem Abstellgleis)
_sv_w = collections.defaultdict(set)
for e in D:
    if e["type"] == "way" and e.get("tags", {}).get("railway") in ("rail", "narrow_gauge", "light_rail", "tram"):
        for n in e.get("nodes", []): _sv_w[n].add(e["id"])
_sv_neu = set()
for w0 in [w for w in ways.values() if not w["tags"].get("service")]:
    for n0 in (w0["nodes"][0], w0["nodes"][-1]):
        kette, n, prev, lg_ = [], n0, w0["id"], 0.0
        while len(_sv_an[n]) == 2 and len(_sv_w[n]) <= 2 and all(e_ for _, e_ in _sv_an[n]):   # genau zwei Way-Enden: keine Weiche
            nx_ = [x for x, _ in _sv_an[n] if x != prev]
            if len(nx_) != 1 or nx_[0] == w0["id"]: break
            sv = ways[nx_[0]]
            if not sv["tags"].get("service"):
                if kette: _sv_neu |= set(kette)
                break
            lg_ += sum(math.dist(P[p_], P[q_]) for p_, q_ in zip(sv["nodes"], sv["nodes"][1:]))
            if lg_ > 300 or sv["id"] in kette: break
            kette.append(sv["id"]); prev = sv["id"]; n = sv["nodes"][-1] if sv["nodes"][0] == n else sv["nodes"][0]
for wid in _sv_neu:
    t_ = dict(ways[wid]["tags"]); t_["_service"] = t_.pop("service"); ways[wid] = dict(ways[wid], tags=t_)
if _sv_neu: print("Streckengleis durchgezogen (REGELN 1.24 d):", sorted(_sv_neu))

# Stumpen ohne service-Tag (REGELN 1.24 e, 25.12.2026, Pin rap4 Le Tremblex «nebengleis nicht fett, oder?»): ein Gleis ohne
# service, Linien- und Gleisnummer, das an einer Weiche beginnt und nach höchstens 300 m am Prellbock endet, ist ein Nebengleis,
# wenn kein Perron daran liegt. Gilt für alle Pläne, kein Schalter.
def _gleis_am_perron(L_, pl_, andere):      # Perrongleis: mindestens 30 m bis 12 m am Perron, und kein anderes Gleis dazwischen
    if L_.distance(pl_) > 12 or L_.intersection(pl_.buffer(12)).length < 30: return False
    from shapely.geometry import LineString as _LSg
    from shapely.ops import nearest_points as _np2
    q_ = [L_.interpolate(t_) for t_ in np.arange(0, L_.length, 5.0)]
    st_ = [_LSg([p_, _np2(p_, pl_)[1]]) for p_ in q_ if 0.5 < p_.distance(pl_) <= 12]
    return not st_ or sum(any(o_.crosses(g_) for o_ in andere) for g_ in st_) <= 0.5 * len(st_)
def _way_linien():
    from shapely.geometry import LineString as _LSg
    return {w["id"]: _LSg([P[n] for n in w["nodes"]]) for w in ways.values() if len(w["nodes"]) > 1}
_wl0 = _way_linien(); _an_n = collections.defaultdict(set)
for w in ways.values():
    for n_ in w["nodes"]: _an_n[n_].add(w["id"])
for w in list(ways.values()):
    t_ = w["tags"]
    if t_.get("service") or t_.get("ref") or t_.get("railway:track_ref") or w["id"] not in _wl0 or _wl0[w["id"]].length > 300: continue
    e0_, e1_ = w["nodes"][0], w["nodes"][-1]
    if ntag.get(e0_, {}).get("railway") == "buffer_stop": e0_, e1_ = e1_, e0_
    if ntag.get(e1_, {}).get("railway") != "buffer_stop" or len(_an_n[e1_]) != 1 or ntag.get(e0_, {}).get("railway") != "switch": continue
    from shapely.geometry import LineString as _LSs
    if any(_gleis_am_perron(_wl0[w["id"]], _LSs([xy(g) for g in e["geometry"]]), [L_ for i_, L_ in _wl0.items() if i_ != w["id"]])
           for e in PLAT if len(e.get("geometry", [])) > 1): continue
    ways[w["id"]] = dict(w, tags=dict(t_, service="siding")); print("Stumpen ohne service-Tag ist Nebengleis (REGELN 1.24 e):", w["id"])

# Verbindung zweier eingleisiger Linien (REGELN 1.24 f, 25.12.2026, Pin 49e3 Klosters Platz «Gleis aus 2 Rtg Vereina und Davos
# müsste fett sein ebenso wie die DKW»): verbindet ein Spurwechsel zwei Streckengleise verschiedener Linien, die beide
# eingleisig sind, fahren die Züge der einen Linie darüber zu den Perrons der andern – Hauptgleis, kein Gleiswechsel.
# In mehrgleisigen Köpfen (Olten, Aarau) bleibt er dünn. Gilt für alle Pläne, kein Schalter.
def _eingleisig(w_):
    m_ = _wl0[w_["id"]].interpolate(0.5, normalized=True)
    return not any(o["id"] != w_["id"] and o["id"] in _wl0 and not o["tags"].get("service") and o["tags"].get("ref") == w_["tags"]["ref"]
                   and not set(o["nodes"]) & set(w_["nodes"]) and _wl0[o["id"]].distance(m_) < 12 for o in ways.values())
_hp_n = collections.defaultdict(list); _dick24, _duenn24 = set(), set()      # wirken erst beim Zeichnen (nur Dicke/Farbe), Ebenen bleiben
for w in ways.values():
    if not w["tags"].get("service") and w["tags"].get("ref"):
        for n_ in w["nodes"]: _hp_n[n_].append(w)
for w in list(ways.values()):
    if w["tags"].get("service") != "crossover" or w["id"] not in _wl0: continue
    A_, B_ = _hp_n[w["nodes"][0]], _hp_n[w["nodes"][-1]]
    ra_, rb_ = {x["tags"]["ref"] for x in A_}, {x["tags"]["ref"] for x in B_}
    if len(ra_) != 1 or len(rb_) != 1 or ra_ == rb_ or not all(_eingleisig(x) for x in A_ + B_ if x["id"] in _wl0): continue
    _dick24.add(w["id"]); print("Verbindung zweier eingleisiger Linien ist Hauptgleis (REGELN 1.24 f):", w["id"], sorted(ra_ | rb_))

# Hauptgleis aus Funktion (3.11.2026, MOB: «Streckengleis fett und Nebengleis dünn» stimmte nicht – Lenk: die 321 endet
# vor dem Bahnhof und läuft als service=siding/yard zu den Perrons, alles dünn; Zweisimmen: Zufahrt zu Gl. 3/5 dünn).
# cfg «hauptgleis_funktion» (Regionen an): ein Nebengleis gilt als Hauptgleis, wenn
#   a) es auf mindestens 30 m höchstens 12 m neben einem Perron liegt (Perrongleis), oder
#   b) ein Streckengleis an seinem Ende endet und es dort allein weiterläuft (Fortsetzung des Streckengleises),
#      weiter bis zum nächsten Perrongleis, einer Verzweigung oder dem Gleisende.
# Reiner Meterspurbahnhof ausserhalb der Linien-Regionen (REGELN 1.25/1.17, 26.12.2026, Biel – Ins): dieselben Mindestlängen wie bei MOB und
# Vereina, sonst schrumpft ein Kreuzungsgleis von 60 m auf zwei Schrägen (Nidau, Brüttelen, Ins Dorf)
if ways and all(w["tags"].get("spur") in ("1000", "800") for w in ways.values()):
    for k_, v_ in dict(gleis_mindestlaenge=True, perron_min_px=40, perron_standard_px=80).items(): CFG.setdefault(k_, v_)
if CFG.get("hauptgleis_funktion", False):
    from shapely.geometry import LineString as _LSh
    _pl = [_LSh([xy(g) for g in e["geometry"]]) for e in PLAT if len(e.get("geometry", [])) > 1]
    _neu_h = set()
    _wl = {w["id"]: _LSh([P[n] for n in w["nodes"]]) for w in ways.values() if len(w["nodes"]) > 1}
    _an = lambda L_, pl_: L_.distance(pl_) <= 12 and L_.intersection(pl_.buffer(12)).length >= 30
    for pl_ in _pl:
        # Perron, an dem schon ein Hauptgleis liegt: nichts ändern (Zweisimmen: Abstellgleise neben BLS-Perrons)
        if any(_an(_wl[w["id"]], pl_) for w in ways.values() if w["id"] in _wl and not w["tags"].get("service")): continue
        for w in ways.values():
            if w["id"] in _wl and w["tags"].get("service") and w["tags"].get("service") != "crossover" and _an(_wl[w["id"]], pl_): _neu_h.add(w["id"])
    _ends = collections.defaultdict(list)
    for w in ways.values():
        for n in (w["nodes"][0], w["nodes"][-1]): _ends[n].append(w["id"])
    _mid = collections.Counter(n for w in ways.values() for n in w["nodes"][1:-1])
    # b) nur eine Kette, die ein Perrongleis erreicht (sonst liefe die Fortsetzung in Abstellanlagen, Zweisimmen)
    _perron_h = set(_neu_h)
    for w0 in [w for w in ways.values() if not w["tags"].get("service")]:
        for n0 in (w0["nodes"][0], w0["nodes"][-1]):
            kette, n, prev = [], n0, w0["id"]
            while not _mid[n] and len(_ends[n]) == 2 and len(kette) < 6:
                nx_ = [x for x in _ends[n] if x != prev][0]; sv = ways[nx_]
                if not sv["tags"].get("service") or (sv["tags"].get("service") == "crossover" and sv["tags"].get("usage") not in ("main", "branch")): break   # Zweisimmen: Zufahrt als crossover/usage=branch
                kette.append(nx_)
                if nx_ in _perron_h: break
                prev = nx_; n = sv["nodes"][-1] if sv["nodes"][0] == n else sv["nodes"][0]
            if kette and kette[-1] in _perron_h: _neu_h |= set(kette)
    # liegt zwischen Gleis und Perron überall ein anderes Gleis, ist es kein Perrongleis und bleibt dünn (25.12.2026, Pin yu7h Lenk:
    # zwei Abstellgleise hinter dem Perrongleis); nur die Dicke, die Ebenen bleiben
    _duenn24 |= {i_ for i_ in _perron_h if not any(_gleis_am_perron(_wl[i_], pl_, [o_ for j_, o_ in _wl.items() if j_ != i_]) for pl_ in _pl)}
    # c) Verbindung mit usage=main/branch zwischen zwei Streckengleisen (Zweisimmen: Zufahrt der MOB zu Gl. 3/5 als
    #    service=crossover, usage=branch, dünn gezeichnet)
    _hn = collections.defaultdict(set)
    for w in ways.values():
        if not w["tags"].get("service"):
            for n in w["nodes"]: _hn[n].add(w["id"])
    _xw = [w for w in ways.values() if w["tags"].get("service") == "crossover" and w["tags"].get("usage") in ("main", "branch")]
    _par_x = {w["id"]: w["id"] for w in _xw}
    def _fx(a):
        while _par_x[a] != a: a = _par_x[a]
        return a
    _xn = collections.defaultdict(list)
    for w in _xw:
        for n in (w["nodes"][0], w["nodes"][-1]): _xn[n].append(w["id"])
    for n, l_ in _xn.items():
        for a, b in zip(l_, l_[1:]): _par_x[_fx(a)] = _fx(b)
    _kx = collections.defaultdict(list)
    for w in _xw: _kx[_fx(w["id"])].append(w)
    for ks in _kx.values():                  # Kette von Verbindungen, die an beiden Enden Streckengleise erreicht
        _ber = {wid for w in ks for n in (w["nodes"][0], w["nodes"][-1]) for wid in _hn[n]}
        if len(_ber) < 2: continue
        # Spurwechsel (Randzone 4.11.2026, Vernex Linie 100): verbindet die Kette zwei parallel laufende Streckengleise
        # derselben Linie (jedes Ende ≤ 6 m neben dem anderen Gleis), bleibt sie Gleiswechsel
        _ec = collections.Counter(n for w in ks for n in (w["nodes"][0], w["nodes"][-1]))
        _en = [n for n, k in _ec.items() if k == 1]
        if len(_en) == 2:
            from shapely.geometry import Point as _PtSh
            _a, _b = _en
            if any(A != B and ways[A]["tags"].get("ref") and ways[A]["tags"].get("ref") == ways[B]["tags"].get("ref")
                   and A in _wl and B in _wl and _wl[A].distance(_PtSh(P[_b])) <= 6 and _wl[B].distance(_PtSh(P[_a])) <= 6
                   for A in _hn[_a] for B in _hn[_b]):
                continue
        _neu_h |= {w["id"] for w in ks}
    for wid in _neu_h:
        t_ = dict(ways[wid]["tags"]); t_["_service"] = t_.pop("service"); ways[wid] = dict(ways[wid], tags=t_)
    if _neu_h: print("Hauptgleis aus Funktion:", sorted(_neu_h))

# TG1 (Daniel 15.12. «Lücken als Ortswissen», REGELN 6): nur Lücken aus spurplan/netz/osm_luecken.json werden geschlossen.
# Die Geometrie (alt R27/R27b) findet nur noch Kandidaten; fehlt einer in der Liste, bleibt das Gleis offen (OSM-Befund «OZ»).
_OSM_LUECKEN = set()
try:
    for e_ in json.load(open(_osm_luecken_datei() or "osm_luecken.json"))["luecken"]:
        _OSM_LUECKEN.add((e_["regel"], e_["way"], e_["ende"], e_.get("an", e_.get("auf_way"))))
        if e_.get("zwischen"): _OSM_LUECKEN.add((e_["regel"], e_["way"], e_["ende"], frozenset(e_["zwischen"])))      # OSM teilt Ways (Saanen 2.1.2027): die Nachbarknoten bleiben
except (OSError, KeyError, ValueError) as e_: print("WARNUNG osm_luecken.json nicht gelesen (keine Lücke wird geschlossen):", e_)
def _tg1_luecke(d_):         # TG1 (15.12.): Protokoll jeder gefundenen Lücke (geschlossen = in der Liste, sonst OSM-Befund)
    d_ = dict(d_, geschlossen=any((d_["regel"], d_["way"], d_["ende"], x_) in _OSM_LUECKEN for x_ in (d_.get("an", d_.get("auf_way")), frozenset(d_.get("zwischen") or ()))))
    if not d_["geschlossen"]: print("OSM-BEFUND Lücke nicht in osm_luecken.json, bleibt offen:", d_["regel"], d_["way"], d_["ende"])
    d_ = dict(d_, plan=key, hauptgleise=bool(getattr(ARGS, "hauptgleise", False)), ll=list(LL.get(d_["ende"], ())) if "LL" in globals() else None)
    print("TG1-LUECKE", json.dumps(d_))
    if os.environ.get("TG1_LUECKEN"):
        try:
            os.makedirs(os.path.dirname(os.environ["TG1_LUECKEN"]) or ".", exist_ok=True)
            with open(os.environ["TG1_LUECKEN"], "a") as f_: f_.write(json.dumps(d_) + "\n")
        except OSError as e_: print("TG1-LUECKE nicht geschrieben:", e_)
    return d_["geschlossen"]
# Regel 27: OSM-Lücken schliessen - offenes Gleisende ohne Prellbock, das < 6 m neben einem Knoten
# eines anderen Gleises liegt, wird mit diesem verbunden (Rothrist Gl. 1 endete 4,6 m vor der Weiche)
_deg = collections.Counter(n for w in ways.values() for n in w["nodes"])
_own = collections.defaultdict(set)
for w in ways.values():
    for n in w["nodes"]: _own[n].add(w["id"])
_ends = [(w, k) for w in ways.values() for k in (0, -1)
         if _deg[w["nodes"][k]] == 1 and ntag.get(w["nodes"][k], {}).get("railway") != "buffer_stop"
         and w["nodes"][k] > -10 ** 14]      # künstliche Randknoten des Kreisausschnitts (region_vorbereiten) sind Datenrand
if _ends and CFG["rules"].get("r27", True):
    from scipy.spatial import cKDTree as _KD
    _ids = list(P); _kd = _KD(np.array([P[n] for n in _ids]))
    for w, k in _ends:
        n = w["nodes"][k]
        for dist_, j in zip(*_kd.query(P[n], k=min(6, len(_ids)))):
            if j >= len(_ids): continue          # weniger als 6 Knoten im Ausschnitt (Doppelspurbeginn im Vereinatunnel)
            m = _ids[j]
            if m == n or dist_ > CFG.get("r27_m", 6) or _own[m] & _own[n] or m in w["nodes"]: continue     # cfg r27_m (Standard 6 m)
            # nur in Verlängerung des Gleises (nicht seitlich auf ein Nachbargleis)
            _pv = w["nodes"][k - 1] if k == -1 else w["nodes"][1]
            _u = np.subtract(P[n], P[_pv]); _v = np.subtract(P[m], P[n])
            if np.linalg.norm(_u) < 1e-6 or np.dot(_u, _v) < 0.9 * np.linalg.norm(_u) * np.linalg.norm(_v): continue
            # TG1 (Daniel 15.12.: OSM-Lücken als Ortswissen statt Geometrie): jede Schliessung protokollieren – Grundlage der Liste
            if _tg1_luecke(dict(regel="r27", way=w["id"], ende=n, an=m, way_an=sorted(_own[m]), m=round(float(dist_), 2))):
                w["nodes"][k] = m; _deg[m] += 1
            break
_bx = [p[0] for p in P.values()]; _by = [p[1] for p in P.values()]
_Rdata = max(math.hypot(*p) for p in P.values())
_circ = sum(math.hypot(*p) > 0.93 * _Rdata for p in P.values()) > 6     # Daten kreisförmig ausgeschnitten (cut.py)
_GLEISENDEN = set(CFG.get("gleisenden", []))      # Regionen: Knoten, die auch in den Schweiz-Daten Gleisenden sind (Rochers de Naye)
def at_data_edge(n, tol=60):
    if n in _GLEISENDEN: return False
    if -2 * 10 ** 15 < n < -10 ** 14: return True     # künstlicher Randknoten des Kreisausschnitts (region_vorbereiten.kreis_runs; ≤ -3e15: Verdichtung)
    x_, y_ = P[n]
    if _circ and math.hypot(x_, y_) > _Rdata - 2 * tol: return True
    return min(x_ - min(_bx), max(_bx) - x_, y_ - min(_by), max(_by) - y_) < tol

# Regel 27b (29.10.2026, Susch Gl. 1): offenes Ende eines Perrongleises ohne Prellbock, nicht am Ausschnittrand, das parallel (< 15°) und
# höchstens 12 m neben einem Streckengleis aufhört: in OSM fehlt die Weiche. Das Gleis wird schräg vorwärts an das
# Nachbargleis angeschlossen (Knoten 2,5 × Seitenabstand, mindestens 8 m, weiter vorne). cfg rules.r27b: false schaltet ab.
if CFG["rules"].get("r27b", True):
    _deg = collections.Counter(n for w in ways.values() for n in w["nodes"])
    _own = collections.defaultdict(set)
    for w in ways.values():
        for n in w["nodes"]: _own[n].add(w["id"])
    def _richtung(ns_, k_):                 # Richtung am Ende k_ über ~20 m
        e_ = ns_[k_]; idx = range(len(ns_) - 2, -1, -1) if k_ == -1 else range(1, len(ns_))
        for j_ in idx:
            if math.dist(P[ns_[j_]], P[e_]) >= 20: return np.subtract(P[e_], P[ns_[j_]])
        return np.subtract(P[e_], P[ns_[0 if k_ == -1 else -1]])
    # nur Perrongleise, die am anderen Ende angeschlossen sind: sie müssen durchfahrbar sein; andere offene Enden sind oft
    # echte Stumpfgleise ohne Prellbock-Tag (Solothurn Gl. 953) oder isolierte Stücke (Klosters)
    from shapely.geometry import LineString as _LS27
    _pl_ls = [_LS27([xy(g) for g in e["geometry"]]) for e in PLAT if len(e["geometry"]) > 1]
    from shapely.ops import unary_union as _uu27
    _pl_band = _uu27([q_.buffer(15) for q_ in _pl_ls]) if _pl_ls else None      # Perron-Band, nicht doppelt zählen
    _wn = collections.defaultdict(list)
    for w_ in ways.values():
        for n_ in (w_["nodes"][0], w_["nodes"][-1]): _wn[n_].append(w_)
    def _am_perron(w0, n0):
        """Gleis ab dem offenen Ende n0 bis zur nächsten Weiche: liegt es bis 15 m an einem Perron, und ist es am anderen
        Ende über eine Weiche angeschlossen? (Susch: Ende 91 m nach dem Perron, Weiche am anderen Ende; Klosters: ein
        an beiden Enden offenes Stück neben Perron 1 bleibt, wie es ist.)"""
        if not _pl_ls: return False
        seen, todo, nah, angeschl, ab_sum = {w0["id"]}, [(w0, n0)], False, False, 0.0
        while todo:
            w_, von = todo.pop()
            pts_ = [P[n_] for n_ in w_["nodes"] if n_ in P]
            # wirklich am Perron entlang (≥ 30 m im 15-m-Band), nicht nur daran gestreift (6.11.2026, Susch: das
            # Abstellgleis lag 24 m im Band und wurde an das Streckengleis angeschlossen, Hinweis f72c…; Caux-Abstellgleis 18 m, seither Stumpen, Rückfrage)
            if len(pts_) >= 2:
                _L_ = _LS27(pts_); ab_sum += _L_.intersection(_pl_band).length
                if ab_sum >= CFG.get("r27b_perron_m", 30): nah = True
            for n_ in (w_["nodes"][0], w_["nodes"][-1]):
                if n_ == von: continue
                if _deg[n_] >= 3 or ntag.get(n_, {}).get("railway") == "switch": angeschl = True; continue
                if _deg[n_] == 2:
                    for x_ in _wn[n_]:
                        if x_["id"] not in seen: seen.add(x_["id"]); todo.append((x_, n_))
        return nah and angeschl
    for w in list(ways.values()):
        for k in (0, -1):
            n = w["nodes"][k]
            if _deg[n] != 1 or ntag.get(n, {}).get("railway") == "buffer_stop" or at_data_edge(n): continue
            if not _am_perron(w, n): continue
            # Gleis mit eigener Gleisnummer in OSM (railway:track_ref): sorgfältig erfasst, das offene Ende ist ein echtes
            # Stumpfende (6.11.2026, Regression Zofingen: Gl. 40 der Linie 504 endet 5 m neben Gl. 1 und wurde seit 29.10.
            # an Gl. 1 angeschlossen – Topologie gegen OSM und gegen die Abnahme). Susch Gl. 1 (Anlass) hat keine Nummer.
            if w["tags"].get("railway:track_ref"): continue
            # Endet daneben (< 30 m) ein weiteres Gleis, ist es ein Kopfbahnhof mit Stumpfgleisen, keine fehlende Weiche
            # (5.11.2026, Rochers de Naye: beide Endgleise hören vor dem Tunnel nebeneinander auf)
            if any(m_ != n and _deg[m_] == 1 and m_ > -10 ** 14 and m_ in P and math.dist(P[m_], P[n]) < 30
                   for w_ in ways.values() for m_ in (w_["nodes"][0], w_["nodes"][-1])): continue
            u = _richtung(w["nodes"], k); Lu = float(np.linalg.norm(u))
            if Lu < 5: continue
            u = u / Lu; best = None
            for w2 in ways.values():
                if w2["id"] in _own[n] or w2["tags"].get("service"): continue      # nur an Streckengleise (Stumpen bleiben Stumpen)
                if (w2["tags"].get("layer", "0") != w["tags"].get("layer", "0") or w2["tags"].get("bridge") or w2["tags"].get("tunnel")) \
                        and not (w["tags"].get("bridge") or w["tags"].get("tunnel")): continue      # keine Weiche auf Brücke/in Tunnel einer anderen Ebene
                # (6.11.2026, Regression Aarburg-Oftringen: Abstellgleis über Gl. 3 wurde an die Aarebrücke, layer=1, angeschlossen)
                for i2 in range(len(w2["nodes"]) - 1):
                    A_, B_ = np.array(P[w2["nodes"][i2]], float), np.array(P[w2["nodes"][i2 + 1]], float)
                    t_ = B_ - A_; Lt = float(np.linalg.norm(t_))
                    if Lt < 1e-6 or abs(float(t_ @ u)) / Lt < math.cos(math.radians(15)): continue
                    # Seitenabstand des Endes zum Gleis, Treffpunkt der Schräge 2,5 × Seitenabstand (mind. 8 m) weiter vorne
                    lat_ = abs(float((np.array(P[n]) - A_) @ np.array([-t_[1], t_[0]]) / Lt))
                    if lat_ > 12 or lat_ < 1.5: continue
                    q_ = np.array(P[n]) + u * max(8.0, 2.5 * lat_)
                    f_ = float((q_ - A_) @ t_) / (Lt * Lt)
                    if not 0 <= f_ <= 1: continue
                    if best is None or lat_ < best[0]: best = (lat_, w2, i2, A_ + f_ * t_, f_)
            if best:
                # kein drittes Gleis zwischen Ende und Streckengleis (3.11.2026, La Tine: Stumpen neben dem Kreuzungsgleis
                # wurde über dieses hinweg ans Streckengleis angeschlossen; D. Eckenstein: «Stumpen nur Seite Zweisimmen»)
                _sch = _LS27([P[n], tuple(best[3])])
                if any(_LS27([P[m_] for m_ in w3["nodes"] if m_ in P]).distance(_sch) < 1.0 for w3 in ways.values()
                       if w3["id"] not in _own[n] and w3["id"] != best[1]["id"] and len(w3["nodes"]) > 1): best = None
            if best and not _tg1_luecke(dict(regel="r27b", way=w["id"], ende=n, auf_way=best[1]["id"],
                                              zwischen=[best[1]["nodes"][best[2]], best[1]["nodes"][best[2] + 1]],
                                              f=round(float(best[4]), 4), seitenabstand_m=round(float(best[0]), 2))):
                best = None             # nicht in der Liste: offen lassen (OSM-Befund)
            if best:
                lat_, w2, i2, pt_, f_ = best
                nid = -(len(P) + 1000)
                P[nid] = (float(pt_[0]), float(pt_[1])); ntag[nid] = {"railway": "switch"}
                _a, _b = w2["nodes"][i2], w2["nodes"][i2 + 1]
                LL[nid] = tuple(np.array(LL[_a]) + f_ * (np.array(LL[_b]) - np.array(LL[_a]))) if _a in LL and _b in LL else LL.get(_a)
                w2["nodes"].insert(i2 + 1, nid)
                if k == -1: w["nodes"].append(nid)
                else: w["nodes"].insert(0, nid)
                _deg[nid] += 3; _deg[n] += 1
                if ARGS.dbg: print("R27b", w["id"], "Ende", n, "-> neue Weiche auf", w2["id"], f"Seitenabstand {lat_:.1f} m")

# ------------------------------------------------------ 1. Referenzachse
G = collections.defaultdict(list)
for w in ways.values():
    t = w["tags"]
    f = 1 if t.get("usage") == "main" else 2 if not t.get("service") else 6
    for a, b in zip(w["nodes"], w["nodes"][1:]):
        L = math.dist(P[a], P[b]) * f
        G[a].append((b, L)); G[b].append((a, L))
deg = collections.Counter()
for w in ways.values():
    for a_, b_ in zip(w["nodes"], w["nodes"][1:]): deg[a_] += 1; deg[b_] += 1
ends_ = [n for n, k in deg.items() if k == 1 and any(not w["tags"].get("service") for w in ways.values() if n in (w["nodes"][0], w["nodes"][-1]))]
ends_ = sorted(ends_, key=lambda n: -math.hypot(*P[n]))[:10]     # äussere Enden
def shortest(A, B):
    dist = {A: 0}; prev = {}; pq = [(0, A)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == B: break
        if d > dist[u]: continue
        for v, L in G[u]:
            if d + L < dist.get(v, 1e18):
                dist[v] = d + L; prev[v] = u; heapq.heappush(pq, (d + L, v))
    if B not in prev: return None
    p = [B]
    while p[-1] != A: p.append(prev[p[-1]])
    return p[::-1]
plat_pts = np.array([xy(g) for e in PLAT for g in e["geometry"]]).reshape(-1, 2)
# Perronlänge entlang der Achse: Achse soll den Perrons folgen
def plat_score(pts):
    if not len(plat_pts): return 0
    from scipy.spatial import cKDTree
    d_, _ = cKDTree(pts).query(plat_pts)
    return int((d_ < 30).sum())
# REGELN 1.27 (27.12.2026, Busswil: die einspurige 415 geht gerade weiter, die doppelspurige 260 im Bogen): läuft eine Linie auf beiden
# Seiten zweigleisig weiter, ist sie die Achse und nicht die eingleisige, die im Bahnhof beginnt
_ENDREF = {n: next((w["tags"].get("ref") for w in ways.values() if n in (w["nodes"][0], w["nodes"][-1]) and not w["tags"].get("service")), None) for n in ends_}
_ZWEIGL = {n for n in ends_ if _ENDREF[n] and any(m != n and _ENDREF[m] == _ENDREF[n] and math.dist(P[m], P[n]) < 15 for m in ends_)}
best = best_z = None
# Achswahl: Endpaar, dessen Weg nahe am Bahnhof vorbeiführt; findet sich keines < 150 m, Grenze lockern (Bern/Basel)
for _lim in (150, 450, 1350):
  if best is not None: break
  for i, A in enumerate(ends_):
    for B in ends_[i + 1:]:
        p = shortest(A, B)
        if not p: continue
        pts = np.array([P[n] for n in p])
        near_st = np.min(np.hypot(pts[:, 0], pts[:, 1]))
        if near_st > _lim: continue
        pset = set(p)
        dense = np.vstack([np.linspace(pts[i], pts[i + 1], 6) for i in range(len(pts) - 1)])
        score = plat_score(dense)
        length = math.dist(P[A], P[B])
        refshare = 0
        axis_refs = ([ARGS.axis_ref] if ARGS.axis_ref else []) + list(CFG.get("axis_refs", []))
        if axis_refs:
            refs_ = [w["tags"].get("ref") for w in ways.values() if w["nodes"][0] in p or w["nodes"][-1] in p]
            refshare = sum(r in axis_refs for r in refs_) / max(len(refs_), 1)
            ends_refs = {w["tags"].get("ref") for w in ways.values() for e_ in (A, B) if e_ in (w["nodes"][0], w["nodes"][-1])}
            refshare += len(ends_refs & set(axis_refs))          # beide Enden auf den gewünschten Strecken
        mainlen = sum(math.dist(P[a_], P[b_]) for w in ways.values() if w["tags"].get("usage") == "main"
                      for a_, b_ in zip(w["nodes"], w["nodes"][1:]) if a_ in pset and b_ in pset)
        totlen = sum(math.dist(P[a_], P[b_]) for a_, b_ in zip(p, p[1:]))
        key_ = (round(refshare, 1), round(mainlen / max(totlen, 1), 1), score, length)
        if best is None or key_ > best[0]: best = (key_, A, B, p)
        if A in _ZWEIGL and B in _ZWEIGL and _ENDREF[A] == _ENDREF[B] and (best_z is None or key_ > best_z[0]): best_z = (key_, A, B, p)
if best and best_z and len(plat_pts) and _ENDREF[best[1]] != _ENDREF[best[2]] and best_z[0][:2] == best[0][:2] \
        and any(not any(m != n and math.dist(P[m], P[n]) < 15 for m in ends_) for n in best[1:3]): best = best_z       # nur wo die Achse sonst auf eine eingleisige Linie wechselt (Rupperswil: 640/641 bilden zusammen eine Doppelspur)
if best is None:      # Kopfbahnhof mit nur einem Streckenende (Lenk 21.10.): vom Gleisknoten am Bahnhof zum fernsten erreichbaren Knoten
    _n0 = min(P, key=lambda n: math.hypot(*P[n]))
    _far = sorted(ends_ or list(P), key=lambda n: -math.dist(P[n], P[_n0]))
    _p = next((p for p in (shortest(_n0, f) for f in _far) if p), [_n0, _far[0]])
    best = (None, _p[0], _p[-1], _p)
_, A, B, path = best
if CFG.get("axis_mode") == "main_extremes":
    # Achse zwischen den äussersten Knoten der Stammlinie (usage=main), quer zur Hauptrichtung
    mainn = [n for w in ways.values() if w["tags"].get("usage") == "main" for n in w["nodes"]]
    pts_ = np.array([P[n] for n in mainn]); c_ = pts_.mean(0)
    u_, sv_, vt_ = np.linalg.svd(pts_ - c_); dirv = vt_[0]
    proj_ = (pts_ - c_) @ dirv
    A, B = mainn[int(proj_.argmin())], mainn[int(proj_.argmax())]
    path = shortest(A, B)
if P[A][0] > P[B][0]: A, B, path = B, A, path[::-1]        # Achse von West nach Ost
path = path[::-1]
R = np.array([P[n] for n in path[::-1]])
# Regel 25: Achse aus der Netz-Topologie (Streckenachse durch den Bahnhof), falls vorhanden
if os.path.exists(f"{key}_axis.json") and not CFG.get("axis_auto"):
    _axj = json.load(open(f"{key}_axis.json")); _ax = _axj["coords"]
    R = np.array([xy({"lat": la, "lon": lo}) for la, lo in _ax])
    if R[0, 0] > R[-1, 0]: R = R[::-1]
    for _ in range(2):                                   # Enden um 1.5 km verlängern (Projektion ausserhalb)
        v0 = R[0] - R[min(5, len(R) - 1)]; v0 = v0 / (np.linalg.norm(v0) or 1)
        v1 = R[-1] - R[max(-6, -len(R))]; v1 = v1 / (np.linalg.norm(v1) or 1)
        R = np.vstack([R[0] + v0 * 1500, R, R[-1] + v1 * 1500])
        break
cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]
SS = np.arange(0, cum[-1], 5.0)
Rx = np.interp(SS, cum, R[:, 0]); Ry = np.interp(SS, cum, R[:, 1])
k = np.ones(9) / 9
R = np.c_[np.convolve(np.pad(Rx, 4, "edge"), k, "valid"), np.convolve(np.pad(Ry, 4, "edge"), k, "valid")]
A0, AB = R[:-1], R[1:] - R[:-1]; AB2 = (AB ** 2).sum(1)

def _proj_all(Q):
    """(s, d) für viele Punkte gegen die aktuelle Achse R."""
    out = []
    for p in Q:
        t = np.clip(((p - A0) * AB).sum(1) / AB2, 0, 1); QQ = A0 + t[:, None] * AB
        dd = np.linalg.norm(p - QQ, axis=1); i = dd.argmin()
        cr = AB[i, 0] * (p - A0[i])[1] - AB[i, 1] * (p - A0[i])[0]
        out.append((SS[i] + t[i] * 5.0, math.copysign(dd[i], cr)))
    return np.array(out)
# Regel 26: Topologie-Achse an das Gleisbündel anschmiegen (grobe Achse lag in Kurven bis 50 m daneben)
if os.path.exists(f"{key}_axis.json") and not CFG.get("axis_auto") and CFG.get("axis_snap", True):
    _mn = list({n for w in ways.values() if not w["tags"].get("service") and (not CFG.get("snap_main_only") or w["tags"].get("usage") == "main")
                and (not _axj.get("nur_linie") or w["tags"].get("ref") == _axj["ref"])      # RG2 Wettingen: 703 zweigt ab, die Achse bleibt auf der 710
                for n in w["nodes"] if n in P})
    _Q = np.array([P[n] for n in _mn])
    if _axj.get("nur_linie"):         # wenige Gleise: alle 10 m ein Punkt statt nur OSM-Knoten (lange Gerade ohne Knoten, Killwangen Perrons)
        _Q = np.array([np.array(P[a_]) + (np.array(P[b_]) - np.array(P[a_])) * t_ for w in ways.values()
                       if not w["tags"].get("service") and w["tags"].get("ref") == _axj["ref"]
                       for a_, b_ in zip(w["nodes"], w["nodes"][1:]) if a_ in P and b_ in P
                       for t_ in np.arange(0, 1, 10 / max(10, math.dist(P[a_], P[b_])))])
    for _it in range(3):
        _sd = _proj_all(_Q); lim = (90, 60, 40)[_it]
        _sd = _sd[np.abs(_sd[:, 1]) < lim]
        if len(_sd) < 10: break
        shift = np.zeros(len(SS)); have = np.zeros(len(SS), bool)
        for j, s_ in enumerate(SS):
            m = np.abs(_sd[:, 0] - s_) < CFG.get("snap_win_m", 80)
            if m.sum() >= 3: shift[j] = np.median(_sd[m, 1]); have[j] = True
        if not have.any(): break
        idx = np.arange(len(SS)); shift = np.interp(idx, idx[have], shift[have])   # ausserhalb: konstant fortsetzen
        _kw = int(CFG.get("snap_smooth_m", 155) / 5) // 2 * 2 + 1
        kk = np.ones(_kw) / _kw; shift = np.convolve(np.pad(shift, _kw // 2, "edge"), kk, "valid")
        T_ = np.gradient(R, axis=0); T_ = T_ / np.linalg.norm(T_, axis=1)[:, None]; Nl = np.c_[-T_[:, 1], T_[:, 0]]
        R = R + Nl * shift[:, None]
        cum = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]
        SS = np.arange(0, cum[-1], 5.0)
        R = np.c_[np.interp(SS, cum, R[:, 0]), np.interp(SS, cum, R[:, 1])]
        A0, AB = R[:-1], R[1:] - R[:-1]; AB2 = (AB ** 2).sum(1)

def _project_auf(p, A0_, AB_, AB2_, SS_):
    p = np.asarray(p)
    t = np.clip(((p - A0_) * AB_).sum(1) / AB2_, 0, 1)
    Q = A0_ + t[:, None] * AB_
    dd = np.linalg.norm(p - Q, axis=1); i = dd.argmin()
    cr = AB_[i, 0] * (p - A0_[i])[1] - AB_[i, 1] * (p - A0_[i])[0]
    return SS_[i] + t[i] * 5.0, math.copysign(dd[i], cr)

# REGELN 2.15: die Achse bleibt die Strecke (Fixpunkt); cfg «achse_knick» gestrichen 24.11.2026 abends (Daniel).
def project(p):
    return _project_auf(p, A0, AB, AB2, SS)

SD = {n: project(p) for n, p in P.items()}
# REGELN 3.6 (Depot Montreux, Pin m8gc, 25.12.2026): dreht die Achse neben einem Gleisfächer um mehr als 45° weg (die MOB läuft im
# Bogen, das Depot geradeaus), stimmt die Reihenfolge seiner Gleise quer zur Achse nicht mehr. Ein Fächer aus Nebengleisen, der nur an
# einem Knoten am Netz hängt, bekommt seine Lage deshalb aus der Richtung der Achse an diesem Knoten.
FAECHER_KN = set()
def _faecher_lage():
    nb, fahr = collections.defaultdict(set), set()
    for w in ways.values():
        for a_, b_ in zip(w["nodes"], w["nodes"][1:]):
            if a_ in SD and b_ in SD: nb[a_].add(b_); nb[b_].add(a_)
        if not w["tags"].get("service"): fahr |= set(w["nodes"])
    grad = {n_: len(v_) for n_, v_ in nb.items()}; weg, st_ = set(), [n_ for n_ in nb if len(nb[n_]) == 1 and n_ not in fahr]
    while st_:                                  # Enden abbauen: was übrig bleibt, hat mehr als einen Weg ins Netz
        q = st_.pop(); weg.add(q)
        for r_ in nb[q] - weg:
            grad[r_] -= 1
            if grad[r_] == 1 and r_ not in fahr: st_.append(r_)
    gesehen = set()
    for n0 in sorted(weg):
        if n0 in gesehen: continue
        komp, st_ = set(), [n0]
        while st_:
            q = st_.pop()
            if q in komp: continue
            komp.add(q); st_ += [r_ for r_ in nb[q] if r_ in weg and r_ not in komp]
        gesehen |= komp
        an = [(q, r_) for q in komp for r_ in nb[q] if r_ not in weg]
        if len(an) != 1 or sum(len(nb[q]) == 1 for q in komp) < 4: continue
        if max(abs(SD[q][1]) for q in komp) > CFG["d_lim"] * 1.5: continue                     # reicht seitlich aus dem Plan
        # nur eine Anlage, die ganz gezeichnet wird: kein weggelassenes Gleis und kein Datenrand
        if any(set(e["nodes"]) & komp for i_, e in _NORM.items() if i_ not in ways): continue
        if any(ntag.get(q, {}).get("railway") != "buffer_stop" and _daten_rand(q) for q in komp if len(nb[q]) == 1): continue
        if not any(set(ways[i_]["nodes"]) & komp for i_ in AUSGEZEICHNET if i_ in ways): continue
        r_ = an[0][1]; s0, d0 = SD[r_]
        T_ = lambda s_: (lambda i_: AB[i_] / np.linalg.norm(AB[i_]))(int(np.clip(np.searchsorted(SS, s_) - 1, 0, len(AB) - 1)))
        t0 = T_(s0)
        if min(float(t0 @ T_(SD[q][0])) for q in komp) > math.cos(math.radians(45)): continue
        neu = {q: np.subtract(P[q], P[r_]) for q in komp}
        neu = {q: (float(t0 @ v_), float(t0[0] * v_[1] - t0[1] * v_[0])) for q, v_ in neu.items()}
        # Abstand von der Achse, die wegdreht: quer zur Richtung am Anschluss gemessen, auf die Breite der echten Anlage gestaucht
        ri_ = 1 if sum(v_[0] for v_ in neu.values()) > 0 else -1
        ax_ = [np.subtract(q_, P[r_]) for s_, q_ in zip(SS, A0) if (s_ - s0) * ri_ >= 0][::ri_]
        ax_ = [(float(t0 @ q_) * ri_, float(t0[0] * q_[1] - t0[1] * q_[0])) for q_ in ax_]
        ende = next((k for k in range(1, len(ax_)) if ax_[k][0] <= ax_[k - 1][0]), len(ax_)); ax_ = [(0.0, 0.0)] + ax_[:ende]
        neu = {q: (u_, v_ + math.copysign(min(30.0, 1.0 * abs(u_)), sum(w_[1] for w_ in neu.values())) - float(np.interp(u_ * ri_, [a_[0] for a_ in ax_], [a_[1] for a_ in ax_]))) for q, (u_, v_) in neu.items()}
        k_ = min(1.0, max(abs(SD[q][1] - d0) for q in komp) / max(1e-6, max(abs(v_[1]) for v_ in neu.values())))
        for q, (u_, v_) in neu.items(): SD[q] = (s0 + u_, d0 + v_ * k_)
        FAECHER_KN.update(komp)
        print("REGELN 3.6 Gleisfächer neben dem Bogen, Lage aus der Richtung am Anschluss:", r_, len(komp), "Knoten, Faktor", round(k_, 2))
_faecher_lage()
if os.environ.get("SPUR_SD"): json.dump({str(n): [SD[n][0], SD[n][1], LL[n][0], LL[n][1]] for n in SD if n in LL}, open(os.environ["SPUR_SD"], "w"))
sw_s = [SD[n][0] for n, t in ntag.items() if t.get("railway") == "switch" and n in SD
        and math.hypot(*P[n]) < CFG["sw_search_m"] and abs(SD[n][1]) < CFG["d_lim"]]
# Verzweigungen ohne Weichen-Tag (30.10.2026, Autoverlad Sagliains: zwei Ladegleise laufen in einem Knoten ohne
# railway=switch zusammen und fielen aus dem Fenster): jeder Knoten, an dem drei Gleisstücke zusammenkommen, zählt mit.
# cfg «fenster_verzweigungen»: false = nur getaggte Weichen.
if CFG.get("fenster_verzweigungen", True):
    _dg3 = collections.Counter(n for w in ways.values() for a_, b_ in zip(w["nodes"], w["nodes"][1:]) for n in (a_, b_))
    sw_s += [SD[n][0] for n, k in _dg3.items() if k >= 3 and n in SD and ntag.get(n, {}).get("railway") != "switch"
             and math.hypot(*P[n]) < CFG["sw_search_m"] and abs(SD[n][1]) < CFG["d_lim"]]
# Streckenende ohne Weiche (5.11.2026, Lenk: Linie 321 geht ohne Weiche in ein Abstellgleis über; das Fenster begann an
# diesem Übergang, der Abgang war das Abstellgleis ohne Liniennummer): Knoten, an dem ein Streckengleis endet und nur ein
# Nebengleis weiterläuft, zählt fürs Fenster (mit s_pad liegt ein Stück Strecke im Plan). cfg «fenster_streckenende».
if CFG.get("fenster_streckenende", False):
    _end_m = collections.defaultdict(list)
    for w in ways.values():
        if w["tags"].get("railway") not in ("rail", "narrow_gauge") and not w["tags"].get("spur"): continue
        for n_ in (w["nodes"][0], w["nodes"][-1]): _end_m[n_].append(bool(w["tags"].get("service") or w["tags"].get("_service")))   # _service: Hauptgleis aus Funktion
    sw_s += [SD[n][0] for n, v in _end_m.items() if n in SD and sorted(v) == [False, True] and ntag.get(n, {}).get("railway") != "switch"
             and math.hypot(*P[n]) < CFG["sw_search_m"] and abs(SD[n][1]) < CFG["d_lim"]]
pl_s = [project(xy(g))[0] for e in PLAT for g in e["geometry"] if math.hypot(*xy(g)) < CFG["sw_search_m"]]
_s_st = project((0.0, 0.0))[0]                      # Bahnhofsknoten liegt im Ursprung
CFG["s_min"] = max(min(sw_s + pl_s + [_s_st - CFG["min_half_window_m"]]) - CFG["s_pad"], SS[0] + 1)
CFG["s_max"] = min(max(sw_s + pl_s + [_s_st + CFG["min_half_window_m"]]) + CFG["s_pad"], SS[-1] - 1)
# Nebengleis, das über den Fensterrand hinausläuft und weiter draussen ins Streckengleis mündet (25.12.2026, Reste RG1, Biel Gl. 698/697:
# stand als Pfeil, die Weiche nach Mett fehlte): das Fenster reicht bis zu dieser Weiche, dazu die Spurwechsel, die dort beginnen
# (REGELN 3.2). Höchstens «fenster_nebengleis_m» weiter, sonst bleibt es beim Pfeil. cfg «fenster_nebengleis».
if CFG.get("fenster_nebengleis", True):
    _gl = {k_: w for k_, w in ways.items() if w["tags"].get("railway") in ("rail", "narrow_gauge") and len(w["nodes"]) > 1}
    _hk = {n for w in _gl.values() if not w["tags"].get("service") and w["tags"].get("usage") in ("main", "branch") for n in w["nodes"]}
    _nk = collections.defaultdict(list)
    for k_, w in _gl.items():
        if w["tags"].get("service"):
            for n in w["nodes"]: _nk[n].append(k_)
    _im = lambda n: n in SD and CFG["s_min"] <= SD[n][0] <= CFG["s_max"] and abs(SD[n][1]) < CFG["d_lim"]
    _ziel = []
    for k_, w in _gl.items():
        if w["tags"].get("service") != "siding" or len({_im(n) for n in w["nodes"]}) < 2: continue       # kreuzt den Fensterrand
        n = next(e_ for e_ in (w["nodes"][0], w["nodes"][-1]) if not _im(e_)) if not (_im(w["nodes"][0]) and _im(w["nodes"][-1])) else None
        k0 = k_
        while n is not None and n not in _hk:
            nx_ = [q for q in _nk[n] if q != k0]
            if len(nx_) != 1 or _gl[nx_[0]]["tags"].get("service") != "siding" or n not in (_gl[nx_[0]]["nodes"][0], _gl[nx_[0]]["nodes"][-1]): n = None; break
            k0 = nx_[0]; n = _gl[k0]["nodes"][-1] if _gl[k0]["nodes"][0] == n else _gl[k0]["nodes"][0]
        if n is not None and n in SD and abs(SD[n][1]) < CFG["d_lim"]: _ziel.append(SD[n][0])
    _max = CFG.get("fenster_nebengleis_m", 1000)
    _neu = [CFG["s_min"], CFG["s_max"]]
    for s_ in _ziel:
        if CFG["s_max"] < s_ < CFG["s_max"] + _max: _neu[1] = max(_neu[1], min(s_ + CFG["s_pad"], SS[-1] - 1))
        elif CFG["s_min"] - _max < s_ < CFG["s_min"]: _neu[0] = min(_neu[0], max(s_ - CFG["s_pad"], SS[0] + 1))
    # nur, wo am alten Rand eine einzige Linie hinausläuft; in einem Vorfeld mit mehreren Linien bleibt der Rand (Bern, 220 und 250: die 220
    # stünde sonst zweimal am Rand)
    def _linien(s_):
        return {w["tags"]["ref"] for w in _gl.values() if not w["tags"].get("service") and w["tags"].get("ref")
                for a_, b_ in zip(w["nodes"], w["nodes"][1:]) if a_ in SD and b_ in SD and (SD[a_][0] - s_) * (SD[b_][0] - s_) <= 0
                and min(abs(SD[a_][1]), abs(SD[b_][1])) < CFG["d_lim"]}
    for k_, e_ in enumerate(("s_min", "s_max")):
        if len(_linien(CFG[e_])) > 1: _neu[k_] = CFG[e_]
    if _neu != [CFG["s_min"], CFG["s_max"]]:
        for w in _gl.values():          # Spurwechsel am neuen Rand ganz zeigen
            if w["tags"].get("service") != "crossover": continue
            v_ = [SD[n][0] for n in (w["nodes"][0], w["nodes"][-1]) if n in SD and abs(SD[n][1]) < CFG["d_lim"]]
            if len(v_) == 2 and CFG["s_max"] < min(v_) < _neu[1] < max(v_) + 25: _neu[1] = min(max(v_) + 25, SS[-1] - 1)
            if len(v_) == 2 and CFG["s_min"] > max(v_) > _neu[0] > min(v_) - 25: _neu[0] = max(min(v_) - 25, SS[0] + 1)
        print(f"REGELN 3.2: Planfenster bis zur Mündung des Nebengleises ({CFG['s_min']:.0f}…{CFG['s_max']:.0f} -> {_neu[0]:.0f}…{_neu[1]:.0f})")
        CFG["s_min"], CFG["s_max"] = _neu
# Gabel zweier Doppelspuren (REGELN 3.2, RG4 27.12.2026, Othmarsingen 650/647): laufen hinter dem Bahnhof zwei Linien auseinander und hat die
# wegführende noch Spurwechsel zwischen ihren eigenen Gleisen, endet das Fenster vor dem ersten davon. Beide Doppelspuren verlassen den Plan
# parallel, die Spurwechsel stehen auf der freien Strecke. Vorher lief das eine Gleis schräg über das andere, das zweite endete im Leeren.
def _gabel():
    hl = [w for w in ways.values() if w["tags"].get("ref") and not w["tags"].get("service") and w["tags"].get("usage") in ("main", "branch")]
    ref_ = collections.defaultdict(set)
    for w in hl:
        for n in w["nodes"]: ref_[n].add(w["tags"]["ref"])
    for sg_, k_ in ((1, "s_max"), (-1, "s_min")):
        ax_ = {w["tags"]["ref"] for w in hl for n in w["nodes"] if n in SD and abs(SD[n][1]) < 8 and abs(SD[n][0] - CFG[k_]) < 60}
        ab_ = []
        for w in ways.values():
            e_ = [n for n in (w["nodes"][0], w["nodes"][-1]) if n in SD]
            if w["tags"].get("service") != "crossover" or len(e_) < 2: continue
            r_ = ref_[e_[0]] | ref_[e_[1]]; s_ = min((SD[n][0] for n in e_), key=lambda v_: v_ * sg_)
            if not (ref_[e_[0]] and ref_[e_[1]]) or r_ & ax_ or max(abs(SD[n][1]) for n in e_) < 12 or (s_ - _s_st) * sg_ < CFG["min_half_window_m"] or (CFG[k_] - s_) * sg_ < 0: continue
            if min(abs(SD[n][1]) for n in e_) > CFG["d_lim"]: continue
            # der Ast ist dort zweigleisig und führt weiter weg
            q_ = [SD[n][1] for w2 in hl if w2["tags"]["ref"] in r_ for n in w2["nodes"] if n in SD and 40 < (SD[n][0] - s_) * sg_ < 250]
            if q_ and min(abs(v_) for v_ in q_) > 6 and max(abs(v_) for v_ in q_) > CFG["d_lim"] / 2: ab_.append(s_)
        # verzweigen sich dahinter noch Streckengleise (Brugg 700/648), bleibt das Fenster
        s0_ = min(ab_, key=lambda v_: v_ * sg_) if ab_ else 0
        if ab_ and any(sum(1 if n in (w["nodes"][0], w["nodes"][-1]) else 2 for w in hl if n in w["nodes"] and w["tags"].get("service") != "crossover") > 2
                       for n in ref_ if n in SD and (SD[n][0] - s0_) * sg_ > 1 and (CFG[k_] - SD[n][0]) * sg_ > 0): continue
        if ab_:
            s1_ = min(ab_, key=lambda v_: v_ * sg_)
            vor_ = max([v_ * sg_ for v_ in sw_s if v_ * sg_ < s1_ * sg_ - 1] or [-1e9])      # die letzte Weiche davor bleibt im Plan
            s_ = max(s1_ * sg_ - 30, (vor_ + s1_ * sg_) / 2) * sg_
            print(f"REGELN 3.2: Planfenster endet vor der Gabel ({k_} {CFG[k_]:.0f} -> {s_:.0f})"); CFG[k_] = s_
            _gabel_anschluss(s_, sg_)
def _gabel_anschluss(rand, sg, max_m=150):
    """REGELN 3.2 (RG4 27.12.2026, Othmarsingen Nord, Brugg West): ein Nebengleis, das im Plan beginnt und bis max_m hinter dem gekürzten Rand
    in ein Streckengleis mündet, mündet noch im Plan: seine Weiche rückt an den Planrand. Sonst fehlte sie,
    weder der Bahnhof noch die freie Strecke zeichnete sie."""
    aus = lambda n: n in SD and (SD[n][0] - rand) * sg > 0
    hk = {}                                       # Knoten -> Streckengleise
    nb = collections.defaultdict(list)            # Knoten -> Nebengleise
    for w in ways.values():
        if w["tags"].get("service") == "crossover": continue
        for n in w["nodes"]:
            (nb[n] if w["tags"].get("service") else hk.setdefault(n, [])).append(w)
    for n0 in [n for n in hk if aus(n) and (SD[n][0] - rand) * sg < max_m and len(nb.get(n, ())) == 1]:
        # kürzester Weg über Nebengleise zurück in den Plan
        offen, weg, fertig = [(0.0, [n0])], None, set()
        while offen:
            offen.sort(key=lambda t_: t_[0]); l_, z_ = offen.pop(0); n = z_[-1]
            if n in fertig: continue
            fertig.add(n)
            if n in SD and not aus(n): weg = z_[:-1]; break
            if l_ > max_m + 50 or n not in P or n != n0 and n in hk: continue
            for w in nb[n]:
                for x, y in zip(w["nodes"], w["nodes"][1:]):
                    if n in (x, y) and (m_ := y if x == n else x) in P: offen.append((l_ + math.dist(P[n], P[m_]), z_ + [m_]))
        if not weg: continue
        # Knoten des Streckengleises zwischen Rand und Weiche rücken mit, sonst liefe es aus dem Plan und wieder hinein
        zug, n, vor = [], n0, None
        while True:
            nx_ = [m_ for w in hk[n] for x, y in zip(w["nodes"], w["nodes"][1:]) if n in (x, y)
                   and (m_ := y if x == n else x) in SD and m_ != vor and (SD[m_][0] - SD[n][0]) * sg < 0]
            if not nx_ or not aus(nx_[0]): break
            vor, n = n, nx_[0]; zug.append(n)
        for l_ in (weg, [n0] + zug):
            for k_, x in enumerate(l_):
                SD[x] = type(SD[x])((rand - sg * (4 + 8 * k_ / max(len(l_), 1)), *SD[x][1:]))
        print(f"REGELN 3.2: Nebengleis {nb[n0][0]['id']} mündet am Planrand (Weiche {n0})")
_gabel()
# Regel T13 (27.10.2026, Vauseyon/Serrières, Hinweis 1zg2): das Planfenster endet, wo das Planfenster eines
# Nachbarbahnhofs beginnt (keine Gleise des Nachbarn doppelt). SPUR_NACHBARN = JSON-Datei {Name: [[lat, lon], …]}
# (Achsen der Nachbarfenster); nur Achspunkte nahe der eigenen Achse (< 60 m) zählen.
if os.environ.get("SPUR_NACHBARN") and os.path.exists(os.environ["SPUR_NACHBARN"]):
    for _nm, _ax in json.load(open(os.environ["SPUR_NACHBARN"])).items():
        _sd = [project(xy(dict(lat=a_, lon=o_))) for a_, o_ in _ax]
        _sd = [s_ for s_, d_ in _sd if abs(d_) < 60 and SS[0] + 5 < s_ < SS[-1] - 5]
        if len(_sd) < 3: continue
        _lo, _hi = min(_sd), max(_sd)
        if _hi < _s_st - 100 and _hi > CFG["s_min"]:
            print(f"T13: Planfenster links bis {_nm} gekürzt ({CFG['s_min']:.0f} -> {_hi:.0f})"); CFG["s_min"] = _hi
        elif _lo > _s_st + 100 and _lo < CFG["s_max"]:
            print(f"T13: Planfenster rechts bis {_nm} gekürzt ({CFG['s_max']:.0f} -> {_lo:.0f})"); CFG["s_max"] = _lo
# HT8 «eine Weiche, ein Ort» (T0b, 30.11.2026, REGELN 3.2): Weichen, die ein Nachbarplan zeichnet (SPUR_FREMDE_WEICHEN =
# JSON-Datei [[lat, lon], …], von region_olten_lauf.py für den Nicht-Besitzer gesetzt), liegen nicht in diesem Fenster:
# das Fenster endet vor der ersten fremden Weiche. <key>_fremd.json nennt die gekürzten Enden (vorlage.py lässt dort
# Spurwechsel-Zusätze weg).
_fremd_enden = set()
if os.environ.get("SPUR_FREMDE_WEICHEN") and os.path.exists(os.environ["SPUR_FREMDE_WEICHEN"]):
    for _la, _lo in json.load(open(os.environ["SPUR_FREMDE_WEICHEN"])):
        _s, _d = project(xy(dict(lat=_la, lon=_lo)))
        if abs(_d) > 60 or not (CFG["s_min"] < _s < CFG["s_max"]): continue
        if _s > _s_st + 50:
            CFG["s_max"] = min(CFG["s_max"], _s - 30); _fremd_enden.add("rechts")
        elif _s < _s_st - 50:
            CFG["s_min"] = max(CFG["s_min"], _s + 30); _fremd_enden.add("links")
    if _fremd_enden: print(f"HT8: Planfenster vor fremden Weichen gekürzt ({', '.join(sorted(_fremd_enden))}) -> s={CFG['s_min']:.0f}…{CFG['s_max']:.0f}")
if not os.environ.get("SPUR_FENSTER"):
    if _fremd_enden: json.dump(dict(enden=sorted(_fremd_enden)), open(f"{key}_fremd.json", "w"))
    elif os.path.exists(f"{key}_fremd.json"): os.remove(f"{key}_fremd.json")
if CFG.get("s_min_fix") is not None: CFG["s_min"] = CFG["s_min_fix"]
if CFG.get("s_max_fix") is not None: CFG["s_max"] = CFG["s_max_fix"]
# REGELN 2.4 (RG4 27.12.2026, Brugg 640/Gl. 3): liegt eine automatisch erkannte DKW so nah am Planrand, dass ein Streckengleis gleich hinter
# ihr den Plan verlässt (≤ 60 m, dazwischen keine Weiche), hat es dort keinen Platz für eine eigene Ebene und verlöre seinen Abgang.
# Dann bleiben die vier Weichen einzeln stehen wie in OSM.
for X_ in list(DKW_AUTO):
    if X_ not in SD: continue
    for l_ in DKW_AUTO[X_]["linien"]:
        for w_ in (ways[i_] for i_ in l_ if i_ in ways):
            if not w_["tags"].get("ref") or w_["tags"].get("service") or X_ not in (w_["nodes"][0], w_["nodes"][-1]): continue
            o_ = w_["nodes"][-1 if w_["nodes"][0] == X_ else 0]
            if o_ not in SD or CFG["s_min"] <= SD[o_][0] <= CFG["s_max"] or not CFG["s_min"] < SD[X_][0] < CFG["s_max"] or min(SD[X_][0] - CFG["s_min"], CFG["s_max"] - SD[X_][0]) > 60: continue
            if X_ in DKW_AUTO:
                for b_ in DKW_ZURUECK[X_][0]: ways[b_["id"]] = b_
                ntag.update(DKW_ZURUECK[X_][1]); del DKW_AUTO[X_]; LINIEN_X.pop(X_, None)
                print(f"REGELN 2.4: DKW {X_} am Planrand als einzelne Weichen gezeichnet (Gleis {w_['id']})")
# REGELN 3.2 (RG4 27.12.2026, Hendschiken 647/654): laufen an einer Weiche am Planrand zwei Streckengleise auseinander und liegen ihre nächsten
# Knoten schon hinter dem Rand, fehlte eines im Plan und auf der freien Strecke der Anschluss. Beide werden am Fensterrand geschnitten und
# verlassen den Plan wie jedes andere Streckengleis.
RAND_GLEIS = {}
_aus_w = collections.Counter()                     # (Weiche, Seite) -> Streckengleise, die dort ohne weiteren Knoten aus dem Fenster laufen
for w in ways.values():
    if w["tags"].get("service") or w["tags"].get("usage") != "main" or not w["tags"].get("ref"): continue
    for n_, o_ in ((w["nodes"][0], w["nodes"][1]), (w["nodes"][-1], w["nodes"][-2])):
        if n_ in SD and o_ in SD and CFG["s_min"] < SD[n_][0] < CFG["s_max"] and not CFG["s_min"] <= SD[o_][0] <= CFG["s_max"]: _aus_w[(n_, SD[o_][0] > CFG["s_max"])] += 1
_rand_s = set()                                    # Planränder mit einem solchen Gleis: dort reichen alle Streckengleise bis zum Rand (gleiche Länge, eigene Ebenen)
for weiche_ in (True, False):
    for w in list(ways.values()):
        if w["tags"].get("service") or w["tags"].get("usage") != "main" or not (w["tags"].get("ref") or not weiche_): continue
        for e_ in (0, -1):
            for i_ in ((1, len(w["nodes"]) - 1)[e_],) if weiche_ else range(1, len(w["nodes"])):
                n_, o_ = w["nodes"][i_ - 1], w["nodes"][i_]
                if e_: n_, o_ = o_, n_
                if n_ not in SD or o_ not in SD or not CFG["s_min"] + (15 if weiche_ else 5) < SD[n_][0] < CFG["s_max"] - (15 if weiche_ else 5) or CFG["s_min"] <= SD[o_][0] <= CFG["s_max"]: continue
                r_ = CFG["s_max"] - 2 if SD[o_][0] > CFG["s_max"] else CFG["s_min"] + 2
                if (_aus_w[(n_, SD[o_][0] > CFG["s_max"])] < 2) if weiche_ else (r_ not in _rand_s or abs(SD[n_][1]) > 40): continue
                t_ = (r_ - SD[n_][0]) / (SD[o_][0] - SD[n_][0]); la_, lo_ = (LL[n_][k_] + t_ * (LL[o_][k_] - LL[n_][k_]) for k_ in (0, 1))
                neu_ = -int(f"3{w['id']}{1 if e_ else 0}"); P[neu_] = xy(dict(lat=la_, lon=lo_)); LL[neu_] = (la_, lo_); SD[neu_] = project(P[neu_])
                w = dict(w, nodes=w["nodes"][:i_] + [neu_] + w["nodes"][i_:], geometry=w["geometry"][:i_] + [dict(lat=la_, lon=lo_)] + w["geometry"][i_:])
                ways[w["id"]] = w; RAND_GLEIS[neu_] = n_; _rand_s.add(r_)
                print(f"REGELN 3.2: Streckengleis {w['id']} ab {n_} bis zum Planrand gezeichnet"); break
# Regel 20: Seitenausschnitt so breit, dass alle Personengleise (Override) im Bahnhof hineinpassen
_pd = [abs(SD[n][1]) for w in ways.values() if w["tags"].get("railway:track_ref") in OVR.get("pax", [])
       and w["tags"].get("service") not in ("yard",) for n in w["nodes"]
       if CFG["s_min"] <= SD[n][0] <= CFG["s_max"] and abs(SD[n][1]) < 250]
D_BASE = CFG["d_lim"]; PZ = None
# Ohne Angabe im Override aus OSM (27.12.2026, Chur Gl. 13, REGELN 1.30): Gleise mit Nummer an einem Perron (< 5 m), die knapp ausserhalb liegen
# (bis 100 m neben der Achse) und mit einem Ende im Bahnhof hängen. Sonst endet das Perrongleis am Rand und wird zum Abgang.
_pza = []
if not OVR.get("pax") and CFG.get("hauptgleis_funktion"):
    from shapely.geometry import LineString as _LSz
    _pfz = [_LSz([xy(g) for g in e["geometry"]]) for e in PLAT if len(e.get("geometry", [])) > 1]
    for w in ways.values():
        n_ = [n for n in w["nodes"] if n in SD and CFG["s_min"] <= SD[n][0] <= CFG["s_max"]]
        if not w["tags"].get("railway:track_ref") or len(n_) < 2 or not D_BASE - 25 < max(abs(SD[n][1]) for n in n_) < 100: continue
        l_ = _LSz([xy(g) for g in w["geometry"]])
        if any(l_.intersection(f_.buffer(5)).length > 30 for f_ in _pfz): _pza += [(SD[n][0], abs(SD[n][1])) for n in n_]
    if _pza: PZ = (min(s_ for s_, _ in _pza) - 20, max(s_ for s_, _ in _pza) + 20, max(D_BASE, max(d_ for _, d_ in _pza) + 25)); print(f"REGELN 1.30 Perrongleise knapp ausserhalb: s {PZ[0]:.0f}…{PZ[1]:.0f}, bis {PZ[2]:.0f} m")
if _pd and max(_pd) + 25 > D_BASE:
    _ps = [SD[n][0] for w in ways.values() if w["tags"].get("railway:track_ref") in OVR.get("pax", [])
           and w["tags"].get("service") not in ("yard",) for n in w["nodes"]
           if CFG["s_min"] <= SD[n][0] <= CFG["s_max"] and abs(SD[n][1]) < 250]
    PZ = (min(_ps) - 20, max(_ps) + 20, max(_pd) + 25)      # Perronzone: (s von, s bis, d_lim)
def d_lim_at(s_):
    if PZ and PZ[0] <= s_ <= PZ[1]: return PZ[2]
    return D_BASE
print(f"Bahnhof {CFG['title']}: Achse {SS[-1]:.0f} m, Ausschnitt s={CFG['s_min']:.0f}…{CFG['s_max']:.0f}, {len(sw_s)} Weichen, {len(PLAT)} Perrons")
if os.environ.get("SPUR_FENSTER"):          # nur Planfenster ausgeben (Prüfung 4 im Regionalplan, 17.10.)
    _k = (SS >= CFG["s_min"]) & (SS <= CFG["s_max"])
    json.dump(dict(achse=[[lat0 + float(y_) / ky, lon0 + float(x_) / kx] for x_, y_ in R[:len(SS)][_k][::4]], d_lim=float(D_BASE),
                   s=[float(v) for v in SS[_k][::4]], s_min=float(CFG["s_min"]), s_max=float(CFG["s_max"])), open(f"{key}_fenster.json", "w"))
    sys.exit(0)

# ------------------------------------------------------ 2. Segmente
use = collections.Counter(n for w in ways.values() for n in w["nodes"])
ends = collections.Counter()
for w in ways.values():
    ends[w["nodes"][0]] += 1; ends[w["nodes"][-1]] += 1
def is_break(n):
    return use[n] > 1 or ntag.get(n, {}).get("railway") == "switch"

def _seg_dist(q, pts):
    """Abstand Punkt q zur Polylinie pts (n×2)."""
    best = 1e9
    for a, b in zip(pts[:-1], pts[1:]):
        ab = b - a; L2 = float(ab @ ab)
        t_ = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, float((q - a) @ ab) / L2))
        best = min(best, float(np.hypot(*(a + t_ * ab - q))))
    return best

def passenger(t):
    r = t.get("railway:track_ref")
    if t.get("service"): return False
    return True

# OSM-Haltepunkte (railway=stop) mit Gleisnummer: {Nummer: Ways}. REGELN 1.21 (1.1.2027, Pins n4s1, akpj): sie sagen, an welchem Gleis der Zug hält
_HALT_NR = collections.defaultdict(set)
for w in ways.values():
    for n in w["nodes"]:
        _t = ntag.get(n, {})
        if _t.get("railway") == "stop" and (_t.get("local_ref") or _t.get("ref")): _HALT_NR[_t.get("local_ref") or _t["ref"]].add(w["id"])
def _nur_stumpen(r_):           # alle Nebengleis-Ways mit dieser Nummer bilden ein Stumpengleis: ein Ende frei, nur ein Anschluss
    ws_ = [w for w in ways.values() if w["tags"].get("railway:track_ref") == r_ and w["tags"].get("service") == "siding"]
    kn_ = collections.Counter(n for w in ws_ for n in w["nodes"])
    return any(use[n] == 1 for n in kn_) and sum(use[n] > c_ for n, c_ in kn_.items()) == 1
def _halt_anderswo(sg):
    """Stumpengleis mit Gleisnummer, der Haltepunkt dieser Nummer liegt aber auf dem Streckengleis daneben (Cinuos-chel-Brail Gl. 1)"""
    r_ = sg["tags"].get("railway:track_ref"); h_ = _HALT_NR.get(r_, ())
    return (sg["tags"].get("service") == "siding" and bool(h_) and _nur_stumpen(r_)
            and all(not ways[w_]["tags"].get("service") and ways[w_]["tags"].get("railway:track_ref") != r_ for w_ in h_))
def _stumpen_am_gleis(sg):
    """Stumpen, der an einer Weiche vom Gleis derselben Nummer abzweigt (Reichenau-Tamins Gl. 4, 27 m, Pin yvjc): Nebengleis, dünn"""
    for e_ in (0, -1):
        n_ = sg["nodes"][e_]
        if use[sg["nodes"][-1 - e_]] == 1 and any(w["id"] != sg["way"] and w["tags"].get("railway:track_ref") == sg["tags"]["railway:track_ref"]
                                                  and n_ in w["nodes"][1:-1] for w in ways.values()): return True
    return False

segs = []
for w in ways.values():
    ns = w["nodes"]; cur = [ns[0]]
    for n in ns[1:]:
        cur.append(n)
        if is_break(n) or n == ns[-1]:
            if len(cur) > 1: segs.append(dict(nodes=cur, way=w["id"], tags=w["tags"]))
            cur = [n]

if ARGS.dbg:
    for _w in (195100338, 195100333, 43482320):
        if _w in ways: print("WAY", _w, [(n, [round(v) for v in SD[n]] if n in SD else None) for n in ways[_w]["nodes"]])
# REGELN 2.15 (Neufassung 24.11.2026 abends, Entscheid Daniel «Strecke ist Fixpunkt», Testfall Giesshübel 717): eine
# Linie (Streckengleis ohne service), die im Planfenster um mehr als 30° von der Achse weggeht, wird an ihrer Weiche zum
# seitlichen Abgang (2.6): sie bekommt keine Ebene nach ihrem seitlichen Abstand, und was hinter ihr liegt (Gleise, die nur
# über sie erreichbar sind), wird nicht gezeichnet – nichts hinter dem Pfeil. Kurs je Ast über 150 m ab der Weiche, Achse
# = Tangente der Achse an der Weiche; an der Weiche läuft ein anderes Streckengleis ±15° zur Achse weiter.
# cfg «linie_abgang» (Standard an), «linie_abgang_grad» (30), «linie_abgang_m» (150).
_LINIE_AB = {}             # künstlicher Stummelknoten -> dy (Seite im SVG)
_LINIE_WEG = set()         # Knoten hinter dem Abgang (nicht zeichnen)
_LINIE_AB_REF = {}         # Stummelknoten -> Liniennummer des Asts
_LINIE_AB_DX = {}          # Stummelknoten -> Richtung längs der Achse (+1 = steigendes s)
_LINIE_AB_W = {}           # Stummelknoten -> Weiche
def _linie_abgang():
    if not CFG.get("linie_abgang", True): return
    grad = CFG.get("linie_abgang_grad", 30.0); Lm = CFG.get("linie_abgang_m", 150.0)
    nb = collections.defaultdict(set)                         # Nachbarn über alle Ways
    pxn = collections.defaultdict(set)                        # Nachbarn über Streckengleise
    for w in ways.values():
        ns_ = w["nodes"]; px_ = passenger(w["tags"])
        for a_, b_ in zip(ns_, ns_[1:]):
            nb[a_].add(b_); nb[b_].add(a_)
            if px_: pxn[a_].add(b_); pxn[b_].add(a_)
    def tang(s_):
        i_ = int(np.clip(np.searchsorted(SS, s_), 1, len(SS) - 2)); v_ = R[i_ + 1] - R[i_ - 1]
        return v_ / (np.linalg.norm(v_) or 1)
    def lauf(n_, m_, Lm=Lm):                                  # Punkt Lm Meter entlang der Linie ab n_ über m_
        prev, cur, L_ = n_, m_, float(np.linalg.norm(np.subtract(P[m_], P[n_])))
        while L_ < Lm:
            nx_ = [q for q in pxn[cur] if q != prev and q in P]
            if not nx_: break
            v0 = np.subtract(P[cur], P[prev]); v0 = v0 / (np.linalg.norm(v0) or 1)
            q = max(nx_, key=lambda q: float(v0 @ (np.subtract(P[q], P[cur]) / (np.linalg.norm(np.subtract(P[q], P[cur])) or 1))))
            L_ += float(np.linalg.norm(np.subtract(P[q], P[cur]))); prev, cur = cur, q
        return np.subtract(P[cur], P[n_]), L_
    kand = []
    # Linie, die sich vor der Strecke teilt und mit einem Way als Weichenverbindung (service=crossover, gleiche Liniennummer) einmündet:
    # sie geht dort ab, wo beide Verbindungen zusammenlaufen (Würenlos, 704 nach Killwangen; RG2, 25.12.2026)
    kreuz = collections.defaultdict(set); ref_ = collections.defaultdict(set)
    for w in ways.values():
        for a_, b_ in zip(w["nodes"], w["nodes"][1:]):
            for q_ in (a_, b_): ref_[q_].add(w["tags"].get("ref"))
            if w["tags"].get("service") == "crossover": kreuz[a_].add(b_); kreuz[b_].add(a_)
    for n_ in list(pxn):
        teilt = len(pxn[n_]) == 2 and len(nb[n_]) == 3 and nb[n_] == pxn[n_] | kreuz[n_] and len(ref_[n_]) == 1 and ref_[n_] != {None}
        if (len(pxn[n_]) < 3 and not teilt) or n_ not in SD or n_ not in P: continue
        s_, d_ = SD[n_]
        if not (CFG["s_min"] <= s_ <= CFG["s_max"] and abs(d_) <= d_lim_at(s_)): continue
        t_ = tang(s_); arme = []
        for m_ in pxn[n_]:
            if m_ not in P: continue
            best_ = None
            for Lk_ in (Lm, 1.5 * Lm, 2 * Lm):                # grösster Winkel der Sehne über 150/225/300 m (Bogen)
                v_, L_ = lauf(n_, m_, Lk_)
                if L_ < 40 or (best_ and L_ <= best_[2] + 1): continue
                u_ = v_ / (np.linalg.norm(v_) or 1)
                w_ = math.degrees(math.acos(min(1.0, abs(float(u_ @ t_)))))
                if best_ is None or (w_ > best_[0] and Lk_ > Lm and best_[0] > 15) or Lk_ == Lm: best_ = (w_, u_, L_)
                if best_[0] <= 15: break                          # läuft mit der Achse: nur die 150-m-Sehne zählt
            if best_: arme.append((m_, best_[0], best_[1], best_[2]))
        if os.environ.get("LADBG"): print("LA", n_, round(s_), round(d_), [(a_[0], round(a_[1]), round(a_[3])) for a_ in arme])
        # die Strecke läuft an der Weiche nach beiden Seiten weiter (zwei Arme ±15° zur Achse); sonst ist der Arm > 30° die
        # Strecke selbst im Bogen (MOB Jaman/Gstaad/Glion, Prüfung 24.11. abends)
        _durch = [a_ for a_ in arme if a_[1] <= (25 if teilt else 15)]
        if len(_durch) < (1 if teilt else 2): continue
        _wref = lambda q: {ways[w2]["tags"].get("ref") for w2 in ways if passenger(ways[w2]["tags"]) and n_ in ways[w2]["nodes"] and q in ways[w2]["nodes"]} - {None}
        _rd = set().union(*[_wref(a_[0]) for a_ in _durch])
        for m_, w_, u_, L_ in arme:
            if not (grad < w_ < 180 - grad): continue
            if _wref(m_) and _wref(m_) <= _rd and not teilt: continue           # gleiche Linie wie die durchgehende Strecke: kein Abgang
            kand.append((n_, m_, w_, u_, t_))
    for n_, m_, w_, u_, t_ in kand:
        # alles hinter dem Abgang: von m_ aus erreichbar ohne n_; läuft es zum Bahnhof zurück, nur die Linie selbst
        # Kern = Streckengleise des Bahnhofs ab der Weiche ohne den Ast (im Fenster-Umkreis)
        kern = {n_}; st_ = [n_]
        while st_:
            q = st_.pop()
            for r_ in pxn[q]:
                if (q == n_ and r_ == m_) or r_ in kern or r_ not in P or math.hypot(*P[r_]) > CFG["sw_search_m"]: continue
                kern.add(r_); st_.append(r_)
        seen = {m_}; st_ = [m_]; zur = m_ in kern and m_
        while st_:
            q = st_.pop()
            for r_ in nb[q]:
                if r_ == n_ or r_ in seen: continue
                if r_ not in P or math.hypot(*P[r_]) > 2 * CFG["sw_search_m"]: continue  # Umkreis 2× Fenster (Gleise, die
                # hinter dem Abgang ausserhalb des Fensters weiterlaufen und wieder hineinragen, gehören auch dazu – Prüfstand ab60)
                if r_ in kern: zur = zur or r_
                seen.add(r_); st_.append(r_)
        if zur:
            print(f"R2.15 Abgang {n_}->{m_} ({w_:.0f}°): läuft zur Achse zurück (Knoten {zur}) – nicht angewendet"); continue
        # weitere Gleise derselben Linie, die nicht am Bahnhof hängen (zweites Streckengleis des Asts beginnt erst dahinter,
        # Prüfstand ab60: Gleisende 1533), gehören auch hinter den Pfeil
        _rfs = {ways[w2]["tags"].get("ref") for w2 in ways if any(q in seen for q in ways[w2]["nodes"]) and ways[w2]["tags"].get("ref")}
        for w2 in ways.values():
            if w2["tags"].get("ref") in _rfs and passenger(w2["tags"]) and not any(q in kern for q in w2["nodes"]) \
                    and not any(q in seen for q in w2["nodes"]):
                st_ = [q for q in w2["nodes"] if q in P]; seen.update(st_)
                while st_:
                    q = st_.pop()
                    for r_ in nb[q]:
                        if r_ in seen or r_ in kern or r_ not in P or math.hypot(*P[r_]) > 2 * CFG["sw_search_m"]: continue
                        seen.add(r_); st_.append(r_)
        # Stummelknoten 15 m hinter der Weiche auf dem Ast
        v_ = np.subtract(P[m_], P[n_]); Lv = float(np.linalg.norm(v_)) or 1
        k_ = -(3 * 10 ** 15 + len(_LINIE_AB) + 1)
        P[k_] = tuple(np.asarray(P[n_]) + v_ / Lv * min(15.0, 0.5 * Lv))
        LL[k_] = (lat0 + P[k_][1] / ky, lon0 + P[k_][0] / kx)
        SD[k_] = (SD[n_][0], SD[n_][1])                       # Stummel ohne Länge: belegt keine Ebene
        cr_ = float(t_[0] * u_[1] - t_[1] * u_[0])
        _LINIE_AB[k_] = -1 if cr_ > 0 else 1
        _LINIE_AB_DX[k_] = 1 if float(u_ @ t_) > 0 else -1
        _LINIE_AB_W[k_] = n_
        _rf = [ways[w_]["tags"].get("ref") for w_ in ways if passenger(ways[w_]["tags"]) and ways[w_]["tags"].get("ref")
               and any(q in seen for q in ways[w_]["nodes"])]
        if _rf: _LINIE_AB_REF[k_] = collections.Counter(_rf).most_common(1)[0][0]
        _LINIE_WEG.update(seen)
        for w in ways.values():                               # Stummel in den Way n_ -> m_ einsetzen (mit Geometrie)
            ns_ = w["nodes"]
            for i_ in range(len(ns_) - 1):
                if {ns_[i_], ns_[i_ + 1]} == {n_, m_}:
                    w["nodes"] = ns_[:i_ + 1] + [k_] + ns_[i_ + 1:]
                    if "geometry" in w: w["geometry"] = w["geometry"][:i_ + 1] + [dict(lat=LL[k_][0], lon=LL[k_][1])] + w["geometry"][i_ + 1:]
                    break
        use[k_] = 2
        for sg in segs:                                       # Stummel in das Segment n_ -> m_ einsetzen
            ns_ = sg["nodes"]
            for i_ in range(len(ns_) - 1):
                if {ns_[i_], ns_[i_ + 1]} == {n_, m_}:
                    sg["nodes"] = ns_[:i_ + 1] + [k_] + ns_[i_ + 1:]; break
        print(f"R2.15 Linie geht {w_:.0f}° von der Achse weg: Abgang an Weiche {n_} (Ast {m_}, {len(seen)} Knoten dahinter weg)")
_linie_abgang()
# Clipping auf Zeichenbereich
# cfg "d_lim_neben" (28.10.2026, Vauseyon Hinweis v3f7): Abstell-/Anschlussgleise (service=spur/siding/yard) dürfen
# seitlich weiter reichen als die Hauptgleise, damit kurze Anlagen ganz gezeichnet werden statt als Pfeil
_NEBEN_N = {n for w in ways.values() if w["tags"].get("service") in ("spur", "siding", "yard") for n in w["nodes"]} \
    if CFG.get("d_lim_neben") else set()
# REGELN 3.6 «auszeichnen statt Pfeil» (T0 lose Enden, Daniel 23.12.2026): schneidet das Planfenster eine Anlage aus
# Nebengleisen ab, von der ausserhalb höchstens zwei Gleisenden liegen, kommt sie ganz in den Plan (Konolfingen Ost Gl. 86/87).
KLEIN_INNEN = set()
_AZ_KN = {n for i_ in AUSGEZEICHNET if i_ in ways for n in ways[i_]["nodes"]}
def inside(n):
    if n in _LINIE_WEG: return False
    if n in KLEIN_INNEN: return True
    s, d = SD[n]
    if n in _NEBEN_N: return CFG["s_min"] <= s <= CFG["s_max"] and abs(d) <= max(d_lim_at(s), CFG["d_lim_neben"])
    return CFG["s_min"] <= s <= CFG["s_max"] and abs(d) <= d_lim_at(s)
def _klein_am_fenster():
    nb, voll = collections.defaultdict(set), collections.defaultdict(set)
    for w in ways.values():
        for a_, b_ in zip(w["nodes"], w["nodes"][1:]):
            nb[a_].add(b_); nb[b_].add(a_)
            if passenger(w["tags"]): voll[a_].add(b_); voll[b_].add(a_)
    grad = collections.Counter(n for w in _NORM.values() for i_, n in enumerate(w["nodes"]) for _ in range(1 if i_ in (0, len(w["nodes"]) - 1) else 2))
    da = {n for n in nb if n in SD and inside(n)}; gesehen = set(); kand = []
    am_netz, st_ = set(), [n for n in da if voll[n]]           # Knoten im Fenster, die dort mit einem Hauptgleis verbunden sind
    while st_:
        q = st_.pop()
        if q in am_netz: continue
        am_netz.add(q); st_ += [r_ for r_ in nb[q] & da if r_ not in am_netz]
    for n0 in nb:
        if n0 in da or n0 in gesehen or n0 not in SD or n0 in _LINIE_WEG or not nb[n0] & da: continue
        komp, st_ = set(), [n0]
        while st_:
            q = st_.pop()
            if q in komp: continue
            komp.add(q); st_ += [r_ for r_ in nb[q] if r_ not in da and r_ not in komp]
        gesehen |= komp
        if any(voll[q] or q in _LINIE_WEG or q not in SD for q in komp): continue
        ansch = {(q, r_) for q in komp for r_ in nb[q] if r_ in da}
        if not any(r_ in am_netz for _, r_ in ansch): continue                     # hinge im Plan in der Luft (Zofingen)
        enden = [q for q in komp if grad[q] == 1]
        # läuft in ein weggelassenes Gleis oder aus den Daten weiter: nicht zeichenbar, zählt aber für die Grösse der Anlage
        offen = any(grad[q] != 1 and len(nb[q]) == 1 for q in komp) or any(ntag.get(q, {}).get("railway") != "buffer_stop" and _daten_rand(q) for q in enden)
        s_, d_ = [SD[q][0] for q in komp], [SD[q][1] for q in komp]
        kand.append(dict(komp=komp, ansch=len(ansch), enden=len(enden), offen=offen, s=(min(s_), max(s_)), lang=max(max(abs(SD[q][1]) - d_lim_at(SD[q][0]), CFG["s_min"] - SD[q][0], SD[q][0] - CFG["s_max"]) for q in komp), laengs=min(s_) < CFG["s_min"] or max(s_) > CFG["s_max"], oben=sum(d_) > 0))
    hand = [SD[q][0] for q in _HAND_KN if q in SD]          # Hand-Linien liegen auf festen Ebenen: daneben kein neues Gleis einfügen
    if hand: kand = [k_ for k_ in kand if k_["s"][1] < min(hand) or k_["s"][0] > max(hand)]
    # nebeneinander abgeschnittene Gleise (gleiche Seite, gleicher Abschnitt) sind eine Anlage: Solothurn West, vier Abstellgleise
    gruppen = []
    for k_ in sorted(kand, key=lambda k_: k_["s"]):
        g_ = next((g_ for g_ in gruppen if g_[0]["oben"] == k_["oben"] and any(k_["s"][0] <= h_["s"][1] + 10 and h_["s"][0] <= k_["s"][1] + 10 for h_ in g_)), None)
        if g_: g_.append(k_)
        else: gruppen.append([k_])
    for g_ in gruppen:
        en, an = sum(k_["enden"] for k_ in g_), sum(k_["ansch"] for k_ in g_)
        # nur die letzten Meter von Stumpengleisen liegen draussen (je Gleis ein Ende, höchstens STUMPF_M): so viele es auch sind, sie
        # kommen ganz in den Plan (Payerne, Depot mit drei Gleisen bis 10 m neben dem Fenster; 27.12.2026)
        if all(k_["ansch"] == k_["enden"] == 1 and not k_["offen"] and not k_["laengs"] and k_["lang"] <= STUMPF_M for k_ in g_):
            for k_ in g_: KLEIN_INNEN.update(k_["komp"])
            print("REGELN 3.6 Enden von Stumpengleisen am Planrand ganz im Plan:", en, "Gleisenden, s", round(g_[0]["s"][0]))
            continue
        _l = all(k_["laengs"] for k_ in g_)                 # nur am Längsende abgeschnitten: daneben liegt keine andere Anlage
        if all(k_["komp"] <= _AZ_KN and not k_["offen"] for k_ in g_):       # ausgezeichnete Anlage (3.6): kommt ganz in den Plan
            for k_ in g_: KLEIN_INNEN.update(k_["komp"])
            print("REGELN 3.6 ausgezeichnete Anlage ganz im Plan:", en, "Gleisenden, s", round(g_[0]["s"][0]))
            continue
        if any(k_["offen"] or not 2 <= k_["ansch"] + k_["enden"] <= 3 for k_ in g_) or en < 1 or en > (KLEIN_GRUPPE if _l else KLEIN_ENDEN) or an + en - len(g_) > (GROSS_GLEISE if _l else KLEIN_GLEISE):
            print("REGELN 3.6 am Planrand bleibt Pfeil:", en, "Gleisenden,", an, "Anschlüsse, s", round(g_[0]["s"][0]), "…", round(max(k_["s"][1] for k_ in g_)), [(k_["ansch"], k_["enden"], k_["offen"], round(k_["lang"])) for k_ in g_], "längs" if _l else "quer"); continue
        if any(_nah({r_ for q in k_["komp"] for r_ in nb[q] & da}, _GROSS_KN) for k_ in g_): continue        # Teil einer grösseren Anlage
        for k_ in g_: KLEIN_INNEN.update(k_["komp"])
        print("REGELN 3.6 Anlage am Planrand ganz im Plan:", en, "Gleisenden,", an, "Anschlüsse, s", round(g_[0]["s"][0]), "…", round(max(k_["s"][1] for k_ in g_)))
if not os.environ.get("SPUR_FENSTER"): _klein_am_fenster()
clipped = []
LAT_CUT = set()
EDGE_NODES = set()          # innere Knoten, an denen ein Gleis den Ausschnitt verlässt
EDGE_OUT = {}
EDGE_OUTS = collections.defaultdict(set)
for sg in segs:
    ins = [inside(n) for n in sg["nodes"]]
    for k_ in range(len(ins) - 1):
        if ins[k_] != ins[k_ + 1]:
            n_in, n_out = (sg["nodes"][k_], sg["nodes"][k_ + 1]) if ins[k_] else (sg["nodes"][k_ + 1], sg["nodes"][k_])
            if not (CFG["s_min"] <= SD[n_out][0] <= CFG["s_max"]):
                EDGE_NODES.add(n_in); EDGE_OUT.setdefault(n_in, n_out); EDGE_OUTS[n_in].add(n_out)   # nur am Längsende
# REGELN 3.x Rand (S2 Konolfingen 17.11.2026, Hinweis 8bce «Pfeile retour»): verlässt ein Nebengleis den Ausschnitt an
# einem inneren Knoten, an dem nur Nebengleise enden (DKW 1689231120: Gl. 86 geht direkt nach der DKW hinaus), läuft nur
# das Gleis in seiner Flucht als Abgang weiter; die anderen Gleise enden dort nicht (kein Pfeil zurück in den Plan).
def _edge_flucht(sg, i_, j_):
    n_ = sg["nodes"][i_]
    if not RU.get("rand_flucht", True) or j_ < 0 or j_ >= len(sg["nodes"]) or n_ not in P: return True
    if sg["way"] in {w_["id"] for w_ in ways.values() if n_ in w_["nodes"] and any(m_ in EDGE_OUTS[n_] for m_ in w_["nodes"])}:
        return True                                   # eigener Way läuft hier hinaus
    _am = [o for o in segs if n_ in (o["nodes"][0], o["nodes"][-1])]
    if any(passenger(o["tags"]) for o in _am): return True      # Personengleise: wie bisher (Regel 36)
    _innen = [o for o in _am if len(o["nodes"]) > 1 and not any(m_ in ways[o["way"]]["nodes"] for m_ in EDGE_OUTS[n_])]
    if len(_innen) == 1 and _innen[0] is sg: return True        # einziges Gleis, das hier ankommt: läuft weiter hinaus
    q_ = sg["nodes"][j_]
    if q_ not in P: return True
    v_in = np.subtract(P[n_], P[q_]); v_in = v_in / (np.linalg.norm(v_in) or 1)
    def _cos(o_, m_):
        k_ = o_["nodes"].index(n_) if n_ in o_["nodes"] else -1
        r_ = [o_["nodes"][k2] for k2 in (k_ - 1, k_ + 1) if 0 <= k2 < len(o_["nodes"])]
        if not r_ or r_[0] not in P: return -1
        a_ = np.subtract(P[n_], P[r_[0]]); a_ = a_ / (np.linalg.norm(a_) or 1)
        b_ = np.subtract(P[m_], P[n_]); b_ = b_ / (np.linalg.norm(b_) or 1)
        return float(a_ @ b_)
    for m_ in EDGE_OUTS[n_]:
        if m_ not in P: continue
        v_out = np.subtract(P[m_], P[n_]); v_out = v_out / (np.linalg.norm(v_out) or 1)
        best_ = max(_am, key=lambda o_: _cos(o_, m_))
        if best_ is sg and float(v_in @ v_out) > 0.8: return True
    return False
_NUR_NEBEN = {}
def _rand_nn(n_):           # S2: am Knoten enden nur Nebengleise (Regeln 1.28 nur dort)
    if n_ not in _NUR_NEBEN:
        _NUR_NEBEN[n_] = not any(passenger(o["tags"]) for o in segs if n_ in ways.get(o["way"], {}).get("nodes", ()))
    return _NUR_NEBEN[n_]
for sg in segs:
    ins = [inside(n) for n in sg["nodes"]]
    if not any(ins): continue
    # nur den zusammenhängenden inneren Teil behalten
    i0 = ins.index(True); i1 = len(ins) - 1 - ins[::-1].index(True)
    sg["cut0"] = i0 > 0; sg["cut1"] = i1 < len(ins) - 1
    # Regel 16: offenes Ende eines Streckengleises (kein Prellbock, Rand der Daten) = Abgang
    if not sg["tags"].get("service"):
        for e_, n_ in ((0, sg["nodes"][i0]), (1, sg["nodes"][i1])):
            # nur echte Way-Enden (3.11.2026, Saanen: Weichenknoten mitten im Streckengleis, Abzweig mit --hauptgleise
            # weggelassen, lag < 60 m vom Datenrand -> Stück galt beidseitig als Abgang und fehlte: Lücke im Hauptgleis)
            _we = n_ in (ways[sg["way"]]["nodes"][0], ways[sg["way"]]["nodes"][-1])
            if use[n_] == 1 and _we and ntag.get(n_, {}).get("railway") != "buffer_stop" and at_data_edge(n_):
                sg["cut%d" % e_] = True
    # Grenze zum Bereich des Nachbar-Betriebspunkts (künstlicher Randknoten aus region_vorbereiten): jedes Gleis läuft
    # dort weiter, auch Neben- und Verbindungsgleise (30.10.2026, Verkettung Sagliains Sasslatsch – Autoverlad)
    for e_, n_ in ((0, sg["nodes"][i0]), (1, sg["nodes"][i1])):
        if -2 * 10 ** 15 < n_ < -10 ** 14 and use[n_] == 1: sg["cut%d" % e_] = True
    # Regel 42: eine Weichenverbindung (crossover), die an einem Randknoten auf das Streckengleis trifft, läuft nicht
    # aus dem Plan - sie endet dort an der Weiche (Olten Hammer West: zweiter Spurwechsel fehlte)
    _xo42 = RU.get("r42", True) and sg["tags"].get("service") == "crossover"
    if sg["nodes"][i0] in EDGE_NODES and not (_xo42 and i0 == 0) and _edge_flucht(sg, i0, i0 + 1): sg["cut0"] = True
    if sg["nodes"][i1] in EDGE_NODES and not (_xo42 and i1 == len(ins) - 1) and _edge_flucht(sg, i1, i1 - 1): sg["cut1"] = True
    sg["nodes"] = sg["nodes"][i0:i1 + 1]
    if len(sg["nodes"]) < 2:
        # Gleis verlässt den Ausschnitt seitlich direkt am Knoten (Olten Ost, Linie 531): Nachbarsegment dort als Abgang
        if passenger(sg["tags"]): LAT_CUT.add(sg["nodes"][0])
        continue
    clipped.append(sg)
for sg in clipped:
    if sg["tags"].get("service"): continue
    if sg["nodes"][0] in LAT_CUT and use[sg["nodes"][0]] <= 2: sg["cut0"] = True
    if sg["nodes"][-1] in LAT_CUT and use[sg["nodes"][-1]] <= 2: sg["cut1"] = True
# Regel 36: verlässt ein Gleis den Plan an einem Knoten, an dem mehrere Gleisstücke enden (Weiche direkt vor dem
# Planrand, Zofingen Süd), läuft nur das Stück weiter, das in der Flucht der Strecke liegt - die anderen enden an der Weiche
if RU.get("r36", True):
    for n_ in EDGE_NODES:
        at_ = [(sg, e_) for sg in clipped for e_, m_ in ((0, sg["nodes"][0]), (1, sg["nodes"][-1])) if m_ == n_ and sg["cut%d" % e_]]
        # R36b (3.11.2026, Sendy-Sollard: Kreuzungsgleis und Streckengleis enden an der Weiche direkt vor dem Planrand,
        # beide galten als Abgang, das Kreuzungsgleis lief als «Montreux» weiter): auch gemischt Haupt-/Nebengleis – dann
        # läuft das Streckengleis weiter. Nur Regionen (rules «r36b»).
        _gem = RU.get("r36b", True) and any(passenger(t[0]["tags"]) for t in at_)
        if len(at_) < 2 or len(EDGE_OUTS[n_]) >= len(at_) or not (all(passenger(t[0]["tags"]) for t in at_) or _gem): continue
        if _gem and not all(passenger(t[0]["tags"]) for t in at_): at_ = [t for t in at_ if passenger(t[0]["tags"])] + [t for t in at_ if not passenger(t[0]["tags"])]
        vo = np.subtract(P[EDGE_OUT[n_]], P[n_]); vo = vo / (np.linalg.norm(vo) or 1)
        def _al(t):
            sg, e_ = t; m_ = sg["nodes"][1] if e_ == 0 else sg["nodes"][-2]
            vi = np.subtract(P[n_], P[m_]); return float(vi @ vo) / (np.linalg.norm(vi) or 1)
        best = max([t for t in at_ if passenger(t[0]["tags"])] or at_, key=_al)
        if ARGS.dbg: print("R36", n_, [(t[0]["way"], t[0]["tags"].get("service"), round(_al(t), 2)) for t in at_], len(EDGE_OUTS[n_]))
        for t in at_:
            if t is not best: t[0]["cut%d" % t[1]] = False
# Gleisstücke, die an beiden Enden aus dem Plan laufen und dazwischen nirgends
# anschliessen (z.B. Hafengleise, die den Ausschnitt nur kurz streifen), weglassen
_u = collections.Counter(n for sg in clipped for n in (sg["nodes"][0], sg["nodes"][-1]))
# Regel 23: Abstellgleise, die seitlich (nicht am Längsende) aus dem Ausschnitt laufen, weglassen
def _side_cut(sg):          # abgeschnittenes Ende irgendwo zwischen den Längsenden des Ausschnitts
    return any(sg["cut%d" % e_] and CFG["s_min"] + 15 < SD[n_][0] < CFG["s_max"] - 15
               for e_, n_ in ((0, sg["nodes"][0]), (1, sg["nodes"][-1])))
def _lateral_cut(sg):
    for e_, n_ in ((0, sg["nodes"][0]), (1, sg["nodes"][-1])):
        if sg["cut%d" % e_] and n_ not in EDGE_NODES and CFG["s_min"] + 15 < SD[n_][0] < CFG["s_max"] - 15:
            return True
    return False
# Regel 35 (nur --hauptgleise): auch übrige Nebengleise, die seitlich aus dem Ausschnitt laufen, weglassen -
# im Hauptgleis-Plan sind sie Stummel mit Abgangspfeilen ins Nichts (Rothrist West: Zufahrt Rangieranlage)
_vor35 = clipped
clipped = [sg for sg in clipped if not ((sg["tags"].get("service") == "yard" or (ARGS.hauptgleise and RU.get("r35", True)
           and not passenger(sg["tags"]) and sg["tags"].get("railway:track_ref") not in OVR.get("pax", []) and _side_cut(sg))) and _lateral_cut(sg))
           and not (ARGS.hauptgleise and RU.get("r35", True) and not passenger(sg["tags"])
                    and sg["tags"].get("railway:track_ref") not in OVR.get("pax", []) and _side_cut(sg))]
_weg35 = [sg for sg in _vor35 if sg not in clipped]
segs = [sg for sg in clipped if not (sg["cut0"] and sg["cut1"] and not passenger(sg["tags"])
        and _u[sg["nodes"][0]] == 1 and _u[sg["nodes"][-1]] == 1)]
# Dasselbe für Streckengleise (T0 lose Enden B, 23.12.2026, Bern 220 im Donnerbühltunnel, REGELN 1.10): hat die Strecke den Plan
# schon seitlich verlassen (dort steht ihr Abgang) und streift das Fenster am Rand noch einmal, ohne irgendwo anzuschliessen,
# ist dieses Stück die Fortsetzung hinter dem Abgang – weglassen, sonst steht dieselbe Strecke zweimal im Plan
def _hinter_abgang(sg):
    if not (sg["cut0"] and sg["cut1"] and passenger(sg["tags"]) and _u[sg["nodes"][0]] == 1 and _u[sg["nodes"][-1]] == 1): return False
    ziele_ = {n_ for o in segs if o is not sg and passenger(o["tags"]) and not (o["cut0"] and o["cut1"])
              for e_, n_ in ((0, o["nodes"][0]), (1, o["nodes"][-1])) if o["cut%d" % e_]}
    eig_ = set(sg["nodes"]); seen_ = set(eig_); st_ = [sg["nodes"][0], sg["nodes"][-1]]
    while st_:                                                # nur ausserhalb des Fensters weiter, auf Streckengleisen
        q_ = st_.pop()
        for w_ in _pax_an.get(q_, ()):
            ns_ = ways[w_]["nodes"]; i_ = ns_.index(q_)
            for j_ in (i_ - 1, i_ + 1):
                if not 0 <= j_ < len(ns_) or ns_[j_] in seen_ or ns_[j_] not in SD: continue
                if ns_[j_] in ziele_: return True
                seen_.add(ns_[j_])
                if not inside(ns_[j_]): st_.append(ns_[j_])
    return False
_pax_an = collections.defaultdict(list)
for _w, _wd in ways.items():
    if passenger(_wd["tags"]):
        for _n in _wd["nodes"]: _pax_an[_n].append(_w)
_hint = [sg for sg in segs if _hinter_abgang(sg)]
if _hint:
    print("REGELN 1.10: Streckengleis hinter seinem seitlichen Abgang weggelassen:", sorted({sg["way"] for sg in _hint}))
    segs = [sg for sg in segs if sg not in _hint]
if os.environ.get("SEGDBG"):
    for sg in clipped: 
        if str(sg["way"]) == os.environ["SEGDBG"]: print("SEG", sg["way"], round(SD[sg["nodes"][0]][0]), round(SD[sg["nodes"][-1]][0]), [round(SD[n][1]) for n in sg["nodes"]][:12], sg.get("cut0"), sg.get("cut1"))
# Knoten, durch den ein anderer Way durchläuft (nicht dort endet) -> dort liegt eine Weiche auf einem durchgehenden Gleis
_thru_n = collections.defaultdict(set)
for _w, _wd in ways.items():
    for _n in _wd["nodes"][1:-1]: _thru_n[_n].add(_w)
def _thru(n, w): return bool(_thru_n.get(n, set()) - {w})
def _par_run(p):          # längster Abschnitt parallel zur Achse [m] (Gleis statt Verbindung)
    L_ = max(p[-1, 0] - p[0, 0], 1e-6); ss_ = np.linspace(p[0, 0], p[-1, 0], max(int(L_ / 5), 3))
    par_ = np.abs(np.diff(np.interp(ss_, p[:, 0], p[:, 1]))) / np.diff(ss_) < 0.012
    run_, best_ = 0, 0
    for v in par_:
        run_ = run_ + 1 if v else 0; best_ = max(best_, run_)
    return best_ * (ss_[1] - ss_[0])
# Override "kreuzung": Nebengleise, die an den beiden kreuzenden Strecken hängen, fallen weg (die Kreuzung wird schematisch gezeichnet)
WEG_SEGS = [sg for sg in segs if sg["way"] in OVR.get("weglassen", [])]
segs = [sg for sg in segs if sg["way"] not in OVR.get("weglassen", [])]     # Override "weglassen": Ways nicht zeichnen
if OVR.get("kreuzung") and OVR["kreuzung"].get("ohne_nebengleise", True):
    _kxn = set(ways[OVR["kreuzung"]["a"]["way"]]["nodes"]) | set(ways[OVR["kreuzung"]["b"]["way"]]["nodes"])
    _pax_ = lambda sg: passenger(sg["tags"]) or sg["tags"].get("railway:track_ref") in OVR.get("pax", [])
    for _ in range(5):
        _rm = [sg for sg in segs if not _pax_(sg) and (_kxn & {sg["nodes"][0], sg["nodes"][-1]})]
        if not _rm: break
        for sg in _rm: _kxn |= {sg["nodes"][0], sg["nodes"][-1]}
        segs = [sg for sg in segs if sg not in _rm]
# REGELN 1.10 (RG1, Biel Mett: Linie 265 und Vorbahnhof 60 m daneben als lose Pfeile in der Luft): Gleisstücke, die mit keinem anderen
# Gleis des Plans zusammenhängen, überall mehr als 40 m neben der Achse liegen und keinen Prellbock haben, streifen das Fenster nur
_ko = {}                                                      # Knoten -> Vertreter (zusammenhängende Gleise)
def _kf(n_):
    while _ko.setdefault(n_, n_) != n_: n_ = _ko[n_]
    return n_
for sg in segs:
    for n_ in sg["nodes"][1:]: _ko[_kf(n_)] = _kf(sg["nodes"][0])
_kg = collections.defaultdict(list)
for sg in segs: _kg[_kf(sg["nodes"][0])].append(sg)
# reine Abstellgleise ab 30 m: das Gleisfeld eines anderen Bahnhofs läuft auf die Strecke zu (Rangierbahnhof neben Biel Ost, 25.12.2026)
_streift = [sg for g_ in _kg.values() if len(_kg) > 1 and all(abs(SD[n_][1]) > (30 if all(y_["tags"].get("service") == "yard" for y_ in g_) else 40) and ntag.get(n_, {}).get("railway") != "buffer_stop" for x_ in g_ for n_ in x_["nodes"]) for sg in g_]
if _streift:
    print("REGELN 1.10: Gleise, die das Planfenster nur streifen, weggelassen:", sorted({sg["way"] for sg in _streift}))
    segs = [sg for sg in segs if not any(sg is x_ for x_ in _streift)]
# REGELN 1.10 (25.12.2026, Pin s8tm, Bözingenfeld): ein Anschlussgleis verlässt den Plan seitlich und kommt weiter hinten nochmals ins
# Fenster. Dieses Stück hängt an keinem Gleis des Plans; der Pfeil vorne zeigt das Gleis schon.
_kpax = {k_ for k_, g_ in _kg.items() if any(passenger(x_["tags"]) for x_ in g_)}
_kway = collections.defaultdict(set)
for k_, g_ in _kg.items():
    for x_ in g_: _kway[x_["way"]].add(k_)
_kehrt = [x_ for k_, g_ in _kg.items() if k_ not in _kpax and any(_kway[y_["way"]] & _kpax for y_ in g_) for x_ in g_]
# REGELN 1.10 (25.12.2026, Abzweig Madretsch: Depotgleise von Biel im Keil zwischen 260 und 266): reine Abstellgleise zwischen zwei
# Linien, die an keinem Gleis des Plans hängen und erst ausserhalb des Planfensters weitergehen, gehören zu einem anderen Betriebspunkt.
def _im_keil(g_):
    """liegt die Anlage zwischen den Gleisen zweier verschiedener Linien?"""
    q_ = [SD[n_] for y_ in g_ for n_ in y_["nodes"] if n_ in SD]; n_ja = 0
    for s_, d_ in q_:
        ob, un = [], []
        for y_ in segs:
            if not y_["tags"].get("ref") or y_["tags"].get("service"): continue
            z_ = sorted(SD[n_] for n_ in y_["nodes"] if n_ in SD)
            if len(z_) < 2 or not z_[0][0] <= s_ <= z_[-1][0]: continue
            v_ = float(np.interp(s_, [a_ for a_, _ in z_], [b_ for _, b_ in z_])) - d_
            (ob if v_ > 0 else un).append((abs(v_), y_["tags"]["ref"]))
        n_ja += bool(ob and un and min(ob)[1] != min(un)[1])
    return n_ja >= max(1, len(q_) / 4)          # der Keil öffnet sich vom Abzweig weg, aussen fehlt die andere Linie im Fenster
_kfremd = [x_ for k_, g_ in _kg.items() if k_ not in _kpax and _kpax and _im_keil(g_) and all(y_["tags"].get("service") == "yard" for y_ in g_)
           and any(y_.get("cut0") or y_.get("cut1") for y_ in g_) for x_ in g_ if not any(x_ is z_ for z_ in _streift + _kehrt)]
if _kfremd:
    print("REGELN 1.10: Abstellgleise eines anderen Betriebspunkts, weggelassen:", sorted({x_["way"] for x_ in _kfremd}))
    segs = [sg for sg in segs if not any(sg is x_ for x_ in _kfremd)]
if _kehrt:
    print("REGELN 1.10: Gleis hinter seinem Pfeil nochmals im Fenster, weggelassen:", sorted({x_["way"] for x_ in _kehrt}))
    segs = [sg for sg in segs if not any(sg is x_ for x_ in _kehrt)]
_ARME = collections.Counter(n for e in ways.values() for i_, n in enumerate(e["nodes"]) for _ in range(1 if i_ in (0, len(e["nodes"]) - 1) else 2))
def _dkw_gleise(min_m=150):
    """Ways nummerierter Nebengleise ab min_m (ganzes Gleis, entlang der Achse), die sich an einer DKW gegenüberliegen: auf jeder Seite
    eines, das eine ein Stumpfgleis, und beide laufen flach auf sie zu (unter 1:10 quer zur Achse). Jedes ist ein Gleis mit eigener Ebene. Nicht in Plänen
    mit Hand-Linien."""
    if _HAND: return set()
    teil_ = {}
    for w_, e in ways.items():
        tr_ = e["tags"].get("railway:track_ref", "")
        if w_ in teil_ or not tr_.isdigit() or int(tr_) < 30 or passenger(e["tags"]) or e["tags"].get("service") == "crossover": continue
        k_, st_ = {w_}, [w_]
        while st_:
            u_ = ways[st_.pop()]["nodes"]
            for x, f in ways.items():
                if x not in k_ and f["tags"].get("railway:track_ref") == tr_ and {f["nodes"][0], f["nodes"][-1]} & {u_[0], u_[-1]}: k_.add(x); st_.append(x)
        for x in k_: teil_[x] = k_
    erg_ = set()
    for n_, a_ in _ARME.items():
        if a_ != 4 or n_ not in SD: continue
        seite_ = {}
        for w_ in [x for x in teil_ if n_ in (ways[x]["nodes"][0], ways[x]["nodes"][-1])]:
            s_ = [SD[m_][0] for x in teil_[w_] for m_ in ways[x]["nodes"] if m_ in SD]
            q_ = [SD[m_] for x in teil_[w_] for m_ in ways[x]["nodes"] if m_ in SD and abs(SD[m_][0] - SD[n_][0]) <= 80]
            f_ = max(q_, key=lambda z_: abs(z_[0] - SD[n_][0])); neig_ = abs(f_[1] - SD[n_][1]) / max(abs(f_[0] - SD[n_][0]), 1)
            if max(s_) - min(s_) >= min_m and neig_ < 0.1: seite_[1 if max(s_) - SD[n_][0] > SD[n_][0] - min(s_) else -1] = teil_[w_]
        if len(seite_) == 2 and any(ntag.get(m_, {}).get("railway") == "buffer_stop" for k_ in seite_.values() for x in k_ for m_ in ways[x]["nodes"]): erg_ |= seite_[1] | seite_[-1]
    return erg_
_DKW_GL = _dkw_gleise()
if _DKW_GL: print("REGELN 1.13 Nebengleise beidseits einer DKW als Gleise:", sorted(_DKW_GL))
for i, sg in enumerate(segs):
    sg["id"] = i
    p = np.array([SD[n] for n in sg["nodes"]])
    if p[0, 0] > p[-1, 0]:
        sg["nodes"] = sg["nodes"][::-1]; p = p[::-1]
        sg["cut0"], sg["cut1"] = sg["cut1"], sg["cut0"]
    sg["p"] = p
    sg["s0"], sg["s1"] = p[0, 0], p[-1, 0]
    L = max(sg["s1"] - sg["s0"], 1e-6)
    sg["slope"] = abs(p[-1, 1] - p[0, 1]) / L
    # REGELN 2.1 (27.12.2026, Untervaz-Trimmis): zwei Nebengleise zwischen denselben zwei Weichen sind zwei Gleise, keine Schrägen – die Enden
    # liegen verschieden weit neben der Achse, dazwischen laufen sie längs (sonst lagen beide als ein Strich aufeinander)
    _zwei = L > 100 and not passenger(sg["tags"]) and sg["slope"] < 2 * CFG["flat_slope"] and any(
        o is not sg and {o["nodes"][0], o["nodes"][-1]} == {sg["nodes"][0], sg["nodes"][-1]} and not passenger(o["tags"]) for o in segs)
    sg["flat"] = _zwei or (sg["slope"] < CFG["flat_slope"] and (L > 15 or (RU["r14b"] and abs(p[-1, 1] - p[0, 1]) < 1.0))) or L > CFG["long_track_m"] or (L > 100 and all(n in FAECHER_KN for n in sg["nodes"]))      # langes Gleis eines Fächers: eigene Ebene
    # Lange, flache Gleisverbindungen (Schnellfahrweichen): wechseln die Seite um mindestens
    # einen Gleisabstand ohne geraden Abschnitt dazwischen -> Verbindung, nicht Gleis
    if not RU["r13"]: pass
    elif sg["tags"].get("service") == "crossover" and (abs(p[-1, 1] - p[0, 1]) > 2.5
                                                       or (RU.get("r34n", False) and abs(p[-1, 1] - p[0, 1]) > 0.8 and L < 100)
                                                       or (RU.get("r34", True) and abs(p[-1, 1] - p[0, 1]) > 1.0 and 100 <= L < 300)):
        if ARGS.dbg and sg["flat"] and abs(p[-1, 1] - p[0, 1]) <= 2.5: print("R34x", sg["way"], round(L), round(p[-1, 1] - p[0, 1], 1))
        sg["flat"] = False
    # Regel 34: kurzes Stück zwischen zwei Weichen, das die Seite um einen Gleisabstand wechselt = Verbindung (Wangen b. O.)
    elif (RU.get("r34", True) and 1.5 < abs(p[-1, 1] - p[0, 1]) < 5.0 and L < 120 and not sg["tags"].get("railway:track_ref")
          and _par_run(p) < 0.35 * L
          and ((not passenger(sg["tags"]) and all(_thru(n_, sg["way"]) or (RU.get("r34n", False) and use[n_] >= 2) for n_ in (sg["nodes"][0], sg["nodes"][-1])))
               or (passenger(sg["tags"]) and RU.get("r34p", True) and L < 90 and all(_thru(n_, sg["way"]) or use[n_] >= 3 for n_ in (sg["nodes"][0], sg["nodes"][-1]))))):
        if ARGS.dbg and sg["flat"]: print("R34", sg["way"], sg["tags"].get("service"), round(L), round(p[-1, 1] - p[0, 1], 1))
        sg["flat"] = False
    elif abs(p[-1, 1] - p[0, 1]) > 2.5 and 120 <= L < 250:
        sg_s = np.linspace(p[0, 0], p[-1, 0], max(int(L / 5), 3))
        sg_d = np.interp(sg_s, p[:, 0], p[:, 1])
        par = np.abs(np.diff(sg_d)) / np.diff(sg_s) < 0.012
        run_, best_ = 0, 0
        for v in par:
            run_ = run_ + 1 if v else 0; best_ = max(best_, run_)
        if best_ * (sg_s[1] - sg_s[0]) < 15:
            if sg["flat"] and ARGS.dbg: print("R13", sg["way"], sg["tags"].get("service"), sg["tags"].get("railway:track_ref"), "L %.0f dd %.1f run %.0f" % (L, p[-1, 1] - p[0, 1], best_ * (sg_s[1] - sg_s[0])))
            sg["r13"], sg["flat"] = sg["flat"], False
    # Override "schraeg": diese Ways sind Verbindungen (Diagonale), nicht Gleise (Tecknau Gl. 1 -> 2)
    if sg["way"] in OVR.get("schraeg", []):
        sg["flat"] = False
    for _g in OVR.get("gerade", []):           # Override "gerade": Gleis, auch wenn es leicht schräg liegt (Wangen Gl. 1)
        if (sg["way"] == _g) or (isinstance(_g, list) and sg["way"] == _g[0] and sg["s1"] <= _g[1] + 1):
            sg["flat"] = True                  # [way, s_bis]: nur das Stück dieses Ways bis s_bis
    # Nummerierte Gleise (railway:track_ref) sind immer Gleise, auch wenn sie schräg zulaufen
    tr = sg["tags"].get("railway:track_ref", "")
    # (24.12.2026, Montreux Gl. 8: auch wenn eine Weiche den Way in kurze Stücke teilt – es zählt der ganze Way, wenn er flach liegt)
    _ganz = [SD[n][0] for n in ways[sg["way"]]["nodes"] if n in SD] if sg["way"] in ways else [sg["s0"], sg["s1"]]
    _qw = [SD[n][1] for n in (ways[sg["way"]]["nodes"][0], ways[sg["way"]]["nodes"][-1]) if n in SD] if sg["way"] in ways else []
    _wl = max(_ganz) - min(_ganz) if passenger(sg["tags"]) and len(_qw) == 2 and abs(_qw[1] - _qw[0]) < CFG["flat_slope"] * (max(_ganz) - min(_ganz)) else 0
    if RU["r12"] and tr.isdigit() and int(tr) < 30 and max(sg["s1"] - sg["s0"], _wl) > 60 and sg["way"] not in OVR.get("schraeg", []):
        sg["flat"] = True
    # REGELN 1.13 (26.12.2026, Pins kqae/qqkv, Biel Gl. 80/81): liegen sich an einer DKW zwei nummerierte Nebengleise gegenüber, ist jedes ein
    # Gleis mit eigener Ebene, keine Verbindung. Als Schräge lagen sie auf dem Nachbargleis, und die DKW sah aus wie ein Symbol ohne Weiche.
    if RU["r12"] and sg["way"] in _DKW_GL and sg["way"] not in OVR.get("schraeg", []): sg["flat"] = True
    # Gleisende (Prellbock/Stumpfgleis): immer als eigenes Gleis, nie als Diagonale
    if (use[sg["nodes"][0]] == 1 and not sg["cut0"]) or (use[sg["nodes"][-1]] == 1 and not sg["cut1"]):
        sg["flat"] = True
    sg["schmal"] = sg["tags"].get("spur") in ("1000", "800")       # Schmalspur (region_vorbereiten.py, Region MOB 21.10.)
    sg["pax"] = passenger(sg["tags"]) or sg["tags"].get("railway:track_ref") in OVR.get("pax", []) or sg["way"] in OVR.get("pax_ways", [])
    # Perrongleis trotz service-Tag (29.10.2026, Klosters Platz Gl. 2 = service=siding am Perron «2;3»): die Gleisnummer
    # steht in der ref eines Perrons, der bis 15 m neben dem Gleis liegt
    if not sg["pax"] and RU.get("r_perron_ref", True) and sg["tags"].get("railway:track_ref") and not _halt_anderswo(sg) and not _stumpen_am_gleis(sg):
        _tr = sg["tags"]["railway:track_ref"]
        _pts = np.array([P[n] for n in sg["nodes"]], dtype=float)
        for _pl in PLAT:
            if _tr not in [x.strip() for x in re.split(r"[;,/]", _pl["tags"].get("ref", ""))]: continue
            _pp_ = np.array([xy(g) for g in _pl["geometry"]], dtype=float)
            _d = min(np.min(np.hypot(*(_pts - q).T)) for q in _pp_)
            if not (_d < 15 or min(_seg_dist(q, _pts) for q in _pp_) < 15): continue
            # Abstellgleis (yard): nur Perrongleis, wenn es mindestens 25 m am Perron liegt (24.12.2026, Pin gojt: Konolfingen
            # Gl. 1 berührt ihn auf 10 m und ist schwarz ohne Nummer; Zweisimmen Gl. 4 liegt auf 118 m daran)
            if sg["tags"].get("service") == "yard":
                _lg = 0.0
                for a_, b_ in zip(_pts[:-1], _pts[1:]):
                    _l = float(np.hypot(*(b_ - a_))); _k = max(1, int(_l // 5) + 1)
                    _lg += _l / _k * sum(_seg_dist(a_ + (j_ + .5) / _k * (b_ - a_), _pp_) < 15 for j_ in range(_k))
                if ARGS.dbg: print("YARD AM PERRON", _tr, sg["way"], round(_lg), "m")
                if _lg < 25: continue
            sg["pax"] = True; break
    if sg["way"] in OVR.get("kein_pax", []): sg["pax"] = False      # Override "kein_pax": Way schwarz (Twann Bauphasen, 15.10.)
    if ARGS.dbg and sg["way"] == 263977262: print("FLATDBG", _thru(sg["nodes"][0], sg["way"]), _thru(sg["nodes"][-1], sg["way"]), round(_par_run(p)), sg["flat"], round(sg["slope"], 4), round(L), sg["nodes"][0], sg["nodes"][-1], use[sg["nodes"][0]], use[sg["nodes"][-1]])
    sg["ref"] = sg["tags"].get("railway:track_ref")
    # Gleisnummern laut Override (OSM ohne/abweichende railway:track_ref), {"2": [way, ...]}
    for _r, _ws in OVR.get("gleise", {}).items():
        if sg["way"] in _ws: sg["ref"] = _r

# REGELN 1.13 (RG4, 27.12.2026, Suhr Gl. 102): eine Verbindung landet auf einem Gleis. Schliessen an einem Ende nur Schrägen an (Weiche
# zwischen zwei Gleisen, 7 m neben der Strecke), ist das lange Stück selbst das Gleis; als Schräge lag es dort auf dem Hauptgleis.
# Nicht im Abstellfeld (yard): dort verteilt eine Weichenstrasse, das Stück bleibt Verbindung (Däniken, Gorgier-Saint-Aubin).
for sg in ([] if _HAND_KN else segs):                 # neben Hand-Linien (Olten) sind die Ebenen fest
    if sg.get("r13") and not sg["flat"] and sg["tags"].get("service") != "yard" and any(
            len(q_) > 1 and not any(o_["flat"] for o_ in q_) for q_ in ([o_ for o_ in segs if o_ is not sg and n_ in (o_["nodes"][0], o_["nodes"][-1])] for n_ in (sg["nodes"][0], sg["nodes"][-1]))):
        # nur dicht neben einem Gleis (Suhr 6 m); mit Platz dazwischen (Untervaz 12 m, dort liegt der Perron) bleibt es Verbindung
        _nb = [(o_, max(sg["s0"], o_["s0"]), min(sg["s1"], o_["s1"])) for o_ in segs if o_ is not sg and o_["flat"]]
        if not any(b_ - a_ > 40 and np.median(np.abs(np.interp(z_, sg["p"][:, 0], sg["p"][:, 1]) - np.interp(z_, o_["p"][:, 0], o_["p"][:, 1]))) < 10
                   for o_, a_, b_ in _nb for z_ in [np.linspace(a_, b_, 15)]): continue
        sg["flat"] = True; print("REGELN 1.13 Gleis statt Verbindung:", sg["way"])
# Doppelter Spurwechsel (Brugg 1299563126): läuft ein Way an der Durchschneidung in der Mitte als Schräge ein, ist auch sein kurzes Stück dahinter
# Schräge; als Gleis bekam es eine eigene Ebene und einen Haken
for n_ in ([] if _HAND_KN else [q for q in ntag if ntag[q].get("railway") == "railway_crossing"]):
    a_ = [x for x in segs if n_ in (x["nodes"][0], x["nodes"][-1])]
    if len(a_) != 4 or any(x["pax"] or x["ref"] or x["tags"].get("ref") for x in a_): continue      # nur Nebengleise ohne Liniennummer (nicht Basel)
    for x in a_:
        if x["flat"] and x["s1"] - x["s0"] < 60 and all(use[q] > 1 for q in (x["nodes"][0], x["nodes"][-1])) and any(y is not x and y["way"] == x["way"] and not y["flat"] for y in a_):
            x["flat"] = False; print("REGELN 1.13 zweite Hälfte des Spurwechsels:", x["way"])
# Mittleres Gleis einer Gleisgruppe (Wildegg J15, 1421414237): ein langes Stück, das mindestens 100 m im Gleisabstand neben einem Gleis
# herläuft, ist selbst ein Gleis, auch wenn es am Anfang schräg aus der Weiche kommt; als Schräge lag es auf der Ebene des Nachbargleises.
for sg in ([] if _HAND_KN else segs):
    if sg["flat"] or sg["pax"] or sg["tags"].get("ref") or sg["tags"].get("service") in ("yard", "crossover") or sg["s1"] - sg["s0"] < 100: continue
    for o_ in segs:
        a_, b_ = max(sg["s0"], o_["s0"]), min(sg["s1"], o_["s1"])
        if not o_["flat"] or o_["pax"] or b_ - a_ < 100: continue
        z_ = np.linspace(a_, b_, 21); w_ = np.interp(z_, sg["p"][:, 0], sg["p"][:, 1]) - np.interp(z_, o_["p"][:, 0], o_["p"][:, 1])
        if 1.5 <= np.abs(w_).min() and np.abs(w_).max() <= 6.5 and np.ptp(w_) < 3:
            sg["flat"] = True; print("REGELN 1.13 Gleis neben Gleis:", sg["way"]); break
# Anfang einer Verbindung (Lenzburg 1459706489): ein Nebengleisstück bis 30 m, das von einer Weiche im Hauptgleis ohne weitere Weiche in eine Schräge
# übergeht (in OSM nur ein neuer Way), gehört zur Schräge, sonst liegt sein erster Abschnitt als Gleis auf der Nachbarebene.
for sg in segs:
    if not sg["flat"] or sg["pax"] or sg["ref"] or sg["tags"].get("ref") or sg["s1"] - sg["s0"] > 30 or sg["tags"].get("service") in ("yard", "spur"): continue
    for n_, m_ in (sg["nodes"][::len(sg["nodes"]) - 1], sg["nodes"][::1 - len(sg["nodes"])]):
        w_ = [o_ for o_ in segs if o_ is not sg and m_ in (o_["nodes"][0], o_["nodes"][-1])]
        if not any(o_["pax"] and n_ in o_["nodes"] for o_ in segs): continue      # nur ab einem Hauptgleis, nicht in einem Gleisfeld (Giesshübel)
        if use[n_] > 2 and len(w_) == 1 and use[m_] == 2 and not w_[0]["flat"] and not w_[0]["pax"]:
            sg["flat"] = False; print("REGELN 1.13 Anfang der Verbindung:", sg["way"]); break

# REGELN 1.4 (Präzisierung 25.11., Giesshübel): ein Stück einer durchgehenden Doppelspur, das nur leicht über der
# Flachgrenze liegt (im Bogen), bleibt Gleis, wenn daneben (3–6,5 m) ein flaches Streckengleis derselben Linie gleich
# verläuft – sonst wird es Schräge und die Doppelspur reisst auseinander. cfg «doppelspur_flach» (Faktor auf flat_slope).
if CFG.get("doppelspur_flach", 0):
    _dsf = CFG["doppelspur_flach"] * CFG["flat_slope"]
    _lr = lambda sg: sg["tags"].get("ref") if not sg["tags"].get("service") else None
    for _it in range(3):
        _neu = []
        for a in segs:
            if a["flat"] or not _lr(a) or a["slope"] >= _dsf or a["s1"] - a["s0"] < 5: continue
            _abd = 0.0
            for b in segs:
                if b is a or _lr(b) != _lr(a) or not (b["flat"] or b["slope"] < _dsf): continue
                lo, hi = max(a["s0"], b["s0"]), min(a["s1"], b["s1"])
                if hi - lo < 2: continue
                q = np.linspace(lo, hi, 5)
                dd = np.interp(q, a["p"][:, 0], a["p"][:, 1]) - np.interp(q, b["p"][:, 0], b["p"][:, 1])
                if np.all((3.0 <= np.abs(dd)) & (np.abs(dd) <= 6.5)) and np.ptp(dd) < 1.0: _abd += hi - lo
            # nur echte Doppelspur: in der Mitte des Stücks liegt genau ein weiteres Gleis derselben Linie im Umkreis 10 m
            # (Olten/Aarau 25.11.: vier Gleise einer Linie – dort nicht)
            _sm = 0.5 * (a["s0"] + a["s1"]); _dm = float(np.interp(_sm, a["p"][:, 0], a["p"][:, 1]))
            _nb = sum(1 for b in segs if b is not a and _lr(b) == _lr(a) and b["s0"] - 1 <= _sm <= b["s1"] + 1
                      and abs(float(np.interp(_sm, b["p"][:, 0], b["p"][:, 1])) - _dm) <= 10)
            if _abd >= 0.6 * (a["s1"] - a["s0"]) and _nb == 1: _neu.append(a)
        if not _neu: break
        for a in _neu:
            a["flat"] = True
            if ARGS.dbg: print("DSF", a["way"], round(a["slope"], 3))
# Spurwechsel aus mehreren OSM-Stücken ohne ref zwischen den beiden Gleisen derselben Linie (Giesshübel 302538265 +
# 110403387, 70 m, 2.8 m Seitenwechsel): wird Schräge, schiebt die Doppelspur nicht auseinander (REGELN 1.4)
_an = collections.defaultdict(list)
for sg in segs:
    _an[sg["nodes"][0]].append(sg); _an[sg["nodes"][-1]].append(sg)
_gesehen = set(); DSW_M = 200                      # Mägenwil 1245826108: 160 m
_steig = lambda x: (x["p"][-1, 1] - x["p"][0, 1]) / max(1.0, x["p"][-1, 0] - x["p"][0, 0])        # Quer- je Längsmeter
# Streckengleis: mit Linie, ohne service. Ein kurzes Stück ohne usage, das an beiden Enden in durchgehende Streckengleise (usage=main)
# mündet, ist ein Spurwechsel (Langacher 105875224: Verbindung 650 – 698)
def _verb_ohne_usage(sg):
    if sg["tags"].get("usage") or sg["s1"] - sg["s0"] > DSW_M: return False
    return all(sum(1 for x in _an[n_] if x is not sg and x["tags"].get("usage") == "main") >= 2 for n_ in (sg["nodes"][0], sg["nodes"][-1]))
_lr = lambda sg: sg["tags"].get("ref") if not sg["tags"].get("service") and not _verb_ohne_usage(sg) else None
# Stück eines Spurwechsels: kein Hauptgleis mit Linie, keine Gleisnummer; service nur siding/crossover (Saalsporthalle:
# zwei Spurwechsel als service=siding in je zwei Stücken lagen auf einer Zwischenebene und hoben Gl. 2 eine Ebene an)
_dsw_ok = lambda x: (not _lr(x) and x["tags"].get("service") in (None, "siding", "crossover")
                     and not x["tags"].get("railway:track_ref"))
for sg in ([] if _HAND_KN else segs):                        # nicht neben Handlinien (feste Ebenen)
    if id(sg) in _gesehen or not _dsw_ok(sg) or not sg["flat"]: continue
    lauf, enden = [sg], []
    for e_ in (0, -1):
        cur, n_ = sg, sg["nodes"][e_]
        while True:
            o_ = [x for x in _an[n_] if x is not cur]
            if len(o_) == 3 and all(_dsw_ok(x) for x in o_):      # Mitte eines doppelten Spurwechsels: geradeaus weiter (Baden Ost)
                o_ = [min(o_, key=lambda x: abs(_steig(x) - _steig(cur)))]
            if len(o_) == 1 and _dsw_ok(o_[0]):
                cur = o_[0]; lauf.append(cur); n_ = cur["nodes"][-1] if cur["nodes"][0] == n_ else cur["nodes"][0]
                if len(lauf) > 6: break
                continue
            # auch zwischen durchgehenden Bahnhofsgleisen zweier Linien, eines davon als «siding» erfasst (Turgi, Gl. 1 Linie 702 – Gl. 2 Linie 710)
            _dg = o_ if len(o_) == 2 and all(x["tags"].get("ref") for x in o_) else []
            enden.append((n_, [x for x in o_ if _lr(x)] or _dg, _dg)); break
    for x in lauf: _gesehen.add(id(x))
    if len(enden) != 2 or not all(e[1] for e in enden): continue
    r0 = {_lr(x) for x in enden[0][1]}; r1 = {_lr(x) for x in enden[1][1]}
    _bhf = (len(lauf) > 1 and all(e[2] for e in enden)
            and not {x["tags"]["ref"] for x in enden[0][2]} & {x["tags"]["ref"] for x in enden[1][2]})
    if not (r0 & r1 - {None}) and not _bhf: continue
    L_ = sum(x["s1"] - x["s0"] for x in lauf); dd_ = abs(SD[enden[0][0]][1] - SD[enden[1][0]][1])
    # andere Spur am anderen Ende: am einen Endknoten liegt die Partnerspur (gleiche Linie, 2,5–6,5 m) auf der einen
    # Seite, am anderen Endknoten auf der anderen – der Lauf wechselt von einer Spur der Doppelspur auf die andere
    def _partner(n_, r_):
        s_, d_ = SD[n_]; out = []
        for x in segs:
            if _lr(x) not in r_ or n_ in (x["nodes"][0], x["nodes"][-1]) or not (x["s0"] - 15 <= s_ <= x["s1"] + 15): continue
            dx_ = float(np.interp(s_, x["p"][:, 0], x["p"][:, 1])) - d_
            if 2.5 <= abs(dx_) <= 12: out.append(np.sign(dx_))
        return set(out)
    _p0, _p1 = _partner(enden[0][0], r0 & r1), _partner(enden[1][0], r0 & r1)
    _quer = 4.0 if (len(_p0) == 1 and len(_p1) == 1 and _p0 != _p1) or (_bhf and 2.5 <= dd_ <= 12) else 0.0
    # ein Stück ohne jede Angabe (ref, usage, service) zählt nur, wenn es sichtbar die Seite wechselt (Basel 1329759711: 1 m)
    if dd_ < 2.0 and not any(x["tags"].get("ref") or x["tags"].get("usage") or x["tags"].get("service") for x in lauf): continue
    if L_ < DSW_M and _quer and any(x["flat"] for x in lauf):
        for x in lauf: x["flat"] = False

# Interne Gleisnummer am Perron (23.12.2026, T0 «Perrons», Auvernier 801–803, Colombier 701–703, Cornaux A1/A2): OSM trägt am
# Gleis die interne Nummer (dreistellig oder mit Buchstabe), am Perron daneben die Nummer für Reisende. Nennt ein Perron eine
# Nummer, die kein Gleis hat, und liegt an seiner Kante (≤ 4 m) ein Gleis, dessen interne Nummer auf diese Zahl endet, trägt
# das Gleis im ganzen Plan die Nummer des Perrons. Ein Nebengleis mit derselben Nummer zählt nicht (Cornaux: Rangiergleis «1»).
# REGELN 1.20; gilt für alle Pläne, kein Schalter.
_hat = {sg["ref"] for sg in segs if sg["ref"] and sg["pax"]}
for _pl in PLAT:
    for _r in [x.strip() for x in re.split(r"[;,/]", _pl["tags"].get("ref", "")) if x.strip()]:
        if not _r.isdigit() or _r in _hat: continue
        _q = np.array([xy(g) for g in _pl["geometry"]], dtype=float)
        _k = sorted((min(_seg_dist(q, np.array([P[n] for n in sg["nodes"]], dtype=float)) for q in _q), sg["ref"]) for sg in segs
                    if sg["pax"] and re.fullmatch(r"(?:[A-Z]|[1-9](?=\d\d$))0*" + _r, sg["ref"] or ""))
        if not _k or _k[0][0] > 4: continue
        for sg in segs:
            if sg["ref"] == _k[0][1]: sg["ref"] = _r
        _hat.add(_r); print("Gleisnummer vom Perron (REGELN 1.20, intern):", _k[0][1], "->", _r)

# ebenso, wenn der Perron genau eine Nummer nennt und das Streckengleis an seiner Kante eine beliebige interne trägt (Montreux
# Gl. 1 = 214); nur in Bahnhöfen mit mehreren Perronnummern (Halt mit einem Gleis bleibt ohne Nummer)
_alle_nr = {x.strip() for e in PLAT for x in re.split(r"[;,/]", e["tags"].get("ref", "")) if x.strip().isdigit()}
for _pl in PLAT:
    _r = _pl["tags"].get("ref", "").strip()
    if not _r.isdigit() or _r in _hat or len(_alle_nr) < 2: continue
    _q = np.array([xy(g) for g in _pl["geometry"]], dtype=float)
    _k = sorted(((min(_seg_dist(q, np.array([P[n] for n in sg["nodes"]], dtype=float)) for q in _q), sg["ref"]) for sg in segs
                 if sg["pax"] and not sg["tags"].get("service")), key=lambda x: x[0])
    if not _k or _k[0][0] > 4 or not re.fullmatch(r"\d{3}|[A-Z]\d+", _k[0][1] or ""): continue
    for sg in segs:
        if sg["ref"] == _k[0][1]: sg["ref"] = _r
    _hat.add(_r); print("Gleisnummer vom Perron (REGELN 1.20, intern):", _k[0][1], "->", _r)

# Zwei Gleise mit derselben Nummer in OSM (Pin t24i, 22.12.2026, Ringlikon: beide railway:track_ref=1, Perrons «1» und «2»):
# trägt der Perron «2» eine Nummer, die kein Gleis hat, und liegt sein nächstes Gleis neben einem zweiten Gleis mit derselben
# Nummer, das näher am Perron dieser Nummer liegt, bekommt es die Nummer seines Perrons – der ganze Strang bis zur nächsten
# Weiche. REGELN 1.20; gilt für alle Pläne, kein Schalter.
_hat = {sg["ref"] for sg in segs if sg["ref"]}
_p1 = [(e, [x.strip() for x in re.split(r"[;,/]", e["tags"].get("ref", "")) if x.strip()]) for e in PLAT]
_p1 = [(np.array([xy(g) for g in e["geometry"]], dtype=float), r_[0]) for e, r_ in _p1 if len(r_) == 1 and r_[0].isdigit()]
_pab = lambda q_, sg: min(_seg_dist(q, np.array([P[n] for n in sg["nodes"]], dtype=float)) for q in q_)
for _q, _r in _p1:
    if _r in _hat: continue
    _k = sorted(((_pab(_q, sg), i_) for i_, sg in enumerate(segs)), key=lambda x: x[0])
    if not _k or _k[0][0] >= 12: continue
    _g0 = segs[_k[0][1]]; _alt = _g0["ref"]
    if not _alt or _g0["tags"].get("service"): continue
    _strang, _rand = {id(_g0)}, [_g0["nodes"][0], _g0["nodes"][-1]]
    while _rand:
        n_ = _rand.pop(); _nb = [sg for sg in segs if n_ in (sg["nodes"][0], sg["nodes"][-1])]
        if len(_nb) != 2: continue
        for sg in _nb:
            if id(sg) not in _strang and sg["ref"] in (_alt, None):
                _strang.add(id(sg)); _rand += [sg["nodes"][0], sg["nodes"][-1]]
    _andere = [sg for sg in segs if sg["ref"] == _alt and id(sg) not in _strang]
    _pa = [q_ for q_, r_ in _p1 if r_ == _alt]
    if not _andere or not _pa: continue
    if min(_pab(q_, sg) for q_ in _pa for sg in _andere) >= min(_pab(q_, sg) for q_ in _pa for sg in segs if id(sg) in _strang): continue
    for sg in segs:
        if id(sg) in _strang and sg["ref"] == _alt: sg["ref"] = _r
    _hat.add(_r); print("Gleisnummer vom Perron (REGELN 1.20):", _alt, "->", _r)

# Perron mit genau einer Nummer, daneben ein Gleis ohne railway:track_ref (29.10.2026, Susch: Gl. 2 = service=yard ohne
# Nummer am Perron «2»): das nächste Gleis ohne Nummer bis 12 m bekommt die Nummer und ist Perrongleis. Gibt es im Plan
# schon ein Gleis mit dieser Nummer, bleibt alles, wie es ist. cfg «perron_nummer»: false schaltet ab.
_HALT21 = []              # (Way am Haltepunkt, Nummer, Way, der sie bisher trug)
if CFG.get("perron_nummer", True):
    _hat = {sg["ref"] for sg in segs if sg["ref"]}
    for _pl in PLAT:
        _rs = [x.strip() for x in re.split(r"[;,/]", _pl["tags"].get("ref", "")) if x.strip()]
        if len(_rs) != 1 or _rs[0] in _hat or not _rs[0].isdigit(): continue
        _pp_ = np.array([xy(g) for g in _pl["geometry"]], dtype=float)
        _kand = []
        for sg in segs:
            # nur Gleise ohne service-Tag (6.11.2026, Caux: Perron «1» liegt nur an Abstellgleisen, der Stumpen aus Gl. 2
            # Richtung Rochers-de-Naye wurde dadurch fett – D. Eckenstein: Nebengleis, dünn). Susch Gl. 2 (Anlass) hat keinen.
            if sg["ref"] or sg["tags"].get("service"): continue
            _pts = np.array([P[n] for n in sg["nodes"]], dtype=float)
            _d = min(_seg_dist(q, _pts) for q in _pp_)
            if _d < 12: _kand.append((_d, sg["way"]))
        # OSM-Haltepunkt mit dieser Nummer auf einem Nebengleis am Perron: dort hält der Zug (Saas Gl. 1, Pin akpj; Lavin, Zernez, 1.1.2027).
        # Wirkt wie _neu21 erst beim Zeichnen (Dicke, Nummer), die Ebenen bleiben (Untervaz-Trimmis Gl. 5)
        _kh = [sg["way"] for sg in segs if not sg["ref"] and sg["tags"].get("service") == "siding" and sg["way"] not in OVR.get("kein_pax", []) and sg["way"] in _HALT_NR.get(_rs[0], ())
               and min(_seg_dist(q, np.array([P[n] for n in sg["nodes"]], dtype=float)) for q in _pp_) < 12]
        if _kh: _HALT21.append((_kh[0], _rs[0], min(_kand)[1] if _kand else None))
        if not _kand: continue
        _w = min(_kand)[1]
        for sg in segs:
            if sg["way"] == _w and not sg["ref"]: sg["ref"] = _rs[0]; sg["pax"] = True
        _hat.add(_rs[0])
        if ARGS.dbg: print("PERRON-NUMMER", _rs[0], "->", _w)

# Regel 43 (opt-in r43): Verbindungen zwischen zwei Personengleisen sind Fahrwege des Personenverkehrs (dunkelgrün),
# auch wenn OSM sie als service=crossover führt (D. Eckenstein: Perrongleise müssen in Dunkelgrün erreichbar sein)
if RU.get("r43", False):
    _dg = [sg for sg in segs if not sg["flat"] and not sg["pax"] and sg["tags"].get("service") in (None, "crossover", "siding")
           and sg["way"] not in OVR.get("kein_pax", [])
           and not (CFG.get("gueter_schwarz", True) and sg["tags"].get("railway:traffic_mode") == "freight")]   # REGELN 1.21      # expliziter Override «kein_pax» gewinnt (Neuchâtel Ost 26.10.)
    _par = {id(x): id(x) for x in _dg}
    def _f43(a):
        while _par[a] != a: a = _par[a]
        return a
    _byn = collections.defaultdict(list)
    for x in _dg: _byn[x["nodes"][0]].append(x); _byn[x["nodes"][-1]].append(x)
    for n_, xs_ in _byn.items():
        for x in xs_[1:]: _par[_f43(id(x))] = _f43(id(xs_[0]))
    _flat_at = collections.defaultdict(list)
    for x in segs:
        if x["flat"]: _flat_at[x["nodes"][0]].append(x); _flat_at[x["nodes"][-1]].append(x)
    _comp = collections.defaultdict(list)
    for x in _dg: _comp[_f43(id(x))].append(x)
    for xs_ in _comp.values():
        ends = [n_ for x in xs_ for n_ in (x["nodes"][0], x["nodes"][-1]) if _flat_at[n_]]
        if len(set(ends)) >= 2 and all(any(f["pax"] for f in _flat_at[n_]) for n_ in ends):
            for x in xs_: x["pax"] = True
# Lücke im Perrongleis (26.10.2026, Solothurn Gleis 3: OSM teilt das Gleis, Mittelstücke ohne/mit falscher track_ref):
# gerade Stücke ohne Personenverkehr zwischen zwei Personengleis-Stücken derselben Gleisnummer, zusammen höchstens
# cfg «pax_luecke_m» (Standard 400 m), werden Personengleis. cfg «pax_luecke_m»: 0 schaltet die Regel ab.
_PLM = CFG.get("pax_luecke_m", 400)
if _PLM:
    _np = [sg for sg in segs if sg["flat"] and not sg["pax"] and sg["way"] not in OVR.get("kein_pax", [])
           and sg["tags"].get("service") not in ("yard",)]
    _pp = collections.defaultdict(set); _ppf = collections.defaultdict(set)    # Personengleis-Stücke (alle / gerade)
    for x in segs:
        if x["pax"] and x["ref"]:
            _pp[x["nodes"][0]].add(x["ref"]); _pp[x["nodes"][-1]].add(x["ref"])
            if x["flat"]: _ppf[x["nodes"][0]].add(x["ref"]); _ppf[x["nodes"][-1]].add(x["ref"])
    _pa = {id(x): id(x) for x in _np}
    def _fpl(a):
        while _pa[a] != a: a = _pa[a]
        return a
    _bn = collections.defaultdict(list)
    for x in _np: _bn[x["nodes"][0]].append(x); _bn[x["nodes"][-1]].append(x)
    for n_, xs_ in _bn.items():
        if _ppf[n_]: continue             # am geraden Personengleis endet die Lücke
        if len(xs_) == 2: _pa[_fpl(id(xs_[1]))] = _fpl(id(xs_[0]))
        elif len(xs_) > 2 and n_ in SD:   # an einer Weiche: das geradeste Stück auf jeder Seite ist die Fortsetzung
            _l = [x for x in xs_ if x["nodes"][-1] == n_]; _r = [x for x in xs_ if x["nodes"][0] == n_]
            if _l and _r:
                a_ = min(_l, key=lambda x: abs(x.get("slope", 0))); b_ = min(_r, key=lambda x: abs(x.get("slope", 0)))
                _pa[_fpl(id(b_))] = _fpl(id(a_))
    _cp = collections.defaultdict(list)
    for x in _np: _cp[_fpl(id(x))].append(x)
    for xs_ in _cp.values():
        _adj = collections.defaultdict(list)
        for x in xs_: _adj[x["nodes"][0]].append(x); _adj[x["nodes"][-1]].append(x)
        ends = [n_ for n_ in _adj if _pp[n_]]
        _rc = collections.Counter(r_ for n_ in ends for r_ in _pp[n_])
        for R_ in [r_ for r_, c_ in _rc.items() if c_ >= 2]:
            e_ = [n_ for n_ in ends if R_ in _pp[n_]]
            # Weg zwischen den ersten zwei Enden mit dieser Gleisnummer (Breitensuche im Lückenstück)
            prev = {e_[0]: None}; q_ = [e_[0]]
            while q_:
                n_ = q_.pop(0)
                if n_ == e_[1]: break
                for x in _adj[n_]:
                    if x["ref"] and x["ref"] != R_: continue      # nicht über ein Gleis mit eigener anderer Nummer (Klosters: Gl. 4 als «Lücke» in Gl. 3)
                    m_ = x["nodes"][-1] if x["nodes"][0] == n_ else x["nodes"][0]
                    if m_ not in prev and (m_ == e_[1] or not _ppf[m_]): prev[m_] = (n_, x); q_.append(m_)
            if e_[1] not in prev: continue
            weg = []; n_ = e_[1]
            while prev[n_]: n_, x = prev[n_]; weg.append(x)
            if sum(x["s1"] - x["s0"] for x in weg) > _PLM: continue
            for x in weg: x["pax"] = True; x["ref"] = x["ref"] or R_
            if ARGS.dbg: print("PAXLUECKE", R_, [x["way"] for x in weg])
# REGELN 1.21 (24.12.2026, Pins 70oo/hfit Aarau Gl. 1/6, cefp/obvq Solothurn Gl. 6/3: «fett, aber gar nicht fett angebunden,
# müsste beidseitig sein»): ein Perrongleis ist auf beiden Seiten über den kürzesten Fahrweg dick mit dem nächsten
# Personengleis verbunden, auch wenn OSM die Stücke dazwischen als siding/crossover führt. Nur vorwärts (ohne Richtungswechsel),
# nie über yard/spur (Abstellanlage) oder Güterverkehr; gibt es auf einer Seite keinen solchen Weg, bleibt sie dünn.
# Wirkt erst beim Zeichnen (Abschnitt 5, nur Dicke/Farbe): Ebenen und Reihenfolge der Gleise bleiben, wie sie sind.
# Ist das Perrongleis selbst als yard erfasst (Estavayer-le-Lac Gl. 2, Pin 2q1a 1.1.2027), führt auch sein Weg zur Strecke über yard.
_f21 = lambda sg, yard=False: (sg["pax"] or (sg["tags"].get("service") in ((None, "siding", "crossover", "yard") if yard else (None, "siding", "crossover")) and sg["way"] not in OVR.get("kein_pax", [])
                                 and sg["tags"].get("railway:traffic_mode") != "freight"))
_an21 = collections.defaultdict(list)
for sg in segs: _an21[sg["nodes"][0]].append(sg); _an21[sg["nodes"][-1]].append(sg)
_neu21 = {}
_h21 = [(sg, nr_, sg["pax"]) for w_, nr_, _ in _HALT21 for sg in segs if sg["way"] == w_]
for sg, nr_, _ in _h21: sg["pax"], sg["ref"] = True, nr_
for sg in segs:
    # Streckengleis (ohne service), das an einer Weiche nur dünn weitergeht: ebenso (Pins fuyq Sagliains 910, nycu Zweisimmen Gl. 805)
    _yd = sg["tags"].get("service") == "yard" and bool(sg["ref"])
    if not (sg["pax"] and (sg["tags"].get("service") == "siding" and sg["ref"] or _yd or not sg["tags"].get("service"))): continue
    for e_ in (0, -1):
        n0 = sg["nodes"][e_]; r_ = -1 if e_ == 0 else 1
        # dort geht es schon dick weiter – nur nach vorn: zwei Perrongleise, die sich an der Weiche treffen (Biel 6/7, 25.12.2026,
        # Pin zcmv), führen nicht ineinander weiter (Richtungswechsel), beide brauchen die Anbindung dahinter
        if n0 not in SD or any(x is not sg and x["pax"] and (SD.get(x["nodes"][0] if x["nodes"][-1] == n0 else x["nodes"][-1], SD[n0])[0] - SD[n0][0]) * r_ >= 0
                               for x in _an21[n0]): continue
        if sg["cut0" if e_ == 0 else "cut1"] or any(w_["id"] != sg["way"] and n0 in w_["nodes"] and not w_["tags"].get("service") for w_ in ways.values()): continue     # läuft am Planrand weiter
        hq_ = [(0.0, 0, n0, ())]; ges_ = set(); z_ = 0
        while hq_:
            L_, _, n_, weg_ = heapq.heappop(hq_)
            if n_ in ges_: continue
            ges_.add(n_)
            if weg_ and any(x["pax"] and x is not sg and (SD[x["nodes"][0] if x["nodes"][-1] == n_ else x["nodes"][-1]][0] - SD[n_][0]) * r_ > 0
                            or x["pax"] and x is not sg and x["cut0" if x["nodes"][0] == n_ else "cut1"]      # Weiche am Planrand, das Streckengleis läuft draussen weiter (Saas Ost)
                            for x in _an21[n_] if x["nodes"][0] in SD and x["nodes"][-1] in SD):
                for x in weg_: _neu21[id(x)] = x
                if ARGS.dbg: print("PERRONGLEIS DICK", sg["ref"], [x["way"] for x in weg_])
                break
            for x in _an21[n_]:
                m_ = x["nodes"][0] if x["nodes"][-1] == n_ else x["nodes"][-1]
                if x["pax"] or not _f21(x, _yd) or m_ not in SD or (SD[m_][0] - SD[n_][0]) * r_ <= 0: continue
                z_ += 1; heapq.heappush(hq_, (L_ + x["s1"] - x["s0"], z_, m_, weg_ + (x,)))
for sg, nr_, p_ in _h21:
    sg["pax"], sg["ref"] = p_, None; _neu21[id(sg)] = sg
# Kurzes gerades Mittelstück einer Verbindung (beidseitig nur Verbindungsstücke, keine Abzweige)
_inc = collections.defaultdict(list)
for sg in segs:
    _inc[sg["nodes"][0]].append(sg); _inc[sg["nodes"][-1]].append(sg)
for sg in segs:
    if not RU["r14a"] or not sg["flat"] or sg["s1"] - sg["s0"] > CFG.get("r14a_m", 400 if CFG.get("fahrwege") else 50) or sg["ref"]: continue     # r14a_m: weniger Zwischengeraden (Neuchâtel 17.10.)
    nb = [x for n in (sg["nodes"][0], sg["nodes"][-1]) for x in _inc[n] if x is not sg]
    if len(nb) == 2 and all(not x["flat"] for x in nb) and all(len(_inc[n]) == 2 for n in (sg["nodes"][0], sg["nodes"][-1])):
        sg["flat"] = False

# REGELN 2.2 (20.11.2026, Hinweis Selnau j9ou, Daniel: «die zwei Gleise dort sollten parallel sein»): ein Gleiswechsel, den OSM
# in mehrere Ways ohne Weiche dazwischen teilt (Selnau: zwei Ways zu je ~1,4 m Seitenwechsel), ist als Ganzes eine Verbindung,
# kein eigenes Gleis – sonst bekommt das Mittelstück eine eigene Ebene und drückt die beiden Streckengleise auseinander.
# Bedingung: Kette aus ≥ 2 Stücken über Knoten ohne Abzweig, beide Enden an Weichen, ohne Personenverkehr/Gleisnummer,
# beide Weichen an Streckengleisen mit Personenverkehr, zusammen < cfg «r34k_max_m» (150 m) lang, Seitenwechsel 1,5–6,5 m, kein langes paralleles Stück. cfg «r34_kette» (Standard an).
if CFG.get("r34_kette", True):           # an seit K0c (24.11.2026): Selnau HT5 erledigt durch V4e-Messung; Giesshübel GS +1 bewusst (Mittelgleis aus dem Achsknick, T-SZU2)
    _deg34 = collections.Counter(n for sg in segs for n in (sg["nodes"][0], sg["nodes"][-1]))
    _an34 = collections.defaultdict(list)
    for sg in segs: _an34[sg["nodes"][0]].append(sg); _an34[sg["nodes"][-1]].append(sg)
    _ges34 = set()
    for sg in segs:
        if id(sg) in _ges34 or sg["pax"] or sg["ref"] or sg["tags"].get("railway:track_ref"): continue
        kette = [sg]; offen = True
        for e_ in (0, -1):                                   # in beide Richtungen über Knoten ohne Abzweig verlängern
            cur, n_ = sg, sg["nodes"][e_]
            while _deg34[n_] == 2 and len(kette) < 6:
                nxt = [x for x in _an34[n_] if x is not cur]
                if not nxt or nxt[0] in kette: break
                cur = nxt[0]; kette.append(cur); n_ = cur["nodes"][0] if cur["nodes"][-1] == n_ else cur["nodes"][-1]
            if _deg34[n_] < 3: offen = False                 # Ende ohne Weiche (Gleisende, Planrand)
            # nur zwischen zwei Streckengleisen (REGELN 2.2): an der Weiche läuft ein Gleis mit Personenverkehr durch
            elif not any(x["pax"] for x in _an34[n_] if x is not cur): offen = False
        for x in kette: _ges34.add(id(x))
        if not offen or len(kette) < 2 or not any(x["flat"] for x in kette): continue
        if any(x["pax"] or x["ref"] or x["tags"].get("railway:track_ref") or x.get("cut0") or x.get("cut1") for x in kette): continue
        P_ = np.concatenate([x["p"] for x in sorted(kette, key=lambda x: x["s0"])])
        P_ = P_[np.argsort(P_[:, 0], kind="stable")]
        L_ = P_[-1, 0] - P_[0, 0]; dd_ = abs(P_[-1, 1] - P_[0, 1])
        if L_ < CFG.get("r34k_max_m", 150) and 1.5 < dd_ < 6.5 and _par_run(P_) < 0.35 * L_:
            for x in kette: x["flat"] = False
            if ARGS.dbg: print("R34k", [x["way"] for x in kette], round(L_), round(dd_, 1))

# Regel 33b (3.11.2026, Hinweis Klosters Platz → Selfranga: «kurze Zwischengerade beim Tunnelportal»): ein
# Streckengleis, das nach der letzten Weiche ohne weitere Abzweigung aus dem Plan läuft, bleibt auf seiner Ebene, auch
# wenn es real schon in der Kurve liegt (sonst Schräge und kurzes Gerades am Planrand). Nicht bei seitlichem Abgang
# (Ende weit neben der Achse). cfg «abgang_gerade_m» (Standard 150 m Länge bis zum Rand, 0 = aus).
if CFG.get("abgang_gerade_m", 150):
    _deg33 = collections.Counter(n for sg in segs for n in (sg["nodes"][0], sg["nodes"][-1]))
    _an33 = collections.defaultdict(list)
    for sg in segs: _an33[sg["nodes"][0]].append(sg); _an33[sg["nodes"][-1]].append(sg)
    for sg in segs:
        if sg["tags"].get("service") or not sg["pax"]: continue
        for e_ in (0, 1):
            if not sg.get("cut%d" % e_): continue
            n_end = sg["nodes"][-1 if e_ else 0]
            if abs(SD[n_end][1]) > d_lim_at(SD[n_end][0]) - 25: continue          # seitlicher Abgang
            kette, cur, n_ = [sg], sg, sg["nodes"][0 if e_ else -1]
            while _deg33[n_] == 2:                                               # zurück bis zur letzten Weiche
                nxt = [x for x in _an33[n_] if x is not cur]
                if not nxt or nxt[0]["tags"].get("service"): break
                cur = nxt[0]; kette.append(cur); n_ = cur["nodes"][0] if cur["nodes"][-1] == n_ else cur["nodes"][-1]
            if sum(x["s1"] - x["s0"] for x in kette) > CFG.get("abgang_gerade_m", 150): continue
            if all(x["flat"] for x in kette): continue
            if not any(x["flat"] for x in _an33[n_] if x not in kette): continue  # an der Weiche läuft ein gerades Gleis weiter
            # 6.11.2026 (Regression Olten seit 3.11.: unterbrochene Gleise, Gleis verdoppelt). R33b stellt nur ein Gleis gerade,
            # das am Planrand nicht Teil eines parallelen Bündels ist (Grundsatz «parallel bleibt parallel»). Nicht gerade
            # stellen, wenn ein anderes Gleis im Doppelspurabstand (cfg «abgang_gerade_nachbar_m», Standard 8 m) daneben
            #   a) selbst schräg bleibt (Olten Richtung Aarau: Linie 531 3,6 m daneben in der Kurve), oder
            #   b) auf beiden Seiten liegt – das Gleis liegt mitten im Bündel (Olten Richtung Basel: 2,7 m und 4,4 m).
            # Weiter erlaubt: Klosters Platz → Sagliains (Linie 915 13 m daneben) und Klosters Selfranga (ein gerades
            # Nachbargleis 3,9 m auf einer Seite) – die beiden Anlässe von R33b.
            _nb33 = CFG.get("abgang_gerade_nachbar_m", 8); _seiten33 = set(); _schraeg33 = False
            for o in segs:
                for e2 in (0, 1):
                    if o is sg or o in kette or not o.get("cut%d" % e2): continue
                    ne_ = o["nodes"][-1 if e2 else 0]
                    dd_ = SD[ne_][1] - SD[n_end][1]
                    if abs(SD[ne_][0] - SD[n_end][0]) >= 60 or abs(dd_) >= _nb33: continue
                    _seiten33.add(dd_ > 0)
                    if not o["flat"]: _schraeg33 = True
            if _schraeg33 or len(_seiten33) == 2:
                if ARGS.dbg: print("R33b im Bündel, bleibt", [x["way"] for x in kette], "schräger Nachbar" if _schraeg33 else "beidseitig")
                continue
            for x in kette: x["flat"] = True
            if ARGS.dbg: print("R33b", [x["way"] for x in kette])
# ------------------------------------------------------ 3. Ketten
parent = list(range(len(segs)))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
at = collections.defaultdict(lambda: ([], []))   # node -> (segs links endend, segs rechts beginnend)
for sg in segs:
    at[sg["nodes"][-1]][0].append(sg); at[sg["nodes"][0]][1].append(sg)
def d_an(sg, n):          # Querlage des Stücks in der Nähe des Knotens n (gleicher Abstand längs für alle Äste, 8 m)
    p = sg["p"][np.argsort(sg["p"][:, 0])]; s_ = SD[n][0]
    return float(np.interp(s_ + (8 if p[-1, 0] - s_ > s_ - p[0, 0] else -8), p[:, 0], p[:, 1]))
def dir_at(sg, end):
    p = sg["p"]
    q = p[-min(len(p), 3):] if end else p[:min(len(p), 3)]
    return (q[-1, 1] - q[0, 1]) / max(q[-1, 0] - q[0, 0], 1e-3)
# Fahrwege (27.10.2026, «Code besser machen» Schritt 2; cfg «fahrwege», vorerst opt-in): bevor Ketten gebildet werden,
# wird bestimmt, welches Streckengleis am linken Rand über welche Gleise zu welchem Streckengleis am rechten Rand führt.
# Das geradeste Paar ist der Anker; die übrigen Randgleise werden von dort nach ihrer Lage gepaart (das zweitoberste links
# zum zweitobersten rechts usw.). Ein Randgleis ohne Partner (z. B. eine dritte Strecke) bleibt ein Abzweig.
# An jeder Weiche auf einem Fahrweg verbindet die Kettenbildung dann die Äste des Fahrwegs, nicht den geradesten Ast.
FW_PAARE = set(); FAHRWEGE = []
if CFG.get("fahrwege", os.environ.get("SPUR_FAHRWEGE") == "1"):
    CFG["fahrwege"] = True
    import heapq
    _main = lambda sg: sg["flat"] and not sg["tags"].get("service")
    _lo = [sg for sg in segs if _main(sg) and sg["pax"] and sg["cut0"] and sg["s0"] <= CFG["s_min"] + 60]
    _hi = [sg for sg in segs if _main(sg) and sg["pax"] and sg["cut1"] and sg["s1"] >= CFG["s_max"] - 60]
    _by_id = {sg["id"]: sg for sg in segs}
    def _kost(a, b):
        return abs(dir_at(a, 1) - dir_at(b, 0)) + (0 if a["way"] == b["way"] else 0.06) + (0 if b["pax"] else 0.5) + (0.3 if b["tags"].get("service") else 0)
    def _wege(start):                      # Dijkstra über gerade Stücke nach rechts
        dist = {start["id"]: 0.0}; prev = {}; hq = [(0.0, start["id"])]
        while hq:
            d_, i_ = heapq.heappop(hq)
            if d_ > dist.get(i_, 1e9): continue
            a = _by_id[i_]
            for b in at[a["nodes"][-1]][1]:
                if not b["flat"]: continue
                nd = d_ + _kost(a, b)
                if nd < dist.get(b["id"], 1e9): dist[b["id"]] = nd; prev[b["id"]] = i_; heapq.heappush(hq, (nd, b["id"]))
        return dist, prev
    _W = {a["id"]: _wege(a) for a in _lo}
    _dl = lambda sg, end: float(sg["p"][0 if end == 0 else -1][1])
    _los = sorted(_lo, key=lambda sg: -_dl(sg, 0)); _his = sorted(_hi, key=lambda sg: -_dl(sg, 1))
    _kand = [(_W[a["id"]][0][b["id"]], i, j) for i, a in enumerate(_los) for j, b in enumerate(_his) if b["id"] in _W[a["id"]][0]]
    if _kand:
        _, i0, j0 = min(_kand)
        for i, a in enumerate(_los):
            j = j0 + (i - i0)
            if not 0 <= j < len(_his) or _his[j]["id"] not in _W[a["id"]][0]: continue
            prev = _W[a["id"]][1]; weg = [_his[j]["id"]]
            while weg[-1] != a["id"]: weg.append(prev[weg[-1]])
            weg.reverse(); FAHRWEGE.append(weg)
            for x, y in zip(weg, weg[1:]): FW_PAARE.add((x, y))
            if ARGS.dbg: print("FAHRWEG", _by_id[weg[0]]["way"], "->", _by_id[weg[-1]]["way"], [_by_id[x]["way"] for x in weg][:12])
    # Spurwechsel zwischen zwei Fahrwegen: ein gerades Stück, dessen beide Enden auf verschiedenen Fahrwegen liegen, ist
    # eine Verbindung (eine Schräge), kein eigenes Gleis auf einer Zwischenebene (Solothurn 1↔2, Regel F7)
    _fwk = collections.defaultdict(set)
    for k_, weg in enumerate(FAHRWEGE):
        for x in weg:
            for n_ in (_by_id[x]["nodes"][0], _by_id[x]["nodes"][-1]): _fwk[n_].add(k_)
    _fws = {x for weg in FAHRWEGE for x in weg}
    for sg in segs:
        if not sg["flat"] or sg["id"] in _fws or sg["ref"] or sg["s1"] - sg["s0"] > 400: continue
        a_, b_ = _fwk.get(sg["nodes"][0], set()), _fwk.get(sg["nodes"][-1], set())
        if a_ and b_ and not (a_ & b_):
            sg["flat"] = False
            if ARGS.dbg: print("FW-SPURWECHSEL", sg["way"], round(sg["s0"]), round(sg["s1"]))
# Perrongleis setzt sich gerade fort (29.10.2026, Klosters Gl. 1 und 3): zwei gerade Personengleis-Stücke, verbunden durch
# einen kurzen Bogen (< 120 m), sind ein Gleis, wenn beide dieselbe Gleisnummer tragen oder das eine ein Streckengleis ohne
# Nummer ist und geradeaus nur ein Nebengleis weiterläuft. Der Bogen wird Teil der Kette, das Gleis bleibt auf einer Ebene;
# das Nebengleis in der Flucht endet als Abzweig.
# cfg «perron_fortsetzung»: false schaltet ab.
if CFG.get("perron_fortsetzung", True):
    for A_ in [a for a in segs if a["flat"] and a["pax"]]:
        m0 = A_["nodes"][-1]
        if [x for x in at[m0][1] if x["flat"] and x["pax"]]: continue   # A läuft gerade in ein Personengleis weiter
        if not A_["ref"] and not [x for x in at[m0][1] if x["flat"]]: continue   # Streckengleis ohne Nummer: nur wenn geradeaus ein Nebengleis weiterläuft (Klosters Gl. 1)
        # Bogen nach rechts: Folge nicht gerader Personen-Stücke (an Weichen geteilt), zusammen < 120 m
        weg, n_, L_ = [], m0, 0.0
        while True:
            nx_ = [d for d in at[n_][1] if not d["flat"] and d["pax"] and (not d["ref"] or not A_["ref"] or d["ref"] == A_["ref"])]
            if len(nx_) != 1: break
            d = nx_[0]; L_ += d["s1"] - d["s0"]
            if L_ > 120: weg = []; break
            weg.append(d); n_ = d["nodes"][-1]
            _nur_neben = all(not y["pax"] for y in at[n_][0] if y["flat"])     # geradeaus kommt nur ein Nebengleis an
            Bn = [x for x in at[n_][1] if x["flat"] and x["pax"] and (x["ref"] == A_["ref"] if (A_["ref"] and x["ref"]) else
                                                                      (bool(x["ref"]) or bool(A_["ref"])) and (_nur_neben or not A_["ref"]))]
            if Bn: break
        else: Bn = []
        if not weg or not Bn: continue
        for d in weg: d["flat"] = True
        k_ = [A_] + weg + [Bn[0]]
        for x, y in zip(k_, k_[1:]): FW_PAARE.add((x["id"], y["id"]))
        if ARGS.dbg: print("PERRON-FORTSETZUNG Gl.", A_["ref"], [x["way"] for x in k_])
    # Dasselbe bis zum Abgang aus dem Plan (24.12.2026, Montreux Gl. 8 → Linie 121): zweigen unterwegs nur Nebengleise ab, bleibt das
    # nummerierte Perrongleis bis zum letzten Stück vor dem Planrand auf seiner Ebene, auch wenn diese Weichen es in kurze Stücke teilen.
    for sr_ in (1, 0):
        for A_ in [a for a in segs if a["flat"] and a["pax"] and a["ref"]]:
            weg, cur, L_, ok = [], A_, 0.0, False
            while True:
                n_ = cur["nodes"][-1 if sr_ else 0]
                nx_, zu_ = [x for x in at[n_][sr_] if x["pax"]], [x for x in at[n_][1 - sr_] if x["pax"]]
                if len(nx_) != 1 or len(zu_) != 1 or nx_[0]["flat"] or (nx_[0]["ref"] and nx_[0]["ref"] != A_["ref"]): break
                cur = nx_[0]; L_ += cur["s1"] - cur["s0"]
                if cur["cut1" if sr_ else "cut0"]: ok = True; break
                if L_ > 120: break
                weg.append(cur)
            if not ok or not weg: continue
            for d in weg: d["flat"] = True
            k_ = [A_] + weg if sr_ else ([A_] + weg)[::-1]
            for x, y in zip(k_, k_[1:]): FW_PAARE.add((x["id"], y["id"]))
            if ARGS.dbg: print("PERRON-FORTSETZUNG bis zum Abgang, Gl.", A_["ref"], [x["way"] for x in k_])
    # Eine Strecke, die im Plan an Nebengleisen beginnt oder endet (Chamby, Linie 114), bleibt bis zu dieser Weiche auf ihrer Ebene:
    # ihr letztes Stück gehört zum Streckengleis, auch wenn unterwegs ein Stumpen abzweigt (24.12.2026, Pin lotw).
    for sr_ in (1, 0):
        for A_ in [a for a in segs if a["flat"] and a["pax"] and a["tags"].get("ref") and not a["tags"].get("service")]:
            n_ = A_["nodes"][-1 if sr_ else 0]
            nx_, zu_ = [x for x in at[n_][sr_] if x["pax"]], [x for x in at[n_][1 - sr_] if x["pax"]]
            if len(nx_) != 1 or len(zu_) != 1 or nx_[0]["flat"] or nx_[0]["way"] != A_["way"] or nx_[0]["s1"] - nx_[0]["s0"] > 120: continue
            d = nx_[0]; e_ = d["nodes"][-1 if sr_ else 0]; an_ = [x for x in at[e_][0] + at[e_][1] if x is not d]
            if d["cut0"] or d["cut1"] or not an_ or any(x["pax"] for x in an_): continue
            d["flat"] = True; FW_PAARE.add((A_["id"], d["id"]) if sr_ else (d["id"], A_["id"]))
            if ARGS.dbg: print("STRECKE BEGINNT AN NEBENGLEISEN", d["way"])
# Stumpf-Fortsetzung (K0d 24.11.2026, Selnau HB-Ende, REGELN 1.8): ein Gleis, das ohne gezeichnete Weiche (Knoten mit
# genau zwei gezeichneten Stücken – eine OSM-Weiche mit nur stillgelegtem Abzweig zählt nicht) über einen Bogen in ein
# Stumpfgleis (Prellbock/Gleisende im Plan) weiterläuft, bleibt auf seiner Ebene: der Bogen wird Teil der Kette.
# Beidseitig (Stumpf rechts oder links). cfg «stumpf_fortsetzung»: false schaltet ab.
if CFG.get("stumpf_fortsetzung", True):
    _deg2 = lambda n_: len(at[n_][0]) + len(at[n_][1]) == 2 and len(at[n_][0]) == 1
    for _re in (True, False):
        _aus = (lambda x: x["nodes"][-1]) if _re else (lambda x: x["nodes"][0])
        _weiter = (lambda n_: at[n_][1]) if _re else (lambda n_: at[n_][0])
        _cut = (lambda x: x["cut1"]) if _re else (lambda x: x["cut0"])
        for A_ in [a for a in segs if a["flat"]]:
            n_ = _aus(A_); weg, L_, ok = [], 0.0, False
            while _deg2(n_):
                d = _weiter(n_)[0]
                if d["flat"]:
                    ok = bool(weg) and not _weiter(_aus(d)) and not _cut(d) and len(at[_aus(d)][0]) + len(at[_aus(d)][1]) == 1
                    if ok: weg.append(d)
                    break
                L_ += d["s1"] - d["s0"]
                if L_ > CFG.get("stumpf_fortsetzung_m", 150): break
                weg.append(d); n_ = _aus(d)
                if not _weiter(n_) and not _cut(d) and len(at[n_][0]) + len(at[n_][1]) == 1: ok = True; break
            if not ok: continue
            for d in weg: d["flat"] = True
            k_ = [A_] + weg if _re else ([A_] + weg)[::-1]
            for x, y in zip(k_, k_[1:]): FW_PAARE.add((x["id"], y["id"]))
            if ARGS.dbg: print("STUMPF-FORTSETZUNG", A_["way"], [x["way"] for x in weg])
# Randzone (4.11.2026, Vernex): ein Gleiswechsel (service=crossover) zwischen zwei verschiedenen Streckengleisen ist immer
# eine Schräge, auch wenn er in OSM kaum quer versetzt ist (die Streckengleise schwingen dort auseinander) - sonst wird er
# eigenes Gleis auf einer Zwischenebene und die Doppelspur tritt im doppelten Abstand aus. cfg «randzone».
if CFG.get("randzone", False):
    _st_w = collections.defaultdict(set)
    for sg in segs:
        if sg["pax"] and not sg["tags"].get("service"):
            for n_ in sg["nodes"]: _st_w[n_].add(sg["way"])
    for sg in segs:
        if not sg["flat"] or sg["tags"].get("service") != "crossover": continue
        wa, wb = _st_w.get(sg["nodes"][0], set()), _st_w.get(sg["nodes"][-1], set())
        if wa and wb and not (wa & wb):
            sg["flat"] = False
            if ARGS.dbg: print("RANDZONE Gleiswechsel", sg["way"])
# Schritt E (V2–V4, Montreux Westende): an einer automatisch erkannten DKW läuft die Linie ohne Durchschneidung in der Nähe
# als durchgehendes Gleis gerade weiter (Gl. 5/6), die andere ist die Schräge (sie kreuzt auch Mittelstück oder
# Durchschneidung). An einer Kreuzung verbinden Ketten nur Stücke derselben Linie (Gl. 7 läuft in den Ast von 7, nicht in
# den gekreuzten Ast zur Rochers-de-Naye); wechselt eine Linie über die Kreuzung die Ebene, wird ihr kürzeres Stück dort
# Schräge (Gl. 4 → 5 über X 6524). Nur mit cfg «dkw_auto».
X_LINIE = {}                 # Kreuzungs-/DKW-Knoten -> {way: Linie 0/1}
X_DURCH = {}                 # DKW-Knoten -> Index der durchgehenden Linie
if CFG.get("dkw_auto", False) and LINIEN_X:
    for X_, ls_ in LINIEN_X.items(): X_LINIE[X_] = {w_: k_ for k_, l_ in enumerate(ls_) for w_ in l_}
    _xw = collections.defaultdict(set)        # way -> Kreuzungen ohne DKW, durch die er läuft
    for X_, ls_ in LINIEN_X.items():
        if X_ in DKW_AUTO: continue
        for l_ in ls_:
            for w_ in l_: _xw[w_].add(X_)
    for X_ in DKW_AUTO:
        _hat = [any(_xw[w_] for w_ in l_) for l_ in LINIEN_X[X_]]
        if _hat.count(True) == 1: X_DURCH[X_] = _hat.index(False)
    for X_, k_ in X_DURCH.items():
        for b_ in at[X_][1] + at[X_][0]:
            b_["flat"] = X_LINIE[X_].get(b_["way"]) == k_ or (X_LINIE[X_].get(b_["way"]) is None and b_["flat"])
        _l = [a for a in at[X_][0] if X_LINIE[X_].get(a["way"]) == k_]; _r = [b for b in at[X_][1] if X_LINIE[X_].get(b["way"]) == k_]
        if len(_l) == 1 and len(_r) == 1: FW_PAARE.add((_l[0]["id"], _r[0]["id"]))
    for X_, ls_ in LINIEN_X.items():
        if X_ in DKW_AUTO: continue
        for k_ in range(len(ls_)):
            ab_ = [b_ for b_ in at[X_][0] + at[X_][1] if X_LINIE[X_].get(b_["way"]) == k_]
            if len(ab_) != 2 or not all(b_["flat"] for b_ in ab_): continue
            _o = [b_["nodes"][0] if b_["nodes"][-1] == X_ else b_["nodes"][-1] for b_ in ab_]
            if all(o_ in SD for o_ in _o) and abs(SD[_o[0]][1] - SD[_o[1]][1]) > 0.5 * CFG.get("lane_m", 4.5):
                min(ab_, key=lambda b_: b_["s1"] - b_["s0"])["flat"] = False     # Gl. 4 → 5 über X 6524
    if ARGS.dbg or os.environ.get("DKWDBG"): print("DKW_DURCH", X_DURCH)
# REGELN 2.4 (T0 Kreuzungen, 24.12.2026, Zweisimmen 1135425225, Hinweise b3j5/e068): an einer DKW laufen beide Linien gerade durch.
# Ist auf der einen Seite ein Ast Schräge, auf der anderen aber keiner, wird der gegenüberliegende Ast (liegt die Schräge rechts
# oben, der linke untere) ebenfalls Schräge – sonst treffen sich beide Linien auf einer Ebene und trennen sich erst dahinter, die
# DKW sieht aus wie zwei Weichen. Nur Hauptgleise, nur kurze Äste (≤ 60 m, dahinter läuft das Gleis auf seiner Ebene weiter), nicht neben Handlinien.
if not _HAND_KN:
    for n, (L, Rr) in at.items():
        if ntag.get(n, {}).get("railway:switch") != "double_slip" or n in X_LINIE or len(L) != 2 or len(Rr) != 2: continue
        if len({m_ for x in L + Rr for m_ in (x["nodes"][0], x["nodes"][-1])}) != 5: continue
        for seite, gegen, i_, j_ in ((Rr, L, -1, 0), (L, Rr, 0, -1)):
            dg_ = [x for x in seite if not x["flat"]]
            if len(dg_) != 1 or not all(x["flat"] for x in gegen): continue
            ge_ = next(x for x in seite if x is not dg_[0])
            hoch_ = SD[dg_[0]["nodes"][i_]][1] > SD[ge_["nodes"][i_]][1]          # Schräge liegt über dem geraden Ast
            ast_ = (min if hoch_ else max)(gegen, key=lambda x: d_an(x, n))
            if not (dg_[0]["pax"] and ast_["pax"]): continue                     # Nebengleise bleiben, wie sie sind
            if ast_["s1"] - ast_["s0"] > 60 or len(at[ast_["nodes"][j_]][0]) + len(at[ast_["nodes"][j_]][1]) != 2: continue
            ast_["flat"] = False
            print(f"REGELN 2.4 DKW {n}: Way {ast_['way']} setzt die Schräge {dg_[0]['way']} fort")
# REGELN 1.10 (26.12.2026, Biel Ost: 265 und Gl. B1 lagen nach der Unterquerung als lange Schräge weit über der 410): ein Streckengleis,
# das hinter einer Unterquerung der Achse (Tunnel, bis 250 m zurück ohne gerades Stück dazwischen) am Planrand schräg, aber eher längs als quer
# ausläuft, ist dort ein Gleis mit eigener Ebene. Kein Schalter.
def _unterquert(sg_, n_):
    weit_, da_ = [(n_, 0.0)], {sg_["id"]}
    while weit_:
        m_, l_ = weit_.pop()
        for x in at[m_][0] + at[m_][1] if m_ in at else []:
            if x["id"] in da_ or x["flat"] or not x["pax"] or l_ > 250: continue
            da_.add(x["id"])
            if x["tags"].get("tunnel") not in (None, "no") and min(x["p"][:, 1]) < 12 and max(x["p"][:, 1]) > -12: return True
            weit_.append((x["nodes"][-1 if x["nodes"][0] == m_ else 0], l_ + x["s1"] - x["s0"]))
    return False
for sg in ([] if _HAND_KN else segs):
    if sg["flat"] or not sg["pax"] or sg["tags"].get("service") or not 15 < sg["s1"] - sg["s0"] or sg["slope"] >= 0.5: continue
    for e_, frei_ in ((0, sg["s0"] - CFG["s_min"]), (1, CFG["s_max"] - sg["s1"])):
        if sg[f"cut{e_}"] and 0 <= frei_ < 15 and _unterquert(sg, sg["nodes"][0 if e_ else -1]):
            sg["flat"] = True; print("REGELN 1.10 Streckengleis läuft am Planrand längs aus:", sg["way"]); break
# REGELN 3.2 (RG4, Hendschiken 654): das am Planrand geschnittene Streckengleis ist ein Gleis mit eigener Ebene, auch wenn es dort gerade erst abzweigt
for sg in ([] if _HAND_KN else segs):
    if not sg["flat"] and any(n_ in RAND_GLEIS for n_ in (sg["nodes"][0], sg["nodes"][-1])): sg["flat"] = True
# REGELN 1.4 (25.12.2026, Pin p1wq Killwangen-Spreitenbach «nicht fahrweglogisch»): an einer Weiche zwischen Hauptgleisen entscheidet die
# Lage in OSM, welcher Ast gerade weiterläuft (Stamm) und welcher abzweigt. Ein Stück, das an beiden Enden Stamm ist, bleibt Gleis auf
# seiner Ebene, wenn es höchstens 1:28 zur Achse läuft (flacher als jede Weiche) und an keiner Kreuzung endet; ein Lauf, der an beiden
# Enden abzweigt, ist eine Verbindung und wird Schräge (bis 250 m). Nur Hauptgleise ohne service, nicht neben Handlinien.
_haupt = lambda x: x["pax"] and x["tags"].get("usage") == "main" and not x["tags"].get("service")
def _peil(n_, x, weit=30.0):                       # Richtung vom Knoten weg, über die ersten 30 m
    ns_ = x["nodes"] if x["nodes"][0] == n_ else x["nodes"][::-1]
    p0_, l_ = P[n_], 0.0
    for u_, v_ in zip(ns_, ns_[1:]):
        l_ += math.dist(P[u_], P[v_]); q_ = P[v_]
        if l_ >= weit: break
    return math.atan2(q_[1] - p0_[1], q_[0] - p0_[0])
STAMM = {}                                         # Weichenknoten -> (Stamm links, Stamm rechts, Abzweig)
for n, (L, Rr) in ({} if _HAND_KN else at).items():
    if sorted((len(L), len(Rr))) != [1, 2]: continue
    e_, zwei_ = (L[0], Rr) if len(L) == 1 else (Rr[0], L)
    if e_ in zwei_ or not _haupt(e_): continue
    ab_ = sorted(((abs(math.degrees(math.remainder(_peil(n, x) - _peil(n, e_) - math.pi, 2 * math.pi))), k_) for k_, x in enumerate(zwei_)))
    st_, dv_ = zwei_[ab_[0][1]], zwei_[ab_[1][1]]
    if ab_[1][0] - ab_[0][0] < 0.4 or ab_[0][0] > 3 or not _haupt(st_): continue
    STAMM[n] = (e_, st_, dv_) if len(L) == 1 else (st_, e_, dv_)
_en = lambda x: (x["nodes"][0], x["nodes"][-1])
def _weiter(n_, x):                               # Fortsetzung eines Laufs: ohne Weiche, oder derselbe Way gerade durch eine Kreuzung/DKW
    l_, r_ = at[n_]
    if len(l_) == len(r_) == 1: return r_[0]
    return next((y for y in r_ if y["way"] == x["way"]), None) if len(l_) == len(r_) == 2 else None
_neu_st = set()                                    # Weichen, an denen sich etwas ändert
for sg in segs:
    if _haupt(sg) and not sg["flat"] and sg["slope"] < 0.035 and any(n_ in STAMM for n_ in _en(sg)) \
            and not any(n_ in STAMM and sg is STAMM[n_][2] for n_ in _en(sg)) and all(len(at[n_][0]) * len(at[n_][1]) in (1, 2) for n_ in _en(sg)):
        sg["flat"] = True; _neu_st |= set(_en(sg)); print("REGELN 1.4 Stamm bleibt Gleis:", sg["way"])
    if not (_haupt(sg) and sg["nodes"][0] in STAMM and STAMM[sg["nodes"][0]][2] is sg): continue
    lauf_, n_ = [sg], sg["nodes"][-1]
    while n_ not in STAMM and (nx_ := _weiter(n_, lauf_[-1])) and _haupt(nx_) and nx_ not in lauf_:
        lauf_.append(nx_); n_ = nx_["nodes"][-1]
    if n_ in STAMM and STAMM[n_][2] is lauf_[-1] and sum(x["s1"] - x["s0"] for x in lauf_) <= 250 and any(x["flat"] for x in lauf_) \
            and not any(x["ref"] for x in lauf_):
        # RG4 (27.12.2026, Brugg Süd 648): ist der gerade Ast an beiden Enden in OSM ein Spurwechsel (crossover) und der Lauf ein Streckengleis
        # mit Liniennummer, ist der Lauf das Gleis und die geraden Äste sind die Verbindungen (doppelter Spurwechsel mit Mittelstück).
        _sw = lambda n_: any(y["tags"].get("_service") == "crossover" for y in STAMM[n_][:2])
        if _sw(sg["nodes"][0]) and _sw(n_) and all(x["tags"].get("ref") and not x["tags"].get("_service") for x in lauf_):
            for m_, x in ((sg["nodes"][0], lauf_[0]), (n_, lauf_[-1])):
                l_, r_, _ = STAMM[m_]; k_ = 0 if l_["tags"].get("_service") == "crossover" else 1
                sw_ = (l_, r_)[k_]; sw_["flat"] = False; STAMM[m_] = (x, r_, sw_) if k_ == 0 else (l_, x, sw_)
            for x in lauf_: x["flat"] = True
            _neu_st |= {sg["nodes"][0], n_}; print("REGELN 1.4 Gleis zwischen zwei Spurwechseln bleibt Gleis:", [x["way"] for x in lauf_]); continue
        for x in lauf_: x["flat"] = False
        _neu_st |= {sg["nodes"][0], n_}; print("REGELN 1.4 Verbindung wird Schräge:", [x["way"] for x in lauf_])
for n, (a_, b_, _) in STAMM.items():
    if n in _neu_st and a_["flat"] and b_["flat"]: FW_PAARE.add((a_["id"], b_["id"]))
for n, (L, Rr) in at.items():
    fl = [a for a in L if a["flat"]]; fr = [b for b in Rr if b["flat"]]
    if n in X_LINIE and n not in X_DURCH:         # Kreuzung: nur gleiche Linie verketten
        fl_ = [(a, b) for a in fl for b in fr if X_LINIE[n].get(a["way"]) is not None and X_LINIE[n].get(a["way"]) == X_LINIE[n].get(b["way"])]
        fl = [a for a, _ in fl_]; fr = [b for _, b in fl_]
    # Weiterlauf: gleiche Richtung, gleicher Way bevorzugt; Weichenverbindungen (service=crossover) nur, wenn nichts anderes
    _xo = lambda x: 0.05 if x["tags"].get("service") == "crossover" else 0
    # Hauptgleis setzt sich im Hauptgleis fort (3.11.2026, Sagliains Sasslatsch: die 910 knickte ab, das Ladegleis lief
    # gerade weiter). cfg «haupt_fortsetzung» (Regionen: an, Bahnhöfe aus «plaene»: aus, abgenommene Pläne)
    _hf = CFG.get("haupt_fortsetzung", 0)
    _hm = lambda a, b: _hf if bool(a["tags"].get("service")) != bool(b["tags"].get("service")) else 0
    # Linie setzt sich in derselben Linie fort (REGELN 1.4/2.15, 25.11. Giesshübel: Y lief in die 713 statt geradeaus als 712)
    _lf = CFG.get("linie_fortsetzung", 0)
    # nur wenn auf der anderen Seite ein Gleis derselben Linie weiterläuft (Glion 121 → 122: keine 121 → keine Strafe)
    _refs_l = {a["tags"].get("ref") for a in fl if not a["tags"].get("service")}
    _refs_r = {b["tags"].get("ref") for b in fr if not b["tags"].get("service")}
    def _lm(a, b):
        ra, rb = a["tags"].get("ref"), b["tags"].get("ref")
        if a["tags"].get("service") or b["tags"].get("service"): return 0
        if ra and rb and ra != rb and (ra in _refs_r or rb in _refs_l): return _lf
        # T0 Parallel (21.12., Selfranga Süd 2y7k): ein Streckengleis ohne Liniennummer, das aus dem Plan läuft (eigene Strecke,
        # kein Kreuzungs-/Perrongleis wie Glion), setzt eine Linie nicht fort, wenn auf seiner Seite ein Gleis dieser Linie
        # ankommt (Autoverlad vs. 910 – die 910 läuft geradeaus weiter, REGELN 1.4/2.15)
        _cut = lambda x: bool(x.get("cut0") or x.get("cut1"))
        if rb and not ra and rb in _refs_l and _cut(a): return _lf
        if ra and not rb and ra in _refs_r and _cut(b): return _lf
        return 0
    pairs = sorted(((abs(dir_at(a, 1) - dir_at(b, 0)) + (0 if a["way"] == b["way"] else CFG.get("way_pen", 0.06)) + _xo(a) + _xo(b) + _hm(a, b) + _lm(a, b)
                     - (10 if (a["id"], b["id"]) in FW_PAARE else 0), a["id"], b["id"])
                    for a in fl for b in fr))
    usedl, usedr = set(), set()
    for c, a, b in pairs:
        if a in usedl or b in usedr: continue
        usedl.add(a); usedr.add(b); parent[find(a)] = find(b)
chains = collections.defaultdict(list)
for sg in segs:
    if sg["flat"]: chains[find(sg["id"])].append(sg)
C = []
for cid, ss in chains.items():
    s0 = min(x["s0"] for x in ss); s1 = max(x["s1"] for x in ss)
    pts = np.vstack([x["p"] for x in ss]); pts = pts[pts[:, 0].argsort()]
    C.append(dict(id=cid, segs=ss, s0=s0, s1=s1, pts=pts))
cidx = {c["id"]: i for i, c in enumerate(C)}
def d_at(c, s): return float(np.interp(s, c["pts"][:, 0], c["pts"][:, 1]))

# ------------------------------------------------------ 4. Kompaktierung
# Ausgezeichnete Nebengleise reichen über den Planrand hinaus, wo die Strecke im Plan schon aufhört. Sie läuft dort weiter: für die Ebenen
# zählt sie bis ans Ende dieser Nebengleise, sonst liegen sie in ihrer Flucht (Othmarsingen 104530650, 1.1.2027, REGELN 3.6)
_RAND_S = []
for _k, _g, _cut, _w in (("s0", CFG["s_min"], "cut0", min), ("s1", CFG["s_max"], "cut1", max)):
    _f = _w([c[_k] for c in C if not any(x["pax"] for x in c["segs"]) and any(n in KLEIN_INNEN for x in c["segs"] for n in x["nodes"])] or [_g])
    if (_f - _g) * (1 if _k == "s1" else -1) < 40: continue
    for c in C:
        if abs(c[_k] - _g) < 100 and any(x[_cut] and x["pax"] and x[_k] == c[_k] for x in c["segs"]): _RAND_S.append((c, _k, c[_k])); c[_k] = _f
def _seite_echt(a, b):
    """Liegt a links (+, Richtung wachsendes s) oder rechts (-) von b? Aus der echten Lage, wo die Abwicklung an der Achse sich faltet."""
    def _zug(c): return [P[n_] for n_ in sorted({n_ for x in c["segs"] for n_ in x["nodes"]}, key=lambda n_: SD[n_][0])]
    za, zb = _zug(a), _zug(b); w_ = []
    for p_ in za:
        best = None
        for u_, v_ in zip(zb, zb[1:]):
            dx, dy = v_[0] - u_[0], v_[1] - u_[1]; l2 = dx * dx + dy * dy
            if l2 < 0.01: continue
            t_ = ((p_[0] - u_[0]) * dx + (p_[1] - u_[1]) * dy) / l2
            if not -0.05 <= t_ <= 1.05: continue
            q_ = (dx * (p_[1] - u_[1]) - dy * (p_[0] - u_[0])) / math.sqrt(l2)
            if best is None or abs(q_) < abs(best): best = q_
        if best is not None: w_.append(best)
    return float(np.mean(w_)) if w_ and abs(np.mean(w_)) > 0.5 else None
below = collections.defaultdict(set)
for i, a in enumerate(C):
    for j, b in enumerate(C):
        if i >= j: continue
        lo, hi = max(a["s0"], b["s0"]), min(a["s1"], b["s1"])
        # Gleise auf derselben Ebene brauchen Längsabstand, sonst wirken sie wie ein Gleis
        if hi - lo < -CFG["lane_gap_m"]: continue
        if hi - lo < 8:
            sm = np.array([(lo + hi) / 2])
        else:
            sm = np.linspace(lo, hi, 7)
        diff = np.mean([d_at(a, s) - d_at(b, s) for s in sm])
        if max(np.abs(a["pts"][:, 1]).max(), np.abs(b["pts"][:, 1]).max()) > 60 and not any(x["pax"] for x in a["segs"] + b["segs"]):
            _v = _seite_echt(a, b)
            if _v is not None:
                if _v * diff < 0: print("REGELN 2.5 Reihenfolge aus der echten Lage:", [x["way"] for x in a["segs"]], [x["way"] for x in b["segs"]])
                diff = _v
        if diff > 0: below[i].add(j)
        else: below[j].add(i)
# REGELN 2.5 (T0 Kreuzungen, 17.12.2026, Basel West): Schrägen zählen bei der Reihenfolge quer mit. Eine Schräge (steiles
# Stück, im Plan Diagonale zwischen den Ebenen ihrer Endknoten) liegt in Wirklichkeit neben den Gleisen, an denen sie
# entlangläuft. Liegt sie über ihre ganze Überlappung auf einer Seite einer Kette, liegt diese Kette im Plan auch auf
# dieser Seite der Ketten an beiden Enden der Schräge – sonst schneidet die gezeichnete Diagonale die Kette ohne OSM-Grund
# (Basel: Gl. 30/31 stiegen quer durch die Abstellgruppe A, die in Wirklichkeit nördlich daneben liegt). Nur wo die
# Ketten-Reihenfolge nichts anderes sagt (kein Zyklus), damit Kreuzungen/Überwerfungen wie bisher entschieden werden. Nur Schrägen
# ≥ 150 m (Fächer, keine Weichenverbindung), Streckengleis gegen Streckengleis ab 50 m (REGELN 2.5, 23.12.2026, Zweisimmen:
# die 321 stieg quer durch die 120, die daneben liegt), nur Endketten, deren Ende ≤ 200 m vor/nach der Kette liegt (Olten Ost 17.12.), und
# nur als Reparatur: greift nur, wo die Schichtung ohne sie die Kette zwischen die Ebenen der Schräge legt (abgenommene Pläne gleich).
_kn_c = collections.defaultdict(set)
for i_, c_ in enumerate(C):
    for sg_ in c_["segs"]: _kn_c[sg_["nodes"][0]].add(i_); _kn_c[sg_["nodes"][-1]].add(i_)
_SCHR_RAND, _SCHR_DD = 10.0, 2.5
_SCHR_KAND = []
def _erreicht(a, b):                     # liegt b (über Kanten «darunter») unter a?
    st_, ges_ = [a], {a}
    while st_:
        x_ = st_.pop()
        for y_ in below[x_]:
            if y_ == b: return True
            if y_ not in ges_: ges_.add(y_); st_.append(y_)
    return False
for sg_ in segs:
    _strecke = not _HAND_KN and not sg_["tags"].get("service")   # Streckengleis gegen Streckengleis: schon ab 50 m (nicht neben Handlinien)
    if sg_["flat"] or sg_["s1"] - sg_["s0"] < (50 if _strecke else 150): continue
    _e0, _e1 = _kn_c.get(sg_["nodes"][0], set()), _kn_c.get(sg_["nodes"][-1], set())
    ends_ = _e0 | _e1
    if not ends_: continue
    _s_e = {}                                                  # s des Schrägen-Endes, an dem die Endkette hängt
    for e_ in _e0: _s_e.setdefault(e_, []).append(sg_["s0"] if sg_["p"][0, 0] <= sg_["p"][-1, 0] else sg_["s1"])
    for e_ in _e1: _s_e.setdefault(e_, []).append(sg_["s1"] if sg_["p"][0, 0] <= sg_["p"][-1, 0] else sg_["s0"])
    ps_ = sg_["p"][sg_["p"][:, 0].argsort()]
    for k_, c_ in enumerate(C):
        if k_ in ends_ or (sg_["s1"] - sg_["s0"] < 150 and any(x_["tags"].get("service") for x_ in c_["segs"])): continue
        lo_, hi_ = max(c_["s0"], sg_["s0"] + _SCHR_RAND), min(c_["s1"], sg_["s1"] - _SCHR_RAND)
        if hi_ - lo_ < 10: continue
        df_ = np.array([float(np.interp(s, ps_[:, 0], ps_[:, 1])) - d_at(c_, s) for s in np.linspace(lo_, hi_, 9)])
        if (df_ > _SCHR_DD).any() and (df_ < -_SCHR_DD).any(): continue          # echte Kreuzung/Überwerfung: offen
        if not (abs(df_) > _SCHR_DD).any(): continue
        oben_ = (df_ > _SCHR_DD).any()                                            # Schräge über der Kette
        for e_ in ends_:
            # nur das Ende, das die Kette in s erreicht (Olten Ost 17.12.: sonst rückt eine Kette über ein fernes Schrägen-Ende)
            if not any(c_["s0"] - 200 <= se_ <= c_["s1"] + 200 for se_ in _s_e[e_]): continue
            hi_, lo_ = (e_, k_) if oben_ else (k_, e_)
            _SCHR_KAND.append((hi_, lo_, k_, frozenset(ends_)))
lane = {}
sys.setrecursionlimit(10000)
def L_(i, stack=()):
    if i in lane: return lane[i]
    if i in stack: return 0
    lane[i] = 1 + max((L_(j, stack + (i,)) for j in below[i]), default=-1)
    return lane[i]
for i in range(len(C)): L_(i)
# nur eingreifen, wo die Schräge eine Kette quert: liegt die Kette zwischen den Ebenen der Endketten der Schräge (oder auf der
# falschen Seite), Kante setzen und neu schichten – sonst bleibt alles wie bisher
_neu = False
for hi_, lo_, k_, ends_ in _SCHR_KAND:
    _el = sorted({lane[e] for e in ends_})
    if len(_el) > 1:                                                         # Schräge zwischen zwei Ebenen: quert nur, was dazwischen liegt
        if not (_el[0] < lane[k_] < _el[-1]): continue
    elif lane[hi_] >= lane[lo_]: continue                                    # nur ein Ende mit Kette: liegt schon richtig
    if lo_ in below[hi_] or _erreicht(lo_, hi_): continue                    # Widerspruch zur Ketten-Reihenfolge: Ketten entscheiden
    below[hi_].add(lo_); _neu = True
if _neu:
    lane = {}
    for i in range(len(C)): L_(i)
# Stammgleis (d≈0) als Referenz, Lanes relativ dazu
for i, c in enumerate(C): c["lane"] = lane[i]
# Regel 21: Überlappung auf derselben Ebene auflösen (entsteht bei kreuzenden Gleisen / Überwerfungen,
# wo die Reihenfolge quer zur Achse wechselt): Ebene einfügen und das rechts liegende Gleis hochschieben
for _it in range(200):
    clash = None
    for i, a in enumerate(C):
        for b in C[i + 1:]:
            if a["lane"] != b["lane"]: continue
            if min(a["s1"], b["s1"]) - max(a["s0"], b["s0"]) > -CFG["lane_gap_m"]:
                clash = (a, b); break
        if clash: break
    if not clash: break
    a, b = clash
    lo, hi = max(a["s0"], b["s0"]), min(a["s1"], b["s1"])
    sm = (lo + hi) / 2 if hi > lo else lo
    up = a if d_at(a, sm) > d_at(b, sm) else b
    L0 = up["lane"]
    for c in C:
        if c["lane"] > L0: c["lane"] += 1
    up["lane"] = L0 + 1

# Regel 30: Gleisstücke, die nahtlos aneinander anschliessen (gleicher Knoten, gleiche Querlage), auf dieselbe
# Ebene legen - sonst springt ein durchgehendes Gleis an jeder Weiche auf eine andere Ebene (Wangen b. O.)
if RU.get("r30", True):
    _end_nodes = lambda c: ({sg["nodes"][0] for sg in c["segs"]} | {sg["nodes"][-1] for sg in c["segs"]})
    for _it in range(6):
        moved = False
        for a in C:
            for b in C:
                if a is b or b["lane"] == a["lane"]: continue
                if not (-5 <= b["s0"] - a["s1"] <= CFG.get("r30_gap_m", 40)): continue
                if abs(d_at(a, a["s1"]) - d_at(b, b["s0"])) > CFG.get("r30_dd_m", 3.0): continue
                nl = a["lane"]; ok = True
                for x in C:
                    if x is b: continue
                    lo, hi = max(x["s0"], b["s0"]), min(x["s1"], b["s1"])
                    if x["lane"] == nl and hi - lo > -CFG["lane_gap_m"] and x is not a: ok = False; break
                    if hi - lo > 5:
                        sm = (lo + hi) / 2; dd_ = d_at(x, sm) - d_at(b, sm)
                        if abs(dd_) > 2.5 and (x["lane"] - nl) * dd_ < 0: ok = False; break
                if ok: b["lane"] = nl; moved = True
        if not moved: break
    _used = sorted({c["lane"] for c in C}); _rk = {l: i for i, l in enumerate(_used)}
    for c in C: c["lane"] = _rk[c["lane"]]

# Regel 33: Streckengleise laufen gerade aus dem Plan. Ein Abgang (Kette mit abgeschnittenem Ende), der über eine
# reine Fortsetzung (Knoten ohne Weiche) in ein Bahnhofsgleis übergeht, liegt auf dessen Ebene - sonst entsteht am
# Planrand eine S-Kurve, nur weil die Strecke ausserhalb des Bahnhofs leicht schräg liegt (Wangen b. O., Zofingen)
if RU.get("r33", True):
    _inc = collections.Counter(n for sg in segs for n in (sg["nodes"][0], sg["nodes"][-1]))
    _cof = {sg["id"]: c for c in C for sg in c["segs"]}
    def _end_seg(c, side):        # Segment am linken (0) / rechten (1) Ende der Kette
        return (min if side == 0 else max)(c["segs"], key=lambda x: x["s0"] if side == 0 else x["s1"])
    def _is_exit(c, side):
        e = _end_seg(c, side); return e["cut0"] if side == 0 else e["cut1"]
    if ARGS.dbg:
        for c in sorted(C, key=lambda c: (c["lane"], c["s0"])): print("CH", c["lane"], round(c["s0"]), round(c["s1"]), [round(d_at(c, q), 1) for q in np.linspace(c["s0"], c["s1"], 4)], any(x["pax"] for x in c["segs"]), _is_exit(c, 0), _is_exit(c, 1), [(x["way"], x["nodes"][0], x["nodes"][-1]) for x in c["segs"]])
        for sg in segs:
            if True: print("DG" if not sg["flat"] else "FL", round(sg["p"][0,1],1), round(sg["p"][-1,1],1), sg["pax"], sg["way"], sg["nodes"][0], sg["nodes"][-1], round(sg["s0"]), round(sg["s1"]))
    for _it in range(8):
        moved = False
        for sg in segs:
            if sg["flat"] or not sg["pax"]: continue
            n0, n1 = sg["nodes"][0], sg["nodes"][-1]
            A = [c for c in C if _end_seg(c, 1)["nodes"][-1] == n0]      # Kette endet links der Diagonale
            B = [c for c in C if _end_seg(c, 0)["nodes"][0] == n1]       # Kette beginnt rechts davon
            if ARGS.dbg and _it == 0: print("R33?", sg["way"], len(A), len(B), [(c["lane"], _is_exit(c, 1), _inc[n0]) for c in A], [(c["lane"], _is_exit(c, 0), _inc[n1]) for c in B])
            if len(A) != 1 or len(B) != 1: continue
            A, B = A[0], B[0]
            if A["lane"] == B["lane"]: continue
            for E, T, nE, side in ((A, B, n0, 0), (B, A, n1, 1)):
                if not _is_exit(E, side): continue
                # reine Fortsetzung: kein weiterer Abzweig am Übergang - oder die Diagonale ist selbst ein Streckengleis
                if _inc[nE] != 2 and (sg["tags"].get("service") or sg["tags"].get("usage") not in ("main", "branch")): continue
                if not any(x["pax"] for x in E["segs"]): continue
                nl = T["lane"]; ok = True
                for x in C:
                    if x is E or x is T: continue
                    lo, hi = max(x["s0"], E["s0"]), min(x["s1"], E["s1"])
                    if x["lane"] == nl and hi - lo > -CFG["lane_gap_m"]: ok = False; break
                    if hi - lo > 5:
                        sm = (lo + hi) / 2; dd_ = d_at(x, sm) - d_at(T, min(max(sm, T["s0"]), T["s1"]))
                        if abs(dd_) > 2.5 and (x["lane"] - nl) * dd_ < 0: ok = False; break
                if ok:
                    if ARGS.dbg: print("R33", E["lane"], "->", nl)
                    E["lane"] = nl; moved = True; break
        if not moved:      # direkt aneinanderstossende Ketten (kein Diagonalstück dazwischen)
            for A in C:
                nA = _end_seg(A, 1)["nodes"][-1]
                for B in C:
                    if B is A or B["lane"] == A["lane"] or _end_seg(B, 0)["nodes"][0] != nA: continue
                    for E, T, side in ((A, B, 0), (B, A, 1)):
                        if not _is_exit(E, side) or not any(x["pax"] for x in E["segs"]) or not any(x["pax"] for x in T["segs"]): continue
                        nl = T["lane"]; ok = True
                        for x in C:
                            if x is E or x is T: continue
                            lo, hi = max(x["s0"], E["s0"]), min(x["s1"], E["s1"])
                            if x["lane"] == nl and hi - lo > -CFG["lane_gap_m"]: ok = False; break
                            if hi - lo > 5:
                                sm = (lo + hi) / 2; dd_ = d_at(x, sm) - d_at(T, min(max(sm, T["s0"]), T["s1"]))
                                if abs(dd_) > 2.5 and (x["lane"] - nl) * dd_ < 0: ok = False; break
                        if ok:
                            if ARGS.dbg: print("R33b", E["lane"], "->", nl)
                            E["lane"] = nl; moved = True; break
                    if moved: break
                if moved: break
        if not moved: break
    _used = sorted({c["lane"] for c in C}); _rk = {l: i for i, l in enumerate(_used)}
    for c in C: c["lane"] = _rk[c["lane"]]

# Nebengleise zum Stammgleis hin (REGELN 1.26, B1/G1 17.11.2026, Glion: das Gleis ohne Perron lag sieben Ebenen unter den
# Perrongleisen, weil die Schichtung von unten zählt und das Depot weiter hinten dieselben Ebenen braucht). Nebengleis-Ketten unter
# dem Stammgleis (längste Kette mit Personenverkehr) rücken nach oben bis direkt unter die nächste Kette, die sie in s
# überlappt – Reihenfolge quer zur Achse bleibt, nichts überlappt auf einer Ebene. Oberhalb zählt die Schichtung schon
# vom Stammgleis aus. cfg «ebenen_zum_stamm» (alle Wege, Standard an).
if CFG.get("ebenen_zum_stamm", True):
    _gap = CFG["lane_gap_m"]
    _ov = lambda a, b: min(a["s1"], b["s1"]) - max(a["s0"], b["s0"]) > -_gap
    _pax = [c for c in C if any(x["pax"] for x in c["segs"])]
    if _pax:
        _stamm = max(_pax, key=lambda c: c["s1"] - c["s0"])["lane"]
        # Anschlüsse je Kette: Ketten, die über ein Schrägstück (Weichenverbindung) an einem ihrer Knoten hängen
        _kn = collections.defaultdict(set)
        for i_, c_ in enumerate(C):
            for sg_ in c_["segs"]: _kn[sg_["nodes"][0]].add(i_); _kn[sg_["nodes"][-1]].add(i_)
        _an = collections.defaultdict(set); _an_s = collections.defaultdict(list)     # Partner und s-Bereich der Schräge
        for sg_ in segs:
            if sg_["flat"]: continue
            for a_ in _kn.get(sg_["nodes"][0], ()):
                for b_ in _kn.get(sg_["nodes"][-1], ()):
                    if a_ != b_:
                        _an[a_].add(b_); _an[b_].add(a_)
                        _kk = _kn.get(sg_["nodes"][0], set()) | _kn.get(sg_["nodes"][-1], set())   # am selben Knoten: kein Hindernis
                        _an_s[a_].append((b_, sg_["s0"], sg_["s1"], _kk)); _an_s[b_].append((a_, sg_["s0"], sg_["s1"], _kk))
        for c in sorted([c for c in C if c["lane"] < _stamm and not any(x["pax"] for x in c["segs"])], key=lambda c: -c["lane"]):
            _ab = [x["lane"] for x in C if x is not c and x["lane"] > c["lane"] and _ov(x, c)]
            if not _ab: continue
            _ziel = min(min(_ab) - 1, _stamm - 1)
            _i = C.index(c)
            # nur, wenn die Kette ausschliesslich nach oben anschliesst – sonst kreuzen ihre Schrägen die Gleise dazwischen
            # (Solothurn, Rothrist 17.11.: Abstellgleise mit Anschluss nach unten) – und keine ihrer Schrägen dann über
            # einem Gleis zwischen neuer Ebene und Partner läuft (Solothurn 155781195: 115 px Gleis auf Gleis)
            if not _an[_i] or any(C[j_]["lane"] < _ziel for j_ in _an[_i]): continue     # ohne Weichenanschluss: bleibt (Solothurn)
            _frei = True
            for j_, a0_, a1_, kk_ in _an_s[_i]:
                lo_, hi_ = sorted((_ziel, C[j_]["lane"]))
                if any(k_ not in kk_ and C[k_] is not c and lo_ < C[k_]["lane"] < hi_ and min(C[k_]["s1"], a1_) - max(C[k_]["s0"], a0_) > -_gap for k_ in range(len(C))):
                    _frei = False; break
            if not _frei: continue
            if _ziel > c["lane"]:
                if ARGS.dbg: print("ZUM_STAMM", c["lane"], "->", _ziel, [x["way"] for x in c["segs"]], "Partner", [(C[j_]["lane"], any(x["pax"] for x in C[j_]["segs"]), round(C[j_]["s0"]), round(C[j_]["s1"])) for j_ in _an[_i]], "Stamm", _stamm, round(c["s0"]), round(c["s1"]))
                c["lane"] = _ziel
        _used = sorted({c["lane"] for c in C}); _rk = {l: i for i, l in enumerate(_used)}
        for c in C: c["lane"] = _rk[c["lane"]]

# Regel 40 (Schritt 2): Ebenen aller Ketten gemeinsam optimieren (MILP) statt Kette für Kette.
#   hart: überlappende Ketten auf verschiedenen Ebenen, Reihenfolge quer zur Achse wie in der Wirklichkeit
#         (wo sie wechselt - Kreuzung/Überwerfung - entscheidet der Löser); Weichenverbindungen behalten ihre Richtung
#   Ziel (Rangfolge über Gewichte): Fortsetzungen auf gleicher Ebene (gerade, R30/R33) > kurze Weichenverbindungen
#         (Weiche sichtbar, keine Treppen) > wenige Ebenen; Abstand zum bisherigen Ergebnis als Gleichstand-Brecher
def _r40():
    global C
    from scipy.optimize import milp, LinearConstraint, Bounds
    nC = len(C); gap = CFG["lane_gap_m"]
    _ends = {}
    for i, c in enumerate(C):
        for sg in c["segs"]:
            for n in (sg["nodes"][0], sg["nodes"][-1]): _ends.setdefault(n, set()).add(i)
    order = []                                    # (i, j, Bevorzugung): +1 i über j, -1 j über i, 0 offen (Kreuzung)
    for i in range(nC):
        for j in range(i + 1, nC):
            a, b = C[i], C[j]
            lo, hi = max(a["s0"], b["s0"]), min(a["s1"], b["s1"])
            if hi - lo < -gap: continue
            sm = np.array([(lo + hi) / 2]) if hi - lo < 8 else np.linspace(lo, hi, 9)
            df = np.array([d_at(a, s) - d_at(b, s) for s in sm])
            pos, neg = (df > 1.5).any(), (df < -1.5).any()
            pref = 0 if (pos and neg) else (1 if df.mean() > 0 else -1)
            stark = 1.0 if (abs(df) > 1.5).all() else 0.3
            order.append((i, j, pref * stark))
    pairs = collections.Counter()                 # (i, j, art) -> Gewicht
    for sg in segs:
        if sg["flat"]: continue
        n0, n1 = sg["nodes"][0], sg["nodes"][-1]
        dd = sg["p"][-1, 1] - sg["p"][0, 1]
        for i in _ends.get(n0, ()):
            for j in _ends.get(n1, ()):
                if i != j: pairs[(i, j, "w", int(np.sign(dd)) if abs(dd) > 1.0 else 0)] += 1
    for i, a in enumerate(C):                     # Fortsetzung: Ende von a stösst an Anfang von b, gleiche Querlage
        for j, b in enumerate(C):
            if i == j or not (-5 <= b["s0"] - a["s1"] <= CFG.get("r30_gap_m", 40)): continue
            if abs(d_at(a, a["s1"]) - d_at(b, b["s0"])) > CFG.get("r30_dd_m", 3.0): continue
            pairs[(i, j, "f", 0)] += 1
    P = list(pairs)
    # Variablen: l_i, t_k = |l_i - l_j|, z_k (1: i über j), H, u_i Abweichung vom bisherigen Stand, e_k Weiche gegen Richtung
    nP, nF = len(P), len(order)
    o_t, o_z, o_H, o_u = nC, nC + nP, nC + nP + nF, nC + nP + nF + 1
    o_e = o_u + nC
    nV = o_e + nP
    M = nC + 2
    cobj = np.zeros(nV)
    W = dict(f=CFG.get("r40_wf", 20.0), w=CFG.get("r40_ww", 2.0), H=CFG.get("r40_wh", 1.0), u=float(os.environ.get("SPUR_WU", CFG.get("r40_wu", 0.05))))
    for k, (i, j, art, sgn) in enumerate(P): cobj[o_t + k] = W[art] * pairs[P[k]]
    cobj[o_H] = W["H"]; cobj[o_u:o_u + nC] = W["u"]; cobj[o_e:o_e + nP] = CFG.get("r40_wr", 30.0)
    WO = CFG.get("r40_wo", 100.0)                 # Grundsatz 1/2: echte Reihenfolge quer zur Achse
    for k, (i, j, pr) in enumerate(order): cobj[o_z + k] = -WO * pr
    rows, lb, ub = [], [], []
    def R(coef, lo_, hi_):
        r = np.zeros(nV)
        for ix, v in coef: r[ix] += v
        rows.append(r); lb.append(lo_); ub.append(hi_)
    for k, (i, j, pr) in enumerate(order):                                  # entweder i über j oder j über i
        R([(i, 1), (j, -1), (o_z + k, -M)], 1 - M, np.inf)
        R([(j, 1), (i, -1), (o_z + k, M)], 1, np.inf)
    for k, (i, j, art, sgn) in enumerate(P):
        R([(o_t + k, 1), (i, -1), (j, 1)], 0, np.inf); R([(o_t + k, 1), (i, 1), (j, -1)], 0, np.inf)
        if art == "w" and sgn: R([(j, sgn), (i, -sgn), (o_e + k, 1)], 0, np.inf)   # Weiche zeigt in die echte Richtung
    for i in range(nC):
        R([(o_H, 1), (i, -1)], 0, np.inf)
        R([(o_u + i, 1), (i, -1)], -C[i]["lane"], np.inf); R([(o_u + i, 1), (i, 1)], C[i]["lane"], np.inf)
    integ = np.zeros(nV); integ[:nC] = 1; integ[o_z:o_z + nF] = 1
    lo_b = np.zeros(nV); hi_b = np.full(nV, np.inf); hi_b[:nC] = nC; hi_b[o_z:o_z + nF] = 1
    res = milp(cobj, constraints=LinearConstraint(np.array(rows), lb, ub), integrality=integ, bounds=Bounds(lo_b, hi_b),
               options=dict(time_limit=CFG.get("r40_zeit_s", 30)))
    if res.x is not None:
        new = [int(round(v)) for v in res.x[:nC]]
        if ARGS.dbg: print("R40", res.status, round(res.fun, 2), "Ketten", nC, "Paare quer", nF, "gegen Lage", sum(1 for k, (i, j, pr) in enumerate(order) if pr * (res.x[o_z + k] - 0.5) < 0), "Paare", nP,
                           "geändert", sum(1 for i in range(nC) if new[i] != C[i]["lane"]))
        for i, c in enumerate(C): c["lane"] = new[i]
        _used = sorted({c["lane"] for c in C}); _rk = {l: i for i, l in enumerate(_used)}
        for c in C: c["lane"] = _rk[c["lane"]]
    elif ARGS.dbg: print("R40 keine Lösung", res.status, res.message)

if RU.get("r40", os.environ.get("SPUR_OPT") == "1"): _r40()
for _c, _k, _v in _RAND_S: _c[_k] = _v

# Override "ebene_wie": [[way, gleisnummer], ...] - die Kette dieses Ways liegt auf der Ebene des Gleises
# (Kerzers: Streckengleis Bern in der Flucht von Gleis 1). Nur wenn es dort keine Überlappung gibt.
for _w, _r in OVR.get("ebene_wie", []):
    _cw = [c for c in C if any(sg["way"] == _w for sg in c["segs"])]
    if isinstance(_r, int):          # direkt eine Ebene (Thun: Abstellgleis eine Ebene tiefer)
        if not _cw: continue
        _cw, _l = _cw[0], _r
    else:
        _cr = [c for c in C if any(sg["tags"].get("railway:track_ref") == _r for sg in c["segs"])]
        if not _cw or not _cr: continue
        _cw, _l = _cw[0], _cr[0]["lane"]
    if all(c is _cw or c["lane"] != _l or min(c["s1"], _cw["s1"]) - max(c["s0"], _cw["s0"]) < 0 for c in C):
        _cw["lane"] = _l

# Override "ebene_tausch": [[wayA, wayB], ...] - die Ketten der beiden Ways tauschen ihre Ebenen (Thun: Gl. 5 näher an 4)
for _wa, _wb in OVR.get("ebene_tausch", []):
    _ca = [c for c in C if any(sg["way"] == _wa for sg in c["segs"])]; _cb = [c for c in C if any(sg["way"] == _wb for sg in c["segs"])]
    if _ca and _cb: _ca[0]["lane"], _cb[0]["lane"] = _cb[0]["lane"], _ca[0]["lane"]

# A4 (Solothurn 26.10.2026): Streckengleise derselben Linie enden am Planrand im Doppelspurabstand. Liegt dazwischen eine
# freie Ebene, rückt die Kette am Rand zur Nachbarkette (nur wenn die Zielebene über ihre ganze Länge frei ist).
# cfg «a4_rand»: false schaltet es ab.
if CFG.get("a4_rand", True):
    _sl, _sh = CFG["s_min"], CFG["s_max"]
    # Planrand = Ende der Streckengleise: reicht das Fenster wegen eines Depots weiter (REGELN 3.6, Giesshübel 25.12.2026), endet
    # die Strecke trotzdem dort, wo sie bisher endete – sonst bleibt die 712 eine Ebene zu hoch und macht eine Stufe
    _str = [c for c in C if any(sg["pax"] and not sg["tags"].get("service") and sg["tags"].get("ref") for sg in c["segs"])]
    if _str:
        _s0, _s1 = min(c["s0"] for c in _str), max(c["s1"] for c in _str)
        if min(c["s0"] for c in C) < _s0 - 60: _sl = max(_sl, _s0)      # nur wo Nebengleise deutlich weiter reichen als die Strecke
        if max(c["s1"] for c in C) > _s1 + 60: _sh = min(_sh, _s1)
    def _lref(c): return next((sg["tags"].get("ref") for sg in c["segs"] if sg["tags"].get("ref")), None)
    def _frei(c, l_): return all(o is c or o["lane"] != l_ or min(o["s1"], c["s1"]) - max(o["s0"], c["s0"]) < 1 for o in C)   # Berühren erlaubt
    def _ends(c): return {n_ for sg in c["segs"] for n_ in (sg["nodes"][0], sg["nodes"][-1])}
    # Doppelspur-Paar am Rand (Solothurn 27.10.: «Gleis 2 geht durch vom unteren Streckengleis Seite Olten zum unteren
    # Seite Biel, das Gleis nach Wanzwil geht vor dem Planende nach unten weg»): endet am Rand ein kurzes Streckenstück e
    # an einer Weiche N einer Kette X, die selbst mit einem anderen Ast zum selben Rand läuft, und liegt e in OSM näher
    # beim durchgehenden Randgleis P als X's Ast, dann ist e die Fortsetzung von X: X wird bei N geteilt, der Kopf kommt
    # auf e's Ebene, der Ast bleibt und zweigt nach aussen ab.
    def _sd(n_): return SD[n_] if n_ in SD else None
    for _rand in ("lo", "hi"):
        _lo = _rand == "lo"
        _am = lambda c: (c["s0"] <= _sl + 40) if _lo else (c["s1"] >= _sh - 40)
        _haupt = lambda c: any(sg["pax"] and not sg["tags"].get("service") for sg in c["segs"]) and _lref(c)
        def _aussen(c):                    # äusserster Knoten (am Rand) und sein Querabstand
            ns_ = [n_ for n_ in _ends(c) if _sd(n_)]
            n_ = (min if _lo else max)(ns_, key=lambda n_: SD[n_][0]); return n_, SD[n_][1]
        _P = [c for c in C if c["s0"] <= _sl + 40 and c["s1"] >= _sh - 40 and _haupt(c)]
        for e in [c for c in C if _am(c) and _haupt(c) and c["s1"] - c["s0"] < 400 and c not in _P]:
            for X in C:
                if X is e or X in _P or not _am(X) or not _haupt(X): continue
                gem = _ends(e) & {n_ for sg in X["segs"] for n_ in sg["nodes"]}
                if not gem: continue
                N = next(iter(gem)); sN = SD[N][0] if N in SD else None
                if sN is None: continue
                ast_ = [sg for sg in X["segs"] if (sg["s0"] >= sN - 1 if not _lo else sg["s1"] <= sN + 1)]
                kopf = [sg for sg in X["segs"] if sg not in ast_]
                if not ast_ or not kopf: continue
                for P_ in _P:
                    dP = _aussen(P_)[1]; de = _aussen(e)[1]
                    dx = SD[(min if _lo else max)([n_ for sg in ast_ for n_ in (sg["nodes"][0], sg["nodes"][-1]) if n_ in SD], key=lambda n_: SD[n_][0])][1]
                    if abs(de - dP) + 0.5 >= abs(dx - dP): continue
                    # Kopf auf e's Ebene: frei bis auf e und den Ast?
                    k0 = min(sg["s0"] for sg in kopf); k1 = max(sg["s1"] for sg in kopf)
                    if not all(x in (e, X) or x["lane"] != e["lane"] or min(x["s1"], k1) - max(x["s0"], k0) < 1 for x in C): continue
                    Y = dict(id=f"{X['id']}_ast", segs=ast_, s0=min(sg["s0"] for sg in ast_), s1=max(sg["s1"] for sg in ast_),
                             pts=X["pts"], lane=X["lane"])
                    X["segs"] = kopf; X["s0"], X["s1"] = k0, k1; X["lane"] = e["lane"]; C.append(Y)
                    if ARGS.dbg: print("A4PAAR", _rand, "Kopf", [sg["way"] for sg in kopf][:3], "->", e["lane"], "Ast", [sg["way"] for sg in ast_][:3], "bleibt", Y["lane"])
                    break
                else: continue
                break
    # Fortsetzung (Solothurn 26.10.: «das Gleis nach Biel ist die Verlängerung von Gleis 2»): eine Randkette, die an ein
    # Personengleis derselben Linie anschliesst, kommt auf dessen Ebene, wenn dort nur mit ihr verbundene Ketten liegen
    for c in [c for c in C if ((c["s0"] <= _sl + 40) != (c["s1"] >= _sh - 40)) and _lref(c)
              and any(sg["pax"] and not sg["tags"].get("service") for sg in c["segs"])]:
        _lo = c["s0"] <= _sl + 40
        _sp = lambda n_: SD[n_][0] if n_ in SD else None
        _ce = [n_ for n_ in _ends(c) if _sp(n_) is not None]
        if not _ce: continue
        _innen = (max if _lo else min)(_ce, key=_sp)          # inneres Ende der Randkette
        for o in C:
            if o is c or o["lane"] == c["lane"] or not any(sg["pax"] and sg["ref"] for sg in o["segs"]): continue
            if (o["s0"] <= _sl + 40) if _lo else (o["s1"] >= _sh - 40): continue    # o selbst am Rand: keine Fortsetzung (Olten 450)
            _oe = [n_ for n_ in _ends(o) if _sp(n_) is not None]
            if not _oe or _innen not in _ends(o): continue                               # o hängt am inneren Ende von c
            if (max(_sp(n_) for n_ in _oe) <= _sp(_innen) + 50) if _lo else (min(_sp(n_) for n_ in _oe) >= _sp(_innen) - 50): continue   # und führt in den Bahnhof hinein
            # nur wenn der Abstand zum anderen Randgleis derselben Linie dadurch nicht grösser wird (A4-Ziel, Olten 26.10.)
            _pa = [x for x in C if x is not c and _lref(x) == _lref(c) and ((x["s0"] <= _sl + 40) if _lo else (x["s1"] >= _sh - 40))]
            if _pa and min(abs(x["lane"] - o["lane"]) for x in _pa) > min(abs(x["lane"] - c["lane"]) for x in _pa): continue
            # Schrägen, die an c hängen, dürfen durch die Verschiebung nicht flach werden oder umklappen (Olten 26.10.: Haken)
            _cn = {n_ for sg in c["segs"] for n_ in sg["nodes"]}
            _kl = False
            for sg in segs:
                if sg["flat"] or not ({sg["nodes"][0], sg["nodes"][-1]} & _cn): continue
                m_ = sg["nodes"][-1] if sg["nodes"][0] in _cn else sg["nodes"][0]
                for x in C:
                    if x is c or m_ not in {n_ for g_ in x["segs"] for n_ in g_["nodes"]}: continue
                    if x["lane"] == o["lane"] or (x["lane"] - o["lane"]) * (x["lane"] - c["lane"]) < 0: _kl = True
            if _kl: continue
            if all(x is c or x["lane"] != o["lane"] or min(x["s1"], c["s1"]) - max(x["s0"], c["s0"]) < 1
                   or ((_ends(x) & _ends(c)) and min(x["s1"], c["s1"]) - max(x["s0"], c["s0"]) < 150) for x in C):
                if ARGS.dbg: print("A4FORTS", _lref(c), c["lane"], "->", o["lane"], [sg["way"] for sg in c["segs"]][:3], "an", [sg["way"] for sg in o["segs"]][:3])
                c["lane"] = o["lane"]; c["_forts"] = True; break
    for _rand in ("lo", "hi"):
        _ec = [c for c in C if (c["s0"] <= _sl + 40 if _rand == "lo" else c["s1"] >= _sh - 40)
               and any(sg["pax"] and not sg["tags"].get("service") for sg in c["segs"]) and _lref(c)]
        _by = collections.defaultdict(list)
        for c in _ec: _by[_lref(c)].append(c)
        for _r, cs_ in _by.items():
            cs_.sort(key=lambda c: c["lane"])
            for c1, c2 in zip(cs_, cs_[1:]):
                for _mv, _zi in ((c2, c1), (c1, c2)):          # zuerst die obere Kette nach unten rücken, sonst umgekehrt
                    if _mv.get("_forts"): continue             # Fortsetzung bleibt auf der Ebene ihres Gleises
                    st_ = -1 if _mv["lane"] > _zi["lane"] else 1; _alt = _mv["lane"]
                    while abs(_mv["lane"] - _zi["lane"]) > 1 and _frei(_mv, _mv["lane"] + st_): _mv["lane"] += st_
                    if _mv["lane"] != _alt:
                        if ARGS.dbg: print("A4RAND", _r, _rand, _alt, "->", _mv["lane"], [sg["way"] for sg in _mv["segs"]][:4])
                        break

# Randzone (4.11.2026, D. Eckenstein, Klosters Selfranga): Streckengleise treten am Planrand immer im Standardabstand
# aus (gleiche Linie oder ein Gleis ohne Liniennummer: eine Ebene; zwei verschiedene Linien: zwei Ebenen). A4 oben
# rückt nur ganze Ketten derselben Linie. Hier zählen auch Streckengleise ohne «ref» (Selfranga: 2. Gleis nach
# Sagliains), und wo die ganze Kette nicht rücken kann (weiter innen liegt ein Nebengleis dazwischen), wird nur das
# Randstück versetzt: eine gerade Teilstrecke der Kette hinter der letzten Belegung der Zwischenebenen wird zur Schräge,
# das Stück bis zum Rand liegt im Standardabstand. cfg «randzone» (Regionen an), «randzone_m» Mindestlänge der Schräge.
RANDZONE = []
if CFG.get("randzone", False):
    # Planrand = äusserste gezeichnete Gleisenden (das Fenster s_min/s_max kann weiter reichen, Selfranga: 60 m)
    _sl, _sh = max(CFG["s_min"], min(c["s0"] for c in C)), min(CFG["s_max"], max(c["s1"] for c in C))
    _gap = CFG["lane_gap_m"]; _rzm = CFG.get("randzone_m", 60)
    def _rz_ref(c): return next((sg["tags"].get("ref") for sg in c["segs"] if sg["tags"].get("ref")), None)
    _rz_strecke = lambda c: any(sg["pax"] and not sg["tags"].get("service") for sg in c["segs"])
    def _rz_belegt(l_, s0_, s1_, ausser):
        return [o for o in C if o not in ausser and o["lane"] == l_ and min(o["s1"], s1_) - max(o["s0"], s0_) > -_gap]
    def _rz_pts(sl_):
        p_ = np.vstack([x["p"] for x in sl_]); return p_[p_[:, 0].argsort()]
    for _rand in ("lo", "hi"):
        _hi = _rand == "hi"
        _am = (lambda c: c["s1"] >= _sh - 40) if _hi else (lambda c: c["s0"] <= _sl + 40)
        for _it in range(4):
            _ec = sorted([c for c in C if _am(c) and _rz_strecke(c)], key=lambda c: c["lane"])
            _done = False
            for a_, b_ in zip(_ec, _ec[1:]):
                ra, rb = _rz_ref(a_), _rz_ref(b_)
                soll = 2 if (ra and rb and ra != rb) else 1
                if b_["lane"] - a_["lane"] <= soll: continue
                # versetzt wird die Kette mit weniger Streckengleis (das durchgehende Hauptgleis bleibt liegen; Sagliains
                # Sasslatsch: 2. Gleis Richtung Klosters geht nach 50 m in Abstellgleise über)
                _hl = lambda c: sum(sg["s1"] - sg["s0"] for sg in c["segs"] if sg["pax"] and not sg["tags"].get("service"))
                for mv, zi in sorted(((b_, a_), (a_, b_)), key=lambda t: _hl(t[0])):
                    st_ = 1 if mv["lane"] > zi["lane"] else -1
                    t_ = zi["lane"] + st_ * soll                         # Zielebene am Rand
                    zw = [l_ for l_ in range(min(mv["lane"], t_), max(mv["lane"], t_) + 1) if l_ != mv["lane"]]
                    # 1. ganze Kette, wenn Ziel- und Zwischenebenen über ihre Länge frei sind
                    if not any(_rz_belegt(l_, mv["s0"], mv["s1"], (mv,)) for l_ in zw):
                        if ARGS.dbg: print("RANDZONE ganz", _rand, mv["lane"], "->", t_, [sg["way"] for sg in mv["segs"]][:3])
                        RANDZONE.append(dict(art="ganz", rand=_rand, von=mv["lane"], nach=t_))
                        mv["lane"] = t_; _done = True; break
                    # 2. nur das Randstück
                    ss = sorted(mv["segs"], key=lambda x: x["s0"])
                    if not _hi: ss = ss[::-1]                            # ss[0] innen ... ss[-1] am Rand
                    for i_ in range(1, len(ss) - 1):                    # Schräge möglichst weit innen, Randstück nicht leer
                        g_ = ss[i_]
                        if g_["s1"] - g_["s0"] < _rzm or g_.get("cut0") or g_.get("cut1"): continue
                        rand_ = ss[i_ + 1:]; rest = ss[:i_]
                        r0, r1 = min(x["s0"] for x in rand_), max(x["s1"] for x in rand_)
                        if _rz_belegt(t_, r0, r1, (mv,)): continue                     # Zielebene am Rand frei
                        # Zwischenebenen auf der Länge der Schräge frei (Ende eines Nebengleises an ihrem Anfang erlaubt)
                        # T0 Parallel (21.12., Selfranga 2y7k/ofi3): «am Anfang» heisst wie bei der Zielebene bis 15 m in die
                        # Schräge hinein – sonst rückte statt des kürzeren Gleises die Strecke (910 stieg ohne Weiche zwei Ebenen)
                        _anf = (lambda o: o["s1"] <= g_["s0"] + 15) if _hi else (lambda o: o["s0"] >= g_["s1"] - 15)
                        _zw_all = [o for l_ in zw if l_ != t_ for o in _rz_belegt(l_, g_["s0"], g_["s1"], (mv,))]
                        _z = [o for o in _zw_all if min(o["s1"], g_["s1"]) - max(o["s0"], g_["s0"]) > 1 and not _anf(o)]
                        # Zielebene: nur ein Gleis, das am inneren Ende der Schräge endet (Selfranga: Abstellgleis)
                        _zt = [o for o in _rz_belegt(t_, g_["s0"], g_["s1"], (mv,))
                               if ((o["s1"] > g_["s0"] + 15) if _hi else (o["s0"] < g_["s1"] - 15))]
                        if _z or _zt: continue
                        g_["flat"] = False
                        # Schräge am inneren Ende verankern, gleich hinter dem Ende eines Gleises auf der Zielebene
                        _ende = [o["s1"] if _hi else o["s0"] for o in _rz_belegt(t_, g_["s0"], g_["s1"], (mv,))]
                        _ende += [o["s1"] if _hi else o["s0"] for o in _zw_all if _anf(o)]   # Schräge erst hinter diesen Enden
                        g_["rz_s"] = (max([g_["s0"]] + _ende) if _hi else min([g_["s1"]] + _ende))
                        g_["rz_hi"] = _hi
                        # beginnt am inneren Knoten schon eine Schräge in dieselbe Richtung (Gleiswechsel), liegt die
                        # Randzone-Schräge auf ihr: das Gleis biegt auf der Zielebene ab, der Gleiswechsel läuft weiter
                        _kn = g_["nodes"][0] if _hi else g_["nodes"][-1]
                        def _ln(n_):                        # Ebene des Gleises am Knoten (ohne die zu teilende Kette)
                            for c_ in C:
                                if c_ is not mv and any(n_ in (x["nodes"][0], x["nodes"][-1]) for x in c_["segs"]): return c_["lane"]
                            return None
                        _dg = (t_ - mv["lane"]) if _hi else (mv["lane"] - t_)          # Ebenenwechsel der Schräge in s-Richtung
                        g_["rz_knoten"] = False
                        for x in segs:
                            if x["flat"] or x is g_ or _kn not in (x["nodes"][0], x["nodes"][-1]): continue
                            _o = x["nodes"][-1] if x["nodes"][0] == _kn else x["nodes"][0]
                            _lo_ = _ln(_o)
                            if _lo_ is None: continue
                            _dx = (_lo_ - mv["lane"]) if x["nodes"][0] == _kn else (mv["lane"] - _lo_)
                            if _dx * _dg > 0 and abs(_dx) >= abs(_dg): g_["rz_knoten"] = True    # läuft gleich oder weiter
                        neu = dict(id=max(c["id"] for c in C) + 1, segs=rand_, s0=r0, s1=r1, pts=_rz_pts(rand_), lane=t_)
                        mv["segs"] = rest; mv["s0"] = min(x["s0"] for x in rest); mv["s1"] = max(x["s1"] for x in rest)
                        mv["pts"] = _rz_pts(rest); C.append(neu)
                        RANDZONE.append(dict(art="randstueck", rand=_rand, way=g_["way"], von=mv["lane"], nach=t_, sg=g_))
                        if ARGS.dbg: print("RANDZONE stueck", _rand, "Way", g_["way"], mv["lane"], "->", t_, round(g_["s0"]), round(g_["s1"]))
                        _done = True; break
                    if _done: break
                if _done: break
            if not _done: break
    if RANDZONE: print(f"Randzone: {len(RANDZONE)} Randstück(e) in Standardabstand", [(r['rand'], r['von'], r['nach']) for r in RANDZONE])

# R1c Doppelspur-Abstand im Bündel (11.11.2026, Hinweise Daniel Aarau: «zwei Doppelspuren im je gleichen Abstand und beide
# zueinander im gleichen oder maximal einem doppelten Abstand»). Je Planrand die Hauptgleise (Personenverkehr, ohne service),
# die ihn erreichen, von oben nach unten: liegen zwei real im Doppelspurabstand (< «kompakt_paar_m», 5,5 m), gehören sie
# auf benachbarte Ebenen, sonst bleibt höchstens eine freie Ebene dazwischen. Verschoben wird ein Gleis zur Nachbarin hin,
# wenn die Ebenen bis zum Ziel frei sind: ganze Kette, wenn über ihre ganze Länge frei (Aarau West: 540 an die 650), sonst
# das Randstück ab der äussersten Weiche (Aarau Ost: Gl. 5 nach der letzten Weiche an Gl. 4) – ein Ebenenwechsel also nur
# an einer Weiche (die Weiche liegt auf der Ebene des Randstücks). Ketten mit Override-Ebenen (ebene_wie, ebene_tausch)
# bleiben. Läuft vor F10, damit kurze Verbindungsstücke der verschobenen Gleise nachgezogen werden. cfg «buendel_kompakt».
BUENDEL_KOMPAKT = []; KOMPAKT_HOME = {}
if CFG.get("buendel_kompakt", True) and C:
    _hpk = lambda c: any(sg["pax"] and not sg["tags"].get("service") for sg in c["segs"])
    # Verbindung als Schräge (12.11.2026, Hinweis Daniel Konolfingen: «da ist eine Zwischengerade und die verhindert, dass
    # 2 und 3 im ein-Gleis-Abstand zueinander sind»): eine Kette aus genau einem Verbindungsgleis ohne Nummer (service
    # siding/crossover oder ohne, ≤ 150 m, 3–7 m quer), die zwei Hauptgleise verbindet und allein auf einer Ebene zwischen
    # deren Ebenen liegt, ist ein Gleiswechsel: Schräge statt eigener Ebene (Konolfingen Way 156705005, Gl. 2 → 3).
    # cfg «verbindung_schraeg».
    if CFG.get("verbindung_schraeg", True):
        _n2h = collections.defaultdict(list)
        for c in C:
            if _hpk(c):
                for sg in c["segs"]:
                    for n_ in (sg["nodes"][0], sg["nodes"][-1]): _n2h[n_].append(c)
        for c in list(C):
            if len(c["segs"]) != 1 or _hpk(c): continue
            sg = c["segs"][0]
            if sg["pax"] or sg["ref"] or sg["tags"].get("railway:track_ref") or sg["tags"].get("service") not in (None, "siding", "crossover"): continue
            if sg["s1"] - sg["s0"] > CFG.get("verbindung_schraeg_m", 150): continue
            if not 3.0 <= abs(float(sg["p"][-1, 1] - sg["p"][0, 1])) <= 7.0: continue
            ha = list({id(o): o for o in _n2h.get(sg["nodes"][0], []) if o is not c}.values())
            hb = list({id(o): o for o in _n2h.get(sg["nodes"][-1], []) if o is not c}.values())
            if len(ha) != 1 or len(hb) != 1 or ha[0] is hb[0]: continue
            la, lb = ha[0]["lane"], hb[0]["lane"]
            if not min(la, lb) < c["lane"] < max(la, lb): continue
            # liegt ein Perron zwischen den beiden Gleisen, gehört die Ebene ihm (Montbovon: Mittelperron 2/3)
            _pz = False
            for e_ in PLAT:
                _q = [project(xy(g_)) for g_ in e_.get("geometry", [])]
                if not _q: continue
                ps_ = float(np.mean([q_[0] for q_ in _q])); pd_ = float(np.mean([q_[1] for q_ in _q]))
                if not (max(ha[0]["s0"], hb[0]["s0"]) <= ps_ <= min(ha[0]["s1"], hb[0]["s1"])): continue
                da_, db_ = d_at(ha[0], ps_), d_at(hb[0], ps_)
                if min(da_, db_) + 0.5 < pd_ < max(da_, db_) - 0.5: _pz = True; break
            if _pz: continue
            if any(o is not c and o["lane"] == c["lane"] and min(o["s1"], c["s1"] + 30) - max(o["s0"], c["s0"] - 30) > 0 for o in C): continue
            sg["flat"] = False; C.remove(c)
            BUENDEL_KOMPAKT.append(("verbindung_schraeg", sg["way"], c["lane"], round(sg["s0"]), round(sg["s1"])))
            # ist die Ebene jetzt leer, fällt sie weg: alles darüber rückt eine Ebene herunter (Gruppen bleiben beisammen,
            # Konolfingen: 2/3 und 3/4 je einfacher Abstand, Mittelperron 3/4 bleibt zwischen seinen Gleisen)
            if not any(o["lane"] == c["lane"] for o in C):
                for o in C:
                    if o["lane"] > c["lane"]: o["lane"] -= 1
                BUENDEL_KOMPAKT.append(("ebene_leer", c["lane"]))
    _ovw = {w_ for w_, _ in OVR.get("ebene_wie", [])} | {w_ for p_ in OVR.get("ebene_tausch", []) for w_ in p_}
    _fest = lambda c: any(sg["way"] in _ovw for sg in c["segs"])
    _dnk = collections.defaultdict(int)
    for sg in segs:
        if not sg["flat"]: _dnk[sg["nodes"][0]] += 1; _dnk[sg["nodes"][-1]] += 1
    def _frei_k(l_, s0_, s1_, ausser): return all(o is ausser or o["lane"] != l_ or min(o["s1"], s1_) - max(o["s0"], s0_) < 1 for o in C)
    def _weg_frei(c, ziel, s0_, s1_):
        st_ = 1 if ziel > c["lane"] else -1
        return all(_frei_k(l_, s0_, s1_, c) for l_ in range(c["lane"] + st_, ziel + st_, st_))
    def _randstueck(c, rechts):
        ss = sorted(c["segs"], key=lambda x: x["s0"])
        if rechts:
            for i_ in range(len(ss) - 1, 0, -1):
                if _dnk[ss[i_]["nodes"][0]]: return ss[i_:], ss[:i_]
        else:
            for i_ in range(len(ss) - 1):
                if _dnk[ss[i_]["nodes"][-1]]: return ss[:i_ + 1], ss[i_ + 1:]
        return None
    _pm = CFG.get("kompakt_paar_m", 5.5)
    # Perrons (s-Bereich, d-Bereich): ein Randstück rückt nie neben einen Perron (die Ebene dort gehört dem Perron)
    _plk = []
    for e_ in PLAT:
        _q = [project(xy(g_)) for g_ in e_.get("geometry", [])]
        if _q: _plk.append((min(q_[0] for q_ in _q), max(q_[0] for q_ in _q), min(q_[1] for q_ in _q), max(q_[1] for q_ in _q)))
    def _perron_nah(t0_, t1_, d_):
        return any(min(p_[1], t1_) - max(p_[0], t0_) > -30 and p_[2] - 15 < d_ < p_[3] + 15 for p_ in _plk)
    _smin_h = min(c["s0"] for c in C if _hpk(c)) if any(_hpk(c) for c in C) else CFG["s_min"]
    _smax_h = max(c["s1"] for c in C if _hpk(c)) if any(_hpk(c) for c in C) else CFG["s_max"]
    for _it in range(12):
        _H = [c for c in C if _hpk(c)]
        _done = False
        for a_ in sorted(_H, key=lambda c: -c["lane"]):
            # nächstes Hauptgleis darunter mit langer Überlappung (ohne Hauptgleis dazwischen)
            _cand = [c for c in _H if c["lane"] < a_["lane"] and min(c["s1"], a_["s1"]) - max(c["s0"], a_["s0"]) >= 150]
            for b_ in sorted(_cand, key=lambda c: -c["lane"]):
                o0, o1 = max(a_["s0"], b_["s0"]), min(a_["s1"], b_["s1"])
                if any(c is not a_ and c is not b_ and b_["lane"] < c["lane"] < a_["lane"] and min(c["s1"], o1) - max(c["s0"], o0) > 0 for c in _H):
                    continue
                _g = abs(d_at(a_, (o0 + o1) / 2) - d_at(b_, (o0 + o1) / 2))
                _soll = 1 if _g < _pm else 2                     # Ebenenabstand: benachbart bzw. höchstens doppelt
                if a_["lane"] - b_["lane"] <= _soll: continue
                for mv, ziel in ((b_, a_["lane"] - _soll), (a_, b_["lane"] + _soll)):
                    if _fest(mv): continue
                    if _weg_frei(mv, ziel, mv["s0"], mv["s1"]):
                        BUENDEL_KOMPAKT.append(("kette", mv["lane"], ziel, round(mv["s0"]), round(mv["s1"])))
                        mv["lane"] = ziel; _done = True; break
                    # Randstück ab der äussersten Weiche, nur an einem Ende, das den Plan verlässt
                    for rechts in (True, False):
                        if (rechts and mv["s1"] < _smax_h - 40) or (not rechts and mv["s0"] > _smin_h + 40): continue
                        rs_ = _randstueck(mv, rechts)
                        if not rs_ or not rs_[1]: continue
                        teil, rest = rs_
                        t0_, t1_ = min(x["s0"] for x in teil), max(x["s1"] for x in teil)
                        if t1_ - t0_ < 100 or not (o0 - 1 <= t0_ and t1_ <= o1 + 1): continue
                        if not _weg_frei(mv, ziel, t0_, t1_) or _perron_nah(t0_, t1_, d_at(mv, (t0_ + t1_) / 2)): continue
                        neu = dict(id=max(c["id"] for c in C) + 1, segs=teil, s0=t0_, s1=t1_, pts=np.vstack([x["p"] for x in teil]), lane=ziel)
                        neu["pts"] = neu["pts"][neu["pts"][:, 0].argsort()]
                        mv["segs"] = rest; mv["s0"] = min(x["s0"] for x in rest); mv["s1"] = max(x["s1"] for x in rest)
                        mv["pts"] = np.vstack([x["p"] for x in rest]); mv["pts"] = mv["pts"][mv["pts"][:, 0].argsort()]
                        C.append(neu)
                        KOMPAKT_HOME[teil[0]["nodes"][0] if rechts else teil[-1]["nodes"][-1]] = ziel    # Weiche auf der neuen Ebene
                        BUENDEL_KOMPAKT.append(("randstueck", mv["lane"], ziel, round(t0_), round(t1_)))
                        _done = True; break
                    if _done: break
                if _done: break
            if _done: break
        if not _done: break
    # Randstück zurück neben das Nachbargleis (2.12.2026, H1g Hägendorf: Mittelperron 3/4 braucht eine Ebene zwischen den
    # Gleisen, hinter dem Perron liegen sie in OSM wieder 4 m nebeneinander – Gl. 4 blieb zwei Ebenen tiefer bis an den Rand,
    # im Regionalplan eine Stufe bis Wangen): misst die OSM-Lücke über dem Randstück ab der äussersten Weiche < kompakt_paar_m,
    # rückt das Stück neben das Nachbargleis (wie «randstueck» oben, aber mit dem Abstand dort statt in der Mitte der Überlappung).
    # Nur wenn die Ebene dazwischen einem Mittelperron dieser beiden Gleise gehört.
    # cfg «randstueck_lokal».
    if CFG.get("randstueck_lokal", True):
        for _it in range(4):
            _H = [c for c in C if _hpk(c)]; _done = False
            for a_ in _H:
                for b_ in _H:
                    if b_ is a_ or abs(a_["lane"] - b_["lane"]) != 2: continue
                    for mv, ref_ in ((a_, b_), (b_, a_)):
                        if _fest(mv): continue
                        ziel = ref_["lane"] + (1 if mv["lane"] > ref_["lane"] else -1)
                        for rechts in (True, False):
                            if (rechts and mv["s1"] < _smax_h - 40) or (not rechts and mv["s0"] > _smin_h + 40): continue
                            rs_ = _randstueck(mv, rechts)
                            if not rs_ or not rs_[1]: continue
                            teil, rest = rs_
                            t0_, t1_ = min(x["s0"] for x in teil), max(x["s1"] for x in teil)
                            if t1_ - t0_ < 100 or not (ref_["s0"] - 1 <= t0_ and t1_ <= ref_["s1"] + 1): continue
                            _gl = [abs(d_at(mv, t_) - d_at(ref_, t_)) for t_ in np.linspace(t0_ + 5, t1_ - 5, 5)]
                            # nur wo die Ebene dazwischen einem Mittelperron der beiden Gleise gehört (sonst unverändert)
                            _r0, _r1 = min(x["s0"] for x in rest), max(x["s1"] for x in rest)
                            _mp = any(min(p_[1], _r1) - max(p_[0], _r0) > 0 and
                                      min(d_at(mv, (p_[0] + p_[1]) / 2), d_at(ref_, (p_[0] + p_[1]) / 2)) < (p_[2] + p_[3]) / 2 <
                                      max(d_at(mv, (p_[0] + p_[1]) / 2), d_at(ref_, (p_[0] + p_[1]) / 2)) for p_ in _plk)
                            # 21.12.2026 (T0 Parallel, Daniel h4tg/wzdm Eppenberg: «parallel bis zur Unterführung, erst danach
                            # aufspreizen»; REGELN 1.4): liegt zwischen den beiden Gleisen über ihre ganze gemeinsame Länge weder
                            # ein Gleis noch ein Perron (die zweite Ebene kommt nur vom OSM-Abstand in der Mitte), rückt das
                            # Randstück ebenso neben das Partnergleis, wenn die Doppelspur am Rand eng ist (die ersten drei von
                            # fünf Messpunkten ab dem Rand < kompakt_paar_m); gespreizt wird an der äussersten Weiche
                            _mid = (mv["lane"] + ref_["lane"]) // 2
                            _u0, _u1 = max(mv["s0"], ref_["s0"]), min(mv["s1"], ref_["s1"])
                            _leer = (not _mp and _frei_k(_mid, _u0, _u1, None) and
                                     not any(min(p_[1], _u1) - max(p_[0], _u0) > 0 and
                                             min(d_at(mv, (p_[0] + p_[1]) / 2), d_at(ref_, (p_[0] + p_[1]) / 2)) - 2 < (p_[2] + p_[3]) / 2 <
                                             max(d_at(mv, (p_[0] + p_[1]) / 2), d_at(ref_, (p_[0] + p_[1]) / 2)) + 2 for p_ in _plk))
                            if _mp:
                                if max(_gl) >= _pm: continue
                            elif _leer:
                                if max((_gl[2:] if rechts else _gl[:3])) >= _pm: continue
                                # gespreizt wird, wo OSM auseinandergeht (nach der Unterführung), nicht erst an der Weiche:
                                # das Randstück endet am letzten Stück ab dem Rand, das noch eng liegt
                                _tl = sorted(teil, key=lambda x: x["s0"], reverse=rechts); _k = 0
                                while _k < len(_tl) and abs(d_at(mv, (_tl[_k]["s0"] + _tl[_k]["s1"]) / 2) - d_at(ref_, (_tl[_k]["s0"] + _tl[_k]["s1"]) / 2)) < _pm: _k += 1
                                if _k < len(_tl):
                                    rest = rest + _tl[_k:]; teil = sorted(_tl[:_k], key=lambda x: x["s0"])
                                    t0_, t1_ = min(x["s0"] for x in teil), max(x["s1"] for x in teil)
                                    if t1_ - t0_ < 100: continue
                            else: continue
                            if not _weg_frei(mv, ziel, t0_, t1_) or _perron_nah(t0_, t1_, d_at(mv, (t0_ + t1_) / 2)): continue
                            neu = dict(id=max(c["id"] for c in C) + 1, segs=teil, s0=t0_, s1=t1_, pts=np.vstack([x["p"] for x in teil]), lane=ziel,
                                       ohne_nummer=True)          # Streckenstück hinter dem Perron: keine Gleisnummer (nur Perrongleise)
                            neu["pts"] = neu["pts"][neu["pts"][:, 0].argsort()]
                            mv["segs"] = rest; mv["s0"] = min(x["s0"] for x in rest); mv["s1"] = max(x["s1"] for x in rest)
                            mv["pts"] = np.vstack([x["p"] for x in rest]); mv["pts"] = mv["pts"][mv["pts"][:, 0].argsort()]
                            C.append(neu)
                            KOMPAKT_HOME[teil[0]["nodes"][0] if rechts else teil[-1]["nodes"][-1]] = ziel
                            BUENDEL_KOMPAKT.append(("randstueck_lokal", mv["lane"], ziel, round(t0_), round(t1_)))
                            _done = True; break
                        if _done: break
                    if _done: break
                if _done: break
            if not _done: break
    # Doppelspur am Planrand (R5b, 2.12.2026, REGELN 1.4, Daniel zu Rothrist West: «die zwei 450er auf Doppelspurabstand»,
    # ohne Handlinien): zwei Hauptgleise derselben Linie, die denselben Planrand im Doppelspurabstand (OSM < kompakt_paar_m)
    # erreichen, liegen dort auf benachbarten Ebenen, auch wenn weiter innen Gleise zwischen sie treten (Rothrist: die 400
    # mündet zwischen die 450er). Das Randstück reicht vom Rand über die Spurwechsel der Doppelspur (Weichen, deren Schräge
    # nur zum Partnergleis führt) bis zur ersten anderen Weiche; dort wechselt es die Ebene. Nur wenn die Zielebene im
    # ganzen Randstück frei ist. cfg «doppelspur_rand» (Standard an).
    if CFG.get("doppelspur_rand", True):
        _diag_an = collections.defaultdict(list)
        for sg in segs:
            if not sg["flat"]:
                _diag_an[sg["nodes"][0]].append(sg["nodes"][-1]); _diag_an[sg["nodes"][-1]].append(sg["nodes"][0])
        for _it in range(4):
            _H = [c for c in C if _hpk(c)]; _done = False
            for a_ in _H:
                for b_ in _H:
                    if b_ is a_ or abs(a_["lane"] - b_["lane"]) < 2 or _fest(a_): continue
                    _bn = {n_ for sg in b_["segs"] for n_ in sg["nodes"]}
                    for rechts in (True, False):
                        # Linie am Rand: ref des äussersten Stücks mit ref (eine Kette kann innen die Linie wechseln)
                        _rr = lambda c: next((sg["tags"].get("ref") for sg in sorted(c["segs"], key=lambda x: x["s0"], reverse=rechts) if sg["tags"].get("ref")), None)
                        if _rr(a_) is None or _rr(a_) != _rr(b_): continue
                        # welches Gleis rückt: die Gleise, die weiter innen zwischen die beiden treten, kommen von einer Seite
                        # her (Rothrist: 400 von unten, kreuzt das untere 450er-Gleis) – das Gleis auf dieser Seite bleibt
                        # (Fixpunkt, die Strecke kreuzt es), das andere rückt; kommen sie nicht eindeutig von einer Seite, nichts
                        lo_l, hi_l = sorted((a_["lane"], b_["lane"]))
                        _zw = [c for c in _H if lo_l < c["lane"] < hi_l and c is not a_ and c is not b_]
                        if not _zw: continue
                        _ek = lambda c: (-c["s1"] if rechts else c["s0"])          # Abstand vom Rand: die vordersten zählen
                        _zw = [c for c in _zw if _ek(c) <= min(_ek(o) for o in _zw) + 100]
                        _seiten = set()
                        for c in _zw:
                            e_ = max(c["segs"], key=lambda x: x["s1"]) if rechts else min(c["segs"], key=lambda x: x["s0"])
                            n_ = e_["nodes"][-1] if rechts else e_["nodes"][0]
                            if n_ not in SD: _seiten.add(0); continue
                            s_n = SD[n_][0]; da_, db_ = d_at(a_, s_n), d_at(b_, s_n)
                            # Herkunft: der Knoten selbst oder das ferne Ende der Schräge(n), die dort ansetzen (seitlicher Zulauf)
                            # nur Gleise, die dort seitlich von aussen zulaufen (Abgang aus dem Plan, Rothrist 400) – sonst
                            # (Gleise aus Weichen im Bahnhof) bleibt es bei R1c (Olten unverändert)
                            if not any(x_["cut0"] or x_["cut1"] for x_ in segs if not x_["flat"] and n_ in (x_["nodes"][0], x_["nodes"][-1])):
                                _seiten.add(0); continue
                            _ds = [SD[n_][1]] + [SD[m_][1] for m_ in _diag_an.get(n_, []) if m_ in SD]
                            _sx = {1 if d_ > max(da_, db_) else -1 if d_ < min(da_, db_) else 0 for d_ in _ds} - {0}
                            _seiten.add(_sx.pop() if len(_sx) == 1 else 0)
                        if len(_seiten) != 1 or 0 in _seiten: continue
                        if (a_["lane"] - b_["lane"]) * next(iter(_seiten)) > 0: continue   # a_ liegt auf der Herkunftsseite: bleibt
                        # beide erreichen den Planrand: ihr äusserstes Stück ist dort abgeschnitten (Ausschnittsgrenze)
                        if not all((max(c["segs"], key=lambda x: x["s1"])["cut1"] if rechts else min(c["segs"], key=lambda x: x["s0"])["cut0"])
                                   for c in (a_, b_)): continue
                        s_r = min(a_["s1"], b_["s1"]) - 5 if rechts else max(a_["s0"], b_["s0"]) + 5
                        if abs(d_at(a_, s_r) - d_at(b_, s_r)) >= _pm: continue
                        ss = sorted(a_["segs"], key=lambda x: x["s0"], reverse=rechts)
                        teil = []
                        for sg in ss:
                            teil.append(sg)
                            inn_ = sg["nodes"][0] if rechts else sg["nodes"][-1]
                            dg_ = _diag_an.get(inn_, [])
                            if not dg_: continue
                            if all(m_ in _bn for m_ in dg_): continue      # Spurwechsel der Doppelspur: Randstück geht weiter
                            break
                        else:
                            continue
                        if len(teil) == len(ss): continue
                        # Ende des Randstücks = Knoten mit fremder Schräge; das Stück bis dahin gehört dazu, nicht weiter
                        letzte_ = teil[-1]; inn_ = letzte_["nodes"][0] if rechts else letzte_["nodes"][-1]
                        if not all(m_ in _bn for m_ in _diag_an.get(inn_, [])):
                            teil = teil[:-1]
                            if not teil: continue
                        rest = [sg for sg in a_["segs"] if sg not in teil]
                        t0_, t1_ = min(x["s0"] for x in teil), max(x["s1"] for x in teil)
                        ziel = b_["lane"] + (1 if a_["lane"] > b_["lane"] else -1)
                        if not _weg_frei(a_, ziel, t0_, t1_): continue
                        neu = dict(id=max(c["id"] for c in C) + 1, segs=teil, s0=t0_, s1=t1_, pts=np.vstack([x["p"] for x in teil]), lane=ziel)
                        neu["pts"] = neu["pts"][neu["pts"][:, 0].argsort()]
                        a_["segs"] = rest; a_["s0"] = min(x["s0"] for x in rest); a_["s1"] = max(x["s1"] for x in rest)
                        a_["pts"] = np.vstack([x["p"] for x in rest]); a_["pts"] = a_["pts"][a_["pts"][:, 0].argsort()]
                        C.append(neu)
                        KOMPAKT_HOME[teil[-1]["nodes"][0] if rechts else teil[-1]["nodes"][-1]] = ziel     # Weiche auf der Ebene des Randstücks
                        BUENDEL_KOMPAKT.append(("doppelspur_rand", a_["lane"], ziel, round(t0_), round(t1_)))
                        _done = True; break
                    if _done: break
                if _done: break
            if not _done: break
    # Doppelspur hinter dem Bahnhofkopf (REGELN 1.4 «danach wieder 1 Ebene», 25.12.2026, Daniel «grosse Abstände» in den neuen Teilen;
    # Baden Ost, Mägenwil Ost): zwischen den beiden Gleisen lag ein Perrongleis, das in eines von ihnen wieder einmündet. Dieses Gleis
    # läuft ab der Einmündung auf der Ebene neben dem Partnergleis weiter, über die Spurwechsel der Doppelspur bis an den Rand.
    _an_k = collections.defaultdict(list)
    for sg in segs:
        if not sg["flat"]: _an_k[sg["nodes"][0]].append(sg["nodes"][-1]); _an_k[sg["nodes"][-1]].append(sg["nodes"][0])
    def _ziel_kn(n0):                               # Gleisknoten am andern Ende der Schrägen ab n0 (auch durch die Mitte eines doppelten Spurwechsels)
        fl_ = {n_ for c in C for x in c["segs"] for n_ in (x["nodes"][0], x["nodes"][-1])}; out, st, ges = set(), [n0], set()
        while st:
            n_ = st.pop(); ges.add(n_)
            for m_ in _an_k.get(n_, []):
                if m_ in fl_: out.add(m_)
                elif m_ not in ges: st.append(m_)
        return out - {n0}
    for _it in range(0 if _HAND_KN else 4):                  # nicht neben Handlinien
        _H = [c for c in C if _hpk(c)]; _done = False
        for a_, b_, rechts in ((a, b, r) for a in _H for b in _H for r in (True, False)):
            if a_ is b_ or abs(a_["lane"] - b_["lane"]) < 2 or _fest(a_): continue
            rand_ = lambda c: (max(c["segs"], key=lambda x: x["s1"]) if rechts else min(c["segs"], key=lambda x: x["s0"]))
            if rand_(a_)["tags"].get("ref") is None or rand_(a_)["tags"].get("ref") != rand_(b_)["tags"].get("ref"): continue
            if rand_(a_)["tags"].get("usage") != rand_(b_)["tags"].get("usage"): continue      # Nebengleis neben der Strecke (Killwangen Gl. 2): nicht ihr Partner
            if (min(a_["s1"], b_["s1"]) < _smax_h - 60) if rechts else (max(a_["s0"], b_["s0"]) > _smin_h + 60): continue
            s_r = min(a_["s1"], b_["s1"]) - 5 if rechts else max(a_["s0"], b_["s0"]) + 5
            if abs(d_at(a_, s_r) - d_at(b_, s_r)) >= 6.5: continue
            _bn = {n_ for sg in b_["segs"] for n_ in sg["nodes"]}; st_ = 1 if b_["lane"] > a_["lane"] else -1
            ss = sorted(a_["segs"], key=lambda x: x["s0"], reverse=rechts); teil = []; kn_ = None
            for sg in ss[:-1]:
                teil.append(sg); inn_ = sg["nodes"][0] if rechts else sg["nodes"][-1]
                if _ziel_kn(inn_) <= _bn | {n_ for x in ss for n_ in x["nodes"]} and not any(inn_ in (x["nodes"][0], x["nodes"][-1]) for c in C if c is not a_ for x in c["segs"]): continue
                kn_ = inn_; break
            if kn_ is None: continue
            _e = lambda c: max(c["segs"], key=lambda x: x["s1"])["nodes"][-1] if rechts else min(c["segs"], key=lambda x: x["s0"])["nodes"][0]
            # die Einmündung kommt von innen, aus einem Bahnhofgleis (ab 150 m) zwischen den beiden
            innen_ = [c for c in C if c is not a_ and c is not b_ and c["s1"] - c["s0"] >= 150 and 0 < (c["lane"] - a_["lane"]) * st_ < (b_["lane"] - a_["lane"]) * st_ and
                      ({_e(c)} & ({kn_} | _ziel_kn(kn_)))]
            if not innen_: continue
            t0_, t1_ = min(x["s0"] for x in teil), max(x["s1"] for x in teil); ziel = b_["lane"] - st_
            if not _weg_frei(a_, ziel, t0_, t1_): continue
            rest = [sg for sg in a_["segs"] if not any(sg is x for x in teil)]
            neu = dict(id=max(c["id"] for c in C if isinstance(c["id"], int)) + 1, segs=teil, s0=t0_, s1=t1_, pts=np.vstack([x["p"] for x in teil]), lane=ziel, ohne_nummer=True)
            neu["pts"] = neu["pts"][neu["pts"][:, 0].argsort()]
            a_["segs"] = rest; a_["s0"] = min(x["s0"] for x in rest); a_["s1"] = max(x["s1"] for x in rest)
            a_["pts"] = np.vstack([x["p"] for x in rest]); a_["pts"] = a_["pts"][a_["pts"][:, 0].argsort()]
            C.append(neu); KOMPAKT_HOME[kn_] = ziel; BUENDEL_KOMPAKT.append(("rueckkehr", a_["lane"], ziel, round(t0_), round(t1_)))
            print(f"REGELN 1.4 Doppelspur ab der Einmündung wieder eng: Ebene {a_['lane']} -> {ziel}, s {t0_:.0f}..{t1_:.0f}")
            _done = True; break
        if not _done: break
    # kurze Stücke (≤ 200 m, keine Hauptgleise), die über Schrägen oder direkt an einem verschobenen Gleis hängen und deren
    # Nachbarn alle auf einer Seite liegen, rücken auf die nächste Nachbarebene (sonst Badewanne, Aarau West Way 34012966)
    if BUENDEL_KOMPAKT:
        _n2ck = collections.defaultdict(list)
        for c in C:
            for sg in c["segs"]:
                for n_ in (sg["nodes"][0], sg["nodes"][-1]): _n2ck[n_].append(c)
        _dgk = collections.defaultdict(list)
        for sg in segs:
            if not sg["flat"]: _dgk[sg["nodes"][0]].append(sg["nodes"][-1]); _dgk[sg["nodes"][-1]].append(sg["nodes"][0])
        _bewegt = {k_[2] for k_ in BUENDEL_KOMPAKT if k_[0] in ("kette", "randstueck")}       # neue Ebenen der verschobenen Gleise
        for c in C:
            if _hpk(c) or c["s1"] - c["s0"] > 200 or _fest(c): continue
            en_ = {n_ for sg in c["segs"] for n_ in (sg["nodes"][0], sg["nodes"][-1])}
            nb_ = {id(o): o for n_ in en_ for o in _n2ck[n_] + [x for m_ in _dgk.get(n_, []) for x in _n2ck[m_]] if o is not c}
            ls_ = sorted({o["lane"] for o in nb_.values()})
            if len(nb_) < 2 or not any(_hpk(o) and o["lane"] in _bewegt for o in nb_.values()): continue
            if not (all(l_ > c["lane"] for l_ in ls_) or all(l_ < c["lane"] for l_ in ls_)): continue
            ziel = min(ls_, key=lambda l_: abs(l_ - c["lane"]))
            if all(x is c or x["lane"] != ziel or min(x["s1"], c["s1"]) - max(x["s0"], c["s0"]) < 1 or id(x) in nb_ for x in C):
                BUENDEL_KOMPAKT.append(("mitzug", c["lane"], ziel, round(c["s0"]), round(c["s1"]))); c["lane"] = ziel
    if BUENDEL_KOMPAKT: print("R1c Bündel kompakt:", BUENDEL_KOMPAKT)

# F10 Badewanne (Solothurn 26.10.2026): ein kurzes waagrechtes Stück ohne Nummer, das über Schrägen an beiden Enden mit
# Ketten auf Ebenen derselben Seite verbunden ist (hinunter und gleich wieder hinauf), kommt auf die nähere dieser Ebenen,
# wenn sie dort frei ist (Berühren und kurze Überlappung mit den verbundenen Ketten erlaubt). cfg «f10»: false = aus.
if CFG.get("f10", True):
    _n2c = {}; _n2cs = collections.defaultdict(list)
    for c in C:
        for sg in c["segs"]:
            for n_ in sg["nodes"]:
                _n2c.setdefault(n_, c)
                if not _n2cs[n_] or _n2cs[n_][-1] is not c: _n2cs[n_].append(c)
    _diag = collections.defaultdict(list)
    for sg in segs:
        if not sg["flat"]: _diag[sg["nodes"][0]].append(sg["nodes"][-1]); _diag[sg["nodes"][-1]].append(sg["nodes"][0])
    for c in C:
        if c["s1"] - c["s0"] > CFG.get("f10_m", 150) or any(sg["ref"] for sg in c["segs"]): continue
        en_ = {n_ for sg in c["segs"] for n_ in (sg["nodes"][0], sg["nodes"][-1])}
        nb_ = [_n2c[m_] for n_ in en_ for m_ in _diag.get(n_, []) if m_ in _n2c and _n2c[m_] is not c] + \
              [o for n_ in en_ for o in _n2cs.get(n_, []) if o is not c]          # auch direkt am selben Knoten
        if len(nb_) < 2: continue
        # nur echte Badewanne: das Stück hängt an seinen Enden direkt (gerade) an den Nachbarn; hängen Schrägen daran,
        # ist es ein Verbindungs- oder Kreuzungsstück (Olten 26.10.: sonst 120°-Haken)
        if any(not sg["flat"] for sg in segs if {sg["nodes"][0], sg["nodes"][-1]} & en_ and sg not in c["segs"]): continue
        ls_ = sorted({o["lane"] for o in nb_})
        if not (all(l_ > c["lane"] for l_ in ls_) or all(l_ < c["lane"] for l_ in ls_)): continue
        ziel = min(ls_, key=lambda l_: abs(l_ - c["lane"]))
        ok_ = all(x is c or x["lane"] != ziel or min(x["s1"], c["s1"]) - max(x["s0"], c["s0"]) < 1 or (x in nb_) for x in C)
        if ok_:
            if ARGS.dbg: print("F10", c["lane"], "->", ziel, [sg["way"] for sg in c["segs"]][:3])
            c["lane"] = ziel

# REGELN 1.8 (2.1.2027, Pins v37l Chur, md5o Reichenau-Tamins: «Kurve weg und zurück», «Badewanne»): dasselbe, wenn das Gleis dazwischen über
# Schrägen hängt. Ein Weg ohne Weiche zwischen zwei Gleisen (Knoten mit genau zwei Stücken) verlässt den Bereich ihrer beiden Ebenen
# nicht: ein kurzes Stück darauf kommt auf die nähere der beiden, wenn sie dort frei ist. Kein Schalter.
def _wege_ohne_weiche():
    """Wege [(Knoten…), (Stücke…)] zwischen zwei Knoten, die keine reinen Zwischenknoten sind; nur Wege mit mindestens einer Schrägen."""
    an = collections.defaultdict(list)
    for sg in segs: an[sg["nodes"][0]].append(sg); an[sg["nodes"][-1]].append(sg)
    zw = lambda n: len(an[n]) == 2 and not any(sg["cut0"] or sg["cut1"] for sg in an[n])
    weg_, ges_ = [], set()
    for n0 in an:
        if zw(n0): continue
        for s0_ in an[n0]:
            if s0_["id"] in ges_: continue
            kn_, st_, n, sg = [n0], [], n0, s0_
            while True:
                n = sg["nodes"][-1] if sg["nodes"][0] == n else sg["nodes"][0]; kn_.append(n); st_.append(sg); ges_.add(sg["id"])
                if not zw(n) or len(st_) > 40: break
                sg = next((x for x in an[n] if x is not sg), None)
                if sg is None: break
            if len(st_) > 1 and not zw(n) and any(not x["flat"] for x in st_): weg_.append((kn_, st_))
    return weg_
def _badewanne_schraeg():
    kette = {sg["id"]: c for c in C for sg in c["segs"]}
    an_k = collections.defaultdict(list)
    for c in C:
        for sg in c["segs"]:
            for n in sg["nodes"]: an_k[n].append(c)
    for kn_, st_ in _wege_ohne_weiche():
        innen = list({id(kette[x["id"]]): kette[x["id"]] for x in st_ if x["id"] in kette}.values()); ids_ = {x["id"] for x in st_}
        if not innen or any(c["s1"] - c["s0"] > 150 or any(sg["ref"] or sg["id"] not in ids_ for sg in c["segs"]) for c in innen): continue
        rand_ = [[c for c in an_k[n] if c not in innen] for n in (kn_[0], kn_[-1])]
        if not all(rand_): continue
        la_, lb_ = (max(r, key=lambda c: c["s1"] - c["s0"])["lane"] for r in rand_)
        for c in innen:
            if min(la_, lb_) <= c["lane"] <= max(la_, lb_): continue
            ziel = max(la_, lb_) if c["lane"] > max(la_, lb_) else min(la_, lb_)
            if all(x is c or x["lane"] != ziel or min(x["s1"], c["s1"]) - max(x["s0"], c["s0"]) < 1 for x in C):
                print(f"REGELN 1.8 Badewanne: Ways {sorted({x['way'] for x in c['segs']})} Ebene {c['lane']} -> {ziel}"); c["lane"] = ziel
if CFG.get("f10", True): _badewanne_schraeg()

# REGELN 1.4 (Daniel 24.12.2026, Zweisimmen k6rc: «zwei Abstände zwischen 6 und 7 ist viel Luft»): eine Ebene, auf der nur kurze
# Verbindungsstücke liegen (ohne Nummer, beidseits angeschlossen, höchstens LEER_M), wird eingespart. Jedes Stück rückt auf die
# Nachbarebene eines Gleises, an dem es hängt, wenn dort Platz ist. Sonst steigt die Strecke unnötig in Stufen, und zwischen den
# Perrongleisen bleibt eine leere Ebene. Nur wo ein Streckengleis auf der Ebene liegt (Depotfächer bleiben), nicht neben Handlinien (feste Ebenen). Kein Schalter.
LEER_M = 60.0
def _leere_ebene():
    an = collections.defaultdict(list)
    for sg in segs: an[sg["nodes"][0]].append(sg); an[sg["nodes"][-1]].append(sg)
    kn = collections.defaultdict(list)
    for c in C:
        for sg in c["segs"]: kn[sg["nodes"][0]].append(c); kn[sg["nodes"][-1]].append(c)
    kurz = lambda c: c["s1"] - c["s0"] <= LEER_M and not any(sg["ref"] or sg["cut0"] or sg["cut1"] for sg in c["segs"]) \
        and all(len(an[n]) > 1 for n in _enden(c))
    def _enden(c): return (min(c["segs"], key=lambda x: x["s0"])["nodes"][0], max(c["segs"], key=lambda x: x["s1"])["nodes"][-1])
    for l_ in sorted({c["lane"] for c in C}):
        L_ = [c for c in C if c["lane"] == l_]
        if not all(kurz(c) for c in L_) or not any(sg["pax"] and not sg["tags"].get("service") for c in L_ for sg in c["segs"]): continue
        ziel = {}
        for c in L_:
            direkt = [o for n in _enden(c) for o in kn[n] if o is not c]                # am selben Knoten
            ueber, st_, ges_ = [], list(_enden(c)), set()                                # über Schrägen, auch mehrere hintereinander
            while st_:
                n = st_.pop()
                if n in ges_: continue
                ges_.add(n)
                for sg in an[n]:
                    if sg["flat"]: continue
                    m_ = sg["nodes"][-1 if sg["nodes"][0] == n else 0]
                    if kn[m_]: ueber += [o for o in kn[m_] if o is not c]
                    else: st_.append(m_)
            for z_ in (l_ + 1, l_ - 1):
                if not any(o["lane"] == z_ for o in direkt + ueber): continue
                if all(o in direkt or o["lane"] != z_ or min(o["s1"], c["s1"]) - max(o["s0"], c["s0"]) < -CFG["lane_gap_m"] for o in C if o is not c):
                    ziel[id(c)] = z_; break
            else: break
        if len(ziel) < len(L_): continue
        for c in L_: c["lane"] = ziel[id(c)]
        for c in C: c["lane"] -= c["lane"] > l_
        for n, v in list(KOMPAKT_HOME.items()): KOMPAKT_HOME[n] = v - (v > l_)
        print(f"REGELN 1.4 leere Ebene {l_} eingespart: Ways {sorted({sg['way'] for c in L_ for sg in c['segs']})}")
        return True
    return False
# REGELN 1.4 (Daniel, Solothurn obvq/e058: «übergrosser Abstand zwischen Gl. 2 und 3»): liegt zwischen zwei Perrongleisen mehr als die
# eine Ebene für Perron oder Nebengleis, wird eine Ebene mit nur Nebengleisen eingespart, wenn jedes ihrer Gleise neben den
# Gleisen der Nachbarebene Platz hat. Nicht neben Handlinien (feste Ebenen). Kein Schalter.
def _nebenebene():
    perr = [c for c in C if c["s1"] - c["s0"] > 100 and any(sg["pax"] and sg["ref"] and not sg["cut0"] and not sg["cut1"] for sg in c["segs"])]
    haengt = collections.defaultdict(set)                 # Ketten, die über Schrägen zusammenhängen
    kn = collections.defaultdict(list)
    for c in C:
        for sg in c["segs"]:
            for n in (sg["nodes"][0], sg["nodes"][-1]): kn[n].append(c)
    an = collections.defaultdict(list)
    for sg in segs:
        if not sg["flat"]: an[sg["nodes"][0]].append(sg["nodes"][-1]); an[sg["nodes"][-1]].append(sg["nodes"][0])
    for c in C:
        st_, ges_ = [n for sg in c["segs"] for n in (sg["nodes"][0], sg["nodes"][-1])], set()
        while st_:
            n = st_.pop()
            if n in ges_: continue
            ges_.add(n); haengt[id(c)] |= {id(o) for o in kn[n]}; st_ += an[n]
    _enden = lambda c: (min(c["segs"], key=lambda x: x["s0"])["nodes"][0], max(c["segs"], key=lambda x: x["s1"])["nodes"][-1])
    # kurzes Stück einer Weichenverbindung: beidseits angeschlossen (Solothurn 251195483, Gl. 3 → 2)
    _stueck = lambda o: len(o["segs"]) == 1 and o["s1"] - o["s0"] <= 80 and not (o["segs"][0]["cut0"] or o["segs"][0]["cut1"]) and all(an.get(n) or any(k is not o for k in kn[n]) for n in _enden(o))
    for l_ in sorted({c["lane"] for c in C}):
        L_ = [c for c in C if c["lane"] == l_]
        if any(sg["pax"] for c in L_ for sg in c["segs"]): continue
        paar = [(a, b) for a in perr for b in perr if a["lane"] < l_ < b["lane"] and b["lane"] - a["lane"] >= 3
                and min(a["s1"], b["s1"]) - max(a["s0"], b["s0"]) > 100
                and not any(a["lane"] < c["lane"] < b["lane"] and c in perr and min(c["s1"], b["s1"], a["s1"]) - max(c["s0"], b["s0"], a["s0"]) > 0 for c in C)]
        if not paar: continue
        ziel, schraege_ = {}, []
        for c in L_:
            for z_ in (l_ - 1, l_ + 1):
                eng_ = [o for o in C if o is not c and o["lane"] == z_ and min(o["s1"], c["s1"]) - max(o["s0"], c["s0"]) >= (0 if id(o) in haengt[id(c)] else -CFG["lane_gap_m"])]
                if all(_stueck(o) and set(_enden(o)) & set(_enden(c)) for o in eng_):
                    ziel[id(c)] = z_; schraege_ += eng_; break
            else: break
        if ARGS.dbg: print("1.4 Nebenebene", l_, len(L_), len(ziel))
        if len(ziel) < len(L_): continue
        for o in schraege_:                               # das Verbindungsstück läuft als Schräge durch, das Nebengleis zweigt daran ab
            for sg in o["segs"]: sg["flat"] = False
        C[:] = [c for c in C if not any(c is o for o in schraege_)]
        for c in L_: c["lane"] = ziel[id(c)]
        for c in C: c["lane"] -= c["lane"] > l_
        for n, v in list(KOMPAKT_HOME.items()): KOMPAKT_HOME[n] = v - (v > l_)
        print(f"REGELN 1.4 Ebene {l_} zwischen Perrongleisen eingespart: Ways {sorted({sg['way'] for c in L_ for sg in c['segs']})}")
        return True
    return False
# REGELN 1.4/2.7 (F4, Sagliains): liegen auf einer Ebene nur Weichenverbindungen zwischen den beiden Nachbarebenen, sind sie Schrägen und
# die Ebene fällt weg. Sonst blieb zwischen Strecke und Nebengleis eine leere Ebene, und die beiden liefen ausserhalb des Bahnhofs im
# anderen Abstand weiter als im Bahnhof. Nicht neben Handlinien (feste Ebenen). Kein Schalter.
VERB_M, VERB_EB = 150.0, 4
def _mittelperron(la_, lb_):
    """liegt ein Perron zwischen einem Gleis der Ebene la_ und einem der Ebene lb_? Dann gehört die Ebene dazwischen dem Perron"""
    def _quer(l_, s_):                                    # Querlagen der Gleise dieser Ebene bei s_
        for c in C:
            if c["lane"] != l_: continue
            for sg in c["segs"]:
                for a_, b_ in zip(sg["nodes"], sg["nodes"][1:]):
                    (sa_, da_), (sb_, db_) = SD[a_][:2], SD[b_][:2]
                    if min(sa_, sb_) <= s_ <= max(sa_, sb_) and sa_ != sb_: yield da_ + (db_ - da_) * (s_ - sa_) / (sb_ - sa_)
    for e_ in PLAT:
        q_ = [project(xy(g_)) for g_ in e_.get("geometry", [])]
        if not q_ or e_["id"] in PLAT_FREMD: continue
        s_, d_ = (float(np.mean([p_[i_] for p_ in q_])) for i_ in (0, 1))
        a_, b_ = ([x_ - d_ for x_ in _quer(l_, s_) if abs(x_ - d_) < 12] for l_ in (la_, lb_))
        if any(x_ * y_ < 0 for x_ in a_ for y_ in b_): return True
    return False
NAEHER = []                # Gleise, die durch «weit» näher gerückt sind: ihre Weichenstrassen behalten eigenen Platz
def _verbindungsebene(weit=False):
    kn = collections.defaultdict(list)
    for c in C:
        for sg in c["segs"]:
            for n in (sg["nodes"][0], sg["nodes"][-1]): kn[n].append(c)
    for l_ in sorted({c["lane"] for c in C})[1:-1]:
        L_ = [c for c in C if c["lane"] == l_]
        def verb(c):
            if len(c["segs"]) != 1 or c["s1"] - c["s0"] > VERB_M: return False
            sg = c["segs"][0]
            if sg["pax"] and weit or sg["ref"] or sg["cut0"] or sg["cut1"]: return False
            # an den Enden hängt nur das Gleis der Nachbarebene, keine Schräge in eine andere Ebene (Jor, Les Cases: dort ist das Stück
            # ein eigenes Gleis mit Weiche)
            for n in (sg["nodes"][0], sg["nodes"][-1]):
                l0_ = {o["lane"] for o in kn[n] if o is not c}; st_, ges_ = [n], set()
                while st_:                                        # auch über mehrere Schrägen hintereinander
                    q_ = st_.pop(); ges_.add(q_)
                    for x in segs:
                        if x is sg or x["flat"] or q_ not in (x["nodes"][0], x["nodes"][-1]): continue
                        m_ = x["nodes"][-1 if x["nodes"][0] == q_ else 0]
                        if m_ in ges_: continue
                        if {o["lane"] for o in kn[m_]} - l0_: return False
                        if not kn[m_]: st_.append(m_)
            e_ = [{o["lane"] - l_ for o in kn[n] if o is not c} for n in (sg["nodes"][0], sg["nodes"][-1])]
            if weit: return all(e_) and (min(e_[0]) > 0 > max(e_[1]) or max(e_[0]) < 0 < min(e_[1]))
            # Verbindung zweier Streckengleise (2.1.2027, Pin kmc1 Domat/Ems «sehr breiter Abstand»): auch über mehr als eine Ebene, sie ist immer eine Schräge
            if sg["pax"]: return all(len(x_) == 1 for x_ in e_) and min(e_[0]) * min(e_[1]) < 0
            return (1 in e_[0] and -1 in e_[1]) or (-1 in e_[0] and 1 in e_[1])
        if not all(map(verb, L_)) or _mittelperron(l_ - 1, l_ + 1): continue
        rueck_ = 1
        if weit:
            # REGELN 1.4 (Pin czbp Aarau: «übergrosser Abstand von 1 nach oben»): dazwischen liegen auf den Nachbarebenen nur Gleise an
            # anderer Stelle (Stumpen weiter vorn). Die Nebengleise jenseits rücken um alle Ebenen näher, die neben ihnen frei sind.
            oben_ = [o for o in C if o["lane"] > l_]; unten_ = [o for o in C if o["lane"] < l_]
            if any(sg["pax"] for o in oben_ for sg in o["segs"]): continue        # nur ein Bündel aus Nebengleisen rückt
            frei_ = lambda k_: not any(o["lane"] - k_ == u["lane"] and min(o["s1"], u["s1"]) - max(o["s0"], u["s0"]) > -CFG["lane_gap_m"] for o in oben_ for u in unten_)
            while frei_(rueck_ + 1) and min(o["lane"] for o in oben_) - rueck_ - 1 > min(u["lane"] for u in unten_): rueck_ += 1
            if rueck_ < 2: continue
        # keine lange Schräge (über VERB_EB Ebenen) läuft über die Ebene hinweg: im Weichenkopf eines grossen Bahnhofs (Bern) schöbe die gesparte Ebene alle
        # diese Schrägen zusammen, und an anderer Stelle entstünde ein loses Ende
        if any(not x["flat"] and o["lane"] < l_ < u["lane"] and u["lane"] - o["lane"] > VERB_EB for x in segs
               for a_, b_ in ((x["nodes"][0], x["nodes"][-1]), (x["nodes"][-1], x["nodes"][0])) for o in kn[a_] for u in kn[b_]): continue
        for c in L_: c["segs"][0]["flat"] = False
        C[:] = [c for c in C if c["lane"] != l_]
        if weit: NAEHER.extend(o for o in C if o["lane"] == min(x["lane"] for x in oben_))
        for c in C: c["lane"] -= rueck_ * (c["lane"] > l_)
        for n, v in list(KOMPAKT_HOME.items()): KOMPAKT_HOME[n] = v - rueck_ * (v > l_)
        print(f"REGELN 1.4 Ebene {l_}{f' bis {l_ - rueck_ + 1}' if weit else ''} nur mit Weichenverbindungen eingespart: Ways {sorted(c['segs'][0]['way'] for c in L_)}")
        return True
    return False
# REGELN 1.4 (Daniel 24.12.2026, Pin 227n Zweisimmen: «dieses Gleis könnte ja einfach geradeaus, mit DKW so wie sie ist»): ein kurzes Stück
# Streckengleis, das ohne Weiche über eine Schräge in ein Gleis der Nachbarebene weiterläuft, liegt auf dessen Ebene, wenn dort
# Platz ist. Das Gleis läuft so gerade durch, statt vor der DKW auszuweichen und dahinter zurückzukommen. Nicht neben Handlinien.
def _fahrweg_gerade():
    _enden_g = lambda c: (min(c["segs"], key=lambda x: x["s0"])["nodes"][0], max(c["segs"], key=lambda x: x["s1"])["nodes"][-1])
    an = collections.defaultdict(list); kn = collections.defaultdict(list)
    for sg in segs: an[sg["nodes"][0]].append(sg); an[sg["nodes"][-1]].append(sg)
    for c in C:
        for sg in c["segs"]: kn[sg["nodes"][0]].append(c); kn[sg["nodes"][-1]].append(c)
    for c in C:
        if c["s1"] - c["s0"] > LEER_M or not all(sg["pax"] and not (sg["ref"] or sg["cut0"] or sg["cut1"]) for sg in c["segs"]): continue
        for n in _enden_g(c):
            dg_ = [x for x in an[n] if not x["flat"]]
            if len(an[n]) != 2 or len(dg_) != 1 or not dg_[0]["pax"]: continue
            m_ = dg_[0]["nodes"][-1 if dg_[0]["nodes"][0] == n else 0]
            # verzweigt sich das Gleis dort über eine zweite Schräge in ein weiteres Gleis (Zweisimmen Gl. 7/8), zählt auch dieses
            m2_ = [m_] + [x["nodes"][-1 if x["nodes"][0] == m_ else 0] for x in an[m_] if x is not dg_[0] and not x["flat"] and x["pax"]]
            o_ = [o for q_ in m2_ for o in kn[q_] if o is not c and abs(o["lane"] - c["lane"]) == 1 and o["s1"] - o["s0"] > c["s1"] - c["s0"]]
            o_ = list({id(o): o for o in o_}.values())
            if len(o_) != 1: continue
            lo_, hi_ = min(c["s0"], dg_[0]["s0"]), max(c["s1"], dg_[0]["s1"])
            if any(x is not c and x is not o_[0] and x["lane"] == o_[0]["lane"] and min(x["s1"], hi_) - max(x["s0"], lo_) > -CFG["lane_gap_m"] for x in C): continue
            print(f"REGELN 1.4 Fahrweg gerade: Ways {[sg['way'] for sg in c['segs']]} Ebene {c['lane']} -> {o_[0]['lane']}")
            c["lane"] = o_[0]["lane"]
            # die Schräge durch eine DKW auf diesem Gleis läuft gerade weiter: ihr Zwischenknoten liegt neben dem Gleis, nicht darauf
            for q_ in {q for sg in c["segs"] for q in (sg["nodes"][0], sg["nodes"][-1]) if len(an[q]) == 4}:
                for x in an[q_]:
                    z_ = x["nodes"][-1 if x["nodes"][0] == q_ else 0]
                    if x["flat"] or kn[z_] or len(an[z_]) != 2: continue
                    y_ = next(y for y in an[z_] if y is not x)
                    fern_ = {o["lane"] for o in kn[y_["nodes"][-1 if y_["nodes"][0] == z_ else 0]]}
                    if not y_["flat"] and len(fern_) == 1 and abs(min(fern_) - c["lane"]) > 1:
                        KOMPAKT_HOME[z_] = c["lane"] + (1 if min(fern_) > c["lane"] else -1)
            # am anderen Ende: läuft das Gleis über eine Schräge auf eine Weiche ohne eigenes Gleis, liegt auch sie auf dieser Ebene
            e_ = _enden_g(c); k_ = e_[0] if n == e_[1] else e_[1]
            v_ = [x for x in an[k_] if not x["flat"] and x["pax"]]
            if len(an[k_]) == 2 and len(v_) == 1:
                w_ = v_[0]["nodes"][-1 if v_[0]["nodes"][0] == k_ else 0]
                if not kn[w_]:
                    KOMPAKT_HOME[w_] = c["lane"]
                    for x in an[w_]:                                  # die Strecke zum Planrand
                        if x is not v_[0] and not x["flat"] and (x["cut0"] or x["cut1"]): KOMPAKT_HOME[x["nodes"][0 if x["cut0"] else -1]] = c["lane"]
            break
# REGELN 1.4/2.3 (Daniel 18.11.2026, Pins 2nht/gnmh Konolfingen): die Verbindung zweier Perrongleise mit einer Ebene dazwischen, auf der
# nur ein kurzes Stück dieser Verbindung liegt (Stufe), läuft als eine Schräge durch. Das Nebengleis an der Weiche dort zweigt waagrecht
# aus ihr ab, und das äussere Perrongleis rückt samt den Gleisen neben ihm um diese Ebene näher. Nicht neben Handlinien.
STUFE_WEG = []             # Weichen, an denen das Nebengleis aus der durchgehenden Schräge abzweigt
def _stufe_weg():
    an = collections.defaultdict(list); kn = collections.defaultdict(list)
    for sg in segs: an[sg["nodes"][0]].append(sg); an[sg["nodes"][-1]].append(sg)
    for c in C:
        for sg in c["segs"]: kn[sg["nodes"][0]].append(c); kn[sg["nodes"][-1]].append(c)
    _strg = lambda x: x["pax"] or bool(x["tags"].get("ref"))     # Gleis mit Liniennummer zählt auch als siding (Konolfingen 1290597221)
    def _strecke(n, c):                                       # Perrongleis, das von n aus über Schrägen ohne service=yard erreicht wird
        for x in an[n]:
            if x["flat"] or not _strg(x): continue
            m_ = x["nodes"][-1 if x["nodes"][0] == n else 0]
            for o in kn[m_]:
                if o is not c: yield o
            for y in an[m_]:
                if y is x or y["flat"] or not _strg(y): continue
                for o in kn[y["nodes"][-1 if y["nodes"][0] == m_ else 0]]:
                    if o is not c: yield o
    _perron = lambda o: o["s1"] - o["s0"] > 100 and any(sg["pax"] and sg["ref"] for sg in o["segs"])
    _einmal = lambda L: list({id(o): o for o in L}.values())
    _nah = lambda a, b: min(a["s1"], b["s1"]) - max(a["s0"], b["s0"]) > -CFG["lane_gap_m"]
    for c in C:
        if len(c["segs"]) != 1 or c["s1"] - c["s0"] > LEER_M: continue
        sg = c["segs"][0]; l_ = c["lane"]
        if not _strg(sg) or sg["ref"] or sg["cut0"] or sg["cut1"]: continue
        for n, z_ in ((sg["nodes"][0], sg["nodes"][-1]), (sg["nodes"][-1], sg["nodes"][0])):
            innen = _einmal(o for o in kn[z_] if o is not c and abs(o["lane"] - l_) == 1 and _perron(o))
            if len(innen) != 1 or kn[n] != [c]: continue
            r_ = l_ - innen[0]["lane"]                        # Seite des äusseren Gleises
            aussen = _einmal(o for o in _strecke(n, c) if o["lane"] == l_ + r_ and _perron(o))
            if len(aussen) != 1 or not _nah(innen[0], aussen[0]): continue
            if any(o is not c and o["lane"] == l_ and _nah(o, aussen[0]) for o in C): continue        # Ebene neben dem Perrongleis belegt
            mit = [aussen[0]]
            for o in sorted((o for o in C if (o["lane"] - l_) * r_ > 1), key=lambda o: abs(o["lane"] - l_)):
                if any(_nah(o, m_) for m_ in mit): mit.append(o)
            while True:                                       # was dem Bündel im Weg läge, rückt mit (Nebengleise hinter Gl. 6)
                eng_ = [o for o in C if o is not c and not any(o is m_ for m_ in mit) and any(o["lane"] == m_["lane"] - r_ and _nah(o, m_) for m_ in mit)]
                if not eng_ or any((o["lane"] - l_) * r_ <= 0 for o in eng_): break
                mit += eng_
            if eng_: continue
            sg["flat"] = False; C[:] = [o for o in C if o is not c]
            for m_ in mit: m_["lane"] -= r_
            KOMPAKT_HOME[n] = (innen[0]["lane"] + aussen[0]["lane"]) / 2; STUFE_WEG.append(n)
            print(f"REGELN 1.4 Stufe weg: Way {sg['way']} als Schräge, {len(mit)} Gleis(e) um eine Ebene näher ({[m_['segs'][0]['way'] for m_ in mit]})")
            return True
    return False
if not _HAND_KN:
    while _leere_ebene(): pass
    while _stufe_weg(): pass
    while _nebenebene(): pass
    while _verbindungsebene(): pass
    while _verbindungsebene(weit=True): pass
    _fahrweg_gerade()

# REGELN 1.10 (26.12.2026, Gleisdreieck Biel: die 266 lag auf der Ebene des Überholgleises und berührte es im Regionalplan): eine Strecke,
# die seitlich aus dem Plan läuft, biegt im Regionalplan dort ab. Endet kurz davor auf derselben äussersten Ebene ein anderes Gleis,
# rückt sie eine Ebene weiter nach aussen. Nicht neben Handlinien. Kein Schalter.
SEITLICH_M = 60.0
def _seitlich_frei():
    lo_, hi_ = min(c["lane"] for c in C), max(c["lane"] for c in C)
    for c in C:
        ab_ = [(x["cut0"] and x["pax"] and x["s0"] <= c["s0"] + 0.5 and x["s0"] > CFG["s_min"] + 15,
                x["cut1"] and x["pax"] and x["s1"] >= c["s1"] - 0.5 and x["s1"] < CFG["s_max"] - 15) for x in c["segs"]]
        li_, re_ = any(a for a, _ in ab_), any(b for _, b in ab_)
        if li_ == re_ or c["lane"] not in (lo_, hi_) or lo_ == hi_: continue
        weg_ = lambda o: c["s0"] - o["s1"] if li_ else o["s0"] - c["s1"]
        if not any(o is not c and o["lane"] == c["lane"] and 0 <= weg_(o) < SEITLICH_M for o in C): continue
        c["lane"] += -1 if c["lane"] == lo_ else 1
        print(f"REGELN 1.10 seitlicher Abgang eine Ebene weiter aussen: Ways {sorted({x['way'] for x in c['segs']})}")
        if c["lane"] < lo_:
            for o in C: o["lane"] += 1
            for n, v in list(KOMPAKT_HOME.items()): KOMPAKT_HOME[n] = v + 1
        return True
    return False
if not _HAND_KN: _seitlich_frei()

# REGELN 2.3 (24.12.2026, Depot Montreux): zwei Stumpengleise auf benachbarten Ebenen tauschen, wenn die Schräge des einen sonst
# über das andere liefe, obwohl sich die Gleise in OSM nicht kreuzen. In der Kurve stimmt die Reihenfolge nach Abstand zur Achse
# nicht; es zählt, ob die Zahl solcher Kreuzungen sinkt. Nur Nebengleise, nicht neben Handlinien. Kein Schalter.
def _stumpen_tausch():
    from shapely.geometry import MultiLineString as _ML
    kn = collections.defaultdict(list)
    for c in C:
        for sg in c["segs"]: kn[sg["nodes"][0]].append(c); kn[sg["nodes"][-1]].append(c)
    linie = lambda ss_: _ML([[tuple(P[n]) for n in x["nodes"]] for x in ss_ if len(x["nodes"]) > 1 and all(n in P for n in x["nodes"])])
    neben = [c for c in C if not any(x["pax"] for x in c["segs"])]
    schraeg = [x for x in segs if not x["flat"] and not x["pax"]]
    def _zug(c):                                    # Schrägen am einen Anschluss von c bis zum nächsten Gleis: (Stücke, Zielkette)
        for n0 in (min(c["segs"], key=lambda x: x["s0"])["nodes"][0], max(c["segs"], key=lambda x: x["s1"])["nodes"][-1]):
            n, zug = n0, []
            while len(zug) < 6:
                nx_ = [x for x in schraeg if n in (x["nodes"][0], x["nodes"][-1]) and x not in zug]
                if len(nx_) != 1: break
                zug.append(nx_[0]); n = nx_[0]["nodes"][-1 if nx_[0]["nodes"][0] == n else 0]
                z_ = [o for o in kn[n] if o is not c]
                if z_: yield zug, z_[0]; break
    zuege = [(c, zug, z_) for c in neben for zug, z_ in _zug(c)]
    geo = {id(c): linie(c["segs"]) for c in neben}; gz = {id(z[1]): linie(z[1] + z[0]["segs"]) for z in zuege}
    def _falsch():                                  # Schrägen, die im Plan ein Nebengleis queren, das sie in OSM nicht berühren
        return [(c, o) for c, zug, z_ in zuege for o in neben if o is not c and o is not z_ and min(c["lane"], z_["lane"]) < o["lane"] < max(c["lane"], z_["lane"])
                   and o["s0"] < min(x["s0"] for x in zug) and o["s1"] > max(x["s1"] for x in zug) and not gz[id(zug)].intersects(geo[id(o)])]
    n0_ = len(_falsch())
    for u_, v_ in _falsch():                        # der Stumpen tauscht mit dem Gleis, das er quert
        for a, b in ((u_, v_), (v_, u_)):
            if b["lane"] - a["lane"] != 1 or min(a["s1"], b["s1"]) <= max(a["s0"], b["s0"]): continue
            if any(o is not a and o is not b and ((o["lane"] == a["lane"] and min(o["s1"], b["s1"]) - max(o["s0"], b["s0"]) > -CFG["lane_gap_m"])
                                                  or (o["lane"] == b["lane"] and min(o["s1"], a["s1"]) - max(o["s0"], a["s0"]) > -CFG["lane_gap_m"])) for o in C): continue
            a["lane"], b["lane"] = b["lane"], a["lane"]; n1_ = len(_falsch())
            if n1_ < n0_: n0_ = n1_; print(f"REGELN 2.3 Stumpen getauscht: Ways {sorted({x['way'] for x in a['segs']})} und {sorted({x['way'] for x in b['segs']})}")
            else: a["lane"], b["lane"] = b["lane"], a["lane"]
if not _HAND_KN: _stumpen_tausch()

# Punkt 4 «Einspur gerade durch» (4.11.2026, Château-d'Oex: die Einspur trat links auf Gl. 1, rechts auf Gl. 3 aus, im
# Regionalplan entstand auf beiden Nachbarstrecken ein Versatz): tritt die Strecke beidseits mit je genau einem
# Streckengleis aus, liegen beide Randstücke auf derselben Ebene. Das kürzere Randstück (bis zur ersten Weiche) wechselt
# auf die Ebene des anderen, wenn sie dort frei ist. cfg «einspur_gerade» (Regionen an).
EINSPUR_HOME = {}
if CFG.get("einspur_gerade", False):
    _sl, _sh = CFG["s_min"], CFG["s_max"]
    _hp = lambda c: any(sg["pax"] and not sg["tags"].get("service") for sg in c["segs"])
    _L = [c for c in C if c["s0"] <= _sl + 15 and _hp(c)]; _R = [c for c in C if c["s1"] >= _sh - 15 and _hp(c)]
    _dn = collections.defaultdict(int)                  # Knoten, an denen eine Schräge (Weichenverbindung) hängt
    for sg in segs:
        if not sg["flat"]: _dn[sg["nodes"][0]] += 1; _dn[sg["nodes"][-1]] += 1
    def _stummel(c, rechts):
        """Randstück der Kette c bis zur äussersten Weiche: (Teil-Segmente, s der Weiche) oder None."""
        ss = sorted(c["segs"], key=lambda x: x["s0"])
        if rechts:
            for i_ in range(len(ss) - 1, 0, -1):
                if _dn[ss[i_]["nodes"][0]]: return ss[i_:], ss[i_]["s0"], ss[:i_]
        else:
            for i_ in range(len(ss) - 1):
                if _dn[ss[i_]["nodes"][-1]]: return ss[:i_ + 1], ss[i_]["s1"], ss[i_ + 1:]
        return None
    def _frei_l(l_, s0_, s1_, ausser): return all(o is ausser or o["lane"] != l_ or min(o["s1"], s1_) - max(o["s0"], s0_) < 1 for o in C)
    if len(_L) == 1 and len(_R) == 1 and _L[0]["lane"] != _R[0]["lane"]:
        a_, b_ = _L[0], _R[0]
        for mv, zi, rechts in ((b_, a_, True), (a_, b_, False)):
            st_ = _stummel(mv, rechts)
            if not st_: continue
            teil, sw_, rest = st_
            s0_, s1_ = (sw_, mv["s1"]) if rechts else (mv["s0"], sw_)
            if not rest or not _frei_l(zi["lane"], s0_ + 1, s1_, None): continue
            # Kette teilen: Randstück wird eigene Kette auf der Ebene der Gegenseite
            neu = dict(id=max(c["id"] for c in C) + 1, segs=teil, s0=min(x["s0"] for x in teil), s1=max(x["s1"] for x in teil),
                       pts=np.vstack([x["p"] for x in teil]), lane=zi["lane"])
            neu["pts"] = neu["pts"][neu["pts"][:, 0].argsort()]
            mv["segs"] = rest; mv["s0"] = min(x["s0"] for x in rest); mv["s1"] = max(x["s1"] for x in rest)
            mv["pts"] = np.vstack([x["p"] for x in rest]); mv["pts"] = mv["pts"][mv["pts"][:, 0].argsort()]
            C.append(neu)
            EINSPUR_HOME[(teil[0]["nodes"][0] if rechts else teil[-1]["nodes"][-1])] = zi["lane"]   # Weiche liegt auf der durchgehenden Ebene
            if ARGS.dbg: print("EINSPUR", "rechts" if rechts else "links", "Randstück auf Ebene", zi["lane"])
            break

# REGELN 2.6 (T0 Kreuzungen, 24.12.2026, Konolfingen 3d6h/e006): ein seitlicher Streckenabgang läuft neben der Abstellgruppe
# hinaus, nicht durch sie. Liegt die Gruppe in OSM neben dem Abgang (kein Gleis kreuzt ihn), würde ihn im Plan aber queren, weil
# sie von einer Ebene auf der anderen Seite des Stammgleises kommt, rückt die Abgangsweiche auf ihrem Gleis längs hinter den Fuss
# der Gruppe. Die Reihenfolge der Weichen auf dem eigenen Gleis und an den direkten Nachbarn bleibt; geht das nicht, bleibt alles
# wie bisher. Der Warp gibt der Weiche den Platz (ABGANG_VOR_REQ). Nicht neben Handlinien. Kein Schalter.
ABGANG_VOR_REQ = []
def _abgang_neben_gruppe():
    from shapely.geometry import LineString as LS
    geo = lambda sg: LS([P[n] for n in sg["nodes"]]) if len(sg["nodes"]) > 1 and all(n in P for n in sg["nodes"]) else None
    an = collections.defaultdict(list)
    for sg in segs: an[sg["nodes"][0]].append(sg); an[sg["nodes"][-1]].append(sg)
    andere = lambda sg, n: sg["nodes"][-1] if sg["nodes"][0] == n else sg["nodes"][0]
    kette = {sg["id"]: c for c in C for sg in c["segs"]}
    for ab in segs:
        for e in (0, 1):
            if not ab.get("cut%d" % e) or not ab["pax"] or ab["flat"]: continue
            nc, A = ab["nodes"][-1 if e else 0], ab["nodes"][0 if e else -1]
            if nc not in SD or A not in SD or abs(SD[nc][1]) <= d_lim_at(SD[nc][0]) - 25 or len(an[nc]) != 1: continue
            vor = 1 if e == 0 else -1                       # Richtung vom Abgang ins Gleis hinein (längs)
            unten = SD[nc][1] < SD[A][1]
            stamm = [sg for sg in an[A] if sg is not ab and sg["pax"]]
            if len(stamm) != 1: continue
            m = andere(stamm[0], A)
            cs = [kette[x["id"]] for x in [stamm[0]] + an[m] if x["id"] in kette and x["pax"]]
            if not cs: continue
            la = cs[0]["lane"]; gab = geo(ab)
            nahe = {A} | {andere(x, A) for x in an[A]}      # Weichen direkt neben der Abgangsweiche: feste Reihenfolge
            # Abstellgleise auf der Seite des Abgangs, die er im Plan quert, in OSM aber nicht
            quer = [c for c in C if not any(x["pax"] or A in x["nodes"] for x in c["segs"]) and (c["lane"] < la if unten else c["lane"] > la)
                    and c["s0"] < SD[A][0] + 5 and c["s1"] > SD[A][0] - 5]
            for c in quer:
                # Gruppe: alle Knoten, die von der Kette aus über Nebengleise erreichbar sind, ohne die Nachbarweichen zu überschreiten
                grp, st, sgs = set(), [n for x in c["segs"] for n in (x["nodes"][0], x["nodes"][-1])], []
                stop, pax_ = set(), False
                while st:
                    n = st.pop()
                    if n in grp or n in stop: continue
                    if n in nahe: stop.add(n); continue
                    grp.add(n)
                    for x in an[n]:
                        if x["pax"]: pax_ = True; continue
                        sgs.append(x); st.append(andere(x, n))
                if pax_ or not stop or A in stop: continue
                gs = [geo(x) for x in sgs]
                if gab is None or any(g is None or g.crosses(gab) for g in gs): continue
                if not all((d_at(c, s_) > float(np.interp(s_, *zip(*sorted((SD[n][0], SD[n][1]) for n in (nc, A)))))) == unten
                           for s_ in (max(c["s0"], min(SD[nc][0], SD[A][0])),)): continue
                fuss = max(grp, key=lambda n: SD[n][0] * vor if n in SD else -1e9)
                sF = SD[fuss][0]; grenze = min((SD[n][0] * vor for n in nahe - {A} - {nc} if n in SD), default=None)
                if grenze is None or (sF - SD[A][0]) * vor <= -5 or grenze - sF * vor < 6 or abs(sF - SD[A][0]) > 80: continue
                neu = sF + vor * min(6.0, (grenze - sF * vor) / 3)
                alt = SD[A][0]
                for n, v in ((A, neu), (nc, neu - vor * 0.5)):
                    SD[n] = (v, SD[n][1])
                    for x in an[n]:
                        k = 0 if x["nodes"][0] == n else -1
                        x["p"] = np.array(x["p"]).copy(); x["p"][k, 0] = v; x["s0" if k == 0 else "s1"] = v
                for c_ in C: c_["s0"], c_["s1"] = min(x["s0"] for x in c_["segs"]), max(x["s1"] for x in c_["segs"])
                req = [(sF, neu, 26.0)] + [(neu, SD[n][0], 22.0 if any(x["pax"] for x in an[A] if andere(x, A) == n) else 14.0)
                                           for n in nahe - {A, nc} if n in SD]
                ABGANG_VOR_REQ.extend((min(a_, b_), max(a_, b_), w_, 2.0) for a_, b_, w_ in req)
                print(f"REGELN 2.6 Abgang neben der Abstellgruppe: Weiche {A} von s {alt:.0f} auf {neu:.0f} (Fuss {fuss})")
                break
if not _HAND_KN: _abgang_neben_gruppe()

# x-Abbildung: linear oder entzerrt (warp.json aus spurplan_warp.py)
import os
WARP = None
if os.path.exists(CFG["warp_file"]) and not ARGS.nowarp:
    WARP = json.load(open(CFG["warp_file"]))
def Xm(s):
    if WARP: return float(np.interp(s, WARP["s"], WARP["x"]))
    return (s - CFG["s_min"]) * CFG["px_per_m"]
def Xm_inv(x):
    if WARP: return float(np.interp(x, WARP["x"], WARP["s"]))
    return CFG["s_min"] + x / CFG["px_per_m"]
def ppm(sa, sb):   # lokaler Massstab px/m
    return (Xm(sb) - Xm(sa)) / (sb - sa) if sb - sa > 1e-6 else CFG["px_per_m"]

# Spurgruppe auf ihrer Seite (Schritt M, 7.11.2026, Montreux: MOB-Abstellgleise lagen unter den SBB-Gleisen, weil die
# Achse der gekrümmten Normalspur folgt und lange, gerade Abstellgleise in Achskoordinaten «durch» sie hindurch laufen).
# Liegen die Ebenen der Normalspur als zusammenhängender Block zwischen Schmalspur-Ebenen und hat keine Schmalspur ein
# gemeinsames Gleisstück/einen Knoten mit der Normalspur, kommt der Normalspur-Block an den Rand, auf dem sie real liegt
# (Median d der Normalspur gegen Median d der Schmalspur-Hauptgleise); die Reihenfolge der übrigen Ebenen bleibt.
# cfg «spurgruppe_seite» (Regionen: an).
SPURGRUPPE_TAUSCH = None
if CFG.get("spurgruppe_seite", False) and C:
    def _normal(c): return all(not sg.get("schmal") for sg in c["segs"])
    _nl = sorted({c["lane"] for c in C if _normal(c)}); _ml = sorted({c["lane"] for c in C if not _normal(c)})
    _nn = {n_ for c in C if _normal(c) for sg in c["segs"] for n_ in sg["nodes"]}
    _verb = any(n_ in _nn for c in C if not _normal(c) for sg in c["segs"] for n_ in sg["nodes"])
    _verb = _verb or any(not sg.get("schmal") and not any(sg in c["segs"] for c in C) and
                         any(n_ in {m_ for c in C if not _normal(c) for s2 in c["segs"] for m_ in s2["nodes"]} for n_ in sg["nodes"])
                         for sg in segs)
    # auch wenn die Ebenen der beiden Gruppen ineinander greifen oder geteilt sind (24.12.2026, Montreux mit ausgezeichnetem Depot):
    # die Reihenfolge in jeder Gruppe bleibt, die Normalspur kommt als Ganzes auf ihre Seite
    _dn = _dm = 0.0
    if _nl and _ml and not _verb:
        _dn = float(np.median([d_ for c in C if _normal(c) for d_ in c["pts"][:, 1]]))
        _mh = [c for c in C if not _normal(c) and any(sg["pax"] for sg in c["segs"])] or [c for c in C if not _normal(c)]
        _dm = float(np.median([d_ for c in _mh for d_ in c["pts"][:, 1]]))
        if not (max(_nl) < min(_ml) or max(_ml) < min(_nl)):
            _neu = [(True, l_) for l_ in _nl] + [(False, l_) for l_ in _ml] if _dn < _dm else [(False, l_) for l_ in _ml] + [(True, l_) for l_ in _nl]
            _map = {k_: i_ for i_, k_ in enumerate(_neu)}
            for c in C: c["lane"] = _map[(_normal(c), c["lane"])]
            SPURGRUPPE_TAUSCH = _map
            if ARGS.dbg or os.environ.get("SEGDUMP"): print("SPURGRUPPE", "Normalspur", _nl, "->", [_map[(True, l_)] for l_ in _nl])

# Ebenenabstände: Personengleise voller Abstand, reine Neben-/Abstell-/Güterebenen enger (Regel 24)
def build_ly():
    global LY_L, LY_Y
    pax_l = {c["lane"] for c in C if any(sg["pax"] for sg in c["segs"])}
    pax_c = {id(c) for c in C if any(sg["pax"] for sg in c["segs"])}; beruehrt_c = set()   # R31: über Weiche berührt
    # Regel 31: Ebenen, die ein Personen-/Hauptgleis über eine Weichenverbindung berührt, bekommen vollen Abstand -
    # sonst klebt ein Nebengleis an der Fahrstrasse und die Weiche ist nicht erkennbar
    if RU.get("r31", True):
        for sg in segs:
            if not sg["pax"] or sg["flat"]: continue
            for n in (sg["nodes"][0], sg["nodes"][-1]):
                s_, d_ = SD[n]
                cc = [(abs(d_at(c, s_) - d_), c["lane"]) for c in C if c["s0"] - 1 <= s_ <= c["s1"] + 1]
                if cc and min(cc)[0] < 2.0:
                    pax_l.add(min(cc)[1])
                    _cn = min((abs(d_at(c, s_) - d_), i_) for i_, c in enumerate(C) if c["s0"] - 1 <= s_ <= c["s1"] + 1)
                    beruehrt_c.add(id(C[_cn[1]]))
    top = max(c["lane"] for c in C)
    LY_L, LY_Y = [top], [0.0]
    for l in range(top - 1, min(c["lane"] for c in C) - 1, -1):
        _voll = (l in pax_l or l + 1 in pax_l)
        # S1b (16.11.2026, Daniel F1/F2, REGELN 1.5): voller Abstand nur, wo ein Personen-/Weichengleis tatsächlich neben
        # einem Gleis der Nachbarebene liegt. Liegen auf beiden Ebenen Gleise, aber nie ein Personengleis neben einem
        # Gleis der anderen Ebene (Sagliains Sasslatsch: Personengleis links auf Ebene 1 endet 280 m vor dem Abstellgleis
        # auf Ebene 2), sind die Ebenen zueinander Nebengleise: enger Abstand wie im Nachbarbahnhof. Ein über eine Weiche
        # berührtes Nebengleis (R31) zählt wie ein Personengleis (17.11., Daniel: Vauseyon-Fächer sonst gestaucht, ein
        # Abstellgleis kam nicht mehr bis zum Prellbock). cfg «ebene_eng_laengs».
        if _voll and CFG.get("ebene_eng_laengs", True):
            _a = [c for c in C if c["lane"] == l]; _b = [c for c in C if c["lane"] == l + 1]
            _tol = CFG.get("lane_gap_m", 15)
            if _a and _b and not any(min(x["s1"], y["s1"]) - max(x["s0"], y["s0"]) > -_tol and (id(x) in pax_c or id(y) in pax_c
                                     or id(x) in beruehrt_c or id(y) in beruehrt_c)
                                     for x in _a for y in _b):
                _voll = False
        g_ = CFG["lane_px"] if (_voll and l not in OVR.get("enge_ebenen", [])) else CFG["lane_px"] * CFG["side_lane_factor"]
        g_ += OVR.get("ebenen_luecke", {}).get(str(l), 0)    # Override: zusätzlicher Abstand über Ebene l (Kerzers: 3 und 4 gespreizt)
        LY_L.append(l); LY_Y.append(LY_Y[-1] + g_)
    LY_L, LY_Y = LY_L[::-1], LY_Y[::-1]
def LY(l):
    if l > LY_L[-1]: return LY_Y[-1] - (l - LY_L[-1]) * CFG["lane_px"]
    if l < LY_L[0]: return LY_Y[0] + (LY_L[0] - l) * CFG["lane_px"]
    return float(np.interp(l, LY_L, LY_Y))
build_ly()

# REGELN 2.1 (Daniel 24.12.2026, Pin r9xv Aarau Way 1419400916: «ich glaub das ist ein Flankenschutz und der ginge nach oben»):
# ein kurzer Stumpen mit Prellbock neben seinem Gleis liegt auf der Seite wie in OSM. Ist die Nachbarebene dort belegt (die
# Doppelspur bleibt 1 Ebene auseinander, REGELN 1.4), liegt er im halben Abstand dazwischen. Die übrigen Ebenen bleiben.
def stumpen_seite():
    grad = collections.Counter(n for sg in segs for n in (sg["nodes"][0], sg["nodes"][-1]))
    for c in C:
        if any(sg["pax"] for sg in c["segs"]) or c["s1"] - c["s0"] > 80: continue
        kn = {n for sg in c["segs"] for n in (sg["nodes"][0], sg["nodes"][-1])}
        tot = [n for n in kn if grad[n] == 1]; weiche = [n for n in kn if grad[n] >= 3]
        if len(tot) != 1 or len(weiche) != 1: continue
        stamm = [o for o in C if o is not c and any(weiche[0] in sg["nodes"] for sg in o["segs"])]
        if not stamm: continue
        st = max(stamm, key=lambda o: o["s1"] - o["s0"]); s_, d_ = SD[tot[0]]
        if not st["s0"] <= s_ <= st["s1"]: continue
        seite = 1 if d_ > d_at(st, s_) else -1
        if (c["lane"] - st["lane"]) * seite >= 0: continue
        tol = CFG.get("lane_gap_m", 15)
        belegt = any(o is not c and 0 < (o["lane"] - st["lane"]) * seite <= 1
                     and min(o["s1"], c["s1"]) - max(o["s0"], c["s0"]) > -tol for o in C)
        c["lane"] = st["lane"] + seite * (0.5 if belegt else 1)
stumpen_seite()

if os.environ.get("CHAINDBG"):           # Diagnose Schritt E: Ketten mit Ebene
    _a_, _b_ = map(float, os.environ["CHAINDBG"].split(","))
    for c in C:
        if c["s1"] >= _a_ and c["s0"] <= _b_:
            print("CHAIN", c["lane"], round(c["s0"]), round(c["s1"]), [(sg["way"], sg["nodes"][0], sg["nodes"][-1]) for sg in c["segs"]])
# Knoten -> Heimat-Lane (Gleis, auf dem die Weiche liegt)
seglane = {}
for c in C:
    for sg in c["segs"]: seglane[sg["id"]] = c["lane"]
home = {}
cand = collections.defaultdict(list)
for c in C:
    nodes_c = collections.Counter()
    for sg in c["segs"]:
        nodes_c[sg["nodes"][0]] += 1; nodes_c[sg["nodes"][-1]] += 1
    for n, k in nodes_c.items():
        cand[n].append((k, c["s1"] - c["s0"], c["lane"]))
for n, cs in cand.items():
    home[n] = max(cs)[2]          # durchgehende Kette bevorzugt, sonst längste
# Vorrang: läuft ein OSM-Way durch den Knoten, liegt die Weiche auf dessen Gleis
_wl = collections.defaultdict(dict)
for c in C:
    for sg in c["segs"]:
        _wl[sg["nodes"][-1]].setdefault(sg["way"], c["lane"])
        _wl[sg["nodes"][0]].setdefault(sg["way"], c["lane"])
_thru = collections.defaultdict(set)
thru_fixed = set()
for sg in segs:
    _thru[sg["nodes"][0]].add(("R", sg["way"])); _thru[sg["nodes"][-1]].add(("L", sg["way"]))
for n in list(home):
    ways_thru = {w for side, w in _thru[n] if ("L", w) in _thru[n] and ("R", w) in _thru[n]}
    # Vorrang: durchgehendes Gleis vor Way-Regel - ausser ein Personengleis läuft
    # durch und das durchgehende Gleis ist nur ein Neben-/Abstellgleis
    thr_chains = [c for c in C if c["lane"] in {l for k, _, l in cand[n] if k == 2}
                  and any(n in (x["nodes"][0], x["nodes"][-1]) for x in c["segs"])]
    thr_pax = any(any(x["pax"] for x in c["segs"]) for c in thr_chains)
    way_pax = any(passenger(ways[w]["tags"]) for w in ways_thru)
    if thr_chains and (thr_pax or not way_pax): continue
    for w in ways_thru:
        if w in _wl[n]:
            home[n] = _wl[n][w]; thru_fixed.add(n); break
def lane_guess(s, d, nah=False):
    _am_ort = [c for c in C if c["s0"] - 1 <= s <= c["s1"] + 1]
    cc = [(d_at(c, s), c["lane"]) for c in _am_ort]
    # REGELN 1.4/2.15 (25.11., Giesshübel Depotgleis 110678986): liegt der Knoten knapp hinter dem Ende der Hauptgleise
    # (≤ cfg «lane_guess_nah_m»), zählen deren Enden mit – sonst entscheiden nur ferne Fächergleise und der Knoten fällt
    # unter die Doppelspur, obwohl er in OSM darüber liegt
    _nah = CFG.get("lane_guess_nah_m", 0)
    if _nah and nah and cc and min(abs(d - x[0]) for x in cc) > CFG.get("lane_guess_fern_m", 25):
        # nur für Enden von Nebengleis-Schrägen (Aufruf mit nah=True) und wenn die Gleise am Ort fern sind
        cc += [(d_at(c, s), c["lane"]) for c in C if not (c["s0"] - 1 <= s <= c["s1"] + 1) and c["s0"] - _nah <= s <= c["s1"] + _nah
               and any(x["pax"] for x in c["segs"])]
    if not cc:
        # REGELN 1.4 (18.12., T0 Kreuzungen, Zweisimmen DKW 1135425225): liegt der Knoten in einer Lücke zwischen den Gleisen
        # (kurzes Stück ohne flaches Gleis, z. B. zwischen Weiche und Brücke), zählen die nächsten Gleise davor und danach
        # (≤ 30 m) – sonst fiel er auf Ebene 0, auch wenn er in OSM über dem Gleis liegt (Schräge kreuzte die DKW daneben)
        _nb = {}
        for c in C:
            g_ = max(c["s0"] - s, s - c["s1"])
            if 0 < g_ <= 30 and (c["lane"] not in _nb or g_ < _nb[c["lane"]][0]): _nb[c["lane"]] = (g_, d_at(c, s))
        cc = [(dv, l_) for l_, (g_, dv) in _nb.items()]
    if not cc: return 0
    cc.sort()
    # Regel 22: ausserhalb der vorhandenen Gleise mit Gleisabstand weiterzählen statt am Rand kleben
    _mx = CFG.get("extrap_max_lanes", 1e9)
    if d > cc[-1][0] + 2.5: return cc[-1][1] + min((d - cc[-1][0]) / 4.5, _mx)
    if d < cc[0][0] - 2.5: return cc[0][1] - min((cc[0][0] - d) / 4.5, _mx)
    return float(np.interp(d, [x[0] for x in cc], [x[1] for x in cc]))
# Weichenstrassen bilden: Diagonalen verketten. Am Knoten läuft die Diagonale
# mit dem Abzweig weiter, der am weitesten (in Lanes) in dieselbe Richtung führt;
# näher liegende Gleise zweigen von der Diagonale ab.
def lane_of(n):
    return home[n] if n in home else lane_guess(*SD[n])
diag = [sg for sg in segs if not sg["flat"]]
start_at = collections.defaultdict(list)
for sg in diag: start_at[sg["nodes"][0]].append(sg)
succ, has_pred = {}, set()
for sg in diag:
    n = sg["nodes"][-1]
    def dlane(p, q):   # Richtung/Weite aus dem echten Seitenversatz [m]
        return SD[q][1] - SD[p][1]
    dl = dlane(sg["nodes"][0], n)
    opts = [o for o in start_at[n] if dlane(n, o["nodes"][-1]) * dl > 0]
    opts = [o for o in opts if o["pax"] == sg["pax"]]   # gleiche Gleisklasse
    # REGELN 1.13 (RG4, 27.12.2026, Wildegg 109265438): kurzes Stück ohne Weiche am Knoten (nur ein neuer Way) gehört zur Schräge, auch wenn
    # die echte Linie dort im Bogen die Seite wechselt (nicht im Abstellfeld, Zweisimmen; nicht an Gleisen mit Liniennummer, Bern)
    if not opts and use[n] == 2 and len(start_at[n]) == 1 and not sg["pax"] and "yard" not in (sg["tags"].get("service"), start_at[n][0]["tags"].get("service")) and not (sg["tags"].get("ref") or start_at[n][0]["tags"].get("ref")) and min(x["s1"] - x["s0"] for x in (sg, start_at[n][0])) <= 30: opts = list(start_at[n])
    same = [o for o in opts if o["way"] == sg["way"]]
    if sg["pax"] and same: opts = same                   # Personengleis: eigener Weiterlauf
    if n in cand:   # Knoten auf einem Gleis: nur als Kreuzung durchlaufen (gleicher Way)
        opts = [o for o in opts if o["way"] == sg["way"]]
    if not opts: continue
    best = max(opts, key=lambda o: abs(dlane(n, o["nodes"][-1])))
    if best["id"] in has_pred:
        # REGELN 2.3 (RG4, 27.12.2026, Wildegg): münden zwei nebeneinander beginnende Nebengleis-Schrägen in dieselbe Fortsetzung, läuft die
        # vom entfernteren Gleis durch (nicht in der Weichenstrasse eines Abstellfelds, Giesshübel)
        _v = next(x for x in diag if succ.get(x["id"]) is best)
        _anf = lambda x: next((_anf(y) for y in diag if succ.get(y["id"]) is x), x)
        if _HAND_KN or sg["pax"] or _v["pax"] or best["tags"].get("service") == "yard" or n in cand or abs(_anf(sg)["s0"] - _anf(_v)["s0"]) > 5 or abs(dlane(_anf(sg)["nodes"][0], n)) <= abs(dlane(_anf(_v)["nodes"][0], n)) or abs(dlane(n, best["nodes"][-1])) > 3: continue      # führt die Fortsetzung selbst noch ein Gleis weiter, bleibt es bei der Weichenstrasse (Solothurn)
        del succ[_v["id"]]
    succ[sg["id"]] = best; has_pred.add(best["id"])
# REGELN 2.4 (T0 Kreuzungen, 24.12.2026, Giesshübel 1263316996): an einer DKW aus vier Schrägen zur selben Seite laufen beide Linien
# geradeaus durch – die obere von links geht rechts unten weiter und umgekehrt (Reihenfolge aus der Richtung am Knoten). Sonst nähme
# eine Linie den Weg der anderen, und beide lägen vor der DKW auf derselben Schräge. Nur wo auch die Ebenen der vier Enden dazu passen
# (die eine Linie quert die Zielebene der anderen).
DKW_DURCH = []
_end_at = collections.defaultdict(list)
for sg in diag: _end_at[sg["nodes"][-1]].append(sg)
def _dkw_ebenen(ua, ub, la, lb):
    """Quert die steilere Linie (ua → ub) an der DKW die Zielebene der flacheren (la → lb)?"""
    return (ub - ua) * (lb - la) > 0 and min(ua, ub) < lb < max(ua, ub) and (la - lb) * (ua - la) >= 0
for n, li_ in _end_at.items():
    re_ = start_at.get(n, [])
    if ntag.get(n, {}).get("railway:switch") != "double_slip" or n in cand or _HAND_KN: continue
    if len(li_) != 2 or len(re_) != 2 or len({x["pax"] for x in li_ + re_}) != 1: continue
    if len({SD[x["nodes"][-1]][1] > SD[x["nodes"][0]][1] for x in li_ + re_}) != 1: continue      # nur wo beide Linien zur selben Seite laufen
    def _steig(x, links):      # Seitenversatz je Meter auf den letzten Metern am Knoten
        p_ = x["p"][x["p"][:, 0].argsort()]; q_, r_ = (p_[-2], p_[-1]) if links else (p_[0], p_[1])
        return (r_[1] - q_[1]) / max(r_[0] - q_[0], 0.1)
    paare_ = list(zip(sorted(li_, key=lambda x: _steig(x, True)), sorted(re_, key=lambda x: _steig(x, False))))
    pred_ = {o["id"]: next(x for x in diag if x["id"] == i_) for i_, o in succ.items()}
    def _linie(x_, y_):        # Ebenen an Anfang und Ende der Linie x_ → DKW → y_
        while x_["id"] in pred_: x_ = pred_[x_["id"]]
        while y_["id"] in succ: y_ = succ[y_["id"]]
        # endet die Linie an einer Weiche ohne eigene Ebene (mitten in einer anderen Schräge), zählt die Ebene, auf der es weitergeht
        for _ in range(4):
            z_ = [x for x in start_at.get(y_["nodes"][-1], [])]
            if y_["nodes"][-1] in cand or len(z_) != 1: break
            y_ = z_[0]
        return round(lane_of(x_["nodes"][0])), round(lane_of(y_["nodes"][-1]))
    (la_, lb_), (ua_, ub_) = sorted((_linie(*p_) for p_ in paare_), key=lambda e_: abs(e_[1] - e_[0]))
    if not _dkw_ebenen(ua_, ub_, la_, lb_): continue
    for x_, y_ in paare_: succ[x_["id"]] = y_; has_pred.add(y_["id"])
    DKW_DURCH.append(n)
groups = []
for sg in diag:
    if sg["id"] in has_pred: continue
    g = [sg]
    while g[-1]["id"] in succ: g.append(succ[g[-1]["id"]])
    groups.append(g)
def _zubringer(m, im_):
    """Gleise mit eigener Ebene, die über Schrägen ohne weitere Weiche an m münden: [(Knoten, Ebene)]"""
    erg_ = []
    for y in diag:
        if y["id"] in im_ or m not in (y["nodes"][0], y["nodes"][-1]): continue
        vor_, o = y, y["nodes"][0] if y["nodes"][-1] == m else y["nodes"][-1]
        while o not in cand and use[o] == 2:
            w_ = [z for z in diag if z is not vor_ and o in (z["nodes"][0], z["nodes"][-1])]
            if len(w_) != 1: break
            vor_ = w_[0]; o = vor_["nodes"][0] if vor_["nodes"][-1] == o else vor_["nodes"][-1]
        if o in cand and SD[o][0] < SD[m][0]: erg_.append((o, home[o]))
    return erg_
EBENE_AUF = {}; TEIL_AB = {}; EBENE_FEST = set()
def _an_leiter_teilen():
    """REGELN 2.4/3.6 (Depot Giesshübel ganz, 25.12.2026): mündet kurz vor dem Ziel einer Weichenstrasse ein Gleis der Nachbarebene, liegt die
    Weiche auf dessen Ebene; die Strasse endet dort und geht als zweite weiter. Gleise dazwischen laufen auf ihrer Ebene bis an die Schräge.
    Nur in Plänen, in denen die Linien einer DKW im Fächer neu gelegt wurden (DKW_DURCH)."""
    if not DKW_DURCH: return groups
    neu_ = []
    for g in groups:
        if any(x["pax"] for x in g) or len(g) < 2: neu_.append(g); continue
        la, lb = lane_of(g[0]["nodes"][0]), lane_of(g[-1]["nodes"][-1]); im_ = {x["id"] for x in g}; teil_ = [g[0]]
        for x in g[1:]:
            m = x["nodes"][0]
            z_ = [] if m in cand or m in home else [(o, l_) for o, l_ in _zubringer(m, im_) if min(la, lb) < l_ < max(la, lb)]
            if z_ and abs(z_[0][1] - lb) <= 1.01 and SD[m][0] - SD[z_[0][0]][0] <= 40:
                home[m] = z_[0][1]; print("REGELN 2.4 Weichenstrasse an der Leiter geteilt:", m, "Ebene", home[m])
                teil_[0]["anker"] = "b"; neu_.append(teil_); teil_ = []; x["anker"] = "a"
                TEIL_AB[x["id"]] = max([c["s1"] for c in C if c["lane"] == lb and c["s0"] < SD[m][0] < c["s1"]], default=SD[m][0])
                for y in g[g.index(x) + 1:]:
                    n = y["nodes"][0]
                    if use[n] >= 3 and SD[n][0] > TEIL_AB[x["id"]] + 15 and n not in cand:
                        _dk = any(g_[-1]["nodes"][-1] == n and any(z["nodes"][0] in DKW_DURCH for z in g_[1:]) for g_ in groups)
                        home[n] = lb if _dk else home[m]; EBENE_FEST.add(n)
            elif z_: EBENE_AUF[m] = z_[0][1]
            teil_.append(x)
        neu_.append(teil_)
    return neu_
groups = _an_leiter_teilen()
FAECHER = set()
def _faecher_ebenen():
    """REGELN 2.4 (27.12.2026, Payerne Depot Gl. 2–4): verzweigen sich hinter einer Weiche mitten in einer Weichenstrasse nochmals zwei oder mehr
    Gleise, deren Ebenen alle zwischen Anfang und Ziel der Strasse liegen, liegt die Weiche auf der ersten dieser Ebenen. Das Gleis dort läuft
    gerade weiter und gibt die anderen der Reihe nach ab; sonst lägen die Weichen irgendwo auf der Schräge, und die Gleise hingen lose daneben."""
    ab_ = collections.defaultdict(list)
    for g in groups: ab_[g[0]["nodes"][0]].append(g)
    arme_ = collections.defaultdict(set)          # Kreuzung oder DKW (vier Äste): dort kreuzen sich zwei Strassen, kein Fächer (Solothurn 630417549)
    for w in ways.values():
        for u_, v_ in zip(w["nodes"], w["nodes"][1:]): arme_[u_].add(v_); arme_[v_].add(u_)
    def _ziele(m, tief=0):          # Ebenen aller Gleise, die an m beginnen (auch über weitere Weichen); None, wo eines keine eigene Ebene hat
        erg_ = []
        if len(arme_[m]) > 3: return None
        for g in ab_.get(m, []):
            b = g[-1]["nodes"][-1]
            if b not in cand or b not in home or tief > 4 or any(x["pax"] for x in g): return None
            erg_.append(home[b])
            for x in g[1:]:
                z_ = _ziele(x["nodes"][0], tief + 1)
                if z_ is None: return None
                erg_ += z_
        return erg_
    def _setzen(g, la):
        lb = home.get(g[-1]["nodes"][-1])
        for x in g[1:]:
            m = x["nodes"][0]
            z_ = _ziele(m)
            if m in cand or m in home or not z_: continue
            e_ = min(z_) if lb > la else max(z_)
            home[m] = e_; EBENE_FEST.add(m); FAECHER.add(m); print("REGELN 2.4 Fächer: Weiche", m, "auf Ebene", e_)
            for h in ab_[m]: _setzen(h, e_)
    for g in groups:
        a, b = g[0]["nodes"][0], g[-1]["nodes"][-1]
        if len(g) < 2 or any(x["pax"] for x in g) or a not in cand or b not in cand or a not in home or b not in home: continue
        la, lb = home[a], home[b]
        for x in g[1:]:
            z_ = _ziele(x["nodes"][0])
            if x["nodes"][0] in cand or z_ is None or len(z_) < 2 or not all(min(la, lb) < l_ < max(la, lb) for l_ in z_): continue
            _setzen(g, la); break
_faecher_ebenen()
MUENDET_HINTEN = set()
def _muendung_hinten():
    """REGELN 2.3/2.4 (27.12.2026, Yverdon Gl. 4/5): mündet in eine Weichenstrasse eine zweite, die von der Nachbarebene aussen zum gleichen Zielgleis läuft,
    laufen beide nebeneinander zum Zielgleis; die äussere mündet dort hinter der inneren. Sonst träfe sie deren Schräge nicht und endete lose daneben."""
    for g in groups:
        a, b = g[0]["nodes"][0], g[-1]["nodes"][-1]
        if len(g) < 2 or any(x["pax"] for x in g) or a not in cand or b not in cand or a not in home or b not in home or home[a] == home[b]: continue
        for x in g[1:]:
            m = x["nodes"][0]
            if m in cand or m in home: continue
            for h in groups:
                c = h[0]["nodes"][0]
                if h is g or h[-1]["nodes"][-1] != m or any(y["pax"] for y in h) or c not in cand or c not in home: continue
                if (home[c] - home[a]) * (home[a] - home[b]) > 0 and abs(home[c] - home[a]) < 1.01 and SD[c][0] < SD[m][0] and x is g[-1] and SD[b][0] - SD[m][0] < 15:
                    home[m] = home[b]; EBENE_FEST.add(m); MUENDET_HINTEN.add(m); print("REGELN 2.4 Mündung", m, "auf dem Zielgleis, Ebene", home[b])
_muendung_hinten()
_ws_eng_n = set()
def _ws_quer(zug, pts_, a_):
    """REGELN 2.3 (17.12.): flache Ketten, die ein Polygonzug (s, Ebene) quert, ohne dass die echte Linie sie kreuzt."""
    zs_ = np.array([z[0] for z in zug], float); zl_ = np.array([z[1] for z in zug], float)
    pq_ = pts_[pts_[:, 0].argsort()]; n_ = 0
    for c_ in C:
        o0_, o1_ = max(c_["s0"], zs_[0]), min(c_["s1"], zs_[-1])
        if o1_ - o0_ < 1: continue
        ss_ = np.linspace(o0_, o1_, 25)
        lz_ = np.interp(ss_, zs_, zl_) - c_["lane"]
        if not ((lz_ > 0.05).any() and (lz_ < -0.05).any()): continue          # Zug quert die Kette im Plan nicht
        df_ = np.array([float(np.interp(v, pq_[:, 0], pq_[:, 1])) - d_at(c_, v) for v in ss_])
        if (df_ > 0.5).any() and (df_ < -0.5).any(): continue                    # kreuzt auch in OSM
        n_ += 1
    return n_
# REGELN 1.13 (RG4, 27.12.2026, Brugg 114807511): ein Nebengleis, das am Planrand oder an einem Pfeil hinausgeht, liegt nicht weiter aussen als das
# äusserste Gleis seines Gleisfelds (bis 100 m weiter innen, gleich weit von der Strecke); die Schätzung zählte sonst ins Leere weiter. Nur ein
# einzelner Abgang auf einer dort freien Ebene: mehrere lägen sonst übereinander (Aarberg, Studen)
_abgang = {}
for g in ([] if _HAND_KN else groups):
    if any(x["pax"] for x in g): continue
    for n, c_ in ((g[0]["nodes"][0], g[0]["cut0"]), (g[-1]["nodes"][-1], g[-1]["cut1"])):
        if n in home or not (c_ or use[n] < 3 and sum(n in (x["nodes"][0], x["nodes"][-1]) for x in segs) == 1): continue
        _fl = [c for c in C if max(c["s0"] - SD[n][0], SD[n][0] - c["s1"]) <= 100 and not any(x["pax"] for x in c["segs"])]
        for _c, _r in ((min(_fl, key=lambda c: c["lane"], default=None), 1), (max(_fl, key=lambda c: c["lane"], default=None), -1)):
            if _c is not None and not _c["s0"] - 20 < SD[n][0] < _c["s1"] + 20 and (_c["lane"] - int(round(lane_guess(*SD[n], nah=True)))) * _r > 1 \
                    and (d_at(_c, SD[n][0]) - SD[n][1]) * _r < 10: _abgang[n] = _c["lane"]
_abgang = {n: l_ for n, l_ in _abgang.items() if not any(m != n and _abgang[m] == l_ and abs(SD[m][0] - SD[n][0]) <= 100 for m in _abgang)}
for g in groups:
    a, b = g[0]["nodes"][0], g[-1]["nodes"][-1]
    _ng = not any(x["pax"] for x in g)
    for n in (a, b):
        if n not in home: home[n] = int(round(lane_guess(*SD[n], nah=_ng)))
        if n in _abgang and home[n] != _abgang[n]:
            print("REGELN 1.13 Abgang auf der Ebene des äussersten Gleises:", n, home[n], "->", _abgang[n]); home[n] = _abgang[n]
    if len(g) > 1:
        sa, sb = g[0]["s0"], g[-1]["s1"]
        la, lb = home[a], home[b]
        run_m = (abs(LY(lb) - LY(la)) / math.tan(math.radians(CFG['sw_angle'])) + 2 * CFG["sw_radius"]) / ppm(sa, sb)
        run_m = min(run_m, sb - sa)
        # Diagonale dort, wo die echte Linie die halbe Seitenverschiebung erreicht
        pts = np.vstack([x["p"] for x in g])
        dm = (pts[0, 1] + pts[-1, 1]) / 2
        k = np.argmin(np.abs(pts[:, 1] - dm)); sm = pts[k, 0]
        d0 = min(max(sm - run_m / 2, sa), sb - run_m)
        thr = lambda n: any(k == 2 for k, _, _ in cand.get(n, []))
        g[0]["anchor"] = g[0].get("anker")
        if thr(b) and not thr(a): d0 = sb - run_m; g[0]["anchor"] = "b"     # Ziel-Weiche auf Hauptgleis: dort ankern
        elif thr(a) and not thr(b): d0 = sa; g[0]["anchor"] = "a"
        # Reihenfolge der Weichen wie in OSM (REGELN 2.4, 25.12.2026, Baden Ost 208888933): liegt zwischen dem Fuss der Schräge und ihrer
        # eigenen Weiche eine fremde Weiche auf dem Zielgleis, rückt die Schräge ans Ende, wenn der Weg auf ihrem Anfangsgleis frei ist
        if g[0]["anchor"] is None and la != lb:
            _im_g = {n_ for x in g for n_ in (x["nodes"][0], x["nodes"][-1])}
            _fremd = lambda ln_, u_, v_: any(c["lane"] == ln_ and any(use[n_] >= 3 and n_ not in _im_g and u_ + 1 < SD[n_][0] < v_ - 1
                                             for x in c["segs"] for n_ in (x["nodes"][0], x["nodes"][-1])) for c in C)
            _d1 = Xm_inv(Xm(d0) + abs(LY(lb) - LY(la)) / math.tan(math.radians(CFG["sw_angle"])) + 2 * CFG["sw_radius"])
            if _fremd(lb, _d1, sb) and not _fremd(la, sa, sb - run_m): d0 = sb - run_m; g[0]["anchor"] = "b"
            elif _fremd(la, sa, d0) and not _fremd(lb, sa + run_m, sb): d0 = sa; g[0]["anchor"] = "a"
            # REGELN 2.3 (RG4, 27.12.2026, Wildegg): Weichenstrasse, die an ihrem gewohnten Ort Gleise quert, an denen sie in OSM vorbeiläuft
            if g[0]["anchor"] is None and _ng and not _HAND_KN and not (g[0]["cut0"] or g[-1]["cut1"]):
                _fig = lambda x_: _ws_quer([(sa, la), (max(x_, sa + .1), la), (min(x_ + run_m, sb - .1), lb), (sb, lb)], pts, a)
                _q0 = _fig(d0)
                # nicht über ein Gleis hinweg, das auf dem Zielgleis schon vor der Weiche liegt (Yverdon 79761189)
                _belegt = lambda x_: any(c["lane"] == lb and c["s0"] < sb - 1 and c["s1"] > x_ + run_m and not any(x in g for x in c["segs"]) for c in C)
                if _q0 and _fig(sa) < _q0 and not _belegt(sa): d0 = sa; g[0]["anchor"] = "a"
            if g[0]["anchor"]: print(f"REGELN 2.4 Weichenfolge: Schräge {[x['way'] for x in g]} an Ende {g[0]['anchor']}")
        # Kreuzt die Diagonale unterwegs ein durchgehendes Gleis an einer Weiche,
        # muss sie genau dort durch -> Polygonzug durch die echten Weichenpunkte
        anchors = [(sa, la)] + [(sg_["s0"], home[sg_["nodes"][0]]) for sg_ in g[1:]
                                if thr(sg_["nodes"][0])] + [(sb, lb)]
        # REGELN 2.3 (T0 Kreuzungen, 17.12.2026, Solothurn Ost): passt die Weichenstrasse nicht in ihren Abschnitt (die
        # Standardfigur bräuchte mehr Platz als zwischen ihren Enden ist), wird sie nicht vor ihren Anfang gezogen – dort
        # stiege sie durch Gleise, an denen sie in OSM vorbeiläuft. Sie läuft dann als Polygonzug durch ihre Zwischenknoten,
        # jeder auf der Ebene, die seine echte Lage zwischen den Gleisen am Ort ergibt (gleiche Seite wie in OSM). Nicht an
        # Gruppen, die am Planrand abgeschnitten sind (dort zählt die Lage am Rand nicht, Solothurn 421 West), und nur für
        # Nebengleis-Weichenstrassen (Hauptgleis-Schrägen bleiben Standardfigur; Basel West wurde damit unruhiger).
        if (len(anchors) == 2 and g[0]["anchor"] is None and la != lb and not (g[0]["cut0"] or g[-1]["cut1"]) and _ng
                and abs(LY(lb) - LY(la)) / math.tan(math.radians(CFG["sw_angle"])) + 2 * CFG["sw_radius"] > Xm(sb) - Xm(sa) + 0.5):
            _zw = [(sg_["s0"], lane_guess(*SD[sg_["nodes"][0]])) for sg_ in g[1:]]
            _seq = [la] + [l_ for _, l_ in _zw] + [lb]
            _auf = lb > la
            _np_ = abs(LY(lb) - LY(la)) / math.tan(math.radians(CFG["sw_angle"])) + 2 * CFG["sw_radius"]
            _e1 = Xm_inv(Xm(sb) - _np_) if Xm_inv(Xm(d0) + _np_) > sb else d0
            _std = [(sa, la), (max(_e1, sa), la), (min(Xm_inv(Xm(_e1) + _np_), sb), lb), (sb, lb)]
            _neu = [(sa, la)] + _zw + [(sb, lb)]
            if (all((y_ >= x_ - 0.05) if _auf else (y_ <= x_ + 0.05) for x_, y_ in zip(_seq, _seq[1:]))
                    and _ws_quer(_neu, pts, a) < _ws_quer(_std, pts, a)):          # nur als Reparatur: weniger Kreuzungen ohne OSM-Grund
                anchors = _neu
                for sg_, (_, l_) in zip(g[1:], _zw): home[sg_["nodes"][0]] = l_; _ws_eng_n.add(sg_["nodes"][0])
        if len(anchors) > 2:
            for sg_ in g: sg_["anchors"] = anchors
            A_s = [x[0] for x in anchors]; A_l = [x[1] for x in anchors]
            for sg_ in g[1:]:
                m = sg_["nodes"][0]
                if not thr(m) and m not in _ws_eng_n: home[m] = float(np.interp(Xm(sg_["s0"]), [Xm(v) for v in A_s], A_l))
            for sg_ in g: sg_["diag"] = (sa, sb)
        for sg in g:
            if "anchors" not in sg:
                # Breite in Pixeln exakt nach Standardfigur (Entzerrung ist nicht linear)
                need_px = abs(LY(lb) - LY(la)) / math.tan(math.radians(CFG["sw_angle"])) + 2 * CFG["sw_radius"]
                d1_ = Xm_inv(Xm(d0) + need_px)
                if d1_ > sb:
                    d1_ = sb; d0 = Xm_inv(Xm(sb) - need_px)
                sg["diag"] = (max(d0, sa), d1_)
        for sg in ([] if "anchors" in g[0] else g[1:]):
            n = sg["nodes"][0]
            if n not in cand and n not in EBENE_FEST:
                f = np.clip((sg["s0"] - d0) / max(run_m, 1e-6), 0, 1)
                home[n] = la + (lb - la) * f
    for sg in g: sg["group"] = g
ANLAUF = {}
def _in_die_schraege():
    """REGELN 2.3 (RG4, 27.12.2026, Wildegg): mündet eine Nebengleis-Schräge mitten in eine längere, die vom Nachbargleis aus gleich steil und
    gleichzeitig beginnt, treffen sich die beiden nie. Liegt ein Gleis dazwischen (Solothurn), bleibt es dabei. Das nähere Gleis läuft auf seiner Ebene bis an die Schräge, die Weiche liegt dort."""
    tn_ = math.tan(math.radians(CFG["sw_angle"]))
    for g in groups:
        if len(g) < 2 or "anchors" in g[0] or any(x["pax"] or x["tags"].get("service") == "yard" for x in g): continue      # nicht im Abstellfeld (Cornaux, Giesshübel)
        la, lb = home[g[0]["nodes"][0]], home[g[-1]["nodes"][-1]]; x0_ = Xm(g[0]["diag"][0])
        if abs(la - lb) < 2: continue
        for x in g[1:]:
            n = x["nodes"][0]
            if n in cand or n in EBENE_FEST: continue
            for h in groups:
                if h is g or h[-1]["nodes"][-1] != n or h[0]["cut0"] or any(y["pax"] for y in h): continue
                l_ = home[h[0]["nodes"][0]]
                if abs(h[0]["s0"] - g[0]["s0"]) > 5 or abs(l_ - la) > 1.01 or not min(la, lb) < l_ < max(la, lb) or (l_ - home[n]) * (la - home[n]) <= 0: continue
                xn_ = x0_ + abs(LY(home[n]) - LY(la)) / tn_ + CFG["sw_radius"]
                if Xm(h[0]["s0"]) + abs(LY(l_) - LY(home[n])) / tn_ + 2 * CFG["sw_radius"] + 12 <= xn_: continue          # Platz für die eigene Schräge
                for y in h: home[y["nodes"][-1]] = l_
                ANLAUF[n] = [y["nodes"][-1] for y in h[:-1]]
                EBENE_FEST.add(n); print("REGELN 2.3 näheres Gleis läuft bis an die Schräge:", h[0]["way"], "Weiche", n, "Ebene", l_)
if not _HAND_KN: _in_die_schraege()
for sg in segs:
    for n in (sg["nodes"][0], sg["nodes"][-1]):
        if n not in home: home[n] = int(round(lane_guess(*SD[n])))
# Abgeschnittene Enden (Strecke/Gleis läuft aus dem Plan): auf der Ebene des
# inneren Endes bleiben, statt per Schätzung auf einem fremden Gleis zu landen
LAT_CUT = {}
LAT_CUR = {}
NG_SEITLICH = set()     # R5b: Verzweigungen seitlich auslaufender Nebengleise, die eine Ebene nach aussen gerückt sind
LAT_OWN = {}
EDGE_LONG = set()   # Regel 28c
PAX_SIDE = set()    # Regel 15b: Hauptgleis läuft seitlich aus -> Abgang am Gleisende        # Regel 28: nur das auslaufende Gleis wird an den Rand gezogen, nicht andere Gleise am selben Knoten
def _rand_frei(sg, n_):      # S2: Randknoten an einer Nebengleis-Verzweigung behält seine Lage quer (Schräge durch die DKW)
    return RU.get("rand_flucht", True) and not sg["pax"] and n_ in EDGE_NODES and use[n_] >= 3 and _rand_nn(n_)
for sg in segs:
    if sg["cut0"] and not _rand_frei(sg, sg["nodes"][0]): home[sg["nodes"][0]] = home[sg["nodes"][-1]]
    if sg["cut1"] and not _rand_frei(sg, sg["nodes"][-1]): home[sg["nodes"][-1]] = home[sg["nodes"][0]]
    # seitlich aus dem Plan laufend: Abgang direkt am inneren Ende, nicht entlang eines fremden Gleises
    for end in (0, 1):
        if not sg["cut%d" % end]: continue
        nc = sg["nodes"][-1 if end else 0]; ni = sg["nodes"][0 if end else -1]
        if nc in _LINIE_AB: continue                          # REGELN 2.15: Abgang an der Weiche, Ebene der Weiche
        # S2 (Konolfingen DKW 1689231120): Nebengleis endet an einem inneren Knoten, an dem ein anderes Gleis längs aus dem
        # Ausschnitt läuft (Flucht, _edge_flucht) – der Knoten bleibt, wo er ist; Pfeil in der Flucht beim Zeichnen
        if RU.get("rand_flucht", True) and not sg["pax"] and nc in EDGE_NODES and use[nc] >= 3 and _rand_nn(nc): continue
        # Regel 28: läuft das Gleis längs aus dem Ausschnitt (nächster Punkt jenseits s_min/s_max),
        # wird es bis an den Planrand gezogen statt als seitlicher Abgang behandelt
        _w = ways[sg["way"]]["nodes"]; _i = _w.index(nc) if nc in _w else -1
        _nb = [_w[j] for j in (_i - 1, _i + 1) if _i >= 0 and 0 <= j < len(_w) and _w[j] not in sg["nodes"]]
        if not _nb and RU.get("r28b", True):     # Gleis läuft in einem anderen Way weiter (Aarburg Gl. 2/3 Richtung Olten)
            for _w2 in ways.values():
                _ww = _w2["nodes"]
                if nc in _ww and _w2["id"] != sg["way"]:
                    _k = _ww.index(nc); _nb += [_ww[j] for j in (_k - 1, _k + 1) if 0 <= j < len(_ww) and _ww[j] not in sg["nodes"] and _ww[j] in SD]
        # Regel 28c: Nebengleis, das nahe am Planende seitlich ausläuft (Strecke im Bogen), läuft längs weiter
        _ez = CFG.get("edge_zone_m", 150)
        _near_end = SD[nc][0] - CFG["s_min"] < _ez or CFG["s_max"] - SD[nc][0] < _ez
        if RU.get("r28c", False) and not sg["pax"] and _nb and _near_end and (CFG["s_min"] <= SD[_nb[0]][0] <= CFG["s_max"]):
            LAT_CUT[nc] = CFG["s_min"] if SD[nc][0] - CFG["s_min"] < CFG["s_max"] - SD[nc][0] else CFG["s_max"]
            LAT_OWN[nc] = sg["id"]; EDGE_LONG.add(nc)
            continue
        # Regel 28e (3.11.2026, Sasslatsch: Schenkel nach Sagliains Sasslatsch als 60°-Stummel neben dem Abgang): endet ein
        # Personengleis an einem Randpunkt des Ausschnitts (Strecke läuft weiter, Nachbar nicht in den Daten) und läuft es
        # dort eher längs als quer, wird es wie Regel 28 bis an den Planrand gezogen. Nur Regionen (rules «r28e»).
        if RU.get("r28e", False) and not _nb and sg["pax"] and -2 * 10 ** 15 < nc < -10 ** 14 and len(sg["nodes"]) > 1:
            _np_ = sg["nodes"][-2] if end else sg["nodes"][1]
            _ds, _dd = SD[nc][0] - SD[_np_][0], SD[nc][1] - SD[_np_][1]
            if abs(_ds) >= abs(_dd) and abs(_ds) > 0:
                LAT_CUT[nc] = CFG["s_min"] if _ds < 0 else CFG["s_max"]
                LAT_OWN[nc] = sg["id"]
                continue
        # Regel 28f (3.11.2026, MOB Gruben/La Tine: Strecke im Bogen verliess den Plan seitlich als 60°-Stummel, daneben
        # der Abgang): Streckengleis (ohne service), das nahe am Planende seitlich ausläuft, läuft längs an den Planrand.
        # Nur Regionen (rules «r28f»).
        # Nur wenn das Gleis am Schnitt nahe der Achse liegt (4.11. abends, Sasslatsch: abzweigende 960 nach Sagliains liegt
        # 54 m daneben und wurde an den Planrand gezogen - Haken an der Weiche, Abgang hing in der Luft; ebenso Montbovon,
        # Montreux, Chamby, Zweisimmen). cfg «r28f_d_max» (8 m).
        if RU.get("r28f", False) and sg["pax"] and not sg["tags"].get("service") and _near_end \
                and abs(SD[nc][1]) <= CFG.get("r28f_d_max", 8.0):
            LAT_CUT[nc] = CFG["s_min"] if SD[nc][0] - CFG["s_min"] < CFG["s_max"] - SD[nc][0] else CFG["s_max"]
            LAT_OWN[nc] = sg["id"]; EDGE_LONG.add(nc)
            continue
        # Regel 28d: bei mehreren Nachbarn (Weiche am Wayende, Tecknau Süd) zählt der Nachbar ausserhalb des Ausschnitts
        if RU.get("r28d", False):
            _nb = sorted(_nb, key=lambda m: CFG["s_min"] <= SD[m][0] <= CFG["s_max"] if m in SD else True)
        if RU.get("r28", True) and _nb and not (CFG["s_min"] <= SD[_nb[0]][0] <= CFG["s_max"]):
            LAT_CUT[nc] = CFG["s_min"] if SD[_nb[0]][0] < CFG["s_min"] else CFG["s_max"]
            LAT_OWN[nc] = sg["id"]
            continue
        if RU.get("r15b", True) and sg["flat"] and sg["pax"] and CFG["s_min"] + 15 < SD[nc][0] < CFG["s_max"] - 15:
            PAX_SIDE.add(nc)
            continue        # Regel 15b: flaches Hauptgleis bleibt bis zu seinem Endpunkt gezeichnet (Däniken Gl. 4 verschwand)
        if RU["r15"] and CFG["s_min"] + 15 < SD[nc][0] < CFG["s_max"] - 15:
            # nach innen laufen, bis ein Gleis (Kette) erreicht ist: dort beginnt der Abgang
            chainnodes, cur, seg_ = [nc], ni, sg
            # nicht durch eine DKW hindurch weiterlaufen (S2 Konolfingen 1689231120: der Abgang hinter der DKW wanderte
            # über das kreuzende Gleis bis zur nächsten Weiche zurück) – der Abgang beginnt an der DKW
            while cur not in cand and not (RU.get("rand_flucht", True) and "slip" in ntag.get(cur, {}).get("railway:switch", "")):
                nxt = [x for x in segs if x is not seg_ and cur in (x["nodes"][0], x["nodes"][-1]) and not x["flat"]]
                if len(nxt) != 1: break
                chainnodes.append(cur); seg_ = nxt[0]
                cur = seg_["nodes"][-1] if seg_["nodes"][0] == cur else seg_["nodes"][0]
            # R5b (2.12.2026, Rothrist Industriegleis Nord, ohne Handlinien): endet der Weg nach innen an einer Verzweigung
            # der Nebengleise (nicht auf einem Gleis) und läge sie dort auf der Ebene eines fremden durchgehenden Gleises,
            # rückt sie eine Ebene nach aussen (Seite des Abgangs) – sonst liegt die Anlage unsichtbar auf dem Gleis
            # (Gleis auf Gleis) und der Pfeil scheint aus diesem Gleis zu kommen. cfg «nebengleis_seitlich_aus».
            if CFG.get("nebengleis_seitlich_aus", True) and cur not in cand and not sg["pax"] and cur in home and cur in SD:
                _lc = int(round(home[cur]))
                _bel = [c for c in C if c["lane"] == _lc and c["s0"] - 5 <= SD[cur][0] <= c["s1"] + 5
                        and not any(cur in x["nodes"] for x in c["segs"])]
                if _bel and abs(home[cur] - _lc) < 0.01:
                    _sgn = 1 if SD[nc][1] > d_at(_bel[0], SD[cur][0]) else -1
                    # erste freie Ebene nach aussen über die Länge der Weichenstrasse(n) an der Verzweigung
                    _gs = [x for o in segs if not o["flat"] and cur in (o["nodes"][0], o["nodes"][-1]) for x in (o.get("group") or [o])]
                    _r0 = min([x["s0"] for x in _gs] + [SD[cur][0]]); _r1 = max([x["s1"] for x in _gs] + [SD[cur][0]])
                    _ziel = next((_lc + _sgn * k_ for k_ in (1, 2, 3) if not any(
                        c["lane"] == _lc + _sgn * k_ and min(c["s1"], _r1) - max(c["s0"], _r0) > 0 for c in C)), _lc + _sgn)
                    home[cur] = _ziel; NG_SEITLICH.add(cur)
                    print(f"R5b Nebengleis seitlich: Verzweigung {cur} von Ebene {_lc} auf {_ziel} (Way {sg['way']})")
            # REGELN 2.6 (RG1, Luterbach-Attisholz, Oberbuchsiten, Niederbipp Industrie): die Verzweigung eines Anschlussgleises bekam ihre
            # Ebene aus der Lage des abgeschnittenen Endes (50 m neben der Strecke) und stand bis 15 Ebenen neben dem Bahnhof in der
            # Luft – sie liegt höchstens zwei Ebenen ausserhalb der Gleise.
            if cur not in cand and not sg["pax"] and cur in home and C:
                _h26 = min(max(home[cur], min(c["lane"] for c in C) - 2), max(c["lane"] for c in C) + 2)
                if _h26 != home[cur]: home[cur] = _h26; NG_SEITLICH.add(cur)
            # REGELN 1.6 (27.12.2026, Aarberg Zuckerfabrik): liegt die Verzweigung nur knapp neben der Ebene, auf der eines ihrer Gleise weiterläuft,
            # liegt sie auf dieser Ebene – sonst lägen zwei Gleise 1 px versetzt aufeinander.
            if cur not in cand and not sg["pax"] and cur in home and 0.01 < abs(home[cur] - round(home[cur])) < 0.3 and any(
                    o["nodes"][k_] == cur and home.get(o["nodes"][k_ - 1]) == round(home[cur]) for o in segs if not o["flat"] for k_ in (0, -1)):
                home[cur] = round(home[cur]); NG_SEITLICH.add(cur)
            for m in chainnodes:
                LAT_CUT[m] = SD[cur][0]; home[m] = home[cur]; LAT_CUR[m] = cur

# Weichenregel (Weichenstrasse): kommt der Zulauf schräg und gehen auf der
# anderen Seite mehrere Gleise ab, liegt die Weiche auf dem Abzweig, der dem
# Zulauf am nächsten ist. Die übrigen Gleise schwenken von dort aus ab.
# -> keine V-Formen, Weichenstrassen werden zu sauberen Fächern.
ends_L = collections.defaultdict(list); ends_R = collections.defaultdict(list)
for sg in segs:
    ends_L[sg["nodes"][-1]].append(sg); ends_R[sg["nodes"][0]].append(sg)
def far_lane(sg, n):
    m = sg["nodes"][-1] if sg["nodes"][0] == n else sg["nodes"][0]
    return seglane[sg["id"]] if sg["flat"] else home[m]
for n in list(home):
    if n in thru_fixed or n in EBENE_FEST: continue
    # an einer DKW laufen beide Gleise durch – kein Fächer (S2 Konolfingen 1689231120 landete auf der Ebene von Gl. 77)
    if RU.get("rand_flucht", True) and ntag.get(n, {}).get("railway:switch") == "double_slip" and n in EDGE_NODES and _rand_nn(n): continue
    for one, many in ((ends_L[n], ends_R[n]), (ends_R[n], ends_L[n])):
        if len(one) == 1 and not one[0]["flat"] and len(many) >= 2:
            y_in = far_lane(one[0], n)
            opts = [far_lane(sg, n) for sg in many]
            home[n] = min(opts, key=lambda l: abs(l - y_in))

# Abgeschnittene Enden flacher Gleise bleiben auf der Ebene ihres Gleises (Vorrang vor Weichenregeln)
for sg in segs:
    if sg["flat"] and sg["id"] in seglane:
        if sg["cut0"]: home[sg["nodes"][0]] = seglane[sg["id"]]
        if sg["cut1"]: home[sg["nodes"][-1]] = seglane[sg["id"]]
for n, l_ in EINSPUR_HOME.items(): home[n] = l_      # Punkt 4: Weiche am Randstück liegt auf der durchgehenden Ebene
for n, l_ in KOMPAKT_HOME.items(): home[n] = l_      # R1c: Weiche am verschobenen Randstück

# REGELN 2.3 (T0 Kreuzungen, 24.12.2026, Aarau Ost 289118753): wechselt ein durchgehendes Gleis an einer Weiche die Ebene und mündet
# dort von derselben Seite her ein Nebengleis, das von der anderen Seite des Gleises kommt, liegt die Weiche auf der Ebene vor dem
# Wechsel, der Wechsel folgt dahinter – sonst kreuzt das Nebengleis das Gleis, in das es mündet. Nicht neben Handlinien.
VOR_WECHSEL = set()
if not _HAND_KN:
    _an2 = collections.defaultdict(list)
    for sg in segs: _an2[sg["nodes"][0]].append((sg, 1)); _an2[sg["nodes"][-1]].append((sg, -1))      # 1 = läuft nach rechts weg
    for n, L_ in _an2.items():
        if len(L_) != 3 or n not in home: continue
        fl_ = [(x, r_) for x, r_ in L_ if x["flat"] and x["id"] in seglane]; dg_ = [(x, r_) for x, r_ in L_ if not x["flat"]]
        if len(fl_) != 2 or len(dg_) != 1 or fl_[0][1] == fl_[1][1] or dg_[0][0]["pax"]: continue
        f1, f2 = sorted(fl_, key=lambda q_: q_[1] != dg_[0][1])                 # f1: Gleis auf der Seite des Nebengleises
        l1, l2 = seglane[f1[0]["id"]], seglane[f2[0]["id"]]
        if abs(l1 - l2) < 0.5 or abs(home[n] - l2) > 0.01: continue
        g_ = dg_[0][0].get("group") or [dg_[0][0]]
        m_ = g_[0]["nodes"][0] if dg_[0][1] < 0 else g_[-1]["nodes"][-1]
        if m_ not in home or (home[m_] - l1) * (l2 - l1) >= 0: continue
        home[n] = l1; VOR_WECHSEL.add(n)
        print(f"REGELN 2.3 Weiche {n} vor dem Ebenenwechsel: Ebene {l2} auf {l1} (Way {dg_[0][0]['way']})")

# REGELN 2.4 (T0 Kreuzungen, 24.12.2026, Giesshübel 1263316996): von den beiden Linien durch die DKW läuft die flachere (weniger
# Ebenen) vor der DKW auf ihre Zielebene und dort waagrecht durch, die steilere kreuzt sie an der DKW als eine Schräge. Stumpen,
# die auf der Seite der steileren Linie erst hinter der DKW münden, beginnen hinter ihr – sonst stünden sie quer in der Schräge.
DKW_LINIEN = {}            # erste Schräge -> (Rolle, DKW, Ebene der DKW)
DKW_REQ = []
# REGELN 1.4 Stufe weg: die Weichenstrasse der Nebengleise läuft im Abstand neben der Strecke auf die Schräge zu, nicht auf ihr
for c in NAEHER:           # REGELN 1.4 (Aarau): zwei Weichenstrassen nacheinander auf dieselbe Seite stehen mindestens eine Ebene auseinander
    _fu = sorted({(SD[n][0], n) for x in segs if not x["flat"] and not x["pax"] for n, m in ((x["nodes"][0], x["nodes"][-1]), (x["nodes"][-1], x["nodes"][0]))
                  if n in home and m in home and home[m] > c["lane"] + 0.4 and SD[m][0] > SD[n][0] and any(n in (y["nodes"][0], y["nodes"][-1]) for y in c["segs"])})
    DKW_REQ += [(a_[0], b_[0], CFG["lane_px"], 2.0) for a_, b_ in zip(_fu, _fu[1:]) if b_[0] - a_[0] < 150]
STUFE_FUSS = set()         # Fuss der Schräge: ein Streckenabgang dort läuft in der Flucht der Schräge aus dem Plan (REGELN 2.3)
for n in STUFE_WEG:
    _am = [(x, x["nodes"][-1 if x["nodes"][0] == n else 0]) for x in segs if n in (x["nodes"][0], x["nodes"][-1])]
    for x_, f_ in _am:
        if x_["pax"] or x_["tags"].get("ref"): continue
        for y_, a_ in _am:
            if y_ is x_ or (SD[a_][0] - SD[n][0]) * (SD[f_][0] - SD[n][0]) <= 0 or f_ not in home or a_ not in home: continue
            DKW_REQ.append((min(SD[f_][0], SD[a_][0]), max(SD[f_][0], SD[a_][0]), 26.0 + abs(LY(home[a_]) - LY(home[f_])) / math.tan(math.radians(CFG["sw_angle"])), 2.0)); STUFE_FUSS.add(a_)
for n in DKW_DURCH:
    g1, g2 = [sg["group"] for sg in _end_at[n]]
    if g1 is g2 or n not in home or any("anchors" in g_[0] for g_ in (g1, g2)): continue
    e_ = lambda g_: (home[g_[0]["nodes"][0]], home[g_[-1]["nodes"][-1]])
    gU, gL = sorted((g1, g2), key=lambda g_: -abs(e_(g_)[1] - e_(g_)[0]))
    (ua, ub), (la, lb) = e_(gU), e_(gL)
    if not _dkw_ebenen(ua, ub, la, lb): continue
    if gU[0]["id"] in DKW_LINIEN or gL[0]["id"] in DKW_LINIEN: continue
    home[n] = lb; sD = SD[n][0]; _hoch = 1 if ua > lb else -1
    DKW_LINIEN[gU[0]["id"]] = ("steil", n, lb); DKW_LINIEN[gL[0]["id"]] = ("flach", n, lb)
    for x in gL[1:]:
        if x["s0"] >= sD: home[x["nodes"][0]] = lb
    for x in gU[1:]:                                      # Zwischenknoten der steilen Linie hinter der DKW: zwischen DKW und Ziel
        if x["s0"] > sD and x["nodes"][0] not in cand and gU[-1]["s1"] > sD: home[x["nodes"][0]] = float(np.interp(x["s0"], [sD, gU[-1]["s1"]], [lb, ub]))
    _t = math.tan(math.radians(CFG["sw_angle"])); _r = CFG["sw_radius"]; _px = lambda a_, b_: abs(LY(b_) - LY(a_)) / _t
    DKW_REQ += [(gU[0]["s0"], sD, _px(ua, lb) + _r + 2, 2.0), (sD, gU[-1]["s1"], _px(lb, ub) + _r + 2, 2.0), (gL[0]["s0"], sD, _px(la, lb) + 2 * _r + 4, 2.0)]
    _gr = collections.Counter(m for sg in segs for m in (sg["nodes"][0], sg["nodes"][-1])); _st = []
    for g_ in groups:
        m = g_[0]["nodes"][0]
        if g_ in (gU, gL) or _gr[m] != 1 or any(x["pax"] for x in g_) or m not in home: continue
        if (home[m] - lb) * _hoch > 0 and (ua - home[m]) * _hoch >= 0 and gU[0]["s0"] - 5 <= SD[m][0] < sD + 4 and g_[0]["s1"] > sD + 1.5: _st.append((SD[m][0], m, g_))
    _nk = sorted({x["nodes"][k_] for x in gL for k_ in (0, -1) if SD[x["nodes"][k_]][0] >= sD and _gr[x["nodes"][k_]] > 2}, key=lambda q: SD[q][0])
    _vor = {}
    for i_, (_, m, g_) in enumerate(sorted(_st, key=lambda q: abs(SD[q[1]][1]))):
        x = g_[0]; v = min(sD + 2 + 2 * i_ / len(_st), x["s1"] - 0.5); l_ = home[m]
        # zwei Stumpen auf derselben Ebene lägen aufeinander: der untere rückt eine Ebene näher und beginnt hinter der Schräge des
        # Nachbarn dort (der mündet hinter der vorigen Weiche der waagrechten Linie)
        _nb = _vor.get(l_ - _hoch)
        if _nb and any(q[1] != m and home[q[1]] == l_ and abs(SD[q[1]][1]) > abs(SD[m][1]) for q in _st):
            v0 = max([SD[q][0] for q in _nk if SD[q][0] < SD[_nb][0]] or [sD]) + 1
            if x["s1"] - v0 > 3:
                v = v0; DKW_REQ.append((v, x["s1"], 22.0, 2.0))
                for q in [m] + [y["nodes"][-1] for y in g_[:-1]]:
                    if home.get(q) == l_: home[q] = l_ - _hoch
        elif any(_gr[y["nodes"][-1]] > 2 for y in g_[:-1]) and not g_[0].get("anchor"): g_[0]["anchor"] = "b"          # erst hinter den eigenen Weichen auf die Zielebene
        _vor[home[m]] = g_[-1]["nodes"][-1]; SD[m] = (v, SD[m][1])
        x["p"] = np.array(x["p"]).copy(); x["p"][0, 0] = v; x["s0"] = v
        if home[m] == l_: DKW_REQ += [(sD, v, 8.0, 2.0), (v, g_[-1]["s1"], _px(home[m], home[g_[-1]["nodes"][-1]]) + 2 * _r + 12, 2.0)]
    DKW_REQ += [(SD[a_][0], SD[b_][0], 16.0, 2.0) for a_, b_ in zip(_nk, _nk[1:])]
    print(f"REGELN 2.4 DKW {n}: Ways {gL[0]['way']} waagrecht auf Ebene {lb:g}, {gU[0]['way']} als Schräge {ua:g}–{ub:g}, {len(_st)} Stumpen dahinter")

# REGELN 2.4 (24.12.2026, Zweisimmen Gl. 8): führt eine Schräge über mindestens zwei Ebenen zu einer DKW und zweigt vom selben Gleis davor
# ein Nebengleis auf eine Ebene dazwischen ab, bekommen beide Weichen eigenen Platz – sonst lägen beide Schrägen aufeinander.
for n in [] if _HAND_KN else sorted(ntag):
    if ntag[n].get("railway:switch") != "double_slip" or n not in home or n not in SD: continue
    if any(x["pax"] for x in segs if n in (x["nodes"][0], x["nodes"][-1])): continue      # nur DKW aus Nebengleisen (wie die gerade Linie unten)
    for x in segs:
        if x["flat"] or n not in (x["nodes"][0], x["nodes"][-1]): continue
        o_ = x["nodes"][0] if x["nodes"][-1] == n else x["nodes"][-1]
        if o_ not in home or o_ not in SD or abs(home[o_] - home[n]) < 1.5: continue
        for y in segs:
            if y is x or y["pax"] or not y["flat"] or y["id"] not in seglane: continue
            for a_, e_ in ((y["nodes"][0], y["nodes"][-1]), (y["nodes"][-1], y["nodes"][0])):
                if a_ == o_ or a_ not in home or a_ not in SD or home[a_] != home[o_] or e_ not in SD: continue
                if not min(home[n], home[o_]) < seglane[y["id"]] < max(home[n], home[o_]): continue
                if not min(SD[n][0], SD[o_][0]) < SD[a_][0] < max(SD[n][0], SD[o_][0]) or (SD[e_][0] - SD[a_][0]) * (SD[n][0] - SD[o_][0]) <= 0: continue
                DKW_REQ.append((min(SD[a_][0], SD[o_][0]), max(SD[a_][0], SD[o_][0]), 20.0, 2.0))
                print(f"REGELN 2.4 DKW {n}: Way {y['way']} zweigt neben der Schräge {x['way']} ab, eigener Platz")

# Weichen auf einer Weichenstrassen-Diagonale: x so setzen, dass der Punkt
# exakt auf der gezeichneten Diagonale liegt.
# Override "kreuzung": Anschlussknoten der kreuzenden Strecken auf das Gleis legen, durch das die Achse läuft
# (Kerzers: Murten-Lyss durch Gleis 1, Ins-Bern durch Gleis 6)
if OVR.get("kreuzung"):
    for _k, _end in (("a", 0), ("b", -1)):
        _cf = OVR["kreuzung"][_k]; _g = _cf.get("gleis")
        _ss = [sg for sg in segs if sg["way"] == _cf["way"]]
        if not _g or not _ss: continue
        _sg = (min(_ss, key=lambda x: x["s0"]) if _end == 0 else max(_ss, key=lambda x: x["s1"]))
        _ln = [seglane[x["id"]] for x in segs if x["ref"] == _g and x["id"] in seglane]
        if _ln: home[_sg["nodes"][_end]] = max(set(_ln), key=_ln.count)
# Override "knoten": {"<node>": "<gleisnummer>"} - Weichenknoten auf die Ebene dieses Gleises legen (Zofingen West)
for _n, _g in OVR.get("knoten", {}).items():
    _ln = [seglane[x["id"]] for x in segs if x["ref"] == _g and x["id"] in seglane]
    if _ln and int(_n) in home: home[int(_n)] = max(set(_ln), key=_ln.count)
for _n, _l in OVR.get("knoten_lane", {}).items():   # Override: Knoten auf eine bestimmte Ebene (Olten Nord, Gleis 314)
    home[int(_n)] = _l
KEIN_DKW_SYMBOL = set()          # DKW, deren eine Schräge im Plan schon vorher auf der Ebene liegt (REGELN 2.1): einfache Weichen, ein Symbol hinge in der Luft
xs_over = dict(LAT_CUT)
WEICHE_NACH = []
for _n, _ds in OVR.get("knoten_versatz_m", {}).items():   # Override: Weichenknoten längs verschieben (m), Platz für Schrägen
    if int(_n) in SD: xs_over[int(_n)] = SD[int(_n)][0] + _ds
if ARGS.dbg: print("LY", [(l, round(LY(l), 1)) for l in range(min(c["lane"] for c in C), max(c["lane"] for c in C) + 1)])
if ARGS.dbg: print("LATCUT", {k: round(v) for k, v in LAT_CUT.items()})
diag_dir = {}
WEICHE_START = []         # REGELN 2.3: Schräge, die erst hinter einer zweiten Weiche auf ihrer Startebene beginnt: Platz (wie REQ)
SCHRAEGE_FRUEH = []        # Schräge, die früher beginnen muss: (s0, s der Weiche darauf, Anfangsknoten, Weiche)
SPAET = {}                 # nach hinten gerückte Schrägen: Stumpen, die in sie münden, rücken mit
def _weichen_davor(g, b, lb):
    """x der letzten Weiche links von b auf dem Gleis (Ebene lb), in das die Weichenstrasse g bei b mündet; None ohne solche."""
    if _HAND_KN or not DKW_LINIEN: return None
    n_, xw_, ids_ = b, None, {x["id"] for x in g}
    for _ in range(12):
        nx_ = [x for x in ends_L.get(n_, []) if x["id"] not in ids_ and abs(home.get(x["nodes"][0], -99) - lb) < 0.01]
        if len(nx_) != 1: break
        n_ = nx_[0]["nodes"][0]
        if len(ends_L.get(n_, [])) >= 2: xw_ = Xm(xs_over.get(n_, SD[n_][0])); break
    return xw_
home.update(EBENE_AUF)
# REGELN 1.8 (2.1.2027, Pin md5o Reichenau-Tamins): auch die Zwischenknoten eines Wegs ohne Weiche bleiben zwischen den Ebenen seiner Enden
# (die Schätzung aus der Karte gab ihnen eine eigene Ebene: ein Buckel im Streckengleis)
def _buckel_weg():
    fl_ = [(seglane[sg["id"]], min(SD[sg["nodes"][0]][0], SD[sg["nodes"][-1]][0]), max(SD[sg["nodes"][0]][0], SD[sg["nodes"][-1]][0]), sg["id"])
           for sg in segs if seglane.get(sg["id"]) is not None]
    teile_ = []
    for kn_, st_ in _wege_ohne_weiche():          # Abschnitte ohne eigene Ebene
        i_ = 0
        for frei_, g_ in itertools.groupby(st_, key=lambda x: seglane.get(x["id"]) is None):
            n_ = len(list(g_))
            if frei_ and n_ > 1: teile_.append((kn_[i_:i_ + n_ + 1], st_[i_:i_ + n_]))
            i_ += n_
    for kn_, st_ in teile_:
        if any(n not in home or n not in SD for n in kn_): continue
        lo_, hi_ = sorted((home[kn_[0]], home[kn_[-1]])); alt_ = [home[n] for n in kn_[1:-1]]
        if all(lo_ - 0.01 <= h_ <= hi_ + 0.01 for h_ in alt_): continue
        ziel = hi_ if max(alt_) > hi_ else lo_; s0_, s1_ = min(SD[n][0] for n in kn_), max(SD[n][0] for n in kn_)
        if any(abs(l_ - ziel) < 0.5 and min(b_, s1_) - max(a_, s0_) > 1 for l_, a_, b_, _ in fl_): continue      # dort liegt schon ein Gleis
        for n in kn_[1:-1]: home[n] = min(max(home[n], lo_), hi_)
        print(f"REGELN 1.8 Buckel weg: Ways {[x['way'] for x in st_]} zwischen Ebene {lo_:g} und {hi_:g}")
if CFG.get("f10", True): _buckel_weg()
# REGELN 2.3 (26.12.2026, Biel Ost: 265 und Gl. B21 unterqueren die 410 nebeneinander): zwei Streckengleise, die im Tunnel als Schrägen in dieselbe
# Richtung laufen und sich in OSM nicht kreuzen, behalten ihre Reihenfolge; die vordere rückt nach vorn, die hintere nach hinten.
SCHRAEG_X = {}
def _schraegen_reihenfolge():
    tn_ = math.tan(math.radians(CFG["sw_angle"])); L_ = []
    for g in groups:
        a, b = g[0]["nodes"][0], g[-1]["nodes"][-1]
        if len(g) < 2 or "anchors" in g[0] or g[0].get("anchor") or g[0]["id"] in DKW_LINIEN or g[0]["id"] in TEIL_AB or not all(x["pax"] for x in g): continue
        if not any(x["tags"].get("tunnel") not in (None, "no") for x in g): continue           # nur wo beide im Tunnel unterqueren
        la, lb = LY(home[a]), LY(home[b])
        if abs(la - lb) < 1: continue
        need_ = abs(lb - la) / tn_ + 2 * CFG["sw_radius"]; lo_, hi_ = Xm(g[0]["s0"]), max(Xm(g[-1]["s1"]) - need_, Xm(g[0]["s0"]))
        c_ = (Xm(g[0]["diag"][0]) + Xm(g[0]["diag"][1])) / 2
        q_ = [SD[n] for x in g for n in x["nodes"]]
        if q_[0][1] == q_[-1][1]: continue
        L_.append(dict(g=g, need=need_, la=la, lb=lb, r=1 if lb > la else -1, lo=lo_, hi=hi_, q=min(max(c_ - need_ / 2, lo_), hi_), p=q_, kn={n for x in g for n in x["nodes"]}))
    def _s_bei(p_, d_):
        for u_, v_ in zip(p_, p_[1:]):
            if min(u_[1], v_[1]) <= d_ <= max(u_[1], v_[1]) and u_[1] != v_[1]: return u_[0] + (v_[0] - u_[0]) * (d_ - u_[1]) / (v_[1] - u_[1])
        return None
    for u_, v_ in itertools.combinations(L_, 2):
        if u_["r"] != v_["r"] or (u_["kn"] & v_["kn"]) - MUENDET_HINTEN or min(max(u_["la"], u_["lb"]), max(v_["la"], v_["lb"])) - max(min(u_["la"], u_["lb"]), min(v_["la"], v_["lb"])) < 1: continue
        lo_ = max(min(q[1] for q in z_["p"]) for z_ in (u_, v_)); hi_ = min(max(q[1] for q in z_["p"]) for z_ in (u_, v_))
        if hi_ - lo_ < 3: continue
        df_ = [_s_bei(u_["p"], d_) - _s_bei(v_["p"], d_) for d_ in np.linspace(lo_ + 0.1, hi_ - 0.1, 9)]
        if not (all(x < 0 for x in df_) or all(x > 0 for x in df_)) or max(map(abs, df_)) > 60: continue
        vo_, hi2_ = (u_, v_) if df_[0] < 0 else (v_, u_)                    # vo_ liegt in OSM vorn (kleineres s auf gleicher Höhe)
        fuss_ = lambda z_: z_["q"] - z_["r"] * z_["la"] / tn_               # Lage der 60°-Linie auf der Höhe 0
        fehlt_ = fuss_(vo_) + 20 - fuss_(hi2_)
        # der Warp gibt den Platz vom Fuss der vorderen bis zum Kopf der hinteren
        px_ = 20 + hi2_["need"] + (hi2_["r"] * hi2_["la"] - vo_["r"] * vo_["la"]) / tn_
        if hi2_["p"][-1][0] - vo_["p"][0][0] > 10: WEICHE_START.append((vo_["p"][0][0], hi2_["p"][-1][0], px_, 1.0))
        if fehlt_ <= 0.5: continue
        r1_ = min(fehlt_, vo_["q"] - vo_["lo"]); vo_["q"] -= r1_; r2_ = min(fehlt_ - r1_, hi2_["hi"] - hi2_["q"]); hi2_["q"] += r2_
        SCHRAEG_X[vo_["g"][0]["id"]] = vo_["q"]; SCHRAEG_X[hi2_["g"][0]["id"]] = hi2_["q"]
        print(f"REGELN 2.3 Schrägen {vo_['g'][0]['way']} vor {hi2_['g'][0]['way']} wie in OSM ({r1_:.0f} + {r2_:.0f} von {fehlt_:.0f} px)")
_schraegen_reihenfolge()
for g in groups:
    if len(g) < 2: continue
    a, b = g[0]["nodes"][0], g[-1]["nodes"][-1]
    la, lb = home[a], home[b]
    if "anchors" in g[0]:
        A_s = [x[0] for x in g[0]["anchors"]]; A_l = [x[1] for x in g[0]["anchors"]]
        for sg in g[1:]:
            n = sg["nodes"][0]
            if any(k == 2 for k, _, _ in cand.get(n, [])): continue
            if n in cand: home[n] = float(np.interp(Xm(sg["s0"]), [Xm(v) for v in A_s], A_l))
            xs_over[n] = sg["s0"]
            i = max(1, min(len(A_s) - 1, int(np.searchsorted(A_s, sg["s0"]))))
            ddx = Xm(A_s[i]) - Xm(A_s[i - 1]); ddy = LY(A_l[i]) - LY(A_l[i - 1])
            L_ = math.hypot(ddx, ddy) or 1; diag_dir[n] = (ddx / L_, ddy / L_)
        continue
    d0, d1 = g[0]["diag"]
    # mit den endgültigen Ebenen neu bemessen (Standardfigur in Pixeln, Lage um die Mitte)
    need_px = abs(LY(lb) - LY(la)) / math.tan(math.radians(CFG["sw_angle"])) + 2 * CFG["sw_radius"]
    lo_px, hi_px = Xm(g[0]["s0"]), Xm(g[-1]["s1"])
    # REGELN 2.1 (27.12.2026, Chur Gl. 69 vor der DKW 2522155014): zweigt am Zielgleis schon vor dem Ende der Kette ein Gleis durch eine DKW
    # auf eine andere Ebene ab, muss die Nebengleis-Schräge dort unten sein – sonst rutscht diese Weiche hinter die nächsten und der Fahrweg fehlt
    if la != lb and not g[0].get("anchor") and g[0]["id"] not in DKW_LINIEN and not any(x_["pax"] for x_ in g):
        for y_ in g[1:]:
            n = y_["nodes"][0]
            if n in SD and home.get(n) == lb and any(z_["nodes"][0] == n and not any(z_ is x_ for x_ in g) and not z_["pax"] and
                                                     ntag.get(z_["nodes"][-1], {}).get("railway:switch") == "double_slip" and home.get(z_["nodes"][-1]) == lb and
                                                     home.get((z_.get("group") or [z_])[-1]["nodes"][-1], lb) != lb for z_ in segs):
                hn_ = Xm(SD[n][0]) - CFG["sw_radius"]
                if lo_px + need_px <= hn_ < hi_px:
                    hi_px = hn_; KEIN_DKW_SYMBOL.update(q_ for z_ in segs if n in z_["nodes"] for q_ in z_["nodes"] if q_ != n)      # ihre vierte Schräge ist jetzt schon unten
                    print(f"REGELN 2.1 Schräge {g[0]['way']} endet vor der Weiche {n}")
                break
    if a in FAECHER and a in xs_over and la != lb:          # das nächste Gleis des Fächers zweigt erst hinter der Weiche ab, der Warp gibt den Platz
        lo_px = max(lo_px, Xm(xs_over[a]) + CFG["sw_radius"] + 2)
        WEICHE_START.append((SD[a][0], g[-1]["s1"], need_px + CFG["sw_radius"] + 6, 1.0))
    c_px = (Xm(d0) + Xm(d1)) / 2
    q0p = min(max(c_px - need_px / 2, lo_px), max(hi_px - need_px, lo_px))
    if any(x_["nodes"][0] in FAECHER for x_ in g[1:]) and a not in FAECHER: q0p = lo_px
    elif g[0].get("anchor") == "b": q0p = max(hi_px - need_px, lo_px)
    elif g[0].get("anchor") == "a": q0p = lo_px
    if TEIL_AB.get(g[0]["id"]) is not None: q0p = min(max(lo_px, Xm(TEIL_AB[g[0]["id"]])), max(hi_px - need_px, lo_px))
    if g[0]["id"] in SCHRAEG_X: q0p = min(max(lo_px, SCHRAEG_X[g[0]["id"]]), max(hi_px - need_px, lo_px))
    _dl = DKW_LINIEN.get(g[0]["id"])
    if _dl and _dl[0] == "steil":       # REGELN 2.4: Schräge kreuzt die Ebene der DKW an der DKW
        q0p = Xm(SD[_dl[1]][0]) - CFG["sw_radius"] - abs(LY(_dl[2]) - LY(la)) / math.tan(math.radians(CFG["sw_angle"]))
    elif _dl: q0p = max(min(q0p, Xm(SD[_dl[1]][0]) - need_px - 2), lo_px)      # flachere Linie: vor der DKW auf ihrer Zielebene
    else:
        # REGELN 2.3 (T0 Kreuzungen, 24.12.2026, Giesshübel D2): eine Nebengleis-Schräge erreicht ihr Zielgleis erst hinter den Weichen,
        # die auf ihm vor ihrer eigenen Weiche liegen (Reihenfolge wie in OSM). Nur wo der Platz bis zur Weiche reicht, und nur in
        # Plänen, in denen die Linien einer DKW oben neu gelegt wurden (sie verschieben den Fächer daneben).
        _wx = _weichen_davor(g, b, lb) if la != lb and not any(x["pax"] for x in g) else None
        if _wx is not None and q0p + need_px - CFG["sw_radius"] < _wx and min(_wx + CFG["sw_radius"] + 4, hi_px) - need_px >= lo_px:
            q1_ = min(_wx + CFG["sw_radius"] + 4, hi_px); print(f"REGELN 2.3 Schräge {g[0]['way']} erreicht Weiche {b} erst nach der vorigen Weiche ({q1_ - q0p - need_px:.0f} px)")
            q0p = q1_ - need_px; SPAET[g[0]["id"]] = g
    # REGELN 2.4 (RG2, 25.12.2026, Killwangen 1219183231): zweigt an einer Weiche/DKW auf dieser Schräge eine zweite Schräge ab, bleibt ihr
    # bis zu ihrer nächsten Weiche der eigene Platz – sonst mündet sie erst hinter ihr (Kreuzung ohne OSM-Grund). Rückt nur, wo er fehlt.
    if not _dl and la != lb and not g[0].get("anchor"):
        _tn = math.tan(math.radians(CFG["sw_angle"]))
        for y_ in g[1:]:
            n = y_["nodes"][0]
            if n not in home or not min(la, lb) < home[n] < max(la, lb): continue
            for z_ in segs:
                if z_["flat"] or not z_["pax"] or z_["nodes"][0] != n or any(z_ is x_ for x_ in g): continue
                m_ = (z_.get("group") or [z_])[-1]["nodes"][-1]
                if m_ not in home or m_ not in SD or home[m_] == home[n]: continue
                fehlt_ = q0p + CFG["sw_radius"] + abs(LY(home[n]) - LY(la)) / _tn + abs(LY(home[m_]) - LY(home[n])) / _tn + 2 * CFG["sw_radius"] - Xm(SD[m_][0])
                if fehlt_ > 1: SCHRAEGE_FRUEH.append((g[0]["s0"], SD[n][0], a, n))
                if fehlt_ > 1 and q0p - lo_px > 1:
                    q0p = max(q0p - fehlt_, lo_px); print(f"REGELN 2.4 Schräge {g[0]['way']} beginnt früher: Platz für Way {z_['way']} ab Weiche {n} ({fehlt_:.0f} px)")
    # REGELN 2.3 (25.12.2026, Biel Ost 1599286268): liegt eine weitere Weiche noch auf der Startebene, beginnt die Schräge erst hinter ihr,
    # sonst rutscht sie vor die Anfangsweiche. Nur wo an beiden ein Gleis von derselben Seite mündet, das äussere an der hinteren: sie würden sich kreuzen. 
    # Der Warp gibt ihr den Platz. Nur Streckengleise, die am Planrand enden (b < 0): im Innern gibt ihn das nächste Gleis.
    _von = lambda m_: [home[h_["nodes"][0]] - la for h_ in segs if h_["nodes"][-1] == m_ and not any(h_ is x_ for x_ in g) and h_["nodes"][0] in home and abs(home[h_["nodes"][0]] - la) > 0.5]
    if not _dl and all(x_["pax"] for x_ in g) and abs(la - lb) > 1e-6 and hi_px - need_px - lo_px < 2 and isinstance(b, int) and b < 0 and a in SD and any(
            home.get(m_) == la and SD[m_][0] - SD[a][0] > 5 and any(u_ * v_ > 0 and abs(v_) > abs(u_) for u_ in _von(a) for v_ in _von(m_)) for m_ in (y_["nodes"][0] for y_ in g[1:])):
        WEICHE_START.append((g[0]["s0"], g[-1]["s1"], need_px + 24.0, 1.0)); print(f"REGELN 2.3 Schräge {g[0]['way']}: Platz für eine zweite Weiche hinter {a} auf der Startebene")
    d0, d1 = Xm_inv(q0p), Xm_inv(min(q0p + need_px, hi_px))
    for x_ in g: x_["diag"] = (d0, d1)
    # REGELN 1.14 (26.12.2026, Biel Gl. 6/7 vor Gl. 9/10): eine Weiche vor einer Weiche, die noch auf dem Startgleis liegt, liegt auch dort –
    # sonst rutscht sie auf der Schräge hinter ihre Nachfolgerin, und ihr Abzweig beginnt als loses Stück auf der Schräge.
    _kn = [y_["nodes"][0] for y_ in g[1:]]; _start = [n_ for i_, n_ in enumerate(_kn) if abs(home[n_] - la) > 1e-6 and any(home[m_] == la for m_ in _kn[i_ + 1:])]
    for n_ in _start if abs(la - lb) > 0.5 and not _dl else []:
        if n_ in cand: continue
        home[n_] = la; print(f"REGELN 1.14 Weiche {n_} liegt vor der nächsten auf dem Startgleis")
    for sg in g[1:]:
        n = sg["nodes"][0]
        if abs(la - lb) < 1e-6: continue
        if _dl and (n == _dl[1] or _dl[0] == "flach" and SD[n][0] >= SD[_dl[1]][0]):
            if _dl[0] == "steil": xs_over[n] = SD[n][0]
            continue
        if n in cand:
            if any(k == 2 for k, _, _ in cand[n]): continue      # Kreuzung: Gleis läuft durch
            home[n] = min((l for _, _, l in cand[n]), key=lambda l: abs(l - home[n]))  # Abzweig
        home[n] = min(max(home[n], min(la, lb)), max(la, lb))   # Weiche liegt auf der Diagonale
        f = min(max((LY(home[n]) - LY(la)) / (LY(lb) - LY(la)), 0), 1)
        # Lage auf der gezeichneten Diagonale in px rechnen (Entzerrung ist nicht linear)
        q0p, q1p = Xm(d0), Xm(d1)
        runp = abs(LY(lb) - LY(la)) / math.tan(math.radians(CFG["sw_angle"]))
        xa_p = q0p + max(q1p - q0p - runp, 0) / 2; xb_p = xa_p + min(runp, q1p - q0p)
        if f <= 1e-6 or f >= 1 - 1e-6:
            # Weiche auf dem Start-/Zielgleis: vor bzw. hinter der Ausrundung, auf dem geraden Gleis
            if n in _start and Xm(SD[n][0]) < q0p - 1: continue             # bleibt an ihrem Ort vor der nächsten Weiche
            xs_over[n] = Xm_inv(q0p - 1 if f <= 1e-6 else xb_p + CFG["sw_radius"] + 1)
            WEICHE_NACH.append(n)
            continue
        xs_over[n] = Xm_inv(xa_p + f * (xb_p - xa_p))
        for m_ in ANLAUF.get(n, []): xs_over[m_] = min(SD[m_][0], xs_over[n])
        e0, e1 = Xm_inv(xa_p), Xm_inv(xb_p)
        ddx = Xm(e1) - Xm(e0); ddy = LY(lb) - LY(la)
        L_ = math.hypot(ddx, ddy); diag_dir[n] = (ddx / L_, ddy / L_)
_endz = collections.Counter(m for sg in segs for m in (sg["nodes"][0], sg["nodes"][-1]))
for gS in SPAET.values():
    for w_ in [x["nodes"][0] for x in gS[1:] if x["nodes"][0] in diag_dir]:
        for g in groups:
            a = g[0]["nodes"][0]
            if g is gS or g[-1]["nodes"][-1] != w_ or _endz[a] != 1 or any(x["pax"] for x in g): continue
            if abs(home[a] - home[gS[0]["nodes"][0]]) < 0.01: home[a] = home[w_]          # läge sonst auf dem Gleis, aus dem die Schräge kommt
            xw_ = Xm(xs_over[w_]); need_px = abs(LY(home[a]) - LY(home[w_])) / math.tan(math.radians(CFG["sw_angle"])) + (2 * CFG["sw_radius"] if home[a] != home[w_] else 0)
            for i_, x in enumerate(g):          # kurzer Stumpen: Prellbock, Schräge, Weiche
                if len(g) > 1: x["diag"] = (Xm_inv(xw_ - need_px), Xm_inv(xw_))
                if i_: home[x["nodes"][0]] = home[w_]; xs_over[x["nodes"][0]] = xs_over[w_]
            _sa = Xm_inv(xw_ - max(need_px, 32) - 8)         # waagrechter Stumpen länger: Pfeil oder Prellbock neben dem Nachbarn
            xs_over[a] = _sa; SD[a] = (_sa, SD[a][1]); g[0]["s0"] = _sa; g[-1]["s1"] = xs_over[w_]
            g[0]["p"] = np.array(g[0]["p"]).copy(); g[0]["p"][0, 0] = _sa
# 1.7 (24.12.2026, Zweisimmen Gl. 4/5): wurde eine Weiche hinter die Ausrundung gelegt (oben), fehlt der nächsten Schräge ihr
# Platz und deren Ende läge vor dem Anfang (kurzer Schwanz neben der Weiche). Die folgende Weiche rückt nach, höchstens zwei.
for n_ in [m_ for m_ in WEICHE_NACH if m_ in xs_over and m_ in SD]:
    dx_ = xs_over[n_] - SD[n_][0]
    if abs(dx_) < 1.0: continue
    r_ = 1 if dx_ > 0 else -1; w_ = n_
    for _ in range(2):
        nf_ = [o for o in segs if not o["flat"] and len(o.get("group") or [o]) == 1 and o["nodes"][0 if r_ > 0 else -1] == w_]
        if len(nf_) != 1 or not nf_[0]["pax"]: break             # nur Strecken- und Perrongleise, Depotfächer bleiben
        m_ = nf_[0]["nodes"][-1 if r_ > 0 else 0]
        if m_ not in SD or m_ in xs_over or m_ in LAT_CUR or abs(home[m_] - home[w_]) < 0.5: break
        xw_, xm_ = Xm(xs_over[w_]), Xm(SD[m_][0])
        soll_ = xw_ + r_ * (abs(LY(home[m_]) - LY(home[w_])) / math.tan(math.radians(CFG["sw_angle"])) + 2 * CFG["sw_radius"])
        if (xm_ - soll_) * r_ >= -0.5: break
        # nicht über die nächste Weiche auf seinem Gleis hinaus
        fl_ = [Xm(SD[q_][0]) for o in segs if o["flat"] and m_ in o["nodes"] for q_ in (o["nodes"][0], o["nodes"][-1]) if q_ != m_ and (SD[q_][0] - SD[m_][0]) * r_ > 0]
        if any((soll_ - f_) * r_ > -8 for f_ in fl_): break
        xs_over[m_] = Xm_inv(soll_); w_ = m_
        print(f"1.7 Weiche {m_} rückt {abs(soll_ - xm_):.0f} px nach (hinter {n_})")
# REGELN 2.1 (27.12.2026, Rothenbrunnen, Untervaz-Trimmis): eine Weiche rutschte auf ihrer Schräge über die nächste Weiche desselben
# Nebengleises hinaus (in OSM 10–30 m weiter); die Gleise dahinter begannen vor der Schräge und kreuzten sie. Die nächste Weiche rückt nach.
for w_ in [n_ for n_ in diag_dir if n_ in xs_over and n_ in SD]:
    for o in [o for o in segs if not o["pax"] and w_ in (o["nodes"][0], o["nodes"][-1]) and len(o.get("group") or [o]) == 1]:
        m_ = o["nodes"][-1] if o["nodes"][0] == w_ else o["nodes"][0]
        if m_ == w_ or m_ not in SD or m_ not in home or m_ in xs_over or m_ in LAT_CUR or abs(home[m_] - home[w_]) > 0.01 or _endz[m_] < 3: continue
        r_ = 1 if SD[m_][0] > SD[w_][0] else -1; xw_, xm_ = Xm(xs_over[w_]), Xm(SD[m_][0])
        if (xm_ - xw_) * r_ >= 0: continue
        fl_ = [Xm(SD[q_][0]) for x in segs if x is not o and m_ in (x["nodes"][0], x["nodes"][-1]) for q_ in (x["nodes"][0], x["nodes"][-1]) if q_ != m_ and (SD[q_][0] - SD[m_][0]) * r_ > 0]
        soll_ = xw_ + r_ * CFG["sw_radius"]
        if abs(soll_ - xm_) < 10: continue             # so wenig deckt die Ausrundung; verschoben stünde das Gleis über die Schräge vor (Däniken)
        if any((f_ - soll_) * r_ < 20 for f_ in fl_): continue             # nicht über die übernächste hinaus
        xs_over[m_] = Xm_inv(soll_); print(f"REGELN 2.1 Weiche {m_} rückt {abs(soll_ - xm_):.0f} px nach (hinter {w_} auf der Schräge)")
STUMPEN_DIAG = set()
# R5b (2.12.2026): ein seitlicher Abgang beginnt «direkt am inneren Ende» (LAT_CUR) – liegt dieses Ende als Weiche auf
# einer Diagonale (eigene Längslage oben gesetzt), rücken die abgeschnittenen Knoten mit (sonst loses Stück dahinter,
# Rothrist Industriegleis Nord). cfg «nebengleis_seitlich_aus».
if CFG.get("nebengleis_seitlich_aus", True):
    if C:                      # REGELN 2.6 (RG1): auch die Verzweigung, die erst mit ihrer Weichenstrasse so weit hinausrückte (Niederbipp Industrie)
        NG_SEITLICH |= {c_ for c_ in LAT_CUR.values() if c_ not in cand and (home[c_] < min(c["lane"] for c in C) - 1 or home[c_] > max(c["lane"] for c in C) + 1)
                        and not any(sg["pax"] for sg in segs if c_ in (sg["nodes"][0], sg["nodes"][-1]))}
    for m_, c_ in LAT_CUR.items():
        if c_ in NG_SEITLICH and c_ in xs_over and m_ in xs_over and abs(xs_over[m_] - xs_over[c_]) > 0.5 and xs_over[m_] == LAT_CUT.get(m_):
            xs_over[m_] = xs_over[c_]
    # Stumpen, der an einer Weiche auf einer Nebengleis-Diagonale hängt (Weiche dort neu in x gelegt), beginnt an der Weiche
    # und läuft als kurzer Stumpen in seiner Richtung – sonst liegt er auf der falschen Seite seiner Weiche und überdeckt sich
    # (Rothrist Stumpengleis 773837139/140). Nur tote Äste (Nebengleise, Knoten mit höchstens zwei Gleisen). cfg «stumpen_diag_px».
    _deg = collections.Counter(n_ for sg in segs for n_ in (sg["nodes"][0], sg["nodes"][-1]))
    _ngs_nodes = {n_ for g in groups if any(m_ in NG_SEITLICH for x in g for m_ in (x["nodes"][0], x["nodes"][-1])) for x in g for n_ in x["nodes"]}
    for w_ in [n_ for n_ in diag_dir if n_ in xs_over and n_ in SD and n_ in _ngs_nodes]:     # nur an nach aussen gerückten Strassen
        dx_ = xs_over[w_] - SD[w_][0]
        if abs(dx_) < 1.0: continue
        for st_ in [o for o in segs if w_ in (o["nodes"][0], o["nodes"][-1])]:
            g_ = st_.get("group") or [st_]
            if st_["pax"] or not (g_[0]["nodes"][0] == w_ or g_[-1]["nodes"][-1] == w_): continue
            ast_, rand_, ok_ = [], [w_], True
            seen_ = {w_}; cur_segs = [st_]
            while cur_segs and ok_:
                o = cur_segs.pop()
                for m_ in (o["nodes"][0], o["nodes"][-1]):
                    if m_ in seen_: continue
                    seen_.add(m_)
                    if _deg[m_] > 2 or m_ in LAT_CUR: ok_ = False; break
                    ast_.append(m_)
                    cur_segs += [x for x in segs if x is not o and m_ in (x["nodes"][0], x["nodes"][-1])]
                if any(x["pax"] for x in cur_segs): ok_ = False
            if ok_ and ast_ and len(ast_) <= 6:
                # als kurzer Stumpen in seiner Richtung ab der Weiche (kartographisch gekürzt, Daniel 20.11.)
                o_ = {m_: SD[m_][0] - SD[w_][0] for m_ in ast_}
                if not (all(v > 0 for v in o_.values()) or all(v < 0 for v in o_.values())): continue
                om_ = max(abs(v) for v in o_.values()); sg_ = 1 if next(iter(o_.values())) > 0 else -1
                Lp_ = CFG.get("stumpen_diag_px", 18.0)
                s_e = Xm_inv(Xm(xs_over[w_]) + sg_ * Lp_)
                for m_, v_ in o_.items(): xs_over[m_] = xs_over[w_] + abs(v_) / om_ * (s_e - xs_over[w_]); STUMPEN_DIAG.add(m_)
                print(f"R5b Stumpen an Diagonal-Weiche {w_}: {len(ast_)} Knoten als {Lp_:.0f}-px-Stumpen")

# ------------------------------------------------------ 5. Zeichnen
s_lo = min(c["s0"] for c in C); s_hi = max(c["s1"] for c in C)
maxlane = max(c["lane"] for c in C)
W = CFG["margin_x"] * 2 + Xm(s_hi) - Xm(s_lo)
build_ly()
H = CFG["margin_y"] + LY(min(c["lane"] for c in C)) + 105
X = lambda s: CFG["margin_x"] + Xm(s) - Xm(s_lo)
Y = lambda l: CFG["margin_y"] + LY(l)

# Pixelwerte der Ausnahmen mitführen (Schritt V4, 20.11.2026, REGELN 4.11): Werkstatt-Overrides (NE, Oktober) enthalten
# Längspositionen in Plan-px («x:» in zeichnen, perrons_px, nummern_px, dkw_px). Sie gelten für den Warp ihres Baus. Ändert
# der Code den Warp (neue Regeln strecken/stauchen den Plan), lagen die Stücke daneben (Auvernier: Linie 219 endete 82 px
# vor Gl. 3). <key>_warp_bezug.json = Warp, für den die px-Werte gesetzt wurden: px -> Streckenposition s (alter Warp)
# -> px (heutiger Warp). Ausserhalb des Warp-Bereichs (Planrand, Abgänge) gleicher Versatz wie am Rand.
_PXB = None
if CFG.get("px_mitfuehren", True) and os.path.exists(f"{key}_warp_bezug.json"):
    _PXB = json.load(open(f"{key}_warp_bezug.json"))
    _PXB_X = [CFG["margin_x"] + v - float(np.interp(s_lo, _PXB["s"], _PXB["x"])) for v in _PXB["x"]]
def PXW(x):
    if _PXB is None: return float(x)
    x = float(x)
    if x <= _PXB_X[0]: return x + X(_PXB["s"][0]) - _PXB_X[0]
    if x >= _PXB_X[-1]: return x + X(_PXB["s"][-1]) - _PXB_X[-1]
    return X(float(np.interp(x, _PXB_X, _PXB["s"])))

# U-Abgang (Schritt M, 7.11.2026, Vorschlag D. Eckenstein, Montreux Linie 120): kehrt eine Strecke vor dem Planrand um
# (Wendeschleife, die Achse läuft zuerst weiter und dann zurück) und verlässt den Plan seitlich nach hinten, entstand
# bisher ein Knick über 90°: das Gleis tauchte über mehrere Ebenen ab und die Schräge lief zurück quer über den Bahnhof.
# Neu bleibt die Strecke ab dem letzten Gleis mit Ebene auf dieser Ebene bis zum Wendepunkt; dort zeichnet der Abgang
# ein U mit zwei Ausrundungen (siehe SIDE unten). cfg «u_abgang» (vorerst nur Region MOB).
U_ABGANG = {}       # Randknoten -> dict(lane, arr, s_w, pfad)
if CFG.get("u_abgang", False):
    _ua_nb = collections.defaultdict(list)
    for sg in segs:
        if not sg["pax"]: continue
        _ua_nb[sg["nodes"][0]].append((sg, sg["nodes"][-1])); _ua_nb[sg["nodes"][-1]].append((sg, sg["nodes"][0]))
    for sg0 in segs:
        if not sg0["pax"] or not (sg0["cut0"] or sg0["cut1"]): continue
        _ref0 = sg0["tags"].get("ref")
        for end in (0, 1):
            if not sg0["cut%d" % end]: continue
            n0 = sg0["nodes"][-1 if end else 0]
            if n0 not in SD or abs(SD[n0][1]) <= d_lim_at(SD[n0][0]) - 25: continue     # nur seitliche Abgänge
            # vom Randknoten der Strecke entlang (gleiche Liniennummer) bis zum ersten Gleis mit Ebene
            pfad = [n0]; cur, prev_sg = n0, sg0; ziel = None; seen = {n0}
            if seglane.get(sg0["id"]) is not None: continue
            nxt = sg0["nodes"][0] if end else sg0["nodes"][-1]
            while True:
                pfad.append(nxt); seen.add(nxt)
                if seglane.get(prev_sg["id"]) is not None: ziel = (prev_sg, nxt); break
                weiter = [(s_, m_) for s_, m_ in _ua_nb[nxt] if s_ is not prev_sg and m_ not in seen and s_["tags"].get("ref") == _ref0]
                if len(weiter) != 1: break
                prev_sg, nxt = weiter[0]
                if seglane.get(prev_sg["id"]) is not None: ziel = (prev_sg, nxt); pfad.append(nxt); break
            if not ziel or len(pfad) < 3: continue
            ss = [SD[m_][0] for m_ in pfad if m_ in SD]
            if len(ss) != len(pfad): continue
            s_m = ss[-1]                                   # letzter Knoten auf dem Gleis mit Ebene
            arr = 1 if max(ss) - s_m > min(ss) - s_m and max(ss) > s_m + 3 else (-1 if min(ss) < s_m - 3 else 0)
            if not arr: continue
            s_w = max(ss) if arr > 0 else min(ss)
            if abs(s_w - ss[0]) < 3: continue                 # kein Rücklauf: Abgang ist nicht rückwärts
            if (ss[0] - s_w) * arr >= 0: continue
            lane_ = seglane[ziel[0]["id"]]
            U_ABGANG[n0] = dict(lane=lane_, arr=arr, s_w=s_w, pfad=pfad, sg=sg0["id"])
            for m_ in pfad[:-1]:
                home[m_] = lane_
                if (SD[m_][0] - s_w) * arr < 0 and m_ != pfad[-1]:
                    # nach dem Wendepunkt (Rücklauf): x nicht zurück, sondern am Wendepunkt
                    i_w = ss.index(s_w)
                    if pfad.index(m_) < i_w: xs_over[m_] = s_w
            if ARGS.dbg or os.environ.get("SEGDUMP"): print("U-ABGANG", n0, "Ebene", lane_, "Richtung", arr, "Wende s", round(s_w), "Knoten", len(pfad))

# Schritt E, V2: eine Kreuzung ohne Verbindung (Mittelstück, Durchschneidung) liegt in der Mitte zwischen zwei Ebenen. Je
# Linie die Ebenen der nächsten Knoten davor/danach (andere Kreuzungen übersprungen); die Linie mit dem kleinsten
# Ebenenwechsel bestimmt die Mitte (Montreux: 9963 zwischen 5 und 6, 1838 zwischen 6 und 7, 6524 zwischen 4 und 5).
X_HALB = {}
def _x_halb():
    if not X_LINIE: return
    _nb = collections.defaultdict(list)
    for sg in segs:
        _nb[sg["nodes"][0]].append((sg["way"], sg["nodes"][-1])); _nb[sg["nodes"][-1]].append((sg["way"], sg["nodes"][0]))
    def _weiter(X_, w0_, m_, tiefe=0):
        while m_ in X_LINIE and m_ not in X_DURCH and m_ not in DKW_AUTO and tiefe < 6:
            k_ = X_LINIE[m_].get(w0_)
            nx_ = [(w_, q_) for w_, q_ in _nb[m_] if q_ != X_ and X_LINIE[m_].get(w_) == k_ and k_ is not None]
            if not nx_: return None
            X_, (w0_, m_) = m_, nx_[0]; tiefe += 1
        return home.get(m_)
    for X_, lw_ in X_LINIE.items():
        if X_ in DKW_AUTO or X_ not in home: continue
        best = None
        for k_ in set(lw_.values()):
            ls_ = [_weiter(X_, w_, q_) for w_, q_ in _nb[X_] if lw_.get(w_) == k_]
            if len(ls_) != 2 or None in ls_ or abs(ls_[0] - ls_[1]) < 0.5: continue
            if best is None or abs(ls_[0] - ls_[1]) < best[0]: best = (abs(ls_[0] - ls_[1]), ls_)
        if best:
            lo_ = min(best[1]); hi_ = max(best[1]); hl_ = home[X_]
            # Mitte zwischen den beiden ganzen Ebenen, zwischen denen die Kreuzung liegt
            mid_ = math.floor(hl_) + 0.5 if lo_ <= math.floor(hl_) and math.floor(hl_) + 1 <= hi_ else (lo_ + hi_) / 2
            if abs(hl_ - mid_) > 0.6: mid_ = (lo_ + hi_) / 2 if hi_ - lo_ <= 1.01 else lo_ + 0.5 if abs(hl_ - lo_) < abs(hl_ - hi_) else hi_ - 0.5
            home[X_] = mid_; X_HALB[X_] = mid_
    # Endknoten einer Schrägen (über ein schräges Stück an einer Kreuzung/DKW), an dem ein Gleis beginnt: Ebene des
    # Gleises, das der Anlage am nächsten liegt (Montreux W 2358: Abstellfeld, nicht der Stumpen dahinter)
    for sg in segs:
        if sg["flat"]: continue
        for x_, o_ in ((sg["nodes"][0], sg["nodes"][-1]), (sg["nodes"][-1], sg["nodes"][0])):
            if x_ not in X_LINIE or o_ in X_LINIE or o_ not in home or x_ not in home: continue
            ls_ = {l_ for k_, _, l_ in cand.get(o_, [])}
            if len(ls_) > 1 and not any(k_ == 2 for k_, _, _ in cand.get(o_, [])):
                home[o_] = min(ls_, key=lambda l_: abs(l_ - home[x_]))
    if X_HALB and (ARGS.dbg or os.environ.get("DKWDBG")): print("X_HALB", X_HALB)
_x_halb()
# Schritt E, V1/V3: in einer Weichenanlage mit DKW/Kreuzungen liegen alle Knoten einer Schrägen auf einer 60°-Linie. Von
# jeder Kreuzung/DKW aus bekommt jeder Nachbar über ein schräges Stück x = x(Knoten) ± ΔY / tan 60° (Seite wie real);
# Ausgang ist der westlichste Knoten der Anlage mit seiner bisherigen Lage. Ergebnis als xs_over (s-Wert).
X_GITTER = {}
def _x_gitter():
    if not X_LINIE: return
    _t = math.tan(math.radians(CFG["sw_angle"]))
    kanten = collections.defaultdict(list)
    for sg in segs:
        if sg["flat"]: continue
        a_, b_ = sg["nodes"][0], sg["nodes"][-1]
        if (a_ in X_LINIE or b_ in X_LINIE) and a_ in home and b_ in home and a_ in SD and b_ in SD:
            kanten[a_].append(b_); kanten[b_].append(a_)
    gesehen = set()
    for st_ in sorted(kanten, key=lambda n_: SD[n_][0]):
        if st_ in gesehen: continue
        comp, q_ = [st_], [st_]; gesehen.add(st_)
        while q_:
            m_ = q_.pop()
            for o_ in kanten[m_]:
                if o_ not in gesehen: gesehen.add(o_); comp.append(o_); q_.append(o_)
        if not any(n_ in DKW_AUTO for n_ in comp): continue
        a0 = min(comp, key=lambda n_: SD[n_][0]); xp = {a0: Xm(xs_over.get(a0, SD[a0][0]))}; q_ = [a0]
        while q_:
            m_ = q_.pop(0)
            for o_ in kanten[m_]:
                if o_ in xp: continue
                xp[o_] = xp[m_] + np.sign(SD[o_][0] - SD[m_][0]) * abs(LY(home[o_]) - LY(home[m_])) / _t
                q_.append(o_)
        # Lage der Anlage: östlicher Rand bleibt, wo er war (die Anlage zieht sich nach Osten zusammen; so bleibt den
        # Perrongleisen davor die Länge, Montreux Gl. 4/7)
        _art = CFG.get("dkw_gitter_lage", "ost")
        if _art == "ost":
            # Rand = letzter Knoten an einem Personengleis; ein Abstellgleis, das weit hinten einmündet, zieht die Anlage nicht nach
            # Osten (24.12.2026, Montreux: Verbindung Gl. 8 – Abstellgleis bei Gl. 7 mündete sonst vor der Anlage)
            _pk = {n_ for sg in segs if sg["pax"] for n_ in (sg["nodes"][0], sg["nodes"][-1])} & set(xp)
            e0 = max(_pk or xp, key=lambda n_: SD[n_][0]); _dx = Xm(xs_over.get(e0, SD[e0][0])) - xp[e0]
        else: _dx = float(np.median([Xm(SD[n_][0]) - x_ for n_, x_ in xp.items()]))
        # Spielraum: kein Knoten der Anlage vor/hinter einen Nachbarknoten ausserhalb (Abstellfeld hinter W 2358)
        _nbx = collections.defaultdict(set)
        for sg in segs: _nbx[sg["nodes"][0]].add(sg["nodes"][-1]); _nbx[sg["nodes"][-1]].add(sg["nodes"][0])
        _lo, _hi = -1e9, 1e9
        for n_ in xp:
            for o_ in _nbx[n_]:
                if o_ in xp or o_ not in SD: continue
                xo_ = Xm(xs_over.get(o_, SD[o_][0]))
                if SD[o_][0] > SD[n_][0]: _hi = min(_hi, xo_ - 8 - xp[n_])
                else: _lo = max(_lo, xo_ + 8 - xp[n_])
        if _lo <= _hi: _dx = min(max(_dx, _lo), _hi)
        xp = {n_: x_ + _dx for n_, x_ in xp.items()}
        _alt = {n_: Xm(xs_over.get(n_, SD[n_][0])) for n_ in xp}
        for n_, x_ in xp.items():
            xs_over[n_] = Xm_inv(x_); X_GITTER[n_] = round(x_ - _alt[n_], 1)
        # nur wenn der Spielraum fehlt: Knoten gleich hinter einem verschobenen Endknoten mitschieben
        for n_, x_ in xp.items():
            dlt = x_ - _alt[n_]
            if abs(dlt) < 2 or _lo <= _hi: continue
            q_ = [n_]; besucht = set(xp)
            while q_:
                m_ = q_.pop()
                for o_ in _nbx[m_]:
                    if o_ in besucht or o_ not in SD: continue
                    besucht.add(o_)
                    xo_ = Xm(xs_over.get(o_, SD[o_][0]))
                    if np.sign(SD[o_][0] - SD[n_][0]) != np.sign(dlt): continue
                    if (x_ + 12 - xo_) * np.sign(dlt) <= 0: continue
                    xs_over[o_] = Xm_inv(xo_ + dlt); q_.append(o_)
        if os.environ.get("DKWDBG"): print("GITTER-KOMP", [(n_, home[n_], round(xp[n_], 1), round(Xm(SD[n_][0]), 1), n_ in xs_over) for n_ in sorted(xp, key=lambda q: xp[q])], {k: v for k, v in kanten.items() if k in xp})
    if X_GITTER and (ARGS.dbg or os.environ.get("DKWDBG")): print("X_GITTER", X_GITTER)
_x_gitter()
# Rückt der Fächer einer DKW-Anlage die Gleise dahinter (oben), rücken Weichenstrassen und Stumpen mit, die an ihnen hängen
# (REGELN 1.7, 24.12.2026, Depot Montreux: ihre Schrägen blieben am alten Ort liegen und hatten keinen Anschluss mehr).
def _gitter_folge():
    if not X_GITTER or _HAND_KN: return
    _t = math.tan(math.radians(CFG["sw_angle"])); _r2 = 2 * CFG["sw_radius"]
    pos = lambda n_: Xm(xs_over.get(n_, SD[n_][0]))
    need = lambda a_, b_: abs(LY(home[a_]) - LY(home[b_])) / _t + _r2 if abs(LY(home[a_]) - LY(home[b_])) > 0.5 else 14
    hinter = set(); q_ = [n_ for n_ in X_GITTER if X_GITTER[n_] >= 2]          # alles, was nach Osten an der Anlage hängt
    mehr = [g for g in groups if len(g) > 1 and "anchors" not in g[0] and not any(x["pax"] for x in g)]
    innen = {x["nodes"][0]: g for g in mehr for x in g[1:]}
    kanten = [(x["nodes"][0], x["nodes"][-1]) for x in segs if not x["pax"] and not (x["nodes"][0] in X_GITTER and x["nodes"][-1] in X_GITTER)
              and all(m_ in SD and m_ in home for m_ in (x["nodes"][0], x["nodes"][-1]))]
    while q_:
        m_ = q_.pop()
        for a_, b_ in kanten:
            if a_ == m_ and b_ not in hinter and b_ not in X_GITTER: hinter.add(b_); q_.append(b_)
    _st = {id(g): g for g in mehr if g[-1]["nodes"][-1] in hinter}
    for n_ in sorted(hinter, key=lambda m_: SD[m_][0]):
        if n_ in innen and id(innen[n_]) in _st: continue
        soll = pos(n_)
        for a_, b_ in kanten:
            if b_ == n_ and (a_ in hinter or a_ in X_GITTER) and not (a_ in innen and innen[a_][-1]["nodes"][-1] == n_): soll = max(soll, pos(a_) + need(a_, n_))
        for g in _st.values():
            if g[-1]["nodes"][-1] == n_: soll = max(soll, pos(g[0]["nodes"][0]) + need(g[0]["nodes"][0], n_))
        if soll > pos(n_) + 0.5: xs_over[n_] = Xm_inv(soll)
        # Weichenstrassen, die hier beginnen, sind erst nach ihrem Ende bemessbar: Zwischenweichen vorläufig auf die Schräge am Anfang
        for g in _st.values():
            if g[0]["nodes"][0] == n_: _folge_gruppe(g, pos, need)
    for g in _st.values():
        if g[0]["nodes"][0] in X_GITTER: _folge_gruppe(g, pos, need)
    # Fächer (Depot Montreux, 25.12.2026): eine Weichenstrasse, die an einer Zwischenweiche einer anderen beginnt, folgt ihr; was an
    # ihrem Ende hängt, rückt nach
    _fa = sorted((g for g in _st.values() if g[0]["nodes"][0] in innen and id(innen[g[0]["nodes"][0]]) in _st), key=lambda g: SD[g[0]["nodes"][0]][0])
    for g in _fa: _folge_gruppe(g, pos, need)
    for n_ in sorted(hinter, key=lambda m_: SD[m_][0]) if _fa else ():
        if n_ in innen and id(innen[n_]) in _st: continue
        soll = max([pos(n_)] + [pos(a_) + need(a_, n_) for a_, b_ in kanten if b_ == n_ and a_ in hinter and not (a_ in innen and innen[a_][-1]["nodes"][-1] == n_)])
        if soll > pos(n_) + 0.5: xs_over[n_] = Xm_inv(soll)
    for g in mehr:
        if g[-1]["nodes"][-1] in X_GITTER and g[0]["nodes"][0] not in X_GITTER: _folge_gruppe(g, pos, need)
def _folge_gruppe(g, pos, need):
    if g[-1]["nodes"][-1] in X_GITTER and g[0]["nodes"][0] not in X_GITTER:          # mündet in die Anlage: Schräge gleich vor ihrer Weiche
        q0 = max(pos(g[-1]["nodes"][-1]) - need(g[0]["nodes"][0], g[-1]["nodes"][-1]), pos(g[0]["nodes"][0]))
        return _setze_gruppe(g, q0, need)
    a, b = g[0]["nodes"][0], g[-1]["nodes"][-1]
    if abs(pos(a) - Xm(g[0]["s0"])) < 2 and abs(pos(b) - Xm(g[-1]["s1"])) < 2: return
    alt0 = Xm(g[0]["diag"][0])
    q0 = max(alt0 + pos(a) - Xm(g[0]["s0"]), pos(a))
    if pos(b) < q0 + need(a, b): xs_over[b] = Xm_inv(q0 + need(a, b))
    _setze_gruppe(g, q0, need)
def _setze_gruppe(g, q0, need):
    a, b = g[0]["nodes"][0], g[-1]["nodes"][-1]; n_ = need(a, b)
    for x in g[1:]:
        m = x["nodes"][0]; f = min(max((LY(home[m]) - LY(home[a])) / ((LY(home[b]) - LY(home[a])) or 1), 0), 1)
        xs_over[m] = Xm_inv(q0 + CFG["sw_radius"] + f * (n_ - 2 * CFG["sw_radius"]) if 0 < f < 1 else (q0 - 1 if f <= 0 else q0 + n_ + 1))
    for x in g: x["diag"] = (Xm_inv(q0), Xm_inv(q0 + n_))
    g[0]["s0"] = xs_over.get(a, SD[a][0]); g[-1]["s1"] = xs_over.get(b, SD[b][0])
_gitter_folge()
# Gleis, das auf seiner Ebene bis an die Schräge eines anderen läuft: Zwischenknoten liegen nicht hinter der Weiche auf der Schräge
for m in EBENE_AUF:
    q_, x_ = [m], xs_over.get(m, SD[m][0])
    while q_:
        n = q_.pop()
        for sg in segs:
            if n not in (sg["nodes"][0], sg["nodes"][-1]) or sg["pax"]: continue
            o = sg["nodes"][0] if sg["nodes"][-1] == n else sg["nodes"][-1]
            if o != m and use[o] == 2 and abs(home[o] - home[m]) < 0.01 and xs_over.get(o, SD[o][0]) > x_: xs_over[o] = x_; q_.append(o)
def ypos(n): return Y(home[n])
def xpos(n, s_default): return X(xs_over.get(n, s_default))

# Kreuzung zweier Schrägen (Schritt M, 7.11.2026, Montreux Westende Gl. 5): ein Kreuzungsknoten (OSM railway=railway_crossing),
# durch den zwei Ways schräg laufen, bekam eine Ebene; die Stücke bis zu den Nachbarweichen wurden zu kurzen Geraden auf
# eigenen Hilfsebenen mit Knubbeln (G6 152°/28°). Neu liegt der Knoten im Schnittpunkt der beiden Schrägen (Nachbarknoten zu
# Nachbarknoten), die vier Stücke sind Schrägen. cfg «kreuzung_schnitt» (Regionen: an).
KREUZ_SCHNITT = {}
if CFG.get("kreuzung_schnitt", False):
    def _ly_inv(y_):                       # y ohne Rand -> (gebrochene) Ebene, Umkehrung von LY
        return float(np.interp(y_, LY_Y[::-1], LY_L[::-1]))
    _ks_at = collections.defaultdict(list)
    for sg in segs:
        _ks_at[sg["nodes"][0]].append((sg, 0)); _ks_at[sg["nodes"][-1]].append((sg, 1))
    for _pass in range(2):
        for n, t in ntag.items():
            if t.get("railway") != "railway_crossing" or n not in home or n not in SD or len(_ks_at.get(n, [])) != 4: continue
            per_way = collections.defaultdict(list)
            for sg, e_ in _ks_at[n]: per_way[sg["way"]].append((sg, sg["nodes"][0] if e_ else sg["nodes"][-1]))
            if len(per_way) != 2 or any(len(v) != 2 for v in per_way.values()): continue
            # nur Hilfsstücke: kein Stück darf zu einem Gleis mit eigener Ebene gehören, das länger als 15 m ist (Gl. 4 bleibt gerade)
            _lang = False
            for sg, _ in _ks_at[n]:
                for c_ in C:
                    if any(x_ is sg for x_ in c_["segs"]) and c_["s1"] - c_["s0"] > CFG.get("kreuzung_schnitt_m", 15): _lang = True
            if _lang: continue
            lines = []
            for w_, v in per_way.items():
                (sa, na), (sb, nb) = v
                if na not in home or nb not in home: break
                pa = (xpos(na, SD[na][0]), ypos(na)); pb = (xpos(nb, SD[nb][0]), ypos(nb))
                if abs(pa[1] - pb[1]) < 0.5 or abs(pa[0] - pb[0]) < 1: break
                lines.append((pa, pb))
            if len(lines) != 2: continue
            (a1, b1), (a2, b2) = lines
            d1 = np.subtract(b1, a1); d2 = np.subtract(b2, a2); den = d1[0] * d2[1] - d1[1] * d2[0]
            if abs(den) < 1e-6: continue
            tt = ((a2[0] - a1[0]) * d2[1] - (a2[1] - a1[1]) * d2[0]) / den
            uu = ((a2[0] - a1[0]) * d1[1] - (a2[1] - a1[1]) * d1[0]) / den
            if not (0.05 < tt < 0.95 and 0.05 < uu < 0.95): continue
            px_, py_ = a1[0] + tt * d1[0], a1[1] + tt * d1[1]
            home[n] = _ly_inv(py_ - CFG["margin_y"])
            xs_over[n] = Xm_inv(px_ - CFG["margin_x"] + Xm(s_lo))
            for w_, v in per_way.items():          # je Way eine durchgehende Schräge (eine Gruppe) durch den Kreuzungspunkt
                (sa, na), (sb, nb) = v
                if sa["nodes"][-1] == n and sb["nodes"][0] == n: g_ = [sa, sb]
                elif sb["nodes"][-1] == n and sa["nodes"][0] == n: g_ = [sb, sa]
                else: g_ = None
                for sg in (sa, sb):
                    sg["flat"] = False
                    if len(sg.get("group") or []) > 1 and g_: g_ = None
                for sg in (sa, sb):
                    sg["group"] = g_ if g_ else [sg]
            KREUZ_SCHNITT[n] = (round(px_, 1), round(py_, 1))
    if KREUZ_SCHNITT and (ARGS.dbg or os.environ.get("SEGDUMP")): print("KREUZUNG_SCHNITT", KREUZ_SCHNITT)


def exit_ref(sg):
    for n in (sg["nodes"][0], sg["nodes"][-1]):           # REGELN 2.15: Linie, die an der Weiche abgeht
        if n in _LINIE_AB_REF: return _LINIE_AB_REF[n]
    # Override "abgang": {"<way>": {"ref": "...", "ort": "..."}} - eigene Linie am Planrand (Thun: Gürbetal); "~Text" ohne "Linie"
    if str(sg["way"]) in OVR.get("abgang", {}) and "ref" in OVR["abgang"][str(sg["way"])]: return OVR["abgang"][str(sg["way"])]["ref"]
    r = sg["tags"].get("ref")
    if r: return r
    for n in sg["nodes"]:
        for w in ways.values():
            if n in w["nodes"] and w["tags"].get("ref") and not w["tags"].get("service"): return w["tags"]["ref"]
    # Streckengleis ohne Nummer am Planrand: Nummer der Fortsetzung draussen (Busswil 395458131 → 415, 27.12.2026, REGELN 1.21)
    if not sg["tags"].get("service"):
        for n, c_ in ((sg["nodes"][0], sg.get("cut0")), (sg["nodes"][-1], sg.get("cut1"))):
            if not c_: continue
            w = ways[sg["way"]]; inn = sg["nodes"][1] if n == sg["nodes"][0] else sg["nodes"][-2]; ges_ = {w["id"]}
            q = w["nodes"][-1 if w["nodes"].index(inn) < w["nodes"].index(n) else 0]
            for _ in range(4):
                nx_ = [v for v in ways.values() if v["id"] not in ges_ and q in (v["nodes"][0], v["nodes"][-1]) and not v["tags"].get("service")]
                if len(nx_) != 1: break
                if (r_ := nx_[0]["tags"].get("ref")):          # verlässt die Linie den Plan schon auf eigenen Gleisen, ist dies ein Nebenast (Bern, Gleis 1 neben der 250)
                    if any(o_["tags"].get("ref") == r_ and (o_.get("cut0") or o_.get("cut1")) and not o_["tags"].get("service") for o_ in segs): break
                    return r_
                ges_.add(nx_[0]["id"]); q = nx_[0]["nodes"][-1] if nx_[0]["nodes"][0] == q else nx_[0]["nodes"][0]
    return None
def exit_town(sg, n_cut):
    """Richtung des Abgangs: Ort, der in Fortsetzung der Strecke liegt (Peilung)."""
    if str(sg["way"]) in OVR.get("abgang", {}) and "ort" in OVR["abgang"][str(sg["way"])]: return OVR["abgang"][str(sg["way"])]["ort"]
    w = ways[sg["way"]]; i = w["nodes"].index(n_cut)
    inner = [m for m in sg["nodes"] if m != n_cut]
    # Punkt weiter aussen auf demselben Way (oder Way-Ende)
    j_out = 0 if w["nodes"].index(inner[0]) > i else len(w["nodes"]) - 1
    p0, p1 = LL[n_cut], LL[w["nodes"][j_out]]
    if p0 == p1: p0 = LL[inner[0]]
    _f = FERN.get(str(n_cut), {})                            # Fernpunkt 4 km weiter auf der Strecke (Schleifen am Planrand)
    _aus = w["nodes"][i + (1 if j_out > i else -1)] if j_out != i else None
    _k = str(_aus) if _aus is not None and str(_aus) in _f else next((k_ for k_ in _f if int(k_) not in sg["nodes"]), None)
    if _k: p0, p1 = LL[n_cut], tuple(_f[_k])
    br = math.atan2((p1[0] - p0[0]), (p1[1] - p0[1]) * math.cos(math.radians(lat0)))
    bestt = None
    cands = CFG["towns"].items()
    lt = LINE_TOWNS.get(sg["tags"].get("ref") or exit_ref(sg) or "")
    if lt:     # Linientabelle: nur Zielorte dieser Linie, reine Peilung entscheidet
        sc_ = []
        for name in lt:
            la, lo = CFG["towns"].get(name) or ORTE_R[name]
            if math.hypot(la - lat0, (lo - lon0) * math.cos(math.radians(lat0))) < 0.004 or name == CFG.get("title"): continue
            bt = math.atan2(la - p0[0], (lo - p0[1]) * math.cos(math.radians(lat0)))
            _dd = math.hypot(la - lat0, (lo - lon0) * math.cos(math.radians(lat0)))
            sc_.append((abs((bt - br + math.pi) % (2 * math.pi) - math.pi) + CFG.get("lt_dist_w", LT_DIST_W) * _dd, name))   # cfg.lt_dist_w: näherer Zielort bevorzugt (Region Neuchâtel)
        if sc_: return min(sc_)[1]
    _le = LINIENENDEN.get(sg["tags"].get("ref") or exit_ref(sg) or "")
    if not (sg["tags"].get("ref") or exit_ref(sg)) and sg["tags"].get("railway:traffic_mode") == "freight":
        cands = {**ORTE_R, **CFG["towns"]}.items()         # Gütergleis ohne Linie: auch Betriebspunkte der Region (Biel RB; REGELN 1.21, 26.12.2026)
    _pass = [cands]
    if _le:   # Linienenden (code/linienenden.json, 26.10.2026): zuerst Orte an dieser Strecke, sonst ihre Endbahnhöfe
        _pass = [[(n_, CFG["towns"][n_]) for n_ in _le.get("orte", []) if n_ in CFG["towns"]],
                 [(n_, (la_, lo_)) for n_, la_, lo_ in _le.get("enden", [])]]
        cands = _pass[0] + _pass[1]
    for name, (la, lo) in [c_ for c_ in _pass[0]] + ([] if not _le else [("__ENDEN__", (0, 0))]) + (_pass[1] if _le else []):
        if name == "__ENDEN__":
            if bestt: break
            continue
        dd = math.hypot(la - lat0, (lo - lon0) * math.cos(math.radians(lat0)))
        if dd < 0.004 or (dd > 0.25 and not _le): continue
        if name == CFG.get("title"): continue      # nie der eigene Bahnhof als Ziel (6.11.2026, Susch: «← Susch»)
        bt = math.atan2(la - p0[0], (lo - p0[1]) * math.cos(math.radians(lat0)))
        dang = abs((bt - br + math.pi) % (2 * math.pi) - math.pi)
        if dang < math.radians(70):
            sc = dang + dd * 8          # nächstgelegener Ort in Fahrtrichtung bevorzugt
            if bestt is None or sc < bestt[0]: bestt = (sc, name)
    if bestt is None and _le:      # Strecke biegt nach dem Planrand ab (Solothurn 421 → Burgdorf): einziges Ende nehmen
        _r = [(abs((math.atan2(la - p0[0], (lo - p0[1]) * math.cos(math.radians(lat0))) - br + math.pi) % (2 * math.pi) - math.pi), n_)
              for n_, (la, lo) in cands if math.hypot(la - lat0, (lo - lon0) * math.cos(math.radians(lat0))) >= 0.004 and n_ != CFG.get("title")]
        if _r and math.degrees(min(_r)[0]) < 135: return min(_r)[1]
    return bestt[1] if bestt else None

def port_bearing(sg, n_cut):
    """Geografische Richtung, in die das Gleis den Ausschnitt verlässt (Grad, Osten = 0, Gegenuhrzeigersinn)."""
    w = ways[sg["way"]]; i = w["nodes"].index(n_cut)
    inner = sg["nodes"][1] if sg["nodes"][0] == n_cut else sg["nodes"][-2]
    j_in = w["nodes"].index(inner) if inner in w["nodes"] else i
    j_out = min(len(w["nodes"]) - 1, i + 6) if j_in < i else max(0, i - 6)
    p0, p1 = P[n_cut], P[w["nodes"][j_out]]
    if j_out == i: p0, p1 = P[inner], P[n_cut]
    return math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])) % 360

def scurve(x0, y0, x1, y1, xc=None, min_run=None):
    """Standard-Weichenverbindung zwischen zwei Gleispunkten.
    Gerade - Ausrundung r - Diagonale (sw_angle) - Ausrundung r - Gerade.
    Die Figur bleibt immer im Intervall [x0, x1]: reicht der Platz nicht,
    wird erst der Radius, dann der Winkel reduziert (nie über den Weichenpunkt hinaus)."""
    dy = y1 - y0; dx = x1 - x0
    if abs(dy) < 0.5 or dx <= 0.5: return f"M{x0:.1f},{y0:.1f}L{x1:.1f},{y1:.1f}"
    run = max(abs(dy) / math.tan(math.radians(CFG["sw_angle"])), CFG["sw_min_run"] if min_run is None else min_run)
    r = CFG["sw_radius"]
    if run + 2 * r > dx:                      # zu eng: Radius verkleinern
        r = max(0.0, (dx - run) / 2)
    if run > dx:                              # immer noch zu eng: als S-Bogen
        if os.environ.get("CTRACE"): import traceback; print("CBOGEN", x0, y0, x1, y1); traceback.print_stack(limit=3)
        return f"M{x0:.1f},{y0:.1f}C{x0 + dx/2:.1f},{y0:.1f} {x1 - dx/2:.1f},{y1:.1f} {x1:.1f},{y1:.1f}"
    xa = x0 + (dx - run) / 2                  # Knickpunkte der Diagonale
    if xc is not None: xa = min(max(xc - run / 2, x0 + r), x1 - r - run)
    xb = xa + run
    L = math.hypot(run, dy); ux, uy = run / L, dy / L
    return (f"M{x0:.1f},{y0:.1f}H{xa - r:.1f}Q{xa:.1f},{y0:.1f} {xa + ux * r:.1f},{y0 + uy * r:.1f}"
            f"L{xb - ux * r:.1f},{y1 - uy * r:.1f}Q{xb:.1f},{y1:.1f} {xb + r:.1f},{y1:.1f}H{x1:.1f}")

def from_diag(xn, yn, u, xt, yt):
    """Abzweig aus einer Weiche, die auf einer Diagonale liegt.
    u = Richtung der Diagonale in Fahrtrichtung zum Ziel (xt, yt).
    Gerader Abzweig: Ausrundung von der Diagonale ins waagrechte Gleis.
    Schräger Abzweig: läuft in Diagonalrichtung weiter und rundet am Zielgleis aus."""
    ux, uy = u; sx = 1 if xt >= xn else -1
    if ux * sx < 0: ux, uy = -ux, -uy
    r = CFG["sw_radius"]
    if abs(yt - yn) < 0.5:          # waagrechter Abzweig
        return (f"M{xn - ux * r:.1f},{yn - uy * r:.1f}Q{xn:.1f},{yn:.1f} {xn + sx * r:.1f},{yn:.1f}H{xt:.1f}")
    if uy * (yt - yn) <= 0:          # Ziel auf der anderen Seite: Standardfigur direkt an der Weiche
        return scurve(min(xn, xt), yn if xn < xt else yt, max(xn, xt), yt if xn < xt else yn,
                      -1e9 if xn < xt else 1e9)
    t = (yt - yn) / uy; xr = xn + ux * t
    if (xr - xn) * sx + r <= (xt - xn) * sx:
        return (f"M{xn:.1f},{yn:.1f}L{xr - ux * r:.1f},{yt - uy * r:.1f}"
                f"Q{xr:.1f},{yt:.1f} {xr + sx * r:.1f},{yt:.1f}H{xt:.1f}")
    if RU.get("r49", False):       # zu eng: in Richtung der Schrägen weiter, auf dem Zielgleis ausrunden (kein Bogen, Neuchâtel 19.10.)
        xe_ = xr + sx * r
        return (f"M{xn:.1f},{yn:.1f}L{xr - ux * r:.1f},{yt - uy * r:.1f}"
                f"Q{xr:.1f},{yt:.1f} {xe_:.1f},{yt:.1f}H{(max if sx > 0 else min)(xt, xe_):.1f}")
    k = abs(xt - xn) / 2
    return (f"M{xn:.1f},{yn:.1f}C{xn + ux * k:.1f},{yn + uy * k:.1f} {xt - sx * k:.1f},{yt:.1f} {xt:.1f},{yt:.1f}")

MS_BRAUN = "#9a5b1e"
SCHMAL_ALLE = bool(segs) and all(x.get("schmal") for x in segs)
SCHMAL_GEMISCHT = any(x.get("schmal") for x in segs) and not SCHMAL_ALLE
if SCHMAL_ALLE: CFG["green"] = CFG["black"] = MS_BRAUN        # reiner Schmalspurbahnhof: alles braun (dick = Hauptgleis, dünn = Nebengleis)
# REGELN 1.22 (Pins lu51, 4lyt, y32x, 1.1.2027): hat ein Plan nur Meterspur- und Dreischienengleise (Chur – Ems, Felsberg), sind
# Perrons, Nummern, Prellböcke und Pfeile braun; nur das Dreischienengleis selbst bleibt zweifarbig
_mit_meter = lambda x: bool(x.get("schmal")) or "1000" in str(x["tags"].get("spur", "")) + str(x["tags"].get("gauge", ""))
_meter_kn = {n_ for x in segs if _mit_meter(x) for n_ in (x["nodes"][0], x["nodes"][-1])}
NUR_METER = SCHMAL_GEMISCHT and all(_mit_meter(x) or x["tags"].get("service") and x["nodes"][0] in _meter_kn and x["nodes"][-1] in _meter_kn for x in segs)      # kurze Normalspur-Verbindung dazwischen (Felsberg, Pin rsh2)
green, black = CFG["green"], CFG["black"]
# Regel 29: zweigen zwei Gleise derselben Richtung seitlich ab (Doppelspur, z. B. 451 in Aarburg), dürfen die
# Abgänge nicht auf einer Linie liegen: der äussere Abgang wird stromaufwärts gelegt, so dass der innere
# parallel daneben (stromabwärts) abzweigt und dazwischenliegende Kleinanlagen auf der richtigen Seite bleiben
def _xinv(x_):
    lo_, hi_ = CFG["s_min"] - 500, CFG["s_max"] + 500
    for _ in range(60):
        m_ = (lo_ + hi_) / 2
        if X(m_) < x_: lo_ = m_
        else: hi_ = m_
    return (lo_ + hi_) / 2
_sd29 = []
for sg in segs:
    if not sg["pax"] or sg["flat"]: continue
    for end in (0, 1):
        if not sg.get("cut%d" % end): continue
        n = sg["nodes"][-1 if end else 0]; s_, d_ = SD[n]
        if abs(d_) > d_lim_at(s_) - 25:
            _sd29.append([xpos(n, sg["s1"] if end else sg["s0"]), ypos(n), end, -1 if d_ > 0 else 1, n])
for A_ in _sd29:
    for B_ in _sd29:
        if A_ is B_ or A_[2] != B_[2] or A_[3] != B_[3] or (B_[1] - A_[1]) * A_[3] <= 0: continue
        dxv = -(1 - 2 * A_[2])
        x_at = A_[0] + dxv * abs(B_[1] - A_[1]) * 0.5 / 0.866
        need = x_at - dxv * CFG["lane_px"] / 0.866
        if (B_[0] - need) * dxv > 0:
            s_new = _xinv(need); n_ = B_[4]
            # nicht hinter den vorherigen Knoten des Stammgleises zurück (sonst bleibt ein rückläufiger Stummel, Aarburg Gl. 1)
            _cur = LAT_CUR.get(n_)
            if _cur is not None:
                _prev = [SD[x["nodes"][0 if x["nodes"][-1] == _cur else -1]][0] for x in segs if x["flat"] and _cur in (x["nodes"][0], x["nodes"][-1])]
                if _prev:
                    _pp_ = [p_ for p_ in _prev if (p_ - SD[_cur][0]) * dxv < 0]
                    if _pp_:
                        _bound = (max if dxv > 0 else min)(_pp_) + dxv * 3
                        if (s_new - _bound) * dxv < 0:
                            _def = (X(_bound) - need) * dxv      # fehlender Abstand: den anderen Abgang stromabwärts legen
                            s_new = _bound; need = X(s_new)
                            sA_ = _xinv(A_[0] + dxv * _def); nA_ = A_[4]
                            xs_over[nA_] = sA_
                            if nA_ in LAT_CUR:
                                for m_, c_ in LAT_CUR.items():
                                    if c_ == LAT_CUR[nA_]: xs_over[m_] = sA_
                                if LAT_CUR[nA_] not in diag_dir: xs_over[LAT_CUR[nA_]] = sA_   # Weiche auf einer Schräge bleibt dort, nur der Abgang wandert
                            A_[0] = A_[0] + dxv * _def
            xs_over[n_] = s_new
            if n_ in LAT_CUR and LAT_CUR[n_] not in diag_dir: xs_over[LAT_CUR[n_]] = s_new
            for m_, c_ in LAT_CUR.items():
                if c_ == LAT_CUR.get(n_): xs_over[m_] = s_new
            B_[0] = need

_nbr0 = collections.defaultdict(set)
for _w in ways.values():
    for _a, _b in zip(_w["nodes"], _w["nodes"][1:]): _nbr0[_a].add(_b); _nbr0[_b].add(_a)
_pax_set = {n for w in ways.values() if passenger(w["tags"]) for n in w["nodes"] if n in P}
_pax_nodes = list(_pax_set)
# Konvention prüfen: Kreuzprodukt (Achsrichtung x Punkt) > 0 entspricht d > 0 ?
_votes = []
for _m in [n for n in SD if n in P and n not in _pax_set and inside(n)][:300]:
    _q = min(_pax_nodes, key=lambda q: (P[q][0] - P[_m][0]) ** 2 + (P[q][1] - P[_m][1]) ** 2, default=None)
    if _q is None or abs(SD[_m][1] - SD[_q][1]) < 3: continue
    _nq = [r for r in _nbr0.get(_q, ()) if r in _pax_set and r in SD]
    if not _nq: continue
    _r = max(_nq, key=lambda r: SD[r][0]); _t = np.subtract(P[_r], P[_q]); _v = np.subtract(P[_m], P[_q])
    if SD[_r][0] < SD[_q][0]: _t = -_t
    _votes.append(np.sign(_t[0] * _v[1] - _t[1] * _v[0]) * np.sign(SD[_m][1] - SD[_q][1]))
_d_sign_check = 1.0 if sum(_votes) >= 0 else -1.0
_nbr = collections.defaultdict(set)
for _w in ways.values():
    for _a, _b in zip(_w["nodes"], _w["nodes"][1:]): _nbr[_a].add(_b); _nbr[_b].add(_a)
# Override "knoten_x": {knoten: x_px} - Knoten (z. B. Prellbock) auf eine feste x-Position legen (Thun Ost: Gleisende
# lag genau unter einer Schrägen)
for _n, _xp in OVR.get("knoten_x", {}).items():
    if int(_n) in SD: xs_over[int(_n)] = Xm_inv(_xp - CFG["margin_x"] + Xm(s_lo))
# Regel 44, Vorlauf: die Weichen am Fuss einer DKW-Schrägen so legen, dass die Schräge gerade (60°) durch den DKW-Knoten läuft
if RU.get("r44", False) and RU.get("r44v", True):
    _t60_ = math.tan(math.radians(60))
    _Xinv = lambda x_: Xm_inv(x_ - CFG["margin_x"] + Xm(s_lo))
    for n, t in ntag.items():
        if t.get("railway:switch") != "double_slip" or n not in home or n not in SD: continue
        _dg = [x for x in segs if not x["flat"] and n in (x["nodes"][0], x["nodes"][-1])]
        if len(_dg) != 2: continue
        xn, yn = xpos(n, SD[n][0]), ypos(n)
        for x in _dg:
            o = x["nodes"][-1] if x["nodes"][0] == n else x["nodes"][0]
            if o not in SD: continue
            xo, yo = xpos(o, SD[o][0]), ypos(o)
            if abs(yo - yn) < 3: continue
            xt = xn + (1 if xo > xn else -1) * abs(yo - yn) / _t60_
            if 0 < abs(xt - xo) < 25 and not (o in EDGE_NODES if "EDGE_NODES" in globals() else False):
                xs_over[o] = _Xinv(xt)
# REGELN 1.14 (24.12.2026, Pins lhm4/klgm/e070 Aarau Gl. 6 West: «Prellbock müsste doch vom Gleis weg als Stummel?»): zweigt ein
# Stumpen an einer Weiche in dieselbe Richtung ab wie die Verbindung zum Nachbargleis und liegt deren erstes Stück auf seiner
# Ebene, lagen beide übereinander und der Prellbock mitten auf der Verbindung. Die Weiche rückt zum Fuss der Schräge, die
# Schräge beginnt an der Weiche und der Stumpen läuft gerade dahinter weiter. Nur, wenn dazwischen keine andere Weiche liegt.
if not _HAND_KN:
    _an14 = collections.defaultdict(list)
    for sg in segs: _an14[sg["nodes"][0]].append(sg); _an14[sg["nodes"][-1]].append(sg)
    _and = lambda sg, n_: sg["nodes"][0] if sg["nodes"][-1] == n_ else sg["nodes"][-1]
    for st_ in segs:
        if not st_["flat"] or st_["pax"] or st_["cut0"] or st_["cut1"]: continue
        for e_ in (0, -1):
            w_ = st_["nodes"][e_]; p_ = _and(st_, w_)
            if len(_an14[p_]) != 1 or len(_an14[w_]) != 3 or any(n_ not in SD or n_ not in home for n_ in (w_, p_)): continue
            xw, yw, r_ = xpos(w_, SD[w_][0]), ypos(w_), 1 if SD[p_][0] > SD[w_][0] else -1
            for v_ in _an14[w_]:
                if v_ is st_ or v_["flat"]: continue
                m_ = _and(v_, w_)
                if m_ not in SD or m_ not in home or (SD[m_][0] - SD[w_][0]) * r_ <= 0 or abs(ypos(m_) - yw) > 0.5 or len(_an14[m_]) != 2: continue
                u_ = next(x for x in _an14[m_] if x is not v_); q_ = _and(u_, m_)
                if q_ not in SD or q_ not in home or (SD[q_][0] - SD[m_][0]) * r_ <= 0 or abs(ypos(q_) - yw) < 3: continue
                if (xpos(m_, SD[m_][0]) - xw) * r_ < 8: continue                       # kein gemeinsames Stück
                xn_ = xpos(q_, SD[q_][0]) - r_ * (abs(ypos(q_) - yw) / math.tan(math.radians(60)) + 14)     # Fuss der 60°-Schräge samt Ausrundung
                if (xn_ - xw) * r_ <= 0: continue
                _g14 = next((x for x in _an14[w_] if x is not v_ and x is not st_), None)
                _L14 = min(max(abs(xpos(p_, SD[p_][0]) - xw), 30), 40)
                if any(n_ not in (w_, m_, p_) and n_ in home and n_ in SD and abs(ypos(n_) - yw) < 0.5
                       and min(xw, xn_ + r_ * (_L14 + 6)) < xpos(n_, SD[n_][0]) < max(xw, xn_ + r_ * (_L14 + 6))
                       for x in segs for n_ in (x["nodes"][0], x["nodes"][-1])): continue
                _i14 = lambda x_: Xm_inv(x_ - CFG["margin_x"] + Xm(s_lo))
                xs_over[w_] = xs_over[m_] = _i14(xn_); xs_over[p_] = _i14(xn_ + r_ * _L14)
                print(f"REGELN 1.14 Stumpen {st_['way']}: Weiche {w_} zum Fuss der Schräge ({xw:.0f} -> {xn_:.0f})")
for x in _neu21.values(): x["pax"] = True      # REGELN 1.21: Anbindung der Perrongleise dick
for w_, nr_, alt_ in _HALT21:                  # REGELN 1.20/1.21: Nummer am Gleis des Haltepunkts
    for x in segs:
        if x["way"] == alt_ and x["ref"] == nr_ and not x["tags"].get("railway:track_ref"): x["ref"] = None
        if x["way"] == w_: x["ref"] = nr_
for x in segs:                                 # REGELN 1.24: nur Dicke
    if x["way"] in _dick24: x["pax"] = True
    elif x["way"] in _duenn24 and id(x) not in _neu21: x["pax"] = False
if _duenn24: print("Kein Perrongleis, dünn (REGELN 1.24 a):", sorted(_duenn24))
svg_paths = {True: [], False: []}
_GEMISCHT = {}      # Weichenstrassen aus dicken und dünnen Stücken: Pfad -> Gleisstücke
def _gruppe_teile(g, d):
    """REGELN 1.24: eine Weichenstrasse aus dicken und dünnen Stücken wechselt an der Weiche, nicht erst an ihrem Ende
    (Zweisimmen Depot, Pin 7klq): die Schräge wird auf der Höhe der Weiche geteilt. -> [(dick, Pfad)] oder None."""
    w_ = [i for i in range(1, len(g)) if g[i]["pax"] != g[i - 1]["pax"]]
    m_ = re.search(r"([-\d.]+),([-\d.]+)L([-\d.]+),([-\d.]+)", d)          # Ende der Rundung, dann die Schräge
    if len(w_) != 1 or not m_ or d.count("L") != 1: return None
    xa_, ya_, xb_, yb_ = map(float, m_.groups()); y_ = ypos(g[w_[0]]["nodes"][0])
    if not min(ya_, yb_) + 1 < y_ < max(ya_, yb_) - 1: return None
    t_ = f"{xa_ + (xb_ - xa_) * (y_ - ya_) / (yb_ - ya_):.1f},{y_:.1f}"
    k_ = m_.start(3) - 1
    return [(g[0]["pax"], d[:k_] + "L" + t_), (g[-1]["pax"], "M" + t_ + d[k_:])]
_GERADE38 = {}      # Gleisende an einer Weiche, hinter der es nur geradeaus weitergeht: Knoten -> Richtung des Pfeils
_OHNE_LAENGE = []      # Orte der Stücke ohne Länge, die nicht gezeichnet werden (REGELN 1.30)
R45_TEIL = {}       # T0 18.12.: gerade Kette (R45) → Teilstücke je Gleisstück, nur für die ID-Schicht
D_ID = []           # ID1: spät gezeichnete Gleisstücke (Abgänge, Stummel) mit OSM-Way für die ID-Schicht, (attrs, d)
D_ERST = []         # erste Zeichnung je Gleisstück (für REGELN 1.21: Güterverkehr schwarz, auch wenn DBG später zusammenfasst)
# Schiebebühne (4.11. spät, Glion: Depot der Rochers-de-Naye-Bahn, OSM-Way mit note «shifting – lateral movement from track
# to track»; sieben je ~25 m lange Depotgleise ohne Gleisverbindung erschienen als Punktreihe). Depotgleise hinter der Bühne
# beginnen gemeinsam auf Höhe ihres Anfangs und sind mindestens «schiebe_px» (40 px) lang. cfg «schiebebuehne» (Regionen an).
# REGELN 2.13 (Daniel, Pin i06s Glion, 25.12.2026): die Bühne ist ein gepunktetes Rechteck, in dem sich das verschiebbare Gleis bewegt
# (OSM-Way der Bühne, gezeichnet in der Lage am Zufahrtsgleis). Die Depotgleise beginnen an ihrem Rand, ohne Prellbock und dünn.
SCHIEBE_B, SCHIEBE_RAND = 32.0, []     # Breite der Bühne in px; Punkte am Rand der Bühne (kein Prellbock)
SCHIEBE_SVG = []
if CFG.get("schiebebuehne", False):
    _deg_all = collections.Counter(n_ for w_ in ways.values() for n_ in w_["nodes"])
    _tv = [sg for sg in segs if sg["tags"].get("railway") == "traverser"
           or any(k_ in sg["tags"].get("note", "").lower() for k_ in ("shifting", "traverser", "schiebeb"))]
    for tv in _tv:
        st0, st1 = tv["s0"], tv["s1"]
        _lt = seglane.get(tv["id"], home.get(tv["nodes"][0]))
        if _lt is None: continue
        dep = []
        for c in C:
            if c["lane"] == _lt or c["s1"] - c["s0"] > 60 or not all(sg["flat"] for sg in c["segs"]): continue
            ss_ = sorted(c["segs"], key=lambda x: x["s0"])
            ends_ = (ss_[0]["nodes"][0], ss_[-1]["nodes"][-1])
            if any(_deg_all[n_] > 1 for n_ in ends_): continue                     # beidseits offen: nur über die Bühne erreichbar
            if not (st0 - 20 <= c["s0"] <= st1 + 40): continue
            dep.append(c)
        if len(dep) < 2: continue
        _hin = [c for c in C if c["lane"] == _lt and any(sg is tv for sg in c["segs"])]     # Zufahrt, Bühne und Depotgleis in ihrer Flucht
        _px = CFG.get("schiebe_px", 40)
        x_b = min(Xm(CFG["s_max"]), Xm(st0) + SCHIEBE_B + _px)                                # rechtes Ende der Depotgleise, höchstens Planrand
        s_l, s_a, s_b = Xm_inv(x_b - _px - SCHIEBE_B), Xm_inv(x_b - _px), Xm_inv(x_b)
        s_b = Xm_inv(max(X(s_b), X(s_a) + CFG.get("schiebe_px", 40)))
        for c in dep:
            for sg in c["segs"]:
                for n_ in sg["nodes"]:
                    if n_ in SD: xs_over[n_] = s_a + (SD[n_][0] - c["s0"]) * (s_b - s_a) / max(c["s1"] - c["s0"], 1e-6)
            c["s0"], c["s1"] = s_a, s_b
            for sg in c["segs"]: sg["s0"], sg["s1"] = (xs_over.get(sg["nodes"][0], sg["s0"]), xs_over.get(sg["nodes"][-1], sg["s1"]))
        for n_, v_ in ((tv["nodes"][0], s_l), (tv["nodes"][-1], s_a)): xs_over[n_] = v_
        tv["s0"], tv["s1"] = s_l, s_a
        for c in _hin:
            for sg in c["segs"]:
                if sg is tv: continue
                if sg["nodes"][0] == tv["nodes"][-1]:
                    sg["s0"] = s_a; sg["s1"] = xs_over[sg["nodes"][-1]] = s_b; sg["pax"] = False      # Depotgleis hinter der Bühne
                elif sg["nodes"][-1] == tv["nodes"][0]: sg["s1"] = s_l
            c["s0"], c["s1"] = min(x["s0"] for x in c["segs"]), max(x["s1"] for x in c["segs"])
        for c in dep:
            for sg in c["segs"]: sg["pax"] = False
        _ys = [Y(c["lane"]) for c in dep] + [Y(_lt)]
        SCHIEBE_RAND += [(X(s_a), y_) for y_ in _ys]
        _col = MS_BRAUN if tv.get("schmal") or tv["tags"].get("spur") not in (None, "1435") else "#008a37"
        SCHIEBE_SVG.append(f'<rect data-buehne="1" x="{X(s_l):.1f}" y="{min(_ys) - 10:.1f}" width="{SCHIEBE_B:.1f}" height="{max(_ys) - min(_ys) + 20:.1f}" rx="2" '
                           f'fill="none" stroke="{_col}" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="0.1 4"/>')
        if ARGS.dbg: print("SCHIEBEBUEHNE", tv["way"], len(dep), "Depotgleise", round(s_a), round(s_b))
# R5b (2.12.2026, Rothrist West, REGELN 1.9): Schräge durch die Weiche. Wechselt ein Gleis an einer Weiche die Ebene, an
# der ein Spurwechsel (einzelne Schräge) von der Gegenseite her in dieselbe Richtung ankommt, ist das eine durchgehende
# Schräge: Spurwechsel und Ebenenwechsel liegen auf einer Geraden, das dritte (waagrechte) Gleis mündet ausgerundet in die
# Schräge. Vorher endete der Spurwechsel ausgerundet auf der Ebene und der Ebenenwechsel begann gleich wieder (Knick,
# Knubbel). Nur wenn an der Weiche genau diese drei Gleise hängen. cfg «schraeg_durch_weiche» (Standard an).
SCHRAEG_DURCH = {}
SCHRAEG_DURCH_P = set()     # Punkte, an denen die Schräge gerade durch die Weiche läuft (dort keine Ausrundung, Regel 48)
if CFG.get("schraeg_durch_weiche", True):
    _an = collections.defaultdict(list)
    for sg in segs:
        for e_ in (0, 1): _an[sg["nodes"][-1 if e_ else 0]].append((sg, e_))
    for n_, L_ in _an.items():
        if len(L_) != 3 or n_ in diag_dir or n_ not in home or n_ in VOR_WECHSEL: continue
        fl_ = [(sg, e_) for sg, e_ in L_ if sg["flat"] and sg["id"] in seglane]
        dg_ = [(sg, e_) for sg, e_ in L_ if not sg["flat"] and len(sg.get("group") or [sg]) == 1]
        if len(fl_) != 2 or len(dg_) != 1: continue
        yn_ = Y(home[n_])
        wechsel = [(sg, e_) for sg, e_ in fl_ if abs(Y(seglane[sg["id"]]) - yn_) > 0.5]
        gerade = [(sg, e_) for sg, e_ in fl_ if abs(Y(seglane[sg["id"]]) - yn_) <= 0.5]
        if len(wechsel) != 1 or len(gerade) != 1: continue
        (sw_, ew_), (sd_, ed_), (sh_, eh_) = wechsel[0], dg_[0], gerade[0]
        m_ = sd_["nodes"][0] if ed_ else sd_["nodes"][-1]          # anderes Ende des Spurwechsels
        if m_ not in home: continue
        yw_ = Y(seglane[sw_["id"]]); yd_ = Y(home[m_])
        # Gegenseite (Spurwechsel kommt von unten, Ebenenwechsel geht nach oben oder umgekehrt) und Gegenrichtung in x:
        # der Ebenenwechsel läuft vom Knoten weg (ew_ = 0: nach rechts), der Spurwechsel kommt von der anderen Seite
        if (yw_ - yn_) * (yd_ - yn_) >= 0: continue
        if ew_ == ed_ or ew_ == eh_: continue
        if abs(abs(yd_ - yn_) - abs(yd_ - yn_)) > 0.5 or abs(yd_ - yn_) > 2.1 * CFG["lane_px"]: continue
        SCHRAEG_DURCH[n_] = dict(flach=sw_["id"], diag=sd_["id"], gerade=sh_["id"], rechts=(ew_ == 0),
                                 hoch=(-1 if yw_ < yn_ else 1))
    if SCHRAEG_DURCH: print("R5b Schräge durch die Weiche:", sorted(SCHRAEG_DURCH))
STUB_SRC = []
NETZ_X = {}         # HT-R: Knotenlage im Netzmodell = gezeichneter Abzweig (siehe from_diag-Zweig)
DBG = []
STUBS = []
arrows = []
def _frei15(g_, xa_, xb_, ya_, yb_, nur_pax=False):
    """kein anderes Gleis endet auf derselben Höhe im Bereich des zusammengezogenen Stücks (sonst ist das Stück zugleich dessen
    Verbindung – Sasslatsch 914); nur_pax: nur Personengleise zählen (Biel 225: darunter läuft ein Nebengleis durch)"""
    if abs(ya_ - yb_) > 0.5: return True
    lo_, hi_ = min(xa_, xb_) + 1, max(xa_, xb_) - 1
    # ein Gleis, das genau am Abgangspunkt endet, stört nicht: das Stück beginnt danach dort (Payerne 252 mit Anschlussgleis N1, 27.12.2026)
    neu_ = [xpos(q_, SD[q_][0]) for q_ in (g_[0]["nodes"][0], g_[-1]["nodes"][-1]) if q_ in LAT_CUR and _seitlich15(q_)]
    for o_ in segs:
        if o_ in g_ or nur_pax and not o_["pax"]: continue
        for n_, s_ in ((o_["nodes"][0], o_["s0"]), (o_["nodes"][-1], o_["s1"])):
            if n_ in SD and n_ in home and abs(ypos(n_) - ya_) < 0.5 and lo_ < xpos(n_, s_) < hi_ and not any(abs(xpos(n_, s_) - x_) < 1 for x_ in neu_): return False
    return True
def _seitlich15(n_):
    """verlässt der Plan am Randknoten n_ seitlich (wie SIDE weiter unten), nicht am Längsrand – nur dann beginnt der Abgang
    am zusammengezogenen Punkt (T0 20.12.2026; Sasslatsch: Abgang 914 am Längsrand)"""
    # gilt für alle seitlichen Abgänge, auch ebenerdige (Basel 500/511, Bern 220; bis 23.12.2026 nur mit Unter-/Überführung)
    for c_ in segs:
        for e_ in (0, 1):
            if c_.get("cut%d" % e_) and c_["nodes"][-1 if e_ else 0] == n_ and c_["pax"]:
                s_, d_ = SD[n_]
                return ((abs(d_) > d_lim_at(s_) - 25 and not c_["flat"]) or c_["way"] in OVR.get("seitlich", []) or n_ in _LINIE_AB) \
                    and c_["way"] not in OVR.get("als_rand", [])
    return False
def _zus15(n_):
    """liegt der Knoten auf einem Weg, der zu einem seitlichen Abgang zusammengezogen wurde (RG1, Oensingen 412: der Weg besteht aus
    zwei Weichenstrassen, die innere blieb als loses Stück liegen)"""
    return n_ in LAT_CUR and any(c_ == LAT_CUR[n_] and _seitlich15(m_) for m_, c_ in LAT_CUR.items())
def _neben_abgang(n_, xe_, ye_, dr_, up_):
    """REGELN 2.6 (27.12.2026, Payerne N1): verlässt eine Strecke den Plan am gleichen Punkt schräg in dieselbe Richtung, läge der Pfeil
    des Nebengleises auf ihr. Zweigt es auf der inneren Seite ab, beginnt er weiter innen auf ihrem Gleis und läuft parallel daneben,
    sonst geht er waagrecht weg. Gibt den Rücksprung in px zurück, 0 für waagrecht, None wenn keine Strecke im Weg ist."""
    for c_ in segs:
        for e_ in (0, 1):
            m_ = c_["nodes"][-1 if e_ else 0]
            if not (c_["pax"] and c_.get("cut%d" % e_) and (1 if e_ else -1) == dr_ and m_ in home and _seitlich15(m_)): continue
            if (-1 if SD[m_][1] > 0 else 1) != up_ or abs(xpos(m_, SD[m_][0]) - xe_) > 1 or abs(ypos(m_) - ye_) > 0.5: continue
            def _steil(q_): return abs(SD[q_][1] - SD[n_][1]) / max(1.0, dr_ * (SD[q_][0] - SD[n_][0]))
            fern_ = [q_ for q_ in _nbr.get(n_, ()) if not inside(q_)] or [n_]
            innen_ = _steil(fern_[0]) > _steil(m_) if m_ != n_ else False
            k_ = (c_.get("group") or [c_])[0 if e_ else -1]["nodes"][0 if e_ else -1]          # inneres Ende des Abgangsgleises
            platz_ = abs(xpos(k_, SD[k_][0]) - xe_) if abs(ypos(k_) - ye_) < 0.5 else 0
            return min(16.0, platz_ - 6) if innen_ and platz_ >= 18 else 0.0
    return None
def _xpos_sg(n, s_def, sg):
    if n in LAT_OWN and LAT_OWN[n] != sg["id"] and xs_over.get(n) == LAT_CUT.get(n): return X(SD[n][0])
    return xpos(n, s_def)
for sg in segs:
    n0, n1 = sg["nodes"][0], sg["nodes"][-1]
    x0, x1 = _xpos_sg(n0, sg["s0"], sg), _xpos_sg(n1, sg["s1"], sg)
    y0, y1 = ypos(n0), ypos(n1)
    on0 = n0 in diag_dir and sg not in sg.get("group", [])
    on1 = n1 in diag_dir and sg not in sg.get("group", [])
    if (on0 or on1) and not (on0 and on1):
        n, other = (n0, n1) if on0 else (n1, n0)
        xn, yn = (x0, y0) if on0 else (x1, y1)
        xt, yt = (x1, y1) if on0 else (x0, y0)
        if sg["flat"]: yt = Y(seglane[sg["id"]])
        yz_ = y1 if on0 else y0
        if sg["flat"] and abs(yt - yz_) > 0.5:
            # REGELN 1.3 (Daniel, Solothurn ce8r «und hier 90 Grad»): das andere Ende mündet auf der Nachbarebene ein. Die Schräge
            # bekommt 60° und ihre Länge vom geraden Stück (vorher 1 px, also senkrecht); fehlt der Platz, so viel wie da ist
            r_ = CFG["sw_radius"]; lg_ = abs(xt - xn) - abs(yt - yn) / math.tan(math.radians(CFG["sw_angle"])) - 2 * r_ - 1
            run_ = max(min(abs(yt - yz_) / math.tan(math.radians(CFG["sw_angle"])) + 2 * r_, lg_), 1)
            xr_ = xt - run_ if on0 else xt + run_
            d = from_diag(xn, yn, diag_dir[n], xr_, yt) + scurve(*((xr_, yt, xt, yz_) if on0 else (xt, yz_, xr_, yt)))
        else: d = from_diag(xn, yn, diag_dir[n], xt, yt)
    elif sg["flat"] and RU.get("r49", False) and min(y0, y1) + 0.5 < Y(seglane[sg["id"]]) < max(y0, y1) - 0.5 \
            and sum(len(c_["segs"]) for c_ in C if any(x_ is sg for x_ in c_["segs"])) == 1:
        # Regel 49 (Neuchâtel 19.10., "Zwischengerade"): ein einzelnes flaches Stück, dessen Ebene zwischen seinen beiden
        # Endknoten liegt, ist eine Verbindung - eine Schräge statt Schräge-Gerade-Schräge
        p = sg["p"]; dm = (p[0, 1] + p[-1, 1]) / 2; sm = p[np.argmin(np.abs(p[:, 1] - dm)), 0]
        _need = abs(y1 - y0) / math.tan(math.radians(CFG["sw_angle"])) + 2 * CFG["sw_radius"] + 2
        if abs(x1 - x0) < _need:      # zu eng: Schräge mit voller Länge, das Ende läuft auf dem Zielgleis aus
            d = scurve(x0, y0, x0 + _need, y1) if x1 >= x0 else scurve(x1 - _need, y1, x1, y0)
        else:
            d = scurve(x0, y0, x1, y1, X(sm)) if x1 >= x0 else scurve(x1, y1, x0, y0, X(sm))
    elif sg["flat"]:
        y = Y(seglane[sg["id"]])
        d = ""
        xa, xb = x0, x1
        # R5b (2.12.2026, Rothrist West): Ebenenwechsel an einer Weiche, an der ein Spurwechsel von der anderen Seite in
        # dieselbe Richtung ankommt (SCHRAEG_DURCH): die Schräge läuft gerade durch die Weiche weiter (kein Knick/Knubbel)
        _c0 = SCHRAEG_DURCH.get(n0) if (abs(y0 - y) > 0.5 and SCHRAEG_DURCH.get(n0, {}).get("flach") == sg["id"]) else None
        _c1 = SCHRAEG_DURCH.get(n1) if (abs(y1 - y) > 0.5 and SCHRAEG_DURCH.get(n1, {}).get("flach") == sg["id"]) else None
        _t60 = math.tan(math.radians(CFG['sw_angle'])); _r = CFG["sw_radius"]
        _min, _mr = (14, None) if seglane[sg["id"]] % 1 == 0 else (0, 0)      # halbe Ebene (stumpen_seite): auch die kurze Schräge steht auf 60° (REGELN 1.3)
        if abs(y0 - y) > 0.5:
            if _c0:
                px_ = x0 - _r; SCHRAEG_DURCH_P.add((round(px_, 1), round(y0, 1))); xr_ = px_ + abs(y - y0) / _t60; Lr_ = math.hypot(xr_ - px_, y - y0); ux_, uy_ = (xr_ - px_) / Lr_, (y - y0) / Lr_
                d += f"M{px_:.1f},{y0:.1f}L{xr_ - ux_ * _r:.1f},{y - uy_ * _r:.1f}Q{xr_:.1f},{y:.1f} {xr_ + _r:.1f},{y:.1f}"; xa = xr_ + _r
            else:
                _cap = (x1 - x0) / 2 if not (RU.get("r49", False) and abs(y1 - y) <= 0.5) else (x1 - x0) - 2   # r49: ganze Länge nutzen, wenn das andere Ende gerade ist
                # REGELN 1.3 (26.12.2026, Biel Gl. 6): reicht die halbe Länge nicht für 60° und ist das andere Ende gerade, darf die Schräge das ganze Gleis nutzen (kein S-Bogen)
                if _cap < abs(y0 - y) / _t60 and abs(y1 - y) <= 0.5: _cap = (x1 - x0) - 2
                run = min(max(abs(y0 - y) / _t60, _min) + 6, _cap)
                if n0 in VOR_WECHSEL and abs(y1 - y) <= 0.5: run = min(abs(y0 - y) / _t60 + 2 * _r, x1 - x0 - 1)     # Wechsel hinter der Weiche: volle Ausrundung
                d += scurve(x0, y0, x0 + run, y, min_run=_mr); xa = x0 + run
        if abs(y1 - y) > 0.5:
            if _c1:
                px_ = x1 + _r; SCHRAEG_DURCH_P.add((round(px_, 1), round(y1, 1))); xr_ = px_ - abs(y - y1) / _t60
                xb = xr_ - _r
            else:
                _cap = (x1 - x0) / 2 if not (RU.get("r49", False) and abs(y0 - y) <= 0.5) else (x1 - x0) - 2
                if _cap < abs(y1 - y) / _t60 and abs(y0 - y) <= 0.5: _cap = (x1 - x0) - 2
                run = min(max(abs(y1 - y) / _t60, _min) + 6, _cap)
                if n1 in VOR_WECHSEL and abs(y0 - y) <= 0.5: run = min(abs(y1 - y) / _t60 + 2 * _r, x1 - x0 - 1)
                xb = x1 - run
        # R5b: drittes Gleis der Weiche (waagrecht) mündet ausgerundet in die durchgehende Schräge
        _g = next(((m_, v_) for m_, v_ in SCHRAEG_DURCH.items() if v_["gerade"] == sg["id"] and m_ in (n0, n1)), None)
        _gz = ""
        if _g and not _c0 and not _c1:
            m_, v_ = _g; px_ = (x1 - _r) if v_["rechts"] else (x0 + _r); sx_ = 1 if v_["rechts"] else -1
            ux_, uy_ = sx_ * math.cos(math.radians(CFG["sw_angle"])), v_["hoch"] * math.sin(math.radians(CFG["sw_angle"]))
            if v_["rechts"] and m_ == n1 and xb - xa > 2 * _r:
                xb = px_ - _r; _gz = f"Q{px_:.1f},{y:.1f} {px_ + ux_ * _r:.1f},{y + uy_ * _r:.1f}"
            elif not v_["rechts"] and m_ == n0 and xb - xa > 2 * _r:
                xa = px_ + _r; d += f"M{px_ + ux_ * _r:.1f},{y + uy_ * _r:.1f}Q{px_:.1f},{y:.1f} {xa:.1f},{y:.1f}"; d += f"H{xb:.1f}"
                xa = None
        if xa is not None: d += f"M{xa:.1f},{y:.1f}H{xb:.1f}" + _gz
        if _c1:
            Lr_ = math.hypot(px_ - xr_, y1 - y); ux_, uy_ = (px_ - xr_) / Lr_, (y1 - y) / Lr_
            d += f"Q{xr_:.1f},{y:.1f} {xr_ + ux_ * _r:.1f},{y + uy_ * _r:.1f}L{px_:.1f},{y1:.1f}"
        elif xb < x1 and not _gz: d += scurve(xb, y, x1, y1, min_run=_mr)
    else:
        g = sg["group"]
        _sd = next(((m_, v_) for m_, v_ in SCHRAEG_DURCH.items() if v_["diag"] == sg["id"] and m_ in (n0, n1)), None) if len(g) == 1 else None
        if _sd:
            # R5b: Spurwechsel endet ohne Ausrundung genau dort, wo der Ebenenwechsel als Gerade weiterläuft
            m_, v_ = _sd; _t60 = math.tan(math.radians(CFG["sw_angle"])); _r = CFG["sw_radius"]
            xm_, ym_ = (x1, y1) if m_ == n1 else (x0, y0); xo_, yo_ = (x0, y0) if m_ == n1 else (x1, y1)
            px_ = xm_ - _r if v_["rechts"] else xm_ + _r; run_ = abs(ym_ - yo_) / _t60
            xs_ = px_ - run_ if v_["rechts"] else px_ + run_
            L_ = math.hypot(px_ - xs_, ym_ - yo_); ux_, uy_ = (px_ - xs_) / L_, (ym_ - yo_) / L_
            sx_ = 1 if v_["rechts"] else -1
            d = (f"M{xo_:.1f},{yo_:.1f}H{xs_ - sx_ * _r:.1f}Q{xs_:.1f},{yo_:.1f} {xs_ + ux_ * _r:.1f},{yo_ + uy_ * _r:.1f}"
                 f"L{px_:.1f},{ym_:.1f}")
        elif len({(round(xpos(q_, SD[q_][0])), round(ypos(q_))) for x_ in g for q_ in (x_["nodes"][0], x_["nodes"][-1])}) == 1 and any(x_["cut0"] or x_["cut1"] for x_ in g) and not any(x_["pax"] for x_ in g):
            _OHNE_LAENGE.append((xpos(sg["nodes"][0], SD[sg["nodes"][0]][0]), ypos(sg["nodes"][0])))
            d = ""      # REGELN 1.30 (T0 lose Enden A, 23.12.2026, Cornaux): Stück ohne Länge, an dem der Weichenpfeil beginnt – sonst 14 px Überstand
        elif len(g) == 1:
            p = sg["p"]; dm = (p[0, 1] + p[-1, 1]) / 2
            sm = p[np.argmin(np.abs(p[:, 1] - dm)), 0]   # dort wechselt das echte Gleis die Seite
            _need = abs(y1 - y0) / math.tan(math.radians(CFG["sw_angle"])) + 2 * CFG["sw_radius"] + 2
            if "rz_s" in sg and x1 - x0 >= _need + 12:       # Randzone: Schräge am inneren Ende (6 px Luft)
                _xs = X(sg["rz_s"]) + 6 if sg["rz_hi"] else X(sg["rz_s"]) - 6 - _need
                if sg.get("rz_knoten"): _xs = x0 if sg["rz_hi"] else x1 - _need
                _xs = min(max(_xs, x0), x1 - _need)
                d = f"M{x0:.1f},{y0:.1f}H{_xs:.1f}" + scurve(_xs, y0, _xs + _need, y1) + f"M{_xs + _need:.1f},{y1:.1f}H{x1:.1f}"
            elif (RU.get("r49", False) or (RU.get("r49_eng", True) and not any("slip" in ntag.get(q_, {}).get("railway:switch", "") for q_ in (n0, n1))
                                             and x1 - x0 < max(abs(y1 - y0) / math.tan(math.radians(CFG["sw_angle"])), CFG["sw_min_run"]))) \
                    and abs(y1 - y0) > 0.5 and x1 - x0 < _need:
                # REGELN 1.3 (S2 Konolfingen 17.11.2026, Hinweis 33fs «sehr steil»): auch ausserhalb der Linien-Regionen keine
                # S-Bögen mehr, sondern die volle 60°-Schräge (cfg «r49_eng»); nur wo sonst ein S-Bogen entstünde (Platz kleiner
                # als die Diagonale selbst – knappe Ausrundung bleibt wie bisher), nicht an einer DKW
                # zu eng für 60° (sonst Bogen/90°, Neuchâtel 19.10.): Schräge in voller Länge, läuft auf dem anschliessenden Gleis aus
                if any(o["flat"] and o["nodes"][0] == n1 for o in segs): d = scurve(x0, y0, x0 + _need, y1)
                elif any(o["flat"] and o["nodes"][-1] == n0 for o in segs): d = scurve(x1 - _need, y0, x1, y1)
                else: d = scurve(x0, y0, x1, y1, X(sm))
            else: d = scurve(x0, y0, x1, y1, X(sm))
        elif sg is g[0]:
            ga, gb = g[0]["nodes"][0], g[-1]["nodes"][-1]
            xa, xb, ya, yb = X(g[0]["s0"]), X(g[-1]["s1"]), ypos(ga), ypos(gb)
            if ga in EBENE_AUF or ga in EBENE_FEST: xa = xpos(ga, g[0]["s0"])       # REGELN 2.4: Weiche auf der Schräge eines anderen Gleises
            if gb in EBENE_AUF or gb in EBENE_FEST: xb = xpos(gb, g[-1]["s1"])
            # Override knoten_x gilt auch für Enden einer Weichenstrasse (Olten Ostknoten 14.10.)
            if str(ga) in OVR.get("knoten_x", {}): xa = xpos(ga, g[0]["s0"])
            if str(gb) in OVR.get("knoten_x", {}): xb = xpos(gb, g[-1]["s1"])
            # R5b: seitlich abgeschnittenes Ende einer Weichenstrasse beginnt am inneren Ende (LAT_CUR), wie sein Pfeil;
            # ein gekürzter Stumpen an einer Diagonal-Weiche (STUMPEN_DIAG) beginnt an der Weiche (Rothrist 773837140)
            _aus_eben = False
            if CFG.get("nebengleis_seitlich_aus", True):
                _ngg = not any(x_["pax"] for x_ in g)
                _stz = _ngg and (ga in STUMPEN_DIAG or gb in STUMPEN_DIAG)       # Stumpen an einer Diagonal-Weiche
                if LAT_CUR.get(ga) in NG_SEITLICH or (_stz and (ga in diag_dir or ga in STUMPEN_DIAG)): xa = xpos(ga, g[0]["s0"])
                if LAT_CUR.get(gb) in NG_SEITLICH or (_stz and (gb in diag_dir or gb in STUMPEN_DIAG)): xb = xpos(gb, g[-1]["s1"])
                # ebenso, wenn das Nebengleis bis zu seinem Abgang auf einer Ebene bleibt: kein loses Ende hinter dem Pfeil (Aarberg Gl. 103, 27.12.2026)
                if _ngg and abs(ya - yb) < 0.5:
                    if ga in LAT_CUR and xa + 1 < xpos(ga, g[0]["s0"]) < xb and _frei15(g, xa, xpos(ga, g[0]["s0"]), ya, yb): xa, _aus_eben = xpos(ga, g[0]["s0"]), True
                    if gb in LAT_CUR and xa < xpos(gb, g[-1]["s1"]) < xb - 1 and _frei15(g, xpos(gb, g[-1]["s1"]), xb, ya, yb): xb, _aus_eben = xpos(gb, g[-1]["s1"]), True
            # Regel 15 für alle Gleise (T0 20.12.2026, Aarau West: Abgang 540 nach Schönenwerd liess einen losen Stummel
            # 302923818 auf der unteren Ebene liegen): ist das Ende einer Schräge zu einem seitlichen Abgang zusammengezogen
            # (Weg nach innen bis zum Gleis, LAT_CUR), beginnt sie dort, wo der Abgang beginnt – nicht am alten Ort.
            _eben15 = _aus_eben
            if not _aus_eben and _frei15(g, xa, xb, ya, yb):
                _eben15 = abs(ya - yb) < 0.5 and any(q_ in LAT_CUR and _seitlich15(q_) for q_ in (ga, gb))
                if ga in LAT_CUR and _seitlich15(ga):
                    xa = xpos(ga, g[0]["s0"])
                    if gb == LAT_CUR[ga] and gb in diag_dir: xb = xpos(gb, g[-1]["s1"])
                elif gb in LAT_CUR and _seitlich15(gb):
                    xb = xpos(gb, g[-1]["s1"])
                    if ga == LAT_CUR[gb] and ga in diag_dir: xa = xpos(ga, g[0]["s0"])
            if abs(ya - yb) < 0.5 and all(_zus15(q_) or q_ in LAT_CUR.values() for q_ in (ga, gb)) and (_zus15(ga) or _zus15(gb)) \
                    and (_frei15(g, xa, xb, ya, yb, True) or not any(_seitlich15(q_) and LAT_CUR.get(q_) == z_ for q_, z_ in ((ga, gb), (gb, ga)))):
                xa, xb, _eben15 = xpos(ga, g[0]["s0"]), xpos(gb, g[-1]["s1"]), True
            if _eben15 or gb in ANLAUF and abs(ya - yb) < 0.5 or (ga in STUMPEN_DIAG or gb in STUMPEN_DIAG) and abs(ya - yb) < 0.5:
                d = f"M{xa:.1f},{ya:.1f}H{xb:.1f}"         # R5b: gekürzter Stumpen auf einer Ebene
            elif "anchors" in sg:
                P_ = [(X(s_), Y(l_)) for s_, l_ in sg["anchors"]]
                r = CFG["sw_radius"]
                (ax, ay), (bx, by) = P_[0], P_[1]
                L1 = math.hypot(bx - ax, by - ay); u1 = ((bx - ax) / L1, (by - ay) / L1)
                (cx, cy), (ex, ey) = P_[-2], P_[-1]
                L2 = math.hypot(ex - cx, ey - cy); u2 = ((ex - cx) / L2, (ey - cy) / L2)
                # alle Knicke der Weichenstrasse ausrunden (Hinweis Thun 14.10.: "runder")
                _pp_ = [(ax - r, ay)] + P_ + [(ex + r, ey)]
                d = f"M{_pp_[0][0]:.1f},{_pp_[0][1]:.1f}"
                for i_ in range(1, len(_pp_) - 1):
                    (qa, qb), (qx, qy), (qc, qd) = _pp_[i_ - 1], _pp_[i_], _pp_[i_ + 1]
                    l1_, l2_ = math.hypot(qx - qa, qy - qb), math.hypot(qc - qx, qd - qy)
                    if l1_ < 1e-6 or l2_ < 1e-6: continue
                    rr_ = min(r, l1_ / 2, l2_ / 2)
                    d += (f"L{qx + (qa - qx) * rr_ / l1_:.1f},{qy + (qb - qy) * rr_ / l1_:.1f}"
                          f"Q{qx:.1f},{qy:.1f} {qx + (qc - qx) * rr_ / l2_:.1f},{qy + (qd - qy) * rr_ / l2_:.1f}")
                d += f"L{_pp_[-1][0]:.1f},{_pp_[-1][1]:.1f}"
            else:
                q0, q1 = X(sg["diag"][0]), X(sg["diag"][1])
                _need = abs(yb - ya) / math.tan(math.radians(CFG["sw_angle"])) + 2 * CFG["sw_radius"] + 2
                if len(g) > 1 and all(x_["nodes"][0] in _AZ_KN for x_ in g[1:]) and 2.05 >= _need - (q1 - q0) > 0 and abs(yb - ya) > 0.5:      # Zwischenweichen liegen schon auf dieser Schräge:
                    _am = lambda a_, b_: max(abs(xpos(x_["nodes"][0], x_["s0"]) - ((a_ + b_) / 2 + (ypos(x_["nodes"][0]) - (ya + yb) / 2) / (yb - ya) * (_need - 2 - 2 * CFG["sw_radius"]))) for x_ in g[1:])
                    if _am(q0, q1) < 0.3 < _am(q0, q0 + _need) or _am(q0, q1) < 0.3 < _am(q1 - _need, q1): _need -= 2.5        # nicht um 1 px schieben
                if RU.get("r49", False) and q1 - q0 < _need and abs(yb - ya) > 0.5:     # zu eng: volle 60°-Schräge statt Bogen
                    if xb - q0 >= _need: q1 = q0 + _need
                    elif q1 - xa >= _need: q0 = q1 - _need
                d = f"M{xa:.1f},{ya:.1f}H{q0:.1f}" + scurve(q0, ya, q1, yb) + f"M{q1:.1f},{yb:.1f}H{max(xb, q1):.1f}"
                # REGELN Kopf HT (HT-R 25.11.2026, Giesshübel Depot-Weiche 1263316902): die Weichenstrasse erreicht das Hauptgleis
                # (grün) schon bei q1 und läuft dann auf ihm bis zur Weiche xb – gezeichnet zweigt sie bei q1 ab. Das Netzmodell
                # legt die Weiche dorthin, wenn am Hauptgleis zwischen q1 und xb keine andere Weiche liegt (Reihenfolge wie OSM);
                # ebenso am Anfang (xa/q0). cfg «netz_abzweig_gezeichnet».
                if RU.get("netz_abzweig_gezeichnet", True) and not any(x_["pax"] for x_ in g):
                    for _ot, _xd, _xo, _yo in ((gb, q1 + CFG["sw_radius"], xb, yb), (ga, q0 - CFG["sw_radius"], xa, ya)):
                        if abs(_xd - _xo) <= 8 or _ot not in home: continue
                        if not any(o_["pax"] and _ot in o_["nodes"] for o_ in segs if o_ not in g): continue
                        _zw = [q_ for o_ in segs if o_["pax"] for q_ in (o_["nodes"][0], o_["nodes"][-1]) if q_ != _ot and q_ in home and q_ in SD
                               and abs(ypos(q_) - _yo) < 0.5 and min(_xd, _xo) <= xpos(q_, SD[q_][0]) <= max(_xd, _xo)]
                        if not _zw: NETZ_X[_ot] = _xd
                        # das Stück von dort bis zur Weiche läge schwarz verdeckt unter dem grünen Gleis: nicht zeichnen
                        _u0, _u1 = min(_xd, _xo) - 2 * CFG["sw_radius"], max(_xd, _xo) - 1
                        _gd = sorted((xpos(o_["nodes"][0], o_["s0"]), xpos(o_["nodes"][-1], o_["s1"])) for o_ in segs
                                     if o_["pax"] and o_["flat"] and o_["id"] in seglane and abs(Y(seglane[o_["id"]]) - _yo) < 0.5
                                     and abs(ypos(o_["nodes"][0]) - _yo) < 0.5 and abs(ypos(o_["nodes"][-1]) - _yo) < 0.5)
                        for _g0, _g1 in _gd:
                            if _g0 <= _u0 + 0.5: _u0 = max(_u0, _g1)
                        if _zw or _u0 < _u1: continue
                        if _ot == gb: d = d.replace(f"M{q1:.1f},{yb:.1f}H{max(xb, q1):.1f}", "")
                        elif abs(yb - ya) > 0.5: d = d.replace(f"M{xa:.1f},{ya:.1f}H{q0:.1f}", "")
        else:
            d = ""
    if d and len(sg["nodes"]) == 2 and (sg["nodes"][0] in _LINIE_AB or sg["nodes"][-1] in _LINIE_AB): d = ""   # 2.15: Stummel ohne Länge
    # Regel 15 (T0 20.12.2026, Aarau West): ganz zu einem Abgangspunkt zusammengezogene Schräge (beide Enden am selben Ort,
    # eines davon LAT_CUR) – nichts zu zeichnen; der Abgang selbst zeichnet die Schräge nach aussen
    _g15 = sg.get("group")
    if d and _g15 and sg is _g15[0] and not sg["flat"] and ((_g15[0]["nodes"][0] in LAT_CUR and _seitlich15(_g15[0]["nodes"][0]))
                                                          or (_g15[-1]["nodes"][-1] in LAT_CUR and _seitlich15(_g15[-1]["nodes"][-1]))):
        _a15, _b15 = _g15[0]["nodes"][0], _g15[-1]["nodes"][-1]
        if abs(xpos(_a15, _g15[0]["s0"]) - xpos(_b15, _g15[-1]["s1"])) < 1.0 and abs(ypos(_a15) - ypos(_b15)) < 0.5 \
                and _frei15(_g15, X(_g15[0]["s0"]), X(_g15[-1]["s1"]), ypos(_a15), ypos(_b15)): d = ""
        elif abs(xpos(_a15, _g15[0]["s0"]) - xpos(_b15, _g15[-1]["s1"])) < 1.0 and abs(ypos(_a15) - ypos(_b15)) < 0.5 and _zus15(_a15) and _zus15(_b15): d = ""
    if d and _g15 and sg is _g15[0] and not sg["flat"] and re.fullmatch(r"M(-?[\d.]+),-?[\d.]+H\1", d): d = ""       # ganz zusammengezogen
    if d and _g15 and sg is _g15[0] and not sg["flat"] and len({bool(x["pax"]) for x in _g15}) > 1: _GEMISCHT[d] = _g15
    # REGELN 1.13 (27.12.2026, Chur Gl. 37): ein Nebengleis, das am Planrand längs hinausgeht und als Schräge gezeichnet ist, reicht bis zu
    # seinem Pfeil. Sitzt der Randknoten weiter aussen als sein Ort nach Metern, stand die Pfeilspitze sonst lose neben dem Gleisende.
    if d and _g15 and sg is _g15[0] and not sg["flat"] and not sg["pax"]:
        for _e13, _s13, _r13 in ((_g15[0], "0", -1), (_g15[-1], "1", 1)):
            _n13 = _e13["nodes"][0 if _r13 < 0 else -1]
            if not _e13.get("cut" + _s13) or not (SD[_n13][0] <= CFG["s_min"] + 15 if _r13 < 0 else SD[_n13][0] >= CFG["s_max"] - 15): continue
            _x13, _y13, _a13 = xpos(_n13, _e13["s" + _s13]), ypos(_n13), X(_e13["s" + _s13])
            if not 1 < (_x13 - _a13) * _r13 < 30: continue
            if _r13 > 0 and d.endswith(f",{_y13:.1f}H{_a13:.1f}"): d = d[:d.rindex("H")] + f"H{_x13:.1f}"
            elif _r13 < 0 and d.startswith(f"M{_a13:.1f},{_y13:.1f}"): d = f"M{_x13:.1f},{_y13:.1f}H{_a13:.1f}" + d
            else: continue
            print("REGELN 1.13 Schräge bis zum Pfeil am Planrand:", sg["way"])
    if d: svg_paths[sg["pax"]].append(d); DBG.append((sg["id"], d)); D_ERST.append((sg["id"], d))
    if ARGS.dbg and d and "200.2" in d: print("DRAW", sg["way"], sg["tags"].get("service"), sg["flat"], d[:120])
    edge0 = SD[sg["nodes"][0]][0] <= CFG["s_min"] + 15
    edge1 = SD[sg["nodes"][-1]][0] >= CFG["s_max"] - 15
    for end, (xe, ye, dr) in ((0, (x0, y0, -1)), (1, (x1, y1, 1))):
        if not sg.get("cut%d" % end): continue
        n_out = sg["nodes"][-1 if end else 0]
        if sg["pax"] and n_out not in PAX_SIDE: continue
        _z_ = _herkunft(sg, n_out)
        if (SD[n_out][0] <= CFG["s_min"] + 15 and not end) or (SD[n_out][0] >= CFG["s_max"] - 15 and end) or n_out in EDGE_LONG:
            arrows.append((xe, ye, dr))                       # läuft am Planrand weiter
            PFEIL_ZIEL.append((xe, ye, 0.0 if dr > 0 else math.pi, _z_))
        elif RU.get("rand_flucht", True) and not sg["pax"] and n_out in EDGE_NODES and use[n_out] >= 3 and n_out not in LAT_CUT and _rand_nn(n_out):
            # Nebengleis läuft an einem inneren Knoten längs aus dem Ausschnitt (S2 Konolfingen Gl. 76/86 hinter der DKW):
            # kurzes Stück in der Flucht mit Pfeil nach aussen, nicht ein 60°-Stummel
            _xe2 = xe + dr * 22
            svg_paths[False].append(f"M{xe:.1f},{ye:.1f}H{_xe2:.1f}"); DBG.append((sg["id"], f"M{xe:.1f},{ye:.1f}H{_xe2:.1f}"))
            arrows.append((_xe2, ye, dr)); PFEIL_ZIEL.append((_xe2, ye, 0.0 if dr > 0 else math.pi, _z_))
        else:                                                 # läuft seitlich aus dem Plan
            # Stück ohne Länge (Abgang direkt an der Weiche, Regel 28): Pfeil an der Weiche selbst ansetzen, nicht eine
            # Ebene daneben in der Luft (Vauseyon 28.10., Hinweis gjx6: «Weiche in die andere Richtung?», Topologie A)
            _an_weiche = abs(x1 - x0) < 1.0 and abs(y1 - y0) > 1.0
            if _an_weiche:
                xe, ye = (x1, y1) if end == 0 else (x0, y0)
            # Abgang direkt an der Weiche, an der das gezeichnete Gleis aus derselben Richtung endet: geradeaus statt rückwärts (wie bei Regel 38)
            _wn = sg["nodes"][0 if end else -1]
            _an = [SD[x["nodes"][-1 if x["nodes"][0] == _wn else 0]][0] - SD[_wn][0] for x in segs if x is not sg and _wn in (x["nodes"][0], x["nodes"][-1]) and x["nodes"][0] in SD and x["nodes"][-1] in SD]
            if abs(x1 - x0) < 1.0 and not sg["pax"] and _wn in home and _an and all(v_ * dr > 0 for v_ in _an): _GERADE38[_wn] = -dr; continue
            # Richtung des Abgangs aus der echten Lage des ersten Punkts ausserhalb
            w = ways[sg["way"]]; i = w["nodes"].index(n_out)
            nb = [w["nodes"][j] for j in (i - 1, i + 1) if 0 <= j < len(w["nodes"]) and w["nodes"][j] not in sg["nodes"]]
            out_d = SD[nb[0]][1] if nb else SD[n_out][1]
            # Regel 37: Richtung nach dem weiteren Verlauf (alle Gleise ausserhalb bis 400 m), nicht nach dem ersten Punkt -
            # sonst zeigen Zufahrten zur selben Anlage in verschiedene Richtungen (Rothrist West)
            _nb37 = nb or [q for q in _nbr.get(n_out, ()) if q not in sg["nodes"]]
            if RU.get("r37", True) and _nb37:
                seen, todo, far = {n_out}, [(q, 0.0, n_out) for q in _nb37], []
                while todo:
                    m_, dist_, prev_ = todo.pop()
                    if m_ in seen or m_ not in SD: continue
                    seen.add(m_); dist_ += math.dist(P[m_], P[prev_]) if m_ in P and prev_ in P else 0
                    if dist_ > 400: continue
                    if not inside(m_): far.append(m_)
                    for q_ in _nbr.get(m_, ()):
                        if q_ not in seen: todo.append((q_, dist_, m_))
                if far:
                    # Seite relativ zum nächsten Streckengleis an derselben Stelle (Strecke im Bogen)
                    sides = []
                    for m_ in far[:40]:
                        if m_ not in P: continue
                        q_ = min(_pax_nodes, key=lambda q: (P[q][0] - P[m_][0]) ** 2 + (P[q][1] - P[m_][1]) ** 2, default=None)
                        if q_ is None: continue
                        nq = [r for r in _nbr.get(q_, ()) if r in _pax_set and r in SD]
                        if not nq: continue
                        r_ = max(nq, key=lambda r: SD[r][0])            # Nachbar in Richtung wachsender s
                        t_ = np.subtract(P[r_], P[q_]); v_ = np.subtract(P[m_], P[q_])
                        if SD[r_][0] < SD[q_][0]: t_ = -t_
                        sides.append(np.sign(t_[0] * v_[1] - t_[1] * v_[0]))
                    if sides and abs(sum(sides)) > 0:
                        # Vorzeichen so, dass es zur d-Konvention passt: links der Achsrichtung = d positiv
                        _ref = np.sign(_d_sign_check)
                        out_d = SD[n_out][1] + (1 if np.sign(sum(sides)) == _ref else -1)
                    else:
                        out_d = float(np.mean([SD[m_][1] for m_ in far]))
            up = -1 if out_d > SD[n_out][1] else 1
            if ARGS.dbg: print("R37", sg["way"], len(far) if RU.get("r37", True) and _nb37 else None, _d_sign_check, round(out_d - SD[n_out][1], 2))
            L = 26; ex, ey = xe + dr * L * 0.5, ye + up * L * 0.866
            _cd = LAT_CUR.get(n_out)          # REGELN 2.6 (RG1, Niederbipp Industrie): Verzweigung auf einer Schräge, die in dieselbe Richtung läuft –
            if _cd in diag_dir and not sg["pax"] and dr * diag_dir[_cd][0] * up * diag_dir[_cd][1] > 0:      # der Pfeil geht waagrecht weg, sonst läge er auf ihr
                ex, ey = xe + dr * 14, ye
            elif not sg["pax"] and (_rs := _neben_abgang(n_out, xe, ye, dr, up)) is not None:
                if _rs: xe -= dr * _rs; ex -= dr * _rs
                else: ex, ey = xe + dr * 14, ye
            svg_paths[False].append(f"M{xe:.1f},{ye:.1f}L{ex:.1f},{ey:.1f}"); D_ID.append(({"data-w": int(sg["way"])}, f"M{xe:.1f},{ye:.1f}L{ex:.1f},{ey:.1f}"))
            ang = math.atan2(ey - ye, ex - xe)
            STUBS.append((ex, ey, ang)); STUB_SRC.append((sg["way"], f"M{xe:.1f},{ye:.1f}L{ex:.1f},{ey:.1f}", (ex, ey, ang)))
            PFEIL_ZIEL.append((ex, ey, ang, _z_))
            if _an_weiche: DBG.append((sg["id"], f"M{xe:.1f},{ye:.1f}L{ex:.1f},{ey:.1f}"))     # für die Topologieprüfung: Gleis = Stummel
            if ARGS.dbg: print("STUB", sg["way"], sg["tags"].get("service"), sg["tags"].get("usage"), sg["tags"].get("name"), round(xe), round(ye), up)

# Regel 38 (nur --hauptgleise): Weichen in weggelassene Anlagen (Rangier-/Güter-/Anschlussgleise) als Abgang andeuten -
# "eine Weiche ab Hauptgleis muss mindestens angedeutet werden"
def _frei38(n_, r_, x_, y_, L_=34):
    """Liegt geradeaus hinter der Weiche n_ auf ihrer Ebene auf L_ px kein anderes gezeichnetes Gleis?"""
    for x in segs:
        if n_ in (x["nodes"][0], x["nodes"][-1]) or not (x["nodes"][0] in home and x["nodes"][-1] in home and x["nodes"][0] in SD and x["nodes"][-1] in SD): continue
        xa_, xb_ = sorted((xpos(x["nodes"][0], x["s0"]), xpos(x["nodes"][-1], x["s1"]))); u_, v_ = sorted((x_ + r_ * 1, x_ + r_ * L_))
        if xa_ < v_ and xb_ > u_ and min(abs(ypos(x["nodes"][0]) - y_), abs(ypos(x["nodes"][-1]) - y_)) < 6: return False
    return True
CONT38 = dict(_GERADE38)
R38_ST = {}
R47_P = []
_done38 = set()
R38_STUMPF = []       # T0 18.12.: gezeichnete Stumpen (Höhe, x von, x bis)
R38_DOTS = []          # Prellböcke der Stumpen (statt Pfeil nach innen)
R38_WEITER = {}        # Prellbock -> Pfeil längs: dahinter liegt ein grosses Gleisfeld (REGELN 1.14, 26.12.2026)
def _gleisfeld(e, n0):
    """(Gleisenden, Gleismeter, läuft aus den Daten weiter) der weggelassenen Gleise, die über den Way e an der Weiche n0 hängen"""
    nb = collections.defaultdict(list)
    for w in _NORM.values():
        if w["id"] not in ways:
            for n in w["nodes"]: nb[n].append(w)
    da = {n for w in ways.values() for n in w["nodes"]}
    komp, st_, m = set(), [e], 0.0
    while st_:
        w = st_.pop()
        if w["id"] in komp: continue
        komp.add(w["id"])
        m += sum(math.hypot((p_["lat"] - q_["lat"]) * 110540, (p_["lon"] - q_["lon"]) * 111320 * math.cos(math.radians(p_["lat"]))) for p_, q_ in zip(w["geometry"], w["geometry"][1:]))
        for n in w["nodes"]:
            if n not in da: st_ += nb[n]
    n_w = collections.Counter(n for i_ in komp for k_, n in enumerate(_NORM[i_]["nodes"]) for _ in range(1 if k_ in (0, len(_NORM[i_]["nodes"]) - 1) else 2))
    e_ = [n for n, z in n_w.items() if z == 1 and n not in da]
    return len(e_), m, any(n < 0 for n in e_)          # negativer Knoten: am Rand der Bahnhofsdaten abgeschnitten, geht weiter
if ARGS.hauptgleise and RU.get("r38", True):
    _kept_end = {}
    for sg in segs:
        for e_, n_ in ((0, sg["nodes"][0]), (1, sg["nodes"][-1])): _kept_end.setdefault(n_, sg)
        if RU.get("r38m", False):          # auch Weichen mitten im gezeichneten Stück (Neuchâtel 19.10.: Grundsatz 3 nach drop_service)
            for n_ in sg["nodes"][1:-1]: _kept_end.setdefault(n_, sg)
    # REGELN 3.6 (27.12.2026, Chur, Depotgleis der Arosabahn): liegt am Gleisende eine Weiche, deren Fortsetzungen Regel 35 alle weglässt,
    # läuft das Gleis weiter – Pfeil längs statt losem Ende
    for n_ in {n for sg in _weg35 for n in (sg["nodes"][0], sg["nodes"][-1])}:
        an_ = [sg for sg in segs if n_ in sg["nodes"]]
        if len(an_) != 1 or n_ not in (an_[0]["nodes"][0], an_[0]["nodes"][-1]) or passenger(an_[0]["tags"]) or not inside(n_): continue
        s_ = SD[n_][0] - np.mean([SD[q][0] for q in an_[0]["nodes"] if q != n_ and q in SD])
        fort_ = [SD[q][0] - SD[n_][0] for sg in _weg35 if n_ in (sg["nodes"][0], sg["nodes"][-1]) for q in sg["nodes"] if q != n_ and q in SD]
        # nicht, wenn auf derselben Ebene ein Hauptgleis liegt oder in Pfeilrichtung gleich beginnt: der Pfeil läge darauf (Brugg, Verbindung Gl. 5 – 4)
        voraus_ = sorted((SD[n_][0], SD[n_][0] + math.copysign(100, s_)))
        auf_ = any(sg["pax"] and n_ not in sg["nodes"] and sg["s0"] <= voraus_[1] and sg["s1"] >= voraus_[0]
                   and all(q in home and abs(ypos(q) - ypos(n_)) < 2 for q in (sg["nodes"][0], sg["nodes"][-1])) for sg in segs)
        if fort_ and np.mean(fort_) * s_ > 0 and not auf_: _done38.add(n_); CONT38[n_] = 1 if s_ > 0 else -1
    for e in D:
        if e["type"] != "way" or e["tags"].get("railway") != "rail" or e["id"] in ways: continue
        if e["tags"].get("gauge", "1435") != "1435": continue
        nn_ = e["nodes"]
        for k_, n_ in enumerate(nn_):
            if n_ not in _kept_end or n_ in _done38 or not inside(n_): continue
            # Richtung: Mittel der Anlagenpunkte bis 300 m entlang des weggelassenen Ways
            pts_ = [xy(g) for g in e["geometry"]]
            here_ = np.array(P[n_]); acc_ = []
            for j_ in (range(k_ + 1, len(nn_)) if k_ < len(nn_) - 1 else range(k_ - 1, -1, -1)):
                if np.hypot(*(np.array(pts_[j_]) - here_)) > 300: break
                acc_.append(project(pts_[j_]))
            if RU.get("r38m", False):
                # kurzer Weichen-Way: über weggelassene Folge-Ways weiter bis 300 m (Neuchâtel 19.10.)
                _nb = {}
                for e2 in D:
                    if e2["type"] == "way" and e2["tags"].get("railway") == "rail" and e2["id"] not in ways and "geometry" in e2:
                        for k2, n2 in enumerate(e2["nodes"]): _nb.setdefault(n2, []).append((e2, k2))
                cur_, ci_ = e, k_; seen_ = {e["id"]}; last_ = here_
                while True:
                    end_ = cur_["nodes"][-1] if ci_ < len(cur_["nodes"]) - 1 else cur_["nodes"][0]
                    if np.hypot(*(np.array(xy(cur_["geometry"][-1 if end_ == cur_["nodes"][-1] else 0])) - here_)) > 300: break
                    nxt_ = [(e2, k2) for e2, k2 in _nb.get(end_, []) if e2["id"] not in seen_]
                    if not nxt_: break
                    cur_, ci_ = nxt_[0]; seen_.add(cur_["id"])
                    rng_ = range(ci_ + 1, len(cur_["nodes"])) if ci_ < len(cur_["nodes"]) - 1 else range(ci_ - 1, -1, -1)
                    for j_ in rng_:
                        p_ = xy(cur_["geometry"][j_])
                        if np.hypot(*(np.array(p_) - here_)) > 300: break
                        acc_.append(project(p_))
            if not acc_: continue
            s_m, d_m = np.mean([a_[0] for a_ in acc_]), np.mean([a_[1] for a_ in acc_])
            if RU.get("r38m", False) and abs(d_m - SD[n_][1]) < 1.0 and abs(acc_[-1][1] - SD[n_][1]) >= 2.5:
                d_m = acc_[-1][1]               # parallel abgehendes Nebengleis: Seite aus dem fernsten Punkt (Neuchâtel 19.10.)
            if abs(d_m - SD[n_][1]) < 1.0:
                # Anlage läuft geradeaus weiter: kein Prellbock, sondern Pfeil "läuft weiter" (Olten Hammer Gl. 4)
                if sum(1 for sg in segs if n_ in (sg["nodes"][0], sg["nodes"][-1])) == 1:
                    _done38.add(n_); CONT38[n_] = 1 if s_m >= SD[n_][0] else -1
                continue
            _done38.add(n_)
            dr_ = 1 if s_m >= SD[n_][0] else -1
            up_ = -1 if d_m > SD[n_][1] else 1
            # REGELN 2.1 (T0 Kreuzungen 18.12., Montreux 97211390 im Bogen): die Seite des weggelassenen Abzweigs zählt gegen das
            # gezeichnete Gleis, das an der Weiche in dieselbe Richtung weiterläuft (echte Lage, alle 5 m abgetastet), nicht gegen
            # die Bahnhofachse – im Bogen läuft der ganze Fächer von der Achse weg, der Abzweig lag dann auf der falschen Seite
            # seines Stammgleises und der Stumpen kreuzte es. Ohne weiterlaufendes Gleis wie bisher.
            _par = [x for x in segs if (dr_ > 0 and x["nodes"][0] == n_) or (dr_ < 0 and x["nodes"][-1] == n_)]
            if _par and acc_:
                _pq = []
                for x in _par:
                    _kette = [x]                    # Stammgleis über weitere Stücke (gleicher Way zuerst) bis 150 m weiterverfolgen
                    while abs(SD[_kette[-1]["nodes"][-1 if dr_ > 0 else 0]][0] - SD[n_][0]) < 150 and len(_kette) < 30:
                        _e = _kette[-1]["nodes"][-1 if dr_ > 0 else 0]
                        _nx = [y for y in segs if y not in _kette and y["nodes"][0 if dr_ > 0 else -1] == _e]
                        if not _nx: break
                        _kette.append(min(_nx, key=lambda y: (y["way"] != x["way"], not y["flat"])))
                    _kn = [m_ for y in _kette for m_ in (y["nodes"] if dr_ > 0 else y["nodes"][::-1])]
                    _xy = [np.array(P[m_]) for i__, m_ in enumerate(_kn) if m_ in P and (i__ == 0 or m_ != _kn[i__ - 1])]
                    _pp = [project(u_ + (v_ - u_) * t_) for u_, v_ in zip(_xy, _xy[1:])
                           for t_ in np.linspace(0, 1, max(2, int(np.hypot(*(v_ - u_)) / 5) + 1))[:-1]] + [project(_xy[-1])]
                    _pp = np.array(sorted(_pp))
                    _dn = [a_[1] - float(np.interp(a_[0], _pp[:, 0], _pp[:, 1])) for a_ in acc_
                           if _pp[0, 0] <= a_[0] <= _pp[-1, 0] and abs(a_[0] - SD[n_][0]) <= 150]
                    if _dn: _pq.append((abs(float(np.mean(_dn))), float(np.mean(_dn))))
                if _pq:
                    _rel = min(_pq)[1]              # das nächste weiterlaufende Gleis ist der andere Ast der Weiche
                    if abs(_rel) >= 1.0: up_ = -1 if _rel > 0 else 1
            # Override "r38_seite" {way: "oben"|"unten"}: Seite des Pfeils von Hand (Neuchâtel 20.10.: Pfeile zeigten aufs Nachbargleis)
            # "gerade": die Anlage ist der gerade Strang der Weiche -> Pfeil "läuft weiter" am Gleisende (nur wo das topologisch stimmt,
            # Regel D. Eckenstein 20.10. abends: Pfeil nur drehen, wenn die Verzweigung so liegt)
            if OVR.get("r38_seite", {}).get(str(e["id"])) == "gerade": CONT38[n_] = dr_; continue
            if str(e["id"]) in OVR.get("r38_seite", {}): up_ = -1 if OVR["r38_seite"][str(e["id"])] == "oben" else 1
            # Pfeile nur nach aussen (4.11.2026, Zweisimmen: Pfeile zeigten direkt auf das Nachbargleis; D. Eckenstein: «nicht
            # ersatzlos löschen, eher den Stumpen richtig zeichnen»): liegt auf der Pfeilseite innerhalb von 1,5 Ebenen ein
            # gezeichnetes Gleis, wird statt des Pfeils ein Stumpen gezeichnet – Schräge bis knapp vor die Mitte zum
            # Nachbargleis, kurzes Gleis in Richtung der Anlage, Prellbock. cfg «pfeil_aussen»: seit 23.12.2026 (T0, Aarau Pin f5qw)
            # überall an, ausser in Plänen mit Hand-Linien (feste Ebenen, der Stumpen läge auf ihnen; wie 3.6).
            _stumpf = None
            if CFG.get("pfeil_aussen", not _HAND_KN):
                _l0 = home.get(n_, seglane.get(_kept_end[n_]["id"]) if n_ in _kept_end else None)
                # in Pixeln gemessen, wo Nebengleise näher beieinander liegen (26.12.2026, Biel Ost: der Pfeil stiess an die 266)
                _nb38 = [c["lane"] for c in C if c["s0"] - 5 <= SD[n_][0] <= c["s1"] + 5 and _l0 is not None and (0 < (c["lane"] - _l0) * (-up_) <= 1.5
                         or 0 < (Y(c["lane"]) - Y(_l0)) * up_ <= 1.2 * CFG["lane_px"])]
                if _nb38:
                    _stumpf = min(_nb38, key=lambda l_: abs(l_ - _l0))
                    if ARGS.dbg: print("R38 nach innen -> Stumpen", e["id"])
            if n_ in home: xe_, ye_ = xpos(n_, SD[n_][0]), ypos(n_)
            else:                              # r38m: Weiche mitten im Stück, nur auf geraden Gleisen
                sg_ = _kept_end[n_]; ha_, hb_ = home.get(sg_["nodes"][0]), home.get(sg_["nodes"][-1])
                if ha_ is None or ha_ != hb_: continue
                xe_, ye_ = X(SD[n_][0]), Y(ha_)
            if _stumpf is not None and abs(Y(_stumpf) - ye_) < 0.5 * CFG["lane_px"]: _stumpf = None      # Weiche liegt (verschoben) schon auf dessen Höhe
            # REGELN 1.14 (Daniel 24.12.2026, Bern/Aarau: «Mini-Ebenenänderung … hätte einfach ein gerader Abschluss sein können»):
            # endet das gezeichnete Gleis an dieser Weiche, schliesst es gerade ab; ein Stumpen neben das Gleis nur, wo es weiterläuft
            if _stumpf is not None and not _par:
                _p2 = (xe_ + dr_ * 14, ye_); _d = f"M{xe_:.1f},{ye_:.1f}H{_p2[0]:.1f}"
                svg_paths[False].append(_d); D_ID.append(({"data-w": int(e["id"])}, _d)); R38_STUMPF.append((ye_, min(xe_, _p2[0]), max(xe_, _p2[0])))
                R38_DOTS.append((_p2[0], ye_, False, str(e["tags"].get("spur", e["tags"].get("gauge", ""))) in ("1000", "800")))
                R38_ST.setdefault(e["id"], []).append((n_, _d, R38_DOTS[-1])); continue
            if _stumpf is not None:
                _gap = abs(Y(_stumpf) - ye_); _h = 0.45 * _gap; _run = _h / math.tan(math.radians(60))
                _lm = max(abs(a_[0] - SD[n_][0]) for a_ in acc_) if acc_ else 20
                _len = min(max(_lm * CFG["px_per_m"] * 0.5, 14), 40)
                _p1 = (xe_ + dr_ * _run, ye_ + up_ * _h); _p2 = (_p1[0] + dr_ * _len, _p1[1])
                # REGELN 1.14 (T0 18.12., Montreux 97211373/90/85, Zweisimmen 154217563): liegt schon ein Stumpen auf derselben Höhe
                # und überdeckt sich längs mit diesem, zeigt der vorhandene die Anlage – kein zweiter Stumpen darüber oder hindurch
                _xr = (min(xe_, _p2[0]), max(xe_, _p2[0]))
                if any(abs(y__ - _p1[1]) < 1.5 and min(_xr[1], b__) - max(_xr[0], a__) > -2 for y__, a__, b__ in R38_STUMPF): continue
                R38_STUMPF.append((_p1[1], _xr[0], _xr[1]))
                # ausgerundet wie Weichen (G3): vom Gleis her, beide Knicke mit Radius 6
                _q = [(xe_ - dr_ * 8, ye_), (xe_, ye_), _p1, _p2]; _d = ""       # beginnt am Bogen: sonst Überstand, wo das Gleis schräg kommt
                for _i in (1, 2):
                    (_ax, _ay), (_bx, _by), (_cx, _cy) = _q[_i - 1], _q[_i], _q[_i + 1]
                    _l1 = math.hypot(_bx - _ax, _by - _ay) or 1; _l2 = math.hypot(_cx - _bx, _cy - _by) or 1; _r = min(6.0, _l1 / 2, _l2 / 2)
                    _d += (f"{'L' if _d else 'M'}{_bx + (_ax - _bx) * _r / _l1:.1f},{_by + (_ay - _by) * _r / _l1:.1f}"
                           f"Q{_bx:.1f},{_by:.1f} {_bx + (_cx - _bx) * _r / _l2:.1f},{_by + (_cy - _by) * _r / _l2:.1f}")
                svg_paths[False].append(_d + f"L{_p2[0]:.1f},{_p2[1]:.1f}"); D_ID.append(({"data-w": int(e["id"])}, _d + f"L{_p2[0]:.1f},{_p2[1]:.1f}"))
                R38_DOTS.append((_p2[0], _p2[1], False, str(e["tags"].get("spur", e["tags"].get("gauge", ""))) in ("1000", "800")))
                _gf = _gleisfeld(e, n_)
                if _gf[0] > GROSS_ENDEN or _gf[1] > GROSS_M or _gf[2]: R38_WEITER[(round(_p1[1], 1), round(xe_, 1))] = (dr_, e, n_, k_, _gf)
                R38_ST.setdefault(e["id"], []).append((n_, _d + f"L{_p2[0]:.1f},{_p2[1]:.1f}", R38_DOTS[-1]))      # Regel 47: führt der Way zu einem zweiten Gleis, wird er ganz gezeichnet
                continue
            # Weiche mitten auf einer Schräge, der Pfeil zweigt zur Seite ab, von der sie herkommt: er läuft auf der Ebene davor geradeaus weiter,
            # sonst beginnt er mit einem Überstand auf der Schräge (Suhr 1106363682, Pin i3uj, 1.1.2027, REGELN 1.14)
            _vn, _zg = n_, None
            for _ in range(4):
                _zg = next((x for x in segs if x is not _zg and not x["flat"] and _vn == x["nodes"][-1 if dr_ > 0 else 0]), None)
                if _zg is None: break
                _vn = _zg["nodes"][0 if dr_ > 0 else -1]
                if any(x["flat"] and _vn == x["nodes"][-1 if dr_ > 0 else 0] for x in segs): break
            if n_ in home and _zg is not None and _vn in home and _vn in SD and (ypos(_vn) - ye_) * up_ > 3 and abs(xpos(_vn, SD[_vn][0]) - xe_) < 20 \
                    and any(x["flat"] and _vn == x["nodes"][-1 if dr_ > 0 else 0] for x in segs):
                _xv, _yv = xpos(_vn, SD[_vn][0]), ypos(_vn); _xp = _xv + dr_ * 14; _d = f"M{_xv:.1f},{_yv:.1f}H{_xp:.1f}"
                svg_paths[False].append(_d); D_ID.append(({"data-w": int(e["id"])}, _d)); arrows.append((_xp, _yv, dr_))
                PFEIL_ZIEL.append((_xp, _yv, 0.0 if dr_ > 0 else math.pi, dict(way=int(e["id"]), knoten=n_, ll=list(LL[n_]) if n_ in LL else None))); continue
            # Endet das gezeichnete Gleis an dieser Weiche und käme der Pfeil rückwärts neben ihm zu liegen, läuft es in Wirklichkeit an der
            # Weichenspitze geradeaus weiter: der Pfeil zeigt dorthin (Untervaz-Trimmis 2339746150, Landquart; Pins xbz7, wr9m, 1.1.2027, REGELN 1.14).
            # Nicht bei Streckengleisen, die nur am Planrand aufhören (Bern Gl. 8 und 9) und nicht, wo auf derselben Ebene gleich ein
            # anderes Gleis folgt (Bern 793916363: der Pfeil läge auf ihm)
            _an = [SD[x["nodes"][-1 if x["nodes"][0] == n_ else 0]][0] - SD[n_][0] for x in segs if n_ in (x["nodes"][0], x["nodes"][-1]) and x["nodes"][0] in SD and x["nodes"][-1] in SD]
            if n_ in home and _an and all(v_ * dr_ > 0 for v_ in _an) and not any(x["pax"] for x in segs if n_ in (x["nodes"][0], x["nodes"][-1])) and _frei38(n_, -dr_, xe_, ye_): CONT38[n_] = -dr_; continue
            L_ = 22; ex_, ey_ = xe_ + dr_ * L_ * 0.5, ye_ + up_ * L_ * 0.866
            svg_paths[False].append(f"M{xe_:.1f},{ye_:.1f}L{ex_:.1f},{ey_:.1f}"); D_ID.append(({"data-w": int(e["id"])}, f"M{xe_:.1f},{ye_:.1f}L{ex_:.1f},{ey_:.1f}"))
            STUBS.append((ex_, ey_, math.atan2(ey_ - ye_, ex_ - xe_)))
            PFEIL_ZIEL.append((ex_, ey_, STUBS[-1][2], dict(way=int(e["id"]), knoten=n_, ll=list(LL[n_]) if n_ in LL else None,
                                                           aus_ll=[e["geometry"][k_ + 1 if k_ < len(nn_) - 1 else k_ - 1][q] for q in ("lat", "lon")])))
            R38_ST.setdefault(e["id"], []).append((n_, f"M{xe_:.1f},{ye_:.1f}L{ex_:.1f},{ey_:.1f}", STUBS[-1]))
    # Stumpen, dessen Prellbock an eine Pfeilspitze stösst (Anlage zwischen zwei Gleisen, Bern 487/289): kürzer, mindestens 14 px
    for _k, _dt in enumerate(R38_DOTS):
        for _id, _l in R38_ST.items():
            for _j, (_n, _d, _t) in enumerate(_l):
                if _t is not _dt or "L" not in _d: continue
                _xb = float(re.findall(r"(-?[\d.]+),-?[\d.]+L[^L]*$", _d)[0]); _dr = 1 if _dt[0] > _xb else -1
                _xs = [t_[0] for t_ in STUBS if abs(t_[1] - _dt[1]) < 12 and -12 < (_dt[0] - t_[0]) * _dr < abs(_dt[0] - _xb)]
                if not _xs: continue
                _xn = _dr * max(min(_x * _dr for _x in _xs) - 12, _xb * _dr + 14)
                if (_dt[0] - _xn) * _dr <= 0: continue
                _d2 = _d[:_d.rindex("L")] + f"L{_xn:.1f},{_dt[1]:.1f}"; _t2 = (_xn,) + tuple(_dt[1:])
                svg_paths[False] = [_d2 if q_ == _d else q_ for q_ in svg_paths[False]]
                D_ID[:] = [(a_, _d2 if q_ == _d else q_) for a_, q_ in D_ID]
                R38_DOTS[_k] = _t2; _l[_j] = (_n, _d2, _t2)
# Override "zusatz_spurwechsel": Spurwechsel nach Ortskenntnis, der in den OSM-Daten fehlt (liegt z. B. ausserhalb
# des Datenausschnitts): [{"von": "1", "nach": "2", "s": 5440}] -> 60°-Schräge ab s auf Gleis "von" nach Gleis "nach"
for _zs in OVR.get("zusatz_spurwechsel", []):
    _la = [seglane[x["id"]] for x in segs if x["ref"] == _zs["von"] and x["id"] in seglane]
    _lb = [seglane[x["id"]] for x in segs if x["ref"] == _zs["nach"] and x["id"] in seglane]
    if not _la or not _lb: continue
    _ya, _yb = Y(max(set(_la), key=_la.count)), Y(max(set(_lb), key=_lb.count))
    _x0 = X(_zs["s"]); _x1 = _x0 + abs(_yb - _ya) / math.tan(math.radians(60))
    svg_paths[bool(_zs.get("pax"))].append(scurve(_x0 - 8, _ya, _x1 + 8, _yb) if RU.get("r48", False) else f"M{_x0:.1f},{_ya:.1f}L{_x1:.1f},{_yb:.1f}")
PFEIL_N = set()
# Override "pfeile": Gleis läuft über das gezeichnete Ende hinaus weiter (z. B. Anschlussgleis, in OSM nicht erfasst)
for _pf in OVR.get("pfeile", []):
    _ss = [sg for sg in segs if sg["way"] == _pf["way"] and sg["flat"] and sg["id"] in seglane]
    if not _ss: continue
    _lk = _pf.get("seite", "links") == "links"
    _sg = min(_ss, key=lambda x: x["s0"]) if _lk else max(_ss, key=lambda x: x["s1"])
    _y = Y(seglane[_sg["id"]]); _L = _pf.get("laenge", 50)
    _x0 = _xpos_sg(_sg["nodes"][0], _sg["s0"], _sg) if _lk else _xpos_sg(_sg["nodes"][-1], _sg["s1"], _sg)
    # Anfang des geraden Teils auf der Ebene (nach der S-Kurve vom Abzweig), aus der gezeichneten Linie
    _xs = [float(a) for d_ in (d for i_, d in DBG if i_ == _sg["id"]) for a, b in re.findall(r"(-?[\d.]+),(-?[\d.]+)", d_) if abs(float(b) - _y) < 0.6]
    if _xs: _x0 = min(_xs) if _lk else max(_xs)
    _x1 = _x0 - _L if _lk else _x0 + _L
    svg_paths[_sg["pax"]].append(f"M{_x0:.1f},{_y:.1f}H{_x1:.1f}")
    arrows.append((_x1, _y, -1 if _lk else 1)); PFEIL_N.add(_sg["nodes"][0] if _lk else _sg["nodes"][-1])

# Prellböcke
deg = collections.Counter()
for sg in segs: deg[sg["nodes"][0]] += 1; deg[sg["nodes"][-1]] += 1
cutn = {sg["nodes"][0] for sg in segs if sg["cut0"]} | {sg["nodes"][-1] for sg in segs if sg["cut1"]}
stops = [n for n, k in deg.items() if k == 1 and n not in cutn and use[n] == 1 and n not in CONT38 and n not in _done38 and n not in PFEIL_N]   # Gleisende mit Abgang in weggelassene Anlage: kein Prellbock
# REGELN 1.13/3.6 (25.12.2026, Pin r20m, Biel Mett – Rangierbahnhof): geht das Gleis hinter dem Rand der Bahnhofdaten in eine Anlage
# weiter, die der Plan nicht zeigt (region_vorbereiten: anschluss «weiter»), steht dort ein Pfeil statt eines Prellbocks. Ist das
# Stück kürzer als die Pfeilspitze, zeigt der Pfeil von der Weiche schräg auf seine Seite.
PFEIL_WEITER = []
for n in [n_ for n_ in stops if ntag.get(n_, {}).get("anschluss") == "weiter" and n_ in home and n_ in SD]:
    _sg = next((sg for sg in segs if n in (sg["nodes"][0], sg["nodes"][-1])), None)
    if _sg is None: continue
    _m = _sg["nodes"][-1] if _sg["nodes"][0] == n else _sg["nodes"][0]
    _dr = 1 if SD[n][0] > SD[_m][0] else -1; _x, _yy = xpos(n, SD[n][0]), ypos(n)
    _z = dict(way=int(_sg["way"]), knoten=n, ll=list(LL[n]) if n in LL else None)
    stops.remove(n)
    if abs(_x - xpos(_m, SD[_m][0])) >= 12 or abs(_yy - ypos(_m)) > 2:
        arrows.append((_x, _yy, _dr)); PFEIL_WEITER.append(arrows[-1]); PFEIL_ZIEL.append((_x, _yy, 0.0 if _dr > 0 else math.pi, _z)); continue
    _up = -1 if SD[n][1] > SD[_m][1] else 1; _x = xpos(_m, SD[_m][0]) if _m in home else _x
    _ex, _ey = _x + _dr * 11, _yy + _up * 19
    _dd = f"M{_x:.1f},{_yy:.1f}L{_ex:.1f},{_ey:.1f}"; svg_paths[False].append(_dd); D_ID.append(({"data-w": int(_sg["way"])}, _dd))
    STUBS.append((_ex, _ey, math.atan2(_ey - _yy, _ex - _x))); PFEIL_ZIEL.append((_ex, _ey, STUBS[-1][2], _z))
# Pfeil «läuft weiter» (E2) nicht direkt auf die Weiche setzen, wo der gezeichnete Ast abbiegt (Neuchâtel 25.10.:
# «Pfeil auf Gleis drauf»): kurzer gerader Stummel über die Weiche hinaus, Pfeil an dessen Ende
_PST = CFG.get("pfeil_stummel_px", 14)
for n_, dr_ in CONT38.items():
    _xa, _ya = xpos(n_, SD[n_][0]), ypos(n_)
    if _PST: svg_paths[False].append(f"M{_xa:.1f},{_ya:.1f}L{_xa + dr_ * _PST:.1f},{_ya:.1f}")
    arrows.append((_xa + dr_ * _PST, _ya, dr_))
    PFEIL_ZIEL.append((_xa + dr_ * _PST, _ya, 0.0 if dr_ > 0 else math.pi, dict(way=None, knoten=n_, ll=list(LL[n_]) if n_ in LL else None)))
dots = [(xpos(n, SD[n][0]), ypos(n), any(sg["pax"] for sg in segs if n in sg["nodes"]),
         any(sg.get("schmal") for sg in segs if n in sg["nodes"])) for n in stops]     # 4.: Meterspur -> Prellbock braun (4.11.2026)
dots += R38_DOTS

_pl_s = [x for pl in OVR.get("platforms", []) if "s" in pl for x in pl["s"]] or \
        [project(xy(g))[0] for e in PLAT for g in e["geometry"]]
S_PERRON = float(np.mean(_pl_s)) if _pl_s else (CFG["s_min"] + CFG["s_max"]) / 2
# Gleisnummern (Personenverkehr: kleine Nummern)
labels = {}
LABELS2 = []            # K0e: (Nummer, Ebene, s0, s1, s0/s1 der Hauptnummer der Kette)
for c in C:
    if c.get("ohne_nummer"): continue
    refs = [sg["ref"] for sg in c["segs"] if sg["ref"] and sg["ref"].isdigit() and int(sg["ref"]) < 30
            and (sg["pax"] or sg["ref"] in OVR.get("nummern", [])) and sg["ref"] not in OVR.get("nummern_weg", [])]      # "nummern": auch Nebengleise beschriften; "nummern_weg": Nummer weglassen (Kerzers 16, 15.10.)
    if not refs: continue
    r = collections.Counter(refs).most_common(1)[0][0]
    # Nummer, die im Perronbereich gilt, hat Vorrang (Dulliken: 2/3 statt 12/13 der Streckengleise)
    _at = [sg["ref"] for sg in c["segs"] if sg["ref"] in refs and sg["s0"] <= S_PERRON <= sg["s1"]]
    if _at: r = _at[0]
    segs_r = [sg for sg in c["segs"] if sg["ref"] == r]
    a = min(x["s0"] for x in segs_r); b = max(x["s1"] for x in segs_r)
    if r not in labels or (b - a) > labels[r][3]:
        labels[r] = (c["lane"], a, b, b - a)
    # K0e (24.11.2026, HB SZU Gl. 21/22): weitere Nummern derselben Kette (Gl. 1 + 21 sind eine Kette) als Kandidaten –
    # gezeichnet nur, wenn ein eigener Perron neben diesem Teil liegt (Prüfung beim Zeichnen, REGELN 1.29). Dulliken 12/13
    # (Streckengleis ohne Perron) bleibt ohne Nummer.
    if CFG.get("nummer_je_perron", True):
        for r2 in sorted(set(refs) - {r}):
            _s2 = [sg for sg in c["segs"] if sg["ref"] == r2]
            LABELS2.append((r2, c["lane"], min(x["s0"] for x in _s2), max(x["s1"] for x in _s2), a, b))
# Perrongleis, das am Planrand die Ebene wechselt (Randzone), behält seine Nummer (RG4 27.12.2026, Hendschiken Gl. 2, REGELN 1.20)
for r_ in RANDZONE:
    g_ = r_.get("sg")
    if g_ is not None and g_["ref"] and g_["ref"].isdigit() and int(g_["ref"]) < 30 and g_["pax"] and g_["ref"] not in labels and g_["ref"] not in OVR.get("nummern_weg", []):
        labels[g_["ref"]] = (r_["nach"], g_["s0"], g_["s1"], g_["s1"] - g_["s0"])
# gemeinsame x-Position im Perronbereich
pax_mid = np.median([(v[1] + v[2]) / 2 for v in labels.values()]) if labels else S_PERRON   # Halte ohne Gleisnummern: Titel unter den Perrons


def _rund(pts, r=7.0):
    """Polylinie mit gerundeten Ecken (quadratische Bézier), wie die übrigen Weichenübergänge"""
    pts = [p for i, p in enumerate(pts) if i == 0 or math.dist(p, pts[i - 1]) > 0.1]
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(1, len(pts) - 1):
        (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[i + 1]
        l1, l2 = math.dist(pts[i - 1], pts[i]), math.dist(pts[i], pts[i + 1])
        rr = min(r, l1 / 2, l2 / 2)
        p_ = (bx + (ax - bx) * rr / l1, by + (ay - by) * rr / l1); q_ = (bx + (cx - bx) * rr / l2, by + (cy - by) * rr / l2)
        d += f"L{p_[0]:.1f},{p_[1]:.1f}Q{bx:.1f},{by:.1f} {q_[0]:.1f},{q_[1]:.1f}"
    return d + f"L{pts[-1][0]:.1f},{pts[-1][1]:.1f}"
# Regel 47 (Olten 14.10.: "Pfeile sind doch ein Spurwechsel 11 12"): verbindet ein weggelassener Way zwei gezeichnete Gleise,
# wird er als Spurwechsel gezeichnet statt als zwei Pfeile
if RU.get("r47", True):
    for _eid, _l in R38_ST.items():
        if len(_l) != 2: continue
        (na_, da_, sa_), (nb_, db_, sb_) = _l
        xa_, ya_, xb_, yb_ = xpos(na_, SD[na_][0]), ypos(na_), xpos(nb_, SD[nb_][0]), ypos(nb_)
        if abs(ya_ - yb_) < 3 or abs(ya_ - yb_) > 2.5 * CFG["lane_px"] or abs(xa_ - xb_) > 200: continue
        if xa_ > xb_: xa_, ya_, xb_, yb_ = xb_, yb_, xa_, ya_
        dx_ = abs(yb_ - ya_) / math.tan(math.radians(60)); xm_ = (xa_ + xb_) / 2
        if xb_ - xa_ < dx_ + 8: continue
        for d_ in (da_, db_):
            if d_ in svg_paths[False]: svg_paths[False].remove(d_)
        STUBS = [t_ for t_ in STUBS if t_ not in (sa_, sb_)]; dots = [t_ for t_ in dots if t_ not in (sa_, sb_)]
        _d47 = _rund([(xa_, ya_), (xm_ - dx_ / 2, ya_), (xm_ + dx_ / 2, yb_), (xb_, yb_)])
        if _eid in OVR.get("r47_pax", []): svg_paths[True].append(_d47)      # Spurwechsel zwischen Hauptgleisen, in OSM siding (Neuchâtel 19.10.)
        else: svg_paths[False].append(_d47)
        R47_P.append((_d47, na_, nb_, _eid))

# Override "kreuzung" (Keilbahnhof mit Kreuzung, Kerzers): zwei Strecken kreuzen ausserhalb der Perrongruppen.
# a: Way, der links an ein Gleis anschliesst und nach der Kreuzung unten rechts weiterläuft (z. B. 220 nach Bern)
# b: Way, der von unten links kommt und nach der Kreuzung rechts an ein Gleis anschliesst (z. B. 251 von Murten)
# DKW-Zeichengrösse (Standard, 14.10.): Die Bogenfahrwege einer Doppelkreuzungsweiche als zwei Klammern in den stumpfen
# Winkeln, parallel im Abstand OFF neben den Gleisen und tangential ausgerundet (Kontrollpunkt im Schnitt der Parallelen).
# Hauptgleis: Armlänge 12 px, Abstand 3 px, Strich 2.2, hellgrün. Nebengleis: 9 px, 2.2 px, Strich 1.4, grau.
DKW_STD = {True: dict(L=12.0, OFF=3.0, W=2.2), False: dict(L=9.0, OFF=2.2, W=1.4)}
DKW_MS = False           # Kreuzungsweiche nur aus Meterspurgleisen im gemischten Bahnhof: braun wie ihre Gleise (REGELN 2.4)
DKW_FILLET = []          # Ausrundungen der DKW: unter den grünen Gleisen einfügen (schwarz hinter grün)
def _alle_pax(n):
    """Ausrundung einer DKW grün nur, wenn alle Gleise am Knoten Personengleise sind (sonst Nebengleis-Fahrweg, schwarz)"""
    xs_ = [x for x in segs if n in (x["nodes"][0], x["nodes"][-1])]
    return bool(xs_) and all(x["pax"] for x in xs_)
def _dkw_klammer(c0, a_, b_, hp, rp=None, sk=1.0):
    a_, b_ = np.array(a_, float), np.array(b_, float)
    a_ = a_ / np.linalg.norm(a_); b_ = b_ / np.linalg.norm(b_)
    bis = a_ + b_; bis = bis / (np.linalg.norm(bis) or 1)
    st = DKW_STD[bool(hp)]; _c = MS_BRAUN if DKW_MS else green if hp else black
    _cf = MS_BRAUN if DKW_MS else green if (hp if rp is None else rp) else black
    if sk < 1.0: st = dict(st, L=st["L"] * sk, OFF=st["OFF"] * max(sk, 0.6))
    half = math.acos(max(-1.0, min(1.0, float(a_ @ b_)))) / 2
    p0 = c0 + a_ * st["L"] + _perp(a_, bis) * st["OFF"]
    p1 = c0 + b_ * st["L"] + _perp(b_, bis) * st["OFF"]
    cq = c0 + bis * st["OFF"] / max(math.sin(half), 0.2)
    # Standard 14.10. (Blaupause E9): dazu eine kleine Ausrundung direkt auf den Gleisen, 10 % der Schrägen einer Weiche
    t_ = 0.10 * CFG["lane_px"] / math.sin(math.radians(60))
    f0 = c0 + a_ * t_; f1 = c0 + b_ * t_
    DKW_FILLET.append(f'<path d="M{f0[0]:.1f},{f0[1]:.1f}Q{c0[0]:.1f},{c0[1]:.1f} {f1[0]:.1f},{f1[1]:.1f}" fill="none" '
            f'stroke="{_cf}" stroke-width="{3.6 if (hp if rp is None else rp) else 1.6}" stroke-linecap="round"/>')
    return (f'<path d="M{p0[0]:.1f},{p0[1]:.1f}Q{cq[0]:.1f},{cq[1]:.1f} {p1[0]:.1f},{p1[1]:.1f}" fill="none" '
            f'stroke="{_c}" stroke-opacity="0.55" stroke-width="{st["W"]}" stroke-linecap="round"/>')
def _perp(u, toward):
    """Normale zu u, auf die Seite von 'toward'"""
    n_ = np.array([-u[1], u[0]])
    return n_ if n_ @ toward > 0 else -n_
KX_EXITS = []
KX_WAYS = set()
_kx = OVR.get("kreuzung")
if _kx and not ARGS.bare:
    _A = [sg for sg in segs if sg["way"] == _kx["a"]["way"]]; _B = [sg for sg in segs if sg["way"] == _kx["b"]["way"]]
    if _A and _B:
        _ids = {sg["id"] for sg in _A + _B}
        _kw = {_kx[k]["way"] for k in ("a", "b", "c", "d") if k in _kx}; KX_WAYS = _kw
        for w_, d_, st_ in STUB_SRC:                 # seitliche Stummel dieser Ways entfallen (sie werden schematisch gezeichnet)
            if w_ in _kw:
                if d_ in svg_paths[False]: svg_paths[False].remove(d_)
                if st_ in STUBS: STUBS.remove(st_)
        _drop = {d_ for i_, d_ in DBG if i_ in _ids}
        for k_ in (True, False): svg_paths[k_] = [d_ for d_ in svg_paths[k_] if d_ not in _drop]
        DBG[:] = [(i_, d_) for i_, d_ in DBG if i_ not in _ids]
        sa = min(_A, key=lambda x: x["s0"]); sb = max(_B, key=lambda x: x["s1"])
        xa, ya = xpos(sa["nodes"][0], sa["s0"]), ypos(sa["nodes"][0])
        xb, yb = xpos(sb["nodes"][-1], sb["s1"]), ypos(sb["nodes"][-1])
        t60 = math.tan(math.radians(60)); lp = CFG["lane_px"]
        ycx = max(ya, yb) + lp * _kx.get("tiefe", 1.5); yband = ycx + lp
        xcx = (xa + xb) / 2
        _xx = [float(a) for d_ in svg_paths[True] for a in re.findall(r"[MLHQ ](-?[\d.]+)(?=[,HMLQ ]|$)", d_)]
        xL, xR = (min(_xx), max(_xx)) if _xx else (CFG["margin_x"], W - CFG["margin_x"])
        r_ = 6
        # a: waagrecht ab Gleis, 60° hinunter durch die Kreuzung bis aufs untere Band, waagrecht an den rechten Rand
        a0 = xcx - (ycx - ya) / t60; a1 = xcx + (yband - ycx) / t60
        da = f"M{xa:.1f},{ya:.1f}H{a0:.1f}L{a1:.1f},{yband:.1f}H{xR:.1f}"
        # b: vom linken Rand auf dem unteren Band, 60° hinauf durch die Kreuzung bis aufs Gleis
        b0 = xcx - (yband - ycx) / t60; b1 = xcx + (ycx - yb) / t60
        db = f"M{xL:.1f},{yband:.1f}H{b0:.1f}L{b1:.1f},{yb:.1f}H{xb:.1f}"
        svg_paths[True] += [da, db]; DBG += [(x["id"], da) for x in _A] + [(x["id"], db) for x in _B]
        # c: Verbindung vom unteren Band links hinauf an den Anfang von a (Kerzers 258: Murten -> Gl. 4-6)
        # d: Verbindung vom Ende von b hinunter aufs untere Band rechts (Kerzers 259: Gl. 1-3 -> Bern)
        for _k, _up in (("c", True), ("d", False)):
            if _k not in _kx: continue
            _ss = [sg for sg in segs if sg["way"] == _kx[_k]["way"]]
            _drop = {d_ for i_, d_ in DBG if i_ in {x["id"] for x in _ss}}
            for k_ in (True, False): svg_paths[k_] = [d_ for d_ in svg_paths[k_] if d_ not in _drop]
            DBG[:] = [(i_, d_) for i_, d_ in DBG if i_ not in {x["id"] for x in _ss}]
            if _up: dc = f"M{xa - (yband - ya) / t60 - lp * 0.6:.1f},{yband:.1f}L{xa - lp * 0.6:.1f},{ya:.1f}H{xa:.1f}"
            else:   dc = f"M{xb:.1f},{yb:.1f}H{xb + lp * 0.6:.1f}L{xb + lp * 0.6 + (yband - yb) / t60:.1f},{yband:.1f}"
            _pax_c = any(x["pax"] for x in _ss)
            svg_paths[_pax_c].append(dc)
            DBG += [(x["id"], dc) for x in _ss]
        KX_EXITS = [(xR, yband, _kx["a"].get("ref"), "start", _kx["a"].get("ort")),
                    (xL, yband, _kx["b"].get("ref"), "end", _kx["b"].get("ort"))]
        H = max(H, yband + 120)

# Override "x_kreuzung": zwei Ways, die sich kreuzen (Kerzers 220 x 251), als gerade 60°-Schrägen durch einen
# gemeinsamen Kreuzungspunkt zeichnen (statt S-Kurven mit Zwischengeraden)
_xk = OVR.get("x_kreuzung")
if _xk:
    _ends = []
    for _w in _xk["ways"]:
        _ss = sorted([sg for sg in segs if sg["way"] == _w], key=lambda x: x["s0"])
        if not _ss: continue
        n0, n1 = _ss[0]["nodes"][0], _ss[-1]["nodes"][-1]
        _ends.append((_ss, xpos(n0, _ss[0]["s0"]), ypos(n0), xpos(n1, _ss[-1]["s1"]), ypos(n1)))
    if len(_ends) == 2:
        t60 = math.tan(math.radians(60))
        (_, ax0, ay0, ax1, ay1), (_, bx0, by0, bx1, by1) = _ends
        lo = max(min(ay0, ay1), min(by0, by1)); hi = min(max(ay0, ay1), max(by0, by1)); yc = (lo + hi) / 2
        xlo = max(e[1] + abs(yc - e[2]) / t60 for e in _ends); xhi = min(e[3] - abs(e[4] - yc) / t60 for e in _ends)
        xc = (xlo + xhi) / 2
        for _ss, x0, y0, x1, y1 in _ends:
            _ids = {x["id"] for x in _ss}
            _drop = {d_ for i_, d_ in DBG if i_ in _ids}
            for k_ in (True, False): svg_paths[k_] = [d_ for d_ in svg_paths[k_] if d_ not in _drop]
            DBG[:] = [(i_, d_) for i_, d_ in DBG if i_ not in _ids]
            d_ = _rund([(x0, y0), (xc - abs(yc - y0) / t60, y0), (xc + abs(y1 - yc) / t60, y1), (x1, y1)])
            svg_paths[any(x["pax"] for x in _ss)].append(d_); DBG += [(i, d_) for i in _ids]
        KX_WAYS = set(_xk["ways"]) | set(_xk.get("extra", []))
        if ARGS.dbg: print("XK", round(xlo), round(xhi), round(yc))

# Override "direkt": Way als gerade 60°-Schräge zwischen seinen beiden Endknoten zeichnen (Zofingen West: Gleis von
# der Suhrer Linie über 2 und 3 hinunter zum Weichenknoten bei Gleis 4)
DKW_EXTRA = []
if OVR.get("direkt"):
    t60 = math.tan(math.radians(60))
    for _w in OVR["direkt"]:
        _ss = sorted([sg for sg in segs if sg["way"] == _w], key=lambda x: x["s0"])
        if not _ss: continue
        _ids = {x["id"] for x in _ss}
        _e = [(xpos(n, SD[n][0]), ypos(n)) for n in (_ss[0]["nodes"][0], _ss[-1]["nodes"][-1])]
        (x0, y0), (x1, y1) = sorted(_e)
        _drop = {d_ for i_, d_ in DBG if i_ in _ids}
        for k_ in (True, False): svg_paths[k_] = [d_ for d_ in svg_paths[k_] if d_ not in _drop]
        DBG[:] = [(i_, d_) for i_, d_ in DBG if i_ not in _ids]
        xm = max(x0, x1 - abs(y1 - y0) / t60)
        # Kreuzungsknoten (DKW) auf dem Weg: Schräge durch den ersten solchen Knoten legen, dort DKW-Symbol zeichnen
        _outer = {_ss[0]["nodes"][0], _ss[-1]["nodes"][-1]}
        _cand = [n for x in _ss for n in x["nodes"] if n not in _outer]
        _mid = [n for n in dict.fromkeys(_cand) if any(n in o["nodes"] for o in segs if o["way"] != _w and o["flat"])]
        _mid.sort(key=lambda n: ypos(n))
        _sg_ = 1 if (x1 - x0) * (y1 - y0) > 0 else -1
        if _mid:
            nk = _mid[0]; xk, yk = xpos(nk, SD[nk][0]), ypos(nk)
            xm = xk - abs(yk - y0) / t60; xb = xk + abs(y1 - yk) / t60
            if ARGS.dbg: print("DIREKT", _w, "Versatz Fuss px", round(xb - x1, 1))
            x1 = xb
            for nn in dict.fromkeys(_mid):
                if ntag.get(nn, {}).get("railway:switch") != "double_slip" and not OVR.get("direkt_alle_dkw"): continue   # nur echte DKW
                yy = ypos(nn); xx = xm + abs(yy - y0) / t60
                c0 = np.array([xx, yy]); _hp_ = any(o["pax"] for o in segs if nn in (o["nodes"][0], o["nodes"][-1])) or any(x["pax"] for x in _ss)
                for a_, b_ in (((-1, 0), (0.5, 0.866 * _sg_)), ((1, 0), (-0.5, -0.866 * _sg_))):
                    DKW_EXTRA.append(_dkw_klammer(c0, a_, b_, _hp_, _alle_pax(nn)))
        d_ = _rund([(x0, y0), (xm, y0), (x1, y1), (x1 + 8, y1)])
        svg_paths[any(x["pax"] for x in _ss)].append(d_); DBG += [(i, d_) for i in _ids]
        KX_WAYS = set(KX_WAYS) | {_w}

# Override "stummel_versatz": {"<way>": meter} - kurzes Nebengleis an einer Weichenhäufung weiter hinten abzweigen
# lassen (Aarburg Süd: Stummel lag direkt neben der Schrägen nach Rothrist)
for _w, _dm in OVR.get("stummel_versatz", {}).items():
    _ss = [sg for sg in segs if sg["way"] == int(_w)]
    if not _ss: continue
    _ids = {x["id"] for x in _ss}
    _drop = {d_ for i_, d_ in DBG if i_ in _ids}
    for k_ in (True, False): svg_paths[k_] = [d_ for d_ in svg_paths[k_] if d_ not in _drop]
    DBG[:] = [(i_, d_) for i_, d_ in DBG if i_ not in _ids]
    _ends = [n for x in _ss for n in (x["nodes"][0], x["nodes"][-1])]
    _sw = max(_ends, key=lambda n: sum(1 for x in segs if n in (x["nodes"][0], x["nodes"][-1])))   # Weichenknoten
    _fr = [n for n in _ends if n != _sw][0]
    _x0 = X(SD[_sw][0] + _dm); _y0 = ypos(_sw); _dy = ypos(_fr) - _y0 or CFG["lane_px"]
    _x1 = _x0 + abs(_dy) / math.tan(math.radians(60))
    d_ = _rund([(_x0 - 8, _y0), (_x0, _y0), (_x1, _y0 + _dy), (_x1 + 25, _y0 + _dy)])   # ausgerundet (Hinweis Aarburg)
    svg_paths[False].append(d_); DBG += [(i, d_) for i in _ids]; KX_WAYS = set(KX_WAYS) | {int(_w)}

# Override "abzweig_diagonale": Gleis zweigt direkt aus einer Schrägen ab (dort, wo die Schräge seine Ebene kreuzt),
# statt aus dem Gleis am Ende der Schrägen (Kerzers: 2 und 3 auf derselben 60°-Linie)
for _ad in OVR.get("abzweig_diagonale", []):
    _dg = [d_ for i_, d_ in DBG if any(sg["id"] == i_ and sg["way"] == _ad["diag_way"] for sg in segs)]
    _gs = [sg for sg in segs if sg["way"] == _ad["way"] and sg["id"] in seglane]
    if not _dg or not _gs: continue
    _nums = [tuple(map(float, p)) for p in re.findall(r"(-?[\d.]+),(-?[\d.]+)", _dg[0])]
    _g = min(_gs, key=lambda x: x["s0"]); yg = Y(seglane[_g["id"]])
    xc = None
    for (xa, ya), (xb, yb) in zip(_nums, _nums[1:]):
        if min(ya, yb) < yg < max(ya, yb) and abs(yb - ya) > 1:
            xc = xa + (xb - xa) * (yg - ya) / (yb - ya); break
    if xc is None: continue
    for k_ in (True, False):
        for j_, d_ in enumerate(svg_paths[k_]):
            if (_g["id"], d_) in DBG:
                m_ = re.search(r"M(-?[\d.]+),%s(H-?[\d.]+.*)$" % re.escape(f"{yg:.1f}"), d_)
                if m_:
                    nd_ = f"M{xc:.1f},{yg:.1f}" + m_.group(2)
                    svg_paths[k_][j_] = nd_; DBG[DBG.index((_g["id"], d_))] = (_g["id"], nd_)
    KX_WAYS = set(KX_WAYS) | {_ad["way"]}

# Override "kuerzen": {"<way>": x_px} - Nebengleis, das seitlich aus dem Plan läuft, schon bei x enden lassen
# (Pfeil dort), damit es nicht bis an den Planrand gezogen wird (Safenwil 13/14)
for _w, _xc in OVR.get("kuerzen", {}).items():
    _ids = {sg["id"] for sg in segs if sg["way"] == int(_w)}
    if not _ids: continue
    for i_, (sid, d_) in enumerate(list(DBG)):
        if sid not in _ids: continue
        nd_ = re.sub(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", lambda m_: (f"M{max(float(m_.group(1)), _xc):.1f},{m_.group(2)}H{m_.group(3)}"
                     if float(m_.group(3)) > _xc else ""), d_)
        for k_ in (True, False):
            if d_ in svg_paths[k_]: svg_paths[k_][svg_paths[k_].index(d_)] = nd_
        DBG[i_] = (sid, nd_)
    for w_, d_, st_ in STUB_SRC:
        if w_ == int(_w):
            if d_ in svg_paths[False]: svg_paths[False].remove(d_)
            if st_ in STUBS: STUBS.remove(st_)
            _y0 = float(re.findall(r"(-?[\d.]+)", d_)[1]); _dx = -1 if st_[0] < _xc else 1
            ex_, ey_ = _xc + _dx * 6.5, _y0 + (st_[1] - _y0) / max(abs(st_[1] - _y0), 1) * 11.3
            svg_paths[False].append(f"M{_xc:.1f},{_y0:.1f}L{ex_:.1f},{ey_:.1f}"); STUBS.append((ex_, ey_, math.atan2(ey_ - _y0, ex_ - _xc)))

# Regel 44 (DKW-Standard, D. Eckenstein 14.10.): An einer Doppelkreuzungsweiche läuft die kreuzende Schräge als eine
# gerade 60°-Linie durch den Knoten (keine kurze Gerade auf dem gekreuzten Gleis, sonst sieht es aus wie zwei Weichen).
# Ausgerundet wird erst dort, wo die Schräge auf ihre Gleise oben und unten trifft.
R44_DKW = {}
if RU.get("r44", False):
    _t60 = math.tan(math.radians(60))
    _segd = {x["id"]: x for x in segs}
    for n, t in ntag.items():
        if t.get("railway:switch") != "double_slip" or n not in home or n not in SD: continue
        _dg = [x for x in segs if not x["flat"] and n in (x["nodes"][0], x["nodes"][-1]) and x["id"] in dict(DBG)]
        if len(_dg) != 2: continue
        xn, yn = xpos(n, SD[n][0]), ypos(n)
        ends = []
        for x in _dg:
            o = x["nodes"][-1] if x["nodes"][0] == n else x["nodes"][0]
            ends.append((xpos(o, SD[o][0]), ypos(o), x))
        ends.sort()
        (xa, ya, A), (xb, yb, B) = ends
        if any(len(x.get("group") or []) > 1 for x in (A, B)): continue     # Teil einer längeren Weichenstrasse: nicht anfassen
        if not (xa < xn < xb) or (ya - yn) * (yb - yn) >= 0 or abs(ya - yn) < 3 or abs(yb - yn) < 3: continue
        # nur, wenn die beiden Schrägen eigene Pfade haben (nicht Teil einer längeren Weichenstrasse)
        _pa = [d_ for i_, d_ in DBG if i_ == A["id"]]; _pb = [d_ for i_, d_ in DBG if i_ == B["id"]]
        if not _pa or not _pb or any(i_ not in (A["id"], B["id"]) for i_, d_ in DBG if d_ in _pa + _pb): continue
        xa2 = xn - abs(yn - ya) / _t60; xb2 = xn + abs(yb - yn) / _t60
        xa0 = xa if 0 <= xa2 - xa < 25 else xa2 - 7; xb0 = xb if 0 <= xb - xb2 < 25 else xb2 + 7
        # Schwanz nur, wo die Schräge in ein Gleis einmündet (nicht, wenn sie als Schräge weiterläuft)
        _oa = A["nodes"][-1] if A["nodes"][0] == n else A["nodes"][0]; _ob = B["nodes"][-1] if B["nodes"][0] == n else B["nodes"][0]
        _flat_at_ = lambda m_: (any(x["flat"] and m_ in (x["nodes"][0], x["nodes"][-1]) for x in segs)
                                and not any(not x["flat"] and x["id"] not in (A["id"], B["id"]) and m_ in (x["nodes"][0], x["nodes"][-1]) for x in segs))
        _ta = 7 if _flat_at_(_oa) else 0.01; _tb = 7 if _flat_at_(_ob) else 0.01
        if ARGS.dbg: print("R44a", n, round(xa), round(xa2), round(xb), round(xb2))
        d_ = _rund([(min(xa0, xa2 - _ta), ya), (xa2, ya), (xb2, yb), (max(xb0, xb2 + _tb), yb)])
        _k = A["pax"] or B["pax"]
        for k_ in (True, False): svg_paths[k_] = [q for q in svg_paths[k_] if q not in _pa + _pb]
        if A["pax"] == B["pax"]:
            svg_paths[_k].append(d_)
        else:   # gemischt: Personen-Teil grün, Rest schwarz (selbe Linie)
            svg_paths[A["pax"]].append(_rund([(min(xa0, xa2 - _ta), ya), (xa2, ya), (xn, yn)]))
            svg_paths[B["pax"]].append(_rund([(xn, yn), (xb2, yb), (max(xb0, xb2 + _tb), yb)]))
        DBG[:] = [(i_, q) for i_, q in DBG if i_ not in (A["id"], B["id"])] + [(A["id"], d_), (B["id"], d_)]
        KX_WAYS = set(KX_WAYS) | {A["way"], B["way"]}      # eigene Zeichnung, Prüfung B/C dort aussetzen
        R44_DKW[n] = (np.sign(ya - yn), np.sign(yb - yn), A["pax"] or B["pax"] or any(o["pax"] for o in segs if n in (o["nodes"][0], o["nodes"][-1]) and o["flat"]))
        if ARGS.dbg: print("R44", n, round(xn), round(yn), round(xa2), round(xb2))

# Regel 45 (DKW-Standard für Weichenstrassen, Hinweise Thun/Rothrist 14.10.): Läuft eine Kette von Schrägen über mehrere
# Ebenen durch eine oder mehrere DKW, wird die ganze Kette eine gerade 60°-Linie durch die mittlere DKW. Die DKW-Symbole
# sitzen dort, wo die Linie die Ebene der DKW schneidet. Keine kurzen Geraden mehr auf den gekreuzten Gleisen.
R45_DKW = {}
R45_NEU = {}        # Linie der Kette -> ihre Teilstücke je Farbe
R45_ENDE = {}       # DKW am Kettenende mit Streckenabgang dahinter -> (x, y, sx, sy): Abgang läuft auf der Geraden weiter (S2)
_GABEL = []
ALS_DKW = {int(n) for n in OVR.get("als_dkw", [])}   # Override: Knoten wie DKW zeichnen (Rothrist: zwei Weichen = DKW nach Ortskenntnis)
if RU.get("r45", True):
    _t60_ = math.tan(math.radians(60))
    _isdkw = lambda n: (ntag.get(n, {}).get("railway:switch") == "double_slip" or n in ALS_DKW) and n in home and n in SD
    _G = {}
    for sg in segs:
        g = sg.get("group") or ([sg] if not sg["flat"] else None)
        if sg["flat"] or not g: continue
        _G[id(g)] = g
    _ch = lambda g: [g[0]["nodes"][0]] + [x["nodes"][-1] for x in g]
    _start = collections.defaultdict(list)
    for g in _G.values(): _start[_ch(g)[0]].append(g)
    _r45w = {int(n) for n in OVR.get("r45_weiter", [])}     # Kette auch durch diese Weichen gerade weiterziehen (Thun Gl. 5)
    if CFG.get("dkw_auto", False):      # V3 (Schritt E): Schräge läuft auch durch Mittelstück/Durchschneidung gerade weiter
        _r45w |= {n for n, t in ntag.items() if t.get("railway") == "railway_crossing" and n in home and n in SD}
    _ends_at_dkw = {_ch(g)[-1] for g in _G.values() if _isdkw(_ch(g)[-1])}
    _ketten = []
    for g in _G.values():
        c0 = _ch(g)[0]
        if c0 in _ends_at_dkw and _start.get(c0) and any(_ch(h)[-1] == c0 for h in _G.values()): continue   # nicht Anfang einer Kette
        kette = list(g); cur = g
        while True:
            e_ = _ch(cur)[-1]
            if not (_isdkw(e_) or e_ in _r45w): break
            dy0 = ypos(_ch(cur)[-1]) - ypos(_ch(cur)[0])
            nx_ = [h for h in _start.get(e_, []) if h is not cur and (ypos(_ch(h)[-1]) - ypos(_ch(h)[0])) * dy0 > 0]
            if not nx_: break
            cur = nx_[0]; kette += list(cur)
        _ketten.append(kette)
    _ketten.sort(key=lambda g: -sum(1 for x in g if _isdkw(x["nodes"][-1])))   # Ketten mit echten DKW zuerst
    _R45X = {}
    # REGELN 2.4 (26.12.2026, Biel Gl. 3/4 Ost): zwei Ketten mit gegenläufiger Schräge kreuzen sich dort, wo sie es in OSM tun. Stünden ihre
    # Weichen auf einem gemeinsamen Gleis in falscher Reihenfolge, richtet sich die Kette nach einer anderen ihrer DKW aus.
    def _ketten_lage(ch_, K_=None):
        """{Knoten: x} einer Kette auf ihrer Geraden, ausgerichtet an K_ (sonst wie unten an der mittleren DKW)."""
        if ch_[0] not in SD or ch_[-1] not in SD or any(n_ not in home for n_ in ch_): return {}
        dk_ = [n_ for n_ in ch_[1:-1] if _isdkw(n_) or n_ in _r45w]
        if not dk_: return {}
        e_ = sorted((ch_[0], ch_[-1]), key=lambda n_: xpos(n_, SD[n_][0])); y0_, y1_ = ypos(e_[0]), ypos(e_[1])
        if abs(y1_ - y0_) < 3: return {}
        if K_ is None: K_ = min(dk_, key=lambda n_: (n_ not in _R45X, abs(ypos(n_) - (y0_ + y1_) / 2)))
        x_ = _R45X.get(K_, xpos(K_, SD[K_][0]))
        return {n_: x_ + (ypos(n_) - ypos(K_)) / (y1_ - y0_) * abs(y1_ - y0_) / _t60_ for n_ in ch_ if n_ in SD}
    _kkn = [[h_[0]["nodes"][0]] + [x["nodes"][-1] for x in h_] for h_ in _ketten]
    def _ketten_falsch(ch_, K_):
        """Zahl der Weichen, die an K_ ausgerichtet auf ihrem Gleis auf der falschen Seite einer Weiche einer kreuzenden Kette stehen."""
        L_ = _ketten_lage(ch_, K_); f_ = 0
        for h_ in _kkn:
            if h_ is ch_ or not L_ or set(h_) & set(ch_) and h_ == ch_: continue
            for m_, xm_ in _ketten_lage(h_).items():
                if m_ in L_: continue
                f_ += sum(1 for n_, xn_ in L_.items() if abs(ypos(n_) - ypos(m_)) < 0.5 and abs(xpos(n_, SD[n_][0]) - xpos(m_, SD[m_][0])) < 80
                          and abs(SD[n_][0] - SD[m_][0]) > 10 and (SD[n_][0] - SD[m_][0]) * (xn_ - xm_) < 0 and abs(xn_ - xm_) > 4)
        return f_
    for g in _ketten:
        chain = [g[0]["nodes"][0]] + [x["nodes"][-1] for x in g]
        if os.environ.get("R45DBG"): print("K45", [x["way"] for x in g], chain, [_isdkw(n) for n in chain])
        dk = [n for n in chain[1:-1] if _isdkw(n) or n in _r45w]
        A_, B_ = chain[0], chain[-1]
        if A_ not in SD or B_ not in SD: continue
        # REGELN 2.4 (S2 Konolfingen 17.11.2026, DKW 254420784): endet die Kette an einer DKW und läuft dahinter ein
        # Streckenabgang (seitlich, Personenverkehr) weiter, liegt die DKW auf der Geraden und der Abgang setzt sie fort
        _gw = {x["way"] for x in g}
        _ende_ab = {E_ for E_ in (A_, B_) if RU.get("r45_ende_abgang", True) and (_isdkw(E_) or E_ in STUFE_FUSS) and any(
            o["pax"] and not o["flat"] and o["way"] not in _gw and ((o["nodes"][0] == E_ and o["cut1"]) or (o["nodes"][-1] == E_ and o["cut0"]))
            for o in segs)}
        if not dk and not _ende_ab: continue
        xa, ya, xb, yb = xpos(A_, SD[A_][0]), ypos(A_), xpos(B_, SD[B_][0]), ypos(B_)
        _links = A_
        if xa > xb: xa, ya, xb, yb = xb, yb, xa, ya; _links = B_
        if abs(yb - ya) < 3 or not all(min(ya, yb) + 2 < ypos(n) < max(ya, yb) - 2 for n in dk): continue
        K = min(dk, key=lambda n: (n not in _R45X, abs(ypos(n) - (ya + yb) / 2))) if dk else next(iter(_ende_ab))
        if dk and K not in _R45X and len(dk) > 1:
            _kf = {n: _ketten_falsch(chain, n) for n in dk}
            if _kf[K] > min(_kf.values()):
                _kn = min(dk, key=lambda n: (_kf[n], abs(ypos(n) - (ya + yb) / 2)))
                print(f"REGELN 2.4 Kette an DKW {_kn} statt {K} ausgerichtet: {_kf[K]} -> {_kf[_kn]} Weichen in falscher Reihenfolge"); K = _kn
        xk, yk = _R45X.get(K, xpos(K, SD[K][0])), ypos(K)
        xline = lambda y_: xk + (y_ - yk) / (yb - ya) * abs(yb - ya) / _t60_
        xa2, xb2 = xline(ya), xline(yb)
        _ids = {x["id"] for x in g}
        _drop = {d_ for i_, d_ in DBG if i_ in _ids}
        if not _drop: continue
        # REGELN 2.4 (26.12.2026, Samedan, Kreuzung 2192253546): laufen zwei Ketten durch dieselbe Kreuzung auf dasselbe Gleis, bleibt die
        # Linie der ersten stehen; vorher nahm die zweite sie ganz weg und die Gleise dahinter hatten keinen Anschluss
        _alt45 = {d_ for d_ in _drop & set(R45_TEIL) if any(j_ not in _ids for j_, q in DBG if q == d_)}
        if _alt45 and os.environ.get("R45DBG"): print("R45-GETEILT", [x["way"] for x in g])
        for k_ in (True, False): svg_paths[k_] = [q for q in svg_paths[k_] if q not in _drop or q in {t_ for d_ in _alt45 for t_ in R45_NEU.get(d_, ())}]
        # Teilstücke in ihrer eigenen Farbe (grün = Personenverkehr), Ausrundung nur an den Enden
        _ys = [ypos(n) for n in chain]
        if xpos(chain[0], SD[chain[0]][0]) > xpos(chain[-1], SD[chain[-1]][0]): pass
        _parts = []
        for i_, x in enumerate(g):
            y0_, y1_ = _ys[i_], _ys[i_ + 1]
            if _parts and _parts[-1][0] == x["pax"]: _parts[-1][1].append((xline(y1_), y1_))
            else: _parts.append([x["pax"], [(xline(y0_), y0_), (xline(y1_), y1_)]])
        _first = min(range(len(_parts)), key=lambda k: min(p_[0] for p_ in _parts[k][1]))
        _last = max(range(len(_parts)), key=lambda k: max(p_[0] for p_ in _parts[k][1]))
        _newd = []; _flw = {}
        for k_, (px_, pts_) in enumerate(_parts):
            pts_ = sorted(pts_); pts_ = [pts_[0], pts_[-1]]     # Zwischenknoten liegen auf der Geraden: nicht runden
            if k_ == _first and _links not in _ende_ab: pts_ = [(min(xa, xa2 - 7), ya)] + pts_
            if k_ == _last and ({A_, B_} - {_links}).isdisjoint(_ende_ab): pts_ = pts_ + [(max(xb, xb2 + 7), yb)]
            # REGELN 1.21: das waagrechte Endstück der Kette ist dünn, die Anbindung danach dick: der Wechsel liegt an der Weiche,
            # nicht erst am Fuss der Schräge (Bern 817895813, 24.12.2026: dicke Schräge begann an einem dünnen Gleis)
            for e_, r_ in ((0, 1), (len(g) - 1, -1)):
                if len(g) < 2 or g[e_]["pax"] or id(g[e_ + r_]) not in _neu21 or abs(_ys[e_] - _ys[e_ + 1]) > 0.5: continue
                _nw = chain[e_ + (1 if r_ == 1 else 0)]; _xw = xpos(_nw, SD[_nw][0]); _yw = ypos(_nw); _xf = xline(_yw)
                _xe = xpos(chain[e_ + (0 if r_ == 1 else 1)], SD[chain[e_ + (0 if r_ == 1 else 1)]][0])      # äusseres Ende des Endstücks
                if abs(_xw - _xf) < 14 or (_xe - _xw) * (_xw - _xf) <= 0: continue        # Weiche muss zwischen Endstück und Schräge liegen
                if _parts[_first if _xe < _xf else _last][0]: continue        # Endstück wird schon dick gezeichnet (Basel West)
                _flw[e_] = _flw[e_ + r_] = (_xw, _yw)
                if not px_ and all(abs(p_[1] - _yw) < 0.5 for p_ in pts_): pts_ = [min(pts_, key=lambda p_: abs(p_[0] - _xw) + 1e4 * (abs(p_[0] - _xf) < 0.5)), (_xw, _yw)]
                elif px_ and any(abs(p_[0] - _xf) < 0.5 and abs(p_[1] - _yw) < 0.5 for p_ in pts_): pts_ = sorted(pts_ + [(_xw, _yw)])
            dd_ = _rund(pts_); svg_paths[px_].append(dd_); _newd.append(dd_)
        d_ = " ".join(_newd); R45_NEU[d_] = _newd
        DBG[:] = [(i_, q) for i_, q in DBG if i_ not in _ids] + [(i_, d_) for i_ in _ids]
        # REGELN Kopf «ID» (T0 Kreuzungen 18.12., Montreux 2793859963): die gerade Linie läuft durch Stücke verschiedener Ways
        # (1112528290 → Kreuzung 207308647 → 97211377) – die ID-Schicht bekommt jedes Teilstück mit seinem eigenen Way (die
        # Enden auf den Gleisen dem Stück am Endknoten), statt dass die ganze Linie allen Ways gehört und einer zufällig gewinnt:
        # sonst zählte eine echte OSM-Kreuzung (railway_crossing) als Kreuzung ohne OSM-Grund. Zeichnung gleich.
        _tl = []
        for i_, x in enumerate(g):
            _q = sorted([(xline(_ys[i_]), _ys[i_]), (xline(_ys[i_ + 1]), _ys[i_ + 1])])
            for _ye in {_ys[0], _ys[-1]} if (i_ == 0 or i_ == len(g) - 1) else ():
                if (i_ == 0 and abs(_ye - _ys[0]) < 0.5) or (i_ == len(g) - 1 and abs(_ye - _ys[-1]) < 0.5):
                    _q = sorted(_q + [p_ for p_ in ((min(xa, xa2 - 7), ya), (max(xb, xb2 + 7), yb)) if abs(p_[1] - _ye) < 0.5])
            if i_ in _flw:                      # Endstück bis zur Weiche, Anbindung ab der Weiche (oben)
                _q = sorted({_flw[i_], *_q}) if x["pax"] else sorted([_flw[i_], min(_q, key=lambda p_: abs(p_[0] - _flw[i_][0]) + 1e4 * (abs(p_[0] - xline(p_[1])) < 0.5))])
            _tl.append((x["id"], "M" + "L".join(f"{u_:.1f},{v_:.1f}" for u_, v_ in _q)))
        R45_TEIL[d_] = _tl
        KX_WAYS = set(KX_WAYS) | {x["way"] for x in g}
        # Abzweige an Zwischenknoten der Kette (Weiche in der Schrägen, Thun Ost 14.10.): Ansatz auf die neue Gerade legen;
        # liegt die Weiche fast auf dem End-Gleis, wird der Abzweig dort als Gabel angesetzt
        for n in chain[1:-1]:
            if _isdkw(n) or n not in SD: continue
            x_old, y_n = xpos(n, SD[n][0]), ypos(n)
            if n in STUFE_WEG:                        # REGELN 1.4 Stufe weg: das Nebengleis endet waagrecht an der Schräge
                for i2, (j_, d0) in enumerate(DBG):
                    if j_ in _ids: continue
                    nd = re.sub(r"(?<=[MLH ])%s(?=,%s(?:$|[LQ ])|$)" % (re.escape(f"{x_old:.1f}"), re.escape(f"{y_n:.1f}")), f"{xline(y_n):.1f}", d0)
                    if nd == d0: continue
                    for k_ in (True, False): svg_paths[k_] = [nd if q == d0 else q for q in svg_paths[k_]]
                    DBG[i2] = (j_, nd)
                continue
            for o in segs:
                if o["id"] in _ids or n not in (o["nodes"][0], o["nodes"][-1]): continue
                # Weichenstrasse aus mehreren Stücken: gezeichnet ist sie unter ihrem ersten Stück (Solothurn 415, 23.12.2026)
                _og = o.get("group") or [o]
                _oid = _og[0]["id"] if n in (_og[0]["nodes"][0], _og[-1]["nodes"][-1]) else o["id"]
                for i2, (j_, d0) in enumerate(DBG):
                    if j_ != _oid: continue
                    _d0h = re.sub(r"^M(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),\2$", r"M\1,\2H\3", d0)
                    m2_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", _d0h)
                    if m2_ and abs(float(m2_[2]) - y_n) < 1.5:
                        # gerades Gleis endet an der Weiche in der Schrägen / beginnt dort: ausgerundet in die Schräge
                        # (Thun Gl. 5 "in Schräge aber auch runden", Olten "Schräge durchziehen")
                        xs_, xe_ = float(m2_[1]), float(m2_[3]); xl_ = xline(y_n); sl_ = 1 if yb > ya else -1; r_ = 6.0
                        nd = None
                        if abs(xe_ - x_old) < 1.5 and abs(xs_ - xl_) > r_ + 1:
                            dx_ = 1 if xs_ < xl_ else -1
                            nd = (f"M{xs_:.1f},{y_n:.1f}H{xl_ - dx_ * r_:.1f}Q{xl_:.1f},{y_n:.1f} "
                                  f"{xl_ + dx_ * 0.5 * r_:.1f},{y_n + dx_ * sl_ * 0.866 * r_:.1f}")
                        elif abs(xs_ - x_old) < 1.5 and abs(xe_ - xl_) > r_ + 1:
                            dx_ = 1 if xe_ > xl_ else -1
                            nd = (f"M{xl_ - dx_ * 0.5 * r_:.1f},{y_n - dx_ * sl_ * 0.866 * r_:.1f}Q{xl_:.1f},{y_n:.1f} "
                                  f"{xl_ + dx_ * r_:.1f},{y_n:.1f}H{xe_:.1f}")
                        if nd:
                            for k_ in (True, False): svg_paths[k_] = [nd if q == d0 else q for q in svg_paths[k_]]
                            DBG[i2] = (j_, nd)
                        continue
                    m_ = re.match(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)Q(-?[\d.]+),(-?[\d.]+) (-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),(-?[\d.]+)", d0)
                    if not m_: continue
                    x0, y0, h1, cx, cy, ex, ey, lx, ly = map(float, m_.groups())
                    if abs(x0 - x_old) > 1.5 or abs(y0 - y_n) > 1.5: continue
                    if math.hypot(lx - ex, ly - ey) < 0.1: continue       # keine Schräge nach dem Bogen (Solothurn 23.12.2026)
                    _gab = n in {int(v) for v in OVR.get("r45_gabel", [])}
                    yt = min((ya, yb), key=lambda v: abs(v - y_n)) if not _gab else max((ya, yb), key=lambda v: (ly - y_n) * (v - y_n))
                    if abs(yt - y_n) < 0.25 * CFG["lane_px"] or _gab:
                        # Gabel am Ende der Schrägen: Ast läuft als Gerade vom End-Gleis weiter (Thun Ost: "als Gerade vom Gleis 4 her")
                        ux, uy = lx - ex, ly - ey; Lu = math.hypot(ux, uy); ux, uy = ux / Lu, uy / Lu
                        xc = ex + (yt - ey) * ux / uy; r_ = 7.0; x0_ = min(xline(yt), xc - r_)
                        rest_ = d0[m_.end(7):]
                        _dup = [g_ for g_ in _GABEL if abs(g_[1] - yt) < 1 and abs(g_[0] - xc) < 10 and g_[2] == (uy > 0)]
                        if _dup:     # zwei Äste aus derselben Gabel (Thun Ost): zweiten Ast parallel versetzt ansetzen
                            dx_ = max(g_[0] for g_ in _dup) + 16 - xc; xc += dx_; x0_ = xc - r_ - 1
                            def _sh(mm): return f"{float(mm[1]) + dx_:.1f},{mm[2]}"
                            mq_ = re.match(r"L(-?[\d.]+),(-?[\d.]+)Q(-?[\d.]+),(-?[\d.]+) (-?[\d.]+),(-?[\d.]+)", rest_)
                            if mq_:
                                rest_ = re.sub(r"(-?[\d.]+),(-?[\d.]+)", _sh, rest_[:mq_.end()]) + rest_[mq_.end():]
                        _GABEL.append((xc, yt, uy > 0))
                        nd = (f"M{x0_:.1f},{yt:.1f}H{xc - r_:.1f}Q{xc:.1f},{yt:.1f} {xc + ux * r_:.1f},{yt + uy * r_:.1f}" + rest_)
                    else:
                        # Mindestabstand zur DKW auf dem Hauptgleis (Thun Ost 14.10.: "Weiche geht sehr nahe an der DKW raus")
                        _yd = [ypos(d2) for d2 in dk if _isdkw(d2)]
                        _dmin = 0.4 * CFG["lane_px"]
                        y_s = y_n
                        for yd_ in _yd:
                            if abs(y_s - yd_) < _dmin: y_s = yd_ + (1 if y_s >= yd_ else -1) * _dmin
                        ux, uy = lx - ex, ly - ey; Lu = math.hypot(ux, uy); ux, uy = ux / Lu, uy / Lu
                        xn_ = xline(y_s); xd_ = ex + (y_s - ey) * ux / uy if abs(uy) > 0.1 else ex
                        dxs_ = 1 if xd_ >= xn_ else -1
                        r_ = max(1.0, min(5.0, abs(xd_ - xn_)))
                        if (xd_ - xn_) * ux < 3:      # Ecke läge hinter dem Ansatz (Haken)
                            rest_ = d0[m_.end(9):]
                            mh_ = re.match(r"Q(-?[\d.]+),(-?[\d.]+) (-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", rest_)
                            if mh_ and min(ya, yb) < float(mh_[2]) < max(ya, yb):
                                # Gleis zweigt dort aus der Schrägen ab, wo die Schräge seine Ebene kreuzt (Blaupause C7)
                                yh_ = float(mh_[2]); xh_ = xline(yh_)
                                nd = f"M{xh_:.1f},{yh_:.1f}H{float(mh_[5]):.1f}" + rest_[mh_.end():]
                            else:
                                nd = f"M{xn_:.1f},{y_s:.1f}L{lx:.1f},{ly:.1f}" + rest_
                        else: nd = (f"M{xn_:.1f},{y_s:.1f}H{xd_ - dxs_ * r_:.1f}Q{xd_:.1f},{y_s:.1f} {xd_ + ux * r_:.1f},{y_s + uy * r_:.1f}"
                              f"L{lx:.1f},{ly:.1f}" + d0[m_.end(9):])
                    for k_ in (True, False): svg_paths[k_] = [nd if q == d0 else q for q in svg_paths[k_]]
                    DBG[i2] = (j_, nd)
        # REGELN 2.3/2.4 (S2 Konolfingen 18.11.2026, Hinweis yz3m «Gleis von 6 und von 5 kreuzen»): ein schräger Anschluss
        # an einem Zwischenknoten der Kette, der von der anderen Seite der Kette herkommt, läuft als Verlängerung der Geraden
        # ein (auf seiner Ebene waagrecht bis zur Geraden, dann darauf) – sonst kreuzt er die Schräge daneben
        if RU.get("r45_anschluss_gerade", True):
            for n in chain[1:-1]:
                if _isdkw(n) or n not in SD or n in STUFE_WEG: continue
                y_n = ypos(n)
                for o in segs:
                    if o["id"] in _ids or o["flat"] or n not in (o["nodes"][0], o["nodes"][-1]): continue
                    m_ = o["nodes"][0] if o["nodes"][-1] == n else o["nodes"][-1]
                    if m_ not in SD: continue
                    y_m = ypos(m_); x_m = xpos(m_, SD[m_][0])
                    if min(ya, yb) - 0.5 <= y_m <= max(ya, yb) + 0.5 or abs(y_m - y_n) < 3: continue   # nur von ausserhalb der Kette
                    x_e = xline(y_m)
                    if abs(xline(y_n) - x_e) < 1: continue
                    # Seite: die Gerade verlängert sich zu y_m hin auf die Seite von x_e; der Anschluss muss von dort kommen
                    if (x_e - x_m) * (xline(y_n) - x_e) < -0.5: continue
                    r_ = max(0.5, min(7.0, abs(x_e - x_m) - 0.5))
                    nd = _rund([(x_m, y_m), (x_e, y_m), (xline(y_n), y_n)], r_) if abs(x_e - x_m) > 1 else _rund([(x_e, y_m), (xline(y_n), y_n)], r_)
                    _old = [q for i_, q in DBG if i_ == o["id"]]
                    if any(q in _alt45 for q in _old): continue          # gehört schon zur Linie der ersten Kette (Samedan)
                    for k_ in (True, False): svg_paths[k_] = [q for q in svg_paths[k_] if q not in _old]
                    svg_paths[o["pax"]].append(nd)
                    DBG[:] = [(i_, q) for i_, q in DBG if i_ != o["id"]] + [(o["id"], nd)]
                    KX_WAYS = set(KX_WAYS) | {o["way"]}
                    # REGELN 2.3: weitere Gleise vom selben Fuss, die auf eine nähere Ebene steigen, zweigen aus dieser
                    # Schräge waagrecht ab (sonst kreuzt die durchgehende Schräge sie)
                    _su = 1 if xline(y_n) > x_e else -1
                    for p_ in segs:
                        if p_ is o or p_["id"] in _ids or m_ not in (p_["nodes"][0], p_["nodes"][-1]): continue
                        q_ = p_["nodes"][0] if p_["nodes"][-1] == m_ else p_["nodes"][-1]
                        if q_ not in SD or q_ == n: continue
                        y_q = ypos(q_); x_q = xpos(q_, SD[q_][0])
                        if not (min(y_m, y_n) + 0.5 < y_q < max(y_m, y_n) - 0.5): continue
                        x_l = xline(y_q)
                        if (x_q - x_l) * _su < 7.5: continue
                        # nur ab der Abzweigstelle zeichnen (das Stück davor ist die durchgehende Schräge)
                        _ux, _uy = (x_l - x_e), (y_q - y_m); _ul = math.hypot(_ux, _uy) or 1
                        _a = (x_l - _ux / _ul * 7.0, y_q - _uy / _ul * 7.0)
                        nd2 = f"M{_a[0]:.1f},{_a[1]:.1f}Q{x_l:.1f},{y_q:.1f} {x_l + _su * 7.0:.1f},{y_q:.1f}H{x_q:.1f}"
                        _old2 = [q for i_, q in DBG if i_ == p_["id"]]
                        for k_ in (True, False): svg_paths[k_] = [q for q in svg_paths[k_] if q not in _old2]
                        svg_paths[p_["pax"]].append(nd2)
                        DBG[:] = [(i_, q) for i_, q in DBG if i_ != p_["id"]] + [(p_["id"], nd2)]
                        KX_WAYS = set(KX_WAYS) | {p_["way"]}
        # REGELN 1.21 (26.12.2026, Biel Gl. 5 Ost): wechselt ein Gleis an einer DKW der Kette zwischen dick und dünn, liegt der Wechsel auf der
        # gezeichneten Schräge, nicht am alten Ort der Weiche (sonst blieb zwischen dickem Gleis und dicker Schräge eine dünne Lücke)
        for n in chain[1:-1]:
            if not _isdkw(n) or n not in SD: continue
            _fl = [o for o in segs if o["flat"] and o["id"] not in _ids and n in (o["nodes"][0], o["nodes"][-1])]
            if len({bool(o["pax"]) for o in _fl}) < 2 and len({bool(x["pax"]) for x in g if n in (x["nodes"][0], x["nodes"][-1])}) < 2: continue
            x_old, y_n, xl_ = xpos(n, SD[n][0]), ypos(n), xline(ypos(n))
            if abs(x_old - xl_) < 1 or abs(x_old - xl_) > 24: continue
            for o in _fl:
                for i2, (j_, d0) in enumerate(DBG):
                    m_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", d0) if j_ == o["id"] else None
                    if not m_ or abs(float(m_[2]) - y_n) > 0.6: continue
                    a_, b_ = float(m_[1]), float(m_[3]); na_, nb_ = (xl_ if abs(v_ - x_old) < 0.6 else v_ for v_ in (a_, b_))
                    if (na_, nb_) == (a_, b_) or (nb_ - na_) * (b_ - a_) <= 0: continue
                    nd = f"M{na_:.1f},{m_[2]}H{nb_:.1f}"
                    for k_ in (True, False): svg_paths[k_] = [nd if q == d0 else q for q in svg_paths[k_]]
                    DBG[i2] = (j_, nd); print(f"REGELN 1.21 Dickenwechsel an DKW {n} auf die Schräge gelegt: {x_old:.0f} -> {xl_:.0f}")
        for n in chain: _R45X.setdefault(n, xline(ypos(n)))
        for E_ in _ende_ab:
            yE_ = ypos(E_); _sy = np.sign(yb - ya) if E_ != _links else np.sign(ya - yb)
            R45_ENDE[E_] = (xline(yE_), yE_, 1 if E_ != _links else -1, int(_sy))
            _hp = any(o["pax"] for o in segs if E_ in (o["nodes"][0], o["nodes"][-1]))
            if E_ in STUFE_FUSS:                     # das Perrongleis zweigt dort ausgerundet aus der Schräge ab (REGELN 1.6/2.3)
                _xs, _sx = xline(yE_), R45_ENDE[E_][2]; _p, _y = re.escape(f"{xpos(E_, SD[E_][0]):.1f}"), re.escape(f"{yE_:.1f}")
                _von, _bis = f"{_xs + _sx * 3.5:.1f},{yE_ + _sy * 6.1:.1f}", f"{_xs - _sx * 7:.1f}"
                for i2, (j_, d0) in enumerate(DBG):
                    if j_ in _ids: continue
                    nd = re.sub(rf"^M{_p},{_y}(?=H)", f"M{_von}Q{_xs:.1f},{yE_:.1f} {_bis},{yE_:.1f}", d0)
                    nd = re.sub(rf"(?<=^M)(-?[\d.]+),{_y}H{_p}$", rf"\g<1>,{yE_:.1f}H{_bis}Q{_xs:.1f},{yE_:.1f} {_von}", nd)
                    if nd == d0: continue
                    for k_ in (True, False): svg_paths[k_] = [nd if q == d0 else q for q in svg_paths[k_]]
                    DBG[i2] = (j_, nd)
            if not _isdkw(E_): continue
            R45_DKW[E_] = (xline(yE_), yE_, -_sy if E_ != _links else _sy, _sy if E_ != _links else -_sy, _hp)
        for n in dk:
            if not _isdkw(n): continue          # Kreuzung (r45_weiter): kein DKW-Symbol
            yn = ypos(n)
            R45_DKW[n] = (xline(yn), yn, np.sign(ya - yn), np.sign(yb - yn), any(o["pax"] for o in segs if n in (o["nodes"][0], o["nodes"][-1])))
        if ARGS.dbg: print("R45", [x["way"] for x in g], len(dk), round(xa2), round(xb2))

# REGELN 2.4 (24.12.2026, Zweisimmen 2752093562): beginnt an der DKW eine einzelne Schräge und steigt auf der anderen Seite ein
# Nebengleis mit seinem Ende auf die Ebene der DKW, sind beide zusammen eine Linie: gerade durch die DKW, ohne Bogen auf ihr.
for n in [] if _HAND_KN or not RU.get("r45", True) else sorted(ntag):
    if ntag[n].get("railway:switch") != "double_slip" or n not in home or n not in SD or n in R44_DKW or n in R45_DKW or n in X_LINIE: continue
    _arm = [x for x in segs if n in (x["nodes"][0], x["nodes"][-1])]
    _sr = [x for x in _arm if not x["flat"]]
    if len(_arm) != 4 or len(_sr) != 1 or any(x["pax"] or x["cut0"] or x["cut1"] for x in _arm) or len(_sr[0].get("group") or []) > 1: continue
    xn, yn = xpos(n, SD[n][0]), ypos(n); D_ = _sr[0]
    _o = D_["nodes"][0] if D_["nodes"][-1] == n else D_["nodes"][-1]
    if _o not in SD: continue
    xo, yo = xpos(_o, SD[_o][0]), ypos(_o); _re = 1 if xo > xn else -1; _ho = 1 if yo > yn else -1; _t = math.tan(math.radians(60))
    _dp = [q for i_, q in DBG if i_ == D_["id"]]; xn0 = xn
    xn = xo - _re * (abs(yo - yn) / _t + 7.0)         # die Linie hängt an ihrer Weiche am Gleis, die DKW liegt auf ihr
    if (xn - xn0) * _re < -0.5: continue
    if os.environ.get("DKWDBG"): print("DKW-LINIE", n, xn0, xn, yn, xo, yo, [(x["id"], [q for i_, q in DBG if i_ == x["id"]]) for x in _arm])
    for x in _arm:
        if x is D_ or (x["nodes"][-1] == n) != (_re > 0): continue
        for q in [q for i_, q in DBG if i_ == x["id"]]:
            m_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)(?: ?M\3,\2H\3)?(Q.*)", q)
            if not m_ or (float(m_[2]) - yn) * _ho > -3 or abs(float(re.findall(r"-?[\d.]+", q)[-1]) - xn0) > 1.5: continue
            xa, ya = float(m_[1]), float(m_[2]); xf = xn - _re * abs(ya - yn) / _t; xk = xn + _re * abs(yo - yn) / _t
            if len(_dp) != 1 or (xf - xa) * _re < -1 or (xo - xk) * _re < 0: continue
            _n1 = _rund([(min(xa, xf - 7.0) if _re > 0 else max(xa, xf + 7.0), ya), (xf, ya), (xn, yn)]); _n2 = _rund([(xn, yn), (xk, yo), (xo + _re * 0.01, yo)])
            svg_paths[False] = [_n1 if v == q else _n2 if v == _dp[0] else v for v in svg_paths[False]]
            DBG[:] = [(i_, _n1 if v == q else _n2 if v == _dp[0] else v) for i_, v in DBG]
            R45_DKW[n] = (xn, yn, -_ho if _re > 0 else _ho, _ho if _re > 0 else -_ho, False)
            print(f"REGELN 2.4 DKW {n}: Way {x['way']} setzt die Schräge {D_['way']} gerade fort")

# Schritt E (V1–V3): Weichenanlage mit automatisch erkannten DKW als Ganzes zeichnen. Alle Knoten liegen im 60°-Gitter
# (X_GITTER); jede Schräge ist eine gerade Linie durch ihre Knoten. Endet sie an einer Durchschneidung, an der ihre Linie
# als gerades Gleis weiterläuft (Gl. 7 → Ast von 7, Gl. 4 → 9953, Ast zur Rochers-de-Naye), läuft die Schräge bis auf
# dessen Ebene und das Gleis endet dort ohne eigenen Bogen. Sonst rundet sie in das Gleis ihres Endknotens aus.
ANLAGE_IDS = set()
if CFG.get("dkw_auto", False) and X_GITTER:
    _gk = set(X_GITTER)
    _gs = [sg for sg in segs if not sg["flat"] and sg["nodes"][0] in _gk and sg["nodes"][-1] in _gk]
    _P = lambda n_: (xpos(n_, SD[n_][0]), ypos(n_))
    def _linie(n_, sg_):
        return X_LINIE[n_].get(sg_["way"]) if n_ in X_LINIE else None
    def _steig(sg_):
        (xa_, ya_), (xb_, yb_) = _P(sg_["nodes"][0]), _P(sg_["nodes"][-1])
        return np.sign((yb_ - ya_) * (xb_ - xa_))
    _an = collections.defaultdict(list)
    for sg in _gs: _an[sg["nodes"][0]].append(sg); _an[sg["nodes"][-1]].append(sg)
    _frei = {sg["id"] for sg in _gs}; _laeufe = []
    for sg in sorted(_gs, key=lambda q: min(_P(q["nodes"][0])[0], _P(q["nodes"][-1])[0])):
        if sg["id"] not in _frei: continue
        lauf = [sg]; _frei.discard(sg["id"])
        for ende in (0, 1):                     # in beide Richtungen verlängern, solange die Linie gerade weiterläuft
            cur = sg; n_ = sg["nodes"][-1] if ende else sg["nodes"][0]
            while n_ in X_LINIE:
                nx_ = [o for o in _an[n_] if o["id"] in _frei and _steig(o) == _steig(cur) and _linie(n_, o) == _linie(n_, cur)]
                if not nx_: break
                cur = nx_[0]; _frei.discard(cur["id"]); lauf.append(cur)
                n_ = cur["nodes"][-1] if cur["nodes"][0] == n_ else cur["nodes"][0]
        _laeufe.append(lauf)
    # V5: fett nur die Fahrwege von einem Perrongleis durch die Anlage auf ein Personengleis gegenüber (Montreux: von 6
    # und 7 über DKW 1977 auf den Ast von 7, von 4 über W 9953). Weg je Einfahrt: nur vorwärts in x, an Kreuzungen auf
    # der eigenen Linie, an DKW und Weichen frei; wenigste Schrägen, dann kürzester.
    _ein = collections.defaultdict(list); _gfl = [sg for sg in segs if sg["flat"] and sg["nodes"][0] in _gk and sg["nodes"][-1] in _gk]
    for sg in segs:
        a_, b_ = sg["nodes"][0], sg["nodes"][-1]
        if not sg["pax"] or (a_ in _gk) == (b_ in _gk) or sg in _gs or sg in _gfl: continue
        n_, o_ = (a_, b_) if a_ in _gk else (b_, a_)
        _ein[n_].append((sg, np.sign(SD[n_][0] - SD[o_][0])))    # +1: kommt von links
    _kan = collections.defaultdict(list)
    for sg in _gs + _gfl:
        a_, b_ = sg["nodes"][0], sg["nodes"][-1]
        _kan[a_].append((sg, b_)); _kan[b_].append((sg, a_))
    V5_FETT = set()
    import heapq as _hq
    for st_, lst_ in _ein.items():
        for sg0, rich in lst_:
            if not rich: continue
            ziele = {n_ for n_, l2 in _ein.items() for sg1, r1 in l2 if r1 == -rich and n_ != st_}
            best = None; hq_ = [(0, 0.0, st_, sg0["id"], ())]; seen_ = set()
            while hq_:
                k_, L_, n_, via, weg = _hq.heappop(hq_)
                if n_ in ziele and weg: best = weg; break
                if (n_, via) in seen_: continue
                seen_.add((n_, via))
                via_sg = next((x for x in segs if x["id"] == via), None)
                for sg, o_ in _kan[n_]:
                    if sg["id"] == via or (_P(o_)[0] - _P(n_)[0]) * rich <= 0.05: continue
                    if n_ in X_LINIE and n_ not in DKW_AUTO and via_sg is not None and _linie(n_, sg) != _linie(n_, via_sg): continue
                    _hq.heappush(hq_, (k_ + (0 if sg["flat"] else 1), L_ + abs(_P(o_)[0] - _P(n_)[0]), o_, sg["id"], weg + (sg["id"],)))
            if best: V5_FETT |= set(best)
    if os.environ.get("DKWDBG"): print("V5_EIN", {n_: [(x["way"], r) for x, r in l_] for n_, l_ in _ein.items()}, "PAXSEGS", [(x["way"], x["nodes"][0], x["nodes"][-1]) for x in segs if x["pax"] and (x["nodes"][0] in _gk or x["nodes"][-1] in _gk)])
    if ARGS.dbg or os.environ.get("DKWDBG"): print("V5_FETT", sorted({x["way"] for x in segs if x["id"] in V5_FETT}))
    for sg in _gfl:                              # Gleise in der Anlage: fett nur auf einem Fahrweg
        if (sg["id"] in V5_FETT) == sg["pax"]: continue
        dd_ = [d0 for i_, d0 in DBG if i_ == sg["id"]]
        for d0 in dd_:
            for k_ in (True, False):
                if d0 in svg_paths[k_]: svg_paths[k_].remove(d0)
            svg_paths[sg["id"] in V5_FETT].append(d0)
    _flach_neu = {}
    _t = math.tan(math.radians(CFG["sw_angle"]))
    for lauf in _laeufe:
        kn = sorted({n_ for x in lauf for n_ in (x["nodes"][0], x["nodes"][-1])}, key=lambda n_: _P(n_)[0])
        pts = [_P(n_) for n_ in kn]
        (x0, y0), (x1, y1) = pts[0], pts[-1]
        dx_dy = (x1 - x0) / (y1 - y0) if abs(y1 - y0) > 0.1 else 0
        ids_ = {x["id"] for x in lauf}
        for i_e, n_ in ((0, kn[0]), (-1, kn[-1])):
            xe, ye = pts[i_e]
            fl_ = [o for o in segs if o["flat"] and n_ in (o["nodes"][0], o["nodes"][-1]) and n_ in X_HALB
                   and _linie(n_, o) is not None and _linie(n_, o) == _linie(n_, lauf[0] if n_ in (lauf[0]["nodes"][0], lauf[0]["nodes"][-1]) else lauf[-1])]
            if fl_:                              # Linie läuft als gerades Gleis weiter: Schräge bis auf dessen Ebene
                o = fl_[0]; yl = Y(seglane[o["id"]]); xl = xe + (yl - ye) * dx_dy
                oth = o["nodes"][-1] if o["nodes"][0] == n_ else o["nodes"][0]
                xo = _xpos_sg(oth, SD[oth][0], o)
                # Ausrundung ins weiterlaufende Gleis gehört zur Schrägen (kein Knubbel); das Gleis endet 7 px davor
                xr = xl + (7 if xo > xl else -7)
                pts[i_e] = (xl, yl)
                pts.insert(0 if i_e == 0 else len(pts), (xr, yl))
                if abs(ypos(oth) - yl) < 0.5: _flach_neu[o["id"]] = (o, f"M{min(xo, xr):.1f},{yl:.1f}H{max(xo, xr):.1f}")
                if o["pax"] and px_ is False and any(x["id"] in V5_FETT for x in lauf): pass
            else:                                # Ausrundung ins Gleis des Endknotens
                pts.insert(0 if i_e == 0 else len(pts), (xe - 7, ye) if i_e == 0 else (xe + 7, ye))
        pts = sorted(pts, key=lambda p_: p_[0])
        # Stubs an beiden Enden + die beiden äussersten Punkte der Geraden (Zwischenknoten liegen auf ihr)
        _st0 = pts[0][1] == pts[1][1]; _st1 = pts[-1][1] == pts[-2][1]
        _kern = pts[(1 if _st0 else 0):(len(pts) - 1 if _st1 else len(pts))]
        d_ = _rund(([pts[0]] if _st0 else []) + [_kern[0], _kern[-1]] + ([pts[-1]] if _st1 else []))
        px_ = any(x["id"] in V5_FETT for x in lauf)
        for k_ in (True, False): svg_paths[k_] = [q for q in svg_paths[k_] if q not in {d0 for i_, d0 in DBG if i_ in ids_}]
        svg_paths[px_].append(d_); DBG[:] = [(i_, q) for i_, q in DBG if i_ not in ids_] + [(next(iter(ids_)), d_)]
        # ID-Schicht wie bei der geraden Kette (R45_TEIL): jedes Teilstück mit seinem eigenen Way, die Enden dem äussersten Stück
        # (24.12.2026, Montreux 1112528290 → 97211377: sonst zählt die Kreuzung mit 97211375 als Kreuzung ohne OSM-Grund)
        _tl = []
        for x in lauf:
            _q = sorted((_P(x["nodes"][0]), _P(x["nodes"][-1])))
            if min(kn.index(n_) for n_ in (x["nodes"][0], x["nodes"][-1])) == 0: _q = [p_ for p_ in pts if p_[0] < _q[0][0] - 0.05] + _q
            if max(kn.index(n_) for n_ in (x["nodes"][0], x["nodes"][-1])) == len(kn) - 1: _q = _q + [p_ for p_ in pts if p_[0] > _q[-1][0] + 0.05]
            _tl.append((x["id"], "M" + "L".join(f"{u_:.1f},{v_:.1f}" for u_, v_ in _q)))
        R45_TEIL[d_] = _tl
        ANLAGE_IDS |= ids_
        if ARGS.dbg or os.environ.get("DKWDBG"): print("ANLAGE-LAUF", [x["way"] for x in lauf], kn, [tuple(round(v, 1) for v in p_) for p_ in pts])
    for i_, (o, d_) in _flach_neu.items():
        for k_ in (True, False): svg_paths[k_] = [q for q in svg_paths[k_] if q not in {d0 for j_, d0 in DBG if j_ == i_}]
        svg_paths[o["pax"]].append(d_); DBG[:] = [(j_, q) for j_, q in DBG if j_ != i_] + [(i_, d_)]
# Override "dkw_gerade" {node: [sa, sb]}: DKW-Symbol für eine von Hand (zeichnen) gerade durchgezogene Schräge
for n_, (sa_, sb_) in OVR.get("dkw_gerade", {}).items():
    n_ = int(n_)
    if n_ in SD: R45_DKW[n_] = (xpos(n_, SD[n_][0]), ypos(n_), sa_, sb_, any(o["pax"] for o in segs if n_ in (o["nodes"][0], o["nodes"][-1])))
# Override "weglassen_pfeil": weggelassene Gleise, die an einem Hauptgleis abzweigen, als kurzen Stummel mit Pfeil andeuten
# (D. Eckenstein, Kerzers: "Weichen weg von einem Hauptgleis zeichnen, mindestens als Pfeil andeuten")
if OVR.get("weglassen_pfeil"):
    _pax_n = {n for sg in segs if sg["pax"] for n in sg["nodes"]}
    _seen = set()
    _ohne = {int(w) for w in OVR.get("weglassen_ohne_pfeil", [])}
    # Führt die Weiche nur zu ein oder zwei kurzen Gleisen (Kerzers 10, 20, U1/U2, je rund 190 m), stehen diese mit Prellbock statt des Pfeils
    # (REGELN 3.6, Pin 3u9s 1.1.2027). Seite: gemessen am Hauptgleis, nicht an der Achse (die Linie Murten läuft schräg dazu).
    _wnb, _pnb = collections.defaultdict(dict), collections.defaultdict(set)
    for sg in WEG_SEGS:
        for a_, b_ in zip(sg["nodes"], sg["nodes"][1:]): _wnb[a_][b_] = _wnb[b_][a_] = math.dist(P[a_], P[b_])
    for sg in segs:
        if sg["pax"]:
            for a_, b_ in zip(sg["nodes"], sg["nodes"][1:]): _pnb[a_].add(b_); _pnb[b_].add(a_)
    _kurz = {}
    for n in [n_ for n_ in _wnb if n_ in _pax_n and n_ in home and n_ in SD and CFG["s_min"] <= SD[n_][0] <= CFG["s_max"]]:
        weit_, st_ = {n: 0.0}, [n]
        while st_:
            q_ = st_.pop()
            for r_, m_ in _wnb[q_].items():
                if r_ not in weit_: weit_[r_] = weit_[q_] + m_; st_ += [r_] if r_ not in _pax_n else []
        en_ = [q_ for q_ in weit_ if q_ != n and len(_wnb[q_]) == 1 and q_ not in _pax_n]
        if any(q_ != n and q_ in _pax_n for q_ in weit_) or not 1 <= len(en_) <= KLEIN_ENDEN or max(weit_.values()) > STUMPF_KURZ_M: continue
        e1_ = next(iter(_wnb[n])); far_ = max(en_, key=weit_.get)
        t_ = np.subtract(P[far_], P[n]); dx_ = 1 if SD[far_][0] >= SD[n][0] else -1
        hp_ = max(_pnb[n], key=lambda q_: float(np.dot(np.subtract(P[q_], P[n]), t_)) / (math.dist(P[q_], P[n]) or 1), default=None)
        if hp_ is None: continue
        # gleich weit auf beiden Gleisen gehen und den Querabstand zur Fahrrichtung vergleichen
        def _geh(nb_, a_, b_, w_=60.0):
            d_, z_ = math.dist(P[a_], P[b_]), {a_}
            while d_ < w_:
                z_.add(b_); f_ = [r_ for r_ in nb_[b_] if r_ not in z_]
                if not f_: break
                c_ = max(f_, key=lambda r_: float(np.dot(np.subtract(P[r_], P[b_]), np.subtract(P[b_], P[a_]))) / (math.dist(P[r_], P[b_]) or 1)); d_ += math.dist(P[b_], P[c_]); a_, b_ = b_, c_
            return np.subtract(P[b_], P[n])
        v_, h_ = _geh(_wnb, n, e1_), _geh(_pnb, n, hp_)
        links_ = float(h_[0] * v_[1] - h_[1] * v_[0]) > 0           # in Fahrrichtung links des Hauptgleises
        _kurz[n] = dict(dx=dx_, dy=-1 if links_ == (dx_ > 0) else 1, m=max(weit_.values()), enden=len(en_))
    for n, k_ in _kurz.items():
        x_, y_ = xpos(n, SD[n][0]), ypos(n); g_ = CFG["lane_px"]; r_ = g_ / math.tan(math.radians(60))
        nah_ = [abs(xpos(o_, SD[o_][0]) - x_) for o_, l_ in _kurz.items() if o_ != n and l_["dy"] == k_["dy"] and l_["dx"] == k_["dx"] and (xpos(o_, SD[o_][0]) - x_) * k_["dx"] > 0 and abs(ypos(o_) - y_) < 2]
        lang_ = max(r_ + 14, min([r_ + 36] + [v - 10 for v in nah_]))
        for e_ in range(k_["enden"]):
            xa_ = x_ + k_["dx"] * e_ * (r_ + 6); y0_ = y_ + k_["dy"] * g_ * e_; y1_ = y0_ + k_["dy"] * g_; xe_ = x_ + k_["dx"] * (lang_ + e_ * 14)
            svg_paths[False].append(_rund([(xa_, y0_), (xa_ + k_["dx"] * r_, y1_), (xe_, y1_)])); dots.append((xe_, y1_, False, False))
    for sg in WEG_SEGS:
        if sg["way"] in _ohne: continue
        for e_ in (0, -1):
            n = sg["nodes"][e_]; o_ = sg["nodes"][-1 if e_ == 0 else 0]
            if n in _kurz or n not in _pax_n or n not in home or n not in SD or o_ not in SD: continue
            if not (CFG["s_min"] <= SD[n][0] <= CFG["s_max"]): continue
            # Richtung: einige Meter in den weggelassenen Way hinein
            _ns = sg["nodes"] if e_ == 0 else sg["nodes"][::-1]
            _q = next((m for m in _ns[1:] if m in SD and math.hypot(SD[m][0] - SD[n][0], SD[m][1] - SD[n][1]) > 15), o_)
            dx_ = 1 if SD[_q][0] >= SD[n][0] else -1; dy_ = -1 if SD[_q][1] > SD[n][1] else 1
            k_ = (n, dx_, dy_)
            if k_ in _seen: continue
            _seen.add(k_)
            x_, y_ = xpos(n, SD[n][0]), ypos(n)
            ex_, ey_ = x_ + dx_ * 6.5, y_ + dy_ * 11.3
            svg_paths[False].append(f"M{x_:.1f},{y_:.1f}L{ex_:.1f},{ey_:.1f}"); STUBS.append((ex_, ey_, math.atan2(ey_ - y_, ex_ - x_)))

if os.environ.get("SEGDUMP"):
    for sg in segs:
        a_, b_ = sg["nodes"][0], sg["nodes"][-1]
        if a_ in SD and b_ in SD:
            print("SEG", sg["id"], sg["way"], int(sg["pax"]), a_, b_, round(xpos(a_, SD[a_][0])), round(ypos(a_)), round(xpos(b_, SD[b_][0])), round(ypos(b_)), round(sg["s0"]), round(sg["s1"]), seglane.get(sg["id"]) if "seglane" in globals() else None)
# Override "zeichnen" (Olten Nord, Fächer der Aarauer Gleise): Ways aus der Zeichnung nehmen und als eigene Linien
# in Ebenen-Koordinaten neu zeichnen. Punkte: [s, lane] oder ["x:<px>", lane] oder ["d60", lane] (unter 60° bis zur Ebene);
# "port_way": der Ast endet als seitlicher Abgang dieses Ways (Stummel + Anschluss für den Regionalplan wie bisher).
ZEICHNEN_PORT = {}; ZEICHNEN_PORT_AB = {}; ZEICHNEN_LINIEN = []; ZEICHNEN_UEBER = []
_zn = OVR.get("zeichnen")
if _zn:
    _wg = {int(w) for w in _zn.get("weg", [])}
    _ids = {sg["id"] for sg in segs if sg["way"] in _wg}
    _wn = {n_ for sg in segs if sg["way"] in _wg for n_ in sg["nodes"]}
    for _d, _a, _b, _e in R47_P:        # Regel-47-Spurwechsel an weggenommenen Gleisen ebenfalls weg (auch der weggelassene Way selbst, 21.10.)
        if _a in _wn or _b in _wn or _e in _wg:
            for k_ in (True, False):
                if _d in svg_paths[k_]: svg_paths[k_].remove(_d)
    _wpos = {(f"{xpos(n_, SD[n_][0]):.1f}", f"{ypos(n_):.1f}") for n_ in _wn if n_ in SD and n_ in home}
    for k_ in (True, False):
        _keep_ = []
        for d_ in svg_paths[k_]:
            m_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),(-?[\d.]+)", d_)
            if m_ and (m_[1], m_[2]) in _wpos and abs(float(m_[4]) - float(m_[2])) > 2 and math.hypot(float(m_[3]) - float(m_[1]), float(m_[4]) - float(m_[2])) < 30:
                STUBS = [t_ for t_ in STUBS if not (abs(t_[0] - float(m_[3])) < 0.2 and abs(t_[1] - float(m_[4])) < 0.2)]
                continue
            _keep_.append(d_)
        svg_paths[k_] = _keep_
    # Randpfeile der weggenommenen Ways ebenfalls weglassen
    _wp = [(xpos(n_, SD[n_][0]), ypos(n_)) for sg in segs if sg["way"] in _wg for n_ in (sg["nodes"][0], sg["nodes"][-1]) if n_ in SD]
    arrows = [a for a in arrows if not any(abs(a[0] - px) < 12 and abs(a[1] - py) < 2 for px, py in _wp)]
    # Endpunkte (Prellbock) weggenommener Ways ebenfalls weglassen (Rothrist 15.10.), wenn kein anderes Gleis dort endet
    _keepn = {n_ for sg in segs if sg["way"] not in _wg for n_ in (sg["nodes"][0], sg["nodes"][-1]) if n_ in SD}
    _kp = [(xpos(n_, SD[n_][0]), ypos(n_)) for n_ in _keepn]
    dots = [d_ for d_ in dots if not (any(abs(d_[0] - px) < 0.5 and abs(d_[1] - py) < 0.5 for px, py in _wp)
                                      and not any(abs(d_[0] - px) < 0.5 and abs(d_[1] - py) < 0.5 for px, py in _kp))]
    _drop = {d_ for i_, d_ in DBG if i_ in _ids}
    for k_ in (True, False): svg_paths[k_] = [d_ for d_ in svg_paths[k_] if d_ not in _drop]
    DBG = [(i_, d_) for i_, d_ in DBG if i_ not in _ids]
    STUBS = [st_ for st_ in STUBS if not any(w_ in _wg and st_ == t_ for w_, _d, t_ in STUB_SRC)]
    for _eid, _l in R38_ST.items():          # Regel-38-Pfeile weggenommener Ways (Olten West, Gleis 480)
        if _eid not in _wg: continue
        for _n, _d, _t in _l:
            for k_ in (True, False):
                if _d in svg_paths[k_]: svg_paths[k_].remove(_d)
            if _t in STUBS: STUBS.remove(_t)
            if _t in dots: dots.remove(_t)
    for li in _zn.get("linien", []):
        # "nur_plan": nur im Spurplan, "nur_regional": nur im Regionalplan (--bare), z. B. Auvernier 219 (18.10.)
        if (li.get("nur_plan") and ARGS.bare) or (li.get("nur_regional") and not ARGS.bare): continue
        pts = []
        def _nref(t_):      # "n:<knoten>[+-px][@+-py]" -> (x, y) des Knotens, verschoben
            m_ = re.fullmatch(r"n:(\d+)([+-][\d.]+)?(?:@([+-][\d.]+))?", t_); n_ = int(m_[1])
            return xpos(n_, SD[n_][0]) + float(m_[2] or 0), ypos(n_) + float(m_[3] or 0)
        for a_, l_ in li["pts"]:
            y_ = float(l_[2:]) if isinstance(l_, str) and l_.startswith("y:") else (_nref(l_)[1] if isinstance(l_, str) and l_.startswith("n:") else Y(l_))
            if isinstance(a_, str) and a_.startswith("n:"): pts.append((_nref(a_)[0], y_))
            elif isinstance(a_, str) and (a_.startswith("c60:") or a_.startswith("c60-:")):     # auf der 60°-Linie durch einen Knoten (fallend nach rechts, "c60-:" steigend)
                m_ = re.fullmatch(r"c60-?:(\d+)([+-][\d.]+)?", a_); n_ = int(m_[1]); sg_ = -1 if a_.startswith("c60-") else 1
                pts.append((xpos(n_, SD[n_][0]) + sg_ * (y_ - ypos(n_)) / math.tan(math.radians(60)) + float(m_[2] or 0), y_))
            elif a_ == "d60":
                x0_, y0_ = pts[-1]; pts.append((x0_ + abs(y_ - y0_) / math.tan(math.radians(60)), y_))
            elif isinstance(a_, str) and a_.startswith("x:"): pts.append((PXW(a_[2:]), y_))
            elif isinstance(a_, str) and a_[:1] in "+-" and pts: pts.append((pts[-1][0] + float(a_), y_))   # relativ in px
            else: pts.append((X(float(a_)), y_))
        if not li.get("pax", True) and _neu21:       # REGELN 1.21: Handlinie zeichnet die Anbindung eines Perrongleises (Neuchâtel Gl. 6): dick
            from shapely.geometry import LineString as _LSh, Point as _Pth
            _auf = lambda sg_: all(n_ in SD and _LSh(pts).distance(_Pth(xpos(n_, SD[n_][0]), ypos(n_))) <= 4 for n_ in (sg_["nodes"][0], sg_["nodes"][-1]))
            if len(pts) > 1 and any(sg_["way"] in _wg and _auf(sg_) for sg_ in _neu21.values()): li["pax"] = True
        svg_paths[bool(li.get("pax", True))].append(_rund(pts, li.get("rund", 7.0)))
        # ID1: Handlinie trägt die OSM-Ways, deren Knoten auf ihr liegen (≤ 8 px), sonst die Ways der Knoten «n:…» der Linie
        try:
            from shapely.geometry import LineString as _LSh, Point as _Pth
            _lh = _LSh(pts) if len(pts) > 1 else None
            _hw = sorted({int(sg_["way"]) for sg_ in segs for n_ in sg_["nodes"] if _lh is not None and n_ in SD and n_ in home
                          and _lh.distance(_Pth(xpos(n_, SD[n_][0]), ypos(n_))) <= 8})
            if not _hw:
                _nn = {int(m_) for t_ in li["pts"] for v_ in t_ if isinstance(v_, str) for m_ in re.findall(r"n:(\d+)", v_)}
                _hw = sorted({int(sg_["way"]) for sg_ in segs if _nn & set(sg_["nodes"])})
            # ID1 (24.12.2026, Olten 635801508/2068970968/2696673789/635800896): nennt die Notiz «_osm» einer kurzen Verbindung ihre
            # Ways, gelten genau diese (über die Knotenlage lasen benachbarte Handlinien bis zu 12 Ways)
            if _lh is not None and _lh.length <= 100 and li.get("_osm"):
                _alle_w = {int(sg_["way"]) for sg_ in segs}
                _hw = sorted({int(z_) for z_ in re.findall(r"\d{6,}", li["_osm"])} & _alle_w) or _hw
            if li.get("port_way") and _hw and int(li["port_way"]) not in _hw: _hw.append(int(li["port_way"]))   # Ast endet als dieser Way (Olten Süd 783711751)
            D_ID.append(({"data-w": " ".join(map(str, li.get("ways") or _hw)) or None, "data-hand": 1}, _rund(pts, li.get("rund", 7.0))))
        except Exception: pass
        ZEICHNEN_LINIEN.append(pts)
        if li.get("ueber"): ZEICHNEN_UEBER.append((pts, bool(li.get("pax", True)), li.get("rund", 7.0)))
        if li.get("punkt_anfang"): dots.append((pts[0][0], pts[0][1], bool(li.get("pax", True))))
        if li.get("punkt_ende"): dots.append((pts[-1][0], pts[-1][1], bool(li.get("pax", True))))       # Bôle 17.10.
        if li.get("port_way"):
            ZEICHNEN_PORT[int(li["port_way"])] = pts[0] if li.get("port_am_anfang") else pts[-1]
            ZEICHNEN_PORT_AB[int(li["port_way"])] = pts[-1] if li.get("port_am_anfang") else pts[0]   # Anfang der Linie (20.10.)
        if li.get("pfeil") and len(pts) > 1:      # Linie endet als Weichenpfeil (Gleis in weggelassene Anlage, Olten 480, 15.10.)
            (xa_, ya_), (xb_, yb_) = pts[-2], pts[-1]; STUBS.append((xb_, yb_, math.atan2(yb_ - ya_, xb_ - xa_)))

# REGELN 1.30 (T0 lose Enden, Ursache C, 23.12.2026): Anschluss zwischen zwei Weichen nachführen. Die Regeln 44/45/E ziehen
# Weichenstrassen gerade und verschieben sie dabei; ein Gleis, das in OSM an derselben Weiche hängt, endete am alten Ort: daneben,
# zu kurz oder darüber hinaus. Jedes lose Ende, dessen Knoten ein gezeichnetes Nachbarstück hat, wird (a) bis zur Berührung mit
# dem Nachbarn gekürzt, (b) in seiner Richtung bis zum Nachbarn verlängert, wenn dazwischen nichts liegt, oder (c) seine letzte
# Schräge läuft statt in die Ausrundung bis zum Nachbarn. Ausrundung wie an der Weiche. Enden mit Pfeil, Prellbock, Abgang
# (Planrand) oder ohne gezeichneten Nachbarn bleiben. Geht das Nebengleis in OSM
# in eine weggelassene Anlage weiter (Regeln 23/35), bekommt das Ende einen Pfeil. Alle Pläne, kein Schalter.
def _anschluss_nachfuehren():
    from shapely.geometry import LineString as _LS, Point as _Pt
    MAX_K, MAX_V, R_ = 90.0, 40.0, 6.0
    def _poly(sp_):
        P_ = []
        for c_, a_ in re.findall(r"([MLHQ])([^MLHQ]*)", sp_):
            v_ = [float(q_) for q_ in re.findall(r"-?\d+\.?\d*", a_)]
            if c_ == "H": P_ += [(x_, P_[-1][1]) for x_ in v_]
            elif c_ == "Q":
                for i_ in range(0, len(v_) - 3, 4):
                    p0_ = P_[-1]
                    P_ += [tuple((1 - u_) ** 2 * p0_[k_] + 2 * u_ * (1 - u_) * v_[i_ + k_] + u_ * u_ * v_[i_ + 2 + k_] for k_ in (0, 1)) for u_ in (.125, .25, .375, .5, .625, .75, .875, 1)]
            else: P_ += [tuple(v_[i_:i_ + 2]) for i_ in range(0, len(v_) - 1, 2)]
        return [p_ for i_, p_ in enumerate(P_) if i_ == 0 or math.dist(p_, P_[i_ - 1]) > 0.02]
    _teile = lambda d_: [t_.strip() for t_ in re.split(r"(?=M)", d_) if t_.strip()]
    _sgd = {x["id"]: x for x in segs}
    def _enden_von(i_):              # Knoten an den Enden eines gezeichneten Stücks (Weichenstrasse: ganze Gruppe)
        g_ = _sgd[i_].get("group") or [_sgd[i_]]
        return (g_[0]["nodes"][0], g_[-1]["nodes"][-1]), {n_ for x in g_ for n_ in (x["nodes"][0], x["nodes"][-1])} | {_sgd[i_]["nodes"][0], _sgd[i_]["nodes"][-1]}
    _fest = [(d_[0], d_[1]) for d_ in dots] + [(s_[0], s_[1]) for s_ in STUBS] + [(a_[0], a_[1]) for a_ in arrows]
    # Streckengleis am Planrand oder Beginn eines Abgangs: das Randstück kommt erst später dazu, das Ende ist nicht lose
    for x in segs:
        for k_, n_ in ((0, x["nodes"][0]), (1, x["nodes"][-1])):
            if x["cut%d" % k_] and n_ in SD and n_ in home: _fest.append((xpos(n_, x["s%d" % k_]), ypos(n_)))
    n_neu = []; versucht = set()
    _gez = {x["way"] for x in segs}
    def _weiter_pfeil(i_, N_, e_, P_, geo_, eig_):
        # REGELN 1.14/3.6: das Nebengleis läuft in OSM in eine weggelassene Anlage weiter (Regeln 23/35), an der Weiche davor steht
        # sonst ein Ende ohne Grund: Pfeil «läuft weiter» in der Richtung des Gleises, wenn vor der Spitze nichts liegt
        global PFEIL_ZIEL
        sg_ = _sgd[i_]
        if sg_["pax"] or abs(P_[1][1] - e_[1]) > 0.3 * abs(P_[1][0] - e_[0]) + 0.05: return
        _aus = (e_[0] - xpos(N_, SD[N_][0])) * (1 if e_[0] > P_[1][0] else -1)      # über die Weiche hinaus verlängert (Mindestlänge)
        if not -10 <= _aus <= 60 or abs(ypos(N_) - e_[1]) > 1: return
        if not any(N_ in w_["nodes"] for i2_, w_ in ways.items() if i2_ not in _gez): return
        dr_ = 1 if e_[0] > P_[1][0] else -1; fr_ = 1.5 * CFG["lane_px"]      # vor der Spitze 1,5 Ebenen frei (Prüfung GP)
        def _belegt(x_, y_, ux_, uy_):
            sp_ = _LS([(x_ + 2 * ux_, y_ + 2 * uy_), (x_ + 14 * ux_, y_ + 14 * uy_)]); st_ = _LS([(x_ + 2 * ux_, y_ + 2 * uy_), (x_ + (12 + fr_) * ux_, y_ + (12 + fr_) * uy_)])
            return any(g_.distance(sp_) < 5 or g_.distance(st_) < 0.5 for k_, g_ in geo_.items() if k_ != eig_) \
                or any(st_.distance(_Pt(f_)) < 5 for f_ in _fest)
        if _belegt(e_[0], e_[1], dr_, 0.0):
            # kurzes Ende hinter der letzten Schräge: Pfeil in deren Richtung statt waagrecht (wie ein Weichenpfeil)
            m_ = next((i2_ for i2_ in range(1, len(P_) - 1) if math.dist(P_[i2_], P_[i2_ + 1]) > 8), None)
            def _stumpf():         # kein Platz für den Pfeil: Stumpen mit Prellbock (REGELN 1.14)
                dots.append((e_[0], e_[1], False, bool(sg_.get("schmal")))); _fest.append((e_[0], e_[1]))
                n_neu.append(f"{sg_['way']} bei {e_[0]:.0f}/{e_[1]:.0f} Prellbock"); return True
            if m_ is None or abs(P_[m_][1] - P_[m_ + 1][1]) < 8 or _LS(P_[:m_ + 1]).length > 25 or len(_teile(eig_[0])) > 1: return _stumpf()
            a_, b_ = P_[m_], P_[m_ + 1]; l_ = math.dist(a_, b_); ux_, uy_ = (a_[0] - b_[0]) / l_, (a_[1] - b_[1]) / l_
            if _belegt(a_[0], a_[1], ux_, uy_): return _stumpf()
            ang_ = math.atan2(uy_, ux_); d_ = eig_[0]
            nd_ = f"M{a_[0]:.1f},{a_[1]:.1f}" + "".join(f"L{p_[0]:.1f},{p_[1]:.1f}" for p_ in P_[m_ + 1:])
            for k_ in (True, False): svg_paths[k_] = [nd_ if q_ == d_ else q_ for q_ in svg_paths[k_]]
            DBG[:] = [(i2_, nd_ if q_ == d_ else q_) for i2_, q_ in DBG]
            if d_ in R45_TEIL: R45_TEIL[nd_] = R45_TEIL[d_]
            STUBS.append((a_[0], a_[1], ang_)); PFEIL_ZIEL.append((a_[0], a_[1], ang_, _herkunft(next((x for x in (sg_.get("group") or [sg_]) if N_ in (x["nodes"][0], x["nodes"][-1])), sg_), N_)))
            _fest.append((a_[0], a_[1])); n_neu.append(f"{sg_['way']} bei {e_[0]:.0f}/{e_[1]:.0f} Pfeil schräg")
            return True
        grp_ = next((x for x in (sg_.get("group") or [sg_]) if N_ in (x["nodes"][0], x["nodes"][-1])), sg_)
        arrows.append((e_[0], e_[1], dr_)); PFEIL_ZIEL.append((e_[0], e_[1], 0.0 if dr_ > 0 else math.pi, _herkunft(grp_, N_)))
        _fest.append((e_[0], e_[1])); n_neu.append(f"{sg_['way']} bei {e_[0]:.0f}/{e_[1]:.0f} Pfeil")
    for _runde in range(60):
        da_ = {d_: k_ for k_ in (True, False) for d_ in svg_paths[k_]}
        geo_ = {}                    # (d, Nr. Teilpfad) -> Linie
        for d_ in da_:
            for j_, t_ in enumerate(_teile(d_)):
                P_ = _poly(t_)
                if len(P_) > 1 and _LS(P_).length >= 1.0: geo_[(d_, j_)] = _LS(P_)      # Reste unter 1 px sind kein Anschluss (Giesshübel)
        an_ = collections.defaultdict(set)          # Knoten -> gezeichnete d
        for i_, d_ in DBG:                          # R45 merkt sich eine zweifarbige Gerade als einen Text: ihre Teile suchen
            if i_ in _sgd:
                for q_ in ([d_] if d_ in da_ else [t_ for t_ in da_ if len(t_) > 12 and t_ in d_]):
                    for n_ in _enden_von(i_)[1]: an_[n_].add(q_)
        getan = False
        for i_, d_ in list(DBG):
            if d_ not in da_ or i_ not in _sgd: continue
            T_ = _teile(d_); gl_ = [(j_, geo_[(d_, j_)]) for j_ in range(len(T_)) if (d_, j_) in geo_]
            if not gl_: continue
            ids_ = {q_ for q_, e_ in DBG if e_ == d_}
            kn_ = {n_ for q_ in ids_ if q_ in _sgd for n_ in _enden_von(q_)[0] if n_ in SD and n_ in home}
            for j_, L_ in gl_:
                for vorn in (True, False):
                    P_ = list(L_.coords) if vorn else list(L_.coords)[::-1]      # P_[0] = Ende
                    e_ = P_[0]; key_ = (d_, j_, vorn)
                    if key_ in versucht: continue
                    E_ = _Pt(e_)
                    if any(math.dist(e_, f_) < 8 for f_ in _fest): continue
                    _da = [k_ for k_, g_ in geo_.items() if k_ != (d_, j_) and g_.distance(E_) <= 1.5]
                    if _da:
                        # Weiche, an der die gezeichneten Gleise von derselben Seite her zusammenlaufen, das gemeinsame Gleis geht in eine
                        # weggelassene Anlage weiter: der Pfeil steht an der Weiche (Killwangen 356909998 zum RB Limmattal; RG2, 25.12.2026)
                        def _hier(g_):
                            c_ = list(g_.coords); c_ = c_ if math.dist(c_[0], e_) <= 1.5 else c_[::-1]
                            return math.dist(c_[0], e_) <= 1.5 and (c_[1][0] - c_[0][0]) * (P_[1][0] - e_[0]) > 0
                        _wn = [n_ for n_ in kn_ if abs(xpos(n_, SD[n_][0]) - e_[0]) < 1.5 and abs(ypos(n_) - e_[1]) < 1]
                        if _wn and all(_hier(geo_[k_]) for k_ in _da):
                            versucht.add(key_)
                            if _weiter_pfeil(i_, _wn[0], e_, P_, {k_: g_ for k_, g_ in geo_.items() if k_ not in _da}, (d_, j_)): getan = True; break
                        continue
                    versucht.add(key_)
                    nk_ = sorted(kn_, key=lambda n_: abs(xpos(n_, SD[n_][0]) - e_[0]) + abs(ypos(n_) - e_[1]))[:1]
                    if not nk_: continue
                    N_ = nk_[0]
                    if abs(ypos(N_) - e_[1]) > 3 * CFG["lane_px"]: continue
                    nb_ = [(k_, g_) for k_, g_ in geo_.items() if k_[0] != d_ and k_[0] in an_[N_]]
                    if not nb_:
                        if _weiter_pfeil(i_, N_, e_, P_, geo_, (d_, j_)): getan = True; break
                        continue
                    fremd_ = [g_ for k_, g_ in geo_.items() if k_[0] != d_ and k_[0] not in an_[N_]]
                    neu_ = None; art_ = ""; knapp_ = None
                    def _haengt(weg_):       # endet am weggeschnittenen Stück ein anderes Gleis, das sonst nirgends anschliesst?
                        for k_, g2_ in geo_.items():
                            if k_[0] == d_ or k_[0] in an_[N_]: continue
                            for k2_ in (_Pt(g2_.coords[0]), _Pt(g2_.coords[-1])):
                                if weg_.distance(k2_) < 1.0 and not any(g3_.distance(k2_) < 1.5 for k3_, g3_ in geo_.items() if k3_ not in (k_, (d_, j_))): return True
                        return False
                    def _rund_an(c_, b_, g_, frei_):     # Bogen am Ansatz c auf Nachbar g; b = Richtung ins eigene Gleis
                        s_ = g_.project(_Pt(c_)); r_ = min(R_, frei_ - 0.5)
                        if r_ < 1.5: return None, False
                        gut_ = None; schraeg_ = False
                        # läuft der Nachbar am Ansatz schon in dieselbe Richtung (seine eigene Ausrundung), braucht es keinen Bogen
                        q0_, q1_ = g_.interpolate(max(s_ - 1.5, 0)), g_.interpolate(min(s_ + 1.5, g_.length)); lq_ = q0_.distance(q1_)
                        if lq_ > 0.1 and abs((q1_.x - q0_.x) * b_[1] - (q1_.y - q0_.y) * b_[0]) / lq_ < 0.6: return None, False
                        for ds_ in (-r_, r_):
                            if not 0 <= s_ + ds_ <= g_.length: continue
                            q_ = g_.interpolate(s_ + ds_); ux_, uy_ = (q_.x - c_[0]) / r_, (q_.y - c_[1]) / r_
                            if abs(ux_ * b_[1] - uy_ * b_[0]) > 0.3: schraeg_ = True
                            if ux_ * b_[0] + uy_ * b_[1] < -0.3: gut_ = (q_.x, q_.y)
                        return gut_, schraeg_
                    # (a) kürzen bis zur Berührung
                    lauf_ = 0.0; hit_ = None
                    G_ = _LS(P_)
                    for s_ in np.arange(0.5, min(MAX_K, G_.length) + 0.01, 0.5):
                        q_ = G_.interpolate(s_)
                        t_ = min(nb_, key=lambda z_: z_[1].distance(q_))
                        if t_[1].distance(q_) <= 0.6: hit_ = (s_, (q_.x, q_.y), t_[1]); break
                    if not hit_ and all(g_.distance(E_) > 2.5 for k_, g_ in geo_.items() if k_ != (d_, j_)):
                        # knapp daneben: ganzes Stück, das dicht neben dem Nachbarn herläuft, weglassen und an seinem Anfang anschliessen
                        for s_ in np.arange(0.0, min(1.5 * MAX_K, G_.length - 1) + 0.01, 0.5):
                            q_ = G_.interpolate(s_)          # bei gleicher Nähe der Nachbar, der in der Flucht liegt
                            t_ = min(nb_, key=lambda z_: (z_[1].distance(q_) > 4.0, abs(z_[1].interpolate(z_[1].project(q_)).y - q_.y) > 0.3, z_[1].distance(q_)))
                            if t_[1].distance(q_) > 4.0:
                                if hit_: break
                                if s_ > 20: break
                                continue
                            hit_ = (s_, (q_.x, q_.y), t_[1])
                        if hit_:
                            z_ = hit_[2].interpolate(hit_[2].project(_Pt(hit_[1]))); knapp_ = (hit_[0], (z_.x, z_.y), hit_[2])
                            rest_ = [knapp_[1]] + [p_ for p_ in P_ if G_.project(_Pt(p_)) > knapp_[0] + 1.0 and (math.dist(p_, knapp_[1]) > 8 or p_ == P_[-1])]
                            # Bogen zu einer früheren Schräge, die nicht mehr dort liegt: gerade auf den Nachbarn in der Flucht
                            m_ = next((i2_ for i2_ in range(len(P_) - 1) if abs(P_[i2_][1] - P_[i2_ + 1][1]) < 0.05), None)
                            if m_ and G_.project(_Pt(P_[m_])) < 14:
                                fl_ = [(abs(c2_[0] - P_[m_][0]), c2_[0]) for k_, g_ in nb_ for c2_ in g_.coords
                                       if abs(c2_[1] - P_[m_][1]) < 0.1 and (c2_[0] - P_[m_][0]) * (P_[m_][0] - P_[m_ + 1][0]) >= 0]
                                if fl_ and min(fl_)[0] < 12: rest_ = [(min(fl_)[1], P_[m_][1])] + P_[m_:]
                            weg_ = _LS([G_.interpolate(t_).coords[0] for t_ in np.linspace(0, max(knapp_[0] - 2.5, 0.01), 12)])
                            if not _haengt(weg_):
                                neu_ = (rest_, hit_[2]); art_ = f"herangeführt, {knapp_[0]:.0f} px weg"
                            hit_ = None
                    if neu_: pass
                    elif hit_:
                        s_, c_, g_ = hit_
                        # genauer Schnittpunkt
                        x_ = G_.intersection(g_)
                        if not x_.is_empty and x_.distance(_Pt(c_)) < 2:
                            from shapely.ops import nearest_points as _np2
                            z_ = _np2(x_, _Pt(c_))[0]; c_ = (z_.x, z_.y); s_ = G_.project(z_)
                        # mündet der Nachbar mit seiner eigenen Ausrundung ein, endet das Gleis erst an deren Ende (kein Knubbel)
                        for k2_ in (g_.coords[0], g_.coords[-1]):
                            z_ = _Pt(k2_)
                            if G_.distance(z_) < 0.3 and s_ < G_.project(z_) <= s_ + 12:
                                g3_ = _LS([G_.interpolate(t_).coords[0] for t_ in np.linspace(s_, G_.project(z_), 6)])
                                if max(g_.distance(_Pt(p_)) for p_ in g3_.coords) < 1.0: s_ = G_.project(z_); c_ = k2_; break
                        # läuft der Nachbar mit einer Ausrundung in die Richtung des Gleises ein: bis dorthin kürzen, wo beide aufeinander liegen
                        # (sonst steht das Ende als Knubbel neben dem Bogen)
                        t_ = next((s_ + q_ * 0.5 for q_ in range(0, 25) if g_.distance(G_.interpolate(s_ + q_ * 0.5)) < 0.12 and g_.distance(G_.interpolate(s_ + q_ * 0.5 + 2)) < 0.12), None)
                        if t_ is not None and t_ > s_ and t_ < G_.length - 2: s_ = t_; c_ = G_.interpolate(t_).coords[0]
                        # hängt am weggeschnittenen Stück etwas anderes?
                        weg_ = _LS([G_.interpolate(t_).coords[0] for t_ in np.linspace(0, max(s_ - 2.5, 0.01), 12)])
                        if s_ >= 4 and not _haengt(weg_):      # unter 4 px bleibt die Kurve, wie sie ist
                            rest_ = [c_] + [p_ for p_ in P_ if G_.project(_Pt(p_)) > s_ + 0.05]
                            neu_ = (rest_, g_); art_ = f"gekürzt {s_:.0f} px"
                    else:
                        # (b) verlängern
                        def _strahl(p_, u_):
                            S_ = _LS([(p_[0] + 0.05 * u_[0], p_[1] + 0.05 * u_[1]), (p_[0] + MAX_V * u_[0], p_[1] + MAX_V * u_[1])]); best_ = None
                            for k_, g_ in nb_:
                                x_ = S_.intersection(g_)
                                if x_.is_empty: continue
                                z_ = min((_Pt(c2_) for h_ in getattr(x_, "geoms", [x_]) for c2_ in h_.coords), key=lambda z2_: z2_.distance(_Pt(p_)))
                                if best_ is None or z_.distance(_Pt(p_)) < best_[0]: best_ = (z_.distance(_Pt(p_)), (z_.x, z_.y), g_)
                            if best_ is None: return None
                            if best_[0] > 1 and any(_LS([p_, best_[1]]).distance(g_) < 0.5 for g_ in fremd_): return None
                            return best_
                        q_ = P_[1]; l_ = math.dist(e_, q_); u_ = ((e_[0] - q_[0]) / l_, (e_[1] - q_[1]) / l_)
                        z_ = _strahl(e_, u_)
                        if z_: neu_ = ([z_[1]] + P_, z_[2]); art_ = f"verlängert {z_[0]:.0f} px"
                        else:
                            # (c) letzte Gerade weiter statt in den Bogen
                            m_ = next((i2_ for i2_ in range(1, len(P_) - 1) if math.dist(P_[i2_], P_[i2_ + 1]) > 8), None)
                            if m_ is not None and _LS(P_[:m_ + 1]).length < 25:
                                a_, b_ = P_[m_], P_[m_ + 1]; l_ = math.dist(a_, b_); z_ = _strahl(a_, ((a_[0] - b_[0]) / l_, (a_[1] - b_[1]) / l_))
                                if z_: neu_ = ([z_[1]] + P_[m_:], z_[2]); art_ = f"Gerade verlängert {z_[0]:.0f} px"
                    if not neu_: continue
                    Q_, g_ = neu_
                    # fiele das Stück ganz weg und beginnt dort ein Weichenpfeil, bleibt es (Überstand am Pfeil, Cornaux): sonst zöge
                    # kappen.ausrichten das andere Gleis auf den Pfeil
                    if (len(Q_) < 2 or _LS(Q_).length < 1) and any(math.dist(z_, Q_[-1]) < 8 for k_, g2_ in geo_.items() for z_, y_ in ((g2_.coords[0], g2_.coords[-1]), (g2_.coords[-1], g2_.coords[0])) if any(math.dist(y_, (s2_[0], s2_[1])) < 1 for s2_ in STUBS)): continue
                    if len(Q_) < 2 or _LS(Q_).length < 1.0 or (_LS(Q_).length < 12 and any(g2_.buffer(0.6).contains(_LS(Q_[1:] if len(Q_) > 2 else Q_)) for k_, g2_ in geo_.items() if k_ != (d_, j_))):
                        txt_ = ""                # Rest liegt ganz auf einem anderen Gleis
                    else:
                        c_ = Q_[0]; q_ = Q_[1]
                        if math.dist(c_, q_) < 0.3 and len(Q_) > 2: Q_ = [c_] + Q_[2:]; q_ = Q_[1]
                        l_ = math.dist(c_, q_); b_ = ((q_[0] - c_[0]) / l_, (q_[1] - c_[1]) / l_)
                        bog_, schr_ = _rund_an(c_, b_, g_, l_)
                        if bog_ and schr_ and not (knapp_ and abs(b_[1]) < 0.05):
                            r_ = min(R_, l_ - 0.5)
                            txt_ = f"M{bog_[0]:.1f},{bog_[1]:.1f}Q{c_[0]:.1f},{c_[1]:.1f} {c_[0] + b_[0] * r_:.1f},{c_[1] + b_[1] * r_:.1f}"
                        else: txt_ = f"M{c_[0]:.1f},{c_[1]:.1f}"
                        txt_ += "".join(f"L{p_[0]:.1f},{p_[1]:.1f}" for p_ in Q_[1:])
                        # gerades Gleis wieder als H (spätere Regeln erkennen Gleise daran)
                        txt_ = re.sub(r"(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),\2(?=$)", r"\1,\2H\3", txt_)
                        mm_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),(-?[\d.]+)", txt_)
                        if mm_:                  # «M…L…» gilt später als Pfeilstummel: Mittelpunkt dazu
                            v_ = list(map(float, mm_.groups())); txt_ = f"M{v_[0]:.1f},{v_[1]:.1f}L{(v_[0] + v_[2]) / 2:.1f},{(v_[1] + v_[3]) / 2:.1f}L{v_[2]:.1f},{v_[3]:.1f}"
                    nd_ = " ".join([t_ for t2_, t_ in enumerate(T_[:j_] + ([txt_] if txt_ else []) + T_[j_ + 1:])])
                    svg_paths[da_[d_]] = [q_ for q_ in [nd_ if q2_ == d_ else q2_ for q2_ in svg_paths[da_[d_]]] if q_]
                    DBG[:] = [(i2_, nd_ if q2_ == d_ else q2_) for i2_, q2_ in DBG if nd_ or q2_ != d_]   # ganz weggefallen: kein leerer Pfad
                    if d_ in R45_TEIL: R45_TEIL[nd_] = R45_TEIL[d_]
                    n_neu.append(f"{_sgd[i_]['way']} bei {e_[0]:.0f}/{e_[1]:.0f} {art_}")
                    getan = True; break
                if getan: break
            if getan: break
        if not getan: break
    return n_neu
# REGELN 1.30 (T0 lose Enden A, 23.12.2026, Les Avants): kurzes Stumpfgleis hinter einer Weiche. Die Schräge braucht mehr Länge als
# das Gleis hat und endet erst hinter seinem Prellbock; das Gleis lag als loses Stück daneben. Der Prellbock kommt ans Ende der Schräge.
def _prellbock_nachfuehren():
    _enden = lambda d_: [(float(x_), float(y_)) for x_, y_ in re.findall(r"^M(-?[\d.]+),(-?[\d.]+)", d_)] + [_ende(d_)]
    def _ende(d_):
        x_ = y_ = 0.0
        for c_, a_ in re.findall(r"([MLHQ])([^MLHQ]*)", d_):
            v_ = [float(q_) for q_ in re.findall(r"-?\d+\.?\d*", a_)]
            if c_ == "H": x_ = v_[-1]
            else: x_, y_ = v_[-2:]
        return x_, y_
    erg_ = []
    for i_, dt_ in enumerate(dots):
        alle_ = [d_ for k_ in (True, False) for d_ in svg_paths[k_] if d_.count("M") == 1]
        for d_ in alle_:
            m_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", d_)
            if not m_: continue
            a_, y_, b_ = map(float, m_.groups())
            if abs(y_ - dt_[1]) > 0.6 or abs(b_ - a_) > 20 or min(abs(a_ - dt_[0]), abs(b_ - dt_[0])) > 0.6: continue
            x2_ = b_ if abs(a_ - dt_[0]) <= 0.6 else a_; dr_ = 1 if dt_[0] > x2_ else -1        # dr_: von der Weiche zum Prellbock
            if any(math.dist(z_, (x2_, y_)) < 2 for o_ in alle_ if o_ != d_ for z_ in _enden(o_)): continue      # angeschlossen
            z_ = [q_ for o_ in alle_ if o_ != d_ and "Q" in o_ for q_ in _enden(o_)
                  if abs(q_[1] - y_) < 0.6 and 0 < (q_[0] - dt_[0]) * dr_ < 30 and not any(math.dist(q_, e_) < 2 for u_ in alle_ if u_ not in (o_, d_) for e_ in _enden(u_))]
            if len(z_) != 1: continue
            for k_ in (True, False): svg_paths[k_] = [q_ for q_ in svg_paths[k_] if q_ != d_]
            DBG[:] = [t_ for t_ in DBG if t_[1] != d_]
            dots[i_] = (z_[0][0], z_[0][1]) + tuple(dt_[2:]); erg_.append(f"{dt_[0]:.0f}/{y_:.0f} -> {z_[0][0]:.0f}")
            for k2_, d2_ in enumerate(dots):      # Nachbar an derselben Weiche: sein Prellbock läge auf der Schräge, gleich lang ziehen
                if k2_ != i_ and abs(d2_[1] - y_) < CFG["lane_px"] and 0 < (z_[0][0] - d2_[0]) * dr_ < 20:
                    svg_paths[bool(d2_[2])].append(f"M{d2_[0]:.1f},{d2_[1]:.1f}H{z_[0][0]:.1f}"); dots[k2_] = (z_[0][0],) + tuple(d2_[1:])
            break
    return erg_
# REGELN 1.30 (Daniel 24.12.2026, Cornaux «kleiner Knubbel, wo der Überstand war»): am Stück ohne Länge läuft nichts weiter; eine
# Schräge, die dort in die Ausrundung ausläuft, stünde über den Weichenpfeil hinaus und endet darum gerade am Gleis.
for _xo, _yo in _OHNE_LAENGE:
    for _d in [q_ for k_ in (True, False) for q_ in svg_paths[k_]]:
        _m = re.fullmatch(r"(M.*)Q(-?[\d.]+),(-?[\d.]+) (-?[\d.]+),(-?[\d.]+)(?:H(-?[\d.]+))?", _d)
        if not _m or max(abs(float(_m[6] or _m[4]) - _xo), abs(float(_m[5]) - _yo), abs(float(_m[3]) - _yo)) > 0.6: continue
        _d2 = f"{_m[1]}L{_m[2]},{_m[3]}"
        for k_ in (True, False): svg_paths[k_] = [_d2 if q_ == _d else q_ for q_ in svg_paths[k_]]
        DBG[:] = [(a_, _d2 if q_ == _d else q_) for a_, q_ in DBG]; D_ID[:] = [(a_, _d2 if q_ == _d else q_) for a_, q_ in D_ID]
        print(f"REGELN 1.30: Schräge endet gerade am Gleis: {_xo:.0f}/{_yo:.0f}")
_npb = _prellbock_nachfuehren()
if _npb: print("REGELN 1.30: Prellbock ans Ende der Schräge:", "; ".join(_npb))
_nan = _anschluss_nachfuehren()
if _nan: print("REGELN 1.30: Anschluss nachgeführt:", "; ".join(_nan))

# REGELN 2.4 (Daniel, Olten Ost dmr7: «diese sehen nun wie eine DKW aus … Regel, die merkt, dass Weichen fast zur DKW werden»): münden
# an einem Gleis von beiden Seiten zwei Verbindungen an verschiedenen Weichen fast in einer Flucht (unter FLUCHT_MIN), sieht das wie
# eine DKW aus. Die Verbindung, die auf ihrer Länge Spiel hat, rückt zu ihrer eigenen Weiche hin, bis FLUCHT_ZIEL Abstand ist oder das
# Spiel aufgebraucht ist. Liegt auf dem Weg eine andere Weiche, rückt stattdessen die Verbindung gegenüber samt ihrer Weiche in die
# andere Richtung, wenn dort auf beiden Gleisen Platz ist. Sonst bleibt alles. Alle Pläne, kein Schalter.
FLUCHT_MIN, FLUCHT_ZIEL = 14.0, 28.0
_ZV = r"(-?[\d.]+)"
VERB_PFAD = re.compile(rf"M{_ZV},{_ZV}H{_ZV}Q{_ZV},{_ZV} {_ZV},{_ZV}L{_ZV},{_ZV}Q{_ZV},{_ZV} {_ZV},{_ZV}H{_ZV}\s*")
def _schraegen_lesen():
    """Teilpfade, Schrägen mit ihrem Knick, Weichen/Knicke auf den Gleisen, gerade Stücke (mit Dicke) und die Prüfung «läuft gerade durch»"""
    Z_ = _ZV
    teile_ = [(k_, d_, t_.strip()) for k_ in (True, False) for d_ in svg_paths[k_] for t_ in re.split(r"(?=M)", d_) if t_.strip()]
    enden_ = []                                  # Schrägen mit ihrem Knick am waagrechten Gleis: (x, y, Steigung dx/dy, Seite, Teilpfad)
    punkte_ = []                                 # alle Knicke und Enden (Weichen) auf den Gleisen
    for k_, d_, t_ in teile_:
        P_ = []
        for c_, a_ in re.findall(r"([MLHQ])([^MLHQ]*)", t_):
            v_ = [float(q_) for q_ in re.findall(r"-?\d+\.?\d*", a_)]
            if c_ == "H": P_.append((v_[-1], P_[-1][1]))
            elif c_ == "Q": P_.append((v_[0], v_[1]))            # Knick statt Ausrundung
            else: P_ += [(v_[i_], v_[i_ + 1]) for i_ in range(0, len(v_) - 1, 2)]
        P_ = [p_ for i_, p_ in enumerate(P_) if i_ == 0 or math.dist(p_, P_[i_ - 1]) > 0.3]
        # Zwischenpunkte auf der Geraden (Ende der Schräge vor der Ausrundung) weglassen
        P_ = [p_ for i_, p_ in enumerate(P_) if i_ in (0, len(P_) - 1) or abs((p_[0] - P_[i_ - 1][0]) * (P_[i_ + 1][1] - p_[1]) - (p_[1] - P_[i_ - 1][1]) * (P_[i_ + 1][0] - p_[0]))
              > 0.05 * math.dist(p_, P_[i_ - 1]) * math.dist(p_, P_[i_ + 1])]
        if len(P_) < 2: continue
        for (xa_, ya_), (xb_, yb_) in zip(P_, P_[1:]):
            if abs(yb_ - ya_) < 8 or not 0.4 < abs(xb_ - xa_) / abs(yb_ - ya_) < 0.75: continue
            m_ = (xb_ - xa_) / (yb_ - ya_)
            enden_ += [(xa_, ya_, m_, 1 if yb_ > ya_ else -1, t_), (xb_, yb_, m_, 1 if ya_ > yb_ else -1, t_)]
        for p_ in (P_[0], P_[-1]): punkte_.append((p_[0], p_[1], t_))
        punkte_ += [(p_[0], p_[1], t_) for p_ in P_[1:-1]]
    ger_ = [(float(a_), float(y_), float(b_)) for _, _, t_ in teile_ for a_, y_, b_ in re.findall(rf"^M{Z_},{Z_}H{Z_}$", t_)]
    ger_ += [(float(a_), float(y_), float(b_)) for _, _, t_ in teile_ for a_, y_, b_ in re.findall(rf"^M{Z_},{Z_}L{Z_},\2$", t_)]      # Handlinie
    gerk_ = [(k_, float(a_), float(y_), float(b_)) for k_, _, t_ in teile_ for a_, y_, b_ in re.findall(rf"M{Z_},{Z_}H{Z_}", t_)] + \
            [(k_, float(a_), float(y_), float(b_)) for k_, _, t_ in teile_ for a_, y_, b_ in re.findall(rf"M{Z_},{Z_}L{Z_},\2(?=$|[QL])", t_)]
    def _gerade(y_, xa_, xb_):                   # läuft das Gleis auf der Höhe y von xa bis xb gerade durch?
        lo_, hi_ = min(xa_, xb_), max(xa_, xb_)
        for a_, _, b_ in sorted((min(g_[0], g_[2]), g_[1], max(g_[0], g_[2])) for g_ in ger_ if abs(g_[1] - y_) < 0.6):
            if a_ <= lo_ + 0.6 and b_ > lo_: lo_ = b_
        return lo_ >= hi_ - 0.6
    return teile_, enden_, punkte_, gerk_, _gerade
def _teilpfad_tausch(alt_, neu_):
    for d2_ in [z_ for q_ in (True, False) for z_ in svg_paths[q_] if alt_ in z_]:
        dn_ = d2_.replace(alt_, neu_)
        for q_ in (True, False): svg_paths[q_] = [dn_ if z_ == d2_ else z_ for z_ in svg_paths[q_]]
        DBG[:] = [(i_, dn_ if z_ == d2_ else z_) for i_, z_ in DBG]; D_ID[:] = [(i_, dn_ if z_ == d2_ else z_) for i_, z_ in D_ID]
        if d2_ in R45_TEIL: R45_TEIL[dn_] = R45_TEIL[d2_]
# REGELN 1.14/1.30 (25.12.2026, Pin zcmv, Biel Gl. 6/7): eine Verbindung braucht für ihre Schräge mehr Länge als in OSM und kommt
# erst hinter ihrer Weiche an; das Gleis, das dort auf der anderen Seite weggeht, beginnt aber an der Weiche. So bliebe davor ein
# loses Stück, und der Fahrweg ginge nur mit Richtungswechsel. Die Verbindung beginnt darum früher auf ihrem eigenen Gleis, wenn
# es dort gerade durchläuft und keine andere Weiche dazwischen liegt. Alle Pläne, kein Schalter.
def _ankunft_an_weiche():
    teile_, enden_, punkte_, gerk_, _ = _schraegen_lesen()
    for i_, d_ in list(DBG):
        sg = next((x for x in segs if x["id"] == i_), None)
        m_ = VERB_PFAD.fullmatch(d_.strip()) if sg else None
        if not m_: continue
        x0, y0, h0, qa, _, a2, ay, b1, by, qb, y1, b2, _, h1 = map(float, m_.groups())
        if abs(y1 - y0) < 8: continue
        for vorn_ in (True, False):                   # Ankunft am rechten bzw. am linken Ende
            n_, nz_ = (sg["nodes"][-1], sg["nodes"][0]) if vorn_ else (sg["nodes"][0], sg["nodes"][-1])
            if n_ not in SD or n_ not in home or nz_ not in SD: continue
            r_ = 1 if vorn_ else -1; xk_, yk_, xe_ = (qb, y1, h1) if vorn_ else (qa, y0, x0)
            ys_, xs_ = (y0, x0) if vorn_ else (y1, h1)
            xn_ = xpos(n_, SD[n_][0]); v_ = (xe_ - xn_) * r_
            if v_ < 8 or abs(ypos(n_) - yk_) > 0.6: continue
            sz_ = 1 if ys_ > yk_ else -1                # von dieser Seite kommt die Verbindung
            if not any(e_[4] != d_.strip() and abs(e_[1] - yk_) < 0.6 and -1 <= (e_[0] - xn_) * r_ < v_ - 4 and e_[3] == -sz_ and e_[2] * e_[3] * r_ > 0 for e_ in enden_): continue
            # eigenes Gleis: Höhe des geraden Stücks, das bis zur Weiche reicht
            yg_ = min({g_[2] for g_ in gerk_ if abs(g_[2] - ys_) < 4 and abs(g_[3] - g_[1]) > 8}, key=lambda y_: abs(y_ - ys_), default=None)
            if yg_ is None: continue
            xz_ = xs_ - r_ * v_
            lo_, hi_ = min(xz_, xs_) , max(xz_, xs_); frei_ = lo_
            for a_, b_ in sorted((min(g_[1], g_[3]), max(g_[1], g_[3])) for g_ in gerk_ if abs(g_[2] - yg_) < 0.6):
                if a_ <= frei_ + 0.8: frei_ = max(frei_, b_)
            if frei_ < hi_ - 9: continue               # Gleis läuft dort nicht gerade durch
            if any(abs(e_[1] - yg_) < 0.6 and e_[4] != d_.strip() and lo_ + 4 < e_[0] < hi_ - 14 for e_ in enden_): continue      # andere Weiche dazwischen
            s_ = -r_ * v_; dy_ = yg_ - ys_
            if vorn_: neu_ = f"M{x0 + s_:.1f},{yg_:.1f}H{h0 + s_:.1f}Q{qa + s_:.1f},{yg_:.1f} {a2 + s_:.1f},{ay + dy_:.1f}L{b1 + s_:.1f},{by:.1f}Q{qb + s_:.1f},{y1:.1f} {b2 + s_:.1f},{y1:.1f}H{h1 + s_:.1f}"
            else: neu_ = f"M{x0 + s_:.1f},{y0:.1f}H{h0 + s_:.1f}Q{qa + s_:.1f},{y0:.1f} {a2 + s_:.1f},{ay:.1f}L{b1 + s_:.1f},{by + dy_:.1f}Q{qb + s_:.1f},{yg_:.1f} {b2 + s_:.1f},{yg_:.1f}H{h1 + s_:.1f}"
            _teilpfad_tausch(d_.strip(), neu_); NETZ_X[nz_] = xz_
            return f"{xe_:.0f}/{yk_:.0f} um {v_:.0f} px"
    return None
for _ in range(20):
    _av = _ankunft_an_weiche()
    if not _av: break
    print("REGELN 1.14 Verbindung kommt an ihrer Weiche an:", _av)
# REGELN 2.4 (26.12.2026, Pins 2v5d/kqae, Biel 1603570836 und 1599240297): an einer DKW, deren eine Linie von einer Nebenebene auf das
# Gleis und auf der anderen Seite gleich wieder in derselben Richtung hinunterführt, läuft diese Linie gerade durch (eine Schräge, kein
# Zwischenstück auf dem Gleis). Das Nebengleis rückt dafür bis zur Weiche der anderen Schräge nach. Alle Pläne, kein Schalter.
def _dkw_durch():
    arme_ = collections.defaultdict(list)
    for sg in segs:
        for n_ in (sg["nodes"][0], sg["nodes"][-1]): arme_[n_].append(sg)
    for n_, A_ in arme_.items():
        if len(A_) != 4 or n_ not in SD or n_ not in home or n_ in R45_DKW or n_ in R44_DKW: continue
        kreuz_ = ntag.get(n_, {}).get("railway") == "railway_crossing"       # reine Kreuzung: gleiche Regel ohne Symbol (1.1.2027, Pin 0vou, Estavayer 1407525900)
        if not kreuz_ and ntag.get(n_, {}).get("railway") != "switch" or ntag[n_].get("railway:switch") == "default": continue      # reine Gleiskreuzung oder in OSM ausdrücklich einfache Weiche (Bern 794609904, Rothrist 1699941410)
        teile_, enden_, punkte_, gerk_, _gerade = _schraegen_lesen()
        xn_, yn_ = xpos(n_, SD[n_][0]), ypos(n_); id_ = {x["id"] for x in A_}
        eig_ = [t_ for i_, d_ in DBG if i_ in id_ for t_ in re.split(r"(?=M)", d_) if t_.strip()]; eig_ = {t_.strip() for t_ in eig_}
        kn_ = [e_ for e_ in enden_ if e_[4] in eig_ and abs(e_[1] - yn_) < 0.6 and abs(e_[0] - xn_) < 30]
        for e_ in kn_:
            m_ = VERB_PFAD.fullmatch(e_[4]); r_ = 1 if e_[2] * e_[3] < 0 else -1          # r_: Richtung, in der e_ zur DKW kommt (1 = nach rechts)
            if not m_ or any(x["pax"] for i_, d_ in DBG if e_[4] in d_ for x in A_ if x["id"] == i_): continue       # nur das Nebengleis rückt
            g_ = [f_ for f_ in ([q_ for q_ in enden_ if abs(q_[1] - yn_) < 0.6 and abs(q_[0] - xn_) < 6] if kreuz_ else kn_) if f_[4] != e_[4] and f_[3] == -e_[3] and f_[2] * e_[2] > 0 and 0.5 < (f_[0] - e_[0]) * r_ < 40]
            if len(g_) != 1 or not _gerade(yn_, e_[0], g_[0][0]): continue
            x0, y0, h0, qa, _, a2, ay, b1, by, qb, y1, b2, _, h1 = map(float, m_.groups()); s_ = g_[0][0] - e_[0]; kx_ = g_[0][0]
            fern_ = (qa, y0) if r_ > 0 else (qb, y1)                                              # Knick auf der Nebenebene
            if any(q_[2] != e_[4] and abs(q_[1] - fern_[1]) < 0.6 and 1 < (q_[0] - fern_[0]) * r_ < s_ * r_ + 8 for q_ in punkte_): continue
            v_ = np.array([g_[0][2] * g_[0][3], g_[0][3]], float); v_ = v_ / np.linalg.norm(v_) * 9            # bis hinter die Ausrundung der anderen Schräge
            if r_ > 0: neu_ = f"M{x0:.1f},{y0:.1f}H{h0 + s_:.1f}Q{qa + s_:.1f},{y0:.1f} {a2 + s_:.1f},{ay:.1f}L{kx_:.1f},{yn_:.1f}L{kx_ + v_[0]:.1f},{yn_ + v_[1]:.1f}"
            else: neu_ = f"M{kx_ + v_[0]:.1f},{yn_ + v_[1]:.1f}L{kx_:.1f},{yn_:.1f}L{b1 + s_:.1f},{by:.1f}Q{qb + s_:.1f},{y1:.1f} {b2 + s_:.1f},{y1:.1f}H{h1:.1f}"
            _teilpfad_tausch(e_[4], neu_)
            G_ = kreuz_ and VERB_PFAD.fullmatch(g_[0][4]); G_ = G_ and list(map(float, G_.groups()))      # Durchschneidung: auch die andere Hälfte ohne Bogen (Pin nyae)
            if G_ and abs(G_[3] - kx_) < 1 and abs(G_[4] - yn_) < 0.6: _teilpfad_tausch(g_[0][4], f"M{kx_:.1f},{yn_:.1f}L{G_[7]:.1f},{G_[8]:.1f}Q{G_[9]:.1f},{G_[10]:.1f} {G_[11]:.1f},{G_[12]:.1f}H{G_[13]:.1f}")
            elif G_ and abs(G_[9] - kx_) < 1 and abs(G_[10] - yn_) < 0.6: _teilpfad_tausch(g_[0][4], f"M{G_[0]:.1f},{G_[1]:.1f}H{G_[2]:.1f}Q{G_[3]:.1f},{G_[4]:.1f} {G_[5]:.1f},{G_[6]:.1f}L{kx_:.1f},{yn_:.1f}")
            if not kreuz_: R45_DKW[n_] = (kx_, yn_, e_[3] if r_ > 0 else -e_[3], -e_[3] if r_ > 0 else e_[3], any(x["pax"] for x in A_))
            NETZ_X[n_] = kx_
            return f"{n_} bei {kx_:.0f}/{yn_:.0f} um {s_:.0f} px"
    return None
for _ in range(20):
    _dd = _dkw_durch()
    if not _dd: break
    print("REGELN 2.4 DKW gerade durch:", _dd)
def _flucht_versetzen():
    slip_ = [(xpos(n_, SD[n_][0]), ypos(n_)) for n_, t_ in ntag.items() if "slip" in t_.get("railway:switch", "") and n_ in SD and n_ in home]
    erg_ = []
    teile_, enden_, punkte_, gerk_, _gerade = _schraegen_lesen()
    for k_, d_, t_ in teile_:
        m_ = VERB_PFAD.fullmatch(t_)
        if not m_: continue
        x0, y0, h0, qa, _, a2, ay, b1, by, qb, y1, b2, _, h1 = map(float, m_.groups())
        if abs(y1 - y0) < 8: continue
        for vorn_ in (True, False):
            xk_, yk_ = (qa, y0) if vorn_ else (qb, y1)
            seite_ = 1 if (y1 - y0 if vorn_ else y0 - y1) > 0 else -1
            stg_ = (qb - qa) / (y1 - y0)
            gegen_ = [e_ for e_ in enden_ if e_[4] != t_ and abs(e_[1] - yk_) < 0.6 and e_[3] == -seite_ and e_[2] * stg_ > 0 and abs(e_[0] - xk_) < FLUCHT_MIN]
            if not gegen_ or any(math.dist((xk_, yk_), z_) < 20 for z_ in slip_): continue
            g_ = min(gegen_, key=lambda e_: abs(e_[0] - xk_))
            if not _gerade(yk_, xk_, g_[0]): continue           # nicht dasselbe Gleis
            def _frei(y_, xa_, xb_, *ohne_):                       # keine andere Weiche zwischen xa und xb auf der Höhe y
                return not any(q_[2] not in ohne_ and abs(q_[1] - y_) < 0.6 and min(xa_, xb_) + 1 < q_[0] < max(xa_, xb_) - 1 for q_ in punkte_)
            r_ = -1 if vorn_ else 1                       # zur eigenen Weiche hin
            v_ = min((h0 - x0) if vorn_ else (h1 - b2), FLUCHT_ZIEL - abs(xk_ - g_[0]))
            if (xk_ - g_[0]) * r_ >= -0.5 and v_ >= 6 and _frei(y0, qa, qa + r_ * (v_ + 8), t_) and _frei(y1, qb, qb + r_ * (v_ + 8), t_):
                s_ = r_ * v_
                _teilpfad_tausch(t_, f"M{x0:.1f},{y0:.1f}H{h0 + s_:.1f}Q{qa + s_:.1f},{y0:.1f} {a2 + s_:.1f},{ay:.1f}L{b1 + s_:.1f},{by:.1f}Q{qb + s_:.1f},{y1:.1f} {b2 + s_:.1f},{y1:.1f}H{h1:.1f}")
                return [f"{xk_:.0f}/{yk_:.0f} um {s_:.0f} px"]
            # gegenüber: ganze Verbindung samt Weiche am gemeinsamen Gleis, ihr eigenes Gleis wird länger
            m2_ = VERB_PFAD.fullmatch(g_[4])
            if not m2_: continue
            X0, Y0, H0, QA, _, A2, AY, B1, BY, QB, Y1, B2, _, H1 = map(float, m2_.groups())
            r_ = 1 if g_[0] > xk_ else -1; v_ = FLUCHT_ZIEL - abs(xk_ - g_[0]); s_ = r_ * v_
            anf_ = abs(Y0 - yk_) < 0.6                            # gemeinsames Gleis am Anfang der Verbindung
            # fast genau in Flucht: die Reihenfolge der beiden Weichen in OSM gibt die Richtung vor (1.1.2027, Pin 61el, Suhr 1222190288)
            if abs(xk_ - g_[0]) < 4 and abs((X0 if anf_ else H1) - (x0 if vorn_ else h1)) > 4:
                r_ = 1 if (X0 if anf_ else H1) > (x0 if vorn_ else h1) else -1; v_ = FLUCHT_ZIEL - (g_[0] - xk_) * r_; s_ = r_ * v_
            if (r_ > 0) == anf_: continue                         # das eigene Gleis müsste kürzer werden
            wx_ = X0 if anf_ else H1; ex_ = H1 if anf_ else X0     # Weiche am gemeinsamen Gleis, Anschluss am eigenen
            if not _gerade(yk_, wx_, wx_ + s_ * 1.3) or not _frei(yk_, wx_, wx_ + s_ * 1.3, g_[4]) or not _frei(Y1 if anf_ else Y0, ex_, ex_ + s_ * 1.3, g_[4]): continue
            kn_ = {n_ for i_, z_ in DBG if g_[4] in z_ for x_ in segs if x_["id"] == i_ for n_ in (x_["nodes"][0], x_["nodes"][-1])
                   if n_ in SD and n_ in home and abs(xpos(n_, SD[n_][0]) - wx_) < 1 and abs(ypos(n_) - yk_) < 0.6}
            if len(kn_) != 1: continue
            # wechselt das gemeinsame Gleis an der Weiche die Dicke, bliebe ein dicker Rest stehen (Bern Gl. 10)
            dick_ = lambda x_: any(k2_ and abs(y_ - yk_) < 0.6 and min(a_, b_) - 0.6 <= x_ <= max(a_, b_) + 0.6 for k2_, a_, y_, b_ in gerk_)
            if dick_(wx_ - 4) != dick_(wx_ + 4) or dick_(wx_ + s_) != dick_(wx_ + 4): continue
            # der Knick am eigenen Gleis bekommt die volle Ausrundung, das Gleis davor ist jetzt lang genug
            rr_ = min(CFG["sw_radius"], v_); lq_ = math.dist((QA, Y0), (QB, Y1)); ux_, uy_ = (QB - QA) / lq_, (Y1 - Y0) / lq_
            if anf_: B1, BY, B2 = QB - rr_ * ux_, Y1 - rr_ * uy_, QB + rr_
            else: A2, AY, H0 = QA + rr_ * ux_, Y0 + rr_ * uy_, QA - rr_
            _teilpfad_tausch(g_[4], f"M{X0 + (s_ if anf_ else 0):.1f},{Y0:.1f}H{H0 + s_:.1f}Q{QA + s_:.1f},{Y0:.1f} {A2 + s_:.1f},{AY:.1f}L{B1 + s_:.1f},{BY:.1f}Q{QB + s_:.1f},{Y1:.1f} {B2 + s_:.1f},{Y1:.1f}H{H1 + (0 if anf_ else s_):.1f}")
            # Gleise, die unterwegs an der versetzten Schräge beginnen, reichen weiter bis zu ihr (Aarau GB, 25.12.2026)
            for _, _, u_ in teile_:
                w_ = re.fullmatch(rf"M{_ZV},{_ZV}[HL]{_ZV}(?:,{_ZV})?", u_)
                if not w_ or (w_[4] or w_[2]) != w_[2] or not min(Y0, Y1) + 4 < float(w_[2]) < max(Y0, Y1) - 4: continue
                ua_, uy2_, ub_ = map(float, w_.groups()[:3]); xs_ = QA + (QB - QA) * (uy2_ - Y0) / (Y1 - Y0)
                if min(abs(ua_ - xs_), abs(ub_ - xs_)) > 1.0 or abs(ua_ - ub_) <= abs(s_) + 4: continue
                _teilpfad_tausch(u_, f"M{ua_ + s_:.1f},{w_[2]}H{ub_:.1f}" if abs(ua_ - xs_) <= abs(ub_ - xs_) else f"M{ua_:.1f},{w_[2]}H{ub_ + s_:.1f}")
            NETZ_X[next(iter(kn_))] = wx_ + s_
            return [f"{g_[0]:.0f}/{yk_:.0f} samt Weiche um {s_:.0f} px"]
    return erg_
for _ in range(20):
    _fv = _flucht_versetzen()
    if not _fv: break
    print("REGELN 2.4 Flucht wie DKW versetzt:", "; ".join(_fv))

# REGELN 2.4 (1.1.2027, Pin zc15, Landquart 9176158875): führt eine Linie einer DKW nur eine halbe Ebene weiter, ist ihre Schräge dort flacher und
# setzt neben der anderen an. Sie läuft gerade durch wie in _dkw_durch: eine Schräge, das flache Stück auf der halben Ebene wird länger.
def _dkw_halbe_ebene():
    for n_, t_ in ntag.items():
        if "double_slip" not in t_.get("railway:switch", "") or n_ not in SD or n_ not in home or n_ in R45_DKW or n_ in R44_DKW: continue
        teile_, enden_, punkte_, gerk_, _gerade = _schraegen_lesen(); xn_, yn_ = xpos(n_, SD[n_][0]), ypos(n_)
        for k_, d_, z_ in teile_:
            m_ = VERB_PFAD.fullmatch(z_)
            if not m_ or k_: continue
            x0, y0, h0, qa, _, a2, ay, b1, by, qb, y1, b2, _, h1 = map(float, m_.groups())
            if not 8 < abs(y1 - y0) < 16 or abs(qb - qa) < 0.7 * abs(y1 - y0): continue
            for vorn_ in (True, False):                     # vorn_: die DKW liegt am linken Ende
                xk_, yk_, xf_, yf_, xe_ = (qa, y0, qb, y1, h1) if vorn_ else (qb, y1, qa, y0, x0); r_ = 1 if vorn_ else -1
                if abs(yk_ - yn_) > 0.6 or abs(xk_ - xn_) > 14: continue
                g_ = [e_ for e_ in enden_ if e_[4] != z_ and abs(e_[1] - yk_) < 0.6 and e_[3] == (1 if yk_ > yf_ else -1) and e_[2] * (xf_ - xk_) / (yf_ - yk_) > 0 and 0 <= (xk_ - e_[0]) * r_ < 16]
                if len(g_) != 1 or not VERB_PFAD.fullmatch(g_[0][4]) or not _gerade(yk_, g_[0][0], xk_): continue
                kx_ = g_[0][0]; dx_ = abs(yf_ - yk_) / math.sqrt(3) * r_; o_ = 1 if yf_ > yk_ else -1; fx_ = kx_ + dx_
                neu_ = f"M{kx_:.1f},{yk_:.1f}L{fx_ - r_ * 2.5:.1f},{yf_ - o_ * 4.3:.1f}Q{fx_:.1f},{yf_:.1f} {fx_ + r_ * 5:.1f},{yf_:.1f}H{xe_:.1f}"
                if not vorn_: neu_ = f"M{xe_:.1f},{yf_:.1f}H{fx_ + 5:.1f}Q{fx_:.1f},{yf_:.1f} {fx_ + 2.5:.1f},{yf_ - o_ * 4.3:.1f}L{kx_:.1f},{yk_:.1f}".replace(f"H{fx_ + 5:.1f}", f"H{fx_ - 5:.1f}").replace(f"{fx_ + 2.5:.1f},", f"{fx_ + 2.5:.1f},")
                # die andere Schräge endet gerade am gemeinsamen Knick
                G_ = list(map(float, VERB_PFAD.fullmatch(g_[0][4]).groups()))
                if abs(G_[10] - yk_) < 0.6: alt2_ = f"M{G_[0]:.1f},{G_[1]:.1f}H{G_[2]:.1f}Q{G_[3]:.1f},{G_[4]:.1f} {G_[5]:.1f},{G_[6]:.1f}L{kx_:.1f},{yk_:.1f}"
                else: alt2_ = f"M{kx_:.1f},{yk_:.1f}L{G_[7]:.1f},{G_[8]:.1f}Q{G_[9]:.1f},{G_[10]:.1f} {G_[11]:.1f},{G_[12]:.1f}H{G_[13]:.1f}"
                _teilpfad_tausch(z_, neu_); _teilpfad_tausch(g_[0][4], alt2_)
                sg_ = g_[0][3] if r_ > 0 else o_
                R45_DKW[n_] = (kx_, yk_, sg_, -sg_, any(x["pax"] for x in segs if n_ in (x["nodes"][0], x["nodes"][-1]))); NETZ_X[n_] = kx_
                return f"{n_} bei {kx_:.0f}/{yk_:.0f}"
    return None
for _ in range(20):
    _dh = _dkw_halbe_ebene()
    if not _dh: break
    print("REGELN 2.4 DKW gerade durch auf die halbe Ebene:", _dh)
# Ebenso, wenn die zweite Linie gleich hinter der DKW nur noch als Pfeil weitergeht: Schräge und Pfeil sind eine gerade Linie (Pins pa3m,
# Landquart 2235705183; ugc7, Yverdon 930937224)
_STUB_GERADE = set(); _dp_dkw = set(); ZUG_ = re.compile(rf"M{_ZV},{_ZV}(?:L{_ZV},{_ZV})+(?:H{_ZV})?")
def _dkw_pfeil():
    for n_, t_ in ntag.items():
        if "slip" not in t_.get("railway:switch", "") or n_ not in SD or n_ not in home or n_ in R45_DKW or n_ in R44_DKW: continue
        teile_, enden_, punkte_, gerk_, _gerade = _schraegen_lesen(); xn_, yn_ = xpos(n_, SD[n_][0]), ypos(n_)
        for j_, st_ in enumerate(STUBS):
            k0_ = next((z_ for _, _, z_ in teile_ for m_ in [re.fullmatch(rf"M{_ZV},{_ZV}L{_ZV},{_ZV}", z_)] if m_ and math.dist((float(m_[3]), float(m_[4])), st_[:2]) < 0.2 and abs(float(m_[1]) - xn_) < 1.5 and abs(float(m_[2]) - yn_) < 0.6), None)
            if not k0_: continue
            dx_, dy_ = st_[0] - xn_, st_[1] - yn_; o_ = 1 if dy_ > 0 else -1
            if abs(dy_) < 8 or (round(st_[0], 1), round(st_[1], 1)) in _STUB_GERADE: continue
            g_ = [(e_[0] + e_[2] * (yn_ - e_[1]), yn_) + tuple(e_[2:]) for e_ in enden_ if e_[4] != k0_ and abs(e_[1] - yn_) < (0.6 if VERB_PFAD.fullmatch(e_[4]) else 4) and e_[3] == -o_ and e_[2] * dx_ / dy_ > 0 and abs(e_[0] - xn_) < 10 and (VERB_PFAD.fullmatch(e_[4]) or ZUG_.fullmatch(e_[4]))]
            if len(g_) != 1 or not _gerade(yn_, g_[0][0], xn_): continue
            kx_ = g_[0][0]; G_ = VERB_PFAD.fullmatch(g_[0][4]); G_ = G_ and list(map(float, G_.groups()))
            if not G_:                                   # gerade Kette durch mehrere Weichen: ein Linienzug, dessen Ausrundung am Knick wegfällt
                zug_ = [tuple(map(float, q_)) for q_ in re.findall(rf"{_ZV},{_ZV}", g_[0][4])]; h_ = re.search(rf"H{_ZV}$", g_[0][4])
                if h_: zug_.append((float(h_[1]), zug_[-1][1]))
                vor_ = math.dist(zug_[0], (kx_, yn_)) < math.dist(zug_[-1], (kx_, yn_)); zug_ = zug_ if vor_ else zug_[::-1]
                zug_ = [(kx_, yn_)] + [q_ for i_, q_ in enumerate(zug_) if math.dist(q_, (kx_, yn_)) > 12 or abs(q_[1] - yn_) > 8]
                alt2_ = "M" + "L".join(f"{x_:.1f},{y_:.1f}" for x_, y_ in (zug_ if vor_ else zug_[::-1]))
            elif abs(G_[10] - yn_) < 0.6: alt2_ = f"M{G_[0]:.1f},{G_[1]:.1f}H{G_[2]:.1f}Q{G_[3]:.1f},{G_[4]:.1f} {G_[5]:.1f},{G_[6]:.1f}L{kx_:.1f},{yn_:.1f}"
            else: alt2_ = f"M{kx_:.1f},{yn_:.1f}L{G_[7]:.1f},{G_[8]:.1f}Q{G_[9]:.1f},{G_[10]:.1f} {G_[11]:.1f},{G_[12]:.1f}H{G_[13]:.1f}"
            nx_ = round(kx_ + dx_, 1); _teilpfad_tausch(g_[0][4], alt2_); _teilpfad_tausch(k0_, f"M{kx_:.1f},{yn_:.1f}L{nx_:.1f},{st_[1]:.1f}")
            STUBS[j_] = (nx_, st_[1]) + tuple(st_[2:]); _STUB_GERADE.add((nx_, round(st_[1], 1)))
            for i_, z_ in enumerate(PFEIL_ZIEL):
                if math.dist(z_[:2], st_[:2]) < 1: PFEIL_ZIEL[i_] = (nx_, st_[1]) + tuple(z_[2:])
            sg_ = o_ if dx_ < 0 else -o_                   # Seite der linken Schräge
            if "double" in t_["railway:switch"]:
                _dp_dkw.add(n_); R45_DKW[n_] = (kx_, yn_, sg_, -sg_, any(x["pax"] for x in segs if n_ in (x["nodes"][0], x["nodes"][-1])))
            NETZ_X[n_] = kx_
            return f"{n_} bei {kx_:.0f}/{yn_:.0f}"
    return None
for _ in range(20):
    _dp2 = _dkw_pfeil()
    if not _dp2: break
    print("REGELN 2.4 DKW gerade durch bis zum Pfeil:", _dp2)
# Platz für das Symbol: biegt das waagrechte Gleis gleich an der DKW ab (ohne gerades Stück), bekommt es kleine Ausrundungen, damit es durch sie
# gerade läuft (Daniel 1.1.2027: «eine gerade Ebene durch eine DKW»; Yverdon 930937224, Samedan 2192253546)
def _dkw_platz():
    for n_, t_ in ntag.items():
        if t_.get("railway:switch") != "double_slip" or n_ not in SD or n_ not in home or n_ in R44_DKW: continue
        xn_, yn_ = R45_DKW[n_][:2] if n_ in R45_DKW else (xpos(n_, SD[n_][0]), ypos(n_))
        # nur wo die zweite Linie als gerade Schräge durch die DKW läuft (ein Stück, oder bis zum Pfeil)
        g_ = [q_ for _, _, t2_ in _schraegen_lesen()[0] for v_ in [[tuple(map(float, p_)) for p_ in re.findall(rf"{_ZV},{_ZV}", t2_)]] for q_ in zip(v_, v_[1:])
              if min(q_[0][1], q_[1][1]) < yn_ - 10 and max(q_[0][1], q_[1][1]) > yn_ + 10 and abs(q_[0][0] + (yn_ - q_[0][1]) * (q_[1][0] - q_[0][0]) / (q_[1][1] - q_[0][1]) - xn_) < 1]
        w_ = [(float(m_[1]), float(m_[3])) for _, _, t2_ in _schraegen_lesen()[0] for m_ in [re.fullmatch(rf"M{_ZV},{_ZV}H{_ZV}", t2_)] if m_ and abs(float(m_[2]) - yn_) < 0.6]
        if n_ not in _dp_dkw and not (g_ and any(a_ > xn_ - 1.5 and b_ > a_ + 20 and a_ < xn_ + 1.5 or b_ < xn_ + 1.5 and b_ > xn_ - 1.5 and a_ < b_ - 20 for a_, b_ in w_)): continue
        for z_ in [q_ for _, _, q_ in _schraegen_lesen()[0] if VERB_PFAD.fullmatch(q_)]:
            L_ = list(map(float, VERB_PFAD.fullmatch(z_).groups())); l_ = math.dist(L_[5:7], L_[7:9]) or 1; ux_, uy_ = 3 * (L_[7] - L_[5]) / l_, 3 * (L_[8] - L_[6]) / l_
            if abs(L_[10] - yn_) < 0.6 and abs(L_[13] - xn_) < 2.5 and L_[11] > xn_ - 1.5: xa_ = L_[2] + 3; xb_ = L_[9] + xa_ - L_[3]; d_ = L_[3] - xa_
            elif abs(L_[1] - yn_) < 0.6 and abs(L_[0] - xn_) < 2.5 and L_[2] < xn_ + 1.5: xb_ = L_[11] - 3; xa_ = L_[3] + xb_ - L_[9]; d_ = xb_ - L_[9]
            else: continue
            if d_ > 0.5:
                _teilpfad_tausch(z_, f"M{L_[0]:.1f},{L_[1]:.1f}H{xa_ - 3:.1f}Q{xa_:.1f},{L_[4]:.1f} {xa_ + ux_:.1f},{L_[4] + uy_:.1f}L{xb_ - ux_:.1f},{L_[10] - uy_:.1f}Q{xb_:.1f},{L_[10]:.1f} {xb_ + 3:.1f},{L_[10]:.1f}H{L_[13]:.1f}")
                print(f"REGELN 2.4 Platz für das DKW-Symbol: {n_} bei {xn_:.0f}/{yn_:.0f}")
# Gehen beide Schrägen einer DKW auf dieselbe Seite (V), läuft im Plan kein Gleis durch sie. Das Gleis auf ihrer Ebene läuft waagrecht durch und
# geht erst dahinter auf die Nachbarebene; das andere kommt als gerade Schräge herüber und läuft auf der nächsten freien Ebene weiter
# (Pin m31s, Untervaz-Trimmis 2339746133; Daniel 1.1.2027: «eine gerade Ebene durch eine DKW, kein Kreuz»)
def _dkw_v():
    for n_, t_ in ntag.items():
        if "double_slip" not in t_.get("railway:switch", "") or n_ not in SD or n_ not in home or n_ in R45_DKW or n_ in R44_DKW: continue
        teile_, enden_, punkte_, gerk_, _gerade = _schraegen_lesen(); xn_, yn_ = xpos(n_, SD[n_][0]), ypos(n_)
        vp_ = [(z_, list(map(float, VERB_PFAD.fullmatch(z_).groups()))) for _, _, z_ in teile_ if VERB_PFAD.fullmatch(z_)]
        li_ = [(z_, G_) for z_, G_ in vp_ if abs(G_[10] - yn_) < 0.6 and abs(G_[13] - xn_) < 1.5]
        re_ = [(z_, G_) for z_, G_ in vp_ if abs(G_[1] - yn_) < 0.6 and abs(G_[0] - xn_) < 1.5]
        if len(li_) != 1 or len(re_) != 1: continue
        (zl_, L_), (zr_, R_) = li_[0], re_[0]; h_ = L_[1] - yn_
        if abs(h_) < 16 or abs(R_[10] - L_[1]) > 0.6: continue
        fl_ = [z_ for _, _, z_ in teile_ for m_ in [re.fullmatch(rf"M{_ZV},{_ZV}H{_ZV}", z_)] if m_ and abs(float(m_[2]) - yn_) < 0.6 and abs(float(m_[3]) - xn_) < 1.5 and float(m_[1]) < xn_ - 20]
        # das Nebengleis rechts auf der Ebene der DKW bis zu seinem Ende: nur gerade Stücke, nichts zweigt ab
        kette_, xe_ = [], xn_
        while True:
            w_ = [(z_, float(m_[3])) for k_, _, z_ in teile_ for m_ in [re.fullmatch(rf"M{_ZV},{_ZV}H{_ZV}", z_)] if m_ and not k_ and abs(float(m_[2]) - yn_) < 0.6 and abs(float(m_[1]) - xe_) < 1.5 and float(m_[3]) > xe_ + 2]
            if len(w_) != 1: break
            kette_.append(w_[0][0]); xe_ = w_[0][1]
        if len(fl_) != 1 or not kette_ or any(abs(q_[1] - yn_) < 0.6 and xn_ + 2 < q_[0] < xe_ + 2 and q_[2] not in kette_ + [zl_, zr_] for q_ in punkte_): continue
        yz_ = yn_ - h_; lz_ = home[n_] * 2 - next(home[k_] for k_ in SD if k_ in home and abs(ypos(k_) - L_[1]) < 0.6)
        if abs(Y(lz_) - yz_) > 0.6 or any(abs(g_[2] - yz_) < 16 and g_[2] != yn_ and abs(g_[2] - yn_) > 0.6 and min(g_[1], g_[3]) < xe_ + 8 and max(g_[1], g_[3]) > xn_ - 4 for g_ in gerk_): continue
        # Platz für das Symbol: die zweite Weiche folgt eine gute Symbolbreite hinter der DKW
        sl_, sr_ = xn_ - L_[9], xn_ + 24 - R_[3]; re2_ = R_[11] + sr_
        nach_ = [(z_, float(m_[3])) for _, _, z_ in teile_ for m_ in [re.fullmatch(rf"M{_ZV},{_ZV}H{_ZV}", z_)] if m_ and abs(float(m_[2]) - R_[10]) < 0.6 and abs(float(m_[1]) - R_[13]) < 1.5]
        if re2_ > R_[13] and (len(nach_) != 1 or nach_[0][1] < re2_ + 6) or any(abs(q_[1] - R_[10]) < 0.6 and xn_ < q_[0] < re2_ and q_[2] not in [zl_, zr_] + [z_ for z_, _ in nach_] for q_ in punkte_): continue
        xr_ = max(re2_, R_[13]); o_ = 1 if yz_ > yn_ else -1; xz_ = xn_ + abs(h_) / math.sqrt(3)
        _teilpfad_tausch(zl_, f"M{L_[0]:.1f},{L_[1]:.1f}H{L_[2] + sl_:.1f}Q{L_[3] + sl_:.1f},{L_[4]:.1f} {L_[5] + sl_:.1f},{L_[6]:.1f}L{xn_:.1f},{yn_:.1f}")
        _teilpfad_tausch(zr_, f"M{xn_:.1f},{yn_:.1f}H{R_[2] + sr_:.1f}Q{R_[3] + sr_:.1f},{R_[4]:.1f} {R_[5] + sr_:.1f},{R_[6]:.1f}L{R_[7] + sr_:.1f},{R_[8]:.1f}Q{R_[9] + sr_:.1f},{R_[10]:.1f} {re2_:.1f},{R_[12]:.1f}H{xr_:.1f}")
        if xr_ > R_[13]: _teilpfad_tausch(nach_[0][0], f"M{xr_:.1f},{R_[10]:.1f}H{nach_[0][1]:.1f}")
        for i_, z_ in enumerate(kette_):
            a_, b_ = re.fullmatch(rf"M{_ZV},{_ZV}H{_ZV}", z_).group(1, 3)
            _teilpfad_tausch(z_, f"M{a_},{yz_:.1f}H{b_}" if i_ else f"M{xn_:.1f},{yn_:.1f}L{xz_ - 2.5:.1f},{yz_ - o_ * 4.3:.1f}Q{xz_:.1f},{yz_:.1f} {xz_ + 5:.1f},{yz_:.1f}H{b_}")
        zu_ = {k_ for k_ in SD if k_ in home and k_ != n_ and abs(ypos(k_) - yn_) < 0.6 and xn_ < xpos(k_, SD[k_][0]) < xe_ + 2}
        dots[:] = [(d_[0], yz_) + tuple(d_[2:]) if abs(d_[1] - yn_) < 0.6 and xn_ < d_[0] < xe_ + 2 else d_ for d_ in dots]
        for k_ in zu_: home[k_] = lz_
        _V_EBENEN.append(yz_)
        R45_DKW[n_] = (xn_, yn_, -o_, o_, True); return f"{n_} bei {xn_:.0f}/{yn_:.0f}, Nebengleis auf {yz_:.0f}"
    return None
_V_EBENEN = []
for _ in range(20):
    _dv = _dkw_v()
    if not _dv: break
    print("REGELN 2.4 DKW, ein Gleis gerade durch statt V:", _dv)
_dkw_platz()
# An einer reinen Kreuzung läuft in OSM jedes Gleis geradeaus weiter. Liegen beide Enden des einen auf derselben Ebene, ist es im Plan waagrecht
# durchgezogen; das andere kommt als gerade Schräge darüber, statt dass das erste in sie einbiegt (1.1.2027, Pin 8dfm, Samedan 2192253546)
def _kreuzung_waagrecht():
    arme_ = collections.defaultdict(list)
    for sg in segs:
        for n_, q_, m_ in ((sg["nodes"][0], sg["nodes"][1], sg["nodes"][-1]), (sg["nodes"][-1], sg["nodes"][-2], sg["nodes"][0])): arme_[n_].append((q_, m_))
    for n_, A_ in arme_.items():
        if ntag.get(n_, {}).get("railway") != "railway_crossing" or len(A_) != 4 or n_ not in home or n_ in _KR_WAAG or any(m_ not in home or q_ not in _ALL_LL for q_, m_ in A_): continue
        q0_ = math.cos(math.radians(_ALL_LL[n_][0])); ri_ = [math.atan2(_ALL_LL[q_][0] - _ALL_LL[n_][0], (_ALL_LL[q_][1] - _ALL_LL[n_][1]) * q0_) for q_, _ in A_]
        geg_ = max(range(1, 4), key=lambda i_: -math.cos(ri_[i_] - ri_[0])); rest_ = [i_ for i_ in range(1, 4) if i_ != geg_]
        for (i_, j_), (k_, l_) in (((0, geg_), rest_), (rest_, (0, geg_))):
            ya_ = ypos(A_[i_][1])
            if abs(ya_ - ypos(A_[j_][1])) > 0.6 or min(abs(ya_ - ypos(A_[q_][1])) for q_ in (k_, l_)) < 8 or not 0.6 < abs(ypos(n_) - ya_) < 12: continue
            teile_ = _schraegen_lesen()[0]; xn_, yn_ = xpos(n_, SD[n_][0]), ypos(n_)
            welle_ = [z_ for _, _, z_ in teile_ if z_.startswith(f"M{xn_:.1f},{yn_:.1f}") and re.search(rf",{ya_:.1f}(?:H{_ZV})?$", z_)] + [z_ for _, _, z_ in teile_ if z_.startswith("M") and re.search(rf"^M{_ZV},{ya_:.1f}", z_) and re.search(rf"(?<![\d.]){xn_:.1f},{yn_:.1f}(?:H{xn_:.1f})?$", z_)]
            bieg_ = [(z_, m_) for _, _, z_ in teile_ for m_ in [re.fullmatch(rf"M{_ZV},{ya_:.1f}[LH]{_ZV}(?:,{ya_:.1f})?Q{_ZV},{ya_:.1f} {_ZV},{_ZV}(L{_ZV},{_ZV}.*)", z_)] if m_ and abs(float(m_[3]) - xn_) < 14]
            if len(welle_) != 1 or len(bieg_) != 1: continue
            (bz_, m_), w_ = bieg_[0], welle_[0]; x2_, y2_, x3_, y3_ = float(m_[4]), float(m_[5]), float(m_[7]), float(m_[8])
            zs_ = [tuple(map(float, e_)) for _, _, z_ in teile_ if z_ not in (bz_, w_) for e_ in re.findall(rf"{_ZV},{_ZV}$", z_)]
            zs_ = [e_ for e_ in zs_ if (e_[1] - ya_) * (y2_ - ya_) < 0 and abs(e_[1] - ya_) < 26 and abs(e_[0] - x2_ - (x3_ - x2_) * (e_[1] - y2_) / (y3_ - y2_)) < 1.5]
            if not zs_: continue
            e_ = min(zs_, key=lambda e_: abs(e_[1] - ya_)); pw_ = [float(v_) for v_ in re.findall(rf"{_ZV},{ya_:.1f}", w_)] + [float(v_) for v_ in re.findall(rf"H{_ZV}$", w_)]
            fern_ = max(pw_, key=lambda v_: abs(v_ - xn_))
            _teilpfad_tausch(bz_, f"M{e_[0]:.1f},{e_[1]:.1f}{m_[6]}"); _teilpfad_tausch(w_, f"M{float(m_[1]):.1f},{ya_:.1f}H{fern_:.1f}")
            _KR_WAAG.add(n_); NETZ_X[n_] = float(m_[3]); return f"{n_} bei {float(m_[3]):.0f}/{ya_:.0f}"
    return None
_KR_WAAG = set()
for _ in range(20):
    _kw = _kreuzung_waagrecht()
    if not _kw: break
    print("REGELN 2.4 Kreuzung waagrecht durchgezogen:", _kw)
# REGELN 2.7 (F4, Selfranga): läuft ein Nebengleis neben der Strecke und knicken beide zur selben Seite, behalten sie auch auf der Schräge ihren
# Querabstand. Das Nebengleis rückt samt seiner Weiche am anderen Ende, wenn beide Gleise dort gerade durchlaufen und keine andere
# Weiche überholt wird oder näher als KNICK_FREI kommt. Sonst bleibt es. Alle Pläne ohne Handlinien, kein Schalter.
KNICK_FREI = 20.0
def _knick_neben():
    lane_ = float(CFG["lane_px"]); teile_, enden_, punkte_, gerk_, _gerade = _schraegen_lesen()
    strecke_ = {t_ for k_, d_, t_ in teile_ if k_}
    for k_, d_, t_ in teile_:
        m_ = VERB_PFAD.fullmatch(t_)
        if k_ or not m_: continue
        x0, y0, h0, qa, _, a2, ay, b1, by, qb, y1, b2, _, h1 = map(float, m_.groups())
        if abs(y1 - y0) < 8: continue
        stg_ = (qb - qa) / (y1 - y0); sin_ = 1 / math.hypot(1, stg_)
        for vorn_ in (True, False):
            xk_, yk_, xw_, yw_ = (qa, y0, qb, y1) if vorn_ else (qb, y1, qa, y0)          # Knick neben dem Nachbarn, Weiche am anderen Ende
            seite_ = 1 if yw_ > yk_ else -1; aus_ = 1 if xk_ > xw_ else -1                 # aus_: wohin das Gleis vor dem Knick läuft
            if not _gerade(yk_, xk_ + aus_ * 7, xk_ + aus_ * 3 * lane_): continue
            nb_ = [e_ for e_ in enden_ if e_[4] in strecke_ and 0.4 * lane_ < abs(e_[1] - yk_) < 1.1 * lane_ and e_[3] == seite_ and abs(e_[2] - stg_) < 0.05
                   and abs(e_[0] - xk_) < 3 * lane_
                   and _gerade(e_[1], e_[0] + aus_ * 8, max(aus_ * e_[0], aus_ * xk_) * aus_ + aus_ * 3 * lane_)]
            if len({round(e_[0] - e_[1] * stg_) for e_ in nb_}) != 1: continue
            e_ = nb_[0]; soll_ = abs(e_[1] - yk_); quer_ = ((xk_ - yk_ * stg_) - (e_[0] - e_[1] * stg_)) * sin_
            if quer_ * (yk_ - e_[1]) * seite_ * aus_ < 0 or not 1.5 < abs(abs(quer_) - soll_) < 1.5 * lane_: continue
            s_ = (math.copysign(soll_, quer_) - quer_) / sin_
            ohne_ = {t_}
            def _frei(y_, x_):
                lo_, hi_ = sorted((x_, x_ + s_))
                return not any(q_[2] not in ohne_ and abs(q_[1] - y_) < 0.6 and lo_ - KNICK_FREI < q_[0] < hi_ + KNICK_FREI and abs(q_[0] - x_) > 9 for q_ in punkte_)
            if not _gerade(yw_, xw_, xw_ + s_ * 1.3) or not _frei(yw_, xw_) or not _frei(yk_, xk_): continue
            eig_ = (h0 - x0) if vorn_ else (h1 - b2)                  # wird das eigene Gleis kürzer, muss das Stück im Teilpfad reichen
            if s_ * aus_ > 0 and eig_ < abs(s_) + 1: continue
            kn_ = {n_ for i_, z_ in DBG if t_ in z_ for x_ in segs if x_["id"] == i_ for n_ in (x_["nodes"][0], x_["nodes"][-1])
                   if n_ in SD and n_ in home and abs(ypos(n_) - yw_) < 0.6}
            if len(kn_) != 1: continue
            wx_ = h1 if vorn_ else x0
            _teilpfad_tausch(t_, f"M{x0 + (0 if vorn_ else s_):.1f},{y0:.1f}H{h0 + s_:.1f}Q{qa + s_:.1f},{y0:.1f} {a2 + s_:.1f},{ay:.1f}L{b1 + s_:.1f},{by:.1f}Q{qb + s_:.1f},{y1:.1f} {b2 + s_:.1f},{y1:.1f}H{h1 + (s_ if vorn_ else 0):.1f}")
            NETZ_X[next(iter(kn_))] = wx_ + s_
            return f"{xk_:.0f}/{yk_:.0f} um {s_:.0f} px"
    return None
if not _HAND_KN:
    for _ in range(20):
        _kv = _knick_neben()
        if not _kv: break
        print("REGELN 2.7 Nebengleis knickt im Abstand des Nachbarn:", _kv)

out = []
EXITS = list(KX_EXITS)
PORTS = []
out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" font-family="Fira Sans, Source Sans 3, Helvetica, Arial, sans-serif">')
out.append(f'<rect width="100%" height="100%" fill="#fff"/>')
out.append(f'<g fill="none" stroke-linecap="round" stroke-linejoin="round">')
# Weichenpfeile (Stummel mit Pfeil) ausrunden wie Weichen (D. Eckenstein 14.10.: "auch Pfeile ausrunden, gilt überall")
_stub_end = {(round(x_, 1), round(y_, 1)) for x_, y_, _ in STUBS}
def _rund_stub(d_):
    m_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),(-?[\d.]+)", d_)
    if not m_: return d_
    x0_, y0_, x1_, y1_ = map(float, m_.groups())
    if (round(x1_, 1), round(y1_, 1)) not in _stub_end or abs(y1_ - y0_) < 2 or (round(x1_, 1), round(y1_, 1)) in _no_round: return d_
    # R5b: Pfeil am Ende einer nach aussen gerückten Nebengleis-Strasse sitzt an deren Ecke – nicht ausrunden (sonst Doppelung)
    if any(abs(x0_ - xpos(c_, SD[c_][0])) < 1.5 and abs(y0_ - ypos(c_)) < 1.5 for c_ in NG_SEITLICH if c_ in SD and c_ in home): return d_
    L_ = math.hypot(x1_ - x0_, y1_ - y0_); r_ = min(6.0, L_ * 0.45); sx_ = 1 if x1_ >= x0_ else -1
    return (f"M{x0_ - sx_ * r_:.1f},{y0_:.1f}Q{x0_:.1f},{y0_:.1f} {x0_ + (x1_ - x0_) * r_ / L_:.1f},{y0_ + (y1_ - y0_) * r_ / L_:.1f}"
            f"L{x1_:.1f},{y1_:.1f}")
# Pfeil in der Luft (Thun 14.10.): liegt der Ansatzpunkt eines Stummels auf keinem gezeichneten Gleis (das Gleis läuft dort
# schon in der Schrägen), den Stummel samt Pfeil auf den nächsten Gleispunkt verschieben
from svgpathtools import parse_path as _pp2
_samp = []
for k_ in (True, False):
    for d_ in svg_paths[k_]:
        if re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),(-?[\d.]+)", d_) and (lambda m_: (round(float(m_[2]), 1), round(float(m_[3]), 1)) in _stub_end)(re.findall(r"-?[\d.]+", d_)): continue
        try:
            for sub in _pp2(d_).continuous_subpaths():
                L_ = sub.length()
                for t_ in np.linspace(0, 1, max(2, int(L_ / 2))):
                    z_ = sub.point(sub.ilength(t_ * L_)) if L_ > 0 else sub.point(0)
                    _samp.append((z_.real, z_.imag))
        except Exception: pass
_samp = np.array(_samp) if _samp else np.zeros((0, 2)); _no_round = set(_STUB_GERADE)
def _snap_stub(d_):
    m_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),(-?[\d.]+)", d_)
    if not m_ or not len(_samp): return d_
    x0_, y0_, x1_, y1_ = map(float, m_.groups())
    k_ = (round(x1_, 1), round(y1_, 1))
    if k_ not in _stub_end: return d_
    dd_ = np.hypot(_samp[:, 0] - x0_, _samp[:, 1] - y0_); i_ = int(dd_.argmin())
    # Stummel liegt auf einem anderen Gleis (gleiche Richtung wie eine Schräge daneben): ein Stück weiter ansetzen
    xm_, ym_ = (x0_ + x1_) / 2, (y0_ + y1_) / 2
    if dd_[i_] < 2.5 and np.hypot(_samp[:, 0] - xm_, _samp[:, 1] - ym_).min() < 2.0:
        sh_ = 12.0 * (1 if x1_ < x0_ else -1)
        for j_, st_ in enumerate(STUBS):
            if (round(st_[0], 1), round(st_[1], 1)) == k_: STUBS[j_] = (st_[0] + sh_, st_[1], st_[2])
        _stub_end.add((round(x1_ + sh_, 1), round(y1_, 1)))
        return f"M{x0_ + sh_:.1f},{y0_:.1f}L{x1_ + sh_:.1f},{y1_:.1f}"
    # biegt das Gleis schon ab, wo die Ausrundung des Pfeils begänne, sitzt der Pfeil um ihren Radius weiter hinten auf dem geraden Gleis –
    # sonst steht ihr Anfang als Knubbel neben der Kurve (REGELN 1.14, 27.12.2026, Yverdon Gl. 5)
    sx_ = 1 if x1_ >= x0_ else -1; _ab = lambda dx_: float(np.hypot(_samp[:, 0] - x0_ - dx_, _samp[:, 1] - y0_).min())
    if abs(y1_ - y0_) >= 2 and dd_[i_] < 0.6 and _ab(-sx_ * 6) > 1.2 and max(_ab(sx_ * 3), _ab(sx_ * 6), _ab(sx_ * 9)) < 1.1:
        eng_ = lambda t_: float(np.hypot(_samp[:, 0] - x0_ - sx_ * 6 - (x1_ - x0_) * t_, _samp[:, 1] - y0_ - (y1_ - y0_) * t_).min())
        if min(eng_(0.4), eng_(0.7)) < 3 or eng_(1.0) < 6: _no_round.add(k_)      # dort läge er auf oder dicht neben einem Gleis: bleibt an der Weiche, ohne Ausrundung
        else:
            for j_, st_ in enumerate(STUBS):
                if (round(st_[0], 1), round(st_[1], 1)) == k_: STUBS[j_] = (st_[0] + sx_ * 6, st_[1], st_[2])
            _stub_end.add((round(x1_ + sx_ * 6, 1), round(y1_, 1)))
            return f"M{x0_ + sx_ * 6:.1f},{y0_:.1f}L{x1_ + sx_ * 6:.1f},{y1_:.1f}"
    # Weiche neben dem Ende einer Schräge, das Gleis wird gleich dahinter gerade: der Pfeil sitzt auf dem geraden Stück, sonst beginnt seine
    # Ausrundung in der Luft (REGELN 1.14, 1.1.2027, Landquart 2235704583)
    if abs(y1_ - y0_) >= 2 and 1.2 < dd_[i_] < 6:
        for v_ in range(2, 23, 2):
            n_ = [_samp[int(np.hypot(_samp[:, 0] - x0_ - sx_ * (v_ + q_), _samp[:, 1] - y0_).argmin())] for q_ in (-6, -3, 0)]
            if max(abs(p_[0] - x0_ - sx_ * (v_ + q_)) for p_, q_ in zip(n_, (-6, -3, 0))) < 1.2 and max(p_[1] for p_ in n_) - min(p_[1] for p_ in n_) < 0.3 and abs(n_[2][1] - y0_) < 6:
                dy_ = float(n_[2][1]) - y0_
                for j_, st_ in enumerate(STUBS):
                    if (round(st_[0], 1), round(st_[1], 1)) == k_: STUBS[j_] = (st_[0] + sx_ * v_, st_[1] + dy_, st_[2])
                _stub_end.add((round(x1_ + sx_ * v_, 1), round(y1_ + dy_, 1)))
                return f"M{x0_ + sx_ * v_:.1f},{y0_ + dy_:.1f}L{x1_ + sx_ * v_:.1f},{y1_ + dy_:.1f}"
    # Pfeilspitze trifft ein anderes Gleis (Thun: Überlappung mit Stumpengleis): Stummel kürzen
    de_ = np.hypot(_samp[:, 0] - x1_, _samp[:, 1] - y1_)
    if de_.min() < 6 and dd_[i_] < 2.5:
        f_ = 0.55; nx1_, ny1_ = x0_ + (x1_ - x0_) * f_, y0_ + (y1_ - y0_) * f_
        for j_, st_ in enumerate(STUBS):
            if (round(st_[0], 1), round(st_[1], 1)) == k_: STUBS[j_] = (nx1_, ny1_, st_[2])
        _stub_end.add((round(nx1_, 1), round(ny1_, 1)))
        if k_ in _no_round: _no_round.add((round(nx1_, 1), round(ny1_, 1)))
        return f"M{x0_:.1f},{y0_:.1f}L{nx1_:.1f},{ny1_:.1f}"
    if dd_[i_] < 2.5 or dd_[i_] > 40: return d_
    sx_, sy_ = _samp[i_] - (x0_, y0_)
    for j_, st_ in enumerate(STUBS):
        if (round(st_[0], 1), round(st_[1], 1)) == k_: STUBS[j_] = (st_[0] + sx_, st_[1] + sy_, st_[2])
    _stub_end.add((round(x1_ + sx_, 1), round(y1_ + sy_, 1))); _no_round.add((round(x1_ + sx_, 1), round(y1_ + sy_, 1)))
    return f"M{x0_ + sx_:.1f},{y0_ + sy_:.1f}L{x1_ + sx_:.1f},{y1_ + sy_:.1f}"
for _d, _g in _GEMISCHT.items():       # erst hier: gerade Ketten (R45) zeichnen ihre Teilstücke schon selbst
    _dt = _gruppe_teile(_g, _d) if any(_d in v_ for v_ in svg_paths.values()) else None
    if not _dt: continue
    print("REGELN 1.24 Weichenstrasse wechselt die Dicke an der Weiche:", [x["way"] for x in _g])
    for k_ in (True, False): svg_paths[k_] = [d_ for d_ in svg_paths[k_] if d_ != _d]
    for _px, _p in _dt: svg_paths[_px].append(_p)
    R45_TEIL[_d] = [(_g[0]["id"], _dt[0][1]), (_g[-1]["id"], _dt[1][1])]
# Weiche gleich hinter dem Bogen einer Schrägen (halber Gleisabstand, Depot Montreux 25.12.2026): der Abzweig setzte 7 px weiter vorn
# an, neben dem Bogen, und stach als Spitze heraus. Er beginnt jetzt auf dem Bogen selbst, in dessen Richtung.
_boegen = [tuple(map(float, m_)) for v_ in svg_paths.values() for d_ in v_ for m_ in re.findall(rf"H{_ZV}Q{_ZV},{_ZV} {_ZV},{_ZV}(?=L)", d_)]
def _auf_bogen(d_):
    m_ = re.fullmatch(rf"M{_ZV},{_ZV}Q{_ZV},{_ZV} {_ZV},{_ZV}(H{_ZV})", d_)
    if not m_: return d_
    ax_, ay_, cx_, cy_, bx_, by_ = map(float, m_.groups()[:6]); L_ = math.hypot(cx_ - ax_, cy_ - ay_)
    if L_ < 1 or abs(by_ - cy_) > 0.1: return d_
    for h_, qx_, qy_, ex_, ey_ in _boegen:
        if (qx_ - h_) * (bx_ - cx_) <= 0: continue
        u_ = ((ex_ - ax_) * (cx_ - ax_) + (ey_ - ay_) * (cy_ - ay_)) / L_
        q_ = abs((ex_ - ax_) * (cy_ - ay_) - (ey_ - ay_) * (cx_ - ax_)) / L_
        if q_ > 1.3 or not 0.5 < u_ < L_ + 0.5: continue          # Bogenende liegt auf dem Abzweig, nach seinem Ansatz
        t_ = 0.6; zx_ = (1 - t_) ** 2 * h_ + 2 * t_ * (1 - t_) * qx_ + t_ * t_ * ex_; zy_ = (1 - t_ * t_) * qy_ + t_ * t_ * ey_
        dx_, dy_ = (1 - t_) * (qx_ - h_) + t_ * (ex_ - qx_), t_ * (ey_ - qy_)
        if dy_ * (cy_ - zy_) <= 0: continue
        nx_ = zx_ + dx_ * (cy_ - zy_) / dy_
        return f"M{zx_:.1f},{zy_:.1f}Q{nx_:.1f},{cy_:.1f} {max(bx_, nx_ + 3) if bx_ > cx_ else min(bx_, nx_ - 3):.1f},{by_:.1f}{m_[7]}"
    return d_
for _d in [d_ for v_ in svg_paths.values() for d_ in v_]:
    if _auf_bogen(_d) != _d: _teilpfad_tausch(_d, _auf_bogen(_d))
svg_paths = {k_: [_snap_stub(d_) for d_ in v_] for k_, v_ in svg_paths.items()}
# Pfeile, deren Spitzen fast aufeinander liegen (Olten Nord 14.10.: "Überlappungen"): nur einen zeichnen
_keep = []
for st_ in STUBS:
    if any(math.hypot(st_[0] - k_[0], st_[1] - k_[1]) < 12 for k_ in _keep): continue
    _keep.append(st_)
if len(_keep) < len(STUBS):
    _drop_tips = {(round(x_, 1), round(y_, 1)) for x_, y_, _ in STUBS if (x_, y_, _) not in _keep}
    def _is_drop(d_):
        m_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),(-?[\d.]+)", d_)
        return bool(m_) and (round(float(m_[3]), 1), round(float(m_[4]), 1)) in _drop_tips
    svg_paths = {k_: [d_ for d_ in v_ if not _is_drop(d_)] for k_, v_ in svg_paths.items()}
    STUBS = _keep
    _stub_end = {(round(x_, 1), round(y_, 1)) for x_, y_, _ in STUBS}
# Ein Pfeil zeigt nicht auf ein Gleis, das er nicht meint (REGELN 1.14, 1.1.2027, Pins z2a4 Ems Werk, gx9i Brugg): endet das Gleis dort und ist
# es geradeaus frei, zeigt der Pfeil geradeaus weiter.
def _pfeil_geradeaus(d_):
    m_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),(-?[\d.]+)", d_)
    if not m_ or not len(_samp): return d_
    x0_, y0_, x1_, y1_ = map(float, m_.groups()); k_ = (round(x1_, 1), round(y1_, 1))
    if k_ not in _stub_end or abs(y1_ - y0_) < 2: return d_
    L_ = math.hypot(x1_ - x0_, y1_ - y0_); sx_ = 1 if x1_ >= x0_ else -1
    if not any(np.hypot(_samp[:, 0] - x1_ - (x1_ - x0_) / L_ * t_, _samp[:, 1] - y1_ - (y1_ - y0_) / L_ * t_).min() < 2.5 for t_ in range(4, 25, 2)): return d_
    v_ = (_samp[:, 0] - x0_) * sx_; h_ = np.abs(_samp[:, 1] - y0_)
    if np.any((v_ > 14) & (v_ < 40) & (h_ < 10)) or np.any((v_ > 8) & (v_ < 40) & (h_ < 1.5)) or not np.any((v_ > -12) & (v_ < 1) & (h_ < 1)): return d_
    if any(math.hypot(t_[0] - x0_ - sx_ * 20, t_[1] - y0_) < 18 for t_ in list(dots) + list(arrows) + [t_ for t_ in STUBS if (round(t_[0], 1), round(t_[1], 1)) != k_]): return d_
    # hört dort ein Streckengleis nur am Planrand auf, ist es ein Abgang mit eigener Beschriftung, kein Pfeil (Wettingen nach Würenlos)
    if any(sg["pax"] and sg.get(c_) and abs(xpos(n_, SD[n_][0]) - x0_) < 2 and abs(ypos(n_) - y0_) < 1 for sg in segs for c_, n_ in (("cut0", sg["nodes"][0]), ("cut1", sg["nodes"][-1])) if n_ in home and n_ in SD): return d_
    nx_ = round(x0_ + sx_ * 14, 1); w_ = 0.0 if sx_ > 0 else math.pi
    for j_, st_ in enumerate(STUBS):
        if (round(st_[0], 1), round(st_[1], 1)) == k_: STUBS[j_] = (nx_, y0_, w_)
    for j_, z_ in enumerate(PFEIL_ZIEL):
        if math.dist(z_[:2], k_) < 1: PFEIL_ZIEL[j_] = (nx_, y0_, w_) + tuple(z_[3:])
    _stub_end.add((nx_, round(y0_, 1)))
    print(f"REGELN 1.14 Pfeil geradeaus statt auf ein Gleis: {x0_:.0f}/{y0_:.0f}")
    return f"M{x0_:.1f},{y0_:.1f}L{nx_:.1f},{y0_:.1f}"
svg_paths = {k_: [_pfeil_geradeaus(d_) for d_ in v_] for k_, v_ in svg_paths.items()}
# R1 Bündel-Stummel (9.11.2026, Hinweis h9o9 Sagliains, Prüfstand F): schräge Stummel mit gleicher Richtung, die nebeneinander
# den Plan verlassen, liegen quer zur Schräge im Gleisabstand (lane_px), nicht in einem zufälligen Abstand. Der äussere Stummel
# rückt dazu entlang seines Gleises (waagrecht) so wenig wie möglich; Wurzel bleibt auf dem Gleis.
def _stub_buendel():
    global svg_paths, STUBS, _stub_end
    if not CFG.get("stub_buendel", True): return
    lane_ = float(CFG["lane_px"]); N_ = r"(-?[\d.]+)"
    pat_l = re.compile(r"M%s,%sL%s,%s" % (N_, N_, N_, N_))                                   # gerader Stummel
    pat_q = re.compile(r"M%s,%sQ%s,%s %s,%sL%s,%s(?=\s|$)" % (N_, N_, N_, N_, N_, N_, N_, N_))  # Gleisende mit Ausrundung
    st_ = []                                    # dict(k, i, txt, x0, y0, cx, x1, y1, a)
    # R1a (9.11.2026): nur Stummel, deren Pfeil am Planrand liegt (Abgang in den Regionalplan, Sagliains: 4 px vom Rand).
    # Innere Pfeile (Anschluss-/Abstellgleise Rothrist, Safenwil, Olten, Aarau, Neuchâtel, Montreux: 140–2000 px vom Rand)
    # bleiben, wo sie sind – dort kollidierte der verschobene Stummel mit Prellböcken und Ausrundungen.
    _xs = [float(a) for d_ in sum(svg_paths.values(), []) for a, _b in re.findall(N_ + "," + N_, d_)]
    _xlo, _xhi = (min(_xs), max(_xs)) if _xs else (0.0, 0.0)
    _rand = float(CFG.get("stub_buendel_rand", 2.0)) * lane_
    for k_, v_ in svg_paths.items():
        for i_, d_ in enumerate(v_):
            m_ = pat_l.fullmatch(d_)
            if m_:
                x0, y0, x1, y1 = map(float, m_.groups()); xa, ya = x0, y0; cx = None
            else:
                m_ = None
                for mq_ in pat_q.finditer(d_):
                    g_ = list(map(float, mq_.groups()))
                    if (round(g_[6], 1), round(g_[7], 1)) in _stub_end and abs(g_[3] - g_[1]) < 0.05: m_ = mq_; break
                if not m_: continue
                x0, y0, cx, _, xa, ya, x1, y1 = map(float, m_.groups())
            if (round(x1, 1), round(y1, 1)) not in _stub_end: continue
            if min(x1 - _xlo, _xhi - x1) > _rand: continue                  # innerer Pfeil, kein Abgang am Planrand
            a_ = math.atan2(y1 - ya, x1 - xa)
            if abs(math.sin(a_)) < 0.3 or abs(math.cos(a_)) < 0.05: continue      # nur schräge Stummel
            st_.append(dict(k=k_, i=i_, txt=m_.group(0), x0=x0, y0=y0, cx=cx, x1=x1, y1=y1, a=a_))
    st_.sort(key=lambda t: (round(t["a"], 2), t["x1"], t["y1"]))
    moved = set()
    _pax_pts = np.array([[float(a), float(b)] for d_ in svg_paths[True] for a, b in re.findall(N_ + "," + N_, d_)] or np.zeros((0, 2)))
    _qpts = [(float(a), float(b)) for d_ in sum(svg_paths.values(), []) for a, b in re.findall(N_ + "," + N_ + r"(?=Q)", d_)] + \
            [(float(a), float(b)) for d_ in sum(svg_paths.values(), []) for a, b in re.findall(r"Q" + N_ + "," + N_, d_)]
    def _schieben(S_, sh_):
        k_, i_ = S_["k"], S_["i"]
        neu_ = re.sub(N_ + "," + N_, lambda m: f"{float(m[1]) + sh_:.1f},{m[2]}", S_["txt"])
        svg_paths[k_][i_] = svg_paths[k_][i_].replace(S_["txt"], neu_, 1)
        # Gleis, das im Wurzelpunkt endet (Stummel = Fortsetzung eines Gleisendes, Sagliains), mitziehen: nur rein waagrechte
        # Teilpfade «Mx,y0Lx2,y0» / «Mx,y0Hx2» auf y0, deren Endpunkt der Wurzelpunkt ist (bzw. Tangentenpunkt cx bei Ausrundung)
        px_ = S_["cx"] if S_["cx"] is not None else S_["x0"]; y0_ = S_["y0"]
        pat_h = re.compile(r"M%s,%s(?:L%s,%s|H%s)(?=\s|M|$)" % (N_, N_, N_, N_, N_))
        def _hz(m):
            g_ = [float(v) if v is not None else None for v in m.groups()]
            xa_, ya_ = g_[0], g_[1]; xb_ = g_[2] if g_[2] is not None else g_[4]; yb_ = g_[3] if g_[3] is not None else ya_
            if abs(ya_ - y0_) > 0.05 or abs(yb_ - y0_) > 0.05: return m[0]
            if abs(xa_ - px_) < 0.06: xa_ += sh_
            elif abs(xb_ - px_) < 0.06: xb_ += sh_
            else: return m[0]
            return f"M{xa_:.1f},{y0_:.1f}L{xb_:.1f},{y0_:.1f}"
        for kk_, vv_ in svg_paths.items():
            for ii_, dd_ in enumerate(vv_):
                if (kk_, ii_) != (k_, i_): vv_[ii_] = pat_h.sub(_hz, dd_)
        old_ = (round(S_["x1"], 1), round(S_["y1"], 1))
        for jj_, t_ in enumerate(STUBS):
            if (round(t_[0], 1), round(t_[1], 1)) == old_: STUBS[jj_] = (t_[0] + sh_, t_[1], t_[2])
        _stub_end.discard(old_); _stub_end.add((round(S_["x1"] + sh_, 1), round(S_["y1"], 1)))
        for f_ in ("x0", "x1"): S_[f_] += sh_
        if S_["cx"] is not None: S_["cx"] += sh_
        S_["txt"] = neu_; moved.add((k_, i_, S_["y1"]))
        print(f"  R1 Bündel-Stummel: {old_} um {sh_:+.1f} px")
    for i in range(len(st_)):
        for j in range(i + 1, len(st_)):
            A, B = st_[i], st_[j]
            if abs((A["a"] - B["a"] + math.pi) % (2 * math.pi) - math.pi) > math.radians(3): continue
            if (B["k"], B["i"], B["y1"]) in moved or (A["k"], A["i"], A["y1"]) in moved: continue
            c_, s_ = math.cos(A["a"]), math.sin(A["a"]); nx_, ny_ = -s_, c_
            if abs(nx_) < 0.2 or math.hypot(B["x1"] - A["x1"], B["y1"] - A["y1"]) > 3 * lane_: continue
            q_ = (B["x1"] - A["x1"]) * nx_ + (B["y1"] - A["y1"]) * ny_       # Querabstand (vorzeichenbehaftet)
            # S1 (12.11.2026, Daniel: «parallel bleibt parallel auch beim Knicken»): Soll-Querabstand der Schrägen = Abstand der
            # beiden Gleise vor dem Knick (Wurzeln auf waagrechten Gleisen: |Δy|), nicht fest eine Ebene. Knickversatz des
            # äusseren Gleises ergibt sich daraus zu d·tan(θ/2) (Sagliains: 13,2 px, 60° -> 7,6 px statt 20 px).
            soll_ = abs(B["y0"] - A["y0"]) if CFG.get("stub_buendel_davor", True) else lane_
            if soll_ < 0.15 * lane_: soll_ = lane_                           # Wurzeln auf demselben Gleis: Ebenenabstand
            if abs(q_) < 0.15 * lane_ or abs(q_) > 2.5 * lane_ or abs(abs(q_) - soll_) <= min(1.0, 0.1 * soll_): continue
            shB = (math.copysign(soll_, q_) - q_) / nx_; shA = -shB          # B oder A waagrecht verschieben
            # welcher Stummel rückt: der, der dabei quer von den Hauptgleisen weg geht (sonst landet er im Regionalplan
            # auf dem Streckengleis, Sagliains gedreht); ohne Hauptgleise der Knick nach aussen
            def _weg(S_, sh_):
                if not len(_pax_pts): return 0 if sh_ * (1 if c_ > 0 else -1) > 0 else 1
                d_ = np.hypot(_pax_pts[:, 0] - S_["x1"], _pax_pts[:, 1] - S_["y1"]); P_ = _pax_pts[d_ < 4 * lane_]
                if not len(P_): P_ = _pax_pts[np.argsort(d_)[:3]]
                m_ = float(np.mean(P_[:, 0] * nx_ + P_[:, 1] * ny_)); t_ = S_["x1"] * nx_ + S_["y1"] * ny_
                return 0 if abs(t_ + sh_ * nx_ - m_) > abs(t_ - m_) else 1
            def _frei(S_, sh_):        # neue Wurzel nicht auf eine Weiche/Ausrundung desselben Gleises (Prüfstand sagliains a60)
                xr_ = S_["x0"] + sh_
                return all(not (abs(qy_ - S_["y0"]) < 1.0 and abs(qx_ - xr_) < 0.6 * lane_) for qx_, qy_ in _qpts
                           if not (abs(qx_ - S_["x0"]) < 0.2 or (S_["cx"] is not None and abs(qx_ - S_["cx"]) < 0.2)))
            cand_ = sorted([(B, shB), (A, shA)], key=lambda t: (0 if _frei(*t) else 1, _weg(*t), abs(t[1])))
            S_, sh_ = cand_[0]
            if abs(sh_) > 1.5 * lane_ or not _frei(S_, sh_): continue
            _schieben(S_, sh_)
_stub_buendel()
_RS = []
def _rund_stub2(d_):
    n_ = _rund_stub(d_)
    if n_ != d_:
        m_ = re.match(r"M(-?[\d.]+),(-?[\d.]+)Q(-?[\d.]+),", n_); _RS.append((float(m_[1]), float(m_[3]), m_[2]))
    return n_
def _pfeil_in_schraege():
    """REGELN 5.1 (2.1.2027, Pins k1x3 Luterbach-Attisholz, k44m Rothrist, 6nc6 Brugg: «Treppenstufe»): kommt das Gleis schräg an und geht der
    Pfeil gleich dahinter in derselben Richtung schräg weiter, ist es eine einzige Gerade; das kurze waagrechte Stück entfällt (ohne Weiche dort)."""
    Z_ = r"(-?[\d.]+)"; n_ = []
    for kp_ in (True, False):
        for d_ in list(svg_paths[kp_]):
            m_ = re.fullmatch(rf"M{Z_},{Z_}L{Z_},{Z_}", d_)
            if not m_: continue
            x0_, y0_, x1_, y1_ = map(float, m_.groups()); k_ = (round(x1_, 1), round(y1_, 1))
            if k_ not in _stub_end or abs(y1_ - y0_) < 2: continue
            sx_ = 1 if x1_ >= x0_ else -1; teile_ = [(kk_, i_, sp_) for kk_ in (True, False) for i_, v_ in enumerate(svg_paths[kk_]) for sp_ in re.split(r"(?=M)", v_) if sp_.strip()]
            kurz_, frei_ = [], x0_                  # waagrechte Reststücke bis zum Pfeil
            def _hp(sp_):
                h_ = re.fullmatch(rf"M{Z_},{Z_}H{Z_}", sp_.strip()); return tuple(map(float, h_.groups())) if h_ else None
            for t_ in teile_:
                h_ = _hp(t_[2])
                if h_ and abs(h_[1] - y0_) < 0.15 and abs(h_[2] - h_[0]) <= 8 and max(abs(h_[0] - x0_), abs(h_[2] - x0_)) <= 8: kurz_.append(t_); frei_ = min(frei_, h_[0], h_[2]) if sx_ > 0 else max(frei_, h_[0], h_[2])
            treffer_ = []
            for t_ in teile_:          # Schräge mit Ausrundung, die hier endet (vorwärts oder rückwärts geschrieben)
                e_ = re.search(rf"L{Z_},{Z_}Q{Z_},{Z_} {Z_},{Z_}(?:H{Z_})?\s*$", t_[2]); b_ = re.match(rf"M{Z_},{Z_}(?:H{Z_})?Q{Z_},{Z_} {Z_},{Z_}L{Z_},{Z_}", t_[2])
                if e_ and abs(float(e_[4]) - y0_) < 0.15:
                    treffer_.append((t_, e_, (float(e_[1]), float(e_[2])), float(e_[3]), float(e_[7] or e_[5])))
                if b_ and abs(float(b_[5]) - y0_) < 0.15:
                    treffer_.append((t_, b_, (float(b_[8]), float(b_[9])), float(b_[4]), float(b_[1])))
            treffer_ = list({q_[0][2]: q_ for q_ in treffer_ if min(abs(q_[4] - x0_), abs(q_[4] - frei_)) < 1.5}.values())      # dasselbe Gleis kann doppelt stehen
            if len(treffer_) != 1: continue
            t_, g_, (lx_, ly_), cx_, hx_ = treffer_[0]
            if (cx_ - lx_) * sx_ <= 0 or (y0_ - ly_) * (y1_ - y0_) <= 0 or abs(abs(math.atan2(y0_ - ly_, cx_ - lx_)) - abs(math.atan2(y1_ - y0_, x1_ - x0_))) > 0.06: continue
            # sonst hängt hier nichts: kein anderes Gleis beginnt, endet oder läuft an der Stelle durch
            fremd_ = False
            for u_ in teile_:
                if u_[2] == t_[2] or u_ in kurz_ or u_[2].strip() == d_: continue
                h_ = _hp(u_[2]); q_ = [(float(a_), float(b_)) for a_, b_ in re.findall(rf"{Z_},{Z_}", u_[2])]
                if h_ and abs(h_[1] - y0_) < 1 and min(h_[0], h_[2]) < max(x0_, cx_) + 3 and max(h_[0], h_[2]) > min(x0_, cx_) - 3: fremd_ = True
                if any(abs(a_ - min(max(a_, min(x0_, cx_)), max(x0_, cx_))) < 3 and abs(b_ - y0_) < 1 for a_, b_ in q_): fremd_ = True
            if fremd_: continue
            dx_ = cx_ - x0_; neu_ = t_[2][:g_.start()] + f"L{lx_:.1f},{ly_:.1f}L{cx_:.1f},{y0_:.1f}" if g_.re.pattern.startswith("L") else f"M{cx_:.1f},{y0_:.1f}L{lx_:.1f},{ly_:.1f}" + t_[2][g_.end():]
            if g_.re.pattern.startswith("L") and t_[2].rstrip() != t_[2]: neu_ += " "
            nx_ = round(x1_ + dx_, 1)
            for kk_ in svg_paths:
                svg_paths[kk_] = [f"M{cx_:.1f},{y0_:.1f}L{nx_:.1f},{y1_:.1f}" if v_ == d_ else "".join(neu_ if sp_ == t_[2] else "" if any(sp_ == q_[2] for q_ in kurz_) else sp_ for sp_ in re.split(r"(?=M)", v_)) for v_ in svg_paths[kk_]]
            for q_, st_ in enumerate(STUBS):
                if (round(st_[0], 1), round(st_[1], 1)) == k_: STUBS[q_] = (nx_,) + tuple(st_[1:])
            for q_, z_ in enumerate(PFEIL_ZIEL):
                if math.dist(z_[:2], k_) < 1: PFEIL_ZIEL[q_] = (nx_,) + tuple(z_[1:])
            _stub_end.add((nx_, round(y1_, 1))); _no_round.add((nx_, round(y1_, 1))); SCHRAEG_DURCH_P.add((round(cx_, 1), round(y0_, 1))); n_.append(f"{x0_:.0f}/{y0_:.0f}")
    for kk_ in svg_paths: svg_paths[kk_] = [v_ for v_ in svg_paths[kk_] if v_.strip()]
    if n_: print("REGELN 5.1 Pfeil in der Geraden der Schräge:", "; ".join(n_))
_pfeil_in_schraege()
svg_paths = {k_: [_rund_stub2(d_) for d_ in v_] for k_, v_ in svg_paths.items()}
# Weiche mit Mini-Radius (Ast beginnt genau im Weichenknoten, Thun 14.10. "Weiche nach oben runden"): Ausrundung mit vollem
# Radius, das gerade Stück davor liegt auf dem durchgehenden Gleis
_N = r"(-?[\d.]+)"
_pat_s = re.compile(r"M%s,%sH\1Q%s,\2 %s,%sL%s,%s" % (_N, _N, _N, _N, _N, _N, _N))
def _vollrad(m_):
    x0, y0, cx, ex, ey, lx, ly = map(float, m_.groups())
    if abs(cx - x0) > 4.5: return m_[0]
    ux, uy = lx - cx, ly - y0; L_ = math.hypot(ux, uy)
    if abs(cx - x0) > 2.5 and (_laeuft_durch(x0, y0) or not _flach_da(x0, cx - math.copysign(6.0, ux), y0)
                               # ein ganz kurzes Zwischenstück verschwände unter der Rundung und hinge lose daran (Vauseyon, Linie 223)
                               or any(abs(w_[0] - y0) < 0.3 and w_[2] - w_[1] < 6 and min(abs(w_[1] - x0), abs(w_[2] - x0)) < 0.3 for w_ in _waag)): return m_[0]
    if L_ < 14 or abs(uy) < 1: return m_[0]
    ux, uy = ux / L_, uy / L_; r_ = 6.0; sx_ = 1 if ux > 0 else -1
    return f"M{cx - sx_ * r_:.1f},{y0:.1f}Q{cx:.1f},{y0:.1f} {cx + ux * r_:.1f},{y0 + uy * r_:.1f}L{lx:.1f},{ly:.1f}"
_pat_e = re.compile(r"%s,%sL%s,%sQ%s,%s %s,\6H\7(?=[\sM]|$)" % (_N, _N, _N, _N, _N, _N, _N))
# REGELN 1.2 (2.1.2027, Pin gqwu Thusis «Knick und nicht Ausrundung?»): ist die Schräge so eingepasst, dass für die Rundung nur 1–4 px bleiben, läuft
# sie auf dem anschliessenden waagrechten Gleis weiter; beginnt dieses erst dort, wird sein Anfang gekürzt (kein Knubbel, REGELN 1.6).
_waag = [(float(y_), *sorted((float(a_), float(b_)))) for v_ in svg_paths.values() for d_ in v_ for a_, y_, b_ in re.findall(r"M%s,%sH%s" % (_N, _N, _N), d_)]
def _laeuft_durch(x_, y_):          # Weiche an einem durchlaufenden Gleis: die Rundung bleibt, wie sie ist (sonst rückt der Abzweig von seinem Knoten weg)
    return any(abs(w_[0] - y_) < 0.3 and w_[1] < x_ - 1 and w_[2] > x_ + 1 for w_ in _waag)
def _flach_da(xa_, xb_, y_):
    a_, b_ = sorted((xa_, xb_)); st_ = a_ + 0.3
    for l_, r_ in sorted((w_[1], w_[2]) for w_ in _waag if abs(w_[0] - y_) < 0.3):
        if l_ <= st_ + 0.3 and r_ > st_: st_ = r_
    return st_ >= b_ - 0.3
_teilst = [sp_.strip() for v_ in svg_paths.values() for d_ in v_ for sp_ in re.split(r"(?=M)", d_) if sp_.strip()]
def _teilenden(sp_):
    a_ = re.match(r"M%s,%s" % (_N, _N), sp_); z_ = re.search(r"H%s$" % _N, sp_); p_ = re.findall(r"%s,%s" % (_N, _N), sp_)
    return (float(a_[1]), float(a_[2])), (float(z_[1]) if z_ else float(p_[-1][0]), float(p_[-1][1]))
_teilend = [_teilenden(sp_) for sp_ in _teilst]; _KURZ_AB = {}          # (x, y) Anfang eines waagrechten Stücks -> neuer Anfang
def _vollrad_e(m_):
    px, py, lx, ly, cx, cy, ex = map(float, m_.groups())
    if abs(ex - cx) > 4.5: return m_[0]
    ux, uy = px - cx, py - cy; L_ = math.hypot(ux, uy)
    if L_ < 6 or abs(uy) < 1: return m_[0]
    ux, uy = ux / L_, uy / L_; r_ = min(6.0, L_ - 0.5); sx_ = 1 if ux > 0 else -1; nx_ = cx - sx_ * r_
    if r_ < abs(ex - cx) + 1.5 or not _flach_da(ex, nx_, cy): return m_[0]
    hier_ = [(a_ if abs(z_[0] - ex) < 0.3 and abs(z_[1] - cy) < 0.3 else z_, sp_) for (a_, z_), sp_ in zip(_teilend, _teilst) for q_ in (a_, z_) if math.dist(q_, (ex, cy)) < 0.3]
    if (abs(ex - cx) > 2.5 or math.hypot(lx - cx, ly - cy) < 14) and _laeuft_durch(ex, cy): return m_[0]
    if not _laeuft_durch(ex, cy) and len(hier_) > 1:          # dasselbe Gleis geht hier waagrecht weiter: sein Anfang rückt hinter die Rundung
        an_ = {(h_[0], sp_) for h_, sp_ in hier_ if re.fullmatch(r"M%s,%sH%s" % (_N, _N, _N), sp_)}; rest_ = {sp_ for _, sp_ in hier_} - {sp_ for _, sp_ in an_}
        if len(an_) != 1 or len(rest_) > 1 or (next(iter(an_))[0] - nx_) * -sx_ < 1: return m_[0]
        _KURZ_AB[(round(ex, 1), round(cy, 1))] = round(nx_, 1)
    return f"{m_[1]},{m_[2]}L{cx + ux * r_:.1f},{cy + uy * r_:.1f}Q{cx:.1f},{cy:.1f} {nx_:.1f},{cy:.1f}"
if RU.get("r46", True):
    svg_paths = {k_: [_pat_e.sub(_vollrad_e, _pat_s.sub(_vollrad, d_)) for d_ in v_] for k_, v_ in svg_paths.items()}
    _kab = lambda x_, y_: f"{_KURZ_AB.get((round(float(x_), 1), round(float(y_), 1)), float(x_)):.1f}"
    svg_paths = {k_: [re.sub(r"M%s,%sH%s(?=\s*M|\s*$)" % (_N, _N, _N), lambda m_: f"M{_kab(m_[1], m_[2])},{m_[2]}H{_kab(m_[3], m_[2])}", d_) if _KURZ_AB else d_ for d_ in v_] for k_, v_ in svg_paths.items()}
# Regel 48 (opt-in, Verbindungsprüfung 15.10.): Spurwechsel, der an der Weiche ohne Ausrundung beginnt ("M x,y L ..." schräg),
# bekommt am Anfang dieselbe Ausrundung wie am Ende (Rothrist, Zofingen)
_pat48 = re.compile(r"(?:^|(?<=\s))M%s,%sL%s,%s(?=Q)" % (_N, _N, _N, _N))
def _r48(m_):
    x0, y0, x1, y1 = map(float, m_.groups())
    L_ = math.hypot(x1 - x0, y1 - y0)
    if abs(y1 - y0) < 5 or L_ < 12: return m_[0]
    if (round(x0, 1), round(y0, 1)) in SCHRAEG_DURCH_P: return m_[0]     # R5b: Schräge läuft gerade durch die Weiche
    ux, uy = (x1 - x0) / L_, (y1 - y0) / L_; r_ = 6.0; sx_ = 1 if ux > 0 else -1
    return f"M{x0 - sx_ * r_:.1f},{y0:.1f}Q{x0:.1f},{y0:.1f} {x0 + ux * r_:.1f},{y0 + uy * r_:.1f}L{x1:.1f},{y1:.1f}"
if RU.get("r48", False):
    svg_paths = {k_: [_pat48.sub(_r48, d_) for d_ in v_] for k_, v_ in svg_paths.items()}
# Teilpfade der Länge 0 ("M x,y H x") zeichnen mit runden Enden einen Punkt: weglassen
_z0 = re.compile(r"M(-?[\d.]+),(-?[\d.]+)H\1(?=\s*M|\s*$)")
svg_paths = {k_: [z_ for z_ in (_z0.sub("", d_).strip() for d_ in v_) if z_] for k_, v_ in svg_paths.items()}
# S1b (16.11.2026, Daniel F1: «Ausrundung und ein Stummel je Gleis»): waagrechte Teilpfade «Mx,yLx2,y» (z. B. von
# _stub_buendel nachgezogen) als «Mx,yHx2» schreiben, sonst finden Kürzen am Knick und G6 den Überstand nicht (Sagliains: 6 px)
_hl = re.compile(r"(?:^|(?<=\s))M(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),\2(?=\s|M|$)")
svg_paths = {k_: [_hl.sub(lambda m: m[0] if m[1] == m[3] else f"M{m[1]},{m[2]}H{m[3]}", d_) for d_ in v_] for k_, v_ in svg_paths.items()}
def _auslauf_auf_gleis(svg_paths):
    """REGELN 1.6 (24.12.2026, Cornaux 154866177): eine Schräge läuft waagrecht auf einem Gleis aus. Liegt ihre Weiche am Anfang von dessen
    Ausrundung, ist die Höhe des Knotens schon 0,3–1,5 px daneben; der Auslauf kommt auf die Höhe des Gleises (sonst Knubbel)."""
    alle_ = [d_ for v_ in svg_paths.values() for d_ in v_]
    waag_ = [(float(y_), *sorted((float(a_), float(b_))), d_) for d_ in alle_ for a_, y_, b_ in re.findall(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", d_) if abs(float(a_) - float(b_)) > 12]
    n_ = []
    def _neu(d_):
        for m_ in re.finditer(r"Q-?[\d.]+,(-?[\d.]+) (-?[\d.]+),\1(?:H(-?[\d.]+))?(?=[\sM]|$)|M(-?[\d.]+),(-?[\d.]+)(?:H(-?[\d.]+))?Q-?[\d.]+,\5 ", d_):
            y_ = m_[1] or m_[5]; xs_ = [float(v_) for v_ in (m_[2], m_[3], m_[4], m_[6]) if v_]
            if any(abs(w_[0] - float(y_)) < 0.3 and w_[1] - 1 <= min(xs_) and max(xs_) <= w_[2] + 1 for w_ in waag_): continue
            z_ = {w_[0] for w_ in waag_ if w_[3] != d_ and 0.3 <= abs(w_[0] - float(y_)) <= 1.5 and any(w_[1] - 2 <= x_ <= w_[2] + 2 for x_ in xs_)}
            if len(z_) != 1: continue
            d_ = re.sub(r",%s(?![\d.])" % re.escape(y_), f",{z_.pop():.1f}", d_); n_.append(f"{xs_[0]:.0f}/{y_}")
            return d_
        return d_
    for k_ in svg_paths: svg_paths[k_] = [_neu(d_) for d_ in svg_paths[k_]]
    return n_
_nau = _auslauf_auf_gleis(svg_paths)
if _nau: print("REGELN 1.6: Auslauf der Schräge auf die Höhe des Gleises:", "; ".join(_nau))
# Gerades Gleis, das genau am Knick eines ausgerundeten Pfeils endet: bis zum Beginn der Ausrundung kürzen (kein Überstand)
_all_d =" ".join(svg_paths[True] + svg_paths[False])
for xs_, xk_, ys_ in _RS:
    if re.search(r"M%s,%s[HQL]" % (re.escape(f"{xk_:.1f}"), re.escape(ys_)), _all_d) and not re.search(r"M%s,%sQ" % (re.escape(f"{xs_:.1f}"), re.escape(ys_)), "M" + _all_d.split("M%s,%s" % (f"{xk_:.1f}", ys_))[1][:0]):
        continue      # am Knick beginnt ein weiteres Gleis (Thun Ost: Lücke vor dem Abzweig): Gleis nicht kürzen
    pat_ = re.compile(r"M(-?[\d.]+),%s((?:H-?[\d.]+)*)H%s(?=[\sM]|$)" % (re.escape(ys_), re.escape(f"{xk_:.1f}")))
    def _tr(m_):
        x0_ = float(m_[1])
        if (xk_ - x0_) * (xk_ - xs_) <= 0 or abs(xk_ - x0_) <= abs(xk_ - xs_): return m_[0]
        return f"M{m_[1]},{ys_}{m_[2]}H{xs_:.1f}"
    svg_paths = {k_: [pat_.sub(_tr, d_) for d_ in v_] for k_, v_ in svg_paths.items()}
# Regel G6 (28.10.2026, Vauseyon Hinweis ypdo: «Rundung nicht vor Stummel»): ein gerades Stück, das über den Anfang
# einer Ausrundung hinaus bis zu 9 px weiterläuft und dort frei endet, wird am Anfang der Ausrundung gekürzt (kein Knubbel)
def _knubbel(svg_paths):
    alle = [(k_, i_, sp_) for k_, v_ in svg_paths.items() for i_, d_ in enumerate(v_) for sp_ in re.split(r"(?=M)", d_) if sp_.strip()]
    starts = [tuple(map(float, re.match(r"M(-?[\d.]+),(-?[\d.]+)", sp_).groups())) for _, _, sp_ in alle]
    qstarts = [st_ for st_, (_, _, sp_) in zip(starts, alle) if re.match(r"M[-\d.]+,[-\d.]+Q", sp_.strip())]
    # Ausrundung am Anfang eines Gleises: Anfang -> x ihres Endes (nach welcher Seite sie läuft); bogen_: Enden, die mit einer Ausrundung einmünden
    qz_ = {(float(m_[1]), float(m_[2])): float(m_[4]) for m_ in (re.match(r"M(-?[\d.]+),(-?[\d.]+)(?:H(-?[\d.]+))?Q[-\d.]+,[-\d.]+ (-?[\d.]+),", sp_.strip()) for _, _, sp_ in alle) if m_ and m_[3] in (None, m_[1])}
    bogen_ = [(float(m_[1]), float(m_[2])) for m_ in (re.search(r"Q[-\d.]+,[-\d.]+ (-?[\d.]+),(-?[\d.]+)(?:H(-?[\d.]+))?$", sp_.strip()) for _, _, sp_ in alle) if m_ and m_[3] in (None, m_[1])]
    ends = []
    for _, _, sp_ in alle:
        pts_ = re.findall(r"(-?[\d.]+),(-?[\d.]+)", sp_); h_ = re.findall(r"H(-?[\d.]+)\s*$", sp_.strip())
        ends.append((float(h_[0]), float(pts_[-1][1])) if h_ else (float(pts_[-1][0]), float(pts_[-1][1])))
    ersatz = {}
    for (k_, i_, sp_), st_, en_ in zip(alle, starts, ends):
        m_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", sp_.strip())
        if not m_: continue
        x0_, y_, x1_ = float(m_[1]), float(m_[2]), float(m_[3])
        # beginnt das Stück selbst schon hinter dem Anfang einer Ausrundung (enge Weichenfolge, Siselen-Finsterhennen 26.12.2026), fällt es ganz weg:
        # es hängt nur am Bogen, der davor endet, und der liegt dort schon auf dem weiterlaufenden Gleis
        for (qx_, qy_), zx_ in qz_.items():
            for frei_, anf_, r_ in ((x1_, x0_, 1), (x0_, x1_, -1)):
                nah_ = lambda l_, x_: sum(1 for a_, b_ in l_ if abs(a_ - x_) < 0.15 and abs(b_ - y_) < 0.15)
                if abs(qy_ - y_) <= 0.3 and abs(frei_ - qx_) <= 9 and (x1_ - x0_) * r_ > 0 and (anf_ - qx_) * r_ > 0.5 and (zx_ - frei_) * r_ > 0 \
                        and nah_(bogen_, anf_) == 1 and nah_(starts + ends, anf_) == 2 and nah_(starts + ends, frei_) == 1:
                    ersatz[(k_, i_, sp_)] = ""
        if (k_, i_, sp_) in ersatz: continue
        for qx_, qy_ in qstarts:
            if abs(qy_ - y_) > 0.3: continue
            for frei_, anf_ in ((x1_, x0_), (x0_, x1_)):
                if any(abs(d_[0] - frei_) < 0.6 and abs(d_[1] - y_) < 0.6 for d_ in dots): continue      # Prellbock ist kein freies Ende (Cornaux)
                # der Pfeil am Planrand auch nicht (26.12.2026, Biel Ost Gl. 522: im Regionalplan blieb sonst eine Lücke zum Nachbarplan)
                if any(abs(p_[0] - frei_) < 0.6 and abs(p_[1] - y_) < 0.6 and p_ not in PFEIL_WEITER for p_ in arrows): continue
                if 0.5 < abs(frei_ - qx_) <= 9 and (qx_ - anf_) * (frei_ - anf_) > 0 and abs(qx_ - anf_) < abs(frei_ - anf_):
                    anz_ = sum(1 for (a_, b_) in starts + ends if abs(a_ - frei_) < 0.6 and abs(b_ - y_) < 0.6)
                    # liegt ein zweites gerades Stück darauf, das am gleichen Ort frei endet, ist es derselbe Überstand (Aarberg, 27.12.2026)
                    anz_ -= sum(1 for _, _, sp2_ in alle if sp2_ is not sp_ for m2_ in [re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", sp2_.strip())]
                                if m2_ and abs(float(m2_[2]) - y_) < 0.6 for f2_, a2_ in ((float(m2_[1]), float(m2_[3])), (float(m2_[3]), float(m2_[1])))
                                if abs(f2_ - frei_) < 0.6 and (qx_ - a2_) * (frei_ - a2_) > 0 and abs(qx_ - a2_) < abs(frei_ - a2_))
                    if anz_ <= 1:
                        neu_ = f"M{x0_:.1f},{y_:.1f}H{qx_:.1f}" if frei_ == x1_ else f"M{qx_:.1f},{y_:.1f}H{x1_:.1f}"
                        # S1b (16.11.2026, Prüfstand sagliains K): liegt der Rest ganz auf einem anderen geraden Gleis
                        # derselben Höhe (gleich dick oder dicker), ist er überzählig – weglassen statt als Spitzkehre stehen lassen
                        lo_, hi_ = sorted((anf_, qx_))
                        for (k2_, i2_, sp2_) in alle:
                            m2_ = re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", sp2_.strip())
                            if not m2_ or sp2_ is sp_ or abs(float(m2_[2]) - y_) > 0.05 or not (k2_ == k_ or k2_ is True): continue
                            a2_, b2_ = sorted((float(m2_[1]), float(m2_[3])))
                            if a2_ <= lo_ + 0.05 and b2_ >= hi_ - 0.05 and (a2_, b2_) != (min(x0_, x1_), max(x0_, x1_)): neu_ = ""; break
                        ersatz[(k_, i_, sp_)] = neu_
    for (k_, i_, sp_), neu_ in ersatz.items():
        svg_paths[k_][i_] = re.sub(r"\s{2,}", " ", svg_paths[k_][i_].replace(sp_.strip(), neu_, 1)).strip()
    for k_ in svg_paths: svg_paths[k_] = [d_ for d_ in svg_paths[k_] if d_]
    return len(ersatz)
if RU.get("g6_knubbel", True):
    _nk = _knubbel(svg_paths)
    if _nk: print(f"G6: {_nk} Überstand(e) vor Ausrundung gekürzt")


# REGELN 2.10 (Schritt V4e, 21.11.2026, Avenches – Daniel: «Stumpen nach rechts soll VOR dem Gleis enden, das ins Hauptgleis
# hochgeht»): ein Stumpfgleis (Prellbock), dessen gerades Ende ein anderes gezeichnetes Gleis ohne Weiche schneidet, endet
# kurz vor dem Schnitt. Abstell-/Anschlussgleise sind ohne Längenmassstab gezeichnet (2.10); in OSM liegt das Gleisende vor
# dem querenden Gleis, erst die Stauchung schiebt es darüber. cfg «stumpf_vor_schnitt» (alle Wege), Abstand
# «stumpf_schnitt_px» (8 px vor dem Schnitt), mindestens «stumpf_min_px» (6 px) ab der letzten Weiche, höchstens
# «stumpf_max_px» (3 Ebenen) gekürzt, sonst bleibt es. DKW und OSM-Kreuzungen sind kein Schnitt (Rothrist/Zofingen: sonst
# wurden Gleise durch das DKW-Feld hindurch um Hunderte px gekürzt).
STUMPF_X = {}
def _stumpf_vor_schnitt(svg_paths, dots):
    _ab = CFG.get("stumpf_schnitt_px", 8.0); _mn = CFG.get("stumpf_min_px", 6.0)
    _mx = CFG.get("stumpf_max_px", 3 * CFG["lane_px"])        # höchstens so viel kürzen (sonst ist es kein gestauchtes Ende)
        # (Zofingen: EKW-Kreuzung): kein Schnitt an einem gezeichneten OSM-Weichen- oder Kreuzungsknoten, an einem Symbol der
    # Regel 45 und an DKW von Hand (dkw_px)
    _frei = [(xpos(n_, SD[n_][0]), ypos(n_)) for n_, t_ in ntag.items()
             if t_.get("railway") in ("switch", "railway_crossing") and n_ in home and n_ in SD]
    _frei += [(v_[0], v_[1]) for v_ in R45_DKW.values()] + [(PXW(d_["x"]), float(d_["y"])) for d_ in OVR.get("dkw_px", [])]
    def _poly(sp_):
        toks = re.findall(r"([MHLQV])([^MHLQV]*)", sp_); pts = []; cur = None
        for c, a in toks:
            v = [float(t) for t in re.findall(r"-?[\d.]+", a)]
            if c == "M": cur = (v[0], v[1]); pts.append(cur)
            elif c == "H":
                for x in v: cur = (x, cur[1]); pts.append(cur)
            elif c == "V":
                for y in v: cur = (cur[0], y); pts.append(cur)
            elif c == "L":
                for i in range(0, len(v) - 1, 2): cur = (v[i], v[i + 1]); pts.append(cur)
            elif c == "Q":
                for i in range(0, len(v) - 3, 4):
                    c0 = cur; cq = (v[i], v[i + 1]); ce = (v[i + 2], v[i + 3])
                    for t in (0.25, 0.5, 0.75, 1.0):
                        pts.append(((1 - t) ** 2 * c0[0] + 2 * (1 - t) * t * cq[0] + t * t * ce[0],
                                    (1 - t) ** 2 * c0[1] + 2 * (1 - t) * t * cq[1] + t * t * ce[1]))
                    cur = ce
        return pts
    alle = [(k_, i_, sp_.strip()) for k_, v_ in svg_paths.items() for i_, d_ in enumerate(v_) for sp_ in re.split(r"(?=M)", d_) if sp_.strip()]
    poly = [_poly(sp_) for _, _, sp_ in alle]
    hor = [re.fullmatch(r"M(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", sp_) for _, _, sp_ in alle]
    _stopxy = {(round(xpos(n_, SD[n_][0]), 1), round(ypos(n_), 1)): n_ for n_ in stops if n_ in home}
    neu_dots = list(dots); ersatz = {}; n_ok = 0
    for j_, d_ in enumerate(dots):
        xd, yd = d_[0], d_[1]
        # waagrechte Teilstücke auf der Höhe des Prellbocks, zusammenhängend vom Prellbock nach innen
        hs = [(a_, (float(m_[1]), float(m_[3]))) for a_, m_ in enumerate(hor) if m_ and abs(float(m_[2]) - yd) < 0.3]
        if not any(abs(x0 - xd) < 0.3 or abs(x1 - xd) < 0.3 for _, (x0, x1) in hs): continue
        dr = None
        for _, (x0, x1) in hs:
            if abs(x1 - xd) < 0.3 and abs(x0 - xd) >= 0.3: dr = 1 if x1 > x0 else -1
            if abs(x0 - xd) < 0.3 and abs(x1 - xd) >= 0.3: dr = 1 if x0 > x1 else -1
        if dr is None: continue
        lauf = set(); lim = xd
        while True:
            w_ = [(a_, xs_) for a_, xs_ in hs if a_ not in lauf and any(abs(x - lim) < 0.3 for x in xs_)]
            if not w_: break
            for a_, xs_ in w_: lauf.add(a_); lim = min(lim, *xs_) if dr > 0 else max(lim, *xs_)
        # innere Grenze: letzte Stelle, an der ein anderes Gleis auf der Höhe ansetzt (Weiche) – davon weg zum Prellbock
        xj = lim
        for b_, P in enumerate(poly):
            if b_ in lauf: continue
            for q in (P[0], P[-1]):
                if abs(q[1] - yd) < 0.6 and (q[0] - lim) * dr >= -0.3 and (xd - q[0]) * dr > 0.3: xj = max(xj, q[0]) if dr > 0 else min(xj, q[0])
        # Schnitte anderer Gleise mit dem Stück xj … Prellbock
        xc = None
        for b_, P in enumerate(poly):
            if b_ in lauf: continue
            if any(abs(q[1] - yd) < 0.6 and (q[0] - xj) * dr >= -0.3 and (xd - q[0]) * dr >= -0.3 for q in (P[0], P[-1])): continue
            for (ax, ay), (bx, by) in zip(P, P[1:]):
                if (ay - yd) * (by - yd) >= 0: continue
                x_ = ax + (yd - ay) * (bx - ax) / (by - ay)
                if any(math.hypot(x_ - fx, yd - fy) < 12 for fx, fy in _frei): continue
                if (x_ - xj) * dr > 0.5 and (xd - x_) * dr > -0.5 and (xc is None or (x_ - xc) * dr < 0): xc = x_
            # 24.12.2026 (Daniel, Pin 0pgr Aarau GB «prellbock auf dem Gleis?»): ein anderes Gleis kommt ohne Weiche schräg auf
            # die Höhe des Stumpens und läuft über dessen Ende hinaus weiter – der Prellbock läge auf diesem Gleis
            for Q_ in (P, P[::-1]):
                i0 = next((i_ for i_, q in enumerate(Q_) if abs(q[1] - yd) < 0.3), None)
                if not i0 or (Q_[-1][0] - xd) * dr < 0.5 or abs(Q_[-1][1] - yd) > 0.3 or (Q_[i0][0] - xd) * dr > 3: continue
                st_ = next(((u, w) for u, w in zip(Q_[i0 - 1::-1], Q_[i0::-1]) if abs(u[1] - w[1]) > 1.2 * abs(u[0] - w[0])), None)
                if st_ is None or (st_[1][0] - st_[0][0]) * dr <= 0: continue
                (ax, ay), (bx, by) = st_; x_ = ax + (yd - ay) * (bx - ax) / (by - ay)
                if any(math.hypot(x_ - fx, yd - fy) < 12 for fx, fy in _frei): continue
                if (x_ - xj) * dr > 0.5 and (xd - x_) * dr > -0.5 and (xc is None or (x_ - xc) * dr < 0): xc = x_
        if xc is None: continue
        xn = xc - dr * _ab
        if (xn - xj) * dr < _mn or (xd - xn) * dr > _mx: continue
        for a_ in lauf:
            x0, x1 = (float(hor[a_][1]), float(hor[a_][3]))
            lo_, hi_ = (x0, x1) if dr > 0 else (x1, x0)
            if (lo_ - xn) * dr >= 0: ersatz[a_] = ""                      # ganz hinter dem neuen Ende
            elif (hi_ - xn) * dr > 0:
                ersatz[a_] = (f"M{x0:.1f},{yd:.1f}H{xn:.1f}" if (x1 - x0) * dr > 0 else f"M{xn:.1f},{yd:.1f}H{x1:.1f}")
        neu_dots[j_] = (round(xn, 1),) + tuple(d_[1:]); n_ok += 1
        n_ = _stopxy.get((round(xd, 1), round(yd, 1)))
        if n_ is not None: STUMPF_X[n_] = round(xn, 1)
        if ARGS.dbg: print("STUMPF", round(xd, 1), round(yd, 1), "->", round(xn, 1), "Schnitt", round(xc, 1))
    for a_, neu_ in ersatz.items():
        k_, i_, sp_ = alle[a_]
        svg_paths[k_][i_] = re.sub(r"\s{2,}", " ", svg_paths[k_][i_].replace(sp_, neu_, 1)).strip()
    for k_ in svg_paths: svg_paths[k_] = [d_ for d_ in svg_paths[k_] if d_]
    return n_ok, neu_dots
if CFG.get("stumpf_vor_schnitt", True):
    _ns, dots = _stumpf_vor_schnitt(svg_paths, dots)
    if _ns: print(f"REGELN 2.10: {_ns} Stumpfgleis(e) vor dem Schnitt beendet")

ZG_SCHRAEGEN = []          # (x von, x bis, neue Schräge) – das DKW-Symbol (REGELN 2.4) folgt der zusammengelegten Schräge
def _zg_zusammenlegen(svg_paths):
    """REGELN 1.9 (Schritt K0, 19.11.2026; Hinweise Aarau fmlk/vnyq, Zweisimmen jy8r): Zwischengerade im Bahnhofplan –
    ein Gleis wechselt zweimal in dieselbe Richtung die Ebene (Schräge – kurzes waagrechtes Stück – Schräge), an den beiden
    Knicken liegt weder Weiche noch Gleisende, auf dem Stück keine Gleisnummer: die beiden Schrägen werden zu einer
    60°-Schräge in der Mitte des Stücks zusammengelegt (vorher/nachher waagrecht auf den beiden Ebenen weiter).
    Teilpfade werden dazu an Stellen mit genau zwei Enden zu durchgehenden Gleisen verkettet (wie code/zwischengeraden.py).
    cfg «zg_zusammen» (Standard an), «zg_max_ebenen» (Länge des waagrechten Stücks, Standard 2 Ebenen)."""
    lp = CFG["lane_px"]; t60 = math.tan(math.radians(CFG["sw_angle"])); lmax = CFG.get("zg_max_ebenen", 2.0) * lp
    def _ecken_(p):
        q = [p[0]]
        for i in range(1, len(p) - 1):
            a, b, c = q[-1], p[i], p[i + 1]; u = (b[0] - a[0], b[1] - a[1]); w = (c[0] - b[0], c[1] - b[1])
            if abs(u[0] * w[1] - u[1] * w[0]) < 0.02 * (math.hypot(*u) * math.hypot(*w) + 1e-9) and u[0] * w[0] + u[1] * w[1] > 0: continue
            # sehr kurzes Mittelstück einer Schräge: die Rundung auf 0,1 px täuscht einen Knick vor (Bern 65599929, 23.12.2026)
            if min(math.hypot(*u), math.hypot(*w)) < 6 and u[0] * w[0] + u[1] * w[1] > 0 \
                    and abs(u[0] * w[1] - u[1] * w[0]) < 0.12 * math.dist(a, c): continue
            q.append(b)
        q.append(p[-1]); return q
    def _pts_(sp):
        pts = []; cur = None
        for c, a in re.findall(r"([MHLQCV])([^MHLQCV]*)", sp):
            v = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", a)]
            if c == "C":                  # steiler S-Bogen (scurve, zu eng): als Gerade zum Endpunkt (K0b, Solothurn)
                if not CFG.get("zg_cbogen", True): return None
                for i in range(0, len(v) - 5, 6): cur = (v[i + 4], v[i + 5]); pts.append(cur)
                continue
            if c == "M": cur = (v[0], v[1]); pts.append(cur)
            elif c == "H":
                for x in v: cur = (x, cur[1]); pts.append(cur)
            elif c == "V":
                for y in v: cur = (cur[0], y); pts.append(cur)
            elif c == "L":
                for i in range(0, len(v) - 1, 2): cur = (v[i], v[i + 1]); pts.append(cur)
            elif c == "Q":
                for i in range(0, len(v) - 3, 4): pts.append((v[i], v[i + 1])); cur = (v[i + 2], v[i + 3]); pts.append(cur)
        p2 = []
        for p in pts:
            if not p2 or math.dist(p, p2[-1]) >= 0.15: p2.append(p)
        return _ecken_(p2) if len(p2) >= 2 else None
    teile = []                 # [klasse, d-Index, Teilpfad-Text, Ecken]
    for k_ in (True, False):
        for j_, d_ in enumerate(svg_paths[k_]):
            for sp_ in re.split(r"(?=M)", d_):
                if sp_.strip():
                    p_ = _pts_(sp_.strip())
                    if p_: teile.append([k_, j_, sp_.strip(), p_])
    def _abst(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
        t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    def _knoten(p, ausser, tol=1.0):
        if any(math.hypot(p[0] - dx_, p[1] - dy_) < 2.5 for dx_, dy_, *_r in dots): return True
        for k, T in enumerate(teile):
            if k in ausser: continue
            P = T[3]
            if min(q[0] for q in P) - tol > p[0] or max(q[0] for q in P) + tol < p[0]: continue
            if any(_abst(p, a, b) <= tol for a, b in zip(P, P[1:])): return True
        return False
    def _nahe(p, ausser, tol=1.0):
        """(Punkt auf einem Weichenpunkt?, Teile, die p berühren)"""
        dot = any(math.hypot(p[0] - dx_, p[1] - dy_) < 2.5 for dx_, dy_, *_r in dots); ks = set()
        for k, T in enumerate(teile):
            if k in ausser: continue
            P = T[3]
            if min(q[0] for q in P) - tol > p[0] or max(q[0] for q in P) + tol < p[0]: continue
            if any(_abst(p, a, b) <= tol for a, b in zip(P, P[1:])): ks.add(k)
        return dot, ks
    r_ab = CFG["sw_radius"] + 1.5
    def _abzweig(k, p):
        """K0b (Hinweis Solothurn xke0): Teil k beginnt/endet als Weiche am Knick p – waagrecht bis p, dann schräg weg.
        Gibt (Ende 0/1, Zielebene y, x-Richtung) oder None."""
        P = teile[k][3]
        for e, Q in ((0, P), (1, P[::-1])):
            if len(Q) >= 3 and abs(Q[0][1] - p[1]) < 0.5 and math.dist(Q[0], p) <= r_ab and math.dist(Q[1], p) <= 1.5 \
                    and abs(Q[2][1] - p[1]) >= 0.5:
                return e, Q[2][1], (1 if Q[2][0] > Q[1][0] else -1)
        return None
    key = lambda p: (round(p[0] * 2) / 2, round(p[1] * 2) / 2)
    enden = collections.defaultdict(list)
    for k, T in enumerate(teile): enden[key(T[3][0])].append((k, 0)); enden[key(T[3][-1])].append((k, 1))
    nb = {}
    for kp, l in enden.items():
        if len(l) != 2 or l[0][0] == l[1][0]: continue
        # K0b (Zweisimmen jy8r): über den Wechsel dünn↔dick verketten, Klassengrenze wird beim Zusammenlegen auf die Schräge gelegt
        if teile[l[0][0]][0] != teile[l[1][0]][0] and not CFG.get("zg_klassen", True): continue
        dot_, ks_ = _nahe(kp, {l[0][0], l[1][0]})
        if dot_: continue
        if ks_ and not (CFG.get("zg_abzweig", True) and all(_abzweig(k, kp) for k in ks_)): continue
        nb[l[0]] = l[1]; nb[l[1]] = l[0]
    seen = set(); ketten = []
    for k in range(len(teile)):
        if k in seen: continue
        cur, e = k, 0; g = 0
        while (cur, e) in nb and g < 500:
            j, f = nb[(cur, e)]
            if j == k: break
            cur, e = j, 1 - f; g += 1
        pts = []; ids = []; c = cur; grenzen = []
        while c not in seen:
            seen.add(c); P = teile[c][3] if e == 0 else teile[c][3][::-1]
            if ids and teile[c][0] != teile[ids[-1]][0]: grenzen.append(pts[-1])
            ids.append(c)
            pts += P if not pts else P[1:]
            if (c, 1 - e) not in nb: break
            c, f = nb[(c, 1 - e)]; e = f
        ketten.append((ids, _ecken_(pts), grenzen))
    # Gleisnummern: Stücke mit Nummer sind echte Gleise (REGELN 1.9 «ausser … Gleis mit Perron oder Nummer»)
    _nr = [(X(float(np.median([q_[0] for q_ in sg_["p"]]))), Y(seglane[sg_["id"]])) for sg_ in segs if sg_.get("ref") and sg_["id"] in seglane] if "seglane" in globals() else []
    ersatz = []; n_ = 0
    def _weiter(pa, pb, ids, kl_):
        """Kettenende pa auf einem Gleis der anderen Klasse, dort setzt ein gleichklassiger Fahrweg fort (Solothurn Gl. 3:
        dicker Weg kreuzt das dünne Gl. 3): das Ende nicht kürzen, sonst Lücke im Fahrweg."""
        mid_ = ((pa[0] + pb[0]) / 2, pa[1]); _d, deck_ = _nahe(mid_, set(ids))
        return bool(deck_) and all(teile[k][0] != kl_ for k in deck_) and any(
            T_[0] == kl_ and min(math.dist(pa, T_[3][0]), math.dist(pa, T_[3][-1])) <= 3.0 for k, T_ in enumerate(teile) if k not in ids)
    kette_von = {t: n for n, (ids_, _p, _gr) in enumerate(ketten) for t in ids_}
    abz_neu = {}               # Ketten-Nr. → neue Punkte (Abzweig aus der Schräge)
    def _knick_frei(a1, a2, ids, y_lo, y_hi, sx):
        """Waagrechtes Stück a1–a2 ohne Weiche an den Knicken – oder nur mit Abzweig(en), die auf dem Stück beginnen und auf eine
        Ebene zwischen y_lo und y_hi in Laufrichtung sx führen (K0b Solothurn). Gibt Liste der Abzweige oder None."""
        aus = {}; xl, xh = min(a1[0], a2[0]) - r_ab, max(a1[0], a2[0]) + r_ab
        if CFG.get("zg_abzweig", True):
            for k, T in enumerate(teile):
                if k in ids: continue
                P = T[3]
                for e, Q in ((0, P), (1, P[::-1])):
                    if len(Q) >= 3 and abs(Q[0][1] - a1[1]) < 0.5 and abs(Q[1][1] - a1[1]) < 0.5 and xl <= Q[0][0] <= xh \
                            and xl <= Q[1][0] <= xh and abs(Q[2][1] - a1[1]) >= 0.5:
                        aus[k] = (e, Q[2][1], 1 if Q[2][0] > Q[1][0] else -1)
        for p in (a1, a2):
            dot_, ks_ = _nahe(p, set(ids))
            if dot_: return None
            if any(k not in aus for k in ks_): return None
        for k, a_ in aus.items():
            if not (min(y_lo, y_hi) + 0.5 < a_[1] < max(y_lo, y_hi) - 0.5) or a_[2] != sx: return None
        return list(aus.items())
    for ids, p, grenzen in ketten:
        neu = list(p); geaendert = False; i = 1; _g = 0; abz = []; slope = None; zonen = []
        while i < len(neu) - 2 and _g < 200:
            _g += 1
            a0, a1, a2, a3 = neu[i - 1], neu[i], neu[i + 1], neu[i + 2]
            L = abs(a2[0] - a1[0]); dy1 = a1[1] - a0[1]; dy3 = a3[1] - a2[1]
            ok = abs(a2[1] - a1[1]) <= 0.3 and 0.3 < L < lmax and abs(dy1) >= 0.5 and abs(dy3) >= 0.5 and (dy1 > 0) == (dy3 > 0) \
                and abs(a0[1] - (neu[i - 2][1] if i >= 2 else a0[1])) <= 0.3 and abs(a3[1] - (neu[i + 3][1] if i + 3 < len(neu) else a3[1])) <= 0.3 \
                and (a3[0] - a0[0]) * (a2[0] - a1[0]) > 0
            sx = 1 if a3[0] > a0[0] else -1
            f1 = _knick_frei(a1, a2, ids, a0[1], a3[1], sx) if ok else None; f2 = []
            if ok and f1 is not None \
                    and not any(min(a1[0], a2[0]) - 2 <= x <= max(a1[0], a2[0]) + 2 and abs(y - a1[1]) < 1.0 for x, y in _nr) \
                    and not ((f1 or f2) and slope is not None):
                run = abs(a3[1] - a0[1]) / t60
                if abs(a3[0] - a0[0]) + 0.5 >= run:
                    xs = (a0[0] + a3[0]) / 2 - sx * run / 2
                    # Kettenende an einer Weiche (Gleis läuft dort über ein anderes, Solothurn Gl. 3): Schräge an diesem Ende
                    # ansetzen statt mittig, sonst liegt das waagrechte Stück länger auf dem anderen Gleis (G0 «GG»)
                    r_z = CFG["sw_radius"]
                    e0, e3 = neu[0], neu[-1]
                    k_a, k_e = teile[ids[0]][0], teile[ids[-1]][0]
                    if all(abs(q[1] - a0[1]) <= 0.3 for q in neu[:i]) and abs(a3[0] - e0[0]) >= run + 2 * r_z \
                            and _weiter(e0, (e0[0] + sx * (r_z + 2), e0[1]), ids, k_a): xs = e0[0] + sx * r_z
                    elif all(abs(q[1] - a3[1]) <= 0.3 for q in neu[i + 2:]) and abs(e3[0] - a0[0]) >= run + 2 * r_z \
                            and _weiter(e3, (e3[0] - sx * (r_z + 2), e3[1]), ids, k_e): xs = e3[0] - sx * (r_z + run)
                    if f1 or f2: abz = [(k_, a_, ((xs, a0[1]), (xs + sx * run, a3[1]))) for k_, a_ in f1 + f2]
                    slope = ((xs, a0[1]), (xs + sx * run, a3[1]))
                    zonen.append((min(a0[0], a3[0]), max(a0[0], a3[0]), slope))
                    neu[i - 1:i + 3] = [a0, (xs, a0[1]), (xs + sx * run, a3[1]), a3]
                    neu = _ecken_(neu); geaendert = True; n_ += 1
                    if ARGS.dbg: print("ZG zusammengelegt", [(round(x, 1), round(y, 1)) for x, y in (a1, a2)])
                    continue
            i += 1
        if geaendert:
            # Ende, das jetzt länger auf einem anderen Gleis liegt (Weiche auf dem Durchgangsgleis): nur bis zur Ausrundung
            # zeichnen, sonst Gleis auf Gleis (G0 «GG», Aarau 19.11.)
            r_ = CFG["sw_radius"]
            for a_i, b_i in ((0, 1), (-1, -2)):
                if len(neu) < 3: break
                pa, pb = neu[a_i], neu[b_i]
                weiter_ = _weiter(pa, pb, ids, teile[ids[0 if a_i == 0 else -1]][0])
                if abs(pa[1] - pb[1]) <= 0.3 and abs(pb[0] - pa[0]) > r_ + 0.5 and not weiter_ \
                        and _knoten(((pa[0] + pb[0]) / 2, pa[1]), set(ids)) and _knoten(pa, set(ids)):
                    neu[a_i] = (pb[0] - math.copysign(r_, pb[0] - pa[0]), pa[1])
            # Abzweig direkt aus der Schräge (K0b Solothurn): Weiche dort, wo die Schräge die Ebene des Abzweigs kreuzt
            for k_, (e_, yb_, sxb_), (s0_, s1_) in abz:
                n_k = kette_von.get(k_)
                if n_k is None or n_k in abz_neu: continue
                kids_, kp_, _gr = ketten[n_k]
                Q = kp_ if math.dist(kp_[0], teile[k_][3][0 if e_ == 0 else -1]) < 0.6 else kp_[::-1]
                j_ = next((j for j in range(1, len(Q)) if abs(Q[j][1] - yb_) < 0.3), None)
                if j_ is None: continue
                t_ = (yb_ - s0_[1]) / (s1_[1] - s0_[1]); xw = s0_[0] + t_ * (s1_[0] - s0_[0])
                if (Q[-1][0] - xw) * sxb_ <= r_ + 1: continue
                # Weichenpunkt auf der Schräge, Abzweig von dort waagrecht (kein Stück auf der Schräge: sonst G0 «GG»)
                abz_neu[n_k] = [(xw, yb_)] + [q for q in Q[j_:] if (q[0] - xw) * sxb_ > r_]
            ersatz.append((ids, neu, grenzen, zonen)); ZG_SCHRAEGEN.extend(zonen)
    if not ersatz: return 0
    weg = collections.defaultdict(set)
    for ids, neu, grenzen, zonen in ersatz:
        for t in ids: weg[(teile[t][0], teile[t][1])].add(teile[t][2])
        k0_ = teile[ids[0]][0]
        if not grenzen:
            svg_paths[k0_].append(_rund(neu, CFG["sw_radius"])); continue
        # Klassengrenzen (dünn↔dick, K0b Zweisimmen): lag eine Grenze im zusammengelegten Bereich (zwischen den beiden alten
        # Schrägen), kommt sie in die Mitte der neuen Schräge; sonst bleibt sie an ihrer Stelle.
        def _proj(gm):
            j_ = min(range(len(neu) - 1), key=lambda j: _abst(gm, neu[j], neu[j + 1]))
            a_, b_ = neu[j_], neu[j_ + 1]; dx_, dy_ = b_[0] - a_[0], b_[1] - a_[1]; L2_ = dx_ * dx_ + dy_ * dy_ or 1
            t_ = max(0, min(1, ((gm[0] - a_[0]) * dx_ + (gm[1] - a_[1]) * dy_) / L2_)); return j_ + t_, (a_[0] + t_ * dx_, a_[1] + t_ * dy_)
        pos = []
        for g_ in grenzen:
            z_ = next((z for z in zonen if z[0] + 0.5 < g_[0] < z[1] - 0.5), None)
            gm = ((z_[2][0][0] + z_[2][1][0]) / 2, (z_[2][0][1] + z_[2][1][1]) / 2) if z_ else g_
            pos.append(_proj(gm))
        pos.sort(key=lambda q: q[0])
        kl = k0_; start = 0.0; rest = list(neu); stuecke = []
        cur_pts = []; prev = 0
        for u_, pm in pos:
            j_ = int(u_)
            stuecke.append((kl, neu[prev:j_ + 1] + [pm] if not cur_pts else cur_pts + neu[prev:j_ + 1] + [pm]))
            cur_pts = [pm]; prev = j_ + 1; kl = not kl
        stuecke.append((kl, cur_pts + neu[prev:]))
        for kl_, pts_ in stuecke:
            pts_ = [q for n_, q in enumerate(pts_) if n_ == 0 or math.dist(q, pts_[n_ - 1]) > 0.05]
            if len(pts_) >= 2: svg_paths[kl_].append(_rund(pts_, CFG["sw_radius"]))
    for n_k, pts_ in abz_neu.items():
        kids_ = ketten[n_k][0]
        for t in kids_: weg[(teile[t][0], teile[t][1])].add(teile[t][2])
        svg_paths[teile[kids_[0]][0]].append(_rund(pts_, CFG["sw_radius"]))
    for (k_, j_), subs in weg.items():
        rest = [sp_.strip() for sp_ in re.split(r"(?=M)", svg_paths[k_][j_]) if sp_.strip() and sp_.strip() not in subs]
        svg_paths[k_][j_] = " ".join(rest)
    for k_ in svg_paths: svg_paths[k_] = [d_ for d_ in svg_paths[k_] if d_]
    return n_
if CFG.get("zg_zusammen", True):
    _nzg = _zg_zusammenlegen(svg_paths)
    if _nzg: print(f"REGELN 1.9: {_nzg} Zwischengerade(n) zu einer Schräge zusammengelegt")
_BRAUN = {True: [], False: []}
_ks = _kn = None
if SCHMAL_GEMISCHT:
    # gemischter Bahnhof (Montreux, Zweisimmen): Teilpfade nach der nächstgelegenen Spur trennen, Schmalspur braun
    from svgpathtools import parse_path as _ppS
    def _samp_d(d_, step=3.0):
        out_ = []
        try:
            for sub in _ppS(d_).continuous_subpaths():
                L_ = sub.length()
                for t_ in np.linspace(0, 1, max(2, int(L_ / step))):
                    z_ = sub.point(sub.ilength(t_ * L_)) if L_ > 0 else sub.point(0); out_.append((z_.real, z_.imag))
        except Exception: pass
        return out_
    _sgS = {x["id"]: x for x in segs}
    _ps, _pn = [], []
    for i_, d_ in DBG:
        if i_ in _sgS: (_ps if _sgS[i_].get("schmal") else _pn).extend(_samp_d(d_))
    from scipy.spatial import cKDTree as _KDS
    _ks = _KDS(np.array(_ps)) if _ps else None; _kn = _KDS(np.array(_pn)) if _pn else None
    # liegen beide Spuren auf derselben Linie (Zweisimmen westlich des Dreischienengleises), entscheidet das Gleis, dem der Teilpfad gehört
    _tS, _tN = ({p_.strip() for i_, d_ in DBG if i_ in _sgS and bool(_sgS[i_].get("schmal")) == s_ for p_ in re.split(r"(?=M)", d_)} for s_ in (True, False))
    def _ist_schmal(sub_d):
        if (sub_d in _tS) != (sub_d in _tN): return sub_d in _tS
        q_ = _samp_d(sub_d)
        if not q_ or _ks is None: return False
        if _kn is None: return True
        ds_, _ = _ks.query(q_); dn_, _ = _kn.query(q_)
        return float(np.mean(ds_)) < float(np.mean(dn_))
    for k_ in (True, False):
        keep_ = []
        for d_ in svg_paths[k_]:
            subs_ = [p_.strip() for p_ in re.split(r"(?=M)", d_) if p_.strip()]
            for x_ in subs_:
                (_BRAUN[k_] if _ist_schmal(x_) else keep_).append(x_)
        svg_paths[k_] = keep_
_BLACK_IDX = len(out)
out.append(f'<path d="{" ".join(svg_paths[False])}" stroke="{black}" stroke-width="1.6"/>')
if _BRAUN[False]: out.append(f'<path d="{" ".join(_BRAUN[False])}" stroke="{MS_BRAUN}" stroke-width="1.6"/>')
_z = re.compile(r"M([-\d.]+),([-\d.]+)L\1,\2(?=[\s\"M]|$)")
svg_paths = {k_: [_z.sub("", d_) for d_ in v_] for k_, v_ in svg_paths.items()}
_GREEN_IDX = len(out)
out.append(f'<path d="{" ".join(svg_paths[True])}" stroke="{green}" stroke-width="3.6"/>')
# Dreischienengleis (4.11.2026, D. Eckenstein: «braun-grün gestrichelt»; Zweisimmen Gl. 6/7, Chur–Ems, Worblaufen–
# Zollikofen): OSM gauge «1000;1435» – über dem grünen Gleis ein braun gestrichelter Strich gleicher Breite
_drei = {sg["id"] for sg in segs if ";" in str(sg["tags"].get("spur", "")) or ";" in str(sg["tags"].get("gauge", ""))}
if _drei:
    _dd = [d_ for i_, d_ in DBG if i_ in _drei]
    if _dd:
        _pw = {sg["id"]: sg["pax"] for sg in segs}
        for pax_ in (True, False):
            _ds = [d_ for i_, d_ in DBG if i_ in _drei and _pw.get(i_) == pax_]
            if _ds: out.append(f'<path d="{" ".join(_ds)}" stroke="{MS_BRAUN}" stroke-width="{3.6 if pax_ else 1.6}" stroke-dasharray="{"7 7" if pax_ else "4 4"}"/>')
if _BRAUN[True]: out.append(f'<path d="{" ".join(_BRAUN[True])}" stroke="{MS_BRAUN}" stroke-width="3.6"/>')
# Override "portale": [{"s": m, "y": [ebenen-ref...], "dir": +1}] - Tunnelportal nach Blaupause E7 (öffnet nach aussen)
for _pt in OVR.get("portale", []):        # auch im Regionalplan (bare) zeichnen (Hinweis Region Olten 15.10.)
    _xp = X(float(_pt["s"])); _dr = _pt.get("dir", 1)
    _yy = []
    for _r in _pt["y"]:
        m_ = re.fullmatch(r"n:(\d+)(?:@([+-][\d.]+))?", str(_r)); _yy.append(ypos(int(m_[1])) + float(m_[2] or 0))
    y0_, y1_ = min(_yy) - 7, max(_yy) + 7
    out.append(f'<path d="M{_xp + _dr * 5:.1f},{y0_ - 3:.1f}L{_xp:.1f},{y0_:.1f}L{_xp:.1f},{y1_:.1f}L{_xp + _dr * 5:.1f},{y1_ + 3:.1f}" fill="none" stroke="#8a8a8a" stroke-width="1.4"/>')   # Portal grau (26.10.2026)
# Über-/Unterführung (Blaupause E6, Olten Nord: Aarauer Gleise über die Basler Gleise): das untere Gleis bekommt eine Lücke,
# das obere Gleis läuft durch und hat Brückenflügel
if ZEICHNEN_UEBER:                  # auch im Regionalplan (bare): "Unterführungssymbol?" (15.10.)
    _hz = []
    for k_ in (True, False):
        for d_ in svg_paths[k_]:
            for m_ in re.finditer(r"M(-?[\d.]+),(-?[\d.]+)((?:H-?[\d.]+)+)", d_):
                xs_ = [float(m_[1])] + [float(v) for v in re.findall(r"H(-?[\d.]+)", m_[3])]
                _hz.append((min(xs_), max(xs_), float(m_[2]), k_))
            # waagrechte Stücke irgendwo in einem Pfad (Zeichnen-Linien mit Ausrundungen, Olten 388 und 531, 15.10.)
            _cx = _cy = None
            for c_, a_ in re.findall(r"([MLHQ])([^MLHQ]*)", d_):
                v_ = [float(t_) for t_ in re.findall(r"-?[\d.]+", a_)]
                if c_ == "M" and len(v_) >= 2: _cx, _cy = v_[0], v_[1]
                elif c_ == "Q" and len(v_) >= 4: _cx, _cy = v_[2], v_[3]
                elif c_ in "LH" and _cx is not None and v_:
                    nx_, ny_ = (v_[0], _cy) if c_ == "H" else (v_[0], v_[1] if len(v_) > 1 else _cy)
                    if c_ == "L" and abs(ny_ - _cy) < 0.05 and abs(nx_ - _cx) > 30:
                        _hz.append((min(_cx, nx_), max(_cx, nx_), _cy, k_))
                    _cx, _cy = nx_, ny_
    _kr = []          # (linie, horizontale, xc, y, u)
    for li_, (pts_, pax_, rund_) in enumerate(ZEICHNEN_UEBER):
        for (x0, y0), (x1, y1) in zip(pts_, pts_[1:]):
            if abs(y1 - y0) < 1: continue
            L_ = math.hypot(x1 - x0, y1 - y0); u = ((x1 - x0) / L_, (y1 - y0) / L_)
            for hi_, (hx0, hx1, hy, hk) in enumerate(_hz):
                if not (min(y0, y1) + 4 < hy < max(y0, y1) - 4): continue
                xc_ = x0 + (hy - y0) * (x1 - x0) / (y1 - y0)
                if not (hx0 + 14 < xc_ < hx1 - 14): continue       # nur echte Kreuzungen (Gleis läuft auf beiden Seiten weiter)
                _kr.append((li_, hi_, xc_, hy, u))
    # Bündel: Kreuzungen, die nahe beieinander liegen (Olten 15.10.: Aarau 540 und 531 sind zwei getrennte Brücken)
    _bund = []
    for k in sorted(_kr, key=lambda k: k[2]):
        if _bund and k[2] - _bund[-1][-1][2] < 80 and k[4][0] * _bund[-1][-1][4][0] > 0: _bund[-1].append(k)
        else: _bund.append([k])
    for _kb in _bund:
        # Lücke im unteren Gleis: eine pro Gleis über das ganze Bündel
        for hy in {round(k[3], 1) for k in _kb}:
            xs_ = [k[2] for k in _kb if round(k[3], 1) == hy]
            out.append(f'<path d="M{min(xs_) - 12:.1f},{hy:.1f}H{max(xs_) + 12:.1f}" stroke="#fff" stroke-width="8"/>')
        # Brückenflügel: aussen am Bündel, über alle gekreuzten Gleise
        u = _kb[0][4]; n = (u[1], -u[0])
        _off = {li_: min(k[2] for k in _kb if k[0] == li_) for li_ in {k[0] for k in _kb}}
        for li_, sd_ in ((min(_off, key=_off.get), -1), (max(_off, key=_off.get), 1)):
            ks_ = sorted([k for k in _kb if k[0] == li_], key=lambda k: k[3])
            a_ = (ks_[0][2], ks_[0][3]); b_ = (ks_[-1][2], ks_[-1][3])
            sg_ = sd_ * (1 if n[0] > 0 else -1)             # Seite: links (-x) bzw. rechts (+x) des Bündels, Flügel nach aussen (Olten 15.10.)
            q0 = (a_[0] - u[0] * 11 + n[0] * sg_ * 6, a_[1] - u[1] * 11 + n[1] * sg_ * 6)
            q1 = (b_[0] + u[0] * 11 + n[0] * sg_ * 6, b_[1] + u[1] * 11 + n[1] * sg_ * 6)
            f0 = (q0[0] - u[0] * 3 + n[0] * sg_ * 3, q0[1] - u[1] * 3 + n[1] * sg_ * 3)
            f1 = (q1[0] + u[0] * 3 + n[0] * sg_ * 3, q1[1] + u[1] * 3 + n[1] * sg_ * 3)
            out.append(f'<path d="M{f0[0]:.1f},{f0[1]:.1f}L{q0[0]:.1f},{q0[1]:.1f}L{q1[0]:.1f},{q1[1]:.1f}L{f1[0]:.1f},{f1[1]:.1f}" fill="none" stroke="{black}" stroke-width="1.2"/>')
    for pts_, pax_, rund_ in ZEICHNEN_UEBER:
        out.append(f'<path d="{_rund(pts_, rund_)}" stroke="{green if pax_ else black}" stroke-width="{3.6 if pax_ else 1.6}" fill="none"/>')
# Regel T4 automatisch (29.10.2026, D. Eckenstein: «nur bei Gleis über/unter anderem Gleis, und ja programmieren»;
# Rothrist Hinweis 5rte): kreuzen sich zwei gezeichnete Gleise ohne gemeinsamen OSM-Knoten und liegen sie laut OSM auf
# verschiedener Höhe (bridge/tunnel/layer), bekommt das untere Gleis eine Lücke und das obere Brückenflügel.
# Nur, wenn das Override keine Über-/Unterführung von Hand hat (Olten, Aarburg) oder cfg ueber_auto true ist.
# Meterspur (Override "meterspur": Overpass-Datei mit gauge=1000) als eigene, braune Schicht ohne Verbindung zur Normalspur
_MS_BLOCK = []         # [von, bis in out, Längslage, Linien] je schematisch gezeichneter Meterspurgruppe
MS_PORTS = []          # Abgänge der Meterspur wie PORTS (REGELN 2.12): netz_lage.py schliesst dort eine Meterspurstrecke der Region an
MS_KNOTEN = set()      # OSM-Knoten der gezeichneten Meterspur (Weichen-Register, topologie_orte.py)
MS_COL = "#9a5b1e"; MS_LEG = False; MS_YMAX = None     # MS_YMAX: unterste Meterspur-Zeichnung (Titel darunter)
if OVR.get("meterspur") and os.path.exists(OVR["meterspur"]) and (not ARGS.bare or OVR.get("meterspur_cfg", {}).get("regional", True)):   # auch im Regionalplan (Hinweis Region NE 20.10. "Wo ist die Meterspur?")
    _msd = []; MS_LL = {}
    def _ms_port(x, y, dx, dy, kn_, ref, town, block=None):
        """Abgang der Meterspur: kn_ = OSM-Knoten vom letzten gezeichneten nach aussen; der Way am Abgang ordnet ihn der Strecke zu.
        Gibt das Kennzeichen für Pfeil und Ziel zurück (nur bare: im Regionalplan fallen sie weg, wenn die Strecke anschliesst)."""
        (la, lo), z_ = MS_LL[kn_[0]], next((MS_LL[n_] for n_ in kn_ if math.hypot((MS_LL[n_][0] - MS_LL[kn_[0]][0]) * 110540, (MS_LL[n_][1] - MS_LL[kn_[0]][1]) * 76000) > 150), MS_LL[kn_[-1]])
        _w = next((i_ for i_, _, _, nn_ in _msd if any({a_, b_} == {kn_[-1], kn_[-2]} for a_, b_ in zip(nn_, nn_[1:]))), None)
        ref = ref or next((t_.get("ref") for i_, t_, _, _ in _msd if i_ == _w), None)
        MS_PORTS.append(dict(kind="side" if dy else "edge", x=x, y=y, dx=dx, dy=dy, ref=ref, town=town, pax=True, way=_w, knoten=kn_[0], lat=la, lon=lo, ll=[la, lo],
                             bearing=math.degrees(math.atan2((z_[0] - la) * 110540, (z_[1] - lo) * 111320 * math.cos(math.radians(la)))) % 360, block=block))
        return f' data-ms-abgang="{_w}"' if ARGS.bare else ""
    _msj = json.load(open(OVR["meterspur"])); MS_WEITER = set(_msj.get("weiter", []))      # weiter: dort läuft die Strecke in den Bahndaten weiter (region_erweitern)
    for e in _msj["elements"]:
        if e.get("type") != "way" or e["tags"].get("railway") != "narrow_gauge": continue
        _msd.append((e["id"], e["tags"], [project(xy(g)) for g in e["geometry"]], e.get("nodes", [None] * len(e["geometry"]))))
        MS_LL.update(zip(_msd[-1][3], [(g["lat"], g["lon"]) for g in e["geometry"]]))
    if os.environ.get("MS_DBG"):
        for i_, t_, sd_, _ in _msd: print("MS", i_, t_.get("railway:track_ref"), [(round(a), round(b)) for a, b in sd_])
    # Nummern von Strecken- und Depotgleisen (Biel 1/2/3 vor dem Tunnel, Oensingen 623) sind keine Perrongleise (REGELN 1.20): es zählen
    # nur Nummern, die an einem Perron mit dieser Nummer liegen (25.12.2026); liegt keines dort, alle wie bisher
    if not any("bezug" in g_ for g_ in [OVR.get("meterspur_cfg", {})] + OVR.get("meterspur_cfg", {}).get("gruppen", [])):
        _nrp = set()
        for e in PLAT:
            _rp = set(re.split(r"[;,/ ]+", e["tags"].get("ref", ""))); _pp = [project(xy(g)) for g in e["geometry"]]
            for _, t_, sd_, _ in _msd:
                if t_.get("railway:track_ref") in _rp and min(abs(a_ - x_) + abs(b_ - y_) for (x_, y_) in _pp for (a_, b_) in
                        [(x1 + (x2 - x1) * f_, y1 + (y2 - y1) * f_) for (x1, y1), (x2, y2) in zip(sd_, sd_[1:]) for f_ in (0, 0.25, 0.5, 0.75, 1)]) < 15: _nrp.add(t_["railway:track_ref"])
        if _nrp: _msd = [(i_, {k_: v_ for k_, v_ in t_.items() if k_ != "railway:track_ref" or v_ in _nrp}, sd_, nn_) for i_, t_, sd_, nn_ in _msd]
    # Mehrere Meterspur-Gruppen (Solothurn 26.10.2026: RBS südlich, asm nördlich): meterspur_cfg {"gruppen": [{…, "operator": "RBS"}, …]};
    # jede Gruppe hat ihr Bezugsgleis und liegt auf ihrer Seite der Normalspur. Ohne «gruppen» wie bisher eine Gruppe.
    def _ms_netz(_msd, _ms_cfg, _oben, _y0):
        """Meterspur ohne «bezug» schematisch aus der Topologie (REGELN 2.12; T0 lose Enden D, 23.12.2026): jedes Gleis mit
        Nummer eine Ebene in der Reihenfolge, wie die Gleise liegen; Weichen in der Reihenfolge der Strecke auf den Ebenen,
        Verbindungen unter 60°; Gleisende = Prellbock; was den Bahnhof verlässt = Pfeil mit Ziel, auf der Seite, auf der
        es ihn wirklich verlässt (quer weg: 60° von der Normalspur weg, sonst gerade weiter). False: kein Gleis mit Nummer."""
        global MS_LEG, MS_YMAX
        L_ = CFG["lane_px"]; T60 = math.tan(math.radians(60)); DX = L_ / T60; GAP = 16.0
        lang = lambda q_: sum(math.dist(a_, b_) for a_, b_ in zip(q_, q_[1:]))
        ref_ = lambda t_: t_.get("railway:track_ref")
        pos_ = {n_: p_ for _, _, sd_, nn_ in _msd for n_, p_ in zip(nn_, sd_)}
        # Graph: Knoten = Weiche, Gleisende, Wechsel der Gleisnummer; dazwischen eine Kante je Gleis
        an = collections.defaultdict(list)                   # Knoten -> Teilstücke (Nummer, neben, Knotenfolge)
        gem = collections.Counter(n_ for _, _, _, nn_ in _msd for n_ in set(nn_))
        for _, t_, _, nn_ in _msd:
            i0 = 0
            for i_ in range(1, len(nn_)):
                if i_ == len(nn_) - 1 or gem[nn_[i_]] > 1:
                    st_ = (ref_(t_), t_.get("service") is not None, tuple(nn_[i0:i_ + 1])); i0 = i_
                    an[st_[2][0]].append(st_); an[st_[2][-1]].append(st_)
        kn = {n_ for n_, l_ in an.items() if len(l_) != 2 or l_[0][0] != l_[1][0] or l_[0][1] != l_[1][1]}
        K = []; weg_ = set()                                 # Kanten: [a, b, Nummer, neben, Punkte von a nach b, Knoten von a nach b]
        for n_ in sorted(kn):
            for st_ in an[n_]:
                if st_ in weg_: continue
                q_ = []; qn_ = []; c_ = n_; s2 = st_
                while True:
                    weg_.add(s2); f_ = s2[2] if s2[2][0] == c_ else s2[2][::-1]
                    qn_ += f_[1 if q_ else 0:]; q_ += [pos_[m_] for m_ in f_[1 if q_ else 0:]]; c_ = f_[-1]
                    if c_ in kn: break
                    s2 = next(x_ for x_ in an[c_] if x_ != s2)
                K.append([n_, c_, st_[0], st_[1], q_, qn_])
        # nur, was mit einem nummerierten Gleis zusammenhängt
        da = {n_ for k_ in K if k_[2] for n_ in k_[:2]}
        while True:
            neu_ = {n_ for k_ in K if k_[0] in da or k_[1] in da for n_ in k_[:2]} - da
            if not neu_: break
            da |= neu_
        K = [k_ for k_ in K if k_[0] in da and k_[1] in da and k_[0] != k_[1]]
        # Nebengleis-Anlagen (zusammenhängend, ohne Strecke und Perrongleise): kleine auszeichnen, grosse (Depot) = je Weiche
        # ein Pfeil in der wirklichen Richtung (REGELN 3.6, 1.14)
        haupt = {n_ for k_ in K if k_[2] or not k_[3] for n_ in k_[:2]}; NB = [k_ for k_ in K if k_[3] and not k_[2]]; WEG = []
        while NB:
            gr = [NB.pop()]
            while True:
                kn_ = {n_ for k_ in gr for n_ in k_[:2]} - haupt; zu = [k_ for k_ in NB if kn_ & set(k_[:2])]
                if not zu: break
                gr += zu; NB = [k_ for k_ in NB if k_ not in zu]
            cn_ = collections.Counter(n_ for k_ in gr for n_ in k_[:2])
            if sum(1 for n_, c_ in cn_.items() if c_ == 1 and n_ not in haupt) > KLEIN_ENDEN or len(gr) > KLEIN_GLEISE: WEG += gr
        K = [k_ for k_ in K if k_ not in WEG]; da = {n_ for k_ in K for n_ in k_[:2]}
        NR = [k_ for k_ in K if k_[2]]
        if not NR: return False
        MS_KNOTEN.update(da); grad = collections.Counter(n_ for k_ in K for n_ in k_[:2])
        d0 = float(np.median([p_[1] for k_ in NR for p_ in k_[4]]))
        def _ab(k_, n_):                                      # n_ = freies Ende der Kante k_, das den Bahnhof verlässt
            return grad[n_] == 1 and not k_[2] and not k_[3] and \
                (n_ in MS_WEITER or not CFG["s_min"] <= pos_[n_][0] <= CFG["s_max"] or abs(pos_[n_][1] - d0) > _ms_cfg.get("d_max", 40))
        AB = {n_: k_ for k_ in K for n_ in k_[:2] if _ab(k_, n_)}
        # Längsrichtung = Richtung der nummerierten Gleise; stehen sie quer zur Normalspur (Bern RBS), zeigt sie zum Abgang
        ex = ey = 0.0
        for k_ in NR:
            (ax, ay), (bx, by) = k_[4][0], k_[4][-1]; v_ = -1 if (bx - ax) * ex + (by - ay) * ey < 0 or (not ex and not ey and bx < ax) else 1
            ex += v_ * (bx - ax); ey += v_ * (by - ay)
        l_ = math.hypot(ex, ey) or 1.0; ex, ey = ex / l_, ey / l_
        if ex < 0: ex, ey = -ex, -ey
        if ex < 0.7 and AB:
            m_ = [float(np.mean([pos_[n_][i_] for n_ in AB]) - np.mean([p_[i_] for k_ in NR for p_ in k_[4]])) for i_ in (0, 1)]
            if (m_[0] * ex + m_[1] * ey) * m_[0] < 0: ex, ey = -ex, -ey
        U = {n_: pos_[n_][0] * ex + pos_[n_][1] * ey for n_ in da}
        quer = lambda q_: float(np.mean([-p_[0] * ey + p_[1] * ex for p_ in q_]))
        refs = sorted({k_[2] for k_ in NR}, key=lambda r_: -np.mean([quer(k_[4]) for k_ in NR if k_[2] == r_]))      # oben zuerst
        # an derselben Stelle verglichen (RG4 27.12.2026, Suhr WSB Gl. 7/8 im Bogen): das Mittel über verschieden lange Gleise sagt nicht, welches oben liegt
        _qs = {r_: sorted((a_ * ex + b_ * ey, -a_ * ey + b_ * ex) for k_ in NR if k_[2] == r_ for a_, b_ in k_[4]) for r_ in refs}
        _u0, _u1 = max(q_[0][0] for q_ in _qs.values()), min(q_[-1][0] for q_ in _qs.values())
        if _u1 - _u0 > 20:
            _gr = np.linspace(_u0, _u1, 25)
            refs.sort(key=lambda r_: -float(np.mean(np.interp(_gr, [a_ for a_, _ in _qs[r_]], [b_ for _, b_ in _qs[r_]]))))
        y0_ = _y0 - (L_ * (len(refs) - 1) if _oben else 0); YE = lambda e_: y0_ + L_ * e_
        eb = {r_: i_ for i_, r_ in enumerate(refs)}
        PFW = {}                                              # Weiche -> (Richtung längs, quer) in die weggelassene Anlage
        for k_ in WEG:
            for n_, q_ in ((k_[0], k_[4]), (k_[1], k_[4][::-1])):
                if n_ in da:
                    z_ = next((p_ for p_ in q_ if math.dist(p_, q_[0]) >= 25), q_[-1])
                    st_ = [k2[4] if k2[0] == n_ else k2[4][::-1] for k2 in K if n_ in k2[:2] and (k2[2] or not k2[3])]
                    dv = lambda w_: math.atan2(-w_[0] * ey + w_[1] * ex, w_[0] * ex + w_[1] * ey)
                    a_ = (z_[0] - q_[0][0], z_[1] - q_[0][1]); lr = 1 if a_[0] * ex + a_[1] * ey > 0 else -1
                    gl = [w_ for w_ in ((next((p_ for p_ in g_ if math.dist(p_, g_[0]) >= 25), g_[-1])[0] - g_[0][0],
                                         next((p_ for p_ in g_ if math.dist(p_, g_[0]) >= 25), g_[-1])[1] - g_[0][1]) for g_ in st_)
                          if (w_[0] * ex + w_[1] * ey) * lr > 0]
                    dw = math.sin(dv(a_) - dv(gl[0])) if gl else math.sin(dv(a_))
                    PFW[n_] = (lr, -1 if dw * lr > 0 else 1)       # quer: -1 oben, 1 unten
        if any(v_[1] == (1 if _oben else -1) for v_ in PFW.values()): y0_ += (-1.6 if _oben else 1.6) * L_      # Platz für die Pfeile zur Normalspur hin
        # Perrons (OSM) am Gleis; ihre Länge bestimmt das gerade Stück in der Mitte
        PF = []; PM = []
        for e in PLAT:
            pp_ = [project(xy(g)) for g in e["geometry"]]
            pu = [a_ * ex + b_ * ey for a_, b_ in pp_]; mq = quer(pp_); mu = float(np.mean(pu)); nah = []
            for r_ in refs:
                qs = sorted((a_ * ex + b_ * ey, -a_ * ey + b_ * ex) for k_ in NR if k_[2] == r_ for a_, b_ in k_[4])
                dq = mq - float(np.interp(mu, [a_ for a_, _ in qs], [b_ for _, b_ in qs]))
                if abs(dq) < 12 and qs[0][0] - 30 <= mu <= qs[-1][0] + 30: nah.append((abs(dq), eb[r_], dq))
            if nah: PM.append(mu)
            # steht im Meterspurbild, nicht nochmals an der Normalspur; nennt der Perron auch ein Gleis der Normalspur (Suhr
            # «5;6;7», gemeinsamer Perron SBB/WSB), steht er an beiden (REGELN 2.12, RG4 27.12.2026)
            if nah and not set(filter(None, re.split(r"[;,/ ]+", e["tags"].get("ref", "")))) & {w["tags"].get("railway:track_ref") for w in ways.values()}:
                PLAT_FREMD.add(e["id"])
            if nah: PF.append(([(i_, dq) for _, i_, dq in sorted(nah)[:2]], min(CFG.get("perron_px", 110) or 110, max(pu) - min(pu))))
        HP = max([w_ for _, w_ in PF] + [40.0]) / 2 + 8; um = float(np.mean(PM or [(U[k_[0]] + U[k_[1]]) / 2 for k_ in NR]))
        xm = X(min(max(float(np.mean([p_[0] for k_ in NR for p_ in (k_[4][0], k_[4][-1])])), CFG["s_min"]), CFG["s_max"]))
        # Abgang quer (Sehne über 150/225/300 m mehr als 30° zur Achse der Normalspur, REGELN 2.6/2.15) oder gerade weiter
        def _quer_weg(n_):
            k_ = AB[n_]; q_ = k_[4] if k_[1] == n_ else k_[4][::-1]
            Z_ = [next((p_ for p_ in q_ if math.dist(p_, q_[0]) >= m_), q_[-1]) for m_ in (150, 225, 300)]
            return any(abs(z_[1] - q_[0][1]) > abs(z_[0] - q_[0][0]) * math.tan(math.radians(30)) for z_ in Z_)
        dick, duenn, pfeile, txt, prell = [], [], [], [], []
        mitte = (len(refs) - 1) / 2
        # Bahnhofkopf (links -1, rechts 1) je Knoten und Weglänge nach aussen, vom Ende der nummerierten Gleise her
        SG = {n_: (1 if U[n_] > um else -1) for k_ in NR for n_ in k_[:2]}
        for k_ in NR:                                         # Stumpengleis am Perron: läuft am Perron vorbei, Prellbock dahinter (Niederbipp Gl. 12)
            for a_, b_ in (k_[:2], k_[1::-1]):
                if grad[b_] == 1 and grad[a_] > 1 and SG[a_] == SG[b_]: SG[b_] = -SG[a_]
        D = {n_: abs(U[n_] - um) for n_ in SG}
        for _ in da:
            for k_ in K:
                if k_[2]: continue
                for a_, b_ in (k_[:2], k_[1::-1]):
                    if a_ in D and D[a_] + lang(k_[4]) < D.get(b_, 1e9) - 0.01 and SG.get(b_, SG[a_]) == SG[a_]:
                        D[b_] = D[a_] + lang(k_[4]); SG[b_] = SG[a_]
        for sg_ in (-1, 1):                                   # linker und rechter Bahnhofkopf, je von den Perrons nach aussen
            Kn = [n_ for n_ in da if SG.get(n_) == sg_]
            Kn = sorted((n_ for n_ in Kn if n_ in D), key=lambda n_: (D[n_], str(n_)))
            rang = {n_: i_ for i_, n_ in enumerate(Kn)}
            inn = {n_: [k_ for k_ in K if n_ in k_[:2] and rang.get(k_[0] if k_[1] == n_ else k_[1], -1 if k_[2] else 1e9) < rang[n_]] for n_ in Kn}
            aus = {n_: [k_ for k_ in K if n_ in k_[:2] and k_ not in inn[n_]] for n_ in Kn}
            gegen = lambda k_, n_: k_[0] if k_[1] == n_ else k_[1]
            quer_ = any(n_ in AB and _quer_weg(n_) for n_ in Kn)
            LA = {}; FORT = {}; FORT_IN = {}                                # Ebene je Knoten; Kante, die auf der Ebene des inneren Knotens weiterläuft
            for n_ in Kn:
                w_ = []
                for i_, k_ in enumerate(inn[n_]):
                    a_ = gegen(k_, n_)
                    if a_ in LA and k_[2] is None:
                        if a_ in FORT or k_[3] and any(not x_[3] or x_[2] for x_ in aus[a_]): continue      # Strecke und Perrongleis gehen gerade weiter
                        e_ = LA[a_]; frei = len([x_ for x_ in aus[a_] if x_ is not FORT.get(a_)])
                    elif k_[2] and a_ in LA and len(aus[a_]) == 1: e_, frei = LA[a_], 1      # hinter der Einmündung bleibt das eine Gleis auf seiner Ebene (Suhr WSB)
                    elif k_[2]: e_, frei = eb[k_[2]], 1
                    else: continue
                    w_.append((frei, (-e_ if not _oben else e_) if quer_ else abs(e_ - mitte), i_, e_, a_, k_))
                if w_:
                    _, _, _, LA[n_], a_, k_ = min(w_, key=lambda t_: t_[:3])
                    if a_ in LA: FORT[a_] = k_
                    FORT_IN[n_] = k_
                elif n_ in AB: LA[n_] = LA[gegen(inn[n_][0], n_)]
                elif inn[n_]:                                 # abzweigendes Nebengleis: eigene Ebene aussen, auf seiner Seite
                    q_ = inn[n_][0]; m_ = gegen(q_, n_); z_ = quer([pos_[n_]]); g_ = [k_ for k_ in aus[m_] if k_ is not q_]
                    f_ = max((k_[4] for k_ in g_), key=lang, default=None); o_ = quer([pos_[m_]])
                    if f_: f_ = f_ if math.dist(f_[0], pos_[m_]) < math.dist(f_[-1], pos_[m_]) else f_[::-1]; o_ = quer([min(f_, key=lambda p_: abs((p_[0] - pos_[n_][0]) * ex + (p_[1] - pos_[n_][1]) * ey))])
                    be = [0, len(refs) - 1] + list(LA.values())
                    ob = LA[m_] < 0 or LA[m_] <= len(refs) - 1 and z_ > o_      # zweigt es von einem Aussengleis ab, weiter nach aussen
                    LA[n_] = min(be) - CFG["side_lane_factor"] if ob else max(be) + CFG["side_lane_factor"]
                else: LA[n_] = 0
            # Längslage: Mindestabstände auf der Ebene; Spurwechsel genau unter 60°
            x_ = {}
            for _ in range(60):
                alt_ = dict(x_); last = {}; lk = {}
                for n_ in Kn:
                    if n_ in AB: continue
                    e_ = LA[n_]; v_ = max(x_.get(n_, 0), last.get(e_, HP) + ((44.0 if n_ in PFW or lk.get(e_) in PFW else GAP) if e_ in last else 0))
                    for k_ in inn[n_]:
                        a_ = gegen(k_, n_); g_ = eb[k_[2]] if k_[2] and a_ not in LA else LA.get(a_)
                        if g_ is None: continue
                        dl = abs(g_ - e_) * DX
                        v_ = max(v_, (x_[a_] if a_ in x_ else HP + 4) + (dl if dl else GAP if a_ in x_ else 0))
                        if dl and a_ in x_ and a_ in FORT and FORT[a_] is not k_ and grad[n_] > 1: x_[a_] = max(x_[a_], v_ - dl)
                    if grad[n_] == 1 and n_ not in AB and inn[n_] and gegen(inn[n_][0], n_) in LA: v_ = max(v_, x_[gegen(inn[n_][0], n_)] + 60)
                    x_[n_] = v_; last[e_] = v_; lk[e_] = n_
                if x_ == alt_: break
            xr = lambda v_: xm + sg_ * v_
            ende = max([HP] + list(x_.values()))
            LI = []                                           # Linien vom inneren zum äusseren Knoten: [innen, aussen, Kante, Punkte]
            for n_ in Kn:
                for k_ in inn[n_]:
                    a_ = gegen(k_, n_); g_ = eb[k_[2]] if k_[2] and a_ not in LA else LA.get(a_)
                    if g_ is None or n_ in AB: continue
                    if a_ not in LA: a_ = None
                    xa = x_[a_] if a_ else 0.0; dl = abs(g_ - LA[n_]) * DX; q_ = [(xa, YE(g_))]
                    if dl and grad[n_] == 1 and a_ in FORT and FORT[a_] is not k_: q_.append((xa + dl, YE(LA[n_])))      # Stumpen zweigt an der Weiche ab
                    elif dl and x_[n_] - dl > xa + 1: q_.append((x_[n_] - dl, YE(g_)))
                    LI.append([a_, n_, k_, q_ + [(x_[n_], YE(LA[n_]))]])
                if grad[n_] == 1 and n_ not in AB: prell.append((xr(x_[n_]), YE(LA[n_]), not all(k_[3] for k_ in inn[n_])))
            ab_ = sorted((n_ for n_ in Kn if n_ in AB), key=lambda n_: LA[n_], reverse=not _oben); zi = _ms_cfg.get("ziel", ""); zi = str(zi.get("links" if sg_ < 0 else "rechts", "") if isinstance(zi, dict) else zi).split("|"); s_ = -1 if _oben else 1
            for j_, n_ in enumerate(ab_):                     # Abgänge: parallel, Pfeil, Ziel
                a_ = gegen(AB[n_], n_); xa, ya = x_.get(a_, 0.0), YE(LA[n_])
                if quer_:
                    Lr = L_ * _ms_cfg.get("ausfahrt_len", 1.6); xk = max([xa, HP] + [x_[m_] + 20 + abs(LA[m_] - LA[n_]) * -DX for m_ in x_ if (LA[m_] - LA[n_]) * s_ > 0]) + j_ * DX
                    q_ = [(xa, ya), (xk, ya), (xk + Lr / T60, ya + s_ * Lr)] if xk > xa + 1 else [(xa, ya), (xa + Lr / T60, ya + s_ * Lr)]
                else: q_ = [(xa, ya), (ende + 40, ya)]
                (xp, yp), (xq, yq) = q_[-2:]; l_ = math.hypot(xq - xp, yq - yp); ux, uy = sg_ * (xq - xp) / l_, (yq - yp) / l_
                LI.append([a_, n_, AB[n_], q_]); x2 = xr(xq)
                _kz = _ms_port(x2, yq, sg_, s_ if quer_ else 0, AB[n_][5] if AB[n_][1] == n_ else AB[n_][5][::-1], None, "|".join(zi), len(_MS_BLOCK))
                pfeile.append(f'<path d="M{x2 + ux * 9:.1f},{yq + uy * 9:.1f}L{x2 - uy * 4:.1f},{yq + ux * 4:.1f}L{x2 + uy * 4:.1f},{yq - ux * 4:.1f}Z" fill="{MS_COL}" stroke="none"{_kz}/>')
                if j_ == len(ab_) - 1:
                    yt = yq + (22 if s_ > 0 else -8) if quer_ else float(np.mean([YE(LA[m_]) for m_ in ab_])) + 7 - 12 * (len(zi) - 1)
                    for i_, z_ in enumerate(zi):
                        if z_: txt.append(f'<text x="{x2 + sg_ * 16:.1f}" y="{yt + 24 * i_:.1f}" font-size="20" text-anchor="{"start" if sg_ > 0 else "end"}" fill="{MS_COL}"{_kz}>{z_}</text>')
            # an der Weiche läuft jede Linie 5 px auf dem Gegengleis weiter: ausgerundet wie in der Normalspur (REGELN 2.4)
            def _ri(p_, q_): l_ = math.dist(p_, q_) or 1.0; return ((q_[0] - p_[0]) / l_, (q_[1] - p_[1]) / l_)
            for n_ in Kn:                                     # Pfeil in die weggelassene Anlage
                if n_ not in PFW or n_ not in x_: continue
                lr, sq = PFW[n_]; xa, ya = xr(x_[n_] + (7 if PFW[n_][0] == sg_ and len(inn[n_]) > 1 else 0)), YE(LA[n_]); h_ = 0.75 * L_; xq, yq = xa + lr * h_ / T60, ya + sq * h_
                ux, uy = lr * 0.5, sq * math.sqrt(3) / 2; st_ = next((l_[3][-1:] + l_[3][-2:-1] for l_ in LI if l_[1] == n_ and l_[2] is FORT_IN.get(n_)), None) if lr == sg_ else \
                    next((l_[3][:2] for l_ in sorted(LI, key=lambda l_: l_[2] is not FORT.get(n_)) if l_[0] == n_), None)
                r_ = _ri(*st_) if st_ else (-lr * sg_, 0.0)
                w_ = 5.0          # Ansatz auf dem Gleis davor, nicht weiter zurück als dieses auf der Ebene liegt (kein Knubbel, Yverdon Gl. 13)
                if abs(r_[1]) < 0.01:
                    vor_ = [abs(l_[3][-1][0] - l_[3][-2][0]) if abs(l_[3][-1][1] - l_[3][-2][1]) < 0.1 else 0.0 for l_ in LI if l_[1] == n_] if lr == sg_ else \
                           [abs(l_[3][1][0] - l_[3][0][0]) if abs(l_[3][1][1] - l_[3][0][1]) < 0.1 else 0.0 for l_ in LI if l_[0] == n_]
                    if vor_: w_ = min(5.0, max(vor_))
                duenn.append([(xa + sg_ * w_ * r_[0], ya + w_ * r_[1]), (xa, ya), (xq, yq)])
                pfeile.append(f'<path d="M{xq + ux * 7:.1f},{yq + uy * 7:.1f}L{xq - uy * 3:.1f},{yq + ux * 3:.1f}L{xq + uy * 3:.1f},{yq - ux * 3:.1f}Z" fill="{MS_COL}" stroke="none"/>')
            for a_, n_, k_, q_ in LI:
                q2 = list(q_)
                nx = [l_ for l_ in LI if l_[0] == n_]; vor = [l_ for l_ in LI if a_ and l_[1] == a_]
                if not k_[3]: nx, vor = ([l_ for l_ in w_ if not l_[2][3]] or w_ for w_ in (nx, vor))      # dickes Gleis läuft auf dem dicken weiter, kein Knubbel (2.4)
                nx = next((l_ for l_ in nx if l_[2] is FORT.get(n_)), nx[0] if nx else None); hv = FORT_IN.get(a_)
                vor = next((l_ for l_ in vor if l_[2] is hv), vor[0] if vor else None)
                if nx: r_ = _ri(*nx[3][:2]); w_ = min(5.0, math.dist(*nx[3][:2])); q2.append((q_[-1][0] + w_ * r_[0], q_[-1][1] + w_ * r_[1]))
                if vor: r_ = _ri(*vor[3][-2:]); w_ = min(5.0, math.dist(*vor[3][-2:])); q2.insert(0, (q_[0][0] - w_ * r_[0], q_[0][1] - w_ * r_[1]))
                (duenn if k_[3] else dick).append([(xr(a), b) for a, b in q2])
        MS_LEG = True; _MS_BLOCK.append([len(out), None, float(np.mean([p_[0] for k_ in NR for p_ in k_[4]])), d0, dick + duenn])
        MS_YMAX = max([MS_YMAX or -1e9] + [p_[1] for q_ in dick + duenn for p_ in q_] + [float(v) + 8 for t_ in txt for v in re.findall(r' y="(-?[\d.]+)"', t_)])
        if duenn: out.append(f'<path d="{" ".join(_rund(q_, 6.0) for q_ in duenn)}" stroke="{MS_COL}" stroke-width="1.6"/>')
        out.append(f'<path d="{" ".join(_rund(q_, 6.0) for q_ in dick)}" stroke="{MS_COL}" stroke-width="3.6"/>'); out.extend(pfeile)
        for a_, b_, h_ in prell: out.append(f'<circle cx="{a_:.1f}" cy="{b_:.1f}" r="{4.5 if h_ else 3.2}" fill="{MS_COL}" stroke="none"/>')
        for nah, w_ in PF:
            yb_ = np.mean([YE(i_) for i_, _ in nah]) if len(nah) > 1 else YE(nah[0][0]) + (-11 if nah[0][1] > 0 else 11)
            txt.insert(0, f'<rect x="{xm - w_ / 2:.1f}" y="{yb_ - 4:.1f}" width="{w_:.1f}" height="8" rx="1.5" fill="{MS_COL}"/>')
            MS_YMAX = max(MS_YMAX, float(yb_) + 8)
        for r_ in refs:
            txt.append(f'<rect x="{xm - 13:.1f}" y="{YE(eb[r_]) - 8:.1f}" width="26" height="16" fill="#fff" stroke="none"/>'
                       f'<text x="{xm:.1f}" y="{YE(eb[r_]) + 6.5:.1f}" font-size="19" text-anchor="middle" fill="{MS_COL}">{r_}</text>')
        out.append('</g>'); out.extend(txt); out.append('<g fill="none" stroke-linecap="round" stroke-linejoin="round">')
        _MS_BLOCK[-1][1] = len(out)
        return True

    def _ms_gruppe(_msd, _ms_cfg):
        global MS_LEG
        _lmin = min(c["lane"] for c in C); _lmax = max(c["lane"] for c in C)
        # Bezugsgleis (track_ref, z. B. 11) wird waagrecht eine Ebene ausserhalb der Normalspur gezeichnet,
        # alles andere relativ dazu, quer gestaucht (m_pro_lane), durch die Normalspur hindurch begrenzt
        _ref = [sd_ for i_, t_, sd_, _ in _msd if (t_.get("railway:track_ref") == str(_ms_cfg["bezug"]) if _ms_cfg.get("bezug") else t_.get("railway:track_ref"))]
        _ref = sorted(p_ for r_ in _ref for p_ in r_)
        _rs = np.array([p_[0] for p_ in _ref]) if _ref else np.array([0.0]); _rd = np.array([p_[1] for p_ in _ref]) if _ref else np.array([0.0])
        _oben = (np.median(_rd) > 0)
        _y0 = Y(_lmax) - CFG["lane_px"] * _ms_cfg.get("abstand_lanes", 1.0) if _oben else Y(_lmin) + CFG["lane_px"] * _ms_cfg.get("abstand_lanes", 1.0)
        if not _ms_cfg.get("bezug") and _ms_netz(_msd, _ms_cfg, _oben, _y0): return
        def _ms_y(s_, d_):
            q_ = (d_ - float(np.interp(s_, _rs, _rd))) * (1 if _oben else -1) / _ms_cfg.get("m_pro_lane", 10.0)
            q_ = max(q_, -_ms_cfg.get("max_innen", 0.6))
            return _y0 - q_ * CFG["lane_px"] * (1 if _oben else -1)     # unten: weiter weg = weiter nach unten (Solothurn RBS 26.10.)
        def _ms_ok(s_, d_): return abs(d_ - float(np.interp(s_, _rs, _rd))) <= _ms_cfg.get("d_max", 40)   # Regel E8 (20.10.): Meterspur bis ~40 m neben der Normalspur
        def _dp(pts, eps=1.5):            # Douglas-Peucker: Messrauschen weg, Knicke bleiben
            if len(pts) < 3: return pts
            (ax, ay), (bx, by) = pts[0], pts[-1]; L = math.hypot(bx - ax, by - ay) or 1e-9
            dd = [abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / L for x, y in pts[1:-1]]
            i = int(np.argmax(dd)) + 1
            return _dp(pts[:i + 1], eps)[:-1] + _dp(pts[i:], eps) if dd[i - 1] > eps else [pts[0], pts[-1]]
        _mp = {True: [], False: []}; _aus = _ms_cfg.get("ausfahrt_lanes", 0.8); MS_TXT = []
        # REGELN 0.1 / K0 (19.11.2026, Hinweis Ins 1470): am gemeinsamen Knoten mit der Normalspur setzt die Meterspur genau am
        # Ende des gezeichneten Normalspurgleises an (Ins: Rollbock-Schräge endete 2,5 px neben dem Meterspuranfang, im
        # Regionalplan sichtbar unverbunden). Fang: Endpunkt einer gezeichneten Linie auf gleicher Höhe, ≤ halbe Ebene entfernt.
        _ms_enden = [p_ for pts_ in ZEICHNEN_LINIEN for p_ in (pts_[0], pts_[-1])]
        for k_ in (True, False):
            for d_ in svg_paths[k_]:
                for m_ in re.finditer(r"M(-?[\d.]+),(-?[\d.]+)((?:[LHQ ]\s*-?[\d.]+(?:,-?[\d.]+)?)*)", d_):
                    _ms_enden.append((float(m_[1]), float(m_[2])))
                    _nz = re.findall(r"(-?[\d.]+),(-?[\d.]+)", m_[3])
                    if _nz and m_[3].strip()[:1] in "LQ ": _ms_enden.append((float(_nz[-1][0]), float(_nz[-1][1])))
        def _ms_fang(p_):
            if not CFG.get("ms_anschluss_fang", True) or not _ms_enden: return p_
            c_ = [(math.hypot(e_[0] - p_[0], e_[1] - p_[1]), e_) for e_ in _ms_enden if abs(e_[1] - p_[1]) < 1.0]
            c_ = [c for c in c_ if c[0] <= 0.5 * CFG["lane_px"]]
            return min(c_)[1] if c_ else p_
        for i_, t_, sd_, nn_ in _msd:
            q_ = []; raus = None; ri_ = 0
            for mi_, ((s_, d_), mn_) in enumerate(zip(sd_, nn_)):
                if mn_ in home and mn_ in SD:      # gemeinsamer Knoten mit der Normalspur (Rollbockanlage Ins): dort anschliessen
                    q_.append(_ms_fang((xpos(mn_, SD[mn_][0]), ypos(mn_)))); continue
                if not (CFG["s_min"] - 1 <= s_ <= CFG["s_max"] + 1) or not _ms_ok(s_, d_):
                    if q_: break
                    continue
                y_ = _ms_y(s_, d_)
                if abs(y_ - _y0) > _aus * CFG["lane_px"] and (_y0 - y_) * (1 if _oben else -1) > 0:   # Strecke verlässt den Bahnhof quer: schematischer Abgang
                    if q_: raus, ri_ = q_[-1], mi_ - 1
                    if q_: break
                    continue
                q_.append((X(s_), y_)); MS_KNOTEN.add(mn_)
            # Rollbockanlage (Ins, Hinweis 14.10.): vom gemeinsamen Knoten in derselben 60°-Schrägen weiter bis auf die Meterspurebene
            if _ms_cfg.get("rollbock_diag") and q_ and nn_ and nn_[0] in home:
                mx_, my_ = q_[0]; tx_ = mx_ + abs(my_ - _y0) / math.tan(math.radians(60))
                q_ = [q_[0], (tx_, _y0)] + [p_ for p_ in q_[1:] if p_[0] > tx_ + 2]
            if os.environ.get("MS_DBG"): print("MSQ", i_, [(round(a), round(b)) for a, b in q_][:6], raus)
            q_ = _dp(q_)
            hpt = t_.get("service") is None
            if raus is not None and len(q_) >= 1:
                dx_ = 1 if len(q_) < 2 or q_[-1][0] >= q_[-2][0] else -1
                # Hinweis Ins 25.10. («fast 90 Grad und dann wieder schräg»): Abgang ab dem letzten Punkt auf der
                # Meterspurebene gerade unter 60° (W2), ohne das steile Zwischenstück, wo das Gleis die Ebene verlässt
                _qe = [p_ for p_ in q_ if abs(p_[1] - _y0) < 1.5]
                if _qe and _ms_cfg.get("abgang_60", True): q_ = q_[:q_.index(_qe[-1]) + 1]
                Lr = CFG["lane_px"] * _ms_cfg.get("ausfahrt_len", 1.2)
                _c, _s = (0.5, math.sqrt(3) / 2) if _ms_cfg.get("abgang_60", True) else (1 / math.sqrt(2), 1 / math.sqrt(2))
                x2, y2 = q_[-1][0] + dx_ * Lr * _c / _s, q_[-1][1] - (1 if _oben else -1) * Lr
                q_.append((x2, y2))
                ux, uy = dx_ * _c, -(1 if _oben else -1) * _s
                _kz = _ms_port(x2, y2, dx_, -1 if _oben else 1, nn_[ri_:], t_.get("ref"), _ms_cfg.get("ziel"))
                out.append(f'<path d="M{x2 + ux * 9:.1f},{y2 + uy * 9:.1f}L{x2 - uy * 4:.1f},{y2 + ux * 4:.1f}L{x2 + uy * 4:.1f},{y2 - ux * 4:.1f}Z" fill="{MS_COL}" stroke="none"{_kz}/>')
                if _ms_cfg.get("ziel"):
                    for k_, z_ in enumerate(_ms_cfg["ziel"].split("|")):
                        MS_TXT.append(f'<text x="{x2 + dx_ * 14:.1f}" y="{y2 - (8 if _oben else -22) + 24 * k_ - (24 * (len(_ms_cfg["ziel"].split("|")) - 1) if _oben else 0):.1f}" font-size="20" text-anchor="{"start" if dx_ > 0 else "end"}" fill="{MS_COL}"{_kz}>{z_}</text>')
            if len(q_) >= 2: _mp[hpt].append(_rund(q_, 6.0))
        if _mp[True] or _mp[False]:
            MS_LEG = True
            if _mp[False]: out.append(f'<path d="{" ".join(_mp[False])}" stroke="{MS_COL}" stroke-width="1.6"/>')
            if _mp[True]: out.append(f'<path d="{" ".join(_mp[True])}" stroke="{MS_COL}" stroke-width="3.6"/>')
        # Perron am Bezugsgleis (OSM-Perron, der höchstens 30 m neben dem Meterspurgleis liegt; Ins Gleis 11)
        if _ref and _ms_cfg.get("perron", True):
            for e in PLAT:
                pp_ = [project(xy(g)) for g in e["geometry"]]
                dd_ = [d_ - float(np.interp(s_, _rs, _rd)) for s_, d_ in pp_]
                a_, b_ = max(min(p_[0] for p_ in pp_), _rs.min()), min(max(p_[0] for p_ in pp_), _rs.max())
                if b_ - a_ < 20 or abs(np.mean(dd_)) > 30: continue
                yb_ = _y0 + (11 if (np.mean(dd_) < 0) == _oben else -11)
                MS_TXT.insert(0, f'<rect x="{X(a_):.1f}" y="{yb_ - 4:.1f}" width="{X(b_) - X(a_):.1f}" height="8" rx="1.5" fill="{MS_COL}"/>')      # Meterspur-Perron braun (Hinweis Region NE 22.10.)
                _MS_PERRON_X = (X(a_) + X(b_)) / 2          # Gleisnummer in die Perronmitte (B14, Hinweis Ins 26.10.)
        # Gleisnummer des Bezugsgleises
        if _ref and _ms_cfg.get("bezug"):
            _xm = X(float(np.median(_rs)))
            if "_MS_PERRON_X" in dir() and CFG.get("perron_px", 110): _xm = _MS_PERRON_X
            MS_TXT.append(f'<rect x="{_xm - 13:.1f}" y="{_y0 - 8:.1f}" width="26" height="16" fill="#fff" stroke="none"/>'
                          f'<text x="{_xm:.1f}" y="{_y0 + 6.5:.1f}" font-size="19" text-anchor="middle" fill="{MS_COL}">{_ms_cfg["bezug"]}</text>')
        out.append('</g>'); out.extend(MS_TXT); out.append('<g fill="none" stroke-linecap="round" stroke-linejoin="round">')

    _msc = OVR.get("meterspur_cfg", {}); _msd_alle = _msd
    for _g in (_msc.get("gruppen") or [_msc]):
        _gc = {k_: v_ for k_, v_ in _msc.items() if k_ != "gruppen"}; _gc.update(_g)
        _sel = [m_ for m_ in _msd_alle if ("operator" not in _g or m_[1].get("operator") == _g["operator"])
                and ("ways" not in _g or m_[0] in _g["ways"])]
        if _sel: _ms_gruppe(_sel, _gc)
out.append('</g>')
# Perrons laut Override: zwischen zwei Gleisen oder aussen an einem Gleis
def ref_span(r):
    ss_ = [x for sg in segs if sg["ref"] == r for x in (sg["s0"], sg["s1"])]
    if CFG.get("perron_nur_gerade"):       # Perron nur, wo das Gleis gerade auf seiner Ebene liegt (Neuchâtel 6/7, 19.10.)
        _g = [x for sg in segs if sg["ref"] == r and sg["flat"] and sg["id"] in seglane
              and all(abs(ypos(n_) - Y(seglane[sg["id"]])) < 0.5 for n_ in (sg["nodes"][0], sg["nodes"][-1])) for x in (sg["s0"], sg["s1"])]
        if _g: ss_ = _g
    if not ss_: return None
    lanes_ = [seglane[sg["id"]] for sg in segs if sg["ref"] == r and sg["id"] in seglane]
    return min(ss_), max(ss_), (max(set(lanes_), key=lanes_.count) if lanes_ else None)
_PER = []
# Override «platforms_plus» (K0d 24.11.2026): wie «platforms», aber zusätzlich zu den OSM-Perrons (Perron fehlt in OSM, HB SZU)
for pl in OVR.get("platforms", []) + OVR.get("platforms_plus", []):
    if "between" in pl:
        A_, B_ = ref_span(pl["between"][0]), ref_span(pl["between"][1])
        if not (A_ and B_) or A_[2] is None or B_[2] is None: continue
        a_, b_ = max(A_[0], B_[0]), min(A_[1], B_[1]); yb = (Y(A_[2]) + Y(B_[2])) / 2
        lo_, hi_ = sorted((A_[2], B_[2]))
        blocked = sorted((c["s0"] - 10, c["s1"] + 10) for c in C if lo_ < c["lane"] < hi_ and c["s1"] > a_ and c["s0"] < b_)
        free, cur = [], a_
        for u, v in blocked:
            if u > cur: free.append((cur, min(u, b_)))
            cur = max(cur, v)
        if cur < b_: free.append((cur, b_))
        if not free: continue
        a_, b_ = max(free, key=lambda f: f[1] - f[0])
        if "s" in pl: a_, b_ = max(a_, pl["s"][0]), min(b_, pl["s"][1])
    else:
        A_ = ref_span(pl["outer"])
        if not A_ or A_[2] is None: continue
        a_, b_ = A_[0], A_[1]
        if "s" in pl: a_, b_ = max(a_, pl["s"][0]), min(b_, pl["s"][1])
        others = [c["lane"] for c in C if c["s0"] < (a_ + b_) / 2 < c["s1"] and c["lane"] != A_[2]]
        below = not any(l < A_[2] for l in others) if pl.get("side") is None else pl["side"] == "below"
        yb = Y(A_[2]) + (11 if below else -11)
    m_ = 0.12 * (b_ - a_); a_, b_ = a_ + m_, b_ - m_
    _PER.append([a_, b_, yb])
# Override "perron_einheitlich" (Olten 14.10.: "Perrons alle etwa gleich lang"): gemeinsame Mitte und Länge, soweit Platz
_PE = OVR.get("perron_einheitlich")
if isinstance(_PE, dict) and _PER:      # {"mitte_px", "laenge_px"}: alle Perrons gleich lang an derselben Stelle (Olten 15.10.)
    _Xs = lambda px_: Xm_inv(px_ - CFG["margin_x"] + Xm(s_lo))
    for p_ in _PER: p_[0], p_[1] = _Xs(_PE["mitte_px"] - _PE["laenge_px"] / 2), _Xs(_PE["mitte_px"] + _PE["laenge_px"] / 2)
elif _PE and _PER:
    _L = float(np.median([b - a for a, b, _ in _PER])); _M = float(np.median([(a + b) / 2 for a, b, _ in _PER]))
    for p_ in _PER:
        lo_, hi_ = p_[0], p_[1]; L_ = min(_L, hi_ - lo_)
        c_ = min(max(_M, lo_ + L_ / 2), hi_ - L_ / 2); p_[0], p_[1] = c_ - L_ / 2, c_ + L_ / 2
# B14 (D. Eckenstein 25.10.2026: «für alle Pläne»): Perron höchstens 110 px lang um die eigene Mitte; kürzer, wenn der freie
# Abschnitt kürzer ist (nie über Weichen). Override «perron_einheitlich» / «perrons_px» gehen vor; cfg «perron_px» 0 = alt.
_PPX = CFG.get("perron_px", 110)
PERRON_GRENZE = {}      # (x, y des Balkens) -> Abschnitt in px, in dem er verschoben werden darf (Gleise am Perron)
PERRON_REQ = []         # Mindestbreite des Gleises am Perron für die Standardlänge (REGELN 1.18): (s0, s1, px, Gewicht)
PERRON_PX = []          # gezeichnete Perrons in Pixeln (x0, x1, y) für die Gleisnummern
for a_, b_, yb in _PER:
    x0_, x1_ = X(a_), X(b_)
    if _PPX and not _PE and x1_ - x0_ > _PPX: _m = (x0_ + x1_) / 2; x0_, x1_ = _m - _PPX / 2, _m + _PPX / 2
    PERRON_PX.append((x0_, x1_, yb))
    out.append(f'<rect x="{x0_:.1f}" y="{yb - 4:.1f}" width="{x1_ - x0_:.1f}" height="8" rx="1.5" fill="{green}"/>')
# Override "perrons_px" [[x0, x1, y], ...]: Perrons in Pixeln, für von Hand gezeichnete Pläne (Chambrelien 15.10.)
for x0_, x1_, y_ in OVR.get("perrons_px", []):
    x0_, x1_ = PXW(x0_), PXW(x1_)        # REGELN 4.11 (V4)
    PERRON_PX.append((x0_, x1_, y_))
    out.append(f'<rect x="{x0_:.1f}" y="{y_ - 4:.1f}" width="{x1_ - x0_:.1f}" height="8" rx="1.5" fill="{green}"/>')
# Override "nummern_px" [[text, x, y], ...]: Gleisnummern in Pixeln (Chambrelien 15.10.)
for t_, x_, y_ in OVR.get("nummern_px", []):
    x_ = PXW(x_)                         # REGELN 4.11 (V4)
    out.append(f'<rect x="{x_ - 13:.1f}" y="{y_ - 8:.1f}" width="26" height="16" fill="#fff" stroke="none"/>'
               f'<text x="{x_:.1f}" y="{y_ + 6.5:.1f}" font-size="19" text-anchor="middle" fill="{green}">{t_}</text>')
# Perrons aus OSM: Balken zwischen den beiden Gleisen, an denen der Perron real liegt
_PDIAG = []             # Schrägen (s0, s1, d0, d1, Ebenen und Anfang/Ende ihres zusammenhängenden Schrägenzugs) für die Perronlage
_kl, _clan = collections.defaultdict(set), {c["lane"] for c in C}
_sdg = [sg for sg in segs if not sg["flat"] and sg["nodes"][0] in SD and sg["nodes"][-1] in SD]
for sg in segs:
    if sg["flat"] and seglane.get(sg["id"]) in _clan:
        for n_ in (sg["nodes"][0], sg["nodes"][-1]): _kl[n_].add(seglane[sg["id"]])
_zug = {}
for sg in _sdg:
    a_, b_ = (_zug.setdefault(n_, {n_}) for n_ in (sg["nodes"][0], sg["nodes"][-1]))
    if a_ is not b_:
        a_ |= b_
        for n_ in b_: _zug[n_] = a_
for sg in _sdg:
    (sa_, da_), (sb_, db_) = sorted((SD[sg["nodes"][0]][:2], SD[sg["nodes"][-1]][:2]))
    _zn = _zug[sg["nodes"][0]]
    _PDIAG.append((sa_, sb_, da_, db_, set().union(*(_kl[n_] for n_ in _zn)), min(SD[n_][0] for n_ in _zn), max(SD[n_][0] for n_ in _zn)))
for e in ([] if OVR.get("platforms") is not None else PLAT):
    if e["id"] in PLAT_FREMD: continue
    pts = [project(xy(g)) for g in e["geometry"]]
    ss_ = [p[0] for p in pts]; dd_ = [p[1] for p in pts]
    a_, b_ = max(min(ss_), CFG["s_min"]), min(max(ss_), CFG["s_max"])
    # Halte ohne Perron (4.11. spät, MOB Valmont 8 m, Toveyre 12 m, Paccot 19 m: Perrons unter 20 m fielen weg). cfg
    # «perron_min_m» (Regionen 3 m, sonst 20 m wie bisher)
    if b_ - a_ < CFG.get("perron_min_m", 20) or abs(np.mean(dd_)) > CFG["d_lim"]: continue
    sm_, dm_ = (a_ + b_) / 2, float(np.mean(dd_))
    _a0, _b0, _dm0 = a_, b_, dm_                       # ganze Perronlänge (für perron_teile)
    # Perron länger als seine Gleise (4.11.2026, Zweisimmen 7/8: OSM-Fläche 845 m, Gleis 8 endet vorher – an der Mitte
    # fehlte Gl. 8, der Perron landete auf dem Gleis): Lage dort bestimmen, wo auf beiden Seiten (bzw. auf der näheren)
    # ein Gleis bis 8 m neben dem Perron liegt; der Perron wird auf diesen Abschnitt gekürzt. cfg «perron_abschnitt».
    if CFG.get("perron_abschnitt", False):
        _ss = np.linspace(a_, b_, 25); _ok = []
        _ps = sorted(zip(ss_, dd_)); _pS = [p_[0] for p_ in _ps]; _pD = [p_[1] for p_ in _ps]
        for s_ in _ss:
            _dl = dm_
            _r = [(d_at(c, s_), c["lane"]) for c in C if c["s0"] <= s_ <= c["s1"]]
            _u = [r for r in _r if 0 < r[0] - _dl < 8]; _dn = [r for r in _r if 0 < _dl - r[0] < 8]
            _ok.append(2 if (_u and _dn) else (1 if (_u or _dn) else 0))
        def _lauf(minv):
            _run, _cur = None, None
            for i_, v_ in enumerate(_ok):
                if v_ >= minv: _cur = (_cur[0], i_) if _cur else (i_, i_)
                else: _cur = None
                if _cur and (_run is None or _cur[1] - _cur[0] > _run[1] - _run[0]): _run = _cur
            return _run
        _best = max(_ok)
        if _best:
            _r1, _r2 = _lauf(1), (_lauf(2) if _best == 2 else None)
            # beidseitig nur, wenn der Abschnitt nicht viel kürzer ist (Zweisimmen 3/4: Gl. 4 nicht gezeichnet)
            _run = _r2 if _r2 and (_r2[1] - _r2[0]) >= 0.6 * (_r1[1] - _r1[0]) else _r1
            a_, b_ = float(_ss[_run[0]]), float(_ss[_run[1]])
            if b_ - a_ < 20: a_, b_ = max(a_ - 10, CFG["s_min"]), min(b_ + 10, CFG["s_max"])
            sm_ = (a_ + b_) / 2
    # Perron an mehreren Gleispaaren (5.11.2026, D. Eckenstein Zweisimmen: «der Perron ist in OSM, zuerst zwischen 7 und 12,
    # dann zwischen 7 und 8, weil es sich zwischen 7 und 12 öffnet»): liegen auf dem Perron nacheinander verschiedene
    # Gleispaare beidseits (je ≥ 60 m bzw. 15 % der Länge), wird je Paar ein eigener Balken gezeichnet. cfg «perron_teile».
    _teile = [(a_, b_, dm_, None)]
    if CFG.get("perron_teile", False) and _b0 - _a0 >= 120:
        # Perronumriss alle 4 m; jeder Punkt liegt zwischen zwei Gleisen (je bis 8 m daneben) -> Gleispaar je Punkt,
        # je 10-m-Abschnitt das häufigste Paar
        _geo = [xy(g) for g in e["geometry"]]; _pp = []
        for (x1, y1), (x2, y2) in zip(_geo, _geo[1:]):
            k_ = max(1, int(math.hypot(x2 - x1, y2 - y1) / 4))
            _pp += [project((x1 + (x2 - x1) * t_ / k_, y1 + (y2 - y1) * t_ / k_)) for t_ in range(k_)]
        _bins = collections.defaultdict(collections.Counter)
        for s_, d_ in _pp:
            if not (_a0 <= s_ <= _b0): continue
            _r = [(d_at(c, s_), c["lane"]) for c in C if c["s0"] <= s_ <= c["s1"]]
            # nächstes Gleis je Seite bis 14 m (Zweisimmen: Gl. 12 läuft vom Perron weg, «es öffnet sich»)
            _u = sorted(r for r in _r if 0 < r[0] - d_ < 14); _dn = sorted(r for r in _r if 0 < d_ - r[0] < 14)
            if _u and _dn: _bins[int((s_ - _a0) // 10)][(_u[0][1], _dn[-1][1])] += 1
        _keys = [(_bins[i_].most_common(1)[0][0] if _bins.get(i_) else None) for i_ in range(int((_b0 - _a0) // 10) + 1)]
        _ss2 = [_a0 + 10 * i_ for i_ in range(len(_keys))] + [_b0]
        _runs = []
        for i_, k_ in enumerate(_keys):
            if k_ is None: continue                                  # Lücke (Weichenbereich) unterbricht nicht
            if _runs and _runs[-1][0] == k_: _runs[-1][2] = i_
            else: _runs.append([k_, i_, i_])
        _dloc = lambda s0_, s1_: float(np.median([d_ for s_, d_ in _pp if s0_ <= s_ <= s1_] or [_dm0]))
        _gut = [(k_, _ss2[i0_], min(_ss2[i1_ + 1], _b0)) for k_, i0_, i1_ in _runs
                if min(_ss2[i1_ + 1], _b0) - _ss2[i0_] >= max(50, 0.12 * (_b0 - _a0))]
        if len(_gut) >= 2 and len({g_[0] for g_ in _gut}) >= 2:
            _teile = [(s0_, s1_, _dloc(s0_, s1_), k_) for k_, s0_, s1_ in _gut]
            if ARGS.dbg or os.environ.get("PERDBG"): print("PERRON-TEILE", e["id"], [(k_, round(s0_), round(s1_)) for k_, s0_, s1_ in _gut])

    # Perron beidseitig eines Gleises (6.11.2026, D. Eckenstein: Montreux – der Mittelperron 3/5 öffnet sich, Gl. 4 liegt
    # dazwischen mit Perron auf beiden Seiten; Gl. 7 beidseitig; ebenso Zweisimmen; Zwillingsperrons Le Noirmont, Renens m1).
    # Trägt ein Perron drei oder mehr Gleisnummern (OSM ref «3;4;5»), deren Gleise im Plan auf direkt benachbarten Ebenen
    # liegen (kein fremdes Gleis dazwischen), wird je benachbartes Paar ein Balken gezeichnet, über den Abschnitt, in dem
    # beide Gleise und der Perron liegen. Kein Perron fällt dadurch weg (P1). cfg «perron_beidseitig» (Standard an).
    _rf = [x.strip() for x in re.split(r"[;,/]", e["tags"].get("ref", "")) if x.strip()]
    if CFG.get("perron_beidseitig", True) and len(_rf) >= 3 and len(_teile) == 1 and _teile[0][3] is None:
        _sp = {r_: ref_span(r_) for r_ in _rf}
        if all(v_ and v_[2] is not None for v_ in _sp.values()) and len({v_[2] for v_ in _sp.values()}) == len(_rf):
            _ln = sorted((v_[2], r_) for r_, v_ in _sp.items())
            _neu = []
            for (l1_, r1_), (l2_, r2_) in zip(_ln, _ln[1:]):
                s0_ = max(_a0, _sp[r1_][0], _sp[r2_][0]); s1_ = min(_b0, _sp[r1_][1], _sp[r2_][1])
                if s1_ - s0_ < 10: s0_, s1_ = max(_a0, min(_sp[r1_][1], _sp[r2_][1]) - 40), min(_sp[r1_][1], _sp[r2_][1])
                if s1_ <= s0_: continue
                # fremdes Gleis dazwischen: nur auf dem Abschnitt des Paars und länger als 10 m bzw. ein Fünftel davon
                # (22.12.2026, Montreux «3;4;5»: Abstellgleise beginnen am Perronende, lagen als «fremd» zwischen Gl. 3 und 4
                # und die Regel fiel für alle drei Gleise aus)
                if any(l1_ < c["lane"] < l2_ and min(c["s1"], s1_) - max(c["s0"], s0_) > max(10, 0.2 * (s1_ - s0_)) for c in C):
                    _neu = []; break
                _neu.append((s0_, s1_, dm_, (l2_, l1_) if Y(l2_) < Y(l1_) else (l1_, l2_)))
            if _neu:
                _teile = _neu
                if ARGS.dbg or os.environ.get("PERDBG"): print("PERRON-BEIDSEITIG", e["id"], _rf, [(round(a__), round(b__), k__) for a__, b__, _d, k__ in _neu])
    for a_, b_, dm_, _pk in _teile:
        sm_ = (a_ + b_) / 2
        rows = sorted((d_at(c, sm_), c["lane"]) for c in C if c["s0"] <= sm_ <= c["s1"])
        up = [r for r in rows if r[0] > dm_]; dn = [r for r in rows if r[0] < dm_]
        # Perronlage aus ref und örtlich (REGELN 1.17, T0 «Perrons», 19.12.2026): der Schwerpunkt quer zur Bahnhofachse
        # stimmt in Bögen nicht (Klosters Platz «2;3» landete zwischen 4 und 3). Jeder Punkt des Perronumrisses wird mit
        # den Gleisen an derselben Längsstelle verglichen (nächstes Gleis darüber/darunter); das häufigste Paar gilt.
        # ref zuerst: zwei genannte Gleise → genau zwischen diese; ein genanntes Gleis → an dieses, Seite örtlich.
        def _eindeutig(cnt_):           # häufigstes Paar nur bei klarer Mehrheit (Gleichstand: Lage wie bisher)
            mc_ = cnt_.most_common(2)
            if not mc_: return None
            if len(mc_) == 2 and mc_[1][1] >= 0.8 * mc_[0][1]:
                # beide Paare haben auf einer Seite dasselbe Gleis: der Perron liegt an diesem (Grenchen Süd Gl. 1: auf der Osthälfte
                # beginnen dahinter zwei Stumpengleise; 25.12.2026, Pin 3xwr)
                gl_ = [i_ for i_ in (0, 1) if mc_[0][0][i_] is not None and mc_[0][0][i_] == mc_[1][0][i_]]
                return max((k_ for k_, _ in mc_), key=lambda k_: None not in k_) if len(gl_) == 1 else None
            return mc_[0][0]
        if _pk is None:
            _geo_ = [xy(g) for g in e["geometry"]]; _pts_ = []
            for (x1, y1), (x2, y2) in zip(_geo_, _geo_[1:] or _geo_):
                k_ = max(1, int(math.hypot(x2 - x1, y2 - y1) / 4))
                _pts_ += [project((x1 + (x2 - x1) * t_ / k_, y1 + (y2 - y1) * t_ / k_)) for t_ in range(k_)]
            _vot = collections.Counter(); _ueber = collections.defaultdict(collections.Counter)
            for s_, d_ in _pts_:
                if not (a_ <= s_ <= b_): continue
                _r = [(d_at(c, s_), c["lane"]) for c in C if c["s0"] <= s_ <= c["s1"]]
                _u = sorted(r for r in _r if r[0] > d_ and r[0] - d_ < 25); _dn = sorted(r for r in _r if r[0] < d_ and d_ - r[0] < 25)
                # Weichenverbindung neben dem Perron (22.12.2026, Chamby 2vxh: Mittelperron zwischen 120 und 114, daneben noch
                # die Schräge zur 114): auf der sonst leeren Seite zählt sie als das Gleis, zu dem sie führt
                if bool(_u) != bool(_dn):
                    _l0 = (_u[0] if _u else _dn[-1])[1]
                    _dg = [(abs(q_ - d_), l_, za_, zb_) for a0_, b0_, da_, db_, ls_, za_, zb_ in _PDIAG if a0_ <= s_ <= b0_
                           for q_ in [da_ + (db_ - da_) * (s_ - a0_) / max(b0_ - a0_, 1e-6)] if (q_ < d_ if _u else q_ > d_) and abs(q_ - d_) < 25
                           for l_ in (ls_ - {_l0} if _l0 in ls_ and len(ls_) == 2 else ())]
                    if _dg: (_dn if _u else _u).append((0.0, min(_dg)[1])); _ueber[(_u[0][1], _dn[-1][1])][min(_dg)[2:]] += 1
                if _u or _dn: _vot[(_u[0][1] if _u else None, _dn[-1][1] if _dn else None)] += 1   # ohne Gleis in 25 m: keine Stimme
            _rl = {}
            for r_ in _rf:
                _sp_ = ref_span(r_)
                if _sp_ and _sp_[2] is not None and _sp_[1] > a_ - 30 and _sp_[0] < b_ + 30: _rl[r_] = _sp_[2]
            _paar = None
            if len(_rf) == 2 and len(_rl) == 2 and len(set(_rl.values())) == 2:
                l1_, l2_ = _rl.values()
                _zw_ = [c["lane"] for c in C if min(l1_, l2_) < c["lane"] < max(l1_, l2_) and c["s0"] <= sm_ <= c["s1"]]
                if not _zw_:                                    # kein fremdes Gleis dazwischen
                    _paar = (l2_, l1_) if Y(l2_) < Y(l1_) else (l1_, l2_)
            elif _rl and len(set(_rl.values())) == 1 and len(_rl) == len(_rf):   # ein Gleis (auch eine Kette mit zwei Nummern, «8;9»)
                L_ = next(iter(_rl.values()))
                _mit = collections.Counter({k_: v_ for k_, v_ in _vot.items() if L_ in k_})
                _paar = _eindeutig(_mit)
            if _paar is None and _vot and not (len(_rf) >= 3) and not _rl:
                _paar = _eindeutig(_vot)
            if _paar is not None and _paar != (None, None):
                if os.environ.get("PERDBG"): print("PERRON-OERTLICH", e["id"], _rf, _rl, dict(_vot), "->", _paar)
                # neben der Schräge (Mehrheit der Stimmen): der Balken kommt dorthin, wo beide Gleise nebeneinander liegen –
                # gleich hinter die Schräge, nicht davor (Chamby)
                _ub = _ueber.get(_paar)
                if _ub and sum(_ub.values()) > 0.5 * _vot[_paar]:
                    (za_, zb_), _ = _ub.most_common(1)[0]; _lg = b_ - a_
                    for l_ in _paar:
                        _nach = [c for c in C if c["lane"] == l_ and c["s1"] > zb_ + 10]; _vor = [c for c in C if c["lane"] == l_ and c["s0"] < za_ - 10]
                        if bool(_nach) == bool(_vor): continue            # das durchgehende Gleis entscheidet nichts
                        if _nach: a_, b_ = zb_, min(zb_ + _lg, max(c["s1"] for c in _nach))
                        else: a_, b_ = max(za_ - _lg, min(c["s0"] for c in _vor)), za_
                        sm_ = (a_ + b_) / 2; break
                up = [(0.0, _paar[0])] if _paar[0] is not None else []
                dn = [(0.0, _paar[1])] if _paar[1] is not None else []
        if os.environ.get("PERDBG"):
            print("PERRON", e["id"], round(a_), round(b_), round(sm_), round(dm_, 1), [(round(d, 1), l) for d, l in rows])
            for c in C: print("   KETTE", c["lane"], round(c["s0"]), round(c["s1"]), sorted({str(x["tags"].get("railway:track_ref")) for x in c["segs"]}), round(d_at(c, sm_), 1) if c["s0"] <= sm_ <= c["s1"] else None)
        if _pk:                                   # Teil eines Perrons: zwischen genau diesem Gleispaar
            up, dn = [(0.0, _pk[0])], [(0.0, _pk[1])]
        if up and dn and up[0][1] != dn[-1][1]:
            yb = (Y(up[0][1]) + Y(dn[-1][1])) / 2
        elif up: yb = Y(up[0][1]) + 11
        elif dn: yb = Y(dn[-1][1]) - 11
        else: continue
        x0_, x1_ = X(a_), X(b_)
        if _PPX and x1_ - x0_ > _PPX: _m = (x0_ + x1_) / 2; x0_, x1_ = _m - _PPX / 2, _m + _PPX / 2      # B14
        _PMIN = CFG.get("perron_min_px", 0)                   # Mindestlänge gezeichnet (Regionen 40 px, 4.11. spät)
        if _PMIN and x1_ - x0_ < _PMIN:
            _m = (x0_ + x1_) / 2; _m = min(max(_m, X(CFG["s_min"]) + _PMIN / 2), X(CFG["s_max"]) - _PMIN / 2)
            x0_, x1_ = _m - _PMIN / 2, _m + _PMIN / 2
        # Standardlänge (5.11.2026, D. Eckenstein MOB: «Perrons noch eine Knacknuss, auch Standardlänge»): im Regionalplan
        # jeder Perron gleich lang um seine Mitte (nicht die OSM-Länge); perron_frei kürzt danach auf den freien Abschnitt.
        # Teile eines Perrons (Zweisimmen 7/12 und 7/8) bleiben, wie sie sind. cfg «perron_standard_px» (0 = aus).
        _PST = CFG.get("perron_standard_px", 0); _grenze = None
        if _PST and len(_teile) == 1:
            _m = (x0_ + x1_) / 2; _m = min(max(_m, X(CFG["s_min"]) + _PST / 2), X(CFG["s_max"]) - _PST / 2)
            x0_, x1_ = _m - _PST / 2, _m + _PST / 2
            # Platz für die Standardlänge (23.12.2026, Pins 9fyz Glion, w2gv Jaman «Perron kurz?»): das Gleis am Perron bzw.
            # der Abschnitt, auf dem beide Gleise nebeneinander liegen, wird im Plan mindestens so lang wie der Balken
            # zwischen den Weichenbögen – sonst kürzte «perron_frei» den Balken (Jaman 40 px, Glion 73 px)
            _ab = [next(((c["s0"], c["s1"]) for c in C if c["lane"] == r_[1] and c["s0"] <= sm_ <= c["s1"]), None) for r_ in up[:1] + dn[-1:]]
            _ab = [v_ for v_ in _ab if v_]
            if _ab:
                _p0, _p1 = max(v_[0] for v_ in _ab), min(v_[1] for v_ in _ab)
                _rn = sum(CFG["s_min"] + 5 < v_ < CFG["s_max"] - 5 for v_ in (_p0, _p1))
                if _p1 - _p0 > 5:
                    PERRON_REQ.append((float(_p0), float(_p1), float(_PST + 24 * _rn), 0.0))
                    _grenze = (float(X(_p0)), float(X(_p1)))
            # nicht über das Ende seines Gleises hinaus (22.12.2026, Glion 1vjo: Balken lief über die Weichenrundung weiter):
            # zuerst verschieben, ist das Gleis kürzer als der Balken, kürzen (nie unter die Mindestlänge)
            if bool(up) != bool(dn):
                _gl_ = (up[0] if up else dn[-1])[1]
                _g = next(((c["s0"], c["s1"]) for c in C if c["lane"] == _gl_ and c["s0"] <= sm_ <= c["s1"]), None)
                if _g:
                    _gc = [c for c in C if abs(Y(c["lane"]) - Y(_gl_)) < 1]
                    for _ in C:                            # auf derselben Höhe anschliessende Stücke (Lücke bis 40 m) gehören zum Gleis
                        _g = (min([_g[0]] + [c["s0"] for c in _gc if c["s0"] < _g[0] <= c["s1"] + 40]),
                              max([_g[1]] + [c["s1"] for c in _gc if c["s1"] > _g[1] >= c["s0"] - 40]))
                    def _schr(s_):                         # Weichenbogen am Ende (nicht Planrand, nicht Prellbock)
                        if s_ < CFG["s_min"] + 5 or s_ > CFG["s_max"] - 5: return 0
                        _en = {n_ for c in _gc for x_ in c["segs"] for n_ in (x_["nodes"][0], x_["nodes"][-1]) if n_ in SD and abs(SD[n_][0] - s_) < 2}
                        return 24 if any(sum(n_ in (x_["nodes"][0], x_["nodes"][-1]) for x_ in segs) > 1 for n_ in _en) else 0
                    g0_, g1_ = X(_g[0]) + _schr(_g[0]), X(_g[1]) - _schr(_g[1])
                    if g1_ - g0_ >= _PMIN:
                        _v = max(0, g0_ - x0_) - max(0, x1_ - g1_)
                        x0_, x1_ = max(x0_ + _v, g0_), min(x1_ + _v, g1_)
        PERRON_PX.append((x0_, x1_, yb))
        if _grenze: PERRON_GRENZE[(f"{x0_:.1f}", f"{yb - 4:.1f}")] = _grenze
        # Perronfarbe nach Spur der anliegenden Gleise (3.11.2026, D. Eckenstein: «Perrons in braun allgemein» – Zweisimmen,
        # Montreux: MOB-Perrons waren grün wie die Normalspur)
        _nb_l = {r_[1] for r_ in (up[:1] + dn[-1:])}
        _sch = [x.get("schmal") for c in C if c["lane"] in _nb_l and c["s0"] <= sm_ <= c["s1"] for x in c["segs"]]
        _pc = MS_BRAUN if NUR_METER or (_sch and all(_sch)) else green
        out.append(f'<rect x="{x0_:.1f}" y="{yb - 4:.1f}" width="{x1_ - x0_:.1f}" height="8" rx="1.5" fill="{_pc}"/>')
out.extend(SCHIEBE_SVG)
# Perron frei (3.11.2026, MOB: Perron länger als das gerade Stück seines Gleises deckte Weichenbögen und Gleise ab,
# La Tine, Flendruz, Saanenmöser u. a.): jeder Perronbalken wird auf den längsten Abschnitt um seine Mitte gekürzt, in dem
# kein gezeichnetes Gleis durch den Balken läuft; unter 24 px fällt er weg. cfg «perron_frei» (Regionen: an).
if CFG.get("perron_frei", False) or STUFE_WEG:      # auch wo «Stufe weg» die Perrongleise verschoben hat (Konolfingen Gl. 5/6)
    from svgpathtools import parse_path as _ppf
    _gp = []
    for _d, _w in re.findall(r'<path d="([^"]+)" stroke="[^"]+" stroke-width="([\d.]+)"', "".join(o_ for o_ in out if o_.startswith("<path"))):
        try: _pa = _ppf(_d)
        except Exception: continue
        for _sg in _pa:
            _L = _sg.length()
            if _L < 1e-6: continue
            for _t in np.linspace(0, 1, max(2, int(_L / 1.5))):
                _z = _sg.point(_t); _gp.append((_z.real, _z.imag, float(_w)))
    _GP = np.array(_gp) if _gp else np.zeros((0, 3))
    def _frei(x0, x1, yb, grenze=None):
        if not len(_GP): return x0, x1
        if grenze:      # zuerst verschieben statt kürzen (23.12.2026, REGELN 1.18): nächste freie Stelle in voller Länge am eigenen Gleis
            lo, hi = min(grenze[0], x0), max(grenze[1], x1); w = x1 - x0
            m = (_GP[:, 0] > lo) & (_GP[:, 0] < hi) & (np.abs(_GP[:, 1] - yb) < 4 + _GP[:, 2] / 2 + 1.0)
            r = [lo] + sorted(_GP[m, 0]) + [hi]
            pl = [min(max(x0, a + (3 if a != lo else 0)), b - (3 if b != hi else 0) - w) for a, b in zip(r, r[1:])
                  if b - a - 3 * (a != lo) - 3 * (b != hi) >= w]
            if pl: a = min(pl, key=lambda q_: abs(q_ - x0)); return a, a + w
        m = (_GP[:, 0] > x0) & (_GP[:, 0] < x1) & (np.abs(_GP[:, 1] - yb) < 4 + _GP[:, 2] / 2 + 1.0)
        xs = sorted(_GP[m, 0])
        if not xs: return x0, x1
        cuts = [x0] + [x for x in xs] + [x1]; best = None; mid = (x0 + x1) / 2
        for a, b in zip(cuts, cuts[1:]):
            a2, b2 = (a + 3 if a != x0 else a), (b - 3 if b != x1 else b)
            if b2 - a2 <= 0: continue
            sc = (b2 - a2) - 0.3 * abs((a2 + b2) / 2 - mid)
            if best is None or sc > best[0]: best = (sc, a2, b2)
        return (best[1], best[2]) if best else (x0, x0)
    _neu = []
    for o_ in out:
        m_ = re.match(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="8" rx="1.5" fill="([^"]+)"/>$', o_)
        if not m_: _neu.append(o_); continue
        x0, y0, w0 = float(m_.group(1)), float(m_.group(2)), float(m_.group(3))
        a, b = _frei(x0, x0 + w0, y0 + 4, PERRON_GRENZE.get((m_.group(1), m_.group(2))))
        _PMIN = CFG.get("perron_min_px", 0)
        if b - a < 24:                       # zu wenig frei: bisher gelöscht
            if not _PMIN: continue
            # nie löschen (4.11. spät, Les Échets): Mindestlänge um die Mitte des freien Stücks. Reicht das freie Stück
            # (≥ 24 px), bleibt es so – sonst läge der Perron im Weichenbogen (Chamby)
            _c = (a + b) / 2 if b > a else x0 + w0 / 2
            a, b = max(x0, _c - _PMIN / 2), min(x0 + w0, _c + _PMIN / 2)
            if b - a < _PMIN: a, b = (a, a + _PMIN) if a == x0 else (b - _PMIN, b)
        _neu.append(f'<rect x="{a:.1f}" y="{y0:.1f}" width="{b - a:.1f}" height="8" rx="1.5" fill="{m_.group(4)}"/>')
        for k_, (px0, px1, py) in enumerate(PERRON_PX):
            if abs(py - (y0 + 4)) < 0.5 and abs(px0 - x0) < 0.5: PERRON_PX[k_] = (a, b, py)
    out[:] = _neu
# Doppelkreuzungsweichen (OSM railway:switch=double_slip): X mit den beiden Bogenverbindungen
from svgpathtools import parse_path as _pp
def _arm(d, nx_, ny_, reach=26):
    """Richtung eines gezeichneten Arms ab dem Knoten, gemessen in 'reach' px Abstand (hinter der Ausrundung)"""
    p = _pp(d); best = None
    for sub in p.continuous_subpaths():
        L_ = sub.length()
        if L_ < 1e-6: continue
        for t_ in (0.0, 1.0):
            z = sub.point(t_)
            if abs(z.real - nx_) < 1.5 and abs(z.imag - ny_) < 1.5:
                r_ = min(reach, L_)
                q = sub.point(sub.ilength(r_)) if t_ == 0 else sub.point(sub.ilength(L_ - r_))
                v = np.array([q.real - nx_, q.imag - ny_]); n_ = np.linalg.norm(v)
                if n_ > 1e-6: best = v / n_
    return best
def _dkw_fallback(n, nx_, ny_, hp_):
    """DKW ohne gerade Kreuzung im Plan: Standardsymbol nach der Lage der Schrägen (links/rechts, oben/unten)"""
    _dg = [x for x in segs if not x["flat"] and n in (x["nodes"][0], x["nodes"][-1])]
    _e = []
    for x in _dg:
        o = x["nodes"][-1] if x["nodes"][0] == n else x["nodes"][0]
        if o in SD: _e.append((xpos(o, SD[o][0]), ypos(o)))
    _l = [e for e in _e if e[0] < nx_ - 2]; _r = [e for e in _e if e[0] > nx_ + 2]
    if not (_l and _r): return False
    sa_ = np.sign(_l[0][1] - ny_); sb_ = np.sign(_r[0][1] - ny_)
    if CFG.get("dkw_4arme", True):
        # REGELN 2.4 (T-SZU1, Giesshübel 1263316996): je Seite die steilste Schräge; liegt eine Seite ganz auf der Ebene des
        # Knotens (beide Linien laufen dort im Plan auf demselben Gleis weiter), zeigt das Symbol die Gegenseite
        sa_ = np.sign(max(_l, key=lambda e: abs(e[1] - ny_))[1] - ny_); sb_ = np.sign(max(_r, key=lambda e: abs(e[1] - ny_))[1] - ny_)
        if not sa_ and sb_: sa_ = -sb_
        if not sb_ and sa_: sb_ = -sa_
    if not (sa_ and sb_ and sa_ != sb_): return False
    c0 = np.array([nx_, ny_])
    out.append(_dkw_klammer(c0, (-1, 0), (0.5, 0.866 * sb_), hp_)); out.append(_dkw_klammer(c0, (1, 0), (-0.5, 0.866 * sa_), hp_))
    return True
# REGELN 2.4 (26.12.2026, Pin wi4e, Killwangen 1219183231): kreuzen sich an der DKW zwei Schrägen (keine Linie liegt waagrecht), stehen die
# Klammern oben (links oben – rechts oben) und unten (links unten – rechts unten) – das sind die Bogenfahrwege, der Zug wendet nicht.
_schr_x = [tuple(map(float, z_)) for k_ in (True, False) for d_ in svg_paths[k_] for z_ in re.findall(r"(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),(-?[\d.]+)", d_)]
_schr_x = [z_ for z_ in _schr_x if abs(z_[3] - z_[1]) > 1.3 * abs(z_[2] - z_[0]) > 6]
_waag_x = [(float(a_), float(y_), float(b_)) for k_ in (True, False) for d_ in svg_paths[k_] for a_, y_, b_ in re.findall(r"(-?[\d.]+),(-?[\d.]+)H(-?[\d.]+)", d_)]
def _zwei_schraegen(xn_, yn_):
    if any(abs(y_ - yn_) < 0.6 and min(a_, b_) - 1 < xn_ < max(a_, b_) + 1 and abs(b_ - a_) > 4 for a_, y_, b_ in _waag_x): return None
    best_ = None
    for u_, v_ in itertools.combinations(_schr_x, 2):
        mu_, mv_ = (u_[2] - u_[0]) / (u_[3] - u_[1]), (v_[2] - v_[0]) / (v_[3] - v_[1])
        if mu_ * mv_ >= 0: continue
        y_ = ((v_[0] - mv_ * v_[1]) - (u_[0] - mu_ * u_[1])) / (mu_ - mv_); x_ = u_[0] + mu_ * (y_ - u_[1])
        if any(not min(z_[1], z_[3]) - 1 < y_ < max(z_[1], z_[3]) + 1 for z_ in (u_, v_)): continue
        d_ = math.hypot(x_ - xn_, y_ - yn_)
        if d_ < 8 and (best_ is None or d_ < best_[0]): best_ = (d_, x_, y_)
    return best_ and best_[1:]
_dbg = dict(DBG)
for n, t in list(ntag.items()) + [(n_, {"railway:switch": "double_slip"}) for n_ in ALS_DKW if n_ not in ntag]:
    if (t.get("railway:switch") != "double_slip" and n not in ALS_DKW) or n not in home: continue
    if n in KEIN_DKW_SYMBOL: continue
    if n in {int(a) for a, _ in OVR.get("dkw_symbol", [])}: continue      # Symbol per Override, nicht doppelt zeichnen
    _am = [x for x in segs if n in (x["nodes"][0], x["nodes"][-1])]; DKW_MS = SCHMAL_GEMISCHT and bool(_am) and all(x.get("schmal") for x in _am)
    _zs = _zwei_schraegen(*(R45_DKW[n][:2] if n in R45_DKW else (NETZ_X.get(n, xpos(n, SD[n][0])), ypos(n)))) if n in SD else None
    if _zs:
        _hz = any(x["pax"] for x in _am); print(f"REGELN 2.4 DKW {n} zwischen zwei Schrägen bei {_zs[0]:.0f}/{_zs[1]:.0f}")
        for sy_ in (-0.866, 0.866): out.append(_dkw_klammer(np.array(_zs), (-0.5, sy_), (0.5, sy_), _hz, _alle_pax(n)))
        continue
    if n in R45_DKW:      # Regel 45: Symbol am Schnittpunkt der geraden Kette mit der Ebene der DKW
        x45, y45, sa_, sb_, hp_ = R45_DKW[n]
        for lo_, hi_, ((xa_, ya_), (xb_, yb_)) in ZG_SCHRAEGEN:      # REGELN 1.9 hat die Schräge verschoben: Symbol auf ihren Schnitt
            if lo_ < x45 < hi_ and min(ya_, yb_) < y45 < max(ya_, yb_): x45 = xa_ + (y45 - ya_) * (xb_ - xa_) / (yb_ - ya_); NETZ_X[n] = x45; break
        c0 = np.array([x45, y45])
        # dichte Anlage (Schritt E, Montreux): Klammern höchstens 45 % des Abstands zum nächsten DKW-Symbol
        _dn = min((math.dist((x45, y45), v_[:2]) for m_, v_ in R45_DKW.items() if m_ != n), default=1e9)
        _sk = min(1.0, 0.45 * _dn / DKW_STD[bool(hp_)]["L"]) if CFG.get("dkw_auto", False) else 1.0
        out.append(_dkw_klammer(c0, (-1, 0), (0.5, 0.866 * sb_), hp_, sk=_sk)); out.append(_dkw_klammer(c0, (1, 0), (-0.5, 0.866 * sa_), hp_, sk=_sk))
        continue
    if n in R44_DKW:      # gerade durchlaufende Schräge (Regel 44): Klammern in den beiden stumpfen Winkeln
        sa_, sb_, hp_ = R44_DKW[n]; c0 = np.array([xpos(n, SD[n][0]), ypos(n)])
        out.append(_dkw_klammer(c0, (-1, 0), (0.5, 0.866 * sb_), hp_)); out.append(_dkw_klammer(c0, (1, 0), (-0.5, 0.866 * sa_), hp_))
        continue
    nx_, ny_ = xpos(n, SD[n][0]), ypos(n)
    arms = []
    for sg in segs:
        if n in (sg["nodes"][0], sg["nodes"][-1]) and sg["id"] in _dbg:
            a_ = _arm(_dbg[sg["id"]], nx_, ny_)
            if a_ is not None: arms.append((a_, sg["pax"]))
    if ARGS.dbg and len(arms) != 4: print("DKW?", n, len(arms))
    _hpn = any(x["pax"] for x in segs if n in (x["nodes"][0], x["nodes"][-1]))
    if len(arms) != 4:
        _dkw_fallback(n, nx_, ny_, _hpn); continue
    # nur echte Kreuzung (zwei Linien laufen durch): je zwei Arme entgegengesetzt
    opp = [(i_, j_) for i_ in range(4) for j_ in range(i_ + 1, 4) if arms[i_][0] @ arms[j_][0] < -0.85]
    if ARGS.dbg: print("DKW", n, len(arms), [round(float(arms[i_][0] @ arms[j_][0]), 2) for i_ in range(4) for j_ in range(i_ + 1, 4)])
    if len(opp) != 2 and not RU.get("dkw_alt", False):
        _dkw_fallback(n, nx_, ny_, any(a[1] for a in arms)); continue
    if len(opp) != 2 or RU.get("dkw_alt", False):
        for i_ in range(4):
            for j_ in range(i_ + 1, 4):
                ang_ = math.degrees(math.acos(max(-1, min(1, arms[i_][0] @ arms[j_][0]))))
                if 100 < ang_ < 170:
                    a_, b_ = arms[i_][0], arms[j_][0]; col = green if (arms[i_][1] and arms[j_][1]) else black
                    p0 = (nx_ + a_[0] * 14, ny_ + a_[1] * 14); p1 = (nx_ + b_[0] * 14, ny_ + b_[1] * 14)
                    out.append(f'<path d="M{p0[0]:.1f},{p0[1]:.1f}Q{nx_:.1f},{ny_:.1f} {p1[0]:.1f},{p1[1]:.1f}" fill="none" stroke="{col}" stroke-width="1.4"/>')
        continue
    # DKW-Symbol (D. Eckenstein, 13.10.): je eine Klammer in den beiden stumpfen Winkeln, frei neben den Gleisen
    for i_ in range(4):
        for j_ in range(i_ + 1, 4):
            if (i_, j_) in opp: continue
            a_, b_ = arms[i_][0], arms[j_][0]
            if a_ @ b_ > -0.05: continue                     # spitzer Winkel: keine Bogenverbindung
            # ein Standard je DKW: liegt sie an einem Hauptgleis, ganzes Symbol gross und hellgrün (Hinweis Ins 14.10.)
            out.append(_dkw_klammer(np.array([nx_, ny_]), a_, b_, any(a[1] for a in arms), all(a[1] for a in arms)))
DKW_MS = False
# Override "dkw_symbol": [[knoten, richtung]] - DKW-Symbol an einem Knoten erzwingen (beide Klammern), richtung +1 = Schräge
# von oben links nach unten rechts, -1 = von unten links nach oben rechts (Aarburg Süd: nur eine Klammer sichtbar)
for _n, _sg_ in OVR.get("dkw_symbol", []):
    if _n not in SD: continue
    c0 = np.array([xpos(_n, SD[_n][0]), ypos(_n)]); _hp_ = any(o["pax"] for o in segs if _n in o["nodes"])
    for a_, b_ in (((-1, 0), (0.5, 0.866 * _sg_)), ((1, 0), (-0.5, -0.866 * _sg_))):
        DKW_EXTRA.append(_dkw_klammer(c0, a_, b_, _hp_, _alle_pax(_n)))
# Override "dkw_px": [{"x", "y", "pax", "arme": [[[ax, ay], [bx, by]], ...]}] - DKW-Symbol an einer Pixelstelle mit frei
# gewählten Armpaaren (stumpfe Winkel), für von Hand gezeichnete Kreuzungen zweier Schrägen (Onnens-Bonvillars 20.10.)
for _dp in OVR.get("dkw_px", []):
    c0 = np.array([PXW(_dp["x"]), float(_dp["y"])])
    for a_, b_ in _dp["arme"]:
        DKW_EXTRA.append(_dkw_klammer(c0, a_, b_, bool(_dp.get("pax")), bool(_dp.get("rund_pax", _dp.get("pax")))))
out.extend(DKW_EXTRA)
# REGELN 1.14 (26.12.2026, Daniel zum Gleisdreieck Biel: «ein Depotabgang als Pfeil?»): liegt hinter dem Stumpen ein grosses Gleisfeld
# (3.6: mehr als GROSS_ENDEN Gleisenden oder GROSS_M Meter, oder es läuft aus den Daten weiter), endet er mit einem Pfeil längs statt mit einem Prellbock.
# Endet gegenüber auf der nächsten Ebene ein Gleis, das in OSM kurz hinter der Weiche daran anschliesst (ohne Richtungswechsel), sind beide
# dasselbe Gleis: es wird verbunden, und der Pfeil in die Anlage sitzt auf der Verbindung (1.1.2027, Pin 2ow4, Aarau 197766175/197765137: das
# Ende mit Prellbock gibt es nicht).
def _gegenueber(n_, e_, k_, max_m=80):
    an_ = collections.defaultdict(list)
    for i_, w_ in _NORM.items():
        for p_, q_ in zip(w_["nodes"], w_["nodes"][1:]):
            an_[p_].append((i_, q_)); an_[q_].append((i_, p_))
    dx_ = lambda a_, b_: np.array([(_ALL_LL[b_][1] - _ALL_LL[a_][1]) * math.cos(math.radians(_ALL_LL[a_][0])), _ALL_LL[b_][0] - _ALL_LL[a_][0]]) * 111000
    hq_, ges_ = [(float(np.linalg.norm(dx_(n_, v_))), v_, n_) for i_, v_ in an_[n_] if i_ == e_["id"]], set()
    while hq_:
        L_, v_, u_ = heapq.heappop(hq_)
        if L_ > max_m or (v_, u_) in ges_: continue
        ges_.add((v_, u_))
        if v_ in home and v_ in SD: yield v_; continue
        for i_, w_ in an_[v_]:
            a_, b_ = dx_(u_, v_), dx_(v_, w_)
            if i_ not in ways and w_ != u_ and a_ @ b_ > 0.5 * np.linalg.norm(a_) * np.linalg.norm(b_): heapq.heappush(hq_, (L_ + float(np.linalg.norm(b_)), w_, v_))
for (_y, _xw), (_dr, _e, _n, _k, _gf) in R38_WEITER.items():
    _dt = min((d_ for d_ in dots if abs(d_[1] - _y) < 0.2 and 0 < (d_[0] - _xw) * _dr < 80 and not (len(d_) > 3 and d_[3])), key=lambda d_: abs(d_[0] - _xw), default=None)
    if _dt is None: continue
    dots = [d_ for d_ in dots if d_ is not _dt]
    # Ein zweiter Pfeil, dessen Gleis in OSM an derselben Weiche in dieses Gleis läuft, führt in dieselbe Anlage: seine Schräge mündet in
    # den Stumpen, ein Pfeil für beide (Biel, Depot Madretsch: zwei Pfeile Spitze an Spitze)
    for _st in list(STUBS):
        _z = min(((math.dist(z_[:2], _st[:2]), z_[3]) for z_ in PFEIL_ZIEL if z_[3] and abs(z_[2] - _st[2]) < 0.1), key=lambda q_: q_[0], default=(99, None))
        _z = _z[1] if _z[0] < 12 else None
        _w = _NORM.get(_z.get("way")) if _z else None
        if _w is None or _w["id"] == _e["id"] or not (set(_w["nodes"]) & set(_e["nodes"]) - {_n}) or abs(math.sin(_st[2])) < 0.5: continue
        _tx = _st[0] + (_dt[1] - _st[1]) / math.tan(_st[2])                 # hier trifft die Schräge den Stumpen
        if not (abs(_dt[1] - _st[1]) < 9 and 0 < (_tx - _xw) * _dr <= (_dt[0] - _xw) * _dr + 14): continue
        _nx = _tx + _dr * 14
        _ende = lambda x_, y_: rf"(?<![\d.]){x_:.1f},{y_:.1f}(?![\d.])"
        _neu = lambda d_: re.sub(_ende(_st[0], _st[1]), f"{_tx:.1f},{_dt[1]:.1f}", re.sub(rf"L{_ende(_dt[0], _dt[1])}", f"L{_nx:.1f},{_dt[1]:.1f}", d_))
        for _k2 in svg_paths: svg_paths[_k2] = [_neu(d_) for d_ in svg_paths[_k2]]
        out[:] = [_neu(o_) if o_.startswith("<path") else o_ for o_ in out]          # die Gleise sind hier schon gezeichnet
        STUBS.remove(_st); _dt = (_nx,) + tuple(_dt[1:])
        print("REGELN 1.14 ein Pfeil für beide Zufahrten:", _w["id"], _e["id"])
    _gg = next(((d_, g_) for g_ in _gegenueber(_n, _e, _k) for d_ in dots if g_ != _n and abs(d_[0] - xpos(g_, SD[g_][0])) < 30 and abs(d_[1] - ypos(g_)) < 0.6
                and 3 < abs(d_[1] - _dt[1]) < 16 and abs(d_[0] - _dt[0]) < 30 and (d_[0] - _xw) * _dr > 24), None)
    if _gg:
        # eine Schräge vom Gleis der Weiche bis auf die Ebene des anderen Gleises, statt über die halbe Ebene des Pfeils
        _dz = _gg[0]; _yn = ypos(_n); _o = 1 if _dz[1] > _yn else -1; _q = abs(_dz[1] - _yn) / math.sqrt(3); _xa = xpos(_n, SD[_n][0]) + _dr * 8
        _alt = next((t_ for o_ in out if o_.startswith("<path d=") for t_ in re.split(r"(?=M)", o_.split('"')[1]) if re.search(rf"(?<![\d.]){_dt[0]:.1f}(,{_dt[1]:.1f})?\s*$", t_) and f",{_dt[1]:.1f}" in t_), "").strip()
        _vb = (f"M{_xa - _dr * 6:.1f},{_yn:.1f}Q{_xa:.1f},{_yn:.1f} {_xa + _dr * 3:.1f},{_yn + _o * 5.2:.1f}L{_xa + _dr * (_q - 3):.1f},{_dz[1] - _o * 5.2:.1f}"
               f"Q{_xa + _dr * _q:.1f},{_dz[1]:.1f} {_xa + _dr * (_q + 6):.1f},{_dz[1]:.1f}L{_dz[0]:.1f},{_dz[1]:.1f}")
        _sp = (_dz[0] + _dr * 11, _dz[1] + _o * 19)
        if _alt and abs(_dz[1] - _yn) > 11 and (_dz[0] - _xa) * _dr > _q + 8 and len(_samp) and np.hypot(_samp[:, 0] - _sp[0], _samp[:, 1] - _sp[1]).min() > 12:
            _sl = f"M{_dz[0] - _dr * 6:.1f},{_dz[1]:.1f}Q{_dz[0]:.1f},{_dz[1]:.1f} {_dz[0] + _dr * 3:.1f},{_dz[1] + _o * 5.2:.1f}L{_sp[0]:.1f},{_sp[1]:.1f}"
            out[:] = [o_.replace(_alt, _vb + " " + _sl) if o_.startswith("<path") else o_ for o_ in out]
            for _k2 in svg_paths: svg_paths[_k2] = [d_.replace(_alt, _vb) for d_ in svg_paths[_k2]]
            svg_paths[False].append(_sl)
            dots = [d_ for d_ in dots if d_ is not _dz]; _w3 = math.atan2(_o * 13.8, _dr * 8)
            STUBS.append((_sp[0], _sp[1], _w3)); PFEIL_ZIEL.append((_sp[0], _sp[1], _w3, dict(feld=1, way=int(_e["id"]), knoten=_n, ll=list(LL[_n]) if _n in LL else None)))
            print("REGELN 1.14 Gleis gegenüber verbunden statt Pfeil und Prellbock:", _e["id"], "->", _gg[1]); continue
    STUBS.append((_dt[0], _dt[1], 0.0 if _dr > 0 else math.pi))
    PFEIL_ZIEL.append((_dt[0], _dt[1], STUBS[-1][2], dict(feld=1, way=int(_e["id"]), knoten=_n, ll=list(LL[_n]) if _n in LL else None,
                                                       aus_ll=[_e["geometry"][_k + 1 if _k < len(_e["nodes"]) - 1 else _k - 1][q] for q in ("lat", "lon")])))
    print("REGELN 1.14 Stumpen vor grossem Gleisfeld endet mit Pfeil:", _e["id"], "Gleisenden", _gf[0], "Meter", round(_gf[1]))
for d_ in dots:
    if any(abs(d_[0] - x_) < 1 and abs(d_[1] - y_) < 1 for x_, y_ in SCHIEBE_RAND): continue      # Rand der Schiebebühne
    x, y, pax = d_[:3]; _ms = len(d_) > 3 and d_[3]
    out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4.5 if pax else 3.2}" fill="{MS_BRAUN if _ms or NUR_METER else (green if pax else black)}"/>')
# REGELN 1.21 (T-SZU1, Entscheid Daniel 18.11.2026, 717 Giesshübel – Wiedikon): ein Gleis nur für Güterverkehr
# (railway:traffic_mode=freight) ist schwarz, sein Abgang mit schwarzem Pfeil und schwarzer Beschriftung. Nur die Farbe:
# Lage, Ebenen und Abgänge bleiben wie beim Streckengleis (pax), sonst verlöre z. B. Solothurn 415 seinen Streckenabgang.
# cfg «gueter_schwarz» (Standard an).
GUETER = {sg["id"] for sg in segs if CFG.get("gueter_schwarz", True) and sg["tags"].get("railway:traffic_mode") == "freight"}
GUETER_LBL = set()  # (ref, Ort) der Güterverkehrs-Abgänge: Beschriftung schwarz
def _gueter_pfeil(x, y, a):
    c, s_ = math.cos(a), math.sin(a)
    pts = [(x + 9 * c, y + 9 * s_), (x - 4 * s_, y + 4 * c), (x + 4 * s_, y - 4 * c)]
    return '<path d="M' + "L".join(f"{px:.1f},{py:.1f}" for px, py in pts) + f'Z" fill="{black}"/>'
PFEILE = []         # gezeichnete Pfeile mit Herkunft (verkettung.py bestimmt daraus den Nachbarplan, in dem das Gleis ankommt)
def _pfeil_ziel(x, y, a):
    best_ = None
    for x0_, y0_, a0_, z0_ in PFEIL_ZIEL:
        da_ = abs((a - a0_ + math.pi) % (2 * math.pi) - math.pi)
        d_ = math.hypot(x - x0_, y - y0_) + 30 * da_
        if da_ < 0.8 and math.hypot(x - x0_, y - y0_) < 60 and (best_ is None or d_ < best_[0]): best_ = (d_, z0_)
    return best_[1] if best_ else None
def _pfeil_attr(x, y, a):
    h_ = _pfeil_ziel(x, y, a)
    PFEILE.append(dict(x=round(x, 1), y=round(y, 1), a=round(a, 3), id=len(PFEILE), **(h_ or {})))
    return f' data-pfeil="{PFEILE[-1]["id"]}"'
# Pfeile an Meterspur braun (6.11.2026, D. Eckenstein): im reinen Schmalspurbahnhof ist «black» schon braun; im gemischten
# Bahnhof (Montreux, Zweisimmen) bekommt jeder Pfeil die Farbe der Spur, deren Gleis seiner Wurzel am nächsten liegt.
def _pfeil_farbe(x, y, a):
    if NUR_METER: return MS_BRAUN
    if not SCHMAL_GEMISCHT or _ks is None: return black
    q_ = [(x - 6 * math.cos(a), y - 6 * math.sin(a))]
    ds_, _ = _ks.query(q_)
    if _kn is None: return MS_BRAUN
    dn_, _ = _kn.query(q_)
    return MS_BRAUN if float(ds_[0]) < float(dn_[0]) else black
for x, y, a in STUBS:
    c, s_ = math.cos(a), math.sin(a)
    pts = [(x + 9 * c, y + 9 * s_), (x - 4 * s_, y + 4 * c), (x + 4 * s_, y - 4 * c)]
    out.append('<path d="M' + "L".join(f"{px:.1f},{py:.1f}" for px, py in pts) + f'Z" fill="{_pfeil_farbe(x, y, a)}"{_pfeil_attr(x, y, a)}/>')
# Pfeile, die auf dem Ende eines Hauptgleises liegen (Nebengleis läuft im selben Punkt aus), weglassen
# (Hinweise Zofingen/Schönenwerd: "Pfeil direkt auf dem Streckengleis")
_pax_ends = []
for sg in segs:
    if id(sg) in _neu21: continue        # Anbindung eines Perrongleises (1.21): der Pfeil am Nebengleis dahinter bleibt (Neuchâtel Gl. 7)
    if sg["pax"] and sg["id"] in seglane:
        for n_ in (sg["nodes"][0], sg["nodes"][-1]): _pax_ends.append((xpos(n_, SD[n_][0]), Y(seglane[sg["id"]])))
    elif sg["pax"]:     # Gleis ohne eigene Ebene (Olten West, 410 Gl. 2): Knotenhöhe nehmen
        for n_ in (sg["nodes"][0], sg["nodes"][-1]):
            if n_ in SD: _pax_ends.append((xpos(n_, SD[n_][0]), ypos(n_)))
_pax_y = {round(Y(seglane[sg["id"]])) for sg in segs if sg["pax"] and sg["id"] in seglane} | {round(py) for px, py in _pax_ends}
arrows = [a for a in arrows if not (round(a[1]) in _pax_y and any(abs(a[0] - px) < 30 and abs(a[1] - py) < 1.5 for px, py in _pax_ends))]
# Ein Pfeil sitzt am gezeichneten Gleisende: ein kurzer Stumpen, dessen Ende die Ausrundung verschoben hat, liess das Dreieck
# sonst lose daneben stehen (REGELN 1.13, Egerkingen, 25.12.2026). Nur für die Pfeile «weiter» von oben.
for i_, (x, y, dr) in enumerate(arrows):
    if (x, y, dr) not in PFEIL_WEITER: continue
    e_ = [(float(a_), float(b_)) for d_ in svg_paths[False] + svg_paths[True] for a_, b_ in re.findall(r"M(-?[\d.]+),(-?[\d.]+)", d_)]
    e_ = sorted((x - a_) * dr for a_, b_ in e_ if abs(b_ - y) < 0.6 and -0.6 < (x - a_) * dr < 15)
    if e_ and e_[0] > 0.6:
        n_ = (x - e_[0] * dr, y, dr); arrows[i_] = n_
        PFEIL_ZIEL[:] = [(n_[0],) + tuple(z_[1:]) if abs(z_[0] - x) < 0.1 and abs(z_[1] - y) < 0.1 else z_ for z_ in PFEIL_ZIEL]
for x, y, dr in arrows:
    out.append(f'<path d="M{x:.1f},{y - 4:.1f}L{x + 9 * dr:.1f},{y:.1f}L{x:.1f},{y + 4:.1f}Z" fill="{_pfeil_farbe(x, y, 0.0 if dr > 0 else math.pi)}"{_pfeil_attr(x, y, 0.0 if dr > 0 else math.pi)}/>')
# Regel Z7 (27.10.2026, Hinweis 1zg2 Vauseyon «Perron-Gleis Nummer?»): Betriebspunkt ohne Perron – keine Gleisnummern
if not any('rx="1.5"' in o_ for o_ in out + globals().get("MS_TXT", [])) and not OVR.get("nummern"): labels = {}; LABELS2 = []
# K0e (REGELN 1.29): zweite Nummer an einer Kette nur mit eigenem Perron – der Perron liegt zur Hälfte neben diesem Teil
# und mehr neben diesem Teil als neben dem Teil mit der Hauptnummer
_ueb = lambda p_, u_, v_: max(0.0, min(p_[1], v_) - max(p_[0], u_))
_lab2 = {}
for r2, l2, a2, b2, a1, b1 in LABELS2:
    if r2 in labels or r2 in _lab2: continue
    y2 = Y(l2)
    for p_ in PERRON_PX:
        if not (6 <= abs(p_[2] - y2) <= 16): continue
        o2, o1 = _ueb(p_, X(a2), X(b2)), _ueb(p_, X(a1), X(b1))
        if o2 >= 0.5 * (p_[1] - p_[0]) and o2 > o1:
            _lab2[r2] = (l2, a2, b2, b2 - a2); break
# Fehlende Nummer «?» (REGELN 1.20, 23.12.2026, MOB: OSM und SBB ohne Gleisnummern): Personengleis am Perron ohne Nummer in
# allen Quellen; nur wo mindestens zwei Gleise einen Perron haben (Halt mit einem Gleis bleibt ohne Nummer)
_mit_nr = [(v_[0], v_[1], v_[2]) for v_ in list(labels.values()) + list(_lab2.values())]
_am_perron, _ohne = set(), {}
for p_ in PERRON_PX:
    _xm = (p_[0] + p_[1]) / 2
    for c in C:
        _dy = abs(p_[2] - Y(c["lane"]))
        if not (X(c["s0"]) <= _xm <= X(c["s1"])) or _dy < 6: continue
        # liegt der Perron in der Mitte einer leeren Ebene (Chamby, 24.12.2026), gehört er zum nächsten Gleis, wenn keines näher liegt
        if _dy > 16 and (_dy > CFG["lane_px"] + 1 or any(X(o["s0"]) <= _xm <= X(o["s1"]) and abs(p_[2] - Y(o["lane"])) < _dy - 1 for o in C)): continue
        _hier = [sg for sg in c["segs"] if sg["pax"] and X(sg["s0"]) - 1 <= _xm <= X(sg["s1"]) + 1]
        if not _hier: continue
        _am_perron.add(round(Y(c["lane"])))
        if c.get("ohne_nummer") or {sg["ref"] for sg in c["segs"]} & set(OVR.get("nummern_weg", [])): continue
        if any(abs(Y(l_) - Y(c["lane"])) < 1 for l_, _, _ in _mit_nr): continue      # Nummer steht schon auf diesem Gleis
        if any(abs(float(n_[2]) - Y(c["lane"])) < 1 for n_ in OVR.get("nummern_px", [])): continue
        _ohne.setdefault(round(Y(c["lane"])), (c["lane"], c["s0"], c["s1"], c["s1"] - c["s0"]))
_ohne = [("?", v_) for v_ in _ohne.values()] if len(_am_perron) >= 2 else []
# Nummer nur an Gleisen mit Perron (REGELN 1.20, 25.12.2026, Pin gvea Giesshübel: OSM nennt das Streckengleis 713 «19», ein Perron
# liegt dort nicht): kein Stück des nummerierten Gleises liegt in OSM/SBB bis 15 m neben einem Perron, und kein Perron nennt die Nummer
_nr_plat = [e for e in PLAT if e["id"] not in PLAT_FREMD]
_nr_perron = {x.strip() for e in _nr_plat for x in re.split(r"[;,/]", e["tags"].get("ref", "")) if x.strip()}
def _nr_ohne_perron(r_):
    sg_ = [sg for sg in segs if sg["ref"] == r_ and sg["pax"]]
    if not _nr_plat or not sg_ or r_ in _nr_perron: return False
    pe_ = [np.array([xy(g) for g in e["geometry"]], dtype=float) for e in _nr_plat]
    return all(min(min(_seg_dist(q, L_) for q in Q_) for Q_ in pe_) >= 15 and min(min(_seg_dist(q, Q_) for q in L_) for Q_ in pe_ if len(Q_) > 1) >= 15
               for L_ in (np.array([P[n] for n in sg["nodes"]], dtype=float) for sg in sg_))
def _nr_farbe(r_, l_):       # REGELN 1.22 (Pin es9y, 25.12.2026): im gemischten Bahnhof Nummer in der Farbe ihres Gleises
    sg_ = [sg for c in C if c["lane"] == l_ for sg in c["segs"] if sg["pax"] and (sg["ref"] == r_ or r_ == "?")]
    return MS_BRAUN if NUR_METER or (SCHMAL_GEMISCHT and sg_ and all(sg.get("schmal") for sg in sg_)) else green
def _nr_am_balken(l_, a_, b_, *_):      # im Plan liegt ein Perronbalken am Gleis (auch aus SBB-Daten oder vom Nachbarhalt: Zofingen 11, Zürich HB SZU 21/22)
    return any(6 <= abs(p_[2] - Y(l_)) <= CFG["lane_px"] + 1 and p_[1] > X(u_) and p_[0] < X(v_) for p_ in PERRON_PX
               for u_, v_ in [(a_, b_)] + [(c["s0"], c["s1"]) for c in C if c["lane"] == l_ and c["s0"] <= b_ + 1 and c["s1"] >= a_ - 1])
for _r in [r_ for r_, v_ in list(labels.items()) + list(_lab2.items()) if _nr_ohne_perron(r_) and not _nr_am_balken(*v_)]:
    print("Gleisnummer ohne Perron, weggelassen (REGELN 1.20):", _r); labels.pop(_r, None); _lab2.pop(_r, None)
for r, (l, a, b, _) in list(labels.items()) + list(_lab2.items()) + _ohne:
    if r != "?" and X(b) - X(a) < 40:      # REGELN 1.20 (Pin 4lyt Chur Gl. 1, 1.1.2027): zu kurzes Stück für die Nummer, das Gleis mit derselben Nummer geht daneben weiter
        for c in sorted((c for c in C if c["lane"] == l and any(sg["ref"] == r for sg in c["segs"])), key=lambda c: abs(c["s0"] + c["s1"] - a - b)):
            if X(c["s0"]) - X(b) < 20 and X(a) - X(c["s1"]) < 20: a, b = min(a, c["s0"]), max(b, c["s1"])
    xm = min(max(pax_mid, X(a) - X(s_lo) + CFG["margin_x"] + 30 and pax_mid), 1e9)
    xs = min(max(X(pax_mid if a <= pax_mid <= b else (a + b) / 2), X(a) + 20), X(b) - 20)
    y = Y(l)
    # B14: Gleisnummer in der Mitte des Perrons an diesem Gleis (Hinweis Ins 26.10.: «schon fast in der Ausrundung»)
    _pp = [p_ for p_ in PERRON_PX if 6 <= abs(p_[2] - y) <= 16 and p_[1] > X(a) and p_[0] < X(b)] if CFG.get("perron_px", 110) else []
    if r == "?" and not _pp: _pp = [p_ for p_ in PERRON_PX if 6 <= abs(p_[2] - y) <= CFG["lane_px"] + 1 and p_[1] > X(a) and p_[0] < X(b)]
    if _pp:
        p_ = min(_pp, key=lambda q_: (abs(q_[2] - y), abs((q_[0] + q_[1]) / 2 - xs)))
        xs = min(max((p_[0] + p_[1]) / 2, X(a) + 20), X(b) - 20)
    else:
        # Nummer nicht am Perron (Pin s0io, 22.12.2026, REGELN 1.20): das nummerierte Stück liegt neben dem Perron, der
        # Strang läuft auf derselben Ebene aber am Perron vorbei – die Nummer kommt in die Perronmitte
        _pn = [p_ for p_ in PERRON_PX if 6 <= abs(p_[2] - y) <= 16 and any(c["lane"] == l and c["s0"] <= b + 1 and c["s1"] >= a - 1
               and X(c["s0"]) + 20 <= (p_[0] + p_[1]) / 2 <= X(c["s1"]) - 20 for c in C)]
        if _pn and CFG.get("perron_px", 110) and sum(1 for v_ in list(labels.values()) + list(_lab2.values()) if v_[0] == l) == 1:
            xs = min(((p_[0] + p_[1]) / 2 for p_ in _pn), key=lambda x_: abs(x_ - xs))
    # Schritt E: Nummer nicht in eine Weichenanlage im 60°-Gitter (Montreux Gl. 5 lag auf W 1501)
    if globals().get("X_GITTER"):
        _gx = [xpos(n_, SD[n_][0]) for n_ in X_GITTER if n_ in home and abs(ypos(n_) - y) <= 0.6 * CFG["lane_px"]]
        if _gx and xs + 19 > min(_gx) - 10 and xs - 19 < max(_gx) + 10:
            if min(_gx) - 29 >= X(a) + 20: xs = min(_gx) - 29
            elif max(_gx) + 29 <= X(b) - 20: xs = max(_gx) + 29
    if r != "?":              # REGELN 1.20: die weisse Lücke der Nummer verdeckt keine Weiche (Zweisimmen Gl. 3, Däniken Gl. 1)
        _sw = [float(m_[1]) for k_ in (True, False) for d_ in svg_paths[k_] + _BRAUN[k_] for m_ in re.finditer(r"Q(-?[\d.]+),(-?[\d.]+)", d_) if abs(float(m_[2]) - y) < 0.6]      # Fuss jeder Schräge
        if any(abs(xs - w_) < 16 for w_ in _sw):
            _u, _o = (p_[0] + 6, p_[1] - 5) if _pp else (xs - 40, xs + 41)
            _kd = next((k_ for f_ in (21, 17) if (k_ := [x_ for x_ in np.arange(max(_u, X(a) + 16), min(_o, X(b) - 15), 1.0) if all(abs(x_ - w_) >= f_ for w_ in _sw)])), [])
            if _kd: print(f"REGELN 1.20 Nummer {r} neben die Weiche: {xs:.0f} -> {min(_kd, key=lambda x_: abs(x_ - xs)):.0f}"); xs = float(min(_kd, key=lambda x_: abs(x_ - xs)))
    if r == "?" and _pp:      # nicht auf den Anfang einer Schräge (Chamby): nächste freie Stelle neben dem Perron
        _sw = [xpos(n_, SD[n_][0]) for sg in segs if not sg["flat"] for n_ in (sg["nodes"][0], sg["nodes"][-1]) if n_ in home and n_ in SD and abs(ypos(n_) - y) < 1]
        _kd = [x_ for x_ in np.arange(p_[0] + 14, p_[1] - 13, 2.0) if all(abs(x_ - w_) >= 22 for w_ in _sw)]
        if _kd: xs = float(min(_kd, key=lambda x_: abs(x_ - xs)))
    out.append(f'<rect x="{xs - 13:.1f}" y="{y - 8:.1f}" width="26" height="16" fill="#fff"/>')
    _t = r if r != "?" else next((_NR_ORT[sg["way"]] for c in C if c["lane"] == l and c["s0"] == a and c["s1"] == b for sg in c["segs"] if sg["way"] in _NR_ORT), r)
    out.append(f'<text x="{xs:.1f}" y="{y + 6.5:.1f}" font-size="19" text-anchor="middle" fill="{_nr_farbe(r, l)}">{_t}</text>')
TITLE_X = X(pax_mid)

json.dump(dict(W=W, H=H, s_lo=s_lo, maxlane=maxlane,
               ends=[(sg["id"], X(sg["s0"]), X(sg["s1"]), ypos(sg["nodes"][0]), ypos(sg["nodes"][-1]), sg["cut0"], sg["cut1"], sg["pax"], sg["tags"].get("ref")) for sg in segs if sg["pax"] and (sg["cut0"] or sg["cut1"])]),
          open("meta.json", "w"))
SIDE = []; SIDE_INFO = []; SIDE_INNEN = set()
# Override "seitlich": endet ein anderes Gleis im selben Randknoten (Weiche am Planrand, Kerzers Gleis 3 nach Lyss),
# bekommt es keinen eigenen Längsabgang; es mündet in den seitlichen Abgang (Regionalvariante Kerzers 27.10.)
_SEIT_N = {sg["nodes"][-1 if e_ else 0] for sg in segs if sg["way"] in OVR.get("seitlich", []) for e_ in (0, 1) if sg["cut%d" % e_]}
# REGELN 2.15 (T-SZU2 Teil 2, 24.11.2026): knickt die Strecke hinter dem Planrand zum Nachbarn ab (cfg «knick_abgang» aus
# straenge.py: an diesem Betriebspunkt laufen andere Gleise geradeaus weiter), verlassen ihre Gleise den Plan als seitlicher
# Abzweig zur Knickseite (2.6) statt längs am Rand (Giesshübel: 712 nach Saalsporthalle nach unten, Depot und 713 geradeaus).
_KNICK_DY = {}
for _ka in CFG.get("knick_abgang", []):
    _Kp = np.array(xy(dict(lat=_ka["knick"][0], lon=_ka["knick"][1]))); _Np = np.array(xy(dict(lat=_ka["nach"][0], lon=_ka["nach"][1])))
    _sK = project(_Kp)[0]; _sg = 1 if _sK > _s_st else -1
    # Seite aus der Geografie: Kurs vor dem Knick (Achse 150 m davor) gegen Kurs danach; links der Fahrrichtung zum Knick
    # ist bei steigendem s die Seite d > 0 (oben)
    _Qp = np.array([np.interp(_sK - _sg * 150, SS, R[:len(SS), 0]), np.interp(_sK - _sg * 150, SS, R[:len(SS), 1])])
    _ui, _uo = _Kp - _Qp, _Np - _Kp
    _cr = float(_ui[0] * _uo[1] - _ui[1] * _uo[0])
    if abs(_cr) < 1e-6: continue
    _dy = -1 if _cr * _sg > 0 else 1
    for sg in segs:
        if not sg["pax"] or (_ka.get("refs") and sg["tags"].get("ref") not in _ka["refs"]): continue
        for e_ in (0, 1):
            if not sg["cut%d" % e_]: continue
            n_ = sg["nodes"][-1 if e_ else 0]; p_ = np.array(P[n_])
            # Randknoten auf der Knickseite: zwischen Bahnhof und Knick, Richtung ±35° zum Knick
            if np.linalg.norm(p_) > np.linalg.norm(_Kp) + 50 or (SD[n_][0] - _s_st) * (_sK - _s_st) <= 0: continue
            cw_ = float(p_ @ _Kp) / ((np.linalg.norm(p_) * np.linalg.norm(_Kp)) or 1)
            if cw_ < math.cos(math.radians(35)): continue
            _KNICK_DY[n_] = _dy
if _KNICK_DY: print(f"R2.15 Knick hinter dem Planrand: {len(_KNICK_DY)} Abgänge seitlich")
for sg in segs:
    if not sg["pax"]: continue
    if not (sg["cut0"] or sg["cut1"]): continue
    for end in (0, 1):
        if not sg["cut%d" % end]: continue
        n = sg["nodes"][-1 if end else 0]
        s_, d_ = SD[n]
        x, y = (xpos(n, sg["s1"]), ypos(n)) if end else (xpos(n, sg["s0"]), ypos(n))
        if ((abs(d_) > d_lim_at(s_) - 25 and not sg["flat"]) or sg["way"] in OVR.get("seitlich", []) or n in _KNICK_DY or n in _LINIE_AB) and sg["way"] not in OVR.get("als_rand", []):   # seitlich abzweigende Strecke; "als_rand": Abgang am Längsrand (Regionalvariante Olten Ost 20.10.)
            _end_s = (1 if _LINIE_AB_DX[n] > 0 else 0) if n in _LINIE_AB_DX else end     # 2.15: Richtung des Asts längs
            if n in _LINIE_AB_W:                              # 2.15: Abgang beginnt an der Weiche (Ebene der Weiche)
                _sw = _LINIE_AB_W[n]; x, y = xpos(_sw, SD[_sw][0]), ypos(_sw)
            # REGELN 2.6 (RG1, Solothurn West 420): die Weichenstrasse beginnt weiter innen als der Planrand – der Abgang schliesst dort
            # an (vorher eine Lücke zwischen Abgang und Weiche). Nur wenn auf dieser Höhe nichts in der Lücke gezeichnet ist.
            if not sg["flat"] and n not in _LINIE_AB_W:
                _dx = 1 if end == 0 else -1
                _an = [float(v_) for i_, dd_ in DBG if i_ == sg["id"] for v_ in re.findall(r"(-?[\d.]+),%s(?![\d.])" % re.escape(f"{y:.1f}"), dd_)]
                _alle = [float(v_) for _, dd_ in DBG for v_ in re.findall(r"(?:^|M)(-?[\d.]+),%s(?![\d.])" % re.escape(f"{y:.1f}"), dd_)]
                if _an and all((v_ - x) * _dx > 2 for v_ in _an + _alle if abs(v_ - x) < 40):
                    _xn = min(_an, key=lambda v_: abs(v_ - x))
                    if 2 < abs(_xn - x) < 40: x = _xn; SIDE_INNEN.add(n)
            SIDE.append([x, y, _end_s, _LINIE_AB.get(n, _KNICK_DY.get(n, -1 if d_ > 0 else 1)), sg, n])
        elif n in _SEIT_N: continue
        else:
            if sg["way"] in ZEICHNEN_PORT: x, y = ZEICHNEN_PORT[sg["way"]]     # neu gezeichneter Abgang (Thun Gürbetal)
            # REGELN 1.14 (24.12.2026, Pin 595a Giesshübel 713 «schwarzer Pfeil nach Uetliberg?»): der Abgang mit Beschriftung steht hier;
            # ein Pfeil desselben Gleises am selben Knoten fällt samt Stummel weg (im Regionalplan seit 23.12.)
            for _q in [q_ for q_ in PFEILE if q_.get("knoten") == n and q_.get("way") == sg["way"]]:
                _st14 = r"\s?M[-\d.,]+(?:Q[-\d., ]+)?L%.1f,%.1f(?=[\s\"])" % (_q["x"], _q["y"])
                out[:] = [re.sub(_st14, "", o_) for o_ in out if f'data-pfeil="{_q["id"]}"' not in o_]
                D_ID[:] = [r_ for r_ in D_ID if not re.fullmatch(_st14.replace('(?=[\\s\"])', ""), r_[1])]
                PFEILE.remove(_q)
            _c, _w = (green, 3.6) if sg["pax"] and sg["id"] not in GUETER else (black, 1.6)
            if sg.get("schmal") or NUR_METER: _c = MS_BRAUN      # Randstück des Dreischienengleises braun wie die Strecke dahinter (Felsberg, Pin lu51)
            _xs = x - (1 if end else -1) * 22
            if sg["way"] in ZEICHNEN_PORT_AB and (ZEICHNEN_PORT_AB[sg["way"]][0] - _xs) * (1 if end else -1) > 0:
                _xs = ZEICHNEN_PORT_AB[sg["way"]][0]     # neu gezeichneter Abgang: Randstück nicht vor den Linienanfang (Chambrelien 224, grüner Stummel)
            # Gleis knickt vor dem Ende des Randstücks ab (Olten West, Rothrist): Randstück nur bis zum Beginn der Ausrundung
            for _i, _d in DBG:
                if _i != sg["id"]: continue
                _m = re.match(r"M%s,%s((?:H-?[\d.]+)+)" % (re.escape(f"{x:.1f}"), re.escape(f"{y:.1f}")), _d)
                _m2 = re.search(r"(?:^|\s|M)(-?[\d.]+),%sQ" % re.escape(f"{y:.1f}"), _d) if not _m else None
                if _m:
                    _hl = float(re.findall(r"H(-?[\d.]+)", _m[1])[-1])
                    if _d[_m.end():_m.end() + 1] in ("Q", "L", "M", " ") and (_xs - _hl) * (_xs - x) > 0 and abs(_hl - x) < abs(_xs - x):
                        _xs = _hl
            D_ID.append(({"data-w": int(sg["way"])}, f"M{_xs:.1f},{y:.1f}H{x:.1f}"))
            out.append(f'<path d="M{_xs:.1f},{y:.1f}H{x:.1f}" stroke="{_c}" stroke-width="{_w}" fill="none"/>')   # Abgang bis an den Rand
            PORTS.append(dict(kind="edge", x=x, y=y, dx=1 if end else -1, dy=0, ref=exit_ref(sg), town=exit_town(sg, n),
                              bearing=port_bearing(sg, n), lat=LL[n][0], lon=LL[n][1], pax=sg["pax"], **({"gueter": True} if sg["id"] in GUETER else {}), way=sg["way"], **{k_: v_ for k_, v_ in _herkunft(sg, n).items() if k_ != "way"}))
            EXITS.append((x + (12 if end else -12), y + 6, exit_ref(sg), "start" if end else "end", exit_town(sg, n)))
            if sg["id"] in GUETER:
                GUETER_LBL.add((exit_ref(sg), exit_town(sg, n)))
                if not ARGS.bare: out.append(_gueter_pfeil(x, y, 0.0 if end else math.pi))
U_INFO = []
def _u_abgang(x, y, end, dy, sg, n):
    """U-Abgang (Schritt M): vom Wendepunkt weiter in Ankunftsrichtung bis hinter alles, was zwischen dem Gleis und dem
    oberen/unteren Planrand liegt, Ausrundung, senkrecht über alle Ebenen, zweite Ausrundung, zurück. Port am Ende,
    Austritt waagrecht zurück (kind side, dy 0)."""
    ua = U_ABGANG[n]; arr = ua["arr"]; r_ = CFG.get("u_radius_px", 12.0); gap_ = CFG.get("u_abstand_px", 14.0)
    pf = set(ua["pfad"])
    ys_ = [ypos(m_) for s2 in segs for m_ in (s2["nodes"][0], s2["nodes"][-1]) if m_ in home]
    _uh = CFG.get("u_hoehe_lanes", 2.0) * CFG["lane_px"]       # Kreuzungen anderer Abgänge mitten im senkrechten Teil
    yt = (min(ys_) - _uh) if dy < 0 else (max(ys_) + _uh)
    xe_ = x
    for s2 in segs:
        if s2["id"] == sg["id"] or (s2["nodes"][0] in pf and s2["nodes"][-1] in pf): continue
        a_, b_ = s2["nodes"][0], s2["nodes"][-1]
        if a_ not in home or b_ not in home: continue
        ya_, yb_ = ypos(a_), ypos(b_)
        if dy < 0 and not (min(ya_, yb_) < y - 1 and max(ya_, yb_) >= yt): continue
        if dy > 0 and not (max(ya_, yb_) > y + 1 and min(ya_, yb_) <= yt): continue
        for xx_ in (xpos(a_, s2["s0"]), xpos(b_, s2["s1"])):
            if (xx_ - xe_) * arr > 0: xe_ = xx_
    xu = xe_ + arr * gap_ + arr * r_ if (xe_ - x) * arr > 0.5 else x + arr * (r_ + gap_)
    # Rückweg zurück bis über den Anfang des U (symmetrisch): Abgänge, die zwischen Gleis und Rückweg zur selben Seite
    # weggehen (Montreux Linie 121 unter der Schleife), kreuzen den Rückweg, wie real die Schleife über dem Tunnel liegt
    _xr = [x] + [x2_ - arr * CFG["lane_px"] for x2_, y2_, e2_, dy2_, s2_, n2_ in SIDE
                 if n2_ != n and n2_ not in U_ABGANG and dy2_ == dy and min(yt, y) <= y2_ <= max(yt, y)]
    xen_ = min(_xr) if arr > 0 else max(_xr)
    lb = max(CFG.get("u_rest_px", 18.0), abs(xu - arr * r_ - xen_))
    # Gesamtdrehung (cfg «u_winkel», Standard 180° = U): erste Ausrundung 90° in die Senkrechte, zweite den Rest;
    # bei 120° endet der Abgang unter 60° zurück (wie ein seitlicher Abgang), bei 180° waagrecht zurück
    # Gesamtdrehung (cfg «u_winkel»): in gleichen Schritten von höchstens 60° (keine 90°-Ecke, Hinweis py1c 7.11.); die
    # letzte Gerade läuft schon in der Richtung, in der die Strecke weitergeht (MOB 150°: Richtung Belmont). 180° = U.
    th_g = min(180.0, max(60.0, CFG.get("u_winkel", 180.0))); k_ = max(2, math.ceil(th_g / 60.0 - 1e-6))
    phis = [math.radians(th_g * i / k_) for i in range(k_ + 1)]
    hd = lambda f_: (arr * math.cos(f_), dy * math.sin(f_))
    climb = sum(math.sin(f_) for f_ in phis[1:-1]); hz = sum(math.cos(f_) for f_ in phis[1:-1])
    Lm = abs(yt - y) / climb if climb > 1e-6 else 2 * r_
    p1x = xu - arr * max(hz, 0) * Lm if (xe_ - x) * arr > 0.5 else x + arr * (gap_ + r_)
    if (p1x - x) * arr < r_: p1x = x + arr * r_
    pts_ = [(x, y), (p1x, y)]
    for f_ in phis[1:-1]:
        h_ = hd(f_); pts_.append((pts_[-1][0] + h_[0] * Lm, pts_[-1][1] + h_[1] * Lm))
    vx_, vy_ = hd(phis[-1])
    if th_g >= 179.0:
        lb = max(lb, abs(pts_[-1][0] - xen_) if (pts_[-1][0] - xen_) * arr > 0 else lb)
    else:
        lb = CFG.get("u_rest_px", 56.0)                  # Schlussgerade nach der Ausrundung >= 40 px, sonst kurze Ecke (T7)
    pts_.append((pts_[-1][0] + vx_ * lb, pts_[-1][1] + vy_ * lb))
    d_ = _rund(pts_, r_)
    _c = MS_BRAUN if sg.get("schmal") else black if sg["id"] in GUETER else green
    D_ID.append(({"data-w": int(sg["way"])}, d_))
    out.append(f'<path d="{d_}" stroke="{_c}" stroke-width="{1.6 if sg["id"] in GUETER else 3.6}" stroke-linecap="round" fill="none" data-u="1"/>')
    xen, yen = pts_[-1]
    PORTS.append(dict(kind="side", x=xen, y=yen, dx=-arr, dy=(dy if th_g < 179.0 else 0), vx=round(vx_, 4), vy=round(vy_, 4), u=True, ref=exit_ref(sg), town=exit_town(sg, n),
                      bearing=port_bearing(sg, n), lat=LL[n][0], lon=LL[n][1], pax=sg["pax"], **({"gueter": True} if sg["id"] in GUETER else {}), way=sg["way"], **{k_: v_ for k_, v_ in _herkunft(sg, n).items() if k_ != "way"}))
    EXITS.append((xen - arr * 10, yen + (-14 if dy < 0 else 30), exit_ref(sg), "end" if arr > 0 else "start", exit_town(sg, n)))
    if sg["id"] in GUETER: GUETER_LBL.add((exit_ref(sg), exit_town(sg, n))); out.append(_gueter_pfeil(xen, yen, math.atan2(vy_, vx_)))
    U_INFO.append(dict(x=x, y=y, yt=yt, arr=arr, dy=dy, n=n, winkel=th_g))
# R5b (2.12.2026, REGELN 2.5 «Kreuzungsort nach OSM» / 2.7, Daniel zu Rothrist Ost: 450 nach Olten über die 453, «Lücke genau
# dort, wo OSM-layer sich unterscheiden»): ein seitlicher Abgang, der in OSM ein gezeichnetes Gleis ohne gemeinsamen Knoten
# kreuzt, kreuzt es im Plan auf dem gezeichneten Stück genau dieses Ways (nicht auf dem Nachbarstück mit anderer Ebene) –
# der Abgang läuft dazu auf seiner Ebene weiter und steigt erst so spät, dass die Schräge dort durchgeht (nur später, nie
# früher; nur wenn die Ebene bis dorthin frei ist). Abgänge derselben Strecke zur selben Seite (Bündel) steigen parallel im
# Abstand ihrer Ebenen (Querabstand = Ebenenabstand davor). Der Warp gibt dem gekreuzten Stück Platz für alle Schrägen
# (SIDE_KREUZ_REQ). cfg «abgang_kreuzort» (Standard an).
SIDE_SHIFT = {}; SIDE_KREUZ = []; SIDE_KREUZ_REQ = []; SIDE_LPLUS = {}; SIDE_LKREUZ = {}
if CFG.get("abgang_kreuzort", True) and SIDE:
    try:
        from shapely.geometry import LineString as _LSk
        _TANk = math.tan(math.radians(CFG.get("sw_angle", 60))); _mk = CFG.get("abgang_kreuz_rand_px", 5.0)
        def _wgeo(w_):
            q_ = [P[m_] for m_ in ways[w_]["nodes"] if m_ in P] if w_ in ways else []
            return _LSk(q_) if len(q_) > 1 else None
        def _lag(t_):
            try: lay_ = float(t_.get("layer", 0) or 0)
            except ValueError: lay_ = 0.0
            return lay_ + (1 if t_.get("bridge") not in (None, "no") else 0) - (1 if t_.get("tunnel") not in (None, "no") else 0)
        # gezeichnete waagrechte Stücke: (y, xa, xb, sg)
        _hor = []
        for s2 in segs:
            if not s2["flat"] or s2["id"] not in seglane: continue
            a_, b_ = s2["nodes"][0], s2["nodes"][-1]
            if a_ not in SD or b_ not in SD: continue
            xa_, xb_ = sorted((xpos(a_, s2["s0"]), xpos(b_, s2["s1"])))
            _hor.append((Y(seglane[s2["id"]]), xa_, xb_, s2))
        _soll = {}
        for k_, (x, y, end, dy, sg, n) in enumerate(SIDE):
            if n in U_ABGANG or sg["way"] in ZEICHNEN_PORT: continue
            dx_ = -(1 - 2 * end)
            # auch die nächsten Ways desselben Gleises auf der Ebene des Abgangs: Killwangen 698 kreuzt die 710 erst auf der Brücke
            # hinter dem Tunnelende, gezeichnet liegt dieses Stück schon auf der Seite, von der der Abgang kommt (RG2, 25.12.2026)
            kette_ = [sg]; m_ = sg["nodes"][0 if end else -1]
            for _ in range(4):
                nx_ = [s3 for s3 in segs if m_ in (s3["nodes"][0], s3["nodes"][-1]) and s3 not in kette_]
                if len(nx_) != 1 or nx_[0]["tags"].get("ref") != sg["tags"].get("ref") \
                        or any(q_ not in SD or abs(ypos(q_) - y) > 0.5 for q_ in (nx_[0]["nodes"][0], nx_[0]["nodes"][-1])): break
                kette_.append(nx_[0]); m_ = nx_[0]["nodes"][0] if nx_[0]["nodes"][-1] == m_ else nx_[0]["nodes"][-1]
            # nur wo der normale Abgangsstrich (105 px) nicht über das gekreuzte Gleis hinausreicht (Aarau 540 unter der 650: er reicht)
            if not any((h_[0] - y) * dy > 105 * 0.866 - CFG["lane_px"] / 2 and _wgeo(s1_["way"]) is not None and _wgeo(h_[3]["way"]) is not None
                       and _wgeo(s1_["way"]).crosses(_wgeo(h_[3]["way"])) for h_ in _hor for s1_ in kette_[1:]): kette_ = [sg]
            x_req = x
            for (y2_, xa_, xb_, s2), s1 in ((h_, s1_) for h_ in _hor for s1_ in kette_):
                g_ = _wgeo(s1["way"])
                if g_ is None or (y2_ - y) * dy < 1 or s2["way"] == s1["way"]: continue
                if set(ways.get(s2["way"], {}).get("nodes", [])) & set(ways[s1["way"]]["nodes"]): continue
                g2_ = _wgeo(s2["way"])
                if g2_ is None or not g_.crosses(g2_): continue
                if s1 is not sg: SIDE_LKREUZ[k_] = max(SIDE_LKREUZ.get(k_, 0.0), abs(y2_ - y))
                xc_ = x_req + dx_ * abs(y2_ - y) / _TANk
                lo_, hi_ = xa_ + _mk, xb_ - _mk
                SIDE_KREUZ.append(dict(k=k_, way=s1["way"], ueber=s2["way"], y=y2_, xa=xa_, xb=xb_,
                                       niveau=(_lag(s1["tags"]), _lag(s2["tags"]))))
                if dx_ > 0 and xc_ < lo_: x_req = lo_ - abs(y2_ - y) / _TANk
                if dx_ < 0 and xc_ > hi_: x_req = hi_ + abs(y2_ - y) / _TANk
            _soll[k_] = x_req
        # Bündel: Abgänge derselben Strecke (ref, Ziel) zur selben Seite, Starts höchstens 3 Ebenen und 120 px auseinander
        _grp = collections.defaultdict(list)
        for k_ in _soll:
            x, y, end, dy, sg, n = SIDE[k_]
            _grp[(end, dy, exit_ref(sg), exit_town(sg, n))].append(k_)
        _mit_kreuz = {k_["k"] for k_ in SIDE_KREUZ}
        for (end, dy, _r, _t), ks_ in _grp.items():
            # Bündel ausrichten, wo ein Abgang ein Gleis kreuzt (R5b) – seit 21.12.2026 (T0 Parallel, Daniel smkw Giesshübel 712
            # Richtung Adliswil «nicht parallel», REGELN 2.6/2.7) auch ohne Kreuzung: parallele Abgänge knicken nicht auf derselben
            # Querlinie, jedes Gleis bekommt seinen Steigpunkt im Querabstand seiner Ebene (Gehrung)
            if len(ks_) < 2: continue
            dx_ = -(1 - 2 * end)
            ks_ = sorted(ks_, key=lambda k_: -dy * SIDE[k_][1])          # zuerst das Gleis auf der Seite, zu der der Abgang geht
            if max(SIDE[k_][1] for k_ in ks_) - min(SIDE[k_][1] for k_ in ks_) > 3.1 * CFG["lane_px"]: continue
            if max(_soll[k_] for k_ in ks_) - min(_soll[k_] for k_ in ks_) > 120: continue
            # vorne liegendes Gleis so spät, dass jedes folgende Gleis nicht früher als gefordert steigt
            off_ = [0.0]
            for a_, b_ in zip(ks_, ks_[1:]): off_.append(off_[-1] + abs(SIDE[b_][1] - SIDE[a_][1]) / _TANk)
            x0_ = max((dx_ * (_soll[k_] - dx_ * o_) for k_, o_ in zip(ks_, off_))) * dx_
            for k_, o_ in zip(ks_, off_): _soll[k_] = x0_ + dx_ * o_
        # REGELN 2.7 (F4, Solothurn 415/421): auch zwei Abgänge verschiedener Strecken, die auf benachbarten Ebenen nebeneinander zur selben
        # Seite knicken, behalten danach ihren Querabstand. Das vordere oder das hintere Gleis (mit seinem Bündel) steigt etwas später.
        neben_ = set()
        for ka_ in _soll:
            for kb_ in _soll:
                (_, ya_, ea_, da_, _, _), (_, yb_, eb_, db_, _, _) = SIDE[ka_], SIDE[kb_]
                ga_, gb_ = (next(g_ for g_, v_ in _grp.items() if k_ in v_) for k_ in (ka_, kb_))
                if (ea_, da_) != (eb_, db_) or ga_ == gb_ or not 1 < (ya_ - yb_) * da_ < 1.1 * CFG["lane_px"]: continue
                if (set(_grp[ga_]) | set(_grp[gb_])) & _mit_kreuz: continue
                dx_ = -(1 - 2 * ea_)
                fehlt_ = dx_ * (_soll[kb_] - _soll[ka_]) - abs(ya_ - yb_) / _TANk          # > 0: hinteres Gleis (b) steigt zu spät
                if not 1 < abs(fehlt_) < 1.5 * CFG["lane_px"]: continue
                for k_ in _grp[ga_ if fehlt_ > 0 else gb_]: _soll[k_] += dx_ * abs(fehlt_); neben_.add(k_)
        # Ebene bis zum neuen Steigpunkt frei? sonst bleibt der Abgang, wo er war
        for k_, xs_ in _soll.items():
            x, y, end, dy, sg, n = SIDE[k_]
            dx_ = -(1 - 2 * end)
            if (xs_ - x) * dx_ < 0.5: continue
            lo_, hi_ = sorted((x, xs_))
            if any(abs(y2_ - y) < 0.5 and s2 is not sg and min(xb_, hi_ + 3) - max(xa_, lo_ - 3) > 1 and
                   not (k_ in neben_ and (xa_ >= x - 1.5 if dx_ < 0 else xb_ <= x + 1.5)) and   # Gleis hinter dem Steigpunkt belegt die Ebene nicht
                   not ({s2["nodes"][0], s2["nodes"][-1]} & {sg["nodes"][0], sg["nodes"][-1]})
                   for y2_, xa_, xb_, s2 in _hor):
                print(f"R5b Abgang Way {sg['way']}: Ebene bis x {xs_:.0f} belegt, Kreuzungsort nicht verschoben"); continue
            SIDE_SHIFT[k_] = xs_
        # Enden des Bündels auf einer Querlinie (21.12.2026, smkw): die Schräge eines früher steigenden Gleises wird so viel
        # länger, dass alle Abgänge gleich weit hinausreichen (sonst Versatz der Pfeilenden bzw. Ports im Regionalplan)
        for (end, dy, _r, _t), ks_ in _grp.items():
            if len(ks_) < 2 or len({SIDE[k_][1] for k_ in ks_}) < len(ks_): continue
            if set(ks_) & _mit_kreuz: continue          # Bündel mit Kreuzung (R5b, abgenommene Pläne Rothrist/Aarburg) wie bisher
            dx_ = -(1 - 2 * end); ux_, uy_ = dx_ * 0.5, dy * 0.866
            pr_ = {k_: SIDE_SHIFT.get(k_, SIDE[k_][0]) * ux_ + SIDE[k_][1] * uy_ for k_ in ks_}
            # bis 4,5 Ebenen (vorher 3): Aarau West 540, ein Gleis taucht unter der 650 durch und endete gleich dahinter (Hinweis 72ah)
            if max(pr_.values()) - min(pr_.values()) > 4.5 * CFG["lane_px"]: continue
            for k_ in ks_: SIDE_LPLUS[k_] = max(pr_.values()) - pr_[k_]
        for kz_ in SIDE_KREUZ:
            xs_ = SIDE_SHIFT.get(kz_["k"], SIDE[kz_["k"]][0]); x, y, end, dy, sg, n = SIDE[kz_["k"]]
            kz_["x"] = xs_ + (-(1 - 2 * end)) * abs(kz_["y"] - y) / _TANk
        # Warp: das gekreuzte Stück braucht Platz für alle Schrägen, die es kreuzen (Bündel im Querabstand)
        _jw = collections.defaultdict(list)
        for kz_ in SIDE_KREUZ: _jw[kz_["ueber"]].append(kz_)
        for w_, L_ in _jw.items():
            s2 = next((s for s in segs if s["way"] == w_ and s["flat"]), None)
            if s2 is None: continue
            need_ = (len(L_) - 1) * CFG["lane_px"] / math.sin(math.radians(CFG.get("sw_angle", 60))) + 2 * _mk + 4
            SIDE_KREUZ_REQ.append((s2["s0"], s2["s1"], need_, 2.0))
        if SIDE_SHIFT or SIDE_KREUZ:
            print("R5b Abgang-Kreuzort:", [(SIDE[k_][4]["way"], round(SIDE[k_][0]), round(v_)) for k_, v_ in SIDE_SHIFT.items()],
                  [(k_["way"], k_["ueber"], round(k_["x"]), round(k_["xa"]), round(k_["xb"])) for k_ in SIDE_KREUZ])
    except Exception as _e:
        print("R5b Abgang-Kreuzort: Fehler", _e)
for _k_side, (x, y, end, dy, sg, n) in enumerate(SIDE):
    if n in U_ABGANG:
        _u_abgang(x, y, end, dy, sg, n); continue
    _fil = False
    if _k_side in SIDE_SHIFT:
        # Abgang läuft auf seiner Ebene bis zum Steigpunkt weiter, ausgerundet in die Schräge (R5b)
        _xs = SIDE_SHIFT[_k_side]; dx_ = -(1 - 2 * end); r_ = 9.0
        x0_ = x
        xf_, yf_ = _xs + dx_ * 0.5 * r_, y + dy * 0.866 * r_
        _dz = f"M{x0_:.1f},{y:.1f}H{_xs - dx_ * r_:.1f}Q{_xs:.1f},{y:.1f} {xf_:.1f},{yf_:.1f}"
        D_ID.append(({"data-w": int(sg["way"])}, _dz))
        out.append(f'<path d="{_dz}" stroke="{black if sg["id"] in GUETER else green}" stroke-width="{1.6 if sg["id"] in GUETER else 3.6}" fill="none"/>')
        x, y = xf_, yf_; _fil = True
        NETZ_X[n] = _xs - dx_ * r_   # Netzmodell: Abgangsknoten am Beginn der gezeichneten Ausrundung (auf der Linie; HT wie gezeichnet)
    if sg["way"] in ZEICHNEN_PORT:
        x, y = ZEICHNEN_PORT[sg["way"]]; _fil = True
    # REGELN 4.5 (RG4 27.12.2026, Mägenwil 646): im Regionalplan geht ein Abgang, der erst am Planrand auf eigener Ebene neben den
    # Streckengleisen abbiegt, gerade hinaus. Die Strecke biegt dort ab, wo sie die andere Portgerade trifft; mit 60° am Planrand zeigte sie
    # vom Ziel weg und kreuzte die Hauptstrecke zweimal ohne Grund.
    if ARGS.bare and not _fil:
        _er = [p_ for p_ in PORTS if p_["kind"] == "edge" and p_["dx"] == -(1 - 2 * end)]
        if len(_er) > 1 and all(abs(p_["x"] - x) < 3 and abs(p_["y"] - y) > 0.8 * CFG["lane_px"] for p_ in _er):
            PORTS.append(dict(kind="edge", x=x, y=y, dx=-(1 - 2 * end), dy=0, ref=exit_ref(sg), town=exit_town(sg, n), bearing=port_bearing(sg, n), lat=LL[n][0], lon=LL[n][1], pax=sg["pax"],
                              **({"gueter": True} if sg["id"] in GUETER else {}), way=sg["way"], **{k_: v_ for k_, v_ in _herkunft(sg, n).items() if k_ != "way"}))
            print("Abgang am Planrand gerade hinaus:", sg["way"], PORTS[-1]["ref"]); continue
    _n_in = sg["nodes"][0 if end else -1]; _r45f = False
    if _n_in in R45_ENDE and not _fil:       # Abgang setzt die R45-Gerade durch die DKW fort (S2 Konolfingen)
        _xr, _yr, _sx, _sy = R45_ENDE[_n_in]
        if _sx == -(1 - 2 * end) and _sy == dy: x, y = _xr, _yr; _fil = True; _r45f = True
    # Regel 39: seitlicher Streckenabgang mit Ausrundung (kein harter Knick, Aarburg 451)
    if RU.get("r39", True) and not _fil:
        dx_ = -(1 - 2 * end); r_ = 9.0
        # alle geraden Stücke auf dieser Ebene, die (±1.5 px) am Abgangspunkt enden, bis zum Anfang der Ausrundung kürzen;
        # zu kurze Reststücke entfallen (sonst kurze Doppelung von Gleisen, Aarburg Gl. 1)
        pat_ = re.compile(r"M([-\d.]+),%s((?:H[-\d.]+)*)H([-\d.]+)(?=[\s\"MLQ]|$)" % re.escape(f"{y:.1f}"))
        _xe = x - dx_ * r_
        # Gerade, die am Abgangspunkt weiterläuft (durchgehendes Gleis), nicht kürzen (Ins: Lücke im Gleis nach Kerzers)
        _starts = [float(a) for a, b_ in re.findall(r"M(-?[\d.]+),%s(H-?[\d.]+)" % re.escape(f"{y:.1f}"), out[_GREEN_IDX])
                   if abs(float(a) - x) < 1.5 and (float(b_[1:]) - float(a)) * dx_ > 2]
        def _cut(m_):
            x0_, xe_ = float(m_.group(1)), float(m_.group(3))
            if abs(xe_ - x) > 1.5 or _starts: return m_.group(0)
            if m_.string[m_.end():m_.end() + 1] in ("L", "Q"): return m_.group(0)   # Gerade gehört zu einer Kurve: nicht anfassen
            # kommt das Gerade von der Seite des Abgangs her, ist es ein anderes Gleis, das hier mündet (Killwangen 356909298): bleibt
            if (x0_ - x) * dx_ > 2 * r_: return m_.group(0)
            if (_xe - x0_) * dx_ <= 0.5: return ""
            return f"M{x0_:.1f},{y:.1f}{m_.group(2)}H{_xe:.1f}"
        new_, k_ = pat_.subn(_cut, out[_GREEN_IDX])
        k_ = k_ if (new_ != out[_GREEN_IDX] or _starts) else 0
        if not k_:
            # reine Ecke: das Gleis beginnt am Abgangspunkt und läuft vom Abgang weg (Thun West, Linie 430): Anfang kürzen, ausrunden
            _ys = re.escape(f"{y:.1f}")
            pat2_ = re.compile(r"M(-?[\d.]+),%s((?:H-?[\d.]+|L-?[\d.]+,%s)+)" % (_ys, _ys))
            def _cut2(m_):
                x0_ = float(m_.group(1)); hs_ = [float(v) for v in re.findall(r"[HL](-?[\d.]+)", m_.group(2))]
                if abs(x0_ - x) > 1.5 or (hs_[-1] - x0_) * dx_ >= 0 or abs(hs_[-1] - x0_) < r_ + 2: return m_.group(0)
                return f"M{x0_ - dx_ * r_:.1f},{y:.1f}" + m_.group(2)
            new2_, k2_ = pat2_.subn(_cut2, out[_GREEN_IDX])
            if new2_ != out[_GREEN_IDX]: new_, k_ = new2_, 1
        if k_:
            out[_GREEN_IDX] = new_
            # ein Nebengleis, das genau am Abgangspunkt endet, beginnt mit der Ausrundung (26.12.2026, Biel 225: schwarzes Ende neben dem Bogen)
            out[_BLACK_IDX] = re.sub(r"M%s,%s(?=H(-?[\d.]+))" % (re.escape(f"{x:.1f}"), re.escape(f"{y:.1f}")),
                                     lambda m_: f"M{x - dx_ * r_:.1f},{y:.1f}" if (float(m_[1]) - x) * dx_ < -r_ else m_[0], out[_BLACK_IDX])
            xf_, yf_ = x + dx_ * 0.5 * r_, y + dy * 0.866 * r_
            D_ID.append(({"data-w": int(sg["way"])}, f"M{x - dx_ * r_:.1f},{y:.1f}Q{x:.1f},{y:.1f} {xf_:.1f},{yf_:.1f}"))
            out.append(f'<path d="M{x - dx_ * r_:.1f},{y:.1f}Q{x:.1f},{y:.1f} {xf_:.1f},{yf_:.1f}" stroke="{black if sg["id"] in GUETER else green}" stroke-width="{1.6 if sg["id"] in GUETER else 3.6}" fill="none"/>')
            # Verbindung, die genau im Eckpunkt beginnt (Murten Gl. 4 -> 3): Anfang auf die Ausrundung legen, sonst hängt sie
            # 2 px neben dem Abgang (Regel D. Eckenstein 20.10.: Stoss > 1 px ist ein Befund)
            _mx, _my = 0.25 * (x - dx_ * r_) + 0.5 * x + 0.25 * xf_, 0.25 * y + 0.5 * y + 0.25 * yf_
            for i_ in (_GREEN_IDX, _BLACK_IDX):          # auch Nebengleise (24.12.2026, Konolfingen 5 → 4)
                out[i_] = re.sub(r"M%s,%s(?:H%s)?(?=Q)" % (re.escape(f"{x:.1f}"), re.escape(f"{y:.1f}"), re.escape(f"{x:.1f}")),
                                 f"M{_mx:.1f},{_my:.1f}", out[i_])
            x, y = xf_, yf_; _fil = True
    L = 105 + SIDE_LPLUS.get(_k_side, 0.0)
    if _k_side in SIDE_LKREUZ: L = max(L, (SIDE_LKREUZ[_k_side] + 2.5 * CFG["lane_px"]) / 0.866)      # über das gekreuzte Gleis hinaus
    x2, y2 = x - (1 - 2 * end) * L * 0.5, y + dy * L * 0.866
    PORTS.append(dict(kind="side", x=x, y=y, dx=-(1 - 2 * end), dy=dy, ref=exit_ref(sg), town=exit_town(sg, n),
                      bearing=port_bearing(sg, n), lat=LL[n][0], lon=LL[n][1], pax=sg["pax"], **({"gueter": True} if sg["id"] in GUETER else {}), way=sg["way"], **{k_: v_ for k_, v_ in _herkunft(sg, n).items() if k_ != "way"}))
    if not ARGS.bare:
        x0_ = x if _fil or n in SIDE_INNEN else xpos(n, sg["s1"] if end else sg["s0"])
        D_ID.append(({"data-w": int(sg["way"])}, f"M{x0_:.1f},{y:.1f}L{x:.1f},{y:.1f}L{x2:.1f},{y2:.1f}"))
        out.append(f'<path d="M{x0_:.1f},{y:.1f}L{x:.1f},{y:.1f}L{x2:.1f},{y2:.1f}" stroke="{black if sg["id"] in GUETER else MS_BRAUN if SCHMAL_GEMISCHT and sg.get("schmal") else green}" stroke-width="{1.6 if sg["id"] in GUETER else 3.6}" stroke-linecap="round" fill="none"/>')
        if sg["id"] in GUETER: out.append(_gueter_pfeil(x2, y2, math.atan2(y2 - y, x2 - x)))
    EXITS.append((x2, y2 + (-40 if dy < 0 else 44), exit_ref(sg), "middle", exit_town(sg, n)))
    if sg["id"] in GUETER: GUETER_LBL.add((exit_ref(sg), exit_town(sg, n)))
    SIDE_INFO.append(dict(port=len(PORTS) - 1, exit=len(EXITS) - 1, x=x, y=y, x2=x2, y2=y2, ex=(len(out) - 1) if not ARGS.bare else None, sg=sg, n=n, r45=_r45f))

# REGELN 2.12 (25.12.2026, Oensingen Gl. 7/8 unter dem Abgang 412): liegt die Meterspur im Weg eines seitlichen Abgangs, rückt sie als
# Ganzes auf die Seite, auf der sie in OSM liegt
def _ms_schieben():
    global MS_YMAX
    for bk_, (von, bis, sm, dm, li_) in enumerate(_MS_BLOCK):
        xs = [p_[0] for q_ in li_ for p_ in q_]; ys = [p_[1] for q_ in li_ for p_ in q_]; dx = 0.0
        for si in SIDE_INFO:
            ux, uy = si["x2"] - si["x"], si["y2"] - si["y"]
            if abs(uy) < 1 or (min(ys) - si["y"]) * uy < 0 and (max(ys) - si["y"]) * uy < 0: continue
            xk = [si["x"] + ux * max((y_ - si["y"]) / uy, 0) for y_ in (min(ys) - 14, max(ys) + 14)]
            if max(xk) < min(xs) - 24 or min(xk) > max(xs) + 24: continue
            # Seite aus OSM: wo ist die abgehende Linie auf der Höhe (quer) der Meterspur?
            q_ = [project(xy(g_)) for w_ in ways.values() if w_["tags"].get("ref") and w_["tags"].get("ref") == ways[si["sg"]["way"]]["tags"].get("ref") for g_ in w_["geometry"]]
            links = sm < min(q_, key=lambda p_: abs(p_[1] - dm))[0] if q_ else X(sm) < si["x"]
            dx = min(dx, min(xk) - 24 - max(xs)) if links else max(dx, max(xk) + 24 - min(xs))
        # Pfeile der Normalspur ragen in das Meterspurbild (Biel Gl. 11 unter den Gleisen): weiter von der Normalspur weg
        ob_ = np.mean(ys) < Y(0) and np.mean(ys) < min(ypos(n_) for sg in segs for n_ in sg["nodes"] if n_ in home and n_ in SD) + 1
        sp_ = [y_ for x_, y_, _ in STUBS if min(xs) + dx - 12 < x_ < max(xs) + dx + 12]; dy = 0.0
        if sp_: dy = min(0.0, min(sp_) - 9 - 24 - max(ys)) if ob_ else max(0.0, max(sp_) + 9 + 24 - min(ys))
        if abs(dy) > 2 * CFG["lane_px"]: dy = 0.0             # Pfeil auf der anderen Seite der Normalspur
        if not dx and not dy: continue
        def _zahl(m_, d_): return f"{m_[1]}{float(m_[2]) + d_:.1f}"
        def _pfad(m_):
            t_ = re.sub(r"([MLQ ])(-?[\d.]+),(-?[\d.]+)", lambda k_: f"{k_[1]}{float(k_[2]) + dx:.1f},{float(k_[3]) + dy:.1f}", m_[2])
            return m_[1] + re.sub(r"(H)(-?[\d.]+)", lambda k_: _zahl(k_, dx), t_)
        for i_ in range(von, bis):
            z_ = re.sub(r'(<path d=")([^"]*)', _pfad, out[i_])
            z_ = re.sub(r'( c?x=")(-?[\d.]+)', lambda k_: _zahl(k_, dx), z_)
            out[i_] = re.sub(r'( c?y=")(-?[\d.]+)', lambda k_: _zahl(k_, dy), z_)
        for p_ in MS_PORTS:
            if p_["block"] == bk_: p_["x"] += dx; p_["y"] += dy
        if MS_YMAX is not None: MS_YMAX += max(dy, 0)
        print(f"REGELN 2.12: Meterspur gerückt um {dx:.0f}/{dy:.0f} px (seitlicher Abgang, Pfeile)")
if _MS_BLOCK: _ms_schieben()

# REGELN 2.10 (26.12.2026, Pin kqae, Biel Gl. 81 und die 225): ein seitlicher Abgang läuft über ein Stumpfgleis, das er in OSM nicht kreuzt
# (dort endet es vorher). Der Prellbock rückt auf die eigene Seite des Abgangs. Alle Pläne; die Schnitte im Innern macht _stumpf_vor_schnitt.
def _stumpf_vor_abgang():
    from shapely.geometry import LineString as _L
    linie_ = lambda w_: _L([(g_["lon"], g_["lat"]) for g_ in _NORM[w_]["geometry"]])
    for si in SIDE_INFO:
        if abs(si["y2"] - si["y"]) < 1 or si["sg"]["way"] not in _NORM: continue
        for j_, d_ in enumerate(dots):
            xd, yd = d_[:2]
            if not min(si["y"], si["y2"]) + 3 < yd < max(si["y"], si["y2"]) - 3: continue
            xc = si["x"] + (si["x2"] - si["x"]) * (yd - si["y"]) / (si["y2"] - si["y"]); r_ = 1 if xc > xd else -1          # r_: vom Prellbock ins Gleis
            pat_ = re.compile(r"M(-?[\d.]+),%s((?:H-?[\d.]+)+)(?=\s*(?:M|$|[\"]))" % re.escape(f"{yd:.1f}"))
            lim, weg_ = xd, set()
            while True:
                neu_ = {(i_, m_[0]): [float(m_[1])] + [float(v_) for v_ in m_[2][1:].split("H")] for i_, q_ in DBG for m_ in pat_.finditer(q_) if (i_, m_[0]) not in weg_}
                dran_ = [(k_, v_) for k_, v_ in neu_.items() if any(abs(x_ - lim) < 0.3 for x_ in (v_[0], v_[-1]))]
                if not dran_: break
                for k_, v_ in dran_: weg_.add(k_); lim = (max if r_ > 0 else min)([lim] + v_)
            xn = xc + r_ * CFG.get("stumpf_schnitt_px", 8.0)
            if not weg_ or (lim - xn) * r_ < 2 * CFG["lane_px"]: continue                          # kein Gleis hinter dem Abgang
            sw_ = {x["way"] for x in segs if any(x["id"] == i_ for i_, _ in weg_)}
            if any(linie_(w_).intersects(linie_(si["sg"]["way"])) for w_ in sw_ if w_ in _NORM) or not sw_ & set(_NORM): continue
            def _kurz(m_):
                v_ = [float(m_[1])] + [float(z_) for z_ in m_[2][1:].split("H")]
                a_, b_ = v_[0], v_[-1]
                if not all((x_ - xd) * r_ > -0.3 and (lim - x_) * r_ > -0.3 for x_ in (a_, b_)): return m_[0]           # anderes Gleis auf derselben Höhe
                if max((a_ - xn) * r_, (b_ - xn) * r_) <= 0: return ""
                a_, b_ = (xn if (x_ - xn) * r_ < 0 else x_ for x_ in (a_, b_))
                return f"M{a_:.1f},{yd:.1f}H{b_:.1f}"
            for i_ in (_BLACK_IDX, _GREEN_IDX): out[i_] = pat_.sub(_kurz, out[i_])
            for k_ in (True, False): svg_paths[k_] = [z_ for z_ in (pat_.sub(_kurz, z_).strip() for z_ in svg_paths[k_]) if z_]
            DBG[:] = [(i_, z_) for i_, z_ in ((i_, pat_.sub(_kurz, z_).strip()) for i_, z_ in DBG) if z_]
            D_ID[:] = [(i_, z_) for i_, z_ in ((i_, pat_.sub(_kurz, z_).strip()) for i_, z_ in D_ID) if z_]
            out[:] = [z_.replace(f'cx="{xd:.1f}" cy="{yd:.1f}"', f'cx="{xn:.1f}" cy="{yd:.1f}"') if z_.startswith("<circle") else z_ for z_ in out]
            n_ = next((n_ for n_ in stops if n_ in home and abs(ypos(n_) - yd) < 0.3 and abs(xpos(n_, SD[n_][0]) - xd) < 0.3), None)
            if n_ is not None: STUMPF_X[n_] = round(xn, 1)
            dots[j_] = (round(xn, 1),) + tuple(d_[1:])
            print(f"REGELN 2.10 Stumpfgleis endet vor dem Abgang {si['sg']['way']}: {xd:.0f}/{yd:.0f} -> {xn:.0f}")
_stumpf_vor_abgang()

def _treppe_abgang():
    """Regel W8 im Bahnhofplan (28.10.2026, Vauseyon Hinweis 8jv1: «hier braucht es doch keinen Knick / Treppenstufe»):
    Kommt ein Gleis schräg (unter 60°) aus dem Plan und läuft es vor dem seitlichen Abgang nur noch kurz waagrecht bzw.
    über eine enge Kurve weiter, ohne dass dort etwas abzweigt, wird die Schräge direkt bis zum Abgang durchgezogen.
    Anschlüsse am Knickpunkt wandern auf die Schräge (gleiche Höhe)."""
    if not RU.get("w8", True): return
    PATH = re.compile(r'<path d="([^"]*)"( stroke="(#[0-9a-f]+)"[^>]*)/>')
    def subs(d):
        return [x_ for x_ in re.split(r"(?=M)", d) if x_.strip()]
    def pts(sp):
        return [(float(a_), float(b_)) for a_, b_ in re.findall(r"(-?[\d.]+),(-?[\d.]+)", sp.replace("H", " H"))] if "H" not in sp else _hpts(sp)
    def _hpts(sp):
        P_, cur = [], None
        for c_, a_ in re.findall(r"([MLHQC])([^MLHQC]*)", sp):
            v_ = [float(z) for z in re.findall(r"-?[\d.]+", a_)]
            if c_ == "H":
                for z in v_: cur = (z, cur[1]); P_.append(cur)
            else:
                for i_ in range(0, len(v_), 2): cur = (v_[i_], v_[i_ + 1]); P_.append(cur)
        return P_
    near = lambda p_, q_: abs(p_[0] - q_[0]) < 0.6 and abs(p_[1] - q_[1]) < 0.6
    for si in SIDE_INFO:
        if si.get("r45"): continue          # Abgang ist schon die Fortsetzung der R45-Geraden (S2)
        po = PORTS[si["port"]]; e = (po["dx"] * 0.5, po["dy"] * 0.866)
        items = []                                   # (out-Index, Teilpfad-Index, Teilpfad, Farbe)
        for oi, o_ in enumerate(out):
            m_ = PATH.match(o_)
            if not m_ or 'fill="none"' not in m_.group(2) and "fill" in m_.group(2) and 'fill="none"' not in o_: continue
            for ki, sp in enumerate(subs(m_.group(1))):
                P_ = pts(sp)
                if len(P_) >= 2: items.append([oi, ki, sp, m_.group(3), P_])
        start = (si["x"], si["y"])
        R = [it for it in items if near(it[4][-1], start) and it[0] != si["ex"]]
        if len(R) != 1 or R[0][3] != green: continue
        weg = [R[0]]; cur = R[0][4][0]; K = J = None
        for _ in range(4):
            an = [it for it in items if it not in weg and it[0] != si["ex"] and (near(it[4][0], cur) or near(it[4][-1], cur))]
            # Schräge parallel zum Abgang, die hier endet?
            par = []
            for it in an:
                P_ = it[4] if near(it[4][-1], cur) else it[4][::-1]
                for a_, b_ in zip(P_, P_[1:]):
                    v_ = (b_[0] - a_[0], b_[1] - a_[1]); l_ = math.hypot(*v_)
                    if l_ > 8 and abs(v_[0] * e[1] - v_[1] * e[0]) / l_ < 0.03 and (v_[0] * e[0] + v_[1] * e[1]) > 0: par.append((it, a_, b_))
            if par and par[0][0][3] == green:
                # 26.12.2026 (Vauseyon): endet diese Schräge kurz danach waagrecht und geht es dort in derselben Richtung schräg weiter, zählt
                # die hintere Schräge – sonst bliebe zwischen den beiden eine Stufe stehen.
                it_ = par[0][0]; w_ = it_[4][-1] if near(it_[4][0], cur) else it_[4][0]; hint_ = []
                for i2_ in items:
                    if i2_ in weg or i2_ is it_ or i2_[0] == si["ex"] or i2_[3] != green or not (near(i2_[4][0], w_) or near(i2_[4][-1], w_)): continue
                    P_ = i2_[4] if near(i2_[4][-1], w_) else i2_[4][::-1]
                    hint_ += [(i2_, a_, b_) for a_, b_ in zip(P_, P_[1:]) if math.hypot(b_[0] - a_[0], b_[1] - a_[1]) > 8
                              and abs((b_[0] - a_[0]) * e[1] - (b_[1] - a_[1]) * e[0]) / math.hypot(b_[0] - a_[0], b_[1] - a_[1]) < 0.03
                              and (b_[0] - a_[0]) * e[0] + (b_[1] - a_[1]) * e[1] > 0]
                if len(hint_) == 1 and abs(w_[0] - start[0]) <= 3.5 * 24: weg.append(it_); K = w_; J = hint_[0]
                else: K = cur; J = par[0]
                break
            gr = [it for it in an if it[3] == green]
            if len(an) != 1 or len(gr) != 1: break
            weg.append(gr[0]); cur = gr[0][4][-1] if near(gr[0][4][0], cur) else gr[0][4][0]
        if K is None or abs(K[0] - start[0]) > 3.5 * 24: continue
        it_j, a_, b_ = J                              # gerades Stück der Schräge, Richtung zum Abgang
        def auf(yq):                                  # Punkt der Schräge auf Höhe yq
            t_ = (yq - a_[1]) / (b_[1] - a_[1]); return (a_[0] + t_ * (b_[0] - a_[0]), yq)
        Kp = auf(K[1]); Pp = auf(si["y"]); Ep = auf(si["y2"])
        # Schräge: Teilpfad J endet bei b_ (Ausrundung zum Knick K entfällt)
        P_j = it_j[4]; sp_j = it_j[2]
        neu_j = None
        if near(P_j[-1], K):
            i_ = sp_j.rfind(f"L{b_[0]:.1f},{b_[1]:.1f}")
            if i_ >= 0: neu_j = sp_j[:i_] + f"L{b_[0]:.1f},{b_[1]:.1f}"
            if neu_j is not None: neu_j += f"L{Pp[0]:.1f},{Pp[1]:.1f}"
        elif near(P_j[0], K):
            t_ = f"{b_[0]:.1f},{b_[1]:.1f}"; i_ = sp_j.find(t_)
            if i_ >= 0: neu_j = f"M{Pp[0]:.1f},{Pp[1]:.1f}L{t_}" + sp_j[i_ + len(t_):]
        if neu_j is None: continue
        # Änderungen in out schreiben: je out-Eintrag Teilpfade ersetzen/entfernen
        aend = {}
        for it in weg: aend.setdefault(it[0], {})[it[1]] = ""
        aend.setdefault(it_j[0], {})[it_j[1]] = neu_j
        for it in items:                              # Anschlüsse am Knick auf die Schräge
            if it in weg or it is it_j: continue
            if near(it[4][0], K) or near(it[4][-1], K):
                sp_ = it[2].replace(f"{K[0]:.1f},{K[1]:.1f}", f"{Kp[0]:.1f},{Kp[1]:.1f}").replace(f"H{K[0]:.1f}", f"H{Kp[0]:.1f}")
                # Weiche auf der Schräge ausrunden (G2): gerades Ende -> Bogen in die Schräge
                P2 = _hpts(sp_); am_ende = near(P2[-1], Kp)
                Q_ = P2[-2] if am_ende else P2[1]
                h_ = (Kp[0] - Q_[0], Kp[1] - Q_[1]); lh = math.hypot(*h_)
                if lh > 9 and re.search(r"[HL][^MHLQC]*$" if am_ende else r"^M[^HLQC]*[HL]", sp_.strip()):
                    h_ = (h_[0] / lh, h_[1] / lh); w_ = e if (e[0] * h_[0] + e[1] * h_[1]) > 0 else (-e[0], -e[1])
                    p1 = (Kp[0] - h_[0] * 7, Kp[1] - h_[1] * 7); p2 = (Kp[0] + w_[0] * 7, Kp[1] + w_[1] * 7)
                    bogen = f"Q{Kp[0]:.1f},{Kp[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
                    if am_ende: sp_ = re.sub(r"([HL])[^MHLQC]*$", f"L{p1[0]:.1f},{p1[1]:.1f}{bogen}", sp_.strip())
                    else: sp_ = f"M{p2[0]:.1f},{p2[1]:.1f}Q{Kp[0]:.1f},{Kp[1]:.1f} {p1[0]:.1f},{p1[1]:.1f}" + re.sub(r"^M[^HLQC]*", "", sp_.strip())
                aend.setdefault(it[0], {})[it[1]] = sp_
        for oi, ch_ in aend.items():
            m_ = PATH.match(out[oi]); sp_all = subs(m_.group(1))
            sp_all = [ch_.get(k_, x_) for k_, x_ in enumerate(sp_all)]
            out[oi] = f'<path d="{" ".join(x_ for x_ in sp_all if x_)}"' + out[oi][m_.end(1) + 1:]
        if si["ex"] is not None:
            out[si["ex"]] = f'<path d="M{Pp[0]:.1f},{Pp[1]:.1f}L{Ep[0]:.1f},{Ep[1]:.1f}" stroke="{green}" stroke-width="3.6" stroke-linecap="round" fill="none"/>'
        po["x"], po["y"] = round(Pp[0], 1), round(Pp[1], 1)
        ex_ = EXITS[si["exit"]]; EXITS[si["exit"]] = (Ep[0],) + tuple(ex_[1:])
        print(f"W8 Abgang {po.get('town')}: Schräge durchgezogen bis zum Abgang ({start[0]:.0f} -> {Pp[0]:.0f} px)")
_treppe_abgang()

R39B = []
def _abgang_weichen():
    """Regel 39b (28.10.2026, Vauseyon Hinweis ok5v: «weiter oben ist noch ein Mini-Stumpen auf die andere Seite»):
    Weichen kurz hinter einem seitlichen Abgang (bis 150 m entlang der Strecke) werden auf der Abgangsschräge angedeutet:
    waagrechter Stummel in Richtung des abzweigenden Gleises, Prellbock wenn es dort endet, sonst Pfeil."""
    if ARGS.bare or not RU.get("r39b", True): return
    use_ = collections.Counter(n_ for w_ in ways.values() for n_ in w_["nodes"])
    for si in SIDE_INFO:
        sg_, n_ = si["sg"], si["n"]; w_ = ways[sg_["way"]]
        if si["ex"] is None: continue
        # entlang der Strecke vom Schnittknoten nach aussen gehen (über Way-Grenzen derselben Linie)
        ref_ = w_["tags"].get("ref"); cur, prev, dist_, gef = n_, None, 0.0, []
        inn = sg_["nodes"][1] if sg_["nodes"][0] == n_ else sg_["nodes"][-2]
        prev = inn
        for _ in range(60):
            nxt = None
            for ww in ways.values():
                if cur not in ww["nodes"] or ww["tags"].get("ref") != ref_ or ww["tags"].get("service"): continue
                i_ = ww["nodes"].index(cur)
                for j_ in (i_ - 1, i_ + 1):
                    if 0 <= j_ < len(ww["nodes"]) and ww["nodes"][j_] != prev: nxt = ww["nodes"][j_]
                if nxt: break
            if nxt is None or nxt not in P or cur not in P: break
            dist_ += math.dist(P[cur], P[nxt]); prev, cur = cur, nxt
            if dist_ > 150: break
            for ww in ways.values():
                t_ = ww["tags"]
                if cur in ww["nodes"] and t_.get("service") in ("spur", "siding", "yard") and t_.get("railway") == "rail":
                    i_ = ww["nodes"].index(cur); j_ = i_ + 1 if i_ + 1 < len(ww["nodes"]) else i_ - 1
                    if ww["nodes"][j_] not in P: continue
                    ende = ww["nodes"][-1] if i_ == 0 else ww["nodes"][0]
                    tot = use_[ende] == 1
                    v_ = np.subtract(P[ww["nodes"][j_]], P[cur]); s_dir = project(tuple(np.add(P[cur], v_)))[0] - project(P[cur])[0]
                    gef.append((dist_, 1 if s_dir > 0 else -1, tot, ww["id"], cur))
        if not gef: continue
        m_ = re.match(r'<path d="M([-\d.]+),([-\d.]+)L([-\d.]+),([-\d.]+)"', out[si["ex"]])
        if not m_: continue
        a_ = (float(m_.group(1)), float(m_.group(2))); b_ = (float(m_.group(3)), float(m_.group(4)))
        L_ = math.dist(a_, b_)
        for k_, (d_, dx_, tot, wid, kn_) in enumerate(gef[:3]):
            t_ = min(0.75, 0.25 + 0.2 * k_ + d_ / 600)
            q_ = (a_[0] + (b_[0] - a_[0]) * t_, a_[1] + (b_[1] - a_[1]) * t_)
            u_ = ((b_[0] - a_[0]) / L_, (b_[1] - a_[1]) / L_)
            if u_[0] * dx_ < 0: u_ = (-u_[0], -u_[1])
            c_ = (q_[0] + u_[0] * 7, q_[1] + u_[1] * 7); h_ = (c_[0] + dx_ * 7, c_[1]); e_ = (c_[0] + dx_ * 24, c_[1])
            D_ID.append(({"data-w": int(ww["id"])}, f"M{q_[0]:.1f},{q_[1]:.1f}Q{c_[0]:.1f},{c_[1]:.1f} {h_[0]:.1f},{h_[1]:.1f}L{e_[0]:.1f},{e_[1]:.1f}"))
            out.append(f'<path d="M{q_[0]:.1f},{q_[1]:.1f}Q{c_[0]:.1f},{c_[1]:.1f} {h_[0]:.1f},{h_[1]:.1f}L{e_[0]:.1f},{e_[1]:.1f}" stroke="{black}" stroke-width="1.6" fill="none"/>')
            if tot: out.append(f'<circle cx="{e_[0]:.1f}" cy="{e_[1]:.1f}" r="3.2" fill="{black}"/>')
            else: out.append(f'<path d="M{e_[0]:.1f},{e_[1] - 4:.1f}L{e_[0] + 9 * dx_:.1f},{e_[1]:.1f}L{e_[0]:.1f},{e_[1] + 4:.1f}Z" fill="{black}"/>')
            print(f"R39b Abgang {PORTS[si['port']].get('town')}: Weiche {d_:.0f} m hinter dem Planrand angedeutet (Way {wid})")
            R39B.append(dict(osm=int(kn_), way=int(wid), x=round(q_[0], 1), y=round(q_[1], 1)))     # Netzmodell: angedeutete Weiche (HT, V4e)
_abgang_weichen()

# REGELN 2.10 (Daniel 26.12.2026: «immer wieder … Abstand Prellbock zu Gleis sehr knapp»): Schlusskontrolle. Die Stumpen bekommen ihre Länge,
# bevor Schrägen begradigt, DKW ausgerichtet und Abgänge gezeichnet sind; hier, am fertigen Plan, rückt ein Prellbock längs auf seinem Gleis,
# bis zwischen seinem Rand und dem Rand jedes fremden Gleises PRELLBOCK_LUFT px frei sind. Gemessen wird Rand zu Rand, nicht zur Gleismitte.
PRELLBOCK_LUFT = 6.0
def _prellbock_luft():
    from svgpathtools import parse_path as _ppl
    W_ = re.compile(r'<path d="([^"]*)" stroke="(#[0-9a-f]+)" stroke-width="([\d.]+)"')
    farben_ = {green, black} | {m_[2] for o_ in out for m_ in [W_.match(o_)] if m_ and "opacity" not in o_ and float(m_[3]) in (1.6, 3.6)}
    def _punkte():
        P_ = []
        for o_ in out:
            m_ = W_.match(o_)
            if not m_ or "opacity" in o_ or "transform" in o_ or m_[2] not in farben_: continue
            for t_ in re.split(r"(?=M)", m_[1]):
                if not t_.strip(): continue
                try: pp_ = _ppl(t_)
                except Exception: continue
                for g_ in pp_:
                    L_ = abs(g_.end - g_.start)
                    if L_ < 0.01: continue
                    n_ = max(2, int(L_ / 1.5) + 1); q_ = np.array([g_.point(k_ / n_) for k_ in range(n_ + 1)])
                    P_.append(np.column_stack([q_.real, q_.imag, np.full(len(q_), float(m_[3]) / 2)]))
        return np.vstack(P_) if P_ else np.zeros((0, 3))
    def _ende(d_, xd, yd, xn=None):
        """Teilpfade, die waagrecht am Prellbock enden: ohne xn der nächste Punkt auf dem eigenen Gleis, mit xn der geänderte Pfad."""
        neu_, nah_ = [], []
        for t_ in re.split(r"(?=M)", d_):
            z_ = t_.strip(); f_ = r"(-?[\d.]+)"
            a_ = re.match(r"M%s,%s(?:H%s|L%s,%s)(?![\d.])" % ((f_,) * 5), z_)
            if a_ and abs(float(a_[1]) - xd) < 0.3 and abs(float(a_[2]) - yd) < 0.3 and (a_[3] or abs(float(a_[5]) - yd) < 0.3):
                nah_.append(float(a_[3] or a_[4]))
                if xn is not None: t_ = t_.replace(f"M{a_[1]},{a_[2]}", f"M{xn:.1f},{a_[2]}", 1)
            else:
                b_ = re.search(r"(?:(?:^M|[HL ])%s(?:,%s)?)(?:H%s|L%s,%s)$" % ((f_,) * 5), z_)
                e_ = b_ and float(b_[3] or b_[4]); ye_ = b_ and (float(b_[5]) if b_[5] else float(b_[2]) if b_[2] else None)
                if b_ and abs(e_ - xd) < 0.3 and ye_ is not None and abs(ye_ - yd) < 0.3 and (b_[3] or b_[2] and abs(float(b_[2]) - yd) < 0.3):
                    nah_.append(float(b_[1]))
                    if xn is not None:
                        k_ = z_.rfind("H" if b_[3] else "L"); t_ = z_[:k_] + (f"H{xn:.1f}" if b_[3] else f"L{xn:.1f},{b_[5]}") + (" " if t_[-1:] == " " else "")
            neu_.append(t_)
        return nah_ if xn is None else "".join(neu_)
    for o0_ in [o_ for o_ in out if o_.startswith("<circle")]:
        c_ = re.match(r'<circle cx="(-?[\d.]+)" cy="(-?[\d.]+)" r="([\d.]+)"', o0_)
        if not c_ or float(c_[3]) < 2.5: continue
        xd, yd, r_ = map(float, c_.groups()); Q_ = _punkte()
        Q_ = Q_[(abs(Q_[:, 0] - xd) < 60) & (abs(Q_[:, 1] - yd) < 40)]
        eig_ = abs(Q_[:, 1] - yd) < 1.2; F_ = Q_[~eig_]                              # eigene Höhe = eigenes Gleis und was dort einmündet
        luft_ = lambda x_: float((np.hypot(F_[:, 0] - x_, F_[:, 1] - yd) - F_[:, 2]).min() - r_) if len(F_) else 99.0
        l0_ = luft_(xd)
        if l0_ >= PRELLBOCK_LUFT: continue
        nah_ = [n_ for o_ in out for m_ in [W_.match(o_)] if m_ and m_[2] in farben_ for n_ in _ende(m_[1], xd, yd)]
        nah_ = [n_ for n_ in nah_ if abs(n_ - xd) > 0.3]
        if not nah_ or len({n_ > xd for n_ in nah_}) > 1: continue
        ri_ = 1 if nah_[0] > xd else -1; spiel_ = min(abs(n_ - xd) for n_ in nah_)                # ri_: vom Prellbock ins eigene Gleis
        # das Gleis kann aus mehreren kurzen Stücken bestehen: bis zur ersten Weiche oder Schräge rücken sie zusammen
        ni_ = next((n_ for n_ in stops if n_ in home and n_ in SD and abs(ypos(n_) - yd) < 0.3 and abs(STUMPF_X.get(n_, xpos(n_, SD[n_][0])) - xd) < 0.3), None)
        kette_, alt_ = [xd], None
        while ni_ is not None:
            g_ = [x_ for x_ in segs if x_ is not alt_ and ni_ in (x_["nodes"][0], x_["nodes"][-1])]
            if len(g_) != 1: break
            alt_ = g_[0]; ni_ = alt_["nodes"][-1] if alt_["nodes"][0] == ni_ else alt_["nodes"][0]
            if ni_ not in home or ni_ not in SD or abs(ypos(ni_) - yd) > 0.3 or sum(1 for x_ in segs if ni_ in (x_["nodes"][0], x_["nodes"][-1])) != 2: break
            xk_ = round(xpos(ni_, SD[ni_][0]), 1)
            weiter_ = [abs(n_ - xk_) for o_ in out for m_ in [W_.match(o_)] if m_ and m_[2] in farben_ for n_ in _ende(m_[1], xk_, yd) if (n_ - xk_) * ri_ > 0.3]
            if (xk_ - kette_[-1]) * ri_ <= 0 or not weiter_: break
            kette_.append(xk_); spiel_ = min(weiter_)
        gleich_ = [q_ for q_ in Q_[eig_][:, 0] if (q_ - xd) * ri_ < -1]                            # was in der Verlängerung auf derselben Höhe liegt
        kand_ = [xd + ri_ * v_ for v_ in np.arange(0.5, spiel_ - 6, 0.5)] + [xd - ri_ * v_ for v_ in np.arange(0.5, 24.5, 0.5)
                 if not any(abs(q_ - xd) < v_ + r_ + PRELLBOCK_LUFT for q_ in gleich_)]
        # nie über ein anderes Gleis hinweg verlängern
        quer_ = [q_ for q_ in F_[abs(F_[:, 1] - yd) < 1.6 + F_[:, 2]][:, 0] if (q_ - xd) * ri_ < 0]
        gut_ = [x_ for x_ in kand_ if luft_(x_) >= PRELLBOCK_LUFT and not any((q_ - x_) * ri_ > 0 for q_ in quer_)]
        if not gut_:
            print(f"REGELN 2.10 Prellbock {xd:.0f}/{yd:.0f}: nur {l0_:.1f} px Luft, kein Platz zum Rücken (Spiel {spiel_:.0f} px)"); continue
        xn = min(gut_, key=lambda x_: abs(x_ - xd))
        def _ruck(z_):
            for x_ in (reversed(kette_) if (xn - xd) * ri_ > 0 else kette_[:1]): z_ = _ende(z_, x_, yd, x_ + xn - xd)
            return z_
        for i_, o_ in enumerate(out):
            m_ = W_.match(o_)
            if m_ and m_[2] in farben_: out[i_] = o_.replace(m_[1], _ruck(m_[1]), 1)
            elif o_ == o0_: out[i_] = o_.replace(f'cx="{c_[1]}"', f'cx="{xn:.1f}"', 1)
        for k_ in (True, False): svg_paths[k_] = [_ruck(z_) for z_ in svg_paths[k_]]
        DBG[:] = [(i_, _ruck(z_)) for i_, z_ in DBG]; D_ID[:] = [(i_, _ruck(z_)) for i_, z_ in D_ID]
        for n_ in stops:
            if n_ in home and n_ in SD and abs(ypos(n_) - yd) < 0.3 and abs(STUMPF_X.get(n_, xpos(n_, SD[n_][0])) - xd) < 0.3: STUMPF_X[n_] = round(xn, 1)
        dots[:] = [(round(xn, 1),) + tuple(d_[1:]) if abs(d_[0] - xd) < 0.3 and abs(d_[1] - yd) < 0.3 else d_ for d_ in dots]
        print(f"REGELN 2.10 Prellbock {xd:.0f}/{yd:.0f} -> {xn:.0f}: {l0_:.1f} -> {luft_(xn):.1f} px Luft zum Nachbargleis")
_prellbock_luft()
UEBER_AUTO = []
T4_TUNNEL = set()        # Tunnel-Ways, die T4 als Unterführung (Lücke + Portale) zeichnet (Portale an OSM-Stelle lassen sie aus)
def _t4_auto():
  if CFG.get("ueber_auto", not ZEICHNEN_UEBER) and RU.get("t4_auto", True):
      from shapely.geometry import LineString as _LSu, Point as _PTu
      from svgpathtools import parse_path as _ppu
      _sgid = {x_["id"]: x_ for x_ in segs}
      def _lev(t_): return (1 if t_.get("bridge") not in (None, "no") else 0) - (1 if t_.get("tunnel") not in (None, "no") else 0) + float(t_.get("layer", 0) or 0)
      _pl = []
      for sid_, d_ in DBG:
          sg_ = _sgid.get(sid_)
          if sg_ is None: continue
          try:
              for sub_ in _ppu(d_).continuous_subpaths():
                  L_ = sub_.length()
                  if L_ < 6: continue
                  pts_ = [(sub_.point(sub_.ilength(t_ * L_)).real, sub_.point(sub_.ilength(t_ * L_)).imag) for t_ in np.linspace(0, 1, max(3, int(L_ / 3)))]
                  _pl.append((sg_, _LSu(pts_)))
          except Exception: pass
      # R5 (2.12.2026, Rothrist–Born, REGELN 2.5): die Zuleitung eines seitlichen Abgangs (Weiche → Abgangspunkt, im
      # grünen/schwarzen Gleispfad ohne eigenes Segment) gehört zum Abgang – auch im bare-Plan (Regionalplan), wo der
      # Abgang selbst von netz_lage gezeichnet wird. Sonst sieht T4 Kreuzungen auf der Zuleitung nicht (Linie 450 über 453).
      _PATHu = re.compile(r'<path d="([^"]*)" stroke="(#[0-9a-f]+)"')
      for si_ in SIDE_INFO:
          for oi_, o_ in enumerate(out):
              if oi_ == si_.get("ex"): continue
              m_ = _PATHu.match(o_)
              if not m_ or m_.group(2) not in (green, black): continue
              for sp_ in re.split(r"(?=M)", m_.group(1)):
                  if not sp_.strip(): continue
                  try:
                      pp_ = _ppu(sp_)
                      if pp_.length() < 6: continue
                      e0_, e1_ = pp_.start, pp_.end
                      if min(abs(e0_ - complex(si_["x"], si_["y"])), abs(e1_ - complex(si_["x"], si_["y"]))) > 0.8: continue
                      if abs(e0_.imag - e1_.imag) < 1: continue          # waagrechtes Gleisstück, keine Zuleitung
                      L_ = pp_.length()
                      _pl.append((si_["sg"], _LSu([(pp_.point(pp_.ilength(t_ * L_)).real, pp_.point(pp_.ilength(t_ * L_)).imag) for t_ in np.linspace(0, 1, max(3, int(L_ / 3)))])))
                  except Exception: pass
      for si_ in SIDE_INFO:                  # seitliche Abgänge (Rothrist: Linie 400 unter den Gleisen 450 durch)
          if si_.get("ex") is None: continue
          m_ = re.match(r'<path d="M(-?[\d.]+),(-?[\d.]+)L(-?[\d.]+),(-?[\d.]+)(?:L(-?[\d.]+),(-?[\d.]+))?"', out[si_["ex"]])
          if not m_: continue
          v_ = [float(t_) for t_ in m_.groups() if t_ is not None]
          pts_ = [(v_[k_], v_[k_ + 1]) for k_ in range(0, len(v_), 2)]
          pts_ = [p_ for k_, p_ in enumerate(pts_) if k_ == 0 or math.dist(p_, pts_[k_ - 1]) > 0.5]
          if len(pts_) >= 2: _pl.append((si_["sg"], _LSu(pts_)))
      # R5 (2.12.2026): «Ende» nur, wo das gezeichnete Gleis endet (nicht an Way-Grenzen); Niveau eines Stücks gilt für das
      # zusammenhängende gezeichnete Gleis bis 40 px um die Kreuzung (Rothrist: Tunnel 45838707 auf 17 px gestaucht).
      # Regel 15 (T0 20.12.2026, Aarau West: 540 im Tunnel 313264477 unter der 650 durch, im Plan ohne Lücke): ein seitlicher
      # Abgang, in den der Weg nach innen zusammengezogen wurde (LAT_CUR), trägt auch die Ways dieses Wegs – sonst sieht T4
      # die Niveautrennung nicht, die in OSM auf dem zusammengezogenen Stück liegt
      _ZUS15 = collections.defaultdict(list)
      for sg15_ in segs:
          for e15_ in (0, 1):
              nc15_ = sg15_["nodes"][-1 if e15_ else 0]
              if not sg15_.get("cut%d" % e15_) or nc15_ not in LAT_CUR: continue
              cur15_ = LAT_CUR[nc15_]; zus_ = {m_ for m_, c_ in LAT_CUR.items() if c_ == cur15_} | {cur15_}
              _ZUS15[sg15_["id"]] += [x_["way"] for x_ in segs if x_ is not sg15_ and not x_["flat"]
                                      and x_["nodes"][0] in zus_ and x_["nodes"][-1] in zus_]
      def _anschl(k_, p_):
          return [j_ for j_ in range(len(_pl)) if j_ != k_ and any(math.dist(p_, c_) < 1.5 for c_ in (_pl[j_][1].coords[0], _pl[j_][1].coords[-1]))]
      def _echtes_ende(k_, p_): return not _anschl(k_, p_)
      def _kette(k_, q_):
          """Ways des zusammenhängend gezeichneten Gleises bis 40 px um q_ (nur durchgehend, nicht über Weichen)"""
          l_ = _pl[k_][1]; t_ = l_.project(_PTu(q_)); ws_ = [_pl[k_][0]["way"]] + _ZUS15.get(_pl[k_][0]["id"], [])
          # eine Schräge aus mehreren OSM-Stücken ist als eine Linie gezeichnet und trägt den Way des ersten: alle Stücke zählen
          # (26.12.2026, Biel Ost: 265 und Gl. B21 im Tunnel unter der 410); welches Paar gilt, entscheidet die Kreuzung in OSM
          if not _pl[k_][0].get("flat"): ws_ += [x_["way"] for x_ in _pl[k_][0].get("group") or [] if x_["way"] not in ws_]
          for c_, rest_ in ((l_.coords[0], t_), (l_.coords[-1], l_.length - t_)):
              k2_, p2_, seen_ = k_, c_, {k_}
              while rest_ < 40:
                  nb_ = [j_ for j_ in _anschl(k2_, p2_) if j_ not in seen_]
                  if len(nb_) != 1: break
                  j_ = nb_[0]; seen_.add(j_); lj_ = _pl[j_][1]; ws_.append(_pl[j_][0]["way"])
                  p2_ = lj_.coords[-1] if math.dist(lj_.coords[0], p2_) < 1.5 else lj_.coords[0]
                  rest_ += lj_.length; k2_ = j_
          return ws_
      def _osm_ls(w_):
          return _LSu([(LL[n_][1], LL[n_][0]) for n_ in ways[w_]["nodes"] if n_ in LL])
      def _niveaus(i_, j_, q_):
          """Höhen der beiden gezeichneten Gleise an der Kreuzung q_: eigene Ways; sind sie gleich hoch, das Paar aus den
          beiden Gleisketten (±40 px), das sich in OSM wirklich kreuzt (Rothrist: 513 × Tunnel 45838707, gestaucht)"""
          va_, vb_ = _lev(ways[_pl[i_][0]["way"]]["tags"]), _lev(ways[_pl[j_][0]["way"]]["tags"])
          if va_ != vb_: return va_, vb_
          for wa_ in _kette(i_, q_):
              for wb_ in _kette(j_, q_):
                  if wa_ == wb_ or set(ways[wa_]["nodes"]) & set(ways[wb_]["nodes"]): continue
                  la_, lb_ = _lev(ways[wa_]["tags"]), _lev(ways[wb_]["tags"])
                  if la_ == lb_: continue
                  try:
                      if _osm_ls(wa_).crosses(_osm_ls(wb_)): return la_, lb_
                  except Exception: pass
          return va_, vb_
      _kurz = collections.defaultdict(set)           # Knoten -> kurze Verbindungen (Ways ohne Gleisnummer bis 80 m)
      for w_, z_ in ways.items():
          q_ = [P[n_] for n_ in z_["nodes"] if n_ in P]
          if z_["tags"].get("service") and sum(math.dist(a_, b_) for a_, b_ in zip(q_, q_[1:])) <= 80:
              for n_ in z_["nodes"]: _kurz[n_].add(w_)
      def _weichenstrasse(wa_, wb_):
          """Hängt die Weichenverbindung wa_ (service=crossover) über höchstens sechs kurze Verbindungen an wb_, ohne es in OSM zu kreuzen?"""
          if ways[wa_]["tags"].get("service") != "crossover" or _osm_ls(wa_).crosses(_osm_ls(wb_)): return False
          da_ = {wa_}; ziel_ = set(ways[wb_]["nodes"])
          for _ in range(6):
              da_ |= {w_ for v_ in da_ for n_ in ways[v_]["nodes"] for w_ in _kurz.get(n_, ())}
              if any(ziel_ & set(ways[v_]["nodes"]) for v_ in da_): return True
          return False
      _gesehen = set(); _TW_AUTO = {}
      for i_ in range(len(_pl)):
          sa_, la_ = _pl[i_]
          for j_ in range(i_ + 1, len(_pl)):
              sb_, lb_ = _pl[j_]
              if sa_["way"] == sb_["way"] or (sa_["way"], sb_["way"]) in _gesehen: continue
              wa_, wb_ = ways[sa_["way"]], ways[sb_["way"]]
              if set(wa_["nodes"]) & set(wb_["nodes"]): continue
              if not la_.crosses(lb_): continue
              # Schräge aus mehreren OSM-Stücken (Lenzburg 1199534200, RG4 27.12.2026): hängt ein anderes ihrer Stücke an derselben DKW
              # wie das gekreuzte Gleis, ist die Kreuzung diese DKW, auch wenn das erste Stück eine Brücke ist, ausser die Ways
              # kreuzen sich in OSM wirklich (Bern Gl. 12/13; REGELN 2.5)
              _gr = lambda s_: {n_ for x_ in ([] if s_.get("flat") else s_.get("group") or []) for n_ in ways[x_["way"]]["nodes"] if x_["way"] in ways}
              _dk = {n_ for X_, d_ in DKW_AUTO.items() for n_ in (X_, *d_["weichen"])} | {n_ for n_ in ntag if ntag[n_].get("railway:switch") in ("double_slip", "single_slip")}
              if ((_gr(sa_) & set(wb_["nodes"])) | (_gr(sb_) & set(wa_["nodes"]))) & _dk and not _osm_ls(sa_["way"]).crosses(_osm_ls(sb_["way"])): continue
              # Weichenstrasse, die in OSM über Weichen am andern Gleis hängt, ohne es zu kreuzen: eine Weiche, keine Brücke (Wettingen
              # West: die Weichen liegen auf der Limmatbrücke, nur das erste Stück der Weichenstrasse trägt bridge=yes; RG2, 25.12.2026)
              if _weichenstrasse(sa_["way"], sb_["way"]) or _weichenstrasse(sb_["way"], sa_["way"]): continue
              X_ = la_.intersection(lb_)
              for q_ in getattr(X_, "geoms", [X_]):
                  if q_.geom_type != "Point": continue
                  va_, vb_ = _niveaus(i_, j_, (q_.x, q_.y))
                  if va_ == vb_: continue
                  if min(q_.distance(_PTu(c_)) for k_, l_ in ((i_, la_), (j_, lb_)) for c_ in (l_.coords[0], l_.coords[-1]) if _echtes_ende(k_, c_)) < 10 if any(_echtes_ende(k_, c_) for k_, l_ in ((i_, la_), (j_, lb_)) for c_ in (l_.coords[0], l_.coords[-1])) else False: continue
                  ob_, un_ = ((sa_, la_), (sb_, lb_)) if va_ > vb_ else ((sb_, lb_), (sa_, la_))
                  iu_, io_ = (j_, i_) if va_ > vb_ else (i_, j_)
                  # REGELN 2.5 (Daniel 3.12.2026: «keine Brücke über Tunnel, aber dann hat das Portal gefehlt»): liegt das untere
                  # Gleis in OSM im Tunnel (und das obere nicht auf einer Brücke), Lücke mit Tunnelportalen statt Brückenflügel
                  tun_ = (RU.get("t4_portal", True)
                          and any(ways[w_]["tags"].get("tunnel") not in (None, "no") for w_ in _kette(iu_, (q_.x, q_.y)))
                          and not any(ways[w_]["tags"].get("bridge") not in (None, "no") for w_ in _kette(io_, (q_.x, q_.y))))
                  UEBER_AUTO.append((q_.x, q_.y, ob_, un_, tun_))
                  if tun_: _TW_AUTO[(q_.x, q_.y)] = {w_ for w_ in _kette(iu_, (q_.x, q_.y)) if ways[w_]["tags"].get("tunnel") not in (None, "no")}
                  if tun_: T4_TUNNEL.update(_TW_AUTO[(q_.x, q_.y)])   # REGELN 2.5 Portale: Tunnel mit Unterführungs-Symbol
                  _gesehen.add((sa_["way"], sb_["way"]))
      def _rtg(l_, q_):
          t_ = l_.project(_PTu(q_)); a_ = l_.interpolate(max(0, t_ - 6)); b_ = l_.interpolate(min(l_.length, t_ + 6))
          v_ = (b_.x - a_.x, b_.y - a_.y); n_ = math.hypot(*v_) or 1; return (v_[0] / n_, v_[1] / n_)
      # Tunnel: Kreuzungen am selben unteren Gleis bis 40 px auseinander sind ein Tunnel – eine Lücke, Portale an beiden Enden
      _tg = []
      for k_ in sorted([k_ for k_ in UEBER_AUTO if k_[4]], key=lambda k_: (k_[3][0]["way"], k_[3][1].project(_PTu(k_[0], k_[1])))):
          # derselbe OSM-Tunnel (T0 20.12.2026, Aarau West: ein Tunnel-Way unter beiden 650ern, im Plan 55 px auf der Schräge) ist
          # ein Tunnel, auch über 40 px
          if _tg and _tg[-1][-1][3][0]["way"] == k_[3][0]["way"] and (math.dist(_tg[-1][-1][:2], k_[:2]) < 40 or (
                  _TW_AUTO.get(tuple(_tg[-1][-1][:2]), set()) & _TW_AUTO.get(tuple(k_[:2]), set()))): _tg[-1].append(k_)
          else: _tg.append([k_])
      for g_ in _tg:
          su_, lu_ = g_[0][3]; wu_ = 3.6 if su_["pax"] else 1.6
          ta_ = min(lu_.project(_PTu(k_[0], k_[1])) for k_ in g_) - 10; tb_ = max(lu_.project(_PTu(k_[0], k_[1])) for k_ in g_) + 10
          def _am(t_):                           # Punkt auf dem unteren Gleis, über die Enden gerade verlängert (Gleis aus mehreren Stücken)
              if 0 <= t_ <= lu_.length: return lu_.interpolate(t_)
              c_ = lu_.coords[0] if t_ < 0 else lu_.coords[-1]; u_ = _rtg(lu_, c_); d_ = t_ if t_ < 0 else t_ - lu_.length
              return _PTu(c_[0] + u_[0] * d_, c_[1] + u_[1] * d_)
          pa_, pb_ = _am(ta_), _am(tb_)
          vv_ = [_am(t_) for t_ in np.linspace(ta_, tb_, 8)]
          out.append(f'<path d="M{vv_[0].x:.1f},{vv_[0].y:.1f}' + "".join(f"L{p_.x:.1f},{p_.y:.1f}" for p_ in vv_[1:]) + f'" stroke="#fff" stroke-width="{wu_ + 4:.1f}" fill="none"/>')
          for p_, sg_ in ((pa_, -1), (pb_, 1)):             # Portal grau wie Override «portale» (Blaupause E7), öffnet nach aussen
              u_ = _rtg(lu_, (_am(ta_ + 3) if sg_ < 0 else _am(tb_ - 3)).coords[0]); n_ = (-u_[1], u_[0]); h_ = wu_ / 2 + 4.2
              e0_ = (p_.x - n_[0] * h_, p_.y - n_[1] * h_); e1_ = (p_.x + n_[0] * h_, p_.y + n_[1] * h_)
              f0_ = (e0_[0] + u_[0] * sg_ * 5 - n_[0] * 3, e0_[1] + u_[1] * sg_ * 5 - n_[1] * 3)
              f1_ = (e1_[0] + u_[0] * sg_ * 5 + n_[0] * 3, e1_[1] + u_[1] * sg_ * 5 + n_[1] * 3)
              out.append(f'<path d="M{f0_[0]:.1f},{f0_[1]:.1f}L{e0_[0]:.1f},{e0_[1]:.1f}L{e1_[0]:.1f},{e1_[1]:.1f}L{f1_[0]:.1f},{f1_[1]:.1f}" fill="none" stroke="#8a8a8a" stroke-width="1.4" data-portal="1"/>')
          print(f"T4 automatisch: Tunnel Way {su_['way']} unter {len(g_)} Gleis(en), Portale")
      _grp = []                                   # Kreuzungen am selben oberen Gleis bis 40 px auseinander: eine Brücke
      for k_ in sorted(UEBER_AUTO, key=lambda k_: (k_[2][0]["way"], k_[2][1].project(_PTu(k_[0], k_[1])))):
          if _grp and _grp[-1][-1][2][0]["way"] == k_[2][0]["way"] and math.dist(_grp[-1][-1][:2], k_[:2]) < 40: _grp[-1].append(k_)
          else: _grp.append([k_])
      for g_ in _grp:
          for x_, y_, (so_, lo_), (su_, lu_), tun_ in g_:
              if tun_: continue                  # Tunnel-Lücke schon oben gezeichnet
              uu_ = _rtg(lu_, (x_, y_)); wu_ = 3.6 if su_["pax"] else 1.6
              out.append(f'<path d="M{x_ - uu_[0] * 10:.1f},{y_ - uu_[1] * 10:.1f}L{x_ + uu_[0] * 10:.1f},{y_ + uu_[1] * 10:.1f}" stroke="#fff" stroke-width="{wu_ + 4:.1f}"/>')
          (xa_, ya_, (so_, lo_), _, _), (xb_, yb_, _, _, _) = g_[0], g_[-1]
          uo_ = _rtg(lo_, (xa_, ya_)); wo_ = 3.6 if so_["pax"] else 1.6
          if (xb_ - xa_) * uo_[0] + (yb_ - ya_) * uo_[1] < 0: uo_ = (-uo_[0], -uo_[1])
          D_ID.append(({"data-w": int(so_["way"])}, f"M{xa_ - uo_[0] * 12:.1f},{ya_ - uo_[1] * 12:.1f}L{xb_ + uo_[0] * 12:.1f},{yb_ + uo_[1] * 12:.1f}"))
          out.append(f'<path d="M{xa_ - uo_[0] * 12:.1f},{ya_ - uo_[1] * 12:.1f}L{xb_ + uo_[0] * 12:.1f},{yb_ + uo_[1] * 12:.1f}" stroke="{green if so_["pax"] else black}" stroke-width="{wo_}" fill="none"/>')
          no_ = (-uo_[1], uo_[0])
          for sg_ in ((-1, 1) if not all(k_[4] for k_ in g_) else ()):      # über Tunnel keine Flügel (REGELN 2.5)
              o_ = wo_ / 2 + 3.5
              q0 = (xa_ - uo_[0] * 9 + no_[0] * sg_ * o_, ya_ - uo_[1] * 9 + no_[1] * sg_ * o_)
              q1 = (xb_ + uo_[0] * 9 + no_[0] * sg_ * o_, yb_ + uo_[1] * 9 + no_[1] * sg_ * o_)
              f0 = (q0[0] - uo_[0] * 3 + no_[0] * sg_ * 3, q0[1] - uo_[1] * 3 + no_[1] * sg_ * 3)
              f1 = (q1[0] + uo_[0] * 3 + no_[0] * sg_ * 3, q1[1] + uo_[1] * 3 + no_[1] * sg_ * 3)
              out.append(f'<path d="M{f0[0]:.1f},{f0[1]:.1f}L{q0[0]:.1f},{q0[1]:.1f}L{q1[0]:.1f},{q1[1]:.1f}L{f1[0]:.1f},{f1[1]:.1f}" fill="none" stroke="{black}" stroke-width="1.2"/>')
          print(f"T4 automatisch: Way {so_['way']} über {len(g_)} Gleis(e) bei ({xa_:.0f},{ya_:.0f})")
_t4_auto()
if ARGS.bare: EXITS = []
_town = {}
for e_ in EXITS:
    if e_[4]: _town.setdefault((e_[2], e_[3]), e_[4])
EXITS = [(x_, y_, r_, a_, t_ or _town.get((r_, a_))) for x_, y_, r_, a_, t_ in EXITS]
from shapely.geometry import LineString as _LS, box as _sbox
_LINES = [_LS(p_) for p_ in ZEICHNEN_LINIEN if len(p_) > 1]
from svgpathtools import parse_path as _ppl      # «_pp» ist hier schon eine Liste: die Prüfung «Schild auf Gleis» lief bis 24.12.2026 leer
# auch die seitlichen Abgänge und Kehren selbst (24.12.2026, Montreux: «Linie 121» stand auf dem Gleis der Linie 120/121)
for _d in [d_ for _, d_ in D_ID]:
    try:
        _p = _ppl(_d); _LINES.append(_LS([(_p.point(t_).real, _p.point(t_).imag) for t_ in np.linspace(0, 1, max(3, int(_p.length() / 4)))]))
    except Exception: pass
for _sid, _d in DBG + [(None, d_) for d_ in svg_paths[False] if d_ not in dict(DBG).values()] + [(None, d_) for d_ in svg_paths[True]]:
    try:
        _p = _ppl(_d); _pts = [(_p.point(t_).real, _p.point(t_).imag) for t_ in np.linspace(0, 1, max(3, int(_p.length() / 4)))]
        if len(_pts) > 1: _LINES.append(_LS(_pts))
    except Exception: pass
_LBOX = []
done = set()
# Randzone (4.11.2026): Abgang ohne Liniennummer neben einem Abgang mit Nummer und gleichem Ziel (Abstand bis 1,5 Ebenen)
# gehört ins selbe Bündel – eine Beschriftung «Linie 910 / Sagliains» statt zwei (Selfranga)
if CFG.get("randzone", False):
    for _i, (x, y, ref, anc, town) in enumerate(EXITS):
        if ref or anc == "middle": continue
        _nb = [e for e in EXITS if e[2] and e[3] == anc and e[4] == town and abs(e[1] - y) <= 1.5 * CFG["lane_px"]]
        if _nb: EXITS[_i] = (x, y, min(_nb, key=lambda e: abs(e[1] - y))[2], anc, town)
# Gruppen: gleiche Linie/Richtung/Ziel, aber nur zusammenhängende Abgänge (kein fremder Abgang dazwischen)
_LGROUPS = []
for x, y, ref, anc, town in EXITS:
    gk = (ref, anc, town)
    if gk in done: continue
    done.add(gk)
    grp = sorted([e for e in EXITS if (e[2], e[3], e[4]) == gk], key=lambda e: e[1])
    sub = [grp[0]]
    for e in grp[1:]:
        if anc != "middle" and any(o[3] == anc and (o[2], o[4]) != (ref, town) and sub[-1][1] < o[1] < e[1] for o in EXITS):
            _LGROUPS.append((gk, sub)); sub = [e]
        else: sub.append(e)
    _LGROUPS.append((gk, sub))
for (ref, anc, town), grp in _LGROUPS:
    x = grp[0][0]; y = grp[0][1]
    ys = [e[1] for e in grp]
    if anc == "middle" and len(grp) > 1:      # Bündel seitlicher Abgänge (Olten, 4 Gleise Aarau): Beschriftung mittig unter allen
        x = sum(e[0] for e in grp) / len(grp); y = max(ys)
    yy = (min(ys) + max(ys)) / 2 if anc != "middle" else y
    arrow = "←" if anc == "end" or (anc == "middle" and x < W / 2) else "→"
    t2 = (f"{arrow} {town}" if arrow == "←" else f"{town} {arrow}") if town else ""
    lines2 = [l for l in ((ref[1:] if ref.startswith("~") else f"Linie {ref}") if ref else "", t2) if l]
    lines1 = [" ".join(lines2)] if len(lines2) > 1 else lines2
    xx = x if anc == "middle" else (min if anc == "end" else max)(e[0] for e in grp)
    def _box(x0, y0, lines):
        w_ = max([len(t) for t in lines] or [0]) * 0.56 * 22; h_ = 26 * len(lines)
        xl = x0 - (w_ if anc == "end" else w_ / 2 if anc == "middle" else 0)
        top = y0 - 6 - 13 * (len(lines) - 1) - 17
        return _sbox(xl, top, xl + w_, top + h_)
    found = None
    for lines in (lines2, lines1):          # zweizeilig; wenn kein Platz: einzeilig (enge Abgänge)
        for dy_, dx_ in ((0, 0), (-28, 0), (28, 0), (-56, 0), (56, 0), (0, 40), (0, -40), (-28, 40), (-28, -40), (-84, 0), (84, 0)):
            if anc == "end" and dx_ > 0 or anc == "start" and dx_ < 0: continue
            if len(lines) == 1 and abs(dy_) > 28: continue
            bx_ = _box(xx + dx_, yy + dy_, lines)
            # am normalen Ort bleibt das Schild wie bisher; nur beim Ausweichen darf es nicht auf ein Gleis (24.12.2026)
            if (dy_ == dx_ == 0 or not any(l.intersects(bx_) for l in _LINES)) and not any(b.intersects(bx_) for b in _LBOX):
                found = (dy_, dx_, lines); break
        if found: break
    # 24.12.2026 (Montreux «Linie 121»): seitlicher Abgang ohne freien Platz: weiter weg suchen, statt auf das Gleis zu schreiben
    if not found and anc == "middle":
        for dy_, dx_ in sorted(((a_, b_) for a_ in (0, -28, 28, -56, 56, -84, 84) for b_ in (0, 60, -60, 90, -90, 120, -120)), key=lambda v_: math.hypot(*v_)):
            bx_ = _box(xx + dx_, yy + dy_, lines2)
            if not any(l.intersects(bx_) for l in _LINES) and not any(b.intersects(bx_) for b in _LBOX):
                found = (dy_, dx_, lines2); break
    dy_, dx_, lines = found or (0, 0, lines1)
    _LBOX.append(_box(xx + dx_, yy + dy_, lines))
    for k, t in enumerate(lines):
        out.append(f'<text x="{xx + dx_:.1f}" y="{yy + dy_ - 6 + 26 * k - 13 * (len(lines) - 1):.1f}" font-size="22" text-anchor="{anc}" fill="{black if (ref, town) in GUETER_LBL else green}">{t}</text>')
# Titel unterhalb aller Gleise und Beschriftungen
_ys = [Y(0)] + [e[1] + 10 for e in EXITS] + [y_ for _, y_, _ in STUBS] + ([MS_YMAX] if MS_YMAX is not None else []) + _V_EBENEN
ty = max(_ys) + 60
if not ARGS.bare:
    out.append(f'<text x="{TITLE_X:.1f}" y="{ty:.1f}" font-size="38" font-weight="700" text-anchor="middle" fill="{green}">{CFG["title"]}</text>')
_seen = set(); _pp = []
for p_ in PORTS:                     # doppelte Abgänge (zwei Ways enden im selben Randpunkt) nur einmal
    k_ = (round(p_["x"]), round(p_["y"]), p_["dx"], p_["kind"])
    if k_ in _seen: continue
    _seen.add(k_); _pp.append(p_)
PORTS = _pp
# derselbe Way zweimal am selben Rand auf gleicher Höhe (Selfranga 910: Stück vor und nach einer Weiche): nur der äusserste
_gr = {}
for p_ in PORTS:
    k_ = (p_["kind"], p_.get("way"), p_["dx"], round(p_["y"]))
    if k_ not in _gr or p_["x"] * p_["dx"] > _gr[k_]["x"] * _gr[k_]["dx"]: _gr[k_] = p_
PORTS = [p_ for p_ in PORTS if _gr[(p_["kind"], p_.get("way"), p_["dx"], round(p_["y"]))] is p_]
# Anschlüsse nur aus dem Regionalplan-Lauf (--bare) oder dem Standardlauf schreiben: ein Prüflauf mit --out in eine Zwischendatei
# (spurplan_check aus ne_zusatz_update) überschrieb sonst die Anschlüsse der bare-Fassung (Auvernier 219, Hinweis 20.10.)
if ARGS.bare or ARGS.out in (None, f"{key}_spurplan.svg"):
    json.dump(dict(ports=PORTS, pfeile=PFEILE, knoten=sorted({int(n_) for sg in segs if sg["id"] in seglane or sg["pax"] or not sg["flat"] for n_ in sg["nodes"] if int(n_) > 0}), **({"meterspur_ports": MS_PORTS, "meterspur_knoten": sorted(int(n_) for n_ in MS_KNOTEN if n_)} if MS_PORTS else {}),   # auch Schrägen von Nebengleisen (5.11., Chamby S3)
                   W=W, H=H, title=CFG["title"], x_lo=CFG["margin_x"], x_hi=W - CFG["margin_x"],
                   y_lo=CFG["margin_y"] - 40, y_hi=Y(0) + 20, ways=sorted({int(sg["way"]) for sg in segs})), open(f"{key}_ports.json", "w"))
H = max(H, ty + 30)
def _fillet_wie_gleis(fl_):
    """REGELN 1.6 (24.12.2026, Pin 1n5e Montreux, Solothurn 1100/474): die kleine Ausrundung einer DKW liegt auf den gezeichneten
    Gleisen. Ist ein Schenkel nur dünn gezeichnet, ist auch sie dünn; liegt ein Schenkel auf keinem Gleis, entfällt sie (sonst Knubbel)."""
    from shapely.geometry import LineString as _LSf, Point as _Ptf
    from svgpathtools import parse_path as _ppf
    dick_, duenn_ = [], []
    for o_ in out:
        m_ = re.match(r'<path d="([^"]*)"[^>]*?stroke="([^"]*)"[^>]*?stroke-width="(3\.6|1\.6)"', o_) if o_.startswith("<path") else None
        if not m_ or "stroke-dasharray" in o_ or "stroke-opacity" in o_: continue
        for sp_ in re.split(r"(?=M)", m_[1]):
            if not sp_.strip(): continue
            try: P_ = _ppf(sp_)
            except Exception: continue
            q_ = [z_ for sg_ in P_ for z_ in ([sg_.start, sg_.end] if type(sg_).__name__ == "Line" else [sg_.point(t_ / 8) for t_ in range(9)])]
            if len(q_) > 1: (dick_ if m_[3] == "3.6" else duenn_).append((_LSf([(z_.real, z_.imag) for z_ in q_]), m_[2]))
    neu_ = []
    for f_ in fl_:
        m_ = re.search(r'd="M(-?[\d.]+),(-?[\d.]+)Q\S+ (-?[\d.]+),(-?[\d.]+)"', f_)
        if not m_: neu_.append(f_); continue
        E_ = [_Ptf(float(m_[1]), float(m_[2])), _Ptf(float(m_[3]), float(m_[4]))]
        auf_ = lambda L_, p_: [c_ for g_, c_ in L_ if g_.distance(p_) <= 0.6]
        if not all(auf_(dick_, p_) or auf_(duenn_, p_) for p_ in E_): continue
        if 'stroke-width="3.6"' in f_ and not all(auf_(dick_, p_) for p_ in E_):
            c_ = next((q_[0] for q_ in (auf_(duenn_, p_) for p_ in E_ if not auf_(dick_, p_)) if q_), black)
            f_ = re.sub(r'stroke="[^"]*"', f'stroke="{c_}"', f_.replace('stroke-width="3.6"', 'stroke-width="1.6"'), count=1)
        neu_.append(f_)
    return neu_
DKW_FILLET = _fillet_wie_gleis(DKW_FILLET)
if DKW_FILLET:
    _gi = next((i_ for i_, o_ in enumerate(out) if f'stroke="{green}" stroke-width="3.6"/>' in o_ and o_.startswith('<path d="M')), None)
    if _gi is not None:
        _bl = [f_ for f_ in DKW_FILLET if f'stroke="{black}"' in f_]; _gr = [f_ for f_ in DKW_FILLET if f_ not in _bl]
        out[_gi:_gi] = _bl; _gi2 = _gi + len(_bl) + 1; out[_gi2:_gi2] = _gr
    else: out.extend(DKW_FILLET)
if GUETER:
    try:
        from shapely.ops import unary_union as _uu
        from shapely.geometry import Point as _sP
        from svgpathtools import parse_path as _ppg
        _gl = []
        for i_, d_ in DBG + D_ERST:
            if i_ not in GUETER: continue
            for sp_ in re.split(r"(?=M)", d_):
                if not sp_.strip(): continue
                try: _p = _ppg(sp_)
                except Exception: continue
                _q = [(_p.point(t_ / 40).real, _p.point(t_ / 40).imag) for t_ in range(41)] if _p.length() > 0 else []
                if len(_q) > 1: _gl.append(_LS(_q))
        _gz = _uu(_gl).buffer(3.0) if _gl else None
        if _gz is not None:
            _unten = []
            for k_, o_ in enumerate(list(out)):
                if not (o_.startswith('<path d="M') and f'stroke="{green}"' in o_ and 'stroke-width="3.6"' in o_): continue
                d_ = o_.split('d="', 1)[1].split('"', 1)[0]
                gr_, sw_ = [], []
                for sp_ in re.split(r"(?=M)", d_):
                    if not sp_.strip(): continue
                    try: _p = _ppg(sp_)
                    except Exception: gr_.append(sp_); continue
                    _q = [(_p.point(t_ / 30).real, _p.point(t_ / 30).imag) for t_ in range(31)] if _p.length() > 0 else []
                    # Teilpfad zu mindestens 80 % auf Güterverkehrsgleisen (Ausrundung/Rest am Ende zählt mit)
                    (sw_ if _q and sum(_gz.contains(_sP(q_)) for q_ in _q) >= 0.8 * len(_q) else gr_).append(sp_.strip())
                if sw_:
                    # schwarz unter grün (REGELN 1.21, Pin 3vkg Brugg Süd, 1.1.2027): an der Stelle des bisherigen Pfads, unter den grünen Teilen
                    out[k_] = o_.replace(f'd="{d_}"', f'd="{" ".join(gr_)}"') if gr_ else ""
                    _unten.append((k_, f'<path d="{" ".join(sw_)}" stroke="{black}" stroke-width="1.6" fill="none"/>'))
            for k_, o_ in reversed(_unten): out.insert(k_, o_)
            out = [o_ for o_ in out if o_]
    except Exception as e_:
        print("GUETER-Farbe:", e_)
# REGELN 1.7 (24.12.2026, Pins c3s3/ji58 Giesshübel 717, Solothurn): die Ausrundung eines schwarzen Abgangs liegt unter dem grünen
# Gleis, in das sie mündet («schwarz hinter grün» wie bei der DKW). Nur Pfade ohne weissen Unterstrich (keine Brücke).
_gi = next((i_ for i_, o_ in enumerate(out) if f'stroke="{green}" stroke-width="3.6"/>' in o_ and o_.startswith('<path d="M')), None)
if _gi is not None:
    _ab = [i_ for i_, o_ in enumerate(out) if i_ > _gi and re.fullmatch(r'<path d="M[^"]*Q[^"]*" stroke="%s" stroke-width="1.6" fill="none"/>' % re.escape(black), o_)
           and 'stroke="#fff"' not in out[i_ - 1]]
    _vor = [out[i_] for i_ in _ab]
    for i_ in reversed(_ab): del out[i_]
    out[_gi:_gi] = _vor
_ty = [float(v) for o_ in out if o_.startswith("<text") for v in re.findall(r' y="(-?[\d.]+)"', o_)]
_py = [float(v) for o_ in out if o_.startswith("<path") for v in re.findall(r"-?[\d.]+,(-?[\d.]+)", o_.split('d="', 1)[1].split('"', 1)[0])] if out else []
_Y0 = min(0.0, min(_ty, default=0.0) - 26, min(_py, default=0.0) - 10)   # Beschriftung/Linien oberhalb des Plans nicht abschneiden (Bern Westkopf)
if _Y0 < 0: out = [o_.replace('<rect width="100%" height="100%" fill="#fff"/>', f'<rect y="{_Y0:.0f}" width="100%" height="100%" fill="#fff"/>') for o_ in out]
out[0] = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {_Y0:.0f} {W:.0f} {H - _Y0:.0f}" width="{W:.0f}" height="{H - _Y0:.0f}" font-family="Fira Sans, Source Sans 3, Helvetica, Arial, sans-serif">'
if os.environ.get("SPUR_IDS"):        # Fehlersuche: Way-Nummern an die Gleisstücke schreiben
    _sgw = {x["id"]: x for x in segs}
    for i_, d_ in DBG:
        _n = [float(a) for a in re.findall(r"-?[\d.]+", d_)]
        if len(_n) < 4 or i_ not in _sgw: continue
        _xy = list(zip(_n[0::2], _n[1::2])); mx_, my_ = _xy[len(_xy) // 2]
        out.append(f'<text x="{mx_:.1f}" y="{my_ - 2:.1f}" font-size="7" fill="#c00">{_sgw[i_]["way"]}{"/" + str(_sgw[i_]["ref"]) if _sgw[i_].get("ref") else ""}</text>')
# ID1 (30.11.2026, REGELN Kopf «ID»): unsichtbare Schicht mit den OSM-IDs der gezeichneten Gleise und Knoten (osm_ids.py).
# Fertige Gleislinien werden abschnittsweise dem Gleisstück zugeordnet, aus dem sie gezeichnet wurden (DBG/D_ERST wie
# REGELN 1.21); Knoten mit derselben Lage wie das Netzmodell (<b>_netz.json). Zeichnung unverändert. cfg «osm_ids».
if RU.get("osm_ids", True):
    try:
        import osm_ids as _OI
        _sgw = {x["id"]: x for x in segs}
        _ref = []
        _r45_da = set()
        for i_, d_ in DBG + D_ERST:
            sg_ = _sgw.get(i_)
            if sg_ is None or not d_: continue
            if d_ in R45_TEIL:                  # gerade Kette: Teilstücke statt der ganzen Linie (einmal je Linie)
                if d_ not in _r45_da:
                    _r45_da.add(d_)
                    _ref += [({"data-w": int(_sgw[j_]["way"]), "data-gl": _sgw[j_]["tags"].get("railway:track_ref")}, q_) for j_, q_ in R45_TEIL[d_] if j_ in _sgw]
                continue
            _ref.append(({"data-w": int(sg_["way"]), "data-gl": sg_["tags"].get("railway:track_ref")}, d_))
        _ref += [(a_, d_, 1.0) for a_, d_ in D_ID if d_]
        _farb = {c_.lower() for c_ in (green, black, MS_BRAUN, MS_COL)}
        if os.environ.get("OSM_IDS_DUMP"): json.dump([[a_, d_] for a_, d_, *_ in _ref] + [[None, d_] for d_ in _OI.gleislinien(out, _farb)], open(os.environ["OSM_IDS_DUMP"], "w"))
        _ab = _OI.zuordnen(_OI.gleislinien(out, _farb), _ref)
        # REGELN 2.5 Grundsatz Portale (T0 «Portale», Daniel 20.12.2026 20:22): jedes Portal dort, wo es in OSM liegt, und in dem
        # Plan, in dessen Fenster die Stelle liegt. Portalstelle = gezeichnetes Ende eines Tunnel-Ways, an dem ein gezeichnetes
        # Gleis ohne Tunnel anschliesst (gemeinsamer OSM-Knoten). Steht dort schon eine Klammer (T4 an einer Unterführung), keine
        # zweite. Stellen derselben Richtung bis 8 px längs und 30 px quer: eine Klammer über die Gleise (Doppelspur).
        if RU.get("portale_osm", True):
            _AW = {e_["id"]: e_ for e_ in D if e_["type"] == "way"}
            _tn = lambda w_: (_AW.get(w_, {}).get("tags") or {}).get("tunnel") in ("yes", "building_passage")
            _abw = [(int(a_["data-w"]), q_) for a_, q_ in _ab if a_ and str(a_.get("data-w", "")).isdigit() and len(q_) > 1]
            _vorh = []
            for o_ in out:
                if o_.startswith("<path") and 'stroke="#8a8a8a"' in o_:
                    v_ = [float(z_) for z_ in re.findall(r"-?\d+(?:\.\d+)?", o_.split('d="', 1)[1].split('"', 1)[0])]
                    q_ = list(zip(v_[0::2], v_[1::2]))[1:-1]
                    if q_: _vorh.append((sum(p_[0] for p_ in q_) / len(q_), sum(p_[1] for p_ in q_) / len(q_)))
            _kand = []
            _gw = {w_ for w_, _ in _abw}
            _AN = collections.defaultdict(set)
            for w_ in _gw:
                if w_ in _AW:
                    for n_ in _AW[w_]["nodes"]: _AN[n_].add(w_)
            _TGC = {}
            def _tgruppe(wt_):
                """Tunnel als Ganzes: zusammenhängende Tunnel-Ways (gemeinsame Knoten) und ihre Länge in m."""
                if wt_ in _TGC: return _TGC[wt_]
                _tk = _TGC.setdefault("_knoten", None)
                if _tk is None:
                    _tk = collections.defaultdict(set)
                    for e_ in _AW.values():
                        if _tn(e_["id"]):
                            for m_ in e_.get("nodes", []): _tk[m_].add(e_["id"])
                    _TGC["_knoten"] = _tk
                gs_, neu_, lm_ = {wt_}, [wt_], 0.0
                while neu_:
                    v_ = neu_.pop(); e_ = _AW.get(v_) or {}
                    g_ = [(q_["lat"], q_["lon"]) for q_ in (e_.get("geometry") or []) if q_]
                    lm_ += sum(math.hypot((a_[0] - b_[0]) * 111320, (a_[1] - b_[1]) * 75600) for a_, b_ in zip(g_, g_[1:]))
                    for m_ in e_.get("nodes", []):
                        for x_ in _tk[m_] - gs_: gs_.add(x_); neu_.append(x_)
                for v_ in gs_: _TGC[v_] = (gs_, lm_)
                return gs_, lm_
            from shapely.geometry import LineString as _LSq, Point as _PTq
            def _npos(n_):
                if n_ not in home or n_ not in SD: return None
                return np.array([float(NETZ_X.get(n_, STUMPF_X.get(n_, xpos(n_, SD[n_][0])))), float(ypos(n_))])
            _offen_n = {n_ for n_, ws_ in _AN.items() if any(not _tn(w_) for w_ in ws_)}
            _tw_kand = {w_ for w_ in _gw if _tn(w_) and w_ in _AW} | {
                e_["id"] for e_ in _AW.values() if _tn(e_["id"]) and e_.get("nodes") and (e_.get("tags") or {}).get("railway") == "rail"
                and (e_["nodes"][0] in _offen_n or e_["nodes"][-1] in _offen_n)}
            for wt_ in sorted(_tw_kand):
                for n_ in {_AW[wt_]["nodes"][0], _AW[wt_]["nodes"][-1]}:
                    if not any(not _tn(w_) for w_ in _AN[n_]): continue           # kein gezeichnetes Gleis ohne Tunnel am Knoten
                    if any(_tn(e_["id"]) and e_["id"] != wt_ and n_ in e_["nodes"] for e_ in _AW.values()
                           if (e_.get("tags") or {}).get("railway") in ("rail", "narrow_gauge")): continue   # Tunnel läuft weiter (Weiche im Tunnel)
                    P_ = _npos(n_)
                    if P_ is None: continue
                    best_ = None
                    for w_, q_ in _abw:
                        if w_ != wt_: continue
                        for qq_ in (q_, q_[::-1]):
                            d_ = math.dist(P_, qq_[0])
                            if d_ <= 10 and (best_ is None or d_ < best_[0]): best_ = (d_, qq_)
                    if best_ is None:
                        # Tunnel-Way ohne eigene Linie in der ID-Schicht (Doppelspur: das Gleis trägt dort den Nachbar-Way): das
                        # Gleis ohne Tunnel beginnt am Knoten – Portal dort, Richtung weg von ihm
                        _bo = None
                        for w_, q_ in _abw:
                            if _tn(w_) or w_ not in _AN[n_]: continue
                            for qo_ in (q_, q_[::-1]):
                                d_ = math.dist(P_, qo_[0])
                                if d_ <= 10 and (_bo is None or d_ < _bo[0]): _bo = (d_, qo_)
                        if _tgruppe(wt_)[1] < 400: continue                       # kurze Tunnel nur ganz im Plan (unten)
                        if _bo is not None:
                            qo_ = _bo[1]; j_ = next((i_ for i_ in range(1, len(qo_)) if math.dist(qo_[i_], qo_[0]) >= 6), len(qo_) - 1)
                            u_ = np.array(qo_[0], float) - np.array(qo_[j_], float); nu_ = float(np.linalg.norm(u_))
                            if nu_ < 1e-6: continue
                            _kand.append((np.array(qo_[0], float), u_ / nu_, wt_, n_)); continue
                        continue                                                  # Tunnel-Way endet im Plan nicht an diesem Knoten
                    qq_ = best_[1]
                    # Richtung in den Tunnel: entlang der gezeichneten Tunnel-Linie; die Seite gibt OSM (Kilometrierung im Plan:
                    # nächster Knoten des Tunnel-Ways mit Lage), weil die ID-Schicht an Gleisen übereinander die Ways tauschen kann
                    j_ = next((i_ for i_ in range(1, len(qq_)) if math.dist(qq_[i_], qq_[0]) >= 6), len(qq_) - 1)
                    u_ = np.array(qq_[j_], float) - np.array(qq_[0], float)
                    _wn = _AW[wt_]["nodes"]; _wn = _wn if _wn[0] == n_ else _wn[::-1]
                    _m = next((m_ for m_ in _wn[1:] if m_ in SD and abs(SD[m_][0] - SD[n_][0]) > 5), None)
                    if _m is not None and (SD[_m][0] - SD[n_][0]) * float(u_[0]) < 0: u_ = -u_
                    nu_ = float(np.linalg.norm(u_))
                    if nu_ < 1e-6: continue
                    _kand.append((np.array(qq_[0], float), u_ / nu_, wt_, n_))
                    if os.environ.get("PORTOSMDBG"): print("PORTOSM", wt_, n_, P_.round(1), np.array(qq_[0]).round(1), (u_ / nu_).round(2))
            _t4w = set(T4_TUNNEL)
            # Im Regionalplan-Lauf (--bare) zeichnet der Regionalplan die Unterführungen an seitlichen Abgängen selbst (netz_lage
            # _abgang_kreuzungen): dieselben Tunnel wie im Bahnhofplan auslassen (Liste aus dem Standardlauf, <b>_t4tunnel.json)
            if ARGS.bare:
                try: _t4w |= set(json.load(open(f"{key}_t4tunnel.json")))
                except Exception: pass
            elif ARGS.out in (None, f"{key}_spurplan.svg"):
                json.dump(sorted(int(w_) for w_ in _t4w), open(f"{key}_t4tunnel.json", "w"))
            if _t4w:                                   # ganzer Tunnel (zusammenhängende Tunnel-Ways) der T4-Unterführung
                _tnk = collections.defaultdict(set)
                for e_ in _AW.values():
                    if _tn(e_["id"]):
                        for n_ in e_["nodes"]: _tnk[n_].add(e_["id"])
                _neu = list(_t4w)
                while _neu:
                    w_ = _neu.pop()
                    for n_ in _AW.get(w_, {}).get("nodes", []):
                        for v_ in _tnk[n_] - _t4w: _t4w.add(v_); _neu.append(v_)
            # kurzer Tunnel (< 400 m, Detailgrad der freien Strecke): Portale nur, wenn der ganze Tunnel im Plan liegt – sonst
            # stünde ein Portal ohne Gegenstück (Daniel 20.12.: «jedes Portal hat ein Gegenstück»; MOB Chamby, Les Avants)
            _kn_k = {k_[3] for k_ in _kand}
            def _alle_portale_hier(wt_):
                gs_, lm_ = _tgruppe(wt_)
                if lm_ >= 400: return True
                # überdeckter Stumpen (24.12.2026, Montreux 6dso): endet das Gleis im kurzen «Tunnel» (≤ 100 m), ist es eine Überbauung, kein Portal
                if lm_ <= 100 and any(len({x_["id"] for x_ in _AW.values() if e_ in x_.get("nodes", ())}) == 1
                                      for v_ in gs_ for e_ in (_AW[v_]["nodes"][0], _AW[v_]["nodes"][-1])): return False
                # Perronhalle (25.12.2026, Bern, Daniel «Portale noch eher willkürlich»): die Hallengleise sind in OSM «covered», nur einzelne
                # Weichenstücke darin tragen tunnel=yes. Ein solches Stück (≤ 100 m) gehört zur Halle, kein Portal
                if lm_ <= 100 and any((x_.get("tags") or {}).get("covered") == "yes" and not _tn(x_["id"]) and set(x_.get("nodes", ())) & {n_ for v_ in gs_ for n_ in _AW[v_]["nodes"]}
                                      for x_ in _AW.values()): return False
                pk_ = {e_ for v_ in gs_ for e_ in (_AW[v_]["nodes"][0], _AW[v_]["nodes"][-1])
                       if any(not _tn(x_) for x_ in _AN.get(e_, ())) or any(not _tn(x_["id"]) and e_ in x_.get("nodes", ()) for x_ in _AW.values()
                                                                             if (x_.get("tags") or {}).get("railway") in ("rail", "narrow_gauge"))}
                pk_ = {e_ for e_ in pk_ if not any(_tn(x_) and x_ not in gs_ for x_ in _AN.get(e_, ()))}
                return pk_ <= _kn_k
            _kand = [k_ for k_ in _kand if _alle_portale_hier(k_[2])]
            def _vor_weiche(p_, u_, wt_, n_):
                """Reihenfolge wie OSM (24.12.2026, Aarau Gl. 6, Hinweis w40s): zweigt am Gleis vor dem Portal ein Gleis ab, dessen
                gezeichnetes Stück hinter der Klammer läge (Stumpen am Fuss der Schräge), rückt die Klammer auf das schräge
                Tunnelstück davor – Weiche und Stumpen bleiben ausserhalb des Tunnels."""
                aus_ = {w_ for w_ in _AN[n_] if not _tn(w_)}
                mk_ = {m_ for w_ in aus_ for m_ in _AW[w_]["nodes"] if m_ != n_}
                zw_ = {w_ for m_ in mk_ for w_ in _AN[m_] if w_ not in aus_ and not _tn(w_)}
                q90_ = np.array([-u_[1], u_[0]])
                if not any(float((np.array(q_) - p_) @ u_) > 6 and abs(float((np.array(q_) - p_) @ q90_)) < 3
                           for w_, L_ in _abw if w_ in zw_ for q_ in L_): return p_, u_
                best_ = None
                for w_, L_ in _abw:
                    if w_ != wt_: continue
                    for a_, b_ in zip(L_, L_[1:]):
                        a_, b_ = np.array(a_, float), np.array(b_, float); l_ = float(np.linalg.norm(b_ - a_))
                        if l_ < 12: continue
                        v_ = (b_ - a_) / l_; v_ = v_ if float(v_ @ u_) >= 0 else -v_
                        if abs(float(v_ @ q90_)) > 0.5 and (best_ is None or l_ > best_[0]): best_ = (l_, (a_ + b_) / 2, v_)
                return (best_[1], best_[2]) if best_ else (p_, u_)
            _gr = []; _pn = set()
            for p_, u_, wt_, n_ in _kand:
                p_, u_ = _vor_weiche(p_, u_, wt_, n_)
                # Tunnel mit Unterführungs-Symbol (T4: Lücke + Portale an der Kreuzung, Rothrist abgenommen) bleibt wie er ist
                if wt_ in _t4w or any(math.dist(p_, v_) <= 8 for v_ in _vorh): continue
                _pn.add(int(n_))
                g_ = next((g_ for g_ in _gr if float(g_[0][1] @ u_) > 0.9 and abs(float((p_ - g_[0][0]) @ g_[0][1])) <= 12
                           and any(abs(float((p_ - x_[0]) @ np.array([-g_[0][1][1], g_[0][1][0]]))) <= 30 for x_ in g_)), None)
                if g_ is None: _gr.append([(p_, u_, wt_, n_)])
                elif all(math.dist(p_, x_[0]) > 2 for x_ in g_): g_.append((p_, u_, wt_, n_))
            # Gruppen desselben Portals zusammenlegen (24.12.2026, Aarau Gl. 1–3, Hinweis g4pn: zwei Klammern übereinander): die
            # Gruppen hingen von der Reihenfolge der Gleise ab (Gl. 3, dann 1, dann 2). Die Klammer steht quer zum geradesten
            # Gleis beim äussersten der Portalknoten, dort sind alle Gleise schon gerade
            # REGELN 2.14 (25.12.2026, Aarau Ost Gl. 4–6, Pin 8ne5 «ein Portal über alle drei Gleise wie oben»): liegen die Tunnelmünder
            # in OSM höchstens 10 m auseinander, ist es ein Portal, auch wenn im Plan eine leere Ebene dazwischen liegt
            def _mund_nah(a_, b_):
                if a_ not in LL or b_ not in LL: return False
                (a0_, a1_), (b0_, b1_) = LL[a_], LL[b_]
                return math.hypot((a0_ - b0_) * 110540, (a1_ - b1_) * 111320 * math.cos(math.radians(a0_))) <= 10
            i_ = 0
            while i_ < len(_gr):
                g_ = _gr[i_]; q90_ = np.array([-g_[0][1][1], g_[0][1][0]])
                h_ = next((h_ for h_ in _gr[i_ + 1:] if float(g_[0][1] @ h_[0][1]) > 0.8 and any(
                    abs(float((y_[0] - x_[0]) @ g_[0][1])) <= 12 and (abs(float((y_[0] - x_[0]) @ q90_)) <= 30 or _mund_nah(x_[3], y_[3])) for x_ in g_ for y_ in h_)), None)
                if h_ is None: i_ += 1; continue
                _gr = [x_ for x_ in _gr if x_ is not h_]
                alle_ = sorted(g_ + h_, key=lambda x_: -abs(float(x_[1][0]))); u_ = alle_[0][1]
                aussen_ = min(float(x_[0] @ u_) for x_ in alle_)
                g_[:] = [(x_[0] + u_ * (aussen_ - float(x_[0] @ u_)), u_, *x_[2:]) for x_ in alle_]
            # gezeichnete Portalknoten in die Anschlüsse: der Regionalplan zeichnet dort auf der freien Strecke kein zweites Portal
            if _pn and (ARGS.bare or ARGS.out in (None, f"{key}_spurplan.svg")) and os.path.exists(f"{key}_ports.json"):
                _pj = json.load(open(f"{key}_ports.json")); _pj["portale"] = sorted(_pn); json.dump(_pj, open(f"{key}_ports.json", "w"))
            # Nachbargleise im Tunnel (Doppelspur, Portalknoten des zweiten Gleises in OSM ein paar Meter daneben oder nicht
            # gezeichnet): gezeichnete Tunnel-Linien, die die Klammer-Querlinie bis 30 px neben dem Rand parallel kreuzen, gehören dazu
            from shapely.geometry import LineString as _LSp
            _tl = [_LSp(q_) for w_, q_ in _abw if _tn(w_)]
            _al = [_LSp(q_) for a_, q_ in _ab if len(q_) > 1]          # alle gezeichneten Gleislinien (auch Handlinien mit mehreren Ways)
            # Gleise am Portal nach OSM: Portalknoten (Tunnel-Way-Ende mit Gleis ohne Tunnel) bis 60 m um die Knoten der Klammer
            _anr = collections.defaultdict(set)
            for e_ in _AW.values():
                if (e_.get("tags") or {}).get("railway") == "rail":
                    for n_ in e_["nodes"]: _anr[n_].add(e_["id"])
            _pk_all = {n_ for e_ in _AW.values() if _tn(e_["id"]) and e_.get("nodes") for n_ in (e_["nodes"][0], e_["nodes"][-1])
                       if any(not _tn(v_) for v_ in _anr[n_]) and not any(_tn(v_) and v_ != e_["id"] for v_ in _anr[n_])}
            _GL = dict(LL)
            for e_ in _AW.values():
                for n_, g_ in zip(e_.get("nodes", []), e_.get("geometry") or []):
                    if g_ and n_ not in _GL: _GL[n_] = (g_["lat"], g_["lon"])
            def _geo_m(a_, b_):
                return math.hypot((_GL[a_][0] - _GL[b_][0]) * 111320, (_GL[a_][1] - _GL[b_][1]) * 111320 * math.cos(math.radians(_GL[a_][0])))
            for g_ in _gr:
                c_, u_ = g_[0][0], g_[0][1]; n_ = np.array([-u_[1], u_[0]])
                _kn = {x_[3] for x_ in g_ if len(x_) > 3 and x_[3] in _GL}
                _pk_g = {m_ for m_ in _pk_all if m_ in _GL}
                k_ = len({m_ for m_ in _pk_g if any(_geo_m(m_, q_) < 60 for q_ in _kn)}) if _kn else len(g_)
                while len(g_) < k_:                       # nächstes parallel kreuzendes Gleis dazu (wie Regionalplan, gx6s 6.11.)
                    o_ = sorted(float((x_[0] - c_) @ n_) for x_ in g_); best_ = None
                    for lo_, hi_ in ((o_[0] - 30, o_[0] - 4), (o_[-1] + 4, o_[-1] + 30)):
                        q_ = _LSp([tuple(c_ + n_ * lo_), tuple(c_ + n_ * hi_)])
                        for L_ in _al:
                            x_ = L_.intersection(q_)
                            for pt_ in getattr(x_, "geoms", [x_]):
                                if pt_.is_empty or pt_.geom_type != "Point": continue
                                t_ = L_.project(pt_); a_ = L_.interpolate(max(t_ - 3, 0)); b_ = L_.interpolate(min(t_ + 3, L_.length))
                                v_ = np.array([b_.x - a_.x, b_.y - a_.y]); nv_ = float(np.linalg.norm(v_))
                                if nv_ < 1e-6 or abs(float(v_ @ u_)) / nv_ < 0.94: continue
                                p_ = np.array([pt_.x, pt_.y]); r_ = min(abs(float((p_ - c_) @ n_) - o_[0]), abs(float((p_ - c_) @ n_) - o_[-1]))
                                if all(math.dist(p_, y_[0]) > 4 for gg_ in _gr for y_ in gg_) and (best_ is None or r_ < best_[0]): best_ = (r_, p_)
                    if best_ is None: break
                    g_.append((best_[1], u_, None))
                for _ in range(4):
                    o_ = sorted(float((x_[0] - c_) @ n_) for x_ in g_); neu_ = None
                    for lo_, hi_ in ((o_[0] - 30, o_[0] - 4), (o_[-1] + 4, o_[-1] + 30)):
                        q_ = _LSp([tuple(c_ + n_ * lo_), tuple(c_ + n_ * hi_)])
                        for L_ in _tl:
                            x_ = L_.intersection(q_)
                            for pt_ in getattr(x_, "geoms", [x_]):
                                if pt_.is_empty or pt_.geom_type != "Point": continue
                                t_ = L_.project(pt_); a_ = L_.interpolate(max(t_ - 3, 0)); b_ = L_.interpolate(min(t_ + 3, L_.length))
                                v_ = np.array([b_.x - a_.x, b_.y - a_.y]); nv_ = float(np.linalg.norm(v_))
                                if nv_ < 1e-6 or abs(float(v_ @ u_)) / nv_ < 0.94: continue
                                p_ = np.array([pt_.x, pt_.y])
                                if all(math.dist(p_, y_[0]) > 4 for gg_ in _gr for y_ in gg_): neu_ = (p_, u_, None)
                    if neu_ is None: break
                    g_.append(neu_)
            # REGELN 2.5 (Bern 1047/1065, 24.12.2026): ein Tunnel beginnt je Gleis nur einmal. Zwei gleich gerichtete Klammern
            # über dieselben Gleise bis 25 px auseinander sind dieselbe Öffnung (Nachbargleise mit eigenen Tunnel-Ways, im Plan
            # verschoben): es bleibt die mit dem längeren Tunnel-Way
            _lw = lambda g_: sum(math.dist((a_["lat"] * 111200, a_["lon"] * 76000), (b_["lat"] * 111200, b_["lon"] * 76000))
                                 for a_, b_ in zip(_AW[g_[0][2]].get("geometry") or [], (_AW[g_[0][2]].get("geometry") or [])[1:]))
            for g_ in sorted(_gr, key=_lw):
                for h_ in _gr:
                    if h_ is g_ or float(g_[0][1] @ h_[0][1]) < 0.94 or abs(float((g_[0][0] - h_[0][0]) @ h_[0][1])) > 25: continue
                    qn_ = np.array([-h_[0][1][1], h_[0][1][0]]); qh_ = [float((x_[0] - h_[0][0]) @ qn_) for x_ in h_]
                    if len(g_) > 1 and all(min(qh_) - 2 <= float((x_[0] - h_[0][0]) @ qn_) <= max(qh_) + 2 for x_ in g_):
                        print(f"Portal doppelt, weggelassen: Tunnel-Way {g_[0][2]} neben {h_[0][2]}"); _gr = [k_ for k_ in _gr if k_ is not g_]; break
            # dito (F4, Aarau Gl. 6): greift eine Klammer auch über ein Nachbargleis, dessen eigene Klammer bis 25 px davor auf der Schräge
            # desselben Gleises liegt, bleibt nur die gemeinsame
            from shapely.geometry import Point as _Pp
            _auf = lambda q_: [M_ for M_ in _al if M_.distance(_Pp(*map(float, q_))) < 1.5]
            for g_ in list(_gr):
                if len(g_) == 1 and any(h_ is not g_ and abs(float(h_[0][1] @ g_[0][1])) < 0.94 and any(
                        y_[2] is None and math.dist(y_[0], g_[0][0]) < 25 and any(M_.distance(K_) < 1 for M_ in _auf(y_[0]) for K_ in _auf(g_[0][0])) for y_ in h_) for h_ in _gr):
                    print(f"Portal doppelt, weggelassen: Tunnel-Way {g_[0][2]} auf der Schräge"); _gr = [k_ for k_ in _gr if k_ is not g_]
            # dito (25.12.2026, Baden Ost): die Klammer auf der Schräge eines Spurwechsels entfällt, wenn sein Tunnelmund in OSM neben
            # einem Mund der geraden Klammer liegt (höchstens 10 m, REGELN 2.14)
            for g_ in list(_gr):
                if abs(float(g_[0][1][1])) > 0.5 and any(h_ is not g_ and len(h_) > 1 and abs(float(h_[0][1][1])) < 0.1 and any(
                        len(y_) > 3 and _mund_nah(g_[0][3], y_[3]) for y_ in h_) for h_ in _gr):
                    print(f"Portal doppelt, weggelassen: Tunnel-Way {g_[0][2]} auf der Schräge, gleicher Mund"); _gr = [k_ for k_ in _gr if k_ is not g_]
            for g_ in _gr:
                c_, u_ = g_[0][0], g_[0][1]; n_ = np.array([-u_[1], u_[0]])
                o_ = [float((x_[0] - c_) @ n_) for x_ in g_]; h_ = 1.8 + 4.2
                e0_, e1_ = c_ + n_ * (min(o_) - h_), c_ + n_ * (max(o_) + h_)
                f0_, f1_ = e0_ - u_ * 5 - n_ * 3, e1_ - u_ * 5 + n_ * 3
                out.append(f'<path d="M{f0_[0]:.1f},{f0_[1]:.1f}L{e0_[0]:.1f},{e0_[1]:.1f}L{e1_[0]:.1f},{e1_[1]:.1f}L{f1_[0]:.1f},{f1_[1]:.1f}" fill="none" stroke="#8a8a8a" stroke-width="1.4" data-portal="osm"/>')
                print(f"Portal an OSM-Stelle: Tunnel-Way {g_[0][2]} ({len(g_)} Gleis/e) bei {c_[0]:.0f},{c_[1]:.0f}")
        _knid = []; _segn = {n_ for sg_ in segs for n_ in sg_["nodes"]}
        for n_, t_ in ntag.items():
            if t_.get("railway") in ("switch", "buffer_stop", "railway_crossing") and n_ in home and n_ in SD and n_ in _segn:
                _knid.append((n_, t_["railway"], NETZ_X.get(n_, STUMPF_X.get(n_, xpos(n_, SD[n_][0]))), ypos(n_)))
        # niveaugleiche Kreuzung zweier Handlinien (Olten K134, 617746807): der Knoten gehört an den gezeichneten Schnitt, nicht an die
        # Stelle, an der er ohne Handlinien läge (T0 Kreuzungen, 24.12.2026)
        from shapely.geometry import LineString as _LSk, Point as _PTk
        _hl = [({int(w_) for w_ in str(a_.get("data-w") or "").split() if w_.isdigit()}, _LSk(q_)) for a_, q_ in _ab if a_ and "data-hand" in a_ and len(q_) > 1]
        for i_, (n_, t_, x_, y_) in enumerate(_knid):
            if t_ != "railway_crossing" or not _hl: continue
            wn_ = {e_["id"] for e_ in D if e_["type"] == "way" and n_ in e_["nodes"]}
            hk_ = [g_ for ws_, g_ in _hl if len(ws_ & wn_) >= 2]
            if len(hk_) < 2 or sorted(g_.distance(_PTk(x_, y_)) for g_ in hk_)[1] <= 15: continue
            sp_ = {(round(p_.x), round(p_.y)) for k_, g_ in enumerate(hk_) for h_ in hk_[k_ + 1:] if g_.crosses(h_)
                   for p_ in [g_.intersection(h_)] if p_.geom_type == "Point" and p_.distance(g_.boundary.union(h_.boundary)) > 12}     # Schnitt, nicht Einmündung
            if len(sp_) == 1: _knid[i_] = (n_, t_, *map(float, next(iter(sp_))))
        out.append(_OI.schicht(_ab, _knid))
    except Exception as e_:
        print("OSM-IDs:", e_)
out.append("</svg>")
open(CFG["out"], "w").write("\n".join(out))

# ---- Netzmodell (D. Eckenstein 25.10.: Gleise als Netz mit Koordinaten, Prüfungen rechnen darauf statt auf dem SVG)
# <bahnhof>_netz.json: Gleisstücke mit OSM-Knoten (Karte + Plan), Weichen, gezeichnete Perrons und Nummern, Abgänge,
# OSM-Perrons. Nur im Standardlauf (nicht --bare, nicht in eine Zwischendatei). Auswertung: netz_pruefung.py.
if not ARGS.bare and ARGS.out in (None, f"{key}_spurplan.svg"):
    _svg = "\n".join(out)
    _f = lambda v: round(float(v), 1)
    _kn = {}
    for sg in segs:
        for n_ in sg["nodes"]:
            if n_ in SD and n_ in LL and n_ not in _kn:
                _kn[n_] = dict(lat=LL[n_][0], lon=LL[n_][1], x=_f(NETZ_X.get(n_, STUMPF_X.get(n_, xpos(n_, SD[n_][0])))), y=_f(ypos(n_)) if n_ in home else None,
                               typ=ntag.get(n_, {}).get("railway"))
    _NETZ = dict(
        bahnhof=key, titel=CFG["title"], W=_f(W), H=_f(H),
        gleise=[dict(id=sg["id"], way=int(sg["way"]), knoten=[int(n_) for n_ in sg["nodes"] if n_ in _kn],
                     ebene=seglane.get(sg["id"]), y=_f(Y(seglane[sg["id"]])) if sg["id"] in seglane else None,
                     pax=bool(sg["pax"]), service=sg["tags"].get("service"), usage=sg["tags"].get("usage"),
                     ref=sg["tags"].get("ref"), gleis=sg["tags"].get("railway:track_ref"),
                     spur=sg["tags"].get("spur") or sg["tags"].get("gauge"), stillgelegt=bool(sg["tags"].get("disused")))
                for sg in segs],
        knoten={str(n_): v for n_, v in _kn.items()},
        weichen_osm=[dict(id=int(n_), lat=LL[n_][0], lon=LL[n_][1], im_plan=n_ in _kn)
                     for n_, t in ntag.items() if t.get("railway") == "switch" and n_ in LL and n_ in SD
                     and CFG["s_min"] <= SD[n_][0] <= CFG["s_max"] and abs(SD[n_][1]) <= CFG["d_lim"]]
        # TG1 (16.12.2026, HT8b Montreux 8914141694/697): die vier OSM-Weichen einer DKW nach E3 (DKW_AUTO) zeigt das
        # DKW-Symbol am Kreuzungsknoten – sie sind gezeichnet, wenn der Knoten gezeichnet ist (ID-Schicht, Zeichnung gleich)
        + [dict(id=int(n_), lat=LL[n_][0], lon=LL[n_][1], im_plan=X_ in _kn) for X_, d_ in DKW_AUTO.items() for n_ in d_["weichen"]
           if n_ in LL and X_ in SD and CFG["s_min"] <= SD[X_][0] <= CFG["s_max"] and abs(SD[X_][1]) <= CFG["d_lim"]],
        perrons=[dict(x0=_f(m.group(1)), y=_f(float(m.group(2)) + 4), x1=_f(float(m.group(1)) + float(m.group(3))))
                 for m in re.finditer(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([\d.]+)" height="8" rx="1.5"', _svg)],
        nummern=[dict(text=m.group(3), x=_f(m.group(1)), y=_f(float(m.group(2)) - 6.5))
                 for m in re.finditer(r'<text x="([-\d.]+)" y="([-\d.]+)" font-size="19" text-anchor="middle"[^>]*>([^<]+)</text>', _svg)],
        perrons_osm=[dict(way=int(e["id"]), name=e["tags"].get("name"), ref=e["tags"].get("ref"),
                          punkte=[[g["lat"], g["lon"]] for g in e["geometry"]]) for e in PLAT if e["id"] not in PLAT_FREMD],
        abgaenge=[{k_: (v_ if not isinstance(v_, float) else round(v_, 5)) for k_, v_ in p_.items()} for p_ in PORTS],
        angedeutet=R39B)
    json.dump(_NETZ, open(f"{key}_netz.json", "w"), ensure_ascii=False, indent=0)
print("chains", len(C), "lanes", maxlane + 1, "segs", len(segs), "W", round(W), "H", round(H))

# ---- Anforderungen für die x-Entzerrung: Platz für jede Verbindung in Standardgeometrie
TAN = math.tan(math.radians(CFG["sw_angle"])); R2 = 2 * CFG["sw_radius"]
REQ = []
done_g = set()
for sg in segs:
    g = sg.get("group")
    if not sg["flat"] and g and id(g) not in done_g:
        done_g.add(id(g))
        if "anchors" in g[0]:
            A_ = g[0]["anchors"]
            for (s1_, l1_), (s2_, l2_) in zip(A_, A_[1:]):
                if s2_ - s1_ > 0.3: REQ.append((s1_, s2_, abs(LY(l2_) - LY(l1_)) / TAN, 1.0))
        else:
            a_, b_ = g[0]["nodes"][0], g[-1]["nodes"][-1]
            REQ.append((g[0]["s0"], g[-1]["s1"], abs(LY(home[b_]) - LY(home[a_])) / TAN + R2, 1.0))
    elif sg["flat"]:
        need = 0
        for n_ in (sg["nodes"][0], sg["nodes"][-1]):
            dl = abs(home[n_] - seglane[sg["id"]])
            if dl > 0.01 and n_ not in diag_dir: need += abs(LY(home[n_]) - LY(seglane[sg["id"]])) / TAN + R2
        if need:
            # Gleis bleibt Gleis (3.11.2026, Sendy-Sollard: 190-m-Kreuzungsgleis auf 32 px gestaucht, nur noch zwei
            # Schrägen): ein gerades Gleis mit Ebenenwechsel an den Enden behält neben den Schrägen mindestens 40 px bzw.
            # 35 % seiner massstäblichen Länge und zieht nicht zum Stauchen. cfg «gleis_mindestlaenge» (Regionen an).
            if CFG.get("gleis_mindestlaenge", False):
                REQ.append((sg["s0"], sg["s1"], need + max(40.0, 0.35 * (sg["s1"] - sg["s0"]) * CFG["px_per_m"]), 0.0))
            else: REQ.append((sg["s0"], sg["s1"], need + 4, 0.3))
# Regel 32: parallele Weichenverbindungen, die sich in der Höhe überschneiden, brauchen Längsabstand, damit sie
# mindestens einen Gleisabstand auseinander liegen (sonst wirken zwei Verbindungen wie eine)
if RU.get("r32", True):
    _G = []
    for g in {id(x["group"]): x["group"] for x in segs if not x["flat"] and x.get("group")}.values():
        if "anchors" in g[0] or "diag" not in g[0]: continue
        la_, lb_ = home[g[0]["nodes"][0]], home[g[-1]["nodes"][-1]]
        if abs(lb_ - la_) < 0.3: continue
        _G.append(((g[0]["diag"][0] + g[0]["diag"][1]) / 2, min(la_, lb_), max(la_, lb_), np.sign(lb_ - la_)))
    for i_, A_ in enumerate(_G):
        for B_ in _G[i_ + 1:]:
            if A_[3] != B_[3] or min(A_[2], B_[2]) - max(A_[1], B_[1]) < 0.3: continue
            if abs(A_[0] - B_[0]) > 80: continue
            a_, b_ = sorted((A_[0], B_[0]))
            if b_ - a_ > 0.3: REQ.append((a_, b_, CFG["lane_px"] / math.sin(math.radians(CFG["sw_angle"])) + 4, 0.5))
# REGELN 1.5 (Daniel 26.12.2026: «immer wieder Gleisabstand … sehr knapp», Biel Gl. 8 neben Gl. 9): dasselbe für gerade Gleise, die am Ende auf
# dieselbe Ebene wechseln – ihre Schrägen liefen sonst so dicht nebeneinander, wie die beiden Weichen in OSM liegen. Der Platz entsteht hier,
# vor dem Zeichnen; halber Gleisabstand quer genügt, weil Nebengleise enger liegen dürfen.
_E32 = []; REQ_NACH = []      # REQ_NACH: erst nach der Entzerrung ausgeglichen, damit sich der übrige Plan nicht verschiebt
for sg in segs:
    if not sg["flat"]: continue
    for n_, r_ in ((sg["nodes"][0], -1), (sg["nodes"][-1], 1)):
        if n_ not in home or n_ in diag_dir: continue
        yz_, yg_ = LY(home[n_]), LY(seglane[sg["id"]])
        if abs(yz_ - yg_) > 4: _E32.append((SD[n_][0], yz_, r_, np.sign(yg_ - yz_), n_))
for i_, A_ in enumerate(_E32):
    for B_ in _E32[i_ + 1:]:
        if A_[4] == B_[4] or A_[2:4] != B_[2:4] or abs(A_[1] - B_[1]) > 0.5 or not 0.3 < abs(A_[0] - B_[0]) < 80: continue
        REQ_NACH.append((min(A_[0], B_[0]), max(A_[0], B_[0]), CFG["lane_px"] / 2 / math.sin(math.radians(CFG["sw_angle"]))))
for e in PLAT:
    ps_ = [project(xy(g))[0] for g in e["geometry"]]
    a_, b_ = max(min(ps_), CFG["s_min"]), min(max(ps_), CFG["s_max"])
    if b_ - a_ > 20: REQ.append((a_, b_, 0.6 * (b_ - a_) * CFG["px_per_m"], 0.0))
REQ.extend((s0_, s1_, abs(LY(home[n_]) - LY(home[a_])) / TAN + R2, 0.0) for s0_, s1_, a_, n_ in SCHRAEGE_FRUEH)      # REGELN 2.4: Platz bis zur Weiche auf der Schräge
REQ.extend(WEICHE_START)                                                # REGELN 2.3: zweite Weiche auf der Startebene einer Schräge
REQ.extend(ABGANG_VOR_REQ)                                              # REGELN 2.6: Abgangsweiche neben der Abstellgruppe
REQ.extend(DKW_REQ)                                                     # REGELN 2.4: Platz für beide Linien durch die DKW
REQ.extend(PERRON_REQ)                                                  # REGELN 1.18: Gleis am Perron mindestens so lang wie der Balken
REQ.extend(SIDE_KREUZ_REQ if "SIDE_KREUZ_REQ" in globals() else [])    # R5b: Platz für Abgang-Schrägen über ein gekreuztes Stück
for _a, _b, _px in OVR.get("platz", []):      # Override "platz": Mindestbreite zwischen zwei Knoten (Kerzers: Kreuzung)
    if _a in SD and _b in SD: REQ.append((min(SD[_a][0], SD[_b][0]), max(SD[_a][0], SD[_b][0]), _px, 2.0))
json.dump(dict(req=REQ, nach=REQ_NACH, s_min=CFG["s_min"], s_max=CFG["s_max"], px_per_m=CFG["px_per_m"], warp_min=CFG.get("warp_min", 0.15), leer_max=CFG.get("leer_max"),
               nodes=sorted({float(SD[n][0]) for sg in segs for n in sg["nodes"]}),
               ereignisse=sorted({float(SD[n][0]) for sg in segs for n in (sg["nodes"][0], sg["nodes"][-1]) if n in SD})),   # leer_max: Segmentgrenzen
          open(CFG["req_file"], "w"))

if os.environ.get("KNOTDBG"):            # Diagnose Schritt E: Lage einzelner Knoten
    for n_ in map(int, os.environ["KNOTDBG"].split(",")):
        print("KNOT", n_, ntag.get(n_, {}).get("railway"), round(SD[n_][0], 1) if n_ in SD else None, round(SD[n_][1], 1) if n_ in SD else None, home.get(n_),
              round(ypos(n_), 1) if n_ in home else None, round(xpos(n_, SD[n_][0]), 1) if n_ in SD else None)
# ---- Diagnose
if ARGS.dbg:
    for sg in segs:
        if sg["pax"] and (sg["cut0"] or sg["cut1"]):
            print("CUT", sg["way"], sg["tags"].get("ref"), sg["tags"].get("railway:track_ref"), "s %.0f-%.0f"%(sg["s0"],sg["s1"]), "d %.1f..%.1f"%(sg["p"][0,1],sg["p"][-1,1]), sg["cut0"], sg["cut1"], "x %.0f-%.0f"%(X(sg["s0"]),X(sg["s1"])), "y", ypos(sg["nodes"][0]), ypos(sg["nodes"][-1]))
    for sg in segs:
        if sg["pax"] and 1500<X(sg["s0"])*1.0<1700 or (sg["pax"] and 1500<X(sg["s1"])<1700):
            print("Z", sg["way"], sg["tags"].get("railway:track_ref"), sg["flat"], "x %.0f-%.0f"%(X(sg["s0"]),X(sg["s1"])), "d %.1f..%.1f"%(sg["p"][0,1],sg["p"][-1,1]), "y", ypos(sg["nodes"][0]), ypos(sg["nodes"][-1]), seglane.get(sg["id"]))

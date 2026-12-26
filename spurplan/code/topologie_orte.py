"""Ort der Wahrheit je Weiche (Schritt T0, 29.11.2026): welche OSM-Weichen zeichnet ein Bahnhofplan?

Eine Funktion für netz_lage.py (zeichnet auf der freien Strecke nichts, was ein Plan schon zeigt) und
topologie_register.py (zählt jede Weiche genau einmal). Quelle je Plan: <plan>_netz.json (weichen_osm, im_plan);
ohne Netzmodell <plan>_ports.json: eine Weiche gilt als gezeichnet, wenn mindestens zwei ihrer Gleise im Plan liegen.
"""
import json, os, collections

def inzidenz(ways):
    """ways: iterierbar von OSM-Ways (dict mit id, nodes) -> {Knoten: {Way-IDs}}"""
    inc = collections.defaultdict(set)
    for w in ways:
        for n in w["nodes"]: inc[n].add(w["id"])
    return inc

def plan_weichen(ordner, plan, inc, weichen):
    """Menge der Weichen (aus `weichen`), die der Bahnhofplan `plan` zeichnet (Regionalvariante <plan>_regional zuerst,
    wie netz_lage.py sie einsetzt)."""
    plan = plan.replace("_regional", "")
    if os.path.exists(os.path.join(ordner, f"{plan}_regional_ports.json")): plan += "_regional"
    f = os.path.join(ordner, f"{plan}_netz.json"); p_ = os.path.join(ordner, f"{plan}_ports.json")
    ms = set(json.load(open(p_)).get("meterspur_knoten", [])) & set(weichen) if os.path.exists(p_) else set()      # Meterspurbild (REGELN 2.12)
    if os.path.exists(f):
        return ms | {w["id"] for w in json.load(open(f)).get("weichen_osm", []) if w.get("im_plan")}
    f = os.path.join(ordner, f"{plan}_ports.json")
    if not os.path.exists(f): return set()
    pw = set(json.load(open(f)).get("ways", []))
    return ms | {n for n in weichen if len(inc.get(n, set()) & pw) >= 2}

def spurwechsel(ways, weichen):
    """[(Weiche a, Weiche b, Way)] je Spurwechsel: Way mit service=crossover oder kurzes (< 300 m) Gleis ohne usage/service
    zwischen zwei Weichen (wie HT8d in topologie_register.py)"""
    import math
    def lang(w):
        g = w.get("geometry") or []
        return sum(math.hypot((b["lon"] - a["lon"]) * 111320 * math.cos(math.radians(a["lat"])), (b["lat"] - a["lat"]) * 110540)
                   for a, b in zip(g, g[1:]) if a and b) if g else 1e9
    out = []
    for w in ways:
        t = w.get("tags", {}); a, b = w["nodes"][0], w["nodes"][-1]
        if a in weichen and b in weichen and (t.get("service") == "crossover" or (not t.get("usage") and not t.get("service") and lang(w) < 300)):
            out.append((a, b, w["id"]))
    return out

def alle_plan_weichen(ordner, plaene, inc, weichen, ways=None):
    """{Weiche: [Pläne]} für alle Pläne. Mit `ways`: ein Spurwechsel, dessen zweite Weiche nicht im selben Plan liegt
    (Planrand schneidet ihn), gehört ganz diesem Plan (T0b 30.11.2026, REGELN 3.2): der Plan zeichnet ihn bis an den Rand
    (Olten/Hauenstein 137711933, Schönenwerd 369861204 – angesehen), die Strecke zeichnet ihn nicht nochmals.
    Ein Versuch, ihn stattdessen auf der Strecke zu zeichnen, ergab ihn doppelt."""
    own = collections.defaultdict(list)
    for p in plaene:
        for n in plan_weichen(ordner, p, inc, weichen): own[n].append(p)
    if ways is not None:
        # von Hand gezeichneter Spurwechsel (Override «zeichnen»): er gehört ganz dem Plan, der ihn zeichnet, auch wenn beide
        # Weichen im Netzmodell fehlen (24.12.2026, Hinweis a610 Olten–Tecknau: 1332412913 stand im Plan Olten und auf der Strecke)
        hand = {}
        for p in plaene:
            f = os.path.join(ordner, f"{p.replace('_regional', '')}_override.json")
            if os.path.exists(f): hand[p] = set((json.load(open(f)).get("zeichnen") or {}).get("weg") or [])
        for a, b, w in spurwechsel(ways, set(weichen)):
            for p in plaene:
                if w in hand.get(p, ()):
                    for n in (a, b):
                        if p not in own.get(n, []): own[n].append(p)
            for x, y in ((a, b), (b, a)):
                for p in [p for p in own.get(x, []) if p not in own.get(y, [])]: own[y].append(p)
        own = collections.defaultdict(list, {k: v for k, v in own.items() if v})
    return own

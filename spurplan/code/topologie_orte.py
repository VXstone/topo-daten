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
    f = os.path.join(ordner, f"{plan}_netz.json")
    if os.path.exists(f):
        return {w["id"] for w in json.load(open(f)).get("weichen_osm", []) if w.get("im_plan")}
    f = os.path.join(ordner, f"{plan}_ports.json")
    if not os.path.exists(f): return set()
    pw = set(json.load(open(f)).get("ways", []))
    return {n for n in weichen if len(inc.get(n, set()) & pw) >= 2}

def alle_plan_weichen(ordner, plaene, inc, weichen):
    """{Weiche: [Pläne]} für alle Pläne"""
    own = collections.defaultdict(list)
    for p in plaene:
        for n in plan_weichen(ordner, p, inc, weichen): own[n].append(p)
    return own

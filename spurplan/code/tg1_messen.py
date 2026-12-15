"""
TG1-Messung (Daniel 15.12.2026, schritte.json TG1 «stand»): Topologie-Inventur vorher/nachher je Plan + Regel + Lage (±10 px).

  python3 tg1_messen.py --vorher inv_alt.json --nachher inv_neu.json [--stellen topo_vergleich.json] [--md out.md]

inventur.json kommt aus dem Workflow seite (ergebnisse/seite/topologie_inventur/). --stellen: die 97 Holungs-Stellen aus SK1 (a)
(konzept/ergebnis/topo_vergleich.json auf Branch konzept-skelett, ort graph_alt / ohne_id / handlinie) – je Stelle «weg» oder «bleibt».
Eine Zeile gilt als gleich, wenn Plan und Regel gleich sind und die Lage höchstens 10 px abweicht (Pläne können sich verschieben).
"""
import json, sys, collections

def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d

TOL = 10.0
HOLUNG = {"graph_alt", "ohne_id", "handlinie"}

def zeilen(p):
    d = json.load(open(p))
    return [z for z in d["zeilen"] if z.get("status", "offen") == "offen"]

def gleich(a, b):
    if a["plan"] != b["plan"] or a["regel"] != b["regel"]: return False
    if None in (a.get("x"), a.get("y"), b.get("x"), b.get("y")): return a.get("text") == b.get("text")   # ohne Lage: nach Text
    return abs(a["x"] - b["x"]) <= TOL and abs(a["y"] - b["y"]) <= TOL

def paare(A, B):
    """Zuordnung je Plan+Regel, nächste zuerst; Rest = weg (A) bzw. neu (B)."""
    frei = list(range(len(B))); weg = []
    for a in A:
        k = [j for j in frei if gleich(a, B[j])]
        if k:
            j = min(k, key=lambda j: abs((a.get("x") or 0) - (B[j].get("x") or 0)) + abs((a.get("y") or 0) - (B[j].get("y") or 0))); frei.remove(j)
        else: weg.append(a)
    return weg, [B[j] for j in frei]

def main():
    A, B = zeilen(arg("--vorher")), zeilen(arg("--nachher"))
    weg, neu = paare(A, B)
    out = [f"# TG1-Messung: Topologie-Inventur vorher {len(A)} → nachher {len(B)} (weg {len(weg)}, neu {len(neu)})", ""]
    jp = collections.defaultdict(lambda: [0, 0])
    for z in weg: jp[z["plan"]][0] += 1
    for z in neu: jp[z["plan"]][1] += 1
    out += ["| Plan | weg | neu |", "|--|--|--|"] + [f"| {p} | {w} | {n} |" for p, (w, n) in sorted(jp.items())] + [""]
    if neu:
        out += ["## Neu (darf es nicht geben – anhalten, Daniel fragen)", ""] + \
               [f"- {z['plan']} {z['regel']} ({z.get('x')}, {z.get('y')}): {z['text']}" for z in neu] + [""]
    if arg("--stellen"):
        S = [z for z in json.load(open(arg("--stellen")))["zeilen"] if z["ort"] in HOLUNG]
        ws = [s for s in S if not any(gleich(s, b) for b in B)]
        out += [f"## Die {len(S)} Holungs-Stellen aus SK1 (a): weg {len(ws)}, bleibt {len(S) - len(ws)}", ""]
        c = collections.Counter((s["regel"], s in ws) for s in S)
        out += [f"- {r}: weg {c[(r, True)]}, bleibt {c[(r, False)]}" for r in sorted({s['regel'] for s in S})] + [""]
    txt = "\n".join(out)
    if arg("--md"): open(arg("--md"), "w").write(txt)
    print(txt)
    return 1 if neu else 0

if __name__ == "__main__":
    sys.exit(main())

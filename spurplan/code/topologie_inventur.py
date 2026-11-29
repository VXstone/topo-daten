"""Topologie-Inventur über alle Pläne (Schritt T0, Daniel 29.11.2026: «topologische Korrektheit als oberstes Gebot»).

  python3 topologie_inventur.py --grund <dir> --ht <dir> --topo <datei.json>[,…] [--ausnahmen spurplan/topologie_ausnahmen.json]
                                --out <dir>

Eine Liste aller Stellen, an denen ein Plan topologisch nicht stimmt – absolut, ohne Basis (Abschnitt 0a.4): offen ist
eine Stelle, bis sie behoben oder von Daniel als Ausnahme bestätigt ist. Quellen (je Plan der Seite):
  Kreuzungen       GS (G0: Gleise kreuzen sich ohne DKW/Kreuzung/Niveautrennung), HT7 (Linie kreuzt ohne OSM-Kreuzung)
  Gleis auf Gleis  GG (G0)
  Weichen-Orte     HT8a–d (topologie_register.py: Weiche doppelt, fehlt, von Hand, Spurwechsel geteilt)
  Fahrwege wie OSM HT1–HT6 (hauptgleis.py)
  lose Enden       GE (G0: Gleisende ohne Prellbock, Pfeil oder Einmündung)
Nicht hier (Parallelität/Ruhe, später): GQ, GP, GT, GW.
Ausgabe: inventur.json (Zeilen mit Schlüssel, Plan, Regel, Lage), inventur.md, inventur.svg (Karte «Topologie-Inventur»).
"""
import json, os, sys, glob, collections, re
from xml.sax.saxutils import escape
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
GR, HT, OUT = arg("--grund"), arg("--ht"), arg("--out")
TOPO = [f for f in (arg("--topo", "") or "").split(",") if f and os.path.exists(f)]
AUSF = arg("--ausnahmen")
os.makedirs(OUT, exist_ok=True)
ART = collections.OrderedDict([("Kreuzungen", ("GS", "HT7")), ("Gleis auf Gleis", ("GG",)),
                               ("Weichen-Orte", ("HT8a", "HT8b", "HT8c", "HT8d")),
                               ("Fahrwege wie OSM", ("HT1", "HT2", "HT3", "HT4", "HT5", "HT6")), ("lose Enden", ("GE",))])
ART_VON = {r: a for a, rs in ART.items() for r in rs}
AUSN = {}
if AUSF and os.path.exists(AUSF): AUSN = {a["schluessel"]: a for a in json.load(open(AUSF)).get("ausnahmen", [])}
zeilen = []
def add(plan, regel, text, x=None, y=None, schluessel=None, **kw):
    if regel not in ART_VON: return
    k = schluessel or f"{plan}:{regel}:{round(x or 0)}:{round(y or 0)}"
    z = dict(schluessel=k, plan=plan, regel=regel, art=ART_VON[regel], text=text, x=x, y=y, **kw)
    a_ = AUSN.get(k); z["status"] = "ausnahme" if a_ else "offen"
    if a_: z["ausnahme"] = a_.get("grund")
    zeilen.append(z)
for d in (GR, HT):
    for f in sorted(glob.glob(os.path.join(d or "/nix", "*.json"))):
        plan = os.path.basename(f)[:-5]
        try: J = json.load(open(f))
        except Exception: continue
        for b in J.get("befunde", []): add(plan, b["regel"], b.get("text", ""), b.get("x"), b.get("y"))
for f in TOPO:
    J = json.load(open(f)); plan = J["region"]
    for s in J.get("stellen", []):
        l = s.get("lage") or [None, None]
        add(plan, s["regel"], f'{s["text"]}: {s.get("strecke") or ""} {", ".join(s.get("orte") or [])} '
            f'{"; ".join(s.get("grund") or [])} (OSM {", ".join(str(w) for w in s.get("weichen", [])[:3])})'.strip(),
            l[0], l[1], schluessel=s["schluessel"], weichen=s.get("weichen"), lagen=s.get("lagen"))
offen = [z for z in zeilen if z["status"] == "offen"]
zaehl = collections.Counter(z["art"] for z in offen)
je_plan = collections.Counter(z["plan"] for z in offen)
json.dump(dict(offen=len(offen), ausnahmen=len(zeilen) - len(offen), je_art=zaehl, je_regel=collections.Counter(z["regel"] for z in offen),
               je_plan=je_plan, zeilen=zeilen), open(os.path.join(OUT, "inventur.json"), "w"), ensure_ascii=False, indent=1)
md = [f"# Topologie-Inventur – offen {len(offen)} (Ziel 0), Ausnahmen {len(zeilen) - len(offen)}", "",
      "| Fehlerart | offen | Regeln |", "|---|---|---|"]
for a, rs in ART.items():
    md.append(f"| {a} | {zaehl.get(a, 0)} | " + ", ".join(f"{r} {sum(1 for z in offen if z['regel'] == r)}" for r in rs) + " |")
md += ["", "| Plan | offen |", "|---|---|"] + [f"| {p} | {n} |" for p, n in je_plan.most_common()]
open(os.path.join(OUT, "inventur.md"), "w").write("\n".join(md) + "\n")
# Karte: Übersicht oben, dann je Fehlerart die Zeilen (Nr · Plan · Regel · Text · Lage); Antwort per Pin auf die Zeile:
# «F» = Fehler (bleibt offen), «A» = Ausnahme (Claude trägt sie in spurplan/topologie_ausnahmen.json ein)
FONT = "Fira Sans, Source Sans 3, Helvetica, Arial, sans-serif"
W, ZH = 1500, 17
o, y = [], 40
o.append(f'<text x="20" y="{y}" font-size="26" font-weight="700" fill="#00862f">Topologie-Inventur – offen {len(offen)} · Ziel 0</text>'); y += 26
o.append(f'<text x="20" y="{y}" font-size="13" fill="#444">Alle Pläne der Seite, absolut (keine Basis). Pin auf eine Zeile: «F» = Fehler, «A» = Ausnahme (mit Grund). '
         f'Reihenfolge des Abbaus: Kreuzungen → Gleis auf Gleis → Weichen-Orte → Fahrwege wie OSM → lose Enden.</text>'); y += 26
for a, rs in ART.items():
    o.append(f'<text x="20" y="{y}" font-size="14" font-weight="700">{escape(a)}: {zaehl.get(a, 0)}</text>')
    o.append(f'<text x="260" y="{y}" font-size="13" fill="#444">' + escape(" · ".join(f"{r} {sum(1 for z in offen if z['regel'] == r)}" for r in rs)) + '</text>'); y += 18
y += 6
o.append(f'<text x="20" y="{y}" font-size="13" fill="#444">Pläne: ' + escape(", ".join(f"{p} {n}" for p, n in je_plan.most_common(25))) + (" …" if len(je_plan) > 25 else "") + '</text>'); y += 24
nr = 0
for a, rs in ART.items():
    zs = [z for z in zeilen if z["art"] == a]
    if not zs: continue
    y += 10; o.append(f'<rect x="10" y="{y - 16}" width="{W - 20}" height="24" fill="#eef5ef"/>')
    o.append(f'<text x="20" y="{y}" font-size="16" font-weight="700" fill="#00862f">{escape(a)} – {sum(1 for z in zs if z["status"] == "offen")} offen</text>'); y += 22
    for z in sorted(zs, key=lambda z: (z["status"] != "offen", z["plan"], z["regel"], z["x"] or 0)):
        nr += 1; z["nr"] = nr
        lg = f'({z["x"]:.0f}, {z["y"]:.0f})' if z.get("x") is not None else ""
        col = "#111" if z["status"] == "offen" else "#999"
        t = re.sub(r"\s+", " ", z["text"])[:150]
        o.append(f'<text x="20" y="{y}" font-size="12" fill="{col}"><tspan font-weight="700">{nr}</tspan>  {escape(z["plan"])} · {z["regel"]} · {escape(t)} '
                 f'<tspan fill="#888">{lg}{" · Ausnahme: " + escape(z.get("ausnahme") or "") if z["status"] != "offen" else ""}</tspan></text>')
        y += ZH
H = y + 30
svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="{FONT}"><rect width="{W}" height="{H}" fill="#fff"/>' + "".join(o) + "</svg>"
open(os.path.join(OUT, "inventur.svg"), "w").write(svg)
json.dump(dict(offen=len(offen), ausnahmen=len(zeilen) - len(offen), je_art=zaehl, je_regel=collections.Counter(z["regel"] for z in offen),
               je_plan=je_plan, zeilen=zeilen), open(os.path.join(OUT, "inventur.json"), "w"), ensure_ascii=False, indent=1)
print(f"Topologie-Inventur: offen {len(offen)} (" + ", ".join(f"{a} {zaehl.get(a, 0)}" for a in ART) + f"), Ausnahmen {len(zeilen) - len(offen)}")

"""Topologie-Inventur über alle Pläne (Schritt T0, Daniel 29.11.2026: «topologische Korrektheit als oberstes Gebot»).

  python3 topologie_inventur.py --grund <dir> --ht <dir> --topo <datei.json>[,…] [--ausnahmen spurplan/topologie_ausnahmen.json]
                                --out <dir>

Eine Liste aller Stellen, an denen ein Plan topologisch nicht stimmt – absolut, ohne Basis (Abschnitt 0a.4): offen ist
eine Stelle, bis sie behoben oder von Daniel als Ausnahme bestätigt ist. Quellen (je Plan der Seite):
  Kreuzungen       GS (G0: Gleise kreuzen sich ohne DKW/Kreuzung/Niveautrennung; ID1b: wo der Plan die ID-Schicht zu ≥ 90 %
                   trägt, GS aus osm_ids.py --ids: Ways ohne gemeinsamen Knoten bzw. Verbindung anderswo, ohne Lücke), HT7
  Gleis auf Gleis  GGk/GGv aus id_topologie.py (`--idtopo`, ID1c, Eichung 6.12. 20/20: nur Knubbel zählen); ohne --idtopo GG (G0)
  Weichen-Orte     HT8a–d (topologie_register.py: Weiche doppelt, fehlt, von Hand, Spurwechsel geteilt)
  Fahrwege wie OSM HT1–HT6 (hauptgleis.py); mit --idtopo HT1–HT5 aus id_topologie.py (logische Verbindung, Daniel 7.12.)
  lose Enden       GE (G0: Gleisende ohne Prellbock, Pfeil oder Einmündung)
  Portale          PT1/PT3/PT4 aus portale_pruefung.py (`--portale`, 20.12.: Portal fehlt / ohne OSM-Stelle / doppelt)
Nicht hier (Parallelität/Ruhe, später): GQ, GP, GT, GW.
Ausgabe: inventur.json (Zeilen mit Schlüssel, Plan, Regel, Lage), inventur.md, inventur.svg (Karte «Topologie-Inventur»).
"""
import json, os, sys, glob, collections, re
from xml.sax.saxutils import escape
arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
GR, HT, OUT = arg("--grund"), arg("--ht"), arg("--out")
TOPO = [f for f in (arg("--topo", "") or "").split(",") if f and os.path.exists(f)]
AUSF = arg("--ausnahmen")
HWF = arg("--hinweise")
PORT = arg("--portale")             # T0 «Portale» (20.12.): Befunde aus portale_pruefung.py --out
IDTOPO = arg("--idtopo")            # ID1c: GG als Knubbel aus der ID-Schicht (id_topologie.py --alle), ersetzt G0-GG
HT_ID = ("HT1", "HT2", "HT3", "HT4", "HT5", "HT6")   # mit --idtopo: Fahrwege aus id_topologie (logische Verbindung, 7.12.) statt hauptgleis
IDS = arg("--ids")                   # ID1b: Prüfungen auf der OSM-ID-Schicht (osm_ids.py --alle), ersetzen GS/HT8a je Plan
ID_PLAENE, ID_BEF = set(), {}
if IDS and os.path.isdir(IDS):
    for f in sorted(glob.glob(os.path.join(IDS, "*.json"))):
        J = json.load(open(f)); a_ = J.get("abdeckung") or {}
        if (a_.get("anteil_mit_id") or 0) + (a_.get("anteil_nur_strecke") or 0) >= 0.9:
            ID_PLAENE.add(J["plan"]); ID_BEF[J["plan"]] = J.get("befunde", [])              # Daniels Topologie-Pins als Zeilen (spurplan/topologie_hinweise.json)
os.makedirs(OUT, exist_ok=True)
ART = collections.OrderedDict([("Kreuzungen", ("GS", "HT7")), ("Gleis auf Gleis", ("GGk", "GGv", "GG")),
                               ("Weichen-Orte", ("HT8a", "HT8b", "HT8c", "HT8d", "HT9")),
                               ("Fahrwege wie OSM", ("HT1", "HT2", "HT3", "HT4", "HT5", "HT6")), ("lose Enden", ("GE",)),
                               ("Portale", ("PT1", "PT3", "PT4")),   # Daniel 20.12. 20:22: jeder Tunnel 2 Portale an der OSM-Stelle (portale_pruefung.py)
                               ("Perrons", ())])   # Daniel 18.12. 21:34: Perronlage als Fehlerart in T0 (vorerst nur Pins)
ART_VON = {r: a for a, rs in ART.items() for r in rs}
ART_VON["Pin"] = None                # Zeile aus einem Hinweis Daniels: Fehlerart steht im Hinweis
AUSN = {}
if AUSF and os.path.exists(AUSF): AUSN = {a["schluessel"]: a for a in json.load(open(AUSF)).get("ausnahmen", [])}
zeilen = []
WERKZEUG = {"blaupause", "blaupause2", "pruefstand", "fragen", "osm_verdacht", "wirkung", "topologie_inventur", "schalter_inventur"}
def add(plan, regel, text, x=None, y=None, schluessel=None, **kw):
    if regel not in ART_VON or plan in WERKZEUG: return
    k = schluessel or f"{plan}:{regel}:{round(x or 0)}:{round(y or 0)}"
    z = dict(schluessel=k, plan=plan, regel=regel, art=kw.pop("art", None) or ART_VON[regel], text=text, x=x, y=y, **kw)
    a_ = AUSN.get(k); z["status"] = "ausnahme" if a_ else "offen"
    if a_: z["ausnahme"] = a_.get("grund")
    zeilen.append(z)
for d in (GR, HT):
    for f in sorted(glob.glob(os.path.join(d or "/nix", "*.json"))):
        plan = os.path.basename(f)[:-5]
        try: J = json.load(open(f))
        except Exception: continue
        for b in J.get("befunde", []):
            if d == GR and b["regel"] == "GS" and plan in ID_PLAENE: continue      # GS aus den IDs (unten)
            if d == GR and b["regel"] == "GG" and IDTOPO: continue                  # GG aus id_topologie (unten)
            if d == HT and b["regel"] in HT_ID and IDTOPO: continue                 # HT1–5 aus id_topologie (unten, 7.12.)
            add(plan, b["regel"], b.get("text", ""), b.get("x"), b.get("y"))
for plan, bs in ID_BEF.items():
    for b in bs:
        k = f'{plan}:HT8a:{b["weichen"][0]}' if b["regel"] == "HT8a" else None
        if k and any(z["regel"] == "HT8a" and b["weichen"][0] in (z.get("weichen") or []) for z in zeilen): continue
        add(plan, b["regel"], b.get("text", ""), b.get("x"), b.get("y"), schluessel=k, weichen=b.get("weichen"), quelle="IDs")
if IDTOPO and os.path.isdir(IDTOPO):
    for f in sorted(glob.glob(os.path.join(IDTOPO, "*.json"))):
        J = json.load(open(f))
        for b in J.get("befunde", []):
            if b["regel"] in ("GGk", "GGv") or b["regel"] in HT_ID:
                add(J["plan"], b["regel"], b.get("text", ""), b.get("x"), b.get("y"), ways=b.get("ways"), quelle="id_topologie")
if PORT and os.path.isdir(PORT):
    for f in sorted(glob.glob(os.path.join(PORT, "*.json"))):
        J = json.load(open(f))
        if "plan" not in J: continue
        for b in J.get("befunde", []):
            add(J["plan"], b["regel"], b.get("text", ""), b.get("x"), b.get("y"), schluessel=f'{J["plan"]}:{b["regel"]}:{b.get("stelle") or str(round(b.get("x") or 0)) + ":" + str(round(b.get("y") or 0))}', quelle="portale")
for f in TOPO:
    J = json.load(open(f)); plan = J["region"]
    for s in J.get("stellen", []):
        l = s.get("lage") or [None, None]
        add(plan, s["regel"], f'{s["text"]}: {s.get("strecke") or ""} {", ".join(s.get("orte") or [])} '
            f'{"; ".join(s.get("grund") or [])} (OSM {", ".join(str(w) for w in s.get("weichen", [])[:3])})'.strip(),
            l[0], l[1], schluessel=s["schluessel"], weichen=s.get("weichen"), lagen=s.get("lagen"))
if HWF and os.path.exists(HWF):
    for h in json.load(open(HWF)).get("hinweise", []):
        add(h["plan"], "Pin", f'Hinweis Daniel {h["pin"][:4]}: {h["text"]}', h.get("x"), h.get("y"), schluessel=f'pin:{h["pin"]}', art=h["art"], pin=h["pin"])
offen = [z for z in zeilen if z["status"] == "offen"]
zaehl = collections.Counter(z["art"] for z in offen)
je_plan = collections.Counter(z["plan"] for z in offen)
json.dump(dict(offen=len(offen), ausnahmen=len(zeilen) - len(offen), je_art=zaehl, je_regel=collections.Counter(z["regel"] for z in offen),
               je_plan=je_plan, zeilen=zeilen), open(os.path.join(OUT, "inventur.json"), "w"), ensure_ascii=False, indent=1)
md = [f"# Topologie-Inventur – offen {len(offen)} (Ziel 0), Ausnahmen {len(zeilen) - len(offen)}", "",
      "| Fehlerart | offen | Regeln |", "|---|---|---|"]
for a, rs in ART.items():
    md.append(f"| {a} | {zaehl.get(a, 0)} | " + ", ".join(f"{r} {sum(1 for z in offen if z['regel'] == r and z['art'] == a)}" for r in rs + ("Pin",)) + " |")
md += ["", "| Plan | offen |", "|---|---|"] + [f"| {p} | {n} |" for p, n in je_plan.most_common()]
open(os.path.join(OUT, "inventur.md"), "w").write("\n".join(md) + "\n")
# Karte: Übersicht oben, dann je Fehlerart die Zeilen (Nr · Plan · Regel · Text · Lage); Antwort per Pin auf die Zeile:
# «F» = Fehler (bleibt offen), «A» = Ausnahme (Claude trägt sie in spurplan/topologie_ausnahmen.json ein)
FONT = "Fira Sans, Source Sans 3, Helvetica, Arial, sans-serif"
W, ZH = 1500, 17
o, y = [], 40
o.append(f'<text x="20" y="{y}" font-size="26" font-weight="700" fill="#00862f">Topologie-Inventur – offen {len(offen)} · Ziel 0</text>'); y += 26
o.append(f'<text x="20" y="{y}" font-size="13" fill="#444">Alle Pläne der Seite, absolut (keine Basis). Pin auf eine Zeile: «F» = Fehler, «A» = Ausnahme (mit Grund). '
         f'Reihenfolge des Abbaus: Kreuzungen → Gleis auf Gleis → Weichen-Orte → Fahrwege wie OSM → lose Enden → Portale → Perrons.</text>'); y += 26
for a, rs in ART.items():
    o.append(f'<text x="20" y="{y}" font-size="14" font-weight="700">{escape(a)}: {zaehl.get(a, 0)}</text>')
    o.append(f'<text x="260" y="{y}" font-size="13" fill="#444">' + escape(" · ".join(f"{r} {sum(1 for z in offen if z['regel'] == r and z['art'] == a)}" for r in rs + ("Pin",))) + '</text>'); y += 18
y += 6
o.append(f'<text x="20" y="{y}" font-size="13" fill="#444">Pläne: ' + escape(", ".join(f"{p} {n}" for p, n in je_plan.most_common(14))) + (" …" if len(je_plan) > 14 else "") + '</text>'); y += 24
nr = 0
for a, rs in ART.items():
    zs = [z for z in zeilen if z["art"] == a]
    if not zs: continue
    y += 10; o.append(f'<rect x="10" y="{y - 16}" width="{W - 20}" height="24" fill="#eef5ef"/>')
    o.append(f'<text x="20" y="{y}" font-size="16" font-weight="700" fill="#00862f">{escape(a)} – {sum(1 for z in zs if z["status"] == "offen")} offen</text>'); y += 22
    for z in sorted(zs, key=lambda z: (z["status"] != "offen", z["regel"] != "Pin", z["plan"], z["regel"], z["x"] or 0)):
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

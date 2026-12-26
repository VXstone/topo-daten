"""Schalter-Probe für die Karte «Schalter-Inventur» (Schritt V2a, 4.12.2026, REGELN Kopf «SP»).

  python3 spurplan/code/schalter_probe.py --out <ordner> [--nur <plan@herkunft|schalter>]

Für jede Stelle «Schalter nur hier an/aus» (code/schalter_inventur.py) eines Bahnhofplans: den Plan zweimal mit derselben
Kette bauen wie im Workflow (schema --nowarp → warp → schema → warp → schema → bare, danach vorlage/kreuzungsbahnhof wie
region_olten_lauf) – einmal wie heute, einmal mit dem Schalter auf seinem Standard («Regel wie überall»). Ergebnis je Stelle:
<out>/<id>_heute.svg, <out>/<id>_wie_ueberall.svg und probe.json (gleich / anders / Fehler). Ändert nichts im Repo.
Stellen des Linien-Regionen-Wegs (region_lauf.py) und Regionen-Optionen brauchen einen ganzen Regionallauf: «nicht geprobt».
"""
import glob, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); SP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import schalter_inventur as si

CODE = ("spurplan_schema.py", "spurplan_warp.py", "spurplan_check.py", "vorlage.py", "viewbox_text.py", "osm_abgleich.py",
        "osm_ids.py", "gleisfaecher.py", "topologie_orte.py", "kreuzungsbahnhof.py", "qualitaet.py")


def optionen(datei, b):
    d = os.path.dirname(datei)
    for k in ("werkstatt/olten/region_olten.json", "werkstatt/ne/region_ne.json"):
        K = json.load(open(os.path.join(SP, k)))
        if os.path.dirname(k) == d and b in K.get("bahnhoefe", {}): return K["bahnhoefe"][b], []
        for v in K.get("varianten", []):
            if d == os.path.join(os.path.dirname(k), v["ordner"]): return v.get("optionen", []), v.get("nachlauf", [])
    B = json.load(open(os.path.join(SP, "bahnhoefe.json")))
    if d.startswith("bahnhoefe/") and b in B: return B[b].get("optionen", []), []
    return [], []


def bauen(w, b, opt, nachlauf):
    py = [sys.executable]
    for a in (["spurplan_schema.py", "--src", f"{b}.json", "--nowarp"] + opt, ["spurplan_warp.py", b],
              ["spurplan_schema.py", "--src", f"{b}.json"] + opt, ["spurplan_warp.py", b],
              ["spurplan_schema.py", "--src", f"{b}.json"] + opt):
        r = subprocess.run(py + a, cwd=w, capture_output=True, text=True, timeout=900)
        if r.returncode: return (r.stdout + r.stderr)[-400:]
    ov = json.load(open(os.path.join(w, f"{b}_override.json")))
    if "vorlage" in ov: subprocess.run(py + ["vorlage.py", b], cwd=w, capture_output=True, timeout=900)
    elif any(k in (ov.get("zeichnen") or {}) for k in ("weichen", "netz_ergaenzen")):
        subprocess.run(py + ["vorlage.py", "--weichen", b], cwd=w, capture_output=True, timeout=900)
    for n in nachlauf: subprocess.run(py + [n, b], cwd=w, capture_output=True, timeout=900)
    subprocess.run(py + ["viewbox_text.py", f"{b}_spurplan.svg"], cwd=w, capture_output=True)
    return None


def zeichnung(svg):
    s = re.sub(r'<g class="osm-ids".*?</g>', "", svg, flags=re.S)
    return re.sub(r"<!--.*?-->", "", s, flags=re.S)


def main():
    OUT = sys.argv[sys.argv.index("--out") + 1]; NUR = sys.argv[sys.argv.index("--nur") + 1] if "--nur" in sys.argv else None
    os.makedirs(OUT, exist_ok=True)
    r = si.inventur(); erg = []
    for x in r["nur_hier"]:
        sid = f"{x['plan']}|{x['schalter']}"
        if NUR and NUR != sid: continue
        e = dict(id=sid, **{k: x[k] for k in ("plan", "schalter", "wert", "standard", "art", "datei")})
        if not x["datei"].endswith("_override.json") or x["standard"] is None:
            e["ergebnis"] = "nicht geprobt (ganzer Regionallauf nötig)" if x["standard"] is not None else "nicht geprobt (Standard unbekannt)"
            erg.append(e); continue
        src = os.path.join(SP, x["datei"]); d = os.path.dirname(src); b = os.path.basename(src)[:-len("_override.json")]
        opt, nach = optionen(os.path.dirname(x["datei"]), b)
        fid = re.sub(r"[^a-z0-9_]+", "_", sid.lower())
        svgs = {}
        for fall in ("heute", "wie_ueberall"):
            w = f"/tmp/schalter_probe/{fid}/{fall}"; shutil.rmtree(w, ignore_errors=True); os.makedirs(w)
            for f in os.listdir(d):
                if os.path.isfile(os.path.join(d, f)): shutil.copy(os.path.join(d, f), w)
            for f in CODE: shutil.copy(os.path.join(HERE, f), w)
            if os.path.exists(os.path.join(HERE, "linienenden.json")): shutil.copy(os.path.join(HERE, "linienenden.json"), w)
            if fall == "wie_ueberall":
                ov = json.load(open(os.path.join(w, f"{b}_override.json")))
                cfg = ov.setdefault("cfg", {})
                (cfg.setdefault("rules", {}) if x["schalter"] in (cfg.get("rules") or {}) else cfg)[x["schalter"]] = x["standard"]
                json.dump(ov, open(os.path.join(w, f"{b}_override.json"), "w"), ensure_ascii=False, indent=1)
            f_ = bauen(w, b, opt, nach)
            if f_: e["ergebnis"] = f"Fehler ({fall}): {f_[-200:]}"; break
            svgs[fall] = open(os.path.join(w, f"{b}_spurplan.svg"), encoding="utf-8").read()
            open(os.path.join(OUT, f"{fid}_{fall}.svg"), "w").write(svgs[fall])
        if "ergebnis" not in e:
            e["ergebnis"] = "gleich" if zeichnung(svgs["heute"]) == zeichnung(svgs["wie_ueberall"]) else "anders"
        e["bild"] = fid
        print(sid, "→", e["ergebnis"], flush=True)
        erg.append(e)
    json.dump(erg, open(os.path.join(OUT, "probe.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

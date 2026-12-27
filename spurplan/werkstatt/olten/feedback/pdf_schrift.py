"""Schrift für den PDF-Export der Feedback-Seite (Daniel 27.12.2026): Fira Sans 400/600 auf die nötigen Zeichen kürzen.
  python3 feedback/pdf_schrift.py <FiraSans-Regular.ttf> <FiraSans-SemiBold.ttf>  -> feedback/pdf_schrift.json
Nur nötig, wenn Zeichen dazukommen sollen (ZEICHEN); bauen.py liest die fertige JSON-Datei. Braucht fonttools.
Fira Sans: SIL Open Font License 1.1, https://github.com/google/fonts/tree/main/ofl/firasans"""
import base64, io, json, os, sys
from fontTools import subset
from fontTools.ttLib import TTFont

ZEICHEN = [*range(0x20, 0x7F), *range(0xA0, 0x180), *map(ord, "–—‘’“”„•…‹›€←↑→↓")]
aus = {"_lizenz": "Fira Sans, SIL Open Font License 1.1"}
for gewicht, pfad in zip(("400", "600"), sys.argv[1:3]):
    f = TTFont(pfad)
    o = subset.Options(); o.layout_features = []; o.hinting = False; o.notdef_outline = True
    o.drop_tables += ["GSUB", "GPOS", "GDEF", "DSIG"]
    s = subset.Subsetter(o); s.populate(unicodes=ZEICHEN); s.subset(f)
    k = 1000 / f["head"].unitsPerEm
    z = {chr(c): [f.getGlyphID(n), round(f["hmtx"][n][0] * k)] for c, n in sorted(f.getBestCmap().items())}
    h = f["head"]
    b = io.BytesIO(); f.save(b)
    aus[gewicht] = dict(name="FiraSans-" + {"400": "Regular", "600": "SemiBold"}[gewicht],
                        bbox=[round(v * k) for v in (h.xMin, h.yMin, h.xMax, h.yMax)],
                        auf=round(f["hhea"].ascent * k), ab=round(f["hhea"].descent * k),
                        zeichen=z, ttf=base64.b64encode(b.getvalue()).decode())
    fehlt = [chr(c) for c in ZEICHEN if chr(c) not in z]
    print(gewicht, len(b.getvalue()), "Bytes,", len(z), "Zeichen, nicht in der Schrift:", "".join(fehlt) or "–")
json.dump(aus, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pdf_schrift.json"), "w"), ensure_ascii=False, separators=(",", ":"))

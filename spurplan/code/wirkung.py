"""
Wirkung der Regeln je Planart (Schritt W0, 28.11.2026; Daniel 27.11.: «Wie soll ich wissen, was wo wirkt?»).

Liest aus spurplan/REGELN.md die Spalte «heute aktiv in» (Ebenen 1–3) bzw. «aktiv» (Ebene 4) und macht daraus eine
Tabelle Regel × Planart mit gilt (✓) / teilweise (½) / fehlt (✗). Einzige Quelle bleibt REGELN.md – hier steht nur, wie
die Kürzel der Spalte gelesen werden (Kopf «Felder je Regel» in REGELN.md):

  alle                      → alle Planarten
  alle Regionen, Regionalpläne, Reg  → nur Regionalpläne
  alle Bahnhofspläne        → nur Bahnhofpläne
  LR                        → Linien-Regionen (MOB, Vereina, SZU), Bahnhof- und Regionalplan
  O / Olten, NE             → Werkstatt Olten bzw. Neuchâtel
  MOB, Vereina, SZU         → nur diese Linien-Region (zählt als ½ in der Spalte LR)
  fehlt                     → nirgends;  «<Planart>: fehlt» → dort nicht
  Kürzel (Text)             → teilweise (½), ausser der Text ist nur ein Beleg (Testfall, Prüfung, Suche)
  « – …» am Ende            → Anmerkung, zählt nicht
Was der Leser nicht versteht, steht als «?» in der Tabelle und als Warnung (regeln_lint).

  python3 wirkung.py REGELN.md --json wirkung.json --svg wirkung.svg [--md wirkung.md]
"""
import re, sys, json, argparse, html

SPALTEN = [  # (Schlüssel, Kopf, Planart)
    ("LB", "LR Bf", "Linien-Regionen MOB/Vereina/SZU – Bahnhofpläne"),
    ("LR", "LR Reg", "Linien-Regionen – Regionalplan"),
    ("OB", "Olten Bf", "Werkstatt Olten – Bahnhofpläne"),
    ("OR", "Olten Reg", "Werkstatt Olten – Regionalplan"),
    ("NB", "NE Bf", "Werkstatt Neuchâtel – Bahnhofpläne"),
    ("NR", "NE Reg", "Werkstatt Neuchâtel – Regionalplan"),
    ("RB", "Repo-Bf", "Repo-Bahnhöfe Konolfingen, Solothurn, Neuchâtel, Vauseyon"),
]
ALLE = [k for k, _, _ in SPALTEN]
BF = ["LB", "OB", "NB", "RB"]; REG = ["LR", "OR", "NR"]
UMFANG = [  # (Muster am Anfang des Segments, Spalten, Teil?)  – längere zuerst
    (r"alle bahnhofspl(ä|ae)ne", BF, False),
    (r"alle regionen|regionalpl(ä|ae)ne|regionalplan|reg\b", REG, False),
    (r"alle", ALLE, False),
    (r"lr\b|linien-regionen", ["LB", "LR"], False),
    (r"o\b|olten", ["OB", "OR"], False),
    (r"ne\b|neuch", ["NB", "NR"], False),
    (r"mob\b|vereina\b|szu\b|killwangen\b", ["LB", "LR"], True),
    (r"stummel", ALLE, True),
    (r"regionalstrecke|strecke", REG, True),
    (r"bahnhofplan|bahnhof\b", BF, True),
]
BELEG = re.compile(r"testfall|prüfung|pruefung|suche|vollständig|vollstaendig", re.I)
SYM = {2: "✓", 1: "½", 0: "✗", -1: "–", None: "?"}
WORT = {2: "gilt", 1: "teils", 0: "fehlt", -1: "–", None: "?"}   # in der Karte Wörter (Schrift ohne ✓/✗ auf manchen Geräten)


def _klar(t):
    return re.sub(r"\s+", " ", re.sub(r"[*`]", "", t)).strip()


def _kurz(text, n=70):
    t = _klar(text)
    m = re.match(r"(.{6,90}?)(:|\.(?!\d)|\s\(|;)", t)
    t = m.group(1) if m else t
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def _teilen(z):
    """an «,», «;» und « / » teilen, nicht innerhalb von Klammern"""
    out, tiefe, cur, i = [], 0, "", 0
    while i < len(z):
        ch = z[i]
        if ch == "(": tiefe += 1
        elif ch == ")": tiefe = max(0, tiefe - 1)
        if tiefe == 0 and (ch in ",;" or z.startswith(" / ", i)):
            out.append(cur); cur = ""; i += 3 if ch == " " else 1; continue
        cur += ch; i += 1
    return out + [cur]


def lesen(zelle):
    """Zelle «heute aktiv in» → ({spalte: 2/1/0}, unverstanden)"""
    z = _klar(zelle)
    z = re.split(r"\s[–—-]\s", z)[0]                       # Anmerkung abschneiden
    w = {k: 0 for k in ALLE}; rest = []
    teile = [s.strip() for s in _teilen(z) if s.strip()]
    if not teile: return None, [zelle]
    for s in teile:
        sl = s.lower()
        if sl.startswith("fehlt"):
            continue
        m_f = re.match(r"(.+?):\s*fehlt", sl)                   # «Olten: fehlt»
        if m_f:
            for pat, sp, _ in UMFANG:
                if re.match(pat, m_f.group(1).strip()):
                    for k in sp: w[k] = 0
                    break
            continue
        if re.search(r"\bfest\b", sl):                          # «Basel/Bern fest»: nicht aus Code, Anmerkung
            continue
        m_t = re.match(r"([^:()]+):\s*(.+)", s)                  # «Knick zwischen Betriebspunkten: SZU (…)» = Teil der Regel
        if m_t and not m_t.group(2).lower().startswith("fehlt"):
            s = m_t.group(2) + " (" + m_t.group(1) + ")"; sl = s.lower()
        if re.match(r"sonst\b", sl):                            # «sonst … von Hand» = übrige teilweise
            for k in ALLE: w[k] = max(w[k], 1)
            continue
        for pat, sp, teil in UMFANG:
            m = re.match(pat, sl)
            if not m: continue
            nach = s[m.end():].strip()
            det = re.match(r"\((.*)\)", nach)
            stufe = 1 if teil else 2
            if det and not BELEG.search(det.group(1)): stufe = 1
            elif nach and not det and re.search(r"\bnur\b|offen|ausser", nach, re.I): stufe = 1
            if re.search(r"\bnur\b", sl[: m.start()] + (det.group(1) if det else "")): stufe = 1
            for k in sp: w[k] = max(w[k], stufe)
            break
        else:
            m2 = re.match(r"(.+?)\s+(offen|fehlt)\b", sl)
            if m2: continue
            rest.append(s)
    # «X offen» nach einem Umfang (2.7 «Bahnhofplan-Bündel offen»): Bahnhofpläne höchstens ½
    if re.search(r"bahnhofplan[^,;]*offen", z, re.I):
        for k in BF: w[k] = min(w[k], 1) if w[k] else 0
    return w, rest


def regeln(md_text):
    out = []; kopf = None; ebene = None
    for zeile in md_text.splitlines():
        if zeile.startswith("## "):
            m = re.match(r"## (\d)\.", zeile); ebene = int(m.group(1)) if m else None; kopf = None; continue
        if not zeile.startswith("|"): continue
        c = [x.strip() for x in zeile.strip().strip("|").split("|")]
        if c and c[0] == "Nr": kopf = c; continue
        if set(zeile.strip()) <= set("|-: ") or not kopf: continue
        if kopf[-1] not in ("heute aktiv in", "aktiv") or len(c) != len(kopf): continue
        text = c[2] if kopf[1] == "Muster" else c[1]
        titel = _klar(c[1]) if kopf[1] == "Muster" else _kurz(text)
        w, rest = lesen(c[-1])
        if w:   # Regel der Region gilt nicht für Bahnhofpläne und umgekehrt: «–» statt «✗»
            nur_bf = bool(re.search(r"alle bahnhofspl", c[-1], re.I))
            for k in (REG if nur_bf else BF if ebene == 4 else []):
                if w[k] == 0: w[k] = -1
        out.append(dict(nr=c[0], ebene=ebene, titel=titel, zelle=_klar(c[-1]), wirkung=w, unverstanden=rest))
    return out


def fehlt_in(R, spalten):
    """Regeln, die in einer der Spalten nicht (✗) oder nur teilweise (½) wirken → (fehlt, teil)"""
    def _m(r): v = [r["wirkung"][k] for k in spalten if r["wirkung"][k] >= 0]; return min(v) if v else 2
    f = [r["nr"] for r in R if r["wirkung"] and _m(r) == 0]
    t = [r["nr"] for r in R if r["wirkung"] and _m(r) == 1]
    return f, t


def svg(R, stand=""):
    zh, x0, wn, wt, ws = 22, 20, 52, 470, 74
    W = x0 + wn + wt + ws * len(SPALTEN) + 20; H = 150 + zh * (len(R) + 4)
    F = {2: "#d9f2dc", 1: "#ffe9b3", 0: "#f6d0d0", -1: "#f4f4f4", None: "#ddd"}
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">',
         f'<rect width="100%" height="100%" fill="#fff"/>',
         f'<text x="{x0}" y="34" font-size="22" font-weight="700">Wirkung der Regeln je Planart</text>',
         f'<text x="{x0}" y="58" font-size="13" fill="#555">Automatisch aus REGELN.md, Spalte «heute aktiv in» · gilt · teils (nur ein Teil der Regel oder nur ein Teil der Pläne) · fehlt · – betrifft diese Planart nicht · {html.escape(stand)}</text>',
         f'<text x="{x0}" y="78" font-size="13" fill="#555">Nicht aus Code (keine Regel wirkt): Thun, Ins, Murten, Kerzers (Referenzen), Basel, Bern, Blaupausen. Ebene 0 (Grundsätze) und 5 (Wünsche) wirken über die Regeln darunter.</text>']
    y = 110
    o.append(f'<text x="{x0}" y="{y}" font-size="13" font-weight="700">Nr</text><text x="{x0 + wn}" y="{y}" font-size="13" font-weight="700">Regel</text>')
    for i, (k, kopf, lang) in enumerate(SPALTEN):
        o.append(f'<text x="{x0 + wn + wt + ws * i + ws / 2}" y="{y}" font-size="12" font-weight="700" text-anchor="middle"><title>{html.escape(lang)}</title>{html.escape(kopf)}</text>')
    y += 8; eb = None
    for r in R:
        if r["ebene"] != eb:
            eb = r["ebene"]; y += 4
            o.append(f'<line x1="{x0}" x2="{W - 20}" y1="{y}" y2="{y}" stroke="#999"/>')
        y += zh
        o.append(f'<text x="{x0}" y="{y - 6}" font-size="13" font-weight="700">{r["nr"]}</text>'
                 f'<text x="{x0 + wn}" y="{y - 6}" font-size="13"><title>{html.escape(r["zelle"])}</title>{html.escape(r["titel"])}</text>')
        for i, (k, _, _) in enumerate(SPALTEN):
            v = r["wirkung"][k] if r["wirkung"] else None
            if r["unverstanden"] and v == 0: v = None
            xx = x0 + wn + wt + ws * i
            o.append(f'<rect x="{xx + 3}" y="{y - zh + 4}" width="{ws - 6}" height="{zh - 4}" fill="{F[v]}"/>'
                     f'<text x="{xx + ws / 2}" y="{y - 6}" font-size="13" text-anchor="middle">{WORT[v]}</text>')
    y += zh + 10
    n = {2: sum(1 for r in R if r["wirkung"] and min(v for v in r["wirkung"].values() if v >= 0) == 2)}
    o.append(f'<text x="{x0}" y="{y}" font-size="13" fill="#555">{len(R)} Regeln, davon {n[2]} überall «gilt». Ziel (V2, Entscheid 13.11.): jede Zeile ganz grün. Zelle antippen zeigt den Wortlaut der Spalte.</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("regeln"); ap.add_argument("--json"); ap.add_argument("--svg"); ap.add_argument("--md")
    ap.add_argument("--stand", default="")
    a = ap.parse_args()
    R = regeln(open(a.regeln).read())
    unklar = [r for r in R if r["unverstanden"] or r["wirkung"] is None]
    for r in unklar: print(f"WARNUNG Wirkung {r['nr']}: Spalte nicht gelesen: {r['unverstanden']}")
    if a.json:
        json.dump(dict(spalten=SPALTEN, regeln=R), open(a.json, "w"), ensure_ascii=False, indent=1)
    if a.svg: open(a.svg, "w").write(svg(R, a.stand))
    if a.md:
        L = ["| Nr | Regel | " + " | ".join(k for _, k, _ in SPALTEN) + " |", "|---|---|" + "---|" * len(SPALTEN)]
        for r in R:
            L.append(f"| {r['nr']} | {r['titel']} | " + " | ".join(SYM[r['wirkung'][k] if r['wirkung'] else None] for k, _, _ in SPALTEN) + " |")
        open(a.md, "w").write("\n".join(L) + "\n")
    print(f"Wirkung: {len(R)} Regeln, {len(unklar)} unklar")


if __name__ == "__main__":
    main()

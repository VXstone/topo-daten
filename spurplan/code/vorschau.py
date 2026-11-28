"""
Vorschau-Karten (Schritt W0, 28.11.2026; Arbeitsregel UEBERGABE Abschnitt 0 «kein Code-Stand bleibt länger als einen Chat
unveröffentlicht»). Hat ein Plan in diesem Lauf einen NEUEN Befund der Sperren G0 oder HT, zeigt seine Karte weiter die zuletzt
veröffentlichte Fassung, und der neue Stand kommt als eigene Karte «Vorschau: <Plan>» gleich daneben – mit den neuen Befunden in
der Stand-Zeile. So kann die Seite trotz roter Sperre veröffentlicht werden, ohne dass ein schlechterer Plan als Hauptkarte gilt.

  python3 vorschau.py --seite index.html --plaene <dir> --log grundpruefung_log.txt --log hauptgleis_log.txt \
      --seit <ergebnisse-Commit der veröffentlichten Fassung> --version <veröffentlichte Version> [--json vorschau.json]
Läuft im Workflow seite nach der Regression (die Karte trägt dann deren Einordnung schon im Label).
"""
import re, sys, json, argparse, subprocess


def neu_befunde(logs):
    out = {}
    for f in logs:
        try: zeilen = open(f).read().splitlines()
        except OSError: continue
        for z in zeilen:
            m = re.match(r"NEU (\S+) (\S+): (\d+) -> (\d+)", z)
            if m:
                was = "HT" if "hauptgleis" in f else "G0"
                out.setdefault(m.group(1), []).append(f"{was} {m.group(2)} {m.group(3)}→{m.group(4)}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seite", required=True); ap.add_argument("--plaene", required=True)
    ap.add_argument("--log", action="append", default=[]); ap.add_argument("--seit", default="")
    ap.add_argument("--version", type=int, default=0); ap.add_argument("--json")
    a = ap.parse_args()
    neu = neu_befunde(a.log)
    html = open(a.seite).read()
    m = re.search(r"const PLANS = (\[.*?\]);\n", html, re.S)
    plans = json.loads(m.group(1)); out = []; liste = []
    for p in plans:
        out.append(p)
        k = p.get("key")
        if k not in neu: continue
        bef = ", ".join(neu[k])
        alt = None
        if a.seit:
            r = subprocess.run(["git", "show", f"{a.seit}:ergebnisse/seite/plaene/{k}.svg"], capture_output=True)
            if r.returncode == 0: alt = r.stdout.decode()
        v = dict(p, key=f"{k}__vorschau", name=f"Vorschau: {p['name']}", counts=None, status=None, vorschau=True,
                 label=f"Vorschau – nicht freigegeben, neuer Befund: {bef}",
                 stand=(p.get("stand") or "") + f" · VORSCHAU: neuer Code, Sperre rot ({bef})")
        v.pop("anker", None)
        if alt is None:          # kein veröffentlichter Plan: die Karte selbst ist die Vorschau
            out[-1] = v; liste.append(dict(key=k, befunde=neu[k], ersetzt=False)); continue
        open(f"{a.plaene}/{k}__vorschau.svg", "w").write(p["svg"])
        open(f"{a.plaene}/{k}.svg", "w").write(alt)
        st = re.sub(r" · Plan aus Code .*$", "", p.get("stand") or "")
        p.update(svg=alt, label=f"Fassung v{a.version} (zuletzt veröffentlicht) · neuer Stand: Karte «Vorschau»",
                 stand=f"{st} · dieser Plan bleibt auf Fassung v{a.version}: neuer Code hat die Sperre nicht bestanden ({bef})",
                 stand_alt=True)
        p.pop("anker", None)
        out.append(v); liste.append(dict(key=k, befunde=neu[k], ersetzt=True))
    html = html[:m.start(1)] + json.dumps(out, ensure_ascii=False).replace("</", "<\\/") + html[m.end(1):]
    if liste:
        html = re.sub(r'(<span class="sub">)([^<]*)(</span>)', lambda m_: m_.group(1) + m_.group(2) +
                      f" · Vorschau (Sperre rot): {', '.join(x['key'] for x in liste)}" + m_.group(3), html, count=1)
    open(a.seite, "w").write(html)
    if a.json: json.dump(liste, open(a.json, "w"), ensure_ascii=False, indent=1)
    print(f"Vorschau: {len(liste)} Pläne" + (" – " + "; ".join(f"{x['key']} ({', '.join(x['befunde'])})" for x in liste) if liste else ""))


if __name__ == "__main__":
    main()

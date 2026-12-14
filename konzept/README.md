# SK1 – Konzepttest Netzskelett + Bahnhofblöcke (Branch `konzept-skelett`, nie nach main ohne Daniels Entscheid)

Schritt SK1 (Daniel 12.12.2026, `spurplan/schritte.json`). Von Hand, ohne Kern-Code; Artefakt «Konzept Netzskelett»
(https://claude.ai/artifact/18DCn6uV7Ls6Bhr9MUZCev). Die Skripte brauchen `pilot/sat_layout.py`, `pilot/region.py` (Branch `pilot-sat`).

| Teil | Skript | Ausgabe |
|---|---|---|
| (a) Topologie alt / Pilot je T0-Stelle | `topo_vergleich.py <inventur.json> <plaene> <osm_ids> <schweiz_bahn.json.gz> <pilot> <aus.json>` | `ergebnis/topo_vergleich.json` |
| (b) Schnitte nach Ruhe | `schnitte.py <osm> <betriebspunkte.json> <pilot> <aus> --region baden_limmattal --umfang …` / `--region olten --werkstatt spurplan/werkstatt/olten` | `ergebnis/karten/*_schnitte.json` (+ PNG) |
| (c) Skelett + Blöcke aus OSM | `schnitte.py … --region konolfingen --bbox 46.832,46.93,7.572,7.705` (schreibt `*_skelett.pkl`), dann `osm_test.py <skelett.pkl> <aus> <name>` | `seite/osm/*.svg`, `*_osm_test.json` |
| (d) Nähte + gleicher Haltepunkt-Abstand (14.12.) | `naehte.py <skelett.pkl> <aus> <name> [--D 200,280,360] [--bild 280] [--w 2]` (nutzt `osm_test.py`) | `ergebnis/naehte/*_naehte.json`, `seite/naehte/*.svg` |
| (c, zurückgezogen 13.12.) von Hand | `bilder.py` | – (Ports von Hand falsch: Würenlos, Baden Oberstadt, Mellingen, Langacher) |
| Seite | `seite/index.html` | Artefakt |

Ergebnis 12.12.2026: (a) 289 Stellen – 97 entstehen schon im alten Graph (70 Graph, 23 Striche ohne OSM-ID, 4 Handlinien), 85 erst
beim Zeichnen, 2 OSM, 105 in Plänen ohne ID-Schicht (Basel, Bern, Thun); 55 Pins nur nach Text. (b) Ruhe = gestaucht ≥ 120 px (≈ 580 m),
quer ≤ 60 m; Baden–Limmattal 10 Blöcke = 10 Fenster (Mägenwil West abweichend), Olten 21 Blöcke statt 15 Pläne (Olten + Olten Hammer eins,
Mini-Blöcke Spurwechsel). (c) aus OSM (13.12., ersetzt die Handfassung): Baden–Limmattal Ecken 19 → 14, S-Knicke 4 → 3; Konolfingen Ecken 11 → 8, S-Knicke 2 → 1 (nur 0° → ±45°); übrige S-Knicke aus echten Kurven (Thun-Linie verlässt Konolfingen mit 72°). Nähte und gleicher Haltepunkt-Abstand nicht getestet.

Ergebnis 14.12.2026 (d): Konolfingen (Baum, keine Schleife) – alle 7 Abschnitte gleich, 2 kleine Nähte (+14/+11 px), nichts kippt,
Ecken 9 / S-Knicke 1. Baden–Limmattal (Schleife, D = 280) – Richtung wie OSM: 5/11 Abschnitte gleich (0,73–1,52); alle gleich nur mit
Richtungen bis 53° verbogen, dann Reihenfolge O/W falsch und Neuenhof im Block Würenlos. Nähte: 2 (Killwangen–Langacher +115 px,
Baden/Baden Oberstadt +52 px), keine durch einen Block, kippt Dättwil–Mellingen 22°, Abstand danach 0,82–1,49; ohne Naht ähnlich.
Nicht gelöst: Stränge durch fremde Bahnhöfe (Wettingen–Baden durch Baden Oberstadt, Baden Oberstadt–Dättwil durch Wettingen).
Ecken 23 / S-Knicke 8 gegen 14 / 3 rein geografisch (c).
Daten: `schweiz_bahn.json.gz` (Release daten), `betriebspunkte.json`, `dienststellen.csv.gz` (Release vorbereitung);
Umfang `pilot/region_umfang.py baden_limmattal` (Branch pilot-sat), dann `schnitte.py … --umfang <out>/baden_limmattal_umfang.json`.

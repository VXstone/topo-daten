# SK1 – Konzepttest Netzskelett + Bahnhofblöcke (Branch `konzept-skelett`, nie nach main ohne Daniels Entscheid)

Schritt SK1 (Daniel 12.12.2026, `spurplan/schritte.json`). Von Hand, ohne Kern-Code; Artefakt «Konzept Netzskelett»
(https://claude.ai/artifact/18DCn6uV7Ls6Bhr9MUZCev). Die Skripte brauchen `pilot/sat_layout.py`, `pilot/region.py` (Branch `pilot-sat`).

| Teil | Skript | Ausgabe |
|---|---|---|
| (a) Topologie alt / Pilot je T0-Stelle | `topo_vergleich.py <inventur.json> <plaene> <osm_ids> <schweiz_bahn.json.gz> <pilot> <aus.json>` | `ergebnis/topo_vergleich.json` |
| (b) Schnitte nach Ruhe | `schnitte.py <osm> <betriebspunkte.json> <pilot> <aus> --region baden_limmattal --umfang …` / `--region olten --werkstatt spurplan/werkstatt/olten` | `ergebnis/karten/*_schnitte.json` (+ PNG) |
| (c) Skelett + Blöcke aus OSM | `schnitte.py … --region konolfingen --bbox 46.832,46.93,7.572,7.705` (schreibt `*_skelett.pkl`), dann `osm_test.py <skelett.pkl> <aus> <name>` | `seite/osm/*.svg`, `*_osm_test.json` |
| (c, zurückgezogen 13.12.) von Hand | `bilder.py` | – (Ports von Hand falsch: Würenlos, Baden Oberstadt, Mellingen, Langacher) |
| Seite | `seite/index.html` | Artefakt |

Ergebnis 12.12.2026: (a) 289 Stellen – 97 entstehen schon im alten Graph (70 Graph, 23 Striche ohne OSM-ID, 4 Handlinien), 85 erst
beim Zeichnen, 2 OSM, 105 in Plänen ohne ID-Schicht (Basel, Bern, Thun); 55 Pins nur nach Text. (b) Ruhe = gestaucht ≥ 120 px (≈ 580 m),
quer ≤ 60 m; Baden–Limmattal 10 Blöcke = 10 Fenster (Mägenwil West abweichend), Olten 21 Blöcke statt 15 Pläne (Olten + Olten Hammer eins,
Mini-Blöcke Spurwechsel). (c) aus OSM (13.12., ersetzt die Handfassung): Baden–Limmattal Ecken 19 → 14, S-Knicke 4 → 3; Konolfingen Ecken 11 → 8, S-Knicke 2 → 1 (nur 0° → ±45°); übrige S-Knicke aus echten Kurven (Thun-Linie verlässt Konolfingen mit 72°). Nähte und gleicher Haltepunkt-Abstand nicht getestet.

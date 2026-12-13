# SK1 – Konzepttest Netzskelett + Bahnhofblöcke (Branch `konzept-skelett`, nie nach main ohne Daniels Entscheid)

Schritt SK1 (Daniel 12.12.2026, `spurplan/schritte.json`). Von Hand, ohne Kern-Code; Artefakt «Konzept Netzskelett»
(https://claude.ai/artifact/18DCn6uV7Ls6Bhr9MUZCev). Die Skripte brauchen `pilot/sat_layout.py`, `pilot/region.py` (Branch `pilot-sat`).

| Teil | Skript | Ausgabe |
|---|---|---|
| (a) Topologie alt / Pilot je T0-Stelle | `topo_vergleich.py <inventur.json> <plaene> <osm_ids> <schweiz_bahn.json.gz> <pilot> <aus.json>` | `ergebnis/topo_vergleich.json` |
| (b) Schnitte nach Ruhe | `schnitte.py <osm> <betriebspunkte.json> <pilot> <aus> --region baden_limmattal --umfang …` / `--region olten --werkstatt spurplan/werkstatt/olten` | `ergebnis/karten/*_schnitte.json` (+ PNG) |
| (c) Skelett, Blöcke, Nähte, Abgangswinkel | `bilder.py <aus>` (Lage von Hand) | `seite/bilder/*.svg`, `bilder.json` |
| Seite | `seite/index.html` | Artefakt |

Ergebnis 12.12.2026: (a) 289 Stellen – 97 entstehen schon im alten Graph (70 Graph, 23 Striche ohne OSM-ID, 4 Handlinien), 85 erst
beim Zeichnen, 2 OSM, 105 in Plänen ohne ID-Schicht (Basel, Bern, Thun); 55 Pins nur nach Text. (b) Ruhe = gestaucht ≥ 120 px (≈ 580 m),
quer ≤ 60 m; Baden–Limmattal 10 Blöcke = 10 Fenster (Mägenwil West abweichend), Olten 21 Blöcke statt 15 Pläne (Olten + Olten Hammer eins,
Mini-Blöcke Spurwechsel). (c) Wettingen–Killwangen (13.12. korrigiert: Würenlos–Killwangen an den Westköpfen, Baden Oberstadt Durchgangsbahnhof): S-Knicke 2 → 1, Ecken 17 → 16; Konolfingen Linie 430: Ecken 4 → 0.
Schräger Schnitt: Naht läuft nur durch ruhige Stränge, schräg gekreuzte Stränge kippen (Winkel frei), Blöcken weicht sie aus.

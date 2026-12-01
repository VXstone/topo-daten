# Hauptgleis-Topologie HT (REGELN 0.1 / Kopf «HT») – Plan aus Code gegen OSM, nur Hauptgleise

22 Pläne mit Netzmodell; Basis: spurplan/hauptgleis_basis.json [plaene]. Ziel ist 0 in jedem Plan; neue Befunde (Zunahme gegen Basis) machen den Workflow rot.

| Plan | HT1 | HT2 | HT3 | HT4 | HT5 | HT6 | HT7 | Summe |
|---|---|---|---|---|---|---|---|---|
| olten | 10 | 21 | 5 | 4 | 165 | · | · | 205 |
| aarau | 3 | 4 | · | 1 | 9 | · | · | 17 |
| solothurn | 2 | 1 | · | · | 14 | · | · | 17 |
| rothrist | 2 | **6** (Basis 4) | · | · | 5 | · | · | 13 |
| konolfingen | · | 2 | · | · | 6 | · | · | 8 |
| region | · | · | · | · | · | 0 ↓5 | 5 ↓10 | 5 |
| mob__chamby | 1 | 1 | · | 1 | 1 | · | · | 4 |
| szu__zurich_giesshubel | · | 2 | · | · | 2 | · | · | 4 |
| vereina__klosters_platz | 3 | · | · | · | 1 | · | · | 4 |
| mob__zweisimmen | · | 3 | · | · | · | · | · | 3 |
| vereina__sagliains | 1 | 1 | · | · | 1 | · | · | 3 |
| zofingen | 1 | · | · | · | 2 | · | · | 3 |
| ins | · | · | · | · | **2** (Basis 0) | · | · | 2 |
| mob__montbovon | 2 | · | · | · | · | · | · | 2 |
| mob__montreux | · | 1 | · | · | · | · | · | 1 |
| region_ne | · | · | · | · | · | · | 1 | 1 |
| murten | · | · | · | · | · | · | · | 0 |
| neuchatel | · | · | · | · | · | · | · | 0 |
| olten_hammer | · | · | · | · | · | · | · | 0 |
| region_mob | · | · | · | · | · | · | · | 0 |
| region_szu | · | · | · | · | · | · | · | 0 |
| region_vereina | · | · | · | · | · | 0 ↓1 | · | 0 |

Regeln: HT1 = OSM-Weiche am Hauptgleis ohne Abzweig im Plan; HT2 = Abzweig am Hauptgleis im Plan ohne OSM-Weiche; HT3 = Gleis an der falschen Weiche (Hauptgleis); HT4 = Abzweig zur falschen Seite; HT5 = Fahrweg im Plan ≠ OSM; HT6 = Regionalplan: Linie kommt nicht an (Abgang ohne Fortsetzung/Pfeil, loses Linienende); HT7 = Regionalplan: Kreuzung ohne OSM-Grund

## NEUE Befunde

- **ins** HT5: 0 → 2
  - 1016.8/206.0: Fahrweg Abgang 220 Bern (1242293762) ↔ Gl. 45 im Plan, nicht in OSM
  - 853.5/209.9: Fahrweg Abgang 256 Murten (444590867) ↔ Gl. 45 in OSM, fehlt im Plan
- **rothrist** HT2: 4 → 6
  - 1668.5/160.4: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 480.7/232.4: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 508.3/232.4: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1628.4/160.4: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1786.7/232.4: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 426.2/208.4: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung

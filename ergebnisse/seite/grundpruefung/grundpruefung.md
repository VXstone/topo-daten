# Grundprüfung G0 (REGELN «Grundprüfung als Sperre») – nur gezeichnete Geometrie

28 Pläne; Basis: spurplan/grundpruefung_basis.json [plaene]. Neue Befunde (Zunahme gegen Basis) machen den Workflow rot.

| Plan | GS | GG | GQ | GP | GW | GT | GE | Ebene |
|---|---|---|---|---|---|---|---|---|
| aarau | 3 | 6 | · | 2 | · | 1 | 5 | 24.0 |
| basel | 66 | 21 | 17 | 20 | · | 4 | 13 | 24.0 |
| bern | 15 | 25 | 9 | 22 | 1 | 12 | 9 | 24.0 |
| blaupause | 4 | 1 | · | · | · | 4 | · | 24.0 |
| blaupause2 | · | · | · | · | · | · | · | 24.0 |
| ins | · | · | 1 | · | · | · | · | 24.0 |
| kerzers | · | 2 | · | · | · | · | · | 24.0 |
| konolfingen | 3 | 2 | · | · | · | · | 1 | 24.0 |
| mob__chamby | · | 1 | · | · | · | · | · | 24.0 |
| mob__montbovon | · | 1 | · | · | · | · | 0 ↓1 | 24.0 |
| mob__montreux | 1 | 2 | 1 | **2** (Basis 1) | · | · | · | 24.0 |
| mob__zweisimmen | 2 | 1 | · | · | · | · | · | 24.0 |
| murten | · | · | · | · | · | · | · | 24.0 |
| neuchatel | · | 1 | · | · | · | 1 | · | 24.0 |
| olten | 1 | 13 | 1 | 1 | · | 4 | · | 24.0 |
| olten_hammer | · | · | · | · | · | · | · | 24.0 |
| region | 5 ↓8 | 13 ↓22 | 2 | **4** (Basis 3) | 3 | 5 ↓6 | 8 ↓27 | 10.08 |
| region_mob | 3 | 3 | 1 | 3 | · | **1** (Basis 0) | 3 ↓24 | 10.08 |
| region_ne | 0 ↓1 | 2 | 1 | · | · | · | 3 | 10.08 |
| region_szu | 7 ↓12 | 3 ↓14 | 5 ↓8 | **8** (Basis 0) | **1** (Basis 0) | · | 4 ↓12 | 10.08 |
| region_vereina | **2** (Basis 1) | 5 | 1 ↓2 | · | · | 2 | 1 ↓2 | 10.08 |
| rothrist | 0 ↓2 | 0 ↓1 | 0 ↓1 | · | · | 1 ↓2 | · | 24.0 |
| solothurn | 12 | 4 | · | **1** (Basis 0) | · | 1 | 11 | 24.0 |
| szu__zurich_giesshubel | 10 | 4 ↓16 | 6 ↓7 | **8** (Basis 0) | · | 0 ↓1 | 3 ↓6 | 24.0 |
| thun | · | 2 | · | · | · | 1 | 2 | 24.0 |
| vereina__klosters_platz | · | 4 | · | · | · | · | · | 24.0 |
| vereina__sagliains | · | 3 | · | · | · | · | · | 24.0 |
| zofingen | · | 1 | · | · | · | · | · | 24.0 |

Regeln: GS = Schnitt ohne DKW/Kreuzung/Niveautrennung; GG = Gleis auf Gleis; GQ = Querabstand nach Knick ≠ davor; GP = Pfeil nach innen / auf Nachbargleis; GW = Knick oder Abgang 90°; GT = Treppe; GE = loses Gleisende (kein Prellbock, Pfeil, Abgang oder Gleis)

## NEUE Befunde

- **mob__montreux** GP: 1 → 2
  - 542.8/287.4: Pfeil zeigt innert 36 px auf ein Gleis
  - 524.6/139.7: Pfeil zeigt innert 36 px auf ein Gleis
- **region** GP: 3 → 4
  - 40.6/747.5: Pfeil zeigt innert 15 px auf ein Gleis
  - 32.7/142.7: Pfeil zeigt innert 15 px auf ein Gleis
  - 3411.3/-519.2: Pfeilspitze 4.4 px neben einem Gleis (< ½ Ebene)
  - 3469.0/-522.4: Pfeil zeigt innert 15 px auf ein Gleis
- **region_mob** GT: 0 → 1
  - -3462.1/836.0: Treppe, Versatz 97.3 px
- **region_szu** GP: 0 → 8
  - 514.8/84.5: Pfeil zeigt innert 15 px auf ein Gleis
  - 544.5/66.5: Pfeil zeigt innert 15 px auf ein Gleis
  - 539.0/52.2: Pfeil zeigt innert 15 px auf ein Gleis
  - 557.8/61.0: Pfeil zeigt innert 15 px auf ein Gleis
  - 498.6/94.6: Pfeil zeigt innert 15 px auf ein Gleis
  - 497.8/84.5: Pfeil zeigt innert 15 px auf ein Gleis
  - 514.0/73.4: Pfeil zeigt innert 15 px auf ein Gleis
  - 531.2/83.2: Pfeil zeigt innert 15 px auf ein Gleis
- **region_szu** GW: 0 → 1
  - 546.4/63.3: Gleis stösst unter 81° auf ein anderes Gleis
- **region_vereina** GS: 1 → 2
  - -706.9/-574.7: Gleise kreuzen sich (18°) ohne DKW, Kreuzung oder Niveautrennung
  - -572.5/-485.5: Gleise kreuzen sich (60°) ohne DKW, Kreuzung oder Niveautrennung
- **solothurn** GP: 0 → 1
  - 1132.7/425.4: Pfeil zeigt innert 36 px auf ein Gleis
- **szu__zurich_giesshubel** GP: 0 → 8
  - 284.0/220.2: Pfeil zeigt innert 36 px auf ein Gleis
  - 354.8/177.5: Pfeil zeigt innert 36 px auf ein Gleis
  - 341.6/143.3: Pfeil zeigt innert 36 px auf ein Gleis
  - 386.4/164.3: Pfeil zeigt innert 36 px auf ein Gleis
  - 245.5/244.2: Pfeil zeigt innert 36 px auf ein Gleis
  - 243.6/220.2: Pfeil zeigt innert 36 px auf ein Gleis
  - 282.1/193.8: Pfeil zeigt innert 36 px auf ein Gleis
  - 323.0/217.1: Pfeil zeigt innert 36 px auf ein Gleis

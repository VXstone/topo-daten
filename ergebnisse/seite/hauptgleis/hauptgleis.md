# Hauptgleis-Topologie HT (REGELN 0.1 / Kopf «HT») – Plan aus Code gegen OSM, nur Hauptgleise

22 Pläne mit Netzmodell; Basis: spurplan/hauptgleis_basis.json [plaene]. Ziel ist 0 in jedem Plan; neue Befunde (Zunahme gegen Basis) machen den Workflow rot.

| Plan | HT1 | HT2 | HT3 | HT4 | HT5 | HT6 | HT7 | Summe |
|---|---|---|---|---|---|---|---|---|
| olten | 10 | 21 | 5 | 4 | 165 | · | · | 205 |
| solothurn | 2 | 0 ↓1 | · | · | **26** (Basis 14) | · | · | 28 |
| aarau | 3 | 3 ↓4 | · | 1 | **17** (Basis 9) | · | · | 24 |
| rothrist | 1 ↓2 | 1 ↓4 | · | · | 5 | · | · | 7 |
| konolfingen | **1** (Basis 0) | 2 | · | · | 3 ↓6 | · | · | 6 |
| mob__chamby | 1 | 1 | · | 1 | 1 | · | · | 4 |
| szu__zurich_giesshubel | · | 2 | · | · | 2 | · | · | 4 |
| vereina__klosters_platz | 3 | · | · | · | 1 | · | · | 4 |
| mob__zweisimmen | · | 3 | · | · | · | · | · | 3 |
| vereina__sagliains | 1 | 1 | · | · | 1 | · | · | 3 |
| ins | · | · | · | · | **2** (Basis 0) | · | · | 2 |
| mob__montbovon | 2 | · | · | · | · | · | · | 2 |
| region | · | · | · | · | · | 0 ↓5 | 2 ↓10 | 2 |
| mob__montreux | · | 1 | · | · | · | · | · | 1 |
| zofingen | 1 | · | · | · | 0 ↓2 | · | · | 1 |
| murten | · | · | · | · | · | · | · | 0 |
| neuchatel | · | · | · | · | · | · | · | 0 |
| olten_hammer | · | · | · | · | · | · | · | 0 |
| region_mob | · | · | · | · | · | · | · | 0 |
| region_ne | · | · | · | · | · | · | 0 ↓1 | 0 |
| region_szu | · | · | · | · | · | · | · | 0 |
| region_vereina | · | · | · | · | · | 0 ↓1 | · | 0 |

Regeln: HT1 = OSM-Weiche am Hauptgleis ohne Abzweig im Plan; HT2 = Abzweig am Hauptgleis im Plan ohne OSM-Weiche; HT3 = Gleis an der falschen Weiche (Hauptgleis); HT4 = Abzweig zur falschen Seite; HT5 = Fahrweg im Plan ≠ OSM; HT6 = Regionalplan: Linie kommt nicht an (Abgang ohne Fortsetzung/Pfeil, loses Linienende); HT7 = Regionalplan: Kreuzung ohne OSM-Grund

## NEUE Befunde

- **aarau** HT5: 9 → 17
  - 1586.9/242.9: Fahrweg Abgang 540 Schönenwerd (635858312) ↔ Gl. 4 im Plan, nicht in OSM
  - 1586.9/266.9: Fahrweg Abgang 540 Schönenwerd (635858312) ↔ Gl. 5 im Plan, nicht in OSM
  - 1605.5/290.9: Fahrweg Abgang 540 Schönenwerd (635858312) ↔ Gl. 6 im Plan, nicht in OSM
  - 2870.3/254.9: Fahrweg Abgang 540 Schönenwerd (3072077939) ↔ Abgang 650 Lenzburg (13046508673) in OSM, fehlt im Plan
  - 2870.3/266.9: Fahrweg Abgang 540 Schönenwerd (3072077939) ↔ Abgang 650 Lenzburg (13046508674) in OSM, fehlt im Plan
  - 2870.3/290.9: Fahrweg Abgang 540 Schönenwerd (3072077939) ↔ Abgang 650 Lenzburg (13046508675) in OSM, fehlt im Plan
  - 2870.3/302.9: Fahrweg Abgang 540 Schönenwerd (3072077939) ↔ Abgang 650 Lenzburg (13046508676) in OSM, fehlt im Plan
  - 1697.7/290.9: Fahrweg Abgang 540 Schönenwerd (3072077939) ↔ Gl. 14 in OSM, fehlt im Plan
  - 1600.8/290.9: Fahrweg Abgang 540 Schönenwerd (3072077939) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1600.8/314.9: Fahrweg Abgang 540 Schönenwerd (3072077939) ↔ Gl. 5 in OSM, fehlt im Plan
  - 1619.4/338.9: Fahrweg Abgang 540 Schönenwerd (3072077939) ↔ Gl. 6 in OSM, fehlt im Plan
  - 1606.6/194.9: Fahrweg Abgang 540 Schönenwerd (635858312) ↔ Gl. 1 in OSM, fehlt im Plan
  - 1590.0/206.9: Fahrweg Abgang 540 Schönenwerd (635858312) ↔ Gl. 2 in OSM, fehlt im Plan
  - 1695.8/218.9: Fahrweg Abgang 540 Schönenwerd (635858312) ↔ Gl. 23 in OSM, fehlt im Plan
  - 1590.0/218.9: Fahrweg Abgang 540 Schönenwerd (635858312) ↔ Gl. 3 in OSM, fehlt im Plan
  - 1095.5/206.9: Fahrweg Abgang 540 Schönenwerd (635858312) ↔ Gl. 852 in OSM, fehlt im Plan
  - 848.6/205.9: Fahrweg Abgang 540 Schönenwerd (635858312) ↔ Gl. 854 in OSM, fehlt im Plan
- **ins** HT5: 0 → 2
  - 1016.8/206.0: Fahrweg Abgang 220 Bern (1242293762) ↔ Gl. 45 im Plan, nicht in OSM
  - 853.5/209.9: Fahrweg Abgang 256 Murten (444590867) ↔ Gl. 45 in OSM, fehlt im Plan
- **konolfingen** HT1: 0 → 1
  - 375.4/282.8: OSM-Weiche 1689230957 ohne Abzweig im Plan
- **solothurn** HT5: 14 → 26
  - 1236.1/213.9: Fahrweg Abgang 410 Oensingen (630418379) ↔ Abgang 415 Lyss (9237893722) in OSM, fehlt im Plan
  - 1240.2/230.9: Fahrweg Abgang 410 Oensingen (630418379) ↔ Abgang 421 Burgdorf (9237893759) in OSM, fehlt im Plan
  - 1236.2/213.9: Fahrweg Abgang 410 Oensingen (630418379) ↔ Gl. 433 in OSM, fehlt im Plan
  - 1236.1/201.9: Fahrweg Abgang 410 Oensingen (80923172) ↔ Abgang 415 Lyss (9237893722) in OSM, fehlt im Plan
  - 1240.2/218.9: Fahrweg Abgang 410 Oensingen (80923172) ↔ Abgang 421 Burgdorf (9237893759) in OSM, fehlt im Plan
  - 1236.2/201.9: Fahrweg Abgang 410 Oensingen (80923172) ↔ Gl. 433 in OSM, fehlt im Plan
  - 1236.1/225.9: Fahrweg Abgang 410 Oensingen (9237850152) ↔ Abgang 415 Lyss (9237893722) in OSM, fehlt im Plan
  - 1240.2/242.9: Fahrweg Abgang 410 Oensingen (9237850152) ↔ Abgang 421 Burgdorf (9237893759) in OSM, fehlt im Plan
  - 1236.2/225.9: Fahrweg Abgang 410 Oensingen (9237850152) ↔ Gl. 433 in OSM, fehlt im Plan
  - 969.5/201.9: Fahrweg Abgang 415 Lyss (9237893722) ↔ Gl. 1 in OSM, fehlt im Plan
  - 956.4/256.5: Fahrweg Abgang 415 Lyss (9237893722) ↔ Gl. 3 in OSM, fehlt im Plan
  - 1224.8/213.9: Fahrweg Abgang 415 Lyss (9237893722) ↔ Gl. 332 in OSM, fehlt im Plan
  - 1236.1/225.9: Fahrweg Abgang 415 Lyss (9237893722) ↔ Gl. 343 in OSM, fehlt im Plan
  - 1185.6/201.9: Fahrweg Abgang 415 Lyss (9237893722) ↔ Gl. 351 in OSM, fehlt im Plan
  - 1141.0/213.9: Fahrweg Abgang 415 Lyss (9237893722) ↔ Gl. 362 in OSM, fehlt im Plan
  - 1010.3/280.5: Fahrweg Abgang 415 Lyss (9237893722) ↔ Gl. 5 in OSM, fehlt im Plan
  - 1010.3/292.5: Fahrweg Abgang 415 Lyss (9237893722) ↔ Gl. 6 in OSM, fehlt im Plan
  - 973.5/218.9: Fahrweg Abgang 421 Burgdorf (9237893759) ↔ Gl. 1 in OSM, fehlt im Plan
  - 960.5/273.5: Fahrweg Abgang 421 Burgdorf (9237893759) ↔ Gl. 3 in OSM, fehlt im Plan
  - 1228.9/230.9: Fahrweg Abgang 421 Burgdorf (9237893759) ↔ Gl. 332 in OSM, fehlt im Plan
  - 1240.2/242.9: Fahrweg Abgang 421 Burgdorf (9237893759) ↔ Gl. 343 in OSM, fehlt im Plan
  - 1189.6/218.9: Fahrweg Abgang 421 Burgdorf (9237893759) ↔ Gl. 351 in OSM, fehlt im Plan
  - 1145.0/230.9: Fahrweg Abgang 421 Burgdorf (9237893759) ↔ Gl. 362 in OSM, fehlt im Plan
  - 892.7/273.5: Fahrweg Abgang 421 Burgdorf (9237893759) ↔ Gl. 444 in OSM, fehlt im Plan
  - 1014.3/297.5: Fahrweg Abgang 421 Burgdorf (9237893759) ↔ Gl. 5 in OSM, fehlt im Plan
  - 1014.3/309.5: Fahrweg Abgang 421 Burgdorf (9237893759) ↔ Gl. 6 in OSM, fehlt im Plan

# Hauptgleis-Topologie HT (REGELN 0.1 / Kopf «HT») – Plan aus Code gegen OSM, nur Hauptgleise

22 Pläne mit Netzmodell; Basis: spurplan/hauptgleis_basis.json [plaene]. Ziel ist 0 in jedem Plan; neue Befunde (Zunahme gegen Basis) machen den Workflow rot.

| Plan | HT1 | HT2 | HT3 | HT4 | HT5 | HT6 | HT7 | Summe |
|---|---|---|---|---|---|---|---|---|
| olten | 10 | 21 | 5 | 4 | 165 | · | · | 205 |
| rothrist | 2 | 2 ↓4 | · | · | **21** (Basis 5) | · | · | 25 |
| aarau | 3 | 4 | · | 1 | 9 | · | · | 17 |
| solothurn | 2 | 1 | · | · | 14 | · | · | 17 |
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
| murten | · | · | · | · | · | · | · | 0 |
| neuchatel | · | · | · | · | · | · | · | 0 |
| olten_hammer | · | · | · | · | · | · | · | 0 |
| region_mob | · | · | · | · | · | · | · | 0 |
| region_ne | · | · | · | · | · | · | 0 ↓1 | 0 |
| region_szu | · | · | · | · | · | · | · | 0 |
| region_vereina | · | · | · | · | · | 0 ↓1 | · | 0 |

Regeln: HT1 = OSM-Weiche am Hauptgleis ohne Abzweig im Plan; HT2 = Abzweig am Hauptgleis im Plan ohne OSM-Weiche; HT3 = Gleis an der falschen Weiche (Hauptgleis); HT4 = Abzweig zur falschen Seite; HT5 = Fahrweg im Plan ≠ OSM; HT6 = Regionalplan: Linie kommt nicht an (Abgang ohne Fortsetzung/Pfeil, loses Linienende); HT7 = Regionalplan: Kreuzung ohne OSM-Grund

## NEUE Befunde

- **ins** HT5: 0 → 2
  - 1016.8/206.0: Fahrweg Abgang 220 Bern (1242293762) ↔ Gl. 45 im Plan, nicht in OSM
  - 853.5/209.9: Fahrweg Abgang 256 Murten (444590867) ↔ Gl. 45 in OSM, fehlt im Plan
- **rothrist** HT5: 5 → 21
  - 1551.2/166.4: Fahrweg Abgang 450 Olten (13332901791) ↔ Gl. 3 im Plan, nicht in OSM
  - 1584.2/154.4: Fahrweg Abgang 450 Olten (13332901791) ↔ Gl. 4 im Plan, nicht in OSM
  - 1282.5/154.4: Fahrweg Abgang 450 Olten (13332901791) ↔ Gl. 654 im Plan, nicht in OSM
  - 1121.5/154.4: Fahrweg Abgang 450 Olten (13332901791) ↔ Gl. 674 im Plan, nicht in OSM
  - 1667.1/220.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 1 im Plan, nicht in OSM
  - 1635.4/208.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 2 im Plan, nicht in OSM
  - 1802.5/220.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 454 im Plan, nicht in OSM
  - 1768.3/220.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 511 im Plan, nicht in OSM
  - 1247.9/220.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 671 im Plan, nicht in OSM
  - 1156.3/212.3: Fahrweg Abgang 400 Bern (10184046207) ↔ Gl. 453 in OSM, fehlt im Plan
  - 1149.4/200.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 453 in OSM, fehlt im Plan
  - 988.4/220.4: Fahrweg Abgang 450 Bern (159801762) ↔ Gl. 453 in OSM, fehlt im Plan
  - 988.4/208.4: Fahrweg Abgang 450 Bern (1699887364) ↔ Gl. 453 in OSM, fehlt im Plan
  - 1551.2/178.4: Fahrweg Abgang 450 Olten (13332901791) ↔ Gl. 2 in OSM, fehlt im Plan
  - 1643.1/178.4: Fahrweg Abgang 450 Olten (13332901791) ↔ Gl. 512 in OSM, fehlt im Plan
  - 1163.7/190.4: Fahrweg Abgang 450 Olten (13332901791) ↔ Gl. 671 in OSM, fehlt im Plan
  - 1635.4/196.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 3 in OSM, fehlt im Plan
  - 1668.4/184.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1749.9/184.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 514 in OSM, fehlt im Plan
  - 1366.6/184.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 654 in OSM, fehlt im Plan
  - 1205.6/184.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 674 in OSM, fehlt im Plan

# Hauptgleis-Topologie HT (REGELN 0.1 / Kopf «HT») – Plan aus Code gegen OSM, nur Hauptgleise

22 Pläne mit Netzmodell; Basis: spurplan/hauptgleis_basis.json [plaene]. Ziel ist 0 in jedem Plan; neue Befunde (Zunahme gegen Basis) machen den Workflow rot.

| Plan | HT1 | HT2 | HT3 | HT4 | HT5 | HT6 | HT7 | Summe |
|---|---|---|---|---|---|---|---|---|
| olten | 10 | 21 | 5 | 4 | 165 | · | · | 205 |
| rothrist | 1 ↓2 | 1 ↓4 | · | · | **40** (Basis 5) | · | · | 42 |
| aarau | 3 | 4 | · | 1 | 9 | · | · | 17 |
| solothurn | 2 | 1 | · | · | 14 | · | · | 17 |
| konolfingen | · | 2 | · | · | 6 | · | · | 8 |
| szu__zurich_giesshubel | · | 2 | · | · | **6** (Basis 2) | · | · | 8 |
| region | · | · | · | · | · | 0 ↓5 | 6 ↓10 | 6 |
| mob__chamby | 1 | 1 | · | 1 | 1 | · | · | 4 |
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
- **rothrist** HT5: 5 → 40
  - 548.5/201.3: Fahrweg Abgang 400 Bern (10184046207) ↔ Gl. 763 im Plan, nicht in OSM
  - 639.9/200.3: Fahrweg Abgang 400 Bern (10184046207) ↔ Gl. 768 im Plan, nicht in OSM
  - 360.4/212.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Abgang 450 Bern (159801762) im Plan, nicht in OSM
  - 360.4/200.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Abgang 450 Bern (1699887364) im Plan, nicht in OSM
  - 416.8/212.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 350 im Plan, nicht in OSM
  - 409.9/200.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 450 im Plan, nicht in OSM
  - 1472.0/220.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 1 im Plan, nicht in OSM
  - 1440.3/208.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 2 im Plan, nicht in OSM
  - 1617.3/220.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 454 im Plan, nicht in OSM
  - 1578.1/220.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 511 im Plan, nicht in OSM
  - 1519.1/196.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 513 im Plan, nicht in OSM
  - 1121.6/220.4: Fahrweg Abgang 453 Zofingen (7223639880) ↔ Gl. 671 im Plan, nicht in OSM
  - 555.4/213.3: Fahrweg Abgang 400 Bern (10184046207) ↔ Gl. 864 in OSM, fehlt im Plan
  - 639.9/212.3: Fahrweg Abgang 400 Bern (10184046207) ↔ Gl. 868 in OSM, fehlt im Plan
  - 999.6/196.4: Fahrweg Abgang 400 Bern (10184046208) ↔ Abgang 450 Olten (13332901791) in OSM, fehlt im Plan
  - 992.7/184.4: Fahrweg Abgang 400 Bern (10184046208) ↔ Abgang 450 Olten (13332901797) in OSM, fehlt im Plan
  - 1098.6/212.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Abgang 451 Olten (7223639881) in OSM, fehlt im Plan
  - 1098.6/200.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Abgang 453 Zofingen (7223639880) in OSM, fehlt im Plan
  - 880.4/200.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 2 in OSM, fehlt im Plan
  - 880.4/188.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 3 in OSM, fehlt im Plan
  - 913.3/176.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1074.2/200.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 453 in OSM, fehlt im Plan
  - 1057.4/212.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 454 in OSM, fehlt im Plan
  - 1018.2/212.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 511 in OSM, fehlt im Plan
  - 972.2/200.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 512 in OSM, fehlt im Plan
  - 959.2/188.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 513 in OSM, fehlt im Plan
  - 994.9/176.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 514 in OSM, fehlt im Plan
  - 1081.8/212.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 748 in OSM, fehlt im Plan
  - 541.5/189.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 763 in OSM, fehlt im Plan
  - 633.0/188.3: Fahrweg Abgang 400 Bern (10184046208) ↔ Gl. 768 in OSM, fehlt im Plan
  - 814.3/204.5: Fahrweg Abgang 450 Bern (159801762) ↔ Abgang 450 Olten (13332901797) in OSM, fehlt im Plan
  - 702.0/208.4: Fahrweg Abgang 450 Bern (159801762) ↔ Gl. 3 in OSM, fehlt im Plan
  - 734.9/196.4: Fahrweg Abgang 450 Bern (159801762) ↔ Gl. 4 in OSM, fehlt im Plan
  - 895.8/220.4: Fahrweg Abgang 450 Bern (159801762) ↔ Gl. 453 in OSM, fehlt im Plan
  - 780.8/208.4: Fahrweg Abgang 450 Bern (159801762) ↔ Gl. 513 in OSM, fehlt im Plan
  - 816.5/196.4: Fahrweg Abgang 450 Bern (159801762) ↔ Gl. 514 in OSM, fehlt im Plan
  - 460.5/196.4: Fahrweg Abgang 450 Bern (159801762) ↔ Gl. 654 in OSM, fehlt im Plan
  - 374.8/196.4: Fahrweg Abgang 450 Bern (159801762) ↔ Gl. 674 in OSM, fehlt im Plan
  - 870.8/204.5: Fahrweg Abgang 450 Olten (13332901797) ↔ Gl. 350 in OSM, fehlt im Plan
  - 1413.2/180.5: Fahrweg Abgang 450 Olten (13332901797) ↔ Gl. 513 in OSM, fehlt im Plan
- **szu__zurich_giesshubel** HT5: 2 → 6
  - 1059.9/236.0: Fahrweg Abgang 712 Zürich HB (12009834464) ↔ Abgang 712 Zürich HB (12009857009) im Plan, nicht in OSM
  - 873.4/232.1: Fahrweg Abgang 712 Zürich HB (12009834464) ↔ Abgang 717 Zürich Wiedikon (258325981) im Plan, nicht in OSM
  - 873.4/220.1: Fahrweg Abgang 712 Zürich HB (12009857009) ↔ Abgang 717 Zürich Wiedikon (258325981) im Plan, nicht in OSM
  - 718.9/220.1: Fahrweg Abgang 717 Zürich Wiedikon (258325981) ↔ Gl. 13 im Plan, nicht in OSM
  - 506.8/179.0: Fahrweg Abgang 713 Uetliberg (11465267216) ↔ Gl. 2 in OSM, fehlt im Plan
  - 654.3/232.1: Fahrweg Abgang 717 Zürich Wiedikon (258325981) ↔ Gl. 2 in OSM, fehlt im Plan

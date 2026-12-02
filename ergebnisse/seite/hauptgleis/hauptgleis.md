# Hauptgleis-Topologie HT (REGELN 0.1 / Kopf «HT») – Plan aus Code gegen OSM, nur Hauptgleise

22 Pläne mit Netzmodell; Basis: spurplan/hauptgleis_basis.json [plaene]. Ziel ist 0 in jedem Plan; neue Befunde (Zunahme gegen Basis) machen den Workflow rot.

| Plan | HT1 | HT2 | HT3 | HT4 | HT5 | HT6 | HT7 | Summe |
|---|---|---|---|---|---|---|---|---|
| olten | 9 ↓10 | 21 | 4 ↓5 | 4 | **168** (Basis 165) | · | · | 206 |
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
- **olten** HT5: 165 → 168
  - 1179.4/194.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Abgang 500 Basel (1510193399) im Plan, nicht in OSM
  - 797.0/254.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 174 im Plan, nicht in OSM
  - 797.0/266.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 175 im Plan, nicht in OSM
  - 324.4/206.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 27 im Plan, nicht in OSM
  - 325.6/218.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 28 im Plan, nicht in OSM
  - 849.9/266.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 285 im Plan, nicht in OSM
  - 325.7/230.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 29 im Plan, nicht in OSM
  - 673.1/254.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 318 im Plan, nicht in OSM
  - 673.3/266.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 319 im Plan, nicht in OSM
  - 408.5/206.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 7 im Plan, nicht in OSM
  - 381.0/218.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 8 im Plan, nicht in OSM
  - 381.1/230.0: Fahrweg Abgang 410 Solothurn (251694964) ↔ Gl. 9 im Plan, nicht in OSM
  - 1179.4/182.0: Fahrweg Abgang 410 Solothurn (635800742) ↔ Abgang 500 Basel (1510193399) im Plan, nicht in OSM
  - 849.9/290.0: Fahrweg Abgang 450 Bern (9233838601) ↔ Gl. 285 im Plan, nicht in OSM
  - 377.0/182.0: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 1 im Plan, nicht in OSM
  - 377.0/194.0: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 2 im Plan, nicht in OSM
  - 324.4/242.0: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 27 im Plan, nicht in OSM
  - 849.9/302.0: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 285 im Plan, nicht in OSM
  - 377.0/206.0: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 3 im Plan, nicht in OSM
  - 533.0/212.0: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 330 im Plan, nicht in OSM
  - 575.4/242.0: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 331 im Plan, nicht in OSM
  - 524.7/207.8: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 350 im Plan, nicht in OSM
  - 537.5/236.7: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 351 im Plan, nicht in OSM
  - 491.0/218.0: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 382 im Plan, nicht in OSM
  - 408.5/218.0: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 4 im Plan, nicht in OSM
  - 408.5/242.0: Fahrweg Abgang 450 Bern (9233845856) ↔ Gl. 7 im Plan, nicht in OSM
  - 1917.4/290.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Abgang 531 Aarau (617747521) im Plan, nicht in OSM
  - 1432.4/158.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 1 im Plan, nicht in OSM
  - 2162.9/194.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 114 im Plan, nicht in OSM
  - 2109.1/194.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 124 im Plan, nicht in OSM
  - 2029.3/194.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 154 im Plan, nicht in OSM
  - 1903.2/194.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 161 im Plan, nicht in OSM
  - 1887.2/194.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 171 im Plan, nicht in OSM
  - 1852.4/266.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 174 im Plan, nicht in OSM
  - 1432.4/170.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 2 im Plan, nicht in OSM
  - 1379.8/218.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 27 im Plan, nicht in OSM
  - 1381.0/230.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 28 im Plan, nicht in OSM
  - 1905.3/278.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 285 im Plan, nicht in OSM
  - 1432.4/182.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 3 im Plan, nicht in OSM
  - 1756.2/206.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 302 im Plan, nicht in OSM
  - 1756.2/206.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 312 im Plan, nicht in OSM
  - 1728.5/266.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 318 im Plan, nicht in OSM
  - 1756.2/206.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 322 im Plan, nicht in OSM
  - 1588.4/188.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 330 im Plan, nicht in OSM
  - 1580.1/183.8: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 350 im Plan, nicht in OSM
  - 1592.8/212.7: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 351 im Plan, nicht in OSM
  - 1612.4/194.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 352 im Plan, nicht in OSM
  - 1573.4/206.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 353 im Plan, nicht in OSM
  - 1593.8/194.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 362 im Plan, nicht in OSM
  - 1567.3/206.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 363 im Plan, nicht in OSM
  - 1549.4/230.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 364 im Plan, nicht in OSM
  - 1546.3/194.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 382 im Plan, nicht in OSM
  - 1463.9/194.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 4 im Plan, nicht in OSM
  - 1316.8/182.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 451 im Plan, nicht in OSM
  - 1463.9/218.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 7 im Plan, nicht in OSM
  - 1436.4/230.0: Fahrweg Abgang 500 Basel (1510193399) ↔ Gl. 8 im Plan, nicht in OSM
  - 1903.2/182.0: Fahrweg Abgang 500 Basel (1510193403) ↔ Gl. 161 im Plan, nicht in OSM
  - 1756.2/194.0: Fahrweg Abgang 500 Basel (1510193403) ↔ Gl. 302 im Plan, nicht in OSM
  - 1756.2/194.0: Fahrweg Abgang 500 Basel (1510193403) ↔ Gl. 312 im Plan, nicht in OSM
  - 1573.4/194.0: Fahrweg Abgang 500 Basel (1510193403) ↔ Gl. 353 im Plan, nicht in OSM
  - 1567.3/194.0: Fahrweg Abgang 500 Basel (1510193403) ↔ Gl. 363 im Plan, nicht in OSM
  - 850.0/250.1: Fahrweg Abgang 500 Luzern (9233862947) ↔ Abgang 503 Sissach (13343327653) im Plan, nicht in OSM
  - 723.0/353.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Abgang 540 Aarau (25522388) im Plan, nicht in OSM
  - 751.0/353.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Abgang 540 Aarau (3191652525) im Plan, nicht in OSM
  - 737.0/353.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Abgang 540 Aarau (635802999) im Plan, nicht in OSM
  - 709.0/353.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Abgang 540 Aarau (635803003) im Plan, nicht in OSM
  - 377.0/218.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 1 im Plan, nicht in OSM
  - 381.1/314.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 10 im Plan, nicht in OSM
  - 847.8/254.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 161 im Plan, nicht in OSM
  - 831.8/254.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 171 im Plan, nicht in OSM
  - 377.0/230.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 2 im Plan, nicht in OSM
  - 324.4/278.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 27 im Plan, nicht in OSM
  - 325.6/290.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 28 im Plan, nicht in OSM
  - 849.9/338.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 285 im Plan, nicht in OSM
  - 325.7/302.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 29 im Plan, nicht in OSM
  - 377.0/242.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 3 im Plan, nicht in OSM
  - 328.1/314.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 30 im Plan, nicht in OSM
  - 700.8/266.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 302 im Plan, nicht in OSM
  - 693.9/278.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 303 im Plan, nicht in OSM
  - 614.8/290.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 304 im Plan, nicht in OSM
  - 700.8/266.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 312 im Plan, nicht in OSM
  - 693.9/278.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 313 im Plan, nicht in OSM
  - 618.1/290.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 314 im Plan, nicht in OSM
  - 700.8/266.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 322 im Plan, nicht in OSM
  - 653.5/278.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 323 im Plan, nicht in OSM
  - 533.0/248.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 330 im Plan, nicht in OSM
  - 575.4/278.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 331 im Plan, nicht in OSM
  - 524.7/243.8: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 350 im Plan, nicht in OSM
  - 537.5/272.6: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 351 im Plan, nicht in OSM
  - 557.0/254.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 352 im Plan, nicht in OSM
  - 518.0/266.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 353 im Plan, nicht in OSM
  - 512.0/290.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 354 im Plan, nicht in OSM
  - 527.6/302.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 355 im Plan, nicht in OSM
  - 538.4/254.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 362 im Plan, nicht in OSM
  - 511.9/266.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 363 im Plan, nicht in OSM
  - 494.1/290.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 364 im Plan, nicht in OSM
  - 505.3/302.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 365 im Plan, nicht in OSM
  - 491.0/254.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 382 im Plan, nicht in OSM
  - 408.5/254.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 4 im Plan, nicht in OSM
  - 196.8/314.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 485 im Plan, nicht in OSM
  - 408.5/278.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 7 im Plan, nicht in OSM
  - 381.0/290.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 8 im Plan, nicht in OSM
  - 381.1/302.0: Fahrweg Abgang 500 Luzern (9233862947) ↔ Gl. 9 im Plan, nicht in OSM
  - 377.0/206.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 1 im Plan, nicht in OSM
  - 377.0/218.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 2 im Plan, nicht in OSM
  - 324.4/266.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 27 im Plan, nicht in OSM
  - 325.6/278.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 28 im Plan, nicht in OSM
  - 849.9/326.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 285 im Plan, nicht in OSM
  - 377.0/230.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 3 im Plan, nicht in OSM
  - 533.0/236.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 330 im Plan, nicht in OSM
  - 575.4/266.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 331 im Plan, nicht in OSM
  - 524.7/231.8: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 350 im Plan, nicht in OSM
  - 537.5/260.6: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 351 im Plan, nicht in OSM
  - 491.0/242.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 382 im Plan, nicht in OSM
  - 408.5/242.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 4 im Plan, nicht in OSM
  - 408.5/266.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 7 im Plan, nicht in OSM
  - 381.0/278.0: Fahrweg Abgang 500 Luzern (9233862950) ↔ Gl. 8 im Plan, nicht in OSM
  - 1426.8/190.1: Fahrweg Abgang 503 Sissach (13343327653) ↔ Gl. 302 im Plan, nicht in OSM
  - 1426.8/190.1: Fahrweg Abgang 503 Sissach (13343327653) ↔ Gl. 312 im Plan, nicht in OSM
  - 1244.0/190.1: Fahrweg Abgang 503 Sissach (13343327653) ↔ Gl. 353 im Plan, nicht in OSM
  - 1238.0/190.1: Fahrweg Abgang 503 Sissach (13343327653) ↔ Gl. 363 im Plan, nicht in OSM
  - 980.1/341.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 10 im Plan, nicht in OSM
  - 980.1/353.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 11 im Plan, nicht in OSM
  - 976.0/365.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 12 im Plan, nicht in OSM
  - 927.2/341.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 30 im Plan, nicht in OSM
  - 935.7/353.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 31 im Plan, nicht in OSM
  - 924.2/365.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 32 im Plan, nicht in OSM
  - 1174.4/305.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 331 im Plan, nicht in OSM
  - 1111.0/317.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 354 im Plan, nicht in OSM
  - 1126.6/329.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 355 im Plan, nicht in OSM
  - 1104.3/329.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 365 im Plan, nicht in OSM
  - 1060.8/353.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 389 im Plan, nicht in OSM
  - 817.8/353.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 486 im Plan, nicht in OSM
  - 1145.0/293.0: Fahrweg Abgang 540 Aarau (3191652525) ↔ Gl. 353 im Plan, nicht in OSM
  - 1138.9/293.0: Fahrweg Abgang 540 Aarau (3191652525) ↔ Gl. 363 im Plan, nicht in OSM
  - 994.1/341.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 10 im Plan, nicht in OSM
  - 994.1/353.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 11 im Plan, nicht in OSM
  - 990.0/365.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 12 im Plan, nicht in OSM
  - 941.2/341.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 30 im Plan, nicht in OSM
  - 1227.8/317.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 304 im Plan, nicht in OSM
  - 949.7/353.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 31 im Plan, nicht in OSM
  - 1231.1/317.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 314 im Plan, nicht in OSM
  - 938.2/365.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 32 im Plan, nicht in OSM
  - 1188.4/305.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 331 im Plan, nicht in OSM
  - 1125.0/317.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 354 im Plan, nicht in OSM
  - 1140.6/329.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 355 im Plan, nicht in OSM
  - 1118.3/329.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 365 im Plan, nicht in OSM
  - 1074.8/353.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 389 im Plan, nicht in OSM
  - 831.8/353.0: Fahrweg Abgang 540 Aarau (635802999) ↔ Gl. 486 im Plan, nicht in OSM
  - 966.1/341.0: Fahrweg Abgang 540 Aarau (635803003) ↔ Gl. 10 im Plan, nicht in OSM
  - 966.1/353.0: Fahrweg Abgang 540 Aarau (635803003) ↔ Gl. 11 im Plan, nicht in OSM
  - 962.0/365.0: Fahrweg Abgang 540 Aarau (635803003) ↔ Gl. 12 im Plan, nicht in OSM
  - 913.2/341.0: Fahrweg Abgang 540 Aarau (635803003) ↔ Gl. 30 im Plan, nicht in OSM
  - 921.7/353.0: Fahrweg Abgang 540 Aarau (635803003) ↔ Gl. 31 im Plan, nicht in OSM
  - 910.2/365.0: Fahrweg Abgang 540 Aarau (635803003) ↔ Gl. 32 im Plan, nicht in OSM
  - 1046.8/353.0: Fahrweg Abgang 540 Aarau (635803003) ↔ Gl. 389 im Plan, nicht in OSM
  - 803.8/353.0: Fahrweg Abgang 540 Aarau (635803003) ↔ Gl. 486 im Plan, nicht in OSM
  - 505.4/278.0: Fahrweg Abgang 450 Bern (9233838601) ↔ Gl. 388 in OSM, fehlt im Plan
  - 1905.3/266.0: Fahrweg Abgang 500 Basel (1510193403) ↔ Gl. 285 in OSM, fehlt im Plan
  - 1630.7/206.0: Fahrweg Abgang 500 Basel (1510193403) ↔ Gl. 331 in OSM, fehlt im Plan
  - 1573.8/178.1: Fahrweg Abgang 503 Sissach (13343327653) ↔ Gl. 161 in OSM, fehlt im Plan
  - 1301.4/202.1: Fahrweg Abgang 503 Sissach (13343327653) ↔ Gl. 331 in OSM, fehlt im Plan
  - 1587.9/362.0: Fahrweg Abgang 531 Aarau (617747521) ↔ Gl. 285 in OSM, fehlt im Plan
  - 1117.0/293.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 353 in OSM, fehlt im Plan
  - 1110.9/293.0: Fahrweg Abgang 540 Aarau (25522388) ↔ Gl. 363 in OSM, fehlt im Plan
  - 1327.8/293.0: Fahrweg Abgang 540 Aarau (3191652525) ↔ Gl. 302 in OSM, fehlt im Plan
  - 1327.8/293.0: Fahrweg Abgang 540 Aarau (3191652525) ↔ Gl. 312 in OSM, fehlt im Plan
  - 1202.4/305.0: Fahrweg Abgang 540 Aarau (3191652525) ↔ Gl. 331 in OSM, fehlt im Plan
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

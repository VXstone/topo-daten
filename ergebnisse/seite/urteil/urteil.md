# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 204 (geeicht) + 6 ungeeicht; neu gegen veröffentlicht: 7 falsch, 0 neu gemessen, 1 ungeeicht, 9 Pins; behoben 13; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 7; Sperre SP: 4 (SP2 region_mob, SP3 olten, SP3 region)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP2 | region_mob | G0 schlechter als veröffentlicht: GE 4→5 |
| SP2 | region_mob | HT schlechter als veröffentlicht: HT7 0→1 |
| SP3 | olten | Handlinien gezeichnet 97→98 |
| SP3 | region | Handlinien gezeichnet 101→102 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| region_mob | les_avants | GE | -3136.0, 680.5 | loses Gleisende, Stück 12 px |
| region_mob | montbovon | GE | -1987.9, 74.0 | loses Gleisende, Stück 63 px |
| region_mob |  | GE | -1959.6, -114.1 | loses Gleisende, Stück 219 px |
| region_mob |  | GE | -5044.1, 1312.7 | loses Gleisende, Stück 174 px |
| region_mob |  | GE | -5033.7, 1312.7 | loses Gleisende, Stück 177 px |
| region_mob |  | HT7 | -3469.7, 890.9 | Linie der Region (120) kreuzt einer anderen Linie ohne OSM-Kreuzung |
| region_mob |  | GS | -3470.3, 891.3 | Kreuzung ohne OSM-Grund (IDs): Way 27921758/275116223/275116228/892825072/892825073/1362301445/1362301446 × 532550009 –  |

## Neu, ungeeicht (zum Ansehen): 1

- basel HT4 (454.2, 505.9) Abzweig zur falschen Seite an Weiche 299590172: Way 1537790492 liegt im Plan auf der anderen Seite als in OSM

## Behoben gegen veröffentlicht: 13

- bern GE (660.5, 170.5) loses Gleisende, Stück 27 px
- region_mob GE (-3009.6, 999.5) loses Gleisende, Stück 12 px
- region_mob GE (-2317.3, -97.7) loses Gleisende, Stück 63 px
- region_mob GE (-4008.0, 3183.0) loses Gleisende, Stück 194 px
- region_mob GE (-3259.5, 1183.0) loses Gleisende, Stück 212 px
- basel GS (1644.9, 232.8) Kreuzung ohne OSM-Grund (IDs): Way 319060424 × 684919344 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (1658.2, 256.0) Kreuzung ohne OSM-Grund (IDs): Way 179629689 × 684919344 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (1692.2, 314.9) Kreuzung ohne OSM-Grund (IDs): Way 684919344 × 180565334 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (409.3, 582.0) Kreuzung ohne OSM-Grund (IDs): Way 1005887479 × 125155621 – Verbindung in OSM an Knoten 288260642, nicht hier
- mob__montreux GS (518.6, 260.0) Kreuzung ohne OSM-Grund (IDs): Way 97211363 × 97211390 – Verbindung in OSM an Knoten 1126122329, nicht hier
- mob__montreux GS (445.2, 194.0) Kreuzung ohne OSM-Grund (IDs): Way 97211375 × 97211377 – kein gemeinsamer Knoten, gleiche Ebene
- region_mob GS (-4197.4, 2937.0) Kreuzung ohne OSM-Grund (IDs): Way 97211375 × 97211377 – kein gemeinsamer Knoten, gleiche Ebene (montreux / mo
- bern HT2 (994.1, 570.8) Einmündung ohne OSM-Verbindung: Way 884583190 × 64778512 (in OSM erst über 93 m verbunden)

## Messfehler-Kandidaten: HT in abgenommenen Bahnhöfen (7) – Prüfung anpassen, nicht Daniel fragen (7.12.)

- neuchatel neuchatel HT5 (1089.7, 253.9) Fahrweg falsch an Weiche 631669669: im Plan führt Way 579953619 auf Way 49695773 weiter, in OSM ist der Weiche
- region tecknau HT5 (-15.4, -796.5) Fahrweg falsch an Weiche 12328327452: im Plan führt Way 1332575178 auf Way 181147015 weiter, in OSM ist der We
- region_ne gorgier_saint_aubin HT3 (-2430.5, 1552.7) Gleis an falscher Weiche: Way 684645116 hängt im Plan an Weiche 1951569819, in OSM an 1951569814
- region_ne bevaix HT5 (-2200.6, 1264.3) Fahrweg falsch an Weiche 434342847: im Plan führt Way 49168394 auf Way 37277980 weiter, in OSM ist der Weichen
- region_ne muntschemier HT5 (1866.1, -874.5) Fahrweg falsch an Weiche 29383771: im Plan führt Way 380268817 auf Way 413135398 weiter, in OSM ist der Weiche
- zofingen zofingen HT2 (395.8, 157.1) Einmündung ohne OSM-Verbindung: Way 195101325 × 195100773 (in OSM erst über 60 m verbunden)
- zofingen zofingen HT5 (395.8, 157.1) Fahrweg falsch an Weiche 2055879903: im Plan führt Way 902335243 auf Way 195100773 weiter, in OSM ist der Weic

## Abgenommene Bahnhöfe mit offener Topologie

| Bahnhof | Abnahme | offen | in Plänen | falsch neu |
|---|---|---|---|---|
| aarburg_oftringen | 2026-10-14 | 1 | region 1 | 0 |
| concise | 2026-10-20 | 1 | region_ne 1 | 0 |
| cornaux | 2026-10-15 | 2 | region_ne 2 | 0 |
| rothrist | 2026-10-29 | 3 | rothrist 1, region 2 | 0 |
| thun | 2026-10-15 | 2 | thun 2 | 0 |

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| bern | 34 | 2 | 0 |
| region | 30 | 2 | 0 |
| basel | 29 | 1 | 0 |
| region_mob | 23 | 0 | 7 |
| solothurn | 22 | 0 | 0 |
| szu__zurich_giesshubel | 13 | 0 | 0 |
| region_szu | 12 | 0 | 0 |
| aarau | 10 | 0 | 0 |
| konolfingen | 6 | 0 | 0 |
| olten | 6 | 0 | 0 |
| region_ne | 5 | 0 | 0 |
| region_vereina | 4 | 0 | 0 |
| mob__montreux | 4 | 0 | 0 |
| thun | 2 | 0 | 0 |
| mob__montbovon | 1 | 0 | 0 |
| rothrist | 1 | 0 | 0 |
| mob__zweisimmen | 1 | 0 | 0 |
| vereina__klosters_platz | 1 | 0 | 0 |
| zofingen | 0 | 1 | 0 |

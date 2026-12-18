# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 202 (geeicht) + 6 ungeeicht; neu gegen veröffentlicht: 1 falsch, 0 neu gemessen, 1 ungeeicht, 9 Pins; behoben 11; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 5; Sperre SP: 3 (SP2 mob__montreux, SP2 mob__zweisimmen, SP2 region_mob)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP2 | mob__montreux | G0 schlechter als veröffentlicht: GP 1→2 |
| SP2 | mob__zweisimmen | HT schlechter als veröffentlicht: HT2 2→3 |
| SP2 | region_mob | G0 schlechter als veröffentlicht: GP 2→3 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| bern | bern | HT1 | 1376.0, 427.0 | OSM-Weiche 794609722: alle Äste gezeichnet, im Plan keine Abzweigung |

## Neu, ungeeicht (zum Ansehen): 1

- basel HT4 (454.2, 505.9) Abzweig zur falschen Seite an Weiche 299590172: Way 1537790492 liegt im Plan auf der anderen Seite als in OSM

## Behoben gegen veröffentlicht: 11

- bern GE (660.5, 170.5) loses Gleisende, Stück 27 px
- basel GS (1644.9, 232.8) Kreuzung ohne OSM-Grund (IDs): Way 319060424 × 684919344 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (1658.2, 256.0) Kreuzung ohne OSM-Grund (IDs): Way 179629689 × 684919344 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (1692.2, 314.9) Kreuzung ohne OSM-Grund (IDs): Way 684919344 × 180565334 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (409.3, 582.0) Kreuzung ohne OSM-Grund (IDs): Way 1005887479 × 125155621 – Verbindung in OSM an Knoten 288260642, nicht hier
- mob__montreux GS (518.6, 260.0) Kreuzung ohne OSM-Grund (IDs): Way 97211363 × 97211390 – Verbindung in OSM an Knoten 1126122329, nicht hier
- mob__montreux GS (445.2, 194.0) Kreuzung ohne OSM-Grund (IDs): Way 97211375 × 97211377 – kein gemeinsamer Knoten, gleiche Ebene
- region_mob GS (-4197.4, 2937.0) Kreuzung ohne OSM-Grund (IDs): Way 97211375 × 97211377 – kein gemeinsamer Knoten, gleiche Ebene (montreux / mo
- bern HT2 (994.1, 570.8) Einmündung ohne OSM-Verbindung: Way 884583190 × 64778512 (in OSM erst über 93 m verbunden)
- zofingen HT2 (395.8, 157.1) Einmündung ohne OSM-Verbindung: Way 195101325 × 195100773 (in OSM erst über 60 m verbunden)
- zofingen HT5 (395.8, 157.1) Fahrweg falsch an Weiche 2055879903: im Plan führt Way 902335243 auf Way 195100773 weiter, in OSM ist der Weic

## Messfehler-Kandidaten: HT in abgenommenen Bahnhöfen (5) – Prüfung anpassen, nicht Daniel fragen (7.12.)

- neuchatel neuchatel HT5 (1089.7, 253.9) Fahrweg falsch an Weiche 631669669: im Plan führt Way 579953619 auf Way 49695773 weiter, in OSM ist der Weiche
- region tecknau HT5 (-15.4, -796.5) Fahrweg falsch an Weiche 12328327452: im Plan führt Way 1332575178 auf Way 181147015 weiter, in OSM ist der We
- region_ne gorgier_saint_aubin HT3 (-2430.5, 1552.7) Gleis an falscher Weiche: Way 684645116 hängt im Plan an Weiche 1951569819, in OSM an 1951569814
- region_ne bevaix HT5 (-2200.6, 1264.3) Fahrweg falsch an Weiche 434342847: im Plan führt Way 49168394 auf Way 37277980 weiter, in OSM ist der Weichen
- region_ne muntschemier HT5 (1866.1, -874.5) Fahrweg falsch an Weiche 29383771: im Plan führt Way 380268817 auf Way 413135398 weiter, in OSM ist der Weiche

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
| bern | 35 | 2 | 1 |
| region | 30 | 2 | 0 |
| basel | 29 | 1 | 0 |
| solothurn | 22 | 0 | 0 |
| region_mob | 20 | 0 | 0 |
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

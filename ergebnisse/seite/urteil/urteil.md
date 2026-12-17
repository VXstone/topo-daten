# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 206 (geeicht) + 5 ungeeicht; neu gegen veröffentlicht: 5 falsch, 0 neu gemessen, 0 ungeeicht, 0 Pins; behoben 19; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 7; Sperre SP: 4 (SP2 basel, SP2 bern, SP2 region_vereina)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP2 | basel | G0 schlechter als veröffentlicht: GG 26→27, GQ 3→4, GE 10→12 |
| SP2 | basel | HT schlechter als veröffentlicht: HT1 6→7, HT3 4→5, HT5 167→168 |
| SP2 | bern | HT schlechter als veröffentlicht: HT5 79→92 |
| SP2 | region_vereina | G0 schlechter als veröffentlicht: GS 2→3 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| basel | basel | GE | 705.9, 424.4 | loses Gleisende, Stück 244 px |
| basel | basel | GE | 818.5, 304.4 | Gleisende 2.6 px neben einem Gleis (Stoss), Stück 52 px |
| basel | basel | GE | 840.8, 280.4 | Gleisende 2.9 px neben einem Gleis (Stoss), Stück 27 px |
| basel | basel | GE | 710.2, 557.6 | Gleisende 3.7 px neben einem Gleis (Stoss), Stück 17 px |
| basel | basel | GS | 1692.2, 314.9 | Kreuzung ohne OSM-Grund (IDs): Way 684919344 × 180565334 – kein gemeinsamer Knoten, gleiche Ebene |

## Behoben gegen veröffentlicht: 19

- basel GE (742.4, 374.0) loses Gleisende, Stück 139 px
- basel GE (788.5, 278.0) Gleisende 3.9 px neben einem Gleis (Stoss), Stück 82 px
- basel GS (795.9, 398.5) Kreuzung ohne OSM-Grund (IDs): Way 27290881 × 27290878 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (786.5, 382.5) Kreuzung ohne OSM-Grund (IDs): Way 27290881 × 179690531 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (816.8, 278.0) Kreuzung ohne OSM-Grund (IDs): Way 90122995 × 179690531 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (810.1, 374.0) Kreuzung ohne OSM-Grund (IDs): Way 137354588 × 27290878 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (883.6, 206.0) Kreuzung ohne OSM-Grund (IDs): Way 137354621 × 179666244 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (1642.2, 206.8) Kreuzung ohne OSM-Grund (IDs): Way 179629680 × 319060420 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (826.9, 254.8) Kreuzung ohne OSM-Grund (IDs): Way 179690531 × 1195941506 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (869.6, 230.0) Kreuzung ohne OSM-Grund (IDs): Way 182403081 × 179666244 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (893.5, 230.0) Kreuzung ohne OSM-Grund (IDs): Way 182403081 × 27290878 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (509.5, 460.0) Kreuzung ohne OSM-Grund (IDs): Way 378441265 × 638286113 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (437.8, 507.0) Kreuzung ohne OSM-Grund (IDs): Way 378447013 × 638286115 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (736.0, 460.0) Kreuzung ohne OSM-Grund (IDs): Way 638286113 × 179666244 – kein gemeinsamer Knoten, gleiche Ebene
- basel GS (879.6, 254.0) Kreuzung ohne OSM-Grund (IDs): Way 27290878 × 182403083 – kein gemeinsamer Knoten, gleiche Ebene
- basel HT2 (736.6, 460.1) Einmündung ohne OSM-Verbindung: Way 179690531 × 179666244 (in OSM erst über 205 m verbunden)
- basel HT2 (855.2, 254.7) Einmündung ohne OSM-Verbindung: Way 1195941506 × 179666244 (in OSM erst über 335 m verbunden)
- basel HT2 (856.5, 252.4) Einmündung ohne OSM-Verbindung: Way 182403083 × 179666244 (in OSM erst über 417 m verbunden)
- bern HT2 (308.7, 290.6) Einmündung ohne OSM-Verbindung: Way 65599817 × 194068971 (in OSM erst über 121 m verbunden)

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
| bern | 43 | 2 | 0 |
| basel | 33 | 0 | 5 |
| solothurn | 30 | 0 | 0 |
| region | 28 | 2 | 0 |
| region_mob | 15 | 0 | 0 |
| region_szu | 10 | 0 | 0 |
| szu__zurich_giesshubel | 10 | 0 | 0 |
| aarau | 9 | 0 | 0 |
| konolfingen | 6 | 0 | 0 |
| olten | 6 | 0 | 0 |
| region_ne | 5 | 0 | 0 |
| mob__montreux | 4 | 0 | 0 |
| thun | 2 | 0 | 0 |
| mob__zweisimmen | 2 | 0 | 0 |
| mob__montbovon | 1 | 0 | 0 |
| region_vereina | 1 | 0 | 0 |
| rothrist | 1 | 0 | 0 |
| zofingen | 0 | 1 | 0 |

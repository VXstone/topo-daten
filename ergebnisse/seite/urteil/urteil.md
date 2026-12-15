# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 282 (geeicht) + 3 ungeeicht; neu gegen veröffentlicht: 13 falsch, 0 neu gemessen, 0 ungeeicht, 0 Pins; behoben 8; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 9; Sperre SP: 15 (SP1 mob__montbovon, SP1 mob__montreux, SP1 region, SP1 region_mob, SP1 region_szu, SP1 region_vereina, SP1 solothurn, SP1 szu__zurich_giesshubel, SP2 mob__montreux, SP2 region, SP2 region_mob, SP2 region_szu, SP2 solothurn, SP2 szu__zurich_giesshubel)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP1 | mob__montbovon | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | mob__montreux | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | mob__montreux | G0 schlechter als veröffentlicht: GP 1→2 |
| SP1 | region | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region | G0 schlechter als veröffentlicht: GS 4→5, GP 3→4 |
| SP1 | region_mob | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region_mob | G0 schlechter als veröffentlicht: GP 2→3 |
| SP1 | region_szu | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region_szu | G0 schlechter als veröffentlicht: GS 3→7, GP 0→8, GW 0→1 |
| SP1 | region_vereina | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | solothurn | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | solothurn | G0 schlechter als veröffentlicht: GP 0→1 |
| SP1 | szu__zurich_giesshubel | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | szu__zurich_giesshubel | G0 schlechter als veröffentlicht: GS 3→10, GP 0→8 |
| SP2 | szu__zurich_giesshubel | HT schlechter als veröffentlicht: HT2 2→4 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| region_szu | zurich_giesshubel | GE | 554.7, 28.8 | loses Gleisende, Stück 13 px |
| szu__zurich_giesshubel | zurich_giesshubel | GE | 346.5, 186.8 | Gleisende 3.5 px neben einem Gleis (Stoss), Stück 31 px |
| solothurn | solothurn | GS | 1449.4, 343.7 | Kreuzung ohne OSM-Grund (IDs): Way 251195474 × 251195487 – kein gemeinsamer Knoten, gleiche Ebene |
| szu__zurich_giesshubel | zurich_giesshubel | GS | 351.3, 160.0 | Kreuzung ohne OSM-Grund (IDs): Way 110676802 × 110676824 – kein gemeinsamer Knoten, gleiche Ebene |
| mob__montbovon | montbovon | GGk | 322.8, -10.0 | Knubbel: Gleisende sticht 1.0 px² neben dem Gleis heraus, in das es mündet |
| mob__montbovon | montbovon | GGk | 328.8, -10.0 | Knubbel: Gleisende sticht 1.0 px² neben dem Gleis heraus, in das es mündet |
| region_mob | montbovon | GGk | -2545.5, -515.5 | Knubbel: Gleisende sticht 0.4 px² neben dem Gleis heraus, in das es mündet |
| region_szu | zurich_giesshubel | GGk | 505.2, 76.0 | Knubbel: Gleisende sticht 0.2 px² neben dem Gleis heraus, in das es mündet |
| solothurn | solothurn | GGk | 1115.0, 405.2 | Knubbel: Gleisende sticht 1.0 px² neben dem Gleis heraus, in das es mündet |
| solothurn | solothurn | GGk | 1384.1, 458.0 | Knubbel: Gleisende sticht 1.0 px² neben dem Gleis heraus, in das es mündet |
| solothurn | solothurn | GGk | 1363.2, 458.0 | Knubbel: Gleisende sticht 1.0 px² neben dem Gleis heraus, in das es mündet |
| szu__zurich_giesshubel | zurich_giesshubel | GGk | 255.3, 200.0 | Knubbel: Gleisende sticht 1.0 px² neben dem Gleis heraus, in das es mündet |
| szu__zurich_giesshubel | zurich_giesshubel | GGk | 261.3, 200.0 | Knubbel: Gleisende sticht 0.8 px² neben dem Gleis heraus, in das es mündet |

## Behoben gegen veröffentlicht: 8

- mob__montbovon GE (322.8, -10.0) loses Gleisende, Stück 150 px
- region_mob GE (-2545.5, -515.5) loses Gleisende, Stück 63 px
- region_szu GE (519.7, 76.0) Gleisende 5.3 px neben einem Gleis (Stoss), Stück 58 px
- region_szu GE (546.3, 64.9) Gleisende 5.3 px neben einem Gleis (Stoss), Stück 25 px
- region_szu GE (502.7, 76.0) loses Gleisende, Stück 18 px
- szu__zurich_giesshubel GE (295.7, 200.0) loses Gleisende, Stück 139 px
- szu__zurich_giesshubel GE (255.3, 200.0) loses Gleisende, Stück 42 px
- region_szu GS (525.8, 76.0) Kreuzung ohne OSM-Grund (IDs): Way 110676793 × 302542005 – kein gemeinsamer Knoten, gleiche Ebene (zurich_gies

## Messfehler-Kandidaten: HT in abgenommenen Bahnhöfen (9) – Prüfung anpassen, nicht Daniel fragen (7.12.)

- neuchatel neuchatel HT5 (1089.7, 253.9) Fahrweg falsch an Weiche 631669669: im Plan führt Way 579953619 auf Way 49695773 weiter, in OSM ist der Weiche
- region laufelfingen HT5 (-249.2, -640.1) Fahrweg falsch an Weiche 1915868109: im Plan führt Way 181150964 auf Way 57042500 weiter, in OSM ist der Weich
- region tecknau HT5 (-15.4, -796.5) Fahrweg falsch an Weiche 12328327452: im Plan führt Way 1332575178 auf Way 181147015 weiter, in OSM ist der We
- region_ne gorgier_saint_aubin HT3 (-2430.5, 1552.7) Gleis an falscher Weiche: Way 684645116 hängt im Plan an Weiche 1951569819, in OSM an 1951569814
- region_ne travers HT2 (-3008.3, 744.6) Einmündung ohne OSM-Verbindung: Way 184057390/507897181 × 27994979/40109672/61695181/696950944 (in OSM erst üb
- region_ne bevaix HT5 (-2200.6, 1264.3) Fahrweg falsch an Weiche 434342847: im Plan führt Way 49168394 auf Way 37277980 weiter, in OSM ist der Weichen
- region_ne muntschemier HT5 (1866.1, -874.5) Fahrweg falsch an Weiche 29383771: im Plan führt Way 380268817 auf Way 413135398 weiter, in OSM ist der Weiche
- zofingen zofingen HT2 (395.8, 157.1) Einmündung ohne OSM-Verbindung: Way 195101325 × 195100773 (in OSM erst über 60 m verbunden)
- zofingen zofingen HT5 (395.8, 157.1) Fahrweg falsch an Weiche 2055879903: im Plan führt Way 902335243 auf Way 195100773 weiter, in OSM ist der Weic

## Abgenommene Bahnhöfe mit offener Topologie

| Bahnhof | Abnahme | offen | in Plänen | falsch neu |
|---|---|---|---|---|
| aarburg_oftringen | 2026-10-14 | 1 | region 1 | 0 |
| concise | 2026-10-20 | 1 | region_ne 1 | 0 |
| cornaux | 2026-10-15 | 3 | region_ne 3 | 0 |
| kerzers | 2026-10-14 | 1 | region_ne 1 | 0 |
| olten_hammer | 2026-10-13 | 2 | olten_hammer 1, region 1 | 0 |
| rothrist | 2026-10-29 | 6 | region 4, rothrist 2 | 0 |
| thun | 2026-10-15 | 2 | thun 2 | 0 |
| zofingen | 2026-10-14 | 1 | zofingen 1 | 0 |

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| basel | 79 | 0 | 0 |
| region | 40 | 2 | 0 |
| solothurn | 34 | 0 | 4 |
| bern | 24 | 0 | 0 |
| region_mob | 23 | 0 | 1 |
| aarau | 13 | 0 | 0 |
| szu__zurich_giesshubel | 13 | 0 | 4 |
| region_ne | 11 | 0 | 0 |
| region_szu | 10 | 0 | 2 |
| konolfingen | 7 | 0 | 0 |
| mob__zweisimmen | 6 | 0 | 0 |
| olten | 6 | 0 | 0 |
| mob__montreux | 4 | 0 | 0 |
| region_vereina | 3 | 0 | 0 |
| thun | 2 | 0 | 0 |
| mob__montbovon | 2 | 0 | 2 |
| rothrist | 2 | 0 | 0 |
| mob__chamby | 1 | 0 | 0 |
| olten_hammer | 1 | 0 | 0 |
| zofingen | 1 | 1 | 0 |

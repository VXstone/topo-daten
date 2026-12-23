# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 141 (geeicht) + 21 ungeeicht; neu gegen veröffentlicht: 1 falsch, 0 neu gemessen, 0 ungeeicht, 0 Pins; behoben 20; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 7; Sperre SP: 4 (SP2 basel, SP2 bern, SP3 olten)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP2 | basel | G0 schlechter als veröffentlicht: GS 21→22 |
| SP2 | basel | HT schlechter als veröffentlicht: HT2 16→18 |
| SP2 | bern | HT schlechter als veröffentlicht: HT1 8→10 |
| SP3 | olten | Handlinien gezeichnet 97→98 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| region_szu | zurich_giesshubel | GE | 555.6, 29.1 | loses Gleisende, Stück 13 px |

## Behoben gegen veröffentlicht: 20

- aarau GE (2985.0, 195.3) loses Gleisende, Stück 181 px
- basel GE (981.7, 477.2) loses Gleisende, Stück 129 px
- basel GE (1784.0, 349.2) loses Gleisende, Stück 154 px
- basel GE (407.6, 639.6) Gleisende 5.2 px neben einem Gleis (Stoss), Stück 19 px
- basel GE (1060.2, 357.2) loses Gleisende, Stück 27 px
- bern GE (808.9, 110.0) loses Gleisende, Stück 148 px
- bern GE (1008.6, 593.5) loses Gleisende, Stück 13 px
- bern GE (489.8, 743.6) loses Gleisende, Stück 55 px
- bern GE (1025.9, 575.6) loses Gleisende, Stück 250 px
- mob__montbovon GE (322.8, -10.0) loses Gleisende, Stück 150 px
- region GE (24.3, 726.6) loses Gleisende, Stück 40 px
- region GE (3520.0, -527.5) Gleisende 2.6 px neben einem Gleis (Stoss), Stück 76 px
- region_mob GE (-2327.1, -92.2) loses Gleisende, Stück 63 px
- region_szu GE (534.4, 68.0) Gleisende 2.7 px neben einem Gleis (Stoss), Stück 15 px
- solothurn GE (1365.4, 444.8) loses Gleisende, Stück 36 px
- solothurn GE (1382.2, 444.8) loses Gleisende, Stück 89 px
- solothurn GE (1434.3, 378.8) loses Gleisende, Stück 89 px
- solothurn Pin (890.4, 294.4) Hinweis Daniel zcz3: Solothurn: nicht verbunden (Gleisende 1.9 px neben dem Gleis)
- aarau Pin (824.6, 307.0) Hinweis Daniel 72ah: Aarau: Gleis im Nichts?
- region Pin (2607.6, -447.4) Hinweis Daniel v3ts: Aarau: nicht verbundenes Gleis (wie 72ah)

## Messfehler-Kandidaten: HT in abgenommenen Bahnhöfen (7) – Prüfung anpassen, nicht Daniel fragen (7.12.)

- neuchatel neuchatel HT5 (1089.7, 253.9) Fahrweg falsch an Weiche 631669669: im Plan führt Way 579953619 auf Way 49695773 weiter, in OSM ist der Weiche
- region tecknau HT5 (-15.4, -795.8) Fahrweg falsch an Weiche 12328327452: im Plan führt Way 1332575178 auf Way 181147015 weiter, in OSM ist der We
- region_ne gorgier_saint_aubin HT3 (-2435.6, 1559.5) Gleis an falscher Weiche: Way 684645116 hängt im Plan an Weiche 1951569819, in OSM an 1951569814
- region_ne bevaix HT5 (-2205.6, 1271.9) Fahrweg falsch an Weiche 434342847: im Plan führt Way 49168394 auf Way 37277980 weiter, in OSM ist der Weichen
- region_ne muntschemier HT5 (1873.7, -871.5) Fahrweg falsch an Weiche 29383771: im Plan führt Way 380268817 auf Way 413135398 weiter, in OSM ist der Weiche
- zofingen zofingen HT2 (395.8, 157.1) Einmündung ohne OSM-Verbindung: Way 195101325 × 195100773 (in OSM erst über 60 m verbunden)
- zofingen zofingen HT5 (395.8, 157.1) Fahrweg falsch an Weiche 2055879903: im Plan führt Way 902335243 auf Way 195100773 weiter, in OSM ist der Weic

## Abgenommene Bahnhöfe mit offener Topologie

| Bahnhof | Abnahme | offen | in Plänen | falsch neu |
|---|---|---|---|---|
| concise | 2026-10-20 | 1 | region_ne 1 | 0 |
| cornaux | 2026-10-15 | 2 | region_ne 2 | 0 |
| rothrist | 2026-10-29 | 3 | rothrist 1, region 2 | 0 |
| thun | 2026-10-15 | 2 | thun 2 | 0 |

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| basel | 23 | 1 | 0 |
| bern | 22 | 4 | 0 |
| region | 22 | 2 | 0 |
| solothurn | 15 | 0 | 0 |
| region_mob | 13 | 1 | 0 |
| szu__zurich_giesshubel | 11 | 0 | 0 |
| region_szu | 10 | 0 | 1 |
| olten | 6 | 0 | 0 |
| konolfingen | 5 | 0 | 0 |
| region_ne | 3 | 6 | 0 |
| aarau | 3 | 2 | 0 |
| region_vereina | 2 | 1 | 0 |
| thun | 2 | 0 | 0 |
| mob__montreux | 2 | 0 | 0 |
| rothrist | 1 | 3 | 0 |
| mob__zweisimmen | 1 | 0 | 0 |
| zofingen | 0 | 1 | 0 |

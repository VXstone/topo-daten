# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 173 (geeicht) + 20 ungeeicht; neu gegen veröffentlicht: 3 falsch, 7 neu gemessen, 1 ungeeicht, 0 Pins; behoben 16; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 7; Sperre SP: 5 (SP2 aarau, SP2 region, SP3 olten, SP3 region)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP2 | aarau | G0 schlechter als veröffentlicht: GG 6→7 |
| SP2 | aarau | HT schlechter als veröffentlicht: HT1 3→5 |
| SP2 | region | G0 schlechter als veröffentlicht: GW 0→1, GT 5→9 |
| SP3 | olten | Handlinien gezeichnet 97→98 |
| SP3 | region | Handlinien gezeichnet 101→102 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| aarau | aarau | GE | 2985.0, 195.3 | loses Gleisende, Stück 181 px |
| region_ne | cornaux | GE | 502.6, -1552.2 | Gleisende 5.1 px neben einem Gleis (Stoss), Stück 6 px |
| region_ne | cornaux | GGk | 427.1, -1500.8 | Knubbel: Gleisende sticht 0.2 px² neben dem Gleis heraus, in das es mündet |

## Neu gemessen (Zeichnung unverändert): 7

- basel GE (1848.0, 581.6) Gleisende 0.0 px neben einem Gleis (Stoss), Stück 359 px
- basel GE (1901.9, 304.4) Gleisende 1.8 px neben einem Gleis (Stoss), Stück 189 px
- bern GE (273.7, 267.2) Gleisende 0.0 px neben einem Gleis (Stoss), Stück 171 px
- bern GE (1039.0, 229.9) Gleisende 0.0 px neben einem Gleis (Stoss), Stück 115 px
- bern GE (519.7, 354.9) Gleisende 0.0 px neben einem Gleis (Stoss), Stück 40 px
- bern GE (361.0, 206.0) Gleisende 0.0 px neben einem Gleis (Stoss), Stück 14 px
- bern GE (838.7, 580.4) Gleisende 3.4 px neben einem Gleis (Stoss), Stück 22 px

## Neu, ungeeicht (zum Ansehen): 1

- aarau PT3 (855.4, 346.7) Portal ohne OSM-Portalstelle

## Behoben gegen veröffentlicht: 16

- aarau GE (2952.7, 142.5) loses Gleisende, Stück 176 px
- basel GE (1850.4, 232.4) loses Gleisende, Stück 33 px
- region GE (3392.7, -507.9) Gleisende 2.5 px neben einem Gleis (Stoss), Stück 11 px
- region GE (-249.0, -1285.0) loses Gleisende, Stück 402 px
- region GE (-15.7, -1297.0) loses Gleisende, Stück 168 px
- region GE (-5.7, -1297.0) loses Gleisende, Stück 168 px
- region_mob GE (-4019.4, 3191.2) loses Gleisende, Stück 194 px
- region_mob GE (-3269.2, 1188.5) loses Gleisende, Stück 212 px
- region_ne GE (469.3, -1518.8) Gleisende 5.1 px neben einem Gleis (Stoss), Stück 6 px
- region_ne GE (2979.5, 1028.6) loses Gleisende, Stück 175 px
- region_ne GE (-3342.2, 2669.7) loses Gleisende, Stück 153 px
- szu__zurich_giesshubel GE (328.5, 180.1) loses Gleisende, Stück 36 px
- szu__zurich_giesshubel GE (328.5, 186.8) loses Gleisende, Stück 18 px
- region GGk (3395.3, -507.9) Knubbel: Gleisende sticht 0.2 px² neben dem Gleis heraus, in das es mündet
- region_ne GGk (393.8, -1467.4) Knubbel: Gleisende sticht 0.2 px² neben dem Gleis heraus, in das es mündet
- aarau PT3 (855.4, 267.5) Portal ohne OSM-Portalstelle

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
| aarburg_oftringen | 2026-10-14 | 1 | region 1 | 0 |
| concise | 2026-10-20 | 1 | region_ne 1 | 0 |
| cornaux | 2026-10-15 | 2 | region_ne 2 | 2 |
| rothrist | 2026-10-29 | 3 | rothrist 1, region 2 | 0 |
| thun | 2026-10-15 | 2 | thun 2 | 0 |

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| bern | 37 | 4 | 0 |
| basel | 30 | 1 | 0 |
| region | 22 | 2 | 0 |
| solothurn | 20 | 0 | 0 |
| region_mob | 14 | 1 | 0 |
| szu__zurich_giesshubel | 11 | 0 | 0 |
| region_szu | 10 | 0 | 0 |
| konolfingen | 6 | 0 | 0 |
| olten | 6 | 0 | 0 |
| aarau | 5 | 1 | 1 |
| region_ne | 3 | 6 | 2 |
| region_vereina | 2 | 1 | 0 |
| thun | 2 | 0 | 0 |
| mob__montreux | 2 | 0 | 0 |
| mob__montbovon | 1 | 0 | 0 |
| rothrist | 1 | 3 | 0 |
| mob__zweisimmen | 1 | 0 | 0 |
| zofingen | 0 | 1 | 0 |

# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 123 (geeicht) + 21 ungeeicht; neu gegen veröffentlicht: 0 falsch, 0 neu gemessen, 0 ungeeicht, 1 Pins; behoben 19; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 7; Sperre SP: 3 (SP2 bern, SP2 solothurn, SP3 olten)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP2 | bern | G0 schlechter als veröffentlicht: GG 32→43 |
| SP2 | solothurn | G0 schlechter als veröffentlicht: GS 0→1, GG 4→12, GP 0→1 |
| SP3 | olten | Handlinien gezeichnet 97→98 |


## Behoben gegen veröffentlicht: 19

- bern GE (968.0, 739.4) Gleisende 2.6 px neben einem Gleis (Stoss), Stück 10 px
- bern GE (968.1, 729.2) Gleisende 0.4 px neben einem Gleis (Stoss), Stück 10 px
- bern GE (969.3, 743.6) Gleisende 4.4 px neben einem Gleis (Stoss), Stück 37 px
- bern GE (999.3, 729.2) loses Gleisende, Stück 14 px
- bern GE (1016.7, 729.2) Gleisende 3.3 px neben einem Gleis (Stoss), Stück 22 px
- solothurn GE (933.5, 545.6) loses Gleisende, Stück 107 px
- solothurn GE (1040.3, 521.6) loses Gleisende, Stück 103 px
- solothurn GE (1142.9, 521.6) loses Gleisende, Stück 103 px
- solothurn GE (1146.7, 86.0) loses Gleisende, Stück 42 px
- solothurn GE (1096.3, 86.0) loses Gleisende, Stück 52 px
- bern GGk (968.0, 739.4) Knubbel: Gleisende sticht 5.1 px² neben dem Gleis heraus, in das es mündet
- bern GGk (1016.7, 729.2) Knubbel: Gleisende sticht 5.1 px² neben dem Gleis heraus, in das es mündet
- mob__montreux Pin (497.9, 258.7) Hinweis Daniel opsf: Montreux: komische Überlappungen
- solothurn Pin (1429.3, 439.9) Hinweis Daniel 0bw9: Solothurn: Gleis nach unten, Knick, dann über anderen Gleisen nach oben
- solothurn Pin (1480.8, 383.2) Hinweis Daniel t6x0: Solothurn: Kreuzung ohne OSM-Knoten (Linien überlagern sich)
- solothurn Pin (1494.7, 375.8) Hinweis Daniel 0fpo: Solothurn: sauberes Gleis ins Nichts
- solothurn Pin (1117.6, 88.8) Hinweis Daniel 1z5a: Solothurn: wie Spitzkehre Perron–Strecke, ist eine Kurve nach oben (Linie ohne OSM-ID, ID
- solothurn Pin (1160.0, 86.0) Hinweis Daniel e080: Solothurn: Prellbock da, Pfeil nach Langenthal falsch rum eingebunden (Eichung T0b, GE)
- solothurn Pin (1175.4, 504.9) Hinweis Daniel uyue: Solothurn: Perron auf Gleis, «gerader Knubbel» von Gl. 10 her (Linie ohne OSM-ID, ID1c)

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
| region | 22 | 2 | 0 |
| bern | 15 | 4 | 0 |
| region_mob | 13 | 1 | 0 |
| szu__zurich_giesshubel | 11 | 0 | 0 |
| region_szu | 10 | 0 | 0 |
| olten | 6 | 0 | 0 |
| konolfingen | 5 | 0 | 0 |
| solothurn | 5 | 0 | 0 |
| region_ne | 3 | 6 | 0 |
| aarau | 3 | 2 | 0 |
| region_vereina | 2 | 1 | 0 |
| thun | 2 | 0 | 0 |
| rothrist | 1 | 3 | 0 |
| mob__montreux | 1 | 0 | 0 |
| mob__zweisimmen | 1 | 0 | 0 |
| zofingen | 0 | 1 | 0 |

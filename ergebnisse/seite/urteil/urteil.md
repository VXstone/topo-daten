# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 192 (geeicht) + 20 ungeeicht; neu gegen veröffentlicht: 6 falsch, 0 neu gemessen, 0 ungeeicht, 2 Pins; behoben 5; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 7; Sperre SP: 4 (SP2 region_mob, SP3 olten, SP3 region)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP2 | region_mob | G0 schlechter als veröffentlicht: GS 1→2, GW 0→1 |
| SP2 | region_mob | HT schlechter als veröffentlicht: HT7 0→1 |
| SP3 | olten | Handlinien gezeichnet 97→98 |
| SP3 | region | Handlinien gezeichnet 101→102 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| region_mob | les_avants | GE | -3208.4, 609.0 | loses Gleisende, Stück 12 px |
| region_mob | montbovon | GE | -2060.2, 2.5 | loses Gleisende, Stück 63 px |
| region_mob |  | GE | -4782.2, 2307.9 | loses Gleisende, Stück 194 px |
| region_mob |  | GE | -2031.9, -185.6 | loses Gleisende, Stück 219 px |
| region_mob |  | HT7 | -3542.2, 819.4 | Linie der Region (120) kreuzt einer anderen Linie ohne OSM-Kreuzung |
| region_mob |  | GS | -3542.5, 819.4 | Kreuzung ohne OSM-Grund (IDs): Way 27921758/275116223/275116228/892825072/892825073/1362301445/1362301446 × 532550009 –  |

## Behoben gegen veröffentlicht: 5

- region_mob GE (-3009.6, 999.5) loses Gleisende, Stück 12 px
- region_mob GE (-2317.3, -97.7) loses Gleisende, Stück 63 px
- region_mob GE (-4008.0, 3183.0) loses Gleisende, Stück 194 px
- region_mob GE (-3259.5, 1183.0) loses Gleisende, Stück 212 px
- region_vereina Pin (-807.1, -606.3) Hinweis Daniel kru8: Vereina: als Doppelspur bis ans gleiche Ende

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
| bern | 32 | 4 | 0 |
| basel | 29 | 1 | 0 |
| region | 28 | 2 | 0 |
| region_mob | 23 | 1 | 6 |
| solothurn | 20 | 0 | 0 |
| szu__zurich_giesshubel | 13 | 0 | 0 |
| region_szu | 12 | 0 | 0 |
| konolfingen | 6 | 0 | 0 |
| olten | 6 | 0 | 0 |
| aarau | 5 | 1 | 0 |
| region_ne | 5 | 6 | 0 |
| mob__montreux | 4 | 0 | 0 |
| region_vereina | 3 | 1 | 0 |
| thun | 2 | 0 | 0 |
| mob__montbovon | 1 | 0 | 0 |
| rothrist | 1 | 3 | 0 |
| mob__zweisimmen | 1 | 0 | 0 |
| vereina__klosters_platz | 1 | 0 | 0 |
| zofingen | 0 | 1 | 0 |

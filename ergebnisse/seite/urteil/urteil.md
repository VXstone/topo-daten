# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 268 (geeicht) + 3 ungeeicht; neu gegen veröffentlicht: 9 falsch, 0 neu gemessen, 0 ungeeicht, 0 Pins; behoben 13; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 7

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| region_mob | les_avants | GE | -3010.7, 1000.6 | loses Gleisende, Stück 12 px |
| region_mob | montbovon | GE | -2318.5, -96.5 | loses Gleisende, Stück 63 px |
| region_mob |  | GE | -4009.2, 3184.1 | loses Gleisende, Stück 194 px |
| region_mob |  | GE | -3260.6, 1184.1 | loses Gleisende, Stück 212 px |
| region_mob | zweisimmen | GGk | 237.5, -2339.7 | Knubbel: Gleisende sticht 0.2 px² neben dem Gleis heraus, in das es mündet |
| region_mob | zweisimmen | GGk | 139.6, -2298.7 | Knubbel: Gleisende sticht 1.7 px² neben dem Gleis heraus, in das es mündet |
| region_mob | zweisimmen | GGk | 146.8, -2291.7 | Knubbel: Gleisende sticht 1.7 px² neben dem Gleis heraus, in das es mündet |
| region_mob | zweisimmen | GGk | 143.9, -2260.3 | Knubbel: Gleisende sticht 1.7 px² neben dem Gleis heraus, in das es mündet |
| region_mob | lenk_im_simmental | GGk | 73.3, -1079.1 | Knubbel: Gleisende sticht 1.2 px² neben dem Gleis heraus, in das es mündet |

## Behoben gegen veröffentlicht: 13

- region_mob GE (-3237.5, 582.1) loses Gleisende, Stück 12 px
- region_mob GE (-2545.5, -515.5) loses Gleisende, Stück 63 px
- region_mob GE (-4235.6, 2766.3) loses Gleisende, Stück 194 px
- region_mob GE (-3487.2, 765.8) loses Gleisende, Stück 212 px
- region_mob GGk (830.9, -1221.1) Knubbel: Gleisende sticht 0.2 px² neben dem Gleis heraus, in das es mündet
- region_mob GGk (725.6, -1234.6) Knubbel: Gleisende sticht 1.7 px² neben dem Gleis heraus, in das es mündet
- region_mob GGk (728.3, -1224.9) Knubbel: Gleisende sticht 1.7 px² neben dem Gleis heraus, in das es mündet
- region_mob GGk (710.1, -1199.2) Knubbel: Gleisende sticht 1.7 px² neben dem Gleis heraus, in das es mündet
- region_mob GGk (606.3, -65.1) Knubbel: Gleisende sticht 1.2 px² neben dem Gleis heraus, in das es mündet
- region HT8b (-16.0, 462.4) Weiche fehlt im Plan: Olten–Olten Hammer  an keinem Ort gezeichnet (OSM 635800748)
- region_mob HT8b (1310.5, -503.8) Weiche fehlt im Plan: Zweisimmen–Oeschseite  an keinem Ort gezeichnet (OSM 2478231993)
- region_szu HT8b (854.1, 96.2) Weiche fehlt im Plan: Zürich Selnau–Zürich Giesshübel  an keinem Ort gezeichnet (OSM 81968385, 1262541542)
- region_szu HT8b (934.7, 96.2) Weiche fehlt im Plan: Zürich Selnau–Zürich Giesshübel  unsicher auf Zürich Selnau–Zürich Giesshübel (OSM 25969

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
| cornaux | 2026-10-15 | 3 | region_ne 3 | 0 |
| olten_hammer | 2026-10-13 | 2 | olten_hammer 1, region 1 | 0 |
| rothrist | 2026-10-29 | 6 | region 4, rothrist 2 | 0 |
| thun | 2026-10-15 | 2 | thun 2 | 0 |
| zofingen | 2026-10-14 | 1 | zofingen 1 | 0 |

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| basel | 79 | 0 | 0 |
| region | 39 | 2 | 0 |
| solothurn | 30 | 0 | 0 |
| bern | 24 | 0 | 0 |
| region_mob | 20 | 0 | 9 |
| aarau | 13 | 0 | 0 |
| szu__zurich_giesshubel | 11 | 0 | 0 |
| region_szu | 10 | 0 | 0 |
| region_ne | 8 | 0 | 0 |
| konolfingen | 7 | 0 | 0 |
| mob__zweisimmen | 6 | 0 | 0 |
| olten | 6 | 0 | 0 |
| mob__montreux | 4 | 0 | 0 |
| region_vereina | 3 | 0 | 0 |
| thun | 2 | 0 | 0 |
| rothrist | 2 | 0 | 0 |
| mob__montbovon | 1 | 0 | 0 |
| mob__chamby | 1 | 0 | 0 |
| olten_hammer | 1 | 0 | 0 |
| zofingen | 1 | 1 | 0 |

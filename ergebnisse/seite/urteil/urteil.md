# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 194 (geeicht) + 5 ungeeicht; neu gegen veröffentlicht: 1 falsch, 0 neu gemessen, 0 ungeeicht, 0 Pins; behoben 13; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 7; Sperre SP: 2 (SP2 bern, SP2 solothurn)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP2 | bern | HT schlechter als veröffentlicht: HT2 10→11, HT5 92→98 |
| SP2 | solothurn | G0 schlechter als veröffentlicht: GQ 0→1, GE 11→12 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| solothurn | solothurn | GE | 1429.3, 392.0 | loses Gleisende, Stück 89 px |

## Behoben gegen veröffentlicht: 13

- bern GE (1244.1, 261.1) Gleisende 6.0 px neben einem Gleis (Stoss), Stück 89 px
- bern GS (949.3, 341.4) Kreuzung ohne OSM-Grund (IDs): Way 185262709 × 67736439 – kein gemeinsamer Knoten, gleiche Ebene
- bern GS (1254.8, 267.0) Kreuzung ohne OSM-Grund (IDs): Way 448160780 × 64778516 – kein gemeinsamer Knoten, gleiche Ebene
- solothurn GS (1379.2, 392.0) Kreuzung ohne OSM-Grund (IDs): Way 49565840 × 251195478 – kein gemeinsamer Knoten, gleiche Ebene
- solothurn GS (1412.3, 392.0) Kreuzung ohne OSM-Grund (IDs): Way 49565840 × 136053985 – kein gemeinsamer Knoten, gleiche Ebene
- solothurn GS (1382.3, 379.0) Kreuzung ohne OSM-Grund (IDs): Way 49565841 × 251195478 – kein gemeinsamer Knoten, gleiche Ebene
- solothurn GS (1415.4, 379.0) Kreuzung ohne OSM-Grund (IDs): Way 49565841 × 136053985 – kein gemeinsamer Knoten, gleiche Ebene
- solothurn GS (1376.1, 405.0) Kreuzung ohne OSM-Grund (IDs): Way 49565842 × 251195478 – kein gemeinsamer Knoten, gleiche Ebene
- solothurn GS (1372.2, 418.0) Kreuzung ohne OSM-Grund (IDs): Way 49565844 × 251195478 – kein gemeinsamer Knoten, gleiche Ebene
- solothurn GS (1385.4, 366.0) Kreuzung ohne OSM-Grund (IDs): Way 49565846 × 251195478 – kein gemeinsamer Knoten, gleiche Ebene
- solothurn GS (1419.1, 366.0) Kreuzung ohne OSM-Grund (IDs): Way 49565846 × 136053985 – kein gemeinsamer Knoten, gleiche Ebene
- solothurn GS (1410.8, 398.2) Kreuzung ohne OSM-Grund (IDs): Way 136053985 × 251195472 – kein gemeinsamer Knoten, gleiche Ebene
- bern HT2 (545.6, 24.6) Einmündung ohne OSM-Verbindung: Way 65599797 × 65596798 (in OSM erst über 73 m verbunden)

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
| bern | 39 | 2 | 0 |
| basel | 33 | 0 | 0 |
| region | 28 | 2 | 0 |
| solothurn | 22 | 0 | 1 |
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

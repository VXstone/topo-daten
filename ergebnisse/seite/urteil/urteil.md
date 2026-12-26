# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 46 (geeicht) + 4 ungeeicht; neu gegen veröffentlicht: 4 falsch, 0 neu gemessen, 1 ungeeicht, 0 Pins; behoben 7; Sperre SP: 8 (SP1 basel, SP1 region, SP1 region_killwangen, SP1 region_ne, SP2 basel, SP2 region, SP2 region_ne, SP3 olten)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP1 | basel | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | basel | HT schlechter als veröffentlicht: HT5 389→402 |
| SP1 | region | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region | G0 schlechter als veröffentlicht: GP 3→4 |
| SP1 | region_killwangen | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | region_ne | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region_ne | G0 schlechter als veröffentlicht: GS 1→2, GG 10→11, GQ 1→2, GP 1→3, GW 1→3 |
| SP3 | olten | Handlinien gezeichnet 97→98 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| region_ne |  | GE | 4182.9, -3109.5 | loses Gleisende, Stück 49 px |
| region_ne |  | HT7 | 4185.6, -3082.2 | Linie der Region (232/410) kreuzt einer anderen Linie ohne OSM-Kreuzung |
| region_ne |  | HT7 | 4174.9, -3087.7 | Linie der Region (410) kreuzt einer anderen Linie ohne OSM-Kreuzung |
| region_ne | biel_bienne | HT2 | 2217.9, -1957.7 | Einmündung ohne OSM-Verbindung: Way 1346435704 × 1346435703 (in OSM erst über 382 m verbunden) |

## Neu, ungeeicht (zum Ansehen): 1

- region_ne PT3 (2797.2, -2299.8) Portal ohne OSM-Portalstelle

## Behoben gegen veröffentlicht: 7

- region_ne GE (4136.7, -3020.8) Gleisende 3.6 px neben einem Gleis (Stoss), Stück 44 px
- region_ne GE (4156.9, -3055.9) loses Gleisende, Stück 44 px
- region_ne GE (4154.0, -3010.8) loses Gleisende, Stück 44 px
- region_ne HT7 (4160.8, -3030.6) Linie der Region (232/410) kreuzt einer anderen Linie ohne OSM-Kreuzung
- region_ne HT7 (4150.2, -3036.1) Linie der Region (410) kreuzt einer anderen Linie ohne OSM-Kreuzung
- region_ne PT3 (2743.2, -2204.7) Portal ohne OSM-Portalstelle
- region_ne HT2 (2582.1, -2072.6) Einmündung ohne OSM-Verbindung: Way 1199572634/1199572637 × 429148808 (in OSM erst über 192 m verbunden)

## Abgenommene Bahnhöfe mit offener Topologie

| Bahnhof | Abnahme | offen | in Plänen | falsch neu |
|---|---|---|---|---|

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| basel | 26 | 0 | 0 |
| bern | 10 | 0 | 0 |
| region_ne | 7 | 1 | 4 |
| region_killwangen | 2 | 2 | 0 |
| region | 1 | 1 | 0 |

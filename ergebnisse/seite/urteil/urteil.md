# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 59 (geeicht) + 3 ungeeicht; neu gegen veröffentlicht: 5 falsch, 0 neu gemessen, 0 ungeeicht, 0 Pins; behoben 4; Sperre SP: 9 (SP1 aarau, SP1 basel, SP1 region, SP1 region_killwangen, SP1 region_ne, SP1 solothurn, SP2 region_killwangen, SP2 region_ne, SP3 olten)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP1 | aarau | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | basel | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | region | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | region_killwangen | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region_killwangen | G0 schlechter als veröffentlicht: GS 2→4, GG 18→22 |
| SP1 | region_ne | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region_ne | G0 schlechter als veröffentlicht: GE 2→4 |
| SP1 | solothurn | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP3 | olten | Handlinien gezeichnet 97→98 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| region_killwangen |  | GE | 831.5, 677.7 | loses Gleisende, Stück 220 px |
| region_ne |  | GE | 4035.4, -2941.1 | loses Gleisende, Stück 44 px |
| region_ne |  | GE | 4055.6, -2976.1 | Gleisende 3.6 px neben einem Gleis (Stoss), Stück 44 px |
| region_killwangen | wurenlos | GGk | 490.8, 68.7 | Knubbel: Gleisende sticht 0.5 px² neben dem Gleis heraus, in das es mündet |
| region_killwangen | killwangen_spreitenbach | GGk | 463.5, 349.7 | Knubbel: Gleisende sticht 1.2 px² neben dem Gleis heraus, in das es mündet |

## Behoben gegen veröffentlicht: 4

- region_killwangen GE (836.2, 636.9) loses Gleisende, Stück 200 px
- region_ne HT7 (4040.3, -2957.9) Linie der Region (232/410) kreuzt einer anderen Linie ohne OSM-Kreuzung
- region_killwangen GGk (550.2, 129.2) Knubbel: Gleisende sticht 0.5 px² neben dem Gleis heraus, in das es mündet
- region_killwangen GGk (482.2, 322.7) Knubbel: Gleisende sticht 1.2 px² neben dem Gleis heraus, in das es mündet

## Abgenommene Bahnhöfe mit offener Topologie

| Bahnhof | Abnahme | offen | in Plänen | falsch neu |
|---|---|---|---|---|

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| basel | 24 | 0 | 0 |
| region_ne | 12 | 1 | 2 |
| bern | 10 | 0 | 0 |
| region | 10 | 2 | 0 |
| region_killwangen | 3 | 0 | 3 |

# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 49 (geeicht) + 2 ungeeicht; neu gegen veröffentlicht: 9 falsch, 0 neu gemessen, 1 ungeeicht, 0 Pins; behoben 21; Sperre SP: 21 (SP1 basel, SP1 bern, SP1 mob__montreux, SP1 mob__zweisimmen, SP1 region, SP1 region_killwangen, SP1 region_mob, SP1 region_ne, SP1 region_vereina, SP1 solothurn, SP1 vereina__sagliains, SP2 mob__montreux, SP2 mob__zweisimmen, SP2 region, SP2 region_mob, SP2 region_ne, SP2 region_vereina, SP2 solothurn, SP3 olten)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP1 | basel | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | bern | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | mob__montreux | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | mob__montreux | G0 schlechter als veröffentlicht: GT 0→1 |
| SP1 | mob__zweisimmen | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | mob__zweisimmen | G0 schlechter als veröffentlicht: GG 6→7 |
| SP2 | mob__zweisimmen | HT schlechter als veröffentlicht: HT1 0→2 |
| SP1 | region | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region | G0 schlechter als veröffentlicht: GP 2→3 |
| SP1 | region_killwangen | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | region_mob | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region_mob | G0 schlechter als veröffentlicht: GS 1→2, GG 6→8 |
| SP1 | region_ne | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region_ne | G0 schlechter als veröffentlicht: GP 0→1 |
| SP2 | region_ne | HT schlechter als veröffentlicht: HT7 1→2 |
| SP1 | region_vereina | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region_vereina | G0 schlechter als veröffentlicht: GG 3→4 |
| SP1 | solothurn | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | solothurn | G0 schlechter als veröffentlicht: GG 3→4 |
| SP1 | vereina__sagliains | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP3 | olten | Handlinien gezeichnet 97→98 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| region | oensingen | GE | -1261.4, 457.8 | Gleisende 2.1 px neben einem Gleis (Stoss), Stück 11 px |
| region_ne |  | GE | 4136.7, -3020.8 | Gleisende 3.6 px neben einem Gleis (Stoss), Stück 44 px |
| region_ne |  | GE | 4156.9, -3055.9 | loses Gleisende, Stück 44 px |
| region_ne |  | GE | 4154.0, -3010.8 | loses Gleisende, Stück 44 px |
| region_ne |  | GE | 4174.3, -3045.9 | Gleisende 3.6 px neben einem Gleis (Stoss), Stück 44 px |
| region_ne |  | HT7 | 4160.8, -3030.6 | Linie der Region (232/410) kreuzt einer anderen Linie ohne OSM-Kreuzung |
| region_ne |  | HT7 | 4150.2, -3036.1 | Linie der Region (410) kreuzt einer anderen Linie ohne OSM-Kreuzung |
| basel | basel | HT3 | 2041.5, 309.2 | Gleis an falscher Weiche: Way 380726876 hängt im Plan an Weiche 1181348510, in OSM an 1900400034 |
| basel | basel | HT5 | 1739.2, 404.0 | Fahrweg falsch an Weiche 299179118: im Plan führt Way 235199973 auf Way 179634230 weiter, in OSM ist der Weichenanfang W |

## Neu, ungeeicht (zum Ansehen): 1

- region_ne PT3 (2743.2, -2204.7) Portal ohne OSM-Portalstelle

## Behoben gegen veröffentlicht: 21

- region GE (-1087.0, 450.7) Gleisende 2.2 px neben einem Gleis (Stoss), Stück 11 px
- region_ne GE (4018.1, -2951.1) Gleisende 3.6 px neben einem Gleis (Stoss), Stück 44 px
- region_ne GE (4038.3, -2986.1) loses Gleisende, Stück 44 px
- region_ne GE (4035.4, -2941.1) loses Gleisende, Stück 44 px
- region_ne GE (4055.6, -2976.1) Gleisende 3.6 px neben einem Gleis (Stoss), Stück 44 px
- region_ne HT7 (4031.5, -2966.3) Linie der Region (410) kreuzt einer anderen Linie ohne OSM-Kreuzung
- region GGk (-3070.8, 579.2) Knubbel: Gleisende sticht 0.3 px² neben dem Gleis heraus, in das es mündet
- region_ne PT3 (2647.7, -2174.8) Portal ohne OSM-Portalstelle
- region HT8a (-3348.3, 490.9) Weiche 631898919 2× gezeichnet (IDs): solothurn, solothurn_west
- region HT8a (-3442.8, 490.9) Weiche 1139244757 2× gezeichnet (IDs): solothurn, solothurn_west
- region HT8a (-3442.9, 491.0) Weiche an zwei Orten gezeichnet: Selzach–Solothurn West plan:solothurn, plan:solothurn_west  (OSM 1139244757)
- region HT8a (-3336.5, 480.8) Weiche 2574514003 2× gezeichnet (IDs): solothurn, solothurn_west
- region HT8a (-3348.3, 491.0) Weiche an zwei Orten gezeichnet: Solothurn–Solothurn West plan:solothurn, plan:solothurn_west  (OSM 631898919,
- region_ne GS (2445.9, -2045.7) Kreuzung ohne OSM-Grund (IDs): Way 147148879 × 230328435 – kein gemeinsamer Knoten, gleiche Ebene (biel_bienne
- region HT8b (-2803.7, 491.0) Weiche fehlt im Plan: Luterbach-Attisholz–Solothurn  an keinem Ort gezeichnet (OSM 663608703)
- region HT8b (-3912.2, 481.0) Weiche fehlt im Plan: Selzach–Solothurn West  unsicher auf Selzach–Solothurn West (OSM 1534496664)
- region HT8b (109.4, 491.0) Weiche fehlt im Plan: Hägendorf–Egerkingen  unsicher auf Hägendorf–Egerkingen (OSM 1551002522, 1551002524, 158
- region HT9 (120.0, 491.0) Weichen in falscher Reihenfolge längs der Strecke: Hägendorf–Egerkingen strecke:Hägendorf–Egerkingen 158999443
- region_ne HT8b (2685.9, -2012.1) Weiche fehlt im Plan: Biel/Bienne–Abgang 260  an keinem Ort gezeichnet (OSM 240248086, 240248138)
- region_ne HT8b (2639.6, -2162.7) Weiche fehlt im Plan: Biel/Bienne–Biel Mett/Bienne Mâche  an keinem Ort gezeichnet (OSM 1519295703, 4282748612
- region_ne HT8b (2656.3, -2172.3) Weiche fehlt im Plan: Biel/Bienne–Biel Mett/Bienne Mâche  unsicher auf Biel/Bienne–Biel Mett/Bienne Mâche (OSM

## Abgenommene Bahnhöfe mit offener Topologie

| Bahnhof | Abnahme | offen | in Plänen | falsch neu |
|---|---|---|---|---|

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| basel | 26 | 0 | 2 |
| bern | 10 | 0 | 0 |
| region_ne | 9 | 1 | 6 |
| region_killwangen | 3 | 0 | 0 |
| region | 1 | 1 | 1 |

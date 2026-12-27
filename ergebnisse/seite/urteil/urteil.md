# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 48 (geeicht) + 9 ungeeicht; neu gegen veröffentlicht: 14 falsch, 0 neu gemessen, 4 ungeeicht, 0 Pins; behoben 7; Sperre SP: 21 (SP1 bern, SP1 konolfingen, SP1 mob__montreux, SP1 region, SP1 region_killwangen, SP1 region_mob, SP1 region_ne, SP1 region_szu, SP1 region_vereina, SP1 rothrist, SP1 solothurn, SP1 szu__zurich_giesshubel, SP1 vereina__klosters_platz, SP1 vereina__sagliains, SP2 bern, SP2 region, SP2 region_killwangen, SP2 region_vereina, SP2 solothurn, SP3 olten, SP3 region)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP1 | bern | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | bern | G0 schlechter als veröffentlicht: GS 9→10 |
| SP1 | konolfingen | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | mob__montreux | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | region | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region | G0 schlechter als veröffentlicht: GS 1→2, GG 15→16, GT 7→11 |
| SP1 | region_killwangen | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region_killwangen | G0 schlechter als veröffentlicht: GS 3→5, GG 18→36, GQ 0→2, GP 1→5, GW 1→2, GT 1→4 |
| SP1 | region_mob | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | region_ne | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | region_szu | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | region_vereina | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | region_vereina | G0 schlechter als veröffentlicht: GS 4→6, GG 9→16, GQ 0→2, GP 0→5, GW 0→2, GT 1→3, GE 0→2 |
| SP1 | rothrist | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | solothurn | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP2 | solothurn | G0 schlechter als veröffentlicht: GS 0→1 |
| SP1 | szu__zurich_giesshubel | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | vereina__klosters_platz | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP1 | vereina__sagliains | Plan geändert, nicht in der Liste von Schritt – (keine) |
| SP3 | olten | Handlinien gezeichnet 97→98 |
| SP3 | region | Handlinien gezeichnet 101→105 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| region_killwangen |  | GE | -1294.8, 1079.3 | loses Gleisende, Stück 190 px |
| region_vereina | untervaz_trimmis | GE | -3740.7, -3241.5 | Gleisende 2.5 px neben einem Gleis (Stoss), Stück 13 px |
| region_vereina | landquart | GE | -2878.2, -3868.2 | Gleisende 0.0 px neben einem Gleis (Stoss), Stück 11 px |
| bern | bern | GS | 713.6, 182.0 | Kreuzung ohne OSM-Grund (IDs): Way 380132133 × 65596812 – kein gemeinsamer Knoten, gleiche Ebene |
| bern | bern | HT2 | 782.6, 158.0 | Einmündung ohne OSM-Verbindung: Way 64686625 × 65596803/65596812 (in OSM erst über 90 m verbunden) |
| bern | bern | HT2 | 777.3, 157.6 | Einmündung ohne OSM-Verbindung: Way 64686625 × 380132133 (in OSM erst über 129 m verbunden) |
| region | rupperswil | HT5 | 5226.0, -241.9 | Fahrweg falsch an Weiche 1015789716: im Plan führt Way 1419700023 auf Way 87351104 weiter, in OSM ist der Weichenanfang  |
| region_killwangen | wurenlos | GGk | 1394.8, -327.1 | Knubbel: Gleisende sticht 0.5 px² neben dem Gleis heraus, in das es mündet |
| region_killwangen | brugg | GGk | -945.2, -701.0 | Knubbel: Gleisende sticht 0.4 px² neben dem Gleis heraus, in das es mündet |
| region_killwangen | brugg | GGk | -629.2, -655.5 | Knubbel: Gleisende sticht 0.9 px² neben dem Gleis heraus, in das es mündet |
| region_killwangen | brugg | HT3 | -930.3, -757.1 | Gleis an falscher Weiche: Way 114813695 hängt im Plan an Weiche 1299593233, in OSM an 1299593278 |
| region_killwangen | othmarsingen | HT3 | -993.1, 576.7 | Gleis an falscher Weiche: Way 108961540 hängt im Plan an Weiche 251699046, in OSM an 966025076 |
| region_ne | biel_bienne | HT3 | 3180.6, -3200.5 | Gleis an falscher Weiche: Way 146658734 hängt im Plan an Weiche 1603626258, in OSM an 308685797 |
| region_vereina | untervaz_trimmis | GGk | -3742.0, -3239.3 | Knubbel: Gleisende sticht 0.2 px² neben dem Gleis heraus, in das es mündet |

## Neu, ungeeicht (zum Ansehen): 4

- region_killwangen PT3 (1310.3, -94.2) Portal ohne OSM-Portalstelle
- region_vereina PT1 (-3593.0, 1132.0) Portal fehlt: Runplanas-Tunnel 501 m (OSM-Knoten 330039263, Tunnel-Way 130459185)
- region_vereina PT1 (-3593.0, 1132.0) Portal fehlt: Runplanas-Tunnel 501 m (OSM-Knoten 234778764, Tunnel-Way 130459185)
- region_vereina PT1 (-2943.0, 1306.0) Portal fehlt: Nisellas-Tunnel 271 m (OSM-Knoten 234788420, Tunnel-Way 22985606) – Gegenstück gezeichnet

## Behoben gegen veröffentlicht: 7

- region_killwangen GE (782.0, 646.6) loses Gleisende, Stück 197 px
- region_killwangen GGk (484.3, 86.0) Knubbel: Gleisende sticht 0.5 px² neben dem Gleis heraus, in das es mündet
- region_killwangen PT3 (330.1, 334.2) Portal ohne OSM-Portalstelle
- region_ne GS (3166.6, -3087.9) Kreuzung ohne OSM-Grund (IDs): Way 1346435716 × 1346435710 – kein gemeinsamer Knoten, gleiche Ebene (biel_bien
- bern HT2 (806.7, 132.0) Einmündung ohne OSM-Verbindung: Way 396181864 × 65596799 (in OSM erst über 96 m verbunden)
- bern HT2 (824.5, 206.0) Einmündung ohne OSM-Verbindung: Way 64686676 × 739839091 (in OSM erst über 170 m verbunden)
- region_ne HT3 (-5625.9, 2804.9) Gleis an falscher Weiche: Way 1190923020 hängt im Plan an Weiche 930922292, in OSM an 930922268

## Abgenommene Bahnhöfe mit offener Topologie

| Bahnhof | Abnahme | offen | in Plänen | falsch neu |
|---|---|---|---|---|

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| basel | 25 | 0 | 0 |
| bern | 9 | 0 | 3 |
| region_killwangen | 6 | 2 | 6 |
| region_vereina | 5 | 6 | 3 |
| mob__montreux | 1 | 0 | 0 |
| region | 1 | 1 | 1 |
| region_ne | 1 | 0 | 1 |

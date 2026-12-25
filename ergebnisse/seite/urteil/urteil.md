# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 55 (geeicht) + 3 ungeeicht; neu gegen veröffentlicht: 21 falsch, 0 neu gemessen, 2 ungeeicht, 0 Pins; behoben 0; Sperre SP: 4 (SP2 region, SP2 region_ne, SP3 olten)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP2 | region | G0 schlechter als veröffentlicht: GG 13→15, GP 2→3, GW 0→1, GE 0→1 |
| SP2 | region_ne | G0 schlechter als veröffentlicht: GS 0→1, GG 2→11, GP 0→1, GW 0→1, GT 0→1, GE 0→2 |
| SP2 | region_ne | HT schlechter als veröffentlicht: HT6 0→2, HT7 0→2 |
| SP3 | olten | Handlinien gezeichnet 97→98 |

## Falsch: neue Zeile in geändertem Plan (zurücknehmen oder beheben)

| Plan | Bahnhof | Regel | Lage | Text |
|---|---|---|---|---|
| region | oensingen | GE | -1080.7, 450.7 | Gleisende 2.2 px neben einem Gleis (Stoss), Stück 11 px |
| region_ne |  | GE | 4044.4, -2996.9 | loses Gleisende, Stück 59 px |
| region_ne |  | GE | 4033.9, -2938.8 | loses Gleisende, Stück 59 px |
| region_ne |  | HT7 | 4040.3, -2957.9 | Linie der Region (232/410) kreuzt einer anderen Linie ohne OSM-Kreuzung |
| region_ne |  | HT7 | 4032.0, -2967.5 | Linie der Region (410) kreuzt einer anderen Linie ohne OSM-Kreuzung |
| region | solothurn | HT8a | -3368.9, 490.8 | Weiche 631898919 2× gezeichnet (IDs): solothurn, solothurn_west |
| region | solothurn | HT8a | -3463.4, 490.8 | Weiche 1139244757 2× gezeichnet (IDs): solothurn, solothurn_west |
| region | solothurn | HT8a | -3355.4, 480.7 | Weiche 2574514003 2× gezeichnet (IDs): solothurn, solothurn_west |
| region_ne | biel_bienne | GS | 2325.3, -1906.1 | Kreuzung ohne OSM-Grund (IDs): Way 1346435710 × 1346435716 – kein gemeinsamer Knoten, gleiche Ebene (biel_bienne / biel_ |
| region_ne | biel_bienne | GS | 2445.7, -2045.6 | Kreuzung ohne OSM-Grund (IDs): Way 147148879 × 230328435 – kein gemeinsamer Knoten, gleiche Ebene (biel_bienne / biel_bi |
| region | solothurn | GGk | -3088.1, 579.1 | Knubbel: Gleisende sticht 0.3 px² neben dem Gleis heraus, in das es mündet |
| region_ne | biel_bienne | HT3 | 2340.6, -2003.5 | Gleis an falscher Weiche: Way 146658734 hängt im Plan an Weiche 1603626258, in OSM an 308685797 |
| region_ne | biel_bienne | HT2 | 2583.4, -2083.8 | Einmündung ohne OSM-Verbindung: Way 1199572634/1199572637 × 429148808 (in OSM erst über 192 m verbunden) |
| region | solothurn | HT8a | -3368.9, 490.9 | Weiche an zwei Orten gezeichnet: Solothurn–Solothurn West plan:solothurn, plan:solothurn_west  (OSM 631898919, 257451400 |
| region |  | HT8b | -2830.7, 496.1 | Weiche fehlt im Plan: Luterbach-Attisholz–Solothurn  an keinem Ort gezeichnet (OSM 663608703, 2274757076) |
| region | solothurn | HT8a | -3463.5, 490.9 | Weiche an zwei Orten gezeichnet: Selzach–Solothurn West plan:solothurn, plan:solothurn_west  (OSM 1139244757) |
| region |  | HT8b | -3932.8, 480.9 | Weiche fehlt im Plan: Selzach–Solothurn West  unsicher auf Selzach–Solothurn West (OSM 1534496664) |
| region | egerkingen | HT8b | 115.7, 491.0 | Weiche fehlt im Plan: Hägendorf–Egerkingen  unsicher auf Hägendorf–Egerkingen (OSM 1551002522, 1551002524, 1589994411) |
| region_ne |  | HT8b | 2688.6, -2013.0 | Weiche fehlt im Plan: Biel/Bienne–Abgang 260  an keinem Ort gezeichnet (OSM 240248086, 240248138) |
| region_ne |  | HT8b | 2639.3, -2162.5 | Weiche fehlt im Plan: Biel/Bienne–Biel Mett/Bienne Mâche  an keinem Ort gezeichnet (OSM 1519295703, 4282748612) |
| region_ne |  | HT8b | 2656.1, -2172.2 | Weiche fehlt im Plan: Biel/Bienne–Biel Mett/Bienne Mâche  unsicher auf Biel/Bienne–Biel Mett/Bienne Mâche (OSM 151929572 |

## Neu, ungeeicht (zum Ansehen): 2

- region_ne PT3 (2647.4, -2174.8) Portal ohne OSM-Portalstelle
- region HT9 (127.0, 491.0) Weichen in falscher Reihenfolge längs der Strecke: Hägendorf–Egerkingen strecke:Hägendorf–Egerkingen 158999443

## Abgenommene Bahnhöfe mit offener Topologie

| Bahnhof | Abnahme | offen | in Plänen | falsch neu |
|---|---|---|---|---|

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| basel | 24 | 0 | 0 |
| region_ne | 11 | 1 | 11 |
| bern | 10 | 0 | 0 |
| region | 10 | 2 | 10 |

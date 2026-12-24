# Urteil AS – NICHT veröffentlichen (Code-Änderung bringt neue Topologie-Zeile)

Topologie offen 84 (geeicht) + 20 ungeeicht; neu gegen veröffentlicht: 0 falsch, 0 neu gemessen, 0 ungeeicht, 1 Pins; behoben 21; Messfehler-Kandidaten in abgenommenen Bahnhöfen (für Claude): 7; Sperre SP: 9 (SP2 aarau, SP2 konolfingen, SP2 mob__montreux, SP2 mob__zweisimmen, SP2 region, SP2 region_mob, SP2 region_szu, SP2 szu__zurich_giesshubel, SP3 olten)

## Sperre SP (REGELN Kopf «SP»): anhalten und Daniel fragen

| Sperre | Plan | Text |
|---|---|---|
| SP2 | aarau | G0 schlechter als veröffentlicht: GT 1→2 |
| SP2 | konolfingen | G0 schlechter als veröffentlicht: GT 0→1 |
| SP2 | mob__montreux | G0 schlechter als veröffentlicht: GP 2→3 |
| SP2 | mob__zweisimmen | G0 schlechter als veröffentlicht: GG 1→3, GP 0→1, GT 0→1 |
| SP2 | region | G0 schlechter als veröffentlicht: GG 12→13 |
| SP2 | region_mob | G0 schlechter als veröffentlicht: GG 2→3, GP 3→4 |
| SP2 | region_szu | G0 schlechter als veröffentlicht: GG 3→4, GP 0→1 |
| SP2 | szu__zurich_giesshubel | G0 schlechter als veröffentlicht: GG 4→6, GP 0→1, GT 0→1 |
| SP3 | olten | Handlinien gezeichnet 97→98 |


## Behoben gegen veröffentlicht: 21

- region HT7 (2617.6, -477.6) Linie der Region (540) kreuzt einem Bahnhofsgleis ohne OSM-Kreuzung
- region HT7 (2623.4, -467.5) Linie der Region (540) kreuzt einem Bahnhofsgleis ohne OSM-Kreuzung
- aarau GS (3131.8, 410.0) Kreuzung ohne OSM-Grund (IDs): Way 289118753 × 377871836 – Verbindung in OSM an Knoten 3804685632, nicht hier
- bern GS (1781.3, 302.0) Kreuzung ohne OSM-Grund (IDs): Way 65596814 × 49138781 – Verbindung in OSM an Knoten 794609638, nicht hier
- bern GS (1709.3, 427.0) Kreuzung ohne OSM-Grund (IDs): Way 65596814 × 64778516 – Verbindung in OSM an Knoten 794609856, nicht hier
- konolfingen GS (361.1, 320.0) Kreuzung ohne OSM-Grund (IDs): Way 156704997 × 33390862 – kein gemeinsamer Knoten, gleiche Ebene
- konolfingen GS (395.9, 296.0) Kreuzung ohne OSM-Grund (IDs): Way 739598378 × 33390862 – kein gemeinsamer Knoten, gleiche Ebene
- olten GS (1696.9, 207.0) Kreuzung ohne OSM-Grund (IDs): Way 10057037/48647165/48647246/50062969/1332412902/1332412905/1525494919 × 1005
- region_szu GS (553.3, 65.5) Kreuzung ohne OSM-Grund (IDs): Way 110676802 × 110676807 – kein gemeinsamer Knoten, gleiche Ebene (zurich_gies
- szu__zurich_giesshubel GS (373.5, 174.0) Kreuzung ohne OSM-Grund (IDs): Way 110676802 × 110676807 – kein gemeinsamer Knoten, gleiche Ebene
- szu__zurich_giesshubel GS (365.5, 160.0) Kreuzung ohne OSM-Grund (IDs): Way 110676807 × 302540038 – kein gemeinsamer Knoten, gleiche Ebene
- bern HT4 (530.2, 278.9) Abzweig zur falschen Seite an Weiche 794139624: Way 65599831 liegt im Plan auf der anderen Seite als in OSM
- region_mob Pin (107.7, -2249.0) Hinweis Daniel wvrp: Zweisimmen: kreuzt das Gleis wirklich, oder biegt es an der DKW falsch ab?
- region_mob Pin (98.4, -2214.8) Hinweis Daniel b3j5: Zweisimmen: DKW (OSM 1135425225) nicht als DKW
- region_szu Pin (573.9, -17.5) Hinweis Daniel qdtv: Giesshübel: viele Überlappungen
- szu__zurich_giesshubel Pin (1333, 157.6) Hinweis Daniel 8pv2: Giesshübel: schneidet durch
- szu__zurich_giesshubel Pin (381.0, 187.1) Hinweis Daniel cq8y: Giesshübel: Chaos bei den Depotgleisen
- konolfingen Pin (390.2, 331.2) Hinweis Daniel 3d6h: Konolfingen: Abstellgleise über Streckengleise (53/54 in OSM darüber)
- konolfingen Pin (396.0, 283.0) Hinweis Daniel e006: Konolfingen: Überschneidung, links davon ein Knubbel (Eichung T0b, GS)
- mob__zweisimmen Pin (386.0, 230.0) Hinweis Daniel e068: Zweisimmen: Durchschneidung, schon lange gemeldet (Eichung T0b, HT2)
- region Pin (2599.3, -519.7) Hinweis Daniel 64hb: Aarau West: Linie 540 (unteres Gleis Schönenwerd–Aarau) geht im Tunnel unter den Eppenber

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
| cornaux | 2026-10-15 | 1 | region_ne 1 | 0 |
| rothrist | 2026-10-29 | 3 | rothrist 1, region 2 | 0 |
| thun | 2026-10-15 | 2 | thun 2 | 0 |

## Pläne

| Plan | offen (geeicht) | ungeeicht | falsch neu |
|---|---|---|---|
| basel | 23 | 1 | 0 |
| region | 17 | 2 | 0 |
| bern | 13 | 3 | 0 |
| region_mob | 7 | 1 | 0 |
| olten | 5 | 0 | 0 |
| solothurn | 5 | 0 | 0 |
| szu__zurich_giesshubel | 3 | 0 | 0 |
| thun | 2 | 0 | 0 |
| region_ne | 2 | 6 | 0 |
| aarau | 2 | 2 | 0 |
| region_vereina | 1 | 1 | 0 |
| rothrist | 1 | 3 | 0 |
| mob__montreux | 1 | 0 | 0 |
| region_szu | 1 | 0 | 0 |
| konolfingen | 1 | 0 | 0 |
| zofingen | 0 | 1 | 0 |

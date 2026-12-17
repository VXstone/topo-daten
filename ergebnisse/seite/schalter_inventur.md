# Schalter-Inventur (V2a)

Schalter ohne Regel: 19 · nur-hier-Schalter: 62 (mit Ausnahmezeile 0) · Parameter je Ort: 43 · Handlinien (Quelle): 147 · Override-Schlüssel: 374

## Schalter ohne Regel

- `axis_snap`
- `buendel_ausrichten`
- `ein_versatz`
- `einspur_gerade`
- `fenster_verzweigungen`
- `halt_ohne_schlaufe`
- `perron_fortsetzung`
- `perron_min_m`
- `perron_min_px`
- `perron_nummer`
- `pfeile_connector`
- `pfeile_reihenfolge`
- `pfeile_verbinden`
- `port_am_gleisende`
- `port_bogen`
- `r28f`
- `r36b`
- `spurgruppe_seite`
- `u_abgang`

## Schalter nur hier an/aus

| Plan | Schalter | hier | Standard | Art | Ausnahmezeile |
|--|--|--|--|--|--|
| aarburg_oftringen@olten | `axis_snap` | False | True | Standard an, hier aus | – |
| daniken@olten | `axis_snap` | False | True | Standard an, hier aus | – |
| kerzers@ne | `axis_snap` | False | True | Standard an, hier aus | – |
| kerzers@ne/regional_kerzers | `axis_snap` | False | True | Standard an, hier aus | – |
| kerzers@olten/reg | `axis_snap` | False | True | Standard an, hier aus | – |
| murten@ne | `axis_snap` | False | True | Standard an, hier aus | – |
| murten@olten/reg | `axis_snap` | False | True | Standard an, hier aus | – |
| olten_hammer@olten | `axis_snap` | False | True | Standard an, hier aus | – |
| rothrist@olten | `axis_snap` | False | True | Standard an, hier aus | – |
| zofingen@olten | `axis_snap` | False | True | Standard an, hier aus | – |
| linien_region (MOB, Vereina, SZU) | `dkw_auto` | True | False | nur Linien-Regionen an | – |
| linien_region (MOB, Vereina, SZU) | `doppelspur_wechsel` | True | False | nur Linien-Regionen an | – |
| neuchatel_vauseyon@repo | `fahrwege` | True | False | Standard aus, hier an | – |
| linien_region (MOB, Vereina, SZU) | `fenster_streckenende` | True | False | nur Linien-Regionen an | – |
| linien_region (MOB, Vereina, SZU) | `gleis_mindestlaenge` | True | False | nur Linien-Regionen an | – |
| linien_region (MOB, Vereina, SZU) | `hauptgleis_funktion` | True | False | nur Linien-Regionen an | – |
| linien_region (MOB, Vereina, SZU) | `kreuzung_schnitt` | True | False | nur Linien-Regionen an | – |
| linien_region (MOB, Vereina, SZU) | `linien_region` | True | None | nur Linien-Regionen an | – |
| linien_region (MOB, Vereina, SZU) | `perron_abschnitt` | True | False | nur Linien-Regionen an | – |
| linien_region (MOB, Vereina, SZU) | `perron_frei` | True | False | nur Linien-Regionen an | – |
| neuchatel@ne | `perron_nur_gerade` | True | False | Standard aus, hier an | – |
| neuchatel@repo | `perron_nur_gerade` | True | False | Standard aus, hier an | – |
| linien_region (MOB, Vereina, SZU) | `perron_teile` | True | False | nur Linien-Regionen an | – |
| linien_region (MOB, Vereina, SZU) | `pfeil_aussen` | True | False | nur Linien-Regionen an | – |
| olten@olten | `r28b` | False | True | Standard an, hier aus | – |
| kerzers@ne | `r28d` | True | False | Standard aus, hier an | – |
| kerzers@ne/regional_kerzers | `r28d` | True | False | Standard aus, hier an | – |
| kerzers@olten/reg | `r28d` | True | False | Standard aus, hier an | – |
| tecknau@olten | `r28d` | True | False | Standard aus, hier an | – |
| linien_region (MOB, Vereina, SZU) | `r28e` | True | False | nur Linien-Regionen an | – |
| linien_region (MOB, Vereina, SZU) | `r28f` | True | False | nur Linien-Regionen an | – |
| olten_hammer@olten | `r34n` | True | False | Standard aus, hier an | – |
| tecknau@olten | `r34n` | True | False | Standard aus, hier an | – |
| olten@olten | `r34p` | False | True | Standard an, hier aus | – |
| olten@olten | `r35` | False | True | Standard an, hier aus | – |
| linien_region (MOB, Vereina, SZU) | `r36b` | True | False | nur Linien-Regionen an | – |
| neuchatel@ne | `r38m` | True | False | Standard aus, hier an | – |
| neuchatel@repo | `r38m` | True | False | Standard aus, hier an | – |
| neuchatel@ne | `r40` | True | False | Standard aus, hier an | – |
| neuchatel@repo | `r40` | True | False | Standard aus, hier an | – |
| neuchatel@ne | `r43` | True | False | Standard aus, hier an | – |
| neuchatel@repo | `r43` | True | False | Standard aus, hier an | – |
| olten@olten | `r43` | True | False | Standard aus, hier an | – |
| rothrist@olten | `r43` | True | False | Standard aus, hier an | – |
| onnens_bonvillars@ne | `r44` | True | False | Standard aus, hier an | – |
| rothrist@olten | `r44v` | False | True | Standard an, hier aus | – |
| thun@olten/reg | `r44v` | False | True | Standard an, hier aus | – |
| neuchatel@ne | `r48` | True | False | Standard aus, hier an | – |
| neuchatel@repo | `r48` | True | False | Standard aus, hier an | – |
| olten_ost@olten | `r48` | True | False | Standard aus, hier an | – |
| olten_ost@olten/olten_ost | `r48` | True | False | Standard aus, hier an | – |
| onnens_bonvillars@ne | `r48` | True | False | Standard aus, hier an | – |
| rothrist@olten | `r48` | True | False | Standard aus, hier an | – |
| zofingen@olten | `r48` | True | False | Standard aus, hier an | – |
| linien_region (MOB, Vereina, SZU) | `r49` | True | False | nur Linien-Regionen an | – |
| neuchatel@ne | `r49` | True | False | Standard aus, hier an | – |
| neuchatel@repo | `r49` | True | False | Standard aus, hier an | – |
| linien_region (MOB, Vereina, SZU) | `randzone` | True | False | nur Linien-Regionen an | – |
| linien_region (MOB, Vereina, SZU) | `schiebebuehne` | True | False | nur Linien-Regionen an | – |
| olten@olten | `snap_main_only` | True | False | Standard aus, hier an | – |
| linien_region (MOB, Vereina, SZU) | `spurgruppe_seite` | True | False | nur Linien-Regionen an | – |
| region_mob | `u_abgang` | True | False | Standard aus, hier an | – |

## Handlinien und Override-Schlüssel je Plan

| Plan | Handlinien | Schlüssel |
|--|--|--|
| olten@olten | 59 | 28 |
| neuchatel@repo | 11 | 21 |
| neuchatel@ne | 10 | 19 |
| kerzers@ne/regional_kerzers | 2 | 19 |
| kerzers@ne | 2 | 18 |
| kerzers@olten/reg | 2 | 18 |
| thun@olten/reg | 6 | 15 |
| rothrist@olten | 0 | 14 |
| zofingen@olten | 0 | 14 |
| tecknau@olten | 0 | 10 |
| ins@ne | 1 | 9 |
| ins@olten/reg | 1 | 9 |
| le_landeron@ne | 2 | 8 |
| marin_epagnier@ne | 0 | 7 |
| muntschemier@ne | 3 | 7 |
| chambrelien@ne | 8 | 6 |
| corcelles_peseux@ne | 1 | 6 |
| galmiz@ne | 1 | 6 |
| olten_hammer@olten | 0 | 6 |
| olten_ost@olten/olten_ost | 3 | 6 |
| olten_ost@olten | 3 | 6 |
| auvernier@ne | 1 | 5 |
| onnens_bonvillars@ne | 3 | 5 |
| serrieres@ne | 0 | 5 |
| sugiez@ne | 0 | 5 |
| avenches@ne | 0 | 4 |
| boudry@ne | 0 | 4 |
| colombier@ne | 3 | 4 |
| muntelier_lowenberg@ne | 2 | 4 |
| murten@ne | 1 | 4 |
| aarburg_oftringen@olten | 1 | 4 |
| hagendorf@olten | 0 | 4 |
| murten@olten/reg | 1 | 4 |
| wangen_bei_olten@olten | 6 | 4 |
| neuchatel_vauseyon@repo | 0 | 3 |
| cornaux@ne | 1 | 3 |
| saint_blaise_cff@ne | 2 | 3 |
| aarau@olten | 0 | 3 |
| daniken@olten | 0 | 3 |
| bern@repo | 0 | 2 |
| solothurn@repo | 0 | 2 |
| bern_brunnen_westside@ne | 0 | 2 |
| ligerz@ne | 1 | 2 |
| saint_blaise_lac@ne | 0 | 2 |
| travers@ne | 3 | 2 |
| twann@ne | 2 | 2 |
| schonenwerd@olten | 0 | 2 |
| zurich_selnau@szu | 0 | 1 |
| bevaix@ne | 0 | 1 |
| bole@ne | 5 | 1 |
| champ_du_moulin@ne | 0 | 1 |
| concise@ne | 0 | 1 |
| courtepin@ne | 0 | 1 |
| couvet@ne | 0 | 1 |
| cressier_fr@ne | 0 | 1 |
| cressier@ne | 0 | 1 |
| domdidier@ne | 0 | 1 |
| dompierre@ne | 0 | 1 |
| faoug@ne | 0 | 1 |
| fraschels@ne | 0 | 1 |
| gampelen@ne | 0 | 1 |
| gorgier_saint_aubin@ne | 0 | 1 |
| grandson@ne | 0 | 1 |
| gummenen@ne | 0 | 1 |
| kallnach@ne | 0 | 1 |
| kerzers_papiliorama@ne | 0 | 1 |
| la_neuveville@ne | 0 | 1 |
| la_presta_mines_d_asphalte@ne | 0 | 1 |
| les_deurres@ne | 0 | 1 |
| les_geneveys_sur_coffrane@ne | 0 | 1 |
| les_hauts_geneveys@ne | 0 | 1 |
| motiers@ne | 0 | 1 |
| munchenwiler_courgevaux@ne | 0 | 1 |
| noiraigue@ne | 0 | 1 |
| pensier@ne | 0 | 1 |
| riedbach@ne | 0 | 1 |
| rosshausern@ne | 0 | 1 |
| tuscherz@ne | 0 | 1 |
| zihlbruecke@ne | 0 | 1 |
| dulliken@olten | 0 | 1 |
| laufelfingen@olten | 0 | 1 |
| safenwil@olten | 0 | 1 |
| basel@repo | 0 | 0 |
| konolfingen@repo | 0 | 0 |
| zihlbrucke@ne | 0 | 0 |

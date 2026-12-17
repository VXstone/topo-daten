# Hauptgleis-Topologie HT (REGELN 0.1 / Kopf «HT») – Plan aus Code gegen OSM, nur Hauptgleise

24 Pläne mit Netzmodell; Basis: spurplan/hauptgleis_basis.json [plaene]. Ziel ist 0 in jedem Plan; neue Befunde (Zunahme gegen Basis) machen den Workflow rot.

| Plan | HT1 | HT2 | HT3 | HT4 | HT5 | HT6 | HT7 | Summe |
|---|---|---|---|---|---|---|---|---|
| olten | 10 | 21 | 5 | 4 | 165 | · | · | 205 |
| basel | **7** (Basis 0) | **13** (Basis 0) | **5** (Basis 0) | **2** (Basis 0) | **168** (Basis 0) | · | · | 195 |
| bern | **5** (Basis 0) | **10** (Basis 0) | · | **1** (Basis 0) | **92** (Basis 0) | · | · | 108 |
| aarau | 3 | 4 | · | 1 | 9 | · | · | 17 |
| solothurn | 2 | 1 | · | · | 14 | · | · | 17 |
| rothrist | 1 ↓2 | 1 ↓4 | · | · | 5 | · | · | 7 |
| konolfingen | · | 2 | · | · | 3 ↓6 | · | · | 5 |
| mob__chamby | 1 | 1 | · | 1 | 1 | · | · | 4 |
| szu__zurich_giesshubel | · | 2 | · | · | 2 | · | · | 4 |
| vereina__klosters_platz | 3 | · | · | · | 1 | · | · | 4 |
| mob__zweisimmen | · | 3 | · | · | · | · | · | 3 |
| vereina__sagliains | 1 | 1 | · | · | 1 | · | · | 3 |
| ins | · | · | · | · | **2** (Basis 0) | · | · | 2 |
| mob__montbovon | 2 | · | · | · | · | · | · | 2 |
| region | · | · | · | · | · | 0 ↓5 | 2 ↓10 | 2 |
| mob__montreux | · | 1 | · | · | · | · | · | 1 |
| zofingen | 1 | · | · | · | 0 ↓2 | · | · | 1 |
| murten | · | · | · | · | · | · | · | 0 |
| neuchatel | · | · | · | · | · | · | · | 0 |
| olten_hammer | · | · | · | · | · | · | · | 0 |
| region_mob | · | · | · | · | · | · | · | 0 |
| region_ne | · | · | · | · | · | · | 0 ↓1 | 0 |
| region_szu | · | · | · | · | · | · | · | 0 |
| region_vereina | · | · | · | · | · | 0 ↓1 | · | 0 |

Regeln: HT1 = OSM-Weiche am Hauptgleis ohne Abzweig im Plan; HT2 = Abzweig am Hauptgleis im Plan ohne OSM-Weiche; HT3 = Gleis an der falschen Weiche (Hauptgleis); HT4 = Abzweig zur falschen Seite; HT5 = Fahrweg im Plan ≠ OSM; HT6 = Regionalplan: Linie kommt nicht an (Abgang ohne Fortsetzung/Pfeil, loses Linienende); HT7 = Regionalplan: Kreuzung ohne OSM-Grund

## NEUE Befunde

- **basel** HT1: 0 → 7
  - 1422.5/232.4: OSM-Weiche 1900449557 ohne Abzweig im Plan
  - 1478.4/533.6: OSM-Weiche 1900275908 ohne Abzweig im Plan
  - 1330.6/328.4: OSM-Weiche 299145983 ohne Abzweig im Plan
  - 625.2/250.3: OSM-Weiche 299590170 ohne Abzweig im Plan
  - 331.4/605.6: OSM-Weiche 1390731825 ohne Abzweig im Plan
  - 625.3/581.6: OSM-Weiche 10836697403 ohne Abzweig im Plan
  - 1162.4/581.6: OSM-Weiche 298822550 ohne Abzweig im Plan
- **basel** HT2: 0 → 13
  - 1307.5/370.5: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 776.8/424.4: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 889.4/232.4: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 775.6/370.9: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 756.9/370.9: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 725.4/500.7: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1344.5/401.8: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 1737.2/238.2: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 808.5/369.4: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 1754.8/280.4: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1782.4/280.4: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1768.6/256.4: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 454.2/505.9: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
- **basel** HT3: 0 → 5
  - 847.8/304.4: Gleis (Way 27290878) im Plan an Knoten 1506798114 angebunden, in OSM nicht
  - 1644.3/232.4: Gleis (Way 102333997) im Plan an Knoten 299179741 angebunden, in OSM nicht
  - 1616.6/184.4: Gleis (Way 102333997) im Plan an Knoten 1900275958 angebunden, in OSM nicht
  - 1782.5/232.4: Gleis (Way 102315425) im Plan an Knoten 1900400004 angebunden, in OSM nicht
  - 548.6/370.9: Gleis (Way 27290871) im Plan an Knoten 299590162 angebunden, in OSM nicht
- **basel** HT4: 0 → 2
  - 677.3/500.7: Weiche 1506798023: Äste (Ways 137354593, 1537790492) im Plan auf der anderen Seite als in OSM
  - 464.2/500.7: Weiche 299590172: Äste (Ways 180850413, 1537790492) im Plan auf der anderen Seite als in OSM
- **basel** HT5: 0 → 168
  - 1893.2/439.1: Fahrweg Abgang 230 Delémont (1390742496) ↔ Abgang 500 Sissach (11911106198) im Plan, nicht in OSM
  - 1944.6/431.0: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gl. B65 im Plan, nicht in OSM
  - 1890.9/443.0: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gl. B66 im Plan, nicht in OSM
  - 1952.8/431.0: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1898.0/467.0: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1893.2/427.1: Fahrweg Abgang 230 Delémont (265582333) ↔ Abgang 500 Sissach (11911106198) im Plan, nicht in OSM
  - 1944.6/419.0: Fahrweg Abgang 230 Delémont (265582333) ↔ Gl. B65 im Plan, nicht in OSM
  - 1890.9/431.0: Fahrweg Abgang 230 Delémont (265582333) ↔ Gl. B66 im Plan, nicht in OSM
  - 1952.8/419.0: Fahrweg Abgang 230 Delémont (265582333) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1898.0/455.0: Fahrweg Abgang 230 Delémont (265582333) ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1736.0/276.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Abgang 500 Sissach (1900469889) im Plan, nicht in OSM
  - 1731.5/308.4: Fahrweg Abgang 500 Sissach (11911106198) ↔ Abgang 511 Pratteln (1181242007) im Plan, nicht in OSM
  - 1777.6/387.2: Fahrweg Abgang 500 Sissach (11911106198) ↔ Abgang 511 Pratteln (6417965065) im Plan, nicht in OSM
  - 1862.1/439.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 521 im Plan, nicht in OSM
  - 1853.9/427.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 621 im Plan, nicht in OSM
  - 1775.4/391.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 65 im Plan, nicht in OSM
  - 1782.6/240.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. B65 im Plan, nicht in OSM
  - 1736.0/276.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. B78 im Plan, nicht in OSM
  - 1729.2/312.3: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. L74 im Plan, nicht in OSM
  - 1775.4/391.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. L75 im Plan, nicht in OSM
  - 1729.2/312.3: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. L84 im Plan, nicht in OSM
  - 1775.4/391.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. L85 im Plan, nicht in OSM
  - 1790.8/240.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1736.0/276.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1787.5/268.4: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. B65 im Plan, nicht in OSM
  - 1733.8/280.4: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. B66 im Plan, nicht in OSM
  - 1795.6/268.4: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1740.9/304.4: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1782.9/300.3: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gl. B65 im Plan, nicht in OSM
  - 1729.2/312.3: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gl. B66 im Plan, nicht in OSM
  - 1791.1/300.3: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1736.3/336.3: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1829.1/379.1: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gl. B65 im Plan, nicht in OSM
  - 1775.4/391.1: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gl. B66 im Plan, nicht in OSM
  - 1837.2/379.1: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1782.5/415.1: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 965.9/395.0: Fahrweg Gl. 18 ↔ Gleisende 299523968 im Plan, nicht in OSM
  - 980.5/383.0: Fahrweg Gl. 18 ↔ Gleisende 299590078 im Plan, nicht in OSM
  - 1921.7/431.0: Fahrweg Gl. 521 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1867.0/467.0: Fahrweg Gl. 521 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1079.2/232.4: Fahrweg Gl. 6 ↔ Gleisende 299146084 im Plan, nicht in OSM
  - 1079.4/220.4: Fahrweg Gl. 6 ↔ Gleisende 299177281 im Plan, nicht in OSM
  - 1080.5/208.4: Fahrweg Gl. 6 ↔ Gleisende 299177283 im Plan, nicht in OSM
  - 1023.6/256.4: Fahrweg Gl. 6 ↔ Gleisende 299177290 im Plan, nicht in OSM
  - 1913.5/419.0: Fahrweg Gl. 621 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1858.7/455.0: Fahrweg Gl. 621 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1835.0/383.0: Fahrweg Gl. 65 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1461.2/359.0: Fahrweg Gl. 65 ↔ Gleisende 299146084 im Plan, nicht in OSM
  - 1461.4/347.0: Fahrweg Gl. 65 ↔ Gleisende 299177281 im Plan, nicht in OSM
  - 1462.5/335.0: Fahrweg Gl. 65 ↔ Gleisende 299177283 im Plan, nicht in OSM
  - 1405.6/383.0: Fahrweg Gl. 65 ↔ Gleisende 299177290 im Plan, nicht in OSM
  - 1780.2/419.0: Fahrweg Gl. 65 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1108.4/244.4: Fahrweg Gl. 7 ↔ Gleisende 299146084 im Plan, nicht in OSM
  - 1108.6/232.4: Fahrweg Gl. 7 ↔ Gleisende 299177281 im Plan, nicht in OSM
  - 1109.7/220.4: Fahrweg Gl. 7 ↔ Gleisende 299177283 im Plan, nicht in OSM
  - 1052.8/268.4: Fahrweg Gl. 7 ↔ Gleisende 299177290 im Plan, nicht in OSM
  - 1108.4/256.4: Fahrweg Gl. 8 ↔ Gleisende 299146084 im Plan, nicht in OSM
  - 1108.6/244.4: Fahrweg Gl. 8 ↔ Gleisende 299177281 im Plan, nicht in OSM
  - 1109.7/232.4: Fahrweg Gl. 8 ↔ Gleisende 299177283 im Plan, nicht in OSM
  - 1052.8/280.4: Fahrweg Gl. 8 ↔ Gleisende 299177290 im Plan, nicht in OSM
  - 1085.0/268.4: Fahrweg Gl. 9 ↔ Gleisende 299146084 im Plan, nicht in OSM
  - 1085.1/256.4: Fahrweg Gl. 9 ↔ Gleisende 299177281 im Plan, nicht in OSM
  - 1086.2/244.4: Fahrweg Gl. 9 ↔ Gleisende 299177283 im Plan, nicht in OSM
  - 1029.3/292.4: Fahrweg Gl. 9 ↔ Gleisende 299177290 im Plan, nicht in OSM
  - 1787.5/268.4: Fahrweg Gl. B65 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1788.6/244.4: Fahrweg Gl. B66 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1733.8/280.4: Fahrweg Gl. B66 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1795.7/268.4: Fahrweg Gl. B78 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1740.9/304.4: Fahrweg Gl. B78 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1788.8/304.2: Fahrweg Gl. L74 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1734.1/340.2: Fahrweg Gl. L74 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1835.0/383.0: Fahrweg Gl. L75 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1780.2/419.0: Fahrweg Gl. L75 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1788.8/304.2: Fahrweg Gl. L84 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1734.1/340.2: Fahrweg Gl. L84 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1835.0/383.0: Fahrweg Gl. L85 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1780.2/419.0: Fahrweg Gl. L85 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1795.7/268.4: Fahrweg Gleisende 1900400004 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1631.3/419.0: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1937.4/581.6: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gl. 65 in OSM, fehlt im Plan
  - 1523.4/419.0: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1631.3/407.0: Fahrweg Abgang 230 Delémont (265582333) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1937.4/569.6: Fahrweg Abgang 230 Delémont (265582333) ↔ Gl. 65 in OSM, fehlt im Plan
  - 1523.4/407.0: Fahrweg Abgang 230 Delémont (265582333) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 980.5/427.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Abgang 510 Basel St. Johann (1390731806) in OSM, fehlt im Plan
  - 980.5/415.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Abgang 510 Basel St. Johann (42389999) in OSM, fehlt im Plan
  - 1399.1/312.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 10 in OSM, fehlt im Plan
  - 1380.6/324.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 11 in OSM, fehlt im Plan
  - 1380.6/336.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 12 in OSM, fehlt im Plan
  - 1372.6/360.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 14 in OSM, fehlt im Plan
  - 1372.6/372.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 15 in OSM, fehlt im Plan
  - 1393.4/391.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 16 in OSM, fehlt im Plan
  - 1469.3/228.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1361.4/228.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1303.0/391.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gleisende 287360074 in OSM, fehlt im Plan
  - 1303.0/372.5: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gleisende 287360126 in OSM, fehlt im Plan
  - 1474.1/256.4: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1366.2/256.4: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 648.4/491.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 10 in OSM, fehlt im Plan
  - 630.0/503.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 11 in OSM, fehlt im Plan
  - 630.0/515.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 12 in OSM, fehlt im Plan
  - 622.0/539.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 14 in OSM, fehlt im Plan
  - 585.3/383.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 33 in OSM, fehlt im Plan
  - 583.5/371.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 35 in OSM, fehlt im Plan
  - 642.7/443.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 6 in OSM, fehlt im Plan
  - 671.9/455.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 7 in OSM, fehlt im Plan
  - 671.9/467.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 8 in OSM, fehlt im Plan
  - 648.4/479.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 9 in OSM, fehlt im Plan
  - 1032.0/419.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. B65 in OSM, fehlt im Plan
  - 978.3/431.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. B66 in OSM, fehlt im Plan
  - 1040.1/419.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 599.2/383.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gleisende 299590075 in OSM, fehlt im Plan
  - 985.4/455.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 593.2/371.0: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gleisende 9282606997 in OSM, fehlt im Plan
  - 648.4/479.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 10 in OSM, fehlt im Plan
  - 630.0/491.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 11 in OSM, fehlt im Plan
  - 630.0/503.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 12 in OSM, fehlt im Plan
  - 622.0/527.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 14 in OSM, fehlt im Plan
  - 642.7/431.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 6 in OSM, fehlt im Plan
  - 671.9/443.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 7 in OSM, fehlt im Plan
  - 671.9/455.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 8 in OSM, fehlt im Plan
  - 648.4/467.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 9 in OSM, fehlt im Plan
  - 1032.0/407.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. B65 in OSM, fehlt im Plan
  - 978.3/419.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. B66 in OSM, fehlt im Plan
  - 1040.1/407.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 985.4/443.0: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1469.6/288.3: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1361.7/288.3: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1515.7/367.1: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1407.8/367.1: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1458.7/304.4: Fahrweg Gl. 10 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1404.0/340.4: Fahrweg Gl. 10 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1440.2/316.4: Fahrweg Gl. 11 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1385.5/352.4: Fahrweg Gl. 11 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1440.2/328.4: Fahrweg Gl. 12 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1385.5/364.4: Fahrweg Gl. 12 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1432.2/352.4: Fahrweg Gl. 14 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1377.5/388.4: Fahrweg Gl. 14 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1432.2/364.4: Fahrweg Gl. 15 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1377.5/400.4: Fahrweg Gl. 15 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1453.0/383.0: Fahrweg Gl. 16 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1398.2/419.0: Fahrweg Gl. 16 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1368.1/443.0: Fahrweg Gl. 18 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1372.7/455.0: Fahrweg Gl. 19 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1157.5/148.4: Fahrweg Gl. 2 ↔ Gleisende 299177283 in OSM, fehlt im Plan
  - 1528.9/220.4: Fahrweg Gl. 4 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1474.2/256.4: Fahrweg Gl. 4 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1492.3/419.0: Fahrweg Gl. 521 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1484.1/407.0: Fahrweg Gl. 621 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1412.8/220.4: Fahrweg Gl. B65 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1354.4/383.0: Fahrweg Gl. B65 ↔ Gleisende 287360074 in OSM, fehlt im Plan
  - 1354.5/364.4: Fahrweg Gl. B65 ↔ Gleisende 287360126 in OSM, fehlt im Plan
  - 1359.2/232.4: Fahrweg Gl. B66 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1300.8/395.0: Fahrweg Gl. B66 ↔ Gleisende 287360074 in OSM, fehlt im Plan
  - 1300.8/376.4: Fahrweg Gl. B66 ↔ Gleisende 287360126 in OSM, fehlt im Plan
  - 1366.2/256.4: Fahrweg Gl. B78 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1451.7/443.0: Fahrweg Gl. G28 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1228.6/629.6: Fahrweg Gl. L49 ↔ Gleisende 11821830246 in OSM, fehlt im Plan
  - 1359.4/292.2: Fahrweg Gl. L74 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1405.6/371.0: Fahrweg Gl. L75 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1359.4/292.2: Fahrweg Gl. L84 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1405.6/371.0: Fahrweg Gl. L85 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1421.0/220.4: Fahrweg Gleisende 12303088143 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1366.2/256.4: Fahrweg Gleisende 12303088143 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1362.6/383.0: Fahrweg Gleisende 1900400004 ↔ Gleisende 287360074 in OSM, fehlt im Plan
  - 1362.7/364.4: Fahrweg Gleisende 1900400004 ↔ Gleisende 287360126 in OSM, fehlt im Plan
  - 1307.8/419.0: Fahrweg Gleisende 287360074 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1307.9/400.4: Fahrweg Gleisende 287360126 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
- **bern** HT1: 0 → 5
  - 1037.9/570.8: OSM-Weiche 794609741 ohne Abzweig im Plan
  - 607.1/570.8: OSM-Weiche 794139824 ohne Abzweig im Plan
  - 643.3/134.0: OSM-Weiche 794139644 ohne Abzweig im Plan
  - 1177.7/450.8: OSM-Weiche 794609850 ohne Abzweig im Plan
  - 1379.3/426.8: OSM-Weiche 794609722 ohne Abzweig im Plan
- **bern** HT2: 0 → 10
  - 982.5/167.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 846.6/522.8: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 1346.9/291.2: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1528.4/344.1: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1480.7/426.8: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 839.5/357.4: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 827.1/378.8: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 951.7/546.8: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 250.5/86.0: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 609.8/114.9: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
- **bern** HT4: 0 → 1
  - 1177.7/450.8: Weiche 794609850: Äste (Ways 64778462, 65596808) im Plan auf der anderen Seite als in OSM
- **bern** HT5: 0 → 92
  - 335.4/335.0: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 49 im Plan, nicht in OSM
  - 1526.7/328.4: Fahrweg Abgang 450 Langenthal (622292650) ↔ Gl. 240 im Plan, nicht in OSM
  - 271.3/200.6: Fahrweg Gl. 199 ↔ Gleisende 793916324 im Plan, nicht in OSM
  - 1228.4/115.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Abgang 450 Langenthal (254385461) in OSM, fehlt im Plan
  - 1228.4/79.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Abgang 450 Langenthal (487156005) in OSM, fehlt im Plan
  - 1228.4/103.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Abgang 450 Langenthal (622292650) in OSM, fehlt im Plan
  - 1228.4/91.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Abgang 450 Langenthal (622292652) in OSM, fehlt im Plan
  - 655.5/103.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 10 in OSM, fehlt im Plan
  - 655.5/79.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 12 in OSM, fehlt im Plan
  - 697.3/55.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 13 in OSM, fehlt im Plan
  - 1089.8/103.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 130 in OSM, fehlt im Plan
  - 1096.8/115.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 140 in OSM, fehlt im Plan
  - 1030.3/79.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 150 in OSM, fehlt im Plan
  - 1053.5/91.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 160 in OSM, fehlt im Plan
  - 924.7/146.4: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 260 in OSM, fehlt im Plan
  - 404.8/43.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 299 in OSM, fehlt im Plan
  - 1166.4/103.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 300 in OSM, fehlt im Plan
  - 613.4/67.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 33 in OSM, fehlt im Plan
  - 867.7/79.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 350 in OSM, fehlt im Plan
  - 878.8/146.4: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 360 in OSM, fehlt im Plan
  - 1166.4/115.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 400 in OSM, fehlt im Plan
  - 1166.4/79.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 500 in OSM, fehlt im Plan
  - 1166.4/91.8: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. 600 in OSM, fehlt im Plan
  - 980.2/214.2: Fahrweg Abgang 220 Gümmenen (708528178) ↔ Gl. C30 in OSM, fehlt im Plan
  - 1217.5/121.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Abgang 450 Langenthal (254385461) in OSM, fehlt im Plan
  - 1217.5/85.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Abgang 450 Langenthal (487156005) in OSM, fehlt im Plan
  - 1217.5/109.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Abgang 450 Langenthal (622292650) in OSM, fehlt im Plan
  - 1217.5/97.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Abgang 450 Langenthal (622292652) in OSM, fehlt im Plan
  - 644.6/109.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 10 in OSM, fehlt im Plan
  - 644.6/85.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 12 in OSM, fehlt im Plan
  - 686.4/61.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 13 in OSM, fehlt im Plan
  - 1079.0/109.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 130 in OSM, fehlt im Plan
  - 1086.0/121.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 140 in OSM, fehlt im Plan
  - 1019.4/85.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 150 in OSM, fehlt im Plan
  - 1042.6/97.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 160 in OSM, fehlt im Plan
  - 396.1/61.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 199 in OSM, fehlt im Plan
  - 913.8/151.6: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 260 in OSM, fehlt im Plan
  - 1155.5/109.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 300 in OSM, fehlt im Plan
  - 602.5/73.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 33 in OSM, fehlt im Plan
  - 856.8/85.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 350 in OSM, fehlt im Plan
  - 867.9/151.6: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 360 in OSM, fehlt im Plan
  - 1155.6/121.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 400 in OSM, fehlt im Plan
  - 1155.6/85.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 500 in OSM, fehlt im Plan
  - 1155.6/97.0: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. 600 in OSM, fehlt im Plan
  - 969.3/219.4: Fahrweg Abgang 220 Gümmenen (708528189) ↔ Gl. C30 in OSM, fehlt im Plan
  - 479.3/438.8: Fahrweg Abgang 250 Düdingen (708527227) ↔ Gl. 5 in OSM, fehlt im Plan
  - 437.0/474.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 1 in OSM, fehlt im Plan
  - 437.0/462.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 2 in OSM, fehlt im Plan
  - 468.7/450.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 3 in OSM, fehlt im Plan
  - 468.7/438.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 4 in OSM, fehlt im Plan
  - 596.9/462.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 402 in OSM, fehlt im Plan
  - 574.9/414.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 405 in OSM, fehlt im Plan
  - 621.9/414.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 425 in OSM, fehlt im Plan
  - 479.3/426.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 5 in OSM, fehlt im Plan
  - 479.3/402.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 6 in OSM, fehlt im Plan
  - 471.3/390.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 7 in OSM, fehlt im Plan
  - 471.3/378.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 8 in OSM, fehlt im Plan
  - 268.1/390.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 823 in OSM, fehlt im Plan
  - 301.8/378.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 828 in OSM, fehlt im Plan
  - 1054.3/170.0: Fahrweg Abgang 450 Langenthal (254385461) ↔ Gl. 199 in OSM, fehlt im Plan
  - 1052.1/158.0: Fahrweg Abgang 450 Langenthal (254385461) ↔ Gl. 299 in OSM, fehlt im Plan
  - 1092.7/260.6: Fahrweg Abgang 450 Langenthal (254385461) ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 1054.3/134.0: Fahrweg Abgang 450 Langenthal (487156005) ↔ Gl. 199 in OSM, fehlt im Plan
  - 1052.1/122.0: Fahrweg Abgang 450 Langenthal (487156005) ↔ Gl. 299 in OSM, fehlt im Plan
  - 1092.7/224.6: Fahrweg Abgang 450 Langenthal (487156005) ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 1054.3/158.0: Fahrweg Abgang 450 Langenthal (622292650) ↔ Gl. 199 in OSM, fehlt im Plan
  - 1052.1/146.0: Fahrweg Abgang 450 Langenthal (622292650) ↔ Gl. 299 in OSM, fehlt im Plan
  - 1092.7/248.6: Fahrweg Abgang 450 Langenthal (622292650) ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 1054.3/146.0: Fahrweg Abgang 450 Langenthal (622292652) ↔ Gl. 199 in OSM, fehlt im Plan
  - 1052.1/134.0: Fahrweg Abgang 450 Langenthal (622292652) ↔ Gl. 299 in OSM, fehlt im Plan
  - 1092.7/236.6: Fahrweg Abgang 450 Langenthal (622292652) ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 479.3/450.8: Fahrweg Abgang Lyss (721019952) ↔ Gl. 5 in OSM, fehlt im Plan
  - 954.2/248.6: Fahrweg Gl. 130 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 961.2/260.6: Fahrweg Gl. 140 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 894.6/224.6: Fahrweg Gl. 150 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 917.8/236.6: Fahrweg Gl. 160 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 816.8/359.0: Fahrweg Gl. 230 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 743.7/371.0: Fahrweg Gl. 240 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 789.1/291.2: Fahrweg Gl. 260 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 1030.8/248.6: Fahrweg Gl. 300 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 754.6/359.0: Fahrweg Gl. 330 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 731.8/371.0: Fahrweg Gl. 340 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 732.0/224.6: Fahrweg Gl. 350 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 743.1/291.2: Fahrweg Gl. 360 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 1030.8/260.6: Fahrweg Gl. 400 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 719.9/359.0: Fahrweg Gl. 430 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 376.0/291.2: Fahrweg Gl. 49 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 1030.8/224.6: Fahrweg Gl. 500 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 1030.8/236.6: Fahrweg Gl. 600 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 519.9/291.2: Fahrweg Gl. 9 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 844.5/359.0: Fahrweg Gl. C30 ↔ Gleisende 793916324 in OSM, fehlt im Plan
  - 870.1/316.4: Fahrweg Gl. C30 ↔ Gleisende 794139624 in OSM, fehlt im Plan
- **ins** HT5: 0 → 2
  - 1016.8/206.0: Fahrweg Abgang 220 Bern (1242293762) ↔ Gl. 45 im Plan, nicht in OSM
  - 853.5/209.9: Fahrweg Abgang 256 Murten (444590867) ↔ Gl. 45 in OSM, fehlt im Plan

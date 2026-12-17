# Hauptgleis-Topologie HT (REGELN 0.1 / Kopf «HT») – Plan aus Code gegen OSM, nur Hauptgleise

24 Pläne mit Netzmodell; Basis: spurplan/hauptgleis_basis.json [plaene]. Ziel ist 0 in jedem Plan; neue Befunde (Zunahme gegen Basis) machen den Workflow rot.

| Plan | HT1 | HT2 | HT3 | HT4 | HT5 | HT6 | HT7 | Summe |
|---|---|---|---|---|---|---|---|---|
| olten | 10 | 21 | 5 | 4 | 165 | · | · | 205 |
| basel | **6** (Basis 0) | **19** (Basis 0) | **4** (Basis 0) | **2** (Basis 0) | **167** (Basis 0) | · | · | 198 |
| bern | **5** (Basis 0) | **10** (Basis 0) | · | **1** (Basis 0) | **79** (Basis 0) | · | · | 95 |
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

- **basel** HT1: 0 → 6
  - 1420.2/206.0: OSM-Weiche 1900449557 ohne Abzweig im Plan
  - 1476.1/507.2: OSM-Weiche 1900275908 ohne Abzweig im Plan
  - 1328.3/302.0: OSM-Weiche 299145983 ohne Abzweig im Plan
  - 625.7/208.1: OSM-Weiche 299590170 ohne Abzweig im Plan
  - 331.4/579.2: OSM-Weiche 1390731825 ohne Abzweig im Plan
  - 1160.0/555.2: OSM-Weiche 298822550 ohne Abzweig im Plan
- **basel** HT2: 0 → 19
  - 795.8/398.7: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 817.2/278.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1305.2/344.1: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 881.5/374.0: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 883.3/206.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 907.1/206.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 790.7/366.5: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 721.0/475.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 869.4/230.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 893.2/230.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 500.3/475.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 853.9/254.0: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 1342.2/375.4: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 1734.9/211.8: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
  - 879.4/254.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1752.4/254.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1780.1/254.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 1766.2/230.0: Gleise kreuzen sich (4 Richtungen), in OSM keine Weiche/Kreuzung
  - 756.2/460.3: Gleise berühren sich (3 Richtungen), in OSM keine Weiche/Kreuzung
- **basel** HT3: 0 → 4
  - 1642.0/206.0: Gleis (Way 102333997) im Plan an Knoten 299179741 angebunden, in OSM nicht
  - 1614.3/158.0: Gleis (Way 102333997) im Plan an Knoten 1900275958 angebunden, in OSM nicht
  - 1780.1/206.0: Gleis (Way 102315425) im Plan an Knoten 1900400004 angebunden, in OSM nicht
  - 507.3/460.3: Gleis (Way 27290871) im Plan an Knoten 299590162 angebunden, in OSM nicht
- **basel** HT4: 0 → 2
  - 628.1/475.0: Weiche 1506798023: Äste (Ways 137354593, 1537790492) im Plan auf der anderen Seite als in OSM
  - 463.8/475.0: Weiche 299590172: Äste (Ways 180850413, 1537790492) im Plan auf der anderen Seite als in OSM
- **basel** HT5: 0 → 167
  - 1890.9/412.7: Fahrweg Abgang 230 Delémont (1390742496) ↔ Abgang 500 Sissach (11911106198) im Plan, nicht in OSM
  - 1895.7/440.6: Fahrweg Abgang 230 Delémont (1390742496) ↔ Abgang 500 Sissach (1900469889) im Plan, nicht in OSM
  - 1942.3/404.6: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gl. B65 im Plan, nicht in OSM
  - 1888.6/416.6: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gl. B66 im Plan, nicht in OSM
  - 1950.5/404.6: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1890.9/400.7: Fahrweg Abgang 230 Delémont (265582333) ↔ Abgang 500 Sissach (11911106198) im Plan, nicht in OSM
  - 1895.7/428.6: Fahrweg Abgang 230 Delémont (265582333) ↔ Abgang 500 Sissach (1900469889) im Plan, nicht in OSM
  - 1942.3/392.6: Fahrweg Abgang 230 Delémont (265582333) ↔ Gl. B65 im Plan, nicht in OSM
  - 1888.6/404.6: Fahrweg Abgang 230 Delémont (265582333) ↔ Gl. B66 im Plan, nicht in OSM
  - 1950.5/392.6: Fahrweg Abgang 230 Delémont (265582333) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1733.7/250.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Abgang 500 Sissach (1900469889) im Plan, nicht in OSM
  - 1729.1/282.0: Fahrweg Abgang 500 Sissach (11911106198) ↔ Abgang 511 Pratteln (1181242007) im Plan, nicht in OSM
  - 1775.3/360.8: Fahrweg Abgang 500 Sissach (11911106198) ↔ Abgang 511 Pratteln (6417965065) im Plan, nicht in OSM
  - 1859.8/412.7: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 521 im Plan, nicht in OSM
  - 1851.5/400.7: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 621 im Plan, nicht in OSM
  - 1773.1/364.7: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 65 im Plan, nicht in OSM
  - 1780.3/214.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. B65 im Plan, nicht in OSM
  - 1733.7/250.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. B78 im Plan, nicht in OSM
  - 1726.9/285.9: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. L74 im Plan, nicht in OSM
  - 1773.1/364.7: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. L75 im Plan, nicht in OSM
  - 1726.9/285.9: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. L84 im Plan, nicht in OSM
  - 1773.1/364.7: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. L85 im Plan, nicht in OSM
  - 1788.5/214.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1733.7/250.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1734.0/309.9: Fahrweg Abgang 500 Sissach (1900469889) ↔ Abgang 511 Pratteln (1181242007) im Plan, nicht in OSM
  - 1780.2/388.7: Fahrweg Abgang 500 Sissach (1900469889) ↔ Abgang 511 Pratteln (6417965065) im Plan, nicht in OSM
  - 1864.6/440.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 521 im Plan, nicht in OSM
  - 1856.4/428.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 621 im Plan, nicht in OSM
  - 1777.9/392.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 65 im Plan, nicht in OSM
  - 1785.2/242.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. B65 im Plan, nicht in OSM
  - 1731.5/254.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. B66 im Plan, nicht in OSM
  - 1731.7/313.8: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. L74 im Plan, nicht in OSM
  - 1777.9/392.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. L75 im Plan, nicht in OSM
  - 1731.7/313.8: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. L84 im Plan, nicht in OSM
  - 1777.9/392.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. L85 im Plan, nicht in OSM
  - 1793.3/242.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1738.5/278.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1780.6/273.9: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gl. B65 im Plan, nicht in OSM
  - 1726.9/285.9: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gl. B66 im Plan, nicht in OSM
  - 1788.8/273.9: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1826.8/352.7: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gl. B65 im Plan, nicht in OSM
  - 1773.1/364.7: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gl. B66 im Plan, nicht in OSM
  - 1834.9/352.7: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 961.6/368.6: Fahrweg Gl. 18 ↔ Gleisende 299523968 im Plan, nicht in OSM
  - 980.8/356.6: Fahrweg Gl. 18 ↔ Gleisende 299590078 im Plan, nicht in OSM
  - 1919.4/404.6: Fahrweg Gl. 521 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1077.2/206.0: Fahrweg Gl. 6 ↔ Gleisende 299146084 im Plan, nicht in OSM
  - 1077.3/194.0: Fahrweg Gl. 6 ↔ Gleisende 299177281 im Plan, nicht in OSM
  - 1078.0/182.0: Fahrweg Gl. 6 ↔ Gleisende 299177283 im Plan, nicht in OSM
  - 1017.6/230.0: Fahrweg Gl. 6 ↔ Gleisende 299177290 im Plan, nicht in OSM
  - 1911.2/392.6: Fahrweg Gl. 621 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1832.7/356.6: Fahrweg Gl. 65 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1459.3/332.6: Fahrweg Gl. 65 ↔ Gleisende 299146084 im Plan, nicht in OSM
  - 1459.4/320.6: Fahrweg Gl. 65 ↔ Gleisende 299177281 im Plan, nicht in OSM
  - 1460.1/308.6: Fahrweg Gl. 65 ↔ Gleisende 299177283 im Plan, nicht in OSM
  - 1399.8/356.6: Fahrweg Gl. 65 ↔ Gleisende 299177290 im Plan, nicht in OSM
  - 1106.2/218.0: Fahrweg Gl. 7 ↔ Gleisende 299146084 im Plan, nicht in OSM
  - 1106.3/206.0: Fahrweg Gl. 7 ↔ Gleisende 299177281 im Plan, nicht in OSM
  - 1107.0/194.0: Fahrweg Gl. 7 ↔ Gleisende 299177283 im Plan, nicht in OSM
  - 1046.7/242.0: Fahrweg Gl. 7 ↔ Gleisende 299177290 im Plan, nicht in OSM
  - 1106.2/230.0: Fahrweg Gl. 8 ↔ Gleisende 299146084 im Plan, nicht in OSM
  - 1106.3/218.0: Fahrweg Gl. 8 ↔ Gleisende 299177281 im Plan, nicht in OSM
  - 1107.0/206.0: Fahrweg Gl. 8 ↔ Gleisende 299177283 im Plan, nicht in OSM
  - 1046.7/254.0: Fahrweg Gl. 8 ↔ Gleisende 299177290 im Plan, nicht in OSM
  - 1083.5/242.0: Fahrweg Gl. 9 ↔ Gleisende 299146084 im Plan, nicht in OSM
  - 1083.7/230.0: Fahrweg Gl. 9 ↔ Gleisende 299177281 im Plan, nicht in OSM
  - 1084.3/218.0: Fahrweg Gl. 9 ↔ Gleisende 299177283 im Plan, nicht in OSM
  - 1024.0/266.0: Fahrweg Gl. 9 ↔ Gleisende 299177290 im Plan, nicht in OSM
  - 1785.2/242.0: Fahrweg Gl. B65 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1786.2/218.0: Fahrweg Gl. B66 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1731.5/254.0: Fahrweg Gl. B66 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1793.3/242.0: Fahrweg Gl. B78 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1738.5/278.0: Fahrweg Gl. B78 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1786.5/277.8: Fahrweg Gl. L74 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1832.7/356.6: Fahrweg Gl. L75 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1786.5/277.8: Fahrweg Gl. L84 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1832.7/356.6: Fahrweg Gl. L85 ↔ Gleisende 1900400004 im Plan, nicht in OSM
  - 1793.3/242.0: Fahrweg Gleisende 1900400004 ↔ Gleisende 6417967603 im Plan, nicht in OSM
  - 1628.8/392.6: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1935.1/555.2: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gl. 65 in OSM, fehlt im Plan
  - 1517.6/392.6: Fahrweg Abgang 230 Delémont (1390742496) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1628.8/380.6: Fahrweg Abgang 230 Delémont (265582333) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1935.1/543.2: Fahrweg Abgang 230 Delémont (265582333) ↔ Gl. 65 in OSM, fehlt im Plan
  - 1517.6/380.6: Fahrweg Abgang 230 Delémont (265582333) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 979.3/400.7: Fahrweg Abgang 500 Sissach (11911106198) ↔ Abgang 510 Basel St. Johann (1390731806) in OSM, fehlt im Plan
  - 979.3/388.7: Fahrweg Abgang 500 Sissach (11911106198) ↔ Abgang 510 Basel St. Johann (42389999) in OSM, fehlt im Plan
  - 1397.3/286.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 10 in OSM, fehlt im Plan
  - 1377.1/298.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 11 in OSM, fehlt im Plan
  - 1377.1/310.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 12 in OSM, fehlt im Plan
  - 1369.0/334.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 14 in OSM, fehlt im Plan
  - 1369.0/346.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 15 in OSM, fehlt im Plan
  - 1391.0/364.7: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 16 in OSM, fehlt im Plan
  - 1466.8/202.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1355.6/202.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1301.7/364.7: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gleisende 287360074 in OSM, fehlt im Plan
  - 1301.7/346.1: Fahrweg Abgang 500 Sissach (11911106198) ↔ Gleisende 287360126 in OSM, fehlt im Plan
  - 984.2/428.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Abgang 510 Basel St. Johann (1390731806) in OSM, fehlt im Plan
  - 984.2/416.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Abgang 510 Basel St. Johann (42389999) in OSM, fehlt im Plan
  - 1402.2/314.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 10 in OSM, fehlt im Plan
  - 1381.9/326.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 11 in OSM, fehlt im Plan
  - 1381.9/338.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 12 in OSM, fehlt im Plan
  - 1373.9/362.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 14 in OSM, fehlt im Plan
  - 1373.9/374.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 15 in OSM, fehlt im Plan
  - 1395.8/392.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 16 in OSM, fehlt im Plan
  - 1367.3/416.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 18 in OSM, fehlt im Plan
  - 1372.3/428.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 19 in OSM, fehlt im Plan
  - 1471.7/230.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1449.3/416.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gl. G28 in OSM, fehlt im Plan
  - 1360.4/230.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1306.5/392.6: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gleisende 287360074 in OSM, fehlt im Plan
  - 1306.5/374.0: Fahrweg Abgang 500 Sissach (1900469889) ↔ Gleisende 287360126 in OSM, fehlt im Plan
  - 647.8/464.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 10 in OSM, fehlt im Plan
  - 627.6/476.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 11 in OSM, fehlt im Plan
  - 627.6/488.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 12 in OSM, fehlt im Plan
  - 619.5/512.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 14 in OSM, fehlt im Plan
  - 580.6/356.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 33 in OSM, fehlt im Plan
  - 578.9/344.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 35 in OSM, fehlt im Plan
  - 641.5/416.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 6 in OSM, fehlt im Plan
  - 670.5/428.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 7 in OSM, fehlt im Plan
  - 670.5/440.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 8 in OSM, fehlt im Plan
  - 647.8/452.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. 9 in OSM, fehlt im Plan
  - 1030.8/392.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. B65 in OSM, fehlt im Plan
  - 977.1/404.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gl. B66 in OSM, fehlt im Plan
  - 1039.0/392.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 599.5/356.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gleisende 299590075 in OSM, fehlt im Plan
  - 591.3/344.6: Fahrweg Abgang 510 Basel St. Johann (1390731806) ↔ Gleisende 9282606997 in OSM, fehlt im Plan
  - 647.8/452.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 10 in OSM, fehlt im Plan
  - 627.6/464.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 11 in OSM, fehlt im Plan
  - 627.6/476.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 12 in OSM, fehlt im Plan
  - 619.5/500.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 14 in OSM, fehlt im Plan
  - 641.5/404.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 6 in OSM, fehlt im Plan
  - 670.5/416.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 7 in OSM, fehlt im Plan
  - 670.5/428.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 8 in OSM, fehlt im Plan
  - 647.8/440.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. 9 in OSM, fehlt im Plan
  - 1030.8/380.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. B65 in OSM, fehlt im Plan
  - 977.1/392.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gl. B66 in OSM, fehlt im Plan
  - 1039.0/380.6: Fahrweg Abgang 510 Basel St. Johann (42389999) ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1467.1/261.9: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1355.9/261.9: Fahrweg Abgang 511 Pratteln (1181242007) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1513.3/340.7: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gl. 4 in OSM, fehlt im Plan
  - 1402.0/340.7: Fahrweg Abgang 511 Pratteln (6417965065) ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1456.9/278.0: Fahrweg Gl. 10 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1436.7/290.0: Fahrweg Gl. 11 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1436.7/302.0: Fahrweg Gl. 12 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1428.7/326.0: Fahrweg Gl. 14 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1428.7/338.0: Fahrweg Gl. 15 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1450.6/356.6: Fahrweg Gl. 16 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1155.5/122.0: Fahrweg Gl. 2 ↔ Gleisende 299177283 in OSM, fehlt im Plan
  - 1526.4/194.0: Fahrweg Gl. 4 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1471.7/230.0: Fahrweg Gl. 4 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1486.5/392.6: Fahrweg Gl. 521 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1478.2/380.6: Fahrweg Gl. 621 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1407.0/194.0: Fahrweg Gl. B65 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1353.2/356.6: Fahrweg Gl. B65 ↔ Gleisende 287360074 in OSM, fehlt im Plan
  - 1353.2/338.0: Fahrweg Gl. B65 ↔ Gleisende 287360126 in OSM, fehlt im Plan
  - 1353.3/206.0: Fahrweg Gl. B66 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1299.5/368.6: Fahrweg Gl. B66 ↔ Gleisende 287360074 in OSM, fehlt im Plan
  - 1299.5/350.0: Fahrweg Gl. B66 ↔ Gleisende 287360126 in OSM, fehlt im Plan
  - 1360.4/230.0: Fahrweg Gl. B78 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1353.6/265.8: Fahrweg Gl. L74 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1399.8/344.6: Fahrweg Gl. L75 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1353.6/265.8: Fahrweg Gl. L84 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1399.8/344.6: Fahrweg Gl. L85 ↔ Gleisende 12303088143 in OSM, fehlt im Plan
  - 1415.2/194.0: Fahrweg Gleisende 12303088143 ↔ Gleisende 1900400004 in OSM, fehlt im Plan
  - 1360.4/230.0: Fahrweg Gleisende 12303088143 ↔ Gleisende 6417967603 in OSM, fehlt im Plan
  - 1361.3/356.6: Fahrweg Gleisende 1900400004 ↔ Gleisende 287360074 in OSM, fehlt im Plan
  - 1361.3/338.0: Fahrweg Gleisende 1900400004 ↔ Gleisende 287360126 in OSM, fehlt im Plan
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
- **bern** HT5: 0 → 79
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
  - 479.3/426.8: Fahrweg Abgang 250 Düdingen (733561804) ↔ Gl. 5 in OSM, fehlt im Plan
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

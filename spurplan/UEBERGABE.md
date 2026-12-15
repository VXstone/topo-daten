# Übergabe Spurpläne – Stand 6.12.2026 abends

Gelesen wird **Abschnitt 0, Abschnitt 2 und der eigene Schritt in Abschnitt 5** – sonst nichts. Was wo liegt: `README.md` (Repo-Wurzel).
Regeln: nur `REGELN.md`. Offene Schritte: `schritte.json` (Daniel bestätigt). Frühere Fassung dieser Datei und die Archive:
`git show 3531393:spurplan/UEBERGABE.md` (dort `UEBERGABE_ARCHIV_*` für Override-Anlässe, verworfene Ansätze, Montreux-Westende usw. –
nur gezielt mit `git grep` lesen).

Nachträge: am Ende eines Schritts **höchstens 10 Zeilen** in Abschnitt 6, Schritt in Abschnitt 5 und `schritte.json` nachführen.
Abschnitt 6 hält nur die letzten ~5 Nachträge; Älteres wird gelöscht (steht in Git).

## 0. Arbeitsweise (gilt in jedem Schritt)
- **Einstieg (Daniel kopiert):** «Weiter mit UEBERGABE.md – Schritt X, mit Artefakt und Repo schreibend» = Freigabe für: Repo mit
  Schreibrecht + push auf main, Feedback-Datenbank lesen/schreiben (Antworten, prio, Pins), Seite veröffentlichen, wenn das Urteil
  «veröffentlichbar» sagt. Die Werkzeug-Freigaben der App kommen trotzdem als Klicks – darum **in den ersten Minuten** auslösen:
  (1) `add_repo` VXstone/topo-daten (access push) und `git clone --depth 1`; (2) Feedback-DB lesen (`db_query` Sammlung `feedback`
  `status == offen`, `abnahme`); (3) früh eine erste Schreibfreigabe der DB holen. Veröffentlichen erst am Ende – Daniel sagen, wann.
- **Berichten wie Daniel schaut:** zuerst, was er im Regionalplan der Seite sieht (Vorher/Nachher-Ausschnitt der Stelle), Technik nur
  auf Nachfrage. Angenommenes als «angenommen, nicht geprüft» benennen. Hinweise **prio zuerst** (REGELN 0.10). Seit 6.12.: oben im
  Bericht die Kennzahlen der Overrides (T0, `schritte.json`). **Am Ende jedes Berichts den Einstieg für den nächsten Chat als Code-Block.**
- **Ein Chat je Schritt**, nacheinander, nie parallel. Neue Schritte legt nur Daniel an (CLAUDE.md Punkt 7); ein Rest wird eine
  Inventurzeile oder eine Zeile in `IDEEN_REVIEW.md`. Braucht ein Schritt eine Ausnahme, einen neuen Schalter oder einen Plan ausserhalb
  seiner Liste: anhalten und fragen, bevor Code entsteht.
- **Topologie zuerst (CLAUDE.md Punkt 6):** bis die Inventur leer ist, läuft nur, was in `schritte.json` vor T0 steht.
- **Feste Runde:** offene Hinweise des Schritts holen → zuerst ein Prüffall, der den Fehler zeigt → Code für alle Pläne, bis der Fall
  besteht → `regeln_lint.py` grün → push (Workflows `pruefstand`, `plaene`, `seite`; `regionen` nach Code-Änderung **von Hand**:
  `gh workflow run regionen.yml --ref main`) → Regressionstabelle `ergebnisse/seite/regression/` lesen, **jede geänderte Zeile erklären**
  → `urteil.py` sagt «veröffentlichbar» (REGELN Kopf «AS», Sperren SP) → Differenzbilder an Daniel → Seite veröffentlichen
  (`veroeffentlicht.json` nachführen) → Hinweise beantworten → Nachtrag.
- **Sichtbar zuerst:** jeder Schritt zeigt am Ende Vorher/Nachher **aller** geänderten Stellen; ohne sichtbare Wirkung ist er nicht fertig.
  Prüfungen sind Leitplanke, nicht Ziel. Kein Code-Stand bleibt länger als einen Chat unveröffentlicht.
- **Regeln nur in `REGELN.md`** an ihrer Stelle; Nachträge verweisen auf «REGELN x.y». Neuer Schalter → Regel im selben Commit;
  Handlinien, Override-Schlüssel und Ausnahmen dürfen nur weniger werden (Sperren V2a, `sperren_basis.json`).
- **Nie abnehmen, nie «erledigt» setzen** – das macht nur Daniel. Lösungen im Code, Overrides nur für Ortswissen (Daten, die in OSM/SBB fehlen).
- **Nutzung sparen:** Feedback-Seite nie ganz öffnen (1,8 MB), DB-Abfragen filtern; Rechenläufe im Workflow; Bilder nur als Ausschnitt.

## 0a. Fundament zuerst (Daniel 25.11.2026) – gilt vor allem anderen
1. **Nach Fehlerart über alle Pläne, nicht Ort für Ort.** Reihenfolge: Kreuzungen → lose Enden → Gleis auf Gleis → Weichen-Orte →
   Fahrwege wie OSM → Parallelität/Ruhe.
2. **Messung an Daniels Auge eichen** (~20 gemeldete + 5 nicht gemeldete Stellen je Fehlerart); erst dann zählt die Zahl.
3. **Keine Basis, die Fehler schluckt:** offen ist eine Stelle, bis sie behoben oder von Daniel als Ausnahme bestätigt ist.
4. **Eine Regel = ein Codeweg** für Bahnhofplan, Stummel und Regionalstrecke; REGELN.md sagt je Regel ehrlich «überall / nur Teil / fehlt».

## 0b. Fallstricke
- «gleichwertig» in der Regression heisst nur «Zahlen gleich»: jedes geänderte Differenzbild ansehen (Zofingen/Aarburg 6.11.).
- Abnahmen jede Runde neu exportieren (`abnahmen.json`); `regression_ok.json` nur auf Daniels Aussage.
- Eine Regeländerung darf abgenommene Pläne nur mit Differenzbild und gleicher Topologie ändern (E9); abgenommene Bahnhöfe dürfen nie falsch werden.
- `merge_live.py` nur bei echten fremden Änderungen an der Live-Seite.
- Neue Ordner auf `ergebnisse` in `plaene.yml` eintragen (sonst löscht der Neuaufbau sie).
- Vor einer Änderung an einer Stelle mit Vorgeschichte: `git log -S<Override/Regel>` bzw. `git show 3531393:spurplan/UEBERGABE_ARCHIV_bis_2026-11-06.md | grep …`
- Tag-Push und GitHub-API-Schreiben sind aus der Sitzung gesperrt – nur `git push` auf Branches geht.

## 1. Wo was liegt
Siehe `README.md`. Kurz: Code `spurplan/code/`, Daten Olten/NE `spurplan/werkstatt/`, Linien-Regionen `spurplan/regionen/`, Ergebnisse
und alle Prüfberichte auf Branch `ergebnisse` (`ergebnisse/seite/`), Feedback-Seite https://claude.ai/artifact/CKejJqUWnbF6D6EXgA5Nvv,
Eichung https://claude.ai/artifact/XwgA8vup4UwBVirs18Ln3D.

## 2. Stand 7.12.2026 (Seite live v205, Code main bfee623)
- **Topologie-Inventur** (`ergebnisse/seite/topologie_inventur/inventur.md`): offen 289 – Kreuzungen 125, Gleis auf Gleis 35,
  Weichen-Orte 18, Fahrwege 36, lose Enden 75. Urteil: 277 geeicht + 3 ungeeicht (HT4, Bericht); dazu 9 Messfehler-Kandidaten
  (HT in abgenommenen Bahnhöfen, `urteil.json` «messlatte», für Claude). GG und HT1/2/3/5 kommen aus `id_topologie/` (REGELN Kopf «ID»).
- **Eichungen:** 30.11. (T0b): Kreuzungen GS 18/20, lose Enden GE 7/10 → zählen; GG alt 3/20, HT alt 6/20 → zählen nicht.
  6.12. (ID1c, auf IDs): GG-Knubbel 20/20 → zählt; Kreuzungen aus IDs 2/5. 7.12.: HT prüft die logische Verbindung (≤ 300 m fahrbar),
  abgenommene Bahnhöfe sind die Messlatte (Daniel: «wieso abgenommene Bahnhöfe nochmals begutachten») → HT1/2/3/5 zählen, HT4 Bericht.
- **Overrides** (Kennzahlen für T0): Handlinien 147, Override-Schlüssel 372, nur-hier-Schalter 62, Schalter ohne Regel 19
  (`sperren_basis.json`); je Art `overrides_liste.py`: Geometrie 177, Schalter 325, Typvorlage 125, Ortswissen 230; Achsen 69, Warps 77.
- **Sperren:** Workflow `seite` endet rot an «Sperre G0» – Altlast seit v203 (region_mob GT 0→1, region_vereina GS 1→2, Basis von
  vor der Änderung); Urteil AS sagt «veröffentlichbar». Gehört in T0 (Kreuzungen) bzw. die Basis bleibt, bis die Stellen behoben sind.
- **Pins:** 74 offen, alle bis auf 3 hängen an OSM-IDs (ID1c). Topologie-Pins sind Inventurzeilen (`topologie_hinweise.json`).

## 3. Offen bei Daniel
- **Umbau des Kerns** (Topologie/Geometrie trennen, Bewertung statt Schalter, Muster erkennen; `IDEEN_REVIEW.md` oben): Entscheid nach Pilot P0.
- Weitere offene Fragen nur auf der Karte «Fragen an Dani» (`fragen/fragen.json`); beantwortete dort löschen und in REGELN.md eintragen.

## 5. Fahrplan
Ein Schritt = ein Thema, ein Chat. Reihenfolge und Liste nur aus `schritte.json` (Daniel 4.12.: V2a, R5d, ID1c, dann T0; danach F4, L1;
6.12.: P0 zwischen ID1c und T0; 8.12.: P0T2 nach P0, vor T0; 9.12.: P1 nach P0T2, vor T0).
Erledigte Schritte stehen nicht mehr hier (Git, Nachträge). Erledigt bis 7.12.: A–R1, V1, S1/S1b, B1, S2, G0, T-SZU/1/2, HT, HT-R, K0–K0e,
V3, V4–V4g, D1, F4a, W0, T0 Teil 1/T0b, E1, ID1/ID1b/ID1c, AS, H1g, R5/R5b/R5c/R5d, V2a, P0 (8.12.), P0T2 (9.12.).

- [x] **P0 Pilot SAT-Layout** (Daniel 6.12.; erledigt 8.12., Stand in `schritte.json`; Artefakt «Pilot SAT-Layout»).
- [x] **P0T2 Pilot Test 2: Region Baden–Limmattal** (Daniel 8.12.; erledigt 9.12., Stand in `schritte.json`; Artefakt «Pilot SAT-Layout» Abschnitt «Test 2»).
- [x] **P1 Synthese: Regelwerk in den SAT-Kern** (Daniel 9.12. 19:41; erledigt 10.12.; Ziel, Fertig-Bedingung in `schritte.json`). Branch pilot-sat.
  Lesen: `pilot/README.md`, Köpfe von `pilot/sat_layout.py` und `pilot/region.py`, REGELN.md Ebenen 0–5. Vorgehen: (1) Regeltabelle
  «SAT: hart / Kosten / Zerlegung / Zeichnen / entfällt» je Regelzeile, Daniel zeigen, bevor Code entsteht. (2) Fenster: Strecke als Fixpunkt,
  Reihenfolge hart nur für Hauptgleise, Zwischengeraden/Treppen als Kosten; Zählung «Ebenenwechsel in Hauptgleisen» in `vergleich.py`.
  (3) Region: Korridor-Zerlegung (Achse zuerst), Linie > 30° = seitlicher Abgang, Gleisfolge vom Nachbarn, Bündel über Abzweige.
  (4) Alle vier Testfälle im Workflow `pilot` (seit Teil A rechnet jeder Push auf pilot-sat das Trio mit), Artefakt nachführen.
  **Stand 10.12.: Teil A (Fenster) und Teil B (Region) umgesetzt** (Nachträge unten, `pilot/README.md`). Fertig-Bedingung erfüllt ausser
  Daniels Entscheid «T0 auf dem neuen Kern» oder «T0 mit dem alten Kern» (Artefakt «Pilot SAT-Layout» v7, Abschnitt «Entscheid»).
- [–] **P2 Pilot: Perrons und gestauchte Bahnhöfe** – zurückgestellt (hold), nicht übernommen (Daniel 12.12. 21:08); Bilanz `pilot/README.md`
  auf Branch pilot-sat, Ideen in IDEEN_REVIEW «Aus dem Pilot SAT».
- [x] **SK1 Konzepttest Netzskelett + Bahnhofblöcke** (Daniel 12.12.) – erledigt 15.12.; Ergebnis Artefakt «Konzept Netzskelett», Branch
  `konzept-skelett`, Entscheid → TG1.
- [ ] **TG1 Topologie-Holung des Piloten unter den alten Kern** (Daniel 15.12. 08:46; Ziel, Fertig-Bedingung, Leitplanken in `schritte.json`).
  **Seit 15.12. Chat 1: auch das Fenster kommt aus der Topologie (REGELN 3.2), OSM-Lücken als Ortswissen (REGELN Abschnitt 6) – Reihenfolge für Chat 2 in `schritte.json` «stand».**
  **Seit 15.12. Chat 3: Teil (1) auf main, Teil (2) zurückgestellt (Weg A) – als Nächstes Teil (3) Weichenrolle/Verbindung nach OSM-Knoten (12 Stellen HT2/HT3/HT5), dann (4) HT8b.**
  Nur der Graph wird getauscht (OSM-Knoten statt Geometrie, Weichen/Gleisenden vollständig, OSM-ID je Linie, Ports/Blockachsen aus OSM);
  Zeichnen und Fenster bleiben. Zuerst an den 97 Holungs-Stellen aus SK1 (a) messen. Lesen: `pilot/README.md` (Holung), `konzept/README.md`
  (Branch konzept-skelett). Einstieg: «Weiter mit UEBERGABE.md – Schritt TG1, mit Artefakt und Repo schreibend».
- [ ] **T0 Topologie-Inventur abbauen** (Daniel 29.11.; Bedingungen 6.12. in `schritte.json`). Grundlage steht: ein Topologie-Register
  (`topologie_register.py`/`topologie_orte.py`, jede Weiche hat genau einen Ort), Inventur als Karte auf der Seite, keine Sperre durch die
  Inventur (REGELN Kopf «HT8»), Weichen-Orte HT8a/c/d 0. **Abbau nach Fehlerart** (0a.1): je Fehlerart eine Code-Regel für alle Pläne;
  dabei bekommt jeder Layout-Eintrag (Geometrie/Schalter in Overrides) die Fehlerart als Grund, Schalter mit nur 1–3 Orten werden zuerst
  gestrichen; eine Fehlerart ist erst fertig, wenn ihre Overrides gelöscht sind und die Prüfung grün bleibt. Bekannte Stellen: Aarau West
  Linie 540 unter Eppenberg (Pins 64hb/8tuh, OK1), Kriegsschlaufe Rothrist/Aarburg und Olten–Hammer 635800748 (HT8b), G0-Altlast MOB/Vereina,
  GF-Befunde (Gleissprung oder Strecken-ID falsch – IDEEN_REVIEW «Strecken-IDs nach Linie»). Fertig nur, wenn die Inventur leer oder jede
  Stelle bestätigte Ausnahme ist. Einstieg: «Weiter mit UEBERGABE.md – Schritt T0: Inventur abbauen, Fehlerart Kreuzungen, mit Artefakt
  und Repo schreibend».
- [ ] **F4 Parallel bleibt parallel überall (REGELN 2.7)** – Prüfung über die ganze Länge (Giesshübel–Selnau qzk1, Sagliains, Olten), ein
  Codeweg für Bahnhofplan, Stummel und Regionalstrecke. Nach T0.
- [ ] **L1 Achsen-Gerüst für alle Regionalpläne** (Daniel 27.11.: «keine Einzelbasteleien»). Reihenfolge im Code: (1) Topologie/HT –
  (2) Bahnhofpläne/Ports (REGELN 4.11) – (3) Achsen: durchgehende Strecken als lange Geraden, Richtung aus Geografie gerundet, Geografie nur
  Reihenfolge/Seite – (4) Drehung aus der Achse – (5) Position auf der Achse – (6) Zeichnen fährt nur Achsen nach – (7) Prüfen mit G0/HT,
  Lagesuche mit denselben Massen. Teil 1 (Schritte 3–4) liegt als Code vor (Commits a57d5c3/b9e1607, nicht veröffentlicht); ein Versuch
  Olten (L1b) ist zurückgenommen (Branch `l1b-versuch`). Ohne Teil-Einführung: alle Regionen auf einmal, kein Schalter je Region. Nach F4.

## 6. Nachträge (nur die letzten; Älteres in Git)

### 9.12.2026 ~13:00 – P0T2 Region Baden–Limmattal gerechnet, wartet auf Daniels Entscheid (Branch pilot-sat 4a4c487, main nur Doku)
- Umfang aus OSM (`pilot/region_umfang.py`, Daniel 9.12. «So rechnen»): 16 Betriebspunkte nach SBB-Kürzel, Ränder Turgi/Mägenwil/Killwangen Ost/Otelfingen, RBL aus.
- `pilot/region.py`: 10 Fenster je mit dem SAT-Kern, Anordnung CP-SAT (45°-Drehung, oktilineare Strecken, Reihenfolge nach Geografie hart ab 800 m).
- Artefakt «Pilot SAT-Layout» v3, Abschnitt «Test 2»: GS 11, GW 5, HT1 1, GF 1, sonst 0; 9 Fenster optimal, Killwangen 1 Bedingung verletzt.
- Sichtbar offen: schiefe Schrägen in gedrehten Fenstern, Doppelspur Wettingen–Killwangen getrennt (Abzweig Heitersberg teilt das Bündel), zwei Bündel mit vertauschter Gleisfolge.
- Kennzahlen Overrides unverändert (Pilot ohne Override). Inventur, Seite, Sperren unberührt.

### 9.12.2026 ~19:45 – P0T2 erledigt, P1 angelegt (Daniel 19:38/19:41)
- Daniel: Region «vielversprechend», aber viele Zwischengeraden und Ebenenwechsel, die der alte Kern mit der ruhigen Hauptachse abfängt (REGELN 0.6, 1.9, 2.15).
- Ursache im Piloten: Gewicht Reihenfolge quer zur Achse 1000 je Paar gegen Knick im Hauptgleis 30 – Hauptgleise weichen Nebengleisen aus.
- Neu P1 «Synthese» (Ziel und Fertig-Bedingung in `schritte.json`); T0 wartet auf Daniels Entscheid nach P1.

### 9.12.2026 ~23:00 – P1 Teil A (Fenster) umgesetzt (Branch pilot-sat da65537/1067139, Artefakt «Pilot SAT-Layout» v5, main nur Doku)
- Daniel 22:05: Regeltabelle ok. Im SAT-Kern für jedes Fenster: Strecke als Fixpunkt hart (REGELN 2.15/4.14), Querlinie > 30° oder über eine
  Kreuzung kein Fixpunkt, Reihenfolge hart nur Hauptgleise (0.2), Weichenseite schwach (2.1), Weichenstrasse/Zwischengeraden (1.9/2.3), Doppelspur (1.4).
  Unlösbar hart → nochmals als Kosten, Befund `strecke_verletzt`. Einzelheiten `pilot/README.md` «P1 Teil A».
- Neue Zählung «Ebenenwechsel in Hauptgleisen» (`pilot/vergleich.py`, orange Ringe auf der Seite). P0T2 → P1 (heute): Konolfingen 5 → 4 (1),
  Solothurn 8 → 1 (2), Champ-du-Moulin 0 → 0, Region 38 → 26. Topologie unverändert; GT +1 Solothurn und Region; Solothurn breiter (1828 px).
- Basis «vorher» liegt auf `ergebnisse-pilot/vorher_p0t2`. Seite: `python3 pilot/seite.py <ergebnisse-pilot> <out.html> <…/vorher_p0t2>`.
- Kennzahlen Overrides unverändert (Pilot ohne Override). Inventur, Seite, Sperren unberührt.

### 10.12.2026 ~07:15 – P1 Teil B (Region) umgesetzt (Branch pilot-sat 472aa16…ef1e9f8, Artefakt «Pilot SAT-Layout» v7, main nur Doku)
- Region nach Achsen (REGELN 4.15/1.27): Fenster in Achsrichtung im 15°-Raster (4.4/1.3), gerade Strecke auf der Achse (4.5), freier Abgang ≤ 75°
  (4.12), seitlicher Abgang (2.15), Gleisfolge vom Nachbarn hart (4.1, Topologie vor Ruhe), Seite der Achse, Reihenfolge ab 1,5 km (4.3),
  Stauchung 60 + 90·km^0,75 px (4.9/5.5), 4 Spalten Gerade vor Pfeil (1.11). Einzelheiten `pilot/README.md` «P1 Teil B».
- Region Teil A → B: GS 11 → 6, GW 5 → 1, Ebenenwechsel 26 → 23, Zwischengeraden 3 → 0, GT/HT1/GF je 1 unverändert; Trio unverändert.
- Offen: 4 GS an echten OSM-Kreuzungen (Baden Oberstadt, Killwangen 698) an falscher Stelle gezeichnet; Mellingen Strecke 13 statt 3 Stellen nur
  als Kosten gerade (Preis der Gleisfolge); Langacher–Mellingen lang; Killwangen löserabhängig (4.16 teils).
- Zwischengerade in `pilot/vergleich.py` erst ab 3 px. Basis «vorher» = `ergebnisse-pilot/vorher_teil_a`. Overrides unverändert (Pilot ohne).

### 10.12.2026 ~21:20 – P2 Teil A (Perrons) umgesetzt, wartet auf Daniel (pilot-sat d229cdc/f87d4f1, Artefakt «Pilot SAT-Layout» v11, main nur Doku)
- `pilot/perrons.py`: Perrons aus OSM (sonst SBB-Kante), Balken 80 px auf dem geraden Stück, Perronseite hart frei, Mittelperron zwischen zwei
  Gleisen, Nummern SBB > OSM (REGELN 1.17/1.18/1.20, 1.7); Einzelheiten `pilot/README.md` «P2 Teil A». Perron auf Gleis überall 0.
- Schlechter als P1 (Prüfung schlechter → Daniel fragen, CLAUDE.md 7): Konolfingen Ebenenwechsel 4 → 6, Region 19 → 25, GS 5 → 6, GT 1 → 3 (Killwangen).
- Basis «vorher» = `ergebnisse-pilot/vorher_p1`. Teil B (Stauchen) erst nach Daniels Antwort. Overrides unverändert (Pilot ohne).
- 10.12. 22:12 Daniel: Ebenenwechsel durch Perronplatz ok (REGELN 5.10); stören ihn Zwischengeraden und Längenentwicklung → Teil B (Stauchen) zielt darauf, Messlatte Zwischengeraden ≤ P1, Planlänge je Bahnhof vor/nach.

### 11.12.2026 ~00:05 – P2 Teil B (Stauchen) umgesetzt, wartet auf Daniel (pilot-sat b250aa1…3bfe6e6, Artefakt «Pilot SAT-Layout» v13, main nur Doku)
- SAT-Kern: Schrägen übereinander statt nur hintereinander, Schräge durch zwei Kreuzungen, Zwischengerade < 40 px kostet, Breite schwerer (REGELN 1.9/5.6);
  zweiter Durchgang mit Teil-A-Lösung als Startwert. Einzelheiten `pilot/README.md` «P2 Teil B».
- Region P1 → Teil B: Planlänge 5714 → 5615 px (Wettingen 1078 → 895), HT1 1 → 0, GT 1 → 0, GS 5 = 5, GQ 0 → 1. Trio: Zwischengeraden Konolfingen 2 → 1,
  Solothurn 3 → 4 (offen, Prüfung schlechter → Daniel fragen); mit Gewicht 200 Solothurn 3, aber Region schlechter (`ergebnisse-pilot/versuch_zw200`).
- Basis Teil A = `ergebnisse-pilot/vorher_p2a`; Seite: `python3 pilot/seite.py <ergebnisse-pilot> <out> <…/vorher_p1> <…/vorher_p2a>`. Overrides unverändert (Pilot ohne).
- 11.12. 15:50 Nachtrag (Daniel 15:09 «Solche Zwischengeraden lassen mich noch zögern», Wettingen): Weichenverbindung Ast–Ast und Schräge durch
  Kreuzung dürfen eine Schräge sein (REGELN 1.9; `pilot/README.md` Nachtrag 11.12.). Region Planlänge 5714 → 3200 px, Trio erfüllt P2
  (Zwischengeraden ≤ P1, kürzer). Offen: Killwangen GS 6 statt 5, GT 2 – Prüfung schlechter als P1, Daniel gefragt.

### 12.12.2026 21:25 – Pilot SAT (P0–P2) zurückgestellt (hold), nicht übernommen
- Daniel 21:08: Code noch nicht vielversprechend genug (Wettingen–Killwangen, Mägenwil, Zwischengeraden Solothurn Gl. 1/2), Sorge vor Labyrinth aus Einzelkorrekturen.
- Bilanz (was funktioniert hat / was nicht): `pilot/README.md` auf Branch `pilot-sat` (dff1cbc). Übertragbare Ideen und Daniels Konzept
  «Netzskelett + Bahnhofblöcke» (21:11/21:15): `IDEEN_REVIEW.md` «Aus dem Pilot SAT». Nächster Schritt legt Daniel an (Vorschlag: Konzepttest von Hand).
- 12.12. 21:30: Schritt **SK1** angelegt (Daniel 21:25 «Trag ein und mach einen neuen Schritt um das zu testen»), vor T0; P0/P0T2/P1 bleiben erledigt, P2 zurückgestellt.

### 12.12.2026 ~21:55 – SK1 gezeigt, wartet auf Daniels Entscheid (Branch konzept-skelett 19d9053, main nur Doku)
- Artefakt «Konzept Netzskelett» https://claude.ai/artifact/18DCn6uV7Ls6Bhr9MUZCev; Skripte und Zahlen `konzept/README.md` auf dem Branch.
- (a) 289 Inventurstellen: 97 schon im alten Graph (70 Graph, 23 Striche ohne OSM-ID, 4 Handlinien), 85 erst beim Zeichnen, 2 OSM, 105 ohne ID-Schicht (Basel/Bern/Thun).
- (b) Schnitte nach Ruhe (gestaucht ≥ 120 px, quer ≤ 60 m): Baden–Limmattal = heutige Fenster bis auf Mägenwil West; Olten 21 Blöcke (Olten + Hammer eins, Mini-Blöcke Spw).
- (c) Von Hand: S-Knicke Wettingen–Killwangen 4 → 0 mit ±45°, Konolfingen 430 Ecken 4 → 0; schräger Schnitt: Naht nur durch ruhige Stränge, gekreuzte Stränge kippen (REGELN 4.12).
- 13.12. ~20:25: Teil (c) war von Hand und hatte falsche Ports (Würenlos, Baden Oberstadt, Mellingen, Langacher, Hinweis Daniel «Bastelkurs») – zurückgezogen. Neu aus OSM (Branch konzept-skelett 947ba59, `konzept/osm_test.py`): Ports und Blockachsen aus dem Gleisgraph stimmen an diesen Stellen; schräge Abgänge bis ±45° sparen Ecken (Baden–Limmattal 19 → 14, Konolfingen 11 → 8), S-Knicke nur 4 → 3 bzw. 2 → 1 (Rest aus echten Kurven). Nähte und gleicher Haltepunkt-Abstand nicht getestet.
- 14.12. ~15:40: Nähte und gleicher Haltepunkt-Abstand im Code getestet (Branch konzept-skelett 010f42f, `konzept/naehte.py`, Artefakt Abschnitt (d)).
  Konolfingen (keine Schleife): alle 7 Abschnitte gleich, 2 kleine Nähte, nichts kippt. Baden–Limmattal (Schleife): mit Richtung wie OSM nur 5/11 gleich;
  alle gleich nur mit bis 53° verbogenen Richtungen und falscher Reihenfolge O/W. Nähte (2, keine durch Block) kippen Dättwil–Mellingen 22°, ohne Naht ähnlich.
  Ungelöst: Stränge durch fremde Bahnhöfe (Wettingen–Baden durch Baden Oberstadt). Fertig-Bedingung SK1 erfüllt bis auf Daniels Entscheid.
- 15.12. 08:46: SK1 abgeschlossen. Daniel entscheidet für Schritt **TG1** vor T0 (nur Topologie-Holung tauschen, Zeichnen unverändert);
  gleicher Haltepunkt-Abstand, Nähte, Netzskelett-Kern, Schnitte nach Ruhe auf die Reserveliste (IDEEN_REVIEW «Aus dem Pilot SAT»).

### 15.12.2026 ~10:15 – TG1 Chat 1: erster Versuch zurückgenommen, zwei Entscheide (main 8e3a55d + Protokoll, Versuch Branch tg1-versuch)
- Versuch «Gleisende-Typ aus dem Graph» allein (offenes Ende → Abgang nach der Lage): Inventur 8 weg, 13 neu; Giesshübel-Depot GP 0→8, GS 3→10
  (alte Stummel mitten in der Anlage zeigen ins Nachbargleis). Sperre AS/SP → zurückgenommen, nicht veröffentlicht (Seite bleibt v205).
- Daniel: **Fenster aus Topologie** (REGELN 3.2) und **OSM-Lücken als Ortswissen** (REGELN Abschnitt 6, R27/R27b entfallen).
- Alter Kern protokolliert jede R27/R27b-Schliessung (`TG1-LUECKE`, Dateien `tg1_luecken.jsonl` auf `ergebnisse`) – Grundlage der Liste `netz/osm_luecken.json`.
- Chat 2: Reihenfolge in `schritte.json` TG1 «stand»; Messen an den 97 Stellen aus SK1 (a) (`konzept/ergebnis/topo_vergleich.json`, Branch konzept-skelett).

### 15.12.2026 ~14:00 – TG1 Chat 2: Teil (1) erledigt (main 8f6e209), Teil (2) angehalten (Branch tg1-fenster 1900929)
- (1) OSM-Lücken als Ortswissen (REGELN 6): `netz/osm_luecken.json` 10 Lücken, Schliessung nur aus der Liste, neue = Befund **OZ** (Karte OSM-Verdacht).
  Lokal Olten/NE/MOB/Vereina/SZU byte-gleich, Gegenprobe ohne Sagliains: offen + OZ. Seite-Lauf 8f6e209: Urteil «veröffentlichbar», keine Planänderung.
- Messskript `code/tg1_messen.py` (Inventur vorher/nachher ±10 px, 97 Stellen SK1).
- (2) Fenster aus Topologie (REGELN 3.2) im alten Kern: hilft Solothurn, macht Rothrist (abgenommen) und Onnens schlechter – Stand in `schritte.json`, Bild an Daniel. Nicht auf main.
- 14:38 Daniel: Teil 2 vollständig in Chat 3 (Fenster + Gleisende-Typ zusammen, Start auf Branch tg1-fenster); main nur ohne neue Inventurzeile Rothrist/Onnens, sonst Weg A.

### 15.12.2026 ~16:15 – TG1 Chat 3: Teil (2) vollständig gerechnet, zurückgestellt (Weg A) (Branch tg1-teil2 fc2b09e, main nur Doku)
- Fenster aus Topologie (REGELN 3.2) + Gleisende-Typ aus dem Graph zusammen, alle Pläne lokal wie `regionen`+`plaene`+`seite` (Basis lokal = CI, 289 Zeilen genau).
- Inventur 289 → 297; besser Solothurn, Montbovon, Region SZU/NE/MOB (GE), schlechter u. a. **Rothrist (abgenommen) GE 0→1**, Region Olten bei Rothrist/Aarburg HT2 2→4, HT7 2→3; Onnens ohne neue Zeile.
- Daniels Vorgabe 14:38 → Weg A: nichts davon auf main; Zahlen und Bilder in `schritte.json` TG1 «stand». 97 Holungs-Stellen: weg 24, bleibt 73.
- Lokaler Nachbau der Workflows: ~19 min je Lauf (Skript im Chat, Ablauf wie `seite.yml` bis Inventur); Kennzahlen Overrides unverändert.


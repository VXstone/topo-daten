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
- [x] **TG1 Topologie-Holung des Piloten unter den alten Kern** (Daniel 15.12. 08:46; Ziel, Fertig-Bedingung, Leitplanken in `schritte.json`).
  **Seit 15.12. Chat 1: auch das Fenster kommt aus der Topologie (REGELN 3.2), OSM-Lücken als Ortswissen (REGELN Abschnitt 6) – Reihenfolge für Chat 2 in `schritte.json` «stand».**
  **Seit 16.12. Chat 4: Teil (3) auf main (ID-Schicht/Prüfung nach OSM-Knoten, Seite v206). Chat 5: Teil (2) nach seiner einen Runde zurückgestellt (IDEEN_REVIEW, Branch tg1-teil2). Chat 6: Teil (4) HT8b 8 → 4 (main 4ae1266). Chat 7: HT8b → 0 (straenge, REGELN 3.5; main 2f77d0a, Seite v208). Offen nur noch Teil (2) (zurückgestellt) – Daniel entscheidet: TG1 abschliessen und T0, oder Teil (2).**
  Nur der Graph wird getauscht (OSM-Knoten statt Geometrie, Weichen/Gleisenden vollständig, OSM-ID je Linie, Ports/Blockachsen aus OSM);
  Zeichnen und Fenster bleiben. Zuerst an den 97 Holungs-Stellen aus SK1 (a) messen. Lesen: `pilot/README.md` (Holung), `konzept/README.md`
  (Branch konzept-skelett). Einstieg: «Weiter mit UEBERGABE.md – Schritt TG1, mit Artefakt und Repo schreibend».
- [ ] **T0 Topologie-Inventur abbauen** (in Arbeit seit 17.12.; Daniel 29.11.; Bedingungen 6.12. in `schritte.json`). Grundlage steht: ein Topologie-Register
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

### 18.12.2026 ~20:15 – T0 Chat 5: MOB-Pins, Kreuzung Zweisimmen, Einmündungen (main 3877ca1 + Doku, Seite v214, Inventur 206 → 213 → 222 mit Perrons, neu 0)
- Pins ohne Inventurzeile aufgenommen: MOB 3ctb/u4i9/2hui/l2xy/nycu, dazu Aarau 72ah/v3ts, Giesshübel ji58/cq8y/595a, Vereina kru8/fuyq,
  Konolfingen gojt/wvq1; Lage der region_mob-Pins nach OSM-ID auf die Region seit v208 nachgeführt (`topologie_hinweise.json`).
- Zweisimmen GS (Station + Region): Ebene eines Knotens in einer Gleislücke aus den Nachbargleisen (REGELN 1.4); Übergang 120 → Lenk
  mündet jetzt über die DKW-Stelle statt Gl. 321 zu kreuzen (DKW-Symbol fehlt weiter: Pin b3j5/VA1). Region MOB sonst nur Blockverschiebung.
- Einmündung auf den Schnittpunkt (REGELN 1.6, `kappen.ausrichten` «Schnitt»): Bern GGk 6→3, Konolfingen GGk/GE 372/283 weg, HT unverändert.
- Montreux GS 519/260 und 445/194 nicht behoben: Fächer im Bogen, Querlage quer zur Bahnhofachse falsch (lane_guess an 2797383002 = Ebene von 97211377);
  Kreuzungsreihenfolge 97211375 × 1112528290/97211377. Braucht eine örtliche Querlage – nicht angefasst.
- Perrons (Daniel 19:30): Ursachen Klosters/Montreux NS/Uetliberg/Uitikon im Code gefunden, kein Override (IDEEN_REVIEW «Perronlage»). 21:34 Daniel: als Fehlerart «Perrons» in T0 (REGELN 1.17), 9 Pins → Inventur 222.
- 21:34 Daniel «veröffentlichen»: v214 = ergebnisse fe61eae (SP2 GQ Zweisimmen/Region MOB hingenommen).
- Lokal: Hintergrundlauf mit `&` stirbt nach dem Tool-Aufruf – lokale Läufe mit run_in_background starten; `seite_nur`-Variante (ohne lauf/region_lauf) spart 30 min.

### 19.12.2026 ~09:30 – T0 Chat 6: Kreuzungen Montreux (main 20bb4f1, Seite bleibt v214 – Sperre SP, Entscheid Daniel offen)
- Montreux GS 445/194, 519/260 und Region MOB −4197/2937 behoben, kein Override/Schalter: Seite eines weggelassenen Abzweigs gegen das
  weiterlaufende Stammgleis statt gegen die Bahnhofachse (REGELN 2.1); ID-Schicht gerader Ketten je Teilstück (REGELN Kopf «ID»);
  ein Stumpen je Ort (REGELN 1.14). Wirkt auch Basel (2 Pfeile) und Bern (4), alle 6 gegen OSM nachgerechnet = richtige Seite.
- Seite-Lauf 50462643442 (ergebnisse 3cafd4a): Inventur 222 → 214 (Kreuzungen 58 → 51), neu falsch 0, behoben 9; Sperren nur noch
  SP2 Montreux/Region MOB GP +1 (Ostpfeil Abstellgleise zielt auf Gl. 5) und SP3 Olten/Region 97→98 (nur Zählung der ID-Teilstücke,
  Zeichnung byte-gleich). Neu ungeeicht: Basel HT4 454/506 (Weiche 299590172) – ansehen.
- Strahl-Prüfung Pfeil→Stumpen (2d26253) zurückgenommen: zusammen mit «ein Stumpen je Ort» kippte die Lagesuche Region MOB (IDEEN_REVIEW «Lagesuche»).
- Daniel 18.12. 23:09 «erst beheben»: Zweisimmen HT2 behoben; GP Montreux bleibt (Strahl-Prüfung bräuchte stabile Lagesuche).
- Einmündungen GGk Aarau/Solothurn: Muster gefunden, nicht umgesetzt (IDEEN_REVIEW «Einmündung … läuft über den Knoten»). Perrons nicht begonnen.
- 23:42 Daniel «veröffentlichen, wird besser»: v215 = ergebnisse 3cafd4a. Seine Reihenfolge danach: (1) Perrons auf der richtigen Seite,
  (2) vor allem Unparallelitäten und Doppelspur Klosters (dafür Klosters Dorf in die Region Vereina aufnehmen), (3) zu gegebener Zeit
  Baden–Killwangen–Mellingen mit der Variante des Piloten zeichnen. Zweisimmen: Verbindung Meterspur–Normalspur fehlt (Inventur-Kandidat, nicht dringend).

### 20.12.2026 ~01:30 – T0 Chat 7: Perrons, Klosters Dorf, Eppenberg (main d30e7df, Seite bleibt v215 – Veröffentlichen: Daniel)
- Perrons (REGELN 1.17, kein Override/Schalter): ref zuerst, sonst örtlich je Umrisspunkt; Fläche mit Kante auf dem Rand nur einmal; Halt-Seite aus OSM (`netz_lage._halt_seite_osm`).
  Wirkung (CI e5d9dcb, ergebnisse 3e1922c): Klosters Platz «2;3» zwischen 2/3, Montreux «1» aussen, Uetliberg ohne Mittelperron, Uitikon oben; Blankenburg Doppelperron → 1;
  11 Halte Seite gewechselt (Olten: Walterswil-Striegel, Küngoldingen, Trimbach, Buckten, Rümlingen, Sommerau; MOB: La Chaudanne, Les Combes, Boden, Valmont, Sonzier) – 9 gegen OSM nachgeprüft,
  Valmont/Sonzier angenommen. Alle anderen Pläne byte-gleich. Urteil: neu falsch 0, Sperren wie v215 (SP3 Olten-Zählung, Solothurn GE).
- Klosters Dorf in Region Vereina (region.json bbox Nord 46.893; d30e7df, CI offen): Doppelspur Dorf–Platz durchgehend, Region liegt jetzt waagrecht; S2 ×2 (Abgang Landquart im Plan Klosters Dorf).
- Eppenberg (64hb/8tuh): Tunnel-Ways wurden jeder Strecke mit Enden ≤ 60 m zugeordnet → Tunnel Aarau West (650) auch auf der 540, 540-Unterquerung verlängerte den Eppenberg.
  Branch t0-tunnel-linie: nur Strecken mit der Liniennummer des Ways. Danach fehlt das (zufällige) Symbol an der Kreuzung 540 × 650; die 540-Portale stehen nach Geografie-Anteil
  auf der Doppelspur statt an der Kreuzung – Frage an Daniel (Portale an die Plan-Kreuzung legen, REGELN 2.5).
- Lokal: Region Vereina 1,5–2,5 min, SZU 1 min, MOB ~25 min; region_olten_lauf.py schreibt in die Werkstatt zurück → vor Commit `git checkout -- spurplan/werkstatt`.
- 10:22 Daniel: v216 veröffentlicht (ergebnisse f0b28ce). Eppenberg: Ziel unten nur Däniken + Wöschnau, oben ein Paar für die Unterwerfung, jedes Portal mit Gegenstück.
  main a4b23c6 (REGELN 2.5): Tunnel nach Liniennummer (ref) – 540 nur noch ihr Paar, Einzelportal Normalspur bei Vernex weg; «Bahnhofkopf im Tunnel» (< 1 km,
  Portal ≤ 500 m vor dem Bahnhof, Weichen drin) ohne Streckenportale – trifft Aarau West (gewollt) **und** MOB 121 ab Montreux (386 m, Weichen im Bahnhofteil).
  Urteil 0 falsch, SP3 wie v215. **Nicht veröffentlicht – Frage an Daniel:** ist Aarau West in Wirklichkeit ein Tunnel und der 121er ab Montreux? (beide gleich in OSM)
- 17:05 Daniel (Schönenwerd–Aarau: Tunnel nur unteres Gleis + Unterführung, «komische Strecke», loses Gleis). Ursache im Bahnhofplan Aarau:
  Regel 15 zog den Abgang 540 (302923818 + Tunnel 313264477) zusammen, die Schräge blieb als Stummel liegen, T4 sah den Tunnel nicht.
  main 078d71a/eb99d1e (REGELN 2.5): Stummel weg (nur seitliche Abgänge, Bereich frei – Sasslatsch blieb gleich), Abgang trägt die
  zusammengezogenen Ways in T4 und Regionalplan (`_ak_osm_kreuzer`, `_einm_kreuzungen`), gleicher OSM-Tunnel = ein Tunnel, Tunnel ganz im
  Bahnhofplan ohne Streckenportale; Bahnhofkopf-Regel wieder raus (Montreux 121 wieder mit Portalen, Frage an Daniel damit erledigt).
  Urteil 078d71a: 10 Topologie-Zeilen behoben (Aarau/Region GE, GGk, GS), neu 0; sichtbar sonst Basel (2 Stummel weg), Solothurn (1 Stummel weg), SZU (1 Einzelportal weg).
- 3ce40e9: Stummel-Regel nur, wo der zusammengezogene Abgang eine Unter-/Überführung hat (ohne Einschränkung: Basel HT5 168→304, Fahrwege
  Delémont↔Pratteln, die OSM nicht hat). Urteil 87e592c: neu falsch 0, behoben 13, Inventur geeicht 201→188, Sperren nur SP3 Olten/Region
  (wie v215/v216). Seite **nicht** aktualisiert (Auto-Modus: Freigabe nur für v216) – v217 = ergebnisse 87e592c, wartet auf Daniels Ok.
- 20:22 Daniel: v217 auf die Seite (ergebnisse 87e592c). Neuer Grundsatz Portale (REGELN 2.5): jeder Tunnel als Ganzes 2 Portale (Verzweigung: mehr), jedes
  dort gezeichnet, wo seine OSM-Portalstelle liegt (Strecke oder Bahnhofplan). Offen: Bahnhofpläne zeichnen Portale bisher nur an T4-Kreuzungen und Olten
  (Override) → Aarau West ohne Portale. Umsetzung: Portalstellen aus OSM (Tunnel-Way trifft Nicht-Tunnel), je Stelle genau ein Plan (Bahnhoffenster
  sonst Strecke), Olten-Override dann löschen; Prüfung «jeder Tunnel 2 Portale» in die Inventur.
- 21:06 Daniel: Reihenfolge (1) Portale + Parallelität als **ein** Schritt, (2) Olten Nord ohne Hand-Override «zeichnen» testen (59 Handlinien),
  (3) Perron-Reste. Im Schritt zwei Commits mit je eigener CI-Runde: a) Portale (REGELN 2.5 Grundsatz, Pins t4f8, a610, 8gyi, wzdm; Olten-Handportal
  weg; Prüfung «jeder Tunnel 2 Portale»), b) Parallel (Eppenberg im Bahnhofplan Aarau parallel bis Unterführung: h4tg, wzdm; Vereina/Klosters 2y7k,
  wzk4, t4f8, ofi3, kru8; Giesshübel smkw; Montreux–Vuarennes 3ctb/u4i9/2hui; Region khzp). Pins-Übersicht 20.12.: 79 offen, 35 prio.


### 21.12.2026 ~00:40 – T0 Chat 8: Portale (Teil a) fertig, Parallel (Teil b) offen (main f9f6f56, ergebnisse b01b55b, Seite v218 am 21.12. 06:28 auf Daniels Ok)
- Teil a (REGELN 2.5 «Umgesetzt 20.12.»): Bahnhofpläne zeichnen jedes OSM-Portal in ihrem Fenster (cfg `portale_osm`), melden die Knoten in ports.json «portale», netz_lage lässt sie auf der freien Strecke aus (`_portal_im_plan`); T4-Unterführungen unverändert; kurze Tunnel < 400 m nur ganz im Plan. Olten-Handportal gelöscht (Override-Schlüssel olten 28→27).
- Sichtbar: Aarau West Eppenberg-Portale an der Unterführung (wzdm), Aarau Ost Tunnel mit Portalen, Olten Basistunnel über beide Gleise an der OSM-Stelle, Tecknau/Läufelfingen im Bahnhofplan; Vereina Klosters Platz/Selfranga/Sasslatsch, MOB Glion/Toveyre/Les Cases/Jor/Château-d'Oex, SZU Selnau, NE Vauseyon. Sonst nur Portal-Elemente geändert (Olten-Region lokal geprüft).
- Neue Prüfung `portale_pruefung.py` (Workflow seite) → Inventur-Fehlerart «Portale»: 13 (PT1 9, PT3 3 = Rothrist-T4 im abgenommenen Plan, PT4 1 Bern) – ungeeicht. regel_pruefung: graue Klammern in skalierten Bahnhofplänen nicht als G3.
- Urteil b01b55b: neu falsch 0, 13 ungeeicht (Portale), Sperren SP3 olten/region wie v217 → «nicht veröffentlichbar», wartet auf Daniels Ok.
- Pins beantwortet (Status gelassen): wzdm, t4f8. Offen in Teil b: h4tg/wzdm (Aarau: 650 Ebenen 6/8 über ganze Breite, Ebene 7 am Westrand leer), 2y7k, wzk4, t4f8, ofi3, kru8, smkw, 3ctb/u4i9/2hui, khzp.
- Lokal: `/tmp`-Lauf Region Olten 2,5 min (Release-Asset per `gh api …/releases/assets/<id>` ladbar), Vereina 2 min.

### 21.12.2026 ~12:15 – T0 Chat 9: Parallel (Teil b) zum Teil (main 951c34c + f55727f, ergebnisse 3783681, Seite bleibt v218 – Veröffentlichen: Daniel)
- Aarau West (h4tg/wzdm, REGELN 1.4): Randstück der Doppelspur rückt auch ohne Mittelperron neben das Partnergleis, wenn zwischen den Gleisen nichts liegt; endet, wo OSM ≥ kompakt_paar_m auseinandergeht → 650 parallel bis nach der Unterführung, Stufe im Regionalplan weg (F11 Aarau West weg).
- Rothrist–Abzweig (khzp, REGELN 4.5): schräge Gerade (`ein_versatz`) auch bei fester Lage, bis 1 Gleisebene Versatz; Zofingen|Abgang 500 Schlaufe weg. Däniken–Aarau (100 px Stufe) bewusst nicht (dort fiel ein Eppenberg-Portal weg).
- Giesshübel 712 → Adliswil (smkw, REGELN 2.6): parallele seitliche Abgänge steigen auch ohne Kreuzung im Querabstand, Enden auf einer Querlinie (`SIDE_LPLUS`); in abgenommenen Plänen nur Aarburg-Oftringen (Schräge 451 länger, Enden jetzt quer ausgerichtet).
- Urteil 3783681: neu falsch 2 – aarau GE = dieselbe Stelle 45 px als Block verschoben (Messverschiebung); region HT2 -128/759 Spurwechsel 195005892 × 640954958 = ID-Schicht (Strecke Rothrist–Abzweig hat alle 451-Ways im unteren Gleis, vorher von der Stufe verdeckt; IDEEN «Strecken-IDs nach Linie»). Sperren SP2 Basel/SP3 Olten/Region wie v218 (Portal-Commit).
- Pins beantwortet (Status gelassen): h4tg, wzdm, khzp, smkw. Offen in Teil b: Vereina 2y7k/ofi3/kru8 (Selfranga: 910 steigt ohne Weiche zwei Ebenen, Ladegleis läuft gerade weiter), wzk4, t4f8; Montreux–Vuarennes 3ctb/u4i9/2hui (Ausfahrt mit Schlaufe, Lage MOB).
- Lokal: Aarau allein in 7 s (Kopie /tmp/region_olten, Kette schema --nowarp/warp/schema/warp/schema --hauptgleise).

### 21.12.2026 ~21:50 – T0 Chat 10: Parallel (Teil b) Vereina (main 9435d5e, ergebnisse 066af31, Seite v220 = ergebnisse 9f94f33 am 21.12. 22:10 auf Daniels Ok)
- Selfranga (2y7k/ofi3, REGELN 1.10 Randzone): Autoverladgleis rückt neben die 910 statt der 910 (Zwischenebene darf bis 15 m in die Schräge enden) – 910 gerade, Ladegleis über die Weiche.
- Selfranga Süd (REGELN 1.4 linie_fortsetzung): ref-loses Streckengleis, das aus dem Plan läuft, setzt keine Linie fort (Glion bleibt: Perrongleis ohne Planrand).
- Sagliains Nord – Sasslatsch (wzk4, REGELN 4.5 `kette_gleis`): Kettenachse am Knoten auf das Gleis der Linie, nicht Bündelmitte → 910 Klosters Platz – Sagliains Sasslatsch eine Gerade.
- Lagesuche (REGELN 4.15): Feinschliff-Runde (jeder Gewinn, Gleichstand → näher an Ausgangslage, dann 0°); sonst kippte Vereina um 60°. MOB/SZU byte-gleich (lokal), Solothurn nur Blockverschiebung.
- Urteil 066af31: neu falsch 0; SP2 region_vereina GQ 0→1 = Selfranga: Ladegleis und Autoverladgleis knicken parallel, enden auf verschiedenen Ebenen (Messung, kein gemeinsamer Knick) – Daniel fragen.
- Neue Pins 21.12. abends in die Inventur (`topologie_hinweise.json`): nj5h (MOB Kreuzungsgleis vor Tunnel), jad7 (Aarau Weiche vor Tunnel), ei96 (Aarau doppeltes Portal), ei2h (Montreux Mittelperron, wie 0pe2). rv0w (Klosters Platz Gl. 2 fett, OSM?) offen.
- Offen in Teil b: Montreux–Vuarennes 3ctb/u4i9/2hui/lj5j – U-Abgang tritt immer waagrecht aus; Idee: Winkel des letzten Stücks im Regionalplan an die Kette anpassen (wie REGELN 4.12 abgang_winkel). t4f8 (parallel aus dem Tunnel) nicht gezielt geprüft; kru8 Inventur.
- Lokal: MOB ~25 min – während eines Laufs nie Code ändern (Unterprozesse laden den neuen Stand).

### 22.12.2026 ~10:30 – T0 Chat 11: Parallel (Teil b) Montreux–Vuarennes, Sagliains (main a8f5091, ergebnisse 95cf371, Seite bleibt v220 – Veröffentlichen: Daniel)
- Montreux–Vuarennes (3ctb/u4i9/2hui/lj5j, REGELN 4.12 «U-Abgang»): dreht im Regionalplan nur bis in die Richtung von Vuarennes (150° → 105°) und liegt auf dessen Geraden; Gegenknick und Knubbel weg.
- Sagliains (t4f8, REGELN 2.7 `_mit_nebengleisen`): 910 knickt parallel zu den zwei Nebengleisen, das Portal greift über alle drei.
- CI: nur diese zwei Stellen geändert (region_mob, region_vereina), alle anderen Pläne gleich. Urteil 95cf371: neu falsch 0; SP2 region_vereina GQ 1→2 = Sagliains, Nebengleis–910 in der Station 15,6 px, in der Schräge/oben 10 px (Ebenen der beiden Bahnhofpläne verschieden) – Daniel fragen; SP3 olten/region wie v220.
- Prüfung HT7 (`hauptgleis_region`): Linie ohne Netzmodell-Abgang am Ende nimmt die Ways der ID-Schicht (sonst 120 × 121 fälschlich «ohne OSM-Kreuzung»); übrige Regionen gleich.
- Pins 3ctb/u4i9/2hui aus `topologie_hinweise.json` (Inventur 219 → 216, das sind genau diese drei). Nach dem Veröffentlichen: 5 Pins auf «behoben», `veroeffentlicht.json` → 95cf371 / v221.
- Achtung Lagesuche Vereina: Klosters 0° und 60° sind gleich ruhig; ein einziger zusätzlicher G2-Befund kippt die Region um 60° (passiert in 4e4e04f, behoben).
- Offen in Teil b: kru8 (Inventur). Lokal mit voller Schweiz-Datei (Release-Asset) = CI; `netz_lage.py` allein auf einer Kopie von /tmp/spurplan_region/<r>: MOB 4 s, Vereina 1 s.
- **Nachtrag 14:50:** v221 = 95cf371 veröffentlicht (Daniel «ja»), 5 Pins «behoben».
- Messung auf Daniels Frage «woher so viele Winkel und Abstände» (v221, ±1°): Gleise in Bahnhofplänen fast nur 0°/60°; Streckengleise auf 0/30/45/60/90° in Olten ~98 %, MOB ~94 %, Vereina ~81 %, NE nur ~50 % (Bahnhöfe dort auf krummen Drehungen: 129°, 142°, 165°, 86° …). Abstände: Hauptgleis 10,1 px, Nebengleis 5,5 px (0,55), Sagliains 15,6 = 1 + 0,55 Ebenen. Kein Entscheid; Angebot an Daniel: Drehung im Regionalplan auf 15°-Schritte (widerspricht REGELN 4.12 / Entscheid 23.11. «kein starres Winkelraster»).

### 22.12.2026 ~16:00 – T0 Chat 11, Teil 2: kru8, Portal Montreux, Test Olten Nord (Code auf main = v221)
- kru8 erledigt (Daniel selbst, 14:44): Doppelspur Klosters Platz – Klosters Dorf endet an der Weiche, aus der Inventur. Teil b damit ohne offene Pins der Liste vom 20.12. ausser neuen.
- Neu 5tzi (prio, Montreux 121 Knick beim Portal): Regel fertig (`_abgang_ohne_stummel`, zu REGELN 4.12), aber die Lagesuche MOB kippte (129 statt 105). Von main genommen, Branch `t0-portal-121` (be76374).
  Auf dem Branch auch der Versuch «Start auch von der veröffentlichten Lage» (lage_suche.py, LAGE_START): MOB bleibt stehen, Unruhe 94. **Entscheid Daniel**; danach in region_lauf.py einbauen (Lage aus dem Commit in veroeffentlicht.json) und alle drei Linien-Regionen prüfen.
- Neu 8gnb/mt62 (Montreux Gl. 5 und 4 ohne Perron): OSM-Perron 4076517440 «3;4;5» wird nur an Gl. 3 gezeichnet (REGELN 1.17, ≥ 3 Nummern); Inventur «Perrons».
- Test Olten Nord ohne `zeichnen`: nicht übernehmbar (IDEEN_REVIEW «Olten Nord ohne Handzeichnung»); es fehlt das Muster Überwerfung 540/500 und 503/531.
- Backlog: 15°-Drehung (Daniel 14:46), Klosters Dorf Gl. 1 als zweiter Ort «falsch getaggte Nebengleise».
- Der Lauf zu ea96863 schreibt kurz die gekippte MOB nach `ergebnisse`; massgebend ist erst der Seitenbau zu 319afee oder neuer.

### 22.12.2026 ~16:50 – T0 Chat 11, Teil 3: Lagesuche vom veröffentlichten Stand, Portal Montreux (main e3c1915, ergebnisse 5f851af, Seite bleibt v221 – Veröffentlichen: Daniel)
- Lagesuche startet von `veroeffentlicht.json` «lage» (REGELN 4.15, Daniel 15:33 «ja umstellen»). MOB, Vereina, SZU stehen; MOB Unruhe 94 statt 105. **Beim Veröffentlichen `lage` nachführen** (aus ergebnisse/region_<r>/lage.json «suche.drehung»; für 5f851af unverändert).
- 5tzi: Abgang ohne Stummel übernommen (REGELN 4.12). Branch `t0-portal-121` damit erledigt.
- CI: gegen v221 nur region_mob geändert, nur die Stelle am Portal. Urteil: neu falsch 0, 2 Pins = 8gnb/mt62 (Perrons, neu eingetragen), Sperre nur SP3 Olten/Region wie v221.
- Nach dem Veröffentlichen: 5tzi «behoben» v222, `veroeffentlicht.json` → 5f851af / 222. Nächster: Perron-Reste (8gnb, mt62: OSM-Perron «3;4;5» nur an Gl. 3, REGELN 1.17).
- **Nachtrag 16:40:** v222 = 5f851af veröffentlicht, 5tzi «behoben», `veroeffentlicht.json` nachgeführt («lage» unverändert). Nächster: Perron-Reste.

### 22.12.2026 ~19:45 – T0 Chat 12: Perron-Reste (main 7430a57, ergebnisse 288ef74, Seite v223 am 22.12. 18:47 auf Daniels Ok)
- REGELN 1.17 (5)–(8), kein Override/Schalter: Montreux «3;4;5» als Balken 3/4 und 4/5 (8gnb, mt62, nf2j); Chamby Mittelperron zwischen 120 und 114 (2vxh);
  Perrons nicht gezeichneter Bahnen weg (≥ 5,5 m vom nächsten Gleis: WSB Aarau mkad, Standseilbahn Glion); Standardlänge nicht über das Gleisende (Glion 1vjo; Jaman, Les Avants 8–15 px verschoben).
- Fremde Perrons werden nur beim Zeichnen ausgelassen (`PLAT_FREMD`); aus `PLAT` entfernt änderten sich Fenster und Ebenen (Aarau, Bern, Basel).
- CI = lokal: geändert nur region_mob, mob__montreux, mob__chamby, aarau, region (1 Balken); übrige Pläne gleich. Urteil: neu falsch 0, Sperre nur SP3 Olten/Region wie v222. Lagesuche unverändert.
- Alle 12 Perron-Pins aus der Inventur (217 → 205); 7 davon waren seit v216 behoben. Inventur «Perrons» leer, Fehlerart aber **nicht fertig** (T0-Bedingung):
  25 Bahnhöfe tragen noch Perron-Overrides (`platforms`, `platforms_plus`, `perrons_px`, `perron_einheitlich`, `nummern_px`) – nächster Schritt: ohne sie rechnen, löschen, wo der Plan gleich bleibt.
- Veröffentlicht und nachgeführt: 8gnb, mt62, nf2j, 2vxh, mkad, dax4, zep8, 1vjo «behoben» v223, `veroeffentlicht.json` → 288ef74 / 223 («lage» unverändert).
- Weitere Perron-Pins ohne Inventurzeile: s0io (Klosters Dorf: Gl. 1 dünn, Nummer nicht am Perron), t24i (Ringlikon Gl. 2 ohne Nummer), nmq2 (Nummer über/unter Perron), 9fyz/w2gv (Perronlänge), es9y (Nummern braun).

### 22.12.2026 ~20:00 – T0 Chat 13: Perron-Overrides, s0io, t24i (Code 9fa62f9, v224)
- 25 Orte ohne Hand-Perrons gerechnet. **Gelöscht (8, Plan gleich):** Galmiz, Muntelier-Löwenberg, Müntschemier, Boudry, Le Landeron, Serrières, Sugiez (Typvorlage zeichnet sie ohnehin), Olten Hammer (0,3 px). Override-Schlüssel mit den fünf unten 25 weniger (`sperren_basis.json`).
- **Auch gelöscht (5, Daniel 22.12. 20:08 «Löschen, Lage aus OSM»):** Dulliken, Tecknau, Wangen, Däniken, Zofingen – gleiche Gleise und Nummern, Perron wandert längs an die OSM-Lage.
- **Bleiben (12):** Olten, Thun, Ins, Auvernier, Chambrelien, Colombier, Corcelles-Peseux, Cornaux, Marin-Epagnier (Perrons oder Nummern fehlen im Werkstatt-Ausschnitt), HB SZU (Perron fehlt in OSM), Kerzers (Kreuzungsbahnhof ändert die Gleislage der Region NE), Neuchâtel (Perrons sonst 26–110 px statt einheitlich).
- s0io: Nebengleis-Tag ohne Weiche im Streckengleis durchgezogen (REGELN 1.24 d). t24i: Nummer vom Perron bei doppelter OSM-Nummer (REGELN 1.20). Nummer in die Perronmitte: auch Zofingen Gl. 11 (abgenommen, nur die Nummer).
- Erster Stand 094987c zog in Zweisimmen ein Stück über eine Weiche zu einem weggelassenen Abstellgleis durch (Befund B +1, Plan schlechter); behoben: Weichen zählen nach OSM. **Regionen aus 094987c nicht veröffentlichen.**
- Lokal gegen v223: ausser den genannten Bahnhöfen kein Plan anders (MOB 45 Bahnhofpläne gleich, NE nur ID-Schicht).
- nmq2 (gleiche Ursache, im Regionalplan lagen die neuen Nummern sonst im Perron): Nummer mittig auf dem Gleis in jeder Drehung, etwas kleiner (REGELN 1.20) – alle Regionalpläne, nur Text, Gleise gleich.
- **v224 veröffentlicht** (Daniel 21:41), `veroeffentlicht.json` → c880efd / 224 («lage» unverändert); s0io, t24i, nmq2 «behoben». Urteil: neu falsch 0, Sperre nur SP3 Olten/Region wie v222; Inventur 205.
- Befund: die Live-Fassung v223 (18:47) war leer (nur Hülle, 546 Bytes). Nach dem Veröffentlichen mit `list_files` die Grösse prüfen (rund 3,8 MB); index.html braucht `<!doctype html>`.
- Nächster Teil von T0 «Perrons» (Vorschlag): Werkstatt-Ausschnitte Olten/NE/Referenzen mit Perrons und Gleisnummern neu schneiden, dann die 9 Orte ohne Hand-Perrons rechnen; danach 9fyz/w2gv (Perronlänge) und MOB-Perrongleise ohne Nummer.

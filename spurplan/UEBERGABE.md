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
6.12.: P0 zwischen ID1c und T0; 8.12.: P0T2 nach P0, vor T0).
Erledigte Schritte stehen nicht mehr hier (Git, Nachträge). Erledigt bis 7.12.: A–R1, V1, S1/S1b, B1, S2, G0, T-SZU/1/2, HT, HT-R, K0–K0e,
V3, V4–V4g, D1, F4a, W0, T0 Teil 1/T0b, E1, ID1/ID1b/ID1c, AS, H1g, R5/R5b/R5c/R5d, V2a, P0 (8.12.).

- [x] **P0 Pilot SAT-Layout** (Daniel 6.12.; erledigt 8.12., Stand in `schritte.json`; Artefakt «Pilot SAT-Layout»).
- [ ] **P0T2 Pilot Test 2: Region Baden–Limmattal** (Daniel 8.12. 22:43; Ziel, Entscheide, Fertig-Bedingung in `schritte.json`).
  Lesen: `pilot/README.md`, Kopf von `pilot/sat_layout.py`. Vorgehen: (1) Umfang aus OSM statt aus einer ID-Schicht – Bahnhöfe der Liste
  (SBB-Kürzel/Koordinaten prüfen), Rail-Ways im Korridor, ohne RBL; Planränder Turgi (Brugg, Koblenz), Mägenwil (Othmarsingen),
  Killwangen Ost (RBL-Gleise als Pfeile), Otelfingen (Buchs-Dällikon); Umfang als Karte Daniel zeigen, bevor gerechnet wird.
  (2) Zerlegung: Bahnhofsfenster einzeln mit dem Piloten lösen, Strecken dazwischen, Anschlusspunkte; Anordnung der Bahnhöfe nach
  Geografie (Reihenfolge-Regel REGELN), Gleisdreieck so ruhig wie möglich. (3) Prüfen wie P0 plus OSM-Ausschnitt; Abschnitt im Artefakt.
  Einstieg: «Weiter mit UEBERGABE.md – Schritt P0T2: Pilot Region Baden–Limmattal auf Branch pilot-sat, mit Artefakt und Repo schreibend».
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

### 6.12.2026 ~20:30 – Eichung beurteilt, Doku aufgeräumt
- Daniel hat die Eichung durch (Ergebnis Abschnitt 2, REGELN Kopf «ID»). T0-Bedingung ergänzt: Overrides je Fehlerart mit Grund, seltene
  Schalter zuerst streichen, Kennzahlen im Bericht (`schritte.json`, Daniel 6.12.).
- Doku: `README.md` = Karte des Repos; diese Datei neu geschrieben (nur offene Schritte, letzte Nachträge); gelöscht: Übergabe- und
  Regel-Archive, `README_vorbereitung.md`, `spurplan/README.md`, Werkstatt-Übergabe und `daten_github.md` (alles in Commit 3531393);
  `IDEEN_REVIEW.md` bereinigt, neu oben: Umbau des Kerns (Review 6.12.).
- Daniel 6.12. 20:23: HT1–5 auf IDs **gegen OSM eichen** (Option C, REGELN Kopf «ID»), danach zählt, was echt ist; Rest von ID1c angepasst.
- Solothurn Pin 5 (T12, Abgang nur mit ≥ 300 m Gleis dahinter) gilt weiter: Daniel hat ihn an den richtigen Pfeil gesetzt (gel1, Way 49565915,
  Gl. 901), alter Pin foiy gelöscht. Neu von Daniel in Solothurn: Pin 14 i6vs «mini S-Kurve», Rückmeldung an Pin 7 xke0 «übergrosser Abstand
  zwischen 2 und 3» – Ruhe, keine Topologie (nach T0). Pins werden mit der Nummer der Seite genannt (je Plan nach `erstellt`, Erledigte mitgezählt).

### 7.12.2026 ~20:50 – Schritt ID1c abgeschlossen, Seite v205 (Commits aa55956, bb8227c, bfee623; ergebnisse a19fbbc)
- GG und HT1/2/3/5 in Inventur und Urteil aus `id_topologie` (REGELN Kopf «ID»). HT prüft die logische Verbindung (Daniel: «nicht jedes
  Gleis-Meter-Element wiederfinden»): fahrbar ≤ 300 m ohne Spitzkehre, ganze Linien statt Ways an der Weiche; 57 → 19 Stellen.
- Messlatte (Daniel 7.12.): HT in abgenommenen Bahnhöfen = Messfehler-Kandidat für Claude (9, HT5 Laufelfingen/Tecknau/Bevaix/
  Muntschemier/Neuchâtel/Zofingen u. a.: ID-Schicht an der Weiche unscharf), Daniel nicht fragen. Übrige 6 Stellen als Claude-Pins
  (Olten 3× Weiche fehlt?, Region Olten 2×, Region NE 1× Einmündung ohne OSM-Verbindung). Eichungsseiten h…/j… nicht mehr nötig.
- Solothurn uyue/1z5a als Inventurzeilen. Overrides unverändert (Handlinien 147, Schlüssel 372, nur-hier 62).

### 8.12.2026 ~16:00 – Schritt P0 Pilot gebaut, wartet auf Daniels Entscheid (Branch pilot-sat 73aa979, main nur Doku)
- `pilot/sat_layout.py`: OSM-Ways des heutigen Plans → Graph (Weiche/Kreuzung/Prellbock/Rand/Stummel) → Richtung per Parität → CP-SAT
  (Ebenen, eine Schräge, Paare ganz über/unter, Weiche ein Ast gerade, Kreuzung in der Mitte zweier Schrägen) → SVG mit ID-Schicht.
  `pilot/vergleich.py` misst mit `grundpruefung.py`/`id_topologie.py` aus main. Workflow `pilot` nur auf pilot-sat → Branch `ergebnisse-pilot`.
- Artefakt «Pilot SAT-Layout» https://claude.ai/artifact/6aoRiM9nwfkV8SmxPua6Yw. Topologie-Befunde heute → Pilot: Konolfingen 8 → 0,
  Solothurn 29 → 0, Champ-du-Moulin 0 → 0; eine Schräge statt 3/9; Rest GT an DKW (3/1).
- Fehlt im Pilot: Perrons, Gleisnummern, Schilder, Meterspur Solothurn, Ports zum Regionalplan, Bern/Basel; Solothurn 120 s nicht bewiesen optimal.
- Kennzahlen Overrides unverändert (Handlinien 147, Schlüssel 372, nur-hier 62). Inventur, Seite, Sperren unberührt.

### 8.12.2026 ~21:15 – P0 Runde 2 (Branch pilot-sat 911c682, Artefakt «Pilot SAT-Layout» v2)
- Daniel 20:27: Pilot testen, ohne alles fertig zu machen – kürzer, DKW schöner, weniger Zwischengeraden. Gemacht: Knoten teilen Spalten
  (nie denselben Punkt), Breite stärker gewichtet, eine Schräge ≈ 60°, DKW als Schere oder «ein Gleis durch, eines schräg», Gleis Weiche–DKW
  als eine Schräge, Weichenanfang hart gerade. Topologie weiter 0; Breite Solothurn 1457 px (heute 1846), Konolfingen 1037 (heute 929).
- Offen bleibt nur Daniels Entscheid (`schritte.json` P0 «stand»).

### 8.12.2026 ~22:50 – P0 erledigt, P0T2 angelegt (Daniel 22:43)
- Daniel will vor dem Entscheid an einer neuen Region testen: Baden–Limmattal (Umfang und Entscheide in `schritte.json` P0T2).

### 9.12.2026 ~13:00 – P0T2 Region Baden–Limmattal gerechnet, wartet auf Daniels Entscheid (Branch pilot-sat 4a4c487, main nur Doku)
- Umfang aus OSM (`pilot/region_umfang.py`, Daniel 9.12. «So rechnen»): 16 Betriebspunkte nach SBB-Kürzel, Ränder Turgi/Mägenwil/Killwangen Ost/Otelfingen, RBL aus.
- `pilot/region.py`: 10 Fenster je mit dem SAT-Kern, Anordnung CP-SAT (45°-Drehung, oktilineare Strecken, Reihenfolge nach Geografie hart ab 800 m).
- Artefakt «Pilot SAT-Layout» v3, Abschnitt «Test 2»: GS 11, GW 5, HT1 1, GF 1, sonst 0; 9 Fenster optimal, Killwangen 1 Bedingung verletzt.
- Sichtbar offen: schiefe Schrägen in gedrehten Fenstern, Doppelspur Wettingen–Killwangen getrennt (Abzweig Heitersberg teilt das Bündel), zwei Bündel mit vertauschter Gleisfolge.
- Kennzahlen Overrides unverändert (Pilot ohne Override). Inventur, Seite, Sperren unberührt.

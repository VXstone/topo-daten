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

### 16.12.2026 ~12:15 – TG1 Chat 4: Teil (3) auf main (7c13264, Seite v206), Teil (2) neu gerechnet (lokal, nicht auf main)
- Die 12 Stellen HT2/HT3/HT5 aus SK1 sind fast alle keine Holungsfehler: Zeichnung richtig, ID-Schicht bzw. Prüfung falsch (Bilder/Details `schritte.json` TG1 «stand»).
- Umgesetzt (REGELN Kopf «ID», Seit 16.12.): Streckengleise im Regionalplan = OSM-Fahrweg zwischen den Abgangs-Ways; HT nimmt die gezeichnete Weiche bei zwei
  gemeinsamen Knoten; Einmündung an gezeichneter Kreuzung (Brücke) ist kein HT2. Zeichnung aller 31 Pläne byte-gleich; Inventur 289 → 286, neu 0; Urteil «veröffentlichbar».
- Zurückgestellt (IDEEN_REVIEW «ID-Schicht an Weichen»): ID-Folge nach OSM in Bahnhofplänen – +7/−1 Zeilen, Prüfung an Weichen muss mitwechseln.
- Teil (2) (tg1-teil2 + Teil 3): 286 → 296, neue Topologiefehler genau wie 15.12. → nächster Chat: seine eine Runde.
- Lokaler Nachbau: `code/lokal_seite.sh REPO OUT voll|schnell` ( ~21 min voll / ~9 min schnell), Basis lokal = CI 289 genau.

### 16.12.2026 ~15:30 – TG1 Chat 5: Teil (2) eine Runde, zurückgestellt (Branch tg1-teil2 e06c7bf, main nur Doku, Seite bleibt v206)
- Branch tg1-teil2 auf main a7f0d4e gehoben; lokaler Nachbau 286 (= CI) → 296, neue Zeilen genau wie 15.12.
- Eine Runde Ursache (REGELN Ebene 5 «Vergleich», Abbruch), für alle Pläne: Anlage nur an genau einer Weiche und ≤ 30° zur Achse
  (Rothrist Nord/Giesshübel-Depot liefen 35–88° quer und schrumpften zu Stummeln); vom Code weggelassene Gleise (Regel 23) sind kein Abgang.
- Ergebnis 296 → 288: Rothrist GE, Region Olten HT2/HT7/GGk, Region SZU GGk, Giesshübel GE/GGk/HT2 weg. Bleiben neu: Montreux/Region MOB GS,
  Region NE GE 3→5 (Onnens-Bonvillars), Giesshübel GS 3→4, Solothurn GGk 1→2 → zurückgestellt, keine zweite Runde (IDEEN_REVIEW).
- Lokal parallel rechnen nur mit eigenem /tmp je Lauf (`unshare -m` + `mount --bind`), sonst überschreiben sich `/tmp/spurplan_lauf` u. a.
- Als Nächstes: TG1 Teil (4) HT8b.

### 16.12.2026 ~21:00 – TG1 Chat 6: Teil (4) HT8b 8 → 4 (main 4ae1266, Inventur 286 → 282, neu 0)
- Ursachen: Linien-Regionen ohne Planfenster → keine Nebengleise/Spurwechsel der freien Strecke, Meterspur fehlte in `netz_lage` `_R`;
  Netzmodell zählte gezeichnete Weichen nicht (DKW nach E3 Montreux; `netz.json` der repo-Pläne/Varianten fehlte im Arbeitsordner: Neuchâtel, Kerzers).
- Code für alle (REGELN 4.7, Kopf «HT8»): weg Rougemont–Saanen (Anschluss neu, braun – einzige Zeichnungsänderung), Montreux, Neuchâtel, Kerzers.
- Anlage, die an einer Weiche ohne weitere Gleise in den Daten endet, wird «unsicher» statt Prellbock; Anlage am Hauptgleis einer anderen Strecke kein Stumpen.
- Bleiben 4 (Fragen an Daniel im Bericht): Olten–Hammer 635800748 (REGELN 4.7, Ausnahme?), Zweisimmen–Oeschseite (kein Gleisdreieck, Daniel 21:46: Ausweichgleis in der Kehre, Streckengeometrie der Region schneidet die Kehre ab),
  Selnau 259699992 (Spurwechsel zwischen den Tunnelgleisen; Gl. 2 trägt in OSM ref 720, Region SZU nimmt nur 727/712/713/717), Giesshübel 81968385/1262541542 (Stumpen an 717, Fenster – Teil 2).
- `schritte.json` TG1 «in Arbeit» (SP1). Lokaler Lauf voll ~27 min (MOB allein 9 min).
- 21:51 Daniel: Olten–Hammer Ausnahme (eingetragen); Zweisimmen und Selnau beheben, 720 nicht aufnehmen. Ursache beider in `straenge.py`
  (Strecke Giesshübel|Selnau nimmt den 717-Strang nach Wiedikon als Gleis und als Geometrie; Anker Zweisimmen 802 m schliesst das Ausweichgleis
  in der Kehre ein) – Plan für Chat 7 in `schritte.json` TG1 «stand».

### 17.12.2026 ~06:00 – TG1 Chat 7: HT8b Zweisimmen/Selnau/Giesshübel behoben (main 2f77d0a, Seite v208, Inventur 281 → 278, neu 0)
- `straenge.py`/`region_vorbereiten.py` für alle Linien-Regionen (REGELN 3.5): Streckengleis an der Weiche einer fremden Linie ist weder
  Betriebspunkt noch Strang (`fremd_enden.json`; 717 → Wiedikon, Spurwechsel der 720 fällt weg); Ausweichgleis auf freier Strecke
  (`ausweich_frei_m` 300) gehört zur Strecke; Kantengeometrie aus dem Strang mit den kürzesten Endstücken.
- Region SZU sichtbar gleich (Unruhe 312 → 112); Region MOB neu gelegt: Zweisimmen −45°, Ast Montbovon–Zweisimmen steiler, Unruhe 115 → 137 –
  Daniel 16.12.: «so auf main + veröffentlichen». Urteil AS: 9 «falsch» in region_mob sind dieselben alten Zeilen, nur verschoben (Abgleich nach Lage).
- G0-Sperre (region_mob GT, region_vereina GS) Altlast seit v203, unverändert. Lokaler Nachbau parallel: `unshare -m` mit eigenem /tmp, Repo/Daten unter /home.

### 17.12.2026 ~07:40 – T0 Chat 1: Pins geprüft, GGk als Zeichenregel (main fb8beeb, Seite v209, Inventur 278 → 260, neu 0)
- TG1 abgeschlossen (Daniel), Teil (2) bleibt in IDEEN_REVIEW. Overrides unverändert (Handlinien 147, Schlüssel 372 – nichts gelöscht).
- Pins: 12 hatte Daniel schon «erledigt» → aus `topologie_hinweise.json` (55 → 43). Vorschlag an Daniel: wohl erledigt gd0v, c3s3, chat02dez-a;
  Lage veraltet (Pin auf leerer Stelle) e011, e013, e058, e045, e049, chat01dez-a/b; Rest offen. Ausschnitte lokal mit Pin-Lage aus `punkte[].osm`.
- GGk 28 → 22 (REGELN 1.6, `code/kappen.py` in `feedback/bauen.py`, alle Pläne): Kappe nur kürzen, wo das Ende auf dem Gleis liegt (≤ 1 px) und
  an einer OSM-Weiche (≤ 8 px). Erster Versuch ohne diese Grenze versteckte Topologiefehler (Aarau e066 → HT2, SP2 aarau/solothurn HT5) – zurückgenommen.
  Rest 22: 10 «dick → dünn» (Meterspur-Streckengleis mündet in dünnes Gleis: Zweisimmen, region_mob, Vereina, Chamby, Giesshübel), 8 Ende > 1 px neben
  dem Gleis (Aarau ×3, Konolfingen ×2, Olten Hammer, Solothurn, Zofingen), 4 auf dem Gleis, Kürzen hilft nicht. Fragen an Daniel im Bericht.
- Basel/Bern 60°: Ursache = fester Entwurf 2 vom 15.10. (zusatz_plaene.json, nicht aus Code, alte Prüfmarken B/W eingebrannt, «</text<» kaputt);
  47 von 81 GS sind 60°-Diagonalen über Gleise. Nicht im Code lösbar ohne Basel/Bern aus dem Code zu erzeugen – Frage an Daniel.
- G0-Sperre Altlast unverändert (region_mob GT, region_vereina GS).
- 08:23 Daniel: Dickenwechsel (dickes Gleis endet an dünnerem) zulässig, GGk zählt ihn nicht mehr (REGELN 1.6, `id_topologie.py`) → GGk 22 → 12
  (Chamby war nur bei 10-fachem Zoom sichtbar). **Basel und Bern neu aus dem Code erzeugen: ja** – nächster T0-Chat (`schritte.json` T0 «stand»).
- 08:48 Seite v210 (ergebnisse 672049a): Inventur 250, GGk 12, Urteil «veröffentlichbar», G0-Altlast unverändert.

### 17.12.2026 ~12:30 – T0 Chat 2: Basel/Bern aus dem Code, Gleisenden > 1 px (main c770339, Seite v211, Inventur 250 → 232, ausserhalb Basel/Bern neu 0)
- Basel und Bern im Workflow `plaene` (bahnhoefe/basel, bahnhoefe/bern; Ausschnitt aus Release `daten` über REST-API ladbar: `gh api -H 'Accept: application/octet-stream' repos/VXstone/topo-daten/releases/assets/<id>`), `--hauptgleise` (REGELN 3.1); fester Entwurf 2 aus `zusatz_plaene.json` entfernt, Label «aus Code». Override: Basel 0, Bern 2 Schlüssel (RBS-Meterspur) – `sperren_basis.json` mit Daniels Ja (Auto-Modus verlangte die Freigabe).
- Basel/Bern zeigen jetzt echte Befunde (zusammen 92 Inventurzeilen, GS 40, GE 32, HT2 11): SP2 Basel/Bern im Urteil, Veröffentlichung v211 von Daniel freigegeben.
- `kappen.ausrichten` (REGELN 1.6): Ende > 1 px neben dem Gleis → verlängern bis zum Tangentenpunkt oder auf die Mittellinie legen. Kürzen/Kippen zurückgenommen: liess Fahrwege fehlen (HT5 Aarau 9→17, Solothurn 14→26) bzw. nahm in Region SZU einen geraden Schenkel weg. Behoben Aarau ×2, Konolfingen 609/235, Olten Hammer, Zofingen; offen Aarau 878/307, Solothurn 863/270, Konolfingen 372/283. Nebenbei Konolfingen HT5 6→3, Zofingen 2→0.
- Overrides: Handlinien 147, Schlüssel 372 → 374 (nur Bern-Meterspur). G0-Altlast MOB/Vereina unverändert.

### 17.12.2026 ~16:00 – T0 Chat 3: Kreuzungen, Regel «Schrägen in der Reihenfolge» (Branch t0-kreuzungen-schraegen c0f32ea, auf main zurückgenommen, Seite bleibt v211)
- Ursache Basel West (31 GS): Gl. 30/31 und Abstellgruppe A laufen ~250 m schräg zur Achse; Schrägen zählten bei der Reihenfolge quer nicht mit.
- Regel (REGELN 2.5-Ergänzung, nur auf dem Branch): Schräge ≥ 150 m, Endkette ≤ 200 m von der Kette, nur als Reparatur nach der Schichtung,
  ohne Zyklus. Daniel 14:11 «A – Basel nicht so wichtig, aber Olten»: Olten/Rothrist und alle NE-/Olten-Bahnhöfe lokal byte-gleich.
- CI (Seite-Lauf c0f32ea, Inventur 232 → 218, Basel GS 31 → 19): Urteil AS nicht veröffentlichbar – Basel GE +2 (705/424, 818/304, …),
  Bern HT5 79 → 92, region_vereina GS 2 → 3 (Regel greift in Klosters Selfranga). Nach der Ursachenrunde (Olten-Fall gelöst) → zurückgenommen.
- Lokaler Nachbau: lokal_seite.sh voll ~45 min; Prüfen, wo die Regel greift: Schema mit Debug-Zeile in Kopien von /tmp/region_olten,
  /tmp/region_ne, /tmp/spurplan_lauf/<b>, /tmp/spurplan_region/<r> (Regionen nicht vergessen).
- 20:10 Daniel: «Bern und Basel nicht beheben, aber A». Vereina GS 2 → 3 geprüft: Zeichnung gleich (Klosters Platz, Messverschiebung
  0,5 px; dafür GQ −1, GT −2), Klosters Selfranga Bahnhofplan GS 1 → 0. Regel wieder auf main (5606027), Seite-Lauf ergebnisse 7ed9b49 = v212,
  Inventur 232 → 218, Urteil wie 14:23 (SP2 Basel/Bern von Daniel hingenommen, Vereina = Messverschiebung). 21:47 v212 veröffentlicht (Daniel «ja ersetzen»),
  veroeffentlicht.json → 7ed9b49 / 212.

### 17.12.2026 ~23:30 – T0 Chat 4: Kreuzungen Solothurn/Aarau/Giesshübel/Olten (Branch t0-kreuzungen-weichenstrasse 0d1dfa1, main nur Doku, Seite bleibt v212)
- Ursache Solothurn Ost (GS 10): Nebengleis-Weichenstrasse ohne Platz wurde vor ihren Anfang gezogen und stieg durch die Abstellgruppe 957–961, an der sie in OSM vorbeiläuft.
- Regel REGELN 2.3 (nur Branch): Polygonzug durch die Zwischenknoten auf ihrer echten Ebene, nur als Reparatur (weniger Querungen ohne OSM-Grund), nicht am Planrand, nicht Hauptgleise, kein Schalter.
- Lokal voll (lokal_seite.sh, Basis = CI 218): Inventur 218 → 206 (Solothurn GS 10→1, Bern GS 9→7, GE 22→21, HT2 6→5); **neu Solothurn GE +1** (Stummel ~9 px: Leiter kommt an Gl. 959 an, Weiche 278 liegt 9 px davor). Basel, Konolfingen, NE, Regionen gleich.
- Eine Ursachenrunde zum Stummel (Weiche ans Ende des Zugs legen): Stummel wurde länger → zurückgenommen. Entscheid Daniel zu REGELN 2.3 offen (Bild Solothurn Ost vorher/nachher).
- Übrige Kreuzungen gesichtet, nicht angefasst: Aarau West 540×650 (Tunnel unter Eppenberg, Kreuzung in OSM auf Nachbar-Ways), Aarau Ost Anschluss 146, Olten Spurwechsel 531, Giesshübel Depot D5–D7, Solothurn West 421 (Brückenstück 25115958 doppelt gezeichnet: Stummel neben 415).
- 18.12. 06:25 Daniel «wenn sonst nichts verschlechtert wird ja umsetzen» → f39dbc2 auf main; Seite-Lauf 50233555878: SP2 Bern HT2 10→11, HT5 92→98,
  Solothurn GQ 0→1, GE +1 (959) → Bedingung nicht erfüllt, Rücknahme 70e0887, Seite bleibt v212. REGELN 2.3-Zusatz liegt nur auf dem Branch.
- Pins clid1c7reg257/reg416 (Region Olten, Umweg in OSM): Daniel 18.12. «korrekt gezeichnet» → erledigt, gelten als OSM-Befund (Ortswissen, REGELN Kopf «TG1»).
- Daniel 18.12.: Knubbel «Gleisende sticht heraus» (GGk 15 in 8 Plänen) und «Stoss 2–4 px» (GE 25 in 9 Plänen) als gemeinsame Ursache prüfen; Region Olten: beide Knubbel bei Aarau (West = gleiche Stelle wie Bahnhofplan Aarau 878/307).
- 18.12. 07:13 Daniel: Verschlechterungen in nicht abgenommenen Plänen egal, wenn es sonst besser wird → REGELN 2.3-Zusatz wieder auf main (e122aa4).
  Seite-Lauf 50240823646: Inventur 218 → 206 (Urteil geeicht 194), Sperren nur SP2 Bern/Solothurn (nicht abgenommen) → v213 (ergebnisse f2bd1ef).

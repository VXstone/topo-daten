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
- **Topologie zuerst (CLAUDE.md Punkt 6):** bis die Inventur (ohne Basel/Bern, Schritt BB1) leer ist, läuft nur, was in `schritte.json` vor T0 steht.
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
6.12.: P0 zwischen ID1c und T0; 8.12.: P0T2 nach P0, vor T0; 9.12.: P1 nach P0T2, vor T0; 23.12.: RG1, RG2 nach L1,
dann BB1; T0 zählt ohne Basel und Bern).
Erledigte Schritte stehen nicht mehr hier (Git, Nachträge). Erledigt bis 7.12.: A–R1, V1, S1/S1b, B1, S2, G0, T-SZU/1/2, HT, HT-R, K0–K0e,
V3, V4–V4g, D1, F4a, W0, T0 Teil 1/T0b, E1, ID1/ID1b/ID1c, AS, H1g, R5/R5b/R5c/R5d, V2a, P0 (8.12.), P0T2 (9.12.), F4 (24.12.), L1 (24.12.), RG1 (25.12.), RG2 (25.12.).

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
  GF-Befunde (Gleissprung oder Strecken-ID falsch – IDEEN_REVIEW «Strecken-IDs nach Linie»). Fertig nur, wenn die Inventur ohne Basel und Bern (→ BB1, Daniel 23.12.) leer oder jede
  Stelle bestätigte Ausnahme ist. Einstieg: «Weiter mit UEBERGABE.md – Schritt T0: Inventur abbauen, Fehlerart Kreuzungen, mit Artefakt
  und Repo schreibend».
- [ ] **BB1 Basel und Bern: Topologiefehler abbauen** (Daniel 23.12.) – die in T0 zur Seite gelegten Stellen der zwei Bahnhofpläne
  (v228: Bern 26, Basel 24). Sie bleiben in der Inventur; nicht aktiv jagen, aber nicht ignorieren: allgemeine Regeln aus T0 wirken dort
  weiter und dürfen sie verbessern, nur ihre Sonderfälle warten. Nach RG2.

## 6. Nachträge (nur die letzten; Älteres in Git)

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

### 23.12.2026 – T0 Chat 14: Perrons nachgetragen, Perronlänge, «?» in der MOB (Code e42233a, ergebnisse 66270711, Seite v225 auf Daniels Ok 09:51)
- Fehlende Perrons in die Werkstatt-Ausschnitte nachgetragen, nur die des eigenen Bahnhofs, Gleise unverändert (`skripte/perrons_nachtragen.py`). Ganz neu schneiden geht nicht: das Rechteck bringt andere Gleise und Nachbarbahnhöfe mit.
- **Gelöscht (5):** Ins (auch Region Olten), Auvernier, Corcelles-Peseux, Cornaux, Marin-Epagnier. Override-Schlüssel 348 → 333 (`sperren_basis.json`). Ins hat neu auch an Gl. 1 einen Perron (OSM; SBB nennt nur Gl. 3/4; Daniel 23.12.: «es gibt ihn vor Ort»).
- **Bleiben (7):** Olten (Westkopf: Handlinien gehen nicht mit, IDEEN_REVIEW «Olten mit OSM-Perrons»), Thun (wird von keinem Workflow gebaut, mit neuen Daten schlechter), Chambrelien und Colombier (Gl. 1 bzw. 1/2 sind Handlinien, der Perron landet am falschen Gleis), HB SZU, Kerzers, Neuchâtel wie in Chat 13.
- Perronlänge (9fyz, w2gv; REGELN 1.18): 80 px auch in Glion, Jaman, Caux, Rossinière, Chamby, Chernex, Jor, Montreux oben; die Pläne werden dafür wenig breiter. Uetliberg und Susch nur um wenige px verschoben.
- Nummern (REGELN 1.20): interne OSM-Nummer (801, A1) wird die Perronnummer; «?» in Chamby, Glion, Jaman, Rochers-de-Naye. Lenk noch ohne. Daniel kann die Nummern nennen.
- Lokal gegen v224: Olten-Region, Basel, Bern, Solothurn, Konolfingen, Neuchâtel gleich; Region NE nur die fünf Orte, sonst Blockverschiebung.
- Lokal: MOB, SZU und Vereina zusammen rund 5 min (nicht 25). Einzelne MOB-Station nur mit `osm_luecken.json` gleich wie im Lauf.
- Bahnhof rückt auch bei genau halber Gleisebene Versatz quer (REGELN 4.5): sonst bekam die Doppelspur Montreux–Vernex durch den breiteren Plan einen Knick; in der Region NE fallen damit zwei Knicke bei Auvernier weg.
- **v225 veröffentlicht**, 9fyz und w2gv «behoben», `veroeffentlicht.json` nachgeführt («lage» unverändert). Urteil: neu falsch 0, Inventur 205; Sperren SP3 Olten/Region wie v222, neu SP2 Montbovon HT1 2→3 = Messgrenze (Weiche 6734556938 ist gezeichnet, Einmündung 4 px verschoben).
- Fehlerart «Perrons»: offen nur noch die sieben Orte oben, die Nummern für «?» und es9y (Nummern braun bei Meterspur). Nächster Teil von T0 (Vorschlag): lose Enden (82, grösste Fehlerart der Inventur).

### 23.12.2026 – T0 Chat 15: Lose Enden, Ursache A (Code 85f3910 + fba5528, ergebnisse 5b1f5cf3, Seite v226 auf Daniels Ok 13:11)
- 82 Stellen nach Ursache gruppiert: A Fortsetzung/Prellbock fehlt 20, B Streckengleis am Planrand doppelt/zerrissen 19, C Anschluss zwischen Weichen fehlt 21, D Meterspur 10, E Messfehler 7, F Thun 2, G wohl behoben 3.
- A: kleine Anlagen (bis 3 Gleise) werden ausgezeichnet statt mit Pfeil gekappt (REGELN 3.6). E erledigt: Prüfung GE ohne Fehlalarm am Tunnelschild und ohne blinden Fleck (REGELN 1.30). Halte-Perrons wie Bahnhofperrons (REGELN 1.18).
- Inventur 206 → 196; lose Enden Basel 12 → 7, Bern 20 → 15, Region Olten 6 → 2, NE 3 → 1, MOB 4 → 2, Giesshübel 4 → 2.
- **Schlechter, von Daniel so freigegeben:** Basel Kreuzungen GS 15 → 18, HT2 1 → 3; Bern HT5 0 → 2, HT2 3 → 5. Urteil «nicht veröffentlichen»: 59 «falsch» sind zum grössten Teil verschobene alte Stellen. Prüfstand rot: GE findet lose Enden in 7 Testplänen `osm_ab30_*`; Basen nicht neu gesetzt (nur mit Daniels Ok).
- Falle: neben Handlinien (Olten, Neuchâtel) wird nichts eingefügt, dort bleibt der Pfeil. Wird ein Bahnhofplan höher, die y-Lage in `olten_region_lage.json` nachziehen. Nur das letzte Urteil nach «plaene» zählt, das erste kennt Basel/Bern/Solothurn/Konolfingen noch nicht.
- Pins: gw8z, 509i, 1x8o «behoben»; neu in der Inventur qew9, v57h, 6vsa, cnia; beantwortet und offen 6mbe, cpgc. Rest von A: ein Pfeil je Weiche (R38), Überstand am Pfeil (Cornaux), Pfeil auf Nachbargleis (Aarau), Enden ohne Pfeil.
- Nächster Teil: Ursache B (Streckengleis am Planrand), dabei die neuen Kreuzungen Basel West mit anschauen.

### 23.12.2026 – T0 Chat 16: Lose Enden, Ursache B (Streckengleis am Planrand) (Code 7ac0005, ergebnisse 9065973a, Seite v227 auf Daniels Ok 19:11)
- Seitliche Abgänge beginnen auch ebenerdig am Gleis, von dem sie abzweigen; eine Weiche auf einer Schräge bleibt dort (REGELN 2.6): Solothurn 415 ist wieder angeschlossen, Basel Ost 500/511 ohne lose Enden rechts. Strecke hinter ihrem Abgang wird nicht nochmals gezeichnet (REGELN 1.10): Bern 220. Aarau 540: beide Gleise enden auf einer Querlinie (REGELN 2.6, Hinweis 72ah).
- Kein neuer Schalter, keine Ausnahme, keine Handlinie.
- Gegen v226: lose Enden Solothurn 10 → 8, Bern 15 → 11, Basel 7 → 5; Bern HT5 2 → 1, Basel GS 18 → 17. Alle anderen Pläne sehen gleich aus, ausser Aarau.
- **Dagegen:** Bern HT2 5 → 6 (Bild gleich, 64686625 × 380132133 doppelt gezählt); Bern rückt um 5 px nach rechts; Schild 415 in Solothurn liegt weiter auf den Linien; Basel Ost ein grüner Knubbel an der oberen Kreuzungsweiche.
- Offen und nach IDEEN_REVIEW «Reste aus T0 lose Enden B»: Vierer-Bündel Basel Ost, Reihenfolge Gl. 30/31 Basel West, Fahrweg Bern 793916555, Schilder an Abgängen. Bern 140/141/142/146 und Basel 135/136 sind Nebengleise und gehören zu Ursache A/C.
- Falle: Rundung auf 0,1 px täuscht in kurzen Schrägen einen Knick vor (`_zg_zusammenlegen._ecken_`), dann entsteht eine Welle.
- Hilfsskripte: /mnt/project-files/t0_lose_enden/hilfe/v227/, Bilder in …/v227/.
- Urteil: offen 166 → 160, behoben 14, neu falsch 1 (Bern HT2, siehe oben). **Sperre SP2 Basel, von Daniel so freigegeben:** alte Prüfung HT5 325 → 343, 12 der 18 neuen Paare hängen am Abgang 500 Sissach (6417967603), 6 an L74/L84. Die Verbindung ist an der Kreuzungsweiche gleich gezeichnet wie in v226, das lose Ende daneben verdeckte sie. SP3 Olten wie bisher. Prüfstand rot wie Chat 15 (7 Pläne `osm_ab30_*`).
- Pins: 72ah und zcz3 «behoben» v227, v3ts hat Daniel schon erledigt. `veroeffentlicht.json` nachgeführt («lage» unverändert).
- Nächster Teil (Vorschlag): Ursache C, Anschluss zwischen Weichen fehlt oder liegt daneben (21 Stellen, Stand v225).

### 23.12.2026 – T0 Chat 17: Lose Enden, Ursache C (Anschluss zwischen Weichen fehlt) (Code a296bd1, ergebnisse 383c8870, Seite v228 auf Daniels Ok 20:40)
- Wird eine Weichenstrasse gerade gezogen, rücken die angeschlossenen Gleise nach: Überstand gekürzt, Lücke geschlossen, Pfeil, wo das Nebengleis in eine weggelassene Anlage weiterläuft (REGELN 1.30, 1.14). Alle Pläne, kein Schalter, keine Ausnahme, keine Handlinie.
- Gegen v227 lose Enden: Basel 5 → 1, Bern 11 → 7, Solothurn 8 → 5, Aarau 1 → 0, Montbovon 1 → 0, Region Olten 2 → 0. Sonst ändern nur Giesshübel und Aarburg-Oftringen (abgenommen, nur im Regionalplan zu sehen: Überstand von 20 px weg). 82 weitere Regions-Bahnhöfe byte-gleich.
- **Dagegen:** alte Prüfung Bern HT1 8 → 10 (708527455, 817895944: das lose Stück galt als Abzweig), Basel HT2 16 → 18, dafür HT3 7 → 5 (gleiche zwei Kreuzungen, 1077/360 und 1010/477) und HT5 343 → 337.
- Offen, nach IDEEN_REVIEW «Reste aus T0 lose Enden C»: Basel 1790/309, Bern 409/278 und 469/302, Giesshübel 255/200 und 296/200, Les Avants. Meterspur Bern/Solothurn ist Ursache D.
- Urteil: offen 160 → 141, behoben 20. «Falsch 1» (Giesshübel 555.6/29.1) gab es schon in v227. Sperren SP2 Basel (GS 21 → 22 an 1716/424, Kreuzung war schon da; HT2) und Bern (HT1), SP3 Olten wie bisher; Daniel hat mit diesem Stand freigegeben. Prüfstand gleich wie v227. Pins s7t0 und 0fpo «behoben» v228. Danach alle offenen Pins am Plan v228 angeschaut: h4tg, opsf, xke0, 0bw9, t6x0, obvp «behoben»; Doppel verknüpft (klgm/lhm4, 7ala/aa20, lotw/l2xy, q31m/u13h, cq8y/qdtv, c3s3/ji58), bleiben offen.
- Falle: Gleisenden am Planrand sind nicht lose, das Randstück kommt erst beim Schreiben dazu. Die Zählungen zeigten den Fehler nicht, nur das Bild. Schneller Vergleich aller Regions-Bahnhöfe (35 s): `hilfe/v228/letzt.sh`.
- Nächster Teil (Vorschlag): Rest von Ursache A oder Ursache D (Meterspur).

### 25.12.2026 – RG1: Lücke Biel geschlossen (Freigabe Daniel 25.12. 06:48, Seite v241, ergebnisse d4f75e7d)
- Regionalplan Neuchâtel reicht bis Bettlach, Regionalplan Olten bis Selzach, kein eigener Plan Biel (Daniel 24.12. 23:36). Naht mit Pfeil dazwischen.
- Regeln: REGELN 0.8, 1.21, 2.5, 4.1, 4.5, 4.7, 4.15 (i). Kein neuer Schalter, keine Handlinie, keine Ausnahme.
- Alle bisherigen Bahnhofpläne, SZU und Vereina sehen gleich aus wie v240; in der Region MOB rücken zwei Namen.
- Urteil: offen 55 (+3 ungeeicht), neu falsch 21, alle in den neuen Teilen der Regionen Olten und Neuchâtel. Fehlalarm bei Lengnau (GE, HT7: Brückenflügel).
  Sperren SP2 Region und Region NE, SP3 Olten 97 → 98 (Zählung); Daniel hat mit diesem Stand freigegeben. Echte Reste: IDEEN_REVIEW «Reste aus RG1».
- Prüfstand rot ist alt (`osm_ab30_*`, Unterwerfung X 0 → 2 schon in ba5069e).
- Falle: lokale Prüfung ohne `topologie_region.json`/`topologie_region_ne.json` übersieht HT8/HT9; so kamen 8 Zeilen erst im Workflow dazu. Zeitlimit Workflow seite 30 → 60 Minuten.
- Falle: Änderungen am Geradeziehen (netz_lage F11) immer auch an MOB rechnen, die Lagesuche dreht sonst den ganzen Plan.
- Nächster Schritt: RG2 Killwangen, baut auf 88e826d auf.

### 24.12.2026 – L1: Region Olten auf dem Achsen-Gerüst (Freigabe Daniel 24.12. 22:38, Seite v240, ergebnisse b5eadf7b)
- Olten liegt neu wie alle Regionen aus durchgehenden Achsen (REGELN 4.15 a–f, 2.7, 2.5, 1.17). Lagedatei ohne Handpositionen, `strecke_hand`,
  `richtung`, `senkrecht`, `kreuzung_tausch`, `tunnel_hand`, `spaet_anteil*`, `stack_aus`, `gleise_strecke`; der Code dazu ist gelöscht.
- Lagedatei ohne `auto` (feste Punkte) gibt es nur noch für die künstlichen Fälle des Prüfstands. Fest bleiben 5 Drehungen in Olten.
- Alle Bahnhofpläne unverändert; MOB, SZU, Vereina und Neuchâtel nur kleine Lageunterschiede.
- Falle: `osm_versatz` in der Lagedatei ist keine Handposition, sondern der Bezugspunkt der Topologie – ohne ihn fehlen Portale.
- Urteil v240: offen 34, neu falsch 0. Sperren: SP2 Region GT 5 → 7 (Umweg über Schönenwerd), SP3 Olten wie bisher. Die Seite meldet «Fehler? Topologie» (G7) bei Trimbach:
  Fehlalarm, die Prüfung hält das Perronende für ein Gleisende.
- Daniel: Läufelfingen ändert sich mit Tecknau–Sissach, Safenwil mit Rupperswil–Lenzburg; die Schräglage dort bleibt bis dahin (REGELN 4.15).
- Pins czbp (Aarau) und ldwo (Zweisimmen) betreffen den Bahnhofplan, nicht die Lage im Regionalplan: offen.
- Hilfsskripte: /mnt/project-files/l1_achsen/hilfe/ (nl.sh/multi.sh = nur netz_lage, idp.sh = ID-Prüfungen, pruef.sh = Seite und Prüfungen lokal).

### 24.12.2026 – F4: Parallel bleibt parallel überall (Freigabe Daniel 24.12. 19:22, Seite v239, ergebnisse 7f7d77a5)
- Urteil v239: offen 34, neu falsch 0. Sperren: SP2 Aarau GG 5 → 6 (deckend, unsichtbar), Region Vereina GT 0 → 1 (Schräge bei Sagliains, im Bild richtig), Sagliains HT1 1 → 2 (Daniel gezeigt), SP3 Olten wie bisher.
- Neue Prüfung `parallel_pruefung.py` misst REGELN 2.7 über die ganze Gleislänge, für Bahnhofplan, Stummel und Regionalplan gleich (Bericht im Workflow seite, Selbsttest). v238 hatte 9 Stellen, jetzt 0.
- Behoben: Olten Nord (Handlinie, Pin f3mp), Konolfingen Gl. 3/4 (Pin 8tp8), Olten–Olten Ost, Däniken–Schönenwerd, Selfranga, Sagliains, Solothurn 415/421 (REGELN 2.7).
- Aarau: Gl. 6 liegt neben Gl. 5, die leere Ebene dazwischen ist weg (Pin f57n, REGELN 1.4 `_verbindungsebene`). Eine gemeinsame Portalklammer statt zwei (REGELN 2.5). Der Abgang Lenzburg bleibt gerade (netz_lage: Abgang bis 3 Gleisabstände neben der Anschlusslinie).
- Verglichen: 142 Bahnhöfe, anders sind Aarau, Olten, Konolfingen, Solothurn, Selfranga, Sagliains; keiner abgenommen. Neuchâtel, MOB, Basel, Bern unverändert; Region SZU nur ein Linienstummel am unteren Rand senkrecht statt schräg. Pin czbp (Aarau, Abstand von Gl. 1 nach oben) bleibt offen.
- Dagegen: alte Prüfung Sagliains HT1 1 → 2 (zwei Weichen auf Gl. 4 liegen 3 px auseinander, im Bild richtig). `spurplan_check.py` Prüfung A kennt jetzt Weichen, die samt Schräge gerückt sind.
- Versucht und verworfen: Ebene sparen in Bern (loses Ende) und Montbovon (Platz für den Perron).

### 24.12.2026 – T0 Chat 23f: Aarau GB, Prellbock auf dem Gleis (Pin 0pgr; Freigabe Daniel 24.12. 18:01, Seite v238, ergebnisse c73444e3)
- Urteil v238: offen 35 (Basel 24, Bern 10, Olten 1 = e065), neu falsch 0; Sperre nur SP3 Olten wie bisher, Prüfstand mit denselben sieben Meldungen ab30/region GE.
- Der Stumpen 197776082/1069712061 reichte in das Gleis 34243285 hinein, das von unten auf dieselbe Ebene kommt. Er endet jetzt 8 px davor (REGELN 2.10, `_stumpf_vor_schnitt`, kein Schalter).
- Verglichen: 141 Bahnhöfe, nur Aarau ändert sich, nur an dieser Stelle; Regionalplan Olten ebenso, Topologie- und Lageprüfung gleich. Zeile 0pgr gelöst.
- **T0 abgeschlossen** (Karte Daniel 24.12. 18:05 «Ja, vorerst lassen»): e065 (Olten, Pfeil neben Handlinien) steht als Ausnahme in `topologie_ausnahmen.json` (REGELN 3.6), der Rest von Basel/Bern gehört zu BB1. Kennzahlen: Handlinien 147, Override-Schlüssel 333 (6.12.: 372). Nächster Schritt: F4.

### 24.12.2026 – T0 Chat 23e: Thun zwei lose Enden (Daniel 24.12. 16:50 «Beide Thun Fragen ja»; Seite v237 am 24.12. 17:19, ergebnisse 29d95ad7)
- Pin clt0thun778: Stumpen nach der DKW (Knoten 3886990647) bleibt kurz und hat einen Prellbock-Punkt.
- Pin clt0thun825: Gleis 240 (Way 520460314) ist bis zur Weiche 1829799257 ausgezeichnet. Es liegt südlich von Gleis 239 wie in OSM; darum läuft 239 jetzt gerade weiter und mündet vor dem Ende Seite Spiez in 240, der Umweg nach unten ist weg.
- Thun bleibt fester Plan: von Hand in `thun_spurplan.svg`/`_bare`/`_check` geändert, die Hand-Linien in `thun_override.json` sind gleich nachgeführt (weiterhin 6). Mit dem heutigen Code neu gebaut wäre Thun an anderen Stellen schlechter (Gl. 5).
- Rothrist–Born (chat01dez-b), Hägendorf (chat01dez-c) und Rothrist West (chat02dez-a) hat Daniel an den Pins bestätigt, Zeilen gelöst.
- Bild: /mnt/project-files/t0_rest/5_thun_lose_enden.png.
- Urteil v237: offen 37, neu falsch 0, behoben 4; Sperre nur SP3 Olten wie bisher. Prüfstand rot mit denselben sieben Meldungen ab30/region GE. Pins «behoben»: r9xv, clt0thun778, clt0thun825.
- Beim Durchsehen der offenen Pins gefunden: 0pgr (Daniel 23.12., Aarau GB «prellbock auf dem Gleis?») fehlte in der Inventur und ist jetzt eine Zeile. Der Stumpen 197776082/1069712061 (rund 100 m) liegt in OSM rund 5 m nördlich neben 109103550, im Plan auf dessen Ebene.

### 24.12.2026 – T0 Chat 23d: Aarau Stummel nach Norden (Karte Daniel 24.12. 16:22 «Nach Norden, halber Abstand»)
- r9xv: der Stummel 1419400916 liegt neu nördlich von Gl. 3 im halben Abstand (REGELN 2.1, `stumpen_seite`). Die Zeile ist aus der Inventur gelöst.
- Verglichen: 141 Bahnhöfe, nur Aarau ändert sich (von 25 kurzen Stumpen lag nur dieser auf der falschen Seite). Regionalplan Olten: nur dieser Stummel, dazu Gleisnummern und Perrons von Gl. 2/3 und 4/5 um rund 1 px; Topologie- und Lageprüfung gleich.
- Antworten von Daniel fehlen keine mehr (siehe Chat 23e). e065 bleibt vorerst.

### 24.12.2026 – T0 Chat 23c: Daniels Antworten vom 24.12. 14:09 (Code f2c09ed3; ergebnisse 1b419328, Seite v236 am 24.12. 15:38)
- a610 Olten–Tecknau: OSM hat vier Paare (8 Spurwechsel), gezeichnet waren 9. Der Plan Olten zeichnet 1332412913 als Hand-Linie, die Strecke zeichnete ihn nochmals (REGELN 3.2). Zeile aus der Inventur gelöst.
- Portalklammern der freien Strecke waren doppelt so gross wie die aus Bahnhofplänen (Valmont gegen Toveyre): alle gleich gross (REGELN 2.5).
- r9xv Aarau: der Stummel 1419400916 geht in OSM nach Norden (19 m, 0,6 m neben Gl. 3; nach Süden wären es 4 m bis zum Nachbargleis). Zwischen Gl. 2 und 3 ist keine Ebene frei (REGELN 1.4); Gelöst, siehe Chat 23d.
- Pins «behoben» mit v236: a610, nj5h, ei96, ce8r, dmr7, obvq (jad7 hat Daniel schon erledigt). Thun steht seit 16:22 ebenfalls in der neuen Fassung auf der Seite (Daniels Ja 24.12. 16:21).
- Urteil v236: offen 41, neu falsch 0, behoben 26. Die Sperren SP2 sind am Bild geklärt: Bern HT5 11 → 13 (Gümmenen–C30; der senkrechte Strich bei 1710/158 liess beide Richtungen zu, die Weiche 794609833 führt in OSM nur nach Osten, der Plan stimmt), Solothurn HT1 630418303 (Abzweig und Gleis liegen jetzt auf derselben Ebene, Verbindungen richtig), Solothurn GQ 1398/342 und Basel GS 1717/425 (Kreuzung war schon da, vorher nicht gezählt). SP3 Olten wie bisher. Prüfstand rot mit denselben sieben Meldungen ab30/region GE wie vor v234.
- Pins mit Fragen von Claude (Schritt T0): clt0thun778, clt0thun825 (Thun, zwei lose Enden), clt0regborn, clt0reghagendorf, clt0regrothristwest. Antworten gehören zu chat01dez-b, chat01dez-c und chat02dez-a.

### 24.12.2026 – T0 Chat 23b: Rest vor F4 (Freigabe Daniel 24.12. 14:05; Seite v236)
- Solothurn: Abstand Gl. 2–3 eine Ebene kleiner (REGELN 1.4), senkrechte Verbindung am Gleisfeld weg (REGELN 1.3; nebenbei zweimal in Bern, einmal in Basel). Olten Ost: Weichen nicht mehr in einer Flucht (REGELN 2.4; nebenbei Bern 1270/158).
- Verglichen: 141 Bahnhöfe, es ändern nur Solothurn, Bern und Basel, dazu Olten Ost (nur im Regionalplan). Zählung GE/HT/GGk/GS gleich, Basel HT5 1 → 0. Regionalpläne: nur Olten ändert, dort nur Olten Ost (Zählung gleich); SZU, Vereina, MOB und Neuchâtel byte-gleich.
- Pins gelöst (nach dem Veröffentlichen «behoben» setzen): dmr7, obvq, ce8r; aus der Inventur auch e058.
- e065 (Olten, Pfeil 864/302): am Pfeil hängen in OSM drei Abstellgleise (50062930, 50062929, 313260121; Gl. 60–62) mit zwei Enden. Neben Hand-Linien bleibt der Pfeil (REGELN 3.6); auszeichnen ginge nur mit neuen Handlinien oder nach deren Abbau. **Offen:** Der Pfeil bleibt vorerst, bis die Handlinien dort weg sind (Vorschlag Claude, vom Koordinator am 24.12. so gewählt, kein Entscheid von Daniel, er kann es ändern). Die Zeile e065 bleibt in der Inventur.

### 24.12.2026 – T0 Chat 23: Portale und Weichen-Orte ausserhalb Basel/Bern (Freigabe Daniel 24.12. 14:05; Seite v236)
- Bestand 16 Portale (15 gemessen, Pin g4pn) und 5 Weichen-Orte (nur Pins). In Basel/Bern liegt keine davon. 12 der 15 gemessenen Portale standen richtig und wurden falsch gelesen (Prüfung berichtigt, Kopf von `portale_pruefung.py`: Unterführungen T4, lange Tunnel zuerst, 60 px neben dem Ort, Gegenstück je Tunnel). Lokal jetzt 0.
- REGELN 2.5 «Reihenfolge am Portal»: Oeschseite (Kreuzungsgleis lag halb im Tunnel), Concise (Portal lag im falschen Spurwechsel), Aarau Gl. 6 (Weiche und Stumpen lagen im Tunnel), Aarau Gl. 1–3 (zwei Klammern übereinander, weil die Gruppen von der Reihenfolge der Gleise abhingen), Valmont (zweites Portal fehlte), Gorgier (Portal liegt jetzt am Bahnhofkopf, im Bahnhofplan und im Regionalplan; abgenommen).
- Pins gelöst (nach dem Veröffentlichen «behoben» setzen): nj5h (b6kr), jad7 (w40s), ei96 (g4pn); aus der Inventur auch e011 und e049 (Kreuzungsgleis der Meterspur seit 16.12. gezeichnet).
- a610 (Olten–Tecknau): die Aussage «OSM hat genau die gezeichneten Spurwechsel» war falsch, 1332412913 war doppelt gezeichnet. Gelöst, siehe Chat 23c.
- **Rest T0 ausserhalb Basel/Bern:** (Bilder am 24.12. angesehen)
  - Im Bild gelöst, Daniel bestätigt: chat01dez-b (Rothrist–Born läuft parallel), chat01dez-c (Hägendorf hat Mittelperron und Anlage), chat02dez-a (Rothrist West, 4 Gleise bis zum Abzweig seit v202).
  - Thun 2 lose Enden: gelöst, siehe Chat 23e.
  - Zu bauen waren: dmr7, e058/obvq, ce8r (gebaut, siehe Chat 23b) und e065 (offen, Pfeil bleibt vorerst, siehe Chat 23b).
  - Nur Bericht, kein Fehler: HT4 Weiche 635804013 (REGELN 2.1).
- Nach dem Merge von a898887a/59c96b57: 141 Bahnhöfe nochmals gerechnet, nur Bern ändert sich zusätzlich. Dort rückt das Portal von Way 67736432 hinter die Weiche (1018/184, Tunnel beginnt in OSM am Weichenknoten 817895935 und nur auf dem oberen Ast).
- Bilder und Hilfsskripte: /mnt/project-files/t0_portale/.

### 24.12.2026 – T0 Chat 22: Gleis auf Gleis ausserhalb Basel/Bern (Code 2742ec9f; ergebnisse f20534ab, Seite v235 am 24.12. 14:58)
- Bestand 13, ausserhalb Basel/Bern 9: 4 gemessen (Solothurn 2, Giesshübel, Region Neuchâtel/Cornaux) und 5 aus Hinweisen. Lokal jetzt 0; offen bleiben Basel 1 und Bern 2 (BB1).
- REGELN 2.4: Die kleine Ausrundung im Kreuzungspunkt einer DKW lag dick auf dünnen Gleisen oder neben jedem Gleis; das war der Knubbel in Montreux (Pin 1n5e) und ebenso in Zofingen, Ins, Kerzers, Neuchâtel, Aarburg, Basel und Bern. Die Prüfung GGk sieht ihn nicht (`kappen._lesen` lässt Bögen unter 9 px weg).
- REGELN 1.6: Überstand vor der Ausrundung und hinter einer Kreuzung gekürzt (Solothurn, Neuchâtel, Travers), Cornaux Prellbock wieder am Gleis und Auslauf auf Gleishöhe. REGELN 1.7: Schwarz unter Grün (Giesshübel 717, Solothurn 923/240).
- Zweisimmen, 6 statt 3 Stellen «GG» seit v233: Weichenausrundungen genau deckend, gleich dick und farbig, nicht sichtbar, kein Fehler (alte G0-Zählung, zählt seit 30.11. nicht).
- Kontrolle: 141 Pläne und 5 Regionen gegen Code 1eff0ab1; 13 Bahnhofpläne ändern sich, je um wenige Pixel an diesen Punkten. Abgenommen davon: Aarburg-Oftringen, Cornaux, Ins, Kerzers, Neuchâtel, Travers, Zofingen. **Dagegen:** Basel HT5 0 → 1 (1739/404): dort sind die Linien gleich, nur die Zuordnung liest anders.
- Urteil: offen 60 → 51 geeicht, 17 ungeeicht (gegen v234), behoben 10. Falsch 1 = Basel 1739/404 (oben), daraus auch Sperre SP2 Basel (HT5 381 → 389); SP3 Olten wie bisher. Prüfstand rot mit denselben sieben GE-Zeilen «osm_ab30» wie in v234.
- **Thun** (abgenommen, Handplan) änderte im GitHub-Lauf auch: Überstand am Prellbock bei 502/158 und 1094/182 weg. Er fehlte in der Freigabe, darum zeigte v235 noch das alte Thun. Daniel hat am 24.12. 16:21 zugestimmt (Karte), seit 16:22 steht das neue Thun auf der Seite v236 (ergebnisse 1b419328, nichts mehr von Hand einsetzen). Falle: der Vergleich der 141 Pläne enthält Thun nicht (Datei, nicht aus Code).
- Pins «behoben» (v235): c3s3, ji58, t8hd, 1n5e, tnvp, j57v; aus der Inventur auch afkt und e003. Offen: ce8r (Solothurn, 90° an 1445/366), gehört nicht zu dieser Fehlerart.
- Rest T0 ausserhalb Basel/Bern: Portale, Weichen-Orte.

### 24.12.2026 – T0 Chat 21: Fahrwege ausserhalb Basel/Bern (Code a898887a; ergebnisse 035da376, Seite v234 am 24.12. 14:05)
- Von den 16 gemessenen Stellen waren 15 falsch gelesen, die Prüfung ist berichtigt (REGELN Kopf ID/HT: kurze Stücke, kurze Verbindung zwischen zwei Weichen, Richtung über 15 px). Olten: alle vier Verbindungen sind gezeichnet und stimmen mit OSM. Wirklich falsch war nur Bevaix (Regionalplan, Anschluss auf der falschen Seite), behoben in der Typvorlage.
- REGELN 1.21: ein Perrongleis ist beidseitig dick bis zum nächsten Personengleis angebunden (Aarau 1/6, Solothurn 3/5/6, Konolfingen 4/6, Neuchâtel 6/7, Ins 1, Sagliains, Zweisimmen 805 und weitere). Nur die Dicke ändert, keine Ebene. Ein Abstellgleis mit Nummer zählt erst ab 25 m am Perron als Perrongleis (Konolfingen Gl. 1 schwarz, Zweisimmen Gl. 4 bleibt).
- REGELN 1.14: Aarau Gl. 6 West Prellbock gerade am Fuss der Schräge; ein schwarzer Pfeil am gleichen Gleis wie ein beschrifteter Streckenabgang fällt weg (Giesshübel 713, Chamby 114, Le Landeron, Les Hauts-Geneveys, Riedbach). Rossinière: Stumpen statt zweiter Verbindung (Eintrag aus osm_luecken.json gestrichen).
- Kontrolle: 141 Pläne neu gegen main 3d47f530, 25 ändern sich, 4 davon nur in der ID-Schicht. Auf der Seite zu sehen: Aarau, Solothurn, Konolfingen, Zweisimmen, Chamby, Giesshübel, Klosters Platz, Regionen Vereina/SZU/MOB/Neuchâtel, Basel, Bern und von den abgenommenen nur Neuchâtel, Ins und Bevaix (Regionalplan; die Seelinie rückt dort bis 50 px von 7174). Gemessen weg: Olten HT1 2 → 0, Les Hauts-Geneveys HT5 2 → 0, Region Neuchâtel HT5 1 → 0. **Dagegen:** Basel HT2 3 → 5, dort wird nur die Dicke anders gelesen, die Linien sind gleich (gehört zu BB1).
- Nachtrag nach dem ersten GitHub-Lauf (93bf60b1): Bern, dicke Schräge begann an einem dünnen Gleis (REGELN 1.21); doppeltes Portal in Bern und Aarau West weg (REGELN 2.5). Sperren SP2 Montreux, Zweisimmen, Region MOB (GG/GT) kommen davon, dass dünne Linien jetzt dick sind; die Lage ist gleich.
- Falle: `next(iter(ids_))` in der Kreuzungsanlage gab der ganzen Schrägen einen zufälligen Way, die Kreuzung Montreux 475/218 galt dann als grundlos. Jetzt Teilstücke wie bei der geraden Kette (REGELN Kopf ID).
- Urteil: offen 79 → 60 geeicht, 22 → 17 ungeeicht (gegen v233), behoben 34. Neu falsch 3, alle in Basel/Bern (BB1): Basel HT2 438/610 und 934/533, Bern GS 1088/600 (Linien wie in v233, nur die ID-Zuordnung wechselt). Sperren SP2 Basel, Bern, Montreux, Zweisimmen, Region MOB, SP3 Olten; Daniel vor der Freigabe gesagt (ausser Bern GS, erst im letzten Lauf), Freigabe 24.12. 14:03 (Karte).
- Falle: ein seite-Lauf kann noch alte Pläne enthalten (9658465c hatte den alten Bern-Plan). Vor dem Veröffentlichen den letzten Lauf abwarten und gegen den gezeigten Stand vergleichen.
- Pins «behoben» (v234): 70oo, hfit, cefp, lhm4, klgm, k4qi, 595a, fuyq, gojt, nycu; aus der Inventur auch 6gk4, e070. Offen: r9xv (Weichenseite, 0,6 m in OSM), dmr7 (Bild der Kreuzungsweiche, IDEEN_REVIEW), obvq/e058 (Abstand Solothurn), e065 (Olten, Handlinie), chat01dez-b, chat01dez-c, chat02dez-a.

### 25.12.2026 – Reste aus RG1 ohne Meterspur (Rückfrage Daniel 25.12. 12:48 zur Restliste; Freigabe 25.12. 14:40 und 21:46, Seite v246, main 9b71d9cf, ergebnisse 4a0466c)
Regeln: REGELN 3.2 (Planfenster-Dateien, Fenster bis zur Mündung), 4.7 (Anschluss mit Pfeil, Abstand und Reihenfolge der Anlagen).
Ursache: den neuen Bahnhöfen fehlte `<b>_fenster.json`, die Strecke zeichnete Weichen des Bahnhofs nochmals oder am falschen Ort.
Ändert: Region Olten, Region Neuchâtel, Solothurn (Fenster endet an Solothurn West), Biel, Luterbach-Attisholz. Alle anderen Pläne gleich.
Weichen-Register Olten und Neuchâtel: keine offene Stelle (HT8/HT9). Oensingen, Weg Solothurn – Balsthal bleibt dünn (nur Güterverkehr, Daniel 25.12., REGELN 1.21).
Baut auf dem Stand «Grosse Abstände» (c4e8d19) auf.
Sperre SP2 (Region GP 2→3, Neuchâtel GP 0→1 und HT7 1→2, Solothurn GG 3→4) von Daniel am 25.12. 21:46 freigegeben: kleine Pfeile Hägendorf und Mett, Brücke Lengnau, Abstellgleis Solothurn unverändert.
Falle: `lauf.py` und `region_lauf.py` rechnen in festen Ordnern unter /tmp, zwei Stände nie gleichzeitig ohne eigene Ordner rechnen.

### 25.12.2026 – Grosse Abstände und Zwischengeraden in den neuen Teilen (Auftrag Daniel 25.12. 10:24; Freigabe 25.12. 12:36 und 14:40, Seite v244, main 62eb01ab, ergebnisse 42936e78)
Grenchen Süd, Luterbach-Attisholz, Wangen an der Aare, Langacher, Mägenwil, Baden: Doppelspur 1 Ebene. Regeln: REGELN 1.4, 2.4, 2.14, 3.2, 4.5.
Ursachen: Spurwechsel aus mehreren OSM-Stücken als eigenes Gleis, vom Ausschnitt zerschnittene Spurwechsel, kein Zurückrücken hinter dem Perrongleis.
Der Schalter `doppelspur_wechsel` (nur Linien-Regionen) entfällt, die Regel gilt überall. Baut auf Pins Runde 1 (199145e7) auf.
Falle: `lage` in veroeffentlicht.json immer mit Zahlen füllen; mit {} schützt nichts die veröffentlichte Lage, die Suche kippt sonst den ganzen Plan.
Sperre SP2 (Killwangen GS 2→4, GG 18→22; Neuchâtel GE 2→4) von Daniel am 25.12. 14:40 freigegeben: OSM-Kreuzung Baden Ost, Weiche Mägenwil, Brückenflügel Lengnau.
Falle: vor der Freigabefrage urteil.md lesen, nicht nur die Inventur.
Falle: neue Eingaben für Region Olten/NE kommen aus `region_erweitern.py`, der Regionenlauf überschreibt die Werkstatt.

### 27.12.2026 – RG4: Pläne Olten und Killwangen bis zur gemeinsamen Naht (Auftrag Daniel 27.12. 10:10, Umfang «Passt so» 11:11, Freigabe 11:12 «Alle neuen Pläne darfst Du veröffentlichen ausser es hat erfundene Gleise und topologische Fehler», Seite v257, main e2aa5711, ergebnisse daae7c9)
- Olten bis Rupperswil und über Suhr bis Lenzburg (`werkstatt/olten/erweiterung_lenzburg.json`), Killwangen bis Wildegg, Brugg, Othmarsingen, Hendschiken. Naht: 640 Rupperswil – Wildegg, 650 Lenzburg – Gexi.
- Regeln: REGELN 0.8, 1.4, 1.13, 1.20, 1.27, 2.3, 2.4, 2.5, 2.7, 2.12, 3.2, 3.6, 4.5, 4.7, 4.10, 4.15 (Kennzeichen RG4).
- Betriebspunkte ohne OSM-Knoten: Gexi; «Brugg Süd» und «Brugg West» sind beschreibende Namen von Claude, keine SBB-Namen (REGELN 3.4).
- Suhr zeichnet die WSB wie Oensingen und Niederbipp (REGELN 2.12, Daniel 27.12. 11:44 «Ja, wie in Oensingen»); seit der Erweiterung Neuchâtel braucht es dafür keinen Override-Schlüssel mehr.
- Falle: Abgänge am Planrand brauchen den Knoten nach aussen (`aus`), sonst findet verkettung.py den Nachbarn nicht oder den falschen (Langacher stand quer). topologie.json nach jedem vollen Lauf lesen: HT8b zeigt fehlende Weichen, die im Bild kaum auffallen.
- Falle: nach jeder neuen Schema-Regel alle 270 Bahnhöfe gegen den Code der veröffentlichten Seite rechnen; so kamen Solothurn (falsche Kreuzung), Däniken und Rothrist (abgenommen) ans Licht.
- urteil.md meldet 14 «falsch», alle angesehen: Fehlalarme oder wie v256 (Bern DKW 713/182, Planrand 650, Portale Vereina).
- Der Lauf «seite» braucht jetzt rund 56 Minuten, Zeitlimit darum 90.
- Nachtrag nach v257 (Fund Thread Neuchâtel): in v257 fehlen zwei Nebengleise in Yverdon (OSM 79752571…, 79761190…) und eines in Biel (146660115, 1346435700…), ohne Pfeil. Ursache war `_fuehrt_weg` (REGELN 3.6, dicht am Streckengleis); jetzt erst ab `DICHT_LANG_M` 340 m. Yverdon hat wieder alle Gleise, Biel ist gleich wie v256, Brugg gleich wie v257. Seit v258 auf der Seite (28.12. 02:10).
- Falle: der Stationsvergleich muss `--hauptgleise` je Bahnhof mitgeben (region_*.json `bahnhoefe`, region.json `optionen_je`), sonst rechnet er Yverdon, Biel, Däniken, Olten Hammer, Aarau, Oensingen, Montreux, Zweisimmen falsch. Danach auch die OSM-Nummern (`data-w`) alt gegen neu vergleichen: fehlende Nebengleise meldet keine Prüfung. Bern, Hägendorf und Turgi verlieren nur Nummern, keine Gleise.
- Reste: IDEEN_REVIEW «Reste aus RG4».

### 27.12.2026 – Regionalplan Neuchâtel: Kallnach–Lyss–Busswil und Payerne–Yverdon (Auftrag Daniel 27.12. 10:10, Freigabe 27.12. 11:12, Seite v256, main 253b53b6, ergebnisse 832844b)
Eingaben: `werkstatt/ne/erweiterung_lyss.json` und `erweiterung_broye.json` (mit `aeste`) über `region_erweitern.py`. Neue Bahnhöfe Lyss, Busswil, Studen, Aarberg, Payerne,
Corcelles, Cugy, Estavayer-le-Lac, Cheyres, Yvonand, Yverdon-les-Bains; Anschluss in Brügg, Kallnach, Avenches/Domdidier und Grandson. Beide Ringe schliessen sich.
Regeln: REGELN 1.6, 1.14, 1.21, 1.27, 2.4, 2.6, 2.12, 3.6, 4.15, HT8b. Keine Ausnahme, kein neuer Override-Schlüssel, keine Handlinie.
Andere Pläne nebenbei: Knubbel an Pfeilen weg (Hägendorf, Oensingen, Solothurn, Bern), lose Stücke weg (Filisur, Wettingen), Depots Samedan und Montreux ruhiger, Brügg nennt «Bern» statt «Lyss».
Prüfung lokal gegen main c4f85a5: Inventur 47 → 46. Zwei neue Meldungen sind Fehlalarm: Montreux GE (Abgang der 121 mit Schild), Yverdon HT3/GS (Weichen 930922292
und 930922268 liegen 10 m auseinander und stehen im Plan als ein gemeinsames Stück vor Gl. 3, wie OSM; OSM führt dort die Ways 79760629 und 1190923020 zwischen denselben zwei Knoten).
Falle: `netz_lage.py` für Neuchâtel stürzte im Workflow «seite» dreimal ohne Log ab, immer auf Rechnern mit AMD EPYC 9V74. Stelle seit Lauf 253b53b6 bekannt: Segmentation fault
in `numpy.linalg.lstsq`, aufgerufen über `scipy.optimize.lsq_linear` in `lage_auto.py` (`solve`), nur zeitweise auf diesem Rechnertyp. Der zweite Versuch lief durch; Ursache seit 31.12. bekannt und behoben, siehe Nachtrag 31.12.
`region_olten_lauf.py` holt einen Abbruch durch ein Signal jetzt einmal nach, schreibt die Aufrufstelle ins Log und macht den Lauf rot, wenn der Regionalplan fehlt.
Falle: Regeln für neue Bahnhöfe änderten zuerst Bern (Ziel «Lyss» weg), Filisur (Prellbock auf der 915), Solothurn (loses Ende an der DKW) und Glion (Depot an der Schiebebühne weg); nur der Vergleich aller Bilder zeigte es. Reste: IDEEN_REVIEW «Erweiterung Neuchâtel».

### 26.12.2026 – Abstände am Schluss kontrollieren (Frage Daniel 26.12. 22:25, Filisur 22:29, Freigabe 27.12. 10:06, Seite v255, main c4f85a5, ergebnisse b19debb)
- Antwort auf die Frage: ja, der Zeitpunkt war falsch. Abstände wurden früh festgelegt und nach dem Zeichnen nie nachgeprüft. Regeln: REGELN 1.5, 2.10, 2.16.
- Noch zu eng, weil kein Platz: Prellböcke Aarau (3 px) und Basel (5.8 px); Schrägen Basel, Bern, Solothurn siehe IDEEN_REVIEW.
- Falle: im ersten Lauf «seite» brach `netz_lage.py` für Neuchâtel auf dem Runner still ab (region_ne.json «ok: false», leeres Log), der Lauf blieb grün und die
  Seite enthielt einen alten Regionalplan. Neu gestartet lief er durch. Vor dem Veröffentlichen region_ne.json und region_olten.json auf «ok» prüfen.
- Falle: eine zusätzliche Bedingung in `spurplan_warp` verschiebt auch unbeteiligte Weichen (gleich gute Lösungen kippen), darum «nach» erst nach der Lösung.

### 27.12.2026 – RhB bis Landquart, Chur und Thusis (Auftrag Daniel 27.12. 10:10, Freigabe 27.12. 11:12 «Alle neuen Pläne …», Seite v257, main e2aa5711, ergebnisse daae7c9)
Konfig `regionen/vereina` erweitert: Klosters – Landquart, Filisur – Thusis – Chur, Landquart – Chur (Perimeter REGELN 4.10). SBB-Normalspur in Chur und Landquart fehlt, Arosa und Disentis nur angedeutet.
Neue Regeln: REGELN 2.1 (Rhäzüns, Untervaz-Trimmis, Rothenbrunnen), 3.6 (Chur), 4.15 (Kette kehrt um, Landquart; Linie 910 in zwei Teilen, Klosters), dazu 1.22, 1.27, 1.30, 3.4. 155 Bahnhöfe der anderen Regionen rechnen gleich.
Lagesuche zählt Kreuzungen ohne Grund (REGELN 4.15): bei −75° kreuzte in Sagliains ein Nebengleis zwei andere. Die Suche der Region dauert rund 20 von erlaubten 25 Minuten, die Startlage in `veroeffentlicht.json` ist nachgeführt.
Planrand: Abgang rückt neu bis einen Gleisabstand auf die Rasterrichtung (REGELN 4.5), damit sind die Haken Samedan – Pontresina und Lengnau – Moutier weg; Regionalpläne Olten, Killwangen, MOB, SZU gleich. Startlage Sagliains neu -45 (Unruhe 467 statt 487, im Bild geprüft).
Lose Pfeilspitze Chur Gl. 37 und schräge Perrons am Halt Malans behoben (REGELN 1.13, 1.17). Mitbetroffen: Biel (zwei lose Pfeile schliessen an), Oensingen (gleiches Bild); alle übrigen geprüften Bahnhöfe gleich.
Falle: Chur läuft mit `--hauptgleise` (region.json `optionen_je`), beim Einzelrechnen mitgeben. Reste: IDEEN_REVIEW «Reste aus RhB» (h).

### 26.12.2026 – Region Vereina bis Davos, Filisur, Bever, Samedan, Scuol (Auftrag Daniel 26.12. 18:50, Freigabe 26.12. 22:27, Seite v254, main e954db5, ergebnisse 7c28d02)
Konfig `regionen/vereina` erweitert (Linien 915, 940, 959, 960; Perimeter REGELN 4.10). Der Ring Klosters – Davos – Filisur – Bever – Sagliains schliesst sich, Bever wie OSM.
Cinuos-chel (Daniel 26.12. 22:29): ein Gleis zu viel wegen eines doppelten OSM-Punkts hinter der Weiche 12, behoben (REGELN 2.1), wirkt bei 210 Bahnhöfen nur dort. Samedan breit: IDEEN_REVIEW (f).
Neue Regeln: REGELN 1.27 (`_gerader`), 2.4 (zwei Ketten durch eine Kreuzung, wirkt nur in Samedan), 4.5 (a–d). Olten, SZU, Killwangen, MOB rechnen im Regionalplan byte-gleich; Neuchâtel nur Biel – Nidau (kleiner Knick weg, 4.5 c).
Betriebspunkte ohne OSM-Knoten (REGELN 3.4): Bergün/Bravuogn; «Anschlussgleis KMA Davos» (bis 27.12. «Anschlussgleis Davos Platz»): Kehrichtmehrzweckanlage der Gemeinde Davos, Clavadelerstrasse 4, 50 m neben dem Gleis (Gebäuderegister); Siedlungsabfall fährt per Bahn nach Untervaz (Abfallkalender 2023), Wikipedia nennt dort das Anschlussgleis zur Kehrichtumschlaganlage. Nicht Gredig & Co. AG (BAV-Liste 2022, Davos Platz): Hofstrasse 9a liegt am Stumpengleis 116881123 im Bahnhof, dort klein angeschrieben (REGELN 4.17, Daniel 27.12. 22:03).
V3/S1/S2 bei Davos Dorf und Scuol-Tarasp sind Fehlalarm (Halt dazwischen), P1 Davos Dorf auch (Perron der Bushaltestelle). Reste: IDEEN_REVIEW «Reste aus RhB».
Urteil v254: 3 falsch (Samedan 2 Kreuzungen im Depot, Daniel vor der Freigabe gesagt; Filisur Way 690318951, kommt mit der Runde «Abstände»), 3 Portale ungeeicht (REGELN 2.5, IDEEN_REVIEW g); Klosters Platz und Sagliains nur andere Zielnamen.

### 26.12.2026 – Neun neue Pins, Biel und Killwangen (Auftrag Daniel 26.12. 19:53, Freigabe 26.12. 22:24, Seite v253, main 5e32ce9, ergebnisse 2858f41)
- Biel (REGELN 1.3, 1.13, 1.14, 1.21, 2.4, 2.10, 3.6): Gl. 8 und 28 durchgehend, Gl. 80/81 mit eigener Ebene, Linie 50 – 2 gerade durch die DKW 1603570836, Gl. 81 endet vor der Linie 225. Killwangen 1219183231: Klammern der DKW in den stumpfen Winkeln.
- Pins 6aoa und 128a: Pfeile stimmen, die Gleise 11–16 des RB liegen zwischen der Linie 265 und der Stammlinie 410, die Kreuzung liegt schon im Tunnel.
- Biel Ost: die gegenläufigen Schrägen kreuzen jetzt zwischen Gl. 4 und 5 wie in OSM (Ausrichtung der Kette an einer anderen DKW), das dicke Gleis reicht bis zur Schräge (auch Wettingen, Basel).
- Lokale Prüfung gegen v252: 0 neu falsch, 3 behoben (Bern GS, Basel HT5, Biel HT3). SP2 Bern GQ 0→1, GG 31→32 und Basel GQ 4→5: Querabstand der neuen 60°-Schrägen (36 statt 24 px, 17 statt 24 px), vorher S-Bögen.
- Alles allgemein im Code, kein Schalter, keine neue Handangabe. Nebenbei ruhiger: Bern, Basel, Aarau, Gorgier, Travers, Hägendorf; Solothurn nur die DKW-Klammer.
- Falle: Pläne von Bern/Basel lokal nur mit SBB_PO (perronoberflache.geojson.gz aus dem Release) vergleichen, sonst andere Perrons als auf der Seite. Vauseyon rechnet nur über lauf.py und zeigte eine Stufe, die alle anderen Pläne nicht hatten.

### 26.12.2026 – RG3 Meterspur Biel – Ins (Auftrag Daniel 26.12. 18:50, Freigabe 26.12. 20:02, Seite v252, main da0879b, ergebnisse 6a2dda7)
Linie der asm im Regionalplan Neuchâtel, 6 Bahnhöfe und 8 Halte, angeschlossen in Biel Gl. 11 und Ins Gl. 11. Regeln: REGELN 1.6, 1.25, 2.5, 2.12, 4.5, 4.9.
Eingaben: `werkstatt/ne/erweiterung_seeland.json` mit `region_erweitern.py` (neu: «spur», mehrere Nähte). Alle anderen Pläne zeichengleich.
Falle: `lauf.py` braucht lokal den Ordner /tmp/spurplan_lauf, sonst nimmt der Regionalplan still alte Fassungen.

### 26.12.2026 – Biel: neun Pins, Gleisdreieck bis Brügg, Meterspur (Freigabe Daniel 26.12. 09:40, Seite v249, main 31772664, ergebnisse 8480ca2)
Pins 3i05, 3xwr, 6iz2, 7ahh, 9rx8, r20m, s8tm, zcmv «behoben». Regeln: REGELN 1.10, 1.13, 1.14, 1.17, 1.21, 2.5, 3.6, 4.7.
Meterspur Biel, Oensingen, Niederbipp (REGELN 2.12), Brügg im Plan Neuchâtel (REGELN 4.10). Bis Ins: nur Idee.
Inventur 52 → 50. Prüfstand rot wie bisher (osm/unterwerfung a30/a60). Brücke Lengnau nach Rückfrage Daniel 26.12. 16:31 (Pin 7ahh, REGELN 2.5) länger: Freigabe 18:48, Seite v251, main 47a5c705, ergebnisse 71ef549; Flügel zählen nicht mehr als Gleis (GE/HT7 dort weg, Inventur 44).
Gleisdreieck nach Rückfrage Daniel 26.12. 09:38 fertig gezeichnet (Freigabe 26.12. 15:58, Seite v250, main 39a88ac9, ergebnisse 8a8206b), Pin 6zb2 «behoben».
Regeln: REGELN 1.10, 1.14, 1.21, 2.3, 2.5, 4.5, 4.13. Inventur 50 → 46. Ausser Biel ändert nur Aarau (Pfeil statt Prellbock, REGELN 1.14).

### 26.12.2026 – Pins Runde 3 (Freigabe Daniel 26.12. 09:40, Seite v248, main 182c3b38, ergebnisse 2309d03)
Pins g8tc, w5d1, 4jy2, p1wq, 2nht, gnmh, czbp, 227n, i06s. Regeln dazu: REGELN 1.4, 1.17, 2.5, 2.13. Skizzen: Ordner pins_runde3.
Von 166 Bahnhöfen ändern sich nur Baden, Turgi, Killwangen-Spreitenbach, Zweisimmen, Konolfingen, Aarau, Glion und Sagliains (wenige Pixel).
Grundprüfung GE kennt den Rand der Schiebebühne (REGELN 2.13, `data-buehne`).
Urteil gegen v247: GE Dietikon nur verschoben (alt), SP2 Aarau GG 6→9 (gerundete Weichen, im Bild gut), SP2 Konolfingen HT5 2→3 (Fehlalarm: die DKW auf Gl. 3 liegt 3 px
neben dem Knoten), PT1/PT3 Heitersberg Ost (IDEEN_REVIEW, Reste aus RG2 g).

### 25.12.2026 – Pins Runde 2, Depot Giesshübel ganz gezeichnet (Entscheid Daniel 25.12. 14:36, Freigabe 25.12. 21:47, Seite v247, main d7a5a910, ergebnisse 5e9e6237)
Pins hlj0, cq70, gedh, hyhv, cq8y. Regeln dazu: REGELN 1.4, 2.4, 2.5, 3.6 und Abschnitt 6 «Schalter je Ort». Es ändern sich nur Zürich Giesshübel und der Regionalplan SZU.
Falle: `d_lim` 160 lässt die Linie 713 schräg abgehen, die Lagesuche dreht dann Selnau; mit 180 bleibt sie waagrecht.
Urteil lokal gegen v245: neu falsch 0 in SZU, SP2 region_szu GQ 3→4 (Fächer). Alle 165 anderen Bahnhöfe gleich.

### 25.12.2026 – Pins Runde 2: Pfeile fertig zeichnen (Freigabe 25.12. 14:40, Seite v245, main 18746f48, ergebnisse 668f6e56; MOB, Vereina, Killwangen, Basel und Bern erst mit v246)
Pins 82zv, m8gc, 7klq, qzx5. Regeln dazu: REGELN 1.7, 1.20, 1.24, 3.6.
Mitbetroffen: Baden Oberstadt (3.6), Nummern in Bern, Däniken, Kerzers und Sagliains (1.20).
In v245 fehlen MOB, Vereina, Killwangen, Basel und Bern: der erste Lauf `seite` nach einem Push nimmt alte Regionen. Sie kommen mit v246. Falle: vor dem Veröffentlichen `seite/plaene/region_*.svg` mit `region_*/region.svg` aus dem Lauf `regionen` vergleichen.
Urteil: neu falsch 0. SP2 Aarau HT1 2→4 (Weichen gezeichnet, nur rund 29 px verschoben), GQ 0→1 und Region Olten GG 15→16 im Bild angesehen, kein sichtbarer Fehler; SP3 Olten wie vorher.

### 25.12.2026 – Pins Runde 1: klare Fehler (Auftrag Daniel 25.12. 06:46 «Drei Runden nach Ursache»; Freigabe 25.12. 12:11, Seite v243, main 199145e7, ergebnisse 3a78ec8f)
Pins es9y, gvea, gel1, yu7h, 7ala, 8ne5, 49e3, rap4. Regeln dazu: REGELN 0.8, 1.13, 1.20, 1.22, 1.24, 2.14.
Mitbetroffen: Würenlos, Sagliains (1.24 f), Baden, Klosters Selfranga (2.14), Biel (1.20), Namen in MOB, Killwangen und Avenches (0.8).
Alle übrigen der 187 gerechneten Bahnhofpläne sind gleich wie v242; Inventur und Urteil ohne neue falsche Stellen.
Rückmeldung Daniel 25.12. 10:24: Montreux Abgang Glion braun (1.22), Bern ohne Portale an der Perronhalle (2.14); grosse Abstände in den neuen Teilen: Thread Killwangen.
Falle: Dicke und Farbe erst beim Zeichnen ändern (`_dick24`, `_duenn24`), nicht die OSM-Tags, sonst wechselt die Schichtung (Lenk verlor so ein Gleis).
Falle: lokal braucht Region Olten `ergebnisse/solothurn` und Region NE `ergebnisse/neuchatel` im Arbeitsordner, sonst fehlt der Regionalplan bzw. meldet HT8b falsch.

### 25.12.2026 – RG2: Region Killwangen, erste Fassung (Freigabe Daniel 25.12. 06:45, Seite v242, main 16acf52a, ergebnisse 169d119d)
Neu `spurplan/regionen/killwangen` (Turgi–Baden–Wettingen–Killwangen-Spreitenbach, Mägenwil–Heitersberg, Mellingen–Baden Oberstadt, Würenlos).
Der Knoten Killwangen ist aus zwei Betriebspunkten zusammengesetzt, darum in region.json `perimeter` und `betriebspunkte`.
Regeln dazu: REGELN 1.27, 1.30, 2.4, 2.5, 2.6, 2.15, 3.2, 3.4, 3.6, 4.10, 4.15 (Vermerk RG2). Reste: IDEEN_REVIEW «Reste aus RG2».
Gegen v241 ändert sich kein anderer Plan (Vergleich auf ergebnisse). Urteil: neu falsch 3, alle Killwangen: GE am Planrand (Fehlalarm) und zwei Knubbel ≤ 1,2 px².
Sperren SP1/SP2 kommen davon, dass die Region neu ist (Basis 0), SP3 Olten wie v241. Prüfstand rot wie v241.
Falle: eine neue Region zuerst mit «regionen» auf dem Branch rechnen (Eingabe region), dann main: ohne `region_<r>.svg` auf ergebnisse bricht bauen.py ab.

### 24.12.2026 – Hinweise k6rc, lotw, 6dso, gipm (Daniel nach v231/v232) (Code 3d47f530; ergebnisse 2c4600e4, Seite v233 am 24.12. 11:42)
- **Zweisimmen (k6rc):** zwischen Gl. 6 und 7 nur noch ein Gleisabstand Luft (REGELN 1.4); Kreuzungsweiche unter Gl. 8 gerade (REGELN 2.4).
- **Pfeile (gipm):** Pfeil erst bei grossem Gleisfeld oder sehr langem Anschlussgleis (REGELN 3.6). Montreux und Zweisimmen sind dadurch ausgezeichnet,
  Pfeile bleiben an den Depots Montbovon und Montreux Ost.
- **Chamby (lotw):** 532529613 ist ein Stumpen am Perron, aus der Lückenliste gestrichen (REGELN 1.7/TG1).
- **Montreux (6dso):** kein Tunnelportal, wenn das Gleis im kurzen gedeckten Stück endet (REGELN 2.5); gleiche Regel nimmt falsche Portale in Rochers de Naye,
  Château-d'Oex und Solothurn weg.
- **Lagesuche:** veröffentlichte Lage nur ab 20 Punkten verlassen (REGELN 4.15) – Montreux kippte, die Linie 120 bekam einen Haken.
- **Urteil:** neu falsch 0, offen 110 → 108. Sperre SP2 Zweisimmen/Region MOB: G0 «GG» 3 → 6 bzw. 3 → 4 (mehr ausgezeichnete Gleise laufen an Weichen kurz deckend).
  Ungeeicht: Portal Montreux 389 m (PT1/PT3) liegt im breiteren Plan rund 45 px neben der OSM-Stelle. Pins k6rc, lotw, 6dso, gipm «behoben».
- **Rest:** Giesshübel Gl. 6 (Way 110676792, rund 200 m Stumpen) bleibt Pfeil: Teil des grossen Depotfelds, das Planfenster schneidet es.

### 24.12.2026 – T0 Chat 20: Kreuzungen ausserhalb Basel/Bern (Code e8a2f11; ergebnisse e2b1228, Seite v232 am 24.12. 10:11)
- REGELN 2.3 (Weiche vor dem Ebenenwechsel): Aarau Ost, Bern. REGELN 2.4 (Kreuzungsweiche: flachere Linie gerade durch, steilere als Schräge): Giesshübel, Zweisimmen mit Symbol. REGELN 2.6 (Abgang neben der Abstellgruppe): Konolfingen.
- Messung berichtigt: Olten K134 (617746807) ist eine echte Kreuzung zweier Handlinien; HT7 liest für Aarau West die ID-Schicht (REGELN Kopf HT7).
- GS ohne Basel/Bern: Konolfingen 2 → 0, Aarau 1 → 0, Giesshübel 2 → 0, Region SZU 1 → 0, Olten 1 → 0; Bern nebenbei 4 → 2. SP2 Giesshübel HT1 (Weiche 1263316902) wieder 0: ein schwarzes Stück lag unter dem grünen Gleis.
- 134 von 141 Plänen byte-gleich; geändert Konolfingen, Aarau, Giesshübel, Zweisimmen, Montreux (nur Symbolfarbe), Bern, Olten (nur ID-Schicht). Kein abgenommener Bahnhof.
- Falle: wird ein Knotenplan breiter, kann der erste Bahnhof danach im Regionalplan um einen Gleisabstand kippen (Saalsporthalle, 2 Haken T6). Seit heute entscheidet der Abgang, nicht der Rundungsrest (REGELN 4.5). Die Zählung je Bahnhof zeigt das nicht, darum immer die Regionen rechnen.
- Urteil: offen 104 → 83, behoben 21, neu falsch 0. Sperren SP2 Aarau, Konolfingen, Region Olten, Region SZU, Giesshübel (GT/GG/GP: Ebenenwechsel stehen jetzt einzeln, Gleisstücke überlappen, ein Pfeil neben einem Gleis); Daniel vor der Freigabe gesagt, Freigabe 24.12. 09:47 (Karte). SP3 Olten wie bisher.
- Rest: Giesshübel Depotgleis 6 (Way 110676792, Stumpen rund 200 m) endet mit Pfeil statt Prellbock; gehört zur Pfeil-Regel aus Pin gipm (Daniel 24.12.).
- Pins 3d6h, b3j5, cq8y, qdtv «behoben» v232.
- Aus der Inventur: 3d6h, e006, 64hb, wvrp, 8pv2, e068, b3j5, cq8y, qdtv. Unterführungen Rothrist (e013, e020, chat01dez-a) und Aarau West (e066) mit Portalen von Daniel am 24.12. 09:53 bestätigt, auch aus der Inventur.

### 24.12.2026 – Nachbessern nach v230, Rückmeldung Daniel 06:13 (Code 3cc42e87; ergebnisse 5c28016a, Seite v231 am 24.12. 09:46)
- REGELN 1.7, 1.14, 1.30, 3.6, 4.12: Stumpen in Bern und Aarau enden gerade, Cornaux ohne Knubbel, Zweisimmen sechs und Montreux ein kurzes Gleis ganz gezeichnet, Montreux 121 bleibt ohne Knick. Schilder weichen nicht mehr auf Gleise aus (die Prüfung im Code lief vorher leer; sichtbar in Montreux 121, Solothurn 415).
- Urteil: neu falsch 0, behoben Bern HT4. Sperren SP2 Montreux/Zweisimmen/Region MOB: Linie 120 steigt in Zweisimmen in drei Stufen zu Gl. 6, ein Depotpfeil mehr in Montreux; Daniel vor der Freigabe gesagt, Freigabe 24.12. 09:46 (Karte). SP3 Olten wie bisher.
- Pins u13h, 6dso «behoben» v231.
- Bewusst Pfeil geblieben: Montreux Depot und Verbindungsgleis 82 m (ausgezeichnet wurde der Plan unlesbar).

### 24.12.2026 – T0 Chat 19: Lose Enden, Rest Ursache A ausserhalb Basel/Bern (Code 813c7e26; ergebnisse 53cfbf51, Seite v230 am 24.12. 06:12)
- REGELN 1.14, 1.30, 2.5, 2.12: Zweisimmen Gl. 6/7 an die MOB angeschlossen, Lenk beide Verbindungen wie OSM, Chamby 114 und Giesshübel 713 ohne doppelten Pfeil, Selfranga Pfeil, Les Avants Prellbock am Gleisende, Cornaux Überstand weg, Giesshübel Depot mit Prellböcken/Pfeil. Aarau, Bern, Basel: Stumpen statt Pfeil auf das Nachbargleis.
- Urteil: offen 123 → 103, behoben 20, neu falsch 0. Sperren: SP3 Olten wie bisher; neu SP2 Giesshübel HT1 0 → 1 (Weiche 1263316902, 339/224): die Linien an der Stelle sind gleich wie v229, vermutlich ordnet die Prüfung nach dem Wegfall einer falschen Kreuzung (GS 3 → 2) anders zu, nicht bis ins Letzte nachgewiesen. Freigabe Daniel 24.12. 06:12 (Karte, Cornaux abgenommen).
- Prüfstand rot ist alt: G0 meldet lose Enden in sieben Testplänen `osm_ab30_*`, gleich seit 23.12. 10:18.
- Pins iygx, f5qw, l2xy, lotw, q31m «behoben» v230; u13h bleibt offen (Stumpen braun, Prellbock schwarz). e045 und gd0v aus der Inventur, fuyq neu bei «Fahrwege wie OSM».
- Falle: ein Schalter, der überall neu gilt (`pfeil_aussen`), nahm in Bern einen Anschluss weg, weil Regel 47 die Stumpen nicht kannte. Nur das Bild gegen die Seite zeigte es. Reste: IDEEN_REVIEW «Reste aus T0 lose Enden A».
- Nächster Teil: Kreuzungen (Inventur 41, davon Pins 11), eigener Chat.

### 23.12.2026 – T0 Chat 18: Lose Enden, Ursache D (Meterspur) (Code 4a2448a, 412d785, 9b989b0; ergebnisse 9955cc8c, Seite v229 am 23.12. 22:12)
- Meterspur ohne «bezug» im Override kommt aus der Topologie (REGELN 2.12, `_ms_netz`): Bern RBS mit Gl. 21–24, allen Weichen und Prellböcken; Solothurn Gl. 9/10 beidseits verbunden, 9 liegt nach OSM oben; asm nach links. Handangaben `bezug`/`ebenen` gelöscht. Ins (`bezug`) byte-gleich.
- Solothurn RBS: 30 OSM-Gleisstücke (yard) fehlten in `solothurn_meter.json` (Hinweis Daniel 23.12. 21:00), nachgetragen; Depot als drei Pfeile.
- Gegen v228 ändern nur Bern und Solothurn, dort nur die Meterspur. Lose Enden Bern 7 → 2, Solothurn 5 → 0. Urteil: offen 141 → 123, behoben 19, neu falsch 0, 1 neuer Pin (obvq, Solothurn Gl. 3 – von Daniel, nicht vom Code); Sperre nur SP3 Olten wie bisher. Bern-Freigabe Daniel 23.12. 19:12, Solothurn ist nicht abgenommen.
- Pins 1z5a, uyue, 1mgf «behoben» v229; e080 aus der Inventur.
- Falle: Weichenrundung höchstens 5 px auf dem Gegengleis, sonst zählt G0 «Gleis auf Gleis» (> 12 px). hauptgleis.py meldet das nicht, grundpruefung.py auch lokal laufen lassen.
- Nächster Teil (Vorschlag): Rest von Ursache A (Pfeile je Weiche, Überstand am Pfeil, Pfeil auf Nachbargleis).

### 27.12.2026 – PDF-Export der Regionalpläne (Wunsch Daniel 27.12. 19:07)
- Feedback-Seite: Knopf «PDF herunterladen» neben «SVG herunterladen», nur bei Regionalplänen. `feedback/pdf_export.js` schreibt den Plan im Browser als Vektor-PDF (eine Seite, lange Seite höchstens A2: grössere Seiten zeigte das iPhone abgeschnitten, Daniel 27.12. 19:37); `bauen.py` setzt Code und Schrift (`feedback/pdf_schrift.json`, Fira Sans) in die Seite ein.
- Falle: der Export kennt nur die SVG-Elemente der Regionalpläne. Kommt ein neues Element oder Zeichen in die Pläne (z. B. `clipPath`, «≥»), meldet der Knopf den Grund; dann `pdf_export.js` ergänzen bzw. `pdf_schrift.py` neu laufen lassen.

### 27.12.2026 – Anschlussgleise und Betriebspunkte klein angeschrieben (Auftrag Daniel 27.12. 20:12, Freigabe 27.12. 11:12 «Alle neuen Pläne …», Seite v258 am 28.12. 02:10, main 583f4af7, ergebnisse 9d6d95a5 und 69f21b44)
- REGELN 4.17, `kleine_namen.py` (ändert nur Text, Gleise bleiben gleich). Quellen: `netz/betriebspunkte_klein.json` (aus atlas, neu mit `kleine_namen.py --liste`), `netz/anschlussgleise.json` (BAV-Liste Nov. 2022, jede Lage mit der Adresse bei swisstopo geprüft; nicht eindeutige Orte stehen in `_zweck`).
- Falle: die BAV-Liste ist unvollständig. Ein einziger Eintrag beim Bahnhof heisst nicht, dass das gezeichnete Gleis dazu gehört (Davos: KMA statt Gredig).
- Ligerz und Onnens-Bonvillars sind klein, weil atlas dort keinen Bahnhalt mehr führt (Daniel 27.12. 22:19: gut so). Halte ohne Weiche stehen seither gross wie Bahnhöfe (Pin hp4r, REGELN 4.17).
- Mit in v258: Gleisnummern Nidau, Brüttelen, Ins Dorf (REGELN 1.20), Korrektur Yverdon und Biel (REGELN 3.6), KMA Davos und Gredig. Pins 0jwz, 1ikk, yi2l, hp4r «behoben».
- Falle: region_lauf.py ruft netz_lage.py zweimal auf, zuletzt mit `--pruefen`, und dieser Lauf schreibt den Plan. Was am fertigen SVG ändert, muss in beiden Läufen wirken; geprüft wird am region.svg auf «ergebnisse», nicht am Log.
- Falle: der Regionalplan Neuchâtel stürzte in seite zweimal nacheinander ab (Signal 11, AMD EPYC 9V74, auch nach der Wiederholung im Lauf). v258 ist darum aus zwei Läufen zusammengesetzt: Seite 9d6d95a5 (Intel), Texte der vier Linien-Regionen aus 69f21b44; ohne Text sind die Pläne gleich. ergebnisse/seite ist erst wieder vollständig, wenn ein Lauf «seite» durchkommt.
- urteil.md meldet 1 «falsch» (GS Biel 1346435716 × 1346435710): das Gleis fehlte in v257 in der Zählung, die Kreuzung steht seit v256 gleich im Plan; kein neuer Fehler.
- Offen: die übrigen Pins vom 27.12. ab 22:36 (Biel, Biel Mett, Grenchen Süd, Montreux, Sagliains, Brugg).

### 28.12.2026 – Feedback-Seite auf dem Handy: Karte zuerst (Daniel 28.12. 08:26)
- Nur `feedback/seite.html`: unter 900 px Breite ist die Karte 72 % der Bildschirmhöhe hoch; Seitenstand, Planstand und Prüfzahlen stehen zusammen hinter dem Knopf «Angaben» (orange, wenn der Plan veraltet oder eine Vorschau ist). Am Computer unverändert. Pläne nicht neu gerechnet; die Änderung ist direkt in die veröffentlichte v258 eingesetzt.
- Nachtrag gleichentags (Daniel 28.12. 08:47, Tastatur verdeckte das Textfeld): Auf dem Handy steht das Eingabefeld oben in der Karte, die Seite rückt dorthin und der Plan so, dass der Pin zwischen Feld und Tastatur sichtbar ist. Falle: ohne `overflow-anchor:none` schiebt der Browser die Seite mit dem Plan mit.

### 31.12.2026 – Absturz des Regionalplans Neuchâtel auf AMD-Rechnern behoben (Auftrag Daniel 31.12. 22:15)
- Ursache: numpy 2.5.5 (mitgelieferte OpenBLAS) stürzt mit `OPENBLAS_CORETYPE=Haswell` auf AMD EPYC 9V74 und 9V45 in `linalg.lstsq` ab. Unser Code und die Daten sind nicht schuld.
- Beleg: die 374 Gleichungssysteme des Plans einzeln auf GitHub-Rechnern gerechnet, zwei EPYC 9V45, je 40 Läufe: 2.5.5 stürzt 80 von 80 Mal ab, 2.6.0 nie, Ergebnis bitgleich. Auf Intel und EPYC 7763 lief auch 2.5.5.
- Behoben: alle Workflows installieren fest `numpy==2.6.0`. Vor einem Wechsel der Fassung den Lauf «seite» auf einem EPYC 9V74/9V45 abwarten (Rechnertyp steht in `ergebnisse/seite/umgebung.txt`).
- Pläne mit 2.5.5 und 2.6.0 verglichen: Olten und Neuchâtel samt Bahnhofplänen, Anschlüssen und Netzmodellen bytegleich.

### 31.12.2026 – Kleine Pins, nur Text und Farbe (Freigabe Daniel 1.1.2027 09:16, Seite v259, main 24ef5963, ergebnisse 02b15c7)
- REGELN 4.17: Kürzel in kleinen Namen nur wo nötig (Bifang, Schönenwerd Ost, Wöschnau; «Solothurn RM» entfällt), Anschlussgleise grün wie die übrigen Namen. Pins 749m, x7uu, nsyp, n5c8, b15t.
- REGELN 1.20: Brügg Gl. 2/3 und Grenchen Süd Gl. 2 in `netz/osm_luecken.json`. Pins i1c5, tb6d, jurj. Grenchen Süd Gl. 3 fehlt noch: das Gleis ist als Nebengleis gezeichnet (Zeichnung, nicht nur Text).
- REGELN 1.21: Solothurn 415 schwarz und dünn, «Anschlussgleis» statt «Lyss». Pin erj6. Im Bahnhofplan Solothurn steht noch «Lyss».
- Veröffentlicht als v259, 9 Pins «behoben». Der Lauf «seite» lief auf einem EPYC 9V74 ohne Absturz durch (ergebnisse 1e2d10e). Urteil: 0 neue Topologie-Zeilen; «Fehler? Topologie GS 5→6» in Killwangen kam schon im Lauf vom 28.12. (ergebnisse ad8e1f7), also vor den Pins.
- Nebenwirkung von REGELN 1.21: Killwangen Gütergleis 2 Richtung Dietikon ist durchgehend schwarz (vorher nach dem Bahnhof grün).

### 1.1.2027 – Kleine Pins RhB, Farbe, Nummern, Namen (seit 1.1.2027 12:34 auf der Seite, v260)
- REGELN 1.22: Perrons, Nummern, Prellböcke und Pfeile braun in Plänen ohne reine Normalspur; letztes Stück des Dreischienengleises am Planrand braun. Pins lu51, y32x, 4lyt (nur Farbe; die Gleisnummer 1 in Chur steht noch auf der Weiche).
- REGELN 1.21: Stumpengleise dünn in Cinuos-chel-Brail (Gl. 1) und Reichenau-Tamins. Pins n4s1, yvjc.
- REGELN 1.20: Gleisnummer am Gleis des OSM-Haltepunkts. Pin akpj (Saas), dazu Lavin, Zernez, Untervaz-Trimmis.
- REGELN 4.17: Landquart Ried, Chur West und Birr (Region Killwangen) beim Perron statt im Titel. Pin eym5.
- Region Vereina mit gleicher Lage wie auf dem Branch ergebnisse neu gezeichnet: Topologie-, Achsen- und Streckenprüfung ohne neue Befunde.
- Gegenprobe: alle Bahnhofpläne der Regionen Killwangen, MOB, SZU, Olten und Neuchâtel sowie Basel, Bern, Konolfingen, Neuchâtel, Vauseyon und Solothurn bytegleich. Der Regionalplan Olten selbst ist lokal nicht neu gezeichnet.
- Veröffentlicht als v260 (ergebnisse 1ae4b42), 6 Pins «behoben», 4lyt bleibt offen. Urteil: 0 neue Topologie-Zeilen; geändert nur die Regionalpläne Vereina und Killwangen (Name Birr), Olten und Neuchâtel bytegleich. Lage unverändert.

### 1.1.2027 – Kleine Pins, Rest Schrift und Farbe (seit 1.1.2027 17:34 auf der Seite, v261, main ea67ead4)
- REGELN 1.20: Gleisnummern an Halten der Doppelspur (Pin 8kyo Bettlach; auch Pieterlen, Bellach, Solothurn Allmend, Deitingen, Schinznach Bad, Neuenhof, Malans), Seite an der OSM-Lage aller acht nachgeprüft. Chur Gl. 1 neben statt auf der Weiche (Pin 4lyt).
- REGELN 1.21: Gütergleise unter dem grünen Gleis (Pin 3vkg). REGELN 2.10: Prellböcke gleich gross (Pin n9e8). REGELN 4.17: Namen (Pins i7mf, rvjc, nvl4).
- Gegenprobe: von 268 Bahnhofplänen der sechs Regionen ändern 10 (neun nur in der Reihenfolge Schwarz/Grün, Chur die Nummer); Basel und Solothurn bildgleich, Bern, Neuchâtel, Vauseyon, Konolfingen bytegleich. In den sechs Regionalplänen ändern nur Texte, Punkte und diese Reihenfolge; `netz_lage.py --pruefen` ohne neue Meldung.
- Offen: ys5f (Brückensymbol Brugg zu kurz, Regel für alle Drehungen): Zeichnung, nicht nur Schrift.
- Veröffentlicht als v261 (ergebnisse 43d1708), 7 Pins «behoben» (8kyo, 4lyt, 3vkg, n9e8, i7mf, rvjc, nvl4). Urteil: 0 neue Topologie-Zeilen; Sperren SP1/SP3 nur formal (kein Schritt eingetragen). Prüfstand rot wie vorher, Tabelle unverändert. Lage unverändert.

### 1.1.2027 – Kurze Gleise und lose Enden (23 Pins; seit 1.1.2027 22:22 auf der Seite, v262, main cafe515b)
- REGELN 3.6: kurze Reste hinter dem Rand des Datenausschnitts ganz zeichnen, nicht angebundene OSM-Stücke weglassen (`kurze_enden.py`). Die Werkstatt-Ausschnitte von Olten und Neuchâtel sind damit nachgeführt; wiederholbar mit `python3 kurze_enden.py <region_x.json> --daten schweiz_bahn.json.gz`.
- REGELN 1.14, 1.21, 4.7: Pfeil an der Weichenspitze geradeaus, Gl. 1 Lenzburg und Gl. 2 Estavayer angebunden, Vermerk «weiter» nur bei fehlenden Daten.
- Falle: ein Rest darf nur dazu, wenn er nahe am Plan bleibt. Die erste Fassung zog in Brugg ein anderes Gleisfeld herein und legte in Othmarsingen ein Abstellgleis in die Flucht von Gl. 4.
- REGELN 0.8: die Seite eines Haltnamens an Doppelspur prüft auch die Gleise eingesetzter Bahnhofpläne (Schinznach Bad neben Brugg Süd).
- Falle: der geradeaus gedrehte Pfeil (1.14) nahm in Bern zuerst Gl. 8 den Anschluss; gefunden nur im Vergleich mit Bern, darum Basel und Bern immer mitrechnen. Lokal nur mit `SBB_PO` gleich wie auf GitHub; ohne diese Angabe sah der Vergleich einen falschen Pfeil in Bern nicht.
- Offen: siehe IDEEN_REVIEW «Reste aus kurze Gleise und lose Enden».
- Veröffentlicht als v262 (ergebnisse eb66b0e), 18 Pins «behoben». Urteil: 5 «neue» Topologie-Zeilen in Killwangen geprüft, keine echte: vier sind verschobene alte Stellen, Othmarsingen HT3 ist ein Fehlalarm (Way 108961540 verbindet beide genannten Weichen). REGELN 4.17: Lupfig und Birr je beim eigenen Perron. Lage unverändert.

### 1.1.2027 – DKW und Pfeile (19 Pins; Daniels Ja 1.1.2027 21:46, mit Korrektur Untervaz; seit 2.1.2027 13:22 auf der Seite, v263, main d24730b)
- REGELN 1.14, 3.6: Pfeile. Pins s70u, zc15, z2a4, 0h19, rsh2, 2ow4, gx9i.
- REGELN 2.4: Kreuzungen und DKW gerade durch, Weichen auseinander. Pins 61el, pa3m, 0vou, ugc7, m31s, 8dfm.
- Untervaz-Trimmis nach Daniels Hinweis neu: Gl. 5 gerade durch die DKW, Stumpengleis eine Ebene tiefer (`_dkw_v`). Estavayer ist in OSM eine Durchschneidung. Yverdon ist eine DKW (Daniel 2.1.2027, Satellitenbild), Ortswissen «weichenarten», REGELN 2.4, nach v263. Ebenso Samedan (DKW, Pin 8dfm) und Killwangen (Durchschneidung, wi4e), Estavayer ohne Bogen (nyae); damit fallen in Samedan zwei falsche Kreuzungen weg (1zva), die die Prüfung GS schon zählte. Prüfung GT +1 in Untervaz: der Umweg über die DKW, gewollt.
- Falle: kurze Verbindungen (3.6) erst als letzter Durchgang und nicht an reinen Kreuzungspunkten, sonst verliert Bern die Brücke bei Gl. 12/13 und Chur ein Gleis.
- Offen: rgid, 38fn, b7nn, r2n5, ub1o, fb53, siehe IDEEN_REVIEW «Reste aus DKW und Pfeile».
- Veröffentlicht als v263 (ergebnisse a867e34), 12 Pins «behoben»; ugc7 Yverdon folgt (Daniel 2.1.2027: DKW). Lage Vereina: Sagliains 15 statt −45, Scuol rechts unten (Daniel 2.1.2027: B, REGELN 4.15). Zwei «falsch» im Urteil sind Fehlalarme: Bern GS bei 794609904 ist in OSM eine Kreuzung, Basel HT5 ohne Änderung im Bild.

### 2.1.2027 – Knicke, spitze Winkel und Treppen (15 Pins und nexn, unze; Daniels Ja 2.1.2027 14:25, für v265)
- REGELN 1.2: Ecken unter 90 Grad im Regionalplan in zwei Schritten (`_spitz_teilen`), Pins gxna, 8d7x, 0ncr, 6wqy, afor, r0ap, ze3h; volle Ausrundung auch bei eng eingepassten Schrägen, Pin gqwu (kleine Änderung in rund drei Vierteln der Bahnhofpläne).
- REGELN 1.4: Domat/Ems Gl. 1 und 2 eine Ebene näher, Pin kmc1. REGELN 1.8: Badewanne und Buckel auf Wegen ohne Weiche, Pins v37l, md5o. REGELN 5.1: Pfeil in der Geraden der Schräge, Pins k1x3, k44m, 6nc6.
- Pin 454z (Chur, zwei Nebengleise mit Knick) war in v263 schon weg.
- Falle: ein waagrechtes Zwischenstück unter 6 px verschwindet unter der vollen Ausrundung; dann greift «Schräge durchgezogen» (W8) nicht mehr. In Vauseyon war so die Linie 223 unterbrochen. Gefunden nur über Plangrösse und «verbindungen_abweichungen» in bericht.json: beides bei jeder Zeichenregel vergleichen.
- Falle: `lauf.py` schreibt nach /tmp/spurplan_lauf; zwei Kopien gleichzeitig überschreiben sich und melden «nichts geändert».

### 2.1.2027 – Seite v264 und neue Bahndaten
- v264 seit 2.1.2027 14:45 auf der Seite: gegenüber v263 nur Yverdon als DKW (Pin ugc7 «behoben»). Nur `region_ne` stammt aus ergebnisse 5e03165, alles andere aus a867e34, weil dort schon die neuen Bahndaten (2.1.2027 11:40) drin waren.
- REGELN 4.1: Doppelspur Zürich Selnau – HB SZU kreuzte sich mit den neuen Bahndaten (neuer Betriebspunkt HB SZU); behoben in `verkettung.py`, andere Regionen unverändert.
- REGELN 6 (OSM-Lücken): Saanen verlor die östliche Weiche, weil OSM den Way geteilt hat; Eintrag greift jetzt über «zwischen».
- Geprüft, richtig nach OSM: Zuoz (Gl. 1 und Abstellgleise in OSM gelöscht), Jenaz und Rossinière (Gleisnummern neu in OSM), Basel (Perron Gl. 16 neu).
- Falle: Urteil «FALSCH basel HT2 2013.3/284.4» ist keine neue Zeichnung, siehe IDEEN_REVIEW «Basel, Gleis B54».
